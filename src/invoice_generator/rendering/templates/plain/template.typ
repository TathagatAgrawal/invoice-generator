// Plain — no colour, one type size, one column. Hierarchy comes only from weight, grey and space.
#import "../lib/common.typ": *

#let size = body-size
#let gap = sp(24pt)
#let quiet(body) = text(fill: muted, body)
#let row(start, end, weight: 400) = block(inset: (y: sp(2.5pt)), grid(
  columns: (1fr, auto),
  column-gutter: 18pt,
  align: (left + top, right + top),
  text(weight: weight, start),
  text(font: font("figures"), weight: weight, end),
))
#let rule = line(length: 100%, stroke: 0.5pt + ink)

#show: setup.with(
  header: context if here().page() > 1 {
    quiet([#d.meta.title #if d.meta.number != none { d.meta.number } — #labels.continued])
  },
  footer: page-footer(fill: muted, size: size),
)
#set text(size: size, fill: ink)
#set par(leading: 0.62em)

// Seller
#if d.seller.logo != none { block(below: sp(16pt), logo(max-h: logo-max-h * 0.8)) }
#block(breakable: false, {
  if d.seller.name != none { text(weight: 600, d.seller.name); linebreak() }
  party-details(d.seller, size: size)
})

#v(gap)

// Document
#block(breakable: false, {
  row(d.meta.title, if d.meta.number != none { d.meta.number } else { "" }, weight: 600)
  for f in d.fields.filter(f => f.value != d.meta.number) {
    row(quiet(f.label), f.value)
  }
})

#v(gap)

// Buyer
#block(breakable: false, {
  quiet(labels.bill_to)
  linebreak()
  if d.buyer.name != none { text(weight: 600, d.buyer.name); linebreak() }
  party-details(d.buyer, size: size)
})

#v(gap)

// Items
#rule
#for g in d.groups {
  if g.title != none {
    v(sp(14pt))
    text(weight: 600, g.title)
  }
  for r in g.rows {
    v(sp(9pt))
    block(breakable: false, {
      row(r.name, r.amount)
      let facts = ()
      if d.columns.quantity { facts.push(r.quantity + if r.unit != none { " " + r.unit } else { "" } + " × " + r.unit_price) }
      if d.columns.code and r.code != none { facts.push(r.code) }
      if r.discount != none { facts.push(labels.discount + " " + r.discount) }
      if opts.at("show_tax_column", default: false) and r.tax != none { facts.push(labels.tax + " " + r.tax) }
      let details = ()
      if r.description != none { details.push(para(r.description)) }
      if facts.len() > 0 { details.push(facts.join("  ·  ")) }
      if details.len() > 0 { block(above: sp(1pt), quiet(details.join(linebreak()))) }
    })
  }
  if g.subtotal != none {
    v(sp(10pt))
    row(quiet([#labels.subtotal #if g.title != none { "— " + g.title }]), g.subtotal)
  }
}
#v(sp(14pt))
#rule
#v(sp(10pt))

// Totals
#block(breakable: false, {
  for t in d.totals {
    let detail = t.at("detail", default: none)
    let label = if detail != none [#t.label #quiet(detail)] else { t.label }
    if t.role == "total" or t.role == "balance" {
      v(sp(8pt))
      row(t.label, t.value, weight: 600)
    } else {
      row(quiet(label), t.value)
    }
  }
  if d.tax_note != none { v(sp(6pt)); quiet(d.tax_note) }
  if d.amount_in_words != none { v(sp(8pt)); quiet(d.amount_in_words) }
})

// Payment, notes, terms and signature, one after another.
#if d.payment != none {
  v(gap)
  block(breakable: false, {
    quiet(labels.payment)
    for x in d.payment.details {
      linebreak()
      [#x.label #h(4pt) #x.value]
    }
    if d.payment.qr != none {
      v(sp(10pt))
      image(job + d.payment.qr.file, width: 20mm)
      v(sp(4pt))
      quiet(d.payment.qr.caption)
    }
  })
}

#for (title, body) in ((labels.notes, d.notes), (labels.terms, d.terms)) {
  if present(body) {
    v(gap)
    block(breakable: false, { quiet(title); linebreak(); para(body) })
  }
}

#if d.signature != none {
  v(gap)
  block(breakable: false, {
    if d.seller.name != none { quiet([#labels.for #d.seller.name]) }
    v(sp(30pt))
    block(width: 54mm, stroke: (top: 0.5pt + ink), inset: (top: 6pt), {
      text(weight: 600, d.signature.name)
      if d.signature.title != none { linebreak(); quiet(d.signature.title) }
    })
  })
}
