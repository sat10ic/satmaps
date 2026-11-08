"""Teacher grading layer: the context and quality rules as graded checks (owner rule: grade and re-plan, never blanket-block).

Every fired teacher row gets grade = {score, passed, failed, missing, rules_passed, rules_failed, notes}. A check that cannot be computed
from the bars is 'missing' and is not counted. A failed check lowers the score; it does not drop the row.

Hard vetoes are a separate, short list (HARD_VETOES): only rules where the manual itself says never / avoid / do not. The dispatcher
applies them through the gates; they are not applied here.
"""
import datetime as dt
from teachers.base import vtail, vslice, vindex, _special_of  # special-session volume mask

import numpy as np

from teachers.base import adr_pct, dcr, ema, sma, vol_ratio

# ---------------------------------------------------------------------------------------------------------------- checks
# name -> (cited ledger rule ids, test(stock, market, signal) -> True | False | None)


def _c_within_20pct_52w_high(s, m, sig):
    if s.n < 200:
        return None
    return bool(s.c[-1] >= 0.8 * s.h[-252:].max())


def _c_doubled_from_low(s, m, sig):
    if s.n < 200:
        return None
    return bool(s.c[-1] >= 2.0 * s.l[-252:].min())


def _c_one_month_high_above_ma(s, m, sig):
    if s.n < 100:
        return None
    s50, s100 = sma(s.c, 50)[-1], sma(s.c, 100)[-1]
    return bool(s.c[-1] >= s.h[-22:-1].max() and s.c[-1] > s50 and s.c[-1] > s100)


def _c_rs_on_red_market_days(s, m, sig):
    mk = (m.raw or {}).get('mkt_ret') or {}
    if not mk or s.n < 22:
        return None
    rets, mrets = [], []
    for i in range(s.n - 20, s.n):
        d = s.dates[i]
        if d in mk and mk[d] < 0:
            rets.append(s.c[i] / s.c[i - 1] - 1)
            mrets.append(mk[d])
    if not rets:
        return None                      # no red market day in the window: nothing to grade
    return bool(np.mean(rets) > np.mean(mrets))


def _weekly_closes(s):
    out = {}
    for d, c in zip(s.dates, s.c):
        y, w, _ = dt.date.fromisoformat(d[:10]).isocalendar()
        out[(y, w)] = c                  # last close of each ISO week wins
    return list(out.values())


def _c_weekly_chart(s, m, sig):
    wk = _weekly_closes(s)
    if len(wk) < 12:
        return None
    return bool(wk[-1] >= sma(np.asarray(wk), 10)[-1])


def _c_trend_established(s, m, sig):
    if s.n < 200:
        return None
    s50, s200 = sma(s.c, 50)[-1], sma(s.c, 200)[-1]
    return bool(s.c[-1] > s50 > s200)


def _c_force_before_consolidation(s, m, sig):
    if s.n < 60:
        return None
    force = (s.h[-51:-11].max() / s.l[-51:-11].min() - 1) * 100
    return bool(force >= 25.0)


def _c_tight_last_five(s, m, sig):
    adr = adr_pct(s.h, s.l, 20, end=s.n - 1)
    if adr is None or s.n < 25:
        return None
    rng = np.mean((s.h[-6:-1] - s.l[-6:-1]) / s.c[-6:-1]) * 100
    return bool(rng <= 0.8 * adr)


def _c_volume_dry_up_before_break(s, m, sig):
    if s.n < 30:
        return None
    return bool(vtail(s, s.n - 1, 5) <= vtail(s, s.n - 6, 20))


def _c_strong_close(s, m, sig):
    if s.n < 2:
        return None
    return bool(dcr(s.o, s.h, s.l, s.c) >= 0.5)


def _c_volume_on_break(s, m, sig):
    vr = vol_ratio(s.v, special=_special_of(s))
    return None if vr is None else bool(vr >= 1.0)


def _c_not_extended_from_50ema(s, m, sig):
    if s.n < 60:
        return None
    e50 = ema(s.c, 50)[-1]
    return bool((s.c[-1] / e50 - 1) * 100 <= 12.0)


def _c_flat_base_narrow(s, m, sig):
    if s.n < 40:
        return None
    hi, lo = s.h[-21:-1].max(), s.l[-21:-1].min()
    return bool((hi - lo) / hi * 100 <= 15.0)


def _c_gap_meaningful(s, m, sig):
    if s.n < 3:
        return None
    return bool((s.o[-1] / s.c[-2] - 1) * 100 >= 2.5)


