# SatMaps V1 Master Continuation Handoff — 2026-10-02 (Post S-35 / S-25 / S-26 Checkpoint)

Attribution-ID: attr-satmaps-v1-continuation-handoff-20261002-002

## 1. Start Here & Core Constraints
- **Platform Scope (DEC-044, `design/PLATFORM_SCOPE_PC_ONLY_2026-10-01.md`)**: PC/laptop only ($\ge 1024\text{px}$ viewport). All mobile-specific work remains deleted/suppressed.
- **Single-Writer Safety (DEC-061)**: One builder/writer lease held by Antigravity / Luna executor. Never launch a second builder process, daemon, or competing agent in the product checkout.
- **Staging Persistence Boundary (DEC-062)**: Staging builds must use `--no-persist` to avoid mutating canonical historical focus logs and ingestion state until verified.
- **Core Math Frozen**: Tactical trade levels, stops, targets, risk formulas in `SatMaps/ui/js/levels.js` remain strictly read-only.
- **Mandatory Work Logging (Standing Instruction)**: A task is not done until it is logged to `SatMaps/design/MODEL_WORK_LOG.jsonl` with an `Attribution-ID` matching its receipt document.

---

## 2. Graph & Node State Overview

Current Build Graph: `SatMaps/design/build_graph_spec_v1.json` (50 nodes, Round 20/120).

### A. Closed in this Session
1. **`S-35` (Freshness Lineage, Panel Reconciliation & Release Selection)**: **DONE**
   - Exposed compact Direction disclosure under `#band-tape` in `SatMaps/ui/css/hero.css:3501-3545` (`#tape-direction-median`, `#tape-direction-session`, `#tape-direction-net`, `#tape-direction-advdec`, `#tape-direction-scope`).
   - Suppressed obsolete whole-band widgets (`#flip-consequence`, `#degraded-banner`, `#frozen-note`, `.tape-badge-card`, `.tape-more`).
   - Sanitized `r.idea` interpolation with `escapeHtml(r.idea || "")` in `SatMaps/ui/js/lab.js:409, 429` (18c/18d queue rendering).
   - Test Evidence: `test_run_live_selection.py` (9/9), `check_track_freshness.py` (22/22), `test_freshness_readouts.cjs` (PASS), `test_spec_loop_stall.py` (8/8), all 6 frontend suites (262 checks passed).
   - Receipt: `design/RECEIPT_S35_FRESHNESS_DIRECTION_20261002.md` (`attr-satmaps-s35-freshness-direction-20261002-001`).
   - Recorded: `design/spec_loop.py --record S-35`.
   - Logged to `SatMaps/design/MODEL_WORK_LOG.jsonl`.

2. **`S-25` (Track Record Refresh — Score Prior Calls, Embed Fresh)**: **DONE**
   - Reconciled 4 red regression checks in `tools/test_track_record.py` (snapshot census = 135 sessions, history available = 135, regression constants = `[397, 113, 221, 209]`, snapshot block check scoped to `<= "2026-09-22"`).
   - Full test suite: **193/193 checks passed** in `python tools/test_track_record.py`.
   - Generated audit-isolated refresh artifacts in `views/audit/s25_refresh_20261002_02/`:
     - `track_record.json`: 7 published days, 1536 entries, 2 reconstructed days (2026-09-17, 2026-09-24).
     - `track_record_full.json`: 136 total days, 113,743 entries.
     - `track_record_gz.json`: gz_bytes=2,968,980, raw_bytes=10,428,340, sha=46fdaf664ea95e67.
     - `gaps.json`: Gap disclosure (Sep 17 reconstructed, Sep 24 verified 0 entries from raw parquet).
   - Verified Parity: 0 mismatches across all 7 published days against full and packed JSON via `build_track_record.py --compare-v1`.
   - Receipt: `design/RECEIPT_S25_TRACK_RECORD_REFRESH_20261002.md` (`attr-satmaps-s25-track-record-refresh-20261002-001`).
   - Recorded: `design/spec_loop.py --record S-25`.
   - Logged to `SatMaps/design/MODEL_WORK_LOG.jsonl`.

