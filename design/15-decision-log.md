# 15 — Decision Log (ADRs)

Each record: context, decision, alternatives, consequences. New decisions are appended; superseded ones are marked, not deleted.

---

## ADR-001 — Use Typst for PDF generation

**Status**: Accepted (2026-10-29)

**Context**: We need premium typography, a fixed set of polished templates, precise pagination, a fast live preview, safe handling of untrusted user text, and a small deployment footprint.

**Decision**: Use Typst, invoked in-process through the `typst` Python package, with bundled fonts and templates. Fall back to the bundled `typst` CLI binary if the Python binding lacks a needed capability (see Spike R1).

**Alternatives**:

- *LaTeX (XeLaTeX/LuaLaTeX)*: top typographic quality, but seconds per compile (multi-pass), a very large TeX distribution in the image, and every user string must be escaped to avoid injection (`\input`, `\write18`). Too slow for live preview.
- *HTML + CSS → PDF (WeasyPrint or headless Chromium)*: familiar authoring; preview could even be HTML. But paged-media support is partial, print typography is weaker, Chromium is heavy to operate, and an HTML preview would drift from the PDF.
- *ReportLab*: programmatic, fast, but every layout is imperative code, which makes premium design slow to build and maintain.

**Consequences**: Template authors must learn Typst (small, well-documented language). Previews can be produced as SVG by the same engine, guaranteeing fidelity. Verified locally: Typst 0.15.1 compiles JSON-driven templates using `sys.inputs`, `json()`, repeating table headers and tabular figures, and produces PDF/A-2b when the document date is set explicitly.

---

## ADR-002 — Modular monolith with FastAPI + React SPA

**Status**: Accepted

**Context**: Small team, small domain, tightly coupled aggregates, need for a rich editor.

**Decision**: One Python service (FastAPI) serving a JSON API and the built React SPA, with strict internal module boundaries enforced by import-linter.

**Alternatives**: Microservices (unnecessary overhead); Django + HTMX (simpler stack but the editor's interactions are much easier in React); Next.js (adds a Node server we do not need).

**Consequences**: One image to deploy; rendering could be extracted later via the render-model contract.

---

## ADR-003 — Server-side SVG live preview

**Status**: Accepted

**Context**: The preview must exactly match the final PDF and update quickly.

**Decision**: A stateless `POST /render/preview` compiles the current form state with Typst to SVG pages; the client debounces (250 ms), cancels stale requests and keeps the previous preview visible.

**Alternatives**: HTML/CSS approximation (drifts from PDF); PDF.js rendering of a PDF (heavier, slower to swap); in-browser Typst WASM (zero server load but multi-MB download, a second environment to keep in sync, fonts shipped to the browser) — kept as a post-MVP option.

**Consequences**: Preview load on the server; mitigated by caching, rate limiting and the small cost of each compile.

---

## ADR-004 — Decimal money computed only in Python

**Status**: Accepted

**Decision**: All amounts are `Decimal` in Python and `NUMERIC` in Postgres, transported as strings in JSON, computed only by `domain.calc`. Templates and the frontend display server-computed values.

**Consequences**: No float bugs; one source of truth; the frontend shows provisional values only while waiting for the server.

---

## ADR-005 — Snapshot printed data on documents

**Status**: Accepted

**Decision**: Documents store copies of seller, buyer, items, taxes and style. Profiles, clients and catalog items are templates for new documents, never live references for printing.

**Consequences**: Issued invoices never change when master data changes (a legal and trust requirement); slightly more storage; a "refresh from client/profile" action is offered for drafts.

---

## ADR-006 — Store issued PDFs; never re-render them

**Status**: Accepted

**Decision**: On issue, render PDF/A-2b once and store it content-addressed in object storage; downloads serve that file.

**Consequences**: Template changes never alter issued documents; old template versions need not be maintained as code.

---

## ADR-007 — Gap-free numbering via row lock in the issue transaction

**Status**: Accepted

**Decision**: Allocate the number with `SELECT ... FOR UPDATE` on the sequence row inside the same transaction that renders, stores and marks the document issued.

**Alternatives**: Postgres `SEQUENCE` objects (not transactional; gaps on rollback); allocating at draft creation (gaps when drafts are deleted).

**Consequences**: Issues on the same sequence are serialised for the duration of one render (well under a second); acceptable for per-business sequences.

---

## ADR-008 — Curated templates with manifest-driven customisation

**Status**: Accepted

**Decision**: Six built-in templates; customisation limited to the knobs declared in each template's manifest (accent from swatches or contrast-checked custom colour, font pairings, logo size, density, paper, toggles). The frontend builds the style panel from manifests.

**Alternatives**: Free-form layout editor or user-uploaded templates (high complexity, inconsistent quality, security risk).

**Consequences**: Consistent premium output; new templates ship without frontend changes.

---

## ADR-009 — PostgreSQL + S3-compatible storage; no Redis or queue in MVP

**Status**: Accepted

**Decision**: Postgres is the only stateful service besides object storage. Sessions live in Postgres. Post-MVP background jobs use a Postgres-backed queue.

**Consequences**: Minimal operations; revisit if job volume or caching needs grow.

---

## ADR-010 — Ship a stateless MVP slice with a plain-JS editor first

**Status**: Accepted (2026-10-29)

**Context**: The product owner wanted something testable immediately. The riskiest, most valuable parts are the calculation engine and the templates; persistence and accounts are well understood.

**Decision**: Build the domain, rendering and template layers to their final design, but expose them through a stateless API and a dependency-free HTML/JS editor that stores state in the browser.

**Consequences**: Usable within one session and validates the rendering approach early. The UI and the persistence layer are throwaway or partial and get replaced in M4/M5; the domain, rendering and template code carries forward unchanged.

---

## Pending decisions

| ID | Question | Resolve in |
| --- | --- | --- |
| PD-1 | Threads vs processes for the render pool (depends on GIL behaviour of typst-py) | M0 Spike R1 |
| PD-2 | Job directory vs in-memory file injection for render inputs | M0 Spike R1 |
| PD-3 | mypy vs pyright | M0 |
| PD-4 | Hosting platform | Before M6 |
| PD-5 | Target market defaults (India-first vs international) | Before M5 onboarding |
