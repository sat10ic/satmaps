"""CHHIRAG (Chhirag Kedia): EOD setups from design/research/teachers/chhirag_rules.json (315 rules; 194 EOD-codable).

Manual-derived: first and continuation pocket pivots (CK-083..087), momentum burst with the 2.5% entry-to-stop rule (CK-108/110/111),
power play and short stroke (CK-113..116), low cheat (CK-259..263), depth x duration base classes (CK-249..255, manual numbers),
flat base (CK-074), and the IPO depth x duration matrix via the wrapped IPO builder types. Doc-only: the mother-child / WIB-in-base
structure (the manual has the inside-bar rule CK-078 and DC-03 says "mother-child" is absent; the score is the manual's
conditions counted, not the doc's numeric formula), the 10% depth and 40% bottom-carving veto (manual contradicts both, see precedence),
and the Deep-Base Cheat as a CHOPPY-only gate.
"""
import numpy as np
from teachers.base import vtail, vslice, vindex, _special_of  # special-session volume mask

from teachers.base import (ArchWrap, DOC_ONLY, MANUAL_PARAMS, MarketCtx, PROVISIONAL, Setup, StockCtx, TagWrap, adr_pct, dcr, make, sma,
                           vol_ratio, level_break)

TEACHER = 'CHHIRAG'
EXP = ('EXPANDING',)
CHOP = ('CHOPPY',)
BOTH = ('EXPANDING', 'CHOPPY')


def range_ratio(h, l, c, short: int = 10, long: int = 50, end: int = None):
    """ADR short / ADR long, both as mean (high - low) / close over bars ending before end (default today)."""
    e = len(c) if end is None else end
    if e < long + 1:
        return None
    rs = np.mean((h[e - short:e] - l[e - short:e]) / c[e - short:e])
    rl = np.mean((h[e - long:e] - l[e - long:e]) / c[e - long:e])
    return float(rs / rl) if rl > 0 else None


def pocket_volume(c, v, look: int = 10, special=None) -> bool:
    """Classical pocket-pivot volume screen (CK-084 / PB-101): today's volume above the largest down-day volume of the last look sessions."""
    if special is None:
        downs = [v[i] for i in range(len(c) - look - 1, len(c) - 1) if c[i] < c[i - 1]]
        return bool(downs) and v[-1] > max(downs)
    # special-session bars are skipped: the window is the last `look` NON-special sessions before today
    if special[-1]:
        return False  # special today: volume not comparable
    idx = []
    j = len(c) - 2
    while j >= 1 and len(idx) < look:
        if not special[j]:
            idx.append(j)
        j -= 1
    downs = [v[i] for i in idx if c[i] < c[i - 1]]
    return bool(downs) and v[-1] > max(downs)


class ChhiragFirstPocketPivot(Setup):
    teacher = TEACHER
    setup_id = 'CHHIRAG_FIRST_POCKET_PIVOT'
    intended_states = CHOP
    mechanism = ('after a decline the first clean up-day out of tightness, on volume above every recent down day, is demand arriving while the '
                 'averages converge: sellers have run out of effort, and the pocket pivot high is the entry')
    exit_policy = 'CHHIRAG_STRUCTURAL_STOP_TIME'
    horizon = 20
    breakout = True
    evidence = ('CK-083', 'CK-085', 'CK-086', 'CK-197', 'PB-099', 'PB-103', 'PB-104', 'PB-105')
    params = dict(DECLINE_LOOK=60, DECLINE_MIN_PCT=20.0, MA_SPREAD_MAX_PCT=6.0, TIGHT_ADR_MULT=0.8, TIGHT_DAYS=5, DCR_MIN=0.5)
    params_status = PROVISIONAL
    precedence = ('manual: first pocket pivot after a bottoming process, MAs converge (PB-105), tightness of 5, 7 or 10 days (PB-103). The decline '
                  'depth, convergence width and tightness multiple are ours; the volume screen is the classical rule the manual calls optional (CK-084)')

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        if s.n < P['DECLINE_LOOK'] + 25:
            return None
        h, l, c, o, v = s.h, s.l, s.c, s.o, s.v
        hi = h[-P['DECLINE_LOOK'] - 1:-1].max()
        decline = (hi - l[-31:-1].min()) / hi * 100
        if decline < P['DECLINE_MIN_PCT']:
            return None
        s10, s20, s50 = sma(c, 10), sma(c, 20), sma(c, 50)
        mas = np.array([s10[-2], s20[-2], s50[-2]])
        if np.isnan(mas).any() or (mas.max() - mas.min()) / c[-2] * 100 > P['MA_SPREAD_MAX_PCT']:
            return None
        adr = adr_pct(h, l, 20, end=s.n - 1)
        tight = np.mean((h[-P['TIGHT_DAYS'] - 1:-1] - l[-P['TIGHT_DAYS'] - 1:-1]) / c[-P['TIGHT_DAYS'] - 1:-1]) * 100
        if adr is None or tight > P['TIGHT_ADR_MULT'] * adr:
            return None
        if not (c[-1] > c[-2] and dcr(o, h, l, c) >= P['DCR_MIN'] and pocket_volume(c, v, special=_special_of(s))):
            return None
        return self.fire(h[-1], l[-P['TIGHT_DAYS'] - 1:].min(), s,
                         note=f"decline {decline:.1f}% from the 60-session high, MA spread {(mas.max() - mas.min()) / c[-2] * 100:.1f}%")


