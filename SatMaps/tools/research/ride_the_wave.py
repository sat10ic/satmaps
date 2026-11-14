#!/usr/bin/env python3
"""Ride the wave (14 Nov 2026): can entry and exit management ride the big moves of volatile pools with smaller losses?
Registered in design/RIDE_THE_WAVE_PREREG_2026-11-14.md BEFORE this script was run; the script checks that file's md5 and refuses to
run if it changed. Every result is EXPLORATORY (the window has been looked at many times); nothing can be tiered; no recipe is an edge.

  Part 1  the map: path order, excursions, the rider's pullback, time to move, the day of the fall, by market state (descriptive)
  Part 2  96 management recipes (4 entries x 3 stops x 4 exits x 2 add-ons) on 6 pools = 576 cells, BH FDR over all of them
  Part 3  Rs 1.5 lakh account for the reference cell and the three best-ranked cells of C3R and OWNER_COMBO

Loader: tools/research/chain_fix_rerun.load_panel_chainfix (stalk_core.load_panel with the adjusted chain carried across missing
sessions; frozen files untouched). Reproduction of study 3 (C3R / OWNER_COMBO on E1 S1 X1 A0) runs first on stalk_core.load_panel.
Reuses unchanged: stalk_core.score_day, asym_core (universe screens, apply_bounds, boot, bh, rank inputs), explosion_core (events,
precompute, universe_mask, day_features), combo_core (context, evening_flags, pool_member, first_entry, standing_order, adr_band,
moving_average), poly_core.overlays, combo_factors.jl / FEEDS. New rules: web/tools/wave_core.py (tests web/tools/test_wave_core.py).
Writes design/data/ride_the_wave.json. Usage, from SatMaps/: BHAV=<folder> python3 tools/research/ride_the_wave.py
"""
import hashlib, json, sys, time, warnings
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(ROOT / "tools" / "research"))
import stalk_core
from stalk_core import score_day, DATA
from chain_fix_rerun import load_panel_chainfix
import asym_core as A
import explosion_core as X
import combo_core as K
import combo_factors as CF
import poly_core as PC
import wave_core as W
warnings.simplefilter("ignore", RuntimeWarning)

PREREG = ROOT / "design" / "RIDE_THE_WAVE_PREREG_2026-11-14.md"
PREREG_MD5 = "b489fdef9e38c40eb0f8989e05996fcd"
OUT = DATA / "ride_the_wave.json"
EXPL = "EXPLORATORY: this window has been looked at many times and the pools were chosen after seeing it; cannot be tiered; not an edge; only forward paper judges"
POOLS = ("C3R", "OWNER_COMBO", "MOTION_20", "DAY_TWO", "JUST_EXPLODED", "ALL_VOLATILE")
POOL_WORDS = {"C3R": "3+ days of +10% in 250 sessions, none in the last five (study 3)",
              "OWNER_COMBO": "stage 1 or early stage 2 + C3R + delivery footprint (study 3)",
              "MOTION_20": "in motion, up 20%+ in 5 sessions (study 1 row, poly_core overlay)",
              "DAY_TWO": "up 7%+ today on 3x volume, close near the high, not locked (study 2 S5)",
              "JUST_EXPLODED": "last 10%+ day 2-5 sessions ago (study 2 sign)",
              "ALL_VOLATILE": "control pool: normal day in the top fifth of the universe that evening"}
REPRO = {"C3R": (166, -0.018), "OWNER_COMBO": (94, 0.034)}
SPLIT, MIN_FILLS, MIN_MAP, Q_FDR = 0.6, 30, 30, 0.10
RISKS = (0.005, 0.01, 0.02); N_RANDOM = 200; EQ0 = 150000.0
NB = len(K.ADR_BANDS) - 1


def r4(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 4)


def md5(p): return hashlib.md5(Path(p).read_bytes()).hexdigest()


