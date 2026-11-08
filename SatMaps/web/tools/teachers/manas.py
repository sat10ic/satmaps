"""MANAS (Manas Arora): EOD setups from design/research/teachers/manas_rules.json.

Manual-derived: trend continuation (force, orderly consolidation, break), linear 50-MA pullback, bottom reversal after down days
(gated by the MA-177 reversal gate), inside-week Friday (weekly inside bars, MA-061). Doc-only (no manual numbers or definition):
quiet-base breakout and SVRO (settled-volume range breakout). Builder setups (MA_PULLBACK, HVC_RECLAIM, SQUEEZE, HTF, BASE_ON_BASE,
D2_CONTINUATION) are wrapped unchanged. Thresholds the manual leaves unspecified are PROVISIONAL and say so in params.
"""
import datetime as dt
from teachers.base import vtail, vslice, vindex, _special_of  # special-session volume mask

import numpy as np

from teachers.base import (DOC_ONLY, MarketCtx, PROVISIONAL, Setup, StockCtx, TagWrap, adr_pct, sma, vol_ratio, week_key, level_break)

TEACHER = 'MANAS'
UP = ('EXPANDING',)
DOWN = ('CHOPPY',)


class ManasTrendContinuation(Setup):
    teacher = TEACHER
    setup_id = 'MANAS_TREND_CONTINUATION'
    intended_states = UP
    mechanism = ('buyers who missed a force move are forced to chase: the advance is followed by an orderly, low-volume reset that '
                 'leaves the prior-high supply absorbed, and the break of that reset range releases the next leg')
    exit_policy = 'MANAS_MA20_TRAIL'
    horizon = 20
    breakout = True
    evidence = ('MA-027', 'MA-048', 'MA-066', 'MA-093', 'MA-095', 'MA-101')
    params = dict(FORCE_LOOK=40, FORCE_MIN_GAIN_PCT=25.0, CONS_LOOK=10, CONS_MAX_DEPTH_PCT=15.0, CONS_VOL_RATIO_MAX=0.9, BREAK_VOL_MIN=1.0)
    params_status = PROVISIONAL
    precedence = 'MA-027 says substantial advance, MA-048 says reduced volume: no number in the manual, all thresholds are ours'

    def detect(self, s: StockCtx, m: MarketCtx):
        P, C, F = self.params, self.params['CONS_LOOK'], self.params['FORCE_LOOK']
        if s.n < F + C + 25:
            return None
        h, l, c, v = s.h, s.l, s.c, s.v
        cons_h, cons_l = h[-C - 1:-1], l[-C - 1:-1]
        force_h = h[-C - F - 1:-C - 1].max()
        force_l = l[-C - F - 1:-C - 1].min()
        gain = (force_h / force_l - 1) * 100
        depth = (force_h - cons_l.min()) / force_h * 100
        vol_ok = vtail(s, s.n - 1, C) <= P['CONS_VOL_RATIO_MAX'] * vtail(s, s.n - C - 1, F)
        trig = cons_h.max()
        vr = vol_ratio(v, special=_special_of(s))
        if gain < P['FORCE_MIN_GAIN_PCT'] or depth > P['CONS_MAX_DEPTH_PCT'] or not vol_ok or vr is None:
            return None
        if not level_break(c, trig) or vr < P['BREAK_VOL_MIN']:
            return None
        return self.fire(trig, cons_l.min(), s, note=f"force +{gain:.1f}%, reset depth {depth:.1f}%, break volume {vr:.2f}x")


