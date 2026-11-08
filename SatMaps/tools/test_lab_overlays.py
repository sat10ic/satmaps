"""
Hand-built sequence tests for tools/lab_overlays.py (SatMaps rows 41/42/46/48/52).
Run: python tools/test_lab_overlays.py
"""

import sys
import traceback

import pandas as pd

from lab_overlays import (
    apply_backtest_haircut,
    circuit_breaker,
    equity_metrics,
    focus_caps,
    portfolio_heat_cap,
    risk_capital_maxpain,
    sizing_matrix,
)

FAILURES = []
PASSES = 0


def check(name, cond, detail=""):
    global PASSES
    if cond:
        PASSES += 1
    else:
        FAILURES.append(f"{name}: {detail}")


def d(s):
    return pd.Timestamp(s)


def base_trades(rows):
    """rows: list of (symbol, entry, exit, r_net, family, regime, style)"""
    return pd.DataFrame(
        rows,
        columns=["symbol", "entry_date", "exit_date", "r_net", "family", "regime", "style"],
    )


# ===========================================================================
# Row 41: circuit breaker
# ===========================================================================
def test_circuit_breaker_streak_lock_and_release():
    # 3 losses in a row (closing on d2,d3,d4), each 1-day trades. Next entries
    # d5..d9 should be locked for cooldown_sessions=3 sessions, then release.
    rows = [
        ("A", d("2024-01-01"), d("2024-01-02"), -1.0, "EP", "BULL", "E1"),
        ("B", d("2024-01-02"), d("2024-01-03"), -1.0, "EP", "BULL", "E1"),
        ("C", d("2024-01-03"), d("2024-01-04"), -1.0, "EP", "BULL", "E1"),
        # decision points after the 3rd loss becomes known (exit 01-04)
        ("D", d("2024-01-05"), d("2024-01-06"), 2.0, "EP", "BULL", "E1"),  # should be locked
        ("E", d("2024-01-06"), d("2024-01-07"), 2.0, "EP", "BULL", "E1"),  # locked
        ("F", d("2024-01-08"), d("2024-01-09"), 2.0, "EP", "BULL", "E1"),  # should release
    ]
    tr = base_trades(rows)
    out = circuit_breaker(tr, loss_streak_n=3, cooldown_sessions=3)
    by_sym = out.set_index("symbol")
    check(
        "cb_lock_engages_after_3rd_loss",
        by_sym.loc["D", "size_mult"] == 0.0,
        f"D size_mult={by_sym.loc['D','size_mult']}",
    )
    check(
        "cb_stays_locked_mid_cooldown",
        by_sym.loc["E", "size_mult"] == 0.0,
        f"E size_mult={by_sym.loc['E','size_mult']}",
    )
    check(
        "cb_releases_after_cooldown",
        by_sym.loc["F", "size_mult"] == 1.0,
        f"F size_mult={by_sym.loc['F','size_mult']}",
    )
    check(
        "cb_win_resets_streak",
        by_sym.loc["F", "consecutive_losses_before"] == 0,
        f"F streak={by_sym.loc['F','consecutive_losses_before']}",
    )


def test_circuit_breaker_daily_loss_stop():
    rows = [
        ("A", d("2024-02-01"), d("2024-02-01"), -1.5, "EP", "BULL", "E1"),
        ("B", d("2024-02-01"), d("2024-02-01"), -1.5, "EP", "BULL", "E1"),
        # both A and B exit same day 02-01 with combined -3.0R; a same-day
        # decision (C) cannot yet know either exit (no-look-ahead: exit must
        # be strictly before entry date) so C should NOT be locked.
        ("C", d("2024-02-01"), d("2024-02-02"), 1.0, "EP", "BULL", "E1"),
        # D enters 02-02, strictly after both A/B exits -> daily stop known -> locked
        ("D", d("2024-02-02"), d("2024-02-03"), 1.0, "EP", "BULL", "E1"),
    ]
    tr = base_trades(rows)
    out = circuit_breaker(tr, loss_streak_n=99, cooldown_sessions=2, daily_loss_stop_r=-2.0)
    by_sym = out.set_index("symbol")
    check(
        "cb_no_lookahead_same_day_exit",
        by_sym.loc["C", "size_mult"] == 1.0,
        f"C size_mult={by_sym.loc['C','size_mult']}",
    )
    check(
        "cb_daily_loss_stop_triggers_next_session",
        by_sym.loc["D", "size_mult"] == 0.0,
        f"D size_mult={by_sym.loc['D','size_mult']}",
    )


