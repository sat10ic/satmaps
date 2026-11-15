#!/usr/bin/env python3
"""Independent audit of web/tools/build_cloud_daily.py's payloads (15 Nov 2026).

Recomputes cloud_market / cloud_movers / cloud_groups / cloud_buyers / cloud_listings / data_dates from the raw NSE daily CSVs with this
file's own reader (csv module, plain loops) and its own split/bonus adjustment (a forward walk per stock: an adjusted series X that moves by
close / NSE previous close on a normal day and stays flat across a day more than 25% from the previous-close field, so any ratio between two
sessions uses only the files between them). The builder is NOT imported for the recompute.

Reference imports, used only where the audit must compare against a frozen core or needs a whole-store label (each says so where used):
  asym_core.fund_symbol_mask  the whole-store fund label (correlation/basket screen); checked by its md5 against the payload _meta
  combo_core.pp_parts / explosion_core.precompute  item 4: the presence parts compared against the cores' own flag functions
  build_cloud_daily (only with --lookahead)  item 7: the builder re-run on a store cut at three sessions it did not test

Usage: BHAV=<folder> python3 tools/research/cloud_daily_audit.py [--lookahead]
Prints PASS / FAIL lines with tolerances. Exit 1 on any FAIL.
"""
import csv, glob, hashlib, json, os, random, re, sys
from datetime import datetime
from pathlib import Path
import numpy as np
import warnings
warnings.simplefilter("ignore", RuntimeWarning)

ROOT = Path(__file__).resolve().parents[2]
PUB, DATA, FEEDS = ROOT / "web" / "public" / "data", ROOT / "design" / "data", ROOT / "design" / "data" / "feeds"
BHAV = os.environ.get("BHAV")
TIE = 1e-9
RES = {"pass": 0, "fail": 0, "lines": []}


def check(name, ok, mine, theirs, tol=""):
    s = f"{'PASS' if ok else 'FAIL'} {name}: mine {mine} | payload {theirs}" + (f" (tol {tol})" if tol else "")
    print(s, flush=True); RES["pass" if ok else "fail"] += 1; RES["lines"].append(s)
    return ok


def info(s): print("     " + s, flush=True)


def close(a, b, tol):
    if a is None or b is None: return a is None and b is None
    return abs(a - b) <= tol


def load(n): return json.loads((PUB / n).read_text(encoding="utf-8"))


# ---------------------------------------------------------------- raw reader (own code)
def fnum(x):
    x = x.strip()
    if x in ("", "-"): return None
    return float(x)          # raises ValueError on junk: the row is dropped, as the store's reader does


def session_files():
    """{YYYY-MM-DD: path} keyed by DATE1 inside each file (several files can hold one session: identical copies)"""
    out = {}
    for p in sorted(glob.glob(os.path.join(BHAV, "sec_bhavdata_full_*.csv"))):
        with open(p, encoding="utf-8", errors="ignore") as fh:
            r = csv.reader(fh); next(r); row = next(r)
        d = datetime.strptime(row[2].strip(), "%d-%b-%Y").strftime("%Y-%m-%d")
        out.setdefault(d, p)
    return dict(sorted(out.items()))


def read_file(path):
    """every row: (sym, ser, fields dict or None when a numeric field does not parse)"""
    rows = []
    with open(path, encoding="utf-8", errors="ignore") as fh:
        r = csv.reader(fh); hdr = [h.strip() for h in next(r)]; ix = {h: i for i, h in enumerate(hdr)}
        for p in r:
            if len(p) < len(hdr): continue
            g = lambda k: p[ix[k]].strip()
            try:
                d = {"prev": fnum(g("PREV_CLOSE")), "o": fnum(g("OPEN_PRICE")), "h": fnum(g("HIGH_PRICE")), "l": fnum(g("LOW_PRICE")), "c": fnum(g("CLOSE_PRICE")),
                     "v": fnum(g("TTL_TRD_QNTY")), "turn": fnum(g("TURNOVER_LACS")), "dp": fnum(g("DELIV_PER"))}
            except ValueError:
                d = None
            if d is not None:
                for k, col in (("trades", "NO_OF_TRADES"), ("dq", "DELIV_QTY")):
                    try: d[k] = fnum(g(col))
                    except ValueError: d[k] = None
            rows.append((g("SYMBOL"), g("SERIES"), d))
    return rows


class Raw: pass


def load_raw(upto=None):
    R = Raw(); sf = session_files()
    if upto: sf = {d: p for d, p in sf.items() if d <= upto}
    R.dates = list(sf); R.paths = sf; T = len(R.dates)
    days, syms = [], {}
    R.first_any_ser = {}            # sym -> set of series seen before its first EQ/BE row
    R.first_eq_raw = {}
    for d in R.dates:
        day = {}
        for sym, ser, f in read_file(sf[d]):
            if ser in ("EQ", "BE"):
                R.first_eq_raw.setdefault(sym, d)
            elif sym not in R.first_eq_raw:
                R.first_any_ser.setdefault(sym, set()).add(ser)
            if ser not in ("EQ", "BE") or f is None: continue
            if None in (f["o"], f["h"], f["l"], f["c"], f["prev"]) or f["c"] <= 0 or f["prev"] <= 0: continue
            if sym.endswith("-RE") or sym.endswith("-RE1"): continue
            day[sym] = f; syms.setdefault(sym, None)
        days.append(day)
    R.syms = sorted(syms); N = len(R.syms); idx = {s: j for j, s in enumerate(R.syms)}; R.idx = idx
    A = {k: np.full((T, N), np.nan) for k in ("O", "H", "L", "C", "PREV", "V", "TO", "DQ", "NT", "DP")}
    for t, day in enumerate(days):
        for s, f in day.items():
            j = idx[s]
            A["O"][t, j], A["H"][t, j], A["L"][t, j], A["C"][t, j], A["PREV"][t, j] = f["o"], f["h"], f["l"], f["c"], f["prev"]
            # a zero or missing volume / turnover / delivery / trade count is "no value", never 0 (the store's convention)
            A["V"][t, j] = f["v"] or np.nan; A["TO"][t, j] = f["turn"] or np.nan; A["DQ"][t, j] = f.get("dq") or np.nan; A["NT"][t, j] = f.get("trades") or np.nan
    for k, v in A.items(): setattr(R, k, v)
    R.days = days; R.T, R.N = T, N
    R.RAWRET = R.C / R.PREV - 1
    R.CA = np.abs(R.RAWRET) > 0.25
    R.RET = np.where(R.CA, np.nan, R.RAWRET)
    # own adjustment: forward walk per stock
    X = np.full((T, N), np.nan)
    for j in range(N):
        x = None
        for t in range(T):
            c = R.C[t, j]
            if not np.isfinite(c): continue
            if x is None: x = c
            elif not R.CA[t, j]: x = x * c / R.PREV[t, j]
            X[t, j] = x
    last = np.array([R.C[np.where(np.isfinite(R.C[:, j]))[0][-1], j] / X[np.where(np.isfinite(X[:, j]))[0][-1], j] if np.isfinite(R.C[:, j]).any() else np.nan for j in range(N)])
    R.AC = X * last
    F = R.AC / R.C; R.AH, R.AL, R.AO = R.H * F, R.L * F, R.O * F
    R.first = np.where(np.isfinite(R.C).any(axis=0), np.argmax(np.isfinite(R.C), axis=0), T)
    R.TK = R.TO * 1e5 / R.NT
    R.SK = special_mask(R.dates)
    return R


