# Invoice Generator — Technical Specification

This directory holds the complete design for the Invoice Generator web app. A first MVP slice is implemented (see the *MVP slice* section of [14-roadmap.md](14-roadmap.md)); the rest is still to be built. The documents are written so that an engineer (or an agent) can implement the system milestone by milestone without needing to make major design decisions on the fly.

## What we are building

A web app where a user sets up their business identity once (name, logo, address, contacts, tax IDs, bank details), keeps an address book of clients and a catalog of reusable products and services, and then creates invoices (and related documents such as quotes and credit notes) from line items of any kind: goods sold, services rendered, hours billed, expenses passed through, fees, and so on. Every document is rendered to a pixel-perfect PDF using one of a small, curated set of premium templates. Users can customise each template within safe limits (accent colour, font pairing, logo size, density, which columns are shown), but cannot break the layout.

## Key decisions at a glance

| Area | Decision | Where it is justified |
| --- | --- | --- |
| PDF engine | **Typst** (via the `typst` Python package, in-process) | [09-pdf-rendering.md](09-pdf-rendering.md), [15-decision-log.md](15-decision-log.md) |
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0 (async), Alembic | [03-tech-stack.md](03-tech-stack.md) |
| Frontend | React + TypeScript SPA (Vite), TanStack Query/Router, react-hook-form + zod, Tailwind + shadcn/ui | [11-gui-frontend.md](11-gui-frontend.md) |
| Database | PostgreSQL 16 | [05-domain-and-data-model.md](05-domain-and-data-model.md) |
| File storage | S3-compatible object storage (MinIO locally, S3/R2 in production) | [04-infrastructure-deployment.md](04-infrastructure-deployment.md) |
| Live preview | Server-side Typst render to SVG, so the preview is the exact PDF layout | [09-pdf-rendering.md](09-pdf-rendering.md) |
| Money | `Decimal` everywhere, all maths in Python, templates never compute | [06-calculation-engine.md](06-calculation-engine.md) |
| Templates | 9 launch designs: Meridian, Plain, Brief, Ledger, Heritage, Atelier, Monolith, Slate, Grid | [10-invoice-templates.md](10-invoice-templates.md) |
| Deployment | Single container (API + static SPA) + Postgres + object storage | [04-infrastructure-deployment.md](04-infrastructure-deployment.md) |

## Document index

| # | Document | Contents |
| --- | --- | --- |
| 01 | [Product requirements](01-product-requirements.md) | Personas, use cases, feature list, MVP scope, non-goals |
| 02 | [System architecture (HLD)](02-system-architecture-hld.md) | Components, context and container diagrams, key flows |
| 03 | [Tech stack](03-tech-stack.md) | Every library and tool, with the reason it was chosen |
| 04 | [Infrastructure & deployment](04-infrastructure-deployment.md) | Environments, containers, CI/CD, config, observability, backups |
| 05 | [Domain & data model](05-domain-and-data-model.md) | Entities, relationships, database schema, invoice lifecycle |
| 06 | [Calculation engine](06-calculation-engine.md) | Exact algorithm for line totals, discounts, taxes, rounding |
| 07 | [API specification](07-api-specification.md) | REST endpoints, payloads, errors, pagination |
| 08 | [Backend LLD](08-backend-lld.md) | Package layout, modules, classes, services, transactions |
| 09 | [PDF rendering](09-pdf-rendering.md) | Typst pipeline, render model contract, fonts, caching, preview |
| 10 | [Invoice templates](10-invoice-templates.md) | The nine designs in detail, shared design system, customisation knobs |
| 11 | [GUI / frontend](11-gui-frontend.md) | Screens, wireframes, editor UX, state management, frontend architecture |
| 12 | [Security & privacy](12-security-privacy.md) | Auth, authorisation, threat model, data handling |
| 13 | [Testing & quality](13-testing-quality.md) | Test pyramid, visual regression for templates, CI gates |
| 14 | [Roadmap](14-roadmap.md) | Milestones with concrete task lists and exit criteria |
| 15 | [Decision log](15-decision-log.md) | Architecture decision records (ADRs) with alternatives considered |

## Reading order

For a quick understanding read this file, then 01, 02 and 10. To implement, follow [14-roadmap.md](14-roadmap.md); each milestone links to the documents it needs.

## Conventions used in these documents

- "MUST", "SHOULD" and "MAY" are used in their RFC 2119 sense.
- Code snippets are illustrative contracts, not final code. Names in them are the intended names unless a later decision changes them.
- Anything marked **Spike** must be verified with a small throwaway experiment before the surrounding design is relied on.
- Diagrams use Mermaid, which renders natively on GitHub.
