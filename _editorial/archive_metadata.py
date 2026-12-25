"""Produce the local human-transfer checklist for a Zenodo deposition."""
import argparse
import json
from pathlib import Path
import sys

from article_type import resolve_type, LICENSE
from validate import ROOT, POSTS, read_qmd, iso_date, main as validate


def archive_metadata(path):
    path = path.resolve()
    rel = path.relative_to(POSTS)
    if len(rel.parts) != 3 or rel.name != "index.qmd":
        raise ValueError("Use the actual article index.qmd")
    if validate():
        raise ValueError("Resolve editorial metadata errors first")
    meta, _ = read_qmd(path)
    kind = resolve_type(meta)
    authors = meta["author"]
    if not isinstance(authors, list):
        authors = [authors]
    taxonomy = json.loads((ROOT / "assets/editorial-taxonomy.json").read_text(encoding="utf-8"))["keywords"]
    published = iso_date(meta.get("date"))
    return {
        "purpose": "Human transfer only; not a Zenodo API payload",
        "status": "draft" if meta["draft"] else "archive-candidate",
        "publication-id": meta["publication-id"],
        "community": "science-in-perspective",
        "doi": meta.get("doi"),
        "title": meta["title"],
        "creators": [{"name": a["name"], **({"orcid": a["orcid"]} if a.get("orcid") else {})} for a in authors],
        "publication-date": published.isoformat() if published else None,
        "planned-publication-date": str(meta["planned-publication-date"]) if meta.get("planned-publication-date") else None,
        "languages": meta.get("languages", [meta["lang"]]),
        "translated-title": meta.get("translated-title"),
        "language": meta["lang"],
        "article-type": kind,
        "resource-type": "Select the factual Zenodo resource type manually",
        "description": meta.get("abstract") or meta["description"],
        "keywords": [taxonomy[k][meta["lang"]] for k in (meta.get("keywords") or [])],
        "license": LICENSE,
        "version": meta.get("version"),
        "publication-title": "Science in Perspective",
        "canonical-url": "https://scienceinperspective.org/posts/" + "/".join(rel.parts[:2]) + "/" if published else None,
        "pdf": f"_pdf/{meta['publication-id']}-preview.pdf" if meta["draft"] else f"posts/{rel.parts[0]}/{rel.parts[1]}/{meta['publication-id']}.pdf",
        "human-check": "Confirm DOI, authors/ORCID, license, date, version, community, and identical approved PDF before depositing. No issue, volume or ISSN is inferred."
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("article", type=Path)
    a = p.parse_args()
    try:
        data = archive_metadata(a.article)
        target = ROOT / "_intake" / data["publication-id"] / "archive-metadata.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Local archive metadata: {target}")
    except (ValueError, OSError, KeyError, TypeError) as exc:
        sys.exit(f"ARCHIVE METADATA BLOCKED: {exc}")


if __name__ == "__main__":
    main()
