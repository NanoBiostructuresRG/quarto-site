"""Validate the publication contract before Quarto builds the magazine."""
from pathlib import Path, PurePosixPath
from datetime import date
import json
import re
import sys

from article_type import resolve_type, check_language_package

try:
    import yaml
except ImportError:
    sys.exit("Editorial validation requires PyYAML. Install it with: python -m pip install PyYAML")

ROOT = Path(__file__).resolve().parents[1]
POSTS = ROOT / "posts"
ID = re.compile(r"SIP-[0-9]{6}")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
DOI = re.compile(r"10\.[0-9]{4,9}/[^\s]+")
ORCID = re.compile(r"[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]")


class StrictLoader(yaml.SafeLoader):
    pass


def unique_mapping(loader, node):
    result = {}
    for key, value in node.value:
        k = loader.construct_object(key)
        if k in result:
            raise ValueError(f"duplicate YAML key: {k}")
        result[k] = loader.construct_object(value)
    return result


StrictLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)


def read_qmd(path):
    text = path.read_text(encoding="utf-8-sig")
    parts = re.split(r"(?m)^---[ \t]*\r?$", text, maxsplit=2)
    if len(parts) != 3 or parts[0].strip():
        raise ValueError("missing YAML front matter")
    meta = yaml.load(parts[1], Loader=StrictLoader)
    if not isinstance(meta, dict):
        raise ValueError("front matter must be a mapping")
    return meta, parts[2]


def iso_date(value):
    # YAML parses unquoted ISO dates as date objects.
    if type(value) is date:
        return value
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    return None


def strings(value):
    return isinstance(value, list) and all(isinstance(v, str) and v.strip() for v in value)


def author_ok(author):
    authors = author if isinstance(author, list) else [author]
    if not authors:
        return False
    for a in authors:
        if not isinstance(a, dict) or not isinstance(a.get("name"), str) or not a["name"].strip():
            return False
        if "orcid" in a:
            if not isinstance(a["orcid"], str) or not ORCID.fullmatch(a["orcid"]):
                return False
            digits = a["orcid"].replace("-", "")
            total = 0
            for digit in digits[:-1]:
                total = (total + int(digit)) * 2
            check = (12 - total % 11) % 11
            if digits[-1] != ("X" if check == 10 else str(check)):
                return False
    return True


