# DS UX-P0 data truth fixes — completion, 2026-11-05

Attribution-ID: attr-satmaps-ds-uxp0-20261105-001

Brief: `design/agent_briefs/DS_UX_P0_DATA_FIXES_2026-11-05.md`.

## 1. Unresolvable lane rows

Root cause (**Certain**): `lanes.py` froze every candidate row from `decisions.json`, including non-ARMED rows
(FORMING / INVALIDATED / EXPIRED) whose `plan.entry` and `plan.stop` are `null`. The frozen file then carried
`entry: null, stop: null`, and `lane_ledger._entry_from_row` correctly marked each one UNRESOLVABLE. There were
no rows with a stop above the entry in the two frozen files: all 83 bad rows (74 EP / 9 WASHOUT) were missing the pair.

Fix:
- `web/tools/lanes.py:251` `plan_exclusion_reason()` states why a row cannot be frozen (missing pair, stop not
  under the entry, or stale source).
- `web/tools/lanes.py:304` applies it before a row is appended; `lanes.py:410-412` records
  `rows_seen`, `excluded_count` and `excluded_rows` (lane, symbol, lifecycle, reason, original entry/stop);
  the append-only index record also carries `excluded` (`lanes.py:423-425`).
- `lane_candidates_from_decisions` now carries `lifecycle_state`, `stale` and `stale_sources`, so the reason is
  truthful and a stale row is never frozen (`lanes.py:527-555`).
- Frozen rows were not rewritten. One correction note per affected lane was appended with
  `lane_ledger.append_note` (`web/tools/lane_ledger.py:595`):
  `design/data/lane_ledgers/EP.jsonl` and `design/data/lane_ledgers/WASHOUT.jsonl`.

Counts (before -> after):
- Existing ledger: EP 74 of 141 UNRESOLVABLE; WASHOUT 9 of 19 UNRESOLVABLE (unchanged: history is append-only).
- Fresh dry-run freeze for **2026-11-04** from the saved 2026-11-03 decision record: 472 candidates,
  **47 invalid would have been frozen before** (EP 41, WASHOUT 6) -> **0 invalid frozen after**,
  47 excluded with a stated reason, 425 rows written.
- Re-freeze of 2026-11-05 from the current decisions record: 1295 candidates,
  **59 invalid before** (EP 53, WASHOUT 6) -> **0 invalid after**, 59 excluded, 1236 rows.
- Every frozen row in both dry runs satisfies `entry > stop > 0`.

## 2. Decision days lost to failed nightlies

Root cause (**Certain** for the log evidence): the freeze lived only inside the post-decisions pipeline. 3 Nov
had no nightly at all; the 4 Nov 00:26 run died in `today base` / export (`export failed (1)`, Playwright browser
missing) before `decisions.py` ran. A night that dies before a decision record cannot honestly freeze a
pre-session decision; inventing one from stale sources would corrupt forward paper.

Fix:
- `web/tools/refresh_all.py:411` `freeze_lanes_before_rollback(E, env)` and its call in the failure path at
  `refresh_all.py:921`, before `restore()`. If `decisions.json` is for E and the next session's frozen file is
  absent, it writes the file now; if the file was already committed it is kept byte-identical. It writes only
  `design/data/decisions` (outside the `web/public/data` rollback).
- `web/tools/refresh_all.py:387-391`: a freeze is never written from an empty/wrong decision record; the step is
  recorded FAILED with the reason instead of writing an empty frozen file.
- `web/tools/lane_ledger.py:171` `_missing_decision_sessions()` and `lane_ledger.py:717` expose
  `missing_decision_sessions` in every summary. The regenerated `web/public/data/lane_ledgers.json` now lists
  `["2026-11-03", "2026-11-04"]` at both top level and `backfill.missing_sessions`.
- Rollback remains `web/public/data` only (`restore()` walks `DATA`); `design/data/decisions` stays write-once /
  append-only.

