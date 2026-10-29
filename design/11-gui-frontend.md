# 11 — GUI & Frontend

## 1. Design principles for the app UI

1. **The invoice is the hero.** The app chrome is quiet (neutral greys, one brand colour for primary actions) so the user's invoice preview is what stands out.
2. **What you see is the PDF.** The preview is the real Typst output, not an HTML approximation.
3. **Never lose work.** Drafts autosave; a "Saved · 2 s ago" indicator is always visible; leaving with unsaved changes is impossible because there are none.
4. **Fast for repeat use.** Keyboard-friendly line item grid, catalog autocomplete, duplicate-last-invoice, sensible defaults from profile and client.
5. **Progressive disclosure.** Advanced fields (ship-to, service period, place of supply, line discounts, sections, rounding) are hidden behind "More options" until used.

App visual language: Inter for UI, 14 px base, 8 px spacing grid, neutral zinc palette, primary colour indigo `#4F46E5` for actions, radius 8 px, light and dark themes (the invoice preview always stays on a light "paper" surface with a soft shadow).

## 2. Information architecture

```mermaid
flowchart TD
    auth[Sign up / Log in] --> onboarding[Onboarding wizard<br/>first run only]
    onboarding --> dash
    dash[Invoices dashboard] --> editor[Document editor]
    dash --> clients[Clients]
    dash --> catalog[Catalog]
    dash --> settings[Settings]
    clients --> clientDetail[Client detail<br/>contact + invoice history]
    settings --> sProfiles[Business profiles]
    settings --> sTaxes[Tax rates & groups]
    settings --> sNumbering[Numbering]
    settings --> sStyle[Default style & presets]
    settings --> sAccount[Account & security]
    editor --> viewer[Issued document view]
```

Routes:

| Route | Screen |
| --- | --- |
| `/login`, `/signup`, `/reset` | Auth |
| `/welcome` | Onboarding wizard |
| `/documents?status=&client=&q=&from=&to=` | Dashboard / list |
| `/documents/new?type=invoice&client=` | Creates draft then redirects to editor |
| `/documents/:id` | Editor (draft) or viewer (issued/paid/void) |
| `/clients`, `/clients/:id` | Clients |
| `/catalog` | Catalog |
| `/settings/*` | Settings sub-pages |

## 3. Screens

### 3.1 Onboarding wizard (first run, 3 steps, skippable)

```
┌─────────────────────────────────────────────────────────────────────┐
│  Step 1 of 3 · Your business                     ● ○ ○              │
│                                                                     │
│  ┌─────────────┐   Legal name*      [Acme Studio LLP            ]   │
│  │  Drop logo  │   Trading name     [                           ]   │
│  │   here      │   Email            [hello@acme.studio          ]   │
│  └─────────────┘   Phone            [+91 80 1234 5678           ]   │
│                    Address          [line 1] [line 2]               │
│                                     [city] [state] [PIN] [country▾] │
│                    Tax IDs          [GSTIN ▾][29ABCDE1234F1Z5 ] [+] │
│                                                                     │
│                                        [Skip]        [Continue →]   │
└─────────────────────────────────────────────────────────────────────┘
Step 2 · Defaults: currency, locale (auto from country), payment terms, tax rates (suggested presets per country, e.g. India GST 5/12/18/28 as CGST+SGST groups and IGST), numbering pattern with live example.
Step 3 · Pick a look: template gallery (6 cards), accent swatches; preview uses the user's own business details on a sample invoice.
```

### 3.2 Dashboard (invoice list)

```
┌──────────┬──────────────────────────────────────────────────────────────────┐
│ ◧ Acme ▾ │  Invoices                                     [+ New invoice ▾]  │
│          │                                                                  │
│ Invoices │  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐              │
│ Clients  │  │ Outstanding  │ │ Overdue      │ │ Paid (Oct)   │              │
│ Catalog  │  │ ₹3,42,000    │ │ ₹58,000 (2)  │ │ ₹2,10,500    │              │
│          │  └──────────────┘ └──────────────┘ └──────────────┘              │
│          │                                                                  │
│          │  [All] [Drafts] [Unpaid] [Overdue] [Paid] [Void]   🔍 Search…     │
│          │  ┌────────────────────────────────────────────────────────────┐  │
│          │  │ Number         Client        Issued     Due        Amount  │  │
│          │  │ INV-2026-0042  Globex        29 Oct     13 Nov  ₹1,41,170 ●│  │  ● status pill
│          │  │ —  (draft)     Initech       —          —        ₹42,000  ○│  │
│          │  │ INV-2026-0041  Umbrella      02 Oct     17 Oct   ₹58,000 ! │  │  ! overdue (red)
│          │  └────────────────────────────────────────────────────────────┘  │
│ Settings │  Row actions (⋯): Open · Download PDF · Duplicate · Mark paid    │
│ Account  │                   · Void                                         │
└──────────┴──────────────────────────────────────────────────────────────────┘
```

