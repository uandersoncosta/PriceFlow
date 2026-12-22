import io

import pytest
from openpyxl import load_workbook

from app.schemas.extraction import AICorrection, AIExtractionResult, AIPriceItem
from app.services import ai_interpreter
from app.services.ai_interpreter import AIInterpretationError
from tests.conftest import make_pdf

API = "/api/v1"


def _it(code, name, var, price, page, **kw):
    return AIPriceItem(
        product_code=code, product_name=name, variation=var, price_text=price,
        source_page=page, source_text=f"{code} {var} {price}", confidence=0.95, **kw,
    )


def case_result(*_a, **_k) -> AIExtractionResult:
    return AIExtractionResult(
        supplier_name="Oficina Modelo Móveis",
        table_number="27",
        valid_from="01/12/2026",
        items=[
            _it("JAT-01", "Jatobá", "Grade 1", "R$ 4.200,00", 2),
            _it("JAT-02", "Jatobá", "Grade 1", "R$ 4.200,00", 2),
            _it("JAT-02", "Jatobá", "Grade 2", "R$ 1.389,00", 2),
            _it("JAT-02", "Jatobá", "Grade 3", "R$ 4.600,00", 2),
            _it("JAT-02", "Jatobá", "Grade 4", "R$ 4.800,00", 2),
            _it("CAM-01", "Cama", "Couro", "R$ 7.490,00", 3),
            _it("QUA-45", "Quadro", "Travertino", "R$ 2.100,00", 3,
                price_condition="Saída de linha em 31/03/2027"),
            _it("ALE-65", "Aparador", "Freijó", "R$ 3.300,00", 3,
                price_condition="Preço promocional até 31/01/2027"),
            _it("JUC-01", "Juçara", None, "R$ 990,00", 5),
            _it("CAL-01", "Calçadeira", None, "sob consulta", 5),
        ],
        corrections=[
            AICorrection(product_code="CAM-01", variation="Couro",
                         printed_price_text="R$ 7.490,00", corrected_price_text="R$ 7.940,00",
                         source_page=3, evidence="CAM-01 couro R$ 7.940,00"),
        ],
    )


def upload(client, supplier_id, data, name="tabela.pdf", ctype="application/pdf"):
    return client.post(
        f"{API}/documents",
        data={"supplier_id": str(supplier_id)},
        files={"file": (name, data, ctype)},
    )


@pytest.fixture
def mock_ai(monkeypatch):
    monkeypatch.setattr(ai_interpreter, "interpret_document", case_result)


def test_supplier_crud(client):
    assert client.post(f"{API}/suppliers", json={"name": "A"}).status_code == 422
    r = client.post(f"{API}/suppliers", json={"name": "Forn X", "tax_id": "12.345.678/0001-90"})
    assert r.status_code == 201 and r.json()["tax_id"] == "12345678000190"
    assert client.post(f"{API}/suppliers", json={"name": "Y", "tax_id": "12345678000190"}).status_code in (409, 422)
    assert len(client.get(f"{API}/suppliers").json()) == 1
    assert client.get(f"{API}/suppliers/999").status_code == 404


def test_upload_validation(client, supplier, case_pdf):
    sid = supplier["id"]
    assert upload(client, 999, case_pdf).status_code == 404
    assert upload(client, sid, case_pdf, name="x.txt").status_code == 400
    assert upload(client, sid, case_pdf, ctype="text/plain").status_code == 400
    assert upload(client, sid, b"").status_code == 400
    assert upload(client, sid, b"not a pdf at all").status_code == 400


def test_upload_too_large(client, supplier, case_pdf, monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "max_upload_mb", 0)
    assert upload(client, supplier["id"], case_pdf).status_code == 413


def test_full_flow(client, supplier, case_pdf, mock_ai):
    r = upload(client, supplier["id"], case_pdf)
    assert r.status_code == 202
    doc_id = r.json()["document_id"]

    # duplicado
    assert upload(client, supplier["id"], case_pdf).status_code == 409

    doc = client.get(f"{API}/documents/{doc_id}").json()
    assert doc["status"] == "COMPLETED_WITH_REVIEW"
    assert doc["table_number"] == "27" and doc["valid_from"] == "2026-12-01"
    assert doc["total_items"] == 10 and doc["page_count"] == 5

    items = client.get(f"{API}/documents/{doc_id}/items", params={"page_size": 100}).json()
    by = {(i["product_code"], i["variation"]): i for i in items["items"]}

    jat = by[("JAT-02", "Grade 2")]
    assert jat["needs_review"] and float(jat["price"]) == 1389.0 and "discrepante" in jat["review_reason"]

    cam = by[("CAM-01", "Couro")]
    assert float(cam["price"]) == 7940.0 and "Correção" in cam["review_reason"]
    detail = client.get(f"{API}/products/{cam['id']}").json()
    assert detail["extracted_data"]["printed_price"] == "7490.00"

    assert "Saída de linha" in by[("QUA-45", "Travertino")]["price_condition"]
    assert by[("QUA-45", "Travertino")]["needs_review"]
    assert by[("ALE-65", "Freijó")]["needs_review"]
    # página 5 (sem camada de texto) extraída via leitura visual
    assert by[("JUC-01", None)]["source_page"] == 5
    cal = by[("CAL-01", None)]
    assert cal["price"] is None and cal["price_status"] == "ON_REQUEST"

    # consulta/filtros
    r = client.get(f"{API}/products", params={"search": "jat-02", "page_size": 2}).json()
    assert r["total"] == 4 and len(r["items"]) == 2 and r["pages"] == 2
    assert client.get(f"{API}/products", params={"supplier_id": 999}).json()["total"] == 0
    assert client.get(f"{API}/products", params={"review_status": "BOGUS"}).status_code == 422


