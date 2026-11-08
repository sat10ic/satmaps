# Feedback on "Architecting SatMaps as a Polymorphic, Multi-Regime Quantitative and Neuro-Symbolic Research Desk" (v2, §1–11)

Reviewer: SatMaps orchestrator, 2026-11-07. Basis: every claim checked against the repo (`web/tools`, `tools/research/alpha`), the 4–7 Nov studies, and our own feeds. Markers: **Certain** (checked in code or data) · **Likely** (consistent, not fully verified) · **Unverified**.

## 1. Verdict in five lines
1. The architecture is right and it is already the backbone of SatMaps: four teacher engines routed by state, presence from bhav fields, non-ergodic sizing, ablation sprints. Most of §1–8 is in code; §9–11 is the new work.
2. Where the doc is strongest: the diagnosis of rigidity (§1), the NSE presence math (§3), the non-ergodic sizing (§4), the FII/DII mechanics (§9.2–9.3), and the tier-list correction (§11).
3. Where it is wrong or stale: the "28% IPO cutoff" example, the FII/DII trading protocol as a trigger, Dalton's 94% figure, the 0.5% flat risk as a rule, and the harness-first ordering.
4. Where it is unverified: the "3× alpha" streak-reversal claim, the TREPS band as a hard number, local model names, several teacher attributions marked "Unverified" in its own §8.4.
5. What SatMaps adds that the doc does not have: the L0–L7 state vector stamped on every study row, forward paper as the only judge, verdict words instead of gates, and the measured 2026 flow picture.

## 2. Section by section

### §1 Pathology of deterministic rule clusters: AGREE
- Certain: our funnel is exactly this (124 stocks → 9 pass four boolean gates). Chop-year tests of 164 setup/filter/exit cells found none positive with confidence; breakout chasing −0.14R in chop. The doc's diagnosis matches the data.
- Disagree on the fix's framing: "polymorphism" is not more rule branches per state. It is **graded distances instead of booleans** plus a **per-stock state vector**. Adding state-specific thresholds without grading just multiplies cliffs. Added as `FUNNEL_GRADED` (graph).

### §2 Four teachers as engine modules: AGREE, built
- Certain: `web/tools/teachers/` (Manas, Umang, Sakata/Dalton, Chhirag), dispatcher, lane ledgers. The Chhirag IPO 5-class taxonomy is in `build_ipo.classify_ipo_base` (J_CURVE, IPO_FLAG, SHALLOW_NARROW, SHALLOW_WIDE, DEEP_WIDE, BOTTOM_CARVING).
- Correction: the doc's own §10 still cites a hard-coded 28% depth cutoff as the example of rigidity. That rule is gone. The remaining rigidity is elsewhere (§5 below).
- Evidence so far, with verdict words: IPO SHALLOW_NARROW is **PROMISING-IN-STATE** in both CHOPPY (+0.68 ADR vs random at D20, n 183) and EXPANDING (+1.12, n 93); Sakata Stage-2 pivot PROMISING in EXPANDING (+0.55, n 561); EP gap 8–12% PROMISING in CHOPPY (D20 +3.9%, 59% win, n 63). Manas MA-pullback and Umang recursion rows are UNTESTED in a multi-state study until R3 lands.
- Unverified in the doc: Dalton's 94% "3-to-1 day" continuation is from one 1986–87 US T-bond sample (the doc says so in §8.1). We treat it as a hypothesis, not a parameter.

