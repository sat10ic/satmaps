import numpy as np
import pytest

from . import exits, r5_run, sprintcore, survival


PROFILE = dict(risk_per_trade_pct=2, heat_pct=100, max_positions=20, entries_per_day=20, entries_per_week=20)


def test_entries_precede_unknown_time_exits_and_same_day_positions_close():
    trades = [dict(entry=i, exit=3, netR=-1, order=i, stock=i) for i in range(3)]
    trades.append(dict(entry=3, exit=3, netR=1, order=3, stock=3))
    result = survival.simulate(trades, True, np.zeros(5, dtype=int), PROFILE)
    assert result['mean_size_multiplier'] == 1.0
    assert result['closed'] == 4
    assert result['halving_hits_3_loss'] == 1


def test_capacity_not_released_by_same_day_exit_before_entry():
    profile = dict(PROFILE, max_positions=1)
    trades = [dict(entry=0, exit=1, netR=1, order=0, stock=0),
              dict(entry=1, exit=2, netR=1, order=1, stock=1)]
    result = survival.simulate(trades, False, np.zeros(3, dtype=int), profile)
    assert result['trades_taken'] == 1 and result['skipped']['max_positions'] == 1


def test_ruin_proxy_compounds_equity():
    assert .98 ** 30 > .5
    assert survival.ruin_proxy(np.full(30, -1.0), False, n=1) == 0.0


def test_invalid_exit_order_refused():
    with pytest.raises(ValueError, match='exit precedes entry'):
        survival.simulate([dict(entry=2, exit=1, netR=-1, order=0, stock=0)], False, np.zeros(3), PROFILE)


def test_old_or_changed_signal_cache_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(sprintcore, 'SIG_DIR', tmp_path)
    monkeypatch.setattr(sprintcore, 'signal_source_fingerprint', lambda: 'current')
    path = tmp_path / 'X.npz'
    np.savez(path, ok=np.array([True]))
    with pytest.raises(RuntimeError, match='stale or unattributed signal cache'):
        sprintcore.signals('X', {})
    np.savez(path, source_fingerprint=np.array('previous'))
    with pytest.raises(RuntimeError, match='stale or unattributed signal cache'):
        sprintcore.signals('X', {})


def test_old_event_cache_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(sprintcore, 'EV_DIR', tmp_path)
    monkeypatch.setattr(sprintcore, 'signal_source_fingerprint', lambda: 'current')
    np.savez(tmp_path / 'X__BASELINE.npz', netR=np.array([1.]), day=np.array([1]))
    with pytest.raises(RuntimeError, match='stale or unattributed event cache'):
        r5_run.pooled_trades(['X'], {})


def test_exit_before_missing_bar_is_retained_and_unclosed_trade_censored():
    leg = dict(partial=None, frac=0, be=None, trail='EMA21', trims=(), close_rule='ONE')
    o = np.array([[10., np.nan], [10., np.nan]])
    h = np.array([[10.2, np.nan], [10.2, np.nan]])
    low = np.array([[8.9, np.nan], [9.5, np.nan]])
    c = np.array([[10., np.nan], [10., np.nan]])
    trail = np.full((2, 2), 9.)
    result = exits.simulate_leg(leg, np.full(2, 10.), np.full(2, 10.), np.full(2, 9.), np.ones(2),
                                np.zeros(2), np.zeros(2), o, h, low, c, {'EMA21': trail}, 2)
    assert result['netR'][0] == -1 and not result['censored'][0]
    assert np.isnan(result['netR'][1]) and result['censored'][1]


def test_ipo_taxonomy_refuses_unverified_listing():
    with pytest.raises(RuntimeError, match='authoritative IPO kind or verified listing date'):
        sprintcore.candidate_aux({}, {}, None, need_fp=False, need_ipo=True)
