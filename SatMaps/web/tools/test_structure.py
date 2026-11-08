"""structure.py tests: a hand-drawn synthetic series for every detector, the auction-close rule, and a no-look-ahead property test.

Run: python -m pytest -p no:cacheprovider --basetemp design/agent_briefs/_pyt_w3 web/tools/test_structure.py -q   (from SatMaps)

Bars are drawn by `Draw`: quiet baseline bars (small noise, a delivery / ticket history for the z-scores) followed by hand-placed bars. ADR is a flat 2 % of 100,
so 1 ADR = Rs 2 near a price of 100. Every expected value below is worked out from the drawing, not copied from the code's output.
"""
import json
import math
import os
import random
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import structure as S  # noqa: E402
from structure import SHist  # noqa: E402


class Draw:
    """Builds an SHist bar by bar. Every bar carries volume, delivery quantity, trade count and AVG_PRICE so footprint z-scores (dvz / tz) exist."""

    def __init__(self, seed=7, px=100.0):
        self.r = random.Random(seed)
        self.rows = []
        self.px = px
        self.auction = []
        self.last = []
        self.deals_ = None
        self.oi, self.basis, self.ban = [], [], []

    def add(self, o, h, l, c, v=100000.0, dqf=0.40, trades=1000.0, avg=None, auction=False, last=None, oi=None, basis=None):
        avg = avg if avg is not None else (h + l) / 2.0
        self.rows.append(dict(o=o, h=h, l=l, c=c, v=v, dq=v * dqf, trades=trades, avg=avg))
        self.auction.append(auction)
        self.last.append(last)
        self.oi.append(oi)
        self.basis.append(basis)
        self.px = c
        return self

    def quiet(self, n, rng=0.8, v=100000.0):
        """n baseline bars around the current price: tiny noise in range, volume, delivery fraction and ticket count (so the z-scores have a variance)."""
        for _ in range(n):
            p = self.px
            c = p + self.r.uniform(-0.25, 0.25)
            hi, lo = max(p, c) + rng * self.r.uniform(0.3, 0.5), min(p, c) - rng * self.r.uniform(0.3, 0.5)
            vv = v * (1 + self.r.uniform(-0.2, 0.2))
            self.add(p, hi, lo, c, v=vv, dqf=0.40 * (1 + self.r.uniform(-0.2, 0.2)), trades=1000 * (1 + self.r.uniform(-0.2, 0.2)))
        return self

    def ramp(self, n, step, v=100000.0, dqf=0.40, rng=0.4, trades=1000.0):
        """n bars each closing `step` from the last close, body = step, small wicks."""
        for _ in range(n):
            p = self.px
            c = p + step
            self.add(p, max(p, c) + rng * 0.4, min(p, c) - rng * 0.4, c, v=v, dqf=dqf, trades=trades)
        return self

    def to(self, target, n, v=100000.0, dqf=0.40, wick=0.2, trades=1000.0):
        """n bars moving the close linearly to `target`. Wicks extend only in the direction of travel (0.05 against it), so a turning point is a strict pivot."""
        p0 = self.px
        for k in range(1, n + 1):
            c = p0 + (target - p0) * k / n
            p = self.px
            if c >= p: self.add(p, c + wick, p - 0.05, c, v=v, dqf=dqf, trades=trades)
            else: self.add(p, p + 0.05, c - wick, c, v=v, dqf=dqf, trades=trades)
        return self

    def zig(self, *targets, n=6, **kw):
        for tg in targets: self.to(tg, n, **kw)
        return self

    def hist(self, adr=2.0, n=None, fno=False, deals=None, ext=None, dates=None):
        rows = self.rows[:n] if n else self.rows
        m = len(rows)
        c = [r['c'] for r in rows]
        ret = [None] + [(c[j] / c[j - 1] - 1.0) * 100.0 for j in range(1, m)]
        ad = adr if callable(adr) else (lambda j: adr)
        return SHist([r['o'] for r in rows], [r['h'] for r in rows], [r['l'] for r in rows], c, [r['v'] for r in rows], ret, adr=ad,
                     turn=[r['v'] * r['avg'] / 1e5 for r in rows], avg=[r['avg'] for r in rows], dq=[r['dq'] for r in rows],
                     trades=[r['trades'] for r in rows], prev=[None] + c[:-1], sym='SYN', auction=self.auction[:m] if fno else None,
                     last=self.last[:m], deals=deals, ext=ext, dates=dates[:m] if dates else None,
                     oi_chg_pct=self.oi[:m] if any(x is not None for x in self.oi) else None,
                     basis_pct=self.basis[:m] if any(x is not None for x in self.basis) else None)


# ================================================================= classic
def flag_drawing(flag_vol=50000.0, dip=None, pole_step=2.5):
    d = Draw().quiet(60)
    d.ramp(4, pole_step, v=300000.0, dqf=0.70)                           # pole: 4 bars of +2.5 = +10 = 5 ADR, delivery 70 % on 3x volume
    top = d.px
    for k in range(6):                                                   # flag: 6 quiet bars drifting down
        c = top - 0.35 * (k + 1)
        d.add(d.px, max(d.px, c) + 0.05, min(d.px, c) - 0.3, c, v=flag_vol, dqf=0.40)
    if dip is not None: d.rows[-1]['l'] = dip                           # one wick that dips deep into the pole
    return d


def test_flag_fires_on_a_pole_and_a_quiet_flag_with_levels():
    H = flag_drawing().hist()
    t = H.n - 1
    r = S.flag_at(H, t)
    assert r['fired'] is True
    assert r['poleSessions'] >= 2 and r['poleAdr'] >= 3.0 and r['flagSessions'] == 6          # pole: 10 / 2 = 5 ADR; the flag is the last 6 bars
    assert r['volRatio'] <= 0.7 and r['depthOfPole'] <= 0.5 and r['poleDvzMean'] >= 1.0
    assert r['trigger'] > r['stop'] and math.isclose(r['trigger'], max(x for x in H.h[-6:]), abs_tol=0.01)      # buy-stop above the flag high
    assert r['stop'] == pytest.approx(min(x for x in H.l[-6:]), abs=0.01)


def test_flag_refuses_a_heavy_volume_flag_a_deep_flag_and_a_weak_pole():
    assert S.flag_at(flag_drawing(flag_vol=300000.0).hist(), flag_drawing().hist().n - 1)['fired'] is False        # flag volume = pole volume
    deep = flag_drawing(dip=103.0).hist()                                                                           # the flag low is 103: 6 of the ~10.5 pole retraced
    assert S.flag_at(deep, deep.n - 1)['fired'] is False
    weak = flag_drawing(pole_step=1.0).hist()                                                                       # pole 4 = 2 ADR < 3
    assert S.flag_at(weak, weak.n - 1)['fired'] is False


def test_pennant_needs_converging_highs_and_lows():
    d = Draw().quiet(60)
    d.ramp(4, 2.5, v=300000.0, dqf=0.70)
    top = d.px
    for k in range(8):                                                    # highs fall 0.3 a bar, lows rise 0.3 a bar: the span closes from 4.6 to 0.4
        hi, lo = top + 0.1 - 0.3 * k, top - 4.4 + 0.3 * k
        c = (hi + lo) / 2.0
        d.add(d.px, hi, lo, c, v=60000.0)
    H = d.hist()
    r = S.pennant_at(H, H.n - 1)
    assert r['fired'] is True and r['pennantSessions'] == 8 and r['spanShrink'] >= 0.4
    assert r['highSlopeAdr'] < 0 < r['lowSlopeAdr']
    flat = Draw().quiet(60)
    flat.ramp(4, 2.5, v=300000.0, dqf=0.70)
    for _ in range(8): flat.add(flat.px, flat.px + 1.2, flat.px - 1.2, flat.px, v=60000.0)         # parallel range, no convergence
    Hf = flat.hist()
    assert S.pennant_at(Hf, Hf.n - 1)['fired'] is False