def old_chain(R):
    """the loader before the chain fix: backwards, restarting at the raw close whenever the next session has no print"""
    T, N = R.T, R.N; AC = np.full((T, N), np.nan); AC[-1] = R.C[-1]
    for t in range(T - 2, -1, -1):
        nxt = np.where(R.CA[t + 1], AC[t + 1], AC[t + 1] / (1 + R.RET[t + 1]))
        AC[t] = np.where(np.isfinite(nxt) & np.isfinite(R.C[t]), nxt, R.C[t])
    return AC


# ---------------------------------------------------------------- own definitions
def liquid(R, t, AC=None):
    AC = R.AC if AC is None else AC
    w = slice(t - 19, t + 1)
    return (np.nanmedian(R.TO[w], axis=0) >= 500) & (np.isfinite(R.C[w]).sum(axis=0) >= 15) & np.isfinite(AC[t]) & np.isfinite(AC[t - 62])


def breadth(R, t, AC=None):
    AC = R.AC if AC is None else AC
    liq = liquid(R, t, AC); ma = np.nanmean(AC[t - 49:t + 1], axis=0)
    with np.errstate(invalid="ignore"): above = AC[t] > ma
    return 100 * above[liq].mean(), liq, above


def state_of(b): return "rising" if b >= 60 else "falling" if b <= 40 else "choppy"


def fund_like(R, t):
    w = slice(max(0, t - 249), t + 1)
    med = np.nanmedian((R.H[w] - R.L[w]) / R.C[w], axis=0)
    return np.isfinite(med) & (med < 0.004)


def universe(R, t, FUND):
    return liquid(R, t) & ~fund_like(R, t) & ~FUND


def expl_day(R, t):
    r = R.RET[t] * 100; c, h = R.C[t], R.H[t]
    with np.errstate(invalid="ignore"):
        at_hi = np.isfinite(c) & np.isfinite(h) & (np.abs(h - c) <= np.maximum(0.05, 0.0005 * c) + 1e-9)
        uc = at_hi & ((np.abs(r - 20) <= 0.15) | (np.abs(r - 10) <= 0.15))
        return uc | (r >= 10)


def above_ma(R, t, n, min_n):
    W = R.AC[t - n + 1:t + 1]; m = np.nanmean(W, axis=0); ok = (np.isfinite(W).sum(axis=0) >= min_n) & np.isfinite(R.AC[t])
    with np.errstate(invalid="ignore"): return ok & (R.AC[t] > m * (1 + TIE)), ok


def hl(R, t, win=250):
    w = min(win, t)
    ph = np.nanmax(R.AH[t - w:t], axis=0); pl = np.nanmin(R.AL[t - w:t], axis=0)
    ok = (np.isfinite(R.AC[t - w:t]).sum(axis=0) >= 0.8 * w) & np.isfinite(R.AH[t])
    with np.errstate(invalid="ignore"): return ok & (R.AH[t] > ph * (1 + TIE)), ok & (R.AL[t] < pl * (1 - TIE)), w


def retk(R, t, k): return (R.AC[t] / R.AC[t - k] - 1) * 100


def bucket_lab(R, t, U):
    ks = [u for u in range(t, -1, -1) if not R.SK[u]][:20]          # 20 latest non-special sessions, today included (house rule)
    js = np.where(U)[0]; to = dict(zip(js, np.nanmedian(R.TO[np.ix_(sorted(ks), js)], axis=0)))
    order = sorted(js, key=lambda j: (-(to[j] if np.isfinite(to[j]) else -1), R.syms[j]))
    lab = {}
    for i, j in enumerate(order): lab[j] = "large" if i < 100 else "mid" if i < 250 else "small"
    return lab


def market_row(R, t, FUND):
    b, liq, _ = breadth(R, t); U = universe(R, t, FUND); r = R.RET[t] * 100
    a20, d20 = above_ma(R, t, 20, 15); a200, d200 = above_ma(R, t, 200, 150); nh, nl, w = hl(R, t)
    m20, m200 = liq & d20, liq & d200
    lab = bucket_lab(R, t, U); bk = {}
    for name in ("large", "mid", "small"):
        js = np.array([j for j, v in lab.items() if v == name], int); bk[name] = {"stocks": len(js)}
        for k in (1, 5, 20):
            x = retk(R, t, k)[js]; x = x[np.isfinite(x)]; bk[name][k] = round(float(x.mean()), 2) if x.size else None
    with np.errstate(invalid="ignore"):
        return {"date": R.dates[t], "state": state_of(b), "breadth_50d_pct": round(b, 2),
                "above_20d_pct": round(100 * a20[m20].mean(), 2), "above_200d_pct": round(100 * a200[m200].mean(), 2) if m200.sum() >= 100 else None,
                "advancers": int((U & (r > 0)).sum()), "decliners": int((U & (r < 0)).sum()), "unchanged": int((U & (r == 0)).sum()),
                "explosive_days": int((expl_day(R, t) & U & (R.C[t] >= 20)).sum()), "new_52w_highs": int((nh & U).sum()), "new_52w_lows": int((nl & U).sum()),
                "hl_window_sessions": w, "median_move_pct": round(float(np.nanmedian(r[U])), 2), "turnover_all_cr": round(float(np.nansum(R.TO[t])) / 100, 1),
                "turnover_liquid_cr": round(float(np.nansum(R.TO[t][U])) / 100, 1), "liquid_stocks": int(liq.sum()), "universe_stocks": int(U.sum()),
                "large_1d_pct": bk["large"][1], "mid_1d_pct": bk["mid"][1], "small_1d_pct": bk["small"][1], "_buckets": bk}


# ---------------------------------------------------------------- reference: the whole-store fund label (asym_core; not recomputed here)
def fund_label(R):
    sys.path.insert(0, str(ROOT / "web" / "tools"))
    import stalk_core, asym_core
    P = stalk_core.load_panel()
    m = asym_core.fund_symbol_mask(P)
    lab = {s for s, x in zip(P.syms, m) if x}
    return np.array([s in lab for s in R.syms]), lab, P


