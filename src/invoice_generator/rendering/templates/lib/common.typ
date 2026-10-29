// Shared design tokens and components for every invoice template.
//
// The render model is loaded once here from the job directory passed in `sys.inputs.job`.
// Templates import everything with `#import "../lib/common.typ": *` and compose the
// components below, configuring rules, fills and label styles to give each its personality.

#let job = sys.inputs.at("job", default: "/jobs/sample/")
#let d = json(job + "data.json")
#let s = d.style
#let opts = s.options
#let labels = d.meta.labels

// ---------------------------------------------------------------- tokens

#let ink = rgb("#141414")
#let muted = rgb("#5C5C5C")
#let subtle = rgb("#8C8C8C")
#let hairline = rgb("#E4E4E4")
#let zebra = rgb("#F5F5F4")

#let accent = rgb(s.accent)
#let accent-ink = rgb(s.accent_ink)
#let accent-tint = rgb(s.accent_tint)
#let accent-strong = rgb(s.accent_strong)

#let compact = s.density == "compact"
#let k = if compact { 0.78 } else { 1.0 }
#let sp(n) = n * k
#let body-size = if compact { 8.75pt } else { 9.5pt }
#let small-size = body-size - 1pt
#let label-size = 7pt

#let font(role) = (s.fonts.at(role), "Noto Sans")

#let page-margin = if compact {
  (x: 15mm, top: 14mm, bottom: 18mm)
} else {
  (x: 20mm, top: 18mm, bottom: 22mm)
}

// ---------------------------------------------------------------- text helpers

// Join an array of content/strings with line breaks, skipping `none`.
#let lines(items) = {
  let kept = items.filter(x => x != none)
  if kept.len() > 0 { kept.join(linebreak()) }
}

// Render multi-line user text, preserving its line breaks.
#let para(body) = if body != none { body.split("\n").map(l => l.trim()).join(linebreak()) }

// Small uppercase label with tracking (sans templates).
#let caps(body, fill: muted, size: label-size, weight: 500, tracking: 0.09em, font-role: "body") = text(
  font: font(font-role),
  size: size,
  fill: fill,
  weight: weight,
  tracking: tracking,
  upper(body),
)

#let present(value) = value != none and value != ""

// ---------------------------------------------------------------- page

#let stamp-layer = {
  let word = d.meta.status_stamp
  if word != none {
    let tone = if word == "VOID" { rgb("#B42318") } else if word == "PAID" { accent } else { rgb("#9A9A9A") }
    place(center + horizon, rotate(-28deg, text(
      font: font("heading"),
      size: 110pt,
      weight: 700,
      tracking: 0.08em,
      fill: tone.transparentize(86%),
      word,
    )))
  }
}

#let page-footer(fill: subtle, size: 7.25pt) = context {
  let total = counter(page).final().first()
  set text(size: size, fill: fill)
  grid(
    columns: (1fr, auto),
    column-gutter: 16pt,
    align: (left + bottom, right + bottom),
    if present(d.footer) { para(d.footer) },
    if total > 1 and opts.at("show_page_numbers", default: true) {
      [#labels.page #counter(page).display() #labels.of #total]
    },
  )
}

#let running-header = context {
  if here().page() > 1 {
    set text(size: 7.25pt, fill: subtle)
    grid(
      columns: (1fr, auto),
      if d.seller.name != none { d.seller.name },
      [#d.meta.title #if d.meta.number != none { d.meta.number } · #labels.continued],
    )
  }
}

// Apply page, document and text settings. Templates call `#show: setup.with(...)`.
#let setup(margin: page-margin, header: running-header, background: none, footer: page-footer(), body) = {
  let date = d.meta.pdf_date
  set document(
    title: d.meta.title + if d.meta.number != none { " " + d.meta.number } else { "" },
    author: if d.seller.name != none { d.seller.name } else { "" },
    date: datetime(year: date.year, month: date.month, day: date.day),
  )
  set page(
    paper: s.paper,
    margin: margin,
    header: header,
    footer: footer,
    background: background,
    foreground: stamp-layer,
  )
  set text(
    font: font("body"),
    size: body-size,
    fill: ink,
    number-width: "tabular",
    hyphenate: false,
    lang: d.meta.language,
  )
  set par(leading: 0.55em, spacing: 0.9em, justify: false)
  set table.cell(breakable: false)
  set block(spacing: 0pt)
  body
}

