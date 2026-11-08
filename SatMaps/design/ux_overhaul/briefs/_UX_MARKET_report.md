# MARKET UX overhaul completion report
Attribution-ID: attr-satmaps-ux-market-20261108-001

Certain: implemented the MARKET brief. Final round 4 passes every requested collapsed-screen checker target. All 76 inventory table rows have a destination below, including all 14 flow rows. No requested UI or test deliverable remains open.

## Acceptance and evidence

1. Source/data preservation: canonical breadth and size independently compared against setups.json in the live browser; river day counts compared against monitor.json; four paired cash dates independently counted. No source payload or producer changed.
2. Layout: expanded shared StateCard and river, Who is buying, three behaviour cells, seven collapsed drawers. Heavy drawer charts mount when opened so hidden zero-width charts do not emit invalid SVG geometry.
3. Verification: TypeScript exit 0; Vitest 185/185 across seven files (the requested MARKET/plain tests plus shared TONIGHT and PE regressions); browser runtime 14/14.
4. Final visual pass: inspected r4_1600.png and r4_390.png against the brief, and compared the supplied before captures. Desktop contains the state/buying panels, behaviour row, all seven drawers and disclaimer within 1600x1000. Mobile navigation wraps; chart labels remain readable without page overflow.
5. Attribution: one append-only MODEL_WORK_LOG record with the requested ID and this matching report line; no separate reviewer/orchestrator record.

| Final r4 target | Result |
|---|---|
| fitsOneViewport | PASS, pageHeight 1000 px |
| Jargon outside hover | 0 |
| NEW/CLASSIC toggles | 0 |
| Stamps | 0 |
| Minimum font | 12 px; 0 below 12 |
| Blue outside ACT/identity whitelist | 0 |
| Console / page errors | 0 / 0 |
| 390-wide overflow | 0; opened-drawer document widths also checked |
| Duplicate sentences | 0 |

Evidence: `design/screens/overhaul/market/r4_check.json`, `r4_1600.png`, `r4_390.png`; runtime details in `design/agent_briefs/_ux_market_runtime.json` and `_ux_market_runtime.txt`; requested type/test logs in `design/agent_briefs/_ux_market_tsc.txt` and `_ux_market_vitest.txt`.

Rounds: r1 exposed 11 px navigation captions, mobile nav collisions, duplicated unavailable sentences and a hidden index chart with negative SVG width. r2 removed the chart error and nav collisions; r3 passed all gates; r4 reconfirmed after expanded-drawer typography and regression checks. The checker itself was not changed.

Commands used the existing `bounded_run.py` guard and direct local Node entry points for the requested tsc/Vitest/checker operations. The direct entry points avoid an extra npx process; Vitest uses `ux_verify.config.mts` (`envDir: false`), one worker and no file parallelism. Recorded final peaks: checker 99.9 MiB, runtime 99.9 MiB, TypeScript 152.4 MiB, Vitest 203.0 MiB; dedicated browser lifetime peak 411.5 MiB. All heavy commands used the 440 MiB resident command-tree guard, below the user's 500 MB ceiling. Only a dedicated test browser on port 9224 was started; the existing Vite server and protected ports were untouched. The dedicated browser was closed gracefully through its own CDP endpoint after verification; its runner exited 0.

## Data availability and honest gaps

