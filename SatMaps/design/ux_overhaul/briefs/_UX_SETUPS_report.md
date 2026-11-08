# UX overhaul brief 4 (v2 polymorphic): SETUPS report

Executor: claude-haiku-5-5 (Haiku 5.5). Attribution-ID: attr-satmaps-ux-setups-20261108-001.
Status: executor evidence, not owner sign-off. Two brief targets are NOT met (fits one viewport; the 3-second "why" test). See Not done.

## Answer line
Certain: the screen now answers "16 setups are ready tonight; 8 are on the desk", and all 8 desk names sit under the Manas column (2 shown, 6 behind WATCH NEXT). Umang, Sakata/Homma and Chhirag show "No name on the desk tonight" with their teacher checks and fired counts.

## Step 0 inventory (appended before change)
Brief said "inventory section 10 (lines 901-946)" of the spec. `design/ux_overhaul/UI_OVERHAUL_SPEC_2026-11-08.md` has 149 lines; those lines do not exist there (Unverified: the section lives in another file). Inventory taken from the code instead:

| Component | Ids (SU.*) | State after this round |
|---|---|---|
| focus.tsx FocusCard | SU.focus.* | Not imported by SETUPS face. Still used by TODAY. |
| advisor.tsx PiNote, ChartNote | SU.adv.* | In card "Why" drawer and WATCH NEXT cards. |
| SinceOutcome.tsx | SU.since.* | Drawer "After the trigger" (unchanged). |
| ThemeMatrixView.tsx | SU.matrix.* | Drawer "Where the setups are" (unchanged). |
| GateFunnelBar | SU.gf.* | Removed from SETUPS face; component file untouched. Replaced by SetupFunnel. |
| SetupEdgeMatrix | SU.sem.* | Removed from SETUPS face (unused). |
| SetupEdgeChart | SU.sec.* | Drawer "Which setup types work in this market". |
| GateChips.tsx | SU.gate.* | "Why" drawer and WATCH NEXT cards. |
| rowChips.tsx (PeRowChipsLive) | SU.rc.* | WATCH NEXT cards only. |

## Ledger (new place)
| ids | new place |
|---|---|
| SU.hon / SU.footer | Shared HonestyLine; footer unchanged (its 11px text is the one below-12px item, see checks). |
| SU.banner.* | Hero headline + StateCard hover ("Legacy verdict: ..."). |
| SU.tile.* / SU.gatefunnel / SU.gf.* | SetupFunnel (741, 100, 27, 16, 8) + one sentence on triggers with window. |
| SU.onpage / SU.learn | Drawer "What these setups mean". |
| SU.p8.edge / SU.sec.* / SU.sem.* | Drawer "Which setup types work in this market". |
| SU.p1.desk / SU.card.* / SU.focus.* / SU.adv.* / SU.gate.* / SU.rc.* | Four coach columns, desk cards, "Why" drawer. |
| SU.p6.since ... SU.stock.drawer | Drawers unchanged in data. |

## Coherence (addendum rules 1-7, screen view)
| Rule | Result on SETUPS |
|---|---|
| 1 one definition | Strength in fallback facts reads "strength N of 100" (Likely: should read "stronger than N of 100 over 3 months"; not fixed). |
| 2 every number has a window | Trigger sentence: "over 15 sessions". Teacher rows: "fired N on 6 Nov". Checker windowless = 0. |
| 3 min-n on shares | No share bars on the face. Drawer SetupEdgeChart keeps "too few" hatching (existing). minN = 0. |
| 4 rank basis on lists | Board header: "ranked by graded score · 8 names"; fallback text "ranked by the older rules (graded score shadow)". rankBasis = 0. |
| 5 weak top-five reason | Top-5 cards with a weak sub-score print "ranked by graded score; big buyers none". Verifier PASS. |
| 6 inline explainers | Hero explainer line ("ready = ... score = ..."). Checker explainers gate counts 0, but only because coherence_checks.cjs has no vocabulary for this route (not edited, out of brief). |
| 7 no contradicting markers | No ◆ on the face; PASS. |
| Addendum: verdict words with mood | Coach headers: "Tested across all moods (3 of 4 types measured)" / "Not enough proof in any mood yet (0 of 5 types measured)". |
| Addendum: no PASS 4/4 stamp | Stamp removed; legacy verdict word moved to StateCard hover. |
| Addendum: author register | "Mood: sunny (expanding)", "/100 report card", four coaches named as in the brief. |

## Polymorphic (fields in payload vs screen)
Rendered (payload read live, 2026-11-06 session):
- deskBoard[].graded: score_0_100 (64, 64 on the two shown), base/nature/readiness/presence as words plus bars, presence_state, not_covered (in Why), graded_rank (sort), rescued_by_graded (chip path; false for all 8 tonight, so the chip is unit-tested only).
- market_state.json backdrop_sentence: StateCard line. deskBoard[].backdrop: card backdrop line (L0-L6; L7 null omitted).
- stocks[sym].plan: BUY AT (pivot), WRONG BELOW (stop, % below buy), FIRST SELL POINT (target). Verifier checks buy-at equals plan pivot.
- setupTypeEdge[].state_used: all 12 rows are "pooled", so coach and type verdicts read "Tested across all moods". No in-state word ("works in choppy markets") can render because the payload has no in-state cell.
- teachers.json: fired counts for the six ledger setups from diagnostics: SVRO 0, San-po 0, Recursion 22, Spurt 3, Dalton 3-to-1 22, Momentum burst 0 (session 2026-11-06).

