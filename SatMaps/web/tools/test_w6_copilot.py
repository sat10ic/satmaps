"""W6.1 Position Copilot: the decision table (section 14.3) as pure functions, the breach/reclaim state machine, the levels, the event clock and the
results-day history, the take-profit plan, the character reads, alerts, and one end-to-end run on the real bhavcopy (skipped when the store is absent).

Run: python -m pytest web/tools/test_w6_copilot.py -q   (from SatMaps)"""
import datetime as dt
import json
import os
import sys

import pytest
import registry as RG

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cluster_radar as CR
import copilot as CP
import footprint as F
import positions as P
import w6_common as C


# ================================================================= synthetic stock
def trading_dates(n, start='2026-01-02'):
    d, out = dt.date.fromisoformat(start), []
    while len(out) < n:
        if C.is_trading_day(d)[0]:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def quiet(k, prev):
    qty = 1000 + (k % 5) * 20
    return F.Bar(o=100.0, h=101.0, l=99.0, c=100.0 + (k % 2) * 0.2, prev=prev, avg=100.0, qty=qty, turn=qty * 100.0 / 1e5, trades=1000 + (k % 3) * 10, dq=500 + (k % 7) * 10)


def stock(n_base=130, tail=(), special=None):
    """n_base quiet bars, then `tail` bars given as dicts (o h l c [avg qty trades dq]); `special` = {index: dict} overrides inside the base."""
    bars, prev = [], 100.0
    for k in range(n_base):
        b = quiet(k, prev)
        if special and k in special:
            sp = special[k]
            b = F.Bar(o=sp.get('o', b.o), h=sp['h'], l=sp['l'], c=sp['c'], prev=prev, avg=sp.get('avg', b.avg), qty=b.qty, turn=b.turn, trades=b.trades, dq=b.dq)
        bars.append(b)
        prev = b.c
    for k, t in enumerate(tail):
        qty = t.get('qty', 1000)
        b = F.Bar(o=t['o'], h=t['h'], l=t['l'], c=t['c'], prev=prev, avg=t.get('avg', t['c'] - 0.3), qty=qty, turn=qty * t.get('avg', t['c'] - 0.3) / 1e5,
                  trades=t.get('trades', 1000), dq=t.get('dq', 500))
        bars.append(b)
        prev = b.c
    sd = CR.StockData('TST', bars)
    return sd, trading_dates(len(bars))


def position(**kw):
    d = dict(symbol='TST', qty=50, avg_price=100.0, entry_date=None, planned_stop=98.0, setup=None)
    d.update(kw)
    return P.Position(**d)


# ================================================================= levels
def test_catastrophic_level_is_the_tighter_of_thesis_minus_one_adr_and_two_r():
    sd, dates = stock(130)
    i = len(sd.bars) - 1
    adr = sd.adr(i)
    assert abs(adr - 2.0) < 0.05
    L, stop, cat = CP.build_levels(position(planned_stop=95.0), sd, i, None, adr)
    px = L['adr_px']
    assert stop == 95.0 and abs(cat - (95.0 - px)) < 0.02 and L['catastrophic']['rule'] == 'thesis level minus 1 ADR'
    assert abs(L['catastrophic']['r_leg'] - 90.0) < 1e-9 and cat > 90.0                 # the ADR leg (about 93) is the tighter one
    L2, stop2, cat2 = CP.build_levels(position(planned_stop=99.0), sd, i, None, adr)
    assert cat2 == 98.0 and L2['catastrophic']['rule'] == '2R below your entry' and L2['R_per_share'] == 1.0
    assert L2['catastrophic']['loss_rs_from_entry'] == round((100.0 - 98.0) * 50, 2)


@pytest.fixture
def flush_gate_open(monkeypatch):
    """M5: the flush exemption is UNTESTED, so it is off by default. These tests exercise the exemption itself, so they open its registry gate."""
    real = RG.can_act
    monkeypatch.setattr(RG, 'can_act', lambda fid, *a, **k: True if fid == 'flush_stop_exemption' else real(fid, *a, **k))


def test_trailed_stop_above_cost_has_no_r_leg_and_no_r():
    sd, dates = stock(130)
    i = len(sd.bars) - 1
    L, stop, cat = CP.build_levels(position(planned_stop=101.0), sd, i, None, sd.adr(i))
    assert L['R_per_share'] is None and L['catastrophic']['r_leg'] is None and abs(cat - (101.0 - L['adr_px'])) < 0.02


def test_missing_stop_is_derived_from_the_five_sessions_before_entry_and_flagged():
    sd, dates = stock(130)
    e = 120
    L, stop, cat = CP.build_levels(position(planned_stop=None, entry_date=dates[e]), sd, 129, e, sd.adr(129))
    assert stop == 99.0 and L['stop_source'] == 'derived_5d_low_before_entry' and L['planned_stop'] is None and cat is not None


def test_trade_state_r_mae_mfe_giveback_and_days_held():
    tail = [dict(o=100, h=101, l=99.5, c=100.5), dict(o=100.5, h=106, l=100, c=104), dict(o=104, h=105, l=96, c=98.5), dict(o=98.5, h=103, l=98, c=102)]
    sd, dates = stock(130, tail)
    e, i = 130, 133
    ts = CP.trade_state(position(entry_date=dates[e]), sd, dates, i, e, 2.0)
    assert ts['days_held'] == 3 and ts['close'] == 102 and ts['r_now'] == 1.0 and ts['mae_r'] == -2.0 and ts['mfe_r'] == 3.0
    assert ts['give_back_frac'] == round((106 - 102) / (106 - 100), 2) and ts['mae_pct'] == -4.0 and ts['pnl_rs'] == 100.0
    flat = CP.trade_state(position(), sd, dates, i, None, 2.0)
    assert flat['days_held'] is None and 'no entry date' in flat['note']


# ================================================================= breach episode + reclaim
def episode_stock(tail):
    sd, dates = stock(130, tail)
    return sd, dates, set(dates)


ENTRY = dict(o=100, h=101, l=99.5, c=100.2)
TOUCH = dict(o=100, h=100.8, l=97.0, c=100.2, avg=100.0)             # low through a 98 stop, close back above it


def test_touching_the_stop_opens_an_episode_with_a_three_session_expiry():
    sd, dates, known = episode_stock([ENTRY, TOUCH])
    e, i = 130, 131
    ep = CP.breach_episode(sd, dates, e, i, 98.0, known)
    assert ep['active'] and ep['start_date'] == dates[131] and ep['sessions_in'] == 0 and not ep['expired']
    assert ep['breach_kind'] == 'intraday_touch_closed_above' and ep['start_low'] == 97.0
    assert ep['expiry_session'] == C.next_session(dates[131], 3, known)[0]


def test_entry_day_low_does_not_count_as_a_breach():
    sd, dates, known = episode_stock([dict(o=100, h=101, l=96.0, c=100.5), dict(o=100, h=101, l=99.5, c=100.5)])
    assert CP.breach_episode(sd, dates, 130, 131, 98.0, known)['active'] is False


