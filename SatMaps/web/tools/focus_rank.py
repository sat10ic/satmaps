"""Shared stock quality, execution readiness, and source-faithful volume features."""
import math
from datetime import date
from numbers import Real

OK = ('Breakout today', 'Trigger tomorrow', 'Tightening', 'Forming')
ADR_EXPANSION_MIN = 1.5   # PROVISIONAL - untested: ADRMAX / ADR20; today's ADR must sit under two thirds of the stock's own max
ADRMAX_FLOOR = 6.0        # label boundary only (a profile word on the card), never a reject
STRAIGHTNESS_FLOOR = 0.314   # label boundary only (smooth / choppy) and a soft score input - never a reject (wave 2d)
MIN_PATH_CHANGES = 20
MAX_PATH_CHANGES = 60
TIGHT_CLOSE_MIN = 3
TIGHT_CLOSE_MAX = 15
TIGHT_PCT = 1.5
TIGHT_ADR = 0.6

def finite_number(value):
    return not isinstance(value, bool) and isinstance(value, Real) and math.isfinite(float(value))

def json_safe_metric(value):
    """Keep rejected malformed diagnostics serializable without leaking NaN/Infinity."""
    if isinstance(value, dict):
        return {str(k): json_safe_metric(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe_metric(v) for v in value]
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return value
    if isinstance(value, Real):
        return float(value) if math.isfinite(float(value)) else None
    return None

def validate_daily_history(rows, expected_dates=None):
    """Validate OHLCV and ordered exchange-session coverage before selection."""
    if not isinstance(rows, (list, tuple)) or not rows:
        return dict(valid=False, reason='daily history is empty')
    dates = []
    for row in rows:
        if not isinstance(row, dict) or not row.get('d'):
            return dict(valid=False, reason='daily bar is missing its session date')
        try:
            d = date.fromisoformat(str(row['d'])[:10]).isoformat()
        except (TypeError, ValueError):
            return dict(valid=False, reason='daily bar has an invalid session date')
        dates.append(d)
        vals = [row.get(k) for k in ('o', 'h', 'l', 'c', 'v')]
        if any(not finite_number(v) for v in vals):
            return dict(valid=False, reason='OHLCV contains a missing or non-finite value')
        o, h, l, c, v = vals
        if min(o, h, l, c) <= 0 or v < 0 or l > min(o, c) or h < max(o, c) or l > h:
            return dict(valid=False, reason='OHLCV values violate positive-price or candle bounds')
    if any(a >= b for a, b in zip(dates, dates[1:])):
        return dict(valid=False, reason='daily sessions are duplicated or out of order')
    if expected_dates is not None and dates != [str(d)[:10] for d in expected_dates]:
        return dict(valid=False, reason='daily bars do not cover the expected exchange sessions')
    return dict(valid=True, reason=None, count=len(dates), first=dates[0], last=dates[-1])

def path_linearity(closes, max_changes=MAX_PATH_CHANGES, min_changes=MIN_PATH_CHANGES):
    """Net positive close move divided by total absolute close movement."""
    if not isinstance(closes, (list, tuple)) or any(
        not finite_number(x) or x <= 0
        for x in closes
    ):
        return dict(status='UNKNOWN', window=0, ratio=None, positive=None)
    n = min(max_changes, len(closes) - 1)
    if n < min_changes:
        return dict(status='UNKNOWN', window=max(0, n), ratio=None, positive=None)
    path = closes[-n - 1:]
    net = path[-1] - path[0]
    total = sum(abs(b - a) for a, b in zip(path, path[1:]))
    if total <= 0:
        return dict(status='UNKNOWN', window=n, ratio=None, positive=None)
    return dict(status='KNOWN', window=n, ratio=net / total, positive=net > 0)

def path_label(path):
    """Descriptive label for the rolling path efficiency: smooth (net-up and at or above the floor), choppy, or unknown.

    A label and a soft score input only. The 0.314 floor used to hard-reject; on 26-Oct that left about 1% of names
    standing and PETRONET failed it on every session of 2026, so it no longer gates anything.
    """
    if not isinstance(path, dict): return 'unknown'
    ratio, window = path.get('ratio'), path.get('window')
    if (path.get('status') == 'KNOWN' and finite_number(ratio) and -1 <= ratio <= 1
            and finite_number(window) and float(window).is_integer()   # json_safe_metric turns window 60 into 60.0 in the stored metrics
            and MIN_PATH_CHANGES <= window <= MAX_PATH_CHANGES and isinstance(path.get('positive'), bool)):
        return 'smooth' if path['positive'] and ratio >= STRAIGHTNESS_FLOOR else 'choppy'
    return 'unknown'

def tight_close_run(closes, adr):
    """Apply Leaders' rolling close-range tolerance to up to its 15-close window."""
    if not isinstance(closes, (list, tuple)) or len(closes) < TIGHT_CLOSE_MIN:
        return dict(status='UNKNOWN', run=None, tolerance=None, window=0)
    if not finite_number(adr) or adr <= 0:
        return dict(status='UNKNOWN', run=None, tolerance=None, window=0)
    tol = max(TIGHT_PCT, TIGHT_ADR * adr)
    run = 0
    for n in range(1, min(TIGHT_CLOSE_MAX, len(closes)) + 1):
        sample = closes[-n:]
        if any(not finite_number(x) or x <= 0 for x in sample):
            return dict(status='UNKNOWN', run=None, tolerance=tol, window=n)
        if (max(sample) - min(sample)) / min(sample) * 100 <= tol:
            run = n
        else:
            break
    return dict(status='KNOWN', run=run, tolerance=tol, window=min(TIGHT_CLOSE_MAX, len(closes)))

def adr_expansion(adrmax, adr20):
    """ADRMAX / ADR20: how far today's range capacity sits above the stock's own best day. None when either side is missing."""
    if not (finite_number(adrmax) and finite_number(adr20)) or adr20 <= 0 or adrmax <= 0:
        return None
    return adrmax / adr20

def adr_profile(adrmax):
    """The ADR level as a size/profile label, never a pass/fail: wide-range names are simply sized down."""
    if not finite_number(adrmax):
        return None
    return 'wide-range' if adrmax >= ADRMAX_FLOOR else 'normal-range'

def quality_decision(row):
    """Fail-closed stock-quality decision; source freshness is required."""
    failed, unknown, reasons = [], [], []
    if row.get('sourceCurrent') is not True:
        unknown.append('current source session is missing or mismatched')
    adrmax = row.get('adrmax')
    adr20 = row.get('adr20') if finite_number(row.get('adr20')) else row.get('adr')
    expansion = adr_expansion(adrmax, adr20)
    if not finite_number(adrmax):
        unknown.append('ADRMAX is unavailable for the current session')
    elif expansion is None:
        unknown.append('ADR today is unavailable, so ADR expansion cannot be judged')
    elif expansion < ADR_EXPANSION_MIN:
        failed.append(f"ADRMAX {adrmax:g}% is only {expansion:.2f}x today's ADR20 {adr20:g}% "
                      f"(floor {ADR_EXPANSION_MIN:g}x): the stock is already at its usual heat")
    path = row.get('efficiency') or path_linearity(row.get('closes'))
    if not isinstance(path, dict): path = dict(status='UNKNOWN', window=0, ratio=None, positive=None)
    ratio = path.get('ratio')
    path_window = path.get('window')
    path_state = path_label(path)
    # wave 2d: path efficiency is a descriptive label (smooth / choppy) and a soft score input (trendBeta pillar),
    # never a failed or unknown reason. The prior-impulse ER (build_setups impulseEfficiency) is emit-only; no gate exists for it.
    tight = row.get('tightness') or tight_close_run(row.get('tightCloses', row.get('closes')), row.get('adr'))
    if not isinstance(tight, dict): tight = dict(status='UNKNOWN', run=None, tolerance=None, window=0)
    tight_run = tight.get('run')
    tight_valid = (tight.get('status') == 'KNOWN' and isinstance(tight_run, int)
                   and not isinstance(tight_run, bool) and 0 <= tight_run <= TIGHT_CLOSE_MAX
                   and finite_number(tight.get('tolerance')) and tight['tolerance'] > 0)
    if not tight_valid:
        unknown.append('current-base tightness is unavailable')
    elif tight_run < TIGHT_CLOSE_MIN:
        failed.append(f"current base has {tight_run} consecutive tight closes; needs {TIGHT_CLOSE_MIN}")
    raw_events = row.get('volumeEvents')
    if raw_events is None or row.get('volumeCoverage') is not True:
        unknown.append('historical participation volume coverage is unavailable')
        events = []
    else:
        events = [e for e in raw_events if isinstance(e, dict)
                  and e.get('type') in ('bullPP', 'HVY252', 'HVQ63', 'HVE')
                  and isinstance(e.get('d'), str)
                  and (e.get('type') != 'HVE' or row.get('lifetimeCoverage') is True)]
    if raw_events is not None and row.get('volumeCoverage') is True and not events:
        failed.append('no bullish pocket pivot, rolling 252-session high, or rolling 63-session high in the last 60 sessions')
    elif events:
        reasons.append('historical participation: ' + ', '.join(
            f"{e['type']} {e['d']}" for e in events))
    reasons = failed + unknown + reasons
    status = 'REJECTED' if failed else 'UNKNOWN' if unknown else 'QUALIFIED'
    if expansion is not None and expansion >= ADR_EXPANSION_MIN:
        reasons.append(f"ADR expansion {expansion:.2f}x meets {ADR_EXPANSION_MIN:g}x; ADRMAX {adrmax:g}% is a "
                       f"{adr_profile(adrmax)} label, not a gate")
    if path_state != 'unknown':
        reasons.append(f"path efficiency label: {path_state} ({ratio:.3f} over {path_window} changes; a label, not a gate)")
    if tight_valid and tight_run >= TIGHT_CLOSE_MIN:
        reasons.append(f"current base has {tight_run} consecutive tight closes within {tight['tolerance']:.1f}%")
    return dict(status=status, eligible=status == 'QUALIFIED', reasons=reasons,
                metrics=dict(adrmax=adrmax if finite_number(adrmax) else None,
                             adr20=adr20 if finite_number(adr20) else None,
                             adrExpansion=round(expansion, 3) if expansion is not None else None,
                             adrProfile=adr_profile(adrmax),
                             efficiency=json_safe_metric(path), pathEfficiency=path_state, tightness=json_safe_metric(tight),
                             volumeEvents=events or [], volumeCoverage=row.get('volumeCoverage') is True,
                             volumeEventDates=sorted({e['d'] for e in events or []}),
                             sourceSession=row.get('sourceSession'),
                             unsupportedVolumeLabels={'HVO': 'no authoritative acronym mapping',
                                                      'HVIPO': 'full listing history unavailable',
                                                      'HVE': 'full lifetime coverage unproven'}))

def selection_decision(row):
    quality = quality_decision(row)
    execution_reasons = []
    status = row.get('status')
    if status not in OK or row.get('light') != 'READY': execution_reasons.append('setup is not execution-ready')
    rr = row.get('rr')
    if not finite_number(rr) or rr <= 0: execution_reasons.append('reward:risk is unavailable')
    cushion = row.get('cushion')
    if not finite_number(cushion) or cushion < 0.5:
        execution_reasons.append('room to stop is below 0.5 normal days or unknown')
    stop_adr = row.get('stopAdr')
    if not finite_number(stop_adr) or not 0 < stop_adr <= 1.5:
        execution_reasons.append('planned stop exceeds 1.5 normal days or is unknown')
    execution = dict(status='READY' if not execution_reasons else 'WATCH', reasons=execution_reasons)
    overall = quality['status'] if quality['status'] != 'QUALIFIED' else execution['status']
    return dict(status=overall, eligible=quality['eligible'] and execution['status'] == 'READY',
                reasons=quality['reasons'] + execution_reasons, quality=quality, execution=execution)

def simple_volume_history(rows, average_length=50, pocket_pivot_lookback=10,
                          dry_fraction=0.20, blue_streak_length=2):
    """Reproduce `40_volume/simple vol.txt` for ordered {d,o,c,v} bars.

    The Pine SMA includes the current bar and is unavailable before a full
    window. Pocket pivots compare against opposite-direction bars in the
    preceding lookback only. Return raw event flags even when dry coloring
    would take precedence in the indicator.
    """
    if average_length < 2 or pocket_pivot_lookback < 2 or blue_streak_length < 1:
        raise ValueError('volume indicator lengths are outside their allowed minimums')
    valid = validate_daily_history(rows)
    if not valid['valid']:
        raise ValueError(valid['reason'])
    bars = []
    for row in rows:
        if not isinstance(row, dict) or not row.get('d'):
            raise ValueError('each volume bar needs date, open, close, and volume')
        values = [row.get(k) for k in ('o', 'c', 'v')]
        if any(not finite_number(v) for v in values):
            raise ValueError('volume bar prices and volume must be finite numbers')
        o, c, v = values
        if v < 0:
            raise ValueError('volume cannot be negative')
        bars.append((row['d'], o, c, v))

    out = []
    for i, (day, open_, close, volume) in enumerate(bars):
        up = close >= open_ if i == 0 else close > bars[i - 1][2]
        down = close < open_ if i == 0 else close < bars[i - 1][2]
        prev = bars[max(0, i - pocket_pivot_lookback):i]
        down_vols = [b[3] for j, b in enumerate(prev, start=max(0, i - pocket_pivot_lookback))
                     if (b[2] < b[1] if j == 0 else b[2] < bars[j - 1][2])]
        up_vols = [b[3] for j, b in enumerate(prev, start=max(0, i - pocket_pivot_lookback))
                   if (b[2] >= b[1] if j == 0 else b[2] > bars[j - 1][2])]
        bull = up and bool(down_vols) and volume > max(down_vols)
        bear = down and bool(up_vols) and volume > max(up_vols)
        sample = bars[max(0, i - average_length + 1):i + 1]
        avg = sum(b[3] for b in sample) / average_length if len(sample) == average_length else None
        dry = avg is not None and avg > 0 and volume <= avg * dry_fraction
        out.append(dict(d=day, up=up, down=down, avg50=avg,
                        bullPP=bull, bearPP=bear, dry=dry,
                        highUp=up and avg is not None and volume > avg,
                        highDown=down and avg is not None and volume > avg,
                        blueStreak=False))
    for i, snap in enumerate(out):
        start = i - blue_streak_length + 1
        snap['blueStreak'] = start >= 0 and all(out[j]['bullPP'] for j in range(start, i + 1))
    return out

def high_volume_history(rows, history_complete=False, yearly_window=252, quarterly_window=63):
    """Source-faithful HVE/HVY/HVQ hierarchy; HVE needs proven full history.

    These markers use close > open as their up-day test, distinct from local
    Simple Vol's previous-close direction. Full rolling windows are required
    for HVY/HVQ; inclusive ties take the highest applicable tier once.
    """
    valid = validate_daily_history(rows)
    if not valid['valid']:
        raise ValueError(valid['reason'])
    bars = []
    for row in rows:
        if not isinstance(row, dict) or not row.get('d'):
            raise ValueError('each high-volume bar needs date, open, close, and volume')
        values = [row.get(k) for k in ('o', 'c', 'v')]
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in values):
            raise ValueError('high-volume prices and volume must be finite numbers')
        if values[2] < 0:
            raise ValueError('volume cannot be negative')
        bars.append((row['d'], values[0], values[1], values[2]))
    out = []
    for i, (day, open_, close, volume) in enumerate(bars):
        label = None
        if volume > 0 and close > open_:
            if history_complete and (i == 0 or volume >= max(b[3] for b in bars[:i])):
                label = 'HVE'
            elif i + 1 >= yearly_window and volume >= max(b[3] for b in bars[i - yearly_window + 1:i + 1]):
                label = 'HVY252'
            elif i + 1 >= quarterly_window and volume >= max(b[3] for b in bars[i - quarterly_window + 1:i + 1]):
                label = 'HVQ63'
        out.append(dict(d=day, label=label, basis='close>open'))
    return out

