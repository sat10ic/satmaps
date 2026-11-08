# Presence plus earnings: did it pay?

Attribution-ID: attr-satmaps-presence-validation-20261028-001

**The tested presence/earnings signals did not pay as next-open purchases.** Before-results participation averaged **−2.62%** over five sessions after the assumed costs; the general top-20 participation list averaged **−0.79%**. This is a test of the measurable discovery hypotheses, not a test of an LLM or the proposed intraday conditional entries.

![Results](RESULTS.png)

## What was tested

| Item | Definition |
|---|---|
| Data | Local NSE daily bhavcopy, delivery/trade fields, historical results-meeting intimations and the merged earnings feed |
| Window | 1-Jul through 27-Oct-2026 data; 82 signal sessions |
| Historical population | Reconstructed for each date, using prior-20-session median turnover at least Rs1Cr and existing fund/ETF exclusions; normal EQ for executable observations |
| Discovery | Ten previously discussed exception flags; at least three flags and at least one delivery/ticket-size/total-volume/pocket-pivot flag |
| Before results | Meeting on the next exchange session, with intimation public by the signal day's 23:59 IST cutoff; all qualifying names included |
| General list | Top 20 qualifying names daily, ordered by exception count, delivery z, ticket-size z, then symbol |
| After results | A publicly filed result on the signal session or previous three exchange sessions, plus the participation condition |
| Entry and exit | Next observed session open; fifth holding-session close |
| Friction | Assumed 0.30 percentage points round trip; also checked zero and 1.00 percentage points |
| Mature five-session sample | Signals through 19-Oct; exits through 27-Oct. The showcased 26/27-Oct names do not have mature five-session outcomes |

The ten flags were delivery-value z, average ticket-size z, closing lift, closing range, total-volume z, pocket pivot, daily return relative to ADR, RS21, NR7/inside day and three-session compression. Their thresholds were frozen in [PREREG.md](PREREG.md) before this study computed outcomes. No parameters were optimized to make the test positive. This implements the discussion as a transparent research rule; it is not the separate newly coded weighted `presence.py` policy.

## Results

These are mean returns per signal observation, not compounded portfolio returns. Repeated stocks and overlapping holding periods exist.

| Selection | Complete five-session observations | Signal dates | Mean gross | Mean net | Median net | Net win rate |
|---|---:|---:|---:|---:|---:|---:|
| Before results + presence | 92 | 30 | −2.32% | **−2.62%** | −2.65% | 34.8% |
| General presence top 20/day | 1,538 | 77 | −0.49% | **−0.79%** | −1.69% | 40.2% |
| After results + presence | 857 | 38 | −0.77% | **−1.07%** | −1.11% | 41.0% |
| Volume-only top 20/day | 1,538 | 77 | −1.18% | −1.48% | −1.95% | 37.6% |
| Eligible market baseline | 110,635 | 77 | −0.67% | −0.97% | −1.33% | 36.5% |

All three participation selections lost money even before the assumed friction. Larger assumed costs do not rescue them. There were no missing filled five-session exits in these three selected cohorts. The market baseline has 130 unresolved filled paths; a full-loss bound is recorded in SUMMARY.json rather than treating them as zero returns.

### Earnings-only comparisons on the same dates

Comparisons use equal weight per signal date, to avoid busy earnings dates dominating the inference. This weighting differs from the trade-weighted table above.

| Contrast | Common dates | Mean excess return | Date-block 95% interval |
|---|---:|---:|---:|
| Before-results presence versus other scheduled-results names | 30 | −1.18 percentage points | −3.70 to +1.25 |
| Before-results presence versus all scheduled-results names | 30 | −0.79 percentage points | −2.68 to +1.44 |
| General presence versus volume-only | 77 | +0.68 percentage points | +0.32 to +1.04 |
| General presence versus eligible market | 77 | +0.15 percentage points | −0.20 to +0.50 |
| After-results presence versus other recent-results names | 38 | −0.92 percentage points | −2.58 to +0.09 |

The general participation ranking did better than volume-only selection in this sample. It still lost money, and its advantage over the broader eligible market is inconclusive. The earnings comparisons do not establish positive incremental edge. Intervals are pointwise, from 2,000 five-market-date block resamples with seed 20261028; secondary comparisons are exploratory and not adjusted into a familywise claim of significance.

### Monthly net returns

| Signal month | Before-results presence | Observations | General presence | Observations |
|---|---:|---:|---:|---:|
| July | −1.08% | 29 | −0.35% | 460 |
| August | −0.97% | 46 | −0.50% | 419 |
| September | No qualifying signals | 0 | −0.37% | 420 |
| October, mature signals only | −9.69% | 17 | −2.92% | 239 |

October contains a particularly bad, small pre-results sample; it is not the only losing month. The general list was negative in every examined month.

### Other holding periods

| Selection | 1 session | 3 sessions | 5 sessions | 10 sessions |
|---|---:|---:|---:|---:|
| Before-results presence | −0.47% | −2.10% | −2.62% | −1.34% |
| General presence | −0.66% | −0.85% | −0.79% | −0.70% |
| After-results presence | −0.77% | −1.14% | −1.07% | +0.06% |

Each horizon has its own maturity cutoff. The small positive ten-session post-results average has a negative median and an interval spanning zero; it does not validate a ten-session strategy.

