# SatMaps aesthetic handoff — match the approved previews

Attribution-ID: attr-satmaps-root-aesthetic-handoff-20261002-001

## Assignment

You are the aesthetic implementation agent. Make SatMaps **look like the approved previews**, not merely contain equivalent features. The owner specifically rejects the cluttered stock chart and differing heatmap. Match layout, spacing, typography, visual hierarchy, chart anatomy, information density and effects. Do not substitute a personal redesign or declare a denser product a 'superset'.

Project: `C:/Users/satta/Downloads/koreanguy/SatMaps`. PC/laptop only. Root and the existing Luna executor continue data/feature work first. You may prepare an isolated aesthetic patch in parallel; integrate it only after its feature baseline is agreed and under the single-writer/build rule. The product is not finished, and prior DONE visual nodes do not certify current-reference parity.

## Before starting

1. Read parent `AGENTS.md`, `STANDING_INSTRUCTIONS.md`, applicable skills and project `TASKS.md` latest entries.
2. Read `design/PLATFORM_SCOPE_PC_ONLY_2026-10-01.md`, consolidated spec §§6 and14–19, DEC-056–061 and `design/IMPLEMENTATION_GUIDE_VISUAL_V1_2026-09-30.md`. Latest owner corrections override older Words/Numbers and mobile requirements.
3. Read `design/HANDOFF_CONTINUE_V1_2026-10-02.md` for feature status and active writer ownership. Verify current agent/process/source state; this is not a permanent snapshot.
4. Inspect the actual references below. Read source to understand real renderers and data contracts; use codebase-memory/CodeGraph first. Do not copy another agent's visual description instead of looking.

## Authoritative visual references

All paths are relative to SatMaps:

| Reference | Required use |
|---|---|
| `design/previews/newsprint_screens.html` + `newsprint_screens.css` | Whole-screen composition and hierarchy |
| `design/previews/newsprint_lab.html` + `newsprint_lab.css` | Lab18a–18g: overview, result, comparisons, heatmap, gallery, ledger |
| `design/previews/newsprint_effects.html` + effects stills | Approved movement/effects, subject to the existing renderer and reduced-motion/hidden-state contracts |
| `design/previews/newsprint.css` + `newsprint_styleguide.html` | Tokens, component states, type, borders, weights and chart language |
| `design/previews/screens/03_stock_drawer.png`, `16_Drawer_night.png` | Clean candle chart, level bands/right label gutter and risk/reward bar |
| `design/previews/screens/18a_Lab_overview.png`, `18e_Lab_edge_heatmap.png`, remaining18a–18g images | Precise Lab/heatmap layout and state hierarchy |
| `design/previews/newsprint_screens_extra.html` and associated images | Improved charts and drawers when the guide identifies them as newer targets |

Use the latest approved chart reference where it supersedes an older artboard. Document conflicts, choose the governing spec/owner correction, and obtain an explicit recorded exception if the visual target cannot be preserved. The guide identifies E01 as broken: preserve/re-skin the **real Flow renderer**, not that defective preview. Effects must not alter displayed data or animate numerical values; numbers snap.

## Exclusive ownership boundary

- Do **not** edit the shared feature checkout while Luna owns it. Work read-only initially, then in an explicitly agreed isolated checkout/branch or produce a patch. Do not assume a second folder is isolated if output/data paths point into shared state.
- Record baseline commit if available, source hashes, artifact hash/session and files owned by each lane. Never reset/overwrite user changes. Existing work may be uncommitted; don't invent a clean baseline.
- No competing product build, root artifact generation, shared data/ledger mutation, port8181/4173 use or autonomous stable-release promotion. An isolated checkout does not authorize parallel stateful builders.
- Feature-owning JS/templates may need presentational edits. Coordinate these files before editing; provide minimal patches against agreed DOM/data contracts. Do not merge or rewrite Luna's in-progress changes.
- Deliver source/CSS/template patch plus discrepancy receipt to the orchestrator. Root/Luna integrate after feature interfaces settle, using one build owner. No new full application, second dashboard, renderer replacement or duplicate Lab implementation.

## Protected behavior and data

Never change analytics, ranking, normalization, planFor/computeLevels, entry/stop/target, position size, risk, capital, gates, source freshness or research outcomes. `ui/js/levels.js` is read-only for this assignment. Preserve Cards hierarchy, Flow, TWO Moves/Plans tabs and all FIVE Moves entries, core data-el identities and stock/theme/member navigation.

