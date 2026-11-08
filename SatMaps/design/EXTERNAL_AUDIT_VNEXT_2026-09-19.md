# SatMaps vNext — independent external audit

Attribution-ID: attr-satmaps-external-audit-20260919-astra

## Verdict

The six-pillar cockpit is worth building, but this plan is not ready to execute unchanged. Keep the skeleton-first design phase; repair the data/replay foundation, risk-policy contradictions, and machine-enforced release dependencies before enabling new scores or sizing. Visual ambition and bias resistance belong in the foundation, not in a cosmetic pass after cutover.

Scope: audit and recommendations only; no application, sizing, graph status, or production data changes. The owner's additional requirements are captured in `OWNER_BAR_VNEXT_2026-09-19.md`. Recommendations below are proposed changes, not approved numerical trading policies.

## Evidence and limits

References below use filenames relative to this design directory unless stated otherwise. `VISION` means `VISION_V2_2026-09-19.md`; `MATRIX` means `FEATURE_MATRIX_2026-09-19.md`; `JSON` means `build_graph_v2.json` and the cited node's title/deps/acceptance; `BOARD` means `BUILD_GRAPH_V2.md`.

- Read VISION, MATRIX including Groups 1–9 and Parts D–G, both V2 graph files, the champion audit, and the archived visual/cockpit audits. Consulted the legacy graph, picker, README, calibration documentation, and risk-desk adaptation specification where needed.
- `AUDIT_G28-G47_2026-09-19.md` is missing from the repository filename search. The two older review files are in `design/archive/`, not at the paths implied by the prompt. Their historical runtime findings were not re-certified against today's UI.
- Verified JSON parsing, dependency closure and acyclicity: 32 unique nodes, no dangling dependencies. Independent agent traversal agreed. Structural validity does not establish correct sequencing.
- Inspected every snapshot's Parquet schema: 129 unique session files, from `2026-03-09.parquet` through `2026-09-18.parquet`, all with the same 23 columns. Both file count and distinct session-name count equal 129. There is one file in `history/bases/`. Counts establish availability, not point-in-time correctness.
- CodeGraph supplied current source for `SatMaps/build_theme_matrix.py:538–632`, `compute_outcome_scorecard`. The codebase-memory index returned no matching SatMaps symbols; no reindex was needed for the already indexed repository.
- No live UI build, usability study, financial backtest, broker interaction, or screen-reader test was performed. The design timing targets and any trading edge remain unverified.

## Blockers — resolve the contracts before P0 execution

### B1. The proposed calibration inputs do not exist in the snapshot contract

**Evidence:** MATRIX D4 says to replay existing snapshots and never recompute over full history; Part G calls the series analytics computable from already-emitted data. JSON V06 requires per-factor tests, V08 requires RMV trajectory, and V09 requires Reactor divergence/net pressure. Every inspected snapshot has `session,symbol,px,c1,rs20_pp,rs63_pp,rs20_pctile,rs63_pctile,accel5,rvol20,adtv_cr,adr20,atrp20,above20,above50,above200,dist_hi,setups,base_hi,base_lo,industry,sub_industry,hist_sessions`. None stores RMV, Reactor, delivery, OHLC, or volume. A current payload value is not a historical series.

**Fix:** insert a data-readiness/replay node before V06. Inventory the owned bhavcopy, delivery, event and taxonomy inputs; record historical coverage and availability times. Reconstruct features only from prefixes ending at each decision session, through the canonical detectors, and label reconstructed research data separately from contemporaneously published snapshots. Version detector logic, corporate-action treatment, base identity and input hashes. If required source history is absent, collect forward and show insufficient data. Never manufacture older composite history.

**Pass condition:** add future rows to an input corpus and prove all earlier feature outputs remain unchanged; reproduce a frozen session from its manifest; reject missing essential sources. V00D must derive its field contract from this inventory rather than force the backend to satisfy invented fields.

### B2. The cited scorecard is not the promised execution simulator

