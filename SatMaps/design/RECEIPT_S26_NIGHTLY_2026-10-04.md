# RECEIPT - S-26 (G6) nightly dry-run + real run + schedule decision

Attribution-ID: attr-satmaps-s26-nightly-20261004-sub01
Node: S-26 (design/build_graph_spec_v1.json) - "G6 - nightly dry-run + real run +
schedule decision". Spec ref: spec sec.7; design/RUN_NIGHTLY_README.md. Reopen
context: DEC-068 (shared scheduled/manual writer exclusion; per-source freshness +
first/second payload parity; prior actual run retained). Carried obligation:
DEC-082 rulings 1-3 (track-record census constants edit + Sep-22 exact-delta).
Status: DELIVERED to the orchestrator for adjudication (schedule decision) and
record. This node did NOT schedule anything, did NOT log a DEC, and did NOT run
spec_loop --record. Single writer for the nightly lane (LANE-1).

Date: 2026-10-04. Lane: nightly pipeline + track-record suite. Repo:
C:\Users\satta\Downloads\koreanguy\SatMaps. Interpreter (documented, verified):
C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe (pandas+pyarrow OK).

--------------------------------------------------------------------------------
## 1. What was executed (summary)

1. DRY-RUN of the documented nightly route (run_nightly.ps1 -DryRun): exit 0,
   plan + interpreter + read-only lease status printed. Evidence: section 3.
2. REAL RUN (supervised, this lane): full documented route, 8 steps, exit 0,
   session 2026-10-01, first/second build artifacts captured and payload-verified.
   Evidence: section 5.
3. The Windows scheduled task SatMaps_Nightly fired its own run TODAY at 18:45
   (while this lane was preparing). This lane SEQUENCED behind it (waited for
   completion 19:07:41) and captured its evidence too - never two producers at
   once. That near-collision is the live proof of the DEC-068 gap. Evidence:
   section 6.
4. SHARED PRODUCER LEASE (DEC-068) designed, implemented, wired into
   run_nightly.ps1, tested (20/20), and exercised by the real run (acquired +
   released; fail-closed proven against a live holder and against run_nightly
   itself). Evidence: section 4.
5. SCHEDULE DECISION prepared (options + recommendation + writer-exclusion
   design) for the orchestrator to adjudicate + log. Nothing scheduled/altered.
   Evidence: section 8.
6. DEC-082 carried obligations: tools/test_track_record.py census constants
   edited (11 hunks, DEC-082 cited) -> suite 182/193 -> 193/193; Sep-22 exact
   +2 delta attached and verified as exactly the EP_DELAYED entries (PNB, SCPL);
   nothing forced. Evidence: section 9.

--------------------------------------------------------------------------------
## 2. The nightly machinery and today's exact sequence

Documented route (design/RUN_NIGHTLY_README.md): one script, no self-scheduling.
Steps: 1 fetch bhavcopy, 2 fetch surveillance (ASM/ESM/GSM), 3 IPO identity
(manual - no non-interactive refresh tool exists), 4 production build WITH
history (pre-refresh record), 5 score_calls if a prior artifact exists, 6a/6b
build_track_record --out/--pack, 7 production rebuild (embeds the fresh record),
8 post-checks (no '[warn] ... stale' allowed; prints DATA.session).

Today (all times IST):
- 18:45:01  Windows Task Scheduler fired SatMaps_Nightly (pre-lease script).
- 18:45:02-19:07:41  scheduled run (see section 6).
- 18:46  this lane found the task Running (LastTaskResult 0x41301) -> did NOT
  start a concurrent run (the exact DEC-068 collision hazard); waited.
- 19:05-19:11  lease implemented + wired + tested; heartbeat refreshed so loop
  fires stand down (all TODO nodes were dependency-gated anyway).
- 19:10:52  dry-run (this lane).
- 19:12:41-19:34:36  supervised real run (lease held throughout) - section 5.
- 19:34:37+  post-run verification battery (parity, freshness, suite).

--------------------------------------------------------------------------------
## 3. DRY-RUN evidence

Command (documented interpreter, -DryRun; no network, no builds):
  powershell -NoProfile -ExecutionPolicy Bypass -File .\run_nightly.ps1 -DryRun
