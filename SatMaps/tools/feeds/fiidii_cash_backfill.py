"""Official cash/FPI history, preserving the distinction between the series.

NSDL's public archive is an ASP.NET form, not a dated fiidiiTradeReact API.
Its equity net includes primary-market investments: it is never FII cash.
"""
from __future__ import annotations

import argparse
import calendar
import datetime as dt
import html
import hashlib
import json
import math
import re
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from . import feedlib as fl
from .nse_http import default_client, FeedFetchError
from .fiidii_cash import parse_fiidii, URL as SNAPSHOT

NSDL = 'https://www.fpi.nsdl.co.in/web/Reports/Archive.aspx'
NSE_ARCHIVE = 'https://www.nseindia.com/all-reports/historical-equities-fii-fpi-dii-trading-activity'
SEBI = 'https://www.sebi.gov.in/statistics/fpi-investment/archive/'
PARSER_VERSION = 'nsdl-route-parentheses-v2'


def probe_cash_history(since, until, *, out_dir=fl.OUT_DIR, client=None):
    """Audit official entry points in order; never convert FPI investment to cash.

    Public page links establish archive/API provenance. An HTML success alone
    is not data coverage. Existing snapshot rows are kept byte-for-byte.
    """
    out_dir = Path(out_dir)
    client = client or default_client(timeout=15, retries=1)
    probes = []
    evidence = out_dir / 'flow_source_probes/cash_p1b'
    evidence.mkdir(parents=True, exist_ok=True)
    roots = [('SEBI', SEBI + '2010.html'), ('NSE', NSE_ARCHIVE),
             ('BSE', 'https://www.bseindia.com/markets/equity/EQReports/MarketWatch.aspx?expandable=0')]
    deadline = time.monotonic() + 450
    for source, root in roots:
        queue, seen = [(root, None)], set()
        while queue and len(seen) < 8 and time.monotonic() + 45 < deadline:
            url, discovered_from = queue.pop(0)
            if url in seen:
                continue
            seen.add(url)
            record = {'source': source, 'url_pattern': url, 'discovered_from': discovered_from,
                      'http_status': None, 'rows_parsed': 0, 'verdict': 'NOT-COVERED'}
            try:
                raw = client.get_bytes(url, cache=False)
                body = raw.decode('utf-8-sig', 'replace')
                record['http_status'] = 200
                path = evidence / (hashlib.sha256(url.encode()).hexdigest()[:16] + '.txt')
                path.write_bytes(raw)
                record['evidence'] = str(path.relative_to(out_dir))
                parser = Tables()
                parser.feed(body)
                record['table_rows_seen'] = len(parser.rows)
                record['fpi_rows_excluded'] = len(parse_nsdl(body, url)) if source == 'SEBI' else 0
                record['reason'] = ('SEBI FPI investment is not paired FII/DII equity cash' if source == 'SEBI'
                                    else 'No validated dated paired equity-cash buy/sell/net series in this response')
                links = [urljoin(url, html.unescape(link)) for link in
                         re.findall(r'(?:href|src)=[\"\']([^\"\']+)', body, re.I)]
                candidates = [link for link in links if urlsplit(link).hostname == urlsplit(root).hostname
                              and not urlsplit(link).fragment and '/static/' not in link
                              and not re.search(r'/(hindi|marathi|gujarati|bengali|tamil|kannada|telugu|punjabi|malayalam|oriya|assamese|urdu)/', link)
                              and (re.search(r'/reports/fii-dii|fii.*\.js|fii.*\.csv', link, re.I)
                                   or (source == 'BSE' and re.search(r'(main[^/]*\.js|fii|dii)', link, re.I)))]
                record['discovered_links'] = list(dict.fromkeys(candidates))
                queue += [(link, url) for link in record['discovered_links'] if link not in seen]
            except (FeedFetchError, ValueError) as exc:
                record.update(http_status=getattr(exc, 'status', None), reason=str(exc))
            probes.append(record)
    cash = fl.read_jsonl(out_dir / 'fiidii_cash.jsonl')
    yearly = {str(y): {cat: sum(r['date'].startswith(str(y)) and r['category'] == cat for r in cash)
                       for cat in ('FII', 'DII')} for y in range(since.year, until.year + 1)}
    meta_path = out_dir / 'fiidii_cash_backfill.meta.json'
    meta = fl.read_json(meta_path) or {}
    meta.update(status='PARTIAL', cash_history_status='NOT-COVERED', source_probes=probes,
                cash_rows_by_year=yearly, row_count=len(cash),
                not_covered_ranges=[{'since': str(since), 'until': str(until), 'status': 'NOT-COVERED',
                  'reason': 'Official pages probed; no validated paired daily FII/DII cash archive obtained. Existing snapshots retained.'}],
                cross_validation={'status': 'NOT-COVERED', 'requested_dates': 12, 'validated_dates': 0,
                  'reason': 'No historical paired series or second comparable official source obtained; no confidence upgraded.'})
    fl.write_json_atomic(meta_path, meta)
    return meta