# ===========================================================================
# Row 42: sizing matrix
# ===========================================================================
def test_sizing_matrix_cold_to_hot_transition():
    capital = 100_000.0
    risk_pct = 0.01
    # 5 losses in a row (1% risk each) -> DD ~5% and 5/5 last-5 losses -> cold
    # then 5 big wins -> equity recovers to a new peak, then a run of wins
    # inside hot_lookback should trip 'hot' while near the new peak.
    rows = []
    day = 1
    for i in range(5):
        rows.append(("L%d" % i, d(f"2024-03-{day:02d}"), d(f"2024-03-{day+1:02d}"), -1.0, "EP", "BULL", "E1"))
        day += 2
    # decision point right after 5 losses -> should be cold
    rows.append(("COLD_CHECK", d(f"2024-03-{day:02d}"), d(f"2024-03-{day+1:02d}"), 3.0, "EP", "BULL", "E1"))
    day += 2
    for i in range(5):
        rows.append(("W%d" % i, d(f"2024-03-{day:02d}"), d(f"2024-03-{day+1:02d}"), 3.0, "EP", "BULL", "E1"))
        day += 2
    rows.append(("HOT_CHECK", d(f"2024-03-{day:02d}"), d(f"2024-03-{day+1:02d}"), 1.0, "EP", "BULL", "E1"))
    tr = base_trades(rows)
    out = sizing_matrix(
        tr,
        cold_dd_pct=3.0,
        cold_loss_n=3,
        hot_within_pct=1.0,
        hot_win_n=3,
        cold_mult=0.5,
        hot_mult_cap=2.0,
        risk_pct=risk_pct,
        capital=capital,
    )
    by_sym = out.set_index("symbol")
    check(
        "sizing_cold_after_loss_streak",
        by_sym.loc["COLD_CHECK", "sizing_state"] == "cold" and by_sym.loc["COLD_CHECK", "size_mult"] == 0.5,
        f"state={by_sym.loc['COLD_CHECK','sizing_state']} mult={by_sym.loc['COLD_CHECK','size_mult']}",
    )
    check(
        "sizing_hot_after_win_streak_near_peak",
        by_sym.loc["HOT_CHECK", "sizing_state"] == "hot" and by_sym.loc["HOT_CHECK", "size_mult"] == 2.0,
        f"state={by_sym.loc['HOT_CHECK','sizing_state']} mult={by_sym.loc['HOT_CHECK','size_mult']}",
    )


def test_sizing_matrix_no_top_grade_when_cold():
    capital = 100_000.0
    rows = []
    day = 1
    for i in range(3):
        rows.append(("L%d" % i, d(f"2024-04-{day:02d}"), d(f"2024-04-{day+1:02d}"), -1.0, "EP", "BULL", "E1"))
        day += 2
    rows.append(("TOPGRADE", d(f"2024-04-{day:02d}"), d(f"2024-04-{day+1:02d}"), 3.0, "TOP", "BULL", "E1"))
    tr = base_trades(rows)
    out = sizing_matrix(
        tr,
        cold_loss_n=3,
        capital=capital,
        top_grade_col="family",
        top_grade_values=("TOP",),
    )
    by_sym = out.set_index("symbol")
    check(
        "sizing_top_grade_skipped_when_cold",
        by_sym.loc["TOPGRADE", "size_mult"] == 0.0,
        f"mult={by_sym.loc['TOPGRADE','size_mult']}",
    )


