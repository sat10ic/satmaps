# RECEIPT - S-37 (G6: predeclared IPO research register + corrected-engine validation)

Attribution-ID: attr-satmaps-s37-ipo-research-20261004-sub01
Date: 2026-10-04 (Asia/Calcutta)
Node: S-37 in `design/build_graph_spec_v1.json`, `owner_gate: true`.
Lane: engine only. No product build, no `ui/`, no staging, no `build_theme_matrix.py`,
no promotion, no `spec_loop --record`, no DEC logged (the owner gate is the orchestrator's).
Status: PHASE 1 register written + sealed BEFORE any outcome; PHASE 2 evaluated on the
corrected engine. **PROVISIONAL / EXPLORATORY - no validated-edge claim.**

## 1. Deliverables (absolute paths)

- Register (sealed): C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/S37_RESEARCH_REGISTER_2026-10-04.json
- Engine: C:/Users/satta/Downloads/koreanguy/SatMaps/tools/s37_ipo_research.py
- Check harness: C:/Users/satta/Downloads/koreanguy/SatMaps/tools/test_s37_ipo_research.py
- Results: C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/S37_IPO_RESEARCH_RESULTS_2026-10-04.json
- Dated cohort (every event row): C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/S37_IPO_COHORT_2026-10-04.json
- Consoles: `tmp/S37_register_console.txt` (first-write transcript), `tmp/S37_evaluate_console.txt`,
  `tmp/S37_test_console.txt`, `tmp/S37_tamper_result.txt`, `tmp/S37_run_status.txt`
- Work-log row: `design/MODEL_WORK_LOG.jsonl`, id `attr-satmaps-s37-ipo-research-20261004-sub01`

## 2. Test command and result

```
cd C:/Users/satta/Downloads/koreanguy/SatMaps
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s37_ipo_research.py --phase register
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s37_ipo_research.py --phase evaluate
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s37_ipo_research.py
```
**78/78 PASS, exit 0.** Evaluate exit 0; register phase exit 0; verify phase exit 0.
Runtime: evaluate ~57 s (panel scan + bootstrap), harness < 10 s.

## 3. PHASE 1 - predeclaration (order binding)

The register was written and sealed at **2026-10-04T14:40:38Z**; the first evaluation
started **after** that timestamp. The engine REFUSES to evaluate unless the seal
verifies, so the order is enforced by code and not only by convention.

- register file sha256 (first write AND after Phase 2, identical):
  `f3ad02782e0868f82b7422ea6064051a8cdd1838aeebfa3827d7c4c2926bd67c`
- register payload sha256 (sealed): `9a3dee4db8b4ba442ffa18920c21f6532f8117c81e1800aee214728fab11fc04`
- seal = sha256 over the canonical payload (json `sort_keys`, separators `,:`, `ensure_ascii`)
- register contents: 5 hypotheses (H1-H5), 14 manual-derived definitions/exceptions traced to
  S48-S52 units, 8 explicit Not-tested items, 12 exclusion/missingness rules, the control
  construction, the 7-key matching scheme, the 10-session purge, the frozen parameter set with a
  `*_trace` note per borrowed constant, and sha256 of every frozen input.

**Predeclared frozen parameters (no outcomes known):** base window grid 10/15/20/25 sessions
(S2-RULE-SETUP-04, 2-5 weeks); depth band arms conventional 20-30 (primary, S2-RULE-SETUP-03),
wide 10-30, broad 5-40, extreme 20-50 (S1-SEC-13); event = close strictly above the trailing
base high (S2-RULE-TM-01) with the NEXT-session-open fill (S-19 E4/E2b); raw stop = base low;
risk floored at 0.10 x ATR20 (S-18 net_r_floored); horizons 5/10/20/40 sessions; cost arms 1x
and 2x declared (S-19); matching without replacement on
`era x regime x adtv x atr x L x depth_bucket x band_arm` within a chronological 75/25
DEVELOPMENT/HOLDOUT split; BH q=0.10.

## 4. PHASE 2 - corrected-engine evaluation

### 4.1 Denominators (full, none hidden)

| item | value |
|---|---|
| IPO identity rows admitted (S-36/S-49) | 199 |
| identities with no dated panel series | 82 (counted, not dropped) |
| identities with a dated panel series | 117 |
| identities with PIT-verified listing session in the series | 83 |
| **independent IPO count with events** | **72** |
| **independent IPO count fillable** | **72** |
| IPO events detected (4 band arms, post-purge) | 890 |
| IPO events no-fill (S-19 E4 tradability refusal) | 1 |
| IPO events fillable | 889 |
| of which primary band `conventional_20_30` | 138 |
| control events detected / fillable | 29,882 / 29,876 |
| **matched pairs** | **874** |
| unmatched IPO events (recorded, never dropped) | 15 |

Exclusion counters (all counted, never silent): `no_breakout_close` 1,206,628,
`no_base_in_band` 783,578, `purged_overlapping` 35,230, `fill_series_BZ` 36,
`sym_series_too_short` 97, `ipo_symbols_without_panel_series` 82, `control_events_no_fill` 6.

### 4.2 Mature-sample coverage and censoring (pending is NOT zero)

Horizon coverage, IPO arm (all bands) / controls actually used:

| H | IPO scored / censored (coverage) | control scored / censored (coverage) |
|---|---|---|
| 5 | 879 / 10 (0.9888) | 868 / 6 (0.9931) |
| 10 | 847 / 42 (0.9528) | 844 / 30 (0.9657) |
| 20 | 798 / 91 (0.8976) | 801 / 73 (0.9165) |
| 40 | 708 / 181 (0.7964) | 721 / 153 (0.8249) |

Every censored row is excluded from its horizon statistic and counted. Check 43 asserts no
censored row carries a zero return and no scored row lacks an exit. Censoring is real here:
181 of 889 IPO events have no mature H=40 window because the panel ends 2026-09-21.

### 4.3 Headline paired statistics (H1/H4, development partition, H=20, primary band)

| statistic | n | mean IPO | mean diff | 90% month-block CI | p (boot) | p (normal) |
|---|---|---|---|---|---|---|
| H1 paired net-R diff, 1x costs | 110 | +0.0963 | +0.1229 | [-0.0084, +0.3525] | 0.0635 | 0.0735 |
| H4 same at 2x declared costs | 110 | +0.0718 | +0.1230 | [-0.0079, +0.3528] | 0.0620 | 0.0732 |
| HOLDOUT single pass, 1x | 11 | -0.0207 | -0.0111 | [-0.1359, +0.3219] | 0.751 | 0.534 |
| HOLDOUT single pass, 2x | 11 | -0.0465 | -0.0117 | [-0.1367, +0.3218] | 0.751 | 0.536 |

Holdout cut session 2026-07-03 (667 development / 222 holdout fillable IPO events). The
development sign is **positive but not significant** (CI lower bound below zero) and the
**holdout does not reproduce it** (11 pairs, mean diff negative). Seed scan (7/42/20260926):
mean diff identical +0.1229, ciLo -0.0085 / -0.0084 / -0.0048 - stable, no seed flips.

### 4.4 Failure rate, MAE/MFE, horizon outcomes

H3 failure rate (share of scored H=20 pairs whose exit was STOP/GAP_OPEN):
IPO 2/110 = 1.82% vs control 6/110 = 5.45%. Directionally consistent with S1-SEC-12's
time-compression failure claim but n is far too small to assert anything.

Arm-level H=20 net R (1x / 2x), primary band `conventional_20_30`:
IPO +0.0726 / +0.0481, MAE -9.52% (-0.387 R), MFE +15.16% (+0.620 R), failure 1.57%,
win rate 44.9%. IPO all bands: +0.1122 / +0.0702, failure 14.2%. Controls used: -0.0169 /
-0.0580, failure 16.1%. H=40 IPO all bands +0.360 / +0.319, controls +0.078 / +0.038.
Risk floor (0.10 x ATR20) was applied to **0** of the 138 primary-band events: raw base-low
risk exceeded the floor on every one, so the floor is present in the engine and was exercised
by check 48 on the arithmetic, but it did not bind on this cohort. No slippage bucket below
0.5 Cr was charged at its true rate because no such bucket exists: names below 0.5 Cr are
charge the 0.5 Cr floor rate exactly as `tools/trade_sim.slippage_per_side` does.

### 4.5 Multiple-test accounting (BH q=0.10, S-19/S-23/S-24 route)

Declared family = band_arm x L x age_band x horizon x cost_arm. Tested: **104 development cells,
36 holdout cells**; expected false count at q=0.10 is 10.4.

- Development survivors (q <= 0.10): **18 cells**. Every one of them sits on **1-6 matched
  pairs** (e.g. `conventional_20_30 / L10 / extended_26_60 / H10 / 1x`: n=6, diff +0.686,
  q=0.0029). These are thin-cell artefacts, not findings.
- Holdout survivors: 10 cells, on **1-2 pairs** each.
- The S-21/S-22 keep rule (`ciLo > 0 AND n >= 250`) is reported as **UNREACHABLE** for this
  cohort (max n per cell is 110), not passed and not failed.
- Conclusion on multiplicity: nothing survives honestly. The apparent BH "winners" are the
  smallest cells in the family, exactly the pattern a q-level cannot police when n is tiny.

### 4.6 Balance report (residual imbalance disclosed, not assumed away)

Matched-pair medians, IPO vs control: ADTV20 Rs 1.367e8 vs 1.351e8; ATR20 Rs 14.53 vs 17.06;
close at signal Rs 308.8 vs 401.4; depth % 14.39 vs 14.61; risk used Rs 53.4 vs 69.6;
panel age 101 vs 162 sessions. Regime counts are identical by construction (BEAR 127, BULL 118,
CHOP 629). Residual: controls are larger and older, so the paired difference is not a clean
price-scale-neutral comparison.

## 5. STRUCTURAL LIMITATIONS (measured, recorded, not smoothed)

1. **The predeclared `fresh` band is EMPTY: 0 events.** Minimum observed listing age at a kept
   breakout is **26 sessions**, maximum 229. Cause: the detector needs a trailing base window of
   at least 10 sessions before a breakout close, and the grid priority is L ascending, so no
   event can be dated earlier than listing session 11 by construction, and in practice none
   earlier than 26. **Consequence: H2 (fresh versus later) is STRUCTURALLY UNTESTABLE, not a
   null result.** Its statistics are reported as `null`, never as 0. The manual's J-curve /
   IPO-Flag first-week structures (S1-SEC-08/09) would need a listing-age-aware detector, which
   S-50 keeps Not evaluated; none was invented.
2. **Population mismatch with the manual's five-week ceiling.** 678 of 889 events have listing
   age > 60 sessions; the manual's conventional IPO base is bounded at five weeks
   (S1-SEC-06 / S2-RULE-SETUP-02). The grid is conditional-on-band, so most of the population
   sits outside the manual's conventional setup. These results are therefore **not a test of the
   manual's setup** and must not be read as one.
3. **Sub-era 2020-2022 is empty.** All 890 events fall in the frozen sub-era val_2023_2026
   because every admitted listing lies in 2025-09-29..2026-09-21. S-19 E3-style era-stability
   evidence is structurally unavailable for this cohort.
4. **Independent-IPO count is 72, not 199.** 82 identities have no dated series in the loaded
   window (S-49 says 82/199 - reproduced exactly) and only 83 identities have a PIT-verified
   listing session. Event counts are therefore also small: 72 independent IPOs generating 890
   events across 4 band arms = ~138 per arm.
5. **No IPO-quality covariate exists to match on.** Subscription, issue size, OFS, float,
   result dates and market/theme remain UNKNOWN for every name (S-49). The matched control can
   be matched on price/liquidity/volatility/regime/geometry only, NOT on demand quality. Residual
   selection bias in the IPO arm is real and unquantified.
6. **No sector/membership filter is used**, so the S-23/S-24 current-membership caveat does not
   touch these numbers; no sector label is attached to any event.

## 6. Engine discipline actually applied

- Costs after the trade: `net = gross - (0.35% + 2 x bucket slippage) x fill/risk` (1x) and the
  exact doubled form (2x), slippage from the `trade_sim` ADTV bucket table
  (`tools/trade_sim.py:58-59,655`). Check 44 and 45 recompute every scored row independently.
- Risk floor 0.10 x ATR20 (S-18 net_r_floored); check 48 verifies the floor is applied exactly
  where raw risk is smaller.
- Next-open fill and the no-fill rule (S-19 E4/E2b): 1 IPO event and 6 control events refused as
  untradable; never scored as zero.
- Circuits and locked bars (S-20 E6): a locked bar (h==l) at/below the executed stop is not
  filled; the exit rolls to the next tradable open, 70-session bound, else `censored` (unresolved),
  never a loss. BZ series excluded from both arms; BE kept (audit sec.5). `-RE` gate A applied to
  both arms.
- Corporate actions (S-20 E5 quarantine branch): every event whose breakout session falls in a
  +/-60-session window of a detected suspect action (open/prev_close-1 <= -0.30) is excluded and
  counted. No unadjusted price is used silently.
- Point-in-time identity: the IPO label is admitted only when the symbol's own panel series
  contains its admitted listing session (or within 3 sessions after); otherwise it is a MISSING
  identity, counted, never substituted. 83 verified, the rest counted as missing.
- Purged overlapping events: one kept event per symbol per band arm, 10-session purge
  (35,230 purged candidates). Check 46/47 verify on the emitted cohort.
- Chronological holdout: 75/25 cut at 2026-07-03, scored once, no re-selection, no parameter
  change; the harness asserts no holdout event precedes a development event (checks 55-58).
- Multiple tests: BH q=0.10 on both bootstrap-p and normal-approx routes, family size and
  expected false count reported (section 4.5).

## 7. Contradictions and open items (RECORDED, NOT SMOOTHED)

- The development paired difference is positive (+0.12 R) with p_boot 0.064, i.e. suggestive
  but NOT significant, and **the holdout reverses sign** on 11 pairs. These two are inconsistent
  in direction; both are reported.
- 18 BH development "survivors" all have n <= 6 while the pre-declared headline cell has n=110
  and does not survive. The multiplicity apparatus is being driven by the thinnest cells; the
  honest reading is that the family has no credible signal at this sample size.
- The seed scan is stable (no flips), so the marginal result is not a seed artefact - it is a
  small-sample artefact.
- The engine's first two runs crashed on wiring bugs (`partition` missing on controls, missing
  `adtv20_inr` in the scored row, `min()` on a generator). Fixed before any number was reported;
  the recorded numbers come from the final clean run. Recorded rather than smoothed.

