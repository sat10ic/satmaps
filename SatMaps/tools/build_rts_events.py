# tools/build_rts_events.py - EVENT BOARD E1: cohort event join -> design/prototype/rts_events.js
#
# Attribution-ID: attr-satmaps-rts-events-e1-20260920-169
# Design: design/DESIGN_EVENT_BOARD_IPO_EP_20260920.md §2.4 (anchored AVWAP) + §2.5 (institutional
# deals family); rules: design/SETTINGS_TIERS_20260920.md §B (IPO) + §C (EP).
#
# DATA-ONLY SLICE. No UI file is read or written here; nothing in the payload is a trigger.
#   * AVWAP: cumulative sum((H+L+C)/3 * V) / sum(V) from the anchor index, 2dp, nulls before the
#     anchor - mirrors ui/js/indicators.js:21 (calculateAVWAP) and is computed in Python, never in
#     the UI. Anchor precedence EP -> IPO -> 40D low, first match wins (v1 chart_tv.js order).
#   * Deals: chartsmaze bulk-deals + block-deals, value_cr = round(qty*price/1e7, 4); client names
#     verbatim; client_class ONLY from an exact-match allowlist (empty by design -> 'unknown').
#   * Missing = null + a reason in unavailable[]; never fabricated, zero-filled or interpolated.
#
# Usage: "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/build_rts_events.py
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent))

from build_theme_matrix import load_canonical_data  # noqa: E402
from build_rts_histories import COHORT  # noqa: E402  (read-only: the frozen 32-name cohort)

# Section-47 cohort vocabulary + boundaries - REUSED from the unidesk pure modules, never
# restated. The labeler's own EP input is an archived episodic_pivot VALID event - a DIFFERENT
# detector from the desk's Earnings Pulse feed; the two sources are named and never merged
# (see cohortLabels.method).
from unidesk.research.ipo_ep import (  # noqa: E402
    IPO_EP_BOUNDARIES, IPO_EP_COHORTS, IPO_EP_VERSION, MIN_N as IPO_EP_MIN_N,
)
from unidesk.research.ipo_geometry import (  # noqa: E402
    IPO_GEOMETRY_BOUNDARIES, depth_class,
)

ATTR = 'attr-satmaps-rts-events-e1-20260920-169'
ASOF = '2026-09-18'
PANE_SESSIONS = 33          # the desk's OHLC pane window
CYCLE_SESSIONS = 40         # 40D cycle-low fallback window
EP_FEED = ROOT / 'design' / 'data' / 'ep_earnings.jsonl'
V1_PAYLOAD = ROOT / 'market_map_2026-09-18.html'
OUT_JS = ROOT / 'design' / 'prototype' / 'rts_events.js'
OUT_UNIVERSE = ROOT / 'design' / 'data' / 'rts_events_universe.json'
R_BACKTEST = ROOT / 'design' / 'data' / 'ep_avwap_backtest_20260920.json'

KG = ROOT.parent
CHARTSMAZE = KG / 'data' / 'reference' / 'chartsmaze_evidence'
ANNOUNCEMENTS = KG / 'data' / 'reference' / 'announcements'
LISTING_CALENDAR = KG / 'data' / 'market' / 'reference' / 'listing_calendar.parquet'
IPO_CONTEXT = KG / 'data' / 'reference' / 'ipo_context' / 'ipo_context_20260905T201533Z.jsonl'
NEW_LISTINGS = KG / 'unidesk_terminal' / 'src' / 'data' / 'new_listings.json'
IPO_GEOMETRY = KG / 'unidesk_terminal' / 'src' / 'data' / 'ipo_geometry.json'
THEME_STATE = KG / 'data' / 'reference' / 'theme_state' / 'session=2026-09-08' / 'theme_state_export.json'

# Exact-match client allowlist for owner curation. EMPTY BY DESIGN: every client is 'unknown'
# until a name is curated here. No fuzzy, substring or case-folded matching - ever.
CLIENT_CLASSES = {}

# deal stores: dataset -> parquet subtype label
DEAL_STORES = (('bulk-deals', 'BULK_DEAL'), ('block-deals', 'BLOCK_DEAL'))

REASON_FEED_ABSENT = 'field absent in the EP feed row'
REASON_DURING = 'During-market filing - structurally absent in the EP feed (SETTINGS_TIERS §C)'
REASON_ED_HELD = 'null when the ED low held (field absent by construction)'

# EP wing band rule (CONFIG; board doc section 2.1 "three bands"): the unidesk engine's
# EP_DELAYED set is not exported to disk, so bands are computed from this payload under a
# declared tolerance - never claimed as the engine set.
EP_BAND_AVWAP_TOL_PCT = 2.0


# --------------------------------------------------------------------- utils ---
def _f(v):
    """float or None - never a numpy scalar (JSON-safe, deterministic)."""
    if v is None:
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return None if x != x else x


def classify_client(name):
    """Exact match only. Unknown stays unknown - no fuzzy matching, no inference."""
    return CLIENT_CLASSES.get(name, 'unknown')


def read_v1_payload(path=None):
    """v1 market map -> {symbol: row dict}. Row keys are the payload's own column names."""
    path = Path(path or V1_PAYLOAD)
    html = path.read_text(encoding='utf-8', errors='replace')
    m = re.search(r'window\.DATA\s*=\s*(\{.*?\})\s*;', html, re.S)
    if not m:
        raise RuntimeError('window.DATA not found in %s' % path)
    data = json.loads(m.group(1))
    cols = data['rows']['cols']
    out = {}
    for row in data['rows']['data']:
        rec = {c: row[i] for i, c in enumerate(cols)}
        out[str(rec['s'])] = rec
    return out


