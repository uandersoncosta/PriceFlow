import io
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.db.models import PriceItem

CURRENCY_FMT = '"R$" #,##0.00'
_STATUS = {"PENDING": "Pendente", "APPROVED": "Aprovado", "CORRECTED": "Corrigido"}
_PRICE_STATUS = {"ON_REQUEST": "Sob consulta", "NOT_OFFERED": "Não oferecido"}


def _safe(v):
    """Evita injeção de fórmula em planilhas."""
    if isinstance(v, str) and v[:1] in ("=", "+", "-", "@"):
        return "'" + v
    return v


def _style_header(ws, widths: list[int]) -> None:
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E78")
        c.alignment = Alignment(vertical="center", wrap_text=True)
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def build_workbook(items: list[PriceItem]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Preços"
    ws.append(
        [
            "Fornecedor", "Código", "Produto", "Variação", "Preço", "Observação",
            "Status da conferência", "Nº da tabela", "Vigência", "Arquivo de origem",
            "Página", "Data de processamento",
        ]
    )
    docs: dict[int, object] = {}
    for it in items:
        d = it.document
        docs[d.id] = d
        notes = it.notes or ""
        if it.price is None and it.price_status in _PRICE_STATUS:
            notes = (_PRICE_STATUS[it.price_status] + (" — " + notes if notes else ""))
        if it.price_condition:
            notes = f"{notes}\nCondição: {it.price_condition}".strip()
        ws.append(
            [
                _safe(d.supplier.name if d.supplier else ""),
                _safe(it.product_code), _safe(it.product_name), _safe(it.variation),
                float(it.price) if it.price is not None else None,
                _safe(notes or None),
                _STATUS.get(it.review_status, it.review_status)
                + (" (revisar)" if it.needs_review and it.review_status == "PENDING" else ""),
                _safe(d.table_number), d.valid_from, _safe(d.original_filename),
                it.source_page, d.processed_at,
            ]
        )
    for row in ws.iter_rows(min_row=2):
        row[4].number_format = CURRENCY_FMT
        row[8].number_format = "DD/MM/YYYY"
        row[11].number_format = "DD/MM/YYYY HH:MM"
        row[5].alignment = Alignment(wrap_text=True, vertical="top")
    _style_header(ws, [26, 12, 34, 28, 14, 44, 20, 12, 12, 30, 8, 18])

    ws2 = wb.create_sheet("Documentos")
    ws2.append(["Arquivo", "Fornecedor", "Nº da tabela", "Vigência", "Status", "Processado em"])
    for d in docs.values():
        ws2.append(
            [
                _safe(d.original_filename), _safe(d.supplier.name if d.supplier else ""),
                _safe(d.table_number), d.valid_from, d.status, d.processed_at,
            ]
        )
    for row in ws2.iter_rows(min_row=2):
        row[3].number_format = "DD/MM/YYYY"
        row[5].number_format = "DD/MM/YYYY HH:MM"
    _style_header(ws2, [34, 26, 14, 12, 24, 18])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_filename(supplier_name: str | None = None) -> str:
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    return f"precos_{stamp}.xlsx"
