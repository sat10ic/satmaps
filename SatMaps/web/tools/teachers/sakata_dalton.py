"""SAKATA_DALTON (Sakata / Homma with Dalton auction ideas): EOD setups from design/research/teachers/sakata_rules.json.

Manual-derived: Stage-2 pivot break (SK-017/029), cheat pivot inside a base (SK-030), flag / pole and mast (SK-035/036/038),
contraction pivot (SK-152/153/155), shakeout and reclaim (SK-088/089). Doc-only (the manual has no San-po, no Dalton, no Goho,
no Oops, no Flush-and-Reclaim; see sakata_rules.json field_manual_pass dalton_san_po_delivery_status): San-po with delivery
contraction (needs delivery history), Dalton 3-to-1 and One-Timeframing as EOD proxies, Oops reversal, Flush-and-Reclaim. Doc-only
numbers are PROVISIONAL. Builder setups UR (archetype UR_PULLBACK and tag UNDERCUT_RALLY), MA_RECLAIM and THREE_BAR_RESET are wrapped.
"""
import numpy as np
from teachers.base import vtail, vslice, vindex, _special_of  # special-session volume mask

from teachers.base import (ArchWrap, DOC_ONLY, MANUAL_PARAMS, MarketCtx, PROVISIONAL, Setup, StockCtx, TagWrap, adr_pct, dcr, make, sma,
                           vol_ratio, level_break)

TEACHER = 'SAKATA_DALTON'
EXP = ('EXPANDING',)
CHOP = ('CHOPPY',)


class SakataStage2Pivot(Setup):
    teacher = TEACHER
    setup_id = 'SAKATA_STAGE2_PIVOT'
    intended_states = EXP
    mechanism = ('a stage-2 stock (price above the 150/200 average, averages in order and rising) pauses under its base pivot; the close through the pivot '
                 'is the confirmation entry made by holders who already own the trend')
    exit_policy = 'SAKATA_PIVOT_LOW_TRAIL'
    horizon = 20
    breakout = True
    evidence = ('SK-017', 'SK-029', 'SK-068', 'SK-115')
    params = dict(PIVOT_LOOK=40, RISING_LAG=22, VOL_MIN=1.0)
    params_status = PROVISIONAL
    precedence = 'SK-017 gives the stage-2 test with "about 3 months" for the 200-SMA slope: the 22-session lag is ours'

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        if s.n < 230:
            return None
        c, h, l, v = s.c, s.h, s.l, s.v
        s50, s150, s200 = sma(c, 50), sma(c, 150), sma(c, 200)
        if not (c[-1] > s150[-1] > s200[-1] and s50[-1] > s150[-1] and s200[-1] > s200[-P['RISING_LAG'] - 1]):
            return None
        piv = h[-P['PIVOT_LOOK'] - 1:-1].max()
        vr = vol_ratio(v, special=_special_of(s))
        if vr is None or not level_break(c, piv) or vr < P['VOL_MIN']:
            return None
        return self.fire(piv, l[-5:].min(), s, note=f"stage-2 template; pivot {piv:.2f}, volume {vr:.2f}x")


