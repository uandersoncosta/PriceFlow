from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import Select, or_, select
from sqlalchemy.orm import Session, joinedload

from app.db.models import PriceDocument, PriceItem, Supplier


@dataclass
class ProductFilters:
    supplier_id: int | None = None
    review_status: str | None = None
    search: str | None = None
    document_id: int | None = None
    needs_review: bool | None = None


def _like(term: str) -> str:
    esc = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{esc}%"


def product_query(f: ProductFilters) -> Select:
    q = (
        select(PriceItem)
        .join(PriceDocument, PriceItem.document_id == PriceDocument.id)
        .join(Supplier, PriceDocument.supplier_id == Supplier.id)
        .options(joinedload(PriceItem.document).joinedload(PriceDocument.supplier))
    )
    if f.supplier_id is not None:
        q = q.where(PriceDocument.supplier_id == f.supplier_id)
    if f.document_id is not None:
        q = q.where(PriceItem.document_id == f.document_id)
    if f.review_status:
        q = q.where(PriceItem.review_status == f.review_status)
    if f.needs_review is not None:
        q = q.where(PriceItem.needs_review.is_(f.needs_review))
    if f.search and f.search.strip():
        like = _like(f.search.strip())
        q = q.where(
            or_(
                PriceItem.product_name.ilike(like, escape="\\"),
                PriceItem.product_code.ilike(like, escape="\\"),
                PriceItem.variation.ilike(like, escape="\\"),
            )
        )
    return q


def item_snapshot(item: PriceItem) -> dict:
    def conv(v):
        return str(v) if isinstance(v, Decimal) else v

    return {
        "product_code": item.product_code,
        "product_name": item.product_name,
        "variation": item.variation,
        "price": conv(item.price),
        "price_status": item.price_status,
        "notes": item.notes,
        "review_status": item.review_status,
    }
