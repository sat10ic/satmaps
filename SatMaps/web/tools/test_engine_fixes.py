"""Regression cases for the 2026-10-26 verified engine fixes and LP annotations."""
import json
from types import SimpleNamespace

import numpy as np
import pytest

import cluster_radar as CR
import edge_stats as ES
import regime as RGM
import rs_quality as RQ
import snipe_ledger as SL
import snipes as SN
from test_w3_snipes import _led, leader_panel, market, scan


def test_drawdown_adr_uses_todays_close_on_both_price_scales():
    bars = [SimpleNamespace(c=108.0, h=108.0, l=105.0) for _ in range(9)]
    bars.append(SimpleNamespace(c=100.0, h=102.0, l=98.0))
    sd = SimpleNamespace(bars=bars, adr=lambda i: 5.0, retn=lambda i, n: 1.0,
                         chain=lambda: ([1080.0] * 9 + [1000.0], [1000.0] * 10))
    radar = SimpleNamespace(S={'A': sd}, mkt_median=lambda i, n: 0.0)
    leader = CR.Radar.leaders(radar, ['A'], 9)[0]
    # Independent units route: 8 rupees / (5% of today's 100 rupees).
    expected = 8.0 / 5.0
    assert leader['dd10Adr'] == pytest.approx(expected)
    assert RQ.pullback_adr(sd, 9) == pytest.approx(expected)
    assert leader['dd10Adr'] >= CR.EXIT_LEADER_DD_ADR


@pytest.mark.parametrize('low', [np.nan, np.inf, -np.inf])
@pytest.mark.parametrize('close,price', [(94.0, 94.0), (96.0, 96.0)])
def test_missing_low_stops_at_the_observed_close(low, close, price):
    out = SL.resolve_trade(100.0, 96.0, [102.0], [low], [close])
    assert (out['exit'], out['day'], out['price']) == ('stop', 1, price)
    assert out['grossR'] <= -1.0


def test_stop_uses_close_even_when_a_finite_low_is_inconsistent():
    out = SL.resolve_trade(100.0, 96.0, [102.0], [99.0], [95.0])
    assert out['exit'] == 'stop'


def test_missing_day3_close_voids_the_time_stop():
    out = SL.resolve_trade(100.0, 96.0, [105.0] * 5, [99.0] * 5,
                           [103.0, 103.0, np.nan, 104.0, 105.0])
    assert out['void'] == 'no day-3 close'
    # The hold-five rule does not need a day-three close for its time stop,
    # but still cannot bridge an incomplete bar and claim a known result.
    assert 'void' in SL.resolve_trade(100.0, 96.0, [105.0] * 5, [99.0] * 5,
                                      [103.0, 103.0, np.nan, 104.0, 105.0], 'hold5')


def test_missing_stop_bar_cannot_turn_into_a_later_win():
    out = SL.resolve_trade(100.0, 96.0, [105.0] * 5,
                           [99.0, np.nan, 99.0, 99.0, 99.0], [103.0] * 5)
    assert out['void'] == 'no day-2 low'
    assert 'void' in SL.resolve_trade(100.0, 96.0, [], [], [103.0])


@pytest.mark.parametrize('key', ['idx', 'idx3', 'thr'])
@pytest.mark.parametrize('value', [np.nan, np.inf, -np.inf])
def test_regime_unknown_for_nonfinite_current_inputs(key, value):
    p = RGM.panel(market(), etf=set(), max_rows=None)
    core = RGM._core(p)
    core[key][-1] = value
    row = RGM._row(p, core, len(p.dates) - 1, True)
    assert row['state'] == 'UNKNOWN' and key in row['reason']
    assert row['daysSinceFlush'] is None and 'context' not in row


@pytest.mark.parametrize('lists', [{}, {'ASM': []}, {'GSM': []}, {'ASM': [], 'GSM': None}])
def test_partial_surveillance_never_allows_act(lists):
    p, _ = leader_panel()
    out = scan(p, surveillance={'lists': lists})
    assert out['candidates']
    assert all(c['status'] == 'UNKNOWN' and c['plan'] is None for c in out['candidates'])
    assert all(any('surveillance' in why for why in c['unknown']) for c in out['candidates'])


def test_lowercase_asm_without_stage_fails_closed_even_with_flags():
    p, _ = leader_panel()
    out = scan(p, surveillance={'lists': {'asm': ['L10'], 'gsm': []}}, series_flags={'L10': ['ASM1']})
    c = next(c for c in out['candidates'] if c['s'] == 'L10')
    assert c['status'] == 'UNKNOWN' and any('stage' in s for s in c['unknown'])


