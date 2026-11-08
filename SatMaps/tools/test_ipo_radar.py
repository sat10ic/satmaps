#!/usr/bin/env python3
"""tools/test_ipo_radar.py — fixtures for P3-08 items 3+4 (fresh-IPO funnel + ranking + IPO_CAPACITY_RULE).

Run (plain foreground):
  "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" -u tools/test_ipo_radar.py

Covers, per the task's test contract:
  1. the six pattern fixtures — J-curve, flag, ordinary base, run-without-pause, V-recovery,
     upper-circuit — each classified SEPARATELY, plus the near-miss fixtures that pin the exact
     failed clause of the J-curve and the flag;
  2. the warm-up set at 1/2/3/5/7/12/20 bars: missing metrics read NULL (never 0) while the
     discovery stays visible;
  3. the IPO_CAPACITY_RULE maths — participation cap, risk/exposure/binding, cost floor, the
     SME whole-lot flooring and the under-three-sessions case;
  4. the ranking changes order when a penalty or a piece of evidence flips;
  5. the no-green invariant on every fresh row built by the real block builder;
  6. the frozen contract key set, checked against the CURRENT session artifact's payload (the
     builder's own `ipo_rank_key` is re-run against the payload's own evidence to prove the
     artifact's lane ranks come out of tonight's code).
"""
from __future__ import annotations

import csv
import datetime as dt
import inspect
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import build_theme_matrix as B  # noqa: E402

ARTIFACT = REPO / "market_map_2026-09-22.html"
PAYLOAD_MARK = "const DATA = window.DATA = "

PASSES = 0
FAILS: list[str] = []


def check(name: str, got, want) -> None:
    global PASSES
    if got == want:
        PASSES += 1
    else:
        FAILS.append(f"{name}: got {got!r}, want {want!r}")


def check_true(name: str, cond, detail="") -> None:
    global PASSES
    if cond:
        PASSES += 1
    else:
        FAILS.append(f"{name}: expected true {detail}")


def check_in(name: str, needle: str, hay: str) -> None:
    global PASSES
    if hay is not None and needle in hay:
        PASSES += 1
    else:
        FAILS.append(f"{name}: {needle!r} not found in {hay!r}")


# ---------------------------------------------------------------------------
# fixtures
# ---------------------------------------------------------------------------
START = dt.date(2026, 9, 1)


def mk_series(rows, *, prev0=100.0, start=START, turnover=100.0, volume=1000.0):
    """(o, h, l, c) tuples -> the builder's own per-symbol series shape.

    `prev0` is the first session's previous close (the issue price for a listing day);
    every later bar's prev is the previous close, exactly as load_canonical_data does.
    `turnover` is in LAKHS (the bhavcopy's TURNOVER_LACS unit; crore = lakhs / 100).
    """
    dates, opens, highs, lows, closes, prevs, vols, turns, chgs = [], [], [], [], [], [], [], [], []
    prev = prev0
    for i, r in enumerate(rows):
        o, h, l, c = r
        dates.append(start + dt.timedelta(days=i))
        opens.append(o)
        highs.append(h)
        lows.append(l)
        closes.append(c)
        prevs.append(prev)
        vols.append(volume)
        turns.append(turnover if not isinstance(turnover, (list, tuple)) else turnover[i])
        chgs.append(round(100.0 * (c / prev - 1.0), 2))
        prev = c
    return {"dates": dates, "opens": opens, "highs": highs, "lows": lows, "closes": closes,
            "prevs": prevs, "volumes": vols, "turnovers": turns, "changes": chgs,
            "series": ["EQ"] * len(dates)}


def bars_of(series, listed=START, session=None):
    return B.ipo_radar_bars(series, listed, session or series["dates"][-1])


def flat_bars(n, *, rng_pct=2.0, turnover=100.0, prev0=100.0):
    """n calm bars: symmetric ranges of `rng_pct` percent of the previous close, closes drifting up 0.1."""
    rows = []
    prev = prev0
    for _ in range(n):
        half = prev * rng_pct / 200.0
        c = prev + 0.1
        rows.append((prev, prev + half, prev - half, c))
        prev = c
    return rows


IDENT_COLS = ["Company Name", "Symbol", "Listed On", "Issue Price", "Listing Day Close", "LTP"]


def write_ident_csv(path: Path, rows) -> Path:
    """A minimal NSE-tracker-shaped CSV carrying only the columns load_ipo_identity reads.

    `rows` = (symbol, company name, listed on, issue price, listing day close) tuples.
    """
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(IDENT_COLS)
        for sym, company, listed, issue, ldc in rows:
            w.writerow([company, sym, listed, issue, ldc, ldc])
    return path


# The six pattern fixtures -----------------------------------------------------
# J-curve: 5 bars, four strictly shrinking ranges and an inside bar on the last bar.
JCURVE = [(100, 116, 100, 110), (111, 120, 110, 118), (119, 124, 114, 122),
          (122, 125, 119, 121), (121, 123.5, 119.5, 122)]
# Flag: 9 bars, +39% advance from the first close to the high, the last 7 bars holding 53.7%.
FLAG = [(100, 105, 99, 104), (106, 122, 105, 120), (128, 145, 126, 140),
        (138, 142, 130, 139), (139, 143, 132, 140), (140, 144, 131, 139),
        (139, 143, 133, 140), (140, 144, 132, 139), (139, 142, 134, 140)]
# Ordinary base: 10 bars, a modest +11% advance (< the flag minimum) then 7 shrinking ranges.
BASE = [(100, 103, 99, 102), (102, 107, 101, 106), (106, 112, 105, 110)] + [
    (110, 113.3, 106.7, 110.1), (110.1, 113.6, 106.6, 110.2), (110.2, 114.6, 105.8, 110.3),
    (110.3, 114.2, 106.4, 110.4), (110.4, 113.7, 107.1, 110.5), (110.5, 112.8, 108.2, 110.6),
    (110.6, 111.8, 109.4, 110.7)]
# Run without a pause: 6 bars, every range EXPANDS (no contraction anywhere).
RUN = [(100, 108, 100, 106), (106, 116.07, 106, 114), (114, 126.6, 114, 124),
       (124, 139.5, 124, 136), (136, 155, 136, 152), (152, 175, 152, 172)]
