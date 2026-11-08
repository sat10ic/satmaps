"""Stage and freshness detectors (PE_FOOTPRINT, doc s3 "Quantifying Stock Freshness, Stage, and Time-in-Base", doc s6 Phase 2).

Family 'classic' in structure.DETECTORS, so the outputs land in web/public/data/structure.json (no separate stage.json). Every detector is an
as-of-t function over an SHist (structure.SHist): it reads bars <= t only. Every cut-off is PROVISIONAL - untested; nothing here is an edge claim.

  stage_stage2      fired: Stage-2 alignment = weekly close above a rising 30-week SMA (rising = vs 4 weeks ago), daily EMA50 > EMA200, close within 15 %
                    of the 252-session high, AND a Stage-1 precondition (>= 8 of the 26 weeks before the ignition run closed at or below their SMA30).
                    Keys: weekClose, sma30w, risingSma30w, ema50, ema200, hi52, pctOfHi52, stage1Weeks, ignitionWeek, ignitionDate, baseNo, weight, veto.
  stage_base        fired: Stage-2 alignment AND base 1 or 2 since ignition (weight 1.25). Base 3 weight 0.75; base 4+ veto (weight 0) for breakouts.
  stage_ma50_touch  fired: TODAY is the FIRST touch of the daily 50-SMA after the last 20-session closing-high breakout (within 120 sessions).
                    Keys: breakoutDate, touchNo (touch episodes since the breakout), touchToday, touchWeight (1.0 / 0.6 / 0.3 for 1 / 2 / 3+).
  stage_beach_ball  fired: "beach ball under water" = beats NIFTY 500 on >= 60 % of its down sessions (last 60), holds the EMA21 on every session in the
                    last 30 where the index closed under its EMA21 (>= 3 such sessions), and the NIFTY 500 drew down >= 10 % inside the last 60 sessions.
  stage_rs_high     fired: RS line (stock adjusted close / NIFTY 500 close) at a 126-session high while the close is still under the 40-session pivot
                    (RS new high before price).

Assumptions (marked here; tell the owner if wrong):
  * Base = a correction of >= 10 % from the running post-ignition peak that is recovered to a new peak. Base count = completed corrections + 1.
  * Stage-2 "ignition" = the first week of the current run of weeks that satisfy the weekly test. The current week counts as a partial week (its close so far).
  * Breakout = the latest session whose close is above the prior 20 sessions' closes. The "base pivot" is the prior 40-session high.
  * NIFTY 500 closes come from design/data/feeds/index_history.jsonl (EOD, public by the session); a missing index day makes that day unevaluable.
  * Index down sessions and index "undercuts" are close-to-close tests on the index; the stock is tested on the adjusted chain (corporate actions removed).
"""
from __future__ import annotations

import datetime as dt
import math

ST_SMA_W = 30                      # weekly SMA length
ST_RISE_W = 4                      # SMA must be higher than this many weeks ago
ST_MIN_W = ST_SMA_W + ST_RISE_W    # 34 weekly closes: the SMA now and 4 weeks ago
ST_HI52_N, ST_HI52_FRAC = 252, 0.85
ST_S1_LOOK_W, ST_S1_MIN_W = 26, 8  # Stage-1 precondition
ST_BASE_DD = 0.10                  # a correction of this size from the running peak opens a base
ST_BASE_WEIGHT = {1: 1.25, 2: 1.25, 3: 0.75}
ST_TOUCH_WEIGHT = {1: 1.0, 2: 0.6}
ST_TOUCH_TAIL = 0.3
ST_BRK_N, ST_BRK_LOOK = 20, 120
ST_BEACH_N, ST_BEACH_MIN_CORR, ST_BEACH_BEAT = 60, 5, 0.60
ST_BEACH_UNDER_N, ST_BEACH_MIN_UNDER = 30, 3
ST_BEACH_IDX_DD = 0.10
ST_RS_N, ST_RS_MIN = 126, 60
ST_PIVOT_N = 40
INDEX_NAME = 'NIFTY 500'

NOTE_UNTESTED = ' UNTESTED: not a validated edge.'


