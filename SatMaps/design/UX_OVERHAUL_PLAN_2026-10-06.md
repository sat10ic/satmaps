# SatMaps — complete UX overhaul plan

Date: 2026-10-06 (Asia/Calcutta)
Attribution-ID: attr-satmaps-root-ux-overhaul-plan-20261006-001
Status: OWNER-AUTHORIZED FEATURE REBUILD PLAN — 2026-10-10 amendment in §17; implementation acceptance remains open

## 1. Recommendation

Reorganise SatMaps around clear tasks and visual evidence. Preserve its capabilities, indicators, approved newsprint appearance and trading engine. Replace the present combination of dense dashboards, repeated prose, ambiguous labels and hidden context with one coherent interface that anyone can learn and operate.

**No beginner/advanced segregation.** Every user gets the same features, truth and operating paths. Detail is layered by relevance, not by expertise. Optional explanations must not require an LLM.

The overhaul is complete only when every section has a clear purpose, understandable results, discoverable controls, preserved indicator access and verified task paths. A copy pass or attractive preview is insufficient.

### Scope and authority

- User request: a complete UX overhaul plan in Markdown.
- Canonical requirements: consolidated spec §22 and the owner’s 2026-10-06 no-segregation correction.
- Audit baseline: [combined audit](AUDIT_S70_S16_S73_VISUAL_2026-10-06.md), including S70/S16/S73, stock-card regression and universal usability sections.
- PC/laptop only. Preserve shared accessibility and historical evidence.
- This plan proposes presentation and interaction changes. It does not admit new detectors, alter account inputs, change ranks/entry/stop/target/size, enable providers/models or place orders.
- Implementation must reconcile existing graph owners through the loop contract; the UX packet IDs below are work packages, **not new graph nodes**.
- Source file locations below are bounded candidate edit locations, not permission to rewrite whole files.

## 2. Why the current interface fails

The audit supports five structural causes:

1. **No reliable reading order.** Market summaries, ribbons, warnings, codes and methodological prose often appear before useful results.
2. **Different concepts are mixed together.** IPO membership, EP event evidence, price structure, entry setup and trade readiness are conflated.
3. **Essential context disappeared during decluttering.** ADR Max is hidden; Reactor history has no shell host; the drawer suppresses base/average/volume layers and annotations.
4. **Disclosure is inconsistent.** Necessary facts are buried, but technical diagnostics and repeated caveats dominate ordinary operation.
5. **Completion evidence measures the wrong things.** Tooltip coverage, DOM presence and different component builds do not prove comprehension or a coherent release.

The remedy is not to remove warnings, delete features or replace all technical terms with vague synonyms. It is to give each fact a clear name, purpose, place and route.

### What this plan does not assume

No claim that all data are stale, all features are broken, every setup has admitted geometry, or a Pine script is an authoritative SatMaps engine. Missing data and research limitations stay visible. Saved captures cannot certify the current release.

## 3. End-state operating model

### One interface, three information layers

| Layer | Visible content | Interaction |
| --- | --- | --- |
| Result | Purpose, data stamp, selected result, essential chart/metrics, next condition and warning/refusal | Always visible in the relevant view |
| Evidence | Indicator definitions/history, setup checklist, source provenance, event/listing identity | Explicitly labelled detail, available to everyone |
| Method | Exact formula, detector version, research assumptions, exclusions, raw diagnostic fields | Named disclosure or existing Research/Health home |

Do not create “simple” and “expert” products. Do not make information inaccessible because it is secondary. A user must be able to discover every supported feature through navigation, search or a clear detail link.

### Distinguish these facts everywhere

| Fact | Example of its role | Must not imply |
| --- | --- | --- |
| Cohort | IPO membership / listing kind | A confirmed IPO base |
| Event | Earnings/news filing and evidence status | A verified EP without evidence |
| Structure | Flat base, VCP, flag, pullback | Buy readiness |
| Entry setup | The owning engine’s defined entry condition | An actual order or fill |
| State | Forming, condition met, extended, failed, not evaluated | Universal certainty across rules |
| Plan | Admitted entry/stop/target and sizing inputs | Safe execution or validated edge |

These are conceptual labels, not a new detector schema. Adapters must preserve existing identities and source fields.

### Common journeys

- **Discover:** market/group → stocks → selected stock → setup/chart → Watch or return.
- **Inspect a known name:** search → stock detail → evidence/plan/refusal.
- **Screen:** choose rule → review matches/exclusions → inspect stock.
- **Study IPO/EP:** Lab cohort/event view → selected case → chart/state/evidence → admitted plan or missing-input state.
- **Review:** Record/Research → population and period → outcome → case evidence.
- **Monitor:** Watchlist → observation age/status → stock/source detail.
- **Understand a result:** visible definition/evidence first; optional Explain/Analyst separately.

No journey requires completing another unrelated screen first.

## 4. Navigation and shell

Preserve the approved newsprint shell and current top-level routes initially. Do not combine a navigation rebrand with the first repair packet.

1. Keep stable page names, active state and Back/return behaviour.
2. Organise the existing More menu into labelled groups for related routes; keep every route reachable and keyboard-operable.
3. Add descriptive search aliases: users can find “new listings”, “earnings events”, “group comparison”, “past outcomes”, “data status” and indicator names without knowing internal route names.
4. Keep a compact global session/data status. Put full breadth and source diagnostics in their own homes.
5. Show the current screen’s purpose and local observation date near its results.
6. Preserve route/filter/selection across stock-detail open/close. Returning must not reset the task.
7. Do not add a second stock drawer, parallel Lab, new feed or alternative state store.
8. If a new navigation topology is needed after testing, propose it as a separate preview deviation. Do not silently abandon approved previews.

