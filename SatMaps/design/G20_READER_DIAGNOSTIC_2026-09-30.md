# G20 theme persistence: internal reader/schema diagnostic

Attribution-ID: attr-satmaps-root-g20-reader-diagnostic-20260930-001

## Outcome

Confirmed internal reader/schema mismatch, not an external-data wait. No engine or payload calculation changed by this diagnostic. Route implementation to original graph S-15 after priority visuals.

## Independent evidence

- `build_theme_matrix.py` G20 reader (~8434) requests `pd.read_parquet(tf, columns=["name", "rankRs63"])`.
- `save_snapshots()` (~9140) writes `industry=t["name"]`, `grain="sub_industry"`, and `rank_rs63=t.get("rankRs63",1)`. Schema has neither requested column.
- Root read all latest twelve parquet schemas under `history/themes/`: every schema has `industry` and `rank_rs63`, not `name` or `rankRs63`. Directory contains 135 parquet files, independently counted by Python and PowerShell.
- Root PyArrow read of `history/themes/2026-09-29.parquet`: 185 rows, only `sub_industry` grain. Independent Pandas projection of actual columns returns shape (185,2).
- Re-running the exact reader projection against that file fails: `pyarrow.lib.ArrowInvalid: No match for FieldRef.Name(name)`. This reproduces the build warning outside the builder.

## Do not fix with only a column rename

1. Resolve identity/grain end-to-end. Reader's quartile denominator uses `len(ind_themes)`, while inspected snapshot stores sub-industry ranks. Final row assignment uses `theme_persist.get(r.get("ind"))`. These are distinct grouping names unless a verified mapping proves otherwise; do not silently join sub-industry ranks to industry identifiers.
2. Scope history to the effective build session before taking the trailing window. Current reader sorts all files and takes the last twelve without an explicit point-in-time cutoff. Older historical rebuilds must not see later files.
3. Define the ranked universe per session/grain, handling membership change, unavailable ranks, schema versions and coverage explicitly. Writer's rank default 1 is a missing-data risk to investigate, not proof of strongest rank.
4. Assert trailing sessions are truly consecutive within the chosen session calendar; an observed-file count must not silently become consecutive market sessions across gaps.
5. Add synthetic/real-schema regression cases: reader mismatch, equal names across grains, future file exclusion, rank missing/non-finite, changing universe, calendar gaps, insufficient observations. Recompute one real persistence sequence independently before publishing it.
6. Preserve old failure receipt and all snapshot files. Do not rewrite historical stores during diagnosis. If the chosen grain's data is genuinely absent, publish a named unavailable state and exact data gap, not a fabricated persistence score.

## Limits

Schema mismatch is confirmed. Correct desired grouping and historical rank semantics remain unadjudicated; no backtest, persistence output or edge validation is claimed. One initial Pandas shell command had a literal-backslash syntax error; rerun above succeeded and exact bad projection reproduced the actual reader failure. Visual build continues with the same executor; no duplicate build or graph status mutation.

## Followup: internally contiguous ranks do not certify the universe

Attribution-ID: attr-satmaps-root-s15-universe-preflight-20261001-001

Root independently inspected the trailing12 theme parquet files available through2026-09-30. Nine snapshots on2026-09-10/11/15/16/17/18/21/22/23 each contain186 sub-industry rows,2026-09-29 has185, but2026-09-24 has only5 and2026-09-25 only1. All twelve have unique contiguous ranks1..N. Thus that predicate alone incorrectly accepts the two near-empty universes. Preserve these files and their source values; withhold quartile/persistence claims where universe coverage is incomplete. This is not an external-data wait.

The independently read Iron & Steel Products ranks across those dates are66,58,55,72,73,64,62,67,72,missing,missing,53. Do not compress the two missing dates out of a purported consecutive-session streak. These are source ranks, not a verified complete trading calendar or current build's final twelve-session sequence.

