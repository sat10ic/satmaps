# SatMaps Desk Apprenticeship — implementation specification

Attribution-ID: attr-satmaps-desk-apprenticeship-spec-20260921-208

Historical Attribution-ID: attr-satmaps-desk-apprenticeship-brief-20260921-208

The historical alias above satisfies the prior append-only ledger record whose completion report points here; its model/role attribution is corrected by `attr-satmaps-desk-apprenticeship-terra-correction-20260921-210` in the work log.

## 1. Objective and decision boundary

Replace the dense route-first prototype presentation with a readable **Desk** whose EOD hero is the theme/industry heatmap, and a historical **Practice** apprenticeship. The work changes information architecture, layout, visual treatment, interactions, and presentation tests. It retains existing frozen data, rule/ledger contracts, offline bundle, provenance, zero-fabrication, and append-only decision semantics.

## Greenfield presentation boundary

Attribution-ID: attr-satmaps-desk-apprenticeship-greenfield-20260921-212

Attribution-ID: attr-satmaps-desk-apprenticeship-greenfield-complete-20260921-213

Build a clean-slate presentation in proposed `design/desk_v2/`: `desk_v2.html` entry, `desk_v2.css` scoped tokens/components, `desk_v2.js` root/state owner, `adapters/` for audited payload/domain contracts, and `views/` for shell, heat hero, candidate, quadrant, monitor, review, practice and journal. Do **not** patch, copy, import, restyle, wrap, overlay, or co-render legacy `design/prototype/rts_game.html`, `rts_app.css`, or legacy renderers/global state. Reuse builders/payloads and validated pure domain contracts only through audited adapters; no legacy DOM, global state, or CSS side effects cross the boundary. Legacy is a frozen isolated artifact for rollback, never a mixed renderer.

The first deliverable is one complete EOD session: read the market → industry/theme → constituent → decision. It must make a beginner able to identify the question, inspect group evidence, select any accessible constituent, read evidence for/against/unknown, and record `WATCH`, `ACT` (hypothetical plan), or `SKIP` (reason required). It never forces a name or daily lesson.

**Certain:** `rts_data.js` declares `source_disclosure`, `universe.basis`, and `universe.disclosure` that its `top-4 by rs63_pp within 8 of 332 industries` cohort was frozen at 2026-09-18 EOD and is not point-in-time; keep that exact disclosure in discovery/context views using this payload. This does not characterize every underlying market store. Practice must only use a point-in-time historical bundle before it hides future data. No product surface may imply real order placement, actual fill, institutional identity, or P&L success.

## 2. Binding contracts and non-goals

| Binding | Implementation rule |
|---|---|
| Commands | Preserve canonical `WATCH`/`ACT`/`SKIP`, `workflowPhase`, data/execution/review states, append-only decision records, and `SKIP` reason requirement. `ACT` remains `DIRECT` or `CONDITIONAL` hypothetical plan. |
| Evidence | `null`/missing renders `—` plus source-specific reason. Never zero-fill, smooth, interpolate, fabricate history, aggregate from absent members, or convert OHLC into `ACTUAL` execution evidence. |
| Ranking/filtering | Only `VALIDATED_PRODUCTION_RULE` may rank/filter. New visual order is alphabetical or source-declared only. Display filters never change metric denominators unless an explicit, labelled cohort-mode control changes analytical population. |
| Risk | Keep risk unavailable/policy-not-supplied visibly unavailable. Retain internal unavailable risk fields and no-sizing boundary. |
| Gamification | Reward evidence handling and traceability only. No P&L, speed, streak, return pressure, urgency, tool locks, supply heat, casino effect, fictional terms, or forced daily lesson. |
| Accessibility | Minimum body size 16px. Pixel type only for wordmark, compact labels, glyphs, selection and motion. Keyboard, touch, screen-reader, and reduced-motion parity are release gates. |
| Availability | Desk functionality remains available regardless of Career stage. Practice availability is declared by bundle state, never faked. |

Rejected chrome: 8px body copy, fog as a meaning carrier, hand-card wall as primary task, and supply/heat game mechanics. Pixel work belongs to identity, feedback and rendering—not legibility or priority.

