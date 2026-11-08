# tools/live_shortlist — isolated delayed-shortlist adapter (S-30)

**Attribution-ID:** `attr-satmaps-s30-delayed-shortlist-20261002-001`
**Status:** **DISABLED by default (`enabled=false`).** See **DEC-064** in
`design/AUTONOMOUS_DECISIONS_2026-09-29.md`. Source authority:
`design/DELAYED_SHORTLIST_MONITOR_SPEC_2026-10-02.md`.

**Scope:** a timestamped observation layer over frozen EOD shortlists. NOT a trade executor, NOT a
scanner, NOT mobile (PC/laptop only, DEC-044). **Missing live data must never hide an EOD discovery
candidate.**

## Contract (v1) — output document `satmaps.live_shortlist.v1`

```jsonc
{
  "schema": "satmaps.live_shortlist.v1",
  "generated_at": "2026-10-02T22:05:00+05:30",
  "source": { "provider": "<redacted>", "transport": "local-bridge|replay",
              "delay_seconds": 900, "admissibility": "research_only|licensed",
              "provenance": { /* redacted; no tokens/credentialed URLs */ } },
  "frozen": [ { "symbol": "KABRAEXTRU", "series": "EQ", "setup_id": "TREND",
                "setup_version": "v1", "source_session": "2026-10-01", "plan_version": "v1",
                "trigger": 500.0, "invalidation": 470.0, "inspect_only": false } ],
  "observations": [ { "symbol": "KABRAEXTRU", "series": "EQ",
                      "identity_status": "validated",
                      "ltp": 512.3, "day_open": null, "day_high": null, "day_low": null,
                      "day_close": null, "cum_volume": null, "cum_value": null,
                      "value_unit": null, "prev_close": null,
                      "exchange_ts": "2026-10-02T15:29:00+05:30",
                      "received_at": "...", "cache_updated_at": null,
                      "session": "2026-10-02", "available": true, "missing": [] } ],
  "monitored": { "pins": [], "positions": [], "auto": [], "truncated_report": null },
  "poll": { "floor_seconds": 60, "backoff": "exponential", "cap_seconds": 900,
            "exchange_age_budget_seconds": 180 }
}
```

## Binding rules

- **Unknown fields stay null.** Never guess timezone or units. `exchange_ts` must carry a timezone or the
  observation is `available=false` with the reason in `missing` — it is never shifted by assumption.
- **No candles, depth, order-flow, VWAP or delta reconstruction** from LTP snapshots.
- **Series restricted to `EQ` / `BE` / `BZ`** (no derivatives). Symbol/series identity is validated
  only against exact `(symbol, series)` pairs in the caller's canonical universe. A symbol-only
  universe is rejected as ambiguous. If no universe is supplied for research normalization,
  `identity_status` is `unverified`; no identity certification is implied.
- **Pins and recorded positions are never silently truncated**; the monitored cap (default 20) applies to
  auto-included names only, and truncation is reported explicitly. A watchlist item is **not** a position.
- **Polling floor 60 s**, bounded concurrency, provider backoff (cap 900 s); the 180 s exchange-age budget
  is configurable and provisional — measured provider behavior, not a service guarantee. Session validity
  comes from verified session metadata, never a weekday clock.
- **Secrets never** in generated HTML, logs, evidence or URLs; provider access lives behind the local
  bridge pattern (precedent: `live_server.py`, bind `127.0.0.1`). Provenance records pass through
  `redact_provenance()` before being written.
- **Isolation:** this package must not be imported by `ui/` or the EOD build path — enforced by
  `test_adapter.py::isolation`.

## Tests

```
py -3.14 tools/live_shortlist/test_adapter.py     # expected: 19/19 PASS
```

## Integration path (later nodes)

- Provider client (future, licensed): local bridge per `live_server.py` precedent — never in the artifact.
- S-31: deterministic observation states over this contract. S-32: desktop visuals. S-33: Telegram dry-run
  first; real send BLOCKED(external) until credentials + owner authorization. S-34: replay/closure
  evidence.

## S-33 private delivery (dry-run first)

- `delivery.py` - Telegram Bot API delivery that ships DISABLED (`config.json` -> `delivery.enabled=false`).
- Credentials come from the environment only: `SATMAPS_TELEGRAM_TOKEN`, `SATMAPS_TELEGRAM_CHAT`. Never commit them; they are never logged or written to state/outbox (destination is redacted).
- Real send additionally requires `delivery.owner_test_authorized=true` and an explicit owner test authorization; without it the module produces dry-run receipts only.
- Dry-run: `Delivery(cfg, dry_run=True)` -> `submit(event)` -> `flush()` writes `would_send` receipts to the outbox JSONL. Demo: `python tools/_s33_dryrun_receipt.py` (writes `views/audit/s33/`).
- Guarantees tested in `test_delivery.py` (15 cases): deterministic event IDs + persisted dedup, invalidation priority over setup alerts, cooldown never suppresses a distinct invalidation, stale suppression, bounded retry with 429 `retry_after`, reconnect drops stale backlog (no replay flood), pause/resume/kill, exact message fields + wording guards, no token/chat leakage, disclosure that Telegram ack is not evidence of reading and duplicates are possible (no exactly-once promise).
- Run tests: `python tools/live_shortlist/test_delivery.py`.

External prerequisites NOT present (recorded, not guessed): bot token + private chat id, explicit owner test-send authorization, and resolution of source-use restrictions for operational alerts (NSE MCP limits per DEC-064).