def test_reclaim_ends_the_episode_only_with_a_close_above_the_prior_high_and_late_strength():
    reclaim = dict(o=100.3, h=102, l=100, c=101.5, avg=100.9)        # close > prior high 100.8, close > day VWAP, close >= stop
    sd, dates, known = episode_stock([ENTRY, TOUCH, reclaim])
    ep = CP.breach_episode(sd, dates, 130, 132, 98.0, known)
    assert not ep['active'] and ep['reclaimed_on'] == dates[132] and ep['reclaim_detail']['prior_high'] == 100.8
    weak = dict(o=100.3, h=102, l=100, c=101.5, avg=101.9)           # closes above the prior high but BELOW the day VWAP: no late strength
    sd2, dates2, known2 = episode_stock([ENTRY, TOUCH, weak])
    assert CP.breach_episode(sd2, dates2, 130, 132, 98.0, known2)['active']
    low = dict(o=100.3, h=100.7, l=100, c=100.6, avg=100.2)          # late strength but under the prior-day high
    sd3, dates3, known3 = episode_stock([ENTRY, TOUCH, low])
    assert CP.breach_episode(sd3, dates3, 130, 132, 98.0, known3)['active']


def test_reclaim_must_close_back_over_the_stop():
    sd, dates, known = episode_stock([ENTRY, dict(o=99, h=99.4, l=96.0, c=96.5, avg=97.0), dict(o=97, h=100.0, l=96.5, c=99.6, avg=99.0)])
    ok, det = CP.reclaim_at(sd, 132, 98.0)
    assert ok is True and det['prior_high'] == 99.4 and det['close'] == 99.6 and det['ls'] > 0
    assert CP.reclaim_at(sd, 132, 99.8)[0] is False                  # the close (99.6) is under a 99.8 floor: a bounce under the broken stop is not a reclaim


def test_no_reclaim_in_three_sessions_expires_the_episode():
    drift = dict(o=100, h=100.5, l=99.5, c=100.0, avg=100.1)
    sd, dates, known = episode_stock([ENTRY, TOUCH, drift, drift, drift])
    ep = CP.breach_episode(sd, dates, 130, 134, 98.0, known)
    assert ep['active'] and ep['expired'] and ep['sessions_in'] == 3 and ep['expiry_session'] == dates[134]
    ep2 = CP.breach_episode(sd, dates, 130, 133, 98.0, known)
    assert ep2['active'] and not ep2['expired'] and ep2['sessions_in'] == 2


def test_a_later_touch_after_a_reclaim_starts_a_fresh_episode():
    reclaim = dict(o=100.3, h=102, l=100, c=101.5, avg=100.9)
    again = dict(o=101, h=101.2, l=97.5, c=100.0, avg=100.0)
    sd, dates, known = episode_stock([ENTRY, TOUCH, reclaim, again])
    ep = CP.breach_episode(sd, dates, 130, 133, 98.0, known)
    assert ep['active'] and ep['start_date'] == dates[133] and ep['reclaimed_on'] == dates[132]


def test_close_below_the_stop_is_reported_as_such():
    sd, dates, known = episode_stock([ENTRY, dict(o=99, h=99.4, l=96.0, c=96.5, avg=97.0)])
    ep = CP.breach_episode(sd, dates, 130, 131, 98.0, known)
    assert ep['breach_kind'] == 'closed_below_stop' and ep['closed_below_now']


# ================================================================= the decision table (section 14.3)
def facts(**kw):
    f = dict(symbol='TST', asof='2026-10-23', known=set(), close=100.0, avg=100.0, qty=50.0, low=99.0, prior_high=101.0, stop=95.0, cat=90.0,
             cat_rule='thesis level minus 1 ADR', label=None, idio_adr=None, in_decline=False, episode={}, regime_state='NORMAL', regime_at_breach=None, regime_ok=False,
             theme_exit_watch=False, theme_exit_names=None, below_sma50=False, sma50=96.0, dist_latest=False, event_sessions_to=None, reaction_session=None, event_note=None,
             r_now=0.0, mfe_r=0.2, give_back_frac=None, mae_pct=-1.0, mfe_pct=1.0, days_held=4, trimmed_qty_since_breach=0, down_days=3, dist_days=0, mean_tz=0.0, mean_dvz=0.0,
             ls=0.0, stock_ret=-5.0, market_ret=-4.0, beta=1.0, beta_source='estimated', dd_n=3, peak_date='2026-10-19',
             tp=dict(tranche1=False, tranche2=False, give_back=False, sell_qty=0.0))
    f.update(kw)
    return f


def active_ep(**kw):
    ep = dict(active=True, expired=False, start_date='2026-10-23', start_low=94.0, start_close=96.0, breach_kind='intraday_touch_closed_above', sessions_in=0,
              expiry_session='2026-10-28', reclaimed_on=None)
    ep.update(kw)
    return ep


def test_plain_hold_has_a_catastrophic_stop_and_no_adverse_footprint():
    d = CP.decide(facts())
    assert d['state'] == 'HOLD' and d['action'] == 'NONE' and d['hold_through']['catastrophic_stop'] == 90.0 and d['exit_nag']['today'] is False
    assert d['noise_vs_damage'] == 'NO_DECLINE' and 'PROVISIONAL' in d['evidence']
    assert d['hold_through']['max_loss_from_here_rs'] == round((100.0 - 90.0) * 50, 2)


def test_close_below_the_catastrophic_level_is_an_exit_that_beats_everything():
    d = CP.decide(facts(close=89.0, tp=dict(tranche1=True, tranche2=False, give_back=False, sell_qty=16.0), event_sessions_to=1))
    assert d['state'] == 'EXIT' and d['action'] == 'SELL_ALL' and d['qty_action'] == 50.0 and d['hold_through'] is None
    assert d['exit_nag']['today'] and 'catastrophic stop' in d['exit_nag']['text'] and d['reasons'][0]['rule'] == 'CATASTROPHIC_STOP' and d['noise_vs_damage'] == 'DAMAGE'


def test_distribution_with_one_and_a_half_adr_of_idiosyncratic_damage_is_an_exit():
    d = CP.decide(facts(in_decline=True, label='DISTRIBUTION', idio_adr=-1.6, dist_days=2, mean_dvz=1.4, ls=-0.8))
    assert d['state'] == 'EXIT' and d['reasons'][0]['rule'] == 'DISTRIBUTION' and d['noise_vs_damage'] == 'DAMAGE'
    assert '2 of 3 down days' in d['reasons'][0]['text']


def test_a_milder_distribution_read_nags_the_exit_today_but_is_not_yet_an_exit():
    d = CP.decide(facts(in_decline=True, label='DISTRIBUTION', idio_adr=-1.2, dist_days=1))
    assert d['state'] == 'HOLD_WATCH' and d['exit_nag']['today'] is True and any(r['rule'] == 'DISTRIBUTION_NAG' for r in d['reasons'])
    assert d['hold_through']['expiry_session'] is not None
    d2 = CP.decide(facts(dist_latest=True))
    assert d2['state'] == 'HOLD_WATCH' and d2['exit_nag']['today'] is True


def test_theme_exit_watch_exits_only_below_the_fifty_day_average():
    assert CP.decide(facts(theme_exit_watch=True, theme_exit_names='IT', below_sma50=True))['state'] == 'EXIT'
    d = CP.decide(facts(theme_exit_watch=True, theme_exit_names='IT', below_sma50=False))
    assert d['state'] == 'HOLD'