def _res(fired, **kw):
    d = dict(fired=bool(fired))
    d.update(kw)
    return d


def _fin(x) -> bool:
    return x is not None and isinstance(x, (int, float)) and math.isfinite(x)


def _weight(base_n):
    if base_n is None:
        return None, None
    if base_n >= 4:
        return 0.0, True
    return ST_BASE_WEIGHT.get(base_n, 1.25), False


# ---------------------------------------------------------------- weekly bars from the adjusted daily chain
def _weeks(H, t):
    """[((iso_year, iso_week), last valid session <= t)] - one entry per ISO week, the last valid session of that week (the current week is partial)."""
    key = ('stweeks', t)
    if key not in H._cache:
        out = []
        for j in range(0, t + 1):
            if not H.ok(j):
                continue
            y, w, _ = dt.date.fromisoformat(H.dates[j]).isocalendar()
            if out and out[-1][0] == (y, w):
                out[-1] = ((y, w), j)
            else:
                out.append(((y, w), j))
        H._cache[key] = out
    return H._cache[key]


def _sma_daily(H, n):
    """Daily SMA of the adjusted close (None where the window is incomplete). Cached per n."""
    key = ('stsma', n)
    if key not in H._cache:
        C = H.adj().c
        out = [None] * H.n
        for j in range(n - 1, H.n):
            seg = C[j - n + 1:j + 1]
            if all(math.isfinite(x) for x in seg):
                out[j] = sum(seg) / n
        H._cache[key] = out
    return H._cache[key]


def _base_count(H, j0, t):
    """(base number, in_drawdown) since ignition session j0: base = completed corrections of >= 10 % from the running peak that were recovered, plus 1."""
    C = H.adj().c
    peak, dd, done = None, False, 0
    for j in range(j0, t + 1):
        if not H.ok(j):
            continue
        c = C[j]
        if peak is None:
            peak = c
            continue
        if not dd:
            if c > peak:
                peak = c
            elif c <= (1.0 - ST_BASE_DD) * peak:
                dd = True
        elif c >= peak:
            done += 1
            peak, dd = c, False
    return done + 1, dd


# ---------------------------------------------------------------- Stage-2 alignment (doc s3)
def stage2_at(H, t):
    """Stage-2 alignment at t (see module docstring). None when the series is too short (34 weekly closes, 200 daily EMA warm-up, 200 highs)."""
    if not H.ok(t):
        return None
    key = ('stage2', t)
    if key not in H._cache:
        H._cache[key] = _stage2(H, t)
    return H._cache[key]


def _stage2(H, t):
    W = _weeks(H, t)
    A = H.adj()
    wc = [A.c[j] for _, j in W]
    K = len(wc)
    if K < ST_MIN_W:
        return None
    sma = [None] * K
    for k in range(ST_SMA_W - 1, K):
        sma[k] = sum(wc[k - ST_SMA_W + 1:k + 1]) / ST_SMA_W
    s2 = [None] * K
    for k in range(ST_MIN_W - 1, K):
        s2[k] = wc[k] > sma[k] and sma[k] > sma[k - ST_RISE_W]
    k = K - 1
    aligned = s2[k] is True
    k0 = k
    while aligned and k0 - 1 >= 0 and s2[k0 - 1] is True:
        k0 -= 1
    ignition_j = W[k0][1]
    s1_n = sum(1 for j in range(max(0, k0 - ST_S1_LOOK_W), k0) if sma[j] is not None and wc[j] <= sma[j])
    e50, e200 = H.ema(50)[t], H.ema(200)[t]
    daily_ok = _fin(e50) and _fin(e200) and e50 > e200
    highs = [A.h[j] for j in range(max(0, t - ST_HI52_N + 1), t + 1) if H.present(j) and _fin(A.h[j])]
    hi52 = max(highs) if len(highs) >= 200 else None
    close = A.c[t]
    near = hi52 is not None and close >= ST_HI52_FRAC * hi52
    base_n, in_dd = _base_count(H, ignition_j, t) if aligned else (None, None)
    weight, veto = _weight(base_n)
    fired = aligned and daily_ok and near and s1_n >= ST_S1_MIN_W
    y, w = W[k0][0]
    return _res(fired, aligned=aligned, weekClose=round(wc[k], 2), sma30w=round(sma[k], 2), risingSma30w=bool(s2[k] is not None and sma[k] > sma[k - ST_RISE_W]),
                ema50=round(e50, 2) if _fin(e50) else None, ema200=round(e200, 2) if _fin(e200) else None,
                hi52=round(hi52, 2) if hi52 is not None else None,
                pctOfHi52=round((close / hi52 - 1.0) * 100.0, 2) if hi52 is not None else None,
                stage1Weeks=s1_n, ignitionWeek=f'{y}-W{w:02d}' if aligned else None,
                ignitionDate=H.dates[ignition_j] if aligned else None, baseNo=base_n, baseInDrawdown=in_dd, weight=weight, veto=veto)