## 3. IA, routes, and current-to-new map

| Current route | New home | Change |
|---|---|---|
| `stack` | Desk / EOD: constituent workspace after group selection | no forced candidate; selected constituent opens one question |
| `dossier` | Desk / EOD: chart + evidence + inspector | central chart, contextual coach, compare on demand |
| `map` | Desk / EOD: hero Themes | flat heat grid default; optional pixel/isometric/list lenses |
| `quadrant` | Research: Quadrant | raw continuous scatter, not an action gate |
| `intraday` | Desk / Live Monitor | observes only predeclared plan/data state |
| `dispatch` | Desk / Weekend + Journal | review and export, no retrospective rewrite |
| `guru` | Library | searchable secondary source, never a wall before a decision |
| `events` | Research / Events lens | source-labelled catalyst context |
| new | Practice / Career | blind PIT session and process rubric; no Desk lockout |

Top shell: `Desk` (EOD, Live Monitor, Weekend Review), `Research` (Quadrant, Events, Library), `Practice`, and `Journal`. EOD opens the hero Themes heatmap with compact market context and a next-action prompt. Route change preserves pinned symbol, comparison set and current source session. A selection hidden by a lens/filter remains selected; render a persistent “Selected: SYMBOL — hidden by [lens/filter]” chip with **show selected** and **clear selection** actions. Never silently clear it.

## 4. Shared interaction, state and visual system

### 4.1 Store contract

Create an independent v2 presentation store; do not duplicate payload truth or extend legacy state:

```js
presentation: {
  workspace: 'desk'|'research'|'practice'|'journal', deskMode: 'eod'|'live'|'weekend',
  selectedSymbol: string|null, selectedThemeId: string|null, hoveredId: string|null,
  compareIds: [string|null, string|null], lens: 'flat'|'pixel'|'iso',
  metric: 'rs63_pp', displayFilter: {...}, cohortMode: 'source-default',
  quadrant: { x: 'rmv_raw', y: 'rvol20', trails: false }, coachDismissed: {},
  practice: { bundleId, visibility, stage, decisionId }
}
```

Desk v2 owns one new presentation store. A `saved_record_adapter` reads legacy decision/plan records and route labels into v2 records without importing/extending legacy presentation state or globals. Preserve legacy decision fields exactly; migration is idempotent and emits `migration_source_version`/`migration_target_version`. No persistence is assumed until a real persistence layer exists.

Events: `selection.changed`, `selection.hidden`, `theme.drilled`, `lens.changed`, `metric.changed`, `cohort.changed`, `decision.recorded`, `plan.locked`, `practice.revealed`, `coach.opened`, `journal.reviewed`. Reducers are pure and return state plus analytic intent; renderers receive view models only. DOM handlers never calculate metrics.

### 4.2 Shared selection and inputs

Click/tap selects. Enter/Space activates focused card/point/tile. Escape closes transient inspector/coach and returns focus to invoker. Arrow keys move a roving focus through ordered points/tiles; Home/End go first/last; `C` adds/removes compare only when focus is on an eligible visible entity; `/` focuses search. Ignore shortcuts in `input`, `select`, `textarea`, `[contenteditable]`, and dialog text. Touch uses 44×44px targets and a visible **Inspect** affordance on every tile/point/card; long press may be an equivalent shortcut, never the only path. Hover previews with a named tooltip; selection persists independently. Selected = 2px pixel outline + label + `aria-selected=true`; hover = 1px outline only. Colour never carries either state alone.

Pixel interaction budget: selection snap 120ms, tooltip/focus reveal 120ms, panel expand 180ms, map/camera transition 240ms maximum. One 2–4px pixel burst may appear on selection, never on metric value, command, or result. `prefers-reduced-motion` removes movement/burst but keeps persistent outline, text labels and state announcement. No auto-play, flashing, easing loop, or motion that changes data interpretation.

### 4.3 Source strip, coach and states

Every analytic page begins with a compact source strip: source mode, as-of session, cohort/universe basis, metric version, provenance, and availability. Selecting a term opens an in-place **Context Coach**: plain-language definition, unit/formula, source, interpretation boundary, and link to raw evidence/library. It is non-modal on desktop, bottom sheet on touch, and does not cover the selected chart point.