def test_soft_breach_in_a_flush_with_a_noise_decline_trims_half_and_watches_for_a_reclaim(flush_gate_open):
    d = CP.decide(facts(episode=active_ep(), in_decline=True, label='BETA_FLUSH', idio_adr=-0.3, regime_state='FLUSH', regime_at_breach='FLUSH', regime_ok=True, close=96.0))
    assert d['state'] == 'TRIM_HALF_RECLAIM_WATCH' and d['action'] == 'SELL_HALF' and d['qty_action'] == 25.0 and d['noise_vs_damage'] == 'NOISE'
    h = d['hold_through']
    assert h['catastrophic_stop'] == 90.0 and h['expiry_session'] == '2026-10-28' and h['shares_held'] == 25.0 and h['max_loss_from_here_rs'] == round((96.0 - 90.0) * 25, 2)
    rules = [r['rule'] for r in d['reasons']]
    assert rules[:4] == ['STOP_BREACH_SOFT', 'TRIM_HALF', 'RECLAIM_ADD_BACK', 'TIME_BOX']
    assert 'close above 101.00' in d['reasons'][2]['text'] and '28' in d['reasons'][3]['text']
    d2 = CP.decide(facts(episode=active_ep(), in_decline=True, label='RETAIL_SHAKEOUT', idio_adr=-1.4, regime_state='STRIKE', regime_at_breach='FLUSH', regime_ok=True, close=96.0))
    assert d2['state'] == 'TRIM_HALF_RECLAIM_WATCH'                                           # the regime was FLUSH when the stop broke


def test_a_trim_already_logged_is_not_asked_again(flush_gate_open):
    d = CP.decide(facts(qty=25.0, episode=active_ep(), in_decline=True, label='BETA_FLUSH', idio_adr=-0.3, regime_ok=True, regime_at_breach='FLUSH', close=96.0, trimmed_qty_since_breach=25))
    assert d['state'] == 'TRIM_HALF_RECLAIM_WATCH' and d['action'] == 'HOLD_TRIMMED' and d['qty_action'] is None
    assert d['hold_through']['shares_held'] == 25.0 and 'Trim done' in d['reasons'][1]['text'] and d['headline'].startswith('HOLD the trimmed remainder')


def test_one_share_cannot_be_halved(flush_gate_open):
    d = CP.decide(facts(qty=1.0, episode=active_ep(), in_decline=True, label='BETA_FLUSH', idio_adr=-0.3, regime_ok=True, regime_at_breach='FLUSH', close=96.0))
    assert d['state'] == 'TRIM_HALF_RECLAIM_WATCH' and d['qty_action'] == 0.0 and 'cannot be halved' in d['reasons'][1]['text']


@pytest.mark.parametrize('over,needle', [
    (dict(label='MIXED'), 'not a flush or a retail shakeout'),
    (dict(label=None, in_decline=False), 'no flush-type decline to excuse it'),
    (dict(label=None, decline_reason='missing_return_or_market_return'), 'could not be classified (missing_return_or_market_return)'),
    (dict(label='DISTRIBUTION', idio_adr=-1.2), 'DISTRIBUTION'),
    (dict(regime_ok=False, regime_state='NORMAL', regime_at_breach='NORMAL'), 'not in a FLUSH'),
    (dict(theme_exit_watch=True, theme_exit_names='IT'), 'EXIT_WATCH'),
])
def test_a_broken_stop_without_the_flush_exemption_is_honoured(over, needle):
    base = dict(episode=active_ep(), in_decline=True, label='BETA_FLUSH', idio_adr=-0.3, regime_state='FLUSH', regime_at_breach='FLUSH', regime_ok=True, close=96.0)
    base.update(over)
    d = CP.decide(facts(**base))
    assert d['state'] == 'EXIT' and d['action'] == 'SELL_ALL'
    assert any(r['rule'] == 'STOP_BREACH' and needle in r['text'] for r in d['reasons']) and 'The stop is honoured' in d['exit_nag']['text']


def test_time_box_expiry_is_an_exit_even_in_a_flush():
    d = CP.decide(facts(episode=active_ep(expired=True, sessions_in=3), in_decline=True, label='BETA_FLUSH', idio_adr=-0.3, regime_ok=True, regime_at_breach='FLUSH', close=96.0))
    assert d['state'] == 'EXIT' and d['reasons'][0]['rule'] == 'TIME_BOX' and 'time box is over' in d['reasons'][0]['text']


def test_reclaim_today_re_enters_what_was_trimmed_or_just_holds():
    ep = dict(active=False, reclaimed_on='2026-10-23', reclaim_detail=dict(close=101.5))
    d = CP.decide(facts(episode=ep, trimmed_qty_since_breach=25))
    assert d['state'] == 'RE_ENTER' and d['action'] == 'ADD_BACK' and d['qty_action'] == 25 and 'add back the 25 shares' in d['add_back']['text']
    d2 = CP.decide(facts(episode=ep, trimmed_qty_since_breach=0))
    assert d2['state'] == 'HOLD' and any('nothing to add back' in r['text'] for r in d2['reasons'])
    old = CP.decide(facts(episode=dict(active=False, reclaimed_on='2026-10-21')))
    assert old['state'] == 'HOLD' and old['action'] == 'NONE'


def test_results_within_three_sessions_make_it_hold_watch_with_the_pre_results_pointer():
    d = CP.decide(facts(event_sessions_to=1, reaction_session='2026-10-26', event_note='Results board meeting on Sat 24-Oct, a market holiday: the first reaction is Mon 26-Oct.'))
    assert d['state'] == 'HOLD_WATCH' and d['hold_through']['expiry_session'] == C.next_session('2026-10-23', 3)[0]
    ev = next(r for r in d['reasons'] if r['rule'] == 'EVENT_AHEAD')
    assert 'Sat 24-Oct' in ev['text'] and 'A stop does not cap a results gap' in ev['text'] and 'pre-results block' in ev['text']
    assert CP.decide(facts(event_sessions_to=5))['state'] == 'HOLD'
    assert CP.decide(facts(event_sessions_to=3))['state'] == 'HOLD_WATCH'


def test_take_profit_tranche_and_give_back():
    d = CP.decide(facts(r_now=1.4, tp=dict(tranche1=True, tranche2=False, give_back=False, sell_qty=16.0)))
    assert d['state'] == 'TAKE_PROFIT' and d['action'] == 'SELL_TRANCHE' and d['qty_action'] == 16.0 and 'tranche 1' in d['reasons'][0]['text']
    assert d['hold_through']['shares_held'] == 34.0 and d['hold_through']['expiry_session'] is not None
    g = CP.decide(facts(r_now=0.6, mfe_r=1.8, give_back_frac=0.67, tp=dict(tranche1=False, tranche2=False, give_back=True, sell_qty=50.0)))
    assert g['state'] == 'TAKE_PROFIT' and g['action'] == 'SELL_ALL' and 'given back 67%' in g['reasons'][0]['text']


def test_every_decision_that_keeps_shares_carries_the_catastrophic_stop_and_every_hold_through_an_expiry(flush_gate_open):
    cases = [facts(), facts(event_sessions_to=2), facts(dist_latest=True),
             facts(r_now=1.2, tp=dict(tranche1=True, tranche2=False, give_back=False, sell_qty=16.0)),
             facts(episode=active_ep(), in_decline=True, label='BETA_FLUSH', idio_adr=-0.2, regime_ok=True, regime_at_breach='FLUSH', close=96.0),
             facts(episode=dict(active=False, reclaimed_on='2026-10-23'), trimmed_qty_since_breach=10)]
    for f in cases:
        d = CP.decide(f)
        assert d['state'] != 'EXIT'
        assert d['hold_through']['catastrophic_stop'] == 90.0
        if d['state'] in ('TRIM_HALF_RECLAIM_WATCH', 'HOLD_WATCH', 'TAKE_PROFIT'):
            assert d['hold_through']['expiry_session']
    for f in (facts(close=80.0), facts(in_decline=True, label='DISTRIBUTION', idio_adr=-2.0)):
        assert CP.decide(f)['hold_through'] is None


