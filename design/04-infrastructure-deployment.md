# 04 — Infrastructure & Deployment

## 1. Environments

| Environment | Purpose | Data | Hosting |
| --- | --- | --- | --- |
| `local` | Development | Seed data | Docker Compose for Postgres/MinIO/Mailpit; app and Vite dev server run natively for hot reload |
| `ci` | Automated tests | Ephemeral | GitHub Actions with service containers / testcontainers |
| `staging` | Pre-release verification, template review | Synthetic | Same platform as production, smaller instance |
| `production` | Live | Real | See section 4 |

## 2. Repository layout (top level)

```
invoice-generator/
├── design/                     # this specification
├── src/invoice_generator/      # Python backend package (see 08-backend-lld.md)
├── frontend/                   # React SPA (see 11-gui-frontend.md)
├── migrations/                 # Alembic env + versions
├── tests/                      # backend tests (unit, integration, render)
├── scripts/                    # dev utilities (seed, regenerate thumbnails, golden images)
├── deploy/
│   ├── Dockerfile
│   ├── docker-compose.yml      # local services
│   └── fly.toml / render.yaml  # chosen platform config
├── .github/workflows/          # CI/CD
├── pyproject.toml
└── uv.lock
```

## 3. Container image

Single multi-stage image so that the SPA, API, templates and fonts ship together and are always version-consistent.

```dockerfile
# Stage 1 — build the SPA
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build                 # outputs /web/dist

# Stage 2 — resolve Python deps
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS py
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src/ ./src/
COPY migrations/ ./migrations/
RUN uv sync --frozen --no-dev

# Stage 3 — runtime
FROM python:3.12-slim-bookworm
RUN useradd --create-home --uid 10001 app
WORKDIR /app
COPY --from=py /app /app
COPY --from=web /web/dist /app/static
ENV PATH="/app/.venv/bin:$PATH" \
    STATIC_DIR=/app/static \
    PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER app
EXPOSE 8000
CMD ["gunicorn", "invoice_generator.main:app", "-k", "uvicorn.workers.UvicornWorker", "-b", "0.0.0.0:8000", "--workers", "2"]
```

Notes:

- Fonts and Typst templates live inside the Python package, so they are copied with `src/`. No system fonts, no TeX distribution, no headless browser: the image stays small (target under 250 MB).
- The `typst` wheel includes the compiler; no separate binary is needed in the image.
- Migrations run as a release step (`alembic upgrade head`), not on app start, to avoid races between replicas.

## 4. Production topology

Recommended starting point: a managed container platform (Fly.io, Render, Railway or Google Cloud Run) plus managed Postgres and S3-compatible storage. Alternative for cost control: one VPS with Docker Compose and Caddy.

```mermaid
flowchart LR
    u([Users]) --> cdn[Platform edge / TLS]
    cdn --> app1[App container #1]
    cdn --> app2[App container #2]
    app1 & app2 --> pg[(Managed PostgreSQL<br/>PITR backups)]
    app1 & app2 --> s3[(S3 / R2 bucket<br/>private, versioned)]
    app1 & app2 --> mail[(Email provider)]
    app1 & app2 --> sentry[(Sentry)]
```

| Resource | Starting size |
| --- | --- |
| App | 2 instances × 1 vCPU / 1 GB RAM (rendering is CPU-bound; memory per render is small) |
| Postgres | Smallest managed tier with point-in-time recovery |
| Bucket | Private, server-side encryption on, object versioning on, lifecycle rule deleting draft render cache objects after 7 days (if cached in bucket) |

## 5. Configuration

All configuration via environment variables, parsed into a single `Settings` object.

