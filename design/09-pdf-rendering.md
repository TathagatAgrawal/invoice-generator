# 09 — PDF Rendering with Typst

## 1. Why Typst

The requirement is premium-looking, typographically excellent PDFs with a fixed, curated set of designs, plus a fast live preview. The candidates were LaTeX, Typst, HTML-to-PDF (WeasyPrint or headless Chromium) and programmatic drawing (ReportLab). Typst wins on almost every axis that matters here:

| Criterion | Typst | LaTeX (XeLaTeX/LuaLaTeX) | WeasyPrint / Chromium | ReportLab |
| --- | --- | --- | --- | --- |
| Typographic quality | Excellent (kerning, ligatures, OpenType features, tabular figures, microtypography) | Excellent | Good (browser-grade) | Manual |
| Compile speed (1–2 pages) | ~10–50 ms, single pass | 0.5–3 s, often multiple passes | 100–500 ms; Chromium needs a running browser | Fast |
| Deployment footprint | Python wheel, no system deps | TeX Live: hundreds of MB to GBs | WeasyPrint needs Pango/Cairo; Chromium ~300 MB | Small |
| Passing data in | Native: `sys.inputs` + `json()` | Needs escaping of `& % $ # _ { } ~ ^ \` in every user string; injection risk | HTML escaping (well understood) | Python objects |
| Safety with user text | Data is data; user strings are never parsed as markup | `\input`, `\write18` and catcode tricks: must sanitise carefully | Must sanitise HTML/CSS; remote fetches | Safe |
| Pagination control (repeating table headers, keep-together, page X of Y) | Built in and simple | Possible (longtable), complex | CSS paged media, partial support | Manual |
| Preview output | PDF, **SVG**, PNG from the same compile | PDF only (convert separately) | PDF; HTML preview diverges | PDF |
| Error messages | Precise, with spans | Notoriously cryptic | OK | Python exceptions |
| PDF/A | PDF/A-1b…4 supported; tagged PDF | Via pdfx package | WeasyPrint supports PDF/A variants | Limited |
| Authoring templates | Modern scripting language, functions, modules | Macro language | CSS (familiar) | Imperative code |

**Decision: Typst**, called in-process through the `typst` Python package. LaTeX is the strongest runner-up on quality but loses on speed (live preview), deployment size, and injection risk. HTML/CSS would be easiest for web developers but pagination and print typography are weaker and a headless browser is operationally heavy. See ADR-001 in [15-decision-log.md](15-decision-log.md).

## 2. Pipeline

```mermaid
flowchart LR
    doc[Document<br/>DB row or draft payload] --> calc[calc.calculate]
    calc --> builder[RenderModelBuilder<br/>format strings, resolve assets, QR]
    builder --> rm[RenderModel JSON]
    style[StyleSettings] --> reg[TemplateRegistry.normalise]
    rm & reg --> ws[Workspace<br/>job dir with data.json + images]
    ws --> pool[RenderPool<br/>typst compile]
    pool --> out{format}
    out -->|pdf| pdf[PDF bytes]
    out -->|svg/png| pages[Page images]
```

1. **Calculate**: run the calculation engine ([06](06-calculation-engine.md)).
2. **Build render model**: convert the document + results into a flat, presentation-ready JSON object where every amount and date is already a formatted string in the document's locale. Templates never format numbers or do arithmetic.
3. **Normalise style**: validate the user's style against the template manifest and fill defaults.
4. **Prepare workspace**: write `data.json` and copy referenced images (logo, signature, QR SVG) into a job directory inside the render root.
5. **Compile** on the bounded pool with a timeout.
6. **Post-process**: none needed for PDF; for previews, return SVG pages (crisp at any zoom, small for 1–3 pages) or PNG at 144 ppi as a fallback.

## 3. Render root and workspace

Typst only reads files inside its configured `root`. The render root is laid out so that templates, the shared library and the per-job inputs are all inside it:

```
<render_root>/                      # RENDER_ROOT: writable dir, prepared at startup
├── templates/                      # copied from the package (read-only in the image)
│   ├── lib/  meridian/  ledger/  ...
└── jobs/                           # per-render inputs, deleted after each compile
    └── <job_uuid>/
        ├── data.json
        ├── logo.png
        ├── signature.png
        └── qr.svg