## 8. Hard rules honored

- **No invented 2R / target / partial exit / R multiple anywhere.** The statistic is net R of the
  realised price path after costs (check 26, check 58).
- **No borrowed buy thresholds.** Every parameter is either traced (`PARAMS[*_trace]`) to a
  receipt/decision, or declared as an S-37 frozen choice. No product threshold was reused.
- **No plan-math change.** Stop = mechanical base low; risk floored exactly as S-18; no plan
  level, sizing, order or signal touched; `build_theme_matrix.py`, `ui/`, staging and
  `tools/trade_sim.py` were read-only (hashes recorded in the register).
- **Discretionary / undefined methods remain Not tested** (8 items, section register): premium
  listing / demand preference, the five broad base types, cheat / tight-area / PDH-ORB entries,
  averaging-up and the 50-EMA exit, issue size / OFS / float, any target.
- **The historical eight-week HOLD (S2-RULE-TM-03) is NOT applied** and is kept distinct from the
  S-43 eight-week PIVOT, which DEC-072/073 keep as "Definition needed" / "Not tested".
- **No promotion.** `config/gates.json` is byte-identical and still sources the preserved gross
  sidecar `design/data/EDGE_TABLE_V2_CELLS.json` (checks 62-64). No ranking, plan, signal, gate,
  UI surface or Lab row was written. The graph node S-37 is left as RUNNING for the orchestrator.