def cup_drawing(handle_vol=40000.0, handle_low=95.0, depth_to=80.0, n_down=22, n_up=22):
    d = Draw(px=100.0).quiet(30)
    d.add(100, 100.6, 99.8, 100.4)                                        # a clear peak: 100.6
    d.px = 100.4
    d.add(100.4, 100.5, 99.0, 99.2)
    p0 = d.px
    for k in range(1, n_down + 1):                                        # cosine descent then ascent: a rounded bottom at depth_to
        c = p0 - (p0 - depth_to) * (1 - math.cos(math.pi * k / n_down)) / 2.0
        d.add(d.px, d.px + 0.3, c - 0.3, c, v=90000.0)
    for k in range(1, n_up + 1):
        c = depth_to + (99.0 - depth_to) * (1 - math.cos(math.pi * k / n_up)) / 2.0
        d.add(d.px, c + 0.3, d.px - 0.3, c, v=90000.0)
    rim = d.px
    d.rows[-1]['h'] = rim + 0.6                                           # the right rim high
    for k in range(7):                                                    # handle: 7 bars, down closes on thin volume, all in the upper third
        c = rim - 0.55 * (k + 1)
        d.add(d.px, d.px + 0.2, max(handle_low, c - 0.3), c, v=handle_vol)
    return d


def test_cup_with_handle_fires_with_pivot_and_stop():
    H = cup_drawing().hist()
    r = S.cup_handle_at(H, H.n - 1)
    assert r['fired'] is True, r
    assert 12.0 <= r['cupDepthPct'] <= 35.0 and 30 <= r['cupSessions'] <= 150 and 5 <= r['handleSessions'] <= 15
    assert r['trigger'] > H.c[-1] and r['stop'] < H.c[-1]
    assert r['levels']['peak'] > r['trigger'] - 1.0                      # the handle sits under the left peak


def test_cup_with_handle_refuses_a_deep_handle_a_too_deep_cup_and_a_loud_handle():
    for kw in (dict(handle_low=84.0), dict(depth_to=60.0), dict(handle_vol=300000.0)):
        d = cup_drawing(**kw)
        if kw.get('handle_low'):                                         # make the handle genuinely dip into the cup's lower two thirds
            for k in range(7): d.rows[-1 - k]['l'] = 84.0
        H = d.hist()
        assert S.cup_handle_at(H, H.n - 1)['fired'] is False, kw


def test_inside_cluster_needs_two_inside_days_and_an_nr7():
    d = Draw().quiet(30, rng=2.0)
    d.add(100, 102.0, 98.0, 100.2)                                        # a wide mother bar (range 4)
    d.add(100.2, 101.2, 99.0, 100.0)                                      # inside 1
    d.add(100.0, 100.5, 99.9, 100.1)                                      # inside 2, range 0.6 = the narrowest of 7
    H = d.hist()
    r = S.inside_cluster_at(H, H.n - 1)
    assert r['fired'] is True and r['consecutiveInside'] is True and r['nr7'] is True
    d2 = Draw().quiet(30, rng=2.0)
    d2.add(100, 102.0, 98.0, 100.2)
    d2.add(100.2, 103.0, 99.9, 100.0)                                     # not inside (high above the mother high)
    d2.add(100.0, 100.5, 99.9, 100.1)
    H2 = d2.hist()
    assert S.inside_cluster_at(H2, H2.n - 1)['fired'] is False


def test_three_weeks_tight_uses_weekly_closes():
    d = Draw()
    d.quiet(15)
    # 3 weeks of 5 sessions each; weekly closes 100.0 / 100.6 / 101.0 (spread 1.0 % <= 1.5 %)
    for wk_close in (100.0, 100.6, 101.0):
        d.to(wk_close, 5, wick=0.1)
    H = d.hist(dates=S.default_dates(len(d.rows)))
    t = H.n - 1
    assert H.dates[t - 14].startswith('2026') and S.default_dates(len(d.rows))[0] == '2026-01-05'      # the drawing starts on a Monday, so 5-bar blocks are calendar weeks only after 15 quiet bars
    r = S.three_weeks_tight_at(H, t)
    assert r is not None and r['spreadPct'] <= 1.5 and r['fired'] is True
    wide = Draw()
    wide.quiet(15)
    for wk_close in (100.0, 103.0, 101.0):
        wide.to(wk_close, 5, wick=0.1)
    Hw = wide.hist()
    assert S.three_weeks_tight_at(Hw, Hw.n - 1)['fired'] is False


def test_gap_and_go_needs_the_gap_the_unfilled_range_dcr_and_volume():
    d = Draw().quiet(60)
    p = d.px
    d.add(p, p + 0.5, p - 0.5, p, avg=p)
    prior_high = d.rows[-1]['h']
    d.add(prior_high + 1.5, prior_high + 3.6, prior_high + 1.2, prior_high + 3.4, v=400000.0, dqf=0.55)      # open +1.5 over the high = 0.75 ADR; low above prior close; DCR 0.92
    H = d.hist()
    r = S.gap_go_eod_at(H, H.n - 1)
    assert r['fired'] is True and r['gapAdr'] >= 0.5 and r['unfilledGap'] is True and r['volumeZ'] >= 2.0
    d2 = Draw().quiet(60)
    p = d2.px
    d2.add(p, p + 0.5, p - 0.5, p, avg=p)
    ph = d2.rows[-1]['h']
    d2.add(ph + 1.5, ph + 3.6, p - 0.2, ph + 3.4, v=400000.0)                                          # the gap is filled intraday
    assert S.gap_go_eod_at(d2.hist(), d2.hist().n - 1)['fired'] is False


def bo_drawing():
    """quiet 40 -> impulse to ~121 -> a 25-bar base under 121.2 -> Bar 0 breakout (close above the 20-session high, DCR 0.9, volume 3x)."""
    d = Draw().quiet(40)
    d.ramp(8, 2.6, v=140000.0)                                            # impulse: +20.8 = 10 ADR
    top = d.px
    for k in range(25):                                                   # base 118.3-121.2
        c = top - 1.2 + 1.2 * math.sin(k / 3.0)
        d.add(d.px, min(top + 0.3, max(d.px, c) + 0.4), min(d.px, c) - 0.4, c, v=70000.0)
    lvl = max(r['h'] for r in d.rows[-20:])
    p = d.px
    d.add(p, lvl + 3.6, p - 0.3, lvl + 3.3, v=320000.0, dqf=0.6)           # Bar 0
    return d, lvl


def test_breakout_confirmed_waits_for_a_gap_up_hold_confirmation_and_carries_both_stops():
    d, lvl = bo_drawing()
    H0 = d.hist()
    assert S._bo_bar0(H0, H0.n - 1) is not None                                                         # the drawing's Bar 0 is a valid bar 0
    assert S.breakout_confirmed_at(H0, H0.n - 1)['fired'] is False                                      # day of the breakout bar: skipped
    b0_high, b0_close = d.rows[-1]['h'], d.rows[-1]['c']
    d.add(b0_high + 0.6, b0_high + 3.2, b0_close + 0.2, b0_high + 3.0, v=100000.0)                       # +1: gap up, holds above Bar 0 high, low above Bar 0 close, DCR 0.92
    H = d.hist()
    r = S.breakout_confirmed_at(H, H.n - 1)
    assert r['fired'] is True and 'gap_up_hold' in r['confirmations'] and r['sessionsSinceBar0'] == 1
    assert r['bar0VolumeZ'] >= 1.5 and r['bar0Dcr'] >= 0.7 and r['impulseAdr'] >= 3.0
    assert r['trigger'] == pytest.approx(H.h[-1], abs=0.01)
    assert r['stopFixed4p5'] == pytest.approx(H.h[-1] * 0.955, abs=0.01)
    assert H.h[-1] - 1.5 * 2.0 * H.c[-1] / 100.0 - 0.01 <= r['stopAdrScaled'] <= H.l[-1]            # ADR-scaled stop: confirmation low - 0.1 ADR, capped 1.5 ADR below
    # a second gap-up the next day is NOT the first confirmation
    d.add(H.h[-1] + 0.6, H.h[-1] + 3.0, H.h[-1] + 0.4, H.h[-1] + 2.8, v=100000.0)
    H2 = d.hist()
    assert S.breakout_confirmed_at(H2, H2.n - 1)['fired'] is False


def test_breakout_confirmed_refuses_a_close_back_under_the_level():
    d, lvl = bo_drawing()
    b0_high = d.rows[-1]['h']
    d.add(d.px, d.px + 0.2, lvl - 1.5, lvl - 1.0, v=150000.0)                                           # +1 closes back under the breakout level
    d.add(lvl, lvl + 2.0, lvl - 0.3, lvl + 1.8, v=150000.0)
    H = d.hist()
    assert S.breakout_confirmed_at(H, H.n - 1)['fired'] is False


