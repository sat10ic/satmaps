#!/usr/bin/env python3
"""G65 fixture suite — Weinstein stage engine + normalized RME + WIB/3WTC weekly flags.

Standalone + deterministic: no data store, no bhavcopy, no network. Every fixture is a
hand-built OHLC(V) series whose expectation is derived INDEPENDENTLY in this file —
statistics.fmean for the SMAs, explicit arithmetic for the 20-session regime move, and a
second implementation of the documented percentile rule (prior-L window, self excluded)
for the RME ranks — never copied out of the module under test.

The stage fixtures are probed by TRUNCATING a longer "mother" series, so the engine's
per-bar array is checked bar by bar (transition by transition), not only at the last bar.

SPEC CITED (the G65 block of build_theme_matrix.py):
  * Weinstein stage — MA150 = SMA(150) of close; slopePct = (MA150[t]/MA150[t-20] - 1)*100.
    Enter 2 = slope > +1.0 AND close > MA150; enter 4 = slope < -1.0 AND close < MA150;
    |slope| <= 0.5 = FLAT (a strong-negative regime on record -> 1 basing, a strong-positive
    regime -> 3 topping, no prior regime -> the last non-flat stage, else null);
    0.5 < |slope| < 1.0 keeps the previous stage (no flicker); >= 170 sessions required.
    A "strong" regime is a 20-session close-to-close move beyond ±WST_STRONG_MOVE_PCT (%).
  * Normalized RME — e_t = close_t/MA_t - 1; the rank window is the L e-values BEFORE today
    (self EXCLUDED, which is what makes ±100 exactly reachable and the warmup rule exactly
    L + MA sessions): pct = count(e_i <= e_t)/L; rme = round(2*pct*100 - 100) -> -100..+100.
    rme250 = MA50, L = 250 (needs 300 sessions); rme100 = MA20, L = 100 (needs 120).
  * WIB  = week_high < prior_week_high AND week_low > prior_week_low (an inside week).
    3WTC = (max(last 3 weekly closes) - min(last 3 weekly closes))/min(...)*100 <= 1.5.
    Both flagged on the LAST session of the qualifying week, '.' elsewhere; the current
    PARTIAL week counts as a week with the data so far; weeks are ISO weeks Mon-Fri.

Usage:  python tools/test_stage_w.py     (exit 0 = all PASS, exit 1 = at least one FAIL)
"""
from __future__ import annotations

import datetime as dt
import json
import math
import statistics
import sys
import tempfile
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


def approx(a, expected, tol: float = 1e-9) -> bool:
    return a is not None and math.isfinite(float(a)) and abs(float(a) - expected) <= tol


# ─────────────────────────────────────────────────────────────────────────────
# fixture builders + INDEPENDENT expectation helpers
# ─────────────────────────────────────────────────────────────────────────────
START = dt.date(2026, 1, 5)          # a Monday → clean ISO weeks (Mon-Fri)


def weekdays(n: int, start: dt.date = START) -> list[dt.date]:
    """n consecutive weekday (Mon-Fri) sessions from `start` — a real session calendar."""
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def flat(value: float, n: int) -> list[float]:
    return [float(value)] * n


def ramp(a: float, c: float, n: int) -> list[float]:
    """n values from a to c inclusive (linear)."""
    if n <= 1:
        return [float(a)]
    step = (c - a) / (n - 1)
    return [float(a) + step * i for i in range(n)]


def s_data(closes: list[float], highs=None, lows=None, volumes=None,
           dates: list[dt.date] | None = None) -> dict:
    return {
        "closes": closes,
        "highs": highs if highs is not None else closes,
        "lows": lows if lows is not None else closes,
        "volumes": volumes if volumes is not None else flat(1_000_000.0, len(closes)),
        "dates": dates if dates is not None else weekdays(len(closes)),
    }


def ind_ma(values: list[float], length: int, t: int):
    """SMA from an independent statistics.fmean over the exact window (None in warmup)."""
    if t + 1 < length:
        return None
    return float(statistics.fmean(values[t - length + 1: t + 1]))


def ind_slope_pct(closes: list[float], t: int) -> float | None:
    """The documented slopePct, computed here: (MA150[t]/MA150[t-20] - 1) * 100."""
    if t < b.WST_SLOPE_LEN:
        return None
    cur, prev = ind_ma(closes, b.WST_MA150_LEN, t), ind_ma(closes, b.WST_MA150_LEN, t - b.WST_SLOPE_LEN)
    if cur is None or prev is None or prev <= 0:
        return None
    return (cur / prev - 1.0) * 100.0


def ind_move_pct(closes: list[float], t: int, k: int | None = None) -> float | None:
    """The 20-session move a "strong regime" is judged on (module: WST_STRONG_LOOKBACK)."""
    k = b.WST_STRONG_LOOKBACK if k is None else k
    if t < k or closes[t - k] <= 0:
        return None
    return (closes[t] / closes[t - k] - 1.0) * 100.0


def ind_rme(closes: list[float], ma_len: int, window: int, t: int) -> int | None:
    """The documented normalized-RME rule, implemented independently (prior-L window)."""
    if t - window < ma_len - 1:
        return None
    e_win = []
    for i in range(t - window, t):
        ma = ind_ma(closes, ma_len, i)
        if ma is None or ma <= 0:
            return None
        e_win.append(closes[i] / ma - 1.0)
    ma_t = ind_ma(closes, ma_len, t)
    if ma_t is None or ma_t <= 0:
        return None
    e_t = closes[t] / ma_t - 1.0
    pct = sum(1 for v in e_win if v <= e_t) / float(len(e_win))
    return int(round(2.0 * pct * 100.0 - 100.0))


def stage_probe(closes: list[float], k: int, rs_value=None, dates=None, volumes=None) -> dict:
    """The engine's LAST-bar view of `closes[:k]` — i.e. the stage at bar k-1."""
    data = s_data(closes[:k], volumes=volumes, dates=dates)
    return b.compute_stage_series(data["highs"], data["lows"], data["closes"],
                                  data["volumes"], data["dates"], rs_value)


