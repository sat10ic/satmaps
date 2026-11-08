"""Session-aligned as-of flow axes. Forward returns are research-only fields."""
from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path

import numpy as np

from tools.feeds import feedlib as fl

ROOT = Path(__file__).resolve().parents[3]
FEEDS = ROOT / 'design/data/feeds'
PANEL = ROOT / 'design/data/flow/flow_panel.jsonl'
REGISTRY = ROOT / 'design/data/feature_registry.json'


def parameters(registry=REGISTRY):
    doc = fl.read_json(registry)
    return next(r['parameters'] for r in doc['features'] if r['id'] == 'flow_context_cuts')


def prior_streaks(values):
    sell, buy, s, b = [], [], None, None
    for value in values:
        sell.append(s)
        buy.append(b)
        if value is None:
            s = b = None
        else:
            s = (s or 0) + 1 if value < 0 else 0
            b = (b or 0) + 1 if value > 0 else 0
    return sell, buy


def rolling_z(values, window, minimum):
    out = []
    for i, value in enumerate(values):
        sample = [x for x in values[max(0, i + 1 - window):i + 1] if x is not None]
        sd = float(np.std(sample, ddof=1)) if len(sample) >= minimum else 0
        out.append((value - float(np.mean(sample))) / sd if value is not None and sd > 0 else None)
    return out


def expanding_p10(values, q, minimum):
    held, cuts, flags = [], [], []
    for v in values:
        if v is not None:
            held.append(v)
        cut = float(np.quantile(held, q)) if len(held) >= minimum else None
        cuts.append(cut)
        flags.append(v <= cut if v is not None and cut is not None else None)
    return cuts, flags


def rolling_sum(values, window):
    return [sum(w) if len(w := values[max(0, i + 1 - window):i + 1]) == window and None not in w else None
            for i in range(len(values))]


def read_macro(root=ROOT):
    data = {}
    for series, field in [('DGS10', 'us10y'), ('DEXINUS', 'usdinr'), ('DCOILBRENTEU', 'brent')]:
        path = Path(root) / f'design/data/macro_history/{series}.csv'
        if path.exists():
            with path.open(encoding='utf-8-sig') as fh:
                for row in csv.DictReader(fh):
                    value = fl.to_float(row.get(series))
                    if value is not None:
                        data.setdefault(row['observation_date'], {})[field] = value
    return data


