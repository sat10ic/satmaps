> **Status (2026-09-26): ACTIVE ANNEX.** Canonical plan: `SATMAPS_MASTER_SPEC_2026-09-26.md` (see its §9 index).

# SatMaps — ML / Deep Learning / RL / Jev build spec (V1)

Author: Claude Opus 5.5 · Date: 2026-09-26 · Attribution-ID: `attr-satmaps-ml-dl-rl-jev-20260926-001`
**Audience: the coding agent.** Read the whole file first. Binding: `DESIGN_UPLIFT_V1_2026-09-23.md` Part 0 (R1–R13) and `SELF_LEARNING_GATES_AND_GROKBOT_V1_2026-09-24.md` §0–§8 (the gate stack, versioning, anti-overfit rules).
**Owner order (2026-09-26):** build the ML, DL and RL features **now**; Jev included; **Grokbot deferred** (its §9 is not built in this wave).
**Source idea:** `C:\Users\satta\Downloads\SatTrades_Retail_ML_RL_Jev_LLM_Mastery_Spec_2026-09-25.md` (the "SatTrades spec"). Its good parts are mapped in §1. Where it conflicts with SatMaps, this file wins.

---

## 0. Non-negotiables

1. **Models propose; gates decide; the owner owns capital.** In this wave every model runs in **shadow**: its scores are computed, shown with a `shadow` tag, and logged, and they change **nothing**. Promotion is per model, per step (§10), each with the owner's quoted approval.
2. **Labels come from the trade simulator, never from the stored `fwd*/mfe*/mae*/r*` columns** (data review §4.3–4.4: they skip market sessions and ignore corporate actions). The simulator is therefore built **first**, in this same wave (§3).
3. **One frozen validation period:** 2020-01-01 → the pinned cutoff (the frozen protocol split). It is touched **once per model version**, at the end. All tuning happens inside discovery (2010–2019).
4. **Sizing stays inside the owner's caps.** No model can raise risk above the active profile (standard or aggressive), widen a stop, or place an order.
5. **Everything reproducible:** fixed seeds; pinned library versions; a hash of the feature list, training window and model file stored with every score.

---

## 1. Mapping the SatTrades spec into SatMaps

| SatTrades spec | SatMaps implementation |
|---|---|
| 4-family lock (`BO_5STAR`, `RS_PB`, `FLAG_IPO`, `EP_FAM`), "no 5th until 30 closed samples each" | **adopted** as `houseFamily` on every signal: FLAT_BASE_CHEAT / BASE_ON_BASE / SQUEEZE / SHAKEOUT_TIGHT (§14) → `BO_5STAR`; MA_PULLBACK / MA_RECLAIM / HVC_RECLAIM / AVWAP_PP with `rs63_pctile ≥ 80` → `RS_PB`; Kedia IPO types (K1.2) → `FLAG_IPO`; EP / EP_DELAYED / UNDERCUT_RALLY after an EP → `EP_FAM`; everything else → `OTHER` (research-only, never in the Focus Zone). The table goes in `config/families.json` |
| meta-label label (+1.5R before −1R / time stop) | **adopted** as exit policy **P7** (§3.2), added to the **unfrozen** `trade_sim_policies_v1.json` before the freeze |
| LightGBM meta-label + ranker | **M2 and M3** (§5, §6) |
| small temporal CNN / Transformer embedding | **M4** (§7), CPU-sized |
| RL for portfolio exposure only | **M5** (§8): an exact replay environment, since sizing does not change prices |
| Jev referee (Score / Choice / Noul) | **M6** (§9): shadow, anonymised, with **historical calibration run immediately** |
| journal with `state_hash`, model versions, override flag | **adopted** (§11) as a file-based journal; the Grokbot chat front-end stays deferred |
| risk 0.5% per trade | **not adopted**: conflicts with the owner's profiles (standard 2% / aggressive 3·2·1%). The RL study (§8) reports 0.5% as one baseline arm so the owner can compare |
| broker adapter `place_bracket` | **not built**. Paper journal only |
| India VIX, Midcap − Nifty spread | builder addition (§4.3) |

---

## 2. Dependencies and layout

```
requirements-ml.txt   (pinned; add exact versions after install)
  lightgbm  scikit-learn  numpy  pandas  pyarrow  polars
  torch (CPU build)       # M4 only
  typesafe-sdk            # M6 (Jev); Python ≥ 3.10
SatMaps/ml/
  features.py      labels.py      split.py       registry.py
  metalabel.py     ranker.py      embed_cnn.py   rl_sizer.py
  jev_client.py    nightly_score.py   reports/
SatMaps/models/<model>/<version>/  model file · features.json · train_window.json · metrics.json · calibration.png · sha256
SatMaps/config/ml.json             which version of each model is shadow / advisory / gate
SatMaps/design/data/ml_scores/<session>.json   nightly scores the builder reads
```
- **Secrets:** `TYPESAFE_API_KEY` is set by the owner in the Windows user environment and read from the environment only. It is never written to a file or log, and never placed in any LLM prompt.
- **Jev access:** early-access API (waitlist) or the Vercel AI Gateway route. S-Jev0 (§12) checks which one the owner has.
- **Compute:** `Assumption:` CPU-only laptop. Every model below is sized for CPU; M4 has a parameter cap.

