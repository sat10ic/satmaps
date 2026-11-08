# RTS direction review

Attribution-ID: attr-satmaps-rts-direction-review-20260919-astra

## Verdict

Keep the RTS visual language and a turn-based craft-training loop. The direction offers a coherent alternative to a conventional trading dashboard: inspect terrain, commit a conditional plan, advance a recorded session, review the decision. The current documents still contain contradictions that can turn process training into outcome chasing; resolve those before implementing progression or labeling simulated fills as actual trades.

This review covers the current mechanics document, RTS specification, handoff, owner decision, execution prompt, graph and saved map/Dossier screenshots. It does not certify current live animation, usability, trading performance or cognitive improvement. The screenshots are visual evidence only, not measurements of current runtime behavior.

## What earns its place

- **Muster before Deal:** reviewing existing commitments before considering new opportunities is a clear workflow. For the current craft-training scope, those commitments can be explicitly simulated positions; do not silently reintroduce the owner's live portfolio.
- **Ambush as a conditional plan:** a precommitted entry, invalidation and reason makes the later comparison meaningful. It is neither a broker order nor proof of a fill.
- **Persistent Hold/watch states:** retaining the same setup identity across turns supports observing development rather than repeatedly starting from scratch.
- **Blind replay:** commit before reveal, then compare evidence and process. This is a stronger training mechanism than decorative badges.
- **Counterevidence on the card:** the saved Dossier capture places contrary evidence, invalidation and unknowns with supporting evidence. Preserve this at every interaction depth.
- **Spatial market map:** the saved isometric capture gives the tool a distinct identity. Keep the flat/list equivalent for precise comparison and accessibility.

These are design judgments, not measured improvements in trading behavior.

## Changes needed before execution

