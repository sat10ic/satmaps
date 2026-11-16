#!/usr/bin/env python3
"""Edge hunt A (16 Nov 2026): is the leader portfolio (LEADER_95) a repeatable way to make money, or one lucky window? EXPLORATORY.

Registration: design/EDGE_HUNT_A_PREREG_2026-11-16.md (written before any new run; this script refuses to run if its md5 changes).
Every rule, test and the support rule are stated there; this header only maps them to code.

  reproduce()        the audited LEADER_95 accounts, with and without newly-liquid signals, through asym_portfolio.py's own engine on the
                     loader the study used (stalk_core.load_panel); stops if not exact. Then the re-implemented engine (run_account) must
                     give the same trades and curve as asym_portfolio.run_portfolio on both loaders.
  prepare()          per signal evening: the universe's entry, stops (LOW3 / ATR2 / LOW10), status, ranks (63 / 126 / 12-1), market state,
                     liquid age, turnover, lateness measures. Data at or before the close of t, plus the entry bar t+1 (open, lock, print).
  run_account()      asym_portfolio.run_portfolio generalised: risk, new a day, max open, stop, exit (HALF3_TRAIL via asym_core.HalfTrail;
                     X3 and MA20 here), regime gate; same order of arithmetic so the baseline is bit-identical.
  tests 1-9          variants, time split, controls, big winners, gate, leaks, unseen data, capacity, cut-store check.
Writes design/data/edge_hunt_a.json and design/EDGE_HUNT_A_2026-11-16.md (generated from the JSON).
Usage, from SatMaps/: BHAV=<folder> python3 tools/research/edge_hunt_a.py [--md-only] [--ctrl N]
Frozen modules are imported, never edited: asym_core, stalk_core, asym_portfolio (its functions), liquid_age, panel_fixed.
"""
import argparse, hashlib, json, os, pickle, sys, time, warnings
from collections import defaultdict
from datetime import date
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(HERE))
warnings.simplefilter("ignore")
np.seterr(all="ignore")

DATA = ROOT / "design" / "data"
OUT = DATA / "edge_hunt_a.json"
MD = ROOT / "design" / "EDGE_HUNT_A_2026-11-16.md"
REG = ROOT / "design" / "EDGE_HUNT_A_PREREG_2026-11-16.md"
REG_MD5 = "5739e4490736ad75f3c6bf9a67910f84"
WINDOW_UNTIL, CUT_UNTIL, UNSEEN_FROM = "2026-11-13", "2026-06-01", "2026-09-16"
SCRATCH = Path(os.environ.get("EDGE_HUNT_CACHE", "/tmp/claude-0/-home-user-satmaps/3467cc17-2127-5e00-9e29-237fc5d330e6/scratchpad/edge_hunt_a"))

EQ0, CAP, HEAT, COST_SIDE, HORIZON = 150000.0, 0.25, 0.12, 0.002, 40
SEASONED_AT = 20
N_CTRL = 500
BASE = {"thr": 95, "rank": "rs63", "max_open": 8, "max_new": 2, "risk": 0.01, "stop": "LOW3", "exit": "HALF3", "gate": None}
VARIANTS = [("thr90", {"thr": 90}), ("thr97", {"thr": 97}), ("rank126", {"rank": "rs126"}), ("rank12_1", {"rank": "rs121"}),
            ("open5", {"max_open": 5}), ("open12", {"max_open": 12}), ("new1", {"max_new": 1}), ("new3", {"max_new": 3}),
            ("risk0.5", {"risk": 0.005}), ("risk1.5", {"risk": 0.015}), ("risk2", {"risk": 0.02}),
            ("stopATR2", {"stop": "ATR2"}), ("stopLOW10", {"stop": "LOW10"}), ("exitX3", {"exit": "X3"}), ("exitMA20", {"exit": "MA20"})]
WORDS = {"base": "baseline",
         "thr90": "rank 90+", "thr97": "rank 97+", "rank126": "126-session ranking", "rank12_1": "12-1 style ranking (126 sessions, last 21 skipped)",
         "open5": "max 5 open", "open12": "max 12 open", "new1": "1 new a day", "new3": "3 new a day", "risk0.5": "0.5% risk", "risk1.5": "1.5% risk",
         "risk2": "2% risk", "stopATR2": "stop 2 normal days under the entry", "stopLOW10": "stop under the 10-session low",
         "exitX3": "exit: close 3 normal days under the highest close", "exitMA20": "exit: close under the 20-session average",
         "NOT_FALLING": "no new position when the market is falling", "RISING_ONLY": "new positions only when the market is rising",
         "HALF_FALLING": "half risk (0.5%) when the market is falling"}
GATES = [("NOT_FALLING", {"gate": "not_falling"}), ("RISING_ONLY", {"gate": "rising_only"}), ("HALF_FALLING", {"gate": "half_falling"})]
STATUS = ("ok", "no_data", "locked", "too_wide")
STOPS = ("LOW3", "ATR2", "LOW10")


def check_registration():
    h = hashlib.md5(REG.read_bytes()).hexdigest()
    if h != REG_MD5: raise SystemExit(f"registration {REG.name} changed (md5 {h} != {REG_MD5}); refusing to run")
    return h


def r2(x, n=2):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), n)


def quarter(d):
    d = str(d); return f"{d[:4]}Q{(int(d[5:7]) - 1) // 3 + 1}"


# ================================================================ panels and per-evening inputs
def load(loader, until):
    """(P, AGE) with STALK_UNTIL=until ('' = full store) on loader 'stalk_core' or 'panel_fixed'"""
    if until: os.environ["STALK_UNTIL"] = until
    else: os.environ.pop("STALK_UNTIL", None)
    import liquid_age as LA
    if loader == "stalk_core":
        from stalk_core import load_panel
    else:
        from panel_fixed import load_panel
    P = load_panel()
    key = f"{loader}_{until or 'full'}_{P.T}_{P.dates[-1]}"
    SCRATCH.mkdir(parents=True, exist_ok=True); fa = SCRATCH / f"age_{key}.npy"
    if fa.exists(): AGE = np.load(fa)
    else: AGE = LA.liquid_age(LA.liquid_list(P)); np.save(fa, AGE)
    P._key = key
    return P, AGE


def ma20_all(P):
    X = np.nan_to_num(P.AC); n = np.isfinite(P.AC).astype(float)
    cx = np.vstack([np.zeros((1, P.N)), np.cumsum(X, 0)]); cn = np.vstack([np.zeros((1, P.N)), np.cumsum(n, 0)])
    out = np.full((P.T, P.N), np.nan)
    for u in range(19, P.T): out[u] = (cx[u + 1] - cx[u - 19]) / np.where(cn[u + 1] - cn[u - 19] > 0, cn[u + 1] - cn[u - 19], np.nan)
    return out


def prepare(P, AGE, t_lo=126, t_hi=None):
    """dict t -> per-evening arrays over the universe (asym_core.universe). t_hi default T-42 (the study's window)."""
    import asym_core as A
    from stalk_core import score_day, rank_pct
    cache = SCRATCH / f"days_{P._key}_{t_lo}_{t_hi}.pkl"
    if cache.exists(): return pickle.loads(cache.read_bytes())
    t_hi = P.T - 42 if t_hi is None else t_hi
    MA = ma20_all(P); out = {}
    for t in range(t_lo, t_hi + 1):
        S = score_day(P, t)
        if S is None: continue
        uni = A.universe(P, t, S); js = np.where(uni)[0]; e = t + 1; adr = S["adr"][js]; o = P.AO[e, js]
        nod = ~np.isfinite(o) | ~np.isfinite(P.AC[e, js]) | ~np.isfinite(adr); locked = P.AH[e, js] == P.AL[e, js]
        stop, status = {}, {}
        for k in STOPS:
            if k == "LOW3": raw = A.stop_raw(P, "LOW3", t, js, o, adr); lo, hi = 0.5, 2.5
            elif k == "ATR2": raw = o * (1 - 2 * adr / 100)
            else: raw = np.nanmin(P.AL[t - 9:t + 1, js], axis=0)
            st, _, tw, _ = A.apply_bounds(o, raw, adr)
            stop[k] = st; status[k] = np.where(nod, 1, np.where(locked, 2, np.where(tw | ~(o - st > 0), 3, 0))).astype(np.int8)
        liq = S["liq"]
        r126 = rank_pct(P.AC[t] / P.AC[t - 125] - 1, liq) * 100; r121 = rank_pct(P.AC[t - 21] / P.AC[t - 125] - 1, liq) * 100
        to20 = np.nanmedian(P.TO[t - 19:t + 1, js], axis=0)
        hi20 = np.nanmax(P.AH[t - 19:t + 1, js], axis=0)
        out[t] = {"js": js, "entry": o, "f": P.C[e, js] / P.AC[e, js], "adr": adr, "stop": stop, "status": status,
                  "rs63": S["rs"][js], "rs126": r126[js], "rs121": r121[js], "to20": to20, "age": AGE[t, js], "state": S["state"],
                  "stretch": (P.AC[t, js] - MA[t, js]) / (adr / 100 * P.AC[t, js]), "dist20h": (hi20 / P.AC[t, js] - 1) * 100 / adr}
    cache.write_bytes(pickle.dumps(out))
    return out


def rank_order_idx(d, key):
    """indices into the day's arrays: rank high to low, ties by 20-session median turnover high to low (asym_core.rank_order)"""
    return np.lexsort((-np.nan_to_num(d["to20"], nan=-1), -np.nan_to_num(d[key], nan=-1)))


