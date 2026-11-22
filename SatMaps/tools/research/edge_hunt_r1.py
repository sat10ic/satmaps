#!/usr/bin/env python3
"""Edge hunt R, part R1 (23 Nov 2026): the TradingView "ML-Enhanced Multi-Indicator Composite Signal", rebuilt from its published description,
run on NSE daily bars for every liquid stock, traded long only on its own Buy / Sell signals, against the same five votes at equal weights,
a 20-session EMA alone and SuperTrend alone. Registration: design/EDGE_HUNT_R_PREREG_2026-11-23.md (md5 checked before anything runs).

Choices made at build time (the registration leaves them open; none was chosen after seeing a result):
- ATR and EMA start from the first available bar (TradingView seeds them with a simple average); every slice warms up 250+ sessions first.
- A vote's accuracy window is its last N sessions with a judged prediction (sessions where the stock did not trade carry no prediction).
- A prediction whose outcome is a flat close (no change after h sessions) counts as judged and wrong.
- Weights only move on sessions where the stock traded. The composite exists only when all five votes can be computed.
- An exit signalled when the next open is missing waits for the next session with an open; a stock with no price for 20 sessions is sold at its
  last close. A trade still open when the slice ends is closed at the slice's last available open (counted, and the count reported).

Usage, from SatMaps/: BHAV=<joined 2010-2026 store> EDGE_LONG_CACHE=<cache> python3 tools/research/edge_hunt_r1.py [--dry]
Output: design/data/edge_hunt_r1.json"""
import gc, hashlib, json, os, sys, time, warnings
from collections import defaultdict
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "web" / "tools")); warnings.simplefilter("ignore")
REG = ROOT / "design" / "EDGE_HUNT_R_PREREG_2026-11-23.md"; REG_MD5 = "3fbe97868a63883780ca8501ccd9f63f"; OUT = ROOT / "design" / "data" / "edge_hunt_r1.json"
SLICES = {"A": ("2010-01-01", "2019-06-30", "2011-03-01", "2018-12-31", "2011-2018"), "B": ("2018-01-01", "2026-11-17", "2019-01-01", "2099-12-31", "2019-2026")}
SETTINGS = {"swing": (200, 10), "default": (100, 5)}           # (learning period N, prediction horizon h); swing = the text's daily setting (primary)
LR, WMIN, WARM = 0.1, 0.05, 20
TH = {"buy": (0.60, 0.40), "strong": (0.75, 0.25)}
COST = 0.004; DRAWS = 2000; BLOCK = 60; SEED = 20261123
VOTES = ["SuperTrend (10, 3)", "close above its 20-session EMA", "close above the day's average traded price (VWAP)", "14-session regression slope above zero", "close above the previous day's central pivot range (CPR)"]
SYSTEMS = ["ML_swing", "EQUAL", "EMA20", "SUPERTREND", "ML_default", "ML_swing_strong", "EQUAL_strong"]


def votes(P):
    """T x N x 5 int8: +1 bull, -1 bear, 0 not computable"""
    T, N = P.T, P.N; AC, AH, AL, C, AV = P.AC, P.AH, P.AL, P.C, P.AV; V = np.zeros((T, N, 5), np.int8)
    atr = np.full(N, np.nan); up = np.full(N, np.nan); dn = np.full(N, np.nan); d = np.ones(N); lastc = np.full(N, np.nan); ema = np.full(N, np.nan); a = 2.0 / 21
    with np.errstate(all="ignore"):
        for t in range(T):
            h, l, c = AH[t], AL[t], AC[t]; ok = np.isfinite(h) & np.isfinite(l) & np.isfinite(c); pc = np.where(np.isfinite(lastc), lastc, c)
            tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc))); atr = np.where(ok, np.where(np.isfinite(atr), atr + (tr - atr) / 10.0, tr), atr)
            hl2 = (h + l) / 2; ub = hl2 - 3.0 * atr; db = hl2 + 3.0 * atr
            up_new = np.where(np.isfinite(up) & (pc > up), np.maximum(ub, up), ub); dn_new = np.where(np.isfinite(dn) & (pc < dn), np.minimum(db, dn), db)
            d_new = np.where((d < 0) & np.isfinite(dn) & (c > dn), 1.0, np.where((d > 0) & np.isfinite(up) & (c < up), -1.0, d))
            d = np.where(ok, d_new, d); up = np.where(ok, up_new, up); dn = np.where(ok, dn_new, dn); ema = np.where(ok, np.where(np.isfinite(ema), ema + a * (c - ema), c), ema)
            V[t, :, 0] = np.where(ok & np.isfinite(atr), d, 0); V[t, :, 1] = np.where(ok, np.where(c > ema, 1, -1), 0); lastc = np.where(ok, c, lastc)
        V[:, :, 2] = np.where(np.isfinite(C) & np.isfinite(AV), np.where(C > AV, 1, -1), 0)
        xm = np.arange(14) - 6.5; num = np.zeros((T, N))
        for j in range(14):
            S = np.full((T, N), np.nan); S[13:] = AC[j:T - 13 + j]; num += xm[j] * S
        slope = num / float((xm ** 2).sum()); V[:, :, 3] = np.where(np.isfinite(slope), np.where(slope > 0, 1, -1), 0)
        top = np.full((T, N), np.nan); p = (AH[:-1] + AL[:-1] + AC[:-1]) / 3; bc = (AH[:-1] + AL[:-1]) / 2; top[1:] = np.maximum(2 * p - bc, bc)
        V[:, :, 4] = np.where(np.isfinite(top) & np.isfinite(AC), np.where(AC > top, 1, -1), 0)
    return V


