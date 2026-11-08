# Author "Page 1: Macro & Institutional Flow Dashboard" → beginner version

Source: owner-pasted author wireframe, 2026-11-08 ("Context, not a trigger"). Verdict: adopt the content, not the surface. Every datapoint is kept; each gets a plain label, a visual that answers "is this unusual?", and a hover that keeps the technical name and number. It lands on the existing MARKET screen (the weather step of the routine), not as a new page: the owner's method-first IA puts "how strong is the market, how much risk" in one place, and the flow panel already lives there.

Markers: data status is Certain where a feed exists on disk today; NOT-COVERED rows stay on screen as plain sentences ("not enough history yet"), never as empty tiles.

## 1. Masthead and governance banner

| author | beginner version | why |
|---|---|---|
| `SATMAPS RESEARCH DESK v2.6 [RTX 3060: ORNITH-9B Q8_0 ACTIVE] [DHAN API: TOKEN OK] [ASOF …]` | nav stays as is; right side shows `6 Nov · close` only | GPU/model name and token state are operator telemetry; token status never renders in a UI (security hygiene). They go to LAB › System, as today's build-time line does. |
| `[!] GOVERNANCE BANNER: Context, not a trigger — stamps L0-L2 state vector; never gates or sizes trades.` | one line under the state card: **"These panels describe the weather. They never pick a stock or change your size."** | same rule, said to a person. The L0-L2 wording goes to the hover. |

## 2. Macro regime master strip → the STATE CARD (one component, reused on TONIGHT/MARKET/COMMAND)

The author shows eight labelled cells. The beginner sees one sentence, one visual and one action; the eight cells are the hover/drawer of that card.

| author cell | plain words (body) | visual | hover keeps | data today |
|---|---|---|---|---|
| NIFTY 500 vs 200 SMA: BULL | "The market is above its long-term average" | tick on a 2-state strip (above / below) | 200-SMA, distance % | have |
| 21-EMA CYCLE SWITCH: ON | "…and the short-term trend is up" | same strip, second tick | 21-EMA rule | have |
| STATE: RECOVERY (MBI: GRN) | **hero sentence**: "Market is recovering: 9 days since the washout, more stocks rising" | the breadth river (hero visual) | engine state id, MBI colour, three rules | have |
| ROUTER: CHOPPY_SELECTIVE | "Mood: choppy, be selective" | one of four mood words, coloured chip | router id | have |
| INDIA VIX: 15.4 (LOW) | "Nerves: calm" | band strip with today's dot vs its own last year (low / normal / high) | VIX value, percentile | have |
| HURST (20d): 0.48 | "Trends are not sticking: moves tend to reverse" | 3-word scale (reversing / random / trending) with dot | Hurst value, window | not built (`Unverified:` no nightly Hurst feed) → sentence "not computed yet" until built |
| STOP-TRUST BAND: ACTIVE | "Stops are reliable today" / "Stops are getting hit by noise" | ✓/✗ word | band rule | partial (research only) |
| REGIME: TRANSITIONAL | folded into the hero sentence ("…changing from choppy to rising") | — | regime label | have |
| → action | **"Trade half size tonight."** | — | strike-day rule | have |

## 3. Institutional flow panel → "WHO IS BUYING" (keeps the new FlowPanel, retitled, with the author's additions)

