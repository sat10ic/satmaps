# tools/v10_range_eval.py - V10: range gauge, ADRMAX thrust, base tightness evidence.
#
#   py tools/v10_range_eval.py            # live roster evaluation
#   py tools/v10_range_eval.py --fixtures # numeric fixtures; exit 1 on any failure
#
# Formula spec (V10 acceptance 1). Windows in sessions; positions percent of trailing
# range; ranges/prices INR; ratios in xADR units. All three sensors are EXPERIMENTAL
# evidence, never production gates (V10 acceptance 3).
#
#   RANGE_V1 (local range gauge)
#     window    N = 20 sessions INCLUDING today.
#     value     range_pos = (close - min_low_N) / (max_high_N - min_low_N) * 100
#     units     percent of trailing range: 0 = at the 20-session low, 100 = at the high.
#     green     range_pos >= 70 -> zone "UPPER". A definition of position, never a
#               prediction or a claim about what happens next.
#     ties      extremes are taken over the window inclusive; span == 0 (perfectly
#               flat window) -> None: honest-unavailable, never 0 or 100 by fiat.
#     warmup    fewer than N + 5 sessions of history -> unavailable.
#     missing   any null high/low/close inside the window -> unavailable (no imputation).
#
#   THRUST_ADRMAX_V1 (range-expansion sensor; owner-approved TV-PARITY spec pinned
#   2026-09-20 against the TradingView ADRMAX script read on NDR Auto Components)
#     window    the last min(365, available) sessions INCLUDING the latest bar.
#     green     a session is bullish when close > previous close (TV's green-day filter).
#               v1 read close > open over a 20-session COMPLETED window - replaced.
#     range pct (high - low) / previous_close * 100. The unit is PERCENT of the previous
#               close (v1 measured raw points of range, so every threshold below moved).
#     adrmax    mean of the TOP DECILE of green-session range pcts, where
#               k = max(1, int(round(n_greens * 0.10))). Needs at least 4 green sessions
#               in the window (ADRMAX_MIN_GREEN, guard unchanged), else unavailable with
#               a reason - never 0 or a placeholder.
#     projection one-sided, anchored at today's low: low * (1 + adrmax/100), a PRICE LEVEL
#               (v1 added raw points to the low).
#     thrust    today's range pct > adrmax -> range-expansion day. An evidence tag, not a
#               gate. Compared on RAW (unrounded) values so the tag never flips on display
#               rounding. Because the window includes the latest bar, a GREEN expansion day
#               raises its own ADRMAX; the tag is then False when today itself is the
#               decile top (k == 1) - TV semantics, not a defect.
#     returns   available / adrmax / projection_off_low / today_range (pct) / thrust_range
#               / green_sessions, plus window (sessions scanned) and units ('pct').
#     anchor    bhavcopy store, NDRAUTO: our sensor through 2025-06-27 = 15.61 (2dp; the TV
#               read on that bar was 15.57) and at 2026-09-18 = 10.45 (2dp). The 0.04 gap
#               on the first anchor is the previous-close SOURCE, not the formula:
#               substituting bhavcopy's own PREV_CLOSE column for the prior bar's close on
#               the same window returns 15.57 exactly. Both anchors are reproduced by
#               tools/ (temp check) and asserted in the V10 work-log line 179.
#     provenance  the TV script is CLOSED SOURCE. The parameters (N=365, top frac 0.10,
#               previous-close denominator, close > previous-close green, include latest
#               bar) are INFERRED from those two anchors, tolerance +/-0.3, and pinned by
#               owner approval 2026-09-20 - they are not read from source. Re-pin if a
#               third anchor disagrees.
#     not built the old +/-1.5xADR20 band stays deliberately NOT reproduced here (it is
#               mis-named in v1, where it is renamed "ADR band"; FEATURE_MATRIX F11).
#
#   BASE_RMV_V1 (base tightness - v1's own function, by import)
#     rmv       compute_rmv(highs, lows, closes) from build_theme_matrix.py, itself
#               ported from indicators/30_volatility/rmv.txt; thresholds are the
#               v1-documented ones: rmv <= 15 tight consolidation (VCP Stage II),
#               <= 10 ultra-tight coil (Stage I).
import json
import os
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, ".."))

from build_theme_matrix import load_canonical_data, compute_rmv  # noqa: E402

ATTR = "attr-satmaps-v10-range-20260920-134"
OUT = Path(ROOT) / "design" / "data" / "v10_range_evaluation.json"

