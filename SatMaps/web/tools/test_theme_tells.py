"""Tests for web/tools/theme_tells.py: synthetic panels for every metric, the small-N guard, no-lookahead, an RRG parity check against
build_theme_matrix.compute_rrg, and a replay on real data (skipped when the bhav store is absent).

Run (from SatMaps):  pytest -p no:cacheprovider web/tools/test_theme_tells.py
"""
import datetime as dt
import json
import math
import os
import sys

import numpy as np
import pandas as pd
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import theme_tells as T  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

# ------------------------------------------------------------------ synthetic panel builder
N_ROWS = 100
DATES = [(dt.date(2026, 1, 1) + dt.timedelta(days=i)).isoformat() for i in range(N_ROWS)]   # strictly ascending labels; calendar is irrelevant here


def _path(n, segs, start=100.0):
    """Close path from segments [(until_row, end_value)] with linear interpolation; flat afterwards."""
    out, cur, last_i = [], start, 0
    for until, end in segs:
        for i in range(last_i, min(until, n)):
            cur_i = i - last_i + 1
            out.append(cur + (end - cur) * cur_i / max(1, until - last_i))
        cur, last_i = end, until
    while len(out) < n:
        out.append(cur)
    return np.array(out[:n], dtype=float)


def _frames(paths, n=N_ROWS, turn=2000.0, dates=None):
    """paths: {sym: close array}. High/low = close +/- 0.3% (range 0.6%, above the 0.4% fund-like cut), turnover Rs 20 Cr."""
    dates = dates or DATES[:n]
    idx = pd.Index(dates, name="date")
    close = pd.DataFrame({s: np.asarray(p[:n], dtype=float) for s, p in paths.items()}, index=idx)
    return dict(close=close, high=close * 1.003, low=close * 0.997,
                turnover_lacs=pd.DataFrame(turn, index=idx, columns=close.columns))


def _tax(groups_):
    """{sub name: [syms]} -> taxonomy rows (sub only)."""
    return {s: dict(sector="X", ind="Y", sub=name) for name, syms in groups_.items() for s in syms}


def _data(paths, groups_, n=N_ROWS, dvv=None, themes=()):
    return T.Data(_frames(paths, n), _tax(groups_), list(themes), dvv=dvv, etfs={"ZZETF"})


def _fillers(k=12, n=N_ROWS, seed=1, sigma=0.004):
    rng = np.random.default_rng(seed)
    return {f"F{i:02d}": 100.0 * np.cumprod(1 + rng.normal(0, sigma, n)) for i in range(k)}


def _theme(D, name, t):
    return T.theme_tells(D, t, f"sub:{name}", D.groups[f"sub:{name}"])


# ------------------------------------------------------------------ 1. follow-through, tag
def _ft_paths(prefix, n_hold, n_fade, jump_row=40):
    out = {}
    for i in range(n_hold + n_fade):
        after = 105.2 if i < n_hold else 103.0
        out[f"{prefix}{i}"] = _path(N_ROWS, [(jump_row, 100.0), (jump_row + 1, 105.0), (jump_row + 5, 105.0), (jump_row + 6, after)])
    return out


def test_follow_through_fade_prone():
    p = _ft_paths("A", 3, 7)
    D = _data({**p, **_fillers()}, {"FT_A": list(p)})
    v = _theme(D, "FT_A", 50)
    assert v["ftN"] == 10 and v["followThroughRate"] == pytest.approx(0.3) and v["tag"] == "FADE_PRONE"
    assert v["exitMode"] == "FAST" and all(m["exitMode"] == "FAST" for m in v["members"])


def test_follow_through_trending_and_neutral_and_insufficient():
    p = _ft_paths("B", 8, 2)
    D = _data({**p, **_fillers()}, {"FT_B": list(p)})
    v = _theme(D, "FT_B", 50)
    assert v["ftN"] == 10 and v["followThroughRate"] == pytest.approx(0.8) and v["tag"] == "TRENDING" and v["exitMode"] == "NORMAL"   # no breadth thrust: not LET_RUN
    p = _ft_paths("C", 5, 5)
    D = _data({**p, **_fillers()}, {"FT_C": list(p)})
    assert _theme(D, "FT_C", 50)["tag"] == "NEUTRAL"
    p = _ft_paths("E", 1, 5)          # 6 breakouts < 8
    D = _data({**p, **_fillers()}, {"FT_E": list(p)})
    v = _theme(D, "FT_E", 50)
    assert v["ftN"] == 6 and v["tag"] == "INSUFFICIENT"


def test_tag_thresholds():
    assert T.tag_from_ft(0.30, 10) == "FADE_PRONE"
    assert T.tag_from_ft(0.30, 7) == "INSUFFICIENT"
    assert T.tag_from_ft(0.35, 10) == "NEUTRAL"           # strictly below 35%
    assert T.tag_from_ft(0.60, 10) == "NEUTRAL"           # strictly above 60%
    assert T.tag_from_ft(0.61, 10) == "TRENDING"
    assert T.tag_from_ft(None, 0) == "INSUFFICIENT"


def test_follow_through_ignores_breakouts_without_5_sessions_of_future():
    # a breakout 3 sessions before t has no 5-session outcome yet and must not be counted (nor peek)
    p = _ft_paths("G", 4, 4, jump_row=45)
    D = _data({**p, **_fillers()}, {"FT_G": list(p)})
    v = _theme(D, "FT_G", 48)
    assert v["ftN"] == 0 and v["followThroughRate"] is None and v["tag"] == "INSUFFICIENT"


# ------------------------------------------------------------------ 2. breadth thrust and the small-N guard
def _thrust_paths(prefix, n, k_up, drop_row=41, up_row=45):
    out = {}
    for i in range(n):
        end = 103.0 if i < k_up else 98.0
        out[f"{prefix}{i}"] = _path(N_ROWS, [(drop_row, 100.0), (drop_row + 1, 98.0), (up_row, 98.0), (up_row + 1, end)])
    return out


def test_breadth_thrust_fires_large_theme():
    p = _thrust_paths("H", 12, 10)
    D = _data({**p, **_fillers()}, {"TH_H": list(p)})
    b = _theme(D, "TH_H", 47)["breadthThrust"]
    assert b["fired"] and b["firedOn"] == DATES[47] and b["sessionsAgo"] == 0 and b["fromTo"] == "0/12 -> 10/12"
    assert _theme(D, "TH_H", 45)["breadthThrust"]["fired"] is True and _theme(D, "TH_H", 44)["breadthThrust"]["fired"] is False
    assert b["now"] == "10/12" and b["smallN"] is False
    before = _theme(D, "TH_H", 43)["breadthThrust"]
    assert before["fired"] is False and before["now"] == "0/12"


def test_breadth_thrust_small_n_shows_k_of_n():
    p = _thrust_paths("J", 5, 4)
    D = _data({**p, **_fillers()}, {"TH_J": list(p)})
    b = _theme(D, "TH_J", 47)["breadthThrust"]
    assert b["smallN"] is True and b["now"] == "4/5" and b["fired"] is True and b["fromTo"].endswith("4/5")


