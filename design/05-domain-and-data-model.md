# 05 — Domain & Data Model

## 1. Domain overview

```mermaid
erDiagram
    ACCOUNT ||--o{ USER : has
    ACCOUNT ||--o{ BUSINESS_PROFILE : owns
    ACCOUNT ||--o{ CLIENT : owns
    ACCOUNT ||--o{ CATALOG_ITEM : owns
    ACCOUNT ||--o{ TAX_RATE : owns
    ACCOUNT ||--o{ ASSET : owns
    ACCOUNT ||--o{ STYLE_PRESET : owns
    BUSINESS_PROFILE ||--o{ NUMBER_SEQUENCE : has
    BUSINESS_PROFILE ||--o{ DOCUMENT : issues
    CLIENT ||--o{ DOCUMENT : "billed on"
    DOCUMENT ||--o{ DOCUMENT_SECTION : contains
    DOCUMENT ||--o{ LINE_ITEM : contains
    DOCUMENT_SECTION ||--o{ LINE_ITEM : groups
    LINE_ITEM ||--o{ LINE_ITEM_TAX : "taxed by"
    TAX_RATE ||--o{ LINE_ITEM_TAX : "referenced by (snapshot)"
    DOCUMENT ||--o{ PAYMENT : receives
    DOCUMENT }o--o| DOCUMENT : "credit note for / converted from"
    USER ||--o{ SESSION : has
```

Aggregate roots: **Account**, **BusinessProfile**, **Client**, **CatalogItem**, **TaxRate**, **Document** (with its sections, line items, line taxes and payments). Code outside an aggregate never mutates its children directly.

## 2. Design principles