class ChhiragContinuationPivot(Setup):
    teacher = TEACHER
    setup_id = 'CHHIRAG_CONTINUATION_PIVOT'
    intended_states = EXP
    mechanism = ('in an established uptrend a brief pullback that stays near the rising 20-session line, then an up day on volume above every down day, '
                 'shows demand returning inside a trend that sellers have not broken')
    exit_policy = 'CHHIRAG_STRUCTURAL_STOP_TIME'
    horizon = 15
    breakout = True
    evidence = ('CK-086', 'CK-087', 'CK-057', 'PB-106')
    params = dict(NEAR_20_PCT=3.0, LOOK=10, TIGHT_ADR_MULT=1.0, DCR_MIN=0.5)
    params_status = PROVISIONAL
    precedence = 'CK-086 gives the continuation pocket pivot in words; the 3% proximity and tightness multiple are ours'

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        if s.n < 220:
            return None
        h, l, c, o, v = s.h, s.l, s.c, s.o, s.v
        s20, s50, s200 = sma(c, 20), sma(c, 50), sma(c, 200)
        if not (c[-1] > s50[-1] > s200[-1]):
            return None
        if l[-P['LOOK'] - 1:-1].min() < s20[-2] * (1 - P['NEAR_20_PCT'] / 100):
            return None
        adr = adr_pct(h, l, 20, end=s.n - 1)
        tight = np.mean((h[-6:-1] - l[-6:-1]) / c[-6:-1]) * 100
        if adr is None or tight > P['TIGHT_ADR_MULT'] * adr:
            return None
        if not (c[-1] > c[-2] and dcr(o, h, l, c) >= P['DCR_MIN'] and pocket_volume(c, v, special=_special_of(s))):
            return None
        return self.fire(h[-1], l[-5:].min(), s, note='uptrend, pullback held near the rising 20-session line, pocket volume')


class ChhiragMomentumBurst(Setup):
    teacher = TEACHER
    setup_id = 'CHHIRAG_MOMENTUM_BURST'
    intended_states = EXP
    mechanism = ('a large percentage move on heavy volume that closes near its high is urgent demand; the entry is only efficient if the stop sits within '
                 'about 2.5% of the close, so the burst has to close near the high')
    exit_policy = 'CHHIRAG_STRUCTURAL_STOP_TIME'
    horizon = 8
    breakout = True
    evidence = ('CK-108', 'CK-110', 'CK-111', 'PB-135', 'PB-136')
    params = dict(RET_ADR_MULT=2.0, VOL_MIN=2.0, MAX_STOP_PCT=2.5, DCR_MIN=0.7)
    params_status = PROVISIONAL
    precedence = 'CK-108 gives the 2.5% entry-to-stop example as strategy-specific; the ADR multiple and volume floor are ours (PB-135: threshold adapts)'

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        if s.n < 30:
            return None
        h, l, c, o, v = s.h, s.l, s.c, s.o, s.v
        adr = adr_pct(h, l, 20, end=s.n - 1)
        if adr is None:
            return None
        ret = (c[-1] / c[-2] - 1) * 100
        vr = vol_ratio(v, special=_special_of(s))
        if ret < P['RET_ADR_MULT'] * adr or vr is None or vr < P['VOL_MIN'] or dcr(o, h, l, c) < P['DCR_MIN']:
            return None
        stop_pct = (c[-1] - l[-1]) / c[-1] * 100
        if stop_pct > P['MAX_STOP_PCT']:
            return None
        return self.fire(h[-1], l[-1], s, note=f"move {ret:.1f}% ({ret / adr:.1f}x ADR), volume {vr:.1f}x, stop {stop_pct:.1f}%")