- `market_state.json`: `vix.close.value = 17.47`, `vix.pctile_1y.value = 81`, `correlation.mean_pairwise_20d.value = 0.21`, `trend_tests.hurst_H.value = 0.499`. The nine-gauge drawer keeps all of these. Nerves use the own-year percentile, so the word is high even though the producer's absolute-VIX gate label says calm below 18; the raw gate label remains in the gauge hover.
- No nightly PCA/PC1/absorption-ratio, GARCH/conditional-volatility or stop-trust reading exists in market_state.json, flow_panel.json or monitor.json. Each behaviour cell says not computed nightly yet. Hurst and ordinary correlation are not substituted for parked sensors.
- The full top-level public JSON key scan is saved in `_ux_market_fields.json`. `features.json` absorption is a per-stock volume/price absorption flag, not market PCA; `in_play.json` has a signal label. CPCAP/IPCALAB matches are stock names, not sensors. polyEngine.ts only exposes the Hurst reading among the requested research terms.
- Foreign and domestic cash each have four matching dates. Live cash bars and unit controls are withheld with the actual 4-of-20 sentence; the covered 20-session path, both units, band geometry, gaps, signed values and date pairing are tested with fixtures.
- Fund cash by category remains not tracked yet, with its source reason in hover. No payload builder or parked research was added.
- Display-only thirds (33/67), the existing Hurst rounded reading and the sample cash band are registered as UNTESTED in `design/data/feature_registry.json`. They never gate or size trades. The cash usual band is explicitly the observed central 90% of the displayed 20-session sample, not an invented yearly reference.
- Canonical breadth is about 43%, while the wider-list monitor strip is 36.7%; the universe distinction and usual wider-list reading are retained in hover. No series was silently rescaled to make those readings match.

## Inventory ledger: all 76 rows

