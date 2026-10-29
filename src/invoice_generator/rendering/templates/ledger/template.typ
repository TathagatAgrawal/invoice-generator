// Ledger — classic formal letterhead. Centred masthead, double rule, fully ruled table.
#import "../lib/common.typ": *

#let lbl(body, fill: muted) = text(size: 7.25pt, fill: fill, weight: 500, tracking: 0.13em, upper(body))

#show: setup
#set text(size: body-size + 0.75pt)

#align(center, {
  if d.seller.logo != none { block(below: sp(10pt), logo()) }
  if d.seller.name != none {
    text(font: font("heading"), size: 18pt, weight: 500, tracking: 0.14em, upper(d.seller.name))
  }
  v(sp(6pt))
  set text(size: small-size + 0.5pt, fill: muted)
  set par(leading: 0.75em)
  let seller = d.seller
  if seller.address_lines.len() > 0 { block(below: sp(5pt), seller.address_lines.join(", ")) }
  if seller.contact_lines.len() > 0 { block(below: sp(5pt), seller.contact_lines.join("  ·  ")) }
  if seller.ids.len() > 0 { seller.ids.map(i => i.label + " " + i.value).join("  ·  ") }
})

#v(sp(14pt))
#line(length: 100%, stroke: 1.4pt + accent)
#v(2.2pt)
#line(length: 100%, stroke: 0.45pt + accent)
#v(sp(18pt))

#align(center, text(font: font("heading"), size: 14pt, weight: 600, tracking: 0.32em, fill: accent, upper(d.meta.title)))

#v(sp(22pt))

#grid(
  columns: (1fr, auto),
  column-gutter: 24pt,
  party-block(labels.bill_to, d.buyer, label: lbl, name-font: font("heading"), name-size: 12.5pt, name-weight: 600),
  fields-grid(d.fields, label: lbl, value-weight: 600, align-values: right),
)

#v(sp(22pt))

#items-table(
  label: lbl,
  header-ink: accent-strong,
  header-fill: accent-tint,
  row-lines: "grid",
  line-color: rgb("#C9C9C9"),
  name-weight: 600,
  index-fill: muted,
  group-title: t => text(font: font("heading"), style: "italic", size: body-size + 1.5pt, fill: accent, t),
  subtotal-label: "Sub-total",
)

#v(sp(14pt))

#summary(total-style: "double", label: lbl, total-size: 13pt)

#closing(label: lbl)