# ---------------------------------------------------------------- 1. market
def audit_market(R, FUND):
    print("\n== 1. cloud_market", flush=True)
    M = load("cloud_market.json"); tday = M["today"]; t = R.T - 1
    check("last session", R.dates[t] == "2026-11-13" == tday["date"], R.dates[t], tday["date"])
    me = market_row(R, t, FUND)
    for k, tol in (("breadth_50d_pct", 0.005), ("above_20d_pct", 0.005), ("above_200d_pct", 0.005), ("median_move_pct", 0.005), ("turnover_all_cr", 0.05)):
        check(f"13 Nov {k}", close(me[k], tday[k], tol), me[k], tday[k], tol)
    for k in ("state", "advancers", "decliners", "unchanged", "explosive_days", "new_52w_highs", "new_52w_lows", "liquid_stocks", "universe_stocks"):
        check(f"13 Nov {k}", me[k] == tday[k], me[k], tday[k])
    for b in ("large", "mid", "small"):
        mine = [me["_buckets"][b]["stocks"]] + [me["_buckets"][b][k] for k in (1, 5, 20)]
        th = [tday["turnover_buckets"][b][x] for x in ("stocks", "ret_1d_pct", "ret_5d_pct", "ret_20d_pct")]
        check(f"13 Nov bucket {b} (stocks, 1/5/20)", mine[0] == th[0] and all(close(a, c, 0.005) for a, c in zip(mine[1:], th[1:])), mine, th, 0.005)
    # raw turnover of every EQ/BE line in the file, not only the rows the panel keeps
    tot = 0.0; n_eqbe = 0
    for sym, ser, f in read_file(R.paths[R.dates[t]]):
        if ser in ("EQ", "BE") and f and f["turn"]: tot += f["turn"]; n_eqbe += 1
    info(f"turnover of every EQ/BE line in the 13 Nov file: Rs {tot / 100:,.1f} Cr over {n_eqbe} lines (payload counts the panel's rows: rights entitlements and rows without a price are left out)")
    # breadth both ways (CCAVENUE)
    b_new, liq_n, ab_n = breadth(R, t); ACo = old_chain(R); b_old, liq_o, ab_o = breadth(R, t, ACo)
    diff = [R.syms[j] for j in np.where(liq_n & (ab_n != ab_o))[0]]
    prd = load("poly_read.json"); pr = prd["market"]["breadth_pct_above_50d_average"]; pl = prd["_meta"].get("price_loader")
    want = b_new if pl == "panel_fixed" else b_old
    check(f"breadth = poly_read.json's (its loader: {pl or 'stalk_core, old chain'})", close(round(want, 2), pr, 0.005), f"{round(want, 2)} (fixed chain {round(b_new, 2)}, old chain {round(b_old, 2)})", pr, 0.005)
    check("stocks whose above-50 flag differs between the chains", diff == ["CCAVENUE"] and liq_n.sum() == liq_o.sum(), diff, "['CCAVENUE'] (field guide)")
    if "CCAVENUE" in R.idx:
        j = R.idx["CCAVENUE"]; miss = [R.dates[u] for u in range(t - 49, t + 1) if not np.isfinite(R.C[u, j])]
        ma_n = np.nanmean(R.AC[t - 49:t + 1, j]); ma_o = np.nanmean(ACo[t - 49:t + 1, j])
        info(f"CCAVENUE close {R.C[t, j]}, 50-session average {ma_n:.2f} (fixed chain) vs {ma_o:.2f} (old chain); sessions without a print in the window: {miss}")
    # history, every session
    H = M["history"]; hd = H["date"]; bad = []; fields = [f for f in M["history_fields"] if f != "date"]
    t0 = R.dates.index(hd[0])
    check("history spans the last 250 sessions without a gap", hd == R.dates[t0:t + 1] and len(hd) == 250, f"{len(R.dates[t0:t + 1])} sessions {R.dates[t0]}..{R.dates[t]}", f"{len(hd)} {hd[0]}..{hd[-1]}")
    rows = {}
    for i, d in enumerate(hd):
        u = R.dates.index(d); me_u = market_row(R, u, FUND); rows[u] = me_u
        for f in fields:
            a, b = me_u[f], H[f][i]
            ok = close(a, b, 0.051 if f.startswith("turnover") else 0.0051) if isinstance(b, float) or isinstance(a, float) else a == b
            if not ok and f == "breadth_50d_pct":
                # score_day's strict close > average: a close equal to its average (flat price) is counted either way by float noise
                _, liq_u, _ = breadth(R, u); ma = np.nanmean(R.AC[u - 49:u + 1], axis=0)
                ties = int((liq_u & (np.abs(R.AC[u] / ma - 1) <= 1e-9)).sum()); n = int(liq_u.sum())
                if abs(round(a * n / 100) - round(b * n / 100)) <= ties:
                    info(f"{d} breadth {a} vs {b}: {ties} flat-price tie(s) among {n} liquid stocks (close = 50-session average to 1e-9): explained"); ok = True
            if not ok: bad.append((d, f, a, b))
    check("history: every field of all 250 sessions", not bad, f"{len(bad)} differences" + (f" first {bad[:6]}" if bad else ""), "250 x 19 values", "0.005; turnover 0.05 Cr")
    # state history and runs from the first scorable session
    states = []
    for u in range(62, t + 1):
        b_u, liq_u, _ = breadth(R, u)
        states.append(state_of(b_u) if liq_u.sum() >= 100 else None)
    runs = []
    for s in states:
        if runs and runs[-1][0] == s: runs[-1][1] += 1
        else: runs.append([s, 1])
    check("first scorable session", R.dates[62] == tday["run"]["counted_from"], R.dates[62], tday["run"]["counted_from"])
    check("current run", runs[-1] == [tday["run"]["state"], tday["run"]["sessions"]], runs[-1], [tday["run"]["state"], tday["run"]["sessions"]])
    check("previous six runs", [list(x) for x in runs[:-1][-6:]] == [[r["state"], r["sessions"]] for r in tday["previous_runs"]], runs[:-1][-6:], [[r["state"], r["sessions"]] for r in tday["previous_runs"]])
    info(f"{len(runs)} runs since {R.dates[62]}; state counts {dict((s, states.count(s)) for s in set(states))}")
    for k, tk in ((5, "breadth_change_5_sessions_pts"), (20, "breadth_change_20_sessions_pts")):
        v = round(breadth(R, t)[0] - breadth(R, t - k)[0], 2)
        check(f"breadth change over {k} sessions", close(v, tday[tk], 0.0051), v, tday[tk], 0.005)
    # 52-week honesty: sessions with under 250 earlier sessions
    short = [(d, H["hl_window_sessions"][i]) for i, d in enumerate(hd) if H["hl_window_sessions"][i] < 250]
    info(f"history rows whose high/low window is under 250 sessions: {len(short)} ({short[0] if short else '-'} .. {short[-1] if short else '-'}); "
         f"first session with 250 earlier sessions: {R.dates[250]}")
    d_hl = M["_meta"]["definitions"]
    info("definition new_52w_highs / new_52w_lows: " + d_hl.get("new_52w_highs / new_52w_lows", "")[:200])
    info("definition hl_window_sessions: " + d_hl.get("hl_window_sessions", ""))
    return rows


