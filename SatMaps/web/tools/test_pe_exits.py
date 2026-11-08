"""PE_EXITS tests (archetypes.py exit engine, copilot.py exit words). Synthetic daily paths only; nothing is read from or written to disk.

Frame used throughout: flat history at 100 (range 2, so ADR ~2 and EMA10 / EMA21 / SMA50 sit at 100), entry = 100 at the last history close,
stop = 97 (risk 3): 1R = 103, +5% = 105, +2R = 106, +2.5R = 107.5."""
import datetime as dt
import json
from types import SimpleNamespace

import numpy as np
import pytest

import archetypes as AR
import copilot as CP

ENTRY, STOP, HIST = 100.0, 97.0, 260


def build(path, hist=HIST):
    """Bars with `hist` flat sessions, then `path` = [(open, high, low, close), ...]. Returns (bars, k0) with k0 the entry bar."""
    rows = [(100.0, 101.0, 99.0, 100.0)] * hist + list(path)
    n = len(rows)
    start = dt.date(2025, 1, 1)
    dates = [(start + dt.timedelta(days=i)).isoformat() for i in range(n)]
    o, h, l, c = (np.array([r[i] for r in rows], dtype=float) for i in range(4))
    return AR.Bars('TEST', dates, o, h, l, c, np.full(n, 1e6)), hist - 1


def fake_kalman(n, level=100.0, trail=90.0):
    return dict(L=np.full(n, level), trail=np.full(n, trail), reinit=np.zeros(n, dtype=bool))


# ---------------------------------------------------------------- registry and versions
def test_registry_default_is_the_legacy_behaviour_and_the_named_versions_exist():
    assert AR.DEFAULT_EXIT_VERSION == 'poly_default' == AR.NEW_PLAN_VERSION
    expected = {'legacy_be1r', 'poly_default','poly_be', 'poly_be_r55', 'poly_be_r81', 'poly_be_select_r55', 'poly_be_select_r81', 'poly_be_kalman', 'poly_be_trims',
                'poly_be_teacher_2r'}
    assert expected <= set(AR.EXIT_VERSIONS)


def test_unknown_version_is_a_loud_error():
    with pytest.raises(KeyError):
        AR.exit_version('no_such_version')


def test_breakeven_rule_by_state_and_version():
    assert AR.breakeven_rule('legacy_be1r', 'CHOPPY') == 'AFTER_PARTIAL'
    assert AR.breakeven_rule('legacy_be1r', 'EXPANDING') is None          # legacy never moved the stop in EXPANDING
    assert AR.breakeven_rule('poly_be', 'CHOPPY') == 'AFTER_PARTIAL'
    assert AR.breakeven_rule('poly_be', 'EXPANDING') == 2.5


def test_close_rules_are_the_named_variants():
    assert AR.exit_version('poly_be_r55')['close_rule'] == 'R55'
    assert AR.exit_version('poly_be_r81')['close_rule'] == 'R81'
    assert AR.exit_version('poly_be')['close_rule'] == 'ONE'


def test_router_state_must_be_one_of_the_two_states():
    with pytest.raises(ValueError):
        AR.state_rule('poly_be', 'DEFENSIVE')


def test_partial_levels():
    assert AR.partial_level('R1_OR_5PCT', 100, 10) == pytest.approx(105)   # +5% is nearer than +1R on a wide stop
    assert AR.partial_level('R1_OR_5PCT', 100, 3) == pytest.approx(103)    # +1R is nearer on a tight stop
    assert AR.partial_level('R1_OR_SUPPLY', 100, 3, supply=102.0) == pytest.approx(102)
    assert AR.partial_level('R1_OR_SUPPLY', 100, 3, supply=110.0) == pytest.approx(103)
    assert AR.partial_level('R2', 100, 3) == pytest.approx(106)
    assert AR.partial_level(None, 100, 3) is None


# ---------------------------------------------------------------- breakeven timing by state
CHOPPY_PATH = [(100.5, 103.5, 100.0, 102.5),    # +1R reached: partial, breakeven arms
               (101.0, 101.5, 99.0, 101.0)]     # dips to 99: under entry, over the original stop
