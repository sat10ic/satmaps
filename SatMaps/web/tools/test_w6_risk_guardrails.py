"""W6.2 loss-limit governor and W6.3 execution guardrails: pure functions over synthetic trades / marks, no bhavcopy.

Run: python -m pytest web/tools/test_w6_risk_guardrails.py -q   (from SatMaps)"""
import copy
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import guardrails as G
import risk_limits as RL
import w6_common as C

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def cfg(**limits):
    c = copy.deepcopy(C.DEFAULT_RISK)
    c['capital'] = 100000
    c['limits'].update(limits)
    c['_source'] = 'test'
    return c


def sessions_between(a, b):
    d, out = dt.date.fromisoformat(a), []
    while d <= dt.date.fromisoformat(b):
        if C.is_trading_day(d)[0]:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


WEEK = ['2026-10-19', '2026-10-21', '2026-10-22', '2026-10-23']        # 20 Oct 2026 is an NSE holiday


def buy(date, sym, qty, px, **kw):
    return dict(date=date, symbol=sym, side='BUY', qty=qty, price=px, **kw)


def sell(date, sym, qty, px, **kw):
    return dict(date=date, symbol=sym, side='SELL', qty=qty, price=px, **kw)


def pos(sym='AAA', qty=1000, avg=100.0, entry='2026-10-19', stop=None):
    return dict(symbol=sym, qty=qty, avg_price=avg, entry_date=entry, planned_stop=stop)


# ================================================================= equity replay + limits
def test_replay_marks_open_pnl_and_realises_sells_at_average_cost():
    trades = [buy('2026-10-19', 'AAA', 100, 10.0), buy('2026-10-21', 'AAA', 100, 12.0), sell('2026-10-22', 'AAA', 100, 14.0)]
    marks = {'AAA': {'2026-10-19': 10.0, '2026-10-21': 12.0, '2026-10-22': 14.0, '2026-10-23': 15.0}}
    rp = RL.replay(trades, [pos('AAA', 100, 11.0, '2026-10-19')], marks, WEEK, 100000)
    eq = rp['equity']
    assert eq['2026-10-19'] == 100000 and abs(eq['2026-10-21'] - (100000 + 200 * (12 - 11))) < 1e-6          # two lots, average cost 11, marked at 12
    assert abs(rp['realised']['2026-10-22'] - 300.0) < 1e-6                 # (14 - avg cost 11) x 100
    assert abs(eq['2026-10-23'] - (100000 + 300 + 100 * (15 - 11))) < 1e-6   # 100 left at avg 11 marked at 15
    assert rp['synthetic'] == []


def test_realised_pnl_in_the_log_overrides_the_computed_figure():
    trades = [buy('2026-10-19', 'AAA', 100, 10.0), sell('2026-10-21', 'AAA', 100, 12.0, realised_pnl=500.0)]
    rp = RL.replay(trades, [], {'AAA': {d: 12.0 for d in WEEK}}, WEEK, 100000)
    assert abs(rp['realised']['2026-10-21'] - 500.0) < 1e-6


def test_position_without_a_buy_gets_a_synthetic_lot_and_says_so():
    rp = RL.replay([], [pos('AAA', 100, 100.0, '2026-10-19')], {'AAA': {'2026-10-19': 100.0, '2026-10-21': 100.0, '2026-10-22': 100.0, '2026-10-23': 95.0}}, WEEK, 100000)
    assert rp['synthetic'] == ['AAA'] and any('synthesised' in n for n in rp['notes'])
    assert abs(rp['equity']['2026-10-23'] - 99500.0) < 1e-6


def test_sell_without_a_known_buy_is_counted_as_zero_and_flagged():
    rp = RL.replay([sell('2026-10-21', 'ZZZ', 10, 5.0)], [], {}, WEEK, 100000)
    assert rp['equity']['2026-10-23'] == 100000 and any('no known buy' in n for n in rp['notes'])


def drop(day_prices, qty=1000, avg=100.0, entry='2026-10-19', **limits):
    ses = list(day_prices)
    marks = {'AAA': dict(day_prices)}
    return RL.compute([buy(entry, 'AAA', qty, avg)], [pos('AAA', qty, avg, entry)], marks, ses, ses[-1], cfg(**limits))