def load_deals(asof=ASOF):
    """chartsmaze bulk + block deals -> (by_symbol, counts).

    by_symbol[sym] = rows sorted by (date, client, side); every row carries the raw
    quantity/price strings, the derived value_cr and its PIT available_at.
    """
    by_symbol = {}
    counts = {}
    for dataset, subtype in DEAL_STORES:
        df = pd.read_parquet(CHARTSMAZE / ('dataset=' + dataset) / 'evidence.parquet')
        used = 0
        for r in df.itertuples():
            avail = str(r.available_at)
            if avail > asof:          # PIT: not knowable at asof -> never joined
                continue
            p = json.loads(r.payload_json)
            try:
                qty = int(str(p['quantity_raw']).replace(',', ''))
                price = float(str(p['price_raw']).replace(',', ''))
            except (KeyError, TypeError, ValueError):
                continue              # unparsable row: dropped, never guessed
            used += 1
            by_symbol.setdefault(str(r.symbol), []).append({
                'date': str(r.event_date),
                'kind': subtype,
                'side': str(p.get('side')),
                'qty': qty,
                'price': price,
                'value_cr': round(qty * price / 1e7, 4),
                'client': str(p.get('client')),
                'client_class': classify_client(str(p.get('client'))),
                'available_at': avail,
            })
        counts[dataset.split('-')[0]] = used
    for sym in by_symbol:
        by_symbol[sym].sort(key=lambda d: (d['date'], d['client'], d['side'], d['kind']))
    return by_symbol, counts


