"""Unit tests for Phase D entries (E1-E3), exits (X1-X7), and tiered slippage costs in snipe_ledger.py,
as well as Wave 4 feature registration in registry.py and feature_registry.json.
(HANDOFF_EDGE_PROVING_2026-10-26.md Section 3).
"""
import numpy as np
import pytest

import registry as REG
import snipe_ledger as SL


# ==============================================================================
# Task 1 Verification: Wave 4 Feature Registry Sync
# ==============================================================================
def test_w4_quant_features_registered():
    expected_ids = [
        'sas10', 'clenow_slope_r2', 'fip63', 'smooth_up_share', 'top3_concentration',
        'max20_adr', 'ivol20', 'connors_rsi2', 'consec_down', 'bandy_limit_price',
        'stock_er15', 'market_er15', 'fo_arb_discount', 'theme_ls_breadth',
        'basket_ignition', 'leader_fired_peers_coiled', 'top_movers_audit'
    ]
    feats = REG.load()
    for fid in expected_ids:
        assert fid in feats, f"Missing feature {fid} from feature_registry.json"
        entry = feats[fid]
        assert entry['status'] == 'UNTESTED'
        assert entry['role'] == 'display'
        assert REG.can_act(fid) is False, f"Untested feature {fid} must not produce ACT"


# ==============================================================================
# Task 2: Liquidity-Tiered Slippage Costs (§3.3)
# ==============================================================================
def test_tier_costs():
    assert SL.tier_costs(None) == (0.0010, 0.0015)
    assert SL.tier_costs('ge50cr') == (0.0010, 0.0015)
    assert SL.tier_costs('flat') == (0.0010, 0.0015)
    assert SL.tier_costs('10to50cr') == (0.0020, 0.0025)
    assert SL.tier_costs('lt10cr') == (0.0035, 0.0040)


def test_resolve_trade_liquidity_tiers():
    # Setup trade with +1R outcome
    entry, stop = 100.0, 90.0  # risk = 10.0
    hi = [105.0, 105.0, 105.0, 105.0, 110.0]
    lo = [95.0, 95.0, 95.0, 95.0, 95.0]
    cl = [102.0, 102.0, 102.0, 102.0, 110.0]

    res_large = SL.resolve_trade(entry, stop, hi, lo, cl, 'hold5', liquidity_tier='ge50cr')
    res_mid = SL.resolve_trade(entry, stop, hi, lo, cl, 'hold5', liquidity_tier='10to50cr')
    res_small = SL.resolve_trade(entry, stop, hi, lo, cl, 'hold5', liquidity_tier='lt10cr')

    # Gross R must be identical: (110 - 100) / 10 = 1.0R
    assert res_large['grossR'] == 1.0
    assert res_mid['grossR'] == 1.0
    assert res_small['grossR'] == 1.0

    # Largecap cost: (0.0010 * 100 + 0.0015 * 110) / 10 = (0.10 + 0.165) / 10 = 0.0265
    assert res_large['costR'] == pytest.approx(0.0265, abs=1e-4)

    # Midcap cost: (0.0020 * 100 + 0.0025 * 110) / 10 = (0.20 + 0.275) / 10 = 0.0475
    assert res_mid['costR'] == pytest.approx(0.0475, abs=1e-4)

    # Smallcap cost: (0.0035 * 100 + 0.0040 * 110) / 10 = (0.35 + 0.440) / 10 = 0.0790
    assert res_small['costR'] == pytest.approx(0.0790, abs=1e-4)

    # Net R verifies strictly decreasing with higher slippage
    assert res_large['netR'] > res_mid['netR'] > res_small['netR']


