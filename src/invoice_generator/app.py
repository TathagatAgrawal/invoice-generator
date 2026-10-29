"""FastAPI application: the JSON API for previews and PDFs, plus the static editor UI.

This MVP is stateless on the server. The browser keeps the invoice being edited (and the
business details) in local storage and posts the whole invoice for every preview or download.
"""

from __future__ import annotations

import base64
import json
import re
from functools import cache
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from invoice_generator.domain.models import InvoiceIn
from invoice_generator.rendering import registry
from invoice_generator.rendering.render_model import build
from invoice_generator.rendering.renderer import FONTS_DIR, Renderer, RenderError

PACKAGE_DIR = Path(__file__).parent
WEB_DIR = PACKAGE_DIR / "web"
SAMPLE_PATH = PACKAGE_DIR / "sample_invoice.json"


class PreviewRequest(BaseModel):
    """A preview request: the invoice plus the desired page image format."""

    invoice: InvoiceIn
    format: Literal["svg", "png"] = "svg"


class PreviewPage(BaseModel):
    """One rendered page, as a data URL ready for an ``<img>`` element."""

    src: str


class PreviewResponse(BaseModel):
    """Rendered pages plus everything the editor shows next to the form."""

    pages: list[PreviewPage]
    page_count: int
    warnings: list[str]
    totals: list[dict[str, Any]]
    line_amounts: dict[str, str]


@cache
def renderer() -> Renderer:
    """Return the process-wide renderer (fonts are loaded once)."""
    return Renderer()


def sample_invoice() -> dict[str, Any]:
    """Return the bundled sample invoice as a dictionary."""
    return json.loads(SAMPLE_PATH.read_text())


def _filename(invoice: InvoiceIn) -> str:
    """Build a safe download file name such as ``INV-2026-0042_Globex.pdf``."""
    parts = [invoice.number.strip() or "invoice", invoice.buyer.name.strip()]
    stem = "_".join(p for p in parts if p)
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip("-") or "invoice"
    return f"{stem[:80]}.pdf"


def _render(invoice: InvoiceIn, fmt: Literal["pdf", "svg", "png"], **kwargs: Any) -> tuple[list[bytes], Any]:
    """Build and render an invoice, mapping render failures to HTTP 422."""
    result = build(invoice)
    try:
        pages = renderer().render(result.model, result.assets, fmt, **kwargs)
    except RenderError as exc:
        raise HTTPException(status_code=422, detail=f"Could not render invoice: {exc}") from exc
    return pages, result


def create_app() -> FastAPI:
    """Create the FastAPI application with API routes and the static UI."""
    app = FastAPI(title="Invoice Generator", version="0.1.0")

    @app.get("/api/templates")
    def list_templates() -> list[dict[str, Any]]:
        """List templates with their swatches, font pairings and options."""
        return [m.model_dump() for m in registry.manifests().values()]

    @app.get("/api/templates/{template_id}/thumbnail.png")
    def template_thumbnail(template_id: str) -> Response:
        """Render the first page of the sample invoice with a template's defaults."""
        if template_id not in registry.manifests():
            raise HTTPException(status_code=404, detail="Unknown template")
        invoice = InvoiceIn.model_validate(sample_invoice())
        invoice.style.template_id = template_id
        pages, _ = _render(invoice, "png", ppi=40)
        return Response(pages[0], media_type="image/png", headers={"Cache-Control": "public, max-age=3600"})

    @app.get("/api/sample")
    def get_sample() -> dict[str, Any]:
        """Return the sample invoice used by the "Load sample" button."""
        return sample_invoice()

    @app.post("/api/preview")
    def preview(request: PreviewRequest) -> PreviewResponse:
        """Render the invoice to page images for the live preview."""
        pages, result = _render(request.invoice, request.format, ppi=144)
        mime = "image/svg+xml" if request.format == "svg" else "image/png"
        return PreviewResponse(
            pages=[PreviewPage(src=f"data:{mime};base64,{base64.b64encode(p).decode()}") for p in pages],
            page_count=len(pages),
            warnings=result.warnings,
            totals=result.model["totals"],
            line_amounts=result.line_amounts,
        )

    @app.post("/api/pdf")
    def pdf(invoice: InvoiceIn) -> Response:
        """Render the invoice to an archival PDF/A-2b file for download."""
        pages, _ = _render(invoice, "pdf", pdf_standard="a-2b")
        return Response(
            pages[0],
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{_filename(invoice)}"'},
        )

    @app.get("/healthz")
    def health() -> dict[str, str]:
        """Liveness probe."""
        return {"status": "ok"}

    app.mount("/fonts", StaticFiles(directory=FONTS_DIR), name="fonts")
    app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")

    @app.get("/")
    def index() -> FileResponse:
        """Serve the editor UI."""
        return FileResponse(WEB_DIR / "index.html")

    return app


app = create_app()
