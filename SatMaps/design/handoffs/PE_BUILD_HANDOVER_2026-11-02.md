# SatMaps PE build — continuation handover

Date: 2026-11-02. **The build is incomplete. Do not report all done.**

Attribution-ID: attr-satmaps-parent-pe-handover-20261102-001

Attribution-ID: attr-satmaps-parent-pe-continuation-20261102-001

Parent: gpt-6.1-sol, Codex desktop; exact model verified from host session metadata. Executors: gpt-6-luna and gpt-6.1-terra, verified from dispatch configuration. Their latest turns ended with usage-limit errors. Availability must be retried, not assumed. No commit, push, reset, checkout or stash was performed.

## 1. Start here

Repository: `C:/Users/satta/Downloads/koreanguy/SatMaps` inside a shared, already dirty workspace. Preserve all earlier and concurrent work.

Read, in order:

1. Workspace `../AGENTS.md`, `../STANDING_INSTRUCTIONS.md`, and applicable local instructions.
2. `design/POLYMORPHIC_ENGINE_INTEGRATION_PLAN_2026-11-01.md`, especially binding owner rulings.
3. This handover; then `design/PE_TASKLOG.md` and the relevant entries in `TASKS.md`.
4. Canonical queue `design/build_graph_v2.json` and each node's brief.
5. `design/PE_UI_INTERLINK_SPEC_2026-11-01.md` and `design/agent_briefs/PARENT_PE_RESUME_REVIEW_2026-11-01.md`.

The original `design/handoffs/PE_BUILD_HANDOFF_FOR_OTHER_LLMS_2026-11-01.md` supplies background. This handover supersedes its paused-work snapshot and the earlier resume checkpoint where they conflict. Some executor reports predate later edits: verify current source and the latest evidence below.

Owner's execution split: primary agent orchestrates, reviews, personally inspects screenshots, and directs UX/UI/data visualization. Luna does bulk implementation; Terra handles mid-level work. Use this split if available. Do not delegate final acceptance to an executor.

## 2. Visual quality is an acceptance gate

**Passing tests, compiling, and producing screenshots do not establish a usable UI. Open and inspect the images yourself.**

- Capture real data at **1600×1000**, plus a narrower viewport when layout changes. Wait for data/components to finish loading. An earlier capture showed loading UI and was rejected.
- Check the whole viewport and every changed panel: hierarchy, readable type/contrast, wrapping, clipping, empty states, whitespace, chart axes/scales, labels, denominators and low-N treatment.
- A user must see the answer and next action quickly. Avoid decorative charts that bury the answer or require interpretation of unexplained jargon.
- Compare before/after, make concrete corrections, recapture, and inspect again. A class named `is-dim` or a passing screenshot script is insufficient proof of visible, useful highlighting.
- Preserve **every screen, tab, panel, chart and stock card**. Never solve clutter by deleting or merging product surfaces. Preserve navigation and user-selected NEW/CLASSIC views.
- Keep brutalist newsprint styling. Engine/research elements use ink/greys; Electric Blue is ACT-only, apart from existing brand/navigation chrome. Essential chart traces and annotations must remain readable.
- Use shared scales across comparable facets, show zero when relevant, break lines at missing values, print n on every horizon cell, and visibly distinguish n<30 without making essential copy unreadable.
- Empty data needs an honest, useful state. The current EP default can have no mature observations: do not fill a huge panel with meaningless zero lines. Explain why it is empty and offer a deliberate view of separately labelled unknown-state history.

Latest parent evidence: `design/data/rb_vision/pe_parent_r7/`. Inspect `market_light.png`, `market_switch_hover.png`, `filtered_card.png`, `tonight_light.png`, `today_light.png`, `ep_ladder_current.png`, `ep_ladder_unknown.png`, and `metrics.json`.

Earlier `pe_parent_refined` screenshots captured an unloaded panel: **not acceptance evidence**. Earlier zero-dimming captures are retained as regression evidence.

## 3. Seamless integration and links

The product must form one understandable chain:

**Market state → allowed setups → matching stocks/groups → why this stock fired → entry/size/exit → holdings/tablet/journal → outcome evidence in LAB.**

For each new feature, verify:

