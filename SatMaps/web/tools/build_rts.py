"""MAP / prototype stores refresh: rebuilds rts_ohlc.json (same schema: {attribution_id, asof, source, symbols, missing, bars})
for the same roster from the chartforge price store, ending at the expected session. The other rts_* files feed only the old
prototype tabs (Flow / Record / Compare); they stay frozen and are stamped as frozen so the freshness strip says so.
The newsprint Map tab itself reads today_slice.json + edge.json, which refresh_all.py rebuilds every run.
Usage: python web/tools/build_rts.py [--asof YYYY-MM-DD]"""
import argparse, datetime as dt, glob, json, os, sys
import pyarrow.parquet as pq, pyarrow as pa, pyarrow.compute as pc
H = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H); KG = os.path.dirname(os.path.dirname(WEB))
DATA = os.path.join(WEB, 'public', 'data'); CF = os.path.join(KG, 'chartforge', 'data', 'daily'); sys.path.insert(0, H)
import stamps
from atomic_io import write_json_atomic
ap = argparse.ArgumentParser(); ap.add_argument('--asof'); a = ap.parse_args()
E = a.asof or os.environ.get('SATMAPS_ASOF') or stamps.expected_day().isoformat()
p = os.path.join(DATA, 'rts_ohlc.json'); old = json.load(open(p, encoding='utf-8'))
syms = sorted(old['bars']); n = max(len(v) for v in old['bars'].values()) or 33
yrs = sorted({E[:4], str(int(E[:4]) - 1)})
T = pa.concat_tables([pq.read_table(os.path.join(CF, f'daily-{y}.parquet'), columns=['symbol', 'series', 'date', 'open', 'high', 'low', 'close', 'volume'])
                      for y in yrs if os.path.exists(os.path.join(CF, f'daily-{y}.parquet'))])
T = T.filter(pc.is_in(T['symbol'], value_set=pa.array(syms))).to_pandas()
T['date'] = T['date'].astype(str).str[:10]; T = T[T['date'] <= E]
bars, missing = {}, []
for s in syms:
    x = T[T.symbol == s].sort_values('date').drop_duplicates('date', keep='last').tail(n)
    if x.empty or x['date'].iloc[-1] != E: missing.append(dict(symbol=s, reason=f'no bar on {E}'))
    if x.empty: continue
    bars[s] = [dict(t=r.date, o=round(float(r.open), 2), h=round(float(r.high), 2), l=round(float(r.low), 2), c=round(float(r.close), 2), v=int(r.volume)) for r in x.itertuples()]
out = dict(attribution_id=f'attr-satmaps-rts-ohlc-{E.replace("-", "")}-refresh', asof=E, source='chartforge/data/daily/daily-<YYYY>.parquet (NSE bhavcopy)',
           symbols=syms, missing=missing, bars=bars)
write_json_atomic(p, out, separators=(',', ':'))
print('rts_ohlc', E, len(bars), 'symbols,', len(missing), 'without a bar on', E)