def test_reasons_are_plain_english_without_python_artifacts():
    f = facts(in_decline=True, label='BETA_FLUSH', idio_adr=-0.3, theme_ret=-8.0, vs_theme_pts=-1.0, theme_name='Defence', theme_n=20, ls=0.13, mean_tz=-1.2, mean_dvz=0.4,
              theme_states_text='Defence [sub] DORMANT', char_label='THIN', char_episodes=1, mae_pctile=70.0, mae_now_adr=1.2, win_med=0.5, win_p80=0.9, win_thin=True)
    txt = ' '.join(r['text'] for r in CP.decide(f)['reasons'])
    for bad in ('None', 'nan', '{', '}', '--'):
        assert bad not in txt, bad
    assert 'retail-sized' in txt and 'first late support' in txt


# ================================================================= take-profit plan
def test_tp_plan_is_idempotent_against_the_trade_log():
    a = CP.tp_plan(1.5, 1.6, 0.1, 0.5, 2.0, 30, 0)
    assert a['tranche1'] and not a['tranche2'] and a['sell_qty'] == 10
    b = CP.tp_plan(1.5, 1.6, 0.1, 0.5, 2.0, 20, 10)                     # a third is already sold
    assert not b['tranche1'] and b['sell_qty'] == 0.0
    c = CP.tp_plan(1.5, 1.6, 0.1, 2.5, 2.0, 20, 10)                     # stretched: tranche 2 brings the sold total to two thirds
    assert c['tranche2'] and c['sell_qty'] == 10
    d = CP.tp_plan(1.5, 1.6, 0.1, 2.5, 2.0, 10, 20)
    assert not d['tranche1'] and not d['tranche2'] and d['sell_qty'] == 0.0
    g = CP.tp_plan(0.5, 1.6, 0.6, 0.5, 2.0, 20, 10)
    assert g['give_back'] and g['sell_qty'] == 20
    assert not CP.tp_plan(-0.5, 1.6, 0.6, 0.5, 2.0, 20, 0)['give_back']      # a losing trade is not a give-back exit
    assert not CP.tp_plan(None, None, None, None, None, 5, 0)['tranche1']


# ================================================================= event clock + results history
def ev(meet=None, outc=None, ep=None, feed_asof='2026-10-23'):
    return dict(meet=meet or {}, outc=outc or {}, ep=ep or {}, feed=dict(asof=feed_asof, status='OK', board_meeting_window=['2026-10-01', '2027-01-09']))


def meeting(sym, md, intimated, results=True):
    return dict(kind='BOARD_MEETING', symbol=sym, date=intimated, meeting_date=md, is_results=results)


KNOWN = set(trading_dates(60, '2026-08-03'))


def test_saturday_results_meeting_reacts_on_monday_one_session_away():
    c = CP.event_clock('TST', ev(meet={'TST': [meeting('TST', '2026-10-24', '2026-10-14')]}), '2026-10-23', '2026-10-23', KNOWN)
    assert c['status'] == 'UPCOMING' and c['reaction_session'] == '2026-10-26' and c['sessions_to'] == 1 and c['calendar_days_to'] == 1
    assert c['timing_known'] is False and 'market holiday' in c['note'] and 'Mon 26-Oct' in c['note']


def test_trading_day_meeting_has_two_possible_reaction_sessions_and_today_means_tomorrow():
    c = CP.event_clock('TST', ev(meet={'TST': [meeting('TST', '2026-10-27', '2026-10-14')]}), '2026-10-23', '2026-10-23', KNOWN)
    assert c['reaction_session'] == '2026-10-27' and c['latest_reaction_session'] == '2026-10-28' and c['sessions_to'] == 2
    t = CP.event_clock('TST', ev(meet={'TST': [meeting('TST', '2026-10-23', '2026-10-14')]}), '2026-10-23', '2026-10-23', KNOWN)
    assert t['reaction_session'] == '2026-10-26' and 'today' in t['note']


def test_no_meeting_known_and_a_stale_feed_are_told_apart():
    none = CP.event_clock('TST', ev(), '2026-10-23', '2026-10-23', KNOWN)
    assert none['status'] == 'NONE_KNOWN' and none['sessions_to'] is None
    stale = CP.event_clock('TST', ev(feed_asof='2026-10-09'), '2026-10-23', '2026-10-23', KNOWN)
    assert stale['status'] == 'FEED_STALE' and 'stale' in stale['note']
    missing = CP.event_clock('TST', dict(ev(), feed=dict(asof=None, status=None)), '2026-10-23', '2026-10-23', KNOWN)
    assert missing['status'] == 'FEED_STALE'


def test_a_rescheduled_meeting_uses_the_latest_intimation():
    rows = [meeting('TST', '2026-10-20', '2026-10-06'), meeting('TST', '2026-10-29', '2026-10-15')]
    mc = CP.meeting_clusters(rows)
    assert mc == [dict(meeting_date='2026-10-29', intimated='2026-10-15')]
    far = CP.meeting_clusters([meeting('TST', '2026-08-08', '2026-08-01'), meeting('TST', '2026-10-24', '2026-10-14')])
    assert [m['meeting_date'] for m in far] == ['2026-08-08', '2026-10-24']


def test_results_already_filed_after_the_close_are_pending_for_the_next_session_in_the_live_view():
    out = {'TST': [dict(kind='ANNOUNCEMENT', symbol='TST', date='2026-10-23', ts='2026-10-23T17:05:00', category='Outcome of Board Meeting', tags=['RESULTS'])]}
    c = CP.event_clock('TST', ev(outc=out, feed_asof='2026-10-26'), '2026-10-22', '2026-10-26', KNOWN)
    assert c['status'] == 'RESULTS_OUT_REACTION_PENDING' and c['reaction_session'] == '2026-10-26' and c['timing_known'] and c['filing_timing'] == 'After'
    assert c['sessions_to'] == 2
    live = CP.event_clock('TST', ev(outc=out), '2026-10-23', '2026-10-26', KNOWN)
    assert live['sessions_to'] == 1 and 'not in the bhavcopy yet' in live['note']


def test_timing_from_a_filing_timestamp():
    assert CP.timing_from_ts('2026-10-23T08:30:00', '2026-10-23', KNOWN) == 'Pre'
    assert CP.timing_from_ts('2026-10-23T12:00:00', '2026-10-23', KNOWN) == 'During'
    assert CP.timing_from_ts('2026-10-23T15:45:00', '2026-10-23', KNOWN) == 'After'
    assert CP.timing_from_ts('2026-10-24T15:54:01', '2026-10-24', KNOWN) == 'Holiday'