def test_ma_reclaim_after_failed_breakout_is_its_own_detector():
    d, lvl = bo_drawing()
    d.add(d.px, d.px + 0.3, lvl - 2.2, lvl - 1.8, v=150000.0)                                           # +1: closes back under the level and under the 20 EMA
    d.add(lvl - 1.8, lvl + 2.6, lvl - 2.0, lvl + 2.4, v=200000.0)                                       # +2: first close back above the level and the EMA20
    H = d.hist()
    t = H.n - 1
    assert H.c[t] > H.ema(20)[t]
    r = S.ma_reclaim_after_failed_bo_at(H, t)
    assert r['fired'] is True and r['sessionsSinceBar0'] == 2 and r['failedBelow'] in ('breakout level', '20 EMA')
    assert 'ma_reclaim_after_failed_bo' in S.DETECTOR_NAMES and 'ema50_break_retest' in S.DETECTOR_NAMES and S.ma_reclaim_after_failed_bo_at is not S.ema50_break_retest_at
    assert S.breakout_confirmed_at(H, t)['fired'] is False                                              # a failed breakout is not a confirmation



# ================================================================= zone / pullback
def uptrend_pullback(vol=50000.0, closes=(147.5, 145.5, 143.5, 142.0, 141.0, 140.0), last=(139.7, 140.4, 138.6, 140.1)):
    d = Draw().quiet(10)
    d.ramp(100, 0.5)                                                      # a steady 0.5-a-day trend: the EMA50 slope is ~0.095 ADR/day
    for c in closes: d.add(d.px, d.px + 0.05, c - 0.3, c, v=vol)       # red days that stay ABOVE the EMA50 (a close under it would count as a cross)
    d.add(last[0], last[1], last[2], last[3], v=120000.0, dqf=0.45)     # reclaim candle: low touches the EMA50, closes in the top of its range
    return d


def test_ema50_zone_and_pullback_fire_in_a_trend_zone_with_the_slope_in_adr():
    H = uptrend_pullback().hist()
    t = H.n - 1
    z = S.ema50_zone(H, t)
    assert z['state'] == 'TREND' and z['slopeAdr'] >= 0.08 and z['crosses20'] == 0
    r = S.ma50_pullback_at(H, t)
    assert r['fired'] is True and r['weeklyAboveRising20'] is True and r['vduOk'] is True and r['distToEma50Adr'] <= 0.5
    assert r['drawdownFrom20dHighAdr'] >= 3.0 and r['dcr'] >= 0.6 and r['rs63Checked'] is False
    assert r['stop'] < H.c[t] < r['trigger'] + 1.0


def test_ma50_pullback_refuses_loud_volume_a_weak_rs_and_a_chop_zone():
    loud = uptrend_pullback(vol=400000.0).hist()
    assert S.ma50_pullback_at(loud, loud.n - 1)['fired'] is False
    weak = uptrend_pullback().hist(ext=dict(rs63=55.0))
    r = S.ma50_pullback_at(weak, weak.n - 1)
    assert r['fired'] is False and r['rs63Checked'] is True
    assert S.ma50_pullback_at(uptrend_pullback().hist(ext=dict(rs63=85.0)), weak.n - 1)['fired'] is True
    chop = Draw().quiet(200)                                              # flat price: |slope| < 0.05 ADR -> CHOP, never a trend pullback
    Hc = chop.hist()
    z = S.ema50_zone(Hc, Hc.n - 1)
    assert z['state'] == 'CHOP' and S.ma50_pullback_at(Hc, Hc.n - 1)['fired'] is False
    cross = uptrend_pullback(closes=(147.5, 143.5, 138.0, 136.5, 140.0, 138.5))                                       # closes under then back over the EMA50: >= 2 crosses
    Hx = cross.hist()
    assert S.ema50_zone(Hx, Hx.n - 1)['crosses20'] >= 2 and S.ma50_pullback_at(Hx, Hx.n - 1)['fired'] is False


# ================================================================= SMC
def test_bos_fires_on_the_first_close_above_the_last_pivot_in_a_higher_high_higher_low_sequence():
    d = Draw().quiet(30).zig(110, 104, 116, 108, n=6).to(118, 5)
    H = d.hist()
    t = H.n - 1
    r = S.bos_choch_at(H, t)
    assert r['fired'] is True and r['kind'] == 'BOS' and r['trend'] == 'UP' and r['breakAdr'] > 0
    assert r['level'] == pytest.approx(116.2, abs=0.01) and r['pivotKnownFrom'] <= H.dates[t]               # the level is a pivot that was already knowable
    prev = S.bos_choch_at(H, t - 1)
    assert prev['kind'] is None                                                                              # the bar before closed 116.0 under the level 116.2
    again = Draw().quiet(30).zig(110, 104, 116, 108, n=6).to(118, 5).to(119, 1)
    assert S.bos_choch_at(again.hist(), again.hist().n - 1)['kind'] is None                                  # a later close above is not the FIRST


def test_choch_is_the_first_close_above_the_last_lower_high_after_lower_highs_and_lower_lows():
    d = Draw(px=130.0).quiet(30).zig(120, 126, 114, 120, 110, n=6).to(122, 6)
    H = d.hist()
    t = H.n - 1
    r = S.bos_choch_at(H, t)
    assert r['kind'] == 'CHOCH' and r['trend'] == 'DOWN' and r['level'] == pytest.approx(120.2, abs=0.01)
    views = S.detect_all(H, t)
    assert views['choch']['fired'] is True and views['bos']['fired'] is False and views['choch_down']['fired'] is False


def test_bearish_choch_is_a_long_structure_exit_only_when_the_trend_was_up():
    d = Draw().quiet(30).zig(110, 104, 116, 108, n=6).to(114, 4).to(105, 1)
    H = d.hist()
    t = H.n - 1
    r = S.bos_choch_at(H, t)
    assert r['bearish'] is True and r['trend'] == 'UP' and S.detect_all(H, t)['choch_down']['fired'] is True


def ob_drawing(extra_touches=0, mitigate=False):
    d = Draw().quiet(40).to(110, 10).to(105.0, 6)
    d.add(106.0, 106.1, 104.8, 105.2)                                    # q: the last DOWN bar before the impulse; zone = 104.8 .. 106.0
    d.add(105.2, 107.6, 105.1, 107.4, v=180000.0)
    d.add(107.4, 109.9, 107.3, 109.7, v=180000.0)
    d.add(109.7, 112.3, 109.6, 112.0, v=180000.0)                        # closes above the pivot high 110.2: the BOS bar; impulse 6.8 = 3 ADR
    d.to(114, 2).to(112.5, 2).to(111, 1)
    for _ in range(extra_touches):                                       # earlier returns into the zone that held
        d.add(111.0, 111.1, 105.7, 106.8)
        d.to(111.5, 3)
    if mitigate:
        d.add(d.px, d.px + 0.1, 103.5, 104.2)                             # a close under the zone low 104.8 kills it
        d.to(108, 2)
    d.to(108.5, 2)
    d.add(108.0, 108.2, 105.6, 105.9)                                    # t: the return into the zone
    return d


def test_order_block_fires_on_the_first_return_with_zone_and_blockdvz():
    H = ob_drawing().hist()
    r = S.order_block_at(H, H.n - 1)
    assert r['fired'] is True and r['status'] == 'FIRST_TOUCH' and r['touchCount'] == 1
    assert r['zone_touch_count'] == 1 and r['fresh_first_touch'] is True and r['depleted_support'] is False
    assert r['zoneLow'] == pytest.approx(104.8, abs=0.01) and r['zoneHigh'] == pytest.approx(106.0, abs=0.01)
    assert r['impulseAdr'] >= 2.0 and r['stop'] == r['zoneLow'] and r['ageSessions'] > 5


def test_order_block_is_depleted_support_after_three_touches_and_dead_after_a_close_under_it():
    H = ob_drawing(extra_touches=2).hist()
    r = S.order_block_at(H, H.n - 1)
    assert r['fired'] is False and r['status'] == 'DEPLETED_SUPPORT' and r['touchCount'] == 3
    assert r['zone_touch_count'] == 3 and r['fresh_first_touch'] is False and r['depleted_support'] is True
    H2 = ob_drawing(extra_touches=1).hist()
    assert S.order_block_at(H2, H2.n - 1)['fired'] is False                                                  # second touch: not the first
    H3 = ob_drawing(mitigate=True).hist()
    assert S.order_block_at(H3, H3.n - 1)['fired'] is False


