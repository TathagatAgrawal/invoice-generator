"""The calculation engine: turns line items, discounts and taxes into exact document totals.

This is the only place money is computed. The algorithm is specified in
``design/06-calculation-engine.md``; every output amount is rounded to the currency's minor
units and the documented invariants (e.g. ``total == taxable_total + tax_total +
rounding_adjustment``) always hold exactly.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, localcontext
from enum import StrEnum
from typing import Literal

from invoice_generator.domain.money import (
    HUNDRED,
    ZERO,
    RoundingMode,
    allocate,
    minor_units,
    round_to,
    round_to_increment,
)


class TaxRounding(StrEnum):
    """Whether tax is rounded once per tax rate or once per line."""

    PER_RATE_TOTAL = "per_rate_total"
    PER_LINE = "per_line"


@dataclass(frozen=True)
class Discount:
    """A percentage or fixed-amount discount."""

    kind: Literal["percent", "amount"]
    value: Decimal


@dataclass(frozen=True)
class TaxComponent:
    """One tax applied to a line, identified by its printed label and its rate in percent."""

    label: str
    rate: Decimal


@dataclass(frozen=True)
class CalcLine:
    """One billable line as entered by the user."""

    key: str
    quantity: Decimal
    unit_price: Decimal
    section_key: str | None = None
    discount: Discount | None = None
    taxes: tuple[TaxComponent, ...] = ()


@dataclass(frozen=True)
class CalcInput:
    """Everything needed to compute a document's totals."""

    currency: str
    lines: tuple[CalcLine, ...]
    rounding_mode: RoundingMode = RoundingMode.HALF_UP
    tax_rounding: TaxRounding = TaxRounding.PER_RATE_TOTAL
    prices_include_tax: bool = False
    document_discount: Discount | None = None
    cash_rounding: Decimal | None = None
    amount_paid: Decimal = ZERO


@dataclass(frozen=True)
class LineResult:
    """Computed amounts for one line.

    ``amount`` is the printed line amount: net of tax when prices exclude tax, gross when
    prices include tax. ``taxable`` is the line's net amount after the document discount.
    """

    amount: Decimal
    line_discount: Decimal
    discount_share: Decimal
    taxable: Decimal
    tax: Decimal
    gross: Decimal


@dataclass(frozen=True)
class TaxLine:
    """Aggregated tax for one (label, rate) pair."""

    label: str
    rate: Decimal
    base: Decimal
    amount: Decimal


@dataclass(frozen=True)
class CalcResult:
    """All computed document amounts, rounded to the currency's minor units."""

    lines: dict[str, LineResult]
    sections: dict[str, Decimal]
    subtotal: Decimal
    discount_total: Decimal
    taxable_total: Decimal
    tax_breakdown: tuple[TaxLine, ...]
    tax_total: Decimal
    rounding_adjustment: Decimal
    total: Decimal
    amount_paid: Decimal
    balance_due: Decimal
    warnings: tuple[str, ...] = field(default=())


def _line_discount(extended: Decimal, discount: Discount | None) -> Decimal:
    """Return the unrounded discount for a line whose extended amount is ``extended``."""
    if discount is None or discount.value == 0:
        return ZERO
    if discount.kind == "percent":
        return extended * discount.value / HUNDRED
    return discount.value


def _document_discount(subtotal: Decimal, inp: CalcInput, minor: int, warnings: list[str]) -> Decimal:
    """Return the rounded document-level discount, clamped to ``[0, subtotal]``."""
    discount = inp.document_discount
    if discount is None or discount.value == 0:
        return ZERO
    if subtotal <= 0:
        warnings.append("Document discount ignored because the subtotal is not positive.")
        return ZERO
    if discount.kind == "percent":
        amount = round_to(subtotal * discount.value / HUNDRED, minor, inp.rounding_mode)
    else:
        amount = round_to(discount.value, minor, inp.rounding_mode)
    if amount < 0:
        warnings.append("Negative document discount ignored.")
        return ZERO
    if amount > subtotal:
        warnings.append("Document discount reduced to the subtotal.")
        return subtotal
    return amount


def _taxes_exclusive(
    inp: CalcInput, taxable: dict[str, Decimal], minor: int
) -> tuple[list[TaxLine], dict[str, Decimal]]:
    """Compute tax on top of net amounts; return the breakdown and each line's tax share."""
    order: list[tuple[str, Decimal]] = []
    members: dict[tuple[str, Decimal], list[str]] = {}
    for line in inp.lines:
        for tax in line.taxes:
            key = (tax.label, tax.rate)
            if key not in members:
                order.append(key)
                members[key] = []
            if line.key not in members[key]:
                members[key].append(line.key)

    line_tax = {line.key: ZERO for line in inp.lines}
    breakdown: list[TaxLine] = []
    for label, rate in order:
        keys = members[(label, rate)]
        base = sum((taxable[k] for k in keys), ZERO)
        if inp.tax_rounding is TaxRounding.PER_LINE:
            shares = [round_to(taxable[k] * rate / HUNDRED, minor, inp.rounding_mode) for k in keys]
            amount = sum(shares, ZERO)
        else:
            amount = round_to(base * rate / HUNDRED, minor, inp.rounding_mode)
            shares = allocate(amount, [taxable[k] for k in keys], minor)
        for k, share in zip(keys, shares, strict=True):
            line_tax[k] += share
        breakdown.append(TaxLine(label=label, rate=rate, base=base, amount=amount))
    return breakdown, line_tax