# V-recovery: a +37% spike high at bar 1, a -31% drawdown inside 5 sessions, then a recovery.
VREC = [(100, 104, 99, 102), (105, 140, 104, 138), (138, 139, 110, 112), (112, 115, 96, 98),
        (98, 112, 98, 110), (110, 128, 108, 126), (126, 138, 125, 137)]
# Upper circuit: four locked +5% sessions closing on the high.
UCIRC = [(100, 105, 99, 105), (105, 110.25, 105, 110.25), (110.25, 115.76, 110.25, 115.76),
         (115.76, 121.55, 115.76, 121.55)]
# Near-miss 1: J-curve with shrinking ranges but NO inside bar anywhere.
JCURVE_NO_INSIDE = [(100, 116, 100, 110), (110, 120, 108, 118), (118, 127, 115, 124),
                    (124, 129, 120, 127), (127, 131, 125, 130)]
# Near-miss 2: a flag-shaped advance whose last 7 bars hold only 18% of it, with the tail
# ranges EXPANDING at the end so the base read fails too (the first failing clause is the flag's).
FLAG_SHALLOW = [(100, 105, 99, 104), (106, 124, 110, 120), (128, 148, 120, 140),
                (130, 142, 118, 125), (122, 131, 116, 119), (118, 128, 117, 120),
                (119, 128, 115, 118), (117, 128, 113, 116), (115, 124, 112, 115)]


def section_patterns() -> None:
    cases = [
        ("J-curve", JCURVE, "J-curve watch", "EQ"),
        ("flag", FLAG, "IPO-flag watch", "EQ"),
        ("ordinary base", BASE, "Base watch", "EQ"),
        ("run-without-pause", RUN, "No contraction yet", "EQ"),
        ("V-recovery", VREC, "V-recovery (hard watch)", "EQ"),
        ("upper-circuit", UCIRC, "Upper-circuit ladder", "EQ"),
        ("J-curve near-miss", JCURVE_NO_INSIDE, "No contraction yet", "EQ"),
        ("flag near-miss", FLAG_SHALLOW, "No contraction yet", "EQ"),
    ]
    states, clauses = [], []
    for label, rows, want_state, _ in cases:
        p = B.ipo_radar_pattern(bars_of(mk_series(rows)), B.IPO_RADAR_RULES)
        check(f"pattern/{label}/state", p["state"], want_state)
        states.append(p["state"])
        clauses.append(p["failedClause"])
    # the six pattern cases classify SEPARATELY (no two share a state+clause pair)
    check_true("pattern/six cases classify separately",
               len({(s, c) for s, c in zip(states, clauses)}) == len(cases),
               detail=str(list(zip(states, clauses))))
    # exact failed clauses (the two near-misses and the run carry one; the passing ones do not)
    check("pattern/J-curve carries no failed clause", clauses[0], None)
    check("pattern/flag carries no failed clause", clauses[1], None)
    check("pattern/base carries no failed clause", clauses[2], None)
    check_in("pattern/run-without-pause clause", "shrinking", clauses[3])
    check_in("pattern/J-curve near-miss clause", "no inside bar", clauses[6])
    check_in("pattern/flag near-miss clause", "held only", clauses[7])
    check("pattern/failed clauses are pairwise distinct",
          len({c for c in clauses if c}), len([c for c in clauses if c]))
    for label, rows, _, _ in cases:
        p = B.ipo_radar_pattern(bars_of(mk_series(rows)), B.IPO_RADAR_RULES)
        check_true(f"pattern/{label}/nearMiss is a bool", isinstance(p["nearMiss"], bool))
    # the fixture clauses, verbatim
    p_run = B.ipo_radar_pattern(bars_of(mk_series(RUN)), B.IPO_RADAR_RULES)
    check("pattern/run exact clause", p_run["failedClause"],
          "J-curve: only 0 consecutive shrinking range(s) ending tonight (3 needed)")
    p_nm = B.ipo_radar_pattern(bars_of(mk_series(JCURVE_NO_INSIDE)), B.IPO_RADAR_RULES)
    check("pattern/J-curve near-miss exact clause", p_nm["failedClause"],
          "J-curve: 4 shrinking ranges but no inside bar in 5 bar(s) (the last inside bar is absent)")
    p_f = B.ipo_radar_pattern(bars_of(mk_series(FLAG_SHALLOW)), B.IPO_RADAR_RULES)
    check("pattern/flag near-miss exact clause", p_f["failedClause"],
          "IPO-flag: the advance +42.31% is held only 18% over the last 7 bar(s) (50% needed)")
    p_uc = B.ipo_radar_pattern(bars_of(mk_series(UCIRC)), B.IPO_RADAR_RULES)
    check_in("pattern/upper-circuit clause", "upper-circuit session(s)", p_uc["failedClause"])
    # the J-curve fixture also carries a real pivot/stop (K1.2's tight-area high+low)
    p_jc = B.ipo_radar_pattern(bars_of(mk_series(JCURVE)), B.IPO_RADAR_RULES)
    check("pattern/J-curve pivot", p_jc["pivot"], 125.0)
    check("pattern/J-curve stop", p_jc["stop"], 110.0)


