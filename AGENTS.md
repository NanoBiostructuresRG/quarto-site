# Science in Perspective — editorial invariants
The editor-approved PDF visual reference is r8 (2026-12-25). The
implementation contract is _editorial/PDF-STANDARD.md, v1.0.3.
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
Editorial is a controlled article type under Essays, without abstract,
keywords or mandatory image. Do not infer or invent metadata or manuscript
content. Use the documented local Word intake and editorial workflow;
no AI, third-party API or public upload is required for production.
A bilingual Editorial is one record: Spanish original and English translation,
one DOI and one citation with both titles separated by " / ", original first.
Use sentence case for article titles and running titles in Spanish and English,
preserving proper names, acronyms and scientific nomenclature; never
automatically change capitalisation of an approved title. Apply this rule in
the QMD, web, PDF, citation and archival metadata. Planned publication date is a draft-only field;
never turn it into an actual publication date until explicitly approved.
