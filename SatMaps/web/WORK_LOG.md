
## 2026-10-11 IPO tab (branch ipo-ep-rebuild)
- Built IPO tab (verdict-first board, KPI strip, ECharts cohort/strip+brush/treemap, diagram-design funnel, Deepvue IPO panel, Learn drawer with lifecycle map, verdict flowchart, shape glyphs, casebook). Data: tools/build_ipo.py; check: tools/check_ipo.cjs. Docs + screenshots: audit_20261010/ipo_rebuild/.

## 2026-10-11 Median replacement, Phase 1 (branch ipo-ep-rebuild)
- Group returns money-weighted (turnover, 25% cap) + share up + spread; ranks by leaders (top 3/20%); phases money-weighted vs Nifty 500, calming re-tuned to 3/8 (16%/15% weekly change); group reactor = share surging + busiest stock; market line = Nifty 500. Median kept for liquidity gate and Chop. Checks + screenshots: audit_20261010/median_replacement/RESULT.md. Open: turnover weight drifts from sector indices (3.8 vs 1.5 pts); bad-print guard needed.

## 2026-10-11 Breadth / Market Monitor review (plan only)
- Legacy Breadth inventory (13 instruments, file:line), previews 07/07b, markets.ashwinraghavan.com study, Stockbee items; proposal for a MARKET tab + 9 decisions: audit_20261010/breadth/MARKET_MONITOR_PLAN.md. Backtest next after approval.

## 2026-10-11 MARKET tab + median replacement second pass (branch ipo-ep-rebuild)
- Weighting cap^0.7 x turnover^0.3, 10% cap (tools/weights.py; Tradetm mcap snapshot 2026-09-18): sector vs NSE index mean gap 1.51 (median 1.50). Bad-price guard (20% unexplained move): RELIANCE x10 test changes 0 groups. Cards sort by the shown number. Calming 5/4 -> 14.7%/13.8% weekly change.
- MARKET tab (tools/build_monitor.py, check_monitor.cjs; src/views/market): verdict DEFENSIVE since 2026-09-10, calm K=8 -> 8.7 changes/yr (raw 45.5); 30-day named table, 4% clusters, % above 40/50/200 with turns, sector table, highs/lows names, thrust/FTD/distribution log since 2016, Learn. Today's market score replaced by the verdict line. Docs + screenshots: audit_20261010/breadth/build/.

## 2026-10-11 Merge leaders-setups into ipo-ep-rebuild
- Merged 4ec3e2a3f (auto-merged: TodayScreen, EdgeDrawer, ACTIVITY_LOG, .gitignore; both kept). Re-ran build_leaders on the new weighting (market trend template 19.2% of 1,226). Market tab shows the market-wide trend-template % (monitor.json tt). Today 'Above 50-day avg' = MARKET liquid universe (34.2%). Theme-panel breadth x-axis no longer labels index 0 (0%/date collision). tsc + check_ep/ipo/today_slice/monitor/median pass; browser checks Today/Market/Map/IPO/EP/Leaders 0 console errors, 0 overlaps.