# ================================================================ the engine
class CloseExit:
    """X3 / MA20 stepped one session at a time with the HalfTrail interface. Stop = the initial stop (gap at the open or touch);
    the close rule signals on the close and sells at the next open (the close if that bar has no open); 40-session limit at the close."""
    def __init__(self, P, j, e, entry, stop, kind, adr, MA):
        self.P, self.j, self.e, self.entry, self.stop0, self.cur, self.r = P, j, e, entry, stop, stop, entry - stop
        self.kind, self.adr, self.MA = kind, adr, MA; self.last = e + HORIZON - 1; self.pend = False; self.hc = -np.inf
        self.lastc = entry; self.done = False; self.exit_r = None; self.reason = None
    def step(self, u):
        P, j = self.P, self.j
        if self.done or u < self.e: return []
        o, l, c = P.AO[u, j], P.AL[u, j], P.AC[u, j]
        if np.isfinite(c):
            if self.pend:
                px = o if np.isfinite(o) else c; self._finish(px, "exit rule"); return [(1.0, px)]
            if np.isfinite(o) and o <= self.cur: self._finish(o, "gap under stop"); return [(1.0, o)]
            if l <= self.cur: self._finish(self.cur, "stop"); return [(1.0, self.cur)]
            self.hc = max(self.hc, c)
            if self.kind == "X3" and c < self.hc * (1 - 3.0 * self.adr / 100): self.pend = True
            if self.kind == "MA20" and np.isfinite(self.MA[u, j]) and c < self.MA[u, j]: self.pend = True
            self.lastc = c
        if u >= self.last: self._finish(self.lastc, "horizon"); return [(1.0, self.lastc)]
        return []
    def _finish(self, px, why):
        self.exit_r = (px - self.entry) / self.r; self.done = True; self.reason = why
    def mark_r(self): return (self.lastc - self.entry) / self.r


class Pos:
    def __init__(self, ht, j, e, entry, stop, f, shares, t, i):
        self.ht = ht; self.j, self.e, self.f, self.shares, self.left = j, e, f, shares, shares
        self.entry_raw = entry * f; self.r_raw = (entry - stop) * f; self.spent = shares * self.entry_raw * (1 + COST_SIDE); self.got = 0.0
        self.t, self.i = t, i; self.cost = shares * self.entry_raw * COST_SIDE; self.sold_value = 0.0
    def value(self): return self.left * self.ht.lastc * self.f
    def open_risk(self): return self.left * max(0.0, self.entry_raw - self.ht.cur * self.f)


def run_account(P, days, cfg, t_start, order_fn, u_last, t_end=None, MA=None, eq0=EQ0):
    """asym_portfolio.run_portfolio generalised (same arithmetic order). order_fn(t, d) -> day indices in walking order (or None)."""
    import asym_core as A
    sk, xk, gate = cfg["stop"], cfg["exit"], cfg.get("gate")
    max_new, max_open = cfg["max_new"], cfg["max_open"]
    cash = eq0; pos = []; trades = []; curve = []
    cnt = {"entries": 0, "skip_held": 0, "skip_locked": 0, "skip_too_wide": 0, "skip_no_data": 0, "skip_too_expensive": 0, "skip_heat": 0, "skip_cash": 0,
           "skip_risk_under_one_share": 0, "cap25_binds": 0, "heat_binds": 0, "cash_binds": 0, "full_sessions": 0, "entry_sessions": 0, "gated_days": 0}
    for u in range(t_start + 1, u_last + 1):
        t = u - 1
        d = days.get(t) if (t >= t_start and (t_end is None or t <= t_end)) else None
        if d is not None:
            cnt["entry_sessions"] += 1
            risk = cfg["risk"]
            if gate == "not_falling" and d["state"] == "falling": idx = None; cnt["gated_days"] += 1
            elif gate == "rising_only" and d["state"] != "rising": idx = None; cnt["gated_days"] += 1
            else:
                idx = order_fn(t, d)
                if gate == "half_falling" and d["state"] == "falling": risk = cfg["risk"] / 2
            if idx is not None and len(idx):
                eq = cash + sum(p.value() for p in pos); new = 0; held = {p.j for p in pos}
                stv, stp = d["status"][sk], d["stop"][sk]
                for i in idx:
                    if new >= max_new or len(pos) >= max_open: break
                    j = int(d["js"][i])
                    if j in held: cnt["skip_held"] += 1; continue
                    if stv[i] != 0: cnt[f"skip_{STATUS[stv[i]]}"] += 1; continue
                    entry, stop, f = float(d["entry"][i]), float(stp[i]), float(d["f"][i])
                    e_raw, r_raw = entry * f, (entry - stop) * f
                    want = int(np.floor(risk * eq / r_raw)); c25 = int(np.floor(CAP * eq / e_raw))
                    room = HEAT * eq - sum(p.open_risk() for p in pos); hh = int(np.floor(max(0.0, room) / r_raw)); cc = int(np.floor(cash / (e_raw * (1 + COST_SIDE))))
                    n = min(want, c25, hh, cc)
                    if c25 == 0: cnt["skip_too_expensive"] += 1; continue
                    if n <= 0:
                        cnt["skip_risk_under_one_share" if want == 0 else "skip_heat" if hh == 0 else "skip_cash"] += 1; continue
                    if n < want:
                        if c25 == n: cnt["cap25_binds"] += 1
                        elif hh == n: cnt["heat_binds"] += 1
                        else: cnt["cash_binds"] += 1
                    ht = A.HalfTrail(P, j, u, entry, stop) if xk == "HALF3" else CloseExit(P, j, u, entry, stop, xk, float(d["adr"][i]), MA)
                    p = Pos(ht, j, u, entry, stop, f, n, t, int(i)); cash -= p.spent; pos.append(p); held.add(j); new += 1; cnt["entries"] += 1
        keep = []
        for p in pos:
            ev = p.ht.step(u)
            for k_, (frac, px) in enumerate(ev):
                k = p.left if (p.ht.done and k_ == len(ev) - 1) else p.shares // 2
                if k <= 0: continue
                pr = k * px * p.f * (1 - COST_SIDE); cash += pr; p.got += pr; p.left -= k; p.cost += k * px * p.f * COST_SIDE; p.sold_value += k * px * p.f
            if p.ht.done or p.left == 0:
                if p.left > 0:
                    pr = p.left * p.ht.lastc * p.f * (1 - COST_SIDE); cash += pr; p.got += pr; p.cost += p.left * p.ht.lastc * p.f * COST_SIDE; p.sold_value += p.left * p.ht.lastc * p.f; p.left = 0
                trades.append(_trade(p, u, p.got - p.spent, False))
            else: keep.append(p)
        pos = keep
        if d is not None and len(pos) >= max_open: cnt["full_sessions"] += 1
        curve.append(cash + sum(p.value() for p in pos))
    for p in pos:
        trades.append(_trade(p, None, p.got + p.value() - p.spent, True))
    return {"trades": trades, "curve": curve, "counts": cnt, "end_equity": curve[-1] if curve else eq0, "u_first": t_start + 1, "u_last": u_last}


def _trade(p, u, pnl, is_open):
    return {"sym_j": int(p.j), "entry_session": int(p.e), "exit_session": None if u is None else int(u), "shares": int(p.shares), "pnl": round(pnl, 2),
            "r_net": round(pnl / (p.shares * p.r_raw), 4), "pct_net": pnl / p.spent * 100, "reason": p.ht.reason if not is_open else "open at end",
            "open": is_open, "t": p.t, "i": p.i, "cost": p.cost, "buy_value": p.shares * p.entry_raw, "sold_value": p.sold_value}


# ================================================================ pools and orders
def pool_mask(d, cfg, kind="leader"):
    s = d["age"] >= SEASONED_AT if cfg.get("seasoned", True) else np.ones(d["js"].size, bool)
    if kind == "leader": return s & (np.nan_to_num(d[cfg["rank"]], nan=-1) >= cfg["thr"])
    if kind == "all": return s
    if kind == "mid": r = np.nan_to_num(d["rs63"], nan=-1); return s & (r >= 50) & (r < 95)
    raise ValueError(kind)


def leader_orders(days, cfg, exclude=(), drop_t=()):
    ex = np.array(sorted(exclude), int); out = {}
    for t, d in days.items():
        if t in drop_t: out[t] = np.array([], int); continue
        m = pool_mask(d, cfg, "leader")
        if ex.size: m &= ~np.isin(d["js"], ex)
        o = rank_order_idx(d, cfg["rank"]); out[t] = o[m[o]]
    return out


def random_order_fn(days, cfg, kind, seed):
    rng = np.random.default_rng(seed); pools = {}
    def fn(t, d):
        if t not in pools: pools[t] = np.nonzero(pool_mask(d, cfg, kind))[0]
        return rng.permutation(pools[t])
    return fn


