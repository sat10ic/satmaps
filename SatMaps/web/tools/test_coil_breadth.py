"""coil_breadth: true-RMV tightness for the FLOW coil rule, adr20Pct, the group up20 heat-strip field, and no look-ahead.

Synthetic series and tmp_path only. Run: python -m pytest -p no:cacheprovider --basetemp design/agent_briefs/_pyt_vizdata web/tools/test_coil_breadth.py -q
"""
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import coil_breadth as CB  # noqa: E402


# ---------------------------------------------------------------- adr20Pct is a range, not tightness
def test_adr20_is_the_mean_daily_range_in_percent_of_close_over_the_last_n_bars():
    highs = [10.0] * 5 + [11.0] * 20
    lows = [9.0] * 5 + [10.0] * 20
    closes = [10.0] * 5 + [10.0] * 20
    # the last 20 bars each have a range of 1.0 on a close of 10.0 = 10%
    assert CB.adr20_pct(highs, lows, closes, 20) == pytest.approx(10.0)


def test_adr20_is_none_when_there_are_too_few_bars_or_a_close_is_not_positive():
    assert CB.adr20_pct([1.0] * 19, [0.5] * 19, [1.0] * 19, 20) is None
    assert CB.adr20_pct([1.0] * 20, [0.5] * 20, [1.0] * 19 + [0.0], 20) is None


# ---------------------------------------------------------------- tightness states on the true RMV (spec 3.1)
@pytest.mark.parametrize('rmv,state', [(5.0, 'ULTRA'), (10.0, 'ULTRA'), (10.1, 'TIGHT'), (15.0, 'TIGHT'), (15.1, 'NEAR'),
                                       (25.0, 'NEAR'), (25.1, 'LOOSE'), (64.0, 'LOOSE'), (None, None), (float('nan'), None)])
def test_tight_state_bands(rmv, state):
    assert CB.tight_state(rmv) == state


def test_prime_coil_needs_strength_and_a_true_rmv_at_or_below_25():
    assert CB.prime_coil(85, 25.0) is True
    assert CB.prime_coil(84.9, 5.0) is False            # tight but not strong enough
    assert CB.prime_coil(90, 25.1) is False               # strong but loose
    assert CB.prime_coil(None, 5.0) is False             # a missing RS is never a coil
    assert CB.prime_coil(90, None) is False              # a missing true RMV is never a coil


def test_the_old_rule_passed_every_name_and_the_new_rule_filters_on_true_rmv():
    # synthetic cohort: adr20Pct (the old `rmv`) is 1.3 to 10.6, so `adr <= 25` is always true; the true RMV decides
    cohort = [dict(s='A', rs=92, adr=4.0), dict(s='B', rs=90, adr=3.0), dict(s='C', rs=95, adr=8.0), dict(s='D', rs=60, adr=2.0)]
    true_rmv = {'A': 12.0, 'B': 40.0, 'C': 24.0, 'D': 5.0}
    old_rule = [c['s'] for c in cohort if c['rs'] >= 85 and c['adr'] <= 25]
    new_rule = [c['s'] for c in cohort if CB.prime_coil(c['rs'], true_rmv[c['s']])]
    assert old_rule == ['A', 'B', 'C']                    # the defect: every strong name passes the tightness half
    assert new_rule == ['A', 'C']


def test_rmv_by_symbol_skips_rows_without_a_finite_rmv():
    rows = [dict(s='A', rmv=12.5), dict(s='B', rmv=None), dict(s='C'), dict(s='D', rmv=float('nan')), dict(s='E', rmv=True)]
    assert CB.rmv_by_symbol(rows) == {'A': 12.5}


def test_load_slice_rmv_reads_a_tmp_slice_and_reports_a_missing_or_broken_one(tmp_path):
    good = tmp_path / 'today_slice.json'
    good.write_text(json.dumps(dict(session='2026-10-30', rows=[dict(s='A', rmv=7.0)])), encoding='utf-8')
    assert CB.load_slice_rmv(str(good)) == ({'A': 7.0}, 'ok')
    missing = CB.load_slice_rmv(str(tmp_path / 'absent.json'))
    assert missing[0] == {} and missing[1].startswith('today_slice missing')
    bad = tmp_path / 'broken.json'
    bad.write_text('{not json', encoding='utf-8')
    assert CB.load_slice_rmv(str(bad))[0] == {} and CB.load_slice_rmv(str(bad))[1].startswith('today_slice unreadable')