def fvg_drawing(early_touch=False):
    d = Draw().quiet(40)
    p = d.px
    d.add(p, p + 0.5, p - 0.5, p + 0.3)                                  # bar i-2: high p + 0.5
    d.add(p + 0.3, p + 4.5, p + 0.2, p + 4.3)                            # bar i-1: the displacement
    d.add(p + 4.3, p + 5.8, p + 3.5, p + 5.5)                            # bar i: low p + 3.5 -> gap p + 0.5 .. p + 3.5 = 3.0 = 1.4 ADR
    d.to(p + 7.0, 3)
    if early_touch:
        d.add(d.px, d.px + 0.1, p + 3.2, p + 4.5)                         # an earlier dip into the gap uses it up
        d.to(p + 7.0, 2)
    d.add(p + 6.0, p + 6.2, p + 3.0, p + 4.0)                            # t: dips into the gap, closes above its bottom
    return d, p


def test_fvg_fires_on_the_first_return_into_the_gap():
    d, p = fvg_drawing()
    H = d.hist()
    r = S.fvg_at(H, H.n - 1)
    assert r['fired'] is True and r['gapAdr'] >= 0.3 and r['gapBottom'] == pytest.approx(p + 0.5, abs=0.01) and r['gapTop'] == pytest.approx(p + 3.5, abs=0.01)
    assert r['zone_touch_count'] == 1 and r['fresh_first_touch'] is True and r['depleted_support'] is False
    assert 0 < r['fillDepthPct'] < 100
    d2, _ = fvg_drawing(early_touch=True)
    H2 = d2.hist()
    assert S.fvg_at(H2, H2.n - 1)['fired'] is False
    n, f = S.fvg_fill_stats(H2, H2.n - 1, look=250, within=3)
    assert n >= 1 and f >= 1                                                                                 # the fill rate is a statistic of the stock's own gaps


def break_retest_drawing(second_dip=False, o_off=0.4, c_off=5.0):
    d = Draw().quiet(40).to(88, 40)
    for k in range(8): d.add(d.px, d.px + 0.6, d.px - 0.6, d.px + 0.05 * (k % 2))
    e = d.hist().ema(50)[-1]
    o, c = e + o_off, e + c_off
    d.add(o, c + 0.2, o - 0.2, c, v=320000.0, dqf=0.65)                  # the displacement bar: body fully above the EMA50, delivery z huge
    d.add(97.2, 97.9, 97.0, 97.5, v=90000.0)
    for c in (96.2, 95.0, 94.2):
        if second_dip and c == 95.0:
            d.add(d.px, d.px + 0.1, 92.4, 94.0, v=45000.0)               # an early dip to the EMA50 uses up the first retest
        else:
            d.add(d.px, d.px + 0.1, c - 0.3, c, v=45000.0)
    d.add(93.5, 94.1, 92.9, 93.9, v=100000.0)                            # t: the retest FROM ABOVE, closes above, DCR 0.83
    return d


def test_ema50_break_and_retest_three_steps_first_touch_only():
    H = break_retest_drawing().hist()
    t = H.n - 1
    r = S.ema50_break_retest_at(H, t)
    assert r['fired'] is True and 2 <= r['sessionsSinceBreak'] <= 8 and r['breakDvz'] >= 1.0 and r['breakBodyAboveEma'] >= 0.75
    assert r['pullbackVdu'] <= 0.65 and r['dcr'] >= 0.6 and r['touchCount'] == 1 and r['retestDistAdr'] <= 0.4 and r['stop'] < r['levels']['ema50']
    assert r['zone_touch_count'] == 1 and r['fresh_first_touch'] is True and r['depleted_support'] is False
    H2 = break_retest_drawing(second_dip=True).hist()
    assert S.ema50_break_retest_at(H2, H2.n - 1, ver='v1')['fired'] is False                                # v1 (0.4 ADR touch): the dip is a second visit
    assert S.ema50_break_retest_at(H2, H2.n - 1, ver='v2')['fired'] is True                                 # v2 (0.6 ADR touch): same run of touches = one visit


def test_zone_touch_count_min_gap_separation():
    """Verify distinct visits are separated by >= 3 bars (z97PnFIPoFg First-Touch Law)."""
    # 1 continuous touch run (2 bars) = 1 visit
    assert S.count_zone_touches([True, True]) == 1
    # with min_gap=1, separated by 1 non-touch bar = 2 distinct visits
    assert S.count_zone_touches([True, False, True], min_gap=1) == 2
    # with min_gap=3, separated by only 2 non-touch bars (< 3) = 1 visit
    assert S.count_zone_touches([True, False, False, True], min_gap=3) == 1
    # 2 touches separated by 3 non-touch bars (>= 3) = 2 distinct visits
    assert S.count_zone_touches([True, False, False, False, True], min_gap=3) == 2
    # 3 touches separated by >= 3 bars each = 3 distinct visits (depleted support)
    assert S.count_zone_touches([True, False, False, False, True, False, False, False, True], min_gap=3) == 3


def test_ema50_overhead_ceiling_after_a_washout_and_the_extension_veto():
    d = Draw().quiet(60).to(88, 30)                                       # a steady fall: every close under the falling EMA50, 30 straight down closes
    H = d.hist()
    t = H.n - 1
    r = S.ema50_overhead_ceiling_at(H, t)
    assert r['ceiling'] is True and r['extended'] is False and r['washout'] is True and r['ceilingLevel'] > H.c[t] and 0.5 <= r['ceilingDistanceAdr'] <= 8.0
    v = S.detect_all(H, t)
    assert v['ema50_overhead_ceiling']['fired'] is True and v['ema50_extension_veto']['fired'] is False
    up = Draw().quiet(60).ramp(30, 1.5)                                   # a vertical run: far above the EMA50
    Hu = up.hist()
    ru = S.ema50_overhead_ceiling_at(Hu, Hu.n - 1)
    assert ru['extended'] is True and ru['extensionAdr'] > 3.5 and ru['ceiling'] is False
    assert S.detect_all(Hu, Hu.n - 1)['ema50_extension_veto']['fired'] is True


def test_volume_profile_is_an_estimate_with_poc_value_area_and_the_acceptance_signal():
    d = Draw()
    for k in range(66):                                                   # 66 identical sessions: range 99-101, VWAP 100 -> the estimate must peak at 100
        d.add(100.0, 101.0, 99.0, 100.0 + 0.1 * (k % 3 - 1), v=100000.0, avg=100.0)
    d.add(100.0, 103.6, 100.0, 103.4, v=150000.0, avg=102.0)             # t: closes above the value area
    H = d.hist()
    r = S.volume_profile_at(H, H.n - 1)
    assert r['estimated'] is True and 'ESTIMATED' in r['note']
    assert abs(r['poc'] - 100.0) <= 0.5 and r['val'] < r['poc'] < r['vah'] and 99.0 <= r['val'] and r['vah'] <= 101.0
    assert r['acceptedAboveVah'] is True and r['fired'] is True and r['closesInsideValueArea15'] >= 10
    d2 = Draw()
    for k in range(66): d2.add(100.0, 101.0, 99.0, 100.0 + 0.1 * (k % 3 - 1), v=100000.0, avg=100.0)
    d2.add(100.0, 100.8, 99.6, 100.4, v=100000.0, avg=100.0)             # inside the value area: no signal
    H2 = d2.hist()
    assert S.volume_profile_at(H2, H2.n - 1)['fired'] is False
    assert S.volume_profile_at(Draw().quiet(30).hist(), 29) is None                                          # too little history -> None, never invented



# ================================================================= micro-burst tells
def t1_drawing(c_over=2.7, auction=False, last=None):
    d = Draw().quiet(70)
    p = d.px
    d.add(p, p + 4.5, p - 0.2, p + 4.2, v=300000.0, dqf=0.70, avg=p + 4.2 - c_over, auction=auction, last=last)
    return d


def test_t1_late_lift_deliv_close_over_vwap_on_delivery_and_a_high_close():
    H = t1_drawing().hist()
    r = S.t1_late_lift_deliv_at(H, H.n - 1)
    assert r['fired'] is True and r['lsAdr'] >= 1.0 and r['deliveryZ'] >= 1.0 and r['dcr'] >= 0.7 and r['lsZ'] is not None
    assert 'not proof' in r['label']
    weak = t1_drawing(c_over=0.5).hist()
    assert S.t1_late_lift_deliv_at(weak, weak.n - 1)['fired'] is False