---

## 3. W0 — labels first (the simulator is the label factory)

### 3.1 Minimum data gate to unblock (full review Gates A/C remain the target)
- **A1:** exclude every trade window touching 2025-05-06 … 2025-06-19.
- **A3:** market-calendar join (outcomes must use real session steps).
- **A4 fast path:** flag corporate-action suspects with the handoff F3 rule (`open/prev_close ≤ 0.55 or ≥ 1.80` with a `PREV_CLOSE` mismatch > 5%) and **exclude** any trade window containing one. Report the count per family.
- **C1:** episode dedup (one signal per symbol × family per 10-session window).

### 3.2 Build `tools/trade_sim.py` exactly as in `TRADE_EDGE_16Y_PLAN_2026-09-23.md` §4, plus P7
| ID | Rule after the fill |
|---|---|
| **P7** | initial stop (−1R); limit exit at +1.5R (first touch, intrabar); if neither is hit, exit at the close of session 10. Same-bar stop and target → **stop first** |

Fixture F6 (P7, synthetic): fill 100.10, stop 95.00 (R 5.10), target 107.75.
- A bar with h 108.0, l 99.0 → exit 107.75.
- realized_R = 7.65/5.10 − 0.0687 = **1.4313**.
- Check: 0.0035 × 100.10 / 5.10 = 0.06870; 7.65/5.10 = 1.5.

Then freeze `trade_sim_policies_v1.json` (Gate T0, owner) and run all 7 policies × 3 entry styles → `history/trades_16y.parquet`.

### 3.3 Labels (`ml/labels.py`)
| Label | Definition | Used by |
|---|---|---|
| `y_take` | 1 if the **P7 / E2** trade reached +1.5R before −1R, else 0. `Assumption:` E2 is the base entry because CHOP is the current regime; S1 also reports the E1 and E3 versions | M2 |
| `y_R` | realized_R of the family's **chosen policy** (TRADE_EDGE §6), costs included | M3, M5 |
| `y_R_all` | realized_R for each style × policy | reports, M5 |

**Fixture:** the F6 trade → `y_take = 1`; the F3 gap-down trade → `y_take = 0`.

---

## 4. Feature store (`ml/features.py` → `history/features_16y.parquet`)

One row per **deduplicated episode**. Every value is computed only from sessions **≤ the signal date**.

### 4.1 Feature list (≤ 45; names frozen per version)
| Group | Features |
|---|---|
| Setup | `houseFamily` (categorical), `stopAdr`, `stopPct`, `distToPivotAdr`, `baseDepthPct`, `baseLenSessions`, `setupAge`, `tight20`, `rmv`, `squeeze_ttm`, `stage_w` |
| Momentum | `rs63_pctile`, `rs20_pctile` (compute if absent), `ret5`, `ret21`, `ret63` (point-in-time), `ext10Adr`, `dist_hi52w_pct` |
| Volume / participation | `rvol20`, `deliv_pct`, `delivPct20`, `adtv20_inr` (log) |
| Character (self-learning §3) | `adr20_pct`, `adrmaxRatio`, `eff20`, `chopPersistence`, `gapFadeRate` |
| Stock DNA (shrunk; computed only from trades that **closed before** the signal) | `dnaCleanRate`, `dnaMaeAdr`, `dnaN` |
| Listing | `listed_sessions` (capped at 500), `isYoungIpo` |
| Market | `regime` (cat), `substate` (cat), `xp`, `mcclellan`, `above50`, `netBreadth`, `breadthSlope5` |
| Index (§4.3) | `indiaVixZ`, `midVsNifty5`, `midVsNifty20` |
| Catalyst | `epQuality` (cat, from the earnings feed where it exists, else `unknown`), `epReactionPct` |
| Theme (§13.8) | `themeRankDelta5`, `themeBreadth5`, `themeRel5`, `themeRel63`, `themeThrust3`, `themeEmerging`, `isThemeLeader` |

**Forbidden features** (a test fails the build if any appears): anything computed from sessions after the signal date, the symbol itself as a feature, `fwd*`, `mfe*`, `mae*`, `r*`.

### 4.2 Leakage tests (`tools/test_ml_leakage.py`)
1. **Truncation:** for 200 random episodes, recompute every feature from data truncated at the signal date. Must be identical.
2. **Shift fuzz:** shifting labels +1 session must drop validation AUC toward 0.5 (logged).
3. **DNA timing:** every DNA input trade has `exit_date < signal_date`.

### 4.3 Builder addition: index closes
Load NSE index closes for NIFTY 50, NIFTY MIDCAP 100 and INDIA VIX for 2010 → today (source: NSE index archives; the loader logs the URL and hash). Emit `indiaVixZ` (60-session z-score) and `midVsNifty5/20` (return spread). While absent, the features are `null` and LightGBM treats them as missing. Log coverage.

