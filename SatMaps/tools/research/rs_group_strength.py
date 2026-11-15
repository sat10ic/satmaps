#!/usr/bin/env python3
"""Stock strength and group strength (16 Nov 2026). Owner: "You asymmetric studies... Did it consider RS of stocks as well? And thematic
strength?" Registered in design/RS_GROUP_STRENGTH_PREREG_2026-11-16.md BEFORE this script was run; the script checks that file's md5 and
refuses to run if it changed. Every result is EXPLORATORY; nothing can be tiered; no cell is an edge; only forward paper judges.

Loader: web/tools/panel_fixed.load_panel. Reused unchanged: stalk_core.score_day, explosion_core (events, universe_mask), asym_core
(stop_raw, apply_bounds, simulate, boot, bh, STATES), combo_core (outcomes, first_entry, adr_band), wave_core (entry_e1, stop_levels,
windows, walk, Account, trade_events), build_cloud_daily.taxonomy. New rules: web/tools/group_core.py (tests web/tools/test_group_core.py).
Writes design/data/rs_group_strength.json. Usage, from SatMaps/: BHAV=<folder> python3 tools/research/rs_group_strength.py
"""
import hashlib, json, sys, time, warnings
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools"))
import panel_fixed as PF
from stalk_core import score_day, DATA
import asym_core as A
import explosion_core as X
import combo_core as K
import wave_core as W
import build_cloud_daily as BCD
import group_core as GC
warnings.simplefilter("ignore", RuntimeWarning)

PREREG = ROOT / "design" / "RS_GROUP_STRENGTH_PREREG_2026-11-16.md"
PREREG_MD5 = "6932ef44f65fec94dba754aa59456841"
OUT = DATA / "rs_group_strength.json"
EXPL = "EXPLORATORY: this window has been looked at many times; cannot be tiered; no cell is an edge; only forward paper judges"
FIRST_DATE, NEW_SYMBOL_AFTER = "2025-06-17", "2025-06-30"
SPLIT, MIN_N, MIN_FE, Q_FDR, N_SHUF, N_RANDOM, EQ0, RISK = 0.6, 30, 60, 0.10, 200, 200, 150000.0, 0.01
RECIPES = {"REF": "next open, stop under the lowest low of the last 3 sessions (0.5-2.5 normal days), half sold at +3R, rest trailed (study 1)",
           "WIDE": "buy-stop at the 20-session high + 0.1% for 10 sessions, no stop for 3 sessions then 2 normal days, out on a close 3 normal days under the highest close or not up 3% after 7 sessions (ride the wave E1S3X4A0)"}
NB = len(K.ADR_BANDS) - 1


def r4(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 4)


def md5(p): return hashlib.md5(Path(p).read_bytes()).hexdigest()


def cell_list():
    out = [("industry", c) for c in GC.HEADLINE_CELLS] + [(None, "STOCK_STRONG")]
    for lvl in ("sector", "sub_industry", "theme"): out += [(lvl, c) for c in GC.SECONDARY_CELLS]
    return out


def cid(lvl, c): return c if lvl is None else f"{lvl}|{c}"


# ====================================================================================================== evenings
def evenings(P, t0):
    T = P.T; tf = next(i for i, d in enumerate(P.dates) if str(d) >= FIRST_DATE); tl = T - 1 - 39 - 10
    U_all = np.zeros((T, P.N), bool); RS = np.full((T, P.N), np.nan); ADR = np.full((T, P.N), np.nan); STATE = {}
    for t in range(tf - 40, T):
        S = score_day(P, t)
        if S is None: continue
        STATE[t] = S["state"]; RS[t] = S["rs"]; ADR[t] = S["adr"]; U_all[t] = X.universe_mask(P, t, S)
    sig = [t for t in range(tf, tl + 1) if t in STATE]
    print(f"scored {len(STATE)} evenings; signal {P.dates[sig[0]]}..{P.dates[sig[-1]]} ({len(sig)}) ({time.time()-t0:.0f}s)", flush=True)
    return dict(tf=tf, tl=tl, sig=sig, U=U_all, RS=RS, ADR=ADR, STATE=STATE)


def level_features(P, E, lab, G, t_from, t_to, keep=("pct60",)):
    """features on every evening t_from..t_to at one level; returns {name: T x N} for keep, plus cells {cell: T x N bool}"""
    T, N = P.T, P.N; F = {k: np.full((T, N), np.nan) if k not in ("top2", "near_hi") else np.zeros((T, N), bool) for k in keep}
    MEM = {c: np.zeros((T, N), bool) for c in GC.HEADLINE_CELLS}; G_ = {}
    for t in range(t_from, t_to + 1):
        if t not in E["STATE"] or (t - 10) not in E["STATE"]: continue
        f = GC.features(P.AC, P.AH, t, E["U"][t], E["U"][t - 10], lab, G, E["RS"][t])
        for k in keep: F[k][t] = f[k]
        chg = E["RS"][t] - E["RS"][t - GC.RS_LAG]
        for c, m in GC.cells(f, E["RS"][t], chg, E["U"][t]).items(): MEM[c][t] = m
        G_[t] = {"full60": f["full60"], "full20": f["full20"], "n60": f["n60"], "full_breadth": f["full_breadth"]}
    return F, MEM, G_


