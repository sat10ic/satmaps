#!/usr/bin/env python3
"""Edge hunt C (17 Nov 2026): a high-win-rate rule, and the leader rule on smaller stocks. EXPLORATORY.

Registration: design/EDGE_HUNT_C_PREREG_2026-11-17.md (written before any run; this script refuses to run if its md5 changes).

  Part 1  dip x trend filter x exit, 18 cells, per-trade results against a same-filter, same-volatility control; date-block bootstrap,
          Benjamini-Hochberg q; an account for the primary cell (LEAD x RSI2 x BOUNCE) with ten starts.
  Part 2  edge hunt A's frozen leader rule on the Rs 0.5-5 crore band with a 0.50% cost a side and no selling on a bar locked down;
          ten starts, holding every stock, 200 random accounts, jackknife, capacity.
The account engine (run_account_c) is edge_hunt_a.run_account with the exit, the stop, the cost and the pool as parameters;
test_edge_hunt_c.py asserts it reproduces edge hunt A's baseline account exactly.
Writes design/data/edge_hunt_c.json and design/EDGE_HUNT_C_2026-11-17.md (generated from the JSON).
Usage, from SatMaps/: BHAV=<folder> python3 tools/research/edge_hunt_c.py [--md-only]
Frozen modules are imported, never edited: asym_core, stalk_core, liquid_age, panel_fixed, edge_hunt_a.
"""
import argparse, hashlib, json, sys, time, warnings
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(HERE))
import edge_hunt_a as E

DATA = ROOT / "design" / "data"
OUT = DATA / "edge_hunt_c.json"
MD = ROOT / "design" / "EDGE_HUNT_C_2026-11-17.md"
REG = ROOT / "design" / "EDGE_HUNT_C_PREREG_2026-11-17.md"
REG_MD5 = "9729817dcee85de1db71d3ff3d1e15ae"
WINDOW_UNTIL, UNSEEN_FROM = "2026-11-13", "2026-09-16"
EQ0, CAP, HEAT = E.EQ0, E.CAP, E.HEAT
DIPS, FILTERS, EXITS = ("D3", "DROP2", "RSI2"), ("LEAD", "UP", "ANY"), ("BOUNCE", "T5")
PRIMARY = ("LEAD", "RSI2", "BOUNCE")
STOP_MOVES, COST_RT = 3.0, 0.40
N_BOOT, BLOCK, SEED = 2000, 10, 7
WIDE_MIN, BAND_LINE, MIN_PRICE = 50.0, 500.0, 20.0      # turnover in Rs lakh: 0.5 crore, 5 crore
N_CTRL_B = 200
DIP_CFG = {"max_new": 2, "max_open": 8, "risk": 0.01}
r2 = E.r2


def check_registration():
    h = hashlib.md5(REG.read_bytes()).hexdigest()
    if h != REG_MD5: raise SystemExit(f"registration {REG.name} changed (md5 {h} != {REG_MD5}); refusing to run")
    return h


# ================================================================ part 1: signs on the evening of t
def rsi2(P, t, js):
    g = l = None
    for u in range(t - 19, t + 1):
        ch = P.AC[u, js] - P.AC[u - 1, js]; ch = np.where(np.isfinite(ch), ch, 0.0)      # a missing print counts as no change
        up, dn = np.maximum(ch, 0), np.maximum(-ch, 0)
        g, l = (up, dn) if g is None else ((g + up) / 2, (l + dn) / 2)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(g + l > 0, 100 * g / (g + l), np.nan)


