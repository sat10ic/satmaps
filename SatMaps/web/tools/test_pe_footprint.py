"""PE_FOOTPRINT tests: footprint.py pe_* detectors and stage.py stage_* detectors, on hand-drawn series, plus the auction-close rule, the small-cap
deal check, the store-prefix inputs and a no-look-ahead property over every new detector.

Run (from SatMaps):  <python> -m pytest -p no:cacheprovider --basetemp design/agent_briefs/_pyt_pefoot web/tools/test_pe_footprint.py -q

Each series is drawn by the helpers below; expected values are worked out from the drawing. Only in-memory inputs are used (no feed or store read
happens here: every ext input is passed in), so nothing touches the owner's data.
"""
import math
import os
import random
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import footprint as F  # noqa: E402
import stage as ST  # noqa: E402
import structure as S  # noqa: E402
from structure import SHist  # noqa: E402


# ---------------------------------------------------------------- builders
def R(o, h, l, c, v=1e6, dqf=0.40, trades=1000.0, avg=None):
    return dict(o=o, h=h, l=l, c=c, v=v, dq=v * dqf, trades=trades, avg=(h + l) / 2.0 if avg is None else avg)


def flat(n, px=100.0, v=1e6, dqf=0.40, trades=1000.0):
    return [R(px, px + 0.5, px - 0.5, px, v=v, dqf=dqf, trades=trades) for _ in range(n)]


def quiet(n, px=100.0, seed=7):
    """Noisy baseline: gives delivery / ticket z-scores a variance to be measured against."""
    r = random.Random(seed)
    rows, p = [], px
    for _ in range(n):
        c = p + r.uniform(-0.25, 0.25)
        h = max(p, c) + r.uniform(0.3, 0.5)
        l = min(p, c) - r.uniform(0.3, 0.5)
        rows.append(R(p, h, l, c, v=1e6 * r.uniform(0.8, 1.2), dqf=0.40 * r.uniform(0.9, 1.1), trades=1000 * r.uniform(0.8, 1.2)))
        p = c
    return rows


def series(rows, dates=None, a=None, ext=None, deals=None, auction=None):
    c = [r['c'] for r in rows]
    n = len(rows)
    ret = [None] + [(c[j] / c[j - 1] - 1.0) * 100.0 for j in range(1, n)]
    return SHist([r['o'] for r in rows], [r['h'] for r in rows], [r['l'] for r in rows], c, [r['v'] for r in rows], ret,
                 a=a, adr=lambda j: 2.0, turn=[r['v'] * r['avg'] / 1e5 for r in rows], avg=[r['avg'] for r in rows],
                 dq=[r['dq'] for r in rows], trades=[r['trades'] for r in rows], prev=[None] + c[:-1],
                 dates=dates or S.default_dates(n), sym='SYN', auction=auction if auction is not None else [False] * n,
                 ext=ext or {}, deals=deals)


def closes_rows(closes, spread=0.5, v=1e6, dqf=0.40):
    """Rows whose open is the prior close and whose high / low sit `spread` either side of the open-close range."""
    rows, p = [], closes[0]
    for c in closes:
        o = p
        rows.append(R(o, max(o, c) + spread, min(o, c) - spread, c, v=v, dqf=dqf))
        p = c
    return rows


def ramp(p0, p1, n):
    """n closes moving linearly from p0 (excluded) to p1 (included)."""
    return [p0 + (p1 - p0) * (k + 1) / n for k in range(n)]


# ---------------------------------------------------------------- HV1 / HVE / HVIPO
def test_hv1_fires_only_above_the_prior_250_session_max():
    rows = flat(260)
    rows[-1] = R(100, 100.5, 99.5, 100, v=1.01e6)
    r = F.hv1_at(series(rows), 259)
    assert r['fired'] is True and r['priorMax'] == pytest.approx(1e6, rel=1e-9)
    rows[-1] = R(100, 100.5, 99.5, 100, v=1e6)                       # equal to the max is not above it
    assert F.hv1_at(series(rows), 259)['fired'] is False


def test_hv1_is_unevaluable_without_200_valid_prior_volumes():
    assert F.hv1_at(series(flat(150)), 149) is None