def test_small_n_guard_requires_more_than_one_member_step():
    assert T.thrust_step_ok(2, 1, 5) is False        # 1-member step on n=5
    assert T.thrust_step_ok(3, 1, 5) is True
    assert T.thrust_step_ok(2, 1, 9) is False
    assert T.thrust_step_ok(5, 4, 10) is True        # n >= 10: no extra guard
    # with loose thresholds a 1-member change would satisfy lo/hi; the guard must still veto it
    paths = {"M0": _path(N_ROWS, [(41, 100.0), (42, 98.0), (60, 98.0)]),
             "M1": _path(N_ROWS, [(41, 100.0), (42, 98.0), (45, 98.0), (46, 103.0)]),
             "M2": _path(N_ROWS, [(41, 100.0), (42, 98.0)]),
             "M3": _path(N_ROWS, [(41, 100.0), (42, 98.0)])}
    D3 = _data({**paths, **_fillers()}, {"TH_M": list(paths)})
    cols3 = np.array([D3.ix[s] for s in paths])
    loose = T.breadth_thrust(D3, 47, cols3, lo=0.0, hi=0.25)       # 0/4 -> 1/4: a 1-member step on n < 10
    assert loose["now"] == "1/4" and loose["fired"] is False
    # the same move on 10+ members is not guarded (needs only the lo/hi test)
    big = {f"N{i}": _path(N_ROWS, [(41, 100.0), (42, 98.0), (45, 98.0), (46, 103.0 if i == 0 else 98.0)]) for i in range(12)}
    D4 = _data({**big, **_fillers()}, {"TH_N": list(big)})
    cols4 = np.array([D4.ix[s] for s in big])
    assert T.breadth_thrust(D4, 47, cols4, lo=0.0, hi=0.05)["fired"] is True


# ------------------------------------------------------------------ 3/4. rank delta, roles, laggard spike veto
def _rank_paths():
    drifts = {"S1": 0.004, "S2": 0.003, "S3": 0.002, "S4": 0.001, "S5": 0.0, "S6": -0.001}
    out = {s: 100.0 * np.cumprod(np.full(N_ROWS, 1 + d)) for s, d in drifts.items()}
    j = out["S6"].copy()
    j[-3:] = j[-4] * np.array([1.02, 1.05, 1.15])      # last session +9.5%
    out["S6"] = j
    return out


def test_rank_delta_and_roles():
    p = _rank_paths()
    D = _data({**p, **_fillers()}, {"RK": list(p)})
    v = _theme(D, "RK", N_ROWS - 1)
    byS = {m["sym"]: m for m in v["members"]}
    assert byS["S1"]["role"] == "ALPHA_LEADER" and byS["S2"]["role"] == "ALPHA_LEADER"
    assert byS["S3"]["role"] == "CHALLENGER"
    assert byS["S6"]["rsRank"] == 4 and byS["S6"]["role"] == "SYMPATHY_LAGGARD"        # jumped from 6th to 4th place in 3 sessions
    assert byS["S6"]["rankDelta5"] == 2                                                # climbed two places
    assert byS["S4"]["rankDelta5"] == -1 and byS["S1"]["rankDelta5"] == 0
    assert v["bellwether"]["sym"] == "S1" and v["bellwether"]["holds"] is True
    assert byS["S3"]["note"].startswith("S1 leads and holds")


def test_alpha_needs_liquidity():
    p = _rank_paths()
    fr = _frames({**p, **_fillers()})
    fr["turnover_lacs"]["S1"] = 300.0                       # still liquid (>= Rs 1 Cr) but below the theme median turnover
    D = T.Data(fr, _tax({"RK": list(p)}), [], etfs={"ZZETF"})
    byS = {m["sym"]: m for m in _theme(D, "RK", N_ROWS - 1)["members"]}
    assert byS["S1"]["role"] == "CHALLENGER" and byS["S2"]["role"] == "ALPHA_LEADER"


def test_laggard_spike_veto_and_catalyst():
    p = _rank_paths()
    D = _data({**p, **_fillers()}, {"RK": list(p)})
    t = N_ROWS - 1
    g = D.groups["sub:RK"]
    no_file = {m["sym"]: m for m in T.theme_tells(D, t, "sub:RK", g, cats=None)["members"]}
    assert no_file["S6"]["laggardSpikeVeto"] is True and no_file["S6"]["catalystChecked"] is False
    assert no_file["S1"]["laggardSpikeVeto"] is False
    has_cat = {m["sym"]: m for m in T.theme_tells(D, t, "sub:RK", g, cats={"S6": ["RESULTS_AFTER"]})["members"]}
    assert has_cat["S6"]["laggardSpikeVeto"] is False and has_cat["S6"]["catalystChecked"] is True
    tech = {m["sym"]: m for m in T.theme_tells(D, t, "sub:RK", g, cats={"S6": ["NEW_52W_HIGH"]})["members"]}
    assert tech["S6"]["laggardSpikeVeto"] is True            # a 52-week high is not an own catalyst


# ------------------------------------------------------------------ 5. stage
def test_stage_of_branches():
    assert T.stage_of(90, 100, 0.0, True) == "BROKEN"
    assert T.stage_of(110, 100, 1.0, True) == "BROKE_OUT"
    assert T.stage_of(110, 100, -0.3, False) == "COILING"
    assert T.stage_of(110, 100, -0.5, False) == "COILING"
    assert T.stage_of(110, 100, -0.6, False) == "PULLING_BACK"
    assert T.stage_of(110, 100, 0.2, False) == "PULLING_BACK"


def test_stage_integration_broken_and_broke_out():
    p = {"BRK": _path(N_ROWS, [(60, 100.0), (N_ROWS, 80.0)]),
         "OUT": _path(N_ROWS, [(90, 100.0), (91, 106.0)]),
         "UP1": _path(N_ROWS, [(N_ROWS, 120.0)]), "UP2": _path(N_ROWS, [(N_ROWS, 118.0)]), "UP3": _path(N_ROWS, [(N_ROWS, 116.0)])}
    D = _data({**p, **_fillers()}, {"ST": list(p)})
    byS = {m["sym"]: m for m in _theme(D, "ST", N_ROWS - 1)["members"]}
    assert byS["BRK"]["stage"] == "BROKEN" and byS["OUT"]["stage"] == "BROKE_OUT"


# ------------------------------------------------------------------ 6. coCoil
def test_co_coil_share():
    p = {}
    for i in range(6):
        p[f"Q{i}"] = _path(N_ROWS, [(N_ROWS, 100.0)])
    for i in range(4):
        z = _path(N_ROWS, [(N_ROWS, 100.0)])
        z[-5:] = [100, 106, 100, 106, 100]
        p[f"V{i}"] = z
    D = _data({**p, **_fillers()}, {"CC": list(p)})
    v = _theme(D, "CC", N_ROWS - 1)
    assert v["coCoil"]["k"] == 6 and v["coCoil"]["n"] == 10 and v["coCoil"]["share"] == pytest.approx(0.6) and v["coCoil"]["lowEvidence"] is True


# ------------------------------------------------------------------ 7. RRG, PRE_ROTATION, parity
def _improving_paths(n_flat, n_rise, fall_end=70, rate=1.006):
    """Theme falls 100 -> 85 over rows 40-70, then the rising members climb 0.6%/day while the flat ones coil."""
    p = {}
    for i in range(n_rise):
        p[f"R{i}"] = _path(N_ROWS, [(40, 100.0), (fall_end, 85.0), (N_ROWS, 85.0 * rate ** (N_ROWS - fall_end))])
    for i in range(n_flat):
        p[f"C{i}"] = _path(N_ROWS, [(40, 100.0), (fall_end, 85.0), (N_ROWS, 85.0)])
    return p


