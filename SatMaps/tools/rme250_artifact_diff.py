#!/usr/bin/env python3
"""A7 acceptance, independent route: artifact-level before/after diff.

Compares the embedded DATA payload of two SatMaps artifacts (pre-rme250 backup vs the
current build) key by key, and then row-column by row-column, so that ANY change beyond
the new rme250/rmeNote fields is surfaced rather than assumed away.

Usage:
  python tools/rme250_artifact_diff.py <before.html> <after.html>
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

MARK = "const DATA = window.DATA = "
G65_NEW = {"rme250", "rmeNote"}
SPOT = ["adr20", "rs63", "dist52Hi", "dist52Lo", "rmv", "rme100", "rme250", "rmeNote"]


def extract(path: Path) -> dict:
    html = path.read_text(encoding="utf-8", errors="replace")
    i = html.find(MARK)
    if i < 0:
        raise RuntimeError("marker not found in %s" % path)
    obj, _end = json.JSONDecoder().raw_decode(html, i + len(MARK))
    return obj


def fp(value) -> str:
    """Stable fingerprint of any JSON value (no giant strings in the report)."""
    if isinstance(value, str):
        return "str(%d) sha=%s" % (len(value), hashlib.sha256(value.encode("utf-8", "replace")).hexdigest()[:12])
    blob = json.dumps(value, sort_keys=True, separators=(",", ":"))
    return "%s(%d) sha=%s" % (type(value).__name__, len(blob), hashlib.sha256(blob.encode()).hexdigest()[:12])


def rows_of(payload: dict, key: str):
    r = payload.get(key)
    if not isinstance(r, dict) or "cols" not in r:
        return None, None
    return r["cols"], r["data"]


def sym_col(cols):
    for c in cols:
        if c and c.lower() in ("sym", "symbol", "ticker", "s"):
            return c
    for c in cols:
        if c and "sym" in c.lower():
            return c
    return None


def main():
    before_p = Path(sys.argv[1]).resolve()
    after_p = Path(sys.argv[2]).resolve()
    b = extract(before_p)
    a = extract(after_p)
    print("BEFORE %s  (sha256 %s)" % (before_p.name, hashlib.sha256(before_p.read_bytes()).hexdigest()[:16]))
    print("AFTER  %s  (sha256 %s)" % (after_p.name, hashlib.sha256(after_p.read_bytes()).hexdigest()[:16]))
    print()

    print("=== (1) top-level key fingerprints ===")
    keys = sorted(set(b) | set(a))
    changed_top = []
    for k in keys:
        if k not in b or k not in a:
            print("  %-16s PRESENT-ONLY-IN-%s" % (k, "after" if k not in b else "before"))
            changed_top.append(k)
            continue
        fb, fa = fp(b[k]), fp(a[k])
        same = fb == fa
        if not same:
            changed_top.append(k)
        print("  %-16s %s %s" % (k, "SAME " if same else "DIFF ", fb if same else "%s -> %s" % (fb, fa)))
    print()

    for key in ("rows", "etfRows"):
        cb, db = rows_of(b, key)
        ca, da = rows_of(a, key)
        if cb is None or ca is None:
            print("=== (%s) absent ===" % key)
            continue
        print("=== (2) %s column-level diff (%d cols before / %d after, %d rows before / %d after) ==="
              % (key, len(cb), len(ca), len(db), len(da)))
        cols_changed = [c for c, x in zip(cb, ca) if c != x]
        if cols_changed:
            print("  !! column ORDER/NAMES differ at: %s" % cols_changed[:20])
        added = [c for c in ca if c not in cb]
        removed = [c for c in cb if c not in ca]
        if added:
            print("  columns ADDED   : %s" % added)
        if removed:
            print("  columns REMOVED : %s" % removed)
        if len(db) != len(da):
            print("  !! row COUNT differs: %d -> %d" % (len(db), len(da)))

        sc = sym_col(cb)
        print("  symbol column   : %r" % sc)
        bi = {c: i for i, c in enumerate(cb)}
        ai = {c: i for i, c in enumerate(ca)}

        def norm(rows, idx):
            out = {}
            for r in rows:
                if isinstance(r, dict):
                    sym = r.get(sc)
                    out[sym] = r
                else:
                    out[r[idx[sc]]] = r
            return out

        rb, ra = norm(db, bi), norm(da, ai)
        only_b = sorted(set(rb) - set(ra))
        only_a = sorted(set(ra) - set(rb))
        if only_b:
            print("  !! symbols only BEFORE: %s" % only_b[:20])
        if only_a:
            print("  !! symbols only AFTER : %s" % only_a[:20])

        common = sorted(set(rb) & set(ra))
        col_changes = {}
        for sym in common:
            x, y = rb[sym], ra[sym]
            for c in cb:
                if c not in ai:
                    continue
                vx = x.get(c) if isinstance(x, dict) else x[bi[c]]
                vy = y.get(c) if isinstance(y, dict) else y[ai[c]]
                if vx != vy:
                    col_changes.setdefault(c, []).append((sym, vx, vy))
        print("  compared symbols : %d common (%d before-only, %d after-only)" % (len(common), len(only_b), len(only_a)))
        if not col_changes:
            print("  RESULT: every column identical on every symbol -> rme250 change is additive-null")
        else:
            print("  columns with value changes (%d):" % len(col_changes))
            for c in sorted(col_changes, key=lambda k: -len(col_changes[k])):
                hits = col_changes[c]
                unexpected = "UNEXPECTED" if c not in G65_NEW else "expected(new field)"
                print("    %-14s %5d rows changed   [%s]" % (c, len(hits), unexpected))
                for sym, vx, vy in hits[:3]:
                    print("        %-12s %r -> %r" % (sym, vx, vy))
        print()

        print("=== (3) %s spot fields ===" % key)
        for c in SPOT:
            if c in bi or c in ai:
                if c in bi and c in ai:
                    nonnull_b = sum(1 for r in db if (r.get(c) if isinstance(r, dict) else r[bi[c]]) is not None)
                    nonnull_a = sum(1 for r in da if (r.get(c) if isinstance(r, dict) else r[ai[c]]) is not None)
                    ch = len(col_changes.get(c, []))
                    print("  %-10s non-null %5d -> %5d   changed rows %5d" % (c, nonnull_b, nonnull_a, ch))
                else:
                    print("  %-10s present in only one artifact" % c)
        print()
        sample = ["RELIANCE", "TCS", "HDFCBANK", "SBIN", "INFY"]
        print("  sample rows (before -> after):")
        for s in sample:
            if s in rb and s in ra:
                line = []
                for c in ("rme100", "rme250", "adr20", "rs63"):
                    if c in bi and c in ai:
                        vx = rb[s].get(c) if isinstance(rb[s], dict) else rb[s][bi[c]]
                        vy = ra[s].get(c) if isinstance(ra[s], dict) else ra[s][ai[c]]
                        line.append("%s %r->%r" % (c, vx, vy))
                print("    %-10s %s" % (s, "  ".join(line)))
        print()

    print("=== (4) verdict ===")
    print("  top-level keys with any change: %s" % (changed_top or "none"))


if __name__ == "__main__":
    sys.exit(main())