def ml_composite(P, V, Nl, h):
    """the accuracy-weighted composite; also returns the cumulative judged counts and the per-session hit array used for the accuracy table"""
    T, N = P.T, P.N; AC = P.AC
    F = np.zeros((T, N), np.int8)
    with np.errstate(all="ignore"): F[:T - h] = np.sign(AC[h:] - AC[:T - h]).astype(np.int8); fok = np.zeros((T, N), bool); fok[:T - h] = np.isfinite(AC[h:]) & np.isfinite(AC[:T - h])
    judged = (V != 0) & fok[:, :, None]; hit = judged & (V == F[:, :, None])
    CS = np.cumsum(hit, axis=0, dtype=np.int32); CV = np.cumsum(judged, axis=0, dtype=np.int32)
    w = np.full((N, 5), 0.2); comp = np.full((T, N), np.nan, np.float32); bull = V > 0; allok = (V != 0).all(axis=2); wsum = np.zeros(5); wn_ = 0
    for t in range(T):
        s = t - h
        if s >= 0:
            lo = s - Nl; cs = CS[s] - (CS[lo] if lo >= 0 else 0); cv = CV[s] - (CV[lo] if lo >= 0 else 0)
            with np.errstate(all="ignore"):
                acc = np.where(cv > 0, cs / np.maximum(cv, 1), np.nan); tot = acc.sum(axis=1, keepdims=True)
                ready = (CV[s].min(axis=1) >= WARM) & np.isfinite(acc).all(axis=1) & (tot[:, 0] > 0) & np.isfinite(AC[t])
                wn = w + LR * (acc / tot - w); wn = np.maximum(wn, WMIN); wn = wn / wn.sum(axis=1, keepdims=True)
            w = np.where(ready[:, None], wn, w)
        comp[t] = np.where(allok[t], (w * bull[t]).sum(axis=1), np.nan)
        if allok[t].any(): wsum += w[allok[t]].sum(axis=0); wn_ += int(allok[t].sum())
    return comp, F, fok, hit, judged, wsum / max(1, wn_)


