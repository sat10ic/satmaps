"""Round-3 exit simulator tests: hand-computed fixtures per version x state, plus refusals. Synthetic only."""
from __future__ import annotations

import numpy as np
import pytest

from tools.testlab.polykit import exits

GE50 = (0.001, 0.0015)


def _arr(rows):
    return np.array([rows], dtype=float)


def _run(leg, O, H, L, C, ema21=None, ema10=None, sma50=None, ema5=None, entry=10.0, stop=9.0, adr=1.0):
    K = len(O)
    O, H, L, C = _arr(O), _arr(H), _arr(L), _arr(C)
    ones = np.full((1, K), 1.0)
    trails = {"EMA10": _arr(ema10) if ema10 is not None else ones * 11.0,
              "EMA21": _arr(ema21) if ema21 is not None else ones * 10.5,
              "SMA50": _arr(sma50) if sma50 is not None else ones * 10.5}
    if ema5 is not None:
        trails["EMA5"] = _arr(ema5)
    return exits.simulate_leg(leg, np.array([entry]), np.array([entry]), np.array([stop]), np.array([adr]),
                              np.array([GE50[0]]), np.array([GE50[1]]), O, H, L, C, trails, K)


def _leg_teacher_2r(state):
    return exits.leg_for("poly_be_teacher_2r", state)


# ------------------------------------------------------------------ version refusals and support
def test_all_three_named_versions_are_simulable_in_round_4():
    for vid in ("legacy_be1r", "poly_default", "poly_be_teacher_2r"):
        assert exits.version_support(vid) == {"CHOPPY": [], "EXPANDING": []}, vid
        exits.leg_for(vid, "CHOPPY")
        exits.leg_for(vid, "EXPANDING")
    with pytest.raises(KeyError):
        exits.version_support("nope")


def test_unknown_trail_or_partial_is_refused():
    bad = dict(partial="R9", frac=0.5, be=None, trail="EMA10", trims=(), close_rule="ONE")
    assert any("partial" in r for r in exits.leg_support(bad, "ONE"))
    bad2 = dict(partial=None, frac=0.0, be=None, trail="VWAP", trims=(), close_rule="ONE")
    assert any("trail" in r for r in exits.leg_support(bad2, "ONE"))


# ------------------------------------------------------------------ poly_be_teacher_2r CHOPPY
def test_teacher_2r_choppy_partial_then_breakeven_stop():
    # entry 10, stop 9 (1R). Day 1 high 12.2 takes the R2 partial (frac 0.5) at 12.0; breakeven arms; day 3 low 9.5 stops the rest at 10.
    leg = _leg_teacher_2r("CHOPPY")
    assert leg["frac"] == 0.5 and leg["be"] == "AFTER_PARTIAL" and leg["trail"] == "EMA10"
    r = _run(leg, O=[10.0, 12.1, 11.8], H=[12.2, 12.4, 12.0], L=[9.9, 11.9, 9.5], C=[12.0, 12.0, 11.0], ema10=[11, 11, 11])
    assert r["partial_taken"][0]
    assert r["exit_kind"][0] == 1 and r["exit_day"][0] == 3
    assert r["grossR"][0] == pytest.approx(1.0)
    # costs: buy 0.001*10 = 0.01; sells 0.5*0.0015*12 + 0.5*0.0015*10 = 0.0165 -> net 0.9735
    assert r["netR"][0] == pytest.approx(1.0 - 0.01 - 0.0165)


def test_teacher_2r_choppy_stop_first_on_partial_bar():
    # day 1 high takes the partial level but the low breaks the stop on the same bar: stop first, no partial
    leg = _leg_teacher_2r("CHOPPY")
    r = _run(leg, O=[10.0], H=[12.5], L=[8.9], C=[9.2], ema10=[11])
    assert not r["partial_taken"][0]
    assert r["exit_kind"][0] == 1 and r["grossR"][0] == pytest.approx(-1.0)


def test_teacher_2r_choppy_gap_at_open_from_day_two():
    leg = _leg_teacher_2r("CHOPPY")
    r = _run(leg, O=[10.0, 8.5], H=[10.1, 9.0], L=[9.9, 8.4], C=[10.0, 8.6], ema10=[11, 11])
    assert r["exit_kind"][0] == 2 and r["exit_day"][0] == 2
    assert r["grossR"][0] == pytest.approx(-1.5)


