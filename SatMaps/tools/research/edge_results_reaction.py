#!/usr/bin/env python3
"""Edge hunt B: the market's reaction to quarterly results, described and traded (16 Nov 2026, EXPLORATORY).

Registration (refuses to run if its md5 changes): design/EDGE_HUNT_B_PREREG_2026-11-16.md. Definitions: web/tools/results_reaction_core.py.
Writes design/data/edge_results_reaction.json; `--report` then writes design/EDGE_HUNT_B_2026-11-16.md from the JSON alone.
Usage (from SatMaps/):  BHAV=<folder> python3 tools/research/edge_results_reaction.py   then   python3 tools/research/edge_results_reaction.py --report
"""
import hashlib, json, os, sys, time, warnings
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools"))
warnings.simplefilter("ignore", RuntimeWarning)

PREREG = ROOT / "design" / "EDGE_HUNT_B_PREREG_2026-11-16.md"
PREREG_MD5 = "2a6ffc014ef695faf0a4b70c4ee9b804"
OUT = ROOT / "design" / "data" / "edge_results_reaction.json"
MD = ROOT / "design" / "EDGE_HUNT_B_2026-11-16.md"
FEED = ROOT / "design" / "data" / "feeds" / "ep_earnings_merged.jsonl"
DESIGN_END = "2026-05-31"
HOLD_LAST_REACTION = "2026-11-13"
HORIZONS = (1, 3, 5, 10, 20, 60)
ENTRIES = ("E-A", "E-B", "E-C", "E-D")
ENTRY_WORDS = {"E-A": "buy the strong reaction next day", "E-B": "buy the day-one high", "E-C": "the quiet beat", "E-D": "pullback after the reaction"}
EXIT_WORDS = {"TRAIL3": "trail 3 usual daily moves under the highest close (up to 60 sessions)", "HOLD20": "hold 20 sessions",
              "HALF3_LOW10": "half at 3x risk, then trail the 10-session low (up to 60 sessions)"}
N_RANDOM = 500


def r4(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 4)


def quarter_of(d):
    return f"{d[:4]}Q{(int(d[5:7]) - 1) // 3 + 1}"


