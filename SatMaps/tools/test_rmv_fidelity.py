#!/usr/bin/env python3
"""RMV fidelity fixtures — build_theme_matrix.compute_rmv / compute_rmv_series / extract_tight_zones.

Standalone + deterministic: no data store, no bhavcopy, no network. Every fixture is hand-built
OHLC arithmetic with an exact expected value.

PINE SPEC SOURCE (cited per fixture group): indicators/30_volatility/rmv.txt
  * lines 33-43   — input defaults: atrLen=3, absTightAtrLen=5, absTightMult=0.75, closePosThreshold=50
  * lines 149-206 — "CORE CALCULATION": numerator selection (153-185), prior-bar denominator
                    (187-189), epsilon + ratio cap (191-193), SMA smoothing (195-196)
  * lines 50-57   — "GROUP 2 — Thresholds & zones": veryTight=10, tight=15, warm=20
  * lines 14-18   — header reading guide: <=20 very tight · ~50 neutral · >=75 expansion · 100 capped
  * lines 79-80   — GROUP 4: smoothed line below the tight level = *structural* tightness
  * line 263      — A+ gate: rmv <= tightLevel
  * lines 299-302 — smoothed RMV line is always drawn from rmvSmooth = ta.sma(rmv, smoothLen)

Usage:  python tools/test_rmv_fidelity.py     (exit 0 = all PASS, exit 1 = at least one FAIL)
"""
from __future__ import annotations

import datetime as dt
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import build_theme_matrix as b  # noqa: E402

# ─────────────────────────────────────────────────────────────────────────────
# harness
# ─────────────────────────────────────────────────────────────────────────────
FAILURES: list[str] = []
CHECKS = 0


def check(name: str, ok: bool, detail: str = "") -> None:
    global CHECKS
    CHECKS += 1
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  |  {detail}" if detail else ""))
    if not ok:
        FAILURES.append(name)


def approx(a, expected, tol: float = 1e-6) -> bool:
    return a is not None and math.isfinite(float(a)) and abs(float(a) - expected) <= tol


def build(rows: list[tuple[float, float, float, float]],
          start: dt.date = dt.date(2026, 1, 5)) -> dict:
    """rows = [(open, high, low, close), ...] (oldest → newest) → parallel OHLC + date arrays."""
    o = [r[0] for r in rows]
    h = [r[1] for r in rows]
    l = [r[2] for r in rows]
    c = [r[3] for r in rows]
    dates = [start + dt.timedelta(days=i) for i in range(len(rows))]
    return {"opens": o, "highs": h, "lows": l, "closes": c, "dates": dates}


# ─────────────────────────────────────────────────────────────────────────────
# uniform fixtures (whole series shares one bar design → clean, exact math)
# ─────────────────────────────────────────────────────────────────────────────
# FLAT: range 1.00, body 0.00, true range 1.00 → denominator 1.00, ratio 1.00 → RMV 50
#   pine line 17: "RMV ≈ 50 → neutral (today equals the baseline)"; openPos = closePos = 50.0,
#   so pine's strict "> 50" rejection test stays FALSE and the numerator is RANGE (line 185).
FLAT_BAR = (100.50, 101.00, 100.00, 100.50)
# REJECT: range 1.00, body 0.25 (exact in binary), openPos 75 > 50 and closePos 100 > 50
#   → pine line 183-184 strongOC; numerator = BODY → ratio 0.25 → RMV 12.5 (range would be 50).
REJECT_BAR = (100.75, 101.00, 100.00, 101.00)
# REJECT_15: body 0.30 → numerator BODY → RMV 15.0 exactly (the tight-level boundary).
REJECT_15 = (100.70, 101.00, 100.00, 101.00)
# REJECT_10: body 0.20 → numerator BODY → RMV 10.0 exactly (the very-tight boundary).
REJECT_10 = (100.60, 101.00, 100.00, 100.80)
# REJECT_16: body 0.32 → numerator BODY → RMV 16.0 (just above tight).
REJECT_16 = (100.68, 101.00, 100.00, 101.00)

