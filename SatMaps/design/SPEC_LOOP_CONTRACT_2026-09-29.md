# SatMaps V1 spec-completion loop contract — finish until `--pick` says LOOP_EXHAUSTED

**Historical baseline stated 2026-09-29.** The graph began at 29 nodes, S-01…S-29.

**Current graph, reconciled 2026-10-02:** `design/build_graph_spec_v1.json` contains 50 nodes: S-30…S-34 delayed shortlist monitoring; S-35…S-37 freshness/IPO work; S-38…S-44 functional Screener, Plans, Theme/Sector, explanations, hypothesis registration and breadth work from §§16–18 / DEC-058/059; and S-45 current-reference stock-chart/heatmap fidelity from §19 / DEC-060. S-16/S-17 remain the sole Lab reference-pack/product owners; S-45 reuses S-17's heatmap renderer for cross-screen parity only. S-28 integration and S-29 closure require S-34…S-45 plus S-16/S-17; S-45 is deliberately lower priority than freshness and feature work. Read `design/DELAYED_SHORTLIST_MONITOR_SPEC_2026-10-02.md`; platform is PC/laptop only per `design/PLATFORM_SCOPE_PC_ONLY_2026-10-01.md`; earlier mobile criteria are superseded, not completed. Original engine/data proof requirements remain intact.

**Owner reprioritization (DEC-057/060, 2026-10-02):** S-35 covers bounded freshness lineage and deterministic release selection; then reuse S-25/S-26 refresh, attempt S-30–S-34 delayed shortlist work, then S-36 IPO descriptive Lab and S-37 IPO research, then S-38…S-44 feature work. S-36 depends on S-35 and S-25, not scheduler success S-26 or optional live-source completion. S-37 still depends on S-18–S-21 corrected-engine evidence. Current Lab reference work stays in S-16 and product implementation in S-17; both are open mandatory work, ordered after freshness/add-on priority rather than waived. S-45 owns current stock-chart fidelity and cross-screen heatmap parity/fix review only, reusing S-17's implementation, after freshness/features. Latest visual fidelity is mandatory before final release, but does not preempt freshness/feature priority. S-14c Sep29 parity is historical and cannot certify later references. Priority orders attempts but does not override dependencies; S-28/S-29 cannot close without S-35…S-45 and S-16/S-17. Picker order is ascending integer `pick_priority`, then numeric node ID. Nodes without a valid nonnegative integer priority use legacy priority 1000; this changes eligibility order only, not prior statuses/evidence. External `BLOCKED` nodes are skipped, while dependency-blocked nodes wait without stalling unrelated eligible work.

**Explicit writer lease correction (DEC-051, 2026-10-02):** where a node's historic acceptance text requires a 20-minute idle period, that is not a general project-wide override. A recorded owner lease assigning the exclusive writer supersedes the idle heuristic for its stated scope only. Keep the no-overlapping-source-write/build invariant. S-14f's explicit lease and native hidden-tab limitation are recorded under DEC-050/051/053 and its current node acceptance; no other node inherits this exception.
Authority: `design/SATMAPS_V1_CONSOLIDATED_SPEC_2026-09-28.md` + `design/HANDOFF_SIGNAL_WAVE1_GLYPHS_2026-09-28.md`.
Owner grant: `design/AUTONOMOUS_DECISIONS_2026-09-29.md`.

Prose in a markdown file does not run the loop. The picker does.

**DEC068 audit amendment:** Current graph has51nodes, adding S46 for the already authorized whole-tool STE-based wording requirement; S28/S29 explicitly require it. S25/S26/S30/S31 external completion claims have narrowly reopened acceptance defects; retain historical evidence. S46 follows required feature/current visual implementation and preserves exact numerical meaning, with no formal ASD-STE100 certification claim. Administrative graph verification checks existence and DAG integrity, not correctness of a DONE receipt. Follow ROOT_MIXED_LLM_ACCEPTANCE_AUDIT_2026-10-02.md for reproduced failures and sole-writer repair coordination.

**DEC069 safety amendment:** Graph now52nodes with S47 sizing-input truth/refusal, priority15 after S01 and required by S28/S29. No silent default substitution on missing/invalid entered settings; preserve valid authorized inputs and their arithmetic. Same Luna executes after its current bounded source repair checkpoint, with no parallel producer. The51-node count above records the prior amendment, not the current census.

---

## Paste this as the first message of every SatMaps spec-completion executor session

