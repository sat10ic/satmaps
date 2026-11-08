#!/usr/bin/env python3
"""G63 fixture suite — TTM Squeeze (Bollinger-in-Keltner) + RME (extension from the 10-EMA).

Standalone + deterministic: no data store, no bhavcopy, no network. Every fixture is a
hand-built OHLC series whose expectation is derived INDEPENDENTLY in this file —
statistics.pstdev for the Bollinger stdev, explicit arithmetic for the Wilder ATR seed,
fractions.Fraction for the EMA recursion — never copied out of the module under test.

SPEC CITED:
  * PUBLIC TTM Squeeze formula (John Carter, "Mastering the Trade"): the squeeze is the
    Bollinger band (SMA20 ± 2·σ_population) contracting INSIDE the Keltner channel
    (SMA20 ± 1.5·ATR20, ATR20 = Wilder RMA of true range); the momentum histogram is the
    least-squares regression slope of (close − SMA20(typicalPrice)) over the last 20 bars,
    typicalPrice = (high + low + close) / 3.
  * RME is OUR documented definition, not a port — the vendor that publishes an extension
    read of this kind (DeepVue) does not publish its formula. ema10 = EMA(close, 10) with
    α = 2/11 seeded on the first close; ext10Pct = ((px / ema10) − 1)·100;
    ext10Adr = ext10Pct / adr20 (adr20 = the row's ADR20 in % of price).

Usage:  python tools/test_squeeze_rme.py     (exit 0 = all PASS, exit 1 = at least one FAIL)
"""
from __future__ import annotations

import math
import statistics
import sys
from fractions import Fraction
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


def bands(half_range: float, closes: list[float]) -> tuple[list[float], list[float]]:
    """(highs, lows) = close ± half_range — symmetric bars, so typicalPrice == close."""
    return ([c + half_range for c in closes], [c - half_range for c in closes])


# ─────────────────────────────────────────────────────────────────────────────
# 1. Bollinger / Keltner arithmetic on a constructed series with known σ and ATR
# ─────────────────────────────────────────────────────────────────────────────
# Alternating 99/101 closes (40 bars): mean of any full window 100.0, POPULATION stdev 1.0
# exactly (a ddof=1 sample stdev would be sqrt(20/19) ≈ 1.02598 — this fixture catches that
# mistake). Every bar has h = 101.5, l = 98.5 → true range 3.0 on every bar → Wilder
# RMA(20) = 3.0 exactly.
CLOSES_ALT = [99.0, 101.0] * 20
H_ALT, L_ALT = [101.5] * 40, [98.5] * 40
SQ_ALT = b.compute_ttm_squeeze(H_ALT, L_ALT, CLOSES_ALT)

check("BB/KC: Bollinger = SMA20 ± 2·σ_pop (alternating fixture → exactly 102 / 98)",
      approx(SQ_ALT["bbUpper"][-1], 102.0) and approx(SQ_ALT["bbLower"][-1], 98.0),
      f"bbUpper={SQ_ALT['bbUpper'][-1]!r} bbLower={SQ_ALT['bbLower'][-1]!r}")
check("BB/KC: population stdev (ddof=0), verified against statistics.pstdev",
      approx(SQ_ALT["bbUpper"][-1] - 100.0, 2.0 * statistics.pstdev(CLOSES_ALT)),
      f"half-width={SQ_ALT['bbUpper'][-1] - 100.0!r} vs 2·pstdev={2.0 * statistics.pstdev(CLOSES_ALT)!r}")
check("BB/KC: Keltner = SMA20 ± 1.5·ATR20 (ATR20 = Wilder RMA of TR = 3.0 → 104.5 / 95.5)",
      approx(SQ_ALT["kcUpper"][-1], 104.5) and approx(SQ_ALT["kcLower"][-1], 95.5),
      f"kcUpper={SQ_ALT['kcUpper'][-1]!r} kcLower={SQ_ALT['kcLower'][-1]!r}")
check("BB/KC: 19-bar warmup is None, bar 19 is the first computed state",
      all(v is None for v in SQ_ALT["bbUpper"][:19]) and SQ_ALT["bbUpper"][19] is not None
      and SQ_ALT["squeezeOn"][18] is None,
      f"bbUpper[:19] all None={all(v is None for v in SQ_ALT['bbUpper'][:19])} squeezeOn[18]={SQ_ALT['squeezeOn'][18]!r}")