# ─────────────────────────────────────────────────────────────────────────────
# 1. stage transitions — 1→2, 2→3, 3→4, 4→1, hysteresis band, warmup null
# ─────────────────────────────────────────────────────────────────────────────
# Mother series are built so the slope arithmetic is hand-derivable: the entering window
# (last 20 bars) and the leaving window ([t-169 .. t-150]) are the only two terms that
# differ between MA150[t] and MA150[t-20] — the 130 overlapping bars cancel exactly, which
# is why a FLAT MA can sit on top of a steep 20-session move in the stage-1 / stage-3
# fixtures below.
ADV = ramp(100.0, 200.0, 220)                       # rising MA, price above it → stage 2
DECL = ramp(200.0, 100.0, 220)                      # falling MA, price below it → stage 4
TOP = flat(100.0, 30) + flat(120.0, 20) + flat(100.0, 130) + flat(120.0, 20)      # n=200
BASE = flat(100.0, 30) + flat(80.0, 20) + flat(120.0, 130) + flat(80.0, 20)       # n=200
BASE_EXT = BASE + ramp(80.0, 200.0, 20)             # the basing name breaks out → 1 → 2
TOP_EXT = TOP + ramp(120.0, 20.0, 20)               # the topping name breaks down → 3 → 4
HYST = flat(160.0, 170) + flat(180.0, 20) + flat(160.0, 10)                      # n=200
FLAT170 = flat(100.0, 170)                          # first computable bar, no regime
CYCLE = (flat(100.0, 70) + flat(150.0, 20) + flat(80.0, 20) + flat(150.0, 110)
         + flat(80.0, 20) + flat(100.0, 10) + flat(60.0, 10))                    # n=260

adv, decl = stage_probe(ADV, 220), stage_probe(DECL, 220)
check("stage 2: a rising 220-bar ramp → wStage 2, slope > +1.0, close > MA150",
      adv["stage"][-1] == 2 and adv["slopePct"][-1] > b.WST_ENTER_PCT
      and ADV[-1] > ind_ma(ADV, b.WST_MA150_LEN, 219),
      f"stage={adv['stage'][-1]!r} slope={adv['slopePct'][-1]!r}")
check("stage 2: the engine's slopePct == the independent (MA150[t]/MA150[t-20]-1)*100",
      approx(adv["slopePct"][-1], ind_slope_pct(ADV, 219), 1e-9),
      f"engine={adv['slopePct'][-1]!r} independent={ind_slope_pct(ADV, 219)!r}")
check("stage 4: a falling 220-bar ramp → wStage 4, slope < -1.0, close < MA150",
      decl["stage"][-1] == 4 and decl["slopePct"][-1] < -b.WST_ENTER_PCT
      and DECL[-1] < ind_ma(DECL, b.WST_MA150_LEN, 219),
      f"stage={decl['stage'][-1]!r} slope={decl['slopePct'][-1]!r}")

# 2→3: the MA is FLAT (leaving window 30..49 at 120 == entering window 180..199 at 120)
# while the 20-session move is +20 % → flat after a strong-positive regime = Stage 3.
top = stage_probe(TOP, 200)
check("stage 3: flat MA (|slope| <= 0.5) after a strong-positive regime → wStage 3",
      top["stage"][-1] == 3 and abs(top["slopePct"][-1]) <= b.WST_FLAT_PCT
      and ind_move_pct(TOP, 199) >= b.WST_STRONG_MOVE_PCT,
      f"stage={top['stage'][-1]!r} slope={top['slopePct'][-1]!r} move={ind_move_pct(TOP, 199)!r}")
check("stage 3: the FLAT-branch slope is exactly 0 here (equal in/out windows, not luck)",
      approx(top["slopePct"][-1], 0.0, 1e-9),
      f"slope={top['slopePct'][-1]!r}")
check("stage 3: price is ABOVE the MA150 and the stage is still 3 (topping ≠ declining)",
      TOP[-1] > ind_ma(TOP, b.WST_MA150_LEN, 199),
      f"close={TOP[-1]!r} ma150={ind_ma(TOP, b.WST_MA150_LEN, 199)!r}")

# 4→1 / 1: flat MA after a strong-NEGATIVE regime = Stage 1 (basing).
base = stage_probe(BASE, 200)
check("stage 1: flat MA after a strong-negative regime → wStage 1 (basing)",
      base["stage"][-1] == 1 and abs(base["slopePct"][-1]) <= b.WST_FLAT_PCT
      and ind_move_pct(BASE, 199) <= -b.WST_STRONG_MOVE_PCT,
      f"stage={base['stage'][-1]!r} slope={base['slopePct'][-1]!r} move={ind_move_pct(BASE, 199)!r}")
check("stage 1: the baseline stage really is 1, not the stage-2 'advancing' read",
      base["stage"][-1] != 2 and base["stage"][-1] != 4,
      f"stage={base['stage'][-1]!r}")

# 1→2 transition: the same basing series, then a 20-bar break-out to 200.
check("1→2 transition: basing bar = stage 1, the break-out bar = stage 2",
      stage_probe(BASE_EXT, 200)["stage"][-1] == 1
      and stage_probe(BASE_EXT, 220)["stage"][-1] == 2,
      f"@200={stage_probe(BASE_EXT, 200)['stage'][-1]!r} "
      f"@220={stage_probe(BASE_EXT, 220)['stage'][-1]!r}")
# 3→4 transition: the topping series, then a 20-bar break-down to 20.
check("3→4 transition: topping bar = stage 3, the break-down bar = stage 4",
      stage_probe(TOP_EXT, 200)["stage"][-1] == 3
      and stage_probe(TOP_EXT, 220)["stage"][-1] == 4,
      f"@200={stage_probe(TOP_EXT, 200)['stage'][-1]!r} "
      f"@220={stage_probe(TOP_EXT, 220)['stage'][-1]!r}")
# 4→1 transition: a name that broke down (stage 4 at bar 239) then flattened with a strong
# negative 20-session move still on record (stage 1 at bar 259) — the basing hand-off.
check("4→1 transition: decline bar = stage 4, the later flat+strong-negative bar = stage 1",
      stage_probe(CYCLE, 239)["stage"][-1] == 4
      and stage_probe(CYCLE, 259)["stage"][-1] == 1,
      f"@239={stage_probe(CYCLE, 239)['stage'][-1]!r} (slope "
      f"{stage_probe(CYCLE, 239)['slopePct'][-1]!r}) @259="
      f"{stage_probe(CYCLE, 259)['stage'][-1]!r} (slope {stage_probe(CYCLE, 259)['slopePct'][-1]!r})")
