// Brief — compact and quiet. Tight margins, a one-row header, a dense hairline table and the
// closing details in three narrow columns. No bands, fills or ornaments; the accent is used
// only for the document title.
#import "../lib/common.typ": *

#let size = if compact { 7.75pt } else { 8.5pt }
#let small = size - 0.75pt
#let lbl(body, fill: muted) = text(size: 6.5pt, fill: fill, weight: 500, tracking: 0.08em, upper(body))
#let rule(weight: 0.5pt, color: ink) = line(length: 100%, stroke: weight + color)

#show: setup.with(
  margin: if compact { (x: 11mm, top: 10mm, bottom: 13mm) } else { (x: 14mm, top: 13mm, bottom: 16mm) },
  footer: page-footer(size: 6.5pt),
)
#set text(size: size)
#set par(leading: 0.5em)

// Header: business on the left, document facts on the right, all in one row.
#grid(
  columns: (1fr, auto),
  column-gutter: 20pt,
  align: (left + top, right + top),
  grid(
    columns: if d.seller.logo != none { (auto, 1fr) } else { (1fr,) },
    column-gutter: 10pt,
    align: horizon,
    ..if d.seller.logo != none { (logo(max-h: logo-max-h * 0.7, max-w: logo-max-w * 0.7),) } else { () },
    {
      if d.seller.name != none { text(size: size + 2pt, weight: 600, d.seller.name); linebreak() }
      let s = d.seller
      text(size: small, fill: muted, lines((
        if s.address_lines.len() > 0 { s.address_lines.join(", ") },
        if s.contact_lines.len() > 0 { s.contact_lines.join("  ·  ") },
        if s.ids.len() > 0 { s.ids.map(i => i.label + " " + i.value).join("  ·  ") },
      )))
    },
  ),
  {
    text(font: font("heading"), size: size + 6pt, weight: 600, fill: accent, d.meta.title)
    if d.meta.number != none { linebreak(); text(size: size + 1pt, weight: 500, d.meta.number) }
  },
)

#v(sp(9pt))
#rule()
#v(sp(8pt))

// Client and key facts in one row.
#let facts = d.fields.filter(f => f.value != d.meta.number)
#grid(
  columns: (1.6fr,) + facts.map(_ => 1fr),
  column-gutter: 14pt,
  {
    block(below: sp(4pt), lbl(labels.bill_to))
    if d.buyer.name != none { text(weight: 600, d.buyer.name); linebreak() }
    let b = d.buyer
    text(size: small, fill: muted, lines((
      b.secondary_name,
      if b.address_lines.len() > 0 { b.address_lines.join(", ") },
      if b.contact_lines.len() > 0 { b.contact_lines.join("  ·  ") },
      if b.ids.len() > 0 { b.ids.map(i => i.label + " " + i.value).join("  ·  ") },
    )))
  },
  ..facts.map(f => {
    block(below: sp(4pt), lbl(f.label))
    text(weight: 500, f.value)
  }),
)

#v(sp(12pt))

#items-table(
  label: lbl,
  header-rule: 0.5pt + ink,
  top-rule: 0.5pt + ink,
  row-lines: "hairline",
  bottom-rule: 0.5pt + ink,
  inset-y: 3.6pt,
  name-weight: 500,
  group-title: t => text(weight: 600, t),
)

#v(sp(8pt))

// Totals: compact, right-aligned, with amount in words to the left.
#grid(
  columns: (1fr, 42%),
  column-gutter: 24pt,
  if d.amount_in_words != none {
    block(below: sp(3pt), lbl(labels.amount_in_words))
    text(size: small, style: "italic", d.amount_in_words)
  },
  block(breakable: false, {
    for t in d.totals {
      let strong = t.role == "total" or t.role == "balance"
      if t.role == "total" { v(sp(3pt)); rule(); v(sp(4pt)) }
      block(below: sp(3pt), grid(
        columns: (1fr, auto),
        column-gutter: 12pt,
        text(
          size: if strong { size + 1.5pt } else { size },
          weight: if strong { 600 } else { 400 },
          fill: if strong { ink } else { muted },
          {
            t.label
            let detail = t.at("detail", default: none)
            if detail != none { h(3pt); text(size: small, fill: subtle, detail) }
          },
        ),
        text(font: font("figures"), size: if strong { size + 1.5pt } else { size }, weight: if strong { 600 } else { 400 }, t.value),
      ))
    }
    if d.tax_note != none { text(size: small, fill: subtle, d.tax_note) }
  }),
)

// Closing: payment, notes and terms side by side; signature at the right.
#let cols = ()
#if d.payment != none {
  cols.push({
    block(below: sp(4pt), lbl(labels.payment))
    grid(
      columns: if d.payment.qr != none { (1fr, auto) } else { (1fr,) },
      column-gutter: 8pt,
      text(size: small, lines(d.payment.details.map(x => [#text(fill: subtle, x.label) #x.value]))),
      ..if d.payment.qr != none { (image(job + d.payment.qr.file, width: 15mm),) } else { () },
    )
  })
}
#if present(d.notes) { cols.push({ block(below: sp(4pt), lbl(labels.notes)); text(size: small, fill: muted, para(d.notes)) }) }
#if present(d.terms) { cols.push({ block(below: sp(4pt), lbl(labels.terms)); text(size: small, fill: muted, para(d.terms)) }) }

#if cols.len() > 0 {
  v(sp(14pt))
  rule(color: hairline)
  v(sp(8pt))
  block(breakable: false, grid(columns: cols.map(_ => 1fr), column-gutter: 16pt, ..cols))
}

#if d.signature != none {
  v(sp(14pt))
  align(right, block(width: 48mm, breakable: false, {
    if d.seller.name != none { text(size: small, fill: muted, [#labels.for #d.seller.name]) }
    v(sp(22pt))
    rule()
    v(sp(3pt))
    text(weight: 600, d.signature.name)
    if d.signature.title != none { linebreak(); text(size: small, fill: muted, d.signature.title) }
  }))
}
