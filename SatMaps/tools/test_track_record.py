#!/usr/bin/env python
"""tools/test_track_record.py - deterministic fixtures for tools/build_track_record.py.

  py tools/test_track_record.py

Standalone (no pytest): prints one PASS/FAIL line per check and exits non-zero on any
failure. Covers (a) shortlist membership parity with ui/js/app.js, (b) forward-outcome
arithmetic + open-window + zero/None guards, (c) aggregation math, plus payload
extraction and (soft) integration checks on the real published artifacts.
(d) T2 packaging: the basis-alert fixtures, the trim row layout, the gzip round-trip +
determinism, the REAL packed deliverable (published-day regression gate on the decoded
blob, the 111,409-row dual-route trim check, the size verdict, the decode speed) and the
builder's trackRecordGz embed wiring. A measured fact that is not a gate (the OPEN 1.2 MB
budget with its floor) prints as `OPEN ...` and does not flip the exit code.
"""
from __future__ import annotations

import base64
import datetime as dt
import gzip
import hashlib
import json
import os
import sys
import time
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from build_track_record import (  # noqa: E402
    ARRAY_ENTRY_COLS, ENTRY_FORMAT_ARRAY, ENTRY_FORMAT_V1, FAMILIES, FAMILY_INDEX,
    FAMILY_SETUPS, HORIZONS, PACK_ENTRY_COLS, PACK_ENTRY_FORMAT, PACK_GZ_BUDGET,
    TIERS, TIER_PUBLISHED, TIER_RECON_VALIDATED, TIER_SNAPSHOT,
    V1_KEYS, _subset_diff, aggregate, base_pool, basis_alert, build_aggregates, build_history,
    compact_entry, compare_packed_published, compare_published_days, day_missing_fields,
    decode_pack, diff_entry_sets, dumps_full_document, entries_for_families, extract_payload,
    family_entries, field_fidelity, forward_outcomes, history_dates, ladder_from_store,
    pack_blob, pack_document, pack_entry_row, pack_symbol_table, payload_rows, rank_score,
    read_payload, snapshot_frame_to_rows, snapshot_sessions, theme_token_maps,
    ui_gate_exclusion, v1_view, wide_base_from_stored_box,
    published_files, _published_payload_session, _load_published_days,
)

FAILED = []
CHECKED = 0
NOTES = []


def check(name: str, cond: bool, detail: str = "") -> None:
    global CHECKED
    CHECKED += 1
    if cond:
        print(f"PASS {name}")
    else:
        FAILED.append(name)
        print(f"FAIL {name}" + (f"  [{detail}]" if detail else ""))


def note(name: str, detail: str = "") -> None:
    """A measured fact that is NOT a pass/fail gate (an open budget, a floor). Printed loudly
    so it can never read as a silent pass; it does not flip the exit code."""
    NOTES.append(name)
    print(f"OPEN {name}" + (f"  [{detail}]" if detail else ""))


def eq(a, b, tol=1e-9) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return abs(float(a) - float(b)) <= tol


COLS = ["s", "setups", "ladder", "wideBase", "confidence", "rs63Pctile", "rs63",
        "rvol20", "sub", "ind", "px"]


def row(s, setups, ladder=0, wide_base=False, conf=None, rs63p=None, rs63=None,
        rvol=None, sub=None, ind=None):
    return {"s": s, "setups": setups, "ladder": ladder, "wideBase": wide_base,
            "confidence": conf, "rs63Pctile": rs63p, "rs63": rs63, "rvol20": rvol,
            "sub": sub, "ind": ind, "px": 100.0}


THEMES_PAYLOAD = {
    "themes": [{"name": "X", "stateToken": "ACCEL"}, {"name": "T1"}],
    "industryThemes": [{"name": "IND", "stateToken": "FADE"}],
}


# --------------------------------------------------------------- (a) membership
def test_payload_rows_and_missing_fields():
    payload = {"rows": {"cols": COLS, "data": [["AAA", ["EP_EVENT"], 0, False, 70, 90, 80, 1.5, "X", "IND", 12.5]]}}
    rows = payload_rows(payload)
    check("payload_rows: columnar -> dicts", len(rows) == 1 and rows[0]["s"] == "AAA"
          and rows[0]["setups"] == ["EP_EVENT"] and rows[0]["confidence"] == 70)
    rows_short = payload_rows({"rows": {"cols": COLS[:2], "data": [["BBB", ["SQUEEZE"]]]}})
    check("payload_rows: short row tolerates missing trailing cells",
          rows_short[0]["confidence"] is None and rows_short[0]["s"] == "BBB")
    old_cols = [c for c in COLS if c not in ("ladder", "wideBase", "confidence")]
    missing = day_missing_fields(old_cols, payload_rows({"rows": {"cols": old_cols, "data": [["A", ["EP_EVENT"], 50, 60, 1.0, "X", "IND", 1.0]]}}))
    check("day_missing_fields: detects absent older-schema fields",
          set(missing) == {"ladder", "wideBase", "confidence"}, str(missing))
    null_missing = day_missing_fields(COLS, [row("A", ["EP_EVENT"], conf=None),
                                             row("B", ["SQUEEZE"], conf=None)])
    check("day_missing_fields: all-null column reported", "confidence" in null_missing)


def test_base_pool_filters():
    pool = base_pool([
        row("KEEP", ["EP_EVENT"], ladder=0, conf=10),
        row("WIDE", ["EP_EVENT"], ladder=0, wide_base=True, conf=99),
        row("DEEP", ["EP_EVENT"], ladder=2, conf=99),
        row("NOLADDER", ["SQUEEZE"], ladder=1, conf=5),
        row("EMPTY", [], ladder=0, conf=100),
        row("NULLSETUPS", None, ladder=0, conf=100),
    ])
    syms = [r["s"] for r in pool]
    check("base pool: wideBase excluded", "WIDE" not in syms)
    check("base pool: ladder>=2 excluded", "DEEP" not in syms)
    check("base pool: empty setups excluded", "EMPTY" not in syms and "NULLSETUPS" not in syms)
    check("base pool: ladder<2 kept (ladder=1)", "NOLADDER" in syms and "KEEP" in syms)

    rows = [dict(r) for r in [row("A", ["EP_EVENT"], conf=10), row("B", ["EP_EVENT"], conf=90),
                              row("C", ["EP_EVENT"], conf=50)]]
    for r in rows:
        r.pop("ladder")  # older schema: key absent entirely -> treated as 0
        r.pop("wideBase")
    pool_old = base_pool(rows)
    check("base pool: absent ladder/wideBase default to 0/False",
          [r["s"] for r in pool_old] == ["B", "C", "A"])
    check("base pool: confidence-descending pre-sort (stable)",
          [r["s"] for r in base_pool([row("A", ["EP_EVENT"], conf=None), row("B", ["EP_EVENT"], conf=0),
                                      row("C", ["EP_EVENT"], conf=1)])] == ["C", "A", "B"])


def test_family_membership_and_rank():
    sub, ind = theme_token_maps(THEMES_PAYLOAD)
    rows = [
        row("EP1", ["EP_EVENT"], conf=10, rs63p=50, rvol=1.0, sub="X"),          # 50*1*1.2 = 60
        row("EP2", ["DELAYED_EP"], conf=20, rs63p=70, rvol=1.0, ind="IND"),      # 70*1*0.8 = 56
        row("EP3", ["EP_AHEAD", "SQUEEZE"], conf=30, rs63p=60, rvol=2.0),        # 60*2*1.0 = 120
        row("IPO1", ["IPO_SETUP"], conf=40, rs63p=50, rvol=1.0),                 # 50
        row("IPO2", ["IPO_BREAKOUT"], conf=50, rs63p=80, rvol=1.0),              # 80
        row("PB1", ["MA_PULLBACK"], conf=60, rs63p=40, rvol=1.0),                # 40
        row("SQ1", ["SQUEEZE"], conf=70, rs63p=90, rvol=1.0),                    # 90
        row("NONE", ["MA_RECLAIM"], conf=80, rs63p=99, rvol=4.0),                # pool only
    ]
    fams = family_entries(base_pool(rows), sub, ind)
    names = {f: [e["s"] for e in fams[f]] for f in FAMILIES}
    check("family EP: exact setup list matches",
          names["EP"] == ["EP3", "EP1", "EP2"], str(names["EP"]))
    check("family IPO: IPO_BREAKOUT + IPO_SETUP", names["IPO"] == ["IPO2", "IPO1"], str(names["IPO"]))
    check("family PULLBACK: MA_PULLBACK only", names["PULLBACK"] == ["PB1"])
    check("family SQUEEZE: SQUEEZE only", names["SQUEEZE"] == ["EP3", "SQ1"], str(names["SQUEEZE"]))
    check("a row in two setup lists appears in both families",
          "EP3" in names["EP"] and "EP3" in names["SQUEEZE"])
    check("non-family setup stays out of every column",
          all("NONE" not in names[f] for f in FAMILIES))
    check("rank order desc by rank score (SQUEEZE scores 120 then 90)",
          [e["score"] for e in fams["SQUEEZE"]] == [120.0, 90.0]
          and names["SQUEEZE"] == ["EP3", "SQ1"], str([e["score"] for e in fams["SQUEEZE"]]))
    check("rank positions are 1-based per family",
          [e["rank"] for e in fams["EP"]] == [1, 2, 3]
          and fams["EP"][0]["s"] == "EP3")
    check("every recorded setup tag is honoured",
          all(t in FAMILY_SETUPS["EP"] for t in ("EP_EVENT", "EP_DELAYED", "UNVERIFIED",
                                                 "EP_AHEAD", "DAY1_EP", "DELAYED_EP"))
          and FAMILY_SETUPS["IPO"] == ("IPO_BREAKOUT", "IPO_SETUP"))