# ===========================================================================
# Row 46: focus caps
# ===========================================================================
def test_focus_caps_daily_and_weekly():
    # 3 entries on the same Monday with daily_cap=2 -> 3rd skipped
    rows = [
        ("A", d("2024-05-06"), d("2024-05-10"), 1.0, "EP", "BULL", "E1"),  # Mon
        ("B", d("2024-05-06"), d("2024-05-10"), 1.0, "EP", "BULL", "E1"),
        ("C", d("2024-05-06"), d("2024-05-10"), 1.0, "EP", "BULL", "E1"),
    ]
    tr = base_trades(rows)
    out = focus_caps(tr, daily_cap=2, weekly_cap=15)
    by_sym = out.set_index("symbol")
    check(
        "focus_daily_cap_admits_first_two",
        by_sym.loc["A", "size_mult"] == 1.0 and by_sym.loc["B", "size_mult"] == 1.0,
        f"A={by_sym.loc['A','size_mult']} B={by_sym.loc['B','size_mult']}",
    )
    check(
        "focus_daily_cap_skips_third",
        by_sym.loc["C", "size_mult"] == 0.0 and by_sym.loc["C", "focus_reason"] == "daily_cap",
        f"C mult={by_sym.loc['C','size_mult']} reason={by_sym.loc['C','focus_reason']}",
    )

    # weekly cap: 4 entries spread across one week (Mon-Thu), cap=3
    rows2 = [
        ("W1", d("2024-05-06"), d("2024-05-20"), 1.0, "EP", "BULL", "E1"),
        ("W2", d("2024-05-07"), d("2024-05-20"), 1.0, "EP", "BULL", "E1"),
        ("W3", d("2024-05-08"), d("2024-05-20"), 1.0, "EP", "BULL", "E1"),
        ("W4", d("2024-05-09"), d("2024-05-20"), 1.0, "EP", "BULL", "E1"),
    ]
    tr2 = base_trades(rows2)
    out2 = focus_caps(tr2, daily_cap=5, weekly_cap=3)
    by_sym2 = out2.set_index("symbol")
    check(
        "focus_weekly_cap_skips_fourth",
        by_sym2.loc["W4", "size_mult"] == 0.0 and by_sym2.loc["W4", "focus_reason"] == "weekly_cap",
        f"W4 mult={by_sym2.loc['W4','size_mult']} reason={by_sym2.loc['W4','focus_reason']}",
    )


# ===========================================================================
# Row 48: portfolio heat cap
# ===========================================================================
def test_portfolio_heat_cap_skips_over_budget():
    # stop_pct=5 flat, heat_cap=12 -> at most 2 positions (2*5=10 <=12, 3rd -> 15>12)
    rows = [
        ("A", d("2024-06-01"), d("2024-06-10"), 1.0, "EP", "BULL", "E1"),
        ("B", d("2024-06-02"), d("2024-06-11"), 1.0, "EP", "BULL", "E1"),
        ("C", d("2024-06-03"), d("2024-06-12"), 1.0, "EP", "BULL", "E1"),  # should breach cap
        # D enters after A exits (06-10) -> heat frees up -> should be admitted
        ("D", d("2024-06-15"), d("2024-06-20"), 1.0, "EP", "BULL", "E1"),
    ]
    tr = base_trades(rows)
    out = portfolio_heat_cap(tr, heat_cap_pct=12.0, stop_pct=5.0, mode="skip")
    by_sym = out.set_index("symbol")
    check(
        "heat_admits_within_budget",
        by_sym.loc["A", "size_mult"] == 1.0 and by_sym.loc["B", "size_mult"] == 1.0,
        f"A={by_sym.loc['A','size_mult']} B={by_sym.loc['B','size_mult']}",
    )
    check(
        "heat_skips_when_over_cap",
        by_sym.loc["C", "size_mult"] == 0.0 and by_sym.loc["C", "heat_reason"] == "heat_cap",
        f"C mult={by_sym.loc['C','size_mult']} reason={by_sym.loc['C','heat_reason']}",
    )
    check(
        "heat_frees_up_after_exit",
        by_sym.loc["D", "size_mult"] == 1.0,
        f"D mult={by_sym.loc['D','size_mult']}",
    )