1. Its producer runs in the right nightly order, writes the expected schema safely, and surfaces missing/stale/error states.
2. Existing screens consume the same state and stock identity. Do not recalculate competing versions in UI components.
3. Links preserve the intended setup/symbol/filter, visibly identify the active filter, and offer a clear way back or to clear it.
4. The stock card explains the exact selected setup, its mechanism and intended state. Research/teacher signals remain experimental and attention-only.
5. MARKET group highlighting, COMMAND/RADAR/FLOW/SETUPS membership, stock-card evidence, and exit/sizing context agree. Do not merely add isolated cards or badges.
6. Shared EP/IPO outcome components use explicit adapters. Do not duplicate the whole chart or leave EP-specific wording in an IPO card.
7. LAB explains evidence status, source coverage and forward-paper results. Historical research is not a funded trading promotion.

Mouse click chain already checked: MARKET shakeout cell → `#command?eng=SAKATA_SHAKEOUT_RECLAIM` → visible 33-stock filter pill → SKYGOLD card with WHY IT FIRED. Clear-filter behavior, wider filter coverage, evidence hover, holdings/exit checks and complete keyboard behavior remain open.

## 4. Current state and evidence

| Area | Landed / verified | Remaining |
|---|---|---|
| PE_REVIEW_FIXES | Accepted. Parent independently ran 289 tests, recomputed critical sizing/theme-cap examples, and recounted rebuilt teachers/decisions. Teachers 2/113/14/16 = 145 rows; decisions 560 rows, run_status OK. | Full nightly and live/manual-book completeness unverified. Historical sizing refuses without an as-of book. |
| PE_UI | Full-width compact switchboard, plain labels, TONIGHT teacher bars, labelled legacy W3 context, current router displays, click/card chain. Latest parent typecheck, **422 frontend tests**, production build passed. | Final visual/interaction acceptance remains open; see brushing and chart-contrast notes. |
| MARKET brushing | Parent found generic VizScope clearing the member-aware setup publisher. Focused correction in `VizScope.tsx` + `PeLinks.tsx` adds `data-viz-bus-owner` and respects it in delegated pointer clearing. Latest r7 mouse test: 33 members, 19 matching groups, **40 of 59 dimmed**. | Keyboard/focus capture still records **0 dimmed groups**. Do not call this fully accessible or visually seamless. Chart is far below the switchboard; review perceptibility/persistence while scrolling. |
| EP backend | `ep_study.py`, producer integration, fill-relative horizons, dEP formation anchors, persisted-only router history. Parent independently recomputed three raw examples; JSON evidence in `PARENT_EP_THREE_EVENT_CHECK_2026-11-01.json`. | Latest source adds positive-volume/nonlocked execution checks and provenance fields; **ep.json has not been rebuilt after those latest changes**. Rebuild/validate before final UI acceptance. |
| EP UI | Shared `OutcomeHorizonLadder` + EP adapter; full-width study below hero; current router supplied rather than hardcoded; n=0 shown; row geometry/accessibility corrected. Parent inspected current and unknown-history captures. | Empty-state composition still poor; large blank plot for no mature state-specific observations. Metadata/source counts need validation after export refresh. Shared component still contains EP-specific entry/dEP wording that must be generalized before IPO reuse. |
| IPO study | New `ipo_study.py`, six tests, and additive `build_ipo.py --study-only` path exist. Parent's latest combined Python suite includes these tests. | No accepted real export, independent real-event audit, IPO adapter or rendered card. Review event definition/dedup/class market-adjustment before running/accepting. No executor completion report was written before quota. |
| State cache | Terra diagnosed warm-up differences; missing-index phase guard fixed in `market_state.py`. Parent's latest Python run includes 33 state tests. | Historical caches remain unpromoted. Do not use them as accepted EP/IPO state history. |
| Testkit/sprints | Causal exit/open timing, ruin compounding, missing-bar censoring and source-cache attribution repaired. | Full S4 taxonomy inputs and S5 full survival remain incomplete. No sprints or forward candidates accepted. |
| Integration health | Frozen lanes file preserved. Terra reported a full staged track-record rerun exited 0. | Parent has not published staged outputs or accepted full nightly health. Frozen lanes source attribution remains unresolved. |

Latest independent Python command passed **152 tests** across EP, IPO, market-state and polykit. Frontend build emitted existing Vite configuration/bundle-size warnings. These checks do not certify the open product/study requirements.

## 5. Important source and data findings

### EP

