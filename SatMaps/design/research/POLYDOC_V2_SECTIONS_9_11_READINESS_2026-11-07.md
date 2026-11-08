# Polymorphic doc v2 (sections 9–11): readiness, agreement, and the de-rigidify plan (2026-11-07)

Source: `C:/Users/satta/OneDrive/Pictures/Polymorphic Trading Engine Architecture.md` (18,592 words). Sections 1–8 are identical in substance to the repo copy (`design/research/POLYMORPHIC_ENGINE_ARCHITECTURE_SOURCE_2026-11-01.md`, item ledger of 256 items dated 1 Nov). New: **§9 macro/micro mechanics + repos, §10 local RTX 3060 harness, §11 quant tier-list audit.** Every claim below was checked against code on 7 Nov (grep + file reads). Markers: Certain / Likely / Unverified.

## 0. Status (paused since 5 Nov 08:40)
- Nothing runs. R3 chop studies stopped mid-rerun; its 06:26 draft is **not accepted** (A5 +18.6R pooled, A1d −751R). Likely cause (from `studies_chop.py:1295–1305`): the trade path rescales adjusted bars by `close/adj_close` per bar while entry/stop stay in signal-day units, so a split or bonus inside the trade window inflates R by the split factor. R2's own sim (`sim.py:160`) does not have this problem.
- Nightly task disabled; forward paper not freezing. Re-enable: `schtasks /Change /TN SatMaps_Nightly /ENABLE`.
- Done and reviewed this wave: R0 regime history to 2010, R2 alpha engine, UX-P0 data fixes, TONIGHT decision strip (live, wired).
- Nothing committed since `7bf22498f`.

## 1. Do I agree with §9–11?
**Mostly yes, with four corrections.**

| Claim | Verdict | Why |
|---|---|---|
| §9.2 FII exit = carry compression + EM rebalancing + secondary-sell/primary-buy | **Agree (Certain on our data)** | matches `FLOW_MACRO_THESIS_2026-11-04.md`: FPI stakes rose in Lenskart/Meesho/Groww/Shadowfax while secondary cash sold; FII index-fut long share 13.9% → 10.1% |
| §9.2 re-entry trigger (b): FII long-short ratio 12–20% + DII absorbs 3–5 sessions → squeeze | **Agree, and it fired**: long share bottomed ~10–11%, covering began 27 Oct, Nifty50 +6.2%/1M while Smallcap250 −1.5% | this is hypothesis H2 in the thesis; now a live case |
| §9.2 (c) "+₹1,200–1,500 cr buy after a 10-day sell streak carries 3× the alpha" | **Unverified; treat as a test, not a fact** | no citation; FII/DII daily history in repo = 3 days. Needs the backfill first |
| §9.3 MF cash 3.5–4.2% deployed vs 5.5–6.8% defensive, ₹60–90k cr dry powder | **Agree on direction, numbers Likely** | web sources 5 Nov: industry cash ~3.98%, equity-scheme 4.59%, small-cap funds 13–16%. Doc's aggregate band is right; its per-fund spread is wider than it states |
| §9.3 DVWAP120 stealth accumulation (−5%…+3% of 120-day delivery VWAP, ATR10/50 ≤ 0.70, DELIV ≥ 65%, ticket expanding) | **Agree; best new idea in the doc** | a presence signal that is EOD-computable from bhav fields we already store. Not in code (grep: no `dvwap`/`cost_basis`) |
| §9.1 repos (myra, financeindia, NseKit-MCP, fii-dii-data, TradeLab) | **Partly** | NseKit-MCP and MrChartist already in my 4 Nov shortlist; myra's delivery-cost-basis = DVWAP120 above; financeindia's SLB engine is useful **as context only** (long-only). All 0–50 stars: port logic, never install blind |
| §10 local 9B/35B-A3B harness on an RTX 3060 | **Agree with the shape (funnel, 2-mode schedule, GTT, read-only risk gate); disagree on priority** | the harness is a consumer of edge, not a source. Today the deterministic funnel has 0 PROVEN lanes; an auditor over 10–15 finalists adds nothing until a lane carries evidence. Model names in §10.1 (Ornith-1.5-9B, Qwen-3.6, Strata) are Unverified; the pattern (≤10 GB Q8 9B with vision; sparse MoE for EOD) is sound |
| §10 "rigid scripts miss a 29% base when the cutoff is 28%" | **Stale**: `build_ipo.py` already uses the Chhirag 5-class taxonomy (SHALLOW_NARROW … BOTTOM_CARVING); the 28% rule is gone | this is the one place the doc under-credits the code |
| §11 tier list: OLS residual-α S, observable Markov S, PCA absorption A, GARCH A, HMM C, VAE/GAN D, options PDEs F | **Agree with every grade** | its sell-side-vs-cash-equity framing is the right correction to the viral image |
| §11 "Transformers S-tier for text/vision, D for raw bars" | **Agree** | matches the no-ML-ranker-until-N≥300 rule already in the EGE plan |

Net: the doc's macro/micro mechanics are consistent with what our own feeds showed on 4 Nov. Its one factual miss is the IPO 28% claim. Its one priority miss is putting the harness ahead of evidence.

