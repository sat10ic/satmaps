#!/usr/bin/env python3
"""Combined factors (14 Nov 2026). Owner: "What about combining factors like the stage (1&2), history of big moves, already some presence
being spotted by DIIs and FIIs etc?" and "Also factors like high ADR, base formation, VCP like signs, valid RHS". Pure functions on the
stalk_core panel (adjusted prices; numpy only) for tools/research/combo_factors.py (the study) and web/tools/build_combo_pool.py (tonight's
counts). Every factor on evening t uses data at or before the close of t; outcomes start at t+1. Unit tests: web/tools/test_combo_core.py.
All thresholds are the orchestrator's brief, fixed before any result was seen.

FACTOR 1 STAGE (Weinstein, price only). M = 150-session simple average of adjusted closes (needs 135 of the 150 closes; judgment:
  suspensions leave gaps); slope = M[t] / M[t-40] - 1. Defined when M[t], M[t-40] and the close of t exist (about session 190 on).
  S1  base:  -2% <= slope <= +2% AND the close within 8% of M (|close / M - 1| <= 0.08) on at least 30 of the last 40 sessions
  S2E early advance: close > M AND slope > 0 AND at most 60 sessions since the last close at or below M
  S2L late advance:  close > M AND slope > 0 AND more than 60 sessions since it
  S4  decline: close < M AND slope < -2%            S3 the rest
  Precedence S1 > S2E/S2L > S4 > S3 (S1 and S2 overlap when 0 < slope <= 2%; such a stock is called a base). "Sessions since the last close
  at or below M" is censored when no such close has been seen since M was first defined: a censored count above 60 is S2L (true either
  way), a censored count of 60 or less is UNDEFINED (code -1) because S2E cannot be told from S2L.
FACTOR 2 CHARACTER: n10 = days of +10% or more (close to close) in the prior 250 sessions including t (explosion_core.precompute, as many
  as the store holds). C0 = 0, C1 = 1-2, C3 = 3+. RESTING = no +10% day in t-4..t.
FACTOR 3 PRESENCE. PP (tape proxy): score 0-3 = [3+ up-closes on heavy delivery (delivery z > 1) in t-9..t]
  + [delivered share of volume over t-19..t at least 5 points above its share over t-79..t-20]
  + [median rupees per trade over t-4..t at least 1.25x the median over t-59..t-5]; PP = score >= 2. A footprint, not a record of who bought.
  PD (bulk / block deals): a BUY deal in t-59..t by an institutional client (class in INST_CLASSES, round_trip False) whose net bought
  value in that stock over t-59..t is above zero. PI (insiders): an insider or promoter acquisition by market purchase filed in t-59..t.
  A deal is dated by its trade date (NSE publishes bulk and block deals the same evening; the file has no publication time); an insider row
  by its FILING date. Both are mapped to the first session on or after that date and used from that evening on.
FACTOR 4 HIGH_ADR: score_day's normal daily range (20-session mean of high / low - 1) >= 4% (also >= 5%).
FACTOR 5 BASE: H = highest high of t-119..t, h = its session (the LATEST session that printed it); BASE if 15 <= t - h <= 120, close <= H,
  depth D = (H - L0) / H in [8%, 40%] where L0 = lowest low of h..t (l0 = the latest session that printed it), and the lowest low of the
  60 sessions h-60..h-1 is at least 25% under H (<= 0.75 H).
FACTOR 6 RHS: BASE AND t - l0 >= 5 AND close >= L0 + 0.6 (H - L0) AND close > its 20- and 50-session averages AND the 20-session average
  above its value 5 sessions earlier AND total volume on up-close days over l0+1..t larger than on down-close days. PIVOT_NEAR =
  (H - close) / H <= 5%.
FACTOR 7 VCP: BASE AND t - h >= 30; blocks of 10 sessions B1 = t-29..t-20, B2 = t-19..t-10, B3 = t-9..t, range = max high / min low - 1.
  VCP2: range(B3) <= 0.75 range(B2); VCP3: VCP2 AND range(B2) <= 0.75 range(B1); both also need mean volume of t-9..t under 0.8x the mean
  volume of h..t and close >= L0 + 0.5 (H - L0).
FIRST ENTRY: the first evening a stock is in the pool after at least 20 sessions out of it (the 20 earlier evenings must all be known:
  on or after the pool's first defined evening).
OUTCOMES (after t): X10 / X20 = an EXPLOSION (explosion_core) in t+1..t+10 / t+20; N20 = their count; XV20 = a close-to-close rise of
  at least max(2.5 normal days, 7%) in t+1..t+20 (normal day = ADR on t); RUN20 = highest close in t+1..t+20 >= 1.2 x close of t; RUNV20 =
  >= close x (1 + 6 ADR); FALL20 = lowest close <= 0.85 x close of t.
STANDING BUY-STOP (placed on evening t, working t+1..t+valid): trigger fixed on t. On each session d the stop is the lowest low of the
  `look` sessions d-look..d-1 with the floor (0.5 normal day) and ceiling (2.5 normal days) of risk measured from the trigger with the
  normal day of evening t (asym_core.apply_bounds); on a day whose stop would be too wide the order is not working. Fills on the first
  working session whose high reaches the trigger and that is not locked (high == low) or missing: at the trigger, or at the open when
  the open is above it (the stop stays, so the risk is wider than planned). Never filled in `valid` sessions = expired.
  BS20: trigger = highest high of t-19..t x 1.001, look 5.  PIVOT: trigger = H (highest high of t-119..t) x 1.001, look 10.
  The fill day itself is handled by explosion_core.capture with both bounds.
"""
import warnings
import numpy as np
import asym_core as A

