"""W3 regime engine: ONE definition of the market state for monitor, setups and the snipe ledger
(design/W3_SPEC_REGIME_SNIPE_ENGINE_2026-10-26.md section 2).

  Universe (each day t)  20-session median turnover >= Rs 10 Cr (frame unit is Rs lakh, so >= 1000), close >= Rs 20,
                         not an ETF/fund: symbol not in NSE_ETF_list.csv AND the symbol's median daily (H-L)/C over the trailing
                         250 sessions up to t >= 0.004 (as-of; the previous whole-panel median was look-ahead, fixed 2026-11-01).
  IDX                    daily median return of that universe, each return clipped to +/-20%.  idx3 = IDX summed over 3 sessions.
  flush[t]               idx3[t] <= the 10th percentile of idx3 over the 250 PRIOR sessions (today excluded: past data only).
  State                  days since the latest flush day:  0 FLUSH | 1-2 STRIKE | 3-10 RECOVERY | else NORMAL.
  Context (never a gate) breadth % above SMA50, its 10-session slope, IDX level vs its 50-session mean, days since flush, flush depth.

Reference: the verified check script flush_lp_check.py. Differences are listed here so nothing is silent:
  * idx3 is NaN unless all three IDX days exist (the script's nansum turned missing days into 0.0 in the first 22 rows only).
  * a flush is judged only when >= 200 of the 250 prior idx3 values exist (the script had 238 at its first judged row).
  * the median-range ETF proxy is a static per-symbol classification over the frame passed in (as in the script). compute_regime()
    always uses the last MAX_ROWS sessions <= upto, so every caller that passes at least that many rows gets the same answer.

Fail-closed: missing frames, a missing ETF list, too few sessions, or no bar for `upto` -> state 'UNKNOWN' with a reason, never a default.
Frames: dict of float DataFrames (rows = session dates 'YYYY-MM-DD' ascending, columns = symbols) with keys close, high, low and
turnover_lacs (or turn). That is exactly what bhav_store.load_wide() returns; load_frames() reads only the tail of its memmaps."""
from __future__ import annotations

import csv
import os
import sys
import warnings
from bisect import bisect_right
from typing import NamedTuple, Optional

import numpy as np

H_ = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H_); SAT = os.path.dirname(WEB); KG = os.path.dirname(SAT)
if H_ not in sys.path: sys.path.insert(0, H_)
ETF_CSV = os.path.join(KG, 'NSE_ETF_list.csv')

DEFINITION = ('W3 regime v1: flush = 3-day IDX (daily median return, liquid non-ETF universe, clipped +/-20%) at or below the 10th percentile '
              'of the 250 prior sessions; FLUSH day 0, STRIKE days 1-2, RECOVERY days 3-10, else NORMAL')
LIQ_TURN_LAKH = 1000.0      # Rs 10 Cr in Rs lakh
LIQ_WINDOW = 20
MIN_CLOSE = 20.0
MIN_MED_RANGE = 0.004
RANGE_WINDOW = 250          # as-of ETF-proxy window: trailing sessions for the median daily range (one trading year)
RANGE_MIN_OBS = 20          # fewer valid ranges in the window -> not eligible
CLIP = 0.20
FLUSH_PCTL = 10.0
FLUSH_LOOKBACK = 250
FLUSH_FIRST_T = 260         # first row at which a flush is judged (script: range(260, n))
MIN_PRIOR_VALID = 200
RECOVERY_END = 10
MIN_ROWS = FLUSH_FIRST_T + RECOVERY_END + 1     # 271: enough rows to know whether any of the last 11 days was a flush
FIRST_VALID_T = MIN_ROWS - 1                    # first row index whose state is trusted
MAX_ROWS = 700              # compute_regime() window
LOAD_SESSIONS = 700
ER_N = 15                   # PROVISIONAL - untested: Kaufman efficiency-ratio window (sessions of change)
ER_TRENDING = 0.35          # PROVISIONAL - untested: marketEr15 at or above -> chopState TRENDING
ER_CHOP = 0.22              # PROVISIONAL - untested: marketEr15 below -> chopState CHOP (between the two: MIXED)
BREADTH_DEF = 'Percent of the liquid non-ETF universe closing above its own 50-session simple moving average'
SMA_LEN = 50
SMA_MIN_OBS = 45
STATES = ('FLUSH', 'STRIKE', 'RECOVERY', 'NORMAL')
SINCE_DEFAULT = '2015-01-01'    # the bhav_store memmap was built from here; a later `since` would force a rebuild


