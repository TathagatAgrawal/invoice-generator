# 07 — API Specification

REST + JSON under `/api/v1`. FastAPI generates the authoritative OpenAPI 3.1 document at `/api/v1/openapi.json`; this file defines the intended surface and conventions. The frontend's TypeScript types are generated from that OpenAPI document.

## 1. Conventions

| Topic | Convention |
| --- | --- |
| Auth | Session cookie `ig_session` (HttpOnly, Secure, SameSite=Lax). Mutating requests require header `X-CSRF-Token` matching cookie `ig_csrf`. |
| Content type | `application/json; charset=utf-8`; uploads `multipart/form-data`. |
| Field naming | `snake_case` in JSON. |
| IDs | UUIDv7 strings. |
| Money / quantities / rates | **Decimal strings** (`"1234.50"`), never JSON numbers. |
| Dates | `YYYY-MM-DD`; timestamps RFC 3339 UTC. |
| Concurrency | Aggregates carry `version`; `PUT`/`PATCH`/actions require `expected_version` in body (or `If-Match: "<version>"`). Mismatch → `409 version_conflict` with the current resource. |
| Idempotency | `Idempotency-Key` header on `POST .../issue`, `.../void`, `.../payments`; replays within 24 h return the first response. |
| Pagination | Cursor-based: `?limit=50&cursor=<opaque>`; response `{items, next_cursor}`. |
| Filtering/sorting | Query params, e.g. `?status=issued&client_id=…&from=2026-01-01&to=2026-12-31&q=acme&sort=-issue_date`. |
| Errors | RFC 9457 Problem Details (see section 4). |
| Rate limits | `429` with `Retry-After`; tighter limits on auth and render endpoints. |

## 2. Endpoints

### 2.1 Auth and account

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/auth/signup` | `{email, password, display_name}` → creates account + user, starts session |
| POST | `/auth/login` | `{email, password}` → session |
| POST | `/auth/logout` | End session |
| POST | `/auth/password/forgot` | `{email}` → always 202 |
| POST | `/auth/password/reset` | `{token, new_password}` |
| GET | `/me` | Current user, account, CSRF token, onboarding state |
| PATCH | `/me` | Display name, UI locale |
| DELETE | `/account` | Schedule account deletion (requires password) |

### 2.2 Business profiles and numbering

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/business-profiles` | List (with `include_archived`) |
| POST | `/business-profiles` | Create (creates default number sequences) |
| GET | `/business-profiles/{id}` | Read |
| PUT | `/business-profiles/{id}` | Replace editable fields |
| POST | `/business-profiles/{id}/archive` / `/unarchive` | |
| POST | `/business-profiles/{id}/make-default` | |
| GET | `/business-profiles/{id}/sequences` | List number sequences |
| PATCH | `/business-profiles/{id}/sequences/{document_type}` | Change pattern, reset policy, next value (validated) |
| POST | `/business-profiles/{id}/sequences/{document_type}/preview` | `{pattern, issue_date}` → example number |

### 2.3 Clients, catalog, tax rates, presets

Standard CRUD with archive instead of delete (delete allowed only if unreferenced):

- `/clients` — `GET` supports `q` (trigram search), `include_archived`.
- `/catalog-items` — `GET` supports `q`, `kind`.
- `/tax-rates`, `/tax-groups`.
- `/style-presets`.

### 2.4 Assets

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/assets` | Multipart `file`, `kind` (`logo`/`signature`) → `{id, width, height, content_type, url}` |
| GET | `/assets/{id}` | Returns a short-lived signed URL redirect (or streams in `local` mode) |
| DELETE | `/assets/{id}` | Only if unreferenced |

### 2.5 Templates

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/templates` | List manifests: id, name, description, version, thumbnail URL, customisation schema (accent swatches, font pairings, supported options and defaults) |
| GET | `/templates/{id}` | Single manifest |
| GET | `/templates/{id}/thumbnail.png` | Pre-rendered sample (static, long cache) |