**Acceptance:** every current route has a navigation/search home; Tab/Enter/Escape work; no menu clips at desktop/laptop widths; no essential route is hidden behind an unexplained icon.

## 5. Shared components and rules

Reuse current components where practical; do not establish another UI framework.

### A. Screen heading

Purpose → local data date/status → primary controls. A short sentence answers what the screen helps the user compare. No introductory manual.

### B. Result list

Named item → setup/state or selected metric → concise factual reason → small comparable graphic → visible detail action. Preserve counts and access to all results through filtering/paging where necessary.

### C. Stock detail

Setup identity and evidence status → chart → current condition → invalidation → plan/refusal → essential metrics. Details include source/history and definitions.

### D. Metric readout

Name + value + unit + meaning + observation date. Use a concise first-use definition and keyboard-accessible explanation.

- Reactor: source-defined activity score, current value, direction uncertainty and dated history.
- ADR: source-defined average daily range; not an ATR substitute.
- ADR Max: published range-expansion threshold in its actual unit; not a price level or the deleted ADR envelope.
- Relative strength: actual percentile/rank or excess return definition; no false “Top x%” conversion.
- Volume/turnover: correct average/median denominator and currency unit.
- Unknown values: unavailable plus reason, not synthetic zero.

Freeze each definition from its producer before editing copy.

### E. State and warning

Label with plain meaning, specific affected condition and recovery route. One shared warning can replace repeated prose only if the row/action retains its own status and reason.

### F. Missing data

Reuse Data needed. State what is missing and what it prevents. Show only appropriate non-value placeholders; do not repeat a giant ghost chart on every row. Never turn “not evaluated” into a computed result.

### G. Evidence/method disclosure

Use a meaningful label such as “Why this setup?”, “Indicator history”, “Source and date”, or “How this measure is calculated”. Avoid “More” as the only explanation. Preserve keyboard focus, visible expanded state and full content access.

### H. Tables and filters

Plain column names, explicit sort direction/unit, visible window/grain, counts, selected row and Reset. Extra columns are selectable by everyone. Preserve exact sort/rank/aggregation logic.

### I. Accessibility

Semantic buttons/labels; text plus colour for state; visible focus; accessible SVG/chart summary; chart/list alternative; reduced-motion parity; readable contrast and effective font sizing. Check real keyboard interaction, not DOM presence alone.

## 6. Screen-by-screen overhaul

### 6.1 TODAY / Cards

**Purpose:** identify names worth inspecting.

- Retain Cards hierarchy, Flow access, two Moves/Plans tabs and all five Moves.
- Give each stock a named setup/stage and concise reason rather than only glyphs/codes.
- Retain miniature graphics for comparison; use clearly reachable detail for dense evidence.
- Compact market context. Remove repeated full-length sizing/methodology prose from discovery rows.
- Moves entries show their actual category, observed condition, data date and next inspection action. Codes are explained in evidence.
- Plans compare real existing values with correct units; do not overload a narrow rail with a full operating manual.

**Pass:** all five Moves remain; opening/returning preserves context; user can explain why a name is listed and whether a plan is admitted.

### 6.2 Stock detail / chart workspace

**Purpose:** understand structure, evidence and plan.

- Correct false EP family classification before visual polish.
- Keep the clean newsprint Plan chart: candles, level bands, right label gutter and matching-unit risk/reward bar.
- Add an explicit **Plan / Setup chart view** within the same detail. This is a task view, not an expertise mode.
- Setup view shows supported base bounds/stage, relevant averages/volume, real event/listing anchors and admitted formation geometry.
- Essential readouts include Reactor and ADR Max, with definitions/history.
- Default secondary overlays off where they obscure structure, but every supported layer remains discoverable.
- An empty overlay states its missing input; never silently draws nothing or filler.
- Full VCP swing marking requires admitted geometry. A squeeze/quiet-volume tag is not sufficient.
- Keep entry/stop/target/size and inputs truthful; unavailable and valid zero are different.

**Pass:** valid, missing-history, missing-geometry, missing-event-date and invalid-sizing cases all readable; Plan/Setup switch works by keyboard; levels/math unchanged.

### 6.3 Themes

**Purpose:** find strengthening/weakening groups.

- First view: ranked group list, declared comparison period, named measure, participation and selected-group visual.
- Selected group opens member stocks and relevant history.
- Move cross-window rank geometry, formulae and experimental score below/behind the result—not above it.
- Remove repeated large Direction blocks and competing ribbon lists from the primary reading path.
- Explain participation denominator and rank-window differences.

**Pass:** select group → inspect members → return without losing period/filter; rank/median results match existing oracle; group labels legible.

### 6.4 Matrix

**Purpose:** compare groups consistently.

- Keep a real comparison table, not another Themes overview.
- Default columns chosen for a coherent question, not every available field.
- All remaining columns available through labelled controls; preserve exports.
- Show grain/window, units, sort direction and selected-row context.
- Exact score/rank formula remains accessible and experimental where applicable.
- Capture Matrix separately from Themes; identical files do not pass separate-view review.

**Pass:** sorting, filtering, column visibility and member drill-down work; no values/rank rules change; local help explains each selected measure.

### 6.5 Lab overview

**Purpose:** enter a study and understand available evidence.

- Retain existing Lab navigation and approved artboard structure.
- Show practical setup/cohort/event routes with available-result summaries.
- Research remains a distinct task available to everyone; source inventories/manuals are not the default landing content.
- Each study states its question, date/population, measured coverage and limitation.
- Preserve Lab18a–18g requirements; review actual selected artboards, not overview screenshots renamed as other tabs.

**Pass:** every study is findable; opening a study yields useful result/state before methods; correct-tab captures and all required reference comparisons.

### 6.6 IPO Lab / detail

**Purpose:** inspect new listings and their measurable price structures.