All components implement `loading`, `available`, `missing`, `stale`, `wrong-session`, `duplicate-session`, `build-degraded`, `empty`, and `unavailable-policy` states as applicable. Missing source fallback is a neutral card with exact absent input(s), source request/action, and no aggregate/value. Do not substitute nearest session, zero, default range, old tile, or simulated population.

## 5. Element specification

Each element below has purpose, data/layout, interaction/state/event, and acceptance.

### Shell and status

**Purpose:** orient without consuming chart space. **Data/layout:** left wordmark/workspace tabs; centre source strip; right mode, motion, search and selected count. One 56–64px desktop row; wraps into two rows above content on narrow view. **Interaction:** tabs use roving tablist keys; state is `workspace`, `deskMode`; mode switches retain decisions and selection. **Acceptance:** primary EOD action is recognizable within three seconds; no chart begins beneath sticky chrome; body text 16px+; keyboard route/focus return works.

### Brief

**Purpose:** one answerable context question before group exploration. **Data/layout:** regime, session/source condition, agenda sentence, one “what changed?” evidence card, contextual selected-group summary when present, and **Explore industries**. **Interaction:** acknowledge is optional and never a gate; click/Enter focuses the hero heatmap. **State/event:** `brief.viewed`; unavailable regime says why. **Acceptance:** no blank ACK wall; no numeric claim without source label.

### Candidate queue

**Purpose:** choose from full accessible universe without treating rank as buy advice. **Data/layout:** selected candidate plus compact queue; expand “all names” with searchable alphabetical/source-declared order, membership/omission counts and cohort disclosure. **Interaction:** select, pin, compare; filters are display-only and show “displaying X; analytics remain source cohort N.” **State/event:** `selectedSymbol`, `displayFilter`; selection survives filtering. **Acceptance:** a blocked/ineligible name stays non-actionable; no new sorting/rank rule; full list reachable in two actions.

### Central price chart

**Purpose:** answer “what did price, base and activity do?” **Data/layout:** 60–70% of decision width; candles, MAs, one provenance-labelled AVWAP, base bounds, RMV tags display-only, y ticks, volume scale, crosshair/readout. No extra sensor overlays. **Interaction:** pointer/keyboard date scrub; tooltip gives date, O/H/L/C/V, source/session, and annotation. Compare overlays require deliberate `C`/compare action and named scale. **State/event:** `chart.hoverDate`, `selectedSymbol`; chart view model derives only from OHLC/events/metrics stores. **Acceptance:** hover readout works with pointer and arrow keys; values match source bar; exact formula/window/basis conflict (the observed 7.31% card vs 6.8% chart discrepancy) blocks a unified label until reconciled, otherwise labels both separately.

### Evidence rail

**Purpose:** make a decision auditable. **Data/layout:** beside/below chart: three equal sections: Evidence for, Evidence against, Unknown/unavailable; each item has source/provenance, date, short explanation and raw drill. Six pillars map here without hiding conflicting evidence. **Interaction:** expand details, jump to chart annotation/raw field. **State/event:** `evidence.opened`; no score. **Acceptance:** each candidate has all three headings even when empty; absence stays absence; terms are coach-linkable.

### Plan and W/A/S decision

**Purpose:** record disciplined next action. **Data/layout:** fixed decision footer after evidence: `WATCH — keep under observation`, `ACT — record hypothetical plan`, `SKIP — record why`. `ACT` requests direct/conditional, trigger, invalidation and reason from existing approved fields only; unavailable risk remains stated. **Interaction:** keyboard W/A/S opens respective controlled form; confirm writes append-only record; Undo is only pre-confirm close. **State/event:** existing `decision.recorded`, `plan.locked`; no reward. **Acceptance:** SKIP reason required, ACT never claims an order/fill, choice weights visually equal, and a no-action completion is valid.

### Inspector and compare