Fell back / not available:
- graded missing: all 100 stocks carry graded, so the older-rules fallback (trend, strength, constructive facts plus "scored by the older rules") is unit-tested only.
- stocks[sym].graded present but rescued_by_graded false on all 8 desk names.
- top-level graded_rank: not in payload; per-row graded_rank used.
- L7: null in payload, omitted.

Certain: all 8 desk names show presence "none" because presence_state is "absent_from_presence_list" for each. The face says "big buyers none", which reads as a measured zero. Likely: owner should see "not on the presence list" instead; not changed this round.

## 3-second gate
What a reader sees in 3 seconds, before reading any sentence: a large headline block on the left; five boxes in a row on the right (741, 100, 27, 16, 8); four column headers; the left column full of cards; three columns that are nearly empty.
- Which setups are ready tonight: yes (the 16 and 8 numbers).
- By which coach: yes (the left column, Manas, is the only populated one).
- Why: no. The why lives in each card's sub-bars and words, which needs reading. A ranked strip of graded bars would answer it at a glance; this is the owner-facing gap.
Gate verdict: PARTIAL. Redesign owed before sign-off: a ranked graded-score strip for the 8 desk names. Not built this round (see Not done).

## Checks (final round 8, 1600 desktop and 390)
| CHECK | VALUE | RESULT |
|---|---|---|
| windowless | 0 | PASS |
| rankBasis | 0 | PASS |
| explainers | 0 | PASS (vacuous; see Coherence rule 6) |
| glyphMeanings | 0 | PASS |
| minN | 0 | PASS |
| weakReasons | 0 | PASS |
| fitsOneViewport | page 1097 (limit 1000) | FAIL |
| jargonHits | 1 ("bounce" in the state line) | FAIL (plain phase word; the README asks for justification: it is the engine's plain phase name shared with COMMAND) |
| toggles NEW/CLASSIC | 0 | PASS |
| stamps | 0 | PASS |
| min font / <12 / <13 | 11px / 1 / 91 | FAIL (the one 11px item is the shared footer, unchanged per brief) |
| blueOutsideAct | 0 | PASS |
| console / page errors | 0 / 0 | PASS |
| overflow390 | 0 | PASS |
| duplicates | 3 | FAIL (repeated labels "FIRST SELL POINT" x2, "/100 report card" x2, and the same true reason on two cards) |

Verifier (`tools/ux_overhaul/verify_setups.cjs`): 52 of 52 PASS. Covers the hero and funnel against payload, four coach columns with mood words, card counts per coach, levels against plan, graded bars, weak-reason rule, every drawer open and close, All-setups modal, card drawer, Why drawer, 390/768 overflow, no runtime errors.

Tests: `vitest` on `src/views/setups` and `src/lib/plain.test.ts`: 135 of 135 pass (2 files, including new `setupsFace.test.tsx`). `tsc --noEmit`: no errors.

## Files changed
- `web/src/lib/plain.ts`: COACHES, coachOf, TEACHER_TYPE, TEACHER_PLAIN, teacherName, subWord, triggerSentence, rankBasisWords, deskHeadline, coachVerdict, SETUPS_EXPLAIN.
- `web/src/views/setups/EngineBoard.tsx` (new): SetupFunnel, SubBars, DeskCard, CoachColumn, weakReasonOf.
- `web/src/views/setups/SetupsScreen.tsx`: hero, funnel, four columns, drawer bar; old panels kept as drawer bodies; chart options unchanged.
- `web/src/views/setups/setups.css`: new classes appended; old classes unchanged.
- `web/src/views/setups/setupsFace.test.tsx` (new).
- `tools/ux_overhaul/verify_setups.cjs` (new).
- Captures: `design/screens/overhaul/setups/r0..r8_*` (r0 is the before baseline), `interaction_checks.json`, `_ux_setups_tsc.txt`, `_ux_setups_vitest.txt`.

## Not done
- fitsOneViewport: 1097 px against 1000. The Manas column (two cards, teacher line, "+6 more") is tallest; the drawer bar sits below it.
- 3-second "why": ranked graded strip not built.
- Coherence explainer vocabulary for route `setups` not added (coherence_checks.cjs out of brief scope).
- Fallback facts still say "strength N of 100" (Likely: should say "stronger than N of 100 over 3 months").
- Presence "none" vs "not on the presence list" (see Polymorphic).
- The six ledger setups appear only as named rows with fired counts inside their coach column; they have no card and no drawer of their own.
- Owner re-sign not requested. Nothing committed (no git action in this round).

Risks: the desk is entirely one coach tonight, so the four-column layout reads mostly empty; a single-coach day may look like a bug to the owner. The "liquid and sane" hover ("₹5 Cr a day; stop inside the wide band") is an Assumption: tell me if the gate definition differs. "bounce" stays on the face as the engine's phase word.