---

## 5. M2 — Meta-label classifier (P(take))

- **Model:** LightGBM binary on `y_take`. Categorical features native. Monotone constraints: `+` on `rs63_pctile`, `−` on `stopAdr`.
- **Tuning inside discovery only:** expanding yearly folds (train 2010→Y, test Y+1, for Y = 2013…2018) with a **21-session embargo** between train and test. Search ≤ 40 configs (the configuration counter is logged).
- **Calibration:** isotonic regression fitted on the last discovery fold (2019) only.
- **Final validation:** one run on 2020 → cutoff.
- **Metrics:**
  - AUC and Brier;
  - a calibration table (10 bins: predicted vs observed, n per bin);
  - **the economic test:** mean realized R (P7/E2) of trades with `p ≥ threshold` vs **always-take** vs **the gate stack alone**, each with a 90% block-bootstrap CI.
  - The threshold is picked in discovery (the value that maximises mean R subject to ≥ 30% of trades kept) and then frozen.
- **Explainability:** SHAP summary + top-10 features per family in `reports/metalabel_<ver>.md`. A feature that dominates for no sensible reason is investigated before any promotion.
- **Pass to advisory:** validation mean R of `p ≥ threshold` > the gate stack's mean R **with non-overlapping 90% CIs**, **and** calibration error ≤ 0.05 in every bin with n ≥ 100.

---

## 6. M3 — Ranker (ordering within a session)

- **Model:** LightGBM LambdaRank. Group = session; items = that session's candidates passing G0–G4. Relevance = `y_R` bucketed (≤ −0.5 → 0, −0.5…0.5 → 1, 0.5…1.5 → 2, > 1.5 → 3).
- **Same folds, embargo and validation discipline as M2.**
- **Metric:** mean realized R of the **top 5 per session**, vs the Part K4 rule ranking, vs random 5. Also NDCG@5.
- **Pass to advisory:** top-5 mean R beats the K4 ranking with non-overlapping 90% CIs on validation.
- **Use once advisory:** orders the Focus Zone; cannot add names that fail the gates.

---

## 7. M4 — Deep learning embedding (temporal CNN)

- **Input:** the last 60 sessions before the signal: `log(o/c_t0), log(h/c_t0), log(l/c_t0), log(c/c_t0)` (price relative to the signal-day close), `volume / vol20`, and `deliv_pct`. Shape 60 × 6, point-in-time.
- **Architecture:** 3 × Conv1D (32, 64, 64 channels, kernel 5, dilations 1/2/4) → global average pool → dense 32 (the embedding) → a dense head for `y_take`. **≤ 200k parameters**; dropout 0.2; AdamW; early stop on the last discovery fold; seed 20260926.
- **Use:** the 32-dim embedding is added to M2's features as `emb_00…emb_31` → **M2+E**.
- **Keep only if** M2+E beats M2 on validation (Brier lower **and** economic-test mean R higher, CIs not overlapping). Otherwise M4 is archived with its report. **Do not ship a DL model that adds nothing.**
- **Sanity check:** a shuffled-label control model must score AUC ≈ 0.5 (± 0.02). If it doesn't, there is leakage.

---

## 8. M5 — RL exposure sizer (portfolio only)

**Key fact:** sizing does not move prices (the liquidity cap keeps positions ≤ 1–2% of ADTV), so a portfolio replay over simulated trades is an **exact** counterfactual. That makes offline RL sound here.

- **Environment (`ml/rl_sizer.py`):** daily steps over the trade tape (discovery for training, validation for the test). Each day it offers candidates (trades passing G0–G4 that day), with their M2 `p`, M3 rank, family and regime.
- **State:** open positions (count, open R, heat % of the cap), today's candidates' top-5 `p` and ranks, regime, XP, breadth, drawdown from peak, and recent 20-trade mean R.
- **Action** (small and bounded):
  - `newSlots ∈ {0,1,2,3,4}` (taking candidates in M3 order);
  - `riskMult ∈ {0.5, 1.0, 1.5}` applied to the profile's per-grade risk %.

  A hard wrapper clips to the active profile's caps (max positions, max open risk, per-trade ceiling). The policy can only **reduce** risk below the caps or use up to them, never exceed them.
- **Reward:** the daily change in log equity − λ × the increase in drawdown (λ = 2.0, `Assumption:`) − costs (already in R).
- **Algorithm:**
  - primary: a **parametric policy** (≈ 20 weights, a linear-softmax over actions) trained by the **cross-entropy method** (robust and sample-efficient, with little tuning to overfit);
  - challenger: PPO with a 2 × 64 MLP.

  Both are trained on discovery with 5 seeds.
- **Baselines (all on the validation replay, same trades):**
  - flat 2%;
  - graded 3·2·1% with the drawdown brake;
  - 0.5% (the SatTrades spec);
  - "take all passing up to the caps".