# ---------------------------------------------------------------- group up20 (spec 3.2): dates, values, no look-ahead
SESSION = '2026-10-30'


def _calendar(n=25, end=SESSION):
    """n weekday-like session dates ending on `end`, oldest first (dates only; no holiday logic needed for the unit tests)."""
    import datetime as dt
    d = dt.date.fromisoformat(end)
    out = []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d -= dt.timedelta(days=1)
    return list(reversed(out))


def test_window_dates_are_the_last_20_sessions_on_or_before_the_session_and_drop_future_dates():
    cal = _calendar(25)
    future = ['2026-11-02', '2026-11-03']
    win = CB.window_dates(cal + future, SESSION, 20)
    assert len(win) == 20 and win[-1] == SESSION and all(d <= SESSION for d in win)
    assert win == cal[-20:]


def _candles(closes, dates):
    """candle rows [open, high, low, close, volume, date] with the close at index 3 and the date at index 5."""
    return [[c, c, c, c, 1000, d] for c, d in zip(closes, dates)]


def test_member_daily_return_uses_the_previous_candle_and_skips_bad_days():
    dates = _calendar(4)
    cs = _candles([100.0, 110.0, 99.0, 99.0], dates)
    r = CB.member_daily_returns(cs, dates[-1], dates, bad=[dates[1]])
    assert dates[1] not in r                                # the bad-price day is dropped
    assert r[dates[2]] == pytest.approx(-10.0)              # 99 / 110 - 1
    assert r[dates[3]] == pytest.approx(0.0)


def test_up20_counts_members_up_that_session_and_their_number_and_is_none_when_nobody_has_data():
    dates = ['2026-10-27', '2026-10-28', '2026-10-29']
    members = [{'2026-10-27': 1.0, '2026-10-28': -2.0}, {'2026-10-27': -0.5, '2026-10-28': 3.0}, {'2026-10-27': 2.0}]
    out = CB.up20_series(members, dates)
    assert out == [['2026-10-27', 67, 3], ['2026-10-28', 50, 2], ['2026-10-29', None, 0]]
    assert len(out) == len(dates)


def test_up20_has_one_entry_per_window_date_for_a_full_20_session_window():
    dates = CB.window_dates(_calendar(30), SESSION, 20)
    out = CB.up20_series([{}], dates)
    assert len(out) == 20 and [x[0] for x in out] == dates


def test_up20_has_no_look_ahead_a_future_candle_cannot_change_the_breadth():
    cal = _calendar(22)
    closes = [100.0 + ((i * 7) % 5) - 2 for i in range(22)]          # synthetic, mixed up and down days
    base = _candles(closes, cal)
    future = base + [[1, 1, 1, 9999.0, 1000, '2026-11-02']]           # a later row that would swing every day if used
    win = CB.window_dates(cal + ['2026-11-02'], SESSION, 20)
    clean = CB.up20_series([CB.member_daily_returns(base, SESSION, win)], win)
    leaked = CB.up20_series([CB.member_daily_returns(future, SESSION, win)], win)
    assert clean == leaked
    assert all(x[0] <= SESSION for x in leaked)


def test_up20_reads_a_candle_file_row_by_row_with_the_session_cap(tmp_path):
    # the same no-look-ahead check through the file the builder reads (tmp_path, never web/public/data)
    cal = _calendar(22)
    f = tmp_path / 'AAA.json'
    rows = _candles([100.0 + i for i in range(22)], cal) + [[1, 1, 1, 500.0, 1000, '2026-11-02']]
    f.write_text(json.dumps(rows), encoding='utf-8')
    loaded = json.loads(f.read_text(encoding='utf-8'))
    win = CB.window_dates(cal, SESSION, 20)
    got = CB.member_daily_returns(loaded, SESSION, win)
    assert set(got) == set(win) and all(v > 0 for v in got.values())   # steadily rising synthetic path, no future spike