class ChhiragPowerPlay(Setup):
    teacher = TEACHER
    setup_id = 'CHHIRAG_POWER_PLAY'
    intended_states = EXP
    mechanism = ('an exceptional impulse followed by a brief, low-volume pullback in which buyers return quickly: the reaction shows supply is not taking control, '
                 'and the break of the prior-day high is the continuation')
    exit_policy = 'CHHIRAG_STRUCTURAL_STOP_TIME'
    horizon = 10
    breakout = True
    evidence = ('CK-113', 'CK-114', 'CK-115', 'CK-116', 'PB-143', 'PB-267')
    params = dict(IMPULSE_LOOK=10, IMPULSE_MIN_PCT=20.0, RETRACE_MAX=0.25, PULLBACK_VOL_RATIO=0.7)
    params_status = PROVISIONAL
    precedence = 'CK-113 says "exceptional" and "brief": 20% impulse, 25% retrace and 0.7x pullback volume are ours'

    def detect(self, s: StockCtx, m: MarketCtx):
        P, L = self.params, self.params['IMPULSE_LOOK']
        if s.n < L + 25:
            return None
        h, l, c, v = s.h, s.l, s.c, s.v
        seg = c[-L - 2:-2]
        pk = s.n - L - 2 + int(np.argmax(seg))
        base = c[pk - L:pk].min()
        imp = (c[pk] / base - 1) * 100
        if imp < P['IMPULSE_MIN_PCT']:
            return None
        pb_lo = l[pk + 1:-1].min() if pk + 1 < s.n - 1 else np.nan
        if np.isnan(pb_lo) or (c[pk] - pb_lo) / (c[pk] - base) > P['RETRACE_MAX']:
            return None
        pb_vol = vslice(s, pk + 1, s.n - 1) if pk + 1 < s.n - 1 else np.nan
        imp_vol = vslice(s, pk - L, pk)
        if np.isnan(pb_vol) or pb_vol > P['PULLBACK_VOL_RATIO'] * imp_vol:
            return None
        if not c[-1] > h[-2]:
            return None
        return self.fire(h[-2], pb_lo, s, note=f"impulse +{imp:.1f}%, retrace {(c[pk] - pb_lo) / (c[pk] - base) * 100:.0f}%")


class ChhiragWibMotherChild(Setup):
    teacher = TEACHER
    setup_id = 'CHHIRAG_WIB_MOTHER_CHILD'
    intended_states = BOTH
    needs = ('deliv',)
    mechanism = ('a within-inside bar on the right side of a base that already holds a prior advance: the child range is a micro-tight area inside the '
                 'base, so the micro-stop is valid and the mother structure supplies the objective')
    exit_policy = 'CHHIRAG_STRUCTURAL_STOP_TIME'
    horizon = 15
    breakout = False
    evidence = ('CK-078', 'CK-057', 'CK-249')
    params = dict(MOTHER_LOOK=30, MOTHER_MAX_DEPTH_PCT=35.0, PRIOR_ADV_PCT=25.0, ADR_RATIO_MAX=0.60, DELIV_Z_MIN=2.0, VDU_RATIO=0.8, SCORE_NEEDED=4)
    params_status = PROVISIONAL
    precedence = ('doc: WIB in a 4-8 week mother VCP with ADR10/ADR50 <= 0.60 and Deliv_Z >= 2.0; manual DC-03/DC-04 says the mother-child term is '
                  'absent and a WIB alone is insufficient. Structure is counted as the manual states it (mother context, child inside bar on the '
                  'right side, volume dry-up, compression): score 4 of 4, then the doc delivery Z. No doc score formula is used')
    source = DOC_ONLY

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        if s.deliv is None or s.n < 100:
            return None
        h, l, c, v, dl = s.h, s.l, s.c, s.v, s.deliv
        B = P['MOTHER_LOOK']
        bh, bl = h[-B - 1:-1].max(), l[-B - 1:-1].min()
        depth = (bh - bl) / bh * 100
        adv = (c[-B - 1] / c[-B - 60:-B - 1].min() - 1) * 100
        mother = depth <= P['MOTHER_MAX_DEPTH_PCT'] and adv >= P['PRIOR_ADV_PCT']
        child = h[-1] < h[-2] and l[-1] > l[-2]
        right = c[-2] >= (bh + bl) / 2
        vdu = vtail(s, s.n - 1, 5) <= P['VDU_RATIO'] * vtail(s, s.n - 1, 20)
        rr = range_ratio(h, l, c, 10, 50)
        comp = rr is not None and rr <= P['ADR_RATIO_MAX']
        score = sum([mother, child, right, vdu, comp])
        if score < P['SCORE_NEEDED']:
            return None
        win = dl[-21:-1]
        sd = np.nanstd(win)
        z = (dl[-1] - np.nanmean(win)) / sd if sd and sd > 0 else np.nan
        if not (z >= P['DELIV_Z_MIN']):
            return None
        return self.fire(h[-1], l[-1], s, note=f"structure {score}/5 (+ delivery Z {z:.2f}); base depth {depth:.1f}%, prior advance {adv:.1f}%")


