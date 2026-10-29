# 03 — Tech Stack

Versions are the minimum to target; pin exact versions in `uv.lock` and `package-lock.json` at implementation time. As of writing, Typst 0.15.1 is installed locally.

## 1. Backend (Python)

| Concern | Choice | Why |
| --- | --- | --- |
| Language | Python 3.12 (as already set in `.python-version`) | Project baseline; `Decimal`, typing and performance are all good enough. |
| Package/project manager | **uv** (already in use, `uv_build` backend) | Fast, lockfile-based, manages Python versions. |
| Web framework | **FastAPI** | Async, first-class Pydantic integration, automatic OpenAPI which we use to generate frontend types. |
| ASGI server | **Uvicorn** (with `uvloop`, `httptools`) behind **Gunicorn** in production, or Uvicorn workers directly | Standard, battle-tested. |
| Validation / schemas | **Pydantic v2** | Shared models for API I/O and the render model; fast Rust core. |
| Settings | **pydantic-settings** | Typed env-var config. |
| ORM | **SQLAlchemy 2.0** (async, typed `Mapped[]` style) with **asyncpg** | Mature, explicit, supports `SELECT ... FOR UPDATE`, JSONB, numeric. |
| Migrations | **Alembic** | Standard companion to SQLAlchemy. |
| PDF engine | **Typst** via the **`typst`** PyPI package (typst-py) | In-process compile to PDF/SVG/PNG, no external binary, millisecond compile times. See [09-pdf-rendering.md](09-pdf-rendering.md). |
| Locale formatting | **Babel** | CLDR-backed currency, number and date formatting for any locale (e.g. `₹1,23,456.00` for `en_IN`, `1.234,56 €` for `de_DE`). |
| Amount in words | **num2words** | Multi-language number-to-words, including Indian numbering (lakh/crore) for `en_IN`. |
| QR codes | **segno** | Pure Python, outputs SVG, supports UPI and EPC (SEPA) payloads. |
| Images | **Pillow** (raster re-encode, resize, metadata strip), **cairosvg** or **resvg-py** (rasterise SVG uploads) | Safe asset normalisation. |
| Content sniffing | **python-magic** or `filetype` | Validate uploads by bytes, not extension. |
| Password hashing | **argon2-cffi** | Argon2id, the current OWASP recommendation. |
| Object storage client | **aioboto3** (or `obstore`) | S3-compatible, works with MinIO, S3, R2. |
| Email | **aiosmtplib** (dev/self-host) or provider SDK (Postmark/Resend) behind an interface | Swappable. |
| Background jobs (post-MVP) | **procrastinate** (Postgres-based) | No new infrastructure. |
| Logging | **structlog** | Structured JSON logs with context binding. |
| Errors | **sentry-sdk** | Error tracking. |
| Rate limiting | **slowapi** or a small Postgres/in-memory token bucket | Protect auth and render endpoints. |

### Development and quality tools

