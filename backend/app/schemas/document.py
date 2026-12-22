from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    supplier_id: int
    supplier_name: str | None = None
    original_filename: str
    file_size: int
    page_count: int | None
    table_number: str | None
    valid_from: date | None
    general_conditions: str | None
    status: str
    progress_stage: str | None
    processing_error: str | None
    warnings: list[str] | None
    uploaded_at: datetime
    processed_at: datetime | None
    total_items: int = 0
    pending_review_items: int = 0


class DocumentUploadOut(BaseModel):
    document_id: int
    status: str


class Page(BaseModel):
    items: list
    total: int
    page: int
    page_size: int
    pages: int


class DocumentPage(Page):
    items: list[DocumentOut]
