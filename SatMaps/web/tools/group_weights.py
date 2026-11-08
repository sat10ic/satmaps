"""Adds the approved group aggregates to web/public/data/today_slice.json (idempotent; run after export_today_slice.cjs, before build_edge.py).
MEDIAN_REPLACEMENT_PLAN.md, approved 2026-10-11:
  win[k].tw     turnover-weighted average return (weight = row adtvCr, 25% cap per stock, excess redistributed)
  win[k].lead   leaders: average of the top max(3, 20%) members by the window return (members >= Rs 1 Cr/day)
  win[k].spread top-quartile minus bottom-quartile member return (q75 - q25)
  win[k].upPct  share of members up;  win[k].median kept (secondary, tooltip / comparison only)
  relTw[k]      tw minus Nifty 500 over the same window;  vsMarketTw1M
  surgeShare    % of members surging (reactor >= 5); reactorTop [symbol, score] = the busiest member
  seq20tw       turnover-weighted daily return, last 20 sessions (public/data/candles)
  statRow.n500[k], statRow.upPct[k]  market line = Nifty 500, plus the share of stocks up."""
import json, os, statistics as st
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))) if _os.path.dirname(_os.path.abspath(__file__)) not in _sys.path else None  # fable: safe_path interpreters skip the script dir
import atomic_io
import pyarrow.parquet as pq, pyarrow as pa
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(H, '..', 'public', 'data'); F = os.path.join(OUT, 'today_slice.json')
CF = os.environ.get('CHARTFORGE', 'C:/Users/satta/Downloads/koreanguy/chartforge')
CAP, LEAD_N, LEAD_FRAC, LIQ_MIN = 0.10, 3, 0.20, 1.0
import sys; sys.path.insert(0, H); import weights as W
import coil_breadth as CB   # up20: per-group breadth for the heat strip (spec 3.2)
BADR = {}  # symbol -> windows (keys of WIN) touched by a bad price
WIN = {'1D': 1, '3D': 3, '5D': 5, '7D': 7, '14D': 14, '1M': 21, '3M': 63, '6M': 126}

def capped(w): return W.capped(w)
def _old_capped(w):
    tot = sum(w)
    if not tot: return [1 / len(w)] * len(w)
    w = [x / tot for x in w]
    if len(w) < 4: return w
    for _ in range(20):
        over = [x > CAP + 1e-12 for x in w]
        if not any(over): break
        ex = sum(x - CAP for x, o in zip(w, over) if o); free = sum(x for x, o in zip(w, over) if not o)
        w = [CAP if o else (x + ex * x / free if free else x) for x, o in zip(w, over)]
    return w
def q(a, p):
    a = sorted(a); k = (len(a) - 1) * p; f = int(k); c = min(f + 1, len(a) - 1); return a[f] + (a[c] - a[f]) * (k - f)
