# PE_UI interlink spec: how the polymorphic engine shows up and links across SatMaps

Status: controlling spec for node PE_UI · 2026-11-01 · supersedes the per-screen chip list in the PE plan's PE_UI row.

Owner role assignment on resumption (2026-11-01): the parent orchestrator personally inspects rendered screenshots and directs UX/UI and data-visualization changes. Luna handles bulk implementation; Terra handles mid-level engineering work. Executor self-review does not satisfy the screenshot acceptance gate.

Owner scope correction (2026-11-04): "mob nav is not important, it is desktop app". Desktop use is the current priority. Park mobile-only navigation/hero repairs and exclude them from the current desktop release gate; retain their audit evidence for future scope. Review complete desktop screens at1280px and1600px in light/dark, keyboard behavior and text scaling. Preserve the native desktop composition and all twelve routes; do not spend this wave redesigning mobile navigation.

Owner correction (2026-11-02): "the tweaks you are making visually are quite different from the native brutalist newsprint one...please harmonize". This is a blocking whole-output visual requirement. Every new PE/EP/IPO surface must reuse the native SatMaps frames, type hierarchy, black title bars, rules, spacing, table density, chart marks and tokens. A separate generic dashboard appearance is unacceptable even when it passes tests. Preserve every feature, screen, card, chart and link while harmonizing; do not redesign the app's visual identity. The parent must compare complete rendered screens with existing native screens and recapture after corrections before accepting the UI. Apply uniformly to all touched surfaces, including empty states and lower-page panels.

Owner asks:
- "are you also planning and integrating how these will fit in visually, and also be interlinked to each other?"
- Standing: no screen removed or merged; brutalist newsprint + Electric Blue (blue = ACT only); question-first visuals; motion on hover; plain words first; honesty line on every block.

## 1. The one chain the UI must make walkable

```
MARKET STATE ──► WHICH SETUPS ARE ON ──► WHICH STOCKS FIRED ──► WHY (card) ──► HOW BIG ──► HOW I EXIT ──► HOLDINGS / tablet
router+phase     teacher × setup grid     filtered lists          mechanism,      survival     poly exit      heat, companion
(market_state)   (teachers.setups,        (teachers.stocks)       stage, footprint layer        by state
                  suppressed_by_state,                            evidence rules  (pe_survival) (archetypes)
                  shadow_would_fire)
```

Every arrow is a click (or a hover on the same screen). No dead ends: every element that names a setup, a stock, a group or a state is a link to the next node of the chain.

## 2. Link mechanics (reuse, don't invent)

| Link | Mechanism | Exists |
|---|---|---|
| Stock → card | `StockOverlay` (the one door every row opens) | yes: `components/foundation/StockOverlay.tsx` |
| Same-screen brushing (hover a setup, its stocks light up; others dim) | `HoverBus` / `useHoverGroup()`, groupId = `setup:<SETUP_ID>` or `state:<STATE>`, members = symbols | yes: `components/viz/HoverBus.tsx` |
| Cross-screen filter (click a setup on MARKET → SETUPS / COMMAND show only its stocks) | one URL hash param `?eng=<SETUP_ID>`, read by a new `useEngineFilter()` hook; a removable filter pill "Showing: SAKATA · Shakeout reclaim ✕" at the top of the list | NEW (small hook + pill) |
| State → explanation | the state line is a link to the MARKET state panel (`#market?panel=state`) | NEW |
| Teacher chip → setup definition | hover shows mechanism + intended states + "provisional" flag; click opens the LAB setup sheet (`#lab?setup=<ID>`) | NEW (LAB sheet) |
| Card → plan | card's "How big / How I exit" block links to the SETUPS row of that stock (`#setups?sym=`) when a plan exists | NEW |

## 3. Shared components (built once, used everywhere)

