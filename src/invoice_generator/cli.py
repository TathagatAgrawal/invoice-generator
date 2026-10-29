"""Command-line interface: run the web app or render an invoice JSON file directly."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def serve(args: argparse.Namespace) -> None:
    """Start the web server."""
    import uvicorn

    print(f"Invoice Generator running at http://{args.host}:{args.port}")
    uvicorn.run("invoice_generator.app:app", host=args.host, port=args.port, reload=args.reload)


def render(args: argparse.Namespace) -> None:
    """Render an invoice JSON file to PDF, PNG or SVG (format taken from the output suffix)."""
    from invoice_generator.app import sample_invoice
    from invoice_generator.domain.models import InvoiceIn
    from invoice_generator.rendering.render_model import build
    from invoice_generator.rendering.renderer import Renderer

    data = json.loads(Path(args.data).read_text()) if args.data else sample_invoice()
    if args.template:
        data.setdefault("style", {})["template_id"] = args.template
    result = build(InvoiceIn.model_validate(data))
    for warning in result.warnings:
        print(f"warning: {warning}")
    out = Path(args.out)
    fmt = out.suffix.lstrip(".").lower()
    if fmt not in {"pdf", "png", "svg"}:
        raise SystemExit("output must end in .pdf, .png or .svg")
    pages = Renderer().render(result.model, result.assets, fmt, pdf_standard="a-2b" if fmt == "pdf" else None)  # type: ignore[arg-type]
    if len(pages) == 1:
        out.write_bytes(pages[0])
        print(f"wrote {out}")
        return
    for i, page in enumerate(pages, start=1):
        path = out.with_name(f"{out.stem}-{i}{out.suffix}")
        path.write_bytes(page)
        print(f"wrote {path}")


def main(argv: list[str] | None = None) -> None:
    """Parse arguments and dispatch to a subcommand (``serve`` by default)."""
    parser = argparse.ArgumentParser(prog="invoice-generator", description="Create polished invoice PDFs.")
    sub = parser.add_subparsers(dest="command")

    serve_parser = sub.add_parser("serve", help="run the web app (default)")
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", type=int, default=8000)
    serve_parser.add_argument("--reload", action="store_true", help="reload on code changes")
    serve_parser.set_defaults(func=serve)

    render_parser = sub.add_parser("render", help="render an invoice JSON file")
    render_parser.add_argument("--data", help="invoice JSON (defaults to the bundled sample)")
    render_parser.add_argument("--template", help="override the template id")
    render_parser.add_argument("--out", required=True, help="output path ending in .pdf, .png or .svg")
    render_parser.set_defaults(func=render)

    args = parser.parse_args(argv)
    if args.command is None:
        args = parser.parse_args(["serve", *(argv or [])])
    args.func(args)
