#!/usr/bin/env python3
"""What did the stocks that doubled look like on the way in? (17 Nov 2026, DESCRIPTIVE: no rule is tested, nothing is registered.)

For every evening t and every stock on the wide list (20-session median turnover Rs 0.5 crore+, raw close Rs 20+, fund screens out):
  outcome  "doubled" = the highest close of the next 60 sessions is 100%+ above tonight's close ("up 50%" likewise);
  signs    computed from the daily file up to tonight's close (price, volume, delivery, number of trades, limits, group, market).
Per sign: first-time events (no such sign in the stock's previous 20 sessions), the share that doubled, the lift over any stock-evening,
what a tight stop would have done, and how many doubling episodes the sign caught early. Plus a CUPID case file and three pictures.
Many signs are looked at on one 14-month stretch: every number is a lead to test, not a finding.
Usage, from SatMaps/: BHAV=<folder> python3 tools/research/doubler_signatures.py
Writes design/data/doubler_signatures.json and design/screens/edge_report/*.png
"""
import json, sys, warnings
from collections import Counter
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "web" / "tools"))
warnings.simplefilter("ignore")
OUT = ROOT / "design" / "data" / "doubler_signatures.json"; PICS = ROOT / "design" / "screens" / "edge_report"
FWD, GAP_EP = 60, 20
r1 = lambda x, n=1: None if x is None or not np.isfinite(x) else round(float(x), n)


def roll_med(X, t, n=50):
    return np.nanmedian(X[t - n:t], axis=0)