// ---------------------------------------------------------------- logo

#let logo-max-h = (s: 10mm, m: 14mm, l: 20mm).at(s.logo_size)
#let logo-max-w = (s: 36mm, m: 50mm, l: 66mm).at(s.logo_size)

#let logo(max-h: logo-max-h, max-w: logo-max-w) = if d.seller.logo != none {
  let h = calc.min(max-h, max-w / d.seller.logo_aspect)
  image(job + d.seller.logo, height: h)
}

// ---------------------------------------------------------------- parties and fields

#let party-details(p, size: small-size, fill: muted, ids: true) = {
  let detail = ()
  if p.secondary_name != none { detail.push(p.secondary_name) }
  detail += p.address_lines
  detail += p.contact_lines
  if ids {
    for id in p.ids {
      detail.push(if present(id.label) [#text(fill: subtle, id.label) #id.value] else { id.value })
    }
  }
  if detail.len() > 0 { text(size: size, fill: fill, lines(detail)) }
}

#let party-block(
  title,
  p,
  label: caps,
  name-font: font("body"),
  name-size: body-size + 1pt,
  name-weight: 600,
  detail-fill: muted,
  ids: true,
) = block(breakable: false, {
  if title != none { block(below: sp(7pt), label(title)) }
  if p.name != none {
    block(below: sp(4pt), text(font: name-font, size: name-size, weight: name-weight, p.name))
  } else {
    block(below: sp(4pt), text(fill: subtle, size: name-size, "—"))
  }
  party-details(p, fill: detail-fill, ids: ids)
})

#let fields-grid(fields, label: caps, value-weight: 500, gutter: 7pt, value-font: font("body"), align-values: left) = {
  if fields.len() > 0 {
    grid(
      columns: (auto, auto),
      column-gutter: sp(16pt),
      row-gutter: sp(gutter),
      align: (left + horizon, align-values + horizon),
      ..fields.map(f => (label(f.label), text(font: value-font, weight: value-weight, f.value))).flatten(),
    )
  }
}

// ---------------------------------------------------------------- items table

#let item-columns(code-inline: false) = {
  let c = d.columns
  let cols = ()
  if c.number { cols.push((key: "index", width: auto, align: left, title: "#")) }
  cols.push((key: "name", width: 1fr, align: left, title: labels.item))
  if c.code and not code-inline { cols.push((key: "code", width: auto, align: left, title: labels.code)) }
  if c.quantity { cols.push((key: "quantity", width: auto, align: right, title: labels.qty)) }
  if c.unit_price { cols.push((key: "unit_price", width: auto, align: right, title: labels.unit_price)) }
  if c.discount { cols.push((key: "discount", width: auto, align: right, title: labels.discount)) }
  if c.tax { cols.push((key: "tax", width: auto, align: right, title: labels.tax)) }
  cols.push((key: "amount", width: auto, align: right, title: labels.amount))
  cols
}

#let item-cell(key, row, index-fmt: i => i, name-weight: 500, index-fill: subtle, figures: font("figures"), code-inline: false) = {
  if key == "name" {
    text(weight: name-weight, row.name)
    if code-inline and row.code != none {
      h(5pt)
      text(size: small-size, fill: subtle, row.code)
    }
    if row.description != none {
      linebreak()
      text(size: small-size, fill: muted, para(row.description))
    }
  } else if key == "index" {
    text(font: figures, fill: index-fill, index-fmt(row.index))
  } else if key == "quantity" {
    text(font: figures, row.quantity)
    if row.unit != none { text(fill: muted, " " + row.unit) }
  } else if key == "code" {
    text(fill: muted, if row.code != none { row.code } else { "" })
  } else {
    let v = row.at(key)
    if v != none { text(font: figures, v) }
  }
}

