"""ExtraÃ§Ã£o hÃ­brida: texto digital â†’ OCR (Tesseract) â†’ leitura visual (fallback)."""
import logging
from dataclasses import dataclass, field
from pathlib import Path

from app.core.config import get_settings
from app.services import ocr_service

logger = logging.getLogger(__name__)


class ExtractionError(Exception):
    """Falha de extraÃ§Ã£o com mensagem segura para o cliente."""


@dataclass
class PageContent:
    number: int
    text: str = ""
    method: str = "digital"  # digital | ocr | vision | empty
    tables: list[list[list[str]]] = field(default_factory=list)
    image: bytes | None = None  # PNG, somente para pÃ¡ginas que dependem de leitura visual

    def tables_as_text(self) -> str:
        blocks = []
        for n, table in enumerate(self.tables, 1):
            rows = [" | ".join((c or "").replace("\n", " ").strip() for c in row) for row in table]
            blocks.append(f"[Tabela {n}]\n" + "\n".join(rows))
        return "\n\n".join(blocks)

    def to_json(self) -> dict:
        return {
            "page": self.number,
            "method": self.method,
            "text": self.text,
            "tables": self.tables,
        }


@dataclass
class ExtractionOutput:
    pages: list[PageContent]

    @property
    def page_count(self) -> int:
        return len(self.pages)

    def to_json(self) -> list[dict]:
        return [p.to_json() for p in self.pages]


def _extract_tables(path: Path, page_numbers: list[int]) -> dict[int, list]:
    tables: dict[int, list] = {}
    try:
        import pdfplumber

        with pdfplumber.open(path) as pdf:
            for n in page_numbers:
                try:
                    found = pdf.pages[n - 1].extract_tables() or []
                    tables[n] = [
                        [[(c or "") for c in row] for row in t if any(c for c in row)]
                        for t in found
                    ]
                except Exception:  # noqa: BLE001
                    logger.warning("Falha ao extrair tabelas da pÃ¡gina %s", n)
    except Exception:  # noqa: BLE001
        logger.warning("pdfplumber indisponÃ­vel ou falhou; seguindo apenas com texto")
    return tables


def extract_pdf(path: str | Path) -> ExtractionOutput:
    import pymupdf as fitz  # PyMuPDF

    settings = get_settings()
    path = Path(path)
    try:
        doc = fitz.open(path)
    except Exception as e:  # noqa: BLE001
        raise ExtractionError("PDF corrompido ou ilegÃ­vel") from e

    with doc:
        if doc.needs_pass or doc.is_encrypted:
            raise ExtractionError("PDF protegido por senha nÃ£o Ã© suportado")
        if doc.page_count == 0:
            raise ExtractionError("PDF sem pÃ¡ginas")
        if doc.page_count > settings.max_pdf_pages:
            raise ExtractionError(
                f"PDF excede o limite de {settings.max_pdf_pages} pÃ¡ginas"
            )

        pages: list[PageContent] = []
        use_ocr = None
        for idx in range(doc.page_count):
            page = doc[idx]
            text = (page.get_text("text") or "").strip()
            pc = PageContent(number=idx + 1, text=text, method="digital")
            if len(text) < settings.min_page_text_chars:
                # PÃ¡gina provavelmente digitalizada: renderiza e tenta OCR
                pix = page.get_pixmap(dpi=settings.ocr_dpi)
                png = pix.tobytes("png")
                if use_ocr is None:
                    use_ocr = ocr_service.ocr_available()
                    if not use_ocr:
                        logger.warning("Tesseract indisponÃ­vel: pÃ¡ginas escaneadas usarÃ£o leitura visual")
                ocr_text = ""
                if use_ocr:
                    try:
                        ocr_text = ocr_service.ocr_image(png).strip()
                    except Exception:  # noqa: BLE001
                        logger.exception("OCR falhou na pÃ¡gina %s", idx + 1)
                if len(ocr_text) >= settings.min_page_text_chars:
                    pc.text, pc.method = ocr_text, "ocr"
                    # mantÃ©m a imagem para conferÃªncia visual (OCR pode errar dÃ­gitos)
                    pc.image = png
                else:
                    pc.text = ocr_text or text
                    pc.method = "vision"
                    pc.image = png
            pages.append(pc)

    digital = [p.number for p in pages if p.method == "digital"]
    tables = _extract_tables(path, digital)
    for p in pages:
        p.tables = tables.get(p.number, [])

    if not any(p.text.strip() for p in pages) and not any(p.image for p in pages):
        raise ExtractionError("PDF sem texto legÃ­vel")
    return ExtractionOutput(pages=pages)
