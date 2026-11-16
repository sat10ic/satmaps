#!/usr/bin/env python3
"""Group history (16 Nov 2026): data for the v3 screens' rank race, dot rows, rotation quarters, market map and peer row
(design/LAYMAN_DESIGN_V3_2026-11-16.md section 4, steps 2 and 4). DESCRIPTIVE DATA ONLY: plain equal-weight returns, ranks, counts and
turnover; no rating word.

Groups, members and rules are cloud_groups.json's own (web/tools/build_cloud_daily.py, imported, not copied): sector / industry /
sub-industry from today_slice.json rows and themes from config/super_themes.json (membership as of the taxonomy file's date, applied to
every past session); a group counts on a session when 4 or more of its members are liquid that session with funds removed
(asym_core.universe); returns are equal-weight means of those members' adjusted-close moves (build_cloud_daily.ret_k); ranks within
a level, 1 = strongest, ties by name (build_cloud_daily.ranks). Prices: build_cloud_daily's loader (the corrected chain).
  weeks         the last session of each calendar week (Monday to Sunday) for the latest 26 weeks; the newest is the store's last
                session, even when its week is not over. Each week's figures use only data up to that session.
  rotation      relative strength = the group's 60-session return minus the equal-weight 60-session return of every universe stock
                that session; momentum = that relative strength minus its value 4 weeks earlier. Quarter by the signs: leading (strength
                above 0, momentum above 0), fading (above 0, momentum 0 or below), lagging (0 or below, momentum 0 or below), improving
                (0 or below, momentum above 0).
  latest        each group's liquid members on the last session with their 1-, 5- and 20-session moves and turnover (median of the 20
                latest non-special sessions, today included, and today's), and the group's turnover today and its share of the market's
                (every universe stock's turnover today).
Usage, from SatMaps/: BHAV=<folder> python3 web/tools/build_group_history.py [--out FILE]
Test: BHAV=<folder> python3 web/tools/test_build_group_history.py
"""
import argparse, json, sys, warnings
from datetime import date as _date
from pathlib import Path
import numpy as np

H = Path(__file__).resolve().parent; ROOT = H.parents[1]
sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "tools" / "research"))
warnings.simplefilter("ignore", RuntimeWarning)
import build_cloud_daily as CD

PUB = ROOT / "web" / "public" / "data"
OUT = PUB / "group_history.json"
WEEKS = 26
MOM_WEEKS = 4
LEVELS = ("sector", "industry", "sub_industry", "theme")
QUAD_RULE = ("leading: relative strength above 0 and momentum above 0; fading: relative strength above 0, momentum 0 or below; "
             "lagging: relative strength 0 or below, momentum 0 or below; improving: relative strength 0 or below, momentum above 0")


def f2(x): return CD._f(x, 2)
def f1(x): return CD._f(x, 1)


def quadrant(rs, mom):
    if rs is None or mom is None: return None
    if rs > 0: return "leading" if mom > 0 else "fading"
    return "improving" if mom > 0 else "lagging"


def week_ends(P):
    """indices of the last session of each calendar week (Monday-Sunday), oldest first; the newest is the store's last session"""
    out = []; prev = None
    for t, d in enumerate(P.dates):
        y, m, dd = (int(x) for x in str(d)[:10].split("-")); wk = _date(y, m, dd).isocalendar()[:2]
        if prev is not None and wk != prev: out.append(t - 1)
        prev = wk
    out.append(P.T - 1)
    return out


def group_retk(c, u, G, k):
    """group -> equal-weight k-session move on session u over its liquid members with both closes; 4+ such members (build_cloud_daily.group_ret20's rule for any k)"""
    if k == 20: return CD.group_ret20(c, u, G)
    U = CD.U_of(c, u); r = CD.ret_k(c.P, u, k); out = {}
    if U is None: return out
    for g, js in G.items():
        m = js[U[js] & np.isfinite(r[js])]
        if m.size >= CD.GROUP_MIN: out[g] = float(r[m].mean())
    return out


