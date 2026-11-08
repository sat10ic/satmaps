# S38 consolidated source review — 2026-10-04

**Attribution-ID:** `attr-satmaps-s38-source-review-20261004-001`
**Reviewer:** receiving coding agent (Hermes desktop session), owner-transferred writer role for review.
**Packet:** `tools/S38_SOURCE_CHECKPOINT_2026-10-04.md` (`attr-satmaps-s38-quant-unavailable-tab-20261004-luna01`)
**Authority:** `design/HANDOFF_CODING_AGENT_2026-10-04.md` §S38 + §A start-up checklist; canonical node S-38
(`design/build_graph_spec_v1.json`, round 36 — DONE 30 / RUNNING 3 / TODO 30; next: S-38).

## A. Start-up checklist result

1. **Graph counts rechecked:** 63 nodes; round 36/120; RUNNING = S-16, S-38, S-47. ✓ matches handoff.
2. **Writer check:** cmdline query for node/python producers (`wmic … | grep -i satmaps|build_theme`)
   → **no live SatMaps writer**; prior executor idle. I hold the pen for this review (read-only so far).
3. **Packet freshness:** all **six sha256 hashes match** the checkpoint exactly (screener.js `25c1cf10…`,
   explore.js `fc15982c…`, shell.html `66b870f3…`, app.css `e190bb50…`, build_theme_matrix.py `c88bd5c6…`,
   screener_surface_test.cjs `939ce97c…`). No drift; review is of the actual current source.
4. **Focused checks rerun** with the codex-runtime node
   (`C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe`):
   - `tools/screener_surface_test.cjs` → **26/26 PASS** (executor claim reproduced).
   - `node --check ui/js/screener.js` → OK; `node --check ui/js/explore.js` → OK.
   - `git diff --check` scoped to the six files → EXIT 0 (CRLF warnings only, pre-existing).
   Tests were **read, not just run** (below).

## B. Source findings (each reviewed against canonical S38 acceptance)

| Area | Verdict | Evidence |
|---|---|---|
| Versioned registry | PASS (as scoped) | `screener.js`: frozen `PRESETS`, `quant-chartink-v1` v1.0, source URL + `sourceChecked 2026-10-02`, honest universe label ("membership not admitted"), 15-minute timeframe, fields O1/H1/L1/C1/C2, `dataThrough: null`. Immutability asserted in test. |
| Explicit not-run state | PASS | Renders "scan was not run … not a zero-match result"; counts line states eligible/evaluated/matched/insufficient are unavailable — no false zero. |
| No substitute preset / second store | PASS | Single preset; note routes future admitted results to the **existing** stock detail + Watch control; test asserts zero `<tr>` rows and zero fabricated buttons. |
| Rule tree preserved | PASS (text form) | `=1/=2` = first/second candles of day; `C1 ≤ O1×1.5`; `(O1−L1)/(C1−O1) ≥ 2` with **signed denominator** — the 1.5 and sign are retained, not normalized. |
| Route/mount/additive only | PASS | explore.js: `screener` in `SCREENS` + `SECONDARY`, host `screenerwrap` in the legacy-container list, dedicated mount branch, Ctrl-K "Go to Screener", exclusive-screen guard extended. Existing routes/hosts untouched; shell host `display:none` by default. |
| Desktop CSS | PASS | 107 token-based `.sc-*` rules (`--sig-ink`, `--sig-line`, `--surface-*`, `--warn`); desktop-first grid ≤1120px. No mobile gates. |
| Bundling | PASS | `build_theme_matrix.py` reads `ui/js/screener.js` (optional pattern) and appends its `<script>` block to the bundle. |
| Tests authenticity | PASS | `screener_surface_test.cjs` is a real VM-based DOM-stub test: registry shape, immutability, honesty strings, no-result guarantees, and wiring greps for explore/shell/builder. |

**Required failures found: none.** No repair is needed in the packet as submitted.
*(Out-of-scope footnote: `build_theme_matrix.py` contains a pre-existing absolute-path dependency
`SCREENER_DIR = C:/Users/satta/Downloads/Tradetm/screener_data` unrelated to this packet — recorded
for visibility only, no action.)*

## C. What this review does NOT accept