- **No secrets.** No credentials, feeds or tokens used; no new data source admitted.

## 9. Engine-input provenance

Frozen inputs read, with sha256 recorded in the register and re-verified by the harness:
`history/panel_16y.parquet`, `history/regime_16y.parquet`,
`design/data/ipo_identity.json` (199 rows), `design/data/ipo_manual_units.json`
(sha `AA7ECA92...4CE17`, equals the S-48 receipt), `design/data/ipo_manual_coverage_manifest.json`
(sha `D5B7B54E...B5F3`, equals the S-48 receipt), `design/data/S20_CORP_ACTION_QUARANTINE_2026-10-04.json`,
`tools/trade_sim.py`, `config/gates.json`. Checks 27-30 assert the two S-48 hashes still match.

## 10. Verdict for the node done_condition

The done_condition asks for a predeclared protocol, a reproducible dated cohort with
denominators/censoring/coverage, and an independent recomputation/review on corrected-engine
outputs. All four are on disk: a sealed register (hash-verified, order-enforced by code), a
reproducible dated cohort with every event row, full denominators and censoring tables, and a
78/78 independent harness. The gate clauses "if gates or source evidence are insufficient,
record the exact limitation and keep the result exploratory" **APPLY**: the sample is small
(72 independent IPOs, 110 pairs in the headline cell), the fresh band is structurally empty,
most events lie outside the manual's conventional setup window, and no demand-quality covariate
exists. **Result is exploratory and PROVISIONAL. No validated-edge claim. No promotion.**

## 11. Limitations summary for the caller

- 72 independent IPOs / 890 events (138 in the primary band); 874 matched pairs, 15 unmatched.
- Headline: +0.1229 R paired difference at 1x costs, 90% CI [-0.0084, +0.3525], p_boot 0.064 -
  **not significant**; holdout reverses at n=11.
- The `fresh` (<=15 sessions) band has **zero** events: the manual's first-week setups are
  untestable with an admitted detector.
- BH survivors (18 dev / 10 holdout) are all n <= 6 thin cells; treat as noise.
- Era stability, 2020-2022 sub-era evidence, demand-quality matching and premium-listing logic
  are all unavailable or Not tested.
- Failure rate 1.82% vs 5.45% (IPO vs control) is directionally consistent with the manual but
  far too small to assert.
