# 14 — Implementation Roadmap

Milestones are sequenced so that the riskiest and most valuable part — rendering beautiful, correct PDFs — is proven early, before building the full web app around it. Each milestone ends in something demonstrable.

```mermaid
flowchart LR
    M0[M0 Foundations] --> M1[M1 Domain core]
    M1 --> M2[M2 Rendering engine<br/>+ first template]
    M2 --> M3[M3 All six templates]
    M1 --> M4[M4 API + persistence]
    M2 --> M4
    M4 --> M5[M5 Frontend MVP]
    M3 --> M5
    M5 --> M6[M6 Hardening & launch]
    M6 --> P[Post-MVP phases]
```

M3 (templates) and M4 (API) can run in parallel once M2 is done.

## MVP slice (implemented)

A first, testable slice was built ahead of the milestones below so the core product (enter an invoice, see it live, download a beautiful PDF) can be tried immediately. It covers most of M1 and M2–M3 and a thin version of M5:

- **Done**: the calculation engine with golden and randomised invariant tests; locale formatting and amount in words; the render model and Typst renderer with bundled fonts; nine templates (Plain, Brief and Heritage were added to the original six at the product owner's request); the stateless API (`/api/templates`, `/api/preview`, `/api/pdf`, thumbnails); an editor UI with live preview; a CLI (`serve`, `render`); CI for formatting, linting and tests.
- **Deliberate deviations, to be replaced by the planned design**:
  - The editor is plain HTML, CSS and JavaScript served by FastAPI, not the React/TypeScript SPA of [11-gui-frontend.md](11-gui-frontend.md); Node.js was not available and a build step was not needed to test the core. M5 replaces it.
  - The server is stateless: the browser keeps the invoice and business details in local storage. There is no database, accounts, clients/catalog, numbering, issue/lock or payments yet (M4).
  - Addresses are free-form multi-line text rather than the structured `Address` of [05-domain-and-data-model.md](05-domain-and-data-model.md).
  - Logos travel inline as `data:` URLs (PNG/JPEG/WebP, re-encoded server-side); there is no asset store yet.
  - Rendering runs in FastAPI's thread pool; Spike R1 found that the `typst` package exposes everything needed (`Fonts` reuse, `sys_inputs`, SVG/PNG/PDF output, PDF/A, warnings), so the in-process design stands.
- **Known limitation**: no CJK fonts are bundled yet (P9). Fullwidth currency signs are normalised and CJK amount-in-words is omitted, but CJK text in names or descriptions will not render.

---

## M0 — Foundations

**Goal**: an empty but production-shaped project.

- [ ] Restructure `src/invoice_generator/` into the package layout in [08-backend-lld.md](08-backend-lld.md) (empty modules with docstrings).
- [ ] Add dependencies with `uv add` (FastAPI, Pydantic, SQLAlchemy, asyncpg, Alembic, typst, Babel, num2words, segno, Pillow, argon2-cffi, structlog, pydantic-settings) and dev deps (pytest, pytest-asyncio, hypothesis, httpx, testcontainers, ruff, mypy, import-linter, pypdf).
- [ ] Configure ruff (incl. pydocstyle), mypy strict, import-linter contracts, pre-commit.
- [ ] `Settings`, structlog setup, `create_app()` with `/healthz`, CLI skeleton (`serve`, `dev`).
- [ ] Alembic initialised; Docker Compose for Postgres/MinIO/Mailpit (or native equivalents, since Docker is not installed yet).
- [ ] Scaffold `frontend/` with Vite + React + TS + Tailwind + shadcn; dev proxy to the API (requires installing Node.js).
- [ ] GitHub Actions: lint, typecheck, test jobs.
- [ ] **Spike R1** from [09-pdf-rendering.md](09-pdf-rendering.md): verify typst-py capabilities (root, font paths, ignoring system fonts, sys_inputs, svg/png output, PDF/A, compiler reuse, GIL behaviour). Record findings in [15-decision-log.md](15-decision-log.md).

**Exit**: `uv run invoice-generator dev` serves `/healthz`; CI green; spike results recorded.

## M1 — Domain core (pure Python)

- [ ] `domain/money.py`: currency precision, rounding helpers, `Discount`, `TaxComponent`.
- [ ] `domain/calc.py`: full algorithm (exclusive and inclusive, both tax rounding strategies, cash rounding, allocations).
- [ ] Golden tests + Hypothesis invariants + Fraction reference implementation.
- [ ] `domain/numbering.py`: pattern grammar, formatting, period computation.
- [ ] `domain/lifecycle.py`, `domain/validation.py` (lenient + strict).
- [ ] `domain/models.py`: Party, Address, StyleSettings, document draft model.

**Exit**: `pytest tests/domain` green with ≥ 95% coverage; worked example reproduces exactly.

## M2 — Rendering engine + first template (Meridian)

- [ ] Bundle fonts with licences; font loading.
- [ ] `RenderModel` Pydantic model (schema v1) + JSON Schema export for reference.
- [ ] `formatting.py` (Babel), amount in words, labels catalogue (English).
- [ ] `RenderModelBuilder` from domain document + `CalcResult`.
- [ ] `qr.py` (UPI, EPC).
- [ ] Workspace manager, render pool, timeout, preview cache.
- [ ] `templates/lib/` (tokens, components, page) and `meridian` template + manifest.
- [ ] Fixtures (section 4.1 of [10-invoice-templates.md](10-invoice-templates.md)).
- [ ] CLI: `templates preview`, `templates check`, `templates thumbnails`.
- [ ] Visual regression harness + goldens for Meridian; PDF text assertions; injection test; veraPDF check.

**Exit**: `invoice-generator templates preview meridian --data fixtures/typical-goods.json --out out.pdf` produces a polished PDF; all Meridian quality-bar items in [10-invoice-templates.md](10-invoice-templates.md) section 4 pass.

## M3 — Remaining templates

- [ ] Ledger, Atelier, Monolith, Slate, Grid — one PR each, each meeting the quality bar.
- [ ] Contrast logic + `TemplateRegistry.normalise`.
- [ ] Thumbnails for the gallery.
- [ ] Design review session across all six with real-looking sample data; iterate.

**Exit**: six templates, all fixtures × options clean, goldens committed.

## M4 — API and persistence

- [ ] ORM tables + Alembic migration (all tables in [05-domain-and-data-model.md](05-domain-and-data-model.md), including immutability trigger).
- [ ] Unit of work, account-scoped repositories.
- [ ] Storage (`LocalStorage`, `S3Storage`), asset upload pipeline.
- [ ] Auth (signup, login, logout, sessions, CSRF, password reset with console/Mailpit email).
- [ ] Routers: me, business profiles + sequences, clients, catalog, tax rates/groups, assets, templates, documents (CRUD, duplicate, validate, issue, void, payments, mark paid, pdf), render preview.
- [ ] Problem Details error mapping; optimistic locking; idempotency keys.
- [ ] API tests incl. cross-account isolation suite; numbering concurrency test.
- [ ] Seed command with a demo account.

**Exit**: full invoice lifecycle doable via HTTP (scripted with httpx); OpenAPI complete.

## M5 — Frontend MVP

- [ ] Generated API types and client; auth screens; app shell with sidebar and profile switcher.
- [ ] Onboarding wizard.
- [ ] Dashboard list with filters, summary cards, row actions.
- [ ] Document editor: details, parties (with quick-create client), items (field array, catalog autocomplete, sections, drag and drop, keyboard shortcuts), totals, notes/terms/payment, style panel (manifest-driven).
- [ ] Live preview pane (debounce, abort, keep previous, zoom, page nav).
- [ ] Autosave with conflict handling; issue flow with checklist; viewer for issued documents; payments.
- [ ] Clients, catalog, settings pages.
- [ ] Playwright journeys 1–8 from [13-testing-quality.md](13-testing-quality.md).

**Exit**: a new user can go from sign-up to downloaded, issued PDF in under 5 minutes.

## M6 — Hardening and launch

- [ ] Production Dockerfile, platform config, staging + production environments, migrations as release step.
- [ ] Sentry, structured logs, health checks, alerts, backups + restore drill.
- [ ] Security checklist ([12-security-privacy.md](12-security-privacy.md)), ZAP baseline, rate limits tuned.
- [ ] Performance budgets verified.
- [ ] Privacy policy, terms, DPA template.
- [ ] Beta with 5–10 real users; fix top issues.

**Exit**: public launch.

---

## Post-MVP phases

| Phase | Scope |
| --- | --- |
| P1 | Quotes/estimates (+ convert to invoice), proforma, credit notes |
| P2 | Payments ledger UI with partial payments, receipts |
| P3 | Email invoices from the app (procrastinate job queue, tracking), public share links |
| P4 | Recurring invoices; reminders for overdue invoices |
| P5 | Style presets UI, more templates, rich-text notes |
| P6 | Reports and exports (CSV/Excel, tax summaries) |
| P7 | E-invoicing (Factur-X/ZUGFeRD, UBL/Peppol), regional requirements on demand |
| P8 | Teams and roles; Google sign-in; 2FA/passkeys |
| P9 | More scripts (Devanagari, Arabic RTL, CJK) via font fallback; translated PDF labels for more locales |
| P10 | Optional in-browser preview via Typst WASM for zero-latency editing |

## Open questions for the product owner

1. Is the first target market India (GST-centric defaults, `en_IN`, UPI QR) or international? The design supports both; this only changes onboarding defaults and fixture priority.
2. Should there be a no-account "try it now" mode (local draft, download with watermark) to reduce sign-up friction? It is cheap to add later via the stateless preview endpoint.
3. Hosting preference (managed platform vs a VPS) and budget.
4. Brand name for the product (affects the app UI theme; templates are unaffected).