Result: exit 0. Output: views/audit/s26/dryrun_stdout.txt (includes the new
"0. producer lease ... status: free; fail-closed on conflict, DEC-068" plan line
and the read-only lease status line; DryRun never acquires).

Honest note: the FIRST dry-run attempt (before the lease module fix) aborted at
the plan step - dot-sourcing the lease module clobbered the caller's $LeasePath
because the module had a param() block. Fixed by making the module
functions-only with manual CLI arg parsing (no caller-scope pollution;
regression-checked: a caller's $LeasePath sentinel survives dot-sourcing).
Recorded, not smoothed - the failed attempt is in logs/nightly_20261004.log
(19:10:52 section) and the fix is in the module header.

--------------------------------------------------------------------------------
## 4. Producer lease - DEC-068 shared scheduled/manual writer exclusion

### 4.1 Design (the exclusion primitive)

DEC-068 finding: the Task Scheduler setting (IgnoreNew) constrains scheduled
instances ONLY; nothing excluded a manual builder from writing the same
artifacts while the scheduled nightly (or another manual producer) was running.

Design: ONE shared lease, fail-closed, failure-safe:
- Primitive: an EXCLUSIVE FILE HANDLE on logs\producer_lease.lock
  ([System.IO.File]::Open, FileShare::None). Any second producer's acquire
  fails -> it must refuse to run. No wait-and-retry by default.
- Failure-safe release BY CONSTRUCTION: the OS closes the handle when the
  holding process exits - normal exit, exit 1/3, kill -Force, crash. No
  stale-lock deadlock; proven by test (kill -> immediate reacquire).
- Diagnostics: holder metadata (label/pid/started/user/host/command) is written
  into the lock file and logs\producer_lease.holder.json (best-effort; may be
  stale after a crash - the HANDLE is the source of truth; -Status reports
  "stale holder metadata present" when applicable).
- Integration:
  * run_nightly.ps1 acquires after interpreter resolution, before any fetch,
    and holds for the whole run (covers the Windows task AND manual invocations
    of the documented route). Conflict => exit 3 (distinct from fatal=1),
    logged "FATAL: producer lease is held ... Fail-closed refusal (DEC-068)".
  * tools/run_manual_build.ps1 - new leased entry point for MANUAL DIRECT
    builds of build_theme_matrix.py (args pass-through; same fail-closed exit 3).
  * -LeaseProbe test hook in run_nightly.ps1 (acquire/refuse + release; no
    network, no build) so the production refusal path itself is testable.
  * README updated (design/RUN_NIGHTLY_README.md, "Producer lease (DEC-068)").
- Remaining manual gap (for adjudication): a raw `python build_theme_matrix.py`
  invocation that bypasses the wrapper is NOT excluded. Closure options:
  (i) mandate the wrapper for manual builds (orchestrator/lane discipline), or
  (ii) Luna patches the lease into build_theme_matrix.py itself (product-source
  change; not done here - product code is Luna's lane per DEC-068).

### 4.2 Implementation files

- tools/producer_lease.ps1 (module + CLI: -Acquire [-HoldSeconds n] / -Probe /
  -Status; dot-source gives Open-/Close-SatMapsProducerLease,
  Get-SatMapsProducerLeaseStatus).
- tools/test_producer_lease.ps1 (scenario suite).
- tools/run_manual_build.ps1 (leased manual-build wrapper).
- run_nightly.ps1 (wired; pre/post copies: views/audit/s26/
  run_nightly_pre_lease_20261004.ps1, run_nightly_post_lease_20261004.ps1).

### 4.3 Tests (fail-closed concurrent invocation + failure-safe release)

Command: powershell -NoProfile -ExecutionPolicy Bypass -File
  .\tools\test_producer_lease.ps1
Result: 20 passed / 0 failed, exit 0. Evidence: views/audit/s26/lease_tests_out.txt
(+ lease_t2/t3/t5/t6 *_stdout.txt child outputs). Covered:
- T1 in-process acquire -> status held -> release -> status free.
- T2 live holder blocks (a) a lease probe and (b) run_nightly.ps1 -LeaseProbe,
  both fail-closed exit 3 with the refusal message (the production path).
- T3 kill -Force the holder -> status free immediately (OS released the handle);
  stale holder metadata reported; next acquire succeeds (no stale-lock deadlock).
- T5 two simultaneous acquirers -> exactly one acquires, exactly one fails
  closed (race).
- T6 free lease -> run_nightly.ps1 -LeaseProbe exit 0; released cleanly.

In-vivo evidence (during the real run, from a separate process):
  powershell -File tools/producer_lease.ps1 -Status
  -> "LEASE HELD" + holder {"label":"run_nightly","pid":25276,...}; exit 3.
  views/audit/s26/myrun_lease_probe_midrun.txt. Post-run: "LEASE FREE", exit 0.

Task-instance settings: the Windows task is UNALTERED (per DEC-068; not this
node's call). IgnoreNew remains as defense in depth, NOT as the mechanism.

--------------------------------------------------------------------------------
## 5. REAL RUN - supervised instance (this lane)

Command: powershell -NoProfile -ExecutionPolicy Bypass -File .\run_nightly.ps1
Started 19:12:41, completed 19:34:36, process exit code 0. Lease acquired
19:12:42 (pid=25276) / released 19:34:36. Session: 2026-10-01.

Step log (exact lines; full section: views/audit/s26/myrun_log_section.txt):
- Step 1 fetch bhavcopy   exit=0 (0.1s)  {"status":"already_present",
  "file":"sec_bhavdata_full_04102026.csv","bytes":401205,
  "sha256":"a59ef1a6...d10e336"}  (content sha identical to the 01-Oct file;
  NSE serves the last session's content on non-trading days; the builder's
  content-date guard kept the official sec_bhavdata_full_01102026.csv)
- Step 2 fetch surveillance exit=0  ASM=194 (asof 02-Oct-2026) / ESM=234
  (asof 02-Oct-2026) / GSM=77 (asof 01-Oct-2026); artifact rewritten
- Step 3 IPO identity: manual notice logged (WARN) - no refresh tool exists
- Step 4 production build   exit=0 (9:11)  session 2026-10-01; 2934 traded /
  2553 industry-mapped / 348 ETFs / 33 unclassified; written 40,632 KB
  -> captured as views/audit/s26/s26_step4_market_map_2026-10-01.html
     sha256 cc6873d781a2f626ce9d77378fc96f7c7b82eab1aa127f94c37f4926b9693a66
- Step 5 score_calls: SKIPPED (WARN) - no prior artifact
  market_map_2026-09-30.html for prev_session 2026-09-30 (recorded, no backfill)
- Step 6a build_track_record --out  exit=0 (0:58)  -> design/data/track_record.json
  (+ track_record_full.json) rewritten; generated_at 2026-10-04T13:53:20Z
- Step 6b build_track_record --pack exit=0 (0:57)  -> track_record_gz.json
  (gz_bytes 2,988,773; budget 1.2MB still OPEN at 2.49x - carried, printed)
- Step 7 production rebuild exit=0 (10:42)  session 2026-10-01; written 40,632 KB
  -> captured as views/audit/s26/s26_step7_market_map_2026-10-01.html
     sha256 39b505f9f194f8e508081b4339d83a8b11b69ce1d691345ef333162c832fdc6c
- Step 8 post-checks: NO '[warn] ... stale' lines; DATA.session confirmed
  2026-10-01 (sec_bhavdata_full_01102026.csv)
- "Producer lease released." then "===== SatMaps nightly run complete (OK) ====="

First/second build payload parity (extract via tools/s25_payload_extract.cjs,
diff via views/audit/s26/parity_diff.py):
- Differing top-level keys: EXACTLY candleBuffer, ipoIdentity, trackRecord,
  trackRecordGz; the other 39 keys byte-equal. (views/audit/s26/
  s26_parity_diff.txt)
- candleBuffer: gzip container header differs (build wall-clock); DECOMPRESSED
  bytes are EQUAL (6,552,700 bytes both). (s26_parity_deep.txt)
- trackRecord: differs ONLY in generated_at (2026-10-04T13:27:21Z ->
  2026-10-04T13:53:20Z) - the documented refresh.
- trackRecordGz: decoded documents differ ONLY in generated_at; and the step-7
  payload's trackRecord == the canonical design/data/track_record.json
  (True) and trackRecordGz == the canonical wrapper's blob (True) - the second
  build provably embeds the just-refreshed record. The step-4 payload's
  trackRecord != canonical (False) - pre-refresh, as designed.
- ipoIdentity: differs only in ingestedAt (build-time counter).

Post-run checks:
- py tools/check_track_freshness.py -> 22 passed / 0 failed, exit 0.
- py tools/test_track_record.py -> 193/193, exit 0 (final, post-run).
- Lease status post-run: FREE (exit 0).

Source ages disclosed (pre-run + post-run: views/audit/s26/
prerun_source_ages.txt, postrun_source_ages.txt):
- bhavcopy: sec_bhavdata_full_04102026.csv fetched 18:45:04 by the scheduled
  run ("already_present" for the supervised run at 19:12:42); content = the
  2026-10-01 session (sha a59ef1a6..., identical to sec_bhavdata_full_
  01102026.csv); 02-Oct was a market holiday; 03/04-Oct weekend.
- surveillance: refreshed at 19:12:43 (and at 18:45:05 by the scheduled run);
  ASM/ESM asof 02-Oct-2026, GSM asof 01-Oct-2026.
- IPO identity: design/data/ipo_in_year_2026-09-23.csv - STALE (file age 11
  days vs threshold 7; build prints "ipoRefresh ... STALE: every row reads
  provisional and no name may be promoted to Ready"). Step 3 is manual by
  design; no refresh tool exists.
- track record: refreshed in-run (step 6); generated_at 2026-10-04T13:53:20Z;
  session_end 2026-10-01.
- snapshots: 136 parquet sessions through 2026-10-01 (unchanged by this run).

Observed-but-not-explained-in-lane (contradiction recorded, not smoothed):
the repo-root artifact grew 34,539,331 B (Oct-3 step-7 build, sha 182f5ad6...)
-> 41,608,121 B (both Oct-4 runs; all four artifacts today are the same size;
content differs only in the documented volatiles). The step happened BEFORE
this node's runs (the scheduled run's own step-4 artifact was already 41.6 MB;
Oct-4 staging builds are similarly larger than Oct-3 ones). Candidate cause:
Oct-4 feature-lane product/payload changes (S36/S40/S41/S42 era); NOT caused
by and not investigated by this nightly lane - flagged for the orchestrator.
Also: no copy of the pre-run artifact was retained before the scheduled run
overwrote it (capture started after the task had already begun step 4) - a
retention gap for future runs.

--------------------------------------------------------------------------------
## 6. REAL RUN - scheduled instance (supplementary, captured)

The Windows task SatMaps_Nightly (definition: design/data/scheduled_task_
satmaps_nightly.json; fresh XML export: views/audit/s26/
scheduled_task_export_20261004.xml; state: Ready, last run 04-10-2026 18:45:01
result 0, next run 05-10-2026 18:45:00 - UNALTERED by this node) fired at
18:45:01 and ran the PRE-LEASE script (lease landed ~19:05):
- Steps: 1 exit=0 18:45:04; 2 exit=0 18:45:05; 3 manual; 4 exit=0 18:55:45
  (session 2026-10-01); 5 skipped (same reason); 6a exit=0 18:56:53; 6b exit=0
  18:58:02; 7 exit=0 19:07:41; 8 clean (no stale lines; session confirmed);
  complete (OK) 19:07:41.
- Artifacts captured: views/audit/s26/scheduled_step4_market_map_2026-10-01.html
  (sha ad4781c06b579e85c5165370915a29074eb76ea886a4bb6c34ebb2052ab1ca81) and
  scheduled_step7_market_map_2026-10-01.html (sha
  879076fb3a73131aa806fda2549b967ebce7d9a19d567cc0e29ee878db8b575b); both
  41,608,121 B; copy==root verified at capture time.
- Parity: same profile as section 5 - only candleBuffer / ipoIdentity /
  trackRecord / trackRecordGz differ; candleBuffer decompressed equal
  (6,552,700 B); trackRecordGz decoded differs only in generated_at
  (2026-10-03T13:29:50Z -> 2026-10-04T13:27:21Z); trackRecord same single
  generated_at move. Evidence: scheduled_parity_diff.txt, scheduled_parity_deep.txt.
- Cross-run check: scheduled step-7 vs supervised step-7 payloads differ in
  the same 4 volatile keys only (crossrun_step7_diff.txt); callScore EQUAL.
- Cross-run step-4 check: scheduled step-4 embedded the Oct-3 record
  (generated_at 2026-10-03T13:29:50Z) because it ran BEFORE its own step 6;
  the supervised step-4 embedded the already-refreshed record
  (2026-10-04T13:27:21Z). Both correct; re-confirms the step-4-pre-refresh /
  step-7-post-refresh ordering semantics across runs (crossrun_step4_diff.txt).

--------------------------------------------------------------------------------
## 7. (Consolidated) acceptance evidence vs DEC-068 reopen requirements

- Shared scheduled/manual producer lease: IMPLEMENTED + WIRED (run_nightly,
  run_manual_build) - section 4. Residual: raw build_theme_matrix.py
  invocations outside the wrapper (adjudication item).
- Fail-closed concurrent invocation tests: 20/20 incl. the production refusal
  path (run_nightly -LeaseProbe exit 3 under a live holder) - section 4.3.
- Failure-safe release: kill -Force recovery test + OS-handle design + real-run
  release line - sections 4.1/4.3/5.
- Explicit per-source freshness: section 5 source-age table (bhavcopy,
  surveillance, IPO identity [STALE, disclosed], track record, snapshots).
- First/second payload parity: sections 5/6 (two independent runs; only the
  documented volatile fields move; deep-verified decompressed equality).

--------------------------------------------------------------------------------
## 8. SCHEDULE DECISION (prepared - owner/orchestrator adjudicates)

Current state (facts):
- Windows Task Scheduler `SatMaps_Nightly`: daily 18:45 IST; action
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File ...\run_nightly.ps1;
  working dir = repo; registered 2026-10-02 (DEC-063); runs proven on Oct 2/3/4
  (all exit 0); definition recorded (design/data/scheduled_task_satmaps_
  nightly.json + XML export); reversible via Unregister-ScheduledTask.
- Hermes cron: gateway running; loop job e345a5e7e25d (enabled, 45m) + idle-
  resume watchdog 020dbad17a26 (enabled, 30m); several older SatMaps jobs
  paused. The owner's stated preference: the nightly should be a Hermes
  scheduled job.

Options:
A) Keep Windows Task Scheduler only (status quo).
   + independent of the Hermes gateway; already registered + proven.
   - second scheduling system outside the owner's Hermes panel; fires on
     weekends/holidays too (today: a full ~23-minute duplicate run on a Sunday).
B) Move to a Hermes scheduled job (owner preference).
   + one scheduler, visible in the desktop "Scheduled Jobs" panel; can gate and
     report (context script); consistent with the loop infrastructure; the
     gateway watchdog + idle-resume layers already exist for Hermes jobs.
   - requires the gateway up (mitigated by the existing OS-level watchdog);
     scheduling itself is an owner/orchestrator action - NOT done by this node.
C) Both armed (Hermes primary + Windows fallback).
   - two fires/day -> double runs/artifact churn whenever both succeed; the
     lease would fail-close the second only while the first is still running.
     Not recommended.