# ====================================================================================================== rows and trades
def build_rows(P, E, ev, t0):
    tt, jj = [], []
    for t in E["sig"]:
        js = np.where(E["U"][t])[0]; tt.append(np.full(js.size, t)); jj.append(js)
    R = {"t": np.concatenate(tt), "j": np.concatenate(jj)}; n = R["t"].size
    R["adr"] = E["ADR"][R["t"], R["j"]]; R["band"] = K.adr_band(R["adr"]); R["rs"] = E["RS"][R["t"], R["j"]]; R["dec"] = GC.strength_decile(R["rs"])
    R["state"] = np.array([A.STATES.index(E["STATE"][t]) for t in R["t"]])
    R["x20"] = np.zeros(n, bool); R["fall20"] = np.zeros(n, bool)
    for t in E["sig"]:
        ii = np.where(R["t"] == t)[0]; o = K.outcomes(ev, P.AC, R["adr"][ii], t, R["j"][ii]); R["x20"][ii] = o["x20"]; R["fall20"][ii] = o["fall20"]
    idx = np.full((P.T, P.N), -1); idx[R["t"], R["j"]] = np.arange(n); R["idx"] = idx
    print(f"rows {n} ({time.time()-t0:.0f}s)", flush=True)
    return R


EVK = ("net_R", "net_pct", "gross_pct", "r", "units_added", "add_k", "add_px", "half_k", "half_px", "exit_k", "exit_px")


def trades(P, R, recipe, t0):
    n = R["t"].size; out = {"ok": np.zeros(n, bool), "d": np.full(n, -1), "entry": np.full(n, np.nan), **{k: np.full(n, np.nan) for k in EVK}}
    check = None
    for t in np.unique(R["t"]):
        ii = np.where(R["t"] == t)[0]; js = R["j"][ii]; adr = R["adr"][ii]
        if recipe == "REF":
            e = t + 1; o, h, l, c = P.AO[e, js], P.AH[e, js], P.AL[e, js], P.AC[e, js]
            fill = np.isfinite(o) & np.isfinite(c) & np.isfinite(h) & (h > l) & np.isfinite(adr)
            st = A.stop_raw(P, "LOW3", t, js, o, adr); st, _, tw, _ = A.apply_bounds(o, st, adr)
            ok = fill & ~tw & np.isfinite(st) & (o - st > 0); d = np.full(js.size, e); en = o; free, ex = 0, "X1"
        else:
            e1 = W.entry_e1(P, int(t), js, adr, "S3"); ok = e1["ok"].copy(); d = e1["d"]; en = e1["entry"]; st = np.full(js.size, np.nan)
            k = np.where(ok)[0]
            if k.size:
                s_, ok_ = W.stop_levels(P, "S3", js[k], d[k], en[k], adr[k]); st[k] = s_; ok[k] &= ok_
            free, ex = W.S3_FREE, "X4"
        k = np.where(ok)[0]
        if k.size == 0: continue
        Wn = W.windows(P, js[k], d[k]); wk = W.walk(Wn, en[k], st[k], adr[k], ex, free=free)
        rr = ii[k]; out["ok"][rr] = True; out["d"][rr] = d[k]; out["entry"][rr] = en[k]
        for kk in EVK: out[kk][rr] = wk[kk]
        if recipe == "REF" and check is None and k.size > 50:      # the walk's X1 against asym_core.simulate HALF3_TRAIL on one evening
            sim = A.simulate(P, js[k], t + 1, en[k], st[k], exits=("HALF3_TRAIL",))
            dev = float(np.nanmax(np.abs(sim["gross"]["HALF3_TRAIL"] - wk["gross_R"])))
            check = {"evening": str(P.dates[t]), "trades": int(k.size), "max_abs_diff_R": dev, "agree": dev < 1e-9}
    out["risk_pct"] = out["r"] / out["entry"] * 100
    print(f"{recipe}: {int(out['ok'].sum())} trades ({time.time()-t0:.0f}s)", flush=True)
    return out, check


# ====================================================================================================== controls
def ctrl_means(T, t, key, x, ok, nk, min_n=3):
    kk = t[ok] * nk + key[ok]
    s = np.bincount(kk, weights=x[ok].astype(float), minlength=T * nk).reshape(T, nk); c = np.bincount(kk, minlength=T * nk).reshape(T, nk)
    with np.errstate(all="ignore"): return np.where(c >= min_n, s / np.maximum(c, 1), np.nan)


def controls(P, R, TR):
    T = P.T; z = np.zeros(R["t"].size, int); allok = np.ones(R["t"].size, bool)
    C = {}
    for y in ("x20", "fall20"):
        C[y] = {"ALL": ctrl_means(T, R["t"], z, R[y], allok, 1), "VOL": ctrl_means(T, R["t"], np.maximum(R["band"], 0), R[y], R["band"] >= 0, NB),
                "STR": ctrl_means(T, R["t"], np.maximum(R["dec"], 0), R[y], R["dec"] >= 0, 10)}
    for rc, tr in TR.items():
        C[rc] = {"ALL": ctrl_means(T, R["t"], z, tr["net_R"], tr["ok"], 1), "STR": ctrl_means(T, R["t"], np.maximum(R["dec"], 0), tr["net_R"], tr["ok"] & (R["dec"] >= 0), 10)}
    return C


def expected(C, R, y, kind, ii):
    t = R["t"][ii]
    if kind == "ALL": return C[y]["ALL"][t, 0]
    if kind == "VOL": return np.where(R["band"][ii] >= 0, C[y]["VOL"][t, np.maximum(R["band"][ii], 0)], np.nan)
    return np.where(R["dec"][ii] >= 0, C[y]["STR"][t, np.maximum(R["dec"][ii], 0)], np.nan)


def per_evening(t, x):
    ud = np.unique(t); return ud, np.bincount(t, weights=x)[ud]


