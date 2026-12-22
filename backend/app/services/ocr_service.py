import io
import logging
import shutil

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def ocr_available() -> bool:
    settings = get_settings()
    try:
        import pytesseract
    except ImportError:
        return False
    if settings.tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd
    elif not shutil.which("tesseract"):
        return False
    try:
        pytesseract.get_tesseract_version()
        return True
    except Exception:  # noqa: BLE001
        return False


def ocr_image(png_bytes: bytes) -> str:
    """Executa OCR local (Tesseract) em uma imagem PNG."""
    import pytesseract
    from PIL import Image

    settings = get_settings()
    if settings.tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd
    img = Image.open(io.BytesIO(png_bytes))
    try:
        return pytesseract.image_to_string(img, lang=settings.ocr_lang)
    except pytesseract.TesseractError:
        logger.warning("Idioma OCR %s indisponível; usando 'eng'", settings.ocr_lang)
        return pytesseract.image_to_string(img, lang="eng")