def row_room_r(row):
    """First-obstacle room in R from a build_setups focus row; open sky counts as unbounded room, an unknown one as 0."""
    room = row.get('room')
    if isinstance(room, dict):
        value = room.get('firstSupplyR')
        return float('inf') if room.get('openSky') else (value if finite_number(value) else 0.0)
    return room if finite_number(room) else 0.0

def row_alpha_rank(row):
    """shared_selection alphaRankScore when build_setups attached the soft margin, else 0."""
    soft = row.get('softMargin') or {}
    value = (soft.get('pillars') or {}).get('alphaRankScore')
    return value if finite_number(value) else 0.0

def focus_order(rows, cap):
    """Ready, eligible rows: shared_selection's alpha rank first, then clear air above the entry, then the old tie-breakers."""
    elig = [r for r in rows if (r.get('selection') or {}).get('status') == 'READY'
            and (r.get('selection') or {}).get('eligible') is True]
    elig.sort(key=lambda r: r.get('s') or '')
    elig.sort(key=lambda r: (
        row_alpha_rank(r),
        row_room_r(r),
        r.get('adrmax') or 0,
        (((r.get('selection') or {}).get('quality') or {}).get('metrics') or {}).get('efficiency', {}).get('ratio') or 0,
        bool((((r.get('selection') or {}).get('quality') or {}).get('metrics') or {}).get('volumeEvents')),
        (((r.get('selection') or {}).get('quality') or {}).get('metrics') or {}).get('tightness', {}).get('run') or 0,
        r.get('themeSeg') or 0,
        r.get('score') or 0,
        min(r['rr'], 10),
    ), reverse=True)
    return [r['s'] for r in elig[:cap]]
