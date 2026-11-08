"""UMANG (Umang / StocksGeeks): EOD setups from design/research/teachers/umang_rules.json.

Manual-derived: EP gap with volume (UM-050/051/052, the manual's 2.5% meaningful gap), oversold undercut-and-reclaim with an engulfing
day (UM-060/093/094), delayed EP (wrapped archetype dEP). Doc-only, no manual definition (UM "recursions and spurts" are UNSPECIFIED
in the manual, see umang_rules.json recursion_spurt.status): Recursion and Spurt, integrated with PROVISIONAL definitions built on the
nearest manual constructs. The MBI-EM breadth gate (market.py) suppresses the swing setups when MBI is RED (UM-136).
Builder EP setups are wrapped. UNVERIFIED (surge, no news) is registered and disabled: the manual needs a catalyst (UM-050), so the
manual wins.
"""
import numpy as np
from teachers.base import vtail, vslice, vindex, _special_of  # special-session volume mask

from teachers.base import (ArchWrap, DOC_ONLY, MANUAL_PARAMS, MarketCtx, PROVISIONAL, Setup, StockCtx, TagWrap, adr_pct, dcr, ema, make, sma,
                           reaction_day_index, true_range, vol_ratio)

TEACHER = 'UMANG'
EXP = ('EXPANDING',)
CHOP = ('CHOPPY',)


class UmangEpGapVolume(Setup):
    teacher = TEACHER
    setup_id = 'UMANG_EP_GAP_VOLUME'
    intended_states = EXP
    mechanism = ('an event gap on heavy volume that closes near the high: the shorts and the early holders who did not expect the news are '
                 'forced to cover into the day-1 close, and the repricing carries institutional buyers for several sessions')
    exit_policy = 'UMANG_EMA20_CLOSE_TRAIL'
    horizon = 3
    breakout = True
    evidence = ('UM-050', 'UM-051', 'UM-052', 'UM-069')
    params = dict(GAP_MIN_PCT=2.5, RVOL_MIN=3.0, DCR_MIN=0.70)
    params_status = PROVISIONAL
    precedence = ('doc says gap >= 5% and RVOL >= 3x. Manual UM-052 gives roughly 2.5% as the meaningful-gap heuristic and no RVOL number, so the '
                  'manual 2.5% wins; RVOL 3x (doc) and DCR 0.70 (archetype constant) are PROVISIONAL. Event-day timing: UM-051 is the manual hook')

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        if s.n < 25 or s.filing is None:
            return None                      # no results filing in the window: no event, so no EP (UM-050)
        # NSE intraday-results rule: a filing 09:15-15:30 IST makes that session Day 0; after the close, the next session is Day 0.
        day0 = reaction_day_index(s.filing.get('date'), s.filing.get('timing'), s.dates)
        if day0 != s.n - 1:
            return None
        o, h, l, c, v = s.o, s.h, s.l, s.c, s.v
        gap = (o[-1] / c[-2] - 1) * 100
        rv = vol_ratio(v, special=_special_of(s))
        d = dcr(o, h, l, c)
        if gap < P['GAP_MIN_PCT'] or rv is None or rv < P['RVOL_MIN'] or d < P['DCR_MIN'] or c[-1] < o[-1]:
            return None
        return self.fire(h[-1], min(l[-1], o[-1]), s,
                         note=f"results {s.filing.get('ts')} ({s.filing.get('timing')}) -> Day 0; gap {gap:.1f}%, volume {rv:.1f}x, DCR {d:.2f}")


