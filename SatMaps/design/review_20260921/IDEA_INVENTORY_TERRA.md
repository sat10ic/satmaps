# SatMaps V1 Idea Inventory — retain V1, reject V2/game direction

Attribution-ID: attr-satmaps-v1-ideas-terra-20260921

## Decision

**Certain:** retain original `market_map_2026-09-21.html`: the beginner funnel (Tonight, Map, Stock Story, Watchlist) plus the existing Pro Cockpit. Do not build the Desk v2 clean-slate, RTS/campaign, gamification, or V2 replacement IA. Extract only V1-compatible evidence, safety, compact-explanation, and presentation treatments below. This is an inventory, not an implementation plan or runtime audit.

## Evidence boundary and method

| Evidence class | Meaning used here |
|---|---|
| **Implemented-context evidence** | SatMaps README describes the generated offline map, four views, filters, history store, radar, dossier/chart and existing IPO/EP detector families. It is repository documentation, not a fresh browser/code audit. |
| **Document self-claim** | A design document says a function, data file, payload, detector, or parser exists. Retained only as a dependency lead; it is not independently verified here. |
| **Proposal / hypothesis** | A requested treatment, threshold, UX pattern, or alpha idea. It cannot change V1 ranking, gates, sizing, or trade language until point-in-time outcome testing and owner approval. |

Read-completeness: all physical lines in the four requested files were read. `VISION_V2_2026-09-19.md` is one physical line containing literal `\`n` separators; its full 9-section content was read. The feature matrix has literal `\`n` content after line 44; all of that content through Part K was read.

## V1 placement map

| V1 surface | Retained role |
|---|---|
| Tonight | Plain-language tape, no-trade state, compact decision funnel and guarded action summary. |
| Map + Pro Cockpit | Theme context, optional evidence lenses and RMV×Activity treatment; no new Board/atlas. |
| Stock Story / Dossier | Trade-plan safety explanations, raw T2 provenance, one AVWAP, lineage and small visual treatments. |
| Pro Radar / IPO family cards | IPO/EP/deal evidence filters and tickets; no invented event score or trigger. |
| Watchlist + history store | PIT review/replay, plan adherence and outcome-scorecard experiments, then only calibrated promotions. |

## Deduplicated inventory and disposition