def t1b_drawing(last, auction=False):
    d = Draw().quiet(70)
    d.add(100.0, 101.3, 99.9, 100.8, v=150000.0, avg=100.0, last=last, auction=auction)
    return d


def test_t1b_nav_fix_post_rms_sweep_needs_close_over_vwap_and_last_over_close():
    H = t1b_drawing(last=101.2).hist()
    r = S.t1b_nav_fix_post_rms_sweep_at(H, H.n - 1)
    assert r['fired'] is True and r['navWindowLiftAdr'] >= 0.35 and r['postSweepAdr'] >= 0.15
    H2 = t1b_drawing(last=100.9).hist()
    r2 = S.t1b_nav_fix_post_rms_sweep_at(H2, H2.n - 1)
    assert r2['fired'] is False and r2['postSweepAdr'] < 0.15
    H3 = t1b_drawing(last=None).hist()
    assert S.t1b_nav_fix_post_rms_sweep_at(H3, H3.n - 1) is None                                            # no LAST_PRICE: unknown, not False


def t2_drawing(below_vwap=False, auction=False):
    d = Draw().quiet(70)
    d.to(d.px - 3.0, 3)
    q = d.px
    d.add(q + 0.3, q + 0.6, q - 1.8, q - 0.4, v=300000.0, dqf=0.70, trades=300.0, avg=(q - 0.1) if below_vwap else (q - 0.9), auction=auction)
    return d


def test_t2_washout_absorb_a_down_day_closing_above_vwap_on_big_delivery_and_tickets():
    H = t2_drawing().hist()
    r = S.t2_washout_absorb_at(H, H.n - 1)
    assert r['fired'] is True and r['deliveryZ'] >= 1.5 and r['ticketZ'] >= 1.2 and r['consecDown'] >= 3 and r['returnAdr'] < 0 and r['vwapLegChecked'] is True
    H2 = t2_drawing(below_vwap=True).hist()
    assert S.t2_washout_absorb_at(H2, H2.n - 1)['fired'] is False                                           # closed under the VWAP: not absorbed


def t3_drawing(auction=False, trades=300.0):
    d = Draw().quiet(70, rng=2.0)
    p = d.px
    d.add(p, p + 0.6, p - 0.5, p + 0.1)
    d.add(p + 0.1, p + 0.5, p - 0.4, p)
    d.add(p, p + 0.3, p - 0.2, p + 0.1, v=250000.0, dqf=0.70, trades=trades, auction=auction)
    return d


def test_t3_coil_tickets_narrow_day_big_tickets_heavy_delivery():
    H = t3_drawing().hist()
    r = S.t3_coil_tickets_at(H, H.n - 1)
    assert r['fired'] is True and r['nr7'] is True and r['coil3Adr'] <= 1.1 and r['ticketZ'] >= 1.5 and r['deliveryZ'] >= 1.5 and abs(r['returnAdr']) < 0.5
    d = Draw().quiet(70, rng=2.0)
    p = d.px
    for _ in range(3): d.add(p, p + 0.6, p - 0.5, p + 0.1)
    d.rows[-1].update(v=100000.0)                                                                           # ordinary participation: no tell
    H2 = d.hist()
    assert S.t3_coil_tickets_at(H2, H2.n - 1)['fired'] is False


def test_t3_kyle_inverse_high_delivery_with_almost_no_price_impact_on_a_rising_ema():
    d = Draw().quiet(10).ramp(70, 0.1, rng=0.1)
    p = d.px
    d.add(p, p + 0.4, p - 0.2, p + 0.15, v=300000.0, dqf=0.70, trades=300.0)
    H = d.hist()
    r = S.t3_kyle_inverse_at(H, H.n - 1)
    assert r['fired'] is True and r['rangeAdr'] <= 0.45 and r['risingEma'] in (21, 50) and r['kyleInverse'] > 0
    flat = Draw().quiet(80)
    p = flat.px
    flat.add(p, p + 0.4, p - 0.2, p - 0.1, v=300000.0, dqf=0.70, trades=300.0)
    Hf = flat.hist()
    assert S.t3_kyle_inverse_at(Hf, Hf.n - 1)['fired'] is False                                             # close under a flat EMA: not "at a rising MA"


def deals_for(H_n, **kw):
    date = S.default_dates(H_n)[-1]
    base = dict(date=date, client_class='MF', side='BUY', value_cr=12.0, price=100.5, quantity=2.4e6, round_trip=False, kind='BULK')
    base.update(kw)
    return [base]


def t4_drawing():
    d = Draw().quiet(70)
    p = d.px
    d.add(p, p + 1.5, p - 0.1, p + 1.3)
    return d


def test_t4_deal_day_net_institutional_buy_close_at_or_above_the_deal_vwap():
    d = t4_drawing()
    n = len(d.rows)
    px = d.rows[-1]['o']
    H = d.hist(deals=deals_for(n, price=px + 0.5))
    r = S.t4_deal_day_at(H, n - 1)
    assert r['fired'] is True and r['netBuyCr'] == 12.0 and r['byClass'] == {'MF': 12.0} and r['netOverMdvt'] > 5 and r['dcr'] >= 0.6 and 'disclosed' in r['label']
    assert S.t4_deal_day_at(d.hist(deals=deals_for(n, price=px + 5.0)), n - 1)['fired'] is False             # bought above the close: supply not cleared
    assert S.t4_deal_day_at(d.hist(deals=deals_for(n, price=px + 0.5, round_trip=True)), n - 1)['fired'] is False
    assert S.t4_deal_day_at(d.hist(deals=deals_for(n, price=px + 0.5, client_class='BROKER_PROP')), n - 1)['fired'] is False
    assert S.t4_deal_day_at(d.hist(deals=deals_for(n, price=px + 0.5, side='SELL')), n - 1)['fired'] is False
    assert S.t4_deal_day_at(d.hist(deals=None), n - 1) is None                                              # feed absent: unknown, not False


def t5_drawing(oi_t=-9.0, basis_t=0.05, prior_heavy=True, ret=0.025):
    d = Draw().quiet(75)
    n = len(d.rows)
    r = random.Random(3)
    d.oi = [r.uniform(-1.0, 1.0) for _ in range(n)]
    d.basis = [0.4 + r.uniform(-0.02, 0.02) for _ in range(n)]
    if prior_heavy:
        for k in range(n - 5, n): d.rows[k].update(v=250000.0, dq=250000.0 * 0.7)
    p = d.px
    d.add(p, p * (1 + ret) + 0.1, p - 0.05, p * (1 + ret), v=250000.0, dqf=0.70, oi=oi_t, basis=basis_t)
    return d


def test_t5_short_cover_up_a_full_adr_with_open_interest_falling_and_the_basis_compressed():
    d = t5_drawing()
    H = d.hist()
    r = S.t5_short_cover_at(H, H.n - 1)
    assert r['fired'] is True and r['returnAdr'] >= 1.0 and r['futOiChangeZ'] <= -1.5 and r['basisPct'] <= 0.15 and r['priorCashDvzMean'] >= 1.0 and r['banKnown'] is False
    Hb = d.hist()
    Hb.banned = [False] * (Hb.n - 1) + [True]
    assert S.t5_short_cover_at(Hb, Hb.n - 1)['fired'] is False                                                # in the ban list: excluded
    for kw in (dict(oi_t=+9.0), dict(basis_t=0.5), dict(prior_heavy=False), dict(ret=0.005)):
        H2 = t5_drawing(**kw).hist()
        assert S.t5_short_cover_at(H2, H2.n - 1)['fired'] is False, kw
    assert S.t5_short_cover_at(Draw().quiet(80).hist(), 79) is None                                          # not an F&O stock: None, never False


def test_t5a_short_build_oi_up_basis_compressing_delivery_up():
    H = t5_drawing(oi_t=+9.0, basis_t=0.05, ret=0.004).hist()
    r = S.t5a_short_build_at(H, H.n - 1)
    assert r['fired'] is True and r['futOiChangeZ'] >= 1.5 and r['basisZ'] <= -0.5 and r['deliveryZ'] >= 1.0
    H2 = t5_drawing(oi_t=-9.0, basis_t=0.05, ret=0.004).hist()
    assert S.t5a_short_build_at(H2, H2.n - 1)['fired'] is False


