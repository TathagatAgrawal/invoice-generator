"""Decimal money helpers: currency precision, rounding, parsing and exact allocation."""

from __future__ import annotations

from decimal import ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, InvalidOperation
from enum import StrEnum

from babel.numbers import UnknownCurrencyError, get_currency_precision

ZERO = Decimal(0)
HUNDRED = Decimal(100)


class RoundingMode(StrEnum):
    """How amounts are rounded to the currency's minor units."""

    HALF_UP = "half_up"
    HALF_EVEN = "half_even"

    @property
    def decimal_mode(self) -> str:
        """Return the matching ``decimal`` module rounding constant."""
        return ROUND_HALF_UP if self is RoundingMode.HALF_UP else ROUND_HALF_EVEN


def minor_units(currency: str) -> int:
    """Return the number of decimal places used by ``currency`` (2 for unknown codes)."""
    try:
        return get_currency_precision(currency.upper())
    except (UnknownCurrencyError, ValueError):
        return 2


def unit_of(minor: int) -> Decimal:
    """Return the smallest representable amount for ``minor`` decimal places, e.g. 0.01."""
    return Decimal(1).scaleb(-minor)


def round_to(value: Decimal, minor: int, mode: RoundingMode) -> Decimal:
    """Round ``value`` to ``minor`` decimal places using ``mode``."""
    return value.quantize(unit_of(minor), rounding=mode.decimal_mode)


def round_to_increment(value: Decimal, increment: Decimal, minor: int, mode: RoundingMode) -> Decimal:
    """Round ``value`` to the nearest multiple of ``increment`` (cash rounding)."""
    steps = (value / increment).quantize(Decimal(1), rounding=mode.decimal_mode)
    return round_to(steps * increment, minor, mode)


def parse_decimal(raw: object, default: Decimal | None = ZERO) -> Decimal | None:
    """Parse user input into a Decimal, returning ``default`` for blank or invalid values.

    Floats are deliberately not accepted: callers pass strings (or ints / Decimals).
    """
    if raw is None or isinstance(raw, float | bool):
        return default
    if isinstance(raw, Decimal | int):
        return Decimal(raw)
    text = str(raw).strip().replace(",", "").replace("_", "")
    if not text:
        return default
    try:
        value = Decimal(text)
    except InvalidOperation:
        return default
    return value if value.is_finite() else default


def allocate(total: Decimal, weights: list[Decimal], minor: int) -> list[Decimal]:
    """Split ``total`` across ``weights`` proportionally, exactly, in minor units.

    Uses the largest remainder method: each share is truncated towards zero, then the
    leftover minor units are handed out to the shares with the largest truncated remainders
    (ties go to the earlier position). The result always sums to ``total`` exactly.
    """
    if not weights:
        return []
    weight_sum = sum(weights, ZERO)
    if weight_sum == 0 or total == 0:
        return [ZERO for _ in weights]
    unit = unit_of(minor)
    raw = [total * w / weight_sum for w in weights]
    shares = [r.quantize(unit, rounding=ROUND_DOWN) for r in raw]
    leftover_units = int(((total - sum(shares, ZERO)) / unit).to_integral_value())
    if leftover_units:
        step = unit if leftover_units > 0 else -unit
        order = sorted(range(len(raw)), key=lambda i: (-abs(raw[i] - shares[i]), i))
        for i in order[: abs(leftover_units)]:
            shares[i] += step
    return shares
