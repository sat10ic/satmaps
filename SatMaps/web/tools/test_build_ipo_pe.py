"""PE_IPO: Chhirag IPO base taxonomy in build_ipo.py (classify_ipo_base, breakout_permitted, lock_ins, legacy cascade).

Fixtures are synthetic bars built to the manual's class ranges (CK-243..CK-255). The field-manual worked examples WE-01..WE-21
(chhirag_rules.md, "Field-manual extension: worked examples") are NOT used as base fixtures: none of them states an IPO base depth
or duration, so none can be built into a base with a checkable class.
"""
import datetime as dt

import pytest

import build_ipo as B

TOP = 10  # index of the base high; keeps the timing classes (top in the first 7 sessions) out of the depth fixtures


def base_bars(depth, since, tail_tight=False, top=100.0):
    """Listing with a high at TOP, a fall to depth% below it, then `since` sessions after the high. Lowest low at TOP + since//2."""
    n = TOP + since + 1
    low = top * (1 - depth / 100.0)
    m = max(1, since // 2)
    o, h, l, c, v = [], [], [], [], []
    for i in range(n):
        if i < TOP:
            cl, hi, lo, vol = 99.5, 99.5, 99.0, 1000.0
        elif i == TOP:
            cl, hi, lo, vol = 99.5, top, 99.0, 1000.0
        else:
            j = i - TOP
            frac = min(j, m) / m
            cl = 99.5 - (99.5 - (low + 0.5)) * frac
            hi, lo, vol = min(cl + 0.5, 99.5), cl - 0.5, 1000.0
            if j == m:
                lo = low
        if tail_tight and i >= n - 5:
            hi, lo, vol = cl + 0.25, cl - 0.25, 600.0
            cl = hi - 0.05
        o.append(cl); h.append(hi); l.append(lo); c.append(cl); v.append(vol)
    return dict(o=o, h=h, l=l, c=c, v=v)


def bars_for_eval(bars, breakout=False):
    """Adds the fields evaluate() reads. breakout=True puts a high-volume close above the base on the last bar."""
    n = len(bars["c"])
    b = {k: list(bars[k]) for k in ("o", "h", "l", "c", "v")}
    if breakout:
        b["h"][-1] = 101.0; b["c"][-1] = 100.5; b["o"][-1] = 99.8; b["v"][-1] = 3000.0; b["l"][-1] = 99.7
    b["d"] = [(dt.date(2026, 1, 1) + dt.timedelta(days=i)).isoformat() for i in range(n)]
    b["t"] = [2.0] * n   # Rs crore per session, above the Rs 1 Cr gate
    return b


# 21 fixtures from the manual's class ranges: (id, depth %, sessions since the high, expected class or None, source)
FIXTURES = [
    ("shallow edge 20.0", 20.0, 10, "SHALLOW_NARROW", "CK-249 shallow about 15-20"),
    ("gap 20.5 is deep", 20.5, 10, "DEEP_NARROW", "CK-249 gap 20-30 assigned DEEP (doc band PROVISIONAL)"),
    ("deep 25 narrow", 25.0, 12, "DEEP_NARROW", "CK-249 / CK-253"),
    ("deep 30 narrow", 30.0, 15, "DEEP_NARROW", "CK-249 deep about 30-35"),
    ("deep edge 35.0", 35.0, 20, "DEEP_NARROW", "CK-255 carving is above about 35"),
    ("carving 35.5", 35.5, 30, "BOTTOM_CARVING", "CK-255 above about 35"),
    ("carving 50 extreme", 50.0, 40, "BOTTOM_CARVING", "CK-243 extreme reference about 50"),
    ("shallow narrow 15%, 8 sessions", 15.0, 8, "SHALLOW_NARROW", "CK-251 7-8 sessions"),
    ("shallow narrow 18%, 15 sessions", 18.0, 15, "SHALLOW_NARROW", "CK-251 about 3 weeks"),
    ("shallow wide 16%, 16 sessions", 16.0, 16, "SHALLOW_WIDE", "CK-252 narrow edge 15 sessions"),
    ("shallow wide 19%, 60 sessions", 19.0, 60, "SHALLOW_WIDE", "CK-252 can persist months"),
    ("shallow wide 10%, 40 sessions", 10.0, 40, "SHALLOW_WIDE", "CK-252 below about 20%"),
    ("shallow 12%, 16 sessions boundary", 12.0, 16, "SHALLOW_WIDE", "CK-251/252 duration edge"),
    ("deep narrow 30%, 10 sessions", 30.0, 10, "DEEP_NARROW", "CK-253 about 2 weeks"),
    ("deep narrow 33%, 25 sessions", 33.0, 25, "DEEP_NARROW", "CK-253 about 5 weeks"),
    ("deep wide 28%, 40 sessions", 28.0, 40, "DEEP_WIDE", "CK-254 months"),
    ("deep wide 35%, 120 sessions", 35.0, 120, "DEEP_WIDE", "CK-254 up to about 35%, 9 months"),
    ("deep 25%, 26 sessions boundary", 25.0, 26, "DEEP_WIDE", "CK-253/254 duration edge"),
    ("deep 22%, 5 sessions minimum", 22.0, 5, "DEEP_NARROW", "CK-256 minimum base length (PROVISIONAL 5)"),
    ("deep 34%, 9 sessions", 34.0, 9, "DEEP_NARROW", "CK-257 contraction case"),
    ("too young 25%, 4 sessions", 25.0, 4, None, "PROVISIONAL minimum 5 sessions"),
]


def test_fixture_table_has_21_cases():
    assert len(FIXTURES) == 21


@pytest.mark.parametrize("case", FIXTURES, ids=[f[0] for f in FIXTURES])
def test_manual_range_fixtures(case):
    _, depth, since, expected, _ = case
    cl = B.classify_ipo_base(base_bars(depth, since))
    assert cl["baseClass"] == expected
    if expected is None:
        assert "too young" in cl["note"]
        return
    assert cl["depthPct"] == pytest.approx(depth, abs=0.05)
    assert cl["durationD"] == since
    assert cl["depthToDuration"] == pytest.approx(round(depth / since, 3), abs=0.001)
    family = {"SHALLOW_NARROW": "Shallow Base", "SHALLOW_WIDE": "Shallow Base", "DEEP_NARROW": "Deep Base", "DEEP_WIDE": "Deep Base",
              "BOTTOM_CARVING": "Bottom Carving"}[expected]
    assert cl["family"] == family


def test_pivot_is_left_side_high_and_low_is_after_it():
    cl = B.classify_ipo_base(base_bars(20.0, 10))
    assert cl["classPivot"] == 100.0
    assert cl["baseLow"] == pytest.approx(80.0, abs=0.01)
    assert cl["ruleIds"] == ["CK-249", "CK-250", "CK-251"]


def test_ipo_flag_timing_class():
    h = [100, 101, 103, 102, 101.5, 101, 101.2, 101.1, 101.3]
    l = [99, 100, 102, 101, 100.5, 100.2, 100.8, 100.6, 100.9]
    bars = dict(o=[100] * 9, h=h, l=l, c=[101] * 9, v=[1000] * 9)
    cl = B.classify_ipo_base(bars)
    assert cl["baseClass"] == "IPO_FLAG" and cl["family"] == "IPO Flag" and cl["durationD"] == 6


def test_j_curve_timing_class_needs_right_side_tightness():
    h = [110, 112, 111, 111, 111.5]
    l = [99, 109, 109, 109.5, 109.5]
    bars = dict(o=[110] * 5, h=h, l=l, c=[110] * 5, v=[1000] * 5)
    assert B.classify_ipo_base(bars)["baseClass"] == "J_CURVE"
    wide = dict(bars, l=[99, 90, 109, 109.5, 109.5], h=[110, 112, 111, 111, 111.5])  # 22% range over the last 7: not tight
    assert B.classify_ipo_base(wide)["baseClass"] != "J_CURVE"


def test_initial_high_break_on_volume():
    bars = dict(o=[105] * 6, h=[110, 108, 107, 106, 106, 111.5], l=[100] * 6, c=[105, 106, 106, 105, 105, 111],
                v=[1000] * 5 + [2000])
    ih = B.classify_ipo_base(bars)["initialHigh"]
    assert ih["level"] == 110.0 and ih["firstBreakIdx"] == 5 and ih["breakToday"] is True and ih["rvolAtBreak"] == 2.0


def test_initial_high_needs_volume():
    bars = dict(o=[105] * 6, h=[110, 108, 107, 106, 106, 111.5], l=[100] * 6, c=[105, 106, 106, 105, 105, 111], v=[1000] * 6)
    assert B.classify_ipo_base(bars)["initialHigh"]["firstBreakIdx"] is None


def test_fast_trim_zone_uses_pre_breakout_pivot():
    # pivot 100 (high before today), base low 90, close 120 today: R = (120 - 100) / (100 - 90) = 2.0
    bars = dict(o=[95] * 12, h=[100] + [99] * 10 + [121], l=[90] + [95] * 10 + [119], c=[95] * 11 + [120], v=[1000] * 12)
    cl = B.classify_ipo_base(bars)
    assert cl["rFromPivot"] == 2.0 and cl["fastTrimZone"] is True


def test_recent_dry_up_works_on_young_bases_and_strict_50_version_is_kept():
    young = B.classify_ipo_base(base_bars(30.0, 20, tail_tight=True))     # 31 bars: no 51-session history needed
    assert young["cheatPocket"] is True and young["cheatWindow"]["sessionsAgo"] <= 14
    assert young["cheatPocket50"] is None                                   # strict version still needs 51 bars
    assert B.classify_ipo_base(base_bars(30.0, 20))["cheatPocket"] is False
    assert B.classify_ipo_base(base_bars(30.0, 60))["cheatPocket"] is False
    assert B.classify_ipo_base(base_bars(30.0, 60, tail_tight=True))["cheatPocket50"] is True


@pytest.mark.parametrize("cls, cheat, since, expected", [
    ("J_CURVE", False, 3, True), ("IPO_FLAG", False, 6, True), ("SHALLOW_NARROW", False, 10, True), ("SHALLOW_WIDE", False, 40, True),
    ("DEEP_NARROW", False, 10, False), ("DEEP_NARROW", True, 10, True), ("DEEP_NARROW", None, 10, False),
    ("DEEP_WIDE", False, 60, False), ("DEEP_WIDE", True, 60, True), ("DEEP_WIDE", None, 60, False),
    ("BOTTOM_CARVING", True, 30, True),      # long repair base: prolonged and recent dry-up
    ("BOTTOM_CARVING", True, 20, False),     # not prolonged enough
    ("BOTTOM_CARVING", False, 30, False),    # no recent dry-up
    (None, True, 30, False),
])
def test_breakout_gate_per_class(cls, cheat, since, expected):
    ok, why = B.breakout_permitted(cls, cheat, since)
    assert ok is expected and why


def test_carving_without_recent_dry_up_stands_aside_end_to_end():
    b = bars_for_eval(base_bars(40.0, 30), breakout=True)
    ev = B.evaluate(b, len(b["c"]) - 1, dict(kind="ipo", issue=50.0, sme=False), None, None)
    assert ev["baseClass"] == "BOTTOM_CARVING" and ev["breakPermit"] is False
    assert ev["v"] == "WATCH" and "stand aside" in ev["why"]    # no EDGE on a carving without the long-repair conditions


def test_carving_with_recent_dry_up_after_long_base_is_permitted():
    ev = B.evaluate(bars_for_eval(base_bars(40.0, 30, tail_tight=True)), 40, dict(kind="ipo", issue=50.0, sme=False), None, None)
    assert ev["baseClass"] == "BOTTOM_CARVING" and ev["cheatPocket"] is True
    assert ev["breakPermit"] is True and "long repair base" in ev["permitReason"]


def test_deep_wide_breakout_blocked_without_cheat_end_to_end():
    b = bars_for_eval(base_bars(30.0, 60), breakout=True)
    ev = B.evaluate(b, len(b["c"]) - 1, dict(kind="ipo", issue=50.0, sme=False), None, None)
    assert ev["bo"] is True and ev["baseClass"] == "DEEP_WIDE" and ev["cheatPocket"] is False
    assert ev["v"] == "WAIT" and ev["why"].startswith("Breakout blocked")


def test_legacy_static_bins_kept_for_comparison():
    b = bars_for_eval(base_bars(33.0, 15))
    ev = B.evaluate(b, len(b["c"]) - 1, dict(kind="ipo", issue=50.0, sme=False), None, None)
    assert ev["legacyShape"] == "Deep base"        # the old 30-35% bin still says Deep base
    assert ev["baseClass"] == "DEEP_NARROW"       # the class rule for the same bars
    assert ev["legacyV"] in {"EDGE", "WAIT", "WATCH", "NO EDGE"} and ev["legacyWhy"]


def test_legacy_cascade_unchanged_for_a_deep_base_at_its_buy_point():
    v, why = B._legacy_verdict("ipo", 20, True, 100.0, 90.0, 50.0, 2.0, "Deep base", 32.0, False, 2.0, None, 10.0, 105.0,
                               False, True, 98.0, B.RULES)
    assert v == "EDGE" and "deep base" in why


def test_lock_ins_dates_and_stand_aside():
    out = B.lock_ins("2026-10-01", "2026-10-30", False)
    rows = {r["days"]: r for r in out["rows"]}
    assert rows[30]["expires"] == "2026-10-31" and rows[30]["daysToExpiry"] == 1 and rows[30]["standAside"] is True
    assert rows[90]["expires"] == "2026-12-30" and rows[90]["standAside"] is False
    assert out["standAside"] is True and "ASSUMPTION" in out["basis"]
    assert B.lock_ins("2026-10-01", "2026-10-30", True) is None   # SME: no anchor book