def section_warmup() -> None:
    """1/2/3/5/7/12/20 bars: missing metrics are NULL (never 0), discovery stays visible."""
    ident_rec = {"key": "NSE|FIX|2026-09-01", "firstSeenAt": "2026-09-23T03:00:00", "identityState": "verified"}
    row = {"s": "FIX", "listed": "2026-09-01", "listedSessions": 1, "ipoOrigin": "mainboard",
           "ipoIdentityState": "verified", "issuePrice": 100.0, "listingDayClose": 101.0,
           "px": 101.0, "adr20": None, "circuit": "NONE", "hazards": [], "isT2T": False}
    for n in (1, 2, 3, 5, 7, 12, 20):
        series = mk_series(flat_bars(n), turnover=250.0)
        r = B.ipo_radar_row(row, series, identity_rec=ident_rec,
                            session_day=series["dates"][-1], dates=series["dates"],
                            universe_changes=None, new_arrival=True)
        tag = f"warmup/{n}bars"
        check(f"{tag}/dated position-map candles", len(r["positionMap"]["history"]), n)
        check(f"{tag}/position-map first date", r["positionMap"]["history"][0]["date"], "2026-09-01")
        check_true(f"{tag}/weekly history does not become a made-up 10-week value",
                   r["positionMap"]["weekly"]["sma10"] is None)
        check_true(f"{tag}/discovery visible", r["stages"][0]["name"] == "Discover" and r["stages"][0]["pass"] is True)
        check(f"{tag}/vsNiftyPct", r["vsNiftyPct"], None)
        check(f"{tag}/vsUniversePct (no benchmark supplied)", r["vsUniversePct"], None)
        check_true(f"{tag}/stage is a contract stage", r["stage"] in (
            "Discovered", "Developing", "Watch", "Extended", "Unsafe", "Identity conflict",
            "Invalidated", "No controlled entry yet"), detail=r["stage"])
        # turnover3dCr needs three completed NON-listing sessions
        check(f"{tag}/turnover3dCr", r["turnover3dCr"], None if n <= 3 else 2.5)
        # the distance in median-range multiples needs >= 3 bars
        if n < 3:
            check(f"{tag}/pattern.distanceRangeMult", r["pattern"]["distanceRangeMult"], None)
            check(f"{tag}/rankEvidence.contractionBars", r["rankEvidence"]["contractionBars"], None)
        else:
            check_true(f"{tag}/contractionBars is a count", isinstance(r["rankEvidence"]["contractionBars"], int))
        # never a fabricated zero where a measurement is missing
        for key in ("vsNiftyPct", "turnover3dCr"):
            check_true(f"{tag}/{key} is not 0", r[key] != 0, detail=repr(r[key]))
        # the first-close return is a REAL zero at one bar and a real number after
        if n == 1:
            check(f"{tag}/sinceFirstClosePct (a measured zero, not a missing one)", r["sinceFirstClosePct"], 0.0)
        else:
            check_true(f"{tag}/sinceFirstClosePct measured", isinstance(r["sinceFirstClosePct"], float))
        # no stage value leaks a Python None
        for st in r["stages"]:
            check_true(f"{tag}/stage {st['name']} value formats", "None" not in str(st["value"]))
        check_true(f"{tag}/whyNotReady present", bool(r["whyNotReady"]))
    # a zero-range last bar reads closeLocation null, never 0 (the range is unknown)
    series = mk_series([(100, 105, 99, 102), (102, 103, 103, 103)])
    b = bars_of(series)
    check("warmup/zero-range close-location is null", b[-1]["clLoc"], None)
    # a missing turnover reads null, never 0 (the exchange reported nothing)
    series = mk_series(flat_bars(5), turnover=0.0)
    r = B.ipo_radar_row(row, series, identity_rec=None, session_day=series["dates"][-1],
                        dates=series["dates"], universe_changes=None, new_arrival=False)
    check("warmup/zero turnover is never read as a measurement", r["turnover3dCr"], None)


def section_capacity() -> None:
    """IPO_CAPACITY_RULE: the participation cap, risk/exposure, the cost floor, SME lots, <3 sessions."""
    # --- the base case: 4 sessions; the listing day is excluded, so the non-listing turnovers
    #     are 1.0 / 2.0 / 3.0 cr -> median 2.0, latest 3.0 -> safeTurnover = 2.0 cr
    #     capRs = 1% x 2.0cr = Rs 200,000 ; entry 100, stop 90 -> sharesLiq = 2000
    #     capital 1,000,000 -> risk 2000, exposure 2500 -> shares 2000
    #     committed 200,000 ; 1R 20,000 ; round-trip 700 = 3.5% of 1R -> pass
    rows = [(100, 104, 99, 100), (100, 104, 99, 100), (100, 104, 99, 100), (100, 104, 99, 100)]
    series = mk_series(rows, turnover=[100.0, 100.0, 200.0, 300.0])
    bars = bars_of(series)
    cap = B.ipo_capacity_rule(bars, 100.0, 90.0, "mainboard", capital=1_000_000)
    check("capacity/safeTurnoverCr", cap["safeTurnoverCr"], 2.0)
    check("capacity/latest session caps the safe turnover",
          B.ipo_capacity_rule(bars_of(mk_series(rows, turnover=[100.0, 400.0, 400.0, 50.0])),
                              100.0, 90.0, "mainboard", capital=1_000_000)["safeTurnoverCr"], 0.5)
    check("capacity/listing day excluded", cap["sessionsUsed"], 3)
    check("capacity/liqCapPct standard", cap["liqCapPct"], 1)
    check("capacity/capRs", cap["capRs"], 200000.0)
    check("capacity/sharesLiquidity", cap["sharesLiquidity"], 2000)
    check("capacity/sharesRisk", cap["sharesRisk"], 2000)
    check("capacity/sharesExposure", cap["sharesExposure"], 2500)
    check("capacity/shares", cap["shares"], 2000)
    check("capacity/committedRs", cap["committedRs"], 200000.0)
    check("capacity/oneRRs", cap["oneRRs"], 20000.0)
    check("capacity/roundTripRs", cap["roundTripRs"], 700.0)
    check("capacity/costFloor", cap["costFloor"], "pass")
    check("capacity/pass", cap["pass"], True)
    # the binding cap moves with capital: 500k -> risk binds, 2M -> liquidity binds
    check("capacity/binding with 500k",
          B.ipo_capacity_rule(bars, 100.0, 90.0, "mainboard", capital=500_000)["binding"], "risk")
    check("capacity/shares with 500k",
          B.ipo_capacity_rule(bars, 100.0, 90.0, "mainboard", capital=500_000)["shares"], 1000)
    check("capacity/binding with 2M",
          B.ipo_capacity_rule(bars, 100.0, 90.0, "mainboard", capital=2_000_000)["binding"], "liquidity")
    # no capital in the build -> the risk/exposure caps read null with a reason, never 0
    cap_nc = B.ipo_capacity_rule(bars, 100.0, 90.0, "mainboard")
    check("capacity/no capital -> sharesRisk null", cap_nc["sharesRisk"], None)
    check("capacity/no capital -> sharesExposure null", cap_nc["sharesExposure"], None)
    check("capacity/no capital still sizes the liquidity cap", cap_nc["shares"], 2000)
    check_in("capacity/no capital note", "capital is a client setting", cap_nc["note"])
    # --- SME: floor to whole market lots
    sme = B.ipo_capacity_rule(bars, 100.0, 90.0, "sme", lot_size=300, capital=1_000_000)
    check("capacity/sme lots", sme["lots"], 6)
    check("capacity/sme shares floored to whole lots", sme["shares"], 1800)
    check("capacity/sme pass", sme["pass"], True)
    # --- SME: no affordable full lot -> Watch
    sme_big = B.ipo_capacity_rule(bars, 100.0, 90.0, "sme", lot_size=5000, capital=1_000_000)
    check("capacity/sme no affordable lot status", sme_big["status"], "no-affordable-lot")
    check("capacity/sme no affordable lot never passes", sme_big["pass"], False)
    check_in("capacity/sme no affordable lot note", "Watch", sme_big["note"])
    # --- SME with an unknown lot size: no lot flooring is applied, never a silent Ready
    sme_unknown = B.ipo_capacity_rule(bars, 100.0, 90.0, "sme", lot_size=None, capital=1_000_000)
    check("capacity/sme unknown lot status", sme_unknown["status"], "lot-unknown")
    check("capacity/sme unknown lot never passes", sme_unknown["pass"], False)
    check_in("capacity/sme unknown lot note", "lot size", sme_unknown["note"])
    # --- under three completed post-listing sessions: no measured liquidity yet
    cap2 = B.ipo_capacity_rule(bars_of(mk_series(rows[:2])), 100.0, 90.0, "mainboard", capital=1_000_000)
    check("capacity/<3 sessions status", cap2["status"], "provisional")
    check("capacity/<3 sessions safeTurnoverCr is null", cap2["safeTurnoverCr"], None)
    check("capacity/<3 sessions never passes", cap2["pass"], False)
    check_in("capacity/<3 sessions note", "fewer than 3 completed post-listing sessions", cap2["note"])
    # --- the cost floor: a tiny position whose round-trip cost exceeds 25% of 1R
    tight = B.ipo_capacity_rule(bars_of(mk_series(rows, turnover=[10.0, 10.0, 10.0, 10.0])),
                                100.0, 99.0, "mainboard", capital=100_000)
    check("capacity/cost floor fails", tight["costFloor"], "fail")
    check("capacity/cost floor blocks", tight["pass"], False)
    check_in("capacity/cost floor note", "round-trip costs", tight["note"])
    # --- the participation cap can buy less than one share -> Watch, not a zero-size plan
    thin = B.ipo_capacity_rule(bars_of(mk_series(rows, turnover=[1.0, 1.0, 1.0, 1.0])),
                               10000.0, 9000.0, "mainboard", capital=1_000_000)
    check("capacity/thin cap shares", thin["shares"], 0)
    check("capacity/thin cap never passes", thin["pass"], False)
    check_in("capacity/thin cap note", "less than one share", thin["note"])