def lift(C, R, y, kind, ii, with_range=True):
    e = expected(C, R, y, kind, ii); ok = np.isfinite(e); ii, e = ii[ok], e[ok]
    if ii.size == 0: return None
    t = R["t"][ii]; ud, o = per_evening(t, R[y][ii].astype(float)); _, ex = per_evening(t, e)
    if not with_range:
        return {"lift": r4(o.sum() / ex.sum()) if ex.sum() > 0 else None, "observed": int(o.sum()), "expected": r4(ex.sum()), "n": int(ii.size)}
    b = GC.boot_ratio(o, ex)
    if b is None: return {"lift": r4(o.sum() / ex.sum()) if ex.sum() > 0 else None, "observed": int(o.sum()), "expected": r4(ex.sum()), "n": int(ii.size), "p": 1.0, "note": "too few evenings for a range"}
    pb = A.boot(o - ex); b.update({"n": int(ii.size), "p": pb["p"] if pb else 1.0}); return b


def rate_stats(P, C, R, ii, t_late0):
    out = {"first_entries": int(ii.size)}
    if ii.size == 0: return out
    out["stocks"] = int(np.unique(R["j"][ii]).size); out["evenings"] = int(np.unique(R["t"][ii]).size)
    for y in ("x20", "fall20"):
        base = float(R[y][ii].mean()) * 100
        o = {"rate_pct": r4(base), "count": int(R[y][ii].sum())}
        for kind in ("ALL", "VOL", "STR"): o[f"lift_vs_{kind}"] = lift(C, R, y, kind, ii)
        late = ii[R["t"][ii] >= t_late0]; early = ii[R["t"][ii] < t_late0]
        o["early_lift_vs_STR"] = lift(C, R, y, "STR", early, False); o["late_lift_vs_STR"] = lift(C, R, y, "STR", late, False)
        o["by_state"] = {}
        for s in A.STATES:
            m = ii[R["state"][ii] == A.STATES.index(s)]
            o["by_state"][s] = {"n": int(m.size), "note": "too few"} if m.size < MIN_N else {**(lift(C, R, y, "STR", m, False) or {}), "rate_pct": r4(100 * R[y][m].mean())}
        if y == "x20" and R[y][ii].sum() > 0:
            per = {}
            for j in R["j"][ii][R[y][ii]]: per[j] = per.get(j, 0) + 1
            top = sorted(per, key=per.get, reverse=True)[:5]
            o["top5_stocks"] = [P.syms[j] for j in top]; o["top5_share_of_explosions_pct"] = r4(100 * sum(per[j] for j in top) / R[y][ii].sum())
        out[y] = o
    return out


def trade_stats(P, C, R, TR, rc, ii, t_late0):
    tr = TR[rc]; ii = ii[tr["ok"][ii]]; out = {"fills": int(ii.size)}
    if ii.size == 0: return out
    t = R["t"][ii]; nr = tr["net_R"][ii]; npct = tr["net_pct"][ii]; gp = tr["gross_pct"][ii]; js = R["j"][ii]
    cs = np.where(R["dec"][ii] >= 0, C[rc]["STR"][t, np.maximum(R["dec"][ii], 0)], np.nan); ca = C[rc]["ALL"][t, 0]
    xs, xa = nr - cs, nr - ca
    ud, s = per_evening(t, nr); _, c = per_evening(t, np.ones(t.size))
    out.update({"net_R_per_trade": r4(nr.mean()), "net_pct_per_trade": r4(npct.mean()), "median_risk_pct": r4(np.median(tr["risk_pct"][ii])),
                "win_rate_pct": r4(100 * (npct > 0).mean()), "net_R_per_day": A.boot(s / c)})
    okx = np.isfinite(xs)
    if okx.any():
        u2, s2 = per_evening(t[okx], xs[okx]); _, c2 = per_evening(t[okx], np.ones(okx.sum()))
        out["excess_vs_STR_per_trade"] = r4(xs[okx].mean()); out["excess_vs_STR_per_day"] = A.boot(s2 / c2)
    oka = np.isfinite(xa)
    if oka.any():
        u3, s3 = per_evening(t[oka], xa[oka]); _, c3 = per_evening(t[oka], np.ones(oka.sum()))
        out["excess_vs_ALL_per_trade"] = r4(xa[oka].mean()); out["excess_vs_ALL_per_day"] = A.boot(s3 / c3)
    per = {}
    for j, g in zip(js, gp): per[j] = per.get(j, 0.0) + g
    top = sorted(per, key=per.get, reverse=True)[:5]; keep = ~np.isin(js, top); tot = float(gp.sum())
    out["concentration"] = {"top5_stocks": [P.syms[j] for j in top], "top5_share_of_total_gross": r4(sum(per[j] for j in top) / tot) if tot > 0 else None,
                            "net_R_per_trade_without_top5": r4(nr[keep].mean()) if keep.any() else None,
                            "excess_vs_STR_per_trade_without_top5": r4(xs[keep & okx].mean()) if (keep & okx).any() else None, "distinct_stocks": len(per)}
    for nm, m in (("early", t < t_late0), ("late", t >= t_late0)):
        out[nm] = {"fills": int(m.sum()), "net_R_per_trade": r4(nr[m].mean()) if m.any() else None, "excess_vs_STR_per_trade": r4(xs[m & okx].mean()) if (m & okx).any() else None}
    out["by_state"] = {}
    for s_ in A.STATES:
        m = R["state"][ii] == A.STATES.index(s_)
        out["by_state"][s_] = {"fills": int(m.sum()), "note": "too few"} if m.sum() < MIN_N else {"fills": int(m.sum()), "net_R_per_trade": r4(nr[m].mean()),
                                                                                                  "excess_vs_STR_per_trade": r4(xs[m & okx].mean()) if (m & okx).any() else None}
    return out