## Why finding runners is insufficient

Of the 92 pre-results observations, **42 reached at least +5% from entry sometime within five sessions**, but only **32 finished profitable after costs** at the fixed exit. The mean five-session adverse excursion was −7.49%. Observing a later high is not evidence that a trader could reliably sell there.

There were real winners and substantial losers: DEEPINDS after the 27-Jul signal returned about +24.33% net, while HATHWAY after the 13-Oct signal returned about −16.05% net despite six exception flags. Both are independently checked against raw exchange bars. Choosing only the winners would conceal the negative average.

Descriptive exception-count buckets and capacity bands are included in [SUMMARY.json](SUMMARY.json). Raising the count is not a validated remedy: the pre-results seven-flag bucket was positive but contained only two observations; the five- and six-flag pre-results buckets were negative. No bucket is promoted. A five-session symbol cooldown also leaves the general and post-results selections negative.

## What this changes in the recommendation

- Preserve unusual-participation and earnings discovery as experimental attention, with counterevidence visible. This study does not justify translating those flags directly into positive-expectancy buy calls or numerical confidence.
- Keep discovery priority separate from execution readiness and capacity. That product distinction remains useful; it is not itself an edge claim.
- Evaluate any future entry, event-quality or reasoning layer against the same archived baselines. No LLM benefit has been established by this test, and a plausible AI explanation cannot replace measured outcomes.

## Quality and verification

The runner loaded 420 sessions and 2,803 historical symbols, then generated 121,692 unique eligible stock-date rows. Latest-session reconstruction matched the saved feature fields across 1,536 stocks, including ADR, compression, pocket pivot, volume z, return/ADR and RS21. Historical NSE filenames are deduplicated by the DATE1 inside the file; legacy header whitespace is covered by a regression test.

The independent verifier imports no production/study return helpers. It recomputed **444,070** holding-period returns and **110,635** five-session high/low excursions directly from raw next-session opens and exchange CLOSE/PREV_CLOSE chains, checked all **121,692** calendar-as-of decisions, and independently reconciled cohort counts, win rates, means and monthly means using Decimal arithmetic. A separate NumPy block-bootstrap implementation agreed with the qualitative inference of the Python-random sampler on the main contrasts. All return checks matched within stored rounding precision. Nine runner tests and four summary tests pass. Evidence: [VERIFICATION.json](VERIFICATION.json).

The calendar audit found isolated suspicious dates and documented their scope in [EARNINGS_TIMING_AUDIT.md](EARNINGS_TIMING_AUDIT.md). The study excludes result-meeting dates not after the intimation date and never manufactures an upcoming calendar from subsequently published results. Post-results rows use only publication timing/identity, not the feed's future return or live-price fields. Source/data hashes are in quality_summary.json and [SOURCE_VERSIONS.json](SOURCE_VERSIONS.json); canonical source modification times precede the run. The +5% touch diagnostic uses the exported six-decimal return precision, with a regression check for floating-point differences caused by arbitrary adjustment-chain scales.

The original source-field definitions are documented by [NSE's security-wise price/volume/delivery archive](https://www.nseindia.com/report-detail/eq_security); announcement-versus-meeting timing is exposed by [NSE's corporate board-meetings filing page](https://www.nseindia.com/companies-listing/corporate-filings-board-meetings). All numerical results here derive from the saved local source files, not online quote pages.

## Limits

- This is a retrospective, narrow-window study, not a sealed out-of-sample validation or a proof that a profitable variant cannot exist.
- It tests next-open time exits, not 15-minute opening-range/VWAP confirmation, signal-high breakout entries, stop/target management or an actual LLM research agent. The local Chartforge data directory contains daily history, not the required multi-month intraday paths. Those execution methods remain unverified.
- Pre-results means meetings on the next exchange session, not the complete one-to-three-session or weekend-event window. Actual surprise quality and statement interpretation are not scored.
- Historical source metadata is reconstructed as-of evidence, not an immutable historical screenshot of every version of an exchange announcement. Cancellations/revisions and vendor publication metadata can have residual errors. ETF classifications are the available reference list; historical company/ticker changes can affect coverage.
- Raw OHLC are combined consistently with exchange previous-close returns. Unresolved extreme scale breaks/missing paths are quarantined and counted; this is not a complete independently audited corporate-action ledger or dividend cash-flow model.
- Costs are declared assumptions, capacity/market impact is not guaranteed, and overlapping observations cannot be summed into account profit. No position sizing or live orders were applied.

## Reproduce

Run from `C:/Users/satta/Downloads/koreanguy`:

```text
python SatMaps/design/presence_validation_2026-10-28/test_build_study.py
python SatMaps/design/presence_validation_2026-10-28/build_study.py
python SatMaps/design/presence_validation_2026-10-28/test_analyze_study.py
python SatMaps/design/presence_validation_2026-10-28/analyze_study.py
python SatMaps/design/presence_validation_2026-10-28/verify_study.py
python SatMaps/design/presence_validation_2026-10-28/plot_results.py
```

**Risks:** Four months, small event cells, retrospective source reconstruction, execution assumptions and untested intraday/AI components limit generalization. The observed negative results provide no basis for calling the proposed raw signals a proven edge. Production selection rules are unchanged by this research.
