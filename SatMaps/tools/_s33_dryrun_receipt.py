#!/usr/bin/env python3
"""S-33 dry-run receipt generator. Produces a redacted dry-run outbox + summary
under views/audit/s33/. Events are LABELED fixtures (not admitted product data)."""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)  # HERE is <repo>/tools
sys.path.insert(0, os.path.join(REPO, 'tools', 'live_shortlist'))

import delivery  # noqa: E402

OUT = os.path.join(REPO, 'views', 'audit', 's33')
os.makedirs(OUT, exist_ok=True)
for f in ('state.json', 'outbox.jsonl'):
    p = os.path.join(OUT, f)
    if os.path.exists(p):
        os.remove(p)

T0 = datetime(2026, 10, 2, 10, 0, 0, tzinfo=timezone.utc)
cfg = json.load(open(os.path.join(REPO, 'tools', 'live_shortlist', 'config.json'), encoding='utf-8'))
cfg['delivery']['enabled'] = False  # as shipped

clk = [T0]


def clock():
    return clk[0]


d = delivery.Delivery(cfg, transport=None,
                      state_path=os.path.join(OUT, 'state.json'),
                      outbox_path=os.path.join(OUT, 'outbox.jsonl'),
                      clock=clock, sleep=lambda s: None, dry_run=True)


def ev(kind, symbol, ts, price):
    return {"kind": kind, "symbol": symbol, "series": "EQ", "price": price,
            "exchange_ts": ts, "source": "fixture (labeled, not admitted data)",
            "plan_version": "v1", "setup_version": "fixture", "reason": "labeled dry-run fixture"}


r1 = d.submit(ev("SETUP_CONFIRMED", "AAA", T0.isoformat(), 101.0))
r2 = d.submit(ev("STOP_INVALIDATED", "BBB", T0.isoformat(), 88.5))
fl = d.flush()  # invalidation BBB first, then setup AAA
r3 = d.submit(ev("SETUP_CONFIRMED", "AAA", T0.isoformat(), 101.0))  # duplicate AFTER send -> deduped
fl2 = d.flush()
summary = d.summary()

lines = []
lines.append("S-33 dry-run receipt (redacted) - generated " + datetime.now(timezone.utc).isoformat())
lines.append("Channel: telegram_bot_api | enabled=False (as shipped) | dry_run=True | no network calls")
lines.append("")
lines.append("events: setup AAA -> " + r1["decision"] + " | invalidation BBB -> " + r2["decision"] +
             " | duplicate AAA (after send) -> " + r3["decision"])
lines.append("flush #1 (invalidation should lead): " + json.dumps(fl) + " | flush #2: " + json.dumps(fl2))
lines.append("summary: " + json.dumps(summary))
lines.append("")
lines.append("outbox lines (redacted destination, full message text):")
for raw in open(os.path.join(OUT, 'outbox.jsonl'), encoding='utf-8').read().splitlines():
    e = json.loads(raw)
    lines.append("  " + e["decision"] + " | " + e["event_id"] + " | to " + e.get("to_redacted", "?"))
    if "text" in e:
        lines.append("    first line: " + e["text"].splitlines()[0])
open(os.path.join(OUT, 'DRYRUN_SUMMARY.txt'), 'w', encoding='utf-8').write("\n".join(lines) + "\n")
print("\n".join(lines))
print("")
print("outbox bytes:", os.path.getsize(os.path.join(OUT, 'outbox.jsonl')))