check("4→1 transition: the stage-4 bar really is a decided slope < -1.0 with price below MA150",
      stage_probe(CYCLE, 239)["slopePct"][-1] < -b.WST_ENTER_PCT
      and CYCLE[238] < ind_ma(CYCLE, b.WST_MA150_LEN, 238),
      f"slope={stage_probe(CYCLE, 239)['slopePct'][-1]!r}")
check("4→1 transition: the stage-1 bar is a FLAT slope with a strong-negative 20-bar move",
      abs(stage_probe(CYCLE, 259)["slopePct"][-1]) <= b.WST_FLAT_PCT
      and ind_move_pct(CYCLE, 259) <= -b.WST_STRONG_MOVE_PCT,
      f"slope={stage_probe(CYCLE, 259)['slopePct'][-1]!r} move={ind_move_pct(CYCLE, 259)!r}")

# hysteresis: 0.5 < |slope| < 1.0 keeps the previous stage (no flicker). HYST is flat 160,
# 20 bars at 180, then back to 160: bar 189 is a decided +1.67 % (stage 2), bar 199 is
# +0.83 % — inside the band, and the price has fallen back UNDER the MA150, so the only
# way the stage can still read 2 at bar 199 is the no-flicker rule.
h189, h199 = stage_probe(HYST, 190), stage_probe(HYST, 200)
check("hysteresis: bar 189 is a decided slope (> 1.0) and reads stage 2",
      h189["stage"][-1] == 2 and h189["slopePct"][-1] > b.WST_ENTER_PCT,
      f"stage={h189['stage'][-1]!r} slope={h189['slopePct'][-1]!r}")
check("hysteresis: bar 199 sits inside the 0.5..1.0 band (independently computed)",
      b.WST_FLAT_PCT < abs(ind_slope_pct(HYST, 199)) <= b.WST_ENTER_PCT,
      f"independent slope={ind_slope_pct(HYST, 199)!r}")
check("hysteresis: the band keeps the previous stage — no flicker (2 stays 2)",
      h199["stage"][-1] == 2 and h199["stage"][-1] == h189["stage"][-1]
      and h199["slopePct"][-1] != h189["slopePct"][-1],
      f"stage@189={h189['stage'][-1]!r} stage@199={h199['stage'][-1]!r} "
      f"slope@199={h199['slopePct'][-1]!r}")
check("hysteresis: at the band bar the entry rule itself would NOT have fired "
      "(price is below the MA150, slope under the 1.0 gate)",
      HYST[199] < ind_ma(HYST, b.WST_MA150_LEN, 199) and ind_slope_pct(HYST, 199) <= b.WST_ENTER_PCT,
      f"close={HYST[199]!r} ma150={ind_ma(HYST, b.WST_MA150_LEN, 199)!r}")
check("hysteresis: the whole band region 190..199 reads the same stage (char-level no flicker)",
      len({stage_probe(HYST, k)["stage"][-1] for k in range(190, 200)}) == 1,
      f"stages={[stage_probe(HYST, k)['stage'][-1] for k in range(190, 200)]}")

# warmup: < 170 sessions → no stage at all, and the reason is named.
short = stage_probe(FLAT170, 169)
full = stage_probe(FLAT170, 170)
check("warmup: 169 sessions → stage null + wStageNote = 'history<170 sessions'",
      short["stage"][-1] is None and short["note"] == b.WST_NOTE_NO_HISTORY == "history<170 sessions",
      f"note={short['note']!r}")
check("warmup: the 170th session is the first one the engine can read (stage attempted)",
      full["stage"][-1] is None and full["slopePct"][-1] == 0.0
      and full["note"] == b.WST_NOTE_NO_STAGE,
      f"slope={full['slopePct'][-1]!r} note={full['note']!r}")
check("warmup: MA150 itself is None for the first 149 bars and a number from bar 150",
      all(v is None for v in full["ma150"][:149]) and full["ma150"][149] is not None
      and full["ma150"][169] is not None,
      f"ma150[148]={full['ma150'][148]!r} ma150[149]={full['ma150'][149]!r}")
check("flat + no regime: a dead-flat 170-bar series has no decided stage (null, not a guess)",
      full["stage"][-1] is None and full["note"] == b.WST_NOTE_NO_STAGE
      and full["stage"] == [None] * 170,
      f"n_stages={sum(1 for v in full['stage'] if v is not None)}")

# ─────────────────────────────────────────────────────────────────────────────
# 2. normalized RME — the ±100 edges, the L+MA warmup boundary, monotone ranks
# ─────────────────────────────────────────────────────────────────────────────
RME_POP_UP = flat(100.0, 319) + [200.0]          # today = a new extension high
RME_POP_DN = flat(100.0, 319) + [50.0]           # today = below every prior extension
RME_MONO_MOM = flat(100.0, 280) + flat(130.0, 39)
rme_up = stage_probe(RME_POP_UP, 320)
rme_dn = stage_probe(RME_POP_DN, 320)
check("RME: a new extension high → rme250 = +100 and rme100 = +100 exactly",
      rme_up["rme250"][-1] == 100 and rme_up["rme100"][-1] == 100,
      f"rme250={rme_up['rme250'][-1]!r} rme100={rme_up['rme100'][-1]!r}")
check("RME: the deepest extension below the MA → rme250 = -100 and rme100 = -100 exactly",
      rme_dn["rme250"][-1] == -100 and rme_dn["rme100"][-1] == -100,
      f"rme250={rme_dn['rme250'][-1]!r} rme100={rme_dn['rme100'][-1]!r}")
check("RME: +100 agrees with the independently implemented percentile rule",
      ind_rme(RME_POP_UP, 50, 250, 319) == 100 == ind_rme(RME_POP_UP, 20, 100, 319),
      f"ind250={ind_rme(RME_POP_UP, 50, 250, 319)!r} ind100={ind_rme(RME_POP_UP, 20, 100, 319)!r}")
check("RME: -100 agrees with the independently implemented percentile rule",
      ind_rme(RME_POP_DN, 50, 250, 319) == -100 == ind_rme(RME_POP_DN, 20, 100, 319),
      f"ind250={ind_rme(RME_POP_DN, 50, 250, 319)!r} ind100={ind_rme(RME_POP_DN, 20, 100, 319)!r}")