- Overview: listing identity/status, state map and accessible list, cohort count/date/coverage.
- Detail: base name/stage, chart, measured conditions, next observation and plan/refusal.
- Separate listing age, supply/demand context, structure and entry alternatives.
- Retain persistence/clocks/gauges only where they answer the selected question; explain their timeframe/unit.
- Supply/ownership/OFS/manual concepts stay in named evidence sections; no deletion of required source coverage.
- Missing listing identity/price history/geometry remains explicit. Direct listings must not become verified IPOs.

**Pass:** cohort partitions reconcile; selections/filters/reset and missing states work; chart labels match real dates/geometry; no preview dummy values admitted.

### 6.7 EP Lab / detail

**Purpose:** inspect an evidenced event and subsequent price behaviour.

- Compact event rows: cause/evidence status, date/timing certainty, response state and graphic where measured.
- Expand selected event into chart/timeline and concise condition checklist.
- Correct unconditional “AFTER NEWS” when there is no news timestamp.
- Separate event evidence, price response, entry outcome and episode outcome.
- Filing text/joins/chronology method stay in reachable detail.
- Research not run remains not run; no empty performance panel disguised as result.

**Pass:** timestamped, date-only, no-news surge, multiple events per stock and IPO+EP cases distinct; future data never rewrite earlier observation.

### 6.8 Screener

**Purpose:** understand a rule and its matches.

- Plain rule summary with exact expression available.
- Visible date/universe, match count, exclusions and reset.
- Parameters have units and examples derived from actual rule definitions, not invented defaults.
- Results open the shared stock record. Futures contracts and underlying cash prices remain separate.
- Optional LLM drafting yields a reviewable draft, never silently modifies the executed rule.

**Pass:** exact evaluation fixture parity; filter/edit/reset/copy and stock navigation work; draft/evaluated states distinct.

### 6.9 Breadth / Map / Flow

**Purpose:** compare participation and location of strength.

- Preserve renderers and analytics; improve reading order/labels and local explanation.
- Breadth leads with named measured indicators/history and denominators.
- Map has legible group labels, colour scale, selected period and drill-down.
- Flow has readable columns, units/legend and selected stock/group; remove the dominant empty summary area.
- Secondary encodings remain available without forcing users to decode several measures at once.

**Pass:** filters, grains, counts, medians, selection and missing trays match existing fixtures; current reference composition and actual laptop fit.

### 6.10 Record / Research

**Purpose:** understand what happened to a declared population.

- Population, period and observation/entry distinction before statistics.
- Outcome graphic plus measured/open/excluded counts.
- Published/reconstructed/snapshot sources remain clearly distinct.
- Selected-day fallback is explicit; do not show pooled completed dots as if they belong to an unevaluated selected day.
- Costs, censoring, exceptions and methods available in detail.
- Hypotheses without definitions remain Definition needed / Not tested.

**Pass:** independent population reconciliation, source/date/selection consistency and case drill-down; no claim of edge from descriptive results.

### 6.11 Watchlist / Health / live observation

**Purpose:** know whether each observation is available and usable.

- Compact rows: name, available measure, observation time/age and status.
- Short missing-unit label; one accessible reason instead of repeated paragraphs.
- Health owns provider/rights/cap diagnostics.
- Live status requires admitted source/rights and actual observation evidence.
- OFF/replay/delayed/stale/unavailable states remain explicit.

**Pass:** positive measured and refusal paths; cap/pin/filter behaviour; no invented gauge/unit/date or freshness claim.

### 6.12 Explain / Analyst

**Purpose:** inspect interpretation without mistaking it for engine evidence.

- Optional entry, clear facts-versus-generated distinction and citations.
- Compact rows/selected detail rather than tall prose cards.
- Fix S70 heading contrast, hatching, plan-bar composition and actual drawer placement evidence.
- Explain technical terms without removing exact engine values.
- Keep OFF, spend/privacy gates, uncalibrated confidence, down-only size policy and no-order boundary.
- Record source/model/date/fixture status; no operational claim from a mockup.

**Pass:** existing validators/gates plus actual UI state captures; no generated price/size escalation, overridden refusal or implied earned confidence.

### 6.13 Settings / help / secondary features

- Group controls by task: account/risk, display, sources, optional assistant.
- Explain effect before change; show currently used inputs and clear validation errors.
- No hidden defaults substituted for invalid sizing.
- Keep existing extra studies/tools discoverable through navigation/search.
- Glossary searchable by both abbreviation and full name. Context help links back to the current task.
- Preserve source/diagnostic/export/history functions; each gets a declared home in coverage inventory.

**Pass:** save/reload/error handling; all existing controls mapped; no orphan routes/indicators/export actions.

## 7. Visual and content system

### Keep

Approved warm-paper/ink/blue newsprint design, restrained semantic red/green, clean candle rendering, legible level gutters, existing chart/list alternatives and source honesty.

### Change

Composition, reading order, repeated blocks, chart-space allocation, control clarity, disclosure and metric labelling. Do not treat these as optional cosmetic polish.

### Copy contract

- Label the result, condition or action directly.
- Use short direct sentences, each with one purpose.
- Keep standard indicator/setup names and explain them where needed.
- Avoid internal schema keys, status codes, raw filenames and process language in primary content.
- Keep exact values/units/formulas/source names in appropriate reachable evidence.
- No formal ASD-STE100 compliance claim.
- Both existing wording voices must preserve identical features and mathematical meaning.

### State vocabulary

Use existing state definitions; improve the label/description, not the engine.

- Measured versus not evaluated.
- Source dated versus observation current.
- On watch versus rule condition met.
- News evidenced versus candidate/unverified.
- Plan available versus named refusal.
- Outcome open versus completed.
- Confidence untested versus earned under an admitted calibration policy.

