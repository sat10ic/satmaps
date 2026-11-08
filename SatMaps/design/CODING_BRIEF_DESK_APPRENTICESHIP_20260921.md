# Coding brief — IMPLEMENT A CLEAN-SLATE PRESENTATION REBUILD, NOT A RESKIN

Attribution-ID: attr-satmaps-desk-apprenticeship-brief-20260921-208

Build the specification in `SPEC_DESK_APPRENTICESHIP_20260921.md`. Preserve existing engine formulas, source data, ledger status, universe, and execution/risk semantics. The specified descriptive reducers and proposed research detector configurations are in scope; never repurpose them into rules. Amend the build graph through its canonical adapter before graph execution.

Create `design/desk_v2/` as a new root, entry, styles, components and presentation store. Do not patch/copy/import/restyle/wrap/overlay legacy `rts_game.html`, `rts_app.css`, legacy renderers, DOM or global state. Reuse audited payload/builders and validated pure domain contracts through adapters only. Legacy is an isolated rollback artifact, never co-rendered. Fail the proposal if it suggests a CSS patch, old shell reuse, or mixed rendering.

## Verified starting point and commands

Working root: `C:\Users\satta\Downloads\koreanguy\SatMaps`.

| Job | Command | Pass |
|---|---|---|
| legacy baseline only | `node tools/build_desk.cjs` | exits 0; records unchanged legacy artifact baseline |
| proposed Desk v2 build | `node tools/build_desk_v2.cjs` | proposed command; must build separate `desk_v2.html` deterministically |
| contract/UI regression | `node tools/verify_rts_game.cjs` | exits 0 |
| chart/events | `node tools/test_v17_chart_events.cjs` | exits 0 |
| honest state | `node tools/test_v26_honest_state_matrix.cjs` | exits 0 |
| monitor | `node tools/test_v25_live_monitor.cjs` | exits 0 |
| migration | `node tools/v23_migration_check.cjs` | exits 0 |
| production artifact | open `design/build/desk.html` offline | network 0, no page errors |

Only the legacy commands are verified present. `tools/build_desk_v2.cjs` and its v2 harness are proposed deliverables; do not run legacy green gates and claim Desk v2 passed. Existing green gates prove legacy contract/build behaviour, not beginner usability or new UI behaviour.

## Exact takeover order

1. **Baseline.** Run the verified legacy baseline commands above and archive their concise output with the working branch. Proposed v2 commands run only after implementation. If one fails, diagnose before presentation work.
2. **Graph amendment and queue.** Amend/sync the canonical graph through its adapter first, then from SatMaps root run `python design/build_graph.py --pick` and execute only the returned node sequence. Do not apply that amendment in this documentation task.
3. **Adapter first.** Create the independent v2 store and audited data/domain adapters; migrate saved decision/plan records only, never legacy presentation state. Add reducer tests for saved schema v3 legacy records and idempotent migration. Do not wire persistence.
4. **One EOD vertical slice.** Make Themes the EOD hero: shell, source strip, compact market context, flat heatmap, lenses, detector evidence, drill to constituent, then candidate workspace with chart, three-part evidence rail, Context Coach, W/A/S and inspector. Preserve domain/data contracts; rebuild rendering from scratch. Capture desktop and narrow layouts. No forced name.
5. **Selection fabric.** Wire symbol/theme/compare selection across chart, queue, map, quadrant and heat view. Implement hidden-selection disclosure before any display filters/lenses.
6. **Research views.** Build raw quadrant linked from hero Themes, then heatmap drill/search/compare/time scrub, then optional pixel/isometric/list lenses. Implement specified descriptive analytics and `HOT v0`/`EMERGING v0` only as proposed uncalibrated display detectors with components/near misses; never use them for actionable ranking/filtering. Each uses shared pure view models and exact metric metadata. Do not ship an analytics card whose input is absent.
7. **Monitor/Weekend/Journal/Library.** Build new views against adapted domain data; preserve append-only/reveal behaviour. Keep library secondary/searchable.
8. **Practice.** Add only after a declared PIT bundle can satisfy concealment/reveal tests. Career is process exercises with no availability lockouts.
9. **Regression and manual QA.** Run all gates, new semantic visualization checks, offline artifact review and reduced-motion/key/touch checks. Then conduct the human protocol if participants are available; report it separately as unverified otherwise.

## File plan

Create the new source tree only:

- `design/desk_v2/desk_v2.html`, `desk_v2.css`, `desk_v2.js`
- `design/desk_v2/adapters/{payload_adapter,domain_adapter,saved_record_adapter}.js`
- `design/desk_v2/views/{shell,heat_hero,candidate,quadrant,monitor,review,practice,journal}.js`
- `design/desk_v2/tests/{structure,payload_parity,e2e,quadrant_semantics,theme_heat_semantics,practice_pit}.cjs`
- proposed new `tools/build_desk_v2.cjs` and v2 test harness; these are not present yet.

The legacy source/artifact stays unchanged as a baseline only. `rts_atlas.js` renderer is prohibited; only a dependency-audited pure geometry/data utility may be reimplemented or adapted without importing its DOM/render behaviour.

Use source files shaped as single-responsibility modules but compiled/inlined by the independent v2 offline builder. Routine build adaptation is permitted when it preserves the offline contract; document and test it. Do not claim native browser ES-module loading unless adopted and verified. Keep pure input/output adapters, no DOM in reducers, no formula in view code, no fetch/network dependency. Update the proposed `tools/build_desk_v2.cjs` manifest when a module is inlined; build must remain deterministic.