**Purpose:** give detail without duplicating the desk. **Data/layout:** right inspector follows selected symbol/theme; compact summary then raw evidence disclosure; comparison tray holds two selected entities. **Interaction:** pin/select sync from every surface; compare uses synchronized cursor and declared independent/shared axes. **State/event:** `selectedSymbol`, `selectedThemeId`, `compareIds`; hidden selection disclosure applies. **Acceptance:** inspector never defaults to an unrelated pinned name; compare does not create a ranking or suppress missing fields.

### Quadrant — raw tightness/activity scatter

**Purpose:** compare structure and activity, never issue an action verdict. **Data/layout:** default raw continuous scatter. X = raw RMV/tightness metric from its declared source/version, **reversed so higher contraction/tightness is to the right**; Y = `rvol20` continuous activity ratio. Axis labels state definition, unit, domain, direction and source/session. Axis domain is actual available metric domain for the selected source cohort, with a visible exact range; no invented cutoff, percentile, normalisation, or zero imputation.

**Interaction:** hover/keyboard point inspection, shared selection/compare, search-to-focus, and optional pointer lasso. Keyboard lasso is a checklist: focus point → Space mark; arrows navigate; Space toggles; Enter opens selected-list; Escape clears draft. It changes only display selection, never eligibility/rank/filter. Reference guides may appear only as dashed “research guide — not a rule” lines when no ledger-bound split threshold exists. If a future approved coordinate version supplies thresholds, it must show experiment/version and retain raw coordinate labels.

**States/events:** point with one missing coordinate is omitted from plot and listed in “Unplaced (N)” with metric-specific reasons; both missing stays there. `quadrant.selectionChanged`, no filter event. Trails are off by default; enable only when PIT history exists for every plotted observation, session control is explicit, and future dates are excluded. Otherwise show unavailable, no trail. **Acceptance:** corrects misleading axis placement without changing formula; no semantic four-quadrant gates; raw x orientation and y unit are announced; selected point shared with chart/theme; empty/unplaced data disclosed.

### Theme and industry heatmap

**Purpose:** hero EOD surface: answer “which groups deserve inspection, and why?” Market → industry/theme → constituent → candidate workspace is the visible drill path. **Data/layout:** compact regime/source context and next-action prompt above default **flat readable tiles**. Tiles are industry group → sub-industry, alphabetical/stable, with name, one selected lens value, availability/provenance, detector evidence and eligible/total/coverage. Lens control: Strength, Change, Breadth, Participation, Tightness, Catalysts, Coverage. One selected metric controls colour. `colourScale` metadata is `{metricKey,metricVersion,domain:[min,max],transform:'linear',paletteVersion,cohortBasis,validFrom,validTo|null}`; it is fixed across time/drill/flat/pixel/iso/list within its version. Missing metadata renders neutral tiles and `scale unavailable: metadata missing`; never silently rescale. Pixel/isometric/list are optional identical-data lenses, never alternate analyses.

**Coverage and degenerate scale:** `coverage` is `null` when its denominator is unknown, never `0`. A colour scale with `min===max` renders a neutral single-value tile/legend, never normalizes or divides by zero. Null scale metadata renders neutral tiles with the reason.

**Interaction:** click/tap tile selects; Enter drills; double-click is a shortcut only; breadcrumb/back restores stable parent; search filters display only; compare selects up to two; time scrub changes only declared source session; linked Quadrant opens with matching theme/constituent context; **why this group?** opens component evidence and near misses. Inspect is always visible. **State/events:** `selectedThemeId`, `theme.drilled`, `metric.changed`, `displayFilter`, `time.changed`, `detector.changed`; selected hidden tile disclosure applies. **Acceptance:** flat hero is default, stable across same bundle, all lenses produce identical metric values, drill/breadcrumb/back/search/compare/time/linked-quadrant work on keyboard/touch, and selecting a constituent opens—not auto-selects—the candidate workspace.

**Declared descriptive analytics:** implement when exact inputs exist; none ranks, filters or changes decision eligibility.