def _c_umang_inside_bar_break(s, m, sig):
    """Partial UM-061: score only a single inside-bar break; other listed compression branches remain unimplemented.

    Reuse the canonical strict inside-day geometry from features.compression. A missing prior inside bar is not a failure because the
    manual also allows double-inside, mini-coil, or VCP branches that this check does not evaluate.
    """
    if s.n < 3:
        return None
    from features import Hist, compression

    returns = [None]
    for i in range(1, s.n):
        prev, close = s.c[i - 1], s.c[i]
        if prev is None or close is None or not np.isfinite(prev) or not np.isfinite(close) or prev <= 0:
            returns.append(None)
        else:
            returns.append(close / prev - 1)
    hist = Hist(s.o, s.h, s.l, s.c, s.v, returns)
    inside = compression(hist, s.n - 2)[3]
    if inside is not True or not hist.present(s.n - 1):
        return None
    return bool(hist.h[-1] > hist.h[-2])


CHECKS = {
    'WITHIN_20PCT_52W_HIGH': (('MA-007',), _c_within_20pct_52w_high),
    'DOUBLED_FROM_52W_LOW': (('MA-008',), _c_doubled_from_low),
    'ONE_MONTH_HIGH_ABOVE_MA50_MA100': (('MA-009',), _c_one_month_high_above_ma),
    'RS_ON_RED_MARKET_DAYS': (('MA-011',), _c_rs_on_red_market_days),
    'WEEKLY_CHART_ABOVE_10W': (('MA-014',), _c_weekly_chart),
    'ESTABLISHED_UPTREND': (('MA-051', 'SK-017'), _c_trend_established),
    'FORCE_BEFORE_CONSOLIDATION': (('MA-048', 'MA-176'), _c_force_before_consolidation),
    'TIGHT_LAST_FIVE_SESSIONS': (('MA-049', 'SK-024', 'CK-057'), _c_tight_last_five),
    'VOLUME_DRY_UP_BEFORE_BREAK': (('CK-057', 'MA-050'), _c_volume_dry_up_before_break),
    'CLOSE_IN_UPPER_HALF': (('CK-083',), _c_strong_close),
    'VOLUME_ON_BREAK_AT_LEAST_AVG': (('CK-083', 'MA-048'), _c_volume_on_break),
    'NOT_EXTENDED_FROM_50EMA': (('PB-152',), _c_not_extended_from_50ema),
    'FLAT_BASE_NARROW_RANGE': (('CK-074', 'PB-092'), _c_flat_base_narrow),
    'GAP_AT_LEAST_2_5PCT': (('UM-052',), _c_gap_meaningful),
    'UMANG_INSIDE_BAR_BREAK': (('UM-061',), _c_umang_inside_bar_break),
}


def _liquidity(s, m, sig):
    return None if s.adtv_cr is None else s.adtv_cr >= 1.0


def _no_chase(s, m, sig):
    return None if s.n < 6 else bool(s.c[-1] / s.c[-5] < 1.2)


def _stop_noise(s, m, sig):
    """MA-179 step 2 (manual): 'normal stock noise smaller than stop distance? no = stop too tight'. Noise proxy = 20-day ADR %.
    A stop narrower than 1 x ADR fails. A wide stop passes: its cost is position size, handled in pe_survival.size_entry, not a grade."""
    adr = adr_pct(s.h, s.l, 20, end=s.n - 1)
    if adr is None or sig is None or sig.trigger is None or sig.stop is None or sig.trigger <= 0:
        return None
    return (sig.trigger - sig.stop) / sig.trigger * 100 >= adr


def _rejection_candle(s, m, sig):
    if s.n < 3:
        return None
    o, h, l, c = s.o, s.h, s.l, s.c
    body = abs(c[-1] - o[-1])
    tail = min(o[-1], c[-1]) - l[-1]
    # Provisional thresholds for the manual's approximate candle families.
    pin = c[-1] > o[-1] and tail > 0 and (tail >= 3 * body or tail / c[-1] >= .05)
    engulf = c[-2] < o[-2] and c[-1] > o[-1] and o[-1] <= c[-2] and c[-1] >= o[-2]
    tweezers = c[-2] < o[-2] and c[-1] > o[-1] and abs(l[-1] / l[-2] - 1) <= .005
    star = c[-3] < o[-3] and abs(c[-2] - o[-2]) <= .3 * abs(c[-3] - o[-3]) and c[-1] > o[-1] and c[-1] >= (o[-3] + c[-3]) / 2
    return bool(pin or engulf or tweezers or star)


CHECKS.update({
    'LIQUIDITY_FLOOR': (('CK-039', 'CK-040', 'MA-005', 'MA-175'), _liquidity),
    'NO_CHASE_FOUR_DAY_RUN': (('MA-062', 'PB-254'), _no_chase),
    'STOP_WIDTH_VALIDITY': (('MA-179',), _stop_noise),
    'REJECTION_CANDLE': (('SK-089',), _rejection_candle),
})
UNIVERSAL_CHECKS = ['LIQUIDITY_FLOOR', 'NO_CHASE_FOUR_DAY_RUN', 'STOP_WIDTH_VALIDITY']
UNIVERSAL_NOTES = {
    'LIQUIDITY_FLOOR': 'turnover floor and exit-route liquidity (CK-039 Rs 1 Cr reference, CK-040 exit route); graded, never a veto',
    'NO_CHASE_FOUR_DAY_RUN': 'late-entry check: fails after a 20% four-session run (MA-062 manual example, PB-254 FOMO guard); graded',
    'STOP_WIDTH_VALIDITY': 'MA-179 too-tight test: fails a stop narrower than 1 x ADR; a wide stop is a size issue, not a grade',
}

