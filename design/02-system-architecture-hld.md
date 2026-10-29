# 02 — System Architecture (High-Level Design)

## 1. Architectural style

A **modular monolith**: one Python service that exposes a JSON REST API and serves the compiled single-page app, backed by PostgreSQL and S3-compatible object storage. PDF rendering happens in-process through the Typst compiler (a Rust library exposed to Python), executed on a bounded worker pool so it never blocks the async event loop.

Why a monolith: the domain is small and tightly coupled (an invoice touches profiles, clients, catalog, taxes, numbering and rendering); one deployable is cheaper to run, simpler to reason about, and keeps transactions local. Module boundaries inside the codebase are enforced (see [08-backend-lld.md](08-backend-lld.md)) so that rendering could be split into its own service later if load ever requires it.

## 2. System context

```mermaid
flowchart LR
    user([User<br/>freelancer / small business])
    client([User's client<br/>receives PDF])
    app[Invoice Generator<br/>web app]
    email[(Transactional email<br/>provider)]
    obj[(Object storage)]

    user -- "HTTPS (browser)" --> app
    app -- "password reset, (post-MVP) invoice emails" --> email
    app -- "logos, issued PDFs" --> obj
    user -. "sends PDF manually (MVP)" .-> client
    email -. "post-MVP" .-> client
```

## 3. Containers

```mermaid
flowchart TB
    subgraph Browser
        spa[React SPA<br/>editor, lists, settings]
    end

    subgraph AppContainer["App container (one image)"]
        direction TB
        static[Static file serving<br/>SPA build]
        api[FastAPI REST API<br/>/api/v1]
        domain[Domain services<br/>invoices, numbering, calc]
        render[Render service<br/>Typst compiler + templates + fonts]
        pool[[Render worker pool<br/>bounded threads/processes]]
        api --> domain
        domain --> render
        render --> pool
    end

    pg[(PostgreSQL 16)]
    s3[(S3-compatible storage<br/>MinIO / S3 / R2)]
    mail[(SMTP / email API)]

    spa -- "JSON over HTTPS<br/>cookie session" --> api
    spa -- "GET /, /assets/*" --> static
    domain --> pg
    domain --> s3
    domain --> mail
```

| Container | Responsibility | Technology |
| --- | --- | --- |
| SPA | All UI: forms, list views, live preview viewer, style panel | React, TypeScript, Vite |
| API | AuthN/Z, validation, HTTP mapping, OpenAPI schema | FastAPI, Pydantic v2 |
| Domain services | Business rules: lifecycle, numbering, totals, snapshots | Plain Python modules |
| Render service | Build render model, compile Typst to PDF/SVG/PNG, cache | `typst` Python package, bundled fonts and templates |
| PostgreSQL | System of record | PostgreSQL 16 |
| Object storage | Uploaded images (logo, signature), issued PDFs, template thumbnails | S3 API |
| Email | Password reset; post-MVP sending invoices | SMTP or Postmark/Resend API |

There is deliberately **no Redis, no message queue and no separate worker service** in the MVP. Rendering is fast enough (tens of milliseconds per page) to do synchronously inside a request. If email sending or bulk exports are added, a lightweight Postgres-backed job queue (e.g. `procrastinate`) is the planned first step before introducing new infrastructure.

## 4. Key flows

### 4.1 Live preview while editing a draft

The editor never waits for a save to show the preview. It posts the current (possibly unsaved, possibly partially invalid) form state to a stateless preview endpoint.

```mermaid
sequenceDiagram
    autonumber
    participant UI as SPA (editor)
    participant API as FastAPI
    participant Calc as Calculation engine
    participant RM as Render-model builder
    participant TY as Typst (worker pool)

    UI->>UI: user edits field
    UI->>UI: debounce 250 ms, cancel in-flight preview
    UI->>API: POST /api/v1/render/preview {document draft, style}
    API->>API: lenient validation (drop incomplete lines)
    API->>Calc: compute totals (Decimal)
    Calc-->>API: computed document
    API->>RM: build render model (formatted strings, asset paths)
    RM->>TY: compile(template, data.json) as SVG
    TY-->>API: one SVG per page
    API-->>UI: {pages: [svg...], page_count, warnings}
    UI->>UI: swap preview pages (no flicker)
```

