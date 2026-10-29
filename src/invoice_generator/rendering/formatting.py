"""Locale-aware formatting of money, quantities, percentages, dates and amounts in words.

Templates never format values themselves: every number and date in the render model is a
string produced here, using CLDR data via Babel.
"""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal

from babel import Locale, UnknownLocaleError
from babel.dates import format_date
from babel.numbers import format_currency, format_decimal, get_currency_name, get_currency_symbol
from num2words import CONVERTER_CLASSES, num2words

MINUS = "−"
# Fullwidth currency signs (used by CJK locales) are missing from the bundled Latin fonts.
FULLWIDTH = str.maketrans({"\uffe5": "\u00a5", "\uffe1": "\u00a3", "\uff04": "$", "\uffe0": "\u00a2"})
CJK_START = 0x2E80
ZERO_FRACTION_RE = re.compile(r",?\s*(and\s+|und\s+|et\s+)?(zero|null|zéro)\s+\w+$", re.IGNORECASE)


def parse_locale(raw: str) -> Locale:
    """Parse a locale identifier such as ``en_IN`` or ``de-DE``, falling back to ``en_US``."""
    try:
        return Locale.parse(raw.replace("-", "_"))
    except (UnknownLocaleError, ValueError, TypeError):
        return Locale.parse("en_US")


def parse_date(raw: str) -> date | None:
    """Parse an ISO ``YYYY-MM-DD`` string, returning ``None`` for blank or invalid input."""
    try:
        return date.fromisoformat(raw.strip()) if raw and raw.strip() else None
    except ValueError:
        return None


def _plain(value: Decimal) -> Decimal:
    """Strip trailing zeros without switching to exponent notation (``100`` not ``1E+2``)."""
    return value.quantize(Decimal(1)) if value == value.to_integral_value() else value.normalize()


class Formatter:
    """Formats values for one document according to its currency, locale and style options."""

    def __init__(self, currency: str, locale: str, date_style: str = "medium", currency_display: str = "symbol"):
        """Bind the formatter to a document's currency, locale and display preferences."""
        self.currency = currency.upper() or "USD"
        self.locale = parse_locale(locale)
        self.date_style = date_style
        self.currency_display = currency_display

    def _currency(self, value: Decimal, *, keep_precision: bool = False) -> str:
        """Format ``value`` with the currency symbol or code in the locale's pattern."""
        text = format_currency(
            value,
            self.currency,
            locale=self.locale,
            decimal_quantization=not keep_precision,
        )
        if self.currency_display == "code":
            symbol = get_currency_symbol(self.currency, locale=self.locale)
            if symbol != self.currency:
                text = text.replace(symbol, f"{self.currency} ").replace("  ", " ").strip()
        return text.replace("-", MINUS).translate(FULLWIDTH)

    def money(self, value: Decimal) -> str:
        """Format an amount already rounded to minor units."""
        return self._currency(value)

    def negative(self, value: Decimal) -> str:
        """Format an amount that is shown as a deduction (always with a minus sign)."""
        return MINUS + self._currency(abs(value)) if value else self._currency(value)

    def price(self, value: Decimal) -> str:
        """Format a unit price, keeping extra precision such as ``$0.0125`` when entered."""
        return self._currency(value, keep_precision=True)

    def number(self, value: Decimal) -> str:
        """Format a quantity without trailing zeros (``1.5``, ``500``, ``1,250``)."""
        return format_decimal(_plain(value), locale=self.locale, decimal_quantization=False).replace("-", MINUS)

    def percent(self, value: Decimal) -> str:
        """Format a percentage rate such as ``18%`` or ``12.5%``."""
        return f"{self.number(value)}%"

    def date(self, value: date | None) -> str | None:
        """Format a date in the document's chosen style, or ``None`` when absent."""
        if value is None:
            return None
        if self.date_style == "iso":
            return value.isoformat()
        return format_date(value, format=self.date_style, locale=self.locale)

    def amount_in_words(self, value: Decimal) -> str | None:
        """Spell out ``value`` in the document language, e.g. 'One lakh … rupees only'."""
        language = str(self.locale)
        if language not in CONVERTER_CLASSES:
            language = self.locale.language if self.locale.language in CONVERTER_CLASSES else "en"
        try:
            words = num2words(value, lang=language, to="currency", currency=self.currency)
        except (NotImplementedError, KeyError, TypeError, ValueError):
            try:
                whole = num2words(int(value), lang=language)
            except (NotImplementedError, KeyError, TypeError, ValueError):
                return None
            name = get_currency_name(self.currency, count=int(value), locale=self.locale)
            words = f"{whole} {name}"
        if any(ord(c) >= CJK_START for c in words):
            return None  # no bundled CJK font yet (roadmap P9)
        words = ZERO_FRACTION_RE.sub("", words)
        words = words[0].upper() + words[1:]
        return f"{words} only" if language.startswith("en") else words
