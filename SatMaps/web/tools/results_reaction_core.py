#!/usr/bin/env python3
"""Results-reaction core (16 Nov 2026): the market's reaction to quarterly results, and four fixed trade rules on it.

Registration: design/EDGE_HUNT_B_PREREG_2026-11-16.md (written before any run). Every definition used by
tools/research/edge_results_reaction.py lives here so the tests (web/tools/test_results_reaction_core.py) check exactly what ran.

EVENTS. One event per stock per results period (earliest `event_ts` of its (symbol, quarter) rows in
design/data/feeds/ep_earnings_merged.jsonl, read-only). Timing by the IST timestamp: pre-open (before 09:15 on a session day) ->
reaction that day; evening (after 15:30:00 on a session day, by midnight) -> next session; non-trading day -> first session after;
09:15:00..15:30:00 on a session day -> "during" (excluded); anything touching the special session 2026-11-08 -> excluded.

REACTION on day k: gap from the raw file (open / previous close), close in range (locked day: 1 up, 0 down), volume / median of the
50 sessions before k (30+ prints).

ENTRIES: next_open, buy_stop (5 sessions at the reaction high), pullback (within one ADR of the 10-session average, k+1..k+15).
EXITS (vectorised `run_exits`; scalar reference `exit_one`; the tests assert they agree): TRAIL3, HOLD20, HALF3_LOW10.
Bar order on every bar: open at/under the stop -> exit at the open; (HALF3) open at/over +3R -> half at the open; low at/under the
stop -> exit at the stop; (HALF3) high at/over +3R -> half at +3R; close: highest close, TRAIL3 stop update (active next bar).
For an intrabar (buy-stop) fill the entry bar's open is not checked; its low is (conservative).
"""
import json
import warnings
from datetime import datetime, timezone, timedelta
import numpy as np

IST = timezone(timedelta(hours=5, minutes=30))
OPEN_S, CLOSE_S = 9 * 3600 + 15 * 60, 15 * 3600 + 30 * 60
SPECIAL_SESSIONS = ("2026-11-08",)
COST = 0.004
RISK_MIN_PCT = 1.0
GAP_EDGES = [-np.inf, -0.03, 0.0, 0.03, 0.06, 0.10, np.inf]
GAP_LABELS = ["down 3%+", "-3..0%", "0..3%", "3..6%", "6..10%", "10%+"]
CIR_LABELS = ["bottom third", "middle", "top third"]
VOL_EDGES = [0, 2, 4, np.inf]
VOL_LABELS = ["under 2x", "2-4x", "4x+"]
EXITS = {"TRAIL3": 60, "HOLD20": 20, "HALF3_LOW10": 60}
LOW_LOOKBACK = 10


# ---------------------------------------------------------------- timing and events
def ist(ts_ms):
    return datetime.fromtimestamp(ts_ms / 1000, IST)


def classify(ts_ms, sessions, special=SPECIAL_SESSIONS):
    """(timing class, reaction session index or None). sessions = sorted list of 'YYYY-MM-DD' strings."""
    dt = ist(ts_ms); d = dt.strftime("%Y-%m-%d"); s = dt.hour * 3600 + dt.minute * 60 + dt.second + dt.microsecond / 1e6
    if d in special: return "special session", None
    i = int(np.searchsorted(sessions, d, side="left")); on = i < len(sessions) and sessions[i] == d
    if on:
        if s < OPEN_S: cls, k = "pre-open", i
        elif s <= CLOSE_S: return "during", None
        else: cls, k = "evening", i + 1
    else:
        cls, k = "non-trading day", i
    if k >= len(sessions): return "after the store", None
    if sessions[k] in special: return "special session", None
    return cls, k