RANGE_N = 20
RANGE_WARMUP = RANGE_N + 5
UPPER_ZONE = 70.0
ADRMAX_N = 365          # ADRMAX window, sessions INCLUDING the latest bar (TV parity)
ADRMAX_TOP_FRAC = 0.10  # top decile of green-session range percentages
ADRMAX_MIN_GREEN = 4    # fewer green sessions -> unavailable + reason (guard unchanged)
# Store sessions to load for a full TV-parity window. The window counts the SYMBOL's own
# bars, and a symbol is absent from some store sessions (no trade / not yet listed), so
# loading ADRMAX_N + 1 store sessions leaves established names short (NDRAUTO has 342 bars
# in 366 store sessions). 700 covers the store's newest generation (~660 sessions back to
# 2023-11-22) and leaves the sensor's own min(365, available) window in charge.
ADRMAX_HISTORY = 700


def _clean(seq):
    return [x for x in seq if x is not None]


def range_gauge(s):
    """RANGE_V1. Returns (range_pos | None, zone | None)."""
    n = len(s["dates"])
    if n < RANGE_WARMUP:
        return None, None
    win = range(n - RANGE_N, n)
    cl = _clean([s["closes"][j] for j in win])
    hi = _clean([s["highs"][j] for j in win])
    lo = _clean([s["lows"][j] for j in win])
    if len(cl) < RANGE_N or len(hi) < RANGE_N or len(lo) < RANGE_N:
        return None, None  # missing data: no imputation
    top, bot = max(hi), min(lo)
    span = top - bot
    if span <= 0:
        return None, None  # degenerate flat window: honest-unavailable
    close = s["closes"][-1]
    pos = (close - bot) / span * 100.0
    return round(pos, 1), ("UPPER" if pos >= UPPER_ZONE else "LOWER" if pos <= 100 - UPPER_ZONE else "MID")


def adrmax_thrust(s):
    """THRUST_ADRMAX_V1, TV parity (pinned 2026-09-20).

    Window = the last min(365, available) sessions INCLUDING the latest bar; a session is
    green when close > previous close and its range pct is (high - low) / previous_close
    * 100. adrmax = mean of the top decile (k = max(1, int(round(n_greens * 0.10)))) of
    the green range pcts; fewer than 4 greens -> unavailable + reason. The first bar of
    the series has no previous close and is therefore never a candidate.
    """
    n = len(s["dates"])
    if n < 2:
        return {"available": False, "note": "insufficient history"}
    closes, highs, lows = s["closes"], s["highs"], s["lows"]
    end = n                              # window INCLUDES the latest bar (TV parity)
    start = max(1, end - ADRMAX_N)       # bar 0 has no previous close -> not a candidate
    greens = []
    for j in range(start, end):
        c, cp, h, l = closes[j], closes[j - 1], highs[j], lows[j]
        if None in (c, cp, h, l) or not cp:
            continue
        if c > cp:                       # green day, TV filter
            greens.append((h - l) / cp * 100.0)
    if len(greens) < ADRMAX_MIN_GREEN:
        return {"available": False,
                "note": f"only {len(greens)} green sessions in window (need {ADRMAX_MIN_GREEN})"}
    greens.sort(reverse=True)
    k = max(1, int(round(len(greens) * ADRMAX_TOP_FRAC)))
    adrmax_raw = sum(greens[:k]) / k     # raw: the thrust comparison uses this, never the rounded readout
    adrmax = round(adrmax_raw, 2)
    c, cp, h, l = closes[-1], closes[-2], highs[-1], lows[-1]
    if None in (c, cp, h, l) or not cp:
        return {"available": False, "note": "today's bar has no usable previous close"}
    today_range = (h - l) / cp * 100.0   # percent of the previous close
    return {
        "available": True,
        "adrmax": adrmax,
        "projection_off_low": round(l * (1.0 + adrmax / 100.0), 2),  # price level, one-sided
        "today_range": round(today_range, 2),
        "thrust_range": bool(today_range > adrmax_raw),
        "green_sessions": len(greens),
        "window": end - start,           # sessions scanned (candidates with a previous close)
        "units": "pct",
    }


def base_rmv(s):
    """BASE_RMV_V1 via v1's compute_rmv import."""
    rmv, tight = compute_rmv(list(s["highs"]), list(s["lows"]), list(s["closes"]))
    return {"rmv": rmv, "tight": tight, "available": rmv is not None}


def evaluate_symbol(sym, s):
    if not s or len(s["dates"]) < RANGE_WARMUP:
        return {"symbol": sym, "available": False, "note": "insufficient history"}
    pos, zone = range_gauge(s)
    thr = adrmax_thrust(s)
    rmv = base_rmv(s)
    return {
        "symbol": sym,
        "range_pos": pos, "zone": zone,
        "adrmax": thr.get("adrmax"), "thrust_range": thr.get("thrust_range"),
        "projection_off_low": thr.get("projection_off_low"),
        "today_range": thr.get("today_range"), "green_sessions": thr.get("green_sessions"),
        "adrmax_window": thr.get("window"), "adrmax_units": thr.get("units"),
        "rmv": rmv["rmv"], "tight_base": rmv["tight"],
        "available": True,
    }


