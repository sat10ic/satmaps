#!/usr/bin/env python3
"""Independent audit of edge hunt A (16 Nov 2026). Recomputes design/data/edge_hunt_a.json's headline numbers with its OWN account loop.

Does NOT import edge_hunt_a.py, asym_portfolio.py or asym_core.HalfTrail. The account loop is first_entry_check_s12_audit.run_portfolio
(itself asym_audit.py's engine) generalised here to the study's variants (risk, new a day, max open, LOW3 / ATR2 / LOW10 stops,
HALF3_TRAIL / X3 / MA20 exits, market gate, rank key, exclusions, dropped evenings, random order). Per-evening inputs are built here from
raw rows of the corrected loader (web/tools/panel_fixed.load_panel) and the audited stalk_core.score_day (liq, rs, adr, state);
fund-like ranges recomputed as-of t; the fund symbol label from asym_core.fund_symbol_mask (the registered universe's label);
liquid age recomputed from raw rows and compared with web/tools/liquid_age.py. Controls, bootstraps and seeds differ from the builder's.
Usage, from SatMaps/: BHAV=<folder> python3 tools/research/edge_hunt_a_audit.py [--ctrl 500] [--out FILE]
"""
import argparse, json, os, pickle, sys, time, warnings
from collections import defaultdict
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(HERE))
warnings.simplefilter("ignore"); np.seterr(all="ignore")
DATA = ROOT / "design" / "data"
CACHE = Path(os.environ.get("EDGE_HUNT_AUDIT_CACHE", "/tmp/claude-0/-home-user-satmaps/3467cc17-2127-5e00-9e29-237fc5d330e6/scratchpad/edge_hunt_a_audit"))
EQ0, H = 150000.0, 40
BASE = dict(risk=0.01, max_new=2, max_open=8, stop="LOW3", exit="HALF3", gate=None, rank="rs63", thr=95, seasoned=True, cost=0.002)
VARIANTS = {"thr90": {"thr": 90}, "thr97": {"thr": 97}, "rank126": {"rank": "rs126"}, "rank12_1": {"rank": "rs121"}, "open5": {"max_open": 5},
            "open12": {"max_open": 12}, "new1": {"max_new": 1}, "new3": {"max_new": 3}, "risk0.5": {"risk": 0.005}, "risk1.5": {"risk": 0.015},
            "risk2": {"risk": 0.02}, "stopATR2": {"stop": "ATR2"}, "stopLOW10": {"stop": "LOW10"}, "exitX3": {"exit": "X3"}, "exitMA20": {"exit": "MA20"}}


def r2(x, n=2):
    return None if x is None or not np.isfinite(x) else round(float(x), n)


def quarter(d): d = str(d); return f"{d[:4]}Q{(int(d[5:7]) - 1) // 3 + 1}"


# ---------------------------------------------------------------- panel and own per-evening inputs
def load(until):
    if until: os.environ["STALK_UNTIL"] = until
    else: os.environ.pop("STALK_UNTIL", None)
    import importlib, stalk_core, panel_fixed
    importlib.reload(stalk_core); importlib.reload(panel_fixed)
    P = panel_fixed.load_panel()
    P._cols = tuple(X.T.tolist() for X in (P.AO, P.AH, P.AL, P.AC))
    T = P.T
    X = np.nan_to_num(P.AC); n = np.isfinite(P.AC).astype(float)
    cx = np.vstack([np.zeros((1, P.N)), np.cumsum(X, 0)]); cn = np.vstack([np.zeros((1, P.N)), np.cumsum(n, 0)])
    MA = np.full((T, P.N), np.nan)
    for u in range(19, T):
        k = cn[u + 1] - cn[u - 19]; MA[u] = np.where(k > 0, (cx[u + 1] - cx[u - 19]) / np.where(k > 0, k, 1), np.nan)
    P._MA = MA; P._macols = MA.T.tolist()
    return P


def inputs(P, tag, t_lo=126, t_hi=None):
    """dict t -> per-evening own inputs; AGE (T,N) own liquid age"""
    f = CACHE / f"in_{tag}_{P.T}_{P.dates[-1]}_{t_lo}_{t_hi}.pkl"
    if f.exists(): return pickle.loads(f.read_bytes())
    from stalk_core import score_day, rank_pct
    import asym_core as A
    T, N = P.T, P.N; AC, AH, AL, C = P.AC, P.AH, P.AL, P.C
    t_hi = T - 42 if t_hi is None else t_hi
    fsym = A.fund_symbol_mask(P); rng_all = (AH - AL) / AC
    U = np.zeros((T, N), bool); day = {}
    for t in range(62, T):
        S = score_day(P, t)
        if S is None: continue
        mf = np.nanmedian(rng_all[max(0, t - 249):t + 1], axis=0); fl = np.isfinite(mf) & (mf < 0.004)
        uni = S["liq"] & ~fl & ~fsym
        U[t] = uni & (C[t] >= 20)
        if t < t_lo or t > t_hi: continue
        liq = S["liq"]; adr = S["adr"]
        to20 = np.nanmedian(P.TO[t - 19:t + 1], axis=0)
        day[t] = {"js": np.where(uni)[0], "rs63": S["rs"], "rs126": rank_pct(AC[t] / AC[t - 125] - 1, liq) * 100,
                  "rs121": rank_pct(AC[t - 21] / AC[t - 125] - 1, liq) * 100, "to20": to20, "adr": adr, "state": S["state"],
                  "low3": np.nanmin(AL[t - 2:t + 1], axis=0), "low10": np.nanmin(AL[t - 9:t + 1], axis=0),
                  "stretch": (AC[t] - P._MA[t]) / (adr / 100 * AC[t]), "dist20h": (np.nanmax(AH[t - 19:t + 1], axis=0) / AC[t] - 1) * 100 / adr,
                  "ret63": AC[t] / AC[t - 62] - 1, "liq": liq}
    AGE = np.zeros((T, N), int); AGE[1:] = np.cumsum(U[:-1], axis=0)
    for t, d in day.items(): d["age"] = AGE[t]
    CACHE.mkdir(parents=True, exist_ok=True); f.write_bytes(pickle.dumps((day, AGE, U)))
    return day, AGE, U