| Tool | Use |
| --- | --- |
| **ruff** | Lint + format (replaces black, isort, flake8). |
| **mypy** (strict) or **pyright** | Static typing; pick one and enforce in CI. Recommendation: mypy strict with the Pydantic and SQLAlchemy plugins. |
| **pytest**, **pytest-asyncio**, **httpx** | Unit and API tests. |
| **hypothesis** | Property-based tests for the calculation engine. |
| **testcontainers** (Postgres, MinIO) | Integration tests against real services. |
| **pypdf** / **pdfplumber** | Assert text content of generated PDFs. |
| **pymupdf** or **pdf2image** + **pixelmatch**/Pillow diff | Visual regression on rendered pages (or use Typst's own PNG output directly). |
| **veraPDF** (in CI container) | Validate PDF/A conformance of issued PDFs. |
| **pre-commit** | Run ruff, mypy, prettier, eslint on commit. |

Coding convention (from the project owner's global instructions): every Python module has a module docstring and every function and method, including private helpers and tests, has a docstring.

## 2. Frontend

| Concern | Choice | Why |
| --- | --- | --- |
| Language | **TypeScript** (strict) | Type safety shared with backend via OpenAPI codegen. |
| Framework | **React 19** | Largest ecosystem for form-heavy apps and component libraries. |
| Build tool | **Vite** | Fast dev server, simple static build output that FastAPI can serve. |
| Routing | **TanStack Router** | Type-safe routes and search params (list filters live in the URL). |
| Server state | **TanStack Query** | Caching, background refetch, optimistic updates, request cancellation (used for preview). |
| Forms | **react-hook-form** + **zod** | Performant large dynamic forms (line item arrays), schema validation. |
| API client | **openapi-typescript** + **openapi-fetch** | Types generated from FastAPI's OpenAPI document; no hand-written DTOs. |
| UI components | **shadcn/ui** (Radix primitives) + **Tailwind CSS v4** | Accessible primitives, owned source code, consistent design tokens. |
| Icons | **lucide-react** | Clean, consistent icon set. |
| Drag and drop | **dnd-kit** | Accessible sortable lists for line items and sections. |
| Colour picker | **react-colorful** | Tiny, accessible; wrapped to enforce contrast rules. |
| Number input | Custom component over `Intl.NumberFormat` + decimal string handling (no floats) | Money is edited as strings and sent as strings. |
| Toasts | **sonner** | Lightweight. |
| Tests | **Vitest**, **Testing Library**, **Playwright** (E2E) | Standard stack. |
| Lint/format | **ESLint** (typescript-eslint), **Prettier** | Standard. |

Node.js (LTS, 22.x or newer) is required for frontend development and the Docker build stage. It is not currently installed on the development machine.

## 3. Data and infrastructure

| Concern | Choice |
| --- | --- |
| Database | PostgreSQL 16+ (16 is installed locally via Homebrew) |
| Object storage | MinIO (local), AWS S3 or Cloudflare R2 (production) |
| Containers | Docker / OCI image, multi-stage build |
| Local orchestration | Docker Compose (app, postgres, minio, mailpit) |
| Reverse proxy / TLS | Platform-provided (Fly.io/Render) or Caddy on a VPS |
| CI/CD | GitHub Actions |
| Error tracking | Sentry |
| Metrics/traces | OpenTelemetry (optional), platform metrics |

## 4. Fonts (bundled, all SIL Open Font License)

Bundled under `src/invoice_generator/rendering/fonts/` and loaded explicitly, with system fonts ignored, so output is identical on every machine.

| Family | Role |
| --- | --- |
| Inter | Neutral modern sans (body, UI-like templates) |
| IBM Plex Sans, IBM Plex Mono | Technical/structured |
| Source Serif 4 | Readable modern serif |
| EB Garamond | Classic book serif |
| Fraunces | Expressive display serif (headings only) |
| Manrope | Geometric friendly sans |
| Space Grotesk | Distinctive display sans (headings only) |
| JetBrains Mono | Monospace figures option |
| Noto Sans / Noto Serif (+ script subsets post-MVP) | Fallback for glyphs missing from the primary fonts |

## 5. What we deliberately did not choose

| Rejected | Reason |
| --- | --- |
| Django | Excellent, but its server-rendered templates and admin are not what we need; the app is an API + SPA and FastAPI + Pydantic fits the render-model-centric design better. |
| HTMX + Jinja (server-rendered UI) | Good for simple CRUD, but the invoice editor (dynamic arrays, drag/drop, live preview with cancellation, colour picker) is a rich client-side interaction; React makes this far easier. |
| Next.js | SSR and a Node server are unnecessary; a static SPA served by FastAPI is simpler to deploy. |
| LaTeX, WeasyPrint, ReportLab, headless Chrome | See ADR-001 in [15-decision-log.md](15-decision-log.md). |
| Redis / Celery | Not needed at MVP scale; adds operational surface. |
| SQLite | Fine for a single-user desktop tool, but we need concurrent writers, `FOR UPDATE` row locks for numbering, and JSONB. |
