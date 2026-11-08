"""Per-stock flow scores from the W1 feeds (build-graph node EGE_W3): fund footprint, promoter conviction, short covering.

Every score is UNTESTED and labelled DISCLOSED (exchange / SEBI / filings: quarterly holdings, bulk-block deals, PIT, SAST) or INFERRED (delivery z, futures
OI, short-sale quantity); the wording follows EGE plan s.K: "disclosed fund adds" and "promoter open-market buys" - ESOP allotments, gifts, inter-se
transfers, preferential offers and off-market deals are NOT purchases and never counted.

POINT IN TIME: every feed row goes through tools.feeds.feedlib.rows_as_of before it is used, so nothing is read before it was published.
  * shareholding and SAST rows carry published_at: used as stamped.
  * insider rows carry filed_at (a real timestamp): that is their publication time.
  * deals, deals_short, fo_oi, fo_ban rows carry only the trade date (deals_short / fo_ban also a first_seen_at that is OUR fetch time, later than the world
    saw them): their nominal publication is the END of the IST day of their date (deals_short: the end of the NEXT day, the NSE file is T+1). That is an
    Assumption - tell me if wrong. A row whose date is after `ts` is therefore never visible, and the replay of an old session sees the same rows the
    nightly run of that day would have seen.
OWN NORMAL (D1): volume / delivery as z against the stock's own history, flows as multiples of the stock's median daily traded value (MDVT). The one
cross-sectional z (quarterly change in institutional holding, only 4 quarters of history exist per stock) is stated as such.
"""
from __future__ import annotations

import datetime as dt
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
SAT = os.path.dirname(os.path.dirname(HERE))
if SAT not in sys.path: sys.path.insert(0, SAT)

from tools.feeds import feedlib as FL  # noqa: E402
import footprint as F  # noqa: E402

FEEDS_DIR = os.path.join(SAT, 'design', 'data', 'feeds')
SCORE_NAMES = ('fund_footprint', 'promoter_conviction', 'short_covering', 'fpi_rotation', 'slb_squeeze')
# scores whose feed is not on disk yet: they return None with a reason (absent_reason), never a number from nothing
FEED_SCORES = {'fpi_rotation': 'nsdl_fpi', 'slb_squeeze': 'slb'}
FEED_FILE = {'nsdl_fpi': 'nsdl_fpi.jsonl (NSDL FPI sector holding)', 'slb': 'slb.jsonl (SLB lending book)'}

# ---------------------------------------------------------------- PROVISIONAL constants - untested
DEAL_WINDOW = 20             # sessions of deals behind the fund footprint
DEAL_CLASSES = ('MF', 'INSURANCE', 'FPI')
DEAL_SCALE = 0.5             # a net 0.5 median-days-of-turnover bought = 1.0 on the deal leg (provisional scale)
PERSIST_DAYS = 10            # delivery-z persistence window
FUND_FIRE = 1.0              # blend >= this (and a positive disclosed leg) = fired
Z_CAP = 3.0
QOQ_MIN_DAYS, QOQ_MAX_DAYS = 70, 110      # the two quarters must be one quarter apart
PROMO_WINDOW = 60            # sessions of insider / SAST history
PROMO_FIRE = 0.25            # net promoter open-market buying >= 0.25 median days of turnover
PROMO_MIN_CR = 0.25          # ... and at least Rs 0.25 crore
SHORT_Z = 2.0                # short-sale quantity z in one of the prior 5 sessions
SHORT_DAYS = 5
Z_WIN = 60