EXPAND_PATH = [(100.5, 103.5, 100.0, 102.5),    # +1R reached in EXPANDING: the stop must not move
               (101.0, 101.5, 99.0, 101.0),     # dip: original stop 97 holds
               (103.0, 107.6, 102.5, 107.0),    # +2.5R reached intraday (and +2R partial at 106)
               (101.0, 101.5, 99.0, 101.0)]     # dip: breakeven now armed


def test_choppy_breakeven_arms_the_bar_after_the_partial_and_exits_at_entry():
    b, k0 = build(CHOPPY_PATH)
    res = AR.simulate_exit(b, k0, ENTRY, STOP, 'CHOPPY', 'poly_be')
    assert res['partial_bar'] == k0 + 1
    assert res['breakeven_bar'] == k0 + 2
    assert res['exit']['kind'] == 'BE_STOP' and res['exit']['price'] == pytest.approx(100.0)
    assert res['realised_R'] == pytest.approx(1 / 3, abs=1e-3)           # 1/3 sold at 103 (+1R), rest out at entry


def test_legacy_choppy_matches_poly_on_a_tight_stop():
    b, k0 = build(CHOPPY_PATH)
    old = AR.simulate_exit(b, k0, ENTRY, STOP, 'CHOPPY', 'legacy_be1r')
    new = AR.simulate_exit(b, k0, ENTRY, STOP, 'CHOPPY', 'poly_be')
    assert old['partial_bar'] == new['partial_bar'] == k0 + 1
    assert old['breakeven_bar'] == new['breakeven_bar'] == k0 + 2
    assert old['exit']['kind'] == new['exit']['kind'] == 'BE_STOP'


def test_expanding_holds_the_original_stop_past_1R_and_arms_breakeven_at_2_5R():
    b, k0 = build(EXPAND_PATH)
    res = AR.simulate_exit(b, k0, ENTRY, STOP, 'EXPANDING', 'poly_be')
    assert res['partial_bar'] == k0 + 3                                  # the +2R partial, not a breakeven trigger
    assert res['breakeven_bar'] == k0 + 4                                # armed from the bar after the +2.5R print
    assert res['exit']['kind'] == 'BE_STOP' and res['exit']['price'] == pytest.approx(100.0)
    assert res['exit']['k'] == k0 + 4
    assert res['realised_R'] == pytest.approx(2 / 3, abs=1e-3)          # 1/3 at 106, rest out at entry


def test_legacy_expanding_never_arms_breakeven():
    b, k0 = build(EXPAND_PATH)
    res = AR.simulate_exit(b, k0, ENTRY, STOP, 'EXPANDING', 'legacy_be1r')
    assert res['breakeven_bar'] is None
    assert res['exit'] is None and res['open_fraction'] == pytest.approx(2 / 3, abs=1e-3)


def test_teacher_version_sells_half_at_2R_then_moves_to_entry():
    b, k0 = build([(100.5, 106.5, 100.0, 106.0), (101.0, 101.5, 99.0, 101.0)])
    res = AR.simulate_exit(b, k0, ENTRY, STOP, 'CHOPPY', 'poly_be_teacher_2r')
    assert res['partial_bar'] == k0 + 1 and res['events'][0]['frac'] == pytest.approx(0.5)
    assert res['events'][0]['price'] == pytest.approx(106.0)
    assert res['exit']['kind'] == 'BE_STOP' and res['exit']['price'] == pytest.approx(100.0)
    assert res['realised_R'] == pytest.approx(1.0, abs=1e-3)              # half at +2R = +1R realised, rest out at entry


def test_harvest_partial_uses_5pct_on_a_wide_stop_and_legacy_waits_for_1R():
    b, k0 = build([(100.5, 106.0, 100.0, 105.0)])
    new = AR.simulate_exit(b, k0, ENTRY, 90.0, 'CHOPPY', 'poly_be')     # risk 10: +5% = 105 comes before +1R = 110
    old = AR.simulate_exit(b, k0, ENTRY, 90.0, 'CHOPPY', 'legacy_be1r')
    assert new['partial_bar'] == k0 + 1 and new['events'][0]['price'] == pytest.approx(105.0)
    assert old['partial_bar'] is None


