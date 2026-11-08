# Data brief — condition every ledger and study by mood (prerequisite for desk block 2)

Why: the desk comps (8 Nov, `design/ux_overhaul/comps/`) showed that "what works in this market" cannot be drawn: of 45 lanes × 3 moods, two cells carry evidence. No payload conditions a ledger or study by the market's mood. Polymorphic addendum item 6: data layer counts as UI work. Executor: data rung (Haiku or Sol). Rules: no sizing / ranking / rule changes; new fields only; every number carries n and asof; nothing typed by hand.

## Definitions (binding)
- **Mood per session** = `effective_state` from the router history: `design/data/market_state_history_asof.jsonl` rows carry `router` (EXPANDING / CHOPPY / …) and `phase`. Map: EXPANDING → `sunny`, CHOPPY → `bumpy`, phase FLUSH (or router FLUSH where present) → `stormy`. If a small/mid state exists for a session (today only in `decision_strip.state.small_mid_state`), persist it from tonight on as `small_mid` in the history row; until history has it, mood = router mood and the field says `basis: router`.
- A trade's mood = mood of its **entry session**. A study event's mood = mood of its signal session.
- Minimum count for a drawable cell: n ≥ 20; below that the cell is emitted with n and `insufficient: true`.

## Build
1. `web/tools/mood_calendar.py`: writes `web/public/data/mood_calendar.json` (session → mood, basis, phase) from the history file plus tonight's live state; nightly step after `market_state`.
2. `snipe_ledger.summarize`: add `byMood` beside `byState` (same shape: all / last40, n, meanR, winPct, ci95), using the calendar on each trade's session.
3. Lane ledgers (`lanes_ledger.jsonl`, `lab_provenance.lanes[]`): add `byMood` per lane (n, mean_r, ci95, last40) from resolved fills; `paper_n` stays.
4. Studies with per-event rows (W5A washout, SELECTION_VS_RANDOM, R3 year tables where rows exist): emit `byMood` cells in their results json; where only aggregates exist, say `by_mood: not available (aggregate study)`.
5. `evidence_cells.json` is **generated** by a new `web/tools/evidence_cells.py` from 2–4: per lane × mood: word (from the registry rule: PROMISING-IN-STATE only with n ≥ 20 and CI-low > 0 on history, CONTRADICTED only from live forward paper with n ≥ 20 and CI-high < 0, else UNTESTED / insufficient), number string with n and asof, source path. The hand-typed file is renamed `evidence_cells.manual_2026-11-08.json` and no longer read.
6. `decision_strip.json lanes[]`: add `by_mood` (the three cells) and `tonight_mood`.

## Done-test
- `mood_calendar.json` covers every session in the history file and tonight; counts per mood printed in the report.
- `snipe_ledger_summary.json.byMood` present with three moods + ALL, n sums equal `counted`.
- `evidence_cells.json` regenerates idempotently; no cell has a number without n and asof; the WASHOUT cell reads from the lane ledger (0 fills → insufficient), not "-0.58R".
- Tests: new `test_mood_calendar.py`, `test_evidence_cells.py`; suite green.
- Report `design/agent_briefs/_DATA_BY_MOOD_report.md` with a table lane × mood × n; work-log line `attr-satmaps-data-by-mood-20261108-001`; done marker `_ladder_data_by_mood.done`.