def agg(pairs):  # pairs = [(ret, turnover, cap)]
    pairs = [(p[0], p[1], p[2] if len(p) > 2 else None) for p in pairs if p[0] is not None]
    if not pairs: return dict(tw=None, lead=None, spread=None, upPct=None, n=0)
    w = capped([W.raw_weight(c, t) for _, t, c in pairs]); tw = sum(p[0] * x for p, x in zip(pairs, w))
    liq = [r for r, t, _ in pairs if (t or 0) >= LIQ_MIN] or [r for r, _, _ in pairs]
    k = int(min(len(liq), max(LEAD_N, -(-len(liq) * LEAD_FRAC // 1)))); top = sorted(liq, reverse=True)[:k]
    R = [r for r, _, _ in pairs]
    return dict(tw=round(tw, 2), lead=round(sum(top) / len(top), 2), spread=round(q(R, .75) - q(R, .25), 2) if len(R) >= 4 else None,
                upPct=round(100 * sum(r > 0 for r in R) / len(R)), n=len(R))

def enrich(path=F, write=True):
    """Fill win[k] aggregates, relTw, surgeShare and rankTrajectory on a today_slice payload.

    Idempotent: re-running only overwrites the aggregate keys. Returns the payload."""
    SL = json.load(open(path, encoding='utf-8')); rows = {r['s']: r for r in SL['rows']}
    yrs = sorted({str(int(SL['session'][:4]) - 1), SL['session'][:4]})
    ix = pa.concat_tables([pq.read_table(os.path.join(CF, 'data', 'daily', f'index-{y}.parquet'), columns=['symbol', 'date', 'close']) for y in yrs]).to_pandas()
    ix = ix[ix.symbol == 'NIFTY500'].sort_values('date'); ix = ix[ix.date.astype(str) <= SL['session']]
    C = ix.close.tolist(); n500 = {k: (round((C[-1] / C[-1 - n] - 1) * 100, 2) if len(C) > n else None) for k, n in WIN.items()}
    SL['statRow']['n500'] = n500; SL['statRow']['n500Date'] = str(ix.date.iloc[-1])[:10]
    SL['statRow']['upPct'] = {k: (lambda v: round(100 * sum(x > 0 for x in v) / len(v)) if v else None)([r['ret'][k] for r in SL['rows'] if r['ret'].get(k) is not None]) for k in WIN}
    WDATES = CB.window_dates(ix.date.astype(str).tolist(), SL['session'], CB.UP20_SESSIONS)   # market calendar, capped at the session
    daily = {}; CAPS = {}; flags = []; UPD = {}   # UPD: per-symbol daily returns over WDATES only, for up20 (no look-ahead)
    for s in rows:
        p = os.path.join(OUT, 'candles', s + '.json')
        if os.path.exists(p):
            c = json.load(open(p, encoding='utf-8')); daily[s] = {c[i][5]: (c[i][3] / c[i - 1][3] - 1) * 100 for i in range(max(1, len(c) - 21), len(c)) if c[i - 1][3]}
            bd = W.bad_days([x[5] for x in c], [x[3] for x in c], [x[0] for x in c])
            if bd:
                pos = {x[5]: i for i, x in enumerate(c)}; L = len(c) - 1
                BADR[s] = {k for k, n in WIN.items() for d, _ in bd if L - pos[d] < n}
                for d, _ in bd: daily[s].pop(d, None)
                flags += [dict(s=s, d=d, move=m) for d, m in bd]
            UPD[s] = CB.member_daily_returns(c, SL['session'], WDATES, bad=[d for d, _ in bd] if bd else ())
        CAPS[s] = W.cap_cr(s, rows[s].get('px'))
    W.set_ratio([(CAPS[s], rows[s].get('adtvCr')) for s in rows])
    rv = lambda r, k: None if k in BADR.get(r['s'], ()) else r['ret'].get(k)
    for grain, G in SL['groups'].items():
        for g in G:
            mem = [rows[s] for s in g['members'] if s in rows]
            for k in WIN:
                a = agg([(rv(r, k), r.get('adtvCr'), CAPS.get(r['s'])) for r in mem]); g['win'].setdefault(k, {}).update(a)
            g['relTw'] = {k: (round(g['win'][k]['tw'] - n500[k], 2) if g['win'][k].get('tw') is not None and n500[k] is not None else None) for k in WIN}
            g['vsMarketTw1M'] = g['relTw']['1M']
            sc = [(r.get('reactor'), r['s']) for r in mem if r.get('reactor') is not None]
            g['surgeShare'] = round(100 * sum(1 for r in mem if r.get('reactorSurge')) / len(mem)) if mem else None
            g['reactorTop'] = list(max(sc)[::-1]) if sc else None
            g['seq20tw'] = [[d, agg([(daily.get(r['s'], {}).get(d), r.get('adtvCr'), CAPS.get(r['s'])) for r in mem])['tw']] for d, _ in (g.get('seq20') or [])]
            g['up20'] = CB.up20_series([UPD.get(r['s'], {}) for r in mem], WDATES)   # [date, % of members up, n], last 20 sessions, oldest first
    # rankTrajectory [3M, 1M, 1W, 1D]: 1 = strongest group in this grain on that window.
    # Same-window ranks only (a 1D rank is not compared with a 3M rank), so the sparkline
    # reads as "where this group sits now, one week ago, one month ago, three months ago".
    TRAJ = (('3M', '3M'), ('1M', '1M'), ('7D', '1W'), ('1D', '1D'))
    for grain, G in SL['groups'].items():
        rank = {}
        for win_key, _ in TRAJ:
            order = sorted((g for g in G if (g['win'].get(win_key) or {}).get('tw') is not None), key=lambda g: -g['win'][win_key]['tw'])
            rank[win_key] = {id(g): i for i, g in enumerate(order, 1)}
        for g in G:
            g['rankTrajectory'] = [rank[win_key].get(id(g)) for win_key, _ in TRAJ]
    SL.setdefault('attribution', {})['up20Note'] = 'up20 = [date, % of members with a positive daily return, members with data] for the last 20 market sessions up to the session; bad-price days dropped; tools/coil_breadth.py'
    SL.setdefault('attribution', {})['groupNote'] ='win.tw = cap^0.7 x turnover^0.3 weighted (10% cap; bad prices dropped, see badPrices), win.lead = top max(3,20%), win.spread = q75-q25, win.upPct; market = Nifty 500 (statRow.n500). rankTrajectory = [3M,1M,1W,1D] ranks, 1 = strongest. tools/group_weights.py'
    SL['badPrices'] = flags; SL['capCoverage'] = round(100 * sum(1 for v in CAPS.values() if v) / max(1, len(CAPS)), 1)
    if write:
        atomic_io.write_text_atomic(path, json.dumps(SL, separators=(',', ':'), ensure_ascii=False))
    print('badPrices', len(flags), 'capCoverage', SL['capCoverage'], flags[:8]); print('n500', n500, 'groups', {k: len(v) for k, v in SL['groups'].items()})
    return SL


def main():
    enrich()


if __name__ == '__main__':
    main()