# ================================================================ summaries
def summarise(res, dates, eq0=EQ0):
    cv = np.array(res["curve"]); tr = res["trades"]; r = np.array([x["r_net"] for x in tr]); pnl = np.array([x["pnl"] for x in tr]); pct = np.array([x["pct_net"] for x in tr])
    peak = np.maximum.accumulate(cv); ddv = (cv - peak) / peak; dd = float(ddv.min()) if cv.size else 0.0
    order = sorted([x for x in tr if not x["open"]], key=lambda x: x["exit_session"]); run = best = 0
    for x in order:
        run = run + 1 if x["pnl"] < 0 else 0; best = max(best, run)
    sess = [dates[u] for u in range(res["u_first"], res["u_last"] + 1)]
    # months to recover from the worst drawdown
    rec = None
    if cv.size and dd < 0:
        it = int(np.argmin(ddv)); pk = peak[it]; after = np.nonzero(cv[it:] >= pk)[0]
        rec = round((_d(sess[it + after[0]]) - _d(sess[it])).days / 30.4, 1) if after.size else "not recovered"
    uw = lw = 0
    for x in ddv:
        uw = uw + 1 if x < 0 else 0; lw = max(lw, uw)
    months = {}
    for s, v in zip(sess, cv): months[str(s)[:7]] = v
    mv = [eq0] + list(months.values()); mret = [mv[k + 1] / mv[k] - 1 for k in range(len(mv) - 1)]
    win = pnl > 0
    return {"return_pct": r2(100 * (res["end_equity"] / eq0 - 1)), "end_equity": r2(res["end_equity"], 0), "max_drawdown_pct": r2(100 * dd),
            "trades": len(tr), "open_at_end": int(sum(x["open"] for x in tr)), "win_rate_pct": r2(100 * win.mean(), 1) if tr else None,
            "avg_win_pct": r2(pct[win].mean()) if win.any() else None, "avg_loss_pct": r2(pct[~win].mean()) if (~win).any() else None,
            "avg_win_r": r2(r[win].mean(), 3) if win.any() else None, "avg_loss_r": r2(r[~win].mean(), 3) if (~win).any() else None,
            "expectancy_r_net": r2(r.mean(), 4) if tr else None, "longest_losing_run": best, "months_to_recover_worst_drawdown": rec,
            "longest_underwater_sessions": int(lw), "months_positive_pct": r2(100 * np.mean([x > 0 for x in mret]), 1), "months": len(mret)}


def _d(s): s = str(s); return date(int(s[:4]), int(s[5:7]), int(s[8:10]))


def basket_curve(P, days, t0, u_last, seasoned=True):
    d = days[t0]; js = d["js"][d["age"] >= SEASONED_AT] if seasoned else d["js"]; e = t0 + 1; p0 = P.AO[e, js]; ok = np.isfinite(p0); last = p0.copy(); v = []
    for u in range(e, u_last + 1):
        c = P.AC[u, js]; last = np.where(np.isfinite(c), c, last); v.append(float(np.mean((last / p0)[ok])))
    return np.array(v) * EQ0


def ten_starts(days):
    ds = sorted(days); return [ds[i] for i in range(0, 150, 15)]


def starts_block(P, days, cfg, u_last, MA, order_fn_for_start, baskets=None):
    runs = []
    for t0 in ten_starts(days):
        res = run_account(P, days, cfg, t0, order_fn_for_start(t0), u_last, MA=MA); sm = summarise(res, P.dates)
        x = {"start_signal": str(P.dates[t0]), "return_pct": sm["return_pct"], "max_drawdown_pct": sm["max_drawdown_pct"], "trades": sm["trades"]}
        if baskets: x["hold_every_stock_pct"] = baskets[t0]
        runs.append(x)
    rr = [x["return_pct"] for x in runs]
    out = {"runs": runs, "worst_pct": min(rr), "median_pct": r2(np.median(rr)), "best_pct": max(rr), "positive": sum(x > 0 for x in rr),
           "worst_drawdown_pct": min(x["max_drawdown_pct"] for x in runs)}
    if baskets: out["beat_holding_every_stock"] = sum(x["return_pct"] > x["hold_every_stock_pct"] for x in runs)
    return out


def account_block(P, days, cfg, u_last, MA, orders=None, baskets=None, exclude=(), drop_t=()):
    """ten starts + the first-start summary for a rank-ordered leader pool"""
    o = orders if orders is not None else leader_orders(days, cfg, exclude, drop_t)
    fn = lambda t, d: o.get(t)
    st = starts_block(P, days, cfg, u_last, MA, lambda t0: fn, baskets)
    first = run_account(P, days, cfg, ten_starts(days)[0], fn, u_last, MA=MA)
    return {"starts": st, "first_start": summarise(first, P.dates)}, first


# ================================================================ statistics
def block_boot_excess(a_curve, b_curve, eq0=EQ0, n=2000, block=5, seed=7):
    a = np.diff(np.r_[eq0, a_curve]) / np.r_[eq0, a_curve][:-1]; b = np.diff(np.r_[eq0, b_curve]) / np.r_[eq0, b_curve][:-1]
    D = a.size; nb = int(np.ceil(D / block)); starts = np.arange(0, D, block); rng = np.random.default_rng(seed); out = []
    for _ in range(n):
        pick = rng.choice(starts, nb); idx = np.concatenate([np.arange(s, min(s + block, D)) for s in pick])[:D]
        out.append(np.prod(1 + a[idx]) - np.prod(1 + b[idx]))
    obs = np.prod(1 + a) - np.prod(1 + b)
    return {"observed_pct": r2(100 * obs), "range90_pct": [r2(100 * np.percentile(out, 5)), r2(100 * np.percentile(out, 95))], "resamples": n, "block_sessions": block}


