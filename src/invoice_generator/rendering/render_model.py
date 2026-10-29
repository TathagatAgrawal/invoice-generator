"""Build the render model: the presentation-ready JSON a Typst template receives.

The builder runs the calculation engine, formats every value for the document's locale and
prepares binary assets (logo, payment QR code). Templates only lay out what they are given.
The shape is documented in ``design/09-pdf-rendering.md`` section 4.
"""

from __future__ import annotations

import base64
import binascii
import io
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from PIL import Image, UnidentifiedImageError

from invoice_generator.domain.calc import CalcInput, CalcLine, CalcResult, Discount, TaxComponent, calculate
from invoice_generator.domain.models import InvoiceIn, ItemIn, Party
from invoice_generator.domain.money import ZERO, parse_decimal
from invoice_generator.rendering import qr, registry
from invoice_generator.rendering.formatting import Formatter, parse_date

SCHEMA_VERSION = 1
MAX_LOGO_BYTES = 3 * 1024 * 1024
MAX_LOGO_EDGE = 1600

LABELS = {
    "bill_to": "Bill to",
    "from": "From",
    "issue_date": "Issue date",
    "due_date": "Due date",
    "reference": "Reference",
    "number": "No.",
    "item": "Description",
    "code": "Code",
    "qty": "Qty",
    "unit_price": "Rate",
    "discount": "Disc.",
    "tax": "Tax",
    "amount": "Amount",
    "subtotal": "Subtotal",
    "total": "Total",
    "amount_due": "Amount due",
    "balance_due": "Balance due",
    "notes": "Notes",
    "terms": "Terms & conditions",
    "payment": "Payment details",
    "page": "Page",
    "of": "of",
    "continued": "continued",
    "amount_in_words": "Amount in words",
    "authorised_signatory": "Authorised signatory",
    "for": "For",
}


@dataclass
class BuildResult:
    """The render model plus the computed totals, asset files and any warnings."""

    model: dict[str, Any]
    calc: CalcResult
    assets: dict[str, bytes] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    line_amounts: dict[str, str] = field(default_factory=dict)


def _blank_item(item: ItemIn) -> bool:
    """Return True for an untouched row (no name, no price) that should not be rendered."""
    return not item.name.strip() and not parse_decimal(item.unit_price)


def _discount(kind: str, raw: str) -> Discount | None:
    """Convert a UI discount (type + value string) into a calculation ``Discount``."""
    value = parse_decimal(raw)
    if kind == "none" or not value:
        return None
    return Discount("percent" if kind == "percent" else "amount", value)


def _lines(text: str) -> list[str]:
    """Split multi-line user text into trimmed non-empty lines."""
    return [line.strip() for line in text.splitlines() if line.strip()]


def _party(party: Party) -> dict[str, Any]:
    """Convert a party into its printed form."""
    return {
        "name": party.name.strip() or None,
        "secondary_name": party.secondary_name.strip() or None,
        "address_lines": _lines(party.address),
        "contact_lines": [v.strip() for v in (party.email, party.phone, party.website) if v.strip()],
        "ids": [{"label": t.label.strip(), "value": t.value.strip()} for t in party.tax_ids if t.value.strip()],
    }


def _logo(data_url: str | None, warnings: list[str]) -> tuple[bytes, float] | None:
    """Decode a ``data:`` URL logo, re-encode it as PNG and return it with its aspect ratio."""
    if not data_url:
        return None
    try:
        payload = base64.b64decode(data_url.split(",", 1)[1], validate=True)
        if len(payload) > MAX_LOGO_BYTES:
            warnings.append("Logo is larger than 3 MB and was ignored.")
            return None
        with Image.open(io.BytesIO(payload)) as image:
            image.load()
            converted = image.convert("RGBA")
    except (IndexError, binascii.Error, UnidentifiedImageError, OSError, Image.DecompressionBombError):
        warnings.append("Logo could not be read; use a PNG, JPEG or WebP image.")
        return None
    bbox = converted.getbbox()
    if bbox:
        converted = converted.crop(bbox)
    converted.thumbnail((MAX_LOGO_EDGE, MAX_LOGO_EDGE))
    out = io.BytesIO()
    converted.save(out, format="PNG", optimize=True)
    return out.getvalue(), converted.width / max(converted.height, 1)