# ---------------------------------------------------------------- hard rule: a stop breach is always an exit
@pytest.mark.parametrize('vid', sorted(AR.EXIT_VERSIONS))
@pytest.mark.parametrize('state', ['CHOPPY', 'EXPANDING'])
def test_hard_stop_is_always_an_exit(vid, state):
    b, k0 = build([(100.0, 100.8, 96.5, 100.5)])         # pierces the stop; the close is above every average, so only the stop can exit
    res = AR.simulate_exit(b, k0, ENTRY, STOP, state, vid, kalman=fake_kalman(b.n))
    assert res['exit'] is not None and res['exit']['kind'] == 'STOP'
    assert res['exit']['price'] == pytest.approx(STOP) and res['exit']['k'] == k0 + 1


@pytest.mark.parametrize('vid', ['legacy_be1r', 'poly_be', 'poly_be_r55', 'poly_be_r81', 'poly_be_trims'])
def test_gap_through_the_stop_exits_at_the_open(vid):
    b, k0 = build([(95.0, 96.0, 94.0, 96.0)])
    res = AR.simulate_exit(b, k0, ENTRY, STOP, 'CHOPPY', vid)
    assert res['exit']['kind'] == 'STOP' and res['exit']['price'] == pytest.approx(95.0)


def test_a_stop_breach_on_the_same_bar_as_a_partial_wins():
    b, k0 = build([(100.0, 104.0, 96.5, 103.5)])        # reaches +1R and breaks the stop on one bar: the stop is taken first
    res = AR.simulate_exit(b, k0, ENTRY, STOP, 'CHOPPY', 'poly_be')
    assert [e['kind'] for e in res['events']] == ['STOP']
    assert res['partial_bar'] is None


@pytest.mark.parametrize('vid', ['poly_be_r55', 'poly_be_r81'])
def test_a_stop_breach_is_not_held_back_by_a_two_close_rule(vid):
    b, k0 = build([(100.0, 100.2, 96.5, 99.0)])        # one close under the line only: the two-close rule would wait, the stop does not
    res = AR.simulate_exit(b, k0, ENTRY, STOP, 'CHOPPY', vid)
    assert res['exit']['kind'] == 'STOP' and res['exit']['price'] == pytest.approx(STOP)


# ---------------------------------------------------------------- R55 vs R81 on the 21-EMA trail
TWO_CLOSE_PATH = [(100.0, 100.2, 99.0, 99.5),    # d1: one close under EMA21
                  (99.6, 99.8, 98.9, 99.2),      # d2: second close under EMA21, but not under d1's low (99.0): R55 yes, R81 no
                  (99.0, 99.1, 98.0, 98.5)]      # d3: closes under d2's low (98.9): R81 yes


def test_r55_and_r81_exit_on_different_bars_and_single_close_exits_first():
    b, k0 = build(TWO_CLOSE_PATH)
    one = AR.simulate_exit(b, k0, ENTRY, STOP, 'CHOPPY', 'poly_be')          # ONE on EMA10
    r55 = AR.simulate_exit(b, k0, ENTRY, STOP, 'CHOPPY', 'poly_be_r55')
    r81 = AR.simulate_exit(b, k0, ENTRY, STOP, 'CHOPPY', 'poly_be_r81')
    assert one['exit']['k'] == k0 + 1 and one['exit']['price'] == pytest.approx(99.5)
    assert r55['exit']['k'] == k0 + 2 and r55['exit']['price'] == pytest.approx(99.2)
    assert r81['exit']['k'] == k0 + 3 and r81['exit']['price'] == pytest.approx(98.5)
    assert r55['exit']['kind'] == 'TRAIL_EXIT'


def test_two_close_rule_unit_cases():
    b = SimpleNamespace(c=np.array([100.0, 99.5, 99.2, 98.5]), l=np.array([100.5, 99.0, 98.9, 98.0]))
    line = np.array([100.0, 99.95, 99.9, 99.8])
    assert AR.two_close_exit(b, 1, line, 'ONE') is True
    assert AR.two_close_exit(b, 1, line, 'R55') is False       # the prior close (100.0) was not under the line
    assert AR.two_close_exit(b, 2, line, 'R55') is True
    assert AR.two_close_exit(b, 2, line, 'R81') is False       # 99.2 is not under the prior low 99.0
    assert AR.two_close_exit(b, 3, line, 'R81') is True        # 98.5 is under the prior low 98.9
    with pytest.raises(ValueError):
        AR.two_close_exit(b, 3, line, 'R99')