| Idea family (all source proposals absorbed) | V1 decision / UI placement | Dependencies and rationale | Sources |
|---|---|---|---|
| **Safety before alpha:** ADTV participation cap in sizing; low-liquidity confidence cap; GSM/ASM gate; circuit/T2T/ladder hazards; stop-width/ADR guard; triggered-already anti-chase; distance-from-high/z/LoD overextension; regime risk governor | **Keep/adapt.** Stock Story/Dossier Trade Plan HUD and Tonight status; gates remain explicit. | Needs authoritative surveillance source, real liquidity inputs, one `computeLevels` source, regime policy and tests. These protect execution, unlike a speculative signal. Do not adopt suggested numeric caps/thresholds without calibrated/owner-approved policy. | Feature Matrix G6/G7/F6–F10, F17–F18 (lines 44–48); VISION §6 (line 1); README 102–114. |
| **Six-pillar explanation / compact decision funnel:** environment → theme → base → fresh/institutional → trigger → risk; Edge Stack/counts; beginner plain-English rows | **Adapt, not replace.** Use original Tonight as the compact funnel: tape, leading themes, shortlist count, risk/no-trade statement; each drills into Map, Stock Story, Watchlist, or Pro Radar. Do not create a V2 Stack tab or second product. | Existing payload; COIL/ACCUM rows must say unavailable until calibrated. The concept reduces cognitive load but V2’s replacement IA conflicts with retaining V1. | Feature Matrix Part E–F (lines 48, 54); VISION §§1–4, 7–9 (line 1); README 28–31. |
| **Plain-language, provenance-bound narration:** nightly brief; Watch/Act/Skip wording; watch-outs; intentional no-trade state; changes since last session; concise dispatch | **Keep/adapt.** Tonight and Stock Story. Templates only: every clause links to a field, null is omitted/named; retain existing decision gates. | Existing payload and Watchlist semantics. No free-text market claims, automatic recommendations, invented summaries, or mandatory pre-market feed. | Feature Matrix Part H (line 56); Event Board 61–73, 133–143; VISION §§1,4 (line 1). |
| **Pattern/composite discipline:** COIL (RMV/tightness/efficiency plus only validated additions); ACCUM (reactor history/direction, ACCUM_IN_BASE, pocket pivot/burst); BASE (stage/base geometry); THRUST (range expansion); labelled conjunction near pivot | **Defer as hidden experiments; keep existing raw V1 evidence visible.** If validated, show one compact readiness explanation on radar/dossier, granular fields only in drawer. | Snapshot replay + PIT scorecard; standalone tests, interaction-ablation, regime/liquidity splits, shuffled-date check, adequate sample. No hand-set weights, automatic gate, or scoring from third-party formulas. | Feature Matrix G1–G7, patches F1–F5 (lines 5–45); Part D (line 48); Part G (line 55); VISION §§4–6 (line 1). |
| **RMV/reactor time-series analytics:** RMV slope; reactor-vs-price divergence; net ACCUM−DIST pressure; RMV×ADR; Coil×Activity 2×2; sparkline/gauge/activity lens | **Keep/adapt in stages.** First: Stock Story sparkline/history and existing activity colour lens. Later: a Pro Cockpit lens—not a replacement screen. | Historical per-session measures; scorecard calibration for thresholds. These preserve V1 surfaces while making existing sensors intelligible. | Feature Matrix Part G (line 55); VISION §3, §6 (line 1); README 102–114, 123–129. |
| **Base/lifecycle refinements:** forming/breaking/running/played; wide base; prior-leg/PB/depth; inside bar; failed-poke marker; young/proven-leader distinction | **Keep/adapt.** Dossier base annotations and radar/card evidence; lifecycle is explanatory until tested. | Reuse existing base store/detectors. Do not mechanically detect HnS/C&H; do not import unverified Pine rules. | Feature Matrix G1, F10, external scripts, Part E (lines 5–12, 47–48); VISION §6 (line 1); README 90–96, 102–110. |
| **Indicator cleanup:** correct/rename/delete fake ADRMAX band; optional real ADRMAX, ChopScore, earnings AVWAP, persistency; one source of truth; skip ML/strategies | **Keep cleanup; defer new indicators.** Chart keeps existing EMA/base/AVWAP scope; a real range-expansion marker is Dossier T2 only after validation. | Exact source/formula and outcome study. Do not claim a `±1.5 ADR` band is ADRMAX. Retain Python-emitted RMV/Burst rather than JS duplicates. Skip dml/lorentzian/mfe/rp and six strategy ports. | Feature Matrix G8/F11–F14 (lines 46–47). |
| **Theme/RS presentation:** sector/industry RS, peer context, RRG/scatter, theme heat, terrain/map richness | **Keep Map + Pro Cockpit.** May add a restrained heat lens; no V2 Board/campaign atlas/terrain simulation. | Current hierarchy/history stores. Peer ranking and fundamentals require an authoritative external feed; until then omit. | Feature Matrix external scripts/F18 (line 47); VISION §§2–3 (line 1); README 56–88, 125–137. |
| **IPO event context:** listing clock; real listing age; IPO base/setup/breakout; geometry, quiet volume, percent-to-pivot; too-new named absence; IPO context | **Keep/adapt in Pro Radar/IPO family card, with Stock Story drill-down.** Add a compact `New Blood` filter/section only if its join exists. Display facts, status labels and provenance; never rank newly invented IPO scores. | Listing calendar, V1 IPO detectors, versioned geometry import, PIT `available_at`, named absence. The event document self-claims finer assets; validate separately. | Event Board 7–29, 56–59, 105–121, 131–143; README 90–96, 123–129. |
| **EP event context:** filed-session timing; event-day gap/range/ED low HELD/BROKE; delayed/circuit-stalled; AVWAP/EMA reset; catalyst/evidence line; EP×IPO golden marker | **Keep/adapt in Pro Radar and Stock Story.** Three fact bands—reacting, delayed, reset—with source line. Golden is a display-only intersection with definition stated. | Earnings event + `ep_earnings` PIT join, staleness/coverage labels, no trigger/rank. Port signature/delayed detector only under its stated review gate. | Event Board 17–20, 56–84, 125–143; Feature Matrix G5 (line 44). |
| **Single AVWAP event treatment:** precedence EP reacting session → IPO listing → 40D low; one line, shape/word provenance, no backfill | **Keep.** Dossier chart only; it already aligns with the documented V1 chart rule. | Python/PIT computation, pane-window check, accessible events list; verify active code separately. Do not draw multiple competing VWAPs or use color alone. | Event Board 76–94, 111–121; README 102–110. |
| **Institutional deals:** bulk/block tickets, T2 5-day footprint, theme aggregate, exact client labels | **Defer data integration; preserve a future V1 detail slot.** Do not use as an accumulation score or standalone signal. | Separate NSE daily ingest, PIT `available_at`, exact-match curated client classes, short-window honesty. | Event Board 96–103. |
| **Confluence and event-board UX:** source-count/detector hits, live counts/zero states, off-cohort label, R strip/LOW_SAMPLE, `ideas to research` footer | **Adapt selectively in Pro Radar/Stock Story.** Add source-count/provenance; retain V1 navigation. No new V2 shell or separate interaction grammar. | Event payload/store; denominator/MIN_N rules; action gate. | Event Board 30–74, 123–129. |
| **History/replay:** mini history boxes, flow replay, session scrubber, blind historical decision-before-reveal, journal/review calibration | **Keep/adapt in Watchlist/history.** Blind replay and plan-adherence review are worthwhile later V1 utilities, only if PIT bundle exists; no game score surface. | Snapshot store, PIT bundle, recorded pre-reveal decision and calibration review. | README 41–47, 123–129; Feature Matrix Part I (line 57); VISION §6 (line 1). |
| **Accessibility/motion/graphics:** FLIP animation, warm ivory/ink, informative shape+word cues, reduced motion, explicit unknown/absence, lineage/tooltips, no colour-only status | **Keep/adapt.** Preserve V1’s map character with lightweight transitions, strong text/shape semantics, source tooltips and named data gaps. | Existing design tokens/a11y review; motion opt-out. No evidence-quality theatre that changes trading urgency. | README 64–67, 129; Event Board 32, 69–94; Feature Matrix Parts J/K (lines 58–59); VISION §4 (line 1). |
| **Game/campaign skin:** territories/settlements, fog/RTS cards/radial menu, turn dial, sound, weather, scouting/drag commands, cinematic flythrough, 3D/voice/chat/atelier | **Drop for V1.** The only salvage is semantic: named unknowns, deliberate (not urgent) interactions, and subtle accessible regime mood. | These require a new interaction model and risk obscuring evidence. Existing Desk surfaces remain the product. | Feature Matrix Parts J–K (lines 58–59); VISION §§2–3, 7–8 (line 1). |
| **Gamification:** process streaks, no-trade acknowledgement, skill tree, boss tape, quest journal, replay score | **Drop as a V1 feature.** Retain only non-rewarding review fields (plan recorded / outcome / followed plan) if a journal is built. | Must never reward risk, P&L, speed, or risk escalation; nevertheless the game framing is out of scope. | Feature Matrix Part I (line 57). |
| **V2 architecture/rebuild:** clean-slate Desk adapter, new shell/views, V2 module graph, five-screen IA, template extraction, payload contract | **Drop.** V1 uses its existing builder and offline output. Apply only the general principles: one computation source, versioned/provenanced payload, no duplicate formula. | The V2 execution map explicitly owns a separate presentation boundary and legacy freeze; it is incompatible with the requested V1 retention. | Desk map 5–50; VISION §5, §8 (line 1); README 34–52. |

