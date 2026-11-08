# Router and breadth replication of Gemini's polymorphic study, 2026-11-01

Attribution-ID: attr-satmaps-router-repl-20261101-001
Node: RB_ROUTER_REPL. Status: **EXPLORATORY**, not a registry input; no result here is labelled with the top evidence grade.

Script drift after pre-registration: Unverified (the prereg records no script hash; the script mtime 01:56:56 was 33 s before the 01:57 results, per the final audit; current sha256 `868d30e84c37`). The 2026-11-01 M3 guard now refuses runs until a new registered version records a script hash.
Pre-registered before any outcome of this replication was computed: protocol sha256 `99950dace483f8d11d8125d6e7fb6a37b3ba6924ba43a8f4c9785459edbdf3fb`, prereg file sha256 `de8f169ab978519eb68a344dae3a7c5a125d7bf78dfce04dda394fe1b0d1493a` (`design/data/router_repl/prereg.json`; the runner refuses without it). Purge 10 sessions. Costs are the studies' own (`snipe_ledger.tier_costs`, inside every net R). Gemini's file and ours were imported, never edited. Numbers: `design/data/router_repl/results.json`. Code: `tools/testlab/study_router_repl.py`, tests `tools/testlab/test_study_router_repl.py`.

## 1. Answer

**Claim 1, the router: ABSTENTION ONLY** (the pre-registered label). The number reproduces, the lift is real against E2_X5, but none of it is routing skill.
- Re-run of Gemini's code as-is: +0.1007R [+0.0395, +0.1588], n = 6,460 (stored: +0.1002R [+0.0394, +0.1593], n = 6,462). Reproduced within the 0.005 tolerance.
- Against a router that ignores features and uses the same action mix (73% E3_X4, 18% E1_X5, 4% E2_X5, 4% E2_X6), the router's skill is **+0.003R [-0.011, +0.017]** (ADR units +0.001 [-0.014, +0.017]). A blind mix earns +0.098R of the +0.101R.
- The router is worse than the simplest fixed rules scored the same way: always E3_X4 beats it (router minus it -0.017R [-0.034, +0.0005]), and skip-all beats it (-0.033R [-0.061, -0.004]). Its own signal-level mean is -0.0325R [-0.0615, -0.0024].
- "Abstention" in the narrow sense is not the main source. 66.6% of events are routed to an action that did not fill, but the E2_X5 R they avoided is only **+0.014R** per signal (those are average events, E2_X5 mean -0.02R). The bulk, **+0.088R**, is fill selection by the E3 limit (filled only on dips). Genuine per-trade exit improvement (E2_X6 vs E2_X5) is **-0.001R**.

**Claim 2, breadth: ARTIFACT OF IMPORTANCE METHOD.** Split counts rank breadth first in both feature sets; held-out tests do not support it.
- Split counts reproduce Gemini: breadth_sma50 #1, breadth_ema21 #2, mkt_dispersion #4, breadth_thrust_5d #8 of 44 (Gemini set); breadth50 #3 of 92 (our set).
- A random AR(1) series that is unrelated to every outcome is **#1 of 47** by split count and gain on Gemini's set (353 splits vs 212 for breadth_sma50 in the same model) and **#1 of 95** on ours (865 vs 658 for breadth50). A lagged copy of real breadth that cannot carry information ranks #5 (615 splits vs 658 for the real column).
- Permutation (whole dates permuted, OOS): breadth group delta log-loss -0.0011 [-0.0104, +0.0082] (Gemini set) and +0.0002 [-0.0065, +0.0077] (our set).
- Drop-group ablation: removing breadth does not hurt on either set (without-minus-with log-loss -0.004 [-0.012, +0.004] and -0.003 [-0.013, +0.007]); removing breadth proper (EMA21, SMA50, thrust, NH-NL) *improves* Gemini-set OOS log-loss by 0.010 [0.001, 0.020].
- As a cell axis on FIXED_E2_X5: LOW / MID / HIGH tercile of breadth_sma50 = -0.139 / -0.233 / -0.073R; High minus Low +0.066R, block-bootstrap CI [-0.513, +0.350], halves +0.18 / -0.10. No axis effect.

**What to adopt from Gemini** is in section 6: the E3 limit-entry finding and the signal-level (non-fill = 0) scoring are real and useful; the router and the breadth ranking are not.

## 2. Reproduction (done first, under Gemini's own prereg)