def simulate(P, U, counted, fire, exit_, mo):
    """long only: enter at the next open after a fire evening (in the universe, counted window, not held), exit at the next open after an exit evening"""
    T, N = P.T, P.N; AO, AH, AL, AC = P.AO, P.AH, P.AL, P.AC; hold = np.zeros(N, bool); e_t = np.full(N, -1); e_px = np.full(N, np.nan); sig = np.full(N, -1)
    pend_in = np.zeros(N, bool); pend_sig = np.full(N, -1); pend_out = np.zeros(N, bool); last_t = np.full(N, -1); trades = []; not_entered = 0
    for t in range(T):
        o = AO[t]; ofin = np.isfinite(o)
        # exits at this open
        go = hold & pend_out & ofin
        for n in np.nonzero(go)[0]: trades.append((int(n), int(sig[n]), int(e_t[n]), t, float(e_px[n]), float(o[n]), "signal"))
        hold[go] = False; pend_out[go] = False
        # entries at this open
        if pend_in.any():
            ok = pend_in & ofin & (AH[t] != AL[t]); not_entered += int((pend_in & ~ok).sum())
            hold[ok] = True; e_t[ok] = t; e_px[ok] = o[ok]; sig[ok] = pend_sig[ok]; pend_in[:] = False
        fin = np.isfinite(AC[t]); last_t[fin] = t
        gone = hold & (t - last_t >= 20) & (last_t >= 0)
        for n in np.nonzero(gone)[0]: trades.append((int(n), int(sig[n]), int(e_t[n]), int(last_t[n]), float(e_px[n]), float(AC[last_t[n], n]), "gone"))
        hold[gone] = False; pend_out[gone] = False
        if t == T - 1: break
        # evening t
        pend_out |= hold & (e_t <= t) & exit_[t]
        f = fire[t] & ~hold & U[t] & counted[t]
        pend_in = f.copy(); pend_sig[f] = t
    for n in np.nonzero(hold)[0]:
        lt = T - 1; px = AO[lt, n] if np.isfinite(AO[lt, n]) else AC[last_t[n], n]
        trades.append((int(n), int(sig[n]), int(e_t[n]), lt if np.isfinite(AO[lt, n]) else int(last_t[n]), float(e_px[n]), float(px), "end"))
    return trades, not_entered


def run_slice(key, dry=False):
    since, until, c0, c1, label = SLICES[key]
    if dry: since, until, c0, c1 = "2024-06-01", "2026-11-17", "2025-06-01", "2099-12-31"
    os.environ["STALK_SINCE"] = since; os.environ["STALK_UNTIL"] = until
    import panel_ca, patterns_core as PC, runner_model_core as R
    t0 = time.time(); P = panel_ca.load_panel(); dates = [str(d) for d in P.dates]; T, N = P.T, P.N; fund, fund_src = R.fund_mask(P)
    print(f"[{key}] loaded {dates[0]}..{dates[-1]} T={T} N={N} in {time.time() - t0:.0f}s", flush=True)
    U = np.zeros((T, N), bool); breadth = np.full(T, np.nan)
    for t in range(PC.LEAD, T):
        U[t] = PC.universe(P, t, fund)
        with np.errstate(all="ignore"): breadth[t] = 100 * float(np.mean((P.AC[t] > np.nanmean(P.AC[t - 49:t + 1], axis=0))[U[t]])) if U[t].any() else np.nan
    counted = np.array([c0 <= d <= c1 for d in dates])[:, None] & np.ones((1, N), bool)
    mo = np.ones(T)
    with np.errstate(all="ignore"):
        for t in range(1, T):
            r = P.AO[t] / P.AO[t - 1] - 1; m = U[t - 1] & np.isfinite(r); mo[t] = mo[t - 1] * (1 + (float(np.mean(r[m])) if m.any() else 0.0))
    print(f"[{key}] universe done {time.time() - t0:.0f}s", flush=True)
    V = votes(P); bull = V > 0; allok = (V != 0).all(axis=2)
    eq = np.where(allok, bull.mean(axis=2), np.nan)
    comps = {}; acc = {}; wmean = {}
    for sk, (Nl, h) in SETTINGS.items():
        comp, F, fok, hit, judged, wm = ml_composite(P, V, Nl, h); comps[sk] = comp; wmean[sk] = [round(float(x), 4) for x in wm]
        base = U & counted & fok & allok                                           # the indicator's own accuracy, on universe stock-sessions of the counted window
        a = {VOTES[k]: round(100 * float(hit[:, :, k][base & judged[:, :, k]].mean()), 2) for k in range(5)}
        mld = np.where(comp >= 0.5, 1, -1); eqd = np.where(eq >= 0.5, 1, -1)
        a["ML composite"] = round(100 * float((mld == F)[base].mean()), 2); a["EQUAL composite"] = round(100 * float((eqd == F)[base].mean()), 2)
        a["stock_sessions"] = int(base.sum()); acc[sk] = a; del F, fok, hit, judged; gc.collect()
        print(f"[{key}] composite {sk} done {time.time() - t0:.0f}s", flush=True)
    def cross_up(x, b):
        f = np.zeros_like(allok); f[1:] = (x[1:] >= b) & (x[:-1] < b); return f
    def cross_dn(x, b):
        f = np.zeros_like(allok); f[1:] = (x[1:] <= b) & (x[:-1] > b); return f
    st = V[:, :, 0].astype(np.int8); em = V[:, :, 1].astype(np.int8)
    defs = {"ML_swing": (cross_up(comps["swing"], 0.60), comps["swing"] <= 0.40), "EQUAL": (cross_up(eq, 0.60), eq <= 0.40),
            "EMA20": (cross_up(em.astype(float), 1.0) & (np.roll(em, 1, axis=0) == -1), em == -1), "SUPERTREND": (cross_up(st.astype(float), 1.0) & (np.roll(st, 1, axis=0) == -1), st == -1),
            "ML_default": (cross_up(comps["default"], 0.60), comps["default"] <= 0.40), "ML_swing_strong": (cross_up(comps["swing"], 0.75), comps["swing"] <= 0.25), "EQUAL_strong": (cross_up(eq, 0.75), eq <= 0.25)}
    syms = [str(s) for s in P.syms]; out = {"label": label, "store": f"{dates[0]} .. {dates[-1]} ({T} sessions)", "counted_entries": f"{c0} .. {min(c1, dates[-1])}", "fund_list": fund_src,
                                           "universe_stock_sessions_counted": int((U & counted).sum()), "accuracy_the_indicators_way_pct": acc, "ml_mean_weights": {sk: dict(zip(VOTES, wmean[sk])) for sk in wmean}, "systems": {}}
    ses = {}
    for name in SYSTEMS:
        fire, ex = defs[name]; tr, ne = simulate(P, U, counted, fire, ex, mo); rows = []
        for n, s, e, x, pe, px, how in tr:
            net = px / pe - 1 - COST; mk = mo[x] / mo[e] - 1
            rows.append({"sym": syms[n], "signal": dates[s], "s": s, "entry": dates[e], "exit": dates[x], "days": x - e, "net": net, "excess": net - mk, "how": how, "state": breadth[s]})
        out["systems"][name] = {"not_entered_locked_or_missing_open": ne}; ses[name] = rows
        print(f"[{key}] {name}: {len(rows)} trades {time.time() - t0:.0f}s", flush=True)
    # second-route checks on a few stocks with full data (plain loops, separate code)
    chk = second_route(P, V, comps, eq, U, dates) if key == "B" or dry else None
    del P, V, comps, eq, U; gc.collect()
    return out, ses, chk