class SakataCheatPivot(Setup):
    teacher = TEACHER
    setup_id = 'SAKATA_CHEAT_PIVOT'
    intended_states = CHOP
    mechanism = ('inside a base in progress, a tight range in the middle third is a cheat: a break of that tight range is an early entry before the '
                 'overhead pivot, with a stop under the range')
    exit_policy = 'SAKATA_PIVOT_LOW_TRAIL'
    horizon = 15
    breakout = False
    evidence = ('SK-030', 'SK-024', 'SK-026')
    params = dict(BASE_LOOK=40, TIGHT_ADR_MULT=0.5, UPTREND_REQUIRED=True)
    params_status = PROVISIONAL
    precedence = 'SK-030 defines the cheat by the middle third; the CHOPPY-only gate is from the doc S3 ruling; tightness (0.5 ADR) is ours'

    def detect(self, s: StockCtx, m: MarketCtx):
        P, B = self.params, self.params['BASE_LOOK']
        if s.n < B + 210:
            return None
        h, l, c = s.h, s.l, s.c
        s50, s200 = sma(c, 50), sma(c, 200)
        if P['UPTREND_REQUIRED'] and not (s50[-1] > s200[-1]):
            return None
        bh, bl = h[-B - 1:-1].max(), l[-B - 1:-1].min()
        pos = (c[-2] - bl) / (bh - bl) if bh > bl else 0.0
        if not (1 / 3 < pos < 2 / 3):
            return None
        trig = h[-4:-1].max()
        adr = adr_pct(h, l, 20, end=s.n - 1)
        if adr is None or (trig - l[-4:-1].min()) / c[-2] * 100 > P['TIGHT_ADR_MULT'] * adr:
            return None
        if not level_break(c, trig):
            return None
        return self.fire(trig, l[-4:-1].min(), s, note=f"cheat in middle third (position {pos:.2f} of base)")


class SakataFlag(Setup):
    teacher = TEACHER
    setup_id = 'SAKATA_FLAG'
    intended_states = EXP
    mechanism = ('a pole shows demand, a mast digests it without giving back more than 40% of the pole, and the breakout tests whether demand resumes: '
                 'holders who sold the pole are forced to chase the flag high')
    exit_policy = 'SAKATA_PIVOT_LOW_TRAIL'
    horizon = 15
    breakout = True
    evidence = ('SK-035', 'SK-036', 'SK-038', 'SK-039')
    params = dict(POLE_WINDOW=(30, 3), POLE_START=(45, 30), POLE_MIN_GAIN_PCT=25.0, MAST_LEN=8, MAX_RETRACE=0.40)
    params_status = PROVISIONAL
    precedence = 'SK-038 gives the 40% mast limit (manual number); pole gain 25% and mast length 8 are ours (SK-036 unspecified)'

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        if s.n < 60:
            return None
        h, l, c = s.h, s.l, s.c
        pole_hi = h[-P['POLE_WINDOW'][0]:-P['POLE_WINDOW'][1]].max()
        pole_lo = l[-P['POLE_START'][0]:-P['POLE_START'][1]].min()
        gain = (pole_hi / pole_lo - 1) * 100
        if gain < P['POLE_MIN_GAIN_PCT']:
            return None
        flag_lo = l[-P['MAST_LEN'] - 1:-1].min()
        flag_hi = h[-P['MAST_LEN'] - 1:-1].max()
        retrace = (pole_hi - flag_lo) / (pole_hi - pole_lo)
        if retrace > P['MAX_RETRACE'] or not level_break(c, flag_hi):
            return None
        return self.fire(flag_hi, flag_lo, s, note=f"pole +{gain:.1f}%, mast retrace {retrace * 100:.0f}% of pole")


