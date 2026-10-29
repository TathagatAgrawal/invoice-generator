# 06 — Calculation Engine

The calculation engine is a pure, dependency-free Python module (`invoice_generator.domain.calc`) that turns a document's inputs into all computed amounts. It is the **only** place money is computed. The API, database and templates consume its output; templates never do arithmetic.

## 1. Rules

- All values are `decimal.Decimal`. Inputs arrive as strings (JSON) and are parsed with `Decimal(str)`; floats are rejected at the schema layer.
- A local decimal context with precision 28 is used for intermediate results; nothing is rounded until a step below says so.
- **Minor units** come from the currency (CLDR via Babel): INR/USD/EUR = 2, JPY/KRW = 0, BHD/KWD/OMR = 3.
- **Rounding mode** is `ROUND_HALF_UP` by default (what most people and most tax authorities expect). `ROUND_HALF_EVEN` is available as a document setting for jurisdictions or accountants that require it.
- **Tax rounding strategy** (document setting `tax_rounding`, stored on the document, default from profile):
  - `per_rate_total` (default): sum the taxable bases of all lines that share a tax rate, compute the tax once and round once. Most accurate; standard in the EU and acceptable for GST.
  - `per_line`: compute and round the tax for each line, then sum. Some jurisdictions and accounting systems require this.
- Quantities and unit prices accept up to 4 decimal places; percentages up to 6.
- Negative quantities or prices are allowed on individual lines (e.g. "Less: advance received"), but strict validation for issuing requires the document total to be ≥ 0. Credit notes store positive amounts; their type conveys the sign.
- Lines of kind `text` have no amounts and are skipped.

## 2. Algorithm (prices exclusive of tax)

Notation: `round_m(x)` rounds to the currency's minor units with the document rounding mode.

1. **Line base.** For each line `i`: `extended_i = quantity_i × unit_price_i` (unrounded).
2. **Line discount.** `percent`: `ld_i = extended_i × value / 100`; `amount`: `ld_i = value`; must satisfy `|ld_i| ≤ |extended_i|`.
3. **Line net.** `net_i = round_m(extended_i − ld_i)`. This is the "Amount" column printed for the line.
4. **Subtotal.** `subtotal = Σ net_i`. Section subtotals are `Σ net_i` over lines in that section.
5. **Document discount.** `percent`: `D = round_m(subtotal × value / 100)`; `amount`: `D = value` (must be ≤ subtotal). `discount_total = D`.
6. **Allocate the document discount** to lines proportionally to `net_i`, using the **largest remainder method** so that the allocations are exact in minor units and sum precisely to `D`:
   - raw share `s_i = D × net_i / subtotal`
   - floor each to minor units, then distribute the remaining minor units one at a time to the lines with the largest fractional remainders (ties broken by line position).
   - `taxable_i = net_i − alloc_i`.
7. **Taxable total.** `taxable_total = Σ taxable_i = subtotal − D`.
8. **Taxes.** Each line has 0..n tax components `(label, rate)`. Group key is `(label, rate)`.
   - `per_rate_total`: for each key `k`, `base_k = Σ taxable_i` over lines carrying `k`; `tax_k = round_m(base_k × rate_k / 100)`.
   - `per_line`: `tax_{i,k} = round_m(taxable_i × rate_k / 100)`; `tax_k = Σ tax_{i,k}`; `base_k` as above.
   - `tax_total = Σ tax_k`. The `tax_breakdown` is the list of `{label, rate, base_k, tax_k}` in first-appearance order.
   - For display, each line's `tax_amount_i` is its share of each `tax_k` (largest-remainder allocated) so line gross values add up exactly.
9. **Pre-rounding total.** `T = taxable_total + tax_total`.
10. **Cash rounding.** If `cash_rounding = c`: `total = round_to_increment(T, c)` (half-up to the nearest multiple of `c`), `rounding_adjustment = total − T`. Else `total = T`, adjustment 0.
11. **Payments.** `amount_paid = Σ payments.amount`; `balance_due = total − amount_paid`.

## 3. Algorithm (prices inclusive of tax)

When `prices_include_tax = true`, the user enters gross prices and the engine extracts tax.

1–7 as above, but the values are gross: `gross_i` instead of `net_i`, the document discount is allocated across gross amounts, giving `discounted_gross_i`.
8. Group lines by their **tax combination** (the full set of `(label, rate)` on the line, e.g. `{CGST 9, SGST 9}`); let `R_g = Σ rates` in the combination and `G_g = Σ discounted_gross_i` in group `g`.
   - `net_g = round_m(G_g / (1 + R_g / 100))`; `tax_g = G_g − net_g` (exact; guarantees the printed total equals what the customer was quoted).
   - Split `tax_g` across the components proportionally to their rates using largest remainder (so CGST and SGST come out equal when rates are equal).
   - Aggregate components across groups into the `tax_breakdown` by `(label, rate)`; `base_k` is the sum of `net_g` of groups containing `k`.