# ---------------------------------------------------------------- R11 per-stock trail selector
def selector_bars(n=300):
    """Closes at 100 with a pullback every 10th session: close 98.5 and low 95.5. Highs 100.5, lows 99.5 otherwise."""
    start = dt.date(2025, 1, 1)
    dates = [(start + dt.timedelta(days=i)).isoformat() for i in range(n)]
    c = np.full(n, 100.0)
    l = np.full(n, 99.5)
    pull = np.arange(n) % 10 == 0
    pull[0] = False
    c[pull] = 98.5
    l[pull] = 95.5
    return AR.Bars('SEL', dates, c.copy(), np.full(n, 100.5), l, c, np.full(n, 1e6))


def test_selector_picks_the_average_that_held_the_pullbacks():
    b = selector_bars()
    b.ema10 = np.full(b.n, 99.0)      # touched on every pullback, but the close never holds it
    b.ema21 = np.full(b.n, 99.0)
    b.sma50 = np.full(b.n, 96.5)      # touched on every pullback and held every time
    sel = AR.ma_respect_selector(b, b.n - 1)
    assert sel['choice'] == 'SMA50' and sel['fallback'] is False
    assert sel['rates']['SMA50'] == pytest.approx(1.0) and sel['rates']['EMA10'] == pytest.approx(0.0)


def test_selector_tie_goes_to_the_earlier_candidate():
    b = selector_bars()
    b.ema10 = np.full(b.n, 105.0)     # never touched from above: no tests
    b.ema21 = np.full(b.n, 96.0)      # held every time
    b.sma50 = np.full(b.n, 96.5)      # held every time
    assert AR.ma_respect_selector(b, b.n - 1)['choice'] == 'EMA21'


def test_kalman_level_enters_the_selector_when_it_is_the_one_held():
    b = selector_bars()
    b.ema10 = np.full(b.n, 99.0)
    b.ema21 = np.full(b.n, 99.0)
    b.sma50 = np.full(b.n, 99.0)
    sel = AR.ma_respect_selector(b, b.n - 1, kalman_level=np.full(b.n, 96.0))
    assert sel['choice'] == 'KALMAN'


def test_selector_needs_four_tests_or_falls_back_to_ema21():
    b = selector_bars()
    b.ema10 = np.full(b.n, 105.0)
    b.ema21 = np.full(b.n, 96.0)
    b.sma50 = np.full(b.n, 105.0)
    sel = AR.ma_respect_selector(b, b.n - 1, look=30)     # 3 pullbacks in the window: below PE_MIN_TESTS
    assert sel['choice'] == 'EMA21' and sel['fallback'] is True


def test_selector_result_is_reported_on_a_simulated_trade():
    b, k0 = build([(100.5, 101.0, 100.0, 100.8)])
    res = AR.simulate_exit(b, k0, ENTRY, STOP, 'CHOPPY', 'poly_be_select_r81')
    assert res['trail_choice'] == 'EMA21'                 # flat history: no pullback tests, so the fallback


# ---------------------------------------------------------------- trims
def test_extension_trim_thresholds():
    assert [n for n, _ in AR.extension_trims(104.5, 100.0, 86.0, 2.0, 100.0, AR.PE_TRIMS)] == ['ADR_STRETCH', 'EXT5']
    assert [n for n, _ in AR.extension_trims(103.9, 100.0, 86.0, 2.0, 100.0, AR.PE_TRIMS)] == ['EXT5']
    assert AR.extension_trims(104.5, 100.0, 86.0, 2.0, 100.0, ()) == []
    assert [n for n, _ in AR.extension_trims(121.0, 100.0, 110.0, 2.0, 100.0, AR.PE_TRIMS)] == ['ADR_STRETCH', 'BASE_EXT']
    assert AR.extension_trims(104.5, 100.0, 86.0, None, 100.0, ('ADR_STRETCH',)) == []   # no ADR, no stretch trim