RECOMMENDATION (for adjudication): adopt B, staged:
1. Create a Hermes job "satmaps-nightly" in the house no-agent script-job
   pattern (script + empty prompt, like the paused satmaps-build-heartbeat):
   the script checks the producer lease (skip + report if held), runs
   `powershell -NoProfile -ExecutionPolicy Bypass -File run_nightly.ps1`, then
   prints the last log lines + exit code as the fire output. Daily 18:45 IST
   (matches the proven publish-time margin; 19:00 is the fallback if 404s ever
   appear - they have not). Recommend a Sat/Sun skip line in the script to cut
   the weekend duplicate-run churn; holidays need no special handling (the
   route degrades gracefully - see today).
2. After ONE clean test fire of the Hermes job (a never-fired job is untested
   configuration), disable/unregister the Windows task (reversible: recorded
   XML/definition + tools/register_task.ps1).
3. Keep the producer lease as the standing safety net for ANY overlap
   (scheduled-vs-manual included) regardless of the chosen scheduler.
Reversal: re-register the Windows task (recorded definition) and pause the
Hermes job; both are single-command reversals; the lease stays harmless.

Explicitly NOT done here: no job created, no task altered/disabled, no DEC
logged. The orchestrator adjudicates and logs.

--------------------------------------------------------------------------------
## 9. DEC-082 carried obligations (constants edit + Sep-22 exact delta)

