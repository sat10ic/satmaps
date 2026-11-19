#!/usr/bin/env python3
"""Checks on web/public/data/step_bars.json (the step screens' daily candles). Reads the file only, so it runs anywhere; with BHAV set it also
re-reads three stocks from the price store by a second route (raw NSE columns, no adjustment) on days with no bonus or split.
Usage, from SatMaps/: python3 web/tools/test_build_step_bars.py     (BHAV=<nightly store> adds the second-route checks)"""
import json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; DATA = ROOT / "web" / "public" / "data"
ok = bad = 0
def check(c, msg, got=None):
    global ok, bad
    if c: ok += 1
    else: bad += 1; print("FAIL", msg, got if got is not None else "")
D = json.loads((DATA / "step_bars.json").read_text(encoding="utf-8")); P = json.loads((DATA / "poly_read.json").read_text(encoding="utf-8"))
M = D["_meta"]; cal = M["dates"]; rows = D["rows"]; close = {str(r["sym"]): float(r["close"]) for r in P["rows"]}
check(M["session"] == P["market"]["session"] == cal[-1], "the file's session is tonight's read and the calendar ends on it", (M["session"], P["market"]["session"], cal[-1]))
check(cal == sorted(set(cal)) and len(cal) == M["sessions"], "calendar: unique, ascending, the stated number of sessions", len(cal))
check(M["symbols"] == len(rows) and not M["not_written"], "every wanted stock was written", M["not_written"])
want = {str(r["sym"]) for r in P["rows"] if (r.get("evidence") or {}).get("tier_class") in ("beats", "money")}
check(want <= set(rows), "every stock whose kind of setup beats random tonight has candles", sorted(want - set(rows))[:5])
for sym, r in rows.items():
    d = r.get("d") or cal[-r["n"]:]; n = len(d)
    check(all(len(r[k]) == n for k in "ohlcv") and n >= 2 and d[-1] == M["session"], f"{sym}: five series of one length ending tonight", n)
    check(all(r["l"][i] <= min(r["o"][i], r["c"][i]) + 0.011 and r["h"][i] >= max(r["o"][i], r["c"][i]) - 0.011 and r["l"][i] > 0 and r["v"][i] >= 0 for i in range(n)), f"{sym}: every day's low <= open, close <= high; volume not negative")
    check(abs(r["c"][-1] - close[sym]) <= 0.011, f"{sym}: last close equals the engine's close", (r["c"][-1], close[sym]))
if os.environ.get("BHAV"):
    sys.path.insert(0, str(Path(__file__).resolve().parent)); import warnings; warnings.simplefilter("ignore")
    import numpy as np, panel_ca
    Pn = panel_ca.load_panel(); col = {str(s): j for j, s in enumerate(Pn.syms)}; done = 0
    for sym, r in rows.items():
        j = col[sym]; raw_c = np.asarray(Pn.C[-len(r["c"]):, j], float); adj = np.asarray(Pn.AC[-len(r["c"]):, j], float)
        if "d" in r or not np.all(np.isfinite(raw_c)) or np.nanmax(np.abs(adj / raw_c - 1)) > 1e-9: continue      # second route only where no adjustment applies
        O, Hh, L, V = (np.asarray(a[-len(r["c"]):, j], float) for a in (Pn.O, Pn.Hh, Pn.L, Pn.V))
        check(np.allclose(r["c"], raw_c, atol=0.011) and np.allclose(r["o"], O, atol=0.011) and np.allclose(r["h"], Hh, atol=0.011) and np.allclose(r["l"], L, atol=0.011) and np.allclose(r["v"], V, atol=0.6), f"{sym}: equals the raw NSE open, high, low, close and volume (no bonus or split in the window)")
        done += 1
        if done == 3: break
    check(done == 3, "three stocks re-read from the raw columns", done)
print(f"{ok} passed, {bad} failed"); sys.exit(1 if bad else 0)
