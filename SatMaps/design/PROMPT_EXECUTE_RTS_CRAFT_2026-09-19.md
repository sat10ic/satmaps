# Coding-model prompt — execute the current SatMaps RTS craft direction

Attribution-ID: attr-satmaps-rts-direction-review-20260919-astra

You are the executing engineer for SatMaps. Continue the existing RTS prototype into an honest, visually exceptional turn-based trading-craft tool. Execute the work, verify it in a real browser and record evidence. Do not replace the prototype with another generic dashboard, and do not confuse a game command with a broker order.

Workspace: `C:\Users\satta\Downloads\koreanguy\SatMaps`.

## Read first

Read applicable `AGENTS.md` and standing instructions, then these files relative to the workspace:

1. `design/REVIEW_RTS_DIRECTION_2026-09-19.md` — current review and conflicts to resolve.
2. `design/DESIGN_GAME_MECHANICS_2026-09-19.md` — read the entire file; §9's later owner scope parks personal positions-as-units and the fills-derived character sheet.
3. `design/SPEC_RTS_GAME_2026-09-19.md` — visual language, not authority to fabricate data or enforce proposed risk defaults.
4. `design/HANDOFF_RTS_GAME_LAYER_2026-09-19.md` — existing implementation, known bugs and verification commands.
5. `design/build_graph_v2.json` — current statuses, dependencies and full acceptance.
6. `design/V00A_RTS_OWNER_DECISION.md` — distinguish prior visual approval from reopened mechanics work.
7. `design/OWNER_BAR_VNEXT_2026-09-19.md`, `design/VISUAL_AND_BIAS_DIRECTION_2026-09-19.md`, and `design/EXTERNAL_AUDIT_VNEXT_2026-09-19.md` for the preserved honesty, validation and visual requirements.

Do not use the older execution prompt's V00E=V05 mapping, historical dataset counts or WATCH/ACT/SKIP primary-verb instructions as current authority.

## First action: inspect, reconcile, then execute

Inspect Git status and the current files; preserve other agents' changes. Run the read-only picker and graph tests:

```powershell
python design/build_graph.py --pick
python -m unittest discover -s design -p test_build_graph.py -v
```

The graph was at V00A when this prompt was written; re-read rather than reset statuses to match this document. V01–V03 were marked DONE: inspect integration needs without rebuilding or changing their authorized policies unnecessarily.

Before implementing new game behavior, reconcile the concrete contradictions in the RTS review with the graph and relevant contracts. Read `design/apply_game_mechanics_graph.py` before changing graph-generation logic. Keep the canonical JSON and generated Markdown synchronized, update meaningful graph tests, and write a decision record. Preserve the latest explicit owner scope and authorization. If a genuine owner choice remains necessary, prepare the concrete alternatives/affected behavior, request that choice, and continue independent unblocked work. Do not invent approval.

Required reconciliation:

- Break the semantic V00A/V00E state-contract cycle without marking unfinished work DONE.
- Keep personal actual-fill analytics parked; current active scope is discovery, entry, exit and management craft training.
- Remove outcome-dependent XP/achievement criteria and pressure to consume unused heat. Preserve no-trade as a fully valid result.
- Separate data-coverage fog from attention history. Looking at a territory cannot make its data trustworthy.
- Separate conditional plans, modeled fills, unavailable/ambiguous execution and imported actual fills. Use one verified execution engine; daily OHLC is not a tradebook.
- Preserve all-candidate access and an honest no-trade/skip-rest path; essential analysis cannot be locked behind levels.
- Ensure the final release check covers the final disclosure/progression/state screens and exact experiment/earnings versions, not stale approvals.

These corrections do not authorize new risk, supply, heat, stop, size or leverage values. V91/V96 remain the policy decision records. Unknown policy/source data renders UNAVAILABLE with a reason; unsupported executable quantities are withheld. Hold/discard, research, journal and no-trade remain usable.

## Build the first complete slice

Reuse `design/prototype/rts_game.html`, `rts_tokens.css`, `rts_app.css`, `rts_atlas.js`, `rts_game.js`, the data builder and existing pinned vendors. `rts_data.js` is generated; never hand-edit it. Trace actual code with the available graph tools before edits. Adopt new dependencies only for a demonstrated need and preserve offline packaging.

Implement one complete night:

1. Open a frozen real session with truthful provenance, fixtures clearly labeled, and no future information visible in blind mode.
2. Muster: review simulated existing commitments or explicitly none. Do not create fake personal holdings.
3. Deal: present the candidate hand in a disclosed order, retain all-candidate/search access, and show support, strongest contrary evidence, missingness and invalidation.
4. Provide Play/Hold/Discard/Ambush/Stance with a single, documented keyboard grammar and pointer equivalents. Hotkeys must not fire in text inputs. Radial menu and drag are secondary conveniences.
5. Save the conditional plan/reason, then lock the decision before reveal. No broker execution or implied actual fill.
6. Reveal only a supported observed state or an explicitly modeled outcome from the canonical engine. If the source/engine is unavailable, demonstrate the unavailable state; never write a temporary second simulator to make the demo look complete.
7. Review the decision, export the journal including passed opportunities, and restart cleanly. Repeated reveal/reset actions are logged.

Make it visually compelling through composition, engraved terrain/card materials, clear type hierarchy, state-specific treatments, continuous selection-to-inspector transitions and deliberate layout motion. Give the map/hand room to breathe. Keep safety and counterevidence visible; put long formulas one inspect step below. No idle urgency, moving click targets, celebratory profit feedback or animated invented observations. Keyboard and reduced-motion modes retain every capability.

## Verification and progression

Reproduce the existing baseline before edits, inspecting scripts first because builders/harnesses write generated artifacts:

```powershell
python tools/build_rts_data.py
node tools/verify_rts_game.cjs
node tools/verify_rts_states.cjs
python -m unittest discover -s design -p test_build_graph.py -v
```

Use the installed runtime paths described in the handoff; do not install replacement runtimes reflexively. Treat published test counts as historical, not a goal to preserve artificially.

Add a meaningful scripted-night browser test for the new flow, including keyboard-only completion, no-trade, missing policy, missing source, ambiguous fill, discarded candidate, replay reveal/reset and journal persistence. Inspect the actual DOM and interactions, plus full-screen captures for composition. Render success alone does not prove chart numbers or execution semantics.

Freeze measurable performance/task budgets before measuring; retain any revision history and explain changed budgets rather than retrofitting a passing claim. Human timing and owner approval cannot be supplied by automation. Verify no runtime network requests in the delivered offline package. Test structural invariants by deliberately failing their prerequisites, not by searching for keywords in documents.

Run the picker after every node. Continue eligible work in dependency order without asking after each node. If owner approval or a missing source blocks a node, record the partial and continue independent eligible work; do not mark it DONE or skip its gate. Stop when no authorized actionable work remains, with exact blockers and completed evidence.

For each completed contribution, append a schema-compliant record to `design/MODEL_WORK_LOG.jsonl`, using the actual model identifier and a real completion report with a matching Attribution-ID. Update `TASKS.md` with landed-versus-remaining work. Do not overwrite old ledger entries or user decisions.

## Final response

Lead with what works now. Link the runnable artifact, completion report and evidence. Name checks run, failures, unsatisfied acceptance clauses and any remaining owner decisions. State whether results are real observations, fixtures or simulations. End with `Risks:`. Never claim a validated edge, bias elimination, actual fills, human timing or owner approval that was not measured or provided.
