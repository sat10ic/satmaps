# tools/test_metric_sensors.py - fixtures for tools/metric_sensors.py (TDD: written first).
#
#   "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/test_metric_sensors.py
#
# Plain script, no pytest (repo convention). Exit 1 on any FAILED.
# The ADRMAX fixture is the directive's synthetic acceptance (T2.1/T3.3) recomputed for the
# owner-approved TV-parity spec: a 3x green-range day over the last min(365, available)
# sessions INCLUDING today, green = close > previous close, range pct = (high - low) /
# previous close * 100. Ten green bars each close at 100.01 on an exactly 2.0-wide range and
# are each preceded by a bar closing at exactly 100.00, so every green range pct is exactly
# 2.0; k = max(1, round(10 * 0.10)) = 1 -> adrmax = 2.0. Today closes at its low (100.00 ==
# previous close -> not green, so the 6.0 pct bar stays out of its own decile) with
# (106 - 100) / 100.00 * 100 = 6.0 pct -> thrust_range True and rangeVsAdrMax == 3.0 exactly.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import metric_sensors as ms  # noqa: E402

P = 0
F = 0


def ok(c, m):
    global P, F
    print((" [PASS] " if c else " [FAIL] ") + m)
    P += 1 if c else 0
    F += 0 if c else 1


# --- one-source-of-truth: adrmax is IMPORTED from v10_range_eval, never re-written -----------
try:
    import v10_range_eval as v10
    ok(ms.adrmax_thrust is v10.adrmax_thrust,
       "adrmax_thrust is v10_range_eval.adrmax_thrust (imported verbatim, no second implementation)")
except ImportError as exc:  # pragma: no cover - import failure is itself the finding
    ok(False, "v10_range_eval import failed: %s" % exc)

# --- chop on a clean series: h != l on every bar, so it computes (100 = pure chop) -----------
o = [100] * 40
h = [101] * 40
l = [99] * 40
c = [100] * 40
ch = ms.chop_score(o, h, l, c)
ok(ch is not None, "chop computes on clean series (chop=%s)" % ch)

# chop must skip zero-range bars and return None when no bar is usable
ok(ms.chop_score([100] * 40, [100] * 40, [100] * 40, [100] * 40) is None,
   "chop is honest-unavailable on a zero-range series (None, never 0 by fiat)")

# --- ADRMAX thrust: 3x green-range day, TV-parity spec (directive acceptance) -----------------
# 22 bars (0..21), today = 21. Candidates = bars 1..21 (bar 0 has no previous close).
# Green bars (odd k, 1..19): close 100.01 on a 2.0 range, always preceded by a 100.00 close
#   -> denominator exactly 100.00 -> range pct exactly 2.0. Red bars: close 100.00.
# 10 greens -> k = max(1, round(1.0)) = 1 -> adrmax = 2.0 exactly.
o2, h2, l2, c2 = [], [], [], []
for k in range(22):
    if k == 21:                                  # today: 6.0 pct range, close at the low
        o2.append(100.0); h2.append(106.0); l2.append(100.0); c2.append(100.0)
    elif k % 2 == 1 and k <= 19:                 # green: close 100.01, range exactly 2.0
        o2.append(100.0); h2.append(101.0); l2.append(99.0); c2.append(100.01)
    else:                                        # red: close 100.00, range 0.8
        o2.append(100.0); h2.append(100.4); l2.append(99.6); c2.append(100.0)
s = {'dates': list(range(len(c2))), 'opens': o2, 'highs': h2, 'lows': l2, 'closes': c2,
     'volumes': [1e6] * len(c2), 'trades': [1e4] * len(c2), 'delivs': [0.4] * len(c2),
     'avgvwap': c2}
thr = ms.adrmax_thrust(s)
ok(thr.get('available') is not False and thr.get('thrust_range') is True,
   "ADRMAX thrust flips on a 3x green range day (%s)" % thr)
ok(thr.get('adrmax') == 2.0,
   "ADRMAX == mean of the top decile of green range pcts == 2.0 pct (%s)" % thr.get('adrmax'))
ok(thr.get('units') == 'pct' and thr.get('window') == 21 and thr.get('green_sessions') == 10,
   "ADRMAX reports units=%%pct%%, window=21 sessions scanned, green_sessions=10 (%s)"
   % {k: thr.get(k) for k in ('units', 'window', 'green_sessions')})
today_range = thr.get('today_range')             # PERCENT of the previous close (TV parity)
ok(today_range == 6.0, "today_range is the range percent 6.0, not points (%s)" % today_range)
rv = ms.range_vs_adrmax(today_range, thr.get('adrmax'))
ok(rv == 3.0, "rangeVsAdrMax == today_range_pct / adrmax == 3.0 on the expansion day (%s)" % rv)
ok(ms.range_vs_adrmax(today_range, None) is None, "rangeVsAdrMax is None when ADRMAX is unavailable")

