#!/usr/bin/env python3
"""Independent audit of web/public/data/stock_axes.json (15 Nov 2026). Own code, plain loops; prints PASS / FAIL lines.

Prices: tools/research/chain_fix_rerun.load_panel_chainfix (the corrected loader). Raw NSE rows are read with the csv module for the
hand cases (DVWAP120, weekly bars), with this script's own corporate-action adjustment. The builder's functions are called only where
the item asks it (cut-store look-ahead test, arch-absent test); every number compared is recomputed here.

Tolerances (stated once): percentiles 0.15 points; % values 0.011 (2 dp) or 0.051 (1 dp) absolute; DVWAP120 0.011 rupees;
stop-trust hits / entries exact (a stop equal to a later low to 4 dp is the only tie case); GARCH sigma 2% relative;
group medians 0.006; sizing exact integers.

Usage: BHAV=<folder of NSE daily files> python3 tools/research/stock_axes_audit.py [--skip-cut] [--skip-rebuild]
"""
import csv, json, math, os, random, re, subprocess, sys, statistics
from pathlib import Path
import numpy as np
import warnings
warnings.simplefilter("ignore", RuntimeWarning)
HERE = Path(__file__).resolve().parent; SAT = HERE.parents[1]; WT = SAT / "web" / "tools"; PUB = SAT / "web" / "public" / "data"
sys.path.insert(0, str(WT)); sys.path.insert(0, str(HERE))
from chain_fix_rerun import load_panel_chainfix

ARGS = set(sys.argv[1:])
RES = {"PASS": 0, "FAIL": 0}
def report(ok, item, what):
    RES["PASS" if ok else "FAIL"] += 1
    print(f"{'PASS' if ok else 'FAIL'} [{item}] {what}", flush=True)

D = json.loads((PUB / "stock_axes.json").read_text(encoding="utf-8"))
ROWS, MK, META = D["rows"], D["market"], D["_meta"]
P = load_panel_chainfix(); T = P.T; t = T - 1
SYM = {s: j for j, s in enumerate(P.syms)}
report(str(P.dates[t]) == META["session"], 0, f"store last session {P.dates[t]} = payload session {META['session']}")
SPECIAL = {e["date"] for e in json.loads((SAT / "design" / "data" / "special_sessions.json").read_text())["sessions"] if e.get("volume_excluded", True)}


# ================================================================ own helpers (no builder code)
def liquid(u):
    """median 20-session turnover >= Rs 500 lakh, 15+ closes in 20, adjusted close on u and u-62"""
    out = np.zeros(P.N, bool)
    to = P.TO[u - 19:u + 1]; c = P.C[u - 19:u + 1]
    for j in range(P.N):
        if not (math.isfinite(P.AC[u, j]) and math.isfinite(P.AC[u - 62, j])): continue
        col = [x for x in to[:, j] if math.isfinite(x)]
        if not col: continue
        if statistics.median(col) >= 500 and sum(1 for x in c[:, j] if math.isfinite(x)) >= 15: out[j] = True
    return out


def fundlike(u):
    w = slice(max(0, u - 249), u + 1)
    x = (P.AH[w] - P.AL[w]) / P.AC[w]
    med = np.nanmedian(x, axis=0)
    return np.isfinite(med) & (med < 0.004)


def breadth(u, liq):
    above = n = 0
    for j in np.where(liq)[0]:
        w = [x for x in P.AC[u - 49:u + 1, j] if math.isfinite(x)]
        n += 1; above += P.AC[u, j] > sum(w) / len(w)
    return 100.0 * above / n


def pct_rank(vals):
    """{key: (rank of value among all, 1 = lowest) / n}; ties broken by key order like a stable sort"""
    items = sorted(vals.items(), key=lambda kv: (kv[1], kv[0]))
    n = len(items)
    return {k: (i + 1) / n for i, (k, _) in enumerate(items)}


LIQ = {}
def liq_cached(u):
    if u not in LIQ: LIQ[u] = liquid(u)
    return LIQ[u]


# ================================================================ 1. regime transition table
def item1():
    states = []
    for u in range(62, t + 1):
        lq = liq_cached(u)
        if lq.sum() < 100: states.append(None); continue
        b = breadth(u, lq)
        states.append("rising" if b >= 60 else "falling" if b <= 40 else "choppy")
    S = ("rising", "choppy", "falling")
    def tab(lag):
        c = {a: {b: 0 for b in S} for a in S}
        for i in range(len(states) - lag):
            if states[i] in c and states[i + lag] in c: c[states[i]][states[i + lag]] += 1
        return c
    n1, n5 = tab(1), tab(5)
    report(len(states) == MK["sessions_scored"] == 414, 1, f"scored sessions mine {len(states)} vs payload {MK['sessions_scored']} (builder 414)")
    for name, mine, key in (("next", n1, "next_session"), ("5-ahead", n5, "ahead_5_sessions")):
        for a in S:
            row = [mine[a][b] for b in S]; pay = [MK[key][a]["to"][b]["count"] for b in S]
            report(row == pay and sum(row) == MK[key][a]["from_count"], 1, f"{name} from {a} {sum(row)} -> {row} (payload {MK[key][a]['from_count']} -> {pay})")
            th = all(MK[key][a]["to"][b]["thin"] == (mine[a][b] < 20) for b in S)
            pp = all(abs((MK[key][a]["to"][b]["p"] or 0) - mine[a][b] / max(1, sum(row))) < 1e-4 for b in S)
            report(th and pp, 1, f"{name} from {a}: thin marks (< 20) and shares agree")
    runs = []
    for s in states:
        if runs and runs[-1][0] == s: runs[-1][1] += 1
        else: runs.append([s, 1])
    done = runs[1:-1]
    for s in S:
        L = sorted(n for st, n in done if st == s)
        pr = MK["run_lengths"][s]
        report(L == pr["lengths"] and abs(statistics.median(L) - pr["median"]) < 0.051 and pr["thin"] == (len(L) < 20), 1,
               f"{s} completed runs {len(L)}, median {statistics.median(L):g} (payload {pr['runs']}, {pr['median']}), thin {len(L) < 20}")
    cur, n = runs[-1]
    past = [m for st, m in done if st == cur]; reached = [m for m in past if m >= n]; longer = [m for m in reached if m > n]
    cr = MK["current_run"]
    report((cur, n, len(reached), len(longer)) == (cr["state"], cr["sessions"], cr["past_runs_that_reached_this_length"], cr["of_those_went_longer"]), 1,
           f"current run {cur} {n}; {len(longer)} of {len(reached)} past runs that reached {n} went longer (payload {cr['of_those_went_longer']} of {cr['past_runs_that_reached_this_length']}; builder 8 of 11)")
    return states


