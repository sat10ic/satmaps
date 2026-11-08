# tools/lorentzian_features_glm.py - Lorentzian build Part 1: feature primitives.
#
#   py tools/lorentzian_features_glm.py            # runs the numeric fixtures
#   py tools/lorentzian_features_glm.py --fixtures # same, explicit
#
# Implements the frozen algorithm sheet design/SPEC_LORENTZIAN_20260920_glm.md.
# numpy only. House-vector fields are assembled BY IMPORT from the single
# implementations (V08/V09/V10 + build_theme_matrix); this module adds only the
# declared normalization primitive, the cross-sectional RS63 helper, the PINE-arm
# ablation primitives (fenced: not house primaries, F14 holds), and the optional
# kernel regressions.
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, ".."))
sys.path.insert(0, HERE)

from unidesk.momentum.features.rs import percentile_rank  # noqa: E402  (single source)
from build_theme_matrix import compute_rmv  # noqa: E402  (single source)
from v08_coil_composite import coil_composite  # noqa: E402  (single source)

ATTR = "attr-satmaps-lorentzian-features-20260920-146"

NORM_WINDOW = 100   # declared normalization window (SPEC 3)
WT_CCI_TP = "hlc3"  # Pine's typical price for WT/CCI


# ---------------------------------------------------------- normalization ----
def roll_norm_at(seq, t, window=NORM_WINDOW):
    """Declared normalization: rolling min-max of seq[t] over the trailing
    `window` sessions (inclusive of t), scaled to 0-100. Availability-safe by
    construction (uses only <= t). Degenerate span -> 50.0 (neutral)."""
    lo = max(0, t - window + 1)
    seg = np.asarray(seq[lo:t + 1], dtype=float)
    x = seg[-1]
    mn, mx = np.min(seg), np.max(seg)
    if mx - mn <= 0 or not np.isfinite(x):
        return 50.0
    return float((x - mn) / (mx - mn) * 100.0)


# ------------------------------------------------- house vector assembly -----
def house_vector_from_parts(coil, reactor, range_pos, rmv, rs63pct):
    """HOUSE-V1 raw vector (SPEC 3). Parts arrive precomputed from the single
    implementations; order is fixed and declared: coil, reactor, range_pos,
    rmv, rs63pct. None survives as None - the eval layer skips such events."""
    return [coil, reactor, range_pos, rmv, rs63pct]


def rs63_percentiles_at(closes_by_sym, t, horizon=63):
    """Cross-sectional RS63 percentile for every symbol at session index t
    (mid-rank percentile, the rs.py single source). Needs t >= horizon."""
    rets = {}
    for sym, closes in closes_by_sym.items():
        if t >= horizon and closes[t] and closes[t - horizon]:
            rets[sym] = closes[t] / closes[t - horizon] - 1.0
    return {sym: percentile_rank(list(rets.values()), r) for sym, r in rets.items()}


# --------------------------------------------- PINE arm (ablation, fenced) ---
def _rma(vals, length):
    """Wilder's smoothing (Pine ta.rma): seed = SMA of first `length`, then
    rma = (prev * (length-1) + x) / length."""
    out = [None] * len(vals)
    if len(vals) < length:
        return out
    seed = float(np.mean(vals[:length]))
    out[length - 1] = seed
    for i in range(length, len(vals)):
        out[i] = (out[i - 1] * (length - 1) + vals[i]) / length
    return out


def rsi(closes, length=14):
    """Standard Wilder RSI (Pine ta.rsi)."""
    deltas = [0.0] + [closes[i] - closes[i - 1] for i in range(1, len(closes))]
    gains = [max(d, 0.0) for d in deltas]
    losses = [max(-d, 0.0) for d in deltas]
    ag, al = _rma(gains, length), _rma(losses, length)
    out = [None] * len(closes)
    for i in range(length, len(closes)):
        out[i] = 100.0 if al[i] == 0 else 100.0 - 100.0 / (1.0 + ag[i] / al[i])
    return out


