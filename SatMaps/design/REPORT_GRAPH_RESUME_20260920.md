# SatMaps — How the build graph resumes seamlessly (discovery/selection focus)

Attribution-ID: attr-satmaps-graph-resume-20260920-152
Date: 2026-09-20
Status: read-only assessment. No graph status changed, no code touched.

## Graph state (build_graph_v2.json, 40 nodes)

- DONE: 25 · TODO: 7 · PARKED: 7 · SUPERSEDED: 1
- **Actionable now: V20 (current pick) and V21 (independent).**
- Blocked by deps: V26 ← V20 · V19 ← V20+V26 · V23 ← V19+V20+V26 · V22 ← V23. V27 is post-core.
- PARKED (leave parked): V24, V90, V91, V93, V94, V95, V96.

## Why V20 is the correct resume point for discovery/selection

V20 acceptance (verbatim intent):
1. One approved **T0/T1/T2 disclosure spec** across all five surfaces; density changes layout only; settings outside primary decisions.
2. **Every scalar, label or composite shows APPROVED provenance or explicit EXPERIMENTAL / INSUFFICIENT / UNAVAILABLE**; hidden duplicates removed; raw evidence inspectable.
3. Live Monitor = predeclared plans only; no orders, fills or invented signals.

That is exactly the discovery-layer honesty work: the FEATURE_MATRIX Part D1 "T0 glance / T1 expand / T2 inspect" tiering and the Part D2 redundancy cut land here as a specification, with the visual shell already carrying the states.

## Mapping: the two guiding MDs → remaining nodes

### FEATURE_MATRIX_2026-09-19.md
- Part D1 (progressive disclosure; granular never at T0) → **V20** disclosure spec.
- Part D2 (merge SQUEEZE/RMV/tight→COIL; thrust/burst→THRUST; reactor family→ACCUM) → **V20** "hidden duplicates removed".
- Part E (6-pillar Edge Stack, E6 T0 one-liner) → V12/V13 (DONE); T0 line format is a V20 rendering instance.
- Part H (3-name rule, W/A/S only verbs, designed no-trade night) → V12/V13 (DONE); plain-English brief layer has no node yet — leave out of resume scope.
- Part I/J/K (gamification; strategy-game interaction; showcase synthesis) → V00F visual contract (DONE) + parked V24. Nothing to resume here.

### DESIGN_GAME_MECHANICS_2026-09-19.md
- §9 (owner amendment): focus is the craft — discovery, entry, exit; positions-as-units and fills-sheet **parked**. Consistent with V91/V96 PARKED. Enforce: no supply/heat constants, no fake mana.
- §10 scenario bank (D1–D9 discovery, E1–E10 entry, X1–X6 exit, M1–M6, N1–N4) → **V26** fixture source (release-blocking core matrix).
- §5 anti-casino rules → stay as acceptance tests (no P&L rewards, no urgency).
- §6 node mapping: S1–S3 Deal/Supply/Heat need owner policy (V91) — **stays parked**; S5 ambush + S8 puzzles already shipped in V16 (DONE); M1–M5, P1 parked per §9.

## Seamless resume sequence

1. **DONE + verified (P0 feed-in, 2026-09-20):** Themes matrix/search/legend/constituents, ENTRY/EXIT sheets gate ACT, chart-first Name, HAND>FILE + compare rail. Suites: P0 66/66, gameplay 13/13, V17 28/28, V25 60/60, states 8/8; parked boundaries intact. Open red before resume: `verify_rts_game` payload 420KB vs 400KB + hidden-atlas grammar checks → reconciliation slice with recorded reasons.
2. **V20** — disclosure spec. Absorb the shipped visual states (Themes persistent selection, ticket comparison, OHLC-first Name, EXPERIMENTAL/UNAVAILABLE labels) as concrete instances; delete hidden duplicates; keep raw evidence at T2.
3. **V21 (parallel, independent)** — earnings dual-tag observation over 20 frozen sessions; valid outcome is INSUFFICIENT-SOURCE + park if no point-in-time earnings feed.
4. **V26** — honest-state matrix for core scenarios (feeds from game-mechanics §10 + V00E dimensions).
5. **V19** → **V23** → **V22** — a11y/perf gates, release closure, cutover.

## Flags before execution
- **Composites stay EXPERIMENTAL.** Only H2 is APPROVED; coil↔RMV Spearman −0.015. V20 must render COIL/ACCUM/THRUST/BASE as EXPERIMENTAL/UNAVAILABLE — never as T0 signal. FEATURE_MATRIX D5's "composite-first" is a presentation cut, not a promotion.
- **Entry+exit rule sheet gating ACT** (visual audit P0): no graph node owns it. Recommended: fold into V20's disclosure spec as plan-completeness disclosure, not a new node.
- **Stage-replay unlock — H1/H3/H7's missing PIT stage is an extract limitation, not a data one.** On disk: bhavcopy 2010–2026 (4,048 files, ~16y), processed store `data/market/store_snapshot.pkl` (1.17 GB, 6.29M versioned bars with `available_at` PIT semantics), PIT reference tables (universe snapshots, listing calendar, corp actions, industry mapping), and a day-boundary replay harness (`run_past_month_reports.py`: "ingests the store once, then scans at each trading day boundary"; currently bounded to 1 month). The base lifecycle detector is PIT-safe by design; its own docstring names the gap: "makes historical lifecycle persistence an explicit future extension." Unlock: extend the day-boundary scan over the archive → persist `stage(t)` per symbol-session → pre-register a new V07 experiment version → rerun H1/H3/H7; H4/H5 floors (n=2, n=6) also gain real samples from the longer window. Caveats: as-of universe membership and corp actions must hold; compute-heavy, so bounded runs (1y) first.
- **Frozen-test tensions for V19/V23:** v18 a11y test demands ≥12px vs owner-approved 8px data text; verify_rts_game payload budget 400KB vs 407KB observed. Resolve by amendment-or-trim with recorded reason.
- Slice-1 direction repair (parked flags, scarcity UNAVAILABLE, no synthetic OHLC, ACT≠position) is the precondition that keeps V20 acceptance #2/#3 true.