def load_ep_feed():
    """EP feed rows (Earnings Pulse, third-party facts) -> {symbol: row}.

    One row per symbol: latest filing_day, tie-broken by the largest event_ts (deterministic).
    """
    by_symbol = {}
    for line in open(EP_FEED, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        sym = r.get('symbol')
        if not sym:
            continue
        key = (str(r.get('filing_day') or ''), int(r.get('event_ts') or 0))
        cur = by_symbol.get(sym)
        if cur is None or key > cur[0]:
            by_symbol[sym] = (key, r)
    return {s: v[1] for s, v in by_symbol.items()}


def reacting_session(dates, filing_day, timing):
    """SETTINGS_TIERS §C: filing_day when Before/During; the next session present in the store
    dates when After. Returns (idx, basis, reason) - reason set only when not resolvable."""
    if not filing_day:
        return None, None, 'EP feed row carries no filing_day'
    if filing_day not in dates:
        return None, None, ('EP filing_day %s absent from the store session dates - '
                            'coverage guard (SETTINGS_TIERS §C)' % filing_day)
    i = dates.index(filing_day)
    if timing in ('Before', 'During'):
        return i, 'filing_day', None
    if i + 1 < len(dates):
        return i + 1, 'next_session', None
    return None, None, 'EP filing_day %s is the last store session - no reacting session follows' % filing_day


def avwap_series(highs, lows, closes, volumes, anchor_idx):
    """ui/js/indicators.js:21 (calculateAVWAP) mirrored in Python: cumulative typical-price VWAP
    from the anchor index, 2dp, None before the anchor. Zero/absent volume -> typical price."""
    out = [None] * len(closes)
    cum_vol = 0.0
    cum_typ = 0.0
    for i in range(anchor_idx, len(closes)):
        h, l, c = _f(highs[i]), _f(lows[i]), _f(closes[i])
        if h is None or l is None or c is None:
            continue
        typ = (h + l + c) / 3.0
        vol = _f(volumes[i]) or 0.0
        cum_vol += vol
        cum_typ += typ * vol
        out[i] = round(cum_typ / cum_vol, 2) if cum_vol > 0 else round(typ, 2)
    return out


def pane_start_index(n, sessions=PANE_SESSIONS):
    return max(0, n - sessions)


# ---------------------------------------------------------------- sub-builders ---
def _deals_block(sym, deals_map, window_start, window_end, d5_dates):
    rows = [d for d in deals_map.get(sym, []) if window_start <= d['date'] <= window_end]
    agg = {'buy_cr': 0.0, 'sell_cr': 0.0, 'net_cr': 0.0, 'n': 0}
    for d in rows:
        if d['date'] in d5_dates:
            agg['n'] += 1
            if d['side'] == 'BUY':
                agg['buy_cr'] = round(agg['buy_cr'] + d['value_cr'], 4)
            elif d['side'] == 'SELL':
                agg['sell_cr'] = round(agg['sell_cr'] + d['value_cr'], 4)
    agg['net_cr'] = round(agg['buy_cr'] - agg['sell_cr'], 4)
    return rows, agg


def _ep_block(sym, ep_row, store, na):
    """EP block + reacting session + day-0 reaction from the store. Nulls carry reasons."""
    dates = [str(d) for d in store['dates']]
    idx, basis, why = reacting_session(dates, str(ep_row.get('filing_day') or ''), ep_row.get('timing'))
    day0 = None
    age = None
    if why:
        na(sym, 'ep.reacting_session', why)
        na(sym, 'ep.day0_pct', 'reacting session unresolvable - day-0 reaction not computable')
        na(sym, 'ep.age_sessions', 'reacting session unresolvable - event age not computable')
    if idx is not None:
        if idx > 0 and _f(store['closes'][idx - 1]):
            day0 = round((_f(store['closes'][idx]) / _f(store['closes'][idx - 1]) - 1.0) * 100.0, 2)
        else:
            na(sym, 'ep.day0_pct', 'no previous store close at the reacting session - reaction not computable')
        age = (len(dates) - 1) - idx
    broken = ep_row.get('ed_low_broken')
    ep = {
        'filing_day': ep_row.get('filing_day'),
        'timing': ep_row.get('timing'),
        'quarter_label': ep_row.get('quarter_label'),
        'period_end': ep_row.get('period_end'),
        'company_name': ep_row.get('company_name'),
        'quality': ep_row.get('quality'),
        'market_cap': ep_row.get('market_cap'),
        'cap_type': ep_row.get('cap_type'),
        'eps_yoy': ep_row.get('eps_yoy'),
        'revenue_yoy': ep_row.get('revenue_yoy'),
        'post_earnings_pct': ep_row.get('post_earnings_pct'),
        'post_earnings_gap_pct': ep_row.get('post_earnings_gap_pct'),
        'post_earnings_first_day_pct': ep_row.get('post_earnings_first_day_pct'),
        'ed_low': ep_row.get('ed_low'),
        'ed_high': ep_row.get('ed_high'),
        'ed_low_broken': broken,
        'ed_low_broken_date': ep_row.get('ed_low_broken_date'),
        'ed_status': None if broken is None else ('BROKE' if broken else 'HELD'),
        'gap_status_label': ep_row.get('gap_status_label'),
        'd1_candle_label': ep_row.get('d1_candle_label'),
        'reacting_session': dates[idx] if idx is not None else None,
        'reacting_basis': basis,
        'day0_pct': day0,
        'age_sessions': age,
        'source': 'Earnings Pulse · design/data/ep_earnings.jsonl',
    }
    during = ep_row.get('timing') == 'During'
    for k, v in ep.items():
        if v is not None:
            continue
        if k == 'ed_low_broken_date':
            na(sym, 'ep.' + k, REASON_ED_HELD)
        elif k in ('post_earnings_gap_pct', 'gap_status_label', 'd1_candle_label') and during:
            na(sym, 'ep.' + k, REASON_DURING)
        elif k not in ('reacting_session', 'day0_pct'):
            na(sym, 'ep.' + k, REASON_FEED_ABSENT)
    return ep


def _anchor(sym, store, ep, payload_row, listed, na):
    """§2.4 precedence, first match wins: EP -> IPO -> 40D cycle low."""
    dates = [str(d) for d in store['dates']]
    n = len(dates)
    p0 = pane_start_index(n)
    if ep is not None and ep['reacting_session'] is not None:
        i = dates.index(ep['reacting_session'])
        if i >= p0:
            return {'kind': 'EP', 'date': dates[i], 'label': 'EP %s' % (ep['quarter_label'] or 'Results'),
                    'pre_window': False, '_idx': i}
        na(sym, 'avwapAnchor.ep', 'EP reacting session %s precedes the pane window (last %d store sessions) '
           '- §2.4 precedence falls through to the next anchor' % (dates[i], PANE_SESSIONS))
    elif ep is not None:
        na(sym, 'avwapAnchor.ep', 'EP anchor not eligible: reacting session unresolvable '
           '(see unavailable[] ep.reacting_session) - §2.4 falls through to the next anchor')
    if payload_row and payload_row.get('ipo') and listed:
        if listed in dates:
            i = dates.index(listed)
            if i >= p0:
                return {'kind': 'IPO', 'date': listed, 'label': 'IPO Listing', 'pre_window': False, '_idx': i}
            na(sym, 'avwapAnchor.ipo', 'IPO listing day %s precedes the pane window (last %d store sessions) '
               '- §2.4 precedence falls through to the 40D low' % (listed, PANE_SESSIONS))
        else:
            na(sym, 'avwapAnchor.ipo', 'IPO listing day %s is outside the store dates - anchor not eligible' % listed)
    tail = list(range(max(0, n - CYCLE_SESSIONS), n))
    lows = store['lows']
    i = min(tail, key=lambda j: _f(lows[j]) if _f(lows[j]) is not None else 1e18)
    low = _f(lows[i])
    return {'kind': 'CYCLE40_LOW', 'date': dates[i], 'label': '40D Low (₹%.2f)' % low if low is not None else '40D Low',
            'pre_window': i < p0, '_idx': i}


def _detector_hits(payload_row):
    fams = sorted(set(str(x) for x in ((payload_row or {}).get('setups') or [])))
    return {'n': len(fams), 'list': fams}


def _catalysts(sym, fam_rows):
    """Factual echoes of the other event families (dates + the vendor's own fields). No prose."""
    c = {}
    ow = fam_rows['order-wins'].get(sym, [])
    if ow:
        c['orderWins'] = [{'date': d['date'], 'subject': d['subject'], 'order_value': d['order_value'],
                           'sector': d['sector']} for d in ow]
    el = fam_rows['ep-listed'].get(sym, [])
    if el:
        c['epListed'] = [{'date': d['date'], 'hv_earnings': d['hv_earnings']} for d in el]
    gu = fam_rows['gap-up'].get(sym, [])
    if gu:
        c['gapUp'] = [{'date': d['date'], 'rvol': d['rvol']} for d in gu]
    eg = fam_rows['earnings-gap-up'].get(sym, [])
    if eg:
        c['earningsGapUp'] = [{'date': d['date'], 'rvol': d['rvol'], 'hv_on_earnings': d['hv']} for d in eg]
    isu = fam_rows['ipo-setups'].get(sym, [])
    if isu:
        c['ipoSetups'] = [{'date': d['date'], 'pattern': d['pattern']} for d in isu]
    pil = fam_rows['past-ipo-listings'].get(sym, [])
    if pil:
        c['pastIpoListings'] = {'n': len(pil), 'listing_date': pil[-1]['listing_date']}
    return c


def _scanner_families(asof=ASOF):
    """order-wins / ep-listed / gap-up / earnings-gap-up / ipo-setups / past-ipo-listings per symbol.
    PIT-filtered on available_at; vendor fields kept verbatim (no re-derivation)."""
    fam = {k: {} for k in ('order-wins', 'ep-listed', 'gap-up', 'earnings-gap-up',
                           'ipo-setups', 'past-ipo-listings')}
    counts = {}
    for dataset in ('order-wins', 'ep-listed', 'scanner__gap-up', 'scanner__earnings-gap-up',
                    'scanner__ipo-setups', 'scanner__past-ipo-listings'):
        key = dataset.split('__')[-1]
        df = pd.read_parquet(CHARTSMAZE / ('dataset=' + dataset) / 'evidence.parquet')
        used = 0
        for r in df.itertuples():
            if str(r.available_at) > asof:
                continue
            p = json.loads(r.payload_json)
            used += 1
            sym = str(r.symbol)
            if key == 'order-wins':
                rec = {'date': str(r.event_date), 'subject': p.get('subject'), 'order_value': _f(p.get('order_value')),
                       'sector': p.get('sector')}
            elif key == 'ep-listed':
                rec = {'date': str(r.event_date), 'hv_earnings': p.get('hv_earnings')}
            elif key == 'gap-up':
                rec = {'date': str(r.event_date), 'rvol': p.get('RVOL')}
            elif key == 'earnings-gap-up':
                rec = {'date': str(r.event_date), 'rvol': p.get('RVOL'), 'hv': p.get('Highest Volume on Earnings')}
            elif key == 'ipo-setups':
                rec = {'date': str(r.event_date), 'pattern': p.get('Chart Pattern'), 'listing_date': p.get('Listing Date')}
            else:
                rec = {'date': str(r.event_date), 'listing_date': p.get('Listing Date')}
            fam[key].setdefault(sym, []).append(rec)
        counts[key] = used
    for k in fam:
        for sym in fam[k]:
            fam[k][sym].sort(key=lambda d: d['date'])
    return fam, counts


def _load_listings(cohort, store, payload, na):
    """Recent listings: unidesk new_listings.json (the NL-1/NL-2 carve-out set) unioned with any
    cohort name the v1 payload flags is_ipo. Each row names its cohort status."""
    cal = pd.read_parquet(LISTING_CALENDAR)
    cal_map = {str(r.symbol): str(r.listing_date) for r in cal.itertuples()}
    ctx = {}
    for line in open(IPO_CONTEXT, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        sym = r.get('nse_symbol')
        if sym and str(r.get('available_at') or '') <= ASOF:
            ctx[str(sym)] = {
                'issue_size_cr': r.get('issue_size_cr'), 'issue_price': r.get('issue_price'),
                'listing_open_nse': r.get('listing_open_nse'), 'listing_premium_pct': r.get('listing_premium_pct'),
                'listing_date': r.get('listing_date'), 'available_at': r.get('available_at'),
            }
    nl = json.load(open(NEW_LISTINGS, encoding='utf-8'))
    rows = []
    seen = set()
    for e in nl['entries']:
        sym = str(e['symbol'])
        seen.add(sym)
        rows.append({
            'symbol': sym, 'listing_date': str(e['listing_date']),
            'sessions_since_listing': e.get('sessions_since_listing'),
            'in_scan': e.get('in_scan'), 'in_cohort': sym in cohort,
            'source': 'unidesk new_listings.json',
            'available_at': ctx.get(sym, {}).get('available_at') or str(e['listing_date']),
            'ipo_context': ctx.get(sym),
        })
    for sym in sorted(cohort):
        pr = payload.get(sym) or {}
        if not pr.get('ipo'):
            continue
        listed = cal_map.get(sym) or (str(pr.get('listed')) if pr.get('listed') else None)
        if not listed:
            na(sym, 'listing', 'symbol absent from listing_calendar.parquet and the v1 payload listed field')
            continue
        st = store.get(sym)
        age = None
        if st:
            ds = [str(d) for d in st['dates']]
            if listed in ds:
                age = (len(ds) - 1) - ds.index(listed)
            else:
                na(sym, 'listing.age_sessions', 'listing day %s precedes the store window (%d sessions)' % (listed, len(ds)))
        if sym not in seen:
            rows.append({
                'symbol': sym, 'listing_date': listed, 'sessions_since_listing': age,
                'in_scan': None, 'in_cohort': True, 'source': 'v1 payload is_ipo + listing_calendar',
                'available_at': ctx.get(sym, {}).get('available_at') or listed,
                'ipo_context': ctx.get(sym),
            })
    rows.sort(key=lambda r: (r['listing_date'], r['symbol']), reverse=True)
    return rows


def _feed_age(asof=ASOF):
    parts = sorted(p.name.split('=', 1)[1] for p in ANNOUNCEMENTS.iterdir()
                   if p.is_dir() and p.name.startswith('date='))
    last = parts[-1] if parts else None
    from datetime import date as _date
    days = None
    if last:
        y, m, d = (int(x) for x in last.split('-'))
        ya, ma, da = (int(x) for x in asof.split('-'))
        days = (_date(ya, ma, da) - _date(y, m, d)).days
    return {'announcements_last': last, 'days_old': days, 'asof': asof, 'partitions': len(parts),
            'source': 'data/reference/announcements/date=*'}


def _theme_context():
    """Theme membership + display state from the frozen export (PIT: session 2026-09-08 <= asof).
    Deterministic pick when a symbol sits in several themes: a confirming state first, then the
    lowest theme_id. No theme context for a symbol -> the section-47 depth branch, exactly as the
    labeler does when theme_state is not supplied."""
    exp = json.load(open(THEME_STATE, encoding='utf-8'))
    by = {}
    for th in exp.get('themes') or []:
        tid, st = str(th.get('theme_id')), th.get('state')
        for s in th.get('symbols') or []:
            rank = 0 if st in IPO_EP_BOUNDARIES['confirming_theme_states'] else 1
            cand = (rank, tid)
            cur = by.get(str(s))
            if cur is None or cand < (cur['rank'], cur['theme_id']):
                by[str(s)] = {'theme_id': tid, 'state': st, 'rank': rank}
    return {
        'session': exp.get('session'),
        'session_basis': exp.get('session_basis'),
        'themes_count': len(exp.get('themes') or []),
        'confirming_states': list(IPO_EP_BOUNDARIES['confirming_theme_states']),
        'by_symbol': by,
    }


def cohort_label(sym, is_ipo, has_ep, depth_pct, theme_ctx):
    """Section-47 branch structure (unidesk/research/ipo_ep.py, ipo-ep-v1-*), with the DESK's EP
    feed as the EP input. Constants (cohort names, confirming states, depth boundaries) are
    imported - never restated. Nulls carry a reason; nothing is fabricated."""
    out = {'cohort': None, 'notes': [], 'degraded': [], 'ep_input': 'desk EP feed (Earnings Pulse filing)'}
    if not is_ipo:
        out['notes'].append('not an IPO-base event (is_ipo false) - outside the section-47 '
                            'IPO-EP labeler domain')
        return out
    if not has_ep:
        out['cohort'] = 'IPO_BASE_ONLY'
        return out
    t = theme_ctx['by_symbol'].get(sym)
    if t is not None:
        out['theme'] = t['theme_id']
        out['theme_state'] = t['state']
        if t['state'] in IPO_EP_BOUNDARIES['confirming_theme_states']:
            out['cohort'] = 'THEME_CONFIRMED_EP'
        else:
            out['cohort'] = 'ISOLATED_EP'
            if t['state'] == 'LOW_SAMPLE':
                out['notes'].append('theme LOW_SAMPLE guard (unidesk section 69): a low-sample '
                                    'theme cannot confirm')
            else:
                out['notes'].append('theme state %r is not a confirming state' % (t['state'],))
        return out
    if depth_pct is None:
        out['cohort'] = 'IPO_BASE_PLUS_EP'
        out['degraded'].append('base_depth_pct:missing - deep/shallow split unavailable '
                               '(no fabricated geometry)')
        return out
    d = _f(depth_pct)
    out['depth_pct'] = d
    out['depth_class'] = depth_class(d)
    if d <= IPO_GEOMETRY_BOUNDARIES['shallow_max_pct']:
        out['cohort'] = 'SHALLOW_IPO_PLUS_EP'
    else:
        out['cohort'] = 'DEEP_IPO_PLUS_EP'
        if out['depth_class'] == 'BOTTOM_CARVING':
            out['notes'].append('depth_class BOTTOM_CARVING (unidesk section 22): beyond '
                                'deep_max_pct the structure may cease to be meaningfully an IPO base')
    return out


def _band(ep, closes, avwap_vals):
    """EP wing band (CONFIG constants, named): REACTING = age_sessions <= 1; PULLBACK = the last
    store close within EP_BAND_AVWAP_TOL_PCT of the last in-pane AVWAP value; else DELAYED."""
    if not ep or ep.get('age_sessions') is None:
        return {'band': None, 'rule': 'no reacting session - band not computable'}
    if ep['age_sessions'] <= 1:
        return {'band': 'REACTING', 'rule': 'Day 0/1 (age_sessions <= 1)'}
    last_close = None
    for v in reversed(closes):
        if _f(v) is not None:
            last_close = _f(v)
            break
    last_avwap = None
    for v in reversed(avwap_vals):
        if v is not None:
            last_avwap = v
            break
    if last_close is not None and last_avwap:
        dist = abs(last_close / last_avwap - 1.0) * 100.0
        if dist <= EP_BAND_AVWAP_TOL_PCT:
            return {'band': 'PULLBACK',
                    'rule': 'last close within %.1f%% of the last in-pane AVWAP (CONFIG)'
                            % EP_BAND_AVWAP_TOL_PCT,
                    'dist_pct': round(dist, 2)}
    return {'band': 'DELAYED', 'rule': 'not reacting and not retesting the AVWAP line'}


def _r_strip():
    """R-multiple strip from the frozen EP pullback mini-backtest (a measure, never strategy
    performance). LOW_SAMPLE when either side sits below the imported MIN_N."""
    bt = json.load(open(R_BACKTEST, encoding='utf-8'))
    s = bt['summary']
    results = bt.get('results', [])
    return {
        'source': 'design/data/ep_avwap_backtest_20260920.json',
        'attribution_id': bt.get('attribution_id'),
        'rule': s.get('rule'),
        'min_n': IPO_EP_MIN_N,
        'pops': {'n': s.get('pops_entries'), 'median_R': s.get('pops_median_R')},
        'weak': {'n': s.get('weak_entries'), 'median_R': s.get('weak_median_R')},
        'graded_total': len(results),
        'voids': sum(1 for r in results if r.get('void')),
        'no_entry': sum(1 for r in results if not r.get('entry')),
        'low_sample': min(s.get('pops_entries') or 0, s.get('weak_entries') or 0) < IPO_EP_MIN_N,
        'caveat': s.get('caveat'),
    }


def _changes_since(cohort, listings, all_dates):
    """Added/removed-since-last-session clause (tradl.in review): new EP reacting sessions, new
    listings and new cohort deals at asof vs the previous store session. The desk hand is session
    state, not stored in the frozen tape - HAND movement stays a named absence."""
    asof = ASOF
    prev = str(all_dates[-2]) if len(all_dates) >= 2 else None
    new_ep = sorted(s for s, c in cohort.items()
                    if c['ep'] and c['ep'].get('reacting_session') == asof)
    new_ep_prev = sorted(s for s, c in cohort.items()
                         if c['ep'] and c['ep'].get('reacting_session') == prev)
    new_listings = sorted(l['symbol'] for l in listings if l.get('listing_date') == asof)
    deal_dates = sorted({d['date'] for c in cohort.values() for d in c['deals']})
    last_deal = deal_dates[-1] if deal_dates else None
    new_deals = sorted(s for s, c in cohort.items()
                       if last_deal and any(d['date'] == last_deal for d in c['deals']))
    return {
        'asof': asof,
        'prev_session': prev,
        'new_ep_reacting': new_ep,
        'new_ep_reacting_prev': new_ep_prev,
        'new_listings': new_listings,
        'deals_last_session': last_deal,
        'new_cohort_deals': new_deals,
        'hand_note': 'the desk hand is session state, not stored in the frozen tape - '
                     'entered/left HAND is not computable here (named absence, never invented)',
    }


# ------------------------------------------------------------------- builder ---
def build():
    payload = read_v1_payload()
    all_dates, store = load_canonical_data(253)
    ep_feed = load_ep_feed()
    deals_map, deal_counts = load_deals()
    fam, fam_counts = _scanner_families()
    unavailable = []

    def na(sym, field, reason):
        unavailable.append({'symbol': sym, 'field': field, 'reason': reason})

    deal_dates = sorted({d['date'] for rows in deals_map.values() for d in rows})
    window_start, window_end = deal_dates[0], deal_dates[-1]
    d5_dates = set(deal_dates[-5:])

    listings = _load_listings(set(COHORT), store, payload, na)
    cal = pd.read_parquet(LISTING_CALENDAR)
    cal_map = {str(r.symbol): str(r.listing_date) for r in cal.itertuples()}

    ipo_geom = json.load(open(IPO_GEOMETRY, encoding='utf-8'))
    geom_entries = ipo_geom.get('entries', {})
    theme_ctx = _theme_context()

    cohort = {}
    labels = {}
    for sym in COHORT:
        st = store.get(sym)
        if st is None:
            na(sym, 'store', 'symbol absent from the canonical store - no series, no anchor')
            cohort[sym] = {'golden': False, 'detectorHits': _detector_hits(payload.get(sym)),
                           'ep': None, 'deals': [], 'deals5d': {'buy_cr': 0.0, 'sell_cr': 0.0, 'net_cr': 0.0, 'n': 0},
                           'avwapAnchor': None, 'avwap': [], 'listing': None, 'ipoGeometry': None,
                           'catalysts': {}, 'band': {'band': None, 'rule': 'symbol absent from the store'}}
            labels[sym] = cohort_label(sym, bool((payload.get(sym) or {}).get('ipo')),
                                       ep_feed.get(sym) is not None, None, theme_ctx)
            continue
        pr = payload.get(sym) or {}
        ep_row = ep_feed.get(sym)
        ep = _ep_block(sym, ep_row, st, na) if ep_row else None
        if ep_row is None:
            na(sym, 'ep', 'no EP filing for this symbol in design/data/ep_earnings.jsonl (window 2026-07-01..2026-09-21)')
        listed = cal_map.get(sym) or (str(pr.get('listed')) if pr.get('listed') else None)
        is_ipo = bool(pr.get('ipo'))
        listing = None
        if listed:
            ds = [str(d) for d in st['dates']]
            age = (len(ds) - 1) - ds.index(listed) if listed in ds else None
            if age is None:
                na(sym, 'listing.age_sessions', 'listing day %s precedes the store window (%d sessions)' % (listed, len(ds)))
            listing = {'listed': listed, 'age_sessions': age, 'is_ipo': is_ipo}
        else:
            na(sym, 'listing', 'symbol absent from listing_calendar.parquet and the v1 payload listed field')
        anchor = _anchor(sym, st, ep, pr, listed, na)
        idx = anchor.pop('_idx')
        series = avwap_series(st['highs'], st['lows'], st['closes'], st['volumes'], idx)
        p0 = pane_start_index(len(st['dates']))
        dates = [str(d) for d in st['dates']]
        avwap = [{'date': dates[i], 'v': series[i]} for i in range(p0, len(dates))]
        rows, agg = _deals_block(sym, deals_map, window_start, window_end, d5_dates)
        g = geom_entries.get(sym)
        ipo_geometry = None
        if g:
            bg = g.get('baseGeometry') or {}
            ipo_geometry = {'baseType': g.get('baseType'), 'depthPct': _f(bg.get('depthPct')),
                            'durationSessions': bg.get('durationSessions'),
                            'geometry_version': (g.get('provenance') or {}).get('geometry_version')}
        else:
            na(sym, 'ipoGeometry', 'symbol absent from unidesk ipo_geometry.json')
        band = _band(ep, st['closes'], [p['v'] for p in avwap])
        labels[sym] = cohort_label(sym, is_ipo, ep_row is not None,
                                   ipo_geometry['depthPct'] if ipo_geometry else None, theme_ctx)
        cohort[sym] = {
            'golden': bool(pr.get('ipo') and pr.get('epCatalyst')),
            'detectorHits': _detector_hits(pr),
            'ep': ep,
            'deals': rows,
            'deals5d': agg,
            'avwapAnchor': {'kind': anchor['kind'], 'date': anchor['date'], 'label': anchor['label'],
                            'pre_window': anchor['pre_window']},
            'avwap': avwap,
            'listing': listing,
            'ipoGeometry': ipo_geometry,
            'catalysts': _catalysts(sym, fam),
            'band': band,
        }

    golden = sorted([s for s, r in payload.items() if r.get('ipo') and r.get('epCatalyst')])
    strict = sorted([s for s, r in payload.items()
                     if r.get('ipo') and any('EP' in str(x) for x in (r.get('setups') or []))])
    freq = Counter()
    for r in payload.values():
        for s in (r.get('setups') or []):
            freq[str(s)] += 1
    client_agg = {}
    for rows in deals_map.values():
        for d in rows:
            c = client_agg.setdefault(d['client'], {'client': d['client'], 'count': 0, 'buy': 0, 'sell': 0})
            c['count'] += 1
            if d['side'] == 'BUY':
                c['buy'] += 1
            elif d['side'] == 'SELL':
                c['sell'] += 1
    client_names = sorted(client_agg.values(), key=lambda c: (-c['count'], c['client']))

    label_counts = {c: 0 for c in IPO_EP_COHORTS}
    outside = 0
    for v in labels.values():
        if v['cohort'] is None:
            outside += 1
        else:
            label_counts[v['cohort']] += 1
    cohort_labels = {
        'version': IPO_EP_VERSION,
        'min_n': IPO_EP_MIN_N,
        'confirming_states': list(IPO_EP_BOUNDARIES['confirming_theme_states']),
        'theme_session': theme_ctx['session'],
        'theme_session_basis': theme_ctx['session_basis'],
        'themes_count': theme_ctx['themes_count'],
        'method': 'section-47 vocabulary + branch order reused from unidesk/research/ipo_ep.py '
                  '(pure fn); EP input = the desk EP feed (Earnings Pulse filing at the reacting '
                  'session), never the unidesk episodic_pivot detector - the two sources are named '
                  'and never merged; theme = data/reference/theme_state/session=2026-09-08; '
                  'depth = unidesk ipo_geometry echo (never recomputed)',
        'counts': label_counts,
        'outside_domain': outside,
        'by_symbol': labels,
    }
    r_strip = _r_strip()
    changes = _changes_since(cohort, listings, all_dates)

    out = {
        'attribution_id': ATTR,
        'asof': ASOF,
        'generated_by': 'tools/build_rts_events.py',
        'pane_sessions': PANE_SESSIONS,
        'cycle_sessions': CYCLE_SESSIONS,
        'universe': len(payload),
        'notes': [
            'Event board E1 data slice: cohort events for the frozen 32-name desk; universe boards arrive with the nightly pipeline.',
            'AVWAP anchor precedence per DESIGN_EVENT_BOARD §2.4, first match wins: EP reacting session -> IPO listing day (is_ipo and inside the pane window) -> lowest low of the last 40 store sessions; exactly one anchor per name.',
            'EP reacting session per SETTINGS_TIERS §C: filing_day when timing is Before or During, else the next session present in the store dates.',
            'EP anchor label uses the feed quarter_label verbatim (e.g. "EP Q12027"); no Q1FY27 transform is applied.',
            'AVWAP = cumulative sum((H+L+C)/3 * V) / sum(V) from the anchor index, 2dp, nulls before the anchor; mirrors ui/js/indicators.js:21 and is computed here, never in the UI.',
            'Deals: value_cr = round(qty*price/1e7, 4); client names verbatim; client_class only from the exact-match CLIENT_CLASSES allowlist (currently empty -> every row unknown); short window, no scores, no ranks.',
            'Deals feed rows exist 2026-06-29..2026-07-24 and 2026-08-28..2026-09-03 only (no rows in between); deals5d = the last 5 distinct feed sessions.',
            'PIT: every joined row is filtered to available_at <= asof (2026-09-18); EP feed rows are keyed on filing_day.',
            'Nulls are emitted with a reason in unavailable[]; nothing is fabricated, zero-filled or interpolated.',
            'is_ipo echoes the v1 payload 365-day rule; listing dates come from listing_calendar.parquet (NSE EQUITY_L master).',
            'detectorHits is the factual v1 payload setups list for the name (deduped, sorted) plus the universe detector frequency; no weighting, no score.',
            'feedAge reads the announcements partitions (last 2026-09-16, 2 days before asof); "results due" is not emitted - the feed carries no intimation rows.',
            'Third-party facts echoed as-is: Earnings Pulse (EP feed), chartsmaze (deals + scanners), unidesk exports (new_listings.json, ipo_geometry.json).',
            'Display-only: nothing in this payload is a trigger; ideas to research, not recommendations.',
            'Slim-split (E2): the page file carries what the EVENTS screen renders; clientNames (the owner-curation list for the exact-match allowlist) lives in design/data/rts_events_universe.json and is not referenced by the page.',
            'cohortLabels: section-47 vocabulary + branch order from unidesk/research/ipo_ep.py (pure fn, version ipo-ep-v1-b31e2738); the EP input is the DESK feed (Earnings Pulse filing at the reacting session), NOT the unidesk episodic_pivot detector - sources named, never merged; theme = theme_state export session=2026-09-08; depth = ipo_geometry echo.',
            'EP wing bands (CONFIG): REACTING = age_sessions <= 1; PULLBACK = last close within 2.0% of the last in-pane AVWAP; else DELAYED. The unidesk EP_DELAYED engine set is not exported to disk - bands are computed from this payload, never claimed as the engine set.',
            'rStrip reads design/data/ep_avwap_backtest_20260920.json (EP pullback mini-backtest, n=12, ledger EXP-EP-PULLBACK-AVWAP-V1 INSUFFICIENT); MIN_N = 10 (unidesk section 68, imported); LOW_SAMPLE when either side is below MIN_N. A measure, never strategy performance.',
            'changesSince: new EP reacting sessions, new listings and new cohort deals at asof vs the previous store session; the desk hand is session state, not in the frozen tape - HAND movement is a named absence.',
            'Display transform (UI side, E2): quarter labels render as Q1YYYY -> Q1 FY YY (e.g. Q12027 -> Q1 FY27); the payload keeps the feed string verbatim.',
        ],
        'feedAge': _feed_age(),
        'golden_def': 'ipo && epCatalyst in the v1 payload rows (market_map_2026-09-18.html)',
        'golden': golden,
        'golden_strict_def': 'ipo && an EP-family setups value in the v1 payload rows',
        'golden_strict': strict,
        'detectorFrequency': dict(sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))),
        'clientNames': client_names,
        'deals_window': '%s..%s' % (window_start, window_end),
        'deals_sessions': len(deal_dates),
        'deals5d_window': '%s..%s' % (deal_dates[-5], deal_dates[-1]),
        'sources': {
            'ep_earnings_rows': sum(1 for _ in open(EP_FEED, encoding='utf-8')),
            'bulk_deals_rows': deal_counts.get('bulk'),
            'block_deals_rows': deal_counts.get('block'),
            'deal_symbols': len(deals_map),
            'order_wins_rows': fam_counts.get('order-wins'),
            'ep_listed_rows': fam_counts.get('ep-listed'),
            'gap_up_rows': fam_counts.get('gap-up'),
            'earnings_gap_up_rows': fam_counts.get('earnings-gap-up'),
            'ipo_setups_rows': fam_counts.get('ipo-setups'),
            'past_ipo_listings_rows': fam_counts.get('past-ipo-listings'),
            'listing_calendar_rows': len(cal),
            'ipo_context_rows': sum(1 for l in open(IPO_CONTEXT, encoding='utf-8') if l.strip()),
            'new_listings_rows': len(listings),
            'ipo_geometry_rows': len(geom_entries),
        },
        'cohort': cohort,
        'listings': listings,
        'unavailable': unavailable,
        'cohortLabels': cohort_labels,
        'rStrip': r_strip,
        'changesSince': changes,
    }
    return out


