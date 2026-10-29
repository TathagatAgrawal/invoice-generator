# 13 — Testing & Quality

## 1. Test pyramid

| Layer | Scope | Tools | Runs |
| --- | --- | --- | --- |
| Unit (domain) | `calc`, `numbering`, `lifecycle`, `validation`, `money` | pytest, Hypothesis | Every commit, < 10 s |
| Unit (rendering) | Render-model builder, formatting per locale, QR payloads, style normalisation, contrast | pytest | Every commit |
| Template compile matrix | Every template × fixture × option combination compiles with zero warnings | `invoice-generator templates check` | Every PR |
| Visual regression | Page PNGs at 96 ppi compared to committed goldens | pytest + Pillow/pixelmatch | Every PR touching rendering |
| PDF content | Text extraction asserts numbers, totals, labels appear; injection strings appear literally | pypdf/pdfplumber | Every PR |
| PDF/A conformance | veraPDF on issued-mode renders of all fixtures | veraPDF container | Every PR touching rendering |
| Integration | Repositories, services, migrations, storage against real Postgres + MinIO | testcontainers | Every PR |
| API | Every route: happy path, validation errors, auth, cross-account isolation, version conflicts | httpx AsyncClient | Every PR |
| Frontend unit | Components, decimal input, zod schemas, hooks (debounce/abort) | Vitest + Testing Library | Every PR |
| E2E | Critical journeys in a real browser against the built image | Playwright + axe | Every PR (smoke subset), nightly (full) |
| Performance | Preview and render latency budgets | pytest-benchmark / k6 | Nightly |

## 2. Calculation engine

- Golden cases: the worked example in [06-calculation-engine.md](06-calculation-engine.md) plus ~30 hand-verified cases (JPY, BHD, tax-inclusive, per-line vs per-rate rounding, negative lines, 100% discount, cash rounding to 0.05/1.00, mixed exempt and taxed lines).
- Property-based tests for every invariant listed in section 6 of that document, with Hypothesis strategies generating decimals with bounded precision, 0–50 lines, 0–3 taxes per line, random sections.
- Cross-check: an independent "naive" reference implementation (slow, obviously correct, using `fractions.Fraction`) compared with the engine for random inputs.

## 3. Numbering

- Pattern parsing/formatting table tests.
- Concurrency test: 20 concurrent `issue` calls for different drafts on the same sequence produce 20 distinct, gap-free numbers.
- Failure test: renderer raises during issue → sequence value unchanged, document still draft.
- Period reset tests: calendar year and fiscal year (April start) boundaries.

## 4. Visual regression for templates

- Goldens live in `tests/render/goldens/{template}/{fixture}/{variant}/page-{n}.png`.
- Rendering is deterministic (bundled fonts only, fixed PDF date), so a strict per-pixel comparison with a tiny tolerance (anti-aliasing) is viable.
- `scripts/update_goldens.py` regenerates goldens; PRs that change goldens must include the before/after images in the CI artifacts and get a design review.
- Variants per template: default; each swatch on `typical-services`; compact density; US Letter; all options on; all options off.

## 5. End-to-end journeys (Playwright)

1. Sign up → onboarding (profile, defaults, template) → create first invoice from scratch → preview updates → issue → download PDF (assert file and number).
2. Duplicate invoice → change client and quantities → issue → number increments.
3. Add catalog items and clients from the editor (quick create).
4. Change style (template, accent, fonts) → preview changes → save as default → new invoice uses it.
5. Record partial payment → mark paid → dashboard totals update; void an invoice.
6. Validation: attempt to issue incomplete invoice → checklist → fix → issue.
7. Concurrency: two tabs editing the same draft → 409 handling.
8. Accessibility: axe scan on each main screen with no serious violations.

## 6. Performance budgets (checked nightly, alert on regressions > 20%)

| Operation | Budget (p95, 1 vCPU) |
| --- | --- |
| Preview, 1-page invoice, SVG (server time) | 150 ms |
| Preview, 5-page invoice, SVG | 400 ms |
| Issue (render PDF/A + upload + commit) | 1 s |
| Document list (50 rows) | 100 ms |
| SPA initial load (gzip JS) | < 300 KB, LCP < 2 s on fast 3G emulation |

## 7. Static quality gates (CI must pass)

- ruff (lint + format check), mypy strict, import-linter contracts.
- Docstrings present on every module, function and method (`ruff` pydocstyle rules `D100–D107` enabled, per the project owner's convention).
- ESLint, `tsc --noEmit`, Prettier check.
- Coverage: domain ≥ 95% lines, overall backend ≥ 85%, frontend ≥ 70% (enforced, but not chased for its own sake).
- `pip-audit`, `npm audit --omit=dev`, image scan: no high/critical vulnerabilities.

## 8. Definition of done (per feature)

1. Code + tests + docstrings; CI green.
2. API changes reflected in OpenAPI and regenerated frontend types.
3. If a template changes: goldens updated and reviewed, `templates check` clean, veraPDF clean.
4. If behaviour changes: the relevant document in `design/` updated in the same PR.
