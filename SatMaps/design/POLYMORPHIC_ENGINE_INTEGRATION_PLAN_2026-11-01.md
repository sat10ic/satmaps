# Polymorphic Engine integration plan (owner's architecture doc → SatMaps)

Status: controlling plan for the next build waves · 2026-11-01 · owner: "Drop everything… integrate with the UTMOST PRIORITY AND CARE", then "please continue the build".

**Inputs:**
- source doc `design/research/POLYMORPHIC_ENGINE_ARCHITECTURE_SOURCE_2026-11-01.md`, read in full by the orchestrator;
- item ledger `design/POLYMORPHIC_DOC_ITEM_LEDGER_2026-11-01.md`: 256 items, all kept and node-mapped (MISSING 100, PARTIAL 64, UNPROVEN-1D 40, DEFER 37, conflicts 10, BUILT 5);
- code-claims check `design/POLYMORPHIC_DOC_CODE_CLAIMS_CHECK_2026-11-01.md`, which builders must read before editing.

## 0. Owner rulings that govern this plan (binding)

1. **Studies are not vetoes.** Earlier one-dimensional studies (one family, pooled window, regime as a column) never drop a doc method. Every method is integrated, fires only in its routed state, and is tested inside that state with a dynamics-aware design. Forward paper (frozen pre-session decisions) is the judge.
2. **Market dynamics first.** Tests condition on a daily market-state vector and use event-time anchors (day N after a flush, a group's first rotation day), never calendar-pooled averages.
3. **Conflicts are resolved by the orchestrator** ("tweak accordingly"):

   | Conflict | Merge |
   |---|---|
   | Risk: doc 0.5–1% flat, 5% heat vs owner ULTRA_HIGH 2% / 12% / 8 | ULTRA_HIGH stays (owner's explicit choice). The doc's survival layer runs inside it: risk capital RC_t = RC_0 + YTD P&L; risk halves after 3 straight losses; share size ≤ 5% ADV / exit days; cap-tier turnover gates; 10–20% gap buffer on small-cap stops; round-number stop shading; hard no-averaging-down; EQ-series + circuit-band validator; pre-earnings trim; 10% correlated-theme cap; conviction multipliers (Type I/II/III, Hot/Cold) locked at 1.0 until 100 live journaled trades. |
   | Closing ramp / close > last-30-min VWAP | Cash-only names: as the doc says. F&O names after 2026-08-03: a separate `auction_close` definition (`web/tools/auction.py`), never pooled with the old one. |
   | Short-side items | Long-only: used as vetoes or cash-raise signals only, never short orders. |
   | PILOT sleeve 4% @ 0.25× vs doc first-tranche caps | Keep the 4% sleeve; the doc's tranche cap applies inside it. |
   | LLM / VLM calls | EOD research window only (18:00–21:30), through owner-logged-in CLIs / keys. Never the owner's OpenRouter credits. Billing confirmed with the owner before the first run. |
4. **Doc §8 self-audit adopted as written:**
   - the router starts with 2 states (EXPANDING vs CHOPPY/DEFENSIVE), not 108 buckets;
   - Hurst is a secondary sensor only, paired with ADF;
   - the Kalman state re-initialises at earnings gaps and listings to the gap-day VWAP;
   - intraday Market Profile is deferred to the tablet companion (Grok app) and Dhan minute bars;
   - single-variable sprints.

## 1. Target architecture (what "polymorphic" means in SatMaps)

```
nightly bhavcopy/feeds ─► market_state.py ─► router state (EXPANDING | CHOPPY) + state vector
                                   │
stock features/footprint/structure ┼─► teacher engines (Manas · Umang · Sakata/Dalton · Chhirag)
                                   │      each = setups + native stop/exit + intended states
                                   ▼
                        polymorphic dispatcher: only setups whose intended state matches fire
                                   ▼
             decisions.json (lane = teacher:setup, intended_state, mechanism) ─► lanes (frozen paper)
                                   ▼
             survival layer (RC_t, caps, buffers, validators) ─► sizing (PILOT until gate)
                                   ▼
             companion bundle ─► tablet (Grok app) ─► journal ─► positions (nightly)
```

## 2. Workstreams → build-graph nodes (PE_*)

| Node | Scope (doc refs) | Files (owner) | Depends |
|---|---|---|---|
| **PE_STATE** | Market-state vector + 2-state router. Nifty 500 vs 200-SMA; 21-EMA cycle (2-close OFF, both variants R55/R81); 4-step post-FLUSH 20-EMA reclaim + day 4–6 stress test; phase label (flush / bounce / failed rally / rotation); breadth thrust and washout days; dispersion; group leadership and rotation; India VIX level + term-structure feed; FII/DII cash with streak length (history accrues forward); expiry-week and results-season flags; pairwise correlation; Hurst (20 lags) + ADF as secondary sensors. §4, §6 P1, §8.2, §8.5 S3, §7.5 | new `web/tools/market_state.py`; reads regime.py / build_monitor.py; new feeds `tools/feeds/india_vix.py` | — |
| **PE_FOOTPRINT** | HV1 / HVE / HVIPO; 50-day volume step-up; 20-day net accumulation/distribution delta per industry; red-vs-green VDU; Deliv_Z + Ticket_Z + close > AVG_PRICE (auction-aware); delivery-spike "day-2 confirm" state; freshness and stage (Weinstein / Minervini Stage-2 alignment, base count since ignition, conviction weights 1.25 / 0.75 / veto); MA touch-count decay; beach-ball-under-water; RS-new-high-before-price. §3, §6 P2, §8.5 S4 | `web/tools/footprint.py`, `web/tools/structure.py`, new `web/tools/stage.py` | — |
| **PE_SURVIVAL** | The full survival layer from §0.3 + 5% core-heat (BALANCED) / owner caps; stale-order 15:30 sweep and 08:55 token heartbeat (nightly checks + tablet). §4, §6 P4, §7.5, §8.3, §8.5 S5 | `web/tools/risk_profile.py`, `risk_limits.py`, `guardrails.py`, `build_setups.py` (card_size only), `snipes.py` (sizing only) | — |
| **PE_COMPANION** | `companion/companion_<session>.json` bundle + `companion_journal_<session>.jsonl` import into `design/data/positions/positions.json` (Grok tablet app contract: `design/handoffs/GROK_ANDROID_COMPANION_HANDOFF_2026-11-01.md` §3). | new `web/tools/companion.py`; refresh_all step | — |
| **PE_TEACHERS** | Four teacher engine classes + dispatcher. Each setup declares `teacher`, `intended_states`, `mechanism` (the counterparty / inefficiency), native stop and exit. New setups: Manas SVRO; Umang EP/PEAD (with the NSE intraday-results timestamp rule) + recursions/spurts; Sakata San-po with delivery contraction; Dalton 3-to-1 and one-timeframing (EOD proxy); flush-and-reclaim; Oops reversal; undercut & rally; Chhirag mother-child / WIB tree score; depth-to-duration; deep-base cheat; Launch Pad; quiet-base breakout; inside-week Friday. Existing 18 setup types mapped into classes, nothing deleted. §2, §6 P2, §7 | `web/tools/archetypes.py`, `build_setups.py` (setup defs), new `web/tools/teachers/` | PE_STATE, PE_FOOTPRINT |
| **PE_IPO** | Chhirag 5-class IPO taxonomy (flag/J-curve, shallow-narrow, shallow-wide, deep-wide market-adjusted VCP with cheat pocket, bottom carving > 40% veto) replacing the static depth rule; Pryzby initial-high breakout + fast-trim; lock-in markers. §2 T4, §8.5 S4 | `web/tools/build_ipo.py` | PE_FOOTPRINT |
| **PE_EXITS** | Polymorphic breakeven (+1R in CHOPPY, +2.5–3R in EXPANDING); per-stock MA-respect trail selector (R11); two-close 21-EMA variants R55 vs R81; 20%-above-5-EMA and 20–25% base-extension trims; 2× ADR stretch trim; regime-adaptive Kalman trail L_t − k√P with gap re-init; 2.5R vs 5R reward floor + ≤ 1.5% pivot-distance (late-chase flag). §4, §6 P3, §8.5 S1–S2 | `web/tools/archetypes.py` (exits), `copilot.py` (exit words), `build_clean_visual_previews.py:930` | PE_STATE |
| **PE_KALMAN** | 2D local-linear-trend Kalman with Myers-Tapley noise matching (N=10): velocity gate, residual-Z non-chasing gate [−0.5, +0.5], posterior-uncertainty sizing input, trail level; re-init on gaps and listings. §4, §8.2 | new `web/tools/kalman.py` | — |
| **PE_TESTKIT** | Dynamics-aware polymorphic test harness: conditioning on the state vector; event-time anchors; each setup tested only in its intended states; joint conditioning (state × stage × footprint × catalyst × liquidity); N_eff from autocorrelation; delisted symbols included; corporate-action adjustment check; residual-alpha regression vs Nifty + momentum factor; every trial logged (FDR); single-variable sprint runner (doc §8.5 S1–S5); forward-paper scoring as the primary verdict. §7.5, §8.3–8.5 | new `tools/testlab/polykit/` | PE_STATE, PE_TEACHERS |
| **PE_VLM** | Neuro-symbolic EOD pass: 3-pane chart card (weekly mother / daily child + Kalman bands + base boxes / volume + Deliv_Z); a strict JSON schema; 3-gate arbitration (Optimist / Pessimist / Accountant) + pre-mortem + counterparty / mechanism gate (no mechanism → Type I or veto); EOD window only. §5, §8.1 O3 | `web/tools/advisor_gemini.py`, `build_clean_visual_previews.py` | PE_TEACHERS, owner LLM login / billing |
| **PE_UI** | Surface it in the existing screens (no removals): router state + phase on TONIGHT/MARKET; teacher:setup + intended-state + mechanism on rows and cards; stage/freshness chips; IPO 5-class on IPO; survival-layer numbers on HOLDINGS/SETUPS; state vector in LAB. | `web/src` | PE_STATE, PE_TEACHERS, PE_IPO |

## 3. Waves

- **Wave A (parallel now; disjoint files):** PE_STATE, PE_FOOTPRINT, PE_SURVIVAL, PE_COMPANION, PE_KALMAN. Only PE_COMPANION edits `refresh_all.py`; the others expose functions, and the orchestrator wires them at the end of the wave.
- **Wave B:** PE_TEACHERS, PE_IPO, PE_EXITS (archetypes split: teachers = setup definitions, exits = exit functions; sequential within archetypes.py if needed), then PE_TESTKIT.
- **Wave C:** PE_UI, PE_VLM (after the owner's LLM login/billing), then the sprint runs S1–S5 via PE_TESTKIT with forward-paper scoring.

Every node: Haiku executes (owner rule); orchestrator verifies (tests, a real nightly, screenshots for UI); one MODEL_WORK_LOG line; no node touches files owned by a concurrent node.
