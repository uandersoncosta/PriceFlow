import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import dashboard, documents, products, suppliers
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.db.session import init_db
from app.services.document_processor import mark_interrupted_documents

settings = get_settings()
setup_logging(settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    init_db()
    n = mark_interrupted_documents()
    if n:
        logger.warning("%s documento(s) interrompido(s) marcados como FAILED", n)
    yield


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["*"],
)

for r in (suppliers.router, documents.router, products.router, dashboard.router):
    app.include_router(r, prefix=settings.api_prefix)


@app.exception_handler(HTTPException)
async def _http_error(_: Request, exc: HTTPException):
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)


@app.exception_handler(Exception)
async def _unexpected(_: Request, exc: Exception):
    logger.exception("Erro não tratado")
    return JSONResponse({"detail": "Erro interno do servidor"}, status_code=500)


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}