N = 20  # every fixture carries ≥ 15 bars (module warmup floor) plus SMA(5) headroom

flat = build([FLAT_BAR] * N)
reject = build([REJECT_BAR] * N)

# ─────────────────────────────────────────────────────────────────────────────
# GROUP 1 — numerator selection  (pine "CORE CALCULATION", lines 153-185)
# ─────────────────────────────────────────────────────────────────────────────
raw_flat = b.compute_rmv_raw_series(flat["opens"], flat["highs"], flat["lows"], flat["closes"])
check("G1.raw-series shape = bar count, None before warmup (pine: ta.atr(3)[1] is na early)",
      len(raw_flat) == N and all(v is None for v in raw_flat[:3]) and all(v is not None for v in raw_flat[3:]),
      f"len={len(raw_flat)} head={raw_flat[:4]}")

# pine lines 185/193: numerator = RANGE → ratio 1.0 → min(1.0*50, 100) = 50.0 (neutral)
check("G1.numerator = RANGE for an ordinary bar (neutral 50)", approx(raw_flat[-1], 50.0),
      f"raw[-1]={raw_flat[-1]!r}")

# pine lines 181-185: abs-tight gate. Prefix ranges 2.00 → ATR(5)[1] = 2.00, so a 1.00-range bar
# qualifies (1.00 <= 0.75 * 2.00). open/close are NOT both in the top half, so only the
# absolute-tightness branch can fire; numerator must be BODY 0.50 → 0.50/2.00*50 = 12.5.
# (RANGE would give 25.0; the old range*0.75 approximation gave 18.75.)
tight_rows = [(101.00, 102.00, 100.00, 101.00)] * 15 + [(100.10, 101.00, 100.00, 100.60)]
tight = build(tight_rows)
raw_tight = b.compute_rmv_raw_series(tight["opens"], tight["highs"], tight["lows"], tight["closes"])
check("G1.numerator = BODY for an abs-tight bar (range <= 0.75*ATR(5)[1])",
      approx(raw_tight[-1], 12.5), f"raw[-1]={raw_tight[-1]!r}, expected 12.5 (RANGE would be 25.0)")

# pine lines 183-184: rejection bar — openPos 75 and closePos 100, both > 50 → numerator = BODY.
raw_reject = b.compute_rmv_raw_series(reject["opens"], reject["highs"], reject["lows"], reject["closes"])
check("G1.numerator = BODY for a rejection bar (open AND close in the top half)",
      approx(raw_reject[-1], 12.5), f"raw[-1]={raw_reject[-1]!r}, expected 12.5 (RANGE would be 50.0)")

# pine line 183: the test is strictly "> threshold" — openPos = closePos = 50.0 is NOT a rejection.
raw_flat50 = b.compute_rmv_raw_series(flat["opens"], flat["highs"], flat["lows"], flat["closes"])
check("G1.rejection rule is strict (> 50, not >=): openPos = closePos = 50 → RANGE",
      approx(raw_flat50[-1], 50.0), f"raw[-1]={raw_flat50[-1]!r}")

# pine lines 177-178 + 191-193: zero-range day — rangeSafe = max(range, mintick) keeps the
# position math finite and epsilon = max(0.001, close*0.0001) guards the ratio. No crash.
zero_rows = [(100.0, 100.0, 100.0, 100.0)] * N
zero = build(zero_rows)
z_val, z_tight = b.compute_rmv(zero["highs"], zero["lows"], zero["closes"], period=5, opens=zero["opens"])
check("G1.zero-range day: no crash, epsilon-guarded ratio → 0.0 and tight",
      approx(z_val, 0.0, tol=1e-9) and z_tight is True, f"value={z_val!r} tight={z_tight!r}")