### §3 Institutional presence on NSE: AGREE, mostly built, two additions
- Certain in code (`footprint.py`, `structure.py`, `registry.py`): Deliv_Z, Ticket_Z, close > AVG_PRICE, HV1/HVE/HVIPO, volume step-up, acc/dist delta, "wait for day 2" (the day-1 Presence entry tested at −0.07R; it is a WATCH list, never an entry).
- Agree and adding: **DVWAP120** (120-day delivery-weighted VWAP cost basis, §9.3) as a presence tell. Not in code; node `PRESENCE_DVWAP120`.
- Disagree: the **FII/DII cash-flow protocol** (§3, "prioritise top-3 sectors when FII > +₹1,500 cr; halve size under the DII cushion; VIX veto") is a trigger. Your own 8 Oct doc shows why that fails: flow data lags price by 2–3 sessions, so the valve turns green on day 4 of a 4-day spurt. SatMaps uses every macro/flow quantity as a **conditioning axis** in studies and as context on screen, never as a gate or a size rule. The decision strip says "context, not a trigger" for this reason.
- Intraday session-volume staircase and lunch anomaly: agree, deferred (the doc's own Override 1); needs Dhan minute bars (owner re-auth).

### §4 Kalman, Hurst, non-ergodic sizing: AGREE with the doc's own §8.2 caveats
- Certain: `kalman.py` exists and is used in archetypes exits; Hurst and mean pairwise correlation are in `market_state.py`. The router is already the 2-mode form the doc's Override 2 asks for.
- Agree: Hurst never a standalone gate (linear-drift paradox); Kalman re-initialised on gap days; per-stock MA respect (R11) first. All three are in the R3 brief as exit variants, chosen by state, not in advance.
- Non-ergodic sizing (RC_t = RC_0 + YTD P&L, quarter-Kelly with haircuts, Cold/Neutral/Hot): agree; partially in `tools/lab_overlays.py` and the survival scaler. Being tested as portfolio variants in R3.
- Disagree: the 0.5% flat risk "until N ≥ 100 live trades" conflicts with the owner's ULTRA_HIGH decision (2% / 12% heat / 8 positions). The owner's decision stands; the doc's version is reported next to it as a comparison, not a rule.

### §5 Neuro-symbolic VLM: AGREE on the gate, DISAGREE on timing
- Agree: LLM/VLM calls only in the EOD window; read-only risk; veto/downgrade only. `advisor_gemini.py` already writes notes only, and no model can touch `risk_profile.py` or lanes.
- Disagree: the doc puts the VLM chart audit in the first MVP. With 0 PROVEN lanes, an auditor over 10–15 finalists adds nothing measurable. Our rule: a model audits a lane only once the lane carries evidence it can be audited against. `PE_VLM` stays TODO behind R4.

### §6–7 Roadmap and the 655-rule inventory: AGREE, ledgered
- Certain: the rule inventory was ingested on 1 Nov as a 256-item ledger (`design/POLYMORPHIC_DOC_ITEM_LEDGER_2026-11-01.md`): BUILT 5, PARTIAL 64, MISSING 100, UNPROVEN-1D 40, DEFER 37, conflicts 10. Every item maps to a build-graph node. No item was dropped by a test.
- The doc's Phases 1–4 map to graph nodes; the single-variable sprint order (§8.5) is what R3 follows: exits → entry → regime → presence/IPO → sizing.

### §8 Self-audit: AGREE throughout; it is the best section
- Override 1 (defer intraday), Override 2 (two macro modes, flat sizing until N ≥ 100; the 108-bucket starvation trap with ~380 trades needed to tell 55% from 50%), Override 3 (LLMs EOD only): all adopted.
- §8.2 Kalman gap trap and Hurst paradox: adopted (above).
- §8.3 NSE realities: circuit/T2T caps (in sizing), residual alpha vs momentum factor (R3 column), 75-minute bars (deferred with intraday), wait-for-day-2 (in presence), round-number stop shading (TODO), survivorship (bhav store includes delisted names; 4,401 symbols), token heartbeat and GTT sweep (needs Dhan).
- §8.4 is honest about its own extraction limits (six manuals read as binary; Dalton pages missing). We rely on the teacher ledgers in `design/research/teachers/` instead of the doc's reconstruction where they disagree.

### §9 Macro/micro mechanics and repos: AGREE on mechanics; test the numbers
- §9.2 Certain on our data: FII index-futures long share fell 13.9% → 10.1% (Nov-25 to Oct-26), covering began 27 Oct, cash followed (+₹17.7k cr over 3 sessions), Nifty 50 +6.2% vs Smallcap 250 −1.5% over one month. The "secondary sell / primary buy" rotation is visible in our shareholding feed (FPI stakes up in Lenskart, Meesho, Groww, Shadowfax, Eternal). The re-entry trigger (b) in the doc fired in late October.
- §9.2(c) "+₹1,200–1,500 cr after a 10-day sell streak carries 3× the alpha": **Unverified**, no citation, and our FII/DII daily history is 3 rows. Registered as a hypothesis for after the backfill (`AR_FLOW_BACKFILL`).
- §9.3 DII mechanics: agree on direction; the TREPS 3.5–6.8% band is Likely (industry ~4.0%, equity schemes ~4.6% in September; small-cap funds 13–16%). The doc's aggregate framing hides the split: large caps and block supply are being absorbed, small caps are not. SatMaps shows this as "DII accumulating large caps, holding cash in small caps".
- §9.1 repos: two (NseKit-MCP, MrChartist) were already on our 4 Nov shortlist; myra's delivery cost basis is DVWAP120; financeindia's SLB is context only (long-only). All are 0–50 stars: logic is ported into `tools/feeds`, nothing is installed.

### §10 Local RTX 3060 harness: AGREE on shape, DISAGREE on priority
- Agree: funnel to 10–15 finalists (exists), EOD exploratory / intraday sentinel split, GTT stops at the broker, read-only one-way risk gate. These are the right constraints for any model we attach.
- Disagree: build order. The harness is a consumer of edge. Until a lane is PROMISING on live paper there is nothing for it to audit, and a local 9B model's confident chart commentary is the "persuasive hallucination" the doc's own Trap 4 warns about. Parked as `PE_LOCAL_HARNESS`, dependency R4 edge book.
- Unverified: model names (Ornith-1.5-9B, Qwen-3.6 9B, Strata). The pattern (≤10 GB Q8 9B with vision for sentinel; sparse MoE for EOD) is sound; names will be checked when the node is unparked.
- Sentinel mode and GTT need the owner's Dhan re-authentication; nothing in that path can be built by an agent.

### §11 Quant tier list: AGREE with every grade; three cheap additions
- OLS residual α vs Nifty 500 + momentum factor (S): adding as a per-family column in R3. If α ≤ 0, the family is relabelled "momentum beta", never "REJECTED".
- Observable Markov transition matrix (S) over router × phase and Cold/Neutral/Hot: adding (`REGIME_TRANSITION_TABLE`, DeepSeek job running). Each lane gets "P(state holds for the trade horizon)" on the strip.
- PCA absorption ratio (A) λ1/Σλ from the correlation matrix `market_state` already builds: adding (`PCA_ABSORPTION`, same job). Tested as an axis ("do breakouts fail when PC1 share > 55%?"), never a gate.
- GARCH(1,1) (A) as a VCP dry-up axis and stop-buffer scaler: adding (`GARCH_VOL_AXIS`), axis only.
- HMM (C), VAE/GAN (D), options PDEs (F): agree, not built. XGBoost ranker: deferred until N ≥ 380 (`EGE_W8`).
- Wedge/channel OLS fit (Pryzby 22–23): not in code; goes to the structure detectors wave (`EGE_W3`).

## 3. What SatMaps already does that the doc should adopt
1. **State vector on every row.** L0 global liquidity → L1 India macro → L2 flows/positioning → L3 breadth/cap tier → L4 sector → L5 sponsorship/lifecycle → L6 setup → L7 execution. Every study row and every lane decision is stamped with it. The doc routes by market state only; the per-stock layers (L5 sponsorship: FPI/MF QoQ, block buyer, delivery z) are where the 2026 edge showed up.
2. **Verdict words, not gates.** PROMISING-IN-STATE / WEAK-IN-STATE / UNPROVEN / INSUFFICIENT-N / CONTRADICTED; "REJECTED" does not exist. A pooled ≈0 is UNPROVEN until the conditional cells with adequate N say otherwise.
3. **Forward paper is the only judge.** Frozen pre-09:15 lane decisions, matched random controls with identical mechanics, BH-FDR across variants. History studies rank hypotheses; they never promote a lane to ACT.
4. **Tail-aware metrics.** Expectancy, payoff, top-5%-trade share, drawdown per episode. Practitioner benchmarks: Luk payoff 8.0×, Qullamaggie 9.1×, ours 2.2–2.5× so far. The gap is stop placement and holding winners, which the doc's §4 exits address; R3 tests the doc's chop-harvest exit against Luk's trim-15%/trail-85% and the rule of thirds, by state.
5. **Macro never triggers.** Every §3/§9 flow rule is an axis or a context line. The decision strip states the holistic market read in one sentence and then lists lanes with evidence words; it contains no blue (ACT) because nothing is PROVEN.

## 4. What is being added, and how (graph nodes, 7 Nov)
| Node | From doc § | How |
|---|---|---|
| AR_R3_CHOP_STUDIES (rerun) | §4, §8.5, §11 | fix the sim scale bug (2022 extremes), rerun across chop episodes 2011–2026 with residual-α column, three-way exits by state, teacher rows, IPO 5-class rows, portfolio at 1% and ULTRA_HIGH |
| REGIME_TRANSITION_TABLE | §11.2 | `regime_dynamics.py`: T_ij full/rolling/per episode, run lengths, P(state holds 5/10/20d); strip shows the base rate per lane |
| PCA_ABSORPTION | §11.2 | same module: λ1/Σλ per session back to 2011; compared with the stored mean pairwise correlation; axis in R3 |
| GARCH_VOL_AXIS | §11.2 | panel column; VCP dry-up axis; stop-buffer scaler tested, not imposed |
| PRESENCE_DVWAP120 | §9.3 | footprint feature + chip; axis in R3 |
| FUNNEL_GRADED | §1 | graded gate distances, weighted rank, booleans only for fillability; behind a flag, A/B in forward paper |
| AR_FLOW_BACKFILL | §9.2 | participant OI to ~2012, FII/DII daily to 2010, FRED US10Y/INR/Brent; then test §9.2(c) |
| UX_P1_FLOW_PANEL | §9 | MARKET panel: FII futures long-% with bottom decile shaded, FII vs DII 20-day bars, Nifty50−Smallcap250 spread, MF/Ins block strip; "context, not a trigger" |
| PE_LOCAL_HARNESS | §10 | parked until a lane is PROMISING live; read-only tools, EOD only, veto/downgrade only |

Not added: FII/DII cash-flow as a trigger or size rule; the 0.5% flat risk as a rule; HMM; generative models; options math.

## 5. Open questions back to the author
1. §9.2(c): source and sample for "3× the alpha" on streak reversal.
2. §9.3: are the TREPS bands from AMFI aggregates or a sample of schemes, and over which years?
3. §10.1: which of the named models have you run with tool-calling on a 3060, and at what tokens/s?
4. §3: the FII protocol's ±₹1,500 cr noise band: fitted on which period? Our 4 Nov data has single days of −₹12.9k cr and +₹7.3k cr; the band may be a 2019–2023 artefact.
5. §7.3: the missing Dalton pages (121–171, 191–216) cover the multi-day bracket rules; can they be re-extracted?