@pytest.mark.parametrize('adr_pct', [0.0, -1.0, np.nan, np.inf, -np.inf])
def test_nonpositive_or_nonfinite_adr_is_unknown(monkeypatch, adr_pct):
    p, _ = leader_panel()
    monkeypatch.setattr(SN.adr, 'adr20_pct', lambda *args: adr_pct)
    out = scan(p)
    assert len(out['candidates']) == 3
    assert all(c['status'] == 'UNKNOWN' and c['adrPct'] is None and c['plan'] is None for c in out['candidates'])
    assert all(any('ADR20' in s for s in c['unknown']) for c in out['candidates'])


@pytest.mark.parametrize('offset', range(1, 6))
@pytest.mark.parametrize('value', [np.nan, np.inf, -np.inf])
def test_each_missing_low_in_stop_window_is_unknown(offset, value):
    p, _ = leader_panel()
    j = list(p.syms).index('L10')
    p.low[-offset, j] = value
    c = next(c for c in scan(p)['candidates'] if c['s'] == 'L10')
    assert c['status'] == 'UNKNOWN' and c['plan'] is None
    assert 'unknown: missing low in 5-session stop window' in c['unknown']


def test_brake_compares_unrounded_mean(tmp_path):
    path = str(tmp_path / 'ledger.jsonl')
    _led(path, [(f'2026-09-{i:02d}', 'STRIKE', -0.0004, True) for i in range(1, 21)])
    brake = SL.summarize(path, write=False)['brake']
    assert brake['meanR'] == 0.0
    assert brake['active'] is True and brake['strikeMultiplier'] == SL.BRAKE_MULT


def cutoff_records():
    def rec(sym, session, outcome):
        return dict(symbol=sym, session=session, state='STRIKE', fresh=True, rank=1, outcome=outcome)
    return [rec('DONE', '2026-10-01', dict(exit='time3', date='2026-10-05', netR=-1.0,
                                         hold5NetR=5.0, hold5Exit='day5', hold5Date='2026-10-07')),
            rec('OPEN', '2026-10-02', dict(exit='day5', date='2026-10-08', netR=10.0)),
            rec('NO_DATE', '2026-10-02', dict(exit='day5', netR=20.0)),
            rec('PENDING', '2026-10-02', None),
            rec('FUTURE', '2026-10-06', dict(exit='stop', date='2026-10-06', netR=30.0))]


def test_summary_asof_counts_only_exits_known_at_cutoff(tmp_path):
    path = str(tmp_path / 'ledger.jsonl')
    recs = cutoff_records()
    SL._write(path, recs)
    out = SL.summarize(path, asof='2026-10-05', write=False)
    assert (out['records'], out['counted'], out['pending']) == (4, 1, 3)
    assert out['byState']['ALL']['all']['meanR'] == -1.0
    assert out['byState']['ALL']['hold5All']['n'] == 0
    assert len(out['curve']['STRIKE']) == 1
    assert SL.read(path) == recs  # A historical view never rewrites the source ledger.


def test_edge_stats_upto_counts_only_exits_known_at_cutoff():
    recs = cutoff_records()
    out = ES.build(recs, upto='2026-10-05')
    assert (out['records'], out['counted']) == (4, 1)
    assert out['byState']['ALL']['expectancyR'] == -1.0
    assert recs[1]['outcome']['netR'] == 10.0


def test_prior_impulse_er_excludes_the_pullback():
    # Peak at index 45, deepest preceding close at 6; the last 20 changes fall.
    c = np.r_[np.full(6, 110.0), np.linspace(100.0, 160.0, 40), np.linspace(159.0, 140.0, 14)]
    assert SN.prior_impulse_er(c) == pytest.approx(1.0)
    assert SN.efficiency(c, 20) < 0
    p, _ = leader_panel()
    for row in scan(p)['candidates']:
        j = list(p.syms).index(row['s'])
        assert row['impulseEr'] == round(SN.prior_impulse_er(p.close[:, j]), 3)


def test_prior_impulse_er_requires_ten_complete_bars():
    assert SN.prior_impulse_er(np.arange(1.0, 10.0)) is None
    assert SN.prior_impulse_er(np.arange(1.0, 11.0)) == 1.0
    c = np.arange(1.0, 61.0)
    c[-5] = np.nan
    assert SN.prior_impulse_er(c) is None
    # A new low immediately before the peak is too short to call an impulse.
    c = np.r_[np.linspace(100.0, 150.0, 59), 90.0, 160.0]
    assert SN.prior_impulse_er(c) is None


