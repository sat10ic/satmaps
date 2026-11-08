"""15-minute chart read in the BARFI shape.

The engine measures swings, EMAs, and contraction. It does not copy a private rulebook.
A tight patch is not a trade. Order blocks and fair-value gaps are not measured.
"""
import json, os, sys, time
from datetime import datetime, timedelta, timezone
H = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H); DATA = os.path.join(WEB, 'public', 'data')
sys.path.insert(0, r'C:/Users/satta/Downloads/koreanguy/chartforge/tools')
import dhan_history as D
IST = timezone(timedelta(hours=5, minutes=30))
OUT = os.path.join(DATA, 'barfi_15m.json')
from atomic_io import write_json_atomic

SESSION_OPEN_MIN = 9 * 60 + 15   # NSE cash session opens 09:15 IST

def session_hour_key(ts):
    """Bucket a bar start time (epoch s) into 60-minute bars anchored to the 09:15 IST open:
    09:15-10:15, 10:15-11:15, ... and the last, partial 15:15-15:30 bar. Key = 'YYYY-MM-DD NN' (NN = bucket 00..06).
    Bars stamped before 09:15 (pre-open) fall into bucket 00."""
    dtm = datetime.fromtimestamp(ts, IST)
    bucket = max(0, (dtm.hour * 60 + dtm.minute - SESSION_OPEN_MIN) // 60)
    return f"{dtm:%Y-%m-%d} {bucket:02d}"

def ema(vals, k):
    a = 2 / (k + 1); s = None; out = [None] * len(vals)
    for i, x in enumerate(vals):
        s = x if s is None else a * x + (1 - a) * s
        if i >= k - 1: out[i] = s
    return out

def swings(h, l, k=2):
    hi, lo = [], []
    for i in range(k, len(h) - k):
        if h[i] >= max(h[i - k:i + k + 1]): hi.append(i)
        if l[i] <= min(l[i - k:i + k + 1]): lo.append(i)
    return hi, lo

def load_bars(symbol):
    pair = D.creds()
    if not pair: raise RuntimeError('Dhan is not configured')
    sid = D.security_id(symbol)
    if not sid: raise RuntimeError('no security id')
    end = datetime.now(IST).date()
    start = end - timedelta(days=25)
    data = D.one_chunk(pair[0], pair[1], sid, '15m', start.isoformat(), end.isoformat())
    ts = data.get('timestamp') or []
    if len(ts) < 40: raise RuntimeError('not enough 15-minute bars')
    return dict(t=ts, o=data['open'], h=data['high'], l=data['low'], c=data['close'], v=data['volume'])

def read(symbol, b):
    c, h, l, v, t = b['c'], b['h'], b['l'], b['v'], b['t']
    n = len(c); last = n - 1
    e10, e20, e50 = ema(c, 10)[last], ema(c, 20)[last], ema(c, 50)[last]
    px = c[last]
    hi, lo = swings(h, l)
    swing_hi = h[hi[-1]] if hi else None
    swing_lo = l[lo[-1]] if lo else None
    prior_hi = h[hi[-2]] if len(hi) > 1 else None
    depths = []
    for i in hi[-4:]:
        later = [j for j in lo if j > i]
        if later: depths.append(round((h[i] - l[later[0]]) / h[i] * 100, 2))
    contracting = len(depths) >= 2 and all(b_ < a for a, b_ in zip(depths, depths[1:]))
    vol_ratio = (sum(v[-10:]) / 10) / (sum(v[-30:-10]) / 20) if sum(v[-30:-10]) else None
    tight = (max(c[-8:]) - min(c[-8:])) / px * 100 < 0.6
    stacked = e10 and e20 and e50 and e10 > e20 > e50 and px > e50
    bos = 'confirmed' if swing_hi and px > swing_hi else 'not confirmed'
    wick_sweep = bool(swing_lo and l[last] < swing_lo and px > swing_lo)
    loc = (px - swing_lo) / (swing_hi - swing_lo) if swing_hi and swing_lo and swing_hi > swing_lo else None
    vcp_like = contracting and tight and (vol_ratio or 9) <= 0.85
    if vcp_like and not stacked and bos != 'confirmed':
        verdict, why = 'WAIT', 'Compression against the averages is visible. A bullish break is not confirmed. Do not enter on the look alone.'
    elif bos == 'confirmed' and stacked:
        verdict, why = 'CONDITIONAL LONG', 'Price closed above the last swing high and the averages are stacked. A lower timeframe retest is not visible, so this is not a strong long.'
    else:
        verdict, why = 'WAIT', 'The 15-minute sequence is incomplete. Compression is not a trade.'
    when = datetime.fromtimestamp(t[last], IST).strftime('%d %b %H:%M')
    hours = {}
    for i, ts in enumerate(t):
        hours.setdefault(session_hour_key(ts), []).append(i)
    hh, ll = [], []
    for key in sorted(hours):
        ix = hours[key]
        hh.append(max(h[j] for j in ix)); ll.append(min(l[j] for j in ix))
    h_hi, h_lo = swings(hh, ll) if len(hh) > 8 else ([], [])
    if len(h_hi) >= 2 and len(h_lo) >= 2:
        hour = 'higher highs and higher lows' if hh[h_hi[-1]] > hh[h_hi[-2]] and ll[h_lo[-1]] > ll[h_lo[-2]] else 'mixed after the last push' if hh[h_hi[-1]] < hh[h_hi[-2]] else 'not a clean trend'
        hour_hi, hour_lo = round(hh[h_hi[-1]], 2), round(ll[h_lo[-1]], 2)
    else:
        hour, hour_hi, hour_lo = 'not enough hourly swings', None, None
    return dict(
        hour=hour, hourHigh=hour_hi, hourLow=hour_lo,
        verdict=verdict, why=why, asof=when, close=round(px, 2),
        input=f"15-minute bars from Dhan. Last close {px:.2f} at {when}. Weekly and lower-than-15-minute frames are not in this read.",
        structure=f"10 EMA {e10:.2f}. 20 EMA {e20:.2f}. 50 EMA {e50:.2f}. Price is {'above' if px > e50 else 'under'} the 50 EMA. Averages are {'stacked' if stacked else 'not stacked'}. Bullish break of the last swing high is {bos}. A change of character is not confirmed.",
        liquidity=f"Last swing high {swing_hi:.2f}. Last swing low {swing_lo:.2f}. These are swing references, not a confirmed sweep." + (" The last bar wicked under a swing low and closed back above it. A completed sweep is still not confirmed." if wick_sweep else " A sweep is not confirmed."),
        poi='An order block, a breaker, and a fair-value gap are not measured. They are not confirmed.',
        premium=('Close is in the upper half of the last swing.' if loc and loc > 0.5 else 'Close is in the lower half of the last swing.') if loc is not None else 'Swing range is not measured.',
        setup=f"Pullbacks {', '.join(str(x) + '%' for x in depths) or 'not measured'}. {'They shrink.' if contracting else 'They do not shrink.'} Last eight bars are {'tight' if tight else 'not tight'}. Volume is {vol_ratio:.2f} times the prior twenty bars." if vol_ratio else 'Volume is not compared.',
        next='A body close above the last swing high, then a hold, would be the next check. A close under the last swing low would weaken the long idea. Do not buy the compression.',
        vcpLike=vcp_like, tradeable=verdict == 'CONDITIONAL LONG'
    )

def main():
    S = json.load(open(os.path.join(DATA, 'setups.json'), encoding='utf-8'))
    tf = json.load(open(os.path.join(DATA, 'tf_read.json'), encoding='utf-8')).get('names') or {}
    names = list(S.get('shortlist') or [])
    out = {}
    for i, s in enumerate(names):
        if i: time.sleep(2)
        try:
            row = read(s, load_bars(s))
            higher = (tf.get(s) or {}).get('tf') or {}
            row['frames'] = {'1W': higher.get('1W', 'not measured'), '1D': higher.get('1D', 'not measured'), '1H': row.get('hour'), '15m': 'compression' if row.get('vcpLike') else 'no clean contraction'}
            row['context'] = 'Weekly and daily swings are up. The 15-minute compression sits inside that recovery. It is a candidate, not an entry.' if 'higher highs' in (higher.get('1W') or '') and 'higher highs' in (higher.get('1D') or '') else 'Higher-timeframe swings are not a clean uptrend. Do not treat the 15-minute patch as a continuation.'
            out[s] = row
            print(s, row['verdict'], row['frames'])
        except Exception as e:
            out[s] = dict(verdict='INSUFFICIENT CHART DATA', why=str(e)[:160])
            print(s, 'fail', e)
    write_json_atomic(OUT, dict(session=S.get('session'), frame='1W+1D+1H+15m', names=out), indent=1)
    print('wrote', len(out))

if __name__ == '__main__':
    main()