## 8. Implementation work packets

Execute one vertical packet at a time with before/fix/after evidence. Shared files have one writer. Root independently reviews stable completed packets; no overlapping build.

| Packet | Deliverable | Dependencies | Candidate files / homes | Pass/fail check |
| --- | --- | --- | --- | --- |
| UX-00 | Freeze source/artifact and complete feature/indicator/control coverage matrix | None | Current graph, source manifest, audit directory | Every existing feature has producer, unit/status and UI home; preserved baseline hash |
| UX-01 | Repair setup identity, refusal consumption and false event anchor | UX-00 | card.js, app.js, lab.js, bounded regression tests | Non-event bases not EP; refused plans excluded; no-news axes truthful; engine values unchanged |
| UX-02 | Common heading/status/disclosure/metric contracts on one stock path | UX-01 | shell.html, card.js, copy.js, existing CSS | One complete stock journey, required metrics reachable, keyboard and missing states pass |
| UX-03 | Drawer Plan/Setup composition and indicator coverage | UX-02 | chart_tv.js, shell.html, app.js, existing CSS | Actual base/event context and clean plan mode; all supported layers accessible |
| UX-04 | TODAY/Moves/Plans reading hierarchy | UX-03 | today.js, card.js, hero.css, app.js | Cards/Flow/two tabs/five Moves preserved; inspect/Watch/return passes |
| UX-05 | Themes discovery path | UX-02 | theme_analytics.js, app.js, shell.html, existing CSS | Group→member→stock path; sort/history/denominator parity and visual acceptance |
| UX-06 | Matrix comparison path | UX-05 | app.js, shell.html, existing CSS | Distinct actual view, columns/sort/filter drill-down, numerical parity |
| UX-07 | Lab landing and study navigation | UX-02 | lab.js, lab.css, existing shell | Every study discoverable; selected artboard correctly captured |
| UX-08 | IPO practical observation/detail path | UX-03, UX-07 | lab.js, lab.css, shared needed/card components | Cohort identity/partition/chart/missing-input/plan path passes |
| UX-09 | EP practical event/detail path | UX-03, UX-07 | lab.js, lab.css, EP adapters | Event identity/timing/outcome separation and chronological fixtures pass |
| UX-10 | Screener comprehension/evaluation path | UX-02 | screener.js, screener_eval.js, screener_draft.js, shell | Rule summary and exact expression agree; results/underlying mapping tested |
| UX-11 | Breadth and market exploration hierarchy | UX-04 | breadth_command.js, breadth_flow.js, heatmap.js, existing CSS | Existing oracle parity; clear units, selection, fit and genuine reference pairs |
| UX-12 | Record/Research population and case path | UX-07 | Existing Record owner, lab.js, app.js, shell | Counts/windows/sources reconcile; selected versus pooled display clear |
| UX-13 | Watchlist/Health observation path | UX-02 | feed_health.js, obs_facet.js, live_facet.js, CSS | Measured/refused/OFF/replay paths and real stamps; diagnostics reachable |
| UX-14 | Explain/Analyst presentation repair | UX-03 | explain.js, analyst.js and scoped CSS | S70 failures cleared; all contract/privacy/spend/refusal states pass |
| UX-15 | Settings/help/all remaining feature access | UX-02 | Existing Settings/search/copy owners and shell | No orphan control/feature; input save/reload/refusal and help routes pass |
| UX-16 | Whole-tool accessibility and copy sweep | UX-04…UX-15 | Targeted existing consumers; no blanket rewrite | All routes/states/voices checked; no value loss or essential hover-only help |
| UX-17 | Independent user-task validation and integrated visual review | UX-16 | One protected staging artifact and evidence | Universal usability tasks, paired references, keyboard/numerical tests pass |
| UX-18 | Accepted release, root consolidation and closure | UX-17 plus original release/data/engine gates | Existing launcher/release/graph owners | One accepted stable artifact; recoverable archive; full closure evidence |

The 2026-10-10 owner correction in §17 supersedes the linear UX-00…UX-18 scheduling above: rebuild the seven priority features before remaining dashboard integration and UI polish. Packet IDs remain descriptive slices of existing graph nodes, not another queue.

Before writing each packet, narrow it to a small set of files and concrete cases. If a packet needs unrelated subsystems, split it into named sub-packets without duplicating product ownership.

### Existing graph reconciliation

Use existing S46/S28 for wording/usability integration, S16/S17 for Lab, S45 for reference chart/heatmap fidelity and S73 for integrated new-surface acceptance. Theme/Matrix, IPO/EP, Screener, data, research and engine owners remain canonical.

At UX-00, map each packet to its exact existing nodes and record required reopening/acceptance amendments under the loop contract. Preserve historical DONE evidence; do not quietly discard it or claim it accepts the new bar. Do not fabricate new S-node numbers or bypass unfinished original gates. Historical statement: the original October 6 proposal did not mutate the graph. The owner-authorized October 10 amendment in §17 reconciles and reopens the existing canonical owners without deleting their historical evidence.

### Checkpoints

- After UX-03: stock journey and chart/indicator meaning clean.
- After UX-06: core discovery/group comparison clean.
- After UX-10: Lab/IPO/EP/Screener task paths clean.
- After UX-15: every feature has a usable home and complete operating path.
- After UX-17: one integrated artifact independently accepted.
- UX-18 only after all original and amended release gates are satisfied.

A failed checkpoint blocks dependent acceptance, not unrelated eligible work. A routine checkpoint is not permission to go idle.

## 9. Verification protocol

### Protected baseline

Record artifact path/hash, source revision/dirty manifest, real payload dates and fixture labels. Keep source data, math and historical evidence unchanged. Preserve before screenshots and exact failing tasks.

### Automated contracts

Run relevant existing tests, then add only missing behavioural regressions. Include:

- family/event/cohort distinction;
- refusal consumers and unavailable-versus-zero;
- source-defined metric units and missing values;
- filter/count/sort/population parity;
- chart selection/overlay input availability;
- event timing and point-in-time chronology;
- state persistence and return focus;
- no LLM/remote requirement for basic use;
- existing privacy/spend/no-order contracts.

A module test is not visual or usability acceptance.

### Actual desktop/laptop review

Use the graph’s recorded desktop/laptop sizes; the existing audit frequently uses 1600×1000 and 1280×900. Keep paired reference/product sizes consistent and document deviations. No phone/tablet gates.

For every route, record:
- composition: result/action hierarchy;
- spacing: fit, chart allocation, truncation and repeated prose;
- colour: readable text, non-colour status, selected state;
- interaction: keyboard, filtering, selection, opening/closing, reset and return;
- meaning: values, dates, units, setup/evidence/refusal truth.

Each named artboard must be the actual selected product view. No reference screenshot counts as product. No identical Themes/Matrix image counts as independent coverage.

### Layperson task validation

Use a person unfamiliar with SatMaps where available. Do not count the executor’s familiarity as proof. Capture task outcome, assistance, wrong turns and observed misunderstanding—not an invented usability score.

Tasks:
1. Find a stock by name, explain why it is on the list and return.
2. Find a group gaining strength; open its members and compare two names.
3. State the selected pattern, current stage and next condition.
4. Locate Reactor, ADR and ADR Max and explain their different roles.
5. Distinguish IPO membership from base type and EP event evidence.
6. Identify an unverified/no-news EP case without treating it as confirmed earnings.
7. Inspect a plan/refusal and identify the sizing inputs and risk/reward units.
8. Use a Screener rule, reset filters and inspect an excluded/mapped result.
9. Explain a Record chart’s population and observation period.
10. Find stale/missing data and its effect without mistaking unavailable for zero.
11. Reach every remaining section/control through the common navigation/help.
12. Use the same paths by keyboard, including disclosures and return focus.

**Gate:** necessary tasks completed without unresolved consequential misunderstanding. Any mistake that changes interpretation of identity, readiness, prices, size, risk or evidence is a failure. Record less-consequential friction and repair it; do not hide it behind an average score.

If no independent participant is available, label user validation unverified. Conducted expert task review remains useful but cannot be renamed a layperson study.

## 10. Visual reference policy

Benchmark directly against:
- newsprint_screens.html and screens_extra;
- newsprint_lab.html / Lab18a–18g;
- newsprint_ipo_lab.html and newsprint_ep_lab.html;
- newsprint_live_llm.html;
- newsprint_analyst.html;
- existing effects/styleguide for shared presentation.

The references guide composition, not product data or engine rules. Do not copy dummy prices, confidence, gauges or results. Correct known mixed-unit reward labels in reference03/16 instead of reproducing them.

ChartForge NSE Pine files are a secondary reference for clear structural chart explanation. Borrow information placement and detector/strategy separation; do not import thresholds, sizing, stops, first-bar listing heuristics or event definitions without separate admission.

## 11. Release and evidence discipline

- One stable accepted owner build after independent integration.
- Before/fix/after records for every required audit finding.
- Valid literal evidence paths plus hash-bound receipt prose.
- Complete feature/indicator coverage matrix and task validation record.
- Updated canonical graph and work log through the established contract.
- Recoverable archival of unnecessary root staging files only after dependency review and accepted replacement.
- Provider/model admission and data/engine gates remain required where applicable.
- No “all DONE” statement with open usability, visual, integration or research gates.
- No automation completion/pause based solely on this plan.

## 12. Risks and open items

| Risk | Control |
| --- | --- |
| Decluttering deletes useful information | Coverage matrix; preserved readouts/overlays; reachable evidence |
| Plain words change metric or setup meaning | Producer definitions, identity fixtures and numerical parity |
| Clean Plan view removes setup evidence | Explicit Setup view with real supported geometry |
| Overlays recreate visual noise | Essential structure first; selected optional layers; actual composition review |
| Moving methods obscures limitations | Local status/refusal plus clear evidence link at action point |
| Several models overwrite shared files | One active writer and build; stable packet review |
| Previews diverge from source/product | One hash-bound staging artifact and current paired captures |
| UX rewrite becomes another feature expansion | Existing owners, bounded packets; no new product/backend |
| “Layperson” acceptance is asserted without testing | Recorded independent task outcomes or explicit unverified gate |
| Design dependencies appear complete on paper | No DONE from plan/prototype/module checks alone |

Open questions are implementation facts to resolve at UX-00, not reasons to stall writing this plan: current exclusive writer/process state, exact feature homes, available admitted formation geometry, exact producer metric definitions, current provider/model admission and availability of independent user testing.

No deadline or effort estimate is asserted without that reconciliation.

## 13. Completion checklist

- [ ] One interface for everyone; no expertise segregation.
- [ ] All current sections/features have clear task paths.
- [ ] Reactor, ADR Max and required chart context preserved.
- [ ] Cohort/event/structure/entry distinctions correct.
- [ ] Themes and Matrix genuinely distinct and usable.
- [ ] Lab, IPO and EP lead with visual evidence/results, not manuals.
- [ ] Missing/stale/invalid/refused states honest and legible.
- [ ] All supported controls/metrics discoverable and keyboard-operable.
- [ ] Exact engine/data/math unchanged or separately authorised.
- [ ] Whole-tool STE-based direct wording; no formal certification claim.
- [ ] Actual reference/product composition, spacing and colour review passed.
- [ ] Independent task validation passed or residual gate explicitly open.
- [ ] One integrated accepted build and original closure gates complete.

## 14. Planning verification and limitations