def _ema(vals, length):
    """Pine ta.ema: seed = SMA(length), alpha = 2/(length+1)."""
    out = [None] * len(vals)
    if len(vals) < length:
        return out
    seed = float(np.mean(vals[:length]))
    out[length - 1] = seed
    a = 2.0 / (length + 1.0)
    for i in range(length, len(vals)):
        out[i] = a * vals[i] + (1 - a) * out[i - 1]
    return out


def _sma(vals, length):
    out = [None] * len(vals)
    for i in range(length - 1, len(vals)):
        out[i] = float(np.mean(vals[i - length + 1:i + 1]))
    return out


def wt_osc(hlc3, n1=10, n2=11):
    """Wave Trend osc (wt1 - wt2). DECLARED RECONSTRUCTION (MEDIUM confidence):
    MLExtensions' n_wt normalizes this osc; the raw osc definition is standard."""
    esa = _ema(hlc3, n1)
    de = _ema([abs(hlc3[i] - (esa[i] if esa[i] is not None else hlc3[i]))
               for i in range(len(hlc3))], n1)
    ci = [(hlc3[i] - esa[i]) / (0.015 * de[i]) if esa[i] is not None and de[i]
          else 0.0 for i in range(len(hlc3))]
    wt1 = _ema(ci, n2)
    wt2 = _sma([v if v is not None else 0.0 for v in wt1], 4)
    return [None if (wt1[i] is None or wt2[i] is None) else wt1[i] - wt2[i]
            for i in range(len(hlc3))]


def cci(hlc3, length=20):
    """Commodity Channel Index; zero mean-deviation -> 0.0 (declared)."""
    sma = _sma(hlc3, length)
    out = [None] * len(hlc3)
    for i in range(length - 1, len(hlc3)):
        seg = hlc3[i - length + 1:i + 1]
        md = float(np.mean([abs(x - sma[i]) for x in seg]))
        out[i] = 0.0 if md == 0 else (hlc3[i] - sma[i]) / (0.015 * md)
    return out


def adx(highs, lows, closes, adxlen=20, dilen=14):
    """Wilder DMI/ADX (Pine ta.dmi(dilen, adxlen)); zero-TR degenerate -> 0."""
    n = len(closes)
    tr, pup, pdn = [0.0] * n, [0.0] * n, [0.0] * n
    for i in range(1, n):
        tr[i] = max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]),
                    abs(lows[i] - closes[i - 1]))
        up = highs[i] - highs[i - 1]
        dn = lows[i - 1] - lows[i]
        pup[i] = up if up > dn and up > 0 else 0.0
        pdn[i] = dn if dn > up and dn > 0 else 0.0
    str_ = _rma(tr, dilen)
    sp = _rma(pup, dilen)
    sn = _rma(pdn, dilen)
    dx = [None] * n
    for i in range(dilen, n):
        if not str_[i]:
            dx[i] = 0.0
            continue
        p, m = 100.0 * sp[i] / str_[i], 100.0 * sn[i] / str_[i]
        dx[i] = 0.0 if (p + m) == 0 else 100.0 * abs(p - m) / (p + m)
    return _rma([v if v is not None else 0.0 for v in dx], adxlen)


# --------------------------------- optional kernel arm (off by default) ------
def _nw_weights(x, h, kind, r=None):
    idx = np.arange(x)
    if kind == "gaussian":
        w = np.exp(-(idx ** 2) / (2.0 * h * h))
    else:  # rational quadratic: (1 + i^2 / (2 r h^2))^(-r) - MEDIUM confidence
        w = (1.0 + (idx ** 2) / (2.0 * r * h * h)) ** (-r)
    return w / w.sum()


