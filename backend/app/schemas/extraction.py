"""Schemas da extração.

- `AI*`: contrato bruto solicitado ao modelo (preço como texto impresso, para que
  a conversão monetária seja feita por código determinístico).
- `ExtractedPriceItem` / `ExtractionResult`: dados normalizados e validados.
"""
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.enums import PriceStatus


class AIPriceItem(BaseModel):
    product_code: str | None = Field(default=None, description="Código do produto, como texto")
    product_name: str = Field(description="Nome do produto")
    variation: str | None = Field(
        default=None,
        description="Variação: grade, tecido, acabamento, configuração, dimensão etc.",
    )
    price_text: str | None = Field(
        default=None,
        description="Preço EXATAMENTE como impresso (ex.: 'R$ 1.389,00', 'sob consulta', '—'). "
        "null se ilegível/ausente.",
    )
    price_status: PriceStatus = Field(
        default=PriceStatus.AVAILABLE,
        description="AVAILABLE (há valor), ON_REQUEST (sob consulta) ou NOT_OFFERED (não oferecido/—)",
    )
    currency: str = "BRL"
    unit: str | None = Field(default=None, description="Unidade de venda, se informada")
    notes: str | None = Field(default=None, description="Observações do item")
    price_condition: str | None = Field(
        default=None,
        description="Condição temporal/comercial ligada ao preço (promoção até data, saída de linha etc.)",
    )
    source_page: int | None = Field(default=None, description="Página de origem (1-based)")
    source_text: str | None = Field(default=None, description="Trecho literal que sustenta o item")
    confidence: float | None = Field(default=None, description="Confiança de 0 a 1")
    needs_review: bool = False
    review_reason: str | None = None


class AICorrection(BaseModel):
    product_code: str | None = None
    variation: str | None = None
    printed_price_text: str | None = Field(
        default=None, description="Preço impresso na tabela principal que está sendo corrigido"
    )
    corrected_price_text: str = Field(description="Preço correto informado na seção de correções")
    source_page: int | None = None
    evidence: str | None = Field(default=None, description="Trecho literal da correção")


class AIExtractionResult(BaseModel):
    supplier_name: str | None = None
    table_number: str | None = None
    valid_from: str | None = Field(default=None, description="Início da vigência como impresso")
    general_conditions: str | None = Field(
        default=None, description="Condições comerciais gerais (prazo, frete, impostos...)"
    )
    items: list[AIPriceItem] = Field(default_factory=list)
    corrections: list[AICorrection] = Field(
        default_factory=list, description="Correções explícitas da edição"
    )


class ExtractedPriceItem(BaseModel):
    product_code: str | None = None
    product_name: str = Field(min_length=1)
    variation: str | None = None
    price: Decimal | None = Field(default=None, ge=0)
    price_status: PriceStatus = PriceStatus.AVAILABLE
    currency: str = "BRL"
    unit: str | None = None
    notes: str | None = None
    price_condition: str | None = None
    source_page: int | None = Field(default=None, ge=1)
    source_text: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)
    needs_review: bool = False
    review_reason: str | None = None
    extra: dict = Field(default_factory=dict)


class ExtractionResult(BaseModel):
    supplier_name: str | None = None
    table_number: str | None = None
    valid_from: str | None = None
    general_conditions: str | None = None
    items: list[ExtractedPriceItem]
    warnings: list[str] = Field(default_factory=list)
