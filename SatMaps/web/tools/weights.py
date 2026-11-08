"""Shared group weighting + bad-price guard (approved 2026-10-11, second pass).
Weight  = cap^0.7 x turnover^0.3 (normalised), capped at 10% per stock (or 1/n when a group has fewer than 10 names), excess
          redistributed pro rata. cap = shares x close; shares = mcap_cr / close on MCAP_DATE from Tradetm stock_industry_map_resolved.csv
          (4,727 names). Missing cap -> turnover x the universe median cap/turnover ratio, so it sits on the same scale.
Guard   = a one-day close move beyond BAND (NSE price band unknown in our files -> 20%) that the split/bonus detector does not
          explain is a bad price: the stock is left out of any return window that contains that day, and the day is flagged."""
import csv, os, statistics as st
from math import log
CAP_MAX, A_CAP, A_TURN, BAND = 0.10, 0.7, 0.3, 0.20
MCAP_CSV = os.environ.get('MCAP_CSV', 'C:/Users/satta/Downloads/Tradetm/bananapatterns-audit/fresh/stock_industry_map_resolved.csv')
MCAP_DATE = '2026-09-18'
CF = os.environ.get('CHARTFORGE', 'C:/Users/satta/Downloads/koreanguy/chartforge')
_SH = None
def shares():
    """symbol -> shares (crore) from the dated market-cap snapshot and that day's close."""
    global _SH
    if _SH is not None: return _SH
    import pyarrow.parquet as pq
    t = pq.read_table(os.path.join(CF, 'data', 'daily', f'daily-{MCAP_DATE[:4]}.parquet'), columns=['symbol', 'date', 'close', 'series']).to_pandas()
    t['date'] = t.date.astype(str).str[:10]; t = t[(t.date <= MCAP_DATE) & t.series.isin(['EQ', 'BE', 'BZ', 'SM', 'ST'])].sort_values('date')
    last = t.groupby('symbol').close.last().to_dict(); _SH = {}
    for r in csv.DictReader(open(MCAP_CSV, encoding='utf-8')):
        try: m = float(r['mcap_cr'])
        except (ValueError, KeyError): continue
        c = last.get(r['sym'])
        if c and m > 0: _SH[r['sym']] = m / c
    return _SH
def cap_cr(sym, close):
    s = shares().get(sym); return s * close if s and close else None
_RATIO = [None, None]
def set_ratio(pairs):
    """pairs = [(cap, turnover)] over the universe -> median cap/turnover, used for names without a cap; the imputed cap is
    limited to the universe median cap (a hot unlisted-in-snapshot name must not borrow a large-cap weight from its turnover)."""
    v = [c / t for c, t in pairs if c and t]; _RATIO[0] = st.median(v) if v else 1.0
    cs = [c for c, _ in pairs if c]; _RATIO[1] = st.median(cs) if cs else None
def raw_weight(cap, turn):
    t = max(turn or 0.0, 0.0)
    c = cap if cap else min(t * (_RATIO[0] or 1.0), _RATIO[1] or float('inf'))
    if not c or not t: return 0.0
    return (c ** A_CAP) * (t ** A_TURN)
def capped(w, cap_max=CAP_MAX):
    n = len(w); tot = sum(w)
    if not n: return []
    if not tot: return [1 / n] * n
    w = [x / tot for x in w]; c = max(cap_max, 1 / n)
    for _ in range(50):
        over = [x > c + 1e-12 for x in w]
        if not any(over): break
        ex = sum(x - c for x, o in zip(w, over) if o); free = sum(x for x, o in zip(w, over) if not o)
        if not free: break
        w = [c if o else x + ex * x / free for x, o in zip(w, over)]
    return w
CANDS = sorted({round(sf * bf, 4) for sf in (1, 1/2, 1/2.5, 1/4, 1/5, 1/10) for bf in (1, 1/2, 2/3, 1/3, 1/4, 1/5, 3/5)} - {1.0})
def ca_match(r):
    if not r or r <= 0: return None
    best = min(CANDS, key=lambda c: abs(log(r / c))); return best if abs(log(r / best)) < 0.06 else None
def bad_days(dates, closes, opens=None, band=BAND):
    """Dates whose close-to-close move is beyond the band and not explained by a split/bonus (open/prev-close ratio match)."""
    out = []
    for i in range(1, len(closes)):
        a, b = closes[i - 1], closes[i]
        if not a or not b: continue
        m = b / a - 1
        if abs(m) <= band: continue
        if opens and opens[i] and ca_match(opens[i] / a): continue
        if ca_match(b / a) and m < 0: continue
        out.append((dates[i], round(m * 100, 1)))
    return out