class SakataContractionPivot(Setup):
    teacher = TEACHER
    setup_id = 'SAKATA_CONTRACTION_PIVOT'
    intended_states = EXP
    mechanism = ('three successively shallower pullbacks on shrinking volume: supply is absorbed leg by leg, and the break of the last contraction\'s high '
                 'on expansion is the release')
    exit_policy = 'SAKATA_PIVOT_LOW_TRAIL'
    horizon = 20
    breakout = True
    evidence = ('SK-152', 'SK-153', 'SK-155', 'SK-157')
    params = dict(LEG=10, RATIO_MAX=0.6, VOL_MIN=1.0)
    params_status = PROVISIONAL
    precedence = 'SK-152/153 give the rule without numbers, SK-155 is an illustration (20%/11%/5%): the 0.6 ratio is ours'

    def detect(self, s: StockCtx, m: MarketCtx):
        P, L = self.params, self.params['LEG']
        if s.n < 3 * L + 5:
            return None
        h, l, v, c = s.h, s.l, s.v, s.c
        d = []
        for k in (3, 2, 1):
            a, b = s.n - k * L - 1, s.n - (k - 1) * L - 1
            hi, lo = h[a:b].max(), l[a:b].min()
            d.append((hi - lo) / hi)
        d1, d2, d3 = d
        if not (d3 < d2 < d1 and d3 <= P['RATIO_MAX'] * d1):
            return None
        vols = [vslice(s, s.n - k * L - 1, s.n - (k - 1) * L - 1) for k in (3, 2, 1)]
        if not (vols[2] < vols[1] < vols[0]):
            return None
        vr = vol_ratio(v, special=_special_of(s))
        trig = h[-L - 1:-1].max()
        if vr is None or not level_break(c, trig) or vr < P['VOL_MIN']:
            return None
        return self.fire(trig, l[-L - 1:-1].min(), s, note=f"depths {d1 * 100:.1f}% > {d2 * 100:.1f}% > {d3 * 100:.1f}%")


class SakataShakeoutReclaim(Setup):
    teacher = TEACHER
    setup_id = 'SAKATA_SHAKEOUT_RECLAIM'
    intended_states = CHOP
    mechanism = ('an important support is broken and the break is quickly negated: stops below support are triggered, sellers have no follow-through, '
                 'and the reclaim is the buy from trapped sellers covering')
    exit_policy = 'SAKATA_PIVOT_LOW_TRAIL'
    horizon = 10
    breakout = False
    evidence = ('SK-088', 'PB-094')
    params = dict(SUPPORT_LOOK=12, BREAK_WINDOW=3)
    params_status = PROVISIONAL
    precedence = 'SK-088 says "quickly negated" without N: the 3-bar window and the support definition are ours'

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        if s.n < 30:
            return None
        h, l, c, o = s.h, s.l, s.c, s.o
        k = P['BREAK_WINDOW']
        sup = l[-P['SUPPORT_LOOK'] - k - 1:-k - 1].min()
        if not np.any(l[-k - 1:-1] < sup):
            return None
        if not (c[-1] > sup and c[-1] > o[-1]):
            return None
        return self.fire(h[-k:].max(), l[-k:].min(), s, note=f"support {sup:.2f} undercut and reclaimed")


class SakataSanPo(Setup):
    teacher = TEACHER
    setup_id = 'SAKATA_SAN_PO_DELIVERY'
    intended_states = EXP
    needs = ('deliv',)
    mechanism = ('a marubozu on heavy volume and delivery, then three inside days on contracting volume and delivery: institutions hold the demat '
                 'inventory while weak hands book, and day 5 clears the rest cluster on renewed demand')
    exit_policy = 'SAKATA_PIVOT_LOW_TRAIL'
    horizon = 15
    breakout = True
    evidence = ('SK-036', 'SK-042')
    params = dict(DCR_MIN=0.80, OPEN_NEAR_LOW_MAX=0.20, D1_VOL_MULT=1.5, D1_DELIV_MIN=50.0, CONTRACT_VOL_MAX=0.6, CONTRACT_DELIV_MAX=0.8,
                  TRIGGER_DELIV_MULT=1.5)
    params_status = PROVISIONAL
    precedence = ('San-po / Rising Three Methods and delivery contraction are not in the Sakata manual (dalton_san_po_delivery_status: absent). '
                  'Doc-only. Needs delivery history; without it the setup never fires and the dispatcher records the missing input')
    source = DOC_ONLY

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        if s.n < 30 or s.deliv is None:
            return None
        h, l, c, o, v, dl = s.h, s.l, s.c, s.o, s.v, s.deliv
        d1 = s.n - 5
        rng = h[d1] - l[d1]
        if rng <= 0 or dcr(o, h, l, c, d1) < P['DCR_MIN'] or (o[d1] - l[d1]) / rng > P['OPEN_NEAR_LOW_MAX'] or c[d1] <= o[d1]:
            return None
        avg20 = vslice(s, d1 - 20, d1) if d1 >= 20 else np.nan
        if not (v[d1] >= P['D1_VOL_MULT'] * avg20) or not (dl[d1] >= P['D1_DELIV_MIN']):
            return None
        for i in range(d1 + 1, s.n - 1):
            if not (h[i] <= h[d1] and l[i] >= l[d1]):
                return None
        mid = list(range(d1 + 1, s.n - 1))
        if vindex(s, mid) > P['CONTRACT_VOL_MAX'] * v[d1] or np.nanmean(dl[mid]) > P['CONTRACT_DELIV_MAX'] * dl[d1]:
            return None
        if not (c[-1] > h[d1] and dl[-1] >= P['TRIGGER_DELIV_MULT'] * np.nanmean(dl[mid])):
            return None
        return self.fire(h[d1], l[d1], s, note=f"day-1 DCR {dcr(o, h, l, c, d1):.2f}, delivery {dl[d1]:.0f}% then contraction")