### 9.1 Census constants edit (DEC-082 ruling 1+3, AUTHORIZED)

File: tools/test_track_record.py. 11 hunks applied (atomic, exact-match
assertions; DEC-082 cited in comments): snapshot sessions 135->136 (last
2026-10-01); history_dates 135->136 / available 131->132; published regression
constants [397,113,221,209] -> [397,113,221,211,229,210,155,123], 940->1659,
h1 731->1535, h3 397->1534, recon 447 -> [447,0,351] (all ladder_only);
days 131->137, tiers 4/1/126 -> 8/3/126; history-coverage check now = snapshot
stems <= session_end UNION publication-only days (2026-09-28 carries no
parquet; same rule as the sparse-session fixture); entries_by_tier published
940->1659; filter selected 127->129; pack days 131->137 / tiers 8/3/126 /
entries 112796->113866; v1 entry-bytes days 5->11; basis-flagged 837->861
(DEC-082 ruling 4 - measurement drift, recorded not forced); wiring blob
131->137 days.

Result: py tools/test_track_record.py -> 193/193 passed, exit 0 (was 182/193
red by design; the red WAS the documented state per DEC-082 ruling 5).
Evidence: views/audit/s26/test_track_record_after_edit.txt and
test_track_record_final.txt (post-nightly rerun, 193/193).

