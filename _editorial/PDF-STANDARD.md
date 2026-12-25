# Science in Perspective — PDF editorial standard v1.0.1

Status: implementation candidate of the explicitly approved visual prototype r8.
Authority: Science-in-Perspective-PDF-Prototype-r8.pdf (2026-12-25), SHA-256
`b7c1744c128976b25706327e9edc591198514d88069e8053320ac16fb9d435fa`.
Keep the original approved PDF in the private editorial archive. The new
format translates that visual reference into flowing typography, rather
than preserving arbitrary page breaks or copying manuscript content.

## Addendum 1 (v1.0.1) — 2026-12-25

At the editor’s request, the approved r8 SP monogram is augmented by a mint
square. The square forms part of the logo on every page. No other visual
element, header, page geometry or manuscript content changes. The existing
text geometry baseline remains unchanged; regression additionally verifies
the square’s color, size and alignment on every page.

## Fixed visual contract

- A4 portrait; 26 mm left and right; body bottom 25 mm. White ground;
  Carbon #1E2023, slate #4A5058, mint #5EE6A8, accessible green #25764E,
  neutral line #D5D9D7. No decorative additions.
- Manrope body and heading typography, static instances 400/500/600/700
  from the checked-in variable font. JetBrains Mono for code; Limelight
  Regular 13.5 pt monogram SP (Carbon #1E2023) followed by a 3 pt
  square in mint #5EE6A8; 1.2 pt inline gap, square bottom aligned
  to the text baseline, no border or rounding. Fonts are local.
- First page: masthead 10 pt semibold, mint square, linked site URL 8.8 pt.
  Thin horizontal rule followed by linked DOI (or clear pending status).
  Mint genre marker ESSAY/FEATURE/GUIDE above the title only. Title
  20.5 pt semibold, no subtitle. Author 10.5 pt, vector superscript ORCID
  hyperlink, publication date underneath.
- Front matter: rules delimit summary; 3:1 columns with 18 pt gutter;
  abstract 10 pt, keywords 9.6 pt stacked with mint highlights; license
  CC BY-SA 4.0 a single linked label at the bottom of keyword column
  aligned to final abstract line. The abstract must have room for the
  keywords and license; otherwise composition stops for editorial revision.
- Body: 10.5 pt, left aligned, 14.7 pt approximate baseline spacing, clear
  paragraph intervals; section headings 13.2 pt semibold; captions
  9.5 pt slate. Native figures, tables, math, citations and bibliography.
- Interior header: first author's approved abbreviated name (et al. for
  additional authors), approved short title, 8.5 pt slate, thin line.
- All footers: the SP + mint square logotype on left, page number on right. First page of proofs
  only: unpublished status. SIP identifier is internal, not the logo.
- End: bordered 0.6 pt slate "How to cite:" box after references, with
  an actual page range, real author/date/title/DOI, no artificial volume
  or issue. Draft date/DOI are explicitly pending.
- Do not shrink fonts, omit content, or manually insert page breaks to make
  an unusually long title, summary, author list or figure fit. Review the
  manuscript and its structure instead.

## Rendering on Windows (PowerShell)

Run from the repository root. Uses Quarto 1.11.9, bundled Typst 0.15.1;
dependencies are pinned for this format.

```powershell
python -m pip install -r _editorial/pdf-requirements.txt
python _editorial/test_pdf.py
python _editorial/render_pdf.py posts/drafts/la-existencia-objetiva/index.qmd
```

The PDF and render log are local, in ignored `_pdf/`. The command
works with any native article under posts/, not just the first. It
builds in a temporary standalone project; nothing changes in the website
or article source. It disables code execution. Embedded code outputs
must be approved native figures/tables in the article. Local relative
resources only; the legacy HTML manuscript needs a checked conversion
to native Quarto before PDF production. Unsupported raw markup fails;
there is no silent omission.

In addition to existing editorial YAML supply `abstract` (not
`description`), `short-title`, and `author[].short-name`,
`author[].citation-name` (surname, initials). These are explicit
editorial metadata, not guessed by a model. The centralized taxonomy
provides keyword translations. For native references use BibTeX and
Quarto citations; the format uses APA author-date. For more than one
author, provide each author and ORCID independently.

## Preservation and editorial change control

The style is a versioned Quarto extension under `_extensions/sip/`.
The manifest `_editorial/pdf-style-lock.json` protects the style,
fonts, renderer and regression inputs. `test_pdf.py` compiles a
nonpublication specimen and compares page count, text and geometry
against the frozen regression baseline, with 0.35 pt tolerance.
It checks embedded fonts, citation, figure, table, page marks and links.
A design change requires explicit editor approval, a new standard version,
review of the visual specimen, and a new lock and regression baseline.
Do not regenerate the lock or golden file to silence a failed test.

The output targets PDF/A-2u and declares that standard in its metadata;
independent veraPDF validation must pass before final archive mode.
Install the independent validator with `quarto install verapdf`.
After editorial approval, reserve a real DOI in Zenodo, provide the
actual publication date and `draft: false` in the publication metadata,
then use `python _editorial/render_pdf.py posts/YYYY/slug/index.qmd --final`.
No upload, DOI reservation, Git operation or public release is performed
by this command. Review the PDF visually and editorially before any
archive deposit. The local technical specimen is never a publication.

## Scope of verification

The approved r8 is the visual authority; flowing Typst output can wrap
lines differently from ReportLab. The synthetic specimen is the
regression reference for this specific implementation, not a new
editorial design. Keep the fonts, PDF tools and versions preserved with
the tagged Git revision. The lock detects accidental changes; it is not
a security boundary against someone deliberately editing both code and lock.
