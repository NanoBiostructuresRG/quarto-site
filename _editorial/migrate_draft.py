"""One-time local migration of the approved unpublished essay; no Git writes."""
from pathlib import Path
import base64
import re
import shutil
import tempfile

from validate import ROOT, read_qmd, yaml

old = ROOT / "posts/essays/la-existencia-objetiva"
new = ROOT / "posts/drafts/la-existencia-objetiva"
if new.exists():
    if not old.exists():
        print("Draft migration already completed.")
        raise SystemExit(0)
    raise SystemExit("Both old and new draft folders exist; refusing to overwrite.")
if not (old / "index.qmd").is_file() or set(p.name for p in old.iterdir()) != {"index.qmd"}:
    raise SystemExit("Expected the original draft folder with only index.qmd; nothing changed.")
meta, body = read_qmd(old / "index.qmd")
if meta.get("draft") is not True or meta.get("publication-id"):
    raise SystemExit("Not the original unpublished draft; nothing changed.")
# Preserve the body, captions and existing bibliography; replace only generated header.
head = re.compile(r"```\{=html\}\s*<div class=\"reading-progress\".*?</header>\s*```", re.S)
body, changed = head.subn("::: {.sip-metadata-head}\n:::", body, count=1)
if changed != 1:
    raise SystemExit("Original approved header not recognized; nothing changed.")
pattern = re.compile(r'style="--montage:url\(data:image/webp;base64,([A-Za-z0-9+/=]+)\)"')
m = pattern.search(body)
if not m:
    raise SystemExit("Original montage not recognized; nothing changed.")
montage = base64.b64decode(m.group(1), validate=True)
if not montage.startswith(b"RIFF") or montage[8:12] != b"WEBP":
    raise SystemExit("Unexpected montage format; nothing changed.")
body = pattern.sub('data-sip-montage="figures/figure-01.webp" style="--montage:url(figures/figure-01.webp)"', body, count=1)
body = body.replace("The supplied montage is embedded only in this draft, not in shared assets.", "The supplied montage is stored only in this ignored draft folder, not in shared assets.")
meta = {"publication-id": "SIP-000001", **meta}
meta.update(categories=["Essays"], keywords=["scientific-realism", "ontology", "epistemology"],
            image="figures/cover.webp", **{"image-dark": "figures/cover-dark.webp",
            "image-alt": "Ilustración conceptual de lentes y una esfera, distintas perspectivas de un mismo objeto.",
            "resources": ["figures/*.webp"]})
new.parent.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(prefix=".migration-", dir=new.parent) as temp:
    work = Path(temp) / "article"
    (work / "figures").mkdir(parents=True)
    (work / "figures/figure-01.webp").write_bytes(montage)
    for mode, name in (("light", "cover.webp"), ("dark", "cover-dark.webp")):
        shutil.copyfile(ROOT / f"assets/images/exhibit-existence-{mode}.webp", work / "figures" / name)
    qmd = "---\n" + yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=120) + "---" + body
    (work / "index.qmd").write_text(qmd, encoding="utf-8", newline="\n")
    work.rename(new)
    try:
        (old / "index.qmd").unlink()
        old.rmdir()
    except OSError:
        print(f"New draft saved at {new}; check the old folder before continuing.")
        raise
print("Draft relocated to posts/drafts/la-existencia-objetiva (ignored by Git).")
print("Scientific paragraphs, citations, captions and dates preserved; only metadata, header and local media paths changed.")
