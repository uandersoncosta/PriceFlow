from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import PriceDocument, PriceItem, Supplier

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary")
def summary(db: Session = Depends(get_db)):
    def count(model, *where):
        return db.scalar(select(func.count(model.id)).where(*where)) or 0

    docs_by_status = dict(
        db.execute(
            select(PriceDocument.status, func.count(PriceDocument.id)).group_by(
                PriceDocument.status
            )
        ).all()
    )
    items_by_review = dict(
        db.execute(
            select(PriceItem.review_status, func.count(PriceItem.id)).group_by(
                PriceItem.review_status
            )
        ).all()
    )
    return {
        "suppliers_total": count(Supplier),
        "suppliers_active": count(Supplier, Supplier.is_active.is_(True)),
        "documents_total": count(PriceDocument),
        "documents_by_status": docs_by_status,
        "items_total": count(PriceItem),
        "items_by_review_status": items_by_review,
        "items_pending_review": count(
            PriceItem, PriceItem.needs_review.is_(True), PriceItem.review_status == "PENDING"
        ),
    }