- Horizons D1/D3/D5/D10/D20, with D60 separate drift; fill session counts as D1. Both next-open and signal-high-touch entries are explicit. High-touch execution is not historical tick-exact.
- Canonical ADR is `mean(H-L, prior 20 bars) / signal close * 100`. Target is entry plus twice that signal-day ADR **in rupees**, not rebased to a gapped entry. Parent corrected this and added a regression.
- The last exported cohort contains 705 event-day price patterns and 504 dEP formations; only 3 cohort observations have saved router state. Most are UNKNOWN_HISTORY, never silently pooled into CHOPPY/EXPANDING.
- Those 705 patterns include 166 news-confirmed EP, 144 Thrust and 395 Unknown source types. Do not imply they are all confirmed earnings events. Latest source adds `event_provenance`; validate after rebuilding.
- Source now adds `execution_evidence_missing_n` for zero-volume/locked/missing execution evidence. Reconcile exclusive fill outcomes; do not double-count missing observations.
- Relevant files: `web/tools/build_ep.py`, `ep_study.py`, `test_ep_study.py`; `web/src/components/outcomes/OutcomeHorizonLadder.tsx`, its test, `epLadderAdapter.ts`; `web/src/views/ep/EpScreen.tsx`, `ep.css`.

### IPO

- `design/data/ipo_in_year_2026-09-23.csv` is a **current snapshot despite its filename**, with 239 unique symbols and listing dates 2025-09-29..2026-10-28. Current feed metadata says 205; 34 retained old-only rows account for the difference. Preserve them.
- `design/data/ipo_identity.parquet` joins the 239 symbol/listing-date identities; rows were first seen 2026-10-31. This is a retrospective reference cohort, not a contemporaneous, complete historical IPO universe.
- Do not filter by current mapped/tradable flags. Retain missing-price, suspended/disappeared and unclassified observations in coverage/censoring accounting; do not claim full delisted coverage without evidence.
- New study uses D3/D5/D10/D20/D40 and age buckets documented as zero-based half-open intervals. Review those conventions against the owner brief.
- **Review before acceptance:** `build_study` currently obtains signals from `evaluate_fn(..., {})` with an empty market index; verify impact on market-adjusted Chhirag classification. It detects a confirmed breakout at a signal close then places a next-session order: distinguish that from filling the original breakout. A hardcoded ten-session dedup rule also needs source justification or explicit treatment as an experiment.
- The study-only path updates only `ipo.json.study.ladder` through a temporary file/replace. Inspect it before execution. Normal `build_ipo.py` main deletes/rebuilds `ipo_series`; do not casually run that broader path.

### Historical router caches

- `states_cache.json` vs `states_cache_candidate_r5.json`: 9 router differences and 191 phase differences, 194 joint disagreements; 372 days-since-flush differences. Do not call all 194 router disagreements.
- Original single-pass 700-row tail lacked warm-up; candidate used earlier causal chunks. Candidate also assigns FAILED_RALLY on 124 dates missing NIFTY index inputs. The guard fix does not rewrite old artifacts.
- Audit `saved_to` and the run log disagree; candidate was not promoted. NIFTY history starts 2023-11-01; historical ETF membership/provenance also has limitations. Use persisted exact-session states for primary exports until a justified replacement is reviewed.
- See `design/agent_briefs/TERRA_PE_ROUTER_CACHE_REVIEW_2026-11-01.md`.

### Frozen lanes and track record

- Preserve `design/data/decisions/decisions_2026-11-02.json` and its index/ledger. It lacks a provable `source_session`; generation date/content is not permission to invent one or overwrite frozen paper history.
- Nightly originally ended BUILD_DEGRADED for lanes/track record. Original track-record Errno 22 is unreproduced; do not claim its OS cause is known or fixed.
- Terra reported a full no-limit staged run: `_track_full_stage_v1.json` and `_track_full_stage_full.json` under `design/agent_briefs/`, session_end 2026-10-30. Reported counts: 11 published days/2,100 rows; 147 full-history days/115,519 rows. Independently validate before safe publication. Canonical/frozen files were reported unchanged.
- `TERRA_PE_INTEGRATION_HEALTH_2026-11-01.md` still describes the earlier limited probe and may lag the final full-run message. The staging files are the checkable evidence.

## 6. Ordered restart queue — each needs a pass/fail gate

