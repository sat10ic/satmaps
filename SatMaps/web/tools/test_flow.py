"""flow.py tests: point-in-time (feedlib.rows_as_of), hand-computed values for every score, and the join.

Run: python -m pytest -p no:cacheprovider --basetemp design/agent_briefs/_pyt_w3 web/tools/test_flow.py -q   (from SatMaps)
"""
import json
import os
import random
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import flow as FLW  # noqa: E402
import structure as S  # noqa: E402
from test_structure import Draw, t5_drawing  # noqa: E402

TS = FLW.session_end_ts('2026-10-26')


# ================================================================= point in time
def test_published_at_is_respected_and_a_row_without_any_stamp_is_excluded():
    rows = [dict(id=1, published_at='2026-10-26T18:00:00+05:30'), dict(id=2, published_at='2026-10-27T09:00:00+05:30'), dict(id=3)]
    got = FLW.public_rows(rows, TS)
    assert [r['id'] for r in got] == [1]


def test_unstamped_rows_use_their_nominal_publication_never_earlier():
    deals = [dict(id='today', date='2026-10-26'), dict(id='tomorrow', date='2026-10-27')]
    assert [r['id'] for r in FLW.public_rows(deals, TS, date_field='date')] == ['today']
    short = [dict(id='t0', date='2026-10-26'), dict(id='t-1', date='2026-10-25')]                              # short-sale file is T+1: the 26th is published on the 27th
    assert [r['id'] for r in FLW.public_rows(short, TS, date_field='date', lag_days=1)] == ['t-1']
    assert [r['id'] for r in FLW.public_rows(short, FLW.session_end_ts('2026-10-27'), date_field='date', lag_days=1)] == ['t0', 't-1']
    ins = [dict(id='before', filed_at='26-Oct-2026 11:16', filed_date='2026-10-26'), dict(id='after', filed_at='27-Oct-2026 09:05', filed_date='2026-10-27')]
    assert [r['id'] for r in FLW.public_rows(ins, FLW.session_end_ts('2026-10-26'), date_field='filed_date', stamp_field='filed_at')] == ['before']
    cut = FLW.FL._as_aware('2026-10-26T10:00:00+05:30')
    assert FLW.public_rows(ins, cut, date_field='filed_date', stamp_field='filed_at') == []                      # filed at 11:16, asked at 10:00: not public yet


def test_a_row_whose_own_first_seen_time_is_later_than_its_date_still_follows_the_nominal_rule():
    rows = [dict(id='a', date='2026-10-26', first_seen_at='2026-10-31T20:00:00+05:30', published_at=None)]
    assert [r['id'] for r in FLW.public_rows(rows, TS, date_field='date')] == ['a']                            # our fetch time is not when the world saw it (Assumption in flow.py)


def test_load_feeds_replay_sees_only_what_was_public(tmp_path):
    def w(name, rows):
        (tmp_path / name).write_text('\n'.join(json.dumps(r) for r in rows) + '\n', encoding='utf-8')
    w('deals.jsonl', [dict(date='2026-10-26', symbol='A'), dict(date='2026-10-27', symbol='A')])
    w('deals_short.jsonl', [dict(date='2026-10-25', symbol='A', quantity=1), dict(date='2026-10-26', symbol='A', quantity=2)])
    w('shareholding.jsonl', [dict(symbol='A', published_at='2026-10-20T10:00:00+05:30', period_end='2026-09-30'), dict(symbol='A', published_at='2026-10-28T10:00:00+05:30', period_end='2026-09-30')])
    w('sast.jsonl', [dict(symbol='A', published_at='2026-10-26T15:00:00+05:30'), dict(symbol='A', published_at='2026-10-27T15:00:00+05:30')])
    w('insider.jsonl', [dict(symbol='A', filed_at='26-Oct-2026 11:16', filed_date='2026-10-26'), dict(symbol='A', filed_at='28-Oct-2026 11:16', filed_date='2026-10-28')])
    w('fo_oi.jsonl', [dict(date='2026-10-26', symbol='A'), dict(date='2026-10-27', symbol='A')])
    f = FLW.load_feeds('2026-10-26', TS, feeds_dir=str(tmp_path))
    assert [r['date'] for r in f['deals']] == ['2026-10-26']
    assert [r['date'] for r in f['deals_short']] == ['2026-10-25']
    assert len(f['shareholding']) == 1 and len(f['sast']) == 1 and len(f['insider']) == 1 and [r['date'] for r in f['fo_oi']] == ['2026-10-26']
    assert f['fo_ban'] == [] and f['fo_ban_ok'] is False and f['deals_ok'] is True                           # a missing file is [] and says so
    late = FLW.load_feeds('2026-10-30', FLW.session_end_ts('2026-10-30'), feeds_dir=str(tmp_path))
    assert len(late['deals']) == 2 and len(late['shareholding']) == 2 and len(late['deals_short']) == 2