**Evidence:** MATRIX D4 requires open fills, gap-stop fills, circuit-lock refusal, costs and expectancy in R. `compute_outcome_scorecard` reads setup/base snapshots, marks stopped from subsequent lows, otherwise win from a later close, and aggregates win/stopped/flat. It does not calculate actual entry fills, costs, R, MAE or MFE. It accepts three forward closes while inspecting up to five future lows, so observations can have unequal stop follow-up. Legacy G33 being marked DONE does not prove this referenced function provides the required engine.

**Fix:** explicitly connect V06 to a verified event-driven engine or extend the existing canonical engine. Define decision time, next eligible session, order type, gap-up chase treatment, same-bar stop/target ambiguity, locked/no-fill sessions, fixed outcome maturity, fees and corporate actions. Separate descriptive signal outcomes from executable trade outcomes.

**Pass condition:** deterministic fixtures for gap entry, gap stop, unfilled order, circuit lock, immature outcome, missing bar and ambiguous intraday ordering; independently recompute P&L and R. Do not accept matching the old win-rate display as proof of execution correctness.

### B3. Calibration is a prose rule, not an enforced release invariant

**Evidence:** BOARD “sequencing law” forbids visible Phase-2 composites before V06+V11. V12 and V16 have no V11 prerequisite; V18 can also precede V11. V12's pending label is helpful but has no defined approval state. V08's `confFactors` disclosure can contaminate an existing score if hidden experimental fields share the production path. V06 asks for per-composite tests before V08–10 create the composites: the graph is acyclic, but its deliverable definition is circular.

**Fix:** split V06 into engine/data validation and later evaluation. Keep experiments in a separate namespace. Give each feature an explicit experimental/approved/rejected/insufficient-data state bound to a run and version. Require V11 approval for any ranking, recommendation, sizing, actionable quadrant label or production composite display. Placeholder screens can ship earlier. Raw descriptive T2 evidence can remain available when clearly distinguished from an approved signal.

**Pass condition:** rejected and insufficient-data fixtures cannot influence production ranking, count, size or action text through any view, copied plan or export.

### B4. Evidence counting becomes an unsupported trading policy

**Evidence:** MATRIX E3 hides fewer than four edges and labels five/six A+; E4 explicitly calls the 1%/2% reconciliation a proposal. JSON V13 nevertheless enforces it. MATRIX F3/F9 and Group 9 also propose score caps/vetoes from unvalidated constants. V91 says the final sizing defaults remain blocked on the owner. V03 enforces a BEAR cap, but V13 does not specify which rule wins. Five true boxes can include a false RISK box. Risk is also used to earn the score that then determines risk, creating a semantic feedback loop.

**Fix:** separate immutable safety eligibility, descriptive pillar evidence and owner-selected risk policy. A score must not override a failed safety check. Use pass/fail/unknown/not-applicable with explicit denominators instead of coercing missing evidence into six booleans. Treat A+ and increased risk as hypotheses until independently validated and authorized; record the precedence of regime, cash, liquidity and portfolio constraints. Keep filtered names discoverable with reasons and counts.

**Pass condition:** a five-edge candidate failing safety never receives a tradeable plan; missing evidence never earns an edge; changing risk settings cannot improve the underlying evidence grade. Audit authorization is not authorization to set new trading defaults.

### B5. Surveillance source coverage cannot satisfy the proposed GSM gate

**Evidence:** JSON V02 promises GSM fixtures while leaving LTASM/STASM unaffected. The legacy graph's surveillance acceptance explicitly states its current source contains LTASM/STASM only, no GSM, and requires an as-of/staleness banner. Wiring that store into a gate does not create GSM evidence. The title “GSM/ASM gate” also overstates a test covering only selected GSM stages.

**Fix:** define a security-status contract with exchange/series/identifier, source, effective session, stage, restrictions and freshness. Obtain the actual required source or mark GSM unknown and withhold a verified eligibility verdict. Define stage-specific handling of ASM, GSM, trade-to-trade and other applicable restrictions; do not equate every surveillance inclusion with the same trading prohibition. Preserve the existing freshness disclosure.

