# Does any single mechanics change turn the saved calls positive?

Attribution-ID: attr-satmaps-ds-mechanics-test-20261104-001

Generated 2026-11-04T18:28:49+05:30 from the snipe ledger through **2026-10-28**. Analysis only; no selection, entry, stop, exit or sizing code was changed. Costs are NSE tier costs. Every row re-uses the same signals; only the named mechanic changes.

Bars are the local NSE bhavcopy. ADR20, the liquidity tier and control membership use only data at or before the signal session; future bars are used only to measure the outcome. CIs are date-cluster bootstrap 95% intervals (2,000 draws; 500 for the recent column).

## 1. Plain-English answer

The recorded baseline is **-0.155R** per filled trade (-0.16 [-0.22, -0.09] (med -0.35, n=3384); 34.1% winners, 34.6% stopped). This reproduces the autopsy's recomputed baseline mean exactly (n=3384); the saved ledger's -0.0687R assumes every trigger fills at the trigger and every name pays the cheapest cost tier.

**No tested mechanic turns the baseline non-negative.** The best single change is **V1 stop floor 2.0 ADR**: -0.063R overall [-0.098, -0.028], and -0.056R in its best state, CHOPPY [-0.099, -0.011] (n=2272, BH q=0.01599). That is a smaller loss, not a fix: the state verdict is **WEAK-IN-STATE**.

The stop-floor gain is **not selection-specific**. Under the best rule the matched random controls improve by +0.127R, while the calls improve by +0.089R; the call-minus-control lift therefore shrinks from +0.042R at baseline to +0.005R. A wider stop helps any same-date name in this sample, so the improvement is a generic mechanics effect, not evidence that the call selection is being repaired.

**V2 and V3 do not help, and the reason is counter-intuitive: the gap-up fills were not the losers.** V3's retained fills improve by +0.062R against the baseline on the same 3,000 calls, but the 384 gap-ups it refuses to chase averaged **+0.466R** under the baseline; the full mean is worse. V2's skipped gap-ups averaged -0.132R versus -0.158R for the kept set, so skipping them does not help either. The entry chase is a real cost per trade, but these gap-through trades were selected winners; avoiding them gives up more than it saves.

The forward paper test must freeze the exact rule and state before the first session, trade it on sessions after this snapshot, and reproduce three things out of sample: (1) the sign of the state mean, (2) the call-minus-control lift does not decay to zero, and (3) the result is not just the generic wide-stop effect measured on random controls. This report is **not** a holdout: every variant was evaluated on the same calls, and V4 chose its components on this sample.

## 2. Variant table (same signals, fixed rupee risk)

Size is `risk / (fill - stop)`; a wider stop buys fewer shares, so each trade keeps the same rupee risk and R stays comparable. Exits are the ledger rule (stop-first, time3, day-5), costs are `tier_costs`. Win % is net R > 0; Stopped % is the share whose exit kind is `stop`; Max DD R is the peak-to-trough fall of the cumulative net R curve with trades ordered by session then symbol.

*Skipped includes calls the variant's entry rule refuses. The JSON `skip_reasons` breaks them down: the baseline has 284 buy-stop misses; V2 adds gap skips; V3 adds limit misses.*

| Variant | Filled | Skipped | Net R mean [95% CI] | Median | Win % | Stopped % | Cost R | Max DD R | Last 12m mean (n) |
|---|---:|---:|---|---:|---:|---:|---:|---:|---|
| Baseline: recorded stop, buy-stop entry | 3384 | 284 | -0.155 [-0.221, -0.093] | -0.35 | 34.1 | 34.6 | 0.101 | 529.92 | -0.155 (3132) |
| V1 stop floor 1.0 ADR | 3384 | 284 | -0.128 [-0.184, -0.071] | -0.24 | 37.0 | 24.6 | 0.079 | 438.34 | -0.130 (3132) |
| V1 stop floor 1.5 ADR | 3384 | 284 | -0.083 [-0.128, -0.037] | -0.13 | 39.8 | 12.1 | 0.058 | 285.64 | -0.083 (3132) |
| V1 stop floor 2.0 ADR | 3384 | 284 | -0.063 [-0.098, -0.028] | -0.09 | 40.8 | 5.5 | 0.044 | 218.82 | -0.062 (3132) |
| V2 no-chase: skip open gap > 0.25 ADR | 2976 | 692 | -0.158 [-0.227, -0.088] | -0.37 | 33.5 | 36.2 | 0.105 | 476.84 | -0.160 (2760) |
| V2 no-chase: skip open gap > 0.5 ADR | 3284 | 384 | -0.159 [-0.226, -0.093] | -0.35 | 33.9 | 35.0 | 0.103 | 528.36 | -0.161 (3037) |
| V3 limit at trigger | 3000 | 668 | -0.172 [-0.244, -0.098] | -0.41 | 33.3 | 38.3 | 0.113 | 526.60 | -0.174 (2772) |
| V4 = v1_2.0 x v2_0.25 (second-order, chosen in-sample) | 2976 | 692 | -0.064 [-0.101, -0.029] | -0.09 | 40.8 | 5.7 | 0.045 | 194.63 | -0.064 (2760) |