class ManasLinear50Pullback(Setup):
    teacher = TEACHER
    setup_id = 'MANAS_LINEAR_50_PULLBACK'
    intended_states = UP
    mechanism = ('a stock that almost never closes below its rising 50-session average is held by trend buyers; a brief test of the average '
                 'on the way down is where sellers run out, so the turn above the prior high is the forced-buyer trigger')
    exit_policy = 'MANAS_MA20_TRAIL'
    horizon = 20
    evidence = ('MA-052', 'PB-141', 'PB-265', 'MA-051')
    params = dict(MAX_CLOSES_BELOW_50=2, TEST_TOL_PCT=1.5, LOOK=50, SLOPE_LAG=5)
    params_status = PROVISIONAL
    precedence = 'MA-052 says barely or never below the 50MA; the count of 2 and the 1.5% test band are ours'

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        if s.n < P['LOOK'] + 10:
            return None
        c, h, l = s.c, s.h, s.l
        s50 = sma(c, 50)
        if np.isnan(s50[-1]) or np.isnan(s50[-P['SLOPE_LAG'] - 1]):
            return None
        below = np.count_nonzero(c[-P['LOOK'] - 1:-1] < s50[-P['LOOK'] - 1:-1])
        touched = l[-5:-1].min() <= s50[-1] * (1 + P['TEST_TOL_PCT'] / 100)
        rising = s50[-1] > s50[-P['SLOPE_LAG'] - 1]
        if below > P['MAX_CLOSES_BELOW_50'] or not touched or not rising:
            return None
        if not (c[-1] > h[-2] and c[-1] > s50[-1]):
            return None
        return self.fire(h[-1], l[-5:].min(), s, note=f"closes below 50MA in last {P['LOOK']}: {below}")


class ManasBottomReversal(Setup):
    teacher = TEACHER
    setup_id = 'MANAS_BOTTOM_REVERSAL'
    intended_states = DOWN
    mechanism = ('a stock that had a strong advance is sold down on fewer and fewer volume: the sellers are exhausted, shorts cover and '
                 'the first close above the prior high is where trapped holders stop selling')
    exit_policy = 'MANAS_EMERGENCY_SWING_STOP'
    horizon = 10
    evidence = ('MA-043', 'MA-053', 'MA-067', 'MA-177')
    params = dict(PRIOR_LOOK=120, PRIOR_STRONG_RATIO=1.4, DOWN_DAYS_MIN=3, DOWN_WINDOW=6)
    params_status = PROVISIONAL
    precedence = ('MA-043/053 say count unspecified and volume trend unspecified: the counts above are ours; MA-177 gate is applied as '
                  'strong-before, decline, decelerating volume, turn')

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        if s.n < P['PRIOR_LOOK'] + 10:
            return None
        c, h, l, o, v = s.c, s.h, s.l, s.o, s.v
        seg = c[-P['PRIOR_LOOK']:-10]
        if seg.max() / seg.min() < P['PRIOR_STRONG_RATIO']:
            return None
        win = range(s.n - P['DOWN_WINDOW'], s.n - 1)
        downs = [i for i in win if c[i] < c[i - 1]]
        if len(downs) < P['DOWN_DAYS_MIN']:
            return None
        last3, earlier = downs[-3:], downs[:-3][-3:]
        if not earlier or vindex(s, last3) >= vindex(s, earlier):
            return None
        if not (c[-1] > h[-2] and c[-1] > o[-1]):
            return None
        return self.fire(h[-1], l[-5:].min(), s, note=f"down days {len(downs)} in window; down-day volume falling")


class ManasInsideWeekFriday(Setup):
    teacher = TEACHER
    setup_id = 'MANAS_INSIDE_WEEK_FRIDAY'
    intended_states = UP
    mechanism = ('an inside week means the weekly range is contracting inside a mother week: the Friday close through the inside-week high is the '
                 'first weekly decision, and the mother-week low is the structural risk')
    exit_policy = 'MANAS_MA20_TRAIL'
    horizon = 15
    breakout = True
    evidence = ('MA-061', 'MA-048')
    params = dict(TREND_SMA=50, FRIDAY_WEEKDAY=4)
    params_status = PROVISIONAL
    precedence = 'MA-061 gives no numeric inside-bar rule: one inside week, Friday trigger and the SMA50 context are the doc / our choice'
    source = DOC_ONLY

    def detect(self, s: StockCtx, m: MarketCtx):
        if s.n < 60 or not s.dates:
            return None
        today = s.dates[-1]
        if dt.date.fromisoformat(today[:10]).weekday() != self.params['FRIDAY_WEEKDAY']:
            return None
        wk = week_key(today)
        cur = [i for i, d in enumerate(s.dates) if week_key(d) == wk and i < s.n - 1]
        prev_wk = None
        for i in range(s.n - 2, -1, -1):
            if week_key(s.dates[i]) != wk:
                prev_wk = week_key(s.dates[i])
                break
        if not cur or prev_wk is None:
            return None
        mother = [i for i, d in enumerate(s.dates) if week_key(d) == prev_wk]
        if not mother:
            return None
        mh, ml = s.h[mother].max(), s.l[mother].min()
        ih, il = s.h[cur].max(), s.l[cur].min()
        if not (ih <= mh and il >= ml):
            return None
        sm = sma(s.c, self.params['TREND_SMA'])[-1]
        if np.isnan(sm) or s.c[-1] <= sm or s.c[-1] <= ih:
            return None
        return self.fire(ih, il, s, note=f"inside week under mother high {mh:.2f} / low {ml:.2f}")