Limitation (**Unverified** as a full fix for an export failure before decisions): the new hook guarantees a
freeze survives any later failure and never invents an empty day, but it cannot produce a valid pre-session
decision when the export dies before `decisions.py` exists. That part needs the export itself fixed or an
earlier freeze-capable decision record; it is not satisfied by writing stale rows.

## 3. "Need EXPANDING while EXPANDING"

Root cause (**Certain**): `engineStateModel()` hard-coded the words `need EXPANDING`
(`web/src/lib/polyEngine.ts`, old line 344) while it counted OFF from `intended_today`. With
`market_state.json` at EXPANDING and 15 teacher setups off (14 intended for CHOPPY, 1 with no stated state),
the header contradicted itself.

Fix: `SwitchCell` now carries the raw `states` (`polyEngine.ts:292-303`); `engineStateModel()` groups the OFF
cells and names only the states they actually still need, with separate counts for "no state stated" and
"off for another reason" (`polyEngine.ts:332-343`, `polyEngine.ts:358`).

Counts on the real 4 Nov files: **before** `15 setups off (need EXPANDING) · 36 on today`;
**after** `15 setups off (need CHOPPY; 1 no state stated) · 36 on today`.

## 4. IPO "Expired" on top-ranked names (H4)

Root cause (**Certain**): `k1For(rows, subject, lane)` fell back to `mine[0]` when the requested lane had no
row, so the IPO list asked for `IPO_WINDOW` but received another lane's row. Real case: SHIPROCKET is within
5% of its buy point, has no `IPO_WINDOW` row, and its only decision row is `PRESENCE · EXPIRED`; the IPO row
printed "Expired". Fix: a lane-bound lookup now returns null when that lane has no row
(`web/src/lib/chips.ts:52-54`). The unbound lookup still falls back as before.

## 5. LAB FAILED with paper N = 0

Root cause (**Certain**): `RungChip` rendered a bare "Failed" for every CONTRADICTED lane; with `paper_n = 0`
the reader could not tell a history-study contradiction (WASHOUT, PRESENCE) from a live one
(LEADER_PULLBACK's live decay rule). Fix: the provenance producer now writes a structured
`maturitySource` (`tools/build_lab_provenance.py:293`, populated at `:314-340`), and the rung chip prints
`FAILED · history study` or `FAILED · live` from that field only (`web/src/views/lab/LabScreen.tsx:121-129`).
No layout change: same chip, same row. Real data: WASHOUT -> history study, LEADER_PULLBACK -> live,
PRESENCE -> history study.

## Tests and verification

- `python -m pytest -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_uxp0 web/tools/test_lanes.py web/tools/test_lane_ledger.py web/tools/test_refresh_w2.py web/tools/test_lab_provenance.py`
  -> **98 passed**.
- Per file: `test_lanes.py` 19 passed; `test_lane_ledger.py` 14; `test_refresh_w2.py` 60;
  `test_lab_provenance.py` 5.
- `npx vitest run src/lib/polyEngine.test.ts src/lib/chips.test.ts src/lib/uxAuditFix.test.ts src/components/pe/pe.test.tsx src/views/lab/labRung.test.tsx src/views/lab/lab_provenance.test.ts`
  -> **69 passed** (6 files).
- `npx tsc --noEmit` -> clean.
- Full `web/tools` suite: **1611 passed, 2 skipped, 2 failed** in `test_presence.py`
  (`test_replay_2026_10_26_fixtures`, `test_no_lookahead_future_bars_changing_changes_nothing`). These replay
  fixtures are data-dependent and were not touched by this change; no presence/flow code changed.
- `npm run check` was not run (the session's command policy does not permit it).
- No browser screenshots were taken: no browser automation was used in this session. UI evidence is the
  component render tests and the typecheck; layout was not changed.

## Risks / limitations

- The freeze hook is best-effort in the failure path; a filesystem failure there is recorded, not raised.
- Missing-session detection uses the NSE holiday file; a year without an official list falls back to the
  weekday rule (2026 is official).
- The historical 83 UNRESOLVABLE ledger rows remain in the ledgers as history; they were not rewritten. The
  notes are the correction record.
- No independent reviewer ran this change; verification is self-verified test output.