def section_ranking() -> None:
    """The watch-first ordering: a penalty or an evidence flip must change the order."""
    base = {"pivotDefended": True, "contractionBars": 4, "ownDemandPct": 12.0,
            "sinceListingRsPct": 3.0, "turnoverOk": True, "penalties": []}
    worse = dict(base, penalties=["upper circuit 2026-09-18"])
    k = B.ipo_rank_key
    check_true("rank/penalty flips the order", k("Watch", base) < k("Watch", worse))
    check_true("rank/penalty flip is reversible", k("Watch", worse) > k("Watch", base))
    no_defence = dict(base, pivotDefended=False)
    check_true("rank/a defended pivot beats an undefended one", k("Watch", base) < k("Watch", no_defence))
    short_contract = dict(base, contractionBars=2)
    check_true("rank/3+ bar contraction beats a shorter one", k("Watch", base) < k("Watch", short_contract))
    weak_demand = dict(base, ownDemandPct=1.0, sinceListingRsPct=-2.0)
    check_true("rank/own demand + RS breaks the tie", k("Watch", base) < k("Watch", weak_demand))
    no_turnover = dict(base, turnoverOk=None)
    check_true("rank/measured turnover beats an unmeasured one", k("Watch", base) < k("Watch", no_turnover))
    check_true("rank/Watch beats Developing", k("Watch", base) < k("Developing", base))
    check_true("rank/safe beats unsafe",
               k("Watch", base) < k("Unsafe", dict(base, penalties=["x", "y"])))
    # an end-to-end sort through the real row builder
    ident_rec = {"key": "NSE|FIX|2026-09-01", "firstSeenAt": "2026-09-23T03:00:00"}
    row = {"s": "FIX", "listed": "2026-09-01", "listedSessions": 5, "ipoOrigin": "mainboard",
           "ipoIdentityState": "verified", "issuePrice": 100.0, "listingDayClose": 101.0, "px": 122.0,
           "adr20": None, "circuit": "NONE", "hazards": [], "isT2T": False}
    series = mk_series(JCURVE, turnover=100.0)
    good = B.ipo_radar_row(row, series, identity_rec=ident_rec, session_day=series["dates"][-1],
                           dates=series["dates"], universe_changes=None, new_arrival=True)
    bad = B.ipo_radar_row(dict(row, isT2T=True), series, identity_rec=ident_rec,
                          session_day=series["dates"][-1], dates=series["dates"],
                          universe_changes=None, new_arrival=True)
    check("rank/fixture: the clean J-curve row reads Watch", good["stage"], "Watch")
    check("rank/fixture: the T2T row reads Unsafe", bad["stage"], "Unsafe")
    ordered = sorted([bad, good], key=lambda r: k(r["stage"], r["rankEvidence"]))
    check("rank/fixture: Watch sorts first in a lane", ordered[0]["symbol"], "FIX")
    check("rank/fixture: the unsafe row is the red one", ordered[1]["lamp"], "red")


