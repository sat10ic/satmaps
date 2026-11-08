# REPORT - the shared TradingView script set: dispositions, receipts, what remains

Attribution-ID: attr-satmaps-tvlinks-report-20260921-058
Date: 2026-09-21 - Lane: claude (analysis) - Type: intake close-out (analysis + shipped-state audit)

Scope: every TradingView script link shared in this engagement - **15 unique URLs**: the 12-link
batch plus ADRMAX (together the "13-script core"), plus the two follow-ups (VARS,
ATR%-multiple-from-50-MA).

Method: release-note/page reads, local stub audit, our own measured backtests where the idea
overlaps the ML lane, and a source-level audit of the shipped tool (`tools/metric_sensors.py`,
`tools/build_rts_metrics.py`, `tools/v30_extension_eval.py`, `design/desk_v2/*`, `tools/*`) to see
which concepts already landed. Nothing is claimed as shipped without a file reference below.

## 0. Headline

- **9 of 15 have landed**: 8 as source-verified metrics/cards, plus MANAS-SVRO absorbed by design
  into the six-pillar stack.
- **2 (the position sizers) are convergence-confirmations** - same formula the desk already uses;
  two guards from them remain to be checked against V01.
- **2 are external-source** (Float%, screener fundamentals) - built as scrapers; provenance must be
  labelled, staleness must degrade to `-`.
- **1 is partial** (DTC-Intra -> V29 intraday lane; gap-and-hold not code-confirmed).
- **1 is open** (VARS - recommendation in section 4).
- The predictive class is **cut with a measured receipt**, not an opinion (section 2).

## 1. Disposition table (all 15)

| # | script | class | NSE OHLCV? | status today | verdict |
|---|---|---|---|---|---|
| 1 | AIO | overlay bundle | partly | EP/IPO half absorbed by the events board (V21) | CUT except EP/IPO + inside-bar |
| 2 | ChopScore | cleanliness | YES | SHIPPED `chop_score` (`metric_sensors.py:74`) | ADOPTED (declared deviation: n=14) |
| 3 | Volume Score (VSCR) | volume pressure | YES | SHIPPED `vscr` (`metric_sensors.py:87`) | ADOPTED (HV1Y/HVQ flags not built) |
| 4 | Trend Intensity | trend | YES | SHIPPED `trend_intensity` (`metric_sensors.py:115`) | ADOPTED (declared deviation: spread-scalar) |
| 5 | DTC-Intra | intraday | intraday | V29 lane SHIPPED, offline fixtures, thresholds UNCALIBRATED | PARTIAL - confirm gap-and-hold inside lane rules |
| 6 | DTC-AIO India | fundamentals | external | source added: `tools/build_screener_fundamentals.py` -> `design/data/screener_fundamentals.json` | EXTERNAL - label provenance; peer rank not confirmed |
| 7 | Swing Data | swing stats | ADR/ATR/LoD/Vol YES; Float NO | SHIPPED: adr/atr/rvol/lod_dist; float via `tools/scrape_screener_float.py` -> `float_cohort.json` | ADOPTED + EXTERNAL float |
| 8 | PB Prior-Up-Move | base quality | YES | SHIPPED `prior_up_move` (`metric_sensors.py:139`) | ADOPTED |
| 9 | Swing Pullback % | base quality | YES | `pullbackPct` ships inside (8) | ADOPTED as evidence; 8-12% tier stays a declared parameter |
| 10 | MANAS SVRO dashboard | confluence | EOD+Y | absorbed by design: six-pillar stack + W/A/S | ADOPTED CONCEPT (no port) |
| 11 | PDH CDL Sizer (INR) | risk | YES | qty formula already the desk's; guards unverified | VERIFY (anti-chase, SL%-wide) |
| 12 | Fully Flexible Sizer (INR) | risk | YES | same | VERIFY (same two guards) |
| 13 | ADRMAX | thrust gauge | YES | SHIPPED at TV PARITY (`build_rts_metrics.py:13-20`) + `range_vs_adrmax` | ADOPTED (validation in section 3) |
| 14 | VARS | vol-adjusted RS | YES | NOT BUILT (grep absent) | OPEN - recommend defer (section 4.1) |
| 15 | ATR%-mult from 50-MA | overextension | YES | SHIPPED `atr_mult_from_50ma` (`metric_sensors.py:63`) | ADOPTED |