def test_rank_score_formula():
    sub, ind = theme_token_maps(THEMES_PAYLOAD)
    check("rank score: theme weight ACCEL x1.2",
          eq(rank_score(row("A", ["EP_EVENT"], rs63p=50, rvol=1.0, sub="X"), sub, ind), 60.0))
    check("rank score: theme weight FADE x0.8 via industry theme",
          eq(rank_score(row("A", ["EP_EVENT"], rs63p=70, rvol=1.0, ind="IND"), sub, ind), 56.0))
    check("rank score: theme present without stateToken -> weight 1.0",
          eq(rank_score(row("A", ["EP_EVENT"], rs63p=50, rvol=1.0, sub="T1"), sub, ind), 50.0))
    check("rank score: rvol20 capped at 4x",
          eq(rank_score(row("A", ["EP_EVENT"], rs63p=50, rvol=10.0), sub, ind), 200.0))
    check("rank score: rs63Pctile absent -> rs63",
          eq(rank_score(row("A", ["EP_EVENT"], rs63=40, rvol=1.0), sub, ind), 40.0))
    check("rank score: both absent -> 50",
          eq(rank_score(row("A", ["EP_EVENT"], rvol=1.0), sub, ind), 50.0))
    check("rank score: rvol20 absent -> 1.0",
          eq(rank_score(row("A", ["EP_EVENT"], rs63p=30), sub, ind), 30.0))


def test_theme_token_maps():
    sub, ind = theme_token_maps(THEMES_PAYLOAD)
    check("theme_token_maps: first match wins / splits themes vs industryThemes",
          sub == {"X": "ACCEL", "T1": None} and ind == {"IND": "FADE"})


def test_ui_gate_diagnostic():
    check("ui gate: adtv < 3Cr -> turnover floor",
          ui_gate_exclusion({"s": "A", "setups": ["EP_EVENT"], "adtvCr": 2.5, "adr20": 5.0,
                             "clRange": 0.9, "rvol20": 2.0}) == "turnover_floor_3cr")
    check("ui gate: null adtv passes (young listing, unclassified)",
          ui_gate_exclusion({"s": "A", "setups": ["EP_EVENT"], "adtvCr": None}) is None)
    check("ui gate: T2T series excluded",
          ui_gate_exclusion({"s": "A", "setups": ["EP_EVENT"], "adtvCr": 50.0, "isT2T": True}) == "t2t_series")
    check("ui gate: reversion rVol cap 0.85",
          ui_gate_exclusion({"s": "A", "setups": ["MA_PULLBACK"], "adtvCr": 50.0, "adr20": 5.0,
                             "clRange": 0.9, "rvol20": 0.9}) == "reversion_rvol_085")
    check("ui gate: passing row -> None",
          ui_gate_exclusion({"s": "A", "setups": ["MA_PULLBACK"], "adtvCr": 50.0, "adr20": 5.0,
                             "clRange": 0.9, "rvol20": 0.5}) is None)


# --------------------------------------------------------------- (b) outcomes
DATES = [dt.date(2026, 8, 3 + i) for i in range(10)]
CLOSES = [100.0, 110.0, 99.0, 105.0, 130.0, 90.0, 95.0, 100.0, 105.0, 110.0]
HIGHS = [101.0, 112.0, 101.0, 108.0, 132.0, 92.0, 98.0, 103.0, 108.0, 112.0]
LOWS = [99.0, 108.0, 97.0, 100.0, 120.0, 85.0, 90.0, 96.0, 101.0, 105.0]


def test_forward_outcomes_closed():
    fwd = forward_outcomes(CLOSES, HIGHS, LOWS, 0)
    check("outcomes: h=1 mv/mfe/mae exact", eq(fwd[1]["mv"], 0.10) and eq(fwd[1]["mfe"], 0.12)
          and eq(fwd[1]["mae"], 0.08), json.dumps(fwd[1]))
    check("outcomes: h=1 closed, elapsed=1",
          fwd[1]["open"] is False and fwd[1]["elapsed"] == 1)
    check("outcomes: h=3 mv/mfe/mae exact", eq(fwd[3]["mv"], 0.05) and eq(fwd[3]["mfe"], 0.12)
          and eq(fwd[3]["mae"], -0.03), json.dumps(fwd[3]))
    check("outcomes: h=3 closed, elapsed=3",
          fwd[3]["open"] is False and fwd[3]["elapsed"] == 3)
    check("outcomes: h=5 exact", eq(fwd[5]["mv"], -0.10) and eq(fwd[5]["mfe"], 0.32)
          and eq(fwd[5]["mae"], -0.15), json.dumps(fwd[5]))
    check("outcomes: all six horizons present",
          sorted(fwd.keys()) == sorted(HORIZONS))
    check("outcomes: h=10 open with elapsed=9 (expanding)",
          fwd[10]["open"] is True and fwd[10]["elapsed"] == 9
          and eq(fwd[10]["mv"], 0.10) and eq(fwd[10]["mfe"], 0.32) and eq(fwd[10]["mae"], -0.15),
          json.dumps(fwd[10]))
    check("outcomes: h=63 open, elapsed=9", fwd[63]["open"] is True and fwd[63]["elapsed"] == 9)
    check("outcomes: rounding is 4dp", eq(fwd[1]["mv"], round(fwd[1]["mv"], 4)))


def test_forward_outcomes_expanding_and_open():
    i0 = 7  # only sessions 8 and 9 remain
    fwd = forward_outcomes(CLOSES, HIGHS, LOWS, i0)
    p0 = CLOSES[i0]
    check("outcomes: h=1 closed with 2 sessions available",
          fwd[1]["open"] is False and fwd[1]["elapsed"] == 1
          and eq(fwd[1]["mv"], 105.0 / 100.0 - 1) and eq(fwd[1]["mfe"], 108.0 / 100.0 - 1)
          and eq(fwd[1]["mae"], 101.0 / 100.0 - 1), json.dumps(fwd[1]))
    check("outcomes: h=3 open, elapsed=2, to-date mv = last available close",
          fwd[3]["open"] is True and fwd[3]["elapsed"] == 2
          and eq(fwd[3]["mv"], 110.0 / 100.0 - 1), json.dumps(fwd[3]))
    check("outcomes: h=3 open keeps to-date excursions",
          eq(fwd[3]["mfe"], 112.0 / 100.0 - 1) and eq(fwd[3]["mae"], 101.0 / 100.0 - 1),
          json.dumps(fwd[3]))
    check("outcomes: h=5 open, elapsed=2, same to-date window",
          fwd[5]["open"] is True and fwd[5]["elapsed"] == 2 and eq(fwd[5]["mv"], fwd[3]["mv"])
          and eq(fwd[5]["mfe"], fwd[3]["mfe"]) and eq(fwd[5]["mae"], fwd[3]["mae"]))

    last = forward_outcomes(CLOSES, HIGHS, LOWS, len(CLOSES) - 1)
    check("outcomes: shortlist day == store end -> every cell open with elapsed=0 and nulls",
          all(c["open"] is True and c["elapsed"] == 0 and c["mv"] is None
              and c["mfe"] is None and c["mae"] is None for c in last.values()))


def test_forward_outcomes_guards():
    check("outcomes: zero P0 -> empty (entry skipped)", forward_outcomes([0.0] + CLOSES[1:], HIGHS, LOWS, 0) == {})
    check("outcomes: None P0 -> empty", forward_outcomes([None] + CLOSES[1:], HIGHS, LOWS, 0) == {})
    check("outcomes: out-of-range index -> empty", forward_outcomes(CLOSES, HIGHS, LOWS, 99) == {})
    bad_hi = list(HIGHS)
    bad_hi[8] = None
    fwd = forward_outcomes(CLOSES, bad_hi, LOWS, 7)
    check("outcomes: None high inside window -> excursion from finite values only, null when none",
          fwd[1]["mfe"] is None and eq(fwd[3]["mfe"], 112.0 / 100.0 - 1),
          json.dumps(fwd[3]))
    nan_closes = list(CLOSES)
    nan_closes[8] = float("nan")
    fwd_nan = forward_outcomes(nan_closes, HIGHS, LOWS, 7)
    check("outcomes: NaN close in window -> mv null (h=1), excursions still reported",
          fwd_nan[1]["mv"] is None and fwd_nan[1]["mfe"] is not None, json.dumps(fwd_nan[1]))


# --------------------------------------------------------------- (c) aggregation
def test_aggregation_math():
    entries = [
        {"fam": "EP", "fwd": {"1": {"mv": 0.20, "mfe": 0.30, "mae": -0.05, "open": False, "elapsed": 1}}},
        {"fam": "EP", "fwd": {"1": {"mv": 0.10, "mfe": 0.20, "mae": -0.10, "open": False, "elapsed": 1}}},
        {"fam": "EP", "fwd": {"1": {"mv": -0.10, "mfe": 0.05, "mae": -0.20, "open": False, "elapsed": 1}}},
        {"fam": "EP", "fwd": {"1": {"mv": 0.50, "mfe": 0.60, "mae": 0.00, "open": True, "elapsed": 2}}},
        {"fam": "EP", "fwd": {}},  # no data at all: contributes nothing
    ]
    agg = aggregate(entries)
    cell = agg["1"]
    check("aggregate: n counts closed cells only (open excluded)", cell["n"] == 3, str(cell))
    check("aggregate: avg_mv exact", eq(cell["avg_mv"], round((0.20 + 0.10 - 0.10) / 3, 4)), str(cell["avg_mv"]))
    check("aggregate: med_mv exact (odd n)", eq(cell["med_mv"], 0.10), str(cell["med_mv"]))
    check("aggregate: pct_pos exact", eq(cell["pct_pos"], round(200.0 / 3, 2)), str(cell["pct_pos"]))
    check("aggregate: avg_mfe to-date over closed+open cells",
          eq(cell["avg_mfe"], round((0.30 + 0.20 + 0.05 + 0.60) / 4, 4)), str(cell["avg_mfe"]))
    check("aggregate: avg_mae to-date over closed+open cells",
          eq(cell["avg_mae"], round((-0.05 - 0.10 - 0.20 + 0.00) / 4, 4)), str(cell["avg_mae"]))
    check("aggregate: empty horizon cell -> nulls, n=0",
          all(v is None for k, v in agg["5"].items() if k != "n") and agg["5"]["n"] == 0)

    even = aggregate([{"fam": "EP", "fwd": {"1": {"mv": 0.10, "mfe": None, "mae": None, "open": False, "elapsed": 1}}},
                      {"fam": "EP", "fwd": {"1": {"mv": 0.20, "mfe": None, "mae": None, "open": False, "elapsed": 1}}}])
    check("aggregate: med_mv exact (even n = mean of middles)",
          eq(even["1"]["med_mv"], 0.15) and eq(even["1"]["avg_mv"], 0.15), str(even["1"]))
    check("aggregate: no excursions -> avg_mfe/avg_mae null",
          even["1"]["avg_mfe"] is None and even["1"]["avg_mae"] is None)

    mixed = aggregate([{"fam": "EP", "fwd": {"1": {"mv": 0.05, "mfe": 0.1, "mae": -0.1, "open": False, "elapsed": 1}}},
                       {"fam": "EP", "fwd": {"1": {"mv": None, "mfe": None, "mae": None, "open": True, "elapsed": 0}}}])
    check("aggregate: null mv skipped from n/avg/median",
          mixed["1"]["n"] == 1 and eq(mixed["1"]["pct_pos"], 100.0), str(mixed["1"]))


