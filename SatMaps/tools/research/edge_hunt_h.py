#!/usr/bin/env python3
"""Edge hunt H (18 Nov 2026): can the momentum rule's 55% fall be softened? Seven fixed softeners against plain dilution with cash.
Registration: design/EDGE_HUNT_H_PREREG_2026-11-18.md (md5-guarded). Engine and inputs are edge_hunt_f's, imported; lock rule on; the primary rule is not changed.
Usage, from SatMaps/: BHAV=<joined store> python3 tools/research/edge_hunt_h.py"""
import hashlib, json, sys, warnings
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE)); warnings.simplefilter("ignore")
import edge_hunt_f as F
REG = ROOT / "design" / "EDGE_HUNT_H_PREREG_2026-11-18.md"; REG_MD5 = "b68649d9eb7716b7cd2f744c64a43585"
OUT = ROOT / "design" / "data" / "edge_hunt_h.json"; MD = ROOT / "design" / "EDGE_HUNT_H_2026-11-18.md"; PNG = ROOT / "design" / "screens" / "edge_report" / "soften_the_fall.png"
BASE = dict(look=252, k=15, buf=30, trend=False); COST = 0.002; EQ0 = F.EQ0
W_GRID = [round(0.30 + 0.05 * i, 2) for i in range(15)]                    # 0.30 .. 1.00
NEED_FALL, NEED_OVER_CASH, NEED_AHEAD = -40.0, 2.0, 5.0


def overlay(ret, reb, target, cash_yearly=0.0):
    """two pots (in the rule, in cash), reset to target(r) at each month-end r, applied from the next session; 0.20% of the value moved.
    ret[u] = the rule's own result on session u (nan before it starts). Returns (curve, average share in the rule)"""
    T = len(ret); curve = np.full(T, np.nan); cd = (1 + cash_yearly) ** (1 / 252) - 1; rs = set(reb); first = int(np.nonzero(np.isfinite(ret))[0][0]); S = 0.0; C = EQ0; share = []
    for u in range(first, T):
        if (u - 1) in rs:
            tot = S + C; want = float(target(u - 1)) * tot; moved = 0.0 if u == first else abs(want - S); S = want; C = tot - want - moved * COST       # the first buys' cost is already inside the rule's first-day result
        S *= 1 + ret[u]; C *= 1 + cd; curve[u] = S + C; share.append(S / (S + C))
    return curve, float(np.mean(share))


def measures(curve, dates, start, all_yr, falls, cut):
    s = F.summary(curve, dates, start); v = curve[start:]; pk = np.maximum.accumulate(v); under = 0; longest = 0
    for a, b in zip(v, pk):
        under = under + 1 if a < b else 0; longest = max(longest, under)
    def dd(lo, hi):
        w = curve[lo:hi]; return round(100 * float((w / np.maximum.accumulate(w) - 1).min()), 1)
    return {"yearly_return_pct": s["yearly_return_pct"], "end_value_rs": s["end_value_rs"], "worst_drawdown_pct": s["worst_drawdown_pct"], "drawdown_from": s["drawdown_from"], "drawdown_low": s["drawdown_low"],
            "drawdown_recovered": s["drawdown_recovered"], "longest_sessions_under_a_high": int(longest), "worst_year_pct": s["worst_year_pct"], "by_year_pct": s["by_year_pct"], "ahead_by_points": round(s["yearly_return_pct"] - all_yr, 1),
            "worst_fall_2011_2018_pct": dd(start, cut + 1), "worst_fall_2019_2026_pct": dd(cut + 1, len(curve)),
            "over_primary_falls_pct": [round(100 * float(curve[b] / curve[a] - 1), 1) for a, b in falls]}