# ─────────────────────────────────────────────────────────────────────────────
# 2. squeeze ON → release transition produces '!' exactly on the transition bar
# ─────────────────────────────────────────────────────────────────────────────
# 40 tight alternating bars (squeeze ON: BB half-width 4·σ/2 = 2.0 < KC half-width 1.5·3 = 4.5)
# then ONE shock bar (h 130, l 129, c 130 vs prior close 101): TR = 29 lifts ATR20 to
# (3·19 + 29)/20 = 4.3 → KC half-width 6.45, while σ of the last 20 closes jumps to ≈ 6.599
# → BB half-width ≈ 13.20 > 6.45 → squeeze OFF on that bar only = the release day.
H_REL = H_ALT + [130.0]
L_REL = L_ALT + [129.0]
C_REL = CLOSES_ALT + [130.0]
SQ_REL = b.compute_ttm_squeeze(H_REL, L_REL, C_REL)
SD_REL = statistics.pstdev(C_REL[-20:])          # independent arithmetic, computed here
FULL_REL = b.build_squeeze_row(H_REL, L_REL, C_REL, 41)["sqzS"]
TRANSITIONS = [i for i in range(1, 41)
               if SQ_REL["squeezeOn"][i - 1] is True and SQ_REL["squeezeOn"][i] is False]

check("release: ON on the tight bar, OFF on the shock bar, exactly one release flag",
      SQ_REL["squeezeOn"][39] is True and SQ_REL["squeezeOn"][40] is False
      and SQ_REL["release"][40] is True and sum(SQ_REL["release"]) == 1
      and SQ_REL["sqzRel"] is True and SQ_REL["sqzOn"] is False,
      f"on[39]={SQ_REL['squeezeOn'][39]!r} on[40]={SQ_REL['squeezeOn'][40]!r} release_sum={sum(SQ_REL['release'])}")
check("release: shock-bar math — KC half-width 6.45 (=1.5·4.3), BB half-width 2·pstdev(last 20)",
      approx(SQ_REL["kcUpper"][40] - 101.55, 1.5 * 4.3)
      and approx(SQ_REL["bbUpper"][40] - 101.55, 2.0 * SD_REL)
      and 2.0 * SD_REL > 1.5 * 4.3,
      f"kc_half={SQ_REL['kcUpper'][40] - 101.55!r} bb_half={SQ_REL['bbUpper'][40] - 101.55!r} (2·pstdev={2.0 * SD_REL!r})")
check("release: '!' marks the transition bar and nothing else (indices agree exactly)",
      [i for i, ch in enumerate(FULL_REL) if ch == b.SQZ_CHAR_RELEASE] == TRANSITIONS == [40],
      f"'!' at {[i for i, ch in enumerate(FULL_REL) if ch == b.SQZ_CHAR_RELEASE]} vs transitions {TRANSITIONS}")
check("release: full window string = 19 warmup '/' + 21 'o' + 1 '!' (oldest → newest)",
      FULL_REL == "/" * 19 + "o" * 21 + "!", f"len={len(FULL_REL)} head={FULL_REL[:21]} tail={FULL_REL[-3:]}")

# ─────────────────────────────────────────────────────────────────────────────
# 3. state-char mapping on a hand-built state list (independent of any price math)
# ─────────────────────────────────────────────────────────────────────────────
STATE = [False, True, True, False, False, None, True]      # per bar, oldest → newest
REL = [False, False, False, True, False, False, False]     # release exactly at index 3
check("sqzS chars: '.' off · 'o' on · '!' release (ON previous bar) · '/' unknown",
      b.squeeze_state_string(STATE, REL, 7) == ".oo!./o",
      f"got {b.squeeze_state_string(STATE, REL, 7)!r}")
check("sqzS chars: the literals are the documented ones",
      (b.SQZ_CHAR_ON, b.SQZ_CHAR_OFF, b.SQZ_CHAR_RELEASE, b.SQZ_CHAR_UNKNOWN) == ("o", ".", "!", "/"),
      f"{(b.SQZ_CHAR_ON, b.SQZ_CHAR_OFF, b.SQZ_CHAR_RELEASE, b.SQZ_CHAR_UNKNOWN)!r}")

