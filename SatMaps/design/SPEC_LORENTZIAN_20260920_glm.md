# SPEC — Lorentzian analog sensor, house re-implementation (frozen algorithm sheet)

Attribution-ID: attr-satmaps-lorentzian-spec-20260920-145
Date: 2026-09-20 · Author: GLM-5.3-Flash (ZCode) · Status: FROZEN before implementation
Sources: `indicators/90_reference/lorentzian_classification_jdehorty_original.pdf` (v5
original, full Pine source, extracted and read in full — the authoritative algorithm);
`indicators/70_ml_statistical/lorentzian open.txt` (v6 community variant — verified
algorithm-identical except an optional `includeFullHistory` loop-start; NOT used as spec).
Owner directive (2026-09-20): mechanism faithful, features adapted to house evidence,
Pine features kept only as a declared ablation arm. Files carry the `glm` suffix.

## 1. The borrowed mechanism (as-is, Pine-agnostic)

- **Distance (Lorentzian):** `D(a, b) = Σ_{i=1..F} log(1 + |f_i(a) − f_i(b)|)` over the
  F active features. Ablation distance: plain Euclidean on the same normalized features.
- **Neighbor selection (faithful approximate, Pine v5 verbatim semantics):** iterate
  candidate indices `i` from OLDEST to NEWEST over the per-symbol training pool
  (index 0 = oldest, mirroring Pine array order so the `i%4` stride is identical);
  accept candidate `i` iff `D >= lastDistance` AND `i % 4 != 0`; push distance+label;
  once more than `k` neighbors are held, set `lastDistance = distances[round(k*3/4)]`
  (Pine `math.round`, half-up) and shift both arrays; continue. This is an approximate
  kNN — later (newer) candidates are structurally favored. An **exact mode** (rank all
  candidates, take k smallest) is a declared ablation.
- **Prediction:** `prediction = Σ neighbor labels`; signal = `+1` if `prediction > 0`,
  `−1` if `< 0`, else hold previous signal.
- **Label horizon:** 4 sessions, hardcoded by the original.
- **Defaults:** k = 8, maxBarsBack = 2000 (→ clamped to the canonical store's available
  history, ≤ 253 sessions), featureCount = 5.

## 2. Label semantics — the finding that motivates the arms

The original's training label at bar b is `src[4] < src[0] ? short : long` — i.e. the
sign of the **trailing** 4-session move ENDING at b (`close[b] − close[b−4]`), not the
future move the marketing implies. A high long-consensus among similar historical bars
therefore means "this configuration coincided with rising 4-bar windows" — a momentum-
state classifier whose predictive value is an empirical question, not a given. Both
arms are pre-declared:

- **TRAILING (faithful):** `label(b) = sign(close[b] − close[b−4])`; known for every
  neighbor b ≤ T−1 at forecast time T.
- **FUTURE (intended semantics):** `label(b) = sign(close[b+4] − close[b])`; known only
  for neighbors b ≤ T−5 at forecast time T (availability-safe).
- Evaluation labels for scoring a forecast at T are ALWAYS future-realized:
  `outcome(T) = sign(close[T+4] − close[T])`, scored only when T+4 exists.

## 3. Feature vectors (owner-directed adaptation)

**HOUSE-V1 (default arm)** — five already-emitted, provenance-tagged fields, delivery-
aware where the TV script is blind:

| slot | field | source (single implementation, by import) |
|---|---|---|
| f1 | COIL composite (0–100, lower = tighter) | `tools/v08_coil_composite.py::coil_composite` |
| f2 | reactor activity score | `tools/v09_accum_eval.py` (v1 `activity_score`) |
| f3 | range position (0–100) | `tools/v10_range_eval.py::range_gauge` |
| f4 | RMV (0–100) | `build_theme_matrix.compute_rmv` |
| f5 | cross-sectional RS63 percentile (cohort of 32) | computed per session from the canonical store (63-session return, mid-rank percentile) |