def falls_of(curve, start, deep=-20.0):
    """the primary rule's own falls of 20% or more: (index of the high, index of the low)"""
    out = []; pk_i = start; lo_i = start
    for u in range(start + 1, len(curve)):
        if curve[u] >= curve[pk_i]:
            if 100 * (curve[lo_i] / curve[pk_i] - 1) <= deep: out.append((pk_i, lo_i))
            pk_i = lo_i = u
        elif curve[u] < curve[lo_i]: lo_i = u
    if 100 * (curve[lo_i] / curve[pk_i] - 1) <= deep: out.append((pk_i, lo_i))
    return out


def control_at(ctrl, fall, cash_pct=0.0):
    """yearly return of plain dilution at a given worst fall: straight line between the two nearest w (ctrl sorted by fall depth)"""
    pts = sorted(((v["worst_drawdown_pct"], v["yearly_return_pct"]) for v in ctrl.values()), key=lambda p: -p[0])       # shallowest first
    xs = [-p[0] for p in pts]; ys = [p[1] for p in pts]; x = -fall
    if x <= xs[0]: return round(cash_pct + (ys[0] - cash_pct) * x / xs[0], 2) if xs[0] > 0 else ys[0]                    # shallower than w = 0.30: straight line to all cash (no fall, the cash rate)
    if x >= xs[-1]: return ys[-1]
    return round(float(np.interp(x, xs, ys)), 2)


def read(row, ctrl, prim, cash_pct=0.0):
    c = control_at(ctrl, row["worst_drawdown_pct"], cash_pct); over = round(row["yearly_return_pct"] - c, 1)
    t = {"worst fall no deeper than -40%": row["worst_drawdown_pct"] >= NEED_FALL, "2+ points a year above plain dilution at the same worst fall": over >= NEED_OVER_CASH, "5+ points a year ahead of every liquid stock": row["ahead_by_points"] >= NEED_AHEAD,
         "shallower worst fall than the primary in each half": row["worst_fall_2011_2018_pct"] > prim["worst_fall_2011_2018_pct"] and row["worst_fall_2019_2026_pct"] > prim["worst_fall_2019_2026_pct"]}
    verdict = "useful" if all(t.values()) else ("worse than keeping part in cash" if over <= -NEED_OVER_CASH else "no better than keeping part in cash")
    return {"dilution_yearly_pct_at_same_fall": c, "over_dilution_points": over, "tests": t, "verdict": verdict}