# ================================================================ universe tonight
def universe():
    lq = liq_cached(t); fl = fundlike(t)
    U = lq & ~fl
    mine = {P.syms[j] for j in np.where(U)[0]}
    report(mine == set(ROWS), 0, f"liquid minus cash-like funds tonight: mine {len(mine)}, payload {len(ROWS)} (sym sets {'equal' if mine == set(ROWS) else 'differ: ' + str(sorted(mine ^ set(ROWS))[:6])})")
    return lq, U


# ================================================================ 3. RS velocity
def item3(lq):
    def rs(u, lqu):
        v = {}
        for j in np.where(lqu)[0]:
            x = P.AC[u, j] / P.AC[u - 62, j] - 1
            if math.isfinite(x): v[j] = x
        return {j: 100 * p for j, p in pct_rank(v).items()}
    now, then = rs(t, lq), rs(t - 20, liq_cached(t - 20))
    cnt = {"rising": 0, "flat": 0, "fading": 0, "None": 0}; bad = []
    for s, r in ROWS.items():
        j = SYM[s]
        if j in then:
            ch = now[j] - then[j]; w = "rising" if ch >= 10 else "fading" if ch <= -10 else "flat"
        else: ch, w = None, None
        cnt[str(w)] += 1
        pv = r["rs_velocity"]
        ok = (w == pv["word"]) and ((ch is None and pv["rs_change_20d"] is None) or (ch is not None and abs(ch - pv["rs_change_20d"]) <= 0.15))
        if not ok: bad.append((s, ch, w, pv))
    pc = META["counts"]["rs_velocity"]
    report(cnt == {k: pc.get(k, 0) for k in cnt}, 3, f"word counts mine {cnt} vs payload {pc} (builder rising 338, flat 348, fading 259, null 85)")
    report(not bad, 3, f"all {len(ROWS)} rows: rs_change_20d within 0.15 pts and same word ({len(bad)} disagree{'; first ' + str(bad[:2]) if bad else ''})")
    random.seed(31); pick = random.sample(sorted(ROWS), 20)
    print("   20 random:", "; ".join(f"{s} {ROWS[s]['rs_velocity']['rs_change_20d']} {ROWS[s]['rs_velocity']['word']}" for s in pick))


# ================================================================ 4. stop trust
def rng_pct(s, j):
    h, l = P.Hh[s, j], P.L[s, j]
    return (h / l - 1) * 100 if (math.isfinite(h) and math.isfinite(l) and l > 0) else float("nan")


def adr(s, j):
    w = [rng_pct(u, j) for u in range(s - 19, s + 1)]; w = [x for x in w if math.isfinite(x)]
    return sum(w) / len(w) if w else float("nan")


def stop_case(s, j, K):
    """one entry session s for stock j on tonight's raw scale K: (valid, hit)"""
    e = P.AC[s, j] * K
    lows = [P.AL[u, j] * K for u in (s - 2, s - 1, s) if math.isfinite(P.AL[u, j])]
    a = adr(s, j)
    if not (math.isfinite(e) and lows and math.isfinite(a) and a > 0): return False, False
    e = round(e, 4); st = round(min(lows), 4)
    risk = (e - st) / e * 100
    if risk > 2.5 * a: return False, False
    if risk < 0.5 * a: st = e * (1 - 0.5 * a / 100)
    st = round(st, 4)
    fut = [round(P.AL[u, j] * K, 4) for u in range(s + 1, s + 4) if math.isfinite(P.AL[u, j])]
    if not fut: return False, False
    return True, min(fut) <= st


def kscale(j):
    for u in range(t, -1, -1):
        if math.isfinite(P.C[u, j]) and math.isfinite(P.AC[u, j]): return P.C[u, j] / P.AC[u, j]
    return float("nan")


