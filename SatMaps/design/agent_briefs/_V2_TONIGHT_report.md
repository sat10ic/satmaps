# V2 TONIGHT report (overhaul v2 grammar pass), 8 Nov 2026 21:23–21:50 +05:30

Designer and executor: claude-opus-5-5 (Claude Code). Brief: `design/ux_overhaul/briefs/V2_TONIGHT_2026-11.md` (written before code). Attribution-ID: attr-satmaps-v2-tonight-20261108-001.

## Question
"Tonight, in ten minutes: what does the market say, what works in it, who is on my list, and what do I do at the open?"

## What changed
- `#tonight` now renders `web/src/views/tonight/TonightV2.tsx`. Layout: a band (two-tier mood headline plus a 40 px StateRibbon of 120 sessions), then four blocks in routine order, all visible at once. 1 What does the market say? 2 What works in bumpy markets? 3 Who had big buyers today? 4 What do I do at the open? Three closed drawers sit underneath: Why this state, Engine tonight, Read all values.
- Removed from the face: the black ROUTINE and step bars, the spine, the phase chip row, the lanes table, the verdict pills, the NEXT button, the 5-line explainer paragraph, and repeated row words.
- The v1 five-step routine is kept whole. `TonightScreen` was renamed `TonightRoutineV1` (with an `embedded` prop). `#holdings` still opens it on the holdings step. LAB › Retired renders all five steps through the new `RetiredTonightViews.tsx`, mounted in `views/lab/LabScreen.tsx`.
- New files: `web/src/lib/tonightV2.ts` (pure data functions), `web/src/lib/tonightV2.test.ts` (13 tests), `TonightV2.tsx`, `tonight-v2.css`, `RetiredTonightViews.tsx`.
- Edits:
  - `plain.ts`: append-only. Added `moodVerdictWord`, `TONIGHT_V2_EXPLAIN`.
  - `theme/act.css`: one rule, `[data-act="1"].t2-orders`.
  - `tools/ux_overhaul/verify_tonight.cjs`: rewritten from the manifest.
- Untouched: `views/market`, `views/desk`, `web/tools`, all payloads.

## Data per block (file:field)
| block | data |
|---|---|
| Band | `decision_strip.json state.effective_state` (headline), `state.router` and `tonight_mood.mood` (large-cap tier, today cell), `market_state.json phase.value`, `days_since_flush.value`, `mood_calendar.json sessions[*].mood/router/phase` (ribbon, built by `deskData.buildRibbon`) |
| 1 | `setups.json snipes.sizeMultiplier` plus snipe brake (via `useRegimeEngine`), shown with `regimeSay.sizeWords` and the meter; `decision_strip.state.pct_above_50d` (breadth band); `state.nifty_1m_pct`, `state.smallcap_1m_pct` (two bars) |
| 2 | `decision_strip.lanes[].by_mood[effective mood].{word,number,n,asof}`. Mean and likely range are parsed from the `number` text by `tonightV2.liftOf`. Also `lanes[].tonight_count` and `examples`. Paper dots come from `lane_ledgers.json lanes[F17_LEADER_N10, WASHOUT, EP].{n_frozen,n_unresolvable,n_void,net_r.n,net_r.winPct,first_session}` |
| 3 | `presence.json rows[]` via `lib/tonight.unusualRows` (top 6), `rows[].score` (bar), `exceptionCount` (end label), `counts` (via `unusualCount`) |
| 4 | `decision_strip.sentence.implication` (action line); pins (`lib/mylist`) with `pinModel` (orders, rulers); `positions_copilot.json positions[]` and `guardrails.trade_caps.today` (hover); done days in localStorage |

## Coherence
| rule | file:line (function) | window | min count | printed word |
|---|---|---|---|---|
| one mood definition | `TonightV2.tsx` Band (`tierHeadline(eff)`) | tonight | — | "Mood: bumpy for small and mid caps (choppy)" / "large caps sunny (expanding)" |
| lift bar drawn | `tonightV2.ts` `laneV2` (`proof = n >= N_PROOF`) | studies to 3 Nov (by_mood asof) | 20 | "Works / Being tested in bumpy markets" |
| below the minimum | `TonightV2.tsx` Lanes (`.t2-thin-h`) | same | below 20 | "Not enough proof yet in bumpy markets (fewer than 20 cases)", printed once |
| no contradicting colour | `TonightV2.tsx` LaneRowV2 (green only if `works`) | — | — | green = "Works" only |
| paper strip | `tonightV2.ts` `paperView` | paper since 2 Nov | never a share; counts in the hover | legend "20 dots = all entries" |
| rank basis | `TonightV2.tsx` Unusual (`data-rank-header`) | today | — | "ranked by big-buyer score today" |
| list states its state | Lanes header | "in this state · studies to 3 Nov · paper since 2 Nov · ranked by proof" | — | — |
| explainer | `plain.ts TONIGHT_V2_EXPLAIN` | — | — | 3 terms, one line |

## Counts (before → after)
- Face words (same counter: svg, chart labels, hovers and closed drawers excluded). v1 weather step 252 (measured on the LAB › Retired mount). v2 178 (budget 180). The honesty line (26) is shared chrome and is not counted in either.
- Visuals on the face: v1 had 2 (breadth strip, 10-tick history). v2 has 1 ribbon, 1 size meter, 1 breadth band, 1 large-vs-small bar pair, 2 lift bars with whiskers, 3 paper dot strips, 5 square counts, 3 hatched no-proof tracks, 6 ranked bars and 1 done strip. Every block carries at least one visual.