# ================================================================= RB_AUCTION_FIX: F&O after the switch
def test_auction_close_rows_make_every_close_vs_vwap_tell_none_not_zero():
    H = t1_drawing(auction=True).hist(fno=True)
    assert H.is_auction(H.n - 1) is True
    assert S.t1_late_lift_deliv_at(H, H.n - 1) is None
    Hb = t1b_drawing(last=101.2, auction=True).hist(fno=True)
    assert S.t1b_nav_fix_post_rms_sweep_at(Hb, Hb.n - 1) is None
    Hc = t3_drawing(auction=True).hist(fno=True)
    assert S.t3_coil_tickets_at(Hc, Hc.n - 1) is None
    d = Draw().quiet(10).ramp(70, 0.1, rng=0.1)
    p = d.px
    d.add(p, p + 0.4, p - 0.2, p + 0.15, v=300000.0, dqf=0.70, trades=300.0, auction=True)
    Hk = d.hist(fno=True)
    assert S.t3_kyle_inverse_at(Hk, Hk.n - 1) is None
    out = S.detect_all(H, H.n - 1)
    assert out['t1_late_lift_deliv'] is None and out['t3_kyle_inverse'] is None and out['t3_coil_tickets'] is None and out['t1b_nav_fix_post_rms_sweep'] is None


def test_the_same_bars_before_the_switch_still_fire_so_the_none_comes_from_the_auction_flag_only():
    H = t1_drawing(auction=False).hist(fno=True)                                                             # fno list present but False on the bar
    assert S.t1_late_lift_deliv_at(H, H.n - 1)['fired'] is True
    Hb = t1b_drawing(last=101.2, auction=False).hist(fno=True)
    assert S.t1b_nav_fix_post_rms_sweep_at(Hb, Hb.n - 1)['fired'] is True


def test_t2_on_an_auction_row_omits_the_vwap_leg_and_says_so():
    H = t2_drawing(below_vwap=True, auction=True).hist(fno=True)
    r = S.t2_washout_absorb_at(H, H.n - 1)
    assert r['vwapLegChecked'] is False and r['fired'] is True and r['closeVsVwapAdr'] is None                # without the leg a below-VWAP close no longer blocks it - flagged, never silent


def test_auction_flag_comes_from_auction_py_for_an_f_and_o_symbol_on_or_after_3_aug_2026(monkeypatch):
    import auction
    monkeypatch.setattr(auction, '_FNO', frozenset({'SYN'}))
    d = Draw().quiet(12)
    dates = [f'2026-07-{20 + k:02d}' for k in range(8)] + ['2026-07-30', '2026-07-31', '2026-08-03', '2026-08-04']
    H = SHist([r['o'] for r in d.rows[:12]], [r['h'] for r in d.rows[:12]], [r['l'] for r in d.rows[:12]], [r['c'] for r in d.rows[:12]], [r['v'] for r in d.rows[:12]],
              [None] * 12, adr=lambda j: 2.0, turn=[1.0] * 12, avg=[r['avg'] for r in d.rows[:12]], dq=[r['dq'] for r in d.rows[:12]], trades=[1000.0] * 12,
              prev=[100.0] * 12, sym='SYN', dates=dates)
    assert H.is_auction(9) is False and H.is_auction(10) is True and H.is_auction(11) is True


# ================================================================= defs, registry, units
def test_every_detector_has_a_definition_a_family_and_a_registry_entry():
    import registry as RG
    ids = {f['id'] for f in RG.W3_STRUCTURE_FEATURES}
    assert len(S.DETECTOR_NAMES) == len(set(S.DETECTOR_NAMES)) >= 25
    for name, fam, fn, test, text in S.DETECTORS:
        assert fam in ('classic', 'smc', 'micro') and text and 'UNTESTED' not in text.upper().replace('UNTESTED: NOT A VALIDATED EDGE.', '')
        assert f'struct_{name}' in ids, name
    assert all(f['status'] == 'UNTESTED' for f in RG.W3_STRUCTURE_FEATURES)
    assert 'stretch_ema10_adr' in {f['id'] for f in RG.W3_STRUCTURE_FEATURES}


def test_stretch_ema10_adr_is_the_adr_unit_distance_from_the_ten_day_ema():
    import features as FT
    d = Draw().quiet(60)
    p = d.px
    d.add(p, p + 0.2, p - 6.0, p - 5.8, v=100000.0)                                                         # a washout bar 5.8 under the EMA10
    H = d.hist()
    x = FT.stretch_ema10_adr(H, H.n - 1)
    ema10 = H.ema(10)[-2] + (H.c[-1] - H.ema(10)[-2]) * 2 / 11
    assert x == pytest.approx((H.c[-1] - ema10) / (2.0 / 100 * H.c[-1]), abs=1e-6) and x < -1.5
    assert FT.stock_features(H, H.n - 1)['stretchEma10Adr'] == pytest.approx(x, abs=1e-4)
    assert FT.stretch_ema10_adr(Draw().quiet(10).hist(), 9) is None                                         # fewer than 20 valid closes -> None


# ================================================================= no look-ahead
def long_series(seed=11):
    """One long series chaining a flag, a breakout + confirmation, a zig-zag with BOS / OB, a trend pullback, a gap and the micro bars, with feed series."""
    d = flag_drawing()
    d.quiet(25)
    p = d.px
    d.zig(p + 10, p + 4, p + 16, p + 8, n=6).to(p + 18, 5)
    d.ramp(8, 2.6, v=140000.0)
    top = d.px
    for k in range(22): d.add(d.px, top + 0.3, d.px - 0.4, top - 1.2 + 1.2 * math.sin(k / 3.0), v=70000.0)
    lvl = max(r['h'] for r in d.rows[-20:])
    d.add(d.px, lvl + 3.6, d.px - 0.3, lvl + 3.3, v=320000.0, dqf=0.6)
    d.add(lvl + 4.5, lvl + 7.0, lvl + 3.6, lvl + 6.8, v=100000.0)
    d.quiet(30)
    q = d.px
    d.add(q, q + 4.5, q - 0.2, q + 4.2, v=300000.0, dqf=0.70, avg=q + 1.5, last=q + 4.6)
    d.to(q - 4.0, 8)
    d.add(d.px + 0.3, d.px + 0.6, d.px - 1.8, d.px - 0.4, v=300000.0, dqf=0.70, trades=300.0, avg=d.px - 0.9)
    d.quiet(20)
    d.ramp(60, 0.5)
    for c in (d.px - 2, d.px - 4, d.px - 6, d.px - 7.5, d.px - 8.5): d.add(d.px, d.px + 0.05, c - 0.3, c, v=50000.0)
    d.add(d.px - 0.3, d.px + 0.4, d.px - 1.5, d.px + 0.1, v=120000.0)
    n = len(d.rows)
    r = random.Random(seed)
    d.oi = [r.uniform(-1.5, 1.5) if k % 3 else None for k in range(n)]
    d.basis = [0.3 + r.uniform(-0.2, 0.2) for _ in range(n)]
    d.last = [d.rows[k]['c'] + r.uniform(-0.3, 0.6) for k in range(n)]
    return d


def adr_from_bars(d):
    """A real ADR callable: mean(H-L) of the 20 PRIOR bars as a percent of that bar's close (it reads bars <= j only)."""
    def adr(j):
        if j < 21: return None
        rg = [d.rows[k]['h'] - d.rows[k]['l'] for k in range(j - 20, j)]
        return sum(rg) / len(rg) / d.rows[j]['c'] * 100.0
    return adr


def scrambled(d, t, seed):
    """A copy of the drawing whose bars AFTER t are replaced by wild junk (prices x0.3..3, volumes x0.1..20, new feed values)."""
    r = random.Random(seed)
    c = Draw()
    c.rows = [dict(x) for x in d.rows]
    c.auction, c.last, c.oi, c.basis = list(d.auction), list(d.last), list(d.oi), list(d.basis)
    for k in range(t + 1, len(c.rows)):
        f = r.uniform(0.3, 3.0)
        o = c.rows[k]['o'] * f
        hi, lo = o * r.uniform(1.0, 1.4), o * r.uniform(0.6, 1.0)
        cl = r.uniform(lo, hi)
        v = c.rows[k]['v'] * r.uniform(0.1, 20.0)
        c.rows[k] = dict(o=o, h=hi, l=lo, c=cl, v=v, dq=v * r.uniform(0.1, 0.9), trades=r.uniform(50, 5000), avg=r.uniform(lo, hi))
        c.last[k], c.oi[k], c.basis[k] = r.uniform(lo, hi), r.uniform(-30, 30), r.uniform(-1, 3)
    return c


