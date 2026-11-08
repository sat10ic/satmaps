# REPORT — V21 earnings dual-tag observation (old vs proposed tags)

Attribution-ID: attr-satmaps-v21-20260920-183
Date: 2026-09-20 · Wave: V21-DUAL-TAG · Status: DONE — observation only
Graph node: V21 "Run earnings dual-tag observation before any flip" (design/BUILD_GRAPH_V2.md;
legacy G34 absorbed; EXTERNAL_AUDIT_VNEXT_2026-09-19.md item 10; resume report item 3; handoff item 8)

Frozen experiment id: **EXP-EARNINGS-DUALTAG-V1** (ledger seq 18, hash e13cf08e083c400f)
Artifact: `design/data/v21_dual_tag_observation.json` (577,545 B, sha256
`ca6b9c5e0cca72e10c8dc0809291f396d11f528a7d54060561de5e48c01db852`; two runs byte-identical)
Tool: `tools/v21_dual_tag_observation.py` (deterministic; `--check` asserts the invariants)

## Decision

**INSUFFICIENT-SOURCE — the flip PARKS.** No point-in-time earnings/fundamental source maps
(symbol, session) → EPS/sales YoY with publication timestamps ≤ session: 6 candidate stores checked,
**0 pass**. A flip would require APPROVED evidence under V07 plus a rollback artifact; neither exists,
so the current (v1 signature) acceptance path remains and unrelated release work is not blocked.

## What the observation established

- **OLD tag** = the v1 earnings/EP acceptance path (price+volume signature, no earnings calendar):
  `DAY1_EP` / `DELAYED_EP` in the frozen v1 per-session snapshots (`history/snapshots/*.parquet`),
  cross-checked against the v1 replay setups (`design/prototype/rts_data.js`) and the v1 payload's
  structured `epCatalyst` field (`market_map_2026-09-18.html`).
- **PROPOSED tag** = the newer earnings sources: EP feed `filing_day`
  (`design/data/ep_earnings.jsonl`, window 2026-07-01..2026-09-21), `earnings_events.parquet`
  PIT `filed_session`, and the unidesk event-store per-session `episodic_pivot` detector state.
- **Eligibility (measured, not assumed):** window 2026-07-01..2026-09-18 = 55 canonical sessions;
  eligible = both sides computable from PIT-safe records = **54** (2026-09-16 has no research-events
  partition); matured-eligible (10-session forward window complete in the canonical store) = **45**;
  selected = **exactly 20 = 2026-08-05..2026-09-03** (last 20 matured-eligible). The 9 recent eligible
  sessions (2026-09-04..2026-09-18) are recorded as dropped-immature with their k/10 forward sessions.
- **Replay cross-check:** over the 3 selected sessions covered by the v1 replay (09-01..09-03),
  replay vs snapshot old tags agree 96/96 (agree_both 32 + agree_neither 64, replay_only 0,
  snapshot_only 0).
- **Payload structured field (2026-09-18):** 71/2575 rows non-null epCatalyst — DELAYED_RESULTS 36,
  UNVERIFIED 35 ("Non-earnings volume/momentum surge"): ~49% of the old path's payload catalysts at that
  session are non-earnings surges, an old-path labelling defect worth citing before any flip.

## Per-session totals and matured 10-session forward outcomes (entry=close, exit=+10 close)