def test_rrg_improving_heading_and_pre_rotation():
    p = _improving_paths(5, 5)
    D = _data({**p, **_fillers(sigma=0.0)}, {"PR": list(p)})
    early, later = _theme(D, "PR", 72), _theme(D, "PR", 74)
    for v in (early, later):
        assert v["rrg"]["quadrant"] == "IMPROVING" and 0 <= v["rrg"]["heading"] <= 90
    assert early["coCoil"]["share"] < T.PRE_ROT_COIL_SHARE and early["preRotation"] is False          # IMPROVING but not co-coiling yet
    assert later["coCoil"]["share"] >= T.PRE_ROT_COIL_SHARE and later["preRotation"] is True          # IMPROVING + heading in 0-90 + 5 of 10 coiling
    assert _theme(D, "PR", 80)["rrg"]["quadrant"] == "LEADING" and _theme(D, "PR", 80)["preRotation"] is False
    assert _theme(D, "PR", 66)["rrg"]["quadrant"] == "LAGGING" and _theme(D, "PR", 66)["preRotation"] is False


def test_pre_rotation_false_when_not_coiling():
    p = _improving_paths(0, 10)                              # everything keeps rising: nobody coils
    D = _data({**p, **_fillers(sigma=0.0)}, {"PR2": list(p)})
    v = _theme(D, "PR2", 72)
    assert v["coCoil"]["share"] == 0 and v["preRotation"] is False


def test_rrg_parity_with_build_theme_matrix():
    sys.path.insert(0, ROOT)
    btm = pytest.importorskip("build_theme_matrix", reason="build_theme_matrix not importable")
    if not hasattr(btm, "compute_rrg"):
        pytest.skip("compute_rrg missing")
    rng = np.random.default_rng(7)
    paths = {f"U{i}": 100.0 * np.cumprod(1 + rng.normal(0.0005, 0.012, N_ROWS)) for i in range(24)}
    members = [f"U{i}" for i in range(8)]
    D = _data(paths, {"PAR": members})
    t = N_ROWS - 1
    mask = np.zeros(D.m, dtype=bool)
    mask[[D.ix[s] for s in members]] = True
    mine = T.rrg_theme(D, t, mask)
    n0 = t - T.RRG_ROWS + 1
    dates = [dt.date.fromisoformat(d) for d in D.dates[n0:t + 1]]
    data_by = {s: dict(closes=[float(x) for x in D.A[n0:t + 1, D.ix[s]]]) for s in paths}
    sector_of = {s: ("PAR" if s in members else "(rest)") for s in paths}
    ref = btm.compute_rrg(dates, data_by, sector_of)
    sec = [r for r in ref["sectors"] if r["sector"] == "PAR"][0]
    assert mine["quadrant"] == sec["quadrant"]
    assert mine["x"] == pytest.approx(sec["x"], abs=0.011) and mine["y"] == pytest.approx(sec["y"], abs=0.011)
    assert mine["heading"] == pytest.approx(sec["angle"], abs=0.2)


# ------------------------------------------------------------------ 8. earlyTurnTailwind
def test_early_turn_tailwind_not_zeroed_by_negative_60d():
    p = {f"E{i}": _path(N_ROWS, [(N_ROWS - 40, 100.0), (N_ROWS - 15, 80.0), (N_ROWS, 90.0)]) for i in range(6)}
    D = _data({**p, **_fillers(sigma=0.0)}, {"ET": list(p)})
    et = _theme(D, "ET", N_ROWS - 1)["earlyTurnTailwind"]
    assert et["excess60"] < 0 < et["excess15"] and et["turningUp"] is True
    assert et["score"] == pytest.approx(T.ET_W15 * et["excess15"] + (1 - T.ET_W15) * et["excess60"], abs=0.02)
    assert et["score"] != 0


# ------------------------------------------------------------------ 9. exit modes
def test_exit_modes():
    assert T.exit_mode_of("FADE_PRONE", True)[0] == "FAST"
    assert T.exit_mode_of("FADE_PRONE", False)[0] == "FAST"
    assert T.exit_mode_of("TRENDING", True)[0] == "LET_RUN"
    assert T.exit_mode_of("TRENDING", False)[0] == "NORMAL"
    assert T.exit_mode_of("NEUTRAL", True)[0] == "NORMAL"
    assert "+1R" in T.exit_mode_of("FADE_PRONE", False)[1] and "day 3" in T.exit_mode_of("FADE_PRONE", False)[1]
    # LET_RUN only with exit pressure NONE; EASING tightens; ROLLING_OVER is fast even on a trending thrust
    assert T.exit_mode_of("TRENDING", True, "NONE")[0] == "LET_RUN"
    assert T.exit_mode_of("TRENDING", True, "EASING")[0] == "TIGHTEN"
    assert T.exit_mode_of("TRENDING", True, "ROLLING_OVER")[0] == "FAST"
    assert T.exit_mode_of("FADE_PRONE", False, "EASING")[0] == "FAST"
    assert T.exit_mode_of("NEUTRAL", False, "EASING")[0] == "TIGHTEN"
    assert T.exit_mode_of("INSUFFICIENT", False, "ROLLING_OVER")[0] == "FAST"
    assert T.pressure_state(0) == "NONE" and T.pressure_state(1) == "EASING"
    assert T.pressure_state(2) == "ROLLING_OVER" and T.pressure_state(4) == "ROLLING_OVER"


def test_exit_why_rolling_over_sentence():
    why = T.exit_why("Sugar", "FAST", "ROLLING_OVER", ["RRG weakening", "breadth down 40 pts"])
    assert why == ("Sugar is rolling over: 2 of 4 exit signs (RRG weakening, breadth down 40 pts) "
                   "— take profits fast, tighten stop to the 10-day average")


# ------------------------------------------------------------------ 11. exit pressure signs
def _cols(D, syms):
    return np.array([D.ix[s] for s in syms])


def _rrg(quads, heading):
    return dict(quadrant=quads[-1], heading=heading, x=110.0, y=90.0, tailQuadrants=list(quads))