def second_route(P, V, comps, eq, U, dates):
    """plain per-stock loops against the vectorised votes and composite, for 6 stocks with the most prices"""
    T = P.T; full = np.isfinite(P.AC).sum(axis=0); pick = np.argsort(-full)[:6]; res = {"stocks": [str(P.syms[n]) for n in pick], "mismatches": {}}
    mism = defaultdict(int); cmp_n = 0
    for n in pick:
        h, l, c, cr, av = P.AH[:, n], P.AL[:, n], P.AC[:, n], P.C[:, n], P.AV[:, n]
        atr = None; up = dn = None; d = 1; ema = None; lastc = None; stv = []; emv = []
        for t in range(T):
            if not (np.isfinite(h[t]) and np.isfinite(l[t]) and np.isfinite(c[t])): stv.append(None); emv.append(None); continue
            pc = lastc if lastc is not None else c[t]; tr = max(h[t] - l[t], abs(h[t] - pc), abs(l[t] - pc)); atr = tr if atr is None else atr + (tr - atr) / 10
            ub = (h[t] + l[t]) / 2 - 3 * atr; db = (h[t] + l[t]) / 2 + 3 * atr
            nu = max(ub, up) if (up is not None and pc > up) else ub; nd = min(db, dn) if (dn is not None and pc < dn) else db
            if d < 0 and dn is not None and c[t] > dn: d = 1
            elif d > 0 and up is not None and c[t] < up: d = -1
            up, dn = nu, nd; ema = c[t] if ema is None else ema + (2 / 21) * (c[t] - ema); lastc = c[t]; stv.append(d); emv.append(1 if c[t] > ema else -1)
        for t in range(260, T):
            if stv[t] is None: continue
            cmp_n += 1
            if V[t, n, 0] != stv[t]: mism["supertrend"] += 1
            if V[t, n, 1] != emv[t]: mism["ema20"] += 1
            if np.isfinite(cr[t]) and np.isfinite(av[t]) and V[t, n, 2] != (1 if cr[t] > av[t] else -1): mism["vwap"] += 1
            y = c[t - 13:t + 1]
            if np.isfinite(y).all() and V[t, n, 3] != (1 if np.polyfit(np.arange(14), y, 1)[0] > 0 else -1): mism["linreg"] += 1
            if t >= 1 and np.isfinite([h[t - 1], l[t - 1], c[t - 1]]).all():
                pv = (h[t - 1] + l[t - 1] + c[t - 1]) / 3; bc = (h[t - 1] + l[t - 1]) / 2
                if V[t, n, 4] != (1 if c[t] > max(2 * pv - bc, bc) else -1): mism["cpr"] += 1
        # the weight loop for this stock, by plain Python, swing setting
        from collections import deque
        Nl, hh = SETTINGS["swing"]; vv = V[:, n, :]; w = [0.2] * 5; win = [deque() for _ in range(5)]; tot = [0] * 5
        for t in range(T):
            s = t - hh
            if s >= 0:
                if np.isfinite(c[s]) and np.isfinite(c[s + hh]):
                    f = int(np.sign(c[s + hh] - c[s]))
                    for k in range(5):
                        if vv[s, k] != 0: win[k].append((s, 1 if vv[s, k] == f else 0)); tot[k] += 1
                for k in range(5):
                    while win[k] and win[k][0][0] <= s - Nl: win[k].popleft()
                if all(tot[k] >= WARM for k in range(5)) and all(len(win[k]) for k in range(5)) and np.isfinite(c[t]):
                    a = [sum(x for _, x in win[k]) / len(win[k]) for k in range(5)]; sa = sum(a)
                    if sa > 0:
                        w = [max(w[k] + LR * (a[k] / sa - w[k]), WMIN) for k in range(5)]; sw = sum(w); w = [x / sw for x in w]
            if (vv[t] != 0).all() and t >= 260:
                plain = sum(w[k] for k in range(5) if vv[t, k] > 0)
                if not np.isfinite(comps["swing"][t, n]) or abs(plain - float(comps["swing"][t, n])) > 1e-4: mism["ml_composite_swing"] += 1
    res["mismatches"] = dict(mism); res["stock_sessions_compared"] = cmp_n
    return res