Preview numbers, candles, confidence intervals, verdicts and cohort sizes may be illustrative or historical. Recreate their **presentation**, not their facts. Bind real admissible fields. Keep unavailable, no-target, insufficient-history, stale, withheld and untested states honest and visible. Do not invent bands, targets, cells or results to fill empty space. Historical Lab outputs remain provisional under the engine gate; green/color/shape does not imply validated edge.

Use STE-based plain language across visible and accessible text without rounding away numerical meaning or claiming formal ASD-STE100 certification. Retire the ambiguous Words/Numbers split per §14; one default interface, optional explanations/details. Preserve essential risk/provenance information when reducing clutter. No mobile/tablet-only work or checks; retain shared desktop accessibility and ordinary laptop resizing.

## Ordered aesthetic work with pass/fail checks

1. **Baseline and discrepancy map.** Pin the actual current feature artifact and capture matching reference/product states at identical desktop/laptop viewports. Review the full screen set, not one drawer. PASS: each discrepancy names its reference, actual capture, source consumer, pending owner and severity; missing functionality is routed to feature ownership rather than fabricated in CSS.
2. **Stock drawer/chart first.** Match the owner's clean COFORGE example: generous uncluttered candle field; correct candle weight; separate restrained trigger/stop/target shaded bands; dedicated right-side labels outside candles; black header/clear hierarchy; prominent red/green risk-reward bar and last-close marker. Remove redundant default annotations/chrome through supported controls, not deletion of underlying facts. PASS: visual pair matches composition; labels do not collide; current raw levels/risk/reward/null states independently match protected source; chart axes/time window remain understandable. Do not require today's COFORGE to qualify or reuse its old prices.
3. **Heatmap and Lab.** Match grouping, header rows, cell aspect/spacing, outline weight, selected state, hatch/unknown states, legend and detail pane. Overview uses the reference's compact promotion/grouped-queue visual language rather than an unrelated long report. Follow all18a–18g surfaces. PASS: family/regime/style or other actual axes retain exact meaning; cells/counts/provenance agree; no missing values painted as zero/success; keyboard selection, tooltips and detail binding work.
4. **Whole-screen composition.** Match preview density/type/spacing and improved-chart anatomy across TODAY, cards, rail, Map, Flow, Breadth, Setups, Record, Matrix, drawers and feature extensions. Preserve every admitted feature contract. PASS: required reference/product discrepancy rows are fixed or explicitly owner-excepted; no essential clipping, overlay collisions, unreadable labels or hidden feature facts.
5. **Effects and states.** Reuse actual renderers and approved token/effect contracts; do not transplant broken effects or remote dependencies. PASS: pointer/keyboard hover/focus/selected/disabled, reduced motion and applicable pause behavior are checked; numerical values remain stable.
6. **Integration acceptance.** Orchestrator merges the reviewed patch into the settled feature baseline; sole builder creates one staging artifact. PASS: real cold desktop interactions and screenshot vision, clean console, local assets, core numerical/parity tests, before/fix/after records and current artifact/source hashes. Functional tests alone are not visual acceptance; attractive dummy-data shots are not product acceptance.

## Evidence / deliverables

Keep generated screenshots/receipts in `views/audit/`; candidates in `views/staging/`; no new root HTML/TXT pile. Preserve all original before-state evidence. Use a compact per-surface reference→actual→fix→after checklist; include unresolved differences and an explicit visual PASS/FAIL, never an optimistic summary covering uninspected screens.

Historical parity receipt `design/S14C_PARITY_TABLE_2026-09-29.md` predates newer targets. Do not cite its MATCHED/SUPERSEDES rows as proof of this task. Existing `views/audit/visual_v1_step5_root_20260930/drawer-states/current.png` and `visual_v1_b6d44_root_20261001/lab-desktop.png` illustrate earlier deviations but are not the current baseline. Capture the actual pinned feature build.

Final patch receipt must list exact files, hashes/session, actual tested interactions, numerical checks, inspected image pairs and residual limits. Append work attribution in the designated integration checkpoint with the real host model identity and matching report Attribution-ID; do not concurrently edit shared append-only ledgers. Root independently accepts the result. No graph DONE or stable release from your self-report.

## Definition of done

The settled, real-data PC/laptop build visibly follows the latest approved preview composition across all assigned screens, without breaking feature behavior or numerical meaning; root independently reviews the paired screenshots, browser interactions, source and parity evidence. Any deliberate deviation is explicit and owner-authorized. Until then the task remains open.