| Component | Shows | Used on |
|---|---|---|
| `EngineStateLine` | `CHOPPY · failed rally · day 4 after flush` + `breakouts off · pullbacks/reclaims on` (from `teachers.market` + `suppressed_by_state`). Ink only. Click → MARKET state panel. Hover → the 3 router tests (200-SMA, 21-EMA cycle R81, stress test) as pass/fail ticks. | TopBand (every screen via TONIGHT/COMMAND top band), MARKET hero |
| `SetupSwitchboard` | 4 teacher columns × their setups. Cell = setup name + fired count bar. ON (intended in today's state): solid ink, count bar. OFF: hatched, grey, "would fire N if EXPANDING" (`shadow_would_fire`). Provisional: dotted border + "prov." Hover cell → HoverBus publishes its stocks; click → `?eng=` filter. | MARKET (full), TONIGHT (compact: 4 teacher bars only, click → MARKET) |
| `TeacherChip` | `SAKATA · Shakeout reclaim` (≤2 per row; "+1" overflow). Grey ink, never blue. Hover = mechanism sentence + evidence rule ids. | COMMAND rows, SETUPS rows, RADAR list, EP / IPO rows, card |
| `StageChip` | `Stage 2 · base 1` (`base 4+` gets the strike style = breakout veto). Hover: freshness, MA50 touches, beach-ball flag. | same rows as TeacherChip (counts toward the 2-chip budget: priority teacher > stage) |
| `IpoClassChip` | Chhirag class in plain words: "long repair base", "shallow-narrow", "flag / J-curve"… Hover = the class rule + depth/duration numbers. | IPO rows, card (IPO section) |
| `SizingCell` | `₹3,000 risk · 14 sh · bound by 5% ADV` ; hover = full survival ladder (profile risk → RC scale → loss-streak halving → ADV cap → theme cap → gap buffer) with the binding rung marked. Teacher lanes show `attention only · 0 sh (experimental)`. | SETUPS, HOLDINGS (TONIGHT step 4), card |
| `ExitPlanLine` | `Exit (CHOPPY): ⅓ at +1R or +5% → stop to entry → trail on its respected MA (2 closes)`; hover shows the EXPANDING branch and `legacy` for comparison. | card, SETUPS row expand, HOLDINGS |
| `WhyFiredBlock` (card section) | teacher · setup · mechanism (1 sentence) · intended state ✓/✗ today · evidence chips (rule ids, hover = rule text) · stage · footprint strip · Kalman velocity/residual hint · status `EXPERIMENTAL · attention only`. | StockOverlay card, top section |

## 4. Screen wireframes (additions marked `+`; everything else unchanged)

### TONIGHT (routine)
```
┌ TOP BAND ───────────────────────────────────────────────────────────────┐
│ +[CHOPPY · failed rally · day 4 after flush]  breakouts off · reclaims on│ ← EngineStateLine (link → MARKET)
└──────────────────────────────────────────────────────────────────────────┘
 step 1 weather …(existing)…
 +ENGINE TONIGHT  MANAS ▮▯ 2   UMANG ▮▮ 16   SAKATA ▮▮▮▮▮▮ 240   CHHIRAG ▮ 12   (experimental · attention only)
 step 2…4 (existing; HOLDINGS rows gain +SizingCell +ExitPlanLine)
```

### MARKET (weather)
```
 HERO (existing MarketHero) + EngineStateLine as its headline sentence
 +ROUTER TESTS   200-SMA ✗   21-EMA cycle (R81) ✗   stress test –   reclaim bridge ✗      → CHOPPY
 +STATE STRIP    breadth ▁▂▃ · dispersion ▃ · VIX 15.3 · corr 0.25 · Hurst 0.52 (hover = plain meaning)
 +SETUP SWITCHBOARD (full grid, 4 teacher columns)          ← hover a cell: BreadthRiver / sector heat dim
 existing BreadthRiver, SectorHeat, … unchanged                to that setup's stocks (HoverBus)
```

### COMMAND / RADAR / FLOW (unusual)
```
 [filter pill if ?eng=… : "Showing: SAKATA · Shakeout reclaim ✕"]
 row: SYMBOL  …existing chips…  +[TeacherChip][StageChip]   → click row = StockOverlay
 PresenceWheel / GroupConstellation: hover a group → +ring of how many of its stocks fired a teacher setup
```

### SETUPS / EP / IPO (entry)
```
 SETUPS row: …existing… +[TeacherChip] +SizingCell  ; expand → +ExitPlanLine
 EP row:  +TeacherChip (UMANG EP / DEP) + "Day 0 = filing in market hours" note where it applies
 IPO row: +IpoClassChip (+ TeacherChip for CHHIRAG IPO setups)
```

### HOLDINGS (manage, TONIGHT step 4)
```
 position: …existing… +ExitPlanLine (branch of TODAY's state) +SizingCell (heat contribution)
 +state change banner when the router flipped since entry: "Entered in EXPANDING · now CHOPPY → tighter exit applies"
```

### Stock card (StockOverlay)
```
 +WHY IT FIRED   SAKATA · Shakeout reclaim · prov. │ "stops under the low were run, the close reclaimed…" │ ✓ allowed in CHOPPY
                 rules: SK-041 PB-112 CK-039 (hover)  │ Stage 2 · base 1 │ footprint strip │ Kalman: rising, not stretched
 existing chart / readings / EP-IPO specifics …
 +HOW BIG        SizingCell (full ladder visible)
 +HOW I EXIT     ExitPlanLine (both branches, today's highlighted)
```

### LAB (proof)
```
 +SETUP SHEETS   one row per setup: teacher, intended states, mechanism, exit policy, fire rate, provisional, forward-paper n
 +STATE VECTOR   full market_state table (all fields, sources, as-of)
 +COVERAGE       rule citation % per teacher ledger
```

## 5. Visual rules

- Blue never appears on engine elements (they're EXPERIMENTAL; blue = ACT only).
- ON/OFF = solid ink vs 45° hatch (no colour), so state reads in greyscale.
- Counts are bars, not numbers alone; the number sits beside the bar.
- Motion: hover lift 2 px + HoverBus dimming (120 ms), as on the existing charts. Filter pill slides in. Nothing autoplays.
- Budget: ≤2 new chips per row; every other detail goes in hover or the card.

## 6. Done-test (orchestrator screenshots at 1600×1000, real 2026-10-30 data)

1. Click the TONIGHT state line → MARKET with the state panel visible.
2. Hover a SAKATA switchboard cell on MARKET → the same-screen charts dim to its stocks.
3. Click the cell → SETUPS/COMMAND filtered, with a filter pill; ✕ clears it.
4. Click a filtered row → card opens at WHY IT FIRED; the evidence chip hover shows the rule text.
5. HOLDINGS row shows the poly exit branch for today's state.
6. Zero blue pixels on engine elements; `git diff --stat web/src` shows no deleted view/nav entry.