def test_portfolio_heat_cap_scale_mode():
    rows = [
        ("A", d("2024-07-01"), d("2024-07-10"), 1.0, "EP", "BULL", "E1"),
        ("B", d("2024-07-02"), d("2024-07-11"), 1.0, "EP", "BULL", "E1"),  # partial headroom only
    ]
    tr = base_trades(rows)
    out = portfolio_heat_cap(tr, heat_cap_pct=8.0, stop_pct=5.0, mode="scale")
    by_sym = out.set_index("symbol")
    check(
        "heat_scale_full_first",
        by_sym.loc["A", "size_mult"] == 1.0,
        f"A={by_sym.loc['A','size_mult']}",
    )
    check(
        "heat_scale_partial_second",
        0.0 < by_sym.loc["B", "size_mult"] < 1.0,
        f"B={by_sym.loc['B','size_mult']}",
    )


# ===========================================================================
# Row 52: haircut math
# ===========================================================================
def test_backtest_haircut_math():
    rows = [
        ("A", d("2024-08-01"), d("2024-08-02"), 2.0, "EP", "BULL", "E1"),
        ("B", d("2024-08-02"), d("2024-08-03"), 2.0, "EP", "BULL", "E1"),
        ("C", d("2024-08-03"), d("2024-08-04"), 2.0, "EP", "BULL", "E1"),
        ("D", d("2024-08-04"), d("2024-08-05"), 2.0, "EP", "BULL", "E1"),
        ("E", d("2024-08-05"), d("2024-08-06"), -1.0, "EP", "BULL", "E1"),
    ]
    tr = base_trades(rows)
    tr["size_mult"] = 1.0
    tr["r_weighted"] = tr["r_net"]
    out = apply_backtest_haircut(tr, haircut_winrate_pp=20.0, haircut_payoff_pct=25.0, seed=1)
    # win rate before = 4/5 = 0.8; haircut 20pp -> target 0.6 -> flip 1 winner (round(0.2*5)=1)
    check(
        "haircut_flips_expected_count",
        out["haircut_flipped"].sum() == 1,
        f"flips={out['haircut_flipped'].sum()}",
    )
    remaining_winners = out[(out["r_weighted_haircut"] > 0)]
    check(
        "haircut_shrinks_remaining_winners_25pct",
        all(abs(v - 2.0 * 0.75) < 1e-9 for v in remaining_winners["r_weighted_haircut"]),
        f"winners={remaining_winners['r_weighted_haircut'].tolist()}",
    )
    flipped_row = out[out["haircut_flipped"]]
    check(
        "haircut_flipped_winner_becomes_negative",
        (flipped_row["r_weighted_haircut"] < 0).all(),
        f"flipped_vals={flipped_row['r_weighted_haircut'].tolist()}",
    )


def test_risk_capital_maxpain_floor():
    tr = base_trades(
        [
            ("A", d("2024-09-01"), d("2024-09-05"), -3.0, "EP", "BULL", "E1"),  # big loss, should be floored
            ("B", d("2024-09-01"), d("2024-09-05"), -0.2, "EP", "BULL", "E1"),  # small loss, untouched
        ]
    )
    tr["size_mult"] = 1.0
    out = risk_capital_maxpain(tr, risk_pct=0.01, capital=100_000.0, risk_capital_frac=1.0, max_pain_pct=0.01)
    by_sym = out.set_index("symbol")
    check(
        "maxpain_floors_big_loss",
        by_sym.loc["A", "max_pain_triggered"] and by_sym.loc["A", "r_weighted"] > -3.0,
        f"A triggered={by_sym.loc['A','max_pain_triggered']} r_weighted={by_sym.loc['A','r_weighted']}",
    )
    check(
        "maxpain_leaves_small_loss_untouched",
        (not by_sym.loc["B", "max_pain_triggered"]) and by_sym.loc["B", "r_weighted"] == -0.2,
        f"B triggered={by_sym.loc['B','max_pain_triggered']} r_weighted={by_sym.loc['B','r_weighted']}",
    )
    # floor should equal -1% of risk_capital expressed back in R: -(0.01*100000)/(0.01*100000*1.0) = -1.0R
    check(
        "maxpain_floor_value_is_minus_1R",
        abs(by_sym.loc["A", "r_weighted"] - (-1.0)) < 1e-9,
        f"A r_weighted={by_sym.loc['A','r_weighted']}",
    )