def load_events(path, sessions, syms):
    """events from the feed: one per (symbol, quarter), earliest timestamp. Returns (events, counts)."""
    idx = {s: j for j, s in enumerate(syms)}; best = {}; n_rows = 0
    for line in open(path, encoding="utf-8"):
        r = json.loads(line); n_rows += 1
        s, ts = r.get("symbol"), r.get("event_ts")
        if not s or ts is None: continue
        key = (s, r.get("quarter_label") or r.get("period_end") or r.get("filing_day"))
        if key not in best or ts < best[key]["event_ts"]: best[key] = r
    out = []; counts = {"rows": n_rows, "events_one_per_stock_quarter": len(best), "not_in_price_store": 0, "before_store": 0}
    first = sessions[0]
    for (s, q), r in best.items():
        if s not in idx: counts["not_in_price_store"] += 1; continue
        if ist(r["event_ts"]).strftime("%Y-%m-%d") < first: counts["before_store"] += 1; continue
        cls, k = classify(r["event_ts"], sessions)
        counts[cls] = counts.get(cls, 0) + 1
        out.append({"sym": s, "j": idx[s], "quarter": q, "ts": int(r["event_ts"]), "filed": ist(r["event_ts"]).strftime("%Y-%m-%d %H:%M"),
                    "filing_date": ist(r["event_ts"]).strftime("%Y-%m-%d"), "cls": cls, "k": k, "source": r.get("source"),
                    "revenue_yoy": r.get("revenue_yoy"), "eps_yoy": r.get("eps_yoy")})
    return out, counts


def filing_sessions(path, sessions, syms):
    """{j: sorted filing sessions} for every row of any timing (first session on or after the IST filing date): for control (b)"""
    idx = {s: j for j, s in enumerate(syms)}; out = {}
    for line in open(path, encoding="utf-8"):
        r = json.loads(line); s, ts = r.get("symbol"), r.get("event_ts")
        if s not in idx or ts is None: continue
        f = int(np.searchsorted(sessions, ist(ts).strftime("%Y-%m-%d"), side="left"))
        if f < len(sessions): out.setdefault(idx[s], set()).add(f)
    return {j: np.array(sorted(v)) for j, v in out.items()}


# ---------------------------------------------------------------- reaction measures
def reaction_arrays(P):
    """(T, N) gap (fraction), close-in-range (0..1, locked rule), volume ratio (50 prior sessions, 30+ prints), day return"""
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        prev = P.C / (1 + P.RET)
        gap = np.round(P.O / prev - 1, 10)    # audit 16 Nov: C / (1 + RET) turned an exact-zero gap into -2e-16 (into '-3..0%', out of QUIET); 1e-10 is far below a tick
        cir = np.where(P.Hh > P.L, (P.C - P.L) / (P.Hh - P.L), np.where(P.RET > 0, 1.0, np.where(P.RET < 0, 0.0, 0.5)))
        cir = np.where(np.isfinite(P.C) & np.isfinite(P.Hh), cir, np.nan)
        vx = np.full(P.C.shape, np.nan)
        for t in range(50, P.T):
            w = P.V[t - 50:t]; ok = np.isfinite(w).sum(axis=0) >= 30
            vx[t] = np.where(ok, P.V[t] / np.nanmedian(w, axis=0), np.nan)
    return {"gap": gap, "cir": cir, "vx": vx, "ret": P.RET.copy()}


def bucket(x, edges):
    """index of the bucket [edges[i], edges[i+1]) or -1"""
    if x is None or not np.isfinite(x): return -1
    return int(np.searchsorted(edges, x, side="right") - 1)


def cir_third(c):
    if c is None or not np.isfinite(c): return -1
    return 0 if c < 1 / 3 else (2 if c >= 2 / 3 else 1)


def strong(gap, cir, vx):
    return bool(np.isfinite(gap) and gap >= 0.04 and cir_third(cir) == 2 and np.isfinite(vx) and vx >= 2)


def quiet(gap, cir, vx):
    return bool(np.isfinite(gap) and 0 <= gap < 0.04 and cir_third(cir) == 2 and np.isfinite(vx) and vx >= 2)


