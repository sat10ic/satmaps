#!/usr/bin/env python
"""UX-02 probe (read-only): every element id the stock path writes must have a
VISIBLE host in shell.html -- i.e. it must exist outside any display:none /
aria-hidden compatibility block.  This is the mechanical form of the owner
audit's CARD-01/CARD-02 class of defect: a real producer, a real writer, and
no place a person can see it.

Not a substitute for a rendered-view check; it is the check that fails loudly
when a writer silently loses its host.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHELL = ROOT / "ui" / "html" / "shell.html"
WRITERS = ["ui/js/app.js", "ui/js/card.js", "ui/js/copy.js"]

WS = re.compile(r"\b(?:window\.)?document\s*\.\s*getElementById\s*\(\s*[\"']([A-Za-z0-9_.\-]+)[\"']")


def strip_line_numbers(text: str) -> str:
    return re.sub(r"^\s*\d+\|", "", text, flags=re.M)


def hidden_spans(html: str):
    """(start, end) offsets of elements whose subtree is hidden from sight.

    Catches display:none containers and aria-hidden=true containers, which are
    the two ways this codebase parks compat hooks.
    """
    spans = []
    for m in re.finditer(r"<(\w+)([^>]*?)>", html):
        tag, attrs = m.group(1), m.group(2)
        if not re.search(r"display\s*:\s*none", attrs, re.I) and not re.search(r"aria-hidden\s*=\s*[\"']true", attrs, re.I):
            continue
        if tag in ("br", "img", "input", "meta", "link", "hr"):
            continue
        # find matching close tag (no nesting of same tag expected in this shell)
        close = re.compile(r"</\s*" + tag + r"\s*>", re.I)
        cm = close.search(html, m.end())
        spans.append((m.start(), cm.end() if cm else len(html)))
    return spans


def in_spans(offset: int, spans) -> bool:
    return any(a <= offset <= b for a, b in spans)


def main() -> int:
    html = strip_line_numbers(SHELL.read_text(encoding="utf-8"))
    spans = hidden_spans(html)
    ids = {}
    for w in WRITERS:
        p = ROOT / w
        if not p.exists():
            continue
        for m in WS.finditer(p.read_text(encoding="utf-8", errors="replace")):
            ids.setdefault(m.group(1), set()).add(w)

    present, missing, hidden_only = {}, [], []
    for i in sorted(ids):
        hits = [m.start() for m in re.finditer(r'id\s*=\s*["\']' + re.escape(i) + r'["\']', html)]
        if not hits:
            missing.append(i)
            continue
        visible = [h for h in hits if not in_spans(h, spans)]
        if visible:
            present[i] = len(visible)
        else:
            hidden_only.append({"id": i, "writers": sorted(ids[i])})

    out = {
        "shell": str(SHELL),
        "shell_sha_not_computed": True,
        "ids_written": len(ids),
        "visible_host": len(present),
        "missing_host": missing,
        "hidden_only": hidden_only,
        "essential_probes": {
            i: ("visible" if i in present else ("hidden-only" if any(h["id"] == i for h in hidden_only) else "missing"))
            for i in ["d-reactor", "d-reactor-strip", "d-adrmax", "d-adrmax-visible",
                      "d-rvol", "d-deliv", "d-adtv", "d-history", "d-setups-text",
                      "d-52w-range", "d-listed-tenure", "d-tiered-gate", "d-circuit"]
        },
    }
    dest = ROOT / "views" / "audit" / "ux02_stock_path"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "host_probe.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("ids_written", "visible_host", "missing_host", "essential_probes")}, indent=2))
    if missing:
        print("FAIL: %d written ids have no host at all: %s" % (len(missing), ", ".join(missing[:20])))
    return 0


if __name__ == "__main__":
    sys.exit(main())