**PINE (ablation arm, lower-confidence reconstructions):** RSI(14), WT(10,11), CCI(20),
ADX(20), RSI(9) — raw indicator formulas are standard and high-confidence; their
`n_*` NORMALIZATIONS are reconstructions of the public `jdehorty/MLExtensions` library
(rolling min-max to 0–100 over a declared window), marked MEDIUM confidence. This arm
exists to answer one question: does the house feature space carry more analog signal
than the TV defaults?

**Normalization (both arms):** ONE declared primitive — rolling min-max to 0–100 over
the trailing W = 100 sessions ending at the forecast bar (availability-safe: window
uses only ≤ t); degenerate span → 50.0 (neutral). Uniform across all features.

## 4. Filters (adapted to house fields; the Pine reconstructions are not load-bearing)

| original filter | house mapping |
|---|---|
| regime_filter (linreg ohlc4, −0.1) | **payload `regime_series` bucket at t** (BULL/CHOP/BEAR); gate = not BEAR for longs |
| volatility_filter (ML lib) | **RMV ≤ 50** (loose-volatility gate off when RMV unavailable) — declared |
| adx_filter (DMI 14, ≥ 20, default off) | dropped: redundant with regime + eff20 |
| EMA200/SMA200 (default off) | **`above200` field** where present; off otherwise |
| kernel rate/cross gate (default on in Pine) | OFF in the graded default arms (the RQ kernel is a reconstruction and presentation-only in the original); a kernel-gated arm is a declared extra, never default |

Kernel primitives (`rationalQuadratic`, `gaussian` as Nadaraya-Watson bar-distance
regressions) are reconstructed MEDIUM confidence and used only by that optional arm —
a reconstruction error there cannot contaminate the graded defaults.

## 5. Scope rules

- EOD daily sessions only; close-only; no intrabar logic; no repaint (every input at
  forecast time T uses data ≤ T).
- Per-symbol own history as the training pool (the original is per-chart too);
  cross-sectional use is limited to f5's declared cohort percentile.
- Warmup: a forecast at T requires ≥ 60 sessions of history before T (feature windows:
  COIL needs 25, RS63 needs 63, normalization window 100 → 60 is the minimum honest
  floor; sessions below it are not forecast).
- Evaluation horizon: outcome at T+4; forecasts within 4 sessions of the store's end
  are unscored.
- numpy only; no ML libraries.

## 6. Grading arms (pre-declared; frozen with this sheet)

Arms = {label: TRAILING|FUTURE} × {distance: LORENTZIAN|EUCLIDEAN} × {selection:
APPROX|EXACT} × {features: HOUSE-V1|PINE} = 32 combinations; the headline comparisons
are (a) HOUSE-V1/LORENTZIAN/APPROX/TRAILING (the faithful default) vs 50%, (b) HOUSE
vs PINE, (c) LORENTZIAN vs EUCLIDEAN, (d) TRAILING vs FUTURE. Verdicts per the V11
pattern: bootstrap 95% CI (seed 42, 1000 resamples) on hit-rate minus 50%, sample
floor 100 scored forecasts per arm, by-regime split reported beside every headline.
Verdict: APPROVED if CI clears 50% upward; REJECTED if downward; INSUFFICIENT
otherwise. INSUFFICIENT is an honest, publishable outcome.

## 7. Reconstruction register (confidence, blast radius)

| primitive | confidence | blast radius |
|---|---|---|
| distance, neighbor loop, label, prediction | HIGH (verbatim PDF) | core |
| RSI/CCI/ADX/WT raw formulas | HIGH (standard definitions) | PINE arm only |
| `n_*` normalizations | MEDIUM (rolling min-max declared as the reconstruction) | PINE arm only; HOUSE uses the one §3 primitive |
| regime/volatility/ADX/trend filters | n/a (replaced by house fields, §4) | gates only |
| RQ/Gaussian kernels | MEDIUM (bar-distance NW regressions) | optional kernel arm only; OFF in defaults |

## 8. Implementation files (glm suffix, per owner directive)