def signs(P, t, d):
    js = d["js"]; AC = P.AC; adr = d["adr"]
    with np.errstate(invalid="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        d3 = (AC[t, js] < AC[t - 1, js]) & (AC[t - 1, js] < AC[t - 2, js]) & (AC[t - 2, js] < AC[t - 3, js])
        drop2 = AC[t, js] <= np.nanmax(AC[t - 4:t + 1, js], axis=0) * (1 - 2 * adr / 100)
        rsi = rsi2(P, t, js)
        up = AC[t, js] > np.nanmean(AC[t - 49:t + 1, js], axis=0)
        lead = up & (np.nan_to_num(d["rs63"], nan=-1) >= 80)
    seas = d["age"] >= E.SEASONED_AT
    return {"D3": d3, "DROP2": drop2, "RSI2": np.nan_to_num(rsi, nan=99) <= 10, "rsi": rsi,
            "LEAD": lead & seas, "UP": up & seas, "ANY": seas.copy()}


def outcomes(P, t, js, adr, kind):
    """every stock of js bought at the open of t+1 with the exit `kind`; vectorised. Returns net %, exit session, valid, stopped."""
    e = t + 1; last = e + (10 if kind == "BOUNCE" else 5) - 1
    entry = P.AO[e, js].astype(float)
    with np.errstate(invalid="ignore"):
        valid = np.isfinite(entry) & np.isfinite(P.AC[e, js]) & np.isfinite(adr) & ~(P.AH[e, js] == P.AL[e, js])
        stop = entry * (1 - STOP_MOVES * adr / 100)
    n = js.size; px = np.full(n, np.nan); xu = np.full(n, -1); stopped = np.zeros(n, bool); pend = np.zeros(n, bool); lastc = entry.copy(); live = valid.copy()
    for u in range(e, last + 1):
        o, l, c = P.AO[u, js], P.AL[u, js], P.AC[u, js]
        with np.errstate(invalid="ignore"):
            has = np.isfinite(c) & live
            a = has & pend; px[a] = np.where(np.isfinite(o), o, c)[a]; xu[a] = u; live &= ~a; has &= ~a
            g = has & np.isfinite(o) & (o <= stop); px[g] = o[g]; xu[g] = u; stopped |= g; live &= ~g; has &= ~g
            s = has & (l <= stop); px[s] = stop[s]; xu[s] = u; stopped |= s; live &= ~s; has &= ~s
            if kind == "BOUNCE": pend |= has & (c > P.AH[u - 1, js])
        lastc = np.where(has, c, lastc)
        if u == last: px[live] = lastc[live]; xu[live] = u; live[:] = False
    net = (px / entry - 1) * 100 - COST_RT
    return net, xu, valid, stopped


class QuickExit:
    """BOUNCE / T5 stepped one session at a time with the HalfTrail interface (the account; also the second route for outcomes())."""
    def __init__(self, P, j, e, entry, stop, kind):
        self.P, self.j, self.e, self.entry, self.stop0, self.cur, self.r, self.kind = P, j, e, entry, stop, stop, entry - stop, kind
        self.last = e + (10 if kind == "BOUNCE" else 5) - 1; self.pend = False; self.lastc = entry; self.done = False; self.exit_r = None; self.reason = None; self.px = None
    def step(self, u):
        P, j = self.P, self.j
        if self.done or u < self.e: return []
        o, l, c = P.AO[u, j], P.AL[u, j], P.AC[u, j]
        if np.isfinite(c):
            if self.pend:
                px = o if np.isfinite(o) else c; self._finish(px, "bounce"); return [(1.0, px)]
            if np.isfinite(o) and o <= self.cur: self._finish(o, "gap under stop"); return [(1.0, o)]
            if l <= self.cur: self._finish(self.cur, "stop"); return [(1.0, self.cur)]
            if self.kind == "BOUNCE" and c > P.AH[u - 1, j]: self.pend = True
            self.lastc = c
        if u >= self.last: self._finish(self.lastc, "time limit"); return [(1.0, self.lastc)]
        return []
    def _finish(self, px, why):
        self.exit_r = (px - self.entry) / self.r; self.done = True; self.reason = why; self.px = px
    def mark_r(self): return (self.lastc - self.entry) / self.r


def bh(ps):
    ps = np.asarray(ps, float); n = ps.size; o = np.argsort(ps); q = np.empty(n); m = 1.0
    for k in range(n - 1, -1, -1):
        m = min(m, ps[o[k]] * n / (k + 1)); q[o[k]] = m
    return q


def boot(ts, net, ex, evenings, n=N_BOOT, block=BLOCK, seed=SEED):
    """evenings resampled in blocks of consecutive evenings; trade-weighted means. Returns (net 90% range, excess 90% range, excess p)."""
    pos = {t: k for k, t in enumerate(evenings)}; D = len(evenings); sn = np.zeros(D); sx = np.zeros(D); cn = np.zeros(D)
    for t, a, b in zip(ts, net, ex): k = pos[t]; sn[k] += a; sx[k] += b; cn[k] += 1
    nb = int(np.ceil(D / block)); pad = nb * block - D
    f = lambda v: np.r_[v, np.zeros(pad)].reshape(nb, block).sum(1)
    bn, bx, bc = f(sn), f(sx), f(cn); idx = np.random.default_rng(seed).integers(0, nb, size=(n, nb)); c = bc[idx].sum(1); ok = c > 0
    mn = bn[idx].sum(1)[ok] / c[ok]; mx = bx[idx].sum(1)[ok] / c[ok]
    return [r2(np.percentile(mn, 5), 3), r2(np.percentile(mn, 95), 3)], [r2(np.percentile(mx, 5), 3), r2(np.percentile(mx, 95), 3)], float(np.mean(mx <= 0))


def part1_trades(P, days, evenings):
    """per cell: dict of arrays t, j, net, excess, stopped, held, state"""
    cells = {(f, dp, x): {k: [] for k in ("t", "j", "net", "ex", "stopped", "held", "state")} for f in FILTERS for dp in DIPS for x in EXITS}
    busy = {k: {} for k in cells}
    for t in evenings:
        d = days[t]; js = d["js"]; S = signs(P, t, d); adr = d["adr"]
        for x in EXITS:
            net, xu, valid, stopped = outcomes(P, t, js, adr, x)
            for f in FILTERS:
                pool = S[f] & valid
                if pool.sum() < 3: continue
                c1, c2 = np.quantile(adr[pool], [1 / 3, 2 / 3]); third = np.where(adr <= c1, 0, np.where(adr <= c2, 1, 2))
                ctrl = np.array([net[pool & (third == k)].mean() if (pool & (third == k)).any() else np.nan for k in range(3)])
                for dp in DIPS:
                    key = (f, dp, x); b = busy[key]; rec = cells[key]
                    for i in np.nonzero(pool & S[dp])[0]:
                        j = int(js[i])
                        if b.get(j, -1) >= t + 1: continue
                        b[j] = int(xu[i])
                        rec["t"].append(t); rec["j"].append(j); rec["net"].append(float(net[i])); rec["ex"].append(float(net[i] - ctrl[third[i]]))
                        rec["stopped"].append(bool(stopped[i])); rec["held"].append(int(xu[i] - t)); rec["state"].append(d["state"])
    return cells


def cell_stats(rec, evenings, months):
    net = np.array(rec["net"]); ex = np.array(rec["ex"]); ts = np.array(rec["t"]); n = net.size
    if n == 0: return {"trades": 0}
    win = net > 0; rn, rx, p = boot(ts, net, ex, evenings)
    by = {}
    for s in ("rising", "choppy", "falling"):
        m = np.array(rec["state"]) == s; by[s] = {"trades": int(m.sum()), "mean_net_pct": r2(net[m].mean(), 3) if m.any() else None, "win_rate_pct": r2(100 * win[m].mean(), 1) if m.any() else None}
    sums = {}
    for t, a in zip(ts, net): sums[t] = sums.get(t, 0.0) + a
    best5 = set(sorted(sums, key=lambda t: -sums[t])[:5]); keep = np.array([t not in best5 for t in ts])
    return {"trades": int(n), "trades_per_month": r2(n / months, 1), "win_rate_pct": r2(100 * win.mean(), 1), "avg_win_pct": r2(net[win].mean()) if win.any() else None,
            "avg_loss_pct": r2(net[~win].mean()) if (~win).any() else None, "mean_net_pct": r2(net.mean(), 3), "mean_net_range90": rn,
            "stopped_pct": r2(100 * np.mean(rec["stopped"]), 1), "median_sessions_held": float(np.median(rec["held"])), "worst_trade_pct": r2(net.min()),
            "mean_excess_pct": r2(ex.mean(), 3), "excess_range90": rx, "excess_p": r2(p, 4), "by_state": by,
            "mean_net_without_best5_evenings_pct": r2(net[keep].mean(), 3) if keep.any() else None}


def support1(c):
    if not c.get("trades"): return {"passes": False, "failed": ["no trades"]}
    states = [v for v in c["by_state"].values() if v["trades"] >= 30]
    cond = {"H1 win rate 60%+": c["win_rate_pct"] >= 60, "H2 mean net range above zero": c["mean_net_range90"][0] > 0, "H3 excess q <= 0.10": c["excess_q"] <= 0.10,
            "H4 above zero without the five best evenings": (c["mean_net_without_best5_evenings_pct"] or -1) > 0,
            "H5 above zero in two market states (30+ trades each)": len(states) >= 2 and sum(v["mean_net_pct"] > 0 for v in states) >= 2}
    return {"passes": all(cond.values()), "failed": [k for k, v in cond.items() if not v]}


# ================================================================ the account engine (edge_hunt_a.run_account, parameterised)
class PosC:
    def __init__(self, ht, j, e, entry, stop, f, shares, t, i, cost):
        self.ht = ht; self.j, self.e, self.f, self.shares, self.left = j, e, f, shares, shares
        self.entry_raw = entry * f; self.r_raw = (entry - stop) * f; self.spent = shares * self.entry_raw * (1 + cost); self.got = 0.0
        self.t, self.i = t, i; self.cost = shares * self.entry_raw * cost; self.sold_value = 0.0
    def value(self): return self.left * self.ht.lastc * self.f
    def open_risk(self): return self.left * max(0.0, self.entry_raw - self.ht.cur * self.f)


def run_account_c(P, days, cfg, t_start, order_fn, u_last, make_exit, stop_of, cost=E.COST_SIDE, eq0=EQ0, book=None):
    """edge_hunt_a.run_account with the exit (make_exit(j, u, entry, stop, d, i)), the stop and status (stop_of(d) -> (stops, status))
    and the cost a side as parameters; same order of arithmetic. book (optional dict) receives, per evening, every candidate walked as
    (index, outcome) with outcome = shares bought or a skip word, and the count not reached; it does not change the account."""
    max_new, max_open, risk = cfg["max_new"], cfg["max_open"], cfg["risk"]
    cash = eq0; pos = []; trades = []; curve = []; cnt = {"entries": 0, "skip_locked": 0, "skip_too_wide": 0, "skip_no_data": 0, "skip_too_expensive": 0}
    for u in range(t_start + 1, u_last + 1):
        t = u - 1; d = days.get(t) if t >= t_start else None
        if d is not None:
            idx = order_fn(t, d)
            if idx is not None and len(idx):
                eq = cash + sum(p.value() for p in pos); new = 0; held = {p.j for p in pos}; stp, stv = stop_of(d)
                rows = book.setdefault(t, {"rows": [], "not_reached": 0, "why": None})["rows"] if book is not None else None
                note = (lambda i, w: rows.append((int(i), w))) if rows is not None else (lambda i, w: None)
                for n_i, i in enumerate(idx):
                    if new >= max_new or len(pos) >= max_open:
                        if book is not None: book[t]["not_reached"] = len(idx) - n_i; book[t]["why"] = f"{max_open} open" if len(pos) >= max_open else f"{max_new} new already that day"
                        break
                    j = int(d["js"][i])
                    if j in held: note(i, "held"); continue
                    if stv[i] != 0: cnt[f"skip_{E.STATUS[stv[i]]}"] += 1; note(i, E.STATUS[stv[i]]); continue
                    entry, stop, f = float(d["entry"][i]), float(stp[i]), float(d["f"][i])
                    e_raw, r_raw = entry * f, (entry - stop) * f
                    want = int(np.floor(risk * eq / r_raw)); c25 = int(np.floor(CAP * eq / e_raw))
                    room = HEAT * eq - sum(p.open_risk() for p in pos); hh = int(np.floor(max(0.0, room) / r_raw)); cc = int(np.floor(cash / (e_raw * (1 + cost))))
                    n = min(want, c25, hh, cc)
                    if c25 == 0: cnt["skip_too_expensive"] += 1; note(i, "too_expensive"); continue
                    if n <= 0: note(i, "risk_under_one_share" if want == 0 else "heat" if hh == 0 else "cash"); continue
                    note(i, n)
                    p = PosC(make_exit(j, u, entry, stop, d, int(i)), j, u, entry, stop, f, n, t, int(i), cost); cash -= p.spent; pos.append(p); held.add(j); new += 1; cnt["entries"] += 1
        keep = []
        for p in pos:
            ev = p.ht.step(u)
            for k_, (frac, px) in enumerate(ev):
                k = p.left if (p.ht.done and k_ == len(ev) - 1) else p.shares // 2
                if k <= 0: continue
                pr = k * px * p.f * (1 - cost); cash += pr; p.got += pr; p.left -= k; p.cost += k * px * p.f * cost; p.sold_value += k * px * p.f
            if p.ht.done or p.left == 0:
                if p.left > 0:
                    pr = p.left * p.ht.lastc * p.f * (1 - cost); cash += pr; p.got += pr; p.cost += p.left * p.ht.lastc * p.f * cost; p.sold_value += p.left * p.ht.lastc * p.f; p.left = 0
                trades.append(_trade(p, u, p.got - p.spent, False))
            else: keep.append(p)
        pos = keep
        curve.append(cash + sum(p.value() for p in pos))
    for p in pos: trades.append(_trade(p, None, p.got + p.value() - p.spent, True))
    return {"trades": trades, "curve": curve, "counts": cnt, "end_equity": curve[-1] if curve else eq0, "u_first": t_start + 1, "u_last": u_last, "pos": pos, "cash": cash}


def _trade(p, u, pnl, is_open):
    x = E._trade(p, u, pnl, is_open); x["locked_skips"] = int(getattr(p.ht, "skipped", 0))
    x["exit_raw"] = None if is_open or getattr(p.ht, "px", None) is None else float(p.ht.px * p.f); x["entry_raw"] = float(p.entry_raw); x["stop_raw"] = float(p.entry_raw - p.r_raw)
    return x


def starts_c(P, days, cfg, u_last, order_fn, make_exit, stop_of, cost, baskets=None):
    runs = []; res_all = []
    for t0 in E.ten_starts(days):
        res = run_account_c(P, days, cfg, t0, order_fn, u_last, make_exit, stop_of, cost); sm = E.summarise(res, P.dates); res_all.append(res)
        x = {"start_signal": str(P.dates[t0]), "return_pct": sm["return_pct"], "max_drawdown_pct": sm["max_drawdown_pct"], "trades": sm["trades"]}
        if baskets: x["hold_every_stock_pct"] = baskets[t0]
        runs.append(x)
    rr = [x["return_pct"] for x in runs]
    out = {"runs": runs, "worst_pct": min(rr), "median_pct": r2(np.median(rr)), "best_pct": max(rr), "positive": sum(x > 0 for x in rr),
           "worst_drawdown_pct": min(x["max_drawdown_pct"] for x in runs), "first_start": E.summarise(res_all[0], P.dates)}
    if baskets: out["beat_holding_every_stock"] = sum(x["return_pct"] > x["hold_every_stock_pct"] for x in runs); out["hold_every_stock_median_pct"] = r2(np.median(list(baskets.values())))
    return out, res_all


def basket_pct(P, js, t0, u_last):
    e = t0 + 1; p0 = P.AO[e, js]; ok = np.isfinite(p0); last = p0.copy()
    for u in range(e, u_last + 1):
        c = P.AC[u, js]; last = np.where(np.isfinite(c), c, last)
    return r2(100 * (float(np.mean((last / p0)[ok])) - 1))


def dip_orders(days, S, key):
    """per evening, the cell's candidates in walking order: lowest RSI first, ties by 20-session median turnover high to low"""
    f, dp, _ = key; out = {}
    for t, d in days.items():
        m = S[t][f] & S[t][dp]
        o = np.lexsort((-np.nan_to_num(d["to20"], nan=-1), np.nan_to_num(S[t]["rsi"], nan=99))); out[t] = o[m[o]]
    return out


def dip_stop_of(d):
    """stop 3 usual daily moves under the entry; status 1 = no print, 2 = locked bar on the entry session, 0 = ok"""
    e_ok = np.isfinite(d["entry"]) & np.isfinite(d["adr"]); st = d["entry"] * (1 - STOP_MOVES * d["adr"] / 100)
    return st, np.where(~e_ok, 1, np.where(d["status"]["LOW3"] == 2, 2, 0)).astype(np.int8)


# ================================================================ part 2: the wide list and the smaller band
def lock_trail(A):
    class LockTrail(A.HalfTrail):
        """HalfTrail that cannot sell on a bar locked under the previous printed close: the bar is skipped (the limit moves on a session)."""
        skipped = 0
        def step(self, u):
            if self.done or u < self.start: return []
            P, j = self.P, self.j; c = P.AC[u, j]
            if np.isfinite(c) and P.AH[u, j] == P.AL[u, j]:
                k = u - 1
                while k >= 0 and not np.isfinite(P.AC[k, j]): k -= 1
                if k >= 0 and c < P.AC[k, j]:
                    if P.AL[u, j] <= self.cur or u >= self.last: self.skipped += 1
                    self.lastc = c
                    if u >= self.last: self.last = u + 1
                    return []
            return super().step(u)
    return LockTrail


def wide_days(P, days):
    """evening arrays over the wide list (Rs 0.5 crore+), same fields run_account_c needs; ranks among the wide list"""
    import asym_core as A
    from stalk_core import rank_pct
    T, N = P.T, P.N; fs = A.fund_symbol_mask(P); wide = np.zeros((T, N), bool); med = np.full((T, N), np.nan)
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore", RuntimeWarning)
        for t in range(62, T):
            w = slice(t - 19, t + 1); med[t] = np.nanmedian(P.TO[w], axis=0)
            wide[t] = (med[t] >= WIDE_MIN) & (np.isfinite(P.C[w]).sum(axis=0) >= 15) & np.isfinite(P.AC[t]) & np.isfinite(P.AC[t - 62]) & (P.C[t] >= MIN_PRICE) & ~A.fund_like(P, t) & ~fs
        age = np.zeros((T, N), int); age[1:] = np.cumsum(wide[:-1], axis=0); out = {}
        for t in days:
            js = np.nonzero(wide[t])[0]; e = t + 1; adr = np.nanmean(P.rng[t - 19:t + 1, js], axis=0); o = P.AO[e, js]
            nod = ~np.isfinite(o) | ~np.isfinite(P.AC[e, js]) | ~np.isfinite(adr); locked = P.AH[e, js] == P.AL[e, js]
            st, _, tw, _ = A.apply_bounds(o, A.stop_raw(P, "LOW3", t, js, o, adr), adr)
            status = np.where(nod, 1, np.where(locked, 2, np.where(tw | ~(o - st > 0), 3, 0))).astype(np.int8)
            rs = (rank_pct(P.AC[t] / P.AC[t - 62] - 1, wide[t]) * 100)[js]
            out[t] = {"js": js, "entry": o, "f": P.C[e, js] / P.AC[e, js], "adr": adr, "stop": st, "status": status, "rs63": rs, "to20": med[t, js],
                      "age": age[t, js], "state": days[t]["state"], "small": med[t, js] < BAND_LINE}
    return out


def band_orders(wd, small=True, seasoned=True, exclude=()):
    ex = np.array(sorted(exclude), int); out = {}
    for t, d in wd.items():
        m = (d["small"] if small else ~d["small"]) & (np.nan_to_num(d["rs63"], nan=-1) >= 95)
        if seasoned: m &= d["age"] >= E.SEASONED_AT
        if ex.size: m &= ~np.isin(d["js"], ex)
        o = np.lexsort((-np.nan_to_num(d["to20"], nan=-1), -np.nan_to_num(d["rs63"], nan=-1))); out[t] = o[m[o]]
    return out


# ================================================================ the study
def study():
    import asym_core as A
    t_all = time.time(); out = {}
    P, AGE = E.load("panel_fixed", WINDOW_UNTIL); days = E.prepare(P, AGE); evenings = sorted(days); u_last = P.T - 1
    months = (E._d(P.dates[evenings[-1]]) - E._d(P.dates[evenings[0]])).days / 30.4
    out["_meta"] = {"built_by": "tools/research/edge_hunt_c.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "exploratory": True,
                    "window": {"signals": f"{P.dates[evenings[0]]} .. {P.dates[evenings[-1]]}", "simulated_to": str(P.dates[-1]), "evenings": len(evenings),
                               "store": f"{P.dates[0]} .. {P.dates[-1]} ({P.T} sessions)", "months": r2(months, 1)},
                    "loader": "panel_fixed.load_panel", "cost_round_trip_pct_part1": COST_RT, "start_equity": EQ0}
    # ---------------- part 1
    cells = part1_trades(P, days, evenings); table = {}
    for key, rec in cells.items(): table["|".join(key)] = cell_stats(rec, evenings, months)
    names = [k for k in table if table[k].get("trades")]; qs = bh([table[k]["excess_p"] for k in names])
    for k, q in zip(names, qs): table[k]["excess_q"] = r2(float(q), 4)
    for k in table: table[k]["support"] = support1(table[k])
    passing = [k for k in table if table[k]["support"]["passes"]]
    # the plain baseline: every seasoned stock bought every evening with each exit (the ANY control pool, no dip)
    base = {}
    for x in EXITS:
        v = []
        for t in evenings:
            d = days[t]; net, _, valid, _ = outcomes(P, t, d["js"], d["adr"], x); m = valid & (d["age"] >= E.SEASONED_AT); v.append(net[m])
        v = np.concatenate(v); base[x] = {"stock_evenings": int(v.size), "win_rate_pct": r2(100 * np.mean(v > 0), 1), "mean_net_pct": r2(v.mean(), 3)}
    out["part1"] = {"cells": table, "passing": passing, "any_stock_any_evening": base, "primary": "|".join(PRIMARY)}
    # account for the primary cell (and the passing cell with the highest win rate if the primary fails)
    hold = {t0: r2(100 * (E.basket_curve(P, days, t0, u_last)[-1] / EQ0 - 1)) for t0 in E.ten_starts(days)}
    S = {t: signs(P, t, days[t]) for t in evenings}
    def account(key, cost=E.COST_SIDE):
        x = key[2]; orders = dip_orders(days, S, key)
        return starts_c(P, days, DIP_CFG, u_last, lambda t, d: orders.get(t), lambda j, u, entry, stop, d, i: QuickExit(P, j, u, entry, stop, x), dip_stop_of, cost, hold)[0]
    out["part1"]["account_primary"] = account(PRIMARY)
    # ---- added after the first run to explain it (NOT registered; descriptive): the primary cell month by month, and its account at 0.50% a side
    rec = cells[PRIMARY]; bym = {}
    for t, a in zip(rec["t"], rec["net"]): bym.setdefault(str(P.dates[t])[:7], []).append(a)
    out["part1"]["diagnostic_primary_by_month"] = {k: {"trades": len(v), "win_rate_pct": r2(100 * np.mean(np.array(v) > 0), 1), "mean_net_pct": r2(np.mean(v), 3)} for k, v in sorted(bym.items())}
    out["part1"]["diagnostic_account_primary_cost050"] = account(PRIMARY, 0.005)
    if "|".join(PRIMARY) not in passing and passing:
        best = max(passing, key=lambda k: table[k]["win_rate_pct"]); out["part1"]["account_picked_after_results"] = {"cell": best, **account(tuple(best.split("|")))}
    # unseen stretch, primary cell
    lo = next(t for t in range(P.T) if str(P.dates[t]) >= UNSEEN_FROM); hi = P.T - 12
    ud = E.prepare(P, AGE, lo, hi); uc = part1_trades(P, ud, sorted(ud))[PRIMARY]; un = np.array(uc["net"])
    ubm = {}
    for t, a in zip(uc["t"], uc["net"]): ubm.setdefault(str(P.dates[t])[:7], []).append(a)
    out["part1"]["diagnostic_unseen_by_month"] = {k: {"trades": len(v), "win_rate_pct": r2(100 * np.mean(np.array(v) > 0), 1), "mean_net_pct": r2(np.mean(v), 3)} for k, v in sorted(ubm.items())}
    out["part1"]["unseen"] = {"signals": f"{P.dates[lo]} .. {P.dates[hi]}", "evenings": len(ud), "trades": int(un.size), "win_rate_pct": r2(100 * np.mean(un > 0), 1) if un.size else None,
                              "mean_net_pct": r2(un.mean(), 3) if un.size else None}
    print("part 1 done", round(time.time() - t_all), "s", flush=True)
    # ---------------- part 2
    wd = wide_days(P, days); LT = lock_trail(A); cfg = {"max_new": 2, "max_open": 8, "risk": 0.01}; starts = E.ten_starts(days)
    stop_of = lambda d: (d["stop"], d["status"])
    mk_lock = lambda j, u, entry, stop, d, i: LT(P, j, u, entry, stop)
    mk_plain = lambda j, u, entry, stop, d, i: A.HalfTrail(P, j, u, entry, stop)
    def hold_band(small):
        return {t0: basket_pct(P, wd[t0]["js"][(wd[t0]["small"] if small else ~wd[t0]["small"]) & (wd[t0]["age"] >= E.SEASONED_AT)], t0, u_last) for t0 in starts}
    hb, ha = hold_band(True), hold_band(False)
    o_small = band_orders(wd, True); fn = lambda o: (lambda t, d: o.get(t))
    main, res_main = starts_c(P, wd, cfg, u_last, fn(o_small), mk_lock, stop_of, 0.005, hb)
    p2 = {"main_small_cost050_lock": main,
          "small_cost020_lock": starts_c(P, wd, cfg, u_last, fn(o_small), mk_lock, stop_of, 0.002, hb)[0],
          "small_cost050_no_lock_rule": starts_c(P, wd, cfg, u_last, fn(o_small), mk_plain, stop_of, 0.005, hb)[0],
          "liquid_cost050_lock": starts_c(P, wd, cfg, u_last, fn(band_orders(wd, False)), mk_lock, stop_of, 0.005, ha)[0],
          "diagnostic_liquid_cost020_lock": starts_c(P, wd, cfg, u_last, fn(band_orders(wd, False)), mk_lock, stop_of, 0.002, ha)[0],   # added after the first run, not registered
          "small_with_new_names_cost050_lock": starts_c(P, wd, cfg, u_last, fn(band_orders(wd, True, seasoned=False)), mk_lock, stop_of, 0.005, hb)[0]}
    rr = [x["return_pct"] for x in main["runs"]]; mi = int(np.argsort(rr, kind="stable")[4]); t_med = starts[mi]; res_med = res_main[mi]
    # random accounts from the seasoned smaller band at the median start
    pools = {t: np.nonzero(d["small"] & (d["age"] >= E.SEASONED_AT))[0] for t, d in wd.items()}; ends = []
    for seed in range(1, N_CTRL_B + 1):
        rng = np.random.default_rng(seed)
        ends.append(run_account_c(P, wd, cfg, t_med, lambda t, d: rng.permutation(pools[t]), u_last, mk_lock, stop_of, 0.005)["end_equity"])
    ends = np.array(ends); real = res_med["end_equity"]
    p2["random_accounts"] = {"start_signal": str(P.dates[t_med]), "runs": N_CTRL_B, "real_return_pct": r2(100 * (real / EQ0 - 1)), "median_random_pct": r2(100 * (np.median(ends) / EQ0 - 1)),
                             "p95_random_pct": r2(100 * (np.percentile(ends, 95) / EQ0 - 1)), "best_random_pct": r2(100 * (ends.max() / EQ0 - 1)),
                             "position_pct": r2(100 * (np.mean(ends < real) + 0.5 * np.mean(ends == real)), 1)}
    # jackknife: the most profitable stock of the median-start run
    by = {}
    for x in res_med["trades"]: by[x["sym_j"]] = by.get(x["sym_j"], 0.0) + x["pnl"]
    top = max(by, key=by.get)
    jk = starts_c(P, wd, cfg, u_last, fn(band_orders(wd, True, exclude=[top])), mk_lock, stop_of, 0.005, hb)[0]
    p2["jackknife_top_stock"] = {"stock": P.syms[top], "its_result_rs": r2(by[top], 0), "median_pct": jk["median_pct"], "worst_pct": jk["worst_pct"], "best_pct": jk["best_pct"]}
    # capacity and character, first start
    tr = res_main[0]["trades"]; val = np.array([x["buy_value"] for x in tr]); to = np.array([wd[x["t"]]["to20"][x["i"]] for x in tr]) * 1e5
    rn = np.array([x["r_net"] for x in tr])
    p2["capacity_first_start"] = {"entries": len(tr), "over_1pct_of_turnover_pct": r2(100 * np.mean(val > 0.01 * to), 1), "over_5pct_of_turnover_pct": r2(100 * np.mean(val > 0.05 * to), 1),
                                  "median_position_rs": r2(float(np.median(val)), 0), "median_stock_turnover_rs_crore": r2(float(np.median(to)) / 1e7, 2),
                                  "skipped_locked_entries": res_main[0]["counts"]["skip_locked"], "delayed_exits_locked": int(sum(x["locked_skips"] for x in tr)),
                                  "trades_5r_plus": int(np.sum(rn >= 5)), "trades_10r_plus": int(np.sum(rn >= 10)),
                                  "top5_stocks": [[P.syms[j], r2(v, 0)] for j, v in sorted(by.items(), key=lambda kv: -kv[1])[:5]]}
    p2["pool_size"] = {"median_small_band_seasoned": int(np.median([len(v) for v in pools.values()])), "median_leaders_a_day": int(np.median([len(o_small[t]) for t in o_small]))}
    worst_i = int(np.argmin(rr))
    cond = {"B1 worst start above zero and above holding every smaller stock": main["worst_pct"] > 0 and main["worst_pct"] > main["runs"][worst_i]["hold_every_stock_pct"],
            "B2 median start above 95% of random accounts": p2["random_accounts"]["position_pct"] > 95, "B3 median of ten above zero without the top stock": jk["median_pct"] > 0}
    p2["support"] = {"passes": all(cond.values()), "failed": [k for k, v in cond.items() if not v], "conditions": {k: bool(v) for k, v in cond.items()}}
    out["part2"] = p2; out["_meta"]["runtime_seconds"] = round(time.time() - t_all)
    return out


# ================================================================ report
def _p(x): return "n/a" if x is None else f"{x:+.1f}%"
def _rs(pct): return f"Rs {EQ0 * (1 + pct / 100):,.0f}"
WORD = {"D3": "three down closes", "DROP2": "2 usual moves off the 5-session high", "RSI2": "2-session RSI 10 or less", "LEAD": "leaders in an uptrend (rank 80+)",
        "UP": "above the 50-session average", "ANY": "any seasoned stock", "BOUNCE": "sell the first bounce", "T5": "sell after 5 sessions"}


def render(doc):
    m = doc["_meta"]; p1 = doc["part1"]; p2 = doc["part2"]; c = p1["cells"]; L = []
    L += ["# Edge hunt C: a high-win-rate rule, and the leader rule on smaller stocks (17 Nov 2026)", "",
          "Attribution-ID: attr-satmaps-cloud-edge-hunt-c-20261117-117", "",
          f"**EXPLORATORY.** One stretch: signals {m['window']['signals']} ({m['window']['evenings']} evenings), prices to {m['window']['simulated_to']}. "
          "Rules were written down before the run (`design/EDGE_HUNT_C_PREREG_2026-11-17.md`). The 2010 re-run and forward paper decide. Generated from `design/data/edge_hunt_c.json`.", ""]
    pk0 = c[p1["primary"]]; a0 = p1["account_primary"]; u0 = p1["unseen"]; ub0 = p1["diagnostic_unseen_by_month"]; a5 = p1["diagnostic_account_primary_cost050"]
    m0 = p2["main_small_cost050_lock"]; lq5 = p2["liquid_cost050_lock"]; lq2 = p2["diagnostic_liquid_cost020_lock"]; worst_m = min(ub0.items(), key=lambda kv: kv[1]["mean_net_pct"])
    L += ["## Reading", "",
          f"1. **A high win rate exists, in one place: strong stocks on a dip.** Buying a leader in an uptrend after a sharp dip and selling the first bounce won {pk0['win_rate_pct']}% of {pk0['trades']:,} trades "
          f"(average win {_p(pk0['avg_win_pct'])}, average loss {_p(pk0['avg_loss_pct'])}, net {pk0['mean_net_pct']:+.2f}% a trade). The same dip in an ordinary stock lost money. All three dip signs passed all five conditions on leaders; none passed elsewhere.",
          f"2. **As an account it is steadier, and smaller, than riding leaders.** Ten starts: worst {_p(a0['worst_pct'])}, median {_p(a0['median_pct'])}, worst drawdown {_p(a0['worst_drawdown_pct'])}. "
          "The leader portfolio of edge hunt A: median +33.9%, worst drawdown -31.4%, win rate 29.4%.",
          f"3. **Not proven.** In the unseen weeks after the window it lost: {u0['trades']} trades, {u0['win_rate_pct']}% wins, {u0['mean_net_pct']:+.2f}% a trade; {worst_m[0]} alone was {worst_m[1]['mean_net_pct']:+.2f}% a trade, worse than any month in the window. Forward paper has to judge it.",
          f"4. **Both candidates live or die on cost.** At 0.50% a side instead of 0.20%: this rule's account median falls to {_p(a5['median_pct'])}; the leader rule on liquid stocks falls from {_p(lq2['median_pct'])} to {_p(lq5['median_pct'])}.",
          f"5. **Smaller stocks did not help.** The leader rule on stocks trading Rs 0.5 to 5 crore a day lost in all ten starts (median {_p(m0['median_pct'])}); random picks there lost about as much. Tight stops plus many trades plus wider costs is the wrong shape for thin stocks. Not shown here; a slower, wider rule there is untested.", ""]
    L += ["## Part 1. Buy the dip, sell the bounce", "",
          f"Result: **{len(p1['passing'])} of 18 rules pass all five conditions.**", "",
          "Every trade: bought at the next open, stop 3 usual daily moves under, 0.40% round-trip cost taken off.", "",
          "| Which stocks | Dip | Exit | Trades | Win rate | Avg win | Avg loss | Net per trade (90% range) | Edge over same-kind stocks (q) | Passes |", "|---|---|---|---|---|---|---|---|---|---|"]
    for k in sorted(c, key=lambda k: -(c[k].get("win_rate_pct") or 0)):
        v = c[k]; f, dp, x = k.split("|")
        if not v.get("trades"): continue
        L.append(f"| {WORD[f]} | {WORD[dp]} | {WORD[x]} | {v['trades']:,} | {v['win_rate_pct']}% | {_p(v['avg_win_pct'])} | {_p(v['avg_loss_pct'])} | {v['mean_net_pct']:+.2f}% ({v['mean_net_range90'][0]:+.2f} to {v['mean_net_range90'][1]:+.2f}) | "
                 f"{v['mean_excess_pct']:+.2f} pts (q {v['excess_q']}) | {'YES' if v['support']['passes'] else 'no: ' + '; '.join(s.split(' ')[0] for s in v['support']['failed'])} |")
    b = p1["any_stock_any_evening"]
    L += ["", f"For scale, buying any seasoned stock on any evening: sell the first bounce wins {b['BOUNCE']['win_rate_pct']}% of the time at {b['BOUNCE']['mean_net_pct']:+.2f}% a trade; "
              f"sell after 5 sessions wins {b['T5']['win_rate_pct']}% at {b['T5']['mean_net_pct']:+.2f}%.", ""]
    pk = c[p1["primary"]]; a = p1["account_primary"]; u = p1["unseen"]
    L += [f"**Primary rule (named before the run): {WORD['LEAD']}, {WORD['RSI2']}, {WORD['BOUNCE']}.** {pk['trades']} trades, win rate {pk['win_rate_pct']}%, average win {_p(pk['avg_win_pct'])}, "
          f"average loss {_p(pk['avg_loss_pct'])}, net {pk['mean_net_pct']:+.2f}% a trade, {pk['stopped_pct']}% stopped, held a median {pk['median_sessions_held']:.0f} sessions, worst trade {_p(pk['worst_trade_pct'])}. "
          f"By market: " + ", ".join(f"{s} {v['mean_net_pct']:+.2f}% ({v['trades']} trades, {v['win_rate_pct']}% wins)" for s, v in pk["by_state"].items() if v["trades"]) + ".", "",
          f"As a Rs 1,50,000 account (ten starts): worst {_p(a['worst_pct'])}, median {_p(a['median_pct'])} ({_rs(a['median_pct'])}), best {_p(a['best_pct'])}; worst drawdown {_p(a['worst_drawdown_pct'])}; "
          f"beat holding every stock in {a['beat_holding_every_stock']} of 10 (holding every stock: median {_p(a['hold_every_stock_median_pct'])}). First start: {a['first_start']['trades']} trades, "
          f"win rate {a['first_start']['win_rate_pct']}%, longest losing run {a['first_start']['longest_losing_run']}.", "",
          f"Unseen stretch ({u['signals']}): {u['trades']} trades, win rate {u['win_rate_pct']}%, net {u['mean_net_pct']:+.2f}% a trade." if u["trades"] else f"Unseen stretch ({u['signals']}): no trades.", ""]
    bm = p1["diagnostic_primary_by_month"]; neg = [k for k, v in bm.items() if v["mean_net_pct"] <= 0]; ub = p1["diagnostic_unseen_by_month"]; ac5 = p1["diagnostic_account_primary_cost050"]
    L += ["Added after the first run to explain it (not registered, descriptive):", "",
          f"- Month by month in the main window the primary rule lost in {len(neg)} of {len(bm)} months ({', '.join(neg) if neg else 'none'}). "
          + "Unseen months: " + ", ".join(f"{k} {v['mean_net_pct']:+.2f}% a trade ({v['trades']} trades, {v['win_rate_pct']}% wins)" for k, v in ub.items()) + ".",
          f"- Cost matters: at 0.50% a side instead of 0.20% the net per trade is {pk['mean_net_pct'] - 0.6:+.2f}% and the account's ten starts are worst {_p(ac5['worst_pct'])}, median {_p(ac5['median_pct'])}, best {_p(ac5['best_pct'])}.", "",
          "| Month | Trades | Win rate | Net per trade |", "|---|---|---|---|"]
    L += [f"| {k} | {v['trades']} | {v['win_rate_pct']}% | {v['mean_net_pct']:+.2f}% |" for k, v in bm.items()] + [f"| {k} (unseen) | {v['trades']} | {v['win_rate_pct']}% | {v['mean_net_pct']:+.2f}% |" for k, v in ub.items()] + [""]
    if "account_picked_after_results" in p1:
        x = p1["account_picked_after_results"]; f, dp, xx = x["cell"].split("|")
        L += [f"Picked after seeing the results ({WORD[f]}, {WORD[dp]}, {WORD[xx]}), ten starts: worst {_p(x['worst_pct'])}, median {_p(x['median_pct'])}, best {_p(x['best_pct'])}, worst drawdown {_p(x['worst_drawdown_pct'])}.", ""]
    mn = p2["main_small_cost050_lock"]; ra = p2["random_accounts"]; jk = p2["jackknife_top_stock"]; cp = p2["capacity_first_start"]; sp = p2["support"]
    L += ["## Part 2. The leader rule on smaller stocks (Rs 0.5 to 5 crore traded a day)", "",
          f"Result: **{'passes all three conditions: worth a forward-paper lane' if sp['passes'] else 'fails ' + '; '.join(sp['failed'])}.**", "",
          "Same frozen leader rule as edge hunt A. Harder conditions: 0.50% cost a side, and no selling on a day the stock is locked down.", "",
          "| Account (ten starts, Rs 1,50,000) | Worst | Median | Best | Worst drawdown | Beat holding every stock | Holding every stock (median) |", "|---|---|---|---|---|---|---|"]
    for tag, name in (("main_small_cost050_lock", "**Smaller stocks, 0.50% cost, lock rule (main)**"), ("small_cost020_lock", "Smaller stocks, 0.20% cost"), ("small_cost050_no_lock_rule", "Smaller stocks, 0.50% cost, selling allowed on locked days"),
                      ("liquid_cost050_lock", "Liquid stocks (Rs 5 crore+), 0.50% cost, lock rule"), ("diagnostic_liquid_cost020_lock", "Liquid stocks, 0.20% cost, lock rule (added after the first run)"), ("small_with_new_names_cost050_lock", "Smaller stocks incl. names new to the list")):
        v = p2[tag]; L.append(f"| {name} | {_p(v['worst_pct'])} | {_p(v['median_pct'])} ({_rs(v['median_pct'])}) | {_p(v['best_pct'])} | {_p(v['worst_drawdown_pct'])} | {v['beat_holding_every_stock']} of 10 | {_p(v['hold_every_stock_median_pct'])} |")
    fs = mn["first_start"]
    L += ["", f"Main run, first start: {fs['trades']} trades, win rate {fs['win_rate_pct']}%, average win {_p(fs['avg_win_pct'])}, average loss {_p(fs['avg_loss_pct'])}, longest losing run {fs['longest_losing_run']}, "
              f"{cp['trades_5r_plus']} trades made 5x their risk or more ({cp['trades_10r_plus']} made 10x). Top stocks: " + ", ".join(f"{s} Rs {v:,.0f}" for s, v in cp["top5_stocks"]) + ".", "",
          f"Against luck (start {ra['start_signal']}): the account made {_p(ra['real_return_pct'])}; 200 random-pick accounts from the same stocks made a median {_p(ra['median_random_pct'])}, the 95th best {_p(ra['p95_random_pct'])}, the best {_p(ra['best_random_pct'])}. "
          f"The real account ended above {ra['position_pct']}% of them.", "",
          f"Without the single most profitable stock ({jk['stock']}, Rs {jk['its_result_rs']:,.0f}): worst {_p(jk['worst_pct'])}, median {_p(jk['median_pct'])}, best {_p(jk['best_pct'])}.", "",
          f"Can Rs 1.5 lakh trade them: median position Rs {cp['median_position_rs']:,.0f} in a stock trading a median Rs {cp['median_stock_turnover_rs_crore']} crore a day; {cp['over_1pct_of_turnover_pct']}% of entries were over 1% of a day's trading, "
          f"{cp['over_5pct_of_turnover_pct']}% over 5%. {cp['skipped_locked_entries']} entries skipped because the stock was locked; {cp['delayed_exits_locked']} exits delayed by a lock. "
          f"About {p2['pool_size']['median_leaders_a_day']} leaders a day out of {p2['pool_size']['median_small_band_seasoned']} smaller stocks.", "",
          "## What this does not show", "",
          "- One 15-month stretch. Nothing here is proven; the long history and forward paper decide.",
          "- Daily prices only: real fills in thin stocks can be worse than 0.50% a side, and a stock locked down for days can cost more than the stop.",
          "- A rule that fails here is not shown here; it is not rejected.", ""]
    return "\n".join(L)


def _clean(o):
    if isinstance(o, dict): return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [_clean(v) for v in o]
    if isinstance(o, (np.floating,)): return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.bool_,)): return bool(o)
    if isinstance(o, float) and not np.isfinite(o): return None
    return o


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--md-only", action="store_true"); a = ap.parse_args(argv)
    check_registration()
    if not a.md_only:
        doc = _clean(study()); OUT.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    doc = json.loads(OUT.read_text(encoding="utf-8")); MD.write_text(render(doc), encoding="utf-8")
    print("wrote", OUT.name, MD.name, "| part 1 passing:", doc["part1"]["passing"], "| part 2:", doc["part2"]["support"])


if __name__ == "__main__":
    main()