def section_no_green() -> None:
    """No fabricated green anywhere: the real block builder's rows are checked one by one."""
    ident_rec = {"key": "NSE|FIX|2026-09-01", "firstSeenAt": "2026-09-23T03:00:00"}
    dates = [START + dt.timedelta(days=i) for i in range(6)]
    data = {
        "SAFE": mk_series(JCURVE, start=dates[0], turnover=300.0),
        "RED": mk_series(UCIRC, start=dates[0], turnover=300.0),
        "SHORT": mk_series(flat_bars(2), start=dates[0], turnover=300.0),
    }
    for s in data.values():
        s["dates"] = dates[:len(s["dates"])]
    rows = []
    for sym, series in data.items():
        rows.append({"s": sym, "etf": "", "listed": dates[0].isoformat(),
                     "listedSessions": len(series["dates"]), "ipoOrigin": "mainboard",
                     "ipoIdentityState": "verified", "issuePrice": 100.0, "listingDayClose": 101.0,
                     "px": series["closes"][-1], "adr20": None, "circuit": "NONE",
                     "hazards": [], "isT2T": sym == "RED"})
    ident = {"rows": {"SAFE": ident_rec, "RED": ident_rec, "SHORT": ident_rec},
             "firstSeenAt": "2026-09-23T03:00:00", "ingestedAt": "2026-09-23T04:00:00"}
    ipo_block = {"discoveries": [
        {"symbol": "UNMAPPED1", "ipoOrigin": "sme", "listingDay": dates[1].isoformat(),
         "key": "NSE|UNMAPPED1|2026-09-02", "issuePrice": 10.0, "listingDayClose": 12.0,
         "ipoIdentityState": "verified", "firstSeenAt": "2026-09-23T03:00:00",
         "bhavcopySeries": "SM", "tradable": False, "why": "bhavcopy SERIES SM (NSE SME platform) is outside the loaded universe SERIES_KEEP=['BE', 'BZ', 'EQ']"},
    ]}
    block = B.ipo_radar_block(rows, data, dates, dates[-1], ident, ipo_block)
    check("no-green/block built", block is not None, True)
    check("no-green/readyEnabled", block["readyEnabled"], False)
    check("no-green/audit ready", block["audit"]["ready"], 0)
    check_true("no-green/fresh rows present", len(block["fresh"]) == 4, detail=str(len(block["fresh"])))
    for r in block["fresh"]:
        tag = f"no-green/{r['symbol']}"
        check_true(f"{tag}/stage is never Ready", r["stage"] != "Ready")
        check_true(f"{tag}/lamp is never green", r["lamp"] != "green", detail=r["lamp"])
        check_true(f"{tag}/whyNotReady non-null", bool(r["whyNotReady"]))
        check_true(f"{tag}/blockingReason non-null", bool(r["blockingReason"]))
        check_true(f"{tag}/stages in funnel order",
                   [s["name"] for s in r["stages"]] == list(B.IPO_RADAR_STAGE_ORDER))
    lane_symbols = [x["symbol"] for lane in block["lanes"].values() for x in lane["rows"]]
    check_true("no-green/a red row never enters a lane strip", "RED" not in lane_symbols)
    check_true("no-green/an unmapped discovery never enters a lane strip", "UNMAPPED1" not in lane_symbols)
    check_true("no-green/lane rows are capped at 3",
               all(len(lane["rows"]) <= 3 for lane in block["lanes"].values()))
    sme_lane = block["lanes"]["sme"]
    check_true("no-green/the SME lane ships an empty rows list with a reason",
               sme_lane["rows"] == [] and bool(sme_lane["note"]), detail=str(sme_lane))
    check_in("no-green/the SME note names the reason", "price universe", sme_lane["note"])
    check_true("no-green/fresh is newest-listing-first",
               [r["listed"] for r in block["fresh"]] == sorted([r["listed"] for r in block["fresh"]], reverse=True))


def _payload_from_artifact() -> dict | None:
    if not ARTIFACT.exists():
        return None
    txt = ARTIFACT.read_text(encoding="utf-8", errors="replace")
    i = txt.find(PAYLOAD_MARK)
    if i < 0:
        return None
    i += len(PAYLOAD_MARK)
    j = txt.find(";\n", i)
    if j < 0:
        return None
    return json.loads(txt[i:j])


ROW_KEYS = {"symbol", "origin", "mapped", "listed", "ageSessions", "identityState", "issuePrice",
            "listingDayClose", "firstClose", "sinceFirstClosePct", "vsNiftyPct", "positiveCloses",
            "closeLocation", "turnover3dCr", "microchart", "stage", "lamp", "pattern", "stages",
            "rank", "rankEvidence", "firstSeenAt", "newArrival", "whyHere", "whyNotReady",
            "blockingReason"}
TOP_KEYS = {"schema", "session", "windowSessions", "readyEnabled", "capacityRule", "laneOrder",
            "lanes", "fresh", "audit"}
AUDIT_KEYS = {"freshNames", "mapped", "unmapped", "mainboard", "sme", "ready", "watch", "extended",
              "unsafe", "identityConflict", "invalidated", "noPivot"}
PATTERN_KEYS = {"state", "nearMiss", "failedClause", "pivot", "stop", "distancePct", "distanceRangeMult"}
EVIDENCE_KEYS = {"pivotDefended", "contractionBars", "ownDemandPct", "sinceListingRsPct",
                 "turnoverOk", "penalties"}
CAPACITY_KEYS = {"name", "status", "basis", "listingDayExcluded", "formula", "note"}