def test_hve_uses_the_restated_store_prefix():
    rows = flat(260)
    rows[-1] = R(100, 100.5, 99.5, 100, v=1.5e6)
    pref = [1e6] * 260
    pref[259] = 1.2e6
    r = F.hve_at(series(rows, ext=dict(vol_prefix_before=pref)), 259)
    assert r['fired'] is True and r['allTimeMax'] == pytest.approx(1.2e6)
    pref[259] = 1.6e6
    assert F.hve_at(series(rows, ext=dict(vol_prefix_before=pref)), 259)['fired'] is False
    assert F.hve_at(series(rows, ext=dict(vol_prefix_before=None)), 259) is None


def test_hve_bonus_issue_is_restated_so_the_bonus_day_does_not_fake_an_all_time_max():
    # 1:1 bonus at session 100: the close halves (ratio 2.0 on the store's own closes); volume after the bonus is 1.2e6 a day.
    raw = [1e6] * 100 + [1.2e6] * 5
    closes = [100.0] * 100 + [50.0] * 5
    breaks = F.scale_breaks(closes)
    assert list(breaks) == [100] and breaks[100] == pytest.approx(2.0)
    restated = F.adjusted_prefix_max(raw, breaks, 105)
    unadjusted = F.adjusted_prefix_max(raw, {}, 105)
    assert restated == pytest.approx(2e6) and unadjusted == pytest.approx(1.2e6)
    rows = [R(c, c + 0.5, c - 0.5, c, v=v) for c, v in zip(closes, raw)] + [R(50, 50.5, 49.5, 50, v=1.5e6)]
    assert F.hve_at(series(rows, ext=dict(vol_prefix_before=[None] * 105 + [restated])), 105)['fired'] is False
    assert F.hve_at(series(rows, ext=dict(vol_prefix_before=[None] * 105 + [unadjusted])), 105)['fired'] is True   # the raw history fakes it
    rows[-1] = R(50, 50.5, 49.5, 50, v=2.5e6)
    assert F.hve_at(series(rows, ext=dict(vol_prefix_before=[None] * 105 + [restated])), 105)['fired'] is True


def test_scale_breaks_use_the_adr_band_only():
    assert F.scale_breaks([100.0, 150.0, 100.0]) == {}                      # 1.5x and 0.67x are inside the band
    br = F.scale_breaks([100.0, 45.0])
    assert list(br) == [1] and br[1] == pytest.approx(100.0 / 45.0)


def test_hvipo_waits_for_the_listing_week_to_close_and_is_none_for_non_ipos():
    rows = flat(260)
    dates = S.default_dates(260)
    rows[-1] = R(100, 100.5, 99.5, 100, v=2e6)
    ipo = dict(listed=dates[0], end=dates[4], max=1.5e6)
    H = series(rows, dates=dates, ext=dict(ipo_week=ipo))
    assert F.hvipo_at(H, 259)['fired'] is True
    assert F.hvipo_at(H, 4) is None                                  # the listing week itself is not evaluated
    assert F.hvipo_at(series(rows, dates=dates), 259) is None        # not an IPO


# ---------------------------------------------------------------- 50-day volume step-up
def test_volstep50_is_the_sma50_ratio_sixty_sessions_apart():
    rows = flat(80) + flat(50, v=2e6)                                # t = 129: SMA50 = 2e6; t - 60 = 69: SMA50 = 1e6
    r = F.volstep50_at(series(rows), 129)
    assert r['fired'] is True and r['ratio'] == pytest.approx(2.0)
    flat_rows = flat(130)
    assert F.volstep50_at(series(flat_rows), 129)['fired'] is False


# ---------------------------------------------------------------- accumulation / distribution days
def acc_dist_rows():
    rows = flat(40)
    p = 100.0
    acc, dist = {43, 47, 51, 55, 59}, {45, 49}
    for k in range(40, 60):
        if k in acc:
            c = p * 1.01
            rows.append(R(p, c + 0.05, c - 0.95, c, v=2e6, dqf=0.6))
        elif k in dist:
            c = p * 0.97
            rows.append(R(p, p + 0.05, c - 0.05, c, v=2e6, dqf=0.6))
        else:
            c = p
            rows.append(R(p, p + 0.5, p - 0.5, c, v=1e6, dqf=0.4))
        p = c
    return rows


