# UX overhaul v2 step 2: DESK report (executor: Haiku 5.5, 8 Nov 2026)

Markers: Certain unless marked `Likely:` / `Unverified:`.

## 1. What changed
- New route `#desk`, first in the nav (routine group) and the default landing for an empty or unknown hash. `#tonight` and every other route are unchanged and reachable. Edits: `web/src/lib/routes.ts`, `web/src/components/nav/MastNav.tsx`, `web/src/App.tsx`.
- New files: `web/src/views/desk/DeskScreen.tsx` (screen plus the five blocks as components), `web/src/views/desk/desk.css`, `web/src/components/StateRibbon.tsx` + `state-ribbon.css` (reusable), `web/src/lib/deskData.ts` (all payload-to-row logic), `web/src/lib/deskData.test.ts` (17 tests), `tools/ux_overhaul/verify_desk.cjs` (element manifest).
- `web/src/theme/act.css`: one rule, the Copy order button under `[data-act="1"]`. The desk root and block 4 carry `data-act="1"`. No other blue on the desk.
- No existing screen body changed; no payload file, `web/tools`, or `.env` touched.

## 2. Data per block (file:field)
| Block | Hero | Fields |
|---|---|---|
| 1 Where is the market | 120-session ribbon (today outlined, phase stripe, tick on router change) | `mood_calendar.json:sessions[date].mood/router/phase` (history), `decision_strip.json:tonight_mood.mood` (today), `decision_strip.json:state.effective_state` and `state.router` (headline), `market_state.json:backdrop_sentence`, `transitions.median_run_sessions`, `transitions.p_holds`, `absorption.pc1_share_20d`, `absorption.tercile_label`, `days_since_flush.value` |
| 2 What works | bars with CI whisker on -1..+1 | `decision_strip.json:lanes[].by_mood[bumpy].n / insufficient / number`; `lanes[].tonight_count`; `snipe_ledger_summary.json:byMood.bumpy.last40.n / meanR / ci95 / insufficient` (the one per-mood R ledger) |
| 3 Who qualifies | beeswarm 0-100 + top-8 list | `setups.json:stocks[s].graded.score_0_100 / base / nature / readiness / presence`, `stocks[s].th`, `totals.ready`, `readyAll`, `deskBoard`; `presence.json:rows[].tier` (filled dots) |
| 4 How much | size dial + Copy order | `setups.json:snipes.sizeMultiplier`, `snipe_ledger_summary.json:brake`, `lab_provenance.json:lanes[MANAS:MANAS_MA_PULLBACK].maturity`, `deskBoard[0]` (pivot, stop, setupType, rr); base 2% is a printed assumption |
| 5 What do I hold | "0 open trades" + exit lines | `positions_copilot.json:positions` (status NO_POSITIONS); exit rule `web/tools/lanes.py:124` (WASHOUT X5), otherwise "not in any payload" |

Parsing: `n` and `insufficient` are read from fields. CI is not a field in `by_mood`; it is parsed from the `number` string and is the only text-parsed value (`deskData.parseMeanCi`).

## 3. Coherence table (desk vs comp round 4)
| Item | Comp r4 | Desk r5 |
|---|---|---|
| Headline two tiers | yes | yes, from `effective_state` and `router` |
| Ribbon source | market_state_history_asof.jsonl | mood_calendar.json (browser-reachable) |
| Lane rows | decision_strip evidence_number | by_mood[bumpy] fields; grey line when absent |
| Coach rows | pooled R | one grey line (no by_mood) |
| Beeswarm | yes | yes, filled = PRESENT/IGNITED |
| Size | 2% x mood x pilot x brake | same; percents, no "x0.5" token |
| Blue | comp button disabled | enabled, copies text only |

## 4. Words and visuals (approximate, not measured)
Textdensity checker not built yet, so no measured count. Block 1: one headline pair, two sentences, one note line, one holdLine. Block 2: one answer line, six bar rows, one coach line. Block 3: one answer line, one swarm, eight rows, one note. Block 4: one size line, one assumption line, dial, one order line. Block 5: one answer line, five exit lines. Visuals: 1 ribbon, 1 gauge, 6 bar rows, 1 swarm, 8 score bars, 1 dial.

## 5. Gate (answered from the r5_1600.png capture before reading text)
- "Where is the market, and is anything working here?" Market is bumpy for small and mid caps, sunny for large caps. Of six rows only one shows green in bumpy (IPO shallow-narrow); the rest are grey.
- "Who is ready tonight?" 27 names are ready; the top eight score 60 or more; PTCIL is the top desk candidate.
- Gate outcome: passes on the two questions. The grey majority in block 2 is honest (n below 20), not a defect.