**Pass condition:** missing, stale, mismatched and stage-transition fixtures, not only a fabricated positive GSM example. NSE describes different surveillance actions and maintains separate reports; eligibility must use applicable current evidence. [NSE surveillance overview](https://www.nseindia.com/static/regulations/exchange-market-surveillance-actions), [GSM](https://www.nseindia.com/static/regulations/graded-surveillance-measure), [ASM](https://www.nseindia.com/static/regulations/additional-surveillance-measure).

### B6. The executable queue and the human plan disagree

**Evidence:** `design/build_graph.py:12–14` opens the legacy graph/board. Its candidate test at lines 62–67 uses TODO status plus completed dependencies. All V2 nodes are TODO, including phase/title PARKED V90/V91/V93/V94/V95; V92 is TODO despite its SUPERSEDED title. BOARD V04 depends on V01–03; JSON V04 depends only on V00B/C. The other skeleton-related dependency additions are also missing from the MD tables.

**Fix:** establish one canonical runnable graph and generate its human board. Encode PARKED/SUPERSEDED as statuses and define dependency satisfaction for absorbed/superseded work. Preserve the explicit owner rule that the UI skeleton leads design work; allow independent safety corrections without making them wait for visual completion. Record legacy-to-V2 mappings as structured data and verify them.

**Pass condition:** picker tests never select parked work; MD and JSON dependencies match; no active work is lost in migration; execution is explicitly pointed at the selected graph. Do not simply rename files and run the legacy queue.

### B7. Cutover is allowed without complete safety and release verification

**Evidence:** V22's transitive prerequisites exclude V02, V07, V14, V19, V20 and V21. Thus dependency order permits release without surveillance, confidence provenance, Board decluttering or the declared accessibility gate. Priorities are scheduling hints, not dependency invariants. V19 can run without all final screens existing. Vision §6 calls G37 a release gate, but the graph does not.

**Fix:** add a release verification node that consumes every shipped surface and all required safety/data checks. Make V22 depend on it. If earnings changes are deliberately deferred, lock the existing version and record that exclusion; otherwise validate V21 before release. Include archived-plan migration, offline loading, back/forward navigation, retained watchlist state, rollback and schema compatibility.

**Pass condition:** the release checker fails when any required safety or UI gate is absent; demonstrate both successful cutover and restoration of the prior artifact without losing saved user state.

### B8. The calibration design can manufacture confidence from repeated testing

**Evidence:** MATRIX D4 reuses the same short history for standalone tests, H1–H7 and selection, with no frozen holdout or experiment ledger. `n>=50` does not establish independent observations when signals repeat by symbol/session/base. V06 fixes a shuffle result near zero without defining a null model; V11 requires beating the best component without a comparison margin or uncertainty estimate.

**Fix:** preregister formulas, costs, hypotheses and promotion criteria; split chronologically; fit thresholds/normalization on training history only; remove training labels whose outcome windows overlap the test interval. Treat repeated inspection of walk-forward results as development, not fresh confirmation. Preserve an untouched evaluation period or forward paper observation. Retain every attempted variant and failure; report uncertainty, sample dependence, per-regime coverage and comparisons to a matched baseline. Randomized tests must preserve the relevant market structure and measure excess performance against their null distribution.

**Counterexamples:** shuffling dates need not produce zero raw profit in a rising market; it can correctly retain positive market exposure. A component with zero marginal correlation can still matter in an interaction, so D4's unconditional “kill before combining” is not a general statistical law. Neither counterexample proves H1 works; both invalidate the proposed acceptance shortcuts.

Chronological splits and gaps are explicit in [TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html); repeated strategy selection is the subject of [The Probability of Backtest Overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf). These support the methodology concern, not a claim that SatMaps has a profitable edge.

## Should-fix — before cutover V22

1. **Make disclosure and mode definitions consistent.** VISION §§2–4 makes Stack home for both densities and bars T1. MATRIX F1/F5 makes it beginner-only; D1 labels multiple composites T0; E6 and JSON V13 put bars on the row; V20 restores confidence NN/100 after V13 replaces it. Fix V00B/C with one tier/mode contract and mark obsolete matrix proposals superseded. A pro density must not silently change evidence or policy.

2. **Preserve both selection routes.** MATRIX E4 requires fresh momentum and proven-leader pullbacks; Part F's serial coil→accum→near-pivot funnel can exclude the second route. Define candidate-family branches with explicit evidence rather than insisting every valid trade follows the same contraction state. Preserve one six-pillar mental model, with a union of qualifying families and disclosed overlap.

3. **Keep counterevidence beside the attractive setup.** MATRIX E3's count and Part G's tight+loud “act” language invite confirmation. Show disqualifiers, missingness, weakest pillar and an invalidation condition without requiring T2 discovery. Reactor and delivery are activity proxies, not proof of institutional identity or buying intent; use proxy language. Tight+loud can also be distribution. Define raw RMV/Reactor versus composite axes before V16.

4. **Specify a no-trade and unavailable-data state.** MATRIX F3 mentions cash as valid, but F4 sizes the top name even while intermediate rows are unavailable. Distinguish zero valid opportunities, restrictive filters, stale data, missing evidence and calibration pending. No automatic fallback to an arbitrary top candidate. Counts must reconcile to a named universe and shared filter state.

5. **Restore the accessibility bar.** V19's chip text ≥3:1 contradicts `archive/REVIEW_VISUAL_UX_2026-09-17.md` §§1–2's normal-text ≥4.5:1 requirement. Use the correct text-size criterion, keyboard-equivalent hover/click behavior, focus return, non-color status, reduced motion and drawer semantics. Apply these to the actual finished screens. [W3C contrast minimum](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html).

6. **Specify freshness across the whole artifact.** V15's timestamp is necessary but not sufficient. V00D needs market session, generation time, each external source's as-of time, coverage and stale/unknown reason. Missing safety inputs must not silently become tradeable. Make an old saved HTML visibly old. A nightly EOD decision is a next-session conditional plan, not a live execution signal.

7. **Extend the risk contract beyond a per-name stop.** Champion R3/R6 and P3/P5 are not resolved by V15's gap note. Distinguish planned stop loss from adverse-gap scenarios and unfillable exits. Define stop width and chase behavior without silently adopting the audit's hand-set constants. For SME support, obtain effective lot/tick metadata, round quantity down to valid lots and reject an unaffordable lot; otherwise explicitly exclude the segment. Use actual available cash, existing commitments and applicable settlement, rather than assume proceeds are immediately reusable. [NSE SME trading](https://www.nseindia.com/static/products-services/emerge-sme-trading-system), [settlement cycle](https://www.nseindia.com/static/products-services/equity-market-settlement-cycle).

8. **Preserve portfolio and lifecycle work during deletion.** `SatMaps/DESIGN_V2_ADAPTATIONS.md:U2` already specifies watchlist heat/exposure; legacy G48 specifies lifecycle/rebases. These are not wholly new ideas. V22 deletes S1–S4 without a named landing for watchlist selection, hypothetical versus actual holdings, open risk, overlapping themes and saved decisions. Define their landing inside Dossier/Radar/Stack before deletion; verify what is actually implemented rather than treating old DONE markers as proof.

9. **Keep the offline artifact promise explicit.** `SatMaps/README.md:Canonical constraints` promises a self-contained offline HTML. VISION §5's JS source modules are compatible only if packaging embeds/bundles required runtime assets. A CDN or external module fetch changes the promise. V00D's payload slimming must retain T2, charts, supported lenses and replay history, not just first-screen fields.

10. **Restore earnings acceptance and calibration lineage.** Legacy G34 requires 20 dual-tag sessions; V21 loses that duration and uses undefined “measured improvement.” Resolve H6's absent fundamentals source explicitly; it cannot be a required completed comparison until source coverage exists. If earnings logic changes after V11, rerun affected validation rather than retain an approval for different inputs.

11. **Measure the speed promise through correct decisions.** VISION §§1/9 promises beginner <60s and pro <15s, but no node tests either. At V00B prototype and again before V22, use representative beginner/pro users, declared viewports and cases including no-trade, missing data, unsafe name and normal opportunity. Record completion time, correctness and ability to explain invalidation. Hover polish alone does not establish either timing target.

12. **Fix the source package.** VISION contains literal backtick-n text instead of normal line breaks; MATRIX contains the same defect in sections. The audit prompt references a missing audit and moved files. JSON V00A invokes “round-4-style” without a SatMaps reference artifact; the root's frozen round-4 instruction concerns another project's v5 design. Choose and link a SatMaps visual reference rather than inherit an ambiguous cross-project style. This is document hygiene, not a reason to rewrite application code during this audit.

## Acceptance audit — vague or incomplete clauses across the graph

These are the clauses that cannot independently establish DONE. Some adjacent checks are already objective; they are not discarded merely because the overall criterion is incomplete.

| Node | Clause needing definition | Replacement evidence |
|---|---|---|
| V00A | “full scale”, “round-4-style” | Approved token manifest/reference; lint with stated exceptions and computed contrast |
| V00B | “navigable” | Enumerated routes, focus order, empty/error states; drawer versus page behavior |
| V00C | fixture data; “ONLY vocabulary” | Named fixtures for normal/null/error/overflow; explicit extension procedure |
| V00D | field list + unspecified schema assert | Versioned types, units, enums, availability, missingness and compatibility fixtures |
| V01 | “thin name”, “reduced size” | Boundary/null/unit tests; expected quantity and limiting reason on every consumer |
| V02 | LTASM/STASM “unaffected”; zero regressions | Stage matrix, actual source coverage/freshness and named regression suite |
| V03 | “override visible”, BULL unchanged | Policy precedence and expected risk/quantity for each state; unknown regime case |
| V04 | byte-diff and unspecified module caps | Frozen input/baseline; deterministic semantic payload comparison; named lint limits |
| V05 | “computed once”, “etc.” | Enumerated canonical functions/consumers; no alternate scoring path |
| V06 | “~0”, “verified not optimised” | Frozen dataset/splits, null distribution, tolerances, maturity and audit manifest |
| V07 | every weight source/visible label | Exhaustive weight-to-run inventory and UI checks on every surviving score |
| V08 | faller beats permanent 12 | Defined same-context fixture and missing-history behavior; research result separated from formula test |
| V09 | divergence beats spike | Defined numeric fixture; down-direction/distribution and missing-delivery cases |
| V10 | top-percentile ADRMAX | Window, percentile, units, green definition, warmup, tie handling and independent formula tests |
| V11 | “beats best”, required H1–H7 | Predeclared metric/horizon/margin/uncertainty; explicit insufficient-data status for H6 |
| V12 | sentences/status/counts; “calibrated” | Shared cohort/filter invariants and versioned feature approval state |
| V13 | A+, visibility, risk policy | Non-circular evidence rules, unknowns, safety precedence and authorized sizing policy |
| V14 | zero motion; keyboard reachable | No idle animation; controls reachable/operable; stable selection after sort |
| V15 | “above fold”, “single truth” | Declared viewport/zoom and long/null content; identical plan across copy/export/views |
| V16 | “validated”; four zones | Explicit axes/boundaries/labels and approval state; keyboard and no-data behavior |
| V17 | DOM/DOM-string verifiable | Correct event date/base identity; no lookahead; chart output matches source events |
| V18 | sparkline/gauge render | Exact series/date/domain/units, gaps and accessible equivalents |
| V19 | visible focus, unspecified gate | Correct contrast threshold and named interaction/assistive checks across all final screens |
| V20 | badge cap/consequence/settings demotion | One approved disclosure spec; route screenshots plus semantic/DOM checks |
| V21 | “measured improvement” | Restore observation window; frozen comparison, sample floor, metric and rollback |
| V22 | “carry daily workflow”, “slimmed” | Scenario coverage, performance budgets, saved-state migration, offline and rollback checks |
| V90 | “unchanged” | Link preserved acceptance and explicit owner activation condition |
| V91 | “blocks final sizing defaults” | Explicit policy decision record and blocking dependency |
| V92 | mark superseded once shipped | Terminal status plus replacement linkage understood by the scheduler |
| V93 | “unchanged” | Exact upstream prerequisite, source contract and owner of unblock |
| V94 | “unchanged” | Backfill coverage/provenance requirement and owner activation condition |
| V95 | needs session/“unchanged” | Separate live scope, freshness/failure contract and explicit activation condition |

## Over-build / cut list

- **Cut the mandatory standalone Quadrant from initial cutover.** VISION §3/V16 adds a fifth destination while trying to simplify navigation. Start it as a linked lens in Board. Promote it only if task testing shows a distinct benefit; advanced interaction remains a requirement.
- **Cut duplicated confidence machinery at T0.** V07/V13/V20 currently maintain an old blend, new edge counter and composite bars. Retain one auditable summary, contrary evidence and drill-down; archive research scores rather than competing with them.
- **Defer speculative indicator ports and unsupported fundamentals/float.** MATRIX F12/F13/F18 already permits dropping stubs/omitting unavailable sources. Mapping an indicator to a pillar does not establish incremental value. H6 stays explicitly pending rather than blocking unrelated valid work.
- **Cut claims of exact closed-source reproduction.** MATRIX Group 9 admits inferred formulas; V10's “author intent” does not identify exact defaults. Rename the existing ADR band honestly now; implement a documented local range gauge only if it earns its cost.
- **Cut mandatory calibration of redundant features merely because they exist.** MATRIX calls displayed-but-unscored evidence orphaned. Evidence can be useful without entering a scalar. Disclose raw evidence only where it helps a decision, and test incremental value before adding weights.
- **Cut perpetual motion and decorative urgency, not visual ambition.** The owner now explicitly requires advanced visual quality. Use linked transitions, responsive inspection and deliberate replay; no pulsing BUY cues, endlessly moving targets, or animated gains that imply reliability.
- **Do not add a full broker/portfolio platform to this migration.** Preserve lightweight holdings/watchlist import or manual state, decision journal and aggregate exposure. Live trading remains separately scoped.

## Missing list — landing and pass condition

| Addition/preservation | Phase/node | Pass condition |
|---|---|---|
| Historical feature/source manifest and replay readiness | Before V06; V00D | Frozen-session reproduction; future-input invariance |
| Correct execution/maturity/cost contract | V06 | Independent gap/lock/no-fill/ambiguous-bar fixtures |
| Complete experiment ledger and frozen validation protocol | V06/V11 | Failed trials retained; any formula/split change invalidates prior approval |
| Counterevidence and invalidation | V00C, V12/V15 | User can identify the strongest contrary fact before acting |
| Blind replay and pre-outcome decision capture | Lens in Stack/Dossier, before release | Future outcomes inaccessible until decision recorded; resets logged |
| Freshness/coverage/unknown state | V00D, V02/V15 | Stale/missing evidence changes the verdict everywhere consistently |
| Effective security metadata, lots and settlement-aware cash | V01/V02/V15 | Invalid lot or unavailable cash never produces executable quantity |
| Position management: stop changes, thesis failure, event review, exit/partial-exit notes | V15; preserve G48 | Existing holding remains trackable after it leaves candidate filters |
| Portfolio heat/overlap and planned-versus-held distinction | V13/V15; preserve U2 | Sum exposure/risk once per position; disclose missing holdings and theme overlap |
| No-trade night and unavailable-data explanations | V12 | Empty cohort cannot silently become an unrelated sized trade |
| Review/journal loop including passed opportunities | V15, optional replay lens | Timestamped reason/outcome comparison and portable export |
| Actual usability/performance/offline release gate | V19 plus new release node → V22 | Timed correct tasks; performance budgets; reduced-motion/keyboard/offline parity |
| Approved visual direction and interaction prototype | V00A–C | Real-browser reference demonstrates the owner's visual bar before the shell freezes |

## Data-contract realism by surface

| Surface | Feasible foundation | Missing contract or source |
|---|---|---|
| Stack | Existing regime/theme summaries and basic snapshot fields | Historical composites, cohort semantics, policy state, unavailable-data behavior |
| Board | Returns/RS from prices plus owned taxonomy | Point-in-time taxonomy and coverage; fundamental peer rankings require fundamentals |
| Radar | Existing candidate/base/price fields | Validated edge semantics, security metadata, portfolio/cash context |
| Dossier | Price history plus base geometry can support a conditional plan | Real holdings/cash, surveillance, event timestamps, lots; EPS/sales/float external |
| Quadrant | Current raw activity/tightness when calculated from adequate source bars | Historical RMV/Reactor series, axis contract and validation of any action labels |

Daily OHLC can describe an end-of-day gap-retention proxy; it cannot establish intraday path, exact trigger time, projected live volume or execution order. Snapshot storage does not create missing feed data. V00D must permit null-with-reason and distinguish external availability time from market date.

## Disagreements with prior audits

- **Champion R1:** the stated ₹5L position versus ₹3Cr average daily turnover is about 1.67%, not by itself “days of its volume.” Independent check: ₹3Cr × 1/60 = ₹5L. At the proposed 0.5% participation rate, it is about 3.33 day-equivalents of that participation budget, not total turnover; neither measure guarantees an exit. Preserve the liquidity concern, correct the rationale, and validate any chosen cap.
- **Champion R2/P2:** a confidence cap of 40 is not a substitute for an explicit eligibility verdict. It blends opportunity and execution safety and can be bypassed by another score. B4 separates them.
- **Champion P5/R6:** a fixed gap buffer cannot guarantee a stop fill through a locked market. Label adverse-gap scenarios and unbounded execution uncertainty; do not call a buffered planned loss a maximum loss.
- **Champion Part C:** “single best accumulation tell,” “highest-probability breakout,” and “synergy is the whole edge” are not established by an inventory of missing score inputs. MATRIX D3 correctly recasts these as hypotheses; V11 must preserve that uncertainty.
- **Older cockpit review:** its snapshot-memory criticism has been addressed in storage existence, but not enough for the newly proposed calibration fields. Do not repeat “no memory” as a current finding. Its warning about offline payload splitting remains relevant to V04/V22.
- **Visual review:** preserve its normal-text contrast and interaction requirements. Do not import the historical measured failure counts as current measurements or downgrade them to 3:1.

## Red-team

Assume the tool ships exactly as written: a trader sees an animated, attractive five-edge setup while the failed sixth edge is risk, interprets activity as institutional buying, and doubles risk under V13. Several shortlisted names belong to the same theme; the saved plan uses yesterday's status and says little about current cash or existing positions. Price gaps beyond the pivot, then locks below the stop, so the displayed planned loss is unattainable. The research still looks reassuring because repeated experiments shared a short historical sample and the cited scorecard never modeled those fills. A refined interface makes the mistaken conclusion faster and more convincing unless contrary evidence, source freshness, execution limits and honest validation are equally prominent.

## Recommended order and completion checks

1. Reconcile policy/source/graph contracts and capture the visual bar. Pass: canonical graph, explicit parked states, reliable citations and no ambiguous money-policy authority.
2. Design V00A–C as an interaction prototype while fixing independent current safety defects. Pass: approved visual reference, keyboard/reduced-motion behavior, no invented data.
3. Inventory sources, complete V00D and verify replay/execution infrastructure. Pass: immutable historical reproduction and fill fixtures.
4. Compute experiments, evaluate through frozen V11 protocol, promote only approved versions. Pass: failed hypotheses retained; no unapproved influence on production outputs.
5. Implement the linked daily workflow, preserve saved watchlist/position features, and run the full release gate before V22. Pass: timed correct tasks, source/safety consistency and offline rollback.

Coverage: contradictions/drift → B3–B7 and should-fix 1–2; missing pieces → missing table; sequencing → B3/B6/B7; over/under-build → cut list and acceptance table; IA/disclosure → should-fix 1–4/11; data realism → B1/B2/B5 and surface table; India risk → B5 and should-fix 7. Missing prior audit explicitly disclosed above.

Risks: this is a source-backed plan audit, not proof of live behavior, accessibility compliance, profitable signals or reduced cognitive bias. Historical source availability and event-time fidelity still require the proposed readiness checks. Exact user-referenced Astra/Fable showcase posts were not supplied; visual research is a separate companion to this audit.
