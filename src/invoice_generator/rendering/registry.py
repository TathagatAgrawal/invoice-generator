"""Template registry: loads template manifests and normalises a user's style against them."""

from __future__ import annotations

import tomllib
from functools import cache
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from invoice_generator.domain.models import StyleIn
from invoice_generator.rendering import colors

TEMPLATES_DIR = Path(__file__).parent / "templates"
DEFAULT_TEMPLATE = "meridian"


class Swatch(BaseModel):
    """A curated accent colour."""

    name: str
    hex: str


class FontPairing(BaseModel):
    """A curated combination of heading, body and figure fonts."""

    id: str
    name: str
    heading: str
    body: str
    figures: str


class OptionSpec(BaseModel):
    """A toggle the user can switch on or off for a template."""

    id: str
    label: str
    default: bool


class TemplateManifest(BaseModel):
    """Everything the editor needs to offer a template and validate a style for it."""

    id: str
    name: str
    version: int
    description: str
    accent_usage: str
    allow_custom_accent: bool = True
    defaults: dict[str, Any]
    swatches: list[Swatch]
    font_pairings: list[FontPairing]
    options: list[OptionSpec]


class NormalisedStyle(BaseModel):
    """A style resolved against its manifest, plus derived colour tokens for the template."""

    template_id: str
    accent: str
    accent_ink: str
    accent_tint: str
    accent_strong: str
    fonts: dict[str, str]
    logo_size: str
    density: str
    paper: str
    date_style: str
    currency_display: str
    options: dict[str, bool]


@cache
def manifests() -> dict[str, TemplateManifest]:
    """Load every ``templates/*/manifest.toml``, keyed by template id, in display order."""
    found: list[TemplateManifest] = []
    for path in sorted(TEMPLATES_DIR.glob("*/manifest.toml")):
        data = tomllib.loads(path.read_text())
        data["options"] = [{"id": key, **value} for key, value in data.get("options", {}).items()]
        found.append(TemplateManifest.model_validate(data))
    found.sort(key=lambda m: m.defaults.get("order", 99))
    return {m.id: m for m in found}


def get(template_id: str) -> TemplateManifest:
    """Return the manifest for ``template_id``, or the default template if it is unknown."""
    all_manifests = manifests()
    return all_manifests.get(template_id) or all_manifests[DEFAULT_TEMPLATE]


def normalise(style: StyleIn) -> tuple[NormalisedStyle, list[str]]:
    """Fill defaults, enforce accent contrast and resolve fonts; return style and warnings."""
    manifest = get(style.template_id)
    warnings: list[str] = []

    accent = colors.parse_hex(style.accent) or manifest.defaults["accent"]
    if not manifest.allow_custom_accent:
        accent = manifest.defaults["accent"]
    safe = colors.ensure_contrast(accent, usage=manifest.accent_usage)
    if safe.lower() != accent.lower():
        warnings.append(f"Accent {accent} was darkened to {safe} so text stays readable.")
        accent = safe

    pairing = next((p for p in manifest.font_pairings if p.id == style.font_pairing), manifest.font_pairings[0])
    options = {o.id: style.options.get(o.id, o.default) for o in manifest.options}

    normalised = NormalisedStyle(
        template_id=manifest.id,
        accent=accent,
        accent_ink=colors.best_ink(accent),
        accent_tint=colors.mix(accent, "#FFFFFF", 0.09),
        accent_strong=colors.mix(accent, "#000000", 0.85),
        fonts={"heading": pairing.heading, "body": pairing.body, "figures": pairing.figures},
        logo_size=style.logo_size,
        density=style.density,
        paper=style.paper,
        date_style=style.date_style,
        currency_display=style.currency_display,
        options=options,
    )
    return normalised, warnings