def test_teacher_2r_choppy_ema10_one_close_rule_exits_next_open():
    leg = _leg_teacher_2r("CHOPPY")
    # no partial (high under 12). Closes 10.8 and 10.8 are under EMA10 11 on days 1-2 -> pending after day 2 -> exit at day 3 open 10.9
    r = _run(leg, O=[10.0, 10.5, 10.9], H=[10.5, 10.9, 11.0], L=[9.9, 10.4, 10.8], C=[10.8, 10.8, 10.9], ema10=[11, 11, 11])
    assert r["exit_kind"][0] == 4 and r["exit_day"][0] == 3
    assert r["grossR"][0] == pytest.approx(0.9)


# ------------------------------------------------------------------ poly_be_teacher_2r EXPANDING
def test_teacher_2r_expanding_partial_then_numeric_breakeven():
    # frac 1/3 at R2 (12.0); high 12.6 arms the 2.5R breakeven at 12.5; day 2 low 9.95 stops the rest at entry 10
    leg = _leg_teacher_2r("EXPANDING")
    assert leg["frac"] == pytest.approx(1 / 3) and leg["be"] == 2.5 and leg["trail"] == "EMA21"
    r = _run(leg, O=[10.0, 12.4], H=[12.6, 12.5], L=[9.9, 9.95], C=[12.5, 10.2], ema21=[10.5, 10.5])
    assert r["partial_taken"][0] and r["exit_kind"][0] == 1 and r["exit_day"][0] == 2
    assert r["grossR"][0] == pytest.approx((1 / 3) * 2.0)
    net = (1 / 3) * 2.0 - 0.01 - (1 / 3 * 0.0015 * 12.0 + 2 / 3 * 0.0015 * 10.0)
    assert r["netR"][0] == pytest.approx(net)


# ------------------------------------------------------------------ other legs and rules (hand fixtures)
def test_r1_or_5pct_partial_uses_the_nearer_trigger():
    leg = dict(partial="R1_OR_5PCT", frac=0.5, be=None, trail="EMA21", trims=(), close_rule="ONE")
    # entry 10, risk 1: min(11, 10.5) = 10.5; high 10.6 takes half at 10.5; hard close at 10.0 for the rest -> gross 0.25
    r = _run(leg, O=[10.0], H=[10.6], L=[9.9], C=[10.0], ema21=[10.5])
    assert r["partial_taken"][0] and r["grossR"][0] == pytest.approx(0.25)
    assert r["exit_kind"][0] == 6


def test_r55_two_closes_under_ema21_exits_next_open():
    leg = dict(partial=None, frac=0.0, be=None, trail="EMA21", trims=(), close_rule="R55")
    # closes 10.2 and 10.1 are both under EMA21 10.5 -> pending after day 2 -> exit at day 3 open 10.05
    r = _run(leg, O=[10.0, 10.0, 10.05, 9.9], H=[10.1, 10.1, 10.15, 10.0], L=[9.9, 9.9, 9.95, 9.8], C=[10.2, 10.1, 10.0, 9.9],
             ema21=[10.5] * 4)
    assert r["exit_kind"][0] == 4 and r["exit_day"][0] == 3
    assert r["grossR"][0] == pytest.approx(0.05)


def test_r81_needs_the_prior_low_break_too():
    leg = dict(partial=None, frac=0.0, be=None, trail="EMA21", trims=(), close_rule="R81")
    # two closes under EMA21 but the second close does not break the prior low (9.6): no pending, hard close at day 4
    r = _run(leg, O=[10.0, 10.0, 10.0, 10.0], H=[10.1] * 4, L=[9.9, 9.6, 9.7, 9.7], C=[10.2, 10.1, 10.1, 10.1], ema21=[10.5] * 4)
    assert r["exit_kind"][0] == 6 and r["exit_day"][0] == 4


def test_adr_stretch_trim_at_close_then_hard_close():
    leg = dict(partial=None, frac=0.0, be=None, trail="EMA21", trims=("ADR_STRETCH",), close_rule="ONE")
    # day 1 close 12.5 is 2.5 above EMA21 10 (>= 2 ADR with adr 1): trim a third at 12.5; day 2 hard close 12.4 for the rest
    r = _run(leg, O=[10.0, 12.5], H=[12.6, 12.6], L=[9.9, 12.4], C=[12.5, 12.4], ema21=[10.0, 10.0], adr=1.0)
    f = exits.trim_frac("ADR_STRETCH")
    assert r["trim_taken"][0]
    assert r["grossR"][0] == pytest.approx(f * 2.5 + (1 - f) * 2.4)


def test_gap_day_one_is_not_a_gap_rule():
    # day 1 open below the stop: the entry bar has no gap rule here (entry is the day-1 open, validated by the caller)
    leg = dict(partial=None, frac=0.0, be=None, trail="EMA21", trims=(), close_rule="ONE")
    r = _run(leg, O=[10.0], H=[10.1], L=[9.9], C=[10.0], ema21=[10.5])
    assert r["exit_kind"][0] == 6