| Inventory id | Confirmed new place | Source reference |
|---|---|---|
| MK.hero.gauge | Expanded StateCard river label and breadth word; usual wider-list reading in hover and per-day card; plain unavailable fallback. Gauge unmounted, source retained | `web/src/views/market/BreadthRiver.tsx:133`; `web/src/views/market/BreadthRiver.tsx:191` |
| MK.hero.gauge.typical | Expanded StateCard river label and breadth word; usual wider-list reading in hover and per-day card; plain unavailable fallback. Gauge unmounted, source retained | `web/src/views/market/BreadthRiver.tsx:133`; `web/src/views/market/BreadthRiver.tsx:191` |
| MK.hero.gauge.none | Expanded StateCard river label and breadth word; usual wider-list reading in hover and per-day card; plain unavailable fallback. Gauge unmounted, source retained | `web/src/views/market/BreadthRiver.tsx:133`; `web/src/views/market/BreadthRiver.tsx:191` |
| MK.hero.daystrip | Same 60-session adv/dec in river; day hover retains rose/fell, net count and net share; aggregate riser-session count and guide in hover. Lollipop unmounted, source retained | `web/src/views/market/BreadthRiver.tsx:191`; `web/src/views/market/BreadthRiver.tsx:219` |
| MK.hero.head | StateCard hero and size sentences; current explanation, older headline/call, phase label and day since flush in hovers | `web/src/views/market/MarketScreen.tsx:126`; `web/src/views/market/MarketScreen.tsx:127` |
| MK.hero.sentence | StateCard hero and size sentences; current explanation, older headline/call, phase label and day since flush in hovers | `web/src/views/market/MarketScreen.tsx:126`; `web/src/views/market/MarketScreen.tsx:127` |
| MK.hero.breadth.line | Expanded StateCard river label and breadth word; usual wider-list reading in hover and per-day card; plain unavailable fallback. Gauge unmounted, source retained | `web/src/views/market/BreadthRiver.tsx:133`; `web/src/views/market/BreadthRiver.tsx:191` |
| MK.hero.why | Drawer 1: four lamps, older verdict/history hover, engine test sentences and all changed bullets | `web/src/views/market/MarketScreen.tsx:138` |
| MK.hero.why.checks | Drawer 1: four lamps, older verdict/history hover, engine test sentences and all changed bullets | `web/src/views/market/MarketScreen.tsx:138` |
| MK.hero.why.verdict | Drawer 1: four lamps, older verdict/history hover, engine test sentences and all changed bullets | `web/src/views/market/MarketScreen.tsx:138` |
| MK.hero.changed | Drawer 1: four lamps, older verdict/history hover, engine test sentences and all changed bullets | `web/src/views/market/MarketScreen.tsx:138` |
| MK.toggle.table | Drawer 5: full 30-day table, all columns and count-to-names drill-down; header toggle removed | `web/src/views/market/MarketScreen.tsx:283`; `web/src/views/market/MarketScreen.tsx:301` |
| MK.toggle.learn | Drawer 7: eleven unchanged definitions and four-step older-rule ladder; header toggle replaced by details | `web/src/views/market/MarketScreen.tsx:180`; `web/src/views/market/MarketScreen.tsx:319` |
| MK.hero.regime | StateCard hero and size sentences; current explanation, older headline/call, phase label and day since flush in hovers | `web/src/views/market/MarketScreen.tsx:126`; `web/src/views/market/MarketScreen.tsx:127` |
| MK.eng.head | Drawer 3: original teacher switchboard, counts, off setups, shared note and group-chart interaction; Being tested caption | `web/src/views/market/MarketScreen.tsx:145`; `web/src/components/pe/PeLinks.tsx:232` |
| MK.eng.tests | Drawer 1: four lamps, older verdict/history hover, engine test sentences and all changed bullets | `web/src/views/market/MarketScreen.tsx:138` |
| MK.eng.strip | Original nine state-vector readings consolidated in drawer 2; mood and phase also retained in the StateCard | `web/src/views/market/MarketScreen.tsx:144`; `web/src/views/market/MarketReadings.tsx:9` |
| MK.eng.switch | Drawer 3: original teacher switchboard, counts, off setups, shared note and group-chart interaction; Being tested caption | `web/src/views/market/MarketScreen.tsx:145`; `web/src/components/pe/PeLinks.tsx:232` |
| MK.eng.hint | Drawer 3: original teacher switchboard, counts, off setups, shared note and group-chart interaction; Being tested caption | `web/src/views/market/MarketScreen.tsx:145`; `web/src/components/pe/PeLinks.tsx:232` |
| MK.eng.shared | Drawer 3: original teacher switchboard, counts, off setups, shared note and group-chart interaction; Being tested caption | `web/src/views/market/MarketScreen.tsx:145`; `web/src/components/pe/PeLinks.tsx:232` |
| MK.chart.label | Drawer 4: range control, chart guide, both indices/keys, event legend and washout-to-strike band (older FLUSH/STRIKE explanation in StateCard hover) | `web/src/views/market/MarketScreen.tsx:146`; `web/src/views/market/MarketScreen.tsx:233` |
| MK.chart.howto | Drawer 4: range control, chart guide, both indices/keys, event legend and washout-to-strike band (older FLUSH/STRIKE explanation in StateCard hover) | `web/src/views/market/MarketScreen.tsx:146`; `web/src/views/market/MarketScreen.tsx:233` |
| MK.chart.range | Drawer 4: range control, chart guide, both indices/keys, event legend and washout-to-strike band (older FLUSH/STRIKE explanation in StateCard hover) | `web/src/views/market/MarketScreen.tsx:146`; `web/src/views/market/MarketScreen.tsx:233` |
| MK.p1.title | Drawer 4: range control, chart guide, both indices/keys, event legend and washout-to-strike band (older FLUSH/STRIKE explanation in StateCard hover) | `web/src/views/market/MarketScreen.tsx:146`; `web/src/views/market/MarketScreen.tsx:233` |
| MK.p1.key.n500 | Drawer 4: range control, chart guide, both indices/keys, event legend and washout-to-strike band (older FLUSH/STRIKE explanation in StateCard hover) | `web/src/views/market/MarketScreen.tsx:146`; `web/src/views/market/MarketScreen.tsx:233` |
| MK.p1.key.sc250 | Drawer 4: range control, chart guide, both indices/keys, event legend and washout-to-strike band (older FLUSH/STRIKE explanation in StateCard hover) | `web/src/views/market/MarketScreen.tsx:146`; `web/src/views/market/MarketScreen.tsx:233` |
| MK.p1.chart.title | Drawer 4: range control, chart guide, both indices/keys, event legend and washout-to-strike band (older FLUSH/STRIKE explanation in StateCard hover) | `web/src/views/market/MarketScreen.tsx:146`; `web/src/views/market/MarketScreen.tsx:233` |
| MK.p1.chart.sub | Drawer 4: range control, chart guide, both indices/keys, event legend and washout-to-strike band (older FLUSH/STRIKE explanation in StateCard hover) | `web/src/views/market/MarketScreen.tsx:146`; `web/src/views/market/MarketScreen.tsx:233` |
| MK.p1.chart.lines | Drawer 4: range control, chart guide, both indices/keys, event legend and washout-to-strike band (older FLUSH/STRIKE explanation in StateCard hover) | `web/src/views/market/MarketScreen.tsx:146`; `web/src/views/market/MarketScreen.tsx:233` |
| MK.p1.events | Drawer 4: range control, chart guide, both indices/keys, event legend and washout-to-strike band (older FLUSH/STRIKE explanation in StateCard hover) | `web/src/views/market/MarketScreen.tsx:146`; `web/src/views/market/MarketScreen.tsx:233` |
| MK.p1.flush band | Drawer 4: range control, chart guide, both indices/keys, event legend and washout-to-strike band (older FLUSH/STRIKE explanation in StateCard hover) | `web/src/views/market/MarketScreen.tsx:146`; `web/src/views/market/MarketScreen.tsx:233` |
| MK.lab.summary | Drawer 5: six KPI tiles with sparks, normal tracks and hover facts; panels 4-9 unchanged series/clicks. River separately on the StateCard; view toggle not mounted | `web/src/views/market/MarketScreen.tsx:158`; `web/src/views/market/MarketScreen.tsx:71` |
| MK.kpi.a50 | Drawer 5: six KPI tiles with sparks, normal tracks and hover facts; panels 4-9 unchanged series/clicks. River separately on the StateCard; view toggle not mounted | `web/src/views/market/MarketScreen.tsx:158`; `web/src/views/market/MarketScreen.tsx:71` |
| MK.kpi.ad10 | Drawer 5: six KPI tiles with sparks, normal tracks and hover facts; panels 4-9 unchanged series/clicks. River separately on the StateCard; view toggle not mounted | `web/src/views/market/MarketScreen.tsx:158`; `web/src/views/market/MarketScreen.tsx:71` |
| MK.kpi.r10 | Drawer 5: six KPI tiles with sparks, normal tracks and hover facts; panels 4-9 unchanged series/clicks. River separately on the StateCard; view toggle not mounted | `web/src/views/market/MarketScreen.tsx:158`; `web/src/views/market/MarketScreen.tsx:71` |
| MK.kpi.nhnl10 | Drawer 5: six KPI tiles with sparks, normal tracks and hover facts; panels 4-9 unchanged series/clicks. River separately on the StateCard; view toggle not mounted | `web/src/views/market/MarketScreen.tsx:158`; `web/src/views/market/MarketScreen.tsx:71` |
| MK.kpi.tt | Drawer 5: six KPI tiles with sparks, normal tracks and hover facts; panels 4-9 unchanged series/clicks. River separately on the StateCard; view toggle not mounted | `web/src/views/market/MarketScreen.tsx:158`; `web/src/views/market/MarketScreen.tsx:71` |
| MK.kpi.q25net | Drawer 5: six KPI tiles with sparks, normal tracks and hover facts; panels 4-9 unchanged series/clicks. River separately on the StateCard; view toggle not mounted | `web/src/views/market/MarketScreen.tsx:158`; `web/src/views/market/MarketScreen.tsx:71` |
| MK.kpi.hover | Drawer 5: six KPI tiles with sparks, normal tracks and hover facts; panels 4-9 unchanged series/clicks. River separately on the StateCard; view toggle not mounted | `web/src/views/market/MarketScreen.tsx:158`; `web/src/views/market/MarketScreen.tsx:71` |
| MK.kpi.spark | Drawer 5: six KPI tiles with sparks, normal tracks and hover facts; panels 4-9 unchanged series/clicks. River separately on the StateCard; view toggle not mounted | `web/src/views/market/MarketScreen.tsx:158`; `web/src/views/market/MarketScreen.tsx:71` |
| MK.p4.ad | Drawer 5: six KPI tiles with sparks, normal tracks and hover facts; panels 4-9 unchanged series/clicks. River separately on the StateCard; view toggle not mounted | `web/src/views/market/MarketScreen.tsx:158`; `web/src/views/market/MarketScreen.tsx:71` |
| MK.p5.r10 | Drawer 5: six KPI tiles with sparks, normal tracks and hover facts; panels 4-9 unchanged series/clicks. River separately on the StateCard; view toggle not mounted | `web/src/views/market/MarketScreen.tsx:158`; `web/src/views/market/MarketScreen.tsx:71` |
| MK.p6.dma | Drawer 5: six KPI tiles with sparks, normal tracks and hover facts; panels 4-9 unchanged series/clicks. River separately on the StateCard; view toggle not mounted | `web/src/views/market/MarketScreen.tsx:158`; `web/src/views/market/MarketScreen.tsx:71` |
| MK.p7.hl | Drawer 5: six KPI tiles with sparks, normal tracks and hover facts; panels 4-9 unchanged series/clicks. River separately on the StateCard; view toggle not mounted | `web/src/views/market/MarketScreen.tsx:158`; `web/src/views/market/MarketScreen.tsx:71` |
| MK.p8.tt | Drawer 5: six KPI tiles with sparks, normal tracks and hover facts; panels 4-9 unchanged series/clicks. River separately on the StateCard; view toggle not mounted | `web/src/views/market/MarketScreen.tsx:158`; `web/src/views/market/MarketScreen.tsx:71` |
| MK.p9.q25 | Drawer 5: six KPI tiles with sparks, normal tracks and hover facts; panels 4-9 unchanged series/clicks. River separately on the StateCard; view toggle not mounted | `web/src/views/market/MarketScreen.tsx:158`; `web/src/views/market/MarketScreen.tsx:71` |
| MK.table | Drawer 5: full 30-day table, all columns and count-to-names drill-down; header toggle removed | `web/src/views/market/MarketScreen.tsx:283`; `web/src/views/market/MarketScreen.tsx:301` |
| MK.move.summary | Drawer 6: one CLASSIC sector heat strip; existing setup-hover sector highlighting kept | `web/src/views/market/MarketScreen.tsx:172`; `web/src/views/market/MarketScreen.tsx:253` |
| MK.p2.sector | Drawer 6: one CLASSIC sector heat strip; existing setup-hover sector highlighting kept | `web/src/views/market/MarketScreen.tsx:172`; `web/src/views/market/MarketScreen.tsx:253` |
| MK.sector.new | LAB > Retired MARKET drawings; constellation also remains on RADAR; code and hover facts retained | `web/src/views/market/RetiredMarketViews.tsx:9`; `web/src/views/lab/LabScreen.tsx:274` |
| MK.sector.strip | Drawer 6: one CLASSIC sector heat strip; existing setup-hover sector highlighting kept | `web/src/views/market/MarketScreen.tsx:172`; `web/src/views/market/MarketScreen.tsx:253` |
| MK.sector.dot | LAB > Retired MARKET drawings; constellation also remains on RADAR; code and hover facts retained | `web/src/views/market/RetiredMarketViews.tsx:9`; `web/src/views/lab/LabScreen.tsx:274` |
| MK.p3.themes | Drawer 6: unchanged theme direction/window controls, tick rows, empty state and cluster sub-drawer; names still open stock/theme panels | `web/src/views/market/MarketScreen.tsx:262` |
| MK.p3.rows | Drawer 6: unchanged theme direction/window controls, tick rows, empty state and cluster sub-drawer; names still open stock/theme panels | `web/src/views/market/MarketScreen.tsx:262` |
| MK.p3.empty | Drawer 6: unchanged theme direction/window controls, tick rows, empty state and cluster sub-drawer; names still open stock/theme panels | `web/src/views/market/MarketScreen.tsx:262` |
| MK.p3.drawer | Drawer 6: unchanged theme direction/window controls, tick rows, empty state and cluster sub-drawer; names still open stock/theme panels | `web/src/views/market/MarketScreen.tsx:272` |
| MK.names.drawer | Count-driven names sub-drawer, unchanged date/universe/window facts and theme-grouped stocks | `web/src/views/market/MarketScreen.tsx:301` |
| MK.stock.panel | Existing EdgeStockDrawer / EdgeThemeDrawer reached from drawer 6 and count sub-drawers | `web/src/views/market/MarketScreen.tsx:193` |
| MK.learn.verdict-ladder | Drawer 7: eleven unchanged definitions and four-step older-rule ladder; header toggle replaced by details | `web/src/views/market/MarketScreen.tsx:180`; `web/src/views/market/MarketScreen.tsx:319` |
| MK.learn.items (x11) | Drawer 7: eleven unchanged definitions and four-step older-rule ladder; header toggle replaced by details | `web/src/views/market/MarketScreen.tsx:180`; `web/src/views/market/MarketScreen.tsx:319` |
| MK.hon | Shared rewritten HonestyLine with data/build information behind disclosure | `web/src/views/market/MarketScreen.tsx:122` |
| MK.footer | Unchanged disclaimer text below drawer list | `web/src/views/market/MarketScreen.tsx:182` |
| MK.flow.banner | Who is buying header, session/source-read hover, or plain unavailable sentence | `web/src/views/market/FlowPanel.tsx:44` |
| MK.flow.read | Who is buying header, session/source-read hover, or plain unavailable sentence | `web/src/views/market/FlowPanel.tsx:44` |
| MK.flow.fii.long | Foreign index bets sentence; exact share, client share, decile flag and change in hover | `web/src/views/market/FlowPanel.tsx:70` |
| MK.flow.fii.spark | Foreign index bets sparkline and rare-history band; plain short-history sentence | `web/src/views/market/FlowPanel.tsx:26`; `web/src/views/market/FlowPanel.tsx:70` |
| MK.flow.fii.spark.none | Foreign index bets sparkline and rare-history band; plain short-history sentence | `web/src/views/market/FlowPanel.tsx:26`; `web/src/views/market/FlowPanel.tsx:70` |
| MK.flow.cash.title | Cash block: date-paired 20-session bars and unit switch when covered; otherwise actual paired-session count and complete raw coverage/series in hover | `web/src/views/market/FlowPanel.tsx:80` |
| MK.flow.cash.toggle | Cash block: date-paired 20-session bars and unit switch when covered; otherwise actual paired-session count and complete raw coverage/series in hover | `web/src/views/market/FlowPanel.tsx:80` |
| MK.flow.cash.bars | Cash block: date-paired 20-session bars and unit switch when covered; otherwise actual paired-session count and complete raw coverage/series in hover | `web/src/views/market/FlowPanel.tsx:80` |
| MK.flow.cash.status | Cash block: date-paired 20-session bars and unit switch when covered; otherwise actual paired-session count and complete raw coverage/series in hover | `web/src/views/market/FlowPanel.tsx:80` |
| MK.flow.spread | Big vs small companies diverging bar, spread hover and all three tier returns | `web/src/views/market/FlowPanel.tsx:99` |
| MK.flow.block | Three signed block bars with tier/value labels; classification count and raw warning in hover | `web/src/views/market/FlowPanel.tsx:106` |
| MK.flow.mf | Fund cash category plain not-tracked sentence; raw reason in hover | `web/src/views/market/FlowPanel.tsx:110` |
| MK.flow.blocks.warn | Three signed block bars with tier/value labels; classification count and raw warning in hover | `web/src/views/market/FlowPanel.tsx:106` |
| MK.flow.none | Who is buying header, session/source-read hover, or plain unavailable sentence | `web/src/views/market/FlowPanel.tsx:44` |