```

Each template reads its inputs via a job path passed in `sys.inputs`:

```typst
#let job = sys.inputs.at("job")                  // "/jobs/0192.../"
#let data = json(job + "data.json")
#let logo = if data.seller.logo != none { image(job + data.seller.logo) } else { none }
```

Because the package directory is read-only in production, the render root used at runtime is a writable directory (`RENDER_ROOT`, default under the system temp dir) that is populated at startup by copying (or symlinking) `templates/` into it; job directories are created and deleted per render.

**Spike R1** (first task of M3): confirm with typst-py (a) passing `root`, `font_paths`, `sys_inputs`, `format`, `ppi` and a PDF standard; (b) whether the system-font switch is exposed (`--ignore-system-fonts` exists on the 0.15 CLI); (c) whether a reusable `Compiler` object keeps fonts loaded between compiles (important for latency); (d) whether compile releases the GIL (decides threads vs processes); (e) whether in-memory file injection is available, which would let us skip the job directory entirely. Fallback if the Python binding is missing a capability: shell out to the `typst` CLI binary (bundled in the image), at a cost of roughly 20–50 ms process startup per render.

## 4. The render model (template contract)

The render model is a versioned Pydantic model (`RenderModel`, `schema_version: 1`). Every template MUST render any valid render model; every optional field MUST have a sensible empty behaviour. The fixtures in `templates/fixtures/` exercise the edge cases.

```jsonc
{
  "schema_version": 1,
  "meta": {
    "document_type": "invoice",
    "title": "Tax Invoice",                     // already resolved (override or default per type/locale)
    "number": "INV-2026-0042",                  // or null for drafts
    "status_stamp": null,                       // "DRAFT" | "VOID" | "PAID" | null
    "pdf_date": "2026-10-29T00:00:00Z",         // REQUIRED for PDF/A; fixed for determinism
    "language": "en",
    "labels": {                                 // all static strings, translated per locale
      "bill_to": "Bill to", "ship_to": "Ship to", "issue_date": "Issue date",
      "due_date": "Due date", "item": "Description", "qty": "Qty", "unit_price": "Rate",
      "amount": "Amount", "subtotal": "Subtotal", "discount": "Discount", "total": "Total",
      "balance_due": "Balance due", "page": "Page", "continued": "continued", "notes": "Notes",
      "terms": "Terms & conditions", "payment": "Payment details", "tax": "Tax"
    }
  },
  "fields": [                                    // header key facts, in display order
    {"label": "Invoice no.", "value": "INV-2026-0042"},
    {"label": "Issue date", "value": "29 Oct 2026"},
    {"label": "Due date", "value": "13 Nov 2026"},
    {"label": "PO / Ref.", "value": "PO-7781"},
    {"label": "Place of supply", "value": "Karnataka (29)"}
  ],
  "seller": {
    "name": "Acme Studio LLP", "secondary_name": null,
    "address_lines": ["12, 3rd Cross, Indiranagar", "Bengaluru 560038", "Karnataka, India"],
    "contact_lines": ["hello@acme.studio", "+91 80 1234 5678", "acme.studio"],
    "ids": [{"label": "GSTIN", "value": "29ABCDE1234F1Z5"}],
    "logo": "logo.png", "logo_aspect": 3.2
  },
  "buyer":   { /* same shape, logo null */ },
  "ship_to": null,
  "columns": {                                   // which columns this document needs (computed)
    "number": true, "code": true, "quantity": true, "unit": true,
    "unit_price": true, "discount": false, "tax": true, "amount": true
  },
  "groups": [                                    // sections; an unnamed group for unsectioned items
    {
      "title": "Design",
      "subtotal": "₹1,20,000.00",
      "rows": [
        {"kind": "service", "index": "1", "name": "Brand identity",
         "description": "Logo, palette, type system", "code": "998391",
         "quantity": "1", "unit": "project", "unit_price": "₹1,20,000.00",
         "discount": null, "tax": "18%", "amount": "₹1,20,000.00"}
      ]
    }
  ],
  "totals": [                                    // ordered rows for the totals block
    {"role": "subtotal", "label": "Subtotal", "value": "₹1,26,250.00"},
    {"role": "discount", "label": "Discount (5%)", "value": "−₹6,312.50"},
    {"role": "taxable", "label": "Taxable amount", "value": "₹1,19,937.50"},
    {"role": "tax", "label": "CGST 9% on ₹1,14,000.00", "value": "₹10,260.00"},
    {"role": "tax", "label": "SGST 9% on ₹1,14,000.00", "value": "₹10,260.00"},
    {"role": "tax", "label": "CGST 6% on ₹5,937.50", "value": "₹356.25"},
    {"role": "tax", "label": "SGST 6% on ₹5,937.50", "value": "₹356.25"},
    {"role": "total", "label": "Total", "value": "₹1,41,170.00"},
    {"role": "paid", "label": "Paid", "value": "₹0.00"},
    {"role": "balance", "label": "Balance due", "value": "₹1,41,170.00"}
  ],
  "headline_amount": {"label": "Amount due", "value": "₹1,41,170.00", "due": "Due 13 Nov 2026"},
  "amount_in_words": "Indian Rupees One Lakh Forty-One Thousand One Hundred Seventy Only",
  "tax_note": null,                              // e.g. "Prices include tax" / "Reverse charge applies"
  "notes": "Thank you for your business.",
  "terms": "Payment within 15 days.",
  "payment": {
    "instructions": null,
    "details": [{"label": "UPI", "value": "acme@okbank"}, {"label": "IFSC", "value": "HDFC0001234"}],
    "qr": "qr.svg", "qr_caption": "Scan to pay with UPI"
  },
  "signature": {"image": "signature.png", "name": "R. Sharma", "title": "Partner", "caption": "Authorised signatory"},
  "footer": "Acme Studio LLP · LLPIN AAA-1234",
  "style": {                                     // normalised StyleSettings + derived tokens
    "accent": "#7A4E2D", "accent_ink": "#FFFFFF", "accent_tint": "#F4EEE9",
    "fonts": {"heading": "Fraunces", "body": "Inter", "figures": "Inter"},
    "logo_size": "m", "density": "comfortable", "paper": "a4",
    "options": {"show_item_numbers": true, "show_page_numbers": true, "show_amount_in_words": true}
  }
}
```

Derived colour tokens (`accent_ink`, `accent_tint`, hairline greys) are computed in Python from the accent, so templates stay simple and contrast is guaranteed.

## 5. Typst template structure

Every template is a thin layout over a shared library:

```
templates/lib/
├── tokens.typ        # spacing scale, type scale, density multipliers, colour helpers
├── components.typ    # party-block, fields-grid, items-table, totals-block, payment-block,
│                     # signature-block, notes-block, stamp (DRAFT/VOID/PAID), page-footer
└── page.typ          # page setup: paper, margins, header/footer slots, page numbers
```

```typst
// templates/meridian/template.typ (sketch)
#import "../lib/page.typ": setup-page
#import "../lib/components.typ": *