def test_accumulation_day_fires_and_the_20_session_delta_nets_distribution():
    H = series(acc_dist_rows())
    r = F.accdist_at(H, 59)
    assert r['today'] == 'ACCUMULATION' and r['fired'] is True
    assert (r['acc20'], r['dist20'], r['delta20']) == (5, 2, 3)
    r58 = F.accdist_at(H, 58)
    assert r58['today'] == 'NEUTRAL' and r58['fired'] is False and r58['delta20'] == 2


def test_day_classes_for_a_distribution_and_an_accumulation_day():
    rows = acc_dist_rows()
    H = series(rows)
    assert F.day_class(H, 45) == 'DISTRIBUTION' and F.day_class(H, 43) == 'ACCUMULATION'


def test_accumulation_needs_delivery_at_least_50_percent():
    rows = acc_dist_rows()
    rows[59] = R(rows[58]['c'], rows[58]['c'] * 1.01 + 0.05, rows[58]['c'] - 0.0, rows[58]['c'] * 1.01, v=2e6, dqf=0.45)
    assert F.day_class(series(rows), 59) != 'ACCUMULATION'


# ---------------------------------------------------------------- red-vs-green VDU
def vdu_rows(red_v=0.4e6):
    rows, p = [], 100.0
    for k in range(60):
        if k < 50:
            c = 100 + (1.5 if k % 2 else -1.5)                       # wide, alternating legs
            o = p
            rows.append(R(o, max(o, c) + 1.0, min(o, c) - 1.0, c, v=1e6))
        else:
            c = 100 + (0.1 if k % 2 else -0.1)                       # narrow: volume dries up on the red legs
            o = p
            v = 1e6 if k % 2 else red_v
            rows.append(R(o, max(o, c) + 0.1, min(o, c) - 0.1, c, v=v))
        p = c
    return rows


def test_red_vdu_fires_when_red_volume_dries_up_inside_a_compressed_base():
    r = F.vdu_red_at(series(vdu_rows(0.4e6)), 59)
    assert r['fired'] is True and r['inBase'] is True
    assert r['redVsSma20'] < 0.75 and r['atrRatio'] <= 0.65


def test_red_vdu_refuses_when_red_volume_is_not_dry():
    assert F.vdu_red_at(series(vdu_rows(1.0e6)), 59)['fired'] is False


# ---------------------------------------------------------------- absorption (auction-aware) and the small-cap deal check
def absorb_rows(seed=7, dqf=0.8, trades=400.0, close_at_high=True):
    rows = quiet(80, seed=seed)
    p = rows[-1]['c']
    c = p + 0.5
    h = c + 0.1
    l = c - 1.0 if close_at_high else c - 0.1
    rows.append(R(p, h, l, c, v=2e6, dqf=dqf, trades=trades))
    return rows


def test_absorption_fires_on_delivery_ticket_dcr_and_close_above_vwap():
    r = F.absorb_at(series(absorb_rows()), 80)
    assert r['fired'] is True
    assert r['closeAboveVwap'] is True and r['auction_close'] is None and r['dealXcheck'] == 'MCAP_UNKNOWN'
    assert r['deliveryZ'] >= 2.0 and r['ticketZ'] >= 1.5 and r['dcr'] >= 0.70 and r['delivPer'] >= 50


def test_absorption_refuses_low_delivery_and_low_dcr():
    assert F.absorb_at(series(absorb_rows(dqf=0.30)), 80)['fired'] is False
    assert F.absorb_at(series(absorb_rows(close_at_high=False)), 80)['fired'] is False


def test_auction_close_uses_its_own_key_and_never_the_pre_switch_leg():
    rows = absorb_rows()
    auc = [False] * 80 + [True]
    r = F.absorb_at(series(rows, auction=auc), 80)
    assert r['auction_close'] is True and r['closeAboveVwap'] is None and r['auctionClose'] is True and r['fired'] is True
    rows[-1] = R(rows[-1]['o'], rows[-1]['c'] + 0.1, rows[-1]['c'] - 1.0, rows[-1]['c'] - 0.6, v=2e6, dqf=0.8, trades=400.0)
    r2 = F.absorb_at(series(rows, auction=auc), 80)
    assert r2['auction_close'] is False and r2['fired'] is False