def main():
    import panel_fixed, asym_core as A
    P = panel_fixed.load_panel(); T, N = P.T, P.N; AC, AO, AH, AL, C, Hh, L, V, TO, DQ, NT = P.AC, P.AO, P.AH, P.AL, P.C, P.Hh, P.L, P.V, P.TO, P.DQ, P.NT
    dates = [str(d) for d in P.dates]; syms = list(P.syms); fs = A.fund_symbol_mask(P)
    ind_of = {r["s"]: r.get("ind") for r in json.loads((ROOT / "web" / "public" / "data" / "today_slice.json").read_text(encoding="utf-8"))["rows"]}
    inds = sorted({v for v in ind_of.values() if v}); ind_id = np.array([inds.index(ind_of[s]) if ind_of.get(s) else -1 for s in syms])
    t_lo, t_hi = 126, T - FWD - 1; ev = list(range(t_lo, t_hi + 1))
    with np.errstate(all="ignore"):
        ret = AC / np.vstack([np.full((1, N), np.nan), AC[:-1]]) - 1
        cx = np.vstack([np.zeros((1, N)), np.cumsum(np.nan_to_num(AC), 0)]); cn = np.vstack([np.zeros((1, N)), np.cumsum(np.isfinite(AC), 0)])
        ticket = TO / NT
        limit_up = (ret >= 0.048) & (C >= Hh * 0.9995)
        S = {k: np.zeros((T, N), bool) for k in ("LEAD95", "LEAD80", "VOL5", "DELIV5", "TICKET2", "LIMITUP", "LIMIT2", "HIGH120", "IGNITE", "GAP5", "REBOUND", "THEME3", "UNDER100", "SMALL", "WASH")}
        wide = np.zeros((T, N), bool); Y = np.zeros((T, N), bool); Y50 = np.zeros((T, N), bool); fmax = np.full((T, N), np.nan); f60 = np.full((T, N), np.nan)
        stop10 = np.zeros((T, N), bool); dd10 = np.full((T, N), np.nan); breadth = np.full(T, np.nan); rank = np.full((T, N), np.nan)
        for t in range(62, T):
            w = slice(t - 19, t + 1); med = np.nanmedian(TO[w], axis=0)
            wide[t] = (med >= 50) & (np.isfinite(C[w]).sum(axis=0) >= 15) & np.isfinite(AC[t]) & np.isfinite(AC[t - 62]) & (C[t] >= 20) & ~A.fund_like(P, t) & ~fs
            ma50 = (cx[t + 1] - cx[t - 49]) / np.maximum(1, cn[t + 1] - cn[t - 49]); breadth[t] = 100 * np.mean((AC[t] > ma50)[wide[t]])
            r63 = AC[t] / AC[t - 62] - 1; ok = wide[t] & np.isfinite(r63); rk = np.full(N, np.nan); rk[ok] = (np.argsort(np.argsort(r63[ok])) + 1) / ok.sum() * 100; rank[t] = rk
            S["SMALL"][t] = med < 500
            if t < t_lo: continue
            S["LEAD95"][t] = rk >= 95; S["LEAD80"][t] = rk >= 80
            S["VOL5"][t] = V[t] >= 5 * roll_med(V, t); S["DELIV5"][t] = DQ[t] >= 5 * roll_med(DQ, t); S["TICKET2"][t] = ticket[t] >= 2 * roll_med(ticket, t)
            S["LIMITUP"][t] = limit_up[t]; S["LIMIT2"][t] = limit_up[t - 4:t + 1].sum(axis=0) >= 2
            S["HIGH120"][t] = AC[t] >= np.nanmax(AC[t - 119:t], axis=0)
            S["IGNITE"][t] = (ret[t] >= 0.10) & (V[t] >= 3 * roll_med(V, t))
            S["GAP5"][t] = (AO[t] / AC[t - 1] - 1 >= 0.05) & (AC[t] >= AO[t])
            S["REBOUND"][t] = (AC[t] / np.nanmax(AH[t - 119:t + 1], axis=0) <= 0.6) & (AC[t] / AC[t - 10] - 1 >= 0.20)
            hot = wide[t] & (AC[t] / AC[t - 20] - 1 >= 0.30); cnt = np.bincount(ind_id[hot & (ind_id >= 0)], minlength=len(inds)); S["THEME3"][t] = (ind_id >= 0) & (cnt[np.maximum(ind_id, 0)] >= 3)
            S["UNDER100"][t] = C[t] < 100
            if t <= t_hi:
                fm = np.nanmax(AC[t + 1:t + 1 + FWD], axis=0) / AC[t] - 1; fmax[t] = fm; Y[t] = fm >= 1.0; Y50[t] = fm >= 0.5
                last = AC[t + FWD].copy(); f60[t] = last / AC[t] - 1
                low10 = np.nanmin(AL[t + 1:t + 11], axis=0); stop10[t] = low10 < np.nanmin(AL[t - 2:t + 1], axis=0); dd10[t] = low10 / AC[t] - 1
        for t in range(t_lo, T): S["WASH"][t] = np.nanmin(breadth[t - 9:t + 1]) <= 25
    S["IGNITE+THEME3"] = S["IGNITE"] & S["THEME3"]; S["IGNITE+WASH"] = S["IGNITE"] & S["WASH"]; S["LEAD95+DELIV5"] = S["LEAD95"] & S["DELIV5"]
    S["LIMIT2+VOL5"] = S["LIMIT2"] & S["VOL5"]; S["LEAD95+THEME3"] = S["LEAD95"] & S["THEME3"]; S["REBOUND+WASH"] = S["REBOUND"] & S["WASH"]
    WORDS = {"LEAD95": "On the leader list (strength rank 95+)", "LEAD80": "Strength rank 80+", "VOL5": "Volume 5x its usual", "DELIV5": "Delivery (shares actually taken home) 5x its usual",
             "TICKET2": "Average order size 2x its usual", "LIMITUP": "Closed at the day's high, up 4.8%+ (limit-style close)", "LIMIT2": "Two limit-style closes in 5 sessions",
             "HIGH120": "New 120-session closing high", "IGNITE": "Up 10%+ in a day on 3x volume", "GAP5": "Gapped up 5%+ and held", "REBOUND": "40%+ under its high, up 20%+ in 10 sessions",
             "THEME3": "3+ stocks of its industry up 30%+ in 20 sessions", "UNDER100": "Price under Rs 100", "SMALL": "Trades under Rs 5 crore a day", "WASH": "Market washed out in the last 10 sessions (25% or fewer stocks in an uptrend)",
             "IGNITE+THEME3": "Big-volume 10% day AND a hot industry", "IGNITE+WASH": "Big-volume 10% day AND a washed-out market", "LEAD95+DELIV5": "Leader AND delivery 5x",
             "LIMIT2+VOL5": "Two limit-style closes AND volume 5x", "LEAD95+THEME3": "Leader AND a hot industry", "REBOUND+WASH": "Beaten-down rebound AND a washed-out market"}
    m_all = np.zeros((T, N), bool); m_all[t_lo:t_hi + 1] = wide[t_lo:t_hi + 1] & np.isfinite(fmax[t_lo:t_hi + 1])
    base = {"stock_evenings": int(m_all.sum()), "doubled_pct": r1(100 * Y[m_all].mean(), 2), "up50_pct": r1(100 * Y50[m_all].mean(), 2), "median_60_session_return_pct": r1(100 * np.nanmedian(f60[m_all])),
            "down20_pct": r1(100 * np.nanmean(f60[m_all] <= -0.2)), "tight_stop_hit_in_10_pct": r1(100 * stop10[m_all].mean())}
    # episodes: runs of doubling evenings per stock
    episodes = []
    for j in np.nonzero((Y & m_all).any(axis=0))[0]:
        ts = np.nonzero(Y[:, j] & m_all[:, j])[0]; start = ts[0]; prev = ts[0]
        for t in list(ts[1:]) + [None]:
            if t is None or t - prev > GAP_EP: episodes.append((int(j), int(start), int(prev))); start = t
            prev = t if t is not None else prev
    table = {}
    for k, M in S.items():
        m = M & m_all; first = m.copy()
        for t in range(t_lo, t_hi + 1): first[t] &= ~M[t - GAP_EP:t].any(axis=0)
        n = int(first.sum())
        if n == 0: table[k] = {"words": WORDS[k], "events": 0}; continue
        yd = Y[first]; early = sum(M[max(s - 5, 0):s + 11, j].any() for j, s, _ in episodes); before = sum(M[max(s - 10, 0):s, j].any() for j, s, _ in episodes)
        table[k] = {"words": WORDS[k], "events": n, "stocks": int(first.any(axis=0).sum()), "doubled_pct": r1(100 * yd.mean(), 2), "up50_pct": r1(100 * Y50[first].mean(), 1),
                    "lift_doubled": r1(yd.mean() / Y[m_all].mean(), 1), "median_best_gain_60_pct": r1(100 * np.nanmedian(fmax[first])), "median_60_session_return_pct": r1(100 * np.nanmedian(f60[first])),
                    "down20_pct": r1(100 * np.nanmean(f60[first] <= -0.2)), "tight_stop_hit_in_10_pct": r1(100 * stop10[first].mean()),
                    "tight_stop_hit_in_10_pct_among_doublers": r1(100 * stop10[first & Y].mean()) if (first & Y).any() else None,
                    "median_worst_fall_in_10_pct_among_doublers": r1(100 * np.nanmedian(dd10[first & Y])) if (first & Y).any() else None,
                    "episodes_caught_within_10_sessions_of_start": int(early), "episodes_with_sign_in_10_sessions_before": int(before)}
    # the episodes themselves
    ep_rows = []
    for j, s, e in episodes:
        pk = s + 1 + int(np.nanargmax(AC[s + 1:s + 1 + FWD, j])); signs_at = [k for k in ("LEAD95", "VOL5", "DELIV5", "TICKET2", "LIMITUP", "IGNITE", "GAP5", "REBOUND", "THEME3", "WASH", "HIGH120") if S[k][max(s - 5, 0):s + 11, j].any()]
        ep_rows.append({"sym": syms[j], "start": dates[s], "peak": dates[pk], "gain_pct": r1(100 * (AC[pk, j] / AC[s, j] - 1)), "rank_at_start": r1(rank[s, j], 0), "industry": ind_of.get(syms[j]),
                        "turnover_cr_at_start": r1(np.nanmedian(TO[s - 19:s + 1, j]) / 100, 2), "price_at_start": r1(C[s, j], 2), "signs_near_start": signs_at, "breadth_at_start": r1(breadth[s])})
    none = [r for r in ep_rows if not [k for k in r["signs_near_start"] if k not in ("WASH", "THEME3")]]
    by_month = dict(sorted(Counter(r["start"][:7] for r in ep_rows).items())); by_ind = Counter(r["industry"] or "not mapped" for r in ep_rows).most_common(12)
    month_breadth = {}
    for t in range(t_lo, T): month_breadth.setdefault(dates[t][:7], []).append(breadth[t])
    doc = {"_meta": {"built_by": "tools/research/doubler_signatures.py", "descriptive": True, "store": f"{dates[0]}..{dates[-1]} ({T} sessions)", "evenings": f"{dates[t_lo]}..{dates[t_hi]} ({len(ev)})",
                     "outcome": "highest close of the next 60 sessions is 100%+ above tonight's close", "event": "a sign with no such sign in the stock's previous 20 sessions",
                     "caution": "many signs on one 14-month stretch; stock-evenings overlap; leads to test, not findings"},
           "base": base, "signs": table, "episodes": {"count": len(ep_rows), "stocks": len({r['sym'] for r in ep_rows}), "by_start_month": by_month, "top_industries": by_ind,
                                                      "with_no_price_or_volume_sign_near_start": len(none), "examples_no_sign": sorted(none, key=lambda r: -r["gain_pct"])[:15],
                                                      "median_rank_at_start": r1(np.nanmedian([r["rank_at_start"] for r in ep_rows if r["rank_at_start"] is not None]), 0),
                                                      "rows": sorted(ep_rows, key=lambda r: -r["gain_pct"])},
           "breadth_by_month": {k: {"low": r1(np.nanmin(v)), "median": r1(np.nanmedian(v))} for k, v in month_breadth.items()}}
    # CUPID case file
    j = syms.index("CUPID"); ok = np.isfinite(AC[:, j]); first_t = int(np.nonzero(ok)[0][0])
    lows = int(first_t + np.nanargmin(AC[first_t:, j])); hi = int(lows + np.nanargmax(AC[lows:, j]))
    def first_on(k, a=t_lo): ts = np.nonzero(S[k][a:, j])[0]; return dates[a + ts[0]] if ts.size else None
    cup = {"first_session": dates[first_t], "low": [dates[lows], r1(C[lows, j], 2)], "high": [dates[hi], r1(C[hi, j], 2)], "last": [dates[-1], r1(C[-1, j], 2)],
           "gain_low_to_high_pct_adjusted": r1(100 * (AC[hi, j] / AC[lows, j] - 1)), "fall_from_high_pct": r1(100 * (AC[-1, j] / AC[hi, j] - 1)),
           "turnover_cr_median_20": {dates[t]: r1(np.nanmedian(TO[t - 19:t + 1, j]) / 100, 1) for t in range(t_lo, T, 40)}, "rank_by_date": {dates[t]: r1(rank[t, j], 0) for t in range(t_lo, T, 20)},
           "first_dates": {k: first_on(k) for k in ("LEAD80", "LEAD95", "VOL5", "DELIV5", "TICKET2", "LIMITUP", "IGNITE", "GAP5", "HIGH120", "THEME3")},
           "days_on_leader_list": int(S["LEAD95"][:, j].sum()), "limit_style_closes": int(limit_up[t_lo:, j].sum()), "doubling_evenings": int((Y[:, j] & m_all[:, j]).sum()),
           "episodes": [r for r in ep_rows if r["sym"] == "CUPID"],
           "worst_10_session_falls_while_leader_pct": r1(100 * np.nanpercentile(dd10[S["LEAD95"][:, j] & m_all[:, j], j], 10)) if (S["LEAD95"][:, j] & m_all[:, j]).any() else None,
           "tight_stop_hit_in_10_pct_while_leader": r1(100 * stop10[S["LEAD95"][:, j] & m_all[:, j], j].mean()) if (S["LEAD95"][:, j] & m_all[:, j]).any() else None,
           "monthly_close": {}}
    for t in range(first_t, T):
        if ok[t]: cup["monthly_close"][dates[t][:7]] = r1(AC[t, j] * C[-1, j] / AC[-1, j], 2)
    doc["cupid"] = cup
    # after each washout low (breadth minimum under 25, lows at least 30 sessions apart): how many stocks were up 30% / 50% the same number of sessions later
    lows_t = []
    for t in sorted(range(t_lo, T), key=lambda t: breadth[t]):
        if breadth[t] <= 25 and all(abs(t - u) >= 30 for u in lows_t): lows_t.append(t)
    lows_t.sort(); k = T - 1 - lows_t[-1]; wo = []
    for t in lows_t:
        u = min(t + k, T - 1); m = wide[t] & np.isfinite(AC[t]) & np.isfinite(AC[u]); g = AC[u] / AC[t] - 1
        top = sorted([(syms[i], r1(100 * g[i])) for i in np.nonzero(m)[0]], key=lambda r: -r[1])[:12]
        wo.append({"low_date": dates[t], "breadth_at_low": r1(breadth[t]), "sessions_after": int(u - t), "to": dates[u], "stocks": int(m.sum()), "up30": int((g[m] >= 0.3).sum()), "up50": int((g[m] >= 0.5).sum()),
                   "median_pct": r1(100 * np.nanmedian(g[m])), "top": top})
    doc["after_washouts"] = {"sessions_compared": int(k), "rows": wo}
    doc["cupid"]["leader_account_trades_first_start"] = cupid_trades()
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    pictures(doc, P, j, S, limit_up, rank, breadth, dates, t_lo, ep_rows)
    print(json.dumps({"base": base, "episodes": {k: v for k, v in doc["episodes"].items() if k not in ("rows", "examples_no_sign")}}, indent=1))
    for k, v in sorted(table.items(), key=lambda kv: -(kv[1].get("doubled_pct") or 0)): print(k, {x: v.get(x) for x in ("events", "doubled_pct", "lift_doubled", "up50_pct", "median_60_session_return_pct", "down20_pct", "tight_stop_hit_in_10_pct", "tight_stop_hit_in_10_pct_among_doublers", "median_worst_fall_in_10_pct_among_doublers", "episodes_caught_within_10_sessions_of_start")})
    print(json.dumps({k: v for k, v in cup.items() if k not in ("monthly_close",)}, indent=1))