### 2.6 Documents

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/documents` | List summaries: `id, document_type, number, status, derived_status, client name, issue_date, due_date, currency, total, balance_due` |
| GET | `/documents/summary` | Dashboard aggregates: outstanding, overdue, paid this month, per currency |
| POST | `/documents` | Create draft. Body: `{document_type, business_profile_id, client_id?}`; server fills defaults from profile/client (dates, currency, style, notes, payment details) |
| GET | `/documents/{id}` | Full document with sections, items, computed totals |
| PUT | `/documents/{id}` | Replace draft content (autosave). Lenient validation; returns recomputed totals and `warnings[]` |
| DELETE | `/documents/{id}` | Drafts only |
| POST | `/documents/{id}/duplicate` | New draft copy (dates reset to today, number cleared) |
| POST | `/documents/{id}/refresh-party` | `{party: "seller"|"buyer"}` re-copy from current profile/client (drafts only) |
| POST | `/documents/{id}/validate` | Strict validation → `{ok, errors[]}` without issuing (drives the "Ready to issue" checklist) |
| POST | `/documents/{id}/issue` | Strict validate, number, freeze, render, store |
| POST | `/documents/{id}/void` | `{reason}` |
| POST | `/documents/{id}/payments` | `{paid_on, amount, method, reference?, note?}` |
| DELETE | `/documents/{id}/payments/{payment_id}` | |
| POST | `/documents/{id}/mark-paid` | Shortcut: records a payment for the full balance |
| GET | `/documents/{id}/pdf` | Issued: stored file. Draft: on-the-fly render with watermark. `?disposition=inline|attachment` |
| POST | `/documents/{id}/convert` | Post-MVP: quote → invoice, invoice → credit note |

### 2.7 Rendering

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/render/preview` | Stateless preview. Body: `{document: DocumentDraftIn, format: "svg"|"png", pages?: [1,2]}` → `{page_count, pages: [{index, content_type, data}], warnings[], totals}` where `data` is SVG text or base64 PNG. Does not touch the database except to resolve asset IDs owned by the account. |
| POST | `/render/style-preview` | Renders a fixed sample document with a given style for the template gallery (cached aggressively) |

## 3. Key schemas (abbreviated)

```jsonc
// DocumentDraftIn — used by PUT /documents/{id} and POST /render/preview
{
  "expected_version": 7,                // omitted for preview
  "document_type": "invoice",
  "title": null,
  "business_profile_id": "0192…",
  "client_id": "0192…",
  "issue_date": "2026-10-29",
  "due_date": "2026-11-13",
  "service_period": {"start": null, "end": null},
  "reference": "PO-7781",
  "place_of_supply": "Karnataka (29)",
  "currency": "INR",
  "locale": "en_IN",
  "seller": { /* Party */ },
  "buyer": { /* Party */ },
  "ship_to": null,
  "prices_include_tax": false,
  "rounding_mode": "half_up",
  "tax_rounding": "per_rate_total",
  "document_discount": {"type": "percent", "value": "5"},
  "cash_rounding": "1.00",
  "sections": [
    {"key": "s1", "title": "Design", "show_subtotal": true}
  ],
  "items": [
    {
      "key": "i1", "section_key": "s1", "kind": "service",
      "name": "Brand identity", "description": "Logo, palette, type system",
      "code": "998391", "quantity": "1", "unit": "project", "unit_price": "120000",
      "discount": null,
      "taxes": [{"label": "CGST", "rate": "9"}, {"label": "SGST", "rate": "9"}],
      "catalog_item_id": null
    }
  ],
  "notes": "Thank you for your business.",
  "terms": "Payment within 15 days.",
  "payment_instructions": null,
  "payment_details": [{"label": "UPI", "value": "acme@okbank"}],
  "show_payment_qr": true,
  "signature": {"asset_id": "0192…", "name": "R. Sharma", "title": "Partner"},
  "footer": "Acme Studio LLP · LLPIN AAA-1234",
  "style": { /* StyleSettings */ }
}
```

`DocumentOut` = `DocumentDraftIn` fields + `id`, `status`, `derived_status`, `number`, `version`, `computed` (`CalcResult` serialised with decimal strings, per-line results keyed by `key`), `payments[]`, `pdf_url` (issued), `issued_at`, timestamps.

## 4. Errors

```json
{
  "type": "https://invoice-generator.example/problems/validation",
  "title": "Validation failed",
  "status": 422,
  "code": "validation_failed",
  "errors": [
    {"path": "items[2].unit_price", "code": "required", "message": "Unit price is required"},
    {"path": "buyer.name", "code": "required", "message": "Client name is required"}
  ]
}
```

| HTTP | `code` | When |
| --- | --- | --- |
| 400 | `bad_request` | Malformed JSON, wrong types |
| 401 | `unauthenticated` | No/expired session |
| 403 | `csrf_failed`, `forbidden` | CSRF mismatch |
| 404 | `not_found` | Missing or belongs to another account (never leak existence) |
| 409 | `version_conflict`, `invalid_state` | Stale version; e.g. editing an issued document |
| 413 | `payload_too_large` | Upload > 2 MB, document > 500 lines |
| 422 | `validation_failed` | Field errors with JSON paths matching form fields |
| 429 | `rate_limited` | |
| 500 | `internal_error` | With `request_id` |
| 503 | `render_unavailable` | Render pool saturated or timed out (`Retry-After`) |

Error `path` values use the same structure as the request body so the frontend can attach errors directly to form fields.

## 5. Limits

| Limit | Value |
| --- | --- |
| Line items per document | 500 |
| Sections per document | 50 |
| Text field length | name 200, description 2,000, notes/terms 5,000 |
| Preview requests | 10/s burst, 120/min per user |
| Upload size | 2 MB; max 2000 × 2000 px after normalisation |
