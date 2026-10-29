# Invoice Generator

A web app for creating professional, polished invoices. Set up your business details once, keep a list of clients and reusable products and services, and produce invoices for anything you bill for: goods sold, services rendered, hours worked, expenses or fees. Every invoice is rendered to a pixel-perfect PDF using one of a curated set of premium templates, which you can customise within safe limits (accent colour, fonts, logo size, density, paper size and optional elements).

## Status

**Design phase.** The complete technical specification lives in [`design/`](design/README.md). Implementation has not started yet; it will follow the milestones in [`design/14-roadmap.md`](design/14-roadmap.md).

## Highlights

- **Any kind of line item**: products, services, expenses and fees, with quantities, units, item codes (SKU/HSN/SAC), line and document discounts, multiple tax rates per line, tax-inclusive pricing and optional sections with subtotals.
- **Your business identity on every invoice**: company name, logo, address, contact details, tax IDs, bank/payment details, signature, notes, terms and footer text.
- **Six curated templates**: Meridian (Swiss minimal), Ledger (classic formal), Atelier (editorial boutique), Monolith (bold modern), Slate (corporate sidebar) and Grid (technical). See [`design/10-invoice-templates.md`](design/10-invoice-templates.md).
- **Live preview** that shows exactly the PDF that will be produced, because both come from the same renderer.
- **Correct by construction**: exact decimal arithmetic, gap-free sequential numbering, and issued invoices that are locked and stored as archival PDF/A files.

## Planned tech stack

| Layer | Technology |
| --- | --- |
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic |
| PDF rendering | [Typst](https://typst.app) via the `typst` Python package, with bundled open-source fonts |
| Frontend | React + TypeScript (Vite), TanStack Query/Router, react-hook-form + zod, Tailwind CSS + shadcn/ui |
| Data | PostgreSQL 16, S3-compatible object storage |
| Tooling | uv, ruff, mypy, pytest, Hypothesis, Playwright, GitHub Actions |

The reasoning behind each choice is in [`design/03-tech-stack.md`](design/03-tech-stack.md) and [`design/15-decision-log.md`](design/15-decision-log.md).

## Design documents

| Document | Contents |
| --- | --- |
| [Overview](design/README.md) | Summary of key decisions and index |
| [Product requirements](design/01-product-requirements.md) | Personas, use cases, features, scope |
| [System architecture](design/02-system-architecture-hld.md) | Components and key flows |
| [Infrastructure & deployment](design/04-infrastructure-deployment.md) | Environments, containers, CI/CD |
| [Data model](design/05-domain-and-data-model.md) | Entities, schema, invoice lifecycle |
| [Calculation engine](design/06-calculation-engine.md) | Totals, discounts, taxes and rounding |
| [API specification](design/07-api-specification.md) | REST endpoints and conventions |
| [Backend LLD](design/08-backend-lld.md) | Package layout and services |
| [PDF rendering](design/09-pdf-rendering.md) | Typst pipeline and template contract |
| [GUI / frontend](design/11-gui-frontend.md) | Screens, wireframes, frontend architecture |
| [Security & privacy](design/12-security-privacy.md) | Auth, tenancy, upload and rendering safety |
| [Testing & quality](design/13-testing-quality.md) | Test strategy and CI gates |

## Development

Requirements: [uv](https://docs.astral.sh/uv/) and Python 3.12. Later milestones will also need Node.js 22+, PostgreSQL 16 and the bundled Typst toolchain.

```sh
uv sync
uv run invoice-generator
```

At this stage the entry point is only a placeholder; the full CLI (`serve`, `dev`, `migrate`, `templates preview`, …) is described in [`design/08-backend-lld.md`](design/08-backend-lld.md).
