"""Reports (PDF, Word, Excel) Integration Tests."""
import pytest


def test_pdf_report_generation(client, analista_token):
    """Test generating and downloading executive PDF report."""
    headers = {"Authorization": f"Bearer {analista_token}"}
    resp = client.get("/api/reports/pdf", headers=headers)
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF-")


def test_word_report_generation(client, analista_token):
    """Test generating and downloading executive Word (.docx) report."""
    headers = {"Authorization": f"Bearer {analista_token}"}
    resp = client.get("/api/reports/word", headers=headers)
    assert resp.status_code == 200
    assert "wordprocessingml" in resp.headers["content-type"]
    assert len(resp.content) > 1000  # Valid docx zip archive


def test_excel_export_table_1(client, analista_token):
    """Test exporting Table 1 (Risk Inventory) to Excel."""
    headers = {"Authorization": f"Bearer {analista_token}"}
    resp = client.get("/api/reports/excel/1", headers=headers)
    assert resp.status_code == 200
    assert "spreadsheetml" in resp.headers["content-type"]
    assert len(resp.content) > 1000