## Implementation invariants

- Keep payload metric formula/window/version and provenance in every visual model. A renderer may not invent range, history, zero, threshold, population, rank or sort.
- Quadrant: raw RMV x-axis reversed (higher contraction right), actual source domain, y `rvol20` continuous; unplaced list for any missing coordinate; research-only guides unless ledger-bound; trails PIT-only and explicit.
- Heat: EOD hero flat tile default; Strength/Change/Breadth/Participation/Tightness/Catalysts/Coverage lenses; one colour = one selected metric; versioned fixed scale metadata stable across time/drill/lens; neutral unavailable tiles when metadata missing; display eligibility/total/coverage; source cohort remains denominator under display filtering; pixel/iso/list lenses show same values. Implement specified descriptive reducers when inputs exist; detector labels stay proposed/uncalibrated display-only.
- Pixel: 16px body; glyph/header/selection/motion only; 120/180/240ms budget; selected and hover distinct in text, outline and ARIA; reduced-motion parity.
- Decision: keep W/A/S names and semantics, reason/plan requirements, append-only decision/reveal, no scoring/reward.
- Keep source disclosure that the existing cohort is not PIT. Never claim smart money or buyer intent; activity is a participation proxy.

## Required new tests (pass/fail)

| Test | Must fail when |
|---|---|
| `test_desk_presentation_state.cjs` | migration changes a decision; selection clears when hidden; display filter changes analytic denominator |
| `test_quadrant_semantics.cjs` | x is not raw/reversed/labeled; missing coordinate plots; a cutoff becomes an action gate; trail exposes future history |
| `test_theme_heat_semantics.cjs` | multiple metrics drive colour; scale varies silently; coverage absent; flat and lens values differ; selection does not sync |
| `test_practice_pit.cjs` | future data is visible before reveal; reveal rewrites decision; a career stage hides Desk tool |
| `test_v2_structure.cjs` | legacy stylesheet/DOM/render import occurs; more than one state owner; token/component scope leaks |
| `test_v2_payload_parity.cjs` | adapter changes payload/null/provenance semantics |
| `test_v2_e2e.cjs` | hero heat navigation cannot reach constituent, candidate and decision without legacy UI |

Add screenshot/DOM assertions for 16px body, chart clear of shell, 44px touch targets, source strip, keyboard focus, and reduced-motion stable state. Do not use a former semantic-fingerprint baseline as a reason to retain clutter; recapture it only around retained contract semantics.

## Definition of done

The offline artifact provides a complete EOD session with the Desk hero heatmap, raw linked quadrant and optional pixel lenses; all shared selection/state, provenance, missing-data, keyboard/touch/reduced-motion and no-leak behaviour are automated; existing behaviour tests and deterministic build pass; the user can inspect captures and a new build artifact. Human beginner results are clearly marked unverified until the V00E protocol is run.

## Stop conditions

Stop work at the affected slice and amend the graph/spec—do not silently proceed—when a needed metric schema/PIT membership/history/event linkage is absent, a formula conflict is found (including depth/base 7.31% versus 6.8%), a change alters ranking/filtering, or a request introduces risk, rewards, locks, persistence, external source or new cohort policy. For missing declared descriptive inputs, render unavailable and continue independent slices. Proposed graph amendment: add nodes `PRESENTATION_ADAPTER → EOD_THEME_HERO → SELECTION_FABRIC → QUADRANT_SEMANTICS + THEME_HEAT_SEMANTICS → PRACTICE_PIT → HUMAN_USABILITY`; amend/sync through canonical adapter then run `python design/build_graph.py --pick`; it is proposed only and not applied.

## Risk-first implementation gates

Implement R3/R4/R6 first: per-metric denominator/matched-set reducers, null and coverage states, fixed scales/units/quadrant truth-table, hero hierarchy, 16px body, responsive inspector and parity checks. Then implement R7/R11: for/against/unknown and detector boundary copy, pre-reveal tests where data permits, manifest evidence and separate artifact/human status.

R1/R2 are data-dependent: add availability-dated membership/taxonomy, delisted/suspended states, chronological purged detector evaluation, fixed PIT cohort, sensitivity/held-out report and predeclared config hash only when source artifacts exist. Until then detectors are display-only proposed components or `INSUFFICIENT_DATA`. Implement R8/R9/R10 independently when performance measurement, named live source, or persistence is introduced; preserve flat/list analytical fallback, explicit stale/outage state, append-only migration, backup/export and no-loss tests.

No ordinary reversible UI/test/documentation change needs blanket reapproval. A money/risk, action eligibility, ranking/filtering, external source, persistence policy, reward/lock, or cohort-policy change follows the existing stop condition.

The static descriptive cohort map may ship with its limited-universe disclosure. Disable unsupported historical detector/trail features only, never the whole heatmap hero. Do not claim prediction without a predeclared target, horizon, baseline and cost model; `APPROVED` labels name validated rule scope/version and never mean safe to buy.

## Attribution correction

Attribution-ID: attr-satmaps-desk-apprenticeship-terra-correction-20260921-210

Historical Attribution-ID: attr-satmaps-desk-apprenticeship-brief-correction-20260921-209

The documentation work in records `attr-satmaps-desk-apprenticeship-brief-20260921-208`, `attr-satmaps-desk-apprenticeship-brief-correction-20260921-209`, and `attr-satmaps-desk-apprenticeship-hero-heat-20260921-208` was executed by `gpt-5.6-terra` in Codex desktop as an executor. Their earlier model/role fields are corrected by the append-only ledger record below; the documents contain no application or graph implementation.