class RegimeInputError(Exception):
    """An input the engine needs is missing or unusable (callers turn this into state UNKNOWN + reason)."""


class Panel(NamedTuple):
    dates: list
    syms: np.ndarray
    close: np.ndarray
    high: np.ndarray
    low: np.ndarray
    turn: np.ndarray
    notetf: np.ndarray     # per symbol, WHOLE-PANEL (look-ahead): not in the ETF list and median daily range >= 0.4%.
                           # Kept for the testlab studies that read it as a 1-D vector. The regime labels do NOT use it.
    notetf_t: Optional[np.ndarray] = None   # (n x m) as-of eligibility: not in the ETF list and the trailing-RANGE_WINDOW
                                            # median daily range >= 0.4% at that row (uses rows <= t only). Used by the labels.


def etf_symbols(path: Optional[str] = None):
    """Upper-case symbols of NSE_ETF_list.csv (first column), or None when the file is missing or empty."""
    p = path or ETF_CSV
    if not os.path.exists(p): return None
    out = set()
    with open(p, encoding='utf-8', errors='ignore', newline='') as fh:
        for r in csv.reader(fh):
            if r and r[0].strip(): out.add(r[0].strip().upper())
    out.discard('SYMBOL')
    return out or None


def _frame(frames, names):
    for nm in names:
        if nm in frames and frames[nm] is not None: return frames[nm]
    raise RegimeInputError(f'frames missing {names[0]}')


def panel(frames, upto: Optional[str] = None, etf=None, max_rows: Optional[int] = MAX_ROWS) -> Panel:
    """Numpy view of the frames: the last `max_rows` sessions <= upto (all when max_rows is None), all-NaN symbols dropped."""
    if not frames: raise RegimeInputError('no price frames')
    C = _frame(frames, ('close',)); Hh = _frame(frames, ('high',)); L = _frame(frames, ('low',)); T = _frame(frames, ('turnover_lacs', 'turn'))
    ix = [str(x)[:10] for x in C.index]
    if any(b <= a for a, b in zip(ix, ix[1:])): raise RegimeInputError('session dates are not strictly ascending')
    hi = bisect_right(ix, upto) if upto else len(ix)
    if hi == 0: raise RegimeInputError(f'no sessions up to {upto}')
    lo = max(0, hi - max_rows) if max_rows else 0

    def arr(df):
        return df.reindex(index=C.index, columns=C.columns).to_numpy(dtype='float64', copy=True)[lo:hi]
    c, h, l, t = arr(C), arr(Hh), arr(L), arr(T)
    keep = np.isfinite(c).any(axis=0)
    c, h, l, t = c[:, keep], h[:, keep], l[:, keep], t[:, keep]
    syms = np.array([str(s) for s in C.columns], dtype=object)[keep]
    if etf is None: etf = etf_symbols()
    if etf is None: raise RegimeInputError('NSE_ETF_list.csv missing or empty: the ETF exclusion cannot be applied')
    etf = {str(s).strip().upper() for s in etf}
    with np.errstate(all='ignore'), warnings.catch_warnings():
        warnings.simplefilter('ignore')
        medrng = np.nanmedian((h - l) / c, axis=0) if c.shape[0] else np.full(c.shape[1], np.nan)
    notetf = np.array([s.upper() not in etf for s in syms], dtype=bool) & (medrng >= MIN_MED_RANGE)
    notetf_t = _notetf_asof(c, h, l, syms, etf)
    return Panel(ix[lo:hi], syms, c, h, l, t, notetf, notetf_t)