def item4(U):
    lo, hi = max(22, t - 3 - 120 + 1), t - 3
    rate = {}; nh = {}
    for s in ROWS:
        j = SYM[s]; K = kscale(j); n = h = 0
        for e in range(lo, hi + 1):
            v, x = stop_case(e, j, K); n += v; h += x
        nh[s] = (n, h)
        if n >= 40: rate[s] = h / n
    med = statistics.median(rate.values()); allr = sorted(rate.values())
    pr = {k: sum(1 for x in allr if x <= v) / len(allr) for k, v in rate.items()}      # ties share the higher percentile (builder fix, 15 Nov audit)
    bad = []; words = {}
    for s, r in ROWS.items():
        n, h = nh[s]; st = r["stop_trust"]
        w = None if s not in pr else ("holds usually" if pr[s] <= 1 / 3 else "coin-flip" if pr[s] <= 2 / 3 else "gets hit often")
        words[str(w)] = words.get(str(w), 0) + 1
        if (n, h) != (st["entries"], st["hits"]) or w != st["word"]: bad.append((s, n, h, w, st["entries"], st["hits"], st["word"]))
    report(not bad, 4, f"all {len(ROWS)} rows: entries, hits and word equal ({len(bad)} differ{'; first ' + str(bad[:3]) if bad else ''})")
    report(abs(100 * med - next(iter(ROWS.values()))["stop_trust"]["liquid_median_pct"]) < 0.051, 4, f"liquid median rate {100 * med:.2f}% (payload {next(iter(ROWS.values()))['stop_trust']['liquid_median_pct']})")
    report(words == META["counts"]["stop_trust"] and all(abs(v - len(ROWS) / 3) <= 15 for k, v in words.items() if k != "None"), 4, f"word counts {words} vs payload {META['counts']['stop_trust']} (terciles: about a third each by construction)")
    random.seed(44); pick = random.sample(sorted(ROWS), 20)
    print("   20 random:", "; ".join(f"{s} {nh[s][1]}/{nh[s][0]}={ROWS[s]['stop_trust']['hit_within_3_pct']}% {ROWS[s]['stop_trust']['word']}" for s in pick))
    # market reading: every stock liquid (minus cash-like) on its entry session
    VAL = {}; HIT = {}
    Kall = np.array([kscale(j) for j in range(P.N)])
    for s in range(22, hi + 1):
        if s < 62: continue
        Us = liq_cached(s) & ~fundlike(s)
        v = h = 0
        for j in np.where(Us)[0]:
            a, b = stop_case(s, j, Kall[j]); v += a; h += b
        VAL[s], HIT[s] = v, h
    reads = []
    for e in range(62 + 19, hi + 1):
        ns = sum(VAL[s] for s in range(e - 19, e + 1)); hs = sum(HIT[s] for s in range(e - 19, e + 1)); reads.append((e, hs, ns))
    e, hs, ns = reads[-1]; r_ = hs / ns; hist = [h / n for _, h, n in reads[:-1]]
    pct = sum(1 for x in hist if x <= r_) / len(hist)
    w = "stops holding better than usual" if pct < 1 / 3 else "about usual" if pct < 2 / 3 else "stops getting hit more than usual"
    m = MK["stop_trust"]
    report(ns == m["entries"] and hs == m["hits"], 4, f"market reading {P.dates[e - 19]}..{P.dates[e]}: {hs}/{ns} = {100 * r_:.2f}% (payload {m['hits']}/{m['entries']} = {m['hit_within_3_pct']}%; builder 43.3% over 19,685)")
    report(abs(100 * statistics.median(hist) - m["normal"]["median_of_past_readings_pct"]) < 0.011 and len(hist) == m["normal"]["past_readings"] and w == m["word"], 4,
           f"history median {100 * statistics.median(hist):.2f}% over {len(hist)} readings, word '{w}' (payload {m['normal']['median_of_past_readings_pct']}%, {m['normal']['past_readings']}, '{m['word']}'; builder 43.5%)")
    # wording: relative word + absolute rate beside it
    txt = json.dumps(META["rules"]["STOP_TRUST_STOCK_v1"]) + json.dumps(META["definitions"].get("rows.<sym>.stop_trust", ""))
    rel = ("relative" in txt.lower()) and ("third" in txt.lower())
    guide = (SAT / "design" / "STOCK_AXES_FIELD_GUIDE_2026-11-15.md").read_text(encoding="utf-8")
    report(rel and all("hit_within_3_pct" in r["stop_trust"] for r in ROWS.values()), 4, "payload says the per-stock word is relative (a third each tonight) and every row carries the absolute hit rate")
    report("relative to other liquid stocks tonight" in guide, 4, "field guide says the per-stock word is relative to other liquid stocks tonight and to show the hit rate beside it")


# ================================================================ raw rows (csv module) for hand cases
def raw_rows(syms):
    import bhav_store
    paths = dict(bhav_store.sessions()); out = {s: {} for s in syms}
    for d in [str(x) for x in P.dates]:
        with open(paths[d], newline="", encoding="utf-8", errors="replace") as fh:
            rd = csv.reader(fh); hdr = [h.strip() for h in next(rd)]
            for row in rd:
                row = [c.strip() for c in row]
                if not row or row[0] not in out or row[1] not in ("EQ", "BE"): continue
                x = dict(zip(hdr, row))
                try:
                    o, h, l, c, pv = (float(x[k]) for k in ("OPEN_PRICE", "HIGH_PRICE", "LOW_PRICE", "CLOSE_PRICE", "PREV_CLOSE"))
                except ValueError: continue
                if c <= 0 or pv <= 0: continue
                def num(k):
                    try: v = float(x[k]); return v if v != 0 else None
                    except (ValueError, KeyError): return None
                out[row[0]][d] = dict(o=o, h=h, l=l, c=c, prev=pv, v=num("TTL_TRD_QNTY"), turn=num("TURNOVER_LACS"), nt=num("NO_OF_TRADES"),
                                      dq=num("DELIV_QTY"), avg=num("AVG_PRICE"))
    return out


def own_factors(rows):
    """g[d] = price factor taking session d's raw prices to tonight's raw scale. Across a corporate-action day (|close / prev close - 1| > 25%)
    the price is carried unchanged (zero return); on any other day the step back is prev_close / previous close."""
    ds = sorted(rows); g = {ds[-1]: 1.0}
    for p, u in zip(reversed(ds[:-1]), reversed(ds[1:])):
        r = rows[u]; ca = abs(r["c"] / r["prev"] - 1) > 0.25
        g[p] = g[u] * ((r["c"] if ca else r["prev"]) / rows[p]["c"])
    return g


def find_ca_stocks(n=6):
    hits = []
    for s in sorted(ROWS):
        j = SYM[s]
        for u in range(t - 119, t + 1):
            if P.CA[u, j]: hits.append((s, str(P.dates[u]))); break
    return hits


