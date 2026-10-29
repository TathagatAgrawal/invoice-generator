# 01 — Product Requirements

## 1. Problem

Freelancers, consultants and small businesses need to send invoices that look professional, are arithmetically correct, and carry all the legal details their jurisdiction expects (tax IDs, tax breakdowns, sequential numbering). Spreadsheet and word-processor templates are error-prone and look amateur; full accounting suites are heavy and expensive. We want a focused tool that does one thing very well: produce beautiful, correct invoices quickly.

## 2. Personas

| Persona | Description | What they care about |
| --- | --- | --- |
| **Freelancer** (primary) | Designer, developer, writer, consultant. Bills hours, days or fixed-fee deliverables. A few to a few dozen invoices a month. | Speed, looking premium in front of clients, reusing previous invoices, multiple currencies. |
| **Small shop / trader** | Sells physical goods, sometimes with services (installation, delivery). | Item catalog with SKUs and units, product codes (e.g. HSN), per-item tax rates, shipping charges, amount in words. |
| **Agency / small firm** | Bills a mix of retainers, services and pass-through expenses. Possibly runs more than one trading entity. | Multiple business profiles, grouped line items (sections), consistent branding, discounts. |

## 3. Core use cases

1. **Set up my business** — enter company legal name, trading name, logo, address, email, phone, website, tax registration numbers, bank/payment details, default payment terms, default notes and footer text.
2. **Manage clients** — create, edit, search and archive clients with billing address, shipping address, contact person, email and tax ID.
3. **Manage a catalog** — save products and services with name, description, unit, default price, default tax rates and an optional code (SKU/HSN/SAC).
4. **Create an invoice** — pick a business profile and client, add any mix of line items (from the catalog or ad hoc), optionally group them into sections, apply discounts and taxes, add notes and terms, and see a live preview of the final PDF while editing.
5. **Style the invoice** — choose one of the curated templates and customise accent colour, font pairing, logo size, density, paper size and which optional elements appear.
6. **Issue and export** — finalise the invoice (which assigns its number and locks it), download the PDF, and later mark it as paid.
7. **Reuse** — duplicate any previous invoice into a new draft.
8. **Track** — see a list of all invoices with status (draft, issued, paid, overdue, void) and totals outstanding.

## 4. Functional requirements

### 4.1 Business profiles (sender / "header and footer" data)

- FR-BP-1: A user MAY have multiple business profiles; exactly one is the default.
- FR-BP-2: Fields: legal name (required), trading name, logo (PNG/JPEG/SVG, max 2 MB), address (structured: line 1, line 2, city, state/region, postal code, country), email, phone, website, up to 3 tax identifiers (label + value, e.g. "GSTIN", "VAT", "EIN"), registration number (e.g. company number), bank/payment details (free-form structured list of label/value pairs, e.g. "Account name", "IBAN", "IFSC", "UPI ID"), optional signature image and signatory name/title.
- FR-BP-3: Defaults stored on the profile: currency, locale, payment terms (days), notes, terms & conditions, footer text, numbering pattern, default style (template + customisations).
- FR-BP-4: Every field that appears on an invoice is copied (snapshotted) onto the invoice when the invoice is created, and can be edited per invoice. Editing the profile later never changes issued invoices.

### 4.2 Clients

- FR-CL-1: Fields: display name, legal/company name, contact person, email(s), phone, billing address, optional shipping address, tax identifiers, default currency, notes (internal).
- FR-CL-2: Clients can be archived (hidden from pickers) but never hard-deleted while invoices reference them.
- FR-CL-3: Search by name/email; quick-create from inside the invoice editor.

### 4.3 Catalog items

- FR-CI-1: Fields: kind (product, service, expense, fee), name, description, code (SKU/HSN/SAC), unit (pcs, hr, day, month, kg, km, custom), default unit price, default tax rates, archived flag.
- FR-CI-2: Inserting a catalog item into an invoice copies its values; later catalog edits do not change existing invoices.

