"""Per-stock footprint files for the drawer (W4c; EDGE_ENGINE_DESIGN section 3.1).

  web/public/data/footprint/<SYM>.json   one file per liquid stock, the schema web/src/views/today/edge/footprint.tsx reads (= what snipes.footprint() emits):
                                         session, latest, reason, dvz, tz, svz, ls, dcr, strip (60 x {d, cls, dvz, tz, ls + svz, dcr, ret}), source,
                                         avwap? {event?, baseLow?, high52?} each {date, px, series}, forensics? {label, damageAdr, beta, ...}
                                         The optional blocks are OMITTED when not computable; forensics only when the stock fell >= 1 ADR in 3 sessions.
  web/public/data/footprint/_index.json  session, count, bytes, latest class per symbol

Footprint maths is footprint.py (the footprint_at kernel through cluster_radar.StockData.fp), the strip / header assembly is snipes.footprint_dict (the same
code the snipe cards use), ADR is adr.py, the loader, the liquid universe and the market-median return are cluster_radar's, through w4c_common.
This module only assembles files and computes the AVWAP rails. `listing` rail: not built (no listing-date anchor yet); `high52` is an extra rail the UI may draw.

Liquid universe: 20d median turnover >= Rs 1 Cr, EQ / BE, not an ETF, not fund-like, with a bar on the as-of session (w4c_common).

AVWAP rails (EXACT, not typical-price): the day VWAP is NSE's AVG_PRICE, so AVWAP from an anchor = sum(AVG_PRICE x qty) / sum(qty) over the
sessions from the anchor to each date. Three anchors: `high52` (the 52-week high pivot), `baseLow` (the 52-week low pivot), `event` (the
session that first traded on the latest results filing: After / Holiday filings -> next session, During / Pre -> same session). Prices are on
today's raw price scale: a split or bonus inside the window is handled exactly by restating the old quantities (sum(value) / sum(qty x scale)).
Fail closed: a missing AVG_PRICE / quantity or an unexplained price break inside the window drops that rail (never an approximation).
Pivots use the corporate-action chain from StockData.chain(); the window is the last 250 sessions and needs >= 200 valid bars.

Run (from SatMaps):  <python> web/tools/footprint_build.py [--upto YYYY-MM-DD] [--no-write]
Every cut-off behind the classes is PROVISIONAL and untested (footprint.py); nothing here is an edge claim.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import footprint as F  # noqa: E402
import snipes as SN  # noqa: E402
import w4c_common as W  # noqa: E402
from w4c_common import r  # noqa: E402

OUT_DIR = os.path.join(W.DATA_DIR, 'footprint')
EARNINGS = os.path.join(W.FEEDS_DIR, 'ep_earnings_merged.jsonl')
LAST_N = 60                  # sessions in each file's strip
FORENSICS_DAYS = 3
PIVOT_LOOKBACK = 250         # sessions for the 52-week high / low pivot
PIVOT_MIN_OBS = 200          # fewest valid bars in that window
SAFE_NAME = re.compile(r'^[A-Za-z0-9_&\-]+$')
RESERVED = {'CON', 'PRN', 'AUX', 'NUL', *(f'COM{k}' for k in range(1, 10)), *(f'LPT{k}' for k in range(1, 10))}
SOURCE = ('bhavcopy AVG_PRICE / NO_OF_TRADES / DELIV_QTY via cluster_radar loader; footprint.py provisional cut-offs; '
          'AVWAP exact from AVG_PRICE x quantity')


# ---------------------------------------------------------------- AVWAP rails
def pivots(sd, A, i, lookback=PIVOT_LOOKBACK, min_obs=PIVOT_MIN_OBS):
    """(high index, low index) of the 52-week high / low inside the last `lookback` sessions up to i, on the chain-adjusted scale
    (a bar's high / low is restated by A[j] / close[j]); the latest bar wins a tie. (None, None) with fewer than `min_obs` valid bars."""
    lo = max(0, i - lookback + 1)
    hi_v, lo_v = [], []
    for j in range(lo, i + 1):
        b = sd.bars[j]
        if b is None or not (F._pos(b.h) and F._pos(b.l) and F._pos(b.c)) or A[j] is None: continue
        k = A[j] / b.c
        hi_v.append((b.h * k, j)); lo_v.append((b.l * k, j))
    if len(hi_v) < min_obs: return None, None
    hi = max(hi_v, key=lambda x: (x[0], x[1]))[1]
    lo_ = min(lo_v, key=lambda x: (x[0], -x[1]))[1]
    return hi, lo_


def event_anchor(dates, filing_day, timing):
    """Session index that first traded on a results filing, or None. After / Holiday -> first session AFTER the filing day;
    During / Pre -> the filing day itself (first session on or after it). Unknown timing or a filing outside the loaded window -> None."""
    if not filing_day or timing not in ('After', 'Holiday', 'During', 'Pre'): return None
    if filing_day < dates[0]: return None
    strict = timing in ('After', 'Holiday')
    for k, d in enumerate(dates):
        if (d > filing_day) if strict else (d >= filing_day): return k
    return None


def avwap_rail(sd, A, anchor, i, from_idx):
    """(rail, reason). rail = dict(date, px, series=[[date, value] ...]) for the sessions from max(anchor, from_idx) to i, else (None, reason).
    value_j = sum(AVG_PRICE x qty) / sum(qty x s) over anchor..j, where s = (A[i] / A[j]) / (close[i] / close[j]) restates a quantity onto
    today's raw price scale (s = 1 when there was no split or bonus)."""
    if anchor is None or anchor > i or sd.bars[i] is None: return None, 'no_anchor'
    bi = sd.bars[i]
    if not (F._pos(bi.c) and A[i]): return None, 'no_close'
    num = den = 0.0
    pts, n_bars = [], 0
    for j in range(anchor, i + 1):
        b = sd.bars[j]
        if b is None: continue
        if j > anchor and sd.ret[j] is None: return None, 'price_break_or_missing_prev_close'
        if not (F._pos(b.avg) and F._pos(b.qty) and F._pos(b.c) and A[j]): return None, 'missing_avg_price_or_quantity'
        s = (A[i] / A[j]) / (bi.c / b.c)
        num += b.avg * b.qty; den += b.qty * s; n_bars += 1
        if j >= from_idx: pts.append((j, num / den))
    if n_bars == 0 or not pts: return None, 'no_bars'
    return dict(n=n_bars, px=pts[-1][1], pts=pts), None


def _rail_json(rail, anchor, dates):
    return dict(date=dates[anchor], px=r(rail['px']), series=[[dates[j], r(v)] for j, v in rail['pts']])


def load_results(path=EARNINGS, asof=None):
    """{symbol: latest filed results row (filing_day <= asof, not a projection)} from the merged earnings file."""
    best = {}
    for x in W.read_jsonl(path):
        s, fd = x.get('symbol'), x.get('filing_day')
        if not s or not fd or x.get('isUpcoming') or (asof and fd > asof): continue
        k = (fd, x.get('event_ts') or 0)
        if s not in best or k > best[s][0]: best[s] = (k, x)
    return {s: v[1] for s, v in best.items()}


# ---------------------------------------------------------------- one stock
def build_stock(sym, sd, ctx, results=None, why=None) -> dict:
    """The footprint file for one stock at the as-of session ctx.i. Schema = what snipes.footprint() emits (it IS snipes.footprint_dict: one assembly)
    plus two optional blocks, each OMITTED (never null-filled) when it cannot be computed:
      avwap      {event?, baseLow?, high52?}: Rail = {date, px, series}; px = the rail's value on the as-of session, series = [[date, value]] over the strip
      forensics  footprint.decline_forensics over the last 3 sessions, only when the stock is down >= 1 ADR over them and the label is known
    `why` (optional dict) counts the reasons a rail was dropped, as {(rail, reason): n}."""
    i, dates = ctx.i, ctx.dates
    A, _E = sd.chain()
    lo = max(0, i - LAST_N + 1)
    out = SN.footprint_dict(sd.prep, dates, LAST_N, fp=sd.fp, extra=True, source=SOURCE)
    # exact AVWAP rails
    rails = {}
    hi, lo_ = pivots(sd, A, i)
    anchors = {'high52': hi, 'baseLow': lo_}
    ev = (results or {}).get(sym)
    if ev:
        anchors['event'] = event_anchor(dates, ev.get('filing_day'), ev.get('timing'))
    for name, a in anchors.items():
        rail, reason = avwap_rail(sd, A, a, i, lo)
        if rail is None:
            if why is not None: why[(name, reason)] = why.get((name, reason), 0) + 1
            continue
        rails[name] = _rail_json(rail, a, dates)
    if rails: out['avwap'] = rails
    # decline forensics, last 3 sessions, only for a stock that fell >= 1 ADR
    fx = F.decline_forensics(sd.bars, i, FORENSICS_DAYS, ctx.mkt)
    if fx['label'] and fx['stock_ret'] is not None and fx['adr'] and fx['stock_ret'] <= -fx['adr']:
        fo = dict(label=fx['label'], damageAdr=r(max(0.0, -fx['idio_adr'])), idioAdr=r(fx['idio_adr']), beta=r(fx['beta']), betaSource=fx['beta_source'],
                  meanDvz=r(fx['mean_dvz']), meanTz=r(fx['mean_tz']), distShare=r(fx['dist_share']), ls=r(fx['ls']), stockRet=r(fx['stock_ret']),
                  marketRet=r(fx['market_ret']), downDays=fx['down_days'], n=fx['n'], reason=fx['reason'])
        out['forensics'] = {k: v for k, v in fo.items() if v is not None}
    return out


# ---------------------------------------------------------------- run
def run(upto=None, write=True, out_dir=OUT_DIR, ctx=None, results=None) -> dict:
    t0 = time.time()
    ctx = ctx or W.load_ctx(upto)
    results = load_results(EARNINGS, ctx.session) if results is None else results
    wrote, skipped_names, total_bytes, classes = 0, [], 0, {}
    latest, why = {}, {}
    for sym in ctx.liquid:
        if not SAFE_NAME.match(sym) or sym.upper() in RESERVED:
            skipped_names.append(sym); continue
        doc = build_stock(sym, ctx.S[sym], ctx, results, why)
        latest[sym] = doc['latest']
        classes[doc['latest']] = classes.get(doc['latest'], 0) + 1
        if write:
            total_bytes += W.write_json(os.path.join(out_dir, sym + '.json'), doc)
        wrote += 1
    stale = 0
    if write:
        keep = {s + '.json' for s in latest} | {'_index.json'}
        for fn in os.listdir(out_dir):
            if fn.endswith('.json') and fn not in keep:
                os.remove(os.path.join(out_dir, fn)); stale += 1
    idx = dict(session=ctx.session, generated=W.now_iso(), schema=1, n=wrote, bytes=total_bytes,
               status='PROVISIONAL - untested; classes from footprint.py constants, AVWAP exact from AVG_PRICE x quantity',
               universe='20d median turnover >= Rs 1 Cr, EQ/BE, not an ETF, not fund-like, bar on the as-of session',
               stripSessions=LAST_N, loadedSessions=ctx.N, skippedNames=skipped_names, staleRemoved=stale, latestClassCounts=classes, railsDropped={f'{k[0]}:{k[1]}': v for k, v in sorted(why.items())}, stocks=latest)
    if write:
        total_bytes += W.write_json(os.path.join(out_dir, '_index.json'), idx)
    return dict(session=ctx.session, files=wrote, bytes=total_bytes, seconds=round(time.time() - t0, 1), loadSeconds=ctx.load_seconds,
                classes=classes, skippedNames=skipped_names, staleRemoved=stale, railsDropped=idx['railsDropped'])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Per-stock footprint files (W4c)')
    ap.add_argument('--upto', help='as-of session YYYY-MM-DD (default: newest)')
    ap.add_argument('--no-write', action='store_true'); ap.add_argument('--out-dir', default=OUT_DIR)
    a = ap.parse_args(argv)
    try:
        res = run(a.upto, write=not a.no_write, out_dir=a.out_dir)
    except RuntimeError as e:
        print(f'footprint_build: {e}', file=sys.stderr); return 1
    print(f"session {res['session']}: {res['files']} files, {res['bytes'] / 1e6:.2f} MB, {res['seconds']}s (load {res['loadSeconds']}s), classes {res['classes']}"
          + (f", skipped names {res['skippedNames']}" if res['skippedNames'] else '') + (f", stale removed {res['staleRemoved']}" if res['staleRemoved'] else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
