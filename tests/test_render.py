"""Rendering tests: every template compiles cleanly across a matrix of edge-case invoices."""

from __future__ import annotations

import base64
import copy
import io
import json
from pathlib import Path
from typing import Any

import pytest
from PIL import Image
from pypdf import PdfReader

from invoice_generator.domain.models import InvoiceIn
from invoice_generator.rendering import registry
from invoice_generator.rendering.formatting import Formatter
from invoice_generator.rendering.render_model import build
from invoice_generator.rendering.renderer import Renderer

SAMPLE = json.loads((Path(__file__).parent.parent / "src/invoice_generator/sample_invoice.json").read_text())
TEMPLATE_IDS = list(registry.manifests())
INJECTION = "#set page(fill: red) $x^2$ [a] *b* _c_ @ref <lbl> \\ `code` // nope"


@pytest.fixture(scope="module")
def renderer() -> Renderer:
    """Return a strict renderer shared by the module (fonts load once)."""
    return Renderer(strict=True)


def _logo_data_url(width: int, height: int) -> str:
    """Return a PNG data URL of a solid rectangle with the given dimensions."""
    out = io.BytesIO()
    Image.new("RGB", (width, height), (40, 80, 160)).save(out, format="PNG")
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()


def _variant(name: str) -> dict[str, Any]:
    """Build one edge-case invoice from the sample."""
    data = copy.deepcopy(SAMPLE)
    if name == "empty":
        return {}
    if name == "long":
        data["items"] = [
            {
                "id": f"x{i}",
                "name": f"Line item {i} with a fairly long descriptive name",
                "quantity": str(i % 7 + 1),
                "unit_price": f"{i * 37.5:.2f}",
                "description": "Detail line" if i % 3 == 0 else "",
                "tax_ids": ["cgst9", "sgst9"],
            }
            for i in range(80)
        ]
    elif name == "inclusive":
        data["prices_include_tax"] = True
        data["cash_rounding"] = "1"
    elif name == "jpy":
        data.update(currency="JPY", locale="ja_JP", upi_id="", taxes=[{"id": "t", "label": "JCT", "rate": "10"}])
        for item in data["items"]:
            item["tax_ids"] = ["t"]
    elif name == "logo-wide":
        data["logo"] = _logo_data_url(900, 160)
    elif name == "logo-tall":
        data["logo"] = _logo_data_url(200, 400)
    elif name == "all-options":
        data["style"]["options"] = {o.id: True for m in registry.manifests().values() for o in m.options}
        data["style"].update(density="compact", paper="us-letter", date_style="iso", currency_display="code")
        data.update(amount_paid="50000", stamp="PAID")
    elif name == "no-options":
        data["style"]["options"] = {o.id: False for m in registry.manifests().values() for o in m.options}
        data.update(payment_details=[], notes="", terms="", footer="", reference="", due_date="", stamp="DRAFT")
    elif name == "injection":
        data["buyer"]["name"] = INJECTION
        data["items"][1]["description"] = INJECTION
    return data


VARIANTS = [
    "sample",
    "empty",
    "long",
    "inclusive",
    "jpy",
    "logo-wide",
    "logo-tall",
    "all-options",
    "no-options",
    "injection",
]


@pytest.mark.parametrize("variant", VARIANTS)
@pytest.mark.parametrize("template_id", TEMPLATE_IDS)
def test_template_renders_without_warnings(renderer: Renderer, template_id: str, variant: str) -> None:
    """Each template × variant compiles to a PDF/A-2b with no Typst warnings."""
    data = _variant(variant)
    data.setdefault("style", {})["template_id"] = template_id
    result = build(InvoiceIn.model_validate(data))
    pdf = renderer.render(result.model, result.assets, "pdf", pdf_standard="a-2b")[0]
    reader = PdfReader(io.BytesIO(pdf))
    assert len(reader.pages) >= 1
    if variant == "long":
        assert len(reader.pages) >= 2


@pytest.mark.parametrize("template_id", TEMPLATE_IDS)
def test_user_text_is_never_interpreted_as_markup(renderer: Renderer, template_id: str) -> None:
    """Typst syntax in user input is printed literally, not executed."""
    data = _variant("injection")
    data["style"]["template_id"] = template_id
    result = build(InvoiceIn.model_validate(data))
    pdf = renderer.render(result.model, result.assets, "pdf")[0]
    text = " ".join(page.extract_text() for page in PdfReader(io.BytesIO(pdf)).pages)
    assert "x^2" in text and "@ref" in text and "<lbl>" in text


def test_sample_totals_appear_in_pdf(renderer: Renderer) -> None:
    """The computed total is printed on the PDF."""
    result = build(InvoiceIn.model_validate(SAMPLE))
    pdf = renderer.render(result.model, result.assets, "pdf")[0]
    text = PdfReader(io.BytesIO(pdf)).pages[0].extract_text()
    assert "₹2,32,923.86" in text
    assert "INV-2026-0042" in text


def test_svg_and_png_previews(renderer: Renderer) -> None:
    """Previews come back as one SVG or PNG per page."""
    result = build(InvoiceIn.model_validate(SAMPLE))
    svg = renderer.render(result.model, result.assets, "svg")
    png = renderer.render(result.model, result.assets, "png", ppi=30)
    assert svg[0].lstrip().startswith(b"<svg")
    assert png[0].startswith(b"\x89PNG")
    assert len(svg) == len(png)


def test_custom_accent_is_darkened_for_contrast() -> None:
    """A pale custom accent is darkened until it is readable on white."""
    data = copy.deepcopy(SAMPLE)
    data["style"]["accent"] = "#FFE680"
    result = build(InvoiceIn.model_validate(data))
    assert result.model["style"]["accent"] != "#FFE680"
    assert any("darkened" in w for w in result.warnings)


def test_plain_template_ignores_custom_accent() -> None:
    """The Plain template is always monochrome."""
    data = copy.deepcopy(SAMPLE)
    data["style"].update(template_id="plain", accent="#FF0000")
    assert build(InvoiceIn.model_validate(data)).model["style"]["accent"] == "#111111"


def test_formatter_locales() -> None:
    """Money, quantities and words follow the document locale."""
    from decimal import Decimal

    inr = Formatter("INR", "en_IN")
    assert inr.money(Decimal("141170")) == "₹1,41,170.00"
    assert inr.number(Decimal("1.500")) == "1.5"
    assert inr.amount_in_words(Decimal("100")) == "One hundred rupees only"
    eur = Formatter("EUR", "de_DE", currency_display="code")
    assert "EUR" in eur.money(Decimal("1234.5"))
    assert Formatter("USD", "not-a-locale").money(Decimal("1")) == "$1.00"
