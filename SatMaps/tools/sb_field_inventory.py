"""Field inventory for the SatMaps preview payload.

Purpose: before adding identifier glyphs (§6.3) that depend on payload fields,
prove which fields actually exist on rows, and how often each is non-null.
Guessing a field name is the failure mode this tool exists to prevent.

Reads the built artifact, extracts the inlined DATA object, and reports:
  - payload top-level keys
  - DATA.rows.cols (the columnar schema) and per-column fill rate
  - for setup-like columns, the distinct values seen (so "EP" can be matched
    against real data instead of an assumed spelling)

Usage:
  py tools/sb_field_inventory.py                       # default preview file
  py tools/sb_field_inventory.py --file <artifact.html>
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def extract_payload(html: str) -> dict | None:
    """Pull the DATA object literal out of the artifact and json-parse it.

    The build inlines a JSON payload; we locate its assignment and brace-match
    from the first '{' so nested objects survive.
    """
    m = re.search(r"(?:const|var|let)\s+DATA\s*=\s*\{", html)
    if not m:
        return None
    start = html.index("{", m.start())
    depth = 0
    in_str = False
    esc = False
    quote = ""
    for i in range(start, len(html)):
        ch = html[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == quote:
                in_str = False
            continue
        if ch in "\"'":
            in_str = True
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                blob = html[start:i + 1]
                try:
                    return json.loads(blob)
                except json.JSONDecodeError:
                    return None
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default=str(HERE / "market_map_preview_signal.html"))
    ap.add_argument("--max-values", type=int, default=24,
                    help="distinct values to print per setup-like column")
    args = ap.parse_args()

    path = Path(args.file)
    if not path.is_file():
        print(f"FAIL: no such file {path}")
        return 2
    html = path.read_text(encoding="utf-8", errors="replace")
    print(f"artifact : {path.name} ({path.stat().st_size:,} bytes)")

    data = extract_payload(html)
    if data is None:
        print("FAIL: could not locate/parse the inlined DATA object.")
        print("      (if the build changed its payload variable name, update the")
        print("       regex in extract_payload rather than guessing field names.)")
        return 1

    print(f"\n== payload top-level keys ({len(data)}) ==")
    for k in sorted(data):
        v = data[k]
        if isinstance(v, dict):
            print(f"  {k:<16} dict   keys={len(v)}")
        elif isinstance(v, list):
            print(f"  {k:<16} list   len={len(v)}")
        else:
            print(f"  {k:<16} {type(v).__name__}")

    rows = data.get("rows")
    if not isinstance(rows, dict):
        print("\nFAIL: DATA.rows is not a dict; schema unknown.")
        return 1
    cols = rows.get("cols") or []
    recs = rows.get("data") or []
    print(f"\n== DATA.rows: {len(recs)} records x {len(cols)} cols ==")

    if not recs or not cols:
        print("FAIL: rows payload empty.")
        return 1

    # Columnar orientation: recs[i] is a list aligned to cols.
    sample = recs[0]
    colwise = isinstance(sample, list)
    print(f"orientation: {'columnar (list per record)' if colwise else 'dict per record'}\n")

    print("== per-column fill rate ==")
    print(f"  {'column':<26} {'non-null':>9} {'fill%':>7}  sample")
    for ci, name in enumerate(cols):
        vals = []
        for rec in recs:
            try:
                vals.append(rec[ci] if colwise else rec.get(name))
            except (IndexError, AttributeError):
                vals.append(None)
        nn = [v for v in vals if v not in (None, "", [], {})]
        pct = 100.0 * len(nn) / len(vals) if vals else 0.0
        shown = ""
        if nn:
            s = str(nn[0])
            shown = s[:38]
        print(f"  {str(name):<26} {len(nn):>9} {pct:>6.1f}%  {shown}")

    # For setup-like columns, show the real vocabulary.
    setup_like = [c for c in cols if re.search(r"setup|plan|family|ep|event|ipo|listed", str(c), re.I)]
    if setup_like:
        print("\n== vocabulary of setup/plan/EP/IPO-like columns ==")
        for name in setup_like:
            ci = cols.index(name)
            c = Counter()
            for rec in recs:
                try:
                    v = rec[ci] if colwise else rec.get(name)
                except (IndexError, AttributeError):
                    continue
                if isinstance(v, list):
                    c.update(str(x) for x in v)
                elif isinstance(v, dict):
                    c.update(str(k) for k in v)
                elif v not in (None, ""):
                    c[str(v)] += 1
            top = c.most_common(args.max_values)
            print(f"\n  -- {name} ({len(c)} distinct) --")
            for val, n in top:
                print(f"     {val[:60]:<60} {n}")
            if len(c) > args.max_values:
                print(f"     ... +{len(c) - args.max_values} more")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