# --------------------------------------------------------------- payload extraction
def test_extract_payload():
    html = ('<html><body><script>\nvar DATA = {"schemaVersion":2,"session":"2026-01-01"};\n</script>'
            '<script>const DATA = window.DATA = {"session":"2026-01-03",'
            '"rows":{"cols":["s","setups"],"data":[["BBB",["SQUEEZE"]]]}};\nif (!DATA || DATA.rows) {}</script></body></html>')
    payload = extract_payload(html)
    check("extract_payload: skips a rows-less DATA block and takes the real payload",
          payload.get("session") == "2026-01-03", json.dumps(payload)[:120])
    try:
        extract_payload("<html>no payload here</html>")
        ok = False
    except ValueError:
        ok = True
    check("extract_payload: fails loudly when no payload exists", ok)


def test_real_artifacts():
    for name, session in (("market_map_2026-09-16.html", "2026-09-16"),
                          ("market_map_2026-09-18.html", "2026-09-18"),
                          ("market_map_2026-09-21.html", "2026-09-21"),
                          ("market_map_2026-09-22.html", "2026-09-22")):
        path = ROOT / name
        if not path.exists():
            print(f"SKIP real artifact {name} (not present)")
            continue
        payload = read_payload(path)
        rows = payload_rows(payload)
        cols = list((payload.get("rows") or {}).get("cols") or [])
        check(f"real artifact {name}: session + rows readable",
              payload.get("session") == session and len(rows) > 1000 and "setups" in cols,
              f"session={payload.get('session')} rows={len(rows)}")


# --------------------------------------------------------------- reconstruction path
def test_ladder_from_store():
    changes = [0.0, 0.0, 5.0, 5.5, 6.0]
    volumes = [100.0, 100.0, 50.0, 40.0, 30.0]
    check("ladder: three consecutive in-lock sessions with shrinking volume -> 3",
          ladder_from_store(changes, volumes, 4) == 3)
    check("ladder: volume stops shrinking -> ladder ends before that step",
          ladder_from_store([5.0, 5.0], [100.0, 150.0], 1) == 1)
    check("ladder: change below 4.5% ends the ladder immediately",
          ladder_from_store([5.0, 3.0], [100.0, 90.0], 1) == 0)
    check("ladder: single in-lock session -> 1", ladder_from_store([5.0], [100.0], 0) == 1)
    check("ladder: no store history -> 0", ladder_from_store([], [], 0) == 0)


def test_wide_base_from_stored_box():
    check("wideBase: span > 2.5x ADR flags",
          wide_base_from_stored_box(100.0, 90.0, 2.0, 100.0) is True)
    check("wideBase: tight box stays unflagged",
          wide_base_from_stored_box(100.0, 98.0, 2.0, 100.0) is False)
    check("wideBase: exact 2.5x boundary is NOT wide (strict >, JS parity)",
          wide_base_from_stored_box(105.0, 95.0, 4.0, 100.0) is False)
    check("wideBase: just above the boundary is wide",
          wide_base_from_stored_box(105.1, 95.0, 4.0, 100.0) is True)
    check("wideBase: missing box / zero ADR / bad close -> False (never guessed)",
          wide_base_from_stored_box(None, 90.0, 2.0, 100.0) is False
          and wide_base_from_stored_box(100.0, 90.0, 0.0, 100.0) is False
          and wide_base_from_stored_box(100.0, 90.0, 2.0, None) is False
          and wide_base_from_stored_box(float("nan"), 90.0, 2.0, 100.0) is False)


def _snapshot_frame(rows):
    import pandas as pd
    cols = ["session", "symbol", "px", "c1", "rs20_pp", "rs63_pp", "rs20_pctile", "rs63_pctile",
            "accel5", "rvol20", "adtv_cr", "adr20", "atrp20", "dist_hi", "setups", "base_hi",
            "base_lo", "industry", "sub_industry", "hist_sessions"]
    return pd.DataFrame([dict(zip(cols, r)) for r in rows])


SNAP_DATES = [dt.date(2026, 9, 10), dt.date(2026, 9, 11), dt.date(2026, 9, 14)]
SNAP_STORE = {
    "AAA": {"dates": SNAP_DATES, "closes": [10.0, 11.0, 12.0], "highs": [10.5, 11.5, 12.5],
            "lows": [9.5, 10.5, 11.5], "changes": [0.0, 10.0, 9.09],
            "volumes": [100.0, 50.0, 60.0]},
    "BBB": {"dates": SNAP_DATES, "closes": [20.0, 21.0, 22.0], "highs": [20.5, 21.5, 22.5],
            "lows": [19.5, 20.5, 21.5], "changes": [0.0, 5.0, 4.7],
            "volumes": [100.0, 150.0, 200.0]},
    "DDD": {"dates": SNAP_DATES, "closes": [40.0, 41.0, 42.0], "highs": [40.5, 41.5, 42.5],
            "lows": [39.5, 40.5, 41.5], "changes": [0.0, 5.0, 4.6],
            "volumes": [100.0, 200.0, 150.0]},   # G6 ladder of 2 -> excluded from the pool
}
SNAP_POS = {s: {d: i for i, d in enumerate(v["dates"])} for s, v in SNAP_STORE.items()}


def test_snapshot_frame_to_rows():
    frame = _snapshot_frame([
        ["2026-09-14", "AAA", 12.0, 1.0, 5.0, 10.0, 60.0, 70.0, 0.0, 2.0, 5.0, 3.0, 3.0, -4.0,
         ["EP_EVENT"], 14.0, 10.0, "Minerals & Mining", "Industrial Minerals", 250],
        ["2026-09-14", "BBB", 22.0, 1.0, 5.0, 10.0, 60.0, 70.0, 0.0, 2.0, 5.0, 3.0, 3.0, -4.0,
         ["MA_PULLBACK"], 22.0, 21.0, "Minerals & Mining", "Industrial Minerals", 250],
        ["2026-09-14", "CCC", 30.0, 1.0, 5.0, 10.0, 60.0, 70.0, 0.0, 2.0, 5.0, 3.0, 3.0, -4.0,
         ["SQUEEZE"], None, None, "Minerals & Mining", "Industrial Minerals", 250],
        ["2026-09-14", "DDD", 42.0, 1.0, 5.0, 10.0, 60.0, 70.0, 0.0, 2.0, 5.0, 3.0, 3.0, -4.0,
         ["IPO_SETUP"], 42.5, 41.5, "Minerals & Mining", "Industrial Minerals", 250],
    ])
    rows, approx = snapshot_frame_to_rows(frame, "2026-09-14", SNAP_STORE, SNAP_POS)
    by = {r["s"]: r for r in rows}
    check("snapshot rows: payload-shaped dicts with stored fields",
          by["AAA"]["setups"] == ["EP_EVENT"] and by["AAA"]["rs63Pctile"] == 70.0
          and by["AAA"]["rvol20"] == 2.0 and by["AAA"]["sub"] == "Industrial Minerals"
          and by["AAA"]["confidence"] is None)
    check("snapshot rows: ladder recomputed from the canonical store",
          by["AAA"]["ladder"] == 1 and by["BBB"]["ladder"] == 1 and by["DDD"]["ladder"] == 2,
          f"AAA={by['AAA']['ladder']} BBB={by['BBB']['ladder']} DDD={by['DDD']['ladder']}")
    check("snapshot rows: wideBase from the stored box (AAA wide, BBB tight)",
          by["AAA"]["wideBase"] is True and by["BBB"]["wideBase"] is False)
    rows2, _ = snapshot_frame_to_rows(frame, "2026-09-14", SNAP_STORE, SNAP_POS, wide_base_gate=False)
    check("snapshot rows: ladder_only variant disables the wideBase gate",
          all(r["wideBase"] is False for r in rows2))
    check("snapshot rows: absent canonical session -> ladder None + approximation logged",
          by["CCC"]["ladder"] is None and approx.get("ladder_unavailable") == 1)
    fams = family_entries(base_pool(rows), {}, {})
    check("snapshot membership: same setup rules (PULLBACK/SQUEEZE), gates already applied",
          [e["s"] for e in fams["PULLBACK"]] == ["BBB"]
          and [e["s"] for e in fams["SQUEEZE"]] == ["CCC"]
          and [e["s"] for e in fams["EP"]] == []   # AAA excluded: stored box is wide
          and [e["s"] for e in fams["IPO"]] == [],  # DDD excluded: ladder 2
          json.dumps({f: [e["s"] for e in fams[f]] for f in FAMILIES}))
    check("snapshot membership: recomputed ladder >= 2 excludes (DDD out of IPO)",
          [e["s"] for e in fams["IPO"]] == [])
    fams_off = family_entries(base_pool(rows2), {}, {})
    check("snapshot membership: ladder_only keeps the wide-base row",
          [e["s"] for e in fams_off["EP"]] == ["AAA"]
          and [e["s"] for e in fams_off["IPO"]] == [])
    check("snapshot membership: theme weight unavailable -> rank score = rs63Pctile * min(rvol20,4)",
          all(abs(e["score"] - 140.0) < 1e-9 for e in fams["EP"]), str([e["score"] for e in fams["EP"]]))