def boot(rows_by_session, sessions, rng, other=None):
    """moving blocks of BLOCK consecutive entry sessions; mean of per-trade excess (pct); with other: difference of means, same blocks"""
    S = len(sessions); idx_of = {s: i for i, s in enumerate(sessions)}
    def arr(rbs):
        sm = np.zeros(S); ct = np.zeros(S)
        for s, v in rbs.items():
            if s in idx_of: sm[idx_of[s]] += sum(v); ct[idx_of[s]] += len(v)
        return sm, ct
    sa, ca = arr(rows_by_session); nb = int(np.ceil(S / BLOCK)); starts = rng.integers(0, max(1, S - BLOCK + 1), (DRAWS, nb)); ix = (starts[:, :, None] + np.arange(BLOCK)).reshape(DRAWS, -1)[:, :S]
    ma = sa[ix].sum(1) / np.maximum(1, ca[ix].sum(1)); point = sa.sum() / max(1, ca.sum())
    if other is None: return [round(100 * point, 3), round(100 * float(np.percentile(ma, 5)), 3), round(100 * float(np.percentile(ma, 95)), 3)]
    sb, cb = arr(other); mb = sb[ix].sum(1) / np.maximum(1, cb[ix].sum(1)); d = ma - mb; pd_ = point - sb.sum() / max(1, cb.sum())
    return [round(100 * pd_, 3), round(100 * float(np.percentile(d, 5)), 3), round(100 * float(np.percentile(d, 95)), 3)]