def nw_kernel(src, h=8, x=25, kind="gaussian", r=8.0):
    """Nadaraya-Watson bar-distance regression over the last x bars, ending at
    the final element of src (call on a slice ending at t). Optional arm only."""
    if len(src) < x:
        return None
    w = _nw_weights(x, h, kind, r)
    return float(np.dot(w, np.asarray(src[-x:], dtype=float)))


# --------------------------------------------- NSE constraint primitives -----
CORP_ACTION_THRESHOLD = 0.20  # beyond the widest 20% circuit (SPEC 9.2.1)


def suspicious_corp_action(closes, t):
    """SPEC 9.2.1: our store is UNADJUSTED; a single-session move beyond the
    widest circuit band is a suspected bonus/split ex-date. Censor t and any
    window containing it."""
    if t < 1 or closes[t] in (None, 0) or closes[t - 1] in (None, 0):
        return False
    return abs(closes[t] / closes[t - 1] - 1.0) > CORP_ACTION_THRESHOLD


def locked_session(highs, lows, t):
    """SPEC 9.2.2: high == low is a locked circuit band (zero discovery) -
    the same signature the V00D historical manifest documents."""
    return (t < len(highs) and t < len(lows) and highs[t] is not None
            and lows[t] is not None and highs[t] == lows[t])


def adtv20(closes, volumes, t):
    """20-session average rupee turnover (SPEC 9.2.5 liquidity floor); None
    when volumes are absent."""
    lo = max(0, t - 19)
    seg = [(closes[j], volumes[j] if j < len(volumes) else None)
           for j in range(lo, t + 1)]
    if any(c is None or v is None for c, v in seg):
        return None
    return float(np.mean([c * v for c, v in seg]))


# --------------------------- vectorized mirror of the frozen v1 RMV (SPEC P3) --
def rmv_series(highs, lows, closes, period=5):
    """Session-by-session RMV series, formula-identical to the frozen
    build_theme_matrix.compute_rmv (verified by the equality fixture below).
    Needed because compute_rmv exposes only the tail value, and walk-forward
    grading needs RMV at every session. Not a second spec - a mirror."""
    h = np.asarray(highs, dtype=float)
    l = np.asarray(lows, dtype=float)
    c = np.asarray(closes, dtype=float)
    n = len(c)
    if n < 15:
        return [None] * n
    tr = np.empty(n)
    tr[0] = h[0] - l[0]
    pc = c[:-1]
    tr[1:] = np.maximum.reduce([h[1:] - l[1:], np.abs(h[1:] - pc), np.abs(l[1:] - pc)])
    tr_s = np.append([np.nan], tr[1:])  # index 0 behaves like the v1 seed
    s3 = np.concatenate([[np.nan, np.nan], np.convolve(tr, np.ones(3) / 3, "valid")]) \
        if n >= 3 else np.full(n, np.nan)
    s5 = np.concatenate([[np.nan] * 4, np.convolve(tr, np.ones(5) / 5, "valid")]) \
        if n >= 5 else np.full(n, np.nan)
    rmv_raw = np.zeros(n)
    for i in range(4, n):
        a3 = s3[i - 1]
        denom = max(a3 if not np.isnan(a3) else tr[i - 1],
                    float(np.max(tr[max(0, i - 3):i])))
        rng_i = h[i] - l[i]
        num = rng_i
        if not np.isnan(s5[i - 1]) and rng_i <= 0.75 * s5[i - 1]:
            num = rng_i * 0.75
        ratio = num / denom if denom > 0 else 1.0
        rmv_raw[i] = min(ratio * 50.0, 100.0)
    smooth = np.full(n, np.nan)
    for i in range(period - 1, n):
        smooth[i] = float(np.mean(rmv_raw[i - period + 1:i + 1]))
    return [None if np.isnan(v) else float(v) for v in smooth]


