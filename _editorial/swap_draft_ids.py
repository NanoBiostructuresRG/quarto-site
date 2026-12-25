"""Explicit prepublication ID correction; never renumber published work."""
import argparse
from datetime import datetime
from pathlib import Path
import re
import shutil
import sys

from validate import ROOT, POSTS, ID, read_qmd, main as validate


def replace_id(raw, old, new):
    # Change exactly the YAML identifier, preserving all other bytes and body.
    parts = re.split(rb"(?m)^---[ \t]*\r?$", raw, maxsplit=2)
    if len(parts) != 3:
        raise ValueError("Missing QMD front matter")
    pattern = rb"(?m)^(publication-id:[ \t]*)(['\"]?)" + old.encode() + rb"\2([ \t]*\r?)$"
    updated, n = re.subn(pattern, lambda m: m[1] + m[2] + new.encode() + m[2] + m[3], parts[1])
    if n != 1:
        raise ValueError(f"Cannot safely replace {old}; edit the single YAML field manually")
    # Reconstruct using substitution on the original first YAML block only.
    start = raw.index(parts[1], len(parts[0]))
    return raw[:start] + updated + raw[start + len(parts[1]):]


def swap(first, second, apply=False):
    ids = (first, second)
    if first == second or any(not ID.fullmatch(pid) or pid == "SIP-000000" for pid in ids):
        raise ValueError("Two distinct valid publication IDs are required")
    if validate():
        raise ValueError("Resolve editorial validation errors first")
    found = {}
    for path in POSTS.glob("*/*/index.qmd"):
        meta, _ = read_qmd(path)
        if any(pid in (meta.get("related") or []) or pid == meta.get("translation-of") for pid in ids):
            raise ValueError("ID has existing relations; review references manually")
        pid = meta.get("publication-id")
        if pid not in ids:
            continue
        if (not path.is_relative_to(POSTS / "drafts") or meta.get("draft") is not True
                or meta.get("date") or meta.get("version")):
            raise ValueError("Only never-published, unversioned private drafts may be renumbered")
        found[pid] = (path, meta)
    if set(found) != set(ids):
        raise ValueError("Both IDs must refer to existing private drafts")
    changes = []
    for old, new in ((first, second), (second, first)):
        path, meta = found[old]
        updated = replace_id(path.read_bytes(), old, new)
        print(f"{old} -> {new}: {meta['title']}")
        changes.append((old, new, path, updated))
    if not apply:
        print("Preflight only. Use --apply after confirming neither work has been published or deposited.")
        return
    intake = ROOT / "_intake"
    backup = intake / ("id-swap-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    backup.mkdir(parents=True, exist_ok=False)
    # Preserve originals before changing anything; retain historic intake metadata.
    for old, _, path, _ in changes:
        original = backup / old
        original.mkdir()
        shutil.copy2(path, original / "index.qmd")
        if (intake / old).exists():
            shutil.copytree(intake / old, original / "intake")
    print(f"Original manuscripts and intake records backed up at: {backup}")
    for old, _, _, _ in changes:
        if (intake / old).exists():
            shutil.move(str(intake / old), str(backup / old / "previous-intake"))
        for suffix in ("preview.pdf", "preview.log"):
            proof = ROOT / "_pdf" / f"{old}-{suffix}"
            if proof.exists():
                shutil.move(str(proof), str(backup / old / proof.name))
    for old, new, path, updated in changes:
        path.write_bytes(updated)
        prior = backup / old / "previous-intake"
        if prior.exists():
            shutil.copytree(prior, intake / new, ignore=shutil.ignore_patterns("archive-metadata.json"))
            (intake / new / "id-reassignment.txt").write_text(
                f"Private draft ID corrected before publication: {old} -> {new}\n"
                "Original intake and import audit retained unchanged. Current QMD is authoritative.\n",
                encoding="utf-8")
    if validate():
        raise ValueError(f"Post-swap validation failed. Original files remain at {backup}")
    print("Draft IDs corrected. Regenerate private proofs and archive checklists before release.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("first")
    p.add_argument("second")
    p.add_argument("--apply", action="store_true")
    a = p.parse_args()
    try:
        swap(a.first, a.second, a.apply)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.exit(f"ID CORRECTION BLOCKED: {exc}")
