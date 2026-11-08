"""The one loader for the local NSE bhavcopy store (C:/Users/satta/Downloads/koreanguy/data/bhavcopy, 2010-06-10 onward).

Why: the store holds two file names for the same "full" format - sec_bhavdata_full_DDMMYYYY.csv and cmDDMONYYYYbhav.csv
(230 files, 2025-03 to 2026-03, saved under the legacy name) - and some files are named for a holiday but hold the previous
session. Reading only sec_bhavdata_full_* by file name made a false 2025-04-29 -> 2026-03-24 gap. Here every file is keyed by
the DATE1 inside it, duplicates are dropped (sec_ name preferred), and both layouts are parsed: the full bhavcopy
(SYMBOL, SERIES, DATE1, PREV_CLOSE, OPEN_PRICE, ...) and NSE's UDiFF CM bhavcopy (TckrSymb, SctySrs, TradDt, OpnPric, ...)."""
import os, re, csv, json, glob
from datetime import datetime
BHAV = os.environ.get('BHAV', 'C:/Users/satta/Downloads/koreanguy/data/bhavcopy')
_H = os.path.dirname(os.path.abspath(__file__)); _IDX = os.path.join(_H, '.bhav_index.json')
NAMES = (re.compile(r'sec_bhavdata_full_\d{8}\.csv$', re.I), re.compile(r'cm\d{2}[A-Z]{3}\d{4}bhav\.csv$', re.I),
         re.compile(r'BhavCopy_NSE_CM_0_0_0_\d{8}_F_0000\.csv$', re.I))
FULL = dict(sym='SYMBOL', ser='SERIES', date='DATE1', prev='PREV_CLOSE', o='OPEN_PRICE', h='HIGH_PRICE', l='LOW_PRICE', c='CLOSE_PRICE', v='TTL_TRD_QNTY', turn='TURNOVER_LACS', dp='DELIV_PER',
            avg='AVG_PRICE', trades='NO_OF_TRADES', dq='DELIV_QTY', last='LAST_PRICE')   # W4a: participation fields (additive; the memmap cache does not read them)
UDIFF = dict(sym='TckrSymb', ser='SctySrs', date='TradDt', prev='PrvsClsgPric', o='OpnPric', h='HghPric', l='LwPric', c='ClsPric', v='TtlTradgVol', turn='TtlTrfVal', dp=None,
             avg=None, trades='TtlNbOfTxsExctd', dq=None, last='LastPric')   # UDiFF has no VWAP / delivery; the two named columns are used only if present

def _layout(header):
    hs = [x.strip() for x in header]
    if 'SYMBOL' in hs: return 'full', {k: (hs.index(v) if v in hs else None) for k, v in FULL.items()}
    if 'TckrSymb' in hs: return 'udiff', {k: (hs.index(v) if v and v in hs else None) for k, v in UDIFF.items()}
    return None, None

def _pdate(s):
    s = s.strip()
    for f in ('%d-%b-%Y', '%Y-%m-%d', '%d-%m-%Y'):
        try: return datetime.strptime(s, f).strftime('%Y-%m-%d')
        except ValueError: pass
    return None

def sessions(upto=None, since=None):
    """[(YYYY-MM-DD, path)] by the session date inside each file; one file per session."""
    idx = json.load(open(_IDX, encoding='utf-8')) if os.path.exists(_IDX) else {}
    out, dirty = {}, False
    for p in glob.glob(os.path.join(BHAV, '*.csv')):
        n = os.path.basename(p)
        if not any(r.match(n) for r in NAMES): continue
        key = f"{n}|{os.path.getsize(p)}"
        d = idx.get(key)
        if d is None:
            with open(p, encoding='utf-8', errors='ignore') as fh:
                r = csv.reader(fh); kind, col = _layout(next(r, []))
                row = next(r, None); d = _pdate(row[col['date']]) if kind and row else ''
            idx[key] = d; dirty = True
        if not d or (upto and d > upto) or (since and d < since): continue
        if d not in out or n.lower().startswith('sec_'): out[d] = p
    if dirty: json.dump(idx, open(_IDX, 'w', encoding='utf-8'))
    return sorted(out.items())

