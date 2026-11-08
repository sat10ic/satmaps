# Receipt - S-33 private Telegram event delivery (dry-run first)

Date: 2026-10-04. Actor: receiving agent (owner-adjudicated). Spec: `design/DELAYED_SHORTLIST_MONITOR_SPEC_2026-10-02.md` sec S-33.

## Delivered

- `tools/live_shortlist/delivery.py` - delivery state machine: deliberate dual gating (enabled=false default AND env credentials AND explicit owner authorization before any real send); deterministic content-hash event IDs; persisted dedup; recorded-position invalidation prioritized ahead of optional setup alerts; configurable cooldown that never loses a distinct invalidation; stale suppression; bounded retries with 429 `retry_after` backoff; reconnect backlog dropping (no replay flood); pause/resume/kill; redacted destinations; message renderer with mandatory fields and anti-certainty wording.
- `tools/live_shortlist/test_delivery.py` - **15/15 PASS** (mock transport, injected clock; zero network).
- `tools/live_shortlist/config.json` - new `delivery` block, `enabled=false`, no secrets (env-only).
- `tools/live_shortlist/README.md` - delivery section (env vars, dry-run usage, guarantees, external prerequisites).
- Dry-run receipt: `views/audit/s33/DRYRUN_SUMMARY.txt` + `views/audit/s33/outbox.jsonl` (redacted `would_send` entries; duplicate event -> `deduped`; zero transport calls).

## Test evidence (15 cases)

Deterministic IDs; disabled default holds (nothing sent, reason recorded); dry-run receipts with zero transport calls; dedup persisted across instances; invalidation flushes before setup; cooldown never loses a distinct invalidation; stale suppression; 429 retry_after honoured then success; bounded retry exhaustion -> failed; reconnect drops stale backlog; pause/resume/kill; message fields + wording guards (no buy/sell certainty, no exactly-once promise, event ID disclosed); no token/chat leakage; retry_after parser; summary counts consistent.

## External prerequisites (recorded, NOT guessed)

- No bot token / private chat id configured (env absent): real send path is implemented but unreachable by default.
- No explicit owner test-send authorization on file (`owner_test_authorized=false`).
- Source-use for operational alerts unresolved (NSE MCP informational/noncommercial per DEC-064; licensed provider decision remains owner's).

Enabling path (owner action): supply token+chat via environment on this machine only, set `delivery.enabled=true` and `owner_test_authorized=true` after an explicit test authorization, then run one redacted private test send. Until then: dry-run receipts only, per spec "never send to a guessed recipient".

## Decision

See DEC-078 (owner gate adjudicated as owner: ship dry-run-only; real-send enablement is an owner action).
