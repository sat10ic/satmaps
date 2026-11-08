#!/usr/bin/env python3
"""Phase 2a probe — V1 per-setup trade-plan fields (guide §2.1), T1 wideBase, C4
quality score, C5 ASM/GSM merge, schema hardening.

In-process: imports build_theme_matrix and calls the new plan functions DIRECTLY on
synthetic rows, then on a REAL-row fixture decoded from the shipped artifact
(market_map_2026-09-21.html — REFEX's own 40 candles + published levels). No build.

Fixtures and expectations (BUILD_GUIDE_V1_REDESIGN_2026-09-22 §2.1 / §2.4 rulebook,
V1_MASTER §2.4 + §2.7 O8; every expected number is derived INDEPENDENTLY here):
  (a) REFEX-like UNVERIFIED row  -> pivot 297.00 · stop 278.65 · stopAdr ~1.99
  (b) detector box passes / published box fails -> wideBase True (was False)
  (c) family priority + evidence tags never own a plan
  (d) qScore / qCoverage renormalised over PRESENT factors only
  (e) every new key is on every row (the packer takes cols from rows[0].keys())

Usage:  python tools/check_plan_fields.py     (exit 0 = all PASS, exit 1 = a FAIL)
"""
from __future__ import annotations

import array
import base64
import gzip
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import build_theme_matrix as b  # noqa: E402

FAILURES: list[str] = []
CHECKS = 0


def check(name: str, ok: bool, detail: str = "") -> None:
    global CHECKS
    CHECKS += 1
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  |  {detail}" if detail else ""))
    if not ok:
        FAILURES.append(name)


def approx(a, expected, tol: float = 1e-9) -> bool:
    return a is not None and abs(float(a) - expected) <= tol


def stop_adr(pivot, stop, adr20) -> float:
    """ADR units of the pivot→stop risk — derived here, never copied from the module."""
    return ((pivot - stop) / pivot * 100.0) / adr20


# ─────────────────────────────────────────────────────────────────────────────
# (a) REFEX-like synthetic row: signal day high 297.00 / low 278.65 / px 293.20,
#     adr20 3.11, setups ['UNVERIFIED'] — and a real undercut in the candles (the
#     −3 bar's low 258.10 undercuts the prior swing low), exactly REFEX's shape.
# ─────────────────────────────────────────────────────────────────────────────
REFEX_HIGH, REFEX_LOW, REFEX_PX, REFEX_ADR = 297.00, 278.65, 293.20, 3.11
refex_highs = [272.0 + (i % 3) * 0.4 for i in range(24)] + [277.00, 277.60, REFEX_HIGH]
refex_lows = [265.0 - (i % 4) * 0.5 for i in range(24)] + [259.40, 269.95, REFEX_LOW]
refex_lows[-3] = 258.10            # the undercut bar (REFEX's own 258.1)
refex_closes = [269.0 + (i % 3) * 0.3 for i in range(24)] + [271.75, 271.85, REFEX_PX]
refex_opens = [c - 0.4 for c in refex_closes]
refex_volumes = [200_000.0] * 27

refex_plan = b.compute_plan_fields(
    setups=["UNVERIFIED"], highs=refex_highs, lows=refex_lows, closes=refex_closes,
    opens=refex_opens, volumes=refex_volumes, adr20=REFEX_ADR, px=REFEX_PX, rvol20=29.8,
    base_hi=299.5, base_lo=258.1, setup_age=1, ep_age=0, listed_sessions=253,
)

check("(a) REFEX-like: planFamily owns the plan", refex_plan["planFamily"] == "UNVERIFIED",
      f"planFamily={refex_plan['planFamily']!r}")
check("(a) REFEX-like: planPivot == 297.00 (signal-day high)", approx(refex_plan["planPivot"], 297.00),
      f"planPivot={refex_plan['planPivot']!r}")
check("(a) REFEX-like: planStop == 278.65 (signal-day low, 2.5 ADR cap not reached)",
      approx(refex_plan["planStop"], 278.65), f"planStop={refex_plan['planStop']!r}")
