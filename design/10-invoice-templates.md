# 10 — Invoice Templates

Nine launch templates, each with a distinct personality but all built on one shared design system so that quality is consistent and maintenance is cheap. Users choose a template and then customise it within limits defined by that template's manifest. They cannot move blocks around or break the grid; that constraint is what keeps every output looking professional.

## 1. Shared design system

### 1.1 Page and grid

| Token | A4 (210 × 297 mm) | US Letter (8.5 × 11 in) |
| --- | --- | --- |
| Outer margins (comfortable) | 20 mm sides, 18 mm top, 20 mm bottom | 0.75 in sides, 0.7 in top, 0.8 in bottom |
| Outer margins (compact) | 15 mm sides, 14 mm top, 16 mm bottom | 0.6 in all, 0.65 in bottom |
| Columns | 12-column grid, 4 mm gutters | same |
| Baseline | 4 pt spacing unit; all vertical spaces are multiples | same |

Spacing scale (`tokens.typ`): `xs 4pt, sm 8pt, md 12pt, lg 20pt, xl 32pt, xxl 48pt`, multiplied by 0.8 in compact density.

### 1.2 Type scale (body 9.5 pt comfortable / 8.75 pt compact)

| Role | Size | Notes |
| --- | --- | --- |
| Document title ("Invoice") | 24–40 pt (per template) | Display face, tight tracking for sans, normal for serif |
| Headline amount | 18–28 pt | Tabular figures |
| Section heading | 10.5 pt | Semibold or small caps |
| Labels ("Bill to", column headers) | 7.5 pt | Uppercase with +6% tracking, or small caps for serif templates; muted ink |
| Body / table cells | 9.5 pt, 1.35 leading | |
| Secondary text (descriptions, addresses) | 8.5 pt | Muted ink |
| Footer | 7.5 pt | Muted ink |

### 1.3 Colour

- Ink: `#111111` (primary text), `#5B5B5B` (muted), `#8A8A8A` (subtle), hairlines `#E3E3E3`, table zebra `#F7F7F7`.
- Accent: one user-selectable colour per document. Templates use it sparingly (title, total emphasis, one rule or band). Derived tokens computed in Python: `accent_ink` (black or white, whichever has higher contrast on the accent), `accent_tint` (accent mixed 8–10% onto white, for fills), `accent_strong` (darkened 15% for text on tint).
- Contrast rules enforced by `TemplateRegistry.normalise`: if a template uses the accent as small text on white, the accent needs ≥ 4.5:1 contrast against white; if it uses white text on an accent band, white needs ≥ 4.5:1 on the accent. A custom colour failing the rule is rejected in the UI with a suggestion (nearest passing shade).

### 1.4 Figures and alignment

- Tabular lining figures everywhere amounts appear; numeric columns right-aligned; decimal points therefore align because every amount in a document has the same number of decimals.
- Currency symbols are part of the formatted strings (locale-correct placement).
- Quantity column right-aligned; unit shown in a muted style after the quantity ("12 hr") unless the template has a separate unit column.

### 1.5 Shared components (in `templates/lib/components.typ`)

`seller-block`, `party-block`, `fields-grid`, `title-block`, `items-table`, `group-heading`, `totals-block`, `headline-amount`, `amount-in-words`, `notes-block`, `payment-block` (with optional QR), `signature-block`, `page-footer`, `stamp`. Each takes style parameters (rules, fills, label style) so templates mostly compose and configure rather than re-implement.

### 1.6 Where business ("header/footer") data appears

| Data | Default placement (all templates) |
| --- | --- |
| Logo, seller name | Header (first page); continuation pages show a slim running header: seller name · document number · "continued" |
| Seller address, contact, tax IDs | Header (Meridian, Ledger, Monolith, Grid) or sidebar (Slate) or footer band (Atelier) |
| Buyer / ship-to | Below header, left column |
| Document fields (number, dates, ref) | Right column opposite buyer, or in header band |
| Payment details, QR | After totals, left; or footer zone |
| Notes, terms | After totals, full width |
| Signature | After totals, right |
| Footer text + page numbers | Page footer on every page |

## 2. The nine templates