### 9.2 Sep-22 exact-delta evidence (DEC-082 ruling 2) - VERIFIED AS RULED

Probe: views/audit/s26/sep22_delta_probe.py -> sep22_delta_probe_out.txt.
PRE  = design/archive/market_map_check_20260921/track_record.refreshed-
       20260922.json (the 2026-09-22 refresh: 09-22 day = 209 entries,
       generated_at 2026-09-22T15:29:02Z).
POST = design/data/track_record.json (current canonical: 211 entries).
Findings (exact, not smoothed):
- Delta +2; family breakdown PRE {EP 33, IPO 18, PULLBACK 151, SQUEEZE 7} ->
  POST {EP 35, IPO 18, PULLBACK 151, SQUEEZE 7}; family deltas: EP +2, all
  others 0.
- Added (fam, symbol): (EP, PNB) and (EP, SCPL); removed: none.
- Raw artifact rows (market_map_2026-09-22.html, live root artifact, mtime
  2026-09-23 17:23): PNB setups = ['EP_DELAYED','MA_PULLBACK']; SCPL setups =
  ['EP_DELAYED','MA_RECLAIM','BASE_ON_BASE'] -> both added entries are exactly
  the EP_DELAYED entries, as the ruling required.
- Attribution: the CURRENT engine membership rules run over the live root
  artifact reproduce the POST set EXACTLY (211/211, identical=True) and do NOT
  reproduce the PRE set - the movement is the artifact-swap case (the artifact
  was rebuilt after the 209 record was written), same pattern as 09-21.