DEFS = {
    'fund_footprint': 'DISCLOSED fund adds: quarterly change in mutual-fund + insurer + FPI holding as % of the free float (cross-sectional z), plus the last 20 sessions of net bulk/block buying by those classes as a multiple of the stock\'s median daily traded value, plus how long delivery has been above normal (INFERRED, own z over 10 sessions). AMC scheme-adder counts are not available yet (no AMC feed). UNTESTED: not a validated edge.',
    'promoter_conviction': 'DISCLOSED promoter open-market buys: promoter market purchases in SEBI PIT filings and open-market SAST acquisitions (the larger of the two - the same trade can sit in both) minus any rise in pledged shares, over 60 sessions, as a multiple of median daily traded value. ESOP, gifts, inter-se transfers and preferential offers are not purchases. UNTESTED: not a validated edge.',
    'fpi_rotation': 'DISCLOSED FPI sector rotation (NSDL FPI holding by sector, quarterly): NOT COMPUTED - the NSDL feed is absent, so this returns None with the reason. UNTESTED: not a validated edge.',
    'slb_squeeze': 'INFERRED SLB squeeze (long side): fee percent at or above the 90th pct, lending OI rising, at a 20-session high. NOT COMPUTED - the SLB feed is absent, so this returns None with the reason. UNTESTED: not a validated edge.',
    'short_covering': 'INFERRED short covering (F&O): the T5b tell today (up 1+ ADR while futures open interest fell) AND a short-sale quantity spike (z >= 2 against the stock\'s own 60 sessions) in one of the prior 5 sessions. UNTESTED: not a validated edge.',
}


# ---------------------------------------------------------------- point in time
def session_end_ts(session):
    """End of the IST day of `session` (the cut-off a replay of that session may see)."""
    d = dt.date.fromisoformat(str(session)[:10])
    return dt.datetime(d.year, d.month, d.day, 23, 59, 59, tzinfo=FL.IST)


def _nominal(row, field, lag_days=0):
    d = FL.parse_date(row.get(field))
    if d is None: return None
    return FL.to_ist_iso(d + dt.timedelta(days=lag_days))


def public_rows(rows, ts, *, date_field=None, lag_days=0, stamp_field=None):
    """The rows public at `ts` (feedlib.rows_as_of). A row that carries published_at keeps it. Otherwise its publication is `stamp_field` (a real timestamp such
    as the insider filed_at) or, failing that, the end of the IST day of `date_field` plus `lag_days` days. A row with no readable stamp is excluded."""
    staged = []
    for r in rows:
        if r.get('published_at'):
            staged.append(r); continue
        pub = None
        if stamp_field and r.get(stamp_field): pub = FL.to_ist_iso(r.get(stamp_field))
        if pub is None and date_field: pub = _nominal(r, date_field, lag_days)
        if pub is None: continue
        c = dict(r); c['published_at'] = pub
        staged.append(c)
    return FL.rows_as_of(staged, ts)


FEED_RULES = {            # feed -> (file, date_field, lag_days, stamp_field)
    'fo_oi': ('fo_oi.jsonl', 'date', 0, None),
    'fo_ban': ('fo_ban.jsonl', 'trade_date', 0, None),
    'deals': ('deals.jsonl', 'date', 0, None),
    'deals_short': ('deals_short.jsonl', 'date', 1, None),
    'insider': ('insider.jsonl', 'filed_date', 0, 'filed_at'),
    'shareholding': ('shareholding.jsonl', 'filed_date', 0, None),
    'sast': ('sast.jsonl', 'filed_date', 0, None),
    'nsdl_fpi': ('nsdl_fpi.jsonl', 'date', 0, None),
    'slb': ('slb.jsonl', 'date', 1, None),
}


def _meta_asof(name):
    import json
    try:
        return json.load(open(os.path.join(FEEDS_DIR, f'{name}.meta.json'), encoding='utf-8')).get('asof')
    except (OSError, ValueError):
        return None


def load_feeds(session, ts, feeds_dir=None):
    """{feed: rows public at ts, 'asof': {feed: meta asof}, 'deals_ok': bool}. A missing file is [] (and its `*_ok` False)."""
    base = feeds_dir or FEEDS_DIR
    out = {'asof': {}}
    for name, (fname, df, lag, sf) in FEED_RULES.items():
        rows = FL.read_jsonl(os.path.join(base, fname)) if os.path.exists(os.path.join(base, fname)) else None
        out[name + '_ok'] = rows is not None
        out[name] = public_rows(rows or [], ts, date_field=df, lag_days=lag, stamp_field=sf)
        out['asof'][name] = _meta_asof(name)
    return out


# ---------------------------------------------------------------- helpers
def _num(x):
    return x is not None and isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _r(x, nd=3):
    return None if not _num(x) else round(float(x), nd)


