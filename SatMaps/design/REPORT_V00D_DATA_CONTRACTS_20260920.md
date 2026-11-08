# V00D execution report — versioned source, security and screen data contracts (2026-09-20)

Attribution-ID: attr-satmaps-v00d-data-contracts-20260920-098

V00D ("Version source, security and screen data contracts") — executor-side complete; the
harness carries the validation, and per the loop policy the node can be marked once reviewed.

## Clause → evidence (V00D acceptance, 6 clauses)

| Clause | Evidence |
|---|---|
| 1 versioned schemas (fields, units, enums, availability time, session, generation, source as-of, coverage, missing/stale reason, compatibility fixtures) | `design/data/payload_schema.json` v1.0.0 (`satmaps.screen-payload`): 36 unit fields + 14 territory fields + 21 top blocks, each with type, unit, enum/item_enum, description, null-allowed; the payload itself carries `schema_id`/`schema_version`. Checks: `v00d.schema_version_matches_payload`, `v00d.schema_covers_every_payload_field` (zero undeclared), `v00d.field_types_conform` (zero violations across all 32 units). Compatibility fixtures = the eight named fixture states (fixture checks) which must keep rendering under the schema. |
| 2 historical manifest (membership, symbol changes, delistings, halts, taxonomy, source versions, omitted denominators) | `design/data/historical_manifest.json` v1.0.0, emitted by the builder from real values: stored 3077 = cohort 32 + omitted 3045, membership basis, 32-member membership list matching the payload, and every named dimension recorded — those the single-session source cannot supply (symbol changes, delistings) are recorded `not_in_source` with the owning node (V00D/V05), never fabricated. Check: `v00d.historical_manifest_records_denominators_and_dimensions` |
| 3 security metadata (exchange/segment, lot/tick, surveillance, settlement; unknown safety data ineligible) | schema `security` block declares all four; exchange/segment, lot/tick and settlement are `not_in_source` (V00D/V26); the ineligible path is exercised by the unsafe-candidate fixture. Check: `v00d.security_metadata_declared_in_schema` |
| 4 immutable past reproduction; null-with-reason never fabricated | standing checks `bias.past_decisions_stable_under_future`, `v00e.reveal_attaches_without_rewriting_the_decision`, `fixture.*` (null renders — with reasons), `null_semantics` in payload + schema |
| 5 offline package retains lenses/T2/charts/replay with pinned runtimes | standing checks `load.*` (offline, vendored, pinned), all five routes + replay asserted every run |
| 6 Live Monitor source contracts versioned/approved/attributable; absent feed UNAVAILABLE | `v00e.live_watch_*` checks; schema `live_monitor` block; V95 parking |

## Also in this slice

- `anim.native_tween_within_frame_budget` warm-up implemented (V00A acceptance 8 "warmed-up
  repeated samples"): one throwaway tween before the measured pass.
- `.map-wrap` pin gradients re-implemented as tiny composited corner dots — the full-area
  radial gradients had doubled tween p95 (bisected; see CSS note).

## Verification

`node tools/verify_rts_game.cjs` → exit 0; **checks: 151, failed: 0**. States 8/8, page
errors 0. `rts_data.js` SHA changed to include `schema_id`/`schema_version` (additive, from
the builder).

## Limitations

- The schema validates structure/type/coverage and the provenance classes; it cannot prove
  the VALUES are correct (that is the store's provenance + the V05 point-in-time work).
- Dimensions recorded `not_in_source` (symbol changes, delistings, lot/tick, settlement,
  exchange/segment) remain so until their owning nodes wire sources (V00D/V05/V26).
