# MARKET round 2 completion report

Attribution-ID: attr-satmaps-ux-market-r2-20261108-001

Implemented both comprehension fixes and confirmed the VIX interpretation. One brief premise was corrected: the canonical breadth universe is 785 names, not 2,643. No breadth value was rescaled or changed.

## Delivered

| Requirement | Result and evidence |
|---|---|
| Trend versus phase | MARKET renders **Trend: expanding** through `moodWord`, without a second prefix. The keyboard-accessible hover explains the index above its 200-session average with the 21-session cycle on, and the bounce within that trend. Hero remains the day-9 bounce. `web/src/views/market/MarketScreen.tsx:128`. |
| Shared vocabulary and test | `moodWord` prefixes all state labels with `Trend:`. Mapping, unavailable/unknown state, phase separation and natural-sentence fallback tests pass. Existing prose consumers remove the label before embedding the word in a sentence, preserving hero/exit grammar. `web/src/lib/plain.ts:14`, `web/src/lib/plain.test.ts:31`, `web/src/components/pe/PeLinks.tsx:169`. TONIGHT retains its shared phase/size sentence; no duplicate phase wording or banner was added. |
| Wider-list strip | Caption reads **Wider NSE list: 36.7% above their 50-day line**, on two readable lines. The point value remains 36.7%; canonical headline remains 43 (43.3% before rounding). `web/src/views/market/BreadthRiver.tsx:171`. |
| Canonical breadth hover | Adds **Our 785-name list; the wider list reads 36.7%**. Count comes from `market_state.json` breadth.universe.value. Independently cross-checked against `setups.json` regime.universe: both 785. `setups.json` regime.breadthPct is 43.3; `monitor.json` hist.a50 last is 36.7. The requested literal **our 2,643-name list** was not used because it would mislabel the measured universe. `web/src/views/market/BreadthRiver.tsx:133`. |
| Nerves confirmation | **Nerves: high** is unchanged: own-year percentile 81 is above the descriptive high-zone cutoff. Absolute VIX is 17.47, displayed as 17.5. Hover's first explanatory sentence is **17.5, higher than 81% of the last year's sessions; the older rule called anything under 18 calm**. No VIX threshold, percentile or sizing rule changed. `web/src/views/market/MarketScreen.tsx:129`. |

## Verification

Commands used the installed local tools directly (equivalent to npx), wrapped by `tools/ux_overhaul/bounded_run.py`; Vitest used `envDir: false` through `ux_verify.config.mts` to avoid environment files.

- `node tools/ux_overhaul/check_screen.cjs market --round 5 --cdp http://127.0.0.1:9224`: every target PASS. Page height 1000; jargon 0; NEW/CLASSIC toggles 0; stamps 0; minimum font 12px; below-12 text 0; blue outside ACT 0; duplicates 0; mobile overflow 0; console/page errors 0. There are 43 caption/navigation/axis text nodes below 13px, all at least 12px.
- Viewed `r5_1600.png` and `r5_390.png` against the accepted structure. State card, river, Who is buying, behaviour row and seven collapsed drawers remain; wider-list caption is readable on both widths.
- `node tools/ux_overhaul/verify_market.cjs`: **17/17 PASS**, including three new R2 checks for trend/phase hover, both unaltered breadth universes, and the VIX hover. Existing drawer, keyboard, data, mobile and retired-view checks pass. `design/agent_briefs/_ux_market_runtime.json` has pass=true and errors=[].
- `node node_modules/vitest/vitest.mjs run src/views/market src/lib/plain.test.ts --config ux_verify.config.mts --maxWorkers=1 --no-file-parallelism`: **120/120 tests, 3/3 files PASS**.
- `node node_modules/typescript/bin/tsc --noEmit`: **PASS**, no diagnostics.
- Final measured resident peaks: checker 99.9 MiB, Vitest 200.4 MiB, TypeScript 149.0 MiB, runtime 99.9 MiB, isolated browser tree 411.6 MiB. All ran under the 440 MiB guard and the owner's 500 MB ceiling. Only the newly started browser was closed gracefully.

Evidence logs: `design/agent_briefs/_ux_market_r2_checker.txt`, `_ux_market_r2_vitest.txt`, `_ux_market_r2_tsc.txt`, `_ux_market_r2_runtime.txt`. Round-5 captures and checker JSON are under `design/screens/overhaul/market/`.

## Verification history and limits

- First round-5 capture reported one SVG caption overflow with the two-line tspan version; separate SVG text elements fixed it. Final round 5 has zero overflow and was visually reviewed.
- One repeat runtime run timed out at the existing LAB retired SVG check: `TimeoutError: locator.waitFor: Timeout 5000ms exceeded`, waiting for `.lb-retired`'s first SVG. The preceding run passed; an isolated full retry passed all 17 checks without app changes. No console/page errors occurred. Five-second retired-chart readiness remains timing-sensitive on this constrained workstation.
- Existing Vite native config/CommonJS warning remains; it did not fail tests. No production build, full app suite, external data reconciliation or deployment was requested or performed. No payload producers or trading calculations changed.
- No secrets/auth/.env files were read, no git commands were run, no protected-port servers were stopped/restarted, no unrelated Python processes were terminated, and no agents were delegated.
- Exact model ID is unavailable: checked the host/system model information and exposed MODEL environment fields; no exact variant was exposed. Attribution uses `exact-model-unavailable`, identity_basis `unknown`, host `Codex desktop`.

## Files touched

- `web/src/lib/plain.ts`
- `web/src/lib/plain.test.ts`
- `web/src/components/pe/PeLinks.tsx`
- `web/src/views/market/MarketScreen.tsx`
- `web/src/views/market/BreadthRiver.tsx`
- `tools/ux_overhaul/verify_market.cjs`
- `TASKS.md`
- `design/ux_overhaul/briefs/_UX_MARKET_R2_report.md`
- `design/agent_briefs/_ux_market_r2_checker.txt`
- `design/agent_briefs/_ux_market_r2_vitest.txt`
- `design/agent_briefs/_ux_market_r2_tsc.txt`
- `design/agent_briefs/_ux_market_r2_runtime.txt`
- `design/agent_briefs/_ux_market_runtime.json`
- `design/screens/overhaul/market/gauges_1600.png`
- `design/screens/overhaul/market/r5_1600.png`
- `design/screens/overhaul/market/r5_1600_full.png`
- `design/screens/overhaul/market/r5_1600_half.png`
- `design/screens/overhaul/market/r5_390.png`
- `design/screens/overhaul/market/r5_check.json`
- `design/MODEL_WORK_LOG.jsonl`

Risks: the brief's 2,643-name premise conflicts with both source payloads; the shipped hover uses the verified 785-name universe. The existing LAB readiness timeout can be transient under constrained memory.