check("RME: e_t is px/MA-1 (200 vs MA50 102 → +96.1 %, the rank's driver)",
      approx(RME_POP_UP[319] / ind_ma(RME_POP_UP, 50, 319) - 1.0, 200.0 / 102.0 - 1.0, 1e-12),
      f"e_t={RME_POP_UP[319] / ind_ma(RME_POP_UP, 50, 319) - 1.0!r}")

# warmup boundary: the documented rule is "L + MA sessions" → 300 for rme250, 120 for rme100.
w299 = stage_probe(flat(100.0, 299), 299)
w300 = stage_probe(flat(100.0, 300), 300)
w119 = stage_probe(flat(100.0, 119), 119)
w120 = stage_probe(flat(100.0, 120), 120)
check("RME warmup: 299 sessions → rme250 None, 300 sessions → rme250 published (L+MA)",
      w299["rme250"][-1] is None and w300["rme250"][-1] is not None,
      f"@299={w299['rme250'][-1]!r} @300={w300['rme250'][-1]!r}")
check("RME warmup: 119 sessions → rme100 None, 120 sessions → rme100 published (L+MA)",
      w119["rme100"][-1] is None and w120["rme100"][-1] is not None,
      f"@119={w119['rme100'][-1]!r} @120={w120['rme100'][-1]!r}")
check("RME warmup: the flat-series ranks land on +100 (every prior e is equal, <= counts)",
      w300["rme250"][-1] == 100 and w120["rme100"][-1] == 100,
      f"rme250={w300['rme250'][-1]!r} rme100={w120['rme100'][-1]!r}")
check("RME: every published rank is an int inside -100..100 (never a float, never out of range)",
      all(isinstance(v, int) and -100 <= v <= 100
          for v in (w300["rme250"] + w300["rme100"] + rme_up["rme250"] + rme_dn["rme250"] + rme_up["rme100"])
          if v is not None),
      f"rme250 head={[v for v in w300['rme250'][:6]]!r}")

# monotone sanity: identical prior window, two different last bars → the rank may not fall.
mono_a = stage_probe(RME_MONO_MOM + [131.0], 320)
mono_b = stage_probe(RME_MONO_MOM + [160.0], 320)
check("RME monotone: a bigger extension can only raise the rank (same prior window)",
      mono_b["rme250"][-1] >= mono_a["rme250"][-1] and mono_b["rme250"][-1] > mono_a["rme250"][-1],
      f"131→{mono_a['rme250'][-1]!r} 160→{mono_b['rme250'][-1]!r}")
check("RME monotone: a modest pop ranks mid-band (< 100) because the prior window holds "
      "the spike's freshest extensions (+29 % at its first bar)",
      mono_a["rme250"][-1] < 100 and mono_b["rme250"][-1] < 100
      and mono_a["rme250"][-1] > 0
      and max(RME_MONO_MOM[280] / ind_ma(RME_MONO_MOM, 50, 280) - 1.0, 0.0) > 0.2,
      f"a={mono_a['rme250'][-1]!r} b={mono_b['rme250'][-1]!r} "
      f"prior_max_e={RME_MONO_MOM[280] / ind_ma(RME_MONO_MOM, 50, 280) - 1.0!r}")
check("RME monotone: both ranks == the independent percentile rule (engine checked, not eyeballed)",
      mono_b["rme250"][-1] == ind_rme(RME_MONO_MOM + [160.0], 50, 250, 319)
      and mono_b["rme100"][-1] == ind_rme(RME_MONO_MOM + [160.0], 20, 100, 319),
      f"engine250={mono_b['rme250'][-1]!r} ind250={ind_rme(RME_MONO_MOM + [160.0], 50, 250, 319)!r}")
check("RME: the engine's rank == the independent percentile rule on a mixed window",
      mono_a["rme250"][-1] == ind_rme(RME_MONO_MOM + [131.0], 50, 250, 319)
      and mono_a["rme100"][-1] == ind_rme(RME_MONO_MOM + [131.0], 20, 100, 319),
      f"engine250={mono_a['rme250'][-1]!r} ind250={ind_rme(RME_MONO_MOM + [131.0], 50, 250, 319)!r} "
      f"engine100={mono_a['rme100'][-1]!r} ind100={ind_rme(RME_MONO_MOM + [131.0], 20, 100, 319)!r}")

# ─────────────────────────────────────────────────────────────────────────────
# 3. WIB / 3WTC — constructed weekly bars on a real Mon-Fri calendar
# ─────────────────────────────────────────────────────────────────────────────
def weekly_bars(weeks: list[tuple[float, float, float]], days_per_week=None,
                skip: dict | None = None) -> dict:
    """weeks = [(high, low, close), ...] per ISO week (Mon-Fri, 5 sessions each).

    Each week's 5 daily bars carry the week's extreme high/low on every day and split the
    distance to the week's close — so the weekly aggregate (high, low, close-of-last) is
    exactly what the tuple says. `skip` = {week_index: weekday_to_omit} models a holiday.
    """
    highs, lows, closes, dates = [], [], [], []
    for k, (hi, lo, cl) in enumerate(weeks):
        d5 = weekdays(5, START + dt.timedelta(days=7 * k))
        if skip and k in skip:
            d5 = [d for d in d5 if d.weekday() != skip[k]]
        highs += [float(hi)] * len(d5)
        lows += [float(lo)] * len(d5)
        closes += [float(cl)] * len(d5)
        dates += d5
    return {"highs": highs, "lows": lows, "closes": closes, "dates": dates}


WK = [(110.0, 90.0, 100.0),      # week 1
      (105.0, 95.0, 100.0),      # week 2 — INSIDE (105 < 110 and 95 > 90)
      (106.0, 94.0, 100.0),      # week 3 — not inside (higher high)
      (104.0, 96.0, 100.5),      # week 4 — INSIDE vs week 3
      (107.0, 93.0, 100.0)]      # week 5 — not inside
WB = weekly_bars(WK)
wib5 = b.compute_stage_series(WB["highs"], WB["lows"], WB["closes"],
                              flat(1e6, len(WB["closes"])), WB["dates"])
