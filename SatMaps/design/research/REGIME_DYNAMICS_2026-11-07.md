# Regime dynamics plausibility audit — 2026-11-07 — PROVISIONAL

Attribution-ID: attr-satmaps-ds-markov-pca-20261107-001

All estimates, comparisons and hypotheses below are **PROVISIONAL research axes only**. Nothing changes calls, sizes, screens, lanes or exposure. This work does not integrate these outputs into `market_state.py` or the nightly.

## Scope and source reconciliation

The controlling brief is `design/agent_briefs/DS_MARKOV_PCA_2026-11-07.md`, read in full. Its router × phase definition takes precedence over the different example state systems in the readiness document and architecture §11.2. The readiness document's proposed later production integration is outside this task. Sources inspected: the readiness document §2/§3, architecture source v2 §11.2, `market_state_history.study_router_history`, `market_state._correlation`, `breadth_regime.window_frames`, `bhav_store` and `regime.panel/liquid_row`.

Certain: the canonical history contains 3,900 unique sessions, 3,602 valid router × phase observations and 298 excluded warm-up/unknown rows. Valid states first appear on **2011-07-06**; the history ends **2026-11-03**. There are **3,594** adjacent valid transitions. Unknown rows break adjacency; no pair bridges one. The stored PCA file has **3,774 unique calendar-complete bhav sessions** over those endpoints, with 3,753 measured rows and 21 explicit null rows. Later persisted market-state files are outside the canonical history endpoint and were not appended to this analysis.

Existing outputs were audited before regeneration. The full matrix, yearly matrices, episode matrices, full run summaries and every rolling matrix matched the Python builder. A whole-payload comparison found **68 as-of rows with rounding discrepancies**: examples include an EXPANDING/BOUNCE run mean of 6.48 versus the builder's 6.47, and hold probabilities differing by 0.000001. Only the as-of series was refreshed from the existing builder, with a new generation timestamp. The serialized payload now agrees with a full canonical rebuild. Counts and the full-history matrix did not change. PCA was retained after verification; it was not blindly recomputed in full. The implementation needed no numerical change; the tests were strengthened to compare the entire stored transition payload and to check arithmetic independently.

## Observable transition matrix — PROVISIONAL

Each sentence gives the complete nonzero next-session row. Unlisted destinations have zero observed transitions. Percentages are `100 * count / row_total`, rounded to two decimals. Row totals below refer to eligible outgoing transitions, not all sessions in the state.

- After an **EXPANDING/FLUSH** day (68 transitions), next day is EXPANDING/FLUSH **45.59%**, EXPANDING/BOUNCE **32.35%**, EXPANDING/FAILED_RALLY **4.41%**, CHOPPY/FLUSH **16.18%**, or CHOPPY/FAILED_RALLY **1.47%**.
- After an **EXPANDING/BOUNCE** day (794), next day is EXPANDING/FLUSH **2.02%**, EXPANDING/BOUNCE **84.89%**, EXPANDING/FAILED_RALLY **5.42%**, EXPANDING/TREND **3.90%**, CHOPPY/FLUSH **0.13%**, CHOPPY/BOUNCE **2.77%**, or CHOPPY/FAILED_RALLY **0.88%**.
- After an **EXPANDING/FAILED_RALLY** day (65), next day is EXPANDING/FLUSH **1.54%**, EXPANDING/BOUNCE **26.15%**, EXPANDING/FAILED_RALLY **29.23%**, EXPANDING/TREND **1.54%**, CHOPPY/FLUSH **13.85%**, or CHOPPY/FAILED_RALLY **27.69%**.
- After an **EXPANDING/TREND** day (782), next day is EXPANDING/FLUSH **2.43%**, EXPANDING/TREND **92.97%**, CHOPPY/FLUSH **1.41%**, CHOPPY/FAILED_RALLY **0.77%**, or CHOPPY/ROTATION **2.43%**.
- After a **CHOPPY/FLUSH** day (298), next day is EXPANDING/FLUSH **0.34%**, EXPANDING/BOUNCE **3.02%**, CHOPPY/FLUSH **56.71%**, CHOPPY/BOUNCE **1.34%**, or CHOPPY/FAILED_RALLY **38.59%**.
- After a **CHOPPY/BOUNCE** day (295), next day is EXPANDING/BOUNCE **7.46%**, CHOPPY/FLUSH **1.02%**, CHOPPY/BOUNCE **73.22%**, CHOPPY/FAILED_RALLY **16.61%**, or CHOPPY/ROTATION **1.69%**.
- After a **CHOPPY/FAILED_RALLY** day (892), next day is EXPANDING/BOUNCE **5.49%**, EXPANDING/TREND **0.90%**, CHOPPY/FLUSH **8.97%**, CHOPPY/BOUNCE **5.94%**, CHOPPY/FAILED_RALLY **77.80%**, or CHOPPY/ROTATION **0.90%**.
- After a **CHOPPY/ROTATION** day (400), next day is EXPANDING/TREND **3.75%**, CHOPPY/FLUSH **3.25%**, CHOPPY/FAILED_RALLY **1.00%**, or CHOPPY/ROTATION **92.00%**.