def test_daily_limit_locks_and_resets_at_the_next_session_open():
    prices = {'2026-10-19': 100, '2026-10-21': 100, '2026-10-22': 100, '2026-10-23': 97.5}      # -2.5% in a day on a Rs 1,00,000 account
    out = drop(prices)
    assert out['state'] == 'LOCKED' and [l['limit'] for l in out['locks']] == ['daily']
    assert out['pnl']['day']['pct'] == -2.5 and out['pnl']['week']['hit'] is False
    lk = out['locks'][0]
    assert lk['reset_at'] == '2026-10-26T09:15:00+05:30' and not lk['manual_reset']
    assert 'Daily loss limit hit' in lk['message'] and 'STALK' in lk['message'] and 'Mon 26-Oct' in lk['message']
    assert out['snipe_status'] == 'STALK' and out['reason'].startswith('Daily loss limit hit')


def test_a_daily_lock_is_over_by_tomorrows_open_but_not_tonight(tmp_path):
    out = drop({'2026-10-19': 100, '2026-10-21': 100, '2026-10-22': 100, '2026-10-23': 97.5})
    f = str(tmp_path / 'risk_state.json')
    C.write_json(f, out)
    assert RL.is_locked(at=dt.datetime(2026, 10, 23, 20, 0, tzinfo=IST), state_path=f) is True
    # Wave 5: 09:15 inclusive makes lock active at plan time for the session
    assert RL.is_locked(for_session='2026-10-26', state_path=f) is True
    assert RL.is_locked(at=dt.datetime(2026, 10, 26, 9, 16, tzinfo=IST), state_path=f) is False
    assert 'Daily loss limit hit' in RL.lock_reason(at=dt.datetime(2026, 10, 23, 20, 0, tzinfo=IST), state_path=f)
    assert 'Daily loss limit hit' in RL.lock_reason(for_session='2026-10-26', state_path=f)


def test_weekly_limit_locks_through_the_week_even_when_no_single_day_is_bad():
    prices = {'2026-10-19': 100, '2026-10-21': 98.5, '2026-10-22': 97.0, '2026-10-23': 95.5}   # -1.5% a day, -4.5% for the week
    out = drop(prices)
    assert [l['limit'] for l in out['locks']] == ['weekly'] and out['pnl']['day']['hit'] is False
    assert out['locks'][0]['reset_at'] == '2026-10-26T09:15:00+05:30'


def test_monthly_limit_resets_at_the_first_session_of_next_month():
    ses = sessions_between('2026-10-01', '2026-10-23')
    n = len(ses)
    prices = {d: 100 - 8.5 * k / (n - 1) for k, d in enumerate(ses)}                         # a slow -8.5% grind: no day or week trips
    out = drop(prices, entry=ses[0], weekly_pct=-9.0)
    assert [l['limit'] for l in out['locks']] == ['monthly']
    assert out['locks'][0]['reset_at'] == '2026-11-02T09:15:00+05:30'


def test_account_limit_measures_from_the_peak_and_never_resets_by_itself(tmp_path):
    ses = sessions_between('2026-09-14', '2026-10-23')
    n = len(ses)
    prices = {d: (100 + 25 * k / 10) if k <= 10 else (125 - 25 * (k - 10) / (n - 11)) for k, d in enumerate(ses)}
    out = drop(prices, qty=800, entry=ses[0], daily_pct=-50, weekly_pct=-50, monthly_pct=-50)
    assert out['state'] == 'LOCKED' and [l['limit'] for l in out['locks']] == ['account']
    acc = out['pnl']['account']
    assert acc['drawdown_pct'] <= -15 and acc['peak'] > acc['equity']
    lk = out['locks'][0]
    assert lk['manual_reset'] and lk['reset_at'] is None and out['manual_reset'] and out['reset_at'] is None
    f = str(tmp_path / 's.json')
    C.write_json(f, out)
    assert RL.is_locked(for_session='2027-06-01', state_path=f) is True
    c2 = cfg(daily_pct=-50, weekly_pct=-50, monthly_pct=-50)
    c2['account_peak_override'] = acc['equity'] + 100                                     # the owner consciously re-bases the peak
    out2 = RL.compute([buy(ses[0], 'AAA', 800, 100.0)], [pos('AAA', 800, 100.0, ses[0])], {'AAA': prices}, ses, ses[-1], c2)
    assert out2['state'] in ('OK', 'WARN') and out2['locks'] == []


