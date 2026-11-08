# TONIGHT R2 completion report

Attribution-ID: attr-satmaps-ux-tonight-r2-20261108-001

Completed all three requested comprehension fixes and round-14 verification. The literal jargon checker still reports the required ordinary-English word `bounce`; this residual is retained and justified below.

## Fixes and regression evidence

1. **Phase vocabulary agrees.** `web/src/lib/plain.ts:33` centralizes phase selection, including the four displayed phases and existing FLUSH/FAILED_RALLY/ROTATION/TREND aliases. `stateSentence` at `web/src/lib/plain.ts:83` says BOUNCE = ?bouncing after the washout: day 9, more stocks rising?, RECOVERING = ?recovering?, SELL_OFF = ?in a sell-off?, NORMAL = ?normal?. `web/src/components/StateCard.tsx:10` uses that same selection. Rail and banner already call `stateSentence`, so they follow. `web/src/lib/plain.test.ts:34` compares actual rendered marked-phase text against the hero for all four phases, the existing aliases, and both wrapped/unwrapped payloads. `tools/ux_overhaul/verify_tonight.cjs:20` independently verifies the live hero/marker agreement.
2. **Raw micro-tell IDs removed from row copy.** `web/src/lib/plain.ts:21` names T1/T1_LATE_LIFT_DELIV (?late lift with real buying?), T2/T2_WASHOUT_ABSORB (?absorbed a washout?), T3/T3_COIL_TICKETS (?quiet coil, big tickets?), T4/T4_DEAL_DAY (?block deal today?), T5/T5_SHORT_COVER (?short covering?), and T1B_NAV_FIX_POST_RMS_SWEEP (?quiet recovery after a sweep lower?). `microTellWord(id)` at line 29 returns `{ body, hover }`; unknown IDs return ?signal being tested? with the exact ID in hover. Read `presence.ts` and `tonight.ts`; a recursive extraction across all `microTells` values in the current `web/public/data/presence.json` found only T1B_NAV_FIX_POST_RMS_SWEEP. Existing source also contained the five short T1?T5 keys. `web/src/lib/tonight.ts:110` preserves its existing array helper contract using the new map; line 137 keeps every original micro-tell ID in the row hover. `web/src/lib/plain.test.ts:46` covers every named ID and the unknown fallback; `web/src/views/tonight/tonight.test.tsx:96` checks visible row copy versus retained hover IDs. `tools/ux_overhaul/check_screen.cjs:40` adds the exact requested `/\b[A-Z0-9]+(?:_[A-Z0-9]+){2,}\b/` detector; `tools/ux_overhaul/README.md:34` documents it. The live SYMBIOTEC row passes the same checks in `verify_tonight.cjs:54`.
3. **Entry maturity labels its lane.** `web/src/views/tonight/TonightView.tsx:121` renders ?Unusual buying as an entry: **Not working now** ? watch only? on its own line before the plain, unbadged hindcast at line 124. Missing maturity uses EXPERIMENTAL ? ?Being tested? at line 117. `web/src/views/tonight/tonight.css:131` preserves the status weight. `web/src/views/tonight/tonight.test.tsx:84` checks wording, ordering, missing maturity, and absence of a hindcast badge; `verify_tonight.cjs:50` checks the live line and vertical placement.

## Required loop and results

Commands ran through the existing `tools/ux_overhaul/bounded_run.py` (440 MiB guard), using Node heap limits. The dedicated temporary headless browser was also bounded, with a measured lifetime peak of 413.3 MiB; it was closed after verification. The existing 5197 server remained HTTP 200 afterward. No existing service was started, restarted or stopped. No Git commands, secret/auth files, broker actions, trading calculations, payload changes or unrelated Python termination.

- `node tools/ux_overhaul/check_screen.cjs tonight --round 14 --cdp http://127.0.0.1:9223`
- `node tools/ux_overhaul/check_screen.cjs holdings --round 14 --cdp http://127.0.0.1:9223`
- `node tools/ux_overhaul/verify_tonight.cjs`: **34/34 PASS**, including all five steps at desktop/mobile sizes, drawer/tooltip/overlay interactions, all three live fixes and synthetic holding checks.
- From `web/`, `node node_modules/vitest/vitest.mjs run src/lib/plain.test.ts src/views/tonight --config ux_verify.config.mts --maxWorkers=1 --no-file-parallelism`: **149/149 PASS, 3 files**.
- Additional affected shared caller: `src/components/pe/peR2.test.tsx`: **10/10 PASS**.
- `node node_modules/typescript/bin/tsc --noEmit`: **PASS**. The final run is clean; a new test tuple needed `as const` during verification and was corrected.
- Production build via `import('vite').then(v=>v.build({envDir:false}))`: **PASS**. Both build and Vitest explicitly disable `.env` loading using existing tooling. Existing config-loader and large-chunk warnings remain.

Evidence logs: `design/agent_briefs/_ux_tonight_r2_{vitest,shared,tsc,build,interactions}.txt`, `_ux_tonight_r14.txt`, `_ux_holdings_r14.txt`.

## Final checker tables