The brief's additional gates-row ledger group maps to drawer 2 (`web/src/views/market/MarketReadings.tsx:9`); VIX also drives the StateCard nerves strip. MK.eng.strip was the original state-vector tile row, so its nine readings consolidate here rather than being duplicated in drawer 3.

HealthGauge and DayStrip are unmounted only on MARKET. `MarketHero.tsx` remains, including their implementations and the KPI helper used by drawer 5. BreadthRiverSwitch and SectorHeatView alternative code remains in its existing source files, but neither view selector mounts on MARKET. SectorStrip is the sole MARKET sector drawing; constellation and dot heat are reachable under LAB's Retired MARKET drawings, and RADAR retains its constellation.

## Files touched

- `web/src/components/StateCard.tsx`
- `web/src/components/pe/PeLinks.tsx`
- `web/src/lib/plain.ts`
- `web/src/lib/plain.test.ts`
- `web/src/views/market/MarketScreen.tsx`
- `web/src/views/market/BreadthRiver.tsx`
- `web/src/views/market/FlowPanel.tsx`
- `web/src/views/market/FlowPanel.test.tsx`
- `web/src/views/market/flow-panel.css`
- `web/src/views/market/market.css`
- `web/src/views/market/MarketReadings.tsx`
- `web/src/views/market/MarketReadings.test.tsx`
- `web/src/views/market/RetiredMarketViews.tsx`
- `web/src/views/lab/LabScreen.tsx`
- `design/data/feature_registry.json`
- `tools/ux_overhaul/verify_market.cjs`
- `design/agent_briefs/_ux_market_fields.json`
- `design/agent_briefs/_ux_market_runtime.json`
- `design/agent_briefs/_ux_market_runtime.txt`
- `design/agent_briefs/_ux_market_tsc.txt`
- `design/agent_briefs/_ux_market_vitest.txt`
- `design/ux_overhaul/briefs/_UX_MARKET_report.md`
- `TASKS.md`
- `design/MODEL_WORK_LOG.jsonl`
- `design/screens/overhaul/market/gauges_1600.png`
- `design/screens/overhaul/market/r1_1600.png`
- `design/screens/overhaul/market/r1_1600_full.png`
- `design/screens/overhaul/market/r1_1600_half.png`
- `design/screens/overhaul/market/r1_390.png`
- `design/screens/overhaul/market/r1_check.json`
- `design/screens/overhaul/market/r2_1600.png`
- `design/screens/overhaul/market/r2_1600_full.png`
- `design/screens/overhaul/market/r2_1600_half.png`
- `design/screens/overhaul/market/r2_390.png`
- `design/screens/overhaul/market/r2_check.json`
- `design/screens/overhaul/market/r3_1600.png`
- `design/screens/overhaul/market/r3_1600_full.png`
- `design/screens/overhaul/market/r3_1600_half.png`
- `design/screens/overhaul/market/r3_390.png`
- `design/screens/overhaul/market/r3_check.json`
- `design/screens/overhaul/market/r4_1600.png`
- `design/screens/overhaul/market/r4_1600_full.png`
- `design/screens/overhaul/market/r4_1600_half.png`
- `design/screens/overhaul/market/r4_390.png`
- `design/screens/overhaul/market/r4_check.json`

