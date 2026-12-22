from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env", extra="ignore", populate_by_name=True
    )

    app_name: str = "PriceFlow API"
    api_prefix: str = "/api/v1"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    database_url: str = f"sqlite:///{(BASE_DIR / 'priceflow.db').as_posix()}"
    storage_dir: Path = BASE_DIR / "storage" / "documents"

    # Upload / PDF
    max_upload_mb: int = 20
    max_pdf_pages: int = 50
    min_page_text_chars: int = 50
    ocr_dpi: int = 200
    ocr_lang: str = "por+eng"
    tesseract_cmd: str | None = None
    max_concurrent_processing: int = 3

    # IA (Gemini via Agno). A chave fica apenas no backend.
    gemini_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("API_GEMINI", "GEMINI_API_KEY", "GOOGLE_API_KEY"),
    )
    gemini_model: str = "gemini-2.5-flash"
    gemini_temperature: float = 0.0
    gemini_timeout_seconds: int = 180
    gemini_retries: int = 2

    # Validação determinística (configuráveis)
    min_confidence: float = 0.7
    outlier_ratio: float = 2.0
    outlier_min_group: int = 3
    # APPLY: aplica o preço da seção de correções (original preservado e item em revisão)
    # REVIEW: mantém o preço impresso e apenas sinaliza a correção
    correction_precedence: str = "APPLY"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