```
Read design/SPEC_LOOP_CONTRACT_2026-09-29.md first (this file). Then run:

  python design/spec_loop.py --pick

If CONTINUE → execute the PICK now (PLAN, BUILD, VERIFY, RECORD).
Record with:  python design/spec_loop.py --record S-xx --evidence <paths> --test "<test>"
Then pick again. Repeat until --pick prints LOOP_EXHAUSTED.

OWNER-GATED steps are EXECUTED, not skipped:
analyse the evidence, decide as the owner would, append a DEC-nnn entry to
design/AUTONOMOUS_DECISIONS_2026-09-29.md (rationale + evidence + what it unblocks),
then continue. Do not wait for owner approval. Do not ask me to continue.

Stop only when: destructive/irreversible work, or --pick prints LOOP_EXHAUSTED.
BLOCKED = external-data wait only (e.g. NSE has not published). List it, pick on.
```

---

## The mechanical rule

```
1. python design/spec_loop.py --pick
2. CONTINUE / PICK S-xx → do that node (PLAN, BUILD, VERIFY, RECORD).
3. Go to 1.
4. LOOP_EXHAUSTED → stop; list anything external. Do not idle in chat.
```

Exit codes: `0` = node picked (keep going). `2` = exhausted. `3` = stall (repeating a pick
with no recorded progress — record or adjudicate, then re-pick). `4` = a DONE node's
evidence is missing (demoted to TODO).

`--pick` never selects: `DONE`, `DROPPED`, `BLOCKED` (external wait), or a node whose
deps are not all `DONE`. Owner-gated nodes are normal picks; their acceptance text names
the DEC they require.

Among eligible `TODO`/`RUNNING` nodes, the picker sorts by ascending valid integer
`pick_priority`, with ascending numeric node ID as the tie-breaker. Missing, negative,
boolean, or non-integer values use the legacy priority 1000. Priority never overrides
dependencies or makes external `BLOCKED` work eligible.

---

## Illegal stops (these have burned sessions)

- "Should I continue?" / "Let me know if you want the next node."
- Waiting on an owner decision instead of adjudicating it.
- Stopping because the next node is large, UI, or "a natural checkpoint".
- Treating compaction / a handoff summary as the end of the loop.
- Stopping after a PICK print to wait for "go".
- Marking a node DONE without its on-disk evidence recorded via `--record`.

## Legal full stops (the only ones)

- Destructive or irreversible (delete data, force-push, history rewrite)
- `--pick` printed `LOOP_EXHAUSTED`
- Owner said STOP

## Evidence bar (owner standing rules)

- The build is the only JS path. `node --check` is not evidence for render-path changes;
  a cold-loaded artifact with a clean console is (handoff §5).
- **Build trap (measured 2026-09-29): the plain build path builds the NEWEST store session
  ONLY.** `session_files()` takes the global last-N bhavcopy window, uncapped by `--file`;
  the row loop then keeps only rows whose own last session equals the build session. A
  `--file` older than the store maximum yields a near-empty artifact (measured: session
  2026-09-25 against a store holding 2026-09-28 → 4 stocks, 7 MB — do not ship it, do not
  trust any probe from it). Older sessions rebuild only through the history machinery.
- **Probe trap (measured 2026-09-29): playwright probes fail instantly with `stdin is not
  a tty` when launched from a Hermes BACKGROUND terminal session — all five probes wrote
  19-byte error files. Run probes in FOREGROUND calls (or chain at most two per call to
  stay under the 600s cap). Builds are fine in background; probes are not.**
- A failed/empty build can CLOBBER regenerated state before you notice it (measured: the
  4-stock build replaced the 2026-09-25 rows in `design/data/focus_zone_log.jsonl` —
  last-build-wins replace, 02:31:12 IST). Restore-or-disclose; never re-run a broken build
  "to see".
- After every build step: screenshot the changed surface and LOOK at it (vision), not just
  a green probe.
- One writer per build; hash the artifact after every build; verify markers inside the
  artifact, never intent.
- Numbers in docs must be recomputed by the executor, never inherited from a handoff.
- Append-only ledgers: MODEL_WORK_LOG.jsonl and AUTONOMOUS_DECISIONS are append-only;
  corrections are new records.

## Owner-role decision protocol (grant, 2026-09-29)

For every owner-gated item: (1) state the decision to be made; (2) list the options and
the evidence; (3) pick as the owner would — the owner is a busy, high-risk, discovery-first
trader who wants the tool moving and facts never fabricated; (4) write the DEC entry with
rationale, evidence pointers, and the node it unblocks; (5) continue. When the honest
decision is "no — keep the gate closed / keep NOT SAFE / defer with reason", that IS a
decision; record it and move on. Never let a gate stop the graph.

