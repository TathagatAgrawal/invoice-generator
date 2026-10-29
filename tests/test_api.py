"""HTTP API tests using FastAPI's test client."""

from __future__ import annotations

from fastapi.testclient import TestClient

from invoice_generator.app import create_app, sample_invoice

client = TestClient(create_app())


def test_health_and_index() -> None:
    """The health endpoint and the editor page respond."""
    assert client.get("/healthz").json() == {"status": "ok"}
    page = client.get("/")
    assert page.status_code == 200
    assert "Invoice Generator" in page.text


def test_templates_listing() -> None:
    """All nine templates are listed with their customisation options."""
    templates = client.get("/api/templates").json()
    ids = [t["id"] for t in templates]
    assert ids[0] == "meridian"
    assert set(ids) == {"meridian", "plain", "brief", "ledger", "heritage", "atelier", "monolith", "slate", "grid"}
    assert all(t["swatches"] and t["font_pairings"] and t["options"] for t in templates)


def test_thumbnail() -> None:
    """Template thumbnails are PNG images; unknown templates are 404."""
    response = client.get("/api/templates/plain/thumbnail.png")
    assert response.headers["content-type"] == "image/png"
    assert client.get("/api/templates/nope/thumbnail.png").status_code == 404


def test_preview_returns_pages_and_totals() -> None:
    """A preview returns SVG data URLs, totals and per-line amounts."""
    body = client.post("/api/preview", json={"invoice": sample_invoice()}).json()
    assert body["page_count"] == len(body["pages"]) >= 1
    assert body["pages"][0]["src"].startswith("data:image/svg+xml;base64,")
    assert body["totals"][-1]["value"] == "₹2,32,923.86"
    assert body["line_amounts"]["i2"] == "₹81,000.00"


def test_preview_tolerates_half_typed_input() -> None:
    """Blank and invalid numbers never break the live preview."""
    invoice = {
        "items": [{"id": "a", "name": "Thing", "quantity": "", "unit_price": "12.5x"}],
        "discount_type": "percent",
    }
    assert client.post("/api/preview", json={"invoice": invoice}).status_code == 200


def test_pdf_download() -> None:
    """The PDF endpoint returns an attachment named after the number and client."""
    response = client.post("/api/pdf", json=sample_invoice())
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")
    assert 'filename="INV-2026-0042_Globex-Technologies-Pvt-Ltd.pdf"' in response.headers["content-disposition"]


def test_rejects_float_free_validation_errors() -> None:
    """Structurally invalid requests get a 422 with details."""
    response = client.post("/api/pdf", json={"items": "not a list"})
    assert response.status_code == 422
