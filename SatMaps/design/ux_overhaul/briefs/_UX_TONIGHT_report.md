# TONIGHT / HOLDINGS UX overhaul completion report

Attribution-ID: attr-satmaps-ux-tonight-20261108-001

Implemented the beginner-language overhaul with every inventory group assigned below. Production build and TypeScript pass; 117 requested targeted tests and 48 related shared-component tests pass. All 27 browser interaction checks pass. The only residual checker hit is the explicitly requested plain word “bounce”; it is justified below, not suppressed.

## Final checker tables — round 13

The checker reports against the actual 6 Nov close data at the existing http://127.0.0.1:5197 server. These are measured results, including its one raw FAIL.

| Check | TONIGHT value / result | HOLDINGS value / result |
|---|---|---|
| fitsOneViewport | 1000 px / PASS | 1000 px / PASS |
| jargonHits | 1 / FAIL | 0 / PASS |
| toggles NEW/CLASSIC | 0 / PASS | 0 / PASS |
| stamps | 0 / PASS | 0 / PASS |
| min font / below 12 / below 13 | 12 px / 0 / 10 / PASS | 12 px / 0 / 6 / PASS |
| blueOutsideAct | 0 / PASS | 0 / PASS |
| console / page errors | 0 / 0 / PASS | 0 / 0 / PASS |
| overflow390 | 0 / PASS | 0 / PASS |
| duplicates | 0 / PASS | 0 / PASS |

The ten TONIGHT elements below 13 px are six 12 px monospaced navigation-stage labels and four 12 px monospaced strip-axis numbers. HOLDINGS has only the six stage labels. Essential prose is at least 13 px; the main hero is 24 px, the size action 18 px, and step title/count 16 px. Mobile SVG axis text is compensated for viewBox scaling. There are zero 390 px overflow offenders, including clipped-by-design offenders: none need an exception.

Residual jargon: `bounce` in the four-word phase row, selector `.state-card .tn-phase .is-now .hover-term`. Brief B explicitly requires “sell-off · bounce · recovering · normal”; the regex also flags this ordinary English word. It is retained to meet the specified phase vocabulary. HOLDINGS has no residual hits.

Checker changes are recorded in tools/ux_overhaul/README.md: brand/active-nav identity whitelist, tooltip descendants excluded from stamps, repeated verdict word pills excluded from duplicate-sentence detection, optional CDP connection for separate bounded browser/driver commands. The jargon regex is unchanged.

## Datapoint ledger

Every row has a destination and a concrete rendering reference. Source data and trading calculations were not rewritten.