# ─────────────────────────────────────────────────────────────────────────────
# GROUP 2 — prior-bar denominator, today EXCLUDED  (pine lines 187-189)
# ─────────────────────────────────────────────────────────────────────────────
# 19 flat bars (range 1.00 → ATR(3)[1] = 1.00, MAX(H-L,3)[1] = 1.00) + one big bar whose range is
# 1.60 and whose BODY is 0 → numerator = RANGE 1.60, denominator must stay 1.00 → 1.60*50 = 80.0.
# If today leaked into the baseline the denominator would be >= 1.60 → <= 50.0.
big_rows = [FLAT_BAR] * 19 + [(100.80, 101.60, 100.00, 100.80)]
big = build(big_rows)
raw_big = b.compute_rmv_raw_series(big["opens"], big["highs"], big["lows"], big["closes"])
check("G2.denominator excludes today (huge today cannot inflate its own baseline)",
      approx(raw_big[-1], 80.0), f"raw[-1]={raw_big[-1]!r}, expected 80.0 (today-inclusive ~50.0)")

huge_rows = [FLAT_BAR] * 19 + [(100.80, 110.00, 100.00, 100.80)]
huge = build(huge_rows)
raw_huge = b.compute_rmv_raw_series(huge["opens"], huge["highs"], huge["lows"], huge["closes"])
check("G2.denominator excludes today even for a 10.0-range bar (baseline stays 1.00 → capped)",
      approx(raw_huge[-1], 100.0), f"raw[-1]={raw_huge[-1]!r}, expected 100.0")

# ─────────────────────────────────────────────────────────────────────────────
# GROUP 3 — ratio cap at 100  (pine line 193: min(ratio * 50, 100))
# ─────────────────────────────────────────────────────────────────────────────
# range 4.00 vs prior baseline 1.00 → ratio 4.0 → 200 uncapped, 100 by the cap.
cap_rows = [FLAT_BAR] * 19 + [(100.50, 104.50, 100.00, 100.50)]
cap = build(cap_rows)
raw_cap = b.compute_rmv_raw_series(cap["opens"], cap["highs"], cap["lows"], cap["closes"])
check("G3.ratio cap: ratio 4.0 is capped at exactly 100", approx(raw_cap[-1], 100.0, tol=1e-9),
      f"raw[-1]={raw_cap[-1]!r}, expected 100.0")
check("G3.cap never exceeded anywhere in a series", all(v is None or v <= 100.0 for v in raw_cap + raw_huge),
      f"max={max(v for v in raw_cap + raw_huge if v is not None)!r}")

# ─────────────────────────────────────────────────────────────────────────────
# GROUP 4 — SMA(5) smoothing  (pine lines 76-80, 195-196, 299-302)
# ─────────────────────────────────────────────────────────────────────────────
# 15 flat bars (raw 50.0 each) + a final tight bar (body 0.20 → raw 10.0): the last five raws are
# [50, 50, 50, 50, 10] → rmvSmooth = 210/5 = 42.0. The RAW last value (10.0) would flag tight,
# so 42.0 / is_tight False proves the returned value is the SMA, not the raw bar.
smooth_rows = [FLAT_BAR] * 15 + [(100.60, 101.00, 100.00, 100.80)]
smooth = build(smooth_rows)
sm_val, sm_tight = b.compute_rmv(smooth["highs"], smooth["lows"], smooth["closes"],
                                 period=5, opens=smooth["opens"])
check("G4.SMA(5) smoothing: last-5 raws [50,50,50,50,10] → 42.0 (raw would be 10.0)",
      approx(sm_val, 42.0, tol=1e-4) and sm_tight is False, f"value={sm_val!r} tight={sm_tight!r}")

