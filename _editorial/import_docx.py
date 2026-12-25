"""Local Word intake; requires human-selected metadata and body boundary."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

import yaml
from article_type import resolve_type
from validate import ROOT, POSTS, ID, SLUG, StrictLoader, read_qmd, main as validate

INTAKE = ROOT / "_intake"
QUARTO = os.environ.get("SIP_QUARTO", "quarto")
# Explicit metadata allowlist: never execute code or accept format overrides from Word.
FIELDS = {"publication-id", "title", "description", "abstract", "short-title", "author",
          "lang", "categories", "article-type", "keywords", "doi", "version", "license"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect_container(path):
    if path.suffix.lower() != ".docx":
        raise ValueError("Choose a DOCX, not DOC/DOCM/PDF")
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if name.startswith(("word/embeddings/", "word/charts/", "word/diagrams/")) or "vbaProject" in name:
                raise ValueError("Embedded object/chart/macro: export and review native content first")
            if name.startswith("word/") and name.endswith(".xml"):
                doc = ET.fromstring(z.read(name))
                for node in doc.iter():
                    t = node.tag.split("}")[-1]
                    if t in {"ins", "del", "moveFrom", "moveTo", "commentRangeStart", "commentReference",
                             "fldChar", "fldSimple", "instrText", "altChunk", "object", "txbxContent", "sdt", "footnoteRef"}:
                        # Footnotes are supported by Pandoc. The reference marker itself is harmless.
                        if t != "footnoteRef":
                            raise ValueError(f"Unresolved review or unsupported Word structure: {t}; resolve externally first")
                if name.startswith(("word/header", "word/footer")) and any(
                    el.tag.endswith("}t") and (el.text or "").strip() for el in doc.iter()
                ):
                    raise ValueError("Nonempty Word header/footer: review and explicitly move relevant content into manuscript")
            if name.endswith(".rels"):
                for r in ET.fromstring(z.read(name)):
                    if r.attrib.get("TargetMode") == "External" and not r.attrib.get("Type", "").endswith("/hyperlink"):
                        raise ValueError("External Word resource; embed approved local media first")


def pandoc(args, data=None, cwd=None):
    p = subprocess.run([QUARTO, "pandoc", *args], input=data, encoding="utf-8",
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd)
    if p.returncode or p.stderr.strip():
        raise ValueError(f"Pandoc reported an error or warning: {p.stderr.strip()}")
    return p.stdout


def walk(obj):
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from walk(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk(v)


def read_word(source, stage):
    inspect_container(source)
    doc = json.loads(pandoc([str(source), "--from=docx", "--to=json", "--track-changes=all",
                             "--extract-media=figures"], cwd=stage))
    for n in walk(doc["blocks"]):
        if n.get("t") in {"RawInline", "RawBlock"}:
            raise ValueError("Unsupported raw Word content; convert to reviewed native content")
        if n.get("t") == "Image":
            rel = Path(n["c"][2][0])
            if rel.is_absolute() or not (stage / rel).resolve().is_relative_to(stage.resolve()) or not (stage / rel).is_file():
                raise ValueError("Nonlocal figure")
    if not doc["blocks"]:
        raise ValueError("Empty manuscript")
    return doc


def markdown(doc, stage):
    return pandoc(["--from=json", "--to=markdown-smart", "--wrap=none"],
                  json.dumps(doc, ensure_ascii=False), cwd=stage).strip()


def selected(doc, blocks):
    return {**doc, "meta": {}, "blocks": blocks}


def essay_shell(body):
    return ''':::::::: {#sip-essays-root}

::::::: {.essay-reading}

::: {.sip-metadata-head}
:::

:::::: {.reading-layout}

::: {.sip-metadata-toc}
:::

::::: {.reading-body role="article" aria-label="Cuerpo del ensayo"}

''' + body + '''

:::::

::::::

```{=html}
<script defer src="../../../assets/scripts/sip-essays.js"></script>
```

:::::::

::::::::
'''


def import_word(source, meta_path, slug, start, bibliography=None, cover=None, cover_alt=None):
    source = source.resolve()
    meta = yaml.load(meta_path.read_text(encoding="utf-8-sig"), Loader=StrictLoader)
    if not isinstance(meta, dict) or set(meta) - FIELDS:
        raise ValueError("Intake YAML contains unsupported fields; see METADATA.md")
    if not SLUG.fullmatch(slug):
        raise ValueError("Use a stable lowercase slug")
    pid = meta.get("publication-id")
    if not isinstance(pid, str) or not ID.fullmatch(pid) or pid == "SIP-000000":
        raise ValueError("Assign the next unused permanent SIP identifier")
    if "article-type" not in meta:
        raise ValueError("Assign article-type explicitly")
    resolve_type(meta)
    for key in ("title", "description", "short-title"):
        if not isinstance(meta.get(key), str) or not meta[key].strip():
            raise ValueError(f"{key} is required")
    if not isinstance(meta.get("author"), list) or not meta["author"]:
        raise ValueError("Provide structured authors")
    for a in meta["author"]:
        for key in ("name", "short-name", "citation-name"):
            if not isinstance(a.get(key), str) or not a[key].strip():
                raise ValueError(f"author.{key} is required")
    folder = POSTS / "drafts" / slug
    private = INTAKE / pid
    if folder.exists() or private.exists() or any(POSTS.glob(f"*/{slug}/index.qmd")):
        raise ValueError("Existing slug or private intake; do not overwrite")
    if validate():
        raise ValueError("Resolve existing metadata errors before importing")
    with tempfile.TemporaryDirectory(prefix="sip-word-") as tmp:
        stage = Path(tmp)
        doc = read_word(source, stage)
        blocks = doc["blocks"]
        if not 1 <= start <= len(blocks):
            raise ValueError("body-start is outside the inspected block range")
        preserved = selected(doc, blocks[start-1:])
        body = markdown(preserved, stage)
        # Reparse with Quarto-compatible markdown. Reject lossy conversion.
        roundtrip = json.loads(pandoc(["--from=markdown-smart", "--to=json"], body, cwd=stage))
        if roundtrip["blocks"] != preserved["blocks"]:
            raise ValueError("Word-to-Markdown changes the semantic structure; manual reviewed conversion required")
        if not body or roundtrip["meta"]:
            raise ValueError("Unexpected metadata or empty body")
        if any(n.get("t") in {"RawBlock", "RawInline"} for n in walk(roundtrip["blocks"])):
            raise ValueError("Unsupported raw content")
        if "{{<" in body:
            raise ValueError("Potential Quarto shortcode: manual review required")
        meta["draft"] = True
        meta.setdefault("license", "CC-BY-SA-4.0")
        meta.update({"page-layout": "custom" if meta["categories"] == ["Essays"] else "article",
                     "title-block-style": "none" if meta["categories"] == ["Essays"] else "default",
                     "title-block-banner": False, "toc": False, "anchor-sections": False,
                     "execute": {"enabled": False}})
        # Excluded front matter must not introduce hidden media into a future public article.
        used_media = {(stage / Path(n["c"][2][0])).resolve() for n in walk(preserved["blocks"])
                      if n.get("t") == "Image"}
        media_root = stage / "figures"
        if media_root.exists():
            for media in media_root.rglob("*"):
                if media.is_file() and media.resolve() not in used_media:
                    media.unlink()
        # Only explicitly supplied, local supporting files.
        if bibliography:
            if bibliography.suffix.lower() != ".bib":
                raise ValueError("Bibliography must be reviewed BibTeX")
            shutil.copy2(bibliography, stage / "references.bib")
            meta["bibliography"] = "references.bib"
        if cover:
            if not cover_alt or cover.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
                raise ValueError("Provide local raster cover and alt text")
            (stage / "figures").mkdir(exist_ok=True)
            rel = "figures/cover" + cover.suffix.lower()
            shutil.copy2(cover, stage / rel)
            meta.update({"image": rel, "image-alt": cover_alt})
        if meta["categories"] == ["Essays"]:
            body = essay_shell(body)
        qmd = "---\n" + yaml.safe_dump(meta, allow_unicode=True, sort_keys=False) + "---\n\n" + body + "\n"
        # Test candidate in actual project; roll back only directories created here.
        folder.mkdir(parents=True, exist_ok=False)
        try:
            for p in stage.iterdir():
                if p.is_dir():
                    shutil.copytree(p, folder / p.name)
                else:
                    shutil.copy2(p, folder / p.name)
            (folder / "index.qmd").write_text(qmd, encoding="utf-8")
            if validate():
                raise ValueError("Imported draft failed editorial validation")
            private.mkdir(parents=True, exist_ok=False)
            shutil.copy2(source, private / "source.docx")
            shutil.copy2(meta_path, private / "intake.yml")
            report = {"source-sha256": sha(source), "qmd-sha256-at-import": sha(folder / "index.qmd"),
                      "body-start": start, "total-blocks": len(blocks), "preserved-blocks": len(preserved["blocks"]),
                      "excluded-front-matter": [markdown(selected(doc, [b]), stage) for b in blocks[:start-1]],
                      "pandoc-ast-roundtrip": "PASS", "human-review": "required"}
            (private / "import-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            shutil.rmtree(folder)
            if private.exists():
                shutil.rmtree(private)
            raise
    print(f"Imported private draft: {folder / 'index.qmd'}")
    print(f"Source and fidelity report: {private}")
    return folder / "index.qmd"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("word", type=Path)
    p.add_argument("--inspect", action="store_true")
    p.add_argument("--metadata", type=Path)
    p.add_argument("--slug")
    p.add_argument("--body-start", type=int)
    p.add_argument("--bibliography", type=Path)
    p.add_argument("--cover", type=Path)
    p.add_argument("--cover-alt")
    a = p.parse_args()
    try:
        if a.inspect:
            with tempfile.TemporaryDirectory(prefix="sip-inspect-") as tmp:
                doc = read_word(a.word.resolve(), Path(tmp))
                for i, b in enumerate(doc["blocks"], 1):
                    print(f"[{i}] {b['t']}: {markdown(selected(doc, [b]), Path(tmp))[:200]}")
        elif a.metadata and a.slug and a.body_start is not None:
            import_word(a.word, a.metadata, a.slug, a.body_start, a.bibliography, a.cover, a.cover_alt)
        else:
            p.error("Use --inspect first; then --metadata, --slug and --body-start")
    except (ValueError, OSError, TypeError, KeyError, yaml.YAMLError, zipfile.BadZipFile) as exc:
        print(f"IMPORT BLOCKED: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