def _small(deals, shares=10.0):
    rows = absorb_rows()
    return series(rows, ext=dict(shares_cr=shares), deals=deals)


def test_small_cap_deal_check_labels():
    d_last = S.default_dates(81)[-1]
    assert F.absorb_at(_small(None), 80)['dealXcheck'] == 'DEALS_FEED_ABSENT'
    assert F.absorb_at(_small(None), 80)['fired'] is False
    assert F.absorb_at(_small([]), 80)['dealXcheck'] == 'NO_DEAL'
    assert F.absorb_at(_small([]), 80)['fired'] is True
    small_buy = [dict(date=d_last, side='BUY', kind='BLOCK', value_cr=2.0)]
    assert F.absorb_at(_small(small_buy), 80)['dealXcheck'] == 'DEAL_SEEN'
    big_buy = [dict(date=d_last, side='BUY', kind='BLOCK', value_cr=10.0)]         # about 60 % of that day's delivery value
    r = F.absorb_at(_small(big_buy), 80)
    assert r['dealXcheck'] == 'SINGLE_PRINT_SUSPECT' and r['fired'] is False
    sell = [dict(date=d_last, side='SELL', kind='BULK', value_cr=10.0)]
    assert F.absorb_at(_small(sell), 80)['dealXcheck'] == 'NO_DEAL'
    assert F.absorb_at(_small([], shares=5000.0), 80)['dealXcheck'] == 'NOT_SMALL_CAP'    # about Rs 5 lakh crore
    assert F.absorb_at(series(absorb_rows(), ext={}, deals=[]), 80)['dealXcheck'] == 'MCAP_UNKNOWN'


# ---------------------------------------------------------------- delivery spike and day-2 confirmation
def spike_rows(next_close):
    rows = quiet(80)
    p = rows[-1]['c']
    rows.append(R(p, p + 1.0, p - 0.5, p + 0.2, v=2e6, dqf=0.8))              # spike day, high = p + 1.0
    rows.append(R(p + 0.2, p + 1.5, p - 0.2, next_close, v=1.2e6, dqf=0.4))
    return rows


def test_spike_day_is_never_an_entry_and_day_two_confirms_above_the_spike_high():
    p = quiet(80)[-1]['c']
    H = series(spike_rows(p + 1.4))
    assert F.spike_state_at(H, 80)['state'] == 'SPIKE_DAY' and F.spike_state_at(H, 80)['entryAllowed'] is False
    r = F.spike_state_at(H, 81)
    assert r['state'] == 'CONFIRMED' and r['fired'] is True and r['entryAllowed'] is True
    assert F.spike_state_at(series(spike_rows(p + 0.5)), 81)['state'] == 'FAILED'


# ---------------------------------------------------------------- inside-week Friday (doc s8.3 row 6)
def week_rows(friday_v=0.4e6, this_high=101.0):
    rows = []
    for k in range(10):
        if k < 5:
            rows.append(R(100, 102.0, 98.0, 100.0, v=1e6))
        else:
            rows.append(R(100, this_high, 99.0, 100.0, v=(friday_v if k == 9 else 1e6)))
    return rows


def test_inside_week_friday_needs_an_inside_week_and_low_friday_volume():
    assert F.inside_week_friday_at(series(week_rows()), 9)['fired'] is True
    assert F.inside_week_friday_at(series(week_rows(friday_v=1e6)), 9)['fired'] is False
    assert F.inside_week_friday_at(series(week_rows(this_high=103.0)), 9)['fired'] is False
    assert F.inside_week_friday_at(series(week_rows()[:9]), 8)['notFriday'] is True


# ---------------------------------------------------------------- stage: Stage-2 alignment, base count, MA50 touch, beach ball, RS
def stage2_closes():
    a = ramp(110.0, 90.0, 200)                                                 # Stage-1: a decline (weeks under the SMA30)
    b = ramp(a[-1], 150.0, 120)                                                # Stage-2 ignition and advance
    return a + b


