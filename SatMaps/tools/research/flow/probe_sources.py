"""Small official-source probes through the shared polite feed client."""
from tools.feeds.nse_http import default_client, FeedFetchError
from tools.feeds import feedlib as fl

URLS = [
    'https://www.nseindia.com/reports/fii-dii',
    'https://www.fpi.nsdl.co.in/web/Reports/Archive.aspx',
    'https://www.sebi.gov.in/statistics/fpi-investment/archive.html',
    'https://www.nseindia.com/api/historicalOR/indicesHistory?indexType=NIFTY+10+YR+BENCHMARK+G-SEC&from=01-01-2026&to=31-10-2026&csv=true',
    'https://nsearchives.nseindia.com/content/nsccl/fao_participant_oi_02012012.csv',
    'https://www.nseindia.com/all-reports/historical-equities-fii-fpi-dii-trading-activity',
    'https://www.sebi.gov.in/statistics/fpi-investment/archive/1992-2014.html',
    'https://nsearchives.nseindia.com/content/nsccl/fao_participant_oi_04102017.csv',
]


def main():
    client = default_client(timeout=12, retries=0)
    evidence = []
    dest = fl.OUT_DIR / 'flow_source_probes'
    dest.mkdir(exist_ok=True)
    for i, url in enumerate(URLS):
        try:
            raw = client.get_bytes(url, cache=True)
            (dest / f'{i}.txt').write_bytes(raw)
            evidence.append({'url': url, 'bytes': len(raw), 'status': 'FETCHED', 'path': str(dest / f'{i}.txt')})
        except FeedFetchError as exc:
            evidence.append({'url': url, 'status': 'NOT-COVERED', 'reason': str(exc)})
        fl.write_json_atomic(dest / 'manifest.json', evidence)
    print(evidence)


if __name__ == '__main__':
    main()
