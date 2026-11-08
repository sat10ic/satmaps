# PA-DIALS Phase A review: adversarial pass before the Phase B funnel (2026-11-01)

**Verdict: GO AFTER FIXES.** Phase B cannot run as the code stands: there is no funnel command. Two problems would also bias stage 4 toward passing: ETFs sit in the stock universe, and the twins use the wrong ATR units for weekly-setup / daily-trigger versions. I found no look-ahead in the detectors, the fill rules, or the costs. The seal holds, apart from one metadata leak in the results-feed loader.

Attribution-ID: `attr-satmaps-pa-dials-review-20261101-001`, `attr-satmaps-pa-dials-gate0-phaseb-20261101-001` (Gate 0 fixes B1/B2/M1/M2/M4/M5/m2 implemented & verified 71/71 in `test_pa_dials.py`).

Scope: `tools/testlab/pa_dials/*`, `tools/testlab/test_pa_dials.py`, `design/data/pa_dials/*` (prereg v3 `a33f7a6a…`, versions.jsonl sha `c1469c09…`, matches the manifest), against `design/agent_briefs/price_action_dials_engine_v2_addendum.md` and `QUANT_EDGE_UPGRADE_SPEC.md` §6.9.

How I checked:
- Read every module line by line.
- Ran the 50 tests: all pass in 38 s.
- Ran a one-bar look-ahead **mutation probe** against the property tests.
- Ran three read-only probes on discovery data. No sealed row was read; the only cache holds 2022-06-01 to 2025-10-31.
- Reproduced two defects on synthetic bars.

Probe scripts (scratch, not deliverables): `C:\Users\satta\AppData\Local\Temp\claude\C--Users-satta-Downloads-koreanguy\787b6bc8-27e8-43d2-a344-185b0031da1a\scratchpad\{mut.py,mut2.py,probe_real.py,probe_syn.py,probe_etf.py}`.

## Findings

