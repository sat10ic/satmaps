# Author "Page 5: R3 Research Lab, Forward-Paper Judge & Rule Audit" → beginner version

Source: owner-pasted author wireframe, 2026-11-08. Verdict: adopt all four blocks (forward-paper judge, study ledger, weekly rule trial, operator debrief) and the governance rule (history ranks, forward paper judges, nothing is ever rejected). It lands on **LAB** (the proof tab), replacing its single 10,967 px scroll with four collapsible sections. LAB may be dense, but every table starts with the sentence it proves, every verdict is a word, and every statistic (N, Neff, q, t, bps, OLS) is a hover.

Data status (Certain): forward-paper lanes exist (45 lanes, almost all with zero resolved fills today, so N is single digits, not 42/68); the R3 study table exists from the pre-fix run and its corrected rerun is parked mid-way (checkpoints 2011–2025 on disk, final table not written); REG30 arms not run; the weekly rule trial and the 2×2 debrief are not built as feeds (the 420-trade audit exists as a document). Every number in the author's page is illustrative and must not render; cells without a feed show "not measured yet" and the gate they are waiting for.

## 1. Governance line (top of LAB, always visible)

| author | beginner version | hover keeps |
|---|---|---|
| `History studies rank hypotheses; frozen pre-09:15 IST forward paper vs matched random controls with BH-FDR (q <= 0.10) is the ONLY judge for lane promotion. Zero 'REJECTED' gates; alpha <= 0 -> MOMENTUM_BETA.` | **"Old data can only rank ideas. A lane earns Buy only by paper trades decided before 9:15, compared with random picks of the same kind, and only once there are enough of them. Nothing is ever thrown out: an idea that merely rides the market is labelled that way and kept."** | BH-FDR q ≤ 0.10, matched-control definition, MOMENTUM_BETA rule, the N gates (100 live, 380 backtest effective) |

## 2. Forward-paper judge → "THE RACE: OUR PICKS VS RANDOM PICKS"

Three lanes drawn as a race chart: one horizontal bar per cohort for "kept per ₹1 risked", a dot for "random picks of the same kind", and under each a progress bar "trades so far / needed".

| author column | beginner cell | hover keeps | data |
|---|---|---|---|
| COHORT / LANE STREAM (LEGACY BOOLEAN FUNNEL / FUNNEL_GRADED [A/B] / MATCHED RANDOM CONTROL) | **Old rules** / **New scoring** / **Random picks (same market, same mechanics)** | cohort ids, the L0–L4 matching definition | lanes exist; graded cohort parked |
| LIVE N 42/100 (42%) | progress bar **"42 of 100 trades needed before size counts"** | W5.17 / W8.07 gate | have (ledger N) |
| AUTOCORR Neff 31.4 (ρ=0.14) | hover only: "effective trades after overlap: 31" | W3.34 | parked |
| EXP (R) +0.21R · PAYOFF 2.42× | bar **"kept ₹0.21 per ₹1 risked"** · chip **"winners 2.4× the losers"** | net-cost definition, payoff | have when fills resolve |
| VS MATCHED RANDOM CTRL +0.19R (+0.41 ADR) | the random dot on the same bar + **"beats random picks by ₹0.19"** | ADR units | parked (controls) |
| BH-FDR q = 0.082 (Pass <0.10) | pill **proof: moderate** (q ≤ 0.10) / **strong** (≤ 0.02) / **not yet** | q value, FDR explanation | parked |
| PROMOTION & SIZING GATE (PAPER-ONLY / PROMISING-IN-STATE / CONTROL ARM) | verdict word via the map: **Paper only** / **Working so far** / **the yardstick** | gate names | have |

## 3. Study ledger → "WHAT WORKED, IN WHICH MARKET MOOD, WITH WHICH SELLING STYLE"

Rows are cells "setup × market mood × selling style". One sentence per row; the bars carry the comparison.