def _notetf_asof(c, h, l, syms, etf) -> np.ndarray:
    """(n x m) bool: not an ETF AND the median daily (H-L)/C over the trailing RANGE_WINDOW rows <= t is >= MIN_MED_RANGE.
    A row with fewer than RANGE_MIN_OBS valid ranges is not eligible. Rows after t never enter the value at t."""
    import pandas as pd
    with np.errstate(all='ignore'), warnings.catch_warnings():
        warnings.simplefilter('ignore')
        rng = (h - l) / c
        trail = pd.DataFrame(rng).rolling(RANGE_WINDOW, min_periods=RANGE_MIN_OBS).median().to_numpy()
    not_etf = np.array([s.upper() not in etf for s in syms], dtype=bool)
    return not_etf[None, :] & np.isfinite(trail) & (trail >= MIN_MED_RANGE)


def liquid_row(p: Panel, t: int) -> np.ndarray:
    """Liquid, non-ETF universe at row t (bool per symbol). Every input is as-of row t."""
    lo = t - LIQ_WINDOW + 1
    if lo < 0: return np.zeros(len(p.syms), dtype=bool)
    ntf = p.notetf_t[t] if p.notetf_t is not None else p.notetf
    with np.errstate(all='ignore'), warnings.catch_warnings():
        warnings.simplefilter('ignore')
        med = np.nanmedian(p.turn[lo:t + 1], axis=0)
        return (med >= LIQ_TURN_LAKH) & (p.close[t] >= MIN_CLOSE) & ntf


def sma_at(C: np.ndarray, t: int, k: int = SMA_LEN, min_obs: int = SMA_MIN_OBS) -> np.ndarray:
    """k-session simple average of closes ending at row t (NaN when fewer than min_obs closes exist)."""
    m = C.shape[1]
    if t < k - 1: return np.full(m, np.nan)
    w = C[t - k + 1:t + 1]
    with np.errstate(all='ignore'), warnings.catch_warnings():
        warnings.simplefilter('ignore')
        s = np.nanmean(w, axis=0)
    s[np.isfinite(w).sum(axis=0) < min_obs] = np.nan
    return s


def breadth_at(C: np.ndarray, liq: np.ndarray, t: int):
    """% of the liquid universe closing above its own 50-session average at row t (None when it cannot be measured)."""
    s = sma_at(C, t)
    ok = liq & np.isfinite(s) & np.isfinite(C[t])
    return float(100.0 * (C[t][ok] > s[ok]).mean()) if ok.any() else None


def state_from_days(d) -> str:
    """Regime state from days since the latest flush day (None/negative = no flush seen in the window)."""
    if d is None or d < 0: return 'NORMAL'
    if d == 0: return 'FLUSH'
    if d <= 2: return 'STRIKE'
    if d <= RECOVERY_END: return 'RECOVERY'
    return 'NORMAL'


def _core(p: Panel) -> dict:
    """Arrays: liq (n x m), idx, idx3, thr, flush, dsf. Every value at row t uses rows <= t only (notetf_t is as-of; see Panel)."""
    import pandas as pd
    C, T = p.close, p.turn
    n, m = C.shape
    with np.errstate(all='ignore'), warnings.catch_warnings():
        warnings.simplefilter('ignore')
        r1c = np.full((n, m), np.nan)
        if n > 1: r1c[1:] = np.clip(C[1:] / C[:-1] - 1.0, -CLIP, CLIP)
        medT = pd.DataFrame(T).rolling(LIQ_WINDOW, min_periods=1).median().to_numpy()
    liq = np.zeros((n, m), dtype=bool)
    if n >= LIQ_WINDOW:
        a = LIQ_WINDOW - 1
        ntf = p.notetf_t[a:] if p.notetf_t is not None else p.notetf[None, :]
        liq[a:] = (medT[a:] >= LIQ_TURN_LAKH) & (C[a:] >= MIN_CLOSE) & ntf
    idx = np.full(n, np.nan)
    for t in range(n):
        v = r1c[t][liq[t]]; v = v[~np.isnan(v)]
        if v.size: idx[t] = float(np.median(v))
    idx3 = np.full(n, np.nan)
    if n >= 3: idx3[2:] = idx[2:] + idx[1:-1] + idx[:-2]
    thr = np.full(n, np.nan); flush = np.zeros(n, dtype=bool)
    for t in range(FLUSH_FIRST_T, n):
        w = idx3[t - FLUSH_LOOKBACK:t]; w = w[~np.isnan(w)]        # prior sessions only: today (row t) is not in the window
        if w.size >= MIN_PRIOR_VALID:
            thr[t] = float(np.percentile(w, FLUSH_PCTL))
            flush[t] = bool(idx3[t] <= thr[t])                       # NaN -> False
    dsf = np.full(n, -1, dtype=int); last = None
    for t in range(n):
        if flush[t]: last = t
        dsf[t] = -1 if last is None else t - last
    return dict(liq=liq, idx=idx, idx3=idx3, thr=thr, flush=flush, dsf=dsf)