| # | Sev | file:line | Defect | Fix |
|---|---|---|---|---|
| B1 | BLOCKER | `pa_dials/cli.py:250` (commands), `cli.py:214`, `funnel.py:30,86,91,104` | **There is no Phase B driver.** The CLI has only freeze, audit, checks, behaviour, null and smoke. The funnel pieces exist but nothing connects them: the ≥40-signal keep, the twin stage at 2,000 sets, the equal-weight setup judgement and the selection hash. `versions.jsonl` is hashed into the prereg, but nothing re-checks the file's sha before reading it; `smoke` reads it unchecked. The 7-CPU-hour run would execute code that does not exist yet and has not been reviewed. | Write a `funnel` command that: (1) runs `require_prereg()`, then checks sha256(versions.jsonl) == `protocol.versions_manifest.sha256` and aborts if they differ; (2) runs every version and keeps `n_signals_A >= 40`; (3) runs stage 1–3 grading, `twin_test(n_sets=2000)` only for s3 passers, and B; (4) runs `judge_setup` on the **universe-A** daily P&L of every version of each setup (state which sets are included); (5) streams rows to disk; (6) hashes the candidate and working-setup lists before Phase C. Review it before launching. |
| B2 | BLOCKER | `engine.py:192` (all EQ series kept), `engine.py:346` (`liquid` has no ETF rule); twin pool `funnel.py:118` | **ETFs are inside the "single stocks" universe.**<br>- Probe: 68 symbols from `regime.etf_symbols()` are liquid in discovery, 3.3% of liquid stock-days.<br>- That includes 13 liquid/gilt funds with median daily range < 0.4% (LIQUIDBEES, LIQUIDIETF, CASHIETF…), and 634 stock-days with ATR < 2 ticks.<br>- In the large tier, ETFs pay a mean statutory cost of **3.15R** at a 1-ATR stop (p99 49.9R); stocks pay 0.081R.<br>- Twins are drawn from this pool, so ETF twins drag twin-set totals down and stage 4 passes too easily. They also inflate the random-entry mean cost (0.28R mean vs 0.10R median). | Exclude `regime.etf_symbols()` and median range < 0.4%, the same rule as `web/tools/regime.py:115`, inside `derive_daily`'s `liquid`. Supersede to prereg v4 with a changelog. Re-run the engine checks, behaviour and smoke. |
| M1 | MAJOR | `funnel.py:138` vs `setups.py:395`, `simulate.py:192` | **The twin ATR is in the wrong units for weekly-setup / daily-trigger versions** (13,083 of the 40,000 spread versions, 33%).<br>- Real `r_atr` and `tgt_atr` are in **setup-chart (weekly)** ATR.<br>- The twin multiplies them by the **daily** ATR (`TR.atr`), so twin stops are about 2× tighter in price and cost more in R.<br>- That biases stage 4 toward passing. The `chart` argument is accepted but never used. | Pass the setup chart and use the weekly ATR of the twin stock at the weekly bar that contains `f-1` (`w_complete`). Alternatively, store the stop and target as % of entry and rebuild them per twin. |
| M2 | MAJOR | `funnel.py:136` → `simulate.py:61` | **Twin IndexError at the censor boundary (reproduced).** Take a limit trade on the last censored signal, filled on the 3rd window bar and held to the cap. Its twin gathers `f+FW+h-1 = T`, giving "index 60 is out of bounds for axis 0 with size 60". Across about 20k limit versions this will very likely abort Phase B mid-run. | For twins, set the fill window to 0, i.e. gather only `f..f+h`, or clip and void rows past `nvalid-1`. Add a regression test. |
| M3 | MAJOR | `test_pa_dials.py:331-376` | **The no-look-ahead property test cannot catch one-bar leaks in four detector families.** A one-bar leak can only show at bar `cut-1`, and the test has 12 cuts × 6 stocks plus one `P`. In the mutation probe these leaks went **undetected**: level clusters (support/breakout/flip events), sweep, candle confirmation (rejection/engulfing). These were **caught**: pivots, BOS/CHoCH, trend pullback, trend line, FVG/demand activation (2-bar leak), BO100 later confirmation (1 of 3 runs). The test also never covers weekly + `trigger=lower`, the higher-trend / pocket / bofail / chop / regime filters, `choch_dn` and trail exits, or `tgt` (next-swing) prices. My manual read found **no actual leak**, so this is a proof gap, not a known bias. | Use the future-replacement test for many P (e.g. every 3rd bar, 30+ stocks). Assert every output column, including `tgt`, `sig_high`, `mid`, `e_tr` and `w`, for weekly + lower trigger and with every filter on. Keep the mutation probe as a test so it fails if a leak is injected. |
| M4 | MAJOR | `variants.py:338-341` | **The BO100 ADR twin is not the one §6.9 registered.** The code uses `atr1.0`, i.e. entry − 1.0 ATR. §6.9 item 2 says confirmation_low − 0.1 ADR, capped at 1.5 ADR, so the pre-registered 4.5%-vs-ADR head-to-head (G22) compares the wrong pair. | `stop_ref="wick"` gives the confirmation-bar low, because `e` is the confirmation bar. Use it with `stop_buf=0.1` plus a 1.5-ATR cap for this version. Record ATR as the stand-in for ADR. Supersede the prereg. |
| M5 | MAJOR | `setups.py:245-246` | **`ma_reclaim_after_failed_bo_at` can fire while price is still below the failed pivot (reproduced).** "Failure" means a close below the zone bottom OR below EMA20. "Reclaim" is any later close above EMA20. When EMA20 sits below the pivot, a bar that still closes under the pivot counts as the reclaim: it fired at t+2 with close 109.98 < pivot 110.28 and EMA20 at 106.4. §6.9 A6 asks for the first close back above the MA that was lost. | Track which level failed. The reclaim must follow a close below EMA20, then a close above it. If the failure was only below the pivot, also require a close back above the pivot. Add a test. |
| m1 | MINOR | `simulate.py:99-108` | Next-open risk-band and `min_stop_pct` voids are decided on the **fill-bar open**. Probe: 90 of 1,307 level-bounce signals opened at or below the stop and were voided, and 379 band voids in total. This is implementable only through NSE's pre-open indicative price. | Disclose this in the rulebook, or decide the band from the signal close and book a gap-through entry as an immediate stop at the open. |
| m2 | MINOR | `simulate.py:137-165` | Locked bars block entries only. A stop on a lower-circuit locked bar is assumed fillable at open − 1 tick. Probe: 34 such bars in 110,921 liquid stock-days, so the effect is negligible. | Defer an exit on a locked-down bar to the next unlocked bar. |
| m3 | MINOR | `engine.py:162-173`, `346` | Back-adjustment uses *later* corporate actions. `MIN_CLOSE` and the tick are applied to adjusted prices, so universe membership depends on future splits. | Apply `MIN_CLOSE` to the raw close. |
| m4 | MINOR (seal, letter) | `engine.py:253-265` | The results-feed loader parses filings dated after `DISC_END`. Sealed-window filing counts enter the calendar-month medians that mark discovery months "unknown" (prices are not involved). | Skip rows with `filing_day > DISC_END` before counting. |
| m5 | MINOR | `behaviour.py:392-427`, `36-47`, `117-123` | The random-walk null resamples bars i.i.d., so it does **not** keep the volatility path; clustering is destroyed. Controls inherit the real line's death bar, so a control can log several breaks per life while a real line logs at most one. The null removes this only to first order. "Away" can be met on the touch bar itself. | Use a sign-flip null that keeps the \|return\| sequence (same vol path). Give controls their own death rule. Score "away" from t+1. |
| m6 | MINOR | `setups.py:101-108` | `prior_move` ignores order. The 20-bar max close over the 63-bar min close can measure a crash from a peak rather than a rise. | Require the low to come before the high. |
| m7 | MINOR | `simulate.py:147-150`, `variants.py:334-336` | BO100 as taught gaps:<br>- The EMA10 trail is live from day 1 on the whole position; §6.9 says "trail the remainder" after the partial at day 3–5.<br>- Only the stop-to-breakeven arm exists; the wait-for-extension arm (G1/G23) is missing.<br>- The E1 buy-stop entry is missing and not listed in `unmapped`.<br>- The alternative no-progress definition (close back inside the base) is missing. | Gate the trail to `d > partial`. Add the missing arms or list them as unmapped. |
| m8 | MINOR | `variants.py:334` | The source cites row "F1" of `breakouts_100_trades_transcript.md`; that row does not exist (grep = 0). | Fix the citation. |
| m9 | MINOR | `design/data/pa_dials/engine_checks.json`, `smoke_results.json` | Engine checks ran under the superseded prereg `2d0ac3ee`; the only change since is the pocket rename. Smoke reached s3 = 0, so **the twin stage has never run on real data**. | Re-run the checks under the current prereg. Force one real twin run in smoke (e.g. a named version with the threshold off) before Phase B. |
| m10 | MINOR | `engine.py:417-419` | If the regime load fails, every day silently becomes UNKNOWN / CHOP and every chop- or regime-filtered version empties. (It loaded correctly in my probe: FLUSH 60, NORMAL 219, RECOVERY 165, STRIKE 51.) | Make the Phase B driver abort on this path. |
| m11 | MINOR | `funnel.py:129` | A twin always enters at the open, while a real limit trade fills at the limit price. The partial-exit cost discount is not mirrored. | Disclose this, or give limit twins the same limit offset in ATR. |
| m12 | MINOR | `setups.py:377-381`, `simulate.py:158-160` | Censoring drops about the last 43 sessions of signals for capped versions, so era 2 is shorter than era 1. The time exit counts from the fill bar, so "5" means 6 bars including the entry for next-open. | Disclose both in the rulebook. |