def test_reconstruction_diff_and_fidelity():
    html_entries = [
        {"s": "AAA", "fam": "EP"}, {"s": "BBB", "fam": "EP"},
        {"s": "CCC", "fam": "SQUEEZE"}, {"s": "DDD", "fam": "PULLBACK"},
    ]
    recon_entries = [
        {"s": "AAA", "fam": "EP"}, {"s": "CCC", "fam": "SQUEEZE"},
        {"s": "EEE", "fam": "PULLBACK"},
    ]
    diff = diff_entry_sets(html_entries, recon_entries)
    check("diff: per-family matched/missing/extra",
          diff["EP"]["matched"] == 1 and diff["EP"]["missing"] == 1 and diff["EP"]["extra"] == 0
          and diff["PULLBACK"]["matched"] == 0 and diff["PULLBACK"]["missing"] == 1
          and diff["PULLBACK"]["extra"] == 1 and diff["PULLBACK"]["match_rate"] == 0.0,
          json.dumps(diff["EP"]))
    check("diff: overall rate = matched / published",
          diff["overall"] == {"published": 4, "matched": 2, "missing": 2, "extra": 1,
                              "match_rate": 0.5}, json.dumps(diff["overall"]))
    check("diff: samples carried for audit",
          diff["EP"]["missing_sample"] == ["BBB"] and diff["PULLBACK"]["extra_sample"] == ["EEE"])

    html_rows = [{"s": "AAA", "setups": ["EP_EVENT"], "wideBase": False, "ladder": 0},
                 {"s": "BBB", "setups": [], "wideBase": True, "ladder": 2}]
    snap_rows = [{"s": "AAA", "setups": ["EP_EVENT"], "wideBase": True, "ladder": 0},
                 {"s": "BBB", "setups": [], "wideBase": True, "ladder": 1}]
    fid = field_fidelity("2026-09-14", html_rows, snap_rows)
    check("fidelity: setups set equality measured",
          fid["setups_set_equal"] == {"agree": 2, "of": 2, "rate": 1.0})
    check("fidelity: wideBase over-flagging measured",
          fid["wideBase"]["agree"] == 1 and fid["wideBase"]["over_flagged"] == 1
          and fid["wideBase"]["published_true"] == 1 and fid["wideBase"]["recomputed_true"] == 2)
    check("fidelity: ladder agreement measured",
          fid["ladder"] == {"agree": 1, "of": 2, "rate": 0.5})


def test_entries_for_families():
    fams = {"EP": [{"s": "AAA", "conf": None, "rank": 1, "score": 1.0, "row": {}}],
            "IPO": [], "PULLBACK": [{"s": "MISSING", "conf": None, "rank": 1, "score": 1.0, "row": {}}],
            "SQUEEZE": []}
    entries, omissions = entries_for_families(fams, SNAP_STORE, SNAP_POS, SNAP_DATES[1],
                                             extra_approx=["confidence_not_stored"])
    ep = [e for e in entries if e["fam"] == "EP"][0]
    check("entries: P0 = canonical close on the session day",
          eq(ep["p0"], 11.0) and ep["conf"] is None and ep["rank"] == 1)
    check("entries: forward block present with all horizons",
          sorted(ep["fwd"].keys()) == sorted(str(h) for h in HORIZONS))
    check("entries: approx labels attached per entry",
          ep["approx"] == ["confidence_not_stored"])
    pb = [e for e in entries if e["fam"] == "PULLBACK"][0]
    check("entries: symbol with no canonical session -> p0 null, fwd empty, omission logged",
          pb["p0"] is None and pb["fwd"] == {} and len(omissions) == 1
          and "no canonical session" in omissions[0], omissions[0] if omissions else "")


# --------------------------------------------------------------- (d) full history / tiers
def test_compact_entry_layout():
    n = len(HORIZONS)
    entry = {"s": "AAA", "fam": "PULLBACK", "conf": None, "rank": 3, "p0": 12.34,
             "fwd": {"1": {"mv": 0.1, "mfe": 0.2, "mae": -0.05, "open": False, "elapsed": 1},
                     "3": {"mv": 0.2, "mfe": 0.3, "mae": -0.1, "open": True, "elapsed": 2}}}
    row = compact_entry(entry)
    check("array entry: row width == ARRAY_ENTRY_COLS", len(row) == len(ARRAY_ENTRY_COLS),
          f"{len(row)} vs {len(ARRAY_ENTRY_COLS)}")
    check("array entry: header block is s / family index / rank / p0",
          row[0] == "AAA" and row[1] == FAMILY_INDEX["PULLBACK"] and row[2] == 3 and row[3] == 12.34)
    check("array entry: mv / mfe / mae / elapsed blocks follow the horizon order",
          row[4] == 0.1 and row[5] == 0.2 and row[6] is None
          and row[4 + n] == 0.2 and row[4 + 2 * n] == -0.05
          and row[4 + 3 * n] == 1 and row[4 + 3 * n + 1] == 2)
    check("array entry: an open cell keeps elapsed < h and a to-date value (never zero-filled)",
          row[4 + 3 * n + 1] == 2 and 2 < HORIZONS[1] and row[5] == 0.2)
    check("array entry: no fwd block -> all nulls (unknown, NOT zero)",
          compact_entry({"s": "B", "fam": "EP", "rank": 1, "p0": 1.0})[4:] == [None] * (4 * n))
    check("array entry: elapsed 0 open cell stays distinguishable from an unknown cell",
          compact_entry({"s": "C", "fam": "EP", "rank": 1, "p0": 1.0,
                         "fwd": {"1": {"mv": None, "mfe": None, "mae": None, "open": True,
                                       "elapsed": 0}}})[4 + 3 * n] == 0)
    check("array entry: column names are declared once per horizon block",
          tuple(ARRAY_ENTRY_COLS[:4]) == ("s", "k", "rank", "p0")
          and tuple(ARRAY_ENTRY_COLS[4:4 + n]) == tuple(f"mv{h}" for h in HORIZONS)
          and tuple(ARRAY_ENTRY_COLS[4 + 2 * n:4 + 3 * n]) == tuple(f"mae{h}" for h in HORIZONS)
          and tuple(ARRAY_ENTRY_COLS[4 + 3 * n:]) == tuple(f"el{h}" for h in HORIZONS),
          str(ARRAY_ENTRY_COLS))


def test_published_file_admission():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        names = (
            "market_map_2026-09-28.html",
            "market_map_2026-10-01.html",
            "market_map_preview_visual_20261002.html",
            "market_map_2026-10-01_staging.html",
            "market_map_2026-02-30.html",
            "market_map_2026-9-30.html",
        )
        for name in names:
            (root / name).write_text("fixture", encoding="utf-8")
        (root / "market_map_2026-09-30.html").mkdir()
        files = published_files(root)
        check("published_files: exact valid dated names only, sorted by filename date",
              [p.name for p in files] == ["market_map_2026-09-28.html", "market_map_2026-10-01.html"],
              str([p.name for p in files]))

        mismatch = root / "market_map_2026-10-01.html"
        try:
            _published_payload_session(mismatch, {"session": "2026-09-30"})
            mismatch_rejected = False
        except ValueError:
            mismatch_rejected = True
        check("published payload: filename/session mismatch is rejected, never filename-fallback",
              mismatch_rejected)

        payloads = {
            "market_map_2026-09-28.html": {
                "session": "2026-09-28", "rows": {"cols": ["s"], "data": [["AAA"]]}},
            "market_map_2026-10-01.html": {
                "session": "2026-10-01", "rows": {"cols": ["s"], "data": [["BBB"]]}},
        }
        days, duplicates, unsupported = _load_published_days(
            [files[0], files[0], files[1]], payload_reader=lambda path: payloads[path.name])
        check("published days: repeated session keeps first source and reports duplicate",
              [d["d"] for d in days] == ["2026-09-28", "2026-10-01"]
              and len(duplicates) == 1 and "kept market_map_2026-09-28.html" in duplicates[0])
        check("published days: date gaps stay gaps and valid fixture has no unsupported files",
              [d["d"] for d in days] == ["2026-09-28", "2026-10-01"] and not unsupported)


def test_history_dates_filters():
    sessions = snapshot_sessions()
    all_iso = [d.isoformat() for d, _ in sessions]
    check("snapshot_sessions: the 136 parquet sessions, oldest -> newest",  # DEC-082
          len(sessions) == 136 and all_iso == sorted(all_iso)
          and all_iso[0] == "2026-03-09" and all_iso[-1] == "2026-10-01",
          f"n={len(sessions)} {all_iso[:1]}..{all_iso[-1:]}")
    pub = {"2026-09-16", "2026-09-18", "2026-09-21", "2026-09-22"}
    dates, filt = history_dates(pub)
    check("history_dates: all snapshot sessions, published days always carried",  # DEC-082
          len(dates) == 136 and filt["non_published_sessions_available"] == 132
          and set(pub) <= {d.isoformat() for d in dates}
          and {d.isoformat() for d in dates} == set(all_iso))
    lim, lfilt = history_dates(pub, limit=5)
    newest5 = {s for s in all_iso if s not in pub}
    newest5 = set(sorted(newest5)[-5:])
    check("history_dates: --limit takes the NEWEST non-published days",
          lfilt["non_published_sessions_selected"] == 5
          and {d.isoformat() for d in lim} == newest5 | pub,
          str([d.isoformat() for d in lim]))
    check("history_dates: limit=0 keeps the published days only",
          [d.isoformat() for d in history_dates(pub, limit=0)[0]] == sorted(pub))
    rng, rfilt = history_dates(pub, from_date=dt.date(2026, 9, 10), to_date=dt.date(2026, 9, 15))
    want = sorted({s for s in all_iso if "2026-09-10" <= s <= "2026-09-15"} | pub)
    check("history_dates: a date range narrows the non-published days only",
          [d.isoformat() for d in rng] == want
          and rfilt["non_published_sessions_selected"] == len(want) - len(pub),
          str([d.isoformat() for d in rng]))
    check("history_dates: the filter record is carried verbatim for the artifact",
          rfilt["from_date"] == "2026-09-10" and rfilt["to_date"] == "2026-09-15"
          and lfilt["limit"] == 5)
    # A real publication must remain in full history even without a parquet
    # snapshot; snapshots do not define the published-session universe.
    sparse_sessions = [
        (dt.date(2026, 9, 25), Path("2026-09-25.parquet")),
        (dt.date(2026, 9, 29), Path("2026-09-29.parquet")),
    ]
    sparse_dates, sparse_filter = history_dates(
        {"2026-09-28"}, sessions=sparse_sessions)
    check("history_dates: publication without snapshot still carried",
          [d.isoformat() for d in sparse_dates] == [
              "2026-09-25", "2026-09-28", "2026-09-29"]
          and sparse_filter["non_published_sessions_available"] == 2
          and sparse_filter["non_published_sessions_selected"] == 2,
          str([d.isoformat() for d in sparse_dates]))
    sparse_limited, sparse_limited_filter = history_dates(
        {"2026-09-28"}, limit=1, sessions=sparse_sessions)
    check("history_dates: limit retains snapshot-free publication",
          [d.isoformat() for d in sparse_limited] == [
              "2026-09-28", "2026-09-29"]
          and sparse_limited_filter["non_published_sessions_selected"] == 1,
          str([d.isoformat() for d in sparse_limited]))


