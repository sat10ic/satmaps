# Institutional desk direction and graph audit

Attribution-ID: attr-satmaps-v00e-contract-correction-20260919-082

## Decision

SatMaps is a professional institutional trading-desk / hedge-fund simulator with
minimal fictionalization. It supports EOD Desk (Tonight), Live Monitor (Live
Watch), Weekend Research / Investment Committee (Weekend Review), Risk Review,
and Replay / AAR. It records hypothetical plans and historical practice; it does
not manage a personal account, send orders, or claim fills without evidence.

`WATCH` / `ACT` / `SKIP` on `W` / `A` / `S` are sole public commands. `ACT` has
`planType: DIRECT | CONDITIONAL`; Stance is contextual. The historical workflow
is `BRIEF → DECIDE → REVEAL → REVIEW`; attention is
`reviewState: UNREVIEWED | REVIEWED`, independent of evidence `dataState`.

## Rebuilt graph

`V00E → V00F → V00A → V00B + V00C → V00D + V04 → V05 → V06 → V07 →
V08–V11 → V12–V18 → V25 → V20 → V26 → V19 → V23 → V22`, with V24 and
V27 post-core. V25 is the declared-plan Live Monitor: offline fixture or explicit
`UNAVAILABLE`; named live source activation remains nonblocking and `PARKED` in
V95. V24 is off-by-default, post-core career curriculum. V01-V03 remain `DONE`
as preserved safety work but are removed from historical-core feature dependencies.

## Full node audit

| Nodes | Decision |
|---|---|
| V00E | Canonical desk, W/A/S, honest-state, source-license, and playtest gate; dependency-free and still `TODO`. |
| V00F | New desk-experience gate: risk-matched whitebox loop, style/screen/component/asset contracts, and three-second EOD primary-action check. |
| V00A-V00C | Professional baseline, routes/state, and component grammar; V00A depends on V00E and V00F. |
| V00D | Immutable data and source contract owner; absent/unapproved Live Monitor feed is `UNAVAILABLE`. |
| V01-V03 | Preserved `DONE` safety controls only; no personal-account surface in historical core. |
| V04-V07 | Offline shell, point-in-time historical corpus, hypothetical outcome model, and append-only experiment approval. |
| V08-V11 | Six-pillar calibration; raw/experimental/unavailable evidence stays usable and visible before approval. |
| V12 | EOD Desk works without V11 and exposes raw, experimental, or unavailable evidence. |
| V13 | Candidate evidence table; no personal sizing, cash, or executable instruction claim. |
| V14 | Secondary theme/regime context and accessible Quadrant; no map-first dependence. |
| V15 | Simulated plan dossier, journal, contextual stance, and AAR; stop distance, normalized risk, and gap exposure remain separate. |
| V16-V18 | Blind deterministic replay, provenance events, and accessible evidence histories. |
| V25 | New core declared-plan monitor, no orders/fills, V95 remains source-activation parking. |
| V20 | Final T0/T1/T2 disclosure composition includes V25. |
| V26 | Final honest-state matrix includes V25 and every working surface. |
| V19 | Final accessibility, usability, and performance gate follows V20/V25/V26. |
| V21 | Earnings observation stays evidence-only and source-bound. |
| V23-V22 | Release/cutover migrate decisions, plans, journals, manifests, and replay only. |
| V24 | `PARKED` process-only career curriculum; never locks analytical capability or changes risk. |
| V27 | Post-core 35-scenario expansion after V23 and V26. |
| V90-V96 | Nonblocking owner/dependency parking; V95/V96 cannot create core defaults or unapproved live behavior. |

## Source boundary and career curriculum

The source bible is the feature matrix, graph, and historical-session corpus.
`game-design-skills-bundle` is PolyForm Noncommercial: its core-loop, pillars,
persona, flow/fairness/failure-loop, fast/slow cognition, FTUE, goal-density, and
peak-end concepts are audit lenses only; no code, assets, or text are copied.
MIT `novel-to-game` informs Source analysis → Concept → World/system design →
risk-matched whitebox loop → Art direction → Production → QA. MIT
`game-ui-design-workflow` informs the screen/component/asset contracts and
baseline-before-multiplication rule.

V24 chapters are deterministic historical scenarios: Junior Analyst (six-pillar
evidence), Trader (plan/trigger/invalidation/Live Watch), Desk Lead
(prioritization/theme exposure/Risk Review), Portfolio Manager
(regime/review/experiments), Fund Founder (operating model/compliance/research).
Progress uses process accuracy, evidence handling, task time, and traceability,
never P&L.

## Unresolved

- Human orientation, task-time, and decision-error results are not measured.
- No approved live source exists; V25 is fixture and `UNAVAILABLE` first.
- Composite approval, historical coverage, and actual-fill availability remain
  unverified. V00E and V00F remain `TODO`.