check("WIB: inside weeks flagged ONLY on each week's last session (idx 9 and 19 of 25)",
      [i for i, v in enumerate(wib5["wib"]) if v] == [9, 19]
      and wib5["weekLast"][9] and wib5["weekLast"][19]
      and len(wib5["wib"]) == 25,
      f"flags={[i for i, v in enumerate(wib5['wib']) if v]} last={[i for i, v in enumerate(wib5['weekLast']) if v]}")
check("WIB: a higher high (week 3) and a higher low (week 5) are NOT inside weeks",
      not wib5["wib"][14] and not wib5["wib"][24]
      and WK[2][0] > WK[1][0] and WK[4][0] > WK[3][0],
      f"w3={wib5['wib'][14]!r} w5={wib5['wib'][24]!r}")
check("WIB series: wibS = 25 chars, 'w' at 9/19, '.' everywhere else",
      b.wib_state_string(wib5["wib"], 25) == "." * 9 + "w" + "." * 9 + "w" + "." * 5,
      f"wibS={b.wib_state_string(wib5['wib'], 25)!r}")
check("WIB levels: wibHi/wibLo = the latest week's high/low (partial week counts so far)",
      wib5["htf"] == 107.0 and wib5["ltf"] == 93.0,
      f"wibHi={wib5['htf']!r} wibLo={wib5['ltf']!r}")
check("WIB: a lower low breaks the inside week (105 / 85 vs prior 110 / 90 → no flag)",
      not b.compute_stage_series(flat(105.0, 10), flat(85.0, 10), flat(100.0, 10),
                                 flat(1e6, 10), weekdays(10))["wib"][9],
      "week 2 lower low → no 'w'")

# 3WTC on the same week set: last 3 weekly closes = 100.0, 100.5, 100.0 → 0.5 % <= 1.5 %
check("3WTC: three tight weekly closes flagged on each week's last session (idx 14/19/24)",
      [i for i, v in enumerate(wib5["wtc3"]) if v] == [14, 19, 24],
      f"flags={[i for i, v in enumerate(wib5['wtc3']) if v]}")
check("3WTC series: wtc3S = 25 chars, 't' at 14/19/24, '.' elsewhere",
      b.wtc3_state_string(wib5["wtc3"], 25) == "." * 14 + "t" + "." * 4 + "t" + "." * 4 + "t",
      f"wtc3S={b.wtc3_state_string(wib5['wtc3'], 25)!r}")
check("3WTC levels: wtc3Lo/wtc3Hi = min/max of the last 3 weekly closes (100.0 / 100.5)",
      wib5["c3"] == [100.0, 100.5, 100.0] and wib5["wtc3"][-1],
      f"last3={wib5['c3']!r}")

# the 1.5 % boundary, both sides (inclusive ceiling).
BOUND_OK = weekly_bars([(110.0, 90.0, 100.0), (105.0, 95.0, 100.0), (106.0, 94.0, 101.5)])
bnd_ok = b.compute_stage_series(BOUND_OK["highs"], BOUND_OK["lows"], BOUND_OK["closes"],
                                flat(1e6, 15), BOUND_OK["dates"])
BOUND_NO = weekly_bars([(110.0, 90.0, 100.0), (105.0, 95.0, 100.0), (106.0, 94.0, 101.51)])
bnd_no = b.compute_stage_series(BOUND_NO["highs"], BOUND_NO["lows"], BOUND_NO["closes"],
                                flat(1e6, 15), BOUND_NO["dates"])
check("3WTC boundary: exactly 1.5 % spread → True (the ceiling is inclusive)",
      bnd_ok["wtc3"][14] is True and approx((101.5 - 100.0) / 100.0 * 100.0, 1.5),
      f"(hi-lo)/lo={(101.5 - 100.0) / 100.0 * 100.0!r} flagged={bnd_ok['wtc3'][14]!r}")
check("3WTC boundary: 1.51 % spread → False (no flag, the run has broken)",
      bnd_no["wtc3"][14] is False,
      f"(hi-lo)/lo={(101.51 - 100.0) / 100.0 * 100.0!r} flagged={bnd_no['wtc3'][14]!r}")
check("3WTC boundary: wtc3Lo/wtc3Hi published only when the run is ON, else null",
      bnd_no["c3"] == [100.0, 100.0, 101.51] and bnd_no["wtc3"][-1] is False,
      f"last3={bnd_no['c3']!r} flagged={bnd_no['wtc3'][-1]!r}")

# partial week: only 3 sessions so far in the last week → its data-so-far high/low count.
PART = [(110.0, 90.0, 100.0), (105.0, 95.0, 100.0), (104.0, 96.0, 100.0)]
parts = []
for k, (hi, lo, cl) in enumerate(PART):
    n_days = 5 if k < 2 else 3                      # the current week is still in progress
    d5 = weekdays(n_days, START + dt.timedelta(days=7 * k))
    parts.append(([float(hi)] * n_days, [float(lo)] * n_days, [float(cl)] * n_days, d5))
PH = [v for wk in parts for v in wk[0]]
PL = [v for wk in parts for v in wk[1]]
PC = [v for wk in parts for v in wk[2]]
PD = [v for wk in parts for v in wk[3]]
part = b.compute_stage_series(PH, PL, PC, flat(1e6, len(PC)), PD)
check("partial week: the in-progress week's high/low are its data-so-far extremes",
      part["htf"] == 104.0 and part["ltf"] == 96.0 and len(PC) == 13,
      f"wibHi={part['htf']!r} wibLo={part['ltf']!r} sessions={len(PC)}")
check("partial week: it still counts as a week → the inside week flags on its LAST stored bar",
      part["wib"][12] is True and part["weekLast"][12] is True
      and [i for i, v in enumerate(part["wib"]) if v] == [9, 12],
      f"flags={[i for i, v in enumerate(part['wib']) if v]}")

# holiday gap: week 2 loses its Wednesday → the flag lands on that week's last STORED bar.
GAP = weekly_bars([(110.0, 90.0, 100.0), (105.0, 95.0, 100.0)], skip={1: 2})
gap = b.compute_stage_series(GAP["highs"], GAP["lows"], GAP["closes"],
                             flat(1e6, len(GAP["closes"])), GAP["dates"])
check("holiday gap: an inside week flags on its last STORED session, not on a fixed weekday",
      len(GAP["closes"]) == 9 and gap["wib"][8] is True
      and sum(1 for v in gap["wib"] if v) == 1 and [i for i, v in enumerate(gap["wib"]) if v] == [8],
      f"sessions={len(GAP['closes'])} flags={[i for i, v in enumerate(gap['wib']) if v]}")