#let items-table(
  label: caps,
  header-ink: muted,
  header-fill: none,
  header-rule: 0.7pt + ink,
  top-rule: none,
  row-lines: "hairline", // "hairline" | "grid" | "zebra" | "ledger" | "none"
  line-color: hairline,
  bottom-rule: none,
  inset-y: 6.5pt,
  index-fmt: i => i,
  index-fill: subtle,
  name-weight: 500,
  group-title: t => text(weight: 600, t),
  subtotal-label: "Subtotal",
  edge-inset: auto,
  code-inline: false,
) = {
  let cols = item-columns(code-inline: code-inline)
  let n = cols.len()
  let kinds = ("header",)
  let cells = ()
  let count = 0
  for g in d.groups {
    if g.title != none {
      kinds.push("group")
      cells.push(table.cell(colspan: n, inset: (top: sp(inset-y * 2), bottom: sp(inset-y * 0.7)), group-title(g.title)))
    }
    for row in g.rows {
      count += 1
      kinds.push(if calc.even(count) { "item-even" } else { "item-odd" })
      for col in cols {
        cells.push(table.cell(
          align: col.align + top,
          item-cell(col.key, row, index-fmt: index-fmt, name-weight: name-weight, index-fill: index-fill, code-inline: code-inline),
        ))
      }
    }
    if g.subtotal != none {
      kinds.push("subtotal")
      cells.push(table.cell(colspan: n - 1, align: right, text(size: small-size, fill: muted, [#subtotal-label #if g.title != none { "· " + g.title }])))
      cells.push(table.cell(align: right, text(weight: 600, font: font("figures"), g.subtotal)))
    }
  }
  let last = kinds.len() - 1
  let filled = header-fill != none or row-lines == "zebra" or row-lines == "grid"
  let edge = if edge-inset == auto { if filled { 7pt } else { 0pt } } else { edge-inset }

  table(
    columns: cols.map(c => c.width),
    inset: (x, y) => (
      left: if x == 0 { edge } else { 7pt },
      right: if x == n - 1 { edge } else { 7pt },
      top: sp(inset-y),
      bottom: sp(inset-y),
    ),
    fill: (x, y) => {
      if y == 0 { header-fill } else if row-lines == "zebra" and kinds.at(y) == "item-even" { zebra } else { none }
    },
    stroke: (x, y) => {
      if row-lines == "grid" { return 0.5pt + line-color }
      let kind = kinds.at(y)
      if row-lines == "ledger" {
        return (
          left: if x > 0 and kind != "group" { 0.5pt + line-color } else { none },
          top: if y == 0 { top-rule } else { none },
          bottom: if y == 0 { header-rule } else if y == last { bottom-rule } else { none },
        )
      }
      (
        top: if y == 0 { top-rule } else if kind == "subtotal" { 0.5pt + line-color } else { none },
        bottom: if y == 0 { header-rule } else if y == last { bottom-rule } else if row-lines == "hairline" and kind.starts-with("item") and kinds.at(y + 1).starts-with("item") { 0.5pt + line-color } else { none },
      )
    },
    table.header(repeat: true, ..cols.map(c => table.cell(align: c.align + horizon, label(c.title, fill: header-ink)))),
    ..cells,
  )
}

// ---------------------------------------------------------------- totals

#let total-line(t, size: body-size, weight: 400, fill: ink, label-fill: muted) = grid(
  columns: (1fr, auto),
  column-gutter: 14pt,
  align: (left + bottom, right + bottom),
  text(size: size, fill: label-fill, weight: weight, {
    t.label
    let detail = t.at("detail", default: none)
    if detail != none { h(4pt); text(size: small-size - 0.5pt, fill: subtle, weight: 400, detail) }
  }),
  text(font: font("figures"), size: size, weight: weight, fill: fill, t.value),
)

#let totals-block(
  total-style: "rule", // "rule" | "bar" | "double" | "large"
  total-size: 12.5pt,
  total-font: font("heading"),
  rule-color: accent,
  row-gap: 4.5pt,
) = block(breakable: false, {
  for t in d.totals {
    if t.role == "total" {
      if total-style == "bar" {
        block(above: sp(8pt), below: sp(6pt), fill: accent, inset: (x: 10pt, y: 9pt), radius: 1.5pt,
          text(font: total-font, total-line(t, size: total-size, weight: 600, fill: accent-ink, label-fill: accent-ink)))
      } else if total-style == "double" {
        block(above: sp(8pt), below: sp(6pt), stroke: (top: 0.6pt + ink, bottom: 0.6pt + ink), inset: (y: 7pt),
          text(font: total-font, total-line(t, size: total-size, weight: 600, label-fill: ink)))
        block(below: sp(6pt), line(length: 100%, stroke: 0.6pt + ink))
        v(-sp(4.5pt))
      } else if total-style == "large" {
        block(above: sp(10pt), below: sp(6pt), text(font: total-font, total-line(t, size: total-size, weight: 600, fill: accent, label-fill: ink)))
      } else {
        block(above: sp(8pt), below: sp(6pt), stroke: (top: 1.2pt + rule-color), inset: (top: 9pt),
          text(font: total-font, total-line(t, size: total-size, weight: 600, label-fill: ink)))
      }
    } else if t.role == "balance" {
      block(above: sp(6pt), below: sp(row-gap), total-line(t, size: body-size + 1pt, weight: 600, label-fill: ink))
    } else if t.role == "tax-included" {
      block(below: sp(row-gap), total-line(t, size: small-size, fill: muted))
    } else {
      block(below: sp(row-gap), total-line(t))
    }
  }
  if d.tax_note != none { block(above: sp(6pt), text(size: small-size, fill: subtle, d.tax_note)) }
})

// ---------------------------------------------------------------- closing blocks

#let words-block(label: caps) = if d.amount_in_words != none {
  block(breakable: false, {
    block(below: sp(5pt), label(labels.amount_in_words))
    text(size: small-size + 0.5pt, style: "italic", d.amount_in_words)
  })
}

#let text-block(title, body, label: caps, fill: muted) = if present(body) {
  block(breakable: false, {
    block(below: sp(6pt), label(title))
    text(size: small-size, fill: fill, para(body))
  })
}