# ─────────────────────────────────────────────────────────────────────────────
# 4. momentum — linreg slope of (close − SMA20(typicalPrice)), sign follows the trend
# ─────────────────────────────────────────────────────────────────────────────
# h = c + 0.5, l = c − 0.5 → typicalPrice == close exactly, so the regression input is
# close − SMA20(close). Stepped series: 30 flat bars, then two 10-bar steps. The up and
# down fixtures are antisymmetric, so the fitted slopes must be exact negatives.
STEP_UP = [100.0] * 30 + [101.0] * 10 + [103.0] * 10
STEP_DN = [100.0] * 30 + [99.0] * 10 + [97.0] * 10
H_UP, L_UP = bands(0.5, STEP_UP)
H_DN, L_DN = bands(0.5, STEP_DN)
SQ_UP = b.compute_ttm_squeeze(H_UP, L_UP, STEP_UP)
SQ_DN = b.compute_ttm_squeeze(H_DN, L_DN, STEP_DN)
MOM_UP, MOM_DN = SQ_UP["momentum"][-1], SQ_DN["momentum"][-1]

check("momentum: warmup boundary — None at bar 37, a value from bar 38 (39 bars needed)",
      SQ_UP["momentum"][37] is None and SQ_UP["momentum"][38] is not None,
      f"mom[37]={SQ_UP['momentum'][37]!r} mom[38]={SQ_UP['momentum'][38]!r}")
check("momentum: sign flips — rising steps > 0, falling steps < 0",
      MOM_UP is not None and MOM_DN is not None and MOM_UP > 0 > MOM_DN,
      f"up={MOM_UP!r} down={MOM_DN!r}")
check("momentum: the antisymmetric fixtures give exact opposite slopes",
      approx(MOM_UP, -MOM_DN), f"up={MOM_UP!r} −down={-MOM_DN!r}")
check("momentum: today's value is published as sqzMom (round 2), matching the series tail",
      SQ_UP["sqzMom"] == round(MOM_UP, 2) and SQ_DN["sqzMom"] == round(MOM_DN, 2)
      and SQ_UP["sqzMom"] > 0 > SQ_DN["sqzMom"],
      f"sqzMom up={SQ_UP['sqzMom']!r} down={SQ_DN['sqzMom']!r}")

# ─────────────────────────────────────────────────────────────────────────────
# 5. window alignment — sqzS is exactly n_c chars, oldest → newest (the rmvS window)
# ─────────────────────────────────────────────────────────────────────────────
check("window: sqzS length == n_c for every n_c (including a shorter-than-window series)",
      all(len(b.build_squeeze_row(H_REL, L_REL, C_REL, k)["sqzS"]) == k
          for k in (0, 1, 7, 19, 20, 39, 40, 41, 55)),
      "lengths checked: 0,1,7,19,20,39,40,41,55")
check("window: the n_c window is the TAIL of the series — oldest→newest, newest bar last",
      b.build_squeeze_row(H_REL, L_REL, C_REL, 40)["sqzS"] == FULL_REL[-40:]
      and FULL_REL[-40:][0] == FULL_REL[1] and FULL_REL[-1] == b.SQZ_CHAR_RELEASE,
      f"n_c=40 tail starts at series bar 1: {b.build_squeeze_row(H_REL, L_REL, C_REL, 40)['sqzS'][:3]!r}")
check("window: a series shorter than n_c is LEFT-padded with '/', newest bar still last",
      b.build_squeeze_row(H_REL, L_REL, C_REL, 55)["sqzS"] == "/" * 14 + FULL_REL,
      f"padding={b.build_squeeze_row(H_REL, L_REL, C_REL, 55)['sqzS'][:15]!r}")
check("window: today's fields agree with the string tail ('!' ⇒ sqzRel True, sqzOn False)",
      b.build_squeeze_row(H_REL, L_REL, C_REL, 40)["sqzRel"] is True
      and b.build_squeeze_row(H_REL, L_REL, C_REL, 40)["sqzOn"] is False,
      "release day: sqzRel True, sqzOn False")

