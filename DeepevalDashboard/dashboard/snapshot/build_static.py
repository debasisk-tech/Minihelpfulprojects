"""Bake results.json into a self-contained static dist/index.html."""
from __future__ import annotations

import json
from pathlib import Path

SNAPSHOT_DIR = Path(__file__).resolve().parent
TEMPLATE_PATH = SNAPSHOT_DIR.parent / "templates" / "index.html"
RESULTS_PATH = SNAPSHOT_DIR / "results.json"
DIST_DIR = SNAPSHOT_DIR / "dist"


def main() -> None:
    if not RESULTS_PATH.exists():
        raise FileNotFoundError(f"Run capture.py first to generate {RESULTS_PATH}")
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    results_json = RESULTS_PATH.read_text(encoding="utf-8")
    html = TEMPLATE_PATH.read_text(encoding="utf-8")
    banner = f"<script>window.__STATIC_RESULTS__ = {results_json};</script>\n</body>"
    (DIST_DIR / "index.html").write_text(html.replace("</body>", banner), encoding="utf-8")
    print(f"Built static snapshot at {DIST_DIR / 'index.html'}")


if __name__ == "__main__":
    main()
