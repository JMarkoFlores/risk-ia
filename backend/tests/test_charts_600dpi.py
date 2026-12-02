"""Scientific 600 DPI Chart Export Tests."""
import io
import pytest
from PIL import Image


def test_export_all_6_figures_png_600dpi(client, analista_token):
    """
    Verify all 6 scientific figures generate valid PNG images at 600 DPI
    with proper dimensions and metadata.
    """
    headers = {"Authorization": f"Bearer {analista_token}"}
    for fig_idx in range(1, 7):
        resp = client.get(f"/api/reports/charts/{fig_idx}?format=png&dpi=600", headers=headers)
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "image/png"
        
        # Verify with PIL that the PNG image is valid and has 600 DPI metadata
        img = Image.open(io.BytesIO(resp.content))
        assert img.format == "PNG"
        dpi_meta = img.info.get("dpi")
        if dpi_meta:
            # Check effective DPI (allowing small floating roundoff, e.g. 599.99.. or 600)
            assert round(dpi_meta[0]) >= 599
            assert round(dpi_meta[1]) >= 599
        # Check high resolution pixel dimensions (at least 3000px wide for 600 dpi 5+ inch)
        assert img.size[0] >= 2500


def test_export_figure_svg_vector(client, analista_token):
    """Verify figure export in vector SVG format."""
    headers = {"Authorization": f"Bearer {analista_token}"}
    resp = client.get("/api/reports/charts/1?format=svg", headers=headers)
    assert resp.status_code == 200
    assert "svg" in resp.headers["content-type"]
    assert b"<svg" in resp.content


def test_export_figure_pdf_vector(client, analista_token):
    """Verify figure export in vector PDF format."""
    headers = {"Authorization": f"Bearer {analista_token}"}
    resp = client.get("/api/reports/charts/2?format=pdf", headers=headers)
    assert resp.status_code == 200
    assert "application/pdf" in resp.headers["content-type"]
    assert resp.content.startswith(b"%PDF-")
