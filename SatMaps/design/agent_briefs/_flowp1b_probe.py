"""Serial public-page discovery, using the existing bounded feed client."""
import json
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from urllib.parse import urljoin
from tools.feeds.nse_http import default_client, FeedFetchError

out = Path('design/agent_briefs/_flowp1b_source_discovery.json')
client = default_client(timeout=15, retries=1)
records = []
for url in ['https://www.sebi.gov.in/statistics.html',
            'https://www.sebi.gov.in/statistics/fpi-investment/archive/2010.html',
            'https://www.nseindia.com/all-reports/historical-equities-fii-fpi-dii-trading-activity',
            'https://www.bseindia.com/markets/equity/EQReports/MarketWatch.aspx?expandable=0']:
    record = {'url_pattern': url, 'rows_parsed': 0}
    try:
        raw = client.get_bytes(url, cache=False)
        body = raw.decode('utf-8-sig', 'replace')
        links = [urljoin(url, link) for link in re.findall(r'(?:href|src)=[\"\']([^\"\']+)', body, re.I)]
        record.update(http_status=200, verdict='NOT-COVERED: entry page; no validated dated FII/DII cash rows',
                      relevant_links=[s for s in links if re.search('fii|fpi|dii|statistic|foreign', s, re.I)])
        # Keep public HTML only, never response headers or session state.
        evidence = out.with_name('_flowp1b_public_' + str(len(records)) + '.html')
        evidence.write_bytes(raw)
        record['evidence'] = str(evidence)
    except FeedFetchError as exc:
        record.update(http_status=exc.status, verdict='NOT-COVERED: ' + str(exc))
    records.append(record)
    out.write_text(json.dumps(records, indent=2), encoding='utf-8')
    print(json.dumps(record), flush=True)