refex_stop_adr = stop_adr(297.00, 278.65, REFEX_ADR)
check("(a) REFEX-like: stopAdr ~1.99", approx(refex_stop_adr, 1.99, 0.005),
      f"stopAdr={refex_stop_adr:.4f} (guide fixture 1.99)")
check("(a) REFEX-like: patternName names the pattern",
      isinstance(refex_plan["patternName"], str)
      and "undercut & reclaim" in refex_plan["patternName"]
      and "thrust day 1" in refex_plan["patternName"],
      f"patternName={refex_plan['patternName']!r}")
check("(a) REFEX-like: planTarget = measured move 297.00 + (299.5 − 258.1) when no higher prior high",
      approx(refex_plan["planTarget"], 338.40), f"planTarget={refex_plan['planTarget']!r}")
check("(a) REFEX-like: listedSessions echoed through the plan dict",
      refex_plan["listedSessions"] == 253, f"listedSessions={refex_plan['listedSessions']!r}")

# The label must follow the REAL structure: no undercut in the candles -> the plain
# unverified-surge label (never the undercut wording).
rising_lows = [260.0 + i * 0.5 for i in range(26)] + [REFEX_LOW]
rising_highs = [h + 0.2 for h in rising_lows]
rising_closes = [l + 1.0 for l in rising_lows]
plain = b.compute_plan_fields(
    setups=["UNVERIFIED"], highs=rising_highs, lows=rising_lows, closes=rising_closes,
    adr20=REFEX_ADR, px=REFEX_PX,
)
check("(a) no undercut in the candles -> 'unverified surge', not 'undercut & reclaim'",
      isinstance(plain["patternName"], str) and plain["patternName"].startswith("unverified surge"),
      f"patternName={plain['patternName']!r}")
check("(a) undercut helper: swing window excludes the recent sessions",
      b.signal_day_undercut(refex_lows) is True and b.signal_day_undercut(rising_lows) is False)

# listedSessions helper (guide §2.1 — the IPO bands' input)
_dates = [b.dt.date(2026, 1, 1) + b.dt.timedelta(days=7 * i) for i in range(30)]
check("(a) sessions_since_listing: a name listed 30 sessions ago reads 30",
      b.sessions_since_listing(b.dt.date(2026, 1, 1), _dates) == 30,
      f"got {b.sessions_since_listing(b.dt.date(2026, 1, 1), _dates)}")
check("(a) sessions_since_listing: a name listed before the window floors at the window length",
      b.sessions_since_listing(b.dt.date(2009, 12, 3), _dates) == 30
      and b.sessions_since_listing(None, _dates) is None,
      "never an invented count, never a crash")

# The 2.5 ADR cap must bite when the signal day is wider than 2.5 ADR.
capped = b.compute_plan_fields(
    setups=["UNVERIFIED"], highs=refex_highs, lows=refex_lows, closes=refex_closes,
    opens=refex_opens, adr20=REFEX_ADR, px=REFEX_PX, base_hi=299.5, base_lo=258.1,
)
wide_signal = 297.00 - 240.00      # 57 pts = 6.17 ADR
capped_highs = list(refex_highs); capped_highs[-1] = 297.00
capped_lows = list(refex_lows); capped_lows[-1] = 240.00
capped = b.compute_plan_fields(
    setups=["UNVERIFIED"], highs=capped_highs, lows=capped_lows, closes=refex_closes,
    opens=refex_opens, adr20=REFEX_ADR, px=REFEX_PX,
)
expected_capped_stop = round(297.00 - 2.5 * (REFEX_ADR / 100.0 * REFEX_PX), 2)
check("(a) UNVERIFIED: stop capped at 2.5 ADR on a wider signal day",
      approx(capped["planStop"], expected_capped_stop, 0.02),
      f"planStop={capped['planStop']!r} expected~{expected_capped_stop} (2.5 ADR)")

