# Receipt — S-50 IPO manual age/type and supply evidence (2026-10-04)

Node: S-50 (G6 — IPO manual age/type and supply evidence). owner_gate: false.
Spec ref: consolidated spec §20; DEC-075; owner-supplied JSON S1–S5. Deps: S-48, S-36.
Attribution-ID: attr-satmaps-s50-ipo-age-supply-20261004-hermes04

Sessions: implementation (builder, Lab UI, tools) by the hermes04 session of this job; every acceptance check re-run end-to-end, the artifact re-inspected, and the record completed by the hermes05 session. The transcript below is the hermes05 rerun; no numbers in this receipt are copied unverified from the hermes04 run.

## Delivered

Builder:

- `build_theme_matrix.py` — `build_ipo_lifecycle_cohort` emits a per-row `ageSupply` block for every admitted cohort row (199/199 in the staged build): `classifier` (labels `ipo_radar_pattern + IPO_RADAR_RULES` / `ipo_radar_supply + IPO_RADAR_RULES`, versions `ipo-descriptive-v1.0` / `ipo-base-episode-v1.0`, plus a settings snapshot of the nine canonical `IPO_RADAR_RULES` keys — asserted equal to the live rules by test, so no copy drift), `age` (listing age from the admitted calendar), `depth` (base high/low/dates + depth %), `duration` (contraction run, tight run, episode age), `supply` (canonical `ipo_radar_supply` rung: inside count, range sequence, turnover medians over the declared pause/earlier spans, recent dated ranges). Measurements that cannot be made yet stay `None` with a reason — never a default or a zero-substitution. Helper `ipo_radar_supply` is real (line ~1559) and reused; the register's `home_helper` naming matches actual code.
- Observed facts bind to actual dated candles: depth high/low carry their dates; recent ranges carry date + range %; the cold review recomputes them from the shown candles.

Lab UI:

- `ui/js/lab.js` — "Age, type and supply evidence" card: heading + measured-count lines ("Listing age measured / Base depth measured / Supply rung readable: N of 199"), status-word legend, and a source-taxonomy concept list explaining J-Curve/IPO Flag, shallow/deep depth categories, bottom carving, age-dependent volume (NOL-BASEAGE-02), right-side completion, time compression, defended lows, overlap, tails/springs, mini coils, crow bar/hook/fast flag, distorted outer bars. Per-name "Age and supply evidence (this name)" review splits OBSERVED facts (measured from dated candles) from interpretation/discretion (NOT_EVALUATED). Counts follow the existing filters.
- `ui/css/lab.css` — `.lab-ipo-agesupply*` / `.lab-ipo-as-*` styles (one-column fallback under the narrow breakpoint).

Tools / evidence:

- `tools/test_s50_ipo_age_supply.py`, `tools/test_s50_ipo_age_supply.cjs`, `tools/s50_payload_extract.cjs`, `tools/s50_payload_diff.py`, `tools/s50_protection_check.py`, `tools/s50_protection_compare.py`, `tools/s50_cold_review.cjs`.

## Verification (transcript: `views/audit/s50/acceptance_stdout_hermes05.txt`)