# ====================================================================================================== evenings, pools, rows
def build(P, t0, pools=POOLS):
    T, N = P.T, P.N; cap = T - 1 - 39 - K.VALID
    ev = X.events(P); Xc = X.precompute(P, ev)
    C = K.context(P, Xc, CF.jl(CF.FEEDS / "deals.jsonl"), CF.jl(CF.FEEDS / "insider.jsonl"))
    MEM = {p: np.zeros((T, N), bool) for p in pools}; U_all = np.zeros((T, N), bool); STATE = {}; RS = np.full((T, N), np.nan)
    for t in range(K.T_STAGE0, T):
        S = score_day(P, t)
        if S is None: continue
        STATE[t] = S["state"]; RS[t] = S["rs"]
        if t > cap: continue
        U = X.universe_mask(P, t, S); U_all[t] = U
        f, _ = K.evening_flags(P, t, S, U, C)
        if "C3R" in pools: MEM["C3R"][t] = f["C3R"]
        if "OWNER_COMBO" in pools: MEM["OWNER_COMBO"][t] = K.pool_member(f, "OWNER_COMBO")
        if any(p in pools for p in ("MOTION_20", "DAY_TWO", "JUST_EXPLODED")):
            fd = X.day_features(P, t, S, U, Xc, ev); ty = A.stock_types(P, t, S, Xc.first); ov = PC.overlays(fd, ty)
            for p in ("MOTION_20", "DAY_TWO", "JUST_EXPLODED"):
                if p in pools: MEM[p][t] = ov[p] & U
        if "ALL_VOLATILE" in pools:
            a = S["adr"]; ua = a[U & np.isfinite(a)]
            if ua.size: MEM["ALL_VOLATILE"][t] = U & np.isfinite(a) & (a >= np.percentile(ua, 80))
        if t % 50 == 0: print(f"  t={t} {P.dates[t]} ({time.time()-t0:.0f}s)", flush=True)
    EVT = {}
    for p in pools:
        m = MEM[p].copy(); m[:K.T_STAGE0] = False; EVT[p] = K.first_entry(m, K.T_STAGE0)
    ev_days = [t for t in range(K.T_STAGE0 + K.GAP, cap + 1) if t in STATE]
    ADR = W.adr_all(P)
    tt, jj = [], []
    for t in ev_days:
        js = np.where(U_all[t])[0]; tt.append(np.full(js.size, t)); jj.append(js)
    rows = {"t": np.concatenate(tt), "j": np.concatenate(jj)}
    rows["adr"] = ADR[rows["t"], rows["j"]]; rows["band"] = K.adr_band(rows["adr"])
    rows["state"] = np.array([A.STATES.index(STATE[t]) for t in rows["t"]])
    rows["first"] = {p: EVT[p][rows["t"], rows["j"]] for p in pools}
    return dict(cap=cap, STATE=STATE, RS=RS, EVT=EVT, ev_days=ev_days, ADR=ADR, rows=rows, U_all=U_all)


# ====================================================================================================== entries and walks
def entries(P, B, ekind, skind, VX=None, M10=None, M20=None):
    """trades of recipe (ekind, skind) for every universe row: dict over trades (row index, d, entry, stop, adr, dec, f)"""
    rows = B["rows"]; ADR = B["ADR"]; out = {k: [] for k in ("row", "d", "entry", "stop", "adr", "dec")}
    tt = rows["t"]; order = np.argsort(tt, kind="stable"); ri_all = np.arange(tt.size)
    for t in np.unique(tt):
        ri = ri_all[tt == t]; js = rows["j"][ri]; adr_t = rows["adr"][ri]
        if ekind == "E1": e = W.entry_e1(P, int(t), js, adr_t, skind)
        elif ekind == "E2": e = W.entry_e2(P, int(t), js, adr_t)
        elif ekind == "E3": e = W.entry_e3(P, int(t), js, ADR, VX)
        else: e = W.entry_e4(P, int(t), js, ADR, M10, M20)
        ok = e["ok"]
        if e.get("stop") is not None: st = e["stop"]
        else:
            st = np.full(js.size, np.nan); ii = np.where(ok)[0]
            if ii.size:
                s_, ok_ = W.stop_levels(P, skind, js[ii], e["d"][ii], e["entry"][ii], e["adr"][ii]); st[ii] = s_; ok[ii] &= ok_
        ii = np.where(ok)[0]
        for k, v in (("row", ri), ("d", e["d"]), ("entry", e["entry"]), ("stop", st), ("adr", e["adr"]), ("dec", e["dec"])): out[k].append(np.asarray(v)[ii])
    o = {k: np.concatenate(v) for k, v in out.items()}
    o["row"] = o["row"].astype(int); o["d"] = o["d"].astype(int); o["dec"] = o["dec"].astype(int); o["j"] = rows["j"][o["row"]]
    o["f"] = P.C[o["d"], o["j"]] / P.AC[o["d"], o["j"]]
    return o