# ---------------------------------------------------------------- entries (adjusted prices)
def _bar_ok(P, e, j):
    return np.isfinite(P.AO[e, j]) and np.isfinite(P.AC[e, j]) and P.AH[e, j] != P.AL[e, j]


def next_open(P, j, k, stop):
    """buy at the open of k+1. Returns (e, entry, intrabar) or a reason string."""
    e = k + 1
    if e > P.T - 1: return "no session yet"
    if not (np.isfinite(P.AO[e, j]) and np.isfinite(P.AC[e, j])): return "no print"
    if P.AH[e, j] == P.AL[e, j]: return "locked"
    o = float(P.AO[e, j])
    if not np.isfinite(stop) or o <= stop: return "gapped under the stop"
    if (o - stop) / o * 100 < RISK_MIN_PCT: return "risk under 1%"
    return (e, o, False)


def buy_stop(P, j, k, trig, stop, days=5):
    """standing buy-stop at trig for sessions k+1..k+days. Returns (e, entry, intrabar) or a reason string."""
    if not (np.isfinite(trig) and np.isfinite(stop)): return "no print"
    last = min(k + days, P.T - 1)
    if k + 1 > P.T - 1: return "no session yet"
    for e in range(k + 1, last + 1):
        if not (np.isfinite(P.AH[e, j]) and np.isfinite(P.AC[e, j]) and np.isfinite(P.AO[e, j])): continue
        if P.AH[e, j] == P.AL[e, j]: continue
        if P.AH[e, j] >= trig:
            px = float(max(P.AO[e, j], trig))
            if (px - stop) / px * 100 < RISK_MIN_PCT: return "risk under 1%"
            return (e, px, bool(P.AO[e, j] < trig))
    return "not triggered" if k + days <= P.T - 1 else "no session yet"