| Priority | Source | Conflict and correction |
|---|---|---|
| Blocker | `DESIGN_GAME_MECHANICS_2026-09-19.md` §9 versus §§3/4.1; JSON V15/V96 | The later owner direction parks personal positions-as-units and the fills-based character sheet, but V15 requires M1–M5 and P1. Keep craft discovery/entry/exit/management training active; park live-personal-fill analytics explicitly. Do not call planned values actual behavior. |
| Blocker | Mechanics §§4.3–4.4 versus §5 | “No unit below −1R,” fills within a threshold, and “size plays to full heat” depend on outcomes or encourage risk consumption. Remove these as XP/chapter/achievement conditions. Reward precommitted, observable process independently of gain/loss; unused capacity is legitimate, never wasted mana. |
| Blocker | Mechanics S5; scenario bank E3/E4/X2; saved Dossier gap wording | A daily high crossing a trigger is not an actual fill record. A gap does not prove a fill at the open; high=low alone does not prove an exchange lock or absence of fills. Distinguish planned order, modeled execution under an explicit assumption, unknown execution, and imported actual fill. Use V06 alone for modeled outcomes. NSE separates an order's trigger from its market/limit execution: [NSE order-driven trading](https://www.nseindia.com/static/products-services/emerge-institutional-trading-platform-trading-system). |
| Blocker | V00A acceptance 11; V00E dependency on V00A | V00A must demonstrate states defined in V00E, while V00E waits for V00A. This is a semantic cycle despite an acyclic JSON graph. Freeze the required state/verb contract before the prototype's final gate, or put a clearly defined provisional contract in V00A and reserve V00E for validating it. |
| High | RTS spec §2/§5 versus mechanics S6 | Fog means missing/stale evidence in one document and unvisited-by-user territory in another. Give these separate encodings and labels. Opening a territory changes attention history, never source coverage or eligibility. |
| High | Mechanics S1/S2; §9.1 tests 6–7 | A small mandatory hand can hide rejected alternatives and reinforce selective attention. Preserve search/all-candidate access and explicit omitted counts; allow a no-trade/skip-rest reason without a penalty. Distinguish the timed decision-glance target from a complete training session. The mandatory full-night workflow has not been shown to fit the pro target. |
| High | Mechanics M1 | Stop distance as “HP” invites false safety: moving a stop farther away can make the unit look healthier while increasing risk. Show stop distance, planned risk and adverse-gap uncertainty separately; stop edits must not improve a process score merely by expanding the distance. |
| High | Mechanics §4.2 versus §9.1 test 7; V24 | Unlocking analytical screens conflicts with switching the game off without losing capability. Keep safety, evidence and analytical functionality available in plain mode; progression can reveal guidance, optional exercises and presentation flourishes. Do not require an owner decision to inspect essential evidence. |
| High | Mechanics §9.2 | Ten off-sessions and ten different on-sessions mix treatment with session difficulty, regime and learning order. Predeclare matched cohorts/assignment and counterbalance order where feasible; record accuracy, abstention, time and adverse behavior, not just fewer trades. Call this usability exploration, not proof of reduced bias. Do not make a discarded winner proof that discarding was a mistake. |
| High | Scenario bank M3 | A reference-price mismatch does not identify a split/bonus type and ratio. Require authoritative corporate-action metadata before adjusting levels; otherwise flag the discontinuity and withhold unsupported adjustments. NSE publishes action type and date records: [corporate actions](https://www.nseindia.com/static/investor-relations/corporate-actions). |
| High | V19 versus V20/V24/V26 | Accessibility testing can precede final disclosure, progression and honest-state changes. Release must validate the final shipped composition, not merely collect DONE marks from different versions. |
| Medium | `PROMPT_EXECUTOR_VNEXT_2026-09-19.md` | It conflates V00E with V05 replay, retains obsolete WATCH/ACT/SKIP as the primary grammar, treats the plan as frozen despite reopened nodes, and hardcodes historical turn counts. Use the current graph and observed dataset counts; preserve earlier interactions only where compatible with the new verbs. |

## Visual assessment of the saved captures

The engraved isometric terrain is the distinctive asset. The rest still reads as a dense dashboard: a large control/header band, tiny map labels, repeated pill counters, and a tall inspector filled with formula/provenance prose. This is a composition judgment from the saved captures, not a measured contrast or font-size failure.

Recommended emphasis: give the map or dealt hand more of the first viewport; let selection transform into the inspector with spatial continuity; keep the decision, case against and missing-data state immediately legible; move lengthy formula explanations to an explicit inspect tier. Do not hide safety or freshness to make the screen cleaner. Missing data should look deliberately unresolved, not mysterious or inviting to gamble on.

Use an RTS control language with turn-based decisions: optional animation explains a transition, then stops. “RTS” need not mean a ticking clock, live feed or frantic control loop in an EOD tool.

## First implementation slice

Build one complete craft-training night: load a real frozen session → acknowledge simulated existing commitments or explicitly none → inspect candidate hand/all-candidate list → Play/Hold/Discard with reasons → save a conditional Ambush plan → lock decisions → reveal a supported next-session state or honest unavailable outcome → review/export → restart. Stance controls can be demonstrated on labeled training fixtures; actual-fill-dependent personal analytics remain parked.

Policy-dependent supply, heat, size and numeric rewards stay unavailable when authorization/data is absent. This must block unsupported executable quantities, not block exploration, journaling, discard/hold decisions or the honest no-trade outcome. A completed decision session is not necessarily a traded session.

## Verification performed

- Current graph parses and topologically sorts with all 37 nodes resolved; a second count from the topological result equals the node count.
- All nine current `test_build_graph.py` tests pass, including generated-board parity, cycle rejection, parked selection and cutover prerequisite rejection.
- Current picker returns V00A. V00A/V00B/V00C/V00E are TODO; V01–V03 are recorded DONE; V91/V96 are PARKED. DONE safety nodes were not re-audited here.
- Read the owner decision's approval and subsequent reopening note: the earlier approval does not close the newer mechanics clauses. No approval was fabricated or status changed in this review.

Risks: live browser behavior and the saved screenshot's freshness were not reverified. Nine graph tests do not detect semantic design contradictions. Runtime truthfulness, fill simulation and behavioral benefit remain separate acceptance work. This review proposes corrections; it does not silently rewrite the concurrently evolved graph or implement the game.