# ================================================================ 2. DVWAP120
def item2(RAW, picks, ca_cases):
    dates = [str(x) for x in P.dates]; win = dates[t - 119:t + 1]; tonight = dates[t]
    for s in picks:
        rr = RAW[s]; g = own_factors(rr); pr = ROWS[s]["dvwap120"]
        num = den = 0.0; obs = 0
        for d in win:
            if d not in rr or d in SPECIAL: continue
            x = rr[d]
            if x["dq"] is None or x["dq"] < 0: continue
            if x["avg"] is not None and x["avg"] > 0: num += x["dq"] * x["avg"]
            else: num += x["dq"] * (x["h"] + x["l"] + x["c"]) / 3
            den += x["dq"] / g[d]; obs += 1
        val = num / den
        c = rr[tonight]["c"]; dist = (c / val - 1) * 100
        a = adr(t, SYM[s])
        # ATR10 / ATR50 on tonight's scale, previous STORE session's close
        trs = {}
        for k in range(t - 49, t + 1):
            d, dp = dates[k], dates[k - 1]
            if d in rr and dp in rr:
                hh, ll, pc = rr[d]["h"] * g[d], rr[d]["l"] * g[d], rr[dp]["c"] * g[dp]
                trs[k] = max(hh - ll, abs(hh - pc), abs(ll - pc))
        t10 = [trs[k] for k in range(t - 9, t + 1) if k in trs]; t50 = [trs[k] for k in range(t - 49, t + 1) if k in trs]
        atr = (sum(t10) / len(t10)) / (sum(t50) / len(t50)) if len(t10) >= 8 and len(t50) >= 40 else None
        x = rr[tonight]; dpct = 100 * x["dq"] / x["v"] if (x["dq"] and x["v"]) else None
        tk = lambda k: (rr[dates[k]]["turn"] * 1e5 / rr[dates[k]]["nt"]) if (dates[k] in rr and rr[dates[k]]["turn"] and rr[dates[k]]["nt"]) else None
        a5 = [v for v in (tk(k) for k in range(t - 4, t + 1)) if v]; a55 = [v for v in (tk(k) for k in range(t - 59, t - 4)) if v]
        tx = statistics.median(a5) / statistics.median(a55)
        cond = {"zone": -5 <= dist <= 3, "atr": atr is not None and atr <= 0.70, "deliv": dpct is not None and dpct >= 65, "ticket": tx > 1.0}
        flag = all(cond.values()) if (atr is not None and dpct is not None) or not cond["zone"] else None
        ca = [d for d in win if d in rr and abs(rr[d]["c"] / rr[d]["prev"] - 1) > 0.25]
        ok = (obs == pr["obs"] and abs(val - pr["value"]) <= 0.011 and abs(dist - pr["close_vs_pct"]) <= 0.011
              and (pr["close_vs_normal_days"] is None or abs(dist / a - pr["close_vs_normal_days"]) <= 0.011)
              and (atr is None or abs(atr - pr["atr10_atr50"]) <= 0.0011) and (dpct is None or abs(dpct - pr["delivery_pct_today"]) <= 0.051)
              and abs(tx - pr["ticket_x"]) <= 0.0011 and cond == pr["conditions"] and flag == pr["flag"])
        extra = ""
        if ca:
            # sensitivity (information only): the split / bonus taken as the nearest clean ratio instead of a zero-return day
            clean = sorted({a / b for a in range(1, 11) for b in range(1, 11) if a < b})
            g2 = {}; ds_ = sorted(rr); g2[ds_[-1]] = 1.0
            for p_, u_ in zip(reversed(ds_[:-1]), reversed(ds_[1:])):
                x_ = rr[u_]; q = x_["c"] / x_["prev"]
                step = (min(clean, key=lambda z: abs(z - q)) * x_["prev"] if abs(q - 1) > 0.25 else x_["prev"]) / rr[p_]["c"]
                g2[p_] = g2[u_] * step
            n2 = d2 = 0.0
            for d in win:
                if d not in rr or d in SPECIAL or rr[d]["dq"] is None: continue
                x_ = rr[d]; n2 += x_["dq"] * (x_["avg"] if x_["avg"] else (x_["h"] + x_["l"] + x_["c"]) / 3); d2 += x_["dq"] / g2[d]
            extra = f"; CA {','.join(ca)} (close/prev {', '.join(f'{rr[d]['c'] / rr[d]['prev']:.3f}' for d in ca)}); clean-ratio adjustment would give {n2 / d2:.2f} ({100 * (n2 / d2 / val - 1):+.2f}%)"
        report(ok, 2, f"{s}: dvwap120 {val:.2f} (payload {pr['value']}), obs {obs}/{pr['obs']}, dist {dist:.2f}% / {dist / a:.2f} nd (payload {pr['close_vs_pct']} / {pr['close_vs_normal_days']}), "
                      f"atr {atr if atr is None else round(atr, 3)} deliv {dpct if dpct is None else round(dpct, 1)} ticket {tx:.3f} flag {flag} (payload {pr['atr10_atr50']} {pr['delivery_pct_today']} {pr['ticket_x']} {pr['flag']}){extra}")
    # Muhurat: 8 Nov 2026 is in the window and its row exists; the volume exclusion must be what makes obs differ
    s0 = picks[0]; rr = RAW[s0]
    report("2026-11-08" in SPECIAL and "2026-11-08" in rr and "2026-11-08" in win, 2, f"Muhurat 2026-11-08 row present for {s0}, inside the window, excluded from the sum")
    print("   corporate-action cases (first CA session in the window):", ca_cases)


# ================================================================ 5. weekly base
def own_weekly(dates, H, L, C, V):
    import datetime as dt
    wk = {}; order = []
    for d, h, l, c, v in zip(dates, H, L, C, V):
        day = dt.date.fromisoformat(d); mon = day - dt.timedelta(days=day.weekday())
        k = mon.isoformat()
        if k not in wk: wk[k] = {"friday": (mon + dt.timedelta(days=4)).isoformat(), "high": h, "low": l, "close": c, "volume": v, "sessions": 1}; order.append(k)
        else:
            w = wk[k]; w["high"] = max(w["high"], h); w["low"] = min(w["low"], l); w["close"] = c; w["volume"] += v; w["sessions"] += 1
    return [wk[k] for k in order]