| key | exact reducer | invalidation |
|---|---|---|
| `median_rs63_pp` | median valid member `rs63_pp` at as-of; equal member weight | no valid values |
| `delta5_median_rs63_pp` | median of `rs63_pp(current) - rs63_pp(t-5)` for current/five-session member intersection | no matched valid members |
| `breadth_above20` | valid `above20 === true` / members with valid `above20`; show valid/total | missing MA state |
| `delta5_breadth` | matched-member current breadth minus matched-member t-5 breadth | missing matched MA states |
| `median_rvol20` | median valid `rvol20` | no valid ratio |
| `rmv_distribution` | sorted list/quantiles of valid raw RMV; no invented bins | no raw RMV |
| `event_count` | distinct E1 `event.id` dated `<=asOf` with source member/theme link | missing id/date/link |
| `observed_value_concentration` | max valid constituent observed traded value / sum valid observed traded value | absent field or denominator ≤0; no proxy |

Every card shows formula/window/version/source, `eligible / total / coverage`, cohort basis, unit and provenance. Current reviewed paths verify per-unit `rs63_pp`, `rvol20`, `above20` and replay in `rts_data.js`; `rts_metrics.js`/`rts_histories.js` are raw-RMV stores; `rts_events.js` is event store. PIT membership, stable event linkage, and per-member observed traded value are not verified here: their analytics render unavailable until schema exists.

**Hot/Emerging research detectors:** display-only proposed config, not installed/promoted production rules. `HOT v0`: current median RS pp `>0`, cross-group percentile `>=75`, breadth `>50%`, median RVOL `>=1`. `EMERGING v0`: prior matched median RS pp `<=0`, current-minus-prior5 median RS pp `>0`, matched breadth delta `>0`, current median RVOL `>=1`. These arbitrary proposed cutoffs are labelled `PROPOSED / UNCALIBRATED`; predeclared config includes version, cohort basis, cutoffs, coverage floor, source versions and effective date. Until a coverage floor is chosen/versioned, categorical labels are withheld and raw component evidence remains. Missing component = `INSUFFICIENT_DATA`; conflicting components = `MIXED`; empty set is honest. Hot measures strength/participation, not turnover/popularity; multi-theme membership remains overlapping and disclosed. Detectors show components, near misses and why-this-group; never auto-rank/filter/roster/size/action. Calibration: PIT fixed universe → predeclare config/coverage → historical study → ledger record → owner promotion.

```js
// Illustrative only; no market values.
{ themeId:'subindustry-id', parentId:'industry-id', asOf:'YYYY-MM-DD',
  source:{payload:'rts_data',metricVersion:'v',pitMembership:false}, cohort:{basis:'source-default',eligible:null,total:null,coverage:null},
  colourScale:{metricKey:'rs63_pp',metricVersion:'v',domain:[null,null],transform:'linear',paletteVersion:'v',cohortBasis:'source-default',validFrom:'YYYY-MM-DD',validTo:null},
  metrics:{median_rs63_pp:metricVM,delta5_median_rs63_pp:metricVM,breadth_above20:metricVM,delta5_breadth:metricVM,median_rvol20:metricVM,rmv_distribution:metricVM,event_count:metricVM,observed_value_concentration:metricVM},
  detector:{id:'EMERGING-v0',status:'PROPOSED_UNCALIBRATED'|'INSUFFICIENT_DATA'|'MIXED',components:[]}}
// metricVM = {key,label,value:null,unit,formula,window,asOf,source,provenance,availability,reason,cohort,version}
```

“Participation proxy; not buyer identity/intent” is permanent copy. Do not claim smart money.

### Live Monitor

**Purpose:** observe a predeclared plan only. **Data/layout:** plan status, trigger/invalidation conditions, approved source condition, last observed state and evidence timeline. **Interaction:** no create-plan action; links back to original EOD decision. **State/event:** reads existing execution/data states; `monitor.viewed`. **Acceptance:** source absence is `UNAVAILABLE`; no order, fill, chase, or live-data implication.

### Weekend Review, Journal and Library

**Purpose:** review process and retrieve evidence. **Data/layout:** Weekend shows decision timeline, frozen evidence, calibration/source cards and journal entries; Library is search-first, cited, collapsible secondary reading. **Interaction:** filter journal display only, inspect source, export existing records; review never mutates pre-reveal decision. **State/event:** `journal.reviewed`, `library.searched`. **Acceptance:** decision/reveal linkage is one-to-one, historical outcome labels retain execution/data state, no “passed/rejected” rule expands beyond existing contract.