- Sidebar has a business-profile switcher at the top when the user has more than one profile.
- Filters live in the URL (shareable, back-button friendly).
- Summary cards are per currency when multiple currencies exist.
- Mobile: sidebar collapses into a bottom tab bar; table becomes cards.

### 3.3 Document editor (core screen)

Split view: form on the left (≈ 45%), live preview on the right (≈ 55%). On screens narrower than 1100 px the preview becomes a toggle ("Edit | Preview").

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ ← Invoices   Draft invoice · Globex Pvt Ltd     Saved ✓ 2s ago   [Download draft] [Issue ▸] │
├───────────────────────────────────────────┬──────────────────────────────────────────┤
│  [ Details ]  [ Items ]  [ Style ]        │  ┌────────────────────────────────────┐  │
│ ─────────────────────────────────────────  │  │                                    │  │
│  FROM  Acme Studio LLP ▾          (edit)  │  │    live Typst SVG preview          │  │
│  TO    [Globex Pvt Ltd        ▾] [+ New]  │  │    (paper with shadow)             │  │
│        Attn: Priya Rao · 44 MG Road…      │  │                                    │  │
│                                            │  │                                    │  │
│  Issue date [29 Oct 2026]  Terms [15 days▾]│  │                                    │  │
│  Due date   [13 Nov 2026]                  │  │                                    │  │
│  Currency   [INR ▾]  Reference [PO-7781 ]  │  │                                    │  │
│  ▸ More options (ship-to, service period,  │  └────────────────────────────────────┘  │
│    place of supply, title override)        │   ◂ Page 1 of 2 ▸   − 100% +  ⤢        │
│                                            │                                          │
│  ITEMS                                     │   Ready to issue ✓                       │
│  ⋮⋮ Brand identity            1 × 120000 ▸ │   or: ⚠ 2 things to fix (click to jump) │
│  ⋮⋮ Business cards          500 × 12.50  ▸ │                                          │
│  [+ Add item]  [+ From catalog]  [+ Section]│                                          │
│                                            │                                          │
│  Discount [5 %▾]   Prices include tax [ ]  │                                          │
│  Subtotal 1,26,250.00 · Tax 21,232.50      │                                          │
│  Total ₹1,41,170.00                        │                                          │
│                                            │                                          │
│  NOTES / TERMS / PAYMENT / FOOTER  (tabs)  │                                          │
└───────────────────────────────────────────┴──────────────────────────────────────────┘
```

The left pane is a single scrollable form with three anchored tabs (Details, Items, Style) rather than separate pages, so everything stays in one react-hook-form instance.

#### Line item editor

Each item is a compact row that expands in place:

```
┌───────────────────────────────────────────────────────────────────────┐
│ ⋮⋮  [Brand identity                    ]  [1    ] [project▾] [120000.00] │
│     [Logo, palette, type system (description, multi-line)          ] │
│     Kind [Service▾]  Code [998391]  Discount [— ▾]  Tax [GST 18% ✕][+]│
│                                               Amount ₹1,20,000.00  🗑 │
└───────────────────────────────────────────────────────────────────────┘
```

- Typing in the name field shows catalog matches (`⌘K`-style combobox); picking one fills the row.
- Keyboard: `Enter` in the price field adds a new row and focuses its name; `⌘↑/⌘↓` moves a row; `⌘⌫` deletes (with undo toast).
- Drag handle (dnd-kit) for reordering, including between sections.
- Section header rows: editable title, "show subtotal" toggle, collapse.
- "Save to catalog" action on any ad-hoc row.
- Line amounts in the form are computed by the server (returned from preview/autosave) to guarantee they match the PDF; while waiting, the client shows a provisional value computed with a small decimal.js helper, rendered in muted text until confirmed.

#### Style tab

```
┌────────────────────────────────────────────┐
│ TEMPLATE                                   │
│ ┌──────┐ ┌──────┐ ┌──────┐                 │
│ │ ▤▤▤  │ │ ═══  │ │ ▌ ▤  │   thumbnails,   │
│ │Merid.│ │Ledger│ │Atel. │   selected has  │
│ └──────┘ └──────┘ └──────┘   accent ring    │
│ ┌──────┐ ┌──────┐ ┌──────┐                 │
│ │██▤▤  │ │▥ ▤▤  │ │# ▤▤  │                 │
│ │Monol.│ │Slate │ │Grid  │                 │
│ └──────┘ └──────┘ └──────┘                 │
│                                            │
│ ACCENT   ● ● ● ● ● ●  [+ custom]           │
│ FONTS    (•) Inter  ( ) Manrope + Inter    │
│ LOGO     [S] [M] [L]                       │
│ DENSITY  [Comfortable] [Compact]           │
│ PAPER    [A4] [Letter]                     │
│ DATES    [Medium ▾]  CURRENCY [Symbol ▾]   │
│ SHOW     [✓] Item numbers  [ ] Codes       │
│          [✓] Page numbers  [✓] Payment QR  │
│          [ ] Amount in words [ ] Signature │
│                                            │
│ [Save as my default]  [Save as preset…]    │
└────────────────────────────────────────────┘
```

Everything in this panel is generated from the template manifest returned by `GET /templates`.

#### Issue flow

1. User clicks **Issue**. The client calls `POST /documents/{id}/validate`.
2. If issues exist, a popover lists them; clicking one scrolls to and focuses the field.
3. If valid, a confirmation dialog shows: the number that will be assigned (preview from the sequence), a note that the document will be locked, and buttons "Issue" / "Issue & download".
4. After success the page switches to the viewer.

### 3.4 Issued document viewer

Full-width PDF preview (rendered from the stored PDF via SVG pages of the stored version, or PDF.js), with an action bar: Download PDF, Duplicate, Record payment, Mark as paid, Void, plus a side panel with status timeline (issued, payments, voided) and payment history.

### 3.5 Clients, catalog, settings

Standard list + side-sheet editor patterns (shadcn `Sheet`) so the user never loses list context. Settings pages are simple forms; the business profile form reuses the onboarding components; numbering settings show a live example of the next number.

## 4. Frontend architecture

```
frontend/
├── index.html
├── vite.config.ts               # proxy /api → :8000 in dev
├── src/
│   ├── main.tsx                 # QueryClient, Router, Theme providers
│   ├── api/
│   │   ├── schema.d.ts          # generated by openapi-typescript (do not edit)
│   │   ├── client.ts            # openapi-fetch instance, CSRF header, error normalisation
│   │   └── queries/             # useDocuments, useDocument, useSaveDraft, usePreview, ...
│   ├── routes/                  # TanStack Router file-based routes
│   ├── features/
│   │   ├── auth/
│   │   ├── onboarding/
│   │   ├── documents/
│   │   │   ├── list/
│   │   │   ├── editor/
│   │   │   │   ├── EditorPage.tsx
│   │   │   │   ├── form/schema.ts        # zod schema mirroring DocumentDraftIn
│   │   │   │   ├── form/PartySection.tsx
│   │   │   │   ├── form/ItemsSection.tsx # useFieldArray + dnd-kit
│   │   │   │   ├── form/StylePanel.tsx   # manifest-driven
│   │   │   │   ├── preview/PreviewPane.tsx
│   │   │   │   ├── preview/usePreview.ts # debounce + abort + keep previous data
│   │   │   │   └── useAutosave.ts
│   │   │   └── viewer/
│   │   ├── clients/  catalog/  settings/
│   ├── components/ui/           # shadcn components (owned)
│   ├── components/              # MoneyInput, DecimalInput, AddressFields, ColorSwatchPicker, ...
│   ├── lib/                     # decimal helpers, formatters (Intl), keyboard shortcuts
│   └── styles/                  # Tailwind entry, tokens
└── tests/                       # vitest unit + Playwright e2e
```

### 4.1 State management

| State | Owner |
| --- | --- |
| Server data (lists, documents, manifests) | TanStack Query cache |
| Editor form state | react-hook-form (single form per document), zod resolver in lenient mode |
| Preview pages | `usePreview` query keyed by a hash of form values; `placeholderData: keepPreviousData` to avoid flicker; `AbortController` cancels stale requests |
| Autosave | `useAutosave` subscribes to form changes, debounces 1.5 s, sends `PUT` with `expected_version`, updates version on success; on 409 shows "This invoice was changed elsewhere" with reload/overwrite options |
| UI preferences (preview zoom, collapsed panels) | `localStorage`, best-effort |

### 4.2 Preview pipeline (client side)

1. `watch()` form values → stable JSON → hash.
2. Debounce 250 ms; if hash unchanged, do nothing.
3. Abort previous in-flight request; `POST /render/preview` with `format: "svg"`.
4. Render each returned SVG page inside a fixed-aspect "paper" container. SVG is injected via `<img src="data:image/svg+xml;…">` (or an `<object>`), never `innerHTML`, so no script in an SVG could run; Typst SVG output contains no scripts, but this keeps the boundary safe.
5. Show a thin progress bar on the paper while a newer preview is loading; keep the old one visible.
6. If the server returns warnings (e.g. "Item 3 has no price and was skipped"), show them under the preview.

### 4.3 Decimal handling in the browser

Inputs keep raw strings; `DecimalInput` normalises locale input (e.g. `1.234,5` in de-DE) to canonical `"1234.5"` strings for the API. No JavaScript `number` is ever used for money except in throwaway provisional display.

## 5. Accessibility

- All interactive components are Radix-based (keyboard, focus management, ARIA).
- Form errors are linked with `aria-describedby`; the issue checklist is a focusable list.
- Colour swatches have names and visible focus rings; status pills have text, not just colour.
- The preview pane has an accessible text alternative: a summary (client, total, due date, page count) and a link to download the PDF.
- Target WCAG 2.2 AA; automated checks with `@axe-core/playwright` in E2E.

## 6. Internationalisation (UI)

- Strings extracted with `i18next` (or `@lingui`); English at launch.
- Number/date display in lists uses `Intl` with the document's locale for amounts and the user's UI locale for dates.
- The PDF's own labels are translated server-side (Babel/gettext catalogs per document locale), independent of the UI language.
