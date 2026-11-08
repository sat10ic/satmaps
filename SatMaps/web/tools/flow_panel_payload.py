"""Four observed-only MARKET flow strips; missing data never becomes zero."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.feeds import feedlib as fl
from tools.research.flow.flow_panel import build_panel, parameters, PANEL

OUTPUT = ROOT / 'web/public/data/flow_panel.json'
MF_REASON = 'NOT-COVERED: AMFI category-split cash feed not built'


def missing(reason):
    return {'status': 'NOT-COVERED', 'reason': reason if reason.startswith('NOT-COVERED:') else 'NOT-COVERED: ' + reason, 'value': None}


def jsonl(path):
    if Path(path).exists():
        with Path(path).open(encoding='utf-8') as fh:
            for line in fh:
                if line.strip():
                    yield json.loads(line)


def turnover_by_symbol(dates):
    """Mean available per-symbol turnover in the requested 20-session window."""
    import pyarrow.parquet as pq
    from tools.research.alpha.data import CHART, SERIES_RANK
    wanted = set(dates)
    best = {}
    for year in sorted({d[:4] for d in dates}):
        path = Path(CHART) / f'daily-{year}.parquet'
        if not path.exists():
            continue
        for batch in pq.ParquetFile(path).iter_batches(batch_size=4096, use_threads=False,
                 columns=['date', 'symbol', 'series', 'volume', 'close']):
            for r in batch.to_pylist():
                d, series = str(r['date'])[:10], r['series']
                if d not in wanted or series not in SERIES_RANK:
                    continue
                key = (d, r['symbol'])
                rank = SERIES_RANK[series]
                if key in best and best[key][0] <= rank:
                    continue
                vol, close = fl.to_float(r['volume']), fl.to_float(r['close'])
                if vol is not None and close is not None and math.isfinite(vol) and math.isfinite(close):
                    best[key] = (rank, vol * close / 1e7)
    by = {}
    for (_, symbol), (_, value) in best.items():
        by.setdefault(symbol, []).append(value)
    return {symbol: sum(v) / len(v) for symbol, v in by.items()}


def block_strip(deals, dates, tiers, cuts):
    wanted = set(dates)
    seen = set()
    net = {'lt10cr': 0.0, '10-50cr': 0.0, 'ge50cr': 0.0}
    count = classified = unknown = 0
    low, high = cuts['turnover_tier_cr']
    for r in deals:
        if r.get('date') not in wanted:
            continue
        seen.add(r['date'])
        if r.get('kind') != 'BLOCK' or r.get('client_class') not in ('MF', 'INSURANCE'):
            continue
        count += 1
        value, turnover = r.get('value_cr'), tiers.get(r.get('symbol'))
        if value is None or turnover is None or r.get('side') not in ('BUY', 'SELL'):
            unknown += 1
            continue
        tier = 'lt10cr' if turnover < low else '10-50cr' if turnover < high else 'ge50cr'
        net[tier] += value * (1 if r['side'] == 'BUY' else -1)
        classified += 1
    if not seen:
        return missing('NOT-COVERED: deals feed has no observations in this 20-session window')
    if not classified:
        return {**missing('NOT-COVERED: no MF/insurance block rows with usable value and turnover tier'),
                'source_asof': max(seen), 'observed_mf_insurance_blocks': count}
    return {'status': 'PARTIAL' if unknown or len(seen) < len(wanted) else 'OK',
            'reason': f'{len(seen)}/{len(wanted)} sessions have deal observations; {unknown} block rows lack a usable tier/value',
            'net_by_turnover_tier_cr': net if classified else None,
            'observed_mf_insurance_blocks': count, 'classified_blocks': classified,
            'source_asof': max(seen), 'tier_method': 'mean available EQ/BE daily panel turnover over the same 20 sessions',
            'classification_note': 'client_class from deals feed, not independently audited; turnover tiers are not market cap'}


def build_payload(rows, session, *, deals=(), tiers=None, cuts=None):
    cuts = cuts or parameters()
    rows = sorted([r for r in rows if r['date'] <= session], key=lambda r: r['date'])
    latest = next((r for r in reversed(rows) if r['date'] == session), None)
    payload = {'schema': 'flow_panel.v1', 'session': session, 'asof': session,
               'governance_banner': 'Context, not a trigger', 'holistic_read': None,
               'mf_category_cash': missing(MF_REASON), 'cuts_status': 'UNTESTED'}
    if latest is None:
        payload.update(positioning=missing('NOT-COVERED: no flow panel row for this session'),
                       cash=missing('NOT-COVERED: no session-matched cash panel'),
                       cap_spread=missing('NOT-COVERED: no session-matched index panel'),
                       blocks=missing('NOT-COVERED: no session calendar for block window'))
        return payload
    # Whitelist fields: no research forward return can cross into the public contract.
    spark = [{'date': r['date'], 'long_pct': r.get('fii_idx_fut_long_pct'),
              'p10': r.get('fii_expanding_p10')} for r in rows[-60:]]
    long = latest.get('fii_idx_fut_long_pct')
    payload['positioning'] = ({'status': 'OK', 'source_asof': session, 'long_pct': long,
                             'client_long_pct': latest.get('client_idx_fut_long_pct'),
                             'bottom_decile': latest.get('fii_bottom_decile'),
                             'covering_change_5d_pp': latest.get('fii_covering_change_5d_pp'),
                             'covering_turn_5d': latest.get('fii_covering_turn_5d'), 'sparkline': spark}
                             if long is not None else missing(latest.get('coverage_reasons', {}).get('fii_idx_fut') or 'NOT-COVERED: no participant OI for this session'))
    cash = {who: {'net_cr': latest.get(f'{who}_net_20d_cr'),
                  'pct_turnover': latest.get(f'{who}_pct_turnover_20d'),
                  'z60': latest.get(f'{who}_flow_z60')} for who in ('fii', 'dii')}
    window = rows[-cuts['cash_window']:]
    daily = {who: [{'date': r['date'], 'net_cr': r.get(f'{who}_net_cr'),
                    'pct_turnover': r.get(f'{who}_pct_turnover'), 'z': r.get(f'{who}_flow_z60')}
                   for r in window if r.get(f'{who}_net_cr') is not None] for who in ('fii', 'dii')}
    counts = {who: len(values) for who, values in daily.items()}
    full = all(v['net_cr'] is not None and v['pct_turnover'] is not None for v in cash.values())
    payload['cash'] = {'status': 'OK' if full else 'NOT-COVERED', 'source_asof': session,
                       'reason': None if full else 'NOT-COVERED: 20 consecutive cash/turnover sessions required; history incomplete',
                       'series': cash, 'daily_series': daily, 'sessions_present': counts,
                       'window_sessions': cuts['cash_window']}
    spread = latest.get('cap_spread_20d_pp')
    sentence = None if spread is None else (f'Large caps {"led" if spread >= 0 else "lagged"} small caps by {abs(spread):.1f} points over 20 days')
    cap_tiers = [{'tier': tier, 'return_pct': latest.get(f'{field}_ret_20d_pct'),
                  'reason': None if latest.get(f'{field}_ret_20d_pct') is not None else 'NOT-COVERED: index closes 20 sessions apart unavailable'}
                 for tier, field in [('Large caps', 'nifty50'), ('Mid caps', 'midcap150'), ('Small caps', 'smallcap250')]]
    payload['cap_spread'] = ({'status': 'OK', 'source_asof': session, 'value_pp': spread,
                            'sentence': sentence, 'preference': latest.get('flow_preference_label')}
                            if spread is not None else missing('NOT-COVERED: both index closes 20 sessions apart required'))
    payload['cap_spread']['tiers'] = cap_tiers
    payload['blocks'] = block_strip(deals, [r['date'] for r in rows[-cuts['cash_window']:]], tiers or {}, cuts)
    # No cash posture inference without category-split data. Each clause is observed.
    clauses = []
    if long is not None:
        clauses.append(f'{long:.1f}% of foreign index-futures contracts are long')
    if sentence:
        clauses.append(sentence[0].lower() + sentence[1:])
    payload['holistic_read'] = '; '.join(clauses) + '.' if clauses else None
    return payload


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--session', required=True)
    ap.add_argument('--out', type=Path, default=OUTPUT)
    a = ap.parse_args()
    # Rebuild inexpensive axes nightly from feeds, never load the research price panel.
    rows = build_panel(upto=a.session)
    dates = [r['date'] for r in rows[-parameters()['cash_window']:]]
    payload = build_payload(rows, a.session, deals=jsonl(ROOT / 'design/data/feeds/deals.jsonl'),
                            tiers=turnover_by_symbol(dates))
    fl.write_json_atomic(a.out, payload)
    print(f'flow panel payload: {a.session}; {payload["cash"]["status"]}')


if __name__ == '__main__':
    main()