| Inventory id(s) | Confirmed new place / rendering reference |
|---|---|
| TN.spine.* , TN.count.trades | Rail answers, five navigation steps and trade count retained; plain weather summary and raw headline title. `web/src/views/tonight/TonightView.tsx:238` (`<aside className="tn-spine"`); `web/src/views/tonight/TonightView.tsx:250` (`<div className="tn-count"`) |
| TN.head.title / TN.head.of | Same words and step count, 16 px. `web/src/views/tonight/TonightView.tsx:255` (`<header className="tn-h">`) |
| TN.ans (all steps) | Same source data; weather uses the plain sentence. `web/src/views/tonight/TonightView.tsx:216` (`const wAns =`); `web/src/views/tonight/TonightView.tsx:257` (`className="tn-ans"`) |
| TN.footer.keys / next | Same keyboard hints and next-step buttons. `web/src/views/tonight/TonightView.tsx:264` (`<footer className="tn-f">`) |
| TN.W.gauge (+ .none) | Same rounded breadth number drives the strip dot; unavailable state retained. Gauge code remains defined but unmounted. `web/src/components/StateCard.tsx:6` (`const n = breadthInt`); `web/src/components/StateCard.tsx:16` (`<circle cx=`); `web/src/views/tonight/TonightView.tsx:56` (`export function BreadthGauge`) |
| TN.W.breadthLine | Weak/mixed/strong word; 40/60 definitions in its focusable hover. `web/src/components/StateCard.tsx:12` (`<div className="state-reading">`) |
| TN.W.phase.strip | sell-off / bounce / recovering / normal; current phase marked, original engine labels in hover. `web/src/components/StateCard.tsx:22` (`<ol className="tn-phase">`) |
| TN.W.legacy.label | Original legacy caption retained only in the history hover. `web/src/components/StateCard.tsx:19` (`Legacy dip-buy timeline`) |
| TN.W.phase.hist | Same phaseHistory data, heights 26/19/12/5, hatched missing ticks and date/phase hover; caption last 10 sessions. `web/src/components/StateCard.tsx:7` (`const heights:`); `web/src/components/StateCard.tsx:20` (`<span className="tn-hist">`) |
| TN.W.brake | 18 px sizeWord line; original brake reason in hover, unavailable breadth does not reassure about size. `web/src/views/tonight/TonightView.tsx:102` (`className="tn-brake"`); `web/src/lib/plain.ts:17` (`export function sizeWord`) |
| TN.W.tonight | Original sentence retained at 16 px. `web/src/views/tonight/TonightView.tsx:104` (`<div className="tn-tonight">`) |
| TN.W.engine | Engine tonight drawer; original teacher bars/counts retained, caption says being tested. `web/src/views/tonight/DecisionStrip.tsx:89` (`<summary>Engine tonight</summary>`); `web/src/components/pe/PeLinks.tsx:109` (`m.columns.map((c) => <a`) |
| TN.W.decision (sentence header/numbers/implication/why/context/forward paper) | All source text and why evidence/source paths in Why this state; context link and full forward-paper text retained. `web/src/views/tonight/DecisionStrip.tsx:83` (`<summary>Why this state</summary>`); `web/src/views/tonight/DecisionStrip.tsx:86` (`<a href="#market">context</a>`) |
| TN.W.decision lanes table | Lane / Tonight / Status / Names; plain lane and action words, all example buttons, fixed verdict pills; full evidence word/number/state/source/missing reasons retained in hover. `web/src/views/tonight/DecisionStrip.tsx:72` (`aria-label="Lanes tonight"`); `web/src/views/tonight/DecisionStrip.tsx:56` (`export function laneEvidence`) |
| TN.W.E1 | Calm line retained if regime is missing; available lane read still renders. `web/src/views/tonight/TonightView.tsx:98` (`if (!r) return`) |
| TN.U.hind / E2 / E3 | Same hindcast, stale and quiet-day data; experimental/supported badges become Being tested/Proven. `web/src/views/tonight/TonightView.tsx:111` (`function UnusualBody`); `web/src/views/tonight/TonightView.tsx:122` (`{verdictWord(mt)}`) |
| TN.U.rows / cells / hover / more | Same rows, ten-cell exception bars, counts and signal details; reasons/risk words and more caption translated. The entry-study loss sentence precedes the unchanged reference evidence. `web/src/lib/tonight.ts:93` (`export function reasonOf`); `web/src/lib/tonight.ts:128` (`export function riskOf`); `web/src/lib/tonight.ts:142` (`of 10 signs are on today`); `web/src/lib/presence.ts:144` (`Buying above yesterday`); `web/src/lib/tonight.ts:155` (`more on the Unusual screen`) |
| TN.L.* | Pin count, trigger/stop ruler, watch/ready/avoid words, reference-only hover, unpin and orders preserved. `web/src/views/tonight/TonightView.tsx:137` (`function ListBody`); `web/src/lib/tonight.ts:168` (`reference only until the edge is proven`) |
| TN.H.* | All holdings rows, decision headline, damage/structure reason, stop gap and risk, exit branch/primary/hover, sizing/ladder, entry-state transition, import how-to and F&O note retained. Words simplified; missing file notes moved into hover. `web/src/views/tonight/TonightView.tsx:159` (`function HoldingsBody`); `web/src/views/tonight/TonightView.tsx:186` (`<ExitPlanLineLive plain`); `web/src/views/tonight/TonightView.tsx:189` (`Bought when the market was`); `web/src/components/pe/PeLinks.tsx:180` (`export function SizingCellView`) |
| TN.D.* | Done counts/review time and 20-day completion strip unchanged; larger type. `web/src/views/tonight/TonightView.tsx:200` (`function DoneBody`) |
| TN.hon | Shared plain status with actual primary session date; producing/count/file/build/older/missing/decision-record details remain both in hover and Data behind this screen. Failed/stale/loading still visible. `web/src/components/foundation/HonestyLine.tsx:35` (`const evidence =`); `web/src/components/foundation/HonestyLine.tsx:38` (`Data as of`) |
| TN.engine.line | Hidden on weather; other steps show stateSentence + sizeWord, with original head/sub data in hover. `web/src/views/tonight/TonightScreen.tsx:55` (`st.current !== "weather"`); `web/src/components/pe/PeLinks.tsx:226` (`if (plainSize !== undefined)`) |
| TN.mast.* / TN.overlay | Same navigation, date/theme control and overlay component; mobile mast wraps all existing links, desktop retains identity. Symbol opening and Escape verified. `web/src/views/tonight/TonightScreen.tsx:55` (`mast={`); `web/src/views/tonight/TonightScreen.tsx:58` (`{open && <StockOverlay`) |