`tools/lorentzian_features_glm.py` (Part 1) · `tools/lorentzian_knn_glm.py` (Part 2) ·
`tools/lorentzian_eval_glm.py` + `design/PROTOCOL_LORENTZIAN_20260920_glm.md` (Part 3) ·
harness check + close report (Part 4). Artifact: `design/data/lorentzian_evaluation_glm.json`.
Ledger experiment: `EXP-LORENTZIAN-V1`, seeded EXPERIMENTAL; production influence only
after APPROVED (V07/V11 acceptance 4).

## 9. AMENDMENT 1 (2026-09-20, post bias-audit + NSE-constraint review) — BINDING

### 9.1 The four audit rules (from the owner's four-bias review of the sibling code)

1. **No distribution sees the future.** Percentile/rank distributions are trailing-only
   by construction, with an availability-invariance fixture. (Already true of §3's
   normalizer and `rs63_percentiles_at`; now a standing fixture requirement.)
2. **No post-declaration thresholds.** Every constant (k, horizon, veto, window) is in
   this sheet before the first graded run. Anything tuned after seeing results is a NEW
   experiment version with a full rerun. The sibling's 2-of-5 veto — tuned on the
   reporting sample, docstring-admitted UNCALIBRATED — is the named anti-pattern.
3. **Universe shape is claimed, not implied.** The frozen-32 cohort is survivorship-
   shaped; verdicts inherit the payload's source_disclosure and never imply a clean
   universe. No docstring may claim a broader corpus than the code executes.
4. **Arms are labeled what the code does.** Own-symbol default; cross-sectional corpus
   (the sibling's manas.db depth) only as a separately declared arm.

### 9.2 NSE constraint layer (no sibling equivalent)

NSE microstructure breaks naive OHLC grading in five declared ways; all become
censoring/gating rules in the evaluator:

1. **Corporate-action jumps (the big one — our store is UNADJUSTED).** A bonus/split
   ex-date prints as a giant "drop" and poisons both feature windows and labels.
   Rule: a session with `|close[t]/close[t−1] − 1| > 20%` (beyond the widest 20%
   circuit) is a SUSPECTED CORP ACTION: censor it and every neighbor/event whose
   feature or label window contains it.
2. **Circuit locks.** `high == low` = a locked band (zero discovery; the V00D manifest
   already documents this signature). Locked sessions are censored from neighbor pools
   and from outcome windows.
3. **Long-only executability.** Cash-market NSE swing positions are long/flat; an
   overnight short is F&O-only. PRIMARY verdicts are long/flat; the short arm is
   reported but labeled `fno-only/non-executable` unless an fno gate is present.
4. **Execution lag realism.** Decision at close T, execution at close T+1 (you cannot
   buy the close you just read in T+1 settlement reality). Primary scoring keeps the
   original's close-T basis for source comparability; the declared EXEC-LAG arm scores
   entry close[T+1] → outcome close[T+5].
5. **Liquidity + surveillance floors.** Neighbor examples with 20-session ADTV below
   ₹1 crore, or symbols wearing surveillance flags (ASM/GSM/T2T → ineligible in the
   payload), are excluded from pools and scored events.

### 9.3 Engine change

`classify()` gains an optional `pool_mask` (aligned to the feature index; False =
censored) so the evaluator applies §9.2 without the engine knowing NSE rules. Default
None = uncensored (source-comparable).

## Honesty (amended)

Certain: §1 mechanism, §2 label finding, §9.2 constraint rules trace to OHLC detection
logic already proven in this repo (the V00D manifest documents high==low circuit
signatures; the CA-detector work proved corp actions are real and frequent — 1,598
flagged sessions / 934 symbols in the sibling store). Likely: the 20% corp-action
threshold catches genuine bonuses/splits on the frozen cohort; false positives would be
limit-day sequences, which the circuit-lock rule separately censors anyway.
Unverified: nothing in §9 has run yet — Parts 1–2 gain censoring fixtures, Part 3
applies them; results remain nonexistent by design.
