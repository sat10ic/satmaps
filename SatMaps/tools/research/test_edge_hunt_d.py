#!/usr/bin/env python3
"""Checks for edge_hunt_d.py (second route; run from SatMaps/ with BHAV set): python3 tools/research/test_edge_hunt_d.py"""
import json, sys, warnings
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); warnings.simplefilter("ignore")
import edge_hunt_d as D
C, E = D.C, D.E
N = [0, 0]
def ok(c, msg):
    N[0 if c else 1] += 1
    if not c: print("FAIL", msg)


class FakeP: pass
def fake(o, h, l, c, dates):
    P = FakeP(); P.AO, P.AH, P.AL, P.AC = (np.array(x, float).reshape(-1, 1) for x in (o, h, l, c)); P.T, P.N, P.dates = len(c), 1, dates; return P


def main():
    import asym_core as A
    from datetime import date, timedelta
    D.check_registration()
    # 1. the core exit on a made-up stock: entry 100, stop 95 (risk 5). Day 3 trades through 115 (3x risk): half sold. Then it climbs for 60
    #    sessions (far past the 40-session limit), then falls; the core is sold at the open after the first week-end close under its 10-week average.
    d0 = date(2026, 1, 5); dates = []; k = 0
    while len(dates) < 140:
        x = d0 + timedelta(days=k); k += 1
        if x.weekday() < 5: dates.append(x.isoformat())
    c = [100, 101, 104, 116] + [116 + 0.5 * i for i in range(1, 70)] + [150 - 3.0 * i for i in range(1, 68)]; c = c[:140]
    o = [100] + c[:-1]; h = [max(a, b) + 0.2 for a, b in zip(o, c)]; l = [min(a, b) - 0.2 for a, b in zip(o, c)]
    P = fake(o, h, l, c, dates); wk, W10, E20 = D.slow_lines(P); Core = D.core_class(A, wk, W10, E20)
    x = Core(P, 0, 0, 100.0, 95.0, "10W"); ev = []
    for u in range(P.T):
        for e in x.step(u): ev.append((u, e))
        if x.done: break
    ok(ev[0][1] == (0.5, 115.0) and ev[0][0] == 3, f"half sold at 3x risk on day 3: {ev[:1]}")
    ok(len(ev) == 2 and ev[1][0] > 45 and x.reason == "core exit", f"core held past 40 sessions and sold by the slow exit: {ev} {x.reason}")
    u_sig = ev[1][0] - 1; ok(bool(wk[u_sig]) and c[u_sig] < W10[u_sig, 0] and ev[1][1][1] == o[ev[1][0]], "sold at the open after a week-end close under the 10-week average")
    prior = [u for u in range(4, u_sig) if wk[u] and np.isfinite(W10[u, 0]) and c[u] < W10[u, 0]]; ok(prior == [], f"no earlier week-end close under the average: {prior}")
    s = A.HalfTrail(P, 0, 0, 100.0, 95.0); n_s = None
    for u in range(P.T):
        s.step(u)
        if s.done: n_s = u; break
    ok(n_s is not None and n_s <= 40, f"the swing exit is out by session 40 ({n_s})")
    y = Core(P, 0, 0, 100.0, 95.0, "E20"); 
    for u in range(P.T):
        y.step(u)
        if y.done: break
    ok(y.reason == "core exit" and 45 < u < ev[1][0] + 1, f"the 20-session version sells earlier than the weekly one ({u} vs {ev[1][0]})")
    # a trade that never reaches 3x risk follows the swing rules exactly
    c2 = [100, 101, 102, 101, 100, 96, 94]; o2 = [100] + c2[:-1]; P2 = fake(o2, [max(a, b) + .1 for a, b in zip(o2, c2)], [min(a, b) - .1 for a, b in zip(o2, c2)], c2, dates[:7])
    wk2, W2, E2 = D.slow_lines(P2); a1 = D.core_class(A, wk2, W2, E2)(P2, 0, 0, 100.0, 95.0, "10W"); a2 = A.HalfTrail(P2, 0, 0, 100.0, 95.0)
    ok([a1.step(u) for u in range(7)] == [a2.step(u) for u in range(7)] and a1.reason == a2.reason == "stop", "no 3x risk: identical to the swing exit")
    # real data
    P, AGE = D.load(D.WINDOW_UNTIL); days = E.prepare(P, AGE); u_last = P.T - 1; O = D.build_orders(P, days); t0 = E.ten_starts(days)[0]
    # 2. the engine reproduces edge_hunt_a.run_account on the baseline (same loader)
    cfg = dict(E.BASE, seasoned=True); dd = D.make_days(P, days, "LOW3", "OPEN")
    a = E.run_account(P, days, cfg, t0, lambda t, d: O["LEADER"].get(t), u_last)
    b = D.run_account_d(P, dd, D.CFG, t0, lambda t, d: O["LEADER"].get(t), u_last, lambda j, u, entry, stop: A.HalfTrail(P, j, u, entry, stop))
    ok(a["curve"] == b["curve"] and [(x["sym_j"], x["entry_session"], x["pnl"]) for x in a["trades"]] == [(x["sym_j"], x["entry_session"], x["pnl"]) for x in b["trades"]], "engine != edge_hunt_a.run_account on the baseline")
    # 3. limit fills: filled only when the next low is at or under tonight's close, at the lower of open and close
    dl = D.make_days(P, days, "LOW3", "LIMIT"); bad = n = 0
    for t in sorted(days)[::25]:
        d = dl[t]; js = d["js"]; e = t + 1
        for i in range(0, js.size, 7):
            j = js[i]; lim = P.AC[t, j]; o_, lo_ = P.AO[e, j], P.AL[e, j]
            if not (np.isfinite(o_) and np.isfinite(P.AC[e, j]) and np.isfinite(d["adr"][i])) or P.AH[e, j] == P.AL[e, j]: continue
            n += 1; filled = lo_ <= lim
            bad += (d["status"][i] == 4) != (not filled) or (filled and abs(d["entry"][i] - min(o_, lim)) > 1e-9)
    ok(bad == 0 and n > 1000, f"limit fills: {bad} of {n} wrong")
    # 4. limit mode never opens more new orders than free slots; dip orders are a subset of leader orders in the same order
    ok(all([i for i in O["LEADER"][t] if i in set(O["DIP"][t].tolist())] == list(O["DIP"][t]) and all(days[t]["dist20h"][i] >= D.DIP_CUT for i in O["DIP"][t]) for t in days), "dip orders")
    r = D.run_account_d(P, dl, D.CFG, t0, lambda t, d: O["DIP"].get(t), u_last, lambda j, u, entry, stop: A.HalfTrail(P, j, u, entry, stop), limit_mode=True)
    by = {}
    for x in r["trades"]: by[x["t"]] = by.get(x["t"], 0) + 1
    ok(max(by.values()) <= 2 and r["counts"]["unfilled"] > 0, "limit mode: at most 2 new a day, some orders unfilled")
    for x in r["trades"][:60]: ok(P.AL[x["entry_session"], x["sym_j"]] <= P.AC[x["t"], x["sym_j"]] + 1e-9, "a limit trade's entry day traded at or under the signal close")
    # 5. the saved JSON
    if D.OUT.exists():
        doc = json.loads(D.OUT.read_text()); g = doc["grid"]; base = g["LEADER|SWING"]
        ok([x["return_pct"] for x in base["runs"]] == doc["part0"]["baseline_ten_starts_new_loader"]["runs"], "baseline rows")
        rr = [E.r2(100 * (D.run_account_d(P, dd, D.CFG, t, lambda tt, d: O["LEADER"].get(tt), u_last, lambda j, u, entry, stop: A.HalfTrail(P, j, u, entry, stop))["end_equity"] / D.EQ0 - 1)) for t in E.ten_starts(days)[:3]]
        ok(rr == [x["return_pct"] for x in base["runs"][:3]], f"baseline first three starts recomputed {rr}")
        for k, a_ in g.items():
            if a_["support"].get("baseline"): continue
            cond = [a_["median_pct"] > base["median_pct"], a_["worst_pct"] > 0, a_["worst_drawdown_pct"] >= -35, a_["cost_025"]["median_pct"] > 0]
            if k in doc["luck"]: cond.append(doc["luck"][k]["position_pct"] > 95)
            if "without_cupid" in a_: cond.append(a_["without_cupid"]["median_pct"] > doc["baseline_without_cupid"]["median_pct"])
            ok(a_["support"]["passes"] == all(cond), f"support flag {k}")
            rr = [x["return_pct"] for x in a_["runs"]]; ok(a_["worst_pct"] == min(rr) and a_["median_pct"] == E.r2(np.median(rr)), f"ten-start summary {k}")
        ok(D.MD.read_text(encoding="utf-8") == D.render(doc), "report is not the generator's output")
    print(f"{N[0]} pass, {N[1]} fail"); sys.exit(1 if N[1] else 0)


if __name__ == "__main__":
    main()