def support(c):
    r = c["rates"]; x = r.get("x20") or {}; ls = x.get("lift_vs_STR") or {}; late = x.get("late_lift_vs_STR") or {}; ref = c["traded"]["REF"]
    ex = ref.get("excess_vs_STR_per_day"); w5 = (ref.get("concentration") or {}).get("excess_vs_STR_per_trade_without_top5")
    conds = {"1_lift_range_above_1_and_q": bool(ls.get("lo") is not None and ls["lo"] > 1 and c.get("q_bh") is not None and c["q_bh"] <= Q_FDR),
             "2_late_lift_above_1": bool(late.get("lift") is not None and late["lift"] > 1),
             "3_ref_excess_range_above_0": bool(ex and ex["lo"] > 0), "4_ref_excess_without_top5_above_0": bool(w5 is not None and w5 > 0),
             "5_first_entries_60plus": r["first_entries"] >= MIN_FE}
    return ("candidate for forward paper (not an edge)" if all(conds.values()) else "no support"), conds


# ====================================================================================================== placebo (industry)
def placebo(P, E, R, C, TR, lab, G, t0):
    sig = E["sig"]; out = {}
    DEC = {t: GC.strength_decile(E["RS"][t]) for t in sig}
    def stats(labs_by_t):
        gs_i, ss_i = [], []
        for t in sig:
            U = E["U"][t]; r60 = GC.ret_k(P.AC, t, 60); lb = labs_by_t(t)
            loo, co, full, cnt = GC._loo_mean(lb, r60, U, G); pct, _ = GC.group_pct(lb, loo, full, cnt, co, G)
            gs = U & np.isfinite(pct) & (pct > GC.TOP_Q); rs = E["RS"][t]
            ix = R["idx"][t][gs]; ix = ix[ix >= 0]; gs_i.append(ix)
            ix2 = R["idx"][t][gs & (rs >= GC.SS_CUT)]; ss_i.append(ix2[ix2 >= 0])
        gs_i, ss_i = np.concatenate(gs_i), np.concatenate(ss_i)
        def lf(ii):
            e = expected(C, R, "x20", "STR", ii); ok = np.isfinite(e); return float(R["x20"][ii][ok].sum() / e[ok].sum())
        def xs(rc, ii):
            tr = TR[rc]; ii = ii[tr["ok"][ii]]; cs = np.where(R["dec"][ii] >= 0, C[rc]["STR"][R["t"][ii], np.maximum(R["dec"][ii], 0)], np.nan)
            v = tr["net_R"][ii] - cs; return float(np.nanmean(v))
        return {"GROUP_STRONG_x20_lift_vs_STR": lf(gs_i), "SS_GS_x20_lift_vs_STR": lf(ss_i), "GROUP_STRONG_REF_excess_vs_STR_per_trade": xs("REF", gs_i),
                "GROUP_STRONG_WIDE_excess_vs_STR_per_trade": xs("WIDE", gs_i), "_n": int(gs_i.size)}
    real = stats(lambda t: lab)
    sh = {k: [] for k in real if not k.startswith("_")}
    for s in range(1, N_SHUF + 1):
        rng = np.random.default_rng(s); L = {t: GC.shuffle_within(lab, DEC[t], E["U"][t], rng) for t in sig}
        v = stats(lambda t: L[t])
        for k in sh: sh[k].append(v[k])
        if s % 50 == 0: print(f"  placebo {s} ({time.time()-t0:.0f}s)", flush=True)
    for k, xs in sh.items():
        xs = np.array(xs); lo, mid, hi = np.percentile(xs, [5, 50, 95]); rv = real[k]
        out[k] = {"real_all_member_rows": r4(rv), "placebo_p5": r4(lo), "placebo_p50": r4(mid), "placebo_p95": r4(hi),
                  "share_of_shuffles_at_or_above_real_pct": r4(100 * float((xs >= rv).mean())), "inside_middle_90": bool(lo <= rv <= hi)}
    out["_member_rows_real_GROUP_STRONG"] = real["_n"]; out["shuffles"] = N_SHUF
    return out


