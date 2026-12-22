"""Orquestra o pipeline: extração → IA → normalização → validação → persistência."""
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db import session as db_session
from app.db.models import PriceDocument, PriceItem
from app.schemas.enums import DocumentStatus, ReviewStatus
from app.services import ai_interpreter, normalization, validation
from app.services.ai_interpreter import AIInterpretationError
from app.services.pdf_extractor import ExtractionError, extract_pdf

logger = logging.getLogger(__name__)


def _set_stage(db: Session, doc: PriceDocument, stage: str) -> None:
    doc.progress_stage = stage
    db.commit()


def _fail(db: Session, doc_id: int, message: str) -> None:
    db.rollback()
    doc = db.get(PriceDocument, doc_id)
    if doc:
        doc.status = DocumentStatus.FAILED.value
        doc.processing_error = message
        doc.progress_stage = None
        doc.processed_at = datetime.now(timezone.utc)
        db.commit()


def process_document(document_id: int) -> None:
    """Executado em BackgroundTasks (não é fila durável)."""
    db = db_session.SessionLocal()
    try:
        doc = db.get(PriceDocument, document_id)
        if doc is None:
            return
        doc.status = DocumentStatus.PROCESSING.value
        doc.processing_error = None
        _set_stage(db, doc, "EXTRACTING")

        extraction = extract_pdf(doc.stored_path)
        doc.page_count = extraction.page_count
        doc.raw_extraction = extraction.to_json()
        _set_stage(db, doc, "INTERPRETING")

        ai_result = ai_interpreter.interpret_document(
            extraction, doc.supplier.name if doc.supplier else None
        )
        doc.raw_ai_output = ai_result.model_dump(mode="json")
        _set_stage(db, doc, "VALIDATING")

        result = normalization.normalize_result(ai_result)
        warnings = list(result.warnings)
        pages = {p.number: p.text for p in extraction.pages}
        text_pages = {p.number for p in extraction.pages if p.method in ("digital", "ocr")}
        validation.attach_evidence(result.items, pages, text_pages)
        warnings += validation.apply_corrections(result.items, ai_result.corrections)
        validation.validate_items(result.items)
        if not result.items:
            raise ExtractionError("Nenhum item de preço foi identificado no documento")
        _set_stage(db, doc, "PERSISTING")

        # Persistência transacional: tudo ou nada
        doc.table_number = (result.table_number or "")[:100] or None
        doc.valid_from = normalization.parse_date(result.valid_from)
        doc.general_conditions = result.general_conditions
        doc.warnings = warnings or None
        for it in result.items:
            data = it.extra.copy()
            data["unit"] = it.unit
            doc.items.append(
                PriceItem(
                    product_code=it.product_code,
                    product_name=it.product_name[:300],
                    variation=it.variation[:300] if it.variation else None,
                    price=it.price,
                    price_status=it.price_status.value,
                    currency=it.currency,
                    notes=it.notes,
                    price_condition=it.price_condition,
                    review_status=ReviewStatus.PENDING.value,
                    needs_review=it.needs_review,
                    review_reason=it.review_reason,
                    confidence=it.confidence,
                    source_page=it.source_page,
                    source_text=it.source_text,
                    extracted_data=data,
                )
            )
        pending = any(i.needs_review for i in result.items)
        doc.status = (
            DocumentStatus.COMPLETED_WITH_REVIEW.value
            if pending
            else DocumentStatus.COMPLETED.value
        )
        doc.progress_stage = None
        doc.processed_at = datetime.now(timezone.utc)
        db.commit()
        logger.info("Documento %s processado: %s itens", document_id, len(result.items))
    except (ExtractionError, AIInterpretationError) as e:
        logger.warning("Documento %s falhou: %s", document_id, e)
        _fail(db, document_id, str(e))
    except Exception:  # noqa: BLE001
        logger.exception("Erro inesperado ao processar documento %s", document_id)
        _fail(db, document_id, "Falha inesperada no processamento do documento")
    finally:
        db.close()


def mark_interrupted_documents() -> int:
    """No startup, documentos presos em processamento (reinício) viram FAILED."""
    db = db_session.SessionLocal()
    try:
        docs = (
            db.query(PriceDocument)
            .filter(PriceDocument.status.in_(["RECEIVED", "PROCESSING"]))
            .all()
        )
        for d in docs:
            d.status = DocumentStatus.FAILED.value
            d.processing_error = "Processamento interrompido por reinício do servidor"
            d.progress_stage = None
        db.commit()
        return len(docs)
    finally:
        db.close()