### 4.4 Documents (invoices and relatives)

- FR-DOC-1: Document types: **Invoice** (MVP), **Quote/Estimate**, **Proforma invoice**, **Credit note** (post-MVP, same engine). The type drives the title shown on the PDF and the numbering sequence. A configurable title override allows "Tax Invoice", "Bill of Supply", etc.
- FR-DOC-2: Header fields: document number (assigned on issue), issue date, due date (or "Due on receipt"), supply/service date or period (optional), purchase order / reference (optional), currency, locale (number/date formatting), place of supply (optional free text).
- FR-DOC-3: Parties: seller (from business profile), buyer (bill-to from client), optional ship-to.
- FR-DOC-4: Line items: kind, name (required), description (multi-line), code, quantity (up to 4 decimals), unit, unit price (up to 4 decimals), line discount (percent or fixed amount), tax rates (0..n), computed line amount. Items can be reordered by drag and drop.
- FR-DOC-5: Optional sections: line items can be grouped under named sections ("Design work", "Hardware", "Expenses") with optional per-section subtotal.
- FR-DOC-6: Document-level adjustments: one document-level discount (percent or amount), prices-include-tax toggle, cash rounding (none, 0.05, 0.10, 0.50, 1.00).
- FR-DOC-7: Totals: subtotal, discount, taxable amount, tax breakdown per rate, rounding adjustment, total, amount paid, balance due; optional amount in words.
- FR-DOC-8: Free-text blocks: notes (shown below items), terms & conditions, payment instructions (prefilled from bank details), footer text.
- FR-DOC-9: Optional payment QR code (UPI deep link or EPC/SEPA QR) generated from bank details and balance due.
- FR-DOC-10: Optional signature block (image + name + title).

### 4.5 Lifecycle and numbering

- FR-LC-1: States: `draft` → `issued` → (`paid` | `void`). `overdue` is derived (issued and due date passed and balance > 0), not stored. `partially_paid` is derived from payments.
- FR-LC-2: Drafts are fully editable, autosaved and have no number.
- FR-LC-3: Issuing assigns the next number from the profile's sequence for that document type, freezes all content, renders the final PDF and stores it. Numbers are gap-free per sequence and never reused.
- FR-LC-4: Issued documents cannot be edited. Corrections are made by voiding (keeps the number, marks VOID on the PDF) or, post-MVP, by issuing a credit note.
- FR-LC-5: Numbering pattern per sequence, using tokens: `{SEQ}`, `{SEQ:n}` (zero-padded), `{YYYY}`, `{YY}`, `{MM}`, `{FY}` (financial year, e.g. `2026-27`, configurable start month). Example: `INV-{YYYY}-{SEQ:4}` → `INV-2026-0042`. Optional yearly reset.
- FR-LC-6: Payments: record date, amount, method and note against an issued invoice. When balance reaches zero the invoice becomes `paid`. (MVP may ship "mark as paid" only; the payments table is designed in from the start.)

### 4.6 Styling

- FR-ST-1: A fixed catalog of templates (eight at launch, see [10-invoice-templates.md](10-invoice-templates.md)). Users cannot upload their own templates.
- FR-ST-2: Per template, users can change: accent colour (curated swatches per template plus a custom colour that passes contrast checks), font pairing (2–3 curated options per template), logo size (S/M/L), density (comfortable/compact), paper size (A4/US Letter), and toggles for optional elements (item numbers, item codes column, tax column, quantity/unit columns for service-only invoices, amount in words, QR code, signature, page numbers).
- FR-ST-3: The style is stored per document; a profile stores a default style; users can save named style presets.
- FR-ST-4: The live preview MUST be produced by the same renderer as the final PDF.

### 4.7 Export and output