MA_N, MA_MIN, SLOPE_LAG = 150, 135, 40
S1_SLOPE, S1_NEAR, S1_WIN, S1_MIN = 0.02, 0.08, 40, 30
S2E_MAX, S4_SLOPE = 60, -0.02
STAGES = ("S1", "S2E", "S2L", "S3", "S4")
C_EDGES = (1, 3)                          # n10: 0 -> C0, 1-2 -> C1, 3+ -> C3
REST_N = 5
PP_ACC, PP_DS_PP, PP_TK = 3, 0.05, 1.25
INST_CLASSES = ("FPI", "MF", "INSURANCE", "BANK")
DII_CLASSES, FII_CLASSES = ("MF", "INSURANCE", "BANK"), ("FPI",)
PD_WIN = 60
BASE_LB, BASE_MIN_AGE, BASE_MAX_AGE, BASE_DMIN, BASE_DMAX, ADV_WIN, ADV_DROP = 120, 15, 120, 0.08, 0.40, 60, 0.25
RHS_LOW_AGE, RHS_UPPER, PIVOT_NEAR = 5, 0.6, 0.05
VCP_MIN_AGE, VCP_BLOCK, VCP_RATIO, VCP_VOL = 30, 10, 0.75, 0.8
GAP = 20
ADR_BANDS = (0, 2, 3, 4, 5, 6.5, 9, np.inf)       # the high-movers study's daily-range bands
TRIG_X, VALID = 1.001, 10


def _q(): return np.errstate(all="ignore")


# ---------------------------------------------------------------- stage
def moving_average(AC, n=MA_N, min_finite=MA_MIN):
    """T x N simple average of the last n closes (finite ones), NaN when fewer than min_finite of the n exist or t < n-1"""
    T, N = AC.shape; f = np.isfinite(AC)
    cs = np.vstack([np.zeros((1, N)), np.cumsum(np.where(f, AC, 0.0), axis=0)]); cn = np.vstack([np.zeros((1, N)), np.cumsum(f, axis=0)])
    M = np.full((T, N), np.nan)
    if T >= n:
        s = cs[n:] - cs[:-n]; c = cn[n:] - cn[:-n]
        with _q(): M[n - 1:] = np.where(c >= min_finite, s / np.maximum(c, 1), np.nan)
    return M


