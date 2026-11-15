#!/usr/bin/env python3
"""Independent audit of the first-entry check of studies 1 and 2 (16 Nov 2026). Recomputes design/data/first_entry_check_s12.json's
headline numbers with its own loops. Does NOT import first_entry_check_s12.py, study_rerun.py, asym_map.py, asym_portfolio.py,
explosion_signs.py or liquid_age.py's results for the recompute (liquid_age.py is called once, only to compare with the liquid age
computed here from raw rows). Uses the audited loader stalk_core.load_panel and score_day (as asym_audit.py / explosion_audit.py do),
asym_audit.py's own per-trade loops (walk, half3_trail, my_boot, type_of) and portfolio engine (copied here with an entry log), and
asym_core.boot / asym_core.bh only to apply study 1's tier rule with the study's own bootstrap on MY series.

Liquid age (own): evening t's liquid list = 20-session median turnover >= Rs 5 Cr, 15+ prints in 20 sessions, finite adjusted close at t
and t-62, at least 100 such names (score_day's None rule), minus fund-like ranges (median (high-low)/close over the trailing 250 rows
under 0.4%), minus the exact fund tickers in asym_map.json _meta.universe.fund_symbol_lists.rule_list, raw close >= Rs 20; t >= 62.
Age on t = evenings strictly before t in the list. Newly liquid = age < K (K = 20; 10 and 40 as sensitivity).
Usage: BHAV=<folder> python3 tools/research/first_entry_check_s12_audit.py [--out FILE]
"""
import argparse, json, sys, time, warnings
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(HERE))
from stalk_core import load_panel, score_day
import asym_core as A                       # boot / bh only (the study's own statistics, applied to my series)
from asym_audit import walk, half3_trail, my_boot, type_of, Pos
warnings.simplefilter("ignore", RuntimeWarning); np.seterr(all="ignore")
DATA = ROOT / "design" / "data"
T_FIRST, H, COST = 126, 40, 0.004
OUT = {}


def put(path, v):
    d = OUT
    for k in path[:-1]: d = d.setdefault(k, {})
    d[path[-1]] = v


def r4(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 4)