def main():
    errors = []
    try:
        taxonomy = json.loads((ROOT / "assets/editorial-taxonomy.json").read_text(encoding="utf-8"))
        sections, vocab = taxonomy["sections"], taxonomy["keywords"]
        if (taxonomy.get("schema-version") != 2 or sections != ["Essays", "Features", "Guides"]
                or not isinstance(vocab, dict)
                or any(not SLUG.fullmatch(k) or not isinstance(v, dict)
                       or any(not isinstance(v.get(lang), str) or not v[lang].strip() for lang in ("en", "es"))
                       for k, v in vocab.items())):
            raise ValueError("invalid section or bilingual keyword definitions")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.exit(f"Editorial taxonomy error: {exc}")

    records = {}
    dois = {}
    for path in sorted(POSTS.rglob("*.qmd")):
        rel = path.relative_to(POSTS)
        def err(message):
            errors.append(f"posts/{rel.as_posix()}: {message}")
        if len(rel.parts) != 3 or rel.name != "index.qmd" or not SLUG.fullmatch(rel.parts[1]):
            err("expected posts/drafts/<slug>/index.qmd or posts/YYYY/<slug>/index.qmd")
            continue
        try:
            meta, body = read_qmd(path)
        except (OSError, ValueError, yaml.YAMLError, TypeError) as exc:
            err(str(exc))
            continue
        pid = meta.get("publication-id")
        if not isinstance(pid, str) or not ID.fullmatch(pid) or pid == "SIP-000000":
            err("publication-id must be a permanent SIP-###### identifier, excluding SIP-000000")
        elif pid in records:
            err(f"duplicate publication-id {pid} (already used by {records[pid][0]})")
        else:
            records[pid] = (rel, meta)
        for field in ("title", "description"):
            if not isinstance(meta.get(field), str) or not meta[field].strip():
                err(f"{field} is required")
        if meta.get("lang") not in ("en", "es"):
            err("lang must be en or es")
        if not author_ok(meta.get("author")):
            err("author requires name and, if supplied, a valid ORCID identifier")
        cats = meta.get("categories")
        if not strings(cats) or len(cats) != 1 or cats[0] not in sections:
            err("categories must contain exactly one editorial genre: Essays, Features or Guides")
        if isinstance(cats, list) and "Essays" in cats and (
            "{.essay-reading}" not in body or "{.sip-metadata-head}" not in body
        ):
            err("Essays must use the continuous essay template")
        try:
            editorial = resolve_type(meta) == "editorial"
            check_language_package(meta, body)
        except ValueError as exc:
            err(str(exc))
            editorial = False
        keys = meta.get("keywords")
        if editorial:
            if keys not in (None, []):
                err("Editorials have no keywords")
        elif not strings(keys) or not keys or len(set(keys)) != len(keys) or any(k not in vocab for k in keys):
            err("keywords must contain unique controlled IDs from editorial-taxonomy.json")
        elif isinstance(cats, list) and "Essays" in cats and len(keys) > 3:
            err("Essays allows a maximum of three keywords")
        if "doi" in meta and (not isinstance(meta["doi"], str) or not DOI.fullmatch(meta["doi"])):
            err("doi must be a bare DOI (10.<prefix>/<suffix>), not a URL")
        elif "doi" in meta:
            doi_key = meta["doi"].casefold()
            if doi_key in dois:
                err(f"duplicate DOI (already used by {dois[doi_key]})")
            else:
                dois[doi_key] = rel
        if "version" in meta and (type(meta["version"]) is not int or meta["version"] < 1):
            err("version must be a positive integer when assigned")
        citation = meta.get("citation")
        if isinstance(citation, dict):
            if "doi" in citation:
                err("use the top-level doi only; Quarto derives citation_doi from it")
            for field in ("issue", "volume"):
                if field in citation and (not isinstance(citation[field], (str, int))
                        or isinstance(citation[field], bool) or not str(citation[field]).strip()):
                    err(f"citation.{field} must identify an actual issue or volume")
        elif "citation" in meta and type(citation) is not bool:
            err("citation must be a mapping or boolean")
        if type(meta.get("draft")) is not bool:
            err("draft must be explicitly true or false")
        is_draft = meta.get("draft") is True
        published = iso_date(meta.get("date"))
        modified = iso_date(meta.get("date-modified"))
        planned = iso_date(meta.get("planned-publication-date"))
        if "planned-publication-date" in meta and (not is_draft or not planned):
            err("planned-publication-date is an ISO date for private drafts only; replace with actual date on release")
        if is_draft:
            if rel.parts[0] != "drafts" or "date" in meta or "date-modified" in meta:
                err("unpublished drafts belong in posts/drafts and have no publication/modification date")
        elif not published or not re.fullmatch(r"\d{4}", rel.parts[0]) or str(published.year) != rel.parts[0]:
            err("published article requires date matching its permanent year directory")
        if "date-modified" in meta and (not modified or not published or modified < published):
            err("date-modified must be ISO date >= date")
        if not is_draft and not editorial and not meta.get("image"):
            err("published entry requires an editorial cover image")
        for field in ("image", "image-dark", "bibliography"):
            if field not in meta:
                continue
            value = meta[field]
            if not isinstance(value, str) or not value or "\\" in value or ":" in value:
                err(f"{field} must be an article-local relative path")
                continue
            p = PurePosixPath(value)
            actual = path.parent.joinpath(*p.parts).resolve()
            if p.is_absolute() or ".." in p.parts or not actual.is_relative_to(path.parent.resolve()) or not actual.is_file():
                err(f"{field} must point to an existing article-local file: {value}")
        if meta.get("image") and (not isinstance(meta.get("image-alt"), str) or not meta["image-alt"].strip()):
            err("image-alt is required with a cover")
        for field in ("related", "aliases"):
            if field in meta and (not strings(meta[field]) or len(set(meta[field])) != len(meta[field])):
                err(f"{field} must contain unique strings")
        if "series" in meta and (not isinstance(meta["series"], str) or not SLUG.fullmatch(meta["series"])):
            err("series must be a stable lowercase slug")
    for pid, (rel, meta) in records.items():
        def err(message):
            errors.append(f"posts/{rel.as_posix()}: {message}")
        related = meta.get("related", [])
        target = meta.get("translation-of")
        if "translation-of" in meta and not isinstance(target, str):
            err("translation-of must be a publication-id")
        references = (related if strings(related) else []) + ([target] if isinstance(target, str) else [])
        for ref in references:
            if ref == pid or ref not in records:
                err(f"invalid publication relation: {ref}")
            elif meta.get("draft") is False and records[ref][1].get("draft") is True:
                err(f"published article links to unpublished draft: {ref}")
        if isinstance(target, str) and target in records and records[target][1].get("lang") == meta.get("lang"):
            err("translation-of must identify an article in a different language")
    if errors:
        print("Editorial validation FAILED:\n" + "\n".join(" - " + e for e in errors), file=sys.stderr)
        return 1
    print(f"Editorial validation PASS: {len(records)} publication(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
