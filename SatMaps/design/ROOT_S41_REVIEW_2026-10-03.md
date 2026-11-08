# S41 independent source and desktop acceptance review

Attribution-ID: attr-satmaps-root-s41-source-review-20261003-001

Status: REQUEST CHANGES at source checkpoint; product build not yet cleared. Sole Luna remains writer. No canonical promotion or graph DONE.

## Before-state and review

Reviewed executor receipt `views/staging/evidence/s41_source_packet_20261003_001/receipt.md`, actual `ui/js/theme_analytics.js`, caller `paintThemeAnalytics` in `ui/js/app.js`, builder `build_theme_position_map`/payload/script wiring, CSS and both dedicated fixture files. Existing analytics and position fixtures independently rerun and pass, but omit the defects below. Source helper is isolated; DOM content is built through textContent; no new dependency or remote feed is introduced. Four-window comparison uses existing payload returns and loaded-symbol benchmark, not a new ranking formula. Map positions reuse frozen S36 measures. Full product DOM/layout and payload conservation remain unverified.

1. REQUIRED — numeric coercion. Actual-source probe uses a row `{s:'BAD',c:' ',c5:false,c21:[],c63:2}` and position `{daily:{distanceAtr:''},weekly:{distanceAtr:true},state:'near_daily_within_weekly'}`. `finite()` accepts these through Number coercion: daily0, weekly1, returns0/0/0/2 and evaluated1/unavailable0. Invalid/missing observations must not become zero. Require a strict documented numeric admission contract and regression-first cases for whitespace, booleans, arrays, nonfinite values; preserve genuine numeric0. Unsupported state strings must not become evaluated categories.
2. REQUIRED — cohort contract. `paintThemeAnalytics` matches only selected group field, despite its mapped non-ETF comment; builder explicitly excludes `row.etf` and sub==UNMAPPED. Make drawer and builder agree for admitted members and denominators, including injected ETF/unmapped fixtures, without changing legacy grouping/rank code.
3. REQUIRED — platform scope. New S41 CSS adds max-width700 phone-only tuning. Remove only this new mobile addition; preserve shared desktop overflow and keyboard behavior.

Sent all three findings together to existing Luna; no parallel writer or build. Repair must return stable regression results/hash/preflight before root clearance.

## Remaining acceptance

Source fixes/regressions; one explicitly cleared frozen no-history/no-persist staging build; independently decoded cohort and four-window median/difference/count checks; unchanged ranking/plan/persistent inputs; cold desktop/laptop theme/sector/industry, filter/sort/member-click/keyboard/unknown paths; actual screenshot review. Retain before/fix/after records. No accepted release or validated edge from source-fixture success.

## Repaired source and first cold candidate — REQUEST CHANGES

Attribution-ID: attr-satmaps-root-s41-cold-review-20261003-001

Root independently reran numeric/cohort JS and Python position fixtures. Strict numeric admission, genuine zero and unsupported-state refusal pass. A second cohort defect was caught: Python's actual UNMAPPED constant is `(unmapped)`, not the first repair's `UNMAPPED` literal. Luna reproduced that exact sentinel failure and fixed it; the before/fix/after addendum is retained in `views/staging/evidence/s41_numeric_cohort_fix_20261003_001/receipt.md`. Phone-only CSS removed; shared desktop overflow retained.

Root cleared one source-frozen no-history/no-persist staging build. Candidate `views/staging/s41_theme_cohort_20261003_luna01.html`, SHA256 `5699F806D608AA7A82CEEA289ABAB2272823B9955F8428E6FABD72F0646DA7BE`, session 2026-10-01. Root's runtime selection was wrong: bundled Python lacks pyarrow/yaml used by this project. Existing Python314 independently reports pandas/pyarrow/yaml available. No dependency installation was made. This is a failed acceptance candidate, not a release.

Independent isolated Chromium review used `tools/root_s41_cold_review.cjs`. Chrome DevTools connector was unavailable, so installed Playwright was used without the personal Chrome profile. The probe's initial button-role and SVG-group-center targeting errors were corrected to actual `menuitem` Matrix and keyboard Enter on its ranked group. They are harness corrections, not application repairs.

Measured payload: 2,553 mapped non-ETF members, 2,346 evaluated and 207 unavailable; sum conserves the cohort. Both 1600×1000 and 1280×1000 cold desktop reviews passed the selected sub-industry Dyes And Pigments (11 members), industry Oil (17), sector Energy (44), each available state filter's map/table counts, independently recomputed four-window group medians, 5D descending sort, member Enter/back exact title and Escape. No page errors or global horizontal overflow. Actual `output/playwright/s41-sub_industry-1600.png` and `s41-sector-1280.png` were viewed by root. Screenshots for all six grain/viewport cases are preserved.

Acceptance failures, consolidated to sole Luna:

1. VARDHACRLC has daily0.211 and weekly0 after rounding, but state `below_weekly_average`. S41 publishes rounded `distanceAtr`, although the shared position producer supplies `distanceAtrExact`. Preserve exact coordinates and full source lineage; test all state thresholds without changing the frozen rule.
2. Keyboard sort replaces its own focused button. All six cases lose the active sort label (`null`), although sorting results are correct. Restore equivalent control focus and retain scroll.
3. Return-comparison grid exceeds the narrow drawer; screenshot shows bars clipped at the right viewport edge. Fix shared desktop grid wrapping/minimum widths; keep intentional member-table horizontal scrolling.
4. Legacy payload conservation fails for rows, themes and outcomes. Ranks, journal and callScore match. Raw decoded rows lose base/lifecycle/plan supplements under the incomplete runtime: 3PLAND planPivot32.51 becomes null, for example. Current/previous raw-row hashes `6c8546f79aa2a611b947bbf7c274c3b58a4cdf66dc84675818228331c7dcb4f7` / `31ecfaa70187ed9febff4ae93dbc718d17d897d486be370d3cf96d5113ca8e59`. Require the verified project runtime and renewed payload conservation; do not accept dependency loss as a presentation change.

Luna now owns these bounded source repairs only. No additional build cleared yet; original candidate, source receipts and failures remain. Full raw-source daily/weekly numerical oracle, pointer point activation, renewed screenshots, legacy/persistent conservation and S41 DONE remain pending. The fixture/build/cold checkpoints are progress, not final integration.

### Raw-source oracle and renewed-build baseline

Attribution-ID: attr-satmaps-root-s41-raw-oracle-20261003-001

`tools/root_s41_position_oracle.py` reuses only the canonical 253-session CSV reader; it independently derives EMA21 by a difference recurrence, True Range/Wilder14, completed Monday–Sunday aggregation, SMA10 and the state partition. First candidate result: 2,543 finite daily coordinates, 2,346 finite weekly coordinates, 217 unavailable individual measures and 2,553 states checked. All 4,889 finite coordinates fail exact conservation because the published coordinates were rounded; state and unavailable-measure checks agree. For 20MICRONS, independently derived daily −0.5456695687985779 versus published −0.546, weekly0.609196823385934 versus published0.609. This is expected evidence of the defect, not accepted numerical validation. Later benchmark coverage/median assertions were added and remain unrun pending a stable repaired candidate.

Read-only full history baseline before any second build: 367 files; SHA256 `A22017B4DA234BA3B9E66CDC7B83B8854EB7ADEA21B6FCA5E9C4879CA0919062`. Algorithm: sort full paths; join each root-relative path (forward slashes), length and uppercase file-SHA256 using colons; join entries with LF; SHA256 of UTF-8 bytes. This digest uses a newly explicit algorithm and is not claimed equal to a differently encoded older digest. No file was changed by this check.

The cold probe now has bounded locator timeouts, narrowly transfers only required row fields, retains artifact-specific screenshot filenames, independently checks coverage and benchmark differences, and fails acceptance on coordinate/state mismatch, legacy payload changes, sort-focus loss or return-grid overflow. Pointer/Space point-back checks were added for the repaired candidate. Those expanded checks still require a fresh actual run; they do not retroactively validate this failed candidate.

## Repaired luna02 — S41 acceptance PASS

Attribution-ID: attr-satmaps-root-s41-acceptance-20261003-001

Candidate `views/staging/s41_theme_cohort_20261003_luna02.html`, SHA256 `6BCDEFF7666E587EEBDEBC56C42EDD8DE32241EFDF6EEFF7E7A5165E0E9F71E2`, was built with the complete installed Python314 runtime. Session remains 2026-10-01, not live. Failed luna01 and all before-state receipts/images remain preserved.

Independent `tools/root_s41_position_oracle.py` completed with zero errors: 2,543 finite daily and 2,346 finite weekly coordinates, 217 unavailable individual measures and all 2,553 member states. Exact source recurrences, completed weekly aggregation and state thresholds agree. Loaded-symbol benchmark medians/coverage also agree: 1D −1.23%/3,089; 5D −2.86%/3,056; 21D −4.755%/2,994; 63D −4.895%/2,750. The member partition is 2,346 evaluated plus 207 unavailable = 2,553. No missing measure is converted to zero.

Independent isolated Chromium `tools/root_s41_cold_review.cjs` completed with `acceptanceFailures:[]`: sub-industry Dyes And Pigments (11), industry Oil (17), sector Energy (44), each at 1600×1000 and 1280×1000. State filters conserve map/table counts; exact SVG coordinates, medians, coverage and benchmark differences agree; 5D sort is correct and preserves keyboard focus. Member Enter/back, point pointer/Space/back and Escape preserve selected identity. No page errors, global horizontal overflow or return-grid overflow. Root directly viewed repaired map/returns at1600 and returns/full sector pane at1280. Returns fit the drawer; the wide member table intentionally scrolls horizontally. Artifact-specific screenshots under `output/playwright/s41_theme_cohort_20261003_luna02-*` are preserved.

Legacy raw rows, themes, themeRanks, journal, callScore and outcomes match the preserved S36 candidate field-for-field. Protected inputs match preflight. All 367 history files retain digest `A22017B4DA234BA3B9E66CDC7B83B8854EB7ADEA21B6FCA5E9C4879CA0919062` under the explicit algorithm above. Dedicated JS/Python fixtures pass. Root independently checked source hashes against the final build receipt.

Scope: S41 descriptive selected-cohort feature accepted, not S36 acceptance or stable owner-release promotion. Existing Matrix rank dots can overlap; the visible per-theme label controls provide tested pointer navigation. Carry that existing visual limitation into S45/S28, not an assertion that every rank dot is separately clickable. Stale/provisional IPO identity and source collision warnings remain; no current-data, trading edge, adjustment/calendar certification or overall closure claim. Later-surface wording and final integration remain required.