# ─────────────────────────────────────────────────────────────────────────────
# 6. guards — short history, empty series, zero range, missing bands: never raise
# ─────────────────────────────────────────────────────────────────────────────
SHORT = b.compute_ttm_squeeze([100.0] * 5, [99.0] * 5, [100.0] * 5)
check("guards: 5 bars → no state (None), no momentum, sqzRel False, sqzMom None",
      SHORT["bars"] == 5 and all(v is None for v in SHORT["squeezeOn"])
      and all(v is None for v in SHORT["momentum"]) and SHORT["sqzOn"] is None
      and SHORT["sqzRel"] is False and SHORT["sqzMom"] is None,
      f"bars={SHORT['bars']} sqzOn={SHORT['sqzOn']!r} sqzMom={SHORT['sqzMom']!r}")
EMPTY = b.compute_ttm_squeeze([], [], [])
check("guards: empty series → empty series out, sqzOn None, no exception",
      EMPTY["bars"] == 0 and EMPTY["bbUpper"] == [] and EMPTY["squeezeOn"] == []
      and EMPTY["momentum"] == [] and EMPTY["sqzOn"] is None and EMPTY["sqzRel"] is False,
      f"bars={EMPTY['bars']}")
check("guards: None highs/lows fall back to closes (no crash)",
      b.compute_ttm_squeeze(None, None, [100.0] * 25)["bars"] == 25
      and b.compute_ttm_squeeze(None, None, None)["bars"] == 0,
      "highs/lows None → closes; closes None → 0 bars")
FLAT = b.compute_ttm_squeeze([100.0] * 25, [100.0] * 25, [100.0] * 25)
check("guards: zero range — computable and OFF (strict inequalities, no division by zero)",
      FLAT["squeezeOn"][-1] is False and FLAT["sqzOn"] is False
      and approx(FLAT["bbUpper"][-1], 100.0) and approx(FLAT["kcUpper"][-1], 100.0)
      and b.build_squeeze_row([100.0] * 25, [100.0] * 25, [100.0] * 25, 25)["sqzS"] == "/" * 19 + "." * 6,
      f"squeezeOn={FLAT['squeezeOn'][-1]!r} kcUpper={FLAT['kcUpper'][-1]!r}")
check("guards: squeeze_state_string handles n_c <= 0 and an empty state list",
      b.squeeze_state_string([], [], 0) == "" and b.squeeze_state_string(None, None, 10) == "/" * 10
      and b.squeeze_state_string(STATE, REL, -3) == "",
      "n_c=0 → '' ; n_c=10 with no states → '//////////'")
check("guards: build_squeeze_row on a 3-bar series → '///', sqzOn None, no exception",
      b.build_squeeze_row([1.0, 2.0, 3.0], [0.5, 1.5, 2.5], [1.0, 2.0, 3.0], 3)["sqzS"] == "///",
      "3 bars < 20-bar warmup → all '/'")

# ─────────────────────────────────────────────────────────────────────────────
# 7. RME arithmetic — ema10 (α = 2/11), ext10Pct, ext10Adr — exact on synthetic closes
# ─────────────────────────────────────────────────────────────────────────────
RME_FLAT = b.compute_rme(105.0, [100.0] * 20, 2.5)
check("RME: flat closes → ema10 == 100 exactly; px 105 vs ADR 2.5 → +5.0% = 2.0 ADR20",
      RME_FLAT["ema10"] == 100.0 and RME_FLAT["ext10Pct"] == 5.0 and RME_FLAT["ext10Adr"] == 2.0
      and RME_FLAT["ext10Note"] is None,
      f"ema10={RME_FLAT['ema10']!r} ext10Pct={RME_FLAT['ext10Pct']!r} ext10Adr={RME_FLAT['ext10Adr']!r}")

# closes 100 → 110 with α = 2/11: ema = 100 + 10·(2/11) = 1120/11 (exact rational)
EMA_EXACT = Fraction(100) + Fraction(10) * Fraction(2, 11)
PCT_EXACT = (Fraction(110) / EMA_EXACT - 1) * 100            # = 225/28 ≈ 8.035714
ADR_EXACT = PCT_EXACT / 4                                     # ≈ 2.0089286
RME_EXACT = b.compute_rme(110.0, [100.0, 110.0], 4.0)
check("RME: two-bar EMA is exactly 1120/11 (seed = first close, α = 2/11)",
      approx(RME_EXACT["ema10"], float(EMA_EXACT), 1e-12),
      f"ema10={RME_EXACT['ema10']!r} exact={float(EMA_EXACT)!r}")