Same-date stock snapshots exist:2026-09-23/24/25/29 contain3082/3084/3083/3083 rows. A simple distinct nonblank sub_industry set is also invalid as the reference universe: the2026-09-10 stock snapshot has459 distinct names versus186 themes because ETF benchmark names and(unmapped) values share that field. Historical stock schema has industry/sub_industry but no isEtf flag. The historical expected universe must reproduce the original mapped-equity partition with documented classifier provenance, not regex exclusions or today's membership passed off as point-in-time. Exact name-set equality is useful only after that alignment. Root sent both counterexamples to the same executor before S15 wiring; its final policy and independent current output remain pending.

Related bounded Night correction review on immutable B6D44: root's real Settings save and Theme Enter find PERSIST/LOW_SAMPLE text now ink rgb(18,18,18) on the pale header; real Breadth red cells now paper rgb(244,241,234) over translucent red rather than unreadable red text. Actual captures and facts are `views/audit/visual_v1_b6d44_root_20261001/night-regression/` and `night-regression2/`; root viewed both screenshots. The first Breadth lookup failed because its accessible name is title-case despite uppercase styling; a fresh case-insensitive real button lookup succeeds. This is a preserved harness failure, not a product failure. Independently recomputed Lab Night header contrast is14.94452585:1. These sampled fixes are not a full Night census or full guide sign-off.

## Helper review: two uncovered completeness counterexamples

Attribution-ID: attr-satmaps-root-s15-helper-counterexamples-20261001-001

Root reviewed the in-progress pure helper and its six passing fixtures before builder integration. Direct independent calls reproduce two missing cases: current_source_complete=False still yields coverageStatus=complete and quartile0 because the current-point membership branch bypasses the provenance flag; a valid historical manifest for names A/B, ranks1/2, size2, matching hash and rank_source_complete=True without an external expected-names dictionary throws `ZeroDivisionError: integer division or modulo by zero` because the verified denominator is taken from that empty dictionary. These are source defects, not historical-data corruption. The first command failed to import tools under PortablePython's isolated module path; adding the explicit project path allowed both exact counterexamples to run. No builder or historical-store write was performed.

Required fixes sent to the sole executor: current provenance must participate in the completeness condition, and validated manifest-only universes must use their actual verified positive cardinality consistently. Add direct regressions for current flag false/default and the manifest-only path; six existing tests do not exercise either. Preserve raw historical ranks but withhold quartile/persistence on legacy coverage. Current B6D44 oracle is185 sub-industry themes and Iron & Steel Products rankRs63=51, rankRs20=39,68 names; its current point must replace the stored29Sep rank53. Use the actual observed session calendar, including missing snapshot dates, not the prior diagnostic's last12 available files. The helper/chart and graph node remain unaccepted until corrected source, independent tests and cold-build evidence exist.

## Corrected helper and observed-session oracle; ranking boundary remains open

Root independently ran the expanded suite in two fresh directories under `views/audit/visual_v1_s15_root_20261001/`. The first run preserved10 passes and1 failure: a quarantined point correctly lost its plot rank but still incorrectly retained quartile0. After the executor's correction, the second run passed all11 tests with exit0. These fixtures cover completeness flags, historical-manifest-only denominator, exact-byte quarantine and the other date/grain/rank cases; they do not certify an actual rendered artifact.

Root separately read the date fields inside4056 source CSV files:3959 distinct observed dates, no unreadable files. Filename dates are not a safe substitute: a14Sep-named file contains11Sep source date. The trailing12 observed sessions through30Sep are15,16,17,18,21,22,23,24,25,28,29,30Sep. This is an observed-store calendar, not independently verified NSE calendar completeness.

The real Iron & Steel Products sequence for that window is55,72,73,64,62,67,72,missing,missing,missing,53,51. The24/25Sep exact reviewed hashes are known-incomplete-source;28Sep lacks a theme snapshot; other historical ranks remain legacy-unverified. No historical quartile or persistence is inferred. The30Sep current point in this oracle explicitly supplies current completeness; the actual cold builder must independently establish that flag from its source partition before publication.