**EXPANDING/ROTATION and CHOPPY/TREND have no observations. Their outgoing probabilities are undefined, not zero or fabricated self-transitions.** Their incoming counts are zero. The JSON stores observed matrix cells sparsely, with per-cell counts and row totals; its as-of `by_state` includes all ten combinations and null estimates for unobserved states. Rounded displayed rows can differ slightly from 100%.

Yearly eligible transition counts, independently recounted by the pair's **starting** session: 2011 120; 2012 247; 2013 246; 2014 243; 2015 247; 2016 244; 2017 248; 2018 244; 2019 244; 2020 250; 2021 248; 2022 241; 2023 204; 2024 115; 2025 248; 2026 205. These sum to 3,594. Episode counts are 2011 **120**, 2015–16 **491**, 2018–19 **488**, 2022 **241**, and 2025–26 **453**. Episodes mean the full named calendar years, not independently dated CHOPPY-only subintervals; both endpoints must have valid states, but the ending session may cross a year/episode boundary.

The rolling series is keyed by all 3,900 history sessions. At session t it covers at most the last 500 history rows, hence at most 499 transitions, ending at t. It never incorporates a destination after t. Early windows are partial, and unknown rows still consume window slots.

## Run lengths and persistence — PROVISIONAL

Run lengths count consecutive identical observed states in sessions. The final open run is right-censored and excluded from completed-run quantiles. An unknown row terminates an observed run under the documented gap policy; this is not a statistical estimate of its unobserved continuation. Independent `itertools.groupby` enumeration agrees with the stored histograms and medians.

| State | Completed runs | Median sessions | P(holds 5) | P(holds 10) | P(holds 20) |
|---|---:|---:|---:|---:|---:|
| EXPANDING/FLUSH | 37 | 1 | 0.00% | 0.00% | 0.00% |
| EXPANDING/BOUNCE | 125 | 4 | 49.55% | 24.09% | 0.00% |
| EXPANDING/FAILED_RALLY | 46 | 1 | 3.08% | 0.00% | 0.00% |
| EXPANDING/TREND | 55 | 9 | 70.31% | 50.32% | 24.80% |
| CHOPPY/FLUSH | 129 | 2 | 3.38% | 1.03% | 0.00% |
| CHOPPY/BOUNCE | 79 | 2 | 26.53% | 6.51% | 0.00% |
| CHOPPY/FAILED_RALLY | 200 | 3 | 28.86% | 9.38% | 3.08% |
| CHOPPY/ROTATION | 32 | 4.5 | 71.25% | 53.75% | 30.50% |
| EXPANDING/ROTATION | 0 | undefined | undefined | undefined | undefined |
| CHOPPY/TREND | 0 | undefined | undefined | undefined | undefined |

Persistence values above are as of 2026-11-03. CHOPPY/BOUNCE has one additional censored open run. For each historical as-of session, distributions and probabilities use information available by that session. A horizon k requires all k+1 observations from start u through u+k, and u+k <= t. Denominators omit unknown-contaminated horizons; departures followed by re-entry do not count as holds. This is uninterrupted survival from an eligible historical session, not endpoint recurrence, not a matrix-power forecast, and not survival conditional on the current run's age. Per-state/per-horizon denominator counts are stored alongside estimates.

