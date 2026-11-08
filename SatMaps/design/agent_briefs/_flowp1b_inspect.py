import json
import re
import sys
from pathlib import Path
root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
from tools.research.reg30.common import limit_memory
limit_memory()
meta = json.loads((root / 'design/data/feeds/fiidii_cash_backfill.meta.json').read_text())
for p in meta['source_probes']:
    if p.get('evidence') and ('main-' in p['url_pattern'] or '/fii-dii.js' in p['url_pattern']):
        body = (root / 'design/data/feeds' / p['evidence']).read_text(encoding='utf-8')
        print(p['url_pattern'])
        print('\n'.join(dict.fromkeys(re.findall(r'.{0,90}(?:Fii|FII|DII|fii|dii|chunk-).{0,160}', body)))[:12000])
oi = json.loads((root / 'design/data/feeds/participant_oi_backfill.meta.json').read_text())
print('OI meta', {k: oi.get(k) for k in ['coverage_by_year', 'refetched_dates', 'errors', 'missing_turnover_sessions', 'source_quality_sessions']})
