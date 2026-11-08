# Placement plan: Stockbee (mericourt), PrimeTrading, corpus picks, and the engine (2026-09-27)

Owner: "can you patch in the valuable things into our tool...and plan where they should go"; "can you act on alternate tasks in parallel from the spec".
Sources: `design/MERICOURT_SCRIPTS_REVIEW_2026-09-27.md` (Lab rows 54–74), `design/knowledge/PRIMETRADING_GAP_ANALYSIS_2026-09-27.md` (rows 75–82), `design/CORPUS_PICKS_2026-09-27.md` (rows 39–53), master spec §7.2.

## Rules (binding)
1. **Shadow first.** Each new signal ships as a builder field and a "shadow · not validated" stamp. It is promoted (to advisory, then to gate) only after the simulator keep rule passes on NSE validation data, with the owner signing off.
2. **No new TODAY elements.** New information goes into existing places: plan-card stamps replace text, and the drawer, theme drawer, Explore screens and the Lab setups tab take the rest.
3. **Re-derive, don't transplant.** USD price, volume and market-cap floors become ₹ turnover floors from NSE distributions. Author calibrations (extension bands, NAF/IFS weights) are "uncalibrated" until our simulator re-tests them.
4. **One integration writer.** New logic lives in standalone tested modules (`tools/stockbee_features.py`, `tools/pivot_freeze.py`). One integration pass wires them into `build_theme_matrix.py`, then the UI, then a single build.
5. **Engine before badges.** `config/gates.json` is not shown as a "measured edge" until `design/ENGINE_CORE_AUDIT_2026-09-27.md` says SAFE (or SAFE-WITH-CAVEATS and the owner accepts the caveats).

## Where each item goes

| Layer | Items | Lab rows | Status |
|---|---|---|---|
| **Builder, per-stock fields** (`stockbee_features.py`, then payload) | TI65; ATR% and Bollinger-width percentiles (126/20); reliability + CONFIRMED/CAUTION/EMERGING/AVOID; extension from MA70/MA50 in ATR units with bands; 21-DMA structure (EMA21 of H/L/C) + RISING/FALLING state; buyable zone (≤ EMA21-high + 1×ATR); 21-DMA cycle day; Ants TTT / MWG / Bullish Combo; 4% bursts up/down volume-confirmed; below-10-SMA streak + 3-close exit flag; clean-volume SUV (if OHLCV-only) | 38, 54–74, 75–81 | module in build (agent running) |
| **Builder, frozen pivots** (`pivot_freeze.py`) | Episode-frozen trigger/stop anchor; stops the trigger chasing price | Wave 1.3, prerequisite for 3/36/44 | module in build (agent running) |
| **Builder, market level** | MCO σ-bands (±1/±2σ), MCSI with its 10-DMA + a reclaim flag; Nifty 21-DMA cycle (TRH-08-004 / PrimeTrading); late-cycle (NE/CE) exposure flag | 43, 50, 82 | next (breadth data exists: McClellan series) |
| **Plan cards (TODAY rail) + stock drawer** | Anti-chase stamp `EXTENDED · 1.8× ATR above 21-DMA` when outside the buyable zone (display only, plan maths unchanged); reliability status stamp; `EXIT WATCH` when 3 closes are below the 10-SMA on a held position | 68, 69, 75, 81 | after integration |
| **Stock drawer, chart** | 21-DMA structure band (H/L cloud, colour state); buyable-zone line; frozen trigger marker ("frozen since dd-mmm") | 75, Wave 1.3 | after integration |
| **Stock drawer, Details** | TI65, reliability, ATR%/BBW percentiles, extension band, cycle day, Ants flags, 4% burst count (20d) | 54–74 | after integration |
| **Theme drawer (§5.17)** | Per-theme counts: TTT/MWG members, reliability CONFIRMED count, median extension; PIN-15-002 checklist | 53, 55–58 | after theme-drawer build |
| **Explore → Setups → "Lab setups" tab** | Shadow detectors: Ants TTT, Ants MWG, Bullish Combo, 21-DMA pullback-into-structure, reclaim & backtest, PEAD drift (results-date anchored), SUV coil | 54–67, 75–80 | after integration |
| **Breadth screen** | MCO σ-band panel, MCSI + 10-DMA with reclaim marker, cycle counter on Nifty | 43, 82 | after the market-level fields |
| **Simulator (Lab runs)** | P8 10-EMA trail, P9 21-DMA structure close, 3-close-below-10-SMA exit, 1/3 at 2R + runner, partials at R-multiples, entry-type risk 0.25/0.5/1%, 1% max-pain, circuit breaker, sizing matrix, R:R floor sweep, buyable-zone gate A/B, reliability-status cells | 39–42, 49, 68–69, 75–82 | after the engine audit (same engine) |
| **Positions / journal** | Open heat (Σ size × stop), adds as separate trades, process grade, 8-metric log, focus-list caps | 45, 46, 48, 51 | later wave (Positions screen) |
| **Engine → UI** | `gates.json` verdict per plan and setup (KEEP / REJECT / INSUFFICIENT + validation mean R + CI) as a "measured edge" stamp in the drawer and Setups | Wave 3.4 | **blocked on the engine audit** |

