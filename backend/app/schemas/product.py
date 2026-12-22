from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.document import Page
from app.schemas.enums import PriceStatus, ReviewAction, ReviewStatus


class PriceItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int
    supplier_id: int | None = None
    supplier_name: str | None = None
    product_code: str | None
    product_name: str
    variation: str | None
    price: Decimal | None
    price_status: PriceStatus
    currency: str
    notes: str | None
    price_condition: str | None
    review_status: ReviewStatus
    needs_review: bool
    review_reason: str | None
    confidence: float | None
    source_page: int | None
    table_number: str | None = None
    valid_from: date | None = None
    original_filename: str | None = None

    @classmethod
    def from_item(cls, item) -> "PriceItemOut":
        out = cls.model_validate(item)
        doc = item.document
        out.supplier_id = doc.supplier_id
        out.supplier_name = doc.supplier.name if doc.supplier else None
        out.table_number = doc.table_number
        out.valid_from = doc.valid_from
        out.original_filename = doc.original_filename
        return out


class ReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    action: str
    previous_value: dict
    corrected_value: dict | None
    review_note: str | None
    reviewed_at: datetime
    reviewer: str


class PriceItemDetail(PriceItemOut):
    source_text: str | None
    extracted_data: dict | None
    reviews: list[ReviewOut] = []

    @classmethod
    def from_item(cls, item) -> "PriceItemDetail":
        out = cls.model_validate(item)
        doc = item.document
        out.supplier_id = doc.supplier_id
        out.supplier_name = doc.supplier.name if doc.supplier else None
        out.table_number = doc.table_number
        out.valid_from = doc.valid_from
        out.original_filename = doc.original_filename
        return out


class PriceItemPage(Page):
    items: list[PriceItemOut]


class BulkApproveRequest(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=500)
    review_note: str | None = None
    reviewer: str = Field(default="anonymous", max_length=100)


class BulkApproveOut(BaseModel):
    approved: int
    skipped_ids: list[int]


class ReviewRequest(BaseModel):
    action: ReviewAction
    product_code: str | None = None
    product_name: str | None = Field(default=None, min_length=1, max_length=300)
    variation: str | None = None
    price: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)
    price_status: PriceStatus | None = None
    notes: str | None = None
    review_note: str | None = None
    reviewer: str = Field(default="anonymous", max_length=100)

    @model_validator(mode="after")
    def _check(self):
        if self.action == ReviewAction.CORRECT:
            if not (self.review_note and self.review_note.strip()):
                raise ValueError("review_note é obrigatório para correção")
            if not self.model_fields_set & {
                "product_code",
                "product_name",
                "variation",
                "price",
                "price_status",
                "notes",
            }:
                raise ValueError("Informe ao menos um campo a corrigir")
        return self
