"""Synthetic Word import regression; does not use a real manuscript."""
import contextlib
from io import StringIO
from pathlib import Path
import tempfile
import unittest
import zipfile
import shutil
import yaml

import import_docx as intake
import validate
import archive_metadata


class WordIntake(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.orig = (intake.ROOT, intake.POSTS, intake.INTAKE, validate.ROOT, validate.POSTS,
                     archive_metadata.ROOT, archive_metadata.POSTS)
        intake.ROOT = validate.ROOT = archive_metadata.ROOT = self.root
        intake.POSTS = validate.POSTS = archive_metadata.POSTS = self.root / "posts"
        intake.INTAKE = self.root / "_intake"
        (self.root / "assets").mkdir()
        shutil.copyfile(self.orig[0] / "assets/editorial-taxonomy.json", self.root / "assets/editorial-taxonomy.json")
        self.word = self.root / "sample.docx"
        intake.pandoc(["--from=markdown", "--to=docx", "-o", str(self.word)],
                      "Title\n\nAuthor\n\nA **strong** and *italic* paragraph.\n\nSignature.")
        self.meta = self.root / "meta.yml"
        self.meta.write_text(yaml.safe_dump({
            "publication-id": "SIP-000099", "title":"Title", "description":"Fixture",
            "short-title":"Title", "author":[{"name":"Example Author","short-name":"E. Author",
            "citation-name":"Author, E."}], "lang":"en", "categories":["Essays"],
            "article-type":"editorial"}), encoding="utf-8")

    def tearDown(self):
        (intake.ROOT, intake.POSTS, intake.INTAKE, validate.ROOT, validate.POSTS,
         archive_metadata.ROOT, archive_metadata.POSTS) = self.orig
        self.temp.cleanup()

    def import_one(self, start=3):
        with contextlib.redirect_stdout(StringIO()):
            return intake.import_word(self.word, self.meta, "fixture", start)

    def test_preserve_body_and_metadata(self):
        qmd = self.import_one()
        meta, body = validate.read_qmd(qmd)
        self.assertTrue(meta["draft"])
        self.assertNotIn("date", meta)
        self.assertIn("**strong**", body)
        self.assertIn("*italic*", body)
        self.assertIn("Signature.", body)
        self.assertEqual(intake.sha(self.word), intake.sha(intake.INTAKE / "SIP-000099/source.docx"))
        self.assertFalse((qmd.parent / "source.docx").exists())
        with contextlib.redirect_stdout(StringIO()):
            transfer = archive_metadata.archive_metadata(qmd)
        self.assertEqual(transfer["article-type"], "editorial")
        self.assertIsNone(transfer["doi"])
        self.assertIsNone(transfer["publication-date"])
        self.assertIsNone(transfer["canonical-url"])
        with self.assertRaises(ValueError):
            self.import_one()

    def test_invalid_boundary(self):
        with self.assertRaises(ValueError):
            self.import_one(999)
        self.assertFalse((intake.POSTS / "drafts/fixture").exists())

    def test_tracked_changes_blocked(self):
        changed = self.root / "changed.docx"
        with zipfile.ZipFile(self.word) as z, zipfile.ZipFile(changed, "w") as out:
            for name in z.namelist():
                data = z.read(name)
                if name == "word/document.xml":
                    data = data.replace(b"</w:body>", b'<w:ins w:id="99"><w:r><w:t>Revision</w:t></w:r></w:ins></w:body>')
                out.writestr(name, data)
        self.word = changed
        with self.assertRaisesRegex(ValueError, "unsupported Word structure"):
            self.import_one()


if __name__ == "__main__":
    unittest.main()