def summarize(rows, stock_sessions):
    if not rows: return {"trades": 0}
    net = np.array([r["net"] for r in rows]); ex = np.array([r["excess"] for r in rows]); days = np.array([r["days"] for r in rows])
    worst = sorted(rows, key=lambda r: r["net"])[:5]
    st = lambda v: "helping" if v >= 60 else "hurting" if v <= 40 else "mixed" if np.isfinite(v) else "unknown"
    by_state = defaultdict(list); by_year = defaultdict(list)
    for r in rows: by_state[st(r["state"])].append(r["excess"]); by_year[r["signal"][:4]].append(r["excess"])
    return {"trades": len(rows), "mean_net_pct": round(100 * float(net.mean()), 3), "mean_net_excess_pct": round(100 * float(ex.mean()), 3), "middle_net_pct": round(100 * float(np.median(net)), 3),
            "made_money_per_100": round(100 * float((net > 0).mean()), 1), "avg_days_held": round(float(days.mean()), 1), "middle_days_held": float(np.median(days)),
            "trades_per_stock_year": round(len(rows) / max(1, stock_sessions / 250), 2), "time_in_market_pct": round(100 * float(days.sum()) / max(1, stock_sessions), 1),
            "sum_of_net_pct": round(100 * float(net.sum()), 1), "closed_at_end_or_gone": sum(1 for r in rows if r["how"] != "signal"),
            "worst_5": [{"stock": r["sym"], "entry": r["entry"], "exit": r["exit"], "net_pct": round(100 * r["net"], 2)} for r in worst],
            "by_state": {k: {"trades": len(v), "mean_net_excess_pct": round(100 * float(np.mean(v)), 3)} for k, v in sorted(by_state.items())},
            "by_year": {k: {"trades": len(v), "mean_net_excess_pct": round(100 * float(np.mean(v)), 3)} for k, v in sorted(by_year.items())}}


def main(argv):
    if hashlib.md5(REG.read_bytes()).hexdigest() != REG_MD5: raise SystemExit("the registration file changed: nothing is run")
    dry = "--dry" in argv; keys = ["B"] if dry else ["A", "B"]; rng = np.random.default_rng(SEED)
    doc = {"_meta": {"built_by": "tools/research/edge_hunt_r1.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "dry_run": dry, "cost_pct_round_trip": 100 * COST,
                     "settings": {k: {"learning_period": v[0], "prediction_horizon": v[1]} for k, v in SETTINGS.items()}, "primary": "ML_swing (learning period 200, horizon 10, Buy 0.60 / Sell 0.40)",
                     "bootstrap": f"moving blocks of {BLOCK} consecutive entry sessions, {DRAWS} draws, seed {SEED}, 90%", "votes": VOTES}, "periods": {}}
    allrows = {k: {} for k in keys}; per_sessions = {}
    for k in keys:
        out, ses, chk = run_slice(k, dry); label = out["label"]; allrows[k] = ses
        sess = sorted({r["s"] for rows in ses.values() for r in rows}); per_sessions[k] = sess; ss = out["universe_stock_sessions_counted"]
        bys = {name: defaultdict(list) for name in SYSTEMS}
        for name in SYSTEMS:
            for r in ses[name]: bys[name][r["s"]].append(r["excess"])
        allsess = list(range(min(sess), max(sess) + 1)) if sess else []
        for name in SYSTEMS:
            out["systems"][name].update(summarize(ses[name], ss)); out["systems"][name]["mean_net_excess_range90_pct"] = boot(bys[name], allsess, rng)[1:]
        out["differences_pct"] = {f"{a} minus {b}": boot(bys[a], allsess, rng, bys[b]) for a, b in (("ML_swing", "EQUAL"), ("ML_swing", "EMA20"), ("ML_swing", "SUPERTREND"), ("EQUAL", "EMA20"), ("ML_default", "EQUAL"))}
        if chk: out["second_route"] = chk
        doc["periods"][label] = out
        OUT.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    labels = list(doc["periods"])
    if len(labels) == 2:
        diff = [doc["periods"][l]["differences_pct"]["ML_swing minus EQUAL"] for l in labels]; own = [[doc["periods"][l]["systems"]["ML_swing"]["mean_net_excess_pct"], *doc["periods"][l]["systems"]["ML_swing"]["mean_net_excess_range90_pct"]] for l in labels]
        doc["readings"] = {"R1a": "the learning adds something" if all(d[1] > 0 for d in diff) else "not shown here",
                           "R1a_detail": {l: d for l, d in zip(labels, diff)},
                           "R1b": "the composite pays after cost" if all(o[1] > 0 for o in own) else "not shown here",
                           "R1b_detail": {l: o for l, o in zip(labels, own)}}
    OUT.write_text(json.dumps(doc, indent=1), encoding="utf-8"); print(json.dumps(doc.get("readings", {}), indent=1))


if __name__ == "__main__":
    main(sys.argv)