This document is checked against the owner’s all-sections/no-segregation requirement and the current audit. Each implementation packet has dependencies, candidate files, deliverable and pass/fail checks. Planning skill guided vertical slices and checkpoints. Its default tasks/plan.md and tasks/todo.md convention is replaced by this single design MD plus the existing TASKS.md/canonical graph, to avoid parallel queues.

The skill’s linked definition-of-done reference is absent locally; this plan uses the repository’s standing verification, loop and release requirements instead.

Risks: this is a proposed complete overhaul plan, not implemented UX, a new graph or a successful usability study. Fresh current browser acceptance, admitted chart geometry and some producer definitions remain to be verified.

## 15. Design preview delivery

Attribution-ID: attr-satmaps-root-ux-previews-20261006-001

Created `previews/newsprint_ux_overhaul.html`: five switchable desktop screens — Stock, Themes, Matrix, IPO Lab and EP Lab. Uses the existing `newsprint.css` tokens and local fonts. No product source or graph was changed.

Visual thesis: keep the approved cream/ink/blue newsprint style; give the main chart or comparison one dominant workspace; keep the next condition and uncertainty in a short right rail. Content thesis: show setup identity first, explain retained terms, keep indicators visible, and separate evidence from a hypothetical plan. Interaction thesis: ordinary named buttons and disclosures; no expertise modes.

Delivery checks:

1. Reference/scope: shared newsprint stylesheet and PC-only scope used; no new design system or dark-mode work.
2. Preview construction: five sections, unique IDs, valid inline script syntax and valid direct DOM references checked statically. Navigation, Plan/Setup evidence, local watchlist toggle, group selection, Matrix sorting and IPO missing-data switch are wired. Browser interaction acceptance remains OPEN.
3. Numerical honesty: all names/values are fictional and prominently stamped. The example plan uses entry ₹100, stop ₹96, target ₹112 and 25 shares. Per-share differences multiplied by quantity and total-value differences independently give ₹100 risk and ₹300 reward (3R). Both sides of the bar use total rupees. Four plotted example names plus two unmeasured names equal six; no missing name is placed at zero.

The frontend skill influenced the restrained workspace/rail composition and functional rather than decorative motion. The browser-testing skill required rendered verification, but the available browser rejected `file:` URLs under its security policy. No alternate server, browser surface or protocol workaround was attempted. No PNG, current screenshot comparison, measured contrast, runtime console result or usability acceptance is claimed.

Open locally and inspect each top navigation screen. Check Plan/Setup evidence hides the other chart layer, watchlist toggles its status, group selection updates the heading/return, Matrix sort reverses order, and Data needed shows no values. Review at ordinary desktop/laptop widths. The preview has a 1080px minimum width; broader laptop acceptance remains pending.

Limitations: representative design study, not full feature coverage or production-ready interaction. Group history/member rows are explicitly schematic and do not recalculate on selection. IPO positions have no measured axes; EP has no real filing, detector or outcome test. Indicator values are layout placeholders, not invented producer definitions. No provider/model is admitted; no trading rule, engine calculation, release or graph node is accepted by this preview.

## 16. Owner correction: reference fidelity and noise at every level

Attribution-ID: attr-satmaps-root-ux-tuned-20261006-001

The owner rejected §15's five-screen preview: shared colours did not make its invented shell, large introductory headings and schematic charts faithful to the actual previews. That file is retained as historical rejected work, not an approved reference. The correction is binding: retain the canonical masthead, Cards hierarchy, Flow, Lab subnavigation, chart geometry and newsprint components; tune the UX within them. Check actual images, not stylesheet names. The owner also called out noise inside individual stock chips/cards and every section; a screen-level restyle alone does not meet this requirement. The constraint-capture skill required this durable correction.

New preview collection: `previews/newsprint_ux_tuned.html`, with scoped `newsprint_ux_tuned.css` and `newsprint_ux_tuned.js`. It loads the original reference documents in a local same-origin frame and applies preview-only adapters. The review selector is not proposed product navigation. Original reference files and product source remain unchanged. It covers TODAY/chips/drawers, Themes/Map/Flow/Breadth/Setups/Record/rotation/Matrix/Health/Settings/search, all seven Lab references, IPO/Screener/EP, and live/Explain/Analyst design states. No mobile or Night-only artboard is part of this acceptance scope.

Implemented preview-level noise changes: secondary group metrics/history under named disclosures; larger stock-chip reading space with a distinct setup-information state; recent-move details; Moves/Plans switching where the reference contains both, retaining all five Moves; source/limit disclosures; cleaner single-column EP event rows; explicit stock indicator slots with honest missing states; plain labels without changing data. These are not a claim that all section-level UX or chart producers are solved. Native static reference controls are not necessarily functional product controls. `Setup` in the drawer explains required missing geometry rather than fabricating a detector.

Source-image review: directly viewed saved TODAY, Matrix, Lab overview, IPO overview/detail and EP events images before rebuilding this collection. No rendered image of the tuned collection is accepted yet. Browser `file:` access was explicitly rejected; no alternate browser, raw automation or security-setting bypass is permitted. An owner-confirmed HTTP/localhost preview URL is needed for rendered comparison. Browser testing remains incomplete until those screenshots and interactions pass.

### Sector/industry leadership proposal — owner screenshot

Replace the confusing right-hand metric cluster with a purposeful leadership comparison: 3-month and 1-month change vs the average stock, stocks above the 50-day average, recent 52-week high/low counts, and stock count. Preserve legacy activity/turnover measures in reachable evidence rather than silently deleting them.