- Disclosed field-level re-measurement (NOT membership): 160 of 209 common
  entries moved rank and/or conf values between PRE and POST (e.g. PNB
  PULLBACK conf 34->37, rank 41->40); p0 unchanged everywhere; fwd cells
  excluded (expanding windows by design). These are re-measurements from the
  rebuilt artifact - recorded so the +2 set-delta claim cannot be read as
  "nothing else moved".
Conclusion: the exact delta IS the EP_DELAYED entries (PNB, SCPL) - no STOP
condition triggered; constants aligned as authorized.

--------------------------------------------------------------------------------
## 10. Files created / modified (absolute paths)

Created (evidence, all under C:\Users\satta\Downloads\koreanguy\SatMaps\views\audit\s26\):
- sep22_delta_probe.py, sep22_delta_probe_out.txt            (DEC-082 evidence)
- parity_diff.py                                             (diff tool)
- prerun_market_map_hash.txt, prerun_source_ages.txt         (pre-run state)
- dryrun_stdout.txt                                          (dry-run)
- lease_tests_out.txt + lease_t2/t3/t5/t6 *_stdout.txt       (lease tests)
- myrun_lease_probe_midrun.txt                               (in-vivo probe)
- run_nightly_pre_lease_20261004.ps1 / run_nightly_post_lease_20261004.ps1
- test_track_record_after_edit.txt / test_track_record_final.txt
- scheduled_step4_hash.txt / scheduled_step4_market_map_2026-10-01.html
- scheduled_step7_hash.txt / scheduled_step7_market_map_2026-10-01.html
- scheduled_step4_payload.json / scheduled_step7_payload.json
- scheduled_parity_diff.txt / scheduled_parity_deep.txt
- s26_step4_hash.txt / s26_step4_market_map_2026-10-01.html / s26_step4_payload.json
- s26_step7_hash.txt / s26_step7_market_map_2026-10-01.html / s26_step7_payload.json
- s26_parity_diff.txt / s26_parity_deep.txt
- crossrun_step4_diff.txt / crossrun_step7_diff.txt
- nightly_20261004_full_log.txt / myrun_log_section.txt
- postrun_source_ages.txt
- scheduled_task_export_20261004.xml / scheduled_task_state_20261004.txt