## 6. Checker r0 -> r5
- r0 = old default landing `#tonight`, captured with `check_screen.cjs tonight --round 0`, copied to `design/screens/overhaul/desk/r0_*`.
- r1: windowless 3, fitsOneViewport 1428, jargon 8, min font 10px, overflow390 8.
- r2: windowless 0, fits 1458, jargon 0.
- r3: fits 1126, duplicates 4 (duplicate open link, fixed), overflow390 22.
- r5 (final): windowless 0, rankBasis 0, explainers 0, glyphMeanings 0, minN 0, weakReasons 0, fitsOneViewport 1000 (PASS), jargon 0, toggles 0, stamps 0, blueOutsideAct 0, console/page errors 0, duplicates 0.
- r5 remaining FAIL lines are the shared masthead only: min font 11px on the six nav stage labels (6 items), and overflow390 on `div.sm-root` (22 elements inside the masthead). The brief allows the shared masthead to overflow; the desk body has no overflow. Not fixed here, since the masthead is shared by every screen.

## 7. verify_desk.cjs
Ran with `--base http://127.0.0.1:5210`: 29 of 29 PASS at 1600 and 390 (five blocks in order, one open link each, the five drill-down targets, headline both tiers, 120 ribbon cells at 1600 and 40 at 390, today outlined, lane rows or grey line, swarm dots, 8 top rows, size sentence, Copy order blue, blue only on Copy order outside the masthead, holdings line, 1600 height <= 1000).

## 8. tsc / vitest
- `npx tsc --noEmit`: exit 0 (run twice, final after all edits).
- `npx vitest run`: first full run 646 passed, 2 failed (both in `lists.test.tsx`, the route default that this step intentionally changed). Fixed the two expectations (desk first, desk default). Re-ran `lists.test.tsx` (12/12), `deskData.test.ts` + `bluelaw.test.ts` (17/17). Full suite not re-run after that fix (about 105 s); Likely green.

## 9. Captures
`design/screens/overhaul/desk/r0_1600.png`, `r0_390.png`, `r1_*`, `r2_*`, `r3_*`, `r4_*`, `r5_1600.png`, `r5_1600_full.png`, `r5_1600_half.png`, `r5_390.png`, `*_check.json`.

## 10. Not done
- Textdensity and visualsOnFace counts (checker gates from the visual standard) not built or measured.
- Beeswarm is my own code; the SETUPS r13 graded strip was not reused.
- Theme chips show up to four ready themes as plain text, not as chips with a ready-name rule beyond that.
- Open links go to MARKET, LAB, SETUPS, COMMAND, HOLDINGS through `onNav`. Not checked in the browser beyond the manifest.
- Block 2 coach rows and per-mood conditioning for every lane are not in any payload; no fix possible in this step (data layer, `web/tools`, not touched).
- Effective and large-cap mood fields in `mood_calendar.json.tonight_session` are not present yet; the desk reads `decision_strip.tonight_mood` instead.
- Masthead 11px labels and overflow are shared (see section 6).
- Preview server on 5210 started and stopped by me (bounded_run); ports 5197, 8181, 4173 not touched.

## 11. Premises found wrong
- Brief: CI is a field in `by_mood`. Not true: only `n`, `insufficient`, `number`, `word`, `asof` exist. CI is parsed from text.
- Brief: `by_mood` values are on the -1R..+1R axis. Not true: lane values are ADR lift vs random (D20), not R. Drawn on the same axis, labelled "lift vs random, not R". Only the snipe ledger byMood is R.
- Brief: `mood_calendar.tonight_session` has mood/basis/effective_mood/large_cap_mood. Only `tonight_session` (date) exists; the calendar row for 6 Nov has mood null, so today's mood comes from `decision_strip.tonight_mood`.
- Brief: coach rows from by_mood. Coaches have no by_mood; drawn as one grey line.
- Brief: holdings payload. `positions_copilot.json` exists with status NO_POSITIONS, so "0 open trades" is from that file.
- Process incident: three desk files were double-encoded by one PowerShell read/write (cp1252 round-trip) and repaired with a byte-level fix; verified no mojibake remains in the desk sources. Future PowerShell edits must use `-Encoding utf8` on read as well as write.

## 12. Risks
- The desk is the new default landing; the owner can return with `#tonight`. Route tests changed to match.
- Bar values are not R in five of six rows; the axis label says so, but a reader may still compare them to R.
- Copy order is a text copy of a candidate with a 0.25% size on an EXPERIMENTAL-pilot lane; it is not advice and the button places no order.
