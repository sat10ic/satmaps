"""PE_KALMAN: 2D local-linear-trend Kalman filter over daily closes (level L_t, velocity T_t).

Source: design/research/POLYMORPHIC_ENGINE_ARCHITECTURE_SOURCE_2026-11-01.md section 4 (state-space filter and its four primitives)
and section 8.2 (gap and chop failure modes, and the re-initialisation resolution).

Model and choices (all PROVISIONAL, untested against outcomes):
- Units: natural log of the close. A 5% move means the same thing in every stock, Q and R are scale-free, and the residual
  z = (log close - L) / sqrt(P_L) is dimensionless. L and the trail are returned in rupees (exp); T is log change per session.
- State x = [L, T], F = [[1, 1], [0, 1]], H = [1, 0], Q = diag(Q_L, Q_T), scalar measurement noise R.
- Filtering only. Each session uses bars up to and including itself. There is no smoothing pass.
- Noise adaptation: Myers-Tapley covariance matching over the last N = 10 sessions. Re-init sessions and missing bars carry
  zero weight. The adaptive values are clamped to [0.1, 100] x prior, and they replace the priors only once at least
  N // 2 valid innovations sit in the window (a stock with holes gets the priors on the early days).
- Re-init: the first bar of a series, a results reaction session (results_backfill.jsonl, published_at at or before that
  session's 15:30 IST close, so an after-hours filing reacts the next session), and any session whose open gap
  |open / prev_close - 1| >= 5%. Re-init sets L = log(AVG_PRICE) (log close if AVG is missing), T = 0, P = diag(wide, wide),
  and then assimilates that session's close. This removes the multi-day lag of section 8.2.
- Velocity significance: T / sqrt(P_T) > k_sig. Non-chasing gate: T > 0 and z in [-0.5, +0.5] (z uses the posterior L and
  sqrt(P_L), as the architecture doc specifies).
- Trail: L - k_eff * sqrt(P_L) in log space, then exp. k_eff moves linearly from k_tight (T flat or negative) to k_trail
  (t-stat at or above k_sig), so the trail tightens as velocity goes to zero.

Public API:
    kalman_series(bars, cfg) -> dict of arrays (shape (n,) for 1-D input, (n, m) for m series)
    kalman_at(bars, t, cfg)  -> dict of the values at session t, using only bars up to t
    build(session, out, write, cfg) -> nightly web/public/data/kalman.json for the liquid universe
Run: python web/tools/kalman.py [--session YYYY-MM-DD] [--out PATH] [--no-write]
"""
from __future__ import annotations

import argparse
import bisect
import json
import os
import sys
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone

import numpy as np

SCHEMA = 'satmaps.kalman.v1'
IST = timezone(timedelta(hours=5, minutes=30))
SESSION_CLOSE = '15:30:00'
LOAD_SESSIONS = 330                 # same warm-up as features.py (250 + 20 + 45 + margin)

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_HERE))
RESULTS_PATH = os.path.join(_ROOT, 'design', 'data', 'feeds', 'results_backfill.jsonl')
OUT = os.path.join(_HERE, '..', 'public', 'data', 'kalman.json')

F_MAT = np.array([[1.0, 1.0], [0.0, 1.0]])
H_VEC = np.array([1.0, 0.0])


@dataclass(frozen=True)
class Cfg:
    R0: float = 1e-4                # measurement variance prior, log units (sd 1.0% per session)
    QL0: float = 1e-5               # level process variance prior (sd 0.32% per session)
    QT0: float = 1e-8               # slope process variance prior (sd 0.01% per session per session): "very low Q_T"
    n_adapt: int = 10               # Myers-Tapley window N
    min_valid: int = 5              # valid innovations in the window before adaptive values replace the priors
    clamp_lo: float = 0.1           # adaptive values stay within [clamp_lo, clamp_hi] x prior
    clamp_hi: float = 100.0
    P_L_wide: float = 0.10 ** 2     # re-init level variance (sd 10%)
    P_T_wide: float = 0.01 ** 2     # re-init slope variance (sd 1% per session)
    gap_thr: float = 0.05           # |open gap| that triggers a re-init
    reinit: bool = True             # False disables gap and results re-init (the first-bar cold start always runs)
    k_sig: float = 1.0              # velocity significance: T / sqrt(P_T) > k_sig
    k_trail: float = 2.0            # trail width (posterior sds) when the trend is significant
    k_tight: float = 0.5            # trail width (posterior sds) when velocity is flat or negative
    gate_z: float = 0.5             # non-chasing gate: |z| <= gate_z


