// Heritage — an old-school commercial bill-head: cream stock inside a double-ruled frame,
// a letterpress masthead, italic labels and a ledger table whose money columns are ruled.
#import "../lib/common.typ": *

#let cream = rgb("#FBF7EE")
#let sepia = rgb("#2B241E")
#let lbl(body, fill: accent) = text(style: "italic", size: body-size + 0.5pt, fill: fill, body)
#let serif(size, body, ..args) = text(font: font("heading"), size: size, ..args, body)

#let diamond(size) = rotate(45deg, square(size: size, fill: accent))
#let ornament(width: 46%) = align(center, box(width: width, grid(
  columns: (1fr, auto, auto, auto, 1fr),
  column-gutter: 5pt,
  align: horizon,
  line(length: 100%, stroke: 0.5pt + accent),
  diamond(2.5pt), diamond(4.5pt), diamond(2.5pt),
  line(length: 100%, stroke: 0.5pt + accent),
)))
#let double-rule = {
  line(length: 100%, stroke: 1.6pt + accent)
  v(1.8pt)
  line(length: 100%, stroke: 0.5pt + accent)
}

#show: setup.with(
  margin: if compact { (x: 18mm, top: 17mm, bottom: 20mm) } else { (x: 22mm, top: 21mm, bottom: 24mm) },
  background: {
    place(top + left, rect(width: 100%, height: 100%, fill: cream))
    place(top + left, dx: 8mm, dy: 8mm, rect(width: 100% - 16mm, height: 100% - 16mm, stroke: 0.9pt + accent))
    place(top + left, dx: 9.6mm, dy: 9.6mm, rect(width: 100% - 19.2mm, height: 100% - 19.2mm, stroke: 0.35pt + accent))
  },
)
#set text(size: body-size + 0.75pt, fill: sepia)

// Masthead
#align(center, {
  if d.seller.logo != none { block(below: sp(10pt), logo()) }
  if d.seller.name != none { serif(21pt, upper(d.seller.name), weight: 500, tracking: 0.12em) }
  let s = d.seller
  set par(leading: 0.7em)
  if s.address_lines.len() > 0 { block(above: sp(7pt), text(style: "italic", s.address_lines.join(", "))) }
  if s.contact_lines.len() > 0 { block(above: sp(4pt), text(size: small-size + 0.5pt, s.contact_lines.join("  ·  "))) }
  if s.ids.len() > 0 {
    block(above: sp(4pt), text(size: 7.5pt, tracking: 0.1em, upper(s.ids.map(i => i.label + " " + i.value).join("   ·   "))))
  }
})

#v(sp(12pt))
#double-rule
#v(sp(16pt))

#align(center, {
  serif(28pt, d.meta.title, style: "italic", fill: accent)
  if d.meta.number != none {
    block(above: sp(6pt), text(size: 8.5pt, tracking: 0.22em, upper("No. " + d.meta.number)))
  }
})
#v(sp(10pt))
#ornament()
#v(sp(18pt))

#grid(
  columns: (1fr, auto),
  column-gutter: 28pt,
  block(breakable: false, {
    block(below: sp(6pt), lbl("Sold to"))
    if d.buyer.name != none { block(below: sp(4pt), serif(13pt, d.buyer.name, weight: 600)) }
    party-details(d.buyer, fill: sepia.lighten(25%))
  }),
  fields-grid(d.fields.filter(f => f.value != d.meta.number), label: lbl, value-weight: 500, align-values: right),
)

#v(sp(20pt))

#items-table(
  label: lbl,
  header-ink: accent,
  row-lines: "ledger",
  line-color: accent.transparentize(45%),
  top-rule: 1.2pt + accent,
  header-rule: 0.5pt + accent,
  bottom-rule: 1.2pt + accent,
  edge-inset: 4pt,
  index-fill: sepia.lighten(35%),
  name-weight: 500,
  group-title: t => serif(body-size + 2pt, t, style: "italic", weight: 600, fill: accent),
)

#v(sp(14pt))

#summary(total-style: "double", label: lbl, total-size: 13.5pt)

#closing(label: lbl)

#v(sp(14pt))
#align(center, text(style: "italic", size: small-size, fill: sepia.lighten(30%), "E. & O. E."))