def section_contract_on_artifact() -> None:
    payload = _payload_from_artifact()
    check_true("artifact/current session payload readable", payload is not None, detail=str(ARTIFACT))
    if payload is None:
        return
    radar = payload.get("ipoRadar")
    check_true("artifact/payload.ipoRadar present", radar is not None,
               detail="the frozen key the UI gates on (rebuild required)")
    if radar is None:
        return
    check_true("artifact/top-level key set is covered", TOP_KEYS <= set(radar), detail=str(sorted(TOP_KEYS - set(radar))))
    check("artifact/session matches the payload session", radar["session"], payload["session"])
    check("artifact/readyEnabled", radar["readyEnabled"], False)
    check_true("artifact/capacityRule key set", CAPACITY_KEYS <= set(radar["capacityRule"]))
    check("artifact/capacityRule status", radar["capacityRule"]["status"], "provisional")
    check("artifact/capacityRule excludes the listing day", radar["capacityRule"]["listingDayExcluded"], True)
    check("artifact/laneOrder", radar["laneOrder"], ["mainboard", "sme"])
    check_true("artifact/audit key set", AUDIT_KEYS <= set(radar["audit"]), detail=str(sorted(AUDIT_KEYS - set(radar["audit"]))))
    check("artifact/audit ready is 0", radar["audit"]["ready"], 0)
    check("artifact/audit watch matches the stage tally",
          radar["audit"]["watch"], radar["audit"]["stages"].get("Watch", 0))
    check_true("artifact/audit freshNames matches the fresh list",
               radar["audit"]["freshNames"] == len(radar["fresh"]))
    check_true("artifact/audit counts the lanes",
               radar["audit"]["mainboard"] + radar["audit"]["sme"] == radar["audit"]["freshNames"])
    check_true("artifact/audit mapped+unmapped = fresh",
               radar["audit"]["mapped"] + radar["audit"]["unmapped"] == radar["audit"]["freshNames"])
    # the fresh list's newest-listing-first order
    check_true("artifact/fresh is newest-listing-first",
               [str(r.get("listed")) for r in radar["fresh"]]
               == sorted([str(r.get("listed")) for r in radar["fresh"]], reverse=True))
    for lane, spec in radar["lanes"].items():
        check_true(f"artifact/lane {lane} shape", {"label", "count", "rows"} <= set(spec))
        check_true(f"artifact/lane {lane} caps rows at 3", len(spec["rows"]) <= 3, detail=str(len(spec["rows"])))
        check_true(f"artifact/lane {lane} rows are fresh rows", all(x in radar["fresh"] for x in spec["rows"]))
        check_true(f"artifact/lane {lane} origin matches", all(x["origin"] == lane for x in spec["rows"]))
    real = [r for r in radar["fresh"] if r["mapped"]]
    check_true("artifact/at least one mapped fresh row carries the full key set",
               bool(real) and all(ROW_KEYS <= set(r) for r in real),
               detail=str(sorted(ROW_KEYS - set(real[0]))) if real else "no mapped row")
    check_true("artifact/pattern key set", all(PATTERN_KEYS <= set(r["pattern"]) for r in radar["fresh"]))
    check_true("artifact/rankEvidence key set", all(EVIDENCE_KEYS <= set(r["rankEvidence"]) for r in radar["fresh"]))
    check_true("artifact/stages carry name/pass/clause/value",
               all(set(s) >= {"name", "pass", "clause", "value"} for r in radar["fresh"] for s in r["stages"]))
    check_true("artifact/every fresh row runs the full funnel",
               all([s["name"] for s in r["stages"]] == list(B.IPO_RADAR_STAGE_ORDER) for r in radar["fresh"]))
    check_true("artifact/no fresh row is Ready",
               all(r["stage"] != "Ready" for r in radar["fresh"]))
    check_true("artifact/no fresh row has a green lamp",
               all(r["lamp"] != "green" for r in radar["fresh"]))
    check_true("artifact/every non-Ready fresh row carries whyNotReady",
               all(bool(r["whyNotReady"]) for r in radar["fresh"] if r["stage"] != "Ready"))
    check_true("artifact/unmapped rows fabricate no candles",
               all(r["microchart"] == [] and r["firstClose"] is None for r in radar["fresh"] if not r["mapped"]))
    check_true("artifact/mapped rows carry candles", all(r["microchart"] for r in real))
    check_true("artifact/vsNiftyPct is null everywhere (never a fabricated 0)",
               all(r["vsNiftyPct"] is None for r in radar["fresh"]))
    check_true("artifact/session is the payload's own session date",
               radar["session"] == payload["session"] == "2026-09-22")
    # the builder's own ranking function, re-run over the artifact's own evidence: the
    # published lane ranks must come out of tonight's code, in tonight's order
    for lane, spec in radar["lanes"].items():
        ranked = sorted([r for r in radar["fresh"] if r["origin"] == lane and r["mapped"]],
                        key=lambda r: B.ipo_rank_key(r["stage"], r["rankEvidence"]))
        check_true(f"artifact/lane {lane} rank field matches the published order",
                   [r["rank"] for r in ranked] == list(range(1, len(ranked) + 1)),
                   detail=str([(r["symbol"], r["rank"], r["stage"]) for r in ranked]))
        sound = [r for r in ranked if r["stage"] not in B.IPO_RADAR_RED_STAGES]
        check_true(f"artifact/lane {lane} strip = the top sound rows in rank order",
                   spec["rows"] == sound[:3],
                   detail=f"rows {[r['symbol'] for r in spec['rows']]} vs {[r['symbol'] for r in sound[:3]]}")
        if not spec["rows"]:
            check_true(f"artifact/lane {lane} empty strip carries a note", bool(spec.get("note")),
                       detail=str(spec.get("note")))
    # the identity file's own two showcase names are discovered (never guaranteed Ready)
    syms = {r["symbol"] for r in radar["fresh"]}
    check_true("artifact/KANOHAR is discovered", "KANOHAR" in syms)
    check_true("artifact/GLASSWALL is discovered", "GLASSWALL" in syms)
    for r in radar["fresh"]:
        if r["symbol"] in ("KANOHAR", "GLASSWALL"):
            check_true(f"artifact/{r['symbol']} never reads Ready", r["stage"] != "Ready")