def _taxes_inclusive(
    inp: CalcInput, gross: dict[str, Decimal], minor: int
) -> tuple[list[TaxLine], dict[str, Decimal], dict[str, Decimal]]:
    """Extract tax from gross amounts; return breakdown, each line's net and each line's tax.

    Lines are grouped by their full tax combination (or individually when rounding per
    line). For each group the net is ``round(G / (1 + R/100))`` and the tax is ``G - net``
    exactly, so the printed total always equals the sum of the gross prices.
    """
    groups: dict[object, list[CalcLine]] = {}
    for line in inp.lines:
        combo = tuple(sorted({(t.label, t.rate) for t in line.taxes}, key=lambda c: (c[0], c[1])))
        group_key: object = line.key if inp.tax_rounding is TaxRounding.PER_LINE else combo
        groups.setdefault(group_key, []).append(line)

    net = {line.key: gross[line.key] for line in inp.lines}
    tax = {line.key: ZERO for line in inp.lines}
    totals: dict[tuple[str, Decimal], list[Decimal]] = {}
    order: list[tuple[str, Decimal]] = []
    for line in inp.lines:
        for t in line.taxes:
            if (t.label, t.rate) not in totals:
                totals[(t.label, t.rate)] = [ZERO, ZERO]
                order.append((t.label, t.rate))

    for lines in groups.values():
        components = sorted({(t.label, t.rate) for t in lines[0].taxes}, key=lambda c: (c[0], c[1]))
        if not components:
            continue
        combined_rate = sum((rate for _, rate in components), ZERO)
        group_gross = sum((gross[line.key] for line in lines), ZERO)
        group_net = round_to(group_gross / (1 + combined_rate / HUNDRED), minor, inp.rounding_mode)
        group_tax = group_gross - group_net
        line_nets = allocate(group_net, [gross[line.key] for line in lines], minor)
        for line, line_net in zip(lines, line_nets, strict=True):
            net[line.key] = line_net
            tax[line.key] = gross[line.key] - line_net
        component_taxes = allocate(group_tax, [rate for _, rate in components], minor)
        for component, component_tax in zip(components, component_taxes, strict=True):
            totals[component][0] += group_net
            totals[component][1] += component_tax

    breakdown = [
        TaxLine(label=label, rate=rate, base=totals[(label, rate)][0], amount=totals[(label, rate)][1])
        for label, rate in order
    ]
    return breakdown, net, tax


def calculate(inp: CalcInput) -> CalcResult:
    """Compute all document amounts deterministically from ``inp``."""
    with localcontext() as ctx:
        ctx.prec = 28
        return _calculate(inp)


def _calculate(inp: CalcInput) -> CalcResult:
    """Run the calculation steps of ``design/06-calculation-engine.md`` (sections 2 and 3)."""
    minor = minor_units(inp.currency)
    mode = inp.rounding_mode
    warnings: list[str] = []

    # Steps 1–3: line amounts after line discounts.
    amounts: dict[str, Decimal] = {}
    line_discounts: dict[str, Decimal] = {}
    for line in inp.lines:
        extended = line.quantity * line.unit_price
        discount = _line_discount(extended, line.discount)
        if abs(discount) > abs(extended):
            warnings.append(f"Discount on line {line.key} exceeds its amount and was capped.")
            discount = extended
        line_discounts[line.key] = round_to(discount, minor, mode)
        amounts[line.key] = round_to(extended - discount, minor, mode)

    # Step 4: subtotal and section subtotals.
    subtotal = sum(amounts.values(), ZERO)
    sections: dict[str, Decimal] = {}
    for line in inp.lines:
        if line.section_key is not None:
            sections[line.section_key] = sections.get(line.section_key, ZERO) + amounts[line.key]

    # Steps 5–6: document discount, allocated exactly across lines.
    discount_total = _document_discount(subtotal, inp, minor, warnings)
    shares = allocate(discount_total, [amounts[line.key] for line in inp.lines], minor)
    discount_shares = {line.key: share for line, share in zip(inp.lines, shares, strict=True)}
    after_discount = {k: amounts[k] - discount_shares[k] for k in amounts}

    # Steps 7–9: taxes.
    if inp.prices_include_tax:
        breakdown, taxable, line_tax = _taxes_inclusive(inp, after_discount, minor)
        gross = after_discount
    else:
        taxable = after_discount
        breakdown, line_tax = _taxes_exclusive(inp, taxable, minor)
        gross = {k: taxable[k] + line_tax[k] for k in taxable}
    taxable_total = sum(taxable.values(), ZERO)
    tax_total = sum((t.amount for t in breakdown), ZERO)
    pre_rounding = taxable_total + tax_total

    # Step 10: cash rounding.
    total = pre_rounding
    if inp.cash_rounding is not None and inp.cash_rounding > 0:
        total = round_to_increment(pre_rounding, inp.cash_rounding, minor, mode)
    rounding_adjustment = total - pre_rounding

    # Step 11: payments.
    amount_paid = round_to(inp.amount_paid, minor, mode)

    lines = {
        line.key: LineResult(
            amount=amounts[line.key],
            line_discount=line_discounts[line.key],
            discount_share=discount_shares[line.key],
            taxable=taxable[line.key],
            tax=line_tax[line.key],
            gross=gross[line.key],
        )
        for line in inp.lines
    }
    return CalcResult(
        lines=lines,
        sections=sections,
        subtotal=subtotal,
        discount_total=discount_total,
        taxable_total=taxable_total,
        tax_breakdown=tuple(breakdown),
        tax_total=tax_total,
        rounding_adjustment=rounding_adjustment,
        total=total,
        amount_paid=amount_paid,
        balance_due=total - amount_paid,
        warnings=tuple(warnings),
    )