check("RME: ext10Pct / ext10Adr exact vs rational arithmetic (8.04% → 2.01 ADR)",
      RME_EXACT["ext10Pct"] == round(float(PCT_EXACT), 2) == 8.04
      and RME_EXACT["ext10Adr"] == round(float(ADR_EXACT), 2) == 2.01,
      f"ext10Pct={RME_EXACT['ext10Pct']!r} ext10Adr={RME_EXACT['ext10Adr']!r}")
EMA_MIX = b.compute_ema_series([100.0, float("nan"), 110.0])
check("RME: EMA series is aligned 1:1; a non-finite bar is None and does not update the EMA",
      len(b.compute_ema_series([100.0] * 20)) == 20 and b.compute_ema_series([]) == []
      and EMA_MIX[1] is None and approx(EMA_MIX[2], float(EMA_EXACT), 1e-12),
      f"series(ddof-safe)={EMA_MIX!r}")

# ─────────────────────────────────────────────────────────────────────────────
# 8. RME guards — every null path is a named reason in ext10Note, never a silent None
# ─────────────────────────────────────────────────────────────────────────────
G_PX = b.compute_rme(None, [100.0] * 20, 2.5)
G_NOEMA = b.compute_rme(105.0, [], 2.5)
G_ZEMA = b.compute_rme(105.0, [0.0, 0.0], 2.5)
G_NOADR = b.compute_rme(105.0, [100.0] * 20, None)
G_ZADR = b.compute_rme(105.0, [100.0] * 20, 0.0)
G_NADR = b.compute_rme(105.0, [100.0] * 20, -2.0)
check("RME guard: px missing → both None + named reason",
      G_PX["ext10Pct"] is None and G_PX["ext10Adr"] is None
      and G_PX["ext10Note"] == b.RME_NOTE_PX == "px missing",
      f"note={G_PX['ext10Note']!r}")
check("RME guard: no closes → 'ema10 unavailable' (both None)",
      G_NOEMA["ext10Pct"] is None and G_NOEMA["ext10Adr"] is None
      and G_NOEMA["ext10Note"] == b.RME_NOTE_NO_EMA == "ema10 unavailable",
      f"note={G_NOEMA['ext10Note']!r}")
check("RME guard: ema10 <= 0 → 'ema10<=0' (no division by zero)",
      G_ZEMA["ext10Pct"] is None and G_ZEMA["ext10Adr"] is None
      and G_ZEMA["ext10Note"] == b.RME_NOTE_EMA_ZERO == "ema10<=0",
      f"ema10={G_ZEMA['ema10']!r} note={G_ZEMA['ext10Note']!r}")
check("RME guard: adr20 missing → ext10Adr None, ext10Pct still published, reason named",
      G_NOADR["ext10Adr"] is None and G_NOADR["ext10Pct"] == 5.0
      and G_NOADR["ext10Note"] == b.RME_NOTE_NO_ADR == "adr20 missing",
      f"ext10Pct={G_NOADR['ext10Pct']!r} note={G_NOADR['ext10Note']!r}")
check("RME guard: adr20 <= 0 (zero and negative) → 'adr20<=0', ext10Adr None",
      G_ZADR["ext10Adr"] is None and G_ZADR["ext10Note"] == b.RME_NOTE_ADR_ZERO == "adr20<=0"
      and G_NADR["ext10Adr"] is None and G_NADR["ext10Note"] == b.RME_NOTE_ADR_ZERO
      and G_ZADR["ext10Pct"] == 5.0 and G_NADR["ext10Pct"] == 5.0,
      f"note0={G_ZADR['ext10Note']!r} note−={G_NADR['ext10Note']!r}")
check("RME guard: a clean row carries no note (ext10Note None)",
      b.compute_rme(105.0, [100.0] * 20, 2.5)["ext10Note"] is None,
      "happy path → no reason")

# ─────────────────────────────────────────────────────────────────────────────
# 9. payload-row contract — the setdefault pre-pass puts all 7 fields on EVERY row
# ─────────────────────────────────────────────────────────────────────────────
ROWS = [{"s": "AAA"}, {"s": "BBB", "sqzOn": True, "sqzS": "o"}, {"s": "CCC"}]
TOUCHED = b.g63_defaults(ROWS)
check("pre-pass: g63_defaults puts all 7 G63 fields on every row (touched == len(rows))",
      TOUCHED == 3 and all(all(f in r for f in b.G63_FIELDS) for r in ROWS),
      f"touched={TOUCHED} fields={b.G63_FIELDS!r}")
