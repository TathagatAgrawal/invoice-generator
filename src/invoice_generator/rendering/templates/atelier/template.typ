// Atelier — editorial boutique. Display serif, accent edge bar, headline amount, tinted totals.
#import "../lib/common.typ": *

#let lbl(body, fill: muted) = text(size: 7pt, fill: fill, weight: 500, tracking: 0.12em, upper(body))
#let serif(size, body, ..args) = text(font: font("heading"), size: size, ..args, body)

#show: setup.with(
  margin: if compact { (left: 24mm, right: 16mm, top: 16mm, bottom: 20mm) } else {
    (left: 30mm, right: 20mm, top: 20mm, bottom: 24mm)
  },
  background: context if here().page() == 1 {
    place(left + top, rect(width: 7mm, height: 100%, fill: accent))
  },
)

#grid(
  columns: (1fr, auto),
  column-gutter: 20pt,
  stack(
    spacing: sp(12pt),
    serif(46pt, d.meta.title, weight: 400, tracking: -0.01em),
    if d.meta.number != none { serif(14pt, "№ " + d.meta.number, style: "italic", fill: muted) },
  ),
  align(right + top, logo()),
)

#v(sp(32pt))

#grid(
  columns: (1fr, 1fr, auto),
  column-gutter: 22pt,
  party-block(labels.bill_to, d.buyer, label: lbl, name-font: font("heading"), name-size: 13pt, name-weight: 500),
  party-block(labels.from, d.seller, label: lbl, name-font: font("heading"), name-size: 13pt, name-weight: 500),
  fields-grid(d.fields.filter(f => f.value != d.meta.number), label: lbl, align-values: right),
)

#v(sp(30pt))

#items-table(
  label: lbl,
  header-ink: subtle,
  header-rule: 0.5pt + accent,
  row-lines: "hairline",
  name-weight: 500,
  group-title: t => serif(14pt, t, style: "italic", fill: accent),
  bottom-rule: 0.5pt + hairline,
)

#v(sp(22pt))

#grid(
  columns: (1fr, 52%),
  column-gutter: 28pt,
  {
    let h = d.headline_amount
    block(below: sp(6pt), lbl(h.label))
    serif(30pt, h.value, fill: accent, weight: 500)
    v(sp(4pt))
    serif(11pt, h.due, style: "italic", fill: muted)
    if d.amount_in_words != none {
      v(sp(14pt))
      words-block(label: lbl)
    }
  },
  block(fill: accent-tint, inset: (x: 14pt, y: 12pt), radius: 2pt, totals-block(
    total-style: "large",
    total-size: 15pt,
    rule-color: accent,
  )),
)

#closing(label: lbl, gap: 30pt)