# ==============================================================================
# Task 2: Fillable Entry Modes E1, E2, E3, E4 (§3.1)
# ==============================================================================
def test_entry_mode_e1_buy_stop():
    # E1 / buy_stop: Filled only if hi[0] >= entry
    entry, stop = 100.0, 95.0
    # Not filled
    res_void = SL.resolve_trade(entry, stop, [99.0], [92.0], [95.0], fill_mode='E1')
    assert res_void == dict(void='not filled', day=1)

    # Filled at entry when op[0] <= entry
    res_fill = SL.resolve_trade(entry, stop, [102.0], [96.0], [98.0], rule='hold5', fill_mode='E1', op=[99.0])
    assert res_fill is None  # pending day 2-5

    # Gap up above entry: filled at op[0] = 103.0, new risk = 103 - 95 = 8.0
    hi = [105.0, 105.0, 105.0, 105.0, 111.0]
    lo = [96.0, 96.0, 96.0, 96.0, 96.0]
    cl = [104.0, 104.0, 104.0, 104.0, 111.0]
    op = [103.0, 104.0, 104.0, 104.0, 104.0]
    res_gap = SL.resolve_trade(entry, stop, hi, lo, cl, rule='hold5', fill_mode='E1', op=op)
    assert res_gap['exit'] == 'day5'
    # Gross R: (111 - 103) / 8 = 1.0R
    assert res_gap['grossR'] == 1.0


def test_entry_mode_e2_next_open():
    entry, stop = 100.0, 95.0  # orig_risk = 5.0
    # Requires op
    assert SL.resolve_trade(entry, stop, [105.0], [96.0], [102.0], fill_mode='E2', op=None) is None

    # Normal open at 101.0 -> entry = 101.0, risk = max(101 - 95, 5) = 6.0
    hi = [105.0, 105.0, 105.0, 105.0, 113.0]
    lo = [97.0, 97.0, 97.0, 97.0, 97.0]
    cl = [102.0, 102.0, 102.0, 102.0, 113.0]
    op = [101.0, 102.0, 102.0, 102.0, 102.0]
    res_norm = SL.resolve_trade(entry, stop, hi, lo, cl, rule='hold5', fill_mode='E2', op=op)
    assert res_norm['exit'] == 'day5'
    # Gross R: (113 - 101) / 6 = 2.0R
    assert res_norm['grossR'] == 2.0

    # Gap down at/below stop: op[0] <= 95.0 -> immediate day 1 stop out at op[0]
    res_gap_stop = SL.resolve_trade(entry, stop, [95.0], [92.0], [93.0], fill_mode='next_open', op=[94.0])
    assert res_gap_stop['exit'] == 'stop'
    assert res_gap_stop['day'] == 1
    assert res_gap_stop['price'] == 94.0
    assert res_gap_stop['grossR'] == 0.0


def test_entry_mode_e3_limit():
    entry, stop = 98.0, 93.0  # limit buy at 98.0
    # Low does not reach limit price (98.0) -> voided as not filled
    res_void = SL.resolve_trade(entry, stop, [105.0], [99.0], [102.0], fill_mode='E3', op=[100.0])
    assert res_void == dict(void='not filled', day=1)

    # Low reaches limit price, op is 99.0 -> filled at limit 98.0
    hi = [102.0, 102.0, 102.0, 102.0, 108.0]
    lo = [97.0, 97.0, 97.0, 97.0, 97.0]
    cl = [100.0, 100.0, 100.0, 100.0, 108.0]
    op = [99.0, 100.0, 100.0, 100.0, 100.0]
    res_fill = SL.resolve_trade(entry, stop, hi, lo, cl, rule='hold5', fill_mode='E3', op=op)
    assert res_fill['exit'] == 'day5'
    # risk = 98 - 93 = 5.0; gross = (108 - 98) / 5 = 2.0R
    assert res_fill['grossR'] == 2.0

    # Open below limit -> price improvement fill at min(entry, op[0]) = 96.0
    op_improve = [96.0, 100.0, 100.0, 100.0, 100.0]
    res_improve = SL.resolve_trade(entry, stop, hi, lo, cl, rule='hold5', fill_mode='limit', op=op_improve)
    # m3: the R unit is the planned risk (98 - 93 = 5.0), not the risk from the 96.0 fill; gross = (108 - 96) / 5 = 2.4R
    assert res_improve['grossR'] == 2.4


# ==============================================================================
# Task 2: Exit Rules X1 to X7 (§3.2)
# ==============================================================================
def test_exit_x1_time3():
    entry, stop = 100.0, 90.0  # risk = 10.0, time stop hurdle = 105.0
    # Day 3 close is 103.0 < 105.0 -> exits on day 3 at close
    hi = [104.0, 104.0, 104.0, 106.0, 108.0]
    lo = [95.0, 95.0, 95.0, 95.0, 95.0]
    cl = [101.0, 102.0, 103.0, 106.0, 108.0]
    res = SL.resolve_trade(entry, stop, hi, lo, cl, rule='X1')
    assert res['exit'] == 'time3'
    assert res['day'] == 3
    assert res['price'] == 103.0
    assert res['grossR'] == 0.3


