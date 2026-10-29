"""Compile render models with Typst into PDF, SVG or PNG output.

Typst only reads files inside its project root, so the renderer prepares a writable render
root containing a copy of the templates and a ``jobs`` directory. Each render writes its
``data.json`` and image assets into a fresh job directory, compiles, and removes it again.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import threading
import uuid
from collections import OrderedDict
from pathlib import Path
from typing import Literal

import typst

from invoice_generator.rendering.registry import TEMPLATES_DIR

FONTS_DIR = Path(__file__).parent / "fonts"
Format = Literal["pdf", "svg", "png"]


class RenderError(RuntimeError):
    """Raised when Typst fails to compile a document."""


class Renderer:
    """Turns a render model and its assets into output bytes, with a small result cache."""

    def __init__(self, render_root: Path | None = None, cache_size: int = 64, *, strict: bool = False) -> None:
        """Prepare the render root, load the bundled fonts once and set up the cache.

        With ``strict`` set, any Typst warning (for example an unknown font) is an error;
        tests use this so template mistakes cannot slip through silently.
        """
        self.strict = strict
        self.root = render_root or Path(tempfile.mkdtemp(prefix="invoice-render-"))
        templates = self.root / "templates"
        if templates.exists():
            shutil.rmtree(templates)
        shutil.copytree(TEMPLATES_DIR, templates, ignore=shutil.ignore_patterns("*.toml", "*.png"))
        (self.root / "jobs").mkdir(exist_ok=True)
        self.fonts = typst.Fonts(include_system_fonts=False, include_embedded_fonts=False, font_paths=[str(FONTS_DIR)])
        self._cache: OrderedDict[str, list[bytes]] = OrderedDict()
        self._cache_size = cache_size
        self._lock = threading.Lock()

    def render(
        self,
        model: dict,
        assets: dict[str, bytes],
        fmt: Format = "pdf",
        *,
        pdf_standard: str | None = None,
        ppi: float = 144,
    ) -> list[bytes]:
        """Render ``model`` with its template; returns one item for PDF, one per page otherwise."""
        data = json.dumps(model, sort_keys=True, ensure_ascii=False).encode()
        key = self._cache_key(data, assets, fmt, pdf_standard, ppi)
        with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
                return self._cache[key]

        job_id = uuid.uuid4().hex
        job_dir = self.root / "jobs" / job_id
        job_dir.mkdir()
        try:
            (job_dir / "data.json").write_bytes(data)
            for name, content in assets.items():
                (job_dir / name).write_bytes(content)
            template = self.root / "templates" / model["style"]["template_id"] / "template.typ"
            try:
                output, warnings = typst.compile_with_warnings(
                    str(template),
                    root=str(self.root),
                    font_paths=self.fonts,
                    sys_inputs={"job": f"/jobs/{job_id}/"},
                    format=fmt,
                    ppi=ppi if fmt == "png" else None,
                    pdf_standards=[pdf_standard] if pdf_standard else [],
                )
            except typst.TypstError as exc:
                raise RenderError(exc.message) from exc
            if self.strict and warnings:
                raise RenderError("; ".join(w.message for w in warnings))
        finally:
            shutil.rmtree(job_dir, ignore_errors=True)

        pages = output if isinstance(output, list) else [output]
        with self._lock:
            self._cache[key] = pages
            while len(self._cache) > self._cache_size:
                self._cache.popitem(last=False)
        return pages

    @staticmethod
    def _cache_key(data: bytes, assets: dict[str, bytes], fmt: str, pdf_standard: str | None, ppi: float) -> str:
        """Hash everything that influences the output into a cache key."""
        digest = hashlib.sha256(data)
        for name in sorted(assets):
            digest.update(name.encode())
            digest.update(hashlib.sha256(assets[name]).digest())
        digest.update(f"{fmt}|{pdf_standard}|{ppi}".encode())
        return digest.hexdigest()
