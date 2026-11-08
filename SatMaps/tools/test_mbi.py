#!/usr/bin/env python
"""RED-first fixtures for the MBI market-health engine (Desk V2 §4.1–4.2, handoff Step 2).

ONE synthetic session per rule, so every colour boundary is proven against a known
answer rather than against whatever the corpus happens to contain.

The six columns and their thresholds (Desk V2 §4.1):
    ratio10  = above10/below10 x 100    > 75 green · 50-75 white · < 50 red
    ratio20  = above20/below20 x 100    > 75 green · 50-75 white · < 50 red
    ratio50  = above50/below50 x 100    >= 85 green · 60-85 white · < 60 red
    ratio200 = above200/below200 x 100  >= 85 green · 60-85 white · < 60 red
    NH/NL    newHighs52w vs newLows52w NH >= 2xNL green · between white · NL > NH red
    r45      = up45/down45 x 100        200-400 white · > 400 ORANGE (counts +1) · < 50 red
Score +1 / 0 / -1 per column. Sum >= +3 GREEN, <= -3 RED, else carry the previous
colour and mark carried. warning = >= 3 columns red.

The thresholds are an Assumption (Desk V2 §4.1 fill-ins) and live in one constants
block, MBI_THRESHOLDS, so they are changeable in one place.

Run: "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/test_mbi.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from build_theme_matrix import mbi_columns, mbi_day, MBI_THRESHOLDS  # noqa: E402

FAILED = []


def check(name, cond, detail=""):
    if cond:
        print(f"  PASS  {name}")
    else:
        FAILED.append(name)
        print(f"  FAIL  {name}   {detail}")


def session(**kw):
    """One synthetic session. Only the eight counts + the two extremes are read."""
    s = {k: 0 for k in ("above10", "below10", "above20", "below20",
                        "above50", "below50", "above200", "below200")}
    s.update({"up45": 0, "down45": 0, "newHighs52w": 0, "newLows52w": 0})
    s.update(kw)
    return s


print("# test_mbi — the six columns, the score, the day colour")

# ── one all-GREEN session: every column +1, sum +6 ────────────────────────
# r45 must be in the 200-400 WHITE band to be +1, which is impossible - the
# 200-400 band scores 0. So an all-+1 six is not reachable: r45's ONLY +1 state is
# ORANGE (> 400). The fixture therefore uses ORANGE for r45 and says so.
g = session(above10=80, below10=10, above20=80, below20=10, above50=80, below50=10,
           above200=80, below200=10, up45=45, down45=10, newHighs52w=40, newLows52w=5)
cg = mbi_columns(g)
# Only the SIX score keys are scores. mbi_columns also returns the *Value, *Colour and
# *Reason companions, so `all(v == 1 for v in cols.values())` and `sum(cols.values())`
# both walk strings and floats. The first version of this test did exactly that and
# failed on `float + str` - measured 2026-09-26. The scores are read explicitly.
SIX = ("r10", "r20", "r50", "r200", "nhnl", "r45")


def six(d):
    return {k: d.get(k, 0) for k in SIX}


check("all-green: every column scores +1", all(v == 1 for v in six(cg).values()), str(six(cg)))
check("all-green: sum is +6", sum(six(cg).values()) == 6, str(sum(six(cg).values())))
dg = mbi_day(g, prev_colour=None, prev_score=0)
check("all-green: dayColour GREEN", dg["dayColour"] == "GREEN", dg["dayColour"])
check("all-green: no warning", dg["warning"] is False, str(dg.get("warning")))

# ── one all-RED session: every column -1, sum -6 ─────────────────────────
r = session(above10=10, below10=80, above20=10, below20=80, above50=10, below50=80,
           above200=10, below200=80, up45=5, down45=40, newHighs52w=2, newLows52w=30)
cr = mbi_columns(r)
check("all-red: every column scores -1", all(v == -1 for v in six(cr).values()), str(six(cr)))
dr = mbi_day(r, prev_colour=None, prev_score=0)
check("all-red: dayColour RED", dr["dayColour"] == "RED", dr["dayColour"])
check("all-red: warning (>= 3 red columns)", dr["warning"] is True, str(dr.get("warning")))

# ── a WHITE session: score 0, and the colour CARRIES the previous day ─────
# Every ratio must land in its WHITE band, so above/below is 60/100 (60 is inside
# 50-75 for r10/r20 and 60-85 for r50/r200) and NH == NL. r45 = 100 is inside the
# 50-200 white band. An earlier fixture used 50/50, which is 100 and therefore
# GREEN - measured 2026-09-26, the fixture was wrong, not the engine.
w = session(above10=60, below10=100, above20=60, below20=100, above50=60, below50=100,
           above200=60, below200=100, up45=20, down45=20, newHighs52w=10, newLows52w=10)
dw = mbi_day(w, prev_colour="GREEN", prev_score=6)
check("white: score 0", dw["score"] == 0, str(dw["score"]))
check("white: colour CARRIES the previous day", dw["dayColour"] == "GREEN", dw["dayColour"])
check("white: carried is flagged true", dw["carried"] is True, str(dw.get("carried")))
dw2 = mbi_day(w, prev_colour=None, prev_score=0)
check("white with no previous day falls back to WHITE", dw2["dayColour"] == "WHITE", dw2["dayColour"])

# ── a warning day with EXACTLY three red columns ─────────────────────────
# 3 red (score -3) would be RED by the sum rule; the warning must also be True.
warn = session(above10=10, below10=80, above20=10, below20=80, above50=50, below50=50,
               above200=50, below200=50, up45=20, down45=20, newHighs52w=10, newLows52w=10)
dwn = mbi_columns(warn)
red_cols = [k for k in SIX if dwn.get(k) == -1]
check("warning fixture: exactly two red columns", len(red_cols) == 2, str(red_cols))
# now make exactly three
warn3 = session(above10=10, below10=80, above20=10, below20=80, above50=10, below50=80,
                above200=60, below200=100, up45=20, down45=20, newHighs52w=10, newLows52w=10)
dwn3 = mbi_columns(warn3)
check("warning fixture: exactly three red columns", sum(1 for k in SIX if dwn3.get(k) == -1) == 3, str(dwn3))
d3 = mbi_day(warn3, prev_colour=None, prev_score=0)
check("warning fixture: warning True at three red", d3["warning"] is True, str(d3.get("warning")))
check("warning fixture: score -3 -> RED", d3["dayColour"] == "RED", f"{d3['dayColour']} score={d3['score']}")

# ── r45 = 450 -> ORANGE, and ORANGE COUNTS +1 ────────────────────────────
o = session(above10=50, below10=50, above20=50, below20=50, above50=50, below50=50,
            above200=50, below200=50, up45=90, down45=20, newHighs52w=10, newLows52w=10)
co = mbi_columns(o)
check("r45=450: the r45 column reports ORANGE", co.get("r45Colour") == "ORANGE", str(co))
check("r45=450: ORANGE counts +1", co.get("r45") == 1, str(co.get("r45")))
check("r45=450: the ratio itself is computed", abs(float(co.get("r45Value", 0)) - 450.0) < 0.01, str(co.get("r45Value")))
check("r45=450 is above the 400 ORANGE bound",
      o["up45"] / o["down45"] * 100.0 > MBI_THRESHOLDS["r45_orange_above"], str(MBI_THRESHOLDS))

# ── NL > NH -> red, and NH >= 2x NL -> green ─────────────────────────────
nl_gt = session(above10=50, below10=50, above20=50, below20=50, above50=50, below50=50,
                above200=50, below200=50, up45=20, down45=20, newHighs52w=2, newLows52w=30)
check("NL > NH scores -1", mbi_columns(nl_gt)["nhnl"] == -1, str(mbi_columns(nl_gt)["nhnl"]))
nh_2x = session(above10=50, below10=50, above20=50, below20=50, above50=50, below50=50,
                above200=50, below200=50, up45=20, down45=20, newHighs52w=40, newLows52w=20)
check("NH exactly 2x NL scores +1 (>= is inclusive)", mbi_columns(nh_2x)["nhnl"] == 1, str(mbi_columns(nh_2x)["nhnl"]))

# ── owner-gate defect 3 (2026-09-27): nhnlValue was never populated in the
# GREEN/RED/WHITE branches (only the "no lows" branch set it, to None), so the
# UI cell read "—" on every session regardless of colour — confirmed against
# the audit screenshot (03_breadth.png): 2026-09-25 painted RED with "—" while
# the separate NH−NL panel showed NH 95 / NL 83 for the same date. NH=95,
# NL=83: NH < 2xNL (95 < 166) and NL is NOT > NH (83 < 95) -> neither green nor
# red condition fires -> WHITE, score 0.
nh95_nl83 = session(above10=50, below10=50, above20=50, below20=50, above50=50, below50=50,
                     above200=50, below200=50, up45=20, down45=20, newHighs52w=95, newLows52w=83)
c95 = mbi_columns(nh95_nl83)
check("NH 95 / NL 83: neither green nor red bound -> WHITE", c95.get("nhnlColour") == "WHITE", str(c95))
check("NH 95 / NL 83: scores 0", c95.get("nhnl") == 0, str(c95.get("nhnl")))
check("NH 95 / NL 83: nhnlValue is populated, never None/missing (the actual bug)",
      c95.get("nhnlValue") == 95 - 83, str(c95.get("nhnlValue")))
check("NH 95 / NL 83: the raw counts are carried for the UI's '95 / 83' cell",
      c95.get("nhnlNh") == 95 and c95.get("nhnlNl") == 83, str((c95.get("nhnlNh"), c95.get("nhnlNl"))))
# every colour branch now carries a value (the bug was WHITE/GREEN/RED all
# silently dropping it) — pin GREEN and RED too, not just WHITE.
check("NL > NH: nhnlValue also populated (not just WHITE)", mbi_columns(nl_gt).get("nhnlValue") == 2 - 30, str(mbi_columns(nl_gt).get("nhnlValue")))
check("NH >= 2xNL: nhnlValue also populated (not just WHITE)", mbi_columns(nh_2x).get("nhnlValue") == 40 - 20, str(mbi_columns(nh_2x).get("nhnlValue")))

# ── a ZERO DENOMINATOR -> the column is null WITH a reason, scored 0 ──────
z = session(above10=0, below10=0, above20=50, below20=50, above50=50, below50=50,
            above200=50, below200=50, up45=20, down45=20, newHighs52w=10, newLows52w=10)
cz = mbi_columns(z)
check("zero denominator: the column is null, not zero", cz.get("r10") == 0 and cz.get("r10Value") is None, str(cz))
check("zero denominator: the reason is stated", "no stocks below" in (cz.get("r10Reason") or ""), str(cz.get("r10Reason")))
check("zero denominator: the day still scores and colours",
      mbi_day(z, prev_colour=None, prev_score=0)["dayColour"] in ("GREEN", "WHITE", "RED"),
      str(mbi_day(z, prev_colour=None, prev_score=0)))

# ── threshold boundaries: exactly ON the bound takes the stated side ──────
b1 = session(above10=75, below10=100, above20=76, below20=100, above50=85, below50=100,
            above200=86, below200=100, up45=40, down45=20, newHighs52w=30, newLows52w=10)
check("ratio10 exactly 75 is WHITE (the green bound is > 75, not >=)",
      mbi_columns(b1)["r10Colour"] == "WHITE", str(mbi_columns(b1)))
b2 = session(above10=50, below10=50, above20=50, below20=50, above50=60, below50=100,
            above200=60, below200=100, up45=40, down45=20, newHighs52w=30, newLows52w=10)
check("ratio50 exactly 60 is WHITE (the green bound is >= 85, the red is < 60)",
      mbi_columns(b2)["r50Colour"] == "WHITE", str(mbi_columns(b2)))
b3 = session(above10=50, below10=100, above20=50, below20=100, above50=50, below50=100,
            above200=50, below200=100, up45=40, down45=20, newHighs52w=30, newLows52w=10)
check("r45 exactly 200 is WHITE (the red bound is < 50, the white band starts at 200)",
      mbi_columns(b3)["r45Colour"] == "WHITE", str(mbi_columns(b3)))

# ── a flip is recorded when the day colour changes ───────────────────────
prev = {"dayColour": "GREEN", "score": 6}
flip = mbi_day(r, prev_colour=prev["dayColour"], prev_score=prev["score"])
check("a GREEN -> RED day is recorded as a flip", flip.get("flip") is True, str(flip.get("flip")))
noflip = mbi_day(g, prev_colour="GREEN", prev_score=6)
check("a GREEN -> GREEN day is not a flip", noflip.get("flip") in (False, None), str(noflip.get("flip")))

print(f"RECEIPT: {len(FAILED)} failed of 30 assertions")
if FAILED:
    print("FAILED: " + ", ".join(FAILED))
    sys.exit(1)
print("test_mbi: PASS")