def test_exit_x2_hold5():
    entry, stop = 100.0, 90.0  # risk = 10.0
    # Day 3 close is 103.0, but hold5 ignores time stop hurdle and holds to day 5
    hi = [104.0, 104.0, 104.0, 106.0, 115.0]
    lo = [95.0, 95.0, 95.0, 95.0, 95.0]
    cl = [101.0, 102.0, 103.0, 106.0, 115.0]
    res = SL.resolve_trade(entry, stop, hi, lo, cl, rule='X2')
    assert res['exit'] == 'day5'
    assert res['day'] == 5
    assert res['price'] == 115.0
    assert res['grossR'] == 1.5


def test_exit_x3_rule_of_thirds():
    entry, stop = 100.0, 90.0  # risk = 10.0
    # Day 1: High reaches 110.0 (+1R) -> T1 exits at 110.0. Active stop moves to 100.0 (breakeven).
    # Day 2: High reaches 120.0 (+2R) -> T2 exits at 120.0.
    # Day 3: Low is 112.0 <= prior day low (lo[1] = 114.0) -> T3 trails and exits at 114.0.
    hi = [111.0, 122.0, 118.0, 125.0, 125.0]
    lo = [98.0, 114.0, 112.0, 120.0, 120.0]
    cl = [108.0, 119.0, 115.0, 122.0, 122.0]
    res = SL.resolve_trade(entry, stop, hi, lo, cl, rule='X3', liquidity_tier='10to50cr')
    assert len(res['tranches']) == 3
    assert res['tranches'][0] == dict(tranche=1, exit='1r', day=1, price=110.0, weight=pytest.approx(1/3))
    assert res['tranches'][1] == dict(tranche=2, exit='2r', day=2, price=120.0, weight=pytest.approx(1/3))
    assert res['tranches'][2] == dict(tranche=3, exit='trail', day=3, price=114.0, weight=pytest.approx(1/3))
    # Weighted price: (110 + 120 + 114) / 3 = 114.6667
    assert res['price'] == pytest.approx(114.6667, abs=1e-4)
    # Gross R: 1/3 * 1.0 + 1/3 * 2.0 + 1/3 * 1.4 = 1.4667R
    assert res['grossR'] == pytest.approx(1.4667, abs=1e-4)


def test_exit_x3_breakeven_stop():
    entry, stop = 100.0, 90.0  # risk = 10.0
    # Day 1: High reaches 110.0 -> T1 exits. Stop moves to breakeven (100.0) on day 2.
    # Day 2: Drops to 99.0 <= 100.0 -> T2 & T3 exit at breakeven stop (100.0).
    hi = [111.0, 105.0, 105.0, 105.0, 105.0]
    lo = [98.0, 99.0, 95.0, 95.0, 95.0]
    cl = [105.0, 99.5, 100.0, 100.0, 100.0]
    res = SL.resolve_trade(entry, stop, hi, lo, cl, rule='thirds')
    assert len(res['tranches']) == 3
    assert res['tranches'][0]['exit'] == '1r'
    assert res['tranches'][1]['exit'] == 'stop'
    assert res['tranches'][2]['exit'] == 'stop'
    # Gross R: 1/3 * 1.0 + 1/3 * 0 + 1/3 * 0 = 0.3333R
    assert res['grossR'] == pytest.approx(0.3333, abs=1e-4)


def test_exit_x4_connors():
    entry, stop = 100.0, 90.0  # risk = 10.0
    # Test 1: with sma5 passed
    hi = [104.0, 105.0, 106.0, 106.0, 106.0]
    lo = [96.0, 96.0, 96.0, 96.0, 96.0]
    cl = [101.0, 104.0, 105.0, 105.0, 105.0]
    sma5 = [102.0, 103.0, 104.0, 104.0, 104.0]
    # On day 2, c (104.0) > sma5[1] (103.0) -> exits on day 2
    res_sma = SL.resolve_trade(entry, stop, hi, lo, cl, rule='X4', sma5=sma5)
    assert res_sma['exit'] == 'connors'
    assert res_sma['day'] == 2
    assert res_sma['price'] == 104.0

    # Test 2: without sma5, triggers when c > entry and DCR >= 0.70
    # Day 1: c = 103.0 > 100.0, h=104, l=99 -> DCR = (103 - 99)/(104 - 99) = 4/5 = 0.80 >= 0.70
    res_dcr = SL.resolve_trade(entry, stop, [104.0]*5, [99.0]*5, [103.0]*5, rule='connors', sma5=None)
    assert res_dcr['exit'] == 'connors'
    assert res_dcr['day'] == 1