Created/modified (code/docs):
- tools/producer_lease.ps1                (new)
- tools/test_producer_lease.ps1           (new)
- tools/run_manual_build.ps1              (new)
- run_nightly.ps1                         (modified: lease wired, -LeaseProbe)
- design/RUN_NIGHTLY_README.md            (modified: producer-lease section)
- tools/test_track_record.py              (modified: DEC-082 constants)
- design/build_graph_spec_v1.json         (modified: S-26 note + _meta heartbeat
  refresh only - protecting the active lane from loop fires; verified no other
  node/meta changed)
- design/RECEIPT_S26_NIGHTLY_2026-10-04.md (this receipt)
- design/MODEL_WORK_LOG.jsonl             (one appended row:
  attr-satmaps-s26-nightly-20261004-sub01)

Runtime outputs written by the documented route (not lane edits):
market_map_2026-10-01.html (sha 39b505f9...), history/snapshots/*,
design/data/track_record.json / _full / _gz, design/data/
surveillance_asm_esm.json, design/data/fetch_log.jsonl, logs/nightly_20261004.log.

--------------------------------------------------------------------------------
## 11. Limitations / open items (honest)

- IPO identity remains manual + STALE (file age 11d vs 7d threshold); no
  non-interactive refresh tool exists (documented step-3 gap).
- Step 5 score_calls skipped (no market_map_2026-09-30.html); no backfill.
- Pack gz budget OPEN at 2.49x (carried, printed, never hidden).
- Raw manual build_theme_matrix.py invocations bypassing the wrapper are not
  excluded by the lease yet (adjudication item; see 4.1).
- The Windows task remains ARMED (next fire 05-10-2026 18:45) and UNALTERED;
  until the schedule decision lands, the scheduled + manual producers both
  exist (the lease makes overlap fail-closed from now on).
- The scheduled run TODAY used the pre-lease script (expected; the lease's
  first live use was the supervised run).
- Artifact-size step 34.5MB -> 41.6MB observed before this node's runs;
  cause not established in-lane (see section 5; flagged).
- No pre-run artifact copy retained (capture began after the scheduled run had
  started step 4).
- Loop-fire overlap risk today assessed LOW (all TODO nodes dependency-gated)
  and the heartbeat was refreshed as the documented stand-down signal.
- Foreign idle processes (static http servers 8137/8791, Hermes runtime,
  browser-use daemons) observed; untouched, no SatMaps artifacts involved.
- No secrets handled. No spec_loop --record. No DEC logged. Nothing scheduled.

--------------------------------------------------------------------------------
## 12. Reversal path

- run_nightly.ps1: restore from views/audit/s26/run_nightly_pre_lease_20261004.ps1
  (or revert the 6 hunks); remove the README "Producer lease" section.
- Delete tools/producer_lease.ps1, tools/test_producer_lease.ps1,
  tools/run_manual_build.ps1.
- tools/test_track_record.py: revert the 11 hunks to the pre-DEC-082 constants
  (the edit is documented in section 9.1; no canonical data depends on it).
- design/build_graph_spec_v1.json: drop the S-26 note suffix + restore the
  previous heartbeat values (old: last_pick_at/last_progress_at
  2026-10-04T13:13:53+00:00; last_pick "S-26 (lane1); S-27 blocked external;
  lane2 idle (deps)").
- Remove views/audit/s26/ and this receipt; remove the appended
  design/MODEL_WORK_LOG.jsonl row.
- Canonical artifacts: leave as produced by the documented nightly route
  (reverting them would itself be an undocumented promotion); the route will
  rebuild them on its next run.