def cupid_trades():
    """CUPID's trades in the audited leader account of edge hunt A (seasoned baseline, first start, store cut 2026-11-13)"""
    sys.path.insert(0, str(HERE)); import edge_hunt_a as E
    P, AGE = E.load("panel_fixed", "2026-11-13"); days = E.prepare(P, AGE); cfg = dict(E.BASE, seasoned=True); o = E.leader_orders(days, cfg); j = P.syms.index("CUPID")
    res = E.run_account(P, days, cfg, E.ten_starts(days)[0], lambda t, d: o.get(t), P.T - 1); d = [str(x) for x in P.dates]
    tr = [{"buy": d[x["entry_session"]], "sell": d[x["exit_session"]] if x["exit_session"] is not None else None, "shares": x["shares"], "result_rs": round(x["pnl"]), "times_risk": round(x["r_net"], 2), "why": x["reason"]} for x in res["trades"] if x["sym_j"] == j]
    t = d.index("2025-06-25"); ratio = float(P.AC[-1, j] / P.AO[t + 1, j])
    return {"trades": tr, "count": len(tr), "won": sum(x["result_rs"] > 0 for x in tr), "total_rs": sum(x["result_rs"] for x in tr), "evenings_a_candidate": sum(1 for tt, dd in days.items() if j in set(dd["js"][o[tt]].tolist())), "evenings": len(days),
            "buy_and_hold_from_first_leader_evening": {"buy": d[t + 1], "to": d[-1], "times": round(ratio, 2), "rs_37500_becomes": round(37500 * ratio)}}


