#!/usr/bin/env python3
"""Shared stalk scorer on NSE daily files (12 Nov 2026). ONE implementation for the replay (stalk_hindcast.py) and the live list
(build_stalk_live.py), so what is shown is exactly what was tested. See stalk_hindcast.py for the definitions and stated differences
from the nightly (trigger = prior 20-session high; theme map = tonight's setups.json)."""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bhav_store as B

ROOT = Path(__file__).resolve().parents[2]
PUB, DATA = ROOT / "web" / "public" / "data", ROOT / "design" / "data"
TOP_N = 12

def rank_pct(x, mask):
    out = np.full(x.shape, np.nan); ok = mask & np.isfinite(x); v = x[ok]
    if v.size: out[ok] = (np.argsort(np.argsort(v)) + 1) / v.size
    return out

class Panel: pass

def load_panel():
    P = Panel()
    import os
    ss = B.sessions(since=os.environ.get("STALK_SINCE") or None)
    if os.environ.get("STALK_UNTIL"): ss = [x for x in ss if str(x[0]) <= os.environ["STALK_UNTIL"]]     # STALK_UNTIL=YYYY-MM-DD: frozen-rule tests on older history
    dates = [d for d, _ in ss]; T = len(ss)   # STALK_SINCE=YYYY-MM-DD limits the window (regression runs)
    th_map = {s: v.get("th") for s, v in json.loads((PUB / "setups.json").read_text(encoding="utf-8"))["stocks"].items()}
    syms, idx = [], {}
    raw = []
    for d, path in ss:
        day = {}
        for r in B.rows(path):
            if r.get("ser") not in ("EQ", "BE") or None in (r.get("o"), r.get("h"), r.get("l"), r.get("c"), r.get("prev")) or r["c"] <= 0 or r["prev"] <= 0: continue
            if r["sym"].endswith("-RE") or r["sym"].endswith("-RE1"): continue        # rights entitlements trade in EQ/BE but are not shares (audit 12 Nov)
            day[r["sym"]] = r
            if r["sym"] not in idx: idx[r["sym"]] = len(syms); syms.append(r["sym"])
        raw.append(day)
    N = len(syms)
    O, Hh, L, C, V, TO, RET = (np.full((T, N), np.nan) for _ in range(7))
    DQ, NT, AV = (np.full((T, N), np.nan) for _ in range(3))     # delivered quantity, number of trades, the day's average price (footprint inputs; not used by the stalk score)
    for t, day in enumerate(raw):
        for s, r in day.items():
            j = idx[s]; O[t, j], Hh[t, j], L[t, j], C[t, j] = r["o"], r["h"], r["l"], r["c"]; V[t, j] = r.get("v") or np.nan; TO[t, j] = r.get("turn") or np.nan; RET[t, j] = r["c"] / r["prev"] - 1
            DQ[t, j] = r.get("dq") or np.nan; NT[t, j] = r.get("trades") or np.nan; AV[t, j] = r.get("avg") or np.nan
    del raw
    # Corporate actions (audit, 12 Nov 2026). NSE's previous-close field is NOT adjusted for splits and bonuses, so a 1:10 split
    # prints as -90%. Any day beyond 25% against that field is treated as a corporate action (or a listing / relisting print):
    # the day's return is dropped AND the price chain is carried across it unchanged, so every earlier price is rescaled to the
    # new share count. (The first version dropped the day but left earlier prices unadjusted: a stock that had split then looked
    # 50-90% under its own high for months.) A genuine one-day move beyond 25% is rare on NSE (20% is the widest band).
    CA = np.abs(RET) > 0.25
    RET[CA] = np.nan
    AC = np.full((T, N), np.nan); AC[-1] = C[-1]
    for t in range(T - 2, -1, -1):
        nxt = np.where(CA[t + 1], AC[t + 1], AC[t + 1] / (1 + RET[t + 1]))
        AC[t] = np.where(np.isfinite(nxt) & np.isfinite(C[t]), nxt, C[t])
    F = AC / C; AO, AH, AL = O * F, Hh * F, L * F
    rng = (AH / AL - 1) * 100
    cir = np.where(AH > AL, (AC - AL) / (AH - AL), np.nan)        # close in range, 0-1
    lnc = np.log(AC)
    theme_ids = {}; th = np.array([theme_ids.setdefault(th_map.get(s) or "?", len(theme_ids)) for s in syms]); q_id = theme_ids.get("?", -1)
    mkt = np.nanmedian(RET, axis=1)
    for k, v in dict(dates=dates, T=T, N=N, syms=syms, th_map=th_map, th=th, q_id=q_id, theme_ids=theme_ids, O=O, Hh=Hh, L=L, C=C, V=V, TO=TO, RET=RET, AC=AC, AO=AO, AH=AH, AL=AL, rng=rng, cir=cir, lnc=lnc, mkt=mkt, DQ=DQ, NT=NT, AV=AV, CA=CA).items(): setattr(P, k, v)
    return P