def study(cash_yearly=0.0, data=None):
    dates, syms, AC, AO, C, TO, RG, fund = data; T = len(dates); a = (dates, AC, AO, C, TO, RG, fund)
    D0 = F.build_inputs(*a); reb = D0["reb"]; start = reb[0] + 1; bench = F.run_all_liquid(D0); all_s = F.summary(bench, dates, start); all_yr = all_s["yearly_return_pct"]
    prim_run = F.run_portfolio(D0, BASE, lock=True); pc = prim_run["curve"]; cut = max(t for t in range(T) if dates[t] <= "2018-12-31"); falls = falls_of(pc, start)
    ret = np.full(T, np.nan); ret[start] = pc[start] / EQ0 - 1; ret[start + 1:] = pc[start + 1:] / pc[start:-1] - 1
    M = lambda curve: measures(curve, dates, start, all_yr, falls, cut)
    prim = dict(M(pc), average_share_in_rule=1.0, trades_a_year=round(prim_run["book"].trades / F.summary(pc, dates, start)["years"], 1))
    same, _ = overlay(ret, reb, lambda r: 1.0, cash_yearly); assert np.allclose(same[start:], pc[start:], rtol=1e-9), "the two-pot overlay at 100% must be the primary"
    ctrl = {}
    for w in W_GRID:
        cv, sh = overlay(ret, reb, lambda r, w=w: w, cash_yearly); ctrl[f"{w:.2f}"] = dict(M(cv), average_share_in_rule=round(sh, 3))
    rows = {}
    # 1. CALM-SIZE
    sd = np.full(T, np.nan)
    for r in reb:
        w = ret[r - 125:r + 1]
        if r - 125 >= start and np.isfinite(w).all(): sd[r] = float(np.std(w, ddof=1))
    def calm(r):
        past = [sd[q] for q in reb if q < r and np.isfinite(sd[q])]
        return 1.0 if len(past) < 12 or not np.isfinite(sd[r]) or sd[r] <= 0 else min(1.0, float(np.median(past)) / sd[r])
    cv, sh = overlay(ret, reb, calm, cash_yearly); rows["CALM-SIZE"] = dict(M(cv), average_share_in_rule=round(sh, 3), how="curve")
    # 2. OWN-TREND (engine)
    with np.errstate(all="ignore"):
        cx = np.vstack([np.zeros((1, AC.shape[1])), np.cumsum(np.nan_to_num(AC), 0)]); cn = np.vstack([np.zeros((1, AC.shape[1])), np.cumsum(np.isfinite(AC), 0)])
        def own_trend_inputs(D):
            D2 = dict(D); sc = {k: v.copy() for k, v in D["score"].items()}
            for r in D["reb"]:
                ma = (cx[r + 1] - cx[r - 199]) / np.maximum(1, cn[r + 1] - cn[r - 199]); bad = ~(AC[r] > ma)
                for k in sc: sc[k][r] = np.where(bad, np.nan, sc[k][r])
            D2["score"] = sc; return D2
    Dt = own_trend_inputs(D0); rt = F.run_portfolio(Dt, BASE, lock=True); rows["OWN-TREND"] = dict(M(rt["curve"]), how="engine")
    rt_ret = np.full(T, np.nan); rt_ret[start] = rt["curve"][start] / EQ0 - 1; rt_ret[start + 1:] = rt["curve"][start + 1:] / rt["curve"][start:-1] - 1
    # 3. MARKET-DOWN HALF
    mkt = lambda r: 0.5 if (r - 252 >= start and bench[r] < bench[r - 252]) else 1.0
    cv, sh = overlay(ret, reb, mkt, cash_yearly); rows["MARKET-DOWN HALF"] = dict(M(cv), average_share_in_rule=round(sh, 3), how="curve")
    # 4. FALL-BRAKE (state from the unsoftened rule's own line)
    hw = np.maximum.accumulate(np.where(np.isfinite(pc), pc, 0.0)); state = {"half": False}
    def brake(r):
        under = pc[r] / hw[r] - 1 if hw[r] > 0 and np.isfinite(pc[r]) else 0.0
        if under < -0.20: state["half"] = True
        elif under >= -0.10: state["half"] = False
        return 0.5 if state["half"] else 1.0
    cv, sh = overlay(ret, reb, brake, cash_yearly); rows["FALL-BRAKE"] = dict(M(cv), average_share_in_rule=round(sh, 3), how="curve")
    # 5, 6. from edge hunt F2 (engine), flagged
    DL = F.build_inputs(*a, looks=((189, 21),)); r9 = F.run_portfolio(DL, dict(BASE, look=189), lock=True); rows["NINE-MONTH"] = dict(M(r9["curve"]), how="engine", flagged="chosen after edge hunt F2 showed its smaller fall")
    DB = F.build_inputs(*a, liq_floor=2000.0); rb = F.run_portfolio(DB, BASE, lock=True); rows["BIGGER-STOCKS"] = dict(M(rb["curve"]), how="engine", flagged="chosen after edge hunt F2 showed its smaller fall")
    # 7. CALM-SIZE on OWN-TREND (exploratory): the calm-size overlay computed on the own-trend account's own results
    sd2 = np.full(T, np.nan)
    for r in reb:
        w = rt_ret[r - 125:r + 1]
        if r - 125 >= start and np.isfinite(w).all(): sd2[r] = float(np.std(w, ddof=1))
    def calm2(r):
        past = [sd2[q] for q in reb if q < r and np.isfinite(sd2[q])]
        return 1.0 if len(past) < 12 or not np.isfinite(sd2[r]) or sd2[r] <= 0 else min(1.0, float(np.median(past)) / sd2[r])
    cv, sh = overlay(rt_ret, reb, calm2, cash_yearly); rows["CALM-SIZE + OWN-TREND"] = dict(M(cv), average_share_in_rule=round(sh, 3), how="curve on the own-trend account", exploratory=True)
    for k in ("OWN-TREND", "NINE-MONTH", "BIGGER-STOCKS"):
        run_ = {"OWN-TREND": rt, "NINE-MONTH": r9, "BIGGER-STOCKS": rb}[k]; yrs = F.summary(run_["curve"], dates, start)["years"]; rows[k]["trades_a_year"] = round(run_["book"].trades / yrs, 1)
    for k, v in rows.items(): v.update(read(v, ctrl, prim, 100 * cash_yearly))
    # fragility of the fall brake (added after the first run showed it passing narrowly; NOT part of the registered reading): the same idea at nearby settings
    frag = {}
    for on in (10, 15, 20, 25, 30):
        for size in (0.5, 0.0):
            st = {"half": False}
            def brk(r, on=on, size=size, st=st):
                under = pc[r] / hw[r] - 1 if hw[r] > 0 and np.isfinite(pc[r]) else 0.0
                if under < -on / 100: st["half"] = True
                elif under >= -on / 200: st["half"] = False
                return size if st["half"] else 1.0
            cv, sh = overlay(ret, reb, brk, cash_yearly); v = dict(M(cv), average_share_in_rule=round(sh, 3)); v.update(read(v, ctrl, prim, 100 * cash_yearly))
            frag[f"brake at {on}% under the high, back at {on / 2:g}%, {'half' if size else 'nothing'} in the rule"] = {k: v[k] for k in ("yearly_return_pct", "worst_drawdown_pct", "over_dilution_points", "ahead_by_points", "verdict", "average_share_in_rule")}
    # second route for the fall brake (approximate): a constant share on every day of the month, no drift inside the month, no cost of changing the share
    e = np.ones(T); st2 = False; cur = 1.0; rs_ = set(reb)
    for u in range(start, T):
        if (u - 1) in rs_:
            under = pc[u - 1] / hw[u - 1] - 1
            st2 = True if under < -0.20 else (False if under >= -0.10 else st2); cur = 0.5 if st2 else 1.0
        e[u] = cur
    c2 = np.full(T, np.nan); c2[start:] = EQ0 * np.cumprod(1 + e[start:] * ret[start:]); s2 = F.summary(c2, dates, start)
    checks = {"fall_brake_second_route": {"yearly_return_pct": s2["yearly_return_pct"], "worst_drawdown_pct": s2["worst_drawdown_pct"], "month_ends_at_half": int(sum(e[min(T - 1, r + 1)] == 0.5 for r in reb)), "month_ends": len(reb),
                                          "note": "constant share each day, no drift, no cost of changing the share"}}
    useful = [k for k, v in rows.items() if v["verdict"] == "useful" and not v.get("exploratory")]
    if not (rows["CALM-SIZE"]["verdict"] == "useful" and rows["OWN-TREND"]["verdict"] == "useful"): rows["CALM-SIZE + OWN-TREND"]["verdict_note"] = "not read: both parts must be useful alone"
    curves = {"dates": dates[start::5], "primary": [round(float(x)) for x in pc[start::5]], "every_liquid_stock": [round(float(x)) for x in bench[start::5]]}
    return {"cash_yearly_pct": round(100 * cash_yearly, 1), "every_liquid_stock": {"yearly_return_pct": all_yr, "worst_drawdown_pct": all_s["worst_drawdown_pct"]}, "primary": prim,
            "primary_falls": [{"from": dates[a_], "low": dates[b_], "fall_pct": round(100 * float(pc[b_] / pc[a_] - 1), 1)} for a_, b_ in falls], "control_cash_w": ctrl, "softeners": rows, "fall_brake_nearby_settings": frag, "fall_brake_nearby_useful": sum(v["verdict"] == "useful" for v in frag.values()), "checks": checks, "useful": useful,
            "best_useful": max(useful, key=lambda k: rows[k]["yearly_return_pct"]) if useful else None}, curves