# ---------------------------------------------------------------- 2. movers
def special_mask(dates):
    cal = json.loads((DATA / "special_sessions.json").read_text(encoding="utf-8"))
    ex = {e["date"] for e in cal["sessions"] if e.get("volume_excluded", True)}
    return np.array([d in ex for d in dates])


def norm_prior(R, A, t, n=20, skip=True):
    """median of the n sessions before t; skip=True (house rule): the n latest NON-special sessions; skip=False: plain t-n..t-1"""
    if skip is True: skip = R.SK
    if skip is False or skip is None: return np.nanmedian(A[t - n:t], axis=0)
    ks = [u for u in range(t - 1, -1, -1) if not skip[u]][:n]
    return np.nanmedian(A[sorted(ks)], axis=0)


def movers_lists(R, t, U, FUND, skip=True):
    r = R.RET[t] * 100
    rng = (R.AH / R.AL - 1) * 100; adr = np.nanmean(rng[t - 19:t + 1], axis=0)
    prev = R.C[t] / (1 + R.RET[t])
    with np.errstate(all="ignore"):
        v = {"ret_pct": r, "normal_days": r / adr, "normal_day_pct": adr, "vol_x": R.V[t] / norm_prior(R, R.V, t, skip=skip),
             "deliv_x": R.DQ[t] / norm_prior(R, R.DQ, t, skip=skip), "trades_x": R.NT[t] / norm_prior(R, R.NT, t, skip=skip),
             "ticket_x": R.TK[t] / norm_prior(R, R.TK, t, skip=skip), "gap_pct": (R.O[t] / prev - 1) * 100,
             "deliv_pct": 100 * R.DQ[t] / R.V[t], "deliv_pct_norm": norm_prior(R, 100 * R.DQ / R.V, t, skip=skip), "close": R.C[t], "ticket_rs": R.TK[t],
             "turnover_cr": R.TO[t] / 100}
        nh, nl, _ = hl(R, t); ex = expl_day(R, t) & (R.C[t] >= 20)
        spec = {"gainers": ("ret_pct", r > 0, True), "losers": ("ret_pct", r < 0, False), "gainers_normal_days": ("normal_days", r > 0, True),
                "losers_normal_days": ("normal_days", r < 0, False), "explosive": ("ret_pct", ex, True), "volume": ("vol_x", v["vol_x"] >= 2, True),
                "delivery": ("deliv_x", (v["deliv_x"] >= 2) & (r > 0), True), "trades": ("trades_x", v["trades_x"] >= 2, True),
                "ticket": ("ticket_x", v["ticket_x"] >= 1.5, True), "gap_up": ("gap_pct", v["gap_pct"] >= 3, True), "gap_down": ("gap_pct", v["gap_pct"] <= -3, False),
                "new_52w_highs": ("ret_pct", nh, True), "new_52w_lows": ("ret_pct", nl, False)}
    out = {}
    for name, (key, mask, desc) in spec.items():
        js = [j for j in np.where(U & mask)[0] if np.isfinite(v[key][j])]
        js.sort(key=lambda j: ((-v[key][j]) if desc else v[key][j], R.syms[j]))
        out[name] = [R.syms[j] for j in js]
    return out, v


def audit_movers(R, FUND):
    print("\n== 2. cloud_movers", flush=True)
    M = load("cloud_movers.json"); t = R.T - 1; U = universe(R, t, FUND)
    mine, v = movers_lists(R, t, U, FUND)
    for name, L in M["lists"].items():
        check(f"list {name}: count and the {L['shown']} names in order", len(mine[name]) == L["count"] and mine[name][:40] == L["names"],
              f"{len(mine[name])} {mine[name][:4]}", f"{L['count']} {L['names'][:4]}")
    check("explosive names", sorted(mine["explosive"]) == ["KENNAMET", "MSTCLTD", "POWERINDIA"], mine["explosive"], M["lists"]["explosive"]["names"])
    # per-stock values of every named stock
    bad = []
    for s, row in M["stocks"].items():
        j = R.idx[s]
        for k, tol in (("close", 0.006), ("ret_pct", 0.006), ("normal_days", 0.006), ("vol_x", 0.006), ("deliv_x", 0.006), ("trades_x", 0.006), ("ticket_x", 0.006),
                       ("gap_pct", 0.006), ("deliv_pct", 0.06), ("deliv_pct_norm", 0.06), ("turnover_cr", 0.006)):
            a = v[k][j]; a = round(float(a), 2) if np.isfinite(a) else None
            if not close(a, row[k], tol): bad.append((s, k, a, row[k]))
    check(f"values of all {len(M['stocks'])} named stocks (11 fields)", not bad, f"{len(bad)} differences {bad[:5]}", "", "0.005; delivery % 0.05")
    # the Muhurat session: house rule = prices count, volume normals skip it
    skip = special_mask(R.dates)
    sp = [R.dates[u] for u in range(t - 20, t) if skip[u]]
    info(f"special sessions inside the 20 sessions before 13 Nov: {sp} (design/data/special_sessions.json, volume_excluded true)")
    j0 = np.where(U)[0]
    if sp:
        u = R.dates.index(sp[0])
        info(f"8 Nov universe median volume / median of the 20 before: {np.nanmedian(R.V[u, j0] / np.nanmedian(R.V[u - 20:u, j0], axis=0)):.2f}")
    mine2, v2 = movers_lists(R, t, U, FUND, skip=False)
    for name in ("volume", "delivery", "trades", "ticket"):
        info(f"list {name}: {len(mine[name])} with special sessions skipped (house rule, compared above) vs {len(mine2[name])} if 8 Nov were kept in the norm")
    check("payload names its special-session rule in _meta", bool((M["_meta"].get("special_sessions") or {}).get("rule")), (M["_meta"].get("special_sessions") or {}).get("rule", "")[:80], "")
    nd_words = M["_meta"]["definitions"]
    info("vol_x definition: " + nd_words["vol_x"] + " | special sessions named anywhere in _meta: " + str("special" in json.dumps(M["_meta"]).lower() or "muhurat" in json.dumps(M["_meta"]).lower()))
    # playbook / tier from poly_read.json
    pr = load("poly_read.json"); ps = pr["_meta"]["session"]; prow = {r["sym"]: r for r in pr["rows"]}
    check("poly_read session carried in _meta", M["_meta"].get("poly_read_session") == ps, ps, M["_meta"].get("poly_read_session"))
    bad = []
    for s, row in M["stocks"].items():
        p = prow.get(s)
        want = (p["playbook"]["id"], p["playbook"]["name"]) if p else (None, None)
        if (row.get("playbook"), row.get("playbook_name")) != want or "poly_tier" in row: bad.append((s, want, row.get("playbook")))
    nin = [s for s in M["stocks"] if s not in prow]
    check("playbook / playbook_name equal poly_read.json's row, null for names not in it, no tier field", not bad, f"{len(bad)} mismatches; {len(nin)} names not in poly_read", "")
    return mine