## PCA absorption plausibility — PROVISIONAL

The construction exactly copies the inputs of `market_state._correlation`: the as-of liquid non-ETF universe, top **200** by trailing **20-session median turnover**, **21 closes / 20 log returns**, complete finite return columns, and `np.corrcoef`. No 150-name cap was used. This is the source code's median-turnover definition, not a substituted arithmetic-average turnover ranking. Eligibility uses the trailing 250-session range proxy and the current ETF exclusion list inherited from `regime`.

`np.linalg.eigh` supplies descending PC1/PC2/PC3 shares. Nonfinite diagonal entries identify constant-return names to drop before decomposition; the finite-pair mean retains the original sensor's definition. Every measured row satisfies sum(eigenvalues) = number of names within 0.0001. Of the measured rows, 3,533 use 200 names, 204 use 199, 14 use 198, one uses 197 and one uses 196. With only 20 returns the demeaned matrix has rank at most 19; small numerical eigenvalues near zero are expected, and no regularization was introduced.

The brief names months rather than exact dates. The following explicit sessions provide reproducible point checks, supplemented by whole-month medians. All three shares on these four sessions were independently recomputed with SVD and agree within the output's six-decimal rounding.

| Requested month | Spot-check session | PC1 share | Names | Measured month sessions | Month median PC1 |
|---|---|---:|---:|---:|---:|
| Mar-2020 | 2020-03-23 | 62.1356% | 200 | 21 | 56.4897% |
| Oct-2026 | 2026-10-30 | 28.9579% | 199 | 20 | 28.5796% |
| Jan-2018 | 2018-01-31 | 27.2051% | 200 | 22 | 25.8979% |
| Jun-2022 | 2022-06-16 | 39.3434% | 200 | 21 | 39.0817% |

Reference months: Dec-2017 median **26.0598%** (20 measured sessions), Dec-2019 **22.5150%** (21), Sep-2026 **19.5421%** (21). These are comparison baselines, not independently certified calm-regime labels. Mar-2020 stands well above these baselines; Jun-2022 is elevated but does not reach the illustrative 55% threshold. Jan-2018 and Oct-2026 overlap the architecture source's suggested 20–35% range. These observations do not validate its proposed exposure throttle: PC1 concentration alone does not identify a causal liquidity factor or trading edge.

**Data gap:** 2022-05-04 through 2022-06-01 contains 21 null PCA sessions. The 2022-05-04 bhav file has insufficient coverage; its presence inside a complete 20-return window prevents measurement until it rolls out. Nulls have an explicit reason and empty loadings, and are never forward-filled. Jun-2022's monthly summary excludes its one null row. The daily output remains calendar-complete.

Each measured output row contains ten symbols ranked by absolute PC2 loading and their signed loadings. Eigenvector signs are arbitrary. These are rotation hints; no sector membership or expected-return interpretation was established. The current ETF list and retrospective source corrections remain inherited point-in-time limitations despite the numerical truncation tests.

## PC1 versus mean pairwise correlation — PROVISIONAL

Across all **3,753** jointly measured sessions, the scatter forms a tight rising band: Pearson correlation **0.9870418328**, independently recomputed by centered dot products. PC1 share exceeds mean pairwise correlation on every measured session. The median gap is **6.0485 percentage points**, ranging from **1.9671** to **16.1249** points. PC1 is a variance fraction and mean correlation is an average off-diagonal coefficient; they do not share a one-for-one scale. The Rayleigh bound `PC1 >= [1 + (N-1)*mean_corr]/N` also explains why identical readings are not expected.

The largest divergence is **2014-05-19**: PC1 **36.6934%**, mean pairwise correlation **20.5685%**. Other large-gap examples: 2014-05-20 **34.8575% versus 19.0179%**, and 2014-06-12 **35.2391% versus 19.7043%**. These are concrete cases where a modest average correlation coexists with a stronger dominant component; no event-based causal explanation was tested. On 2020-03-23 both are high (**62.1356% versus 59.1988%**). On 2026-10-30 they read **28.9579% versus 25.1089%**.

