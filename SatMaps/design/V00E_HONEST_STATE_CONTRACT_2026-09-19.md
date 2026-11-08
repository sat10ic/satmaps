# V00E professional desk and honest-state contract

Attribution-ID: attr-satmaps-v00e-contract-correction-20260919-082

## Purpose

V00E freezes the professional working contract before V00A regates. SatMaps is
an institutional trading-desk / hedge-fund simulator for a working professional:
it teaches and reviews a disciplined process, and does not manage a personal
account, place orders, or claim personal fills. The current visual shell may be
replaced. Data, offline operation, accessibility, behavioural safety, provenance,
and honest-state contracts remain binding.

The three product modes are:

| Mode | Primary job | Boundary |
|---|---|---|
| EOD Desk (Tonight) | inspect candidates and record tomorrow's plan | historical or EOD evidence only |
| Live Monitor (Live Watch) | monitor a predeclared EOD plan for trigger, no-chase gap-through, invalidation, safety, and data state | never sends orders; an unapproved source is `UNAVAILABLE` |
| Weekend Research / Investment Committee (Weekend Review) | inspect evidence, decisions, calibration and process | no retrospective rewrite of a decision |

Risk Review and Replay / AAR are analytical working surfaces across these modes.
Every screen has one dominant task. A map can provide secondary context, but a
dense map-first interface is rejected.

## Canonical state and command vocabulary

| Contract | Values |
|---|---|
| Public commands | `WATCH` (`W`), `ACT` (`A`), `SKIP` (`S`) |
| `workflowPhase` | `BRIEF`, `DECIDE`, `REVEAL`, `REVIEW` |
| `cardLifecycle` | `HAND`, `RESERVE`, `LOCKED`, `RESOLVED`, `CRUMBLED` |
| `visibility` | `CONCEALED`, `REVEALED` |
| `executionEvidence` | `UNAVAILABLE`, `MODELED`, `ACTUAL` |
| `executionState` | `PLANNED`, `NOT_TRIGGERED`, `NO_FILL`, `FILL_UNKNOWN`, `LOCKED_MARKET`, `RESOLVED` |
| `dataState` | `AVAILABLE`, `MISSING`, `STALE`, `WRONG_SESSION`, `DUPLICATE_SESSION`, `BUILD_DEGRADED` |
| `reviewState` | `UNREVIEWED`, `REVIEWED` |

`ACT` locks a hypothetical plan with `planType: DIRECT | CONDITIONAL`. Stance is a
contextual record. Legacy records migrate to the canonical fields without becoming
competing visible commands.
`SKIP` requires a reason.

`reviewState` records attention only. It must not encode missing, stale, wrong or
duplicate evidence. Those conditions remain `dataState` and need their own
evidence-quality treatment.

## Decision and reveal contract

A decision record is append-only and includes `session`, `symbol`, `command`,
`reason`, `planVersion`, `timestamp`, `sourceMode`, and later `revealState`; an
`ACT` record also contains `planType`. A reveal can attach evidence but cannot
rewrite the decision made before reveal.

Supply and heat use `{availability, reason, cap}`. Core uses
`availability: UNAVAILABLE` and omits `cap`. A normalized-R training decision
is hypothetical: it makes no personal-risk, holding, broker-order, or actual-fill
claim.

Daily OHLC can support `MODELED` or ambiguous outcomes. It cannot be presented
as `ACTUAL` fill evidence by itself. Live Monitor only reads approved, versioned,
attributable sources. No approved source means an explicit `UNAVAILABLE` state,
never an invented signal.

The six-pillar feature inventory is disclosed at `T0` (decision summary), `T1`
(reason and counterevidence), and `T2` (raw evidence, provenance, and state).
Composites remain `UNAVAILABLE` until their exact experiment version is
`APPROVED`; raw evidence remains available while calibration is absent.

## Honest-state rendering

EOD Desk, Live Monitor, Weekend Research / Investment Committee, Risk Review,
and Replay / AAR show the same underlying state with a non-color indicator and
accessible text.
Gap-through, same-bar trigger/stop ambiguity, locked market, no fill, fill
unknown, missing history, stale source, wrong session, duplicate session,
build degradation, and unavailable risk remain distinct states. None become a
pass/fail verdict or an actual fill by implication.

Reduced motion preserves every analytical state and interaction. There are no
urgency effects, moving targets, randomized rewards, casino effects, P&L dopamine,
analytical lockouts, or fictional trading terminology. The rejected generated concept was too dense to comprehend; the
baseline EOD screen must make `WATCH` / `ACT` / `SKIP` recognizable in three
seconds before further surfaces multiply.

## Research, design, and validation method

The source bible is `FEATURE_MATRIX_2026-09-19.md`, the V2 build graph, and the
historical-session corpus. Concepts from
[`game-design-skills-bundle`](https://github.com/Stanestane/game-design-skills-bundle)
are audit lenses only because its license is PolyForm Noncommercial: core loop,
design pillars, player persona, flow/fairness/failure-loop audits, fast/slow
cognition, FTUE, goal density, and peak-end. No code, assets, or text are copied.

The MIT repositories [`novel-to-game`](https://github.com/zenstory-ai/novel-to-game)
and [`game-ui-design-workflow`](https://github.com/guiguiyan930-source/game-ui-design-workflow)
inform a documented workflow: Source analysis, Concept, World/system design,
risk-matched whitebox loop, Art direction, Production, and QA. They also require
style, screen, component, and asset contracts; validate one baseline screen before
multiplying screens; and make the main action recognizable within three seconds.

V00F is the dependency immediately after V00E: it freezes this professional-desk
experience baseline, the risk-matched whitebox loop, and style/screen/component/
asset contracts before V00A begins.

## Matched-session playtest protocol

Pair historical sessions by regime and candidate count. Use a counterbalanced
mechanic order across paired sessions. Measure task time and decision error separately.
Record results as directional conclusions only; this protocol does not claim
causal proof or user improvement until human validation exists.

## Post-core career overlay

V24 is PARKED and off by default. Its deterministic historical-scenario chapters
map Junior Analyst to evidence classification and the six pillars; Trader to plan,
trigger, invalidation, and Live Watch; Desk Lead to prioritization, theme exposure,
and Risk Review; Portfolio Manager to regime allocation, review, and experiments;
and Fund Founder to operating model, compliance, and research pipeline. Progress
is based on process accuracy, evidence handling, task time, and traceability,
never P&L. The overlay cannot gate an analytical tool, change risk, or pressure a
user to trade.

## V00E completion boundary

This document and focused graph tests freeze the contract only. V00E remains
`TODO` until the specified acceptance evidence is completed; it is not marked
`DONE` by this checkpoint.
