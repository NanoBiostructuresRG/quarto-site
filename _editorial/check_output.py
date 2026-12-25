"""Fail a public render if a private or obsolete article directory is present."""
import os
from pathlib import Path
import re
import sys
from pdf_web import link_pdfs

output = Path(os.environ["QUARTO_PROJECT_OUTPUT_DIR"])
if "editorial" in os.environ.get("QUARTO_PROFILE", "").split(","):
    if output.name != "_site-editorial":
        sys.exit("Editorial output must be isolated in _site-editorial.")
    link_pdfs(output, private=True)
    print("Editorial output isolated (local preview only).")
else:
    posts = output / "posts"
    unexpected = [p.name for p in posts.iterdir() if p.is_dir() and not re.fullmatch(r"[0-9]{4}", p.name)] if posts.exists() else []
    if unexpected:
        sys.exit("Public render blocked: unexpected directories in generated output: "
                 + ", ".join(unexpected) + ". Clean the generated output and render again.")
    link_pdfs(output, private=False)
    print("Public output PASS: no private or legacy article directories.")
