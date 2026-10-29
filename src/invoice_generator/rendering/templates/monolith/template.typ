// Monolith — bold modern. Full-bleed accent band with the amount due front and centre.
#import "../lib/common.typ": *

#let on-band = accent-ink
#let lbl(body, fill: muted) = text(font: font("heading"), size: 7pt, fill: fill, weight: 500, tracking: 0.12em, upper(body))
#let mx = page-margin.x
#let mt = page-margin.top

#show: setup

#pad(x: -mx, top: -mt, block(width: 100%, fill: accent, inset: (x: mx, top: mt, bottom: sp(26pt)), {
  set text(fill: on-band)
  grid(
    columns: (1fr, auto),
    column-gutter: 20pt,
    {
      if d.seller.logo != none {
        let chip = opts.at("show_logo_chip", default: true)
        block(
          below: sp(10pt),
          fill: if chip { white } else { none },
          inset: if chip { 6pt } else { 0pt },
          radius: 3pt,
          logo(),
        )
      }
      if d.seller.name != none { text(font: font("heading"), size: 12pt, weight: 600, d.seller.name) }
    },
    align(right, {
      text(font: font("heading"), size: 26pt, weight: 700, tracking: 0.06em, upper(d.meta.title))
      if d.meta.number != none {
        v(sp(4pt))
        text(font: font("heading"), size: 11pt, d.meta.number)
      }
    }),
  )
  v(sp(30pt))
  let h = d.headline_amount
  let cell(title, value, size: 11pt) = stack(
    spacing: sp(7pt),
    text(font: font("heading"), size: 7pt, weight: 500, tracking: 0.12em, fill: on-band.transparentize(25%), upper(title)),
    text(font: font("heading"), size: size, weight: 600, value),
  )
  grid(
    columns: (1fr, auto, auto),
    column-gutter: 34pt,
    align: bottom,
    cell(h.label, h.value, size: 28pt),
    if d.due_date != none { cell(labels.due_date, d.due_date) } else { cell(labels.due_date, h.due) },
    if d.issue_date != none { cell(labels.issue_date, d.issue_date) },
  )
}))

#v(sp(26pt))

#grid(
  columns: (1fr, 1fr, auto),
  column-gutter: 24pt,
  party-block(labels.bill_to, d.buyer, label: lbl, name-font: font("heading")),
  party-block(labels.from, d.seller, label: lbl, name-font: font("heading")),
  fields-grid(d.fields.filter(f => f.label == labels.reference), label: lbl, align-values: right),
)

#v(sp(26pt))

#items-table(
  label: lbl,
  header-ink: ink,
  header-rule: 2pt + ink,
  row-lines: "zebra",
  edge-inset: 7pt,
  group-title: t => text(font: font("heading"), weight: 600, size: body-size + 1pt, t),
)

#v(sp(14pt))

#summary(total-style: "bar", label: lbl, total-size: 13pt)

#closing(label: lbl)
