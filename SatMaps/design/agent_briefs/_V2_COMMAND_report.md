# V2 COMMAND report (overhaul v2 grammar pass), 8 Nov 2026 21:45–22:10 +05:30

Designer and executor: claude-opus-5-5 (Claude Code). Brief: `design/ux_overhaul/briefs/V2_COMMAND_2026-11.md` (written before code). Attribution-ID: attr-satmaps-v2-command-20261108-001.

## Question
"Who are the big buyers in tonight, how strong is their footprint versus the stock's own normal, and which of them are also on the ready list?"

## What changed
- `#command` now renders `web/src/views/command/CommandV2.tsx` (via `CommandScreen`, which delegates; the v1 screen is kept whole as `CommandScreenV1`).
- Layout: the TONIGHT v2 band (two-tier mood headline + 120-cell StateRibbon, size word), a hero sentence plus the watch rule said once, then four blocks:
  1. Who are the big buyers, strongest first? Ranked score bars with a "signs on, of 10" end label, then per row three band strips vs the stock's own normal (delivery, order size, price vs the big buyers' six-month cost), a today-move bar and a report-card track.
  2. Which are also on the ready list? A dot strip on the 0–100 report card: every scored stock grey, ready-list names ringed, big-buyer names ink with labels.
  3. Do they bunch in one industry? Stacked bars, one segment per name, sized by signs on.
  4. And the strong stocks that dipped? The verdict word in the mood, then 3 rows with spark and plan ruler.
- Eight closed drawers keep every v1 panel unchanged: All big-buyer names (`PresenceBars` all, with CandidateContext), Wheel view (`PresenceWheel`), Strong stocks that dipped (`SnipeTable` with size/risk and how-made drawers), Other setups forming (`OtherSetups`), Groups moving together (`GroupsCard` + positions), Four specialist coaches (`TeacherLanes`), Market today (`TopBand`), Read all values (hindcast, weights, counts, status, rules, results window, deal line, the v1 explainer and the §15 presence explainer).
- Removed from the face: the boxed StateCard band, the 6-term explainer paragraph, the "Tested across all moods" pill, the black "Strong stocks that dipped" section bar, the 6-column table, WATCH chips, the per-row "Ranked by signs on…" text, the boxed drawer buttons.
- LAB › Retired: `RetiredCommandViews.tsx` now also mounts the v1 big-buyer face (`PresenceWheelPanel`: answer line, explainer, entry pill, hindcast, bars, wheel).
- New files: `web/src/lib/commandV2.ts` (pure functions), `web/src/lib/commandV2.test.ts` (13 tests), `CommandV2.tsx`, `command-v2.css`.
- Edits:
  - `plain.ts`, append-only: `COMMAND_V2_EXPLAIN`, `COMMAND_V2_WATCH`, `commandV2Hero`.
  - `theme/act.css`: two `[data-act="1"].c2-row` rules.
  - `CommandScreen.tsx`: delegation and rename.
  - `RetiredCommandViews.tsx`: one mount.
  - `tools/ux_overhaul/verify_command.cjs`: rewritten from the manifest.
- Untouched: `views/market`, `views/tonight`, `views/desk`, `web/tools`, payloads.

## Data per block (file:field)
| block | data |
|---|---|
| Band | `decision_strip.json state.effective_state` (headline), `state.router`, `tonight_mood.mood`; `market_state.json phase.value`, `days_since_flush.value`; `mood_calendar.json sessions` (ribbon via `deskData.buildRibbon`); `setups.json snipes.sizeMultiplier` + brake (`regimeSay.sizeWords`) |
| Hero | `presence.json rows[tier∈PRESENT,IGNITED]` (29), `setups.json stocks[s].graded.score_0_100` (3 scored), `readyAll` (0 on it); verdict from `decision_strip.lanes[PRESENCE].by_mood.bumpy` (UNTESTED, n 0 → "Not enough proof yet in bumpy markets"); hindcast and status in its hover |
| 1 | `presence.json rows[].score`, `exceptionCount`, `deliv_z_20d`, `ticket_z_20d`, `close_vs_dvwap120_pct`, `retPct`. Hover: `dvwap120`, `deliv_accum_ratio_10_50`, `dvwap_chip_state`, `graded_absorption_score`, `plain`, `backdrop_sentence`, plus the `unusualRows` hover (ten signs with raw values, call tip) |
| 2 | `setups.json stocks[].graded.score_0_100` (100 scored), `readyAll` |
| 3 | industries from `today_slice.json rows[].ind` via `conceptPresence.useWheel` |
| 4 | `setups.json snipes.candidates[0..2]` (RowSpark, PlanRuler); `snipe_ledger_summary.json byMood.bumpy.last40` (n 40, 5 sessions, CI −0.53 to −0.09 → "Not working in bumpy markets") |

Deal buyers: presence rows carry no deal field. The only deal tell is microTell T4, and no top row has it tonight. One line says so in "Read all values"; there is no empty column (amendment 21:10).

