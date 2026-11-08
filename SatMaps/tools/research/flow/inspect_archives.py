"""Print public archive table shapes, retaining raw evidence locally."""
from tools.feeds import feedlib as fl
from tools.feeds.nse_http import default_client, FeedFetchError
from tools.feeds.fiidii_cash_backfill import Tables

client = default_client(timeout=12, retries=0)
for name, url in [
    ('nsdl_latest', 'https://www.fpi.nsdl.co.in/web/Reports/Latest.aspx'),
    ('nsdl_monthly', 'https://www.fpi.nsdl.co.in/web/Reports/Monthly.aspx'),
    ('cdsl_archive', 'https://www.cdslindia.com/Publications/FIITrends.aspx'),
]:
    try:
        raw = client.get_bytes(url, cache=True)
        path = fl.OUT_DIR / 'flow_source_probes' / (name + '.html')
        path.write_bytes(raw)
        parser = Tables()
        parser.feed(raw.decode('utf-8-sig', 'replace'))
        print(name, [r for r in parser.rows if any('Equity' in x or '2026' in x for x in r)][:8])
    except FeedFetchError as exc:
        print(name, str(exc))

# Inspect one dated archive against the parser, not against a coverage assumption.
url = 'https://www.fpi.nsdl.co.in/web/Reports/Archive.aspx'
parser = Tables()
parser.feed(client.get_bytes(url, cache=False).decode('utf-8-sig', 'replace'))
data = {**parser.hidden, '__EVENTTARGET': 'btnSubmit1', '__EVENTARGUMENT': '',
        'hdnDate': '31-Jan-2010', 'txtDate': '31-Jan-2010'}
body = client.post_bytes(url, data).decode('utf-8-sig', 'replace')
(fl.OUT_DIR / 'flow_source_probes/nsdl_jan2010.html').write_text(body, encoding='utf-8')
parsed = Tables()
parsed.feed(body)
print('archive_jan2010', [r for r in parsed.rows if any('Equity' == x for x in r)][:25])
