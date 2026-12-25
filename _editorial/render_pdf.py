"""Isolated, local PDF composition. No Git, Zenodo, or website mutations."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import yaml
from article_type import resolve_type, check_language_package
from validate import read_qmd, author_ok, iso_date
import fitz
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "_pdf"
VERSION = "1.0.3"
QUARTO = "1.11.9"
TYPST = "0.15.1"
GENRES = {"Essays": "ESSAY", "Features": "FEATURE", "Guides": "GUIDE"}


def fail(message: str):
    raise ValueError(message)


def require_string(value, field):
    if not isinstance(value, str) or not value.strip():
        fail(f"Missing nonempty {field}")
    return value.strip()


def digest(path):
    data = path.read_bytes()
    if path.suffix.lower() in {".py", ".typ", ".lua", ".yml", ".txt", ".svg", ".md", ".qmd", ".json", ".bib"}:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def check_style():
    manifest = json.loads((ROOT / "_editorial/pdf-style-lock.json").read_text(encoding="utf-8"))
    if manifest["version"] != VERSION:
        fail("Unexpected style lock version")
    for relative, expected in manifest["sha256"].items():
        if digest(ROOT / relative) != expected:
            fail(f"Approved PDF style changed: {relative}. Do not update the lock without editorial approval.")


def command(cmd, *, cwd=None, env=None):
    result = subprocess.run(cmd, cwd=cwd, env=env, text=True, encoding="utf-8",
                            errors="replace", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        fail(f"Command failed: {' '.join(map(str, cmd))}\n{result.stdout}")
    return result.stdout


def local_path(folder, value, label):
    target = (folder / require_string(value, label)).resolve()
    if not target.is_relative_to(folder.resolve()) or not target.is_file():
        fail(f"{label} must be an existing article-local file: {value}")
    return value


def metadata(source, fixture=False, final=False):
    text = source.read_text(encoding="utf-8-sig")
    match = re.match(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", text, re.S)
    if not match:
        fail("Expected a YAML front matter and article body")
    m, _ = read_qmd(source)
    body = match.group(2)
    # Known website-only shell/script and HTML comments are discarded by filter.
    # Fail closed on legacy raw HTML or raw format blocks instead of losing text.
    scan = re.sub(r'<!--.*?-->', '', body, flags=re.S)
    scan = re.sub(r'(?m)^\s*```\{=html\}\s*\n<script defer src="\.\./\.\./\.\./assets/scripts/sip-essays\.js"></script>\s*\n```\s*$', '', scan)
    if re.search(r'(?m)^\s*(?:```|~~~)\{=|<\/?[A-Za-z][\w:-]*(?:\s|/?>)', scan):
        fail("Unsupported raw HTML/format markup. Convert it to native Quarto, including figures and references; nothing was rendered.")
    if re.search(r'(?m)^\s*\{\{<', scan):
        fail("Shortcodes require an explicitly supported native equivalent for PDF.")
    pid = require_string(m.get("publication-id"), "publication-id")
    if not re.fullmatch(r"SIP-\d{6}", pid) or (pid == "SIP-000000" and not fixture):
        fail("Assign a real stable publication ID")
    lang = m.get("lang")
    if lang not in ("en", "es"):
        fail("lang must be en or es")
    categories = m.get("categories")
    if not isinstance(categories, list) or len(categories) != 1 or categories[0] not in GENRES:
        fail("Choose exactly one editorial article genre")
    title = require_string(m.get("title"), "title")
    kind = resolve_type(m)
    check_language_package(m, body)
    abstract = "" if kind == "editorial" else require_string(m.get("abstract"), "abstract (not description)")
    if "\n" in abstract:
        fail("Use a single plain-text abstract paragraph")
    author_list = m.get("author")
    if not isinstance(author_list, list) or not author_list:
        fail("Use a structured author list")
    if not author_ok(author_list):
        fail("Invalid author or ORCID")
    authors = []
    for a in author_list:
        if not isinstance(a, dict):
            fail("Each author requires a mapping")
        name = require_string(a.get("name"), "author.name")
        short = require_string(a.get("short-name"), "author.short-name (initials + full surname)")
        citation = require_string(a.get("citation-name"), "author.citation-name (surname, initials)")
        orcid = str(a.get("orcid") or "").strip()
        if orcid and not re.fullmatch(r"\d{4}-\d{4}-\d{4}-\d{3}[\dX]", orcid):
            fail("ORCID must be a bare identifier")
        authors.append({"name": name, "short-name": short, "citation-name": citation, "orcid": orcid})
    short_title = require_string(m.get("short-title"), "short-title")
    if len(short_title) > 45:
        fail("short-title exceeds 45 characters; provide an editorial abbreviation")
    running_author = authors[0]["short-name"] + (" et al." if len(authors) > 1 else "")
    if len(running_author) > 45:
        fail("Running author exceeds 45 characters; provide an approved short-name")
    taxonomy = json.loads((ROOT / "assets/editorial-taxonomy.json").read_text(encoding="utf-8"))["keywords"]
    keys = [] if kind == "editorial" else m.get("keywords")
    if kind != "editorial" and (not isinstance(keys, list) or not keys or any(k not in taxonomy for k in keys)):
        fail("Use controlled keyword IDs")
    doi = str(m.get("doi") or "").strip()
    if doi and not re.fullmatch(r"10\.\d{4,9}/\S+", doi):
        fail("DOI must be a bare DOI")
    actual = iso_date(m.get("date"))
    planned = iso_date(m.get("planned-publication-date"))
    if "planned-publication-date" in m and (m.get("draft") is not True or not planned):
        fail("Planned date belongs to private drafts only")
    if "date" in m and (not actual or m.get("draft") is True):
        fail("Actual publication date is permitted only for the release candidate")
    date = str(actual or planned or "")
    if final and (m.get("draft") is not False or not actual or not doi):
        fail("Final mode requires draft: false, actual date and reserved DOI; editorial approval remains external")
    if final and fixture:
        fail("The regression specimen is never a publication")
    # Only native content metadata is propagated; per-article format overrides
    # and execution are deliberately not accepted.
    keep = {"title", "author", "lang", "bibliography", "csl", "nocite", "crossref",
            "fig-cap", "tbl-cap", "reference-location", "citation-location"}
    qmeta = {k: v for k, v in m.items() if k in keep}
    for key in ("bibliography", "csl"):
        if key in qmeta:
            vals = qmeta[key] if isinstance(qmeta[key], list) else [qmeta[key]]
            for value in vals:
                local_path(source.parent, value, key)
    # The website essay template has a placeholder heading and empty refs div.
    # Typst produces its native bibliography heading itself; remove only that
    # exact empty placeholder, never manually written reference content.
    if qmeta.get("bibliography"):
        body = re.sub(r"(?m)^## [^\n]*\{#referencias \.essay-section \.reading-references\}\s*\n\s*::: \{#refs\}\s*\n:::\s*\n", "\n", body)
    qmeta["execute"] = {"enabled": False}
    qmeta["lang"] = lang
    sip = {"title": title, "translated-title": m.get("translated-title", ""), "short-title": short_title, "abstract": abstract, "authors": authors,
           "running-author": running_author, "citation-authors": "; ".join(a["citation-name"] for a in authors),
           "lang": lang, "keywords": [taxonomy[k][lang] for k in keys],
           "genre": kind.upper(), "date": date, "planned-date": planned is not None, "doi": doi, "preview": not final, "bilingual": m.get("languages") == ["es", "en"]}
    return qmeta, sip, body, pid


def validate_pdf(path, sip):
    """Structural preflight. This is not an independent PDF/A audit."""
    with fitz.open(path) as pdf:
        if len(pdf) == 0 or pdf.is_encrypted:
            fail("Invalid PDF")
        all_text = [page.get_text() for page in pdf]
        if "Science in Perspective" not in all_text[0] or "CC BY-SA 4.0" not in all_text[0]:
            fail("Front matter did not fit on page one")
        if sum(t.count("CC BY-SA 4.0") for t in all_text) != 1:
            fail("License must occur once on page one")
        if "How to cite:" not in all_text[-1] or f"pp. 1–{len(pdf)}." not in all_text[-1]:
            fail("Final citation box or page count is incorrect")
        if sip["genre"] == "EDITORIAL" and len(pdf) > 1:
            last_body = [line for block in pdf[-1].get_text("dict")["blocks"]
                         for line in block.get("lines", [])
                         if line["bbox"][1] > 85 and line["bbox"][3] < 765]
            citation_at = next((i for i, line in enumerate(last_body)
                                if any("How to cite:" in sp["text"] for sp in line["spans"])), None)
            if citation_at is None or citation_at < 2:
                fail("Editorial citation is isolated on the last page; review native text composition")
        if sip["date"] and sip["date"] not in all_text[0]:
            fail("Assigned date is missing on page one")
        if sip["date"]:
            citation = all_text[-1].split("How to cite:", 1)[1]
            if f"({sip['date'][:4]})" not in citation or f"({sip['date']})" in citation:
                fail("Publication citation must contain the assigned year only")
        if sip["bilingual"]:
            full = "\n".join(all_text)
            if full.count("[Originally written in Spanish.]") != 1 or full.count("How to cite:") != 1:
                fail("Bilingual Editorial requires both versions and a single citation")
            citation = " ".join(all_text[-1].split("How to cite:", 1)[1].split())
            paired_titles = f"{sip['title']} / {sip['translated-title']}."
            if " ".join(paired_titles.split()) not in citation:
                fail("Bilingual citation must include both approved titles, original first")
        expected_links = {"https://scienceinperspective.org",
                          "https://creativecommons.org/licenses/by-sa/4.0/"}
        expected_links.update("https://orcid.org/" + a["orcid"] for a in sip["authors"] if a["orcid"])
        if sip["doi"]:
            expected_links.add("https://doi.org/" + sip["doi"])
        actual_links = {link.get("uri") for link in pdf[0].get_links()}
        if not expected_links.issubset(actual_links):
            fail("Missing front-matter hyperlink")
        for n, page in enumerate(pdf, start=1):
            if abs(page.rect.width - 595.276) > .1 or abs(page.rect.height - 841.89) > .1:
                fail("Unexpected page dimension")
            if not re.search(r"(?m)^SP$[\s\S]*^" + str(n) + r"$", all_text[n-1]):
                fail(f"Missing page footer on page {n}")
            for b in page.get_text("dict")["blocks"]:
                for line in b.get("lines", []):
                    for span in line["spans"]:
                        x0, y0, x1, y1 = span["bbox"]
                        if x0 < 71 or x1 > 524 or y0 < 48 or y1 > 832:
                            fail(f"Text exceeds approved page bounds on page {n}: {span['text'][:60]}")
        xml = pdf.get_xml_metadata()
        if "<pdfaid:part>2</pdfaid:part>" not in xml or "<pdfaid:conformance>U</pdfaid:conformance>" not in xml:
            fail("Missing PDF/A-2u declaration")

def render(source: Path, *, fixture=False, final=False):
    check_style()
    source = source.resolve()
    if not source.is_relative_to(ROOT.resolve()) or source.suffix != ".qmd":
        fail("Choose a QMD within this project")
    if not fixture and not source.is_relative_to(ROOT / "posts"):
        fail("Choose an article under posts/")
    qmeta, sip, body, pid = metadata(source, fixture, final)
    quarto = os.environ.get("SIP_QUARTO", "quarto")
    if command([quarto, "--version"]).strip() != QUARTO:
        fail(f"PDF style v{VERSION} is pinned to Quarto {QUARTO}")
    if TYPST not in command([quarto, "typst", "--version"]):
        fail(f"PDF style v{VERSION} is pinned to Typst {TYPST}")
    with tempfile.TemporaryDirectory(prefix="sip-pdf-") as temp:
        stage = Path(temp) / "document"
        # Article-local assets only. Do not copy prior outputs, symlinks or project files.
        for path in source.parent.rglob("*"):
            if path.is_symlink():
                fail(f"Symlinks are not allowed in PDF staging: {path.name}")
        shutil.copytree(source.parent, stage, ignore=shutil.ignore_patterns(
            ".git", ".quarto", "_site", "_extensions", "_quarto*.yml", "__pycache__"))
        shutil.copytree(ROOT / "_extensions/sip", stage / "_extensions/sip")
        (stage / "index.qmd").write_text("---\n" + yaml.safe_dump(qmeta, allow_unicode=True, sort_keys=False)
                                        + "---\n" + body, encoding="utf-8")
        (stage / "sip-meta.json").write_text(json.dumps(sip, ensure_ascii=False), encoding="utf-8")
        icon = (ROOT / "assets/icons/brands/orcid.svg").read_text(encoding="utf-8")
        (stage / "sip-orcid.svg").write_text(icon.replace("<path ", '<path fill="#A6CE39" '), encoding="utf-8")
        fonts = Path(temp) / "fonts"
        fonts.mkdir()
        # Recreate precisely the weights used by the approved visual. Variable
        # font selection differs across engines, so use named static instances.
        base = ROOT / "assets/fonts/manrope/Manrope-VariableFont_wght.ttf"
        for weight in (400, 500, 600, 700):
            instantiateVariableFont(TTFont(base), {"wght": weight}, updateFontNames=True).save(fonts / f"Manrope-{weight}.ttf")
        for path in (ROOT / "assets/fonts/jetbrains-mono").glob("*.ttf"):
            shutil.copy2(path, fonts)
        shutil.copy2(ROOT / "assets/fonts/limelight/Limelight-Regular.ttf", fonts)
        env = os.environ.copy()
        env["TYPST_FONT_PATHS"] = str(fonts)
        log = command([quarto, "render", "index.qmd", "--to", "sip-typst", "--no-execute"], cwd=stage, env=env)
        # Compilation is not independent PDF/A certification. Final mode
        # requires veraPDF to be installed and successfully validate.
        if final and not re.search(r"\[verapdf\]: Validating .*? against PDF/(?:A-)?2U\.\.\.\s*PASSED", log, re.I):
            fail("Final archive blocked: independent PDF/A validation required. Install via quarto install verapdf.")
        if not (stage / "index.pdf").is_file():
            fail("PDF not generated")
        validate_pdf(stage / "index.pdf", sip)
        OUT.mkdir(exist_ok=True)
        dest = OUT / (f"{pid}-{'bilingual' if sip['bilingual'] else 'editorial'}-fixture.pdf" if fixture and sip["genre"] == "EDITORIAL" else f"{pid}-{'final' if final else 'preview'}.pdf")
        shutil.copy2(stage / "index.pdf", dest)
        (OUT / (dest.stem + ".log")).write_text(log, encoding="utf-8")
        print(f"Generated: {dest}")
        return dest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("article", nargs="?", type=Path)
    parser.add_argument("--fixture", action="store_true", help="Render the non-publishable regression specimen")
    parser.add_argument("--final", action="store_true", help="Require assigned date and DOI and independent PDF/A validation")
    a = parser.parse_args()
    if a.fixture == (a.article is not None):
        parser.error("Pass exactly one article path or --fixture")
    try:
        render(ROOT / "_editorial/pdf-tests/index.qmd" if a.fixture else a.article, fixture=a.fixture, final=a.final)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"PDF BLOCKED: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