def build_panel(*, feeds=FEEDS, states=None, macro=None, cuts=None, upto=None):
    feeds = Path(feeds)
    cuts = cuts or parameters()
    indices = {}
    for r in fl.read_jsonl(feeds / 'index_history.jsonl'):
        if not upto or r['date'] <= upto:
            indices.setdefault(r['index'], {})[r['date']] = r['close']
    dates = sorted(indices.get('NIFTY 50', {}))
    cash = {(r['date'], r['category'].lower()): r for r in fl.read_jsonl(feeds / 'fiidii_cash.jsonl')
            if r.get('category') in ('FII', 'DII')}
    oi = {(r['date'], r['participant']): r for r in fl.read_jsonl(feeds / 'participant_oi.jsonl')}
    turnover = {r['date']: r.get('turnover_cr') for r in fl.read_jsonl(feeds / 'nse_cash_turnover.jsonl')}
    india = {r['date']: r.get('india_10y_yield_pct') for r in fl.read_jsonl(feeds / 'india_10y_index.jsonl')}
    if states is None:
        states = {r['session']: r for r in fl.read_jsonl(ROOT / 'design/data/market_state_history_asof.jsonl')}
    macro = read_macro() if macro is None else macro
    out = []
    for d in dates:
        state = states.get(d, {})
        r = {'date': d, 'as_of': d, 'router': state.get('router', 'UNKNOWN'),
             'phase': state.get('phase', 'UNKNOWN'), 'state_provenance': state.get('provenance'),
             'turnover_cr': turnover.get(d), 'coverage_reasons': {}, **macro.get(d, {})}
        for who in ('fii', 'dii'):
            c = cash.get((d, who), {})
            value = c.get('net_cr')
            r[f'{who}_net_cr'] = value
            r[f'{who}_cash_source_url'] = c.get('source_url')
            r[f'{who}_pct_turnover'] = value / turnover[d] * 100 if value is not None and turnover.get(d, 0) and turnover[d] > 0 else None
            if value is None:
                r['coverage_reasons'][f'{who}_cash'] = 'NOT-COVERED: no NSE cash observation for this session'
        for who in ('fii', 'client'):
            pos = oi.get((d, who), {})
            long, short = pos.get('future_index_long'), pos.get('future_index_short')
            if pos.get('idx_fut_validation') == 'NOT-COVERED':
                long = short = None
                r['coverage_reasons'][f'{who}_idx_fut'] = pos.get('idx_fut_validation_reason')
            r[f'{who}_idx_fut_long_pct'] = 100 * long / (long + short) if long is not None and short is not None and long + short > 0 else None
        r['india_10y_yield_pct'] = india.get(d)
        r['in_us_10y_spread_bps'] = (india[d] - r['us10y']) * 100 if india.get(d) is not None and r.get('us10y') is not None else None
        if r['in_us_10y_spread_bps'] is None:
            r['coverage_reasons']['spread'] = 'NOT-COVERED: daily India 10Y yield leg unavailable; index points are not yield'
        out.append(r)
    w = cuts['cash_window']
    for who in ('fii', 'dii'):
        vals = [r[f'{who}_net_cr'] for r in out]
        sell, buy = prior_streaks(vals)
        zs = rolling_z([r[f'{who}_pct_turnover'] for r in out], cuts['z_window'], cuts['min_periods'])
        sums = rolling_sum(vals, w)
        denoms = rolling_sum([r['turnover_cr'] for r in out], w)
        for i, r in enumerate(out):
            r.update({f'{who}_prior_sell_streak': sell[i], f'{who}_prior_buy_streak': buy[i],
                      f'{who}_flow_z60': zs[i], f'{who}_net_20d_cr': sums[i],
                      f'{who}_pct_turnover_20d': 100 * sums[i] / denoms[i] if sums[i] is not None and denoms[i] and denoms[i] > 0 else None})
    p10, low = expanding_p10([r['fii_idx_fut_long_pct'] for r in out], cuts['p10_quantile'], cuts['min_periods'])
    us = [r.get('us10y') for r in out]
    for i, r in enumerate(out):
        r.update(fii_expanding_p10=p10[i], fii_bottom_decile=low[i])
        prior = out[i - cuts['cover_window']]['fii_idx_fut_long_pct'] if i >= cuts['cover_window'] else None
        value = r['fii_idx_fut_long_pct']
        r['fii_covering_change_5d_pp'] = value - prior if value is not None and prior is not None else None
        r['fii_covering_turn_5d'] = r['fii_covering_change_5d_pp'] > 0 if r['fii_covering_change_5d_pp'] is not None else None
        for name, key in [('nifty50', 'NIFTY 50'), ('midcap150', 'NIFTY MIDCAP 150'), ('smallcap250', 'NIFTY SMALLCAP 250')]:
            series = indices.get(key, {})
            current = series.get(r['date'])
            past = series.get(dates[i - w]) if i >= w else None
            r[f'{name}_ret_20d_pct'] = (current / past - 1) * 100 if current and past else None
            for horizon in cuts['horizons']:
                future = series.get(dates[i + horizon]) if i + horizon < len(dates) else None
                r[f'research_{name}_fwd_{horizon}d_pct'] = (future / current - 1) * 100 if future and current else None
        a, b = r['nifty50_ret_20d_pct'], r['smallcap250_ret_20d_pct']
        r['cap_spread_20d_pp'] = a - b if a is not None and b is not None else None
        spread = r['cap_spread_20d_pp']
        r['flow_preference_label'] = 'NOT-COVERED' if spread is None else 'LARGE_CAP_LED' if spread > cuts['preference_pp'] else 'SMALL_CAP_LED' if spread < -cuts['preference_pp'] else 'MIXED'
        window = us[max(0, i + 1 - cuts['us_mean_window']):i + 1]
        avg = sum(window) / len(window) if len(window) == cuts['us_mean_window'] and None not in window else None
        r['us10y_mean20'] = avg
        r['L0'] = 'NOT-COVERED'
        if r['in_us_10y_spread_bps'] is not None and r.get('us10y') is not None and avg is not None:
            r['L0'] = ('NARROW_SPREAD' if r['in_us_10y_spread_bps'] < cuts['spread_bps'] else 'WIDE_SPREAD') + ('_US_RISING' if r['us10y'] > avg else '_US_EASING')
        z, dz = r['fii_flow_z60'], r['dii_flow_z60']
        r['L2'] = 'NOT-COVERED' if z is None or dz is None or low[i] is None else (
            'SHORT_COVERING' if low[i] and z > cuts['cover_z'] else
            'DII_ABSORPTION' if z < cuts['sell_z'] and dz > cuts['dii_z'] else 'MIXED')
        r['governance'] = 'Context, not a trigger'
        r['cuts_status'] = 'UNTESTED'
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--upto')
    a = ap.parse_args()
    rows = build_panel(upto=a.upto)
    fl.write_jsonl_atomic(PANEL, rows)
    print(f'flow panel: {len(rows)} sessions; latest {rows[-1]["date"] if rows else None}')


if __name__ == '__main__':
    main()