class ManasQuietBaseBreakout(Setup):
    teacher = TEACHER
    setup_id = 'MANAS_QUIET_BASE_BREAKOUT'
    intended_states = UP
    mechanism = ('after a prior advance the stock rests in a shallow base while its daily ranges shrink: the rest period has cleared weak holders, and '
                 'a close above the base high is buyers taking control of a supply-light range')
    exit_policy = 'MANAS_MA20_TRAIL'
    horizon = 20
    breakout = True
    evidence = ('MA-059', 'MA-049', 'MA-060')
    params = dict(BASE_LOOK=40, BASE_MAX_DEPTH_PCT=20.0, PRIOR_ADV_PCT=25.0, ADR_CONTRACTION=0.60, BREAK_VOL_MIN=1.2)
    params_status = PROVISIONAL
    precedence = 'MA-059 gives the rest period in words only: depth, prior advance, the 0.60 contraction (doc) and the volume floor are PROVISIONAL'
    source = DOC_ONLY

    def detect(self, s: StockCtx, m: MarketCtx):
        P, B = self.params, self.params['BASE_LOOK']
        if s.n < B + 70:
            return None
        h, l, c, v = s.h, s.l, s.c, s.v
        bh, bl = h[-B - 1:-1].max(), l[-B - 1:-1].min()
        depth = (bh - bl) / bh * 100
        adv = (c[-B - 1] / c[-B - 70:-B - 1].min() - 1) * 100
        r10 = np.mean((h[-11:-1] - l[-11:-1]) / c[-11:-1])
        r50 = np.mean((h[-51:-1] - l[-51:-1]) / c[-51:-1])
        vr = vol_ratio(v, special=_special_of(s))
        if depth > P['BASE_MAX_DEPTH_PCT'] or adv < P['PRIOR_ADV_PCT'] or r10 > P['ADR_CONTRACTION'] * r50 or vr is None:
            return None
        if not level_break(c, bh) or vr < P['BREAK_VOL_MIN']:
            return None
        return self.fire(bh, l[-10:-1].min(), s, note=f"base depth {depth:.1f}%, prior advance {adv:.1f}%, range ratio {r10 / r50:.2f}")


class ManasSVRO(Setup):
    teacher = TEACHER
    setup_id = 'MANAS_SVRO'
    intended_states = UP
    mechanism = ('a settled, low-volume range under resistance: the stock has stopped being sold and volume has gone quiet, so a close through the '
                 'range top on expanding volume is supply-free demand taking the level')
    exit_policy = 'MANAS_MA20_TRAIL'
    horizon = 15
    breakout = True
    evidence = ('MA-049', 'MA-048')
    params = dict(RES_LOOK=60, RANGE_LOOK=10, RANGE_MAX_ADR=1.5, SETTLE_VOL_RATIO=0.8, BREAK_VOL_MIN=1.5)
    params_status = PROVISIONAL
    precedence = ('manual has no SVRO (manual_hits 0 in manas_rules.json svro): the doc expands the acronym two ways and gives no entry, stop or '
                  'size rule. Integrated as doc-only; MA-049 and MA-048 are the nearest manual rules, not evidence for SVRO')
    source = DOC_ONLY

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        if s.n < P['RES_LOOK'] + 30:
            return None
        h, l, c, v = s.h, s.l, s.c, s.v
        res = h[-P['RES_LOOK'] - 1:-1].max()
        rng = (h[-P['RANGE_LOOK'] - 1:-1].max() - l[-P['RANGE_LOOK'] - 1:-1].min()) / c[-2]
        adr = adr_pct(h, l, 20, end=s.n - 1)
        settled = vtail(s, s.n - 1, 5) <= P['SETTLE_VOL_RATIO'] * vtail(s, s.n - 1, 25)
        vr = vol_ratio(v, special=_special_of(s))
        if adr is None or vr is None or rng * 100 > P['RANGE_MAX_ADR'] * adr or not settled:
            return None
        if not level_break(c, res) or vr < P['BREAK_VOL_MIN']:
            return None
        return self.fire(res, l[-P['RANGE_LOOK'] - 1:-1].min(), s, note=f"range {rng * 100:.1f}% vs ADR {adr:.1f}%, break volume {vr:.2f}x")