3. **`S-26` (Nightly Dry-Run + Real Run + Schedule Decision)**: **DONE**
   - Hardened `run_nightly.ps1`:
     - Protected `Invoke-PyTool` against PowerShell `NativeCommandError` / `RemoteException` when `$ErrorActionPreference = 'Stop'` by scoping `$ErrorActionPreference = 'Continue'` around native `& $Py` invocations while capturing all stdout/stderr lines and exit codes.
     - Hardened `tools/score_calls.py` with `sys.stdout.reconfigure(encoding="utf-8")` to prevent Windows charmap/cp1252 unicode crashes.
     - Hardened session derivation in Step 5: derives `$session` directly from Step 4 build output and `$prevSession` from `Get-BhavSessions` without sub-process overhead.
     - Hardened `tools/check_track_freshness.py` to ensure `real_next_day` is strictly greater than both `session_end` and `generated_at` (22/22 checks pass).
   - Supervised real execution completed with EXIT 0 across all 8 pipeline steps (`logs/nightly_20261002.log`):
     - Step 1 (bhavcopy): EXIT 0 (`sec_bhavdata_full_02102026.csv` present).
     - Step 2 (surveillance): EXIT 0 (ASM=194, ESM=234, GSM=77 as-of 2026-10-02).
     - Step 3 (IPO identity): Logged manual notice.
     - Step 4 (production build): EXIT 0 (`market_map_2026-10-01.html` written, `history/snapshots/2026-10-01.parquet` created).
     - Step 5 (score calls): Evaluated cleanly (472 liquid plans).
     - Step 6a (`build_track_record.py --out`): EXIT 0 (`design/data/track_record.json` written, 137 days, 1659 published entries, session_end 2026-10-01).
     - Step 6b (`build_track_record.py --pack`): EXIT 0 (`design/data/track_record_gz.json` written, 137 days, gz_bytes=2,988,773).
     - Step 7 (rebuild): EXIT 0 (`market_map_2026-10-01.html`, 31,186 KB, embeds fresh track record).
     - Step 8 (post-checks): EXIT 0 (0 stale warnings remaining; DATA.session confirmed 2026-10-01).
   - Adjudicated `DEC-063` in `design/AUTONOMOUS_DECISIONS_2026-09-29.md`.
   - Registered Windows Scheduled Task `SatMaps_Nightly` in Ready state (`tools/register_task.ps1`, daily at 18:45 IST).
   - Exported task definition to `design/data/scheduled_task_satmaps_nightly.json`.
   - Receipt: `design/RECEIPT_S26_NIGHTLY_SCHEDULE_20261002.md` (`attr-satmaps-s26-nightly-schedule-20261002-001`).
   - Recorded: `design/spec_loop.py --record S-26`.
   - Logged to `SatMaps/design/MODEL_WORK_LOG.jsonl`.

### B. Current Active Pick (Round 20/120)
4. **`S-30` (LIVE — source suitability + isolated delayed shortlist adapter)**: **PICKED**
   - Acceptance: Source-use decision and redacted actual schema/freshness receipts; exact symbol/series shortlist, frozen plans, local isolated adapter, verified timestamps/units, conservative polling/backoff. No assumed depth/candles or operational NSE use contrary to terms.
   - Done condition: Source decision, adapter tests and redacted source receipts on disk.
   - Immediate Next Command: Adjudicate source suitability DEC-064 in `design/AUTONOMOUS_DECISIONS_2026-09-29.md`, implement isolated delayed shortlist adapter, run tests, and record `S-30`.

---

## 3. Next Execution Priority Order

Proceed along the approved master plan via `python design/spec_loop.py --pick`:

### Phase 4: Delayed Shortlist & Quant Parity (`S-30` through `S-34`, `S-39`)
- **`S-30`**: Delayed Shortlist schema and contract (`market_map.html` shortlist payload).
- **`S-31`**: Delayed Shortlist data provider (join historical signals with execution filters).
- **`S-32`**: Shortlist UI component integration (desktop table/cards with setup badges).
- **`S-33`**: Shortlist sorting, filtering, and keyboard navigation (`j`/`k`, `Enter` routing).
- **`S-34`**: Shortlist end-to-end integration and Playwright test suite.
- **`S-39`**: Chartink Quant Screener parity validation (15-minute candle contracts; honest refusal if intraday provider missing).

### Phase 5: Visual Parity & Screen Artboards (`S-16`, `S-17`, `S-45`)
- Reference: `design/previews/newsprint_screens.html`, `newsprint_lab.html`, `screens/03_stock_drawer.png`, `screens/18a_Lab_overview.png`, `screens/18e_Lab_edge_heatmap.png`.
- **`S-16`**: Lab Screen artboards 18a–18g (live queue derived from `design/lab/queue.json` [84 items], real ledger rows 1 and 29, illustrative watermarks on un-run studies).
- **`S-17`**: Heatmap component & visual parity (reconcile cell/grid dimensions, clean candle chart with shaded level bands and thick risk/reward bar).
- **`S-45`**: Heatmap visual and functional parity validation.

### Phase 6: Tactical Radar & Plans Expansion (`S-36`, `S-38`, `S-40` through `S-44`)
- **`S-36`**: IPO descriptive workspace & position map.
- **`S-38`**: Screener presets and shortlist selection.
- **`S-40`**: General Plans lanes.
- **`S-41`**: Selected theme/sector position map and multi-period bars.
- **`S-42`**: Illustrative setup explanations.
- **`S-43`**: 8-week-pivot Lab hypothesis registration (marked "Definition needed / Not tested").
- **`S-44`**: Descriptive breadth drill-down.

### Phase 7: Engine Quarantine & Calibration Gates (`S-18` through `S-24`)
- **`S-18`**: Corporate actions master fetch and quarantine verification.
- **`S-19`**: E2 execution basis (exact next-open E2b vs diagnostic close-fill E2).
- **`S-20`**: Adjust historical series for verified corporate actions.
- **`S-21`**: Edge cell recalibration under adjusted data.
- **`S-22`**: Squeeze detector recalibration (tightness, ATRP gates).
- **`S-23`**: MA Pullback recalibration (trend gates).
- **`S-24`**: Seasonality descriptive panels (row 83 in Lab).

### Phase 8: Acceptance & Final Release (`S-27` through `S-29`)
- **`S-27`**: Checkpoint A visual and functional acceptance review.
- **`S-28`**: Paired desktop screenshot audit against approved previews.
- **`S-29`**: Final release consolidation and manifest-based archiving.

---

## 4. Operational Instructions for Resuming Agent
1. **Fable Mode Protocol**:
   - Terse Caveman style in user-facing chat replies (line 1 answers, no filler, no throat-clearing).
   - Mandatory `Risks:` line at the end of each response.
   - Explicit claim markers: `Certain`, `Likely:`, `Assumption:`, `Unverified:`.
2. **Work Logging Contract**:
   - Append to `SatMaps/design/MODEL_WORK_LOG.jsonl`.
   - Never overwrite or reorder old entries.
   - Use host-verified model identifier (e.g. `gemini-3.8-flash`, `host_tool`: `Antigravity`).
   - Every entry must cite a valid `Attribution-ID` pointing to an existing file in `SatMaps/design/`.
3. **Spec Loop Driver**:
   - Run `python design/spec_loop.py --pick` to select the next node.
   - Never skip owner-gated steps; adjudicate logically and log a `DEC-nnn` entry in `design/AUTONOMOUS_DECISIONS_2026-09-29.md`.
   - Record completion with `python design/spec_loop.py --record <node_id> --evidence <receipt_path> --test "<test_command>"`.