The historical gauge is still defined in TonightView.tsx and is not mounted by WeatherBody. Moving it into LAB › Retired is explicitly a later brief, not part of this implementation. The phase-history inference and SVG heights remain unchanged; its older-model caption is now a hover, as required.

## Visual review and interaction evidence

Viewed the provided before images and the final round-13 TONIGHT and HOLDINGS captures at both 1600×1000 and 390×1000. Compared the TONIGHT final with spec §5.1 element by element: rail, single plain state hero, size action, one consolidated breadth/history/phase visual, original unusual-buying sentence, all five lane rows, ordered drawers and next/keyboard footer are present. Both desktop screens fit. At 390 px the mast wraps without dropping links, then the rail stacks above the panel; normal vertical scrolling remains available.

Final captures and checker receipts:

- `design/screens/overhaul/tonight/r13_1600.png`, `r13_390.png`, `r13_check.json` (plus full and half captures in the same directory).
- `design/screens/overhaul/holdings/r13_1600.png`, `r13_390.png`, `r13_check.json` (plus full and half captures).
- `design/screens/overhaul/tonight/interaction_checks.json`: 27/27 pass. Real lane counts/evidence, four teacher counts (422/32/68/57), keyboard tooltip, forward-paper drawer, stock-overlay open/Escape, all five desktop step panel bounds/readability, one top banner where appropriate, and all five mobile widths are checked.
- `step_weather_1600.png`, `step_unusual_1600.png`, `step_mylist_1600.png`, `step_holdings_1600.png`, `step_done_1600.png` in the TONIGHT capture directory.
- `synthetic_holding_1600.png` is explicitly a synthetic browser-interception fixture. Live holdings are empty; the fixture verifies shares, daily-volume wording, entry-state transition, and retained survival ladder without modifying any account or payload file.

A tooltip initially intercepted step clicks; the browser check found it and the tooltip is now non-interactive. The weather rail no longer nests a separately focusable hover span inside its button. The shared exit/sizing components keep their previous default presentation; TONIGHT opts into the new voice.

## Verification commands and outputs

All final commands ran through `tools/ux_overhaul/bounded_run.py`. The existing dev server hot-reloaded; no second Vite server was started.

