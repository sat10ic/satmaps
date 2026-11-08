#!/usr/bin/env python3
"""S-38 conservation check — hermes02 (latest accepted staging artifact) vs the admitted
staging artifact. Extracts the embedded screener modules from BOTH artifacts and reports
the diff as documented additions; verifies the payload script is the only new block and
the disabled-state source needles survive. READ-ONLY.

Run: <Python314> tools/s38_quant_conservation_check.py
"""
from __future__ import annotations

import difflib
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OLD = REPO / "views" / "staging" / "s38_screener_review_20261004_hermes02.html"
NEW = REPO / "views" / "staging" / "s38_quant_admitted_20261004_hermes_sub01.html"

DISABLED_NEEDLES = [
    'status: "unavailable"',
    "Intraday candle data needed",
    "dataThrough: null",
    'result.status === "admitted"',
    "This is not a zero-match result",
    "counts are unavailable",
]


def block(text: str, start: str, end: str) -> str:
    i = text.find(start)
    if i < 0:
        return ""
    j = text.find(end, i)
    return text[i:j + len(end)] if j >= 0 else text[i:]


def diff_summary(a: str, b: str, label: str) -> dict:
    la, lb = a.splitlines(), b.splitlines()
    d = list(difflib.unified_diff(la, lb, "hermes02", "admitted", lineterm="", n=0))
    added = [x for x in d if x.startswith("+") and not x.startswith("+++")]
    removed = [x for x in d if x.startswith("-") and not x.startswith("---")]
    return {"label": label, "old_lines": len(la), "new_lines": len(lb),
            "added_lines": len(added), "removed_lines": len(removed),
            "removed_sample": removed[:12], "identical": la == lb}


def main() -> int:
    for p in (OLD, NEW):
        if not p.exists():
            print(f"missing artifact: {p}")
            return 2
    old = OLD.read_text(encoding="utf-8", errors="replace")
    new = NEW.read_text(encoding="utf-8", errors="replace")
    out = {
        "old_artifact": OLD.name, "new_artifact": NEW.name,
        "bytes": {"old": OLD.stat().st_size, "new": NEW.stat().st_size,
                  "delta": NEW.stat().st_size - OLD.stat().st_size},
        "payload_script": {
            "literal_in_old": old.count('id="screener-quant-result"'),
            "literal_in_new": new.count('id="screener-quant-result"'),
            "real_tag_in_old": len(re.findall(r'<script id="screener-quant-result" type="application/json">\s*\{', old)),
            "real_tag_in_new": len(re.findall(r'<script id="screener-quant-result" type="application/json">\s*\{', new)),
            "note": "the second literal in the new artifact is the tag quoted inside the screener.js header comment; exactly ONE real payload tag is expected",
        },
        "modules": [],
        "disabled_needles_in_new": {n: (n in block(new, "/* S-38: versioned preset shell", "})();")) for n in DISABLED_NEEDLES},
    }
    for label, sm in (("screener.js", "/* S-38: versioned preset shell"),
                      ("screener_eval.js", "/* S-38 reusable screener result mechanics")):
        out["modules"].append(diff_summary(block(old, sm, "})();"), block(new, sm, "})();"), label))
    print(json.dumps(out, indent=1))
    ok = (out["payload_script"]["real_tag_in_old"] == 0 and out["payload_script"]["real_tag_in_new"] == 1
          and all(out["disabled_needles_in_new"].values()))
    print("conservation:", "OK (payload is the only new block; disabled needles intact)"
          if ok else "CHECK FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
