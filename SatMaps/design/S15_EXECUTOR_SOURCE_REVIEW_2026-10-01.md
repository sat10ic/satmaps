# S-15 Executor Source Review — 2026-10-01

Attribution-ID: attr-satmaps-s15-history-source-20261001-001
Attribution-ID: attr-satmaps-s15-legacy-compat-20261001-001
Attribution-ID: attr-satmaps-s15-plotrank-guard-20261001-001
Attribution-ID: attr-satmaps-s15-plotrank-time-correction-20261001-001
Attribution-ID: attr-satmaps-s15-build-dec040-20261001-001

## Scope

Implement dated sub-industry rank history from observed sessions, retain raw legacy ranks without claiming complete universes, quarantine the two independently verified partial snapshots by exact file hash, and render the dated history in the Theme drawer. No history store was rewritten. No trading math or `ui/js/levels.js` edit was made. The same scoped source slice also contains Lab display-payload/renderer work and DEC-040 compatibility regressions.

## Files changed in these source slices

- `build_theme_matrix.py`
- `tools/theme_rank_history.py`
- `tools/test_theme_rank_history.py`
- `tools/test_legacy_theme_context.py`
- `ui/js/app.js`
- `ui/html/shell.html`
- `ui/css/app.css`
- `ui/js/lab.js`
- `tools/test_lab_render.cjs`

The worktree already contains unrelated and pre-existing changes; this list is the scoped source slice, not a claim about the full Git diff.

## DEC-039 and DEC-040 compatibility boundary

Root adjudicated the compatibility boundary in DEC-040. `apply_legacy_theme_rank_context` retains the existing `rankDelta5d` and `stateToken` derivation and aggregate priority unchanged. These legacy fields remain explicitly provisional in UI copy; this source slice does not certify their historical universe or persistence semantics. The new dated-history decoration uses separate fields: `rankHistoryDelta5ObservedSessions` is populated only across complete endpoints exactly five observed sessions apart, and `rankHistoryStateToken` remains unavailable. History `rankPersist` and row `subIndustryRankPersist` are separate from legacy `themePersist`; the latter remains at its prior unavailable/null value because the old G20 reader did not produce trustworthy history. No new ranking formula or ordering change is introduced.

DEC-039 exact-byte quarantine preserves raw source ranks for inspection but makes the dated chart gap at the independently verified partial snapshots. Missing sessions remain gaps; no interpolation or historical-store rewrite occurs. Current-session completeness requires the independently mapped source partition, not just self-consistent stored names.

The chart now plots a point only for a finite, nonduplicate rank whose coverage is `complete` or explicitly `legacy-unverified`. `incomplete`, `source-missing`, and `known-incomplete-source` rows remain inspectable in raw rank fields/tables but plot as gaps. Red assertions reproduced two failures before this correction; targeted rank-history plus compatibility tests then passed 13/13.

The stock drawer's legacy file-position delta is now named `Legacy file-position rank Δ · provisional`, separate from dated rank-history endpoints. This is a copy clarification, not a recalculation.

The append-only work-log entry for the plot guard was initially stamped with the earlier compatibility-slice time by mistake. Its completion time is corrected by the later attributed correction record; the source and verification scope are unchanged.

The regression fixture in `tools/test_legacy_theme_context.py` checks representative legacy rank-delta/token outputs and aggregate precedence, then asserts that dated-history decoration does not overwrite those fields. Root source review and approval for a single cold build remain pending; source tests are not artifact acceptance.

## Verification so far

- Focused rank-history suite: 11/11 passed.
- Combined parser/shell/overlay/rank-history/legacy-compatibility suite: 30/30 passed using an explicit local pytest base-temp directory. An earlier invocation failed during fixture setup because that directory did not exist; it did not run product assertions.
- Lab histogram renderer cases: 4/4 passed (constant, sparse tail, empty/null, p2/p98).
- `node --check ui/js/app.js` and `ui/js/lab.js`: passed.
- `python -m py_compile build_theme_matrix.py tools/theme_rank_history.py tools/test_theme_rank_history.py tools/test_legacy_theme_context.py`: passed.
- Latest combined regression run after the incomplete-point guard: 30/30 passed; Lab renderer 4/4; JS syntax and Python compilation passed.
- Root independently verified the dated real-store helper sequence for Iron & Steel Products: raw ranks 55, 72, 73, 64, 62, 67, 72; exact-hash quarantined gaps on 2026-09-24 and 2026-09-25; missing 2026-09-28; 2026-09-30 current rank 51 and quartile 1 only with current partition proof.
- One approved newest-session build completed with exit code 0: `market_map_preview_visual_v1_s15_dec040_20261001.html`, SHA256 `BF39E82F16CB03FBD40C7465984EA1C298F62FF6F670D5FDD7BAB6A2546D26A0`, 30,867,240 bytes. Input was `../data/bhavcopy/sec_bhavdata_full_30092026.csv` (`D7C50DBB8C51D6DEC20CEE52BB478887A5D3C95946FA27539E89B83476CE0D89`) with `--no-history`; log `logs/visual_v1_s15_dec040_20261001.log`.
- Against prior B6D44 artifact (`market_map_preview_visual_v1_lab_bundle2_20261001.html`, SHA256 `B6D44A61B51FDC1FD7939B587093CC86CC7AAD9C6253730462A10FACBE30CCE6`), session remains 2026-09-30. All 2,582 packed row records match on all common columns; the sole added row column is the separate `subIndustryRankPersist`. Independent raw CSV reparse found 2,930 valid unique EQ/BE/BZ symbols, no duplicates; mapped rows plus ETF rows contain the exact same symbol set (missing 0, extra 0), with all 2,930 `CLOSE_PRICE` values matching.
- Themes/industry/sector counts are 185/58/12. All prior fields on matching objects are unchanged, including `rankRs63`, `rankRs20`, legacy `rankDelta5d`, and `stateToken`; dated rank history is newly populated in separate fields. The artifact adds `themeRankUniverse` declaring current partition proof: 2,552 mapped source rows and builder rows match, 185 ranked sub-industries, zero duplicate input symbols.
- Iron & Steel artifact history: raw ranks 55,72,73,64,62,67,72; 2026-09-24/25 exact-hash quarantines; 2026-09-28 source gap; 2026-09-29 legacy-unverified rank53; 2026-09-30 complete rank51/quartile1. The new verified-five-observed-session delta/token are null; legacy file-position delta11/PERSIST is preserved.
- Protected `ui/js/levels.js` SHA256 remains `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`.
- Root cold browser review, Theme interactions, Day/Night/mobile captures and final visual acceptance are pending. Build log retains stale Track Record/Gz and stale IPO source warnings; no acceptance claim is made from payload checks alone.

## Limitations

- Current-source CSV parity and legacy-field parity passed against B6D44 in the built payload. Cold rendered chart, real Theme interactions, Night/mobile contrast and independent root review remain open.
- No full visual-guide, Night, engine, or canonical graph acceptance is claimed.
- DEC-040 preserves existing legacy ranking inputs for compatibility; it does not validate their underlying historical universe or ranking semantics.