In parallel, the editor autosaves the draft (`PUT /api/v1/documents/{id}`) on a slower debounce (1.5 s) and on blur. Autosave and preview are independent so that a slow save never delays the preview.

### 4.2 Issuing an invoice

```mermaid
sequenceDiagram
    autonumber
    participant UI as SPA
    participant API as FastAPI
    participant SVC as DocumentService
    participant DB as PostgreSQL
    participant R as Renderer
    participant S3 as Object storage

    UI->>API: POST /documents/{id}/issue {expected_version}
    API->>SVC: issue(id)
    SVC->>DB: BEGIN; SELECT document FOR UPDATE
    SVC->>SVC: strict validation (all required fields)
    SVC->>DB: SELECT sequence FOR UPDATE; next_value += 1
    SVC->>SVC: assign number, freeze snapshot, compute totals
    SVC->>R: render PDF/A-2b
    R-->>SVC: pdf bytes + sha256
    SVC->>S3: PUT documents/{account}/{doc_id}/{sha256}.pdf
    SVC->>DB: UPDATE document SET status='issued', number, pdf_key, totals...; COMMIT
    API-->>UI: 200 {document}
```

If rendering or upload fails, the transaction rolls back, so the sequence number is not consumed and no gap appears. An orphaned object in storage (upload succeeded, commit failed) is harmless and removed by a periodic sweep keyed on objects not referenced by any document.

### 4.3 Downloading a PDF

- **Issued document**: stream the stored PDF from object storage (or redirect to a short-lived pre-signed URL). Never re-render: issued output must be byte-stable even if templates change later.
- **Draft**: render on demand with a "DRAFT" watermark, served with `Cache-Control: no-store`.

### 4.4 Uploading a logo

`POST /api/v1/assets` (multipart). The server validates type by content sniffing, re-encodes rasters to PNG (stripping metadata), sanitises SVG (or rasterises it; see [12-security-privacy.md](12-security-privacy.md)), caps dimensions at 2000 px, stores it under a content hash, and returns an asset ID that profiles and documents reference.

## 5. Cross-cutting concerns

| Concern | Approach |
| --- | --- |
| Authentication | Server-side sessions in Postgres, HttpOnly SameSite=Lax secure cookie; CSRF via double-submit token header. Details in [12-security-privacy.md](12-security-privacy.md). |
| Authorisation | Every row has `account_id`; all repository queries are scoped by the current account; enforced in one place (repository base class) and tested. |
| Concurrency control | Optimistic locking: every mutable aggregate has a `version` integer; updates must send the version they edited; mismatch returns 409. |
| Idempotency | `issue`, `void` and payment creation accept an `Idempotency-Key` header. |
| Validation | Two modes: **lenient** (preview, autosave of drafts) and **strict** (issue). The same Pydantic models, with a strict validator layer on top. |
| Time | All timestamps stored UTC (`timestamptz`); document dates are plain `date` values in the user's chosen calendar day (no timezone ambiguity on the PDF). |
| Logging/tracing | Structured JSON logs with request ID; OpenTelemetry traces optional; Sentry for errors. See [04-infrastructure-deployment.md](04-infrastructure-deployment.md). |
| Configuration | 12-factor environment variables parsed by `pydantic-settings`. |

## 6. Scaling path

The design is expected to comfortably serve thousands of active users on a single small instance. If it needs to grow:

1. Run multiple identical app containers behind a load balancer (the app is stateless; sessions live in Postgres).
2. Move the render worker pool to processes and size it to CPU count.
3. Split rendering into its own service consuming the same render-model JSON (the contract in [09-pdf-rendering.md](09-pdf-rendering.md) is already a clean boundary).
4. Optionally move live preview to the browser by compiling Typst to WebAssembly (`typst.ts`), sending the same render model to an in-browser compiler. This removes preview load from the server entirely. Deferred because it adds a large WASM download and a second rendering environment to keep in sync.