def _core(y, o, prev, avg, rext, cfg: Cfg) -> dict:
    """Vectorised filter over m series. y = log close (NaN = no bar). o, prev, avg are prices (NaN allowed); rext is bool."""
    n, m = y.shape
    if prev is None:
        prev = np.full((n, m), np.nan)
        prev[1:] = y[:-1]
        prev = np.where(np.isfinite(prev), np.exp(prev), np.nan)     # prices, like the others
    with np.errstate(divide='ignore', invalid='ignore'):
        gap = o / prev - 1.0                                          # open-based gap only; no open -> no gap re-init
    gapflag = np.abs(gap) >= cfg.gap_thr                              # NaN compares False
    avg_ok = np.isfinite(avg) & (avg > 0)
    lvl = y.copy()
    lvl[avg_ok] = np.log(avg[avg_ok])                                 # re-init level: AVG_PRICE (VWAP), else the close

    R0, QL0, QT0 = cfg.R0, cfg.QL0, cfg.QT0
    R = np.full(m, R0)
    QL = np.full(m, QL0)
    QT = np.full(m, QT0)
    x = np.zeros((m, 2))
    P = np.zeros((m, 2, 2))
    started = np.zeros(m, dtype=bool)
    N = cfg.n_adapt
    Gbuf = np.zeros((N, m, 2, 2))      # Myers-Tapley Q samples, K K' nu^2 + (P+ - F P+_prev F')
    rbuf = np.zeros((N, m))            # Myers-Tapley R samples, nu^2 - H P- H'
    wbuf = np.zeros((N, m))            # 1 for a valid, non-re-init update
    Pwide = np.diag([cfg.P_L_wide, cfg.P_T_wide])
    keys = ('L', 'T', 'PL', 'PT', 'z', 'trail_log', 'k_eff', 'sd', 'R', 'QL', 'QT')
    out = {k: np.full((n, m), np.nan) for k in keys}
    gate = np.zeros((n, m), dtype=bool)
    sig = np.zeros((n, m), dtype=bool)
    reinit = np.zeros((n, m), dtype=bool)

    for t in range(n):
        valid = np.isfinite(y[t])
        # 1. predict with the current noise estimates
        Q = np.zeros((m, 2, 2))
        Q[:, 0, 0] = QL
        Q[:, 1, 1] = QT
        x_pred = np.stack([x[:, 0] + x[:, 1], x[:, 1]], axis=1)
        P_pred = F_MAT @ P @ F_MAT.T + Q
        # 2. re-initialise (replaces the prediction for those series)
        cold = valid & ~started
        rin = valid & started & cfg.reinit & (rext[t] | gapflag[t])
        re = cold | rin
        if re.any():
            x_pred[re] = np.stack([lvl[t][re], np.zeros(int(re.sum()))], axis=1)
            P_pred[re] = Pwide
        reinit[t] = re
        # 3. measurement update where the bar exists
        nu = np.where(valid, y[t] - x_pred[:, 0], 0.0)
        S = P_pred[:, 0, 0] + R
        K = P_pred[:, :, 0] / S[:, None]
        IKH = np.eye(2)[None] - K[:, :, None] * H_VEC[None, None, :]
        x_post = x_pred + K * nu[:, None]
        P_post = IKH @ P_pred @ np.transpose(IKH, (0, 2, 1)) + R[:, None, None] * (K[:, :, None] * K[:, None, :])
        x = np.where(valid[:, None], x_post, x_pred)
        P = np.where(valid[:, None, None], P_post, P_pred)
        # 4. adaptation buffers: ordinary valid updates only (re-init and missing bars carry zero weight)
        w = (valid & ~re).astype(float)
        b = t % N
        nu2 = nu ** 2
        G = (K[:, :, None] * K[:, None, :]) * nu2[:, None, None] + (P - (P_pred - Q))
        Gbuf[b] = G * w[:, None, None]
        rbuf[b] = (nu2 - P_pred[:, 0, 0]) * w
        wbuf[b] = w
        cnt = wbuf.sum(axis=0)
        ok = cnt >= cfg.min_valid
        cs = np.maximum(cnt, 1.0)
        Rn = np.clip(rbuf.sum(axis=0) / cs, R0 * cfg.clamp_lo, R0 * cfg.clamp_hi)
        Qn = Gbuf.sum(axis=0) / cs[:, None, None]
        QLn = np.clip(Qn[:, 0, 0], QL0 * cfg.clamp_lo, QL0 * cfg.clamp_hi)
        QTn = np.clip(Qn[:, 1, 1], QT0 * cfg.clamp_lo, QT0 * cfg.clamp_hi)
        R = np.where(ok, Rn, R0)
        QL = np.where(ok, QLn, QL0)
        QT = np.where(ok, QTn, QT0)
        # 5. outputs for session t (filtered, no look-ahead)
        live = started | valid
        started = started | valid
        L = np.where(live, x[:, 0], np.nan)
        T = np.where(live, x[:, 1], np.nan)
        PL = np.where(live, P[:, 0, 0], np.nan)
        PT = np.where(live, P[:, 1, 1], np.nan)
        sd = np.sqrt(np.maximum(PL, 0.0))
        with np.errstate(divide='ignore', invalid='ignore'):
            z = np.where(valid & live & (sd > 0), (y[t] - L) / sd, np.nan)
            tstat = T / np.sqrt(np.maximum(PT, 0.0))
            kq = np.clip(np.nan_to_num(tstat / cfg.k_sig, nan=0.0), 0.0, 1.0)
        k_eff = cfg.k_tight + (cfg.k_trail - cfg.k_tight) * kq
        trail_log = L - k_eff * sd
        out['L'][t] = L
        out['T'][t] = T
        out['PL'][t] = PL
        out['PT'][t] = PT
        out['z'][t] = z
        out['sd'][t] = sd
        out['trail_log'][t] = trail_log
        out['k_eff'][t] = np.where(live, k_eff, np.nan)
        out['R'][t] = R
        out['QL'][t] = QL
        out['QT'][t] = QT
        gate[t] = valid & (T > 0) & (z >= -cfg.gate_z) & (z <= cfg.gate_z)   # NaN compares False
        sig[t] = (tstat > cfg.k_sig) & live
    out['gate'], out['sig'], out['reinit'] = gate, sig, reinit
    return out