def stages(AC, M=None):
    """returns (code T x N: 0..4 = STAGES, -1 undefined), slope, sessions since the last close at or below M, censored flag"""
    if M is None: M = moving_average(AC)
    T, N = AC.shape
    with _q():
        slope = np.full((T, N), np.nan); slope[SLOPE_LAG:] = M[SLOPE_LAG:] / M[:-SLOPE_LAG] - 1
        near = np.isfinite(M) & np.isfinite(AC) & (np.abs(AC / M - 1) <= S1_NEAR)
        cn = np.vstack([np.zeros((1, N)), np.cumsum(near, axis=0)]); near40 = np.zeros((T, N))
        near40[S1_WIN - 1:] = cn[S1_WIN:] - cn[:-S1_WIN]
        last_le = np.full(N, -1); first_m = np.full(N, -1); since = np.full((T, N), np.nan); cens = np.zeros((T, N), bool)
        for t in range(T):
            mf = np.isfinite(M[t]); first_m = np.where(mf & (first_m < 0), t, first_m)
            first_m = np.where(~mf, -1, first_m); last_le = np.where(~mf, -1, last_le)           # M lost: history restarts
            le = mf & np.isfinite(AC[t]) & (AC[t] <= M[t]); last_le = np.where(le, t, last_le)
            since[t] = np.where(mf, np.where(last_le >= 0, t - last_le, t - first_m + 1), np.nan)
            cens[t] = mf & (last_le < 0)
        above = AC > M; below = AC < M
        defined = np.isfinite(M) & np.isfinite(slope) & np.isfinite(AC)
        s1 = (np.abs(slope) <= S1_SLOPE) & (near40 >= S1_MIN)
        s2 = above & (slope > 0)
        s2e = s2 & (since <= S2E_MAX) & ~cens; s2l = s2 & (since > S2E_MAX); s2u = s2 & ~s2e & ~s2l
        s4 = below & (slope < S4_SLOPE)
        code = np.where(s1, 0, np.where(s2e, 1, np.where(s2l, 2, np.where(s2u, -1, np.where(s4, 4, 3)))))
        code = np.where(defined, code, -1)
    return code, slope, since, cens


def transitions(code, t0, t1):
    """5 x 5 counts of stage on t-1 -> stage on t for t0 < t <= t1 where both are defined"""
    m = np.zeros((5, 5), int)
    for t in range(t0 + 1, t1 + 1):
        a, b = code[t - 1], code[t]; ok = (a >= 0) & (b >= 0)
        np.add.at(m, (a[ok], b[ok]), 1)
    return m


# ---------------------------------------------------------------- character
def n10_prior(c10, t, n=250):
    """days of +10% in t-n+1..t (c10 = explosion_core.precompute(...).c10, cumulative with a leading zero row)"""
    return c10[t + 1] - c10[max(0, t - n + 1)]


def char_class(n10):
    n10 = np.asarray(n10, float)
    return np.where(n10 >= C_EDGES[1], 3, np.where(n10 >= C_EDGES[0], 1, 0))


def resting(c10, t, n=REST_N):
    return (c10[t + 1] - c10[max(0, t - n + 1)]) == 0


# ---------------------------------------------------------------- presence: tape proxy
def deliv_share_cum(DQ, V):
    """cumulative sums (leading zero row) of delivered quantity and volume over days where both print"""
    ok = np.isfinite(DQ) & np.isfinite(V) & (V > 0)
    N = DQ.shape[1]
    return (np.vstack([np.zeros((1, N)), np.cumsum(np.where(ok, DQ, 0.0), axis=0)]), np.vstack([np.zeros((1, N)), np.cumsum(np.where(ok, V, 0.0), axis=0)]))