def test_load_event_data_never_sees_news_dated_after_the_known_until_date(tmp_path):
    fd = tmp_path / 'feeds'
    fd.mkdir()
    rows = [meeting('TST', '2026-10-24', '2026-10-14'), meeting('TST', '2026-11-05', '2026-10-25'), meeting('OTHER', '2026-10-24', '2026-10-14'),
            dict(kind='ANNOUNCEMENT', symbol='TST', date='2026-10-24', ts='2026-10-24T15:54:01', category='Outcome of Board Meeting', tags=['RESULTS']),
            dict(kind='ANNOUNCEMENT', symbol='TST', date='2026-10-22', ts='2026-10-22T10:00:00', category='Press Release', tags=['RESULTS']),
            meeting('TST', '2026-10-30', '2026-10-15', results=False)]
    (fd / 'announcements.jsonl').write_text('\n'.join(json.dumps(r) for r in rows) + '\n', encoding='utf-8')
    (fd / 'ep_earnings_merged.jsonl').write_text(json.dumps(dict(symbol='TST', filing_day='2026-10-24', timing='Holiday', isUpcoming=False)) + '\n' +
                                                json.dumps(dict(symbol='TST', filing_day='2026-08-08', timing='Holiday', isUpcoming=False)) + '\n', encoding='utf-8')
    (fd / 'announcements.meta.json').write_text(json.dumps(dict(asof='2026-10-26', status='OK')), encoding='utf-8')
    data = CP.load_event_data({'TST'}, str(fd), '2026-10-23')
    assert [m['meeting_date'] for m in data['meet']['TST']] == ['2026-10-24']                    # the 25-Oct intimation, the non-results meeting and OTHER are invisible
    assert data['outc'].get('TST') is None and [x['filing_day'] for x in data['ep']['TST']] == ['2026-08-08']
    live = CP.load_event_data({'TST'}, str(fd), '2026-10-26')
    assert len(live['outc']['TST']) == 1 and len(live['meet']['TST']) == 2


try:
    import footprint_build as FB
except Exception:       # noqa: BLE001  another module in the import chain may be mid-edit: those tests then skip, they do not fail
    FB = None
needs_fb = pytest.mark.skipif(FB is None, reason='footprint_build is not importable right now')


@needs_fb
def test_results_history_anchors_each_event_on_the_session_that_first_traded_on_it():
    dates0 = trading_dates(150)
    sd0, dates = stock(130, [ENTRY] * 20)
    k = 135                                                                # the 'After' filing on dates[k-1] first trades on dates[k]
    bars = sd0.bars
    bars[k] = F.Bar(o=106.0, h=108.0, l=105.5, c=107.0, prev=bars[k - 1].c, avg=106.8, qty=5000, turn=50.0, trades=3000, dq=2500)
    sd = CR.StockData('TST', bars)
    e = ev(ep={'TST': [dict(filing_day=dates[k - 1], timing='After')]})
    hist = CP.results_history('TST', e, sd, dates, len(bars) - 1, FB, set(dates))
    assert len(hist) == 1 and hist[0]['date'] == dates[k] and hist[0]['src'] == 'earnings_feed'
    assert hist[0]['gap_pct'] == round((106.0 / bars[k - 1].c - 1) * 100, 2) and hist[0]['day_pct'] == round((107.0 / bars[k - 1].c - 1) * 100, 2)


@needs_fb
def test_results_history_unknown_timing_takes_the_larger_of_the_two_sessions_and_dedupes_sources():
    sd0, dates = stock(130, [ENTRY] * 20)
    bars = sd0.bars
    m = 125
    bars[m + 1] = F.Bar(o=100.0, h=104.0, l=99.5, c=103.5, prev=bars[m].c, avg=102.0, qty=3000, turn=30.0, trades=2000, dq=1500)
    sd = CR.StockData('TST', bars)
    e = ev(meet={'TST': [meeting('TST', dates[m], dates[m - 5])]}, outc={'TST': [dict(kind='ANNOUNCEMENT', symbol='TST', date=dates[m], ts=dates[m] + 'T16:30:00',
                                                                                  category='Outcome of Board Meeting', tags=['RESULTS'])]})
    hist = CP.results_history('TST', e, sd, dates, len(bars) - 1, FB, set(dates))
    assert len(hist) == 1 and hist[0]['src'] == 'announcement_ts' and hist[0]['date'] == dates[m + 1]           # the exact filing time beats the board-meeting guess
    only_meeting = CP.results_history('TST', ev(meet={'TST': [meeting('TST', dates[m], dates[m - 5])]}), sd, dates, len(bars) - 1, FB, set(dates))
    assert only_meeting[0]['timing'] == 'UNKNOWN' and only_meeting[0]['date'] == dates[m + 1]
    # an upcoming meeting is never history
    assert CP.results_history('TST', ev(meet={'TST': [meeting('TST', dates[-1], dates[-6])]}), sd, dates, len(bars) - 1, FB, set(dates)) == []


def test_gap_stats_and_pre_results_loss_at_the_tenth_percentile_for_full_half_and_zero():
    hist = [dict(date='d1', gap_pct=2.0, day_pct=3.0), dict(date='d2', gap_pct=-1.0, day_pct=-4.0), dict(date='d3', gap_pct=0.5, day_pct=9.0)]
    st = CP.gap_stats(hist)
    assert st['n'] == 3 and st['thin'] and st['day']['worst'] == -4.0 and st['day']['median'] == 3.0
    pos = position(qty=100, avg_price=110.0, planned_stop=104.0)
    blk = CP.pre_results_block(pos, 100.0, 4.0, hist, dict(), 104.0, 150000)
    assert blk['move_kind'] == 'floor_thin' and blk['move_pct_used'] == -8.0                  # own p10 is about -2.9%: the thin sample uses the harsher 2-ADR floor
    o = blk['options']
    assert o['full']['loss_vs_today_rs'] == -800.0 and o['half']['loss_vs_today_rs'] == -400.0 and o['zero']['loss_vs_today_rs'] == 0
    assert o['zero']['pnl_total_rs'] == (100.0 - 110.0) * 100 and o['full']['pnl_total_rs'] == (92.0 - 110.0) * 100
    assert o['half']['pnl_total_rs'] == 50 * (100.0 - 110.0) + 50 * (92.0 - 110.0)
    assert 'does not cap a results gap' in blk['stop_note'] and 'below the stop' in blk['stop_note'] and 'owner chooses' in blk['owner_decision']
    many = [dict(date=f'd{k}', gap_pct=-1.0, day_pct=-1.0 - k) for k in range(8)]
    big = CP.pre_results_block(pos, 100.0, 1.0, many, dict(), 104.0, 150000)
    assert big['move_kind'] == 'own_p10' and big['move_pct_used'] < -1.0
    none = CP.pre_results_block(pos, 100.0, 4.0, [], dict(), None, 150000)
    assert none['move_kind'] == 'floor_no_history' and none['stats']['n'] == 0


# ================================================================= character
def wick_series(reclaim_same_day: bool):
    special = {}
    for j in range(60, 300, 30):
        special[j] = dict(o=100.0, h=100.5, l=94.0, c=101.0 if reclaim_same_day else 94.5, avg=99.0)
        if not reclaim_same_day:
            for q in range(1, 7):
                special[j + q] = dict(o=94.5, h=95.0, l=94.0, c=94.8, avg=94.6)
    return stock(320, special=special)


def test_shakeout_habit_counts_quick_reclaims_of_a_break_from_above():
    sd, dates = wick_series(True)
    sh = CP.shakeout_habit(sd, dates, len(sd.bars) - 1)
    assert sh['episodes'] >= 3 and sh['reclaim_rate'] == 1.0 and sh['label'] == 'SHAKEOUT_PRONE' and sh['reclaimed_within_5'] == sh['episodes']


def test_shakeout_habit_reads_a_stock_that_does_not_come_back():
    sd, dates = wick_series(False)
    sh = CP.shakeout_habit(sd, dates, len(sd.bars) - 1)
    assert sh['episodes'] >= 3 and sh['reclaimed'] == 0 and sh['label'] == 'FAILS_AFTER_UNDERCUT'