def test_no_look_ahead_every_detector_is_unchanged_by_appending_or_scrambling_the_future():
    d = long_series()
    n = len(d.rows)
    dates = S.default_dates(n)
    adr = adr_from_bars(d)
    deals = [dict(date=dates[k], client_class='MF', side='BUY', value_cr=9.0, price=d.rows[k]['c'] - 0.2, quantity=1e6, round_trip=False, kind='BULK') for k in range(100, n, 7)]
    full = d.hist(adr=adr, deals=deals, dates=dates)
    rnd = random.Random(5)
    cuts = sorted(set(rnd.sample(range(90, n), 40) + [n - 1, n - 2, 140, 141]))
    seen = set()
    for t in range(90, n):                                        # a pass over every session finds where the detectors fire (so the test is not vacuous)
        for name, res in S.detect_all(full, t).items():
            if res and res.get('fired'): seen.add(name)
    assert not full._cache.get('errors'), full._cache.get('errors')
    for t in cuts:
        want = repr(S.detect_all(full, t))
        trunc = d.hist(adr=adr, n=t + 1, deals=deals, dates=dates)
        assert repr(S.detect_all(trunc, t)) == want, f'appending future bars changed the answer at t={t}'
        junk = scrambled(d, t, seed=t).hist(adr=adr_from_bars(d), deals=deals, dates=dates)
        assert repr(S.detect_all(junk, t)) == want, f'scrambling future bars changed the answer at t={t}'
    assert {'flag', 'bos', 'fvg', 'order_block', 'breakout_confirmed', 'volume_profile', 't1_late_lift_deliv', 'inside_cluster'} <= seen, seen        # the chained series is not vacuous


# ================================================================= wiring: stamps, refresh_all, decisions, registry
def test_structure_json_is_a_registered_stamped_output_but_not_in_the_hard_gate():
    import stamps as ST
    assert ST.OUTPUTS['structure.json'] == ('web/tools/structure.py', ['prices']) and 'structure.json' not in ST.FILES


def test_structure_step_follows_the_w2_wire_steps_and_precedes_the_decision_record_and_is_non_fatal(monkeypatch):
    import ast
    import datetime as dt
    from pathlib import Path
    import refresh_all as R
    tree = ast.parse(Path(R.__file__).read_text(encoding='utf-8'))
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    calls = lambda name: [n for n in ast.walk(main) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == name]
    runs = lambda label: [n for n in calls('run') if n.args and isinstance(n.args[0], ast.Constant) and n.args[0].value == label]
    hook = calls('structure_step')
    assert len(hook) == 1 and hook[0].lineno < calls('w2_wire')[0].lineno < calls('decisions_step')[0].lineno and hook[0].lineno < runs('build_setups')[0].lineno
    # The nightly order is deliberately structure -> market_state -> kalman -> w2_wire: structure needs rs_quality (W4c), not presence.
    assert R.FEATURES_STEP[0] == 'features' and R.W2_WIRE_STEPS[0][0] == 'archetypes'                          # features runs before the W4c block; archetypes starts w2_wire
    calls_, stamped, logs = [], [], []
    monkeypatch.setattr(R, 'run', lambda label, args, cwd=None, env=None: calls_.append((label, args)))
    monkeypatch.setattr(R.stamps, 'stamp_output', lambda data, f, E, run_id, **k: stamped.append(f) or {'as_of': E.isoformat()})
    monkeypatch.setattr(R, 'log', lambda msg: logs.append(msg))
    R.structure_step(dt.date(2026, 10, 26), {}, 'run-1')
    assert calls_[0][0] == 'structure' and Path(calls_[0][1][1]).name == 'structure.py' and calls_[0][1][-2:] == ['--session', '2026-10-26'] and stamped == ['structure.json']

    def boom(*a, **k): raise RuntimeError('structure failed (exit 1)')
    monkeypatch.setattr(R, 'run', boom)
    stamped.clear()
    R.structure_step(dt.date(2026, 10, 26), {}, 'run-1')
    assert stamped == [] and any('structure not rebuilt' in m for m in logs)


def test_registry_holds_every_w3_detector_as_untested_and_can_act_refuses_them(tmp_path):
    import registry as RG
    p = tmp_path / 'feature_registry.json'
    p.write_text(json.dumps(dict(schema='x', features=[])), encoding='utf-8')
    added = RG.register(RG.W3_STRUCTURE_FEATURES, str(p))
    assert len(added) == len(RG.W3_STRUCTURE_FEATURES) >= 30 and RG.register(RG.W3_STRUCTURE_FEATURES, str(p)) == []        # idempotent
    for fid in added:
        assert RG.status(fid, str(p)) == 'UNTESTED' and RG.can_act(fid, str(p)) is False
    on_disk = RG.load()
    assert all(f['id'] in on_disk for f in RG.W3_STRUCTURE_FEATURES), 'run: python web/tools/registry.py --sync-w3'


def _structure_doc(session, stocks):
    return dict(schema=1, session=session, stocks=stocks)


def test_decisions_gain_evidence_refs_from_structure_json_and_nothing_else_changes(tmp_path):
    import decisions as D
    import test_decisions as TD
    plain = TD.make(tmp_path)
    doc = _structure_doc(TD.S2, {'AAA': dict(fired={'flag': dict(trigger=123.4, stop=120.1), 'fvg': dict(gapTop=119.0)},
                                             flow={'promoter_conviction': dict(label='disclosed: SEBI PIT + SAST'), 'short_covering': dict(label='inferred: futures')}),
                                 'ZZZNOTHERE': dict(fired={'bos': dict(level=5.0)})})
    withs = TD.make(tmp_path, ins=TD.inputs(structure=doc))
    a, b = TD.row(plain, 'AAA', 'PRESENCE'), TD.row(withs, 'AAA', 'PRESENCE')
    new = [e for e in b['evidence'] if str(e['ref']).startswith('structure.json#')]
    assert [e['ref'] for e in new] == ['structure.json#AAA', 'structure.json#AAA:flow:promoter_conviction', 'structure.json#AAA:flow:short_covering']
    assert new[0]['kind'] == 'inferred' and 'flag (trigger 123.4, stop 120.1)' in new[0]['text'] and 'fvg (gapTop 119.0)' in new[0]['text'] and 'UNTESTED' in new[0]['text']
    assert [e['kind'] for e in new[1:]] == ['disclosed', 'inferred']
    strip = lambda r: {k: v for k, v in r.items() if k != 'evidence'}
    assert strip(a) == strip(b) and b['evidence'][:len(a['evidence'])] == a['evidence']                       # lifecycle, maturity, sizing, flags: untouched
    assert withs['run_status'] == plain['run_status'] and withs['counts'] == plain['counts'] and D.validate_doc(withs) == []
    assert 'ZZZNOTHERE' not in withs['bySubject']                                                              # structure never adds a row
    other = TD.make(tmp_path, ins=TD.inputs(structure=_structure_doc('2026-10-23', {'AAA': dict(fired={'flag': {}})})))
    assert TD.row(other, 'AAA', 'PRESENCE')['evidence'] == a['evidence']                                       # another session's file adds nothing
    for junk in (None, [], dict(session=TD.S2), dict(session=TD.S2, stocks=[1, 2]), _structure_doc(TD.S2, {'AAA': 'x'})):
        assert TD.row(TD.make(tmp_path, ins=TD.inputs(structure=junk)), 'AAA', 'PRESENCE')['evidence'] == a['evidence']


# ================================================================= replay of the 26-Oct-2026 misses (real bhavcopy store; skipped when it is absent)
REPLAY_SESSION = '2026-10-26'
REPLAY_NAMES = ('ACUTAAS', 'HILINFRA', 'ONESOURCE')


@pytest.fixture(scope='module')
def replay_2610():
    import bhav_store as B
    if REPLAY_SESSION not in {d for d, _ in B.sessions(upto=REPLAY_SESSION)[-5:]}:
        pytest.skip('bhavcopy store does not hold 2026-10-26')
    return S.replay(REPLAY_SESSION, REPLAY_NAMES)