def test_warn_state_before_the_limit_is_hit():
    out = drop({'2026-10-19': 100, '2026-10-21': 100, '2026-10-22': 100, '2026-10-23': 98.4})       # -1.6% of a -2% limit = 80% used
    assert out['state'] == 'WARN' and out['locks'] == [] and out['snipe_status'] == 'ACT-ALLOWED'
    assert any('daily' in w for w in out['warnings'])


def test_all_clear_and_unknown_states():
    ok = drop({'2026-10-19': 100, '2026-10-21': 100, '2026-10-22': 100, '2026-10-23': 100.5})
    assert ok['state'] == 'OK' and ok['reason'] == 'All loss limits are clear.'
    unk = RL.compute([], [], {}, ['2026-10-22'], '2026-10-23', cfg())
    assert unk['state'] == 'UNKNOWN' and 'no price session' in unk['reason']


def test_capacity_block_counts_slots_and_open_risk():
    marks = {'AAA': {d: 100.0 for d in WEEK}, 'BBB': {d: 50.0 for d in WEEK}}
    out = RL.compute([buy('2026-10-19', 'AAA', 100, 100.0), buy('2026-10-19', 'BBB', 200, 50.0)],
                     [pos('AAA', 100, 100.0, stop=95.0), pos('BBB', 200, 50.0, stop=47.5)], marks, WEEK, '2026-10-23', cfg())
    cap = out['capacity']
    assert cap['open_positions'] == 2 and cap['slots_free'] == 4 and cap['open_risk_rs'] == 100 * 5 + 200 * 2.5 and cap['heat_ok'] is True
    assert cap['risk_per_trade_rs'] == 1000.0


def test_missing_state_file_is_not_a_lock(tmp_path):
    st = RL.lock_status(str(tmp_path / 'absent.json'))
    assert st['found'] is False and RL.is_locked(state_path=str(tmp_path / 'absent.json')) is False


def test_config_file_is_the_owners_provisional_numbers():
    c = C.load_risk_config()
    assert c['capital'] == 150000 and c['risk_profile'] in ('AGGRESSIVE', 'ULTRA_HIGH') and c['risk_per_trade_pct'] in (1.0, 2.0) and c['heat_pct'] in (5.0, 12.0) and c['max_positions'] in (6, 8)
    assert c['limits'] in ({'daily_pct': -2.0, 'weekly_pct': -4.0, 'monthly_pct': -8.0, 'account_from_peak_pct': -15.0}, {'daily_pct': -4.0, 'weekly_pct': -8.0, 'monthly_pct': -15.0, 'account_from_peak_pct': -25.0})
    g = c['guardrails']
    assert g['max_trades_per_day'] in (3, 4) and g['max_trades_per_week'] in (8, 12) and g['reentry_cooldown_sessions'] == 3 and g['min_ticket_rs'] == 10000
    raw = json.load(open(C.RISK_CONFIG, encoding='utf-8'))
    assert 'PROVISIONAL' in raw['_note']
    assert C.load_risk_config(os.path.join(os.path.dirname(C.RISK_CONFIG), 'absent.json'))['limits']['daily_pct'] == -2.0     # defaults, flagged
    assert 'defaults' in C.load_risk_config(os.path.join(os.path.dirname(C.RISK_CONFIG), 'absent.json'))['_source']


# ================================================================= guardrails
def test_trade_cap_counts_new_entries_not_adds_and_blocks_at_three():
    tr = [buy('2026-10-23', 'AAA', 10, 100), buy('2026-10-23', 'BBB', 10, 100), buy('2026-10-23', 'AAA', 5, 101), buy('2026-10-23', 'CCC', 10, 100)]
    caps = G.trade_caps(G.analyse_log(tr), '2026-10-23', cfg())
    assert caps['today']['count'] == 3 and caps['today']['hit'] and caps['entries_blocked'] and 'No more today' in caps['message']
    two = G.trade_caps(G.analyse_log(tr[:2]), '2026-10-23', cfg())
    assert two['today']['count'] == 2 and not two['entries_blocked'] and two['entries_left_next_session'] == 3