- Build: `node --input-type=module -e "import { build } from 'vite'; await build({envDir:false});"` from web. PASS. Output: `design/agent_briefs/_ux_tonight_build.txt`.
- `npx tsc --noEmit` from web. PASS. Output: `design/agent_briefs/_ux_tonight_tsc.txt`.
- `npx vitest run src/lib/plain.test.ts src/views/tonight --config ux_verify.config.mts --maxWorkers=1 --no-file-parallelism`. PASS, 117 tests. Output: `design/agent_briefs/_ux_tonight_vitest.txt`.
- Related shared-component regression tests: foundation.test.tsx, pe.test.tsx and peR2.test.tsx with the same configuration. PASS, 48 tests. Output: `design/agent_briefs/_ux_tonight_shared_vitest.txt`. Only expectations directly changed by the requested HonestyLine/holdings voice were updated.
- Both `node tools/ux_overhaul/check_screen.cjs <tonight|holdings> --round 13 --cdp http://127.0.0.1:9223` commands ran. Output: `_ux_tonight_r13.txt` and `_ux_holdings_r13.txt` under design/agent_briefs.
- `node tools/ux_overhaul/verify_tonight.cjs`. PASS. Output: `design/agent_briefs/_ux_tonight_interactions.txt`.

Final build/test configuration disables environment-file loading. Early compiler/browser attempts hit the conservative resource guard; the runner was adapted to bound and trim resident working sets rather than committed address space. Successful final command peaks are printed in the receipts. The browser and driver run in separate bounded commands; the temporary browser uses its own profile and debugging port 9223. Existing app servers and other study processes are untouched.

## Files touched

- `web/src/lib/plain.ts`
- `web/src/lib/plain.test.ts`
- `web/src/components/HoverTerm.tsx`
- `web/src/components/StateCard.tsx`
- `web/src/components/foundation/HonestyLine.tsx`
- `web/src/components/foundation/foundation.test.tsx`
- `web/src/components/pe/PeLinks.tsx`
- `web/src/components/pe/peR2.test.tsx`
- `web/src/lib/tonight.ts`
- `web/src/lib/presence.ts`
- `web/src/theme/ux2.css`
- `web/src/views/tonight/TonightScreen.tsx`
- `web/src/views/tonight/TonightView.tsx`
- `web/src/views/tonight/DecisionStrip.tsx`
- `web/src/views/tonight/decisionStrip.test.tsx`
- `web/src/views/tonight/tonight.css`
- `web/src/views/tonight/tonight.test.tsx`
- `web/ux_verify.config.mts`
- `tools/ux_overhaul/check_screen.cjs`
- `tools/ux_overhaul/bounded_run.py`
- `tools/ux_overhaul/verify_tonight.cjs`
- `tools/ux_overhaul/README.md`

Exact source, documentation and generated-artifact paths are listed in `design/agent_briefs/_ux_tonight_files.txt`; this is also the exact file list recorded in the single attribution record. Source changes are limited to shared wording/status pieces, TONIGHT/HOLDINGS, their relevant tests and the requested verification tools. Existing ledger/task content is preserved; new entries are appended.

## What was not done / limitations

- Exact model identifier: unavailable. The host instructions identify Codex as based on GPT-6 but expose no exact model variant; checking model-related environment fields exposed none. The single work-log record therefore uses `exact-model-unavailable`, `host_tool: Codex`, and `identity_basis: unknown`, with the known family in its notes. No model identity was fabricated.
- No live held position was available for real-account validation; a clearly labelled synthetic fixture covers the nonempty row. No broker import/login/order was performed.
- No LAB Retired screen work was done; the brief explicitly schedules the unmounted gauge there later.
- No independent subagent/Haiku review was used because the user required working alone. The screenshots and browser results were reviewed in this thread.
- No Git write command, credential inspection, protected-port process stop, or unrelated Python-process termination was performed. Only the temporary verification browser started for this task is eligible for cleanup.
- Vite reports its existing large bundle warning; splitting unrelated application chunks is outside this brief. This warning did not fail the build.

All requested implementation, report, ledger and test deliverables are present. The raw bounce regex hit and unavailable exact model variant are disclosed above.

Cleanup verified: the temporary verification browser was closed; port 9223 has no listener. The original app server on 5197 still returns HTTP 200.
