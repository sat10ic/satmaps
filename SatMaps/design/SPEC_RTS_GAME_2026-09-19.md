# SatMaps RTS — standalone game spec
Attribution-ID: attr-satmaps-rts-spec-20260919-040
Date: 2026-09-19 · Standalone: implements the PART J (strategy-game feel) + PART K (showcase synthesis) direction. Assumes vNext pillars, composites (COIL/ACCUM/THRUST/BASE), and calibration gate exist; this spec defines the game layer only.

## 1. One-line vision
Rule your market kingdom, one turn per night. A living atlas you explore, units you inspect, a command panel you act from — and a scout's dispatch that tells you what matters in three sentences.

## 2. Why RTS fits (the mapping — Certain: all right-side elements already exist)
| Game | SatMaps element | Game-feel upgrade |
|---|---|---|
| World map | Sector heatmap / atlas | Continent: themes = territories with terrain richness = strength |
| Fog of war | Nulls / missing data | Literal mist over unscouted names; honesty as geography |
| Units | Stocks | Settlements with portrait (sparkline), stats (pillars), status effects |
| Tech tree | 6-pillar funnel | Climbable ladder, nodes light/grey per tonight's state |
| Command panel | Action layer | WATCH / ACT / SKIP as physical buttons + W/A/S hotkeys |
| Minimap | — (new) | Click-to-jump overview of where action concentrates |
| Turns | EOD sessions | "End Turn" ends the evening; turn dial scrubs 127 turns of history |
| Quest log | Journal | Tonight's decisions as quests, resolved next session |

## 3. Screens (five total — same count as vNext vision, reskinned)
3.1 **Campaign map** (Board): theme territories with engraved borders, terrain richness = RS strength, weather = regime (overcast BEAR / clear BULL). Stocks = settlements inside territories.
3.2 **Command / Stack** (home): pillar ladder + tonight's 3-name roster + WATCH/ACT/SKIP command bar. Default view.
3.3 **Unit card → Dossier** (drawer): RTS unit card — portrait, 6 pillar pips, stat block (pivot/SL/target in mono), verdict line, evidence behind one click.
3.4 **Quadrant** (G74): Coil × Activity 2×2 as a war-room table, not a chart.
3.5 **Dispatch** (PART H): the nightly brief styled as a scout's letter (plain mode for pros).
<!--MORE-->

## 4. Interaction language (hover / click / drag — the core of the ask)
- **Hover = scouting.** Weighted tooltip after ~100ms deliberate delay: sparkline portrait, 6 pillar pips lit/unlit, one-line plain-English verdict (PART H feeds this). Hover a territory → border glows, members shimmer, cohort stats slide in at edge.
- **Click = committing.** Click pins the unit card. Double-click opens full Dossier. Right-click = radial menu (Watch / Act / Skip / Compare / Journal) — pure old-school RTS, fastest path for repeat actions.
- **Drag = commanding.** Drag stock → watchlist panel = add. Drag stock → stock = compare. Drag on timeline = turn scrub (G28 scrubber with game feel; map animates between turns, motion interpolates layout only — never invents observations).
- **Turn dial:** session replay becomes the turn dial; blind-replay mode hides future (roguelike-run framing from PART K; reveal/reset logged per bias doc).
- **Sound & motion:** optional, off by default, reduced-motion safe. Soft thunk on pin, paper slide on drawer. Cards settle with weight, not snappy fades.

## 5. Aesthetic direction (Likely: matches prototype's Fraunces+ink instinct, pushes further)
- **[Amended 2026-09-20, owner directive: reflect the shipped design dir]** ~~Ink / parchment-dark~~ → **Light diegetic desk**: warm ivory paper field, near-white cards, ink-navy text; engraved borders, serif display (Fraunces kept, extended). Terrain richness via hatching/contour density, not flat fills. Cards as physical objects with mono engraved numbers. Regime weather over the whole map. Enforced layer: `design/prototype/rts_tokens.css` (V00F style contract) — every colour resolves through a token, `color-scheme: light`, contrast pairs recomputed by the harness on every run.
- Visual richness scales with EVIDENCE QUALITY, never signal strength: a 6/6 edge on thin data renders understated, never golden. Unscouted = mist (fog of war IS the null metaphor).

## 6. Campaign layer (time as game structure)
- Every night = one turn; 127 snapshot turns of campaign history already owned. Monthly view marks YOUR decisions on the timeline ("Turn 118: sat in cash through correction" etched as achievement).
- Watchlist = roster; held positions = units in the field with trail + stop-as-fence-line (feeds V15A sell side).
- Boss fights = hard tape (BEAR week: win = preservation, displayed as such). Difficulty tiers: expiry weeks, result season.

## 7. Showcase combos absorbed (PART K → concrete spec; Certain: page read 2026-09-19)
- C1 talking atlas (Terrain Mixer + Chatkit.world + RPG): conversational query ON the map + nightly turns with reveals → V14+V12+V13. Highest value.
- C2 weather-as-regime (London seasons + Biome Lab): whole-map atmosphere per regime, smooth turn transitions.
- C3 calibration playground (Swifty telemetry + atelier): tweak screen ingredients, see hit-rate shift live, read-only until V11-approved.
- C4 first-night onboarding (Golden Gate flythrough + Launch Cal checklist): cinematic flight ends at tonight's 3-name checklist (G35 done right).
- Screener-as-atelier (Scent/Kiln pattern): combine pillar filters like ingredients with live counts. Lineage per checkbox (Pulse pattern). Pre-trade checklist before ACT (Launch Cal).
- NOT borrowed: twitch-game juice, style-skinning, upsell persuasion.

## 8. Data contracts (per screen; backend satisfies, frontend consumes)
- Campaign map: theme polygons + strength + member sets + regime state + null-coverage mask (for fog).
- Command/Stack: six pillar statuses + counts + drills + 3-name roster + user risk policy (owner-approved; executor never hard-codes).
- Unit card/Dossier: full evidence row + lineage (base X, session Y) + support AND contrary + freshness + conditional plan + sizing.
- Quadrant: COIL + ACCUM values per candidate (V11-approved only).
- Dispatch: template-engine sentences over payload fields only; null → "unknown", never smoothed.

## 9. Bias & safety controls (from brief; specs not protections — each ships as acceptance test)
Confirmation: case-against + invalidation beside support, always. Hindsight: blind replay, future unavailable, reveal logged. Lookahead: past-only features; adding future records must not change past decisions. Tuning: frozen protocol, variant ledger, V11 gate. Survivorship: point-in-time universe, omitted-symbol accounting. Cherry-picking: rejected hypotheses + passed opportunities exportable. False confluence: correlated inputs disclosed, incremental contribution compared. Execution optimism: gap/cost/lock/no-fill fixtures fail unrealistic fills. No reward animation for risk; no outcome confetti; no urgency mechanics; no leaderboards on returns.

## 10. Acceptance (per screen, observable)
Map: select theme → members highlight across map+list+inspector, rest recede, filter trail visible. Dossier: support+contrary+freshness+plan together; fog where data missing. Compare: side-by-side pinned with synced cursors, shared-theme exposure shown. Replay: reorder with continuity + fixed date, pause + jump, blind mode enforced. Finish-the-night: Watch/Skip/plan + invalidation recorded; empty night = intentional no-trade state. Perf: budgets declared pre-implementation, measured on owner hardware. Timing: beginner <60s, pro <15s. Keyboard + reduced-motion preserve every capability.