def item5(RAW, picks):
    import hashlib
    st = subprocess.run(["git", "status", "--short", "tools/research/alpha/r3d_axes.py", "web/tools/jlaw_edges.py"], cwd=SAT, capture_output=True, text=True).stdout.strip()
    report(st == "", 5, f"r3d_axes.py and jlaw_edges.py (weekly_bars, pivots) have no diff against HEAD ({st or 'clean'})")
    from alpha.r3d_axes import detect_weekly_base
    dates = [str(x) for x in P.dates[:t + 1]]
    for s in picks:
        rr = RAW[s]; g = own_factors(rr); ds = [d for d in dates if d in rr]
        H = [round(rr[d]["h"] * g[d], 4) for d in ds]; L = [round(rr[d]["l"] * g[d], 4) for d in ds]; C = [round(rr[d]["c"] * g[d], 4) for d in ds]
        V = [round(rr[d]["v"] / g[d], 1) if rr[d]["v"] else float("nan") for d in ds]
        mine = own_weekly(ds, H, L, C, V)
        # the builder's weekly bars, from its own inputs
        import build_stock_axes as B
        j = SYM[s]; R = B.raw_scale(P, t); F = P.AC / P.C
        idx = np.where(np.isfinite(R["AC"][:, j]) & np.isfinite(R["AH"][:, j]) & np.isfinite(R["AL"][:, j]))[0]
        from jlaw_edges import weekly_bars
        from types import SimpleNamespace
        m = SimpleNamespace(dates=np.asarray(P.dates)[idx], high=R["AH"][idx, j][:, None], low=R["AL"][idx, j][:, None], close=R["AC"][idx, j][:, None])
        bb, _ = weekly_bars(m, 0, idx.size - 1, look=idx.size)
        same = len(bb) == len(mine) and all(a["friday"] == b["friday"] and abs(a["high"] - b["high"]) <= 0.011 and abs(a["low"] - b["low"]) <= 0.011
                                            and abs(a["close"] - b["close"]) <= 0.011 for a, b in zip(mine, bb))
        lab = detect_weekly_base([dict(b) for b in mine]).get("base_vs_prior_weekly_base")
        top = None if lab in (None, "NOT-COVERED") else ("UP_BASE" if lab == "UP_BASE" else "DOWN_BASE")
        short = [b["friday"] for b in mine if b["sessions"] < 5][-3:]
        report(same and top == ROWS[s]["base"]["label"], 5, f"{s}: {len(mine)} weekly bars from raw rows equal the builder's ({'yes' if same else 'NO'}); label mine {top} vs payload {ROWS[s]['base']['label']}; last short weeks {short}")
    # counts over every row: own weekly bars from the panel's raw arrays and own factors
    cnt = {"UP_BASE": 0, "DOWN_BASE": 0, "None": 0}; bad = []
    for s in ROWS:
        j = SYM[s]; pres = [u for u in range(t + 1) if math.isfinite(P.C[u, j])]
        if len(pres) < 25: cnt["None"] += 1; continue
        g = {pres[-1]: 1.0}
        for p, u in zip(reversed(pres[:-1]), reversed(pres[1:])):
            ca = bool(P.CA[u, j]); g[p] = g[u] * (1.0 if ca else 1 / (1 + P.RET[u, j])) * P.C[u, j] / P.C[p, j]
        ds = [str(P.dates[u]) for u in pres]
        mine = own_weekly(ds, [round(P.Hh[u, j] * g[u], 4) for u in pres], [round(P.L[u, j] * g[u], 4) for u in pres],
                          [round(P.C[u, j] * g[u], 4) for u in pres], [round((P.V[u, j] if math.isfinite(P.V[u, j]) else float('nan')) / g[u], 1) for u in pres])
        lab = detect_weekly_base(mine).get("base_vs_prior_weekly_base")
        top = None if lab in (None, "NOT-COVERED") else ("UP_BASE" if lab == "UP_BASE" else "DOWN_BASE")
        cnt[str(top)] += 1
        if top != ROWS[s]["base"]["label"]: bad.append((s, top, ROWS[s]["base"]["label"]))
    report(not bad, 5, f"all rows: own weekly bars give the same label ({len(bad)} differ{'; ' + str(bad[:4]) if bad else ''}); counts {cnt} vs payload {META['counts']['base']} (builder brief UP 193 / DOWN 221 / none 616)")


# ================================================================ 6. GARCH
def own_returns(j):
    out = []
    pres = [u for u in range(t + 1) if math.isfinite(P.C[u, j])]
    for u in pres[1:]:
        if P.CA[u, j]: continue
        r = P.RET[u, j]
        if math.isfinite(r): out.append(round(100 * math.log1p(r), 6))
    return np.array(out)


def hand_garch(r):
    from scipy.optimize import minimize
    n = r.size
    def nll(th):
        mu, om, al, be = th
        if om <= 0 or al < 0 or be < 0 or al + be >= 1: return 1e10
        e = r - mu; w = 0.94 ** np.arange(min(75, n)); bc = float((w * e[:min(75, n)] ** 2).sum() / w.sum())
        h = om + (al + be) * bc; ll = 0.0
        for i in range(n):
            if i: h = om + al * e[i - 1] ** 2 + be * h
            ll += 0.5 * (math.log(2 * math.pi) + math.log(h) + e[i] ** 2 / h)
        return ll
    v = r.var(); x0 = [r.mean(), 0.05 * v, 0.07, 0.88]
    res = minimize(nll, x0, method="Nelder-Mead", options={"maxiter": 6000, "xatol": 1e-7, "fatol": 1e-7})
    res = minimize(nll, res.x, method="Nelder-Mead", options={"maxiter": 6000, "xatol": 1e-8, "fatol": 1e-8})
    mu, om, al, be = res.x; e = r - mu
    w = 0.94 ** np.arange(min(75, n)); h = om + (al + be) * float((w * e[:min(75, n)] ** 2).sum() / w.sum())
    for i in range(1, n): h = om + al * e[i - 1] ** 2 + be * h
    return math.sqrt(om + al * e[-1] ** 2 + be * h), (mu, om, al, be)


