"""Normalização: valores monetários brasileiros, textos e estados de preço."""
import logging
import re
import unicodedata
from datetime import date
from decimal import Decimal, InvalidOperation

from app.schemas.enums import PriceStatus
from app.schemas.extraction import (
    AIExtractionResult,
    AIPriceItem,
    ExtractedPriceItem,
    ExtractionResult,
)

logger = logging.getLogger(__name__)

_ON_REQUEST = ("sob consulta", "consulte", "consultar", "a consultar", "s/c", "sc", "under request")
_NOT_OFFERED = ("nao oferecido", "indisponivel", "nao disponivel", "descontinuado", "n/d", "nd")
_DASHES = {"-", "--", "---", "—", "–", "−", "—-", "‒", ""}


def strip_accents(text: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)
    )


def fold(text: str | None) -> str:
    """Minúsculas, sem acentos e com espaços colapsados (para comparações)."""
    return " ".join(strip_accents(text or "").lower().split())


def clean_text(text: str | None) -> str | None:
    """Padroniza espaços e quebras de linha sem remover informação."""
    if text is None:
        return None
    text = re.sub(r"[ \t\u00a0]+", " ", text.replace("\r", ""))
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text or None


def classify_price_text(text: str | None) -> PriceStatus | None:
    """Detecta 'sob consulta' / indisponível a partir do texto. None = parece valor."""
    if text is None:
        return None
    f = fold(text).strip(" .:*")
    if f in _DASHES:
        return PriceStatus.NOT_OFFERED
    if any(f == k or f.startswith(k) for k in _ON_REQUEST):
        return PriceStatus.ON_REQUEST
    if any(f == k or f.startswith(k) for k in _NOT_OFFERED):
        return PriceStatus.NOT_OFFERED
    return None


def parse_brl(text: str | None) -> Decimal | None:
    """Converte 'R$ 1.389,00' em Decimal('1389.00'). Levanta ValueError se não for valor."""
    if text is None:
        raise ValueError("vazio")
    s = re.sub(r"(?i)r\$|brl", "", text)
    s = s.replace("\u00a0", " ").strip()
    neg = s.startswith("-") or (s.startswith("(") and s.endswith(")"))
    s = re.sub(r"[^\d.,]", "", s)
    if not s or not re.search(r"\d", s):
        raise ValueError(f"valor monetário inválido: {text!r}")
    if "," in s and "." in s:
        dec_sep = "," if s.rfind(",") > s.rfind(".") else "."
        thou = "." if dec_sep == "," else ","
        s = s.replace(thou, "").replace(dec_sep, ".")
    elif "," in s:
        # padrão brasileiro: vírgula decimal; várias vírgulas = milhar
        s = s.replace(",", ".") if s.count(",") == 1 else s.replace(",", "")
    elif "." in s:
        if re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
            s = s.replace(".", "")  # 1.389 => milhar
        elif s.count(".") > 1:
            raise ValueError(f"valor monetário ambíguo: {text!r}")
    try:
        value = Decimal(s)
    except InvalidOperation as e:
        raise ValueError(f"valor monetário inválido: {text!r}") from e
    value = value.quantize(Decimal("0.01"))
    return -value if neg else value


def money_tokens(text: str) -> set[Decimal]:
    """Todos os valores monetários que aparecem em um texto (para checar evidência)."""
    found: set[Decimal] = set()
    for m in re.finditer(r"\d[\d.,]*\d|\d", text or ""):
        try:
            found.add(parse_brl(m.group(0)))  # type: ignore[arg-type]
        except ValueError:
            continue
    return found


_DATE_RE = re.compile(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})")


def parse_date(text: str | None) -> date | None:
    if not text:
        return None
    m = _DATE_RE.search(text)
    if not m:
        return None
    d, mo, y = (int(x) for x in m.groups())
    if y < 100:
        y += 2000
    try:
        return date(y, mo, d)
    except ValueError:
        return None


def _add_reason(item: ExtractedPriceItem, reason: str) -> None:
    item.needs_review = True
    if item.review_reason:
        if reason not in item.review_reason:
            item.review_reason += "; " + reason
    else:
        item.review_reason = reason


def add_review_reason(item: ExtractedPriceItem, reason: str) -> None:
    _add_reason(item, reason)


def normalize_item(raw: AIPriceItem) -> ExtractedPriceItem | None:
    name = clean_text(raw.product_name) or ""
    variation = clean_text(raw.variation)
    if not name and not variation and not raw.product_code:
        return None

    price: Decimal | None = None
    status = raw.price_status
    reasons: list[str] = []
    extra: dict = {"price_text": raw.price_text}

    if raw.price_text is not None and raw.price_text.strip():
        classified = classify_price_text(raw.price_text)
        if classified is not None:
            status = classified
        else:
            try:
                price = parse_brl(raw.price_text)
                if price < 0:
                    reasons.append(f"Preço negativo extraído ({raw.price_text})")
                    price = None
                else:
                    status = PriceStatus.AVAILABLE
            except ValueError:
                reasons.append(f"Preço ilegível ou ambíguo: {raw.price_text!r}")
                price = None
    elif raw.price_status == PriceStatus.AVAILABLE:
        # Sem texto de preço e sem classificação segura
        reasons.append("Preço ausente sem classificação segura")

    code = clean_text(raw.product_code)
    if not name:
        name = "(produto não identificado)"
        reasons.append("Variação/código sem produto associado")

    item = ExtractedPriceItem(
        product_code=code,
        product_name=name,
        variation=variation,
        price=price,
        price_status=status,
        currency=(raw.currency or "BRL").upper()[:3],
        unit=clean_text(raw.unit),
        notes=clean_text(raw.notes),
        price_condition=clean_text(raw.price_condition),
        source_page=raw.source_page if raw.source_page and raw.source_page >= 1 else None,
        source_text=clean_text(raw.source_text),
        confidence=min(max(raw.confidence, 0.0), 1.0) if raw.confidence is not None else None,
        needs_review=raw.needs_review,
        review_reason=clean_text(raw.review_reason),
        extra=extra,
    )
    for r in reasons:
        _add_reason(item, r)
    if item.needs_review and not item.review_reason:
        item.review_reason = "Sinalizado pela IA para revisão"
    return item


def normalize_result(raw: AIExtractionResult) -> ExtractionResult:
    items: list[ExtractedPriceItem] = []
    warnings: list[str] = []
    for r in raw.items:
        it = normalize_item(r)
        if it is None:
            warnings.append("Item vazio descartado")
        else:
            items.append(it)
    if raw.valid_from and parse_date(raw.valid_from) is None:
        warnings.append(f"Vigência não interpretada como data: {raw.valid_from!r}")
    return ExtractionResult(
        supplier_name=clean_text(raw.supplier_name),
        table_number=clean_text(raw.table_number),
        valid_from=clean_text(raw.valid_from),
        general_conditions=clean_text(raw.general_conditions),
        items=items,
        warnings=warnings,
    )