class UmangRecursion(Setup):
    teacher = TEACHER
    setup_id = 'UMANG_RECURSION'
    intended_states = EXP
    mechanism = ('after an impulse leg the stock pauses in one or two small candles nested inside the leg: the pause shows the expansion is being '
                 'digested without retracement, so a break of the pause high is the early entry with a short stop')
    exit_policy = 'UMANG_EMA20_CLOSE_TRAIL'
    horizon = 8
    breakout = True
    evidence = ('UM-038', 'UM-035', 'UM-041')
    params = dict(IMPULSE_LOOK=8, IMPULSE_MIN_ADR=3.0, PAUSE_BARS=2, PAUSE_RANGE_RATIO=0.6, RANGE_LOOK=10)
    params_status = PROVISIONAL
    precedence = ('manual has no definition of recursion (UNSPECIFIED, umang_rules.json recursion_spurt): definition here = a 2-bar pause nested in '
                  'an impulse, using the manual\'s crow-bar (UM-038) and mini-coil (UM-035) constructs as the nearest mapping. Doc-only.')
    source = DOC_ONLY

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        if m.mbi_state == 'RED' or s.n < 30:
            return None
        h, l, c = s.h, s.l, s.c
        k = P['PAUSE_BARS']
        adr = adr_pct(h, l, 20, end=s.n - k)
        if adr is None:
            return None
        imp_hi = h[-P['IMPULSE_LOOK'] - k:-k].max()
        imp_lo = l[-P['IMPULSE_LOOK'] - k:-k].min()
        if (imp_hi / imp_lo - 1) * 100 < P['IMPULSE_MIN_ADR'] * adr:
            return None
        pause_rng = np.mean(h[-k:] - l[-k:])
        base_rng = np.mean(h[-P['RANGE_LOOK'] - k:-k] - l[-P['RANGE_LOOK'] - k:-k])
        if base_rng <= 0 or pause_rng > P['PAUSE_RANGE_RATIO'] * base_rng:
            return None
        if h[-k:].max() > imp_hi or l[-k:].min() < imp_lo:
            return None
        if c[-1] < c[-k]:
            return None
        return self.fire(h[-k:].max(), l[-k:].min(), s, note=f"impulse {(imp_hi / imp_lo - 1) * 100:.1f}% vs ADR {adr:.1f}%")


class UmangSpurt(Setup):
    teacher = TEACHER
    setup_id = 'UMANG_SPURT'
    intended_states = EXP
    mechanism = ('a sudden velocity expansion off a moving-average confluence: price tags the 21-EMA or 50-SMA, and the first wide green bar that '
                 'clears the prior high is the speed burst that short sellers cannot match')
    exit_policy = 'UMANG_EMA20_CLOSE_TRAIL'
    horizon = 5
    breakout = True
    evidence = ('UM-039', 'UM-040', 'UM-116')
    params = dict(CONFLUENCE_TOL_PCT=1.0, RANGE_ATR_MULT=1.5, ATR_N=14)
    params_status = PROVISIONAL
    precedence = 'manual has no spurt definition (UNSPECIFIED). Definition = MA-confluence touch plus an ATR-scaled range expansion; all doc-only and PROVISIONAL'
    source = DOC_ONLY

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        if m.mbi_state == 'RED' or s.n < 60:
            return None
        h, l, c, o = s.h, s.l, s.c, s.o
        e21 = ema(c, 21)
        s50 = sma(c, 50)
        atr = sma(true_range(h, l, c), P['ATR_N'])
        touch = min(l[-4:-1].min() <= e21[-2] * (1 + P['CONFLUENCE_TOL_PCT'] / 100) and l[-4:-1].min() >= e21[-2] * (1 - P['CONFLUENCE_TOL_PCT'] / 100),
                    l[-4:-1].min() <= s50[-2] * (1 + P['CONFLUENCE_TOL_PCT'] / 100) and l[-4:-1].min() >= s50[-2] * (1 - P['CONFLUENCE_TOL_PCT'] / 100))
        if not touch or np.isnan(atr[-1]) or (h[-1] - l[-1]) < P['RANGE_ATR_MULT'] * atr[-1]:
            return None
        if not (c[-1] >= h[-2] and c[-1] >= o[-1]):
            return None
        return self.fire(h[-1], l[-4:].min(), s, note=f"MA confluence touch; range {(h[-1] - l[-1]) / atr[-1]:.1f}x ATR")


