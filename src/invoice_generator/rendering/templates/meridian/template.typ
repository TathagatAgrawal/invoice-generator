// Meridian — Swiss minimal. Clean, confident, lots of white space.
#import "../lib/common.typ": *

#show: setup

#grid(
  columns: (1fr, auto),
  column-gutter: 24pt,
  {
    if d.seller.logo != none { block(below: sp(14pt), logo()) }
    party-block(none, d.seller, name-size: 11pt)
  },
  align(right, {
    text(font: font("heading"), size: 30pt, weight: 600, tracking: -0.025em, fill: accent, d.meta.title)
    if d.meta.number != none {
      v(sp(6pt))
      text(size: 10pt, fill: muted, font: font("figures"), d.meta.number)
    }
  }),
)

#v(sp(34pt))

#grid(
  columns: (1fr, auto),
  column-gutter: 24pt,
  party-block(labels.bill_to, d.buyer),
  fields-grid(d.fields.filter(f => f.value != d.meta.number), align-values: right),
)

#v(sp(30pt))

#items-table(row-lines: "hairline", header-rule: 0.7pt + ink, bottom-rule: 0.5pt + hairline)

#v(sp(14pt))

#summary(total-style: "rule")

#closing()
