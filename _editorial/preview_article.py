"""One local command to validate an edited draft and regenerate PDF + web."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

from validate import ROOT, POSTS, read_qmd, main as validate
from render_pdf import render


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("article", type=Path)
    p.add_argument("--serve", action="store_true", help="Open and serve private preview instead of only rendering it")
    a = p.parse_args()
    try:
        source = a.article.resolve()
        if not source.is_relative_to(POSTS / "drafts") or source.name != "index.qmd":
            raise ValueError("Only a private draft may be previewed")
        if read_qmd(source)[0].get("draft") is not True or validate():
            raise ValueError("Resolve the editorial validation errors first")
        render(source)
        quarto = os.environ.get("SIP_QUARTO", "quarto")
        args = ["preview", "--profile", "editorial", "--render", "all", "--host", "127.0.0.1"] if a.serve else ["render", "--profile", "editorial"]
        return subprocess.call([quarto, *args], cwd=ROOT)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"PREVIEW BLOCKED: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
