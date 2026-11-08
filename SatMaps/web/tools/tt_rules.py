"""Trend template: the single source of its rules (Sattam, 2026-10-11: the Leaders board rules on both screens).
Used by build_leaders.py (per-stock 8 checks + market-wide %) and build_monitor.py (market-wide % since 2016, KPI, panel, bands).

Per stock (8 checks, on the stock's own bars, newest bar = end-1):
  1 close > 150-day and > 200-day avg   2 150-day > 200-day   3 200-day above its value 21 bars ago
  4 50-day > 150-day and > 200-day      5 close > 50-day      6 close >= 1.30 x 52-week low (lowest low, 250 bars)
  7 close >= 0.75 x 52-week high (highest high, 250 bars)     8 RS rank >= 70
Market-wide % (the Leaders board's market line): share of the universe passing checks 1-7 (RS rank is not stored per day).
  Universe on a day = symbols on the SatMaps stock list, not SME, with a bar that day, liquidity (20-session median traded value)
  >= Rs 1 Cr that day, and >= 271 bars of history up to that day."""
import numpy as np, pandas as pd

TT = dict(ttRs=70, ttLow=1.30, ttHigh=0.75, ttRising=21, win52=250, mktMinBars=271, mktLiqCr=1.0, liqWin=20)

def _sma(x, n, end):
    return sum(x[end - n:end]) / n if end >= n else None

def trend_template(c, h, l, rs, end=None):
    """Per-stock checks on lists of closes/highs/lows. Returns ([[label, True/False/None] x 8], hi52, lo52)."""
    end = len(c) if end is None else end; p = c[end - 1]
    s50, s150, s200 = _sma(c, 50, end), _sma(c, 150, end), _sma(c, 200, end)
    s200m = _sma(c, 200, end - TT['ttRising']) if end >= 200 + TT['ttRising'] else None
    W = TT['win52']; hi52, lo52 = max(h[max(0, end - W):end]), min(l[max(0, end - W):end]); full = end >= W
    T = [["Price above 150 & 200-day", (p > s150 and p > s200) if s150 and s200 else None],
         ["150-day above 200-day", (s150 > s200) if s150 and s200 else None],
         ["200-day rising for a month", (s200 > s200m) if s200 and s200m else None],
         ["50-day above 150 & 200-day", (s50 > s150 and s50 > s200) if s50 and s150 and s200 else None],
         ["Price above 50-day", (p > s50) if s50 else None],
         ["30%+ above the 52-week low", (p >= lo52 * TT['ttLow']) if full or p >= lo52 * TT['ttLow'] else None],
         ["Within 25% of the 52-week high", p >= hi52 * TT['ttHigh']],
         ["RS rank 70+", (rs >= TT['ttRs']) if rs is not None else None]]
    return T, hi52, lo52

def liquidity(turn):
    """turn: wide DataFrame (dates x symbols) of traded value in Rs Cr, NaN when no bar -> 20-session median over the market calendar."""
    return turn.rolling(TT['liqWin'], min_periods=1).median()

def price_pass(C, H, L):
    """Wide frames (dates x symbols, NaN = no bar). Returns (pass7, bars): checks 1-7 on each stock's own bars, and its bar count."""
    P = pd.DataFrame(False, index=C.index, columns=C.columns); NB = pd.DataFrame(0, index=C.index, columns=C.columns, dtype='int64')
    for s in C.columns:
        m = C[s].notna().to_numpy()
        if not m.any(): continue
        c = C[s][m]; h = H[s][m]; l = L[s][m]
        s50, s150, s200 = (c.rolling(n, min_periods=n).mean() for n in (50, 150, 200))
        s200m = s200.shift(TT['ttRising'])
        hi = h.rolling(TT['win52'], min_periods=1).max(); lo = l.rolling(TT['win52'], min_periods=1).min()
        ok = (c > s150) & (c > s200) & (s150 > s200) & (s200 > s200m) & (s50 > s150) & (s50 > s200) & (c > s50) & (c >= lo * TT['ttLow']) & (c >= hi * TT['ttHigh'])
        P.loc[m, s] = ok.to_numpy(); NB.loc[m, s] = np.arange(1, m.sum() + 1)
    return P, NB

def market_pct(C, H, L, liq, eligible):
    """Market-wide % passing checks 1-7 per day. eligible: wide bool frame (on the stock list and not SME); liq: liquidity() output (20-session median traded value, Rs Cr).
    Returns DataFrame(index=dates, columns=[pct, n, p])."""
    P, NB = price_pass(C, H, L)
    U = eligible & C.notna() & (liq >= TT['mktLiqCr']) & (NB >= TT['mktMinBars'])
    n = U.sum(axis=1); p = (U & P).sum(axis=1)
    return pd.DataFrame(dict(pct=(100 * p / n.replace(0, np.nan)).round(1), n=n, p=p))

# ---- one market series for both screens ----------------------------------------------------------------------------------
# Runs on the complete local bhavcopy store (bhav_store.py, both file names/layouts; EQ/BE, split/bonus adjusted by
# build_monitor.adjust) for BOTH the Leaders board and the Market tab, cached per session so the two match exactly.
import os, json, pickle
_H = os.path.dirname(os.path.abspath(__file__)); _DATA = os.path.join(_H, '..', 'public', 'data')

def eligible_symbols():
    """The SatMaps stock list: today_slice rows that also carry an edge.json stock record (= build_leaders' ROWS & S & EV)."""
    rows = {r['s'] for r in json.load(open(os.path.join(_DATA, 'today_slice.json'), encoding='utf-8'))['rows']}
    ed = json.load(open(os.path.join(_DATA, 'edge.json'), encoding='utf-8')).get('stocks') or {}
    return rows & set(ed) if ed else rows

def market_series(wd=None, session=None):
    """DataFrame(date -> pct, n, p) since the first loaded year. wd = build_monitor's adjusted wide frames (loaded here if None)."""
    session = session or json.load(open(os.path.join(_DATA, 'today_slice.json'), encoding='utf-8'))['session']
    cache = os.path.join(_H, f'.tt_market_{session}.pkl')
    if os.path.exists(cache): return pickle.load(open(cache, 'rb'))
    if wd is None:
        import sys
        sys.path.insert(0, _H)
        import build_monitor as BM
        wd, _ = BM.load(); BM.adjust(wd)
    el = eligible_symbols(); cols = [c for c in wd['close'].columns if c in el]
    C, Hh, L = wd['close'][cols], wd['high'][cols], wd['low'][cols]
    E = pd.DataFrame(True, index=C.index, columns=cols)   # SME series are not loaded (EQ/BE only)
    out = market_pct(C, Hh, L, liquidity(wd['turnover_lacs'][cols] / 100.0), E)
    for f in os.listdir(_H):
        if f.startswith('.tt_market_') and f.endswith('.pkl'): os.remove(os.path.join(_H, f))
    pickle.dump(out, open(cache, 'wb')); return out

def _warm():
    market_series()

if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument('--warm', action='store_true'); ap.parse_args(); _warm()