## Checklist answers

**1. Look-ahead: none found.**
- **Pivots** are flagged at i, using the right window i+1..i+k (`levels.py:28-33`). They become usable only from i+k (`structure.py:24-27`; clusters `levels.py:62`). Signals use the pivot state as of t−1 (`structure.py:83-96`).
- **Higher chart:** a weekly bar is used only after its last day closes (`engine.py:503`, `setups.py:281-283`). The lower trigger is placed at that day's close (`setups.py:362`).
- **ATR** is Wilder on prior bars only (`engine.py:218-240`). It is tested, and the property test also checks it.
- **Index, pocket, breadth, bofail and volz** are all as-of t (`engine.py:287-338, 384-398, 457-462`). The breakout-failure rate counts only breakouts at least 3 sessions old.
- **Property test:** it would *not* catch a one-bar leak in levels/flip/breakout events, sweeps or candle confirmation (see M3). It would catch one in pivots, BOS/CHoCH, pullback, trend line, zones and BO100 confirmation.

**2. Fills: all correct as specified.**
- A limit fills only when a bar trades 1 tick through it, at the limit price, never better on a gap (`simulate.py:72-79`).
- A target needs 1 tick through and is never credited on the bar a limit entry fills (`:143`).
- A hard stop exits 1 tick worse than the stop, or 1 tick worse than the open on a gap (`:137-139, 165`).
- Stop and target in the same bar count as the stop (`:160`). A limit entry and a stop in the same bar count as the stop, because d=0 is included (`:138`).
- A close stop exits at the trigger close (`:141, 167`).
- There is one position per strategy per stock (`:215-232`).
- Locked bars block entries; exits on locked bars are covered in m2.

