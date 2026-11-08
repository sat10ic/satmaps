"""Nifty 10-year G-Sec index history. Index points are NOT bond yield percent."""
import datetime as dt
from pathlib import Path

from . import feedlib as fl
from .index_history import URL, parse_index_history
from .nse_http import default_client, FeedFetchError

INDEX = 'NIFTY 10 YR BENCHMARK G-SEC'


def run(since=dt.date(2010, 1, 1), until=None, *, client=None, out_dir=fl.OUT_DIR):
    until = until or fl.today_ist()
    client = client or default_client(timeout=15, retries=1)
    path = Path(out_dir) / 'india_10y_index.jsonl'
    rows = {r['date']: r for r in fl.read_jsonl(path)}
    errors, urls = [], []
    for a, b in fl.date_chunks(since, until, 360):
        params = {'indexType': INDEX, 'from': fl.nse_date(a), 'to': fl.nse_date(b), 'csv': 'true'}
        url = URL + '?' + '&'.join(f'{k}={v}' for k, v in params.items())
        urls.append(url)
        try:
            raw = client.get_json(URL, params, cache=True, cache_ttl=30 * 86400)
            if len(raw.get('data', [])) == 70:
                raise FeedFetchError('capped 70-row index response', url=url)
            part, bad = parse_index_history(raw, INDEX, url)
            for r in part:
                if a <= fl.parse_date(r['date']) <= b:
                    r.update(india_10y_yield_pct=None, yield_status='NOT-COVERED',
                             yield_reason='NSE index OHLC are index points, not a yield; no validated daily yield leg')
                    rows[r['date']] = r
            if bad:
                errors.append(f'{a}: {bad} invalid rows')
        except FeedFetchError as exc:
            errors.append(str(exc))
    held = [rows[d] for d in sorted(rows)]
    fl.stamp_pit(held, key=lambda r: r['date'], prev_rows=fl.read_jsonl(path))
    return fl.finish_feed('india_10y_index', out_dir=Path(out_dir), rows=held,
                          asof=max(rows, default=None), source_urls=urls, status=fl.PARTIAL,
                          reason='NOT-COVERED: India 10Y yield; index levels cannot form a yield spread',
                          extra={'errors': errors, 'coverage_by_year': {str(y): sum(d.startswith(str(y)) for d in rows)
                                 for y in range(since.year, until.year + 1)}})


if __name__ == '__main__':
    fl.print_meta(run())