JUMP_PATH = [(100.5, 122.0, 100.5, 121.0),    # +1R partial, then both extension trims on the close
             (121.0, 122.0, 120.5, 121.0)]    # trims must not fire a second time


def test_extension_trims_fire_once_per_trade_in_the_trims_version():
    b, k0 = build(JUMP_PATH)
    res = AR.simulate_exit(b, k0, ENTRY, STOP, 'CHOPPY', 'poly_be_trims')
    assert [e['kind'] for e in res['events']] == ['PARTIAL', 'TRIM_ADR_STRETCH', 'TRIM_BASE_EXT']
    assert res['open_fraction'] == pytest.approx(1 - (1 / 3 + 1 / 3 + 0.20), abs=1e-3)


def test_legacy_takes_the_two_ADR_stretch_trim_only():
    b, k0 = build(JUMP_PATH)
    res = AR.simulate_exit(b, k0, ENTRY, STOP, 'CHOPPY', 'legacy_be1r')
    assert [e['kind'] for e in res['events']] == ['PARTIAL', 'TRIM_ADR_STRETCH']


# ---------------------------------------------------------------- Kalman trail
def test_kalman_trail_drives_the_exit_in_the_kalman_version():
    b, k0 = build([(100.0, 100.2, 98.8, 98.9)])        # closes under a trail at 99 that is above the stop
    res = AR.simulate_exit(b, k0, ENTRY, STOP, 'CHOPPY', 'poly_be_kalman', kalman=fake_kalman(b.n, trail=99.0))
    assert res['exit']['kind'] == 'TRAIL_EXIT' and res['exit']['price'] == pytest.approx(98.9)


def test_kalman_version_refuses_to_run_without_the_kalman_arrays():
    b, k0 = build([(100.0, 100.2, 99.5, 100.1)])
    with pytest.raises(ValueError):
        AR.simulate_exit(b, k0, ENTRY, STOP, 'CHOPPY', 'poly_be_kalman')


def test_kalman_arrays_reinit_on_a_gap_and_not_on_ordinary_sessions():
    path = [(106.0, 107.0, 105.5, 106.5),         # +6% gap over the prior close of 100: the filter re-initialises
            (106.5, 107.0, 106.0, 106.8),
            (106.8, 107.2, 106.4, 107.0)]
    b, k0 = build(path)
    res = AR.kalman_arrays(b)
    assert res['reinit'][k0 + 1]
    assert not res['reinit'][k0 + 2] and not res['reinit'][k0 + 3]
    assert not res['reinit'][1:k0 + 1].any()
    assert np.isfinite(res['trail'][-1]) and np.isfinite(res['L'][-1])


# ---------------------------------------------------------------- reward floor and pivot distance
def test_reward_floor_default_is_the_code_floor_and_the_named_versions_are_dials():
    assert AR.REWARD_FLOOR_VERSIONS['current_1p5R'] == 1.5
    assert AR.DEFAULT_REWARD_FLOOR == 'current_1p5R'
    assert AR.REWARD_FLOOR_VERSIONS['floor_2p5R'] == 2.5 and AR.REWARD_FLOOR_VERSIONS['floor_5p0R'] == 5.0


def test_reward_floor_check_against_each_version():
    r = AR.reward_floor_check(100.0, 97.0, 105.4)          # room 1.8R
    assert r['roomR'] == pytest.approx(1.8) and r['ok'] is True
    assert AR.reward_floor_check(100.0, 97.0, 105.4, 'floor_2p5R')['ok'] is False
    assert AR.reward_floor_check(100.0, 97.0, 105.4, 'floor_5p0R')['ok'] is False
    assert AR.reward_floor_check(100.0, 97.0, None)['openSky'] is True
    assert AR.reward_floor_check(100.0, 101.0, 110.0)['ok'] is False      # stop above entry: no stop distance


def test_pivot_distance_flags():
    assert AR.pivot_distance_flag(100.0, 100.0)['flag'] == 'OK'
    assert AR.pivot_distance_flag(101.4, 100.0)['flag'] == 'OK'           # under 1.5% is not late
    assert AR.pivot_distance_flag(101.7, 100.0)['flag'] == 'LATE'
    assert AR.pivot_distance_flag(103.5, 100.0)['flag'] == 'CHASE'
    assert AR.pivot_distance_flag(100.0, None)['flag'] is None


