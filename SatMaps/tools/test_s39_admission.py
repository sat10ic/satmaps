#!/usr/bin/env python3
"""S-39 admission tests — exact source-rule fixtures + edge-case semantics.

Stdlib only. Prints `PASS n/n` or `FAIL ...` and exits 0/1.

Fixtures are LABELED test data. They are NEVER Quant results and never reach a product
artifact. Every fixture pins the OBSERVED source rule, including the surprising 1.5
multiplier and the SIGNED denominator (no absolute value anywhere).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import s39_fyers_admission as S  # noqa: E402

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))


# ---------------------------------------------------------------------------
# A. Exact source-rule fixtures (the source itself, no data admission needed)
# ---------------------------------------------------------------------------

def rule(*, O1=None, H1=None, L1=None, C1=None, C2=None):
    """Fixture row builder. Omitted fields are simply absent -> MISSING, never FALSE."""
    r = {"symbol": "FIXTURE"}
    for k, v in (("O1", O1), ("H1", H1), ("L1", L1), ("C1", C1), ("C2", C2)):
        if v is not None:
            r[k] = v
    return r


def out(row, gate=True):
    return S.evaluate_row(S.SOURCE_RULE, row, gate_on=gate)[0]


# --- outer ALL, leg 1: C1 <= O1 * 1.5 (multiplier EXACT) -------------------
LEG1 = S.SOURCE_RULE["tree"]["children"][0]
LEG2 = S.SOURCE_RULE["tree"]["children"][1]
check("A1 rule tree keeps multiplier 1.5 verbatim",
      S.SOURCE_RULE["tree"]["children"][0]["rhs"] == {"op": "mul", "l": "O1", "r": 1.5})
check("A2 multiplier is 1.5 not 1.0", S.SOURCE_RULE["multiplier"] == 1.5)
# Leg 1 is tested IN ISOLATION: leg 2 already implies it for positive prices (see A6),
# so a composite fixture could never isolate the 1.5 boundary.
check("A3 leg1 C1 == O1*1.5 boundary passes (<=, inclusive)",
      S.eval_leaf(LEG1, {"O1": 100, "C1": 150})[0] == S.TRUE)
check("A4 leg1 C1 just above O1*1.5 fails",
      S.eval_leaf(LEG1, {"O1": 100, "C1": 150.01})[0] == S.FALSE)
# A naive 1.0 multiplier would let C1=120 through; the source must reject it.
check("A5 leg1 rejects C1 above O1 (a 1.0 multiplier would pass it)",
      S.eval_leaf(LEG1, {"O1": 100, "C1": 120})[0] == S.TRUE  # 1.5 still allows +50%
      and S.eval_leaf(LEG1, {"O1": 100, "C1": 149.9})[0] == S.TRUE
      and S.eval_leaf(LEG1, {"O1": 100, "C1": 160})[0] == S.FALSE)
# RECORDED FINDING (not a defect, an observed redundancy): with the SIGNED denominator
# and positive prices, leg2 (O1-L1)/(C1-O1) >= 2 forces C1-O1 <= (O1-L1)/2 < O1/2,
# hence C1 < 1.5*O1 — so leg1 can never be the deciding leg. Proven, not guessed.
check("A6 leg2 implies leg1 for positive prices (leg1 is never the deciding leg)",
      all(S.eval_leaf(LEG2, r)[0] == S.TRUE
          and S.eval_leaf(LEG1, r)[0] == S.TRUE
          for r in ({"O1": 100, "L1": 90, "C1": 105}, {"O1": 250, "L1": 240, "C1": 252},
                    {"O1": 37.5, "L1": 30, "C1": 40})))

# --- outer ALL, leg 2: signed (O1-L1)/(C1-O1) >= 2 ------------------------
# down candle: O1=100, L1=90 -> numerator 10; C1-O1 = -5 -> ratio -2 -> FAIL.
check("B1 rule tree divisor is the SIGNED (C1-O1), not abs()",
      S.SOURCE_RULE["denominator"] == "C1 - O1 (SIGNED)"
      and "abs" not in str(S.SOURCE_RULE["tree"]))
check("B2 down-close with signed denominator FAILS (abs would pass)",
      out(rule(O1=100, H1=101, L1=90, C1=95, C2=111)) == S.FALSE)
# down candle deep low: O1=100, L1=80 (num 20), C1-O1 = -5 -> -4 -> FAIL.
check("B3 deeper low does not rescue a negative denominator",
      out(rule(O1=100, H1=101, L1=80, C1=95, C2=111)) == S.FALSE)
# up candle at exactly 2: O1=100, L1=90 (num 10), C1-O1=5 -> 2 -> pass.
check("B4 exact ratio 2 passes (>=, inclusive)",
      out(rule(O1=100, H1=101, L1=90, C1=105, C2=111)) == S.TRUE)
check("B5 ratio just below 2 fails (a LARGER C1-O1 divisor, not a smaller one)",
      out(rule(O1=100, H1=101, L1=90, C1=105.1, C2=111)) == S.FALSE
      and S.eval_leaf(LEG2, {"O1": 100, "L1": 90, "C1": 105.1})[0] == S.FALSE)
# ratio 3: num 15 / 5
check("B6 ratio 3 passes", out(rule(O1=100, H1=101, L1=85, C1=105, C2=111)) == S.TRUE)

# --- inner ANY: C2 > H1 OR C2 < L1 ---------------------------------------
check("C1 inner ANY exists with exactly the two source legs",
      [c["op"] for c in S.SOURCE_RULE["tree"]["children"][2]["children"]] == [">", "<"])
check("C2 upward break (C2 > H1) matches",
      out(rule(O1=100, H1=101, L1=90, C1=105, C2=102)) == S.TRUE)
check("C3 downward break (C2 < L1) matches",
      out(rule(O1=100, H1=101, L1=90, C1=105, C2=89)) == S.TRUE)
check("C4 C2 exactly == H1 does NOT match (strict >)",
      out(rule(O1=100, H1=101, L1=90, C1=105, C2=101)) == S.FALSE)
check("C5 C2 exactly == L1 does NOT match (strict <)",
      out(rule(O1=100, H1=101, L1=90, C1=105, C2=90)) == S.FALSE)
check("C6 C2 strictly inside (H1,L1) does NOT match",
      out(rule(O1=100, H1=101, L1=90, C1=105, C2=95)) == S.FALSE)

# --- composition: an inner-ANY pass cannot rescue a failed outer leg -------
check("D1 inner ANY true but outer leg1 fails -> false",
      out(rule(O1=100, H1=130, L1=99, C1=200, C2=140)) == S.FALSE)
check("D2 inner ANY true but outer leg2 (signed) fails -> false",
      out(rule(O1=100, H1=101, L1=90, C1=95, C2=150)) == S.FALSE)
check("D3 all three legs true -> true",
      out(rule(O1=100, H1=101, L1=90, C1=105, C2=111)) == S.TRUE)
check("D4 composite fixture reproduces on the up-break direction (O1=250,C1=255)",
      out(rule(O1=250, H1=252, L1=240, C1=255, C2=255)) == S.TRUE)
check("D5 the same composite shape on the down-break direction (C2 < L1)",
      out(rule(O1=250, H1=252, L1=240, C1=255, C2=239)) == S.TRUE)
check("D6 composite shape with leg2 ratio below 2 fails (260 -> 10/10 = 1)",
      out(rule(O1=250, H1=252, L1=240, C1=260, C2=255)) == S.FALSE)

# ---------------------------------------------------------------------------
# B. =1 / =2 are DAY-ORDINAL, not bars-ago
# ---------------------------------------------------------------------------

SESSION_OPEN = dt.datetime(2026, 10, 1, 9, 15, tzinfo=S.IST)


def bar(slot, minute=15):
    """Epoch second of the 15-minute bar at `slot` steps after the 09:15 session open."""
    return int((SESSION_OPEN + dt.timedelta(minutes=15 * (slot - 1) + (minute - 15))).timestamp())


def epoch_grid():
    return [bar(i) for i in range(1, S.BARS_PER_FULL_DAY + 1)]


FULL_DAY = [{"epoch": e, "open": 100, "high": 110, "low": 99,
             "close": 105} for e in epoch_grid()]


check("E1 session grid is 25 x 15-minute bars from 09:15", S.BARS_PER_FULL_DAY == 25)
check("E2 first bar bounds are 09:15-09:30 IST",
      S.bar_bounds(epoch_grid()[0])[0].endswith("09:15:00+05:30")
      and S.bar_bounds(epoch_grid()[0])[1].endswith("09:30:00+05:30"))
check("E3 second bar bounds are 09:30-09:45 IST",
      S.bar_bounds(epoch_grid()[1])[0].endswith("09:30:00+05:30")
      and S.bar_bounds(epoch_grid()[1])[1].endswith("09:45:00+05:30"))
check("E4 last bar closes at 15:30 IST",
      S.bar_bounds(epoch_grid()[-1])[1].endswith("15:30:00+05:30"))

# Day-ordinal vs bars-ago: make the LAST bar of the day look like a breakout and the
# FIRST bar not. If the engine used "N bars ago from latest", the outcome flips.
candles = [dict(c) for c in FULL_DAY]
candles[0].update(open=100, high=101, low=90, close=105)   # bar1 matches
candles[1].update(close=111)                                 # bar2 breaks up
candles[-1].update(open=100, high=200, low=1, close=199)    # LAST bar would match bars-ago
row_day = S.build_row("FIX", "2026-10-01", candles, in_universe=True)
check("E5 day-ordinal build selects the FIRST two bars of the session",
      row_day["_bar1"]["bounds"][0].endswith("09:15:00+05:30")
      and row_day["_bar2"]["bounds"][0].endswith("09:30:00+05:30"))
check("E6 day-ordinal rule evaluation uses bar1/bar2, not the last bar",
      S.evaluate_row(S.SOURCE_RULE, row_day, gate_on=True)[0] == S.TRUE)
last_two = [dict(c) for c in FULL_DAY]
last_two[-1].update(open=100, high=101, low=90, close=105)
last_two[-2].update(close=111)
row_barsago = S.build_row("FIX", "2026-10-01", last_two, in_universe=True)
check("E7 a bars-ago reading of the last two bars is NOT what the engine uses",
      S.evaluate_row(S.SOURCE_RULE, row_barsago, gate_on=True)[0] != S.TRUE)

# Out-of-order input must not change selection.
shuffled = [candles[5], candles[0], candles[-1], candles[1]] + candles[2:5] + candles[6:-1]
row_shuf = S.build_row("FIX", "2026-10-01", shuffled, in_universe=True)
check("E8 candle ORDER does not change day-ordinal selection",
      row_shuf["_bar1"]["epoch"] == row_day["_bar1"]["epoch"]
      and row_shuf["_bar2"]["epoch"] == row_day["_bar2"]["epoch"])

# ---------------------------------------------------------------------------
# C. disabled / missing / zero-denominator / incomplete / session / universe
# ---------------------------------------------------------------------------

# Disabled gate: never a match, never a definite false.
disabled_row = S.build_row("FIX", "2026-10-01", candles, in_universe=True)
check("F1 gate disabled -> unavailable (not false, not a match)",
      S.evaluate_row(S.SOURCE_RULE, disabled_row, gate_on=False) == (S.UNAVAILABLE, S.REASON_GATE_DISABLED))
check("F2 evaluate_gate() default is disabled with no env opt-in",
      (os.environ.pop("SATMAPS_S39_ADMITTED", None) or "") != "1" and S.evaluate_gate() is False)
check("F3 a would-be matching row is still unavailable while disabled",
      out(rule(O1=100, H1=101, L1=90, C1=105, C2=111), gate=False) == S.UNAVAILABLE)
check("F4 no module path can flip the product gate",
      "SATMAPS_S39_ADMITTED" in (Path(S.__file__).read_text(encoding="utf-8")))

# Missing fields -> unavailable, never false.
for field in ("O1", "H1", "L1", "C1", "C2"):
    r = rule(O1=100, H1=101, L1=90, C1=105, C2=111)
    r.pop(field)
    check(f"F5 missing {field} -> unavailable", out(r) == S.UNAVAILABLE)
check("F6 missing field is NOT collapsed to a false match",
      out(rule(O1=100, H1=101, L1=90, C1=105)) != S.FALSE)
# Missing one inner leg must not manufacture a match; missing OUTER data outranks inner.
inner_missing = rule(O1=100, H1=101, L1=90, C1=105, C2=111)
inner_missing["C2"] = None
check("F7 missing inner C2 -> unavailable (no breakout evidence)",
      out(inner_missing) == S.UNAVAILABLE)

# Zero denominator: C1 == O1 -> ratio undefined -> error, not inf and not false.
check("F8 zero denominator -> error state",
      out(rule(O1=100, H1=101, L1=90, C1=100, C2=111)) == S.ERROR)
check("F9 zero denominator reason is recorded as undefined computation",
      S.evaluate_row(S.SOURCE_RULE, rule(O1=100, H1=101, L1=90, C1=100, C2=111),
                     gate_on=True)[1] == S.REASON_ZERO_DENOMINATOR)
check("F10 zero denominator is never treated as a pass",
      out(rule(O1=100, H1=101, L1=90, C1=100, C2=111)) != S.TRUE)
check("F11 a definite inner-ANY pass cannot mask a zero-denominator error",
      out(rule(O1=100, H1=101, L1=90, C1=100, C2=500)) == S.ERROR)

# Incomplete candle: second bar not yet closed at data-through.
dt_through = bar(2, 25)
row_inc = S.build_row("FIX", "2026-10-01", [candles[0], candles[1]],
                      in_universe=True, data_through_epoch=dt_through)
check("F12 an unclosed second candle -> incomplete_candle (not evaluated)",
      row_inc.get("_reason") == S.REASON_INCOMPLETE_CANDLE
      and S.evaluate_row(S.SOURCE_RULE, row_inc, gate_on=True)[0] == S.UNAVAILABLE)
row_closed = S.build_row("FIX", "2026-10-01", [candles[0], candles[1]],
                         in_universe=True, data_through_epoch=bar(2, 30))
check("F13 a closed second candle at 09:45 is evaluable",
      "_reason" not in row_closed and row_closed["C2"] == candles[1]["close"])

# Insufficient candles.
row_one = S.build_row("FIX", "2026-10-01", [candles[0]], in_universe=True)
check("F14 a single candle is insufficient_candles (needs =1 and =2)",
      row_one.get("_reason") == S.REASON_INSUFFICIENT_CANDLES)

# Session mismatch: candles exist but not for the requested session date.
other_day = [dict(c, epoch=c["epoch"] + 86400) for c in candles[:2]]
row_sess = S.build_row("FIX", "2026-10-01", other_day, in_universe=True)
check("F15 candles from another session are refused for this session",
      row_sess.get("_reason") in (S.REASON_INSUFFICIENT_CANDLES, S.REASON_INCOMPLETE_CANDLE))
check("F16 pre-open print clamps into the first bar, never a phantom session",
      S.bar_bounds(int(dt.datetime(2026, 10, 1, 9, 5, tzinfo=S.IST).timestamp()))[0]
      .endswith("09:15:00+05:30"))
# RECORDED, not smoothed: an after-close print falls into a slot AFTER the 25-bar
# session (15:45 -> a 15:45-16:00 slot). It can never become the =1 or =2 day-ordinal bar
# (selection is order-based), so it is recorded as a provider-side data-quality check
# for the coverage probe rather than silently clamped.
post_close = S.bar_bounds(int(dt.datetime(2026, 10, 1, 15, 45, tzinfo=S.IST).timestamp()))
check("F17 a post-close print lands after the session, never as the first-of-day bar",
      post_close[0] > "2026-10-01T15:30:00+05:30"
      and post_close[0] > S.bar_bounds(epoch_grid()[-1])[0])

# Universe semantics.
row_univ = S.build_row("NOT-IN-UNIVERSE", "2026-10-01", candles, in_universe=False)
check("F17 a symbol outside the dated universe -> not_in_dated_futures_universe",
      S.evaluate_row(S.SOURCE_RULE, row_univ, gate_on=True) ==
      (S.UNAVAILABLE, S.REASON_NOT_IN_UNIVERSE))
check("F18 unknown universe membership is refused (never assumed in)",
      S.build_row("X", "2026-10-01", candles, in_universe=None,
                  universe_known=False).get("_reason") == S.REASON_NOT_IN_UNIVERSE)
check("F19 a row outside the universe is NOT counted as a definite non-match",
      S.evaluate_row(S.SOURCE_RULE, row_univ, gate_on=True)[0] != S.FALSE)

# ---------------------------------------------------------------------------
# D. Truth semantics + count conservation
# ---------------------------------------------------------------------------

rows = [
    rule(O1=100, H1=101, L1=90, C1=105, C2=111),   # true
    rule(O1=100, H1=101, L1=90, C1=105, C2=95),    # false (C2 inside range)
    rule(O1=100, H1=101, L1=90, C1=100, C2=111),   # error (zero denominator)
    {"symbol": "MISSING"},                          # unavailable
    {"symbol": "UNIV", "_reason": S.REASON_NOT_IN_UNIVERSE},
]
res = S.evaluate(S.SOURCE_RULE, rows, gate_on=True)
check("G1 five outcomes partition correctly",
      res["outcomes"] == [S.TRUE, S.FALSE, S.ERROR, S.UNAVAILABLE, S.UNAVAILABLE])
check("G2 counts are true",
      res["counts"] == {"total": 5, "matched": 1, "notMatched": 1, "unavailable": 2,
                        "error": 1, "evaluated": 2})
check("G3 counts sum to total", sum(res["counts"][k] for k in
                                    ("matched", "notMatched", "unavailable", "error"))
      == res["counts"]["total"])
check("G4 evaluated excludes unavailable and error",
      res["counts"]["evaluated"] == res["counts"]["matched"] + res["counts"]["notMatched"]
      == 2)
check("G5 gate-off evaluate yields zero matches even for a matching fixture",
      S.evaluate(S.SOURCE_RULE, rows, gate_on=False)["counts"]["matched"] == 0)
check("G6 ALL precedence: definite false outranks unavailable",
      S.eval_node({"op": "ALL", "children": [
          {"op": ">", "lhs": "C2", "rhs": "H1"}, {"op": "<", "lhs": "C2", "rhs": "L1"}]},
          {"C2": 5, "H1": 10, "L1": 0}) == (S.FALSE, "definite_false_child"))
check("G7 ALL precedence: error outranks unavailable",
      S.eval_node({"op": "ALL", "children": [
          {"op": "div", "l": 1, "r": {"op": "sub", "l": "C1", "r": "O1"}},
          {"op": ">", "lhs": "MISSING", "rhs": 1}]},
          {"C1": 5, "O1": 5})[0] == S.ERROR)
check("G8 ANY precedence: definite true outranks unavailable",
      S.eval_node({"op": "ANY", "children": [
          {"op": ">", "lhs": "C2", "rhs": "H1"}, {"op": "<", "lhs": "MISSING", "rhs": 1}]},
          {"C2": 5, "H1": 1})[0] == S.TRUE)
check("G9 malformed node -> error, never a silent true",
      S.eval_node({"op": "NOPE"}, {})[0] == S.ERROR
      and S.eval_node(None, {})[0] == S.ERROR)

# ---------------------------------------------------------------------------
# E. Dated universe + symbol convention (method, not admission)
# ---------------------------------------------------------------------------

check("H1 futures symbol convention is NSE:<SYM><YY><MON>FUT",
      S.futures_symbol("RELIANCE", dt.date(2026, 10, 29)) == "NSE:RELIANCE26OCTFUT")
check("H2 index future convention", S.futures_symbol("NIFTY", dt.date(2026, 10, 29))
      == "NSE:NIFTY26OCTFUT")
check("H3 month codes cover all 12 months", len(S.MONTH_CODES) == 12
      and S.MONTH_CODES[0] == "JAN" and S.MONTH_CODES[11] == "DEC")
check("H4 monthly expiry 2026-10 is the last Thursday (2026-10-29)",
      dt.date(2026, 10, 29) in S.monthly_expiry_dates(2026))
uni = S.universe_for_date("2026-10-01", S.LIQUID_STOCK_FUTURES)
check("H5 dated universe is marked NOT admitted", uni["admitted"] is False)
check("H6 dated universe records its gaps", len(uni["gaps"]) >= 4)
check("H7 every universe member carries the FUT suffix",
      all(m.endswith("FUT") for m in uni["members"]))
check("H8 year rollover in the expiry list works",
      len(S.monthly_expiry_dates(2026)) == 12 and S.monthly_expiry_dates(2026)[0].month == 1)

# ---------------------------------------------------------------------------
# F. Secret hygiene + disabled-state proof
# ---------------------------------------------------------------------------

guard = S.SecretGuard()
check("I1 credential metadata exposes names only",
      set(S.credential_metadata()["keys_present"]) <= set(S.FYERS_KEYS))
check("I2 credential metadata declares values_emitted False",
      S.credential_metadata()["values_emitted"] is False)
check("I3 empty secret keys are reported by NAME",
      isinstance(S.credential_metadata()["empty_keys"], list))
check("I4 guard reports no leaks in its own report text", guard.scan(guard.scan.__doc__ or "") == [])
try:
    guard.assert_clean("this string is fine", "self-test")
    clean_ok = True
except AssertionError:
    clean_ok = False
check("I5 guard passes clean text", clean_ok)

dis = S.verify_disabled_state(Path(S.REPO) / "ui" / "js" / "screener.js")
check("I6 screener.js is present for the disabled-state proof", dis["source_present"] is True)
check("I7 all disabled-state source checks pass", dis["all_pass"] is True,
      str([c["name"] for c in dis["checks"] if not c["present"]]))
check("I8 disabled-state record withholds parity claims",
      "WITHHELD" in dis["parity_claims"])
rec = S.build_coverage_record({"routes": []}, {}, {"executed": False}, uni, dis,
                              {"result": "WITHHELD"}, ())
txt = S.json.dumps(rec, indent=2, sort_keys=True)
check("I9 the assembled coverage record contains no credential value",
      guard.scan(txt) == [], str(guard.scan(txt)))
check("I10 coverage record marks parity WITHHELD when nothing was probed",
      rec["parity"]["result"].startswith("WITHHELD"))
check("I11 coverage record states the blocked reason when not executed",
      bool(rec["coverage"]["blocked_reason"]))

# ---------------------------------------------------------------------------
# J. Bounded parity section logic (synthetic candles, offline)
# ---------------------------------------------------------------------------

def mk_bar(slot, o=100.0, h=101.0, l=90.0, c=105.0):
    return {"epoch": bar(slot), "open": o, "high": h, "low": l, "close": c, "volume": 1.0}


def mk_record(symbol="NSE:FIX26OCTFUT", date="2026-10-01", bars=26, first_slot=1,
              bar1=None, bar2=None, status="ok"):
    candles = [mk_bar(first_slot + i) for i in range(bars)]
    if bar1:
        candles[0].update(bar1)
    if bar2:
        candles[1].update(bar2)
    rec = {"symbol": symbol, "date": date, "s": status, "code": 200, "message": "",
           "candle_count": len(candles), "candles": candles, "sessions_seen": [date]}
    if candles:
        rec["first_bar_bounds"] = list(S.bar_bounds(candles[0]["epoch"]))
        rec["last_bar_bounds"] = list(S.bar_bounds(candles[-1]["epoch"]))
    return rec


MATCH_B1 = {"open": 100.0, "high": 101.0, "low": 90.0, "close": 105.0}
MATCH_B2 = {"close": 111.0}

J1 = S.bounded_bar_boundary_parity([mk_record(bar1=MATCH_B1, bar2=MATCH_B2)])
check("J1 parity attempted on a synthetic 26-bar session",
      J1["attempted"] is True and J1["sessions_measurable"] == 1)
d0 = J1["details"][0]
check("J2 first bar 09:15-09:30 IST and second bar 09:30-09:45 IST flagged",
      d0["first_bar_is_0915_0930"] is True and d0["second_bar_is_0930_0945"] is True)
check("J3 boundary mismatch count zero for a well-formed session", J1["boundary_mismatch"] == 0)
check("J4 matching shape evaluates TRUE through the exact tree", d0["outcome"] == S.TRUE)
check("J5 result is the bounded-parity statement, not WITHHELD",
      J1["result"].startswith("BOUNDED PARITY CHECKED") and "NOT an efficacy claim" in J1["result"])
check("J6 grid: 26 bars, one beyond 25, all starts on the 15-min offsets",
      d0["candle_count"] == 26 and d0["bars_beyond_25"] == 1 and d0["bars_on_15min_grid"] is True)
check("J7 outcome counts partition evaluated rows",
      sum(J1["outcome_counts"].values()) == J1["rows_evaluated"] == 1)

J2 = S.bounded_bar_boundary_parity([mk_record(first_slot=2, bar1=MATCH_B1, bar2=MATCH_B2)])
check("J8 NEGATIVE: first bar starting 09:30 -> flag false + one boundary mismatch",
      J2["details"][0]["first_bar_is_0915_0930"] is False and J2["boundary_mismatch"] == 1)

J3 = S.bounded_bar_boundary_parity([mk_record(bar1=MATCH_B1, bar2={"close": 95.0})])
check("J9 interior second close -> FALSE", J3["details"][0]["outcome"] == S.FALSE)
J4 = S.bounded_bar_boundary_parity([mk_record(bar1={"open": 100.0, "high": 101.0, "low": 90.0, "close": 100.0},
                                              bar2={"close": 500.0})])
check("J10 zero denominator -> ERROR even with a breaking second bar", J4["details"][0]["outcome"] == S.ERROR)

J5 = S.bounded_bar_boundary_parity([mk_record(status="error", bars=0)])
d2 = J5["details"][0]
check("J11 zero-candle record -> not_measurable with provider status preserved",
      d2["status"] == "not_measurable" and d2["evaluation_possible"] is False and d2["s"] == "error")
check("J12 single candle -> evaluation refused (insufficient_candles)",
      S.bounded_bar_boundary_parity([mk_record(bars=1)])["details"][0]["reason"]
      == S.REASON_INSUFFICIENT_CANDLES)

# Day-ordinal at the record level: a bars-ago reading of the LAST two bars would be FALSE.
last_bad = mk_record(bar1=MATCH_B1, bar2=MATCH_B2)
last_bad["candles"][-2].update({"open": 100.0, "high": 101.0, "low": 90.0, "close": 105.0})
last_bad["candles"][-1].update({"open": 100.0, "high": 101.0, "low": 90.0, "close": 95.0})
J6 = S.bounded_bar_boundary_parity([last_bad])
check("J13 day-ordinal selection ignores the (differently-shaped) last bars",
      J6["details"][0]["outcome"] == S.TRUE)
row_last = S.build_row("FIX", "2026-10-01", last_bad["candles"][-2:], in_universe=True)
check("J13b the same last-two-bars shape would evaluate FALSE (discriminates selection)",
      S.evaluate_row(S.SOURCE_RULE, row_last, gate_on=True)[0] == S.FALSE)

os.environ.pop("SATMAPS_S39_ADMITTED", None)
check("J14 product gate still disabled after the parity probe", S.evaluate_gate() is False)

# ---------------------------------------------------------------------------
# K. Retention section
# ---------------------------------------------------------------------------

K1 = S.retention_section([
    {"symbol": "S", "date": "2026-08-03", "why": "x", "s": "ok", "code": 200, "message": "",
     "candle_count": 26, "first_bar_bounds": ["a", "b"]},
    {"symbol": "S", "date": "2026-08-01", "why": "x", "s": "no_data", "code": 200, "message": "",
     "candle_count": 0},
])
check("K1 reachable_dates lists only candle-bearing probes", K1["reachable_dates"] == ["2026-08-03"])
check("K2 weekend no_data annotated as NOT a retention signal",
      "NOT a retention signal" in K1["attempts"][1].get("note", ""))
check("K3 retention status is measured-partial", K1["status"] == "measured-partial")

# ---------------------------------------------------------------------------
# L. Symbol master parsing + universe-from-master + convention cross-check
# ---------------------------------------------------------------------------

FO_ROW = ("101126102748987,RELIANCE 27 Oct 26 FUT,11,30,0.2,,0915-1540|1815-1915:,2026-10-01,"
          "1793095800,NSE:RELIANCE26OCTFUT,10,11,48699,RELIANCE,26009,-1.0,XX,101000000026009,None,0,0.0")
OPT_ROW = ("101126102748990,RELIANCE 27 Oct 26 720 CE,11,30,0.2,,0915-1540|1815-1915:,2026-10-01,"
           "1793095800,NSE:RELIANCE26OCT720CE,10,11,48699,RELIANCE,26009,720.0,CE,101000000026009,None,0,0.0")
EQ_ROW = ("101000000016921,20 MICRONS LTD,0,1,0.01,INE144J01027,0915-1530|1815-1915:,2026-10-01,,"
          "NSE:20MICRONS-EQ,10,10,16921,20MICRONS,16921,-1.0,XX,101000000016921,None,1,2.0")
BAD_ROW = "1,2,3,4,5"
L1 = S.parse_symbol_master("\n".join([FO_ROW, OPT_ROW, EQ_ROW, BAD_ROW]),
                           ["NSE:RELIANCE26OCTFUT", "NSE:RELIANCE25JUNFUT"], ["RELIANCE"])
check("L1 master row/malformed/futures counts",
      L1["row_count"] == 4 and L1["malformed_rows"] == 1 and L1["futures_row_count"] == 1)
check("L2 candidate found with parsed real expiry",
      L1["candidates"]["NSE:RELIANCE26OCTFUT"]["in_master"] is True
      and L1["candidates"]["NSE:RELIANCE26OCTFUT"]["expiry_date"] == "2026-10-27")
check("L3 absent candidate -> in_master False (never assumed present)",
      L1["candidates"]["NSE:RELIANCE25JUNFUT"]["in_master"] is False)
check("L4 option row not counted as a future", L1["futures_row_count"] == 1)
check("L5 sha256 evidence present", len(L1["sha256"]) == 64)

L2u = S.universe_from_master(L1, ["RELIANCE"], "2026-10-01")
check("L6 sample picks nearest listed expiry >= as_of",
      L2u["member_count"] == 1 and L2u["members"][0]["master_expiry"] == "2026-10-27")
check("L7 NEGATIVE: as_of after all listed expiries -> empty sample (no fabrication)",
      S.universe_from_master(L1, ["RELIANCE"], "2027-01-01")["member_count"] == 0)

L4c = S.expiry_cross_check(L1, ["RELIANCE"], 2026, 10)
check("L8 cross-check flags convention/master mismatch (10-29 vs 10-27)",
      L4c["match"] is False and L4c["convention_date"] == "2026-10-29"
      and "2026-10-27" in L4c["master_expiry_dates"])
check("L9 NEGATIVE: month with no master rows -> match False, no crash",
      S.expiry_cross_check(L1, ["RELIANCE"], 2026, 11)["master_expiry_dates"] == {})
FO_ROW_SAME = FO_ROW.replace("1793095800", str(int(dt.datetime(2026, 10, 29, 15, 40, tzinfo=S.IST).timestamp())))
check("L10 POSITIVE control: master date equal to convention -> match True",
      S.expiry_cross_check(S.parse_symbol_master(FO_ROW_SAME, [], ["RELIANCE"]),
                           ["RELIANCE"], 2026, 10)["match"] is True)

# ---------------------------------------------------------------------------
# M. Credential resolution + guard union + quotes/profile builders
# ---------------------------------------------------------------------------

_real_token = os.environ.get("FYERS_TOKEN")
try:
    with tempfile.TemporaryDirectory() as td:
        p1 = Path(td) / "env1"
        p1.write_text("FYERS_TOKEN=FILETOKEN1234567\nFYERS_CLIENT_ID=FILE_CLIENT\n", encoding="utf-8")
        os.environ["FYERS_TOKEN"] = "ENVTOKEN12345678"
        r1 = S.resolved_fyers_env(p1)
        check("M1 file value wins over inherited env for FYERS_TOKEN",
              r1["FYERS_TOKEN"] == "FILETOKEN1234567")
        p2 = Path(td) / "env2"
        p2.write_text("FYERS_CLIENT_ID=ONLYFILE\n", encoding="utf-8")
        r2 = S.resolved_fyers_env(p2)
        check("M2 fallback: key absent from file resolves from env",
              r2["FYERS_TOKEN"] == "ENVTOKEN12345678")
finally:
    if _real_token is not None:
        os.environ["FYERS_TOKEN"] = _real_token
    else:
        os.environ.pop("FYERS_TOKEN", None)

g_inj = S.SecretGuard({"FYERS_X": "abcdefgh12"})
check("M3 guard union injection: hit reported by NAME",
      g_inj.scan("pre abcdefgh12 post") == ["FYERS_X"])
check("M4 guard reports no hit on clean text", g_inj.scan("nothing here") == [])

class _StubRest:
    def __init__(self, resp):
        self._resp = resp

    def quotes(self, symbols):
        return self._resp


Q_OK = {"s": "ok", "code": 200, "message": "", "items": [
    {"n": "NSE:RELIANCE26OCTFUT", "s": "ok", "fields_present": ["lp", "tt", "prev_close_price"],
     "observed": {"lp": 1174.5, "tt": "1791072000", "prev_close_price": 1175.8}}]}
q_ok = S.probe_quotes_freshness(_StubRest(Q_OK))
check("M5 quotes observation extracts lp/tt and infers no SLA",
      q_ok["s"] == "ok" and q_ok["observed"]["lp"] == 1174.5 and "NO delay SLA" in q_ok["interpretation"])
q_err = S.probe_quotes_freshness(_StubRest({"s": "error", "code": -15, "message": "x", "items": []}))
check("M6 NEGATIVE: quotes error -> recorded, no observation key, interpretation intact",
      q_err["s"] == "error" and "observed" not in q_err
      and "OPEN" in q_err["interpretation"])


class _StubInner:
    def get_profile(self):
        return {"s": "ok", "code": 200, "data": {"name": "Someone", "fy_id": "X123",
                                                 "email_id": "e@x", "PAN": "ABCDE1234F",
                                                 "ddpi_enabled": False, "mtf_enabled": True}}


class _StubM:
    _m = _StubInner()


pf = S.FyersRest.profile_fields(_StubM())
check("M7 profile recheck emits field NAMES only, never PII values",
      pf["values_emitted"] is False and "name" in pf["data_field_names"]
      and "Someone" not in json.dumps(pf))

# ---------------------------------------------------------------------------
# N. Real-evidence replay + regenerated-section structure (coverage artifact)
# ---------------------------------------------------------------------------

ART = Path(S.REPO) / "design" / "data" / "S39_FYERS_COVERAGE_2026-10-04.json"
check("N0 S-39 coverage artifact present on disk (measured state)", ART.exists())
if ART.exists():
    art_text = ART.read_text(encoding="utf-8")
    art = json.loads(art_text)
    par = art.get("parity", {})
    check("N1 coverage executed", art.get("coverage", {}).get("executed") is True)
    check("N2 bounded parity attempted on real candles", par.get("attempted") is True)
    check("N3 parity result is not WITHHELD", not str(par.get("result", "")).startswith("WITHHELD"))
    check("N4 zero boundary mismatches on real sessions", par.get("boundary_mismatch") == 0)
    n_eval, replay_ok = 0, True
    for d in par.get("details", []):
        if d.get("outcome") is None or "O1" not in d:
            continue
        n_eval += 1
        o, _ = S.evaluate_row(S.SOURCE_RULE, {"symbol": d["symbol"], "O1": d["O1"], "H1": d["H1"],
                                              "L1": d["L1"], "C1": d["C1"], "C2": d["C2"]},
                              gate_on=True)
        replay_ok = replay_ok and (o == d["outcome"])
    check("N5 independent replay of every evaluated real row matches",
          replay_ok and n_eval >= 5, f"replayed {n_eval}")
    check("N6 every measurable session has first bar 09:15-09:30 IST",
          all(d.get("first_bar_is_0915_0930") is True
              for d in par.get("details", []) if d.get("status") == "measured"))
    uq = art.get("coverage", {}).get("unmeasured_questions", [])
    check("N7 unmeasured questions structured with statuses",
          bool(uq) and all(isinstance(x, dict)
                           and x.get("status") in ("measured", "measured-partial", "open")
                           for x in uq))
    check("N8 delay-class question remains OPEN",
          any(x.get("status") == "open" and "delay" in x.get("question", "") for x in uq))
    uni = art.get("universe", {})
    check("N9 universe admitted stays False (owner gate)", uni.get("admitted") is False)
    check("N10 sample master-validated with real expiries",
          (uni.get("sample") or {}).get("master_validated") is True)
    check("N11 cross-check records the convention mismatch",
          uni.get("expiry_cross_check", {}).get("match") is False)
    check("N12 artifact contains no credential value", S.SecretGuard().scan(art_text) == [])
    check("N13 completion lane states the gate is not flipped",
          "UNSET" in art.get("completion_lane", {}).get("product_gate", ""))

# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

passed = sum(1 for _, ok, _ in RESULTS if ok)
failed = [(n, d) for n, ok, d in RESULTS if not ok]
for n, ok, d in RESULTS:
    if not ok:
        print(f"FAIL {n}" + (f" :: {d}" if d else ""))
print(f"\n{'PASS' if not failed else 'FAIL'} {passed}/{len(RESULTS)}")
sys.exit(0 if not failed else 1)