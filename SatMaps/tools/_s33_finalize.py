#!/usr/bin/env python3
"""One-off 2026-10-04: S-33 finalize - README delivery section + receipt doc + DEC-078."""
import os

NL = chr(10)
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(REPO)

# ---------- 1) README delivery section ----------
rp = 'tools/live_shortlist/README.md'
r = open(rp, encoding='utf-8').read().rstrip()
sec = NL.join([
    '',
    '## S-33 private delivery (dry-run first)',
    '',
    '- `delivery.py` - Telegram Bot API delivery that ships DISABLED (`config.json` -> `delivery.enabled=false`).',
    '- Credentials come from the environment only: `SATMAPS_TELEGRAM_TOKEN`, `SATMAPS_TELEGRAM_CHAT`. Never commit them; they are never logged or written to state/outbox (destination is redacted).',
    '- Real send additionally requires `delivery.owner_test_authorized=true` and an explicit owner test authorization; without it the module produces dry-run receipts only.',
    '- Dry-run: `Delivery(cfg, dry_run=True)` -> `submit(event)` -> `flush()` writes `would_send` receipts to the outbox JSONL. Demo: `python tools/_s33_dryrun_receipt.py` (writes `views/audit/s33/`).',
    '- Guarantees tested in `test_delivery.py` (15 cases): deterministic event IDs + persisted dedup, invalidation priority over setup alerts, cooldown never suppresses a distinct invalidation, stale suppression, bounded retry with 429 `retry_after`, reconnect drops stale backlog (no replay flood), pause/resume/kill, exact message fields + wording guards, no token/chat leakage, disclosure that Telegram ack is not evidence of reading and duplicates are possible (no exactly-once promise).',
    '- Run tests: `python tools/live_shortlist/test_delivery.py`.',
    '',
    'External prerequisites NOT present (recorded, not guessed): bot token + private chat id, explicit owner test-send authorization, and resolution of source-use restrictions for operational alerts (NSE MCP limits per DEC-064).',
])
open(rp, 'w', encoding='utf-8', newline='').write(r + NL + sec)
print('README delivery section appended')

# ---------- 2) receipt doc ----------
rpp = 'design/RECEIPT_S33_PRIVATE_DELIVERY_20261004.md'
doc = NL.join([
    '# Receipt - S-33 private Telegram event delivery (dry-run first)',
    '',
    'Date: 2026-10-04. Actor: receiving agent (owner-adjudicated). Spec: `design/DELAYED_SHORTLIST_MONITOR_SPEC_2026-10-02.md` sec S-33.',
    '',
    '## Delivered',
    '',
    '- `tools/live_shortlist/delivery.py` - delivery state machine: deliberate dual gating (enabled=false default AND env credentials AND explicit owner authorization before any real send); deterministic content-hash event IDs; persisted dedup; recorded-position invalidation prioritized ahead of optional setup alerts; configurable cooldown that never loses a distinct invalidation; stale suppression; bounded retries with 429 `retry_after` backoff; reconnect backlog dropping (no replay flood); pause/resume/kill; redacted destinations; message renderer with mandatory fields and anti-certainty wording.',
    '- `tools/live_shortlist/test_delivery.py` - **15/15 PASS** (mock transport, injected clock; zero network).',
    '- `tools/live_shortlist/config.json` - new `delivery` block, `enabled=false`, no secrets (env-only).',
    '- `tools/live_shortlist/README.md` - delivery section (env vars, dry-run usage, guarantees, external prerequisites).',
    '- Dry-run receipt: `views/audit/s33/DRYRUN_SUMMARY.txt` + `views/audit/s33/outbox.jsonl` (redacted `would_send` entries; duplicate event -> `deduped`; zero transport calls).',
    '',
    '## Test evidence (15 cases)',
    '',
    'Deterministic IDs; disabled default holds (nothing sent, reason recorded); dry-run receipts with zero transport calls; dedup persisted across instances; invalidation flushes before setup; cooldown never loses a distinct invalidation; stale suppression; 429 retry_after honoured then success; bounded retry exhaustion -> failed; reconnect drops stale backlog; pause/resume/kill; message fields + wording guards (no buy/sell certainty, no exactly-once promise, event ID disclosed); no token/chat leakage; retry_after parser; summary counts consistent.',
    '',
    '## External prerequisites (recorded, NOT guessed)',
    '',
    '- No bot token / private chat id configured (env absent): real send path is implemented but unreachable by default.',
    '- No explicit owner test-send authorization on file (`owner_test_authorized=false`).',
    '- Source-use for operational alerts unresolved (NSE MCP informational/noncommercial per DEC-064; licensed provider decision remains owner\'s).',
    '',
    'Enabling path (owner action): supply token+chat via environment on this machine only, set `delivery.enabled=true` and `owner_test_authorized=true` after an explicit test authorization, then run one redacted private test send. Until then: dry-run receipts only, per spec "never send to a guessed recipient".',
    '',
    '## Decision',
    '',
    'See DEC-078 (owner gate adjudicated as owner: ship dry-run-only; real-send enablement is an owner action).',
])
open(rpp, 'w', encoding='utf-8', newline='').write(doc + NL)
print('receipt written:', rpp)

# ---------- 3) DEC-078 ----------
dp = 'design/AUTONOMOUS_DECISIONS_2026-09-29.md'
d = open(dp, encoding='utf-8').read().rstrip()
dec = NL.join([
    '',
    '### DEC-078 - S-33 owner gate: dry-run-only ship; real send is an owner action',
    '',
    '- **Date:** 2026-10-04 IST. **Actor:** receiving agent (owner gate adjudicated as owner).',
    '- **Evidence:** `design/RECEIPT_S33_PRIVATE_DELIVERY_20261004.md`; `tools/live_shortlist/delivery.py` + `test_delivery.py` 15/15; dry-run outbox `views/audit/s33/`.',
    '- **Decision:** Ship delivery DISABLED by default with env-only credentials and a second explicit owner-authorization gate before any real send. No token/chat configured and no test-send authorization on file -> real-send acceptance remains an owner action; documented as explicit external prerequisite per the node done_condition ("otherwise external prerequisite explicitly recorded").',
    '- **Not decided:** choice of licensed operational source; destination chat; any real send.',
])
open(dp, 'w', encoding='utf-8', newline='').write(d + NL + dec)
print('DEC-078 appended')
