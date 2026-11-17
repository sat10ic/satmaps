#!/usr/bin/env python3
"""How far away must the exit price be? (18 Nov 2026, DESCRIPTIVE: no rule is tested or registered; one used 15-month window.)

For new signals of each entry (leaders, leaders on a dip, gaps that held, and any seasoned stock) bought at the next open, and for an exit
price k usual daily moves under the entry (k = 0.5 .. 4): the share that touch it within 10 and within 60 sessions; of the signals that
later traded 50%+ above the entry inside 60 sessions, the share that touched the exit price first; and the average result of holding 60
sessions with that exit price (0.40% round trip taken off). Also: how much of each account's profit comes from its best 5% of trades.
Loader panel_ca, window and orders of edge hunt D. Writes design/data/barrier_curve.json and design/screens/edge_report/barrier_curve.png
Usage, from SatMaps/: BHAV=<folder> python3 tools/research/barrier_curve.py"""
import json, sys, warnings
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE)); warnings.simplefilter("ignore")
import edge_hunt_d as D, edge_hunt_d2 as D2
E = D.E
KS = (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0); H = 60
r1 = lambda x, n=1: None if x is None or not np.isfinite(x) else round(float(x), n)


def main():
    import asym_core as A
    P, AGE = D.load(D.WINDOW_UNTIL); days = E.prepare(P, AGE); O = D.build_orders(P, days); T = P.T; evs = sorted(days)
    pools = {"LEADER": O["LEADER"], "DIP": O["DIP"], "GAP": O["GAP"], "ANY": {t: (np.nonzero(days[t]["age"] >= E.SEASONED_AT)[0] if k % 5 == 0 else np.array([], int)) for k, t in enumerate(evs)}}
    out = {"_meta": {"built_by": "tools/research/barrier_curve.py", "descriptive": True, "window": f"{P.dates[evs[0]]} .. {P.dates[evs[-1]]}", "horizon_sessions": H, "cost_round_trip_pct": 0.4,
                     "event": "a stock's first signal of that kind in 20 sessions; bought at the next open", "note": "a touch on the same session as the +50% high counts as stopped first"}, "pools": {}}
    for name, orders in pools.items():
        last = {}; rows = []
        for t in evs:
            d = days[t]; e = t + 1
            for i in orders[t]:
                j = int(d["js"][i])
                if name != "ANY" and t - last.get(j, -999) <= 20: last[j] = t; continue
                last[j] = t; entry = P.AO[e, j]; adr = d["adr"][i]
                if not (np.isfinite(entry) and np.isfinite(adr)) or P.AH[e, j] == P.AL[e, j] or e + H > T: continue
                lo = P.AL[e:e + H, j] / entry - 1; hi = P.AH[e:e + H, j] / entry - 1; cl = P.AC[e:e + H, j] / entry - 1
                if not np.isfinite(cl[-1]): continue
                w50 = np.nonzero(hi >= 0.5)[0]; rows.append((adr, lo, w50[0] if w50.size else -1, cl[-1]))
        if not rows: continue
        res = {"signals": len(rows), "went_50pct_up_within_60": int(sum(r[2] >= 0 for r in rows)), "median_usual_daily_move_pct": r1(np.median([r[0] for r in rows]), 2), "no_exit_price_avg_result_pct": r1(100 * np.mean([r[3] for r in rows]) - 0.4, 2), "by_distance": {}}
        for k in KS:
            hit10 = hit60 = killed = 0; rets = []
            for adr, lo, w, c in rows:
                s = -k * adr / 100; h = np.nonzero(lo <= s)[0]; first = h[0] if h.size else -1
                hit10 += 0 <= first < 10; hit60 += first >= 0; killed += (w >= 0 and 0 <= first <= w); rets.append(s if first >= 0 else c)
            n = len(rows); nw = res["went_50pct_up_within_60"]
            res["by_distance"][str(k)] = {"touched_within_10_per_100": r1(100 * hit10 / n), "touched_within_60_per_100": r1(100 * hit60 / n), "winners_stopped_first_per_100": r1(100 * killed / nw) if nw else None,
                                          "avg_result_pct": r1(100 * np.mean(rets) - 0.4, 2), "loss_when_touched_pct": r1(-k * np.median([r[0] for r in rows]), 1)}
        out["pools"][name] = res
    # how much of each account's profit comes from its best 5% of trades (first start)
    wk, W10, E20 = D.slow_lines(P); Core = D.core_class(A, wk, W10, E20); u_last = T - 1; t0 = E.ten_starts(days)[0]; par = {}
    for nm, dd, mk in (("leaders, swing exit", D.make_days(P, days, "LOW3", "OPEN"), lambda j, u, en, st: A.HalfTrail(P, j, u, en, st)),
                       ("leaders, swing exit, wide floor", D2.wide_floor_days(P, days, "LOW3"), lambda j, u, en, st: A.HalfTrail(P, j, u, en, st)),
                       ("leaders, core exit", D.make_days(P, days, "LOW3", "OPEN"), lambda j, u, en, st: Core(P, j, u, en, st, "E20"))):
        tr = D.run_account_d(P, dd, D.CFG, t0, lambda t, d: O["LEADER"].get(t), u_last, mk)["trades"]; pnl = np.sort(np.array([x["pnl"] for x in tr]))[::-1]; n5 = int(np.ceil(0.05 * pnl.size)); net = pnl.sum()
        par[nm] = {"trades": int(pnl.size), "net_result_rs": r1(net, 0), "best_5pct_trades": n5, "best_5pct_result_rs": r1(pnl[:n5].sum(), 0), "best_5pct_share_of_net_pct": r1(100 * pnl[:n5].sum() / net) if net > 0 else None,
                   "result_without_best_5pct_rs": r1(pnl[n5:].sum(), 0)}
    out["best_trades_share"] = par
    (ROOT / "design" / "data" / "barrier_curve.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    # picture
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    PAGE, INK, BLUE, DOWN, GREY, UP = "#f4f1ea", "#121212", "#1f3bff", "#c8102e", "#8a877f", "#007a50"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "figure.facecolor": PAGE, "axes.facecolor": PAGE, "axes.spines.top": False, "axes.spines.right": False})
    L = out["pools"]["LEADER"]["by_distance"]; AN = out["pools"]["ANY"]["by_distance"]; xs = list(KS)
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.8))
    a.plot(xs, [L[str(k)]["touched_within_10_per_100"] for k in xs], color=INK, lw=2.2, marker="o"); a.plot(xs, [L[str(k)]["winners_stopped_first_per_100"] for k in xs], color=DOWN, lw=2.2, marker="o")
    a.plot(xs, [AN[str(k)]["touched_within_10_per_100"] for k in xs], color=GREY, lw=1.4, marker="o", ms=4)
    a.axhline(25, color=BLUE, lw=1); a.text(xs[-1], 26.5, "target: under 25", color=BLUE, ha="right", fontsize=10)
    a.text(xs[1] + 0.1, L[str(xs[1])]["touched_within_10_per_100"] + 2, "leaders: touched within 10 sessions", color=INK, fontsize=10)
    a.text(xs[2] + 0.1, L[str(xs[2])]["winners_stopped_first_per_100"] + 2.5, "leaders that later rose 50%+:\nstopped out first", color=DOWN, fontsize=10)
    a.text(xs[5] + 0.05, AN[str(xs[5])]["touched_within_10_per_100"] + 3, "any stock (grey)", color=GREY, fontsize=9.5)
    a.set_xlabel("exit price: how many usual daily moves under the buy price"); a.set_ylabel("per 100 signals"); a.set_ylim(0, 100); a.set_xticks(xs)
    b.bar([str(k) for k in xs], [L[str(k)]["avg_result_pct"] for k in xs], color=[UP if L[str(k)]["avg_result_pct"] > 0 else DOWN for k in xs], width=0.6)
    for i, k in enumerate(xs): v = L[str(k)]["avg_result_pct"]; b.text(i, v + 0.25 if v >= 0 else 0.15, f"{v:+.1f}%", ha="center", fontsize=10)
    b.axhline(0, color=INK, lw=0.8); b.set_xlabel("exit price: usual daily moves under the buy price"); b.set_ylabel("average result of a leader signal held 60 sessions")
    fig.suptitle("A close exit price is touched by ordinary noise, and it throws out the winners too", x=0.012, ha="left", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.94)); (ROOT / "design" / "screens" / "edge_report").mkdir(parents=True, exist_ok=True); fig.savefig(ROOT / "design" / "screens" / "edge_report" / "barrier_curve.png", dpi=170); plt.close(fig)
    W = {"LEADER": "Leaders", "DIP": "Leaders on a dip", "GAP": "Gap up 5%+ that held", "ANY": "Any seasoned stock"}; m = out["_meta"]
    L_ = ["# How far away must the exit price be? (18 Nov 2026)", "", "Attribution-ID: attr-satmaps-cloud-barrier-curve-20261118-125", "",
          f"**Descriptive, one used window** (signals {m['window']}; corrected prices). A stock's first signal of each kind in 20 sessions, bought at the next open, with the exit price k usual daily moves under the buy price; 60 sessions; 0.40% round trip taken off. No rule is tested. Generated by `tools/research/barrier_curve.py` from `design/data/barrier_curve.json`.", "",
          "![Barrier curve](screens/edge_report/barrier_curve.png)", ""]
    for nm, r in out["pools"].items():
        L_ += [f"## {W[nm]}: {r['signals']:,} signals, {r['went_50pct_up_within_60']:,} later traded 50%+ higher; usual daily move {r['median_usual_daily_move_pct']}%; no exit price at all: {r['no_exit_price_avg_result_pct']:+.1f}% a signal", "",
               "| Exit price, usual moves under | Touched within 10 sessions, per 100 | Touched within 60, per 100 | Later +50% winners stopped first, per 100 | Loss when touched | Average result a signal |", "|---|---|---|---|---|---|"]
        L_ += [f"| {k} | {v['touched_within_10_per_100']} | {v['touched_within_60_per_100']} | {v['winners_stopped_first_per_100']} | {v['loss_when_touched_pct']}% | {v['avg_result_pct']:+.1f}% |" for k, v in r["by_distance"].items()] + [""]
    L_ += ["## How much of an account's profit is its best 5% of trades (first start, Rs 1,50,000)", "", "| Account | Trades | Net result | Best 5% of trades | Their result | The other 95% |", "|---|---|---|---|---|---|"]
    L_ += [f"| {k} | {v['trades']} | Rs {v['net_result_rs']:,.0f} | {v['best_5pct_trades']} | Rs {v['best_5pct_result_rs']:,.0f} | Rs {v['result_without_best_5pct_rs']:,.0f} |" for k, v in par.items()] + [""]
    (ROOT / "design" / "BARRIER_CURVE_2026-11-18.md").write_text("\n".join(L_), encoding="utf-8")
    for nm, r in out["pools"].items():
        print(nm, {k: v for k, v in r.items() if k != "by_distance"})
        for k, v in r["by_distance"].items(): print("   ", k, v)
    print(json.dumps(par, indent=1))


if __name__ == "__main__":
    main()