# ---------------------------------------------------------------- smoke: every version, both states, real Kalman, invariants
@pytest.mark.parametrize('vid', sorted(AR.EXIT_VERSIONS))
@pytest.mark.parametrize('state', ['CHOPPY', 'EXPANDING'])
def test_every_version_runs_and_sells_no_more_than_the_position(vid, state):
    rng = np.random.default_rng(7)
    px, path = 100.0, []
    for _ in range(40):
        o = px
        px = max(60.0, px + rng.normal(0.25, 1.2))
        path.append((o, max(o, px) + 0.6, min(o, px) - 0.6, px))
    b, k0 = build(path)
    res = AR.simulate_exit(b, k0, ENTRY, STOP, state, vid, kalman=AR.kalman_arrays(b))
    assert np.isfinite(res['realised_R']) and np.isfinite(res['mtm_R'])
    sold = sum(e['frac'] for e in res['events'])
    assert sold <= 1.0 + 1e-9
    assert sold + res['open_fraction'] == pytest.approx(1.0, abs=1e-3)


# ---------------------------------------------------------------- copilot exit words
def test_every_rule_a_version_uses_has_plain_words():
    keys = set()
    for vid, spec in AR.EXIT_VERSIONS.items():
        keys.add({'ONE': 'CLOSE_ONE', 'R55': 'CLOSE_R55', 'R81': 'CLOSE_R81'}[spec['close_rule']])
        for st in AR.PE_STATES:
            r = spec[st]
            if r['partial']:
                keys.add({'R1_OR_SUPPLY': 'PARTIAL_R1_OR_SUPPLY', 'R1_OR_5PCT': 'PARTIAL_R1_OR_5PCT', 'R2': 'PARTIAL_R2'}[r['partial']])
            keys.add('BE_AFTER_PARTIAL' if r['be'] == 'AFTER_PARTIAL' else 'BE_AT_2_5R' if r['be'] == 2.5 else None)
            keys.add(f"TRAIL_{r['trail']}")
            keys.update(f'TRIM_{t}' for t in r['trims'])
    keys.discard(None)
    assert keys <= set(CP.EXIT_WORDS)
    for k in ('HARD_STOP', 'LATE_CHASE', 'CHASE', 'REWARD_FLOOR_FAIL'):
        assert k in CP.EXIT_WORDS


def _plan_bars():
    return build([(100.0, 100.5, 99.5, 100.0)])


def _market_state(tmp_path, session, value):
    p = tmp_path / 'market_state.json'
    p.write_text(json.dumps(dict(session=session, router=dict(state=dict(value=value)))), encoding='utf-8')
    return str(p)


def test_router_state_is_read_as_of_the_session_and_defaults_to_choppy(tmp_path):
    assert AR.router_state('2026-10-30', _market_state(tmp_path, '2026-10-30', 'EXPANDING'))[0] == 'EXPANDING'
    st, basis = AR.router_state('2026-10-31', _market_state(tmp_path, '2026-10-30', 'EXPANDING'))
    assert st == 'CHOPPY' and '2026-10-31' in basis
    assert AR.router_state('2026-10-30', str(tmp_path / 'missing.json'))[0] == 'CHOPPY'
    assert AR.router_state('2026-10-30', _market_state(tmp_path, '2026-10-30', 'FLUSH'))[0] == 'CHOPPY'


def test_new_plans_default_to_the_polymorphic_version_and_legacy_stays_selectable():
    b, k = _plan_bars()
    base = dict(breadth=40.0, rsq={}, stretch_high=80.0, session='2026-10-30')
    poly = AR.exit_plan(b, k, 100.0, 97.0, None, dict(base, router_state='CHOPPY', router_basis='t'))
    assert poly['version'] == 'poly_default' and poly['mode'] == 'CHOPPY'
    assert poly['tranches'][0]['size'] == '1/3' and poly['tranches'][0]['level'] == pytest.approx(103.0)   # +1R is nearer than +5%
    exp = AR.exit_plan(b, k, 100.0, 97.0, None, dict(base, router_state='EXPANDING', router_basis='t'))
    assert exp['mode'] == 'EXPANDING' and exp['tranches'][0]['at'] == '+2.5R'                          # original stop until 2.5R
    leg = AR.exit_plan(b, k, 100.0, 97.0, None, dict(base, exit_version='legacy_be1r'))
    assert 'version' not in leg and leg['tranches'][0]['level'] == pytest.approx(103.0)               # legacy keeps its own shape


