"""Colour utilities: parsing, mixing and WCAG contrast checks for accent colours."""

from __future__ import annotations

import re

HEX_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")
MIN_CONTRAST = 4.5


def parse_hex(raw: str) -> str | None:
    """Return ``raw`` as an upper-case ``#RRGGBB`` string, or ``None`` if it is not one."""
    match = HEX_RE.match(raw.strip()) if raw else None
    return f"#{match.group(1).upper()}" if match else None


def _rgb(hex_color: str) -> tuple[int, int, int]:
    """Split ``#RRGGBB`` into integer channels."""
    value = hex_color.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def _hex(rgb: tuple[float, float, float]) -> str:
    """Join channels (clamped to 0–255) back into ``#RRGGBB``."""
    return "#" + "".join(f"{max(0, min(255, round(c))):02X}" for c in rgb)


def luminance(hex_color: str) -> float:
    """Return the WCAG relative luminance of a colour."""

    def channel(c: int) -> float:
        """Linearise one sRGB channel."""
        s = c / 255
        return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in _rgb(hex_color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    """Return the WCAG contrast ratio between two colours (1–21)."""
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def mix(color: str, other: str, weight: float) -> str:
    """Blend ``weight`` of ``color`` with ``1 - weight`` of ``other``."""
    c1, c2 = _rgb(color), _rgb(other)
    return _hex(tuple(weight * x + (1 - weight) * y for x, y in zip(c1, c2, strict=True)))  # type: ignore[arg-type]


def best_ink(background: str) -> str:
    """Return white or near-black, whichever reads better on ``background``."""
    return "#FFFFFF" if contrast(background, "#FFFFFF") >= contrast(background, "#111111") else "#111111"


def ensure_contrast(accent: str, usage: str) -> str:
    """Darken ``accent`` until it reaches 4.5:1 against white.

    Templates that use the accent as text on white (``usage == "text"``) need the accent
    itself to contrast with white. Band templates put ink on the accent, and ``best_ink``
    already chooses black or white, so their accents are accepted as long as one of the
    two inks reaches 4.5:1.
    """
    if usage == "band" and max(contrast(accent, "#FFFFFF"), contrast(accent, "#111111")) >= MIN_CONTRAST:
        return accent
    color = accent
    for _ in range(40):
        if contrast(color, "#FFFFFF") >= MIN_CONTRAST:
            return color
        color = mix(color, "#000000", 0.93)
    return color
