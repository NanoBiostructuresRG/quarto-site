"""Regression tests on temporary metadata fixtures, not real articles."""
import contextlib
from io import StringIO
from pathlib import Path
import shutil
import tempfile
import unittest

import validate


class EditorialContract(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old = validate.ROOT, validate.POSTS
        validate.ROOT = Path(self.temp.name)
        validate.POSTS = validate.ROOT / "posts"
        (validate.ROOT / "assets").mkdir()
        shutil.copyfile(self.old[0] / "assets/editorial-taxonomy.json",
                        validate.ROOT / "assets/editorial-taxonomy.json")
        self.meta = dict(title="Fixture", description="Test", **{"publication-id":"SIP-000001"},
                         author={"name":"Example"}, lang="es", categories=["Essays"],
                         keywords=["ontology"], draft=True)

    def tearDown(self):
        validate.ROOT, validate.POSTS = self.old
        self.temp.cleanup()

    def write(self, subpath="drafts/fixture", **changes):
        path = validate.POSTS / subpath / "index.qmd"
        path.parent.mkdir(parents=True, exist_ok=True)
        (path.parent / "cover.webp").write_bytes(b"test file")
        path.write_text("---\n" + validate.yaml.safe_dump(self.meta | changes) + "---\n\n::: {.essay-reading}\n::: {.sip-metadata-head}\n:::\n:::\n", encoding="utf-8")

    def run_validator(self):
        with contextlib.redirect_stdout(StringIO()), contextlib.redirect_stderr(StringIO()):
            return validate.main()

    def test_planned_date_private(self):
        self.write(**{"planned-publication-date":"2026-12-25"})
        self.assertEqual(self.run_validator(), 0)

    def test_planned_date_not_publication_date(self):
        self.write("2026/fixture", draft=False, date="2026-12-25", image="cover.webp",
                   **{"image-alt":"Fixture", "planned-publication-date":"2026-12-25"})
        self.assertEqual(self.run_validator(), 1)

    def test_invalid_planned_date(self):
        self.write(**{"planned-publication-date":"2026-02-30"})
        self.assertEqual(self.run_validator(), 1)

    def test_bilingual_editorial_structure_required(self):
        self.write(**{"article-type":"editorial", "keywords":[],
                      "languages":["es","en"], "translated-title":"English fixture"})
        self.assertEqual(self.run_validator(), 1)
        path = validate.POSTS / "drafts/fixture/index.qmd"
        path.write_text(path.read_text(encoding="utf-8") +
            '\n:::: {.sip-translation lang="en"}\n\n'
            '## English fixture {#english-version .essay-section}\n\n'
            '\\[Originally written in Spanish.\\]\n\nEnglish body.\n\n::::\n', encoding="utf-8")
        self.assertEqual(self.run_validator(), 0)

    def test_editorial_draft(self):
        self.write(**{"article-type":"editorial", "keywords":[]})
        self.assertEqual(self.run_validator(), 0)

    def test_editorial_published_without_cover(self):
        self.write("2026/fixture", **{"article-type":"editorial", "keywords":[],
                   "draft":False, "date":"2026-12-25"})
        self.assertEqual(self.run_validator(), 0)

    def test_editorial_with_keywords_rejected(self):
        self.write(**{"article-type":"editorial"})
        self.assertEqual(self.run_validator(), 1)

    def test_editorial_wrong_section_rejected(self):
        self.write(**{"article-type":"editorial", "categories":["Features"], "keywords":[]})
        self.assertEqual(self.run_validator(), 1)

    def test_duplicate_doi(self):
        self.write(doi="10.5281/zenodo.1234567")
        self.write("drafts/other", doi="10.5281/zenodo.1234567",
                   **{"publication-id":"SIP-000002"})
        self.assertEqual(self.run_validator(), 1)

    def test_regular_published_without_cover_rejected(self):
        self.write("2026/fixture", draft=False, date="2026-12-25")
        self.assertEqual(self.run_validator(), 1)

    def test_valid_draft(self):
        self.write()
        self.assertEqual(self.run_validator(), 0)

    def test_duplicate_id(self):
        self.write()
        self.write("drafts/other")
        self.assertEqual(self.run_validator(), 1)

    def test_unknown_category(self):
        self.write(categories=["Perspective"])
        self.assertEqual(self.run_validator(), 1)

    def test_unknown_keyword(self):
        self.write(keywords=["invented"])
        self.assertEqual(self.run_validator(), 1)

    def test_dangling_relation(self):
        self.write(related=["SIP-000002"])
        self.assertEqual(self.run_validator(), 1)

    def test_multiple_sections(self):
        self.write(categories=["Essays","Features"])
        self.assertEqual(self.run_validator(), 1)

    def test_features(self):
        self.write(categories=["Features"])
        self.assertEqual(self.run_validator(), 0)

    def test_guides_software_topic(self):
        self.write(categories=["Guides"], keywords=["scientific-software"])
        self.assertEqual(self.run_validator(), 0)

    def test_software_not_genre(self):
        self.write(categories=["Software"], keywords=["scientific-software"])
        self.assertEqual(self.run_validator(), 1)

    def test_legacy_genre_rejected(self):
        self.write(categories=["Research"])
        self.assertEqual(self.run_validator(), 1)

    def test_valid_archive_metadata(self):
        self.write(doi="10.5281/zenodo.1234567", version=1,
                   citation={"type":"post-weblog", "container-title":"Science in Perspective"})
        self.assertEqual(self.run_validator(), 0)

    def test_doi_url_rejected(self):
        self.write(doi="https://doi.org/10.5281/zenodo.1234567")
        self.assertEqual(self.run_validator(), 1)

    def test_invalid_version(self):
        self.write(version=0)
        self.assertEqual(self.run_validator(), 1)

    def test_duplicate_doi_field(self):
        self.write(doi="10.5281/zenodo.1234567", citation={"doi":"10.5281/zenodo.1234567"})
        self.assertEqual(self.run_validator(), 1)

    def test_wrong_year(self):
        self.write("2027/fixture", draft=False, date="2026-12-22", image="cover.webp",
                   **{"image-alt": "Example"})
        self.assertEqual(self.run_validator(), 1)

    def test_published(self):
        self.write("2026/fixture", draft=False, date="2026-12-22", image="cover.webp",
                   **{"image-alt": "Example"})
        self.assertEqual(self.run_validator(), 0)

    def test_forbidden_media(self):
        self.write(image="../outside.webp", **{"image-alt":"Example"})
        self.assertEqual(self.run_validator(), 1)

    def test_date_on_draft(self):
        self.write(date="2026-12-22")
        self.assertEqual(self.run_validator(), 1)

    def test_published_draft_reference(self):
        self.write()
        self.write("2026/other", **{"publication-id":"SIP-000002", "draft":False,
            "date":"2026-12-22", "image":"cover.webp", "image-alt":"Example", "related":["SIP-000001"]})
        self.assertEqual(self.run_validator(), 1)

    def test_same_language_translation(self):
        self.write()
        self.write("drafts/other", **{"publication-id":"SIP-000002","translation-of":"SIP-000001"})
        self.assertEqual(self.run_validator(), 1)


if __name__ == "__main__":
    unittest.main()