def test_weekly_cap_blocks_the_next_session_in_the_same_week():
    tr = [buy(d, f'S{k}', 10, 100) for k, d in enumerate(['2026-10-19', '2026-10-19', '2026-10-19', '2026-10-21', '2026-10-21', '2026-10-21', '2026-10-22', '2026-10-22'])]
    caps = G.trade_caps(G.analyse_log(tr), '2026-10-22', cfg())
    assert caps['week']['count'] == 8 and caps['week']['hit'] and caps['entries_left_next_session'] == 0 and caps['entries_blocked']
    nxt_week = G.trade_caps(G.analyse_log(tr), '2026-10-23', cfg())          # 23 Oct is Friday: the next session (26 Oct) is a new week
    assert nxt_week['next_session'] == '2026-10-26' and nxt_week['entries_left_next_session'] == 3


def test_same_day_round_trips_are_counted():
    tr = [buy('2026-10-23', 'AAA', 10, 100), sell('2026-10-23', 'AAA', 10, 99), buy('2026-10-22', 'BBB', 10, 100), sell('2026-10-23', 'BBB', 10, 105)]
    caps = G.trade_caps(G.analyse_log(tr), '2026-10-23', cfg())
    assert caps['same_day_round_trips_today'] == 1 and caps['same_day_round_trips_30d'] == 1


def test_stop_out_starts_a_three_session_cooldown_lifted_only_by_a_reenter_signal():
    tr = [buy('2026-10-19', 'AAA', 10, 100), sell('2026-10-21', 'AAA', 10, 95)]                 # full exit at a loss = stop-out
    log = G.analyse_log(tr)
    cd = G.cooldowns(log, '2026-10-23', cfg(), set())
    assert len(cd['active']) == 1 and cd['active'][0]['active'] and cd['active'][0]['blocked_through'] == '2026-10-26'
    assert 'RE-ENTER' in cd['active'][0]['message']
    sig = G.cooldowns(log, '2026-10-23', cfg(), {'AAA'})
    assert sig['active'][0]['active'] is False and sig['active'][0]['released_by_reenter_signal']
    late = G.cooldowns(log, '2026-10-27', cfg(), set())                                         # next session is 28 Oct: past the third session after the exit
    assert late['active'] == []


def test_partial_sell_at_a_loss_is_not_a_stop_out_but_a_stop_tag_is():
    log = G.analyse_log([buy('2026-10-19', 'AAA', 10, 100), sell('2026-10-21', 'AAA', 5, 95)])
    assert log['exits'][0]['stop_out'] is False and log['exits'][0]['full'] is False
    log2 = G.analyse_log([buy('2026-10-19', 'AAA', 10, 100), sell('2026-10-21', 'AAA', 10, 104, tag='stop')])
    assert log2['exits'][0]['stop_out'] is True
    log3 = G.analyse_log([buy('2026-10-19', 'AAA', 10, 100), sell('2026-10-21', 'AAA', 10, 104)])
    assert log3['exits'][0]['stop_out'] is False


def test_revenge_reentries_already_in_the_log_are_listed():
    tr = [buy('2026-10-19', 'AAA', 10, 100), sell('2026-10-21', 'AAA', 10, 95), buy('2026-10-22', 'AAA', 10, 96), buy('2026-10-12', 'ZZZ', 1, 1)]
    cd = G.cooldowns(G.analyse_log(tr), '2026-10-23', cfg(), set())
    assert cd['past_revenge_reentries'] == [dict(symbol='AAA', stopped_out_on='2026-10-21', bought_again_on='2026-10-22')]


def test_size_floor_warns_below_ten_thousand_rupees():
    out = G.size_floor([pos('AAA', 4, 2156.0), pos('BBB', 100, 100.0), pos('CCC', 99, 100.0)], cfg())
    assert [x['symbol'] for x in out] == ['AAA', 'CCC'] and 'Rs 8,624' in out[0]['message'] and 'Rs 10,000' in out[0]['message']
    assert G.check_size('AAA', 4, 2156.0, cfg()) is not None and G.check_size('AAA', 5, 2156.0, cfg()) is None