sm_series = b.compute_rmv_series(smooth["opens"], smooth["highs"], smooth["lows"], smooth["closes"])
raw_smooth = b.compute_rmv_raw_series(smooth["opens"], smooth["highs"], smooth["lows"], smooth["closes"])
last5 = raw_smooth[-5:]
mean5 = sum(last5) / 5.0
check("G4.compute_rmv_series == mean of the last 5 raw values (ta.sma(rmv, 5))",
      approx(sm_series[-1], mean5, tol=1e-9), f"series[-1]={sm_series[-1]!r} mean5={mean5!r}")
check("G4.smoothed series is None until 5 raw values exist (raw None 0..2 → smooth None until 7)",
      all(v is None for v in sm_series[:7]) and all(v is not None for v in sm_series[7:]),
      f"head={sm_series[:8]}")

# ─────────────────────────────────────────────────────────────────────────────
# GROUP 5 — tiers / is_tight boundary  (pine lines 50-57, 14-18, 263)
# ─────────────────────────────────────────────────────────────────────────────
check("G5.tier constants match the pine defaults (very-tight 10, tight 15, warm 20)",
      b.RMV_VERY_TIGHT_LEVEL == 10.0 and b.RMV_TIGHT_LEVEL == 15.0 and b.RMV_WARM_LEVEL == 20.0,
      f"{b.RMV_VERY_TIGHT_LEVEL}/{b.RMV_TIGHT_LEVEL}/{b.RMV_WARM_LEVEL}")

# 15 flat + 5 rejection bars → every one of the last five raws is 15.0 → smoothed 15.0 exactly.
b15 = build([FLAT_BAR] * 15 + [REJECT_15] * 5)
v15, t15 = b.compute_rmv(b15["highs"], b15["lows"], b15["closes"], period=5, opens=b15["opens"])
check("G5.is_tight boundary: smoothed exactly 15.0 → is_tight True (inclusive)",
      approx(v15, 15.0, tol=1e-6) and t15 is True, f"value={v15!r} tight={t15!r}")

b10 = build([FLAT_BAR] * 15 + [REJECT_10] * 5)
v10, t10 = b.compute_rmv(b10["highs"], b10["lows"], b10["closes"], period=5, opens=b10["opens"])
check("G5.very-tight boundary: smoothed exactly 10.0 → is_tight True and at the very-tight tier",
      approx(v10, 10.0, tol=1e-6) and t10 is True and v10 <= b.RMV_VERY_TIGHT_LEVEL,
      f"value={v10!r} tight={t10!r}")

b16 = build([FLAT_BAR] * 15 + [REJECT_15] * 4 + [REJECT_16])
v16, t16 = b.compute_rmv(b16["highs"], b16["lows"], b16["closes"], period=5, opens=b16["opens"])
check("G5.just above the tight gate: smoothed 15.2 → is_tight False (A+ gate closed)",
      approx(v16, 15.2, tol=1e-6) and v16 > b.RMV_TIGHT_LEVEL and t16 is False,
      f"value={v16!r} tight={t16!r}")

check("G5.neutral 50 and expansion >= 75 read as documented (50 not tight)",
      b.compute_rmv(flat["highs"], flat["lows"], flat["closes"], period=5, opens=flat["opens"]) == (50.0, False),
      f"flat={b.compute_rmv(flat['highs'], flat['lows'], flat['closes'], period=5, opens=flat['opens'])!r}")

# ─────────────────────────────────────────────────────────────────────────────
# GROUP 6 — tight-zone extraction  (pine lines 79-80, 195-196; structural tightness on rmvSmooth)
# ─────────────────────────────────────────────────────────────────────────────
D0 = dt.date(2026, 8, 3)
ZM_SM = [50.0, 12.0, 12.5, 13.0, 50.0, 40.0, 14.0, 15.0, 50.0, 9.0, 50.0]
ZM_HI = [10.5, 11.0, 11.5, 12.0, 10.0, 10.2, 10.4, 10.6, 10.8, 10.9, 11.1]
ZM_LO = [9.5, 9.8, 9.9, 10.1, 9.4, 9.6, 9.7, 9.9, 9.3, 9.2, 9.1]
ZM_D = [D0 + dt.timedelta(days=i) for i in range(len(ZM_SM))]
zm = b.extract_tight_zones(ZM_SM, ZM_HI, ZM_LO, ZM_D)
check("G6.two separate runs → two zones; 1-bar run ignored; value 15.0 counts as in-zone",
      len(zm) == 2 and [z["s"] for z in zm] == [ZM_D[1].isoformat(), ZM_D[6].isoformat()]
      and [z["e"] for z in zm] == [ZM_D[3].isoformat(), ZM_D[7].isoformat()],
      f"zones={zm}")