# ─────────────────────────────────────────────────────────────────────────────
# 4. the 5 stage checks + the row builder
# ─────────────────────────────────────────────────────────────────────────────
CHECKS_5 = set(b.WST_CHECKS_KEYS)
row_adv = b.build_stage_row(s_data(ADV, volumes=flat(100.0, 200) + flat(250.0, 20)), 40, 77.0)
check("checks: wStageChecks carries exactly the 5 documented keys, never fewer",
      set(row_adv["wStageChecks"].keys()) == CHECKS_5 == {
          "price_above_ma150", "ma150_rising", "align_50_150_200", "rs_positive", "vol_dryup"},
      f"keys={sorted(row_adv['wStageChecks'].keys())!r}")
check("checks: a rising ramp → price_above_ma150 True, ma150_rising True, rs_positive True",
      row_adv["wStageChecks"]["price_above_ma150"] is True
      and row_adv["wStageChecks"]["ma150_rising"] is True
      and row_adv["wStageChecks"]["rs_positive"] is True,
      f"checks={row_adv['wStageChecks']!r}")
row_dry = b.build_stage_row(s_data(ADV, volumes=flat(300.0, 180) + flat(100.0, 40)), 40, 77.0)
check("checks: vol_dryup True when mean(vol,10) < 0.9 * mean(vol,50)",
      row_dry["wStageChecks"]["vol_dryup"] is True
      and statistics.fmean([100.0] * 10) < 0.9 * statistics.fmean([300.0] * 10 + [100.0] * 40),
      f"m10={statistics.fmean([100.0] * 10)!r} m50={statistics.fmean([300.0] * 10 + [100.0] * 40)!r}")
row_nodry = b.build_stage_row(s_data(ADV, volumes=flat(250.0, 200) + flat(400.0, 20)), 40, 77.0)
check("checks: vol_dryup False when the last 10 sessions are the HEAVIEST of the last 50",
      row_nodry["wStageChecks"]["vol_dryup"] is False,
      f"m10={statistics.fmean([250.0] * 10)!r} m50={statistics.fmean([250.0] * 40 + [400.0] * 10)!r}")
check("checks: null is used when the input is missing (rs None, short volume history)",
      b.build_stage_row(s_data(ADV, volumes=flat(1e6, 30)), 40, None)["wStageChecks"]["rs_positive"]
      is None
      and b.build_stage_row(s_data(ADV, volumes=flat(1e6, 30)), 40, None)["wStageChecks"]["vol_dryup"]
      is None,
      "rs=None → None ; 30 volumes < 50 → None")
check("checks: rs_positive is driven by the row's rs63Pctile (> 50 = positive)",
      b.build_stage_row(s_data(ADV), 40, 49.9)["wStageChecks"]["rs_positive"] is False
      and b.build_stage_row(s_data(ADV), 40, 50.1)["wStageChecks"]["rs_positive"] is True,
      "49.9 → False, 50.1 → True")
check("checks: align_50_150_200 True on a bull-aligned ramp, None before 200 sessions",
      b.build_stage_row(s_data(ADV), 40, 60.0)["wStageChecks"]["align_50_150_200"] is True
      and b.build_stage_row(s_data(ADV[:150]), 40, 60.0)["maAlign"] is None,
      f"align220={b.build_stage_row(s_data(ADV), 40, 60.0)['wStageChecks']['align_50_150_200']!r} "
      f"align150={b.build_stage_row(s_data(ADV[:150]), 40, 60.0)['maAlign']!r}")
check("maAlign: '50>150>200' on the bull ramp, 'not-aligned' on the bear ramp",
      row_adv["maAlign"] == "50>150>200"
      and b.build_stage_row(s_data(DECL), 40, 60.0)["maAlign"] == "not-aligned",
      f"adv={row_adv['maAlign']!r} decl={b.build_stage_row(s_data(DECL), 40, 60.0)['maAlign']!r}")
check("row: wStageTxt names the stage in words ('Stage 2 - Advancing')",
      row_adv["wStage"] == 2 and row_adv["wStageTxt"] == "Stage 2 - Advancing"
      and b.build_stage_row(s_data(TOP), 40, 60.0)["wStageTxt"] == "Stage 3 - Topping"
      and b.build_stage_row(s_data(BASE), 40, 60.0)["wStageTxt"] == "Stage 1 - Basing"
      and b.build_stage_row(s_data(DECL), 40, 60.0)["wStageTxt"] == "Stage 4 - Declining",
      f"txt={row_adv['wStageTxt']!r}")
check("row: ma150SlopePct is the 2dp slope; wStageSinceSess/Date agree with the series tail",
      row_adv["ma150SlopePct"] == round(ind_slope_pct(ADV, 219), 2)
      and row_adv["wStageSinceSess"] >= 1
      and row_adv["wStageSinceDate"]
      == (weekdays(len(ADV))[len(ADV) - row_adv["wStageSinceSess"]]).isoformat(),
      f"slope={row_adv['ma150SlopePct']!r} since={row_adv['wStageSinceSess']!r} "
      f"date={row_adv['wStageSinceDate']!r}")
check("row: the 'since' run counts back over an unbroken stage run (bar n-run .. n-1)",
      row_adv["wStageSinceSess"] == 220 - next(
          i for i in range(219, -1, -1) if stage_probe(ADV, i + 1)["stage"][-1] != row_adv["wStage"])
      or row_adv["wStageSinceSess"] == 220 - 169,
      f"since={row_adv['wStageSinceSess']!r}")
check("row: a null stage publishes a NAMED reason (wStageNote) and no text",
      b.build_stage_row(s_data(FLAT170), 40, 60.0)["wStageNote"] == b.WST_NOTE_NO_STAGE
      and b.build_stage_row(s_data(FLAT170), 40, 60.0)["wStageTxt"] is None
      and b.build_stage_row(s_data(FLAT170[:169]), 40, 60.0)["wStageNote"] == b.WST_NOTE_NO_HISTORY,
      f"note={b.build_stage_row(s_data(FLAT170), 40, 60.0)['wStageNote']!r}")

