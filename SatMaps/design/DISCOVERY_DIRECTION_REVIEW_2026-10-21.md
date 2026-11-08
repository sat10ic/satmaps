# SatMaps discovery direction and revised blueprint assessment

Attribution-ID: attr-satmaps-discovery-direction-review-20261021-001

## Scope and evidence

Read the owner-supplied `C:/Users/satta/Downloads/SATMAPS_SYSTEM_SPEC_2026-10-18.md` and `C:/Users/satta/Downloads/satmaps_full_system_spec_audit_alpha_engine_blueprint (1).md`. This is a document assessment, not verification of the current checkout, providers, market conditions or backtest results.

The owner explicitly prioritizes an edge discovery machine for discretionary use, open to tweaks and possibilities. This direction is recorded in `SHARED_SELECTION_CONTRACT_2026-10-11.md`. It must survive future delegation.

## Assessment

Support the direction: setup-specific evaluation, preservation of alternative plans, experimental candidate visibility, continuous evidence scores and AI interpretation that can disagree with the current deterministic policy. A candidate can be interesting even when its current execution plan is not eligible. Requiring validation before any experimental visibility would obstruct discovery.

Recommended product behavior: show why a candidate is interesting, what current policy objects to, the alternative hypothesis, evidence still missing, and observable confirmation/invalidation. Evaluate predictions prospectively and compare policy variants on the same candidates. These are review recommendations, not implemented features.

The revised blueprint fixes several earlier conceptual issues, including explicit impulse-efficiency computation, separate intraday undercut flags, daily-bar AVWAP labeling and alternate-plan preservation. It now includes later research sections. Parts VII/VIII still refer to a 42-point checklist rather than actually enumerate one.

Several remaining problems affect discovery quality:

- The geometric pillar formula is a heuristic ranking, not expected net R or velocity: it contains no estimated outcome probabilities, execution costs or holding-time model.
- Ratios of summed conditional returns are capture ratios, not regression beta estimates. Neither establishes institutional participation.
- A blanket 35% free-float assumption cannot establish measured float rotation; turnover can include repeated trading of the same shares. Daily OHLCV does not uniquely specify intrabar volume at each price.
- A nearby swing high is evidence to investigate, not proof that price cannot cross it. A universal hard room veto conflicts with the later proposal to evaluate supply density.
- The proposed Python and gate matrix remain inconsistent. For example, the VCP branch omits the advertised TT and VCP dry-volume checks; IPO age has a lower check but lacks the advertised upper bound; `room=None` cannot distinguish missing data from verified absence of overhead levels.
- In the pullback branch, missing DCR appends an unknown reason but can subsequently reach an f-string formatting `dcr_now` with `.2f`, which fails for None.
- Part V still uses hard conjunctive quality gates, while Part X proposes substitutable evidence pillars. These are different policy designs and need explicit versions rather than being called one fully aligned implementation.

Prioritize experiments that reuse existing evidence: family-specific alternative plans; compression alternatives using RMV/tight closes/volume; EP flag and anchored-price context; theme co-compression and cross-industry peers; AI catalyst and chart assessments. More data-dependent supply-density and float hypotheses can follow when their inputs support the claimed measurement.

## Verification and limitations

Checked the assessment against the supplied prose and Python excerpts. No pasted code was installed or executed. No current regime assertion, regulatory schedule, empirical trading advantage, backtest statistic or institutional identity was independently established. No product code, thresholds, sizing, stops, data or UI changed.
