"""Attach the exact official PDF to the website; never print HTML as PDF."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

from validate import ROOT, POSTS, ID, read_qmd, main as validate

RECEIPT = "article-pdf.json"
MARKER = re.compile(r'data-sip-pdf="true"(?:\s+(?:hidden(?:="[^"]*")?|href="\./(?:article|SIP-[0-9]{6})\.pdf"))*')
TEXT = {".qmd", ".md", ".bib", ".csl", ".svg", ".yml", ".yaml", ".json", ".csv", ".txt"}


def sha(path, normalize=False):
    raw = path.read_bytes()
    if normalize and path.suffix.lower() in TEXT:
        raw = raw.replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def pdf_name(meta):
    pid = meta.get("publication-id")
    if not isinstance(pid, str) or not ID.fullmatch(pid) or pid == "SIP-000000":
        raise ValueError("Invalid publication ID for PDF filename")
    return f"{pid}.pdf"


def inputs(article):
    name = pdf_name(read_qmd(article)[0])
    for p in sorted(article.parent.rglob("*")):
        rel = p.relative_to(article.parent)
        if (not p.is_file() or any(part.startswith(".") or part == "__pycache__" for part in rel.parts)
                or rel.as_posix() in {name, RECEIPT}):
            continue
        yield p


def fingerprint(article):
    return {p.relative_to(article.parent).as_posix(): sha(p, normalize=True) for p in inputs(article)}


def verify_final(article, meta):
    pdf = article.parent / pdf_name(meta)
    receipt = article.parent / RECEIPT
    if not pdf.is_file() or not receipt.is_file():
        raise ValueError(f"{article}: final PDF not attached; run pdf_web.py --attach-final after approval")
    record = json.loads(receipt.read_text(encoding="utf-8"))
    if (record.get("publication-id") != meta["publication-id"] or record.get("doi") != meta.get("doi")
            or record.get("pdf-sha256") != sha(pdf) or record.get("inputs") != fingerprint(article)):
        raise ValueError(f"{article}: final PDF does not match current source or receipt; regenerate and review")
    return pdf


def attach_final(article):
    # Renderer remains locked. Generate and validate the final PDF before copying it.
    from render_pdf import render
    article = article.resolve()
    if not article.is_relative_to(POSTS.resolve()) or article.name != "index.qmd":
        raise ValueError("Use an actual article index.qmd")
    if validate():
        raise ValueError("Resolve editorial validation errors")
    meta, _ = read_qmd(article)
    if meta.get("draft") is not False:
        raise ValueError("Cannot attach a draft as the final public PDF")
    before = fingerprint(article)
    pdf = render(article, final=True)
    if fingerprint(article) != before:
        raise ValueError("Article source changed during PDF composition")
    target = article.parent / pdf_name(meta)
    shutil.copyfile(pdf, target)
    (article.parent / RECEIPT).write_text(json.dumps({
        "publication-id": meta["publication-id"], "doi": meta["doi"],
        "pdf-sha256": sha(target), "inputs": before,
        "validation": "PDF/A-2u veraPDF PASS (required by final renderer)"
    }, indent=2) + "\n", encoding="utf-8")
    print(f"Final PDF candidate attached: {target}. Review before commit or deposition.")


def link_pdfs(output, private):
    count = 0
    for article in sorted(POSTS.glob("*/*/index.qmd")):
        rel = article.relative_to(ROOT)
        meta, _ = read_qmd(article)
        draft = meta.get("draft") is True
        if draft and not private:
            continue
        pid = meta["publication-id"]
        if not isinstance(pid, str) or not ID.fullmatch(pid) or pid == "SIP-000000":
            raise ValueError(f"Invalid publication ID in {article}")
        page = output / rel.with_suffix(".html")
        if not page.is_file():
            continue
        name = pdf_name(meta)
        dest = page.parent / name
        # Remove only obsolete generated website copies; never delete source assets.
        for old in [page.parent / "article.pdf", *page.parent.glob("SIP-*.pdf")]:
            if old != dest and (old.name == "article.pdf" or ID.fullmatch(old.stem)):
                old.unlink(missing_ok=True)
        if draft:
            source = ROOT / "_pdf" / f"{pid}-preview.pdf"
            # Never expose a missing/stale local proof or copy any private proof to public output.
            current = source.is_file() and source.stat().st_mtime_ns >= max(p.stat().st_mtime_ns for p in inputs(article))
            if not current:
                dest.unlink(missing_ok=True)
                source = None
        else:
            source = verify_final(article, meta)
        html = page.read_text(encoding="utf-8")
        html = MARKER.sub('data-sip-pdf="true" ' + (f'href="./{name}"' if source else "hidden"), html)
        if source:
            shutil.copyfile(source, dest)
            if sha(dest) != sha(source):
                raise ValueError(f"PDF copy failed verification: {dest}")
            count += 1
        page.write_text(html, encoding="utf-8")
    print(f"Official PDF links: {count} verified file(s) in {output.name}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--attach-final", required=True, type=Path)
    a = p.parse_args()
    try:
        attach_final(a.attach_final)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.exit(f"PDF ATTACHMENT BLOCKED: {exc}")