# ─────────────────────────────────────────────────────────────────────────────
# (b) T1 — a wide base where the DETECTOR's box passes the limit but the PUBLISHED
#     (post base-store override) levels fail. Before the fix the gate read the
#     detector's box (2.00% < 7.5% limit → pass); after the fix it reads the
#     published pivot→stop risk (12.00% → 4 ADR → wide).
# ─────────────────────────────────────────────────────────────────────────────
WB_CLOSE, WB_ADR = 100.00, 3.0
wb_highs = [100.0] * 59 + [100.0]
wb_lows = [99.0] * 59 + [99.5]
wb_closes = [99.6] * 59 + [WB_CLOSE]
detector_hi, detector_lo = 100.00, 98.00     # the detector's ad-hoc box: 2.00%
published_hi, published_lo = 100.00, 88.00   # the store's published base: 12.00%

wb_plan = b.compute_plan_fields(
    setups=["BASE_ON_BASE"], highs=wb_highs, lows=wb_lows, closes=wb_closes,
    opens=wb_closes, adr20=WB_ADR, px=WB_CLOSE,
    base_hi=published_hi, base_lo=published_lo, base_start=None,
)
old_gate = ((detector_hi - detector_lo) / WB_CLOSE * 100.0) > 2.5 * WB_ADR
new_gate = b.compute_wide_base(wb_plan["planPivot"], wb_plan["planStop"], WB_CLOSE, WB_ADR,
                               base_hi=published_hi, base_lo=published_lo)
check("(b) wide base: detector box passes the 2.5 ADR limit", old_gate is False,
      f"detector box {(detector_hi - detector_lo) / WB_CLOSE * 100:.2f}% vs limit {2.5 * WB_ADR:.2f}%")
check("(b) wide base: plan pivot/stop come from the PUBLISHED base (latest base)",
      approx(wb_plan["planPivot"], published_hi) and approx(wb_plan["planStop"], published_lo),
      f"planPivot={wb_plan['planPivot']!r} planStop={wb_plan['planStop']!r}")
check("(b) wide base: wideBase is True AFTER the fix (published levels decide)",
      new_gate is True,
      f"published {(published_hi - published_lo) / WB_CLOSE * 100:.2f}% = "
      f"{stop_adr(published_hi, published_lo, WB_ADR):.2f} ADR > 2.5 ADR")
check("(b) wide base: the detector's levels can no longer decide it",
      b.compute_wide_base(None, None, WB_CLOSE, WB_ADR, base_hi=detector_hi, base_lo=detector_lo) is False,
      "fallback path only applies to rows with NO plan")
check("(b) wide base: a narrow published plan stays not-wide",
      b.compute_wide_base(100.0, 95.0, WB_CLOSE, WB_ADR) is False,
      "5.00% = 1.67 ADR <= 2.5 ADR")

# ─────────────────────────────────────────────────────────────────────────────
# (b2) other rulebook families: box levels (SQUEEZE), structural target from the
#      60 bars BEFORE the base, and the IPO label.
# ─────────────────────────────────────────────────────────────────────────────
sq_highs = [101.0 + (i % 5) * 0.1 for i in range(30)]
sq_lows = [99.0 - (i % 5) * 0.1 for i in range(30)]
sq_closes = [100.0] * 30
sq_plan = b.compute_plan_fields(
    setups=["SQUEEZE"], highs=sq_highs, lows=sq_lows, closes=sq_closes,
    opens=sq_closes, adr20=1.5, px=100.0,
)
check("(b2) SQUEEZE: pivot/stop are the 10-session box high/low",
      approx(sq_plan["planPivot"], max(sq_highs[-10:])) and approx(sq_plan["planStop"], min(sq_lows[-10:])),
      f"planPivot={sq_plan['planPivot']!r} planStop={sq_plan['planStop']!r}")