- **Report:** CAGR, max drawdown, p90 max drawdown (1,000 month-block bootstraps), longest losing streak, exposure days.
- **Pass to advisory:** beats the graded profile on validation **CAGR at equal-or-lower p90 max drawdown**, stable across ≥ 4 of 5 seeds.
- **Use once advisory:** a line on the pulse strip, `RL sizer suggests: 2 new slots · 1.0×`. The owner's profile still decides.

---

## 9. M6 — Jev referee (shadow, anonymised, calibrated before any use)

**What Jev is** (checked 2026-09-26):
- TypeSafe AI's "System One" model, released 2026-09-15;
- `POST https://api.typesafe.ai/v1/systemone`, with SDKs `typesafe-sdk` (Python ≥ 3.10) and `@typesafe-ai/sdk`;
- it takes a `state` and a map of typed `questions` (Choice ≤ 255 options, Score 2–10 levels, Noul = a yes/no probability) and returns the answer, the probability distribution and a 0–1 confidence;
- reported cost $0.042 per 1M input tokens, latency 70–500ms;
- early access (waitlist) or via the Vercel AI Gateway.

**Unknowns:**
- **no published calibration metrics** (the vendor says confidence comes from the distribution's shape);
- "zero hallucination" means schema-valid, not correct;
- fine-tuning, context limits, data retention and rate limits are not disclosed.

**That is why SatMaps measures its calibration itself before trusting it.**

### 9.1 Request (built only from computed features; never raw charts, never invented levels)
```json
{
  "model": "<from config/ml.json>",
  "state": {
    "id": "E-<hash>",                     // anonymised: no ticker, no dates
    "family": "BO_5STAR",
    "features": { "rs_pctile": 94, "rvol": 2.1, "stop_adr": 1.4, "base_depth_pct": 16.0,
                  "tightness": "tight", "eff20": 0.41, "chop_persistence": 0.22,
                  "dist_to_pivot_adr": -0.3, "ep_quality": "unknown" },
    "regime": { "id": "CHOP", "xp": 10.8, "above50": 41.9, "breadth_slope5": 7.8 },
    "risk": { "open_positions": 2, "heat_pct_of_cap": 38 }
  },
  "questions": {
    "stars":  { "type": "score", "levels": ["1","2","3","4","5"], "instructions": "<config/jev_rubric.md>" },
    "family": { "type": "choice", "options": ["BO_5STAR","RS_PB","FLAG_IPO","EP_FAM","NONE"] },
    "take":   { "type": "noul", "instructions": "Probability this swing reaches +1.5R before -1R within 10 sessions under the house rules." },
    "size":   { "type": "choice", "options": ["0","0.5","1.0"] }
  }
}
```
- **Anonymisation:** no ticker, company name or date. This stops Jev "remembering" a famous stock's outcome from pretraining, which would fake calibration.
- The rubric text lives in `config/jev_rubric.md`, versioned with its hash.

### 9.2 Historical calibration test (run first; it needs no live history)
1. Sample **3,000 validation episodes** (2020 → cutoff), stratified by family × regime, from `features_16y` with their `y_take`.
2. Call Jev once per episode (anonymised state). `Assumption:` ~1.2k input tokens each ≈ 3.6M tokens ≈ **$0.15** at the published price. Log every request id, response and latency to `design/data/jev/calibration_<ver>.jsonl`.
3. Report:
   - reliability table (10 bins of `p_take` → observed rate, n);
   - Brier;
   - AUC;
   - the economic test (mean R of `p_take ≥ t` vs always-take vs the gates), with CIs;
   - **Jev vs M2 head-to-head** on the same 3,000;
   - confidence bands (`conf < 0.5`, `0.5–0.8`, `≥ 0.8`) vs observed accuracy;
   - a **family-choice** confusion matrix vs `houseFamily`.
4. **Pass to advisory:** calibration error ≤ 0.07 per bin with n ≥ 100, **and** it adds value beyond M2. Test that with a logistic stack `y ~ p_M2 + p_Jev` on a held-out half; `p_Jev` needs a CI excluding 0.

   **If Jev does not add value beyond M2, it stays shadow-only** (a second opinion on the card, never an input).

### 9.3 Nightly shadow run
- Score the Focus Zone + the top 20 READY each night.
- Show on cards as `Jev 4★ · take 0.71 · conf 0.83 · shadow`.
- Log to `design/data/jev/nightly/<session>.jsonl`.
- Failures (API down, over budget) → `Jev unavailable tonight`. Nothing else changes.

### 9.4 Policy composition (the SatTrades spec §8.3, re-based)
Used **only after promotion**. The deterministic stack is unchanged. When Jev is advisory:
- `conf < 0.5` → a `review` flag;
- `p_take < t_jev` → a `Jev doubts` flag.

When it is at gate level: `p_take < t_jev` with `conf ≥ 0.8` fails **G7**. **No path lets Jev raise size or add a name.**

---

## 10. Promotion ladder (per model; each step ⛔ owner-approved, logged in `GATE_CHANGELOG.md`)

| Level | What it can do | Entry condition |
|---|---|---|
| **shadow** (default for everything in this wave) | score + log + show a grey `shadow` tag | built + leakage tests pass |
| **advisory** | visible in colour; M3 may order the Focus Zone; M2/Jev add flags; the RL line shows | the model's pass criteria (§5–§9) on validation |
| **gate** | M2 / Jev as **G7** (fail below threshold); M5 may set `newSlots` within the caps | **40+ live sessions** of shadow/advisory logs where the live results sit inside the validation CI (the SatTrades paper rule) |

**Auto-demote** (no approval needed): if a model's live Brier over its last 100 resolved outcomes is worse than validation by > 0.03, or feature drift PSI > 0.25 on any top-10 feature, it drops one level and the pulse strip shows `ML demoted: drift`.

---

## 11. Journal (file-based now; the Grokbot chat front-end is deferred)
`design/data/journal.jsonl`: one line per owner action, entered through a small form on the drawer (`Log trade` button).
- **Fields:** `ts, sym, action (buy|sell|skip|override), qty, price, stop, houseFamily, entryStyle, planHash (state_hash of the plan shown), modelVersions {m2, m3, m4, m5, jev}, scoresShown {p_m2, rank, p_jev, stars}, override (bool), overrideNote (required if override)`.
- **Weekly report** (`tools/journal_report.py`): expectancy by `houseFamily`; your overrides vs system picks; calibration of the scores you saw vs outcomes.

---

## 12. Build order and gates

| Step | Deliverable | Done when |
|---|---|---|
| S-Jev0 | owner confirms Jev access (waitlist or Vercel gateway) and sets the key in the environment | `jev_client.ping()` returns a typed answer on a dummy question |
| S0 | minimum data gate (§3.1) + `trade_sim.py` + P7 + fixtures F1–F6 | fixtures exact; ⛔ **Gate T0** (owner sees and freezes the policy file) |
| S1 | full sim run → `trades_16y.parquet` + labels (§3.3) + `config/families.json` | counts per family × regime × style printed; exclusions reported |
| S2 | feature store + leakage tests (§4) + index closes (§4.3) | 3 leakage tests pass |
| S3 | **Jev historical calibration** (§9.2) | report written; cost logged |
| S4 | M2 meta-label + report | report written (pass/fail stated honestly) |
| S5 | M3 ranker + report | same |
| S6 | M4 CNN embedding + M2+E + shuffled-label control | kept or archived by §7's rule |
| S7 | M5 RL sizer + baselines + bootstrap | report written |
| S8 | `nightly_score.py` + `ml_scores/<session>.json` + registry + `config/ml.json` + UI shadow tags (Focus cards, Setups rows, drawer) + the journal form | the nightly build shows shadow scores; `state_hash` and versions logged |
| S9 | ⛔ **Gate ML1**: the owner reads the S3–S7 reports and decides each model's level | quoted approval per model |

**UI rule (S8):** shadow scores are grey and small, e.g. `ML 0.62 · #3 · Jev 4★ 0.71 · shadow v1`. They never change bucket, grade, zone membership or size until promoted.

---

---

## 13. Themes V2 — spotting emerging themes (owner request 2026-09-26)

### 13.0 Why, with evidence
The owner compared a third-party theme table (1D / 1W / 1M / YTD / RS) with SatMaps. Scored on the 2026-09-25 bhavcopy (EQ, SatMaps NSE sub-industries):

| Theme | Third-party 1D / 1W / 1M | SatMaps median 1D / 1W / 1M | Verdict |
|---|---|---|---|
| Sugar | +6.22 / +6.21 / −3.72 | +5.04 (mean +6.28) / +7.72 / −5.57 (n=25) | agrees; SatMaps' #1 sub-industry that day |
| Alcohols & Breweries | +1.10 / +2.24 / −5.01 | +0.26 (mean +1.73) / +2.14 / −7.58 (n=16) | roughly agrees (weighting differs) |
| Textiles | +1.14 / +3.06 / +2.87 | −0.12 / −0.34 / −2.48 (n=126) | differs: SatMaps' industry is ~126 mostly micro names; theirs is a curated basket |
| Oil & Gas Downstream | +1.02 / −1.14 / +0.24 | Refineries & Marketing +0.22 / −1.35 / −3.62 (n=6) | partial: different basket, small n |
| Semiconductors & EMS | +1.00 / −0.97 / −2.03 | **no such theme** | gap: EMS names are scattered across NSE industries |

The same exercise found that the latest build (session 09-23) still labelled Sugar `FADING` (20-day rank 186 of 186) because the 09-24 and 09-25 sessions were not built. **A theme layer is only as good as its freshness.**

### 13.1 Prerequisite
Build sessions 2026-09-24 and 2026-09-25 (bhavcopies present) before any Themes V2 work, and run `score_calls.py` for both session pairs.

### 13.2 T1 — Curated theme baskets (cross-taxonomy)
- **File:** `config/themes.json`, versioned:
  ```json
  { "version": 1, "themes": [ { "id": "SEMIS_EMS", "name": "Semiconductors & EMS", "members": ["KAYNES","SYRMA","DIXON","AVALON", "..."], "rationale": "...", "addedBy": "owner", "reviewed": "2026-09-26" } ] }
  ```
- **Seed list** (the owner edits membership; the agent proposes, never decides): Semiconductors & EMS · Defence · Railways · Power T&D and Capital Goods · Sugar & Ethanol · Data centres / Digital infra · Renewables · Capital-market intermediaries · Specialty chemicals · Hospitals & Diagnostics.
- A stock can belong to several curated themes.
- NSE sub-industries stay as the base layer. Curated themes sit **on top**, labelled `curated`.

### 13.3 T2 — Auto-discovered clusters (theme candidates nobody has named yet)
- **Universe:** liquid names (`adtvCr ≥ 5`) with ≥ 60 sessions of history.
- **Similarity:** the correlation of 60-session daily **residual** returns (the stock's return minus the equal-weight market median that day), so the whole market moving doesn't make everything correlate.
- **Clustering:** average-linkage hierarchical clustering, cut at correlation ≥ 0.55. Keep clusters with **4–25 members** that span **≥ 2 NSE industries** (the cross-industry ones are what the taxonomy misses).
- **Output:** `design/data/theme_clusters/<session>.json`: members, mean pairwise correlation, industries spanned, and the cluster's 5/21-day residual return.
- **Stability:** a cluster is shown only if ≥ 70% of its members were also clustered together 5 sessions earlier (Jaccard ≥ 0.5). This stops one-day coincidences.
- **UI:** a `Candidate themes` panel. The owner can click `promote to curated` (which writes a proposal into `themes.json` for the owner to confirm) or `ignore`.
- **Weekly job**, not nightly (cost). `Assumption:` 0.55 and the 4–25 size band are starting values; the §13.8 study reports sensitivity at 0.45 / 0.55 / 0.65.

### 13.4 T3 — An exact "emerging theme" rule (replaces the loose `EMERGING` state)
A theme (NSE sub-industry, curated or cluster) with `n ≥ 5` is **emerging** on session t when **all** of these hold:
1. **Rank jump:** its 20-day relative-strength rank improved by ≥ 20 places over 5 sessions (`rankDelta5d ≥ +20`; positive = improved, per `build_theme_matrix.py:4356`).
2. **Participation:** breadth (share of members up over 5 sessions) ≥ 60%, **and** ≥ 3 members up.
3. **Turn from lagging:** median 5-day relative return > 0 **while** median 63-day relative return ≤ +2% (it was not already a leader).
4. **Volume:** theme relative volume (median `rvol20` of members) ≥ 1.3.
5. **New highs:** ≥ 2 members closed at a 20-session high in the last 3 sessions.

States:
- `EMERGING` when 1–5 hold;
- `LEADING` when the 63-day relative rank is in the top 20% **and** 5-day relative > 0;
- `FADING` when a `LEADING` theme's 5-day relative < 0 and breadth < 45%.

Each card shows **which conditions passed** (5 ticks), never just a word.

### 13.5 T4 — Theme thrust day
- `thrustShare` = the share of members with 1D return ≥ +3%.
- A **thrust day** = `thrustShare ≥ 40%` with n ≥ 5 (Sugar on 2026-09-25 qualifies; the agent must verify and quote the number).
- **Follow-through** is checked over the next 3 sessions: the theme's median close stays above the thrust-day median close → `thrust held`; otherwise `thrust failed`.
- Both are logged to `design/data/theme_thrusts.jsonl` so the evidence accumulates.

### 13.6 T5 — Theme leaders into the Focus Zone
- Inside a theme that is `EMERGING` (or had a thrust that held), the **first 3 members to close at a 60-session high**, plus the member with the highest `rs63_pctile` that is tight (`rmvR ≤ 15` in the last 5 sessions), become candidates.
- They form a 5th Focus Zone cohort, **`Theme leader`** (`houseFamily` stays their detector family). They still pass every gate (G0–G6) and the regime cap.
- The card's catalyst line: `Theme: Sugar & Ethanol — emerging (5/5) · thrust 25 Sep held`.

### 13.7 T6 — Themes table view + theme RRG
- **New Pro view `themes`:** rows = themes (tabs: NSE sub-industries · curated · candidate clusters). Columns:

  | Column | Content |
  |---|---|
  | name + tag | name, with `curated` / `cluster` |
  | n | member count |
  | 1D / 1W / 1M / YTD | each as **median** and **turnover-weighted** |
  | breadth | 5-day breadth % |
  | RS | 20-day and 63-day relative ranks shown side by side (no single "RS rating"; the owner saw that one number hides "strong year, bad month, bouncing now") |
  | state | with its 5 ticks |
  | thrust | flag |
  | setups | count |

  Heat-coloured cells using the heatmap scale; sortable; `n < 5` rows are greyed with RS hidden (`too few names`). Clicking a row filters the heatmap and the Setups screen to that theme.
- **Theme RRG:** the existing RRG code applied to themes with n ≥ 5 (x = 63-day relative rank, y = its 5-day change), with 10-session tails. `EMERGING` themes are highlighted as they enter the "improving" quadrant.
- **Freshness badge** on the view: `data to 2026-09-25`. If the build is older than the latest bhavcopy on disk, show `STALE — 2 sessions behind` in `--caution`.

### 13.8 T7 — Evidence and ML features
- **Theme study** (`tools/theme_study.py`, 16-year panel, frozen split): for each session, flag themes by the §13.4 rule (NSE sub-industries only; curated membership is not point-in-time). Then measure:
  - each flagged theme's **forward 21-session median relative return** vs unflagged themes, deduplicated to one event per theme per 20 sessions, with 90% block-bootstrap CIs, discovery vs validation;
  - the same for thrust days that held vs failed.

  Report `design/REPORT_THEMES_16Y_<date>.md`. **If emerging themes do not beat the rest in validation, the `EMERGING` label stays descriptive and never feeds a gate or the Focus Zone cohort.**
- **Feature-store additions** (§4.1, the Market group), all point-in-time:

  | Feature | Definition |
  |---|---|
  | `themeRankDelta5` | the stock's NSE sub-industry rank change over 5 sessions |
  | `themeBreadth5` | the sub-industry's 5-day breadth |
  | `themeRel5`, `themeRel63` | the sub-industry's median 5-day and 63-day relative returns |
  | `themeThrust3` | 1 if the sub-industry had a thrust day in the last 3 sessions |
  | `themeEmerging` | 1 if the §13.4 rule held on the signal date |
  | `isThemeLeader` | 1 if §13.6 would name this stock |

  M2/M3 reports include their SHAP importance, so the owner sees whether theme context adds edge to setups.

### 13.9 Build steps (append to §12)
| Step | Deliverable | Done when |
|---|---|---|
| S-T0 | build 09-24 and 09-25 + scorecards (§13.1) | header says 2026-09-25 |
| S-T1 | `config/themes.json` seed + curated theme metrics in the builder | curated rows show n, returns and breadth; a fixture basket of 5 names matches a hand calculation |
| S-T2 | §13.4 rule + §13.5 thrust + the logs | fixture: a synthetic theme meeting 5/5 → `EMERGING`; Sugar on 09-25 → thrust flagged with the quoted share |
| S-T3 | `themes` view + theme RRG + freshness badge (§13.7) | ⛔ owner gate: `TH_table.png`, `TH_rrg.png` |
| S-T4 | clusters (§13.3), weekly | the cluster file written; stability rule applied; candidates panel shown |
| S-T5 | theme study (§13.8) + feature-store additions | report written; features pass the leakage tests (§4.2) |
| S-T6 | Theme-leader cohort in the Focus Zone (§13.6) | only after the S-T5 report shows validation edge **and** the owner approves |

---

## 14. New detector — `SHAKEOUT_TIGHT` ("Brahmastra": base shakeout + tightness above EMA) (owner request 2026-09-26)

### 14.0 Why
- **The existing `UNDERCUT_RALLY`** (`build_theme_matrix.py:4964` detector, plan rule `:5275`) detects the shakeout and **enters immediately**: trigger = the reclaim day's high, stop = the undercut low.
- **Its record** (2026-09-23 quick study, 2020–26, liquid, episode-level): positive in BULL (mean R +0.45), but in CHOP it **hits the stop 69.5%** of the time, with mean R −0.02 and a median MAE of 1.73R. The idea often works eventually; the immediate entry's stop gets hit first.
- **The Brahmastra variant waits** for a quiet, tight pause **above the 10/20 EMA** after the shakeout. It enters on that tight area's high with a stop under it: a later entry, but a tighter stop. That is a testable hypothesis, so it becomes a detector.

### 14.1 Rule (a sequence: an event, then a state; all point-in-time)
```
SHAKEOUT_TIGHT on session t when ALL hold:
  E  shakeout event:   an UNDERCUT_RALLY signal fired on session s, with 3 ≤ t − s ≤ 15
                       (the base low was undercut, then reclaimed). shakeoutLow = the undercut bar's low
  A  above EMA:        close > ema20 on every session s+1 … t, and close > ema10 on t−2, t−1, t
  T  tightness now:    rmvR ≤ 15 on ≥ 2 of the bars t−2 … t,
                       OR (max high − min low over t−2 … t) ≤ 1.0 × ADR20 (in ₹)
  P  position:         close_t ≥ base_lo + 0.5 × (base_hi − base_lo)   (upper half of the base)
  N  no new low:       no close below shakeoutLow over s+1 … t
Plan:
  pivot = max(high, t−2 … t)                  (the tight area's high)
  stop  = max(min(low, t−2 … t), ema20_t − 0.25 × ADR20 in ₹)
  planFamily = SHAKEOUT_TIGHT · houseFamily = BO_5STAR
  patternName = "shakeout → tight above EMA · day {t − s}"
  K2 status   = "Shakeout → tight above EMA" (a new K2 row, priority just below `Trigger tomorrow`)
```
- Uses the full-history `ema10S/ema20S` (addendum C1) and the raw `rmvR` (uplift C7.1), **never** the unconverged client-side EMA.
- Where it sits in the plan-family priority (build guide §2.1 list): immediately **before** `UNDERCUT_RALLY`. When both fire on the same name, `SHAKEOUT_TIGHT` owns the plan, and the card notes `(shakeout from <date>)`.
- `Assumption:` 3–15 sessions, RMV ≤ 15, 1.0 ADR and the 0.25-ADR EMA buffer are Claude's translation of the owner's description, not a published rule. If the owner supplies the original post or chart, its rules replace these **before** the policy file is frozen (Gate T0).

### 14.2 Fixtures (`tools/test_shakeout_tight.py`, synthetic bars)
| # | Series | Expected |
|---|---|---|
| ST1 | a base of 30 bars (base_lo 90, base_hi 100); bar s undercuts to 88.5 and closes at 91.5 (UNDERCUT_RALLY fires); 6 bars later price holds 96–97.5 above a rising ema20 ≈ 94; the last 3 bars range 96.2–97.4 with ADR 3% | fires on t = s+6 · pivot 97.40 · stop = max(96.20, 94 − 0.25 × 2.9) = **96.20** · status `Shakeout → tight above EMA` |
| ST2 | same, but one close under ema20 on s+3 | does not fire (A fails) |
| ST3 | same, but t − s = 2 | does not fire (E window) |
| ST4 | same, but the last-3-bar range is 4.8 (> 1 ADR) and rmvR is 30/28/35 | does not fire (T fails) |
| ST5 | same, but a close at 88.0 on s+4 | does not fire (N fails) |

Check the arithmetic in the test comments (ADR 3% of ~97 ≈ ₹2.91, so 0.25 ADR ≈ ₹0.73).

### 14.3 Evidence required (runs in S1 with every other family)
- Add `SHAKEOUT_TIGHT` to the signal generation over the 16-year panel (`signals_16y` regeneration or a separate `signals_st_16y.parquet` with the same schema). Episode dedup: one per shakeout event.
- The simulator runs it under P1–P7 × E1–E3 like every family.
- **Head-to-head report** (`design/REPORT_SHAKEOUT_TIGHT_<date>.md`), SHAKEOUT_TIGHT vs UNDERCUT_RALLY **on the same shakeout events** (a paired comparison: each event's immediate entry vs its later tight entry; events that never tighten count as `no trade` for SHAKEOUT_TIGHT), per regime, discovery vs validation:
  - fill rate (how many shakeouts produce a tight entry);
  - stop-hit %;
  - mean R [90% CI];
  - median MAE in R;
  - average stop in ADR;
  - trades per year.
- **Keep rule:** SHAKEOUT_TIGHT becomes a publishable family only if, in validation CHOP, its **stop-hit rate is ≥ 15 points lower** and its **mean R is higher**, with non-overlapping 90% CIs vs UNDERCUT_RALLY. Otherwise it stays research-only, and the report says so plainly.
- **4-family lock:** even if kept, it enters the Focus Zone only after ≥ 30 closed live or paper samples (SatTrades house rule, §1).

### 14.4 Build steps (append to §12)
| Step | Deliverable | Done when |
|---|---|---|
| S-ST1 | detector + plan rule + K2 status + fixtures ST1–ST5 | fixtures pass; the builder emits it on the current session (count logged) |
| S-ST2 | 16-year signals + simulator run + the head-to-head report (§14.3) | report written, with the keep/archive verdict stated |
| S-ST3 | ML feature `isShakeoutTight` and `daysSinceShakeout` added to §4.1 | leakage tests pass |

## Risks
- **Labels depend on the simulator and the fast data gate.** If the corporate-action fast path misses cases, every model learns from them. Full review Gate A4 stays open and must be closed before any model reaches *gate* level.
- **Overlapping samples inflate apparent skill.** Dedup, the 21-session embargo and the single frozen validation run are the controls; a model that passes only because of overlap will fail the live 40-session check.
- **ML may well add little over the gates in CHOP.** Every report must state plainly when a model fails its pass criteria. Shipping a "shadow" score that failed validation is allowed only with a `failed validation` tag.
- **RL on ~10 years of trades is sample-poor.** The tiny action space, the cap wrapper and the cross-entropy method limit the damage. Expect it to match the graded profile at best; that's still useful evidence.
- **Jev is 11 days old, with vendor-only benchmarks, undisclosed data retention and no published calibration.** Only anonymised computed features are sent. It stays shadow unless it beats M2 on SatMaps' own history. `Unverified:` the published price and latency on the owner's access route.
- **Themes:** curated baskets are not point-in-time (today's membership), so only NSE sub-industries enter the 16-year study and the ML features. Clusters can be coincidences; the stability rule and the owner's promote step guard against that.
- **Dependencies:** LightGBM/torch/typesafe-sdk add install weight. Pin versions and keep ML code out of the HTML build path; the builder only reads the scores file.