def test_real_feeds_replay_for_2026_10_26_contains_no_row_published_after_the_cut():
    if not os.path.exists(os.path.join(FLW.FEEDS_DIR, 'deals.jsonl')):
        pytest.skip('feeds not on disk')
    f = FLW.load_feeds('2026-10-26', TS)
    cut = FLW.FL._as_aware(TS)
    assert f['deals'] and all(r['date'] <= '2026-10-26' for r in f['deals'])
    assert all(r['date'] <= '2026-10-25' for r in f['deals_short'])
    assert all(r['date'] <= '2026-10-26' for r in f['fo_oi'])
    for name in ('shareholding', 'sast'):
        assert f[name] and all(FLW.FL._as_aware(r['published_at']) <= cut for r in f[name]), name
    assert all(FLW.FL._as_aware(FLW.FL.to_ist_iso(r['filed_at'])) <= cut for r in f['insider'] if r.get('filed_at'))


# ================================================================= fund footprint (disclosed fund adds)
def _sh(period, mf, ins, fpi, public, pledged=None, published='2026-10-20T10:00:00+05:30'):
    return dict(symbol='A', period_end=period, quarter_end=period, public_pct=public, mf_pct=mf, insurance_pct=ins, fpi_pct=fpi, published_at=published, promoter_pledged_shares=pledged)


def _deal(date, cls, side, cr, rt=False):
    return dict(symbol='A', date=date, client_class=cls, side=side, value_cr=cr, round_trip=rt, kind='BULK')


def test_fund_footprint_components_blend_and_fire_with_hand_values():
    dates = S.default_dates(30)
    t = 29
    sh = [_sh('2026-06-30', 5.0, 1.0, 4.0, 40.0), _sh('2026-09-30', 6.0, 1.5, 4.5, 40.0)]                       # 10.0 -> 12.0 of 100 = +2.0 pp = 5.0 % of a 40 % float
    deals = [_deal(dates[25], 'MF', 'BUY', 6.0), _deal(dates[26], 'MF', 'BUY', 6.0), _deal(dates[27], 'FPI', 'SELL', 2.0),
             _deal(dates[28], 'BROKER_PROP', 'BUY', 50.0), _deal(dates[28], 'MF', 'BUY', 100.0, rt=True), _deal(dates[0], 'MF', 'BUY', 99.0)]      # last: outside the 20-session window
    dvz = [None] * 20 + [1.2, 1.5, 0.5, 2.0, 1.1, 0.9, 1.3, 1.0, 2.2, 0.4]
    raw = FLW.fund_footprint_raw(sh, deals, dates, t, [100.0] * 30, dvz)
    assert raw['qoqInstPp'] == pytest.approx(2.0) and raw['qoqPctOfFloat'] == pytest.approx(5.0) and raw['quarter'] == '2026-09-30'
    assert raw['dealNetCr'] == pytest.approx(10.0) and raw['dealByClass'] == {'MF': 12.0, 'FPI': -2.0}
    assert raw['dealNetOverMdvt'] == pytest.approx(10.0)                                                      # median day = 100 lakh = 1.0 crore
    assert raw['persistDays'] == 7 and raw['persistMeanDvz'] == pytest.approx(1.21)
    assert any('AMC' in m for m in raw['missing'])                                                            # no scheme-adder count: said, not invented
    b = FLW.fund_footprint_blend(raw, qoq_norm=(2.0, 3.0))
    assert b['legs'] == {'qoq': 1.0, 'deals': 3.0, 'persistence': 1.21}                                      # deals leg capped at 3
    assert b['score'] == pytest.approx((1.0 + 3.0 + 1.21) / 3, abs=1e-3) and b['fired'] is True
    assert 'disclosed' in b['label'] and 'z' in b['units']
    sell = [_deal(dates[26], 'MF', 'SELL', 6.0)]
    raw2 = FLW.fund_footprint_raw([_sh('2026-06-30', 5.0, 1.0, 4.0, 40.0), _sh('2026-09-30', 4.0, 1.0, 4.0, 40.0)], sell, dates, t, [100.0] * 30, dvz)
    b2 = FLW.fund_footprint_blend(raw2, qoq_norm=(2.0, 3.0))
    assert b2['fired'] is False and b2['legs']['qoq'] < 0 and b2['legs']['deals'] < 0                          # funds leaving: no fire even though delivery z is high