def _f(x, nd=2):
    return None if x is None or not np.isfinite(x) else round(float(x), nd)


def _label(state, d):
    if state == 'FLUSH': return 'FLUSH · selling climax in progress'
    if state in ('STRIKE', 'RECOVERY'): return f'{state} · day {d} after flush'
    if state == 'NORMAL': return 'NORMAL'
    return 'UNKNOWN'


def _row(p: Panel, core: dict, t: int, context: bool) -> dict:
    d = int(core['dsf'][t])
    missing = [k for k in ('idx', 'idx3', 'thr') if not np.isfinite(core[k][t])]
    known = t >= FIRST_VALID_T and not missing
    reason = (f'only {t + 1} sessions in the frame; a flush needs {MIN_ROWS}' if t < FIRST_VALID_T else
              ('non-finite regime inputs: ' + ', '.join(missing) if missing else None))
    state = state_from_days(d) if known else 'UNKNOWN'
    liq = core['liq'][t]
    row = dict(date=p.dates[t], state=state, reason=reason,
               daysSinceFlush=d if (known and d >= 0) else None, flush=bool(core['flush'][t]),
               idxPct=_f(core['idx'][t] * 100), idx3Pct=_f(core['idx3'][t] * 100), flushCutPct=_f(core['thr'][t] * 100),
               universe=int(liq.sum()))
    if known and context:
        row['context'] = _context(p, core, t)
    return row


def market_er15(idx: np.ndarray, lvl: np.ndarray, t: int, n: int = ER_N) -> Optional[float]:
    """Kaufman efficiency ratio of the cumulative IDX level over 15 sessions: net change / sum of absolute changes."""
    if t < n or lvl is None:
        return None
    net = abs(lvl[t] - lvl[t - n])
    diffs = np.abs(np.diff(lvl[t - n:t + 1]))
    tot = float(np.sum(diffs))
    return float(net / tot) if tot > 0 else 0.0


def chop_state(er: Optional[float]) -> Optional[str]:
    """Chop label from marketEr15: TRENDING >= 0.35, CHOP < 0.22, MIXED otherwise."""
    if er is None or not np.isfinite(er):
        return None
    if er >= ER_TRENDING:
        return 'TRENDING'
    if er < ER_CHOP:
        return 'CHOP'
    return 'MIXED'


def _context(p: Panel, core: dict, t: int) -> dict:
    C = p.close
    b0 = breadth_at(C, core['liq'][t], t)
    b10 = breadth_at(C, core['liq'][t - 10], t - 10) if t >= 10 else None
    lvl = np.cumprod(1.0 + np.where(np.isnan(core['idx']), 0.0, core['idx']))
    ratio = None
    if t >= SMA_LEN - 1:
        ratio = float(lvl[t] / lvl[t - SMA_LEN + 1:t + 1].mean() - 1.0)
    er = _f(market_er15(core["idx"], lvl, t), 3)
    return dict(breadthPct=_f(b0, 1), breadthDef=BREADTH_DEF,
                breadthAbove50Pct=_f(b0, 1), breadthSlope10d=_f(b0 - b10, 1) if b0 is not None and b10 is not None else None,
                idxVs50dmaPct=_f(ratio * 100) if ratio is not None else None,
                idxVs50dma=None if ratio is None else ('above' if ratio > 0 else 'below'),
                marketEr15=er, chopState=chop_state(er))


def _unknown(reason, asof=None) -> dict:
    return dict(asof=asof, state='UNKNOWN', reason=reason, label='UNKNOWN', daysSinceFlush=None, lastFlush=None, flushToday=False,
                idxPct=None, idx3Pct=None, flushCutPct=None, flushDepthPct=None, universe=None,
                breadthPct=None, breadthDef=BREADTH_DEF, context=None, rule=DEFINITION)