def rows(path):
    """Yield dicts: sym, ser, prev, o, h, l, c, v, turn (Rs lakh), dp (delivery %, None in UDiFF), plus the W4a participation fields
    avg (AVG_PRICE, exact day VWAP), trades (NO_OF_TRADES), dq (DELIV_QTY) and last (LAST_PRICE). A field the file does not carry,
    or carries as '-' / unparseable, is None (never 0); an unparseable W4a field never drops the row.
    RB_AUCTION_FIX: `auction` is True for an F&O stock on a session >= auction.AUCTION_SWITCH_DATE. On such a row `c` is an auction price, so c vs avg
    (late lift) and last vs c (sweep) do not mean what they meant before 2026-08-03 - consumers must read them as missing, never pool them."""
    from auction import auction_close
    with open(path, encoding='utf-8', errors='ignore') as fh:
        r = csv.reader(fh); kind, col = _layout(next(r, []))
        if not kind: return
        sess = None
        for p in r:
            try:
                g = lambda k: p[col[k]].strip() if col[k] is not None and col[k] < len(p) else ''
                f = lambda k: float(g(k)) if g(k) not in ('', '-') else None
                def fo(k):                                           # tolerant: the new fields must never cost a row
                    try: return f(k)
                    except ValueError: return None
                t = f('turn'); t = t / 1e5 if kind == 'udiff' and t is not None else t   # UDiFF traded value is in rupees
                if sess is None: sess = _pdate(g('date')) or ''
                yield dict(sym=g('sym'), auction=auction_close(g('sym'), sess), ser=g('ser'), prev=f('prev'), o=f('o'), h=f('h'), l=f('l'), c=f('c'), v=f('v'), turn=t, dp=f('dp'),
                           avg=fo('avg'), trades=fo('trades'), dq=fo('dq'), last=fo('last'))
            except (ValueError, IndexError): continue

WIDE_DIR = os.path.join(_H, '.bhav_wide')
_FIELDS = ('open', 'high', 'low', 'close', 'volume', 'turnover_lacs')

def _meta_path():
    return os.path.join(WIDE_DIR, 'meta.json')

def _read_meta():
    p = _meta_path()
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None

def _session_rows(ss, series):
    """Rows for these sessions only. EQ wins over BE. Does not touch the old tuple cache."""
    rank = {s: i for i, s in enumerate(series)}; rec, src = [], {}
    for d, p in ss:
        best = {}
        for x in rows(p):
            if x['ser'] not in rank or x['c'] is None: continue
            b = best.get(x['sym'])
            if b is None or rank[x['ser']] < rank[b['ser']]: best[x['sym']] = x
        rec += [(d, s, x['o'], x['h'], x['l'], x['c'], x['v'], x['turn']) for s, x in best.items()]; src[d] = p
    return rec, src

def _write_memmap(rec, src, key):
    """dates x symbols float64 files. The tuple list is the heavy object; drop it before returning."""
    import numpy as np, gc
    os.makedirs(WIDE_DIR, exist_ok=True)
    dates = sorted({r[0] for r in rec}); syms = sorted({r[1] for r in rec})
    di = {d: i for i, d in enumerate(dates)}; si = {s: i for i, s in enumerate(syms)}
    n, m = len(dates), len(syms); mms = []
    for k in _FIELDS:
        mm = np.memmap(os.path.join(WIDE_DIR, k + '.dat'), dtype='float64', mode='w+', shape=(n, m)); mm[:] = np.nan; mms.append(mm)
    for r in rec:
        i, j = di[r[0]], si[r[1]]
        for k in range(6):
            v = r[k + 2]
            if v is not None: mms[k][i, j] = v
    for mm in mms: mm.flush()
    del mms, rec; gc.collect()
    json.dump(dict(key=list(key), dates=dates, symbols=syms, src=src), open(_meta_path(), 'w', encoding='utf-8'))
    print(f'bhav wide {n} x {m}', flush=True)

def _frames(meta):
    import numpy as np, pandas as pd
    dates, syms = meta['dates'], meta['symbols']; n, m = len(dates), len(syms)
    idx = pd.Index(dates, name='date'); cols = pd.Index(syms, name='symbol'); out = {}
    for k in _FIELDS:
        mm = np.memmap(os.path.join(WIDE_DIR, k + '.dat'), dtype='float64', mode='r', shape=(n, m))
        out[k] = pd.DataFrame(np.array(mm), index=idx, columns=cols); del mm
    return out