def test_stage2_fires_on_a_clean_stage1_to_stage2_advance_with_a_fresh_base():
    rows = closes_rows(stage2_closes())
    H = series(rows)
    r = ST.stage2_at(H, len(rows) - 1)
    assert r['fired'] is True and r['aligned'] is True
    assert r['stage1Weeks'] >= ST.ST_S1_MIN_W and r['baseNo'] == 1
    assert r['weight'] == 1.25 and r['veto'] is False
    assert ST.stage_base_at(H, len(rows) - 1)['fired'] is True


def test_stage2_is_not_aligned_on_a_falling_stock():
    rows = closes_rows(ramp(150.0, 90.0, 320))
    assert ST.stage2_at(series(rows), len(rows) - 1)['fired'] is False


def test_base_count_and_weights_follow_completed_corrections():
    # peak 130, correction to 117 (-10 % or more from the peak), recovery to 135: one completed base
    closes = ramp(90, 130, 40) + ramp(130, 117, 8) + ramp(117, 135, 8)
    H = series(closes_rows(closes))
    assert ST._base_count(H, 0, len(closes) - 1) == (2, False)
    closes2 = closes + ramp(135, 118, 8) + ramp(118, 140, 8)                  # a second correction, recovered
    assert ST._base_count(series(closes_rows(closes2)), 0, len(closes2) - 1) == (3, False)
    assert ST._weight(1) == (1.25, False) and ST._weight(2) == (1.25, False)
    assert ST._weight(3) == (0.75, False) and ST._weight(4) == (0.0, True)


def touch_closes():
    closes = [100.0] * 60 + ramp(100.0, 110.0, 10) + ramp(110.0, 120.0, 20) + ramp(120.0, 118.0, 4) + [118.0] * 4
    return closes


def _sma50(closes, i):
    return sum(closes[i - 49:i + 1]) / 50.0


def test_ma50_first_touch_after_a_breakout_fires_and_a_second_touch_decays():
    closes = touch_closes()
    t1 = len(closes)
    closes = closes + [118.0]                                                # touch 1 (set below)
    closes = closes + [118.5]                                                # no touch: low stays above the SMA
    t2 = len(closes)
    closes = closes + [118.0]                                                # touch 2
    rows = closes_rows(closes, spread=0.2)
    # set the touch bars' lows / highs to bracket the SMA50 of their own close (SMA is a function of the closes only)
    for idx in (t1, t2):
        sma = _sma50(closes, idx)
        rows[idx]['l'], rows[idx]['h'] = sma - 0.3, sma + 0.3
    rows[t1 + 1]['l'] = closes[t1 + 1] - 0.2                                 # the next bar stays above the SMA
    for k in range(t1 + 1, len(rows)):
        if k not in (t1, t2):
            assert rows[k]['l'] > _sma50(closes, k)
    H1 = series(rows[:t1 + 1])
    r1 = ST.ma50_touch_at(H1, t1)
    assert r1['touchNo'] == 1 and r1['touchToday'] is True and r1['fired'] is True and r1['touchWeight'] == 1.0
    H2 = series(rows[:t2 + 1])
    r2 = ST.ma50_touch_at(H2, t2)
    assert r2['touchNo'] == 2 and r2['fired'] is False and r2['touchWeight'] == 0.6


def beach_fixture(stock_rising=True):
    n = 120
    idx = []
    for k in range(n):
        if k < 60:
            idx.append(100 + 20 * k / 59)
        elif k < 100:
            idx.append(120 - 0.5 * (k - 59))
        else:
            idx.append(100 - 0.1 * (k - 99))
    stock = [100 + 40 * k / 119 for k in range(n)] if stock_rising else [140 - 40 * k / 119 for k in range(n)]
    return idx, stock


def test_beach_ball_fires_when_the_stock_beats_a_falling_index_and_holds_its_21_ema():
    idx, stock = beach_fixture(True)
    rows = closes_rows(stock)
    H = series(rows, ext=dict(nifty500=idx))
    r = ST.beach_ball_at(H, 119)
    assert r['fired'] is True and r['beatShare'] == pytest.approx(1.0) and r['holdsEma21'] is True
    assert r['indexDrawdown'] >= 0.10
    idx2, stock2 = beach_fixture(False)
    assert ST.beach_ball_at(series(closes_rows(stock2), ext=dict(nifty500=idx2)), 119)['fired'] is False