def test_rrg_exit_signal_move_or_heading_band():
    # LEADING then WEAKENING, heading still up-right: the quadrant move alone is the sign
    s = T.rrg_exit_signal(_rrg(["LEADING", "LEADING", "WEAKENING"], 45.0))
    assert s["on"] and s["move"] and s["headingBand"] is False and s["label"] == "RRG weakening"
    # came from LAGGING, not from LEADING: not the move. Heading straight up: not the band.
    s = T.rrg_exit_signal(_rrg(["LAGGING", "WEAKENING"], 90.0))
    assert s["on"] is False and s["move"] is False
    # heading -90 -> 270 and -180 -> 180 are inside the band; -89 -> 271 and 179 are outside
    assert T.rrg_exit_signal(_rrg(["LAGGING", "LAGGING"], -90.0))["headingBand"] is True
    assert T.rrg_exit_signal(_rrg(["LAGGING", "LAGGING"], -180.0))["headingBand"] is True
    assert T.rrg_exit_signal(_rrg(["LAGGING", "LAGGING"], 180.0))["headingBand"] is True
    assert T.rrg_exit_signal(_rrg(["LAGGING", "LAGGING"], -135.0))["label"].startswith("RRG heading")
    assert T.rrg_exit_signal(_rrg(["LAGGING", "LAGGING"], -89.0))["headingBand"] is False
    assert T.rrg_exit_signal(_rrg(["LAGGING", "LAGGING"], 179.0))["headingBand"] is False
    assert T.rrg_exit_signal(_rrg(["IMPROVING", "LEADING"], 30.0))["on"] is False
    assert T.rrg_exit_signal(None)["on"] is False
    # Still LEADING, heading already down-left: the band is visible, and it is not the rollover.
    still = T.rrg_exit_signal(_rrg(["LEADING", "LEADING"], -90.0))
    assert still["headingBand"] and still["wasHot"] and still["move"] is False and still["on"] is False
    # still WEAKENING after the pair: the sign stays on. Back to LEADING: it is off.
    assert T.rrg_exit_signal(_rrg(["LEADING", "WEAKENING", "WEAKENING"], 20.0))["move"] is True
    assert T.rrg_exit_signal(_rrg(["LEADING", "WEAKENING", "LEADING"], 20.0))["move"] is False


def test_rrg_heading_band_on_a_theme_that_was_never_hot():
    # flat market, theme grinds down: tail points down-left, quadrant is LAGGING so there is no LEADING->WEAKENING pair.
    # The band is real, but a theme that was never LEADING or IMPROVING does not get an RRG exit sign.
    series = _path(N_ROWS, [(40, 100.0), (N_ROWS, 70.0)])
    mem = {f"R{i}": series.copy() for i in range(8)}
    D = _data({**mem, **_fillers(sigma=0.0)}, {"FALL": list(mem)})
    mask = np.zeros(D.m, dtype=bool)
    mask[_cols(D, mem)] = True
    s = T.rrg_exit_signal(T.rrg_theme(D, 80, mask))
    assert s["move"] is False and s["headingBand"] is True and s["wasHot"] is False and s["on"] is False
    assert 180 <= s["heading360"] <= 270
    v = _theme(D, "FALL", 80)
    assert v["exitPressure"]["eligible"] is False and v["exitPressure"]["state"] == "NONE" and v["exitPressure"]["on"] == 0
    assert v["exitPressure"]["rrg"]["on"] is False and v["exitPressure"]["breadth"]["on"] is False
    assert v["exitPressure"]["followThrough"]["on"] is False and v["exitPressure"]["leader"]["on"] is False
    assert v["exitMode"] == "NORMAL"


def test_breadth_decay_and_small_n_guard():
    def panel(n_drop, n, end_drop=80.0):
        mem = {}
        for i in range(n):
            end = end_drop if i < n_drop else 130.0
            mem[f"B{i}"] = _path(N_ROWS, [(91, 100.0), (98, 130.0), (99, end)])
        D = _data({**mem, **_fillers(sigma=0.0)}, {"BD": list(mem)})
        return T.breadth_decay(D, 99, _cols(D, mem))
    wide = panel(5, 12)
    assert wide["on"] and wide["peakK"] == 12 and wide["nowK"] == 7 and wide["dropPts"] == pytest.approx(41.7, abs=0.05)
    assert wide["excessPts"] >= T.EXIT_BREADTH_EXCESS_PTS and wide["label"].startswith("breadth down 42 pts vs market")
    assert wide["smallN"] is False
    exact = panel(3, 10)                                                # 30 points of theme drop, but not 20 more than the market
    assert exact["dropPts"] == pytest.approx(30.0, abs=0.05) and exact["nowK"] == 7
    assert exact["excessPts"] < T.EXIT_BREADTH_EXCESS_PTS and exact["on"] is False
    short = panel(2, 10)                                                # 20 points of theme drop, market fell some of that too
    assert short["peakK"] == 10 and short["nowK"] == 8 and short["on"] is False
    veto = panel(1, 3)                                                  # 33 points, but a 1-member step on n < 10
    assert veto["smallN"] and veto["dropPts"] >= 30 and veto["stepOk"] is False and veto["on"] is False
    kept = panel(2, 3)                                                  # 67 points and a 2-member step: the guard lets it through
    assert kept["smallN"] and kept["stepOk"] and kept["on"] and kept["fromTo"] == "3/3 -> 1/3"


def _rise_then_drop(n_theme, n_theme_drop, n_mkt, n_mkt_drop, end=80.0, high=130.0):
    """Everyone climbs above the 20-day average, then the named counts close under it on the last bar.
    The last step stays inside the split band (80/130), so the adjusted close actually falls."""
    mem, fill = {}, {}
    for i in range(n_theme):
        end_px = end if i < n_theme_drop else high
        mem[f"B{i}"] = _path(N_ROWS, [(91, 100.0), (98, high), (99, end_px)])
    for i in range(n_mkt):
        end_px = end if i < n_mkt_drop else high
        fill[f"M{i:02d}"] = _path(N_ROWS, [(91, 100.0), (98, high), (99, end_px)])
    return mem, fill


def test_breadth_decay_is_relative_to_the_market():
    # Same fraction of the theme and of the market gaps under the average: the theme did not fall faster.
    mem, fill = _rise_then_drop(12, 6, 12, 6)
    D = _data({**mem, **fill}, {"BD": list(mem)})
    same = T.breadth_decay(D, 99, _cols(D, mem))
    assert same["dropPts"] == pytest.approx(50.0, abs=0.2)
    assert same["mktDropPts"] == pytest.approx(same["dropPts"], abs=0.6)
    assert same["excessPts"] < T.EXIT_BREADTH_EXCESS_PTS and same["on"] is False
    # Theme gaps under; the rest of the market holds the high. The excess clears 20 points.
    mem, fill = _rise_then_drop(12, 9, 12, 0)
    D = _data({**mem, **fill}, {"BD": list(mem)})
    faster = T.breadth_decay(D, 99, _cols(D, mem))
    assert faster["dropPts"] == pytest.approx(75.0, abs=0.2)
    assert faster["excessPts"] >= T.EXIT_BREADTH_EXCESS_PTS and faster["on"] is True
    assert "vs market" in faster["label"]


