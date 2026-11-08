"""Extract the inlined DATA payload from the SatMaps preview artifact.

Uses Python's own JSON scanner (raw_decode) rather than hand-rolled brace
matching, so string escapes and nested braces cannot desynchronise it.

Writes the payload to .sb_cache/payload_extract.json and prints a
schema summary: top-level keys, row count, column list with fill rates, and
the real vocabulary of setup / plan / EP / IPO-like columns.

Why: the §6.3 glyphs for EP, "any other setup" and thin liquidity must key on
fields that actually exist in the payload. This tool replaces guessing.

Usage:
  py tools/sb_payload_extract.py
  py tools/sb_payload_extract.py --file <artifact.html> --no-write
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
DEFAULT_FILE = HERE / "market_map_preview_signal.html"
# generated cache, deliberately outside design/: it is a 30 MB regenerable
# extract of the built payload, not a curated design artifact.
OUT = HERE / ".sb_cache" / "payload_extract.json"


def find_payload(html: str):
    """Return (obj, start_idx, end_idx) for the inlined DATA object."""
    m = re.search(r"const\s+DATA\s*=\s*window\.DATA\s*=\s*", html)
    if not m:
        m = re.search(r"\bDATA\s*=\s*(?=\{)", html)
        if not m:
            raise SystemExit("FAIL: no 'const DATA = window.DATA =' anchor found.")
    brace = html.index("{", m.end())
    dec = json.JSONDecoder()
    obj, end = dec.raw_decode(html, brace)
    return obj, brace, end


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default=str(DEFAULT_FILE))
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--max-values", type=int, default=30)
    args = ap.parse_args()

    path = Path(args.file)
    if not path.is_file():
        print(f"FAIL: no such file {path}")
        return 2
    html = path.read_text(encoding="utf-8", errors="replace")
    print(f"artifact : {path.name}  ({path.stat().st_size:,} bytes)")

    data, s, e = find_payload(html)
    print(f"payload  : chars {s:,}..{e:,}  ({e - s:,} chars)")

    print(f"\n== top-level keys ({len(data)}) ==")
    for k in sorted(data):
        v = data[k]
        if isinstance(v, dict):
            print(f"  {k:<18} dict  keys={len(v)}")
        elif isinstance(v, list):
            print(f"  {k:<18} list  len={len(v)}")
        else:
            print(f"  {k:<18} {type(v).__name__}  {str(v)[:40]}")

    if not args.no_write:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(data), encoding="utf-8")
        print(f"\nwritten  : {OUT}")

    rows = data.get("rows")
    if not isinstance(rows, dict):
        print("\nNOTE: DATA.rows absent or not a dict; dumping keys only.")
        return 0
    cols = rows.get("cols") or []
    recs = rows.get("data") or []
    print(f"\n== DATA.rows: {len(recs)} records x {len(cols)} cols ==")
    if not recs or not cols:
        print("FAIL: rows empty.")
        return 1

    colwise = isinstance(recs[0], list)
    print(f"orientation: {'columnar (list per record)' if colwise else 'dict per record'}")

    print(f"\n== per-column fill rate ==")
    print(f"  {'column':<24} {'nonnull':>8} {'fill%':>7}  first")
    for ci, name in enumerate(cols):
        vals = []
        for rec in recs:
            try:
                vals.append(rec[ci] if colwise else rec.get(name))
            except (IndexError, AttributeError):
                vals.append(None)
        nn = [v for v in vals if v not in (None, "", [], {})]
        pct = 100.0 * len(nn) / len(vals) if vals else 0.0
        first = str(nn[0])[:34] if nn else ""
        print(f"  {str(name):<24} {len(nn):>8} {pct:>6.1f}%  {first}")

    interesting = [c for c in cols
                   if re.search(r"setup|plan|family|\bep\b|event|ipo|listed|adtv|liq|thin|age",
                                str(c), re.I)]
    if interesting:
        print("\n== vocabulary of setup / plan / EP / IPO / liquidity columns ==")
        for name in interesting:
            ci = cols.index(name)
            c: Counter = Counter()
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
            print(f"\n  -- {name}  ({len(c)} distinct) --")
            for val, n in c.most_common(args.max_values):
                print(f"     {val[:58]:<58} {n}")
            if len(c) > args.max_values:
                print(f"     ... +{len(c) - args.max_values} more")
    return 0


if __name__ == "__main__":
    sys.exit(main())