### Practice and Career

**Purpose:** historical apprenticeship without pressure. **Data/layout:** one blind PIT candidate, source/date visibility indicator, chart/evidence rail, W/A/S decision, then evidence-labelled reveal and process rubric. Career exercises: Analyst classification; Trader plan/trigger/invalidation; Desk Lead priority/theme exposure/risk review; PM regime allocation/review/experiments; Founder operating model/compliance/research pipeline. **Interaction:** choose session when bundle declares availability; reveal follows pre-reveal decision only. **State/event:** `practice.visibility`, `practice.decisionId`, `practice.revealed`; no daily requirement. **Acceptance:** no future bars or post-session membership before reveal; reveal never edits decision; no P&L/speed/streak score; stages do not lock Desk/research tools.

## 6. Metric/provenance schema and renderer boundaries

Every displayed metric view model must contain `{key,label,value,unit,formula,window,asOf,source,provenance,availability,reason,cohort:{eligible,total,coverage,basis},version}`. `value` is nullable. Renderer may format but may not derive.

Audited reuse candidates are payload stores `design/prototype/rts_data.js`, `rts_metrics.js`, `rts_histories.js`, `rts_ohlc.js`, `rts_events.js`, the reference offline builder, and validated pure domain contracts only. `rts_atlas.js` DOM renderer is prohibited; only independently audited pure geometry/data logic may be adapted. New presentation paths are `design/desk_v2/desk_v2.html`, `desk_v2.css`, `desk_v2.js`, `adapters/{payload_adapter,domain_adapter,saved_record_adapter}.js`, `views/{shell,heat_hero,candidate,quadrant,monitor,review,practice,journal}.js`, and `tests/`. No legacy UI path is a presentation dependency.

## 7. Acceptance, testing, rollout and rollback

Amend presentation assertions rather than preserve obsolete semantic fingerprints. Retain behavioural tests for all canonical states, blocked names, commands, decision/reveal immutability, no-fill states, no zero fabrication, deterministic build and network zero. Add:

1. Pure reducer tests: no display filter changes cohort denominator; selection survives lens/filter; migration idempotence.
2. Semantic visualization tests: quadrant raw-axis reversal/labels/unplaced list; heat one-colour-one-metric/fixed-scale/denominators; chart bar/readout provenance; missing source fallbacks.
3. Interaction tests: keyboard/touch/roving focus, compare, drill/back/search, reduced-motion parity, no chart occlusion.
4. PIT practice test: future bars/members/events unreachable before reveal; reveal does not mutate decision.
5. Deterministic offline build: `node tools/build_desk.cjs`, including its twice-build and smoke checks; bundle remains within declared release budget or budget amendment is approved.
6. Human usability test: run the V00E matched-session protocol after artifact is complete. Results remain **unverified** until conducted; this gate does not block autonomous implementation/test completion, but blocks a claim that beginners understand it.

Rollback: preserve/open the old whole artifact separately. Build and validate a separate offline `desk_v2.html`; switch entry only after acceptance. Save-record/route-label adapters may migrate identifiers without legacy markup. Never mix legacy CSS or renderer with Desk v2. No decision/data rollback mutation.

## 8. Open decisions / stop conditions

Stop and seek owner decision before changing money/risk/sizing behaviour, a rank/filter rule, a threshold that changes eligibility/action, cohort policy, persistence backend, external source feed, tool lock/reward, or coordinate-normalized quadrant. The declared descriptive reducers and proposed research detector configurations are authorized implementation scope; where inputs are absent, render their specified unavailable state and continue independent slices. Stop unified depth/base wording until the 7.31% versus 6.8% formula/window/basis conflict is reconciled. Do not infer heat analytics absent their required membership/history/event/value schema.

## 9. Risk register and mitigation order

All numeric cutoffs below are design proposals, not measured findings or production rules. Ordinary reversible implementation proceeds without blanket reapproval; only the explicit stop conditions above require an owner decision.