class ChhiragLowCheat(Setup):
    teacher = TEACHER
    setup_id = 'CHHIRAG_DEEP_BASE_LOW_CHEAT'
    intended_states = CHOP
    mechanism = ('inside a deep base the lower third holds a tight area where the last sellers stop; the break of that tight area is an early entry before the '
                 'overhead pivot, and the base low is the structural stop')
    exit_policy = 'CHHIRAG_STRUCTURAL_STOP_TIME'
    horizon = 15
    breakout = False
    evidence = ('CK-259', 'CK-261', 'CK-263', 'CK-249', 'PB-096')
    params = dict(BASE_LOOK=40, DEEP_MIN_PCT=20.0, DEEP_MAX_PCT=35.0, TIGHT_ADR_MULT=0.6)
    params_status = PROVISIONAL
    precedence = ('"Deep-Base Cheat" and the CHOPPY-only gate are doc terms (DC-23: not in either source). The low cheat itself is manual CK-261; '
                  'the 20% and 35% depth bounds are manual CK-249 values, the 0.6 ADR tightness is ours')
    source = DOC_ONLY

    def detect(self, s: StockCtx, m: MarketCtx):
        P, B = self.params, self.params['BASE_LOOK']
        if s.n < B + 25:
            return None
        h, l, c = s.h, s.l, s.c
        bh, bl = h[-B - 1:-1].max(), l[-B - 1:-1].min()
        depth = (bh - bl) / bh * 100
        if not (P['DEEP_MIN_PCT'] <= depth <= P['DEEP_MAX_PCT']):
            return None
        pos = (c[-2] - bl) / (bh - bl)
        if pos > 1 / 3:
            return None
        trig = h[-4:-1].max()
        adr = adr_pct(h, l, 20, end=s.n - 1)
        if adr is None or (trig - l[-4:-1].min()) / c[-2] * 100 > P['TIGHT_ADR_MULT'] * adr or l[-4:-1].min() < bl:
            return None
        if not level_break(c, trig):
            return None
        return self.fire(trig, l[-4:-1].min(), s, note=f"deep base {depth:.1f}%, tight area in lower third")


class ChhiragDepthDuration(Setup):
    teacher = TEACHER
    setup_id = 'CHHIRAG_DEPTH_DURATION_BREAKOUT'
    intended_states = EXP
    mechanism = ('a base class set by how much supply it must absorb (depth) and how long it has taken (duration): a break of a shallow or wide-deep base '
                 'above its high is the release, and a depth beyond 35% is bottom carving with no entry')
    exit_policy = 'CHHIRAG_STRUCTURAL_STOP_TIME'
    horizon = 20
    breakout = True
    evidence = ('CK-249', 'CK-250', 'CK-251', 'CK-252', 'CK-254', 'CK-255', 'CK-256', 'CK-257')
    params = dict(SHALLOW_MAX_PCT=20.0, DEEP_MAX_PCT=35.0, NARROW_MAX_SESSIONS=25, LOOK=120, VOL_MIN=1.0)
    params_status = PROVISIONAL
    precedence = ('manual sec 23 depth x duration is an IPO-section geometry (A:523-655); applying it to seasoned bases is the doc\'s move. Manual numbers '
                  'used (20%, 35%); the 25-session narrow/wide cut and the class list are ours. Manual wins on the bottom-carving line: above about 35%, '
                  'not the doc\'s 40%')
    source = DOC_ONLY

    def detect(self, s: StockCtx, m: MarketCtx):
        P = self.params
        if s.n < 40:
            return None
        h, l, c, v = s.h, s.l, s.c, s.v
        lo_i = max(0, s.n - 1 - P['LOOK'])
        seg_h = h[lo_i:-1]
        pk = lo_i + int(np.argmax(seg_h))
        H = h[pk]
        L = l[pk:-1].min()
        sessions = s.n - 1 - pk
        if sessions < 10 or H <= 0:
            return None
        depth = (H - L) / H * 100
        if depth > P['DEEP_MAX_PCT']:
            return None
        if depth <= P['SHALLOW_MAX_PCT']:
            klass = 'SHALLOW_NARROW' if sessions <= P['NARROW_MAX_SESSIONS'] else 'SHALLOW_WIDE'
        else:
            klass = 'DEEP_NARROW' if sessions <= P['NARROW_MAX_SESSIONS'] else 'DEEP_WIDE'
        if klass == 'DEEP_NARROW':
            return None
        vr = vol_ratio(v, special=_special_of(s))
        if vr is None or not level_break(c, H) or vr < P['VOL_MIN']:
            return None
        note = f"class {klass}, depth {depth:.1f}%, {sessions} sessions since the high"
        missing = ['time-compression check (CK-256): base duration under 15 sessions'] if sessions < 15 and depth > P['SHALLOW_MAX_PCT'] else []
        return self.fire(H, L, s, note=note, missing=missing, extra=dict(klass=klass))


