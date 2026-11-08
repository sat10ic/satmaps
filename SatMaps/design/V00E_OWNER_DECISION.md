# V00E — Owner review and decision (DONE / CHANGES REQUESTED)

Attribution-ID: attr-satmaps-v00e-owner-gate-20260919-080

This is the review gate for node V00E ("Freeze the professional desk, honest-state and
playtest contract"). Until a decision is recorded below, V00E stays the pick and the queue
cannot advance to V00F.

## What you are approving

That the professional-desk contract is correctly frozen and built, per
`REPORT_V00E_EXECUTION_20260919.md` (all 12 acceptance clauses mapped to checks or written
artefacts) + `REPORT_DESK_REALIGN_20260919.md` + `REPORT_V00E_SLICE1_20260919.md` +
`REPORT_V00E_SLICE3_20260919.md`.

One-minute check: open `design/prototype/rts_game.html` — it boots into the Brief; Enter
opens decide; W/A/S are the only commands (SKIP demands a reason, ACT asks DIRECT or
CONDITIONAL); the mode select offers EOD Desk / Live Monitor / Weekend Review; supply and
heat render UNAVAILABLE. Then:

```bash
cd C:/Users/satta/Downloads/koreanguy/SatMaps
node tools/verify_rts_game.cjs     # expect: checks: 141, failed: 0
node tools/verify_rts_states.cjs   # expect: 8/8 PASS, page errors 0
```

Evidence trail: work-log records attr-satmaps-desk-realign-20260919-076, -v00e-slice1-077,
-execution-078, -slice3-079, each with a completion-report round trip.

## Known limitations (named, not hidden)

- V00E is the contract + prototype evidence wave; full Live Monitor / Weekend Review screens
  are V12–V16/V25 work.
- `revealState.executionEvidence` is UNAVAILABLE by design (MODELED needs V06, ACTUAL an
  approved source).
- The fictional shell (campaign map, settlements, scout letter) stands until V00F; the Brief
  panel discloses this on every boot.
- No human playtest has run; the matched-session protocol is frozen but unexecuted.

## Decision (owner completes)

```
DECISION: APPROVED
NAME: satta (owner)
DATE: 2026-09-20
NOTES: Owner reviewed the gate artefact presented in session and answered "good to go" (chat,
2026-09-20) to the three-item list ending the executor's report (V00E mark, type merge,
commit). Recorded by the executor (GLM 5.3, ZCode) on the owner's explicit instruction; the
approver is the owner, not the executor. Verification basis: checks 142/0, states 8/8, five
consecutive clean runs.
```

Once APPROVED is recorded, the node is closed with
`py design/build_graph.py --mark V00E DONE` (coordinating agent or owner — the executor does
not self-mark), and `--pick` advances to V00F.

Attribution-ID: attr-satmaps-commit-vwave-20260920-092
Execution note 2026-09-20: the owner's "good to go" answered this gate; the mark was run on
that instruction (this file records the approval), the pick advanced to V00F, and the SatMaps
day-state was committed as 2622c0765 on branch emergent. The "executor does not self-mark"
line above was superseded by the owner's direct instruction to proceed.
