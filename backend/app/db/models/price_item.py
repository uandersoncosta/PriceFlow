from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.supplier import utcnow


class PriceItem(Base):
    __tablename__ = "price_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("price_documents.id"), index=True)
    product_code: Mapped[str | None] = mapped_column(String(100), index=True, nullable=True)
    product_name: Mapped[str] = mapped_column(String(300), index=True)
    variation: Mapped[str | None] = mapped_column(String(300), nullable=True)
    price: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    price_status: Mapped[str] = mapped_column(String(20), default="AVAILABLE")
    currency: Mapped[str] = mapped_column(String(3), default="BRL")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    price_condition: Mapped[str | None] = mapped_column(Text, nullable=True)
    review_status: Mapped[str] = mapped_column(String(20), default="PENDING", index=True)
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    review_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    extracted_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    document = relationship("PriceDocument", back_populates="items")
    reviews = relationship(
        "PriceItemReview",
        back_populates="item",
        cascade="all, delete-orphan",
        order_by="PriceItemReview.id",
    )


class PriceItemReview(Base):
    __tablename__ = "price_item_reviews"

    id: Mapped[int] = mapped_column(primary_key=True)
    price_item_id: Mapped[int] = mapped_column(ForeignKey("price_items.id"), index=True)
    action: Mapped[str] = mapped_column(String(20))
    previous_value: Mapped[dict] = mapped_column(JSON)
    corrected_value: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    review_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    reviewer: Mapped[str] = mapped_column(String(100), default="anonymous")

    item = relationship("PriceItem", back_populates="reviews")