def _series_out(res: dict, one: bool, n: int, m: int) -> dict:
    """Public units: L and trail in rupees, T per session, sd in log units."""
    with np.errstate(over='ignore', invalid='ignore'):
        d = {
            'L': np.exp(res['L']),
            'T': res['T'],
            'T_pct': (np.exp(res['T']) - 1.0) * 100.0,
            'P_L': res['PL'],
            'P_T': res['PT'],
            'sd': res['sd'],
            'z': res['z'],
            'gate': res['gate'],
            'sig': res['sig'],
            'trail': np.exp(res['trail_log']),
            'k_eff': res['k_eff'],
            'reinit': res['reinit'],
            'R': res['R'],
            'QL': res['QL'],
            'QT': res['QT'],
        }
    if one:
        d = {k: v.reshape(n) for k, v in d.items()}
    return d


def kalman_series(bars: dict, cfg: Cfg | None = None) -> dict:
    """Filter one or many series.

    bars keys (n sessions; the first axis is time):
      'close' (required): price, shape (n,) or (n, m); NaN = no bar.
      'open', 'prev', 'avg' (optional, same shape): open, previous close (PREV_CLOSE) and AVG_PRICE (VWAP).
          Without 'prev' the previous close is used. Without 'avg' re-init uses the close.
      'reinit' (optional, bool, same shape): results-driven re-init sessions.
      'dates' (optional, length n): carried for the caller; not used by the maths.
    Returns arrays with the same shape as 'close'. Only bars up to and including each session are used."""
    cfg = cfg or Cfg()
    close = np.asarray(bars['close'], dtype=float)
    one = close.ndim == 1
    n = close.shape[0]
    c = close.reshape(n, -1)
    m = c.shape[1]

    def arr(key):
        v = bars.get(key)
        return None if v is None else np.asarray(v, dtype=float).reshape(n, m)

    with np.errstate(divide='ignore', invalid='ignore'):
        pos = np.isfinite(c) & (c > 0)
        y = np.where(pos, np.log(np.where(pos, c, 1.0)), np.nan)
    rext = bars.get('reinit')
    rext = np.zeros((n, m), dtype=bool) if rext is None else np.asarray(rext, dtype=bool).reshape(n, m)
    o, prev, avg = arr('open'), arr('prev'), arr('avg')
    if o is None:
        o = np.full((n, m), np.nan)
    if avg is None:
        avg = np.full((n, m), np.nan)
    res = _core(y, o, prev, avg, rext, cfg)
    return _series_out(res, one, n, m)