def compute_regime(frames, upto: Optional[str] = None, etf=None) -> dict:
    """Regime on the last session <= upto (latest when None). Always returns a dict; state is UNKNOWN with `reason` when it cannot be known."""
    try:
        p = panel(frames, upto=upto, etf=etf)
    except RegimeInputError as e:
        return _unknown(str(e))
    asof = p.dates[-1]
    if upto is not None and asof != upto: return _unknown(f'no bars for {upto} (latest {asof})', asof)
    n = len(p.dates)
    if n < MIN_ROWS: return _unknown(f'{n} sessions loaded; the flush rule needs {MIN_ROWS}', asof)
    core = _core(p); t = n - 1
    row = _row(p, core, t, True)
    d = row['daysSinceFlush']
    last = p.dates[t - d] if d is not None else None
    depth = None
    if d is not None:       # deepest 3-day IDX inside the latest run of consecutive flush days
        j = t - d; vals = []
        while j >= 0 and core['flush'][j]: vals.append(core['idx3'][j]); j -= 1
        depth = _f(min(vals) * 100) if vals else None
    b0 = breadth_at(p.close, core['liq'][t], t)
    row.update(asof=asof, lastFlush=last, flushToday=row.pop('flush'), flushDepthPct=depth,
               breadthPct=_f(b0, 1), breadthDef=BREADTH_DEF,
               label=_label(row['state'], d), rule=DEFINITION)
    row.pop('date', None)
    return row


def series_from_panel(p: Panel, since: Optional[str] = None, context: bool = False) -> list:
    """regime_series() on a panel that is already built (the backfill builds it once and scans the same rows)."""
    core = _core(p)
    return [_row(p, core, t, context) for t, d in enumerate(p.dates) if not since or d >= since]


def regime_series(frames, since: Optional[str] = None, upto: Optional[str] = None, etf=None, context: bool = False) -> list:
    """One dict per session (date, state, daysSinceFlush, flush, idxPct, idx3Pct, flushCutPct, universe[, context]) for backfills.
    Uses every row of the frame; rows before FIRST_VALID_T come back with state UNKNOWN. Raises RegimeInputError on bad input."""
    return series_from_panel(panel(frames, upto=upto, etf=etf, max_rows=None), since, context)


# ---------------------------------------------------------------- loading
def tail_frames(meta: dict, upto: Optional[str] = None, sessions: int = LOAD_SESSIONS) -> dict:
    """Read-only: the last `sessions` rows <= upto of the bhav_store memmaps (close/high/low/turnover_lacs), not the whole history."""
    import pandas as pd
    import bhav_store as BS
    dates, syms = meta['dates'], meta['symbols']; n, m = len(dates), len(syms)
    i1 = n if upto is None else bisect_right(dates, upto)
    i0 = max(0, i1 - sessions)
    out = {}
    for k in ('close', 'high', 'low', 'turnover_lacs'):
        mm = np.memmap(os.path.join(BS.WIDE_DIR, k + '.dat'), dtype='float64', mode='r', shape=(n, m))
        out[k] = pd.DataFrame(np.array(mm[i0:i1]), index=pd.Index(dates[i0:i1], name='date'), columns=pd.Index(syms, name='symbol'))
        del mm
    return out


def load_frames(upto: Optional[str] = None, sessions: int = LOAD_SESSIONS, refresh: bool = True) -> dict:
    """The sanctioned fast path: bhav_store's memmaps, tail only. With refresh=True a store that is behind the bhav files is first
    brought current through bhav_store.load_wide() (the same append the monitor already runs earlier in refresh_all); with
    refresh=False nothing is ever written."""
    import bhav_store as BS
    meta = BS._read_meta()
    if refresh and upto:
        since = meta['key'][0] if meta else SINCE_DEFAULT
        series = tuple(meta['key'][1]) if meta else ('EQ', 'BE')
        if meta is None or BS._missing(meta, since, upto, series) != []:
            BS.load_wide(since, upto, series); meta = BS._read_meta()
    if not meta: raise RegimeInputError('bhav_store has no wide store (tools/.bhav_wide/meta.json)')
    return tail_frames(meta, upto, sessions)