class UmangOversoldUndercut(Setup):
    teacher = TEACHER
    setup_id = 'UMANG_OVERSOLD_UNDERCUT'
    intended_states = CHOP
    mechanism = ('a bottom-fishing trap: early buyers are shaken out by an undercut of the last low, and the bullish engulfing reclaim on the next day '
                 'shows the prior selling impulse has been overwhelmed')
    exit_policy = 'UMANG_EMA20_CLOSE_TRAIL'
    horizon = 8
    evidence = ('UM-060', 'UM-093', 'UM-090', 'UM-094', 'UM-091')
    params = dict(UNDERCUT_LOOK=10, OVERSOLD_BELOW_SMA20_PCT=10.0, MAX_GAP_PCT=8.0)
    params_status = PROVISIONAL
    precedence = ('manual UM-090 says oversold reading is UNSPECIFIED (presumed MA-zone percent, assumption); UM-091 needs a second, more extreme '
                  'oversold reading that is not counted here. The 10% below SMA20 and the 8% gap guard are ours')

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        if s.n < 30:
            return None
        o, h, l, c = s.o, s.h, s.l, s.c
        s20 = sma(c, 20)
        if np.isnan(s20[-2]):
            return None
        if not (c[-2] < o[-2] and c[-2] <= s20[-2] * (1 - P['OVERSOLD_BELOW_SMA20_PCT'] / 100)):
            return None
        if (o[-1] / c[-2] - 1) * 100 > P['MAX_GAP_PCT']:
            return None
        prior_low = l[-P['UNDERCUT_LOOK'] - 1:-1].min()
        if not (l[-1] < prior_low and c[-1] > prior_low):
            return None
        if not (c[-1] > o[-2] and o[-1] <= c[-2] and c[-1] > o[-1]):
            return None
        return self.fire(h[-1], min(l[-1], l[-2]), s, note='undercut of 10-day low, reclaimed; bullish engulfing day 2')


SETUPS = [
    UmangEpGapVolume(),
    UmangRecursion(),
    UmangSpurt(),
    UmangOversoldUndercut(),
    make(ArchWrap, teacher=TEACHER, setup_id='UMANG_EP_ARCH', archetype='EP', intended_states=EXP, breakout=True,
         mechanism='an event day with a strong reaction: the first pullback or the day-1 burst is taken with the event as the forced-buying catalyst',
         exit_policy='UMANG_EMA20_CLOSE_TRAIL', horizon=3, evidence=('UM-050', 'UM-051', 'UM-052'), precedence=None),
    make(ArchWrap, teacher=TEACHER, setup_id='UMANG_DEP_ARCH', archetype='dEP', intended_states=CHOP, breakout=True,
         mechanism='a delayed episodic pivot: the reaction is small on day 1, and the repricing is taken later when the base breaks on volume',
         exit_policy='UMANG_EMA20_CLOSE_TRAIL', horizon=8, evidence=('UM-051',), precedence='UM-051 hidden EP: small immediate reaction, improvement, later base break'),
    make(ArchWrap, teacher=TEACHER, setup_id='UMANG_EP_SPRING_ARCH', archetype='EP_SPRING', intended_states=EXP, breakout=False,
         mechanism='an EP spring: after the event the stock undercuts the event low and recovers, so the failed break is the entry',
         exit_policy='UMANG_EMA20_CLOSE_TRAIL', horizon=5, evidence=('UM-093', 'UM-051'), precedence=None),
    make(TagWrap, teacher=TEACHER, setup_id='UMANG_EP_EVENT_TAG', tag='EP_EVENT', intended_states=EXP, breakout=True,
         params_status='BUILDER', mechanism='results-day gap on volume: the event is the forced buyer, and the results-day high is the trigger',
         exit_policy='UMANG_EMA20_CLOSE_TRAIL', horizon=3, evidence=('UM-050', 'UM-052')),
    make(TagWrap, teacher=TEACHER, setup_id='UMANG_EP_DELAYED_TAG', tag='EP_DELAYED', intended_states=CHOP, breakout=True,
         params_status='BUILDER', mechanism='results drift: the reaction builds over sessions after the filing, so the later breakout is taken',
         exit_policy='UMANG_EMA20_CLOSE_TRAIL', horizon=8, evidence=('UM-051',)),
    make(TagWrap, teacher=TEACHER, setup_id='UMANG_EP_AHEAD_TAG', tag='EP_AHEAD', intended_states=EXP, breakout=False,
         params_status='BUILDER', mechanism='quiet tape before a results date: pre-event positioning, a weak basis for an entry, kept as a builder setup',
         exit_policy='UMANG_EMA20_CLOSE_TRAIL', horizon=3, evidence=('UM-049',),
         precedence='UM-050: an EP needs a real, surprising event; a pre-event quiet tape is a watch item, not a trigger'),
    make(TagWrap, teacher=TEACHER, setup_id='UMANG_UNVERIFIED_SURGE', tag='UNVERIFIED', intended_states=(), breakout=True,
         params_status='BUILDER', mechanism='a surge with no news: builder-flagged noisy', exit_policy='UMANG_EMA20_CLOSE_TRAIL', horizon=3,
         evidence=('UM-050',), disabled_reason='manual wins: UM-050 needs a catalyst; a no-news surge is not an Umang setup (builder marks it noisy)'),
]
