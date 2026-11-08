# SatMaps → Edge Generation Engine (EGE) — plan

Attribution-ID: attr-satmaps-mtf-ema50-microstructure-spec-20261031-001
Status: approved 2026-10-31 · **v2 the same evening** after reconciling `QUANT_EDGE_UPGRADE_SPEC.md` (§6.6–6.7) and `EDGE_ENGINE_RESEARCH_DESIGN_2026-10-31.md` — item ledger in `EGE_DOC_RECONCILIATION_2026-10-31.md`. v2 rewrites §E, §F, §G, §I and adds §K; §B–§D keep their text with the corrections listed in §K. Markers Certain / Likely / Unverified · nothing here is PROVEN.

## Context

Owner ask: turn SatMaps into an actual edge-generation engine — institutional footprints, smart-money presence, official NSE/SEBI/NSDL/AMFI per-stock flows (FII/DII/MF/HNI), micro-signals for 1–2 day bursts, classic structures (flags, pennants, VCP, MA pullbacks), SMC/quant signals a retail trader can't compute by hand, modern non-HFT hedge-fund tactics under-used in India, smart financial sense with ample risk for asymmetric reward, portfolio modes ULTRA_HIGH / HIGH / BALANCED. Keep the existing features.

What this session already established (Certain):
- The 27-Oct misses were shape-first engines ignoring the footprint. Fixed: Presence lane (footprint-first rank, whole-universe results-calendar join, nightly hindcast + archive). Replay 26→27 Oct: 13.8% of the list moved ≥1.75 ADR vs 3.2% universe.
- Phase 1 chop study (250 sessions, fillable entries, tiered costs, matched controls, BH-FDR): only **WASHOUT_RSI2** (RSI2<10 or 3 down closes in a strong stock; limit buy close−0.75 ADR; exit first close>SMA5) has robust lift (+0.164R, n 1,085, both halves, ADR-units). Presence buy-stop entry −0.07R (CI<0). Breakout chasing −0.14R; momentum-in-STRIKE −0.24R. EP/dEP starved: results feed missing Dec-2025→Jun-2026. IPO d15–75 +0.35R n 60, heavy-tailed. **Random entries lose in this window; every cell's absolute mean R CI crosses zero — lift ≠ profit.**
- Infrastructure facts: six official NSE sources already ingested per stock (bhavcopy delivery/trades/VWAP, bulk+block deals with client class, SEBI PIT insider incl. pledge events, F&O OI/basis, announcements/board meetings, ASM/ESM/GSM) — all UNTESTED, used as in_play weights / presence chips. `config/risk.json` has `risk_profile` but nothing branches on it; hardcoded copies in `snipes.py:76-80`, `build_setups.py:686`; `portfolio_sim.py:65-71` refuses >1.5L/1%/5%/6. Ledger keyed (session, symbol), no lane. Many detectors computed and consumed by nothing (ibor, stepAsymmetry, floatVelocity, clenow, ER15, sas10). Absent: pennant, flag, cup-handle, gap-and-go, inside-bar cluster, MA-50 lane, 3-weeks-tight; all SMC (OB, FVG, sweeps, BOS/CHoCH, volume-profile POC).

Owner decisions (2026-10-31, Certain): ULTRA_HIGH = 2% risk / 12% heat / 8 positions; **long-only** (no short lane; short-sale/SLB data only as context); flow wave 1 = shareholding + AMFI portfolios + participant OI/FII-DII cash + short-selling/SLB **plus** more sources; Dhan re-auth this week → intraday wave runs in parallel.

## A. Architecture — five layers

| Layer | Exists | Add | Files |
|---|---|---|---|
| 1 Data | 6 official feeds via polite `tools/feeds/nse_http.py` | results backfill; short-selling leg; shareholding; pledge daily; SAST; AMC portfolios; NSDL FPI daily + fortnightly sector; participant OI; FII/DII cash; IPO subscription/anchors; index events; SLB | `tools/feeds/{results_nse,deals}.py`; new `tools/feeds/{shareholding,pledge,sast,amfi,fpi_nsdl,participant_oi,fiidii,ipo_subs,index_events,slb}.py`; `feed_registry`; fixtures in `tools/feeds/test_feeds.py` |
| 2 Signals | `features.py`, `footprint.py` (classes, AVWAP rails), `jlaw_edges._pivot_highs/_lows`, `build_setups.swing_highs`, archetypes | `web/tools/structure.py` (classic + SMC), `web/tools/volprofile.py`, `web/tools/flow.py` (per-stock flow scores), micro-burst tells in `features.stock_features` — every one registered UNTESTED, expressed vs the stock's own normal (D1) | `features.py` (keys only), `registry.py`, `test_structure.py` with a no-look-ahead test |
| 3 Lanes | snipes (LP), archetypes, presence (WATCH), in_play | `web/tools/lanes.py`: each lane = signal + fillable entry + exit + stop + cell key → call WATCH / BUY-STOP / PILOT / STAND ASIDE | `presence.py` consumes lane calls; `archetypes.py` §5.2 day-1 burst fix; `refresh_all.py` step after presence |
| 4 Proof | `study_candidates.py` (matched control, FDR, ADR-unit check), `snipe_ledger.resolve_trade/tier_costs`, `registry.can_promote`, `top_movers_audit` hindcast, `prereg.py` | ledger key gets `lane`; per-lane hindcast; weight fit every 20 sessions; decay demotion; registry gate per lane×cell | `snipe_ledger.py:108` key, `summarize` byLane/byCell; `registry.py:93-97` byCell; `top_movers_audit.py` |
| 5 Allocation | `risk.json` (dead `risk_profile`), hardcoded copies | `web/tools/profile.py` + `profiles{}` in `risk.json`; delete the copies; `portfolio_sim.Limits.from_config` | `snipes.py`, `build_setups.py`, `portfolio_sim.py`, `risk_limits.py`, `guardrails.py`, `w6_common.py:219` |

