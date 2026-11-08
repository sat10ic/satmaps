#!/usr/bin/env python
"""scratch: prove the build_ep_event() sym_dates mapping (the gap-symbol fix) with
the builder's own function on a synthetic gapped series — the payload has no full
series to re-derive from, so this is the in-process proof (the real-row proof is
the probe's 1383/1383 window parity + the next build's stamp check)."""
from __future__ import annotations

import datetime as dt
import importlib.util
import sys
from pathlib import Path

REPO = Path(r"C:\Users\satta\Downloads\koreanguy\SatMaps")
spec = importlib.util.spec_from_file_location("fz_builder", REPO / "build_theme_matrix.py")
btm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(btm)

CHECKS = 0
FAILS = []


def check(name, ok, detail=""):
    global CHECKS
    CHECKS += 1
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  |  {detail}" if detail else ""))
    if not ok:
        FAILS.append(name)


# ── the calendar: 70 sessions, 2026-06-01 .. 2026-09-04 (weekdays) ──────────
d = dt.date(2026, 6, 1)
cal = []
while len(cal) < 70:
    if d.weekday() < 5:
        cal.append(d)
    d += dt.timedelta(days=1)

# ── the name: traded 60 of those 70 sessions (a 10-session halt early on) ───
halted = set(cal[20:30])                       # it did not trade 2026-06-29 .. 07-10
sym_dates = [x for x in cal if x not in halted]
assert len(sym_dates) == 60

# bars: a flat 100 base, then a filing on the LAST halted session's next traded bar.
# The filing day sits INSIDE the halt (2026-07-03), so the reaction bar is the first
# traded session after it (2026-07-13), NOT the calendar's next session (07-06).
filing_day = dt.date(2026, 7, 3)
react = sym_dates[[i for i, x in enumerate(sym_dates) if x >= filing_day][0]]
assert react == dt.date(2026, 7, 13), react

highs = [100.0] * 60
lows = [99.0] * 60
closes = [99.5] * 60
vols = [1000.0] * 60
ri = sym_dates.index(react)
# the reaction bar: a 105 high / 97 low day on 5x volume; the bars after it stay below 105
highs[ri] = 105.0
lows[ri] = 97.0
closes[ri] = 104.0
vols[ri] = 5000.0
highs[ri + 1] = 108.0                          # the post-EP base high
# a close BELOW the earnings-day low on a LATER bar (edLowHeld must be false)
closes[ri + 3] = 96.0

feed_rows = [{"symbol": "GAPTEST", "filing_day": "2026-07-03", "_filing_day": filing_day,
              "quality": "Great", "verdict": None, "eps_yoy": 40, "revenue_yoy": 20,
              "post_earnings_gap_pct": 5.0, "post_earnings_first_day_pct": 6.0,
              "ed_high": None, "ed_low": None, "attachment_url": "u", "event_ts": 1}]

curr = len(cal) - 1                            # the calendar's last session
ev = btm.build_ep_event(feed_rows, cal, curr, highs, lows, closes, vols, sym_dates=sym_dates)
check("sym_dates: the reaction bar is the name's first traded session after the filing",
      ev is not None and ev["filingSession"] == "2026-07-13",
      f"filingSession {ev and ev['filingSession']} (the calendar's next session would be 2026-07-06)")
check("sym_dates: sessionsSince counts NSE sessions (the calendar distance)",
      ev is not None and ev["sessionsSince"] == curr - cal.index(react),
      f"sessionsSince {ev and ev['sessionsSince']} vs calendar {curr - cal.index(react)}")
check("sym_dates: edHigh/edLow fall back to the REACTION bar's own high/low",
      ev is not None and ev["edHigh"] == 105.0 and ev["edLow"] == 97.0,
      f"edHigh {ev and ev['edHigh']} edLow {ev and ev['edLow']}")
check("sym_dates: edLowHeld is recomputed (a close under the low makes it false)",
      ev is not None and ev["edLowHeld"] is False, f"edLowHeld {ev and ev['edLowHeld']}")
check("sym_dates: postBaseHigh is the max high AFTER the reaction bar",
      ev is not None and ev["postBaseHigh"] == 108.0, f"postBaseHigh {ev and ev['postBaseHigh']}")
check("sym_dates: reactionRvol = 5000 / mean(1000 x 20) = 5.0",
      ev is not None and ev["reactionRvol"] == 5.0, f"reactionRvol {ev and ev['reactionRvol']}")

# the OLD mapping (no sym_dates) reads the CALENDAR index into the name's series —
# a shifted bar, which is the bug the fix removes.
old = btm.build_ep_event(feed_rows, cal, curr, highs, lows, closes, vols)
check("no sym_dates: the calendar mapping reads a DIFFERENT (shifted) bar — the pre-fix behaviour",
      old is not None and old["edHigh"] == 100.0 and old["edLow"] == 99.0
      and old["reactionRvol"] != ev["reactionRvol"] and old["edLowHeld"] is True,
      f"filingSession {old and old['filingSession']} edHigh {old and old['edHigh']} "
      f"edLow {old and old['edLow']} reactionRvol {old and old['reactionRvol']} edLowHeld {old and old['edLowHeld']} "
      f"(the fix reads 2026-07-13 / 105.0 / 97.0 / 5.0 / false on the name's own reaction bar)")

# ── the pick rule: two filings, the most recent wins ────────────────────────
feed2 = feed_rows + [{"symbol": "GAPTEST", "filing_day": "2026-08-03", "_filing_day": dt.date(2026, 8, 3),
                      "quality": "Good", "verdict": None, "eps_yoy": 10, "revenue_yoy": 10,
                      "post_earnings_gap_pct": 1.0, "post_earnings_first_day_pct": 1.0,
                      "ed_high": None, "ed_low": None, "attachment_url": "u2", "event_ts": 2}]
ev2 = btm.build_ep_event(feed2, cal, curr, highs, lows, closes, vols, sym_dates=sym_dates)
check("pick: the MOST RECENT filing at or before tonight wins",
      ev2 is not None and ev2["filingSession"] == "2026-08-03" and ev2["quality"] == "Good",
      f"filingSession {ev2 and ev2['filingSession']} quality {ev2 and ev2['quality']}")

print(f"\nRECEIPT: {CHECKS - len(FAILS)} passed, {len(FAILS)} failed")
sys.exit(1 if FAILS else 0)