Each template description includes: personality, who it suits, layout sketch, typography, use of colour, table style, totals treatment, and what is customisable.

---

### 2.1 Meridian — Swiss minimal (default)

*Clean, confident, lots of white space. Feels like a well-designed product company's invoice.*

**Best for**: freelancers, tech, consultancies; a safe default for anyone.

```
┌────────────────────────────────────────────────────────────┐
│ [LOGO]                                         Invoice     │  ← title 32pt, accent
│ Acme Studio LLP                          INV-2026-0042     │
│ 12 3rd Cross · Bengaluru 560038 · India                    │
│ hello@acme.studio · +91 80 1234 5678 · GSTIN 29ABC…        │
│                                                            │
│ BILL TO                      ISSUE DATE      29 Oct 2026   │
│ Globex Pvt Ltd               DUE DATE        13 Nov 2026   │
│ Attn: Priya Rao              REFERENCE       PO-7781       │
│ 44 MG Road, Pune                                           │
│ ────────────────────────────────────────────────────────── │  ← hairline
│ #  DESCRIPTION                     QTY      RATE    AMOUNT │  ← 7.5pt caps, muted
│ ────────────────────────────────────────────────────────── │
│ 1  Brand identity                    1  1,20,000  1,20,000 │
│    Logo, palette, type system                              │
│ 2  Business cards (premium)        500     12.50  6,250.00 │
│ ────────────────────────────────────────────────────────── │
│                                   Subtotal     1,26,250.00 │
│                                   Discount 5%   −6,312.50  │
│                                   CGST 9%       10,260.00  │
│                                   …                        │
│                                   ════════════════════════ │  ← 1.5pt accent rule
│                                   Total      ₹1,41,170.00  │  ← 14pt semibold
│                                                            │
│ PAYMENT                    NOTES                           │
│ UPI acme@okbank  [QR]      Thank you for your business.    │
│ ──────────────────────────────────────────────────────────  │
│ Acme Studio LLP · LLPIN AAA-1234                  Page 1/2 │
└────────────────────────────────────────────────────────────┘
```

- **Typography**: Inter throughout; title Inter Semibold 32 pt with −2% tracking.
- **Colour**: accent only on the title and the rule above Total. Everything else in greys.
- **Table**: no vertical rules, no fills; hairline under header and between groups; generous row padding (6 pt).
- **Totals**: right-aligned stack in the last 5 columns; Total separated by a 1.5 pt accent rule.
- **Font pairings**: `inter` (Inter/Inter), `manrope` (Manrope/Inter), `plex` (IBM Plex Sans/IBM Plex Sans).
- **Swatches**: Cobalt `#1F4FD8`, Graphite `#2B2B2B`, Emerald `#0F7B5F`, Vermilion `#C8402A`, Indigo `#3B3F9F`, Plum `#6B2E5F`.

---

### 2.2 Ledger — classic formal

*Traditional, trustworthy, letterhead-style. Feels like a law firm or an established trading house.*

**Best for**: professional services (legal, accounting, architecture), traders, conservative clients.

```
┌────────────────────────────────────────────────────────────┐
│                         [LOGO]                             │
│                    ACME STUDIO LLP                         │  ← centred small caps, letterspaced
│        12 3rd Cross, Bengaluru 560038 · GSTIN 29ABC…       │
│ ══════════════════════════════════════════════════════════ │  ← double rule, accent
│                       TAX INVOICE                          │
│                                                            │
│ Billed to:                       Invoice No.  INV-2026-0042│
│ Globex Pvt Ltd                   Date         29 Oct 2026  │
│ 44 MG Road, Pune                 Due          13 Nov 2026  │
│                                                            │
│ ┌────┬──────────────────────┬──────┬───────┬─────┬───────┐ │  ← fully ruled table
│ │ S. │ Particulars          │ HSN  │  Qty  │Rate │Amount │ │
│ ├────┼──────────────────────┼──────┼───────┼─────┼───────┤ │
│ │ 1  │ Brand identity       │998391│   1   │ …   │  …    │ │
│ └────┴──────────────────────┴──────┴───────┴─────┴───────┘ │
│                                  Sub-total    …            │
│                                  CGST @ 9%    …            │
│                                  ─────────────────         │
│                                  Grand Total  ₹1,41,170.00 │
│ Amount in words: Indian Rupees One Lakh … Only             │
│                                                            │
│ Bank details              For ACME STUDIO LLP              │
│ …                         [signature]                      │
│                           Authorised Signatory             │
│ ────────────── E. & O.E. · Page 1 of 1 ─────────────────── │
└────────────────────────────────────────────────────────────┘
```