#let job = sys.inputs.at("job")
#let d = json(job + "data.json")
#let s = d.style

#set document(title: d.meta.title + " " + (d.meta.number or ""), date: datetime(/* from d.meta.pdf_date */))
#set text(font: s.fonts.body, size: 9.5pt, number-width: "tabular", hyphenate: false, lang: d.meta.language)
#show: setup-page.with(d)

#grid(columns: (1fr, auto),
  seller-block(d.seller, job, size: s.logo_size),
  align(right, title-block(d.meta, accent: rgb(s.accent))),
)
#v(space.xl)
#grid(columns: (1fr, 1fr), party-block(d.meta.labels.bill_to, d.buyer), fields-grid(d.fields))
#v(space.lg)
#items-table(d, rule: "hairline", header-fill: none)
#totals-block(d.totals, emphasis: "total-rule")
#notes-and-payment(d, job)
```

Template authoring rules:

- Body text uses tabular lining figures (`number-width: "tabular"`) so amounts align in columns.
- The items table uses `table.header(repeat: true)` so headers repeat on every page; rows use `breakable: false` blocks so a single item never splits across pages; the totals block is kept together with at least the last item row.
- Page numbers ("Page 1 of 2") appear only when the document has more than one page.
- Every font family used MUST exist in the bundled font set; CI compiles with `--ignore-system-fonts` and treats "unknown font family" warnings as errors.
- No Typst Universe packages are imported at runtime (no network access in production); any third-party Typst code needed is vendored into `templates/lib/` with its licence.
- Long unbroken strings (emails, URLs, IBANs) are allowed to break anywhere so they cannot overflow cells.
- The document date MUST be set explicitly from `meta.pdf_date`: PDF/A-2b compilation fails without it, and a fixed date is needed for byte-for-byte determinism.

## 6. Fonts

- Bundled in `rendering/fonts/` (see list in [03-tech-stack.md](03-tech-stack.md)), each family with its `OFL.txt`.
- Passed as `font_paths`; system fonts are ignored for determinism.
- Font fallback list per template: `(primary, "Noto Sans")` so missing glyphs (e.g. a client name in Greek) still render. Adding Devanagari/Arabic/CJK later = adding Noto subsets + fallback entries; RTL layout is a separate post-MVP effort.
- Embedded subsets only: Typst subsets fonts automatically, keeping PDFs small (typically 30–80 KB with a logo).

## 7. Concurrency, timeouts and limits

- `RenderPool` wraps `anyio.to_thread.run_sync` with a `CapacityLimiter(RENDER_WORKERS)`. If Spike R1 shows the binding holds the GIL during compile, switch to a `ProcessPoolExecutor` with fonts preloaded per worker process.
- Each compile has a `RENDER_TIMEOUT_SECONDS` limit. Typst has no internal timeout, so in the process-pool mode the worker is killed and replaced on timeout; in thread mode, input limits (500 lines, field lengths) make runaway compiles practically impossible, and the request returns 503 while the thread finishes.
- When the limiter queue exceeds `2 × RENDER_WORKERS` waiting jobs, preview requests are rejected fast with 503 (the frontend just keeps the previous preview); issue/download requests wait.

## 8. Caching

| What | Key | Store | Lifetime |
| --- | --- | --- | --- |
| Preview pages | `sha256(template_id, template_version, normalised style, render model JSON, asset hashes, format)` | In-process LRU (`PREVIEW_CACHE_MB`) | Until evicted |
| Template gallery samples | `(template_id, version, style)` | In-process LRU + HTTP `Cache-Control: public, max-age=86400` | Long |
| Issued PDFs | Content hash | Object storage | Forever |

Typical cache hits: toggling between templates and back, undo, re-opening a document.

## 9. Template versioning

- Each `manifest.toml` has an integer `version`. Any visual change bumps it.
- Issued documents store `style.template_version` and their PDF; we never re-render issued documents, so old versions need not be kept as code.
- Drafts always use the latest version.
- The `void` operation re-renders with the latest template version plus a VOID stamp; the original issued PDF is retained as well.

## 10. Draft, void and paid stamps

`meta.status_stamp` drives a shared `stamp()` component: a large, rotated, low-opacity word placed behind content (`place(center + horizon, rotate(-30deg, text(...)))`), coloured with a neutral grey for DRAFT, red-ish for VOID and the accent for PAID (paid stamp only on user-downloaded copies, optional).

## 11. PDF metadata and standards

- Title: `"{title} {number}"`; author: seller name; keywords: none; creation date: issue date (deterministic).
- Issued documents: compiled with PDF standard `a-2b` (archival). Drafts and previews: plain PDF.
- Tagged PDF for accessibility (Typst emits tags by default since 0.14); headings and tables in templates use semantic elements (`heading`, `table`) rather than drawn shapes wherever possible.
- Post-MVP e-invoicing: PDF/A-3 with an embedded Factur-X/ZUGFeRD XML attachment, generated in Python from the same document model.

## 12. Payment QR codes

Generated in Python with `segno` as an SVG file in the job directory:

- UPI: `upi://pay?pa={vpa}&pn={name}&am={balance}&cu=INR&tn={number}`.
- EPC069-12 (SEPA credit transfer "GiroCode") when IBAN/BIC are present and currency is EUR.
- Otherwise a URL QR if the user supplies a payment link.
