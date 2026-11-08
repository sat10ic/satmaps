#!/usr/bin/env python3
"""S-38 admitted-path tests — stdlib + the S-39 evaluator conventions.

Sections:
  U  universe parse (LABELED CSV fixture — test-only, never product data)
  R  rule-tree edge cases through the scan pipeline (LABELED candles)
  P  replay of the REAL scan payload (design/data/S38_QUANT_SCAN_2026-10-01.json):
     independent recomputation of O1..C2 from the embedded candles, plain-arithmetic
     leg recomputation, count partition, universe membership/expiry invariants
  G  gate resolution (file-first) + secret scan of the payload text

Run: <Python314> tools/test_s38_quant_admitted.py
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))

import s38_quant_admitted_scan as S  # noqa: E402
from s39_fyers_admission import (  # noqa: E402
    SOURCE_RULE,
    evaluate,
    evaluate_row,
    eval_node,
    first_two_candles_of_session,
    read_env_file,
)

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
PASS = []
FAIL = []


def check(name: str, cond: bool, detail: str = "") -> None:
    (PASS if cond else FAIL).append(name)
    if not cond:
        print(f"FAIL: {name} {detail}")


def epoch(day: str, hh: int, mm: int) -> int:
    d = dt.date.fromisoformat(day)
    return int(dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=IST).timestamp())


def candle(day: str, hh: int, mm: int, o: float, h: float, l: float, c: float, v: float = 100.0):
    return {"epoch": epoch(day, hh, mm), "open": o, "high": h, "low": l, "close": c, "volume": v}


def session_candles(day: str, first: dict, second: dict, n: int = 25, fill=(100.0, 101.0, 99.0, 100.5)):
    """first/second at 09:15/09:30, then flat filler bars; optional extra bars."""
    out = [first, second]
    for i in range(2, n):
        hh = 9 + (15 + 15 * i) // 60
        mm = (15 + 15 * i) % 60
        o, h, l, c = fill
        out.append(candle(day, hh, mm, o, h, l, c))
    return out


# ---------------------------------------------------------------------------
# U — universe parse on a LABELED fixture (never product data)
# ---------------------------------------------------------------------------

def fixture_master() -> str:
    def row(desc: str, upd: str, exp: str, sym: str, und: str, strike: str, opt: str):
        r = [""] * 21
        r[1], r[7], r[8], r[9], r[13], r[15], r[16] = desc, upd, exp, sym, und, strike, opt
        return r
    rows = [
        row("ABC 27 Oct 26 FUT", "2026-10-01", "1793095800", "NSE:ABC26OCTFUT", "ABC", "-1.0", "XX"),
        row("ABC 23 Nov 26 FUT", "2026-10-01", "1795428600", "NSE:ABC26NOVFUT", "ABC", "-1.0", "XX"),
        row("XYZ 23 Nov 26 FUT", "2026-10-01", "1795428600", "NSE:XYZ26NOVFUT", "XYZ", "-1.0", "XX"),
        row("NIFTY 27 Oct 26 FUT", "2026-10-01", "1793095800", "NSE:NIFTY26OCTFUT", "NIFTY", "-1.0", "XX"),
        row("ABC 27 Oct 26 100 CE", "2026-10-01", "1793095800", "NSE:ABC26OCT100CE", "ABC", "100.0", "CE"),
        ["short", "row"],
    ]
    buf = io.StringIO()
    csv.writer(buf).writerows(rows)
    return buf.getvalue()


def test_universe() -> None:
    text = fixture_master()
    stock = S.stock_underlyings_from_master(text)
    check("U1 stock underlyings exclude the index set", stock == ["ABC", "XYZ"], f"got {stock}")
    uni = S.build_dated_universe(text, "2026-10-01")
    got = {m["underlying"]: m["master_expiry"] for m in uni["members"]}
    check("U2 nearest expiry >= as_of per underlying", got == {"ABC": "2026-10-27", "XYZ": "2026-11-23"}, f"got {got}")
    check("U3 expiry distribution recorded", uni["expiry_distribution"] == {"2026-10-27": 1, "2026-11-23": 1},
          f"got {uni['expiry_distribution']}")
    check("U4 malformed rows counted, not crashed", uni["parsed_meta"]["malformed_rows"] == 1,
          f"got {uni['parsed_meta']['malformed_rows']}")
    check("U5 options are not futures", uni["parsed_meta"]["futures_row_count"] == 4,
          f"got {uni['parsed_meta']['futures_row_count']}")
    uni2 = S.build_dated_universe(text, "2026-11-01")
    got2 = {m["underlying"]: m["master_expiry"] for m in uni2["members"]}
    check("U6 roll to the next expiry when the first passed", got2 == {"ABC": "2026-11-23", "XYZ": "2026-11-23"}, f"got {got2}")
    uni3 = S.build_dated_universe(text, "2027-01-01")
    check("U7 after all expiries -> empty membership (honest gap)", uni3["members"] == [], f"got {uni3['members']}")
    check("U8 index set recorded", uni["excluded_index_underlyings"] == sorted(set(S.INDEX_UNDERLYINGS)))


# ---------------------------------------------------------------------------
# R — rule-tree edge cases through the scan pipeline (LABELED candles)
# ---------------------------------------------------------------------------

def eval_session(day: str, first: dict, second: dict, extra=None, shuffle=False):
    candles = session_candles(day, first, second) + list(extra or [])
    if shuffle:
        candles = list(reversed(candles))
    member = {"symbol": "NSE:TEST26OCTFUT", "underlying": "TEST", "master_expiry": "2026-10-27"}
    rec = {"s": "ok", "code": 200, "candles": candles, "message": ""}
    row = S.eval_row_for(member, rec, day)
    outcome, reason = evaluate_row(SOURCE_RULE, row, gate_on=True)
    return row, outcome, reason


def test_rule_edges() -> None:
    day = "2026-10-01"
    # R1 full pass, ratio exactly 2 (inclusive) and C2 above H1
    row, out, _ = eval_session(day,
        candle(day, 9, 15, 100, 103, 98, 101), candle(day, 9, 30, 101, 106, 100, 105))
    check("R1 ratio==2 boundary passes and C2>H1 matches", out == "true", f"got {out}")
    check("R1b legs computed from the exact tree", row["_bar1"] and S.legs_for(row)["leg2"]["ratio"] == 2.0)

    # R2 1.5 multiplier inclusive / exclusive in isolation (exact leaf)
    leaf = SOURCE_RULE["tree"]["children"][0]
    check("R2 C1 == O1*1.5 passes", eval_node(leaf, {"O1": 100, "C1": 150})[0] == "true")
    check("R2b O1*1.5 + 0.01 fails", eval_node(leaf, {"O1": 100, "C1": 150.01})[0] == "false")

    # R3 signed denominator: a down-close must FAIL (an abs() would pass it)
    row3, out3, _ = eval_session(day,
        candle(day, 9, 15, 100, 101, 90, 98), candle(day, 9, 30, 98, 106, 97, 105))
    check("R3 down-close fails (signed denominator, no abs)", out3 == "false", f"got {out3}")
    check("R3b ratio stays negative", S.legs_for(row3)["leg2"]["ratio"] < 0)

    # R4 zero denominator -> error (undefined), never a pass/inf
    row4, out4, _ = eval_session(day,
        candle(day, 9, 15, 100, 103, 90, 100), candle(day, 9, 30, 100, 106, 99, 105))
    check("R4 zero denominator -> error", out4 == "error", f"got {out4}")

    # R5 missing C2 -> unavailable, never false
    row5 = {"symbol": "X", "session": day, "O1": 100, "H1": 103, "L1": 90, "C1": 104}
    out5 = evaluate_row(SOURCE_RULE, row5, gate_on=True)
    check("R5 missing C2 -> unavailable", out5[0] == "unavailable" and out5[1] == "missing_field", f"got {out5}")

    # R6 inner ANY is strict: C2 == H1 does not match
    row6, out6, _ = eval_session(day,
        candle(day, 9, 15, 100, 103, 98, 101), candle(day, 9, 30, 101, 103, 100, 103))
    check("R6 C2 == H1 fails the ANY leg (strict)", out6 == "false", f"got {out6}")

    # R7 no rescue: inner ANY pass cannot rescue a failed outer leg
    row7, out7, _ = eval_session(day,
        candle(day, 9, 15, 100, 103, 98, 160), candle(day, 9, 30, 160, 170, 159, 165))
    check("R7 inner pass cannot rescue a failed outer leg", out7 == "false", f"got {out7}")

    # R8 day-ordinal selection: shuffled input + a tempting LAST bar does not change =1/=2
    tempting = candle(day, 15, 30, 100, 103, 98, 101, 999.0)
    tempting2 = candle(day, 15, 45, 101, 106, 100, 105, 999.0)
    row8, out8, _ = eval_session(day,
        candle(day, 9, 15, 200, 201, 190, 200.5), candle(day, 9, 30, 200.5, 201, 199, 200.9),
        extra=[tempting, tempting2], shuffle=True)
    check("R8 =1/=2 are day-ordinal (shuffled, tempting last bar ignored)",
          row8["O1"] == 200 and row8["C2"] == 200.9, f"got O1={row8.get('O1')} C2={row8.get('C2')}")
    check("R8b outcome evaluated on the selected bars", out8 == "false", f"got {out8}")

    # R9 incomplete candle refused at data-through
    day9 = "2026-10-01"
    candles9 = session_candles(day9,
        candle(day9, 9, 15, 100, 103, 98, 101), candle(day9, 9, 30, 101, 106, 100, 105))
    c1, c2, why = first_two_candles_of_session(candles9, day9, data_through_epoch=epoch(day9, 9, 20))
    check("R9 incomplete candle refused", c1 is None and why == "incomplete_candle", f"got {why}")

    # R10 candles from another date are refused
    other = [candle("2026-09-30", 9, 15, 100, 103, 98, 101), candle("2026-09-30", 9, 30, 101, 106, 100, 105)]
    c1b, c2b, whyb = first_two_candles_of_session(other, "2026-10-01")
    check("R10 session mismatch refused", c1b is None and whyb == "insufficient_candles", f"got {whyb}")

    # R11 partition counts on one synthetic row per outcome
    rows = [
        {"O1": 100, "H1": 103, "L1": 98, "C1": 101, "C2": 105},          # true
        {"O1": 100, "H1": 103, "L1": 90, "C1": 160, "C2": 105},          # false
        {"O1": 100, "H1": 103, "L1": 90, "C1": 104},                     # unavailable
        {"O1": 100, "H1": 103, "L1": 90, "C1": 100, "C2": 105},          # error
    ]
    ev = evaluate(SOURCE_RULE, rows, gate_on=True)
    check("R11 count partition conserved",
          ev["counts"]["matched"] == 1 and ev["counts"]["notMatched"] == 1
          and ev["counts"]["unavailable"] == 1 and ev["counts"]["error"] == 1
          and ev["counts"]["evaluated"] == 2 and ev["counts"]["total"] == 4, f"got {ev['counts']}")

    # R12 gate off never yields a match
    out12 = evaluate_row(SOURCE_RULE, {"O1": 100, "H1": 103, "L1": 98, "C1": 101, "C2": 105}, gate_on=False)
    check("R12 gate off -> unavailable (never true)", out12[0] == "unavailable" and out12[1] == "gate_disabled", f"got {out12}")


# ---------------------------------------------------------------------------
# P — replay of the REAL scan payload
# ---------------------------------------------------------------------------

def plain_legs(O1, H1, L1, C1, C2):
    """Plain-arithmetic recomputation (independent of the payload's stored legs)."""
    leg1 = C1 <= O1 * 1.5
    den = C1 - O1
    if den == 0:
        leg2 = "error"
    else:
        leg2 = ((O1 - L1) / den) >= 2
    leg3 = (C2 > H1) or (C2 < L1)
    return leg1, leg2, leg3


def plain_outcome(leg1, leg2, leg3):
    if leg1 is False or leg2 is False or leg3 is False:
        return "false"
    if leg2 == "error":
        return "error"
    return "true"


def test_payload() -> None:
    path = REPO / "design" / "data" / "S38_QUANT_SCAN_2026-10-01.json"
    check("P0 payload exists", path.exists(), str(path))
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    p = json.loads(text)
    check("P1 admitted status + versioned preset",
          p["status"] == "admitted" and p["preset"]["id"] == "quant-chartink-v1"
          and p["preset"]["version"] == "1.0" and p["preset"]["timeframe"] == "15-minute candles"
          and p["preset"]["fields"] == ["O1", "H1", "L1", "C1", "C2"])
    check("P2 provenance present", p["session"] == "2026-10-01" and p["dataThrough"] == "2026-10-01"
          and p["universe"]["memberCount"] == len(p["rows"])
          and p["universe"]["master"]["sha256"] and p["freshness"]["class"] == "unverified")
    check("P3 universe expiries >= as_of and real", all(
        e >= p["universe"]["asOf"] for e in p["universe"]["expiries"].keys()))
    check("P3b excluded index underlyings recorded",
          "NIFTY" in p["universe"]["excludedIndexUnderlyings"]
          and not any(r["underlying"] in p["universe"]["excludedIndexUnderlyings"] for r in p["rows"]))

    bad_sel = bad_out = bad_legs = bad_bar = 0
    recomputed = {"matched": 0, "notMatched": 0, "unavailable": 0, "error": 0}
    for r in p["rows"]:
        cand = r.get("candles") or []
        if not cand:
            check("P4 every row has candles in this scan", False, r["symbol"])
            continue
        # independent first-two selection (sorted by epoch, day-ordinal)
        day_start = epoch(p["session"], 0, 0)
        day_end = S.session_end_epoch(p["session"])
        day = [c for c in cand if day_start <= c[0] < day_end]
        day.sort(key=lambda c: c[0])
        b1, b2 = day[0], day[1]
        O1, H1, L1, C1, C2 = b1[1], b1[2], b1[3], b1[4], b2[4]
        if (r["O1"], r["H1"], r["L1"], r["C1"], r["C2"]) != (O1, H1, L1, C1, C2):
            bad_sel += 1
        if r.get("barCount") != len(cand) or not str(r.get("firstBarStart", "")).endswith("09:15:00+05:30"):
            bad_bar += 1
        if r["bar1"]["bounds"][0][11:16] != "09:15" or r["bar2"]["bounds"][0][11:16] != "09:30":
            bad_bar += 1
        leg1, leg2, leg3 = plain_legs(O1, H1, L1, C1, C2)
        out = plain_outcome(leg1, leg2, leg3)
        if out != r["outcome"]:
            bad_out += 1
        state = {"true": "matched", "false": "not matched", "unavailable": "unavailable", "error": "error"}[out]
        if state != r["state"]:
            bad_out += 1
        recomputed[{"true": "matched", "false": "notMatched", "unavailable": "unavailable", "error": "error"}[out]] += 1
        legs = r.get("legs") or {}
        if legs:
            l1 = legs["leg1"]["result"] == ("true" if leg1 else "false")
            l3 = legs["leg3"]["result"] == ("true" if leg3 else "false")
            l2 = (legs["leg2"]["result"] == "error") if leg2 == "error" else (legs["leg2"]["result"] == ("true" if leg2 else "false"))
            if not (l1 and l2 and l3):
                bad_legs += 1
    check("P4 O1..C2 recomputed from candles match the payload", bad_sel == 0, f"mismatches={bad_sel}")
    check("P5 outcomes recomputed in plain arithmetic match", bad_out == 0, f"mismatches={bad_out}")
    check("P6 stored legs match the plain recomputation", bad_legs == 0, f"mismatches={bad_legs}")
    check("P7 bar grid: 26 bars, 09:15/09:30 selection, start-timestamped", bad_bar == 0, f"mismatches={bad_bar}")
    check("P8 counts partition recomputed == payload counts",
          recomputed["matched"] == p["counts"]["matched"] and recomputed["notMatched"] == p["counts"]["notMatched"]
          and recomputed["unavailable"] == p["counts"]["unavailable"] and recomputed["error"] == p["counts"]["error"]
          and p["counts"]["evaluated"] == p["counts"]["matched"] + p["counts"]["notMatched"]
          and p["counts"]["total"] == len(p["rows"]), f"recomputed={recomputed} payload={p['counts']}")
    # No tested-performance field may exist anywhere in the payload.
    low = text.lower()
    check("P9 no tested-performance claims",
          "backtest" not in low and "win rate" not in low and "hit rate" not in low and "expected return" not in low)
    check("P10 freshness never an SLA", "unverified" in p["freshness"]["class"] and "sla" in p["freshness"]["note"].lower())


# ---------------------------------------------------------------------------
# G — gate resolution + secrets
# ---------------------------------------------------------------------------

def test_gate_and_secrets() -> None:
    tmp = REPO / "tmp"
    tmp.mkdir(exist_ok=True)
    f1 = tmp / "s38_test_env_on.txt"
    f2 = tmp / "s38_test_env_off.txt"
    f1.write_text("SATMAPS_S39_ADMITTED=1\n", encoding="utf-8")
    f2.write_text("SATMAPS_S39_ADMITTED=0\n", encoding="utf-8")
    try:
        check("G1 gate on resolves file-first", S.gate_enabled(f1) is True)
        check("G2 gate off refuses", S.gate_enabled(f2) is False)
        check("G3 missing gate refuses", S.gate_enabled(tmp / "s38_test_env_missing.txt") is False)
    finally:
        f1.unlink(missing_ok=True)
        f2.unlink(missing_ok=True)

    env = read_env_file(REPO.parent / ".env")
    payload_text = (REPO / "design" / "data" / "S38_QUANT_SCAN_2026-10-01.json").read_text(encoding="utf-8")
    hits = [k for k, v in env.items() if k.startswith("FYERS") and len(v.strip()) >= 8 and v.strip() in payload_text]
    check("G4 no credential value appears in the payload", hits == [], f"leaked keys: {hits}")


def main() -> int:
    test_universe()
    test_rule_edges()
    test_payload()
    test_gate_and_secrets()
    print(f"S-38 admitted-path tests: {len(PASS)}/{len(PASS) + len(FAIL)} PASS"
          + ("" if not FAIL else f" — FAILURES: {FAIL}"))
    return 0 if not FAIL else 1


if __name__ == "__main__":
    raise SystemExit(main())