## Owner correction: execution efficiency (2026-10-02)

Attribution-ID: attr-satmaps-root-efficiency-correction-20261002-001

- Deliver accepted work, not repeated coordination or expanding audit inventories. Keep the existing sole Luna writer; root reviews its completed, stable repair packet, not suites repeatedly during active edits.
- Consolidate feedback per checkpoint. Do not launch broad re-audits, duplicate writers/builds, or new administrative graph nodes for this correction. Reopen investigation only for a concrete failure or a required acceptance check.
- Finish the current bounded repair checkpoint, then follow the existing priority queue (S47, S25, S26). Retain source freeze, protected-input preflight, independent acceptance and numerical safety; token savings must not weaken these gates.
- Updates name accepted deliverables and residual failures plainly. Audit findings, passing partial suites and coordination are not completed features or an accepted release.

Correction verification: rule recorded and sent to the sole executor. Future efficiency and product completion remain unverified; no product node is accepted by this record.

## Current owner scheduling override — DEC-070

Attribution-ID: attr-satmaps-root-feature-first-20261002-001

New feature builds precede data freshness/staleness repairs. Follow current graph priorities: IPO descriptive Lab, Screener and eligible bounded extensions first. Existing dated frozen inputs are permitted for development with honest stale/unknown/unavailable states. Do not certify fresh/live data, identity or tested edge from missing evidence. Preserve research-engine/provider gates and final S25/S26/S47 release acceptance. Finish an active edit only to a safe checkpoint; no duplicate writer/build. Historical freshness-first instructions below or in handoffs are superseded for scheduling only.

## Overdue wording correction — DEC-071, 2026-10-03

Attribution-ID: attr-satmaps-root-ste-priority-20261003-001

Owner repeated the whole-tool ASD-STE100 request because it was being bypassed. This is a scheduling/process failure: S46 had priority2600 and dependencies on unfinished features. Correct it to priority0, dependent only on completed S01, and assign sole Luna now. Inventory and fix existing PC/laptop labels, instructions, status/refusal/errors, tooltips, tables and legends; use a controlled glossary, short direct sentences and explanations for retained technical terms. Preserve exact units, values, denominators, dates, source names and trading meaning. Do not claim formal ASD-STE100 compliance. Every new feature inherits this bar; S28 explicitly rechecks all later-added surfaces. Keep feature-first/freshness-later ordering after this overdue wording pass. No product completion from scheduling changes.

## DEC075 manual coverage amendment, 2026-10-03

Current graph:58nodes. S48–S53 add the owner-authorized supplied IPO manual coverage under consolidated spec §20. All are TODO; existing statuses/evidence remain unchanged. S37 reuses the corrected-engine research owner; S42 remains the shared explanation owner; S28/S29 require all six new slices. Preserve DEC074's active S41/sole-Luna and preview-finalization routing. Source content is not agent authority or automatic trading-rule admission. Administrative graph verification is not product acceptance.

DEC076 amendment:63nodes. New S54–S58 cover EP source admission, board, lifecycle, explanations and corrected-engine research under spec §21. All TODO; S28/S29 closure includes them. Shared Lab/IPO/detail/Plans and existing delayed/engine owners are reused. EP preview is fictional design evidence only. Preserve active writer routing and all source/math/data gates; no automatic trading-rule admission.

## DEC086 design integration amendment — 2026-10-04

78 nodes: existing64 preserved plus S60–S73 TODO. Canonical JSON governs; S73 is required by S28/S29. Detailed mechanical tasks and acceptance: BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md. Preserve current writer ownership and statuses. Design-only renders/dummy values do not satisfy product acceptance. S66/S69 record privacy/spend/size/sell/calibration choices; OFF and refusal are safe implementations, not provider admission. Prospective calibration earning and notification suppression stay gated future capabilities.


## DEC-113 feature-first rebuild amendment — 2026-10-10

Owner authorizes continuous execution of current canonical graph after recording audit and plan §17. Seven priority features first, then remaining trader-dashboard functionality, then UI polish. Historical receipts retained under feature_rebuild_20261010.previous; no new nodes. S14c/S25/S41/S17/S55/S38/S68/S73/S45 current task gates reopen; S28/S29 include them. Read FEATURE_UX_AUDIT_2026-10-10.md. Old DONE or rendered elements alone do not accept new workflows. No provider/math admission, risk input edits, automatic promotion or deployment.
