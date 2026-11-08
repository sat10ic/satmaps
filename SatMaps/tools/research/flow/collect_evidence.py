"""Recount feed coverage and independently reconcile the displayed numbers."""
from __future__ import annotations

import collections
import csv
import decimal
import itertools
import json
import math
import re
import sqlite3
import struct
from pathlib import Path

from tools.feeds import feedlib as fl
from .flow_panel import ROOT, PANEL, parameters

OUT = ROOT / 'design/data/diagnostics/flow_p1_acceptance_2026-11-08.json'


def rows(path):
    if Path(path).exists():
        with Path(path).open(encoding='utf-8') as fh:
            for line in fh:
                if line.strip():
                    yield json.loads(line)


def coverage(dates):
    held = set(dates)
    route_a = collections.Counter(d[:4] for d in held)
    route_b = {year: len(list(values)) for year, values in itertools.groupby(sorted(held), key=lambda d: d[:4])}
    assert dict(route_a) == route_b
    return {str(y): route_a.get(str(y), 0) for y in range(2010, 2027)}


def turnover_sql(session):
    """Independent SQL ranking/aggregation of the latest raw daily parquet."""
    import pyarrow.parquet as pq
    from tools.research.alpha.data import daily_path
    connection = sqlite3.connect(':memory:')
    connection.execute('create table bars(symbol text, rank integer, volume real, close real)')
    for batch in pq.ParquetFile(daily_path(int(session[:4]))).iter_batches(batch_size=4096,
            columns=['date', 'symbol', 'series', 'volume', 'close'], use_threads=False):
        selected = [(r['symbol'], 0 if r['series'] == 'EQ' else 1, r['volume'], r['close'])
                    for r in batch.to_pylist() if str(r['date'])[:10] == session and r['series'] in ('EQ', 'BE')]
        connection.executemany('insert into bars values(?,?,?,?)', selected)
    value = connection.execute('''with ranked as (
      select *,row_number() over(partition by symbol order by rank,rowid) as n from bars)
      select sum(volume*close/10000000.0) from ranked where n=1''').fetchone()[0]
    connection.close()
    return value


