"""Reconcile stored official archive HTML to rows, including parenthesized negatives."""
import calendar
import datetime as dt
from pathlib import Path

from tools.feeds import feedlib as fl
from tools.feeds.fiidii_cash_backfill import NSDL, Tables, parse_nsdl


def main():
    path = fl.OUT_DIR / 'fpi_investment.jsonl'
    previous = fl.read_jsonl(path)
    rows = {r['date']: r for r in previous}
    source_counts = {}
    for source in sorted((fl.OUT_DIR / 'flow_source_probes/nsdl').glob('*.html')):
        body = source.read_text(encoding='utf-8')
        table = Tables()
        table.feed(body)
        requested = fl.parse_date(table.hidden.get('hdnDate'))
        if requested is None:
            continue
        url = NSDL + '#to-date=' + requested.isoformat()
        parsed = parse_nsdl(body, url)
        for r in parsed:
            r['request_form'] = {'hdnDate': requested.strftime('%d-%b-%Y'), '__EVENTTARGET': 'btnSubmit1'}
            r['source_evidence'] = str(source)
        fl.stamp_pit(parsed, key=lambda r: r['date'], prev_rows=previous)
        rows.update({r['date']: r for r in parsed})
        source_counts[source.stem] = {'parsed_rows': len(parsed),
                                     'negative_rows': sum(r['fpi_net_cr'] < 0 for r in parsed)}
    fl.write_jsonl_atomic(path, [rows[d] for d in sorted(rows)])
    fl.write_json_atomic(fl.OUT_DIR / 'fpi_reparse_audit.json', source_counts)
    coverage = {str(y): sum(d.startswith(str(y)) for d in rows) for y in range(2010, fl.today_ist().year + 1)}
    fl.finish_feed('fpi_investment', rows=[rows[d] for d in sorted(rows)], asof=max(rows, default=None),
                   source_urls=[NSDL, 'https://www.fpi.nsdl.co.in/web/Reports/Monthly.aspx'],
                   status=fl.PARTIAL, reason='Depository equity stock-exchange FPI reporting dates, not NSE FII cash; not substituted into cash axes',
                   extra={'coverage_by_year': coverage, 'monthly_source_count': len(source_counts),
                          'negative_rows': sum(r['fpi_net_cr'] < 0 for r in rows.values()),
                          'date_kind': 'reporting_date'})
    meta_path = fl.OUT_DIR / 'fiidii_cash_backfill.meta.json'
    meta = fl.read_json(meta_path) or {}
    meta['fpi_coverage_by_year'] = coverage
    meta['reconciled_from_stored_archive_html'] = True
    fl.write_json_atomic(meta_path, meta)
    print(f'Reconciled {len(source_counts)} monthly source files; {len(rows)} dated FPI observations')


if __name__ == '__main__':
    main()