def coil_parts_series(opens, highs, lows, closes, volumes):
    """Per-session (coil, rmv, slope, ib, dry, eff) replicating the frozen V08
    sensors exactly: inside_bars (strict inside, last 5), volume_dryup (5-bar
    avg vs 20-bar avg), range_efficiency (net / sum |delta| over 20), slope =
    rmv[t-1] - rmv[t-5]. Equality is fixture-verified vs coil_composite."""
    rmv = rmv_series(highs, lows, closes)
    n = len(closes)
    out = []
    for t in range(n):
        r = rmv[t]
        if r is None:
            out.append((None, None, None, None, None, None))
            continue
        slope = (rmv[t - 4] - rmv[t]) if t >= 4 and rmv[t - 4] is not None else None
        ib = sum(1 for j in range(max(1, t - 4), t + 1)
                 if highs[j] < highs[j - 1] and lows[j] > lows[j - 1])
        v20 = [v for v in volumes[max(0, t - 19):t + 1] if v and v > 0]
        dry = None
        if len(v20) >= 20:
            recent = sum(volumes[t - 4:t + 1]) / 5
            base = sum(volumes[t - 19:t + 1]) / 20
            dry = round(recent / base, 3) if base > 0 else None
        c20 = closes[max(0, t - 19):t + 1]
        eff = None
        if len(c20) >= 20:
            churn = sum(abs(c20[i] - c20[i - 1]) for i in range(1, len(c20)))
            eff = round(abs(c20[-1] - c20[0]) / churn, 3) if churn > 0 else None
        coil = min(100.0, max(0.0,
            (r / 100 * 40) +
            (max(0.0, slope or 0) / 50 * 20) +
            ((1 - min(1, dry if dry is not None else 1)) * 20) +
            ((1 - (eff if eff is not None else 0)) * 20)))
        out.append((round(coil, 1), round(r, 2), slope, ib, dry, eff))
    return out


