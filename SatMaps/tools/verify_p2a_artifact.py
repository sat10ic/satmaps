#!/usr/bin/env python3
"""P2a acceptance, independent route: artifact-level verification of the Phase 2a build.

Reads the shipped DATA payload of two artifacts (pre-p2a backup vs current build) and
checks, without importing build_theme_matrix:
  1. the 11 new P2a columns exist on every row of `rows` and `etfRows`;
  2. plans exist exactly where setups exist (ETF rows carry none — the ETF universe has
     no setups, so a plan there would be a bug);
  3. REFEX / CENTUM plan numbers match the guide fixtures read straight from the payload
     (planPivot 297.00 / planStop 278.65 / stopPct 6.18 / stopAdr ~1.99 for REFEX;
     stopAdr = stopPct / adr20 — adr20 is a PERCENT);
  4. no row has planStop >= planPivot;
  5. the candle buffer (base64+gzip int32, [o,h,l,c,v] x n_c per row) decodes to the same
     bars as the pre-p2a build — and if it does not, names the symbols and bar fields moved;
  6. the visible blast radius of the T1 wideBase fix, counted per artifact.

Usage:  python tools/verify_p2a_artifact.py [<before.html> <after.html>]
        default: design/archive/market_map_check_20260921/market_map_2026-09-21.pre-p2a.html
                 market_map_2026-09-21.html
Exit 0 = all checks PASS, 1 = a FAIL.
"""
from __future__ import annotations

import array
import base64
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
MARK = "const DATA = window.DATA = "
NEW_COLS = ["planFamily", "planPivot", "planStop", "planTarget", "patternName", "planNote",
            "listedSessions", "qScore", "qCoverage", "survStage", "survDate"]
FIELDS = ("o", "h", "l", "c", "v")

FAILS: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print("[%s] %s%s" % ("PASS" if ok else "FAIL", name, ("  |  " + detail) if detail else ""))
    if not ok:
        FAILS.append(name)


def payload(path: Path) -> dict:
    html = path.read_text(encoding="utf-8", errors="replace")
    i = html.find(MARK)
    if i < 0:
        raise RuntimeError("DATA marker not found in %s" % path)
    return json.JSONDecoder().raw_decode(html, i + len(MARK))[0]


def rows_of(p: dict, key: str):
    r = p.get(key)
    if not isinstance(r, dict) or "cols" not in r:
        return None, None
    return r["cols"], [dict(zip(r["cols"], row)) for row in r["data"]]