def test_v1_view():
    doc = {"schema": 2, "generated_at": "X", "session_end": "Y", "horizons": [1],
           "source_files": [{"d": "A"}], "gaps": [],
           "days": [{"d": "A", "entries": [], "omissions": 0}],
           "aggregates": {"k": 1}, "reconstructed_days": [],
           "reconstruction_validation": {}, "notes": ["n"], "history": {"days": []}}
    v1 = v1_view(doc)
    check("v1_view: exactly the v1 key set, schema forced to 1, history excluded",
          tuple(v1.keys()) == V1_KEYS and v1["schema"] == 1 and "history" not in v1)
    check("v1_view: carried values are the SAME objects (published numbers cannot drift)",
          all(v1[k] is doc[k] for k in V1_KEYS if k != "schema"))


def test_build_history_tiers():
    pub_entries = [{"s": "AAA", "fam": "EP", "conf": 50, "rank": 1, "p0": 10.0,
                    "fwd": {"1": {"mv": 0.1, "mfe": 0.2, "mae": -0.05, "open": False,
                                  "elapsed": 1}}}]
    days_out = {"2026-09-14": {"d": "2026-09-14", "entries": pub_entries, "omissions": 0}}
    source_files = {"2026-09-14": {"d": "2026-09-14", "file": "market_map_2026-09-14.html",
                                   "rows": 2, "pool": 1, "n_entries": 1,
                                   "families": {"EP": 1, "IPO": 0, "PULLBACK": 0, "SQUEEZE": 0},
                                   "missing_fields": [], "omissions": 0,
                                   "ui_gates_excluded": {"total": 0, "by_reason": {}}}}
    recon = {"2026-09-11": {"d": "2026-09-11", "source": "reconstructed-validated", "rows": 1,
                            "entries": [dict(pub_entries[0], s="BBB")], "omissions": 0,
                            "variant": "ladder_only"}}
    frame = _snapshot_frame([
        ["2026-09-10", "AAA", 10.0, 1.0, 5.0, 10.0, 60.0, 70.0, 0.0, 2.0, 5.0, 3.0, 3.0, -4.0,
         ["EP_EVENT"], 11.0, 9.0, "Minerals & Mining", "Industrial Minerals", 250]])
    empty_frame = _snapshot_frame([
        ["2026-09-10", "ZZZ", 10.0, 1.0, 5.0, 10.0, 60.0, 70.0, 0.0, 2.0, 5.0, 3.0, 3.0, -4.0,
         [], 11.0, 9.0, "Minerals & Mining", "Industrial Minerals", 250]])
    p = Path("history/snapshots")

    def loader(session):
        return (frame, p / f"{session}.parquet") if session == "2026-09-10" else (None, p / "x")

    hist = build_history(dates=[dt.date(2026, 9, 10), dt.date(2026, 9, 11), dt.date(2026, 9, 14)],
                         days_out_by_date=days_out, source_files_by_date=source_files,
                         recon_by_date=recon, data_by_sym=SNAP_STORE, pos_by_sym=SNAP_POS,
                         chosen_variant="ladder_only", chosen_gate=False, verbose=False,
                         frame_loader=loader)
    by = {d["d"]: d for d in hist["days"]}
    check("history: one tier label per day (snapshot / reconstructed-validated / published)",
          [by[k]["tier"] for k in ("2026-09-10", "2026-09-11", "2026-09-14")]
          == [TIER_SNAPSHOT, TIER_RECON_VALIDATED, TIER_PUBLISHED], str(sorted(by)))
    check("history: published day carries the v1 day object's entries VERBATIM",
          by["2026-09-14"]["entries"] is pub_entries
          and by["2026-09-14"]["entry_format"] == ENTRY_FORMAT_V1
          and by["2026-09-14"]["n_entries"] == 1 and by["2026-09-14"]["omissions"] == 0
          and by["2026-09-14"]["file"] == "market_map_2026-09-14.html"
          and by["2026-09-14"]["variant"] is None)
    check("history: reconstructed day keeps its v1 document fields",
          by["2026-09-11"]["entry_format"] == ENTRY_FORMAT_V1 and by["2026-09-11"]["variant"] == "ladder_only"
          and by["2026-09-11"]["entries"][0]["s"] == "BBB")
    check("history: bulk day carries array rows with the declared width",
          by["2026-09-10"]["entry_format"] == ENTRY_FORMAT_ARRAY
          and by["2026-09-10"]["n_entries"] == 1
          and all(len(r) == len(ARRAY_ENTRY_COLS) for r in by["2026-09-10"]["entries"])
          and by["2026-09-10"]["snapshot_file"].endswith("2026-09-10.parquet"))
    check("history: counts / entries_by_tier / families_by_tier add up",
          hist["counts"]["by_tier"] == {TIER_PUBLISHED: 1, TIER_RECON_VALIDATED: 1, TIER_SNAPSHOT: 1}
          and hist["counts"]["entries"] == 3
          and hist["counts"]["entries_by_tier"][TIER_SNAPSHOT] == 1
          and hist["counts"]["families_by_tier"][TIER_PUBLISHED]["EP"] == 1)
    check("history: aggregates_by_tier.published == the published-slice aggregate",
          hist["aggregates_by_tier"][TIER_PUBLISHED]
          == build_aggregates([{"d": "2026-09-14", "entries": pub_entries}]))
    check("history: per-day aggregates are the same statistic on one day",
          by["2026-09-14"]["aggregates"] == build_aggregates([{"d": "2026-09-14", "entries": pub_entries}])
          and by["2026-09-10"]["aggregates"]["overall"]["horizons"]["1"]["n"] == 1
          and by["2026-09-10"]["aggregates"]["overall"]["horizons"]["1"]["avg_mv"] == round(11.0 / 10.0 - 1, 4),
          json.dumps(by["2026-09-10"]["aggregates"]["overall"]["horizons"]["1"]))
    check("history: entry_cols / entry_formats declared at the block level",
          hist["entry_cols"] == list(ARRAY_ENTRY_COLS)
          and set(hist["entry_formats"]) == {ENTRY_FORMAT_V1, ENTRY_FORMAT_ARRAY})

    hist0 = build_history(dates=[dt.date(2026, 9, 10)], days_out_by_date={},
                          source_files_by_date={}, recon_by_date={}, data_by_sym=SNAP_STORE,
                          pos_by_sym=SNAP_POS, chosen_variant="ladder_only", chosen_gate=False,
                          verbose=False, frame_loader=lambda s: (empty_frame, p / "x"))
    check("history: a stored day with no setups records zero entries honestly (never invented)",
          hist0["counts"]["zero_entry_days"] == ["2026-09-10"]
          and hist0["counts"]["entries"] == 0 and hist0["days"][0]["entries"] == [])
    hist_skip = build_history(dates=[dt.date(2026, 9, 10)], days_out_by_date={},
                              source_files_by_date={}, recon_by_date={}, data_by_sym=SNAP_STORE,
                              pos_by_sym=SNAP_POS, chosen_variant="ladder_only", chosen_gate=False,
                              verbose=False, frame_loader=lambda s: (None, p / "missing"))
    check("history: a missing snapshot frame drops the day instead of fabricating one",
          hist_skip["days"] == [] and hist_skip["counts"]["days"] == 0)


def test_subset_diff_and_compare_published():
    check("subset diff: equal scalars / dicts / lists report nothing",
          _subset_diff({"a": 1, "b": [1, 2]}, {"a": 1, "b": [1, 2], "c": 9}) == ([], [".c"]))
    m, a = _subset_diff({"a": 1}, {"a": 2}, "root")
    check("subset diff: a moved value is reported at its path",
          m == ["root.a: 1 -> 2"], str(m))
    m, _ = _subset_diff({"a": {"b": [1]}}, {"a": {"b": [1, 2]}}, "r")
    check("subset diff: a length change is a mismatch, not a silent walk",
          m and "length 1 -> 2" in m[0], str(m))
    m, _ = _subset_diff({"a": 1}, {}, "r")
    check("subset diff: a missing carried field is a mismatch", m and "MISSING" in m[0], str(m))

    v1 = {"schema": 1, "generated_at": "T1", "session_end": "S", "horizons": [1],
          "source_files": [{"d": "A", "pool": 2}], "gaps": [],
          "days": [{"d": "A", "entries": [{"s": "AAA", "fam": "EP", "p0": 10.0,
                                           "fwd": {"1": {"mv": 0.1}}}], "omissions": 0}],
          "aggregates": {"overall": {"entries": 1}}, "reconstructed_days": [],
          "reconstruction_validation": {}, "notes": ["n"]}
    full = json.loads(json.dumps(v1))
    full["schema"] = 2
    full["generated_at"] = "T2"
    full["history"] = {"days": json.loads(json.dumps(v1["days"]))}
    full["history"]["days"][0]["tier"] = TIER_PUBLISHED
    rep = compare_published_days(v1, full, verbose=False)
    check("compare: an identical published day -> 0 mismatches",
          rep["mismatches"] == [] and rep["published_days"] == ["A"], str(rep["mismatches"][:3]))
    check("compare: schema / generated_at are declared metadata deltas, never mismatches",
          len(rep["declared_metadata_deltas"]) == 2 and bool(rep["added"]))
    bad = json.loads(json.dumps(full))
    bad["days"][0]["entries"][0]["p0"] = 10.5
    rep_bad = compare_published_days(v1, bad, verbose=False)
    check("compare: a moved published number is caught at its exact path",
          len(rep_bad["mismatches"]) == 1 and "days[A].entries[0].p0" in rep_bad["mismatches"][0],
          str(rep_bad["mismatches"][:2]))
    bad2 = json.loads(json.dumps(full))
    del bad2["days"][0]["omissions"]
    rep2 = compare_published_days(v1, bad2, verbose=False)
    check("compare: a missing carried field is caught",
          any("omissions" in m and "MISSING" in m for m in rep2["mismatches"]),
          str(rep2["mismatches"][:2]))
    bad3 = json.loads(json.dumps(full))
    bad3["history"]["days"][0]["entries"].append({"s": "ZZZ", "fam": "EP", "p0": 1.0, "fwd": {}})
    rep3 = compare_published_days(v1, bad3, verbose=False)
    check("compare: history.days drifting from the published slice is caught",
          any("length" in m for m in rep3["mismatches"]), str(rep3["mismatches"][:2]))
    bad4 = json.loads(json.dumps(full))
    bad4["days"] = []
    rep4 = compare_published_days(v1, bad4, verbose=False)
    check("compare: a published day missing from the new document is caught",
          any("not present" in m for m in rep4["mismatches"]), str(rep4["mismatches"][:2]))