# ==================================================================== run
def run():
    t0 = time.time(); started = datetime.now().isoformat(timespec="seconds")
    md5 = hashlib.md5(PREREG.read_bytes()).hexdigest()
    if md5 != PREREG_MD5:
        sys.exit(f"registration changed (md5 {md5} != {PREREG_MD5}): refusing to run")
    import panel_fixed, liquid_age, explosion_core as X, asym_core as A
    import results_reaction_core as R
    from stalk_core import score_day
    P = panel_fixed.load_panel(); T, N = P.T, P.N; dates = [str(d) for d in P.dates]
    print(f"panel {T} x {N} {dates[0]}..{dates[-1]} ({time.time()-t0:.0f}s)")

    # ---- evenings: universe, ADR, state, strength
    U = np.zeros((T, N), bool); ADR = np.full((T, N), np.nan); RS = np.full((T, N), np.nan); STATE = ["unknown"] * T
    for t in range(liquid_age.T_LO, T):
        S = score_day(P, t)
        if S is None: continue
        U[t] = X.universe_mask(P, t, S); ADR[t] = S["adr"]; RS[t] = S["rs"]; STATE[t] = S["state"]
    AGE = liquid_age.liquid_age(U); SEAS = U & liquid_age.seasoned(AGE)
    print(f"universe done ({time.time()-t0:.0f}s)")
    RA = R.reaction_arrays(P); GAP, CIR, VX = RA["gap"], RA["cir"], RA["vx"]
    with np.errstate(all="ignore"):
        TO20 = np.full((T, N), np.nan)
        for t in range(19, T): TO20[t] = np.nanmedian(P.TO[t - 19:t + 1], axis=0)

    # ---- events
    evs, ecount = R.load_events(FEED, dates, list(P.syms))
    hold_k_max = max(i for i, d in enumerate(dates) if d <= HOLD_LAST_REACTION)
    OOH = ("pre-open", "evening", "non-trading day")
    keep = []; drop = Counter()
    for e in evs:
        if e["cls"] not in OOH: continue
        k = e["k"]
        if k < 1 or STATE[k - 1] == "unknown" and not U[k - 1].any(): drop["evening before not scored"] += 1; continue
        j = e["j"]
        if not U[k - 1, j]: drop["not in the liquid universe the evening before"] += 1; continue
        if not SEAS[k - 1, j]: drop["newly liquid (liquid age under 20)"] += 1; continue
        per = "design" if e["filing_date"] <= DESIGN_END else ("holdout" if k <= hold_k_max else "after holdout")
        if per == "after holdout": drop["reaction after 2026-11-13"] += 1; continue
        e.update(per=per, gap=float(GAP[k, j]), cir=float(CIR[k, j]), vx=float(VX[k, j]), ret=float(P.RET[k, j]), adr=float(ADR[k - 1, j]),
                 state=STATE[k], rdate=dates[k], q=quarter_of(dates[k]), lowk=float(P.AL[k, j]), highk=float(P.AH[k, j]))
        keep.append(e)
    print(f"events kept {len(keep)} ({time.time()-t0:.0f}s)")
    des = [e for e in keep if e["per"] == "design"]; hol = [e for e in keep if e["per"] == "holdout"]
    D0 = min(e["k"] for e in des); D1 = max(e["k"] for e in des); H0 = min(e["k"] for e in hol); H1 = max(e["k"] for e in hol)

    # ---- coverage per quarter
    cov = {}
    allf = R.filing_sessions(FEED, dates, list(P.syms))
    for q in sorted({quarter_of(d) for d in dates[D0:]}):
        ts_ = [t for t in range(D0, T) if quarter_of(dates[t]) == q]
        seas_any = SEAS[ts_].any(axis=0)
        evq = [e for e in keep if e["q"] == q]
        anyf = np.zeros(N, bool)
        for j, fs in allf.items():
            if np.any((fs >= ts_[0]) & (fs <= ts_[-1])): anyf[j] = True
        cov[q] = {"sessions": len(ts_), "events": len(evq), "design": sum(e["per"] == "design" for e in evq), "holdout": sum(e["per"] == "holdout" for e in evq),
                  "seasoned_stocks": int(seas_any.sum()), "share_with_event_pct": r4(100 * len({e["j"] for e in evq}) / max(1, seas_any.sum())),
                  "share_with_any_filing_any_timing_pct": r4(100 * (anyf & seas_any).sum() / max(1, seas_any.sum()))}
    by_cls = Counter((e["per"], e["cls"]) for e in keep)
    coverage = {"feed_counts": ecount, "dropped": dict(drop), "kept": len(keep), "design_events": len(des), "holdout_events": len(hol),
                "design_first_filing": min(e["filing_date"] for e in des), "design_last_filing": max(e["filing_date"] for e in des),
                "holdout_first_filing": min(e["filing_date"] for e in hol), "holdout_last_filing": max(e["filing_date"] for e in hol),
                "design_reaction_days": [dates[D0], dates[D1]], "holdout_reaction_days": [dates[H0], dates[H1]],
                "by_timing": {f"{a}|{b}": n for (a, b), n in sorted(by_cls.items())}, "by_quarter": cov,
                "newly_liquid_share_pct": r4(100 * drop["newly liquid (liquid age under 20)"] / max(1, drop["newly liquid (liquid age under 20)"] + len(keep)))}

    # ---- drift map (design): controls per evening and horizon
    def ctrl_means():
        mk = np.full((T, len(HORIZONS)), np.nan); dec = np.full((T, len(HORIZONS), 10), np.nan); DEC = np.full((T, N), -1)
        for k in range(D0, min(T, H1 + 1)):
            m = SEAS[k] & np.isfinite(ADR[k]) & np.isfinite(P.AC[k])
            if m.sum() < 50: continue
            qs = np.quantile(ADR[k][m], np.linspace(0, 1, 11)[1:-1]); d_ = np.searchsorted(qs, ADR[k], side="right"); DEC[k] = np.where(m, d_, -1)
            for hi, h in enumerate(HORIZONS):
                if k + h > T - 1: continue
                mv = P.AC[k + h] / P.AC[k] - 1; ok = m & np.isfinite(mv); mk[k, hi] = np.mean(mv[ok])
                for dd in range(10):
                    o2 = ok & (d_ == dd)
                    if o2.sum() >= 5: dec[k, hi, dd] = np.mean(mv[o2])
        return mk, dec, DEC
    MK, DECM, DEC = ctrl_means()
    print(f"controls done ({time.time()-t0:.0f}s)")

    def drift_rows(es):
        out = []
        for e in es:
            k, j = e["k"], e["j"]; row = {"g": R.bucket(e["gap"], R.GAP_EDGES), "c": R.cir_third(e["cir"]), "v": R.bucket(e["vx"], R.VOL_EDGES), "k": k}
            for hi, h in enumerate(HORIZONS):
                if k + h > T - 1 or not np.isfinite(P.AC[k + h, j]): row[h] = (np.nan, np.nan, np.nan); continue
                mv = P.AC[k + h, j] / P.AC[k, j] - 1; dd = DEC[k, j]
                row[h] = (mv * 100, (mv - MK[k, hi]) * 100, (mv - DECM[k, hi, dd]) * 100 if dd >= 0 else np.nan)
            out.append(row)
        return out

    def cellstat(rows, h, k0=None, D=None):
        """count, mean, median, excess over (i) and (ii) with 90% ranges (audit 16 Nov: the trade cells' 10-session block bootstrap, events
        carried by their reaction day; k0 / D = the session calendar of the rows' period, design by default)"""
        k0 = D0 if k0 is None else k0; D = (D1 - D0 + 1) if D is None else D
        x = np.array([r[h] for r in rows]) if rows else np.zeros((0, 3))
        if x.size == 0: return {"n": 0}
        ok = np.isfinite(x[:, 0]); n = int(ok.sum())
        d = {"n": n, "too_few": n < 30}
        if n:
            d.update(mean=r4(np.mean(x[ok, 0])), median=r4(np.median(x[ok, 0])), ex_market=r4(np.nanmean(x[ok, 1])), ex_samevol=r4(np.nanmean(x[ok, 2])),
                     up_share=r4(100 * np.mean(x[ok, 0] > 0)))
            kk = np.array([r["k"] for r in rows])[ok] - k0
            for nm, col in (("ex_market", 1), ("ex_samevol", 2)):
                b = R.boot_trades(x[ok, col], kk, D)
                d[f"{nm}_range"] = [b["lo"], b["hi"]] if b and b.get("lo") is not None else None
        return d

    DR = drift_rows(des)
    drift = {"cells": [], "margins": {}}
    for g in range(6):
        for c in range(3):
            for v in range(3):
                rs_ = [r for r in DR if r["g"] == g and r["c"] == c and r["v"] == v]
                drift["cells"].append({"gap": R.GAP_LABELS[g], "close": R.CIR_LABELS[c], "volume": R.VOL_LABELS[v], **{f"h{h}": cellstat(rs_, h) for h in HORIZONS}})
    for name, key, labels in (("gap", "g", R.GAP_LABELS), ("close", "c", R.CIR_LABELS), ("volume", "v", R.VOL_LABELS)):
        drift["margins"][name] = [{"bucket": labels[b], **{f"h{h}": cellstat([r for r in DR if r[key] == b], h) for h in HORIZONS}} for b in range(len(labels))]
    drift["all"] = {f"h{h}": cellstat(DR, h) for h in HORIZONS}
    drift["gap_x_close"] = [{"gap": R.GAP_LABELS[g], "close": R.CIR_LABELS[c], **{f"h{h}": cellstat([r for r in DR if r["g"] == g and r["c"] == c], h) for h in (5, 20, 60)}}
                            for g in range(6) for c in range(3)]
    DRH = drift_rows(hol)
    drift["holdout_all"] = {f"h{h}": cellstat(DRH, h, H0, H1 - H0 + 1) for h in HORIZONS}
    drift["holdout_gap"] = [{"bucket": R.GAP_LABELS[b], **{f"h{h}": cellstat([r for r in DRH if r["g"] == b], h, H0, H1 - H0 + 1) for h in (5, 20)}} for b in range(6)]

    # ---- growth (earningspulse rows)
    from scipy.stats import spearmanr
    epi = defaultdict(list)
    for line in open(FEED, encoding="utf-8"):
        r = json.loads(line)
        if r.get("source") == "earningspulse" and (r.get("revenue_yoy") is not None or r.get("eps_yoy") is not None):
            epi[r["symbol"]].append((r["filing_day"], r.get("revenue_yoy"), r.get("eps_yoy")))
    def match(e):
        best = None
        for fd, rv, ep in epi.get(e["sym"], []):
            dd = abs((datetime.fromisoformat(fd) - datetime.fromisoformat(e["filing_date"])).days)
            if dd <= 3 and (best is None or dd < best[0]): best = (dd, rv, ep)
        return best
    growth = {}
    for perlab, es, drs in (("design", des, DR), ("all", keep, DR + DRH)):
        mt = [(e, match(e), dr) for e, dr in zip(es, drs)]; mt = [x for x in mt if x[1] is not None]
        g = {"matched": len(mt)}
        for gi, gname in ((1, "revenue_yoy"), (2, "eps_yoy")):
            xs = [(m[1][gi], m[0], m[2]) for m in mt if m[1][gi] is not None and np.isfinite(m[1][gi])]
            if len(xs) < 30: g[gname] = {"n": len(xs), "too_few": True}; continue
            vals = np.array([x[0] for x in xs], float); cuts = np.quantile(vals, [1 / 3, 2 / 3]); terc = np.searchsorted(cuts, vals, side="right")
            gg = {"n": len(xs), "tercile_cuts": [r4(c) for c in cuts], "terciles": []}
            for tt in range(3):
                rows = [x[2] for x, tc in zip(xs, terc) if tc == tt]
                gg["terciles"].append({"tercile": ["low", "middle", "high"][tt], **{f"h{h}": cellstat(rows, h, D0, H1 - D0 + 1) for h in (5, 20, 60)}})
            gp = np.array([x[1]["gap"] for x in xs]); rt = np.array([x[1]["ret"] for x in xs])
            okg = np.isfinite(gp); okr = np.isfinite(rt)
            gg["spearman_gap"] = r4(spearmanr(vals[okg], gp[okg]).statistic); gg["spearman_day_return"] = r4(spearmanr(vals[okr], rt[okr]).statistic)
            g[gname] = gg
        growth[perlab] = g

    # ---- path after the strongest reactions (design)
    sp = [e for e in des if np.isfinite(e["gap"]) and e["gap"] >= 0.06 and R.cir_third(e["cir"]) == 2 and np.isfinite(e["vx"]) and e["vx"] >= 3]
    keepg = fade = 0; pulls = []; br5 = br20 = n5 = n20 = 0
    for e in sp:
        k, j = e["k"], e["j"]
        if k + 20 <= T - 1 and np.isfinite(P.AC[k + 20, j]):
            n20 += 1; keepg += P.AC[k + 20, j] > P.AC[k, j]; fade += P.AC[k + 20, j] <= P.AC[k, j]
            hw = P.AH[k + 1:k + 21, j]
            if np.isfinite(hw).any():
                b = int(np.nanargmax(hw)); lw = np.nanmin(P.AL[k + 1:k + 2 + b, j]); pulls.append((lw / P.AC[k, j] - 1) * 100)
            br20 += np.nanmin(P.AL[k + 1:k + 21, j]) < e["lowk"]
        if k + 5 <= T - 1:
            n5 += 1; br5 += np.nanmin(P.AL[k + 1:k + 6, j]) < e["lowk"]
    path = {"events": len(sp), "with_20_sessions": n20, "keeps_going_pct": r4(100 * keepg / max(1, n20)), "fades_pct": r4(100 * fade / max(1, n20)),
            "worst_pullback_before_best_median_pct": r4(np.median(pulls)) if pulls else None, "worst_pullback_before_best_p25_pct": r4(np.percentile(pulls, 25)) if pulls else None,
            "low_broken_5_pct": r4(100 * br5 / max(1, n5)), "low_broken_20_pct": r4(100 * br20 / max(1, n20))}
    # ---- NOT REGISTERED (audit 16 Nov, descriptive context; no rule, cell or verdict uses it): ranges of the path shares, the same big
    # day without results, and the market-hours filings the registration excludes
    ind = defaultdict(list)
    for e in sp:
        k, j = e["k"], e["j"]
        if k + 20 <= T - 1 and np.isfinite(P.AC[k + 20, j]):
            ind["keeps_going_pct"].append((100.0 * (P.AC[k + 20, j] > P.AC[k, j]), k - D0))
            ind["low_broken_20_pct"].append((100.0 * (np.nanmin(P.AL[k + 1:k + 21, j]) < e["lowk"]), k - D0))
        if k + 5 <= T - 1: ind["low_broken_5_pct"].append((100.0 * (np.nanmin(P.AL[k + 1:k + 6, j]) < e["lowk"]), k - D0))
    for nm, v in ind.items():
        b = R.boot_trades([a for a, _ in v], [d_ for _, d_ in v], D1 - D0 + 1); path[f"{nm}_range"] = [b["lo"], b["hi"]]
    big = []
    for k in range(D0, D1 + 1):
        m = SEAS[k - 1] & np.isfinite(GAP[k]) & (GAP[k] >= 0.06) & (GAP[k] < 0.10) & np.isfinite(CIR[k]) & (CIR[k] >= 2 / 3)
        for j in np.where(m)[0]:
            fs = allf.get(j)
            if fs is not None and np.any((fs >= k - 5) & (fs <= k)): continue
            big.append({"k": k, "j": int(j), "gap": float(GAP[k, j]), "cir": float(CIR[k, j]), "vx": float(VX[k, j])})
    BR = drift_rows(big)
    mh = []
    for e in evs:
        if e["cls"] != "during" or e["filing_date"] > DESIGN_END: continue
        d_ = int(np.searchsorted(dates, e["filing_date"])); j = e["j"]
        if d_ < 1 or not U[d_ - 1, j] or not SEAS[d_ - 1, j]: continue
        mh.append({"k": d_, "j": j, "gap": float(P.RET[d_, j]), "cir": float(CIR[d_, j]), "vx": float(VX[d_, j])})
    MR = drift_rows(mh)
    context = {"note": "NOT REGISTERED: descriptive context added at the audit (16 Nov 2026); no rule, cell or verdict uses it",
               "no_results_gap6_10_top_third": {"definition": "seasoned stock-days on the design reaction-day calendar, gap 6-10%, close in the top third, no results filing of any timing whose filing session is in k-5..k",
                                               **{f"h{h}": cellstat(BR, h) for h in (20, 60)}},
               "market_hours": {"definition": "filings 09:15:00-15:30:00 on a session (excluded by the registration), design filings; day k = the filing session; seasoned universe on the evening before; the gap bucket here is the day's return",
                                "feed_during": ecount.get("during", 0), "seasoned_design_events": len(mh), "all": {f"h{h}": cellstat(MR, h) for h in (20, 60)},
                                "dayret_6_10_top_third": {f"h{h}": cellstat([r for r in MR if r["g"] == 4 and r["c"] == 2], h) for h in (20, 60)}}}
    print(f"describe done ({time.time()-t0:.0f}s)")

    # ---- candidate rows for trades
    def res_rows(es):
        return [{"j": e["j"], "k": e["k"], "gap": e["gap"], "cir": e["cir"], "vx": e["vx"], "adr": e["adr"], "lowk": e["lowk"], "highk": e["highk"],
                 "state": e["state"], "q": e["q"], "sym": e["sym"], "per": e["per"]} for e in es]
    fs_map = allf
    def nonres_rows(filt, k0, k1, per):
        out = []; last = {}
        for k in range(k0, k1 + 1):
            m = SEAS[k - 1] & np.isfinite(GAP[k]) & np.isfinite(VX[k]) & (VX[k] >= 2) & (CIR[k] >= 2 / 3)
            m &= (GAP[k] >= 0.04) if filt == "STRONG" else ((GAP[k] >= 0) & (GAP[k] < 0.04))
            for j in np.where(m)[0]:
                fs = fs_map.get(j)
                if fs is not None and np.any((fs >= k - 5) & (fs <= k)): continue
                if j in last and k - last[j] <= 20: continue
                last[j] = k
                out.append({"j": int(j), "k": k, "gap": float(GAP[k, j]), "cir": float(CIR[k, j]), "vx": float(VX[k, j]), "adr": float(ADR[k - 1, j]),
                            "lowk": float(P.AL[k, j]), "highk": float(P.AH[k, j]), "state": STATE[k], "q": quarter_of(dates[k]), "sym": P.syms[j], "per": per})
        return out

    def make_trades(rows, entry, filt):
        """entry for each candidate row; returns list of dict trades and a Counter of not-filled reasons"""
        trades = []; why = Counter(); nev = 0
        for r in rows:
            if filt == "STRONG" and not R.strong(r["gap"], r["cir"], r["vx"]): continue
            if filt == "QUIET" and not R.quiet(r["gap"], r["cir"], r["vx"]): continue
            nev += 1; j, k = r["j"], r["k"]
            if entry in ("E-A", "E-C"): stop = r["lowk"]; x = R.next_open(P, j, k, stop)
            elif entry == "E-B": stop = r["lowk"]; x = R.buy_stop(P, j, k, r["highk"], stop)
            else:
                y = R.pullback(P, j, k, r["adr"], r["lowk"])
                if isinstance(y, str): why[y] += 1; continue
                x, stop, _ = y
            if isinstance(x, str): why[x] += 1; continue
            e_, px, ib = x
            trades.append({**r, "e": e_, "entry": px, "stop": stop, "intrabar": ib, "risk_pct": (px - stop) / px * 100,
                           "rank": (-np.nan_to_num(RS[e_ - 1, j], nan=-1), -np.nan_to_num(TO20[e_ - 1, j], nan=-1))})
        return trades, why, nev

    def apply_exits(trades, rule):
        if not trades: return []
        hz = R.EXITS[rule]
        js = [t["j"] for t in trades]; es = [t["e"] for t in trades]
        pth = R.gather(P, js, es, hz)
        ex = R.run_exits(pth, [t["entry"] for t in trades], [t["stop"] for t in trades], [t["adr"] for t in trades], rule, [t["intrabar"] for t in trades])
        nr, npc = R.net([t["entry"] for t in trades], [t["stop"] for t in trades], ex["gross_r"], ex["gross_pct"])
        out = []
        for i, t in enumerate(trades):
            exi = {k_: ex[k_][i] for k_ in ex}
            out.append({**t, "net_r": float(nr[i]), "net_pct": float(npc[i]), "gross_pct": float(ex["gross_pct"][i]), "x": t["e"] + int(exi["exit_bar"]),
                        "open": bool(exi["open"]), "sales": R.sales_of(t["e"], exi)})
        return out

    bench_cache = {}
    def bench(e, x):
        if (e, x) not in bench_cache:
            m = SEAS[e - 1]; mv = P.AC[x] / P.AO[e] - 1; ok = m & np.isfinite(mv)
            bench_cache[(e, x)] = float(np.mean(mv[ok]) * 100) if ok.any() else np.nan
        return bench_cache[(e, x)]

    FILT = {"E-A": "STRONG", "E-B": "STRONG", "E-C": "QUIET", "E-D": "STRONG"}
    sets = {}
    for per, es, k0, k1 in (("design", des, D0, D1), ("holdout", hol, H0, H1)):
        rr = res_rows(es)
        nonres = {"STRONG": nonres_rows("STRONG", k0, k1, per), "QUIET": nonres_rows("QUIET", k0, k1, per)}
        for en in ENTRIES:
            for kind, rows, filt in (("cell", rr, FILT[en]), ("ctrl_a", rr, None), ("ctrl_b", nonres[FILT[en]], FILT[en])):
                tr, why, nev = make_trades(rows, en, filt)
                for rule in R.EXITS:
                    tt = apply_exits(tr, rule)
                    if kind == "cell":
                        for t in tt: t["bench"] = bench(t["e"], t["x"])
                    sets[(per, en, rule, kind)] = {"trades": tt, "why": dict(why), "events": nev}
        print(f"{per} trades done ({time.time()-t0:.0f}s)")

    # ---- summaries
    IDX = {}
    def summarize(per, en, rule, k0, k1):
        D = k1 - k0 + 1
        if per not in IDX: IDX[per] = R.block_idx(D)
        idx = IDX[per]
        cs = sets[(per, en, rule, "cell")]; tt = cs["trades"]
        d = lambda ts: [t["k"] - k0 for t in ts]
        out = {"entry": en, "exit": rule, "events": cs["events"], "fills": len(tt), "not_filled": cs["why"]}
        if not tt: return out
        nr = np.array([t["net_r"] for t in tt]); npc = np.array([t["net_pct"] for t in tt]); days = d(tt)
        win = nr > 0
        out.update(median_risk_pct=r4(np.median([t["risk_pct"] for t in tt])), win_rate_pct=r4(100 * win.mean()),
                   avg_win_pct=r4(npc[win].mean()) if win.any() else None, avg_loss_pct=r4(npc[~win].mean()) if (~win).any() else None,
                   avg_win_r=r4(nr[win].mean()) if win.any() else None, avg_loss_r=r4(nr[~win].mean()) if (~win).any() else None,
                   net_r=R.boot_trades(nr, days, D, idx), net_pct=R.boot_trades(npc, days, D, idx), open_trades=int(sum(t["open"] for t in tt)))
        pdm = defaultdict(list)
        for t in tt: pdm[t["k"]].append(t["net_r"])
        out["per_day_net_r"] = A.boot([np.mean(pdm[k]) for k in sorted(pdm)])
        for cname in ("ctrl_a", "ctrl_b"):
            ct = sets[(per, en, rule, cname)]["trades"]
            out[f"{cname}_n"] = len(ct); out[f"{cname}_events"] = sets[(per, en, rule, cname)]["events"]
            if ct:
                out[f"{cname}_net_r"] = R.boot_trades([t["net_r"] for t in ct], d(ct), D, idx)
                out[f"excess_{cname}_r"] = R.boot_diff(nr, days, [t["net_r"] for t in ct], d(ct), D, idx)
                out[f"excess_{cname}_pct"] = R.boot_diff(npc, days, [t["net_pct"] for t in ct], d(ct), D, idx)
        cb = sets[(per, en, rule, "ctrl_b")]["trades"]
        if cb:      # NOT REGISTERED: post-hoc diagnostic of control (b)'s clustering (busiest 11-session window of its reaction days)
            ks = np.array([t["k"] for t in cb]); w0 = max(range(k0, k1 + 1), key=lambda s_: int(((ks >= s_) & (ks <= s_ + 10)).sum()))
            inw = (ks >= w0) & (ks <= w0 + 10); cr = np.array([t["net_r"] for t in cb])
            out["ctrl_b_cluster_posthoc"] = {"window": [dates[w0], dates[min(w0 + 10, T - 1)]], "ctrl_b_in_window": int(inw.sum()), "ctrl_b_n": len(cb),
                                             "ctrl_b_net_r_outside": r4(cr[~inw].mean()) if (~inw).any() else None, "ctrl_b_median_r": r4(np.median(cr)),
                                             "cell_in_window": int(sum(w0 <= t["k"] <= w0 + 10 for t in tt)), "cell_median_r": r4(np.median(nr))}
        exc = np.array([t["gross_pct"] - t["bench"] for t in tt])
        out["excess_ctrl_c_pct"] = R.boot_trades(exc, days, D, idx)
        byq = defaultdict(list)
        for t in tt: byq[t["q"]].append(t)
        out["by_quarter"] = {q: {"n": len(v), "net_r": r4(np.mean([t["net_r"] for t in v])), "net_pct": r4(np.mean([t["net_pct"] for t in v])),
                                 "over5r": sum(t["net_r"] > 5 for t in v)} for q, v in sorted(byq.items())}
        bys = defaultdict(list)
        for t in tt: bys[t["state"]].append(t)
        out["by_state"] = {s: {"n": len(v), "net_r": r4(np.mean([t["net_r"] for t in v])), "net_pct": r4(np.mean([t["net_pct"] for t in v]))} for s, v in sorted(bys.items())}
        mdk = np.median([t["k"] for t in tt])
        out["halves"] = {h: {"n": len(v), "net_r": r4(np.mean([t["net_r"] for t in v])) if v else None} for h, v in
                         (("early", [t for t in tt if t["k"] <= mdk]), ("late", [t for t in tt if t["k"] > mdk]))}
        big = nr > 5
        out["tail"] = {"over5r_share_pct": r4(100 * big.mean()), "over5r_n": int(big.sum()), "trades_per_over5r": r4(len(tt) / big.sum()) if big.any() else None,
                       "quarters_with_over5r": sum(v["over5r"] > 0 for v in out["by_quarter"].values()), "quarters": len(byq),
                       "best_r": r4(nr.max()), "top5_share_of_total_r_pct": r4(100 * np.sort(nr)[-5:].sum() / nr.sum()) if nr.sum() > 0 else None}
        drop_ids = set()
        for q, v in byq.items():
            per_s = defaultdict(float)
            for t in v: per_s[t["sym"]] += t["net_r"]
            bs = max(per_s, key=per_s.get); drop_ids |= {id(t) for t in v if t["sym"] == bs}
        rest = [t for t in tt if id(t) not in drop_ids]
        out["jackknife_best_stock_per_quarter"] = {"removed_trades": len(tt) - len(rest), "net_r": r4(np.mean([t["net_r"] for t in rest])) if rest else None,
                                                   "net_pct": r4(np.mean([t["net_pct"] for t in rest])) if rest else None}
        out["ign_overlap_pct"] = r4(100 * np.mean([(P.RET[t["k"], t["j"]] >= 0.05) and (t["vx"] >= 2) and (t["cir"] >= 0.7) for t in tt]))
        return out

    cells = {}
    for per, k0, k1 in (("design", D0, D1), ("holdout", H0, H1)):
        cells[per] = [summarize(per, en, rule, k0, k1) for en in ENTRIES for rule in R.EXITS]
    ps = [c["net_r"]["p"] if c.get("net_r") and c["net_r"].get("p") is not None else 1.0 for c in cells["design"]]
    qs = R.bh(ps)
    for c, q in zip(cells["design"], qs): c["fdr_q"] = r4(q)
    # support rule
    for c, h in zip(cells["design"], cells["holdout"]):
        fail = []
        nr = c.get("net_r") or {}
        if not (nr.get("lo") is not None and nr["lo"] > 0): fail.append("own net R range not above zero")
        for cn in ("ctrl_a", "ctrl_b"):
            ex = c.get(f"excess_{cn}_r")
            if not (ex and ex["lo"] > 0): fail.append(f"does not beat control ({cn[-1]}) with a range above zero")
        jk = c.get("jackknife_best_stock_per_quarter", {}).get("net_r")
        if not (jk is not None and jk > 0): fail.append("not positive without the best stock per quarter")
        if c["fills"] < 60: fail.append("under 60 fills")
        if not (c.get("fdr_q") is not None and c["fdr_q"] <= 0.10): fail.append("does not survive FDR")
        c["support_failed"] = fail; c["candidate"] = not fail
        hn = h.get("net_r") or {}
        if c["candidate"]:
            c["holdout_verdict"] = ("too few to confirm" if h["fills"] < 20 else "confirmed on the holdout" if hn.get("mean", -1) > 0 else "not confirmed on the holdout")
        else:
            c["holdout_verdict"] = "not a candidate on the design period"
    rank = sorted(range(12), key=lambda i: (-(cells["design"][i].get("net_r") or {}).get("lo", -1e9) if (cells["design"][i].get("net_r") or {}).get("lo") is not None else 1e9,
                                            -((cells["design"][i].get("net_r") or {}).get("mean") or -1e9)))
    best2 = [(cells["design"][i]["entry"], cells["design"][i]["exit"]) for i in rank[:2]]
    print(f"summaries done; best two {best2} ({time.time()-t0:.0f}s)")

    # ---- account
    def ew_hold(s, e_):
        eq = 1.0; pk = 1.0; dd = 0.0
        for u in range(s + 1, e_ + 1):
            m = SEAS[u - 1] & np.isfinite(P.AC[u]) & np.isfinite(P.AC[u - 1])
            eq *= 1 + np.mean(P.AC[u][m] / P.AC[u - 1][m] - 1); pk = max(pk, eq); dd = max(dd, (pk - eq) / pk)
        return {"ret_pct": r4((eq - 1) * 100), "max_dd_pct": r4(dd * 100)}

    rng = np.random.default_rng(23)
    FILLOK = np.isfinite(P.AO) & np.isfinite(P.AC) & (P.AH != P.AL)
    def random_trades(trades, rule):
        js = []; keep_t = []
        for t in trades:
            e_ = t["e"]; cand = np.where(SEAS[e_ - 1] & FILLOK[e_] & np.isfinite(ADR[e_ - 1]))[0]
            if cand.size == 0: continue
            js.append(int(rng.choice(cand))); keep_t.append(t)
        if not keep_t: return []
        es = [t["e"] for t in keep_t]; entry = np.array([P.AO[e_, j] for e_, j in zip(es, js)]); stop = entry * (1 - np.array([t["risk_pct"] for t in keep_t]) / 100)
        adr = np.array([ADR[e_ - 1, j] for e_, j in zip(es, js)])
        ex = R.run_exits(R.gather(P, js, es, R.EXITS[rule]), entry, stop, adr, rule)
        return [{"e": e_, "entry": float(entry[i]), "stop": float(stop[i]), "j": js[i], "rank": keep_t[i]["rank"],
                 "sales": R.sales_of(e_, {k_: ex[k_][i] for k_ in ex})} for i, e_ in enumerate(es)]

    def months_of(s, e_):
        return sorted({dates[u][:7] for u in range(s, e_ + 1)})

    acct = {}
    for per, k0, k1 in (("design", D0, D1), ("holdout", H0, H1)):
        acct[per] = []
        for (en, rule) in best2 + [("control (a)", best2[0][1]), ("control (a)", best2[1][1])] if best2[0][1] != best2[1][1] else best2 + [("control (a)", best2[0][1])]:
            if en == "control (a)":
                base_en = best2[0][0] if rule == best2[0][1] else best2[1][0]
                tt = sets[(per, base_en, rule, "ctrl_a")]["trades"]; label = f"control (a) for {base_en} / {rule}"
            else:
                tt = sets[(per, en, rule, "cell")]["trades"]; label = f"{en} / {rule}"
            if not tt: acct[per].append({"label": label, "trades": 0}); continue
            end = max(max(s[0] for s in t["sales"]) for t in tt); end = min(end, T - 1)
            mons = sorted({dates[t["k"]][:7] for t in tt})[:10]
            starts = [min(u for u in range(k0, T) if dates[u][:7] == m) for m in mons]
            res = {"label": label, "pool_trades": len(tt), "start_dates": [dates[s] for s in starts], "end_date": dates[end], "by_risk": {}}
            for risk in (0.005, 0.01, 0.02):
                runs = []
                for s in starts:
                    a = R.account(tt, P.AC, s, end, risk=risk)
                    mons_run = months_of(s, end); em = {dates[u][:7] for u in a["entry_sessions"]}
                    runs.append({"start": dates[s], "ret_pct": a["ret_pct"], "max_dd_pct": a["max_dd_pct"], "trades": a["trades"], "skipped_no_slot": a["skipped_no_slot"],
                                 "months": len(mons_run), "trades_per_month": r4(a["trades"] / len(mons_run)), "idle_months": [m for m in mons_run if m not in em],
                                 "hold_every_stock": ew_hold(s, end)})
                rets = [x["ret_pct"] for x in runs]
                res["by_risk"][f"{risk*100:g}%"] = {"runs": runs, "worst": min(rets), "median": r4(np.median(rets)), "best": max(rets),
                                                     "max_dd_worst": max(x["max_dd_pct"] for x in runs)}
            # random picks (1% risk, first start)
            s = starts[0]; real = res["by_risk"]["1%"]["runs"][0]["ret_pct"]; rr_ = []
            for _ in range(N_RANDOM):
                rt = random_trades(tt, rule)
                rr_.append(R.account(rt, P.AC, s, end, risk=0.01)["ret_pct"])
            rr_ = np.array(rr_)
            res["random_picks_1pct_first_start"] = {"runs": N_RANDOM, "median": r4(np.median(rr_)), "p5": r4(np.percentile(rr_, 5)), "p95": r4(np.percentile(rr_, 95)),
                                                    "real": real, "real_percentile": r4(100 * np.mean(rr_ < real))}
            acct[per].append(res)
            print(f"account {per} {label} ({time.time()-t0:.0f}s)")

    # ---- existing tools and the next season
    ep = json.loads((ROOT / "web" / "public" / "data" / "ep.json").read_text(encoding="utf-8"))
    ep_rows = [r for r in ep.get("study", {}).get("rows", []) if r.get("dim", "").startswith("News")]
    existing = {"ep_ladder_all": ep.get("study", {}).get("all"), "ep_ladder_news_rows": ep_rows,
                "ep_note": "ep.json study: price-pattern EP days (results not required), next-day entries, % moves without cost or control"}
    season = {}
    for yr in ("2025", "2026"):
        fd = sorted(e["filing_date"] for e in keep if e["filing_date"][:7] in (f"{yr}-01", f"{yr}-02", f"{yr}-03"))
        if fd: season[f"Jan-Mar {yr}"] = {"p10": fd[int(0.1 * len(fd))], "median": fd[len(fd) // 2], "p90": fd[int(0.9 * len(fd)) - 1], "events": len(fd)}

    out = {"schema": "edge-results-reaction.v1", "attribution_id": "attr-satmaps-cloud-edge-hunt-b-20261116-115", "status": "EXPLORATORY",
           "registration": {"file": str(PREREG.relative_to(ROOT)), "md5": md5, "mtime": datetime.fromtimestamp(PREREG.stat().st_mtime).isoformat(timespec="seconds"),
                            "run_started": started},
           "store": {"first": dates[0], "last": dates[-1], "sessions": T, "stocks": N},
           "coverage": coverage, "drift": drift, "growth": growth, "path_strong": path,
           "cells": cells, "registered_ranking": [f"{cells['design'][i]['entry']} / {cells['design'][i]['exit']}" for i in rank], "best_two": [f"{a} / {b}" for a, b in best2],
           "account": acct, "existing_tools": existing, "next_season_history": season, "not_registered_context": context,
           "audit_correction": {"date": "2026-11-16", "found_by": "the independent audit (attr-satmaps-cloud-edge-hunt-b-audit-20261116-116), after the holdout had been read",
                                "wrong": "a gap of exactly zero was stored as -2e-16 (the previous close rebuilt from the file return), so it fell in the -3..0% bucket instead of 0..3% and outside the QUIET filter (0 <= gap < 4%)",
                                "stock_days_affected": 7481, "fix": "results_reaction_core.reaction_arrays rounds the gap to 10 decimals; the rules themselves were not altered",
                                "changed": {"e_c_design_fills": [206, 210], "e_c_holdout_fills": [90, 92], "e_c_control_b_trades": [4196, 4238],
                                            "drift_rows": {"-3..0%": [762, 756], "0..3%": [984, 990]}},
                                "unchanged": "E-A, E-B and E-D cells, every headline number, the support verdicts (0 of 12) and the account",
                                "original_json_md5": "30f26da5126d9f1eda7e16b87713a5fc", "original_runs_started": ["2026-11-16T16:17", "2026-11-16T16:24:26"]},
           "runtime_s": round(time.time() - t0)}
    OUT.write_text(json.dumps(out, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    print(f"wrote {OUT} ({time.time()-t0:.0f}s)")


# ==================================================================== report (from the JSON alone)
def f1(x, unit="", plus=False):
    if x is None: return "n/a"
    s = f"{x:+.2f}" if plus else f"{x:.2f}"
    return s + unit


def rng_(b, unit="", plus=True):
    if not b: return "n/a"
    if b.get("lo") is None: return f"{f1(b['mean'], unit, plus)}"
    return f"{f1(b['mean'], unit, plus)} ({f1(b['lo'], '', plus)} to {f1(b['hi'], '', plus)})"


def rgx(c, key="ex_market"):
    """excess with its 90% range from a drift cell"""
    if not c or c.get("n", 0) == 0 or c.get(key) is None: return "n/a"
    r = c.get(f"{key}_range")
    return f"{f1(c[key], '', True)}" + (f" ({f1(r[0], '', True)} to {f1(r[1], '', True)})" if r else "")


def write_report(out_path, md_path):
    J = json.loads(Path(out_path).read_text(encoding="utf-8"))
    cov = J["coverage"]; D = J["drift"]; G = J["growth"]; PS = J["path_strong"]; CD = J["cells"]["design"]; CH = J["cells"]["holdout"]
    NRC = J.get("not_registered_context", {})
    cands = [c for c in CD if c["candidate"]]
    conf = [c for c in cands if c["holdout_verdict"] == "confirmed on the holdout"]
    hmap = {(c["entry"], c["exit"]): c for c in CH}
    best = [c for c in CD if f"{c['entry']} / {c['exit']}" in J["best_two"]]
    best.sort(key=lambda c: J["best_two"].index(f"{c['entry']} / {c['exit']}"))
    g610 = D["margins"]["gap"][4]; gxc = {(x["gap"], x["close"]): x for x in D["gap_x_close"]}; g610t = gxc[("6..10%", "top third")]
    CODE = {"own net R range not above zero": "1", "does not beat control (a) with a range above zero": "2", "does not beat control (b) with a range above zero": "3",
            "not positive without the best stock per quarter": "4", "under 60 fills": "5", "does not survive FDR": "6"}
    L = []
    L.append("# Edge hunt B: trading the market's reaction to results (16 Nov 2026)\n")
    L.append(f"Attribution-ID: {J['attribution_id']}. Status: **EXPLORATORY**. Registration `{J['registration']['file']}` (md5 `{J['registration']['md5']}`), "
             f"data `design/data/edge_results_reaction.json`, code `tools/research/edge_results_reaction.py`, `web/tools/results_reaction_core.py`. Every number below is read from the JSON.\n")
    # ---- plain answer
    L.append("## The plain answer\n")
    c0 = best[0]; cb = c0.get("ctrl_b_cluster_posthoc")
    if cands:
        names = ", ".join(f"{c['entry']} {ENTRY_WORDS[c['entry']]} with {c['exit']}" for c in cands)
        L.append(f"Something here is worth paper-trading. {len(cands)} of the 12 fixed rules passed every registered test on the design period ({names}). "
                 + (f"{len(conf)} of them also made money on the later months it was never tuned on. " if conf else "None of them is yet confirmed on the later months it was never tuned on. ")
                 + "That is a candidate, not proof: forward paper trading and the local 2010 re-run decide.\n")
    else:
        L.append(f"**An edge in trading results reactions is not shown here; that is not the same as no edge.** None of the 12 fixed trade rules passed every registered test on the design period.\n")
        L.append(f"1. **The reaction carries information.** Results that the market greeted with a 6-10% gap kept beating the average stock: {rgx(g610['h20'])} points over 20 sessions "
                 f"and {rgx(g610['h60'])} over 60, but on only {g610['h20']['n']} events in one 15-month window. With a close in the top third: {rgx(g610t['h20'])} ({g610t['h20']['n']} events).")
        L.append(f"2. **As traded, it was small.** With the stop at the reaction day's low, the best rule ({c0['entry']}, {ENTRY_WORDS[c0['entry']]}, with {c0['exit']}) made "
                 f"{rng_(c0['net_r'], 'R')} a trade after costs: the range includes zero. It failed conditions {','.join(CODE.get(x, x) for x in c0['support_failed'])} of the rules section.")
        L.append(f"3. **The results label was not what made the money here.** The same big day without results (control b) did better in this window: "
                 f"{f1((c0.get('ctrl_b_net_r') or {}).get('mean'), 'R', True)} a trade against the rule's {f1(c0['net_r']['mean'], 'R', True)} (difference {rng_(c0.get('excess_ctrl_b_r'), 'R')})."
                 + (f" Not registered: {cb['ctrl_b_in_window']} of its {cb['ctrl_b_n']} trades fall in one rebound ({cb['window'][0]} to {cb['window'][1]}); outside it control (b) made {f1(cb['ctrl_b_net_r_outside'], 'R', True)}, about the same as the rule." if cb else ""))
        L.append("4. **Nothing is confirmed.** What would settle it: more history (2010 onward) and the results' content (sales, operating profit and net profit growth), both on the local machine, plus forward paper through the next results season (mid-Jan to mid-Feb 2027).\n")
    # ---- beginner points
    L.append("## What a beginner needs to know\n")
    ea = [c for c in CD if c["entry"] == "E-A"]; hz20 = D["all"]["h20"]
    pts = [f"**The idea.** Results filed outside market hours are judged at the next open (gap, close in the day's range, volume). **How often:** {cov['design_events']:,} results events in seasoned liquid stocks on the design period (filings {cov['design_first_filing']} to {cov['design_last_filing']}), "
           f"{ea[0]['events']} of them strong (gap 4%+, close in the top third, volume 2x+). They come in seasons (mid-Jan to mid-Feb, mid-Apr to May, mid-Jul to mid-Aug, mid-Oct to mid-Nov).",
           f"**The average results day** moved {rgx(hz20)} points against the same-day average stock over 20 sessions ({hz20['n']:,} events)."]
    for c in best[:1]:
        pts.append(f"**{c['entry']} with {c['exit']}** ({ENTRY_WORDS[c['entry']]}; {EXIT_WORDS[c['exit']]}): {c['fills']} trades, {f1(c['win_rate_pct'], '%')} winners, "
                   f"average win {f1(c['avg_win_pct'], '%', True)}, loss {f1(c['avg_loss_pct'], '%', True)}; net {rng_(c['net_r'], 'R')} a trade after costs.")
    pts.append(f"**How it loses.** Median risk {f1(c0['median_risk_pct'], '%')} of the price; losers average {f1(c0['avg_loss_r'], 'R', True)}; one trade in {f1(c0['tail']['trades_per_over5r'])} went above +5R; long losing runs are normal.")
    h0 = hmap[(c0["entry"], c0["exit"])]
    pts.append(f"**Later months, never tuned on** (filings {cov['holdout_first_filing']} to {cov['holdout_last_filing']}): {h0['fills']} trades, net {rng_(h0.get('net_r'), 'R')} a trade, {h0.get('open_trades', 0)} still open.")
    if J["account"]["design"]:
        ac = J["account"]["design"][0]["by_risk"]["1%"]; rp = J["account"]["design"][0]["random_picks_1pct_first_start"]
        pts.append(f"**On Rs 1.5 lakh at 1% risk** ({J['account']['design'][0]['label']}, design period, {len(ac['runs'])} start dates): median {f1(ac['median'], '%', True)} (worst {f1(ac['worst'], '%', True)}), worst drawdown {f1(ac['max_dd_worst'], '%')}. "
                   f"Holding every seasoned stock made {f1(ac['runs'][0]['hold_every_stock']['ret_pct'], '%', True)} over the same dates; the recipe on random stocks, median {f1(rp['median'], '%', True)}.")
    for i, p in enumerate(pts, 1): L.append(f"{i}. {p}")
    L.append("")
    # ---- coverage
    L.append("## Coverage (measured before any outcome)\n")
    L.append(f"Feed rows {cov['feed_counts']['rows']:,}; during market hours {cov['feed_counts'].get('during', 0):,} (excluded). Kept (out-of-hours, seasoned liquid): {cov['kept']:,} "
             f"(design {cov['design_events']:,}, holdout {cov['holdout_events']:,}). Dropped: " + "; ".join(f"{k} {v:,}" for k, v in cov["dropped"].items()) + f" ({f1(cov['newly_liquid_share_pct'], '%')}). "
             f"2025Q2 is partial (the liquid list starts in March 2025). {cov['feed_counts'].get('special session', 0)} filings touching the 8 Nov special session are excluded.\n")
    bq = cov["by_quarter"]; shares = [v["share_with_event_pct"] for v in bq.values()]
    L.append(f"Per quarter, {min(shares):.2f}% to {max(shares):.2f}% of seasoned stocks had an event (table in the JSON).")
    ac_ = J.get("audit_correction")
    if ac_:
        import hashlib
        ch = ac_["changed"]; dr = ch["drift_rows"]
        L.append(f"\n**Correction ({ac_['date']}).** Found by {ac_['found_by']}: {ac_['wrong']} ({ac_['stock_days_affected']:,} stock-days). "
                 f"Changed: E-C fills {ch['e_c_design_fills'][0]} to {ch['e_c_design_fills'][1]} (holdout {ch['e_c_holdout_fills'][0]} to {ch['e_c_holdout_fills'][1]}), its control (b) {ch['e_c_control_b_trades'][0]:,} to {ch['e_c_control_b_trades'][1]:,} trades, "
                 + ", ".join(f"drift row {k} {a:,} to {b:,} events" for k, (a, b) in dr.items()) + f". Not changed: {ac_['unchanged']}. Fix: {ac_['fix']}. "
                 f"Original JSON md5 `{ac_['original_json_md5']}` (runs started `{'`, `'.join(ac_['original_runs_started'])}`); this JSON md5 `{hashlib.md5(Path(out_path).read_bytes()).hexdigest()}` (run started `{J['registration']['run_started']}`).")
    L.append("")
    # ---- drift map
    L.append("## The drift map (design period; move from the reaction day's close)\n")
    L.append("Excess = points over the same-day average seasoned stock (90% range, 10-session block bootstrap); last column over same-volatility stocks. Under 30 events = too few.\n")
    L.append("| Reaction | n | 20 sessions | 60 sessions | 20, same-volatility |\n|---|---|---|---|---|")
    for nm in ("gap", "close", "volume"):
        for m in D["margins"][nm]:
            lab = m["bucket"] if nm == "gap" else f"{nm}: {m['bucket']}"
            L.append(f"| {lab} | {m['h20']['n']:,} | {rgx(m['h20'])} | {rgx(m['h60']) if nm == 'gap' else f1(m['h60'].get('ex_market'), '', True)} | {f1(m['h20'].get('ex_samevol'), '', True)} |")
    L.append("\nGap x close, 20-session excess (n; range for the top third):\n")
    L.append("| Gap | Bottom third | Middle | Top third |\n|---|---|---|---|")
    for g in R_GAP_LABELS():
        cs = []
        for cl in ("bottom third", "middle", "top third"):
            h = gxc[(g, cl)]["h20"]; cs.append("too few" if h["n"] < 30 else (f"{rgx(h)} ({h['n']})" if cl == "top third" else f"{f1(h.get('ex_market'), '', True)} ({h['n']})"))
        L.append(f"| {g} | " + " | ".join(cs) + " |")
    nr = NRC.get("no_results_gap6_10_top_third")
    if nr:
        L.append(f"\n*Not registered:* the same reaction without results (gap 6-10%, top third, no filing within 5 sessions; {nr['h20']['n']} stock-days) made {rgx(nr['h20'])} over 20 sessions and {rgx(nr['h60'])} over 60, against {rgx(g610t['h20'])} and {rgx(g610t['h60'])} with results.")
    gd = G["all"]
    L.append(f"\n**Reported growth** (earningspulse rows matched to {gd['matched']} events, all filed from Jun 2026, i.e. holdout period; describe only): " + "; ".join(
        f"{nm.replace('_', ' ')}: rank correlation with the gap {f1(gd[nm]['spearman_gap'], '', True)}; 20-session excess by tercile low / middle / high "
        + " / ".join(rgx(t['h20']) for t in gd[nm]["terciles"]) for nm in ("revenue_yoy", "eps_yoy") if not gd[nm].get("too_few")) + ".\n")
    rgp = lambda k: f" ({f1(PS[k + '_range'][0])}-{f1(PS[k + '_range'][1])})" if PS.get(k + "_range") else ""
    L.append(f"**After the strongest reactions** (gap 6%+, top third, 3x+ volume; {PS['events']} events): {f1(PS['keeps_going_pct'], '%')}{rgp('keeps_going_pct')} were higher 20 sessions later; "
             f"median worst pullback before the 20-session best {f1(PS['worst_pullback_before_best_median_pct'], '%', True)}; the reaction day's low broke within 5 sessions in {f1(PS['low_broken_5_pct'], '%')}{rgp('low_broken_5_pct')} and within 20 in {f1(PS['low_broken_20_pct'], '%')}{rgp('low_broken_20_pct')}.\n")
    # ---- cells
    L.append("## The 12 fixed rules\n")
    L.append("Conditions (design period): 1 own range above zero; 2 beats control (a); 3 beats control (b); 4 positive without the best stock per quarter; 5 60+ fills; 6 FDR q <= 0.10. Holdout: filings from 1 Jun 2026, frozen rules, open trades marked at the 16 Nov close. Net % and control (c): in the JSON.\n")
    L.append("| Rule | Fills | Net R a trade (90% range) | Over (a), R | Over (b), R | Without best stock/qtr | FDR q | Failed | Holdout fills (open) | Holdout net R |\n|---|---|---|---|---|---|---|---|---|---|")
    for c in CD:
        h = hmap[(c["entry"], c["exit"])]
        L.append(f"| {c['entry']} / {c['exit']} | {c['fills']} | {rng_(c.get('net_r'))} | {f1((c.get('excess_ctrl_a_r') or {}).get('mean'), '', True)} | {rng_(c.get('excess_ctrl_b_r'))} | "
                 f"{f1(c.get('jackknife_best_stock_per_quarter', {}).get('net_r'), '', True)} | {f1(c.get('fdr_q'))} | {','.join(CODE.get(x, x) for x in c['support_failed']) or 'none'} | {h['fills']} ({h.get('open_trades', 0)}) | {f1((h.get('net_r') or {}).get('mean'), '', True)} |")
    if cb:
        L.append(f"\n*Not registered, a check after the run:* control (b)'s rebound window, see the plain answer, point 3.\n")
    c = c0
    L.append(f"**{c['entry']} / {c['exit']} in detail.** By quarter (n, net R): " + "; ".join(f"{q} {v['n']}, {f1(v['net_r'], '', True)}" for q, v in c["by_quarter"].items())
             + f". Best trade {f1(c['tail']['best_r'], 'R', True)}.\n")
    # ---- account
    L.append("## The account (Rs 1,50,000; 1% risk; at most 6 open; 25% cap; 0.20% a side)\n")
    L.append("| Period | Pool | Starts | Worst | Median | Worst drawdown | Hold every stock | Random picks: median, real's percentile |\n|---|---|---|---|---|---|---|---|")
    ctl = []
    for per in ("design", "holdout"):
        for res in J["account"][per]:
            if not res.get("by_risk"): continue
            v = res["by_risk"]["1%"]
            if res["label"].startswith("control"): ctl.append(f"{per} {res['label']} {f1(v['median'], '%', True)}"); continue
            rp = res["random_picks_1pct_first_start"]
            L.append(f"| {per} | {res['label']} | {len(v['runs'])} | {f1(v['worst'], '%', True)} | {f1(v['median'], '%', True)} | {f1(v['max_dd_worst'], '%')} | {f1(v['runs'][0]['hold_every_stock']['ret_pct'], '%', True)} | "
                     f"{f1(rp['median'], '%', True)}, {f1(rp['real_percentile'])} |")
    L.append("\nControl (a) accounts, median: " + "; ".join(x.replace("control (a) for ", "") for x in ctl) + ".")
    for res in J["account"]["design"][:1]:
        r0 = res["by_risk"]["1%"]["runs"][0]
        L.append(f"\nDesign, {res['label']}, first start {r0['start']}: {r0['trades']} trades in {r0['months']} months ({f1(r0['trades_per_month'])} a month).")
    ns = J["next_season_history"]
    L.append("\n**Proposed forward-paper lane (a proposal, not built; it needs its own registration).** Results filed out of hours; stock in the liquid list; gap 6% or more, close in the top third, volume 2x+. "
             "Buy the next open; stop at the reaction day's low; exit trailing 3 usual daily moves under the highest close, or at session 20. Comparison lane: the same day without results. "
             "First read at 30 closed trades, on all trades and on seasoned stocks only: the net R range and the 20-session excess range above zero, and at least the comparison lane.")
    L.append("\n**Next results season.** Past season: " + "; ".join(f"{k}: 10% of events by {v['p10']}, half by {v['median']}, 90% by {v['p90']} ({v['events']:,} events)" for k, v in ns.items()) + ". Expect mid-Jan to mid-Feb 2027.\n")
    # ---- reconciliation and limits
    ex = J["existing_tools"]; ea_ = ex.get("ep_ladder_all") or {}
    L.append("## How this fits what the tool already has\n")
    L.append(f"- The EP ladder (`ep.json`; price-pattern EP days, no cost or control): all {ea_.get('n')} days, 20-session average {f1(ea_.get('avg20'), '%', True)}. "
             + " ".join(f"'{r['b']}' ({r['n']} days): {f1(r.get('avg20'), '%', True)}." for r in ex.get("ep_ladder_news_rows", [])))
    L.append("- No frozen file or ledger is edited; the correction above touched only the gap's rounding.\n")
    L.append("## Limits\n")
    L.append("- One 15-month window (five design seasons), looked at before; exploratory. The results' content is missing for most events; a filing the feed missed counts as a 'non-results' day in control (b).")
    mh = NRC.get("market_hours")
    if mh:
        L.append(f"- Filings during market hours were excluded by the registration. *Not registered:* {mh['seasoned_design_events']:,} seasoned design events; 20-session excess {rgx(mh['all']['h20'])}; day return 6-10% with a top-third close {rgx(mh['dayret_6_10_top_third']['h20'])} ({mh['dayret_6_10_top_third']['h20']['n']} events). Usable from the next open; a later registration can add them.")
    L.append("- Entry is the next open or later: nothing uses future prices. Stops fill at the stop (an open under it, at the open); no slippage beyond the 0.40% cost. The holdout is short; forward paper and the local 2010 re-run decide.")
    txt = "\n".join(L) + "\n"
    Path(md_path).write_text(txt, encoding="utf-8")
    print(f"wrote {md_path}: {len(txt.split())} words")


def R_GAP_LABELS():
    return ["down 3%+", "-3..0%", "0..3%", "3..6%", "6..10%", "10%+"]


if __name__ == "__main__":
    if "--report" in sys.argv:
        write_report(OUT, MD)
    else:
        run()
