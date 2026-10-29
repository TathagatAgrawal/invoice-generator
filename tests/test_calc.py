"""Tests for the calculation engine: golden cases and randomised invariant checks."""

from __future__ import annotations

import random
from decimal import Decimal as D

from invoice_generator.domain.calc import (
    CalcInput,
    CalcLine,
    Discount,
    TaxComponent,
    TaxRounding,
    calculate,
)
from invoice_generator.domain.money import allocate

CGST9, SGST9 = TaxComponent("CGST", D("9")), TaxComponent("SGST", D("9"))
CGST6, SGST6 = TaxComponent("CGST", D("6")), TaxComponent("SGST", D("6"))


def test_worked_example_from_spec() -> None:
    """The GST example in design/06 section 4 reproduces exactly."""
    result = calculate(
        CalcInput(
            currency="INR",
            lines=(
                CalcLine("a", D("1"), D("120000"), taxes=(CGST9, SGST9)),
                CalcLine("b", D("500"), D("12.50"), taxes=(CGST6, SGST6)),
            ),
            document_discount=Discount("percent", D("5")),
            cash_rounding=D("1.00"),
        )
    )
    assert result.subtotal == D("126250.00")
    assert result.discount_total == D("6312.50")
    assert result.taxable_total == D("119937.50")
    assert [(t.label, t.rate, t.base, t.amount) for t in result.tax_breakdown] == [
        ("CGST", D("9"), D("114000.00"), D("10260.00")),
        ("SGST", D("9"), D("114000.00"), D("10260.00")),
        ("CGST", D("6"), D("5937.50"), D("356.25")),
        ("SGST", D("6"), D("5937.50"), D("356.25")),
    ]
    assert result.tax_total == D("21232.50")
    assert result.total == D("141170.00")
    assert result.rounding_adjustment == D("0.00")


def test_inclusive_prices_total_equals_entered_gross() -> None:
    """With tax-inclusive prices the total equals the sum of entered prices."""
    result = calculate(
        CalcInput(
            currency="EUR",
            lines=(CalcLine("a", D("3"), D("9.99"), taxes=(TaxComponent("VAT", D("19")),)),),
            prices_include_tax=True,
        )
    )
    assert result.total == D("29.97")
    assert result.taxable_total == D("25.18")
    assert result.tax_total == D("4.79")


def test_zero_decimal_currency_and_cash_rounding() -> None:
    """JPY amounts have no decimals; cash rounding to 10 produces an adjustment."""
    result = calculate(
        CalcInput(
            currency="JPY",
            lines=(CalcLine("a", D("3"), D("333.3"), taxes=(TaxComponent("JCT", D("10")),)),),
            cash_rounding=D("10"),
        )
    )
    assert result.subtotal == D("1000")
    assert result.tax_total == D("100")
    assert result.total == D("1100")


def test_per_line_rounding_differs_from_per_rate_total() -> None:
    """Per-line tax rounding rounds each line before summing."""
    lines = tuple(CalcLine(str(i), D("1"), D("0.05"), taxes=(TaxComponent("VAT", D("10")),)) for i in range(3))
    per_rate = calculate(CalcInput(currency="USD", lines=lines))
    per_line = calculate(CalcInput(currency="USD", lines=lines, tax_rounding=TaxRounding.PER_LINE))
    assert per_rate.tax_total == D("0.02")
    assert per_line.tax_total == D("0.03")


def test_allocate_is_exact() -> None:
    """Allocations always sum to the total and respect minor units."""
    shares = allocate(D("10.00"), [D("1"), D("1"), D("1")], 2)
    assert shares == [D("3.34"), D("3.33"), D("3.33")]
    assert sum(shares) == D("10.00")


def _random_input(rng: random.Random) -> CalcInput:
    """Build a random but valid calculation input."""
    taxes = [TaxComponent("A", D("5")), TaxComponent("B", D("12.5")), TaxComponent("C", D("18"))]
    lines = []
    for i in range(rng.randint(1, 12)):
        line_taxes = tuple(rng.sample(taxes, rng.randint(0, 2)))
        discount = rng.choice([None, Discount("percent", D(rng.randint(0, 50))), Discount("amount", D("1.25"))])
        lines.append(
            CalcLine(
                key=str(i),
                quantity=D(rng.randint(1, 4000)) / D(100),
                unit_price=D(rng.randint(1, 10_000_000)) / D(1000),
                discount=discount,
                taxes=line_taxes,
                section_key=rng.choice([None, "s1", "s2"]),
            )
        )
    return CalcInput(
        currency=rng.choice(["USD", "INR", "JPY", "BHD"]),
        lines=tuple(lines),
        prices_include_tax=rng.random() < 0.5,
        tax_rounding=rng.choice(list(TaxRounding)),
        document_discount=rng.choice([None, Discount("percent", D("7.5")), Discount("amount", D("3"))]),
        cash_rounding=rng.choice([None, D("0.05"), D("1")]),
    )


def test_invariants_hold_for_random_inputs() -> None:
    """The invariants listed in design/06 section 6 hold for 2,000 random documents."""
    rng = random.Random(1234)
    for _ in range(2000):
        inp = _random_input(rng)
        r = calculate(inp)
        assert r.taxable_total + r.tax_total + r.rounding_adjustment == r.total
        assert sum(line.discount_share for line in r.lines.values()) == r.discount_total
        assert sum(line.tax for line in r.lines.values()) == r.tax_total
        assert sum(line.gross for line in r.lines.values()) == r.total - r.rounding_adjustment
        assert r.subtotal - r.discount_total == sum(line.amount - line.discount_share for line in r.lines.values())
        if inp.prices_include_tax:
            assert r.total - r.rounding_adjustment == r.subtotal - r.discount_total
        else:
            assert r.taxable_total == r.subtotal - r.discount_total
        if inp.cash_rounding:
            assert abs(r.rounding_adjustment) <= inp.cash_rounding / 2
        sectioned = sum(r.sections.values(), D(0))
        unsectioned = sum(r.lines[line.key].amount for line in inp.lines if line.section_key is None)
        assert sectioned + unsectioned == r.subtotal