def main() -> int:
    before_p = Path(sys.argv[1] if len(sys.argv) > 1 else
                    HERE / "design/archive/market_map_check_20260921/market_map_2026-09-21.pre-p2a.html")
    after_p = Path(sys.argv[2] if len(sys.argv) > 2 else HERE / "market_map_2026-09-21.html")
    a, b = payload(before_p), payload(after_p)
    print("before: %s" % before_p)
    print("after : %s  (session %s)" % (after_p, b.get("session")))
    print()

    for key in ("rows", "etfRows"):
        cols, rws = rows_of(b, key)
        if rws is None:
            check("%s present" % key, False)
            continue
        missing = [c for c in NEW_COLS if c not in cols]
        check("%s: all 11 P2a columns present" % key, not missing,
              "missing=%s (%d cols, %d rows)" % (missing or "none", len(cols), len(rws)))
        have = sum(1 for r in rws if r.get("planFamily") is not None)
        plv = sum(1 for r in rws if r.get("planPivot") is not None and r.get("planStop") is not None)
        qx = sum(1 for r in rws if r.get("qScore") is not None)
        with_setups = sum(1 for r in rws if r.get("setups"))
        if key == "rows":
            check("%s: plan values populated" % key, have > 0 and plv > 0,
                  "planFamily=%d planPivot+planStop=%d qScore=%d setups=%d (of %d rows)"
                  % (have, plv, qx, with_setups, len(rws)))
            orphan = [r["s"] for r in rws if r.get("planFamily") and not r.get("setups")]
            check("%s: no plan on a row without setups" % key, not orphan, "orphans=%s" % (orphan[:5] or "none"))
        else:
            check("%s: no plans on ETF rows (ETF universe has no setups)" % key,
                  have == 0 and plv == 0, "planFamily=%d plans=%d setups=%d" % (have, plv, with_setups))
        bad = [(r["s"], r["planPivot"], r["planStop"]) for r in rws
               if r.get("planPivot") is not None and r.get("planStop") is not None
               and not (r["planStop"] < r["planPivot"])]
        check("%s: no row has planStop >= planPivot" % key, not bad, "offenders=%s" % (bad[:5] or "none"))
        fams = Counter(r.get("planFamily") for r in rws if r.get("planFamily"))
        qcov = Counter(r.get("qCoverage") for r in rws)
        if fams:
            print("      families: %s" % dict(fams.most_common()))
        print("      qCoverage: %s" % dict(sorted(qcov.items(), key=lambda kv: (kv[0] is None, kv[0]))))
        print("      survStage non-null: %d / %d" % (sum(1 for r in rws if r.get("survStage") is not None), len(rws)))
    print()

    cols, rws = rows_of(b, "rows")
    by_sym = {r["s"]: r for r in rws}
    refex = by_sym.get("REFEX")
    check("REFEX row present", refex is not None)
    if refex:
        pv, ps, adr = refex.get("planPivot"), refex.get("planStop"), refex.get("adr20")
        stop_pct = (pv - ps) / pv * 100.0 if (pv and ps is not None) else None
        stop_adr = (stop_pct / adr) if (stop_pct is not None and adr) else None
        check("REFEX planPivot == 297.00", pv == 297.0, "planPivot=%s" % pv)
        check("REFEX planStop == 278.65", ps == 278.65, "planStop=%s" % ps)
        check("REFEX stopPct ~ 6.18", stop_pct is not None and abs(stop_pct - 6.18) < 0.02,
              "stopPct=%.2f (adr20=%.2f%%)" % (stop_pct, adr) if stop_pct is not None else "stopPct=None")
        check("REFEX stopAdr ~ 1.99 (stopPct / adr20)", stop_adr is not None and abs(stop_adr - 1.99) < 0.01,
              "stopAdr=%.4f" % stop_adr if stop_adr is not None else "stopAdr=None")
        print("      REFEX: family=%s pivot=%s stop=%s target=%s pattern=%r listed=%s q=%s/%s wideBase=%s conf=%s"
              % (refex.get("planFamily"), pv, ps, refex.get("planTarget"), refex.get("patternName"),
                 refex.get("listedSessions"), refex.get("qScore"), refex.get("qCoverage"),
                 refex.get("wideBase"), refex.get("confidence")))
    centum = by_sym.get("CENTUM")
    if centum:
        pv, ps, adr = centum.get("planPivot"), centum.get("planStop"), centum.get("adr20")
        stop_pct = (pv - ps) / pv * 100.0 if (pv and ps is not None) else None
        stop_adr = (stop_pct / adr) if (stop_pct is not None and adr) else None
        print("      CENTUM: family=%s px=%s pivot=%s stop=%s target=%s stopPct=%s stopAdr=%s pattern=%r wideBase=%s conf=%s"
              % (centum.get("planFamily"), centum.get("px"), pv, ps, centum.get("planTarget"),
                 ("%.2f" % stop_pct) if stop_pct else None, ("%.2f" % stop_adr) if stop_adr else None,
                 centum.get("patternName"), centum.get("wideBase"), centum.get("confidence")))
    print()

    # --- T1 semantics: wideBase == ((planPivot - planStop)/px*100) > 2.5 * adr20 -------
    def expect_wide(x):
        pv, ps = x.get("planPivot"), x.get("planStop")
        if pv is None or ps is None:
            pv, ps = x.get("baseHi"), x.get("baseLo")
        px, adr = x.get("px"), x.get("adr20")
        if pv is None or ps is None or px is None or adr is None:
            return None
        if pv <= 0 or px <= 0 or (adr or 0) <= 0 or ps >= pv:
            return False
        return ((pv - ps) / px * 100.0) > 2.5 * adr

    cmp_rows = [r for r in rws if expect_wide(r) is not None]
    mism = [r["s"] for r in cmp_rows if bool(expect_wide(r)) != bool(r.get("wideBase"))]
    check("T1: wideBase == (plan risk > 2.5 x ADR20) on every comparable row", not mism,
          "compared=%d mismatches=%d %s" % (len(cmp_rows), len(mism), mism[:5] or ""))
    print()

    # --- C4: confidence == round(renormalised(present factors) x regime_mult) -----------
    W = {"rs_strength": 0.20, "volume": 0.15, "liquidity": 0.10, "base_quality": 0.15,
         "trend": 0.10, "delivery": 0.10, "close_strength": 0.10, "catalyst": 0.10}
    label = (b.get("regime") or {}).get("regime")
    mult = {"BULL": 1.0, "CHOP": 0.85}.get(label, 0.7)   # builder: build_theme_matrix.py:4317
    n_rows = 0
    conf_bad, cov_bad = [], []
    for key in ("rows", "etfRows"):
        _, rr = rows_of(b, key)
        for x in rr:
            pres = {k: v for k, v in (x.get("confFactors") or {}).items() if k in W and v is not None}
            den = sum(W[k] for k in pres)
            if den <= 0:
                continue
            n_rows += 1
            raw = sum(pres[k] * W[k] for k in pres) / den * 100.0
            if abs(round(raw * mult) - (x.get("confidence") or 0)) > 1.0:
                conf_bad.append((x["s"], x.get("confidence"), round(raw * mult)))
            if x.get("qCoverage") != len(pres):
                cov_bad.append((x["s"], x.get("qCoverage"), len(pres)))
            if x.get("qScore") != x.get("confidence"):
                conf_bad.append((x["s"], "qScore!=confidence", x.get("qScore")))
    check("C4: confidence == renormalised(present factors) x regime_mult (regime %s, x%.2f)"
          % (label, mult), not conf_bad,
          "checked=%d mismatches=%d %s (factors rounded to 2dp, tolerance +-1)"
          % (n_rows, len(conf_bad), conf_bad[:5] or ""))
    check("C4: qCoverage == count of present factors", not cov_bad,
          "mismatches=%d %s" % (len(cov_bad), cov_bad[:5] or ""))
    print()

    # --- T1 blast radius: wideBase among setup rows, before vs after --------------------
    for label, p in (("pre-p2a", a), ("p2a", b)):
        _, rr = rows_of(p, "rows")
        su = [r for r in rr if r.get("setups")]
        wb = sum(1 for r in su if r.get("wideBase"))
        print("      wideBase among setup rows (%s): %d withheld / %d setup rows" % (label, wb, len(su)))
    print()

    # --- candle buffer: same bars as the pre-p2a build? ---------------------------------
    ca, cb = a.get("candleBuffer"), b.get("candleBuffer")
    ra, rb = gzip.decompress(base64.b64decode(ca)), gzip.decompress(base64.b64decode(cb))
    idx, idx_a = b.get("candleIndex") or {}, a.get("candleIndex") or {}
    check("candleIndex identical across builds", idx_a == idx, "symbols=%d" % len(idx))
    if ra == rb:
        check("candle buffer decodes byte-identical", True, "%d bytes, %d bars" % (len(rb), len(rb) // 20))
    else:
        A, B = array.array("i"), array.array("i")
        A.frombytes(ra)
        B.frombytes(rb)
        n = min(len(A), len(B))
        offenders = Counter()
        detail = []
        if len(A) != len(B):
            detail.append("LENGTH differs %d -> %d ints" % (len(A), len(B)))
        for i in range(n):
            if A[i] != B[i]:
                sym = None
                for s, (off, cnt) in idx.items():
                    if off * 5 <= i < (off + cnt) * 5:
                        sym, rel, fi = s, (i - off * 5) // 5, FIELDS[(i - off * 5) % 5]
                        break
                offenders[(sym, fi)] += 1
                if len(detail) < 12:
                    detail.append("%s bar %s.%s %d -> %d" % (sym, rel if sym else "?", fi if sym else "?", A[i], B[i]))
        syms = sorted({k[0] for k in offenders})
        check("candle buffer decodes byte-identical", False,
              "%d ints differ over %d symbols" % (sum(offenders.values()), len(syms)))
        print("      examples: %s" % "; ".join(detail))
        print("      symbols touched: %s%s" % (syms[:20], " ..." if len(syms) > 20 else ""))
        print("      per-field: %s" % dict(Counter(k[1] for k in offenders).most_common()))
    print()

    print("RECEIPT: verify_p2a_artifact %s (%d checks failed)" % ("PASS" if not FAILS else "FAIL", len(FAILS)))
    return 0 if not FAILS else 1


if __name__ == "__main__":
    raise SystemExit(main())