def test_review_flow_and_status(client, supplier, case_pdf, mock_ai):
    doc_id = upload(client, supplier["id"], case_pdf).json()["document_id"]
    pending = client.get(f"{API}/products", params={"needs_review": True, "page_size": 100}).json()["items"]
    assert pending

    pid = pending[0]["id"]
    bad = client.patch(f"{API}/products/{pid}/review", json={"action": "CORRECT", "price": "10.00"})
    assert bad.status_code == 422  # justificativa obrigatória
    assert client.patch(f"{API}/products/9999/review", json={"action": "APPROVE"}).status_code == 404

    for p in pending:
        r = client.patch(
            f"{API}/products/{p['id']}/review",
            json={"action": "CORRECT", "price": "4400.00", "review_note": "Conferido", "reviewer": "ana"}
            if p["id"] == pid
            else {"action": "APPROVE", "reviewer": "ana"},
        )
        assert r.status_code == 200
    detail = client.get(f"{API}/products/{pid}").json()
    assert detail["review_status"] == "CORRECTED" and float(detail["price"]) == 4400.0
    assert detail["reviews"][0]["previous_value"]["price"] is not None
    assert detail["reviews"][0]["reviewer"] == "ana"
    assert client.get(f"{API}/documents/{doc_id}").json()["status"] == "COMPLETED"
    assert client.get(f"{API}/dashboard/summary").json()["items_pending_review"] == 0


def test_export(client, supplier, case_pdf, mock_ai):
    upload(client, supplier["id"], case_pdf)
    other = client.post(f"{API}/suppliers", json={"name": "Outro"}).json()
    r = client.get(f"{API}/products/export")
    assert r.status_code == 200 and "spreadsheetml" in r.headers["content-type"]
    wb = load_workbook(io.BytesIO(r.content))
    ws = wb["Preços"]
    assert ws.max_row == 11 and ws.freeze_panes == "A2" and ws.auto_filter.ref
    assert "Documentos" in wb.sheetnames
    headers = [c.value for c in ws[1]]
    assert {"Fornecedor", "Produto", "Variação", "Preço", "Observação", "Status da conferência"} <= set(headers)
    r2 = client.get(f"{API}/products/export", params={"supplier_id": other["id"]})
    assert load_workbook(io.BytesIO(r2.content))["Preços"].max_row == 1


def test_ai_failure_marks_failed(client, supplier, case_pdf, monkeypatch):
    def boom(*a, **k):
        raise AIInterpretationError("Falha ao consultar o serviço de IA")

    monkeypatch.setattr(ai_interpreter, "interpret_document", boom)
    doc_id = upload(client, supplier["id"], case_pdf).json()["document_id"]
    doc = client.get(f"{API}/documents/{doc_id}").json()
    assert doc["status"] == "FAILED" and "IA" in doc["processing_error"]


def test_corrupted_pdf_fails(client, supplier, mock_ai):
    doc_id = upload(client, supplier["id"], b"%PDF-1.4 garbage").json()["document_id"]
    doc = client.get(f"{API}/documents/{doc_id}").json()
    assert doc["status"] == "FAILED" and doc["processing_error"]


def test_unexpected_error_is_generic(client, supplier, case_pdf, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("segredo interno /etc/passwd")

    monkeypatch.setattr(ai_interpreter, "interpret_document", boom)
    doc_id = upload(client, supplier["id"], case_pdf).json()["document_id"]
    doc = client.get(f"{API}/documents/{doc_id}").json()
    assert doc["status"] == "FAILED" and "segredo" not in doc["processing_error"]


def test_bulk_approve(client, supplier, case_pdf, mock_ai):
    doc_id = upload(client, supplier["id"], case_pdf).json()["document_id"]
    pending = client.get(f"{API}/products", params={"needs_review": True, "page_size": 100}).json()["items"]
    ids = [p["id"] for p in pending]
    assert len(ids) >= 2

    # aprova todos os sinalizados em massa (mais um id inexistente)
    r = client.post(
        f"{API}/products/review/bulk-approve",
        json={"ids": ids + [99999], "reviewer": "joao"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["approved"] == len(ids)
    assert body["skipped_ids"] == [99999]

    # repetir a aprovação ignora todos (já aprovados)
    r2 = client.post(f"{API}/products/review/bulk-approve", json={"ids": ids})
    assert r2.status_code == 200 and r2.json()["approved"] == 0 and len(r2.json()["skipped_ids"]) == len(ids)

    # histórico criado e documento passa para COMPLETED
    detail = client.get(f"{API}/products/{ids[0]}").json()
    assert detail["review_status"] == "APPROVED" and detail["reviews"][0]["reviewer"] == "joao"
    assert client.get(f"{API}/documents/{doc_id}").json()["status"] == "COMPLETED"


def test_document_not_found(client):
    assert client.get(f"{API}/documents/99").status_code == 404
    assert client.get(f"{API}/documents/99/items").status_code == 404