# ====================================================================================================== account
def account(P, E, R, TR, lanes, t0):
    T = P.T; sig = E["sig"]; u_last = T - 1; starts = [sig[i] for i in range(0, min(150, len(sig)), 15)]
    def basket(s):
        js = np.where(E["U"][s])[0]; e = s + 1; p0 = P.AO[e, js]; ok = np.isfinite(p0); last = p0.copy(); v = []
        for u in range(e, u_last + 1):
            c = P.AC[u, js]; last = np.where(np.isfinite(c), c, last); v.append(float(np.mean((last / p0)[ok])))
        v = np.array(v); vv = np.concatenate([[1.0], v]); pk = np.maximum.accumulate(vv)
        return {"names": int(ok.sum()), "return_pct": round(100 * (v[-1] - 1), 2), "max_drawdown_pct": round(100 * float(((vv - pk) / pk).min()), 2)}
    bench = {str(P.dates[s]): basket(s) for s in starts}
    out = {"starts": [str(P.dates[s]) for s in starts], "hold_every_stock": bench, "lanes": {}, "random_picks": {},
           "rules": "Rs 1,50,000; risk 1% of previous-close equity; <= 6 open; position <= 25% of equity; whole shares; no leverage; 0.20% per side; candidates on each fill session in strength order; pessimistic bound; marked at the store's last close (wave_core.Account)"}
    acc = W.Account(P.AC, eq0=EQ0, risk=RISK, max_open=6, cap=0.25)
    for rc in ("REF", "WIDE"):
        tr = TR[rc]
        wk = {k: (np.nan_to_num(tr[k], nan=-1).astype(int) if k in ("add_k", "half_k", "exit_k") else tr[k]) for k in ("add_k", "units_added", "add_px", "half_k", "half_px", "exit_k", "exit_px")}
        def mk(i, wk=wk, tr=tr):
            j, t = int(R["j"][i]), int(R["t"][i]); to = np.nanmedian(P.TO[max(0, t - 19):t + 1, j]); d = int(tr["d"][i])
            return {"j": j, "d": d, "t": t, "entry": float(tr["entry"][i]), "r": float(tr["r"][i]), "f": float(P.C[d, j] / P.AC[d, j]),
                    "rank": (-np.nan_to_num(E["RS"][t, j], nan=-1), -np.nan_to_num(to, nan=-1)), "events": W.trade_events(d, wk, i)}
        def by_day(trs):
            o = {}
            for x in sorted(trs, key=lambda z: z["rank"]): o.setdefault(x["d"], []).append(x)
            return o
        cache = {}
        def get(i):
            if i not in cache: cache[i] = mk(i)
            return cache[i]
        allok = np.where(tr["ok"])[0]; ctrl = {}
        for i in allok: ctrl.setdefault(int(tr["d"][i]), []).append(int(i))
        ends, dds = [], []
        for seed in range(1, N_RANDOM + 1):
            rng = np.random.default_rng(seed)
            def pick(u, ii, rng=rng):
                for i in rng.permutation(np.asarray(ii)): yield get(int(i))
            sr = acc.summary(acc.run(ctrl, sig[0] + 1, u_last, pick=pick)); ends.append(sr["return_pct"]); dds.append(sr["max_drawdown_pct"])
        ends = np.array(ends)
        out["random_picks"][rc] = {"runs": N_RANDOM, "return_pct": {str(q): round(float(np.percentile(ends, q)), 2) for q in (5, 25, 50, 75, 95)},
                                   "share_that_grew_pct": round(100 * float((ends > 0).mean()), 1), "max_drawdown_pct_median": round(float(np.median(dds)), 2)}
        print(f"random {rc}: median {out['random_picks'][rc]['return_pct']['50']} ({time.time()-t0:.0f}s)", flush=True)
        for name, ii in lanes.items():
            ii = ii[tr["ok"][ii]]; lane = [get(int(i)) for i in ii]
            res = acc.run(by_day(lane), sig[0] + 1, u_last); sm = acc.summary(res)
            per = {}
            for x in res["trades"]: per[x["j"]] = per.get(x["j"], 0.0) + x["pnl"]
            ranked = sorted(per, key=per.get, reverse=True)
            for k in (3, 5, 10):
                top = set(ranked[:k]); s2 = acc.summary(acc.run(by_day([z for z in lane if z["j"] not in top]), sig[0] + 1, u_last))
                sm[f"without_top{k}"] = {"removed": [P.syms[j] for j in ranked[:k]], "return_pct": s2["return_pct"], "max_drawdown_pct": s2["max_drawdown_pct"]}
            runs = []
            for s in starts:
                s3 = acc.summary(acc.run(by_day([z for z in lane if z["t"] >= s]), s + 1, u_last))
                runs.append({"start": str(P.dates[s]), "return_pct": s3["return_pct"], "max_drawdown_pct": s3["max_drawdown_pct"], "trades": s3["trades"], "hold_every_stock_pct": bench[str(P.dates[s])]["return_pct"]})
            rr = [z["return_pct"] for z in runs]
            sm["start_dates"] = {"runs": runs, "median_pct": float(np.median(rr)), "best_pct": max(rr), "worst_pct": min(rr), "worst_drawdown_pct": min(z["max_drawdown_pct"] for z in runs),
                                 "starts_beating_hold": sum(1 for z in runs if z["return_pct"] > z["hold_every_stock_pct"])}
            sm["share_of_random_runs_ending_lower_pct"] = round(100 * float((ends < sm["return_pct"]).mean()), 1); sm["lane_trades_offered"] = len(lane)
            out["lanes"].setdefault(name, {})[rc] = sm
            print(f"ACCOUNT {name} {rc}: {sm['return_pct']}% dd {sm['max_drawdown_pct']} trades {sm['trades']} ({time.time()-t0:.0f}s)", flush=True)
    return out


