from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_db
from app.db.models import PriceDocument, PriceItem, PriceItemReview, Supplier
from app.repositories import documents as docs_repo
from app.repositories.products import ProductFilters, item_snapshot, product_query
from app.schemas.enums import PriceStatus, ReviewAction, ReviewStatus
from app.schemas.product import (
    BulkApproveOut,
    BulkApproveRequest,
    PriceItemDetail,
    PriceItemOut,
    PriceItemPage,
    ReviewRequest,
)
from app.services import excel_exporter

router = APIRouter(prefix="/products", tags=["products"])


def _filters(
    supplier_id: int | None = None,
    review_status: ReviewStatus | None = None,
    search: str | None = None,
    document_id: int | None = None,
    needs_review: bool | None = None,
) -> ProductFilters:
    return ProductFilters(
        supplier_id=supplier_id,
        review_status=review_status.value if review_status else None,
        search=search,
        document_id=document_id,
        needs_review=needs_review,
    )


@router.get("", response_model=PriceItemPage)
def list_products(
    filters: ProductFilters = Depends(_filters),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    sort_by: str = Query("product_name", pattern="^(product_name|product_code|variation|price|review_status|supplier|id)$"),
    sort_dir: str = Query("asc", pattern="^(asc|desc)$"),
    db: Session = Depends(get_db),
):
    q = product_query(filters)
    col = Supplier.name if sort_by == "supplier" else getattr(PriceItem, sort_by)
    order = col.desc() if sort_dir == "desc" else col.asc()
    total = db.scalar(select(func.count()).select_from(q.order_by(None).subquery())) or 0
    rows = (
        db.scalars(
            q.order_by(order, PriceItem.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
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


@router.get("/export")
def export_products(
    filters: ProductFilters = Depends(_filters), db: Session = Depends(get_db)
):
    rows = (
        db.scalars(product_query(filters).order_by(PriceItem.product_name, PriceItem.id))
        .unique()
        .all()
    )
    content = excel_exporter.build_workbook(list(rows))
    name = excel_exporter.export_filename()
    return StreamingResponse(
        iter([content]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )


def _load(db: Session, product_id: int) -> PriceItem:
    item = db.scalar(
        select(PriceItem)
        .options(joinedload(PriceItem.document).joinedload(PriceDocument.supplier))
        .where(PriceItem.id == product_id)
    )
    if not item:
        raise HTTPException(404, "Item não encontrado")
    return item


@router.post("/review/bulk-approve", response_model=BulkApproveOut)
def bulk_approve(body: BulkApproveRequest, db: Session = Depends(get_db)):
    """Aprova em massa itens ainda pendentes; cada um gera seu registro de auditoria."""
    ids = list(dict.fromkeys(body.ids))
    items = db.scalars(
        select(PriceItem)
        .options(joinedload(PriceItem.document))
        .where(PriceItem.id.in_(ids))
    ).unique().all()
    found = {i.id: i for i in items}
    skipped = [i for i in ids if i not in found or found[i].review_status != ReviewStatus.PENDING.value]
    docs = {}
    approved = 0
    for item_id in ids:
        item = found.get(item_id)
        if item is None or item.review_status != ReviewStatus.PENDING.value:
            continue
        db.add(
            PriceItemReview(
                price_item_id=item.id,
                action=ReviewAction.APPROVE.value,
                previous_value=item_snapshot(item),
                corrected_value=None,
                review_note=(body.review_note or "").strip() or "Aprovação em massa",
                reviewer=body.reviewer.strip() or "anonymous",
            )
        )
        item.review_status = ReviewStatus.APPROVED.value
        docs[item.document.id] = item.document
        approved += 1
    db.flush()
    for doc in docs.values():
        docs_repo.recompute_document_status(db, doc)
    db.commit()
    return BulkApproveOut(approved=approved, skipped_ids=skipped)


@router.get("/{product_id}", response_model=PriceItemDetail)
def get_product(product_id: int, db: Session = Depends(get_db)):
    return PriceItemDetail.from_item(_load(db, product_id))


@router.patch("/{product_id}/review", response_model=PriceItemDetail)
def review_product(product_id: int, body: ReviewRequest, db: Session = Depends(get_db)):
    item = _load(db, product_id)
    previous = item_snapshot(item)

    if body.action == ReviewAction.CORRECT:
        sent = body.model_fields_set
        if "product_code" in sent:
            item.product_code = (body.product_code or "").strip() or None
        if "product_name" in sent and body.product_name:
            item.product_name = " ".join(body.product_name.split())
        if "variation" in sent:
            item.variation = (body.variation or "").strip() or None
        if "price_status" in sent and body.price_status:
            item.price_status = body.price_status.value
        if "price" in sent:
            item.price = body.price
            if body.price is not None:
                item.price_status = PriceStatus.AVAILABLE.value
        if "notes" in sent:
            item.notes = body.notes
        item.review_status = ReviewStatus.CORRECTED.value
        corrected = item_snapshot(item)
    else:
        item.review_status = ReviewStatus.APPROVED.value
        corrected = None

    db.add(
        PriceItemReview(
            price_item_id=item.id,
            action=body.action.value,
            previous_value=previous,
            corrected_value=corrected,
            review_note=(body.review_note or "").strip() or None,
            reviewer=body.reviewer.strip() or "anonymous",
        )
    )
    db.flush()
    docs_repo.recompute_document_status(db, item.document)
    db.commit()
    db.refresh(item)
    return PriceItemDetail.from_item(item)
