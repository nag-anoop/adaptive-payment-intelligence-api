#!/usr/bin/env python3
"""Validate the static documentation site has the expected core assets."""

from __future__ import annotations

from pathlib import Path
import re


REPO_ROOT = Path(__file__).resolve().parents[1]
DOCS_SITE = REPO_ROOT / "docs_site"


def main() -> int:
    required = [
        DOCS_SITE / "index.html",
        DOCS_SITE / "styles.css",
        DOCS_SITE / "app.js",
    ]
    missing = [path for path in required if not path.exists()]
    if missing:
        for path in missing:
            print(f"Missing {path.relative_to(REPO_ROOT)}")
        return 1

    html = (DOCS_SITE / "index.html").read_text()
    app_js = (DOCS_SITE / "app.js").read_text()
    checks = {
        "chat form": 'id="chatForm"' in html,
        "endpoint list": 'id="endpointList"' in html,
        "balance docs": "/balances/snapshots" in app_js,
        "risk docs": "/mandates/risk" in app_js,
        "rag corpus": "docsCorpus" in app_js and "answerQuestion" in app_js,
        "backend docs chat": "/docs-chat/query" in app_js and "backendAnswerQuestion" in app_js,
    }
    failed = [name for name, ok in checks.items() if not ok]
    if failed:
        for name in failed:
            print(f"Docs site check failed: {name}")
        return 1

    broken_links = []
    for href in re.findall(r'href="([^"]+)"', html):
        if href.startswith(("#", "http://", "https://", "mailto:")):
            continue
        target = (DOCS_SITE / href).resolve()
        if DOCS_SITE.resolve() not in target.parents and target != DOCS_SITE.resolve():
            broken_links.append(f"{href} escapes docs_site")
            continue
        if not target.exists():
            broken_links.append(href)
    if broken_links:
        for href in broken_links:
            print(f"Docs site broken link: {href}")
        return 1

    print("docs_site assets are valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