# per-teacher graded checks (each teacher's own context / quality rules)
TEACHER_CHECKS = {
    'MANAS': ['WITHIN_20PCT_52W_HIGH', 'DOUBLED_FROM_52W_LOW', 'ONE_MONTH_HIGH_ABOVE_MA50_MA100', 'RS_ON_RED_MARKET_DAYS',
              'WEEKLY_CHART_ABOVE_10W', 'ESTABLISHED_UPTREND', 'FORCE_BEFORE_CONSOLIDATION', 'TIGHT_LAST_FIVE_SESSIONS',
              'VOLUME_DRY_UP_BEFORE_BREAK', 'CLOSE_IN_UPPER_HALF', 'VOLUME_ON_BREAK_AT_LEAST_AVG', 'NOT_EXTENDED_FROM_50EMA'],
    'UMANG': ['GAP_AT_LEAST_2_5PCT', 'CLOSE_IN_UPPER_HALF', 'VOLUME_ON_BREAK_AT_LEAST_AVG', 'NOT_EXTENDED_FROM_50EMA',
              'ESTABLISHED_UPTREND', 'UMANG_INSIDE_BAR_BREAK'],
    'SAKATA_DALTON': ['ESTABLISHED_UPTREND', 'TIGHT_LAST_FIVE_SESSIONS', 'VOLUME_DRY_UP_BEFORE_BREAK', 'CLOSE_IN_UPPER_HALF',
                      'VOLUME_ON_BREAK_AT_LEAST_AVG'],
    'CHHIRAG': ['VOLUME_DRY_UP_BEFORE_BREAK', 'TIGHT_LAST_FIVE_SESSIONS', 'CLOSE_IN_UPPER_HALF', 'ESTABLISHED_UPTREND',
                'FLAT_BASE_NARROW_RANGE', 'NOT_EXTENDED_FROM_50EMA', 'WITHIN_20PCT_52W_HIGH'],
    'SHARED': ['ESTABLISHED_UPTREND', 'TIGHT_LAST_FIVE_SESSIONS', 'CLOSE_IN_UPPER_HALF'],
}

# Hard vetoes: only where the manual itself says never / avoid / do not. None qualifies today (orchestrator ruling 2026-11-01):
#   MA-062 'Do not buy after ... a 20% four-day run' is a manual example inside a list, and the ruling makes it a grade component.
#   MA-179 'no noise figure' (the test is graded, the threshold is ours).  PB-254 'is wrong' is a judgement, not a never.
#   CK-039 'Liquidity floor examples (not universal)'.  Add an entry here only with the quoted rule text in a comment.
HARD_VETOES = {}
# Rules cited by the grading layer, used by the coverage map
GRADE_RULES = {rid: name for name, (rids, _fn) in CHECKS.items() for rid in rids}


def grade(teacher: str, s, m, sig) -> dict:
    """Run this teacher's checks on the stock as it stands today. Returns the grade block for the fired row."""
    passed, failed, missing = [], [], []
    rules_passed, rules_failed = set(), set()
    candle_checks = ['REJECTION_CANDLE'] if getattr(sig, 'setup_id', None) in ('SAKATA_SHAKEOUT_RECLAIM', 'SAKATA_FLUSH_RECLAIM') else []
    for name in TEACHER_CHECKS.get(teacher, []) + UNIVERSAL_CHECKS + candle_checks:
        rids, fn = CHECKS[name]
        try:
            res = fn(s, m, sig)
        except (IndexError, ValueError, ZeroDivisionError):
            res = None
        if res is None:
            missing.append(name)
        elif res:
            passed.append(name)
            rules_passed.update(rids)
        else:
            failed.append(name)
            rules_failed.update(rids)
    graded = len(passed) + len(failed)
    # rules cited only by checks that could not be computed: reported, never counted as passed evidence
    rules_missing = sorted({rid for name in missing for rid in CHECKS[name][0]} - rules_passed - rules_failed)
    return dict(score=round(len(passed) / graded, 2) if graded else None, passed=passed, failed=failed, missing=missing,
                rules_passed=sorted(rules_passed - rules_failed), rules_failed=sorted(rules_failed), rules_missing=rules_missing,
                notes=f'{graded} checks graded, {len(missing)} not computable; failed: {", ".join(failed) or "none"}')