## Parallel lanes running now (2026-09-27)
| Lane | Files owned | Output |
|---|---|---|
| Engine core audit (Opus) | read-only | `design/ENGINE_CORE_AUDIT_2026-09-27.md` (74 vs 172, leakage, corporate actions, costs, multiple testing, verdict) |
| Feature module (Sonnet) | `tools/stockbee_features.py` + test | fields above + integration hook |
| Pivot freeze (Sonnet) | `tools/pivot_freeze.py` + test | frozen pivots, QR2 fixture, RACLGEAR replay |
| Nightly runner (Sonnet) | `run_nightly.ps1` + readme | Wave 0 / Part G1.1 |
| Chip overlap fix (Sonnet) | `ui/css/hero.css` | TODAY overlaps 40 → ~0 |
| Spec rows (Haiku) | master spec §7.2 | rows 54–82 appended |

## Next sequence
1. Collect the lanes; review each diff and test output.
2. **Integration pass (one agent):** hook `stockbee_features` + `pivot_freeze` into the builder; payload fields; drawer Details + plan-card stamps + drawer chart band; Lab setups tab (shadow).
3. One build, then audit + screenshots + my review, then the owner.
4. Engine: act on the audit verdict (fix blockers, then wire `gates.json`); Gate T0/SL1 to the owner.
5. Market-level fields + Breadth panels; theme drawer §5.17.
6. Lab simulator runs in the queue order (leak-targeting rows first: 39, 40, 42, 41, 49, 68, 69, 75, 81).

## Execution order set by the owner (2026-09-27): "do the lab work, then the in-flight work from the spec, then move to the placement plan … via parallel sonnet and haiku agents"
| Phase | Lanes (parallel, file-disjoint) | Gate |
|---|---|---|
| **1 · Lab** | research harness `tools/lab_harness.py` (+ rows 1/29/31 runs) · exit policies P8/P8h/P9/P10 + 1/3@2R partials in `tools/trade_sim.py` · overlays `tools/lab_overlays.py` (rows 41/42/46/48/52 + PrimeTrading entry-type risk / 1% max-pain) · features `tools/stockbee_features.py` (running) · queue → `design/lab/queue.json` (Haiku) | Every result is PROVISIONAL until the engine audit verdict; the full 16y re-sim with the new policies runs only after the audit blockers are fixed |
| **2 · In-flight (Wave 1)** | pivot freeze (module done, tests pass) · score_calls style outcomes + Review sentence (running) · Wave 1.1 pause checks on the next build · "since flagged" (needs a price in the zone log → integration) | owner Gate HM is superseded by the newsprint owner gate |
| **3 · Placement** | one integration pass: builder hooks (features, frozen pivots, score_calls fields, zone-log price) → payload → UI (plan-card stamps, drawer band/Details, Lab setups tab, leftover overlaps "More ▾", "1d" superscript) → one build → audit → screenshots → owner | engine badge only after audit SAFE |