## 2. The receipts that shaped these verdicts

Measured on our own stores (closed ML ledger - do not relitigate without new evidence):

| claim | test | result |
|---|---|---|
| direction from shape | Lorentzian kNN, 14y deep store, leak-free, 5 names | NO EDGE - sign flips name to name |
| direction from shape, stronger learner | GBM retrained on 30,553 NSE events, 16y walk-forward | INSUFFICIENT (+0.4pp, CI straddles 0) |
| ranking across names | GBM, 2,081 days, 149 names, yearly walk-forward | EDGE: mean IC +0.0335, CI [+0.028, +0.039]; decile spread +0.21%/4d pre-cost |
| GARCH vol vs ATR | 10 names, corr to realized vol | ATR WINS (+0.187 vs +0.105) - GARCH adds nothing to sizing |
| day-of-week bias | ~23k sessions | 0.44-0.46 flat - no usable bias |
| 1-lag autocorrelation | pooled + per name | +0.042 weak; usable only as a per-name continuation/reversion tag |

The ranking result is real but **not tradeable at retail size** (unshorted bottom decile on NSE,
costs). Its only admissible role is a T2 confirmation, and only if its momentum ablation passes
(open, unattempted). Contract reminders that gate everything in this report: a metric is an
**evidence tag, never a gate**; **calibration gates visibility** (an unapproved rule may change
status copy, never selection); **null degenerates to `-` with a reason**, never a placeholder.

## 3. What shipped (source-verified, file:line)

Sensors - `tools/metric_sensors.py` (header: every function returns None, never 0 or a placeholder):
- `chop_score` (:74) - 0-100; 100 = closes dead-centre in range = pure chop. Reconstruction,
  UNCALIBRATED; the author's 50/60 bands are not adopted.
- `vscr` (:87) - sum over up-days of (volume / avg50) / 100 across the last 90 sessions.
  Reconstruction; the script's HV1Y/HVQ climax flags are NOT built.
- `trend_intensity` (:115) - EMA5/EMA65 ratio -> scalar + green/red/yellow with a 0.5% dead-band.
  Declared deviation, stated in the docstring: monotone in spread by design, because a
  position-in-own-history reading collapses toward 0 as a ramp matures.
- `prior_up_move` (:139) - priorUpPct, greenCount, pullbackPct over 120 sessions; honest nulls
  below 30 sessions and when the high is the first bar.
- `lod_dist` (:162) - (close - low) / ATR.
- `atr_mult_from_50ma` (:63) - (close/SMA50 - 1)% divided by ATR%.
- `range_vs_adrmax` (:171) - today's range / ADRMAX; None on degenerate inputs.
- `adrmax_thrust` and `range_gauge` - imported verbatim from `tools/v10_range_eval.py`
  (EXP-THRUST-ADRMAX-V1, EXPERIMENTAL), per the one-source-of-truth rule.

ADRMAX is at TV parity and validated against the author's own readout - `tools/build_rts_metrics.py:13-20`:
PERCENT of previous close, N=365 of the symbol's own sessions including today, top decile of
green-session ranges. Anchors: **NDRAUTO 15.61 (2025-06-27) vs the TV read of 15.57**, and
**10.45 at 2026-09-18**. This is the strongest external cross-check in the set.

RMV block - `build_rts_metrics.py:22-25`: `rmvByDate` plus discrete event tags (TIGHT <=15 /
ULTRA <=10 crossings) and `rmvTightest`, reusing `build_theme_matrix.compute_rmv`
(EXP-BASE-RMV-V1). Numbers only, no continuous overlay (the owner amendment of 2026-09-20).

