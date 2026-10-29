# Invoice Generator

[![CI](https://github.com/TathagatAgrawal/invoice-generator/actions/workflows/ci.yml/badge.svg)](https://github.com/TathagatAgrawal/invoice-generator/actions/workflows/ci.yml)

A web app for creating professional, polished invoices. Enter your business details, your client, and whatever you are billing for (goods sold, services rendered, hours worked, expenses or fees), pick one of nine curated templates, and download a pixel-perfect PDF. The live preview is the real PDF layout, rendered by [Typst](https://typst.app) as you type.

## Quick start

Requirements: [uv](https://docs.astral.sh/uv/) (it installs Python 3.12 for you).

```sh
uv sync
uv run invoice-generator
```

Then open http://127.0.0.1:8000. The editor opens with a sample invoice; use **New invoice** to start your own (your business details, taxes and style are kept), and **Download PDF** to export.

Render without the UI:

```sh
uv run invoice-generator render --template heritage --out invoice.pdf              # bundled sample
uv run invoice-generator render --data my-invoice.json --out invoice.png           # one PNG per page
```

## What works today (MVP)

- **Any kind of line item**: products, services, hours, fees, with quantity, unit, item code (SKU/HSN/SAC), per-line discounts (percent or amount) and any number of tax rates per line.
- **Sections** with optional subtotals, reorderable items, and a document-level discount.
- **Taxes done properly**: per-rate breakdown (e.g. CGST + SGST), tax-inclusive pricing, per-rate or per-line tax rounding, and cash rounding of the total. All maths uses exact decimals; see [`design/06-calculation-engine.md`](design/06-calculation-engine.md).
- **Your business on every invoice**: logo, name, address, contacts, tax/registration IDs, payment details, UPI or payment-link QR code, notes, terms, footer and an optional signature block.
- **Locale-aware formatting**: currency, number and date formats for the chosen locale (e.g. `₹1,41,170.00` for India, `1.234,50 €` for Germany), plus amount in words.
- **Nine templates**, each customisable within safe limits (accent colour from curated swatches or a contrast-checked custom colour, font pairing, logo size, density, A4/US Letter, date style, optional elements, DRAFT/PAID/VOID stamps):

| Template | Character |
| --- | --- |
| Meridian | Swiss minimal; the default |
| Plain | No colour, one type size, one column |
| Brief | Compact and quiet: tight margins, one-row header, dense hairline table |
| Ledger | Classic formal letterhead with a fully ruled table |
| Heritage | Old-school bill-head: cream stock, ruled frame, ledger columns |
| Atelier | Editorial boutique with a display serif and headline amount |
| Monolith | Bold modern with a full-bleed colour band |
| Slate | Corporate, with a tinted side panel for sender details |
| Grid | Technical, with monospaced figures |

- **Archival PDFs**: downloads are PDF/A-2b with embedded, bundled fonts, so output is identical on every machine.

The MVP is deliberately stateless on the server: the invoice you are editing and your business details are saved in your browser's local storage. Accounts, a database, client and catalog management, invoice numbering and issuing (locking) are the next milestones; see [Roadmap](#roadmap).

## Project layout

```
src/invoice_generator/
├── domain/            # pure business logic: money helpers, calculation engine, input models
├── rendering/         # render-model builder, formatting, template registry, Typst renderer
│   ├── templates/     # one folder per template (template.typ + manifest.toml) and a shared lib/
│   └── fonts/         # bundled OFL fonts (fetched with scripts/fetch_fonts.py)
├── web/               # the editor UI (HTML/CSS/JS, served by FastAPI)
├── app.py             # FastAPI app: /api/templates, /api/preview, /api/pdf
└── cli.py             # `invoice-generator serve | render`
design/                # the full technical specification
tests/                 # calculation, rendering-matrix and API tests
```

## Development

```sh
uv run invoice-generator serve --reload   # auto-reload on code changes
uv run pytest                             # tests (calculation invariants, every template × edge case, API)
uv run ruff format . && uv run ruff check .
```

CI runs formatting, linting and the test suite on every push and pull request.

## Roadmap

The full design is in [`design/`](design/README.md), starting with the [overview](design/README.md) and the [roadmap](design/14-roadmap.md). Next up: persistence (PostgreSQL), accounts, clients and catalog, gap-free numbering with issue/lock, payments, and the React frontend described in [`design/11-gui-frontend.md`](design/11-gui-frontend.md).