# ---------------------------------------------------------------- fixtures ----
def _series(closes, opens, highs, lows):
    n = len(closes)
    return {
        "dates": [f"2026-{8 + k // 21:02d}-{1 + k % 21:02d}" for k in range(n)],
        "closes": closes, "opens": opens, "highs": highs, "lows": lows,
    }


def _trend(n, start, step, pad):
    cl = [start + step * k for k in range(n)]
    return cl, [c - step for c in cl], [c + pad for c in cl], [c - pad for c in cl]


def run_fixtures():
    n = RANGE_WARMUP  # 25
    cases = []

    # R1 rising: last close sits near the top of the 20-session range
    cl, op, hi, lo = _trend(n, 100.0, 0.1, 0.2)
    cases.append(("R1 close at top of range -> UPPER",
                  lambda r: r["range_pos"] is not None and r["range_pos"] > 90 and r["zone"] == "UPPER",
                  evaluate_symbol("R1", _series(cl, op, hi, lo))))
    # R2 falling: last close near the bottom
    cl, op, hi, lo = _trend(n, 100.0, -0.1, 0.2)
    cases.append(("R2 close at bottom of range -> LOWER",
                  lambda r: r["range_pos"] is not None and r["range_pos"] < 10 and r["zone"] == "LOWER",
                  evaluate_symbol("R2", _series(cl, op, hi, lo))))
    # R3 perfectly flat window: span 0 -> honest-unavailable position
    cl, op, hi, lo = _trend(n, 100.0, 0.0, 0.0)
    cases.append(("R3 flat window (span 0) -> range_pos None",
                  lambda r: r["range_pos"] is None and r["available"],
                  evaluate_symbol("R3", _series(cl, op, hi, lo))))
    # R4 missing today's low -> unavailable
    cl, op, hi, lo = _trend(n, 100.0, 0.1, 0.2)
    lo[-1] = None
    cases.append(("R4 missing low -> range_pos None",
                  lambda r: r["range_pos"] is None and r["available"],
                  evaluate_symbol("R4", _series(cl, op, hi, lo))))
    # R5 warmup: too short -> unavailable outright
    cl, op, hi, lo = _trend(10, 100.0, 0.1, 0.2)
    cases.append(("R5 short history -> unavailable",
                  lambda r: r["available"] is False,
                  evaluate_symbol("R5", _series(cl, op, hi, lo))))

    # T1 thrust day (TV-parity arithmetic, hand-computed). 26 bars so RANGE_WARMUP is met.
    #   window = last min(365, available) sessions INCLUDING today = bars 1..25; bar 0 has
    #   no previous close and is never a candidate.
    #   bars 1..12 green: closes 100.01..100.12 rising by 0.01, ranges 8x1.0 / 3x2.0 / 1x1.5.
    #   bars 13..25 red: close 100.00 flat (today closes AT its low, 100.00 == previous
    #   close -> not green, so today's 6.00 pct bar stays out of its own decile; a green
    #   6 pct bar would raise ADRMAX to its own range - include-latest-bar is the TV rule).
    #   Every denominator sits in [100.00, 100.11], so rng/denom*100 rounds back to rng for
    #   rng in {1.0, 1.5, 2.0}. 12 green sessions -> k = max(1, round(12*0.10)) = 1 ->
    #   adrmax = the single top green pct = 2.0/100.08*100 = 1.9984 -> 2.00 pct.
    #   today h 106 l 100 vs previous close 100.00 -> (6/100)*100 = 6.00 pct > 2.0 -> thrust.
    #   projection = latest low * (1 + 2.0/100) = 100 * 1.02 = 102.0.
    closes = [100.00] + [round(100.01 + 0.01 * k, 2) for k in range(12)] + [100.00] * 13
    ranges = [0.5] + [1.0] * 8 + [2.0] * 3 + [1.5] + [0.5] * 13
    opens = [100.00] + closes[:-1]
    highs = [round(c + r / 2.0, 2) for c, r in zip(closes, ranges)]
    lows = [round(c - r / 2.0, 2) for c, r in zip(closes, ranges)]
    opens[-1], highs[-1], lows[-1], closes[-1] = 100.00, 106.00, 100.00, 100.00
    cases.append(("T1 expansion day: ADRMAX 2.0 pct, thrust, projection 102.0",
                  lambda r: r["adrmax"] == 2.0 and r["thrust_range"] is True
                  and r["projection_off_low"] == 102.0 and r["today_range"] == 6.0
                  and r["green_sessions"] == 12 and r["adrmax_window"] == 25
                  and r["adrmax_units"] == "pct",
                  evaluate_symbol("T1", _series(closes, opens, highs, lows))))
    # T2 quiet day: same history, today h 100.6 l 99.6 -> 1.00 pct on a 100.00 denominator.
    #   Today closes 100.40 > 100.00 -> green, so it joins the decile as an 11th green, but
    #   k = max(1, round(1.1)) = 1 and the top green pct is still 1.9984 -> adrmax 2.0, and
    #   1.00 < 2.0 -> no thrust.
    opens[-1], highs[-1], lows[-1], closes[-1] = 100.00, 100.60, 99.60, 100.40
    cases.append(("T2 quiet day -> no thrust, ADRMAX still 2.0",
                  lambda r: r["adrmax"] == 2.0 and r["thrust_range"] is False
                  and r["today_range"] == 1.0,
                  evaluate_symbol("T2", _series(closes, opens, highs, lows))))

    # B1 tightening ranges -> v1 RMV tight; B2 expanding -> not tight
    tight_cl, tight_op, tight_hi, tight_lo = [], [], [], []
    px = 100.0
    for k in range(n):
        rng = 3.0 * (0.4 ** k)  # sustained geometric decay: every session ~5x tighter
        # than its recent peak, which is what RMV's own smoothed ratio measures
        tight_op.append(px)
        tight_hi.append(px + rng)
        tight_lo.append(px - rng)
        tight_cl.append(px + rng * 0.1)
        px += 0.05
    b1 = base_rmv(_series(tight_cl, tight_op, tight_hi, tight_lo))
    cases.append(("B1 tightening ranges -> v1 RMV tight",
                  lambda r: r["tight"] is True, {"tight": b1["tight"], "rmv": b1["rmv"]}))
    wide_cl, wide_op, wide_hi, wide_lo = [], [], [], []
    px = 100.0
    for k in range(n):
        rng = 0.5 + 0.2 * k  # 0.5 -> 5.3 expanding
        wide_op.append(px)
        wide_hi.append(px + rng)
        wide_lo.append(px - rng)
        wide_cl.append(px + rng * 0.1)
        px += 0.1
    b2 = base_rmv(_series(wide_cl, wide_op, wide_hi, wide_lo))
    cases.append(("B2 expanding ranges -> v1 RMV not tight",
                  lambda r: r["tight"] is False, {"tight": b2["tight"], "rmv": b2["rmv"]}))

    fails = 0
    for name, ok, r in cases:
        passed = bool(ok(r))
        fails += 0 if passed else 1
        print(f"  {'PASS' if passed else 'FAIL'}  {name}  measured={r}")
    print(f"FIXTURES {'PASS' if fails == 0 else 'FAIL'} ({len(cases) - fails}/{len(cases)})")
    return 1 if fails else 0


