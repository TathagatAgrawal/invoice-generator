// Grid — technical. Ruled header grid, monospaced figures and labels, zero-padded indices.
#import "../lib/common.typ": *

#let mono = font("figures")
#let lbl(body, fill: accent) = text(font: mono, size: 7pt, fill: fill, weight: 500, tracking: 0.04em, upper(body))
#let comment(body, fill: accent) = text(font: mono, size: 7.5pt, fill: fill, "// " + lower(body))
#let pad2(i) = if i.len() < 2 { "0" + i } else { i }

#show: setup

#grid(
  columns: (1fr, auto),
  align: horizon,
  if d.seller.name != none { text(font: mono, size: 11pt, weight: 500, tracking: 0.04em, upper(d.seller.name)) },
  logo(max-h: logo-max-h * 0.85),
)

#v(sp(16pt))

#let cell(title, body) = stack(spacing: sp(7pt), lbl(title), body)
#let h = d.headline_amount
#table(
  columns: (1fr, 1fr, 1fr),
  stroke: 0.6pt + rgb("#CFCFCF"),
  inset: (x: 10pt, y: sp(10pt)),
  cell(d.meta.title, text(font: mono, size: 11pt, weight: 500, if d.meta.number != none { d.meta.number } else { "—" })),
  cell(labels.issue_date, text(font: mono, if d.issue_date != none { d.issue_date } else { "—" })),
  cell(labels.due_date, text(font: mono, if d.due_date != none { d.due_date } else { h.due })),
  cell(labels.from, party-block(none, d.seller, name-size: body-size)),
  cell(labels.bill_to, party-block(none, d.buyer, name-size: body-size)),
  cell(h.label, {
    text(font: mono, size: 15pt, weight: 600, fill: accent, h.value)
    let reference = d.fields.filter(f => f.label == labels.reference)
    if reference.len() > 0 {
      v(sp(14pt))
      lbl(reference.first().label, fill: subtle)
      linebreak()
      text(font: mono, reference.first().value)
    }
  }),
)

#v(sp(26pt))

#items-table(
  label: (body, fill: muted) => text(font: mono, size: 7pt, fill: fill, tracking: 0.04em, upper(body)),
  header-ink: subtle,
  header-rule: 0.6pt + ink,
  row-lines: "hairline",
  index-fmt: pad2,
  index-fill: accent,
  name-weight: 500,
  group-title: t => comment(t, fill: ink),
  bottom-rule: 0.6pt + ink,
)

#v(sp(14pt))

#summary(total-style: "rule", label: comment, total-font: mono, total-size: 12pt, rule-color: ink)

#closing(label: comment)
