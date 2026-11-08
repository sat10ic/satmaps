# Build graph reconciliation — 2026-11-04

Attribution-ID: attr-satmaps-parent-graph-reconciliation-20261104-001

## Scope and completion checks

The canonical queue remains `design/build_graph_v2.json`, rendered into `design/BUILD_GRAPH_V2.md`. Reconciliation updates evidence and tracking only; it does not implement audit repairs or promote experiments. Earlier handover restart instructions must be read alongside this checkpoint and the Nov3 audit.

1. Match statuses to reports: partial work stays open; only the completed scoped audit receives DONE.
2. Track each accepted audit finding once: seven repair nodes, one subsequent recheck gate, and a dependency from RB_FINAL_AUDIT to that gate.
3. Restore executable graph consistency: BLOCKED is valid, cannot run and cannot satisfy a dependency. Validate references, cycles, generated board parity, adapter idempotence and picker behavior.
4. Record exact scope and limits in the append-only project logs.

## Reconciled state

- `PE_TEACHER_COVERAGE`: TODO → IN_PROGRESS. UM-061 has a partial single-inside-bar branch, not full manual implementation; remaining branches and parent acceptance stay open.
- `PE_UI`: retains IN_PROGRESS. Native-style pass and keyboard brush restoration are accepted; stale claims that keyboard brushing and the EP/IPO exports are absent were removed. LAB links, accessible disclosures and complete interlink acceptance remain open.
- `EP_HORIZON_LADDER` / `IPO_OUTCOME_STUDY`: retain IN_PROGRESS. Actual exports, shared study cards and independent raw-bar arithmetic are recorded; cohort/provenance and end-to-end acceptance limits remain explicit.
- `PE_WRAPPERS_ASOF`: retains IN_PROGRESS. Versioned atomic capture, CLI and nightly wiring exist; executor checks are not independent acceptance or a full nightly. All-wrapper real-bar parity is not claimed.
- `PE_TESTKIT` / `PE_SPRINTS`: remain BLOCKED. Missing S4 provenance/full S5 scope is not cured by retrospective identities or forward snapshots. Forward paper remains dependency-gated.
- `PE_VLM`: retains TODO. Dependency-ready is distinct from an available owner-logged-in path and billing/login prerequisites; reconciliation authorizes no paid call.

## Impeccable work tracking

`IMPECCABLE_AUDIT_20261103` is DONE because the scoped audit was delivered, not because its 11/20 result passes product acceptance.

| Node | Status | Acceptance focus |
|---|---|---|
| UI_MOBILE_NAV | TODO | Readable, reachable twelve-route masthead at390px; native identity preserved |
| UI_MOBILE_MARKET_HERO | TODO | Reflow hero without overflow-hidden clipping |
| UI_IPO_CONTRAST | TODO | Runtime text/background contrast >=4.5:1 in both themes |
| UI_GROUP_KEYBOARD | TODO | First reproduce source finding; keyboard sorting/opening and focus return |
| UI_OHLC_KEYBOARD | TODO | Verify or provide equivalent accessible per-day OHLC data |
| UI_PE_DISCLOSURES | TODO | Keyboard/touch disclosures and teacher-to-LAB evidence links |
| UI_STARTUP_PROFILE | TODO | Measure startup; evidence-based splitting decision, not assumed slowness |
| IMPECCABLE_RECHECK | TODO | Delta audit, parent full-screen screenshots and integrated interaction checks |

P1 repair priorities put `UI_MOBILE_NAV` first in the actionable queue. RB_FINAL_AUDIT cannot close before IMPECCABLE_RECHECK. Recheck depends on all seven repairs and the still-open PE UI/EP/IPO integration nodes, without introducing cycles.

## Verification and final totals

Before this change, `design/build_graph.py --pick` refused PE_TESTKIT and PE_SPRINTS as invalid BLOCKED statuses. A focused regression reproduced that failure. The allowed status set and declared JSON enum now agree; the regression verifies that BLOCKED is valid but neither runnable nor dependency-satisfying.

The first full graph test run exposed canonical formatting drift: the existing adapter always serializes JSON, including when it reports no semantic change. Its normal serialization was retained, the board regenerated, and the subsequent full run passed all19 tests including byte-idempotence. No adapter logic was changed.

Final inventory: **124 nodes =79 DONE +7 IN_PROGRESS +24 TODO +2 BLOCKED +7 PARKED +5 SUPERSEDED**. This adds one completed audit, seven repairs and one recheck, and moves one pre-existing TODO to IN_PROGRESS. No pre-existing DONE node was newly certified by this reconciliation.

## Limits

No product UI or trading behavior changed. No full frontend/backend/nightly suite or new screenshot audit was needed for this metadata/tooling slice. Prior audit limits remain: physical-device touch,200% text zoom, full legacy-route coverage and production performance timings are not certified; group-table runtime reproduction remains open. Other workstreams' statuses were preserved rather than re-audited. No commit or push was made.