The new `Sectors · leadership ranking` preview uses exactly the supplied undated screenshot rows: Services (24 stocks, +7.4%, +3.6%, 50%, 3 highs, 1 low); Capital Goods (118, +5.0%, +3.3%, 42%, 23, 12); Healthcare (66, +2.8%, +0.4%, 32%, 15, 4). All high/low counts have the source label “last 2 weeks.” These are not the values of a consulting-services industry, and must not be transplanted onto that card. Screenshot date was not supplied; no current date is invented.

Ranking and refresh are separate settings: strongest first by a named measure, refreshed from a complete dated daily dataset. The preview supports sorting its three reference rows by either relative-change column or participation. A 3-month ranking does not become a 1-day ranking because it refreshes daily. Sector→industry→stock must share the date/coverage contract.

Before product implementation, freeze the average-stock universe, comparison formula, periods, inclusion rules, distinct-stock vs occurrence meaning for high/low counts, tied-rank rule, missing-data placement and daily completeness rule. Preserve the existing engine/ranking math until that change is explicitly specified and tested. No assumed producer, live feed or validated trading edge is introduced here.

Verification: scoped script syntax and route-target existence are checked statically; COFORGE 20-share risk/reward label correction is checked by two arithmetic routes. Rendered layout/contrast, browser interactions, original-vs-tuned paired images and usability acceptance remain OPEN. This collection supersedes the rejected preview as a proposed study only, not a build-graph completion receipt.


## 17. Owner amendment — functional trader-dashboard rebuild, 2026-10-10

Attribution-ID: attr-satmaps-feature-ux-continuation-20261010-001

Authority: owner explicitly requested findings recorded, this Markdown and canonical graph reworked, and continuous execution of every eligible graph node until the picker ends. [Current audit](FEATURE_UX_AUDIT_2026-10-10.md) is the evidence baseline. The first seven screens are Flow, Setups, Record, Themes, Matrix, Lab and Screener. Feature rebuild comes before UI issues; fix layout immediately only when it blocks the active task. Light/dark cosmetic checks are not the priority. Preserve original engine/data/provider/privacy gates and historical receipts.

### Dashboard operating model

A useful visual has an analysis action: select, filter, compare, change a declared observation window, inspect history, drill to constituents/case, or return to prior context. Animation/colour changes alone do not satisfy this. Every view shows its selected date, universe, grain, period, metric, direction, evaluated/missing counts and actionable state, using available source contracts. No new benchmark, score, forecast, trading threshold or live feed is implied. Reuse existing state and analytics rather than introduce a second dashboard framework.

Shared context means deliberate navigation carries relevant selection and return state; unrelated populations/timeframes never become silently identical. A stock remains one shared stock record; an EP event remains its distinct event ID; saved Record observations remain dated cases rather than today's price. The visible chart and table use the same cohort. Reset, missing data, unavailable source and refused plan are normal task states.

### Execution order — existing graph only

| Order | Existing owner | Concrete functional slice | Pass/fail task |
| --- | --- | --- | --- |
| 1 | `S-14c` | Flow/Setups/Matrix task rebuild: Flow: grain/window/metric/direction, group drill/member/stock/back and keyboard alternative with conserved population. Setups: one readiness/family/reason queue, selected candle/levels/refusal, Watch/back and reconciled tab counts. Matrix: distinct comparison table rather than Themes alias, column sort/direction/filter, member detail/back and explicitly scoped export. Shared Today/Map/Flow group ordering uses existing top/emerging membership and measures; no financial reranking. | Real control-driven cold tasks on current protected artifact; separate Themes/Matrix route screenshots; ascending/descending/ties/nulls and filter/count/export fixtures; no lost stock identity or refusal. |
| 2 | `S-25` | Record analytics task rebuild: Explicit source tier/date range/population/horizon; only actual completed requested-horizon returns beneath that horizon heading; Open remains Open. No implicit pooled fallback; selectable outcome dot/table case opens dated stock context and restores Record selection. Preserve stored returns and historical refresh/provenance obligations. | October 5 one-session/five-session counterexample fixed by actual horizon-aware display; population/window/count oracle, case open/return and stale/open/source states verified in product. |
| 3 | `S-41` | Themes group-discovery task rebuild: Distinct Themes discovery surface: existing ranked/top/emerging group list, declared grain/window/metric/direction, selected cohort/history/members and stock/back context; preserve provisional labels and source-defined ranks. Same selected group can open Matrix/Flow without changing date/universe silently. | Themes is visibly/functionally distinct from Matrix; group filter/sort/member/stock/back and same-population fixtures pass on current artifact. |
| 4 | `S-17` | Lab study-workspace task rebuild: Real study switching rather than all artboards stacked. One active study, preserved study selection/filters, practical IPO/EP routes and separate research queue; all 18a-18g and casebook/follow-through/research reachable. Selected case evidence and real dated charts; unavailable sources remain unavailable. | Study switch/filter/case/back by mouse and keyboard; inactive studies do not create giant document; no discarded source records/artboards; source counts and reference structures conserved. |
| 5 | `S-55` | EP event-inspection task rebuild: Bounded/paged event list using all source events, stable event IDs, filters/search/count/reset; adjacent selected event detail and exact episode/IPO link. No selection hundreds of screens away. Publication/response timing, candidate/confirmed and entry/episode outcomes remain distinct. | 1,981-event current fixture navigable without truncating population; first/last/filter-empty/multiple-event selection displays adjacent detail, preserves IDs and count conservation. |
| 6 | `S-38` | Screener available-rule task rebuild: Available manual EOD rule builder and available presets lead; unavailable Quant is a separate source state, not the main task blocker. Edit typed nested ALL/ANY rule, inspect exact expression, explicit deterministic run, matched/excluded/unavailable partitions, stock/detail/explicit Watch/back. No LLM required. | Manual rule run/edit/rerun/reset/result/detail/Watch and missing preset paths pass; truth/count oracle; no fabricated futures admission or provider enablement. |
| 7 | `S-68` | Screener draft execution-state repair: Any field/operator/value/group edit invalidates accepted/results state and enables a new valid run. Accepted/executed/draft labels agree with deterministic evaluate call; optional assistant proposals remain unreviewed until explicit acceptance. Preserve EP annotation and OFF-safe shared Explain contracts. | Actual accept value 0, edit to 90, rerun changes result population and re-enables control; invalid edits refuse; source and cold UI tests cover all edit types and exactly one evaluator call site. |
| 8 | `S-73` | Trader-dashboard functional integration: After the seven-screen cohort, make Today/Map/Breadth/RRG/Watchlist/Health/stock chart/Settings/Search/optional Explain and Analyst one coherent analytics workflow. Shared visible date/universe/grain/window, same-population chart/table/drill, reset and exact return context. Offline saved Watchlist remains useful while monitor OFF. Visuals have meaningful selection/filter/comparison/history/case actions, not decorative animation. Enabled source/model gates remain closed without admission. | Cross-screen group-to-stock-to-Watch and Record case journeys; Breadth date/constituent and RRG cohort links; offline Watchlist add/remove/duplicate; Settings invalid/save/reload; selected chart overlays; original G7 privacy/spend/no-order/numerical gates retained. |
| 9 | `S-45` | Post-feature responsive and reference reconciliation: Feature rebuild precedes UI polish except task-blocking layout. Fix shared purpose outer flex composition, hidden-header route-history placement, crowded header/action breakpoints, fixed rail/toolbar conflicts and SVG resize allocation. Reconcile approved current references without repeating filler prose or hiding essentials. | Same artifact/preferences/route history at embedded 525/800 and laptop/full-window 1280/1600/1920/2560 widths; continuous resize/open/close and actual control visibility/legibility, not document overflow alone; original chart/heatmap numerical/reference checks retained. |