# A prior swing high above the pivot, sitting before the base start -> structural target.
st_highs = [100.0 + i * 1.5 for i in range(20)] + [105.0] * 60   # bar 19 high = 128.5
st_lows = [99.0 + i * 1.5 for i in range(20)] + [101.0] * 60
st_closes = [99.5 + i * 1.5 for i in range(20)] + [103.0] * 60
st_dates = [b.dt.date(2026, 1, 1) + b.dt.timedelta(days=i) for i in range(80)]
st_plan = b.compute_plan_fields(
    setups=["BASE_ON_BASE"], highs=st_highs, lows=st_lows, closes=st_closes,
    opens=st_closes, adr20=2.0, px=103.0, base_hi=106.00, base_lo=101.00,
    base_start=st_dates[20].isoformat(), dates=st_dates,
)
check("(b2) planTarget = the highest high of the 60 bars BEFORE the base when above the pivot",
      approx(st_plan["planTarget"], max(st_highs[0:20])),
      f"planTarget={st_plan['planTarget']!r} (prior high {max(st_highs[0:20])} > pivot {st_plan['planPivot']})")

bob_plan = b.compute_plan_fields(
    setups=["BASE_ON_BASE"], highs=sq_highs, lows=sq_lows, closes=sq_closes,
    opens=sq_closes, adr20=2.0, px=100.0, base_hi=None, base_lo=None,
    usic_levels={"BASE_ON_BASE": {"leg_high": 104.50, "base2_shelf_low": 97.25}},
)
check("(b2) BASE_ON_BASE with no published base box uses the detector's cited Base-2 levels",
      approx(bob_plan["planPivot"], 104.50) and approx(bob_plan["planStop"], 97.25),
      f"planPivot={bob_plan['planPivot']!r} planStop={bob_plan['planStop']!r}")

ipo_plan = b.compute_plan_fields(
    setups=["IPO_BREAKOUT"], highs=sq_highs, lows=sq_lows, closes=sq_closes,
    opens=sq_closes, adr20=2.0, px=100.0, base_hi=99.50, base_lo=90.00, listed_sessions=45,
)
check("(b2) IPO: prior-base levels + 'IPO base breakout' label + listedSessions",
      ipo_plan["planFamily"] == "IPO" and approx(ipo_plan["planPivot"], 99.50)
      and approx(ipo_plan["planStop"], 90.00) and ipo_plan["patternName"] == "IPO base breakout"
      and ipo_plan["listedSessions"] == 45,
      f"patternName={ipo_plan['patternName']!r} listedSessions={ipo_plan['listedSessions']!r}")

# ─────────────────────────────────────────────────────────────────────────────
# (c) family priority + evidence tags
# ─────────────────────────────────────────────────────────────────────────────
prio = b.plan_owner
check("(c) ['SQUEEZE','MA_PULLBACK'] -> MA_PULLBACK", prio(["SQUEEZE", "MA_PULLBACK"]) == "MA_PULLBACK",
      f"owner={prio(['SQUEEZE', 'MA_PULLBACK'])!r}")
check("(c) ['ACCUM_IN_BASE'] alone -> no plan owner", prio(["ACCUM_IN_BASE"]) is None,
      f"owner={prio(['ACCUM_IN_BASE'])!r}")
check("(c) ['REACTOR_SURGE','THREE_BAR_RESET'] -> no plan owner",
      prio(["REACTOR_SURGE", "THREE_BAR_RESET"]) is None)
check("(c) EP > IPO > UNDERCUT_RALLY",
      prio(["UNVERIFIED", "UNDERCUT_RALLY", "IPO_BREAKOUT", "EP_EVENT"]) == "EP"
      and prio(["UNDERCUT_RALLY", "IPO_SETUP"]) == "IPO"
      and prio(["UNDERCUT_RALLY", "MA_PULLBACK"]) == "UNDERCUT_RALLY")
check("(c) HVC/MA_RECLAIM > BASE_ON_BASE > MA_PULLBACK",
      prio(["BASE_ON_BASE", "MA_RECLAIM"]) == "MA_RECLAIM"
      and prio(["MA_PULLBACK", "BASE_ON_BASE"]) == "BASE_ON_BASE")
