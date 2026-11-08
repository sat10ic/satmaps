Attribution-ID: attr-satmaps-pe-ui-r2-20261101-001

Resume: exported exit_versions.json successfully. TopBand now includes the market-state line and preserves its older phase history. Holdings display the producer's exit_policy primary and hover text, with a missing-policy fallback; position sizing remains unbuilt. The public positions file contains no positions. The requested work remains incomplete: regime consumers still need reconciliation; state-strip gauges, list filters, chart brushing, lane labels, version-based exit wording, full holdings sizing, and coverage tests remain outstanding. No visual verification was performed. The working tree already contained a deleted vizScope.test.ts. Vitest and build failed at Vite startup with spawn EPERM.

Partial implementation: MARKET hero state from market_state.json; switchboard sorted and collapsed; state-panel link scroll and outline; exit-version export command; switchboard rendering test.

Old regime label and state consumers requiring review: components/regime/RegimeClock.tsx, components/regime/RegimeRailNew.tsx, lib/armed.tsx, lib/finetune.ts, lib/regimeSay.ts, views/command/TopBand.tsx, views/market/MarketLite.tsx, views/market/MarketScreen.tsx, views/tonight/TonightView.tsx. Additional regime readers include lib/conceptBreadth.ts, lib/archetypes.ts, views/today/TodayScreen.tsx and views/today/edge/footprint.tsx.

Not completed: all regime labels, state strip gauges, COMMAND/RADAR/FLOW filters, MARKET chart brushing, teacher lane label, exit wording, holdings integration, and tests covering all nine items. The specified Python executable was denied by the sandbox, so the export and Python tests could not run. No browser visual verification was performed.