- **Typography**: EB Garamond (headings in small caps with +8% tracking; body 10 pt). Figures: EB Garamond lining tabular (`number-type: "lining"`).
- **Colour**: accent on the double rule and the title; table borders in neutral 0.5 pt.
- **Table**: full grid (the only template with vertical rules), header row with `accent_tint` fill, serial-number column, HSN/SAC column shown by default.
- **Totals**: "Grand Total" with rules above and below; amount in words on by default; signature block and "For {seller}" on by default.
- **Font pairings**: `garamond` (EB Garamond/EB Garamond), `source-serif` (Source Serif 4/Source Serif 4), `garamond-inter` (EB Garamond headings/Inter body).
- **Swatches**: Oxford Navy `#1D2B4F`, Bordeaux `#6E1F2B`, Forest `#234D3A`, Ink `#1A1A1A`, Bronze `#7A5A2B`.

---

### 2.3 Atelier — editorial boutique

*Warm, elegant, magazine-like. Feels like a design studio or a boutique brand.*

**Best for**: creatives, photographers, architects, boutiques, hospitality.

```
┌──────┬─────────────────────────────────────────────────────┐
│      │                                                     │
│  ▌   │  Invoice                         [LOGO]             │  ← Fraunces 40pt, italic optional
│  ▌   │  № 2026-0042                                        │
│  ▌   │                                                     │
│  ▌   │  For            From             Date      Due      │
│  ▌   │  Globex         Acme Studio      29.10.26  13.11.26 │
│      │                                                     │
│      │  Design ─────────────────────────────────────────── │  ← section heading, Fraunces italic
│      │  Brand identity                           1,20,000  │
│      │  Logo, palette, type system · 1 project             │
│      │                                                     │
│      │  Production ─────────────────────────────────────── │
│      │  Business cards (premium)                 6,250.00  │
│      │  500 pcs × 12.50                                    │
│      │                                                     │
│      │                       Total due                     │
│      │                       ₹1,41,170.00                  │  ← 26pt Fraunces, accent
│      │                       by 13 November 2026           │
│      │  ┌ accent_tint panel ───────────────────────────┐   │
│      │  │ Subtotal · Discount · Taxes (compact list)   │   │
│      │  └──────────────────────────────────────────────┘   │
│      │  Acme Studio LLP — address — email — GSTIN          │  ← seller details in footer band
└──────┴─────────────────────────────────────────────────────┘
```

- **Typography**: Fraunces (display, optical size high, soft "SOFT 50" axis if variable font is used) for title, section headings and headline amount; Inter for body.
- **Colour**: a 6 mm accent bar on the left edge of the first page; accent on the headline amount; `accent_tint` panel for the totals breakdown.
- **Table**: no table chrome; each item is a two-line block (name + amount on line 1; description and "qty × rate" muted on line 2). Columns collapse into the second line, which suits services. When `show_codes` or `show_tax_column` is on, they appear inline in the muted line.
- **Totals**: headline amount first (big), breakdown in a tinted panel below.
- **Font pairings**: `fraunces-inter`, `fraunces-manrope`, `source-serif-inter`.
- **Swatches**: Terracotta `#B5543A`, Walnut `#7A4E2D`, Sage `#5E7457`, Rosewood `#A0505F`, Ochre `#8C6914`, Charcoal `#333333`.

---

### 2.4 Monolith — bold modern

*Strong, graphic, high-impact. A solid colour header band and a big amount due.*

**Best for**: agencies, startups, events, anyone who wants to look bold.

