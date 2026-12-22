import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SupplierCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    tax_id: str | None = Field(default=None, description="CNPJ (14 dígitos)")

    @field_validator("name")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("Nome inválido")
        return v

    @field_validator("tax_id")
    @classmethod
    def _cnpj(cls, v: str | None) -> str | None:
        if v is None or not v.strip():
            return None
        digits = re.sub(r"\D", "", v)
        if len(digits) != 14:
            raise ValueError("CNPJ deve conter 14 dígitos")
        return digits


class SupplierOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    tax_id: str | None
    is_active: bool
    created_at: datetime