## 2. Readiness: §9–11 items against code (7 Nov grep)
| # | Item | In code | Gap | Node |
|---|---|---|---|---|
| 9.2 | FII index-fut long share, 10-day trend | **Yes** (`decision_strip.py`, `participant_oi.py`, feed to 4 Nov) | history only from 2025-11 | AR_FLOW_BACKFILL |
| 9.2 | FII cash streak reversal (+₹1.2–1.5k cr after 10-day sell streak) | No (`market_state.py` has FII net only) | FII/DII daily history (3 rows) | AR_FLOW_BACKFILL |
| 9.2 | NSDL fortnightly sector flow (secondary vs primary) | No | feed | EGE_W2 |
| 9.2 | MSCI/FTSE inclusion window | Partial (`index_events.jsonl` feed exists) | not joined to candidates | EGE_W2 |
| 9.3 | MF cash-to-AUM (TREPS) | No | AMFI monthly parse | EGE_W2 (low priority) |
| 9.3 | **DVWAP120 + ATR10/50 ≤ 0.70 + DELIV ≥ 65% + ticket expanding** | No | new presence tell; bhav fields present | NEW: PRESENCE_DVWAP120 |
| 9.3 | Block-deal windows → absorption floor | Partial (A9 in R3 brief; deals feed) | untested | AR_R3_CHOP_STUDIES |
| 9.1 | SLB open positions / lending fee | Partial (`flow.py` has slb hooks, no feed) | feed; context only | EGE_W2 |
| 10 | Funnel (deterministic → 10–15 finalists) | **Yes** (setups funnel: 124 → 9 pass 4 gates) | — | — |
| 10 | 2-mode schedule (EOD exploratory / intraday sentinel) | Partial (nightly = EOD; no sentinel) | needs Dhan + intraday wave | EGE_W9 |
| 10 | GTT stops at broker + 08:50 token heartbeat | No (`grep gtt` → nothing) | Dhan re-auth (owner) | EGE_W9 |
| 10 | Read-only risk gate for any LLM | **Yes by construction** (`advisor_gemini.py` writes notes only; profile in `risk_profile.py`) | — | — |
| 10.3 | `satmaps_harness.py` | **No file** | build after a lane is PROMISING live | NEW: PE_LOCAL_HARNESS (deferred) |
| 11.1 | OLS residual α vs Nifty 500 + momentum factor | Partial (`polykit/factors.py`, R3 brief) | per-family column not yet reported | AR_R3_CHOP_STUDIES |
| 11.2 | Wedge/channel OLS fit (Pryzby 22–23) | No (`jlaw_edges` has pivots only) | detector | EGE_W3 (structure.py) |
| 11.2 | **Observable Markov transition matrix** over FLUSH/STRIKE/RECOVERY/NORMAL and Cold/Neutral/Hot | No (states exist in `regime.py`; no T_ij) | one function over `market_state_history_asof.jsonl` (3,900 rows) | NEW: REGIME_TRANSITION_TABLE |
| 11.2 | **PCA absorption ratio** (λ1/Σλ of the 20-day Nifty 500 correlation) | No (`market_state.py:504` uses mean pairwise corr of 200 names) | `np.linalg.eigh` on the matrix already built | NEW: PCA_ABSORPTION (fold into market_state) |
| 11.2 | GARCH(1,1) σ_t for VCP dry-up and stop buffer | No | small estimator; test as an axis | NEW: GARCH_VOL_AXIS |
| 11.1 | XGBoost ranker after N ≥ 380 | Deferred (EGE_W8) | — | EGE_W8 |

Score: of 19 items, 3 done, 6 partial, 10 missing. The missing ones that are cheap and testable now: DVWAP120, Markov transition table, PCA absorption, GARCH axis. All four are **axes or tells**, which fits the state-vector design; none is a gate.

## 3. "How do we move on from the rigid nature of the tool?"
The rigidity is real, and it is not the 28% cutoff any more. It sits in four places:

1. **Rules are booleans, not scores.** `build_setups.py` passes a stock through hard gates (turnover, tight base, daily swing, clear room: 124 → 9). A stock at 0.99 of a threshold is treated like one at 0.2. **Fix:** every gate emits a graded distance (z or percentile vs the stock's own normal) and the funnel ranks by a weighted sum; gates stay only for fillability (liquidity, circuit, series). This is the doc's "polymorphism" in practice.
2. **One router state for the whole market.** The strip already had to invent an "effective chop state" because the Nifty says EXPANDING while small/mid are in chop. **Fix:** the state vector is per stock, not per market: router × breadth lens × cap tier × the stock's own ER/Hurst. Lanes read their own row of the vector.
3. **Fixed lookbacks and fixed exits.** 21-EMA trails, +1.2R thirds, 20-day pivots everywhere. **Fix (the doc's §4 and §11):** per-stock MA respect (R11) first, then Kalman trail with gap re-init, GARCH-scaled stop buffer, and the three-way exit test in R3 picks by state. Exits become a function of state, not a constant.
4. **Static evidence words.** `evidence_cells.json` is hand-curated. **Fix:** R3/R4 write it, with the Markov transition table giving each lane its base rate of "state holds for the trade's horizon".

What stays rigid on purpose: risk caps, long-only, the no-trigger rule for macro, the evidence gate before ACT. The doc agrees (its §10 Trap 4).

**Order (after resume), each a single-variable sprint per §8.5:**
1. Fix the R3 sim scaling bug, rerun R3 with the residual-α column, DVWAP120 and GARCH as axes.
2. Markov transition table + PCA absorption into `market_state.py` (two small functions, both as-of; tests on the 3,900-row history).
3. Graded funnel (item 1 above) behind a flag; A/B in forward paper against the boolean funnel.
4. Per-stock state vector exposed to lanes and the strip.
5. R4 edge book → lanes → forward paper.
6. Local harness only once a lane is PROMISING live. Dhan GTT and the sentinel need the owner's re-auth.

## Caveats
- Code checks are grep-level (presence/absence), not line-by-line audits of each module.
- §9.2(c) alpha multiples and §10.1 model names are unverified by me.
- The R3 bug diagnosis is Likely, from reading the trade-path code; it is not reproduced yet.