| | stored results.json | as-is re-run (`SPA.run_study`, single-threaded LightGBM only) | this script (rebuilt events) |
|---|---|---|---|
| candidate events | 9,257 | 9,253 | 9,253 |
| OOS events (ALL tier) | 6,462 | 6,460 | 6,460 |
| ROUTED_ALL4 minus FIXED_E2_X5 | +0.1002R [+0.0394, +0.1593] | +0.1007R [+0.0411, +0.1595] | +0.1007R [+0.0411, +0.1595] (Gemini's own CI call) |
| % switched from E2_X5 | 96.3 | 95.7 | 95.7 |
| FIXED_E2_X5 mean R | -0.1335 | -0.1332 | -0.1332 |

- The as-is re-run and this script's rebuild agree to every printed digit. The stored file differs by 4 events: Likely an input (calendar, theme or feed file) changed after the stored run. Unverified: which one.
- That drift moves the Q75 tier a lot (routing delta +0.0524 stored, +0.0808 re-run; n 1,044 vs 1,067), so tier-level router numbers are fragile; the full-pool number is stable.
- Single-threaded LightGBM was used because the default thread pool made ~10^5 single-row predictions about 100x slower on the busy machine; the models are `deterministic=True`, and the output matches the stored number, which is the check.

## 3. Claim 1: where the +0.10R comes from

Scoring is Gemini's: per signal, a non-fill scores 0; E2_X5 always fills. R units, with ADR units beside (R denominators differ by action: E3 risk is 1.0 ADR, E1 and E2 use the tight stop, so ADR is the comparable unit).

### 3.1 Decomposition of router minus FIXED_E2_X5 (exact: delta = a + b + c)

| part | meaning | actual R (CI) | blind same-mix R | skill R (CI) | actual ADR | skill ADR (CI) |
|---|---|---|---|---|---|---|
| a. abstention | routed action did not fill; contribution = E2_X5 R avoided | +0.0138 [-0.044, +0.065] | +0.0070 | +0.0067 [-0.009, +0.025] | +0.0058 | +0.0035 [-0.011, +0.020] |
| b. fill selection | routed to E1_X5 / E3_X4 and filled; trade R minus E2_X5 R, same event | **+0.0880** [+0.061, +0.114] | +0.0910 | -0.0030 [-0.019, +0.012] | +0.0805 | -0.0014 [-0.017, +0.012] |
| c. per-trade exit | routed to E2_X6; same entry, stop, fill | -0.0011 [-0.005, +0.003] | -0.0002 | -0.0009 [-0.005, +0.003] | -0.0012 | -0.0010 [-0.004, +0.002] |
| **total lift** | | **+0.1007** [+0.038, +0.160] | +0.0979 | **+0.0028** [-0.011, +0.017] | +0.0851 [+0.024, +0.141] | +0.0011 [-0.014, +0.017] |

Halves (R): lift +0.037 / +0.151; skill +0.005 / +0.001. CIs are the wider of date- and stock-clustered 95% bootstrap (2,000 resamples). "Blind same-mix" is the expected contribution of a router that draws each action independently of the features with the router's own action frequencies.

### 3.2 What the router actually does

| routed action | share | fill rate (router / unconditional) | router mean per filled trade | E2_X5 on the same filled events | paired lift on filled | router mean per signal |
|---|---|---|---|---|---|---|
| E3_X4 (limit c - 0.75 ADR) | 73.4% | 22.5% / 22.5% | -0.075R | -0.779R | +0.704R | -0.017R |
| E1_X5 (buy-stop above high) | 18.5% | 47.6% / 56.9% | -0.110R | +0.210R | -0.320R | -0.052R |
| E2_X5 | 4.3% | 100% | -0.010R | | 0 | -0.010R |
| E2_X6 | 3.8% | 100% | -0.263R | -0.233R | -0.029R | -0.263R |

- E3 fills only after a dip of 0.75 ADR; the events where that happens are the ones where buying at the close (E2_X5) loses most (-0.78R). That is why the paired lift is huge (+0.70R) and why it tells you nothing about routing: the unconditional E3 paired lift (+0.707R) is the same as the router's (+0.704R).
- The router's fill rate on E3 equals the unconditional fill rate (22.5% vs 22.5%): it has no information about which events will dip.
- Blind abstention at the router's rate would have avoided +0.089R per signal; the router avoided +0.014R. E3's non-fills are not a loss filter, they are days that did not dip, and E2_X5 on those days averages -0.02R.

### 3.3 Lift per signal and per FILLED trade

| | R units | ADR units |
|---|---|---|
| router, mean per signal (non-fill = 0) | -0.0325 [-0.0615, -0.0024]; halves -0.008 / -0.052 | -0.0346 [-0.0658, -0.0058]; halves -0.009 / -0.055 |
| FIXED_E2_X5, mean per signal (= per trade) | -0.1332 [-0.2117, -0.0574] | -0.1197 [-0.1908, -0.0411] |
| **lift per signal** | **+0.1007 [+0.0383, +0.1603]**; halves +0.037 / +0.151 | +0.0851 [+0.0235, +0.1414]; halves +0.032 / +0.128 |
| filled trades (share of signals) | 2,156 (33.4%) | same |
| router, mean per FILLED trade | -0.0974 [-0.1828, -0.0161]; halves -0.026 / -0.145 | -0.1038 [-0.1867, -0.0254] |
| **lift per filled trade** (router per-trade minus E2_X5 per-trade, unpaired) | **+0.0358 [-0.0254, +0.1005]** | +0.0159 [-0.0497, +0.0817] |
| paired lift on the filled events (router trade minus E2_X5 on the same event) | +0.2604 [+0.181, +0.344] (selection, see 3.2) | +0.2375 [+0.167, +0.315] |

Per filled trade the improvement is +0.036R and not distinguishable from 0; the router's filled trades still lose -0.097R each after costs.

### 3.4 Fixed baselines, same scoring (R units; ADR units agree in sign)

| rule | mean per signal [CI95] | fill rate | mean per filled trade | router minus it [CI95] | it minus E2_X5 [CI95] |
|---|---|---|---|---|---|
| always E1_X5 | -0.0680 [-0.1138, -0.0244] | 56.9% | -0.1196 | +0.0355 [+0.0018, +0.0703] | +0.0652 [+0.0206, +0.1111] |
| always E2_X5 | -0.1332 [-0.2126, -0.0570] | 100% | -0.1332 | +0.1007 [+0.0394, +0.1573] | |
| always E2_X6 | -0.1376 [-0.2250, -0.0547] | 100% | -0.1376 | +0.1051 [+0.0311, +0.1720] | -0.0044 [-0.036, +0.025] |
| **always E3_X4** | **-0.0160 [-0.0424, +0.0085]** | 22.5% | -0.0713 [-0.169, +0.040] | **-0.0165 [-0.0343, +0.0005]** | **+0.1172 [+0.0473, +0.1811]** (ADR +0.1035 [+0.037, +0.171]) |
| skip all | 0 | 0% | | -0.0325 [-0.0611, -0.0039] | +0.1332 [+0.060, +0.213] |

One fixed rule, "always place the E3 limit", delivers 116% of the router's lift with no model. Router vs always-E3 is negative in both halves (-0.004 / -0.026 R).

### 3.5 Verdict logic (pre-registered)

| test | result |
|---|---|
| reproduced (within 0.005 and CI-low > 0) | yes |
| skill beyond blind mix, CI-low > 0 in R and ADR, both halves > 0 | **no** (CI-low -0.011 / -0.014) |
| router beats every fixed baseline (R, CI-low > 0) | no (fails vs always E3_X4 and skip-all) |
| **verdict** | **ABSTENTION ONLY** |

The label covers the broad sense of abstention (the router does not trade 67% of signals); in the narrow sense, abstention is worth only +0.014R. The accurate one-line reading is: the lift is an execution-mix effect from a limit-order entry that fills on 22% of signals, not routing skill.
- Exclude-auction rerun of the headline: +0.0947R [+0.0273, +0.1558], n = 6,223. Same conclusion.

## 4. Claim 2: breadth, one harness, two feature sets

Harness: purged walk-forward by date blocks (Gemini set: 20-session blocks from window-session 80, 8 blocks, 6,460 test events on 160 dates, target E2_X5 net R; our set: the 8 test months Feb to Sep 2026, 139,956 test rows on 164 dates, target T15 net R). LightGBM classifier for win = (net R > 0) gives OOS log-loss; a LightGBM regressor on net R gives the top-K per date. 80 trees, each study's own tree shape. Permutation: whole dates permuted for date-level groups, 3 repeats; 30 random 4-feature groups as the null. CIs: date-block bootstrap, 2,000 resamples.

Reference: constant training-fold win rate gives log-loss 0.6957 (Gemini set) and 0.6765 (ours); the models score 0.7131 and 0.6802. **Neither model beats a constant on probability quality out of sample**, and the top-5 per date earns -0.128R [-0.227, -0.027] (Gemini set) and -0.034R [-0.126, +0.057] (ours). This matches the payoff study (K5 -0.023R). Importances of a model with no OOS skill are descriptive at best.

### 4.1 Split-count versus permutation (Gemini set / our set)

| | split rank (of 44 / 92) | gain rank | OOS permutation delta log-loss, date-level [CI95] | row-level [CI95] | ablation: log-loss without minus with [CI95] | top-5 R with minus without [CI95] |
|---|---|---|---|---|---|---|
| **Gemini: breadth_primary** (EMA21, SMA50, thrust, dispersion) | 2 / 1 / 8 / 4 | 2 / 1 / 6 / 4 | **-0.0011 [-0.0104, +0.0082]** | +0.0049 [-0.0011, +0.0111] | -0.0038 [-0.0118, +0.0041] | +0.004 [-0.055, +0.063] |
| Gemini: breadth proper (EMA21, SMA50, thrust, NH-NL) | | | +0.0021 [-0.0076, +0.0117] | +0.0045 [-0.0019, +0.0116] | **-0.0103 [-0.0204, -0.0008]** (removal helps) | -0.009 [-0.068, +0.052] |
| Gemini: all 8 market-level columns | | | +0.0010 [-0.0068, +0.0094] | | -0.0082 [-0.0153, -0.0008] (removal helps) | +0.023 [-0.040, +0.088] |
| **Ours: breadth group** (breadth50, slope10, ad_ratio, ad_z) | 3 / 5 / 15 / 9 | 3 / 5 / 10 / 7 | **+0.0002 [-0.0065, +0.0077]** | +0.0014 [-0.0060, +0.0104] | -0.0026 [-0.0126, +0.0074] | -0.017 [-0.100, +0.063] |
| Ours: breadth + theme + sub-theme | | | | | -0.0034 [-0.0131, +0.0068] | -0.008 [-0.093, +0.080] |
| Ours: breadth + regime | | | +0.0013 [-0.0071, +0.0088] | | +0.0047 [-0.0038, +0.0134] | +0.012 [-0.088, +0.116] |
| random same-size groups (null, 30 permutation / 6 and 4 ablation) | | | -0.0015 to +0.0017 (G); -0.0004 to +0.0008 (P) | | -0.0023 to +0.0010 (G); -0.0024 to +0.0064 (P) | |

- Row-level permutation puts the breadth group above all 30 random groups on both sets (G +0.0049 vs null max +0.0017; P +0.0014 vs +0.0008): the fitted trees do use breadth. But the point estimates are small, every CI includes 0, and date-level permutation, which keeps each date's breadth vector intact, shows nothing. Ablation says the use does not generalise.
- Our payoff-study result stands: breadth is <= 0 by permutation on our features, and the same is now true on Gemini's features under a harness that is identical for both.
- The one CI-low > 0 among the single-column permutation checks in the placebo-augmented models is real `breadth_thrust_5d` in Gemini's model (+0.0034 [+0.00003, +0.0086]); it is 1 of 7 unadjusted checks, borderline, and the group-level result above is unchanged. Treated as noise.

### 4.2 Why split counts mislead (placebo columns, one extra fit per block)

| column added or real | Gemini set: split count (rank of 47) | permutation delta LL | our set: split count (rank of 95) | permutation delta LL |
|---|---|---|---|---|
| AR(1) series, phi 0.97, unrelated to outcomes | **353 (1)** | +0.0048 [-0.0007, +0.0113] | **865 (1)** | -0.0012 [-0.0042, +0.0019] |
| real breadth_sma50 / breadth50 | 212 (3) | -0.0003 [-0.0032, +0.0025] | 658 (3) | +0.0056 [-0.0011, +0.0142] |
| real breadth_ema21 / ad_z | 196 (5) | +0.0035 [-0.0031, +0.0108] | 163 (14) | +0.0001 [-0.0016, +0.0017] |
| breadth_sma50 / breadth50 shifted 97 sessions (placebo) | 131 (12) | -0.0004 [-0.0014, +0.0005] | 615 (5) | +0.0001 [-0.0039, +0.0039] |
| breadth_ema21 / ad_z shifted 53 sessions (placebo) | 118 (13) | -0.0007 [-0.0045, +0.0033] | 351 (8) | +0.0003 [-0.0011, +0.0018] |

A smooth, continuous series that is constant within a date offers many candidate split points and lets trees memorise date regimes; counts of splits therefore track the column's shape, not its use. A series that carries no information beats every real column on both sets. This, not any market fact, is the most likely source of the "breadth ranks first" reading. One placebo realisation per set; Unverified: how stable the ranks are across seeds.

### 4.3 Breadth as a cell axis on FIXED_E2_X5 (Gemini set, 6,460 OOS events; cut points use only sessions before the event)

| tercile of breadth_sma50 | n (sessions) | mean net R [two-way CI95] | mean ADR [CI95] | win % | halves R |
|---|---|---|---|---|---|
| LOW | 1,140 (36) | -0.139 [-0.373, +0.111] | -0.135 [-0.383, +0.123] | 45.6 | -0.163 / -0.120 |
| MID | 1,951 (47) | -0.233 [-0.393, -0.107] | -0.218 [-0.355, -0.088] | 42.0 | -0.390 / -0.209 |
| HIGH | 3,369 (77) | -0.073 [-0.155, +0.005] | -0.058 [-0.132, +0.016] | 49.5 | +0.011 / -0.188 |
| High minus Low | | +0.066 [-0.513, +0.350] (10-session block bootstrap) | +0.077 [-0.499, +0.391] | | +0.185 / -0.102 |

Non-monotone (MID worst), CI includes 0 by a wide margin, sign flips between halves. Supplementary, our T15 pool with fold-train cut points: LOW -0.145, MID -0.301, HIGH -0.118R; spread +0.028 [-0.536, +0.349], halves +0.040 / -0.082. Same shape (MID worst), also not distinguishable from 0; with 31 / 39 / 94 sessions in the terciles the effective sample is a few dozen regimes, which is the real limit on any breadth conclusion in a 250-session window.

### 4.4 Verdict logic (pre-registered)

| test | result |
|---|---|
| RF on Gemini set: date-level permutation CI-low > 0 and ablation CI-low > 0 and top-5 not worse | no / no |
| RF on our set | no / no |
| AX: High-minus-Low CI excludes 0 in R and ADR, same sign in both halves | no |
| split counts put >= 3 of Gemini's 4 breadth columns in the top 8 | yes (4 of 4) |
| **verdict** | **ARTIFACT OF IMPORTANCE METHOD** |

## 5. Not shown, and what would change the verdicts

- Not shown: that breadth is useless. It means no held-out evidence in one 250-session window with a model that has no OOS skill. A breadth effect that exists but is smaller than a few hundredths of log-loss would not be visible here.
- A router would change the verdict if it showed skill beyond the blind mix on a longer, frozen forward sample, in R and ADR, beating always-E3 and skip-all.
- Breadth as an axis would need a monotone pattern across terciles that holds in both halves and across more regimes.

## 6. What we adopt from Gemini

Taken seriously, the following are real:
1. **Signal-level scoring of entry types (non-fill = 0, in ADR units too).** It is the right way to compare a buy-stop, a limit and a market entry; adopt as the standard for every entry-type comparison. Gemini's insistence that E1/E3 not be "flattered by fill-conditioning" was correct.
2. **The E3 limit finding.** Always placing a limit at close - 0.75 ADR beats buying at the close by +0.117R [+0.047, +0.181] (ADR +0.104 [+0.037, +0.171]) per signal on the same events, and beats a buy-stop above the high by about +0.05R. That is a genuine execution result, not a model result. Caveats: the E3 filled trades still lose (-0.071R per filled trade [-0.169, +0.040]); Unverified: whether a limit order touched at 0.75 ADR below the close would really fill (the ledger fills on touch; a trade-through rule would cut the 22.5% fill rate). Next step: pre-register a trade-through-fill test of E3_X4 as a fixed rule, with no router.
3. **The data-integrity fixes** (F&O closing-auction masking from 2026-08-03, train-only quantiles, purge 10, two-way clustered CIs, ADR-unit checks, simple baseline ranker). Already in our practice; the placebo-column and random-group-null checks used here are the additions we should keep in any future importance table.
4. **A breadth display, not a breadth ranker.** The breadth columns are fine as context on a regime panel; they do not belong in a ranking score on this evidence.

Not adopted: the ROUTED_ALL4 router as a decision tool; split-count importance as evidence; the Q75-Q95 tier router numbers (fragile to 4 events of input drift).

## 7. Risks

- One 250-session window, 160 to 164 test dates; breadth and regime effects are identified off a few dozen regimes. Every CI here is wide; "no effect seen" is not "no effect".
- The models have no OOS probability skill (log-loss above a constant); importance and ablation results describe a weak model.
- E3 fill realism (touch fill) is the largest open item for the one finding we adopt.
- Static F&O list; the re-run differs from the stored run by 4 events (cause Unverified); tier-level router numbers move materially with that drift.
- The mechanical benchmark uses the router's own in-sample action shares; a router with a different mix would have a different benchmark.
- One placebo seed per feature set; the null groups for ablation are 6 (Gemini) and 4 (ours), a coarse reference.
- Verdict labels are the three the owner specified; "ABSTENTION ONLY" is the nearest label for an execution-mix effect (section 3.5).