def pp_parts(t, cacc, cdq, cv, TK):
    """the three parts on evening t (bool arrays) and the score. cacc = explosion_core cumulative heavy-delivery up-closes;
    cdq, cv = deliv_share_cum; TK = rupees per trade (explosion_core Ctx.TK)."""
    with _q(), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        acc = (cacc[t + 1] - cacc[t - 9]) >= PP_ACC
        s20 = (cdq[t + 1] - cdq[t - 19]) / (cv[t + 1] - cv[t - 19]); s60 = (cdq[t - 19] - cdq[t - 79]) / (cv[t - 19] - cv[t - 79])
        ds = np.isfinite(s20) & np.isfinite(s60) & (s20 - s60 >= PP_DS_PP - 1e-12)
        tk = np.nanmedian(TK[t - 4:t + 1], axis=0) / np.nanmedian(TK[t - 59:t - 4], axis=0)
        tkb = np.isfinite(tk) & (tk >= PP_TK)
    score = acc.astype(int) + ds + tkb
    return acc, ds, tkb, score


# ---------------------------------------------------------------- presence: deals and insiders
def date_to_session(dates, d):
    """first session on or after calendar date d (YYYY-MM-DD); None after the last session"""
    k = int(np.searchsorted(np.asarray(dates), d[:10], side="left"))
    return k if k < len(dates) else None


def pd_flags(deals, dates, sym_idx, T, N, classes=INST_CLASSES, win=PD_WIN):
    """deals: iterable of dicts with date, symbol, client, side, value_cr, client_class, round_trip. Returns T x N bool: on evening t some
    client of `classes` (round_trip False) made a BUY in t-win+1..t and its net bought value in the stock over that window is above zero."""
    pairs = {}
    for r in deals:
        if r.get("client_class") not in classes or r.get("round_trip") is True: continue
        j = sym_idx.get(r.get("symbol"))
        if j is None or not r.get("date"): continue
        k = date_to_session(dates, r["date"])
        if k is None: continue
        v = float(r.get("value_cr") or 0.0); side = r.get("side")
        if side not in ("BUY", "SELL"): continue
        a = pairs.setdefault((j, r.get("client")), [np.zeros(T), np.zeros(T)])
        if side == "BUY": a[0][k] += 1; a[1][k] += v
        else: a[1][k] -= v
    out = np.zeros((T, N), bool)
    for (j, _), (b, net) in pairs.items():
        cb = np.concatenate([[0.0], np.cumsum(b)]); cn = np.concatenate([[0.0], np.cumsum(net)])
        lo = np.maximum(0, np.arange(T) - win + 1)
        rb = cb[np.arange(T) + 1] - cb[lo]; rn = cn[np.arange(T) + 1] - cn[lo]
        out[:, j] |= (rb > 0) & (rn > 1e-12)
    return out


def insider_buy(row):
    """an acquisition by market purchase of equity (not gifts, pledges, allotments, ESOPs, off-market)"""
    return row.get("acq_disp") == "ACQ" and row.get("mode") == "Market Purchase" and str(row.get("security_type", "")).startswith("Equity")


def pi_flags(rows, dates, sym_idx, T, N, win=PD_WIN):
    """T x N bool: an insider market purchase FILED (filed_date) in t-win+1..t"""
    cnt = np.zeros((T, N))
    for r in rows:
        if not insider_buy(r) or not r.get("filed_date"): continue
        j = sym_idx.get(r.get("symbol")); k = date_to_session(dates, r["filed_date"]) if j is not None else None
        if k is None: continue
        cnt[k, j] += 1
    c = np.vstack([np.zeros((1, N)), np.cumsum(cnt, axis=0)]); lo = np.maximum(0, np.arange(T) - win + 1)
    return (c[np.arange(T) + 1] - c[lo]) > 0


