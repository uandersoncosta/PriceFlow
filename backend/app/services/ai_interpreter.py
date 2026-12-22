import logging

from pydantic import ValidationError

from app.schemas.extraction import AIExtractionResult
from app.services.pdf_extractor import ExtractionOutput

logger = logging.getLogger(__name__)


class AIInterpretationError(Exception):
    """Falha ao interpretar com a IA (mensagem segura)."""


class AIRateLimitError(AIInterpretationError):
    pass


def build_prompt(extraction: ExtractionOutput, supplier_name: str | None) -> str:
    parts = [
        "Interprete a tabela de preços abaixo e retorne o JSON no schema solicitado.",
        f"Fornecedor cadastrado: {supplier_name or 'não informado'}.",
        f"O documento tem {extraction.page_count} páginas.",
    ]
    for p in extraction.pages:
        origin = {
            "digital": "texto digital",
            "ocr": "OCR (pode conter erros de dígitos; confira com a imagem anexa)",
            "vision": "leitura visual: use a imagem anexa desta página",
            "empty": "sem conteúdo",
        }[p.method]
        parts.append(f"\n===== PÁGINA {p.number} ({origin}) =====")
        if p.text:
            parts.append("TEXTO:\n" + p.text)
        tables = p.tables_as_text()
        if tables:
            parts.append("TABELAS DETECTADAS:\n" + tables)
    image_pages = [p.number for p in extraction.pages if p.image]
    if image_pages:
        parts.append(
            "\nImagens anexas, na ordem, correspondem às páginas: "
            + ", ".join(map(str, image_pages))
        )
    return "\n".join(parts)


def interpret_document(
    extraction: ExtractionOutput, supplier_name: str | None = None
) -> AIExtractionResult:
    from agno.media import Image

    from app.agents.price_table_agent import build_price_table_agent

    prompt = build_prompt(extraction, supplier_name)
    images = [Image(content=p.image) for p in extraction.pages if p.image]
    try:
        agent = build_price_table_agent()
        response = agent.run(prompt, images=images or None)
    except Exception as e:  # noqa: BLE001
        msg = str(e)
        logger.exception("Falha na chamada ao Gemini")
        if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "rate" in msg.lower():
            raise AIRateLimitError("Limite de uso da API de IA atingido; tente mais tarde") from e
        raise AIInterpretationError("Falha ao consultar o serviço de IA") from e

    # O Agno pode devolver a execução com status de erro sem levantar exceção
    status = str(getattr(getattr(response, "status", None), "value", "")).upper()
    if status == "ERROR":
        cause = str(getattr(response, "error_cause", "") or getattr(response, "content", ""))
        logger.error("Execução do agente retornou erro: %s", cause[:300])
        if "429" in cause or "RESOURCE_EXHAUSTED" in cause:
            raise AIRateLimitError("Limite de uso da API de IA atingido; tente mais tarde")
        if "API_KEY_INVALID" in cause or "API key" in cause:
            raise AIInterpretationError("Chave da API de IA inválida ou sem permissão")
        raise AIInterpretationError("Falha ao consultar o serviço de IA")

    content = getattr(response, "content", None)
    if isinstance(content, AIExtractionResult):
        return content
    try:
        if isinstance(content, dict):
            return AIExtractionResult.model_validate(content)
        if isinstance(content, str):
            return AIExtractionResult.model_validate_json(content)
    except ValidationError as e:
        raise AIInterpretationError("Resposta da IA fora do schema esperado") from e
    raise AIInterpretationError("A IA não retornou uma resposta estruturada")