check("G6.zone band hi/lo + trough value/date are correct (oldest → newest)",
      zm and zm[0] == {"s": ZM_D[1].isoformat(), "e": ZM_D[3].isoformat(), "hi": 12.0, "lo": 9.8,
                       "min": 12, "tr": ZM_D[1].isoformat()}
      and zm[1] == {"s": ZM_D[6].isoformat(), "e": ZM_D[7].isoformat(), "hi": 10.6, "lo": 9.7,
                    "min": 14, "tr": ZM_D[6].isoformat()},
      f"zones={zm}")

# trough inside a run: min in the middle → 'tr' is that middle date, 'min' rounded to int
ZT_SM = [50.0, 14.0, 9.0, 12.0, 50.0]
ZT_HI = [10.0, 11.0, 11.5, 10.4, 10.0]
ZT_LO = [9.0, 9.5, 9.6, 9.4, 9.0]
ZT_D = [D0 + dt.timedelta(days=i) for i in range(len(ZT_SM))]
zt = b.extract_tight_zones(ZT_SM, ZT_HI, ZT_LO, ZT_D)
check("G6.trough date = the bar where the run's minimum occurs (rounded to int)",
      len(zt) == 1 and zt[0]["min"] == 9 and zt[0]["tr"] == ZT_D[2].isoformat()
      and zt[0]["s"] == ZT_D[1].isoformat() and zt[0]["e"] == ZT_D[3].isoformat()
      and zt[0]["hi"] == 11.5 and zt[0]["lo"] == 9.4,
      f"zones={zt}")

# cap at 4: six 2-bar runs → only the four most recent survive, oldest → newest
Z6_SM, Z6_D = [], []
for _r in range(6):
    Z6_SM += [12.0, 13.0, 50.0]
Z6_D = [D0 + dt.timedelta(days=i) for i in range(len(Z6_SM))]
Z6_HI = [10.0 + 0.1 * i for i in range(len(Z6_SM))]
Z6_LO = [9.0 + 0.1 * i for i in range(len(Z6_SM))]
z6 = b.extract_tight_zones(Z6_SM, Z6_HI, Z6_LO, Z6_D)
check("G6.cap at the 4 most recent zones (6 runs → 4), oldest → newest",
      len(z6) == 4
      and [z["s"] for z in z6] == [Z6_D[6].isoformat(), Z6_D[9].isoformat(),
                                   Z6_D[12].isoformat(), Z6_D[15].isoformat()]
      and [z["e"] for z in z6] == [Z6_D[7].isoformat(), Z6_D[10].isoformat(),
                                   Z6_D[13].isoformat(), Z6_D[16].isoformat()],
      f"n={len(z6)} starts={[z['s'] for z in z6]}")

# a None (warmup) bar breaks the run — consecutive-bar semantics
ZG_SM = [10.0, 12.0, None, 11.0, 13.0]
ZG_HI = [10.0] * 5
ZG_LO = [9.0] * 5
ZG_D = [D0 + dt.timedelta(days=i) for i in range(5)]
zg = b.extract_tight_zones(ZG_SM, ZG_HI, ZG_LO, ZG_D)
check("G6.warmup None breaks a run (two 2-bar zones, not one 4-bar zone)",
      len(zg) == 2 and zg[0]["e"] == ZG_D[1].isoformat() and zg[1]["s"] == ZG_D[3].isoformat(),
      f"zones={zg}")