#let payment-block(label: caps, qr-size: 21mm, title: labels.payment) = if d.payment != none {
  let p = d.payment
  block(breakable: false, {
    block(below: sp(7pt), label(title))
    let details = if p.details.len() > 0 {
      grid(
        columns: (auto, auto),
        column-gutter: 10pt,
        row-gutter: sp(4.5pt),
        ..p.details.map(x => (text(size: small-size, fill: subtle, x.label), text(size: small-size, x.value))).flatten(),
      )
    }
    if p.qr != none {
      grid(
        columns: if details != none { (auto, auto) } else { (auto,) },
        column-gutter: 16pt,
        align: top,
        ..(
          if details != none { (details,) } else { () }
        ),
        stack(spacing: 4pt, image(job + p.qr.file, width: qr-size), text(size: 6.5pt, fill: subtle, p.qr.caption)),
      )
    } else {
      details
    }
  })
}

#let signature-block(label: caps) = if d.signature != none {
  let sig = d.signature
  block(width: 100%, breakable: false, align(right, {
    if d.seller.name != none { text(size: small-size, fill: muted, [#labels.for #d.seller.name]) }
    v(sp(26pt))
    block(width: 54mm, stroke: (top: 0.6pt + ink), inset: (top: 5pt), align(right, {
      text(weight: 600, sig.name)
      if sig.title != none { linebreak(); text(size: small-size, fill: muted, sig.title) }
      linebreak()
      text(size: 6.75pt, fill: subtle, tracking: 0.06em, upper(sig.caption))
    }))
  }))
}

// Amount in words beside the totals, using the otherwise empty space to their left.
#let summary(width: 50%, label: caps, gutter: 28pt, words-top: 4pt, ..totals-args) = grid(
  columns: (1fr, width),
  column-gutter: gutter,
  if d.amount_in_words != none { pad(top: sp(words-top), words-block(label: label)) },
  totals-block(..totals-args),
)

// Payment details, notes, terms and signature arranged in two columns below the totals.
#let closing(label: caps, gap: 28pt, payment: true) = {
  let texts = ()
  if present(d.notes) { texts.push(text-block(labels.notes, d.notes, label: label)) }
  if present(d.terms) { texts.push(text-block(labels.terms, d.terms, label: label)) }
  let pay = if payment and d.payment != none { (payment-block(label: label),) } else { () }
  let sig = if d.signature != none { (signature-block(label: label),) } else { () }
  let (left-col, right-col) = if pay.len() > 0 { (pay, texts + sig) } else { (texts, sig) }
  if left-col.len() + right-col.len() > 0 {
    v(sp(gap))
    grid(
      columns: (1fr, 1fr),
      column-gutter: 28pt,
      stack(spacing: sp(18pt), ..left-col),
      stack(spacing: sp(18pt), ..right-col),
    )
  }
}