# ===========================================================================
# Cross-cutting: no-look-ahead with a genuinely overlapping trade
# ===========================================================================
def test_no_lookahead_overlapping_trade_does_not_leak():
    # X opens 01-01 and doesn't exit (i.e. its outcome resolves) until 01-20 --
    # long after Y's decision on 01-05. Even though X's own r_net is a huge
    # loss, Y (decided on 01-05, well before X's exit) must NOT be affected by
    # X's eventual outcome. Z (decided 01-21, after X exits) MUST be affected.
    rows = [
        ("X", d("2024-01-01"), d("2024-01-20"), -5.0, "EP", "BULL", "E1"),  # huge loss, resolves late
        ("Y", d("2024-01-05"), d("2024-01-06"), 1.0, "EP", "BULL", "E1"),  # decided before X resolves
        ("Z", d("2024-01-21"), d("2024-01-22"), 1.0, "EP", "BULL", "E1"),  # decided after X resolves
    ]
    tr = base_trades(rows)
    # loss_streak_n=1 means ANY known loss locks immediately -> trivial detector
    # of whether X's loss leaked into Y's decision.
    out = circuit_breaker(tr, loss_streak_n=1, cooldown_sessions=30)
    by_sym = out.set_index("symbol")
    check(
        "no_lookahead_overlapping_trade_Y_unaffected",
        by_sym.loc["Y", "size_mult"] == 1.0,
        f"Y size_mult={by_sym.loc['Y','size_mult']} (X had not exited yet as of Y's entry)",
    )
    check(
        "no_lookahead_overlapping_trade_Z_locked_after_X_resolves",
        by_sym.loc["Z", "size_mult"] == 0.0,
        f"Z size_mult={by_sym.loc['Z','size_mult']} (X's loss should be known by now)",
    )


# ===========================================================================
# equity_metrics smoke
# ===========================================================================
def test_equity_metrics_basic():
    rows = [
        ("A", d("2024-01-01"), d("2024-01-05"), 2.0, "EP", "BULL", "E1"),
        ("B", d("2024-02-01"), d("2024-02-05"), -1.0, "EP", "BULL", "E1"),
        ("C", d("2024-03-01"), d("2024-03-05"), 1.0, "EP", "BULL", "E1"),
    ]
    tr = base_trades(rows)
    tr["size_mult"] = 1.0
    tr["r_weighted"] = tr["r_net"]
    m = equity_metrics(tr, risk_pct=0.01, capital=100_000.0)
    check("equity_metrics_total_r", abs(m["total_r"] - 2.0) < 1e-9, f"total_r={m['total_r']}")
    check("equity_metrics_trades_taken", m["trades_taken"] == 3, f"taken={m['trades_taken']}")
    check("equity_metrics_trades_skipped", m["trades_skipped"] == 0, f"skipped={m['trades_skipped']}")
    check(
        "equity_metrics_final_equity",
        abs(m["final_equity"] - (100_000.0 + 2.0 * 1000)) < 1e-6,
        f"final_equity={m['final_equity']}",
    )


def run_all():
    tests = [v for k, v in list(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        try:
            t()
        except Exception:
            FAILURES.append(f"{t.__name__}: EXCEPTION\n{traceback.format_exc()}")
    print(f"PASSED {PASSES} checks")
    if FAILURES:
        print(f"FAILED {len(FAILURES)} checks:")
        for f in FAILURES:
            print(" -", f)
        sys.exit(1)
    else:
        print("ALL OK")


if __name__ == "__main__":
    run_all()
