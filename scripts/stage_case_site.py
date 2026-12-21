#!/usr/bin/env python3
"""Build the case-study site that MyCodexEnv publishes after the DHF site moved.

The framework pages of deliveryharness.com are published from the public DHF
repository (bryanzk/delivery-harness-framework, site/). MyCodexEnv publishes only
the six ShipQ case-study pages, at https://bryanzk.github.io/MyCodexEnv/.

This script copies those pages and their stylesheets from docs/ to an output
directory, and:
  - points their links to framework pages at https://deliveryharness.com/;
  - points their canonical and alternate URLs at the case-site address;
  - adds the neutral alias pages (case-*.html) that the DHF site links to;
  - adds an index.html that sends a visitor to https://deliveryharness.com/.

docs/ itself does not change. Usage: python3 scripts/stage_case_site.py OUTPUT_DIR
"""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
DHF_SITE = "https://deliveryharness.com/"
CASE_SITE = "https://bryanzk.github.io/MyCodexEnv/"
# Case page (without .html) -> neutral alias that the DHF site links to.
CASES = {
    "dhf-shipq-development-history": "case-evolution",
    "shipq-dhf-safe-controlled-recovery": "case-controlled-recovery",
    "shipq-dhf-incident-recovery-memory-map": "case-incident-memory-map",
}
PAGES = [f"{page}{suffix}.html" for page in CASES for suffix in ("", "-en")]
ASSETS = ["dhf-site-status.css", "dhf-evidence-memory.css", ".nojekyll"]
LOCAL = re.compile(r'\b(href|src)="\./([^"]*)"')
REDIRECT = """<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<title>{title}</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="{target}">
<meta http-equiv="refresh" content="0; url={target}">
</head>
<body><p><a href="{target}">{title}</a></p></body>
</html>
"""


def rewrite(text: str) -> str:
    def local(match: re.Match) -> str:
        attr, ref = match.group(1), match.group(2)
        name = ref.split("#", 1)[0].split("?", 1)[0]
        if name in PAGES or name in ASSETS:
            return match.group(0)
        return f'{attr}="{DHF_SITE}{ref}"'

    text = LOCAL.sub(local, text)
    for page in PAGES:
        text = text.replace(DHF_SITE + page, CASE_SITE + page)
    return text


def stage(out: Path) -> list[str]:
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for page in PAGES:
        (out / page).write_text(rewrite((DOCS / page).read_text(encoding="utf-8")), encoding="utf-8")
        written.append(page)
    for asset in ASSETS:
        shutil.copyfile(DOCS / asset, out / asset)
        written.append(asset)
    for page, alias in CASES.items():
        for suffix, lang in (("", "zh-CN"), ("-en", "en")):
            name = f"{alias}{suffix}.html"
            target = f"./{page}{suffix}.html"
            (out / name).write_text(REDIRECT.format(lang=lang, title="DHF case study", target=target), encoding="utf-8")
            written.append(name)
    (out / "index.html").write_text(REDIRECT.format(lang="en", title="Delivery Harness Framework", target=DHF_SITE),
                                    encoding="utf-8")
    written.append("index.html")
    return written


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    written = stage(Path(argv[1]))
    print(f"stage_case_site: wrote {len(written)} files to {argv[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