def test_fund_footprint_needs_two_legs_and_two_consecutive_quarters():
    dates = S.default_dates(30)
    raw = FLW.fund_footprint_raw([_sh('2026-09-30', 6.0, 1.5, 4.5, 40.0)], [], dates, 29, None, [None] * 30)
    assert raw['qoqPctOfFloat'] is None and raw['dealNetOverMdvt'] is None and raw['persistMeanDvz'] is None
    assert FLW.fund_footprint_blend(raw, (0.0, 1.0))['score'] is None and FLW.fund_footprint_blend(raw, (0.0, 1.0))['fired'] is False
    gap = FLW.fund_footprint_raw([_sh('2025-12-31', 5.0, 1.0, 4.0, 40.0), _sh('2026-09-30', 6.0, 1.5, 4.5, 40.0)], [], dates, 29, None, [None] * 30)
    assert gap['qoqPctOfFloat'] is None                                                                       # three quarters apart: not a QoQ change


# ================================================================= promoter conviction
def _ins(value, mode='Market Purchase', promoter=True, acq='ACQ', filed='2026-10-20', sec='Equity Shares'):
    return dict(symbol='A', is_promoter=promoter, acq_disp=acq, mode=mode, value=value, filed_date=filed, security_type=sec)


def test_promoter_open_market_buys_minus_pledge_rise_as_a_multiple_of_traded_value():
    dates = S.default_dates(80)
    t = 79
    filed = dates[70]
    insider = [_ins(3e7, filed=filed), _ins(9e7, mode='ESOP', filed=filed), _ins(9e7, mode='Gift', filed=filed), _ins(9e7, mode='Off Market', filed=filed),
               _ins(9e7, promoter=False, filed=filed), _ins(9e7, filed=dates[2]), _ins(4e7, acq='DISP', mode='Market Sale', filed=filed)]
    sast = [dict(symbol='A', is_promoter=True, direction='ACQ', mode='Open Market', shares_acquired=100000, filed_date=filed),
            dict(symbol='A', is_promoter=True, direction='ACQ', mode='Preferential Allotment', shares_acquired=9e6, filed_date=filed)]
    sh = [_sh('2026-06-30', 1, 1, 1, 40, pledged=1_000_000), _sh('2026-09-30', 1, 1, 1, 40, pledged=1_200_000)]
    r = FLW.promoter_conviction_at(insider, sast, sh, dates, t, 100.0, [100.0] * 80)
    assert r['insiderBuyCr'] == pytest.approx(3.0) and r['sastOpenMarketCr'] == pytest.approx(1.0)              # ESOP / gift / off-market / non-promoter / old / preferential never counted
    assert r['pledgeRiseCr'] == pytest.approx(2.0) and r['netCr'] == pytest.approx(1.0) and r['promoterSellCr'] == pytest.approx(4.0)
    assert r['netOverMdvt'] == pytest.approx(1.0) and r['fired'] is True and r['pledgeKnown'] is True and 'open-market' in r['label']
    big_pledge = [_sh('2026-06-30', 1, 1, 1, 40, pledged=1_000_000), _sh('2026-09-30', 1, 1, 1, 40, pledged=1_500_000)]
    r2 = FLW.promoter_conviction_at(insider, sast, big_pledge, dates, t, 100.0, [100.0] * 80)
    assert r2['netCr'] == pytest.approx(-2.0) and r2['fired'] is False                                         # pledge rising faster than the buying
    only_noise = FLW.promoter_conviction_at([_ins(9e7, mode='ESOP', filed=filed), _ins(9e7, mode='Gift', filed=filed)], [], [], dates, t, 100.0, [100.0] * 80)
    assert only_noise['fired'] is False and only_noise['insiderBuyCr'] == 0.0 and only_noise['pledgeKnown'] is False
    release = [_sh('2026-06-30', 1, 1, 1, 40, pledged=1_000_000), _sh('2026-09-30', 1, 1, 1, 40, pledged=800_000)]
    assert FLW.promoter_conviction_at(insider, sast, release, dates, t, 100.0, [100.0] * 80)['netCr'] == pytest.approx(5.0)       # a pledge release adds