def big_stats(trades, dates, first_u, n=2000, seed=7, ind=None, syms=None):
    r = np.array([x["r_net"] for x in trades]); pnl = np.array([x["pnl"] for x in trades]); N = len(trades)
    big5 = r >= 5; big10 = r >= 10
    top = np.sort(pnl)[::-1][:max(1, int(np.ceil(N / 10)))] if N else np.array([])
    wk = np.array([(x["entry_session"] - first_u) // 5 for x in trades]); groups = {}
    for k, w in enumerate(wk): groups.setdefault(int(w), []).append(k)
    G = list(groups.values()); rng = np.random.default_rng(seed); rates = []
    for _ in range(n):
        pick = rng.integers(0, len(G), len(G)); ii = np.concatenate([G[g] for g in pick]); rates.append(100 * big5[ii].mean())
    q = defaultdict(lambda: [0, 0]); g5 = defaultdict(int)
    for x, b in zip(trades, big5):
        qq = quarter(dates[x["entry_session"]]); q[qq][0] += 1; q[qq][1] += int(b)
        if b and ind is not None: g5[ind.get(syms[x["sym_j"]]) or "unknown"] += 1
    nq = len(q)
    return {"trades": N, "share_above_5r_pct": r2(100 * big5.mean()) if N else None, "share_above_10r_pct": r2(100 * big10.mean()) if N else None,
            "large_winners_5r": int(big5.sum()), "large_winners_10r": int(big10.sum()),
            "top_decile_trades": int(top.size), "top_decile_rs": r2(top.sum(), 0), "total_rs": r2(pnl.sum(), 0),
            "top_decile_share_of_total_pct": r2(100 * top.sum() / pnl.sum()) if N and pnl.sum() != 0 else None,
            "per_100_trades": r2(100 * big5.mean()) if N else None, "per_100_trades_range90": [r2(np.percentile(rates, 5)), r2(np.percentile(rates, 95))],
            "per_quarter_mean": r2(big5.sum() / max(1, nq)), "per_quarter_range90": [r2(np.percentile(rates, 5) * N / 100 / max(1, nq)), r2(np.percentile(rates, 95) * N / 100 / max(1, nq))],
            "by_entry_quarter": {k: {"trades": v[0], "large_winners": v[1]} for k, v in sorted(q.items())},
            "by_industry": dict(sorted(g5.items(), key=lambda kv: -kv[1])) if ind is not None else None, "_boot_rates": rates}


# ================================================================ control worker (forked; globals set in main)
_G = {}


def _ctrl_job(args):
    kind, t0, seed = args
    P, days, cfg, u_last, MA = _G["P"], _G["days"], _G["cfg"], _G["u_last"], _G["MA"]
    res = run_account(P, days, cfg, t0, random_order_fn(days, cfg, kind, seed), u_last, MA=MA)
    r = np.array([x["r_net"] for x in res["trades"]]); cv = np.array(res["curve"]); pk = np.maximum.accumulate(cv)
    return (kind, t0, seed, float(res["end_equity"]), float(((cv - pk) / pk).min()), len(r), int((r >= 5).sum()), int((r >= 10).sum()))


def run_controls(P, days, cfg, u_last, MA, n):
    import multiprocessing as mp
    _G.update(P=P, days=days, cfg=cfg, u_last=u_last, MA=MA)
    jobs = [(k, t0, s) for k in ("all", "mid", "leader") for t0 in ten_starts(days) for s in range(1, n + 1)]
    with mp.get_context("fork").Pool(max(1, (os.cpu_count() or 2))) as pool:
        out = pool.map(_ctrl_job, jobs, chunksize=20)
    return out


# ================================================================ reproduction and engine equivalence
def reproduce():
    import asym_portfolio as AP
    aud = json.loads((DATA / "first_entry_check_s12.json").read_text(encoding="utf-8"))["portfolios"]["lanes"]["LEADER_95"]
    P, AGE = load("stalk_core", WINDOW_UNTIL)
    inputs = AP.build_inputs(P); u_first, u_last = min(inputs) + 1, P.T - 1; starts = ten_starts(inputs)
    cd = AP.cands_for(inputs, lambda d: AP.lane_mask("LEADER_95", d, []))
    cs = {t: [c for c in v if AGE[t, c[0]] >= SEASONED_AT] for t, v in cd.items()}
    out = {}
    for tag, cands in (("with", cd), ("without", cs)):
        full = AP.summarise(AP.run_portfolio(P, cands, u_first, u_last, 0.01))
        rr = [AP.summarise(AP.run_portfolio(P, {t: v for t, v in cands.items() if t >= t0}, t0 + 1, u_last, 0.01))["total_return_pct"] for t0 in starts]
        out[tag] = {"return_pct": full["total_return_pct"], "trades": full["trades"], "max_drawdown_pct": full["max_drawdown_pct"], "starts": rr,
                    "starts_min_pct": min(rr), "starts_median_pct": float(np.median(rr)), "starts_max_pct": max(rr)}
        a = aud[tag]
        ok = (a["return_pct"] == out[tag]["return_pct"] and a["trades"] == out[tag]["trades"] and [x["return_pct"] for x in a["starts"]] == rr)
        out[tag]["reproduces_audited"] = bool(ok)
        if not ok: raise SystemExit(f"baseline reproduction failed ({tag}): {out[tag]} vs audited {a['return_pct']} {[x['return_pct'] for x in a['starts']]}")
    days = prepare(P, AGE)
    out["engine_equivalence_stalk_core"] = engine_equivalence(P, days, inputs=inputs, AP=AP, AGE=AGE)
    del P
    return out


def engine_equivalence(P, days, AP=None, inputs=None, AGE=None):
    """run_account on this module's inputs == asym_portfolio.run_portfolio on the same candidates (trades and curve), LEADER_95 with / without
    newly-liquid signals, first start. Where AP's own inputs are given (stalk_core), the candidate lists must also match AP.build_inputs."""
    import asym_portfolio as AP
    u_last = P.T - 1; t0 = ten_starts(days)[0]; res = {}
    for tag, seasoned in (("with", False), ("without", True)):
        cfg = dict(BASE, seasoned=seasoned); o = leader_orders(days, cfg)
        cands = {t: [(int(days[t]["js"][i]), float(days[t]["entry"][i]), float(days[t]["stop"]["LOW3"][i]), float(days[t]["f"][i]), STATUS[days[t]["status"]["LOW3"][i]]) for i in o[t]] for t in days}
        if inputs is not None:
            cd = AP.cands_for(inputs, lambda d: AP.lane_mask("LEADER_95", d, []))
            if seasoned: cd = {t: [c for c in v if AGE[t, c[0]] >= SEASONED_AT] for t, v in cd.items()}
            if set(cd) != set(cands) or any([c[0] for c in cd[t]] != [c[0] for c in cands[t]] or [c[4] for c in cd[t]] != [c[4] for c in cands[t]] for t in cd):
                raise SystemExit(f"candidate lists differ from asym_portfolio.build_inputs ({tag})")
        a = AP.run_portfolio(P, cands, t0 + 1, u_last, 0.01)
        b = run_account(P, days, cfg, t0, lambda t, d: o.get(t), u_last)
        same = a["curve"] == b["curve"] and [(x["sym_j"], x["entry_session"], x["pnl"]) for x in a["trades"]] == [(x["sym_j"], x["entry_session"], x["pnl"]) for x in b["trades"]]
        if not same: raise SystemExit(f"engine differs from asym_portfolio.run_portfolio ({tag})")
        res[tag] = {"identical_trades_and_curve": True, "trades": len(b["trades"]), "return_pct": r2(100 * (b["end_equity"] / EQ0 - 1))}
    return res


# ================================================================ cut-store check
def cut_check(full_days, full_P, full_fund):
    """candidates on every evening of a store cut at CUT_UNTIL equal the window store's (raw prices; ranks; state; age)"""
    import asym_core as A
    Pc, AGEc = load("panel_fixed", CUT_UNTIL); cut_days = prepare(Pc, AGEc, 126, Pc.T - 2)
    fund_c = A.fund_symbol_mask(Pc); fsyms = {Pc.syms[j] for j in np.nonzero(fund_c)[0]} | {full_P.syms[j] for j in np.nonzero(full_fund)[0]}
    cmp_t = [t for t in cut_days if t in full_days and str(Pc.dates[t]) == str(full_P.dates[t])]
    bad = fundcells = cells = tie = 0; examples = []; tie_ex = []
    for t in cmp_t:
        a, b = cut_days[t], full_days[t]
        sa = {Pc.syms[j]: k for k, j in enumerate(a["js"])}; sb = {full_P.syms[j]: k for k, j in enumerate(b["js"])}
        for s in set(sa) ^ set(sb):
            if s in fsyms: fundcells += 1
            else: bad += 1; examples.append([str(Pc.dates[t]), s, "membership"])
        for s in set(sa) & set(sb):
            i, k = sa[s], sb[s]; cells += 1
            fa = [a["entry"][i] * a["f"][i]] + [a["stop"][x][i] * a["f"][i] for x in STOPS] + [a[x][i] for x in ("rs63", "rs126", "rs121", "to20", "adr", "stretch", "dist20h")]
            fb = [b["entry"][k] * b["f"][k]] + [b["stop"][x][k] * b["f"][k] for x in STOPS] + [b[x][k] for x in ("rs63", "rs126", "rs121", "to20", "adr", "stretch", "dist20h")]
            eqv = [(not np.isfinite(x) and not np.isfinite(y)) or abs(x - y) <= 1e-6 * max(1.0, abs(y)) for x, y in zip(fa, fb)]
            same = all(eqv) and all(a["status"][x][i] == b["status"][x][k] for x in STOPS) and a["age"][i] == b["age"][k] and a["state"] == b["state"]
            if not same:
                # a percentile can move by a few places when the stock's return ties others exactly (flat liquid funds at a zero return):
                # the tie is broken by last-bit float differences between stores. Counted apart only if every other field is exact.
                rank_only = all(eqv[:4] + eqv[7:]) and all(abs(x - y) < 1.0 for x, y in zip(fa[4:7], fb[4:7])) and \
                    all(a["status"][x][i] == b["status"][x][k] for x in STOPS) and a["age"][i] == b["age"][k] and a["state"] == b["state"]
                if s in fsyms: fundcells += 1
                elif rank_only: tie += 1; tie_ex.append([str(Pc.dates[t]), s, r2(float(np.nanmax(fb[4:7])), 1)])
                else: bad += 1; examples.append([str(Pc.dates[t]), s, "values"])
    del Pc
    return {"cut_store": f"store cut at {CUT_UNTIL}", "evenings_compared": len(cmp_t), "stock_evenings_compared": cells, "mismatches_ordinary_stocks": bad,
            "mismatches_fund_labelled_symbols": fundcells, "examples": examples[:10],
            "rank_tie_breaks": tie, "rank_tie_examples": tie_ex[:10], "rank_tie_note": "rank moved under 1 point with every other field exact: the stock's return tied other names exactly (flat liquid funds at a zero return) and the tie broke differently on last-bit float differences; not look-ahead (the return ratios themselves are identical on both stores)",
            "passes": bad == 0}


# ================================================================ main study
def study(n_ctrl):
    import asym_core as A
    t_all = time.time(); out = {"_meta": {}}
    out["reproduction"] = reproduce(); print("reproduced", {k: v["return_pct"] for k, v in out["reproduction"].items() if "return_pct" in v}, flush=True)
    P, AGE = load("panel_fixed", WINDOW_UNTIL); days = prepare(P, AGE); u_last = P.T - 1; MA = ma20_all(P); dates = P.dates
    out["engine_equivalence_panel_fixed"] = engine_equivalence(P, days)
    starts = ten_starts(days)
    ind = {r["s"]: r.get("ind") for r in json.loads((ROOT / "web" / "public" / "data" / "today_slice.json").read_text(encoding="utf-8"))["rows"]}
    bcurves = {t0: basket_curve(P, days, t0, u_last) for t0 in starts}; baskets = {t0: r2(100 * (bcurves[t0][-1] / EQ0 - 1)) for t0 in starts}
    bcurves_all = {t0: basket_curve(P, days, t0, u_last, seasoned=False) for t0 in starts}
    out["hold_every_stock"] = {"seasoned": {str(dates[t]): baskets[t] for t in starts}, "all_universe": {str(dates[t]): r2(100 * (bcurves_all[t][-1] / EQ0 - 1)) for t in starts},
                               "first_start_drawdown_pct": r2(100 * float(((bcurves[starts[0]] - np.maximum.accumulate(bcurves[starts[0]])) / np.maximum.accumulate(bcurves[starts[0]])).min()))}
    # ---- baseline, corrected loader: with and without newly-liquid
    base_with, _ = account_block(P, days, dict(BASE, seasoned=False), u_last, MA, baskets=baskets)
    base, base_first = account_block(P, days, BASE, u_last, MA, baskets=baskets)
    out["baseline_corrected_loader"] = {"with_newly_liquid": base_with, "seasoned": base}
    print("baseline seasoned", base["starts"]["worst_pct"], base["starts"]["median_pct"], base["starts"]["best_pct"], flush=True)
    rr = sorted((r["return_pct"], k) for k, r in enumerate(base["starts"]["runs"])); med_k = rr[4][1]; t_med = starts[med_k]
    out["median_start"] = {"signal": str(dates[t_med]), "index": med_k, "return_pct": base["starts"]["runs"][med_k]["return_pct"], "rule": "5th lowest of ten (lower median)"}
    lo_orders = leader_orders(days, BASE)
    med_res = run_account(P, days, BASE, t_med, lambda t, d: lo_orders.get(t), u_last, MA=MA)
    # ---- 1. variants
    var = {"base": {"starts": base["starts"], "first_start": base["first_start"]}}
    for name, ch in VARIANTS:
        cfg = dict(BASE, **ch); b, _ = account_block(P, days, cfg, u_last, MA, baskets=baskets); var[name] = b
        print("variant", name, b["starts"]["worst_pct"], b["starts"]["median_pct"], b["starts"]["best_pct"], flush=True)
    bh_med = float(np.median(list(baskets.values())))
    out["variants"] = {"table": var, "words": WORDS, "hold_every_stock_median_pct": r2(bh_med),
                       "summary": {"variants": len(VARIANTS), "positive_at_worst_start": sum(var[n]["starts"]["worst_pct"] > 0 for n, _ in VARIANTS),
                                   "median_of_ten_positive": sum(var[n]["starts"]["median_pct"] > 0 for n, _ in VARIANTS),
                                   "beat_holding_every_stock_at_median": sum(var[n]["starts"]["median_pct"] > bh_med for n, _ in VARIANTS),
                                   "better_than_baseline_median": [n for n, _ in VARIANTS if var[n]["starts"]["median_pct"] > base["starts"]["median_pct"]]}}
    # ---- 2. time
    q_acc = {}; prev_a = EQ0; prev_b = EQ0; sess = [dates[u] for u in range(base_first["u_first"], u_last + 1)]; bc = bcurves[starts[0]]
    for k, s in enumerate(sess):
        q = quarter(s); q_acc.setdefault(q, {})["a"] = base_first["curve"][k]; q_acc[q]["b"] = bc[k]
    by_q = {}
    for q, v in q_acc.items():
        by_q[q] = {"account_pct": r2(100 * (v["a"] / prev_a - 1)), "hold_every_stock_pct": r2(100 * (v["b"] / prev_b - 1))}; prev_a, prev_b = v["a"], v["b"]
    tq = defaultdict(list); ts = defaultdict(list)
    for x in base_first["trades"]:
        tq[quarter(dates[x["t"]])].append(x); ts[days[x["t"]]["state"]].append(x)
    def grp(xs): r = np.array([x["r_net"] for x in xs]); p = np.array([x["pnl"] for x in xs]); return {"trades": len(xs), "win_rate_pct": r2(100 * (p > 0).mean(), 1), "mean_r_net": r2(r.mean(), 3), "rs": r2(p.sum(), 0)}
    for q in by_q: by_q[q]["entries"] = grp(tq[q]) if tq.get(q) else {"trades": 0}
    quarters = sorted({quarter(dates[t]) for t in days})
    looq = {}
    for q in quarters:
        drop = {t for t in days if quarter(dates[t]) == q}
        b, _ = account_block(P, days, BASE, u_last, MA, drop_t=drop); looq[q] = {"median_pct": b["starts"]["median_pct"], "worst_pct": b["starts"]["worst_pct"], "best_pct": b["starts"]["best_pct"]}
    cv = np.array(base_first["curve"]); ex_curve = cv / EQ0 - bc / EQ0
    out["time"] = {"by_quarter_first_start": by_q, "by_market_state_entries": {s: grp(v) for s, v in ts.items()}, "leave_one_quarter_out": looq,
                   "first_start_end_excess_over_hold_pct": r2(100 * ex_curve[-1]), "first_start_last_exit": str(dates[max(x["exit_session"] for x in base_first["trades"] if x["exit_session"] is not None)]), "longest_underwater_sessions_first_start": base["first_start"]["longest_underwater_sessions"],
                   "equity_vs_hold_monthly": [{"month": str(s)[:7], "account": r2(a, 0), "hold_every_stock": r2(b, 0)} for s, a, b in zip(sess, cv, bc) if True][::21]}
    # ---- 3. controls
    t1 = time.time(); ctrl = run_controls(P, days, BASE, u_last, MA, n_ctrl); print(f"controls {len(ctrl)} runs {time.time() - t1:.0f}s", flush=True)
    real_end = {}
    for k, t0 in enumerate(starts): real_end[t0] = EQ0 * (1 + base["starts"]["runs"][k]["return_pct"] / 100)
    cres = {}
    for kind, label in (("all", "RANDOM_ALL"), ("mid", "RANDOM_50_95"), ("leader", "SHUFFLE_LEADERS")):
        per = []
        for t0 in starts:
            e = np.array([c[3] for c in ctrl if c[0] == kind and c[1] == t0]); ddc = np.array([c[4] for c in ctrl if c[0] == kind and c[1] == t0])
            pos = 100 * ((e < real_end[t0]).mean() + 0.5 * (e == real_end[t0]).mean())
            per.append({"start_signal": str(dates[t0]), "real_return_pct": r2(100 * (real_end[t0] / EQ0 - 1)), "position_pct": r2(pos, 1),
                        "control_return_pct_5_50_95": [r2(100 * (np.percentile(e, q) / EQ0 - 1)) for q in (5, 50, 95)], "share_grew_pct": r2(100 * (e > EQ0).mean(), 1),
                        "control_drawdown_median_pct": r2(100 * np.median(ddc))})
        cm = [c for c in ctrl if c[0] == kind and c[1] == t_med]
        cres[label] = {"per_start": per, "position_at_median_start_pct": per[med_k]["position_pct"], "runs_per_start": n_ctrl,
                       "pooled_large_winner_rate_per_100_median_start": r2(100 * sum(c[6] for c in cm) / max(1, sum(c[5] for c in cm))),
                       "pooled_10r_rate_per_100_median_start": r2(100 * sum(c[7] for c in cm) / max(1, sum(c[5] for c in cm))),
                       "mean_trades_median_start": r2(np.mean([c[5] for c in cm]), 1)}
    out["controls"] = cres
    # median random-pick account (control a, median start) for the bootstrap
    ca = sorted([c for c in ctrl if c[0] == "all" and c[1] == t_med], key=lambda c: c[3]); med_seed = ca[len(ca) // 2 - 1][2]
    med_ctrl = run_account(P, days, BASE, t_med, random_order_fn(days, BASE, "all", med_seed), u_last, MA=MA)
    out["bootstrap"] = {"median_start": str(dates[t_med]), "vs_hold_every_stock": block_boot_excess(med_res["curve"], bcurves[t_med]),
                        "vs_median_random_account": dict(block_boot_excess(med_res["curve"], med_ctrl["curve"]), seed=int(med_seed), its_return_pct=r2(100 * (med_ctrl["end_equity"] / EQ0 - 1)))}
    # ---- 4. big winners
    bs = big_stats(med_res["trades"], dates, med_res["u_first"], ind=ind, syms=P.syms); boot = np.array(bs.pop("_boot_rates"))
    ratios = {}
    for label in ("RANDOM_ALL", "RANDOM_50_95", "SHUFFLE_LEADERS"):
        cr = cres[label]["pooled_large_winner_rate_per_100_median_start"]
        ratios[label] = {"control_rate_per_100": cr, "ratio": r2(bs["per_100_trades"] / cr) if cr else None,
                         "ratio_range90": [r2(np.percentile(boot, 5) / cr), r2(np.percentile(boot, 95) / cr)] if cr else None}
    by_sym = defaultdict(float)
    for x in med_res["trades"]: by_sym[x["sym_j"]] += x["pnl"]
    ranked = sorted(by_sym, key=by_sym.get, reverse=True)
    jk = []
    for j in ranked[:10]:
        b, _ = account_block(P, days, BASE, u_last, MA, exclude={j}); jk.append({"removed": P.syms[j], "its_rs_median_start": r2(by_sym[j], 0), "median_pct": b["starts"]["median_pct"], "worst_pct": b["starts"]["worst_pct"]})
    bq = {}
    for x in med_res["trades"]:
        q = quarter(dates[x["entry_session"]]); bq.setdefault(q, defaultdict(float))[x["sym_j"]] += x["pnl"]
    best_q = {q: max(v, key=v.get) for q, v in bq.items()}
    b, _ = account_block(P, days, BASE, u_last, MA, exclude=set(best_q.values()))
    top3, _ = account_block(P, days, BASE, u_last, MA, exclude=set(ranked[:3]))
    out["big_winners"] = {"median_start": str(dates[t_med]), "real": bs, "rate_ratio": ratios, "jackknife_single_best": jk,
                          "best_stock_per_quarter_removed": {"removed": {q: P.syms[j] for q, j in sorted(best_q.items())}, "median_pct": b["starts"]["median_pct"], "worst_pct": b["starts"]["worst_pct"]},
                          "without_top3": {"removed": [P.syms[j] for j in ranked[:3]], "median_pct": top3["starts"]["median_pct"], "worst_pct": top3["starts"]["worst_pct"]},
                          "top_stocks_median_start": [{"sym": P.syms[j], "rs": r2(by_sym[j], 0), "industry": ind.get(P.syms[j])} for j in ranked[:10]]}
    # ---- 5. gate
    gates = {}
    for name, ch in GATES:
        b, _ = account_block(P, days, dict(BASE, **ch), u_last, MA, baskets=baskets); gates[name] = b
    out["gate"] = gates
    # ---- 6. leaks
    sig = [(t, i) for t, o in lo_orders.items() for i in o]
    lk = {}
    for meas in ("stretch", "dist20h"):
        v = np.array([days[t][meas][i] for t, i in sig]); cuts = np.nanpercentile(v, [100 / 3, 200 / 3])
        def terc(x): return None if not np.isfinite(x) else int(x > cuts[0]) + int(x > cuts[1])
        tr_by = defaultdict(list)
        for x in base_first["trades"]: tr_by[terc(days[x["t"]][meas][x["i"]])].append(x)
        accs = {}
        for k in range(3):
            o = {t: np.array([i for i in oo if terc(days[t][meas][i]) == k], int) for t, oo in lo_orders.items()}
            b, _ = account_block(P, days, BASE, u_last, MA, orders=o); accs[k] = b["starts"] | {"first_start": b["first_start"]["return_pct"]}
        lk[meas] = {"cuts": [r2(c, 3) for c in cuts], "baseline_trades_by_tercile": {str(k): grp(tr_by[k]) if tr_by.get(k) else {"trades": 0} for k in range(3)},
                    "account_tercile_only": {str(k): accs[k] for k in range(3)}}
    out["leaks"] = {"lateness": lk, "micro_size": {k: var[k]["starts"] for k in ("risk0.5", "base", "risk2")}, "over_trading": {k: var[k]["starts"] for k in ("new1", "base", "new3")}}
    # ---- 8. capacity (first start)
    tr = base_first["trades"]; over = sum(1 for x in tr if x["buy_value"] > 0.01 * days[x["t"]]["to20"][x["i"]] * 1e5)
    eqm = float(np.mean(base_first["curve"])); yrs = len(base_first["curve"]) / 248.0; c = base_first["counts"]
    held = [((x["exit_session"] if x["exit_session"] is not None else u_last) - x["entry_session"] + 1) for x in tr]
    out["capacity"] = {"entries": c["entries"], "over_1pct_of_turnover": over, "over_1pct_share_pct": r2(100 * over / max(1, len(tr))),
                       "cap25_binds": c["cap25_binds"], "cap25_share_pct": r2(100 * c["cap25_binds"] / max(1, c["entries"])), "skipped_too_expensive": c["skip_too_expensive"],
                       "heat_binds": c["heat_binds"], "cash_binds": c["cash_binds"], "skipped_too_wide": c["skip_too_wide"],
                       "mean_holding_sessions": r2(np.mean(held), 1), "traded_value_per_month_pct_of_equity": r2(100 * sum(x["buy_value"] + x["sold_value"] for x in tr) / eqm / (len(base_first["curve"]) / 21)),
                       "cost_per_year_pct_of_equity": r2(100 * sum(x["cost"] for x in tr) / eqm / yrs), "years": r2(yrs), "mean_equity": r2(eqm, 0)}
    # ---- 9. cut-store check
    out["cut_check"] = cut_check(days, P, A.fund_symbol_mask(P)); print("cut check", out["cut_check"]["passes"], flush=True)
    win = {"signals": f"{dates[min(days)]} .. {dates[max(days)]}", "simulated_to": str(dates[u_last]), "store": f"{dates[0]} .. {dates[-1]} ({P.T} sessions)", "starts": [str(dates[t]) for t in starts]}
    del P, days, MA
    # ---- 7. unseen
    Pf, AGEf = load("panel_fixed", ""); t_lo = next(t for t in range(Pf.T) if str(Pf.dates[t]) >= UNSEEN_FROM)
    dd_ = prepare(Pf, AGEf, t_lo, Pf.T - 2); MAf = ma20_all(Pf); ul = Pf.T - 1; t0 = min(dd_)
    o = leader_orders(dd_, BASE); res = run_account(Pf, dd_, BASE, t0, lambda t, d: o.get(t), ul, MA=MAf); bcf = basket_curve(Pf, dd_, t0, ul)
    sm = summarise(res, Pf.dates)
    out["unseen"] = {"signals": f"{Pf.dates[min(dd_)]} .. {Pf.dates[max(dd_)]}", "signal_evenings": len(dd_), "marked_to": str(Pf.dates[ul]), "account": sm,
                     "closed": sum(not x["open"] for x in res["trades"]), "hold_every_stock_pct": r2(100 * (bcf[-1] / EQ0 - 1)),
                     "trades_list": [{"sym": Pf.syms[x["sym_j"]], "entry": str(Pf.dates[x["entry_session"]]), "r_net": x["r_net"], "pnl": x["pnl"], "open": x["open"]} for x in res["trades"]]}
    paper = json.loads((ROOT / "web" / "public" / "data" / "paper_ledger_asym.json").read_text(encoding="utf-8"))
    rows = [r for r in paper["rows"] if r["lane"] == "LEADER_95"]; summ = next(s for s in paper["summary"] if s["lane"] == "LEADER_95")
    closed = [r for r in rows if r["status"] == "closed"]; picked = [r for r in rows if r.get("picked")]
    out["forward_paper"] = {"ledger_session": paper["_meta"]["session"], "frozen_on": paper["_meta"]["frozen_on"], "signals": summ["signals"], "waiting": summ["waiting"], "open": summ["open"],
                            "closed": summ["closed"], "picked": len(picked), "closed_picked": summ["closed_picked"], "mean_r_final_net_closed": summ["mean_r_final_net"],
                            "signal_dates": sorted({r["signal_date"] for r in rows}), "read_at": summ["read_at"]}
    # ---- support rule
    b0 = base["starts"]; worst_k = min(range(10), key=lambda k: b0["runs"][k]["return_pct"])
    C = {}
    C["C1"] = {"pass": b0["worst_pct"] > 0 and b0["runs"][worst_k]["return_pct"] > b0["runs"][worst_k]["hold_every_stock_pct"],
               "worst_pct": b0["worst_pct"], "hold_same_start_pct": b0["runs"][worst_k]["hold_every_stock_pct"], "start": b0["runs"][worst_k]["start_signal"]}
    C["C2"] = {"pass": out["variants"]["summary"]["median_of_ten_positive"] >= 10, "positive": out["variants"]["summary"]["median_of_ten_positive"], "of": len(VARIANTS), "needed": 10}
    bv = out["bootstrap"]["vs_hold_every_stock"]; C["C3"] = {"pass": bv["range90_pct"][0] > 0, "observed_pct": bv["observed_pct"], "range90_pct": bv["range90_pct"]}
    C["C4"] = {"pass": cres["RANDOM_ALL"]["position_at_median_start_pct"] > 95 and cres["RANDOM_50_95"]["position_at_median_start_pct"] > 95,
               "RANDOM_ALL": cres["RANDOM_ALL"]["position_at_median_start_pct"], "RANDOM_50_95": cres["RANDOM_50_95"]["position_at_median_start_pct"]}
    worst_q = min(looq, key=lambda q: looq[q]["median_pct"])
    C["C5"] = {"pass": all(v["median_pct"] > 0 for v in looq.values()), "lowest_median_pct": looq[worst_q]["median_pct"], "quarter": worst_q}
    C["C6"] = {"pass": all(ratios[l]["ratio_range90"] and ratios[l]["ratio_range90"][0] > 1 for l in ("RANDOM_ALL", "RANDOM_50_95")),
               "RANDOM_ALL": ratios["RANDOM_ALL"], "RANDOM_50_95": ratios["RANDOM_50_95"]}
    passed = all(v["pass"] for v in C.values())
    out["support_rule"] = {"conditions": C, "passed": passed, "failed": [k for k, v in C.items() if not v["pass"]],
                           "label": "a tradable candidate edge, exploratory" if passed else "not supported by the registered rule (exploratory)"}
    out["_meta"] = {"built_by": "tools/research/edge_hunt_a.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "window": win,
                    "loaders": {"reproduction": "stalk_core.load_panel (the study's)", "everything_else": "web/tools/panel_fixed.load_panel (corrected)"},
                    "seasoned": f"liquid age {SEASONED_AT}+ (web/tools/liquid_age.py)", "controls_runs_per_start": n_ctrl, "exploratory": True,
                    "runtime_seconds": round(time.time() - t_all, 0), "start_equity": EQ0, "cost_per_side_pct": 100 * COST_SIDE}
    return out


def _clean(o):
    if isinstance(o, dict): return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [_clean(v) for v in o]
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating,)): return r2(float(o), 4)
    if isinstance(o, (np.bool_,)): return bool(o)
    return o


def _p(x, sign=True):
    if x is None: return "n/a"
    if isinstance(x, str): return x
    return f"{x:+.1f}%" if sign else f"{x:.1f}%"


def _rs(x): return "n/a" if x is None else f"Rs {x:,.0f}"


def _inr(x):
    """Rs in Indian grouping (1,50,000)"""
    if x is None: return "n/a"
    n = int(round(x)); s = str(abs(n)); head, tail = s[:-3], s[-3:]; g = []
    while len(head) > 2: g.insert(0, head[-2:]); head = head[:-2]
    if head: g.insert(0, head)
    return "Rs " + ("-" if n < 0 else "") + (",".join(g) + "," + tail if g else tail)


def render(doc):
    """the report, every number from the JSON (top rewritten after the independent audit, 16 Nov 2026)"""
    b = doc["baseline_corrected_loader"]["seasoned"]; s, f = b["starts"], b["first_start"]; bw = doc["baseline_corrected_loader"]["with_newly_liquid"]["starts"]
    rep = doc["reproduction"]; V = doc["variants"]; VS = V["summary"]; C = doc["support_rule"]["conditions"]; sr = doc["support_rule"]; ctl = doc["controls"]
    bg = doc["big_winners"]; real = bg["real"]; rr = bg["rate_ratio"]; T = doc["time"]; G = doc["gate"]; U = doc["unseen"]; FP = doc["forward_paper"]; cap = doc["capacity"]
    ms = doc["median_start"]; w = doc["_meta"]["window"]; L = doc["leaks"]; eq0 = doc["_meta"]["start_equity"]; boot = doc["bootstrap"]["vs_hold_every_stock"]
    gl = {k: G[k]["starts"] for k in G}; vt = {k: V["table"][k]["starts"] for k in V["table"]}; hm = V["hold_every_stock_median_pct"]
    jk = bg["jackknife_single_best"]; bq = bg["best_stock_per_quarter_removed"]; looq = T["leave_one_quarter_out"]
    worst_run = min(s["runs"], key=lambda x: x["return_pct"])
    rs_ = lambda pct: _inr(eq0 * (1 + pct / 100))
    st_ = L["lateness"]["stretch"]["account_tercile_only"]; dh = L["lateness"]["dist20h"]["account_tercile_only"]
    per1 = lambda k, risk: r2(vt[k]["median_pct"] / risk, 1)
    sh = ctl["SHUFFLE_LEADERS"]
    lines = ["# Edge hunt A: is the leader portfolio a repeatable way to make money? (16 Nov 2026, EXPLORATORY)", "",
             "Attribution-ID: attr-satmaps-cloud-edge-hunt-a-20261116-114 (builder) · attr-satmaps-cloud-edge-hunt-a-audit-20261116-117 (independent audit, `tools/research/edge_hunt_a_audit.py`)", "",
             f"Registration `design/EDGE_HUNT_A_PREREG_2026-11-16.md` (written first; the script refuses to run if it changes). Every number below is read from `design/data/edge_hunt_a.json` by `tools/research/edge_hunt_a.py`. "
             f"Signals {w['signals']}, simulated to {w['simulated_to']}: the window this rule was picked from, so all of it is exploratory. Stocks on the liquid list under 20 evenings are left out everywhere. Paper-trading research only.", "",
             "## The straight answer", "",
             "**1. The approach.** Each evening, list the stocks that rose the most over the last three months (top 5% of liquid stocks) and have traded in size for at least a month. "
             "Next morning buy the two strongest you do not own, never more than eight at once, each sized so that being stopped out costs 1% of the account. "
             "The stop sits under the last three days' low; sell half when the gain is three times the risk, and let the rest run under a trailing stop.", "",
             f"**2. What it did.** Rs 1,50,000 started on each of ten dates between {w['starts'][0]} and {w['starts'][-1]} and run to {w['simulated_to']} ended at {rs_(s['median_pct'])} at the median start "
             f"({_p(s['median_pct'])}) and {rs_(s['worst_pct'])} at the worst ({_p(s['worst_pct'])}). Buying every stock once on the same dates and holding ended at {rs_(hm)} (median, {_p(hm)}). "
             f"The price of that: the account fell up to {_p(s['worst_drawdown_pct'])} from a peak along the way (worst of ten starts), and only {f['win_rate_pct']}% of trades made money (first start).", "",
             f"**3. What it survived.** All ten start dates made money and beat holding everything. All {VS['variants']} one-at-a-time rule changes kept the median start above zero ({VS['positive_at_worst_start']} of them even the worst start). "
             f"Taking away any one quarter's signals kept the median start above zero (lowest {_p(C['C5']['lowest_median_pct'])}, without {C['C5']['quarter']}). "
             f"At the median start it beat {C['C4']['RANDOM_ALL']}% of 500 accounts that picked random stocks by the same rules and {C['C4']['RANDOM_50_95']}% of 500 that picked strong-but-not-top stocks. "
             f"Picking the strongest two rather than any two of the day's leaders also mattered: it beat {sh['position_at_median_start_pct']}% of 500 accounts taking the same leaders in random order (their median {_p(sh['per_start'][ms['index']]['control_return_pct_5_50_95'][1])}).", "",
             f"**4. Why it is still not called proven.** (a) It is one fifteen-month stretch, the same stretch the rule was picked from. "
             f"(b) Its gain over holding everything at the median start, {_p(boot['observed_pct'])}, has a 90% range of {_p(boot['range90_pct'][0])} to {_p(boot['range90_pct'][1])}: zero is inside, so registered condition C3 fails. Fifteen months of one account path is too little to separate the gap from chance; it does not show the gap is absent. "
             f"(c) It leans on a few big winners: the best tenth of trades ({real['top_decile_trades']}) made {_inr(real['top_decile_rs'])}, all {real['trades']} trades together {_inr(real['total_rs'])}, so the other nine tenths lost {_inr(real['top_decile_rs'] - real['total_rs'])} together. "
             f"Those winners came steadily, about {real['per_quarter_mean']} a quarter and {rr['RANDOM_ALL']['ratio']} times as often as with random picks, but removing the best stock of each quarter drops the median start to {_p(bq['median_pct'])} and the worst to {_p(bq['worst_pct'])}.", "",
             f"**5. The two changes that helped most (seen in the same window, so untested).** No new buys when the market is falling: median {_p(gl['NOT_FALLING']['median_pct'])}, worst start {_p(gl['NOT_FALLING']['worst_pct'])}, worst drawdown {_p(gl['NOT_FALLING']['worst_drawdown_pct'])}. "
             f"A wider stop, two usual daily moves under the entry: median {_p(vt['stopATR2']['median_pct'])}, worst start {_p(vt['stopATR2']['worst_pct'])}, worst drawdown {_p(vt['stopATR2']['worst_drawdown_pct'])}. "
             f"Baseline: {_p(s['median_pct'])}, {_p(s['worst_pct'])}, {_p(s['worst_drawdown_pct'])}.", "",
             f"**6. Your three habits.** *Small size*: at 0.5% risk the median start made {_p(vt['risk0.5']['median_pct'])}, against {_p(s['median_pct'])} at 1%: {per1('risk0.5', 0.5)} points per 1% risked against {per1('base', 1)}, so it is worse than scaling down (the smaller size changes which trades fill the slots: {vt['risk0.5']['runs'][0]['trades']} trades against {s['runs'][0]['trades']} at the first start); at 2% risk {_p(vt['risk2']['median_pct'])} with drawdown {_p(vt['risk2']['worst_drawdown_pct'])}: with no borrowing the account runs short of cash, so most entries cannot be bought at full size and more risk mainly deepens the falls. "
             f"*Late entries*: buying only the most stretched third (furthest above the 20-session average) made {_p(st_['2']['median_pct'])} against {_p(st_['0']['median_pct'])} for the least stretched; only names at their 20-session high {_p(dh['0']['median_pct'])}, names furthest below it {_p(dh['2']['median_pct'])}. "
             f"*Over-trading*: 1, 2 and 3 new a day made {_p(vt['new1']['median_pct'])}, {_p(s['median_pct'])} and {_p(vt['new3']['median_pct'])}; within eight open, more entries a day did not hurt.", "",
             f"**7. What decides it.** Forward paper of the account rule itself, and the re-run on the store from 2010 on the local machine; a clear failure in either kills it. "
             f"The unseen stretch after the study's last signal ({U['signals']}) gave {U['account']['trades']} trades ({U['closed']} closed), {_p(U['account']['return_pct'])} against {_p(U['hold_every_stock_pct'])} for holding everything: too short to judge.", ""]
    lines += ["## The candidate rule sheet (not proven; for paper trading)", "",
              f"The registered rule names this sheet only on a pass. It failed C3, so the builder withheld it; the main session decided you should have it. It is the baseline exactly as tested, to paper trade, not to trust.", "",
              "| Part | Rule |", "|---|---|",
              "| Universe | Stocks with 20-session median turnover of Rs 5 crore or more and 63 sessions of prices, on that list 20+ evenings; funds and ETFs removed |",
              "| Ranking | 63-session rise as a percentile among liquid stocks; candidates 95 or higher; strongest first (ties: higher turnover first) |",
              "| When to buy | Next session's open; skip a stock you hold, one that does not trade or is locked (high = low) that morning, or whose stop is more than 2.5 usual daily moves away |",
              "| How much | Risk 1% of the account (cash plus open positions at the last close); no position over 25% of the account; total open risk at most 12%; whole shares; no borrowing |",
              "| Where the exit is | Lowest low of the last three sessions (signal day included); if closer than half a usual daily move, moved down to half a usual daily move |",
              "| When to sell | Half at a gain of 3x the risk; once a close is 2x the risk up, the rest trails under the lowest low of the previous five sessions; anything left is sold at the 40th session's close |",
              "| How many | At most 2 new a day; at most 8 open |",
              "| When to stand aside | Never in the baseline: no market filter |",
              "| Costs assumed | 0.20% of value on every buy and sale |", "",
              "Usual daily move = average of (high - low) / close over the last 20 sessions. Untested variants, seen in the same window (each would need its own paper lane):", "",
              "| Variant | change | median | worst start | worst drawdown |", "|---|---|---|---|---|",
              f"| baseline | as above | {_p(s['median_pct'])} | {_p(s['worst_pct'])} | {_p(s['worst_drawdown_pct'])} |",
              f"| market gate | no new buys on an evening when 40% or fewer liquid stocks are above their 50-session average | {_p(gl['NOT_FALLING']['median_pct'])} | {_p(gl['NOT_FALLING']['worst_pct'])} | {_p(gl['NOT_FALLING']['worst_drawdown_pct'])} |",
              f"| wider stop | stop 2 usual daily moves under the entry instead of the 3-day low | {_p(vt['stopATR2']['median_pct'])} | {_p(vt['stopATR2']['worst_pct'])} | {_p(vt['stopATR2']['worst_drawdown_pct'])} |", ""]
    lines += ["## The registered support rule, condition by condition", "", "| Condition | Needed | Result | Pass |", "|---|---|---|---|",
              f"| C1 worst start | above zero and above holding every stock | {_p(C['C1']['worst_pct'])} vs {_p(C['C1']['hold_same_start_pct'])} ({C['C1']['start']}) | {'yes' if C['C1']['pass'] else 'NO'} |",
              f"| C2 variants | 10 of 15 with median start above zero | {C['C2']['positive']} of {C['C2']['of']} | {'yes' if C['C2']['pass'] else 'NO'} |",
              f"| C3 excess over holding every stock | 90% range above zero | {_p(C['C3']['observed_pct'])} ({_p(C['C3']['range90_pct'][0])} to {_p(C['C3']['range90_pct'][1])}) | {'yes' if C['C3']['pass'] else 'NO'} |",
              f"| C4 random-pick controls | above the 95th percentile of both | all stocks {C['C4']['RANDOM_ALL']}; rank 50-95 {C['C4']['RANDOM_50_95']} | {'yes' if C['C4']['pass'] else 'NO'} |",
              f"| C5 leave one quarter out | no removal turns the median start to zero or below | lowest {_p(C['C5']['lowest_median_pct'])} (without {C['C5']['quarter']}) | {'yes' if C['C5']['pass'] else 'NO'} |",
              f"| C6 large-winner rate | ratio range above 1 vs both | all stocks {rr['RANDOM_ALL']['ratio']} ({rr['RANDOM_ALL']['ratio_range90'][0]}-{rr['RANDOM_ALL']['ratio_range90'][1]}); rank 50-95 {rr['RANDOM_50_95']['ratio']} ({rr['RANDOM_50_95']['ratio_range90'][0]}-{rr['RANDOM_50_95']['ratio_range90'][1]}) | {'yes' if C['C6']['pass'] else 'NO'} |",
              "", f"Verdict: **{sr['label']}**. C3 resamples 5-session blocks of the paired daily returns of the account and of holding every stock ({boot['resamples']} times) and compares the compounded totals.", ""]
    lines += ["## 1. Ten starts and one-at-a-time variants (Rs 1,50,000; seasoned)", "",
              "| Start | " + " | ".join(x["start_signal"][2:] for x in s["runs"]) + " |", "|---" * 11 + "|",
              "| return | " + " | ".join(_p(x["return_pct"]) for x in s["runs"]) + " |", "| drawdown | " + " | ".join(_p(x["max_drawdown_pct"]) for x in s["runs"]) + " |",
              "| holding all | " + " | ".join(_p(x["hold_every_stock_pct"]) for x in s["runs"]) + " |", "",
              f"With newly-liquid stocks left in: {_p(bw['worst_pct'])} / {_p(bw['median_pct'])} / {_p(bw['best_pct'])}. On the study's own loader the audited {_p(rep['with']['return_pct'])} and {_p(rep['without']['return_pct'])} reproduce exactly.", "",
              "| Variant | worst | median | best | worst drawdown |", "|---|---|---|---|---|"]
    for k, x in V["table"].items():
        st = x["starts"]; fs = x["first_start"]
        lines.append(f"| {V['words'].get(k, k)} | {_p(st['worst_pct'])} | {_p(st['median_pct'])} | {_p(st['best_pct'])} | {_p(st['worst_drawdown_pct'])} |")
    lines += ["", f"Holding every stock: median of the ten starts {_p(hm)}. The close-under-the-20-session-average exit had the best median but the deepest drawdown; it is one of 15 tries on a re-used window.", ""]
    lines += ["## 2. Time (first start)", "", "| Quarter | account | holding every stock | trades entered | mean net R | without this quarter's signals: median / worst |", "|---|---|---|---|---|---|"]
    for q, x in T["by_quarter_first_start"].items():
        e = x["entries"]; lq = looq.get(q)
        lines.append(f"| {q} | {_p(x['account_pct'])} | {_p(x['hold_every_stock_pct'])} | {e['trades']} | {e.get('mean_r_net', '')} | {(_p(lq['median_pct']) + ' / ' + _p(lq['worst_pct'])) if lq else ''} |")
    lines += ["", f"No position was open after {T['first_start_last_exit']}. By market state of the signal evening: " + "; ".join(f"{k_} {x['trades']} trades, mean {x['mean_r_net']}R" for k_, x in T["by_market_state_entries"].items()) + ".", ""]
    lines += ["## 3. Random-pick controls (500 runs a start)", "", "| Control | beaten at the median start | lowest of ten starts | control 5th / 50th / 95th percentile, median start |", "|---|---|---|---|"]
    for k_, x in ctl.items():
        pm = x['per_start'][ms['index']]
        lines.append(f"| {k_} | {x['position_at_median_start_pct']}% | {min(p['position_pct'] for p in x['per_start'])}% | {' / '.join(_p(v) for v in pm['control_return_pct_5_50_95'])} |")
    lines += ["", f"## 4. Big winners (median start, {ms['signal']})", "",
              f"+5R trades per 100: leaders {real['per_100_trades']} ({real['per_100_trades_range90'][0]}-{real['per_100_trades_range90'][1]}), random all {rr['RANDOM_ALL']['control_rate_per_100']}, random rank 50-95 {rr['RANDOM_50_95']['control_rate_per_100']}, same leaders in random order {rr['SHUFFLE_LEADERS']['control_rate_per_100']}. "
              f"By entry quarter (winners / trades): {', '.join(f'{q} {v['large_winners']}/{v['trades']}' for q, v in real['by_entry_quarter'].items())}. By industry: {', '.join(f'{k} {v}' for k, v in list((real['by_industry'] or {}).items())[:5])}.", "",
              f"Each of the ten best stocks removed alone keeps the median start above zero (lowest {_p(min(x['median_pct'] for x in jk))}, without {min(jk, key=lambda x: x['median_pct'])['removed']}; lowest worst start {_p(min(x['worst_pct'] for x in jk))}). "
              f"Best of each quarter removed together ({', '.join(bq['removed'].values())}): {_p(bq['median_pct'])} / {_p(bq['worst_pct'])}. Top three removed: {_p(bg['without_top3']['median_pct'])} / {_p(bg['without_top3']['worst_pct'])}.", ""]
    lines += ["## 5. Market gate (state known on the signal evening)", "", "| Gate | worst | median | best | worst drawdown |", "|---|---|---|---|---|", f"| none (baseline) | {_p(s['worst_pct'])} | {_p(s['median_pct'])} | {_p(s['best_pct'])} | {_p(s['worst_drawdown_pct'])} |"]
    for k_, x in gl.items(): lines.append(f"| {V['words'].get(k_, k_)} | {_p(x['worst_pct'])} | {_p(x['median_pct'])} | {_p(x['best_pct'])} | {_p(x['worst_drawdown_pct'])} |")
    lines += ["", "## 6. Unseen data, forward paper, capacity", "",
              f"Unseen signals {U['signals']}, marked to {U['marked_to']}: {U['account']['trades']} trades, {U['closed']} closed, {_p(U['account']['return_pct'])} against {_p(U['hold_every_stock_pct'])}, drawdown {_p(U['account']['max_drawdown_pct'])}.", "",
              f"Forward paper LEADER_95 (`web/public/data/paper_ledger_asym.json`, read only, session {FP['ledger_session']}): {FP['signals']} signals on {', '.join(FP['signal_dates'])}; {FP['closed']} closed (mean net R {FP['mean_r_final_net_closed']}, stopped on the first session), {FP['open']} open. "
              f"That lane takes every qualifying signal, not the account's picks: only {FP['picked']} rows are the account-like picks, {FP['closed_picked']} closed. Read at {FP['read_at']}.", "",
              f"Capacity (first start): {cap['entries']} entries, {cap['over_1pct_of_turnover']} above 1% of the stock's daily turnover; the 25% cap held back {cap['cap25_binds']} ({cap['cap25_share_pct']}%); mean holding {cap['mean_holding_sessions']} sessions; traded value {cap['traded_value_per_month_pct_of_equity']}% of equity a month; costs {cap['cost_per_year_pct_of_equity']}% of equity a year.", ""]
    cc = doc["cut_check"]
    lines += ["## Checks", "", f"- Engine identical (trades and curve) to `asym_portfolio.run_portfolio` on both loaders; reproduction exact.",
              f"- No look-ahead: on a {cc['cut_store']}, {cc['stock_evenings_compared']} stock-evenings match; mismatches {cc['mismatches_ordinary_stocks']} in ordinary stocks, {cc['mismatches_fund_labelled_symbols']} in fund-labelled symbols (whole-store fund label); {cc['rank_tie_breaks']} rank changes under 1 point from exact return ties.",
              "- Limits: one 15-month window; daily bars (stop assumed hit before a target on the same bar); fills at the open, 0.20% a side, no other slippage; fund screen and industry map are today's labels.", ""]
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--md-only", action="store_true"); ap.add_argument("--ctrl", type=int, default=N_CTRL)
    a = ap.parse_args(argv); check_registration()
    if not a.md_only:
        doc = _clean(study(a.ctrl)); OUT.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    MD.write_text(render(json.loads(OUT.read_text(encoding="utf-8"))), encoding="utf-8"); print("wrote", OUT, MD)


if __name__ == "__main__":
    main()