def test_exit_x5_half_1r_trail():
    entry, stop = 100.0, 90.0  # risk = 10.0
    # 7 bars provided
    hi = [112.0, 115.0, 118.0, 117.0, 120.0, 122.0, 125.0]
    lo = [98.0, 106.0, 110.0, 108.0, 115.0, 117.0, 120.0]
    cl = [111.0, 114.0, 116.0, 110.0, 118.0, 121.0, 124.0]
    # Day 1: High 112 >= 110 (+1R) -> T1 (50%) exits at 110.0.
    # Day 2: lo=106 > active_stop (100).
    # Day 3: prior low is lo[1]=106. Active stop is 106. lo=110 > 106.
    # Day 4: prior low is lo[2]=110. Active stop is 110. Day 4 lo is 108 <= 110 -> T2 (50%) trails out at 110.0.
    res = SL.resolve_trade(entry, stop, hi, lo, cl, rule='X5')
    assert len(res['tranches']) == 2
    assert res['tranches'][0] == dict(tranche=1, exit='1r', day=1, price=110.0, weight=0.5)
    assert res['tranches'][1] == dict(tranche=2, exit='trail', day=4, price=110.0, weight=0.5)
    # Gross R: 0.5 * 1.0 + 0.5 * 1.0 = 1.0R
    assert res['grossR'] == 1.0
    assert res['price'] == 110.0


def test_exit_x6_triple_barrier():
    entry, stop = 100.0, 90.0  # risk = 10.0
    # Upper barrier = entry + 1.8 * risk = 118.0
    # Hits upper barrier on day 2
    hi = [105.0, 119.0, 115.0, 115.0, 115.0]
    lo = [95.0, 95.0, 95.0, 95.0, 95.0]
    cl = [102.0, 118.5, 115.0, 115.0, 115.0]
    res_upper = SL.resolve_trade(entry, stop, hi, lo, cl, rule='X6')
    assert res_upper['exit'] == 'upper_barrier'
    assert res_upper['day'] == 2
    assert res_upper['price'] == 118.0

    # Lower barrier = stop (90.0)
    lo_stop = [95.0, 89.0, 95.0, 95.0, 95.0]
    res_lower = SL.resolve_trade(entry, stop, hi, lo_stop, cl, rule='X6')
    assert res_lower['exit'] == 'stop'
    assert res_lower['day'] == 2

    # Vertical barrier = day 5 close
    hi_mid = [105.0]*5
    lo_mid = [95.0]*5
    cl_mid = [102.0, 103.0, 104.0, 105.0, 106.0]
    res_vert = SL.resolve_trade(entry, stop, hi_mid, lo_mid, cl_mid, rule='X6')
    assert res_vert['exit'] == 'vertical_barrier'
    assert res_vert['day'] == 5
    assert res_vert['price'] == 106.0


def test_exit_x7_theme_driven():
    entry, stop = 100.0, 90.0  # risk = 10.0
    # theme_mode == 'FAST': uses +1R cap
    hi = [105.0, 112.0, 110.0, 110.0, 110.0]
    lo = [95.0, 95.0, 95.0, 95.0, 95.0]
    cl = [102.0, 111.0, 108.0, 108.0, 108.0]
    res_fast = SL.resolve_trade(entry, stop, hi, lo, cl, rule='X7', theme_mode='FAST')
    assert res_fast['exit'] == 'cap_1r'
    assert res_fast['day'] == 2
    assert res_fast['price'] == 110.0
    assert res_fast['grossR'] == 1.0

    # theme_mode == 'LET_RUN': uses half_1r_trail
    res_run = SL.resolve_trade(entry, stop, hi, lo, cl, rule='theme_driven', theme_mode='LET_RUN')
    assert 'tranches' in res_run or res_run['exit'] in ('stop', '1r', 'trail', 'day5')
