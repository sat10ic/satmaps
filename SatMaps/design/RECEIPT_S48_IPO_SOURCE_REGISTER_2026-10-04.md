# Receipt — S-48 IPO manual source register and coverage (2026-10-04)

Node: S-48 (G6 — IPO manual source register and coverage). owner_gate: false.
Spec ref: consolidated spec §20; DEC-075; owner-supplied JSON S1–S5.

## Delivered

- `tools/ipo_manual_enum.py` — freezes the owner JSON (sha256 checked, hard fail on mismatch) and enumerates **253 semantic units** deterministically (stable uids, per-unit provenance: pages for S1/S2/S5, lines for S3 concepts, anchors for S4, source labels throughout).
- `tools/ipo_manual_coverage.py` — maps every unit to `{home_helper, home_screen, owning_node, status}` with keyword rules + kind defaults; preserves conflict resolutions verbatim; carries flags for eight-week distinction, advanced-technique markers, phonetic names, definition gaps.
- `design/data/ipo_manual_units.json` — the enumeration artifact (sha256 `AA7ECA92B72C3F69298B42288159D7935129A4E29B541170F9A8254A1B54CE17`).
- `design/data/ipo_manual_coverage_manifest.json` — the coverage manifest (sha256 `D5B7B54EBAE2A94B334456548497B10DD8C0F558E7235F3EB777DA31056FB5F3`).
- `tools/test_ipo_manual_coverage.py` — **11/11 PASS** on first run.
- `design/S48_IPO_MANUAL_COVERAGE_TABLE_2026-10-04.md` — human coverage table + extraction limits.

## Verification (test output summary)

1. owner source sha256 frozen ✓
2. independent count (own walk of the owner JSON) == manifest count ✓
3. completeness: no orphan/duplicate units (253 == 253, set equality) ✓
4. enumeration deterministic + on-disk artifact current ✓
5. schema: every `owning_node` is a REAL node id in `design/build_graph_spec_v1.json`; enums valid ✓
6. provenance retained per layer ✓
7. fixture: premium-listing conflict preserved verbatim (resolution + positions) ✓
8. fixture: eight-week hold vs S-43 pivot distinction flagged (cites DEC provenance) ✓
9. fixture: `ADVANCED_DISCRETION_REQUIRED` → definition_needed ✓
10. no silent change: verbatim samples (S2 rule, S3 claims, S1 case facts, conflict topic) ✓
11. counts partition ✓

## DEC-072/DEC-073 reconciliation

No silent change: the manifest preserves the source's own resolution texts and marks the eight-week distinction (S-52 source hold vs S-43 hypothesis which DEC-072/073 keep as Definition needed/Not tested). No sibling ranking/plan/engine value was read or modified.

## Guardrails honored

- No duplicate extraction corpus: the owner JSON is enumerated/mapped, never paraphrased wholesale.
- Unknown stays explicit: 1 definition_needed, 15 flagged units, source extraction limits surfaced — nothing auto-resolved.
- Fixtures: none fabricated; only the owner's own content + declaration-style fixtures inside the test.

## Consumed by

S-49 (context/sufficiency), S-50 (age/type/supply), S-51 (entry/multi-TF), S-52 (management/exits), S-53 (casebook/atlas/review), S-37 (research register) — per the manifest's `owning_node` assignments.

## External prerequisites

None. (No credentials or feeds required; owner JSON present and hash-verified.)