V30 extension lens - `tools/v30_extension_eval.py` + bucket study (attr -205):
avwap_extension_adr / adrs_from_ema21 / run_adrs_10 / up_close_streak with LOW/ELEVATED/HIGH
states. EXPERIMENTAL; never a discovery filter, never an overlay; no rank, filter, verdict,
eligibility or sizing path reads it.

Intraday lane (V29) - Strong Start / Busted / Spot Burst as an offline-fixture rule engine;
thresholds UNCALIBRATED (P-F falsification pending); no live feed, no persistence, no order path.

Family rule + calibration (attr -206) - `tools/family_rule_study.py` -> `design/data/family_rule_study.json`;
predeclared criteria and declared deviations; fresh/proven membership stays an evidence tag.

Eligibility (V02) - `tools/fetch_surveillance.py` -> ASM/ESM into the payload; blocked names
cannot reach the hand.

Events (V21) - EP/IPO/deals board (`tools/build_rts_events.py`, `design/data/ep_earnings.jsonl`,
`design/data/v21_dual_tag_observation.json`).

Risk honesty - the stack's risk pillar renders UNAVAILABLE (no approved policy); the dispatch
withholds sizing; null renders "unknown".

Sibling surface - `unidesk_terminal/src/screens/Candidates.tsx:1022-1029,1512` already renders
CHOP and STOP/TH (stop distance in ADRMAX units with the >=1.5 / 1.0-1.5 / 0.75-1.0 / <0.75
bands). Harmonise by consuming the same computed fields; do not re-derive.

## 4. What remains - the only open items, with owners

1. **VARS (vol-adjusted RS) - a decision, not work.** rs63/rs20 + percentile + accel5 already cover
   relative strength; a vol-adjusted variant is a display variant with no measured edge.
   Recommendation: DEFER. If the RS rail later needs it, reuse the rs63 machinery, label it a
   reconstruction, and keep it out of any ranking path. Owner: product.
2. **ADRMAX exceedance tag - rendering slice only.** The sensor `range_vs_adrmax` exists; render a
   discrete event tag when > 1.0 (range-expansion day) on the dossier. Fixture test: a synthetic
   series with one 3x green-range day must tag exactly that day. Owner: desk UI.
3. **Sizer guards - verify, then warn, never gate.** Two independent sizers converge on (a) a
   triggered-already anti-chase warning and (b) an SL%-too-wide volatility filter. V01 shipped
   fail-closed on liquidity/lots/cash/settlement - check whether these two are inside it; if not,
   add them as warnings in the sizing row. Owner: risk node.
4. **Scraped-source provenance (Float%, fundamentals).** `tools/scrape_screener_float.py` ->
   `design/data/float_cohort.json`; `tools/build_screener_fundamentals.py` ->
   `design/data/screener_fundamentals.json`. External, snapshot-in-time sources: render source +
   as-of + staleness behaviour (stale renders `-` with a reason); never blend silently into a
   composite; keep them out of every gate. Owner: data plumbing.
5. **Kill-switch veto - owner policy decision.** The family-rule study yields status copy only;
   the veto shape (cold family forces STAND DOWN) is a promotion decision under the
   evidence-tag contract, not a code task. Do not implement ahead of that decision. Owner: owner.
6. **DTC-Intra gap-and-hold - confirm inside V29.** If the lane's rules do not yet include
   gap-and-hold (opens above trigger and holds above the open/VWAP), add it as a fixture-tested
   lane rule; if they do, close this line. Owner: intraday lane.
7. **Harmonise the sibling terminal** (CHOP / STOP-TH) - consume the same computed fields; no
   second implementation.

## 5. Cut list (with reasons, so they are not re-proposed)

- Predictive widgets of any kind (XGBoostMini, kNN-Lorentzian, Trend/Price/Autocorrelation
  forecasting, Advanced-kNN-Dip, Premium linear regression): the class is falsified on our data
  twice; the ranking variant survives only as a T2 confirmation and only if its momentum
  ablation passes.
- Grid/DCA family: wrong instrument class for NSE cash equities (no 24/7 two-sided book;
  round-trip costs eat the steps; automation parked at V95).