Root then caught a separate analytical coupling before build: `stateToken` affects `getRankScore()` and setup/lifecycle ordering. DEC040 records preservation of legacy ranking inputs during the presentation/history slice, separate provenance-aware display fields, explicit provisional copy and a subsequent analytics-audit debt. No new artifact was built or graph node closed during this review.

## DEC040 corrected source approval, not artifact acceptance

Attribution-ID: attr-satmaps-root-s15-compat-source-review-20261001-001

Root read the complete `apply_legacy_theme_rank_context` implementation and its builder call, separate dated-history fields and separate stock-row persistence field. The legacy rank-delta/token derivation and industry/sector precedence are preserved; history adds its own fields without overwriting those inputs. Legacy `themePersist` remains null rather than silently changing its grain. Root independently reran the11 history and2 compatibility fixtures in fresh `pytest-compat-d`:13 passed, exit0. The prior artifact's185 tokens independently decode to PERSIST26, ACCEL37, FADE16, NEUTRAL93 and DETER13;66 themes have nondefault score weights, confirming the rejected neutralization was material.

Root authorized the same Luna to perform one newest-session, uniquely named cold preview build with no historical-store rewrite after correcting the stale 'dated rank history pending' copy. This is bounded source approval only. Required next evidence: artifact/source hashes, legacy analytical-field parity, independent current partition proof, real dated chart/table and known gaps, actual desktop/mobile/Night navigation and tooltips, clean console. No S15, visual-guide or engine acceptance; no canonical release overwrite or second concurrent build. One earlier root Python invocation guessed a nonexistent portable-runtime path and failed before execution; PATH Python succeeded. No source or store was changed by that diagnostic invocation.

## BF39 independent artifact/runtime review: analytical parity passes, gap paint fails

Attribution-ID: attr-satmaps-root-bf39-runtime-review-20261001-001

Artifact `market_map_preview_visual_v1_s15_dec040_20261001.html` SHA256 independently matches by PowerShell and Python: `BF39E82F16CB03FBD40C7465984EA1C298F62FF6F670D5FDD7BAB6A2546D26A0`. Protected levels hash remains `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`. Independent full decoded comparisons find zero differences in every pre-existing field of2582 rows,348 ETF rows,185 themes,58 industry themes and12 sector themes against B6D44. New history fields are separate; this is analytical compatibility evidence, not certification of the legacy ranking method.

Actual isolated headless browser: cold load, real Iron & Steel card focus/Enter, real inspection-table click, real Settings Night checkbox/Save, fresh390px Theme opening. Twelve dated rows, nine plotted points and the exact known/missing gaps agree with the prior oracle; current rank51 has185/185 completeness,29Sep rank53 remains legacy-unverified, new history delta/token stay unavailable. Native SVG titles contain dates/ranks/coverage. Both runs have zero page errors. Mobile document width390 matches viewport390; sampled essential text is11px. Raw files and screenshots live in `views/audit/visual_v1_bf39_root_20261001/`; root directly viewed Day and Night/mobile images.

**Required corrections:** all three gap lines compute `stroke:none`, because `--sig-warn` is undefined. Their presence in the DOM is not visual acceptance. Date-range layout computes `display:block` and concatenates the two endpoint dates; the screenshots visibly confirm it. Root sent the sole Luna the exact facts and authorized a bounded existing-token/date-layout correction with one unique cold correction build. Preserve BF39 and all failure receipts. Correct paint, actual member/back navigation, complete contrast coverage and full guide/graph acceptance remain open.

DevTools MCP was available by name but its isolated new-page request failed to connect, seeking a missing Chrome DevToolsActivePort. No personal browser was attached. Root used the established isolated Playwright fallback and closed both instances before releasing ownership to Luna. Source partition metadata was inspected in the browser; its broader independent raw classification proof remains a distinct acceptance item. No node DONE, engine promotion or canonical artifact replacement occurred.