def page_payload(out):
    """The page file carries what the EVENTS screen renders. Universe-scale lists (clientNames)
    are split out to design/data/rts_events_universe.json (E2 slim-split) - never inlined."""
    return {k: v for k, v in out.items() if k != 'clientNames'}


def universe_payload(out):
    return {
        'attribution_id': out['attribution_id'] + '-universe',
        'asof': out['asof'],
        'generated_by': 'tools/build_rts_events.py',
        'note': 'Universe-scale lists split out of design/prototype/rts_events.js (E2 slim-split). '
                'clientNames is the owner-curation list for the exact-match client allowlist; it is '
                'not rendered anywhere.',
        'clientNames': out['clientNames'],
    }


def emit(out=None, path=None):
    payload = page_payload(out if out is not None else build())
    js = ('// GENERATED by tools/build_rts_events.py - do not edit.\n'
          '// Attribution-ID: %s\n'
          'window.RTS_EVENTS = %s;\n' % (ATTR, json.dumps(payload, separators=(',', ':'), ensure_ascii=False)))
    if path is not None:
        # byte-exact: never let Windows text mode translate newlines (determinism gate)
        Path(path).write_bytes(js.encode('utf-8'))
    return js


def emit_universe(out=None, path=None):
    payload = universe_payload(out if out is not None else build())
    txt = json.dumps(payload, indent=1, ensure_ascii=False) + '\n'
    if path is not None:
        Path(path).write_bytes(txt.encode('utf-8'))
    return txt


def main():
    out = build()
    js = emit(out, path=OUT_JS)
    uni = emit_universe(out, path=OUT_UNIVERSE)
    print('wrote %s' % OUT_JS)
    print('wrote %s' % OUT_UNIVERSE)
    print('bytes=%d cohort=%d golden=%d listings=%d unavailable=%d clients=%d'
          % (len(js), len(out['cohort']), len(out['golden']), len(out['listings']),
             len(out['unavailable']), len(out['clientNames'])))
    print('universe_bytes=%d (clientNames split out; page carries no clientNames: %s)'
          % (len(uni), 'clientNames' not in js))


if __name__ == '__main__':
    main()
