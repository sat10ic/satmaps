# S-30 Receipt — Source suitability + isolated delayed-shortlist adapter (2026-10-02)

**Attribution-ID:** `attr-satmaps-s30-delayed-shortlist-20261002-001`

**Node:** S-30 (round 20, continuation from `HANDOFF_CONTINUE_V1_2026-10-02_CHECKPOINT.md`).
**Authority:** `design/DELAYED_SHORTLIST_MONITOR_SPEC_2026-10-02.md`; PC/laptop only (DEC-044).

## Decision
**DEC-064** (in `design/AUTONOMOUS_DECISIONS_2026-09-29.md`): NSE MCP is **research/replay only**
(informational/noncommercial; no candles/order-book; 1–3 min advertised delay; fresh cache ≠ fresh
observation). **Operational alert delivery ships DISABLED (`enabled=false`)** until an explicitly
licensed provider is admitted. Candidate licensed transport recorded (existing FYERS bridge
`live_server.py`), **not assumed available** — owner questions logged in DEC-064.

## Delivered (isolated package, no EOD-build wiring by design)
- `tools/live_shortlist/README.md` — contract `satmaps.live_shortlist.v1` + binding rules
- `tools/live_shortlist/config.json` — `enabled=false` default; monitored cap 20; poll floor 60 s
- `tools/live_shortlist/adapter.py` — normalization (nulls never guessed; tz required), freeze (missing
  levels ⇒ `inspect_only`, never fabricated), monitored selection (pins/positions never truncated,
  truncation reported), backoff (≥60 s floor, 900 s cap), suitability verdict, provenance redaction
- `tools/live_shortlist/test_adapter.py` + `fixtures/*` — 13 checks incl. the no-coupling isolation test
- `views/audit/s30/source_recon.md` — recon: existing transport to reuse, no MCP client in-repo,
  canonical universe = newest `history/snapshots/*.parquet`, in-product shortlist precedent

## Verification (real output)
```
py -3.14 tools/live_shortlist/test_adapter.py
... 13/13 PASS   (TEST_EXIT=0)
```
Checks: disabled-by-default · suitability verdict · normalize full/sparse (nulls kept) · tz never guessed ·
units never guessed · series EQ/BE/BZ only · universe identity validation · freeze inspect-only · pins
never truncated · backoff floor · provenance redaction · isolation (no coupling into `ui/` or build path).

Redaction check: no tokens/credentialed URLs in any artifact above; provider access stays behind the
local-bridge pattern (precedent `live_server.py`, bind 127.0.0.1).

## Not done / deferred (honest limitations)
- **No operational live source** — by decision (DEC-064), not by omission. S-31/S-32 proceed with
  replay/observation tooling; S-33 real send stays BLOCKED(external) until credentials + owner
  authorization; S-39 UI stays disabled until provider admission.
- Contract field names are v1 and provisional; reconcile with the real artifact payload names in S-31/S-32.
- **Measured baseline note (not S-30):** `tools/test_track_record.py` = 182/193 — 11 artifact/embedding
  checks pinned to the pre-nightly state (snapshot census 135 → now 136 with `2026-10-01.parquet`;
  canonical `track_record.json` regenerated 2026-10-02). Track-record/nightly lane scope.