1. `node --check ui/js/lab.js` — SYNTAX_OK.
2. `tools/test_s50_ipo_age_supply.py` — PASS: independent recomputation (depth formula, inside count, contraction chain, turnover medians by plain loops), the fresh/later boundary at 15/16 sessions, short-history refusal, no-zero-substitution case, calendar-gate case, classifier settings = live rules, exact key-set conservation, and a ban on type labels in the block.
3. `tools/test_s50_ipo_age_supply.cjs` — PASS: observed / refused / absent / deep cases, counts, filter reconciliation, no overflow at 1600/1280.
4. Cold review (`tools/s50_cold_review.cjs`) on the staged artifact — PASS: 199/199 rows structurally verified; listing age refused 199/199 with the exact reason; depth measured for 117; supply rung readable for 117; 57 full high/low/depth re-derivations from the shown candles; 351 dated ranges recomputed within tolerance; chips and filter assertions at 1600×1000 and 1280×800; 0 console errors. Screenshots viewed (4).
5. Conservation diff (`tools/s50_payload_diff.py`, baseline vs candidate payloads) — PASS: 199 `ageSupply` blocks added with exact key sets, never removed; projections byte-equal: fresh, lanes, audit, benchmark, lifecycleDefinition, identity (ex volatile), cohort-minus-ageSupply. Allowed diffs only: `candleBuffer` gzip container mtime (decompressed content byte-identical) and `ipoIdentity.ingestedAt` (volatile). Report: `views/audit/s50/payload_diff_report.json`.
6. Staged build: `views/staging/s50_age_supply_20261004_hermes04.html` (34,950 KB), sha256 `706e6e60f4070dd161d397969de70f745dd9b12521b8bd598ab578cd95586012`, `--no-history --no-persist`, session 2026-10-01, 2,934 stocks, exit 0 (log: `build_log_hermes04.txt`).
7. Protection (`s50_protection_check.py before|after` + `s50_protection_compare.py`): expected-change set = `build_theme_matrix.py`, `ui/js/lab.js`, `ui/css/lab.css` (+ `design/MODEL_WORK_LOG.jsonl`, `design/build_graph_spec_v1.json` allowed); 14 other protected files byte-identical (frozen bhavcopy `A59EF1A6…E336`, identity inputs, focus log, track records, `ui/js/app.js`); history store 367 files / 5,230,432,950 B unchanged. Verdict PASS. Report: `views/audit/s50/protection_compare.json`.
8. Vision LOOK on the four screenshots — card and detail render cleanly; counts agree with the payload (0/117/117 of 199); chips UNAVAILABLE / OBSERVED / NOT_EVALUATED present; no clipping, overlap, or missing glyphs. Two observations, neither a defect of this node: the "Source reason" row is a collapsed `<details>` (contains the plan reason when expanded), and the dated-candles strip under-fills its panel at 1280 (pre-existing descriptive-map renderer, unchanged by S-50 and out of this node's scope — recorded for visibility only).

## Interpretation / discretion boundaries honored

- The five broad types (J-Curve, IPO Flag, shallow, deep, bottom carving) and the depth-duration matrix stay **Not evaluated** as name assignments — only canonical radar states are admitted; measured depth/duration are shown without a type label.
- Advanced candle-reading concepts have no admitted detector and stay **Not evaluated** per name; no threshold or detector was invented.
- Source preferences (≈20–30% depth, S2-RULE-SETUP-03; ≈2–5 weeks duration, S2-RULE-SETUP-04) are explained as source statements, not applied as filters.
- Legacy plan-side bands in `ui/js/levels.js` are untouched and stay separate (read-only per node constraints).
- Live delayed layer remains DISABLED (DEC-064); no new data source is added by this node; all tests use labeled fixtures, never product data.

## Limitations

- Listing age refuses for all 199 rows in the real artifact: the admitted identity source does not certify exchange-session calendar continuity, so the age is not counted. The refusal carries the exact reason; the measured path is covered by fixtures and activates only when the source certifies continuity. No age is guessed from series length.
- 82/199 rows have no dated series in the loaded window → depth / duration / supply refuse with reasons (measured: 117).
- Turnover ratio requires both pause and earlier medians of the name's own history; young names without both show the refusal instead.
- Acceptance ran on this PC at desktop widths (1600/1280) only; PC/laptop scope.
- The classifier `settings` snapshot is frozen at build time; a rules change requires a rebuild (by design).

## Consumed by

S-51–S-53 (G6 continuation) reuse the cohort `ageSupply` block and the Lab evidence pattern; S-37 requires the S-48/S-50 source definition/exception register.

## External prerequisites

None. Frozen input present and hash-checked; no credentials or feeds required.