def section_freshness() -> None:
    """Item 6: first_seen_at cannot back-date an alert; a stale or provisional identity never promotes."""
    session = dt.date(2026, 9, 22)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        state = td / "ingest_state.json"

        # --- 1. a fresh source: every row verified, the stamp is the ingest day
        fresh = write_ident_csv(td / "fresh.csv", [
            ("KANOHAR", "Kanohar Electricals", "16-09-2026", "100.00", "110.00"),
            ("GLASSWALL", "Glasswall Systems", "17-09-2026", "200.00", "205.00"),
        ])
        ident = B.load_ipo_identity(session, path=fresh, state_path=state, persist=True)
        check("fresh/identity read", ident is not None, True)
        check("fresh/stale flag", ident["stale"], False)
        check("fresh/tally", ident["audit"]["stateTally"], {"verified": 2, "provisional": 0, "conflict": 0})
        check("fresh/dateAgeDays (09-22 minus the max listing date)", ident["audit"]["counts"]["dateAgeDays"], 5)
        check_true("fresh/firstIngest on a new sha", ident["audit"]["counts"]["firstIngest"], True)
        stamp = ident["firstSeenAt"]
        check_true("fresh/firstSeenAt is the ingest day",
                   str(stamp)[:10] == ident["ingestedAt"][:10], detail=str(stamp))
        check_true("fresh/every row carries the stamp",
                   all(r["firstSeenAt"] == stamp for r in ident["rows"].values()))

        # --- 2. the SAME bytes again: the stamp cannot move (no re-dating, no back-dating)
        again = B.load_ipo_identity(session, path=fresh, state_path=state, persist=True)
        check("fresh/same sha keeps first_seen_at", again["firstSeenAt"], stamp)
        check("fresh/same sha is not a first ingest", again["audit"]["counts"]["firstIngest"], False)
        check("fresh/countDelta on a re-ingest", again["audit"]["counts"]["countDelta"], 0)

        # --- 3. a STALE source (mtime 30 days old): verified -> provisional, with the reason.
        # Control pair: the SAME row content read verified in step 1 — the staleness rule,
        # not the content, is what moves the state.
        stale = write_ident_csv(td / "stale.csv", [
            ("KANOHAR", "Kanohar Electricals", "16-09-2026", "100.00", "110.00"),
        ])
        old = dt.datetime.now() - dt.timedelta(days=30)
        os.utime(stale, (old.timestamp(), old.timestamp()))
        st = B.load_ipo_identity(session, path=stale, state_path=state, persist=True)
        check("stale/stale flag", st["stale"], True)
        check("stale/fileAgeDays", st["audit"]["counts"]["fileAgeDays"], 30)
        check("stale/row downgraded", st["rows"]["KANOHAR"]["identityState"], "provisional")
        st_reasons = st["rows"]["KANOHAR"]["stateReasons"]
        check_in("stale/reason names the staleness", "source is stale",
                 st_reasons[-1] if st_reasons else "")
        check_true("stale/no row stays verified",
                   all(r["identityState"] != "verified" for r in st["rows"].values()))

        # --- 4. a row-level defect: an unusable price -> provisional, its sibling stays verified
        mixed = write_ident_csv(td / "mixed.csv", [
            ("KANOHAR", "Kanohar Electricals", "16-09-2026", "100.00", "110.00"),
            ("BADPRICE", "Bad Price Ltd", "18-09-2026", "0", "12.00"),
        ])
        mx = B.load_ipo_identity(session, path=mixed, state_path=state, persist=True)
        check("row-level/stale flag", mx["stale"], False)
        check("row-level/defective row is provisional", mx["rows"]["BADPRICE"]["identityState"], "provisional")
        bp_reasons = mx["rows"]["BADPRICE"]["stateReasons"]
        check_in("row-level/reason names the field", "issue price", (bp_reasons or [""])[0])
        check("row-level/clean sibling stays verified", mx["rows"]["KANOHAR"]["identityState"], "verified")

        # --- 5. a duplicate key -> conflict (the most severe state wins)
        dup = write_ident_csv(td / "dup.csv", [
            ("KANOHAR", "Kanohar Electricals", "16-09-2026", "100.00", "110.00"),
            ("KANOHAR", "Kanohar Electricals", "16-09-2026", "100.00", "110.00"),
        ])
        dp = B.load_ipo_identity(session, path=dup, state_path=state, persist=True)
        check("conflict/duplicate key reads conflict", dp["rows"]["KANOHAR"]["identityState"], "conflict")
        dup_reasons = dp["rows"]["KANOHAR"]["stateReasons"]
        check_in("conflict/reason names the key", "duplicate key", (dup_reasons or [""])[0])
        check("conflict/tally", dp["audit"]["stateTally"], {"verified": 0, "provisional": 0, "conflict": 1})

    # --- 6. a provisional identity on a radar row: published, never promoted
    row = {"s": "PROV", "listed": "2026-09-16", "listedSessions": 5, "ipoOrigin": "mainboard",
           "ipoIdentityState": "provisional", "issuePrice": 100.0, "listingDayClose": 101.0,
           "px": 122.0, "adr20": None, "circuit": "NONE", "hazards": [], "isT2T": False}
    series = mk_series(JCURVE, turnover=300.0)
    prov = B.ipo_radar_row(row, series,
                           identity_rec={"key": "NSE|PROV|2026-09-16",
                                         "firstSeenAt": "2026-09-20T09:00:00",
                                         "identityState": "provisional"},
                           session_day=series["dates"][-1], dates=series["dates"],
                           universe_changes=None, new_arrival=False)
    check("provisional/state is published on the row", prov["identityState"], "provisional")
    check_true("provisional/never Ready", prov["stage"] != "Ready", detail=prov["stage"])
    check_true("provisional/never a green lamp", prov["lamp"] != "green", detail=prov["lamp"])
    check_true("provisional/whyNotReady present", bool(prov["whyNotReady"]))
    check_in("provisional/the Discover rung names the state", "state provisional",
             prov["stages"][0]["clause"])

    # --- 7. newArrival: the pulse fires only on the day the snapshot was FIRST seen
    dates = [START + dt.timedelta(days=i) for i in range(6)]
    series = mk_series(JCURVE, start=dates[0], turnover=300.0)
    series["dates"] = dates[:len(series["dates"])]
    rows = [{"s": "FIX", "etf": "", "listed": dates[0].isoformat(),
             "listedSessions": len(series["dates"]), "ipoOrigin": "mainboard",
             "ipoIdentityState": "verified", "issuePrice": 100.0, "listingDayClose": 101.0,
             "px": series["closes"][-1], "adr20": None, "circuit": "NONE", "hazards": [], "isT2T": False}]
    rec = {"key": "NSE|FIX|2026-09-01", "firstSeenAt": "2026-09-23T03:00:00", "identityState": "verified"}
    disc = {"symbol": "UNMAPPED1", "ipoOrigin": "sme", "listingDay": dates[1].isoformat(),
            "key": "NSE|UNMAPPED1|2026-09-02", "issuePrice": 10.0, "listingDayClose": 12.0,
            "ipoIdentityState": "verified", "firstSeenAt": "2026-09-23T03:00:00",
            "bhavcopySeries": "SM", "tradable": False,
            "why": "bhavcopy SERIES SM is outside the loaded universe SERIES_KEEP=['BE', 'BZ', 'EQ']"}
    today = {"rows": {"FIX": rec}, "firstSeenAt": "2026-09-23T03:00:00",
             "ingestedAt": "2026-09-23T03:05:00"}
    blk = B.ipo_radar_block(rows, {"FIX": series}, dates, dates[-1], today, {"discoveries": [disc]})
    check_true("newArrival/a same-day first_seen fires the pulse",
               bool(blk["fresh"]) and all(r["newArrival"] for r in blk["fresh"]),
               detail=str([(r["symbol"], r["newArrival"]) for r in blk["fresh"]]))
    older = {"rows": {"FIX": dict(rec, firstSeenAt="2026-09-20T03:00:00")},
             "firstSeenAt": "2026-09-20T03:00:00", "ingestedAt": "2026-09-23T03:05:00"}
    blk2 = B.ipo_radar_block(rows, {"FIX": series}, dates, dates[-1], older,
                             {"discoveries": [dict(disc, firstSeenAt="2026-09-20T03:00:00")]})
    check_true("newArrival/an older first_seen_at cannot fire a pulse",
               bool(blk2["fresh"]) and not any(r["newArrival"] for r in blk2["fresh"]),
               detail=str([(r["symbol"], r["newArrival"]) for r in blk2["fresh"]]))
    check_true("newArrival/every row still carries its own firstSeenAt",
               all(r["firstSeenAt"] == "2026-09-20T03:00:00" for r in blk2["fresh"]),
               detail=str([(r["symbol"], r["firstSeenAt"]) for r in blk2["fresh"]]))