def run_walks(P, TT, ekind, skind, keep_events=False, only=None):
    """walk every exit x add-on (x bounds for E1) over the trades TT. Returns {(x, a, bound): walk output (stats fields)}."""
    Wn = W.windows(P, TT["j"], TT["d"]); free = W.S3_FREE if skind == "S3" else 0; res = {}
    for x in W.EXITS:
        for a in W.ADDS:
            for b in (("p", "o") if ekind == "E1" else ("p",)):
                if only is not None and (x, a, b) not in only: continue
                wk = W.walk(Wn, TT["entry"], TT["stop"], TT["adr"], x, add=(a == "A1"), free=free, opt=(b == "o"))
                keys = ("net_R", "net_pct", "gross_pct", "gross_R", "r") + (("units_added", "add_k", "add_px", "half_k", "half_px", "exit_k", "exit_px") if keep_events else ())
                res[(x, a, b)] = {k: wk[k] for k in keys}
    return res


# ====================================================================================================== reproduction (study 3)
def reproduce(t0):
    P0 = stalk_core.load_panel(); print(f"reproduction panel {P0.T}x{P0.N} ({time.time()-t0:.0f}s)", flush=True)
    B = build(P0, t0, pools=("C3R", "OWNER_COMBO"))
    TT = entries(P0, B, "E1", "S1"); wk = run_walks(P0, TT, "E1", "S1", only={("X1", "A0", "p"), ("X1", "A0", "o")})
    out = {}
    for p, (n_, net_) in REPRO.items():
        sel = B["rows"]["first"][p][TT["row"]]
        x = wk[("X1", "A0", "p")]["net_R"][sel]; xo = wk[("X1", "A0", "o")]["net_R"][sel]
        out[p] = {"study3_trades": n_, "study3_net_R_per_trade": net_, "here_trades": int(sel.sum()), "here_net_R_per_trade": r4(x.mean()),
                  "here_optimistic": r4(xo.mean()), "match": int(sel.sum()) == n_ and abs(x.mean() - net_) <= 0.0006}
    del P0
    return out