def main():
    feeds = ROOT / 'design/data/feeds'
    result = {'status': 'PARTIAL', 'coverage_by_year': {}, 'checks': {}}
    for feed in ('participant_oi', 'fiidii_cash', 'fpi_investment', 'nse_cash_turnover', 'india_10y_index'):
        result['coverage_by_year'][feed] = coverage(r['date'] for r in rows(feeds / (feed + '.jsonl')))
    for name in ('NIFTY 50', 'NIFTY SMALLCAP 250'):
        result['coverage_by_year'][name] = coverage(r['date'] for r in rows(feeds / 'index_history.jsonl') if r['index'] == name)
    for series in ('DGS10', 'DEXINUS', 'DCOILBRENTEU'):
        with (ROOT / f'design/data/macro_history/{series}.csv').open(encoding='utf-8-sig') as fh:
            result['coverage_by_year'][series] = coverage(r['observation_date'] for r in csv.DictReader(fh) if fl.to_float(r[series]) is not None)
    panel = list(rows(PANEL))
    latest = panel[-1]
    session = latest['date']
    result['session'] = session
    result['checks']['latest_turnover_sql_cr'] = turnover_sql(session)
    assert math.isclose(result['checks']['latest_turnover_sql_cr'], latest['turnover_cr'], rel_tol=1e-10)
    indices = {}
    for r in rows(feeds / 'index_history.jsonl'):
        indices.setdefault(r['index'], {})[r['date']] = decimal.Decimal(str(r['close']))
    dates = sorted(indices['NIFTY 50'])
    before = dates[dates.index(session) - parameters()['cash_window']]
    fifty = (indices['NIFTY 50'][session] / indices['NIFTY 50'][before] - 1) * 100
    small = (indices['NIFTY SMALLCAP 250'][session] / indices['NIFTY SMALLCAP 250'][before] - 1) * 100
    spread = float(fifty - small)
    assert math.isclose(spread, latest['cap_spread_20d_pp'], abs_tol=1e-10)
    result['checks']['cap_spread_decimal_pp'] = spread
    positions = [r for r in rows(feeds / 'participant_oi.jsonl') if r['participant'] == 'fii' and r['date'] <= session and r['date'] in dates and r.get('idx_fut_validation') != 'NOT-COVERED']
    values = sorted(100 * r['future_index_long'] / (r['future_index_long'] + r['future_index_short'])
                    for r in positions if r.get('future_index_long') is not None and r.get('future_index_short') is not None
                    and r['future_index_long'] + r['future_index_short'] > 0)
    at = (len(values) - 1) * parameters()['p10_quantile']
    lo, hi = math.floor(at), math.ceil(at)
    cut = values[lo] + (at - lo) * (values[hi] - values[lo])
    assert math.isclose(cut, latest['fii_expanding_p10'], abs_tol=1e-10)
    result['checks']['p10_order_statistic'] = cut
    assert all(r['in_us_10y_spread_bps'] is None for r in panel)
    fpi = list(rows(feeds / 'fpi_investment.jsonl'))
    assert all('net_cr' not in r and r.get('source_url', '').startswith('https://www.fpi.nsdl.co.in/') for r in fpi)
    assert all(abs(r['fpi_buy_cr'] - r['fpi_sell_cr'] - r['fpi_net_cr']) <= .100001 for r in fpi)
    result['checks']['fpi_rows'] = len(fpi)
    result['checks']['fpi_negative_rows'] = sum(r['fpi_net_cr'] < 0 for r in fpi)
    study = fl.read_json(ROOT / 'design/data/diagnostics/flow_streak_study_2026-11-08.json')
    assert len(study['cells']) == 5 * 3 * 2 * 3
    result['study_cells'] = study['cells']
    result['study_verdicts'] = dict(collections.Counter(c['verdict'] for c in study['cells']))
    shards = fl.read_json(ROOT / 'design/agent_briefs/_flowp1_pytest_shards/results.json') or []
    failures = []
    for shard in shards:
        if shard['exit_code'] == 0:
            continue
        body = (ROOT / shard['log']).read_text(encoding='utf-8', errors='replace')
        kind = 'MEMORY_LIMIT' if re.search('MemoryError|out of memory|VirtualAlloc|memory allocation|lost sys.stderr', body, re.I) else 'ASSERTION_OR_OTHER'
        if 'test_zz_real_data_untouched' in shard['file']:
            kind = 'CONCURRENT_BACKFILL_GUARD'
        failures.append({**shard, 'failure_kind': kind})
    result['python_shards'] = {'files': len(shards), 'passed_files': sum(s['exit_code'] == 0 for s in shards), 'failures': failures}
    shot_dir = ROOT / 'design/agent_briefs/_shots_flowp1'
    result['screenshots'] = []
    for path in sorted(shot_dir.glob('flow_panel_preview_*.png')):
        with path.open('rb') as fh:
            size = struct.unpack('>II', fh.read(24)[16:24])
        result['screenshots'].append({'file': str(path.relative_to(ROOT)), 'width': size[0], 'height': size[1]})
    result['browser'] = fl.read_json(shot_dir / 'browser_checks.json')
    result['limitations'] = [
        'NSE cash history remains four sessions; separate FPI investment data is not substituted.',
        'India 10Y yield and yield spread unavailable; G-Sec index points retained separately.',
        'Full MARKET build/browser and monolithic Python/npx TypeScript checks exceeded job memory.',
        'Screenshots are explicitly the source flow-panel preview, not full MARKET acceptance.',
        'No forward paper, trade permission, or sizing use; all registered cuts UNTESTED.',
        'Exact model variant is not exposed by host prompt/environment; attribution records unknown honestly.',
    ]
    fl.write_json_atomic(OUT, result)
    print(json.dumps({k: result[k] for k in ('session', 'checks', 'study_verdicts', 'python_shards')}, indent=2))


if __name__ == '__main__':
    main()
