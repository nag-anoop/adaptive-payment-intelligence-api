#!/usr/bin/env python3
"""Regenerate or verify the checked-in OpenAPI document."""

from __future__ import annotations

import argparse
import difflib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
OPENAPI_PATH = REPO_ROOT / "docs" / "openapi.json"
DOCS_SITE_OPENAPI_PATH = REPO_ROOT / "docs_site" / "openapi.json"


def render_openapi() -> str:
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))

    from app.main import app

    return json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n"


def check_openapi(expected: str) -> int:
    paths = [OPENAPI_PATH, DOCS_SITE_OPENAPI_PATH]
    for path in paths:
        if not path.exists():
            print(f"{path.relative_to(REPO_ROOT)} is missing; run with --write.", file=sys.stderr)
            return 1

    for path in paths:
        actual = path.read_text()
        if actual == expected:
            print(f"{path.relative_to(REPO_ROOT)} is up to date.")
            continue

        diff = difflib.unified_diff(
            actual.splitlines(keepends=True),
            expected.splitlines(keepends=True),
            fromfile=str(path.relative_to(REPO_ROOT)),
            tofile="generated openapi",
        )
        print("OpenAPI drift detected. Run `python scripts/check_openapi.py --write` and commit the result.", file=sys.stderr)
        print("".join(diff), file=sys.stderr)
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="rewrite docs/openapi.json from the FastAPI app")
    args = parser.parse_args()

    rendered = render_openapi()
    if args.write:
        OPENAPI_PATH.write_text(rendered)
        DOCS_SITE_OPENAPI_PATH.write_text(rendered)
        print(f"Wrote {OPENAPI_PATH.relative_to(REPO_ROOT)}.")
        print(f"Wrote {DOCS_SITE_OPENAPI_PATH.relative_to(REPO_ROOT)}.")
        return 0

    return check_openapi(rendered)


if __name__ == "__main__":
    raise SystemExit(main())