# ---------------------------------------------------------------- portfolio engine: asym_audit.run_portfolio + an entry log
def run_portfolio(P, day, lane, start_t=None, exclude=(), risk=0.01, start_eq=150000.0, entries=None, log=None):
    AO, AH, AL, AC, C = P.AO, P.AH, P.AL, P.AC, P.C
    Oc, Hc, Lc, Cc = P._cols
    T = P.T; T_LAST = T - 42
    cash = start_eq; eq_prev = start_eq; open_ = []; curve = []; trades = 0; by_sym = {}; rnets = []
    for d in range((start_t if start_t is not None else T_FIRST) + 1, T):
        t = d - 1
        if t <= T_LAST and t in day:
            D = day[t]; m = D[lane]; cand = D["js"][m]; order = cand[np.lexsort((-D["to20"][m], -D["rs"][m]))]
            held = {p.j for p in open_}; n_open = len(open_); new = 0
            heat = sum(p.rem * max(0.0, p.entry - p.cur) / p.F for p in open_)
            for j in order:
                if new >= 2 or n_open + new >= 8: break
                j = int(j)
                if j in held or P.syms[j] in exclude: continue
                en = AO[d, j]; adr = D["adr"][j]
                if not (en == en and AC[d, j] == AC[d, j] and adr == adr) or AH[d, j] == AL[d, j]: continue
                s0 = D["low3"][j]
                if s0 != s0: continue
                rk = (en - s0) / en * 100
                if rk > 2.5 * adr: continue
                st = en * (1 - 0.5 * adr / 100) if rk < 0.5 * adr else s0
                F = AC[d, j] / C[d, j]; price = en / F; rrisk = (en - st) / F
                if not rrisk > 0: continue
                sh = int(np.floor(min(risk * eq_prev / rrisk, 0.25 * eq_prev / price, max(0.0, 0.12 * eq_prev - heat) / rrisk, cash / (price * 1.002))))
                if sh < 1: continue
                cash -= sh * price * 1.002; heat += sh * rrisk
                p = Pos(); p.j, p.e, p.entry, p.stop, p.cur, p.r, p.F = j, d, en, st, st, en - st, F
                p.tgt = en + 3 * p.r; p.shares = p.rem = sh; p.half = p.trail = False; p.lastc = en; p.pnl = -sh * price * 0.002; p.rrisk = rrisk
                open_.append(p); new += 1; trades += 1; held.add(j)
                if entries is not None: entries.append((t, j))
        still = []
        for p in open_:
            O, Hh, L, Cl = Oc[p.j], Hc[p.j], Lc[p.j], Cc[p.j]; c = Cl[d]; done = False
            def sell(n, px_adj):
                nonlocal cash
                v = n * px_adj / p.F; cash += v * 0.998; p.pnl += n * (px_adj - p.entry) / p.F - v * 0.002; p.rem -= n
            if c == c:
                if p.trail:
                    lows = [x for x in L[max(0, d - 5):d] if x == x]
                    if lows: p.cur = max(p.cur, min(lows))
                o = O[d]
                if o == o and o <= p.cur: sell(p.rem, o); done = True
                elif o == o and not p.half and o >= p.tgt: sell(p.shares // 2, o); p.half = True
                if not done and L[d] <= p.cur: sell(p.rem, p.cur); done = True
                if not done and not p.half and Hh[d] >= p.tgt: sell(p.shares // 2, p.tgt); p.half = True
                if not done:
                    if c >= p.entry + 2 * p.r: p.trail = True
                    p.lastc = c
            if not done and d - p.e >= H - 1: sell(p.rem, p.lastc); done = True
            if done or p.rem == 0:
                rnets.append(p.pnl / (p.shares * p.rrisk)); by_sym[P.syms[p.j]] = by_sym.get(P.syms[p.j], 0.0) + p.pnl
                if log is not None: log.append((p.e - 1, p.j, p.pnl))
            else: still.append(p)
        open_ = still
        eq = cash + sum(p.rem * p.lastc / p.F for p in open_); curve.append(eq); eq_prev = eq
    a = np.array(curve)
    return {"end": float(a[-1]), "ret": 100 * (a[-1] / start_eq - 1), "dd": float((a / np.maximum.accumulate(a) - 1).min() * 100), "trades": trades, "by_sym": by_sym,
            "exp_r": float(np.mean(rnets)) if rnets else None, "open_end": len(open_)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=None); a = ap.parse_args()
    t0 = time.time()
    J = json.loads((DATA / "asym_map.json").read_text(encoding="utf-8")); ROWS = {r["id"]: r for r in J["rows"]}
    FE = json.loads((DATA / "first_entry_check_s12.json").read_text(encoding="utf-8"))
    P = load_panel(); T, N = P.T, P.N; T_LAST = T - 42
    AO, AH, AL, AC, C = P.AO, P.AH, P.AL, P.AC, P.C
    P._cols = Oc, Hc, Lc, Cc = tuple(X.T.tolist() for X in (AO, AH, AL, AC))
    print(f"panel {T}x{N} {P.dates[0]}..{P.dates[-1]} ({time.time() - t0:.0f}s)", flush=True)
    put(["store"], {"sessions": T, "first": str(P.dates[0]), "last": str(P.dates[-1])})

    # ------------------------------------------------------------ own liquid list and age from raw rows
    FSET = set(J["_meta"]["universe"]["fund_symbol_lists"]["rule_list"]); fundsym = np.array([s in FSET for s in P.syms])
    rng_all = (AH - AL) / AC
    U = np.zeros((T, N), bool); SC = {}
    for t in range(62, T):
        w20 = slice(t - 19, t + 1)
        liq = (np.nanmedian(P.TO[w20], axis=0) >= 500) & (np.isfinite(C[w20]).sum(axis=0) >= 15) & np.isfinite(AC[t]) & np.isfinite(AC[t - 62])
        if liq.sum() < 100: continue
        mf = np.nanmedian(rng_all[max(0, t - 249):t + 1], axis=0); fund = np.isfinite(mf) & (mf < 0.004)
        U[t] = liq & ~fund & ~fundsym & (C[t] >= 20)
    AGE = np.zeros((T, N), int); AGE[1:] = np.cumsum(U[:-1], axis=0)
    import liquid_age as LA                    # comparison only
    LU = LA.liquid_list(P); LAGE = LA.liquid_age(LU)
    put(["liquid_age_vs_liquid_age_py"], {"list_cells_differ": int((LU != U).sum()), "age_cells_differ": int((LAGE != AGE).sum()),
                                           "newly_liquid_flag_cells_differ_K20": int(((LAGE < 20) != (AGE < 20))[U].sum()), "liquid_stock_evenings": int(U.sum()),
                                           "newly_liquid_stock_evenings": int((U & (AGE < 20)).sum())})
    print("liquid age:", OUT["liquid_age_vs_liquid_age_py"], f"({time.time() - t0:.0f}s)", flush=True)

    # ------------------------------------------------------------ study 1: own trade loop (asym_audit's), LOW3 stop, HALF3_TRAIL
    first = np.array([int(np.argmax(np.isfinite(C[:, j]))) if np.isfinite(C[:, j]).any() else T for j in range(N)])
    tr = {k: [] for k in ("t", "j", "net", "gross", "ty", "ret5", "rs", "coil")}
    win_days = []; state_of = {}; day = {}
    ADRm = np.full((T, N), np.nan); BELm = np.full((T, N), np.nan)
    for t in range(62, T):
        S = score_day(P, t)
        if S is None: continue
        SC[t] = S["state"]; ADRm[t] = S["adr"]; BELm[t] = S["below"]
        if t < T_FIRST or t > T_LAST: continue
        mf = np.nanmedian(rng_all[max(0, t - 249):t + 1], axis=0); fund = np.isfinite(mf) & (mf < 0.004)
        js = np.where(S["liq"] & ~fund & ~fundsym)[0]            # study 1's universe (no raw-close screen)
        adr, rs, below, coil = S["adr"], S["rs"], S["below"], S["coil"]
        hi120 = (AC[t] / np.nanmax(AH[t - 119:t + 1], axis=0) - 1) * 100; r20 = (AC[t] / AC[t - 20] - 1) * 100; ret5 = (AC[t] / AC[t - 5] - 1) * 100
        ty_all = np.array([type_of(t, j, first, hi120, r20, rs, below) for j in js], int)
        to20 = np.nanmedian(P.TO[t - 19:t + 1], axis=0); low3 = np.nanmin(AL[t - 2:t + 1], axis=0)
        day[t] = {"js": js, "rs": rs[js], "to20": to20[js], "adr": adr, "low3": low3,
                  "MOTION_20": (ty_all == 2) & np.isfinite(ret5[js]) & (ret5[js] >= 20), "LEADER_95": rs[js] >= 95, "NEARHIGH_95": (ty_all == 3) & (rs[js] >= 95)}
        win_days.append(t); state_of[t] = S["state"]
        e = t + 1; last = min(e + H - 1, T - 1)
        for i, j in enumerate(js):
            j = int(j); en = AO[e, j]; a_ = adr[j]
            if not (np.isfinite(en) and np.isfinite(AC[e, j]) and np.isfinite(a_)) or AH[e, j] == AL[e, j] or not np.isfinite(low3[j]): continue
            s0 = low3[j]; risk = (en - s0) / en * 100
            if risk > 2.5 * a_: continue
            s = en * (1 - 0.5 * a_ / 100) if risk < 0.5 * a_ else s0
            if not en - s > 0: continue
            r = en - s; g = half3_trail(Oc[j], Hc[j], Lc[j], Cc[j], e, last, en, s)
            for k, v in (("t", t), ("j", j), ("net", g - COST * en / r), ("gross", g), ("ty", ty_all[i]), ("ret5", ret5[j]), ("rs", rs[j]), ("coil", coil[j])): tr[k].append(v)
    X = {k: np.array(v) for k, v in tr.items()}; tt = X["t"]; jj = X["j"]
    print(f"study 1 trades {tt.size:,} on {len(win_days)} evenings ({time.time() - t0:.0f}s)", flush=True)
    cut_t = win_days[int(len(win_days) * 0.6)]
    run_id = {}; rid = -1; prev = None
    for t in win_days:
        if SC[t] != prev: rid += 1; prev = SC[t]
        run_id[t] = rid
    age_tr = AGE[tt, jj]

    def daymeans(m):
        n = np.bincount(tt[m], minlength=T); s = np.bincount(tt[m], weights=X["net"][m], minlength=T)
        return n, np.where(n > 0, s / np.maximum(n, 1), np.nan)

    def row(sel, base):
        n, dm = daymeans(sel); bn, bm = daymeans(base)
        days = [t for t in win_days if n[t] > 0]
        own = [dm[t] for t in days]; ex = [dm[t] - bm[t] for t in days]
        g = X["gross"][sel]; js_ = jj[sel]; per = defaultdict(float)
        for j_, x_ in zip(js_, g): per[j_] += x_
        top5 = sorted(per, key=per.get, reverse=True)[:5]; keep = sel & ~np.isin(jj, top5)
        kn, kd = daymeans(keep); wo_days = [t for t in days if kn[t] > 0]
        late = [dm[t] for t in days if t >= cut_t]
        mb, mlo, mhi = my_boot(own); xb, xlo, xhi = my_boot(ex)
        return {"trades": int(sel.sum()), "stocks": int(np.unique(js_).size), "days": len(days), "episodes": len({run_id[t] for t in days}),
                "net_r_per_trade": r4(X["net"][sel].mean()), "gross_r_total": round(float(g.sum()), 2),
                "own_per_day": {"mean": r4(np.mean(own)), "my_boot_lo": r4(mlo), "my_boot_hi": r4(mhi), "asym_core_boot": A.boot(own)},
                "excess_per_day": {"mean": r4(np.mean(ex)), "my_boot_lo": r4(xlo), "my_boot_hi": r4(xhi), "asym_core_boot": A.boot(ex)},
                "late": {"days": len(late), "own_mean": r4(np.mean(late)) if late else None},
                "top5_stocks": [P.syms[j_] for j_ in top5], "without_top5_per_trade": r4(X["net"][keep].mean()),
                "without_top5_per_day": r4(np.mean([kd[t] for t in wo_days]))}

    def tier(r, q):
        ab_o, ab_x = r["own_per_day"]["asym_core_boot"], r["excess_per_day"]["asym_core_boot"]
        out = {}
        for nm, lo_o, lo_x in (("asym_core.boot", ab_o["lo"], ab_x["lo"]), ("my_boot", r["own_per_day"]["my_boot_lo"], r["excess_per_day"]["my_boot_lo"])):
            c = {"own range above zero": lo_o > 0, "excess range above zero": lo_x > 0, "q <= 0.10": q <= 0.10,
                 "20+ late days, late own >= 0": r["late"]["days"] >= 20 and r["late"]["own_mean"] >= 0, "8+ episodes": r["episodes"] >= 8}
            out[nm] = {"tier": "EDGE" if all(c.values()) else "LEAD" if c["excess range above zero"] and c["q <= 0.10"] else "NONE", "lacks": [k for k, v in c.items() if not v]}
        return out

    def q_in(family_doc, rid_, p):
        fam = [x for x in family_doc["rows"] if x["primary_family"] and x.get("tested")]
        ps = [p if x["id"] == rid_ else x["excess"]["HALF3_TRAIL"]["p"] for x in fam]
        return float(A.bh(ps)[[x["id"] for x in fam].index(rid_)])

    import os
    work = Path(os.environ.get("FIRST_ENTRY_WORK", "")) if os.environ.get("FIRST_ENTRY_WORK") else None
    seasoned_doc = json.loads((work / "asym_map_seasoned.json").read_text()) if work and (work / "asym_map_seasoned.json").exists() else None

    ALL = np.ones(tt.size, bool); fin = np.isfinite
    SELS = {"MOTION_20": (X["ty"] == 2) & fin(X["ret5"]) & (X["ret5"] >= 20), "LEAD_RS95": fin(X["rs"]) & (X["rs"] >= 95),
            "NEARHIGH_RS95": (X["ty"] == 3) & fin(X["rs"]) & (X["rs"] >= 95), "TIGHT_0_0.8": fin(X["coil"]) & (X["coil"] < 0.8),
            "TIGHT_1.8_UP": fin(X["coil"]) & (X["coil"] >= 1.8), "BASE": ALL}
    RIDS = {"MOTION_20": "D|IN_MOTION|ret5_pct|20..999|LOW3", "LEAD_RS95": "D|ALL|rs63|95..101|LOW3", "NEARHIGH_RS95": "D|NEAR_HIGH|rs63|95..101|LOW3",
            "TIGHT_0_0.8": "D|ALL|coil3|0..0.8|LOW3", "TIGHT_1.8_UP": "D|ALL|coil3|1.8..99|LOW3"}
    for key, sel in SELS.items():
        variants = {"with": (sel, ALL), "without_K20": (sel & (age_tr >= 20), age_tr >= 20)}
        if key == "MOTION_20":
            variants.update({"without_K10": (sel & (age_tr >= 10), age_tr >= 10), "without_K40": (sel & (age_tr >= 40), age_tr >= 40),
                             "without_K20_row_only": (sel & (age_tr >= 20), ALL)})
        for vn, (s_, b_) in variants.items():
            r = row(s_, b_)
            if key != "BASE":
                p = r["excess_per_day"]["asym_core_boot"]["p"]
                fam = J if vn == "with" else seasoned_doc if (vn == "without_K20" and seasoned_doc) else J
                q = q_in(fam, RIDS[key], p); r["q"] = round(q, 4); r["q_family"] = "audited asym_map.json" if fam is J else "builder's seasoned re-run (scratch)"
                r["tier_rule"] = tier(r, q)
            put(["study1", key, vn], r)
        if key != "BASE":
            put(["study1", key, "newly_liquid_share_pct"], round(100 * (1 - OUT["study1"][key]["without_K20"]["trades"] / OUT["study1"][key]["with"]["trades"]), 2))
    put(["study1", "BASE", "newly_liquid_share_pct"], round(100 * (1 - OUT["study1"]["BASE"]["without_K20"]["trades"] / OUT["study1"]["BASE"]["with"]["trades"]), 2))
    # the newly-liquid MOTION_20 trades on their own
    m = SELS["MOTION_20"]; nl = m & (age_tr < 20); top5 = OUT["study1"]["MOTION_20"]["with"]["top5_stocks"]
    per = defaultdict(int)
    for j_ in jj[nl]: per[P.syms[j_]] += 1
    put(["study1", "MOTION_20", "newly_liquid_trades"], {"trades": int(nl.sum()), "net_r_per_trade": r4(X["net"][nl].mean()), "gross_r_total": round(float(X["gross"][nl].sum()), 2),
        "share_of_row_gross_r_pct": round(100 * float(X["gross"][nl].sum() / X["gross"][m].sum()), 1), "seasoned_net_r_per_trade": r4(X["net"][m & (age_tr >= 20)].mean()),
        "top5_with_newly_liquid_trades": {s: per.get(s, 0) for s in top5},
        "top5_share_of_row_gross_pct": round(100 * float(sum(X["gross"][m & (jj == P.syms.index(s))].sum() for s in top5) / X["gross"][m].sum()), 1)})
    print(json.dumps(OUT["study1"]["MOTION_20"]["newly_liquid_trades"]), f"({time.time() - t0:.0f}s)", flush=True)
    for vn in ("with", "without_K20", "without_K10", "without_K40", "without_K20_row_only"):
        r = OUT["study1"]["MOTION_20"][vn]
        print(f"  MOTION_20 {vn:22} n {r['trades']} d {r['days']} ep {r['episodes']} net/tr {r['net_r_per_trade']:+.4f} own {r['own_per_day']['asym_core_boot']} ex {r['excess_per_day']['asym_core_boot']} "
              f"mine own ({r['own_per_day']['my_boot_lo']:+.3f},{r['own_per_day']['my_boot_hi']:+.3f}) ex ({r['excess_per_day']['my_boot_lo']:+.3f},{r['excess_per_day']['my_boot_hi']:+.3f}) "
              f"wo5 {r['without_top5_per_trade']} late {r['late']} q {r['q']} tier {r['tier_rule']}", flush=True)

    # ------------------------------------------------------------ accounts (own engine), newly-liquid signals removed (slots re-filled by the same rules)
    starts = [win_days[k * 15] for k in range(10)]
    for lane in ("LEADER_95", "MOTION_20", "NEARHIGH_95"):
        for vn in ("with", "without"):
            if vn == "with": dd_ = day
            else: dd_ = {t: {**D, lane: D[lane] & (AGE[t, D["js"]] >= 20)} for t, D in day.items()}
            ent = []; lg = []; o = run_portfolio(P, dd_, lane, entries=ent, log=lg)
            nlt = sum(1 for t, j in ent if AGE[t, j] < 20)
            runs = [run_portfolio(P, dd_, lane, start_t=s) for s in starts]; rr = [x["ret"] for x in runs]
            tops = sorted(o["by_sym"], key=o["by_sym"].get, reverse=True)
            wt = {}
            for k in (3, 5, 10):
                ok = run_portfolio(P, dd_, lane, exclude=set(tops[:k])); wt[f"top{k}"] = {"removed": tops[:k], "return_pct": round(ok["ret"], 2), "dd_pct": round(ok["dd"], 2)}
            rec = {"end_equity": round(o["end"]), "return_pct": round(o["ret"], 2), "max_dd_pct": round(o["dd"], 2), "trades": o["trades"], "expectancy_r_net": r4(o["exp_r"]),
                   "newly_liquid_trades": int(nlt), "starts_first_pct": round(rr[0], 2), "starts_median_pct": round(float(np.median(rr)), 2), "starts_best_pct": round(max(rr), 2),
                   "starts_worst_pct": round(min(rr), 2), "starts_grew": int(sum(x > 0 for x in rr)), "starts_max_dd_worst_pct": round(min(x["dd"] for x in runs), 2), "without": wt}
            if vn == "with":
                nl_pnl = sum(pn for t, j, pn in lg if AGE[t, j] < 20)
                rec["naive_deletion_from_old_path"] = {"newly_liquid_closed_pnl_rs": round(nl_pnl), "end_equity_if_deleted_rs": round(o["end"] - nl_pnl),
                                                       "return_pct_if_deleted": round(100 * ((o["end"] - nl_pnl) / 150000 - 1), 2)}
            put(["accounts", lane, vn], rec)
            print(f"  {lane} {vn}: {json.dumps(rec, default=int)} ({time.time() - t0:.0f}s)", flush=True)

    # ------------------------------------------------------------ study 2: own loops (explosion_audit.py's), universe = my liquid list
    ret = P.RET * 100; valid = np.isfinite(ret) & np.isfinite(C)
    tol = np.maximum(0.05, 0.0005 * C); athigh = np.isfinite(C) & np.isfinite(P.Hh) & (np.abs(P.Hh - C) <= tol + 1e-9)
    uc20 = athigh & (np.abs(ret - 20) <= 0.15); uc10 = athigh & (np.abs(ret - 10) <= 0.15) & ~uc20
    expl = (uc20 | uc10 | (ret >= 10)) & valid
    O_, Hh_, L_ = P.O, P.Hh, P.L; prevc = C / (1 + P.RET); gap = (O_ / prevc - 1) * 100
    SIGD = [t for t in range(125, T - 1) if t in SC]
    late0 = SIGD[int(len(SIGD) * 0.6)]; LATE = [t for t in SIGD if t >= late0]; TFULL = T - 1 - 40
    rt = np.concatenate([np.full(int((U[t] & valid[t + 1]).sum()), t) for t in SIGD]); rj = np.concatenate([np.where(U[t] & valid[t + 1])[0] for t in SIGD])
    y = expl[rt + 1, rj]; seas = AGE[rt, rj] >= 20
    # results filed after the close on t (explosion_audit's raw-timestamp rule, version i)
    IST = timezone(timedelta(hours=5, minutes=30)); dates = [str(d) for d in P.dates]; idx = {s: j for j, s in enumerate(P.syms)}; darr = np.array(dates)
    first_row = {}
    for line in open(DATA / "feeds" / "ep_earnings_merged.jsonl", encoding="utf-8"):
        r = json.loads(line); s, fd = r.get("symbol"), r.get("filing_day")
        if not s or not fd or s not in idx or (s, fd) in first_row: continue
        ts = r.get("event_ts"); first_row[(s, fd)] = (r.get("timing"), datetime.fromtimestamp(ts / 1000, IST) if ts else None)
    code = np.full((T, N), 4); src = {}
    for (s, fd), (tm, dt) in first_row.items():
        if fd < dates[0] or fd > dates[-1]: continue
        k = int(np.searchsorted(darr, fd))
        if k < T and dates[k] == fd and tm not in ("Pre", "During"): k += 1
        if k >= T: continue
        j = idx[s]; known = fd < dates[k]
        for t_, c_ in ((k - 3, 1), (k - 2, 1), (k - 1, 0 if known else 1), (k, 2), (k + 1, 3), (k + 2, 3), (k + 3, 3)):
            if 0 <= t_ < T: code[t_, j] = min(code[t_, j], c_)
        if known and k - 1 >= 0: src[(k - 1, j)] = dt
    def after_close(t, j):
        dt = src.get((t, j))
        return dt is not None and dt.strftime("%Y-%m-%d") == dates[t] and dt.hour * 60 + dt.minute > 930
    rf = code[rt, rj] == 0
    res_v1 = np.zeros(rt.size, bool); ii = np.where(rf)[0]; res_v1[ii] = [after_close(int(rt[i]), int(rj[i])) for i in ii]
    is10 = (ret >= 10) & valid; lastp = np.full((T, N), -1); cur = np.full(N, -1)
    for t in range(T): cur = np.where(is10[t], t, cur); lastp[t] = cur
    a_ = np.maximum(0, rt - 249); l10 = lastp[rt, rj]; since = np.where((l10 >= 0) & (l10 >= a_), rt + 1 - l10, 9999)
    rngp = (AH / AL - 1) * 100; coil = np.full(rt.size, np.nan)
    for t in SIGD:
        ix = np.where(rt == t)[0]; js = rj[ix]; adr = np.nanmean(rngp[t - 19:t + 1, js], axis=0)
        coil[ix] = (np.nanmax(AH[t - 2:t + 1, js], axis=0) / np.nanmin(AL[t - 2:t + 1, js], axis=0) - 1) * 100 / adr
    signs = {"results filed after the close (strict)": res_v1, "up 10%+ today": ret[rt, rj] >= 10, "last 10%+ day 2-5 sessions ago": (since >= 2) & (since <= 5),
             "3-day span under one normal day": coil < 1}
    s2 = {"base": {}, "signs": {}}
    for vn, keep in (("with", np.ones(rt.size, bool)), ("without", seas)):
        b = y[keep].mean(); s2["base"][vn] = {"stock_days": int(keep.sum()), "rate_pct": r4(100 * b)}
        for nm, msk in signs.items():
            mm = msk & keep; s2["signs"].setdefault(nm, {})[vn] = {"stock_days": int(mm.sum()), "lift": r4(y[mm].mean() / b)}
    s2["base"]["newly_liquid_share_pct"] = round(100 * (1 - seas.mean()), 2)
    # S5 late own net R and excess over the control (every universe stock, same buy-stop order), both without newly-liquid stock-days in the "without" run
    cir = np.where(AH > AL, (AC - AL) / (AH - AL), np.nan)

    def order(t, js):
        trig = AH[t, js] * 1.001; st = AL[t, js].astype(float); adr = ADRm[t, js]; risk = (trig - st) / trig * 100
        st = np.where(risk < 0.5 * adr, trig * (1 - 0.5 * adr / 100), st)
        return trig, st, np.isfinite(trig) & np.isfinite(st) & np.isfinite(adr) & ~(risk > 2.5 * adr) & (st < trig)

    def walk_h3(j, d, entry, stop):
        r = entry - stop; tgt = entry + 3 * r; cur_ = stop; trail = False; half = False; got = 0.0; lastc = entry
        def done(px): x = (px - entry) / r; return 0.5 * got + 0.5 * x if half else x
        for u in range(d, min(d + 39, T - 1) + 1):
            o, h, l, c = AO[u, j], AH[u, j], AL[u, j], AC[u, j]
            if not np.isfinite(c): continue
            if trail:
                lo5 = AL[max(0, u - 5):u, j]
                if np.isfinite(lo5).any(): cur_ = max(cur_, float(np.nanmin(lo5)))
            if np.isfinite(o):
                if o <= cur_: return done(o)
                if not half and o >= tgt: half, got = True, (o - entry) / r
            if l <= cur_: return done(cur_)
            if not half and h >= tgt: half, got = True, 3.0
            if c >= entry + 2 * r: trail = True
            lastc = c
        return done(lastc)

    def fills(t, js):
        d = t + 1; trig, st, ok = order(t, js); out = []
        for j, tg, s_, k in zip(js, trig, st, ok):
            if not k or t > TFULL: continue
            o, h, l, c = AO[d, j], AH[d, j], AL[d, j], AC[d, j]
            if np.isfinite(o) and np.isfinite(h) and np.isfinite(c) and h >= tg and h > l:
                e = max(tg, o); out.append((int(j), walk_h3(int(j), d, e, s_) - 0.004 * e / (e - s_)))
        return out
    s5 = {"with": defaultdict(list), "without": defaultdict(list)}; ctl = {"with": {}, "without": {}}; LS = {"S5": {}, "S6": {}, "control": {}}
    for t in LATE:
        if t > TFULL: continue
        js = np.where(U[t])[0]
        vx = P.V[t, js] / np.nanmedian(P.V[t - 49:t + 1, js], axis=0)
        mem = js[(ret[t, js] >= 7) & (vx >= 3) & (cir[t, js] >= 0.85) & ~(AH[t, js] == AL[t, js])]
        allf = fills(t, js); fd = dict(allf)
        b_ = BELm[t, js]; dv = np.where(P.RET[t - 10:t, js] < 0, P.V[t - 10:t, js], np.nan); mx = np.nanmax(np.where(np.isfinite(dv), dv, -1), axis=0)
        pk = (P.RET[t, js] > 0) & (P.V[t, js] > mx) & (mx > 0)
        s6m = js[pk & (b_ > 0) & (b_ <= 3) & ((AC[t, js] / AC[t - 20, js] - 1) * 100 < 15)]
        LS["S5"][t] = [fd[int(j)] for j in mem if int(j) in fd]; LS["S6"][t] = [fd[int(j)] for j in s6m if int(j) in fd]; LS["control"][t] = [v for _, v in allf]
        for vn in ("with", "without"):
            keep = (lambda j: True) if vn == "with" else (lambda j: AGE[t, j] >= 20)
            cf = [v for j, v in allf if keep(j)]
            if cf: ctl[vn][t] = float(np.mean(cf))
            for j in mem:
                if int(j) in fd and keep(int(j)): s5[vn][t].append(fd[int(j)])
    s5o = {}
    for vn in ("with", "without"):
        ds = sorted(s5[vn]); own = [np.mean(s5[vn][t]) for t in ds]; ex = [np.mean(s5[vn][t]) - ctl[vn][t] for t in ds]
        s5o[vn] = {"fills": sum(len(v) for v in s5[vn].values()), "days": len(ds), "own_per_day": A.boot(own), "excess_per_day": A.boot(ex),
                   "own_my_boot": [r4(x) for x in my_boot(own)], "excess_my_boot": [r4(x) for x in my_boot(ex)]}
    s2["S5_late"] = s5o
    put(["study2"], s2)
    print(json.dumps(s2, indent=1), f"({time.time() - t0:.0f}s)", flush=True)

    # ------------------------------------------------------------ item 7: per-evening series rebuilt here, against the sidecars and the audited headlines
    def rho_ne(vals, pos):
        """lag-1 rho (a) over every consecutive pair (the builder's first rule) and (b) over neighbouring evenings only, scaled by (N-1)/pairs;
        both clamped to [0, 1]; N_eff = N(1-rho)/(1+rho)"""
        x = np.asarray(vals, float); n = x.size; m = x.mean(); d = ((x - m) ** 2).sum(); out = {}
        for nm, pr in (("all_pairs", list(range(n - 1))), ("neighbours", [i for i in range(n - 1) if pos[i + 1] - pos[i] == 1])):
            r = 0.0 if d == 0 or not pr else min(1.0, max(0.0, float(sum((x[i] - m) * (x[i + 1] - m) for i in pr)) / d * (n - 1) / len(pr)))
            out[nm] = {"rho": round(r, 6), "n_eff": round(n * (1 - r) / (1 + r), 3)}
        out["raw_rho_all_pairs"] = round(float(sum((x[i] - m) * (x[i + 1] - m) for i in range(n - 1)) / d), 6) if d else 0.0
        return out
    SA = json.loads((DATA / "series" / "asym_map_series.json").read_text(encoding="utf-8")); SE = json.loads((DATA / "series" / "explosion_signs_series.json").read_text(encoding="utf-8"))
    E2 = json.loads((DATA / "explosion_signs.json").read_text(encoding="utf-8"))
    wpos = {str(P.dates[t]): i for i, t in enumerate(win_days)}; spos = {str(P.dates[t]): i for i, t in enumerate(SIGD)}
    _, bm_all = daymeans(ALL); STC = np.array([["rising", "choppy", "falling"].index(SC[t]) for t in tt])
    TYN = ["YOUNG", "BOUNCE", "IN_MOTION", "NEAR_HIGH", "PULLBACK", "QUIET"]
    s1sel = {"average_stock.main": ALL, "in_motion_20.main": SELS["MOTION_20"], "leaders.main": SELS["LEAD_RS95"], "tightness.tight": SELS["TIGHT_0_0.8"],
             "tightness.loose": SELS["TIGHT_1.8_UP"], **{f"type_{ty}_{st}.main": (X["ty"] == TYN.index(ty)) & (STC == ["rising", "choppy", "falling"].index(st))
                                                         for ty, st in (("NEAR_HIGH", "rising"), ("IN_MOTION", "choppy"), ("QUIET", "falling"), ("PULLBACK", "rising"))}}
    top5_m = [P.syms.index(s) for s in OUT["study1"]["MOTION_20"]["with"]["top5_stocks"]]
    s1sel["in_motion_20.robust"] = SELS["MOTION_20"] & ~np.isin(jj, top5_m)
    ser_out = {}
    for key, msk in s1sel.items():
        n, dm = daymeans(msk); days = [t for t in win_days if n[t] > 0]
        mine = [{"date": str(P.dates[t]), "n": int(n[t]), "value": float(dm[t])} for t in days]
        theirs = SA["stamps"][key]["series"]
        same = len(mine) == len(theirs) and all(a["date"] == b["date"] and a["n"] == b["n"] and abs(a["value"] - b["value"]) < 1e-9 for a, b in zip(mine, theirs))
        agg = {"n": int(n[days].sum()), "per_trade": r4(X["net"][msk].mean()), "per_day": r4(np.mean([dm[t] for t in days])), "excess": r4(np.mean([dm[t] - bm_all[t] for t in days]))}
        if key == "average_stock.main": aud = {"n": J["base"]["NEXT_OPEN|LOW3"]["n"], "per_trade": J["base"]["NEXT_OPEN|LOW3"]["net_mean_r"]["HALF3_TRAIL"], "per_day": J["base"]["NEXT_OPEN|LOW3"]["day_net_mean_r_primary_exit"]["mean"]}
        elif key == "in_motion_20.robust":
            cc = J["robustness"][RIDS["MOTION_20"]]["concentration"]; aud = {"per_trade": cc["net_mean_r_per_trade_without_top_5_stocks"], "per_day": cc["net_mean_r_per_day_without_top_5_stocks"]["mean"]}
        else:
            rid_ = {"in_motion_20.main": RIDS["MOTION_20"], "leaders.main": RIDS["LEAD_RS95"], "tightness.tight": RIDS["TIGHT_0_0.8"], "tightness.loose": RIDS["TIGHT_1.8_UP"]}.get(key) or f"B|{key[5:-5].rsplit('_', 1)[0]}|{key[5:-5].rsplit('_', 1)[1]}|LOW3"
            rr_ = ROWS[rid_]; aud = {"n": rr_["n"], "per_trade": rr_["net_mean_r"]["HALF3_TRAIL"], "per_day": rr_["day_net_mean_r_primary_exit"]["mean"], "excess": rr_["excess"]["HALF3_TRAIL"]["mean"]}
        st_ = SA["stamps"][key]
        ser_out[key] = {"series_equal_sidecar": same, "evenings": len(mine), "aggregates_equal_audited": all(agg[k] == v for k, v in aud.items()), "mine": agg, "audited": aud,
                        "rho_neff": rho_ne([x["value"] for x in mine], [wpos[x["date"]] for x in mine]), "sidecar_rho": st_["rho_lag1"], "sidecar_n_eff": st_["n_eff"]}
    # study 2: results filed (strict) and up 10%+ today (per-evening rate), lists S5 and S6 (late, per-evening mean net R pessimistic)
    for key, msk, lift_aud in (("sign_results_filed.lift", res_v1, E2["results_sign"]["results_v1"]["lift"]),
                               ("sign_just_exploded.today_lift", ret[rt, rj] >= 10, next(b for b in E2["signs"]["ret_today"]["bins"] if b["bin"] == "10+")["lift"])):
        n = np.bincount(rt[msk], minlength=T); h = np.bincount(rt[msk & y], minlength=T); days = [t for t in SIGD if n[t] > 0]
        mine = [{"date": str(P.dates[t]), "n": int(n[t]), "value": h[t] / n[t]} for t in days]; theirs = SE["stamps"][key]["series"]
        same = len(mine) == len(theirs) and all(a["date"] == b["date"] and a["n"] == b["n"] and abs(a["value"] - b["value"]) < 1e-12 for a, b in zip(mine, theirs))
        lift = r4((h.sum() / n.sum()) / y.mean())
        ser_out[key] = {"series_equal_sidecar": same, "evenings": len(mine), "aggregates_equal_audited": lift == lift_aud and int(n.sum()) == SE["stamps"][key]["n_total"],
                        "mine": {"n": int(n.sum()), "lift": lift}, "audited": {"lift": lift_aud}, "rho_neff": rho_ne([x["value"] for x in mine], [spos[x["date"]] for x in mine]),
                        "sidecar_rho": SE["stamps"][key]["rho_lag1"], "sidecar_n_eff": SE["stamps"][key]["n_eff"]}
    for nm in ("S5", "S6"):
        days = [t for t in LATE if t <= TFULL and LS[nm].get(t)]
        mine = [{"date": str(P.dates[t]), "n": len(LS[nm][t]), "value": float(np.mean(LS[nm][t]))} for t in days]; key = f"list_tiers.{nm}"; theirs = SE["stamps"][key]["series"]
        same = len(mine) == len(theirs) and all(a["date"] == b["date"] and a["n"] == b["n"] and abs(a["value"] - b["value"]) < 1e-9 for a, b in zip(mine, theirs))
        v = E2["verdict"][nm]
        agg = {"n": sum(x["n"] for x in mine), "per_day": r4(np.mean([x["value"] for x in mine])), "excess": r4(np.mean([np.mean(LS[nm][t]) - np.mean(LS["control"][t]) for t in days]))}
        aud = {"n": v["late_fills_full_horizon"], "per_day": v["own_net_pess_HALF3_per_day_late"]["mean"], "excess": v["excess_late"]["mean"]}
        ser_out[key] = {"series_equal_sidecar": same, "evenings": len(mine), "aggregates_equal_audited": all(agg[k] == aud[k] for k in aud), "mine": agg, "audited": aud,
                        "rho_neff": rho_ne([x["value"] for x in mine], [spos[x["date"]] for x in mine]), "sidecar_rho": SE["stamps"][key]["rho_lag1"], "sidecar_n_eff": SE["stamps"][key]["n_eff"]}
    OUT["series_check"] = ser_out
    for k, v in ser_out.items():
        print(f"  series {k:34} equal {v['series_equal_sidecar']} agg {v['aggregates_equal_audited']} N {v['evenings']} {v['rho_neff']} sidecar rho {v['sidecar_rho']} n_eff {v['sidecar_n_eff']}", flush=True)

    # ------------------------------------------------------------ compare with the builder's JSON
    cmp_ = []
    def c(name, theirs, mine, tol=0.0):
        ok = theirs is not None and mine is not None and abs(float(theirs) - float(mine)) <= tol + 1e-9
        cmp_.append({"item": name, "builder": theirs, "mine": mine, "ok": bool(ok)})
    B1 = {r["key"]: r for r in FE["study1"]["rows"]}
    for key in ("MOTION_20", "LEAD_RS95", "NEARHIGH_RS95", "TIGHT_0_0.8", "TIGHT_1.8_UP"):
        for vn, mv in (("with", "with"), ("without", "without_K20")):
            b = B1[key][vn]; m_ = OUT["study1"][key][mv]
            c(f"{key} {vn} trades", b["trades"], m_["trades"]); c(f"{key} {vn} net R/trade", b["net_r_per_trade"], m_["net_r_per_trade"], 0.0005)
            c(f"{key} {vn} own/day", b["net_r_per_day"]["mean"], m_["own_per_day"]["mean"], 0.0005)
            c(f"{key} {vn} own lo", b["net_r_per_day"]["lo"], m_["own_per_day"]["asym_core_boot"]["lo"], 0.0005); c(f"{key} {vn} own hi", b["net_r_per_day"]["hi"], m_["own_per_day"]["asym_core_boot"]["hi"], 0.0005)
            c(f"{key} {vn} excess/day", b["excess_per_day"]["mean"], m_["excess_per_day"]["mean"], 0.0005)
            c(f"{key} {vn} excess lo", b["excess_per_day"]["lo"], m_["excess_per_day"]["asym_core_boot"]["lo"], 0.0005); c(f"{key} {vn} excess hi", b["excess_per_day"]["hi"], m_["excess_per_day"]["asym_core_boot"]["hi"], 0.0005)
            c(f"{key} {vn} without top5/trade", b["without_top5_per_trade"], m_["without_top5_per_trade"], 0.0005)
            c(f"{key} {vn} without top5/day", b["without_top5_per_day"], m_["without_top5_per_day"], 0.0005)
            c(f"{key} {vn} q", b["q"], m_["q"], 0.0005)
        c(f"{key} newly liquid share %", B1[key]["newly_liquid_share_pct"], OUT["study1"][key]["newly_liquid_share_pct"], 0.005)
    bb = FE["study1"]["benchmark"]
    for vn, mv in (("with", "with"), ("without", "without_K20")):
        c(f"BASE {vn} trades", bb[vn]["trades"], OUT["study1"]["BASE"][mv]["trades"]); c(f"BASE {vn} net R/trade", bb[vn]["net_r_per_trade"], OUT["study1"]["BASE"][mv]["net_r_per_trade"], 0.0005)
        c(f"BASE {vn} own/day", bb[vn]["net_r_per_day"]["mean"], OUT["study1"]["BASE"][mv]["own_per_day"]["mean"], 0.0005)
    for lane in ("LEADER_95", "MOTION_20", "NEARHIGH_95"):
        L_ = FE["portfolios"]["lanes"][lane]
        for vn in ("with", "without"):
            b = L_[vn]; m_ = OUT["accounts"][lane][vn]
            c(f"{lane} {vn} trades", b["trades"], m_["trades"]); c(f"{lane} {vn} end equity", b["end_equity"], m_["end_equity"], 500)
            c(f"{lane} {vn} return %", b["return_pct"], m_["return_pct"], 0.35); c(f"{lane} {vn} median of ten %", b["starts_median_pct"], m_["starts_median_pct"], 0.35)
            c(f"{lane} {vn} worst of ten %", b["starts_min_pct"], m_["starts_worst_pct"], 0.35); c(f"{lane} {vn} best of ten %", b["starts_max_pct"], m_["starts_best_pct"], 0.35)
            c(f"{lane} {vn} max dd %", b["max_drawdown_pct"], m_["max_dd_pct"], 0.35); c(f"{lane} {vn} newly liquid trades", b["newly_liquid_trades"], m_["newly_liquid_trades"])
            c(f"{lane} {vn} ten starts that grew", b["starts_positive"], m_["starts_grew"])
    B2 = FE["study2"]
    for vn in ("with", "without"):
        c(f"S2 base {vn} stock-days", B2["base"][vn]["stock_days"], s2["base"][vn]["stock_days"]); c(f"S2 base {vn} rate %", B2["base"][vn]["rate_pct"], s2["base"][vn]["rate_pct"], 0.0005)
        for r in B2["signs"]:
            if r["label"] in s2["signs"]:
                c(f"S2 {r['label']} {vn} stock-days", r[vn]["stock_days"], s2["signs"][r["label"]][vn]["stock_days"]); c(f"S2 {r['label']} {vn} lift", r[vn]["lift"], s2["signs"][r["label"]][vn]["lift"], 0.005)
        l5 = next(x for x in B2["lists"] if x["list"] == "S5")[vn]
        c(f"S2 S5 late own/day {vn}", l5["own_r_per_day"]["mean"], s5o[vn]["own_per_day"]["mean"], 0.005); c(f"S2 S5 late excess/day {vn}", l5["excess_per_day"]["mean"], s5o[vn]["excess_per_day"]["mean"], 0.005)
    c("S2 newly-liquid share of stock-days %", B2["base"]["newly_liquid_share_pct"], s2["base"]["newly_liquid_share_pct"], 0.005)
    OUT["compare"] = cmp_; OUT["compare_fails"] = [x for x in cmp_ if not x["ok"]]
    OUT["runtime_s"] = round(time.time() - t0)
    print(f"\nCOMPARE: {sum(x['ok'] for x in cmp_)} of {len(cmp_)} match the builder's JSON")
    for x in OUT["compare_fails"]: print("  DIFF", x)
    if a.out: Path(a.out).write_text(json.dumps(OUT, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")


if __name__ == "__main__":
    main()