Historical correlation values in the PCA output reproduce the original sensor's computation; direct tests check equality against `market_state._correlation` on five sampled sessions. Only **two** comparable persisted market-state sensor rows overlap this output: 2026-10-30 stores **0.251** versus recomputed **0.251089**, and 2026-11-03 stores **0.254** versus **0.254217**. Both agree within the persisted sensor's three-decimal rounding. There is no separate persisted mean-correlation history covering all 3,753 sessions; the full scatter uses the exact-definition recomputation, not an invented legacy series.

## Five hypotheses registered before R3 outcome tests — PROVISIONAL, axes only

Predictor distributions were inspected for this plausibility audit; these are pre-registered relative to future R3 outcome tests, not pre-registered before viewing predictors. None has been validated. Freeze these contrasts before joining outcome data; report counts, net R, uncertainty and episode-held-out results within fixed setup families. Empty or sparse cells mean insufficient evidence, not a threshold change. Use only the rolling/as-of value available on the signal session; never join full-history estimates to past trades.

1. **Persistence × pullback reclaim:** within CHOPPY and a fixed pullback-reclaim family, 10-session net R is higher when as-of P(state holds 10 sessions) >= 0.60 than below 0.60. Keep both groups; the threshold never blocks a candidate.
2. **PC1 × breakout failure:** within fixed router/phase and breakout family, PC1 > 55% has lower 10-session net R and a higher failed-breakout fraction than PC1 <= 55%. Freeze the existing R3 failure definition before joining these axes.
3. **Transition probability × flush recovery:** among CHOPPY/FLUSH signals, the upper tercile of the trailing-500-session CHOPPY/FLUSH -> CHOPPY/BOUNCE probability has better 5-session net R than its lower tercile. Derive tercile boundaries from training episodes only.
4. **PC2 × rotation membership:** when PC1 < 35%, PC2 share >= 10% is associated with higher 20-session breakout net R for names in that day's absolute-PC2 top ten than for other eligible names in the same family/router/phase; also report the same contrast below 10% PC2. Use sign-invariant membership and do not claim sector identity.
5. **Concentration-gap interaction:** within fixed PC1 bands, router/phase and breakout family, the 20-session net-R contrast between `PC1 - mean_corr > 0.10` and `<= 0.10` differs from zero. Test whether the gap adds information beyond PC1 rather than treating these two correlated sensors as independent evidence.

## Verification, runtime and limits

The final expanded suite passed **11 tests in 130.53 seconds** (133.856 seconds including the verification wrapper). Windows `GetProcessMemoryInfo` measured **716,046,336 bytes peak working set**, below the 2,000,000,000-byte process limit; the wrapper asserted that limit and exited successfully. The initial existing suite passed **9 tests in 181.54 seconds**, including five sampled prefix/truncation sessions for each output. Two added independent arithmetic/calendar tests passed in **10.48 seconds**. The subsequent whole-payload comparison exposed the rounding discrepancies outside those five dates; refreshed canonical equality passed. A canonical rebuild, refresh and read-back verification took **19.572 seconds**. Four independent SVD spot checks and monthly cross-checks took **8.652 seconds**. Original full-history PCA generation runtime is unavailable; the verified existing PCA file was retained.

Tests cover row sums, unknown adjacency, a hand run-length fixture, uninterrupted observable persistence, all-state as-of fields, eigenvalue trace identities, five-session no-look-ahead checks for each output, original-sensor equality, reader round trips, independently recounted full/year/episode transitions, independent run histograms, horizon denominators, complete session keys and full stored transition reproducibility. Python is always `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`, commands run from the repository root with `-B`, BLAS/OMP threads limited to one, and pytest cache disabled. Temporary test fixtures live under `SatMaps/design/agent_briefs/_pyt_ds_mkpca`; the final verification uses a fresh child directory to preserve previous fixtures.

Risks: observational labels are not proof of a stationary first-order Markov process; rare-state rows have small samples, horizons overlap, completed-run summaries exclude the terminal open run, and unknowns reduce coverage. PCA uses a short, rank-deficient sample and an inherited current ETF list; sign/near-degenerate loading instability limits theme interpretation. No R3 outcome study, predictive validation, production integration, nightly run, public-data write, `.env` read, git action or protected-port process action was performed. Prior full-generation runtime is unverified. All research remains PROVISIONAL and never a gate.