def test_dumps_full_document():
    n = len(HORIZONS)
    row = ["SYM0", 0, 1, 10.0] + [0.1] * n + [0.2] * n + [-0.05] * n + [1] * n
    doc = {"schema": 2, "generated_at": "T", "session_end": "S", "horizons": list(HORIZONS),
           "source_files": [], "gaps": [], "days": [], "aggregates": {},
           "reconstructed_days": [], "reconstruction_validation": {}, "notes": [],
           "history": {"days": [
               {"d": "2026-09-10", "tier": TIER_SNAPSHOT, "entry_format": ENTRY_FORMAT_ARRAY,
                "entries": [list(row) for _ in range(3)]},
               {"d": "2026-09-11", "tier": TIER_PUBLISHED, "entry_format": ENTRY_FORMAT_V1,
                "entries": [{"s": "AAA", "fam": "EP", "p0": 1.0, "fwd": {}}]}]}}
    t1 = dumps_full_document(doc)
    t2 = dumps_full_document(json.loads(t1))
    check("dumps_full_document: the spliced text parses back to the exact document",
          json.loads(t1) == doc)
    check("dumps_full_document: deterministic (same document -> same text)", t1 == t2)
    row_lines = [ln for ln in t1.split("\n") if ln.strip().startswith('["SYM')]
    check("dumps_full_document: array rows are compact, one row per line",
          len(row_lines) == 3 and all("  " not in ln[ln.index("["):] for ln in row_lines),
          str(row_lines[:1])[:100])
    check("dumps_full_document: v1-format days keep the readable object shape",
          '"entry_format": "v1"' in t1 and '"fam": "EP"' in t1 and '"entry_format": "array-v2"' in t1)
    check("dumps_full_document: no placeholder token survives the splice",
          "@@TRACK_ENTRIES" not in t1)


def test_full_deliverable_integration():
    """Loads the real built artifacts (skips when absent). This is the published-day
    regression gate: the full-history file must carry the v1 published days unchanged."""
    v1_path = ROOT / "design" / "data" / "track_record.json"
    full_path = ROOT / "design" / "data" / "track_record_full.json"
    if not (v1_path.exists() and full_path.exists()):
        print("SKIP full deliverable integration (track_record.json / track_record_full.json absent)")
        return
    v1 = json.loads(v1_path.read_text(encoding="utf-8"))
    full = json.loads(full_path.read_text(encoding="utf-8"))
    rep = compare_published_days(v1, full, verbose=False)
    check("deliverable: published days identical per day, per field (0 mismatches)",
          rep["mismatches"] == [], str(rep["mismatches"][:3]))
    # DEC-082 (2026-10-04) ruling 1+3: the constants below are aligned to the CURRENT
    # canonical census as a deliberate audited edit (this DEC authorized it; before this
    # edit the suite was the documented red alarm, expectedValuesEdited False). The
    # Sep-22 209 -> 211 movement is ACCEPTED as a repair, not a rollback: the +2 delta is
    # exactly the EP_DELAYED entries (PNB, SCPL) of the rebuilt market_map_2026-09-22.html,
    # family delta EP +2 with IPO/PULLBACK/SQUEEZE 0 - exact-delta evidence:
    # views/audit/s26/sep22_delta_probe_out.txt. The 2026-09-21 movement (109 -> 221) is
    # the earlier artifact-swap case (pre-rebuild copies reproduce 109 exactly) - see
    # design/archive/market_map_check_20260921/artifact_probe.log. Both are carried in the
    # current values below; 2026-09-16 / 2026-09-18 kept their exact entry sets (397 / 113).
    check("deliverable: published regression constants (current census, DEC-082) "
          "(397/113/221/211/229/210/155/123, 1659 entries, h1=1535, h3=1534, "
          "recon 447/0/351 ladder_only)",
          [d["n_entries"] for d in v1["source_files"]] == [397, 113, 221, 211, 229, 210, 155, 123]
          and v1["aggregates"]["overall"]["entries"] == 1659
          and v1["aggregates"]["overall"]["horizons"]["1"]["n"] == 1535
          and v1["aggregates"]["overall"]["horizons"]["3"]["n"] == 1534
          and [d["n_entries"] for d in v1["reconstructed_days"]] == [447, 0, 351]
          and all(d["variant"] == "ladder_only" for d in v1["reconstructed_days"]),
          "ACTUAL: n_entries=" + str([d["n_entries"] for d in v1["source_files"]])
          + " published_entries=" + str(v1["aggregates"]["overall"]["entries"])
          + " h1=" + str(v1["aggregates"]["overall"]["horizons"]["1"]["n"])
          + " h3=" + str(v1["aggregates"]["overall"]["horizons"]["3"]["n"])
          + " recon=" + str([d["n_entries"] for d in v1["reconstructed_days"]]))
    hist = full["history"]
    check("deliverable: 137 days, tiers published=8 / reconstructed-validated=3 / snapshot=126",  # DEC-082
          hist["counts"]["days"] == 137
          and hist["counts"]["by_tier"] == {TIER_PUBLISHED: 8, TIER_RECON_VALIDATED: 3,
                                            TIER_SNAPSHOT: 126},
          json.dumps(hist["counts"]["by_tier"]))
    # DEC-082 (2026-10-04): a publication never requires a parquet snapshot to be carried
    # (2026-09-28 is publication-only), so the day set = snapshot stems <= session_end
    # PLUS published days without a snapshot - same rule as the sparse-session fixture.
    stems = {p.stem for p in (ROOT / "history" / "snapshots").glob("*.parquet")
             if p.stem <= full.get("session_end", "2026-09-22")}
    published_no_snapshot = {p["d"] for p in v1["days"]} - stems
    check("deliverable: the history block covers exactly the snapshot sessions + "
          "publication-only days, oldest first",
          [d["d"] for d in hist["days"]] == sorted(d["d"] for d in hist["days"])
          and {d["d"] for d in hist["days"]} == stems | published_no_snapshot
          and all(d.get("tier") in TIERS for d in hist["days"]))
    check("deliverable: published days inside history carry the v1 entries verbatim",
          all(next(d for d in hist["days"] if d["d"] == p["d"])["entries"] == p["entries"]
              for p in v1["days"])
          and all(next(d for d in hist["days"] if d["d"] == p["d"])["entry_format"] == ENTRY_FORMAT_V1
                  for p in v1["days"]))
    arr_days = [d for d in hist["days"] if d["entry_format"] == ENTRY_FORMAT_ARRAY]
    arr_rows = [r for d in arr_days for r in d["entries"]]
    check("deliverable: declared counts equal the rows actually carried",
          hist["counts"]["entries"] == sum(len(d["entries"]) for d in hist["days"])
          and hist["counts"]["entries_by_tier"][TIER_SNAPSHOT] == len(arr_rows)
          and hist["counts"]["entries_by_tier"][TIER_PUBLISHED] == 1659,  # DEC-082
          f"snapshot_rows={len(arr_rows)}")
    check("deliverable: every array row obeys the declared entry_cols width",
          all(len(r) == len(hist["entry_cols"]) for r in arr_rows)
          and hist["entry_cols"] == list(ARRAY_ENTRY_COLS))
    check("deliverable: aggregates_by_tier.published == top-level published aggregates",
          hist["aggregates_by_tier"][TIER_PUBLISHED] == full["aggregates"])
    n = len(HORIZONS)
    mv_of = lambda r, i: r[4 + i]
    el_of = lambda r, i: r[4 + 3 * n + i]
    check("deliverable: open cells carry to-date values and elapsed < h (never zero-filled)",
          any(el_of(r, i) is not None and el_of(r, i) < HORIZONS[i] and mv_of(r, i) is not None
              for r in arr_rows for i in range(n))
          and any(mv_of(r, i) is None for r in arr_rows for i in range(n)))
    check("deliverable: elapsed is an int in [0, h] or null (no fabricated session count)",
          all(el_of(r, i) is None or (isinstance(el_of(r, i), int)
                                      and 0 <= el_of(r, i) <= HORIZONS[i])
              for r in arr_rows for i in range(n)))
    check("deliverable: filter record declares the full-history scope",
          hist["filter"]["non_published_sessions_selected"] == 129  # DEC-082
          and hist["filter"]["limit"] is None)
    check("deliverable: published days carry no invented variant label",
          all(next(d for d in hist["days"] if d["d"] == p["d"])["variant"] is None for p in v1["days"]))


# ------------------------------------------------------------ T2 packaging (schema 3 blob)

def _arr_row(sym, k, rank, p0, mvs, mfes, maes, els):
    """One array-v2 row in the engine's layout (ARRAY_ENTRY_COLS)."""
    return [sym, k, rank, p0, *mvs, *mfes, *maes, *els]


