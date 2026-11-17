#!/usr/bin/env python3
"""Tests for panel_ca.py. Run: BHAV=<folder> python3 web/tools/test_panel_ca.py"""
import os, sys, warnings
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent)); warnings.simplefilter("ignore")
import panel_fixed, panel_ca
n = [0, 0]
def ok(c, msg):
    n[0 if c else 1] += 1
    if not c: print("FAIL", msg)

ok(panel_ca.infer_ratio(402.2, 84.0) == (5, True), "4:1 bonus, open near a fifth")
ok(panel_ca.infer_ratio(1000.0, 101.0) == (10, True), "1:10 split")
ok(panel_ca.infer_ratio(300.0, 152.0) == (2, True), "1:1 bonus")
ok(panel_ca.infer_ratio(100.0, 7.0)[1] is False, "an open that fits no ratio is not accepted")
ok({"IEX", "POLICYBZR"} <= panel_ca.fno_symbols(), "futures-and-options list read")
ok(panel_ca.infer_ratio(np.nan, 10.0) == (None, False), "no previous print")
if os.environ.get("BHAV"):
    os.environ.pop("STALK_UNTIL", None)
    P0 = panel_fixed.load_panel(); AC0 = P0.AC.copy()
    Pn = panel_ca.apply_ratios(panel_fixed.load_panel(), resolve=False)
    ok(np.array_equal(Pn.AC, AC0, equal_nan=True), "with no day resolved the chain equals panel_fixed's")
    P = panel_ca.load_panel(); days = P.ca_days; res = [d for d in days if d.get("accepted")]
    ok(len(days) == int(P0.CA.sum()) and 0 < len(res) <= len(days), f"corporate-action days {len(days)}, resolved {len(res)}")
    c = [d for d in days if d["sym"] == "CUPID" and d["date"] == "2026-03-09"]
    ok(len(c) == 1 and c[0]["ratio"] == 5 and c[0]["accepted"], f"CUPID 2026-03-09 resolves to 5: {c}")
    j = P.syms.index("CUPID"); t = [str(d) for d in P.dates].index("2026-03-09")
    ok(abs(P.AC[t - 1, j] / P.AC[t, j] - (P.C[t - 1, j] / 5) / P.C[t, j]) < 1e-9, "CUPID's adjusted prices before the bonus are raw / 5")
    x = [d for d in days if d["sym"] == "IEX" and d["date"] == "2025-07-24"]; jj = P.syms.index("IEX"); tt = [str(d) for d in P.dates].index("2025-07-24")
    ok(len(x) == 1 and x[0].get("real_fall") and abs(P.AC[tt, jj] / P.AC[tt - 1, jj] - P.C[tt, jj] / P.C[tt - 1, jj]) < 1e-9 and P.C[tt, jj] / P.C[tt - 1, jj] - 1 < -0.25, f"IEX 2025-07-24 keeps its real fall: {x}")
    m = [d for d in days if d["sym"] == "MOTHERSON" and d["date"] == "2025-07-18"]; ok(len(m) == 1 and m[0]["ratio"] == 1.5 and m[0]["accepted"], f"MOTHERSON's 1:2 bonus is a ratio, not a crash: {m}")
    ok(sorted(d["sym"] for d in days if d.get("real_fall")) == ["IEX", "INDUSINDBK", "POLICYBZR"], "real falls kept")
    # unresolved cells and stocks without any corporate action are untouched
    noca = ~P0.CA.any(axis=0); ok(np.array_equal(P.AC[:, noca], AC0[:, noca], equal_nan=True), "stocks with no corporate-action day are unchanged")
    for d in [d for d in res if d.get("ratio")][:200]:
        jj = P.syms.index(d["sym"]); tt = [str(x) for x in P.dates].index(d["date"]); ok(abs(d["open"] / (d["prev_close"] / d["ratio"]) - 1) <= panel_ca.TOL + 1e-12, f"accepted ratio within tolerance {d}")
    # a store cut earlier gives the same ratios on the days it holds
    os.environ["STALK_UNTIL"] = "2026-06-01"; Pc = panel_ca.load_panel(); os.environ.pop("STALK_UNTIL")
    full = {(d["sym"], d["date"]): (d.get("ratio"), d.get("accepted")) for d in days}
    ok(all(full.get((d["sym"], d["date"])) == (d.get("ratio"), d.get("accepted")) for d in Pc.ca_days) and len(Pc.ca_days) > 0, "cut store: same ratios")
print(f"{n[0]} pass, {n[1]} fail"); sys.exit(1 if n[1] else 0)