# ====================================================================================================== Part 1
def dec(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if x.size == 0: return {"n": 0}
    q = np.percentile(x, np.arange(10, 100, 10))
    return {"n": int(x.size), "mean": r4(x.mean()), **{f"p{10 * (i + 1)}": r4(v) for i, v in enumerate(q)}}


def pct(m, base):
    base = np.asarray(base, bool); m = np.asarray(m, bool)
    return r4(100 * (m & base).sum() / base.sum()) if base.sum() else None


def map_summary(M, sel):
    n = int(sel.sum())
    if n < MIN_MAP: return {"entries": n, "note": "too few"}
    w = M["winner20"] & sel; f = M["faller15"] & sel; big = (M["mfe_pct"] >= 30) & sel
    a = {"entries": n, "winners_close20": int(w.sum()), "winners_share_pct": pct(w, sel), "fallers_close15": int(f.sum()), "fallers_share_pct": pct(f, sel)}
    for p_ in (8, 10, 15):
        a[f"winners_first_down{p_}_pct"] = pct(M[f"down{p_}_before20"], w); a[f"winners_down{p_}_same_session_pct"] = pct(M[f"down{p_}_same20"], w)
        a[f"all_entries_ever_down{p_}_pct"] = pct(M[f"down{p_}_any"], sel)
    for p_ in (10, 20):
        a[f"fallers_first_up{p_}_pct"] = pct(M[f"up{p_}_beforef"], f); a[f"fallers_up{p_}_same_session_pct"] = pct(M[f"up{p_}_samef"], f)
        a[f"all_entries_ever_up{p_}_pct"] = pct(M[f"up{p_}_any"], sel)
    upw = M["up_at_end"] & sel; dn = ~M["up_at_end"] & sel
    b = {k: {"all": dec(M[k][sel]), "winners_up_at_end": dec(M[k][upw]), "losers_down_at_end": dec(M[k][dn])} for k in ("mfe_pct", "mae_pct", "mfe_adr", "mae_adr")}
    c = {"big_winners_mfe30": int(big.sum())}
    if big.sum() >= MIN_MAP:
        for k in ("pullback_close_pct", "pullback_low_pct", "pullback_close_adr", "pullback_low_adr", "peak_k"): c[k] = dec(M[k][big])
    else: c["note"] = "too few"
    r10 = (M["k10"] >= 0) & sel; r20 = (M["k20"] >= 0) & sel
    d = {"reached_close10": int(r10.sum()), "sessions_to_close10": dec(M["k10"][r10]), "reached_close20": int(r20.sum()), "sessions_to_close20": dec(M["k20"][r20]),
         "winners_under3_after5_pct": pct(M["c4_under3"], w), "winners_under3_after10_pct": pct(M["c9_under3"], w),
         "all_under3_after5_pct": pct(M["c4_under3"], sel), "all_under3_after10_pct": pct(M["c9_under3"], sel)}
    e = {"fallers": int(f.sum()), "with_gapdown5_pct": pct(M["gapdown5_to_fall"], f), "grind_pct": r4(100 - pct(M["gapdown5_to_fall"], f)) if f.sum() else None,
         "crossed_minus15_on_a_gap_pct": pct(M["fall_crossed_on_gap"], f)}
    return {"a_path_order": a, "b_excursions": b, "c_rider_pullback": c, "d_time": d, "e_fall_day": e}


def part1(P, B):
    rows = B["rows"]; out = {}
    js_all = rows["j"]; d_all = rows["t"] + 1
    for p in POOLS:
        sel_r = np.where(rows["first"][p])[0]
        js = js_all[sel_r]; d = d_all[sel_r]
        ok = np.array([W.fillable_open(P, int(dd), [int(j)])[0] for dd, j in zip(d, js)], bool)
        ri = sel_r[ok]; Wn = W.windows(P, js[ok], d[ok]); entry = Wn["O"][:, W.LB]
        M = W.path_measures(Wn, entry, rows["adr"][ri])
        allsel = np.ones(ri.size, bool); st = rows["state"][ri]
        o = {"first_entries": int(sel_r.size), "not_fillable_next_open": int((~ok).sum()), "whole": map_summary(M, allsel),
             "by_state": {s: map_summary(M, st == A.STATES.index(s)) for s in A.STATES}}
        o["chart_series"] = {"deciles": [f"p{k}" for k in range(10, 100, 10)],
                             "best_gain_pct_winners": [o["whole"]["b_excursions"]["mfe_pct"]["winners_up_at_end"].get(f"p{k}") for k in range(10, 100, 10)] if "b_excursions" in o["whole"] else None,
                             "best_gain_pct_losers": [o["whole"]["b_excursions"]["mfe_pct"]["losers_down_at_end"].get(f"p{k}") for k in range(10, 100, 10)] if "b_excursions" in o["whole"] else None,
                             "worst_loss_pct_winners": [o["whole"]["b_excursions"]["mae_pct"]["winners_up_at_end"].get(f"p{k}") for k in range(10, 100, 10)] if "b_excursions" in o["whole"] else None,
                             "worst_loss_pct_losers": [o["whole"]["b_excursions"]["mae_pct"]["losers_down_at_end"].get(f"p{k}") for k in range(10, 100, 10)] if "b_excursions" in o["whole"] else None}
        out[p] = o
        a = o["whole"].get("a_path_order", {})
        print(f"P1 {p}: {ri.size} entries; winners {a.get('winners_close20')} first-down10 {a.get('winners_first_down10_pct')}%; fallers {a.get('fallers_close15')} first-up10 {a.get('fallers_first_up10_pct')}%", flush=True)
    return out


# ====================================================================================================== Part 2
def day_series(tt, x):
    ud = np.unique(tt); s = np.bincount(tt, weights=x); c = np.bincount(tt)
    return s[ud] / c[ud], ud


def control_means(T, tt, band, x):
    ok = band >= 0; kk = tt[ok] * NB + band[ok]
    sb = np.bincount(kk, weights=x[ok], minlength=T * NB).reshape(T, NB); cb = np.bincount(kk, minlength=T * NB).reshape(T, NB)
    with np.errstate(all="ignore"): return np.where(cb >= 3, sb / np.maximum(cb, 1), np.nan)


def cell_stats(P, B, TT, wk, sel, CTRLp, CTRLr, t_late0, wko=None):
    rows = B["rows"]; idx = np.where(sel)[0]; n = idx.size
    out = {"fills": int(n)}
    if n == 0: return out
    tt = rows["t"][TT["row"][idx]]; band = rows["band"][TT["row"][idx]]; st = rows["state"][TT["row"][idx]]; js = TT["j"][idx]
    nr, np_, gp, gr = wk["net_R"][idx], wk["net_pct"][idx], wk["gross_pct"][idx], wk["gross_R"][idx]
    win = np_ > 0; los = ~win
    out.update({"win_rate_pct": r4(100 * win.mean()), "avg_win_R": r4(nr[win].mean()) if win.any() else None, "avg_loss_R": r4(nr[los].mean()) if los.any() else None,
                "avg_win_pct": r4(np_[win].mean()) if win.any() else None, "avg_loss_pct": r4(np_[los].mean()) if los.any() else None,
                "net_R_per_trade": r4(nr.mean()), "net_pct_per_trade": r4(np_.mean()), "median_risk_pct": r4(np.median(wk["r"][idx] / TT["entry"][idx] * 100)),
                "worst_loss_R": r4(gr.min()), "share_losing_more_than_1R_pct": r4(100 * (gr < -1).mean())})
    out["payoff_ratio_pct"] = r4(out["avg_win_pct"] / abs(out["avg_loss_pct"])) if out["avg_win_pct"] is not None and out["avg_loss_pct"] else None
    out["payoff_ratio_R"] = r4(out["avg_win_R"] / abs(out["avg_loss_R"])) if out["avg_win_R"] is not None and out["avg_loss_R"] else None
    dp, ud = day_series(tt, np_); dr, _ = day_series(tt, nr)
    out["net_pct_per_day"] = A.boot(dp); out["net_R_per_day"] = A.boot(dr); out["days"] = int(ud.size)
    cp = CTRLp[tt, np.maximum(band, 0)]; cr = CTRLr[tt, np.maximum(band, 0)]; okc = (band >= 0) & np.isfinite(cp)
    if okc.any():
        ep, _ = day_series(tt[okc], (np_ - cp)[okc]); er, _ = day_series(tt[okc], (nr - cr)[okc])
        out["excess_pct_per_day"] = A.boot(ep); out["excess_R_per_day"] = A.boot(er)
        out["excess_pct_per_day_mean"] = r4(ep.mean()); out["excess_R_per_day_mean"] = r4(er.mean())
        out["control_net_pct_per_trade"] = r4(cp[okc].mean()); out["control_net_R_per_trade"] = r4(cr[okc].mean())
    per = {}
    for j, g in zip(js, gp): per[j] = per.get(j, 0.0) + g
    top = sorted(per, key=per.get, reverse=True)[:5]; tot = float(gp.sum()); keep = ~np.isin(js, top)
    out["concentration"] = {"top5_stocks": [P.syms[j] for j in top], "top5_gross_pct_sum": r4(sum(per[j] for j in top)), "total_gross_pct_sum": r4(tot),
                            "top5_share_of_total_gross": r4(sum(per[j] for j in top) / tot) if tot > 0 else None,
                            "net_pct_per_trade_without_top5": r4(np_[keep].mean()) if keep.any() else None, "net_R_per_trade_without_top5": r4(nr[keep].mean()) if keep.any() else None,
                            "distinct_stocks": len(per)}
    for nm, m in (("early", tt < t_late0), ("late", tt >= t_late0)):
        if m.sum() == 0: out[nm] = {"fills": 0}; continue
        d_, _ = day_series(tt[m], np_[m])
        out[nm] = {"fills": int(m.sum()), "net_pct_per_trade": r4(np_[m].mean()), "net_R_per_trade": r4(nr[m].mean()), "net_pct_per_day": A.boot(d_), "net_pct_per_day_mean": r4(d_.mean())}
    out["by_state"] = {}
    for s in A.STATES:
        m = st == A.STATES.index(s)
        out["by_state"][s] = {"fills": int(m.sum())} if m.sum() < MIN_FILLS else {"fills": int(m.sum()), "net_pct_per_trade": r4(np_[m].mean()), "net_R_per_trade": r4(nr[m].mean())}
        if m.sum() < MIN_FILLS: out["by_state"][s]["note"] = "too few"
    if wko is not None:
        dpo, _ = day_series(tt, wko["net_pct"][idx])
        out["optimistic"] = {"net_R_per_trade": r4(wko["net_R"][idx].mean()), "net_pct_per_trade": r4(wko["net_pct"][idx].mean()), "net_pct_per_day_mean": r4(dpo.mean())}
    return out


def support(c, q):
    if c["fills"] < MIN_FILLS: return "too few to read"
    a, e = c.get("net_pct_per_day"), c.get("excess_pct_per_day"); w5 = (c.get("concentration") or {}).get("net_pct_per_trade_without_top5")
    ok = bool(a and a["lo"] > 0 and e and e["lo"] > 0 and w5 is not None and w5 > 0 and q is not None and q <= Q_FDR)
    return "candidate for forward paper (not an edge)" if ok else "no support"


def rank_key(c):
    a = c.get("net_pct_per_day")
    return (0 if (a and a["lo"] > 0) else 1, -(a["mean"] if a else -1e9))


# ====================================================================================================== Part 3
def account_part(P, B, cells_by_pool, ev_days, t0):
    T = P.T; rows = B["rows"]; RS = B["RS"]; u_last = T - 1
    starts = [ev_days[i] for i in range(0, min(150, len(ev_days)), 15)]
    def basket(s):
        js = np.where(B["U_all"][s])[0]; e = s + 1; p0 = P.AO[e, js]; ok = np.isfinite(p0); last = p0.copy(); v = []
        for u in range(e, u_last + 1):
            c = P.AC[u, js]; last = np.where(np.isfinite(c), c, last); v.append(float(np.mean((last / p0)[ok])))
        v = np.array(v); pk = np.maximum.accumulate(np.concatenate([[1.0], v])); vv = np.concatenate([[1.0], v])
        return {"names": int(ok.sum()), "return_pct": round(100 * (v[-1] - 1), 2), "max_drawdown_pct": round(100 * float(((vv - pk) / pk).min()), 2)}
    bench = {str(P.dates[s]): basket(s) for s in starts}
    out = {"starts": [str(P.dates[s]) for s in starts], "hold_every_stock": bench, "pools": {}}
    cache = {}
    for pool, cells in cells_by_pool.items():
        out["pools"][pool] = {}
        for cid in cells:
            e_, s_, x_, a_ = cid[:2], cid[2:4], cid[4:6], cid[6:8]
            key = (e_, s_)
            if key not in cache: cache = {key: entries(P, B, e_, s_, **AUX)}
            TT = cache[key]; wk = run_walks(P, TT, e_, s_, keep_events=True, only={(x_, a_, "p")})[(x_, a_, "p")]
            tsig = rows["t"][TT["row"]]; first = rows["first"][pool][TT["row"]]
            def mk(i):
                j = int(TT["j"][i]); dd = int(TT["dec"][i])
                to = np.nanmedian(P.TO[max(0, dd - 19):dd + 1, j])
                return {"j": j, "d": int(TT["d"][i]), "t": int(tsig[i]), "entry": float(TT["entry"][i]), "r": float(wk["r"][i]), "f": float(TT["f"][i]),
                        "rank": (-np.nan_to_num(RS[dd, j], nan=-1), -np.nan_to_num(to, nan=-1)), "events": W.trade_events(int(TT["d"][i]), wk, i)}
            lane = [mk(i) for i in np.where(first)[0]]
            ctrl_by_day = {}
            for i in range(TT["d"].size): ctrl_by_day.setdefault(int(TT["d"][i]), []).append(i)
            def by_day(trs):
                o = {}
                for tr in sorted(trs, key=lambda z: z["rank"]): o.setdefault(tr["d"], []).append(tr)
                return o
            res_c = {"recipe": {k: W.WORDS[k] for k in (e_, s_, x_, a_)}, "lane_trades_offered": len(lane), "by_risk": {}}
            for rk in RISKS:
                acc = W.Account(P.AC, eq0=EQ0, risk=rk, max_open=6, cap=0.25)
                base = acc.run(by_day(lane), ev_days[0] + 1, u_last); sm = acc.summary(base)
                per = {}
                for x in base["trades"]: per[x["j"]] = per.get(x["j"], 0.0) + x["pnl"]
                ranked = sorted(per, key=per.get, reverse=True)
                for k in (3, 5, 10):
                    top = set(ranked[:k]); s2 = acc.summary(acc.run(by_day([z for z in lane if z["j"] not in top]), ev_days[0] + 1, u_last))
                    sm[f"without_top{k}"] = {"removed": [P.syms[j] for j in ranked[:k]], "return_pct": s2["return_pct"], "max_drawdown_pct": s2["max_drawdown_pct"], "net_R_per_trade": s2["net_R_per_trade"]}
                runs = []
                for s in starts:
                    s3 = acc.summary(acc.run(by_day([z for z in lane if z["t"] >= s]), s + 1, u_last))
                    runs.append({"start": str(P.dates[s]), "return_pct": s3["return_pct"], "max_drawdown_pct": s3["max_drawdown_pct"], "trades": s3["trades"], "hold_every_stock_pct": bench[str(P.dates[s])]["return_pct"]})
                rr = [z["return_pct"] for z in runs]
                sm["start_dates"] = {"runs": runs, "median_pct": float(np.median(rr)), "best_pct": max(rr), "worst_pct": min(rr), "worst_drawdown_pct": min(z["max_drawdown_pct"] for z in runs),
                                     "starts_beating_hold": sum(1 for z in runs if z["return_pct"] > z["hold_every_stock_pct"])}
                # random picks: every universe stock-evening's trade of this recipe, in random order on each fill session
                ends, dds, exps = [], [], []
                ctrl_trs = {}
                for dd, ii in ctrl_by_day.items():
                    ctrl_trs[dd] = ii
                cache_tr = {}
                def get_tr(i):
                    if i not in cache_tr:
                        cache_tr[i] = {"j": int(TT["j"][i]), "d": int(TT["d"][i]), "entry": float(TT["entry"][i]), "r": float(wk["r"][i]), "f": float(TT["f"][i]), "events": W.trade_events(int(TT["d"][i]), wk, i)}
                    return cache_tr[i]
                for seed in range(1, N_RANDOM + 1):
                    rng = np.random.default_rng(seed)
                    class Lazy(dict):
                        def get(self, u, default=None):
                            ii = ctrl_trs.get(u)
                            return default if ii is None else ii
                    def pick(u, ii, rng=rng):
                        for i in rng.permutation(np.asarray(ii)): yield get_tr(int(i))
                    sr = acc.summary(acc.run(Lazy(), ev_days[0] + 1, u_last, pick=pick)); ends.append(sr["return_pct"]); dds.append(sr["max_drawdown_pct"]); exps.append(sr["net_R_per_trade"])
                ends = np.array(ends); dds = np.array(dds)
                sm["random_picks"] = {"runs": N_RANDOM, "return_pct": {q: round(float(np.percentile(ends, q)), 2) for q in (5, 25, 50, 75, 95)}, "share_that_grew_pct": round(100 * float((ends > 0).mean()), 1),
                                      "max_drawdown_pct_median": round(float(np.median(dds)), 2), "mean_net_R_per_trade": r4(float(np.mean([e for e in exps if e is not None]))),
                                      "share_of_random_runs_ending_lower_pct": round(100 * float((ends < sm["return_pct"]).mean() + 0.5 * (ends == sm["return_pct"]).mean()), 1)}
                res_c["by_risk"][f"{rk * 100:.1f}%"] = sm
                print(f"ACCOUNT {pool} {cid} risk {rk}: {sm['return_pct']}% dd {sm['max_drawdown_pct']} trades {sm['trades']} R/trade {sm['net_R_per_trade']}; random median {sm['random_picks']['return_pct'][50]} ({time.time()-t0:.0f}s)", flush=True)
            out["pools"][pool][cid] = res_c
    return out


AUX = {}


def main():
    t0 = time.time(); started = datetime.now(timezone.utc)
    if md5(PREREG) != PREREG_MD5: raise SystemExit(f"{PREREG.name} changed since registration (md5 {md5(PREREG)} != {PREREG_MD5}): not running")
    pm = datetime.fromtimestamp(PREREG.stat().st_mtime, timezone.utc)
    repro = reproduce(t0); print("reproduction", repro, flush=True)
    if not all(v["match"] for v in repro.values()): raise SystemExit(f"study 3 not reproduced: {repro}")
    P = load_panel_chainfix(); T = P.T; print(f"panel (chain fixed) {T}x{P.N} {P.dates[0]}..{P.dates[-1]} ({time.time()-t0:.0f}s)", flush=True)
    B = build(P, t0); rows = B["rows"]; ev_days = B["ev_days"]
    t_late0 = ev_days[int(len(ev_days) * SPLIT)]
    AUX.update({"VX": W.volx_all(P), "M10": K.moving_average(P.AC, W.MA_FAST, W.MA_FAST), "M20": K.moving_average(P.AC, W.MA_SLOW, W.MA_SLOW)})
    print(f"rows {rows['t'].size}; first entries " + ", ".join(f"{p} {int(rows['first'][p].sum())}" for p in POOLS) + f" ({time.time()-t0:.0f}s)", flush=True)
    out = {"_meta": {"built_by": "tools/research/ride_the_wave.py", "core": "web/tools/wave_core.py (tests web/tools/test_wave_core.py)", "prereg": "design/RIDE_THE_WAVE_PREREG_2026-11-14.md",
                     "prereg_md5": PREREG_MD5, "prereg_modified_utc": pm.strftime("%Y-%m-%dT%H:%M:%SZ"), "run_started_utc": started.strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "prereg_predates_run": pm < started, "status": EXPL, "loader": "chain_fix_rerun.load_panel_chainfix (reproduction: stalk_core.load_panel)",
                     "store": f"{P.dates[0]}..{P.dates[-1]} ({T} sessions)", "signal_evenings": f"{P.dates[ev_days[0]]}..{P.dates[ev_days[-1]]} ({len(ev_days)})",
                     "late_from": P.dates[t_late0], "universe_rows": int(rows["t"].size), "pools": POOL_WORDS,
                     "first_entries": {p: int(rows["first"][p].sum()) for p in POOLS},
                     "asym_core_md5": md5(ROOT / "web" / "tools" / "asym_core.py"), "combo_core_md5": md5(ROOT / "web" / "tools" / "combo_core.py"),
                     "wave_core_md5": md5(ROOT / "web" / "tools" / "wave_core.py"),
                     "statistics": "per day = mean over signal evenings of that evening's trades; 90% ranges asym_core.boot (10-session blocks, 2,000 draws, seed 11); headline = pessimistic fill-day bound",
                     "recipe_words": W.WORDS},
           "reproduction_of_study3": repro}
    out["part1_map"] = part1(P, B); print(f"part 1 done ({time.time()-t0:.0f}s)", flush=True)
    # ---- Part 2
    cells = {}; ps = []
    for e_ in W.ENTRIES:
        for s_ in W.STOPS:
            TT = entries(P, B, e_, s_, **AUX); wks = run_walks(P, TT, e_, s_)
            tt_all = rows["t"][TT["row"]]; band_all = rows["band"][TT["row"]]
            for x_ in W.EXITS:
                for a_ in W.ADDS:
                    wk = wks[(x_, a_, "p")]; wko = wks.get((x_, a_, "o"))
                    CTRLp = control_means(T, tt_all, band_all, wk["net_pct"]); CTRLr = control_means(T, tt_all, band_all, wk["net_R"])
                    cid = W.cell_id(e_, s_, x_, a_)
                    for p in POOLS:
                        sel = rows["first"][p][TT["row"]]
                        c = cell_stats(P, B, TT, wk, sel, CTRLp, CTRLr, t_late0, wko)
                        c["signals"] = int(rows["first"][p].sum()); cells[(p, cid)] = c
                        a = c.get("net_pct_per_day"); ps.append(a["p"] if a else 1.0)
                    print(f"  {cid} control trades {TT['d'].size}: " + "; ".join(f"{p} {cells[(p, cid)]['fills']} {cells[(p, cid)].get('net_pct_per_trade')}%" for p in POOLS) + f" ({time.time()-t0:.0f}s)", flush=True)
            del wks, TT
    keys = list(cells); qs = A.bh(np.array(ps, float))
    for k, q in zip(keys, qs):
        cells[k]["q_bh"] = r4(q); cells[k]["support"] = support(cells[k], q)
    grid = {p: {} for p in POOLS}
    for (p, cid), c in cells.items(): grid[p][cid] = c
    ranking = {}
    for p in POOLS:
        ok = [cid for cid, c in grid[p].items() if c["fills"] >= MIN_FILLS]
        ranking[p] = sorted(ok, key=lambda cid: rank_key(grid[p][cid]))
    out["part2_grid"] = {"recipes": len(W.recipes()), "pools": len(POOLS), "cells": len(keys), "fdr": {"q": Q_FDR, "on": "one-sided p of own net % of entry per day; cells with no range p = 1",
                         "cells_tested": len(keys), "cells_q_le_0.10": int(sum(1 for q in qs if q <= Q_FDR)),
                         "candidates_for_forward_paper": [f"{p}|{cid}" for (p, cid), c in cells.items() if c["support"].startswith("candidate")]},
                         "reference": "E1S1X1A0", "ranking": ranking, "cells": grid}
    print(f"part 2: {len(keys)} cells; q<=0.10: {out['part2_grid']['fdr']['cells_q_le_0.10']} ({time.time()-t0:.0f}s)", flush=True)
    # ---- Part 3
    pick = {}
    for p in ("C3R", "OWNER_COMBO"):
        best = [cid for cid in ranking[p] if cid != "E1S1X1A0"][:3]; pick[p] = ["E1S1X1A0"] + best
    out["part3_account"] = account_part(P, B, pick, ev_days, t0); out["part3_account"]["cells"] = pick
    out["part3_account"]["rules"] = "Rs 1,50,000; risk 0.5 / 1 / 2% of previous-close equity; <= 6 open; position <= 25% of equity; whole shares; no leverage; 0.20% per side; entries on the fill session in strength order; pessimistic bound; marked at the store's last close"
    out["_meta"]["runtime_s"] = round(time.time() - t0)
    OUT.write_text(json.dumps(out, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    print(f"wrote {OUT} ({time.time()-t0:.0f}s)")


if __name__ == "__main__":
    main()