def test_plan_flags_are_information_and_the_live_floor_is_unchanged():
    b, k = _plan_bars()
    base = dict(breadth=40.0, rsq={}, stretch_high=80.0, session='2026-10-30', router_state='CHOPPY', router_basis='t')
    late = AR.exit_plan(b, k, 100.0, 97.0, 105.4, base, pivot=98.0)
    assert late['pivotDistance']['flag'] == 'LATE'
    assert late['rewardFloor']['floor'] == 1.5 and late['rewardFloor']['ok'] is True            # room 1.8R passes the live 1.5R floor
    assert AR.exit_plan(b, k, 100.0, 97.0, None, base, pivot=95.0)['pivotDistance']['flag'] == 'CHASE'
    assert AR.exit_plan(b, k, 100.0, 97.0, None, base)['pivotDistance']['flag'] is None           # no pivot, no flag


def test_copilot_policy_is_primary_with_the_legacy_hover_and_never_softens_an_exit():
    up = CP._exit_policy(dict(router_state='CHOPPY', r_now=1.2, tp=dict(tranche1=True)), 'HOLD')
    assert up['version'] == 'poly_default' and up['primary'].startswith('Sell one third now')
    assert up['hover'].startswith('legacy rule would say:')
    done = CP._exit_policy(dict(router_state='CHOPPY', r_now=1.2, tp=dict(tranche1=False)), 'HOLD')
    assert done['primary'].startswith('First third already taken')
    exp = CP._exit_policy(dict(router_state='EXPANDING', r_now=1.0), 'HOLD')
    assert exp['primary'].startswith('Keep the original stop until +2.5R') and 'legacy rule would say' in exp['hover']
    assert CP._exit_policy(dict(router_state='EXPANDING', r_now=3.0), 'HOLD')['primary'].startswith('Stop at your entry price')
    assert CP._exit_policy(dict(router_state='EXPANDING', r_now=3.0), 'EXIT')['primary'].startswith('Exit rule has fired')
    assert CP._exit_policy(dict(router_state='CHOPPY'), 'HOLD')['primary'].startswith('Set the stop first')


def test_exit_words_are_plain_ascii_and_the_hard_stop_line_says_so():
    assert all(ord(ch) < 128 for text in CP.EXIT_WORDS.values() for ch in text)
    assert CP.exit_words('HARD_STOP').startswith('A stop breach is always an exit')
    with pytest.raises(KeyError):
        CP.exit_words('NO_SUCH_KEY')


def test_export_exit_versions_writes_every_named_version_unchanged(tmp_path):
    target = tmp_path / 'exit_versions.json'
    assert AR.export_exit_versions(str(target)) == str(target)
    doc = json.loads(target.read_text(encoding='utf-8'))
    assert set(doc) == set(AR.EXIT_VERSIONS)
    assert doc['poly_default']['label'] == AR.EXIT_VERSIONS['poly_default']['label']
    assert doc['poly_default']['CHOPPY']['trail'] == 'SELECT' and doc['poly_default']['EXPANDING']['be'] == AR.PE_EXPAND_BE_R
    assert doc['legacy_be1r']['close_rule'] == 'ONE'


def test_export_flag_writes_the_file_and_the_shipped_copy_matches_the_code(tmp_path):
    out = tmp_path / 'ev.json'
    assert AR.main(['--export-exit-versions', '--out', str(out)]) == 0
    assert json.loads(out.read_text(encoding='utf-8')) == json.loads(json.dumps(AR.EXIT_VERSIONS))
    shipped = AR.os.path.join(AR.os.path.dirname(AR.__file__), '..', 'public', 'data', 'exit_versions.json')
    assert json.loads(open(shipped, encoding='utf-8').read()) == json.loads(json.dumps(AR.EXIT_VERSIONS))