class Dalton3to1(Setup):
    teacher = TEACHER
    setup_id = 'DALTON_3TO1_EOD'
    intended_states = EXP
    mechanism = ('a one-sided initiative day (opened near the low, closed near the high on a wide range) means buyers took control of value; the next '
                 'session accepting above that high is continued initiative')
    exit_policy = 'SAKATA_PIVOT_LOW_TRAIL'
    horizon = 5
    breakout = True
    evidence = ('SK-124', 'SK-068')
    params = dict(OPEN_LOW_THIRD=1 / 3, CLOSE_DCR_MIN=0.80, RANGE_ADR_MULT=1.2)
    params_status = PROVISIONAL
    precedence = 'Dalton 3-to-1 is an intraday (initial balance) profile pattern: this is an EOD proxy, not in the Sakata manual, all numbers ours'
    source = DOC_ONLY

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        if s.n < 30:
            return None
        h, l, c, o = s.h, s.l, s.c, s.o
        y = s.n - 2
        rng = h[y] - l[y]
        if rng <= 0:
            return None
        adr = adr_pct(h, l, 20, end=y)
        if adr is None or (rng / c[y - 1]) * 100 < P['RANGE_ADR_MULT'] * adr:
            return None
        if (o[y] - l[y]) / rng > P['OPEN_LOW_THIRD'] or dcr(o, h, l, c, y) < P['CLOSE_DCR_MIN']:
            return None
        if not c[-1] > h[y]:
            return None
        return self.fire(h[y], l[y], s, note='prior session one-sided (open low third, close top 20%), accepted above its high')


class DaltonOneTimeframing(Setup):
    teacher = TEACHER
    setup_id = 'DALTON_ONE_TIMEFRAMING'
    intended_states = EXP
    mechanism = ('a run of higher lows and rising closes means one-timeframing: buyers are in control on every timeframe and the trend is held until the '
                 'first bar undercuts the prior low')
    exit_policy = 'DALTON_ACCEPTANCE_FAIL'
    horizon = 10
    breakout = False
    evidence = ('SK-115', 'SK-124')
    params = dict(STREAK=3, TREND_SMA=20)
    params_status = PROVISIONAL
    precedence = 'One-timeframing is a daily-bar Dalton idea not in the Sakata manual: the streak length of 3 is ours'
    source = DOC_ONLY

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        K = P['STREAK']
        if s.n < 30:
            return None
        l, c, h = s.l, s.c, s.h
        streak = 0
        for i in range(s.n - 1, 0, -1):
            if l[i] >= l[i - 1] and c[i] > c[i - 1]:
                streak += 1
            else:
                break
        if streak != K:
            return None
        s20 = sma(c, P['TREND_SMA'])[-1]
        if np.isnan(s20) or c[-1] <= s20:
            return None
        return self.fire(h[-1], l[-K - 1], s, note=f"{K} sessions of higher lows and rising closes")