*Last 12 months = sessions on or after 2025-10-28; labelled **recent, not a holdout**.*

## 3. Split by router state

Verdict words are restricted to PROMISING-IN-STATE / WEAK-IN-STATE / UNPROVEN / INSUFFICIENT-N. q is Benjamini-Hochberg across all variant x state cells; the FDR level is 0.10.

| Variant | CHOPPY net R [95% CI] | CHOPPY q / verdict | EXPANDING net R [95% CI] | EXPANDING q / verdict |
|---|---:|---|---:|---|
| baseline | -0.126 [-0.213, -0.035] (n=2272) | 0.0120 / WEAK-IN-STATE | -0.215 [-0.306, -0.118] (n=1112) | 0.0032 / WEAK-IN-STATE |
| v1_1.0 | -0.110 [-0.185, -0.033] (n=2272) | 0.0128 / WEAK-IN-STATE | -0.164 [-0.243, -0.085] (n=1112) | 0.0032 / WEAK-IN-STATE |
| v1_1.5 | -0.072 [-0.128, -0.013] (n=2272) | 0.0160 / WEAK-IN-STATE | -0.106 [-0.174, -0.039] (n=1112) | 0.0053 / WEAK-IN-STATE |
| v1_2.0 | -0.056 [-0.099, -0.011] (n=2272) | 0.0160 / WEAK-IN-STATE | -0.079 [-0.135, -0.025] (n=1112) | 0.0124 / WEAK-IN-STATE |
| v2_0.25 | -0.132 [-0.220, -0.035] (n=1964) | 0.0131 / WEAK-IN-STATE | -0.210 [-0.312, -0.103] (n=1012) | 0.0032 / WEAK-IN-STATE |
| v2_0.5 | -0.132 [-0.221, -0.037] (n=2190) | 0.0091 / WEAK-IN-STATE | -0.215 [-0.309, -0.117] (n=1094) | 0.0032 / WEAK-IN-STATE |
| v3_limit | -0.138 [-0.238, -0.032] (n=1999) | 0.0160 / WEAK-IN-STATE | -0.241 [-0.339, -0.137] (n=1001) | 0.0032 / WEAK-IN-STATE |
| v4_best | -0.058 [-0.103, -0.009] (n=1964) | 0.0200 / WEAK-IN-STATE | -0.075 [-0.135, -0.016] (n=1012) | 0.0133 / WEAK-IN-STATE |

*All filled calls join to CHOPPY or EXPANDING; there is no UNKNOWN-state cell in this cohort.*

## 4. Split by lane

| Variant | Lane | n filled | Net R [95% CI] |
|---|---|---:|---|
| baseline | LEADER_PULLBACK | 3384 | -0.16 [-0.22, -0.09] (med -0.35, n=3384) |
| v1_1.0 | LEADER_PULLBACK | 3384 | -0.13 [-0.18, -0.07] (med -0.24, n=3384) |
| v1_1.5 | LEADER_PULLBACK | 3384 | -0.08 [-0.13, -0.04] (med -0.13, n=3384) |
| v1_2.0 | LEADER_PULLBACK | 3384 | -0.06 [-0.10, -0.03] (med -0.09, n=3384) |
| v2_0.25 | LEADER_PULLBACK | 2976 | -0.16 [-0.23, -0.09] (med -0.37, n=2976) |
| v2_0.5 | LEADER_PULLBACK | 3284 | -0.16 [-0.23, -0.09] (med -0.35, n=3284) |
| v3_limit | LEADER_PULLBACK | 3000 | -0.17 [-0.24, -0.10] (med -0.41, n=3000) |
| v4_best | LEADER_PULLBACK | 2976 | -0.06 [-0.10, -0.03] (med -0.09, n=2976) |

*Every saved ledger row is lane `LEADER_PULLBACK`, so this split has one row by construction; it is shown for completeness, not as a second cohort.*

## 5. Matched random controls (same date, same liquidity tier, same mechanics)

For each filled call, up to 10 seeded same-date / same-trailing-tier names with an ADR20 within 0.5-2.0x the call's (nearest by ADR when fewer than 10 qualify) are given a neutral buy-stop at their own signal close, the call's variant stop width in ADR units, and the same exit and cost rules. The lift is the paired call minus control net R. A positive lift is selection; a lift near zero means the mechanic would have earned roughly the same on a random name that day. The ADR band keeps cost-per-R comparable; without it the same mechanic applied to a very low-ADR name produces an artificially tiny R.

