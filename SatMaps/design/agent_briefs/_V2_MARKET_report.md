# V2 MARKET — executor report (overhaul v2 grammar pass)

Model: Opus 5.5 (claude-opus-5-5), designer + executor, 8 Nov 2026 21:23–21:50 IST. Attribution-ID: attr-satmaps-v2-market-20261108-001
Brief: `design/ux_overhaul/briefs/V2_MARKET_2026-11.md` (question, kill list, encodings, wireframe, ledger, manifest, word budget, coherence; §6a = build changes).
Markers: Certain / `Likely:` / `Assumption:` / `Unverified:`.

## The question
"Where is the market, and is it getting better or worse?" Gate: from the picture alone, can a beginner say (a) the mood for small/mid and large caps, (b) whether more stocks rise or fall than usual, (c) whether the mood will hold, (d) who leads?

## What changed (Certain, files)
- New: `web/src/views/market/MarketV2Face.tsx` (face), `marketV2Data.ts` (pure data layer), `market-v2.css`; `web/src/lib/plainMarketV2.test.ts` (10 tests).
- `web/src/lib/plain.ts`: appended only — `MARKET_GAUGE_LABEL`, `marketGaugeWord`, `herdWord`, `holdOddsWord`, `MARKET_V2_EXPLAIN`. No existing export touched.
- `web/src/views/market/MarketScreen.tsx`: the face is `MarketV2Face`; the v1 StateCard, FlowPanel, gauges, StockBehaviour, river, engine block, index chart, breadth charts, 30-session table, move panels and Learn all moved into seven closed "Read more" drawers, code unchanged. Footer → one line, full disclaimer in hover. Setups-drawer verdict caption → hover on its summary.
- `tools/ux_overhaul/verify_market.cjs`: rewritten from the manifest (v1 runtime verifier superseded).
- Not touched: `views/tonight/**`, `views/desk/**`, `web/tools`, payloads, ports 5197/8181/4173. Own preview on 5231 via `bounded_run.py`, stopped (port free).

## Data per block (file:field)
| block | picture | data |
|---|---|---|
| B0 headline + ribbon | two-tier sentence, StateRibbon 120 (40 at 390) | decision_strip.json state.effective_state / small_mid_state; market_state.json router.state, phase, days_since_flush; mood_calendar.json sessions[d] |
| B1 backdrop | seven-cell strip, tone = tailwind / neutral / headwind, L1 band | market_state.json backdrop.L0–L5 (L5 word null, L6 absent → hatched "not built yet") |
| B2 hero river | rose above / fell below per session, mood background, above-50-day line on its usual band, last-10 bracket | monitor.json hist.d/adv/dec/a50, bands.a50; mood_calendar.json |
| B3 hold | three dots, area = chance it holds at 5/10/20 | market_state.json transitions.p_holds, median_run_sessions, n_runs |
| B4 nine readings | nine mini band-strips | market_state.json via polyEngine.stateVector (vix, breadth 20/50/200, dispersion, thrust, fii, hurst) + absorption.pc1_share_20d / tercile_cuts_pct / tercile_label (herd) |
| B5 behaviour | one grey line | market_state.json vol, stop_trust (null) |
| B6 sectors | 12 × 30 heat strip, ranked by latest | monitor.json secHeat |
| B7 industries | ranked bars top 5 / bottom 5 (unmapped dropped → 9) | market_state.json groups.20d top/bottom, groups.5d in hover |
| B8 who is buying | 4 small multiples | flow_panel.json positioning.sparkline, cash.daily_series, cap_spread.tiers, blocks.net_by_turnover_tier_cr |
| B9 calendar | one line | market_state.json calendar.*; freshness.json special_session |

