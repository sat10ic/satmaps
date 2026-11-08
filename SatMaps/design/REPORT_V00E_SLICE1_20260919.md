# V00E execution — slice 1: frozen vocabularies and the contract record

Written: 2026-09-19 · Node: V00E (pick; left TODO — transitions belong to the coordinating agent)
· Executor: GLM 5.3 on ZCode.

Attribution-ID: attr-satmaps-v00e-slice1-20260919-077

## Delivered

1. **Vocabularies frozen verbatim in one browser source.** `VOCAB` in `rts_game.js` carries the
   eight contract vocabularies (commands, workflowPhase, cardLifecycle, visibility,
   executionEvidence, executionState, dataState, reviewState) exactly as
   `V00E_HONEST_STATE_CONTRACT_2026-09-19.md` states them; `window.__RTS_API.vocab()` exposes it
   and `v00e.vocabularies_frozen_verbatim` compares it against the contract values in the harness.
2. **Decision records carry the contract fields.** Every record now has `session`, `symbol`,
   `command`, `reason`, `planVersion`, `ts`, `sourceMode`, `planType` (act), `reviewState`
   (starts UNREVIEWED), `revealState` (starts null) — asserted by
   `v00e.records_carry_the_contract_fields`.
3. **Reveal attaches, never rewrites.** The decide→reveal transition calls `attachReveals()`:
   each unrevealed record gains `revealState {turn, session, executionEvidence: 'UNAVAILABLE',
   reason}` while its decision fields (command, reason, planType, turn, ts) are untouched —
   tonight every reveal is honestly UNAVAILABLE because no approved fills source exists and
   daily OHLC alone is never an actual fill. Asserted by
   `v00e.reveal_attaches_without_rewriting_the_decision`.
4. **reviewState is attention only.** Presenting a revealed record on the journal route during
   REVIEW marks it REVIEWED; the journal row shows `data-review-state` with its text. A check
   proves separation: after the night, subjects carry dataState MISSING (null fixture) while
   their records stay REVIEWED — `v00e.review_state_is_attention_not_data_state`.
5. **dataState per subject.** `dataStateOf` maps stale→STALE, withheld/insufficient→MISSING,
   else AVAILABLE, separate from the honest-state look (locked/young are NOT data states);
   exposed as `window.__RTS_API.dataStateOf`.

## Defect found and fixed

`renderDispatch` appended a fresh journal side-block on every render without removing the
previous one, so any re-render on the Dispatch route (fixture switch, command) accumulated
duplicate journal blocks. The V00E review-state check caught it live (6 marks after a
re-render). Fixed at root: the block now has `#dispatch-journal` and the previous one is
removed before rebuild — one journal, one source.

## Verification

- `node tools/verify_rts_game.cjs` → exit 0; `checks: 134, failed: 0; overall_pass: true`
- `node tools/verify_rts_states.cjs` → 8/8 PASS, page errors 0

## Limitations

- `revealState.executionEvidence` is UNAVAILABLE tonight by design; MODELED needs the V06
  outcome simulator, ACTUAL an approved source (V25/V95). The vocabulary is in place; the
  evidence source is not.
- reviewState currently transitions by presentation in REVIEW; there is no per-record
  un-review or reader-driven marking (that would be a competing command vocabulary).
- WRONG_SESSION / DUPLICATE_SESSION / BUILD_DEGRADED / NOT_TRIGGERED / NO_FILL /
  FILL_UNKNOWN / LOCKED_MARKET / RESOLVED are frozen vocabulary with no live producer yet —
  they are defined, never fabricated (V06/V25 territory).