def _mdvt_cr(turn, t, n=20):
    ts = [turn[j] for j in range(max(0, t - n), t) if turn is not None and turn[j]]
    return statistics.median(ts) / 100.0 if len(ts) >= 10 else None       # Rs lakh -> Rs crore


def _inst(r):
    parts = [r.get(k) for k in ('mf_pct', 'insurance_pct', 'fpi_pct')]
    return sum(p or 0.0 for p in parts) if any(p is not None for p in parts) else None


# ---------------------------------------------------------------- fund footprint
def fund_footprint_raw(sh_rows, deals, dates, t, turn, dvz):
    """Raw components of the fund footprint for one stock as of session t. `sh_rows` = this symbol's shareholding rows public by then; `deals` = its deal rows
    public by then; `dvz` = delivery z per session (None where unknown)."""
    out = dict(qoqPctOfFloat=None, qoqInstPp=None, quarter=None, prevQuarter=None, dealNetCr=None, dealNetOverMdvt=None, dealByClass={}, persistDays=None,
               persistMeanDvz=None, schemeAdders=None, missing=['AMC scheme-adder count (no AMC feed yet)'])
    rows = sorted([r for r in sh_rows if r.get('period_end') or r.get('quarter_end')], key=lambda r: r.get('period_end') or r.get('quarter_end'))
    if len(rows) >= 2:
        a, b = rows[-1], rows[-2]
        da, db = FL.parse_date(a.get('period_end') or a.get('quarter_end')), FL.parse_date(b.get('period_end') or b.get('quarter_end'))
        ia, ib = _inst(a), _inst(b)
        pub = a.get('public_pct')
        if da and db and QOQ_MIN_DAYS <= (da - db).days <= QOQ_MAX_DAYS and ia is not None and ib is not None and _num(pub) and pub > 0:
            out.update(qoqInstPp=ia - ib, qoqPctOfFloat=(ia - ib) / pub * 100.0, quarter=da.isoformat(), prevQuarter=db.isoformat())
    elif not rows:
        out['missing'].append('no shareholding filing public yet')
    lo = dates[max(0, t - DEAL_WINDOW + 1)]
    mine = [x for x in deals if lo <= (x.get('date') or '') <= dates[t] and x.get('client_class') in DEAL_CLASSES and not x.get('round_trip') and _num(x.get('value_cr'))]
    net = sum((x['value_cr'] if x.get('side') == 'BUY' else -x['value_cr']) for x in mine)
    by = {}
    for x in mine: by[x['client_class']] = round(by.get(x['client_class'], 0.0) + (x['value_cr'] if x.get('side') == 'BUY' else -x['value_cr']), 3)
    out.update(dealNetCr=net, dealByClass=by)
    md = _mdvt_cr(turn, t)
    if md: out['dealNetOverMdvt'] = net / md
    zs = [dvz[j] for j in range(max(0, t - PERSIST_DAYS + 1), t + 1) if j < len(dvz) and dvz[j] is not None]
    if len(zs) >= 6:
        out.update(persistDays=sum(1 for z in zs if z >= 1.0), persistMeanDvz=sum(zs) / len(zs))
    return out


def _clip(x, cap=Z_CAP):
    return max(-cap, min(cap, x))


def fund_footprint_blend(raw, qoq_norm=None):
    """z-blend of the available legs: quarterly change in institutional float (cross-sectional z via qoq_norm=(mean, std)), net deals / MDVT on a fixed provisional
    scale, mean delivery z over 10 sessions (already the stock's own z). Needs 2 legs. Fired = blend >= 1 and a DISCLOSED leg positive."""
    legs = {}
    if raw['qoqPctOfFloat'] is not None and qoq_norm and qoq_norm[1] > 0: legs['qoq'] = _clip((raw['qoqPctOfFloat'] - qoq_norm[0]) / qoq_norm[1])
    if raw['dealNetOverMdvt'] is not None: legs['deals'] = _clip(raw['dealNetOverMdvt'] / DEAL_SCALE)
    if raw['persistMeanDvz'] is not None: legs['persistence'] = _clip(raw['persistMeanDvz'])
    score = (sum(legs.values()) / len(legs)) if len(legs) >= 2 else None
    disclosed_pos = (legs.get('qoq', 0.0) > 0) or (legs.get('deals', 0.0) > 0)
    return dict(fired=bool(score is not None and score >= FUND_FIRE and disclosed_pos), score=_r(score), legs={k: _r(v) for k, v in legs.items()},
                qoqPctOfFloat=_r(raw['qoqPctOfFloat']), qoqInstPp=_r(raw['qoqInstPp']), quarter=raw['quarter'], dealNetCr=_r(raw['dealNetCr'], 2),
                dealNetOverMdvt=_r(raw['dealNetOverMdvt']), dealByClass=raw['dealByClass'], persistDays=raw['persistDays'], persistMeanDvz=_r(raw['persistMeanDvz']),
                missing=raw['missing'], label='disclosed: holdings + deals; inferred: delivery z',
                units='qoq: pp of free float, cross-sectional z; deals: x median daily traded value; persistence: own z')