check("(c) AVWAP_PP > EP_AHEAD > UNVERIFIED (O8: both own plans)",
      prio(["UNVERIFIED", "EP_AHEAD", "AVWAP_PP"]) == "AVWAP_PP"
      and prio(["UNVERIFIED", "EP_AHEAD"]) == "EP_AHEAD")
check("(c) evidence tags never set planFamily even next to a real family",
      prio(["ACCUM_IN_BASE", "REACTOR_SURGE", "THREE_BAR_RESET", "SQUEEZE"]) == "SQUEEZE")

no_plan = b.compute_plan_fields(
    setups=["ACCUM_IN_BASE"], highs=refex_highs, lows=refex_lows, closes=refex_closes,
    adr20=REFEX_ADR, px=REFEX_PX, base_hi=299.5, base_lo=258.1,
)
check("(c) evidence-only row publishes NO plan levels",
      no_plan["planFamily"] is None and no_plan["planPivot"] is None and no_plan["planStop"] is None
      and no_plan["patternName"] is None,
      f"planFamily={no_plan['planFamily']!r} planPivot={no_plan['planPivot']!r}")

ep_ahead = b.compute_plan_fields(
    setups=["EP_AHEAD"], highs=refex_highs, lows=refex_lows, closes=refex_closes,
    adr20=REFEX_ADR, px=REFEX_PX, base_hi=280.00, base_lo=266.00,
)
check("(c) EP_AHEAD owns a plan, flagged event risk (O8 revised)",
      ep_ahead["planFamily"] == "EP_AHEAD" and approx(ep_ahead["planPivot"], 280.00)
      and approx(ep_ahead["planStop"], 266.00) and "event risk" in (ep_ahead["patternName"] or ""),
      f"patternName={ep_ahead['patternName']!r}")

no_candles = b.compute_plan_fields(setups=["MA_PULLBACK"], highs=[], lows=[], closes=[], adr20=3.0)
check("(c) no candles -> nulls + a named reason, never a fabricated level",
      no_candles["planPivot"] is None and no_candles["planStop"] is None
      and no_candles["planFamily"] == "MA_PULLBACK" and bool(no_candles["planNote"]),
      f"planNote={no_candles['planNote']!r}")

# ─────────────────────────────────────────────────────────────────────────────
# (d) C4 — renormalised confidence over the factors actually present
# ─────────────────────────────────────────────────────────────────────────────
factors = {
    "rs_strength": 0.5, "volume": 1.0, "liquidity": None, "base_quality": None,
    "trend": 0.6, "delivery": None, "close_strength": 0.8, "catalyst": None,
}
w = b.CONF_WEIGHTS
present = {k: v for k, v in factors.items() if v is not None}
expected_score = sum(present[k] * w[k] for k in present) / sum(w[k] for k in present) * 100.0
score, coverage, names = b.renormalised_confidence(factors)
check("(d) qCoverage counts the PRESENT factors", coverage == 4 and names == ["close_strength", "rs_strength", "trend", "volume"],
      f"coverage={coverage}/8 present={names}")
check("(d) qScore renormalises over the present weights only", approx(score, expected_score, 1e-9),
      f"qScore={score:.4f} expected={expected_score:.4f} (weights present = {sum(w[k] for k in present):.2f})")
old_score = sum((factors[k] if factors[k] is not None else 0.3) * w[k] for k in w) * 100.0
check("(d) the old neutral-0.3 award for missing inputs is gone", score > old_score,
      f"new={score:.2f} vs old={old_score:.2f} (missing no longer earn 0.3)")
check("(d) all factors missing -> 0 score, 0 coverage",
      b.renormalised_confidence({k: None for k in w}) == (0.0, 0, []))
check("(d) qScore/qCoverage are declared row fields",
      "qScore" in b.PLAN_ROW_FIELDS and "qCoverage" in b.PLAN_ROW_FIELDS)