SETUPS = [
    ManasTrendContinuation(),
    ManasLinear50Pullback(),
    ManasBottomReversal(),
    ManasInsideWeekFriday(),
    ManasQuietBaseBreakout(),
    ManasSVRO(),
    # builder setups (build_setups.py tags), wrapped unchanged
    type('MaPullbackWrap', (TagWrap,), dict(teacher=TEACHER, setup_id='MANAS_MA_PULLBACK', tag='MA_PULLBACK', intended_states=UP,
                                              mechanism='a pullback to the rising 10/20-session line on drying volume: trend buyers re-enter where sellers are spent',
                                              exit_policy='MANAS_MA20_TRAIL', horizon=10, evidence=('MA-051', 'PB-141'), breakout=False))(),
    type('HvcReclaimWrap', (TagWrap,), dict(teacher=TEACHER, setup_id='MANAS_HVC_RECLAIM', tag='HVC_RECLAIM', intended_states=UP,
                                              mechanism="the high-volume day's level is reclaimed: the stock's largest demand bar still holds, so supply that came in there is absorbed",
                                              exit_policy='MANAS_MA20_TRAIL', horizon=10, evidence=('MA-010',), breakout=True,
                                              precedence='MA-010 is the high-volume discovery screen: the reclaim rule itself is the builder definition'))(),
    type('SqueezeWrap', (TagWrap,), dict(teacher=TEACHER, setup_id='MANAS_SQUEEZE', tag='SQUEEZE', intended_states=UP,
                                           mechanism='ranges shrink into a 10-session box: the breakout is taken from a tight, supply-light box with a close invalidation',
                                           exit_policy='MANAS_MA20_TRAIL', horizon=15, evidence=('MA-049', 'MA-050'), breakout=True))(),
    type('HtfWrap', (TagWrap,), dict(teacher=TEACHER, setup_id='MANAS_HTF', tag='HTF', intended_states=UP,
                                       mechanism='an extreme advance followed by a shallow flag: momentum buyers are forced to chase the flag high',
                                       exit_policy='MANAS_MA20_TRAIL', horizon=20, evidence=('MA-027',), breakout=True,
                                       precedence='MA-062 and MA-064 warn against buying after a 20%+ run; kept as a builder setup with that caveat in the note'))(),
    type('BaseOnBaseWrap', (TagWrap,), dict(teacher=TEACHER, setup_id='MANAS_BASE_ON_BASE', tag='BASE_ON_BASE', intended_states=UP,
                                              mechanism='a second base forms on top of the first: the rest period has cleared supply left by the first base',
                                              exit_policy='MANAS_MA20_TRAIL', horizon=20, evidence=('MA-059', 'MA-063'), breakout=True))(),
    type('D2ContinuationWrap', (TagWrap,), dict(teacher=TEACHER, setup_id='MANAS_D2_CONTINUATION', tag='D2_CONTINUATION', intended_states=UP,
                                                  mechanism='a narrow inside day after a move leaves a compact decision area; the break of it is the continuation',
                                                  exit_policy='MANAS_MA20_TRAIL', horizon=10, evidence=('MA-073', 'MA-048'), breakout=True))(),
]