def picture(doc):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    m = doc["main"]; fig, ax = plt.subplots(figsize=(9.6, 5.4), dpi=150); TEAL, AMBER, GREY, INK = "#0f8a80", "#c2760a", "#9aa3ab", "#1c2227"
    cx = [-v["worst_drawdown_pct"] for v in m["control_cash_w"].values()]; cy = [v["yearly_return_pct"] for v in m["control_cash_w"].values()]
    ax.plot(cx, cy, color=GREY, lw=2, zorder=1); ax.scatter(cx, cy, s=14, color=GREY, zorder=2)
    for w in ("0.30", "0.50", "0.70"): v = m["control_cash_w"][w]; ax.annotate(f"{int(float(w) * 100)}% in the rule", (-v["worst_drawdown_pct"], v["yearly_return_pct"]), textcoords="offset points", xytext=(6, -12), fontsize=8, color="#5c666e")
    p = m["primary"]; ax.scatter([-p["worst_drawdown_pct"]], [p["yearly_return_pct"]], s=90, color=INK, zorder=4); ax.annotate("the rule as it is", (-p["worst_drawdown_pct"], p["yearly_return_pct"]), textcoords="offset points", xytext=(-10, -16), ha="right", fontsize=9, color=INK, weight="bold")
    for k, v in m["softeners"].items():
        col = TEAL if v["verdict"] == "useful" else AMBER if v["verdict"].startswith("worse") else "#4a5560"; ax.scatter([-v["worst_drawdown_pct"]], [v["yearly_return_pct"]], s=60, color=col, zorder=3, marker="D" if v.get("how", "").startswith("engine") else "o")
        ax.annotate(k.lower(), (-v["worst_drawdown_pct"], v["yearly_return_pct"]), textcoords="offset points", xytext=(7, 4), fontsize=8.5, color=col)
    ax.axvline(40, color=GREY, lw=0.8, ls=(0, (4, 4))); ax.text(40, ax.get_ylim()[0], " 40% fall line", fontsize=8, color="#5c666e", va="bottom")
    ax.set_xlabel("Worst fall from a high, % (left is better)"); ax.set_ylabel("Yearly return, % (up is better)");
    ax.set_title("Softening the fall: each version against simply keeping part in cash (grey line)\n2011 to 2026, cash earning nothing. Above the grey line = better than plain dilution.", fontsize=10.5, loc="left")
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    ax.grid(True, color="#e6e9ec", lw=0.6); fig.tight_layout(); PNG.parent.mkdir(parents=True, exist_ok=True); fig.savefig(PNG); plt.close(fig)