def test_supply_and_gave_back_tiers_preserve_remaining_rank_order():
    def row(s, wall=False, back=False, er=0.5):
        return dict(s=s, supplyWall=wall, gaveItBack=back, er60=er, rs63=90.0, themeBreadth=50.0, impulseEr=0.8)
    rows = [row('BOTH', True, True, 1.0), row('WALL', True, False, 1.0), row('BACK', False, True, 1.0),
            row('CLEAN', False, False, 0.1), row('HIGH_ER', False, False, 0.9)]
    # W3b: supply wall and gave-it-back are ONE demotion tier now; inside it the remaining keys (here a symbol tie) decide
    assert [r['s'] for r in sorted(rows, key=SN.rank_key)] == ['HIGH_ER', 'CLEAN', 'BACK', 'BOTH', 'WALL']


@pytest.mark.parametrize('room,wall,above', [(None, False, False), (1.0, False, False),
                                            (0.99, True, False), (0.5, True, False), (0.49, True, True)])
def test_supply_wall_fields_do_not_gate_act(monkeypatch, room, wall, above):
    p, _ = leader_panel()
    def supply(highs, entry):
        risk = entry - min(p.low[-5:, list(p.syms).index('L10')])
        # All candidates use the same risk ratio for this test via the monkeypatch below.
        return None if room is None else entry + room * risk
    # Restrict assertions to L10, whose exact risk the supply fixture uses.
    monkeypatch.setattr(SN, 'first_supply', supply)
    c = next(c for c in scan(p)['candidates'] if c['s'] == 'L10')
    assert (c['supplyWall'], c['timeStopAboveSupply']) == (wall, above)
    assert c['status'] == 'STALK' and c['plan'] is not None
    if above: assert 'day-3' in c['hint'] and 'supply' in c['hint']


def test_gave_it_back_uses_last40_panel_bars_and_adds_chip(monkeypatch):
    p, _ = leader_panel()
    j = list(p.syms).index('L10')
    # Keep today's close / RS windows unchanged; plant a 10% jump ten days ago.
    p.close[-11, j] = p.close[-12, j] * 1.10
    p.high[-11, j] = p.close[-11, j] * 1.01
    p.low[-11, j] = p.close[-1, j] * 1.01
    monkeypatch.setattr(SN, 'footprint', lambda *args: None)
    c = next(c for c in scan(p)['candidates'] if c['s'] == 'L10')
    assert c['gaveItBack'] is True and 'GAVE IT BACK' in c['chips']
    assert c['status'] == 'STALK'
    closes, lows = [100.0] * 60, [99.0] * 60
    closes[20] = 108.0; lows[20] = 101.0  # oldest included day in the 40-session window
    assert SN.gave_it_back(closes, lows) is True
    lows[20] = 100.0
    assert SN.gave_it_back(closes, lows) is False  # below is strict
    closes[20] = 100.0; closes[19] = 108.0; lows[19] = 101.0
    assert SN.gave_it_back(closes, lows) is False  # 41 sessions ago is excluded


@pytest.mark.parametrize('open_,high,low,close,status,price', [
    (100.0, 110.0, 90.0, 101.0, 'RECLAIMED', 101.0),  # DCR exactly 0.55
    (101.0, 110.0, 90.0, 101.0, 'WAIT_RECLAIM', 110.0),
    (99.0, 110.0, 90.0, 100.0, 'WAIT_RECLAIM', 110.0),
    (99.0, 100.0, 100.0, 100.0, 'WAIT_RECLAIM', 100.0),
    (None, 110.0, 90.0, 105.0, 'WAIT_RECLAIM', 110.0),
])
def test_reclaim_trigger_boundary_and_missing_bar(open_, high, low, close, status, price):
    trigger = SN.reclaim_trigger(open_, high, low, close)
    assert (trigger['status'], trigger['price']) == (status, price)
    assert trigger['why']


def test_reclaim_uses_todays_bhav_open_without_changing_act(monkeypatch):
    p, _ = leader_panel()
    bars = {str(s): SimpleNamespace(o=float(p.close[-1, j]) * 1.01) for j, s in enumerate(p.syms)}
    monkeypatch.setattr(SN, '_bhav_day', lambda session: bars)
    monkeypatch.setattr(SN, 'footprint', lambda *args: None)
    out = scan(p)
    assert all(c['trigger']['status'] == 'WAIT_RECLAIM' and c['status'] == 'STALK' for c in out['candidates'])
    for c in out['candidates']:
        j = list(p.syms).index(c['s'])
        assert c['trigger']['price'] == round(float(p.high[-1, j]), 2)