def pullback(P, j, k, adr, lowk, window=15):
    """first s in k+1..k+window with |AC - mean AC(s-9..s)| <= adr% x AC while no close since k is at or under lowk; buy the open of
    s+1, stop = lowest low of k+1..s. Returns ((e, entry, intrabar), stop, s) or a reason string."""
    if not (np.isfinite(adr) and np.isfinite(lowk)): return "no print"
    for s in range(k + 1, min(k + window, P.T - 1) + 1):
        c = P.AC[s, j]
        if not np.isfinite(c): continue
        if c <= lowk: return "reaction low broken first"
        with np.errstate(all="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            sma = np.nanmean(P.AC[s - 9:s + 1, j])
        if abs(c - sma) <= adr / 100 * c:
            st = float(np.nanmin(P.AL[k + 1:s + 1, j]))
            r = next_open(P, j, s, st)
            return (r, st, s) if isinstance(r, tuple) else r
    return "no pullback in 15 sessions" if k + window <= P.T - 1 else "no session yet"


# ---------------------------------------------------------------- exits
def gather(P, js, es, hz, lookback=LOW_LOOKBACK):
    """paths for trades (js, es): o, h, l, c of shape (n, hz) from the entry session (NaN past the store), lows of the `lookback`
    sessions before entry (n, lookback), and n_valid = bars inside the store"""
    js = np.asarray(js, int); es = np.asarray(es, int); T = P.T
    cols = es[:, None] + np.arange(-lookback, hz)[None, :]; ok = (cols >= 0) & (cols <= T - 1); cc = np.clip(cols, 0, T - 1)
    def g(A): return np.where(ok, A[cc, js[:, None]], np.nan)
    L = g(P.AL)
    return {"o": g(P.AO)[:, lookback:], "h": g(P.AH)[:, lookback:], "l": L[:, lookback:], "c": g(P.AC)[:, lookback:], "lpre": L,
            "n_valid": np.minimum(hz, T - es)}


def run_exits(path, entry, stop, adr, rule, intrabar=None):
    """vectorised exits. Returns dict of arrays: gross_r, gross_pct, exit_bar, exit_px, half_bar (-1 none), half_px, open (still
    running at the end of the store), reason (0 stop, 1 trail, 2 horizon, 3 open)."""
    o, h, l, c, lpre = path["o"], path["h"], path["l"], path["c"], path["lpre"]; nv = path["n_valid"]
    n, hz = c.shape; hz = min(hz, EXITS[rule])
    entry = np.asarray(entry, float); stop0 = np.asarray(stop, float); adr = np.asarray(adr, float); r = entry - stop0
    intrabar = np.zeros(n, bool) if intrabar is None else np.asarray(intrabar, bool)
    cur = stop0.copy(); done = np.zeros(n, bool); half = np.zeros(n, bool); got = np.zeros(n); half_px = np.full(n, np.nan)
    half_bar = np.full(n, -1); hc = np.full(n, -np.inf); lastc = entry.copy(); ex_px = np.full(n, np.nan); ex_bar = np.full(n, -1)
    reason = np.full(n, -1); tgt = entry + 3 * r; is_half = rule == "HALF3_LOW10"
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for u in range(hz):
            live = ~done & (u < nv)
            act = live & np.isfinite(c[:, u])
            if is_half:
                lo10 = np.nanmin(lpre[:, u:u + LOW_LOOKBACK], axis=1)
                m = act & half & np.isfinite(lo10); cur = np.where(m, np.maximum(cur, lo10), cur)
            ou = o[:, u]; chk = act & np.isfinite(ou) & ~((u == 0) & intrabar)
            m = chk & (ou <= cur)
            ex_px = np.where(m, ou, ex_px); ex_bar = np.where(m, u, ex_bar); reason = np.where(m, np.where(cur > stop0, 1, 0), reason); done |= m; act &= ~m
            if is_half:
                m = act & chk & ~half & (ou >= tgt)
                half_px = np.where(m, ou, half_px); half_bar = np.where(m, u, half_bar); half |= m
            m = act & (l[:, u] <= cur)
            ex_px = np.where(m, cur, ex_px); ex_bar = np.where(m, u, ex_bar); reason = np.where(m, np.where(cur > stop0, 1, 0), reason); done |= m; act &= ~m
            if is_half:
                m = act & ~half & (h[:, u] >= tgt)
                half_px = np.where(m, tgt, half_px); half_bar = np.where(m, u, half_bar); half |= m
            hc = np.where(act, np.maximum(hc, c[:, u]), hc); lastc = np.where(act, c[:, u], lastc)
            if rule == "TRAIL3":
                cur = np.where(act, np.maximum(cur, hc * (1 - 3 * adr / 100)), cur)
            # end of the walk for this trade
            end = live & ~done & (u == np.minimum(hz, nv) - 1)
            ex_px = np.where(end, lastc, ex_px); ex_bar = np.where(end, u, ex_bar)
            reason = np.where(end, np.where(nv < hz, 3, 2), reason); done |= end
    with np.errstate(all="ignore"):
        x = (ex_px - entry) / r; hr = (half_px - entry) / r
        gross_r = np.where(half, 0.5 * hr + 0.5 * x, x)
        gross_pct = np.where(half, 0.5 * (half_px / entry - 1) + 0.5 * (ex_px / entry - 1), ex_px / entry - 1) * 100
    return {"gross_r": gross_r, "gross_pct": gross_pct, "exit_bar": ex_bar, "exit_px": ex_px, "half_bar": half_bar, "half_px": half_px,
            "open": reason == 3, "reason": reason}


def exit_one(o, h, l, c, lpre, n_valid, entry, stop, adr, rule, intrabar=False):
    """scalar reference of run_exits for one trade (plain loop)"""
    hz = min(len(c), EXITS[rule]); r = entry - stop; cur = stop; half = False; got_px = None; hb = -1; hc = -np.inf; lastc = entry
    tgt = entry + 3 * r
    for u in range(hz):
        if u >= n_valid: break
        if not np.isfinite(c[u]):
            if u == min(hz, n_valid) - 1: return _fin(entry, r, half, got_px, hb, lastc, u, 3 if n_valid < hz else 2)
            continue
        if rule == "HALF3_LOW10" and half:
            w = lpre[u:u + LOW_LOOKBACK]
            if np.isfinite(w).any(): cur = max(cur, float(np.nanmin(w)))
        if np.isfinite(o[u]) and not (u == 0 and intrabar):
            if o[u] <= cur: return _fin(entry, r, half, got_px, hb, o[u], u, 1 if cur > stop else 0)
            if rule == "HALF3_LOW10" and not half and o[u] >= tgt: half, got_px, hb = True, o[u], u
        if l[u] <= cur: return _fin(entry, r, half, got_px, hb, cur, u, 1 if cur > stop else 0)
        if rule == "HALF3_LOW10" and not half and h[u] >= tgt: half, got_px, hb = True, tgt, u
        hc = max(hc, c[u]); lastc = c[u]
        if rule == "TRAIL3": cur = max(cur, hc * (1 - 3 * adr / 100))
        if u == min(hz, n_valid) - 1: return _fin(entry, r, half, got_px, hb, lastc, u, 3 if n_valid < hz else 2)
    return _fin(entry, r, half, got_px, hb, lastc, min(hz, n_valid) - 1, 3)


def _fin(entry, r, half, got_px, hb, px, u, why):
    x = (px - entry) / r
    if half:
        return {"gross_r": 0.5 * (got_px - entry) / r + 0.5 * x, "gross_pct": (0.5 * (got_px / entry - 1) + 0.5 * (px / entry - 1)) * 100,
                "exit_bar": u, "exit_px": px, "half_bar": hb, "half_px": got_px, "open": why == 3, "reason": why}
    return {"gross_r": x, "gross_pct": (px / entry - 1) * 100, "exit_bar": u, "exit_px": px, "half_bar": -1, "half_px": np.nan,
            "open": why == 3, "reason": why}


def net(entry, stop, gross_r, gross_pct):
    entry = np.asarray(entry, float); r = entry - np.asarray(stop, float)
    return np.asarray(gross_r) - COST * entry / r, np.asarray(gross_pct) - COST * 100


# ---------------------------------------------------------------- statistics
def block_idx(D, n=2000, block=10, seed=11):
    rng = np.random.default_rng(seed); nb = int(np.ceil(D / block))
    st = rng.integers(0, max(1, D - block + 1), size=(n, nb))
    return (st[:, :, None] + np.arange(block)[None, None, :]).reshape(n, -1)[:, :D]


def per_session(vals, days, D):
    s = np.zeros(D); k = np.zeros(D); v = np.asarray(vals, float); d = np.asarray(days, int); ok = np.isfinite(v)
    np.add.at(s, d[ok], v[ok]); np.add.at(k, d[ok], 1)
    return s, k


def boot_trades(vals, days, D, idx=None):
    """per-trade mean with a 90% range: block bootstrap over sessions 0..D-1 (trades carried by their session); one-sided p (mean > 0)"""
    v = np.asarray(vals, float); v = v[np.isfinite(v)]
    if v.size == 0: return None
    s, k = per_session(vals, days, D); m = s.sum() / k.sum()
    if D < 20: return {"mean": round(float(m), 4), "lo": None, "hi": None, "p": None, "n": int(k.sum())}
    idx = block_idx(D) if idx is None else idx
    with np.errstate(all="ignore"): ms = s[idx].sum(1) / k[idx].sum(1)
    ms = ms[np.isfinite(ms)]; lo, hi = np.percentile(ms, [5, 95]); p = (1 + int(((ms - m) >= m).sum())) / (ms.size + 1)
    return {"mean": round(float(m), 4), "lo": round(float(lo), 4), "hi": round(float(hi), 4), "p": round(float(p), 4), "n": int(k.sum())}


def boot_diff(va, da, vb, db, D, idx=None):
    """per-trade mean of set a minus set b, both resampled on the same session blocks"""
    sa, ka = per_session(va, da, D); sb, kb = per_session(vb, db, D)
    if ka.sum() == 0 or kb.sum() == 0: return None
    m = sa.sum() / ka.sum() - sb.sum() / kb.sum()
    idx = block_idx(D) if idx is None else idx
    with np.errstate(all="ignore"): ms = sa[idx].sum(1) / ka[idx].sum(1) - sb[idx].sum(1) / kb[idx].sum(1)
    ms = ms[np.isfinite(ms)]; lo, hi = np.percentile(ms, [5, 95])
    return {"mean": round(float(m), 4), "lo": round(float(lo), 4), "hi": round(float(hi), 4)}


def bh(ps):
    ps = np.asarray(ps, float); m = ps.size
    if m == 0: return ps
    o = np.argsort(ps); q = ps[o] * m / np.arange(1, m + 1); q = np.minimum.accumulate(q[::-1])[::-1]
    out = np.empty(m); out[o] = np.minimum(q, 1.0); return out


# ---------------------------------------------------------------- the account
def account(trades, AC, start, end, capital=150000.0, risk=0.01, max_open=6, cap=0.25, side_cost=0.002):
    """day-by-day account. trades: list of dicts with e (entry session), entry, stop, j, rank (lower = first), sales: list of
    (session, fraction of the original position, price). Entries at the open (before that day's sales); equity = cash + positions at
    the last close. Returns final equity, return %, max drawdown %, trades taken, entries by month index."""
    by_e = {}
    for tr in trades:
        if start <= tr["e"] <= end: by_e.setdefault(tr["e"], []).append(tr)
    cash = capital; pos = []; peak = capital; mdd = 0.0; taken = 0; skipped_slots = 0; eq = capital; entries_on = []
    for u in range(start, end + 1):
        for tr in sorted(by_e.get(u, []), key=lambda x: x["rank"]):
            if len(pos) >= max_open: skipped_slots += 1; continue
            per = tr["entry"] - tr["stop"]
            q = int(min(risk * eq / per, cap * eq / tr["entry"], cash / (tr["entry"] * (1 + side_cost))))
            if q < 1: continue
            cash -= q * tr["entry"] * (1 + side_cost); pos.append({"tr": tr, "q0": q, "q": q, "last": tr["entry"]}); taken += 1; entries_on.append(u)
        keep = []
        for p in pos:
            for (su, frac, px) in p["tr"]["sales"]:
                if su == u:
                    sq = p["q"] if frac >= 0.999 or round(p["q0"] * frac) >= p["q"] else int(round(p["q0"] * frac))
                    cash += sq * px * (1 - side_cost); p["q"] -= sq
            if p["q"] > 0: keep.append(p)
        pos = keep
        val = 0.0
        for p in pos:
            c = AC[u, p["tr"]["j"]]
            if np.isfinite(c): p["last"] = c
            val += p["q"] * p["last"]
        eq = cash + val; peak = max(peak, eq); mdd = max(mdd, (peak - eq) / peak)
    return {"final": round(eq, 0), "ret_pct": round((eq / capital - 1) * 100, 2), "max_dd_pct": round(mdd * 100, 2), "trades": taken,
            "skipped_no_slot": skipped_slots, "entry_sessions": entries_on, "open_at_end": len(pos)}


def sales_of(e, ex):
    """account sales list for one trade from run_exits row values (entry session e)"""
    out = []
    if ex["half_bar"] >= 0: out.append((e + int(ex["half_bar"]), 0.5, float(ex["half_px"])))
    out.append((e + int(ex["exit_bar"]), 1.0, float(ex["exit_px"])))
    return out