# ------------------------------------------------------------------- live ----
def main():
    if "--fixtures" in sys.argv:
        return run_fixtures()

    # TV parity needs a full 365-session window over the SYMBOL's own bars: load the store's
    # newest generation (see ADRMAX_HISTORY) so established names clear 365 bars; the sensor
    # still windows at min(365, the symbol's available bars).
    dates, by_sym = load_canonical_data(ADRMAX_HISTORY)
    raw = (Path(ROOT) / "design" / "prototype" / "rts_data.js").read_text(encoding="utf-8")
    js = raw[raw.index("window.RTS = ") + len("window.RTS = "):].rstrip().rstrip(";")
    D = json.loads(js)
    cohort = [u["symbol"] for u in D["units"]]

    results = [evaluate_symbol(sym, by_sym.get(sym)) for sym in cohort]
    scored = [r for r in results if r.get("available")]
    upper = [r for r in scored if r.get("zone") == "UPPER"]
    thrust = [r for r in scored if r.get("thrust_range")]
    tight = [r for r in scored if r.get("tight_base")]
    out = {
        "attribution_id": ATTR,
        "cohort": len(cohort),
        "scored": len(scored),
        "zone_upper": len(upper),
        "thrust_days": len(thrust),
        "tight_bases": len(tight),
        "note": "range position, ADRMAX thrust and RMV tightness are evidence tags, never gates; "
                "adrmax is the TV-parity percent of the previous close (N=365 sessions incl. today, "
                "top decile of green range pcts, green = close > previous close; anchor NDRAUTO "
                "2025-06-27 15.61 vs TV 15.57, 2026-09-18 10.45); the +/-1.5xADR20 band is not "
                "reproduced (renamed in v1)",
        "features": sorted(results, key=lambda x: (x.get("range_pos") or 0), reverse=True),
    }
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8")

    print(ATTR)
    print(f"  cohort {out['cohort']} | scored {out['scored']} | UPPER {out['zone_upper']}"
          f" | thrust {out['thrust_days']} | tight {out['tight_bases']}")
    for r in scored[:10]:
        print(f"  {r['symbol']:<14} pos={r['range_pos']} zone={r['zone']}"
              f" adrmax={r['adrmax']}pct thrust={r['thrust_range']} rmv={r['rmv']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