def _v1_entry(sym, fam, rank, p0, mv, mfe, mae, elapsed=1, h=1):
    return {"s": sym, "fam": fam, "conf": None, "rank": rank, "p0": p0,
            "fwd": {str(h): {"mv": mv, "mfe": mfe, "mae": mae, "open": False, "elapsed": elapsed}}}


def _synth_full_doc():
    """A tiny schema-2 document: 1 published + 1 reconstructed day (v1 objects - the verbatim
    gate) + 2 snapshot days (one with rows, one empty) in the engine's array-v2 layout."""
    fams0 = {f: 0 for f in FAMILIES}
    pub = {"d": "2026-09-16", "tier": TIER_PUBLISHED, "source": "published-html",
           "entry_format": ENTRY_FORMAT_V1, "variant": None, "file": "market_map_2026-09-16.html",
           "rows": 10, "pool": 3, "n_entries": 2, "families": {**fams0, "EP": 1, "PULLBACK": 1},
           "omissions": 0, "missing_fields": [], "ui_gates_excluded": {"total": 0, "by_reason": {}},
           "entries": [_v1_entry("AAA", "EP", 1, 100.0, 0.0123, 0.05, -0.02),
                       _v1_entry("BBB", "PULLBACK", 2, 50.0, -0.01, 0.01, -0.03)],
           "aggregates": {"by_family": {"EP": {"entries": 1}}}}
    recon = {"d": "2026-09-17", "tier": TIER_RECON_VALIDATED,
             "source": "reconstructed-validated", "entry_format": ENTRY_FORMAT_V1,
             "variant": "ladder_only", "snapshot_file": "history/snapshots/2026-09-17.parquet",
             "rows": 9, "pool": 2, "n_entries": 1, "families": {**fams0, "SQUEEZE": 1},
             "omissions": 0, "approx_counts": {"confidence_not_stored": 1},
             "approximations": ["confidence_not_stored"],
             "entries": [_v1_entry("CCC", "SQUEEZE", 1, 200.0, 0.02, 0.03, -0.01)],
             "validation": {"days_compared": ["2026-09-16"]}, "aggregates": {"by_family": {}}}
    closed = _arr_row("DDD", 0, 1, 300.0,
                      [0.01, 0.02, 0.03, 0.04, 0.05, 0.06],
                      [0.011, 0.022, 0.033, 0.044, 0.055, 0.066],
                      [-0.01, -0.02, -0.03, -0.04, -0.05, -0.06],
                      [1, 3, 5, 10, 21, 63])
    open_row = _arr_row("EEE", 1, 2, 10.0,
                        [0.005, 0.015, 0.015, 0.015, 0.015, 0.015],
                        [0.006, 0.016, 0.016, 0.016, 0.016, 0.016],
                        [-0.004, -0.014, -0.014, -0.014, -0.014, -0.014],
                        [1, 3, 3, 3, 3, 3])
    snap = {"d": "2026-09-18", "tier": TIER_SNAPSHOT, "source": "snapshot-reconstructed",
            "entry_format": ENTRY_FORMAT_ARRAY, "variant": "ladder_only",
            "snapshot_file": "history/snapshots/2026-09-18.parquet", "rows": 12,
            "non_empty_setups": 8, "pool": 4, "n_entries": 2,
            "families": {**fams0, "EP": 1, "IPO": 1}, "omissions": 0,
            "approx_counts": {"confidence_not_stored": 2},
            "approximations": ["confidence_not_stored", "wideBase_recomputed"],
            "entries": [closed, open_row], "aggregates": {"by_family": {}}}
    empty = {"d": "2026-09-19", "tier": TIER_SNAPSHOT, "source": "snapshot-reconstructed",
             "entry_format": ENTRY_FORMAT_ARRAY, "variant": "ladder_only",
             "snapshot_file": "history/snapshots/2026-09-19.parquet", "rows": 12,
             "non_empty_setups": 0, "pool": 0, "n_entries": 0, "families": dict(fams0),
             "omissions": 0, "approx_counts": {}, "approximations": [],
             "entries": [], "aggregates": {"by_family": {}}}
    return {"schema": 2, "generated_at": "2026-09-22T00:00:00Z", "session_end": "2026-09-21",
            "history": {"days": [pub, recon, snap, empty], "entry_cols": list(ARRAY_ENTRY_COLS),
                        "counts": {"days": 4, "entries": 3},
                        "aggregates_by_tier": {"published": {"by_family": {"EP": {"entries": 1}}}}},
            "aggregates": {"overall": {"entries": 2}}}


def test_pack_basis_alert():
    """ba fixtures (plan T2): a +40% one-day gap inside the window sets it, +30% does not, and
    a gap OUTSIDE the measured window never does (the flag describes the measured window)."""
    changes = [0.0, 0.5, 1.2, 40.0, -2.0] + [0.3] * 70
    check("pack.basis: a +40% single-session gap inside the window flags the row",
          basis_alert(changes, 0, 63) == 1)
    check("pack.basis: a +30% move does not flag",
          basis_alert([0.0, 0.5, 30.0] + [0.1] * 70, 0, 63) == 0)
    check("pack.basis: exactly 35.0 does not flag (strictly greater)",
          basis_alert([0.0, 35.0] + [0.1] * 70, 0, 63) == 0)
    check("pack.basis: the window is the row's own elapsed - a later gap never flags",
          basis_alert([0.0, 0.1, 0.1, 0.1, 40.0] + [0.1] * 70, 0, 3) == 0
          and basis_alert([0.0, 0.1, 0.1, 0.1, 40.0] + [0.1] * 70, 0, 5) == 1)
    check("pack.basis: never wider than 63 sessions",
          basis_alert([0.0] + [0.1] * 63 + [40.0], 0, 200) == 0)
    check("pack.basis: a 40% DOWN gap flags too (splits move both ways)",
          basis_alert([0.0, -41.0] + [0.1] * 70, 0, 63) == 1)
    check("pack.basis: unobservable inputs return 0 (never a fabricated flag)",
          basis_alert(None, 0, 63) == 0 and basis_alert([1.0], None, 63) == 0
          and basis_alert([1.0, 2.0], 0, 0) == 0)
    check("pack.basis: None elapsed falls back to the declared 63-session window",
          basis_alert([0.0, 40.0] + [0.1] * 70, 0, None) == 1)


def test_pack_entry_row_layout():
    """One array-v2 row -> one PACK_ENTRY_COLS row: values copied, mfe/mae the widest-window
    extreme, on the stored elapsed at the widest horizon."""
    row = _arr_row("ZZZ", 2, 7, 123.45,
                   [0.01, 0.02, 0.03, 0.04, 0.05, 0.06],
                   [0.011, 0.022, 0.033, 0.044, 0.055, 0.066],
                   [-0.01, -0.02, -0.03, -0.04, -0.05, -0.06],
                   [1, 3, 5, 10, 21, 63])
    out = pack_entry_row(row, {"ZZZ": 5})
    check("pack.row: 13 columns, exactly the plan's set", len(out) == len(PACK_ENTRY_COLS) == 13,
          f"len={len(out)}")
    check("pack.row: s is the symbol-table INDEX, k/p0 copied, r{h} = the stored mv",
          out[0] == 5 and out[1] == 2 and out[2] == 123.45
          and out[3:9] == [0.01, 0.02, 0.03, 0.04, 0.05, 0.06])
    check("pack.row: mfe/mae are the widest-window extremes (max mfe / min mae)",
          out[9] == 0.066 and out[10] == -0.06)
    check("pack.row: on = the stored elapsed at the widest horizon (min(63, n))",
          out[11] == 63 and pack_entry_row(_arr_row("Y", 0, 1, 1.0, [0.1] * 6, [0.1] * 6,
                                                    [-0.1] * 6, [1, 3, 3, 3, 3, 3]),
                                           {"Y": 0})[11] == 3)
    check("pack.row: rank/conf and the per-horizon mfe/mae/elapsed are NOT carried",
          len(out) == 13 and all(not isinstance(v, dict) for v in out)
          and not any(isinstance(v, list) for v in out))


def test_pack_document_roundtrip():
    """pack_document + pack_blob + decode_pack on a synthetic document: the published and
    reconstructed days come back byte-identical, the snapshot rows trim to the plan's columns,
    and the blob is deterministic (mtime pinned)."""
    doc = _synth_full_doc()
    packed = pack_document(doc, verbose=False)
    days = {d["d"]: d for d in packed["days"]}
    check("pack.doc: days sorted oldest -> newest, all carried",
          [d["d"] for d in packed["days"]] == ["2026-09-16", "2026-09-17", "2026-09-18", "2026-09-19"])
    check("pack.doc: published day object is the v1 object VERBATIM (dict equality)",
          days["2026-09-16"] == doc["history"]["days"][0]
          and days["2026-09-17"] == doc["history"]["days"][1])
    snap = days["2026-09-18"]
    check("pack.doc: snapshot day keeps its provenance + aggregates, entries trimmed",
          snap["entry_format"] == PACK_ENTRY_FORMAT and snap["snapshot_file"].endswith(".parquet")
          and snap["aggregates"] == {"by_family": {}} and snap["pool"] == 4)
    check("pack.doc: every trimmed row is PACK_ENTRY_COLS wide and resolves in `symbols`",
          all(len(r) == 13 for r in snap["entries"])
          and packed["symbols"] == sorted(packed["symbols"])
          and all(packed["symbols"][r[0]] in ("DDD", "EEE") for r in snap["entries"]))
    check("pack.doc: a zero-entry day is a carried measurement, not a dropped day",
          days["2026-09-19"]["entries"] == [] and days["2026-09-19"]["n_entries"] == 0)
    check("pack.doc: counts declare the trim (rows, symbols, basis flags)",
          packed["counts"]["snapshot_rows_trimmed"] == 2
          and packed["counts"]["symbols"] == 2
          and packed["counts"]["basis_flagged_rows"] == 0
          and packed["counts"]["basis_unobserved_rows"] == 2)
    check("pack.doc: aggregates_by_tier carried verbatim",
          packed["aggregates_by_tier"] == doc["history"]["aggregates_by_tier"])
    blob, gz, raw = pack_blob(packed)
    check("pack.blob: gzip round-trip decodes to the SAME document",
          decode_pack(blob) == packed)
    blob2, gz2, raw2 = pack_blob(packed)
    check("pack.blob: deterministic (mtime=0, no name flag, sorted keys)",
          gz == gz2 and gz[4:8] == b"\x00\x00\x00\x00" and not (gz[3] & 0x08))
    # the basis flag through pack_document, driven by a store index. The gap sits at the
    # symbol's session index 5, so it is inside the closed row's window (1..63) and OUTSIDE
    # the open row's measured window (1..3) - the flag describes the window the outcomes used.
    pos = {"DDD": {dt.date(2026, 9, 18): 0}, "EEE": {dt.date(2026, 9, 18): 0}}
    gap = [0.0, 0.1, 0.1, 0.1, 0.1, 41.0] + [0.1] * 70
    changes = {"DDD": gap, "EEE": gap}
    flagged = pack_document(doc, pos_by_sym=pos, changes_by_sym=changes, verbose=False)
    rows = {r[0]: r for r in {d["d"]: d for d in flagged["days"]}["2026-09-18"]["entries"]}
    check("pack.doc: ba flags only the row whose MEASURED window contains the gap",
          flagged["counts"]["basis_flagged_rows"] == 1
          and rows[0][-1] == 1 and rows[1][-1] == 0
          and flagged["counts"]["basis_unobserved_rows"] == 0)


