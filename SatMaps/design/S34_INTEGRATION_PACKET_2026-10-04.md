# S-34 — Independent delayed-layer integration packet (2026-10-04)

Node: S-34 (deps S-32, S-33; owner_gate false). Spec: `design/DELAYED_SHORTLIST_MONITOR_SPEC_2026-10-02.md`.
Test per node: integration replay + plan/payload parity + desktop acceptance.

## 1. Integration replay (source -> state -> analytics -> notification)

Runner: `tools/live_shortlist/integration_replay.py` (stdlib; wires the landed modules over the labeled replay
fixtures only). Evidence written to `views/audit/s34/`:

- `integration_receipt.txt` / `integration_report.json` — run summary.
- `live_shortlist_document.json` — module-built `satmaps.live_shortlist.v1` document (the facet contract).
- `events.jsonl` — module event ledger (append-only, idempotent by event id).
- `outbox.jsonl` — delivery dry-run decisions (redacted destination; no network).

Result summary (replay fixture, session 2026-10-02, replay clock 15:45):

- 4 observations normalized; 2 frozen plans carried.
- KABRAEXTRU: state `ABOVE_ON_FIRST_OBSERVATION`; events = 2x first-above + 1 `STALE_GAP` (the 600 s gap
  exceeds the 300 s stale rule — the chain is NOT bridged; second above is again a first-above, not a cross).
- TBZ: `UNAVAILABLE` (`invalid_frozen_plan` — its fixture invalidation is null; nothing invented).
- INDORAMA: `NOT_EVALUATED` (no frozen plan in the fixture).
- Ledger: first append +3, duplicate feed +0 (idempotent).
- Delivery (dry-run): decisions `queued, queued, cooled, queued`; flush `3 sent`; invalidation flushed FIRST
  (priority); duplicate suppressed by cooldown; every message carries the event ID + the not-exactly-once
  disclosure; one row is a LABELED construct for the invalidation path (marked in source strings).

## 2. Independent numbers & parity

`tools/test_s34_integration.py` — **6/6 PASS**:
1. pipeline + independent hand-derived numbers (4 obs; 2 above; 1 stale gap; TBZ unavailable; INDORAMA not evaluated);
2. idempotent ledger (+3 / +0);
3. plan/payload parity (frozen rows verbatim vs the EOD fixture: symbol/series/setup/plan versions/trigger/invalidation) + contract schema;
4. delivery dry-run (labeled, redacted, priority order);
5. **canonical EOD artifacts byte-unchanged** (newest `market_map_2026-*.html` + `track_record.json` hashed before/after);
6. evidence files present.

## 3. Desktop acceptance (PC)

`tools/_s32_facet.cjs` on the root-accepted staging artifacts (`s32_live_shortlist_20261004_luna01` +
`_replay_luna01`) -> `views/audit/s34/`:

- `disabled_viewport.png` / `disabled_facet.png` — **unavailable live preserves discovery**: facet shows the
  honest DISABLED state (source unavailable, ages unavailable, DEC-064 note), while the full discovery UI
  (tonight counts, Ready 196, cards, plans, WATCH controls) stays visible and usable.
- `payload_viewport.png` / `payload_facet.png` — module-computed replay payload renders: RESEARCH ONLY badge
  (derived from the doc's own `admissibility`), 2 shortlist rows with sampled states, distance %, ADR units,
  fresh-vs-old ages (truthfully old), unknown fields left `—`/unavailable.
- Probe: 0 failures, 0 console errors, 0 page errors; badge assertion now derives from the document (no hardcoded badge).

## 4. Honest limitations (closure constraints)

- Fixture replay only; **no live provider is admitted**. NSE MCP stays research/replay-only (DEC-064);
  operational alerts remain DISABLED until the owner admits a licensed source (DEC-064/DEC-078).
- No invented order flow, candles, or real-session tests; the single constructed row for the invalidation path
  is labeled in-source and appears only in the notification-layer dry-run.
- Facet ages render against the browser's current clock, so they show as old on a later date (observed 37 h /
  31 h vs the doc's 2026-10-02 stamps); the facet does not display its own "as-of" render stamp. Logged for the
  S-28/S-29 sweep — if a stamp is wanted, it is a one-line addition.
- Facet rows show distance %/ADR units, not absolute price/trigger (the S-32 accepted presentation).
- One artifact nuance observed while reviewing: a breadth annotation mismatches its regime-duration label
  (inflight data provenance, recorded in the full-graph audit `attr-satmaps-audit-fullgraph-20261004-001`, not
  an S-34 scope change).

## 5. External prerequisites (unchanged, explicit)

Bot token + private chat + explicit owner authorization (S-33/DEC-078); licensed operational source decision
(S-30/DEC-064). Neither is guessed; both are recorded.

## Evidence index

`tools/live_shortlist/integration_replay.py` · `tools/test_s34_integration.py` · `views/audit/s34/` (receipt,
report, document, ledger, outbox, 4 screenshots) · this packet.