# ====================================================================================================== description
def describe(P, E, R, F, MEM, GD, names, sig):
    T = P.T; out = {"by_state": {}, "persistence": {}}
    def gpct(t):
        g = GD.get(t)
        if g is None: return None
        cnt = (g["n60"] >= GC.MIN_MEMBERS) & np.isfinite(g["full60"]); v = np.sort(g["full60"][cnt]); Gc = cnt.sum()
        pct = np.where(cnt, 100.0 * (1 + np.searchsorted(v, g["full60"], side="left")) / max(Gc, 1), np.nan)
        return pct, cnt, g
    for s in A.STATES:
        ts = [t for t in sig if E["STATE"][t] == s]; a = b = 0
        for t in ts:
            x = gpct(t)
            if x is None: continue
            pct, cnt, g = x; top = cnt & (pct > GC.TOP_Q)
            a += bool(top.any()); b += bool((top & (g["full60"] > 0) & (g["full_breadth"] >= 50)).any())
        out["by_state"][s] = {"evenings": len(ts), "with_a_top_fifth_industry": a, "with_a_top_fifth_industry_up_over_60_sessions_breadth_50plus": b}
    for lag in (20, 60):
        kept = tot = 0
        for t in sig:
            if t + lag > T - 1: continue
            x0, x1 = gpct(t), gpct(t + lag)
            if x0 is None or x1 is None: continue
            top0 = x0[1] & (x0[0] > GC.TOP_Q) & x1[1]; top1 = x1[1] & (x1[0] > GC.TOP_Q)
            tot += int(top0.sum()); kept += int((top0 & top1).sum())
        out["persistence"][f"after_{lag}"] = {"top_fifth_industry_evenings": tot, "still_top_fifth_pct": r4(100 * kept / tot) if tot else None, "chance_pct": 20.0}
    t = T - 1; x = gpct(t); xb = GD.get(t - 10)
    pct, cnt, g = x; order = [i for i in np.argsort(-np.nan_to_num(pct, nan=-1)) if cnt[i]]
    def row(i):
        th = None
        if xb is not None and xb["n60"][i] >= GC.MIN_MEMBERS: th = r4(g["full_breadth"][i] - xb["full_breadth"][i])
        return {"industry": names[i], "members": int(g["n60"][i]), "r20_pct": r4(100 * g["full20"][i]), "r60_pct": r4(100 * g["full60"][i]),
                "breadth_pct": r4(g["full_breadth"][i]), "thrust_points": th, "rank_pct": r4(pct[i])}
    out["evening"] = str(P.dates[t]); out["state"] = E["STATE"].get(t); out["industries_counting"] = int(cnt.sum())
    out["strongest5"] = [row(i) for i in order[:5]]; out["weakest5"] = [row(i) for i in order[::-1][:5]]
    tonight = {}
    for c, m in list(MEM.items()) + [("STOCK_STRONG", None)]:
        mm = (E["U"][t] & (E["RS"][t] >= GC.SS_CUT)) if m is None else m[t]
        js = np.where(mm)[0]; js = js[np.argsort(-np.nan_to_num(E["RS"][t, js], nan=-1))]
        tonight[c] = {"count": int(js.size), "names": [P.syms[j] for j in js]}
    out["cells_tonight"] = tonight
    out["note"] = "description only: names are not picks and carry no verdict"
    return out


# ====================================================================================================== diagnostic (added AFTER seeing the registered results)
def diagnostic(P, E, R, C, TR, MEM, ss, FE, t_from, t_late0):
    """POST-REGISTRATION. The registered control is every universe row; the cells are first entries. Seeing SN_GN (the 'nothing special'
    cell) at a lift well above 1, this reads (a) every headline cell on ALL its member rows (no first-entry rule, like-for-like with the
    control) and (b) first entries split by whether the stock was in the universe on each of the 20 evenings before (seasoned) or not."""
    sig = set(E["sig"]); T = P.T
    seasoned = np.zeros((T, P.N), bool)
    for t in E["sig"]: seasoned[t] = np.all(E["U"][t - 20:t], axis=0)
    out = {"note": "added after the registered results were seen; not part of the registered support rule", "all_member_rows": {}, "first_entries_by_seasoning": {}}
    for c in list(GC.HEADLINE_CELLS) + ["STOCK_STRONG"]:
        m = ss if c == "STOCK_STRONG" else MEM[c]
        ii = R["idx"][m]; ii = np.sort(ii[ii >= 0])
        out["all_member_rows"][c] = {"rows": int(ii.size), "x20_lift_vs_STR": lift(C, R, "x20", "STR", ii), "fall20_lift_vs_STR": lift(C, R, "fall20", "STR", ii, False),
                                     "REF": {k: v for k, v in trade_stats(P, C, R, TR, "REF", ii, t_late0).items() if k in ("fills", "net_R_per_trade", "excess_vs_STR_per_trade", "excess_vs_STR_per_day")},
                                     "WIDE": {k: v for k, v in trade_stats(P, C, R, TR, "WIDE", ii, t_late0).items() if k in ("fills", "net_R_per_trade", "excess_vs_STR_per_trade", "excess_vs_STR_per_day")}}
        fe = FE[(None, "STOCK_STRONG")] if c == "STOCK_STRONG" else FE[("industry", c)]
        d = {}
        for nm, sm in (("seasoned", fe & seasoned), ("new_to_the_list", fe & ~seasoned)):
            jj = R["idx"][sm]; jj = np.sort(jj[jj >= 0])
            d[nm] = {"first_entries": int(jj.size), "x20_lift_vs_STR": lift(C, R, "x20", "STR", jj, False),
                     "REF_excess_vs_STR_per_trade": trade_stats(P, C, R, TR, "REF", jj, t_late0).get("excess_vs_STR_per_trade")}
        out["first_entries_by_seasoning"][c] = d
    allii = np.arange(R["t"].size); sea = seasoned[R["t"], R["j"]]
    out["all_rows_by_seasoning"] = {"seasoned_share_pct": r4(100 * sea.mean()), "seasoned_x20_lift_vs_STR": lift(C, R, "x20", "STR", allii[sea], False),
                                    "new_x20_lift_vs_STR": lift(C, R, "x20", "STR", allii[~sea], False)}
    return out