9. `taxable_total = Σ net_g` (plus untaxed lines' discounted gross); `tax_total = Σ tax_g`; `T = Σ G_g` over all lines.
10–11 as above.

The line "Amount" column shows gross amounts, and templates print "Prices include tax" under the totals.

## 4. Worked example (exclusive)

Currency INR (2 decimals), half-up, `per_rate_total`, document discount 5 %, cash rounding 1.00.

| Line | Qty × Price | Net | Alloc. discount | Taxable | Taxes |
| --- | --- | --- | --- | --- | --- |
| Brand identity (service) | 1 × 120,000.00 | 120,000.00 | 6,000.00 | 114,000.00 | CGST 9 %, SGST 9 % |
| Business cards (product) | 500 × 12.50 | 6,250.00 | 312.50 | 5,937.50 | CGST 6 %, SGST 6 % |

- Subtotal 126,250.00; discount (5 %) 6,312.50; taxable total 119,937.50.
- Tax breakdown: CGST 9 % on 114,000.00 = 10,260.00; SGST 9 % on 114,000.00 = 10,260.00; CGST 6 % on 5,937.50 = 356.25; SGST 6 % on 5,937.50 = 356.25. Tax total 21,232.50.
- `T` = 141,170.00; cash rounding to 1.00 gives adjustment 0.00; **total 1,41,170.00** (formatted for `en_IN`).
- Amount in words: "Indian Rupees One Lakh Forty-One Thousand One Hundred Seventy Only".

This example becomes a golden test case.

## 5. Interface

```python
@dataclass(frozen=True)
class CalcLineInput:
    """One billable line as entered by the user."""
    key: str                    # stable client-side id, echoed back
    section_key: str | None
    kind: LineKind
    quantity: Decimal
    unit_price: Decimal
    discount: Discount | None   # Discount(type, value)
    taxes: tuple[TaxComponent, ...]  # TaxComponent(label, rate)

@dataclass(frozen=True)
class CalcInput:
    """Everything needed to compute a document's totals."""
    currency: str
    rounding_mode: RoundingMode
    tax_rounding: TaxRounding
    prices_include_tax: bool
    lines: tuple[CalcLineInput, ...]
    sections: tuple[SectionInput, ...]
    document_discount: Discount | None
    cash_rounding: Decimal | None
    payments_total: Decimal

@dataclass(frozen=True)
class CalcResult:
    """All computed amounts, already rounded to minor units."""
    lines: dict[str, LineResult]         # net, discount_alloc, taxable, tax, gross
    sections: dict[str, Decimal]         # section subtotals
    subtotal: Decimal
    discount_total: Decimal
    taxable_total: Decimal
    tax_breakdown: tuple[TaxLine, ...]   # label, rate, base, amount
    tax_total: Decimal
    rounding_adjustment: Decimal
    total: Decimal
    amount_paid: Decimal
    balance_due: Decimal

def calculate(inp: CalcInput) -> CalcResult:
    """Compute all document amounts deterministically; raises CalcError on invalid input."""
```

## 6. Invariants (property-based tests with Hypothesis)

For arbitrary valid inputs:

1. Every output amount has at most `minor_units` decimal places.
2. `taxable_total == subtotal − discount_total`.
3. `Σ alloc_i == discount_total` exactly.
4. `total == taxable_total + tax_total + rounding_adjustment` (exclusive mode).
5. `total − rounding_adjustment == Σ gross_i − discount_total` (inclusive mode).
6. `|rounding_adjustment| ≤ cash_rounding / 2`.
7. `Σ section_subtotals + unsectioned net == subtotal`.
8. `Σ line tax_amount == tax_total` and `Σ line gross == total − rounding_adjustment`.
9. Line order permutation does not change any document-level total.
10. With all tax rates 0 and no discounts, `total == Σ round_m(qty × price)`.

## 7. Formatting (separate from calculation)

Formatting lives in `invoice_generator.rendering.formatting` and uses Babel with the document locale:

- Currency: `format_currency(value, currency, locale=locale)` → `₹1,41,170.00`, `$141,170.00`, `141.170,00 €`. Templates may request the "symbol" or "code" style per template manifest.
- Plain numbers (quantities): trailing zeros trimmed (`1.5`, `500`), up to 4 decimals.
- Percentages: `9 %` / `9%` per locale.
- Dates: `format_date(d, format="medium", locale=locale)` by default; the user can choose short/medium/long or ISO in style options.
- Amount in words: `num2words(total, lang=…, to="currency", currency=…)` with a capitalisation pass; only offered for languages num2words supports.