```
┌────────────────────────────────────────────────────────────┐
│████████████████████████████████████████████████████████████│
│██ [LOGO white]                         INVOICE           ██│  ← full-bleed accent band,
│██ Acme Studio LLP                      INV-2026-0042     ██│     white text (accent_ink)
│██                                                        ██│
│██ AMOUNT DUE            DUE DATE         ISSUED          ██│
│██ ₹1,41,170.00          13 Nov 2026      29 Oct 2026     ██│  ← 28pt Space Grotesk
│████████████████████████████████████████████████████████████│
│                                                            │
│ BILLED TO                  FROM                            │
│ Globex Pvt Ltd             Acme Studio LLP                 │
│ …                          … GSTIN …                       │
│                                                            │
│ DESCRIPTION                      QTY    RATE      AMOUNT   │  ← header row: thick 2pt black rule
│ Brand identity                     1    …         …        │
│ ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ │  ← zebra rows (subtle grey)
│ Business cards                   500    …         …        │
│                                                            │
│                          Subtotal …                        │
│                          ▇▇▇▇ TOTAL ₹1,41,170.00 ▇▇▇▇       │  ← accent pill/bar
└────────────────────────────────────────────────────────────┘
```

- **Typography**: Space Grotesk (title, amounts, labels) + Inter (body).
- **Colour**: full-bleed accent header band (~62 mm tall on page 1, 12 mm slim band on continuation pages); white or near-black text chosen by `accent_ink`; total row on an accent bar. Logo: if the logo is dark on transparent, the user can pick "logo on light chip" (rounded white rectangle behind the logo) via an option.
- **Table**: thick top rule, zebra rows, no vertical rules.
- **Font pairings**: `grotesk-inter`, `manrope`, `inter-tight`.
- **Swatches**: Midnight `#111827`, Electric `#2449E8`, Deep Teal `#0B5563`, Crimson `#A4161A`, Aubergine `#3D1E4F`, Forest `#14532D`. (All pass ≥ 4.5:1 with white.)
- **Constraint**: custom accents must pass white-on-accent or black-on-accent contrast; the band always uses the higher-contrast ink.

---

### 2.5 Slate — corporate sidebar

*Structured, information-dense, enterprise-ready. A tinted sidebar holds all sender details.*

**Best for**: B2B services, IT firms, companies with many registration numbers and bank details.

> **As implemented:** the tinted panel bleeds to the top and left page edges but spans only the header area (sender and registration details beside the title, client and date cards); the items table then runs the full page width. A full-height sidebar left too little width for dense tables (code, discount and tax columns), so payment details moved to the closing section like the other templates.

```
┌────────────────┬───────────────────────────────────────────┐
│ [LOGO]         │ INVOICE                    INV-2026-0042  │
│                │                                           │
│ FROM           │ BILL TO              SHIP TO              │
│ Acme Studio LLP│ Globex Pvt Ltd       Globex Warehouse     │
│ 12 3rd Cross   │ …                    …                    │
│ Bengaluru      │                                           │
│                │ ┌───────────┬───────────┬──────────────┐  │  ← key fields as boxed "cards"
│ GSTIN          │ │Issue date │ Due date  │ Amount due   │  │
│ 29ABCDE1234F1Z5│ │29 Oct 2026│13 Nov 2026│₹1,41,170.00  │  │
│ LLPIN AAA-1234 │ └───────────┴───────────┴──────────────┘  │
│                │                                           │
│ CONTACT        │ ITEM            CODE  QTY   RATE  TAX AMT │
│ hello@…        │ ───────────────────────────────────────── │
│ +91 …          │ …                                         │
│                │                                           │
│ PAY TO         │                  Subtotal …               │
│ HDFC Bank      │                  Tax …                    │
│ A/C …          │                  Total  ₹1,41,170.00      │
│ IFSC …         │                                           │
│ [QR]           │ Terms …                                   │
│ (accent_tint)  │                                Page 1 of 2│
└────────────────┴───────────────────────────────────────────┘
```