# ---------------------------------------------------------------- 3. groups
def taxonomy():
    ts = load("today_slice.json"); tax = {}
    for r in ts["rows"]: tax[r["s"]] = (r.get("sector"), r.get("ind"), r.get("sub"))
    cfg = json.loads((ROOT / "config" / "super_themes.json").read_text(encoding="utf-8")); th = {}
    for x in cfg["themes"]:
        mem = set()
        for s, (sec, ind, sub) in tax.items():
            if sub in set(x.get("subs") or []) or ind in set(x.get("inds") or []): mem.add(s)
        mem |= set(x.get("symbols") or []); mem -= set(x.get("exclude_symbols") or [])
        th[x["name"]] = mem
    lv = {"sector": {}, "industry": {}, "sub_industry": {}}
    for s, (sec, ind, sub) in tax.items():
        for k, g in (("sector", sec), ("industry", ind), ("sub_industry", sub)):
            if g: lv[k].setdefault(g, set()).add(s)
    lv["theme"] = th
    return lv, ts.get("session")


def group_rank(R, u, FUND, G):
    U = universe(R, u, FUND); r20 = retk(R, u, 20); vals = {}
    for g, mem in G.items():
        js = [R.idx[s] for s in mem if s in R.idx]
        x = [r20[j] for j in js if U[j] and np.isfinite(r20[j])]
        if len(x) >= 4: vals[g] = float(np.mean(x))
    return {g: i + 1 for i, g in enumerate(sorted(vals, key=lambda g: (-vals[g], g)))}


def audit_groups(R, FUND, rng):
    print("\n== 3. cloud_groups", flush=True)
    M = load("cloud_groups.json"); t = R.T - 1; U = universe(R, t, FUND); lv, tdate = taxonomy()
    a50, _ = above_ma(R, t, 50, 1)
    ex5 = np.zeros(R.N, bool)
    for u in range(t - 4, t + 1): ex5 |= expl_day(R, u)
    hi20 = np.isfinite(R.AH[t]) & (R.AH[t] >= np.nanmax(R.AH[t - 19:t + 1], axis=0) * (1 - TIE))
    counts = {}
    for L, G in lv.items():
        rows = {g: [R.idx[s] for s in mem if s in R.idx and U[R.idx[s]]] for g, mem in G.items()}
        rows = {g: m for g, m in rows.items() if len(m) >= 4}; counts[L] = len(rows)
    want = {"sector": 11, "industry": 46, "sub_industry": 80, "theme": 11}
    check("groups with 4+ liquid members per level", counts == want and all(M["levels"][k]["groups"] == want[k] for k in want), counts, {k: M["levels"][k]["groups"] for k in want})
    picks = []
    for L in ("sector", "industry", "sub_industry", "theme"):
        names = [r["name"] for r in M["levels"][L]["rows"]]; picks += [(L, n) for n in rng.sample(names, 3)]
    ranks = {L: {u: group_rank(R, u, FUND, lv[L]) for u in (t, t - 5, t - 20)} for L in lv}
    for L in lv:
        top = [g for g in sorted(ranks[L][t], key=lambda g: ranks[L][t][g])][:15]
        check(f"{L} top 15 order", top == M["levels"][L]["top"], top[:3], M["levels"][L]["top"][:3])
    for L, g in picks:
        row = next(r for r in M["levels"][L]["rows"] if r["name"] == g)
        allm = [R.idx[s] for s in lv[L][g] if s in R.idx]; m = [j for j in allm if U[j]]
        me = {"members_total": sum(1 for j in allm if R.first[j] <= t), "members_liquid": len(m)}
        for k in (1, 5, 20, 60):
            x = [retk(R, t, k)[j] for j in m if np.isfinite(retk(R, t, k)[j])]; me[f"ret_{k}d_pct"] = round(float(np.mean(x)), 2) if len(x) >= 4 else None
        me["above_50d_pct"] = round(100 * float(np.mean([a50[j] for j in m])), 1)
        me["explosive_last_5"] = int(sum(ex5[j] for j in m)); me["at_20d_high_today"] = int(sum(hi20[j] for j in m))
        me["rank"] = ranks[L][t].get(g); me["rank_5_sessions_ago"] = ranks[L][t - 5].get(g); me["rank_20_sessions_ago"] = ranks[L][t - 20].get(g)
        me["rank_change_5"] = me["rank_5_sessions_ago"] - me["rank"] if me["rank_5_sessions_ago"] and me["rank"] else None
        me["rank_change_20"] = me["rank_20_sessions_ago"] - me["rank"] if me["rank_20_sessions_ago"] and me["rank"] else None
        me["liquid_symbols"] = sorted(R.syms[j] for j in m)
        bad = [(k, me[k], row[k]) for k in me if not (close(me[k], row[k], 0.051 if k == "above_50d_pct" else 0.0051) if isinstance(row[k], float) else me[k] == row[k])]
        check(f"{L} '{g}' all 14 fields", not bad, bad or f"rank {me['rank']} ret20 {me['ret_20d_pct']} total {me['members_total']}", f"rank {row['rank']} ret20 {row['ret_20d_pct']}", "0.005")
    mb = M["_meta"]["membership"]
    check("taxonomy date = today_slice.json session", mb["taxonomy_date"] == tdate == "2026-11-08", tdate, mb["taxonomy_date"])
    face = {L: [k for k in M["levels"][L] if "date" in k or "taxonomy" in k] for L in M["levels"]}
    check("taxonomy date on the face a screen reads (levels.<level>)", all(face.values()), face, "only in _meta.membership" if not all(face.values()) else "")
    # members listed by the session: the latest session cannot show it, so count at a session 120 back
    u = t - 120; late = []
    for L, G in lv.items():
        for g, mem in G.items():
            js = [R.idx[s] for s in mem if s in R.idx]
            late += [R.syms[j] for j in js if R.first[j] > u]
    info(f"members first printing after {R.dates[u]}: {len(set(late))} symbols; members_total at that session counts only first print <= session (checked in the look-ahead runs)")


# ---------------------------------------------------------------- 4. buyers
def buyer_arrays(R):
    T, N = R.T, R.N
    lDQ = np.log(np.where(R.DQ > 0, R.DQ, np.nan)); Z = np.full((T, N), np.nan)
    for u in range(20, T): Z[u] = (lDQ[u] - np.nanmean(lDQ[u - 20:u], axis=0)) / np.nanstd(lDQ[u - 20:u], axis=0)
    with np.errstate(invalid="ignore"): heavy = (Z > 1) & (R.RET > 0)
    return Z, heavy