def render(doc):
    m = doc["main"]; s6 = doc["cash_at_6pct"]; p = m["primary"]; pp = lambda x: f"{x:+.1f}%"; L = ["# Edge hunt H: can the momentum rule's 55% fall be softened? (18 Nov 2026)", "", "Attribution-ID: attr-satmaps-cloud-edge-hunt-h-20261118-132", "",
         "Rules committed before any run (`design/EDGE_HUNT_H_PREREG_2026-11-18.md`). 2011 to 2026, Rs 1,50,000, 0.20% a side, lock rule; main session alone, no independent auditor. Generated from `design/data/edge_hunt_h.json`. "
         f"The rule as it is: {pp(p['yearly_return_pct'])} a year, worst fall {pp(p['worst_drawdown_pct'])} ({p['drawdown_from']} to {p['drawdown_low']}), longest stretch under an earlier high {p['longest_sessions_under_a_high']} sessions. "
         f"Every liquid stock: {pp(m['every_liquid_stock']['yearly_return_pct'])} a year, worst fall {pp(m['every_liquid_stock']['worst_drawdown_pct'])}.", "",
         "## Verdict", "", (f"**Useful by the pre-set rule: {', '.join(m['useful'])}, and only just.** " + (f"The fall brake passes all four tests by small margins (worst fall {pp(m['softeners']['FALL-BRAKE']['worst_drawdown_pct'])} against the -40.0% line; "
          f"{m['softeners']['FALL-BRAKE']['over_dilution_points']:+.1f} points above plain dilution against the 2.0 needed). Checked after the run: {m['fall_brake_nearby_useful']} of {len(m['fall_brake_nearby_settings'])} nearby settings of the same idea pass, "
          f"and a second, rougher calculation puts its worst fall at {pp(m['checks']['fall_brake_second_route']['worst_drawdown_pct'])}. Honest reading: **not shown to beat simply keeping part of the account in cash**; "
          "it is tracked forward as a paper account because the registration says so, beside a plain 70% in the rule, 30% in cash account as its control." if "FALL-BRAKE" in m["useful"] else f"Best by yearly return: {m['best_useful']}.") if m["useful"] else "**No softener is useful by the pre-set rule.** The fall is the price of this rule; keeping part of the account in cash is the honest way to make it smaller."), "",
         "![each version against plain dilution](screens/edge_report/soften_the_fall.png)", "",
         "## The softeners (cash earning nothing)", "", "| Softener | A year | Worst fall | Plain dilution at that fall | Above dilution by | Ahead of every stock by | Fall 2011-18 | Fall 2019-26 | Longest under a high | Share in the rule | Reading |", "|---|---|---|---|---|---|---|---|---|---|---|",
         f"| the rule as it is | {pp(p['yearly_return_pct'])} | {pp(p['worst_drawdown_pct'])} | | | {p['ahead_by_points']:+.1f} pts | {pp(p['worst_fall_2011_2018_pct'])} | {pp(p['worst_fall_2019_2026_pct'])} | {p['longest_sessions_under_a_high']} | 100% | |"]
    for k, v in m["softeners"].items():
        L.append(f"| {k}{' (flagged)' if v.get('flagged') else ''}{' (exploratory)' if v.get('exploratory') else ''} | {pp(v['yearly_return_pct'])} | {pp(v['worst_drawdown_pct'])} | {pp(v['dilution_yearly_pct_at_same_fall'])} | {v['over_dilution_points']:+.1f} pts | {v['ahead_by_points']:+.1f} pts | "
                 f"{pp(v['worst_fall_2011_2018_pct'])} | {pp(v['worst_fall_2019_2026_pct'])} | {v['longest_sessions_under_a_high']} | {('%.0f%%' % (100 * v['average_share_in_rule'])) if 'average_share_in_rule' in v else 'engine'} | {v.get('verdict_note') or v['verdict']} |")
    L += ["", "Which pre-set tests each one passed: " + "; ".join(f"{k}: {sum(v['tests'].values())} of 4" + (" (fails: " + ", ".join(t for t, ok in v["tests"].items() if not ok) + ")" if not all(v["tests"].values()) else "") for k, v in m["softeners"].items()) + ".", "",
          "## Plain dilution: a fixed share in the rule, the rest in cash", "", "| Share in the rule | A year | Worst fall | Rs 1,50,000 became | Longest under a high |", "|---|---|---|---|---|"]
    for w, v in m["control_cash_w"].items(): L.append(f"| {int(round(float(w) * 100))}% | {pp(v['yearly_return_pct'])} | {pp(v['worst_drawdown_pct'])} | Rs {v['end_value_rs']:,} | {v['longest_sessions_under_a_high']} |")
    L += ["", "## The rule's own falls of 20% or more, and what each softener did over the same dates", "", "| From | Low | The rule | " + " | ".join(m["softeners"]) + " |", "|---|---|---|" + "---|" * len(m["softeners"])]
    for i, f_ in enumerate(m["primary_falls"]): L.append(f"| {f_['from']} | {f_['low']} | {pp(f_['fall_pct'])} | " + " | ".join(pp(v["over_primary_falls_pct"][i]) for v in m["softeners"].values()) + " |")
    fr = m["fall_brake_nearby_settings"]
    L += ["", "## Is the fall brake one lucky setting? (added after the first run; not part of the registered reading)", "",
          f"The same idea at {len(fr)} nearby settings: **{m['fall_brake_nearby_useful']} of {len(fr)} are useful** by the same four tests.", "", "| Setting | A year | Worst fall | Above dilution by | Share in the rule | Reading |", "|---|---|---|---|---|---|"]
    for k, v in fr.items(): L.append(f"| {k} | {pp(v['yearly_return_pct'])} | {pp(v['worst_drawdown_pct'])} | {v['over_dilution_points']:+.1f} pts | {100 * v['average_share_in_rule']:.0f}% | {v['verdict']} |")
    L += ["", "## With cash at 6% a year (an assumption: a liquid fund; for information, not the reading)", "", "| Softener | A year | Worst fall | Above dilution by | Reading at 6% |", "|---|---|---|---|---|"]
    for k, v in s6["softeners"].items(): L.append(f"| {k} | {pp(v['yearly_return_pct'])} | {pp(v['worst_drawdown_pct'])} | {v['over_dilution_points']:+.1f} pts | {v['verdict']} |")
    L += ["", "Plain dilution at 6%: " + "; ".join(f"{int(round(float(w) * 100))}% in the rule {pp(v['yearly_return_pct'])} a year, worst fall {pp(v['worst_drawdown_pct'])}" for w, v in s6["control_cash_w"].items() if w in ("0.50", "0.70", "0.85")) + ".", "",
          "## Limits", "", f"- The deep falls are few: {len(m['primary_falls'])} falls of 20% or more in 16 years, and the 2018-2020 one sets the worst-fall figure. A softener's reading rests on those few episodes.",
          "- Rows computed on the account's daily results (CALM-SIZE, MARKET-DOWN HALF, FALL-BRAKE, plain dilution) do not model whole shares; a Rs 1,50,000 account at half size cannot buy every share.",
          "- NINE-MONTH and BIGGER-STOCKS were seen in edge hunt F2 before this registration.", "- One history. Nothing here is called proven.", ""]
    MD.write_text("\n".join(L), encoding="utf-8")


