"""Stream the alpha daily-panel turnover definition without loading a price panel.

Matches alpha.data.read_years: EQ preferred over BE per symbol/session,
turnover_cr = volume * close / 1e7. This is the panel proxy, not reported value.
"""
from pathlib import Path
from collections import defaultdict
import math

from . import feedlib as fl


def run(out_dir=fl.OUT_DIR):
    import pyarrow.parquet as pq
    from tools.research.alpha.data import CHART, SERIES_RANK

    rows = []
    for path in sorted(Path(CHART).glob('daily-*.parquet')):
        # Only four numeric/string fields and the key, in bounded record batches.
        best = {}
        for batch in pq.ParquetFile(path).iter_batches(batch_size=4096,
                columns=['date', 'symbol', 'series', 'volume', 'close'], use_threads=False):
            for r in batch.to_pylist():
                if r['series'] not in SERIES_RANK:
                    continue
                day = str(r['date'])[:10]
                key = (day, r['symbol'])
                rank = SERIES_RANK[r['series']]
                if key in best and best[key][0] <= rank:
                    continue
                v = fl.to_float(r['volume'])
                c = fl.to_float(r['close'])
                valid = v is not None and c is not None and math.isfinite(v) and math.isfinite(c)
                best[key] = (rank, v * c / 1e7 if valid else None)
        totals, counts, missing = defaultdict(float), defaultdict(int), defaultdict(int)
        for (day, _), (_, value) in best.items():
            if value is None:
                missing[day] += 1
            else:
                totals[day] += value
                counts[day] += 1
        rows.extend({'date': d, 'as_of': d, 'turnover_cr': None if missing[d] else totals[d],
                     'symbols': counts[d], 'missing_symbols': missing[d], 'source_path': str(path),
                     'coverage_reason': f'NOT-COVERED: {missing[d]} rows lack finite volume/close' if missing[d] else None,
                     'method': 'alpha.data.read_years EQ/BE dedup; volume*close/1e7'}
                    for d in sorted(totals))
    fl.stamp_pit(rows, key=lambda r: r['date'], prev_rows=fl.read_jsonl(Path(out_dir) / 'nse_cash_turnover.jsonl'))
    return fl.finish_feed('nse_cash_turnover', out_dir=Path(out_dir), rows=rows,
                          asof=max((r['date'] for r in rows), default=None))


if __name__ == '__main__':
    fl.print_meta(run())