1. **Snapshot, don't reference, for anything printed.** A document stores its own copies of seller details, buyer details, line item values, tax names and rates, and style. Foreign keys to profile/client/catalog/tax rate are kept only for convenience (filtering, "update from client" button) and are nullable.
2. **Money is `NUMERIC`, never float.** Amounts `NUMERIC(19,4)`, quantities `NUMERIC(19,4)`, rates `NUMERIC(9,6)` (e.g. 18.000000 percent). Rounded results stored with the currency's minor units (still in `NUMERIC(19,4)` columns).
3. **Computed totals are stored** on the document (and per line) when saved, so lists and reports never recompute; they are always recomputed by the calculation engine before storage, never accepted from the client.
4. **Multi-tenancy by `account_id`** on every owned table, included in every index that serves user queries.
5. **UUIDv7 primary keys** (time-ordered, index-friendly, non-guessable). Generated in Python (`uuid6`/`uuid_utils` package or Python 3.14's `uuid.uuid7` later).
6. **Soft archive** for profiles, clients, catalog items and tax rates (`archived_at`); hard delete only for drafts and user-initiated account deletion.
7. **Optimistic locking**: `version INTEGER NOT NULL DEFAULT 1` on aggregates; incremented on every update.

## 3. Value objects (shared JSON shapes)

These are Pydantic models stored as JSONB where they are snapshots.

```python
class Address(BaseModel):
    """Postal address; all fields optional except country for structured formatting."""
    line1: str | None = None
    line2: str | None = None
    city: str | None = None
    region: str | None = None        # state / province / county
    postal_code: str | None = None
    country: str | None = None       # ISO 3166-1 alpha-2

class LabeledValue(BaseModel):
    """A label/value pair such as ('GSTIN', '29ABCDE1234F1Z5') or ('IBAN', 'DE89...')."""
    label: str
    value: str

class Party(BaseModel):
    """Snapshot of a seller or buyer exactly as it should be printed."""
    name: str                        # legal / display name printed prominently
    secondary_name: str | None       # trading name or contact person ("Attn: ...")
    address: Address | None
    email: str | None
    phone: str | None
    website: str | None
    tax_ids: list[LabeledValue] = []
    extra: list[LabeledValue] = []   # registration no., etc.
    logo_asset_id: UUID | None = None   # seller only

class StyleSettings(BaseModel):
    """Template choice and the user's customisations; validated against the template manifest."""
    template_id: str                 # "meridian"
    template_version: int | None     # pinned on issue
    accent_color: str                # "#1F4FD8"
    font_pairing: str                # id from manifest, e.g. "inter"
    logo_size: Literal["s", "m", "l"] = "m"
    density: Literal["comfortable", "compact"] = "comfortable"
    paper: Literal["a4", "us-letter"] = "a4"
    options: dict[str, bool] = {}    # show_item_numbers, show_codes, show_tax_column, ...
```

## 4. Tables

Common columns on owned tables (omitted below for brevity): `id UUID PK`, `account_id UUID NOT NULL FK`, `created_at timestamptz`, `updated_at timestamptz`, `version int`.

### 4.1 Identity

**accounts**: `id`, `name`, `created_at`, `deleted_at`.

**users**: `id`, `account_id`, `email citext UNIQUE`, `password_hash`, `display_name`, `email_verified_at`, `last_login_at`, `locale` (UI language).

**sessions**: `id` (random 256-bit token hash stored, not the token), `user_id`, `created_at`, `last_seen_at`, `expires_at`, `user_agent`, `ip_hash`.

**password_reset_tokens**: `token_hash`, `user_id`, `expires_at`, `used_at`.

### 4.2 Business profiles

**business_profiles**

| Column | Type | Notes |
| --- | --- | --- |
| `legal_name` | text not null | |
| `trading_name` | text | |
| `address` | jsonb (`Address`) | |
| `email`, `phone`, `website` | text | |
| `tax_ids` | jsonb (`list[LabeledValue]`) | max 3 |
| `registration` | jsonb (`list[LabeledValue]`) | |
| `payment_details` | jsonb (`list[LabeledValue]`) | bank/UPI/IBAN etc. |
| `upi_vpa`, `iban`, `bic` | text | structured copies for QR generation (optional) |
| `logo_asset_id` | uuid FK assets | |
| `signature_asset_id` | uuid FK assets | |
| `signatory_name`, `signatory_title` | text | |
| `default_currency` | char(3) | ISO 4217 |
| `default_locale` | text | BCP-47 / CLDR, e.g. `en_IN` |
| `default_payment_terms_days` | int | null = due on receipt |
| `default_notes`, `default_terms`, `default_footer` | text | |
| `default_style` | jsonb (`StyleSettings`) | |
| `fiscal_year_start_month` | smallint | 1–12, default 4 for `en_IN`, else 1 |
| `is_default` | bool | partial unique index per account where true |
| `archived_at` | timestamptz | |

**number_sequences**

| Column | Type | Notes |
| --- | --- | --- |
| `business_profile_id` | uuid FK | |
| `document_type` | enum | `invoice`, `quote`, `proforma`, `credit_note` |
| `pattern` | text | e.g. `INV-{YYYY}-{SEQ:4}` |
| `next_value` | bigint | starts at 1 |
| `reset_policy` | enum | `never`, `yearly`, `fiscal_yearly` |
| `current_period` | text | e.g. `2026` or `2026-27`; when the period of the issue date differs, `next_value` resets to 1 |
| unique | | `(business_profile_id, document_type)` |

### 4.3 Clients, catalog, taxes, assets

**clients**: `display_name` (not null), `legal_name`, `contact_name`, `emails text[]`, `phone`, `billing_address jsonb`, `shipping_address jsonb`, `tax_ids jsonb`, `default_currency`, `default_locale`, `internal_notes`, `archived_at`. Trigram index on `display_name` and `legal_name` for search (`pg_trgm`).

**catalog_items**: `kind` enum (`product`, `service`, `expense`, `fee`), `name`, `description`, `code`, `unit`, `unit_price numeric(19,4)`, `currency char(3)`, `default_tax_rate_ids uuid[]`, `archived_at`.

**tax_rates**: `name` (e.g. "CGST"), `label` (printed, e.g. "CGST 9%"), `rate numeric(9,6)`, `description`, `is_default bool`, `archived_at`. Tax groups (e.g. "GST 18% intra-state" = CGST 9% + SGST 9%) are stored as **tax_groups** (`name`, `tax_rate_ids uuid[]`) purely as a UI convenience to apply several rates at once.

**assets**: `kind` (`logo`, `signature`), `content_type`, `storage_key`, `sha256`, `width`, `height`, `bytes`. Deduplicated per account by `sha256`.

**style_presets** (post-MVP UI, table from day one): `name`, `style jsonb (StyleSettings)`.

### 4.4 Documents

**documents**

| Column | Type | Notes |
| --- | --- | --- |
| `business_profile_id` | uuid FK | not null |
| `client_id` | uuid FK | nullable (one-off buyer) |
| `document_type` | enum | `invoice`, `quote`, `proforma`, `credit_note` |
| `title` | text | override for the printed title ("Tax Invoice") |
| `status` | enum | `draft`, `issued`, `paid`, `void` (+ `accepted`/`declined` for quotes later) |
| `number` | text | null while draft; unique per `(business_profile_id, document_type)` where not null |
| `sequence_value` | bigint | numeric part, for sorting |
| `issue_date` | date | |
| `due_date` | date | null = due on receipt |
| `service_period_start`, `service_period_end` | date | optional |
| `reference` | text | PO number / client ref |
| `place_of_supply` | text | optional |
| `currency` | char(3) | |
| `locale` | text | |
| `seller` | jsonb (`Party`) | snapshot |
| `buyer` | jsonb (`Party`) | snapshot |
| `ship_to` | jsonb (`Party`) | optional |
| `prices_include_tax` | bool | default false |
| `doc_discount_type` | enum | `none`, `percent`, `amount` |
| `doc_discount_value` | numeric(19,4) | |
| `cash_rounding` | numeric(19,4) | null = none; e.g. 0.05 |
| `rounding_mode` | enum | `half_up` (default), `half_even` |
| `tax_rounding` | enum | `per_rate_total` (default), `per_line`; see [06-calculation-engine.md](06-calculation-engine.md) |
| `notes`, `terms`, `payment_instructions`, `footer` | text | |
| `payment_details` | jsonb (`list[LabeledValue]`) | snapshot |
| `show_payment_qr` | bool | |
| `signature` | jsonb | `{asset_id, name, title}` snapshot |
| `style` | jsonb (`StyleSettings`) | |
| `subtotal`, `discount_total`, `taxable_total`, `tax_total`, `rounding_adjustment`, `total`, `amount_paid`, `balance_due` | numeric(19,4) | computed, stored |
| `tax_breakdown` | jsonb | `[{label, rate, base, amount}]` computed |
| `pdf_storage_key`, `pdf_sha256` | text | set on issue |
| `issued_at`, `voided_at`, `void_reason`, `paid_at` | | |
| `source_document_id` | uuid FK documents | duplicated/converted from; credit note target |

Indexes: `(account_id, status, issue_date desc)`, `(account_id, client_id, issue_date desc)`, `(account_id, business_profile_id, document_type, sequence_value desc)`, unique partial on number.

A database `CHECK` and a trigger enforce immutability: if `OLD.status <> 'draft'`, only `status`, `amount_paid`, `balance_due`, `paid_at`, `voided_at`, `void_reason`, `updated_at` and `version` may change. Belt and braces on top of the service-layer rule.

**document_sections**: `document_id`, `position int`, `title`, `show_subtotal bool`.

**line_items**

| Column | Type | Notes |
| --- | --- | --- |
| `document_id` | uuid FK | |
| `section_id` | uuid FK | nullable (unsectioned items render before the first section) |
| `position` | int | order within section |
| `kind` | enum | `product`, `service`, `expense`, `fee`, `text` (a heading/comment row with no amounts) |
| `catalog_item_id` | uuid | nullable, provenance only |
| `name` | text not null | |
| `description` | text | |
| `code` | text | SKU / HSN / SAC |
| `quantity` | numeric(19,4) | default 1 |
| `unit` | text | |
| `unit_price` | numeric(19,4) | |
| `discount_type` | enum | `none`, `percent`, `amount` |
| `discount_value` | numeric(19,4) | |
| `net_amount` | numeric(19,4) | computed |
| `tax_amount` | numeric(19,4) | computed (allocated share, informational) |
| `gross_amount` | numeric(19,4) | computed |

**line_item_taxes**: `line_item_id`, `tax_rate_id` (nullable provenance), `label`, `rate numeric(9,6)`, `position`.

**payments**: `document_id`, `paid_on date`, `amount`, `method` (`bank_transfer`, `card`, `cash`, `upi`, `cheque`, `other`), `reference`, `note`.

**audit_events**: `account_id`, `user_id`, `entity_type`, `entity_id`, `action` (`created`, `updated`, `issued`, `voided`, `payment_recorded`, `downloaded`), `at`, `data jsonb` (small diff summary). Append-only.

## 5. Document lifecycle

```mermaid
stateDiagram-v2
    [*] --> draft: create / duplicate
    draft --> draft: edit (autosave)
    draft --> [*]: delete
    draft --> issued: issue (assign number, freeze, render PDF)
    issued --> paid: payments cover total / mark as paid
    paid --> issued: payment removed
    issued --> void: void (reason required)
    paid --> void: void (reason required)
    void --> [*]
```

Derived states (computed in queries and the API, not stored): `overdue` = `issued` and `due_date < today` and `balance_due > 0`; `partially_paid` = `issued` and `0 < amount_paid < total`.

## 6. Numbering algorithm

```
issue(document):
    seq = SELECT * FROM number_sequences
          WHERE business_profile_id = :p AND document_type = :t FOR UPDATE
    period = period_for(document.issue_date, seq.reset_policy, profile.fiscal_year_start_month)
    if seq.reset_policy != never and seq.current_period != period:
        seq.next_value = 1; seq.current_period = period
    value = seq.next_value
    number = format_pattern(seq.pattern, value, document.issue_date, fiscal_year=period)
    seq.next_value = value + 1
    # same transaction: write document.number, sequence_value; render; commit
```

The row lock serialises concurrent issues for the same sequence; because the render and upload happen inside the same transaction, a failure rolls back the increment. The lock is held for at most the render time (well under a second). Users MAY edit `next_value` (e.g. to continue from a previous system) but never below the highest issued value for the current period.

## 7. Example: a draft document as stored

```json
{
  "document_type": "invoice",
  "status": "draft",
  "issue_date": "2026-10-29",
  "due_date": "2026-11-13",
  "currency": "INR",
  "locale": "en_IN",
  "seller": {"name": "Acme Studio LLP", "address": {"city": "Bengaluru", "country": "IN"}, "tax_ids": [{"label": "GSTIN", "value": "29ABCDE1234F1Z5"}]},
  "buyer": {"name": "Globex Pvt Ltd", "secondary_name": "Attn: Priya Rao"},
  "prices_include_tax": false,
  "doc_discount_type": "percent",
  "doc_discount_value": "5",
  "sections": [
    {"title": "Design", "show_subtotal": true, "items": [
      {"kind": "service", "name": "Brand identity", "quantity": "1", "unit": "project", "unit_price": "120000", "taxes": [{"label": "CGST", "rate": "9"}, {"label": "SGST", "rate": "9"}], "code": "998391"}
    ]},
    {"title": "Production", "show_subtotal": true, "items": [
      {"kind": "product", "name": "Business cards (premium)", "quantity": "500", "unit": "pcs", "unit_price": "12.50", "taxes": [{"label": "CGST", "rate": "6"}, {"label": "SGST", "rate": "6"}], "code": "4911"}
    ]}
  ],
  "style": {"template_id": "atelier", "accent_color": "#7A4E2D", "font_pairing": "fraunces-inter", "logo_size": "m", "density": "comfortable", "paper": "a4", "options": {"show_codes": true, "show_amount_in_words": true}}
}
```
