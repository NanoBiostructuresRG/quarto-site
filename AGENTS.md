# Science in Perspective — editorial invariants
The editor-approved PDF visual reference is r8 (2026-12-25). The
implementation contract is _editorial/PDF-STANDARD.md, v1.0.1.
The footer logo is SP in Limelight plus the baseline-aligned mint square;
never remove either part or substitute a color, font, or shape. When composing an
article use the existing _editorial/render_pdf.py and _extensions/sip/
format; do not recreate the layout or adjust typography per article.
Do not modify the format, style lock, fonts, regression specimen,
geometry baseline, test or PDF standard without the editor's explicit
authorization to change the standard. Never update the lock or golden
file merely to bypass a failure. Run python _editorial/test_pdf.py.
Do not silently remove manuscript material; block unsupported input and
request an editorially reviewed native conversion. Never invent DOI,
publication date, ORCID or citations. Never publish or upload a manuscript
without explicit approval. Keep private drafts and _pdf/ out of Git.