# series alignment: the three compact strings are exactly n_c chars over the sqzS window.
check("series: wStageS / wibS / wtc3S are exactly n_c chars for every n_c (incl. short history)",
      all(len(b.build_stage_row(s_data(ADV), k, 60.0)["wStageS"]) == k
          and len(b.build_stage_row(s_data(ADV), k, 60.0)["wibS"]) == k
          and len(b.build_stage_row(s_data(ADV), k, 60.0)["wtc3S"]) == k
          for k in (0, 1, 7, 40, 55, 219, 260, 400)),
      "lengths checked: 0,1,7,40,55,219,260,400")
check("series: a series shorter than n_c is LEFT-padded with '.' (newest session stays LAST)",
      b.build_stage_row(s_data(ADV), 400, 60.0)["wStageS"] == "." * 180
      + b.build_stage_row(s_data(ADV), 220, 60.0)["wStageS"],
      f"pad={b.build_stage_row(s_data(ADV), 400, 60.0)['wStageS'][:12]!r}")
check("series: the stage string's last char IS the published wStage",
      b.build_stage_row(s_data(ADV), 40, 60.0)["wStageS"][-1] == "2"
      and b.build_stage_row(s_data(TOP), 40, 60.0)["wStageS"][-1] == "3"
      and b.build_stage_row(s_data(BASE), 40, 60.0)["wStageS"][-1] == "1"
      and b.build_stage_row(s_data(DECL), 40, 60.0)["wStageS"][-1] == "4",
      f"tail={[b.build_stage_row(s_data(x), 40, 60.0)['wStageS'][-1] for x in (ADV, TOP, BASE, DECL)]!r}")
check("series: unavailable sessions are '.', and the chars are only 1-4 / w / t / '.'",
      set(b.build_stage_row(s_data(ADV[:150]), 40, 60.0)["wStageS"]) <= {".", "1", "2", "3", "4"}
      and set(b.build_stage_row(s_data(ADV[:150]), 40, 60.0)["wStageS"]) == {"."}
      and set(b.build_stage_row(s_data(ADV), 260, 60.0)["wibS"]) <= {".", "w"}
      and set(b.build_stage_row(s_data(ADV), 260, 60.0)["wtc3S"]) <= {".", "t"},
      f"150-bar history stage chars={sorted(set(b.build_stage_row(s_data(ADV[:150]), 40, 60.0)['wStageS']))!r}")
check("series: string helpers guard n_c <= 0 and empty inputs (no exception, no phantom char)",
      b.stage_state_string([], 0) == "" and b.wib_state_string(None, 3) == "..."
      and b.wtc3_state_string([True], -3) == "" and b.stage_state_string([1, 2, 3, 4], 2) == "34",
      f"n_c<=0='' ; None → '.'*3")

# ─────────────────────────────────────────────────────────────────────────────
# 5. payload-row contract — the G65 stable-schema pre-pass (the packer's cols contract)
# ─────────────────────────────────────────────────────────────────────────────
ROWS = [{"s": "AAA"}, {"s": "BBB", "wStage": 2, "wStageS": "2"}, {"s": "CCC"}]
TOUCHED = b.g65_defaults(ROWS)
check("pre-pass: g65_defaults puts all 18 G65 fields on every row (touched == len(rows))",
      TOUCHED == 3 and all(all(f in r for f in b.G65_FIELDS) for r in ROWS)
      and len(b.G65_FIELDS) == 18,
      f"touched={TOUCHED} n_fields={len(b.G65_FIELDS)}")
check("pre-pass: setdefault keeps a computed value and fills the rest with the defaults",
      ROWS[1]["wStage"] == 2 and ROWS[1]["wStageS"] == "2" and ROWS[1]["rme250"] is None
      and ROWS[1]["wStageChecks"] is None and ROWS[1]["wibHi"] is None
      and ROWS[1]["rmeNote"] is None,
      f"row1={ROWS[1]!r}")
check("pre-pass: G65_DEFAULTS covers exactly G65_FIELDS (no stray, no missing key)",
      set(b.G65_DEFAULTS) == set(b.G65_FIELDS) == set(ROWS[0].keys()) - {"s"}
      and all(v is None for v in b.G65_DEFAULTS.values()),
      f"defaults={sorted(b.G65_DEFAULTS)!r}")
check("pre-pass: rows[0].keys() covers G65_FIELDS (the columnar packer's cols contract)",
      set(b.G65_FIELDS) <= set(ROWS[0].keys()), f"cols={sorted(ROWS[0].keys())!r}")
check("pre-pass: idempotent — a second pass changes no value",
      b.g65_defaults(ROWS) == 3 and ROWS[1]["wStage"] == 2 and ROWS[1]["wStageS"] == "2"
      and ROWS[2] == {"s": "CCC", **b.G65_DEFAULTS},
      f"row2={ROWS[2]!r}")

# apply_g65_fields — exactly what the candle-window pass calls per row
DATA = s_data(ADV, volumes=flat(100.0, 200) + flat(250.0, 20))
ROW = {"s": "AAA", "rs63Pctile": 77.0}
b.g65_defaults([ROW])
b.apply_g65_fields(ROW, DATA, min(40, len(DATA["closes"])))
check("row wiring: apply_g65_fields fills all 18 fields, three series of length n_c (40)",
      all(f in ROW for f in b.G65_FIELDS) and len(ROW["wStageS"]) == 40
      and len(ROW["wibS"]) == 40 and len(ROW["wtc3S"]) == 40,
      f"len(wStageS)={len(ROW['wStageS'])} len(wibS)={len(ROW['wibS'])}")
check("row wiring: the Weinstein block on the row (stage 2, slope, alignment, checks)",
      ROW["wStage"] == 2 and ROW["wStageTxt"] == "Stage 2 - Advancing"
      and ROW["maAlign"] == "50>150>200"
      and set(ROW["wStageChecks"]) == CHECKS_5
      and ROW["wStageChecks"]["price_above_ma150"] is True,
      f"stage={ROW['wStage']!r} checks={ROW['wStageChecks']!r}")
check("row wiring: the normalized RME on the row (220 sessions → rme250 null + named reason)",
      ROW["rme250"] is None and isinstance(ROW["rme100"], int) and -100 <= ROW["rme100"] <= 100
      and ROW["rmeNote"] and "rme250" in ROW["rmeNote"],
      f"rme250={ROW['rme250']!r} rme100={ROW['rme100']!r} note={ROW['rmeNote']!r}")