def main():
    h = hashlib.md5(REG.read_bytes()).hexdigest()
    if h != REG_MD5: raise SystemExit("registration changed; refusing to run")
    data = F.stitch(); main_, curves = study(0.0, data); six, _ = study(0.06, data)
    doc = {"_meta": {"built_by": "tools/research/edge_hunt_h.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "lock_rule": True, "store": f"{data[0][0]} .. {data[0][-1]}",
                     "needs": {"worst_fall_no_deeper_than_pct": NEED_FALL, "points_above_dilution": NEED_OVER_CASH, "points_ahead_of_every_liquid_stock": NEED_AHEAD}},
           "main": main_, "cash_at_6pct": {k: six[k] for k in ("cash_yearly_pct", "control_cash_w", "softeners", "useful")}, "_curves": curves}
    OUT.write_text(json.dumps(doc, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n", encoding="utf-8"); doc = json.loads(OUT.read_text()); picture(doc); render(doc)
    print("useful:", doc["main"]["useful"], "| primary", doc["main"]["primary"]["yearly_return_pct"], doc["main"]["primary"]["worst_drawdown_pct"])
    for k, v in doc["main"]["softeners"].items(): print(f"  {k:24s} {v['yearly_return_pct']:+6.1f}%  fall {v['worst_drawdown_pct']:+6.1f}%  dilution {v['dilution_yearly_pct_at_same_fall']:+6.1f}  over {v['over_dilution_points']:+5.1f}  {v['verdict']}")


if __name__ == "__main__":
    main()
