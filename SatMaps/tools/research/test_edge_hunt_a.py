#!/usr/bin/env python3
"""Script-style checks for tools/research/edge_hunt_a.py. Usage, from SatMaps/: BHAV=<folder> python3 tools/research/test_edge_hunt_a.py [--fast]

1. registration md5 guard: the script refuses a changed registration.
2. CloseExit on a synthetic panel: stop, gap, X3 / MA20 next-open exits, horizon.
3. baseline reproduction: the audited LEADER_95 accounts (with / without newly-liquid signals) through asym_portfolio.py's own engine on the
   study's loader, exactly; and run_account == asym_portfolio.run_portfolio (trades and curve) on that loader and on the corrected one.
4. no look-ahead: every evening's candidates (raw entry and stops, status, ranks, state, liquid age) on a store cut at 2026-06-01 equal the
   window store's, except cells of the inherited whole-store fund label.
5. the JSON (if present) is consistent with the support rule's own inputs.
--fast skips 3 and 4 (they reload the store: several minutes).
"""
import json, sys, types
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[1] / "web" / "tools"))
import edge_hunt_a as E

FAST = "--fast" in sys.argv
ok = 0


def check(cond, msg):
    global ok
    if not cond: raise SystemExit(f"FAIL: {msg}")
    ok += 1; print("ok", msg)


# 1. registration guard
check(E.check_registration() == E.REG_MD5, "registration md5 matches")
orig = E.REG_MD5; E.REG_MD5 = "0" * 32
try:
    E.check_registration(); raise AssertionError
except SystemExit as e:
    check("refusing" in str(e), "changed registration is refused")
E.REG_MD5 = orig

# 2. CloseExit on a synthetic panel (one stock)
def panel(o, h, l, c):
    P = types.SimpleNamespace(); P.AO, P.AH, P.AL, P.AC = (np.array(x, float)[:, None] for x in (o, h, l, c)); return P

P = panel([10, 10, 11, 12, 11, 9], [10.5, 11, 12, 12.5, 11, 9.5], [9.8, 9.9, 10.8, 11.5, 10.5, 8.5], [10, 11, 12, 11.6, 10.4, 9])
x = E.CloseExit(P, 0, 0, 10.0, 9.5, "X3", 5.0, None)       # 3 normal days = 15% under the highest close
ev = [x.step(u) for u in range(6)]
check(x.done and x.reason == "gap under stop" and ev[5] == [(1.0, 9.0)] and not any(ev[:5]), "X3: no 15% give-back; an open under the stop exits at the open")
x = E.CloseExit(P, 0, 0, 10.0, 9.0, "X3", 2.0, None)        # 6% under the highest close (12): 11.28; close 10.4 on bar 4 -> out at bar 5 open
ev = [x.step(u) for u in range(6)]
check(x.done and x.reason == "exit rule" and ev[5] == [(1.0, 9.0)] and ev[4] == [], "X3 signals on the close and sells at the next open")
MA = np.full((6, 1), 10.8)
x = E.CloseExit(P, 0, 0, 10.0, 9.0, "MA20", 2.0, MA)        # close 10 < 10.8 on bar 0 -> out at bar 1 open 10
ev = [x.step(u) for u in range(3)]
check(x.done and ev[1] == [(1.0, 10.0)] and abs(x.exit_r) < 1e-12, "MA20 close under the average sells at the next open")
P2 = panel([10] * 45, [10.2] * 45, [9.9] * 45, [10.1] * 45)
x = E.CloseExit(P2, 0, 0, 10.0, 9.0, "X3", 2.0, None); ev = [x.step(u) for u in range(45)]
check(x.done and x.reason == "horizon" and ev[39] == [(1.0, 10.1)], "40-session limit sells at the 40th close")

