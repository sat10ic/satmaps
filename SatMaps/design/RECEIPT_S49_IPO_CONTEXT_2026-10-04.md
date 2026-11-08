# Receipt — S-49 IPO manual context and data-sufficiency checklist (2026-10-04)

Node: S-49 (G6 — IPO manual context and data-sufficiency checklist). owner_gate: false.
Spec ref: consolidated spec §20; DEC-075; owner-supplied JSON S1–S5. Deps: S-48, S-36.
Attribution-ID: attr-satmaps-s49-ipo-context-20261004-hermes03

## Delivered

Builder:

- `build_theme_matrix.py` — `build_ipo_lifecycle_cohort` now emits a per-row `context` block for every admitted cohort row (199/199 in the staged build): `issuePrice`, `listingDayClose`, `listingResponsePct` (one first-close premium formula, shared with the fresh strip), `priceHistoryBars/First/Last`, `priceHistoryFirstClose/LastClose`. A missing or non-positive value stays `None` — never a default, never 0-by-substitution.

Lab UI:

- `ui/js/lab.js` — "Context and data sufficiency" card: filter-following counts with every name kept in the denominator; status-word legend carrying all six manual tokens (including `EXCEPTION_APPLIES` / `ADVANCED_DISCRETION_REQUIRED` as named-but-never-applied notes); manual reference notes preserving PSP / LATENTVIEW / APOLLO / AWL / issue-size-OFS cases; an "Issue price data" (known/unavailable) filter wired into the same conjunction as the other filters; per-name 12-item checklist in the detail panel — each item states value, source, as-of date and status; missing facts stay UNKNOWN; no recommendation scores. Fix: the episode line uses the payload's real field `listingAgeSessionsAtFormation` (a typo from the interrupted run would have shown "age unknown" for episode rows).
- `ui/css/lab.css` — S-49 checklist styles (full-width review block inside the detail grid; status chips keyed to status tokens).

Tools / evidence:

- `tools/test_s49_ipo_context.py`, `tools/test_s49_ipo_context.cjs` (DOM fixtures), `tools/s49_payload_extract.cjs`, `tools/s49_payload_diff.py` (with `candleBuffer` canonicalization), `tools/s49_protection_check.py`, `tools/s49_protection_compare.py`, `tools/s49_cold_review.cjs`.

## Verification (transcript: `views/audit/s49/acceptance_stdout_hermes03.txt`, 2026-10-04T02:19Z)

1. `node --check ui/js/lab.js` — SYNTAX_OK.
2. `tools/test_s49_ipo_context.py` — PASS (supplied / missing / stale / discount / undated / zero-price fixtures; all pre-existing keys conserved).
3. `tools/test_ipo_lifecycle.py` — 4/4 PASS.
4. `tools/test_s49_ipo_context.cjs` — PASS: 12-item checklist order; supplied (SATISFIED set), discount, missing, absent-history (NOT_SATISFIED) cases; exact evidence strings; filter reconciliation; no overflow at 1600/1280.
5. Conservation diff (`tools/s49_payload_diff.py`, baseline vs candidate) — PASS: 199 context blocks added, exact key set, never removed; projections byte-equal: fresh, lanes, audit, benchmark, lifecycleDefinition, identity(ex-volatile), cohort-minus-context. Allowed diffs only: `candleBuffer` gzip container mtime (decompressed content byte-identical, sha256 `b3414168dead79d2458fbcbe…`, 6,552,700 B) and `ipoIdentity.ingestedAt` (volatile).
6. Cold review (`tools/s49_cold_review.cjs`) on the staged artifact at 1600×1000 and 1280×800 — PASS: issue price known 199/199, response 198/199, history 117/199; chips + filter asserted on real rows; 0 console errors; screenshots viewed (context card + detail checklist; last label wraps with the closing parenthesis — no clipping).
7. Staged build: `views/staging/s49_context_checklist_20261004_hermes03.html` — 35,535,755 B, sha256 `4D99DCB509ACA8670732CEC1CF6EFB067AC35C5B341C2CA3809971405A198479`, `--no-history --no-persist`, session 2026-10-01, 2,934 stocks, exit 0 (log: `build_log_hermes03.txt`; 02:08:22Z → 02:15:40Z).
8. Protection (`s49_protection_check.py before|after` + `s49_protection_compare.py`): expected-change set = `build_theme_matrix.py`, `ui/js/lab.js`, `ui/css/lab.css`, `design/MODEL_WORK_LOG.jsonl`, `design/build_graph_spec_v1.json`; every other protected file byte-identical (frozen bhavcopy `A59EF1A6…E336`, identity register, track records, focus log, `ui/js/app.js`); history store 367 files / 5,230,432,950 B unchanged. Report: `views/audit/s49/protection_compare.json`.

## Interpretation / discretion boundaries honored

- Missing facts stay UNKNOWN (manual rule NOL-STEP-01); no favorable default; exceptions named, never applied to a name; advanced-discretion value never auto-applied.
- "Demand evidence before/at/after listing" shows the two observations and does not judge them (status PARTIAL only when dated after-listing history exists).
- Live delayed layer remains DISABLED (DEC-064); this node adds no live data.
- Only facts from the admitted identity record + dated bhavcopy sessions are used; nothing invented — subscription, float/ownership, issue size/OFS, market/theme, result dates and listing-type separation are explicitly Not admitted in every checklist.

## Limitations

- Response computed for 198/199 rows: one row has one side of the price pair missing — stays UNKNOWN; not substituted.
- Seven items (subscription, result dates, market, theme/catalyst, float/ownership, issue size/OFS, listing type) remain UNKNOWN for every name until their sources are admitted — honest gaps by design.
- 82/199 rows have no dated series loaded; their history item shows UNKNOWN; no interpolation.
- Acceptance ran on this PC at desktop widths (1600/1280) only; no separate laptop matrix.
- The `candleBuffer` allowance is content-verified (decompress-and-compare); any future content change fails closed as unexpected.

## Consumed by

S-50–S-53 (G6 continuation) reuse the same cohort module and the new `context` fields.

## External prerequisites

None. Frozen input present and hash-checked; no credentials or feeds required.
