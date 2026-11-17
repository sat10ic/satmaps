#!/usr/bin/env python3
"""Checks for edge_hunt_c.py (second route; run from SatMaps/ with BHAV set): python3 tools/research/test_edge_hunt_c.py"""
import json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import edge_hunt_c as C
E = C.E
N = [0, 0]


def ok(cond, msg):
    N[0 if cond else 1] += 1
    if not cond: print("FAIL", msg)


class FakeP: pass


def fake(o, h, l, c):
    P = FakeP(); P.AO, P.AH, P.AL, P.AC = (np.array(x, float).reshape(-1, 1) for x in (o, h, l, c)); P.T, P.N = len(c), 1
    return P


def main():
    import asym_core as A
    C.check_registration()
    # 1. Benjamini-Hochberg against a hand case
    q = C.bh([0.01, 0.04, 0.03, 0.20]); ok(np.allclose(q, [0.04, 0.0533333, 0.0533333, 0.20], atol=1e-6), f"bh {q}")
    # 2. RSI2 by hand: changes +1, -1, +2 from t-19.. (rest flat before): recursion avg=(avg+x)/2
    c = [10.0] * 25; c[22], c[23], c[24] = 11.0, 10.0, 12.0
    P = fake(c, c, c, c); r = C.rsi2(P, 24, np.array([0]))[0]
    g = l = 0.0
    for ch in (1.0, -1.0, 2.0): g, l = (g + max(ch, 0)) / 2, (l + max(-ch, 0)) / 2
    ok(abs(r - 100 * g / (g + l)) < 1e-9, f"rsi2 {r}")
    # 3. lock rule: a stop touched on a bar locked under the previous close is not sold there; sold at the next bar's open
    o = [100, 100, 90, 85]; h = [101, 101, 90, 86]; l = [99, 99, 90, 84]; cl = [100, 100, 90, 85]
    P = fake(o, h, l, cl); LT = C.lock_trail(A); x = LT(P, 0, 1, 100.0, 95.0); ev = [x.step(u) for u in (1, 2, 3)]
    ok(ev[0] == [] and ev[1] == [] and ev[2] == [(1.0, 85.0)] and x.skipped == 1, f"lock {ev} {x.skipped}")
    y = A.HalfTrail(P, 0, 1, 100.0, 95.0); ev = [y.step(u) for u in (1, 2)]; ok(ev[1] == [(1.0, 90.0)], f"plain {ev}")
    # real data
    P, AGE = E.load("panel_fixed", C.WINDOW_UNTIL); days = E.prepare(P, AGE); ev = sorted(days); u_last = P.T - 1
    # 4. the account engine reproduces edge hunt A's baseline account exactly
    cfg = dict(E.BASE, seasoned=True); o = E.leader_orders(days, cfg); t0 = E.ten_starts(days)[0]
    a = E.run_account(P, days, cfg, t0, lambda t, d: o.get(t), u_last)
    b = C.run_account_c(P, days, cfg, t0, lambda t, d: o.get(t), u_last, lambda j, u, entry, stop, d, i: A.HalfTrail(P, j, u, entry, stop),
                        lambda d: (d["stop"]["LOW3"], d["status"]["LOW3"]), E.COST_SIDE)
    ok(a["curve"] == b["curve"], "curve differs from edge_hunt_a.run_account")
    ok([(x["sym_j"], x["entry_session"], x["pnl"]) for x in a["trades"]] == [(x["sym_j"], x["entry_session"], x["pnl"]) for x in b["trades"]], "trades differ")
    doc = json.loads((C.DATA / "edge_hunt_a.json").read_text())
    ok(E.summarise(b, P.dates)["return_pct"] == doc["baseline_corrected_loader"]["seasoned"]["first_start"]["return_pct"], "baseline return not the audited one")
    # 5. vectorised outcomes == stepping QuickExit (every valid stock, six evenings, both exits)
    n = bad = 0
    for t in ev[::60]:
        d = days[t]
        for kind in C.EXITS:
            net, xu, valid, stopped = C.outcomes(P, t, d["js"], d["adr"], kind)
            for i in np.nonzero(valid)[0]:
                j = int(d["js"][i]); entry = float(P.AO[t + 1, j]); q = C.QuickExit(P, j, t + 1, entry, entry * (1 - C.STOP_MOVES * d["adr"][i] / 100), kind); u = t + 1
                while not q.done: q.step(u); u += 1
                n += 1; bad += not (abs((q.px / entry - 1) * 100 - C.COST_RT - net[i]) < 1e-9 and u - 1 == xu[i] and (q.reason in ("stop", "gap under stop")) == bool(stopped[i]))
    ok(bad == 0 and n > 3000, f"outcomes vs QuickExit: {bad} of {n} differ")
    # 6. signs use nothing after t: the same evening on a store cut earlier gives the same signs
    Pc, AGEc = E.load("panel_fixed", "2026-06-01"); dc = E.prepare(Pc, AGEc, 126, Pc.T - 2); t = sorted(dc)[-30]
    if str(Pc.dates[t]) == str(P.dates[t]):
        sa, sb = C.signs(Pc, t, dc[t]), C.signs(P, t, days[t]); ma = {Pc.syms[j]: k for k, j in enumerate(dc[t]["js"])}; mb = {P.syms[j]: k for k, j in enumerate(days[t]["js"])}
        common = [s for s in ma if s in mb]; diff = sum(any(bool(sa[k][ma[s]]) != bool(sb[k][mb[s]]) for k in ("D3", "DROP2", "RSI2", "LEAD", "UP")) for s in common)
        ok(diff <= 2 and len(common) > 500, f"signs differ on the cut store for {diff} of {len(common)}")
    else: ok(False, "cut store dates do not line up")
    E.load("panel_fixed", C.WINDOW_UNTIL)
    # 7. the saved JSON: primary cell recomputed; support flags recomputed from the saved numbers
    if C.OUT.exists():
        doc = json.loads(C.OUT.read_text()); rec = C.part1_trades(P, days, ev)[C.PRIMARY]; net = np.array(rec["net"]); cell = doc["part1"]["cells"]["|".join(C.PRIMARY)]
        ok(cell["trades"] == net.size and cell["win_rate_pct"] == E.r2(100 * np.mean(net > 0), 1) and cell["mean_net_pct"] == E.r2(net.mean(), 3), "primary cell not reproduced")
        for k, v in doc["part1"]["cells"].items():
            if v.get("trades"): ok(C.support1(v) == v["support"], f"support flag {k}")
        ok(doc["part1"]["passing"] == [k for k, v in doc["part1"]["cells"].items() if v["support"]["passes"]], "passing list")
        p2 = doc["part2"]; m = p2["main_small_cost050_lock"]; rr = [x["return_pct"] for x in m["runs"]]
        ok(m["worst_pct"] == min(rr) and m["median_pct"] == E.r2(np.median(rr)) and m["best_pct"] == max(rr), "part 2 summary of ten starts")
        w = m["runs"][int(np.argmin(rr))]
        ok(p2["support"]["conditions"]["B1 worst start above zero and above holding every smaller stock"] == (w["return_pct"] > 0 and w["return_pct"] > w["hold_every_stock_pct"]), "B1")
        ok(p2["support"]["conditions"]["B2 median start above 95% of random accounts"] == (p2["random_accounts"]["position_pct"] > 95), "B2")
        ok(p2["support"]["conditions"]["B3 median of ten above zero without the top stock"] == (p2["jackknife_top_stock"]["median_pct"] > 0), "B3")
        ok(p2["random_accounts"]["real_return_pct"] == sorted(rr)[4], "median start is the 5th lowest")
        ok(C.MD.read_text(encoding="utf-8") == C.render(doc), "report is not the generator's output")
    print(f"{N[0]} pass, {N[1]} fail"); sys.exit(1 if N[1] else 0)


if __name__ == "__main__":
    main()
