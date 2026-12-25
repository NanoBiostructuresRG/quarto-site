# Local editorial production — Word → QMD → HTML/PDF → Zenodo

The editor owns all intellectual and publication decisions. No AI service,
account tokens, external converter, automatic DOI deposit, Git push or public
release is required by these commands. The production scripts are in Git;
unpublished Word/QMD and archive candidates are deliberately ignored. Back
up the private manuscript archive independently.

## 1. Human review and intake

Receive DOCX. Keep its original unchanged. Resolve tracked revisions,
comments, Word reference-manager fields, embedded objects and unusual
structures before import. Approve the author, title, type, description,
language, running title, citation name, ORCID, and applicable keywords and
abstract. Reserve a DOI in the intended Zenodo community's draft; do not
publish until the content is final. Assign the next unused SIP ID locally.
Never reuse an ID already assigned to a different draft.

On Windows, from the repository root (Quarto 1.11.9; existing SIP PDF Python
environment):

```powershell
$PY = "$HOME\.venvs\sip-pdf\Scripts\python.exe"
& $PY _editorial/import_docx.py "C:\path\submission.docx" --inspect
```

The preview lists numbered Pandoc top-level blocks. Check which first block
belongs to the article body: only the preceding, author-approved title/author
front matter may be excluded. Write a separate intake YAML from
`_editorial/templates/intake.yml`; see METADATA.md. Do not add guessed
abstracts, keywords or references. If all blocks belong to the body, use 1.
For an approved conversion beginning at block 4:

```powershell
& $PY _editorial/import_docx.py "C:\path\submission.docx" --metadata "C:\path\intake.yml" --slug stable-slug --body-start 4
```

Optional flags: `--bibliography "C:\path\references.bib"`, `--cover
"C:\path\cover.webp" --cover-alt "Approved alternative text"`.
Pandoc imports native supported Word elements and extracts embedded media.
It checks the Markdown round trip against the actual selected Pandoc AST.
This does not prove Word's full visual fidelity: complex conversions and
unsupported fields, objects or structural changes stop, rather than quietly
discarding content. Author-approved manual native QMD conversion is the
fallback. Review headings, citations, equations, figures, tables and semantic
emphasis against Word. Do not assume automatic bibliography normalization.

The result is a private `posts/drafts/stable-slug/index.qmd`. The incoming
Word file, original metadata input and audit with checksums and excluded
blocks live under `_intake/SIP-######/`. No overwrite. The QMD is now the
editing source; preserve the Word copy and record all subsequent editorial
changes. Back up both locations, not only Git.

## 2. Private production proof

After each saved content correction, close the old proof and stop any
previous preview server. One command validates, regenerates the frozen PDF
and serves the private web proof:

```powershell
& $PY _editorial/preview_article.py posts/drafts/stable-slug/index.qmd --serve
```

Without `--serve`, it renders both outputs and exits. The individual
commands remain available for troubleshooting.

```powershell
& $PY _editorial/validate.py
& $PY _editorial/render_pdf.py posts/drafts/stable-slug/index.qmd
& $PY _editorial/archive_metadata.py posts/drafts/stable-slug/index.qmd
quarto render --profile editorial
quarto preview --profile editorial --render all
```

The draft Editorial appears first in the private Home and Essays lists; public
lists remain ordered by actual publication date, newest first.
The local PDF icon opens the exact generated proof as SIP-######.pdf, not native HTML printing.
If the PDF is missing or older than the article sources, the icon is hidden;
regenerate the proof, then refresh the editorial build.
The website is isolated in `_site-editorial/`, the unpublished proof and
log in `_pdf/`. The archive checklist is private
`_intake/SIP-######/archive-metadata.json`. The date remains pending unless the editor explicitly assigns a planned date.
Set `planned-publication-date: YYYY-MM-DD` only in a private draft.
The proof labels the full date planned; the provisional citation shows
only the year. It does not set the actual publication date.
The approved PDF standard is locked and regression-tested. Do not change type,
margins, colors, fonts, logo or geometry per article. Editorial has its
explicit no-abstract/no-keywords variant and no mandatory cover.
Visually review both outputs, validate text against Word and confirm all
metadata and hyperlinks. Stop the preview server before normal production.