# ---------------------------------------------------------------- promoter conviction
_EQUITY = ('equity', 'equity shares')


def promoter_conviction_at(insider, sast, sh_rows, dates, t, close, turn):
    """Promoter open-market buys (insider PIT 'Market Purchase' by promoters; SAST open-market acquisitions by promoters - the LARGER of the two, the same trade
    can be in both) minus the rise in pledged shares, over the last 60 sessions, as a multiple of median daily traded value. Rows must already be public at t."""
    lo, hi = dates[max(0, t - PROMO_WINDOW + 1)], dates[t]
    buys = [x for x in insider if x.get('is_promoter') and x.get('acq_disp') == 'ACQ' and (x.get('mode') or '').strip().lower() == 'market purchase'
            and (x.get('security_type') or 'Equity').strip().lower() in _EQUITY and lo <= (x.get('filed_date') or '') <= hi and _num(x.get('value'))]
    sells = [x for x in insider if x.get('is_promoter') and x.get('acq_disp') == 'DISP' and (x.get('mode') or '').strip().lower() == 'market sale'
             and lo <= (x.get('filed_date') or '') <= hi and _num(x.get('value'))]
    buy_cr = sum(x['value'] for x in buys) / 1e7
    sell_cr = sum(x['value'] for x in sells) / 1e7
    sa = [x for x in sast if x.get('is_promoter') and x.get('direction') == 'ACQ' and (x.get('mode') or '') == 'Open Market' and lo <= (x.get('filed_date') or '') <= hi
          and _num(x.get('shares_acquired'))]
    sast_cr = sum(x['shares_acquired'] for x in sa) * close / 1e7 if (sa and _num(close)) else 0.0
    pledge_cr = None
    rows = sorted([r for r in sh_rows if r.get('period_end') or r.get('quarter_end')], key=lambda r: r.get('period_end') or r.get('quarter_end'))
    if len(rows) >= 2 and _num(close) and rows[-1].get('promoter_pledged_shares') is not None and rows[-2].get('promoter_pledged_shares') is not None:
        pledge_cr = (rows[-1]['promoter_pledged_shares'] - rows[-2]['promoter_pledged_shares']) * close / 1e7
    gross = max(buy_cr, sast_cr)
    net = gross - (pledge_cr or 0.0)
    md = _mdvt_cr(turn, t)
    ratio = (net / md) if md else None
    fired = bool(ratio is not None and ratio >= PROMO_FIRE and net >= PROMO_MIN_CR and gross > 0)
    return dict(fired=fired, netOverMdvt=_r(ratio), netCr=_r(net, 2), insiderBuyCr=_r(buy_cr, 2), sastOpenMarketCr=_r(sast_cr, 2), pledgeRiseCr=_r(pledge_cr, 2),
                promoterSellCr=_r(sell_cr, 2), buyFilings=len(buys), sastFilings=len(sa), pledgeKnown=pledge_cr is not None,
                label='disclosed: SEBI PIT + SAST; open-market purchases only (ESOP, gift, inter-se, preferential and off-market excluded)',
                units='x median daily traded value')