| Variant | Paired calls | Calls mean | Control mean | Lift [95% CI] | Lift p | Δ calls vs base | Δ controls vs base |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | 3346 | -0.152 | -0.194 | +0.042 [+0.004, +0.082] | 0.0360 | +0.000 | +0.000 |
| v1_1.0 | 3346 | -0.126 | -0.139 | +0.013 [-0.020, +0.045] | 0.4198 | +0.026 | +0.056 |
| v1_1.5 | 3346 | -0.084 | -0.093 | +0.010 [-0.016, +0.034] | 0.4438 | +0.069 | +0.101 |
| v1_2.0 | 3346 | -0.063 | -0.068 | +0.005 [-0.015, +0.025] | 0.6297 | +0.089 | +0.127 |
| v2_0.25 | 2869 | -0.157 | -0.216 | +0.059 [+0.014, +0.104] | 0.0090 | -0.005 | -0.022 |
| v2_0.5 | 3227 | -0.156 | -0.203 | +0.046 [+0.005, +0.089] | 0.0230 | -0.004 | -0.008 |
| v3_limit | 2877 | -0.178 | -0.220 | +0.041 [-0.003, +0.089] | 0.0700 | -0.026 | -0.025 |
| v4_best | 2869 | -0.066 | -0.074 | +0.008 [-0.013, +0.030] | 0.4518 | +0.086 | +0.120 |

## 6. Paired change vs the recorded baseline

Each pair is the same signal under the baseline and the variant. Only calls filled in both are paired; the variant's full mean above already accounts for the trades it skips, so the two readings are not interchangeable. V2's paired delta is zero by construction: when it fills, it fills exactly like the baseline, so its whole effect is which trades it skips.

| Variant | Paired fills | Δ net R [95% CI] | p |
|---|---:|---|---:|
| baseline | 3384 | +0.000 [+0.000, +0.000] | 1.0000 |
| v1_1.0 | 3384 | +0.027 [+0.009, +0.045] | 0.0020 |
| v1_1.5 | 3384 | +0.072 [+0.042, +0.101] | 0.0010 |
| v1_2.0 | 3384 | +0.092 [+0.054, +0.130] | 0.0010 |
| v2_0.25 | 2976 | +0.000 [+0.000, +0.000] | 1.0000 |
| v2_0.5 | 3284 | +0.000 [+0.000, +0.000] | 1.0000 |
| v3_limit | 3000 | +0.062 [+0.050, +0.077] | 0.0010 |
| v4_best | 2976 | +0.095 [+0.053, +0.136] | 0.0010 |

## 7. What changed, and what did not

* **V4 components (chosen in-sample):** V4 = v1_2.0 x v2_0.25 (second-order, chosen in-sample). This is a second-order test; its row is not an independent confirmation of either component.
* **V1** changes only the stop width. It re-sizes every trade to the same rupee risk, so its effect is the joint effect of a wider stop and a smaller position, not a leverage change.
* **V2** changes only the fill decision after a gap. Skipped trades are counted in `Skipped`; their opportunity cost is not booked as a gain.
* **V3** changes only the fill rule: when the open is above the trigger, a buy limit at the trigger fills only if the day trades back to it (low <= trigger); otherwise the trade is skipped. When the open is at or below the trigger it keeps the baseline buy-stop fill at the trigger. It is a stricter fill-price rule than the baseline.
* **Control separation:** the call-minus-control lift at baseline is close to the autopsy's unmanaged selection lift (+0.042R here vs +0.05R there), which is the expected size. Under the wide-stop variants the lift falls toward zero because the controls improve at least as much as the calls; see the last two columns of the control table.
* **Not tested:** exit changes, partials, trailing stops, target changes, selection changes, position sizing beyond the constant-rupee-risk normalisation.

## 8. Caveats and limits

* This is a replay of a reconstructed ledger, not a pre-session publication; the input snapshot is pinned by sha256 in the JSON artifact. The nightly is still resolving the ledger.
* All variants use the same 3,668 fresh resolved calls. They are not independent: the same symbol can re-enter after five sessions, and the confidence intervals resample whole sessions to respect that clustering.
* Daily OHLC cannot order an intraday stop touch and a same-day recovery; every ambiguous bar is scored **stop-first**, the conservative convention.
* The control is a neutral same-date / same-tier / ADR-band benchmark with the same mechanics, not a matched setup. It separates a mechanics gain from selection only to that degree; the call's trigger is a real breakout level, while the control's is its prior close.
* Last-12-months is **recent, not a holdout**: the ledger only spans about 13 months, so the recent window overlaps almost the whole sample.
* n < 20 or fewer than 5 distinct sessions is INSUFFICIENT-N and must not be read as an edge.
* Analysis only: no live or paper adoption, no rule change, no write to `web/public/data`, no nightly run, no `.env` read, no process on the reserved ports touched.

