// SIP PDF Standard 1.0.3 — reference: approved r8. Never redesign per article.
#let sip-meta = json("sip-meta.json")
#let carbon = rgb("#1E2023")
#let slate = rgb("#4A5058")
#let mint = rgb("#5EE6A8")
#let green = rgb("#25764E")
#let rule = rgb("#D5D9D7")
#let url = "https://scienceinperspective.org"
#let license-url = "https://creativecommons.org/licenses/by-sa/4.0/"
#let spanish = sip-meta.lang == "es"
#let tr(es, en) = if spanish { es } else { en }
#let rule-line(color: rule, weight: .6pt) = line(length: 100%, stroke: weight + color)
#let sip-article(doc) = {
  set document(title: sip-meta.title, author: sip-meta.authors.map(a => a.name), keywords: sip-meta.keywords)
  set text(font: "Manrope", size: 10.5pt, fill: carbon, lang: sip-meta.lang)
  set par(justify: false, leading: 7.2pt, spacing: if sip-meta.bilingual { 16.6pt } else { 14.7pt })
  show link: set text(fill: green)
  show raw: set text(font: "JetBrains Mono", size: 9pt)
  show heading: set text(weight: 600, size: 13.2pt, fill: carbon)
  show heading: set block(above: 13pt, below: 9pt, sticky: true)
  show <english-version>: set text(size: 20.5pt, weight: 600, fill: carbon)
  show <english-version>: it => block(sticky: true)[#v(9pt) #it]
  show figure.caption: set text(size: 9.5pt, fill: slate)
  show bibliography: set text(size: 10pt, fill: slate)
  show bibliography: set par(leading: 7.2pt, spacing: 10pt)
  set bibliography(style: "apa", title: tr("Referencias", "References"))
  set page(
    paper: "a4",
    margin: (left: 26mm, right: 26mm, top: 29.2mm, bottom: 25mm),
    header-ascent: 2mm,
    footer-descent: 10.9mm,
    header: context {
      set par(spacing: 0pt)
      set text(size: 8.5pt, weight: 500, fill: slate)
      if counter(page).get().first() == 1 {
        grid(columns: (1fr, auto), align: (left, right),
          [#text(weight: 600, size: 10pt, fill: carbon)[Science in Perspective]#h(2.3pt)#box(width: 3pt, height: 3pt, fill: mint)],
          text(size: 8.8pt, link(url, "scienceinperspective.org")))
      } else {
        grid(columns: (1fr, 1fr), align: (left, right), gutter: 10pt,
          sip-meta.running-author, sip-meta.short-title)
      }
      v(5pt)
      rule-line()
    },
    footer: context {
      set par(spacing: 0pt)
      rule-line(weight: .55pt)
      v(3pt)
      grid(columns: (1fr, 2fr, 1fr), align: (left, center, right),
        text(font: "Limelight", size: 13.5pt, fill: carbon)[SP#h(1.2pt)#box(width: 3pt, height: 3pt, fill: mint)],
        if sip-meta.preview and counter(page).get().first() == 1 { text(size: 8.2pt, fill: slate, tr("Muestra no publicada", "Unpublished sample")) } else { [] },
        text(size: 9pt, weight: 600, fill: carbon, str(counter(page).get().first())))
    },
  )
  block(breakable: false, width: 100%)[
    #set par(spacing: 7.5pt)
    #text(size: 9pt, weight: 500, fill: green)[DOI: #if sip-meta.doi == "" { tr("pendiente", "pending") } else { link("https://doi.org/" + sip-meta.doi, sip-meta.doi) }]
    #v(12pt)
    #box(fill: mint, radius: 2pt, inset: (x: 6.5pt, y: 3pt), text(size: 8.5pt, weight: 600, sip-meta.genre))
    #v(11pt)
    #block[
      #set par(leading: 10.8pt)
      #text(size: 20.5pt, weight: 600, sip-meta.title)
    ]
    #v(9pt)
    #text(size: 10.5pt, weight: 600)[
      #for (i, a) in sip-meta.authors.enumerate() {
        if i > 0 { [, ] }
        a.name
        if a.orcid != "" {
          h(2pt)
          super(box(link("https://orcid.org/" + a.orcid, image("sip-orcid.svg", width: 8.8pt, alt: "ORCID " + a.orcid))))
        }
      }
    ]
    #v(if sip-meta.bilingual { 3pt } else { 2pt })
    #if sip-meta.genre == "EDITORIAL" {
      grid(columns: (1fr, auto), align: (left, right),
        text(size: 8.5pt, fill: slate)[#if sip-meta.planned-date { tr("Fecha de publicación prevista", "Planned publication date") } else { tr("Fecha de publicación", "Publication date") }: #if sip-meta.date == "" { tr("pendiente", "pending") } else { sip-meta.date }],
        text(size: 8.5pt, weight: 600, link(license-url, "CC BY-SA 4.0")))
    } else {
      text(size: 8.5pt, fill: slate)[#if sip-meta.planned-date { tr("Fecha de publicación prevista", "Planned publication date") } else { tr("Fecha de publicación", "Publication date") }: #if sip-meta.date == "" { tr("pendiente", "pending") } else { sip-meta.date }]
    }
    #v(5pt)
    #rule-line(color: slate)
    #if sip-meta.genre != "EDITORIAL" [
    #v(12pt)
    #context {
      let summary = [
        #text(weight: 600, size: 10pt)[#tr("Resumen", "Abstract")]
        #v(4pt)
        #set par(leading: 7pt, spacing: 0pt)
        #text(size: 10pt, sip-meta.abstract)
      ]
      let key-list = [
        #text(weight: 600, size: 10pt)[#tr("Palabras clave", "Keywords")]
        #v(4pt)
        #for k in sip-meta.keywords {
          block(below: 10pt)[#highlight(fill: mint, text(size: 9.6pt, k))]
        }
      ]
      let available = 158mm - 18pt
      let height = measure(summary, width: available * .75).height
      let min-height = measure(key-list, width: available * .25).height + 15pt
      assert(height >= min-height, message: "PDF: keywords and license do not fit beside the abstract; revise abstract or keywords.")
      let h = height
      grid(columns: (3fr, 1fr), column-gutter: 18pt,
        summary,
        block(height: h, width: 100%)[
          #key-list
          #place(bottom, text(size: 8.5pt, weight: 600, link(license-url, "CC BY-SA 4.0")))
        ]
      )
    }
    #v(10pt)
    #rule-line(color: slate)
    ]
  ]
  v(if sip-meta.bilingual { 11.5pt } else { 9pt })
  let citation-box = block(breakable: false, width: 100%, stroke: .6pt + slate, inset: 12pt)[
    #set text(size: 10pt)
    #text(weight: 600)[How to cite:] #h(3pt)
    #sip-meta.citation-authors
    #if sip-meta.date == "" { [ (#tr("sin fecha", "n.d.")). ] } else { [ (#sip-meta.date.slice(0, 4)). ] }
    #(sip-meta.title + if sip-meta.bilingual { " / " + sip-meta.translated-title } else { "" }). #emph[Science in Perspective], pp. 1–#context counter(page).final().first().
    #if sip-meta.doi != "" { link("https://doi.org/" + sip-meta.doi) } else { [#tr("DOI pendiente", "DOI pending").] }
  ]
  if sip-meta.genre == "EDITORIAL" {
    // Preserve emphasis despite Manrope's lack of an italic face.
    show emph: it => box(skew(ax: -12deg, it.body))
    // Keep the final two paragraphs (or the complete shorter body) and citation
    // together when they fit. Do not shrink text or change page geometry.
    context {
      let tail = doc
      let prefix = []
      if doc.has("children") {
        let breaks = doc.children.enumerate().filter(pair => pair.last().func() == parbreak)
        if breaks.len() >= 2 {
          let n = breaks.at(-2).first()
          prefix = doc.children.slice(0, n + 1).join()
          tail = doc.children.slice(n + 1).join()
        }
      }
      let ending = [#tail #v(if sip-meta.bilingual { 23pt } else { 19pt }) #citation-box]
      if measure(ending, width: 158mm).height <= 242.8mm {
        prefix
        block(breakable: false, width: 100%, ending)
      } else {
        doc
        v(if sip-meta.bilingual { 23pt } else { 19pt })
        citation-box
      }
    }
  } else {
    doc
    v(19pt)
    citation-box
  }
}