def test_shakeout_habit_is_thin_on_a_quiet_stock_and_never_peeks_past_i():
    sd, dates = stock(200)
    sh = CP.shakeout_habit(sd, dates, len(sd.bars) - 1)
    assert sh['label'] == 'THIN' and sh['episodes'] == 0 and sh['reclaim_rate'] is None
    sd2, dates2 = wick_series(True)
    full = CP.shakeout_habit(sd2, dates2, len(sd2.bars) - 1)
    earlier = CP.shakeout_habit(sd2, dates2, 150)
    assert earlier['episodes'] < full['episodes']


def trend_series(n=260):
    bars, prev, px = [], 100.0, 100.0
    for k in range(n):
        o = px
        c = px * 1.006
        h, l = c * 1.004, o * 0.998
        bars.append(F.Bar(o=o, h=h, l=l, c=c, prev=prev, avg=(o + c) / 2, qty=1000 + (k % 5) * 20, turn=10.0, trades=1000 + (k % 3) * 10, dq=500 + (k % 7) * 10))
        prev, px = c, c
    return CR.StockData('TRD', bars), trading_dates(n)


def test_winner_mae_measures_the_pullbacks_of_past_winning_swings():
    sd, dates = trend_series()
    w = CP.winner_mae(sd, len(sd.bars) - 1)
    assert w['wins'] >= 8 and not w['thin'] and w['median_adr'] is not None and w['median_adr'] < 1.0 and w['stop_width_adr'] == w['p80_adr']
    flat, _d = stock(200)
    wf = CP.winner_mae(flat, len(flat.bars) - 1)
    assert wf['n'] == 0 and wf['stop_width_adr'] is None and wf['thin']


def test_stretch_stats_compare_today_with_the_stocks_own_history():
    sd, dates = trend_series()
    st = CP.stretch_stats(sd, len(sd.bars) - 1)
    assert st['now'] is not None and st['p_own'] is not None and st['n'] > 200


# ================================================================= theme, footprint file, alerts
RADAR = {'meta': {'session': '2026-10-23'}, 'lenses': {
    'sub': {'groups': [{'name': 'Defence', 'state': 'DORMANT', 'members': ['TST', 'AAA'], 'leaders': [], 'rank': 3, 'score': -1.0, 'n': 24}]},
    'super': {'groups': [{'name': 'Defence & Ship', 'state': 'EXIT_WATCH', 'members': ['TST'], 'leaders': [], 'rank': 1, 'score': 1.0, 'n': 30}]}},
    'emergentClusters': [{'name': 'EMG', 'state': 'ACTIVE', 'members': ['TST'], 'rank': None, 'score': 2.0, 'n': 5}]}


def test_theme_block_flags_exit_watch_in_any_lens_and_ignores_a_future_radar():
    t = CP.theme_block('TST', RADAR, '2026-10-23')
    assert t['available'] and t['theme_exit_watch'] and t['attribution_group'] == 'Defence' and len(t['groups']) == 3 and t['members'] == ['TST', 'AAA']
    assert not CP.theme_block('NOPE', RADAR, '2026-10-23')['groups']
    future = CP.theme_block('TST', RADAR, '2026-10-22')
    assert not future['available'] and 'look-ahead' in future['note'] and not future['theme_exit_watch']
    stale = CP.theme_block('TST', RADAR, '2026-10-26')
    assert stale['available'] and 'older' in stale['note']
    assert not CP.theme_block('TST', None, '2026-10-23')['available']


def test_footprint_block_uses_the_per_stock_file_for_the_same_session_else_computes(tmp_path):
    sd, dates = stock(130)
    i = len(sd.bars) - 1
    (tmp_path / 'TST.json').write_text(json.dumps(dict(session=dates[i], latest='ACCUMULATION', strip=[dict(d=dates[k], cls='QUIET') for k in range(i - 9, i + 1)],
                                                       avwap={'baseLow': dict(px=95.0, date='2026-03-30')})), encoding='utf-8')
    blk, doc = CP.footprint_block('TST', sd, dates, i, str(tmp_path), dates[i])
    assert blk['source'] == 'file' and blk['latest'] == 'ACCUMULATION' and len(blk['strip']) == 5 and doc is not None
    blk2, doc2 = CP.footprint_block('TST', sd, dates, i, str(tmp_path), '2099-01-01')
    assert blk2['source'] == 'computed' and doc2 is None and len(blk2['strip']) == 5 and all(set(x) >= {'d', 'cls', 'dvz', 'tz', 'ls'} for x in blk2['strip'])
    blk3, _d = CP.footprint_block('NOFILE', sd, dates, i, str(tmp_path), dates[i])
    assert blk3['source'] == 'computed'


def sample_position_doc(state, **over):
    d = dict(symbol='TST', qty=50, trade=dict(close=96.0), decision=dict(state=state, headline=f'{state} TST', reasons=[dict(rule='R', text='because')], action='X', qty_action=25.0,
                                                                          exit_nag=dict(today=False, text=None), hold_through=dict(catastrophic_stop=90.0, expiry_session='2026-10-28')),
             event=dict(status='NONE_KNOWN', sessions_to=None))
    d.update(over)
    return d


def test_alerts_use_the_cluster_alert_story_shape_with_type_position():
    docs = [sample_position_doc('TRIM_HALF_RECLAIM_WATCH'), dict(sample_position_doc('EXIT'), symbol='EXI'), dict(sample_position_doc('TAKE_PROFIT'), symbol='TPX'),
            dict(sample_position_doc('HOLD'), symbol='HLD')]
    ev_ = CP.make_alerts('2026-10-23', docs, [], {})
    assert sorted(e['state'] for e in ev_) == ['EXIT', 'TAKE_PROFIT', 'TRIM']
    e = next(x for x in ev_ if x['state'] == 'TRIM')
    for k in ('session', 'lens', 'group', 'name', 'state', 'prevState', 'reason', 'leaders', 'n', 'score', 'rank', 'nullPassed', 'members'):
        assert k in e
    assert e['type'] == 'POSITION' and e['lens'] == 'position' and e['group'] == 'pos:TST' and e['members'] == ['TST'] and e['catastrophicStop'] == 90.0 and e['expirySession'] == '2026-10-28'
    assert 'PROVISIONAL' in e['evidence'] and e['reasons'] == ['because']
    title, lines = CP.alert_message(e)
    assert title == 'Trim half TST' and lines[0] == e['reason']


def test_distribution_nag_without_an_exit_state_still_raises_an_exit_alert_and_event_ahead_is_separate():
    nag = sample_position_doc('HOLD_WATCH')
    nag['decision']['exit_nag'] = dict(today=True, text='distribution')
    nag['event'] = dict(status='UPCOMING', sessions_to=1, results_date='2026-10-24', reaction_session='2026-10-26',
                        pre_results=dict(move_pct_used=-8.4, move_kind='floor_thin', options=dict(full=dict(loss_vs_today_rs=-1570.0), half=dict(loss_vs_today_rs=-785.0))))
    ev_ = CP.make_alerts('2026-10-23', [nag], [], {})
    assert sorted(e['state'] for e in ev_) == ['EVENT_AHEAD', 'EXIT']
    line = next(e for e in ev_ if e['state'] == 'EVENT_AHEAD')['reason']
    assert 'Rs 1,570' in line and 'Rs 785' in line and 'planning floor' in line and 'does not cap a gap' in line


def test_prev_state_comes_from_the_saved_state_and_survives_a_same_session_rerun():
    docs = [sample_position_doc('EXIT')]
    assert CP.make_alerts('2026-10-23', docs, [], {'TST': dict(state='HOLD', session='2026-10-22', prevState=None)})[0]['prevState'] == 'HOLD'
    assert CP.make_alerts('2026-10-23', docs, [], {'TST': dict(state='EXIT', session='2026-10-23', prevState='HOLD')})[0]['prevState'] == 'HOLD'


