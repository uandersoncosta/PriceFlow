import os
import tempfile
from pathlib import Path

_tmp = Path(tempfile.mkdtemp(prefix="priceflow_test_"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_tmp / 'test.db').as_posix()}"
os.environ["STORAGE_DIR"] = str(_tmp / "docs")
os.environ["API_GEMINI"] = "test-key"

import pymupdf as fitz  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db.base import Base  # noqa: E402
from app.db.session import engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def _clean_db():
    from app.db import models  # noqa: F401

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def supplier(client):
    r = client.post("/api/v1/suppliers", json={"name": "Oficina Modelo MÃ³veis"})
    assert r.status_code == 201
    return r.json()


def make_pdf(pages: list[str]) -> bytes:
    doc = fitz.open()
    for text in pages:
        page = doc.new_page()
        if text:
            page.insert_text((50, 72), text, fontsize=10)
    data = doc.tobytes()
    doc.close()
    return data


CASE_PAGES = [
    "Oficina Modelo Moveis - Tabela de precos no 27 - vigencia 01/12/2026 " + "x" * 60,
    "ESTOFADOS JAT-02 Grade 1 R$ 4.200,00 Grade 2 R$ 1.389,00 Grade 3 R$ 4.600,00 Grade 4 R$ 4.800,00 Couro R$ 5.900,00",
    "CAM-01 Couro R$ 7.490,00 QUA-45 Travertino R$ 2.100,00 ALE-65 Freijo R$ 3.300,00 "
    "Correcoes desta edicao: CAM-01 couro R$ 7.940,00",
    "pagina 4 " + "y" * 60,
    "",  # pÃ¡gina 5: digitalizada (sem camada de texto)
]


@pytest.fixture
def case_pdf() -> bytes:
    return make_pdf(CASE_PAGES)