def test_pack_deliverable_integration():
    """The real packed deliverable (skips when absent): the published-day regression gate on
    the DECODED blob, the trim's dual-route check against the full file, the size verdict and
    the decode speed."""
    pack_path = ROOT / "design" / "data" / "track_record_gz.json"
    v1_path = ROOT / "design" / "data" / "track_record.json"
    full_path = ROOT / "design" / "data" / "track_record_full.json"
    if not (pack_path.exists() and v1_path.exists() and full_path.exists()):
        print("SKIP packed deliverable integration (track_record_gz.json / v1 / full absent)")
        return
    wrapper = json.loads(pack_path.read_text(encoding="utf-8"))
    blob = wrapper["blob"]
    decoded = decode_pack(blob)
    gz = base64.b64decode(blob)
    raw = gzip.decompress(gz)
    check("pack.deliverable: the wrapper's own evidence numbers match a recomputation",
          wrapper["gz_bytes"] == len(gz) and wrapper["raw_bytes"] == len(raw)
          and wrapper["gz_sha256"] == hashlib.sha256(gz).hexdigest()
          and wrapper["raw_sha256"] == hashlib.sha256(raw).hexdigest()
          and wrapper["entry_cols"] == list(PACK_ENTRY_COLS))
    check("pack.deliverable: 137 days, tiers 8 / 3 / 126, 113866 entries, 2896 symbols",  # DEC-082
          len(decoded["days"]) == 137
          and decoded["tiers"] == {TIER_PUBLISHED: 8, TIER_RECON_VALIDATED: 3, TIER_SNAPSHOT: 126}
          and decoded["counts"]["entries"] == 113866
          and decoded["counts"]["symbols"] == 2896,
          json.dumps(decoded["counts"])[:200])
    v1 = json.loads(v1_path.read_text(encoding="utf-8"))
    full = json.loads(full_path.read_text(encoding="utf-8"))
    rep = compare_packed_published(v1, decoded, full_doc=full, verbose=False)
    check("pack.deliverable: PUBLISHED-DAY REGRESSION GATE - 0 mismatches vs the v1 file",
          rep["mismatches"] == [], str(rep["mismatches"][:3]))
    check("pack.deliverable: the 11 v1 days' serialized entry bytes are EQUAL after decode",  # DEC-082
          len(rep["entry_bytes"]) == 11 and all(v["equal"] for v in rep["entry_bytes"].values()),
          json.dumps(rep["entry_bytes"]))
    check("pack.deliverable: aggregates_by_tier survives the trim byte-for-byte",
          not rep["blocks"]["aggregates_by_tier"]["mismatches"])
    # dual route: the trim copied the stored numbers (no recomputation drift)
    hist = {d["d"]: d for d in full["history"]["days"]}
    snap_days = [d for d in decoded["days"] if d.get("entry_format") == PACK_ENTRY_FORMAT]
    n = len(HORIZONS)
    mism = 0
    rows_checked = 0
    for day in snap_days:
        src = hist[day["d"]]["entries"]
        if len(src) != len(day["entries"]):
            mism += 1
            continue
        for a, b in zip(src, day["entries"]):
            rows_checked += 1
            mfe = [v for v in a[4 + n:4 + 2 * n] if v is not None]
            mae = [v for v in a[4 + 2 * n:4 + 3 * n] if v is not None]
            if (decoded["symbols"][b[0]] != a[0] or b[1] != a[1] or b[2] != a[3]
                    or b[3:3 + n] != a[4:4 + n]
                    or b[9] != (max(mfe) if mfe else None)
                    or b[10] != (min(mae) if mae else None)
                    or b[11] != a[4 + 3 * n + n - 1] or b[12] not in (0, 1)):
                mism += 1
    check("pack.deliverable: every trimmed row equals the stored row (dual-route, all 111409)",
          mism == 0 and rows_checked == 111409, f"mismatches={mism} rows={rows_checked}")
    check("pack.deliverable: snapshot rows are PACK_ENTRY_COLS wide everywhere",
          all(len(r) == 13 for d in snap_days for r in d["entries"]))
    check("pack.deliverable: open cells keep on < h with a to-date value (never zero-filled)",
          any(r[11] < HORIZONS[i] and r[3 + i] is not None for d in snap_days for r in d["entries"]
              for i in range(n))
          and any(r[3 + i] is None for d in snap_days for r in d["entries"] for i in range(n)))
    # DEC-082 ruling 4: basis-flag 837 -> 861 is real measurement drift of the grown
    # corpus; record, no force.
    check("pack.deliverable: the basis flag fired on real rows (flagged, never adjusted)",
          decoded["counts"]["basis_flagged_rows"] == 861
          and decoded["counts"]["basis_unobserved_rows"] == 0,
          json.dumps(decoded["counts"]))
    note("pack.gz_budget_1p2MB_NOT_MET",
         f"gz_bytes={wrapper['gz_bytes']} vs budget={PACK_GZ_BUDGET} "
         f"({wrapper['gz_bytes'] / PACK_GZ_BUDGET:.2f}x) - HONEST FLOOR at stored precision; "
         f"see PACK_FLOOR_NOTE (raw_bytes={wrapper['raw_bytes']}, b64={len(blob)})")
    check("pack.deliverable: gz size is at the measured full-precision floor (regression guard)",
          wrapper["gz_bytes"] <= 3_000_000, f"gz_bytes={wrapper['gz_bytes']}")
    times = []
    for _ in range(5):
        t0 = time.perf_counter()
        gzip.decompress(base64.b64decode(blob))
        times.append((time.perf_counter() - t0) * 1000.0)
    check("pack.deliverable: decode (b64+gunzip) < 150 ms",
          min(times) < 150.0, "min=%.1f ms of %s" % (min(times), ["%.0f" % t for t in times]))


def test_builder_track_record_gz_wiring():
    """The builder's embed resolves: the loader returns the SAME blob, and the embed block
    assigns it NEXT TO the untouched v1 trackRecord (source-level, no build run)."""
    import build_theme_matrix as btm  # noqa: PLC0415 - heavy import, wiring check only
    src = (ROOT / "build_theme_matrix.py").read_text(encoding="utf-8")
    check("wiring: the builder declares the pack path + loader",
          hasattr(btm, "TRACK_RECORD_GZ_PATH") and callable(getattr(btm, "load_track_record_gz", None))
          and 'TRACK_RECORD_GZ_PATH = HERE / "design" / "data" / "track_record_gz.json"' in src)
    check("wiring: the embed block sets payload['trackRecordGz'] from the loader, "
          "next to the untouched v1 embed",
          'payload["trackRecordGz"] = _track_record_gz' in src
          and 'payload["trackRecord"] = _track_record' in src
          and 'load_track_record_gz()' in src and 'load_track_record()' in src)
    check("wiring: the v1 loader/path are untouched",
          'TRACK_RECORD_PATH = HERE / "design" / "data" / "track_record.json"' in src
          and 'def load_track_record() -> dict | None:' in src)
    blob = btm.load_track_record_gz()
    pack_path = ROOT / "design" / "data" / "track_record_gz.json"
    if not pack_path.exists():
        check("wiring: absent pack file -> loader returns None (key stays absent)", blob is None)
        return
    wrapper = json.loads(pack_path.read_text(encoding="utf-8"))
    check("wiring: the loader returns exactly the wrapper's blob string",
          isinstance(blob, str) and blob == wrapper["blob"])
    check("wiring: the embedded blob decodes to the 137-day document",  # DEC-082
          len(decode_pack(blob)["days"]) == 137)


def main() -> int:
    print(f"[track-record tests] python {sys.version.split()[0]} | repo {ROOT}")
    test_payload_rows_and_missing_fields()
    test_base_pool_filters()
    test_family_membership_and_rank()
    test_rank_score_formula()
    test_theme_token_maps()
    test_ui_gate_diagnostic()
    test_forward_outcomes_closed()
    test_forward_outcomes_expanding_and_open()
    test_forward_outcomes_guards()
    test_aggregation_math()
    test_extract_payload()
    test_ladder_from_store()
    test_wide_base_from_stored_box()
    test_snapshot_frame_to_rows()
    test_reconstruction_diff_and_fidelity()
    test_entries_for_families()
    test_real_artifacts()
    test_compact_entry_layout()
    test_published_file_admission()
    test_history_dates_filters()
    test_v1_view()
    test_build_history_tiers()
    test_subset_diff_and_compare_published()
    test_dumps_full_document()
    test_full_deliverable_integration()
    test_pack_basis_alert()
    test_pack_entry_row_layout()
    test_pack_document_roundtrip()
    test_pack_deliverable_integration()
    test_builder_track_record_gz_wiring()
    print(f"[track-record tests] {CHECKED - len(FAILED)}/{CHECKED} checks passed")
    if NOTES:
        print("OPEN ITEMS (measured, not gates): " + "; ".join(NOTES))
    if FAILED:
        print("FAILED: " + "; ".join(FAILED))
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
