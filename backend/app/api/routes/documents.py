import hashlib
import logging
import uuid
from pathlib import Path

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
)
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_db
from app.core.config import get_settings
from app.db.models import PriceDocument, PriceItem, Supplier
from app.repositories import documents as docs_repo
from app.repositories.products import ProductFilters, product_query
from app.schemas.document import DocumentPage, DocumentUploadOut
from app.schemas.enums import DocumentStatus
from app.schemas.product import PriceItemOut, PriceItemPage
from app.services.document_processor import process_document

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/documents", tags=["documents"])

_ALLOWED_MIME = {"application/pdf", "application/x-pdf", "application/acrobat"}


@router.post("", response_model=DocumentUploadOut, status_code=202)
async def upload_document(
    background: BackgroundTasks,
    supplier_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    settings = get_settings()

    supplier = db.get(Supplier, supplier_id)
    if not supplier:
        raise HTTPException(404, "Fornecedor não encontrado")
    if not supplier.is_active:
        raise HTTPException(400, "Fornecedor inativo")

    filename = Path(file.filename or "").name
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Apenas arquivos .pdf são aceitos")
    if (file.content_type or "").lower() not in _ALLOWED_MIME:
        raise HTTPException(400, "Tipo de arquivo inválido (esperado application/pdf)")

    # Leitura em blocos respeitando o limite configurado
    sha = hashlib.sha256()
    chunks: list[bytes] = []
    size = 0
    while chunk := await file.read(1024 * 1024):
        size += len(chunk)
        if size > settings.max_upload_bytes:
            raise HTTPException(413, f"Arquivo acima do limite de {settings.max_upload_mb} MB")
        sha.update(chunk)
        chunks.append(chunk)
    if size == 0:
        raise HTTPException(400, "Arquivo vazio")
    data = b"".join(chunks)
    if b"%PDF-" not in data[:1024]:
        raise HTTPException(400, "O arquivo não é um PDF válido")

    file_hash = sha.hexdigest()
    existing = db.scalar(select(PriceDocument).where(PriceDocument.file_hash == file_hash))
    if existing:
        raise HTTPException(
            409, f"Este arquivo já foi enviado (documento {existing.id})"
        )

    processing = db.scalar(
        select(func.count(PriceDocument.id)).where(
            PriceDocument.status == DocumentStatus.PROCESSING.value
        )
    )
    if (processing or 0) >= settings.max_concurrent_processing:
        raise HTTPException(429, "Limite de processamentos simultâneos atingido; tente novamente")

    # Nome interno aleatório; o nome original nunca compõe o caminho
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    stored = settings.storage_dir / f"{uuid.uuid4().hex}.pdf"
    stored.write_bytes(data)

    doc = PriceDocument(
        supplier_id=supplier.id,
        original_filename=filename[:300],
        stored_path=str(stored),
        file_hash=file_hash,
        file_size=size,
        status=DocumentStatus.RECEIVED.value,
    )
    db.add(doc)
    try:
        db.commit()
    except Exception:
        db.rollback()
        stored.unlink(missing_ok=True)
        raise
    db.refresh(doc)
    background.add_task(process_document, doc.id)
    return DocumentUploadOut(document_id=doc.id, status=doc.status)


@router.get("", response_model=DocumentPage)
def list_documents(
    supplier_id: int | None = None,
    status: DocumentStatus | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = select(PriceDocument)
    if supplier_id is not None:
        q = q.where(PriceDocument.supplier_id == supplier_id)
    if status is not None:
        q = q.where(PriceDocument.status == status.value)
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    rows = db.scalars(
        q.options(joinedload(PriceDocument.supplier))
        .order_by(PriceDocument.uploaded_at.desc(), PriceDocument.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return DocumentPage(
        items=[docs_repo.document_out(db, d) for d in rows],
        total=total,
        page=page,
        page_size=page_size,
        pages=docs_repo.pages_count(total, page_size),
    )


@router.get("/{document_id}")
def get_document(document_id: int, db: Session = Depends(get_db)):
    doc = docs_repo.get_document(db, document_id)
    if not doc:
        raise HTTPException(404, "Documento não encontrado")
    return docs_repo.document_out(db, doc)


@router.get("/{document_id}/items", response_model=PriceItemPage)
def list_document_items(
    document_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    if not db.get(PriceDocument, document_id):
        raise HTTPException(404, "Documento não encontrado")
    q = product_query(ProductFilters(document_id=document_id))
    total = db.scalar(select(func.count(PriceItem.id)).where(PriceItem.document_id == document_id)) or 0
    rows = (
        db.scalars(
            q.order_by(PriceItem.id).offset((page - 1) * page_size).limit(page_size)
        )
        .unique()
        .all()
    )
    return PriceItemPage(
        items=[PriceItemOut.from_item(i) for i in rows],
        total=total,
        page=page,
        page_size=page_size,
        pages=docs_repo.pages_count(total, page_size),
    )
