"""Observe only the public feed cursor; never inspect other processes."""
import hashlib
import json
import time
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.research.reg30.common import limit_memory

limit_memory()
root = Path(__file__).resolve().parents[2]
path = root / 'design/data/feeds/participant_oi_backfill.cursor.json'
start = stable = time.monotonic()
last = None
while time.monotonic() - start < 540:
    current = hashlib.sha256(path.read_bytes()).hexdigest()
    if current != last:
        last, stable = current, time.monotonic()
    if time.monotonic() - stable >= 300:
        break
    time.sleep(5)
result = {'quiet_seconds': time.monotonic() - stable, 'sha256': last,
          'quiet_five_minutes': time.monotonic() - stable >= 300}
(root / 'design/agent_briefs/_flowp1b_cursor_observation.json').write_text(json.dumps(result, indent=2))
print(result)