def _missing(meta, since, upto, series):
    if not meta: return None
    key = meta.get('key') or []
    if len(key) < 2 or tuple(key[1]) != tuple(series) or key[0] > since: return None
    src = meta.get('src') or {}
    return [(d, p) for d, p in sessions(upto=upto, since=key[0]) if src.get(d) != p]

def _append(meta, new, series):
    """Add sessions from the bhav files. Rewrites the memmaps. Does not load the tuple cache."""
    import pandas as pd
    extra, src_new = _session_rows(new, series)
    wd = _frames(meta)
    drop = [d for d, _ in new]
    for k in _FIELDS:
        wd[k] = wd[k].drop(index=[d for d in drop if d in wd[k].index], errors='ignore')
    if extra:
        df = pd.DataFrame(extra, columns=['date', 'symbol', *_FIELDS])
        add = {k: df.pivot(index='date', columns='symbol', values=k).astype('float64') for k in _FIELDS}
        for k in _FIELDS:
            wd[k] = wd[k].combine_first(add[k]).sort_index(axis=0).sort_index(axis=1)
    dates = list(wd['close'].index); syms = list(wd['close'].columns)
    # rewrite from the frames already in memory; do not rebuild the 5M-row tuple list
    import numpy as np, gc
    os.makedirs(WIDE_DIR, exist_ok=True); n, m = len(dates), len(syms)
    for k in _FIELDS:
        mm = np.memmap(os.path.join(WIDE_DIR, k + '.dat'), dtype='float64', mode='w+', shape=(n, m))
        mm[:] = wd[k].to_numpy(dtype='float64'); mm.flush(); del mm
    src = dict(meta.get('src') or {}); src.update(src_new)
    json.dump(dict(key=meta['key'], dates=dates, symbols=syms, src=src), open(_meta_path(), 'w', encoding='utf-8'))
    del wd; gc.collect()

def _build_wide(since, upto, series):
    """First build, in its own process. The tuple cache expands to ~2 GB; do not call this beside another universe."""
    import pickle
    key = (since, tuple(series)); cache = os.path.join(_H, '.bhav_wide.pkl'); rec = src = None
    if os.path.exists(cache):
        old = pickle.load(open(cache, 'rb')); ok = old.get('key')
        if ok == key or (isinstance(ok, (list, tuple)) and tuple(ok)[1:] == (tuple(series),) and ok[0] <= since):
            rec = [x for x in old['rec'] if since <= x[0] <= upto]
            src = {d: p for d, p in (old.get('dates') or {}).items() if since <= d <= upto}
        del old
    if rec is None:
        rec, src = _session_rows(sessions(upto=upto, since=since), series)
    # sessions the tuple cache does not have yet (a failed run can stop after the dump)
    have = set(src or {})
    missing = [(d, p) for d, p in sessions(upto=upto, since=since) if d not in have]
    if missing:
        extra, src2 = _session_rows(missing, series); rec = (rec or []) + extra; src = {**(src or {}), **src2}
    _write_memmap(rec, src, key)

def load_wide(since, upto, series=('EQ', 'BE')):
    """Wide float frames (dates x symbols) open/high/low/close/volume/turnover_lacs; EQ preferred over BE on the same day.
    On disk as memmaps (tools/.bhav_wide/). The old tuple pickle is only a migration source, and only in a child process."""
    meta = _read_meta(); missing = _missing(meta, since, upto, series)
    if missing is None:
        if os.environ.get('BHAV_WIDE_BUILD') == '1':
            _build_wide(since, upto, series)
        else:
            import subprocess, sys
            env = {**os.environ, 'BHAV_WIDE_BUILD': '1'}
            subprocess.run([sys.executable, os.path.abspath(__file__), '--build', since, upto, '--series', ','.join(series)], check=True, env=env)
        meta = _read_meta()
    elif missing:
        _append(meta, missing, series); meta = _read_meta()
    wd = _frames(meta)
    return {k: v.loc[(v.index >= since) & (v.index <= upto)] for k, v in wd.items()}

def _main():
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument('--build', nargs=2, metavar=('SINCE', 'UPTO')); ap.add_argument('--series', default='EQ,BE')
    a = ap.parse_args()
    if a.build:
        os.environ['BHAV_WIDE_BUILD'] = '1'
        _build_wide(a.build[0], a.build[1], tuple(s for s in a.series.split(',') if s))

if __name__ == '__main__':
    _main()