# ---------------------------------------------------------------- base, right-hand side, contraction
def base_features(AH, AL, AC, V, RET, t):
    """dict of arrays over N for evening t (adjusted prices). Needs t >= BASE_LB + ADV_WIN - 1."""
    lo = t - BASE_LB + 1; N = AC.shape[1]
    with _q(), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        W = np.where(np.isfinite(AH[lo:t + 1]), AH[lo:t + 1], -np.inf)
        k = np.argmax(W[::-1], axis=0); h = t - k; H = W.max(axis=0); H = np.where(np.isfinite(H), H, np.nan)
        rows = np.arange(lo, t + 1)[:, None]
        Lw = np.where((rows >= h[None, :]) & np.isfinite(AL[lo:t + 1]), AL[lo:t + 1], np.inf)
        L0 = Lw.min(axis=0); l0 = t - np.argmin(Lw[::-1], axis=0); L0 = np.where(np.isfinite(L0), L0, np.nan)
        a0 = lo - ADV_WIN
        rp = np.arange(a0, t + 1)[:, None]
        Pw = np.where((rp >= (h - ADV_WIN)[None, :]) & (rp <= (h - 1)[None, :]) & np.isfinite(AL[a0:t + 1]), AL[a0:t + 1], np.inf)
        pre = Pw.min(axis=0); pre = np.where(np.isfinite(pre), pre, np.nan)
        age = t - h; depth = (H - L0) / H; c = AC[t]
        base = np.isfinite(H) & np.isfinite(L0) & np.isfinite(c) & (age >= BASE_MIN_AGE) & (age <= BASE_MAX_AGE) & (c <= H) & \
            (depth >= BASE_DMIN - 1e-12) & (depth <= BASE_DMAX + 1e-12) & np.isfinite(pre) & (pre <= (1 - ADV_DROP) * H + 1e-12)
        # right-hand side
        ma20 = np.nanmean(AC[t - 19:t + 1], axis=0); ma20_5 = np.nanmean(AC[t - 24:t - 4], axis=0); ma50 = np.nanmean(AC[t - 49:t + 1], axis=0)
        after = (rows > l0[None, :])
        rw = RET[lo:t + 1]; vw = np.where(np.isfinite(V[lo:t + 1]), V[lo:t + 1], 0.0)
        upv = np.where(after & (rw > 0), vw, 0.0).sum(axis=0); dnv = np.where(after & (rw < 0), vw, 0.0).sum(axis=0)
        rhs_parts = {"low_age": (t - l0) >= RHS_LOW_AGE, "upper": c >= L0 + RHS_UPPER * (H - L0) - 1e-12, "above20": c > ma20, "above50": c > ma50,
                     "ma20_rising": ma20 > ma20_5, "up_volume": upv > dnv}
        rhs = base.copy()
        for v in rhs_parts.values(): rhs &= v
        pdist = (H - c) / H
        # contraction sequence
        def brange(a, b):
            return np.nanmax(AH[a:b + 1], axis=0) / np.nanmin(AL[a:b + 1], axis=0) - 1
        r1, r2, r3 = brange(t - 29, t - 20), brange(t - 19, t - 10), brange(t - 9, t)
        bvol = np.nanmean(np.where((rows >= h[None, :]), V[lo:t + 1], np.nan), axis=0); v10 = np.nanmean(V[t - 9:t + 1], axis=0)
        volok = v10 < VCP_VOL * bvol; uhalf = c >= L0 + 0.5 * (H - L0) - 1e-12
        vbase = base & (age >= VCP_MIN_AGE) & volok & uhalf
        vcp2 = vbase & (r3 <= VCP_RATIO * r2 + 1e-12); vcp3 = vcp2 & (r2 <= VCP_RATIO * r1 + 1e-12)
    return {"base": base, "H": H, "h": h, "L0": L0, "l0": l0, "age": age, "depth": depth, "pre_low": pre, "rhs": rhs, "rhs_parts": rhs_parts,
            "pivot_dist": pdist, "pivot_near": base & (pdist <= PIVOT_NEAR + 1e-12), "r1": r1, "r2": r2, "r3": r3, "vcp_vol_ok": volok, "vcp_upper_half": uhalf,
            "vcp2": vcp2, "vcp3": vcp3}


# ---------------------------------------------------------------- pools, first entry, factor count
def first_entry(member, defined_from, gap=GAP):
    """T x N bool: in the pool on t and in none of t-gap..t-1, with t-gap >= defined_from (the gap evenings are known)"""
    T, N = member.shape; m = member.astype(np.int64)
    c = np.vstack([np.zeros((1, N), np.int64), np.cumsum(m, axis=0)]); out = np.zeros((T, N), bool)
    for t in range(max(defined_from + gap, gap), T):
        out[t] = member[t] & ((c[t] - c[t - gap]) == 0)
    return out


