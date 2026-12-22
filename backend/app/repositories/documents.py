from math import ceil

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.db.models import PriceDocument, PriceItem, Supplier
from app.schemas.document import DocumentOut
from app.schemas.enums import DocumentStatus, ReviewStatus


def pages_count(total: int, page_size: int) -> int:
    return max(1, ceil(total / page_size)) if total else 0


def pending_count(db: Session, document_id: int) -> int:
    return db.scalar(
        select(func.count(PriceItem.id)).where(
            PriceItem.document_id == document_id,
            PriceItem.needs_review.is_(True),
            PriceItem.review_status == ReviewStatus.PENDING.value,
        )
    ) or 0


def recompute_document_status(db: Session, doc: PriceDocument) -> None:
    """COMPLETED sem pendências; COMPLETED_WITH_REVIEW se há itens a revisar."""
    if doc.status in (DocumentStatus.COMPLETED.value, DocumentStatus.COMPLETED_WITH_REVIEW.value):
        doc.status = (
            DocumentStatus.COMPLETED_WITH_REVIEW.value
            if pending_count(db, doc.id)
            else DocumentStatus.COMPLETED.value
        )


def document_out(db: Session, doc: PriceDocument) -> DocumentOut:
    out = DocumentOut.model_validate(doc)
    out.supplier_name = doc.supplier.name if doc.supplier else None
    out.total_items = (
        db.scalar(select(func.count(PriceItem.id)).where(PriceItem.document_id == doc.id)) or 0
    )
    out.pending_review_items = pending_count(db, doc.id)
    return out


def get_document(db: Session, document_id: int) -> PriceDocument | None:
    return db.scalar(
        select(PriceDocument)
        .options(joinedload(PriceDocument.supplier))
        .where(PriceDocument.id == document_id)
    )


def get_supplier(db: Session, supplier_id: int) -> Supplier | None:
    return db.get(Supplier, supplier_id)