def kalman_at(bars: dict, t, cfg: Cfg | None = None) -> dict:
    """Values at one session t (int index or 'YYYY-MM-DD' when bars has 'dates'). Uses bars[:t+1] only, so it equals
    kalman_series(bars)[t] by construction. Scalars for 1-D input, (m,) arrays for 2-D input."""
    n = len(bars['close'])
    if isinstance(t, str):
        if not bars.get('dates'):
            raise ValueError("kalman_at: a date needs bars['dates']")
        t = list(bars['dates']).index(t)
    if t < 0:
        t += n
    cut = {k: (None if v is None else v[:t + 1]) for k, v in bars.items()}
    res = kalman_series(cut, cfg)
    out = {}
    for k, v in res.items():
        val = v[-1]
        out[k] = val.item() if np.ndim(val) == 0 else val
    return out


def _session_closes(dates: list[str]) -> list:
    return [datetime.fromisoformat(f'{d}T{SESSION_CLOSE}').replace(tzinfo=IST) for d in dates]


def reaction_index(published_at: str, dates: list[str], closes: list | None = None):
    """First index i whose 15:30 IST close is at or after the filing time; None when outside the window."""
    try:
        pub = datetime.fromisoformat(published_at)
    except (TypeError, ValueError):
        return None
    if pub.tzinfo is None:
        pub = pub.replace(tzinfo=IST)
    if not dates or pub.astimezone(IST).date().isoformat() < dates[0]:
        return None
    closes = closes if closes is not None else _session_closes(dates)
    i = bisect.bisect_left(closes, pub)
    return i if i < len(dates) else None


def results_reinit(dates: list[str], syms: list[str], path: str = RESULTS_PATH) -> np.ndarray:
    """(n, m) bool: results reaction sessions for the given symbols (results_backfill.jsonl, published_at)."""
    col = {s: j for j, s in enumerate(syms)}
    rext = np.zeros((len(dates), len(syms)), dtype=bool)
    if not os.path.exists(path) or not dates:
        return rext
    closes = _session_closes(dates)
    with open(path, encoding='utf-8') as fh:
        for line in fh:
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            j = col.get(r.get('symbol'))
            if j is None:
                continue
            i = reaction_index(r.get('published_at'), dates, closes)
            if i is not None:
                rext[i, j] = True
    return rext


def _f(v):
    return float('nan') if v is None else float(v)


def _r(v, nd):
    if v is None or not np.isfinite(v):
        return None
    return round(float(v), nd)