def test_exit_pressure_requires_a_hot_theme():
    # Two signs are on, but the theme was not hot: the state is NONE and neither sign counts.
    rrg = dict(on=True, move=True, headingBand=False, wasHot=True, quadrant="WEAKENING", heading=-120.0, heading360=240.0, label="RRG weakening")
    br = dict(on=True, label="breadth down 40 pts vs market 5")
    off = dict(on=False, label=None)
    mode, _rule, why, ep = T.assemble_exit("Quiet", "NEUTRAL", False, rrg, br, off, off, eligible=False, hot=[])
    assert ep["state"] == "NONE" and ep["on"] == 0 and ep["eligible"] is False and ep["hot"] == []
    assert ep["rrg"]["on"] is False and ep["breadth"]["on"] is False
    assert mode == "NORMAL" and why.startswith("Quiet: standard exit ladder")
    # The same two signs on a theme that was hot: ROLLING_OVER, and members would read FAST.
    mode, _rule, why, ep = T.assemble_exit("Sugar", "NEUTRAL", False, rrg, br, off, off, eligible=True, hot=["rrgLeading"])
    assert ep["state"] == "ROLLING_OVER" and ep["on"] == 2 and ep["eligible"] is True and ep["hot"] == ["rrgLeading"]
    assert mode == "FAST"
    assert why == ("Sugar is rolling over: 2 of 4 exit signs (RRG weakening, breadth down 40 pts vs market 5) "
                   "— take profits fast, tighten stop to the 10-day average")
    # One sign on a hot theme eases. A FLUSH day keeps that sign and adds the market note.
    mode, _rule, why, ep = T.assemble_exit("Sugar", "NEUTRAL", False, rrg, off, off, off, eligible=True, hot=["rrgLeading"], flush=True)
    assert ep["state"] == "EASING" and ep["on"] == 1 and mode == "TIGHTEN"
    assert ep["note"] == "market-wide flush: exits judged vs market"
    assert why.endswith("— market-wide flush: exits judged vs market")
    # FLUSH does not invent a sign for a theme that was not hot.
    mode, _rule, why, ep = T.assemble_exit("Quiet", "NEUTRAL", False, rrg, br, off, off, eligible=False, hot=[], flush=True)
    assert ep["state"] == "NONE" and ep["on"] == 0 and mode == "NORMAL"
    assert ep["note"] == "market-wide flush: exits judged vs market"


def test_follow_through_exit_signal_and_small_sample():
    # Every breakout sits in the recent window, so the 60-day rate equals 25%. A flat 35% line is not the test.
    p = _ft_paths("FT", 2, 6, jump_row=70)
    D = _data({**p, **_fillers(sigma=0.0)}, {"FTX": list(p)})
    s = T.ft_exit_signal(D, 80, _cols(D, p))
    assert s["n"] == 8 and s["rate"] == pytest.approx(0.25) and s["baseRate"] == pytest.approx(0.25) and s["on"] is False
    # Older breakouts held. The recent cohort failed. Recent rate is below the theme's own 60-day rate.
    old = _ft_paths("FO", 8, 0, jump_row=40)
    new = _ft_paths("FN", 0, 8, jump_row=70)
    both = {**old, **new}
    D2 = _data({**both, **_fillers(sigma=0.0)}, {"FTD": list(both)})
    s2 = T.ft_exit_signal(D2, 80, _cols(D2, both))
    assert s2["n"] >= T.FT_MIN_N and s2["rate"] is not None and s2["baseRate"] is not None
    assert s2["rate"] < s2["baseRate"] and s2["on"] is True and "vs" in s2["label"] and "60d" in s2["label"]
    p3 = _ft_paths("FY", 0, 2, jump_row=70)                             # 0% but only 2 breakouts: same floor as the tag
    D3 = _data({**p3, **_fillers(sigma=0.0)}, {"FTY": list(p3)})
    s3 = T.ft_exit_signal(D3, 80, _cols(D3, p3))
    assert s3["n"] == 2 and s3["rate"] == 0 and s3["on"] is False
    p4 = _ft_paths("FZ", 4, 4, jump_row=70)                             # 50%, and that is also the 60-day rate: not a drop
    D4 = _data({**p4, **_fillers(sigma=0.0)}, {"FTZ": list(p4)})
    assert T.ft_exit_signal(D4, 80, _cols(D4, p4))["on"] is False


def test_follow_through_exit_signal_needs_a_material_drop(monkeypatch):
    """A 1-2 point dip below the theme's own 60-day rate is noise; the sign needs 10 points or more."""
    def fixed(recent, base):
        def fake(D, t, cols, window=T.FT_WINDOW):
            rate, n = (recent, 10) if window == T.EXIT_FT_RECENT else (base, 40)
            return rate, n
        return fake

    monkeypatch.setattr(T, "follow_through", fixed(0.48, 0.50))         # 2 points: off
    s = T.ft_exit_signal(None, 0, None)
    assert s["on"] is False and s["dropPts"] == 2 and s["minDropPts"] == 10 and s["label"] is None

    monkeypatch.setattr(T, "follow_through", fixed(0.41, 0.50))         # 9 points: still off
    assert T.ft_exit_signal(None, 0, None)["on"] is False

    monkeypatch.setattr(T, "follow_through", fixed(0.40, 0.50))         # exactly 10 points: on
    s = T.ft_exit_signal(None, 0, None)
    assert s["on"] is True and s["dropPts"] == 10 and "vs" in s["label"]

    monkeypatch.setattr(T, "follow_through", fixed(0.20, 0.55))         # a real collapse: on
    assert T.ft_exit_signal(None, 0, None)["on"] is True


def test_pressure_hysteresis_needs_two_agreeing_sessions(monkeypatch):
    """Daily EASING / NONE flapping never reaches the settled state; a sustained move does, one session after it starts."""
    class FakeD:
        pass

    seq = {}
    monkeypatch.setattr(T, "raw_pressure", lambda D, t, gid, g: seq[t])

    flap = {0: "NONE", 1: "EASING", 2: "NONE", 3: "EASING", 4: "NONE", 5: "EASING"}
    seq.update(flap)
    assert T.settle_pressure(FakeD(), 5, "g", {})[0] == "NONE"      # all NONE, never EASING

    seq.update({0: "NONE", 1: "NONE", 2: "NONE", 3: "NONE", 4: "EASING", 5: "EASING"})
    state, prev = T.settle_pressure(FakeD(), 5, "g", {})
    assert state == "EASING" and prev == "NONE"                    # settled on the second agreeing session

    seq.update({0: "ROLLING_OVER", 1: "ROLLING_OVER", 2: "ROLLING_OVER", 3: "ROLLING_OVER", 4: "ROLLING_OVER", 5: "ROLLING_OVER"})
    assert T.settle_pressure(FakeD(), 5, "g", {}) == ("ROLLING_OVER", "ROLLING_OVER")

    # A single ROLLING_OVER day inside a NONE run is not settled...
    seq.update({0: "NONE", 1: "NONE", 2: "NONE", 3: "NONE", 4: "NONE", 5: "ROLLING_OVER"})
    assert T.settle_pressure(FakeD(), 5, "g", {}) == ("NONE", "NONE")
    # ...but the second one settles it.
    seq.update({5: "ROLLING_OVER", 4: "ROLLING_OVER"})
    assert T.settle_pressure(FakeD(), 5, "g", {}) == ("ROLLING_OVER", "NONE")


def test_theme_state_reads_settled_not_raw_pressure():
    # Two signs on the synthetic world: the raw reading rolls over, and because the previous sessions read the same the
    # settled state equals it (the hysteresis must not delay a move that has lasted).
    old = _ft_paths("FO", 8, 0, jump_row=40)
    new = _ft_paths("FW", 2, 6, jump_row=70)
    p = {**old, **new}
    D = _data({**p, **_fillers(sigma=0.0)}, {"FT": list(p)})
    v = _theme(D, "FT", 80)
    ep = v["exitPressure"]
    assert ep["rawState"] == "ROLLING_OVER" and ep["state"] == "ROLLING_OVER"
    assert ep["prevState"] == "ROLLING_OVER" and ep["changed"] is False
    assert ep["on"] == 2 and "rawState" in T.DEFS["exitPressure"]