| session | old | proposed | both | old_only | proposed_only | old_all med% | proposed_all med% |
|---|---|---|---|---|---|---|---|
| 2026-08-05 | 445 | 150 | 31 | 414 | 119 | -0.65 | -2.45 |
| 2026-08-07 | 368 | 260 | 39 | 329 | 221 | -0.79 | -1.45 |
| 2026-08-10 | 426 | 255 | 50 | 376 | 205 | -0.61 | -1.90 |
| 2026-08-11 | 346 | 264 | 37 | 309 | 227 | +0.19 | -1.84 |
| 2026-08-12 | 352 | 301 | 41 | 311 | 260 | +0.03 | -1.04 |
| 2026-08-14 | 328 | 552 | 62 | 266 | 490 | -0.56 | -1.11 |
| 2026-08-17 | 399 | 348 | 47 | 352 | 301 | -0.18 | -1.18 |
| 2026-08-18 | 337 | 185 | 32 | 305 | 153 | -0.07 | -2.03 |
| 2026-08-19 | 269 | 150 | 13 | 256 | 137 | -0.24 | -0.88 |
| 2026-08-20 | 424 | 162 | 21 | 403 | 141 | -1.16 | -1.01 |
| 2026-08-21 | 380 | 179 | 21 | 359 | 158 | -0.15 | -0.80 |
| 2026-08-24 | 361 | 262 | 39 | 322 | 223 | -1.19 | -1.22 |
| 2026-08-25 | 269 | 180 | 15 | 254 | 165 | -1.40 | -0.95 |
| 2026-08-26 | 372 | 233 | 33 | 339 | 200 | -1.19 | -1.98 |
| 2026-08-27 | 232 | 260 | 17 | 215 | 243 | +0.33 | -1.39 |
| 2026-08-28 | 364 | 270 | 42 | 322 | 228 | -1.99 | -2.00 |
| 2026-08-31 | 277 | 310 | 31 | 246 | 279 | -4.26 | -4.12 |
| 2026-09-01 | 207 | 314 | 26 | 181 | 288 | -2.67 | -3.84 |
| 2026-09-02 | 216 | 342 | 37 | 179 | 305 | -1.62 | -1.79 |
| 2026-09-03 | 352 | 359 | 57 | 295 | 302 | -2.10 | -2.07 |

Pooled over the 20 sessions (session×symbol events): old_tag 6,724 (both 691 / old_only 6,033),
proposed_tag 5,336 (proposed_only 4,645). Matured outcomes: old_all n=6,709 median −0.86% win 43.78%;
proposed_all n=5,258 median −1.71% win 37.98%; old_only n=6,018 median −0.83% win 43.90%;
proposed_only n=4,567 median −1.75% win 37.27%; both n=691 median −1.37% win 42.69%.
(Descriptive only — the proposed side cannot be promoted on these numbers.)

## INSUFFICIENT-SOURCE proof (exact coverage numbers)

| candidate store | rows / coverage | why it cannot be the PIT fundamental source |
|---|---|---|
| `design/data/ep_earnings.jsonl` | 1,985 rows, eps_yoy nonzero 1,824, revenue_yoy 1,915 | single 2026-09-14T17:51:09+05:30 capture of a third-party display dump; estimate/surprise fields empty on every row; values carry no publication timestamp (filing_day only, event_ts absent on the 9 upcoming rows) |
| `data/reference/earnings_events/earnings_events.parquet` | 16,552 rows | filing metadata only (kind/period/subject/url), zero EPS/sales columns; asof_first_seen is one instant 2026-09-17T02:43:03Z → store-seen PIT availability = **0 rows** for every selected session (content-PIT filed_session ≤ s exists: 5,360 rows) |
| `data/reference/announcements/date=*` | results rows in window, first_seen_at PIT marker | subject/url only, no EPS/sales values; first_seen_at ≤ session = **0** across the 20 sessions |
| `data/market/research/events/date=*` | 55,540 symbol-rows over 55 sessions | price-derived detector snapshots; episodic_pivot VALID fired 91/55,540 rows across 42/55 sessions (INVALID 49,551 / INSUFFICIENT_DATA 5,898) — not fundamentals |
| `design/data/screener_fundamentals.json` | 2026-09-14 snapshot | one desk snapshot of market-cap/quality fields, no per-session publication timestamps |
| `data/reference/chartsmaze_evidence/dataset=*` | scanner fact datasets | no (symbol, session) EPS/sales YoY mapping with publication timestamps |

## Boundaries

- Observation only: nothing flipped, no product behavior changed, no test weakened, no desk file
  touched (V26 owns those). The graph node is marked by the parent, not here.
- Ledger: `EXP-EARNINGS-DUALTAG-V1` appended via the existing tool's own chain mechanics (idempotent
  `--append-ledger`); `verify` chain OK, `validate` problems [], approved list unchanged (empty).
- Work log: one line, attr-satmaps-v21-20260920-183.
- Limitation: the OLD tag set is the frozen v1 snapshot output (not a re-run of the v1 builder); the
  EP feed's filing_day is the feed's own attribution and its values are not PIT.