# quiet day: same window, today's range 1.0 -> no thrust. Today closes 100.40 > 100.00, so it
# joins the decile as an 11th green, but k = max(1, round(1.1)) = 1 keeps the top at 2.0.
h3 = h2[:-1] + [100.6]
l3 = l2[:-1] + [99.6]
c3 = c2[:-1] + [100.4]
s3 = dict(s, highs=h3, lows=l3, closes=c3)
thr3 = ms.adrmax_thrust(s3)
ok(thr3.get('available') is not False and thr3.get('thrust_range') is False
   and thr3.get('adrmax') == 2.0 and thr3.get('today_range') == 1.0,
   "quiet day -> no thrust, ADRMAX still 2.0 pct (%s)" % thr3)

# short history -> honest-unavailable, never a fabricated number
ok(ms.adrmax_thrust({'dates': [0] * 4, 'opens': [1] * 4, 'highs': [1] * 4,
                     'lows': [1] * 4, 'closes': [1] * 4}).get('available') is False,
   "ADRMAX with 4 sessions -> available False (warmup, no imputation)")

# --- ATR multiple from the 50SMA ---------------------------------------------------------------
c4 = [100 + i * 0.2 for i in range(60)]
h4 = [x * 1.01 for x in c4]
l4 = [x * 0.99 for x in c4]
m = ms.atr_mult_from_50ma(h4, l4, c4)
ok(m is not None and m > 1.5, "atr_mult_from_50ma computes (%s)" % m)
ok(ms.atr_mult_from_50ma(h4[:40], l4[:40], c4[:40]) is None,
   "atr_mult_from_50ma is None below the 50-session warmup")

# --- VSCR: cumulative up-day rVol/100 over 90 sessions, > 0 when up-days exist ---------------- 
v = ms.vscr([1e6] * 120, [100 + (i % 2) for i in range(120)])
ok(v is not None and v > 0, "vscr computes on an alternating series (%s)" % v)
ok(ms.vscr([1e6] * 20, [100 + (i % 2) for i in range(20)]) is None,
   "vscr is None when no up-day has a 50-session volume window")

# --- trend intensity: monotone uptrend -> green regime ----------------------------------------
ti = ms.trend_intensity([100 + i for i in range(200)])
ok(ti is not None and ti.get('regime') == 'green', "trend_intensity green on uptrend (%s)" % ti)
ok(ti is not None and 0 <= ti.get('scalar', -1) <= 100, "trend_intensity scalar is a 0-100 readout (%s)" % ti)
td = ms.trend_intensity([300 - i for i in range(200)])
ok(td is not None and td.get('regime') == 'red', "trend_intensity red on downtrend (%s)" % td)
ok(ms.trend_intensity([100] * 200)['regime'] == 'yellow',
   "trend_intensity yellow on a flat series (dead-band, never a direction by fiat)")
mild = ms.trend_intensity([100 + 0.05 * i for i in range(200)])
steep = ms.trend_intensity([100 + 0.5 * i for i in range(200)])
ok(steep['scalar'] > mild['scalar'],
   "trend_intensity scalar is monotone in the EMA spread (%s > %s)" % (steep['scalar'], mild['scalar']))

# --- prior up-move / pullback on a zig-zag -----------------------------------------------------
zz = []
x = 100.0
for i in range(150):
    x += (1.2 if i % 7 < 5 else -1.8)
    zz.append(x)
hi = [t * 1.01 for t in zz]
lo = [t * 0.99 for t in zz]
op = [t * 0.999 for t in zz]
pu = ms.prior_up_move(op, hi, lo, zz)
ok(pu is not None and pu.get('priorUpPct') is not None, "prior_up_move computes (%s)" % pu)
ok(pu is not None and pu.get('greenCount', 0) > 0 and pu.get('pullbackPct') is not None,
   "prior_up_move carries greenCount and pullbackPct (%s)" % pu)
ok(ms.prior_up_move(op[:10], hi[:10], lo[:10], zz[:10]) is None,
   "prior_up_move is None below 30 sessions")

# --- LoD distance in ATR units -----------------------------------------------------------------
ld = ms.lod_dist(h4, l4, c4)
ok(ld is not None and ld >= 0, "lod_dist computes in ATR units (%s)" % ld)
ok(ms.lod_dist(h4, [None] * len(h4), c4) is None, "lod_dist is None when today's low is missing")

print("\nMETRIC SENSORS: %d PASSED, %d FAILED" % (P, F))
sys.exit(1 if F else 0)
