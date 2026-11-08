# PE UI state-label review

Attribution-ID: attr-satmaps-terra-pe-ui-state-20261101-001

Model: gpt-6.1-terra; host: Codex desktop subagent; identity basis: host_verified by parent dispatch. Parent owns screenshot acceptance and the shared ledger.

The PE router and phase now remain the primary market-state display when available. The W3 dip-buy state, its timeline and ledger are labelled as distinct legacy-model information. Missing router data is labelled unavailable rather than replaced by an unlabelled legacy state. The SKYGOLD snipe reason `RECOVERY: day 4 after the flush` is displayed with a `Legacy W3 dip-buy state` prefix; underlying reason text is preserved. A missing W3 state in the snap-back gate is shown as not read rather than no flush. MarketLite labels its derived W3 timeline and avoids size reassurance when breadth is missing. The footprint legend no longer describes an ink swatch as blue.

Source files edited: `web/src/lib/armed.tsx`, `archetypes.ts`, `conceptBreadth.ts`, `regimeSay.ts`; `web/src/views/market/MarketLite.tsx`, `BreadthRiver.tsx`; `web/src/views/today/edge/EdgeDrawer.tsx`, `footprint.tsx`; `web/src/components/regime/RegimeClock.tsx`, `RegimeRailNew.tsx`. Focused tests edited or added: `web/src/lib/conceptBreadth.test.ts`, `ledgerOneSource.test.ts`, `web/src/components/viz/concepts.test.tsx`, `web/src/components/regime/RegimeRailNew.test.tsx`. Existing `finetune.ts` and `TodayScreen.tsx` were reviewed but not edited. PhaseStrip and TonightView remain assigned to the other executor.

Verification from `SatMaps/web`: `npx tsc --noEmit` passed; `npx vitest run src/lib/conceptBreadth.test.ts src/lib/finetune.test.ts src/lib/ledgerOneSource.test.ts src/components/viz/concepts.test.tsx src/lib/uxAuditFix.test.ts src/components/regime/RegimeRailNew.test.tsx` passed 49 tests in 6 files. Vite emitted its existing config-loader warning. An earlier test run failed on two changed expectations; the source wording and test expectation were corrected, then the final run passed. No trading calculations, screens, navigation or charts were intentionally changed.

Limitations: parent screenshot, card-chain and accessibility acceptance remain outstanding. The legacy 10-session phase strip is inferred from W3's last flush, not PE router history; MarketLite labels it accordingly. `market_state.json` does not provide a historical phase sequence, and PhaseStrip's fallback is owned by the other executor. No independent browser visual inspection or full frontend suite/build was run in this task.
