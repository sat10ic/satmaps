#!/usr/bin/env python3
"""Daily candles for the step screens (20 Nov 2026, owner: "Who uses line graphs anymore?").
For every stock that can lead the shortlist tonight (its kind of setup beats random or better, the strongest few, and anything held): the last
SESSIONS days of open, high, low, close and volume, adjusted for bonus and split days by the same loader the engine uses (panel_ca), so a split
does not draw a false gap. Volume is put in today's share terms (raw volume x raw close / adjusted close). Nothing is invented: a day the stock
did not trade is left out of its own series.
Usage, from SatMaps/: BHAV=<nightly store> python3 web/tools/build_step_bars.py [--out FILE] [--all-dir DIR]
Output: web/public/data/step_bars.json (tracked, the shortlist stocks; `_meta.dates` is the shared calendar and a row with `n` uses its last n days) and, per stock of tonight's read, web/public/data_fresh/candles/<S>.json
(not in git, same shape) so that any stock opened on the plan step has its candles in this copy."""
import json, sys, warnings
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(H)); warnings.simplefilter("ignore")
import panel_ca
DATA = ROOT / "web" / "public" / "data"; OUT = DATA / "step_bars.json"; ALL_DIR = ROOT / "web" / "public" / "data_fresh" / "candles"
SESSIONS = 160          # 110 drawn, 50 before them so the 50-day average exists from the first candle drawn
STRONGEST = 10          # the strongest rows are kept as well: the screen falls back to them when nothing is listed


def series(P, j, n=SESSIONS):
    """one stock's last n traded days: dates and adjusted open/high/low/close, volume in today's shares"""
    lo = max(0, P.T - n); ac, ao, ah, al, c, v = (np.asarray(a[lo:, j], float) for a in (P.AC, P.AO, P.AH, P.AL, P.C, P.V))
    ok = np.isfinite(ac) & np.isfinite(ao) & np.isfinite(ah) & np.isfinite(al) & (ac > 0) & np.isfinite(v)
    if not ok.any(): return None
    k = np.where(ok)[0]; av = v[k] * c[k] / ac[k]; r2 = lambda a: [round(float(x), 2) for x in a]
    return {"d": [str(P.dates[lo + i]) for i in k], "o": r2(ao[k]), "h": r2(ah[k]), "l": r2(al[k]), "c": r2(ac[k]), "v": [int(round(float(x))) for x in av]}


def wanted(poly, positions):
    rows = poly["rows"]; keep = {str(r["sym"]) for r in rows if (r.get("evidence") or {}).get("tier_class") in ("beats", "money")}
    keep |= {str(r["sym"]) for r in sorted(rows, key=lambda r: (-(float((r.get("state") or {}).get("rs63") or 0)), str(r["sym"])))[:STRONGEST]}
    keep |= {str(p.get("symbol") or p.get("sym")) for p in (positions or {}).get("positions", []) if p.get("symbol") or p.get("sym")}
    return keep


def main(argv):
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else OUT; all_dir = Path(argv[argv.index("--all-dir") + 1]) if "--all-dir" in argv else ALL_DIR
    poly = json.loads((DATA / "poly_read.json").read_text(encoding="utf-8")); session = str(poly["market"]["session"])
    pos_f = DATA / "positions_copilot.json"; positions = json.loads(pos_f.read_text(encoding="utf-8")) if pos_f.exists() else {}
    P = panel_ca.load_panel(); last = str(P.dates[-1])
    if last != session: raise SystemExit(f"the price store ends {last} but tonight's read is for {session}: candles not written")
    col = {str(s): j for j, s in enumerate(P.syms)}; keep = wanted(poly, positions); rows = {}; missing = []; n_all = 0
    all_dir.mkdir(parents=True, exist_ok=True)
    for r in poly["rows"]:
        sym = str(r["sym"]); j = col.get(sym); s = series(P, j) if j is not None else None
        if s is None or s["d"][-1] != session or abs(s["c"][-1] - float(r["close"])) > 0.011:
            if sym in keep: missing.append(sym)
            continue
        (all_dir / f"{sym}.json").write_text(json.dumps({"session": session, **s}, separators=(",", ":")), encoding="utf-8"); n_all += 1
        if sym in keep: rows[sym] = s
    dates = [str(d) for d in P.dates[-SESSIONS:]]
    for sym, s in rows.items():                 # the shared calendar is written once; a stock keeps its own dates only where they differ from its tail
        if s["d"] == dates[-len(s["d"]):]: rows[sym] = {"n": len(s["d"]), **{k: s[k] for k in "ohlcv"}}
    doc = {"_meta": {"built_by": "web/tools/build_step_bars.py", "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "session": session, "sessions": SESSIONS,
                     "prices": "NSE daily file through panel_ca: adjusted for bonus and split days; the last day equals the raw close", "volume": "shares, in today's terms",
                     "kept": "stocks whose kind of setup beats random or better tonight, the strongest %d, and anything held" % STRONGEST, "symbols": len(rows), "not_written": sorted(missing), "dates": dates,
                     "every_stock_copy": "web/public/data_fresh/candles/<S>.json (%d files, not in git)" % n_all}, "rows": dict(sorted(rows.items()))}
    out.write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    print(f"step_bars.json: {len(rows)} stocks x up to {SESSIONS} sessions to {session}; {n_all} per-stock copies; not written: {len(missing)}")


if __name__ == "__main__":
    main(sys.argv)