# ================================================================= short covering
def test_short_series_is_none_where_the_feed_has_no_coverage_never_zero():
    dates = S.default_dates(8)
    rows = [dict(symbol='A', date=dates[2], quantity=500), dict(symbol='A', date=dates[2], quantity=250), dict(symbol='A', date=dates[5], quantity=100)]
    covered = {dates[i] for i in (1, 2, 3, 5)}
    assert FLW.short_series(rows, dates, 7, covered) == [None, 0.0, 750.0, 0.0, None, 100.0, None, None]


def test_short_covering_needs_t5b_today_and_a_short_sale_spike_in_the_prior_five_sessions():
    r = random.Random(2)
    base = [100.0 + r.uniform(-10, 10) for _ in range(80)]
    spike = list(base); spike[77] = 900.0                                                                       # a spike two sessions ago
    t5 = dict(fired=True, futOiChangeZ=-2.1, returnAdr=1.4)
    a = FLW.short_covering_at(t5, spike + [100.0], 80)
    assert a['fired'] is True and a['shortSaleZMax5'] >= 2.0 and a['t5bFired'] is True and a['futOiChangeZ'] == -2.1
    b = FLW.short_covering_at(t5, base + [100.0], 80)
    assert b['fired'] is False and b['shortSaleZMax5'] < 2.0
    c = FLW.short_covering_at(dict(fired=False), spike + [100.0], 80)
    assert c['fired'] is False and c['shortSaleZMax5'] >= 2.0                                                  # a spike alone is not covering
    d = FLW.short_covering_at(t5, [None] * 81, 80)
    assert d['fired'] is False and d['shortSaleDataKnown'] is False                                            # no coverage: unknown, said so
    assert FLW.short_covering_at(None, spike + [100.0], 80) is None                                            # not an F&O stock


# ================================================================= the join
def test_scores_for_joins_feeds_to_one_stock_and_never_reads_after_the_cut():
    d = t5_drawing()
    H = d.hist()
    t = H.n - 1
    dates = H.dates
    sess = dates[t]
    ts = FLW.session_end_ts(sess)
    feeds = dict(shareholding=[_sh('2026-06-30', 5.0, 1.0, 4.0, 40.0, pledged=1_000_000), _sh('2026-09-30', 7.0, 1.5, 5.0, 40.0, pledged=1_000_000)],
                 sast=[], insider=[_ins(5e7, filed=dates[t - 3])], deals=[_deal(dates[t - 2], 'MF', 'BUY', 5.0)], deals_short=[], deals_ok=True)
    for r in feeds['shareholding']: r['symbol'] = 'SYN'
    for r in feeds['insider'] + feeds['deals']: r['symbol'] = 'SYN'
    rows = [dict(symbol='SYN', date=dates[j], quantity=100.0 + (j % 5)) for j in range(0, t)]
    rows += [dict(symbol='SYN', date=dates[t - 2], quantity=2000.0)]
    feeds['deals_short'] = rows
    fc = FLW.FlowContext(feeds, sess, ts)
    t5 = S.t5_short_cover_at(H, t)
    out = FLW.scores_for(fc, {'SYN': (H, t, t5)})['SYN']
    assert set(out) == set(FLW.SCORE_NAMES)
    assert out['promoter_conviction']['insiderBuyCr'] == pytest.approx(5.0) and out['promoter_conviction']['fired'] is True
    assert out['short_covering']['t5bFired'] is True and out['short_covering']['shortSaleZMax5'] >= 2.0 and out['short_covering']['fired'] is True
    assert out['fund_footprint']['dealNetCr'] == pytest.approx(5.0)
    out2 = FLW.scores_for(fc, {'SYN': (H, t, None)})['SYN']                                                    # a non-F&O stock has no short-covering read
    assert out2['short_covering'] is None


def test_fpi_rotation_and_slb_squeeze_are_none_with_reason_when_feeds_are_absent():
    """EGE_W3 s.C: NSDL FPI holding and SLB feeds are not on disk -> the scores are None (never a number from nothing) and the reason is named."""
    d = t5_drawing()
    H = d.hist()
    t = H.n - 1
    sess = H.dates[t]
    fc = FLW.FlowContext(dict(shareholding=[], sast=[], insider=[], deals=[], deals_short=[], fo_oi=[], fo_ban=[], deals_ok=False,
                              nsdl_fpi_ok=False, slb_ok=False), sess, FLW.session_end_ts(sess))
    out = FLW.scores_for(fc, {'SYN': (H, t, None)})['SYN']
    assert out['fpi_rotation'] is None and out['slb_squeeze'] is None
    assert 'nsdl_fpi' in FLW.FEED_SCORES['fpi_rotation'] and FLW.absent_reason(fc.feeds, 'slb_squeeze').startswith('feed absent')