def pictures(doc, P, j, S, limit_up, rank, breadth, dates, t_lo, ep_rows):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    PICS.mkdir(parents=True, exist_ok=True)
    PAGE, INK, BLUE, UP, DOWN, GREY = "#f4f1ea", "#121212", "#1f3bff", "#007a50", "#c8102e", "#8a877f"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "figure.facecolor": PAGE, "axes.facecolor": PAGE,
                         "axes.spines.top": False, "axes.spines.right": False})
    T = P.T; x = np.arange(T); px = P.AC[:, j] * P.C[-1, j] / P.AC[-1, j]; ok = np.isfinite(px)
    # 1. CUPID
    fig, (a, b) = plt.subplots(2, 1, figsize=(11, 6.8), gridspec_kw={"height_ratios": [3, 1]}, sharex=True)
    lead = S["LEAD95"][:, j]; a.fill_between(x, np.nanmin(px) * 0.9, np.where(lead, px, np.nan), color=BLUE, alpha=0.10, step="mid", label="on the leader list (strength rank 95+)")
    a.plot(x[ok], px[ok], color=INK, lw=1.3, label="price")
    first = True
    for tr in doc["cupid"]["leader_account_trades_first_start"]["trades"]:
        i0 = dates.index(tr["buy"]); i1 = dates.index(tr["sell"]) if tr["sell"] else T - 1
        a.plot(x[i0:i1 + 1], px[i0:i1 + 1], color=UP if tr["result_rs"] > 0 else DOWN, lw=4.5, solid_capstyle="butt", label=("the rule held it (green = that trade made money, red = lost)" if first else None)); first = False
    ig = S["IGNITE"][:, j]; a.scatter(x[ig], px[ig], s=70, facecolors="none", edgecolors=INK, lw=1.4, zorder=4, label="up 10%+ on 3x volume")
    t_first = np.nonzero(lead)[0]; a.set_yscale("log")
    if t_first.size: a.axvline(t_first[0], color=BLUE, lw=1.2); a.text(t_first[0] + 3, np.nanmin(px) * 0.95, f"first on the leader list, {dates[t_first[0]]}", color=BLUE, fontsize=10, va="bottom")
    ca = dates.index("2026-03-09"); a.axvline(ca, color=GREY, lw=1, ls=(0, (2, 2))); a.text(ca + 3, np.nanmax(px) * 0.80, "4:1 bonus", color=GREY, fontsize=10)
    fig.suptitle("CUPID: the rule saw it for 262 sessions and held it in ten short pieces", x=0.012, ha="left", fontsize=14, fontweight="bold", color=INK)
    a.set_ylabel("price, Rs (log scale, adjusted)"); a.legend(frameon=False, loc="upper left", fontsize=9.5); a.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}")); a.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    to = P.TO[:, j] / 100; b.bar(x[ok], to[ok], color=GREY, width=1.0); b.set_ylabel("traded, Rs crore"); tk = [t for t in range(0, T, 42)]; b.set_xticks(tk); b.set_xticklabels([dates[t][:7] for t in tk])
    fig.tight_layout(rect=(0, 0, 1, 0.96)); fig.savefig(PICS / "cupid_signs.png", dpi=170); plt.close(fig)
    # 2. signs: share of first-time events that doubled
    import textwrap
    tb = [(v["words"], v["doubled_pct"], v["events"], k) for k, v in doc["signs"].items() if v.get("events", 0) >= 30 and k not in ("LEAD80",) and v["doubled_pct"] > 0]; tb.sort(key=lambda r: r[1])
    fig, a = plt.subplots(figsize=(11, 0.5 * len(tb) + 1.9)); base = doc["base"]["doubled_pct"]
    a.barh(range(len(tb)), [r[1] for r in tb], color=[BLUE if "+" in r[3] else INK for r in tb], height=0.6)
    for i, r in enumerate(tb): a.text(r[1] + 0.08, i, f"{r[1]:.1f} in 100   ({r[2]:,} signals)", va="center", fontsize=10, color=INK)
    a.axvline(base, color=DOWN, lw=1.4); a.text(base + 0.08, -0.95, f"any stock, any evening: {base:.1f} in 100", color=DOWN, fontsize=10, va="center")
    a.set_yticks(range(len(tb))); a.set_yticklabels([textwrap.fill(r[0], 44) for r in tb], fontsize=10); a.set_xlabel("how many in 100 went on to double within 60 sessions"); a.set_xlim(0, max(r[1] for r in tb) * 1.55); a.set_ylim(-1.5, len(tb) - 0.4)
    fig.suptitle("Which signs came before a double? Even the best one is right 4 times in 100 (blue = two signs together)", x=0.012, ha="left", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.96)); fig.savefig(PICS / "signs_lift.png", dpi=170); plt.close(fig)
    # 3. births by month over the market's breadth (one shared session axis)
    fig, (a, b) = plt.subplots(2, 1, figsize=(11, 5.8), sharex=True, gridspec_kw={"height_ratios": [1.2, 1]})
    for m, v in doc["episodes"]["by_start_month"].items():
        idx = [t for t in range(t_lo, T) if dates[t][:7] == m]
        a.bar(np.mean(idx), v, width=len(idx) * 0.8, color=INK); a.text(np.mean(idx), v + 1.2, str(v), ha="center", fontsize=10)
    t_hi = T - FWD - 1; a.axvspan(t_hi, T - 1, color=GREY, alpha=0.18); a.text(t_hi + 2, 40, "too recent to know\n(needs 60 sessions)", fontsize=9.5, color=INK)
    a.set_ylabel("doubling runs that began"); a.set_ylim(0, 68)
    xs = np.arange(t_lo, T); b.plot(xs, breadth[t_lo:], color=BLUE, lw=1.6); b.axhline(25, color=DOWN, lw=1); b.text(xs[2], 27, "25 or fewer: washed out", color=DOWN, fontsize=9.5)
    for r in doc["after_washouts"]["rows"]:
        t = dates.index(r["low_date"]); b.scatter([t], [breadth[t]], color=DOWN, zorder=3, s=30); b.text(t, breadth[t] - 7, r["low_date"][5:], ha="center", fontsize=9, color=DOWN)
    b.set_ylabel("stocks in an uptrend, of 100"); b.set_ylim(0, 95); tk = [t for t in range(t_lo, T, 21)]; b.set_xticks(tk); b.set_xticklabels([dates[t][2:7] for t in tk], fontsize=9); b.set_xlim(xs[0], xs[-1])
    fig.suptitle("Doubles are born in bunches, right after the market is washed out", x=0.012, ha="left", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.96)); fig.savefig(PICS / "births_by_month.png", dpi=170); plt.close(fig)


if __name__ == "__main__":
    main()