`S-14c` owns existing Flow/Setups/Matrix integration rather than a new administrative node. `S-25` reopens only current Record consuming semantics; its historical data refresh evidence remains. `S-41` owns Themes and cohort analytics; `S-17` owns Lab shell, `S-55` EP inspection, `S-38` available screening and `S-68` draft acceptance state. `S-73` gates the remaining dashboard integration; `S-45` follows functionality for responsive/current-reference reconciliation. `S-28` integrates one protected final artifact; `S-29` closes docs and attribution only after all original/amended dependencies. No new node IDs or replacement queue. Historical DONE evidence is retained under each amended node's `feature_rebuild_20261010.previous`.

### Ascending/descending group ordering — Today / Map / Flow

Use named existing measures, explicit ascending/descending direction and grain (theme/sector/industry/sub-industry where supported). Existing top/emerging selection remains separate from display order: sort the selected cohort, not redefine membership or compute a new leadership index. Numeric missing values always last in either direction; ties use stable group identity/name. A sort changes order, not counts/values/period/source dates. Selection survives sort/filter/open/return. Map retains traded-value area weights and its layout algorithm; ordering is within the hierarchy or synchronized group/member alternative, never a fake area-as-strength encoding. Expose unsupported combinations honestly. No change to the five Moves ordering. Tests include both directions, equal values, missing values, grains, selected population and real controls.

### Visual allocation after the feature cohort

Results and active selection lead, not screen manuals. Primary charts have bounded deliberate dimensions, readable labels and explicit table alternatives; inactive Lab studies do not accumulate in the document. Preserve essential warning/refusal next to the result/action and move full methods/source glossaries to named disclosures. Approved newsprint reference remains visual authority, but an old static reference does not excuse a broken functional path. Document deviations, never count a DOM marker or screenshot filename as task completion.

Responsive acceptance covers actual CSS widths and route histories: embedded 525/800, laptop 1280/1600 and full-window 1920/2560, plus resize of an already-open chart/drawer. No new mobile product scope. Detect clipping/collisions and hidden essential controls independently of `scrollWidth`; body overflow-hidden can conceal broken fit. Same artifact, zoom and preferences for paired evidence.

### Remaining screen tasks

- Today: date/universe/window → top/emerging group → stock → Watch or admitted Plan/refusal; preserve Moves/Plans and five Moves.
- Map: grain/period/colour/order → group/tile → exact member/stock → restore map.
- Breadth: date/range/indicator → same-denominator history/partition → constituent → stock.
- RRG: group/date/trail comparison → same-group member inspection; descriptive replay only.
- Watchlist: saved EOD names remain operable with monitor OFF; add/remove/duplicate/sort/inspect, with optional admitted observations kept separate.
- Health: source exception → affected population/view; real through-dates, no provider enablement for visual completeness.
- Stock chart: supported period/overlay/Plan/Setup evidence, truthful refusal, Watch and exact return context.
- Settings/Search: currently-used values, validation/save/reload and reachable named routes; no unauthorized risk changes.
- Explain/Analyst: optional selected-evidence interpretation, citation/review/refusal; core workflows do not depend on an LLM.

### Node verification / loop

Each node: PLAN narrow inputs/outputs/invariants → BUILD under existing exclusive producer lease with resolved input and non-persist staging → VERIFY source tests plus real task controls and numerical/population oracle → RECORD only if its whole done condition passes → PICK again. Preserve before evidence and exact artifact hash. External waits are BLOCKED with reason; continue independent eligible work. A failure is repaired at cause, not hidden by weakening tests. Features remain open until accepted; audit/planning and captured probes are not acceptance. No automatic canonical promotion, commit, push or deployment. Report independent user validation as unverified unless actually performed.

First invariant checks target the reproduced counterexamples: Record one-session returns mislabeled five-session, accepted Screener edit locked, EP detail disconnected, identical Themes/Matrix routes. Extend functional acceptance before cosmetic coverage. New requirement is not permission to delete original source/math/safety gates.
