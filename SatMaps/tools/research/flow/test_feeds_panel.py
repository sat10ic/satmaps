import datetime as dt
import json
from pathlib import Path

from tools.feeds import feedlib as fl
from tools.feeds.participant_oi import parse_participant_csv
from tools.feeds.participant_oi_backfill import run
from tools.feeds.fiidii_cash_backfill import parse_nsdl
from tools.feeds.nse_http import FeedFetchError
from tools.research.flow.flow_panel import build_panel, parameters
from tools.research.flow.flow_streak_study import cohorts, study


def test_old_oi_header_and_options_survive():
    day = dt.date(2012, 1, 2)
    rows = ['"Participant wise Open Interest as on January 02, 2012"',
            'CLIENT_TYPE,Future Index Long,Future Index Short,Option Stock Put Short']
    rows += [f'{p},10,20,30' for p in ['FII ', 'DII', 'Pro', 'Client']]
    rows += ['TOTAL,40,80,120']
    parsed = parse_participant_csv('\n'.join(rows), day, 'https://nsearchives.nseindia.com/example')
    assert parsed['title_date'] == day
    assert parsed['rows'][0]['option_stock_put_short'] == 30
    assert not parsed['sum_mismatches']
    # 2017-10-04 archive uses CR separators and a final CRLF.
    mixed = '\r'.join(rows) + '\r\n'
    assert parse_participant_csv(mixed, day, 'https://nsearchives.nseindia.com/example')['rows'] == parsed['rows']


def test_backfill_skips_held_dates_and_resumes_after_404(tmp_path):
    class Client:
        calls = []
        def get_bytes(self, url, **kw):
            self.calls.append(url)
            raise FeedFetchError('not published', url=url, status=404)
    held = [{'date': '2012-01-02', 'participant': p} for p in ('fii', 'dii', 'pro', 'client')]
    fl.write_jsonl_atomic(tmp_path / 'participant_oi.jsonl', held)
    client = Client()
    a, b = dt.date(2012, 1, 2), dt.date(2012, 1, 3)
    run(a, b, client=client, out_dir=tmp_path)
    run(a, b, client=client, out_dir=tmp_path)
    assert len(client.calls) == 1
    assert fl.read_jsonl(tmp_path / 'participant_oi.jsonl') == held


def test_option_total_discrepancy_does_not_erase_valid_futures(tmp_path):
    day = dt.date(2012, 1, 3)
    text = '\n'.join(['"Participant wise Open Interest as on January 03, 2012"',
        'CLIENT_TYPE,Future Index Long,Future Index Short,Option Stock Put Short',
        'FII,10,20,30', 'DII,10,20,30', 'Pro,10,20,30', 'Client,10,20,30', 'TOTAL,40,80,118'])
    class Client:
        def get_bytes(self, url, **kw):
            return text.encode()
    meta = run(day, day, client=Client(), out_dir=tmp_path)
    held = fl.read_jsonl(tmp_path / 'participant_oi.jsonl')
    assert len(held) == 5 and meta['status'] == 'PARTIAL'
    assert all(r['validation_status'] == 'PARTIAL' and r['idx_fut_validation'] == 'OK' for r in held)
    assert held[0]['option_stock_put_short'] == 30


def test_nsdl_route_is_not_relabelled_fii_cash():
    text = '<table><tr><td>06-Nov-2026</td><td>Equity</td><td>Stock Exchange</td><td>100</td><td>60</td><td>40</td><td>0.4</td><td>Rs.94.4</td></tr><tr><td>Total for November</td><td>Equity</td><td>Stock Exchange</td><td>100</td><td>60</td><td>40</td><td>.4</td><td>94</td></tr></table>'
    rows = parse_nsdl(text, 'https://www.fpi.nsdl.co.in/web/Reports/Archive.aspx#to-date=2026-11-06')
    assert len(rows) == 1
    assert rows[0]['fpi_net_cr'] == 40
    assert rows[0]['source_kind'] == 'NSDL_FPI_EQUITY_STOCK_EXCHANGE'
    assert 'net_cr' not in rows[0] and 'category' not in rows[0]


