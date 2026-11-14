# Follow-up tests: contraction entry, stop floor, who is buying (14 Nov 2026)

Attribution-ID: attr-satmaps-cloud-followup-tests-20261114-066

**Every result below is EXPLORATORY.** The three hypotheses were formed after looking at the same 15-month window they are tested on, so none of them can be tiered MAKES MONEY or EDGE from this window, whatever it shows. Only the re-run on the store from 2010 (on the local machine) and forward paper can judge them.

Registered before any run in `design/FOLLOWUP_TESTS_PREREG_2026-11-14.md` (md5 0354650095842848e8cd25adccb73fff, last changed 2026-11-14T09:14:33Z; this run started 2026-11-14T09:27:47Z; the script refuses to run if that file changes). Store 2024-12-11..2026-11-13 (476 sessions). Owner approval 14 Nov 2026 (decisions 3, 5, 6). Ranges in brackets are 90% ranges from a 10-session block bootstrap over days. Results are after a 0.40% round-trip cost. "Per trade" = average over trades; "per day" = average over signal days of each day's average. Buy-stop figures are the pessimistic fill-day bound (the day's low may come after the fill) unless stated. "Without top 5" = net R per trade without the five stocks with the most gross R, with those stocks and their share of the gross R (a share over 100% means the other stocks lost gross R in total, so the five best made more than the whole pool; no share is printed when the pool's total gross R is zero or below). Cells with under 30 fills say "too few to read". Research for paper trading only.

Check before reading: this run reproduces study 3 exactly (VCP2 152 fills, -0.193R per trade; insider pool 47 fills, +0.374R; history of big moves 166 fills, -0.018R) and study 1 (average liquid stock 274,062 trades, -0.272R per trade; all 13 other rows match).

## 1. Answers

1. **A1, the contraction pool bought at its 10-session high: no support.** VCP2 with the 5-session-low stop: no support; with the contraction-low stop: no support: better than the 20-session-high order, not shown to make money. VCP3: no support / no support: better than the 20-session-high order, not shown to make money. (EXPLORATORY)
2. **A2, a wider stop floor: it relabels R, it does not improve the trade.** For the average liquid stock, a 1.0-normal-day floor: relabels R only; a 3.5% floor: relabels R only. Net R per trade rises, but the average net return in % of the entry falls. (EXPLORATORY)
3. **A3, who is buying AND a history of big moves:** insiders and C3R: too few to read; rising foreign holding and C3R: no support; either and C3R: no support. Adding the history of big moves made the foreign-holding pool worse, not better. The insider pool split by the rise between the insider's trade and the filing: too few to read (20-session-high order), too few to read (10-session-high order): only 16 of 123 events had risen 5%+ by the filing. The insider and foreign-holding pools alone, the references, meet the numbers of the support test again in this window; they remain short-window leads and are now forward-paper lanes. (EXPLORATORY)
4. **Two forward-paper lanes are frozen** (PI and PS_FII, fingerprint 90507c82955a2f3e); they hold 0 rows tonight because the insider feed ends 2026-11-07 and the shareholding feed 2026-10-30, both before the start rule (signals after the 13 Nov 2026 close). They fill only when the feeds are refreshed on the local machine.

## 2. A1: two contractions in a base, bought at the 10-session high (EXPLORATORY)

Three orders on each first-entry evening, each working 10 sessions: the 20-session high with the 5-session-low stop (study 3, the reference), the 10-session high with the same stop, and the 10-session high with the stop fixed at the low of the last 10 sessions (the contraction itself).

**VCP2** (two contractions inside a base (combo_core VCP2); 288 first entries, 2025-10-15..2026-10-15). On 153 of 288 first-entry evenings (53.1%) the 10-session high equals the 20-session high, so on about half the evenings or more the two orders are the same order and the test changes less than it seems.

| Order | Orders | Fills | Fill rate | Median risk | Reaches +3R | Stopped within 3 sessions | Net R per trade (pess. / opt.) | Net R per day (range) | Excess over same volatility, per day (range) | Without top 5 | Early / late net R per trade | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20-session high, 5-session-low stop (study 3) | 252 | 152 | 60.3% | 6.77% | 18.4% | 11.8% | -0.193 / -0.193 | -0.221 (-0.372 to +0.018) | -0.055 (-0.163 to +0.101) | -0.338 (ATLANTAELE, SHANTIGOLD, BLUESTONE, PSPPROJECT, ICIL) | -0.257 / -0.118 | reference |
| 10-session high, 5-session-low stop | 252 | 177 | 70.2% | 6.42% | 19.8% | 11.9% | -0.203 / -0.203 | -0.249 (-0.429 to -0.019) | -0.054 (-0.216 to +0.128) | -0.322 (ATLANTAELE, BLUESTONE, HAL, ICIL, BEL) | -0.275 / -0.113 | no support |
| 10-session high, contraction-low stop | 252 | 141 | 56.0% | 7.66% | 17.7% | 5.7% | -0.079 / -0.079 | -0.028 (-0.247 to +0.211) | +0.172 (-0.023 to +0.331) | -0.205 (BLUESTONE, SBC, ICIL, AETHER, ENGINERSIN) | -0.249 / +0.099 | no support: better than the 20-session-high order, not shown to make money |

- 10-session high, 5-session-low stop, by quarter of the signal (net R per trade, trades): 2025Q4 -0.396 (46); 2026Q1 -0.453 (15); 2026Q2 +0.006 (56); 2026Q3 -0.187 (60).
- 10-session high, contraction-low stop, by quarter of the signal (net R per trade, trades): 2025Q4 -0.431 (37); 2026Q1 -0.411 (9); 2026Q2 +0.228 (43); 2026Q3 -0.024 (52).

**VCP3** (three contractions inside a base (combo_core VCP3); 70 first entries, 2025-10-15..2026-10-15). On 29 of 70 first-entry evenings (41.4%) the 10-session high equals the 20-session high, so on most evenings the 10-session order is a different, lower trigger. The pool is small (a few dozen fills per order): read its figures as description only.

| Order | Orders | Fills | Fill rate | Median risk | Reaches +3R | Stopped within 3 sessions | Net R per trade (pess. / opt.) | Net R per day (range) | Excess over same volatility, per day (range) | Without top 5 | Early / late net R per trade | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20-session high, 5-session-low stop (study 3) | 64 | 31 | 48.4% | 6.33% | 19.4% | 16.1% | -0.073 / -0.012 | -0.114 (-0.192 to +0.456) | +0.059 (-0.139 to +0.638) | -0.637 (ATLANTAELE, BANDHANBNK, AETHER, HEG, BHARATFORG) | +0.012 / -0.226 | reference |
| 10-session high, 5-session-low stop | 64 | 39 | 60.9% | 6.14% | 23.1% | 20.5% | -0.087 / -0.039 | -0.162 (-0.369 to +0.240) | +0.076 (-0.179 to +0.491) | -0.583 (ATLANTAELE, PSPPROJECT, KROSS, BHARATFORG, WSTCSTPAPR) | -0.039 / -0.183 | no support |
| 10-session high, contraction-low stop | 64 | 34 | 53.1% | 6.56% | 23.5% | 17.6% | +0.026 / +0.026 | -0.056 (-0.255 to +0.331) | +0.160 (-0.140 to +0.445) | -0.557 (ATLANTAELE, PSPPROJECT, KROSS, AETHER, BHARATFORG; 586% of the gross R) | +0.070 / -0.054 | no support: better than the 20-session-high order, not shown to make money |


Reading: the contraction-low stop is the only VCP2 order that loses less than study 3's (-0.079 against -0.193R per trade), but its range per day still includes zero and it does not beat same-volatility stocks with a range above zero; buying at the 10-session high with the 5-session-low stop makes no difference (-0.203R). The contraction lifts the rate of big moves (study 3) without turning it into money on a buy-stop.

## 3. A2: a wider stop floor in study 1 (EXPLORATORY)

Study 1's entry at the next open, stop under the last three days' low (LOW3), half sold at +3R and the rest trailed, 40 sessions; signals 2025-06-17..2026-09-15 (309 days); early before 2026-03-16. Three floors: F05 = floor 0.5 normal day (study 1 as published); F10 = floor 1.0 normal day; P35 = floor max(0.5 normal day, 3.5% of the entry). Every variant holds exactly the same trades (the too-wide rule is judged on the raw stop); only the stop moves. Two ways to count: **net R** (the result in units of the trade's own risk: what a trader risking the same rupees on every trade earns) and **net % of the entry** (the result per rupee put into the stock). A wider stop makes each R bigger in rupees, so R can rise while the money made per rupee falls. Verdict words: "support" = the per-day difference in net % of the entry against the 0.5 floor has a range above zero; "relabels R only" = net R rises but the money per rupee does not; "no support" = net R does not rise.

Six rows that matter (every row and floor of study 1's section 6, 14 rows x 3 floors, is in `design/data/followup_tests.json`, `A2.rows`). Arrows read: the 0.5 floor -> this floor.

| Row | Floor | Trades | Median risk | Stopped within 3 sessions | Net R per trade | Net % of entry per trade | Change in net % of entry per day vs the 0.5 floor (range) | Verdict |
|---|---|---|---|---|---|---|---|---|
| the average liquid stock (every universe stock-day) | F10 | 274,062 | 2.45% -> 3.72% | 44.8% -> 28.4% | -0.272 -> -0.212 | -0.51% -> -0.61% | -0.11 (-0.26 to +0.03) | relabels R only |
| the average liquid stock (every universe stock-day) | P35 | 274,062 | 2.45% -> 3.50% | 44.8% -> 26.2% | -0.272 -> -0.205 | -0.51% -> -0.70% | -0.20 (-0.33 to -0.06) | relabels R only |
| last 3 days' span 0 to 0.8 normal days | F10 | 6,158 | 2.00% -> 3.83% | 57.9% -> 25.2% | -0.464 -> -0.421 | -0.88% -> -1.54% | -0.26 (-0.68 to +0.16) | relabels R only |
| LOW3 stop 0% to 1.5% under the signal close | F10 | 109,649 | 1.61% -> 3.05% | 62.0% -> 34.1% | -0.396 -> -0.283 | -0.57% -> -0.78% | -0.16 (-0.40 to +0.10) | relabels R only |
| in motion and a 5-session move of 20%+ | F10 | 716 | 9.86% -> 9.94% | 17.9% -> 13.3% | +0.161 -> +0.214 | +2.65% -> +2.81% | +0.09 (-0.23 to +0.38) | relabels R only |
| 63-session strength rank 95+ | F10 | 12,659 | 4.37% -> 6.05% | 36.7% -> 23.3% | +0.034 -> +0.076 | +0.45% -> +0.64% | +0.14 (-0.06 to +0.38) | relabels R only |

Across all 28 row-and-floor cells, 0 have a per-day change in net % of the entry with a range above zero; verdicts: no support 6; relabels R only 22.

Reading: for the average liquid stock the 1.0-normal-day floor cuts the stopped-within-3-sessions share from 44.8% to 28.4% and lifts net R per trade from -0.272 to -0.212, but the average net result per trade in % of the entry falls from -0.51% to -0.61% (3.5% floor: -0.70%). The wider stop is hit less often, but each loss is bigger, and the cost is the same 0.40% of the entry whatever the stop: a wider stop only spreads it over a bigger R. For the average stock the higher R is a relabelling. For the strongest stocks (LEADER_95) and the 20%-in-5-sessions movers (MOTION_20) the 1.0 floor raised the money per rupee per trade as well (+0.45% to +0.64%; +2.65% to +2.81%), but the per-day change has a range that includes zero, so by the registered rule it counts as not shown. Rows whose stops were already wide (6%+) are almost unchanged, because the floor rarely binds there.

## 4. A3: who is buying, crossed with a history of big moves (EXPLORATORY)

Insider data in this copy: filings 2026-01-01..2026-11-07; the insider flag exists from 2026-04-01, the foreign-holding change from 2026-05-15. A pool combining both starts at the later date.

**Counts first.**

| Pool | Window | First entries | 10-session-high orders | Fills | 20-session-high orders | Fills |
|---|---|---|---|---|---|---|
| C3R: three or more +10% days in 250 sessions, none in the last five (reference) | 2025-10-15..2026-10-15 | 440 | 390 | 176 | 390 | 166 |
| PI: an insider or promoter market purchase filed in 60 sessions (study 3) | 2026-05-04..2026-10-15 | 123 | 90 | 55 | 90 | 47 |
| PS_FII: foreign holding rose in the latest quarterly filing (study 3) | 2026-06-15..2026-10-15 | 475 | 342 | 143 | 342 | 119 |
| PI_C3R: PI and C3R | 2026-05-04..2026-10-15 | 49 | 41 | 28 | 41 | 26 |
| PSF_C3R: PS_FII and C3R | 2026-06-15..2026-10-15 | 146 | 109 | 40 | 109 | 34 |
| WHO_C3R: (PI or PS_FII) and C3R | 2026-06-15..2026-10-15 | 150 | 113 | 45 | 113 | 39 |

**Results, 10-session-high order** (and the 20-session-high order for comparison with study 3).

| Pool | Order | Fills | Median risk | Stopped within 3 sessions | Net R per trade | Net R per day (range) | Excess over same volatility, per day (range) | Without top 5 | Early / late net R per trade | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| C3R | bs10_l5 | 176 | 10.97% | 10.8% | +0.035 | -0.013 (-0.215 to +0.304) | +0.048 (-0.142 to +0.278) | -0.070 (GVPIL, VERANDA, RATNAVEER, MOREPENLAB, UNIVCABLES; 141% of the gross R) | +0.167 / -0.174 | reference, not a test cell |
| C3R | bs20_l5 | 166 | 11.37% | 12.0% | -0.018 | -0.029 (-0.228 to +0.310) | +0.036 (-0.164 to +0.301) | -0.127 (GVPIL, RATNAVEER, MOREPENLAB, IOLCP, TBZ; 526% of the gross R) | +0.074 / -0.157 | reference, not a test cell |
| PI | bs10_l5 | 55 | 9.38% | 3.6% | +0.286 | +0.536 (+0.371 to +0.692) | +0.524 (+0.258 to +0.713) | +0.005 (STLTECH, PAISALO, MAHSEAMLES, KABRAEXTRU, EBGNG; 86% of the gross R) | +0.425 / +0.252 | reference, not a test cell (meets the numbers of the support test) |
| PI | bs20_l5 | 47 | 9.78% | 4.3% | +0.374 | +0.673 (+0.349 to +0.877) | +0.614 (+0.197 to +0.899) | +0.048 (STLTECH, PAISALO, EBGNG, MAHSEAMLES, KABRAEXTRU; 80% of the gross R) | +0.425 / +0.359 | reference, not a test cell (meets the numbers of the support test) |
| PS_FII | bs10_l5 | 143 | 8.01% | 7.0% | +0.217 | +0.158 (+0.047 to +0.457) | +0.276 (+0.127 to +0.535) | +0.070 (WELCORP, TFCILTD, ASKAUTOLTD, GLAXO, SBCL; 56% of the gross R) | n/a / +0.217 | reference, not a test cell (meets the numbers of the support test) |
| PS_FII | bs20_l5 | 119 | 8.27% | 5.9% | +0.217 | +0.166 (+0.015 to +0.520) | +0.286 (+0.100 to +0.605) | +0.040 (WELCORP, TFCILTD, ASKAUTOLTD, GLAXO, VARROC; 67% of the gross R) | n/a / +0.217 | reference, not a test cell (meets the numbers of the support test) |
| PI_C3R | bs10_l5 | 28 | 10.50% | too few to read | too few to read | too few to read | too few to read | too few to read | too few to read | too few to read |
| PI_C3R | bs20_l5 | 26 | 10.50% | too few to read | too few to read | too few to read | too few to read | too few to read | too few to read | too few to read |
| PSF_C3R | bs10_l5 | 40 | 9.21% | 5.0% | -0.074 | -0.067 (-0.289 to +0.236) | +0.015 (-0.261 to +0.237) | -0.491 (UNIVCABLES, TBZ, KABRAEXTRU, RGL, MEESHO) | n/a / -0.074 | no support |
| PSF_C3R | bs20_l5 | 34 | 9.78% | 5.9% | -0.126 | -0.184 (-0.397 to +0.043) | -0.033 (-0.362 to +0.240) | -0.581 (TBZ, KABRAEXTRU, RGL, MEESHO, ATHERENERG) | n/a / -0.126 | no support |
| WHO_C3R | bs10_l5 | 45 | 9.28% | 6.7% | -0.238 | -0.214 (-0.398 to +0.111) | -0.100 (-0.350 to +0.215) | -0.604 (UNIVCABLES, TBZ, KABRAEXTRU, MEESHO, ATHERENERG) | n/a / -0.238 | no support |
| WHO_C3R | bs20_l5 | 39 | 9.49% | 7.7% | -0.258 | -0.272 (-0.559 to +0.174) | -0.111 (-0.528 to +0.405) | -0.640 (TBZ, KABRAEXTRU, MEESHO, ATHERENERG, TINNARUBR) | n/a / -0.258 | no support |

**The insider pool split by how far the stock rose between the insider's trade and the filing evening** (pre-registered).

Of 123 insider first entries, 107 had risen under 5% between the trade and the filing evening and 16 by 5% or more (13.0%; median +0.0%); 0 had no trade date. On 70 of 123 the first-entry evening is the filing evening; the rest entered the pool later, almost always because the stock was outside the liquid universe on the filing evening and joined it weeks later, often after a run. Measured instead to the first-entry evening (descriptive, not pre-registered), 48 events had risen 5% or more (39.0%) and 75 under 5%. The earlier audit's figure is this same trade-to-first-entry measure; it is a little higher because it picked the triggering filing by filing date alone, so where one stock had several filings on its latest filing day it could take a different trade date from the registered rule (latest trade date). For the question "had the stock already run before I could act", the trade-to-filing measure is the right one: the filing evening is the first evening anyone outside the company can act. So the counts say most of the rise the audit saw came after the filing evening, not between the insider's trade and the filing; the pre-registered split leaves only 16 events in the 5%+ cohort.

| Cohort | Order | Fills | Median risk | Stopped within 3 sessions | Net R per trade | Net R per day (range) | Excess over same volatility, per day (range) | Without top 5 | Early / late net R per trade | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| risen under 5% (trade to filing) | bs20_l5 | 39 | 9.07% | 5.1% | +0.321 | +0.499 (+0.128 to +0.554) | +0.443 (-0.005 to +0.548) | -0.080 (STLTECH, PAISALO, EBGNG, MAHSEAMLES, QUESS; 108% of the gross R) | +0.846 / +0.185 | pool rule: no support; split (needs both cohorts): too few to read |
| risen under 5% (trade to filing) | bs10_l5 | 47 | 9.06% | 4.3% | +0.233 | +0.384 (+0.149 to +0.481) | +0.374 (+0.044 to +0.517) | -0.099 (STLTECH, PAISALO, MAHSEAMLES, EBGNG, QUESS; 117% of the gross R) | +0.846 / +0.107 | pool rule: no support; split (needs both cohorts): too few to read |
| risen 5%+ (trade to filing) | bs20_l5 | 8 | 13.11% | too few to read | too few to read | too few to read | too few to read | too few to read | too few to read | pool rule: too few to read; split (needs both cohorts): too few to read |
| risen 5%+ (trade to filing) | bs10_l5 | 8 | 13.11% | too few to read | too few to read | too few to read | too few to read | too few to read | too few to read | pool rule: too few to read; split (needs both cohorts): too few to read |

Descriptive cohorts by the rise to the first-entry evening (not pre-registered): under 5% 19 / 26 fills, 5%+ 28 / 29 fills (20- / 10-session-high order): too few to read; raw figures in the JSON.

Verdict on the split: too few to read (20-session-high order), too few to read (10-session-high order). Raw figures for every cell are in `design/data/followup_tests.json` (`buystops.A3`).

## 5. The two new forward-paper lanes (owner decision 6)

`web/tools/paper_ledger_who.py` -> `web/public/data/paper_ledger_who.json` (copy in `design/data/`). Frozen 2026-11-14, fingerprint 90507c82955a2f3e (rule text and the code it relies on; the ledger refuses to run if either changes). Lanes: PI (an insider or promoter market purchase of equity FILED in the last 60 sessions (combo_core.pi_flags), first entry) and PS_FII (the latest quarterly shareholding filing published by the evening shows the foreign holding up quarter on quarter (combo_factors.shareholding_flags, PS_FII), first entry). Order, stop, exit and cost: study 3's 20-session-high test, written out in the ledger's `_meta`. Every PI row carries `risen_since_trade` and the tag under5 or 5plus. Read rule: Read a lane at 60 closed trades in the lane; read the PI under5 cohort separately at 60 closed trades of its own. Keep a lane (or the cohort) only if its own mean net R (after the 0.40% cost) AND its mean excess over the same-day average stock (the same order on every universe stock that evening) both have 90% ranges (10-session block bootstrap over signal days, asym_core.boot) above zero. Set 14 Nov 2026, before any signal of these lanes existed.

| Lane | Rows | Waiting | Order working | Closed | Read at |
|---|---|---|---|---|---|
| PI | 0 | 0 | 0 | 0 | 60 closed |
| PS_FII | 0 | 0 | 0 | 0 | 60 closed |
| PI_under5 | 0 | 0 | 0 | 0 | 60 closed |

Feeds: insider filings to 2026-11-07 (6 calendar days before the ledger's session 2026-11-13); shareholding publications to 2026-10-30 (14 days; latest quarter 2026-09-30). Signals count only after the 13 Nov 2026 close, so both lanes start empty; that is correct. They get new events only when these feeds are refreshed, which happens on the local machine.

## 6. Limits

- One window (the same 15 months the hypotheses came from): every result is exploratory.
- Insider filings start in 2026 and the foreign-holding change covers two quarters: every who-is-buying cell is a short-window cell.
- Daily bars only: the fill day's order is unknown; the pessimistic bound is shown (the optimistic is in the JSON, and for A1 in the table).
- The fund screen is the heuristic of study 1; the official list replaces it in the local re-run.
- The A2 "net % of the entry" assumes the same rupees in every trade; net R assumes the same rupees at risk. They answer different questions; the report gives both.

## 7. Files

- Registration: `design/FOLLOWUP_TESTS_PREREG_2026-11-14.md` (written before the run; section 6 = the local re-run)
- Helpers: `web/tools/followup_core.py`; tests `web/tools/test_followup_core.py`
- Tests: `tools/research/followup_tests.py` -> `design/data/followup_tests.json`; this report: `tools/research/followup_report.py`
- Forward paper: `web/tools/paper_ledger_who.py` -> `web/public/data/paper_ledger_who.json`, `design/data/paper_ledger_who.json`
- Local re-run: `tools/research/run_local_2010.py`; tests `tools/research/test_run_local_2010.py`