def section_risk_continuity() -> None:
    """Item 6: the radar layer sizes only — no computeLevels money-maths, no cap or ceiling move,
    and a locked / unsafe name can never read Ready."""
    guarded = {"ipo_radar_row": B.ipo_radar_row, "ipo_radar_block": B.ipo_radar_block,
               "ipo_radar_pattern": B.ipo_radar_pattern, "ipo_radar_supply": B.ipo_radar_supply,
               "ipo_capacity_rule": B.ipo_capacity_rule, "ipo_rank_key": B.ipo_rank_key,
               "ipo_radar_discovery_row": B.ipo_radar_discovery_row}
    for name, fn in guarded.items():
        src = inspect.getsource(fn)
        check_true(f"risk/{name} never calls computeLevels", "computeLevels(" not in src)
        check_true(f"risk/{name} never publishes a Ready stage", '"Ready"' not in src)
        check_true(f"risk/{name} never paints a green lamp", '"green"' not in src)
    # the grep technique can find the token it forbids: the money-maths live in the UI layer
    ui_levels = (REPO / "ui/js/levels.js").read_text(encoding="utf-8")
    check_true("risk/control: computeLevels( exists in ui/js/levels.js, so the guard above can fail",
               "computeLevels(" in ui_levels)
    ui_app = (REPO / "ui/js/app.js").read_text(encoding="utf-8")
    check_true("risk/control: the \"Ready\" / \"green\" tokens exist in ui/js/app.js, so those guards can fail",
               '"Ready"' in ui_app and '"green"' in ui_app)
    # the pinned rule constants (an owner-approved change moves these; a refactor does not)
    R = B.IPO_RADAR_RULES
    check("risk/windowSessions", R["windowSessions"], 15)
    check("risk/minNonListingSessions", R["minNonListingSessions"], 3)
    check("risk/liqCapPct (the Part K caps)", R["liqCapPct"], {"standard": 1, "aggressive": 2})
    check("risk/K1.2 stop ceiling", R["refuseStopPct"], 25.0)
    check("risk/cost model", (R["costRoundTrip"], R["costMaxShareOfOneR"]), (0.0035, 0.25))
    # the capacity layer sizes a position; it never publishes an entry / stop / target
    cap = B.ipo_capacity_rule(bars_of(mk_series([(100, 104, 99, 100)] * 4, turnover=200.0)),
                              100.0, 90.0, "mainboard", capital=1_000_000)
    check_true("risk/capacity rule publishes no entry/stop/target",
               not ({"entry", "stop", "target"} & set(cap)), detail=str(sorted(cap)))
    check("risk/capacity rule reads the cap from the rules", cap["liqCapPct"], R["liqCapPct"]["standard"])
    check("risk/capacity rule name", cap["name"], "IPO_CAPACITY_RULE")
    check("risk/capacity rule stays provisional", cap["status"], "provisional")
    # a locked upper-circuit tape is Unsafe whatever the pattern and the sizing say
    ident_rec = {"key": "NSE|LOCK|2026-09-01", "firstSeenAt": "2026-09-23T03:00:00",
                 "identityState": "verified"}
    row = {"s": "LOCK", "listed": "2026-09-01", "listedSessions": 4, "ipoOrigin": "mainboard",
           "ipoIdentityState": "verified", "issuePrice": 100.0, "listingDayClose": 105.0,
           "px": 121.55, "adr20": None, "circuit": "NONE", "hazards": [], "isT2T": False}
    series = mk_series(UCIRC, turnover=300.0)
    locked = B.ipo_radar_row(row, series, identity_rec=ident_rec, session_day=series["dates"][-1],
                             dates=series["dates"], universe_changes=None, new_arrival=False)
    check("risk/locked tape stage", locked["stage"], "Unsafe")
    check("risk/locked tape lamp", locked["lamp"], "red")
    check("risk/locked tape blocking reason", locked["blockingReason"], "executionCheck")
    check_in("risk/locked tape names the lock", "locked at the upper band", locked["whyNotReady"])
    check_true("risk/locked tape is never Ready", locked["stage"] != "Ready")
    # a circuit-ladder hazard is a ranking penalty and still never Ready
    jdates = [START + dt.timedelta(days=i) for i in range(5)]
    haz = B.ipo_radar_row(dict(row, hazards=["CIRCUIT_LADDER"]), mk_series(JCURVE, turnover=300.0),
                          identity_rec=ident_rec, session_day=jdates[-1], dates=jdates,
                          universe_changes=None, new_arrival=False)
    check_true("risk/circuit-ladder hazard is a penalty",
               "circuit-ladder hazard on the row" in haz["rankEvidence"]["penalties"],
               detail=str(haz["rankEvidence"]["penalties"]))
    check_true("risk/circuit-ladder row never Ready", haz["stage"] != "Ready", detail=haz["stage"])
    # a T2T tape is Unsafe too
    t2t = B.ipo_radar_row(dict(row, isT2T=True), mk_series(JCURVE, turnover=300.0),
                          identity_rec=ident_rec, session_day=jdates[-1], dates=jdates,
                          universe_changes=None, new_arrival=False)
    check("risk/T2T tape stage", t2t["stage"], "Unsafe")
    check("risk/T2T tape lamp", t2t["lamp"], "red")


def main() -> int:
    section_patterns()
    section_warmup()
    section_capacity()
    section_ranking()
    section_no_green()
    section_freshness()
    section_risk_continuity()
    section_contract_on_artifact()
    for f in FAILS:
        print(f"FAIL {f}")
    print(f"RECEIPT: {PASSES} passed, {len(FAILS)} failed")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