### Bilingual Editorial (single document)

Keep the original Spanish body and add the approved English version below it
using these metadata fields: `lang: es`, `languages: [es, en]`,
`translated-title: Approved English title`. After the Spanish signature,
inside the reading body, add the native fenced block:

```markdown
:::: {.sip-translation lang="en"}

## Approved English title {#english-version .essay-section}

\[Originally written in Spanish.\]

Approved English translation.

::::
```

Both languages share the original publication ID, DOI, actual publication
date, license, PDF and citation. Do not create a second draft or DOI.
Use sentence case consistently in both languages, preserving proper names,
acronyms and scientific nomenclature. The recommended citation includes
the exact original title, " / ", and the exact translated title, with
the publication year only. Review title capitalisation before release;
do not apply an automatic case conversion.
Translation review remains human; the local script never translates content.
The archive checklist records both languages and the translated title.

## 3. Release candidate — only after editor approval

Choose the actual publication date. Remove `planned-publication-date`.
Move the approved article directory
into `posts/YYYY/stable-slug/` (the year matches date); set `draft: false`
and `date: YYYY-MM-DD`, confirm the reserved DOI, and assign version 1 if
it will be the first archive version. Keep the same ID and slug. Do not
commit or push yet. Use the actual path in these commands:

```powershell
& $PY _editorial/validate.py
& $PY _editorial/test_pdf.py
& $PY _editorial/pdf_web.py --attach-final posts/YYYY/stable-slug/index.qmd
& $PY _editorial/archive_metadata.py posts/YYYY/stable-slug/index.qmd
quarto render
```

Final PDF production is blocked without independent veraPDF PDF/A-2u PASS;
install via `quarto install verapdf` if needed. Close a previously open PDF
before regenerating on Windows. Verify the actual selected PDF visually.
The attach-final command calls the unchanged final renderer and copies the
validated output to the article as SIP-######.pdf (its publication ID) with article-pdf.json, a hash
receipt of PDF and its inputs. The public build refuses a missing or changed
attachment; recompose and re-review after any source change. Commit these
two final files with the approved article; the website and Zenodo must receive
the identical PDF. It does not commit, deposit or publish.
Record its SHA-256 via `Get-FileHash -Algorithm SHA256 _pdf/SIP-######-final.pdf`.
Verify metadata JSON, site output, RSS, title, authors, dates, DOI, license
and canonical URL. Review the site locally before making it public.

## 4. Manual deposition and release

In the existing Zenodo draft (the reserved DOI must match), select the
actual publication type, enter the verified metadata from the checklist
and correct license CC BY-SA 4.0 (not the default CC BY 4.0). Use Science
in Perspective as publication title where appropriate; no artificial issue,
volume or ISSN. Add the canonical website link as appropriate, upload only
the approved final PDF and agreed supplements, verify preview/community,
then explicitly publish to the community. Confirm DOI resolves and record
version. Do not create a second DOI for the same first version.

Coordinate the public website release with that same approved archive.
Selectively stage the approved article folder and any intentional production
changes; inspect the staged files, ensure no private Word/metadata/proof
enters Git, commit and publish using the established GitHub Pages workflow.
Check both URLs anonymously. Do not publish the `editorial` profile.
Any substantive post-publication file change requires an explicit revision
and archive version decision; do not overwrite an archived PDF.

## 5. Reproducibility / regression

```powershell
& $PY _editorial/test_validation.py
& $PY _editorial/test_import.py
& $PY _editorial/test_pdf_web.py
& $PY _editorial/test_pdf.py
```

The tests use synthetic material only. The original approved essay geometry
is unchanged. Test import, web validation and the PDF extension before
adopting any future code revision. Preserve the approved Git commit; a tag
or GitHub release is not required to produce articles.