## Coherence table
| rule | file:line | window | min count | printed word |
|---|---|---|---|---|
| 1 breadth: one list per reading, other labelled | MarketV2Face.tsx River (h2 hover, "wider list" svg label); Gauges "Above 50-day" = 785 list (explainer) | today / 120 sessions | — | "wider list" |
| 1 moving together: one definition | MarketV2Face.tsx Gauges (corr replaced by absorption herd) | 20 sessions vs history | — | "Moving as a herd: normal" |
| 1 mood: two tiers | MarketV2Face.tsx header (tierHeadline ×2); ribbon hover "large-cap mood" | 120 sessions | — | "for small and mid caps" / "large caps" |
| 2 window on every number | river h2 "last 10 sessions"; captions "60 / 4 / 20 sessions"; sectors "30 sessions"; industries "20 sessions" | as printed | — | — |
| 3 shares n ≥ 5 | MarketV2Face.tsx Industries `data-share data-n`; marketV2Data.ts MIN_SHARE_N; sectors n<5 → blank cells | 20 sessions | 5 | "n too small" |
| 4 rank basis | Sectors / Industries h2 `data-rank-header` | — | — | "ranked by share above the 50-day today" / "ranked by share up over 20 sessions" |
| 6 explainer | MarketScreen.tsx `.coherence-explainer` = plain.ts MARKET_V2_EXPLAIN | — | — | nerves, above 50-day (breadth) |
| evidence n < 20 | MarketV2Face.tsx Hold (MIN_PROOF_N) | history since 2011 (125 runs) | 20 | "Not enough proof yet" (not triggered: 125) |

## Counts before → after
- Words on the 1600 face (verify counter, svg + chart labels + closed drawers excluded): v1 not measured by this counter (`Unverified:` ≈ 300 from the r10 capture); v2 r1 306 → r2 236 → r3–r6 176/177. Strict count including backdrop and reading tiles ≈ 231.
- Visuals on the face: v1 ≈ 6 (nerves band, river, wider-list line, FII spark, cap-spread bar, block bars); v2 = 8 picture blocks + 4 money multiples + 9 reading bands + 1 backdrop band.

## Three-second gate per round (picture read before text)
- r1: mood and leaders readable; sector strip all rust (no leader pops); money labels collide; drawer pills still boxed. Redesign.
- r2/r3: collisions fixed; sectors still all rust → (d) fails. Redesign shading.
- r4: (a) ribbon + headline yes, (b) river + band yes, (c) shrinking dots yes, (d) Financials darkest row, Autos top bar — yes.
- r5/r6: "moving together" contradiction removed (herd in the row), river states the last-10 direction (8 of 10 rose) with a bracket: all four yes.

## Checker r0 → r6 (`check_screen.cjs market`, captures renamed v2_r*)
r0 (v1 baseline on 5231): all pass. r1: explainers 1 (breadth), overflow390 17. r2: overflow390 11. r3–r6: every check PASS (windowless 0, rankBasis 0, explainers 0, minN 0, jargon 0, toggles 0, stamps 0, blue 0, errors 0, duplicates 0, overflow390 0, fitsOneViewport page 1000 / end 973).

## Verify, tsc, vitest
- `node tools/ux_overhaul/verify_market.cjs --base http://127.0.0.1:5231`: 54/54 PASS (`design/agent_briefs/_v2_market_verify.txt`). All seven drawers opened by script with content and 0 console/page errors.
- `npx tsc --noEmit`: 0 errors (an earlier run showed 2 errors in `views/tonight/TonightV2.tsx`, the other executor's in-progress file; gone on rerun).
- `npx vitest run`: 48 files, 668 tests pass, including bluelaw and plainMarketV2.

## Captures
`design/screens/overhaul/market/v2_r0…v2_r6_{1600,1600_full,1600_half,390}.png` + `_check.json`. Final: `v2_r6_1600.png`, `v2_r6_390.png`. v1 r0–r10 untouched.

## Not done (with reasons)
- L6/L7 backdrop: absent from market_state (hatched "not built yet"); L5 word null (per-company).
- Small/mid mood history and small/mid transition odds: not in any payload; ribbon and hold dots are large-cap basis, labelled.
- Jumpiness (GARCH) and stop reliability: payload null → one grey line.
- 60-session "play" motion on the river: not built (time spent on gate fixes).
- Dark-theme check of the new face: not captured. `Unverified:`.
- Word budget meets 180 only with backdrop and reading tiles counted as chart labels (amendment 19:50 reading); strict count ≈ 231.

## Premises found wrong
- v1 face printed "Mood: sunny (expanding)" (large caps) while the tool trades small/mid, which is choppy tonight. Fixed: the two-tier headline.
- `transitions` odds are for the router state (EXPANDING|BOUNCE), not the effective small/mid state the DESK's hold line names with the bumpy word (`views/desk/DeskScreen.tsx:123`). MARKET labels it "(large-cap state)". DESK not edited (out of scope).
- `stateVector` "Stocks moving together" is a fixed 0–100 scale of the pairwise correlation, not against its own normal, and disagreed with absorption's terciles.
- The Muhurat special-session flag lives in `freshness.json`, not `market_state.calendar`, and the nightly rewrote it out during the run.