class DaltonOopsReversal(Setup):
    teacher = TEACHER
    setup_id = 'SAKATA_OOPS_REVERSAL'
    intended_states = CHOP
    mechanism = ('a gap below the prior low triggers stops and forces sellers in at the open; the same-day reclaim of the prior low shows the selling is '
                 'exhausted and the shorts are trapped')
    exit_policy = 'SAKATA_PIVOT_LOW_TRAIL'
    horizon = 5
    breakout = False
    evidence = ('SK-088', 'PB-147')
    params = dict(GAP_BELOW_PRIOR_LOW=True)
    params_status = PROVISIONAL
    precedence = 'Oops (Larry Williams, Trader\'s Handbook R40) is not in the four teacher ledgers: doc-only; CHOPPY gate from the doc S3 ruling'
    source = DOC_ONLY

    def detect(self, s: StockCtx, m: MarketCtx):
        if s.n < 10:
            return None
        o, h, l, c = s.o, s.h, s.l, s.c
        if not (o[-1] < l[-2] and c[-1] > l[-2] and c[-1] > o[-1]):
            return None
        return self.fire(h[-1], l[-1], s, note='gap below prior low, reclaimed the same session')


class DaltonFlushReclaim(Setup):
    teacher = TEACHER
    setup_id = 'SAKATA_FLUSH_RECLAIM'
    intended_states = CHOP
    mechanism = ('a flush below a 20-day low on heavy volume sweeps stops; the reclaim of the 20-SMA on volume shows the sellers are spent and the '
                 'flush low is the structural risk')
    exit_policy = 'SAKATA_PIVOT_LOW_TRAIL'
    horizon = 10
    breakout = False
    evidence = ('SK-088',)
    params = dict(FLUSH_LOOK=5, FLUSH_VOL_MIN=1.5, RECLAIM_VOL_MIN=1.2)
    params_status = PROVISIONAL
    precedence = 'Flush-and-Reclaim (Wright W6.20) is not in the four teacher ledgers: doc-only; the flush and volume tests are PROVISIONAL'
    source = DOC_ONLY

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        if s.n < 40:
            return None
        h, l, c, v = s.h, s.l, s.c, s.v
        s20 = sma(c, 20)
        if np.isnan(s20[-1]) or np.isnan(s20[-2]):
            return None
        flush = False
        for i in range(s.n - P['FLUSH_LOOK'] - 1, s.n - 1):
            prior_low = l[i - 20:i].min()
            if l[i] < prior_low and c[i] < prior_low and v[i] >= P['FLUSH_VOL_MIN'] * vslice(s, i - 20, i):
                flush = True
                break
        if not flush or not (c[-2] < s20[-2] and c[-1] > s20[-1]):
            return None
        vr = vol_ratio(v, special=_special_of(s))
        if vr is None or vr < P['RECLAIM_VOL_MIN']:
            return None
        return self.fire(h[-1], l[-P['FLUSH_LOOK'] - 1:].min(), s, note='flush below 20-day low, 20-SMA reclaimed on volume')