def test_replay_2026_10_26_runs_every_detector_on_the_three_missed_names_without_error(replay_2610, capsys):
    assert set(replay_2610) == set(REPLAY_NAMES)
    lines = []
    for name in REPLAY_NAMES:
        res = replay_2610[name]
        assert res is not None and set(res) == set(S.DETECTOR_NAMES), name
        fired = sorted(k for k, v in res.items() if v and v.get('fired'))
        unknown = sorted(k for k, v in res.items() if v is None)
        lines.append(f'{name} @ {REPLAY_SESSION}: fired {fired or "none"}; not evaluable {unknown}')
    with capsys.disabled():
        print('\nREPLAY ' + '\nREPLAY '.join(lines))


def test_replay_reads_only_what_was_public_on_the_session(replay_2610):
    import flow as FL
    f = FL.load_feeds(REPLAY_SESSION, FL.session_end_ts(REPLAY_SESSION))
    assert max(r['date'] for r in f['deals']) <= REPLAY_SESSION and max(r['date'] for r in f['fo_oi']) <= REPLAY_SESSION
    assert max(r['date'] for r in f['deals_short']) < REPLAY_SESSION                                           # the short-sale file is T+1


# ---------------------------------------------------------------- EGE_W3 plan s.C: alias, MTF ladder, absent feeds
def test_liquidity_sweep_is_a_documented_alias_of_ur_not_a_separate_vote():
    assert 'liquidity_sweep' not in S.DETECTOR_NAMES                       # no vote of its own
    assert 'UR_PULLBACK' in S.ALIASES['liquidity_sweep'] and 'not a separate vote' in S.ALIASES['liquidity_sweep']


def test_mtf_ladder_weekly_and_daily_legs_fire_in_an_uptrend_and_the_intraday_legs_stay_none():
    up = Draw().quiet(120).ramp(40, 0.3)
    H = up.hist()
    r = S.mtf_ladder_at(H, H.n - 1)
    assert r is not None and r['fired'] is True
    assert r['legs']['weekly20']['above'] and r['legs']['weekly20']['rising'] and r['legs']['daily50']['above']
    assert r['legs']['m75'] is None and r['legs']['m15'] is None                              # no intraday bars: never counted as aligned
    assert 'not loaded' in r['intraday']
    dn = Draw().quiet(120).ramp(40, -0.3).hist()
    rd = S.mtf_ladder_at(dn, dn.n - 1)
    assert rd is not None and rd['fired'] is False
    assert S.mtf_ladder_at(Draw().quiet(40).hist(), 39) is None                              # short history: not computable, not False
    assert 'mtf_ladder' in S.DETECTOR_NAMES


def test_absent_feed_scores_are_none_with_a_reason_and_never_fire():
    import flow as FL
    assert FL.absent_reason({}, 'fpi_rotation').startswith('feed absent: nsdl_fpi.jsonl')
    assert FL.absent_reason({}, 'slb_squeeze').startswith('feed absent: slb.jsonl')
    assert FL.absent_reason({'nsdl_fpi_ok': True}, 'fpi_rotation') is None                   # feed on disk: no absence reason
    assert FL.absent_reason({}, 'fund_footprint') is None                                    # not a feed-backed score
    assert {'fpi_rotation', 'slb_squeeze'} <= set(FL.SCORE_NAMES) and set(FL.DEFS) >= set(FL.SCORE_NAMES)


# ================================================================= v2 recalibration (2026-11-01; design/DETECTOR_FIRE_RATES_2026-11-01.md)
# Each test shows one v2 threshold moving the answer: the v1 call refuses the drawing, the v2 call (the default) fires it or the reverse. Negatives are
# drawings a v2 gate still refuses.
def test_v2_is_the_default_and_detect_all_runs_it():
    assert S.DEFAULT_VERSION == 'v2'
    H = cup_drawing().hist()
    assert S.cup_handle_at(H, H.n - 1)['version'] == 'v2'
    assert S.detect_all(H, H.n - 1)['cup_handle']['version'] == 'v2'


def test_v2_cup_handle_u_shape_is_a_flag_not_a_filter():
    H = cup_drawing(n_down=36, n_up=8).hist()                             # the cup low sits in the last fifth of the cup: U-shape fails
    t = H.n - 1
    assert S.cup_handle_at(H, t, ver='v1')['fired'] is False             # v1 filters on the U-shape
    r = S.cup_handle_at(H, t, ver='v2')
    assert r['fired'] is True and r['flags'] == dict(uShape=False, rimRecovered80=True, handleHighLePeak=True)
    assert 30 <= r['cupSessions'] <= 150 and 12.0 <= r['cupDepthPct'] <= 35.0
    deep = cup_drawing(depth_to=60.0).hist()                              # a 40 % cup: the spec depth gate still refuses under v2
    assert S.cup_handle_at(deep, deep.n - 1, ver='v2')['fired'] is False


def test_v2_ma50_pullback_accepts_a_reclaim_up_to_one_adr_above_the_ema_and_refuses_beyond():
    near = uptrend_pullback(last=(140.0, 141.4, 139.6, 141.3)).hist()    # close about 0.8 ADR above the EMA50
    t = near.n - 1
    assert S.ma50_pullback_at(near, t, ver='v1')['fired'] is False       # v1 cap 0.5 ADR
    r = S.ma50_pullback_at(near, t, ver='v2')
    assert r['fired'] is True and 0.5 < r['distToEma50Adr'] <= 1.0 and r['vduOk'] is True and r['dcr'] >= 0.5
    far = uptrend_pullback(last=(144.0, 146.4, 143.8, 146.2)).hist()     # about 2.4 ADR above: refused under v2 too
    assert S.ma50_pullback_at(far, far.n - 1, ver='v2')['fired'] is False
    loud = uptrend_pullback(vol=400000.0, last=(140.0, 141.4, 139.6, 141.3)).hist()
    assert S.ma50_pullback_at(loud, loud.n - 1, ver='v2')['fired'] is False   # the volume-dry-up cap still binds


def break_retest_two_visits():
    """The break_retest_drawing prefix and displacement, then two separate visits to the EMA50 with an away bar between them (its low sits above the
    0.6 ADR touch band): the retest is the second visit, not the first touch."""
    d = Draw().quiet(40).to(88, 40)
    for k in range(8): d.add(d.px, d.px + 0.6, d.px - 0.6, d.px + 0.05 * (k % 2))
    e = d.hist().ema(50)[-1]
    o, c = e + 0.4, e + 5.0
    d.add(o, c + 0.2, o - 0.2, c, v=320000.0, dqf=0.65)
    d.add(97.2, 97.9, 97.0, 97.5, v=90000.0)
    d.add(97.5, 97.6, 95.9, 96.2, v=45000.0)
    d.add(96.2, 96.3, 92.4, 94.0, v=45000.0)                              # visit 1
    d.add(94.0, 95.5, 94.5, 95.0, v=45000.0)                              # away
    d.add(95.0, 95.0, 93.9, 94.2, v=45000.0)                              # visit 2
    d.add(93.5, 94.1, 92.9, 93.9, v=100000.0)                             # t
    return d


def test_v2_break_retest_takes_a_displacement_with_half_its_body_above_the_ema_and_refuses_two_visits():
    half = break_retest_drawing(o_off=-1.4, c_off=1.6).hist()             # body straddles the EMA50: 0.53 of it above
    t = half.n - 1
    assert S.ema50_break_retest_at(half, t, ver='v1')['fired'] is False  # v1 needs 0.75
    r = S.ema50_break_retest_at(half, t, ver='v2')
    assert r['fired'] is True and r['status'] == 'FIRST_TOUCH' and 2 <= r['sessionsSinceBreak'] <= 8
    assert 0.5 <= r['breakBodyAboveEma'] < 0.75 and r['zone_touch_count'] == 1
    two = break_retest_two_visits().hist()
    assert S.ema50_break_retest_at(two, two.n - 1, ver='v2')['fired'] is False


def test_v2_t3_coil_ticket_z_between_1_2_and_1_5_fires_only_under_v2():
    H = t3_drawing(trades=2000.0).hist()                                  # ticket z about 1.27
    t = H.n - 1
    assert S.t3_coil_tickets_at(H, t, ver='v1')['fired'] is False        # v1 needs 1.5
    r = S.t3_coil_tickets_at(H, t, ver='v2')
    assert r['fired'] is True and 1.2 <= r['ticketZ'] < 1.5 and r['deliveryZ'] >= 1.5
    thin = t3_drawing(trades=2200.0).hist()                               # ticket z about 0.66: refused under v2
    assert S.t3_coil_tickets_at(thin, thin.n - 1, ver='v2')['fired'] is False