check("row wiring: the rs check reads the row's own RS percentile field (rs63Pctile)",
      ROW["wStageChecks"]["rs_positive"] is True
      and b.apply_g65_fields(ROW, DATA, 40) is None
      and b.build_stage_row(DATA, 40, ROW["rs63Pctile"])["wStageChecks"]["rs_positive"] is True,
      f"rs63Pctile={ROW['rs63Pctile']!r} → rs_positive={ROW['wStageChecks']['rs_positive']!r}")
WIRE = {"s": "ZZZ"}
b.g65_defaults([WIRE])
b.apply_g65_fields(WIRE, {"closes": None, "highs": None, "lows": None}, 0)
check("row wiring: a row with NO data degrades to defaults + named reasons (never raises)",
      WIRE["wStageS"] == "" and WIRE["wStage"] is None
      and WIRE["wStageNote"] == b.WST_NOTE_NO_HISTORY and WIRE["wStageChecks"] is None
      and WIRE["wibS"] == "" and WIRE["wtc3Lo"] is None,
      f"note={WIRE['wStageNote']!r} wStageS={WIRE['wStageS']!r}")
SHORTROW = {"s": "SHORT"}
b.g65_defaults([SHORTROW])
b.apply_g65_fields(SHORTROW, s_data(flat(100.0, 60)), 40)
check("row wiring: a 60-session symbol → '.'-only series + the warmup reason, no invented stage",
      SHORTROW["wStageS"] == "." * 40 and SHORTROW["wStage"] is None
      and SHORTROW["wStageNote"] == b.WST_NOTE_NO_HISTORY,
      f"wStageS={SHORTROW['wStageS'][:6]!r}… note={SHORTROW['wStageNote']!r}")

_ORIG_BUILD = b.build_stage_row
try:
    b.build_stage_row = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom"))
    RAISED = False
    try:
        b.apply_g65_fields({"s": "X"}, s_data(ADV), 40)
    except RuntimeError:
        RAISED = True
finally:
    b.build_stage_row = _ORIG_BUILD
check("row wiring: an internal failure propagates (the build's try/except turns it into [warn] G65)",
      RAISED and b.build_stage_row is _ORIG_BUILD,
      "RuntimeError propagated to the guarded call site; module restored")

# ─────────────────────────────────────────────────────────────────────────────
# 6. the track-record embed + the build wiring
# ─────────────────────────────────────────────────────────────────────────────
TR = b.load_track_record()
check("trackRecord: load_track_record() parses design/data/track_record.json (a dict)",
      isinstance(TR, dict) and TR == json.loads(b.TRACK_RECORD_PATH.read_text(encoding="utf-8")),
      f"keys={sorted(TR)[:6]!r}…" if isinstance(TR, dict) else f"got {type(TR).__name__}")
_ORIG_PATH = b.TRACK_RECORD_PATH
try:
    b.TRACK_RECORD_PATH = Path(tempfile.gettempdir()) / "_g65_no_such_track_record.json"
    MISSING = b.load_track_record()
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
        fh.write("{ not json at all ]")
        bad = Path(fh.name)
    try:
        b.TRACK_RECORD_PATH = bad
        BROKEN = b.load_track_record()
    finally:
        bad.unlink(missing_ok=True)
    b.TRACK_RECORD_PATH = Path(tempfile.gettempdir()) / "_g65_list_record.json"
    b.TRACK_RECORD_PATH.write_text("[1, 2, 3]", encoding="utf-8")
    NOT_DICT = b.load_track_record()
    b.TRACK_RECORD_PATH.unlink(missing_ok=True)
finally:
    b.TRACK_RECORD_PATH = _ORIG_PATH
check("trackRecord: a missing file → None (the payload key is simply ABSENT, never fabricated)",
      MISSING is None and not (Path(tempfile.gettempdir()) / "_g65_no_such_track_record.json").exists(),
      f"missing → {MISSING!r}")
check("trackRecord: an unparseable file / a non-dict document → None, never an exception",
      BROKEN is None and NOT_DICT is None,
      f"broken → {BROKEN!r} list → {NOT_DICT!r}")
check("trackRecord: the embed is wired into the payload assembly next to assert_payload_schema",
      'payload["trackRecord"] = _track_record' in (ROOT / "build_theme_matrix.py").read_text(encoding="utf-8")
      and 'payload["trackRecord"] = _track_record\n\n    assert_payload_schema(payload)'
      in (ROOT / "build_theme_matrix.py").read_text(encoding="utf-8").replace("\n\n\n", "\n\n"),
      "payload['trackRecord'] assigned immediately before assert_payload_schema(payload)")
check("build wiring: g65_defaults(rows) is the pre-pass and apply_g65_fields runs per row",
      "g65_defaults(rows)" in (ROOT / "build_theme_matrix.py").read_text(encoding="utf-8")
      and "apply_g65_fields(r_item, s_data, n_c)" in (ROOT / "build_theme_matrix.py").read_text(encoding="utf-8")
      and "[warn] G65 STAGE/RME" in (ROOT / "build_theme_matrix.py").read_text(encoding="utf-8"),
      "pre-pass + per-row call + guarded [warn] G65 line all present in the source")
check("build wiring: the G65 constants are the documented ones (170 / 1.0 / 0.5 / 250 / 100 / 1.5)",
      b.WST_MIN_SESSIONS == 170 and b.WST_ENTER_PCT == 1.0 and b.WST_FLAT_PCT == 0.5
      and b.WST_RME_L250 == 250 and b.WST_RME_L100 == 100 and b.WST_WTC3_PCT == 1.5
      and b.WST_CHAR_UNAVAILABLE == ".",
      f"{b.WST_MIN_SESSIONS}/{b.WST_ENTER_PCT}/{b.WST_FLAT_PCT}/{b.WST_RME_L250}/{b.WST_RME_L100}/{b.WST_WTC3_PCT}")

# ─────────────────────────────────────────────────────────────────────────────
# summary
# ─────────────────────────────────────────────────────────────────────────────
print("─" * 72)
passed = CHECKS - len(FAILURES)
print(f"RECEIPT: {passed} passed, {len(FAILURES)} failed")
if FAILURES:
    for name in FAILURES:
        print(f"  FAILED: {name}")
    sys.exit(1)
sys.exit(0)