This is a **disabled-state source checkpoint**, not S38 completion. Missing per canonical acceptance:
preset round-trip, typed sorting, nested ALL/ANY truth with true/false/**unavailable**/**error**
children, matched/evaluated/unknown/failed **partition counts with denominators**, one
cards/table/detail population, dated detail navigation, and explicit shortlist add/remove/**duplicate**
behavior against the existing identity contract.

## D. Determination (handoff §S38 closing question)

**Reusable result mechanics CAN be implemented and tested now with clearly labeled fixtures** while
real-data acceptance waits on S-39:
1. A versioned evaluator (nested ALL/ANY tree, typed values, missing ≠ false, partitioned counts with
   denominators) — testable with labeled fixtures; **never publish fixture data as actual Quant results**.
2. Surface mechanics (one evaluated population → cards/table/detail, typed sort, detail navigation,
   add/remove/duplicate via the existing shortlist identity contract) — keyed off an `admitted` status so
   the product default remains the honest unavailable state until S-39 admits data.
3. Then **one** protected disabled-state staging build (frozen Oct 1 bhavcopy input sha `A59EF1…`, the
   documented `--no-history --no-persist` pattern into `views/staging/`) after clearance.

**No build was run; no graph status was changed; no provider action taken.** Writer ownership note: if
`finish-satmaps-v1-build-graph` resume automation wakes the previous executor, stop and coordinate — one
writer only (DEC-061).

## E. Mechanics part 2 delivered (source-only, fixtures labeled; 2026-10-04)

- `ui/js/screener_eval.js` — added `sortRows` (typed numeric/text, nulls LAST both directions, stable, non-mutating).
- `ui/js/screener.js` — admitted-results surface: counts line with denominators, cards + sortable table from ONE
  population, symbol click → `window.openDrawer(sym)` (no auto-watch), per-row Watch via the shared contract,
  honest disabled fallback when the contract is absent; preset round-trip state (`_selected`). Default
  unavailable page byte-behavior preserved (old suite 26/26 still green).
- `ui/js/app.js` — `window.SATMAPS_WATCH` export reusing STATE.watchlist + the existing localStorage key;
  duplicate identity add refused (`{added:false, duplicate:true}`). No second store.
- `build_theme_matrix.py` — `screener_eval.js` bundled BEFORE `screener.js`.
- `tools/screener_results_test.cjs` — 10 groups PASS: default-no-results guard, one-population counts/cards/table,
  typed sort + nulls-last + aria-sort, sortRows unit (stability, no mutation), detail-open without auto-add,
  add/remove/reload persistence, duplicate identity never double-adds, contract-absent fallback, wiring greps.

Evidence: `<codex-node> tools/screener_results_test.cjs` PASS; `tools/screener_eval_test.cjs` PASS;
`tools/screener_surface_test.cjs` 26/26 re-run. Source hashes for this slice (sha256, first 24):
`ui/js/screener.js` `acc7412bd20c7cafa62df271` · `ui/js/screener_eval.js` `059374e22ec3f9001c2c973c` ·
`tools/screener_results_test.cjs` `2384e2fac279f0c964162015` · `tools/screener_eval_test.cjs` `3cae0463d375c95fa00b153c` ·
`ui/js/app.js` `cb86398da3d03a300c784b08` · `build_theme_matrix.py` `858f7eb058813b5307fd24fc`.

**Still missing (unchanged acceptance gates):** ONE protected disabled-state staging build (preflight +
protected canonical hashes + cold 1600×1000 / 1280×800 interactions + personally viewed screenshots), and
real-data result acceptance (waits on S-39 admission). Fixtures remain test-only; the product default
stays the honest unavailable state.

## F. Build + cold-review evidence (2026-10-04)

- Two PROTECTED staging builds (both `--no-history --no-persist`, input `sec_bhavdata_full_02102026.csv` sha `A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336` verified before each):
  - `views/staging/s38_screener_review_20261004_hermes01.html` - 35,087,455 B (pre-CSS-round evidence);
  - `views/staging/s38_screener_review_20261004_hermes02.html` - 35,089,649 B (current candidate; +2,194 B CSS/JS round).
- Probe `tools/s38_cold_review.cjs` (197 lines, codex-runtime node + playwright): both artifacts **0 failures / 0 console errors / 0 page errors / 0 remote requests**. Cases: disabled cold state (visible, exact not-a-zero-match disclaimer, 0 tables/0 buttons in-product); labeled-fixture remount -> 5 rows = 5 cards, counts line exact (`matched 3 / not matched 1 / unavailable 1 / error 0 / evaluated 4 of 5`); typed sort asc `[TARSONS, MOREPENLAB, MOLBIO, MOLBIO, POLYMED]` / desc `[MOLBIO, MOLBIO, MOREPENLAB, TARSONS, POLYMED]` (null last both ways); detail click -> existing drawer OPEN on real symbol MOLBIO; watch add `[TARSONS]` -> remove `[]`; 1280x800 fit with 0 px overflow.
- Vision round 1 flagged the results block as unstyled (run-together chips, no rules, raw buttons, left-flushed numbers) and a disabled-copy/results contradiction. Fix round: results-block CSS family (`.sc-results/.sc-cards/.sc-table/.sc-sort/.sc-num/.sc-watch/.sc-results-note`) in `ui/css/app.css`; `ui/js/screener.js` numeric cell class + suppress the two disabled-only copy lines when a result is mounted. Vision round 2 (hermes02 shots, `views/audit/s38/`): chips = separate pills; heavy rule + row hairlines; C63 right-aligned monospace; sort arrow indicator; compact Watch buttons; laptop width clean.
- Canonical protection: `preflight_hashes_before.txt` vs `..._after.txt` vs `..._after2.txt` - **byte-identical** (newest `market_map_2026-*.html`, `track_record.json/_gz`, `focus_zone_log.jsonl`, `run_live.py`, `ui/js/levels.js`, frozen input CSV).
- Known, non-blocking notes: fixture intentionally duplicates MOLBIO (duplicate-identity case); `Shortlist` header left vs Watch right (cosmetic); unavailable rows keep enabled Watch (intended - same shortlist act for every evaluated name); `C63 %` header spacing.

## G. Posture

S-38 -> **BLOCKED (external-data wait)** per DEC-077. Mechanics parts 1+2 are landed with cold-review evidence; result-interaction acceptance against admitted data waits on S-39 (dated futures universe + complete 15-min candles). No DONE recorded; no fixtures in product artifacts.