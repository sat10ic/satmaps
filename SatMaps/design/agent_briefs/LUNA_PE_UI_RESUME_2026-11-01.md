# PE_UI resume — parent-authored partial accounting

Attribution-ID: attr-satmaps-luna-pe-ui-resume-20261101-001

Executor: gpt-6-luna, Codex desktop subagent, host_verified by dispatch configuration. The executor hit its usage limit before writing its report; the parent records observed changes and independently checked evidence here. The node is not complete.

Changed files: `web/src/components/pe/PeEngine.tsx`, `PeLinks.tsx`, `pe.css`, `peR2.test.tsx`, `pe.test.tsx`; `web/src/lib/polyEngine.ts`; `web/src/views/market/MarketScreen.tsx`; `web/src/views/tonight/TonightView.tsx`, `tonight.test.tsx`.

Landed: MARKET removes duplicate state/phase tiles while retaining LAB's full vector; four equal switchboard columns use the content width; setup name/count share one row above a common-scale bar; experimental status appears before the board; Hurst is presented as trend persistence; several setup labels are plain words. TONIGHT has four teacher aggregate bars linked to MARKET and an unavailable-breadth branch without size reassurance. MARKET switch clicks navigate to COMMAND with the setup filter. Empty hover-member handling was changed, but brushing is not accepted from that source edit alone.

Parent independently ran typecheck, all 31 frontend test files (**417 passed**), and production build (passed; existing Vite configuration and bundle-size warnings). Parent inspected rendered 1600×1000 MARKET, TONIGHT and COMMAND captures in `design/data/rb_vision/pe_parent_ready/`. The setup click reached `#command?eng=SAKATA_SHAKEOUT_RECLAIM` and showed `Shakeout reclaim (33 stocks)`. Twelve navigation entries remained visible; engine-blue scan and page-error lists were empty for those captures.

Parent's subsequent `pe_parent_card_chain` capture also verifies the filtered SKYGOLD row opens its card with WHY IT FIRED and both Sakata explanations.

Remaining: a stray `pe-strip-note` is still rendered and wraps across three lines despite the executor's removal claim. Several setup names still contain TAG/arch jargon. Nuanced W3/router wording, RegimeClock/BreadthRiver and phase fallback review is unfinished; Terra hit its usage limit during that task. MARKET hover test recorded zero `.is-dim` elements, so linked brushing remains unaccepted. Evidence hover, holdings, clear-filter behavior and filter coverage across the COMMAND wheel/other lists still require verification. Stock-card price traces and essential chart annotations need stronger contrast. No screens, cards or charts may be removed to solve layout.

## Resumed executor update

Attribution-ID: attr-satmaps-luna-pe-ui-resume-20261101-001

Model identity: gpt-6-luna · Codex desktop subagent · `host_verified` by parent dispatch. Scope: `web/src/**`; this report only. No shared ledger, graph, task log, producer, or route/nav definitions changed.

Additional files changed: `web/src/components/pe/PeEngine.tsx`, `PeLinks.tsx`, `pe.css`, `peR2.test.tsx`, `pe.test.tsx`; `web/src/lib/polyEngine.ts`, `polyEngine.test.ts`; `web/src/views/market/MarketScreen.tsx`, `SectorHeatView.tsx`; `web/src/views/radar/GroupConstellation.tsx`; `web/src/components/viz/concepts.css`; `web/src/views/tonight/TonightView.tsx`, `tonight.css`, `tonight.test.tsx`.

Landed: removed the rendered strip note; mapped the observed DEP/UR/IPO/WIB/deep-base labels into plain setup names and moved setup IDs into hover text; presented Hurst as “Trend persistence”; kept late-base grading out of hard-veto logic unless the data explicitly sets `veto`; added four shared-scale teacher totals to TONIGHT; and made unavailable breadth report unavailable sizing context. PhaseStrip now shows router phase history only from `market_state.json`; a missing/loading sequence is labelled unavailable/loading, with the older regime phase in hover only. TONIGHT labels its separate phase history “Legacy dip-buy timeline · inferred from last flush.”

MARKET setup hover now passes actual fired symbols to the current NEW group constellation: matching groups keep full opacity; groups without a member match dim, including all groups for an empty selected member set. The user's NEW/CLASSIC choice stays stable. A visible cue and deliberate “Open group chart” control open the existing collapsed chart disclosure. MARKET setup clicks navigate to COMMAND with `?eng=<SETUP_ID>`.

Verification: `npm run typecheck` passed; `npm test` passed (32 files, 420 tests); production build passed. Build retains existing Vite config warning and >500 kB chunk warning. A prior fresh screenshot review predates the latest brushing and note removal; parent visual recapture/acceptance remains pending. No claim of node completion.

Still open: parent must inspect fresh MARKET/TONIGHT screenshots and verify rendered brushing, click/filter/card chain after this update. Terra owns nuanced old W3/router wording for `armed.tsx`, `finetune.ts`, `regimeSay.ts`, `conceptBreadth.ts`, `archetypes.ts`, `TodayScreen.tsx`, `footprint.tsx`, plus RegimeClock/BreadthRiver review. Evidence hover, holdings, clearing the filter, COMMAND wheel coverage, and stock-card trace/annotation contrast remain outside this executor's verified evidence.
