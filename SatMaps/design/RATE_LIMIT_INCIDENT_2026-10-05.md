# Rate-limit resilience for delegated build lanes — 2026-10-05

## Incident

Both children dispatched 2026-10-05 06:49 (S-70 briefing UI, S-71 prospective ledger) died with:

```
HTTP 429: Go usage limit exceeded
OpenCode Go rate-limited every one of 3 attempts
```

S-70: 18 api_calls / 2513.7s · S-71: 13 api_calls / 2516.09s. **Zero files written** — `views/audit/s70`, `views/audit/s71`, `tools/s70*.py`, `tools/s71*.py` all absent. Clean failure, nothing to salvage or reconcile.

## Why it happened

`delegation.provider = opencode-go` + `delegation.model = deepseek-v4.1-flash`. Both lanes ran **concurrently** against one provider quota. Earlier single-lane dispatches (S-47 → S-68) all completed; the first same-provider parallel pair hit the ceiling. Prior successful dual-lane runs (S-19/S-52 era) predate the current quota.

## Standing rules adopted (DEC-089)

1. **One lane per provider at a time.** Two children are still allowed — but only when they target DIFFERENT providers. With one provider configured, lanes serialize.
2. **Re-dispatch on 429 is delayed, not immediate.** A failed node returns to the queue; do not re-fire into the same window. The graph already keeps it TODO, so the loop picks it up on the next cycle.
3. **A 429'd child is not a defect.** Record it as provider-capacity, not implementation failure. Never partially accept a child's work after a 429 (there is none).
4. **Fallback provider is the real fix, and it needs one human action:** `hermes fallback add` is interactive-only (no CLI flags), so it cannot be configured from a subagent or unattended cron. Owner runs it once; every later lane then survives a provider 429 automatically.

## Queue state at incident time

DONE 67 · RUNNING 4 (S-16, S-57 stale claims + S-70, S-71 returned to TODO by the picker) · TODO 7.
Re-dispatch order after the window clears: **S-70 → S-71** (serialized), then S-72 (needs S-70+S-71), then S-73, then the S-16→S-17→S-45 and S-57→S-58 chains, then S-28/S-29.