def stage_base_at(H, t):
    """Stage-2 alignment AND a fresh base (1 or 2 since ignition). Weight 1.25; base 3 would be 0.75 and base 4+ is vetoed for breakouts."""
    r = stage2_at(H, t)
    if r is None:
        return None
    fresh = r['fired'] and r['baseNo'] in (1, 2)
    return _res(fresh, baseNo=r['baseNo'], weight=r['weight'], veto=r['veto'], stage2=r['fired'])


# ---------------------------------------------------------------- MA50 touch count after a breakout (doc s3, R42)
def ma50_touch_at(H, t):
    """Touch count of the daily 50-SMA since the last 20-session closing-high breakout (within 120 sessions). A touch = low <= SMA50 <= high.
    Consecutive touch sessions are one episode; an episode starts after at least one non-touch session. fired = today is the first episode."""
    if not H.ok(t):
        return None
    C = H.adj().c
    sma = _sma_daily(H, 50)
    if sma[t] is None:
        return None
    brk = None
    for j in range(t, max(ST_BRK_N, t - ST_BRK_LOOK), -1):
        if not H.ok(j):
            continue
        prior = [C[k] for k in range(j - ST_BRK_N, j) if H.ok(k)]
        if len(prior) == ST_BRK_N and C[j] > max(prior):
            brk = j
            break
    if brk is None:
        return _res(False, breakoutDate=None, touchNo=None, touchToday=None, touchWeight=None)
    A = H.adj()
    ep, prev, today = 0, False, False
    for k in range(brk + 1, t + 1):
        x = (H.ok(k) and H.present(k) and sma[k] is not None and A.l[k] <= sma[k] <= A.h[k])
        if x and not prev:
            ep += 1
        prev = x
        today = x
    if ep == 0:
        return _res(False, breakoutDate=H.dates[brk], touchNo=0, touchToday=False, touchWeight=None)
    return _res(today and ep == 1, breakoutDate=H.dates[brk], touchNo=ep, touchToday=bool(today),
                touchWeight=ST_TOUCH_WEIGHT.get(ep, ST_TOUCH_TAIL))


# ---------------------------------------------------------------- beach ball under water and RS new high (doc s3, Pryzby Row 6)
def _index_ema(idx, n):
    """EMA of the index closes (None where the index has no close; the EMA carries across a missing day)."""
    alpha, e, out = 2.0 / (n + 1), None, [None] * len(idx)
    for j, c in enumerate(idx):
        if c is None:
            continue
        e = c if e is None else e + alpha * (c - e)
        out[j] = e
    return out


def _idx(H):
    idx = H.ext.get('nifty500')
    if idx is None or len(idx) != H.n:
        return None
    return idx