def factor_count(flags):
    return np.sum([np.asarray(f, bool).astype(int) for f in flags], axis=0)


def adr_band(adr):
    with _q():
        return np.where(np.isfinite(adr), np.digitize(adr, np.asarray(ADR_BANDS[1:-1])), -1)


# ---------------------------------------------------------------- outcomes
def outcomes(ev, AC, adr_t, t, js, H=20):
    """dict over js for evening t; caller guarantees t + H <= T - 1"""
    js = np.asarray(js, int); sl = slice(t + 1, t + H + 1)
    with _q(), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        ex = ev["expl"][sl][:, js] & ev["valid"][sl][:, js]
        r = ev["ret"][sl][:, js]; a = np.asarray(adr_t, float)
        need = np.maximum(2.5 * a, 7.0)
        c0 = AC[t, js]; mx = np.nanmax(AC[sl][:, js], axis=0); mn = np.nanmin(AC[sl][:, js], axis=0)
        return {"x10": ex[:10].any(axis=0), "x20": ex.any(axis=0), "n20": ex.sum(axis=0), "xv20": (np.isfinite(r) & (r >= need[None, :])).any(axis=0) & np.isfinite(a),
                "run20": mx >= 1.2 * c0, "runv20": np.isfinite(a) & (mx >= c0 * (1 + 6 * a / 100)), "fall20": mn <= 0.85 * c0}


# ---------------------------------------------------------------- standing buy-stop
def standing_order(AO, AH, AL, AC, t, js, trig, adr_t, look, valid=VALID):
    """returns dict over js: filled, d (fill session, -1), entry, stop, working_days, expired. Pure on the arrays passed."""
    js = np.asarray(js, int); n = js.size; T = AC.shape[0]
    trig = np.asarray(trig, float); adr_t = np.asarray(adr_t, float)
    filled = np.zeros(n, bool); d_ = np.full(n, -1); entry = np.full(n, np.nan); stop = np.full(n, np.nan); work = np.zeros(n, int)
    with _q(), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for d in range(t + 1, min(T, t + valid + 1)):
            st_raw = np.nanmin(AL[d - look:d, js], axis=0)
            st, _, too_wide, _ = A.apply_bounds(trig, st_raw, adr_t)
            working = ~filled & np.isfinite(trig) & np.isfinite(st) & np.isfinite(adr_t) & ~too_wide & (st < trig)
            work += working
            o, h, l, c = AO[d, js], AH[d, js], AL[d, js], AC[d, js]
            f = working & np.isfinite(o) & np.isfinite(h) & np.isfinite(c) & (h >= trig) & (h > l)
            entry = np.where(f, np.maximum(trig, o), entry); stop = np.where(f, st, stop); d_ = np.where(f, d, d_); filled |= f
    complete = (t + valid) <= T - 1
    return {"filled": filled, "d": d_, "entry": entry, "stop": stop, "working_days": work, "expired": ~filled & complete, "window_complete": complete}


def trig_bs20(AH, t, js):
    with _q(), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmax(AH[t - 19:t + 1, js], axis=0) * TRIG_X


def trig_pivot(H):
    return np.asarray(H, float) * TRIG_X


# ---------------------------------------------------------------- one evening's flags (shared by the study and the nightly builder)
class Ctx: pass