# ---------------------------------------------------------------- the account (first_entry_check_s12_audit.run_portfolio, generalised)
class Pos: pass


def pool(d, cfg, kind="leader", exclude=()):
    js = d["js"]
    m = (d["age"][js] >= 20) if cfg["seasoned"] else np.ones(js.size, bool)
    if kind == "leader": m &= np.nan_to_num(d[cfg["rank"]][js], nan=-1) >= cfg["thr"]
    elif kind == "mid": r = np.nan_to_num(d["rs63"][js], nan=-1); m &= (r >= 50) & (r < 95)
    c = js[m]
    if exclude: c = c[~np.isin(c, list(exclude))]
    return c


def ranked(d, cfg, cand):
    return cand[np.lexsort((-np.nan_to_num(d["to20"][cand], nan=-1), -np.nan_to_num(d[cfg["rank"]][cand], nan=-1)))]


def run(P, day, cfg, t0, order=None, t_last=None, exclude=(), drop=(), seed=None, kind="leader", u_last=None):
    """order: None = ranked leader pool; else callable(t, d) -> js in walk order"""
    AO, AH, AL, AC, C = P.AO, P.AH, P.AL, P.AC, P.C
    Oc, Hc, Lc, Cc = P._cols; MAc = P._macols
    T = P.T; t_last = T - 42 if t_last is None else t_last; u_last = T - 1 if u_last is None else u_last
    cs = cfg["cost"]; rng = np.random.default_rng(seed) if seed is not None else None
    cash = EQ0; eq_prev = EQ0; open_ = []; curve = []; trades = []; cnt = defaultdict(int)
    for dd in range(t0 + 1, u_last + 1):
        t = dd - 1
        if t0 <= t <= t_last and t in day and t not in drop:
            D = day[t]; risk = cfg["risk"]; go = True
            if cfg["gate"] == "not_falling" and D["state"] == "falling": go = False
            if cfg["gate"] == "rising_only" and D["state"] != "rising": go = False
            if cfg["gate"] == "half_falling" and D["state"] == "falling": risk /= 2
            if go:
                if order is not None: seq = order(t, D)
                elif rng is not None: seq = rng.permutation(pool(D, cfg, kind, exclude))
                else: seq = ranked(D, cfg, pool(D, cfg, "leader", exclude))
                held = {p.j for p in open_}; new = 0
                heat = sum(p.rem * max(0.0, p.entry - p.cur) / p.F for p in open_)
                for j in seq:
                    if new >= cfg["max_new"] or len(open_) >= cfg["max_open"]: break
                    j = int(j)
                    if j in held: continue
                    en = AO[dd, j]; adr = D["adr"][j]
                    if not (en == en and AC[dd, j] == AC[dd, j] and adr == adr) or AH[dd, j] == AL[dd, j]: continue
                    if cfg["stop"] == "ATR2": s0 = en * (1 - 2 * adr / 100)
                    else: s0 = D["low3" if cfg["stop"] == "LOW3" else "low10"][j]
                    if s0 != s0: continue
                    rk = (en - s0) / en * 100
                    if rk > 2.5 * adr: continue
                    st = en * (1 - 0.5 * adr / 100) if rk < 0.5 * adr else s0
                    F = AC[dd, j] / C[dd, j]; price = en / F; rrisk = (en - st) / F
                    if not rrisk > 0: continue
                    want = risk * eq_prev / rrisk; c25 = 0.25 * eq_prev / price
                    sh = int(np.floor(min(want, c25, max(0.0, 0.12 * eq_prev - heat) / rrisk, cash / (price * (1 + cs)))))
                    if sh < 1: continue
                    if sh < int(np.floor(want)):
                        hh = int(np.floor(max(0.0, 0.12 * eq_prev - heat) / rrisk))
                        cnt["cap25" if sh == int(np.floor(c25)) else "heat12" if sh == hh else "cash"] += 1
                    cash -= sh * price * (1 + cs); heat += sh * rrisk
                    p = Pos(); p.j, p.e, p.t, p.entry, p.stop, p.cur, p.r, p.F = j, dd, t, en, st, st, en - st, F
                    p.tgt = en + 3 * p.r; p.shares = p.rem = sh; p.half = p.trail = False; p.lastc = en; p.pnl = -sh * price * cs; p.rrisk = rrisk
                    p.cost = sh * price * cs; p.buy = sh * price; p.sold = 0.0; p.hc = -np.inf; p.pend = False; p.adr = adr
                    open_.append(p); new += 1; held.add(j); cnt["entries"] += 1
        still = []
        for p in open_:
            O, Hh, L, Cl = Oc[p.j], Hc[p.j], Lc[p.j], Cc[p.j]; c = Cl[dd]; done = False

            def sell(n, px):
                nonlocal cash
                v = n * px / p.F; cash += v * (1 - cs); p.pnl += n * (px - p.entry) / p.F - v * cs; p.rem -= n; p.cost += v * cs; p.sold += v
            if cfg["exit"] == "HALF3":
                if c == c:
                    if p.trail:
                        lows = [x for x in L[max(0, dd - 5):dd] if x == x]
                        if lows: p.cur = max(p.cur, min(lows))
                    o = O[dd]
                    if o == o and o <= p.cur: sell(p.rem, o); done = True
                    elif o == o and not p.half and o >= p.tgt: sell(p.shares // 2, o); p.half = True
                    if not done and L[dd] <= p.cur: sell(p.rem, p.cur); done = True
                    if not done and not p.half and Hh[dd] >= p.tgt: sell(p.shares // 2, p.tgt); p.half = True
                    if not done:
                        if c >= p.entry + 2 * p.r: p.trail = True
                        p.lastc = c
            else:   # X3 / MA20: fixed initial stop; close rule -> out at the next open (its close if no open)
                if c == c:
                    o = O[dd]
                    if p.pend: sell(p.rem, o if o == o else c); done = True
                    elif o == o and o <= p.cur: sell(p.rem, o); done = True
                    elif L[dd] <= p.cur: sell(p.rem, p.cur); done = True
                    else:
                        p.hc = max(p.hc, c)
                        if cfg["exit"] == "X3" and c < p.hc * (1 - 3 * p.adr / 100): p.pend = True
                        ma = MAc[p.j][dd]
                        if cfg["exit"] == "MA20" and ma == ma and c < ma: p.pend = True
                        p.lastc = c
            if not done and dd - p.e >= H - 1: sell(p.rem, p.lastc); done = True
            if done or p.rem == 0:
                trades.append({"j": p.j, "t": p.t, "e": p.e, "x": dd, "pnl": p.pnl, "r": p.pnl / (p.shares * p.rrisk), "open": False, "cost": p.cost,
                               "buy": p.buy, "sold": p.sold, "shares": p.shares})
            else: still.append(p)
        open_ = still
        eq = cash + sum(p.rem * p.lastc / p.F for p in open_); curve.append(eq); eq_prev = eq
    for p in open_:
        trades.append({"j": p.j, "t": p.t, "e": p.e, "x": None, "pnl": p.pnl + p.rem * (p.lastc - p.entry) / p.F, "r": (p.pnl + p.rem * (p.lastc - p.entry) / p.F) / (p.shares * p.rrisk),
                       "open": True, "cost": p.cost, "buy": p.buy, "sold": p.sold, "shares": p.shares})
    a = np.array(curve)
    return {"end": float(a[-1]), "ret": 100 * (a[-1] / EQ0 - 1), "dd": float((a / np.maximum.accumulate(a) - 1).min() * 100), "curve": a, "trades": trades,
            "cnt": dict(cnt), "u0": t0 + 1}


def starts_of(day): ds = sorted(day); return [ds[k] for k in range(0, 150, 15)]


def ten(P, day, cfg, **kw):
    rr = [run(P, day, cfg, t0, **kw) for t0 in starts_of(day)]
    ret = [x["ret"] for x in rr]
    return {"returns": [r2(x) for x in ret], "drawdowns": [r2(x["dd"]) for x in rr], "worst": r2(min(ret)), "median": r2(float(np.median(ret))), "best": r2(max(ret)),
            "worst_dd": r2(min(x["dd"] for x in rr)), "_runs": rr}


def basket(P, day, t0, u_last=None):
    u_last = P.T - 1 if u_last is None else u_last
    d = day[t0]; js = d["js"][d["age"][d["js"]] >= 20]; e = t0 + 1; p0 = P.AO[e, js]; ok = np.isfinite(p0); last = p0.copy(); v = []
    for u in range(e, u_last + 1):
        c = P.AC[u, js]; last = np.where(np.isfinite(c), c, last); v.append(float(np.mean((last / p0)[ok])))
    return np.array(v) * EQ0


# ---------------------------------------------------------------- statistics (own)
def boot_excess(a_curve, b_curve, block, n=4000, seed=20261116, circular=True):
    a = np.diff(np.r_[EQ0, a_curve]) / np.r_[EQ0, a_curve][:-1]; b = np.diff(np.r_[EQ0, b_curve]) / np.r_[EQ0, b_curve][:-1]
    D = a.size; nb = int(np.ceil(D / block)); rng = np.random.default_rng(seed); out = np.empty(n)
    for k in range(n):
        st = rng.integers(0, D if circular else D - block + 1, nb)
        idx = (st[:, None] + np.arange(block)[None, :]).ravel()[:D] % D
        out[k] = np.prod(1 + a[idx]) - np.prod(1 + b[idx])
    return [r2(100 * np.percentile(out, 5)), r2(100 * np.percentile(out, 95))], r2(100 * (np.prod(1 + a) - np.prod(1 + b))), out


def weekly(curve, eq0=EQ0):
    v = np.r_[eq0, curve]; idx = list(range(0, v.size, 5)); idx = idx if idx[-1] == v.size - 1 else idx + [v.size - 1]
    w = v[idx]; return w[1:] / w[:-1] - 1


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctrl", type=int, default=500); ap.add_argument("--out", default=str(CACHE / "audit.json")); ap.add_argument("--from-cut", action="store_true")
    a_ = ap.parse_args(); t_all = time.time(); OUT = {}
    B = json.loads((DATA / "edge_hunt_a.json").read_text(encoding="utf-8"))

    P = load("2026-11-13"); day, AGE, U = inputs(P, "win"); dates = P.dates; T = P.T
    print(f"panel {T}x{P.N} {dates[0]}..{dates[-1]}, evenings {len(day)} {dates[min(day)]}..{dates[max(day)]} ({time.time() - t_all:.0f}s)", flush=True)
    import liquid_age as LA
    fa = Path("/tmp/claude-0/-home-user-satmaps/3467cc17-2127-5e00-9e29-237fc5d330e6/scratchpad/edge_hunt_a") / f"age_panel_fixed_2026-11-13_{T}_{dates[-1]}.npy"
    LAGE = np.load(fa) if fa.exists() else LA.liquid_age(LA.liquid_list(P))
    OUT["liquid_age_vs_liquid_age_py"] = {"age_cells_differ": int((LAGE != AGE).sum()), "seasoned_flag_differs_in_window_universe":
                                          int(sum(((LAGE[t, d["js"]] >= 20) != (AGE[t, d["js"]] >= 20)).sum() for t, d in day.items()))}
    print(OUT["liquid_age_vs_liquid_age_py"], flush=True)
    starts = starts_of(day); u_last = T - 1
    OUT["starts"] = [str(dates[t]) for t in starts]
    part = CACHE / "audit_part.json"
    if a_.from_cut: OUT = json.loads(part.read_text()); syms = P.syms
    else: syms = _part1(P, day, AGE, starts, dates, u_last, OUT, a_); part.write_text(json.dumps(OUT, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
    _part2(P, day, AGE, starts, dates, OUT, syms, B)
    OUT["_meta"] = {"runtime_s": round(time.time() - t_all), "ctrl_runs_per_kind": a_.ctrl, "seeds": "controls 100001..; bootstraps 20261116 / 99 / 4242"}
    Path(a_.out).parent.mkdir(parents=True, exist_ok=True); Path(a_.out).write_text(json.dumps(OUT, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
    print("wrote", a_.out, f"{time.time() - t_all:.0f}s")


def _part1(P, day, AGE, starts, dates, u_last, OUT, a_):
    T = P.T

    # 1. baseline
    base = ten(P, day, BASE); withnl = ten(P, day, dict(BASE, seasoned=False))
    bk = {t0: basket(P, day, t0) for t0 in starts}; hold = [r2(100 * (bk[t][-1] / EQ0 - 1)) for t in starts]
    OUT["baseline"] = {k: v for k, v in base.items() if k != "_runs"} | {"hold_every_stock": hold, "hold_median": r2(float(np.median(hold)))}
    OUT["with_newly_liquid"] = {k: v for k, v in withnl.items() if k != "_runs"}
    print("baseline", OUT["baseline"], "\nwith newly-liquid", OUT["with_newly_liquid"], flush=True)
    rets = [x["ret"] for x in base["_runs"]]; ordk = sorted(range(10), key=lambda k: rets[k]); med_k = ordk[4]; worst_k = ordk[0]; t_med = starts[med_k]
    OUT["median_start"] = str(dates[t_med]); med = base["_runs"][med_k]; first = base["_runs"][0]
    OUT["C1"] = {"worst": r2(rets[worst_k]), "hold_same_start": hold[worst_k], "start": str(dates[starts[worst_k]]), "pass": rets[worst_k] > 0 and rets[worst_k] > hold[worst_k]}

    # 2. variants (all 15)
    var = {}
    for nm, ch in VARIANTS.items():
        x = ten(P, day, dict(BASE, **ch)); var[nm] = {k: v for k, v in x.items() if k not in ("_runs", "returns", "drawdowns")}
        var[nm]["cap25_first_start"] = x["_runs"][0]["cnt"].get("cap25", 0); var[nm]["entries_first_start"] = x["_runs"][0]["cnt"].get("entries", 0)
        print("variant", nm, var[nm], flush=True)
    hm = float(np.median(hold))
    OUT["variants"] = var
    OUT["C2"] = {"median_positive": sum(v["median"] > 0 for v in var.values()), "worst_positive": sum(v["worst"] > 0 for v in var.values()),
                 "beat_hold_median": sum(v["median"] > hm for v in var.values())}
    OUT["C2"]["pass"] = OUT["C2"]["median_positive"] >= 10

    # 3. C3 bootstrap and plain statistics, median start
    bc = bk[t_med]; acv = med["curve"]
    OUT["C3"] = {"observed_compounded_excess_pct": r2(100 * (acv[-1] - bc[-1]) / EQ0)}
    for blk in (5, 10, 21):
        rg, obs, _ = boot_excess(acv, bc, blk); OUT["C3"][f"range90_circular_block{blk}"] = rg
    # builder's scheme re-implemented (non-overlapping block starts on a 5-grid, with replacement) with another seed
    a = np.diff(np.r_[EQ0, acv]) / np.r_[EQ0, acv][:-1]; b = np.diff(np.r_[EQ0, bc]) / np.r_[EQ0, bc][:-1]; D = a.size
    rng = np.random.default_rng(99); grid = np.arange(0, D, 5); res = []
    for _ in range(4000):
        idx = np.concatenate([np.arange(s, min(s + 5, D)) for s in rng.choice(grid, int(np.ceil(D / 5)))])[:D]; res.append(np.prod(1 + a[idx]) - np.prod(1 + b[idx]))
    OUT["C3"]["range90_builder_scheme_seed99"] = [r2(100 * np.percentile(res, 5)), r2(100 * np.percentile(res, 95))]
    wa, wb = weekly(acv), weekly(bc); wx = wa - wb
    m, s = float(wx.mean()), float(wx.std(ddof=1)); n = wx.size
    OUT["C3"].update({"weeks": int(n), "share_weeks_account_beat_hold_pct": r2(100 * (wx > 0).mean(), 1), "mean_weekly_excess_pct": r2(100 * m, 3),
                      "se_weekly_excess_pct": r2(100 * s / np.sqrt(n), 3), "t_stat": r2(m / (s / np.sqrt(n)), 2), "sd_weekly_excess_pct": r2(100 * s, 2),
                      "sd_weekly_account_pct": r2(100 * wa.std(ddof=1), 2), "sd_weekly_hold_pct": r2(100 * wb.std(ddof=1), 2),
                      "corr_weekly": r2(float(np.corrcoef(wa, wb)[0, 1]), 2),
                      "weeks_needed_lower5_above_zero": int(np.ceil((1.645 * s / m) ** 2)) if m > 0 else None})
    OUT["C3"]["months_needed"] = r2(OUT["C3"]["weeks_needed_lower5_above_zero"] * 12 / 52, 1) if m > 0 else None
    OUT["C3"]["months_of_data"] = r2(n * 12 / 52, 1)
    OUT["C3"]["pass"] = all(v[0] > 0 for k, v in OUT["C3"].items() if k.startswith("range90"))
    # the same on the first start and pooled over the ten starts (still one path of time)
    ex_first = weekly(first["curve"]) - weekly(bk[starts[0]])
    OUT["C3"]["first_start_mean_weekly_excess_pct"] = r2(100 * ex_first.mean(), 3); OUT["C3"]["first_start_t"] = r2(ex_first.mean() / (ex_first.std(ddof=1) / np.sqrt(ex_first.size)), 2)
    print("C3", OUT["C3"], flush=True)

    # 4. controls at the median start (own seeds 100001..)
    import multiprocessing as mp
    G.update(P=P, day=day, t0=t_med)
    jobs = [(k, 100000 + s) for k in ("all", "mid", "leader") for s in range(1, a_.ctrl + 1)]
    with mp.get_context("fork").Pool(os.cpu_count() or 2) as pl: cr = pl.map(_cjob, jobs, chunksize=10)
    ctl = {}
    for k, lab in (("all", "RANDOM_ALL"), ("mid", "RANDOM_50_95"), ("leader", "SHUFFLE_LEADERS")):
        e = np.array([c[2] for c in cr if c[0] == k]); n5 = sum(c[4] for c in cr if c[0] == k); nt = sum(c[3] for c in cr if c[0] == k)
        ctl[lab] = {"position_pct": r2(100 * ((e < med["end"]).mean() + 0.5 * (e == med["end"]).mean()), 1), "median_return_pct": r2(100 * (np.median(e) / EQ0 - 1)),
                    "p5_p95_return_pct": [r2(100 * (np.percentile(e, 5) / EQ0 - 1)), r2(100 * (np.percentile(e, 95) / EQ0 - 1))], "rate_5r_per_100": r2(100 * n5 / nt, 3), "trades": int(nt)}
    OUT["controls_median_start"] = ctl
    OUT["C4"] = {"RANDOM_ALL": ctl["RANDOM_ALL"]["position_pct"], "RANDOM_50_95": ctl["RANDOM_50_95"]["position_pct"],
                 "pass": ctl["RANDOM_ALL"]["position_pct"] > 95 and ctl["RANDOM_50_95"]["position_pct"] > 95}
    print("controls", ctl, flush=True)

    # 5. C5 leave one quarter out
    qs = sorted({quarter(dates[t]) for t in day}); lq = {}
    for q in qs:
        drop = {t for t in day if quarter(dates[t]) == q}; x = ten(P, day, BASE, drop=drop); lq[q] = {"median": x["median"], "worst": x["worst"]}
    wq = min(lq, key=lambda q: lq[q]["median"]); OUT["C5"] = {"by_quarter": lq, "lowest_median": lq[wq]["median"], "quarter": wq, "pass": all(v["median"] > 0 for v in lq.values())}
    print("C5", OUT["C5"], flush=True)

    # 6. C6 big winners
    tr = med["trades"]; r = np.array([x["r"] for x in tr]); pnl = np.array([x["pnl"] for x in tr]); big = r >= 5
    wk = np.array([(x["e"] - med["u0"]) // 5 for x in tr]); groups = defaultdict(list)
    for i, w in enumerate(wk): groups[int(w)].append(i)
    Gs = list(groups.values()); rng = np.random.default_rng(4242); rates = []
    for _ in range(4000):
        ii = np.concatenate([Gs[g] for g in rng.integers(0, len(Gs), len(Gs))]); rates.append(100 * big[ii].mean())
    rate = 100 * big.mean(); nq = len({quarter(dates[x["e"]]) for x in tr})
    top = np.sort(pnl)[::-1][:int(np.ceil(len(tr) / 10))]
    syms = P.syms
    ind = {rw["s"]: rw.get("ind") for rw in json.loads((ROOT / "web" / "public" / "data" / "today_slice.json").read_text(encoding="utf-8"))["rows"]}
    byq = defaultdict(lambda: [0, 0]); byind = defaultdict(int)
    for x, bb in zip(tr, big):
        q = quarter(dates[x["e"]]); byq[q][0] += 1; byq[q][1] += int(bb)
        if bb: byind[ind.get(syms[x["j"]]) or "unknown"] += 1
    OUT["C6"] = {"trades": len(tr), "big5": int(big.sum()), "rate_per_100": r2(rate, 3), "rate_range90": [r2(np.percentile(rates, 5), 3), r2(np.percentile(rates, 95), 3)],
                 "per_quarter": r2(big.sum() / nq), "by_quarter": {k: v for k, v in sorted(byq.items())}, "industries_with_big5": len(byind), "by_industry": dict(byind)}
    for lab in ("RANDOM_ALL", "RANDOM_50_95", "SHUFFLE_LEADERS"):
        crr = ctl[lab]["rate_5r_per_100"]; OUT["C6"][lab] = {"ratio": r2(rate / crr), "range90": [r2(np.percentile(rates, 5) / crr), r2(np.percentile(rates, 95) / crr)]}
    OUT["C6"]["pass"] = OUT["C6"]["RANDOM_ALL"]["range90"][0] > 1 and OUT["C6"]["RANDOM_50_95"]["range90"][0] > 1
    print("C6", OUT["C6"], flush=True)

    # 7. big-winner dependence
    by_sym = defaultdict(float)
    for x in tr: by_sym[x["j"]] += x["pnl"]
    rk = sorted(by_sym, key=by_sym.get, reverse=True)
    bq = {}
    for x in tr: bq.setdefault(quarter(dates[x["e"]]), defaultdict(float))[x["j"]] += x["pnl"]
    bestq = {q: max(v, key=v.get) for q, v in bq.items()}
    xq = ten(P, day, BASE, exclude=set(bestq.values()))
    jk = []
    for j in rk[:10]:
        x = ten(P, day, BASE, exclude={j}); jk.append({"sym": syms[j], "rs": r2(by_sym[j], 0), "median": x["median"], "worst": x["worst"]})
    OUT["big_winner_dependence"] = {"top_decile_trades": int(top.size), "top_decile_rs": r2(top.sum(), 0), "total_rs": r2(pnl.sum(), 0),
                                    "rest_rs": r2(pnl.sum() - top.sum(), 0), "best_per_quarter": {q: syms[j] for q, j in sorted(bestq.items())},
                                    "best_per_quarter_removed": {"median": xq["median"], "worst": xq["worst"], "returns": xq["returns"]}, "single_removed": jk,
                                    "single_removed_all_median_positive": all(x["median"] > 0 for x in jk)}
    print("big", OUT["big_winner_dependence"], flush=True)

    # 8. gate
    OUT["gate"] = {}
    for g in ("not_falling", "rising_only", "half_falling"):
        x = ten(P, day, dict(BASE, gate=g)); OUT["gate"][g] = {k: v for k, v in x.items() if k not in ("_runs",)}
    sts = defaultdict(int)
    for t in day: sts[day[t]["state"]] += 1
    OUT["gate"]["state_evenings"] = dict(sts)
    print("gate", OUT["gate"], flush=True)

    # 9. leaks: size, lateness, new a day
    OUT["size"] = {}
    for rk_, rv in (("0.5", 0.005), ("1", 0.01), ("1.5", 0.015), ("2", 0.02)):
        x = ten(P, day, dict(BASE, risk=rv)); fs = x["_runs"][0]["cnt"]
        OUT["size"][rk_] = {"median": x["median"], "worst": x["worst"], "worst_dd": x["worst_dd"], "median_per_1pct_risk": r2(x["median"] / (rv * 100)),
                            "median_dd": r2(float(np.median(x["drawdowns"]))), "cap25_share_first_start_pct": r2(100 * fs.get("cap25", 0) / max(1, fs.get("entries", 1)), 1)}
    lead = [(t, j) for t in day for j in pool(day[t], BASE)]
    OUT["lateness"] = {}
    for meas in ("stretch", "dist20h"):
        v = np.array([day[t][meas][j] for t, j in lead]); cuts = np.nanpercentile(v, [100 / 3, 200 / 3]); acc = {}
        for k in range(3):
            def fn(t, d, k=k, meas=meas, cuts=cuts):
                c = ranked(d, BASE, pool(d, BASE)); x = d[meas][c]
                tt = np.where(np.isfinite(x), (x > cuts[0]).astype(int) + (x > cuts[1]).astype(int), -1); return c[tt == k]
            x = ten(P, day, BASE, order=fn); acc[k] = {"median": x["median"], "worst": x["worst"], "best": x["best"]}
        OUT["lateness"][meas] = {"cuts": [r2(c, 3) for c in cuts], "tercile_accounts": acc}
    OUT["new_per_day"] = {"1": var["new1"]["median"], "2": OUT["baseline"]["median"], "3": var["new3"]["median"]}
    print("leaks", OUT["size"], OUT["lateness"], flush=True)

    # 10. capacity and cost drag (first start)
    ft = first["trades"]; eqm = float(first["curve"].mean()); yrs = first["curve"].size / 248.0
    over = sum(1 for x in ft if x["buy"] > 0.01 * day[x["t"]]["to20"][x["j"]] * 1e5)
    held = [((x["x"] if x["x"] is not None else u_last) - x["e"] + 1) for x in ft]
    gross = run(P, day, dict(BASE, cost=0.0), starts[0]); gross10 = ten(P, day, dict(BASE, cost=0.0))
    OUT["capacity"] = {"entries": len(ft), "over_1pct_turnover": over, "mean_hold_sessions": r2(np.mean(held), 1),
                       "cost_rs": r2(sum(x["cost"] for x in ft), 0), "cost_per_year_pct_mean_equity": r2(100 * sum(x["cost"] for x in ft) / eqm / yrs),
                       "turnover_per_month_pct": r2(100 * sum(x["buy"] + x["sold"] for x in ft) / eqm / (first["curve"].size / 21)),
                       "first_start_net_pct": r2(first["ret"]), "first_start_gross_pct": r2(gross["ret"]),
                       "ten_starts_gross": {"worst": gross10["worst"], "median": gross10["median"], "best": gross10["best"]},
                       "cap25_share_pct": r2(100 * first["cnt"].get("cap25", 0) / len(ft), 1)}
    print("capacity", OUT["capacity"], flush=True)
    return syms


def _part2(P, day, AGE, starts, dates, OUT, syms, B):
    from stalk_core import score_day
    first = run(P, day, BASE, starts[0]); ft = first["trades"]
    med = run(P, day, BASE, [t for t in starts if str(dates[t]) == OUT["median_start"]][0])

    # 11. first-start descriptive (for the MD trace)
    OUT["first_start"] = {"ret": r2(first["ret"]), "dd": r2(first["dd"]), "trades": len(ft), "win_rate": r2(100 * np.mean([x["pnl"] > 0 for x in ft]), 1),
                          "end_rs": r2(first["end"], 0)}
    OUT["median_start_run"] = {"ret": r2(med["ret"]), "end_rs": r2(med["end"], 0), "dd": r2(med["dd"])}

    # 12. own cut-store account runs (look-ahead): two cut dates
    OUT["cut"] = {}
    for cut in ("2026-03-02", "2026-06-01"):
        Pc = load(cut); dc, AGEc, Uc = inputs(Pc, f"cut{cut}", 126, Pc.T - 2)
        fs_c = __import__("asym_core").fund_symbol_mask(Pc); fs_w = __import__("asym_core").fund_symbol_mask(P)
        t0 = starts[0]; assert str(Pc.dates[t0]) == str(dates[t0])
        rc = run(Pc, dc, BASE, t0, t_last=Pc.T - 2); rw = run(P, day, BASE, t0)
        nS = Pc.T - 1 - t0
        ec = [(x["e"], Pc.syms[x["j"]], x["shares"]) for x in rc["trades"]]; ew = [(x["e"], syms[x["j"]], x["shares"]) for x in rw["trades"] if x["t"] <= Pc.T - 2]
        same_curve = bool(np.allclose(rc["curve"][:nS], rw["curve"][:nS], rtol=0, atol=1e-6))
        OUT["cut"][cut] = {"sessions_compared": int(nS), "entries_cut": len(ec), "entries_window_same_span": len(ew), "same_entries": sorted(ec) == sorted(ew),
                           "same_curve": same_curve, "max_abs_curve_diff_rs": r2(float(np.abs(rc["curve"][:nS] - rw["curve"][:nS]).max()), 6),
                           "fund_label_symbols_differ": sorted({s for s, f in zip(Pc.syms, fs_c) if f} ^ {s for s, f in zip(P.syms, fs_w) if f and s in set(Pc.syms)}),
                           "ages_differ_cells": int((AGEc != AGE[:Pc.T][:, [syms.index(s) for s in Pc.syms]]).sum())}
        # the same cut store with the window store's fund label imposed (isolates the whole-store fund label from price data)
        fw = set(np.array(P.syms)[fs_w]); Pc._FUNDSYM = np.array([s in fw for s in Pc.syms])
        dW, AGEW, _ = inputs(Pc, f"cutW{cut}", 126, Pc.T - 2); same_var = {}
        for nm, g in (("base", BASE), ("not_falling", dict(BASE, gate="not_falling")), ("stopATR2", dict(BASE, stop="ATR2")), ("exitMA20", dict(BASE, exit="MA20"))):
            a = run(Pc, dW, g, t0, t_last=Pc.T - 2); b = run(P, day, g, t0)
            same_var[nm] = {"max_abs_curve_diff_rs": float(np.abs(a["curve"][:nS] - b["curve"][:nS]).max()),
                            "same_entries": sorted((x["e"], Pc.syms[x["j"]], x["shares"]) for x in a["trades"]) == sorted((x["e"], syms[x["j"]], x["shares"]) for x in b["trades"] if x["t"] <= Pc.T - 2)}
        OUT["cut"][cut]["window_fund_label_imposed"] = same_var
        OUT["cut"][cut]["window_fund_label_imposed_ages_differ_cells"] = int((AGEW != AGE[:Pc.T][:, [syms.index(s) for s in Pc.syms]]).sum())
        OUT["cut"][cut]["trades_only_on_cut_store"] = sorted({Pc.syms[x["j"]] for x in rc["trades"]} - {syms[x["j"]] for x in rw["trades"]})
        # rank ties: the builder's five examples
        if cut == "2026-06-01":
            ties = []
            for ds, s in (("2025-09-23", "PFC"), ("2025-12-15", "SYNGENE"), ("2026-01-09", "DABUR"), ("2026-01-19", "BEL"), ("2026-05-22", "OPTIEMUS")):
                t = [k for k in range(Pc.T) if str(dates[k]) == ds][0]; j = syms.index(s); jc = Pc.syms.index(s); cmap = [syms.index(x) for x in Pc.syms]
                # the rank needs the evening in both stores' inputs; recompute ret63 directly from both panels
                rw_ = (P.AC[t] / P.AC[t - 62] - 1)[cmap]; rc_ = Pc.AC[t] / Pc.AC[t - 62] - 1; extra_liq = int(np.delete(score_day(P, t)["liq"], cmap).sum())
                Sw = score_day(P, t); Sc = score_day(Pc, t); lw = Sw["liq"][cmap]; lc = Sc["liq"]
                tie_w = int(np.sum(lw & (rw_ == rw_[jc]))) - 1; tie_c = int(np.sum(lc & (rc_ == rc_[jc]))) - 1
                diff_ret = np.abs(rw_ - rc_)[lw & lc]; diff_ret = diff_ret[np.isfinite(diff_ret)]
                ties.append({"date": ds, "sym": s, "rank_window": r2(Sw["rs"][j], 3), "rank_cut": r2(Sc["rs"][jc], 3), "ret63_window": float(rw_[jc]), "ret63_cut": float(rc_[jc]), "liquid_only_in_window_symbols": extra_liq,
                             "liquid_count_window": int(Sw["liq"].sum()), "liquid_count_cut": int(lc.sum()),
                             "exact_ties_window": tie_w, "exact_ties_cut": tie_c, "liq_same": bool((lw == lc).all()), "max_ret63_diff_liquid": float(diff_ret.max()) if diff_ret.size else None,
                             "near_ties_1e-12": int(np.sum(lw & (np.abs(rw_ - rw_[jc]) < 1e-12))) - 1,
                             "liquid_names_return_differs": int(np.sum(lw & lc & (rw_ != rc_) & np.isfinite(rw_))),
                             "crossers": [[Pc.syms[k], float(rw_[k]), float(rc_[k])] for k in np.where(lw & lc & (np.sign(rw_ - rw_[jc]) != np.sign(rc_ - rc_[jc])))[0][:6]]})
            OUT["rank_ties"] = ties
        print("cut", cut, OUT["cut"][cut], flush=True)
        del Pc

    # size: what binds below the wanted share count (ten starts pooled)
    OUT["size_binding"] = {}
    for rv in (0.005, 0.01, 0.015, 0.02):
        agg = defaultdict(int)
        for t0 in starts:
            for k, v in run(P, day, dict(BASE, risk=rv), t0)["cnt"].items(): agg[k] += v
        OUT["size_binding"][str(100 * rv)] = {k: r2(100 * agg.get(k, 0) / agg["entries"], 1) for k in ("cap25", "heat12", "cash")} | {"entries_ten_starts": agg["entries"]}
    print("size binding", OUT["size_binding"], flush=True)

    # 13. unseen stretch (full store)
    Pf = load(""); tl = next(t for t in range(Pf.T) if str(Pf.dates[t]) >= "2026-09-16"); df, _, _ = inputs(Pf, "full", tl, Pf.T - 2)
    t0 = min(df); ru = run(Pf, df, BASE, t0, t_last=Pf.T - 2); bu = basket(Pf, df, t0)
    OUT["unseen"] = {"signals": f"{Pf.dates[min(df)]} .. {Pf.dates[max(df)]}", "trades": len(ru["trades"]), "closed": sum(not x["open"] for x in ru["trades"]), "ret": r2(ru["ret"]),
                     "hold": r2(100 * (bu[-1] / EQ0 - 1)), "dd": r2(ru["dd"]), "marked_to": str(Pf.dates[-1])}
    print("unseen", OUT["unseen"], flush=True)
    paper = json.loads((ROOT / "web" / "public" / "data" / "paper_ledger_asym.json").read_text(encoding="utf-8"))
    rows = [x for x in paper["rows"] if x["lane"] == "LEADER_95"]; cl = [x for x in rows if x["status"] == "closed"]
    OUT["forward_paper"] = {"rows": len(rows), "closed": len(cl), "mean_r_net_closed": r2(np.mean([x["r_final_net"] for x in cl]), 4),
                            "closed_first_session_stop": sum(1 for x in cl if x.get("sessions") == 1 and x.get("exit_reason") == "stop"),
                            "picked": sum(1 for x in rows if x.get("picked")), "picked_closed": sum(1 for x in cl if x.get("picked")),
                            "picked_rows": [[x["sym"], x["signal_date"], x["status"], x.get("r_final_net")] for x in rows if x.get("picked")]}
    print("paper", OUT["forward_paper"], flush=True)

    # 14. builder comparison
    BB = B["baseline_corrected_loader"]["seasoned"]["starts"]
    OUT["vs_builder"] = {"baseline_returns_identical": [x["return_pct"] for x in BB["runs"]] == OUT["baseline"]["returns"],
                         "baseline_drawdowns_identical": [x["max_drawdown_pct"] for x in BB["runs"]] == OUT["baseline"]["drawdowns"],
                         "variants_identical": {k: (B["variants"]["table"][k]["starts"]["median_pct"], OUT["variants"][k]["median"], B["variants"]["table"][k]["starts"]["worst_pct"], OUT["variants"][k]["worst"])
                                                for k in VARIANTS}}


def trace_md():
    """every number in design/EDGE_HUNT_A_2026-11-16.md traced to design/data/edge_hunt_a.json leaves in their printed forms, plus the few
    values the generator derives (rupees = 150000 x (1 + pct/100), points per 1% risked, nine-tenths loss) and the rule's own constants"""
    import re
    import edge_hunt_a as E
    d = json.loads((DATA / "edge_hunt_a.json").read_text(encoding="utf-8")); md = (ROOT / "design" / "EDGE_HUNT_A_2026-11-16.md").read_text(encoding="utf-8")
    forms = set()


    def add(v):
        if isinstance(v, bool): return
        if isinstance(v, (int, float)):
            for s in (f"{v:+.1f}%", f"{v:.1f}%", f"{v}", f"{v:.1f}", f"{v:.2f}", f"{v:,.0f}", E._inr(v)[3:], f"{int(round(v))}"):
                forms.add(s.replace("Rs ", ""))
            forms.add(f"{v}%")
        elif isinstance(v, str):
            for x in re.findall(r"[\d.,:-]+", v): forms.add(x)


    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items(): forms.update(re.findall(r"\d[\d.]*", str(k))); walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
        else: add(o)


    walk(d)
    s = d["baseline_corrected_loader"]["seasoned"]["starts"]; hm = d["variants"]["hold_every_stock_median_pct"]; vt = d["variants"]["table"]; real = d["big_winners"]["real"]
    for pct in (s["median_pct"], s["worst_pct"], hm): add(150000 * (1 + pct / 100))
    add(round(vt["risk0.5"]["starts"]["median_pct"] / 0.5, 1)); add(round(s["median_pct"] / 1, 1)); add(real["top_decile_rs"] - real["total_rs"])
    add(min(x["median_pct"] for x in d["big_winners"]["jackknife_single_best"])); add(min(x["worst_pct"] for x in d["big_winners"]["jackknife_single_best"]))
    for x in s["runs"]: forms.add(x["start_signal"][2:])
    # registered constants of the rule (prose, from the registration, not results)
    const = {"1", "2", "3", "5", "8", "10", "12", "15", "20", "25", "40", "50", "63", "95", "100", "500", "2.5", "0.5", "0.20%", "1%", "2%", "5%", "25%", "12%", "40%", "90%",
             "1,50,000", "2010", "2025", "2026", "16", "C1", "C2", "C3", "C4", "C5", "C6", "2x", "3x", "50-95", "95th", "20th", "40th", "0.5%", "1.5%", "3.4", "117", "114",
             "20261116", "20261116-114", "20261116-117", "2026-11-16", "126", "21", "12-1", "5th", "50th"}
    bad = []
    for m in re.finditer(r"(?<![A-Za-z_/])[-+]?\d[\d,]*(?:\.\d+)?%?", md):
        tok = m.group(0).rstrip(","); core = tok.lstrip("+")
        cands = {tok, core, core.rstrip("%"), tok.rstrip("%"), core.lstrip("-")}
        if cands & forms or cands & const: continue
        bad.append((tok, md[max(0, m.start() - 50):m.end() + 20].replace("\n", " ")))
    n = len(re.findall(r"(?<![A-Za-z_/])[-+]?\d[\d,]*(?:\.\d+)?%?", md))
    print("numbers checked:", len(re.findall(r"(?<![A-Za-z_/])[-+]?\d[\d,]*(?:\.\d+)?%?", md)), "untraced:", len(bad))
    for b in bad: print(b)
    return n, bad


G = {}


def _cjob(args):
    k, seed = args; res = run(G["P"], G["day"], BASE, G["t0"], seed=seed, kind=k); r = np.array([x["r"] for x in res["trades"]])
    return (k, seed, res["end"], len(r), int((r >= 5).sum()))


if __name__ == "__main__":
    if "--trace" in sys.argv: trace_md()
    else: main()