- FR-EX-1: Download PDF. File name pattern: `{number}_{client}.pdf`, sanitised; drafts get `DRAFT_{date}_{client}.pdf` and a subtle "DRAFT" watermark.
- FR-EX-2: Issued PDFs are stored and always re-served byte-identically.
- FR-EX-3: Output conforms to PDF/A-2b (archival) for issued invoices.
- FR-EX-4 (post-MVP): Email the invoice to the client from the app; shareable read-only link; CSV export of invoice register.

### 4.8 Accounts

- FR-AC-1: Sign up / log in with email and password; password reset by email; optional "Sign in with Google" post-MVP.
- FR-AC-2: All data is private to the account. Teams/multi-user accounts are post-MVP but the schema uses an `account_id` owner key so it can be added without migration pain.

## 5. Non-functional requirements

| ID | Requirement |
| --- | --- |
| NFR-1 | Preview latency: p95 under 400 ms from last keystroke (after 250 ms debounce) to updated preview for a 1–2 page invoice. |
| NFR-2 | Final PDF render: p95 under 1 s for documents up to 10 pages. |
| NFR-3 | Arithmetic correctness: all money values computed with decimal arithmetic; zero tolerance for float errors; covered by property-based tests. |
| NFR-4 | Determinism: the same input and template version always produce the same PDF bytes (excluding metadata we deliberately fix). |
| NFR-5 | Availability target 99.5% for a single-region deployment; no data loss beyond 24 h RPO (Postgres PITR makes it far lower in practice). |
| NFR-6 | Accessibility: the web app meets WCAG 2.2 AA; templates have sufficient contrast and produce tagged PDFs where the engine supports it. |
| NFR-7 | Internationalisation-ready: all number, currency and date formatting is locale-driven; UI strings externalised; the PDF supports any Unicode script for which a bundled font exists (Latin, Greek, Cyrillic at launch; Devanagari and others post-MVP via font fallback). |
| NFR-8 | Security: OWASP ASVS level 1 baseline (see [12-security-privacy.md](12-security-privacy.md)). |
| NFR-9 | Browser support: last 2 versions of Chrome, Edge, Firefox, Safari; usable on tablet; the editor is desktop-first, the list views are responsive to mobile. |

## 6. Scope

### MVP (milestones M0–M5 in [14-roadmap.md](14-roadmap.md))

Accounts; one or more business profiles; clients; catalog; invoices with items, sections, discounts, multi-rate taxes, tax-inclusive pricing, cash rounding; six templates with customisation; live preview; issue with numbering; PDF download; mark as paid; duplicate; void; dashboard list with filters.

### Post-MVP (ordered by expected value)

1. Quotes/estimates with "convert to invoice"; credit notes; proforma.
2. Payments ledger with partial payments.
3. Email sending with tracking; public share link.
4. Recurring invoices.
5. Saved style presets shared across profiles; more templates.
6. Rich-text notes (bold, italic, links, bullet lists).
7. E-invoicing: Factur-X/ZUGFeRD (PDF/A-3 with embedded XML), UBL/Peppol export; regional formats on demand.
8. Team members and roles.
9. Reports: revenue by month/client, tax summaries, CSV/Excel export.
10. Additional scripts via font fallback (Devanagari, Arabic RTL, CJK).

### Explicit non-goals

- Not an accounting system: no ledgers, double-entry, bank reconciliation or inventory stock levels.
- No online payment processing in the product (we display payment details and QR codes; links to the user's own payment page are fine).
- No user-uploaded or user-authored templates; no free-form drag-and-drop layout editor. Constraining design is the point.
- No compound taxes (tax on tax) in MVP; withholding taxes (TDS, retention) are post-MVP.
- No guaranteed jurisdiction-specific legal compliance; we provide the fields, users are responsible for content.

## 7. Success metrics

- Time from sign-up to first downloaded PDF under 5 minutes (median).
- Time to create a repeat invoice (duplicate, adjust, issue) under 60 seconds.
- Zero reported arithmetic errors.
- Template satisfaction: majority of issued invoices use non-default customisation (signal that the knobs are meaningful), and no template is unused.
