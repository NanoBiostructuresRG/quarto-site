"""Regression for website copy, stale drafts and final attachment checks."""
from pathlib import Path
import tempfile
import unittest
import json
from unittest.mock import patch
import os

import pdf_web as w


class WebPDF(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.posts = self.root / "posts"
        self.article = self.posts / "drafts/editorial-fixture/index.qmd"
        self.article.parent.mkdir(parents=True)
        self.article.write_text("---\npublication-id: SIP-999999\ndraft: true\n---\nBody\n", encoding="utf-8")
        self.output = self.root / "_site-editorial"
        self.page = self.output / self.article.relative_to(self.root).with_suffix(".html")
        self.page.parent.mkdir(parents=True)
        self.page.write_text('<a id="article-pdf" data-sip-pdf="true" hidden>PDF</a>', encoding="utf-8")
        self.proof = self.root / "_pdf/SIP-999999-preview.pdf"
        self.proof.parent.mkdir()
        # Synthetic byte fixture tests exact copying, not PDF conformance.
        self.proof.write_bytes(b"synthetic PDF bytes")
        self.mock = patch.multiple(w, ROOT=self.root, POSTS=self.posts)
        self.mock.start()

    def tearDown(self):
        self.mock.stop()
        self.temp.cleanup()

    def test_private_copy_and_stale_removal(self):
        (self.page.parent / "article.pdf").write_bytes(b"obsolete generated PDF")
        (self.page.parent / "SIP-000001.pdf").write_bytes(b"obsolete ID")
        w.link_pdfs(self.output, private=True)
        self.assertFalse((self.page.parent / "article.pdf").exists())
        self.assertFalse((self.page.parent / "SIP-000001.pdf").exists())
        w.link_pdfs(self.output, private=True)
        self.assertEqual(self.page.read_text().count('href="./SIP-999999.pdf"'), 1)
        attached = self.page.parent / "SIP-999999.pdf"
        self.assertEqual(attached.read_bytes(), self.proof.read_bytes())
        self.assertIn('href="./SIP-999999.pdf"', self.page.read_text())
        newer = self.proof.stat().st_mtime_ns + 100_000_000
        os.utime(self.article, ns=(newer, newer))
        w.link_pdfs(self.output, private=True)
        self.assertFalse(attached.exists())
        self.assertNotIn('href="./SIP-999999.pdf"', self.page.read_text())

    def test_public_never_copies_draft(self):
        public = self.root / "_site"
        page = public / self.article.relative_to(self.root).with_suffix(".html")
        page.parent.mkdir(parents=True)
        page.write_text('<a data-sip-pdf="true" hidden>PDF</a>')
        w.link_pdfs(public, private=False)
        self.assertFalse((page.parent / "SIP-999999.pdf").exists())

    def test_public_final_copies_only_bound_attachment(self):
        article = self.posts / "2026/final-fixture/index.qmd"
        article.parent.mkdir(parents=True)
        article.write_text("---\npublication-id: SIP-999998\ndraft: false\ndoi: 10.0000/test\n---\nFinal body\n", encoding="utf-8")
        public = self.root / "_site"
        page = public / article.relative_to(self.root).with_suffix(".html")
        page.parent.mkdir(parents=True)
        page.write_text('<a data-sip-pdf="true" hidden>PDF</a>', encoding="utf-8")
        with self.assertRaises(ValueError):
            w.link_pdfs(public, private=False)
        pdf = article.parent / "SIP-999998.pdf"
        pdf.write_bytes(b"synthetic final bytes")
        (article.parent / "article-pdf.json").write_text(json.dumps({
            "publication-id": "SIP-999998", "doi": "10.0000/test", "pdf-sha256": w.sha(pdf),
            "inputs": w.fingerprint(article)}), encoding="utf-8")
        w.link_pdfs(public, private=False)
        self.assertEqual((page.parent / "SIP-999998.pdf").read_bytes(), pdf.read_bytes())
        self.assertIn('href="./SIP-999998.pdf"', page.read_text(encoding="utf-8"))

    def test_final_receipt_is_bound_to_input_and_pdf(self):
        meta = {"publication-id": "SIP-999999", "doi": "10.0000/test"}
        pdf = self.article.parent / "SIP-999999.pdf"
        pdf.write_bytes(b"synthetic final bytes")
        receipt = self.article.parent / "article-pdf.json"
        receipt.write_text(json.dumps({"publication-id": meta["publication-id"], "doi": meta["doi"],
            "pdf-sha256": w.sha(pdf), "inputs": w.fingerprint(self.article)}))
        self.assertEqual(w.verify_final(self.article, meta), pdf)
        self.article.write_text(self.article.read_text() + "Modified.", encoding="utf-8")
        with self.assertRaises(ValueError):
            w.verify_final(self.article, meta)


if __name__ == "__main__":
    unittest.main()