**3. Costs: correct.**
- `tier_costs` is treated as the whole cost (`simulate.py:33-37`).
- The base is charged on every fill. The tier increment is charged only on market entries and on stop, close-stop, structure and trail exits.
- Limit entries, targets, time / no-progress exits and the partial pay the base only (`:183-188`).
- The `min_stop_pct` dial voids R/entry below the threshold (`:104-107`). At 1.5% it cuts the random-entry mean net from −0.355R to −0.179R.

**4. Random-walk null: fair as a correction for harness bias, but not "same volatility path".**
- The null re-detects lines in each simulated world, so lifetimes and touch counts differ from the real ones by design.
- 40 re-simulations are enough. The Monte Carlo error of the null mean, about null_sd/√40 ≈ 0.1–0.35 pp, is far below the CI half-widths of 2–6 pp.
- The CI pairs a stock-bootstrap of the observed gap with a single null draw. That is conservative.
- The PASS rule (2.5th percentile of the excess > 0) is computed correctly (`behaviour.py:468-477`).
- Current result: 0 of 30 PASS, 6 BELOW NULL.

**5. Funnel arithmetic: correct; the orchestration is missing (B1).**
- Grading is cumulative: ≥30 trades → mean and total > 0 → Sharpe ≥ 0.5 on daily P&L × √252 → twin p < 0.05 → B Sharpe ≥ 0.3. A candidate must also be profitable in both universe-A eras (`funnel.py:14-27`).
- The twin p-value is (1+k)/(1+2000) (`:145`).
- Twins match on date (fill bar ±0), tier, ATR distances (broken for weekly-lower, M1), hold and cost type.
- The configs were hashed before running: versions.jsonl sha `c1469c09…` is in prereg `a33f7a6a…`, and I recomputed the sha. Nothing re-verifies it at run time (B1).

**6. Seal: holds.**
- `guard_range` runs before the cache is checked (`engine.py:118-143, 176-179`). The index feed skips post-`DISC_END` lines by their text alone (`:312-321`).
- The regime loader slices the memmap at `upto=DISC_END` (`web/tools/regime.py:306`).
- The only cached panel covers 2022-06-01 to 2025-10-31. The trade horizon is censored at `nvalid`.
- The one gap is the results-feed metadata (m4).

**7. Spec conformance**
- All ten setups, the detectors and the shared dials are present. The common and as-traded sets match Prompt 3.
- BO100:
  - The breakout bar is skipped. ✓
  - All 5 confirmations plus `any_after_bo` exist. ✓
  - The MA reclaim has its own detector, but it is defective (M5).
  - The time-only partial at day {3,4,5} exists. ✓
  - The no-progress exit at day {3,4} exists. ✓
  - The 4.5% stop is present, but its ADR twin is wrong (M4).
  - `pocket_on` defaults to official Nifty50 AND Midcap150 close > SMA50. ✓ The proxy covers the first ~45 discovery sessions, which is disclosed.
- Named versions cite their sources, except the bad "F1" row (m8).

## Fix order before Phase B

1. B2 (ETF exclusion), then supersede to prereg v4.
2. M1, M2, M5, M4, then M3's stronger test.
3. B1: write the funnel driver with the hash check and a regime abort.
4. Re-run checks, behaviour and smoke, with at least one real twin run.
5. Review the driver diff, then launch.

Risks: these are probe numbers from a 400-stock sample, and I recompute nothing else. M1 and B2 should make stage 4 easier to pass, but I have not measured their effect on real twin p-values (`Unverified`).