def buyer_flags(R, t, Z, heavy):
    with np.errstate(invalid="ignore"):
        acc = heavy[t - 9:t + 1].sum(axis=0) >= 3
        ok = np.isfinite(R.DQ) & np.isfinite(R.V) & (R.V > 0); dq = np.where(ok, R.DQ, 0.0); vv = np.where(ok, R.V, 0.0)
        s20 = dq[t - 19:t + 1].sum(axis=0) / vv[t - 19:t + 1].sum(axis=0); s60 = dq[t - 79:t - 19].sum(axis=0) / vv[t - 79:t - 19].sum(axis=0)
        ds = np.isfinite(s20) & np.isfinite(s60) & (s20 - s60 >= 0.05 - 1e-12)
        tk = np.nanmedian(R.TK[t - 4:t + 1], axis=0) / np.nanmedian(R.TK[t - 59:t - 4], axis=0); tkb = np.isfinite(tk) & (tk >= 1.25)
        dv = np.where(R.RET[t - 10:t] < 0, R.V[t - 10:t], np.nan); mx = np.nanmax(np.where(np.isfinite(dv), dv, -1), axis=0)
        pocket = (R.RET[t] > 0) & (R.V[t] > mx) & (mx > 0)
    score = acc.astype(int) + ds + tkb
    return {"heavy_delivery_up_day": heavy[t], "pocket_pivot": pocket, "rising_ticket": tkb, "delivery_cluster_10": acc, "delivery_share_rising": ds,
            "tape_presence_2of3": score >= 2}, score, tk


def plain_stock(R, sym, t):
    """one stock's signs on t by plain loops over its own raw values (no numpy windows)"""
    j = R.idx[sym]; dates = R.dates
    def val(A, u): x = A[u, j]; return None if not np.isfinite(x) else float(x)
    def lz(u):
        d = val(R.DQ, u); return None if d is None or d <= 0 else float(np.log(d))
    def z(u):
        xs = [lz(k) for k in range(u - 20, u) if lz(k) is not None]
        if lz(u) is None or not xs: return None
        m = sum(xs) / len(xs); sd = (sum((x - m) ** 2 for x in xs) / len(xs)) ** 0.5
        return (lz(u) - m) / sd if sd > 0 else None
    def ret(u): return val(R.RET, u)
    def hv(u):
        zz = z(u); r = ret(u); return zz is not None and r is not None and zz > 1 and r > 0
    def med(xs):
        xs = sorted(xs); n = len(xs)
        return None if not n else (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2)
    out = {"heavy_delivery_up_day": hv(t), "delivery_cluster_10": sum(hv(u) for u in range(t - 9, t + 1)) >= 3}
    def share(a, b):
        dq = vv = 0.0
        for u in range(a, b + 1):
            d, v = val(R.DQ, u), val(R.V, u)
            if d is not None and v is not None and v > 0: dq += d; vv += v
        return dq / vv if vv > 0 else None
    s20, s60 = share(t - 19, t), share(t - 79, t - 20)
    out["delivery_share_rising"] = s20 is not None and s60 is not None and s20 - s60 >= 0.05 - 1e-12
    tk = lambda u: val(R.TK, u)
    a = med([tk(u) for u in range(t - 4, t + 1) if tk(u) is not None]); b = med([tk(u) for u in range(t - 59, t - 4) if tk(u) is not None])
    out["rising_ticket"] = a is not None and b is not None and a / b >= 1.25
    downs = [val(R.V, u) for u in range(t - 10, t) if ret(u) is not None and ret(u) < 0 and val(R.V, u) is not None]
    mx = max(downs) if downs else -1
    out["pocket_pivot"] = ret(t) is not None and ret(t) > 0 and val(R.V, t) is not None and val(R.V, t) > mx and mx > 0
    out["tape_presence_2of3"] = out["delivery_cluster_10"] + out["delivery_share_rising"] + out["rising_ticket"] >= 2
    return out


def audit_buyers(R, FUND, rng, P_ref):
    print("\n== 4. cloud_buyers", flush=True)
    M = load("cloud_buyers.json"); t = R.T - 1; U = universe(R, t, FUND); Z, heavy = buyer_arrays(R)
    fl, score, tk = buyer_flags(R, t, Z, heavy)
    anyf = np.zeros(R.N, bool)
    for k in fl: anyf |= fl[k]
    check("stocks with at least one footprint", int((anyf & U).sum()) == len(M["rows"]) == 551, int((anyf & U).sum()), len(M["rows"]))
    for k in fl:
        check(f"count {k}", int((fl[k] & U).sum()) == M["counts"][k], int((fl[k] & U).sum()), M["counts"][k])
    rows = {r["sym"]: r for r in M["rows"]}
    sigs = list(fl)
    mine_rows = sorted([R.syms[j] for j in np.where(anyf & U)[0]], key=lambda s: (-sum(bool(fl[k][R.idx[s]]) for k in sigs), -int(heavy[t - 19:t + 1, R.idx[s]].sum()), s))
    check("row order (most signs, then 20-session heavy-delivery count, then symbol)", mine_rows == [r["sym"] for r in M["rows"]], mine_rows[:4], [r["sym"] for r in M["rows"]][:4])
    # 20 random stocks: plain loops, the payload row, and combo_core's own functions
    sys.path.insert(0, str(ROOT / "web" / "tools"))
    import explosion_core as X, combo_core as CC
    from chain_fix_rerun import fix_chain
    Pf = fix_chain(P_ref); ev = X.events(Pf); Xc = X.precompute(Pf, ev); cdq, cv = CC.deliv_share_cum(Pf.DQ, Pf.V)
    acc_c, ds_c, tk_c, sc_c = CC.pp_parts(Pf.T - 1, Xc.cacc, cdq, cv, Xc.TK); pidx = {s: j for j, s in enumerate(Pf.syms)}
    sample = rng.sample([R.syms[j] for j in np.where(U)[0]], 20); bad = []
    for s in sample:
        pl = plain_stock(R, s, t); on_pl = [k for k in sigs if pl[k]]
        on_pay = rows[s]["signs"] if s in rows else []
        jp = pidx[s]; core = {"delivery_cluster_10": bool(acc_c[jp]), "delivery_share_rising": bool(ds_c[jp]), "rising_ticket": bool(tk_c[jp]), "tape_presence_2of3": bool(sc_c[jp] >= 2),
                              "heavy_delivery_up_day": bool((Xc.Z[-1, jp] > 1) & (Pf.RET[-1, jp] > 0))}
        on_core = [k for k in sigs if k in core and core[k]]
        if on_pl != on_pay or [k for k in on_pl if k != "pocket_pivot"] != on_core: bad.append((s, on_pl, on_pay, on_core))
    check("20 random liquid stocks: plain-loop signs = payload signs = combo_core / explosion_core flags", not bad, bad[:3] or f"{sum(1 for s in sample if s in rows)} of 20 carry a sign", sample[:5])
    info("note: deliv_z and the 20/55/60-session windows keep the 8 Nov Muhurat session (frozen explosion_core / combo_core definitions)")
    ps = load("poly_read.json")["_meta"]["session"]
    check("poly_read session in _meta", M["_meta"].get("poly_read_session") == ps, ps, M["_meta"].get("poly_read_session"))
    prow = {r["sym"]: r["playbook"]["id"] for r in load("poly_read.json")["rows"]}
    bad = [r["sym"] for r in M["rows"] if r.get("playbook") != prow.get(r["sym"]) or "poly_tier" in r]
    check("buyers playbook = poly_read.json row (null when absent), no tier field", not bad, bad[:5] or "all equal", "")