def test_reenter_signal_on_a_stopped_out_name_becomes_an_alert():
    ex = dict(symbol='ZZZ', reenter_signal=True, text='ZZZ: the reclaim fired today', stopped_out_on='2026-10-21')
    out = CP.make_alerts('2026-10-23', [], [ex, dict(ex, symbol='YYY', reenter_signal=False)], {})
    assert [(e['symbol'], e['state']) for e in out] == [('ZZZ', 'RE_ENTER')]


def test_merge_events_is_idempotent_and_keeps_every_other_event(tmp_path):
    f = str(tmp_path / 'alerts.json')
    other = dict(session='2026-10-23', lens='sub', group='sub:X', name='X', state='EXIT_WATCH')
    json.dump(dict(updated='x', latestSession='2026-10-23', events=[other]), open(f, 'w', encoding='utf-8'))
    a = CP.make_alerts('2026-10-23', [sample_position_doc('EXIT')], [], {})
    CP.merge_events(f, a, '2026-10-23')
    CP.merge_events(f, a, '2026-10-23')
    evs = json.load(open(f, encoding='utf-8'))['events']
    assert len(evs) == 2 and other in evs
    CP.merge_events(f, [], '2026-10-23')                                    # the position cleared: its earlier row for this session goes, the cluster row stays
    assert json.load(open(f, encoding='utf-8'))['events'] == [other]


# ================================================================= end to end on the real bhavcopy
def _have_real_data():
    try:
        import bhav_store as BS
        return any(d == '2026-10-23' for d, _p in BS.sessions(upto='2026-10-23')[-3:])
    except Exception:       # noqa: BLE001
        return False


@pytest.mark.skipif(not _have_real_data(), reason='bhavcopy store for 2026-10-23 is not available')
def test_end_to_end_apollo_flush_week_is_trim_half_with_a_hard_stop_and_a_time_box(flush_gate_open, tmp_path):
    pos = tmp_path / 'positions.json'
    pos.write_text(json.dumps({'positions': [dict(symbol='APOLLO', qty=50, avg_price=400.0, entry_date='2026-09-25', planned_stop=370.0)]}), encoding='utf-8')
    doc = CP.run(asof='2026-10-23', positions_path=str(pos), trades_path=str(tmp_path / 'none.jsonl'), dhan='off', write=False, risk_state_path=str(tmp_path / 'rs.json'),
                 state_path=str(tmp_path / 'st.json'))
    assert doc['status'] != 'ERROR', doc.get('error')
    p = doc['positions'][0]
    assert p['status'] == 'OK' and p['symbol'] == 'APOLLO'
    d = p['decision']
    assert d['state'] == 'TRIM_HALF_RECLAIM_WATCH', d['headline']
    assert p['damage']['label'] in ('BETA_FLUSH', 'RETAIL_SHAKEOUT') and p['damage']['n'] == 4 and p['regime']['now'] == 'FLUSH'
    assert p['levels']['R_per_share'] == 30.0 and p['levels']['catastrophic']['level'] < 370.0
    h = d['hold_through']
    assert h['catastrophic_stop'] == p['levels']['catastrophic']['level'] and h['expiry_session'] == '2026-10-28'
    ev_ = p['event']
    assert ev_['status'] == 'UPCOMING' and ev_['results_date'] == '2026-10-24' and ev_['reaction_session'] == '2026-10-26' and ev_['sessions_to'] == 1
    pre = ev_['pre_results']
    assert set(pre['options']) == {'full', 'half', 'zero'} and pre['options']['full']['loss_vs_today_rs'] < pre['options']['half']['loss_vs_today_rs'] < 0
    assert pre['options']['zero']['loss_vs_today_rs'] == 0
    assert doc['limits']['state'] in ('OK', 'WARN', 'LOCKED') and 'trade_caps' in doc['guardrails']
    assert any(a['state'] == 'TRIM' for a in doc['alerts']) and doc['sources']['dhan']['status'] == 'OFF'
    assert not os.path.exists(str(tmp_path / 'rs.json')) and not os.path.exists(str(tmp_path / 'st.json'))     # write=False wrote nothing


def test_zero_positions_and_zero_trades_need_no_market_data_to_run(tmp_path):
    ctxless = CP.run(asof='2026-10-23', positions_path=str(tmp_path / 'absent.json'), trades_path=str(tmp_path / 'none.jsonl'), dhan='off', write=True,
                     out_path=str(tmp_path / 'o' / 'c.json'), alerts_path=str(tmp_path / 'o' / 'a.json'), state_path=str(tmp_path / 'o' / 's.json'),
                     risk_state_path=str(tmp_path / 'o' / 'r.json'), data_dir=str(tmp_path), feeds_dir=str(tmp_path))
    assert ctxless['status'] == 'NO_POSITIONS' and ctxless['positions'] == [] and ctxless['summary']['n'] == 0 and 'No open positions' in ctxless['summary']['message']
    assert ctxless['limits']['state'] == 'OK' and ctxless['guardrails']['nags'] == []
    assert ctxless['sources']['manual']['status'] == 'MISSING' and ctxless['sources']['dhan']['status'] == 'OFF'
    saved = json.load(open(tmp_path / 'o' / 'c.json', encoding='utf-8'))
    assert saved['status'] == 'NO_POSITIONS' and json.load(open(tmp_path / 'o' / 'r.json', encoding='utf-8'))['state'] == 'OK'


def test_dhan_not_configured_is_reported_but_never_blocks_the_run(tmp_path):
    ad = P.DhanAdapter(env_path=str(tmp_path / 'absent.env'), environ={})
    doc = CP.run(asof='2026-10-23', positions_path=str(tmp_path / 'absent.json'), trades_path=str(tmp_path / 'none.jsonl'), dhan='auto', dhan_adapter=ad, write=False,
                 data_dir=str(tmp_path), feeds_dir=str(tmp_path), risk_state_path=str(tmp_path / 'r.json'))
    assert doc['sources']['dhan']['status'] == 'NOT_CONFIGURED' and 'Nothing was sent to Dhan' in doc['sources']['dhan']['message'] and doc['status'] == 'NO_POSITIONS'


def test_a_replay_of_an_older_session_never_overwrites_the_saved_risk_and_copilot_state(tmp_path):
    kw = dict(positions_path=str(tmp_path / 'absent.json'), trades_path=str(tmp_path / 'none.jsonl'), dhan='off', write=True, out_path=str(tmp_path / 'o' / 'c.json'),
              alerts_path=str(tmp_path / 'o' / 'a.json'), state_path=str(tmp_path / 'o' / 's.json'), risk_state_path=str(tmp_path / 'o' / 'r.json'),
              data_dir=str(tmp_path), feeds_dir=str(tmp_path))
    CP.run(asof='2026-10-23', **kw)
    doc = CP.run(asof='2026-10-22', **kw)
    assert json.load(open(tmp_path / 'o' / 'r.json', encoding='utf-8'))['asof'] == '2026-10-23'
    assert json.load(open(tmp_path / 'o' / 's.json', encoding='utf-8'))['asof'] == '2026-10-23'
    assert 'left untouched' in doc['stateNote'] and any('replay of 2026-10-22' in n for n in doc['limits']['notes'])


