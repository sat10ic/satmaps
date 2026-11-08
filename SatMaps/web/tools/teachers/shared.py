"""SHARED: setups no single teacher owns. Launch Pad (Andre Neidich, R31) is the doc's only item here; the manual that carries it
(Trader's Handbook) is not one of the four teacher ledgers, so it is doc-only and PROVISIONAL throughout.
"""
import numpy as np
from teachers.base import vtail, vslice, vindex, _special_of  # special-session volume mask

from teachers.base import DOC_ONLY, MarketCtx, PROVISIONAL, Setup, StockCtx, ema, level_break, sma, vol_ratio
from teachers.chhirag import range_ratio

TEACHER = 'SHARED'


class LaunchPad(Setup):
    teacher = TEACHER
    setup_id = 'LAUNCH_PAD'
    intended_states = ('EXPANDING', 'CHOPPY')
    mechanism = ('the 10, 21, 50, 65 and 200 averages converge into a tight band while volatility contracts: the coiled stock breaks the band top on volume, '
                 'and the band bottom is the structural stop')
    exit_policy = 'CHHIRAG_STRUCTURAL_STOP_TIME'
    horizon = 15
    breakout = True
    evidence = ()
    params = dict(MA_SPREAD_MAX_PCT=5.0, RANGE_RATIO_MAX=0.60, BREAK_VOL_MIN=1.0, LOOK=5)
    params_status = PROVISIONAL
    precedence = ('Launch Pad (R31) is not in the four teacher ledgers. Both router states follow the doc section 4 transitional table, folded into the '
                  'two-state router (PE plan 0.4). Group-count confirmation is not modelled (noted as missing)')
    source = DOC_ONLY
    needs = ()

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        if s.n < 210:
            return None
        h, l, c, v = s.h, s.l, s.c, s.v
        mas =np.array([sma(c, 10)[-2], ema(c, 21)[-2], sma(c, 50)[-2], ema(c, 65)[-2], sma(c, 200)[-2]])
        if np.isnan(mas).any() or (mas.max() - mas.min()) / c[-2] * 100 > P['MA_SPREAD_MAX_PCT']:
            return None
        rr = range_ratio(h, l, c, 10, 50)
        if rr is None or rr > P['RANGE_RATIO_MAX']:
            return None
        trig = h[-P['LOOK'] - 1:-1].max()
        vr = vol_ratio(v, special=_special_of(s))
        if vr is None or not level_break(c, trig) or vr < P['BREAK_VOL_MIN']:
            return None
        return self.fire(trig, l[-P['LOOK'] - 1:-1].min(), s, note=f"MA band {(mas.max() - mas.min()) / c[-2] * 100:.1f}%, ADR ratio {rr:.2f}",
                         missing=['group count (Launch Pad confirmation)'])


SETUPS = [LaunchPad()]