| ID | Risk / trigger | Mitigation implementation | Fallback | Test / evidence | Gate / owner |
|---|---|---|---|---|---|
| R1 | Hot/Emerging cutoffs look authoritative while uncalibrated | Version/hash the predeclared detector config and criteria; chronological purged evaluation, fixed PIT cohort, sensitivity run and held-out period before a promotion request | `PROPOSED / UNCALIBRATED`, components/near misses only; no label if coverage config absent | config hash/version test; PIT chronology/purge test; held-out report artifact | research owner promotes; never auto-promote |
| R2 | Non-PIT/survivorship membership supports market-wide claim | availability-dated taxonomy/membership including delisted/suspended states; disclose sampling/cohort basis on every context surface | fixture/source-cohort disclosure; no market-wide or historical claim | temporal join includes/excludes tests; disclosure DOM test | data owner supplies PIT membership |
| R3 | Missing history/coverage becomes hidden certainty | metric-specific valid/total denominator; matched member sets; version coverage floor before categorical labels; no imputation | `— unavailable` with missing input/reason | null/denominator/matched-set tests | implementation proceeds per independent metric |
| R4 | Visual encoding changes meaning | canonical pure reducers; fixed scale metadata/units; quadrant truth table for x reversal, overlap, missing and zero/equal domain; data-lens parity | neutral flat/list rendering with exact reason | semantic visualization and parity snapshots | UI reviewer |
| R5 | Beginner does not understand task | scripted matched/counterbalanced tasks; record decision error and task time separately; revise task/coach when failures found | artifact ships labelled human-usability unverified | V00E protocol records; capture review | human evidence required only for comprehension claim |
| R6 | Pixel treatment and dense chrome harm reading | 16px body, heat hero priority, compact status strip, progressive inspector disclosure, native screenshots at target widths/zoom | flat/list lens and no decorative motion | screenshot, zoom, keyboard, reduced-motion checks | accessibility/UI reviewer |
| R7 | Detector induces overtrust/bias | for/against/unknown rail; why-this-group conditions; explicit not-buy/not-rank/not-size copy; PIT pre-reveal tests; no P&L/streak reward | suppress detector label; retain raw components | copy/command boundary and future-data tests | product owner for any rule change |
| R8 | Rich visualizations regress performance | declare target hardware/density; measure warmed p95; bounded motion; flat/list analytical equivalent | auto-select flat/list only for rendering, preserving same values | warmed performance capture and reduced-motion run | performance reviewer |
| R9 | Feed stale/outage becomes live claim | named source only; timeout/session/freshness checks; cached observation visibly `STALE` | `UNAVAILABLE`, no simulated live state | stale/wrong/duplicate-session fixtures | data source owner |
| R10 | Persistence/migration loses decisions | append-only records; idempotent legacy migration; backup/export before migration; explicit migration report | preserve legacy read-only records and disable write action with reason | migration replay, export/import and no-loss tests | persistence owner |
| R11 | Graph/docs DONE drift | artifact and human gates recorded separately; source manifest hash; canonical adapter/sync then `python design/build_graph.py --pick` discipline | mark documentation/prototype complete but usability unverified | manifest/determinism/checklist evidence | graph maintainer |

### Staged mitigation order

1. Land R3/R4/R6 with the current frozen prototype: view models, null states, fixed scales, hero layout, parity and accessibility checks.
2. Land R7 and R11: decision boundaries, PIT concealment tests where available, source manifest and separate artifact/human status.
3. Land R1/R2 only when their source artifacts exist; leave detectors display-only/unavailable otherwise.
4. Land R8/R9/R10 independently when the relevant rendering, named feed, or persistence surface is introduced.
5. Run R5 after the artifact is complete; report results without an efficacy claim until human evidence exists.

The descriptive static cohort map may proceed now with its explicit limited-universe disclosure. Disable only unsupported historical detectors/trails, never the whole hero. Descriptive detector validity is separate from predictive validation: predeclare target, horizon, baseline and cost model only if making a predictive claim. No statistical recipe guarantees a promotion. `APPROVED` UI means a named rule's validated scope/version only; it never means safe to buy.
