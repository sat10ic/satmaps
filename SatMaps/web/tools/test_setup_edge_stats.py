"""setup_edge_stats: win rate, net mean R with a bootstrap CI, and n for the SETUPS chart (replaces the stop-saturated median).

Cross-checks the net R against snipe_ledger._exit, the forward ledger's own cost arithmetic (a second route to the same number).
Synthetic trades only. Run: python -m pytest -p no:cacheprovider --basetemp design/agent_briefs/_pyt_vizdata web/tools/test_setup_edge_stats.py -q
"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import setup_edge_stats as ES  # noqa: E402
import snipe_ledger as LEDGER  # noqa: E402


def test_the_old_median_was_minus_one_for_a_stop_saturated_sample_and_the_new_mean_is_not():
    # 6 of 10 trades stopped at -1R, the rest scattered: the median is pinned to the stop, the mean is not
    rs = [-1, -1, -1, -1, -1, -1, 0.4, 2.0, -0.3, 1.5]
    values = [float(x) for x in rs]
    s = sorted(values)
    assert s[len(s) // 2] == -1.0                                    # the old median: the stop itself
    mean, ci = ES.mean_ci95(values)
    assert mean == pytest.approx(sum(values) / len(values), abs=1e-3)
    assert ci[0] < mean < ci[1]


def test_win_rate_counts_values_at_or_above_one_r_over_all_trades():
    assert ES.win_rate_pct([1.0, 0.99, 2.5, -1.0]) == 50            # 1.0 counts (at or above); 0.99 does not
    assert ES.win_rate_pct([]) is None
    assert ES.win_rate_pct([0.2, 0.3, 0.4]) == 0


def test_mean_ci_is_deterministic_for_a_fixed_seed_and_brackets_the_mean():
    vals = [0.5, -1.0, 1.2, -1.0, 0.0, 2.0, -0.4, 0.8]
    a = ES.mean_ci95(vals)
    b = ES.mean_ci95(vals)
    assert a == b
    assert a[0] == pytest.approx(sum(vals) / len(vals), abs=1e-3)
    assert a[1][0] <= a[0] <= a[1][1]


def test_mean_ci_edge_cases_are_none_not_zero():
    assert ES.mean_ci95([]) == (None, None)
    assert ES.mean_ci95([0.7]) == (0.7, None)                         # one trade: no interval
    assert ES.mean_ci95([float('nan'), None, True, 1.0]) == (1.0, None)  # non-numeric and non-finite values are dropped


def test_net_r_matches_the_forward_ledger_cost_arithmetic_for_each_tier():
    entry, stop = 100.0, 95.0
    for tier in ('ge50cr', '10to50cr', 'lt10cr'):
        cb, cs = LEDGER.tier_costs(tier)
        for gross in (-1.0, 0.0, 1.0, 2.5):
            price = entry + gross * (entry - stop)
            ledger_net = LEDGER._exit('mark', 15, price, entry, entry - stop, liquidity_tier=tier)['netR']
            assert ES.net_r(gross, entry, stop, cb, cs) == pytest.approx(ledger_net, abs=1e-4), (tier, gross)


def test_net_r_is_below_gross_by_a_positive_cost_and_is_none_for_no_risk():
    cb, cs = LEDGER.tier_costs('ge50cr')
    assert ES.net_r(1.0, 100.0, 95.0, cb, cs) < 1.0
    assert ES.net_r(1.0, 100.0, 100.0, cb, cs) is None


def test_a_stopped_trade_nets_to_minus_one_r_plus_costs_on_the_stop_price():
    cb, cs = LEDGER.tier_costs('ge50cr')
    # exit at the 95 stop: gross -1.0R, cost (0.10% * 100 + 0.15% * 95) / 5 = 0.0485R
    assert ES.net_r(-1.0, 100.0, 95.0, cb, cs) == pytest.approx(-1.0485, abs=1e-4)
