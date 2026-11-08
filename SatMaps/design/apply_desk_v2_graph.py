# -*- coding: utf-8 -*-
"""Apply the Desk Apprenticeship presentation-rebuild graph contract.

Attribution-ID: attr-satmaps-desk-apprenticeship-graph-20260921-214

Canonical, idempotent graph adapter for the clean-slate Desk v2 rebuild. Registers the spec and
coding brief as source documents and adds the seven nodes exactly as the coding brief names them:

    PRESENTATION_ADAPTER -> EOD_THEME_HERO -> SELECTION_FABRIC -> QUADRANT_SEMANTICS +
    THEME_HEAT_SEMANTICS -> PRACTICE_PIT -> HUMAN_USABILITY

Run ``py design/build_graph.py --sync`` after this adapter, then ``--pick``.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
GRAPH = HERE / "build_graph_v2.json"
SPEC = "SPEC_DESK_APPRENTICESHIP_20260921.md"
BRIEF = "CODING_BRIEF_DESK_APPRENTICESHIP_20260921.md"
AMENDMENT = ("owner-provided 2026-09-21: 'the coding agent must build a complete new UI, not reskin the existing one'; "
             "brief: 'Proposed graph amendment: add nodes PRESENTATION_ADAPTER -> EOD_THEME_HERO -> SELECTION_FABRIC -> "
             "QUADRANT_SEMANTICS + THEME_HEAT_SEMANTICS -> PRACTICE_PIT -> HUMAN_USABILITY'")
ATTR = "attr-satmaps-desk-apprenticeship-graph-20260921-214"

NODES = [
    {
        "id": "PRESENTATION_ADAPTER",
        "title": "Desk v2: independent presentation store + audited adapters + deterministic v2 builder",
        "phase": "POST-CORE", "priority": 68, "status": "TODO", "deps": [],
        "sources": [SPEC, BRIEF, AMENDMENT],
        "acceptance": [
            "design/desk_v2/ exists as a NEW root: desk_v2.html, desk_v2.css, desk_v2.js, adapters/{payload_adapter,domain_adapter,saved_record_adapter}.js; no patch/copy/import/restyle/wrap/overlay of legacy rts_game.html, rts_app.css, legacy renderers, DOM or global state (SPEC greenfield boundary). rts_atlas.js renderer prohibited.",
            "Independent v2 presentation store per SPEC 4.1 (workspace/deskMode/selectedSymbol/selectedThemeId/hoveredId/compareIds/lens/metric/displayFilter/cohortMode/quadrant/practice) with pure reducers returning state + analytic intent; DOM handlers never calculate metrics.",
            "saved_record_adapter migrates legacy decision/plan records (schema v3) preserving legacy fields exactly; idempotent; emits migration_source_version/migration_target_version; no persistence wired.",
            "tools/build_desk_v2.cjs builds a separate design/desk_v2/desk_v2.html deterministically (twice-build byte-identical) with a manifest of inlined v2 modules; network 0; no legacy PRESENTATION file inlined (rts_game.js, rts_game.html, rts_app.css, rts_tokens.css, modules/desk_*.js, rts_atlas.js). Audited payload stores (rts_data/rts_metrics/rts_histories/rts_ohlc/rts_events) are the only legacy-named files permitted, consumed through adapters as data.",
            "New tests exist RED-first then green: test_v2_structure.cjs (no legacy import, one state owner, no token leaks), test_desk_presentation_state.cjs (migration changes no decision; selection survives filter; display filter changes no denominator), test_v2_payload_parity.cjs (adapter preserves payload/null/provenance semantics).",
        ],
    },
    {
        "id": "EOD_THEME_HERO",
        "title": "Desk v2: one complete EOD session - Themes heat hero -> constituent -> candidate workspace -> W/A/S",
        "phase": "POST-CORE", "priority": 67, "status": "TODO",
        "deps": ["EOD_SHELL_SOURCE_STRIP", "HEAT_FLAT_HERO", "CANDIDATE_WORKSPACE"],
        "sources": [SPEC, BRIEF],
        "acceptance": [
            "Shell (SPEC 5 shell): workspace tabs Desk/Research/Practice/Journal, source strip, mode/motion/search/selected count; 16px+ body; no chart beneath sticky chrome; keyboard route/focus return.",
            "EOD hero Themes heatmap: flat readable tiles default (industry -> sub-industry, alphabetical/stable), lens control (Strength/Change/Breadth/Participation/Tightness/Catalysts/Coverage), one selected metric controls colour, versioned fixed colourScale metadata, coverage eligible/total, neutral unavailable tiles when metadata missing (SPEC theme heatmap element).",
            "Drill theme -> constituent -> candidate workspace is the visible path; selecting a constituent opens (never auto-selects) the candidate workspace; no forced name (brief slice 4).",
            "Candidate workspace: central price chart (60-70%% decision width; candles/MAs/one provenance-labelled AVWAP/base bounds/RMV tags display-only; pointer+keyboard scrub with O/H/L/C/V/source readout), three-part evidence rail (for/against/unknown, equal sections), Context Coach, inspector, W/A/S footer with SKIP reason required and ACT never claiming an order/fill.",
            "Source disclosure: keep rts_data.js source_disclosure/universe.basis verbatim in discovery/context; cohort not PIT; no smart-money claim. Capture desktop + narrow layouts. New tests: test_v2_e2e.cjs (hero heat -> constituent -> candidate -> decision without legacy UI).",
        ],
    },
    {
        "id": "SELECTION_FABRIC",
        "title": "Desk v2: shared selection fabric (symbol/theme/compare) with hidden-selection disclosure",
        "phase": "POST-CORE", "priority": 66, "status": "TODO", "deps": ["EOD_THEME_HERO"],
        "sources": [SPEC, BRIEF],
        "acceptance": [
            "Selection wired across chart, candidate queue, heat tiles, quadrant and inspector (SPEC 4.2): click/tap selects; Enter/Space activates; Escape closes transient inspector/coach and returns focus; arrow roving focus; Home/End; C toggles compare on eligible visible entity; / focuses search; shortcuts ignored in inputs/dialogs.",
            "Touch: 44x44px targets and a visible Inspect affordance on every tile/point/card; long press never the only path. Hover previews with named tooltip; selection persists independently; selected = 2px outline + label + aria-selected; hover = 1px only; colour never the sole carrier.",
            "Hidden selection: a selection hidden by lens/filter renders a persistent 'Selected: SYMBOL - hidden by [lens/filter]' chip with show selected / clear selection; never silently cleared (SPEC 3).",
            "Pixel interaction budget honoured (selection 120ms, tooltip 120ms, panel 180ms, camera 240ms max); reduced-motion removes movement but keeps outline/labels/state announcement.",
            "Overlay fabric + P1 pin/compare tray (owner directive 2026-09-21; law in design/DESIGN_OVERLAYS_20260921.md): the pin/compare surface opens and closes inside the same screen as a pop-up - never a fixed section, never a route change; one overlay at a time; visible Close + Escape + backdrop click; focus trap and focus return to the invoker; aria-modal + labelled; reduced-motion parity; never auto-opens; state (pin set, compare set, filters, records) survives open/close. Tray holds the pinned name plus up to two compare entities with synchronized cursor and named scales (SPEC 4.2 / chart element). Conversions queued in the note: P2 decisions drawer, P3 queue picker, P4 why-this-group evidence, P5 W/A/S forms onto the same primitive (behaviour frozen).",
            "Overlay primitive built early as a standalone slice (views/overlay.js, styles/overlay.css, tests/test_overlay.cjs - new files); boot wiring rides this node.",
        ],
    },
    {
        "id": "QUADRANT_SEMANTICS",
        "title": "Desk v2: raw tightness/activity quadrant (x reversed raw RMV, y continuous rvol20, unplaced list)",
        "phase": "POST-CORE", "priority": 65, "status": "TODO", "deps": ["SELECTION_FABRIC"],
        "sources": [SPEC, BRIEF],
        "acceptance": [
            "Raw continuous scatter: x = raw RMV/tightness from its declared source/version REVERSED so higher contraction is right; y = rvol20 continuous; axis labels state definition/unit/domain/direction/source/session; actual available domain, no invented cutoff/percentile/normalisation/zero imputation (SPEC quadrant element).",
            "Point with one missing coordinate omitted from plot and listed in 'Unplaced (N)' with metric-specific reasons; both missing stays there. No semantic four-quadrant action gates; research guide dashed lines only when not ledger-bound.",
            "Trails off by default; enable only when PIT history exists for every plotted observation, session control explicit, future dates excluded; otherwise unavailable (no trail).",
            "Shared selection with chart/theme; keyboard lasso checklist (focus point -> Space mark; arrows; Space toggle; Enter opens list; Escape clears). New test test_quadrant_semantics.cjs (x raw/reversed/labelled, missing not plotted, no cutoff gate, no future trail).",
        ],
    },
    {
        "id": "THEME_HEAT_SEMANTICS",
        "title": "Desk v2: theme heat semantics - descriptive reducers, fixed scale, proposed detectors (display-only)",
        "phase": "POST-CORE", "priority": 65, "status": "TODO",
        "deps": ["SELECTION_FABRIC", "ANALYTICS_REDUCERS"],
        "sources": [SPEC, BRIEF],
        "acceptance": [
            "Declared descriptive reducers implemented where exact inputs exist (median_rs63_pp, delta5_median_rs63_pp, breadth_above20, delta5_breadth, median_rvol20, rmv_distribution, event_count, observed_value_concentration) with formula/window/version/source, eligible/total/coverage, cohort basis, unit, provenance per card; absent inputs render unavailable (SPEC 5 heat + section 6 schema).",
            "One colour = one selected metric; colourScale metadata {metricKey,metricVersion,domain,transform,paletteVersion,cohortBasis,validFrom,validTo} fixed across time/drill/flat/pixel/iso/list within its version; min===max renders neutral single-value; missing metadata renders neutral tiles + 'scale unavailable: metadata missing'; coverage null when denominator unknown, never 0.",
            "HOT v0 / EMERGING v0 shipped only as PROPOSED/UNCALIBRATED display detectors with components and near misses; no label when coverage floor absent (INSUFFICIENT_DATA / MIXED honest states); never rank/filter/size/action.",
            "Pixel/isometric/list lenses produce identical metric values (parity); new test test_theme_heat_semantics.cjs (one metric drives colour; no silent rescale; coverage present; flat==lens values; selection syncs).",
        ],
    },
    {
        "id": "PRACTICE_PIT",
        "title": "Desk v2: Practice apprenticeship on a declared PIT bundle + Career process exercises (no lockouts)",
        "phase": "POST-CORE", "priority": 62, "status": "TODO", "deps": ["PRACTICE_VIEW"],
        "sources": [SPEC, BRIEF],
        "acceptance": [
            "One blind PIT candidate per session: source/date visibility indicator, chart/evidence rail, W/A/S decision, then evidence-labelled reveal and process rubric; no future bars or post-session membership reachable before reveal; reveal never edits the decision (SPEC practice element).",
            "Practice availability declared by bundle state, never faked; no daily requirement; no P&L/speed/streak score; career stages (Analyst/Trader/Desk Lead/PM/Founder) are process exercises that never lock Desk/research tools.",
            "New test test_practice_pit.cjs (future data unreachable before reveal; reveal does not mutate decision; no stage lockout).",
        ],
    },
    {
        "id": "HUMAN_USABILITY",
        "title": "Desk v2: human usability protocol (V00E matched-session) - artifact/human status recorded separately",
        "phase": "POST-CORE", "priority": 60, "status": "TODO", "deps": ["PRACTICE_PIT"],
        "sources": [SPEC, BRIEF],
        "acceptance": [
            "Run the V00E matched-session protocol against the completed Desk v2 artifact; record task time and decision error separately; directional conclusions only.",
            "Results remain UNVERIFIED until conducted; artifact ships labelled human-usability unverified; artifact-complete and human-verified status recorded separately (R5/R11).",
        ],
    },
]


NODES_V2_FINE = [
    {
        "id": "V2_INTERFACES",
        "title": "Freeze Desk v2 interfaces: store API, view-model shape, file-ownership map",
        "phase": "POST-CORE", "priority": 69, "status": "TODO", "deps": ["PRESENTATION_ADAPTER"],
        "sources": [SPEC, BRIEF],
        "acceptance": [
            "design/desk_v2/INTERFACES.md: the exact store API (function signatures + event names from SPEC 4.1/4.2), the metric view-model field list (SPEC section 6), and the renderer boundary rules.",
            "design/DESK_V2_EXECUTION_MAP.md: the node->file writer map (one writer per file) + the safe parallel pairs (HEAT_FLAT_HERO || CANDIDATE_WORKSPACE; ANALYTICS_REDUCERS || QUADRANT_SEMANTICS; MONITOR_VIEW || REVIEW_JOURNAL_LIBRARY) + the css rules-block ownership blocks.",
        ],
    },
    {
        "id": "EOD_SHELL_SOURCE_STRIP",
        "title": "Desk v2: shell + source strip + one-line regime context + next-action prompt",
        "phase": "POST-CORE", "priority": 68, "status": "TODO", "deps": ["V2_INTERFACES"],
        "sources": [SPEC, BRIEF],
        "acceptance": [
            "Shell per SPEC 5 shell: workspace tabs Desk/Research/Practice/Journal (roving tablist keys), source strip (mode, as-of, cohort basis, metric version, provenance, availability), right side mode/motion/search/selected-count; 56-64px desktop row; wraps above content on narrow.",
            "Primary EOD action recognizable within three seconds; no chart beneath sticky chrome; body text 16px+; keyboard route/focus return works. No blank ACK wall.",
            "css shell/tabs/source-strip rules live in their named desk_v2.css block only.",
        ],
    },
    {
        "id": "HEAT_FLAT_HERO",
        "title": "Desk v2: flat heat hero (tiles, lenses, fixed colourScale metadata, coverage)",
        "phase": "POST-CORE", "priority": 67, "status": "TODO", "deps": ["V2_INTERFACES"],
        "sources": [SPEC, BRIEF],
        "acceptance": [
            "Flat readable industry->sub-industry tiles (alphabetical/stable) with name, one selected lens value, availability/provenance, detector evidence and eligible/total/coverage; lens control Strength/Change/Breadth/Participation/Tightness/Catalysts/Coverage.",
            "One colour = one selected metric; colourScale metadata {metricKey,metricVersion,domain,transform,paletteVersion,cohortBasis,validFrom,validTo} fixed across time/drill/lens; min===max neutral single-value; missing metadata neutral + 'scale unavailable: metadata missing'; coverage null when denominator unknown, never 0.",
            "Click/tap selects; Enter drills; breadcrumb/back restores parent; search filters display only; Inspect always visible; 44px targets; selection state in outline+label+aria, never colour alone.",
        ],
    },
    {
        "id": "CANDIDATE_WORKSPACE",
        "title": "Desk v2: candidate workspace - chart, evidence rail, coach, W/A/S, inspector",
        "phase": "POST-CORE", "priority": 67, "status": "TODO", "deps": ["V2_INTERFACES"],
        "sources": [SPEC, BRIEF],
        "acceptance": [
            "Central price chart 60-70% decision width: candles/MAs/one provenance-labelled AVWAP/base bounds/RMV tags display-only, y ticks + volume scale + crosshair/readout; pointer AND keyboard scrub; values match source bar; the 7.31% vs 6.8% depth conflict renders both labels, never one silently.",
            "Evidence rail three equal sections for/against/unknown; absence stays absence; each item cites source/date/raw drill; six pillars map without hiding conflicts. Context Coach in-place (non-modal desktop, bottom sheet touch).",
            "Decision footer W/A/S: WATCH - keep observing, ACT hypothetical plan (DIRECT/CONDITIONAL, trigger, invalidation, reason; never order/fill), SKIP requires reason; keyboard W/A/S; append-only record; visually equal weights; no-action completion valid.",
            "tests/test_v2_e2e.cjs candidate-subset green; chart clear of shell at 1440/1024/420.",
        ],
    },
    {
        "id": "ANALYTICS_REDUCERS",
        "title": "Desk v2: descriptive analytics reducers (pure) per SPEC table + proposed detectors config",
        "phase": "POST-CORE", "priority": 65, "status": "TODO", "deps": ["SELECTION_FABRIC"],
        "sources": [SPEC, BRIEF],
        "acceptance": [
            "adapters/metrics_reducers.js implements EXACTLY the 8 declared reducers (median_rs63_pp, delta5_median_rs63_pp, breadth_above20, delta5_breadth, median_rvol20, rmv_distribution, event_count, observed_value_concentration) with matched-member rules and valid/total denominators; absent inputs -> unavailable with reason (SPEC 5 table).",
            "HOT v0 / EMERGING v0 shipped only as PROPOSED/UNCALIBRATED configs with components/near-misses; INSUFFICIENT_DATA / MIXED honest states; no label when coverage floor absent; never rank/filter/size.",
            "tests/test_metrics_reducers.cjs covers each reducer happy-path + missing-input path + matched-set path; RED-first.",
        ],
    },
    {
        "id": "MONITOR_VIEW",
        "title": "Desk v2: Live Monitor (observe predeclared plans only)",
        "phase": "POST-CORE", "priority": 62, "status": "TODO", "deps": ["SELECTION_FABRIC"],
        "sources": [SPEC, BRIEF],
        "acceptance": [
            "Reads adapted domain state only: plan status, trigger/invalidation conditions, approved source condition, last observed state, evidence timeline; no create-plan action; links back to the EOD decision.",
            "Source absence = UNAVAILABLE; no order/fill/chase/live-data implication; e2e monitor-subset green.",
        ],
    },
    {
        "id": "REVIEW_JOURNAL_LIBRARY",
        "title": "Desk v2: Weekend Review + Journal + Library (search-first, cited)",
        "phase": "POST-CORE", "priority": 60, "status": "TODO", "deps": ["SELECTION_FABRIC"],
        "sources": [SPEC, BRIEF],
        "acceptance": [
            "Weekend: decision timeline, frozen evidence, calibration/source cards, journal entries; review never mutates pre-reveal decision; decision/reveal linkage one-to-one.",
            "Library: search-first, cited, collapsible secondary reading - never a wall before a decision; e2e review/journal subset green.",
        ],
    },
    {
        "id": "PRACTICE_PIT_BUNDLE",
        "title": "Practice: declared PIT bundle from frozen stores + no-leak verifier",
        "phase": "POST-CORE", "priority": 63, "status": "TODO", "deps": [],
        "sources": [SPEC, BRIEF],
        "acceptance": [
            "tools/build_practice_pit_bundle.py -> design/data/practice_pit_bundle.json + manifest (deterministic; --check byte-identical); every visible field date-provable <= asof; no as-of-final-session field in non-final bundles.",
            "tools/verify_practice_pit_bundle.py: independent leak check (visible values <= asof; reveal only where outcome exists; deterministic recompute); exit non-zero on any leak.",
        ],
    },
    {
        "id": "PRACTICE_VIEW",
        "title": "Desk v2: Practice session (blind PIT -> W/A/S -> labelled reveal + process rubric)",
        "phase": "POST-CORE", "priority": 59, "status": "TODO", "deps": ["SELECTION_FABRIC", "PRACTICE_PIT_BUNDLE"],
        "sources": [SPEC, BRIEF],
        "acceptance": [
            "One blind PIT candidate per session; source/date visibility indicator; chart/evidence rail; W/A/S; reveal AFTER pre-reveal decision only, evidence-labelled, never edits the decision; no P&L/speed/streak; no daily requirement.",
            "Practice availability declared by bundle state (never faked); career stages never lock Desk/research; tests/test_practice_pit.cjs RED-first green.",
        ],
    },
]


def set_value(node: dict, key: str, value: object, report: list) -> None:
    if node.get(key) != value:
        node[key] = value
        report.append(f"{node['id']}: {key} set")


def main() -> int:
    graph = json.loads(GRAPH.read_text(encoding="utf-8"))
    nodes = {node["id"]: node for node in graph["nodes"]}
    report: list = []

    for source in (SPEC, BRIEF):
        if source not in graph["source_documents"]:
            graph["source_documents"].append(source)
            report.append(f"registered source {source}")

    for fresh in NODES + NODES_V2_FINE:
        existing = nodes.get(fresh["id"])
        if existing is None:
            graph["nodes"].append(fresh)
            nodes[fresh["id"]] = graph["nodes"][-1]
            report.append(f"{fresh['id']}: added (status {fresh['status']})")
        else:
            # idempotent: sync title/deps/acceptance/sources if they drifted. Priority is owned by
            # the V2_ORDER block below (single source; the literals above carry legacy numbers).
            for key in ("title", "deps", "acceptance", "sources"):
                set_value(existing, key, fresh[key], report)

    # Re-parent the coarse nodes onto the fine-grained execution nodes (idempotent).
    set_value(nodes["EOD_THEME_HERO"], "deps",
              ["EOD_SHELL_SOURCE_STRIP", "HEAT_FLAT_HERO", "CANDIDATE_WORKSPACE"], report)
    set_value(nodes["PRACTICE_PIT"], "deps", ["PRACTICE_VIEW"], report)
    # Heat semantics consume the pure reducers (single declaration - no duplicate node id).
    set_value(nodes["THEME_HEAT_SEMANTICS"], "deps",
              ["SELECTION_FABRIC", "ANALYTICS_REDUCERS"], report)

    # Queue order: the picker sorts ascending by (priority, id). Pin the v2 execution sequence
    # explicitly so the subtree runs in the intended order (ahead of the older V31 backlog at 70).
    V2_ORDER = ["PRESENTATION_ADAPTER", "V2_INTERFACES", "EOD_SHELL_SOURCE_STRIP", "HEAT_FLAT_HERO",
                "CANDIDATE_WORKSPACE", "EOD_THEME_HERO", "SELECTION_FABRIC", "ANALYTICS_REDUCERS",
                "QUADRANT_SEMANTICS", "THEME_HEAT_SEMANTICS", "MONITOR_VIEW", "REVIEW_JOURNAL_LIBRARY",
                "PRACTICE_PIT_BUNDLE", "PRACTICE_VIEW", "PRACTICE_PIT", "HUMAN_USABILITY"]
    for i, nid in enumerate(V2_ORDER):
        set_value(nodes[nid], "priority", 21 + i, report)

    GRAPH.write_text(json.dumps(graph, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"adapter {ATTR}: {len(NODES)} nodes ensured")
    for line in report:
        print(" ", line)
    print("next: py design/build_graph.py --sync, then --pick")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