def test_rs_new_high_before_price_fires_while_price_is_under_its_pivot_only():
    idx = [100 - 10 * k / 119 for k in range(120)]
    rows = flat(120, px=100.0)
    H = series(rows, ext=dict(nifty500=idx))
    r = ST.rs_high_at(H, 119)
    assert r['fired'] is True and r['rsNewHigh'] is True and r['closeVsPivotPct'] < 0
    rows2 = flat(119, px=100.0) + [R(100, 103, 101.5, 102.0, v=1e6)]          # price clears the 40-session pivot
    assert ST.rs_high_at(series(rows2, ext=dict(nifty500=idx)), 119)['fired'] is False


# ---------------------------------------------------------------- inputs: store prefix, listing week, industry roll-up

def test_store_extras_restate_volume_for_scale_breaks_and_use_only_rows_before_today():
    col = np.array([1.0, 5.0, 2.0, 8.0, 3.0, 9.0, 4.0, 7.0, 6.0, 0.5])
    dates = S.default_dates(10)
    pos = {d: k for k, d in enumerate(dates)}
    store = dict(V=col.reshape(-1, 1), C=np.full((10, 1), 100.0), dates=dates, pos=pos, col={'SYN': 0})
    out = S._store_extras(store, dates, 'SYN', dates[2])
    assert out['vol_prefix_before'][:9] == [None] * 9
    assert out['vol_prefix_before'][9] == pytest.approx(9.0)               # max of rows 0..8; today's own row excluded
    stepped = np.array([100.0] * 5 + [50.0] * 5).reshape(-1, 1)            # a 1:1 bonus between rows 4 and 5
    out2 = S._store_extras(dict(store, C=stepped), dates, 'SYN', dates[2])
    assert out2['vol_prefix_before'][9] == pytest.approx(16.0)             # rows 0..4 x 2 = 16 beat rows 5..8 (max 9)
    assert out['ipo_week']['end'] == dates[6] and out['ipo_week']['max'] == pytest.approx(9.0)   # listing week = rows 2..6
    assert S._store_extras(store, dates, 'NOPE', None)['ipo_week'] is None


def test_industry_roll_up_skips_unmapped_names():
    out = S._industry_delta({'A': 2, 'B': -1, 'C': 5}, {'A': {'ind': 'X'}, 'B': {'ind': 'X'}, 'C': {'ind': '(unmapped)'}})
    assert out == {'X': {'sum': 1, 'n': 2, 'mean': 0.5}}



def test_every_pe_and_stage_detector_is_registered_once_and_in_its_family():
    names = [d[0] for d in S.DETECTORS]
    assert len(names) == len(set(names))
    pe = [n for n in names if n.startswith('pe_')]
    st = [n for n in names if n.startswith('stage_')]
    assert set(pe) == {'pe_hv1', 'pe_hve', 'pe_hvipo', 'pe_volstep50', 'pe_accdist', 'pe_vdu_red', 'pe_absorb', 'pe_absorb_doc',
                       'pe_spike_day', 'pe_spike_confirm', 'pe_iw_friday', 'pe_vdu_chhirag'}
    assert set(st) == {'stage_stage2', 'stage_base', 'stage_ma50_touch', 'stage_beach_ball', 'stage_rs_high'}
    assert all(S.FAMILY[n] == 'micro' for n in pe) and all(S.FAMILY[n] == 'classic' for n in st)
    import registry as RG
    ids = {f['id'] for f in RG.W3_STRUCTURE_FEATURES}
    assert all(f'struct_{n}' in ids for n in pe + st)


def walk(n, seed=11):
    r = random.Random(seed)
    rows, p = [], 100.0
    for _ in range(n):
        c = p * (1 + r.gauss(0.0005, 0.012))
        h = max(p, c) * (1 + abs(r.gauss(0, 0.006)))
        l = min(p, c) * (1 - abs(r.gauss(0, 0.006)))
        rows.append(R(p, h, l, c, v=1e6 * r.uniform(0.5, 2.5), dqf=r.uniform(0.2, 0.8), trades=1000 * r.uniform(0.5, 2.0)))
        p = c
    return rows