def test_nsdl_parenthesized_sales_are_retained():
    text = '<table><tr><td>13-Jan-2010</td><td>Equity</td><td>Stock Exchange</td><td>2,893.60</td><td>3,154.90</td><td>(261.30)</td><td>(57.54)</td><td>Rs.45.4</td></tr></table>'
    rows = parse_nsdl(text, 'https://www.fpi.nsdl.co.in/web/Reports/Archive.aspx')
    assert len(rows) == 1 and rows[0]['fpi_net_cr'] == -261.30
    assert parse_nsdl(text.replace('(261.30)', 'NaN'), 'https://www.fpi.nsdl.co.in/') == []


def test_panel_asof_features_do_not_change_with_future_rows(tmp_path):
    days = [(dt.date(2026, 1, 1) + dt.timedelta(days=i)).isoformat() for i in range(40)]
    index = [{'date': day, 'index': name, 'close': 100 + i * step}
             for name, step in [('NIFTY 50', 2), ('NIFTY SMALLCAP 250', 1)]
             for i, day in enumerate(days)]
    fl.write_jsonl_atomic(tmp_path / 'index_history.jsonl', index)
    fl.write_jsonl_atomic(tmp_path / 'fiidii_cash.jsonl', [
        {'date': day, 'category': who, 'net_cr': (-1) ** i * i + 1, 'source_url': 'fixture'}
        for i, day in enumerate(days) for who in ('FII', 'DII')])
    fl.write_jsonl_atomic(tmp_path / 'nse_cash_turnover.jsonl', [{'date': d, 'turnover_cr': 1000} for d in days])
    fl.write_jsonl_atomic(tmp_path / 'participant_oi.jsonl', [
        {'date': day, 'participant': who, 'future_index_long': i + 1, 'future_index_short': 100}
        for i, day in enumerate(days) for who in ('fii', 'client')])
    states = {d: {'router': 'CHOPPY', 'phase': 'ROTATION', 'provenance': 'fixture'} for d in days}
    short = build_panel(feeds=tmp_path, upto=days[29], states=states, macro={})
    full = build_panel(feeds=tmp_path, states=states, macro={})
    for a, b in zip(short, full):
        assert {k: v for k, v in a.items() if not k.startswith('research_')} == {
            k: v for k, v in b.items() if not k.startswith('research_')}
    assert short[-1]['router'] == 'CHOPPY'
    assert short[-1]['L0'] == 'NOT-COVERED'
    assert short[-1]['in_us_10y_spread_bps'] is None


def test_cohort_author_buckets_and_extended_day5():
    cuts = parameters()
    row = {'fii_flow_z60': 2, 'fii_net_cr': 10, 'fii_prior_buy_streak': 0}
    for n, bucket in [(0, 'sell_0'), (1, 'sell_1_3'), (3, 'sell_1_3'), (4, 'sell_4_6'), (6, 'sell_4_6'), (7, 'sell_ge7')]:
        assert cohorts({**row, 'fii_prior_sell_streak': n}, cuts) == {bucket}
    assert 'extended_buy_day5_plus' in cohorts({**row, 'fii_prior_sell_streak': 0, 'fii_prior_buy_streak': 4}, cuts)


def test_unknown_router_never_enters_baseline_or_cohort():
    rows = [{'date': '2026-01-01', 'router': 'UNKNOWN', 'fii_flow_z60': 2,
             'fii_net_cr': 10, 'fii_prior_sell_streak': 7, 'research_nifty50_fwd_5d_pct': 1000}]
    result = study(rows)
    assert len(result['cells']) == 90
    assert all(c['n'] == 0 and c['hac_t'] is None and c['q'] is None for c in result['cells'])
