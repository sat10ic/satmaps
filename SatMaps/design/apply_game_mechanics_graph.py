# -*- coding: utf-8 -*-
"""Apply the corrected SatMaps professional desk-simulator graph contract.

Attribution-ID: attr-satmaps-v00e-contract-correction-20260919-082

This is the canonical, idempotent graph adapter. It corrects the earlier mechanics
adaptation: V00E is a dependency-free contract gate, V00A follows it, V26 is the
release-blocking core matrix, and progression plus the 35-scenario expansion stay
post-core. The product is a professional, institutional desk simulator: game feel
may guide calm interaction but never replaces trading vocabulary or evidence.
Run ``py design/build_graph.py --sync`` after this adapter.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
GRAPH = HERE / "build_graph_v2.json"
SOURCE = "DESIGN_GAME_MECHANICS_2026-09-19.md"
CONTRACT = "V00E_HONEST_STATE_CONTRACT_2026-09-19.md"
DIRECTION = "INSTITUTIONAL_DESK_DIRECTION_2026-09-19.md"
ATTR = "attr-satmaps-v00e-contract-correction-20260919-082"


V00E_ACCEPTANCE = [
    "The three professional modes are EOD Desk (Tonight), Live Monitor (Live Watch) and Weekend Research / Investment Committee (Weekend Review). Risk Review and Replay / AAR are analytical surfaces available across those modes; each screen has one dominant task.",
    "WATCH (W), ACT (A) and SKIP (S) are the sole public commands. ACT locks a hypothetical plan with planType DIRECT or CONDITIONAL; Stance is a contextual record, never a global command. Legacy command records migrate without competing visible vocabulary.",
    "workflowPhase is BRIEF, DECIDE, REVEAL or REVIEW; cardLifecycle is HAND, RESERVE, LOCKED, RESOLVED or CRUMBLED; visibility is CONCEALED or REVEALED; executionEvidence is UNAVAILABLE, MODELED or ACTUAL; executionState is PLANNED, NOT_TRIGGERED, NO_FILL, FILL_UNKNOWN, LOCKED_MARKET or RESOLVED; dataState is AVAILABLE, MISSING, STALE, WRONG_SESSION, DUPLICATE_SESSION or BUILD_DEGRADED; reviewState is UNREVIEWED or REVIEWED.",
    "reviewState records attention only and remains separate from evidence and dataState. Missingness, staleness, wrong session and duplicate session communicate evidence quality and never become attention states.",
    "Every decision record is append-only and contains session, symbol, command, reason, plan version, timestamp, source mode and later reveal state. ACT records planType; a reveal may attach evidence but cannot rewrite its original decision.",
    "Supply and heat use {availability, reason, cap}. In core availability is UNAVAILABLE, cap is absent, and a hypothetical normalized-R training decision must not claim personal-risk fit or create an executable order.",
    "Live Monitor watches only predeclared EOD plans for trigger, gap-through / no-chase, invalidation, safety and data state. It never sends orders; without an approved source contract it renders UNAVAILABLE and does not fabricate a signal.",
    "The six-pillar inventory uses T0 / T1 / T2 disclosure in each professional mode. Composites remain UNAVAILABLE until their exact experiment version is APPROVED; raw evidence, provenance and safety / honest states remain visible.",
    "The interaction and QA method borrows concepts only from game-design-skills-bundle (PolyForm Noncommercial), while novel-to-game and game-ui-design-workflow (MIT) inform the documented source-to-QA pipeline and screen/component contracts. No third-party assets, code or text are copied.",
    "The matched historical-session playtest protocol pairs sessions by regime and candidate count, uses a counterbalanced mechanic order, measures task time separately from decision error, and records directional conclusions only.",
    "Each named honest state has one non-color visual and accessible text treatment across the five working surfaces. Gap-through, same-bar trigger/stop, locked market, no fill, missing history, stale source, wrong session and unavailable risk remain distinct from pass/fail and actual fills.",
    "The current visual shell is replaceable. Data, honest-state, offline, accessibility and behaviour contracts remain binding while presentation may be rebuilt as a calm institutional desk with no dense map-first or reward-driven presentation.",
]

V00A_ACCEPTANCE = [
    "V00A conforms to V00E and the V00F baseline contract before it can claim approval. Its single canonical store drives pure renderers for the five linked screens.",
    "WATCH / ACT / SKIP on W / A / S are the sole visible commands. SKIP requires a reason; ACT stores planType DIRECT or CONDITIONAL, and Stance is contextual. Legacy records migrate without visible alternative commands.",
    "A keyboard-complete simulated historical session follows BRIEF, DECIDE, REVEAL and REVIEW, every-card Watch / Act / Skip or skip-remaining/no-trade, fixture-labelled reveal, journal inspection and clean restart.",
    "Next-session reveal names fixture, MODELED, ACTUAL or UNAVAILABLE evidence. Daily OHLC alone is never labelled an actual fill.",
    "Supply and heat render UNAVAILABLE with a reason and no cap/default. Hypothetical normalized-R decisions are training records, never personal-account assets, broker orders or claimed fills.",
    "Live Monitor displays only predeclared plan monitoring; an unapproved source produces an explicit UNAVAILABLE state and never an invented intraday signal or order action.",
    "DOM carries controls, cards, journals and accessible text; SVG carries optional contextual links, comparisons and turn dial; Canvas is decorative only. Reduced motion preserves every analytical state and interaction without urgency, casino effects or perpetual motion.",
    "The benchmark uses warmed-up repeated input/frame samples with percentile budgets and retains maximum frame time as a diagnostic only.",
]

V00B_ACCEPTANCE = [
    "The working surfaces are EOD Desk (Tonight), Live Monitor, Weekend Research / Investment Committee, Risk Review and Replay / AAR. Each route declares its dominant task, T0 / T1 / T2 disclosure and available / unavailable state; no dense map-first route is required.",
    "Build and validate the EOD Desk baseline before multiplying working surfaces. Its main Watch / Act / Skip action is recognizable within three seconds, with calm professional terminology.",
    "Focus order, drawer/page behavior, focus return, direct-link behavior, persistence, and empty/loading/error/unavailable/no-trade states are specified for every route.",
    "workflowPhase is BRIEF, DECIDE, REVEAL and REVIEW with explicit acknowledgement. Card lifecycle, reviewState and append-only Watch / Act / Skip records are canonical state, not rendering details.",
    "The six pillars and disclosed candidate-family overlap organise evidence. Composites remain unavailable until calibrated and approved; raw evidence, provenance and safety state remain available at T2.",
]

V00C_ACCEPTANCE = [
    "Reusable components cover the plan card, command panel (WATCH / ACT / SKIP with W / A / S), evidence and counterevidence, freshness, filter trail, plan, normalized risk, gap exposure, missingness, comparison and provenance. ACT uses planType DIRECT or CONDITIONAL and Stance is contextual management.",
    "A SKIP records a reason. Legacy records migrate to the canonical public command model without data loss; no alternative global-command grammar remains.",
    "Each component renders named normal/null/error/overflow fixtures and an accessible text equivalent; keyboard and reduced-motion paths provide equivalent information.",
    "Supporting and contrary evidence, weakest pillar, invalidation and unknowns are co-located; activity is labelled as a proxy, not institutional intent. The card is a calm professional checklist without reward-driven treatment.",
    "The card presents trigger and stop, normalized risk, gap exposure, evidence quality, data state and an always-present contrary line. Supply and heat are UNAVAILABLE in core and cannot produce personal-sizing or order claims.",
]

V15_ACCEPTANCE = [
    "The Plan Dossier, journal and Replay / AAR operate only on simulated historical scenarios and hypothetical plans; they do not manage personal-account state, cash, commitments, portfolio heat, broker orders or claimed real fills.",
    "Each simulated scenario keeps its decision, rationale, contextual stance revisions and reveal evidence append-only. A later reveal attaches evidence without changing the pre-reveal record.",
    "The plan presentation reports stop distance, current normalized risk and gap exposure as separate fields. Widening a stop cannot appear as improved health.",
    "Stance confirmation or revision records a reason; an after-action review describes the historical outcome and its evidence state without issuing an executable instruction.",
    "Live Monitor watches only predeclared EOD plans for trigger, gap-through / no-chase, invalidation, safety and data state. It never sends orders; an unapproved source remains UNAVAILABLE.",
    "Dossier, EOD Desk, Risk Review, Replay / AAR and Weekend Review retain the full candidate set and filter trail, including no-trade and skipped candidates.",
]

V26_ACCEPTANCE = [
    "V26 is the release-blocking core honest-state matrix for the canonical V00E dimensions and V25 declared-plan monitoring across EOD Desk, Live Monitor, Weekend Research / Investment Committee, Risk Review and Replay / AAR.",
    "Core fixtures separately cover gap-through, same-bar trigger/stop ambiguity, LOCKED_MARKET, NO_FILL, FILL_UNKNOWN, MISSING history, STALE source, WRONG_SESSION, DUPLICATE_SESSION, BUILD_DEGRADED and UNAVAILABLE supply/heat.",
    "No matrix cell collapses ambiguous evidence into pass/fail or labels daily-OHLC modeling as ACTUAL. Every cell includes a non-color indicator and accessible equivalent.",
    "The matrix verifies the same append-only decision record, reveal attachment and T0 / T1 / T2 evidence/provenance statement through every working surface, including Live Monitor UNAVAILABLE for an unapproved source.",
]

V12_ACCEPTANCE = [
    "EOD Desk presents the six-pillar evidence ladder, shared cohort, universe and filter trail across concise and detailed densities; counts reconcile at each candidate-family branch and disclosed overlap.",
    "Zero opportunities, restrictive filters, stale data, missing evidence and calibration pending have distinct explanations; none falls through to an arbitrary top candidate.",
    "Approved evidence, raw evidence and unavailable evidence are visually distinct; strongest contrary fact and invalidation are visible before drill-down at T1, with raw provenance at T2.",
    "The dominant command panel renders WATCH / ACT / SKIP with W / A / S hotkeys. It records hypothetical plans only, preserves user decisions against computed suggestions, and supports intentional no-trade completion.",
    "BRIEF, DECIDE, REVEAL and REVIEW are calm historical-session phases. Supply and heat remain UNAVAILABLE in core; neither can generate a personal-size, broker-order or executable-fill claim.",
]

V13_ACCEPTANCE = [
    "Candidate rows separate eligibility, opportunity evidence, uncertainty and plan state; an ineligible or unknown-safety name cannot become actionable through score or rank.",
    "Fresh-momentum and proven-leader-pullback families remain selectable with overlap disclosed; no universal serial funnel excludes either family.",
    "Rows show T0 decision summary, T1 counterevidence/invalidation and T2 provenance. Any composite is labelled APPROVED, EXPERIMENTAL, INSUFFICIENT or UNAVAILABLE with its exact version.",
    "Current authorized policy remains a safety guardrail. Core renders normalized historical risk and unavailable supply/heat rather than personal sizing, account balances or order instructions.",
    "The table is a concise professional candidate surface; lifecycle state and filter trail are visible without role-playing framing.",
]

V14_ACCEPTANCE = [
    "Theme, regime and quadrant context share selection, cohort, filter trail and date with the working surfaces; context is secondary to the current EOD, live-monitor or review task.",
    "Quadrant has explicit axes, boundaries, units, raw/composite mode, missing-data state and keyboard access; no action label appears without APPROVED evidence.",
    "Session changes preserve identity and interpolate layout only between observed states; direct date jump, pause and reduced-motion modes retain all analysis.",
    "No marquee, moving click target, perpetual motion, reward animation, fictional-world metaphor or unsupported authoritative number exists. Visual richness follows evidence quality, never signal strength.",
]

V16_ACCEPTANCE = [
    "Replay / AAR supports blind, deterministic historical sessions: compare candidates, record WATCH / ACT / SKIP before reveal, then inspect the evidence-labelled outcome without mutating the frozen source session.",
    "Pinned comparisons synchronize a past-date cursor and show structure, liquidity, missing evidence, theme overlap, invalidation and filter trail with keyboard and reduced-motion parity.",
    "Gap-through, no-chase, lock, no-fill and same-bar ambiguity use the one V06 execution model. A replay never turns daily OHLC into an ACTUAL fill or a simulated plan into an order.",
    "Historical chapters may later measure process accuracy, evidence handling, task time and traceability. They cannot reward P&L, pressure activity or lock an analytical tool.",
]

V20_ACCEPTANCE = [
    "One approved disclosure specification defines T0 / T1 / T2 across EOD Desk, Live Monitor, Weekend Research / Investment Committee, Risk Review and Replay / AAR; it composes V25 declared-plan monitoring, density changes layout only and settings stay outside primary decisions.",
    "Every scalar, label or composite shows APPROVED version provenance or explicit EXPERIMENTAL / INSUFFICIENT / UNAVAILABLE state; hidden duplicates are removed and raw evidence remains inspectable.",
    "Live Monitor renders only predeclared-plan observations. An unapproved source is UNAVAILABLE; no working surface sends orders, claims fills or invents a live signal.",
]

V23_ACCEPTANCE = [
    "Scenario matrix covers normal, empty, stale, missing, unsafe, immature, skipped, long-content and offline states across EOD Desk, V25 Live Monitor, Weekend Research, Risk Review and Replay / AAR.",
    "Saved Watch / Act / Skip records, hypothetical plans, lifecycle notes, decisions and replay history migrate with versioned forward/backward fixtures and no silent loss.",
    "Generated offline artifact matches served functionality, source/security state and supported history with no network requests; payload/performance budgets pass.",
    "A rehearsed rollback restores the prior artifact and saved-state schema; release manifest pins code, data contract, experiments, assets and checks.",
    "Cutover remains blocked until all dependencies are DONE; parked V90/V91/V93/V94/V95/V96 and conditional earnings V21 do not block preservation of current authorized behavior. The release closure covers source licensing, the baseline-screen three-second recognition check, and every shipped honest state.",
]

V22_ACCEPTANCE = [
    "Old surfaces are removed only after V23 evidence is archived and the new professional workflow covers their declared scenarios.",
    "Cutover retains the self-contained offline artifact, source/provenance detail, hypothetical-plan and decision history, unavailable-state handling and rollback path.",
    "Post-cutover smoke test repeats safety, migration, accessibility, timed correctness and offline checks against the release manifest.",
]

V00F = {
    "id": "V00F",
    "title": "Freeze professional desk experience and risk-matched whitebox baseline",
    "phase": "P-1",
    "priority": 0,
    "status": "TODO",
    "deps": ["V00E"],
    "sources": [CONTRACT, "FEATURE_MATRIX_2026-09-19.md"],
    "acceptance": [
        "The EOD Desk baseline makes its sole primary action, WATCH / ACT / SKIP, recognizable within three seconds for the target working-professional user; this is measured before other working surfaces multiply.",
        "Style, screen, component and asset contracts describe a calm institutional desk. The risk-matched whitebox loop exposes inputs, data state, rules, counterevidence, invalidation and provenance before any outcome reveal.",
        "The baseline follows the documented source-to-QA pipeline: Source analysis, Concept, World/system design, risk-matched whitebox loop, Art direction, Production and QA. It uses the feature matrix, graph and historical-session corpus as its source bible.",
        "The PolyForm Noncommercial game-design-skills-bundle contributes audit concepts only; no code, text or assets are copied. The MIT repositories inform contracts and workflow only.",
    ],
}

V25 = {
    "id": "V25",
    "title": "Build declared-plan Live Monitor with offline fixture and unavailable states",
    "phase": "P4",
    "priority": 54,
    "status": "TODO",
    "deps": ["V00D", "V15", "V00E"],
    "sources": [CONTRACT, "FEATURE_MATRIX_2026-09-19.md"],
    "acceptance": [
        "Live Monitor accepts only a predeclared EOD ACT plan and reports trigger, gap-through / no-chase, invalidation, safety and data state. It has no order action, broker integration, personal-fill record or implied execution.",
        "Offline fixtures cover AVAILABLE approved-source observations and explicit UNAVAILABLE, MISSING, STALE, WRONG_SESSION, DUPLICATE_SESSION and BUILD_DEGRADED states. An absent or unapproved source never fabricates a signal.",
        "The same append-only decision, planType, evidence/provenance statement and non-color accessible state render in Live Monitor, EOD Desk, Risk Review and Replay / AAR.",
        "Named live-source activation remains PARKED in V95 and nonblocking for release; daily OHLC remains MODELED or ambiguous, never ACTUAL fill evidence.",
    ],
}

V27 = {
    "id": "V27",
    "title": "Expand post-core honest-state scenarios beyond the release matrix",
    "phase": "POST-CORE",
    "priority": 63,
    "status": "TODO",
    "deps": ["V23", "V26"],
    "sources": ["GAME_MECHANICS s10", CONTRACT],
    "acceptance": [
        "The remaining 35-scenario expansion adds cases only after the core matrix and release closure are evidenced.",
        "Each added scenario preserves the V00E canonical state dimensions and cannot weaken an existing disclosure or evidence distinction.",
    ],
}

V24_ACCEPTANCE = [
    "V24 remains PARKED and post-core until core playtests justify an off-by-default experimental career overlay: Junior Analyst, Trader, Desk Lead, Portfolio Manager and Fund Founder.",
    "Progression may provide exercises, guidance, cosmetic presentation and process summaries. It cannot hide analytical tools, alter risk, reward P&L, penalize rest or pressure the user to trade; disabled progression preserves every working-tool capability.",
    "The deterministic historical-scenario chapters map Junior Analyst to six-pillar evidence classification; Trader to plan, trigger, invalidation and Live Watch; Desk Lead to prioritization, theme exposure and Risk Review; Portfolio Manager to regime allocation, review and experiments; Fund Founder to operating model, compliance and research pipeline.",
    "Chapter progress measures process accuracy, evidence handling, task time and traceability, never P&L. The source bible is the feature matrix, graph and historical-session corpus; the adapted MIT pipeline is Source analysis, Concept, World/system design, risk-matched whitebox loop, Art direction, Production and QA.",
    "Any experiment uses the V00E matched-session protocol and preserves full core behaviour when disabled.",
]

V96_ACCEPTANCE = [
    "V96 remains PARKED. Supply, heat, personal fills and risk constants are UNAVAILABLE in core; no cap or default is supplied.",
    "A later owner policy must not turn a historical training decision into a personal holding, broker order or claimed actual fill.",
]

REQUIREMENT_ROWS = [
    {
        "id": "Professional desk modes, commands and honest states",
        "nodes": ["V00E", "V00F", "V00A", "V00B", "V00C", "V12", "V13", "V15", "V20", "V25", "V26"],
        "evidence": "EOD Desk, Live Monitor and Weekend Research modes; Watch/Act/Skip; BRIEF/DECIDE/REVEAL/REVIEW; six-pillar T0/T1/T2 evidence; append-only plans; unavailable supply/heat; five-surface honest-state matrix",
    },
    {
        "id": "Live Monitor source and non-order boundary",
        "nodes": ["V00D", "V15", "V25", "V20", "V26"],
        "evidence": "versioned approved source contract, predeclared-plan monitoring only, explicit unavailable feed state, no order path",
    },
    {
        "id": "Post-core career progression and scenario expansion",
        "nodes": ["V23", "V24", "V27"],
        "evidence": "release baseline before the off-by-default career overlay or the remaining 35-scenario expansion",
    },
    {
        "id": "Source-derived design and baseline-screen validation",
        "nodes": ["V00E", "V00F", "V00B", "V00C", "V23"],
        "evidence": "PolyForm audit-lens boundary, MIT workflow and screen/component/asset contracts, EOD baseline before surface multiplication, three-second main-action recognition check",
    },
    {
        "id": "Professional working experience and linked analysis",
        "nodes": ["V00A", "V00C", "V12", "V14", "V16"],
        "evidence": "professional desk baseline, Watch/Act/Skip interaction, optional theme context, EOD workflow and evidence-labelled replay",
    },
]


def set_value(node: dict, key: str, value: object, report: list[str]) -> None:
    if node.get(key) != value:
        node[key] = value
        report.append(f"{node['id']}: {key} corrected")


def add_source(node: dict, source: str) -> None:
    sources = node.setdefault("sources", [])
    if source not in sources:
        sources.append(source)


def main() -> int:
    graph = json.loads(GRAPH.read_text(encoding="utf-8"))
    nodes = {node["id"]: node for node in graph["nodes"]}
    report: list[str] = []

    for source in (SOURCE, CONTRACT, DIRECTION):
        if source not in graph["source_documents"]:
            graph["source_documents"].append(source)
            report.append(f"registered source {source}")

    if "V27" not in nodes:
        graph["nodes"].append(V27)
        nodes["V27"] = graph["nodes"][-1]
        report.append("V27: added")
    if "V00F" not in nodes:
        graph["nodes"].append(V00F)
        nodes["V00F"] = graph["nodes"][-1]
        report.append("V00F: added")
    if "V25" not in nodes:
        graph["nodes"].append(V25)
        nodes["V25"] = graph["nodes"][-1]
        report.append("V25: added")

    set_value(nodes["V00E"], "deps", [], report)
    set_value(nodes["V00E"], "title", "Freeze the professional desk, honest-state and playtest contract", report)
    set_value(nodes["V00E"], "acceptance", V00E_ACCEPTANCE, report)
    add_source(nodes["V00E"], CONTRACT)
    set_value(nodes["V00F"], "deps", ["V00E"], report)
    set_value(nodes["V00F"], "acceptance", V00F["acceptance"], report)
    set_value(nodes["V00A"], "deps", ["V00E", "V00F"], report)
    set_value(nodes["V00A"], "title", "Validate the professional desk visual system and measurable baseline", report)
    set_value(nodes["V00A"], "acceptance", V00A_ACCEPTANCE, report)
    add_source(nodes["V00A"], CONTRACT)

    set_value(nodes["V00B"], "title", "Freeze professional working-surface routes, disclosure tiers and state model", report)
    set_value(nodes["V00B"], "acceptance", V00B_ACCEPTANCE, report)
    add_source(nodes["V00B"], CONTRACT)
    set_value(nodes["V00C"], "title", "Freeze professional desk component and interaction grammar", report)
    set_value(nodes["V00C"], "acceptance", V00C_ACCEPTANCE, report)
    add_source(nodes["V00C"], CONTRACT)

    d_acceptance = list(nodes["V00D"].get("acceptance", []))
    live_source_contract = "Live Monitor source contracts are versioned, approved and attributable; only predeclared EOD plans may be monitored for trigger, gap-through / no-chase, invalidation, safety and data state. An absent or unapproved feed is UNAVAILABLE and nonblocking, never a fabricated signal or order path."
    if live_source_contract not in d_acceptance:
        d_acceptance.append(live_source_contract)
        set_value(nodes["V00D"], "acceptance", d_acceptance, report)
    add_source(nodes["V00D"], CONTRACT)

    set_value(nodes["V04"], "title", "Implement the approved professional desk shell with deterministic offline templates", report)
    set_value(nodes["V06"], "title", "Build hypothetical execution and outcome simulator fixtures", report)

    set_value(nodes["V15"], "title", "Build Plan Dossier, simulated lifecycle, journal and Replay / AAR", report)
    set_value(nodes["V15"], "deps", ["V04", "V11", "V00E"], report)
    set_value(nodes["V15"], "acceptance", V15_ACCEPTANCE, report)
    add_source(nodes["V15"], CONTRACT)
    set_value(nodes["V26"], "title", "Verify the release-blocking core honest-state matrix", report)
    set_value(nodes["V25"], "deps", ["V00D", "V15", "V00E"], report)
    set_value(nodes["V25"], "acceptance", V25["acceptance"], report)
    set_value(nodes["V20"], "deps", ["V13", "V14", "V15", "V25"], report)
    set_value(nodes["V26"], "deps", ["V00E", "V15", "V20", "V25"], report)
    set_value(nodes["V26"], "acceptance", V26_ACCEPTANCE, report)
    add_source(nodes["V26"], CONTRACT)
    # AMENDED 2026-09-21 (parent, attr-satmaps-v27-20260920-190): V27 closed DONE after the
    # 35-scenario expansion landed and was verified. This adapter owns V27's deps/acceptance
    # corrections but must never re-open a closed node — the original line forced TODO on every
    # run and silently reverted the board's legitimate close (found via the graph-suite board diff).
    set_value(nodes["V27"], "deps", ["V23", "V26"], report)

    set_value(nodes["V12"], "title", "Build EOD Desk with honest cohort and no-trade states", report)
    set_value(nodes["V12"], "deps", ["V00B", "V00C", "V00D", "V00E"], report)
    set_value(nodes["V12"], "acceptance", V12_ACCEPTANCE, report)
    add_source(nodes["V12"], CONTRACT)
    set_value(nodes["V13"], "title", "Build candidate rows: eligibility and evidence without personal-money claims", report)
    set_value(nodes["V13"], "deps", ["V12", "V00E"], report)
    set_value(nodes["V13"], "acceptance", V13_ACCEPTANCE, report)
    add_source(nodes["V13"], CONTRACT)
    set_value(nodes["V14"], "title", "Build theme and regime context with an accessible Quadrant", report)
    set_value(nodes["V14"], "acceptance", V14_ACCEPTANCE, report)
    add_source(nodes["V14"], CONTRACT)
    set_value(nodes["V16"], "title", "Build Replay / AAR, blind runs and pre-outcome decision controls", report)
    set_value(nodes["V16"], "acceptance", V16_ACCEPTANCE, report)
    add_source(nodes["V16"], CONTRACT)
    set_value(nodes["V20"], "title", "Unify professional modes, disclosure and production approval rendering", report)
    set_value(nodes["V20"], "acceptance", V20_ACCEPTANCE, report)
    add_source(nodes["V20"], CONTRACT)
    set_value(nodes["V23"], "title", "Prove professional-core release closure, migration, offline parity and rollback", report)
    set_value(nodes["V23"], "acceptance", V23_ACCEPTANCE, report)
    add_source(nodes["V23"], CONTRACT)
    set_value(nodes["V22"], "title", "Cut over only after the professional-core release gate", report)
    set_value(nodes["V22"], "acceptance", V22_ACCEPTANCE, report)
    add_source(nodes["V22"], CONTRACT)

    set_value(nodes["V19"], "deps", ["V12", "V13", "V14", "V15", "V16", "V17", "V18", "V20", "V25", "V26"], report)
    set_value(nodes["V23"], "deps", ["V00D", "V04", "V05", "V06", "V07", "V12", "V13", "V14", "V15", "V16", "V17", "V18", "V19", "V20", "V25", "V00E", "V26"], report)
    set_value(nodes["V24"], "phase", "POST-CORE", report)
    set_value(nodes["V24"], "title", "Optionally prototype the off-by-default career progression overlay", report)
    set_value(nodes["V24"], "status", "PARKED", report)
    set_value(nodes["V24"], "deps", ["V23"], report)
    set_value(nodes["V24"], "acceptance", V24_ACCEPTANCE, report)
    set_value(nodes["V96"], "status", "PARKED", report)
    set_value(nodes["V96"], "decision", "Owner policy remains parked: any future supply, heat, personal-fill or risk-constant policy requires an explicit approved record. Core provides no cap, default or broker integration.", report)
    set_value(nodes["V96"], "acceptance", V96_ACCEPTANCE, report)

    for node_id in ("V01", "V02", "V03"):
        add_source(nodes[node_id], CONTRACT)
    preserved_core_boundary = "Preserved completed safety work remains a guardrail. The historical-simulator core does not expose personal-account state, account balances, supply/heat caps, broker orders or claimed actual fills."
    for node_id in ("V01", "V03"):
        acceptance = [
            item for item in nodes[node_id].get("acceptance", [])
            if not item.startswith("Preserved completed safety work remains a guardrail.")
        ]
        if preserved_core_boundary not in acceptance:
            acceptance.append(preserved_core_boundary)
        set_value(nodes[node_id], "acceptance", acceptance, report)
    v95_boundary = "V95 remains PARKED and nonblocking until an owner-approved, versioned and attributable live source exists. Any future integration monitors predeclared EOD plans only, sends no orders, and renders UNAVAILABLE when its source contract is absent."
    v95_acceptance = list(nodes["V95"].get("acceptance", []))
    if v95_boundary not in v95_acceptance:
        v95_acceptance.append(v95_boundary)
        set_value(nodes["V95"], "acceptance", v95_acceptance, report)

    for node_id in ("V01", "V02", "V03"):
        set_value(nodes[node_id], "status", "DONE", report)

    replaced_requirement_ids = {
        "Game mechanics: verbs, scarcity, progression and honest states",
        "Game mechanics: historical craft loop and honest states",
        "Professional desk modes, commands and honest states",
        "Live Monitor source and non-order boundary",
        "Post-core progression and scenario expansion",
        "Post-core career progression and scenario expansion",
        "Source-derived design and baseline-screen validation",
        "RTS game experience and linked interactions",
        "Professional working experience and linked analysis",
        "Missing portfolio/lifecycle preservation",
        "Missing simulation journal and after-action review",
    }
    retained = [row for row in graph["requirement_map"] if row["id"] not in replaced_requirement_ids]
    retained.append({
        "id": "Missing simulation journal and after-action review",
        "nodes": ["V15", "V23", "V22"],
        "evidence": "append-only historical decisions, attached reveal evidence, versioned migration and offline release closure",
    })
    retained.extend(REQUIREMENT_ROWS)
    if graph["requirement_map"] != retained:
        graph["requirement_map"] = retained
        report.append("requirement_map: corrected")

    GRAPH.write_text(json.dumps(graph, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(ATTR)
    for line in report or ["no change (already applied)"]:
        print(f"  {line}")
    print(f"nodes: {len(graph['nodes'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