def test_exit_nag_today_then_late_when_still_held_the_next_session():
    held = [pos('AAA'), pos('BBB'), pos('CCC')]
    dec = {'AAA': dict(state='EXIT', headline='AAA broke its catastrophic stop.', exit_nag=dict(today=True, text='AAA closed below the catastrophic stop 90.00. Sell.')),
           'BBB': dict(state='HOLD_WATCH', exit_nag=dict(today=True, text='A distribution read. Exit it today.')),
           'CCC': dict(state='HOLD', exit_nag=dict(today=False, text=None)),
           'GONE': dict(state='EXIT', exit_nag=dict(today=True, text='not held'))}
    nags, st = G.exit_nags(held, dec, '2026-10-22', cfg(), None)
    assert [(n['symbol'], n['severity']) for n in nags] == [('AAA', 'TODAY'), ('BBB', 'TODAY')]
    assert nags[0]['text'].startswith('EXIT AAA today') and st['first_nag'] == {'AAA': '2026-10-22', 'BBB': '2026-10-22'}
    nags2, st2 = G.exit_nags(held, dec, '2026-10-23', cfg(), st)
    assert [(n['symbol'], n['severity'], n['sessions_overdue']) for n in nags2] == [('AAA', 'LATE', 1), ('BBB', 'LATE', 1)]
    assert 'LATE EXIT AAA' in nags2[0]['text'] and 'late-exit pattern' in nags2[0]['text'] and st2['first_nag']['AAA'] == '2026-10-22'
    dec['AAA'] = dict(state='HOLD', exit_nag=dict(today=False, text=None))
    nags3, st3 = G.exit_nags(held, dec, '2026-10-26', cfg(), st2)
    assert [n['symbol'] for n in nags3] == ['BBB'] and 'AAA' not in st3['first_nag']                # a cleared name is forgotten


def test_exit_nags_need_decisions_and_say_so():
    nags, st = G.exit_nags([pos('AAA')], None, '2026-10-23', cfg(), None)
    assert nags == []
    doc, _s = G.evaluate([pos('AAA')], [], None, '2026-10-23', cfg())
    assert doc['exit_nag_note'] and 'EXIT' not in ' '.join(doc['nags'])


def test_no_stop_positions_are_flagged():
    out = G.no_stop_nags([pos('AAA', stop=None), pos('BBB', stop=90.0)])
    assert [x['symbol'] for x in out] == ['AAA'] and '-91%' in out[0]['text']


def test_evaluate_puts_exit_nags_first_then_the_lock_then_cooldowns_and_size():
    tr = [buy('2026-10-19', 'ZZZ', 10, 100), sell('2026-10-21', 'ZZZ', 10, 95)]
    lock = dict(state='LOCKED', reason='Daily loss limit hit: test.')
    dec = {'AAA': dict(state='EXIT', headline='h', exit_nag=dict(today=True, text='AAA hit its stop.'))}
    doc, _st = G.evaluate([pos('AAA', 4, 2156.0)], tr, dec, '2026-10-23', cfg(), lock=lock)
    nags = doc['nags']
    assert nags[0].startswith('EXIT AAA today') and nags[1].startswith('LOCKED: Daily loss limit hit')
    assert any('ZZZ was stopped out' in n for n in nags) and any('under your Rs 10,000 floor' in n for n in nags)


def test_entry_check_gate_collects_every_reason():
    tr = [buy('2026-10-23', 'A', 1, 1), buy('2026-10-23', 'B', 1, 1), buy('2026-10-23', 'C', 1, 1), buy('2026-10-19', 'ZZZ', 10, 100), sell('2026-10-21', 'ZZZ', 10, 95)]
    chk = G.entry_check('ZZZ', 4, 2000.0, '2026-10-23', tr, cfg(), lock=dict(state='LOCKED', reason='locked'))
    assert not chk['ok'] and len(chk['reasons']) == 4
    clean = G.entry_check('NEW', 100, 500.0, '2026-10-23', [], cfg())
    assert clean == dict(ok=True, reasons=[])
    # RB_LANES: closed cooldown bypass; reentry signal cannot lift active cooldown
    assert G.entry_check('ZZZ', 100, 500.0, '2026-10-23', tr[3:], cfg(), reentry_signals={'ZZZ'})['ok']
    # RB_LANES: with strict cooldown enabled, re-entry signals cannot bypass active cooldown
    cfg_strict = copy.deepcopy(cfg())
    cfg_strict['guardrails']['strict_cooldown'] = True
    assert not G.entry_check('ZZZ', 100, 500.0, '2026-10-23', tr[3:], cfg_strict, reentry_signals={'ZZZ'})['ok']
