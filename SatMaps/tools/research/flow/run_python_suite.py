"""Run the full web/tools suite file by file so module caches fit below 500 MB."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
out = ROOT / 'design/agent_briefs/_flowp1_pytest_shards'
out.mkdir(exist_ok=True)
results = []
for i, path in enumerate(sorted((ROOT / 'web/tools').rglob('test_*.py'))):
    started = time.monotonic()
    log = out / (str(i) + '_' + path.stem + '.txt')
    command = [sys.executable, '-m', 'pytest', str(path), '-q', '--tb=short', '-p', 'no:cacheprovider',
               '--basetemp', str(ROOT / 'design/agent_briefs/_pyt_flowp1' / path.stem)]
    with log.open('w', encoding='utf-8') as fh:
        try:
            result = subprocess.run(command, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT, timeout=300)
            code = result.returncode
        except subprocess.TimeoutExpired:
            # subprocess.run terminates only its own child; never an unrelated process.
            code = 'TIMEOUT_300S'
    item = {'file': str(path.relative_to(ROOT)), 'exit_code': code, 'log': str(log.relative_to(ROOT)),
            'seconds': round(time.monotonic() - started, 2)}
    results.append(item)
    (out / 'results.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
    print(f'{i + 1}: {path.name}: {code}', flush=True)
raise SystemExit(int(any(r['exit_code'] != 0 for r in results)))