check("pre-pass: setdefault keeps a computed value and fills the rest with the documented defaults",
      ROWS[1]["sqzOn"] is True and ROWS[1]["sqzS"] == "o" and ROWS[1]["sqzRel"] is False
      and ROWS[1]["sqzMom"] is None and ROWS[1]["ext10Adr"] is None
      and ROWS[1]["ext10Pct"] is None and ROWS[1]["ext10Note"] is None,
      f"row1={ROWS[1]!r}")
check("pre-pass: rows[0].keys() covers G63_FIELDS (the columnar packer's cols contract)",
      set(b.G63_FIELDS) <= set(ROWS[0].keys()), f"cols={sorted(ROWS[0].keys())!r}")
check("pre-pass: idempotent — a second pass changes no value",
      (b.g63_defaults(ROWS) == 3 and ROWS[1]["sqzOn"] is True and ROWS[1]["sqzS"] == "o"
       and ROWS[2] == {"s": "CCC", **b.G63_DEFAULTS}),
      f"row2={ROWS[2]!r}")

# apply_g63_fields — exactly what the candle-window pass calls per row
DATA = {"closes": [100.0] * 20, "highs": [100.5] * 20, "lows": [99.5] * 20}
ROW = {"s": "AAA", "px": 105.0, "adr20": 2.5}
b.g63_defaults([ROW])
b.apply_g63_fields(ROW, DATA, min(40, len(DATA["closes"])))
check("row wiring: apply_g63_fields fills all 7 fields, sqzS length == n_c (20)",
      all(f in ROW for f in b.G63_FIELDS) and len(ROW["sqzS"]) == 20,
      f"len(sqzS)={len(ROW['sqzS'])}")
check("row wiring: tight flat series → 'o' today, '/' warmup behind it (no fabricated state)",
      ROW["sqzS"] == "/" * 19 + "o" and ROW["sqzOn"] is True and ROW["sqzRel"] is False,
      f"sqzS={ROW['sqzS']!r} sqzOn={ROW['sqzOn']!r}")
check("row wiring: RME on the row — +5.0% and 2.0 ADR20 (px 105, ema10 100, adr20 2.5)",
      ROW["ext10Pct"] == 5.0 and ROW["ext10Adr"] == 2.0 and ROW["ext10Note"] is None,
      f"ext10Pct={ROW['ext10Pct']!r} ext10Adr={ROW['ext10Adr']!r}")
check("row wiring: sqzMom None on a 20-bar series (momentum needs 39 bars, never invented)",
      ROW["sqzMom"] is None, f"sqzMom={ROW['sqzMom']!r}")
WIRE = {"px": None, "adr20": None}
b.g63_defaults([WIRE])
b.apply_g63_fields(WIRE, {"closes": None}, 0)
check("row wiring: a row with no data degrades to the defaults + a named RME reason",
      WIRE["sqzS"] == "" and WIRE["sqzOn"] is None and WIRE["ext10Pct"] is None
      and WIRE["ext10Note"] == b.RME_NOTE_PX,
      f"sqzS={WIRE['sqzS']!r} ext10Note={WIRE['ext10Note']!r}")

_ORIG_BUILD = b.build_squeeze_row
try:
    b.build_squeeze_row = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom"))
    RAISED = False
    try:
        b.apply_g63_fields({"px": 1.0}, {"closes": [1.0] * 25}, 25)
    except RuntimeError:
        RAISED = True
finally:
    b.build_squeeze_row = _ORIG_BUILD
check("row wiring: an internal failure propagates (the build's try/except turns it into [warn] G63)",
      RAISED and b.build_squeeze_row is _ORIG_BUILD,
      "RuntimeError propagated to the guarded call site; module restored")

# ─────────────────────────────────────────────────────────────────────────────
# summary
# ─────────────────────────────────────────────────────────────────────────────
print("─" * 72)
if FAILURES:
    print(f"FAIL: {len(FAILURES)} of {CHECKS} checks failed → {FAILURES}")
    sys.exit(1)
print(f"PASS: all {CHECKS} checks passed (TTM Squeeze + RME, G63)")
sys.exit(0)