class UndercutRallyStrict(TagWrap):
    """The builder's UNDERCUT_RALLY tag (setups.json), tightened to the manual before it fires. The builder tag alone fired on 130 names of
    the liquid universe, too loose for the manual's test. Strict conditions on top of the tag:
      1. the level is a true swing low of the 12 sessions BEFORE the undercut bars (k = 3 bars lower on each side, inside that window);
      2. the undercut: a low of the last three sessions before today prints below that level (SK-088: 'quickly negated' = a few bars);
      3. the reclaim: today's close is back above the level, green, and in the upper half of today's range (SK-088, CK-124, PB-147);
      4. the reclaim volume is at least the 20-session mean (PROVISIONAL; the manual gives no number).
    The builder's pivot and stop are kept. The manual's numbers (3-bar swing side, 12-bar window) are PROVISIONAL too: the manual says the
    level must 'matter' without a count."""
    teacher = 'SAKATA_DALTON'
    setup_id = 'SAKATA_UNDERCUT_RALLY_TAG'
    tag = 'UNDERCUT_RALLY'
    intended_states = ('CHOPPY',)
    breakout = False
    mechanism = ('an obvious swing low is undercut, the stops below it are triggered, the break fails inside two sessions, and the reclaim close is the '
                 'buy from trapped sellers covering')
    exit_policy = 'SAKATA_PIVOT_LOW_TRAIL'
    horizon = 8
    evidence = ('SK-088', 'CK-124', 'PB-147')
    params = dict(WINDOW=12, SWING_SIDE=3, VOL_MIN=1.0, DCR_MIN=0.5)
    params_status = PROVISIONAL
    precedence = ('tightened from the builder tag: swing-low level, undercut, reclaim close in the upper half, reclaim volume. Builder tag fired '
                  'on 130 names (8%) before this check; the manual gives no numbers, so the window, side count and volume floor are PROVISIONAL')

    def detect(self, s: StockCtx, m: MarketCtx):
        base = super().detect(s, m)
        if base is None:
            return None
        P = self.params
        W, k = P['WINDOW'], P['SWING_SIDE']
        if s.n < W + 25:
            return None
        l, h, c, o, v = s.l, s.h, s.c, s.o, s.v
        prior = l[-W - 3:-3]                     # the level must come before the undercut bars
        swings = [j for j in range(k, len(prior) - k)
                  if prior[j] < prior[j - k:j].min() and prior[j] < prior[j + 1:j + k + 1].min()]
        if not swings:
            return None
        level = min(prior[j] for j in swings)
        if not (l[-4:-1].min() < level):
            return None                          # no undercut in the three sessions before today
        if not (c[-1] > level and c[-1] > o[-1] and dcr(o, h, l, c) >= P['DCR_MIN']):
            return None                          # no reclaim close, not green, or closing in the lower half
        if v[-1] < P['VOL_MIN'] * vtail(s, s.n - 1, 20):
            return None
        return self.fire(base.trigger, base.stop, s, note=f"{base.note} | strict: swing low {level:.2f} undercut and reclaimed")


SETUPS = [
    SakataStage2Pivot(),
    SakataCheatPivot(),
    SakataFlag(),
    SakataContractionPivot(),
    SakataShakeoutReclaim(),
    SakataSanPo(),
    Dalton3to1(),
    DaltonOneTimeframing(),
    DaltonOopsReversal(),
    DaltonFlushReclaim(),
    make(ArchWrap, teacher=TEACHER, setup_id='SAKATA_UR_ARCH', archetype='UR_PULLBACK', intended_states=CHOP, breakout=False,
         mechanism='an undercut and rally on a pullback: the obvious low is undercut, stops are triggered, and the reclaim is the buy',
         exit_policy='SAKATA_PIVOT_LOW_TRAIL', horizon=8, evidence=('SK-088', 'CK-124', 'PB-147')),
    UndercutRallyStrict(),
    make(TagWrap, teacher=TEACHER, setup_id='SAKATA_MA_RECLAIM_TAG', tag='MA_RECLAIM', intended_states=CHOP, breakout=False,
         mechanism='a shakeout below the 20-session line, then back above it: the failed break traps sellers',
         exit_policy='SAKATA_PIVOT_LOW_TRAIL', horizon=8, evidence=('SK-088', 'PB-094')),
    make(TagWrap, teacher=TEACHER, setup_id='SAKATA_THREE_BAR_RESET_TAG', tag='THREE_BAR_RESET', intended_states=EXP, breakout=True,
         mechanism='a three-bar reset: a short digestion of an expansion, then a trigger above the reset high',
         exit_policy='SAKATA_PIVOT_LOW_TRAIL', horizon=8, evidence=('SK-078',)),
]