- **Typography**: IBM Plex Sans body, IBM Plex Sans Semibold headings; optional IBM Plex Mono for figures.
- **Colour**: sidebar (≈ 58 mm) filled with `accent_tint`; sidebar headings in `accent_strong`; key-fields cards with hairline borders; accent on "Amount due" card value.
- **Table**: column-dense, all optional columns available (code, unit, discount, tax rate, tax amount).
- **Pagination**: sidebar appears only on page 1; continuation pages use full width.
- **Font pairings**: `plex`, `plex-mono-figures`, `inter`, `source-serif-plex`.
- **Swatches**: Slate `#334155`, Steel Blue `#2F5D8A`, Pine `#1F5E4B`, Burgundy `#7B2D3B`, Petrol `#155E75`.

---

### 2.6 Grid — technical / developer

*Precise and systematic. Monospaced figures, visible structure, small details. Feels like a well-made developer tool.*

**Best for**: software developers, engineers, technical consultants, hourly billing.

```
┌────────────────────────────────────────────────────────────┐
│ ACME STUDIO LLP                         [LOGO]             │
│ ┌────────────────────┬──────────────────┬────────────────┐ │
│ │ INVOICE            │ ISSUED           │ DUE            │ │
│ │ INV-2026-0042      │ 2026-10-29       │ 2026-11-13     │ │  ← ISO dates by default
│ ├────────────────────┼──────────────────┼────────────────┤ │
│ │ FROM               │ TO               │ AMOUNT DUE     │ │
│ │ Acme Studio LLP    │ Globex Pvt Ltd   │ ₹1,41,170.00   │ │
│ │ …                  │ …                │                │ │
│ └────────────────────┴──────────────────┴────────────────┘ │
│                                                            │
│ 01  Brand identity ......................... 1 × 1,20,000 │
│     Logo, palette, type system                  1,20,000.00│
│ 02  Backend development ................. 37.5 hr × 2,400 │
│                                                 90,000.00  │
│                                                            │
│ ─ SUBTOTAL ──────────────────────────────────── 1,26,250.00│
│ ─ TAX ───────────────────────────────────────── 21,232.50  │
│ ═ TOTAL ═══════════════════════════════════ ₹1,41,170.00   │
│                                                            │
│ // notes                                                   │
│ Thank you for your business.                               │
│ ────────────────────────────── acme.studio ── 1/1 ──────── │
└────────────────────────────────────────────────────────────┘
```

- **Typography**: IBM Plex Sans (text) + JetBrains Mono or IBM Plex Mono (numbers, labels, document number, dates).
- **Colour**: accent on item index numbers, label prefixes and the TOTAL line; 0.5 pt grey cell borders in the header grid.
- **Table**: row-based with dot leaders, zero-padded indices (`01`, `02`), compact.
- **Defaults**: ISO 8601 dates, item numbers on, code column off.
- **Font pairings**: `plex-jetbrains`, `plex-mono`, `inter-jetbrains`.
- **Swatches**: Signal Orange `#C2410C`, Terminal Green `#1E7A46`, Blueprint `#1E4FBF`, Magenta `#A21C70`, Mono `#111111`.

---

### 2.7 Plain — monochrome, one size, one column

*No colour at all, a single type size and a single column. Hierarchy comes only from weight, grey and white space. Quiet, exact and, for many clients, the most premium-feeling option.*

**Best for**: consultants, lawyers, designers and anyone who wants the invoice to disappear behind the numbers.

```
Acme Studio LLP                                   ← bold, same size as everything else
12, 3rd Cross, Indiranagar …                      ← grey

Tax Invoice                         INV-2026-0042
Issue date                            29 Oct 2026
Due date                              13 Nov 2026

Bill to
Globex Technologies Pvt Ltd
…
─────────────────────────────────────────────────
Design
Brand identity                       ₹1,20,000.00
1 project × ₹1,20,000.00 · 998391                 ← grey detail line
…
─────────────────────────────────────────────────
Subtotal                             ₹2,08,100.00
…
Total                                ₹2,32,923.86
```

- **Typography**: one family and one size throughout (9.5 pt, or 8.75 pt compact), including the title, totals and footer. Pairings: Inter, Source Serif 4, IBM Plex Sans, EB Garamond, JetBrains Mono.
- **Colour**: none. Ink and one grey; the accent picker is hidden (`allow_custom_accent = false` in the manifest).
- **Items**: not a multi-column table; each item is a row with the name on the left and the amount on the right, with quantity × rate, code, discount and tax on a grey line beneath.