| Check | TONIGHT | HOLDINGS |
|---|---|---|
| fitsOneViewport | 1000 px ? PASS | 1000 px ? PASS |
| jargonHits | 1 ? FAIL (required ?bounce?) | 0 ? PASS |
| toggles NEW/CLASSIC | 0 ? PASS | 0 ? PASS |
| stamps | 0 ? PASS | 0 ? PASS |
| minimum font / below 12 / below 13 | 12 px / 0 / 10 ? PASS | 12 px / 0 / 6 ? PASS |
| blueOutsideAct | 0 ? PASS | 0 ? PASS |
| console / page errors | 0 / 0 ? PASS | 0 / 0 ? PASS |
| overflow390 | 0 ? PASS | 0 ? PASS |
| duplicate lines | 0 ? PASS | 0 ? PASS |

Source tables: `design/screens/overhaul/tonight/r14_check.json` and `design/screens/overhaul/holdings/r14_check.json`. Both document widths fit at 390; no clipped-by-design exceptions were needed. Below-13 text consists only of the six existing masthead group labels and, for TONIGHT, four numeric breadth-axis labels, all 12 px.

## Captures and visual review

Refreshed both routes? `r14_1600.png`, `r14_1600_full.png`, `r14_1600_half.png`, `r14_390.png`, and `r14_check.json`. The interaction runner refreshed all five `step_*_1600.png` files, including the requested `step_unusual_1600.png`, plus the explicitly synthetic holding capture and `interaction_checks.json`.

Personally inspected TONIGHT desktop and mobile, HOLDINGS desktop, and final Unusual desktop. Desktop retains the rail, hero, size line, one breadth/history/phase card, all five lanes, three drawers, and footer within one viewport. Mobile stacks the rail and wraps the hero without horizontal overflow. Unusual shows the bold entry verdict above the plain hindcast and SYMBIOTEC?s readable signal phrase. The gauge file remains preserved and unmounted; no datapoint was removed by these fixes.

## Residual hits and limitations

- The one literal jargon hit is `bounce` in `.state-card .tn-phase li.is-now .hover-term` (?bounce ??). This is the exact phase word required by both briefs. Detector unchanged for this word; no hidden whitelist or false all-green claim. HOLDINGS has no hits; raw signal ID hits are zero, also independently checked on visible live Unusual rows.
- Live holdings remain empty; the populated holding branch was verified with the runner?s labelled synthetic fixture, not a real portfolio.
- No requested R2 deliverable or test was skipped. No broad full-suite audit, trading-engine change, or unrelated UI work was done.
- Exact model identifier is unavailable: host prompt exposes GPT-6 family only, no exact variant; model-named environment fields were checked and absent, and exposed tool metadata supplies no current-model field. Attribution therefore uses `exact-model-unavailable` / `unknown` rather than guessing.

## Files touched

The production build replaces generated asset references and its prior JS asset. The list includes the removed pre-R2 JS asset and current generated output, with screenshots and logs listed individually.

- `web/src/lib/plain.ts`
- `web/src/lib/plain.test.ts`
- `web/src/lib/tonight.ts`
- `web/src/components/StateCard.tsx`
- `web/src/views/tonight/TonightView.tsx`
- `web/src/views/tonight/tonight.test.tsx`
- `web/src/views/tonight/tonight.css`
- `tools/ux_overhaul/check_screen.cjs`
- `tools/ux_overhaul/verify_tonight.cjs`
- `tools/ux_overhaul/README.md`
- `TASKS.md`
- `design/ux_overhaul/briefs/_UX_TONIGHT_R2_report.md`
- `design/MODEL_WORK_LOG.jsonl`
- `web/dist/index.html`
- `web/dist/assets/index-D40UyhmO.js`
- `web/dist/assets/index-DHmAaP1F.css`
- `web/dist/assets/index-VKm0yAuo.js`
- `design/agent_briefs/_ux_tonight_r2_build.txt`
- `design/agent_briefs/_ux_tonight_r2_interactions.txt`
- `design/agent_briefs/_ux_tonight_r2_shared.txt`
- `design/agent_briefs/_ux_tonight_r2_tsc.txt`
- `design/agent_briefs/_ux_tonight_r2_vitest.txt`
- `design/agent_briefs/_ux_tonight_r14.txt`
- `design/agent_briefs/_ux_holdings_r14.txt`
- `design/screens/overhaul/tonight/r14_1600.png`
- `design/screens/overhaul/tonight/r14_1600_full.png`
- `design/screens/overhaul/tonight/r14_1600_half.png`
- `design/screens/overhaul/tonight/r14_390.png`
- `design/screens/overhaul/tonight/r14_check.json`
- `design/screens/overhaul/holdings/r14_1600.png`
- `design/screens/overhaul/holdings/r14_1600_full.png`
- `design/screens/overhaul/holdings/r14_1600_half.png`
- `design/screens/overhaul/holdings/r14_390.png`
- `design/screens/overhaul/holdings/r14_check.json`
- `design/screens/overhaul/tonight/step_done_1600.png`
- `design/screens/overhaul/tonight/step_holdings_1600.png`
- `design/screens/overhaul/tonight/step_mylist_1600.png`
- `design/screens/overhaul/tonight/step_unusual_1600.png`
- `design/screens/overhaul/tonight/step_weather_1600.png`
- `design/screens/overhaul/tonight/synthetic_holding_1600.png`
- `design/screens/overhaul/tonight/interaction_checks.json`

Risks: literal checker retains the required ?bounce? hit; populated real holdings and unrelated full-suite behavior were not verified.