def number(value):
    text = str(value).strip().replace(',', '')
    if text.startswith('(') and text.endswith(')'):
        text = '-' + text[1:-1]
    value = fl.to_float(text)
    return value if value is not None and math.isfinite(value) else None


class Tables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self.row, self.cell = [], None, None
        self.hidden = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'tr':
            self.row = []
        elif tag in ('td', 'th') and self.row is not None:
            self.cell = []
        elif tag == 'input' and a.get('type') == 'hidden':
            self.hidden[a.get('name')] = a.get('value', '')

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ('td', 'th') and self.cell is not None and self.row is not None:
            self.row.append(' '.join(' '.join(self.cell).split()))
            self.cell = None
        elif tag == 'tr' and self.row is not None:
            self.rows.append(self.row)
            self.row = None


def parse_nsdl(text, source_url):
    """Recognise dated Equity INR-cr rows only, excluding totals/debt/USD cells."""
    parser = Tables()
    parser.feed(text)
    rows = []
    day = None
    for cells in parser.rows:
        # NSDL equity row: date (rowspan), Equity, gross purchases INR/USD,
        # gross sales INR/USD, net INR/USD. Continuation debt rows are ignored.
        if not any(c.strip().lower() == 'equity' for c in cells):
            continue
        ix = next(i for i, c in enumerate(cells) if c.lower() == 'equity')
        dates = [fl.parse_date(c) for c in cells[:ix]]
        day = next((d for d in dates if d), None)
        tail = cells[ix + 1:]
        route = tail[0] if tail else ''
        if route == 'Stock Exchange':
            nums = [number(c) for c in tail[1:4]]
            buy, sell, net = nums if len(nums) == 3 else (None, None, None)
            kind = 'NSDL_FPI_EQUITY_STOCK_EXCHANGE'
        else:
            nums = [number(c) for c in tail]
            buy, sell, net = (nums[0], nums[2], nums[4]) if len(nums) == 6 else (None, None, None)
            kind = 'NSDL_FPI_EQUITY'
        if day is None or None in (buy, sell, net):
            continue
        if abs(buy - sell - net) > 0.100001:
            continue
        rows.append({'date': day.isoformat(), 'as_of': day.isoformat(), 'fpi_net_cr': net,
                     'fpi_buy_cr': buy, 'fpi_sell_cr': sell, 'source_kind': kind,
                     'source_url': source_url, 'date_kind': 'reporting_date',
                     'reason': 'Depository FPI reporting-date series; not NSE FII cash; route retained in source_kind'})
    return rows