| Variable | Example | Notes |
| --- | --- | --- |
| `APP_ENV` | `production` | `local`, `ci`, `staging`, `production` |
| `DATABASE_URL` | `postgresql+asyncpg://...` | |
| `SECRET_KEY` | 64 random bytes, base64 | Signs CSRF tokens and password-reset tokens |
| `SESSION_TTL_DAYS` | `30` | Sliding expiry |
| `S3_ENDPOINT_URL` | `http://minio:9000` | Omit for AWS |
| `S3_BUCKET` | `invoice-generator` | |
| `S3_ACCESS_KEY_ID` / `S3_SECRET_ACCESS_KEY` | | |
| `EMAIL_BACKEND` | `smtp` / `postmark` / `console` | |
| `EMAIL_FROM` | `Invoices <no-reply@example.com>` | |
| `RENDER_WORKERS` | `4` | Size of render pool |
| `RENDER_TIMEOUT_SECONDS` | `10` | Hard limit per compile |
| `PREVIEW_CACHE_MB` | `128` | In-memory LRU for preview outputs |
| `SENTRY_DSN` | | Optional |
| `CORS_ORIGINS` | `http://localhost:5173` | Local only; production is same-origin |
| `PUBLIC_BASE_URL` | `https://app.example.com` | For links in emails |

## 6. Local development

```yaml
# deploy/docker-compose.yml (services only; the app runs natively)
services:
  postgres:
    image: postgres:16
    environment: { POSTGRES_USER: app, POSTGRES_PASSWORD: app, POSTGRES_DB: invoices }
    ports: ["5432:5432"]
    volumes: [pgdata:/var/lib/postgresql/data]
  minio:
    image: minio/minio
    command: server /data --console-address ":9001"
    ports: ["9000:9000", "9001:9001"]
  mailpit:
    image: axllent/mailpit
    ports: ["1025:1025", "8025:8025"]
volumes: { pgdata: {} }
```

Developer workflow:

1. `docker compose -f deploy/docker-compose.yml up -d` (Docker is not installed on the dev machine yet; the local Homebrew Postgres 16 can stand in, and MinIO can run as a native binary, or a local-filesystem storage backend can be used in `local` mode — see `LocalStorage` in [08-backend-lld.md](08-backend-lld.md)).
2. `uv sync` then `uv run alembic upgrade head` then `uv run invoice-generator dev` (runs Uvicorn with reload).
3. `cd frontend && npm install && npm run dev` (Vite on :5173 proxies `/api` to :8000).
4. `uv run invoice-generator templates preview meridian --data tests/fixtures/sample_invoice.json` renders a template straight to PDF/PNG for template work without the UI.

The existing `[project.scripts] invoice-generator = "invoice_generator:main"` entry point becomes a small CLI (Typer or argparse) with subcommands `serve`, `dev`, `migrate`, `templates preview`, `templates thumbnails`, `seed`.

## 7. CI/CD (GitHub Actions)

```mermaid
flowchart LR
    pr[Pull request] --> lint[Lint & typecheck<br/>ruff, mypy, eslint, tsc]
    pr --> unit[Unit tests<br/>pytest, vitest]
    pr --> integ[Integration tests<br/>Postgres + MinIO]
    pr --> visual[Template visual regression<br/>golden PNG diff + veraPDF]
    lint & unit & integ & visual --> build[Build image]
    build --> e2e[Playwright E2E against image]
    main[Merge to main] --> staging[Deploy staging<br/>run migrations]
    staging --> smoke[Smoke tests]
    smoke --> approve{Manual approve}
    approve --> prod[Deploy production]
```

- Visual regression artefacts (diff images) are uploaded on failure so template changes can be reviewed visually in the PR.
- Images are tagged with the git SHA; production deploys are promotions of the exact staging image.

## 8. Observability

| Signal | Implementation |
| --- | --- |
| Logs | structlog JSON to stdout; fields: `ts`, `level`, `event`, `request_id`, `account_id` (never PII like emails), `route`, `status`, `duration_ms` |
| Render metrics | log event per render: `template`, `format`, `pages`, `duration_ms`, `cache_hit`; export as OpenTelemetry metrics if enabled |
| Errors | Sentry with PII scrubbing; Typst compile errors include the template diagnostics |
| Health | `GET /healthz` (process alive), `GET /readyz` (DB reachable, bucket reachable, fonts loaded) |
| Alerts | Error rate > 2% for 5 min; p95 preview latency > 1 s for 10 min; DB connections saturated |

## 9. Backups and data retention

- Postgres: managed PITR (7–30 days) plus a nightly logical dump to a separate bucket/account.
- Bucket: versioning on; issued PDFs are never overwritten (content-addressed keys).
- Restore drill once per quarter (documented runbook).
- Account deletion: hard-delete after 30-day grace period, including bucket objects; note that users may have legal retention duties for invoices, so the UI prompts them to export first.