def item6():
    from arch import arch_model
    ok_rows = sorted(s for s, r in ROWS.items() if r["garch"]["status"] == "ok")
    random.seed(66); pick = random.sample(ok_rows, 15)
    for s in pick:
        r = own_returns(SYM[s]); g = ROWS[s]["garch"]
        res = arch_model(r, mean="Constant", vol="GARCH", p=1, q=1, dist="normal", rescale=False).fit(disp="off", show_warning=False)
        sig = float(np.sqrt(res.forecast(horizon=1, reindex=False).variance.values[-1, 0]))
        cond = np.asarray(res.conditional_volatility)[-250:]; pct = 100 * sum(1 for x in cond if x <= sig) / len(cond)
        w = "compressed" if pct < 20 else "expanded" if pct >= 80 else "normal"
        report(r.size == g["n_returns"] and abs(sig / g["sigma_pct"] - 1) <= 0.02 and abs(pct - g["pctile_own_250"]) <= 1.0 and w == g["word"], 6,
               f"{s}: n {r.size}/{g['n_returns']}, sigma {sig:.3f} vs {g['sigma_pct']} ({100 * (sig / g['sigma_pct'] - 1):+.2f}%), pctile {pct:.1f} vs {g['pctile_own_250']}, {w}/{g['word']}")
    s = pick[0]; r = own_returns(SYM[s]); hs, th = hand_garch(r)
    report(abs(hs / ROWS[s]["garch"]["sigma_pct"] - 1) <= 0.02, 6, f"{s} hand-written Gaussian likelihood (Nelder-Mead): sigma {hs:.3f} vs payload {ROWS[s]['garch']['sigma_pct']} ({100 * (hs / ROWS[s]['garch']['sigma_pct'] - 1):+.2f}%), params mu {th[0]:.4f} omega {th[1]:.4f} alpha {th[2]:.4f} beta {th[3]:.4f} (payload {ROWS[s]['garch']['alpha']}, {ROWS[s]['garch']['beta']})")
    bad = [s for s, rw in ROWS.items() if (own_returns(SYM[s]).size < 250) != (rw["garch"]["status"] == "too_short")]
    nshort = sum(1 for rw in ROWS.values() if rw["garch"]["status"] == "too_short")
    report(not bad, 6, f"too_short exactly when under 250 returns ({nshort} rows; {len(bad)} disagree {bad[:4]})")
    # arch absent: the builder's GARCH call returns not_computed, the build does not crash
    import build_stock_axes as B
    saved = sys.modules.get("arch"); sys.modules["arch"] = None
    try:
        g1 = B.garch_row(P, t, SYM[pick[0]])
        I = B.load_inputs(); out = B.build(P, t, I)
        st = {}
        for rw in out["rows"].values(): st[rw["garch"]["status"]] = st.get(rw["garch"]["status"], 0) + 1
        report(g1["status"] == "not_computed" and "ok" not in st and not any(rw["garch"].get("word") for rw in out["rows"].values()), 6,
               f"arch blocked: build completes, statuses {st}, no word anywhere")
    finally:
        if saved is not None: sys.modules["arch"] = saved
        else: del sys.modules["arch"]