def build(session=None, out=None, write=True, cfg: Cfg | None = None) -> dict:
    """Nightly kalman.json for the liquid universe at `session` (latest when None). Bars come from the Cluster Radar loader
    (w4c_common.load_ctx: the same bhav_store sessions, liquid rule and Bar.avg as features.py)."""
    if _HERE not in sys.path:
        sys.path.insert(0, _HERE)           # the sibling loaders are imported by name (run as a script or from another cwd)
    import w4c_common as W
    t0 = time.time()
    cfg = cfg or Cfg()
    ctx = W.load_ctx(session, sessions=LOAD_SESSIONS)
    dates = list(ctx.dates)
    n = len(dates)
    syms = sorted(ctx.liquid)
    m = len(syms)
    close = np.full((n, m), np.nan)
    opn = np.full((n, m), np.nan)
    prev = np.full((n, m), np.nan)
    avg = np.full((n, m), np.nan)
    for j, s in enumerate(syms):
        for i, b in enumerate(ctx.S[s].bars[:n]):
            if b is None:
                continue
            close[i, j], opn[i, j], prev[i, j], avg[i, j] = _f(b.c), _f(b.o), _f(b.prev), _f(b.avg)
    rext = results_reinit(dates, syms)
    res = kalman_series({'dates': dates, 'close': close, 'open': opn, 'prev': prev, 'avg': avg, 'reinit': rext}, cfg)
    last = n - 1
    if dates[last] != ctx.session:
        raise RuntimeError(f'kalman: last loaded session {dates[last]} is not {ctx.session}')
    cols = {'L': [], 'T': [], 'z': [], 'gate': [], 'trail': [], 'sd': [], 'sig': [], 'reinit': [], 'k': []}
    keep = []
    for j, s in enumerate(syms):
        L = res['L'][last, j]
        if not np.isfinite(L):
            continue
        keep.append(s)
        cols['L'].append(_r(L, 2))
        cols['T'].append(_r(res['T'][last, j], 6))
        cols['z'].append(_r(res['z'][last, j], 3))
        cols['gate'].append(int(res['gate'][last, j]))
        cols['trail'].append(_r(res['trail'][last, j], 2))
        cols['sd'].append(_r(res['sd'][last, j], 5))
        cols['sig'].append(int(res['sig'][last, j]))
        cols['reinit'].append(int(res['reinit'][last, j]))
        cols['k'].append(_r(res['k_eff'][last, j], 3))
    doc = dict(
        schema=SCHEMA, session=ctx.session, generated=W.now_iso(),
        universe=dict(n=len(keep), rule='w4c_common liquid universe: 20d median turnover >= Rs 1 Cr, not fund-like, not in the NSE ETF list, EQ/BE, a bar on the session'),
        window=dict(sessions=n, first=dates[0], last=dates[last]),
        units=dict(L='rupees (exp of the filtered log level)', T='log change per session', sd='posterior sd of the log level',
                   z='(log close - log level) / sd', gate='T > 0 and |z| <= gate_z', sig='T / sqrt(P_T) > k_sig',
                   trail='rupees: exp(L - k * sd)', k='trail width in sds (tightens as T goes to 0)',
                   reinit='1 on first bar, results reaction session or |open gap| >= gap_thr'),
        params=asdict(cfg),
        status='UNTESTED - PROVISIONAL constants; no outcome backtest yet',
        results_reinit_cells=int(rext.sum()),
        symbols=keep, cols=cols,
    )
    path = out or OUT
    size = W.write_json(path, doc) if write else 0
    return dict(session=ctx.session, stocks=len(keep), bytes=size, seconds=round(time.time() - t0, 1),
                loadSeconds=ctx.load_seconds, reinits=sum(cols['reinit']), path=os.path.abspath(path) if write else None)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='PE_KALMAN nightly output (kalman.json)')
    ap.add_argument('--session', help='YYYY-MM-DD (default: latest)')
    ap.add_argument('--out', default=OUT)
    ap.add_argument('--no-write', action='store_true')
    a = ap.parse_args(argv)
    try:
        r = build(a.session, a.out, write=not a.no_write)
    except RuntimeError as e:
        print(f'kalman: {e}', file=sys.stderr)
        return 1
    print(f"session {r['session']}: {r['stocks']} stocks, {r['bytes'] / 1e3:.1f} KB, {r['seconds']}s (load {r['loadSeconds']}s), "
          f"re-inits today {r['reinits']}, path {r['path']}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