# ---------------------------------------------------------------- short covering
def short_series(sym_rows, dates, t, covered):
    """Daily short-sold quantity for one symbol (its rows only) aligned to dates[:t+1]: None on a date the feed does not cover at all (never 0 for 'unknown'),
    0 on a covered date with no row for the symbol."""
    q = {}
    for x in sym_rows:
        if _num(x.get('quantity')): q[x['date']] = q.get(x['date'], 0.0) + x['quantity']
    return [(q.get(dates[j], 0.0) if dates[j] in covered else None) for j in range(t + 1)]


def short_covering_at(t5b, shorts, t):
    """T5b today AND a short-sale spike (z >= 2 against the stock's own 60 sessions) in one of the prior 5 sessions. `t5b` is the structure.t5_short_cover
    result (None for a non-F&O stock)."""
    if t5b is None: return None
    zs = [F.zscore(shorts, j, Z_WIN, 20) for j in range(max(0, t - SHORT_DAYS), t)]
    zs = [z for z in zs if z is not None]
    zmax = max(zs) if zs else None
    return dict(fired=bool(t5b.get('fired') and zmax is not None and zmax >= SHORT_Z), t5bFired=bool(t5b.get('fired')), shortSaleZMax5=_r(zmax), shortSaleDataKnown=zmax is not None,
                futOiChangeZ=t5b.get('futOiChangeZ'), returnAdr=t5b.get('returnAdr'), label='inferred: futures open interest + reported short-sale quantity',
                units='z against the stock\'s own prior 60 sessions')


# ---------------------------------------------------------------- the nightly join
class FlowContext:
    """Per-symbol indexes over the public feed rows."""
    def __init__(self, feeds, session, ts):
        self.session, self.ts, self.feeds = session, ts, feeds
        by = lambda rows: _group(rows)
        self.sh, self.sast, self.insider, self.deals, self.short = by(feeds['shareholding']), by(feeds['sast']), by(feeds['insider']), by(feeds['deals']), by(feeds['deals_short'])
        self.short_rows = feeds['deals_short']
        self.covered = {x.get('date') for x in feeds['deals_short']}


def absent_reason(feeds, name):
    """None when the feed a score needs is on disk; else the reason the score is None ('feed absent: ...')."""
    feed = FEED_SCORES.get(name)
    if feed is None or feeds.get(feed + '_ok'): return None
    return f'feed absent: {FEED_FILE[feed]} is not on disk'


def _group(rows):
    out = {}
    for r in rows: out.setdefault(r.get('symbol'), []).append(r)
    return out


def scores_for(fc, flow_in) -> dict:
    """{sym: {fund_footprint, promoter_conviction, short_covering}} for {sym: (SHist, t, t5_short_cover result or None)}. The only cross-sectional step is the z of the quarterly change in
    institutional float (one pass for the mean / std, winsorised at the 2.5th / 97.5th percentile)."""
    raws, qs = {}, []
    for s, (H, t, _t5) in flow_in.items():
        raw = fund_footprint_raw(fc.sh.get(s, []), fc.deals.get(s, []) if fc.feeds['deals_ok'] else [], H.dates, t, H.turn, [H.dvz(j) for j in range(t + 1)])
        raws[s] = raw
        if raw['qoqPctOfFloat'] is not None: qs.append(raw['qoqPctOfFloat'])
    norm = None
    if len(qs) >= 30:
        qs.sort()
        lo, hi = qs[int(0.025 * (len(qs) - 1))], qs[int(0.975 * (len(qs) - 1))]
        w = [min(max(x, lo), hi) for x in qs]
        m = sum(w) / len(w)
        sd = math.sqrt(sum((x - m) ** 2 for x in w) / len(w))
        norm = (m, sd)
    out = {}
    for s, (H, t, t5) in flow_in.items():
        row = dict(fund_footprint=fund_footprint_blend(raws[s], norm),
                   promoter_conviction=promoter_conviction_at(fc.insider.get(s, []), fc.sast.get(s, []), fc.sh.get(s, []), H.dates, t, H.c[t], H.turn))
        row['short_covering'] = short_covering_at(t5, short_series(fc.short.get(s, []), H.dates, t, fc.covered), t) if t5 is not None else None
        # NSDL FPI and SLB scores are not computed yet (scoring not written): None. absent_reason says why the feed is missing.
        row['fpi_rotation'] = None
        row['slb_squeeze'] = None
        out[s] = row
    return out