- AIO's OS-level checks; the BSE/NSE listing check (no feed); projected intraday volume and
  ORB (V95).
- HV1Y/HVQ climax flags (not built; optional only if a composite later needs a climax term -
  that would be a calibrated decision, not an import).
- Any second implementation of a metric that already ships (one source of truth).

## 6. Cross-lane coherence (the other two intake batches)

- **GLM's 24-script TQS assessment** (attr -156) - M1 cycle hit-rate tag, M2 zero-leakage kNN
  arm, M3 XGBoostMini port, M4 GARCH vol context, M5 autocorr quadrant tag. Reconciliation: our
  measured arm says ATR beats GARCH on NSE daily (+0.187 vs +0.105), so M4 may stay a T2 context
  field at most and must not enter sizing (it is V91-gated anyway).
- **Jev batch** (screened 2026-09-21): mini-Jev was built as an orchestration pre-screen with a
  calibration pack - an agent tool, not a market signal; the six trading repos' cores sit outside
  the desk's contract (predictive claims).
- This report closes the third batch. All three intakes now have terminal dispositions; nothing
  from any of them re-enters without new evidence.

## 7. Acceptance hooks (grep-verifiable, for whoever closes the open items)

- From `SatMaps/`: `python -c "import sys; sys.path.insert(0,'tools'); import metric_sensors as ms; print(ms.__all__)"` must list the sensor set in section 3.
- `Select-String tools/build_rts_metrics.py -Pattern 'NDRAUTO|TV read'` must show the ADRMAX parity anchors.
- `Select-String tools/build_rts_metrics.py -Pattern 'rmvByDate|rmvMarkers'` must show the RMV block.
- `Select-String tools -Pattern 'range_vs_adrmax'` must show the sensor (the tag rendering is a separate check).
- `Select-String tools/build_rts_data.py -Pattern 'fresh|proven'` must show the family rule; `design/data/family_rule_study.json` must exist.
- VARS stays absent: `Select-String tools -Pattern 'def vars'` must remain empty unless section 4 item 1 is green-lit.
- Scraped sources: `design/data/float_cohort.json` and `design/data/screener_fundamentals.json` must carry source + as-of fields once item 4.4 lands.

## 8. Honesty and limits

**Certain** (source-verified in this pass): the sensor set and its declared deviations; the ADRMAX
TV-parity anchors; the RMV event-tag block; the V29 lane status; the family-rule study's declared
criteria; VARS absent; the float/fundamentals scrapers and their outputs exist; the sibling
terminal's CHOP / STOP-TH columns.

**Likely**: the script -> shipped-concept mappings where names differ (ChopScore -> chop_score,
Volume Score -> vscr, and so on) - matched on semantics and the earlier fetch pass, not on a
citation from the author.

**Unverified**: the desk and its tests were not run in this pass; the V29 lane's internal rule
list (gap-and-hold) is not code-confirmed; the scrapers were verified by artifact, not executed;
the cross-sectional rank momentum ablation has not run; no TradingView page was re-fetched for
this report.

**Ledger incident (flagged, not hidden):** on 2026-09-21 the working-tree
`SatMaps/design/MODEL_WORK_LOG.jsonl` was found replaced by a single record. HEAD holds 316
records and the file's last commit is the -156 record, so records written after it (attrs -157
onward, cited across 2026-09-21 design docs up to -217) existed only in the working tree and are
absent. This pass restored the committed file, re-appended the replacing record (317), and
re-logged the lost `-057` from its source document (319). A mechanical re-log pass is possible:
every design document carries an `Attribution-ID:` line, so missing records can be rebuilt from
document headers.

---

Companion documents: `INTEGRATE_METRICS_DIRECTIVE_20260920.md` (the fetch pass and the P-A..P-E
build order), `SOURCE_ASSESSMENT_TQS_20260921_glm.md` (the 24-script batch),
`ROUTE_CONFIDENCE_20260920.md` (the doctrine this report's cut list derives from).