## B. Flow data — what each source can carry

| Source (official) | Fields | Lag | Per-stock signal | Edge it can plausibly carry |
|---|---|---|---|---|
| Quarterly shareholding (NSE `api/corporate-share-holdings-master` + XBRL — Unverified endpoint) | promoter / FPI / MF / insurance / public %, pledge % | quarter + ≤21 d | QoQ Δ(MF+INS+FPI) as % of float; Δpledge | low as trigger (4 points/yr, stale); slow "owner quality" tilt = cell axis |
| Pledge daily (NSE/BSE pledged-data pages, depository column updated daily — page Certain, CSV Unverified) | pledged % of promoter holding | daily | pledge rising = STAND ASIDE context; pledge release = conviction | veto/context |
| AMC monthly portfolios (each AMC site, ≤10 d after month end — Likely; ~45 layouts) | scheme, ISIN, qty, % NAV | ~10 d | #schemes adding; net MF shares as % float vs own history | medium-low; "fund footprint" axis (test T27, 1–2 month horizon) |
| Bulk/block deals short-selling leg (`deals.py:36`, one line; param value Unverified) | symbol, qty | T+0 | short qty z vs own normal | low; cash shorts mostly intraday |
| SAST (NSE `api/corporate-sast-reg29` — Unverified) | acquirer, % before/after | ≤2 d | promoter creeping acquisition; new 5% holder | medium for event cells, small n |
| NSDL FPI monitor (`fpi.nsdl.co.in` Reports — Certain) | daily gross/net; fortnightly sector flow + AUC | daily / 15 d | sector flow rank × stock FPI QoQ Δ | low, sector-level theme tilt |
| Participant-wise OI (`nsearchives…/fao_participant_oi_DDMMYYYY.csv` — Likely) | FII/DII/Pro/Client long/short | T+0 | market-level only (FII index-fut long ratio) | regime context only; **never a gate** |
| FII/DII cash (NSE `api/fiidiiTradeReact` — Likely) | buy/sell/net | T+0 | none per stock | context line; already rejected as gate (POLYMORPHIC_OVERHAUL:24) |
| F&O ban / MWPL utilisation (daily list Certain; endpoint Unverified) | OI ÷ MWPL per stock | daily | crowding tell: ban-entry/exit days | squeeze context (long-only use: avoid entries into ban) |
| SLB (NSE SLBM — Unverified path) | lend fee, SLB OI | T+0 | fee ≥ 90th pct own normal + OI rising | low (thin market); squeeze context |
| IPO subscription + anchors (NSE IPO API — Unverified) | QIB/NII/retail multiples, anchor names | listing | QIB tercile; MF share of anchors | medium; IPO_WINDOW cell axis; lock-in d30/90 = STAND ASIDE |
| Index events (niftyindices press releases, PDF — Likely; manual list fallback) | add/drop, announce + effective dates | event | announce→effective window | real flow, n ≈ 20–40/yr → LAB |
| Auction / short-delivery | member-only Extranet | — | **REJECT** (not public) |

## C. Signal additions (all EOD-computable, all UNTESTED, D1 own-normal)