def test_a_held_state_says_it_was_carried_over(monkeypatch):
    # Hysteresis keeps EASING while today reads NONE: the reason must still name a sign, not "0 of 4".
    monkeypatch.setattr(T, "settle_pressure", lambda D, t, gid, g, raw=None: ("EASING", "NONE"))
    p = _ft_paths("A", 3, 7)
    D = _data({**p, **_fillers(sigma=0.0)}, {"HOLD": list(p)})
    v = _theme(D, "HOLD", 50)
    ep = v["exitPressure"]
    assert ep["state"] == "EASING" and ep["rawState"] == "NONE" and ep["on"] == 0
    assert ep["labels"] == ["held from the previous session"]
    assert v["exitMode"] == ("FAST" if v["tag"] == "FADE_PRONE" else "TIGHTEN")
    if v["tag"] == "FADE_PRONE":                          # the fade-prone sentence does not quote signs
        assert "fade-prone" in v["exitWhy"]
    else:
        assert "1 of 4 exit signs" in v["exitWhy"] and "held from the previous session" in v["exitWhy"]


def test_leader_failure_is_relative_to_the_market():
    # The last bar is the whole 3-session return. High/low sit 0.3% off the close, so ADR is about 0.6%.
    def panel(lead_ret, mkt_ret):
        mem = {"LD": np.full(N_ROWS, 100.0)}
        mem["LD"][-1] = 100.0 * (1.0 + lead_ret)
        for i in range(5):
            pth = np.full(N_ROWS, 100.0)
            pth[-1] = 100.0 * (1.0 + mkt_ret)
            mem[f"L{i}"] = pth
        fill = {}
        for i in range(12):
            pth = np.full(N_ROWS, 100.0)
            pth[-1] = 100.0 * (1.0 + mkt_ret)
            fill[f"F{i:02d}"] = pth
        D = T.Data(_frames({**mem, **fill}), _tax({"LF": list(mem)}), [], etfs={"ZZETF"})
        return T.leader_failure(D, N_ROWS - 1, D.ix["LD"], "LD")
    same = panel(-0.05, -0.05)                                          # fell with the market
    assert same["on"] is False and same["excessAdr"] == pytest.approx(0.0, abs=0.15)
    lagged = panel(-0.05, 0.0)                                          # trailed a flat market by many ADR
    assert lagged["on"] is True and lagged["excessAdr"] <= -T.EXIT_LEADER_ADR
    assert lagged["label"].startswith("leader LD lagged the market")
    mild = panel(-0.002, 0.0)                                           # a fraction of one ADR: not the sign
    assert mild["on"] is False and mild["excessAdr"] > -T.EXIT_LEADER_ADR


def test_leader_failure_wires_to_the_current_alpha_leader():
    # A thrust in the last 20 sessions makes the theme hot. M0 ran furthest, so it is the alpha leader,
    # then gave back enough over 3 sessions to trail the flat market by more than 1 ADR.
    mem = {f"M{i}": _path(N_ROWS, [(70, 100.0), (71, 90.0), (75, 90.0), (76, 120.0), (99, 120.0)]) for i in range(8)}
    lead = _path(N_ROWS, [(70, 100.0), (71, 90.0), (75, 90.0), (76, 160.0), (96, 180.0)]).copy()
    lead[97], lead[98], lead[99] = 170.0, 150.0, 140.0
    mem["M0"] = lead
    D = _data({**mem, **_fillers(sigma=0.0)}, {"LD": list(mem)})
    v = _theme(D, "LD", N_ROWS - 1)
    ld = v["exitPressure"]["leader"]
    assert v["exitPressure"]["eligible"] is True
    assert v["bellwether"]["sym"] == "M0" and ld["sym"] == "M0" and ld["on"]
    assert ld["excessAdr"] <= -T.EXIT_LEADER_ADR


def test_two_of_four_rolls_over_and_members_go_fast():
    # Older breakouts held, so the 60-day rate stays high. The recent cohort fails, which is the follow-through sign.
    # The same recent failure is a LEADING -> WEAKENING RRG move. Breadth and the leader do not fail.
    old = _ft_paths("FO", 8, 0, jump_row=40)
    new = _ft_paths("FW", 2, 6, jump_row=70)
    p = {**old, **new}
    D = _data({**p, **_fillers(sigma=0.0)}, {"FT": list(p)})
    v = _theme(D, "FT", 80)
    ep = v["exitPressure"]
    assert ep["eligible"] is True
    assert ep["rrg"]["move"] and ep["rrg"]["on"] and ep["rrg"]["label"] == "RRG weakening"
    assert ep["followThrough"]["on"] and ep["breadth"]["on"] is False and ep["leader"]["on"] is False
    assert ep["on"] == 2 and ep["of"] == 4 and ep["state"] == "ROLLING_OVER"
    assert v["exitMode"] == "FAST" and "rolling over" in v["exitWhy"] and "follow-through" in v["exitWhy"]
    assert all(m["exitMode"] == "FAST" and m["exitWhy"] == v["exitWhy"] for m in v["members"])


# ------------------------------------------------------------------ 10. silent surge
def _surge_world(n_up=10, up_ret=0.04, mkt_ret=0.0, deliv_mult=3.0, with_dvv=True):
    """Every stock alternates +/-0.2% a day (so the theme's 60-day average move is 0.2% and ordinary days never reach 1.5x it);
    the last session is the test day."""
    n = N_ROWS
    base = 0.002 * (-1.0) ** np.arange(n)
    p = {}
    for i in range(10):
        r = base.copy()
        r[-1] = up_ret if i < n_up else 0.0
        p[f"X{i}"] = 100.0 * np.cumprod(1 + r)
    fl = {}
    for i in range(12):
        r = base.copy()
        r[-1] = mkt_ret
        fl[f"F{i:02d}"] = 100.0 * np.cumprod(1 + r)
    dvv = None
    if with_dvv:
        dvv = {}
        for k, d in enumerate(DATES[:n]):
            dvv[d] = {s: 1e7 * (1 + 0.05 * math.sin(7.0 * k + j)) for j, s in enumerate(p)}
        for s in p:
            dvv[DATES[n - 1]][s] *= deliv_mult
    return _data({**p, **fl}, {"SS": list(p)}, dvv=dvv)


def test_silent_surge_true():
    D = _surge_world()
    s = _theme(D, "SS", N_ROWS - 1)["silentSurge"]
    assert s["flag"] is True and s["date"] == DATES[N_ROWS - 1] and s["daysAgo"] == 0
    assert s["breadthUpPct"] >= 60 and s["deliveryZ"] > 0 and s["mktRetPct"] <= 0.1


def test_silent_surge_negatives():
    assert _theme(_surge_world(mkt_ret=0.02), "SS", N_ROWS - 1)["silentSurge"]["flag"] is False      # market not flat
    assert _theme(_surge_world(deliv_mult=0.3), "SS", N_ROWS - 1)["silentSurge"]["flag"] is False    # delivery below normal
    assert _theme(_surge_world(n_up=5, up_ret=0.10), "SS", N_ROWS - 1)["silentSurge"]["flag"] is False   # only 50% of members up
    assert _theme(_surge_world(up_ret=0.0005), "SS", N_ROWS - 1)["silentSurge"]["flag"] is False     # move below 1.5x the theme's normal move


def test_silent_surge_unknown_without_delivery():
    s = _theme(_surge_world(with_dvv=False), "SS", N_ROWS - 1)["silentSurge"]
    assert s["flag"] is None and "delivery" in s["note"]