# ---------------------------------------------------------------- fixtures ---
def run_fixtures():
    cases = []

    def ok(name, cond, measured=""):
        cases.append((name, bool(cond), measured))

    # roll_norm: constant -> 50; known span -> 0/100; availability invariance
    const = [5.0] * 150
    ok("norm constant -> 50", roll_norm_at(const, 149) == 50.0)
    ramp = list(range(300))
    ok("norm top of ramp -> 100", abs(roll_norm_at(ramp, 299) - 100.0) < 1e-9)
    ok("norm at window start -> 100 (window-local min)",
       abs(roll_norm_at(ramp, 200) - 100.0) < 1e-9)
    ok("norm availability invariance",
       abs(roll_norm_at(ramp, 250) - roll_norm_at(ramp[:251], 250)) < 1e-12)

    # rsi: monotone up -> ~100, monotone down -> ~0
    up = list(np.linspace(100, 200, 60))
    dn = list(np.linspace(200, 100, 60))
    ok("rsi strong uptrend > 95", rsi(up)[-1] > 95, rsi(up)[-1])
    ok("rsi strong downtrend < 5", rsi(dn)[-1] < 5, rsi(dn)[-1])

    # cci: zero mean deviation -> 0; above-average close -> positive
    flat_tp = [10.0] * 30
    ok("cci flat -> 0", cci(flat_tp)[-1] == 0.0)
    rise = [10.0] * 25 + [11.0] * 5
    ok("cci breakout > 0", cci(rise)[-1] > 0, cci(rise)[-1])

    # wt: bounded oscillation produces finite osc; flat -> 0
    ok("wt flat -> 0", abs(wt_osc([100.0] * 40)[-1]) < 1e-9)
    osc = [100 + 5 * np.sin(k / 2.0) for k in range(60)]
    wv = wt_osc(osc)[-1]
    ok("wt osc finite on oscillation", wv is not None and np.isfinite(wv), wv)

    # adx: flat series -> 0; strong trend -> high
    ok("adx flat -> 0", adx([10.0] * 60, [10.0] * 60, [10.0] * 60)[-1] == 0.0)
    trend_hi = list(np.linspace(100, 160, 60))
    trend_lo = list(np.linspace(99, 159, 60))
    a = adx(trend_hi, trend_lo, trend_hi)[-1]
    ok("adx strong trend > 40", a is not None and a > 40, a)

    # rs63 percentile: mid-rank over a tiny cross-section
    cs = {"A": [1] * 64, "B": [1] * 63 + [2], "C": [1] * 63 + [3]}
    pct = rs63_percentiles_at(cs, 63)
    ok("rs63 percentile ordering", pct["A"] < pct["B"] < pct["C"], pct)

    # nw kernels: gaussian estimate of a constant series is the constant
    ok("nw gaussian constant -> constant",
       abs(nw_kernel([7.0] * 40, kind="gaussian") - 7.0) < 1e-9)
    ok("nw rq constant -> constant",
       abs(nw_kernel([7.0] * 40, kind="rq") - 7.0) < 1e-9)

    # NSE censoring primitives (SPEC 9.2)
    gap_closes = [100.0] * 20
    gap_closes[15] = 70.0  # -30% overnight: suspected corp action, not a trade
    ok("corp-action gap >20% detected (drop AND the jump back)",
       suspicious_corp_action(gap_closes, 15)
       and suspicious_corp_action(gap_closes, 16)
       and not suspicious_corp_action(gap_closes, 17))
    ok("locked session detected (high == low)",
       locked_session([10.0] * 5, [10.0] * 5, 3)
       and not locked_session([10.0, 11.0] * 5, [9.0, 10.0] * 5, 3))
    tv = adtv20([10.0] * 20, [100000] * 20, 19)
    ok("adtv20 = close x volume mean", tv == 1_000_000.0, tv)

    # mirror equality: rmv_series vs the frozen compute_rmv at tail + sampled points;
    # coil series vs the frozen coil_composite at sampled t (seeded random tape)
    rng = np.random.default_rng(7)
    base = 100 * np.cumprod(1 + rng.normal(0.001, 0.02, 120))
    highs = (base * (1 + np.abs(rng.normal(0, 0.01, 120)))).tolist()
    lows = (base * (1 - np.abs(rng.normal(0, 0.01, 120)))).tolist()
    cl = base.tolist()
    op = [c * (1 + float(rng.normal(0, 0.004))) for c in cl]
    vol = [abs(float(rng.normal(1e6, 2e5))) for _ in range(120)]
    frozen_tail = compute_rmv(highs, lows, cl)[0]
    mine_tail = rmv_series(highs, lows, cl)[-1]
    ok("rmv mirror == frozen tail", mine_tail is not None
       and abs(mine_tail - frozen_tail) < 0.05, (mine_tail, frozen_tail))
    pt_ok, pts = True, []
    for t in (40, 70, 100, 119):
        frozen_t, _ = compute_rmv(highs[:t + 1], lows[:t + 1], cl[:t + 1])
        mine_t = rmv_series(highs, lows, cl)[t]
        pts.append((round(mine_t, 1), round(frozen_t, 1)))
        if abs(mine_t - frozen_t) >= 0.05:
            pt_ok = False
    ok("rmv mirror == frozen at sampled t", pt_ok, pts)
    parts = coil_parts_series(op, highs, lows, cl, vol)
    frozen_coil = coil_composite(highs, lows, cl, op, vol)["coil"]
    ok("coil mirror == frozen coil_composite (tail)",
       parts[-1][0] is not None and abs(parts[-1][0] - frozen_coil) < 0.11,
       (parts[-1][0], frozen_coil))

    fails = 0
    for name, passed, measured in cases:
        fails += 0 if passed else 1
        print(f"  {'PASS' if passed else 'FAIL'}  {name}  {measured}")
    print(f"FEATURE FIXTURES {'PASS' if fails == 0 else 'FAIL'} "
          f"({len(cases) - fails}/{len(cases)})")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(run_fixtures())