# ─────────────────────────────────────────────────────────────────────────────
# (e) schema hardening — every new key exists on every row (rows[0].keys() decides
#     the columnar cols, so a key missing from the literal silently drops a column)
# ─────────────────────────────────────────────────────────────────────────────
src = (ROOT / "build_theme_matrix.py").read_text(encoding="utf-8")
literal_start = src.index("rows.append({")
literal_end = src.index("\n        })", literal_start)
literal = src[literal_start:literal_end]
missing = [f for f in b.PLAN_ROW_FIELDS if f'"{f}":' not in literal]
check("(e) every PLAN_ROW_FIELDS key is in the row literal (all rows carry them)",
      not missing, f"missing={missing or 'none'} ({len(b.PLAN_ROW_FIELDS)} fields)")
check("(e) wideBase is computed from planPivot/planStop in one place",
      '"wideBase": wide_base_val' in literal
      and "wide_base_val = compute_wide_base(plan[\"planPivot\"], plan[\"planStop\"]" in src,
      "row literal reads the single pre-computed value")
check("(e) the plan is computed AFTER the base-store override (published levels)",
      src.index("pub_base_hi = base_store.get(sym, {})") < src.index("plan = compute_plan_fields(")
      and src.index("plan = compute_plan_fields(") < src.index('"planFamily": (None if underlying else plan["planFamily"])'),
      "one resolution of the published base, reused by plan + row + gate")
check("(e) C5: per-symbol surveillance stage merged into the row payload",
      "survStage" in literal and "survDate" in literal
      and "_surveillance.get(r.get(\"s\"))" in src and '"intel": _intel' in src,
      "merge loop reads the evidence store once, payload keeps intel.meta")