## Three-second gate (picture read before text)
- v2_r1: mood bumpy, ribbon readable. Defect: the EP lane (56 cases) sat in the no-proof group, because the parser missed its "lift +1.38" phrasing. Names were clipped and the face had 285 words. Rejected.
- v2_r2: EP bar present. Defect: EP's longer ink bar sat above the green IPO bar, so it read as "better". Re-sorted so Works rows come first. Dots were too small.
- v2_r3: all four answers visible: (a) bumpy, with stormy cells recently; (b) one green "Works" lane, one "Being tested"; (c) six ranked big-buyer bars; (d) "Favour liquid pullback reclaims; skip small-cap breakouts. 0 orders for the open". One name was clipped.
- v2_r4 (final): same four answers, names wrap and visuals are larger. Accepted.

## Checker (check_screen tonight, v1 r19 → v2_r1 … v2_r4)
- v2_r1 to v2_r4: these all PASS in every round:
  - windowless, rankBasis, explainers, glyphMeanings, minN and weakReasons: 0
  - fitsOneViewport: page 1000
  - jargon 0, toggles 0, stamps 0, blueOutsideAct 0, console/page errors 0, duplicates 0
- Two checks FAIL, both from the shared masthead only (same as the accepted DESK r5):
  - min font: 11 px, on the six masthead stage labels
  - overflow390: 22, all inside `div.sm-root` (the masthead)
- The TONIGHT body has no horizontal overflow at 390 (checked by the verifier).

## verify_tonight.cjs
Rewritten from the brief's §7 manifest. Final run: 41 of 41 PASS. Output: `design/screens/overhaul/tonight/v2_interaction_checks.json`. The checks cover:
- coherence gates
- the two-tier headline matches `effective_state`
- ribbon: 120 cells at 1600 and 40 at 390, 40 px tall, today outlined
- four blocks in order, each headed by a question
- meter, breadth band and caps bars
- bar drawn exactly when n ≥ 20; "Not enough proof yet" printed once; 20-dot paper strips; green only where the verdict is Works
- the "in this state" window line and the rank basis
- 20-dot done strip; three closed drawers (forward paper and four teacher counts kept)
- no black bars, pills or tables; blue law
- 178 words or fewer; every block has a visual; fits 1000
- a lane name opens the overlay; n/N moves the block focus
- no overflow at 390; `#holdings` still opens the v1 holdings step; no page errors

## tsc / vitest
- `npx tsc --noEmit`: exit 0.
- Full `npx vitest run` (ux_verify config): 48 files, 668 tests passed (`design/agent_briefs/_v2_tonight_vitest.txt`). That run was before the final CSS-only edits. The targeted re-run afterwards (tonightV2, plain, bluelaw, views/tonight) passed 198 of 198 (`_v2_tonight_vitest_targeted.txt`).

## Captures
- `design/screens/overhaul/tonight/v2_r1..v2_r4_{1600,1600_full,1600_half,390}.png`, `v2_rN_check.json`, `v2_step_keys_1600.png`.
- v1 captures are untouched. They were produced as checker rounds 201–204 and renamed to v2_r1–v2_r4.

## Not done (with reasons)
- **Paper outcome strip.** The visual standard asks for "last 20 trades, wins ink, losses rust". The ledgers carry counts, not the order of entries, and there are no resolved fills yet. The strip is therefore a 20-dot waffle of all entries: open versus could not score. It will show won/lost dots once `net_r.n > 0`.
- **IPO and Unusual-buying lanes have no paper ledger.** Each shows a dashed line, with the reason in the hover.
- **Ribbon history is large-cap mood only.** Small and mid history is not recorded in `mood_calendar`. The legend says "large-cap mood".
- **Shared masthead.** The 11 px labels and the 390 overflow are not fixed here; the masthead is shared by every screen.
- **Owner sign-off.** Not done. The spec row records the orchestrator gate only.
- **Name changes on the face.**
  - Lanes show 2 names, not 3. All names are in the row hover.
  - Unusual rows dropped their reason phrase from the face (it is in the hover), to fit the 180-word budget.
  - The trade cap shows on the face only when above 0 (it is in the hover otherwise).

## Premises found wrong
- v1 TONIGHT printed "Mood: sunny (expanding)", which is the large-cap router mood. The tradable state is `effective_state` CHOPPY. v2 prints both tiers, effective state first.
- `by_mood` uses two text phrasings ("at D20 +x" and "lift +x"). `deskData.parseMeanCi` reads only the first, so the DESK shows the EP lane as "Not enough proof yet" although it has 56 cases. `tonightV2.liftOf` reads both. DESK not edited (out of scope).
- The MARKET executor's in-progress edits briefly broke the shared app bundle (missing export `calendarShort`), which made one verifier run time out. The re-run was clean.
- Process incident (mine): a PowerShell .NET write with a relative path created an empty `koreanguy/tonight-v2.css` at the repo root. I deleted it right away and made all later CSS edits with the Edit tool.
- Preview: Vite on 5233 and headless browser on CDP 9233 both ran through bounded_run and were stopped by me. Ports 5197, 8181 and 4173 were not touched. No .env or token file was read.