# ---------------------------------------------------------------- 5. listings
def audit_listings(R, FUND, rng):
    print("\n== 5. cloud_listings", flush=True)
    M = load("cloud_listings.json"); t = R.T - 1; lo = max(1, t - 249); fl = fund_like(R, t)
    mine = sorted([j for j in range(R.N) if lo <= R.first[j] <= t and not FUND[j] and not fl[j]], key=lambda j: (R.dates[R.first[j]], R.syms[j]), reverse=True)
    check("rows first seen in the last 250 sessions (funds out)", [R.syms[j] for j in mine] == [r["sym"] for r in M["rows"]] and len(mine) == 556, len(mine), M["count"])
    check("window start", R.dates[lo] == M["_meta"]["window_from"], R.dates[lo], M["_meta"]["window_from"])
    rows = {r["sym"]: r for r in M["rows"]}
    flagged = [r for r in M["rows"] if r["listing_flags"]]
    check("rows with a listing flag", len(flagged) == 99, len(flagged), 99)
    # 25 random: first-seen by scanning the raw files one by one
    sample = rng.sample(list(rows), 25); bad = []
    for s in sample:
        fs = None
        for d in R.dates:
            for sym, ser, f in read_file(R.paths[d]):
                if sym == s and ser in ("EQ", "BE") and f and None not in (f["o"], f["h"], f["l"], f["c"], f["prev"]) and f["c"] > 0 and f["prev"] > 0:
                    fs = d; break
            if fs: break
        if fs != rows[s]["first_seen"]: bad.append((s, fs, rows[s]["first_seen"]))
    check("25 random names: first EQ/BE print found by scanning the raw files in date order", not bad, bad or "all 25 equal", sample[:5])
    # flags on 10 names, evidence from raw rows
    ipo = {it["s"]: float(it["issue"]) for it in (load("ipo.json").get("items") or []) if it.get("issue")}
    lastp = {}
    for j in range(R.N):
        f = np.where(np.isfinite(R.C[:t + 1, j]))[0]
        if f.size: lastp[j] = f[-1]
    picks = rng.sample(flagged, 6) + rng.sample([r for r in M["rows"] if not r["listing_flags"]], 4); bad = []
    for r in picks:
        s = r["sym"]; j = R.idx[s]; f0 = R.first[j]; d0 = R.dates[f0]
        raw0 = [f for sym, ser, f in read_file(R.paths[d0]) if sym == s and ser in ("EQ", "BE")][-1]
        prevf, o0 = raw0["prev"], raw0["o"]; mf = []
        before = R.first_any_ser.get(s)
        if before: mf.append("series")
        cand = [R.syms[k] for k, lp in lastp.items() if lp == f0 - 1 and k != j and abs(R.C[f0 - 1, k] / prevf - 1) <= 0.005]
        if cand: mf.append("symbol")
        if o0 and abs(o0 / prevf - 1) > 0.5: mf.append("open")
        if s in ipo and abs(prevf / ipo[s] - 1) > 0.001: mf.append("issue")
        pay = [("series" if x.startswith("traded in another") else "symbol" if "symbol change" in x else "open" if x.startswith("opened") else "issue") for x in r["listing_flags"]]
        info(f"{s}: first {d0} prev field {prevf} open {o0}; series before {sorted(before) if before else '-'}; candidates {cand[:3]}; ipo.json issue {ipo.get(s)} -> mine {mf} payload {pay}")
        if mf != pay: bad.append((s, mf, pay))
    check("10 names: listing flags re-derived from raw rows", not bad, bad or "all 10 equal", "")
    txt = json.dumps(M)
    hits = sorted(set(m.group(0) for m in re.finditer(r"[^\"]{0,50}\bIPOs?\b[^\"]{0,50}", txt)))
    info("every 'IPO' in cloud_listings.json: " + " || ".join(hits))
    ok = all(("Not a list of IPOs" in h or "ipo.json" in h or "IPO table" in h or "IPO identity" in h or "for an IPO" in h) for h in hits)
    check("the word IPO only in negations / file names / the field meaning", ok, len(hits), "")
    ps = load("poly_read.json")["_meta"]["session"]
    check("listings poly_read session in _meta", M["_meta"].get("poly_read_session") == ps, ps, M["_meta"].get("poly_read_session"))
    check("what_this_is_not says 'first seen in these files'", "first seen in these files" in M["_meta"]["what_this_is_not"], M["_meta"]["what_this_is_not"][:90], "")


# ---------------------------------------------------------------- 6. data dates
def own_last_date(path, field):
    best = None
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line: continue
            try: r = json.loads(line)
            except ValueError: continue
            v = r.get(field)
            m = re.search(r"20\d\d-\d\d-\d\d", str(v)) if v else None
            if m and (best is None or m.group(0) > best): best = m.group(0)
    return best


def audit_dates(R, rng):
    print("\n== 6. data_dates", flush=True)
    D = load("data_dates.json")
    check("prices", D["prices"] == R.dates[-1] == "2026-11-13", R.dates[-1], D["prices"])
    fd = load("findings.json")["_meta"]["sessions"]; st = max(str(v) for v in fd.values())
    check("studies (newest findings.json _meta.sessions)", st == D["studies"] == "2026-11-14", st, D["studies"])
    fr = load("freshness.json").get("expected")
    check("nightly (freshness.json expected)", fr == D["nightly"] == "2026-11-08", fr, D["nightly"])
    for key, feed, field, want in (("index_feed", "index_history", "date", "2026-11-08"), ("results", "ep_earnings_merged", "filing_day", "2026-11-07"),
                                   ("deals", "deals", "date", "2026-11-08"), ("insider", "insider", "filed_date", "2026-11-07"), ("shareholding", "shareholding", "filed_date", "2026-10-26")):
        mine = own_last_date(FEEDS / f"{feed}.jsonl", field)
        th = D["index_feed"] if key == "index_feed" else D["filings"][feed]
        check(f"{key} ({feed}.jsonl {field})", mine == th == want, mine, th)
    names = sorted(k for k in D["files"] if not k.startswith("cloud_") and k != "data_dates.json" and D["files"][k]); bad = []
    for n in rng.sample(names, 20):
        p = PUB / n.rstrip("/"); fld = D["files_field"][n]; got = None
        if p.is_dir():
            if fld == "_index.json session": got = json.loads((p / "_index.json").read_text())["session"][:10]
            elif fld == "newest date in a file name": got = max(m.group(0) for m in (re.search(r"20\d\d-\d\d-\d\d", f.name) for f in p.iterdir()) if m)
            else: got = "(folder by contents: " + fld + ")"
        else:
            d = json.loads(p.read_text(encoding="utf-8"))
            if fld == "_meta.sessions (newest)": got = max(str(v) for v in d["_meta"]["sessions"].values())
            else:
                x = d
                for k in fld.split("."): x = x.get(k) if isinstance(x, dict) else None
                m = re.search(r"20\d\d-\d\d-\d\d", str(x)) if x else None; got = m.group(0) if m else None
        info(f"{n}: {fld} -> {got} (payload {D['files'][n]})")
        if got != D["files"][n] and not str(got).startswith("(folder"): bad.append((n, got, D["files"][n]))
    check("20 random per-file dates re-read from the field named", not bad, bad or "all equal", "")