| author column | beginner cell | hover keeps | data |
|---|---|---|---|
| TEACHER / STUDY CELL `CHHIRAG IPO SHALLOW_NARROW (CHOPPY × MANAS_DUAL_TRAIL)` | **"New listings in a tight base · choppy markets · ride-the-20-day exit"** | ids | have (evidence cells, pre-fix) |
| N (Neff) 183 (148) Gate 380 | progress bar **"183 cases (148 after overlap) of 380 needed"** | W3.31 gate | have |
| EXP (R) +0.58R | bar **"kept ₹0.58 per ₹1 risked"** | — | have |
| PAYOFF 5.60× (Luk 8×) | chip **"winners 5.6× the losers (great traders: 8–9×)"** | Luk / Qullamaggie benchmarks | have |
| TOP-5% WIN SHARE 62% | small stacked bar **"the best 1 in 20 trades made 62% of the gains"** | — | have |
| OLS RESID α +52 bps/20d (t = +2.84) | hover only; body shows the alpha class word | regression spec (vs Nifty 500 + momentum) | parked |
| ALPHA CLASS GENUINE_ALPHA / MOMENTUM_BETA (Not Rejected) | word **real edge** / **just riding the market (kept, not rejected)** | W6.04–05 | parked |
| IN-STATE VERDICT | verdict word via the map | raw string | have |
| REG30 ARM 1 vs ARM 3 (Fill 78% vs ≥50% kill) | two rows **"Order wins read by keyword"** vs **"Order wins read by the LLM + base shape"** + chip **"78% were buyable (needs 50%)"** | arm definitions, fill criterion | parked (study not run) → rows show "not run yet; prerequisites ready" |

## 4. Weekly rule trial → "RULES ON TRIAL (every Friday after the close)"

Each rule is one card: a two-sided bar (winners it blocked ← → losers it blocked), a disaster count, a "came back" percentage, and the verdict word.

| author | beginner version | hover keeps | data |
|---|---|---|---|
| `Legacy Base Depth <= 28% Cliff: BLOCKED WIN 14, BLOCKED LOSS 5, SAVED CATASTR 0, 64% re-cleared pivot in 15d, SCRAP CLIFF -> Keep Graded` | **"The old 28%-deep limit blocked 14 winners and 5 losers, saved no disasters; 64% of what it blocked broke out within 15 days. Verdict: scrap it, keep the graded score."** | FN/TP labels, W4.61, probe window | not built (shadow log of skipped signals + 15–20 d probe) |
| `+1R Immediate Breakeven Stop: 19 / 7 / 0, 58% shaken out then hit +5R, LOOSEN -> Delay BE to +2.5R` | **"Moving the stop to cost at +1× risk shook us out of 19 winners (58% went on to 5× the risk) and saved 7 losers. Verdict: loosen; protect cost later or use the 20-day trail."** | archetypes.py:328 conflict note | not built |
| `Runaway Gap >5% / >1.5% Pivot Cap: 2 / 16 / 3 (−8% gap), 12% re-formed, KEEP HARD GATE` | **"The gap rule blocked 2 winners, 16 losers and 3 disasters; only 12% came back. Verdict: keep."** | W2.24 / R47 | not built |

## 5. Operator debrief → "HOW I TRADED (last 30 closed trades)"

| author | beginner version | hover keeps | data |
|---|---|---|---|
| 2×2 matrix GOOD/BAD PROCESS × WIN/LOSS: 11 / 16 / 1 / 2 | a four-cell grid with counts and the words **followed the plan & won · followed the plan & lost (normal) · broke the plan & won (does not count) · broke the plan & lost (the leak: late chases)** | W2.07 / W7.32, edge_stats exclusion, next-trade size cut | not built as a feed (420-trade audit document exists) |
| Gross expectancy +0.52R · friction 0.07R · 13.4% of gross profit (cap 20%) | **"Costs ate 13% of gross profit (limit 20%)"** as a small bar | W7.63 | partial (tier costs exist) |
| Annualized residual alpha vs Nifty 500 +28.4% (>25% OK) | **"Beat the index by 28% a year after costs (needs 25% to be worth your time)"** | W3.48–49 hurdle | not built |
| Operator hours 3.5 h/wk · Loop state SINGLE | **"3.5 hours a week · mistakes are behavioural, the strategy is intact"** | W7.37 single/double loop | owner input |
| Work log sync [APPENDED] | hover only (ops) | path | have |

## 6. Where it lands

- **LAB** = four sections, each collapsed to its headline sentence + one chart: The race · What worked where · Rules on trial · How I traded. The current maturity ladder (45 lanes) becomes the first section's lane list with plain lane names (`CHHIRAG:CHHIRAG_AVWAP_POCKET_TAG` → "Avwap pocket tag (Chhirag)") and verdict words; stamps sized to text.
- **Retired renderings** from other screens (CLASSIC panels, legacy blocks) sit in a fifth section "Retired" with their last date, untouched.
- **Executors**: the LAB brief carries this file; the race chart, the two-sided rule bar and the 2×2 grid are the three visuals to build; parked feeds render "not measured yet" plus the gate they wait for.

## 7. Kept out of body text

q, t, bps, Neff, ρ, OLS, BH-FDR, rule ids, file names: hover and registry only.