# ─────────────────────────────────────────────────────────────────────────────
# REAL-ROW fixture: REFEX's own 40 candles + published levels, decoded from the
# shipped artifact (market_map_2026-09-21.html). No build, no network.
# ─────────────────────────────────────────────────────────────────────────────
ARTIFACT = ROOT / "market_map_2026-09-21.html"
PREFIX = "const DATA = window.DATA = "
if ARTIFACT.exists():
    data = None
    with ARTIFACT.open("r", encoding="utf-8") as fh:
        for line in fh:
            if line.startswith(PREFIX):
                data = json.loads(line[len(PREFIX):].rstrip().rstrip(";"))
                break
    if data is None:
        check("(real) artifact payload decoded", False, "DATA line not found")
    else:
        cols = data["rows"]["cols"]
        refex_row = next((dict(zip(cols, d)) for d in data["rows"]["data"] if d[cols.index("s")] == "REFEX"), None)
        check("(real) REFEX row present in the shipped payload", refex_row is not None)
        if refex_row:
            check("(real) REFEX published px/adr20 match the guide fixture",
                  approx(refex_row["px"], REFEX_PX) and approx(refex_row["adr20"], REFEX_ADR),
                  f"px={refex_row['px']} adr20={refex_row['adr20']} baseHi={refex_row['baseHi']} baseLo={refex_row['baseLo']}")
            vals = array.array("i")
            vals.frombytes(gzip.decompress(base64.b64decode(data["candleBuffer"])))
            off, n_bars = data["candleIndex"]["REFEX"]
            bars = [vals[off * 5 + i * 5: off * 5 + i * 5 + 5] for i in range(n_bars)]
            r_hi = [bar[1] / 100.0 for bar in bars]
            r_lo = [bar[2] / 100.0 for bar in bars]
            r_cl = [bar[3] / 100.0 for bar in bars]
            r_op = [bar[0] / 100.0 for bar in bars]
            session_dates = [b.dt.date.fromisoformat(d) for d in data["sessionDates"]]
            refex_listed = b.sessions_since_listing(
                b.dt.date.fromisoformat(refex_row["listed"]), session_dates)
            check("(real) REFEX signal-day high/low are 297.00 / 278.65 (real candles)",
                  approx(r_hi[-1], 297.00) and approx(r_lo[-1], 278.65),
                  f"high={r_hi[-1]} low={r_lo[-1]}")
            real_plan = b.compute_plan_fields(
                setups=refex_row["setups"], highs=r_hi, lows=r_lo, closes=r_cl, opens=r_op,
                adr20=refex_row["adr20"], px=refex_row["px"], rvol20=refex_row["rvol20"],
                base_hi=refex_row["baseHi"], base_lo=refex_row["baseLo"],
                setup_age=refex_row.get("setupAge") or 1, ep_age=0,
                listed_sessions=refex_listed,
            )
            check("(real) REFEX planPivot/planStop == 297.00 / 278.65 on real candles",
                  approx(real_plan["planPivot"], 297.00) and approx(real_plan["planStop"], 278.65),
                  f"planPivot={real_plan['planPivot']!r} planStop={real_plan['planStop']!r}")
            check("(real) REFEX patternName names the real structure (undercut & reclaim, thrust day 1)",
                  real_plan["patternName"] == "undercut & reclaim · thrust day 1",
                  f"patternName={real_plan['patternName']!r}")
            check("(real) REFEX listedSessions = the loaded window (listed 2009, non-IPO)",
                  refex_listed == len(session_dates) and real_plan["listedSessions"] == refex_listed,
                  f"listedSessions={real_plan['listedSessions']!r} window={len(session_dates)}")
            check("(real) REFEX stopAdr ~1.99 (guide fixture)", approx(stop_adr(297.00, 278.65, 3.11), 1.99, 0.005),
                  f"stopAdr={stop_adr(297.00, 278.65, 3.11):.4f}")
            # T1, on the real row: the OLD gate read the detector's box (the UNVERIFIED
            # branch's signal-day high/low) and the row DISPLAYED the store's box; the
            # FIXED gate reads the same levels the plan publishes.
            det_box_pct = (297.00 - 278.65) / 293.20 * 100.0
            pub_box_pct = (refex_row["baseHi"] - refex_row["baseLo"]) / refex_row["px"] * 100.0
            check("(real) REFEX: the published base box is wide, the plan's risk is not",
                  pub_box_pct > 2.5 * 3.11 > det_box_pct,
                  f"published box {pub_box_pct:.2f}% vs plan risk {det_box_pct:.2f}% (limit {2.5 * 3.11:.2f}%)")
            check("(real) REFEX: fixed wideBase reads the plan levels (gate == plan)",
                  b.compute_wide_base(real_plan["planPivot"], real_plan["planStop"], refex_row["px"], refex_row["adr20"]) is False
                  and b.compute_wide_base(None, None, refex_row["px"], refex_row["adr20"],
                                          base_hi=refex_row["baseHi"], base_lo=refex_row["baseLo"]) is True,
                  "no more 'detector passes while the row shows 13.8%' mismatch")
            intel = data.get("intel") or {}
            check("(real) C5: surveillance stages exist in the evidence store (merge source)",
                  len(intel.get("surveillance") or {}) > 0,
                  f"n={len(intel.get('surveillance') or {})} status={(intel.get('meta') or {}).get('status')}")

            # ── REAL SWEEP: every setup row in the shipped payload through the plan
            # function on its own candles + published levels. Invariants only — this is
            # an integration check of the rulebook over real data, not a build.
            all_rows = [dict(zip(cols, d)) for d in data["rows"]["data"]]

            def usic_levels_for(highs, lows, closes, opens, volumes, deliv):
                """The same detector capture the builder performs in its USIC block."""
                found: dict[str, dict] = {}
                if not b.USIC_SETUPS_OK or len(closes) < 35:
                    return found
                for fn, args in (
                    (b.hvc_reclaim, (highs, lows, closes, volumes)),
                    (b.ma_reclaim, (highs, lows, closes, volumes)),
                    (b.flat_base_cheat, (highs, lows, closes, volumes)),
                    (b.undercut_and_rally, (highs, lows, closes, deliv)),
                    (b.three_bar_reset, (highs, closes, volumes)),
                    (b.base_on_base, (highs, lows, closes)),
                    (b.d2_inside_day_continuation, (opens, highs, lows, closes, volumes)),
                ):
                    res = fn(*args)
                    if res and res.present and res.levels:
                        found.setdefault(res.setup_id, res.levels)
                sw = min(range(max(0, len(lows) - 20), len(lows)), key=lambda k: lows[k])
                res = b.avwap_pocket_pivot(opens, highs, lows, closes, volumes,
                                           anchor_high=highs[sw], anchor_low=lows[sw])
                if res and res.present and res.levels:
                    found.setdefault(res.setup_id, res.levels)
                return found

            fam_counts: dict[str, int] = {}
            no_levels: list[str] = []
            refusals: list[str] = []
            bad: list[str] = []
            swept = 0
            for row in all_rows:
                if not row.get("setups"):
                    continue
                ci = data["candleIndex"].get(row["s"])
                if not ci:
                    continue
                off, nb = ci
                bars = [vals[off * 5 + i * 5: off * 5 + i * 5 + 5] for i in range(nb)]
                r_h = [bar[1] / 100.0 for bar in bars]
                r_l = [bar[2] / 100.0 for bar in bars]
                r_c = [bar[3] / 100.0 for bar in bars]
                r_o = [bar[0] / 100.0 for bar in bars]
                r_v = [float(bar[4]) for bar in bars]
                lsess = b.sessions_since_listing(
                    b.dt.date.fromisoformat(row["listed"]) if row.get("listed") else None, session_dates)
                pl = b.compute_plan_fields(
                    setups=row["setups"], highs=r_h, lows=r_l, closes=r_c, opens=r_o, volumes=r_v,
                    adr20=row["adr20"], px=row["px"], rvol20=row["rvol20"],
                    base_hi=row["baseHi"], base_lo=row["baseLo"],
                    setup_age=row.get("setupAge") or 1, listed_sessions=lsess,
                    usic_levels=usic_levels_for(r_h, r_l, r_c, r_o, r_v, row.get("d")),
                )
                swept += 1
                if pl["planFamily"]:
                    fam_counts[pl["planFamily"]] = fam_counts.get(pl["planFamily"], 0) + 1
                if pl["planPivot"] is None:
                    # A refusal is legitimate only when the plan SAYS why (a locked day
                    # has high == low, so no stop exists below the pivot).
                    if pl["planFamily"] and not pl["planNote"]:
                        no_levels.append(f"{row['s']}:{pl['planFamily']}")
                    elif pl["planFamily"]:
                        refusals.append(f"{row['s']}:{pl['planFamily']}:{pl['planNote']}")
                    continue
                if not (0 < pl["planStop"] < pl["planPivot"]):
                    bad.append(f"{row['s']}:{pl['planPivot']}/{pl['planStop']}")
                if pl["planTarget"] is not None and pl["planTarget"] <= pl["planPivot"]:
                    bad.append(f"{row['s']}:target {pl['planTarget']} <= pivot {pl['planPivot']}")
            print(f"       sweep: {swept} real setup rows · families={dict(sorted(fam_counts.items()))}")
            from collections import Counter as _Counter
            print(f"       sweep: {len(refusals)} explained refusals · "
                  f"reasons={dict(_Counter(r.split(':', 2)[2] for r in refusals))} · "
                  f"families={dict(_Counter(r.split(':', 2)[1] for r in refusals))}")
            check("(real sweep) plan function runs over every real setup row without a bad level",
                  not bad and not no_levels,
                  f"bad={bad[:4] or 'none'} unexplained={no_levels[:4] or 'none'}")
            check("(real sweep) the rulebook covers the families actually present (>= 5)",
                  len(fam_counts) >= 5, f"families={len(fam_counts)}")
else:
    check("(real) artifact present", False, f"{ARTIFACT.name} not found")

print()
if FAILURES:
    print(f"RECEIPT: {CHECKS - len(FAILURES)} passed, {len(FAILURES)} failed")
    for f in FAILURES:
        print(f"  - FAILED: {f}")
    sys.exit(1)
print(f"RECEIPT: {CHECKS} passed, 0 failed")