# ------------------------------------------------------------------ small themes are not scored
def test_theme_below_min_members_is_skipped():
    p = {f"W{i}": _path(N_ROWS, [(N_ROWS, 100.0)]) for i in range(4)}
    D = _data({**p, **_fillers()}, {"TINY": list(p)})
    assert T.theme_tells(D, N_ROWS - 1, "sub:TINY", D.groups["sub:TINY"]) is None


# ------------------------------------------------------------------ no lookahead
def _mixed_world(n):
    rng = np.random.default_rng(11)
    p = {}
    for i in range(40):
        p[f"Z{i:02d}"] = 100.0 * np.cumprod(1 + rng.normal(0.0004, 0.015, N_ROWS))
    groups_ = {"G1": [f"Z{i:02d}" for i in range(0, 12)], "G2": [f"Z{i:02d}" for i in range(12, 22)], "G3": [f"Z{i:02d}" for i in range(22, 30)]}
    dvv = {d: {s: 1e7 * (1 + 0.3 * rng.random()) for s in p} for d in DATES[:N_ROWS]}
    return p, groups_, dvv


def _strip(v):
    return json.loads(json.dumps(v, default=str))


def test_no_lookahead_truncation_and_future_mutation():
    p, groups_, dvv = _mixed_world(N_ROWS)
    t = 80
    full = T.Data(_frames(p), _tax(groups_), [], dvv=dvv, etfs={"ZZETF"})
    cut = T.Data(_frames(p, n=t + 1), _tax(groups_), [], dvv=dvv, etfs={"ZZETF"})
    # future garbage: rows after t replaced by wild prices and delivery
    rng = np.random.default_rng(5)
    p2 = {s: np.concatenate([v[:t + 1], v[t] * (1 + rng.normal(0, 0.3, N_ROWS - t - 1)).cumprod().clip(0.1, 10)]) for s, v in p.items()}
    dvv2 = {d: ({s: x * (50 if i > t else 1) for s, x in row.items()}) for i, (d, row) in enumerate(dvv.items())}
    mut = T.Data(_frames(p2), _tax(groups_), [], dvv=dvv2, etfs={"ZZETF"})
    checked = 0
    for g in ("sub:G1", "sub:G2", "sub:G3"):
        a = _strip(T.theme_tells(full, t, g, full.groups[g]))
        b = _strip(T.theme_tells(cut, t, g, cut.groups[g]))
        c = _strip(T.theme_tells(mut, t, g, mut.groups[g]))
        assert a == b == c, g
        checked += 1
    assert checked == 3


def test_exit_pressure_no_lookahead():
    # Five of twelve names break under the 20-day average at the bar before t. Rows after t are unused.
    mem = {}
    for i in range(12):
        end = 80.0 if i < 5 else 130.0
        mem[f"B{i}"] = _path(N_ROWS, [(70, 100.0), (84, 130.0), (85, end)])
    fill = _fillers(sigma=0.0)
    base = {**mem, **fill}
    t = 85

    def panel(paths, n):
        return T.Data(_frames(paths, n=n), _tax({"BD": list(mem)}), [], etfs={"ZZETF"})

    Da = panel(base, N_ROWS)
    Dc = panel({s: v[:t + 1] for s, v in base.items()}, t + 1)
    rng = np.random.default_rng(3)
    mut = {}
    for s, v in base.items():
        shock = np.clip(rng.normal(0.04, 0.15, N_ROWS - t - 1), -0.4, 0.8)
        mut[s] = np.concatenate([v[:t + 1], v[t] * np.cumprod(1 + shock)])
    Dm = panel(mut, N_ROWS)
    Dm.T[t + 1:] *= 40.0
    a = _strip(T.theme_tells(Da, t, "sub:BD", Da.groups["sub:BD"]))
    b = _strip(T.theme_tells(Dc, t, "sub:BD", Dc.groups["sub:BD"]))
    c = _strip(T.theme_tells(Dm, t, "sub:BD", Dm.groups["sub:BD"]))
    assert a["exitPressure"]["breadth"]["on"] is True
    assert a["exitPressure"] == b["exitPressure"] == c["exitPressure"]
    assert a["exitMode"] == b["exitMode"] == c["exitMode"] and a["exitWhy"] == b["exitWhy"] == c["exitWhy"]


# ------------------------------------------------------------------ output contract
def test_payload_contract_and_json_safe():
    p = _ft_paths("A", 3, 7)
    D = _data({**p, **_fillers()}, {"FT_A": list(p)})
    pl = T.payload(D, 50)
    s = json.dumps(pl, allow_nan=False)                      # no NaN / inf anywhere
    pl = json.loads(s)
    assert pl["schema"] == 1 and pl["session"] == DATES[50] and "defs" in pl and "themes" in pl
    th = pl["themes"]["sub:FT_A"]
    for k in ("lens", "name", "n", "members", "followThroughRate", "ftN", "tag", "breadthThrust", "coCoil", "rrg", "preRotation",
              "earlyTurnTailwind", "silentSurge", "exitMode", "exitWhy", "exitPressure"):
        assert k in th
    for k in ("sym", "role", "rankDelta5", "stage", "laggardSpikeVeto", "exitMode", "exitWhy"):
        assert k in th["members"][0]
    ep = th["exitPressure"]
    assert ep["state"] in ("NONE", "EASING", "ROLLING_OVER") and ep["of"] == 4
    assert set(ep) >= {"state", "on", "of", "labels", "rrg", "breadth", "followThrough", "leader"}
    for k, v in pl["evidence"].items():
        assert v.startswith("PROMISING (IC t 2.96 pooled)") if k == "followThroughRate" else v.startswith("UNTESTED")
    assert set(pl["defs"]) >= {"followThroughRate", "breadthThrust", "coCoil", "preRotation", "silentSurge", "exitMode", "exitPressure"}


def test_membership_is_cluster_radars():
    import cluster_radar as CR
    p = _ft_paths("A", 3, 7)
    themes = [dict(id="mix", name="Mix", subs=["FT_A"], inds=[], symbols=["F00"], exclude_symbols=["A0"])]
    D = T.Data(_frames({**p, **_fillers()}), _tax({"FT_A": list(p)}), themes, etfs={"ZZETF"})
    assert "A0" not in D.groups["super:mix"]["members"] and "F00" in D.groups["super:mix"]["members"] and "A1" in D.groups["super:mix"]["members"]
    shim = CR.Radar.__new__(CR.Radar)
    assert callable(getattr(shim, "_static_groups"))


# ------------------------------------------------------------------ real data replay (sugar / dairy / tea)
def _store_ok():
    return os.path.exists(os.path.join(HERE, ".bhav_wide", "meta.json")) and os.path.exists(os.path.join(ROOT, "web", "public", "data", "today_slice.json"))


@pytest.fixture(scope="module")
def real():
    if not _store_ok():
        pytest.skip("bhav store not present")
    return T.load_data(upto="2026-10-23")