if not FAST:
    # 3. reproduction and engine equivalence
    rep = E.reproduce()
    check(rep["with"]["reproduces_audited"] and rep["with"]["return_pct"] == 70.05 and rep["with"]["starts_median_pct"] == 41.67, "audited LEADER_95 with newly-liquid reproduced (+70.05%, median +41.67%)")
    check(rep["without"]["reproduces_audited"] and rep["without"]["return_pct"] == 29.62 and rep["without"]["starts_min_pct"] == 23.9, "audited seasoned LEADER_95 reproduced (+29.62%, worst +23.9%)")
    check(all(v["identical_trades_and_curve"] for v in rep["engine_equivalence_stalk_core"].values()), "run_account == asym_portfolio.run_portfolio on the study's loader")
    P, AGE = E.load("panel_fixed", E.WINDOW_UNTIL); days = E.prepare(P, AGE)
    eq = E.engine_equivalence(P, days)
    check(all(v["identical_trades_and_curve"] for v in eq.values()), "run_account == asym_portfolio.run_portfolio on the corrected loader")
    # exits cross-checked: X3 against wave_core.walk (ride the wave's X3), MA20 against a plain loop with np.nanmean
    import wave_core as W
    MA = E.ma20_all(P); sig = []
    o = E.leader_orders(days, E.BASE)
    for t in sorted(days):
        d = days[t]
        for i in o[t]:
            if d["status"]["LOW3"][i] == 0: sig.append((t, int(d["js"][i]), float(d["entry"][i]), float(d["stop"]["LOW3"][i]), float(d["adr"][i])))
    sig = sig[:400]
    def mine(kind, t, j, en, st, adr):
        x = E.CloseExit(P, j, t + 1, en, st, kind, adr, MA)
        for u in range(t + 1, min(P.T, t + 1 + E.HORIZON)):
            x.step(u)
            if x.done: break
        return x.exit_r if x.done else x.mark_r()
    Wn = W.windows(P, [s_[1] for s_ in sig], [s_[0] + 1 for s_ in sig])
    wr = W.walk(Wn, np.array([s_[2] for s_ in sig]), np.array([s_[3] for s_ in sig]), np.array([s_[4] for s_ in sig]), "X3")["gross_R"]
    mr = np.array([mine("X3", *s_) for s_ in sig])
    check(np.allclose(mr, wr, atol=1e-9), f"X3 exit equals wave_core.walk X3 on {len(sig)} leader trades (max diff {np.max(np.abs(mr - wr)):.2e})")
    def plain_ma20(t, j, en, st, adr):
        pend = False; lastc = en
        for u in range(t + 1, min(P.T, t + 1 + E.HORIZON)):
            o_, l_, c_ = P.AO[u, j], P.AL[u, j], P.AC[u, j]
            if not np.isfinite(c_): continue
            if pend: return ((o_ if np.isfinite(o_) else c_) - en) / (en - st)
            if np.isfinite(o_) and o_ <= st: return (o_ - en) / (en - st)
            if l_ <= st: return (st - en) / (en - st)
            if c_ < np.nanmean(P.AC[u - 19:u + 1, j]): pend = True
            lastc = c_
        return (lastc - en) / (en - st)
    pr = np.array([plain_ma20(*s_) for s_ in sig]); mr = np.array([mine("MA20", *s_) for s_ in sig])
    check(np.allclose(mr, pr, atol=1e-9), f"MA20 exit equals a plain loop on {len(sig)} leader trades")
    # 4. cut-store no-look-ahead
    import asym_core as A
    cc = E.cut_check(days, P, A.fund_symbol_mask(P))
    check(cc["passes"] and cc["evenings_compared"] > 100, f"cut store: {cc['evenings_compared']} evenings, {cc['stock_evenings_compared']} stock-evenings, ordinary-stock mismatches {cc['mismatches_ordinary_stocks']} (fund-label cells {cc['mismatches_fund_labelled_symbols']}; exact-tie rank shifts {cc['rank_tie_breaks']})")

# 5. JSON consistency
if E.OUT.exists():
    d = json.loads(E.OUT.read_text(encoding="utf-8")); C = d["support_rule"]["conditions"]
    check(d["_meta"]["registration_md5"] == E.REG_MD5, "JSON built under this registration")
    check(C["C2"]["positive"] == sum(d["variants"]["table"][n]["starts"]["median_pct"] > 0 for n, _ in E.VARIANTS), "C2 count recomputed from the variant table")
    check(C["C5"]["pass"] == all(v["median_pct"] > 0 for v in d["time"]["leave_one_quarter_out"].values()), "C5 recomputed from leave-one-quarter-out")
    check(d["support_rule"]["passed"] == all(v["pass"] for v in C.values()), "verdict = all six conditions")
    check(d["reproduction"]["without"]["reproduces_audited"], "JSON carries the exact reproduction")
print(f"{ok} checks passed")