| author | plain label | visual (answers "unusual?") | hover keeps | data today |
|---|---|---|---|---|
| FII INDEX FUTURES LONG SHARE 18.4% [BOTTOM DECILE ACTIVE] | **"Foreign funds are unusually bearish on the index: only 18 of every 100 of their bets are long, the lowest tenth of history."** | sparkline with the shaded bottom band; dot inside the band = "rare" | long %, decile, history window | have (participant OI 2012→) |
| 5d Inflection: RECOVERING (short-squeeze zone) | "…but they have started buying back over the last 5 days (a squeeze can follow)" | small ▲ on the sparkline end | 5-day change in points | have |
| FII vs DII 20-DAY CASH TURNOVER BARS; FII 3d/20d cum; DII 20d cum; DII Z60 +1.42 (STRONG) | **"Domestic funds have been the buyers for a month (₹18,500 cr); foreign funds sold (₹14,200 cr). Domestic buying is stronger than usual."** | 20 paired bars (foreign vs domestic per day) scaled to turnover, with a "usual" band; "stronger than usual" as a word, z in hover | cumulative ₹, z-score, window | partial: history missing before 2026-10-30 → sentence "not enough history yet (needs 20 sessions; have 4)" until FLOW-P1B lands (parked) |
| NIFTY 50 vs SMALLCAP 250 20d spread +6.0% (LARGECAP_LED_DIVERGENCE) | **"Big companies are leading: up 4% this month while small ones fell 2%."** | two-line mini chart or a diverging bar (large ↔ small) | spread %, label | have |
| → "DIIs accumulating Large/Mid blocks via bulk windows" | "Domestic funds are buying large and mid-size blocks" | — | block evidence | have (deals) |
| MF / INSURANCE BLOCK ABSORPTION & CASH POSTURE: Industry cash 4.0%, Active Eq cash 4.6%, Largecap MF cash 4.2%, Smallcap MF cash 14.5% | **"Fund managers are holding a lot of cash in small-cap funds (14.5%) and little in large-cap funds (4.2%): small caps have more fuel waiting."** | four short bars with a "usual" band each | the four percentages, AMFI source | NOT built (AMFI category-split feed) → plain sentence "fund cash levels: not tracked yet" |
| 20d Net Blocks: Largecap +₹3,400 Cr, Smallcap −₹800 Cr | "Block buying: large caps +₹3,400 cr, small caps −₹800 cr this month" | two bars by tier (already on the panel as <₹10 / 10–50 / ≥₹50 cr) | tier totals | have (deals, tiers) |

## 4. Systemic coupling and volatility → "HOW STOCKS ARE BEHAVING"

The author's hardest cells. Picture first, then a word, then the number on hover.

| author | plain label | visual | hover keeps | data today |
|---|---|---|---|---|
| PCA ABSORPTION RATIO (PC1 share 31.4%) [DISPERSION / STOCK-PICKING MODE] | **"Stocks are moving on their own, not as one herd: good for stock-picking."** | a 3-zone strip (herd ↔ mixed ↔ independent) with today's dot and the 55% "herd" line marked | PC1 share, window, 55% threshold | partial (study only) → sentence "not computed nightly yet" until a feed exists |
| Mean pairwise corr ρ̄ 0.38 (Uncoupled) | same sentence; second dot on the same strip | ρ̄ value | partial |
| GARCH(1,1) conditional volatility σ_t 1.42% | **"Prices are about as jumpy as usual."** (calm / usual / jumpy) | band strip, today's dot vs the last year | σ_t, model name | partial (as-of GARCH in research) |
| VCP Dry-Up 0.64 | "Many tight stocks are going quiet before a move" | small histogram of dry-up across the cohort | ratio definition | partial |
| Stop Buffer Multiplier (W7.43) 1.12× | "Give stops 12% more room than usual today" | number as a sentence, with the ×1.12 in hover | multiplier rule id | partial |

## 5. Where this lands in the MARKET wireframe (spec §5.2, updated)

```
│ STATE CARD: hero sentence + breadth river + "Trade half size tonight." + mood chip + nerves strip      │
│ These panels describe the weather. They never pick a stock or change your size.  (hover: L0–L2 rule) │
├ WHO IS BUYING ─────────────────────────────┬─ HOW STOCKS ARE BEHAVING ────────────────────────────────┤
│ foreign index bets: sparkline + rare band  │ herd ↔ independent strip (PCA) · calm ↔ jumpy strip (GARCH)│
│ foreign vs domestic cash: 20 paired bars   │ "stops reliable today" ✓ · "give stops 12% more room"    │
│   or "not enough history yet (4 of 20)"    │ (each a word + strip; numbers on hover)                   │
│ big vs small companies: diverging bar      │                                                          │
│ block buying by size: three bars           │                                                          │
│ fund cash by category: four bars or "not tracked yet"                                                 │
├ ▸ Why this state (8 cells as ✓/✗ sentences) ▸ Nine market gauges ▸ Which setups fire today ▸ Index lines ▸ Where the move is │
```

## 6. Three author claims to keep out of body text

1. "Short-squeeze ignition is statistically overdue" → studies are not vetoes and not triggers; body says "a squeeze can follow", hover shows the base rate if a study exists, otherwise nothing.
2. "DIIs accumulating … via bulk windows" → only when the deals feed shows it that day; the sentence is generated from data, not fixed copy.
3. Any threshold (12–20% band, 55% herd line, Z60 "STRONG" at 1.42) renders as a word on screen and goes into `feature_registry.json` as UNTESTED with its provenance before it ships.
