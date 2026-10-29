"""Payment QR codes (UPI deep links or a plain payment URL) rendered as SVG with segno."""

from __future__ import annotations

import io
from decimal import Decimal
from urllib.parse import quote, urlencode

import segno

from invoice_generator.domain.models import InvoiceIn


def _svg(payload: str) -> bytes:
    """Encode ``payload`` as a compact black-on-transparent SVG QR code."""
    out = io.BytesIO()
    segno.make(payload, error="m").save(out, kind="svg", scale=4, border=0, dark="#111111", light=None, xmldecl=False)
    return out.getvalue()


def payment_qr(invoice: InvoiceIn, balance_due: Decimal) -> tuple[bytes, str] | None:
    """Return an SVG QR code and caption for the invoice's payment method, if one is set."""
    upi = invoice.upi_id.strip()
    if upi and invoice.currency.upper() == "INR":
        params = {"pa": upi, "pn": invoice.seller.name.strip() or upi, "am": f"{balance_due:f}", "cu": "INR"}
        if invoice.number.strip():
            params["tn"] = f"{invoice.title.strip() or 'Invoice'} {invoice.number.strip()}"
        return _svg("upi://pay?" + urlencode(params, quote_via=quote)), "Scan to pay with UPI"
    link = invoice.payment_link.strip()
    if link.startswith(("https://", "http://")):
        return _svg(link), "Scan to pay online"
    return None
