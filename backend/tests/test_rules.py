from decimal import Decimal

import pytest

from app.schemas.enums import PriceStatus
from app.schemas.extraction import AICorrection, AIExtractionResult, AIPriceItem
from app.services import normalization as n
from app.services import validation as v


@pytest.mark.parametrize(
    "text,expected",
    [
        ("R$ 1.389,00", "1389.00"),
        ("1389,00", "1389.00"),
        ("R$ 7.490,5", "7490.50"),
        ("1.389", "1389.00"),
        ("1389.50", "1389.50"),
        ("R$ 12,90", "12.90"),
        ("1,389.00", "1389.00"),
    ],
)
def test_parse_brl(text, expected):
    assert n.parse_brl(text) == Decimal(expected)


def test_parse_brl_invalid():
    with pytest.raises(ValueError):
        n.parse_brl("abc")


@pytest.mark.parametrize(
    "text,status",
    [
        ("Sob consulta", PriceStatus.ON_REQUEST),
        ("—", PriceStatus.NOT_OFFERED),
        ("---", PriceStatus.NOT_OFFERED),
        ("R$ 10,00", None),
    ],
)
def test_classify(text, status):
    assert n.classify_price_text(text) == status


def _ai(**kw) -> AIPriceItem:
    base = dict(product_name="Sofá", product_code="SOF-01", source_page=2)
    base.update(kw)
    return AIPriceItem(**base)


def test_missing_price_never_zero():
    on_req = n.normalize_item(_ai(price_text="sob consulta"))
    assert on_req.price is None and on_req.price_status == PriceStatus.ON_REQUEST
    assert not on_req.needs_review
    missing = n.normalize_item(_ai(price_text=None))
    assert missing.price is None and missing.needs_review


def test_negative_price_flagged():
    it = n.normalize_item(_ai(price_text="-10,00"))
    assert it.price is None and it.needs_review


def test_outlier_flagged_not_altered():
    prices = ["4.200,00", "1.389,00", "4.600,00", "4.800,00"]
    items = [
        n.normalize_item(_ai(product_code="JAT-02", variation=f"Grade {i}", price_text=p))
        for i, p in enumerate(prices, 1)
    ]
    v.validate_items(items)
    assert items[1].needs_review and items[1].price == Decimal("1389.00")
    assert not items[0].needs_review


def test_duplicates_flagged():
    items = [n.normalize_item(_ai(price_text="10,00")) for _ in range(2)]
    v.validate_items(items)
    assert all(i.needs_review for i in items)


def test_correction_applied_with_trace():
    items = [
        n.normalize_item(_ai(product_code="CAM-01", variation="Couro", price_text="7.490,00")),
        n.normalize_item(_ai(product_code="CAM-01", variation="Grade 1", price_text="5.000,00")),
    ]
    warns = v.apply_corrections(
        items,
        [
            AICorrection(
                product_code="CAM-01",
                variation="couro",
                printed_price_text="7.490,00",
                corrected_price_text="7.940,00",
                source_page=4,
                evidence="CAM-01 couro 7.940,00",
            )
        ],
    )
    assert not warns
    couro = items[0]
    assert couro.price == Decimal("7940.00")
    assert couro.extra["printed_price"] == "7490.00"
    assert couro.needs_review and "Correção" in couro.review_reason
    assert items[1].price == Decimal("5000.00") and not items[1].needs_review


def test_price_condition_flags_review():
    it = n.normalize_item(_ai(price_text="3.300,00", price_condition="promo até 31/01/2027"))
    v.validate_items([it])
    assert it.needs_review


def test_evidence_price_not_in_page():
    it = n.normalize_item(_ai(price_text="9.999,00", source_page=1))
    v.attach_evidence([it], {1: "SOF-01 R$ 100,00"}, {1})
    assert it.needs_review


def test_normalize_result_dates():
    r = n.normalize_result(AIExtractionResult(valid_from="a partir de 01/12/2026", items=[]))
    assert n.parse_date(r.valid_from).isoformat() == "2026-12-01"