def build(invoice: InvoiceIn) -> BuildResult:
    """Calculate ``invoice`` and assemble its render model and assets."""
    style, warnings = registry.normalise(invoice.style)
    opts = style.options
    fmt = Formatter(invoice.currency, invoice.locale, style.date_style, style.currency_display)
    taxes = {t.id: TaxComponent(t.label.strip() or "Tax", parse_decimal(t.rate) or ZERO) for t in invoice.taxes}

    # Collect billable lines and the section each belongs to.
    calc_lines: list[CalcLine] = []
    placed: list[tuple[str | None, ItemIn]] = []
    sections: dict[str, ItemIn] = {}
    current_section: str | None = None
    for item in invoice.items:
        if item.kind == "section":
            current_section = item.id
            sections[item.id] = item
            continue
        if _blank_item(item):
            continue
        calc_lines.append(
            CalcLine(
                key=item.id,
                quantity=parse_decimal(item.quantity, Decimal(1)) or ZERO,
                unit_price=parse_decimal(item.unit_price) or ZERO,
                section_key=current_section,
                discount=_discount(item.discount_type, item.discount_value),
                taxes=tuple(taxes[tid] for tid in item.tax_ids if tid in taxes),
            )
        )
        placed.append((current_section, item))

    calc = calculate(
        CalcInput(
            currency=fmt.currency,
            lines=tuple(calc_lines),
            rounding_mode=invoice.rounding_mode,
            tax_rounding=invoice.tax_rounding,
            prices_include_tax=invoice.prices_include_tax,
            document_discount=_discount(invoice.discount_type, invoice.discount_value),
            cash_rounding=parse_decimal(invoice.cash_rounding, None),
            amount_paid=parse_decimal(invoice.amount_paid) or ZERO,
        )
    )
    warnings.extend(calc.warnings)

    any_code = any(item.code.strip() for _, item in placed)
    any_discount = any(calc.lines[item.id].line_discount for _, item in placed)
    any_tax = any(line.taxes for line in calc_lines)
    columns = {
        "number": opts.get("show_item_numbers", True),
        "code": opts.get("show_codes", False) and any_code,
        "quantity": opts.get("show_quantity", True),
        "unit_price": opts.get("show_quantity", True),
        "discount": any_discount,
        "tax": opts.get("show_tax_column", False) and any_tax,
        "amount": True,
    }

    groups: list[dict[str, Any]] = []
    for index, (section_key, item) in enumerate(placed, start=1):
        if not groups or groups[-1]["key"] != section_key:
            section = sections.get(section_key) if section_key else None
            groups.append(
                {
                    "key": section_key,
                    "title": (section.name.strip() or None) if section else None,
                    "subtotal": fmt.money(calc.sections[section_key])
                    if section is not None and section.show_subtotal
                    else None,
                    "rows": [],
                }
            )
        result = calc.lines[item.id]
        item_taxes = [taxes[tid] for tid in item.tax_ids if tid in taxes]
        discount_text = None
        if result.line_discount:
            discount_text = (
                fmt.percent(parse_decimal(item.discount_value) or ZERO)
                if item.discount_type == "percent"
                else fmt.negative(result.line_discount)
            )
        groups[-1]["rows"].append(
            {
                "index": str(index),
                "name": item.name.strip() or "Untitled item",
                "description": item.description.strip() or None,
                "code": item.code.strip() or None,
                "quantity": fmt.number(parse_decimal(item.quantity, Decimal(1)) or ZERO),
                "unit": item.unit.strip() or None,
                "unit_price": fmt.price(parse_decimal(item.unit_price) or ZERO),
                "discount": discount_text,
                "tax": fmt.percent(sum((t.rate for t in item_taxes), ZERO)) if item_taxes else None,
                "amount": fmt.money(result.amount),
            }
        )
    for group in groups:
        group.pop("key")

    # Totals block.
    totals: list[dict[str, Any]] = [
        {"role": "subtotal", "label": LABELS["subtotal"], "value": fmt.money(calc.subtotal)}
    ]
    if calc.discount_total:
        doc_discount = _discount(invoice.discount_type, invoice.discount_value)
        label = "Discount"
        if doc_discount and doc_discount.kind == "percent":
            label += f" ({fmt.percent(doc_discount.value)})"
        totals.append({"role": "discount", "label": label, "value": fmt.negative(calc.discount_total)})
    if invoice.prices_include_tax:
        if calc.rounding_adjustment:
            totals.append({"role": "rounding", "label": "Rounding", "value": fmt.money(calc.rounding_adjustment)})
        totals.append({"role": "total", "label": LABELS["total"], "value": fmt.money(calc.total)})
        for tax in calc.tax_breakdown:
            totals.append(
                {
                    "role": "tax-included",
                    "label": f"Includes {tax.label} {fmt.percent(tax.rate)}",
                    "detail": f"on {fmt.money(tax.base)}",
                    "value": fmt.money(tax.amount),
                }
            )
    else:
        if calc.discount_total and calc.tax_breakdown:
            totals.append({"role": "taxable", "label": "Taxable amount", "value": fmt.money(calc.taxable_total)})
        for tax in calc.tax_breakdown:
            totals.append(
                {
                    "role": "tax",
                    "label": f"{tax.label} {fmt.percent(tax.rate)}",
                    "detail": f"on {fmt.money(tax.base)}"
                    if len(calc.tax_breakdown) > 1 or calc.discount_total
                    else None,
                    "value": fmt.money(tax.amount),
                }
            )
        if calc.rounding_adjustment:
            totals.append({"role": "rounding", "label": "Rounding", "value": fmt.money(calc.rounding_adjustment)})
        totals.append({"role": "total", "label": LABELS["total"], "value": fmt.money(calc.total)})
    if calc.amount_paid:
        totals.append({"role": "paid", "label": "Amount paid", "value": fmt.negative(calc.amount_paid)})
        totals.append({"role": "balance", "label": LABELS["balance_due"], "value": fmt.money(calc.balance_due)})

    issue_date = parse_date(invoice.issue_date)
    due_date = parse_date(invoice.due_date)
    title = invoice.title.strip() or "Invoice"
    number = invoice.number.strip() or None
    fields = [
        {"label": f"{title} {LABELS['number']}", "value": number},
        {"label": LABELS["issue_date"], "value": fmt.date(issue_date)},
        {"label": LABELS["due_date"], "value": fmt.date(due_date)},
        {"label": LABELS["reference"], "value": invoice.reference.strip() or None},
    ]
    fields = [f for f in fields if f["value"]]

    assets: dict[str, bytes] = {}
    seller = _party(invoice.seller)
    seller["logo"] = None
    seller["logo_aspect"] = 1.0
    logo = _logo(invoice.logo, warnings)
    if logo:
        assets["logo.png"], seller["logo_aspect"] = logo
        seller["logo"] = "logo.png"

    payment_qr = None
    if opts.get("show_payment_qr", True) and calc.balance_due > 0:
        qr_svg = qr.payment_qr(invoice, calc.balance_due)
        if qr_svg:
            assets["qr.svg"], caption = qr_svg
            payment_qr = {"file": "qr.svg", "caption": caption}
    payment_details = [
        {"label": d.label.strip(), "value": d.value.strip()} for d in invoice.payment_details if d.value.strip()
    ]

    signature = None
    if opts.get("show_signature", False) and invoice.signatory_name.strip():
        signature = {
            "name": invoice.signatory_name.strip(),
            "title": invoice.signatory_title.strip() or None,
            "caption": LABELS["authorised_signatory"],
        }

    pdf_date = datetime.combine(issue_date or date(2000, 1, 1), datetime.min.time(), tzinfo=UTC)
    model: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "meta": {
            "title": title,
            "number": number,
            "status_stamp": invoice.stamp or None,
            "pdf_date": {"year": pdf_date.year, "month": pdf_date.month, "day": pdf_date.day},
            "language": fmt.locale.language,
            "labels": LABELS,
        },
        "fields": fields,
        "issue_date": fmt.date(issue_date),
        "due_date": fmt.date(due_date),
        "seller": seller,
        "buyer": _party(invoice.buyer),
        "columns": columns,
        "groups": groups,
        "totals": totals,
        "headline_amount": {
            "label": LABELS["amount_due"],
            "value": fmt.money(calc.balance_due),
            "due": f"Due {fmt.date(due_date)}" if due_date else "Due on receipt",
        },
        "amount_in_words": fmt.amount_in_words(calc.total) if opts.get("show_amount_in_words", False) else None,
        "tax_note": "Prices include tax" if invoice.prices_include_tax and calc.tax_breakdown else None,
        "notes": invoice.notes.strip() or None,
        "terms": invoice.terms.strip() or None,
        "payment": {"details": payment_details, "qr": payment_qr} if payment_details or payment_qr else None,
        "signature": signature,
        "footer": invoice.footer.strip() or None,
        "style": style.model_dump(),
    }
    line_amounts = {key: fmt.money(line.amount) for key, line in calc.lines.items()}
    line_amounts.update({key: fmt.money(value) for key, value in calc.sections.items()})
    return BuildResult(model=model, calc=calc, assets=assets, warnings=warnings, line_amounts=line_amounts)
