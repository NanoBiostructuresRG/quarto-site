# Science in Perspective — Metadata contract

The single authoritative source after intake is the YAML header of
`posts/<state>/<slug>/index.qmd`. Word is the original submission,
not a publication database. The separate intake YAML records the editor's
choices at conversion; it is not a second live metadata source.

| Field | Meaning and rule |
|---|---|
| publication-id | Permanent, unique SIP-######, never SIP-000000 (reserved fixture). Assign by checking all local drafts and published articles. IDs follow intended first publication order; an explicit, audited correction is allowed only for never-published private drafts before deposition. Never renumber or recycle a published ID. |
| title | Approved exact title in sentence case (Spanish or English), preserving proper names, acronyms, scientific nomenclature, accents and punctuation. |
| description | Approved short listing description; not an abstract. |
| short-title | Approved running title in sentence case (maximum 45 characters for PDF). |
| author | Ordered list; each name as published, short-name for running header, citation-name in surname/initials form and bare ORCID if supplied. Verify ORCID checksum and identity separately. |
| lang | en or es, the original language. |
| languages | Optional [es, en] for the single bilingual Editorial package (Spanish original, English translation). |
| translated-title | Approved English title in sentence case matching the native English section heading, required with languages. The top-level title remains the original title. The citation joins both exact titles with " / ", original first. One publication ID and DOI. |
| categories | Exactly one of Essays, Features, Guides. |
| article-type | essay under Essays, feature under Features, guide under Guides; **editorial under Essays**. No Editorials section. Legacy documents infer the default type from category. |
| abstract | Human-approved paragraph, required for normal PDF articles; omitted for Editorial. |
| keywords | Controlled IDs from assets/editorial-taxonomy.json; up to three for Essays. Omitted for Editorial. |
| license | CC-BY-SA-4.0; inherited default for legacy articles. |
| doi | Bare, unique DOI, only when genuinely reserved or registered; no URL or invented value. |
| version | Positive integer when an actual archival version has been assigned. |
| image / image-alt | Local cover and meaningful alt text; mandatory for published articles except Editorial. Optional image-dark. |
| bibliography | Reviewed local BibTeX when native citations are present. No invented references. |
| draft | true for private intake; false only at approved release. |
| planned-publication-date | Optional private draft scheduling date (ISO YYYY-MM-DD); shown as planned in proof and citation, never an actual publication date. Remove at release. |
| date | Actual first publication date (ISO YYYY-MM-DD), not a default or intake date. Must match year directory. Omitted in draft. |
| date-modified | Actual modification date on later revisions; not before first publication. |
| related / translation-of | Stable existing IDs; separate ID only for a translation published as a separate article. Do not use translation-of for the bilingual package. |
| citation | Optional genuine bibliographic fields; use the top-level DOI. Do not invent volume, issue or ISSN. |

Title capitalisation is an editorial review criterion, not an automatic
case conversion: preserve language-specific grammar, proper names,
acronyms and scientific nomenclature. The exact approved titles propagate
to HTML, PDF, the recommended citation and archival metadata.

For intake, supply only the explicit content metadata in the accepted fields
above; `draft: true`, layout options and execution disablement are generated
by the importer. Supply cover and bibliography via the command options.
Use `_editorial/archive_metadata.py` after approval to derive the Zenodo
human-transfer checklist from this same QMD. It is not an API request.