check("G6.no qualifying run → empty list",
      b.extract_tight_zones([50.0] * 10, ZM_HI[:10], ZM_LO[:10], ZM_D[:10]) == []
      and b.extract_tight_zones([], [], [], []) == [],
      "all-neutral / empty inputs")

# dates may arrive as ISO strings as well as date objects
zs = b.extract_tight_zones(ZT_SM, ZT_HI, ZT_LO, [d.isoformat() for d in ZT_D])
check("G6.date objects and ISO strings both render 'YYYY-MM-DD'",
      len(zs) == 1 and zs[0]["tr"] == ZT_D[2].isoformat() and zs[0]["s"] == ZT_D[1].isoformat(),
      f"zones={zs}")

# ─────────────────────────────────────────────────────────────────────────────
# GROUP 7 — degenerate inputs (never crash)
# ─────────────────────────────────────────────────────────────────────────────
short = build([FLAT_BAR] * 10)
check("G7.< 15 bars → series all None and compute_rmv returns (None, False)",
      b.compute_rmv_series(short["opens"], short["highs"], short["lows"], short["closes"]) == [None] * 10
      and b.compute_rmv(short["highs"], short["lows"], short["closes"]) == (None, False),
      f"scalar={b.compute_rmv(short['highs'], short['lows'], short['closes'])!r}")
check("G7.empty input → no crash",
      b.compute_rmv_series([], [], [], []) == [] and b.compute_rmv([], [], []) == (None, False),
      "empty lists")

# opens missing (None) and opens too short → guarded; without opens the rejection/abs-tight rules
# cannot fire, so the numerator falls back to RANGE: the REJECT fixture must read 50.0, not 12.5.
no_opens_raw = b.compute_rmv_raw_series(None, reject["highs"], reject["lows"], reject["closes"])
short_opens_raw = b.compute_rmv_raw_series(reject["opens"][:3], reject["highs"], reject["lows"], reject["closes"])
no_opens_val, no_opens_tight = b.compute_rmv(reject["highs"], reject["lows"], reject["closes"], period=5)
check("G7.missing/short opens → RANGE fallback (conservative), no crash",
      approx(no_opens_raw[-1], 50.0) and approx(short_opens_raw[-1], 50.0)
      and approx(no_opens_val, 50.0) and no_opens_tight is False,
      f"none={no_opens_raw[-1]!r} short={short_opens_raw[-1]!r} scalar={(no_opens_val, no_opens_tight)!r}")

# scalar API still matches the documented signature/order used by the build
sig_val = b.compute_rmv(reject["highs"], reject["lows"], reject["closes"], period=5, opens=reject["opens"])
check("G7.compute_rmv keeps its (highs, lows, closes, period=5) contract and returns 1dp + bool",
      isinstance(sig_val, tuple) and len(sig_val) == 2 and isinstance(sig_val[1], bool)
      and sig_val[0] == round(sig_val[0], 1) and approx(sig_val[0], 12.5, tol=1e-4),
      f"returned={sig_val!r}")

# every raw/smoothed value sits inside the pine domain 0..100
dom = [v for v in raw_flat + raw_reject + raw_big + raw_huge + raw_cap if v is not None]
check("G7.domain: every raw value is within 0..100",
      all(0.0 <= v <= 100.0 for v in dom), f"n={len(dom)} min={min(dom)!r} max={max(dom)!r}")

# ─────────────────────────────────────────────────────────────────────────────
print()
if FAILURES:
    print(f"RESULT: FAIL — {len(FAILURES)}/{CHECKS} checks failed: {', '.join(FAILURES)}")
    sys.exit(1)
print(f"RESULT: PASS — {CHECKS}/{CHECKS} checks passed")
sys.exit(0)
