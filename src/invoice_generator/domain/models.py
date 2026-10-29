"""Pydantic models describing an invoice exactly as the editor sends it.

Numeric fields are strings so that no value ever passes through a float; they are parsed
leniently (blank or invalid becomes zero) because the live preview renders half-typed input.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from invoice_generator.domain.calc import TaxRounding
from invoice_generator.domain.money import RoundingMode

TEXT = 2000
SHORT = 200


class LabeledValue(BaseModel):
    """A label/value pair such as ('GSTIN', '29ABCDE1234F1Z5') or ('IBAN', 'DE89…')."""

    label: str = Field(default="", max_length=SHORT)
    value: str = Field(default="", max_length=SHORT)


class Party(BaseModel):
    """A seller or buyer exactly as it should be printed."""

    name: str = Field(default="", max_length=SHORT)
    secondary_name: str = Field(default="", max_length=SHORT)
    address: str = Field(default="", max_length=TEXT)
    email: str = Field(default="", max_length=SHORT)
    phone: str = Field(default="", max_length=SHORT)
    website: str = Field(default="", max_length=SHORT)
    tax_ids: list[LabeledValue] = Field(default_factory=list, max_length=6)


class TaxRateIn(BaseModel):
    """A tax rate defined on the invoice and referenced by line items via ``id``."""

    id: str = Field(max_length=64)
    label: str = Field(default="Tax", max_length=SHORT)
    rate: str = "0"


class ItemIn(BaseModel):
    """A line item, or a section heading when ``kind`` is ``section``."""

    id: str = Field(max_length=64)
    kind: Literal["item", "section"] = "item"
    name: str = Field(default="", max_length=SHORT)
    description: str = Field(default="", max_length=TEXT)
    code: str = Field(default="", max_length=64)
    quantity: str = "1"
    unit: str = Field(default="", max_length=32)
    unit_price: str = "0"
    discount_type: Literal["none", "percent", "amount"] = "none"
    discount_value: str = "0"
    tax_ids: list[str] = Field(default_factory=list)
    show_subtotal: bool = True


class StyleIn(BaseModel):
    """Template choice and the user's customisations (validated against the manifest)."""

    template_id: str = "meridian"
    accent: str = ""
    font_pairing: str = ""
    logo_size: Literal["s", "m", "l"] = "m"
    density: Literal["comfortable", "compact"] = "comfortable"
    paper: Literal["a4", "us-letter"] = "a4"
    date_style: Literal["short", "medium", "long", "iso"] = "medium"
    currency_display: Literal["symbol", "code"] = "symbol"
    options: dict[str, bool] = Field(default_factory=dict)


class InvoiceIn(BaseModel):
    """A complete invoice as edited in the UI; the single input to calculation and rendering."""

    title: str = Field(default="Invoice", max_length=64)
    number: str = Field(default="", max_length=64)
    issue_date: str = ""
    due_date: str = ""
    reference: str = Field(default="", max_length=SHORT)
    currency: str = Field(default="USD", max_length=3)
    locale: str = Field(default="en_US", max_length=16)
    seller: Party = Field(default_factory=Party)
    buyer: Party = Field(default_factory=Party)
    logo: str | None = Field(default=None, description="data: URL of the seller logo")
    taxes: list[TaxRateIn] = Field(default_factory=list, max_length=20)
    items: list[ItemIn] = Field(default_factory=list, max_length=500)
    prices_include_tax: bool = False
    tax_rounding: TaxRounding = TaxRounding.PER_RATE_TOTAL
    rounding_mode: RoundingMode = RoundingMode.HALF_UP
    discount_type: Literal["none", "percent", "amount"] = "none"
    discount_value: str = "0"
    cash_rounding: str = ""
    amount_paid: str = "0"
    notes: str = Field(default="", max_length=5000)
    terms: str = Field(default="", max_length=5000)
    payment_details: list[LabeledValue] = Field(default_factory=list, max_length=10)
    upi_id: str = Field(default="", max_length=SHORT)
    payment_link: str = Field(default="", max_length=500)
    signatory_name: str = Field(default="", max_length=SHORT)
    signatory_title: str = Field(default="", max_length=SHORT)
    footer: str = Field(default="", max_length=TEXT)
    stamp: Literal["", "DRAFT", "PAID", "VOID"] = ""
    style: StyleIn = Field(default_factory=StyleIn)
