"""Regras determinísticas: evidência, duplicidades, anomalias e correções."""
import logging
import statistics
from collections import defaultdict
from decimal import Decimal

from app.core.config import Settings, get_settings
from app.schemas.enums import PriceStatus
from app.schemas.extraction import AICorrection, ExtractedPriceItem
from app.services.normalization import (
    add_review_reason,
    fold,
    money_tokens,
    parse_brl,
)

logger = logging.getLogger(__name__)


def _fmt(v: Decimal | None) -> str:
    if v is None:
        return "—"
    s = f"{v:,.2f}"
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


def _group_key(it: ExtractedPriceItem) -> str:
    return fold(it.product_code) or fold(it.product_name)


def attach_evidence(
    items: list[ExtractedPriceItem], pages: dict[int, str], text_pages: set[int]
) -> None:
    """Completa a evidência e confere se o preço citado existe no texto da página.

    `pages`: texto por página (digital/OCR). `text_pages`: páginas com texto confiável;
    páginas lidas apenas por visão não permitem essa conferência.
    """
    for it in items:
        page_text = pages.get(it.source_page or -1, "")
        if it.source_page is None:
            add_review_reason(it, "Página de origem não identificada")
            continue
        if it.source_page not in pages:
            add_review_reason(it, f"Página de origem inválida ({it.source_page})")
            continue
        if not it.source_text and page_text:
            code = it.product_code
            for line in page_text.splitlines():
                if code and code.lower() in line.lower():
                    it.source_text = line.strip()[:500]
                    break
        if it.source_page in text_pages:
            if it.price is not None and it.price not in money_tokens(page_text):
                add_review_reason(it, "Preço não localizado no texto da página de origem")
            if not it.source_text:
                add_review_reason(it, "Evidência não localizada")


def apply_corrections(
    items: list[ExtractedPriceItem],
    corrections: list[AICorrection],
    settings: Settings | None = None,
) -> list[str]:
    """Relaciona correções explícitas aos itens originais (nunca silenciosamente)."""
    settings = settings or get_settings()
    apply = settings.correction_precedence.upper() == "APPLY"
    warnings: list[str] = []
    for c in corrections:
        try:
            new_price = parse_brl(c.corrected_price_text)
            if new_price is None or new_price < 0:
                raise ValueError
        except ValueError:
            warnings.append(f"Correção ilegível ignorada: {c.corrected_price_text!r}")
            continue
        printed: Decimal | None = None
        if c.printed_price_text:
            try:
                printed = parse_brl(c.printed_price_text)
            except ValueError:
                printed = None

        cands = [
            i
            for i in items
            if c.product_code and fold(i.product_code) == fold(c.product_code)
        ]
        if c.variation and len(cands) > 1:
            fv = fold(c.variation)
            narrowed = [
                i for i in cands if fv in fold(i.variation) or (fold(i.variation) and fold(i.variation) in fv)
            ]
            cands = narrowed or cands
        if len(cands) > 1 and printed is not None:
            narrowed = [i for i in cands if i.price == printed]
            cands = narrowed or cands

        evidence = c.evidence or ""
        page = f" (p.{c.source_page})" if c.source_page else ""
        if len(cands) == 1:
            it = cands[0]
            it.extra["correction"] = {
                "printed_price": str(it.price) if it.price is not None else None,
                "corrected_price": str(new_price),
                "evidence": evidence,
                "source_page": c.source_page,
                "precedence": "APPLY" if apply else "REVIEW",
            }
            msg = (
                f"Correção da edição{page}: preço impresso {_fmt(it.price)} → "
                f"{_fmt(new_price)}"
            )
            if apply:
                it.extra["printed_price"] = str(it.price) if it.price is not None else None
                it.price = new_price
                it.price_status = PriceStatus.AVAILABLE
                msg += " (preço corrigido aplicado; valor impresso preservado)"
            else:
                msg += " (valor impresso mantido; aguardando decisão)"
            add_review_reason(it, msg)
            it.notes = f"{it.notes}\n{msg}" if it.notes else msg
        else:
            reason = (
                f"Correção da edição{page} para {c.product_code or '?'} "
                f"{c.variation or ''} ({_fmt(new_price)}) sem item único correspondente"
            ).replace("  ", " ")
            warnings.append(reason)
            for it in cands:
                add_review_reason(it, reason)
    return warnings


def validate_items(
    items: list[ExtractedPriceItem], settings: Settings | None = None
) -> None:
    settings = settings or get_settings()

    for it in items:
        if it.price is None and it.price_status == PriceStatus.AVAILABLE:
            add_review_reason(it, "Preço ausente sem classificação segura")
        if it.price is not None and it.price < 0:
            add_review_reason(it, "Preço negativo")
        if it.confidence is not None and it.confidence < settings.min_confidence:
            add_review_reason(it, f"Confiança baixa ({it.confidence:.2f})")
        if it.price_condition:
            add_review_reason(
                it, f"Condição temporal/comercial a conferir: {it.price_condition}"
            )

    # Duplicidade (mesmo código + variação) dentro da mesma tabela
    seen: dict[tuple[str, str], list[ExtractedPriceItem]] = defaultdict(list)
    for it in items:
        if it.product_code:
            seen[(fold(it.product_code), fold(it.variation))].append(it)
    for group in seen.values():
        if len(group) > 1:
            for it in group:
                add_review_reason(it, "Código/variação duplicado na mesma tabela")

    # Preço discrepante entre variações do mesmo produto (somente sinaliza)
    groups: dict[str, list[ExtractedPriceItem]] = defaultdict(list)
    for it in items:
        if it.price is not None and it.price > 0 and it.price_status == PriceStatus.AVAILABLE:
            # usa o preço impresso original quando uma correção foi aplicada
            groups[_group_key(it)].append(it)
    ratio = Decimal(str(settings.outlier_ratio))
    for group in groups.values():
        if len(group) < settings.outlier_min_group:
            continue
        for it in group:
            others = [o.price for o in group if o is not it and o.price is not None]
            median = Decimal(str(statistics.median(others)))
            if median <= 0:
                continue
            if it.price > median * ratio or it.price < median / ratio:
                add_review_reason(
                    it,
                    f"Preço discrepante das demais variações "
                    f"({_fmt(it.price)} vs mediana {_fmt(median)})",
                )