def run(since, until, *, out_dir=fl.OUT_DIR, client=None, minutes=60):
    out_dir = Path(out_dir)
    client = client or default_client(timeout=15, retries=1)
    cursor_path = out_dir / 'fiidii_cash_backfill.cursor.json'
    cursor = fl.read_json(cursor_path) or {}
    completed = set(cursor.get('completed_months', [])) if cursor.get('parser_version') == PARSER_VERSION else set()
    fpi_path = out_dir / 'fpi_investment.jsonl'
    fpi = {r['date']: r for r in fl.read_jsonl(fpi_path)}
    errors, sources = [], []
    deadline = time.monotonic() + min(60, max(0, minutes)) * 60
    # Keep accumulating the authentic NSE snapshot, never pretend its date arg works.
    cashpath = out_dir / 'fiidii_cash.jsonl'
    cash = fl.read_jsonl(cashpath)
    try:
        fresh, problems = parse_fiidii(client.get_json(SNAPSHOT, cache=False))
        fresh = [r for r in fresh if since <= fl.parse_date(r['date']) <= until]
        fl.stamp_pit(fresh, key=lambda r: (r['date'], r['category']), prev_rows=cash)
        keys = {(r['date'], r['category']) for r in fresh}
        cash = sorted([r for r in cash if (r['date'], r['category']) not in keys] + fresh,
                      key=lambda r: (r['date'], r['category']))
        fl.write_jsonl_atomic(cashpath, cash)
        errors.extend(problems)
    except FeedFetchError as exc:
        errors.append(str(exc))
    # Official month-to-date data also survives an unavailable older form archive.
    url = 'https://www.fpi.nsdl.co.in/web/Reports/Monthly.aspx'
    try:
        body = client.get_bytes(url, cache=False).decode('utf-8-sig', 'replace')
        parsed = [r for r in parse_nsdl(body, url) if since <= fl.parse_date(r['date']) <= until]
        fl.stamp_pit(parsed, key=lambda r: r['date'], prev_rows=fpi.values())
        fpi.update({r['date']: r for r in parsed})
        if fpi:
            fl.write_jsonl_atomic(fpi_path, [fpi[d] for d in sorted(fpi)])
    except FeedFetchError as exc:
        errors.append(str(exc))
    # Record probes of the official historical entry points, not third-party mirrors.
    for url in [NSE_ARCHIVE, SEBI + '2010.html']:
        try:
            raw = client.get_bytes(url, cache=True)
            sources.append({'url': url, 'bytes': len(raw)})
            (out_dir / ('cash_archive_nse.html' if url == NSE_ARCHIVE else 'cash_archive_sebi2010.html')).write_bytes(raw)
        except FeedFetchError as exc:
            errors.append(str(exc))
    month = since.replace(day=1)
    consecutive_empty = 0
    while month <= until and time.monotonic() + 100 < deadline:
        key = month.strftime('%Y-%m')
        if key not in completed:
            end = min(until, month.replace(day=calendar.monthrange(month.year, month.month)[1]))
            try:
                page = client.get_bytes(NSDL, cache=False).decode('utf-8-sig', 'replace')
                form = Tables()
                form.feed(page)
                data = {**form.hidden, '__EVENTTARGET': 'btnSubmit1', '__EVENTARGUMENT': '',
                        'hdnDate': end.strftime('%d-%b-%Y'), 'txtDate': end.strftime('%d-%b-%Y')}
                body = client.post_bytes(NSDL, data).decode('utf-8-sig', 'replace')
                evidence = out_dir / 'flow_source_probes/nsdl' / (key + '.html')
                evidence.parent.mkdir(parents=True, exist_ok=True)
                evidence.write_text(body, encoding='utf-8')
                source = NSDL + '#to-date=' + end.isoformat()
                parsed = [r for r in parse_nsdl(body, source) if since <= fl.parse_date(r['date']) <= until]
                for r in parsed:
                    r['request_form'] = {'hdnDate': end.strftime('%d-%b-%Y'), '__EVENTTARGET': 'btnSubmit1'}
                    r['source_evidence'] = str(evidence)
                if not parsed:
                    (out_dir / 'nsdl_archive_unparsed.html').write_text(body, encoding='utf-8')
                    raise FeedFetchError(f'{key}: no validated dated equity INR-cr rows in archive response', url=source)
                fl.stamp_pit(parsed, key=lambda r: r['date'], prev_rows=fpi.values())
                fpi.update({r['date']: r for r in parsed})
                fl.write_jsonl_atomic(fpi_path, [fpi[d] for d in sorted(fpi)])
                completed.add(key)
                consecutive_empty = 0
            except FeedFetchError as exc:
                errors.append(str(exc))
                consecutive_empty += 1
            fl.write_json_atomic(cursor_path, {'completed_months': sorted(completed), 'last_attempt': key,
                                               'errors': errors[-5:], 'parser_version': PARSER_VERSION})
            if consecutive_empty >= 3:
                break
        month = (month.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    byyear = lambda rows: {str(y): len({r['date'] for r in rows if r['date'].startswith(str(y))})
                           for y in range(since.year, until.year + 1)}
    meta = {'feed': 'fiidii_cash_backfill', 'status': 'PARTIAL', 'row_count': len(cash),
            'asof': max((r['date'] for r in cash), default=None), 'errors': errors,
            'source_probes': sources, 'cash_coverage_by_year': byyear(cash),
            'fpi_coverage_by_year': byyear(fpi.values()), 'completed_months': sorted(completed),
            'reason': 'NSE cash historical daily archive not yet validated; FPI is a separate series'}
    fl.write_json_atomic(out_dir / 'fiidii_cash_backfill.meta.json', meta)
    return meta


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--since', default='2010-01-01')
    ap.add_argument('--until', default=fl.today_ist().isoformat())
    ap.add_argument('--minutes', type=float, default=60)
    ap.add_argument('--cash-only', action='store_true', help='Probe cash archives without repeating the separate NSDL FPI backfill')
    a = ap.parse_args()
    if a.cash_only:
        fl.print_meta(probe_cash_history(dt.date.fromisoformat(a.since), dt.date.fromisoformat(a.until)))
    else:
        fl.print_meta(run(dt.date.fromisoformat(a.since), dt.date.fromisoformat(a.until), minutes=a.minutes))