---

### 2.8 Heritage — old-school bill-head

*A classic commercial bill-head from the letterpress era (old-school, not typewriter): cream stock inside a double-ruled frame, a widely letterspaced masthead, italic labels and a ledger whose money columns are ruled.*

**Best for**: traditional businesses, family firms, craft and heritage brands, and anyone who wants gravitas.

```
╔══════════════════════════════════════════════════════╗
║                 A C M E   S T U D I O                ║  ← letterspaced caps
║      12, 3rd Cross, Indiranagar, Bengaluru (italic)  ║
║ ════════════════════════════════════════════════════ ║  ← thick-thin rule
║                     Tax Invoice                      ║  ← large italic, accent
║                  N O .  INV-2026-0042                ║
║                 ───────── ◆◆◆ ─────────              ║  ← ornament
║ Sold to                         Issue date  29 Oct   ║  ← italic labels
║ ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┬────┬─────┬──────┬────────── ║
║ # Description        │Code│ Qty │ Rate │   Amount   ║  ← ledger: vertical rules only
║ ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┴────┴─────┴──────┴────────── ║
║ Amount in words …                 Total  ₹2,32,923 ║  ← double-ruled total
║                     E. & O. E.                       ║
╚══════════════════════════════════════════════════════╝
```

- **Typography**: EB Garamond throughout (or Fraunces headings with EB Garamond, or Source Serif 4); italic for labels, section titles and the document title.
- **Colour**: cream page (`#FBF7EE`), sepia ink, and the accent for the frame, rules, ornament and title. Swatches: Oxblood, Bottle Green, Navy, Sepia, Ink.
- **Table**: the `ledger` line style, with thick accent rules above and below and vertical rules between columns, like an account book.
- **Defaults**: amount in words on.

---

### 2.9 Brief — compact and quiet

*For people who find most invoices too airy. Everything a client needs on as little paper as possible, with nothing decorative: no bands, fills or ornaments, and the accent (ink by default) used only for the title.*

**Best for**: frequent invoicers, long item lists, accountants and anyone who prefers density to drama.

```
Acme Studio LLP                                              Tax Invoice
12, 3rd Cross, Indiranagar, Bengaluru 560038, India        INV-2026-0042
hello@acme.studio · +91 80 1234 5678 · GSTIN 29ABC…
────────────────────────────────────────────────────────────────────────
BILL TO                   ISSUE DATE      DUE DATE      REFERENCE
Globex Technologies       29 Oct 2026     13 Nov 2026   PO-7781
────────────────────────────────────────────────────────────────────────
#  DESCRIPTION                 CODE    QTY     RATE   DISC.     AMOUNT
1  Brand identity              998391  1 project …              …         ← 3.6 pt row padding
────────────────────────────────────────────────────────────────────────
AMOUNT IN WORDS …                         Subtotal …
                                          ─────────────────────────────
                                          Total             ₹2,32,923.86
PAYMENT DETAILS          NOTES                    TERMS & CONDITIONS
```

- **Page**: 14 mm margins (11 mm compact); body 8.5 pt (7.75 pt compact).
- **Header**: one row, with the business (logo, name, one-line address, contacts, IDs) on the left and the title and number on the right.
- **Facts row**: client, issue date, due date and reference side by side under a single rule.
- **Table**: hairline rows with tight padding; item codes shown by default.
- **Closing**: payment, notes and terms in three narrow columns.
- **Swatches** (muted only): Ink, Slate, Navy, Forest, Oxblood. **Fonts**: Inter, IBM Plex Sans, Source Serif + Inter, Source Serif 4.

## 3. Customisation model

### 3.1 Knobs available to users