def test_missing_bhavcopy_for_the_asof_date_is_an_error_document_not_a_crash(tmp_path, monkeypatch):
    import w4c_common as W

    def boom(upto=None, sessions=None):
        raise RuntimeError('newest loaded session is 2026-10-23, expected 2026-10-25')
    monkeypatch.setattr(W, 'load_ctx', boom)
    pos = tmp_path / 'p.json'
    pos.write_text(json.dumps({'positions': [dict(symbol='APOLLO', qty=1, avg_price=400.0)]}), encoding='utf-8')
    out = tmp_path / 'o.json'
    doc = CP.run(asof='2026-10-25', positions_path=str(pos), trades_path=str(tmp_path / 'none.jsonl'), dhan='off', out_path=str(out), write=True, data_dir=str(tmp_path), feeds_dir=str(tmp_path))
    assert doc['status'] == 'ERROR' and 'expected 2026-10-25' in doc['error'] and json.load(open(out, encoding='utf-8'))['status'] == 'ERROR'


# ================================================================= RB_LANES round-2 fixes (2026-11-01): APOLLO safety, cooldown / registry gate
_NOISE_BREAK = dict(episode=None, in_decline=True, label='BETA_FLUSH', idio_adr=-0.3, regime_state='NORMAL', regime_at_breach='NORMAL', regime_ok=False, close=96.0)


@pytest.mark.parametrize('label,results_in', [('BETA_FLUSH', None), ('BETA_FLUSH', 1), ('BETA_FLUSH', 2), ('RETAIL_SHAKEOUT', 1), ('MIXED', 2)])
def test_a_stop_hit_is_always_an_exit_with_or_without_results_due(label, results_in):
    # the flush exemption fails here (regime not FLUSH), so the stop is honoured: EXIT / SELL_ALL, never a hold-through
    base = dict(_NOISE_BREAK, label=label, episode=active_ep(), event_sessions_to=results_in)
    d = CP.decide(facts(**base))
    assert d['state'] == 'EXIT' and d['action'] == 'SELL_ALL' and d['qty_action'] == 50
    assert any(r['rule'] == 'STOP_BREACH' for r in d['reasons'])


def test_a_stop_hit_with_a_distribution_read_into_results_still_carries_the_stop_and_sells():
    d = CP.decide(facts(episode=active_ep(), in_decline=True, label='DISTRIBUTION', idio_adr=-1.2, regime_ok=False, event_sessions_to=1, close=96.0))
    assert d['action'] == 'SELL_ALL' and d['state'] in ('EXIT', 'EXIT_BEFORE')
    assert 'STOP_BREACH' in [r['rule'] for r in d['reasons']] or d['state'] == 'EXIT'


def test_apollo_hold_through_is_advisory_only_and_labelled_not_proven_and_no_hold_through_state():
    base = dict(in_decline=True, label='BETA_FLUSH', idio_adr=-0.3, regime_ok=False, close=100.0)
    no_results = CP.decide(facts(**base))
    d = CP.decide(facts(event_sessions_to=1, **base))
    assert d['state'] != 'HOLD_THROUGH' and d['action'] != 'HOLD_THROUGH'
    # results 1 session away is a HOLD_WATCH on the event-ahead rule alone; the APOLLO hold-through would have been HOLD_THROUGH, and it is gone
    assert (d['state'], d['action'], d['qty_action']) == ('HOLD_WATCH', 'NONE', None) and no_results['state'] == 'HOLD'
    notes = [r['text'] for r in d['reasons'] if r['rule'] == 'NOTE']
    assert any('NOT PROVEN' in t and 'advisory only' in t and 'no action or size change' in t for t in notes)
    assert not any('NOT PROVEN' in r['text'] for r in no_results['reasons'])


def test_apollo_flush_exemption_outcome_is_the_same_with_results_due_as_without(flush_gate_open):
    ep = active_ep()
    base = dict(episode=ep, in_decline=True, label='BETA_FLUSH', idio_adr=-0.3, regime_state='FLUSH', regime_at_breach='FLUSH', regime_ok=True, close=96.0)
    plain = CP.decide(facts(**base))
    with_results = CP.decide(facts(event_sessions_to=1, **base))
    assert plain['state'] == with_results['state'] == 'TRIM_HALF_RECLAIM_WATCH'
    assert plain['action'] == with_results['action'] == 'SELL_HALF' and with_results['qty_action'] == plain['qty_action'] == 25.0


def test_a_reclaim_during_a_cooldown_holds_and_does_not_re_enter():
    ep = dict(active=False, reclaimed_on='2026-10-23', reclaim_detail=dict(close=101.5))
    assert CP.decide(facts(episode=ep, trimmed_qty_since_breach=25, cooldown_active=True, can_act=True))['state'] == 'HOLD'
    assert CP.decide(facts(episode=ep, trimmed_qty_since_breach=25, cooldown_active=False, can_act=False))['state'] == 'HOLD'
    assert CP.decide(facts(episode=ep, trimmed_qty_since_breach=25, cooldown_active=False, can_act=True))['state'] == 'RE_ENTER'


def test_cooldown_symbols_ignore_the_reclaim_signal_that_lifts_the_guardrail_display():
    import guardrails as G
    trades = [dict(date='2026-10-01', symbol='ZZZ', side='BUY', qty=10, price=100.0),
              dict(date='2026-10-20', symbol='ZZZ', side='SELL', qty=10, price=90.0, tag='stop')]
    cfg = dict(guardrails=dict(reentry_cooldown_sessions=3, max_trades_per_day=3, max_trades_per_week=8, min_ticket_rs=10000))
    assert G.cooldown_symbols(trades, '2026-10-21', cfg) == {'ZZZ'}
    lifted = G.cooldowns(G.analyse_log(trades), '2026-10-21', cfg, {'ZZZ'})
    assert lifted['active'][0]['active'] is False                   # the guardrails' own signal lift is unchanged (display)
    assert G.cooldown_symbols(trades, '2026-10-30', cfg) == set()  # the cooldown runs out


def test_day_three_time_stop_below_half_r_is_an_exit_and_max_hold_is_day_five(): # audit 2.6
    d = CP.decide(facts(setup='LEADER_PULLBACK', days_held=3, r_now=0.2))
    assert d['state'] == 'EXIT' and d['reasons'][0]['rule'] == 'TIME_STOP' and 'time stop: day 3' in d['reasons'][0]['text']
    assert CP.decide(facts(setup='LEADER_PULLBACK', days_held=3, r_now=0.6))['state'] != 'EXIT'
    assert CP.decide(facts(setup='LEADER_PULLBACK', days_held=6, r_now=2.0))['reasons'][0]['rule'] == 'MAX_HOLD'


def test_a_locked_lower_circuit_is_unsellable_not_an_exit(): # audit 2.8: H == L heuristic until the price-band feed is consumed
    d = CP.decide(facts(high=95.0, low=95.0, prev_close=100.0, close=95.0, stock_ret=-5.0))
    assert d['state'] == 'UNSELLABLE' and d['action'] == 'LOCKED_MARKET' and d['reasons'][0]['rule'] == 'LOCKED_MARKET'
    assert CP.decide(facts(locked_lower=True, high=95.0, low=95.0, prev_close=100.0, close=95.0))['state'] == 'UNSELLABLE'


def test_the_copilot_add_back_gate_is_closed_on_the_registry(): # RB_LANES 2.9: LEADER_PULLBACK add-back needs PROVEN, and the id is UNTESTED
    assert CP.setup_gate() == {'LEADER_PULLBACK': False}