1. **Stabilize current UI/EP work before adding more.** Pass: independent typecheck/tests/build; fresh captures with data loaded; no clipping, misleading state or lost screens. Fix empty EP state and inspect narrow layout.
2. **Finish brush interaction.** Pass: real mouse and keyboard/focus tests, visible meaningful matching/nonmatching groups, clearing restores state, NEW/CLASSIC choice stays unchanged. Current mouse pass does not cover keyboard failure.
3. **Refresh EP export.** Pass: latest schema/provenance/execution fields in actual JSON; fill denominators reconcile; existing study fields remain; three raw-bar checks still reproduce; current/unknown-state UI agrees with source.
4. **Complete IPO backend and adapter.** Pass: resolved signal/class/age/dedup semantics, real export, missing/censored coverage, independently recomputed examples, same shared UI grammar, IPO screenshot acceptance. Do not claim PIT certification from the current identity snapshot.
5. **Complete cross-screen links.** Pass: state link, setup filter and clear, row/card/evidence, exit and sizing, holdings and companion, LAB study source/status all exercised. Check sparse/stale/missing data as well as happy paths.
6. **Resolve testkit acceptance inputs.** Pass: genuine S4 taxonomy inputs and full S5 survival or explicitly named blocked scope. Never label halving-only sensitivity as full survival validation.
7. **Then run eligible sprints / wrappers / teacher coverage / forward paper** according to the canonical graph. Preserve source/data provenance, trial ledger and unknowns. No strategy promotion from spent retrospective data.
8. **Integration health.** Pass: independently validate staged track record; address source-less frozen lanes without rewriting history; run an authorized, nonconcurrent nightly and report remaining degradation honestly.

Still queued: PE_WRAPPERS_ASOF, PE_TEACHER_COVERAGE, PE_SPRINTS, PE_FORWARD_PAPER, and PE_VLM. VLM requires owner login/billing approval and the EOD window; do not start it merely because other nodes exist.

## 7. Tools and commands

Python: `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`.
Node/npm: `C:/Program Files/nodejs/node.exe`, `npm.cmd`. Run frontend commands in `SatMaps/web`.

Existing preview was started at `http://127.0.0.1:5198/`. Check availability; **do not stop existing services** on 8181/4173/5197/5198.

From SatMaps root, parent screenshot helper:

```powershell
& 'C:/Program Files/nodejs/node.exe' design/agent_briefs/PARENT_PE_VISUAL_CHECK_2026-11-01.cjs http://127.0.0.1:5198 design/data/rb_vision/<fresh-tag> market,ep,tonight,today
```

The helper opens the group disclosure, tests mouse/focus, clicks through to a card, and captures EP current/unknown views. It supplements personal inspection; it does not certify usability. Use a new output directory to retain evidence. Chrome DevTools could not attach; the repo's installed isolated Playwright was used.

Scoped Python verification:

```powershell
& 'C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe' -m pytest -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_handover_next web/tools/test_ep_study.py web/tools/test_ipo_study.py web/tools/test_market_state.py tools/testlab/polykit
```

Frontend: `npm.cmd run typecheck`, `npm.cmd test`, `npm.cmd run build`.

Inspect before running producers: `web/tools/build_ep.py`; IPO additive path is `web/tools/build_ipo.py --study-only`. Do not run multiple full-universe jobs together: the full staged track-record run drove observed free RAM below 1 GB.

## 8. Non-negotiable continuity rules

- Never read/print/copy `.env`, tokens, credential files or auth stores. No OpenRouter spending. No paid product-model calls without the owner's required authorization.
- No git commit/push/reset/checkout/stash. Do not delete unrelated files or reset the shared dirty tree.
- If apply_patch fails, stop and report the exact failure. No PowerShell/Node/git-restore editing workaround. A reviewed fresh assignment must use verified current context.
- Grade context; hard vetoes require an explicit manual never rule. ULTRA_HIGH remains the owner's 2% risk / 12% heat / 8 positions. No silent money-math policy changes.
- Studies are not vetoes. Use PROMISING-IN-STATE / WEAK-IN-STATE / UNPROVEN / INSUFFICIENT-N; forward paper is the judge. The locked year is spent, not a fresh holdout.
- Update graph/TASKS/task log as work changes. Append attribution records with real model identity and a real matching report. Some reports/ledger entries from the last interrupted wave still need reconciliation; do that before marking nodes DONE.
- Owner wants prompt handoffs from existing evidence. Do not reopen implementation while merely drafting a handover.

## Copy/paste instruction for the next LLM

Continue SatMaps from `C:/Users/satta/Downloads/koreanguy/SatMaps/design/handoffs/PE_BUILD_HANDOVER_2026-11-02.md`. Preserve the dirty workspace and all product surfaces. Prioritize screenshot-led UI/UX and data-visualization acceptance, seamless producer-to-screen integration, and working links across MARKET, lists, stock card, holdings and LAB. Primary agent personally reviews visuals; use Luna for bulk work and Terra for mid-level work if available. Start with the ordered restart queue, verify current code rather than trusting stale reports, and do not declare completion from green tests alone.
