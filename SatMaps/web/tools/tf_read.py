"""Multi-timeframe read for the Focus list.

Same questions as a full chart review: where is price, what is confirmed, is there a trade now.
This is not a private rulebook. 4H, 1H and 15m are not in the daily store, so they stay NOT VISIBLE.
A strong long is not allowed without those frames. Default is no trade until the sequence is proven.
"""
import json, os
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H); DATA = os.path.join(WEB, 'public', 'data')
WIDE = os.path.join(H, '.bhav_wide'); OUT = os.path.join(DATA, 'tf_read.json')
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))) if _os.path.dirname(_os.path.abspath(__file__)) not in _sys.path else None  # fable: safe_path interpreters skip the script dir
from atomic_io import write_json_atomic

def bars(symbols, n=140):
    meta = json.load(open(os.path.join(WIDE, 'meta.json'), encoding='utf-8'))
    dates, syms = meta['dates'], meta['symbols']
    si = {s: i for i, s in enumerate(syms)}
    want = [s for s in symbols if s in si]
    idx = np.array([si[s] for s in want])
    nd, m = len(dates), len(syms)
    def tail(field):
        mm = np.memmap(os.path.join(WIDE, field + '.dat'), dtype='float64', mode='r', shape=(nd, m))
        return np.array(mm[-n:, idx])
    O, Hi, L, C = (tail(k) for k in ('open', 'high', 'low', 'close'))
    out = {}
    for j, s in enumerate(want):
        ok = np.isfinite(C[:, j])
        if ok.sum() < 30: continue
        out[s] = dict(o=O[ok, j], h=Hi[ok, j], l=L[ok, j], c=C[ok, j], d=np.array(dates[-n:])[ok])
    return out

def swings(h, l, k=2):
    hi, lo = [], []
    for i in range(k, len(h) - k):
        if h[i] >= np.max(h[i - k:i + k + 1]): hi.append(i)
        if l[i] <= np.min(l[i - k:i + k + 1]): lo.append(i)
    return hi, lo

def structure(h, l):
    hi, lo = swings(h, l)
    if len(hi) < 2 or len(lo) < 2: return 'not enough swings', None, None
    hh = h[hi[-1]] > h[hi[-2]]; hl = l[lo[-1]] > l[lo[-2]]
    if hh and hl: word = 'higher highs and higher lows'
    elif (not hh) and (not hl): word = 'lower highs and lower lows'
    else: word = 'mixed swings, not a clean trend'
    return word, float(h[hi[-1]]), float(l[lo[-1]])

def weekly(b):
    # ISO week from YYYY-MM-DD
    weeks = {}
    for i, d in enumerate(b['d']):
        y, m, day = int(d[:4]), int(d[5:7]), int(d[8:10])
        import datetime
        wk = datetime.date(y, m, day).isocalendar()[:2]
        weeks.setdefault(wk, []).append(i)
    o, h, l, c = [], [], [], []
    for k in sorted(weeks):
        ix = weeks[k]
        o.append(b['o'][ix[0]]); h.append(np.max(b['h'][ix])); l.append(np.min(b['l'][ix])); c.append(b['c'][ix[-1]])
    return dict(h=np.array(h), l=np.array(l), c=np.array(c))

def read_one(s, b, card):
    d_word, swing_hi, swing_lo = structure(b['h'], b['l'])
    w = weekly(b)
    w_word, _, _ = structure(w['h'], w['l']) if len(w['h']) >= 12 else ('not enough weekly bars', None, None)
    px = float(b['c'][-1])
    loc = None
    if swing_hi and swing_lo and swing_hi > swing_lo:
        loc = (px - swing_lo) / (swing_hi - swing_lo)
    bos = 'not confirmed'
    if swing_hi and px > swing_hi and b['c'][-1] > b['o'][-1]: bos = 'daily body closed above the last swing high'
    elif swing_hi and b['h'][-1] > swing_hi and px <= swing_hi: bos = 'a wick went above the last swing high, but the body did not close through it'
    prem = 'not measured'
    if loc is not None:
        prem = 'in the upper half of the last swing, so a fresh long is less attractive' if loc > 0.5 else 'in the lower half of the last swing'
    light = (card or {}).get('light'); note = ((card or {}).get('note') or '')
    wide = (card or {}).get('stop', {}).get('cap15') is False
    if not card: verdict, why = 'INSUFFICIENT CHART DATA', 'No plan card for this name.'
    elif 'sitting on stop' in note.lower() or wide: verdict, why = 'NO TRADE', 'The stop is already in the way, or it is wider than 1.5 normal days.'
    elif light != 'READY': verdict, why = 'WAIT', f"The plan is {(card or {}).get('status')}. The sequence is not at the trigger."
    elif 'lower highs' in w_word: verdict, why = 'NO TRADE', 'The weekly swings are down. The daily chart cannot override that.'
    elif 'higher highs' not in d_word: verdict, why = 'WAIT', 'The daily swings are not a clean higher-high sequence.'
    elif loc is not None and loc > 0.62: verdict, why = 'WAIT', 'Price is in the upper part of the last swing. Do not chase.'
    else: verdict, why = 'CONDITIONAL LONG', 'Daily structure is up and weekly structure is not down. A lower timeframe was not supplied, so this is not a strong long.'
    L = json.load(open(os.path.join(DATA, 'leaders.json'), encoding='utf-8'))['stocks'].get(s, {})
    v = L.get('vcp') or {}
    dry = v.get('dry') is not None and v['dry'] <= 0.85
    if verdict == 'CONDITIONAL LONG' and not (dry or v.get('tight')):
        verdict, why = 'WAIT', 'Daily structure can be up, but volume has not dried up and closes are not tight. The sequence is incomplete. Do not chase.'
    return dict(
        verdict=verdict, why=why,
        tf={'1W': w_word, '1D': d_word, '4H': 'NOT VISIBLE', '1H': 'NOT VISIBLE', '15m': 'NOT VISIBLE'},
        structure=f"Daily: {d_word}. Weekly: {w_word}. Body break of the last swing high: {bos}.",
        liquidity=(f"Last swing high {swing_hi:.2f}. Last swing low {swing_lo:.2f}. These are swing references, not a confirmed liquidity sweep." if swing_hi else 'Not enough swings to name liquidity.'),
        poi='Supply, demand, order block, breaker, and fair-value gap are not measured. They are not confirmed.',
        premium=prem,
        next=['Do not chase a rebound.', '4H, 1H and 15m were not supplied, so no lower-timeframe shift is confirmed.', 'A strong long needs those frames to agree. Until then the default is no trade.']
    )

def main():
    S = json.load(open(os.path.join(DATA, 'setups.json'), encoding='utf-8'))
    names = list(S.get('shortlist') or []) + list(S.get('watch') or [])
    raw = bars(names)
    out = {s: read_one(s, raw[s], (S.get('cards') or {}).get(s)) for s in names if s in raw}
    write_json_atomic(OUT, dict(session=S.get('session'), method='daily bars aggregated to weeks; lower timeframes not in the store', names=out),
                      indent=1)
    print('tf', {s: out[s]['verdict'] for s in out})

if __name__ == '__main__':
    main()