- `design/agent_briefs/_ux_market_touched_files.json`

## Residual hits, limitations and not-done list

- Final requested checker residuals: none. The 42 text nodes below 13 px are 12 px captions/axis labels/navigation stage labels, not body paragraphs. Eleven Learn definitions and the original detailed evidence remain in their drawers as requested.
- The shared Vitest config emits its existing Vite warning about native config loading/import extensions and CommonJS/ESM. Tests still exit 0. No unrelated configuration migration was performed.
- Live 20-session cash history, category fund-cash collection, and nightly PCA/GARCH/stop-trust research were not built: the brief explicitly parks those producers. Missing-field fallbacks and synthetic covered paths were verified instead.
- No external market-data reconciliation, full application suite, production build/deploy, owner acceptance, or separate-agent review was performed; these were outside this screen brief. No git write commands, auth/.env reads, protected-port process changes, or unrelated Python termination occurred.
- Exact active model identifier is unavailable: the host prompt identifies the GPT-6 family, and the exposed MODEL/MODEL_ID/CODEX_MODEL/OPENAI_MODEL/CODEX_MODEL_ID environment fields are absent. The attribution record uses exact-model-unavailable / unknown rather than guessing a model variant.

Risks: descriptive display zones are UNTESTED; absent research and short cash history remain visible limitations. The changes do not modify sizing calculations or source payloads.