# ---------------------------------------------------------------- 8. words, meta, size
BANNED = re.compile(r"\b(edge|proven|make[s]? money|made money|beats? (a )?random|verdict|significan\w*|alpha|winning|lift|evidence)\b", re.I)


def audit_words():
    print("\n== 8. words / _meta / size", flush=True)
    for n in ("cloud_market.json", "cloud_movers.json", "cloud_groups.json", "cloud_buyers.json", "cloud_listings.json", "data_dates.json"):
        txt = (PUB / n).read_text(encoding="utf-8"); d = json.loads(txt); hits = {}
        def walk(x, path):
            if isinstance(x, dict):
                for k, v in x.items():
                    if (n == "data_dates.json" and path[:1] in (["files"], ["files_field"])): continue
                    m = BANNED.search(k)
                    if m and k != "what_this_is_not": hits.setdefault("key " + k, set()).add(m.group(0))
                    if k == "what_this_is_not": continue
                    walk(v, path + [k])
            elif isinstance(x, list):
                for v in x: walk(v, path)
            elif isinstance(x, str):
                m = BANNED.search(x)
                if m: hits.setdefault(path[-1] if path else "", set()).add(m.group(0))
        walk(d, [])
        check(f"{n}: no evidence / edge words in any value (what_this_is_not and file names excepted)", not hits, {k: sorted(v) for k, v in hits.items()} or "none", "")
        w = (d.get("_meta") or {}).get("what_this_is_not")
        check(f"{n}: _meta.what_this_is_not present", bool(w), (w or "")[:70], "")
        check(f"{n}: size under 1.5 MB", len(txt.encode()) < 1.5e6, f"{len(txt.encode()) / 1e6:.3f} MB", "")


# ---------------------------------------------------------------- 7. look-ahead (builder re-run on cut stores, and this file's recompute)
def audit_lookahead(R, FUND):
    print("\n== 7. no look-ahead", flush=True)
    sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(ROOT / "tools" / "research"))
    import build_cloud_daily as BCD
    P = BCD.load_panel_chainfix(); c = BCD.context(P); full_fund = {s: bool(m) for s, m in zip(P.syms, c.fund)}
    for d in ("2026-10-14", "2026-07-30", "2026-02-11"):
        tk = P.dates.index(d) if d in P.dates else None
        if tk is None:
            info(f"{d} not a session"); continue
        full = {"m": BCD.build_market(c, tk), "mv": BCD.build_movers(c, tk, {}), "g": BCD.build_groups(c, tk), "b": BCD.build_buyers(c, tk, {}), "l": BCD.build_listings(c, tk, {})}
        os.environ["STALK_UNTIL"] = d
        try: Pc = BCD.load_panel_chainfix()
        finally: os.environ.pop("STALK_UNTIL", None)
        fund_cut = BCD.A.fund_symbol_mask(Pc).copy()
        diff_f = sorted(s for s, m in zip(Pc.syms, fund_cut) if bool(m) != full_fund.get(s, False))
        Pc._FUNDSYM = np.array([full_fund.get(s, False) for s in Pc.syms])
        cc = BCD.context(Pc); tc = Pc.T - 1
        cut = {"m": BCD.build_market(cc, tc), "mv": BCD.build_movers(cc, tc, {}), "g": BCD.build_groups(cc, tc), "b": BCD.build_buyers(cc, tc, {}), "l": BCD.build_listings(cc, tc, {})}
        bad = {}
        for k in full:
            a, b = json.loads(json.dumps(full[k], default=str)), json.loads(json.dumps(cut[k], default=str))
            a.pop("_meta"); b.pop("_meta")
            if k == "m":
                a.pop("history"); b.pop("history")
            if a != b:
                bad[k] = [x for x in a if a.get(x) != b.get(x)]
        check(f"cut at {d}: builder payloads on the cut store = full store at that session (fund label carried)", not bad, bad or "equal", "")
        info(f"   fund label computed on the cut store differs on {len(diff_f)} symbols {diff_f[:6]} (the stated whole-store exception)")
        # this file's own recompute at that session, on raw files cut at d
        Rc = load_raw(upto=d); Fc = np.array([full_fund.get(s, False) for s in Rc.syms]); u = Rc.T - 1
        me = market_row(Rc, u, Fc); th = cut["m"]["today"]
        keys = ("state", "breadth_50d_pct", "advancers", "decliners", "explosive_days", "new_52w_highs", "new_52w_lows", "median_move_pct", "universe_stocks")
        bad = [(k, me[k], th[k]) for k in keys if not (close(me[k], th[k], 0.0051) if isinstance(th[k], float) else me[k] == th[k])]
        check(f"cut at {d}: own raw recompute = builder's today block", not bad, bad or {k: me[k] for k in keys[:3]}, {k: th[k] for k in keys[:3]})
        Uc = universe(Rc, u, Fc); ml, _ = movers_lists(Rc, u, Uc, Fc)
        bad = [n for n in ml if ml[n][:40] != cut["mv"]["lists"][n]["names"] or len(ml[n]) != cut["mv"]["lists"][n]["count"]]
        check(f"cut at {d}: own movers lists = builder's", not bad, bad or "13 lists equal", "")


def main():
    if not BHAV: sys.exit("set BHAV")
    rng = random.Random(20261115)
    print("reading raw files ...", flush=True)
    R = load_raw(); print(f"{R.T} sessions {R.dates[0]}..{R.dates[-1]}, {R.N} symbols", flush=True)
    FUND, lab, P_ref = fund_label(R)
    md5 = hashlib.md5("\n".join(sorted(lab)).encode()).hexdigest(); mm = load("cloud_market.json")["_meta"]["fund_screen"]
    check("fund label (asym_core, reference) = payload's fund screen", md5 == mm["md5_sorted_tickers_newline"] and len(lab) == mm["excluded_symbols"], f"{len(lab)} {md5[:10]}", f"{mm['excluded_symbols']} {mm['md5_sorted_tickers_newline'][:10]}")
    audit_market(R, FUND)
    audit_movers(R, FUND)
    audit_groups(R, FUND, rng)
    audit_buyers(R, FUND, rng, P_ref)
    audit_listings(R, FUND, rng)
    audit_dates(R, rng)
    audit_words()
    if "--lookahead" in sys.argv: audit_lookahead(R, FUND)
    print(f"\n{RES['pass']} PASS, {RES['fail']} FAIL", flush=True)
    sys.exit(1 if RES["fail"] else 0)


if __name__ == "__main__":
    main()