NEW = [d[0] for d in S.DETECTORS if d[0].startswith(('pe_', 'stage_'))]


@pytest.mark.parametrize('t', [300, 329])
def test_new_detectors_read_only_bars_up_to_t(t):
    n = 330
    rows = walk(n)
    dates = S.default_dates(n)
    idx = [100 + 5 * math.sin(k / 9.0) for k in range(n)]
    pref = [None] + [max(r['v'] for r in rows[:k]) for k in range(1, n)]
    ext_full = dict(nifty500=idx, shares_cr=10.0, vol_prefix_before=pref, ipo_week=None)
    a_full = [r['c'] * (0.5 if k >= t + 5 else 1.0) for k, r in enumerate(rows)]      # a split-like factor AFTER t must not move any answer at t
    H_full = series(rows, dates=dates, a=a_full, ext=ext_full)
    H_cut = series(rows[:t + 1], dates=dates[:t + 1], ext=dict(nifty500=idx[:t + 1], shares_cr=10.0, vol_prefix_before=pref[:t + 1], ipo_week=None))
    full = S.detect_all(H_full, t)
    cut = S.detect_all(H_cut, t)
    for name in NEW:
        assert full[name] == cut[name], name


# ---------------------------------------------------------------- r2 (coordinator follow-ups): doc z20, Chhirag VDU, universe-median step-up
def test_absorb_doc_uses_the_20_session_quantity_z():
    H = series(absorb_rows())
    r = F.absorb_doc_at(H, 80)
    assert r['fired'] is True and r['zBasis'] == 'doc_z20'
    assert r['deliv_z20'] >= 2.0 and r['ticket_z20'] >= 1.5
    assert F.absorb_doc_at(series(absorb_rows(dqf=0.30)), 80)['fired'] is False
    assert F.absorb_at(H, 80)['zBasis'] == 'log_z60'


def test_chhirag_vdu_reads_volume_context_and_ignores_colour():
    r = F.vdu_chhirag_at(series(vdu_rows(0.3e6)), 59)
    assert r['fired'] is True and r['colourUsed'] is False and r['supplyBars10'] == 0
    assert F.vdu_chhirag_at(series(vdu_rows(1.0e6)), 59)['fired'] is False          # no dry-up
    rows = vdu_rows(0.3e6)
    rows[57] = R(100.1, 100.2, 99.8, 99.85, v=2.5e6)                                  # a heavy bar closing in the bottom third = supply
    r2 = F.vdu_chhirag_at(series(rows), 59)
    assert r2['supplyBars10'] >= 1 and r2['fired'] is False


def test_volstep_pct_fires_only_the_top_decile_with_a_raw_step_of_1_5():
    # 20 stocks: 19 flat at 1.0 and one at 1.2. Top decile by strict rank = pct >= 90: the 1.2 stock has pct 95 but a raw step below 1.5 -> no fire.
    pct, fired = F.volstep_pct({**{f'F{k}': 1.0 for k in range(19)}, 'LOW_TOP': 1.2})
    assert pct['LOW_TOP'] == pytest.approx(95.0) and fired == set()
    # 20 stocks: 18 at 1.0, one at 2.0 (pct 90), one at 3.0 (pct 95): both raw >= 1.5 and in the top decile -> exactly 2 of 20 (10 %).
    pct2, fired2 = F.volstep_pct({**{f'F{k}': 1.0 for k in range(18)}, 'X': 2.0, 'Y': 3.0})
    assert pct2['X'] == pytest.approx(90.0) and pct2['Y'] == pytest.approx(95.0)
    assert fired2 == {'X', 'Y'} and len(fired2) / 20 <= 0.10 + 1e-9


def test_volstep_pct_gives_a_market_wide_step_no_fires():
    pct, fired = F.volstep_pct({s_: 2.0 for s_ in 'ABCDE'})
    assert set(pct.values()) == {0.0} and fired == set()
    assert F.volstep_pct({}) == ({}, set())