# ====================================================================================================== main
def main():
    t0 = time.time(); started = datetime.now(timezone.utc)
    if md5(PREREG) != PREREG_MD5: raise SystemExit(f"{PREREG.name} changed since registration (md5 {md5(PREREG)} != {PREREG_MD5}): not running")
    pm = datetime.fromtimestamp(PREREG.stat().st_mtime, timezone.utc)
    P = PF.load_panel(); T = P.T; print(f"panel {T}x{P.N} {P.dates[0]}..{P.dates[-1]} ({time.time()-t0:.0f}s)", flush=True)
    tax, themes, tax_date = BCD.taxonomy(); LB, multi = GC.labels_from_taxonomy(P.syms, tax, themes)
    E = evenings(P, t0); sig = E["sig"]; t_late0 = sig[int(len(sig) * SPLIT)]; t_from = E["tf"] - 20
    ev = X.events(P); R = build_rows(P, E, ev, t0)
    TR, checks = {}, {}
    for rc in RECIPES: TR[rc], checks[rc] = trades(P, R, rc, t0)
    C = controls(P, R, TR)
    # ---- membership and cells per level
    FEAT, MEMS, FE, GDS = {}, {}, {}, {}
    for lvl in GC.LEVELS:
        lab, names = LB[lvl]; F, MEM, GD = level_features(P, E, lab, len(names), t_from, T - 1, keep=("pct60",))
        FEAT[lvl], MEMS[lvl], GDS[lvl] = F, MEM, GD
        for c, m in MEM.items():
            m2 = m.copy(); m2[:t_from] = False; FE[(lvl, c)] = K.first_entry(m2, t_from)
        print(f"level {lvl}: {len(names)} groups ({time.time()-t0:.0f}s)", flush=True)
    ss = np.zeros((T, P.N), bool)
    for t in range(t_from, T):
        if t in E["STATE"]: ss[t] = E["U"][t] & (E["RS"][t] >= GC.SS_CUT)
    FE[(None, "STOCK_STRONG")] = K.first_entry(ss, t_from)
    # ---- coverage
    rows_n = R["t"].size; cov = {}
    first = np.where(np.isfinite(P.C).any(axis=0), np.argmax(np.isfinite(P.C), axis=0), T)
    for lvl in GC.LEVELS:
        lab = LB[lvl][0][R["j"]]; pc = FEAT[lvl]["pct60"][R["t"], R["j"]]
        cov[lvl] = {"groups": len(LB[lvl][1]), "share_with_label_pct": r4(100 * (lab >= 0).mean()), "share_with_counting_group_pct": r4(100 * np.isfinite(pc).mean()),
                    "groups_counting_on_last_evening": int(sum(1 for g in range(len(LB[lvl][1])) if GDS[lvl].get(T - 1) is not None and GDS[lvl][T - 1]["n60"][g] >= GC.MIN_MEMBERS))}
    t_new = next(i for i, d in enumerate(P.dates) if str(d) > NEW_SYMBOL_AFTER); new_sym = first >= t_new
    in_map = np.array([s in tax for s in P.syms])
    coverage = {"universe_rows_signal_evenings": int(rows_n), "levels": cov, "stocks_in_two_or_more_themes": multi, "taxonomy_session": tax_date,
                "universe_rows_symbol_not_in_map_pct": r4(100 * (~in_map[R["j"]]).mean()), "universe_symbols_not_in_map": int(np.unique(R["j"][~in_map[R["j"]]]).size),
                "symbols_first_print_after_2025_06_30": int(new_sym.sum()), "of_them_in_universe_on_a_signal_evening": int(np.unique(R["j"][new_sym[R["j"]]]).size),
                "their_share_of_universe_rows_pct": r4(100 * new_sym[R["j"]].mean()),
                "note": "membership is the 8 Nov 2026 map (today_slice.json, super_themes.json) applied to every past evening"}
    # ---- cells
    out_cells = {}; order = cell_list(); ps, ps2 = [], []
    ALL_ii = np.arange(rows_n)
    for (lvl, c) in order:
        fe = FE[(lvl, c)]; ii = R["idx"][fe]; ii = np.sort(ii[ii >= 0])
        rec = {"level": lvl or "none", "cell": c, "words": GC.WORDS[c], "rates": rate_stats(P, C, R, ii, t_late0),
               "traded": {rc: trade_stats(P, C, R, TR, rc, ii, t_late0) for rc in RECIPES}}
        out_cells[cid(lvl, c)] = rec
        ls = (rec["rates"].get("x20") or {}).get("lift_vs_STR") or {}; ps.append(ls.get("p", 1.0) if ls else 1.0)
        ex = rec["traded"]["REF"].get("excess_vs_STR_per_day"); ps2.append(ex["p"] if ex else 1.0)
    qs, qs2 = A.bh(np.array(ps)), A.bh(np.array(ps2))
    for k, (lvl, c) in enumerate(order):
        rec = out_cells[cid(lvl, c)]; rec["p_primary"] = ps[k]; rec["q_bh"] = r4(qs[k]); rec["q_bh_secondary_ref_excess"] = r4(qs2[k])
        rec["support"], rec["support_conditions"] = support(rec)
    allrec = {"rates": rate_stats(P, C, R, ALL_ii, t_late0), "traded": {rc: trade_stats(P, C, R, TR, rc, ALL_ii, t_late0) for rc in RECIPES}, "note": "every universe row; no first-entry rule; reference"}
    print(f"cells done; q<=0.10: {int((qs <= Q_FDR).sum())} ({time.time()-t0:.0f}s)", flush=True)
    # ---- sensitivity: symbols first printed after 2025-06-30 removed from groups and cells (industry headline)
    lab_s = LB["industry"][0].copy(); lab_s[new_sym] = -1
    _, MEM_s, _ = level_features(P, E, lab_s, len(LB["industry"][1]), t_from, T - 1, keep=())
    sens = {}
    for c in list(GC.HEADLINE_CELLS) + ["STOCK_STRONG"]:
        if c == "STOCK_STRONG": m2 = ss.copy(); m2[:, new_sym] = False
        else: m2 = MEM_s[c].copy(); m2[:t_from] = False
        fe = K.first_entry(m2, t_from); ii = R["idx"][fe]; ii = np.sort(ii[ii >= 0])
        sens[c] = {"first_entries": int(ii.size), "x20_lift_vs_STR": lift(C, R, "x20", "STR", ii), "fall20_lift_vs_STR": lift(C, R, "fall20", "STR", ii, False),
                   "REF_excess_vs_STR_per_day": trade_stats(P, C, R, TR, "REF", ii, t_late0).get("excess_vs_STR_per_day"),
                   "WIDE_excess_vs_STR_per_day": trade_stats(P, C, R, TR, "WIDE", ii, t_late0).get("excess_vs_STR_per_day")}
    print(f"sensitivity done ({time.time()-t0:.0f}s)", flush=True)
    # ---- placebo
    plc = placebo(P, E, R, C, TR, LB["industry"][0], len(LB["industry"][1]), t0)
    # ---- account: two best ranked headline cells + STOCK_STRONG
    cand = [c for c in ("SS_GS", "SS_GN", "SN_GS", "SN_GN", "GROUP_WEAK", "LEADER_IN_LEADER", "LAGGARD_IN_LEADER", "LEADER_IN_LAGGARD", "GROUP_THRUST", "RISING_STRENGTH")
            if out_cells[f"industry|{c}"]["traded"]["REF"]["fills"] >= MIN_FE]
    def rk(c):
        e = out_cells[f"industry|{c}"]["traded"]["REF"].get("excess_vs_STR_per_day"); return (0 if (e and e["lo"] > 0) else 1, -(e["mean"] if e else -1e9))
    ranking = sorted(cand, key=rk); best = ranking[:2]
    lanes = {}
    for c in best + ["STOCK_STRONG"]:
        fe = FE[("industry", c)] if c != "STOCK_STRONG" else FE[(None, "STOCK_STRONG")]; ii = R["idx"][fe]; lanes[c] = np.sort(ii[ii >= 0])
    acct = account(P, E, R, TR, lanes, t0); acct["ranking"] = ranking; acct["lanes_chosen"] = best + ["STOCK_STRONG"]
    # ---- description
    desc = describe(P, E, R, FEAT["industry"], MEMS["industry"], GDS["industry"], LB["industry"][1], sig)
    dg = diagnostic(P, E, R, C, TR, MEMS["industry"], ss, FE, t_from, t_late0)
    meta = {"built_by": "tools/research/rs_group_strength.py", "core": "web/tools/group_core.py (tests web/tools/test_group_core.py)", "prereg": "design/RS_GROUP_STRENGTH_PREREG_2026-11-16.md",
            "prereg_md5": PREREG_MD5, "prereg_modified_utc": pm.strftime("%Y-%m-%dT%H:%M:%SZ"), "run_started_utc": started.strftime("%Y-%m-%dT%H:%M:%SZ"), "prereg_predates_run": pm < started,
            "status": EXPL, "loader": f"{PF.PRICE_LOADER}.load_panel", "store": f"{P.dates[0]}..{P.dates[-1]} ({T} sessions)",
            "signal_evenings": f"{P.dates[sig[0]]}..{P.dates[sig[-1]]} ({len(sig)})", "late_from": P.dates[t_late0], "early_evenings": int(sum(1 for t in sig if t < t_late0)),
            "late_evenings": int(sum(1 for t in sig if t >= t_late0)), "universe_rows": int(rows_n), "recipes": RECIPES, "walk_check": checks,
            "cells_tested": len(order), "fdr": {"q": Q_FDR, "primary": "explosion-within-20 lift against same-strength stocks, one-sided p (asym_core.boot on per-evening observed minus expected)",
                                                "cells_q_le_0.10": int((qs <= Q_FDR).sum()), "secondary": "REF excess over same-strength per day", "secondary_cells_q_le_0.10": int((qs2 <= Q_FDR).sum())},
            "candidates_for_forward_paper": [k for k, v in out_cells.items() if v["support"].startswith("candidate")],
            "asym_core_md5": md5(ROOT / "web" / "tools" / "asym_core.py"), "combo_core_md5": md5(ROOT / "web" / "tools" / "combo_core.py"),
            "wave_core_md5": md5(ROOT / "web" / "tools" / "wave_core.py"), "explosion_core_md5": md5(ROOT / "web" / "tools" / "explosion_core.py"),
            "group_core_md5": md5(ROOT / "web" / "tools" / "group_core.py"),
            "statistics": "per day = mean over signal evenings of that evening's trades; 90% ranges: 10-session blocks of evenings, 2,000 draws, seed 11; lifts re-computed as ratios on each draw (group_core.boot_ratio)"}
    out = {"_meta": meta, "coverage": coverage, "all_rows": allrec, "cells": out_cells, "sensitivity_new_symbols_removed": sens, "placebo": plc, "account": acct, "description": desc, "diagnostic_after_registration": dg}
    meta["runtime_s"] = round(time.time() - t0)
    OUT.write_text(json.dumps(out, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    print(f"wrote {OUT} ({time.time()-t0:.0f}s)")


if __name__ == "__main__":
    main()