def beach_ball_at(H, t):
    """Beach ball under water: over the last 60 sessions, beats NIFTY 500 on >= 60 % of the index's down sessions (stock return > index return);
    over the last 30 sessions, every session where the index closed under its EMA21 (>= 3 of them) has the stock's close at or above its own EMA21;
    and the index drew down >= 10 % inside the last 60 sessions. None when the index series is absent or the stock bar is missing."""
    idx = _idx(H)
    if idx is None or not H.ok(t) or idx[t] is None:
        return None
    A = H.adj().c
    lo = max(1, t - ST_BEACH_N + 1)
    corr, beat = [], 0
    for j in range(lo, t + 1):
        if not (H.ok(j) and H.ok(j - 1)) or idx[j] is None or idx[j - 1] is None:
            continue
        ir = idx[j] / idx[j - 1] - 1.0
        if ir >= 0:
            continue
        sr = A[j] / A[j - 1] - 1.0
        corr.append(j)
        if sr > ir:
            beat += 1
    n_corr = len(corr)
    beat_share = beat / n_corr if n_corr else None
    ie = _index_ema(idx, 21)
    E21 = H.ema(21)
    under = [j for j in range(max(0, t - ST_BEACH_UNDER_N + 1), t + 1)
             if idx[j] is not None and ie[j] is not None and idx[j] < ie[j]]
    holds = (len(under) >= ST_BEACH_MIN_UNDER and all(H.ok(j) and _fin(E21[j]) and A[j] >= E21[j] for j in under))
    seg = [idx[j] for j in range(max(0, t - ST_BEACH_N + 1), t + 1) if idx[j] is not None]
    peak, mdd = None, 0.0
    for c in seg:
        peak = c if peak is None or c > peak else peak
        mdd = min(mdd, c / peak - 1.0)
    idx_dd = -mdd
    enough = n_corr >= ST_BEACH_MIN_CORR
    fired = enough and beat_share >= ST_BEACH_BEAT and holds and idx_dd >= ST_BEACH_IDX_DD
    return _res(fired, corrDays=n_corr, beatShare=round(beat_share, 3) if beat_share is not None else None, underEma21Days=len(under),
                holdsEma21=bool(holds), indexDrawdown=round(idx_dd, 4))


def rs_high_at(H, t):
    """RS new high before price: RS line (stock adjusted close / NIFTY 500) at a 126-session high on session t, while the close is still at or under the
    prior 40-session high (the base pivot). None when the index is absent or fewer than 60 RS points exist."""
    idx = _idx(H)
    if idx is None or not H.ok(t) or idx[t] is None:
        return None
    A = H.adj()
    rs = {}
    for j in range(max(0, t - ST_RS_N), t + 1):
        if H.ok(j) and idx[j] is not None and idx[j] > 0:
            rs[j] = A.c[j] / idx[j]
    if t not in rs or len(rs) < ST_RS_MIN:
        return None
    prior = [v for j, v in rs.items() if j < t]
    rs_new = rs[t] >= max(prior)
    highs = [A.h[j] for j in range(t - ST_PIVOT_N, t) if H.ok(j) and H.present(j) and _fin(A.h[j])]
    if len(highs) < ST_PIVOT_N:
        return None
    pivot = max(highs)
    below = A.c[t] <= pivot
    return _res(rs_new and below, rsNewHigh=bool(rs_new), pivot=round(pivot, 2), closeVsPivotPct=round((A.c[t] / pivot - 1.0) * 100.0, 2))


# ---------------------------------------------------------------- registry (structure.DETECTORS appends these)
STAGE_DETECTORS = [
    ('stage_stage2', 'classic', stage2_at, None,
     'Stage-2 alignment: weekly close above a rising 30-week SMA, daily 50 EMA above 200 EMA, close within 15 % of the 52-week high, and a Stage-1 base before ignition (>= 8 of 26 prior weeks at or under the SMA30).'),
    ('stage_base', 'classic', stage_base_at, None,
     'A fresh Stage-2 base (base 1 or 2 since ignition; weight 1.25). Base 3 is weighted 0.75; base 4 and later are vetoed for breakouts.'),
    ('stage_ma50_touch', 'classic', ma50_touch_at, None,
     'First touch of the daily 50-SMA after the last 20-session closing-high breakout. Later touches decay (weight 0.6, then 0.3).'),
    ('stage_beach_ball', 'classic', beach_ball_at, None,
     'Beach ball under water: beats NIFTY 500 on 60 % or more of its down sessions, holds its 21 EMA on every session the index closed under its 21 EMA, and the index drew down 10 % or more in the last 60 sessions.'),
    ('stage_rs_high', 'classic', rs_high_at, None,
     'RS line at a 126-session high while price is still under its 40-session pivot (RS new high before price).'),
]