## Coherence
| rule | file:line (function) | window | min count | printed word |
|---|---|---|---|---|
| one word per engine | `CommandV2.tsx` everywhere | — | — | "big buyers" (presence); "group activity" / "volume surge" not on this face |
| list states its state | `Ranked` `[data-rank-header]` | today | — | "ranked by big-buyer score today · all states (no per-mood data yet)" (`state_used` = pooled on all rows) |
| list states its state | `Dipped` header | last 40 trades (5 sessions) | 20 (`dipVerdict`) | "ranked by pullback rank today · in this state · last 40 trades (5 sessions)" |
| verdict carries the mood | `Hero`, `Dipped` (`moodVerdictWord`) | — | 20 | "Not enough proof yet in bumpy markets" / "Not working in bumpy markets" |
| weak top-5 reason | `commandV2.weakReasonOf` | 20-session normal; cost ±5% | — | "order size normal" (ACE), "below their cost" (SFL) |
| rank basis | blocks 1–4 headers | — | — | "ranked by …" / "sorted by …" |
| explainer | `plain.ts COMMAND_V2_EXPLAIN` | — | — | 3 terms, one line |
| no contradicting colour | `FpStrip` | — | — | ink = outside normal, grey = inside, rust = below cost only |

## Counts (before → after)
- Face words (same counter as TONIGHT v2: svg, chart labels, hovers and closed drawers excluded): v2 = 179 (budget 180). The honesty line is shared chrome and is not counted.
  - `Unverified:` v1 r15 was not re-measured with this counter, because it is no longer mounted at #command. The r15 capture shows a 4-line explainer paragraph plus 10 rows of repeated text, which is clearly above the budget.
- Visuals on the face:
  - v1 r15: 10 sign-square bars, 1 tick strip, 3 sparks, 3 rulers.
  - v2: 1 ribbon, 14 score bars, 42 footprint band strips, 14 move bars, 14 report-card tracks, 1 report-card dot strip (100 dots), 4 stacked industry bars, 3 sparks, 3 rulers.
  - The count did not decrease.

## Three-second gate (picture read before text)
- v2_r1:
  - (a) MMFL leads the ranked bars.
  - (b) Delivery dots sit right of the normal band on almost every row, order size is mixed, and SFL is rust (below cost).
  - (c) Three ink dots sit on the report-card strip and none is ringed, so none is ready.
  - Defects: the normal band was too pale, a stale line repeated the honesty line, there was 80 px of dead space, and label sizes were 11 px.
- v2_r2: words 187 (over), and a clipped dot spilled outside its strip at 390.
- v2_r3: the band is darker, rows are taller, and labels are staggered left and right. All three answers read without text. The industry footer wrapped.
- v2_r4 (final): same three answers. Industry: consumer durables and pharma lead with 4 names each. The dip block reads rust "Not working in bumpy markets". Accepted.

## Checker (check_screen command, v2_r1 … v2_r4)
- v2_r4 PASS:
  - windowless, rankBasis, explainers, glyphMeanings, minN and weakReasons: all 0
  - fitsOneViewport: page 1000
  - jargon 0, toggles 0, stamps 0, blueOutsideAct 0, console/page errors 0, duplicates 0
- Two checks FAIL, both from the shared masthead only (same as the accepted DESK, TONIGHT v2 and MARKET v2):
  - min font: 11 px, on the six masthead stage labels
  - overflow390: 22, all at `div.sm-root`
- The COMMAND body has no overflow at 390 (verifier). v2_r1 had 41 overflow hits; the extra ones came from ellipsis spans and a clipped dot, and are fixed.

## verify_command.cjs
Rewritten from brief §7. Final: **45 of 45 PASS** (`design/screens/overhaul/command/v2_interaction_checks.json`). It checks:
- coherence gates
- two-tier headline = effective_state; ribbon 120/40, today outlined
- hero counts equal the payload counts (29 / 3 / 0); hero ≤ 18 words; watch rule exactly once, with the mood
- rows in presence rank order, each with score bar, 3 strips (band + dot), move bar and card track
- report-card dots exactly for graded names; the ready strip has one dot per graded stock (100), with the 3 big-buyer names in ink; ready count line
- industry stacks, each with 2 or more segments
- dipped verdict with the mood, "in this state · last 40 trades", 3 rows with spark and ruler
- explainer is one line of three terms
- 8 drawers, closed, each mounting its v1 component when opened (dip table, wheel, all bars, other setups, groups, market band, values)
- no black bars, pills or tables; blue law
- 179 words; every block has a visual; fits 1000
- a name opens the stock drawer and Esc closes it
- 390: 40 cells, no body overflow
- LAB › Retired mounts the v1 header and bars; no page errors

Fix found by the verifier: inside its drawer the wheel's width observer grew without bound (1970 → 2811 px in 1 s). This was a flex min-width issue. `.c2-drawer { min-width: 0 }` with a fixed scrollbar fixes it (`command-v2.css`).

## tsc / vitest
- `npx tsc --noEmit`: exit 0.
- `npx vitest run --config ux_verify.config.mts`: 50 files, **692 passed**, exit 0 (`design/agent_briefs/_v2_command_vitest.txt`). This includes the 13 new commandV2/plain tests and bluelaw.

## Captures
- `design/screens/overhaul/command/v2_r1..v2_r4_{1600,1600_full,1600_half,390}.png` and `v2_rN_check.json`. The v1 captures r1–r15 are untouched.
- Payloads were re-checked at the end (22:07): presence/setups 16:38, decision_strip 20:47, snipe ledger 20:48. These are unchanged since the start, so v2_r4 reflects the current files. The nightly had not yet rewritten them for 8 Nov.

## Open / risks
- The shared masthead (11 px labels, 390 overflow) is not COMMAND's to fix.
- Lists read "all states (no per-mood data yet)" because presence `state_used` is pooled. The block switches to "in this state" automatically once rows carry a mood.
- 26 of 29 big-buyer names show a dotted (unscored) report-card track. This is honest; it changes when FUNNEL_GRADED scores more names.
- Preview ran on its own bounded ports 5241 (Vite) and 9241 (headless browser) and was stopped at the end. Ports 5197, 8181 and 4173 were not touched.