def context(P, Xc, deals=(), insider=()):
    """whole-panel arrays the flags need. Xc = explosion_core.precompute(P, events(P)). deals / insider = rows of the feed files."""
    C = Ctx(); C.M = moving_average(P.AC); C.stage, C.slope, C.since, C.cens = stages(P.AC, C.M)
    C.c10, C.cacc, C.TK = Xc.c10, Xc.cacc, Xc.TK; C.cdq, C.cv = deliv_share_cum(P.DQ, P.V)
    idx = {s: j for j, s in enumerate(P.syms)}; T, N = P.T, P.N
    C.PD = pd_flags(deals, P.dates, idx, T, N, INST_CLASSES); C.PD_DII = pd_flags(deals, P.dates, idx, T, N, DII_CLASSES)
    C.PD_FII = pd_flags(deals, P.dates, idx, T, N, FII_CLASSES); C.PI = pi_flags(insider, P.dates, idx, T, N)
    dd = sorted(r["date"] for r in deals if r.get("date")); fd = sorted(r["filed_date"] for r in insider if r.get("filed_date"))
    C.deals_first = dd[0] if dd else None; C.deals_last = dd[-1] if dd else None; C.ins_first = fd[0] if fd else None; C.ins_last = fd[-1] if fd else None
    k0 = date_to_session(P.dates, C.deals_first) if C.deals_first else None; i0 = date_to_session(P.dates, C.ins_first) if C.ins_first else None
    C.pd_from = (k0 + PD_WIN - 1) if k0 is not None else T; C.pi_from = (i0 + PD_WIN - 1) if i0 is not None else T
    return C


T_STAGE0 = MA_N - 1 + SLOPE_LAG       # 189: first evening the stage can be defined
FLAGS = ("S1", "S2E", "S2L", "S3", "S4", "STAGE12", "STAGE_ANY", "C0", "C1", "C3", "C1or3", "RESTING", "C3R", "C13R", "PP", "PD", "PD_DII", "PD_FII",
         "PDorPP", "PI", "ADR4", "ADR5", "BASE", "RHS", "VCP2", "VCP3", "PIVOT_NEAR", "TIGHT3")
FEED_FLAGS = {"PD": "pd_from", "PD_DII": "pd_from", "PD_FII": "pd_from", "PDorPP": "pd_from", "PI": "pi_from"}


def evening_flags(P, t, S, U, C, Xc=None):
    """dict flag -> bool array over N on evening t, every flag already AND the evening's universe U. Also returns the base features."""
    st = C.stage[t]; n10 = n10_prior(C.c10, t); cc = char_class(n10); rest = resting(C.c10, t)
    acc, ds, tk, score = pp_parts(t, C.cacc, C.cdq, C.cv, C.TK); pp = score >= 2
    bf = base_features(P.AH, P.AL, P.AC, P.V, P.RET, t)
    with _q():
        adr = S["adr"]
        f = {"S1": st == 0, "S2E": st == 1, "S2L": st == 2, "S3": st == 3, "S4": st == 4, "STAGE12": (st == 0) | (st == 1), "STAGE_ANY": (st >= 0) & (st <= 2),
             "C0": cc == 0, "C1": cc == 1, "C3": cc == 3, "C1or3": cc >= 1, "RESTING": rest, "C3R": (cc == 3) & rest, "C13R": (cc >= 1) & rest,
             "PP": pp, "PD": C.PD[t], "PD_DII": C.PD_DII[t], "PD_FII": C.PD_FII[t], "PDorPP": C.PD[t] | pp, "PI": C.PI[t],
             "ADR4": np.isfinite(adr) & (adr >= 4), "ADR5": np.isfinite(adr) & (adr >= 5), "BASE": bf["base"], "RHS": bf["rhs"], "VCP2": bf["vcp2"], "VCP3": bf["vcp3"],
             "PIVOT_NEAR": bf["pivot_near"], "TIGHT3": np.isfinite(S["coil"]) & (S["coil"] < 1)}
    f = {k: np.asarray(v, bool) & U for k, v in f.items()}
    extra = {"n10": n10, "pp_acc": acc & U, "pp_ds": ds & U, "pp_tk": tk & U, "pp_score": score, "base": bf}
    return f, extra


def flag_from(name, C):
    return getattr(C, FEED_FLAGS[name]) if name in FEED_FLAGS else T_STAGE0


