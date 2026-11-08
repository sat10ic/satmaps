# V00E contract and institutional graph rebuild

Attribution-ID: attr-satmaps-v00e-contract-correction-20260919-082

## Delivered

The canonical V2 graph now treats SatMaps as a professional desk simulator with
EOD Desk, declared-plan Live Monitor, Weekend Research / Investment Committee,
Risk Review, and Replay / AAR. V00E is dependency-free; V00F now gates the
professional desk baseline and risk-matched whitebox loop; V00A depends on both.

The public command contract is `WATCH` / `ACT` / `SKIP` with `planType: DIRECT |
CONDITIONAL`, contextual Stance, `workflowPhase: BRIEF | DECIDE | REVEAL | REVIEW`,
and `reviewState: UNREVIEWED | REVIEWED`. The graph preserves separate evidence,
execution, data, lifecycle, and review dimensions; decision records are
append-only; composites are unavailable until exact experiment approval; supply
and heat have no core cap or default.

V25 is the core Live Monitor node. It consumes predeclared EOD plans only and
has offline fixtures plus explicit unavailable states; it has no order or fill
path. V95 remains the parked named-live-source activation. V20, V26, V19, and
V23 include V25. V12 begins before V11 and supports raw, experimental, or
unavailable evidence. V01-V03 remain completed safety work but no longer block
historical-core candidate, plan, or release nodes.

V24 remains parked, post-core, and off by default. Its deterministic career
curriculum measures process accuracy, evidence handling, task time, and
traceability only.

## Evidence

- `py design/apply_game_mechanics_graph.py` rerun: `no change (already applied)`.
- `py design/build_graph.py --sync` regenerated `BUILD_GRAPH_V2.md`.
- `py -m unittest discover -s design -p "test_build_graph.py"`: 18 tests, `OK`.
- `py design/build_graph.py --pick`: `PICK V00E`.
- Adapter tests enforce V00E→V00F→V00A, V25 composition, raw-first V12,
  exclusion of V01-V03 from historical-core dependencies, unique requirement-map
  IDs, accepted-state terms, rejected-presentation vocabulary, and adapter
  idempotence.

## Limits

V00E and V00F remain `TODO`: this wave freezes and verifies the graph and design
contracts only. The three-second orientation, human task time, decision-error
outcomes, approved live source, calibrated composites, source coverage, and
actual-fill availability are not yet implementation evidence.