def test_real_replay_sugar_case(real):
    D = real
    rep = T.replay(D, "2026-09-14", "2026-10-23", T.SUGAR_IDS)
    ff = T.first_fires(rep)
    ff_window = T.first_fires({d: v for d, v in rep.items() if "2026-10-08" <= d <= "2026-10-23"})
    print("\nFIRST FIRES from 2026-09-14 (cluster_radar EMERGING for the Oct wave: 2026-10-13):")
    for gid, r in ff.items():
        print(" ", gid, r)
    print("FIRST FIRES inside 2026-10-08..10-23:")
    for gid, r in ff_window.items():
        print(" ", gid, r)
    assert set(rep) and all(set(v) <= set(T.SUGAR_IDS) for v in rep.values())
    assert "sub:Sugar" in ff and "super:agri_rural_staples" in ff
    # every session in the window produced a result for the sugar sub-industry (>= 5 liquid members)
    assert all(rep[d]["sub:Sugar"] is not None for d in rep)


def test_real_build_writes_clean_json(real, tmp_path):
    out = tmp_path / "theme_tells.json"
    pl = T.build(session="2026-10-23", out=str(out), D=real)
    raw = out.read_text(encoding="utf-8")
    back = json.loads(raw, parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))   # NaN / Infinity would raise
    assert back["session"] == "2026-10-23" and len(back["themes"]) == pl["dataQuality"]["themesScored"] > 20
    assert all(t["n"] >= T.MIN_MEMBERS for t in back["themes"].values())
    assert back["evidence"]["followThroughRate"] == "PROMISING (IC t 2.96 pooled)"
    assert all(t["exitPressure"]["state"] in ("NONE", "EASING", "ROLLING_OVER") for t in back["themes"].values())


def test_real_replay_exit_pressure_sugar():
    """Replay 2026-10-08..2026-10-26 on the sessions the store actually has. Prints the first EASING / ROLLING_OVER / FAST dates.
    Does not assert those dates: the thresholds are untested and the report has to stay honest if Sugar is late or never flips."""
    if not _store_ok():
        pytest.skip("bhav store not present")
    D = T.load_data(upto="2026-10-26")
    have = [d for d in D.dates if "2026-10-08" <= d <= "2026-10-26"]
    print("\nSUGAR EXIT sessions in 2026-10-08..2026-10-26:", have, "store ends", D.dates[-1])
    rep = T.replay(D, "2026-10-08", "2026-10-26", ("sub:Sugar",))
    first = {"EASING": None, "ROLLING_OVER": None, "FAST": None}
    seen = 0
    for d in sorted(rep):
        v = rep[d].get("sub:Sugar")
        if not v:
            print(d, "sub:Sugar", None)
            continue
        seen += 1
        ep = v["exitPressure"]
        flags = (ep["rrg"]["on"], ep["breadth"]["on"], ep["followThrough"]["on"], ep["leader"]["on"])
        assert ep["state"] in ("NONE", "EASING", "ROLLING_OVER") and ep["of"] == 4
        assert ep["on"] == sum(1 for f in flags if f)
        # `on` and the signs are today's raw reading; `state` is the two-session settled one the members read.
        raw = ep["rawState"]
        assert raw == ("ROLLING_OVER" if ep["on"] >= 2 else "EASING" if ep["on"] == 1 else "NONE")
        assert ep["changed"] == (ep["prevState"] is None or ep["state"] != ep["prevState"])
        if ep["state"] == "ROLLING_OVER":
            assert v["exitMode"] == "FAST"
        elif ep["state"] == "EASING":
            assert v["exitMode"] == ("FAST" if v["tag"] == "FADE_PRONE" else "TIGHTEN")
        else:
            if v["tag"] == "FADE_PRONE":
                assert v["exitMode"] == "FAST"
            elif v["tag"] == "TRENDING" and v["breadthThrust"]["fired"]:
                assert v["exitMode"] == "LET_RUN"
            else:
                assert v["exitMode"] == "NORMAL"
        assert v["exitWhy"] and all(m["exitMode"] == v["exitMode"] and m["exitWhy"] == v["exitWhy"] for m in v["members"])
        if ep["state"] == "EASING" and first["EASING"] is None:
            first["EASING"] = d
        if ep["state"] == "ROLLING_OVER" and first["ROLLING_OVER"] is None:
            first["ROLLING_OVER"] = d
        if v["exitMode"] == "FAST" and first["FAST"] is None:
            first["FAST"] = d
        print(d, ep["state"], v["exitMode"], "tag", v["tag"], "hot", ep.get("hot"), "rrg", (v["rrg"] or {}).get("quadrant"), (v["rrg"] or {}).get("heading"),
              "breadth", ep["breadth"]["fromTo"], ep["breadth"].get("dropPts"), ep["breadth"].get("excessPts"),
              "ft", ep["followThrough"].get("rate"), ep["followThrough"].get("baseRate"), ep["followThrough"]["n"],
              "leader", ep["leader"]["sym"], ep["leader"]["on"], ep["leader"].get("excessAdr"), "signs", ep["labels"], "note", ep.get("note"))
    print("FIRST EASING / ROLLING_OVER / FAST", first)
    print("Compare with RRG weakening 2026-10-16 and Cluster Radar EXIT_WATCH 2026-10-22")
    assert have and seen == len(have)


def test_real_exit_pressure_is_theme_specific(real):
    """2026-10-23 must not mark half the market ROLLING_OVER, and Sugar's October run must not be called over before it started."""
    D = real
    assert D.dates[-1] == "2026-10-23"
    themes = T.compute(D, D.n - 1)
    rolling = sorted((gid, v["name"], v["exitPressure"]["hot"], v["exitPressure"]["labels"])
                     for gid, v in themes.items() if v["exitPressure"]["state"] == "ROLLING_OVER")
    easing = sorted(v["name"] for v in themes.values() if v["exitPressure"]["state"] == "EASING")
    print("\nROLLING_OVER", D.dates[-1], len(rolling), "of", len(themes))
    for row in rolling:
        print(" ", row)
    print("EASING", len(easing), easing)
    print("regime", D.regime_by_date.get(D.dates[-1]))
    assert len(rolling) <= 15
    for gid, name, hot, _labels in rolling:
        assert hot, name
        assert themes[gid]["exitPressure"]["eligible"] is True
    if D.regime_by_date.get(D.dates[-1]) == "FLUSH":
        assert all(v["exitPressure"]["note"] == T.EXIT_FLUSH_NOTE for v in themes.values())
    rep = T.replay(D, "2026-09-01", "2026-10-23", ("sub:Sugar", "sub:Dairy Products"))
    sugar_roll, sugar_ease = [], []
    for d in sorted(rep):
        for gid in ("sub:Sugar", "sub:Dairy Products"):
            v = rep[d].get(gid)
            if not v:
                print(d, gid, None)
                continue
            st = v["exitPressure"]["state"]
            print(d, gid, st, v["exitMode"], "hot", v["exitPressure"]["hot"], "signs", v["exitPressure"]["labels"])
            if gid == "sub:Sugar" and "2026-10-09" <= d <= "2026-10-15" and st == "ROLLING_OVER":
                sugar_roll.append(d)
            if gid == "sub:Sugar" and "2026-10-16" <= d <= "2026-10-22" and st in ("EASING", "ROLLING_OVER"):
                sugar_ease.append(d)
    print("SUGAR rolling 10-09..10-15", sugar_roll)
    print("SUGAR easing or rolling 10-16..10-22", sugar_ease)
    assert sugar_roll == []
    assert sugar_ease