| Knob | Values | Notes |
| --- | --- | --- |
| Template | 9 choices | Switching keeps all other compatible settings |
| Accent colour | Template swatches + custom (contrast-checked) | |
| Font pairing | 2–4 per template | |
| Logo size | S / M / L | Max height 10 / 14 / 20 mm; width capped at 60 mm; aspect-aware |
| Density | Comfortable / Compact | Spacing ×0.8, body −0.75 pt |
| Paper | A4 / US Letter | Default from locale (US, CA, MX, PH → Letter) |
| Date style | Short / Medium / Long / ISO | |
| Currency display | Symbol / Code (`₹` vs `INR`) | |
| Toggles | item numbers, item codes, unit column, tax column, discount column, amount in words, payment QR, signature, page numbers, "Thank you" line | Columns auto-hide when no line uses them (e.g. no discounts → no discount column) regardless of toggle |

### 3.2 Manifest format

```toml
# templates/meridian/manifest.toml
id = "meridian"
name = "Meridian"
version = 1
description = "Swiss-minimal. Clean, confident, lots of white space."
tags = ["minimal", "modern", "default"]
accent_usage = "text"            # "text" (accent as text on white) | "band" (ink on accent)

[defaults]
accent = "#1F4FD8"
font_pairing = "inter"
logo_size = "m"
density = "comfortable"
date_style = "medium"

[[swatches]]
name = "Cobalt"
hex = "#1F4FD8"
[[swatches]]
name = "Graphite"
hex = "#2B2B2B"
# …

[[font_pairings]]
id = "inter"
name = "Inter"
heading = "Inter"
body = "Inter"
figures = "Inter"
[[font_pairings]]
id = "manrope"
name = "Manrope + Inter"
heading = "Manrope"
body = "Inter"
figures = "Inter"

[options]                         # supported toggles and their defaults
show_item_numbers = true
show_codes = false
show_unit_column = false
show_tax_column = false
show_discount_column = false
show_amount_in_words = false
show_payment_qr = true
show_signature = false
show_page_numbers = true
```

The API returns manifests to the frontend, which builds the style panel dynamically from them; adding a template requires no frontend change.

## 4. Template quality bar

A template is "done" only when all of the following hold, verified against every fixture:

1. Renders all fixtures without warnings, with every option combination (CI matrix via `templates check`).
2. No text overflows, overlaps or is clipped; long names, emails, IBANs and addresses wrap gracefully.
3. Multi-page documents: header row repeats, a line item never splits across pages, totals block never orphaned at the top of a page without at least one item row, running header on continuation pages, "Page X of Y".
4. Numbers align on the decimal point in every numeric column.
5. All six swatches and both densities look intentional (design review by eye, recorded in the PR with screenshots).
6. A logo of any aspect ratio (square, very wide, very tall, transparent PNG, SVG) looks balanced.
7. Prints well in greyscale (the accent must not carry meaning by colour alone).
8. Issued variant passes veraPDF PDF/A-2b validation.
9. Visual regression goldens committed.

### 4.1 Fixtures

`templates/fixtures/*.json` render models (built from domain fixtures so they stay valid):

| Fixture | Exercises |
| --- | --- |
| `minimal` | One service line, no tax, no logo, no notes |
| `typical-services` | Hourly lines, one tax, notes, payment details, QR |
| `typical-goods` | Products with codes, units, CGST+SGST, shipping fee, amount in words, signature |
| `sections` | Three sections with subtotals, mixed kinds, text rows |
| `long` | 80 lines over 3+ pages |
| `stress-strings` | Very long names, descriptions, URLs, IBANs, 6-line addresses |
| `discounts` | Line discounts + document discount, discount column |
| `inclusive-tax` | Tax-inclusive prices with "Prices include tax" note |
| `zero-decimal` | JPY, cash rounding |
| `logos` | Wide, tall, square, SVG |
| `international` | German locale, EUR, IBAN EPC QR, Greek/Cyrillic buyer name (fallback font) |
| `void` / `draft` | Stamps |

## 5. Template thumbnails and gallery

`templates thumbnails` renders `typical-services` with the template defaults to `thumbnail.png` (page 1, 600 px wide) for the gallery. The style panel also requests live `style-preview` renders when hovering over swatches or font pairings, which hit the cache after the first time.

## 6. Adding a template later

1. Create `templates/<id>/template.typ` + `manifest.toml` using the shared library.
2. Run `templates check` until clean; generate goldens and thumbnail.
3. Design review against section 4.
4. Ship: the registry picks it up automatically; no migration or frontend change.