## Explicit non-negotiables carried into V1

1. Reuse/import finetuned IPO/EP geometry and detector outputs; never re-derive them in a second implementation.
2. Data is point-in-time labelled. Post-close EP filings roll to the next trading session; missing data is `unavailable` with a reason, not zero/placeholder.
3. Event tickets, deal records, experimental composites and event intersections are display/evidence, not rankings, triggers, or recommendations.
4. Every result statistic names denominator and low-sample condition. Every threshold/weight requires calibration; no fabricated proxy when data is absent.
5. The trade plan remains safety-first: visible liquidity/regime/gap/circuit/surveillance limits, and action still remains user-controlled.
6. Keep one offline builder / one computation path. A V1 presentation patch must not duplicate detector math in JavaScript.

## Source-specific coverage checklist

| Requested document | Coverage |
|---|---|
| `FEATURE_MATRIX_2026-09-19.md` | Groups 1–9; F1–F18; composites/redundancy/hypotheses/backtest; pillars/beginner stack; RMV/reactor; narration; gamification; strategy UI; showcase synthesis. |
| `DESIGN_EVENT_BOARD_IPO_EP_20260920.md` | Existing assets, two-wing ticket schema, interactions/hard rules, AVWAP precedence, deals, reuse ledger, E1–E3, cohort limits, later pick-ups/corrections/settings. |
| `DESK_V2_EXECUTION_MAP.md` | All queue nodes, ownership/testing/review rules and frozen-legacy boundary evaluated as V2-only; no V1 implementation action inferred. |
| `VISION_V2_2026-09-19.md` | North star, funnel, five-screen inventory, disclosure, architecture, graph mapping, kill list, migration and definition of done evaluated; only V1-compatible principles retained. |

## Unresolved owner choices

1. **Scope:** choose whether IPO/EP stays in existing Pro Radar/IPO family cards with Stock Story drill-down (recommended V1 fit) or also gets a compact Tonight callout; a standalone V2 replacement page is excluded.
2. **Safety policy:** approve exact liquidity participation, low-liquidity, stop-width, anti-chase, regime, and surveillance rules only after source/data audit and a worked sizing example.
3. **Research promotion:** choose the minimum outcome evidence and sample policy that can promote COIL/ACCUM/THRUST/BASE or RMV/reactor interactions from hidden experiment to V1 display.
4. **Visual direction:** the lead recommendation is to refine V1's current dark dashboard with modern typography, linked charts and purposeful motion. Parchment/pixel-game styling is not part of the V1 proposal.

## Limitations

**Unverified:** this report did not execute the map, inspect the builder, validate cited data stores, or audit runtime implementation; another assigned audit must determine what is actually landed. Counts, line references inside source documents, and assertions of active/dormant assets are reported as source claims unless the SatMaps README itself describes the V1 capability.