SETUPS = [
    ChhiragFirstPocketPivot(),
    ChhiragContinuationPivot(),
    ChhiragMomentumBurst(),
    ChhiragPowerPlay(),
    ChhiragWibMotherChild(),
    ChhiragLowCheat(),
    ChhiragDepthDuration(),
    make(TagWrap, teacher=TEACHER, setup_id='CHHIRAG_FLAT_BASE_CHEAT_TAG', tag='FLAT_BASE_CHEAT', intended_states=EXP, breakout=True,
         params_status=MANUAL_PARAMS, mechanism='a tight flat base near the high: supply has worked off through time, and the cheat pivot is the entry',
         exit_policy='CHHIRAG_STRUCTURAL_STOP_TIME', horizon=20, evidence=('CK-074', 'PB-092')),
    make(TagWrap, teacher=TEACHER, setup_id='CHHIRAG_AVWAP_POCKET_TAG', tag='AVWAP_PP', intended_states=EXP, breakout=False,
         params_status=MANUAL_PARAMS, mechanism='a volume pivot at the swing-low anchored VWAP: demand comes in through the average cost of the last sellers',
         exit_policy='CHHIRAG_STRUCTURAL_STOP_TIME', horizon=15, evidence=('CK-083', 'PB-099')),
    make(TagWrap, teacher=TEACHER, setup_id='CHHIRAG_IPO_BREAKOUT_TAG', tag='IPO_BREAKOUT', intended_states=BOTH, breakout=True,
         params_status=MANUAL_PARAMS, mechanism='new-listing base breakout: low apparent supply and an unrecognised value gap',
         exit_policy='CHHIRAG_STRUCTURAL_STOP_TIME', horizon=15, evidence=('CK-243', 'CK-251', 'CK-260'),
         precedence='the static 28% depth rule is the builder\'s; manual CK-285 says conventional ranges must not be hard filters'),
    make(TagWrap, teacher=TEACHER, setup_id='CHHIRAG_IPO_SETUP_TAG', tag='IPO_SETUP', intended_states=BOTH, breakout=False,
         params_status=MANUAL_PARAMS, mechanism='new listing near the base top: the pre-breakout approach to the pivot', exit_policy='CHHIRAG_STRUCTURAL_STOP_TIME',
         horizon=15, evidence=('CK-243', 'CK-259')),
    make(ArchWrap, teacher=TEACHER, setup_id='CHHIRAG_IPO_ARCH', archetype='IPO', intended_states=BOTH, breakout=True,
         params_status=MANUAL_PARAMS, mechanism='IPO base entry from the archetype engine (near the buy point, after the absorption test)',
         exit_policy='CHHIRAG_STRUCTURAL_STOP_TIME', horizon=10, evidence=('CK-243', 'CK-245', 'CK-258')),
    make(ArchWrap, teacher=TEACHER, setup_id='CHHIRAG_SNAPBACK_ARCH', archetype='STRETCH_SNAPBACK', intended_states=CHOP, breakout=False,
         params_status=MANUAL_PARAMS, mechanism='a stretched snapback after an intense selloff: a short-term bottom bounce, time-stopped',
         exit_policy='CHHIRAG_STRUCTURAL_STOP_TIME', horizon=3, evidence=('CK-122', 'PB-145')),
]