def score_day(P, t):
    """Everything the score needs on session t (63 sessions of history required). Returns None when the day cannot be scored."""
    dates, T, N, th, q_id = P.dates, P.T, P.N, P.th, P.q_id
    O, Hh, L, C, V, TO, RET, AC, AO, AH, AL, rng, cir, lnc, mkt = P.O, P.Hh, P.L, P.C, P.V, P.TO, P.RET, P.AC, P.AO, P.AH, P.AL, P.rng, P.cir, P.lnc, P.mkt
    state = None
    w20, w63 = slice(t - 19, t + 1), slice(t - 62, t + 1)
    liq = (np.nanmedian(TO[w20], axis=0) >= 500) & (np.isfinite(C[w20]).sum(axis=0) >= 15) & np.isfinite(AC[t]) & np.isfinite(AC[t - 62])
    if liq.sum() < 100: return None
    adr = np.nanmean(rng[w20], axis=0)
    ret63 = AC[t] / AC[t - 62] - 1; rs = rank_pct(ret63, liq) * 100
    ma50 = np.nanmean(AC[t - 49:t + 1], axis=0); breadth = 100 * np.nanmean((AC[t] > ma50)[liq])
    state = "rising" if breadth >= 60 else "falling" if breadth <= 40 else "choppy"
    pivot = np.nanmax(AH[t - 20:t], axis=0)                   # prior 20-session high
    below = (pivot / AC[t] - 1) * 100 / adr
    k = 2 / 11; ema = AC[t - 30].copy()
    for u in range(t - 29, t + 1): ema = np.where(np.isfinite(AC[u]), k * AC[u] + (1 - k) * np.where(np.isfinite(ema), ema, AC[u]), ema)
    stretch = (AC[t] - ema) / (adr / 100 * AC[t])
    gate = liq & (rs >= 70) & (adr >= 2) & (adr <= 9) & (below > 0) & (below <= 3) & (stretch <= 1.5)
    if gate.sum() < TOP_N + 8: return None
    # tight
    coil = (np.nanmax(AH[t - 2:t + 1], axis=0) / np.nanmin(AL[t - 2:t + 1], axis=0) - 1) * 100 / adr
    r7 = rng[t - 6:t + 1]; nr7 = rng[t] <= np.nanmin(r7, axis=0); inside = (AH[t] <= AH[t - 1]) & (AL[t] >= AL[t - 1])
    p_tight = np.select([coil <= 0.8, coil <= 1.2, coil <= 1.6], [12, 8, 4], 0) + 4 * (nr7 | inside)
    # linear: four straightness measures, universe percentile
    x = np.arange(63) - 31.0; y = lnc[w63]; ym = np.nanmean(y, axis=0); sxx = (x ** 2).sum()
    slope = np.nansum((y - ym) * x[:, None], axis=0) / sxx; resid = y - ym - slope * x[:, None]
    r2 = 1 - np.nansum(resid ** 2, axis=0) / np.maximum(np.nansum((y - ym) ** 2, axis=0), 1e-12)
    clenow = (np.exp(slope * 250) - 1) * r2
    er = np.abs(AC[t] - AC[t - 15]) / np.nansum(np.abs(np.diff(AC[t - 15:t + 1], axis=0)), axis=0)
    upshare = np.nanmean((RET[w63] > 0).astype(float), axis=0)
    wick = np.nanmedian(np.where(AH[w20] > AL[w20], 1 - np.abs(AC[w20] - AO[w20]) / (AH[w20] - AL[w20]), np.nan), axis=0)
    lin = np.nanmean(np.vstack([rank_pct(clenow, liq), rank_pct(er, liq), rank_pct(upshare, liq), rank_pct(-wick, liq)]), axis=0)
    p_lin = np.round(20 * np.nan_to_num(lin))
    # quiet buying: five signs, top third of liquid stocks that day
    strong_c = ((cir[w20] >= 0.7) & (RET[w20] > 0)).sum(axis=0); weak_c = ((cir[w20] <= 0.3) & (RET[w20] < 0)).sum(axis=0); cpnet = (strong_c - weak_c).astype(float)
    upm = np.nanmean(np.where(RET[w20] > 0, RET[w20], np.nan), axis=0); dnm = -np.nanmean(np.where(RET[w20] < 0, RET[w20], np.nan), axis=0); asym = upm / dnm
    red_days = [u for u in range(max(1, t - 249), t + 1) if mkt[u] < -0.005][-20:]
    red = (np.nanmean(RET[red_days], axis=0) - np.mean(mkt[red_days])) * 100 if len(red_days) >= 5 else np.full(N, np.nan)
    pp = np.zeros(N)
    for u in range(t - 19, t + 1):
        dv = np.where(RET[u - 10:u] < 0, V[u - 10:u], np.nan); mx = np.nanmax(np.where(np.isfinite(dv), dv, -1), axis=0)
        pp += ((RET[u] > 0) & (V[u] > mx) & (mx > 0)).astype(float)
    dry = np.nanmedian(np.where(RET[t - 9:t + 1] < 0, V[t - 9:t + 1], np.nan), axis=0) / np.nanmedian(V[t - 49:t + 1], axis=0)
    def top3(v, top=True):
        xs = np.sort(v[liq & np.isfinite(v)]); cut = xs[int(xs.size * 2 / 3)] if top else xs[int(xs.size / 3)]
        return (v >= cut) if top else (v <= cut)
    with np.errstate(invalid="ignore"):
        sg1 = top3(cpnet) & np.isfinite(cpnet); sg2 = top3(asym) & np.isfinite(asym); sg3 = top3(red) & np.isfinite(red); sg4 = pp >= max(1, np.sort(pp[liq])[int(liq.sum() * 2 / 3)]); sg5 = top3(dry, False) & np.isfinite(dry)
        signs = sg1.astype(int) + sg2 + sg3 + sg4 + sg5
    p_quiet = 4 * signs
    # theme: quiet share in the top quarter of themes, group not moved more than the median stock in 10 sessions, strong share
    mv10 = AC[t] / AC[t - 10] - 1; mkt_mv = np.nanmedian(mv10[liq]); tq, tm, tsg = {}, {}, {}
    for g in np.unique(th[liq]):
        if g == q_id: continue
        m = liq & (th == g)
        if m.sum() < 5: continue
        tq[g] = (signs[m] >= 3).mean() * 100; tm[g] = np.nanmedian(mv10[m]); tsg[g] = (rs[m] >= 70).mean() * 100
    qhi = np.sort(list(tq.values()))[int(len(tq) * 0.75)] if tq else 0
    p_theme = np.zeros(N)
    for g in tq:
        hi = tq[g] >= qhi and (signs[liq & (th == g)] >= 3).sum() >= 2
        p_theme[th == g] = (9 if hi and tm[g] <= mkt_mv else 6 if hi else 0) + (6 if tsg[g] >= 50 else 3 if tsg[g] >= 30 else 0)
    p_strong = np.select([rs >= 90, rs >= 80], [25, 20], 12)
    score = p_strong + p_tight + p_lin + p_quiet + p_theme
    return dict(state=state, breadth=float(breadth), liq=liq, gate=gate, score=score, rs=rs, adr=adr, coil=coil, lin=lin, signs=signs, pivot=pivot, below=below, p_strong=p_strong, p_tight=p_tight, p_lin=p_lin,
                p_quiet=p_quiet, p_theme=p_theme, nr7=nr7, inside=inside, tq=tq, tm=tm, tsg=tsg, qhi=float(qhi), mkt_mv=float(mkt_mv), mv10=mv10, stretch=stretch,
                sign_detail=dict(cpnet=cpnet, asym=asym, red=red, pp=pp, dry=dry), sign_flags=(sg1, sg2, sg3, sg4, sg5), er=er, upshare=upshare)
