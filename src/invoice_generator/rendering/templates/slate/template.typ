// Slate — corporate. A full-bleed tinted side panel holds the sender and registration details;
// key dates sit in bordered cards and the items table runs the full page width below.
#import "../lib/common.typ": *

#let side-w = 56mm
#let lbl(body, fill: muted) = text(size: 7pt, fill: fill, weight: 600, tracking: 0.1em, upper(body))
#let side-lbl(body, fill: accent-strong) = lbl(body, fill: fill)
#let mx = page-margin.x
#let mt = page-margin.top

#show: setup

#let sidebar = {
  if d.seller.logo != none { block(below: sp(18pt), logo(max-w: side-w - 12mm)) }
  let s = d.seller
  block(below: sp(18pt), {
    block(below: sp(7pt), side-lbl(labels.from))
    if s.name != none { block(below: sp(4pt), text(weight: 600, size: body-size + 0.5pt, s.name)) }
    party-details(s, ids: false)
  })
  if s.ids.len() > 0 {
    block(below: sp(7pt), side-lbl("Registration"))
    stack(spacing: sp(8pt), ..s.ids.map(i => stack(
      spacing: 3pt,
      text(size: 6.75pt, fill: subtle, i.label),
      text(size: small-size, weight: 500, i.value),
    )))
  }
}

#let cards = {
  let h = d.headline_amount
  let card(title, value, emphasis: false) = block(
    width: 100%,
    fill: white,
    stroke: 0.6pt + hairline,
    radius: 2pt,
    inset: (x: 9pt, y: 8pt),
    stack(spacing: sp(6pt), lbl(title), text(
      size: if emphasis { 11.5pt } else { body-size + 0.5pt },
      weight: 600,
      fill: if emphasis { accent } else { ink },
      value,
    )),
  )
  grid(
    columns: (1fr, 1fr, 1.3fr),
    column-gutter: 8pt,
    card(labels.issue_date, if d.issue_date != none { d.issue_date } else { "—" }),
    card(labels.due_date, if d.due_date != none { d.due_date } else { h.due }),
    card(h.label, h.value, emphasis: true),
  )
}

#let header-main = {
  grid(
    columns: (1fr, auto),
    align: bottom,
    text(font: font("heading"), size: 22pt, weight: 600, tracking: 0.02em, upper(d.meta.title)),
    if d.meta.number != none { text(size: 10.5pt, fill: muted, d.meta.number) },
  )
  v(sp(22pt))
  grid(
    columns: (1fr, auto),
    column-gutter: 16pt,
    party-block(labels.bill_to, d.buyer, label: lbl),
    fields-grid(d.fields.filter(f => f.label == labels.reference), label: lbl, align-values: right),
  )
  v(sp(20pt))
  cards
}

// Bleed the panel to the top and left page edges; the grid row keeps both columns equal height.
#pad(left: -mx, top: -mt, grid(
  columns: (side-w + mx, 1fr),
  fill: (x, y) => if x == 0 { accent-tint },
  inset: (x, y) => if x == 0 { (left: mx, right: 8mm, top: mt, bottom: sp(20pt)) } else {
    (left: 9mm, top: mt, bottom: sp(20pt))
  },
  sidebar,
  header-main,
))

#v(sp(24pt))

#items-table(
  label: lbl,
  header-ink: accent-strong,
  header-rule: 1pt + accent,
  row-lines: "hairline",
  bottom-rule: 0.5pt + hairline,
  group-title: t => text(weight: 600, fill: accent-strong, t),
)

#v(sp(14pt))

#summary(total-style: "rule", label: lbl, total-size: 12pt)

#closing(label: lbl)