# ================================================================ 7. L4 groups
def item7(U):
    sl = json.loads((PUB / "today_slice.json").read_text(encoding="utf-8")); st = json.loads((PUB / "setups.json").read_text(encoding="utf-8"))["stocks"]
    th = {s: v.get("th") for s, v in st.items() if v.get("th")}; ind = {s: v.get("ind") for s, v in st.items() if v.get("ind")}
    for r in sl["rows"]:
        if r.get("s"):
            if r.get("sub"): th[r["s"]] = r["sub"]
            if r.get("ind"): ind[r["s"]] = r["ind"]
    report(META["layer_dates"]["L4_membership"] == sl["session"] == "2026-11-08", 7, f"today_slice.json session {sl['session']} carried as _meta.layer_dates.L4_membership ({META['layer_dates']['L4_membership']})")
    def table(m):
        g = {}
        for j in np.where(U)[0]:
            mv = (P.AC[t, j] / P.AC[t - 20, j] - 1) * 100
            k = m.get(P.syms[j])
            if math.isfinite(mv) and k and k != "?": g.setdefault(k, []).append(mv)
        g = {k: statistics.median(v) for k, v in g.items() if len(v) >= 3}
        order = sorted(g, key=lambda k: (-g[k], k)); n = len(order)
        return {k: (g[k], i + 1, n, "leading" if i + 1 <= n / 3 else "lagging" if i + 1 > 2 * n / 3 else "middle") for i, k in enumerate(order)}
    T_, I_ = table(th), table(ind)
    gm = MK["groups"]
    okt = set(T_) == set(gm["themes"]) and all(abs(T_[k][0] - gm["themes"][k]["move_20d_median_pct"]) <= 0.006 and T_[k][3] == gm["themes"][k]["word"] for k in T_)
    oki = set(I_) == set(gm["industries"]) and all(abs(I_[k][0] - gm["industries"][k]["move_20d_median_pct"]) <= 0.006 and I_[k][3] == gm["industries"][k]["word"] for k in I_)
    report(okt and oki, 7, f"group tables: {len(T_)} themes / {len(I_)} industries with 3+ liquid members, medians and words equal (payload {len(gm['themes'])} / {len(gm['industries'])})")
    random.seed(77); pick = random.sample(sorted(ROWS), 10)
    # make sure a fall-back case is in the 10
    fb = [s for s in sorted(ROWS) if (ROWS[s]["backdrop"]["group"] or {}).get("kind") == "industry"]
    if fb and not any(s in fb for s in pick): pick[-1] = fb[len(fb) // 2]
    nfb = 0
    for s in pick:
        tt = th.get(s)
        if tt and tt != "?" and tt in T_: kind, name, row = "theme", tt, T_[tt]
        elif ind.get(s) in I_: kind, name, row = "industry", ind[s], I_[ind[s]]; nfb += 1
        else: kind, name, row = None, None, None
        pg = ROWS[s]["backdrop"]["group"]
        ok = (pg is None and kind is None) or (pg is not None and (pg["kind"], pg["name"], pg["rank"], pg["of"]) == (kind, name, row[1], row[2]))
        ok = ok and ROWS[s]["backdrop"]["layers"]["L4"] == (f"{name} {row[3]}" if row else None)
        report(ok, 7, f"{s}: {kind} '{name}' median {row[0] if row else float('nan'):+.2f}% rank {row[1] if row else '-'}/{row[2] if row else '-'} {row[3] if row else '-'} (payload {ROWS[s]['backdrop']['layers']['L4']})")
    report(nfb >= 1, 7, f"{nfb} of the 10 fall back to industry (theme with under 3 liquid members)")
    verdict = re.compile(r"\b(buy|sell|avoid|enter|exit|bullish|bearish|recommend|should|strong buy|go long|short it)\b", re.I)
    vs = [s for s, r in ROWS.items() if verdict.search(r["backdrop"]["sentence"])]
    print("   sample sentence:", ROWS[pick[0]]["backdrop"]["sentence"])
    report(not vs and all(len(r["backdrop"]["sentence"]) < 400 for r in ROWS.values()), 7, f"sentences carry no verdict word ({len(vs)} hit) and stay under 400 characters")


# ================================================================ 8. sizing
def item8():
    poly = json.loads((PUB / "poly_read.json").read_text(encoding="utf-8")); plans = {r["sym"]: r["plan"] for r in poly["rows"]}
    cands = sorted(s for s, r in ROWS.items() if r["sizing"])
    random.seed(88); pick = random.sample(cands, 15)
    prof = {"ULTRA_HIGH": 2.0, "STANDARD_1PCT": 1.0, "SHADOW_0_5PCT": 0.5}
    for s in pick:
        j = SYM[s]; pl = plans[s]; e, st = float(pl["reference_entry"]), float(pl["stop"])
        K = P.AC[t, j] / P.C[t, j]
        vols = []
        for u in range(t - 19, t + 1):
            if str(P.dates[u]) in SPECIAL or not math.isfinite(P.V[u, j]): continue
            vols.append(P.V[u, j] * (P.C[u, j] / P.AC[u, j]) * K if math.isfinite(P.C[u, j]) else float("nan"))
        vols = [v for v in vols if math.isfinite(v)]
        adv = sum(vols) / len(vols) if len(vols) >= 10 else None
        line = []; ok = True
        for n, rp in prof.items():
            c = {"risk": math.floor(150000 * rp / 100 / (e - st) + 1e-9), "notional_25pct": math.floor(150000 * 0.25 / e + 1e-9)}
            if adv is not None: c["volume_5pct"] = math.floor(0.05 * adv + 1e-9)
            b = min(c, key=lambda k: (c[k], list(c).index(k))); sh = c[b]
            mine = [sh, round(sh * e), round(sh * (e - st)), b]
            ok &= mine == ROWS[s]["sizing"]["profiles"][n]; line.append(f"{n} {mine}")
        std = ROWS[s]["sizing"]["profiles"]["STANDARD_1PCT"]
        eng = std[0] == pl["shares"] if std[3] != "volume_5pct" else True
        ok &= eng
        report(ok, 8, f"{s}: e {e} s {st} adv {adv if adv is None else round(adv)}: " + "; ".join(line) + f"; engine shares {pl['shares']}{' (=STANDARD_1PCT)' if std[3] != 'volume_5pct' else ' (volume cap binds)'}")
    allok = all(r["sizing"]["profiles"]["STANDARD_1PCT"][0] == plans[s]["shares"] for s, r in ROWS.items() if r["sizing"] and r["sizing"]["profiles"]["STANDARD_1PCT"][3] != "volume_5pct")
    nvol = sum(1 for r in ROWS.values() if r["sizing"] and r["sizing"]["profiles"]["STANDARD_1PCT"][3] == "volume_5pct")
    report(allok, 8, f"STANDARD_1PCT shares = the engine's plan shares on every plan where the volume cap does not bind ({len(cands) - nvol} plans; {nvol} volume-capped)")
    sp = D["sizing_profiles"]["SHADOW_0_5PCT"]; guide = (SAT / "design" / "STOCK_AXES_FIELD_GUIDE_2026-11-15.md").read_text(encoding="utf-8")
    report(sp["heat_pct"] == 5.0 and sp["max_positions"] == 10 and sp["config_risk_json_values"]["heat_pct"] == 4.0 and sp["config_risk_json_values"]["max_positions"] == 6
           and "spec_vs_config" in sp and "heat 5 vs 4" in guide, 8, "SHADOW_0_5PCT: spec heat 5% / 10 positions used, risk.json BALANCED 4% / 6 stated on the payload (spec_vs_config) and in the field guide")


# ================================================================ 9. cut store
def item9():
    import build_stock_axes as B
    I = B.load_inputs()
    for k in (T - 3, T - 11, T - 40):
        d = str(P.dates[k])
        a = B.build(P, k, I)
        os.environ["STALK_UNTIL"] = d; Pc = load_panel_chainfix(); del os.environ["STALK_UNTIL"]
        b = B.build(Pc, Pc.T - 1, I)
        diffs = []
        def cmp(x, y, path):
            if isinstance(x, dict) and isinstance(y, dict):
                if set(x) != set(y): diffs.append(path + " keys"); return
                for kk in x:
                    if kk in ("built_at", "store"): continue
                    cmp(x[kk], y[kk], path + "." + kk)
            elif isinstance(x, list) and isinstance(y, list):
                if len(x) != len(y): diffs.append(path + " len"); return
                for i, (p_, q_) in enumerate(zip(x, y)): cmp(p_, q_, f"{path}[{i}]")
            elif isinstance(x, float) or isinstance(y, float):
                tol = 0.002 * max(1.0, abs(float(x))) if ".garch." in path else 0.011
                if not (isinstance(x, (int, float)) and isinstance(y, (int, float)) and abs(float(x) - float(y)) <= tol): diffs.append(f"{path}: {x} vs {y}")
            elif x != y: diffs.append(f"{path}: {x!r} vs {y!r}")
        cmp(json.loads(B.dumps(a)), json.loads(B.dumps(b)), "")
        report(not diffs, 9, f"cut store at {d}: {len(a['rows'])} rows + market block equal to the full store's build at that session ({len(diffs)} differences{'; ' + str(diffs[:3]) if diffs else ''})")


# ================================================================ 10. poly_read
def item10():
    head = json.loads(subprocess.run(["git", "show", "HEAD:SatMaps/web/public/data/poly_read.json"], cwd=SAT.parent, capture_output=True, text=True).stdout)
    for path in (PUB / "poly_read.json", SAT / "design" / "data" / "poly_read.json"):
        cur = json.loads(path.read_text(encoding="utf-8"))
        strip = lambda d: {k: (v if k != "rows" else [{kk: vv for kk, vv in r.items() if kk != "ext"} for r in v]) for k, v in d.items() if k != "_meta"}
        report(strip(cur) == strip(head), 10, f"{path.relative_to(SAT)}: everything outside ext and _meta equals HEAD")
        bad = []; nfill = 0
        for r in cur["rows"]:
            ax = ROWS.get(r["sym"]); e = r["ext"]
            for k in ("stage", "rhs", "catalyst_dates"):
                if e.get(k) is not None: bad.append((r["sym"], k))
            for k in ("base", "vcp", "presence"):
                v = e.get(k)
                if v is None: continue
                nfill += 1
                if v.get("tier") is not None or v.get("descriptive") is not True: bad.append((r["sym"], k, "tier"))
            want_b = ax and ax["base"].get("label"); want_v = ax and ax["garch"].get("word"); want_p = ax and ax["dvwap120"].get("value") is not None
            if bool(e.get("base")) != bool(want_b) or bool(e.get("vcp")) != bool(want_v) or bool(e.get("presence")) != bool(want_p): bad.append((r["sym"], "fill"))
            if want_b and (e["base"]["label"], e["base"]["detail"]) != (ax["base"]["label"], ax["base"]["detail"]): bad.append((r["sym"], "base"))
            if want_v and (e["vcp"]["volatility_word"], e["vcp"]["garch_sigma_pct"], e["vcp"]["pctile_own_250"]) != (ax["garch"]["word"], ax["garch"]["sigma_pct"], ax["garch"]["pctile_own_250"]): bad.append((r["sym"], "vcp"))
            if want_p and (e["presence"]["dvwap120"], e["presence"]["close_vs_dvwap120_pct"], e["presence"]["zone_flag"]) != (ax["dvwap120"]["value"], ax["dvwap120"]["close_vs_pct"], ax["dvwap120"]["flag"]): bad.append((r["sym"], "presence"))
        report(not bad, 10, f"{path.relative_to(SAT)}: {nfill} filled ext values equal stock_axes.json, descriptive, no tier; stage/rhs/catalyst_dates null ({len(bad)} bad {bad[:4]})")
        sz = path.stat().st_size
        report(sz < 3 * 1024 * 1024, 10, f"{path.relative_to(SAT)}: {sz / 1e6:.2f} MB (< 3 MB)")
        tiers = re.findall(r'"tier":\s*"', path.read_text(encoding="utf-8"))
        print(f"   {path.name}: non-null tier strings anywhere in the file: {len(tiers)} (evidence records outside ext may carry tiers)")
        report(cur["_meta"]["ext_axes"]["used"] is True and cur["_meta"]["ext_axes"]["session"] == META["session"], 10, "poly_read _meta.ext_axes names the same session and says used")
    d = subprocess.run(["git", "diff", "--numstat", "--", "SatMaps/web/tools/build_poly_read.py"], cwd=SAT.parent, capture_output=True, text=True).stdout.split()
    body = subprocess.run(["git", "diff", "-U0", "--", "SatMaps/web/tools/build_poly_read.py"], cwd=SAT.parent, capture_output=True, text=True).stdout
    minus = [l for l in body.splitlines() if l.startswith("-") and not l.startswith("---")]
    report(len(minus) == 2 and all(("ext" in l and "EXT_REASON" in l) or "other_files" in l for l in minus), 10, f"build_poly_read.py diff +{d[0] if d else '?'}/-{d[1] if d else '?'}: the 2 removed lines are the ext literal and the other_files list, both re-added extended")


if __name__ == "__main__":
    lq, U = universe()
    item1()
    item3(lq)
    ca = find_ca_stocks()
    ca_syms = [s for s, _ in ca]
    random.seed(22)
    normal = random.sample([s for s in sorted(ROWS) if s not in ca_syms], 9)
    dv_picks = ca_syms[:6] + normal
    wk_picks = ca_syms[:3] + normal[:7]
    RAW = raw_rows(set(dv_picks) | set(wk_picks))
    item2(RAW, dv_picks, ca[:6])
    item5(RAW, wk_picks)
    item4(U)
    item6()
    item7(U)
    item8()
    item10()
    if "--skip-cut" not in ARGS: item9()
    print(f"stock_axes_audit: {RES['PASS']} PASS, {RES['FAIL']} FAIL")
