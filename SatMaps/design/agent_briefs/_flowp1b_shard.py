"""One bounded pytest file per command; never terminate unrelated processes."""
import json
import subprocess
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
from tools.research.reg30.common import limit_memory
limit_memory()
name = sys.argv[1]
dest = root / 'design/agent_briefs/_flowp1b_pytest_shards'
dest.mkdir(exist_ok=True)
base = root / 'design/agent_briefs/_pyt_flowp1b'
base.mkdir(exist_ok=True)
command = [sys.executable, '-m', 'pytest', 'web/tools/' + name + '.py', '-q', '--tb=short',
           '-p', 'no:cacheprovider', '--basetemp', str(base / name)]
start = time.monotonic()
with (dest / (name + '.txt')).open('w', encoding='utf-8') as fh:
    try:
        result = subprocess.run(command, cwd=root, stdout=fh, stderr=subprocess.STDOUT, timeout=240)
        code = result.returncode
    except subprocess.TimeoutExpired:
        code = 'TIMEOUT_240S'
record = {'file': 'web/tools/' + name + '.py', 'exit_code': code, 'seconds': time.monotonic() - start}
(dest / (name + '.json')).write_text(json.dumps(record, indent=2))
print(record)