**Classic** (`structure.py`, reuse `features.Hist`, `compression`, `pullback_vdu`, `jlaw_edges.weekly_bars`): `flag_at` (pole ≥3 ADR in ≤8 sessions with mean dvz ≥1; flag 3–12 sessions, depth ≤0.5×pole, vol ≤0.7×pole; trigger buy-stop above flag high) · `pennant_at` (same pole; highs slope down, lows slope up, span shrinks ≥40%) · `cup_handle_at` (30–150 sessions, depth 12–35%, handle 5–15 sessions upper third, VDU) · `inside_cluster_at` (≥2 consecutive inside days or 3 in 5 + NR7) · `breakout_confirmed_at` (**`F23 BREAKOUT_CONFIRMED` / `BO100_CONFIRM` (`UNTESTED`, Grade `C`; video ID `5zPGO-10yF0` Unverified):** skip Day-1 breakout bar `Bar 0` after a `>= 30%` / `>= 3 ADR` prior impulse and clean breakout candle `DCR >= 0.70`; trigger `E2`/`E1` only after a confirmation bar in sessions `+1..+3`—`hammer_after_bo`, `engulf_after_nr`, `gap_up_hold`, `ma_bounce_post_bo`, or `ma_reclaim_post_shakeout` (own detector `ma_reclaim_after_failed_bo_at`, **not** `ema50_break_retest_at`)—paired with a no-progress time stop at day 3–4 (as taught; lab default = no close above the confirmation-bar high), partial 1/3 at day 3–5 (time-based only), `pocket_on` axis (default Nifty50 AND NiftyMidcap150 close > SMA50; dials EMA21 / EMA21+rising EMA50 / rising SMA200), and `recent_bo_failure_rate` `C26` universe brake (lab default 10 sessions); tests fixed `4.5%` stop vs ADR-scaled stop `Conflict G22` — stop width is open: our paired dial's ADR-unit CI crosses zero; full detail `QUANT_EDGE_UPGRADE_SPEC.md` §6.9) · `ma50_pullback_at` (rising SMA50/EMA50 with **Determination Zone slope** `(EMA50[t] - EMA50[t-10]) / (10 * ADR20) >= +0.08` and `<= 1` cross in 20 sessions; Weekly Close > Weekly 20 EMA with positive weekly slope; close within 0.5 ADR from a 20-day high ≥3 ADR higher, VDU, RS63 ≥70, reclaim DCR ≥0.6) · `ema50_break_retest_at` (**Break-and-Retest Trend Shift — replacing single-candle `UR_RECLAIM`:** Step 1 full-body displacement break above EMA50 on `dvz >= 1.0` ignored on bar 1; Step 2 `EMA50` slope bends flat/up `EMA50[t] >= EMA50[t-3]`; Step 3 pullback `2–8` sessions later retests `EMA50` from *above* within `0.4 ADR` on `VDU <= 0.65` and holds with `DCR >= 0.60`) · `ema50_overhead_ceiling` (for counter-trend `WASHOUT_RSI2` trades below a flat/falling Daily 50 EMA, the first untapped Daily 50 EMA overhead acts as a take-profit target ceiling; for trend trades, extension `> 3.5 ADR` above Daily 50 EMA vetoes breakout chasing) · `three_weeks_tight_at` (3 weekly closes within 1.5%) · `gap_go_eod_at` (open ≥ prior high + 0.5 ADR, low > prior close, DCR ≥0.7, volZ ≥2).

**Multi-Timeframe 50-EMA Fractal & LTF Trigger (`tf_read.py` + Dhan `W9`, UNTESTED — pre-registered for backtest)**:
- **NSE `5x` Timeframe Ladder (replacing 24h FX/Crypto `4H`):** Because NSE cash trades `375 minutes` (`09:15–15:30 IST`), `4H` prints uneven stub bars (`240m + 135m`). Use the exact `5x` fractal: **`Weekly` (`20 EMA`, 5 days) $\rightarrow$ `Daily` (`50 EMA`) $\rightarrow$ `75-Minute` (`50 EMA`, 5 bars/day) $\rightarrow$ `15-Minute` (`50 EMA` = `50 x 15m` = exact 2-day rolling intraday trend, 25 bars/day)**.
- **LTF Entry Trigger (`ltf15m_ema50_body_reclaim`):** Once price taps a Daily HTF determination zone (`Daily 50 EMA`, `Orderblock`, or `AVWAP`), drop to `15m` (or `5m`) and require a **full candle body close above the LTF `50 EMA`** (`Open` & `Close` or `>= 75%` body above `15m 50 EMA`, `DCR >= 0.65`) to trigger mid-session entry—tested in `W9` against `E1` (Daily High buy-stop) and `E3` (blind passive limit).

**SMC adapted to EOD/India** (`structure.py`, `volprofile.py`): `liquidity_sweep_at` (undercut last k=5 swing low by ≥0.1 ADR, close back above, DCR ≥0.6 — **this is U&R renamed; Phase 1 found no edge on raw E2; test upgraded variant requiring `tz >= 1.2` + `dvz >= 1.2` + `Close > AVG_PRICE` on the sweep bar**) · `bos_choch_at` (BOS = close above last HH in HH/HL sequence = a breakout, HARMFUL in chop; **CHoCH** = first close above last lower high after LH/LL — the only new hypothesis) · `order_block_at` (last down bar before a ≥2 ADR impulse in ≤3 bars that printed BOS; zone = bar low→open; carry its dvz; **First-Touch Only Law (`z97PnFIPoFg`):** signal = **first unmitigated return (`touch_count == 1`)** into zone closing above zone low; zones touched `>= 3` times marked `DEPLETED_SUPPORT` and vetoed for bounce entries, whereas overhead resistance touched `>= 3` times with higher lows counts as supply depletion for `TIGHT_BASE` breakouts) · `fvg_at` (bar[i-2].high < bar[i].low, gap ≥0.3 ADR; first-touch mitigation only; publish own 250-day fill rate in LAB) · `volume_profile` (spread each day's turnover over [low, high] peaked at AVG_PRICE, 0.25-ADR bins, 60 sessions → POC, VAH, VAL, low-volume nodes; signals: acceptance above VAH after ≥10 sessions inside, pullback to POC in uptrend).
- **Hard Intrabar Stop & NSE Bimodal Session Filter (`z97PnFIPoFg`):** Entries require candle-body close confirmation (`DCR >= 0.65` or `15m` body close above `15m 50 EMA`), but stops are always **hard intrabar stops** (never EOD close stops). In `W9` (Dhan intraday), entries are restricted to NSE's two high-liquidity institutional windows (`09:30–10:30 IST` morning discovery and `14:30–15:25 IST` NAV-fixing window), blocking the `10:30–14:15 IST` midday chop zone.

**Micro-burst tells (1–2 day, NSE-microstructure specific)**: T1 LATE_LIFT_DELIV (`LS >= 1.0 ADR`, `dvz >= 1`, `DCR >= 0.7` — 60-session base rate 26% P(+4% next day), fat left tail; `LS` set to `None`/`NaN` for F&O stocks on or after `2026-08-03` per §L closing-auction break; plus **T1b `NAV_FIX_POST_RMS_SWEEP`** on **cash-only / non-auction rows** (`not (fno_flag and session >= 2026-08-03)`): ingesting `LAST_PRICE` from `sec_bhavdata_full`, require `(CLOSE_PRICE - AVG_PRICE)/ADR >= +0.35` in NSE's `15:00–15:30` NAV window AND `(LAST_PRICE - CLOSE_PRICE)/ADR >= +0.15` post-`15:15` retail MIS auto-square-off; `NaN` for F&O rows on/after `2026-08-03`) · T2 WASHOUT_ABSORB (washout + `dvz >= 1.5` + `tz >= 1.2` + `Close > AVG_PRICE` on the down day, `Close > AVG_PRICE` omitted/NaN on F&O auction-close rows) · T3 COIL_TICKETS / KYLE_LAMBDA_INVERSE (NR7/inside, `coil3 <= 1.1`, `tz >= 1.5`, `dvz >= 1.5`, `|ret| < 0.5 ADR` — high institutional delivery absorbed inside a micro price range; `NaN` or split on F&O auction-close rows; scored at T+1..T+3) · T4 DEAL_DAY (net MF/INS/FPI bulk/block buy today, close ≥ deal VWAP, DCR ≥0.6 — clearing FII/PE supply overhang) · T5 SHORT_COVER (F&O: `ret >= 1 ADR`, `fut OI Δz <= -1.5`, backwardation/compressed basis flipping while prior 5d cash `dvz >= 1.0`, excluding `MWPL >= 80%` ban candidates).

**Flow scores** (`flow.py`): `fund_footprint` (z-blend: MF+INS QoQ Δ, scheme-adder count, 20-session net MF/INS/FPI deals ÷ MDVT, dvz persistence) · `promoter_conviction` (open-market buys + SAST creeping + pledge releases − pledge increases, ÷ MDVT) · `fpi_rotation` · `short_covering` (T5 + short-sale z ≥2 prior 5 sessions) · `slb_squeeze` (fee pct ≥90, OI rising, 20-day high) — long-only uses only.

## D. Modern hedge-fund tactics — verdicts

| Tactic | Why retail can't by hand | Data | Implementation | Verdict |
|---|---|---|---|---|
| PEAD / earnings drift | score every filing nightly | results feed (gap to fill); no consensus data | price surprise = day-1 ret/ADR × dvz; enter day 2–5 E1; hold 20 | **KEEP** (merges with dEP) |
| Residual momentum (net of sub-industry + beta) | nightly regressions on 1,500 names | have | 63-day residual vs sub-industry median & Nifty beta | **KEEP as ranker inside lanes** |
| Long-only pairs (laggard reclaim in a sub-industry) | watch every pair | have | spread z ≤ −2 vs peer median, then reclaim DCR ≥0.6 | **LAB** (overlaps WASHOUT) |
| Index inclusion flow | calendar + capacity math | manual list | buy on announce, exit before effective | **KEEP-LAB** (n ≈ 30/yr) |
| Buyback / QIP floor / lock-in expiry | parse filings universe-wide | announcements (have), lock-ins partly | QIP price = support; lock-in d30/90 = STAND ASIDE | **KEEP as vetoes/levels** |
| Flow-following (MF/FPI Δ + deals) | join quarterly + 45 AMC files + deals | partly | `fund_footprint` | **KEEP as cell axis** |
| OI / SLB squeeze (long side) | join OI + SLB + short-sale | F&O have; SLB not | T5, `slb_squeeze` | **MEASURE ONLY** |
| Vol-regime switching (ER / realised-vol pct) | discipline | have | already an axis | **REJECT as switch** (Phase 1); keep as axis |
| Bandy limit-order liquidity provision | hundreds of limit orders nightly | have | WASHOUT E3 | **KEEP — lane 1** |
| Overnight premium (close→open vs open→close per name) | arithmetic on every name | have | 60-day split per name → choose E2 vs E3 per name | **KEEP as entry chooser** (T08) |
| Seasonality (expiry week, results season, budget) | too few samples by eye | have | cell axes | **REJECT as signal; axis only** |
| Intraday ORB / VWAP reclaim / final-hour accumulation | minute bars | Dhan (owner re-auths this week) | W9 in parallel | **KEEP, gated** |
| ML meta-labelling (triple barrier + GBM over our features, purged CV) | ML infra | have (as-of features) | P(win) ranks inside lanes only | **KEEP LAST, ranker only** |
| Kelly / vol-targeted sizing by lane | per-cell stats | ledger | fractional Kelly from CI-low, not mean | **KEEP (layer F)** |

## E. Lanes (v2 — re-prioritised)

Each lane is a versioned strategy: signal + fillable entry + exit + stop + ≤ 2 pre-registered interactions. Lifecycle state DISCOVERED → FORMING → ARMED → TRIGGERED → INVALIDATED / EXPIRED; maturity EXPERIMENTAL → HISTORICALLY_STUDIED → FORWARD_OBSERVED → SUPPORTED / CONTRADICTED (RD §8).

| Priority | Lane | Signal | Entry versions | Exit versions | Control / baseline | Maturity now | Next step |
|---|---|---|---|---|---|---|---|
| 1 | WASHOUT | RSI2 < 10 or ≥3 down closes in a strong stock | E3 limit close − 0.75 ADR with **trade-through fill**; E3b limit at max(confluence floor, close − 0.75 ADR) (QS Model A); E2 | X4 first close > SMA5; X_EMA50 take-profit at an untapped flat/falling daily EMA50 (QS §6.6.3) | matched random; July–Oct presence study | HISTORICALLY_STUDIED (touch-fill, so optimistic) | **W5a re-run** with QS Model A filters as axes (RS63, rsFp, 52w-high proximity, ddr20, confluence, VDU, non-distribution) |
| 2 | EARNINGS_REACTION | results day-1 burst/gap with participation; dEP days 2–8 holding above day-1 AVG_PRICE with inside/NR and volume ≤ 55% of day 1 (QS Model B); PEAD drift | E2; E1 above day-1 high; E1 above flag high (dEP-A) | X6; X3 thirds; medianBurstDays time-stop | post-results-all cohort (−0.59% h5); gap-only | EXPERIMENTAL (results feed gap) | W1 backfill → W5; add earnings-content axis (revenue / operating profit / margin / exceptional items / guidance — a "historical surprise proxy") |
| 3 | IGNITION_1_2D | EOD proxy: presence exceptions + T1 late-session lift + T1b LAST > CLOSE > AVG; intraday: time-of-day-normalised volume acceleration, opening-range hold | E2 next open (EOD); 15m EMA50 body-close and ORB (W9) | exit next close / day-2 close; stretch ≥ 1.8 ADR above 10EMA | presence top-20 (−0.79% h5, n 1,538); volume top-20 (−1.48%) | EXPERIMENTAL | EOD proxy in W5; the real test needs Dhan (W9) |
| 4 | PULLBACK_REACCUM | daily EMA50 3-step break-and-retest (QS §6.6.4); structure variants flag / pennant / VCP / MA20-50 pullback / 3-weeks-tight as labelled variants | E1 above retest-bar high; E3 at EMA50 | X3 thirds; burst exits (QS §5.2) | single-candle U&R (−0.06…−0.17R) as the control | EXPERIMENTAL | W3 detectors (pivot-knowability) → W5 |
| — | PRESENCE | exception stack, six dimensions shown (RD §4) | none — attention only (buy-stop −0.07R, Phase 1; next-open −0.79% h5, July–Oct) | — | — | CONTRADICTED as an entry; attention-only | feeds lanes 2–4 and the weight fit |

Research lanes (experiment sleeve / LAB only until studied): IPO_WINDOW (d15–75 listing-AVWAP reclaim; +0.35R n 60, heavy-tailed) · DEFENSIVE_ROTATION (ETFs + defensive clusters when breadth < 25%, QS 3.2C) · FLOW_PRESSURE continuation vs reversal (two opposite hypotheses, RD §6) · PRE_RESULTS event speculation (current evidence −2.62%, n 92; gap scenario mandatory) · ECONOMIC_LINKS (Stage F) · DEMAND_ZONE / SMC (Stage F axes) · T5a / T5b F&O short-build / short-cover (measure only, long-side use).

## F. Allocation — mandates (v2)

**Contract (RD §9):** a mandate changes **eligibility and allocation** only; entry/exit logic belongs to the strategy version (a different exit = a separately evaluated version). Risk appetite and evidence strength are separate axes; leverage or looser stops do not create expectancy.

| Parameter | BALANCED | HIGH | ULTRA_HIGH |
|---|---|---|---|
| Risk / trade (main budget) | 0.5% | 1.0% | 2.0% (owner) |
| Total heat | 4% | 6% | 12% (owner) |
| Max positions | 6 | 6 | 8 (owner) |
| Entries / day · week | 2 · 6 | 3 · 8 | 4 · 12 |
| Experiment sleeve (heat carved out of total; risk × 0.25) | 0.5% | 2.0% | 4.0% |
| Who may use the sleeve | EXPERIMENTAL / HISTORICALLY_STUDIED calls | same | same, incl. pre-results speculation and IPO |
| Main budget eligibility | SUPPORTED cells only | SUPPORTED | SUPPORTED |
| Capacity | MDVT ≥ ₹20 Cr | ≥ ₹5 Cr | ≥ ₹1 Cr, position ≤ 2% of MDVT, lt10cr costs |
| Gap-scenario loss (reported per position + aggregate) | 8% | 12% | 20% |
| Loss locks day / week / month / peak | −1 / −2.5 / −5 / −10% | −2 / −4 / −8 / −15% | −4 / −8 / −15 / −25% |

All non-owner numbers are `# PROVISIONAL - owner-tunable`. Sizing = fixed declared risk × regime multiplier × brake, then heat, sleeve, capacity and (W7) correlated-cluster caps. **Kelly is off** (`kelly_cap: null`) — a return CI is not a payoff distribution; revisit only with full empirical payoff tails. One allocator; several lane views of one stock combine into one exposure (W7); a missing capital/position input stays missing — never guessed. Existing `AGGRESSIVE` resolves to today's exact numbers until the owner switches. (Sent to W0 as an amendment, 31-Oct.)

## G. Proof protocol (v2)

0. **Pre-register** each lane version (signal, entry, exit, ≤ 2 interactions, horizons incl. explicit 1- and 2-session outcomes for bursts) in `tools/testlab/prereg.py` before any run. Exploration is allowed but labelled; a holdout looked at twice is no longer a holdout — Phase 1 used the full window, so the old last-80 seal is **burnt** for those families; the new holdout is forward paper from 2026-10-31.
1. **Baselines on the same dates:** matched random control, volume-only top-20, simple 20-day breakout, existing presence, and the July–Oct presence study. Lift over a losing baseline is not enough: report **absolute net R** and the payoff distribution (p05, p95, profit factor; MFE as a statistic only).
2. **Fill realism:** a limit fills only on trade-through (low ≤ limit − 1 tick; sensitivity at − 0.05 ADR), never on touch; stop and target in the same bar resolve to the stop; gaps fill at the open; circuit-locked days do not fill; tiered costs + slippage.
3. **Statistics:** sequential date splits with purging of overlapping labels; uncertainty clustered by date **and** stock (and event where relevant); normalisers fit on training data only; BH-FDR cumulative across all pre-registered cells; partial pooling across sparse cells (no hundreds of tiny cells).
4. **Discovery metrics (nightly hindcast):** recall before the move, precision at the fixed attention budget (rows shown), lead time, false alerts, plus a sampled random-control stream to measure blind spots.
5. **Forward evidence = frozen pre-session decisions with simulated fills (paper).** Funded trades are not required to promote. Ledger key `(session, symbol, lane)` + `version` + `cell` + `mandate`.
6. **Maturity gate (machine-checked):** HISTORICALLY_STUDIED after a pre-registered study; FORWARD_OBSERVED while the paper ledger accumulates; **SUPPORTED** when the lane (with pooled cells) shows absolute net R CI-low > 0 on forward paper with adequate effective sample size and last-12-month ≥ 0, source cited; **CONTRADICTED** on decay (rolling-12m ≤ 0) — rows say so. Only SUPPORTED uses the main budget; the experiment sleeve carries the rest.
7. **Retire, don't rescue:** a failed hypothesis is revised with a stated mechanism or retired; no searching exits until one looks positive. The 26→27-Oct names are coverage regression fixtures, not training targets.

## H. UI (no new tabs; FLASH / CONTEXT / DRAWER grammar; blue = ACT only)

Top band: profile switch BAL / HIGH / ULTRA showing risk % + heat (size only) · COMMAND Presence panel: new stack chips FUND, PROMOTER, DEAL, SWEEP, OB, COVER (≤3 per row); below it one lane row per call (WATCH / PILOT / BUY-STOP / STAND ASIDE) · Drawer: structure ticks (CHoCH/BOS), OB/FVG zones, POC/value-area band on the hero; flow strip (quarterly MF/FPI/promoter bars, deal markers) at CONTEXT level · MARKET: one FII/DII + participant-OI context line, labelled not a gate · IPO: subscription/anchor fields, lock-in dates as STAND ASIDE reasons · LAB: per-lane/cell ledger, FDR table, FVG fill rates, weights fit date, demoted signals.

## I. Build order (v2)

| Stage | Scope | Owner | Done-test | Deps |
|---|---|---|---|---|
| W0 (running) | mandates (`profile.py`, `risk.json.profiles`, experiment sleeve, Kelly off, gap scenario), ledger key with lane, registry byCell; delete hardcoded copies | Sonnet; Opus review | suite ≥ 1,038 green; AGGRESSIVE sizes identical; sim accepts ULTRA | — |
| W1 (running) | results backfill Dec-25→Jun-26; short-selling leg; shareholding; pledge; SAST — all rows bitemporal (`published_at`, `first_seen_at`, hash) | Sonnet | month/quarter coverage; `rows_as_of` replay test | — |
| **A** | **Decision record**: schema (`design/data/decisions/<session>.jsonl`), lifecycle + maturity states, Interesting / Actionable / Suitable, dispositions for every candidate, archive; COMMAND, drawer, EP, IPO, theme cards read it; UX U1–U3 (glossary, TONIGHT routine, row anatomy) ride on it | Sonnet; Opus review | one archived decision renders identically on every surface; failed/stale runs never show as "no opportunities"; every candidate has a disposition | W0 |
| **W5a** | WASHOUT re-run: trade-through fills, conservative same-bar rule, date + stock clustering, absolute net R; QS Model A filters as axes; X_EMA50 exit; confluence-floor limit | Sonnet; Fable verifies | prereg first; report shows touch vs trade-through difference | W0 |
| W9 (parallel, from Dhan re-auth) | minute-bar collection (90-day chunks, survivorship audit, event panels + matched controls, reuse the Chartforge adapter/cache); 5× ladder W / D / 75m / 15m; time-of-day-normalised volume; session decomposition | Sonnet | coverage table by date × instrument; no second credential store | owner re-auth |
| W2 (parallel) | AMC portfolios with the ownership-engine rules (ISIN, aliases, scheme vs AMC, adjusted quantities, active vs index), NSDL FPI, participant OI, FII/DII, SLB, F&O ban/MWPL, IPO subscription, index events, earnings-content parser (XBRL results) | Haiku + Sonnet | coverage + lag per feed; dedupe fixtures | W1 |
| W3 | six-dimension rows + sequence state (impulse → pause → contraction → reclaim/failure, change points), price response per participation, pivot-knowability rule, structure variants (flag, pennant, VCP, MA pullback, 3WT, EMA50 break-retest), micro tells T1 / T1b / T3, theme follow-through and laggard axes | Sonnet | no-look-ahead incl. a pivot-confirmation fixture; replay chips | A, W1 |
| W5 | first three families: EARNINGS_REACTION, IGNITION_1_2D (EOD proxy), PULLBACK_REACCUM; axes (rsFp, ddr20, SAS10, MAX/IVOL, EMA50 zone, theme_FT, laggard); exit versions (burst exits, medianBurstDays); research lanes measured | Sonnet; Fable verifies | prereg; baselines; absolute net R; FDR | W3, W5a |
| W7 | mandate simulation: one allocator, experiment sleeve, gap scenarios, correlated clusters, one exposure per stock | Sonnet | per-mandate drawdown, gap-loss and lock hits | W5 |
| D | investigator (DISCOVERY_REASONER): universe search, dossiers, filings diff, peers, Chartforge charts, countercase, recruit outside READY/WATCH; frozen decisions vs deterministic baseline | Sonnet + stronger reviewer | ≥ 20 live sessions of hindcast first; same-coverage comparison | A, W7 |
| F | expansion only where evidence improves a declared criterion: SMC axes (labelled estimates), economic links, ownership-conditioned entries, SEBI masked FPI research data, ML three-outcome models with calibration | Sonnet; Opus review | beats the simpler version on forward evidence | D |

## K. v2 corrections to §B–§D (from the reconciliation)

- **Wording:** every flow element is labelled *disclosed* (deals, holdings, filings) or *inferred* (delivery, tickets, late-session price). Rename `fund_footprint` → "disclosed fund adds" and `promoter_conviction` → "promoter open-market buys"; ESOP allotments, gifts and transfers are not purchases. LS measures where the last half-hour traded versus the day's VWAP — price location, not proof of buying.
- **Volume profile** from daily turnover is an *estimated* profile, labelled as such; an observed profile needs minute data.
- **FVG:** fill rate is a statistic, not a trade — test continuation, retracement and failure separately.
- **T5 conflict resolved:** T5a SHORT_BUILD_INTO_DELIVERY (fut OI Δz ≥ +1.5, basis compressing, cash dvz ≥ 1) and T5b SHORT_COVER (OI ↓ with price ↑); measure only.
- **T3 / KYLE_INVERSE / COIL_TICKETS** are one definition (dvz ≥ 1.5, tz ≥ 1.2, range ≤ 0.45 ADR at a rising MA/AVWAP).
- **Vetoes:** pledge rising, lock-in d30/90 and QIP floor were unmeasured → axes. Circuit-locked, ASM stage ≥ 2 and below-capacity stay hard (execution restrictions). STRIKE-for-WASHOUT and CHOP-for-breakouts are measured cell outcomes, shown with their numbers.
- **§D framing:** drop "under-used in India" — there is no evidence either way.
- **New sources:** SEBI trade-wise FPI data (6-month lag, masked) as research data; earnings-content parser (W2).
- **Measured facts now in the plan:** July–Oct presence study (presence top-20 −0.79% h5, pre-results −2.62%, post-results −1.07%; reached +5% within 5 sessions 42.8% vs universe 27.9%); theme follow-through IC +0.0249 (NW t 2.96) and theme-leader IC −0.0198 (NW t −3.50); E3 touch-fill optimism.

## J. Risks and rejections

Reject: FII/DII aggregate or participant OI as an entry gate; ER/seasonality as standalone switches; PRESENCE as an entry; liquidity sweep as a vote separate from U&R; any short lane; auction data (member-only). Curve-fit: >20 new signals on 250 sessions → pre-registration, cumulative FDR, ADR-unit check, sealed holdout, new signals as axes on existing lanes before standalone families; correlated chips de-duplicated by the weight fit. Slow flow data carries little per-day edge — same-day deals and the footprint are the timely part. AMC parsing is brittle (~45 formats). SLB/short data thin. **Absolute R:** every Phase 1 cell, WASHOUT included, has a mean net R CI crossing zero — the ULTRA profile adds variance, not edge; the PILOT rule is the owner's explicit risk appetite, labelled as such.

## Verification (end-to-end)

- Each wave: `pytest web/tools tools/feeds/test_feeds.py tools/testlab …` ≥ current 1,038 green + new; `npx tsc --noEmit`; `npx vitest run`.
- W0: `python tools/testlab/portfolio_sim.py --profile ULTRA_HIGH` accepts 2/12/8; `grep -rn "CAPITAL, RISK_PCT" web/tools` empty.
- W1/W2: `python tools/feeds/<feed>.py --since …` then `feed_registry.json` status OK per feed; month-coverage table printed.
- W3/W4: `test_structure.py` no-look-ahead; `presence.py --session 2026-10-26` shows FUND/DEAL/OB chips on fixtures.
- W5: `study_candidates.py` run with prereg hash recorded; report has FDR + ADR-unit columns.
- W6: Playwright capture at 1600×1000 (existing `shots_28.cjs` pattern) vs the wireframe; `[data-att="3"]` ≤5; zero `--signal` fills outside ACT; profile switch changes shares only.
- W7: sim report per profile with max drawdown, longest losing streak, loss-lock hits.
- Nightly: `refresh_all.py` order features → … → presence → lanes → build_setups → top_movers_audit; `presence.json.hindcast` SCORED (not replay) from the first live night.

Critical files: `web/tools/snipe_ledger.py`, `web/tools/registry.py`, `web/tools/presence.py`, `tools/testlab/study_candidates.py`, `config/risk.json`, `tools/feeds/deals.py`, `web/tools/features.py`, `web/tools/refresh_all.py`.

## L. Data-integrity break found 2026-10-31 (Certain)

From **2026-08-05** onward, F&O stocks' `CLOSE_PRICE == LAST_PRICE` in 94–97% of rows, against 1–3% in July. Cash-only stocks stay at 6–8%. NSE moved F&O stocks to a closing-auction close in early August 2026; broker pages give 3 Aug, but the NSE circular was not retrieved. Consequences:
- For F&O names after the switch, `LS` (close vs day VWAP) and every "bought into the close" flag measure the auction price, not the last-30-minute VWAP.
- `T1b NAV_FIX_POST_RMS_SWEEP` (LAST vs CLOSE) is near zero by construction for those names.
- The 60-session LS z-scores in `footprint.py` mix the two definitions for F&O names, and so do footprint classes that use LS (ACCUMULATION requires LS ≥ 0).

**Required fix (next Sonnet task, before W3):**
- `footprint.py`: LS → None for F&O rows on or after the switch date, plus an `auctionClose` flag. Z-score history only from same-definition sessions. ACCUMULATION / HEAVY_DELIVERY_UP fall back to the no-LS rule for those rows (state it).
- `presence.py`: the `ls` flag stays off for those rows; the plain text drops "bought into the close".
- Studies: a feature `auction_close`; LS-based results reported with and without F&O-after-switch rows. The running conditional-model study has been told.
- A real last-half-hour read for F&O names now needs Dhan minute bars (W9).

## M. Why Prior Backtests Failed & Mandatory Study Design Fixes (2026-11-01, Certain)

Attribution-ID: attr-satmaps-backtest-audit-rules-20261101-002

Forensic code-and-data audit of `tools/testlab/study_polymorphic_ai.py`, `tools/testlab/study_payoff_model.py`, `tools/testlab/study_candidates.py`, `web/tools/snipe_ledger.py`, `design/PAYOFF_MODEL_STUDY_2026-10-31.md`, and `design/data/factor_ic_2026-10-26_v2.md` established that while generic daily setups chased at `E2` next-open lose after NSE statutory delivery taxes (`STT + stamp + impact`), **six mechanical study-design defects actively blinded or inverted real cross-sectional alpha that is already measured in `factor_ic_2026-10-26_v2.md`**:

1. **All-NaN Catalyst & Flow Training Folds (`PAYOFF_MODEL_STUDY_2026-10-31.md:54,59`):**
   - **Defect:** When `study_payoff_model.py` and `study_polymorphic_ai.py` ran on 2026-10-31, `earnings_calendar` had a 6-month gap (`Dec 2025 – Jun 2026`, `1,004` events before `EGE_W1` backfilled to `4,218`), `order5` started `2026-09-12` (`0%` non-NaN in 2025 train and `Feb–Aug 2026` test), `fo_oichg_z` started `2026-08-05` (`0%` in `Feb–Jul`), and `deals`/`insider` started `2026-01-01` (`0%` in 2025 train). Walk-forward trees trained on 2025 assigned zero splits to all-NaN columns (`catalyst_earn_d0_2 = 0.000`).
   - **Mandatory Rule (`EGE_W5`, `RB_BATCH1_STUDY` `F11/F12`):** Every catalyst or flow study must restrict training and evaluation strictly to the feed's verified non-NaN coverage window in `feed_registry.json` and use the 4,218-event `EGE_W1` earnings dataset.
2. **Buying the #1 Extended RS Leader Instead of Coiled Laggards in `n >= 10` Themes (`study_candidates.py:388-406` vs `factor_ic_2026-10-26_v2.md:45-47,178-183`):**
   - **Defect:** In `factor_ic_2026-10-26_v2.md`, `sub_theme_breadth` (`t_nw = +2.19` in A; `t = +4.20` in B) and `theme_FT` (`t_nw = +2.96`) have strong positive IC, whereas `sub_theme_leader` (`t_nw = -4.68`) and `theme_leader` (`t_nw = -3.50`) are the single strongest negative (mean-reverting) factors in the NSE universe. Furthermore, 27 of 49 themes have `n < 10` members where `theme_breadth` IC is `-0.0067` vs `+0.0313 (t = 4.17)` for `n >= 10`. Yet `_theme_hits` (`study_candidates.py:406`) bought `argmax(rs63)` (the #1 extended leader) across all themes with `n >= 5`.
   - **Mandatory Rule (`RB_BATCH1_STUDY` `F17`):** Theme rotation studies must require or stratify by `theme_n >= 10` (or `sub_theme_breadth`) and test coiled theme laggards/second-movers (`RS63` 55–80) directly against the `#1 leader` control.
3. **The `<= 1.0 ADR` Stop Guillotine + `X5` Day-2 Prior-Low Choke (`factor_ic_2026-10-26_v2.md:80-83`, `study_payoff_model.py:130`, `snipe_ledger.py:410-433`):**
   - **Defect:** Stops `<= 1.0 ADR` suffer a **65.0% intrabar stop-out rate** on routine NSE daily noise (vs **17.4%** at `1.5–2.5 ADR`), and `X5 half_1r_trail` (`snipe_ledger.py:410-433`) ratchets the stop to the prior bar's low (`lo[k-2]`) as soon as `+1R` (`0.65–1.0 ADR`) is touched on Day 1, choking off trends on Day-2 noise.
   - **Mandatory Rule (`RB_BATCH1_STUDY`, `RB_DIALS_B`, `EGE_W5`):** Always test `1.25–1.8 ADR` structural stops and structure/EMA trailing exits (`EMA10 / EMA21 / swing-low` without Day-2 prior-low choke) alongside `X4/X5`.
4. **3-to-5 Day Forced Timeouts Pay Full Delivery `STT` Before 10–20d Swing Drift Materializes (`factor_ic_2026-10-26_v2.md:11-22,72`, `study_payoff_model.py:131`):**
   - **Defect:** Across `ER60`, `theme_FT`, `impulse_ER`, and `pullback_VDU`, 10-day IC is 40%–80% stronger than 3-day IC (`impulse_ER` paired diff `t_nw` jumps from `1.44` at 5d to `2.52` at 10d; `T20` beat `T15` by `+0.072R` at K10 in `PAYOFF_MODEL_STUDY`). Cutting swing trades at `3–5` sessions forces full delivery `STT` against only one-third of the drift.
   - **Mandatory Rule (`RB_BATCH1_STUDY`, `RB_DIALS_B`, `EGE_W5`):** Include `10–20` session swing holds/trails in every EOD swing family evaluation.
5. **Pooling Opposite Archetypes into a 50/50 Linear Ridge + Shallow Tree Model Cancelled Out Interactions (`study_polymorphic_ai.py:950-1002`):**
   - **Defect:** Stacking mean-reversion (`WASHOUT_ABSORB_BOUNCE`, low `rsi2`) and momentum breakouts (`HIGH_TIGHT_FLAG_COIL` / `EP`, high `rs63`) into one matrix `X` without family-interaction terms and averaging 50/50 with `Ridge(alpha=100)` forces opposite slopes to cancel.
   - **Mandatory Rule (`RB_BATCH1_STUDY`, `EGE_W5`, `EGE_F`):** Fit and evaluate rankers **within each archetype/family separately**, never pooled across opposite setup types without explicit family interactions.
6. **Universe-Wide `1.0 ADR` R-Normalization Turned ML Rankers into `adr_pct` Volatility Chasers (`PAYOFF_MODEL_STUDY_2026-10-31.md:47-53`):**
   - **Defect:** Because `cost_in_R = cost% / ADR%` is smallest when `ADR%` is huge, training on all 204,404 stock-days caused LightGBM's #1 feature (`53.9` log-loss delta) to be `adr_pct`, packing Decile 10 with 52.9% stop-outs (`net R = -0.293R`).
   - **Mandatory Rule (`RB_BATCH1_STUDY`, `EGE_F`):** Train rankers only inside pre-filtered structural candidate pools, exclude raw `adr_pct` as a positive ranker score input, and report both R-units and ADR-units / volatility-neutralized excess return.