def test_strategy_registry_entries_are_untested_with_conditioned_plans():
    path = SN.os.path.join(SN.SAT, 'design', 'data', 'feature_registry.json')
    with open(path, encoding='utf-8') as fh:
        features = {f['id']: f for f in json.load(fh)['features']}
    for fid in ('lp_reclaim_entry', 'lp_supply_wall_demote', 'lp_gave_it_back_demote', 'impulse_er_prior_leg'):
        feature = features[fid]
        assert feature['status'] == 'UNTESTED' and feature['hypothesis']
        assert 'close-entry' in feature['plannedTest'] and 'reclaim-entry' in feature['plannedTest']
        assert 'section 16' in feature['plannedTest']


def tracking_radar(dates, detections):
    """Exercise the real tracking loop without the unrelated metric/state maths."""
    radar = object.__new__(CR.Radar)
    radar.N = len(dates)
    radar.u = SimpleNamespace(dates=dates)
    radar.groups = {'sub': {}, 'industry': {}, 'super': {}}
    radar.detect_clusters = lambda i: detections.get(dates[i], [])
    radar.metrics = lambda members, i: None
    return radar


def cluster(members):
    return dict(members=members, label='synthetic', meanRho=0.9, rhoUsed=0.8,
                nullPassed=True, nullClusters=0.0)


def test_emergent_ids_do_not_depend_on_detection_order():
    dates = [f'2026-01-{i:02d}' for i in range(1, 31)]
    a, b = cluster(['A', 'B', 'C', 'D']), cluster(['W', 'X', 'Y', 'Z'])
    left = tracking_radar(dates, {dates[25]: [a, b]})
    right = tracking_radar(dates, {dates[25]: [b, dict(a, members=list(reversed(a['members'])))]})
    left.run(5); right.run(5)
    ids = lambda radar: {tuple(sorted(mm['members'])): gid for gid, mm in radar.mem.items()}
    assert ids(left) == ids(right) and len(ids(left)) == 2


def test_emergent_ids_survive_rolling_window_and_membership_drift():
    from test_cluster_radar import weekdays
    dates = weekdays(45)
    detections = {d: [cluster(['A', 'B', 'C', 'D'] if i < 30 else ['A', 'B', 'C', 'E'])]
                  for i, d in enumerate(dates) if i >= 24}
    first = tracking_radar(dates[:40], detections)
    first.run(16)  # cluster is born on row 24
    old_id = next(iter(first.emergent_history[dates[39]]))
    # A new process, one more day, a shifted input panel and the same score length.
    rolled = tracking_radar(dates[1:41], detections)
    rolled.run(16, prior_history=first.emergent_history)
    assert next(iter(rolled.emergent_history[dates[40]])) == old_id
    assert rolled.emergent_history[dates[40]][old_id]['birth'] == dates[24]
    assert rolled.emergent_history[dates[40]][old_id]['core'] == ['A', 'B', 'C', 'D']


def test_future_cluster_snapshot_cannot_seed_a_past_replay():
    from test_cluster_radar import weekdays
    dates = weekdays(35)
    detections = {dates[25]: [cluster(['A', 'B', 'C', 'D'])]}
    clean = tracking_radar(dates, detections)
    clean.run(10)
    future = {dates[-1]: {'emg:from-the-future': dict(members=['A', 'B', 'C', 'D'], last=dates[-1])}}
    replay = tracking_radar(dates, detections)
    replay.run(10, prior_history=future)
    assert set(replay.mem) == set(clean.mem)


def test_cluster_history_roundtrips_through_the_existing_output(tmp_path):
    from test_cluster_radar import weekdays
    dates = weekdays(40)
    detections = {d: [cluster(['A', 'B', 'C', 'D'])] for d in dates[24:]}
    first = tracking_radar(dates, detections)
    first.run(16)
    path = tmp_path / 'cluster_radar.json'
    path.write_text(json.dumps({'emergentTrackHistory': first.emergent_history}), encoding='utf-8')
    persisted = CR.load_track_history(path)
    second = tracking_radar(dates, detections)
    second.run(15, prior_history=persisted)
    assert set(second.mem) == set(first.mem)
    assert CR.load_track_history(tmp_path / 'absent.json') == {}