def snapshot(c, u, GM):
    """level -> {group: values} on session u (data at or before u only)"""
    P = c.P; U = CD.U_of(c, u); a50, _ = CD.above_ma(P, u, 50, 1); r60 = CD.ret_k(P, u, 60)
    mk = r60[U & np.isfinite(r60)]; mkt60 = float(mk.mean()) if mk.size else np.nan
    out = {"_market_ret60": mkt60}
    for lvl in LEVELS:
        G = GM[lvl]; g20 = group_retk(c, u, G, 20); g60 = group_retk(c, u, G, 60); k20 = CD.ranks(g20); k60 = CD.ranks(g60); d = {}
        for g, js in G.items():
            m = js[U[js]]
            if m.size < CD.GROUP_MIN: continue
            rs = g60[g] - mkt60 if (g in g60 and np.isfinite(mkt60)) else None
            d[g] = {"members": int(m.size), "ret20": g20.get(g), "rank20": k20.get(g), "ret60": g60.get(g), "rank60": k60.get(g),
                    "above50": 100 * float(a50[m].mean()), "rs": rs}
        out[lvl] = d
    return out


def build(P=None, log=print, fund_mask=None):
    P = P if P is not None else CD.load_panel_chainfix()
    if fund_mask is not None: P._FUNDSYM = fund_mask              # cut-store test: hold the whole-store fund label fixed
    c = CD.context(P); tax, themes, tax_date = CD.taxonomy(); GM = CD.group_members(P, tax, themes)
    we = week_ends(P); snaps_t = we[-(WEEKS + MOM_WEEKS):]
    snaps = [snapshot(c, u, GM) for u in snaps_t]
    weeks = [str(P.dates[u]) for u in snaps_t[-WEEKS:]]; off = len(snaps_t) - WEEKS
    t = P.T - 1; U = CD.U_of(c, t)
    rets = {k: CD.ret_k(P, t, k) for k in (1, 5, 20)}
    to20 = np.nanmedian(P.TO[np.ix_(CD.vol_sessions(P, t, 20, include_t=True), np.arange(P.N))], axis=0) / 100; to_now = P.TO[t] / 100
    mkt_to = float(np.nansum(P.TO[t][U])) / 100
    stocks = {}; levels = {}
    for lvl in LEVELS:
        names = sorted({g for s in snaps[off:] for g in s[lvl]})
        rows = {}
        for g in names:
            ser = {k: [] for k in ("members", "ret20_pct", "rank20", "ret60_pct", "rank60", "above50_pct", "rel_strength", "momentum", "quadrant")}
            for i in range(off, len(snaps)):
                v = snaps[i][lvl].get(g); v4 = snaps[i - MOM_WEEKS][lvl].get(g)
                rs = None if v is None else v["rs"]; rs4 = None if v4 is None else v4["rs"]
                mom = (rs - rs4) if (rs is not None and rs4 is not None) else None
                ser["members"].append(None if v is None else v["members"])
                ser["ret20_pct"].append(None if v is None else f2(v["ret20"])); ser["rank20"].append(None if v is None else v["rank20"])
                ser["ret60_pct"].append(None if v is None else f2(v["ret60"])); ser["rank60"].append(None if v is None else v["rank60"])
                ser["above50_pct"].append(None if v is None else f1(v["above50"]))
                ser["rel_strength"].append(f2(rs)); ser["momentum"].append(f2(mom)); ser["quadrant"].append(quadrant(f2(rs), f2(mom)))
            r_now, r_12 = ser["rank20"][-1], ser["rank20"][-13]
            row = {"weekly": ser, "rank20_change_12_weeks": (r_12 - r_now) if (r_now is not None and r_12 is not None) else None}
            js = GM[lvl][g]; m = js[U[js]]
            if m.size >= CD.GROUP_MIN:
                gto = float(np.nansum(P.TO[t][m])) / 100
                row["latest"] = {"members": sorted(P.syms[j] for j in m), "turnover_today_cr": f2(gto), "turnover_share_of_market_pct": f2(100 * gto / mkt_to) if mkt_to > 0 else None}
                for j in m:
                    s = P.syms[j]
                    if s not in stocks:
                        stocks[s] = {"ret_1d_pct": f2(rets[1][j]), "ret_5d_pct": f2(rets[5][j]), "ret_20d_pct": f2(rets[20][j]),
                                     "turnover_20d_median_cr": f2(to20[j]), "turnover_today_cr": f2(to_now[j])}
            else:
                row["latest"] = None
            rows[g] = row
        lw = snaps[-1][lvl]; ranked = [g for g in rows if lw.get(g, {}).get("rank20") is not None]
        q = {}
        for g in rows:
            w = rows[g]["weekly"]["quadrant"][-1]
            if w: q[w] = q.get(w, 0) + 1
        levels[lvl] = {"membership": {"taxonomy_file": "web/public/data/today_slice.json" if lvl != "theme" else "config/super_themes.json over today_slice.json",
                                      "as_of": tax_date, "rule": f"membership as of {tax_date} applied to every past week (a stock's group is not re-dated)"},
                       "groups": len(rows), "ranked_latest": len(ranked), "quadrants_latest": dict(sorted(q.items())), "rows": rows}
    meta = CD.meta(c, t, {
        "weeks": "the last session of each calendar week (Monday to Sunday), oldest first; the newest is the store's last session",
        "weekly.members": "liquid members that week (4+ needed for a value)", "weekly.ret20_pct / ret60_pct": "equal-weight mean move of that week's liquid members over 20 / 60 sessions, %",
        "weekly.rank20 / rank60": "rank of that return within the level that week, 1 = strongest, ties by name",
        "weekly.above50_pct": "that week's liquid members closing above their 50-session average, out of 100",
        "weekly.rel_strength": "the group's 60-session return minus the equal-weight 60-session return of every universe stock that session, percentage points",
        "weekly.momentum": f"rel_strength minus its value {MOM_WEEKS} weeks earlier, percentage points (null when either is missing)",
        "weekly.quadrant": QUAD_RULE, "rank20_change_12_weeks": "rank 12 weeks before the latest week minus the latest rank: positive = climbed",
        "latest.members": "liquid members on the last session (funds removed), the dots of the dot rows and peer row",
        "latest.turnover_today_cr": "sum of the members' turnover today, Rs crore", "latest.turnover_share_of_market_pct": "that sum over the turnover of every universe stock today, out of 100 (themes overlap, so shares across themes do not add to 100)",
        "stocks": "one entry per member symbol: ret_1d / 5d / 20d_pct = adjusted-close moves over 1, 5, 20 sessions, %; turnover_20d_median_cr = median turnover of the 20 latest non-special sessions (today included), Rs crore; turnover_today_cr = today's turnover, Rs crore",
        "market": "ret60_pct = the equal-weight 60-session return of every universe stock each week (the base of rel_strength); turnover_today_cr = every universe stock's turnover today"},
        "Not cluster_radar.json's lens scores or states and not a buy or avoid list: plain equal-weight returns, ranks, counts and turnover. Group membership is as of the taxonomy file, not as of each week.",
        {"built_by": "web/tools/build_group_history.py", "weeks": weeks, "sources": ["NSE daily files (BHAV folder)", "web/public/data/today_slice.json (taxonomy)", "config/super_themes.json", "web/tools/build_cloud_daily.py (rules)", "design/data/special_sessions.json"],
         "window": {"first_week": weeks[0], "last_week": weeks[-1], "weeks": WEEKS, "extra_weeks_for_momentum": MOM_WEEKS}})
    meta["built_utc"] = None
    ld = _date(*(int(x) for x in weeks[-1][:10].split("-")))           # added 16 Nov (audit): label a newest week that is not over
    meta["newest_week"] = {"date": weeks[-1], "part_week": ld.weekday() < 4,
                           "rule": "part_week is true when the store's last session falls before Friday of its calendar week: that week's figures use only the sessions so far (a holiday Friday is not known here, so a Thursday-ending week reads as part week)"}
    market = {"ret60_pct": [f2(s["_market_ret60"]) for s in snaps[off:]], "turnover_today_cr": f2(mkt_to), "universe_stocks_today": int(U.sum())}
    return {"_meta": meta, "market": market, "levels": levels, "stocks": dict(sorted(stocks.items()))}


def dumps(doc):
    return json.dumps(doc, separators=(",", ":"), ensure_ascii=False)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=str(OUT)); a = ap.parse_args()
    doc = build()
    from atomic_io import write_text_atomic
    n = write_text_atomic(a.out, dumps(doc))
    print(f"wrote {a.out} ({n} bytes); weeks {doc['_meta']['weeks'][0]}..{doc['_meta']['weeks'][-1]}")


if __name__ == "__main__":
    main()