# pools: name -> (flags ANDed, group, words). Fixed in the orchestrator's brief.
POOLS = {}
for _f, _w in (("STAGE12", "stage 1 or early stage 2"), ("STAGE_ANY", "stage 1, early or late stage 2"), ("S1", "stage 1 base"), ("S2E", "early stage 2"),
               ("S2L", "late stage 2"), ("C3", "3+ days of +10% in the prior 250"), ("C1or3", "1+ days of +10% in the prior 250"), ("RESTING", "no +10% day in the last 5 sessions"),
               ("C3R", "C3 and resting"), ("C13R", "C1 or C3, and resting"), ("PP", "tape-presence proxy score 2+"), ("PD", "institutional bulk/block net buyer in 60 sessions"),
               ("PD_DII", "PD, domestic institutions (mutual funds, insurers, banks)"), ("PD_FII", "PD, foreign portfolio investors"), ("PDorPP", "PD or PP"),
               ("PI", "insider / promoter market purchase filed in 60 sessions"), ("ADR4", "normal daily range 4%+"), ("ADR5", "normal daily range 5%+"),
               ("BASE", "inside a base after an advance"), ("RHS", "valid right-hand side of a base (= SETUP_RHS: RHS requires BASE)"),
               ("VCP2", "two contractions inside a base (= SETUP_VCP: VCP2 requires BASE)"), ("VCP3", "three contractions inside a base"),
               ("PIVOT_NEAR", "in a base, within 5% of its high"), ("TIGHT3", "reference: 3-day span under 1 normal day")):
    POOLS[_f] = ((_f,), "single", _w)
POOLS.update({
    "PAIR_STAGE_CHAR": (("STAGE12", "C3R"), "pair", "stage 1/2E + character (C3, resting)"),
    "PAIR_STAGE_PP": (("STAGE12", "PP"), "pair", "stage 1/2E + presence proxy"),
    "PAIR_CHAR_PP": (("C3R", "PP"), "pair", "character (C3, resting) + presence proxy"),
    "OWNER_COMBO": (("STAGE12", "C3R", "PP"), "combo", "PRIMARY: (S1 or S2E) AND C3 AND RESTING AND PP"),
    "OC_S2L": (("STAGE_ANY", "C3R", "PP"), "variant", "OWNER_COMBO with late stage 2 allowed"),
    "OC_C13": (("STAGE12", "C13R", "PP"), "variant", "OWNER_COMBO with C1 or C3"),
    "OC_PD": (("STAGE12", "C3R", "PD"), "variant", "OWNER_COMBO with real deals (PD) instead of PP (short window)"),
    "OC_PDorPP": (("STAGE12", "C3R", "PDorPP"), "variant", "OWNER_COMBO with PD or PP (short window)"),
    "OC_PI": (("STAGE12", "C3R", "PP", "PI"), "variant", "OWNER_COMBO and an insider purchase (short window)"),
    "SETUP_BOTH": (("BASE", "RHS", "VCP2"), "setup", "base, right side and two contractions"),
    "FULL_A": (("STAGE_ANY", "ADR4", "C3", "BASE", "RHS"), "full", "stage 1/2, ADR 4%+, C3, base, right side"),
    "FULL_B": (("STAGE_ANY", "ADR4", "C3", "BASE", "RHS", "PP"), "full", "FULL_A and PP: the owner's whole list"),
    "FULL_VCP": (("STAGE_ANY", "ADR4", "C3", "BASE", "VCP2"), "full", "stage 1/2, ADR 4%+, C3, base, two contractions"),
})
for _p in ("RHS", "VCP2", "SETUP_BOTH", "FULL_A", "FULL_B", "FULL_VCP"):
    POOLS[_p + "_PN"] = (tuple(dict.fromkeys(POOLS[_p][0] + ("PIVOT_NEAR",))), "pivot_near", POOLS[_p][2] + ", within 5% of the base high")
COUNT_FLAGS = ("STAGE_ANY", "ADR4", "C3", "PP", "BASE", "RHS", "VCP2")
BASE_FLAGS = ("BASE", "RHS", "VCP2", "VCP3", "PIVOT_NEAR")


def pool_member(flags, name):
    m = None
    for f in POOLS[name][0]:
        m = flags[f].copy() if m is None else (m & flags[f])
    return m


def pool_from(name, C):
    return max(flag_from(f, C) for f in POOLS[name][0])
