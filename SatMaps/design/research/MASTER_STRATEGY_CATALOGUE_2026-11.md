# Master strategy catalogue and test queue — 31-Oct research wave, SatMaps (NSE, long-only)

Answer: 1,172 input items reduce to **23 EOD entry families + 12 intraday families**, 16 exit versions, 26 axes, 18 process-rule groups; 72 items rejected, 17 deferred for missing data. Batch 1 (EOD now): F17 theme laggard catch-up, F03 flip-zone retest, F05 CHoCH / wedge-pop reclaim, F11 insider buys, F12 deal events, F18 momentum rank (feature), F01 washout (= W5a re-run), F04 trend pullback. BREAKOUT_CONFIRMED (F23, named version BO100_CONFIRM) is in Batch 3. **Nothing here is PROVEN or SUPPORTED.** Machine-readable queue: `design/research/strategy_queue.json`.

Markers: Certain = read in the cited input file; `Likely:` = inference with basis stated; `Assumption: … — tell me if wrong.`; `Unverified:` = not checkable here. Citations are `file row-id` using the codes below. Our NSE results outrank literature.

## 0. Scope, codes, scoring

- **Source codes.** MT `catalogue_modern_traders.md` · DS `catalogue_discretionary_smc.md` · SQ `catalogue_systematic_quant.md` · IM `catalogue_intraday_microstructure.md` · IE `catalogue_india_evidence.md` · TH `books/traders_handbook.md` · PZ `books/pinpoint_trading_pryzby.md` · DA `books/mind_over_markets_dalton.md` · SH `books/quantamental_revolution_sharma.md` · RT `books/real_trading_schlaepfer.md` · WR `books/art_business_professional_trading_wright.md` · BO `books/breakouts_100_trades_transcript.md` (added by the coordinator mid-run). Own evidence: CS `CANDIDATE_SETUPS_STUDY_2026-10-28.md`, PP `PRESENCE_PULLBACK_STUDY_2026-10-31.md`, PV `presence_validation_2026-10-28/REPORT.md`, IC `data/factor_ic_2026-10-26_v2.md`, JL `data/jlaw_study/REPORT.md`, PD `PHASE_D_EDGE_PROVING_LOG.md`, EGE plan, REC reconciliation, PAD `agent_briefs/price_action_dials_engine.md`.
- **Synthetic IDs** where a source has no row id: MT `T4.n` = trader section §4.n (4.9a–d = Marios, Rajnus, Gajjala, Qullamaggie/Bonde), `XTnn` = cross-trader row nn; DS `Hnn` = §0 translation-layer row nn; IM `Zn` = §0 2026-change row, `Nnn` = §1.1 fact row, `Qn` = §1.2–1.6 block, `Hn` = §2 harness step; IE `TESTn` = §11.4 suggested test n; PZ `Pnn` = ledger row nn, `PXn` = unnumbered extra n; DA `Dnn`, SH `Hnn` = ledger row nn.
- Assumption: the item ledger (§H) covers the 12 research/book files; our own evidence and plan documents are cited as results/context, not ledgered as candidate items — tell me if wrong.
- **Count differences vs the brief (Certain, recounted by script against the files):** MT = 79 ledger rows + 12 trader sections + 15 cross-trader rows = 106 (brief: "79 + six traders + 10 rules"; the 10 are the file's top-10 subset of its 15 rows). DS = 34 IDs (file says 33 strategies because C12 only cross-references C11) + 11 translation rows = 45. IE = 52 evidence rows + 5 suggested tests = 57. IM = 17 tactics + 28 session/cost/harness rows = 45. PZ = 66 rows + 4 unnumbered claims = 70. BO = 32 rows (A1–A16, B1–B6, C1–C5, D1–D5).
- **Priority score** = E × I × D × T × N (max 324). E evidence: 4 = own NSE positive lift or A-grade India study; 3 = B (peer-reviewed non-India, large backtest, or own positive but period-unstable); 2 = C practitioner/champion usage; 1 = D unverified, or own NSE result negative. I India fit 1–3. D data now: 3 EOD bhavcopy/ingested feed, 2 needs a W1/W2 feed or Dhan, 1 unavailable. T testability 1–3. N novelty: 3 never tested here, 2 materially new variant, 1 re-run only. Ties are broken toward families that have an own Phase-1/Phase-D cell to compare against.
- **Cost (Certain, two routes agree):** delivery round trip 22.25 bps without DP, 23.8 bps with DP (IM Q2; route 2 in bps matches); SQ preamble gives 0.2216%. Use 0.22–0.24% + `snipe_ledger.tier_costs`. Intraday statutory ≈ 3.55 bps, ≈ 8.3 bps with Zerodha-like brokerage (IM Q2); Dhan brokerage Unverified.
- **NSE 2026 regime breaks (IM Z1–Z4, Likely):** F&O stocks' continuous session ends 15:15 with a closing auction 15:15–15:35 from 3-Aug-2026; pre-open split 9:00–9:05 / 9:05–9:10 from 7-Sep-2026; Dhan equity MIS square-off 15:10 (Certain per IM N/Q). EGE §L found F&O `CLOSE_PRICE == LAST_PRICE` in 94–97% of rows from 2026-08-05 (Certain there). Every EOD test reports F&O-after-switch rows separately when it uses close location.

## A. Entry families (canonical)

| ID | Family (aliases) | Harness | E·I·D·T·N | Score | Batch |
|---|---|---|---|---|---|
| F17 | THEME_TRANSMISSION — laggard catch-up, industry lead-lag, sympathy, "leader fired, peers coiled" | study | 3·3·3·3·3 | 243 | B1 |
| F03 | LEVEL_FLIP_RETEST — S/R flip, old ceiling now floor, breakout retest, MET zone, key support pullback, gap-fill support, bracket edge | pa_dials | 2·3·3·3·3 | 162 | B1 |
| F05 | TREND_CHANGE_RECLAIM — CHoCH, wedge pop, descending-TL + MA reclaim, inverse H&S, falling wedge, 200DMA reclaim with HL | pa_dials | 2·3·3·3·3 | 162 | B1 |
| F11 | INSIDER_PROMOTER_BUYS — opportunistic insider purchase, promoter open-market buy | study | 3·3·3·2·3 | 162 | B1 |
| F12 | DEAL_EVENTS — bulk/block buyer-class follow | study | 2·3·3·3·3 | 162 | B1 |
| F18 | MOMENTUM_RANK — 52w-high proximity, residual momentum, FIP, Clenow, TSMOM | model_feature | 4·2·3·3·2 | 144 | B1 |
| F01 | WASHOUT — RSI2/Connors, Bandy limit, short-term reversal, liquidity provision, forced-seller dislocation, reversal extension | study (W5a) | 4·3·3·3·1 | 108 | B1 |
| F04 | TREND_PULLBACK — MA 9/10/20/21/50 pullback, Holy Grail, EMA crossback, first 50-SMA touch, EMA kiss-and-fly, EMA50 break-and-retest, LP | study | 2·3·3·3·2 | 108 | B1 |
| F16 | RS_DIVERGENCE_LEADERS — beach ball, RS days, holds 21EMA while index undercuts, decoupling | study | 2·3·3·3·2 | 108 | B2 |
| F13 | CORPORATE_EVENTS — buyback tender, bonus, open offer, order win, merger | study | 2·3·3·2·3 | 108 | B2 |
| F19 | REVERSAL_BAR_AT_LEVEL — bullish engulfing, outside reversal, island, reversal-then-reversal | pa_dials | 2·3·3·2·3 | 108 | B2 |
| F22 | OVERNIGHT_PREMIUM — session decomposition, BTST as entry chooser | model_feature | 3·1·3·3·3 | 81 | B2 |
| F02 | SWEEP_RECLAIM — liquidity sweep, turtle soup (+1), undercut-and-rally, Oops, spring, failed breakdown, flush-and-reclaim, key-support/MA reclaim | pa_dials | 2·2·3·3·2 | 72 | B2 |
| F10 | IPO_LIFECYCLE — IPO initial-high breakout, listing-AVWAP reclaim d15–75, growth-transition zone | study | 2·2·3·3·2 | 72 | B2 |
| F20 | SMC_ZONES — order block, FVG, premium/discount OTE 62–79% | pa_dials | 1·3·3·2·3 | 54 | B2 |
| F21 | FNO_POSITIONING — OI quadrants, short-build / short-cover, ban events | study (measure only) | 1·2·3·3·3 | 54 | B2 |
| F15 | FORCED_FLOW_CALENDAR — index inclusion announce→effective, MSCI | study | 3·3·2·2·3 | 108 | B3 |
| F23 | BREAKOUT_CONFIRMED — breakout-and-confirm, Qullamägi breakout entry, "day-3 entry"; named version BO100_CONFIRM | pa_dials | 1·3·3·3·2 | 54 | B3 |
| F08 | EARNINGS_REACTION — EP, power earnings gap, HV1/HVE gap, gapper, HVC day-2, dEP/earnings flag, PEAD/EAR | study | 2·2·2·3·2 | 48 | B3 |
| F06 | BASE_BREAKOUT — VCP, flat base, cup-handle, HTF, flag, pennant, 3WT, launch pad, consolidation pivot, BOS, balance-area breakout | pa_dials | 1·2·3·3·2 | 36 | B3 |
| F07 | MOMENTUM_BURST — Stockbee 4%, ADR burst, up-on-volume, upper-circuit follow | study | 1·2·3·3·2 | 36 | B3 |
| F14 | UNDISCLOSED_ACCUMULATION — high-volume muted price, delivery spike, volume step-up, coil tickets | study | 1·3·3·3·1 | 27 | B3 |
| F09 | PRE_EVENT_SPECULATION — pre-results run-up, earnings-announcement premium | study | 1·2·2·3·1 | 12 | B3 |

Blocks: Mech (other side) · Src (grade) · Users (2024–26 champions) · Own (NSE result) · Rule (signal → entry → native stop → exit; full spec in the JSON) · Dials · Data · India.

**F17 THEME_TRANSMISSION.** Mech: limited-attention diffusion inside an industry; holders of lagging members have not repriced after the leader moved. Src: SQ S20 Hou intra-industry lead-lag (B, US), SQ S7 (B, US), SH H46 (C, author-run), PZ P11 (C), MT XT05 group-first (C rule, A-grade users). Users: Luk theme-first scans, Ariel top-40 groups, J Law sector clustering, Flanders, Caruso — all buy the **leader**. Own: IC theme_FT +0.0249 (NW t 2.96) 2025–26 but +0.0005 in 2023–24; theme_leader −0.0198 (NW t −3.50) and −0.0248 in 2023–24; in themes with n ≥ 10 theme_leader −0.0299 (t −7.81), n < 10 +0.0013 (IC). Rule: top-tercile theme_FT, ≥ 2 members up ≥ 1.5 ADR in 5 sessions, stock in bottom half of theme by 21-session return and above rising SMA50 → E1 buy-stop above signal high (2 sessions) or E2 → stop min(signal low, 3-day low) − 0.1 ADR, skip > 1.5 ADR → exit 5/10 sessions or close < EMA10. Dials: FT cut, leaders fired 1/2/3, laggard lookback 5/21, theme size, **arm = laggard vs leader**. Data: EOD; theme map is a static 23-Oct snapshot (look-ahead risk, Likely: small). India: band-limited small members; IC sign flips across periods, so both halves must agree.

**F03 LEVEL_FLIP_RETEST.** Mech: breakout buyers defend cost; the supply that capped the level was absorbed, so the retest meets fewer sellers. Src: MT M06–M08, S01–S06, S09, E02, E05, B02, T4.2 (C; J Law results A), PZ P26, TH R41, RT S5.24 (C), DA D09, D34 (C, one futures market), PAD "flip zone +11.5 pp vs random" (D, video claim). Users: J Law (MET zones, USIC $1M+ 2024 and 2025), Luk (AVWAP + horizontal support). Own: untested as a flip; J Law confluence N ≥ 3 vs rest in LP +0.01R, CI −0.09..+0.11, UNPROVEN; weekly-support cells PROMISING only (UR × NORMAL +0.08R, F&O +0.09R, ≥ ₹50 Cr +0.08R, all CIs cross 0) (JL). Rule: confirmed swing high (pivot known k bars later) broken by a close ≥ 0.1 ADR; first retest from above within 20 sessions closing ≥ level → limit at zone top (trade-through) / E1 above retest high / E2 → stop zone − 0.1 ADR, hard → exit 1R/2R/3R, next opposing level, 5/10 sessions. Dials: k 2/3/5/8, zone 0.1/0.25/0.5 ADR, touches 1–4, age 20/60/120, first vs any retest, flip vs plain level, level type (swing / gap-fill / weekly pivot), retest volume ≤ 0.7× (US-derived, MT M07 has no number), confirmation, J Law edge count. Baseline: PAD random control lines. India: gap-fill zones distort in banded stocks; weekly levels need ≥ 20 weeks of history.

**F05 TREND_CHANGE_RECLAIM.** Mech: holders of the down-trend and late shorts are trapped when structure flips; trend followers re-engage. Src: DS K1 (C; Kell USIC 2020 A for returns), DS S2 (B vendor: CHoCH −5.7% alpha vs buy-and-hold, 738 assets), PZ P22, P24, MT X04, X08, WR W7.40 (C), PAD "CHoCH without sweep held in locked years on 4h" (D). Users: J Law (buy-stop where price clears descending TL, 10- and 50-day), Kell. Own: untested. Rule: after LH/LL (or EMA10 < EMA20 ≥ 10 sessions) first close above last confirmed lower high / above EMA10 and EMA20 → E2 or E1 → stop below last swing low − {0, 0.1, 0.25} ADR, hard → 1R/1.5R/2R, close < EMA20, 10 sessions. Dials: k, sweep-required yes/no, confirmation, daily/weekly, hard vs close stop. India: none specific.

**F11 INSIDER_PROMOTER_BUYS.** Mech: insiders hold private information on earnings; sellers are uninformed. Src: SQ S22 (B: US opportunistic +82 bp/month; India NIT thesis and NSE-NYU paper positive — thesis/working-paper grade, pre-2015 PIT), IE B6 (Likely; one paper finds promoter increases in small-cap value names predict negatively). Users: none. Own: untested; PIT feed ingested (EGE context, Certain). Rule: open-market acquisition by promoter group/director/KMP, first seen on day d, value ≥ ₹25 lakh (Assumption carried from SQ S22 — tell me if wrong), excluding ESOP, inter-se, gifts, pledge rows → E2 next open → stop 1.5 ADR / day-d low → exit 20/60 sessions or close < EMA20. Dials: opportunistic vs routine (needs 3-year identity history, depth Unverified), promoter vs non-promoter, mcap tercile. India: 2-trading-day PIT lag; thin floats.

**F12 DEAL_EVENTS.** Mech: informed block buyer plus price impact; most of it leaks before disclosure. Src: IE A1 (A-India working paper, 81,506 NSE bulk records: CAR ≈ 2.8% by day −1, 6.3% day 0, 7.0% day +1, 5.9% day +7 — table alignment approximate), IE A2–A5, SQ S23 (rule with front-run 5–7%). Own: untested. Rule: bulk/block buy by MF/insurer/FPI long-only/promoter group, ≥ 0.5% of equity, not up > 8% in prior 3 sessions → E2 at t+1 and t+2 → stop 1.5 ADR → exit 5/10 sessions; CAR from t+1. Expected: Likely null or negative for the plain follow arm (A1); open questions are buyer class (A4) and Partial-buy (A3). India: deals print after the close.

**F18 MOMENTUM_RANK (feature, not a lane).** Mech: underreaction and anchoring near highs. Src: IE F-A (A-India: IIMA WML 21.9%/yr), IE F-B (A-India index provider: momentum indices beat parents by 300–600 bps, drawdowns 68–73%), IE F-E (B-India SSRN 52w-high), IE F-C (C blog: low-turnover half 19.43% vs high-turnover 8.51% net CAGR), SQ S4–S6, S9, SH H02, H23, WR W6.04, W7.08–W7.09, W8.51. Own: RS63_static IC +0.0226 (NW t 1.46); RS_accel −0.0270 (NW t −2.71) (IC). Use: rank events inside lanes and the conditional payoff model; judge by rank IC with NW t and top-minus-bottom inside each lane's events. I = 2: monthly-horizon evidence, crash risk, edge concentrated in illiquid names.

**F01 WASHOUT.** Mech: liquidity provision to impatient or forced sellers (SQ S3 Nagel; WR W1.10 forced counterparty). Src: SQ S1–S3 (B, US; India monthly evidence points to short-term momentum, contradictory), SQ S18 (C blog), S19 (D memory), DS K5 (C), IE B1 (A-India: ~40% of FII sell impact reverses within a week; stock-level FII data absent), IE F-I (D), RT S5.20, S6.19, WR W1.13, W7.13, W8.50 (C). Users: none (champions buy strength). Own: E3|X4 lift +0.164R [+0.065, +0.256], q 0.0064, n 1,085, both halves and ADR units positive; absolute mean +0.018R, CI [−0.123, +0.179]; STRIKE lift 0.00; CAPITULATION_BEAR −0.504R (CS); E3 filled on touch (REC §1). Rule: CS family 1 → E3 limit close − 0.75 ADR with trade-through (and −0.05 ADR) / E3b confluence floor / E2 → Phase-1 stop → X10 first close > SMA5, EMA50 ceiling, 10 sessions. Runs as **W5a**; not re-run by this queue. India: lower-circuit days block fills.

**F04 TREND_PULLBACK.** Mech: trend followers on several tools (MA, TL, Bollinger) buy the same area (MT M08). Src: MT T03, T09, T4.1 (Luk USIC 2025 A; US repo backtest Sharpe 0.83 ≈ QQQ, edge halves if EMA 9 → 5 or 13 — Likely, code unverified), T4.9c (Gajjala 2023 A), DS K2, C9 (C), TH R39, R42, R117, PZ P23, P27–P29, P34 (C). Users: Luk, Gajjala, Ariel (MA undercut-and-rally), J Law. Own: Phase D LP niches PROMISING, none PROVEN (LP × STRIKE × MIXED +0.25R n 49 CI −0.09..+0.70; LP × RECOVERY × CHOP +0.05R); presence-pullback 24 of 24 cells NO EDGE, best −0.175R (PP); pullback_VDU IC +0.0151 (NW t 2.05) 2025–26, +0.0044 2023–24 (IC). Rule: EMA stack up; low ≤ EMA_m(t−1) and ≥ EMA_m − 1 ADR; volume ≤ 0.7× 20d (Assumption — tell me if wrong); touch 1–2 → E1 above signal high / E3 at EMA → stop signal low − 0.1 ADR, reject > {0.5, 1, 1.5} ADR → close < EMA_m, 1/3 at 2R, 10 sessions. Dials: m ∈ {9,10,20,21,50}, touch number, ADR cap, ADX14 > 30 (Holy Grail, US-derived), EMA50 3-step break-and-retest variant. Own support for the ADR cap: stops ≤ 1 ADR R5 mean +0.027 vs −0.017/−0.022 for 1–2.5 ADR (IC gate table). India: ADR > 5% names are mostly 5–10% band small caps.

**F16 RS_DIVERGENCE_LEADERS.** Mech: institutional demand absorbs supply while the index falls; when pressure lifts, supply-light names move first. Src: MT X07, TH R27, R28, R85, PZ P06 (C). Own: counter-signal — on flush days RS5 IC −0.0571 (NW t −2.05) (IC). Rule: Nifty 500 ≥ 7% off its 63-session high (Assumption); stock beat index on ≥ 60% of correction days and held EMA21 on index-undercut days → on first index close > EMA10, E1 above the stock's 10-session high → stop 10-session low capped 1.5 ADR → close < EMA20 / 20 sessions.

**F13 CORPORATE_EVENTS.** Mech: information + leakage; buybacks set floors. Src: IE C2 (Likely, India event study), C3 (Likely: bonus leakage; splits no robust edge), B7 (Unverified, conflicting), C5 (none found), RT S5.29 (C). Rule: announcement first seen → E2 → 1.5 ADR → 5/10/21 sessions, AR(−20,−1) leakage reported. Data: announcements ingested; event-type parser needed (T = 2).

**F19 REVERSAL_BAR_AT_LEVEL.** Mech: trapped breakdown sellers; close location outranks the intraday break (MT C02). Src: MT T02, C01, C02, E01, X01–X03 (C; J Law), WR W6.13 (C). Rule: after ≥ 3 down closes into a level, bullish engulfing / outside reversal / island → E1 above bar high → stop bar low → 1R/2R, 5 sessions; control = same bars away from levels.

**F22 OVERNIGHT_PREMIUM (feature).** Src: SQ S17 (B, US JFE; India index-level blogs only), IM T15. Use: per-name 60-session close→open vs open→close split chooses E2 vs E3. Standalone BTST needs > 25 bps gross per trade (IM Q2): rejected as a lane unless that is shown.

**F02 SWEEP_RECLAIM.** Mech: stop orders cluster beyond obvious levels; once filled, supply is exhausted (Osler, FX, hours horizon — B). Src: DS S1, C11, C12, C14, MT G05, E04, TH R37, R40, PZ P25, P30, WR W6.19–W6.20 (C); external daily evidence null (SPY sweep +0.119%, t 0.94; vendor sweep −7.4% alpha) (DS §3.1). Users: Ariel undercut-and-rally (C). Own: UR_RECLAIM_21_50 −0.059 to −0.167R, no positive lift CI (CS); Phase D UR × F&O × CHOP +0.11R CI −0.00..+0.34 PROMISING (PD). Rule: Turtle Soup Plus One (new 20-day low, prior low ≥ 4 sessions old, close back above) / Oops / MA undercut → E2, limit at old low (trade-through), or E1 → stop sweep low − 1 tick, skip > 1.5 ATR → close t+2, close > prior 10-day high, 2R. Dials: sweep depth 0.05/0.15/0.3 ADR, absorption filter (delivery z ≥ 1.2, close ≥ AVG_PRICE). India: lower-circuit undercuts unfillable.

**F10 IPO_LIFECYCLE.** Src: IE D1 (A: SEBI, 242 IPOs — T+29..T+33 mean −3.5%, median ≈ −6% when > 10% of anchors exit), D2 (B-India), D4 (Likely: listing-day buyers negative up to 12 months), TH R17, R21, PZ P63–P66 (C), MT T4.6 Mikulka IPO bases (A results, C method), RT S4.03, S6.05. Own: IPO_WINDOW_D15_75 lift +0.354R [+0.122, +0.888] n 60, heavy-tailed, UNSTABLE (CS). Rule: initial-high breakout (close > max of first 5 sessions' highs) / d15–75 AVWAP reclaim / 6–12-month growth transition above SMA200 → E1 → base low or 1.5 ADR → X12 fast trim, EMA10, 10 sessions; T+25..T+33 window for issues ≤ ₹250 Cr is an axis (C18).

**F20 SMC_ZONES.** Src: DS S3–S5 (B null event studies: OB +0.121% t 1.22, FVG −0.005%, OTE −0.028%; no peer-reviewed validation found), RT S5.25. First touch only, random-level control.

**F21 FNO_POSITIONING (measure only).** Src: SQ S24 (B-India: cash trades lead 72% of price discovery; no OI-return study), IE I2 (none), WR W4.15 (C). Own: FNO_LONG_SQUEEZE 8 of 103 movers, descriptive (PD). Quadrants, T5a/T5b, ban events; long-only use only.

**F15 FORCED_FLOW_CALENDAR.** Src: IE E1 (A-India: no announcement effect; effective-day +1.47% reversed by day 9), E2 (B), E3 (D blog n 33), E4 (D), SQ S26 (India mixed: permanent vs reversal within 60 days), WR W1.11–W1.15, W2.26, W4.09–W4.11 (C; US 3–5% Unverified for NSE). Rule: buy t+1 after announcement, exit before/at effective close. n ≈ 20–40/yr (EGE §B) → T = 2. Data: W2 index-event list.

**F08 EARNINGS_REACTION.** Mech: underreaction to a genuine change of story; neglecting institutions and gap faders on the other side. Src: DS Q2, B3 (C), MT G01–G04, E03, E06, T10, S10, T4.4, T4.5, T4.9d (C; Flanders/Ariel/Qullamaggie), TH R23–R25, R29, R32, R45, R94, R113, PZ P15–P17 (C), SQ S14 (B US, decayed), IE C1 (India mixed: 100 NSE firms 2014–18 efficient; bad-news drift is the stable leg), SH H04 (C). Users: Flanders (USIC 2024/25), Ariel, Marios, J Law (wait day 2–5). Own: EP_DAY1_EOD lift +0.097R [−0.019, +0.212] n 102; DEP_FLAG n 18 (CS); post-results presence −1.07% h5 (PV); D11 exiting before results +0.07R/trade (PD). Rule: reaction day 1 gap ≥ max(2.5%, 1 ADR) or ≥ 1.5 ADR burst, volume ≥ 3× 50d, close ≥ AVG_PRICE → E2 day 2 / E1 above day-1 high / dEP flag days 2–8 → stop day-1 low (native) or flag low → close < EMA10 after day 5, 20 sessions, 1/3 at day 3. Data: W1 results backfill (Dec-2025→Jun-2026 gap) first.

**F06 BASE_BREAKOUT.** Src: DS Q1 (C: third-party US backtest 2,382 trades CAGR 19%, costs unreported; 3-day partial "did not perform well"), C2, C4–C6, C8, K3, B2, MT T08, S13, C03, T4.7 (Soreide), T4.9a (Marios), TH R08, R31, R33, R34, R38, PZ P19–P21, P33, P35, P61, DA D29, D35, D37, RT S5.22, WR W6.18, W7.19. Users: Flanders (VCP/HTF), Marios, Soreide. Own: BREAKOUT_CTRL −0.14R pooled HARMFUL (PD); TREND-cell R-lift +0.076 but ADR-unit lift ≈ 0 (CS); coil5 IC −0.0085, tight_run_ge_3 paired diff −0.04 (IC). Rule: base variant → E1 at pivot / anticipation limit at support / inside-day break → stop breakout-day low capped 1 ATR → 1/3 after 3–5 days then EMA10/20. Re-test only with axes: theme_FT top tercile, base number 1–2, extension ≤ 3.5 ADR over EMA50, ER regime. India: 20% bands make 90% HTF poles rare (test ≥ 60%).

**F07 MOMENTUM_BURST.** Src: DS B1 (C, Stockbee page, no win rate), MT T06, B01, TH R93, IE G4 (Unverified), RT S2.08. Own: SHORT_MOMENTUM_BURST_2D lift +0.000 n 85 (CS); momentum × STRIKE −0.24R q 0.02 HARMFUL, × FLUSH +0.19R PROMISING (JL). Rule: Arm A fillable anticipation buy-stop at close × 1.04 or +1.5 ADR on coil names; Arm B EOD confirm → stop burst-day low → 50% at day-3 close, rest day 5. STRIKE is a declared hostile cell.

**F23 BREAKOUT_CONFIRMED.** Mech: the breakout bar is where supply tests late buyers (wick = supply); waiting 1–3 sessions for a confirmation bar lets failed breakouts show themselves before risk is taken. Src: BO A1–A10 (C: one NSE retail trader, ~100 own trades over ~4 quarters, self-reported, unaudited, strong hindsight bias per the file header; 19% ROI in one quarter, Sep–Oct ≈ breakeven). Users: Qullamägi/Zanger as relayed by BO (C). Own: untested; parent F06 BREAKOUT_CTRL −0.14R HARMFUL in chop (PD); BO A11–A12 agree with our presence and buy-stop results (CS, PV). Rule (named version **BO100_CONFIRM**, as taught): base breakout on volume after a ≥ 30% move in ≤ 3 months (practitioner/US threshold; ADR twin ≥ 3 ADR), breakout bar DCR ≥ 0.7, skip the breakout bar → first confirmation bar within 1–3 sessions (hammer, engulfing with NR prior, gap up, MA bounce, MA reclaim) → E2 next open or E1 above confirmation high → stop fixed 4.5% hard (lab twin: confirmation low − 0.1 ADR, cap 1.5 ADR) → 1/3 at day 3–5 + breakeven, out if no progress by day 3–4, rest on EMA10/20 or 12–14% target. Dials: confirmation type, window, DCR 0.7/0.85, fixed vs ADR stop, pocket_on (default Nifty50 AND Midcap150 close > SMA50; dials EMA21 = C02, rising SMA200 = C01), theme breakout count (C08), distance from 52w high (C09). Baselines: plain breakout E1/E2 on the breakout bar (−0.14R in chop) + matched random. E = 1: grade C with hindsight bias and a negative own parent. India: native source; 4.5% is < 1 ADR on volatile small caps and > 2 ADR on large caps (BO §E G3).

**F14 UNDISCLOSED_ACCUMULATION.** Src: SQ S16 (B, US JF), IE A2 (A-India WP: volume +90% the day before bulk deals), IE B9 (no Indian study). Own: HEAVY_DELIVERY_UP_T1 lift +0.072R but mean −0.044R CI < 0 (CS); PRESENCE_T1 −0.073R; presence top-20 −0.79% h5 n 1,538 (PV). Remaining value: discovery (logit for next bulk buy, IE TEST2), not a trade.

**F09 PRE_EVENT_SPECULATION.** Src: SQ S15 (B, US/46 countries; India none). Own: pre-results presence −2.62% h5 n 92 (PV). Experiment sleeve only.

## B. Exit and management versions (each pre-registrable on identical entries)

| ID | Version (arms) | Sources | Own evidence |
|---|---|---|---|
| X01 | Partial into strength at R: 1/3 at 2R · 10–20% at 3–5R · 50% at +5% · 70% at +2R; leaders run, secondaries trim faster | MT XT04, TH R70–R72, R76, PZ P42 | X3 thirds exists (PD) |
| X02 | Extension trim: ATR%-from-SMA50 ≥ 7/8/10 (Sun) · (close − EMA10)/ATR ≥ 2.5/3.5/4.5 (Kell) · close/EMA5 ≥ 1.20 · base top +20–25% · own stretch percentile · ≥ 1.8 ADR over EMA10 | MT T4.3, DS K4, Q4, TH R73–R74, PZ P45 | archetypes CHOPPY_T2 2.0 ADR (TH R74) |
| X03 | EMA close trail: EMA9 / EMA10 / EMA20-21 / two closes below EMA21 / below both EMA10 and EMA20 / 10-week MA / EMA5 for parabolic / close-based with 2% hard buffer | MT XT06, DS C3, TH R55, PZ P41, P43, P46, P48, RT S5.06, WR W4.18 | EMA10/21 trails exist |
| X04 | Breakeven policy: at +1R · +2R · +3R · day 3 · only after first trim/extension · never | TH R54, PZ P44 | coil test: scale-1R-BE −0.101R vs time-stop −0.068R, CIs overlap (IC) |
| X05 | Time stop: 3-day no follow-through · 3/5/10/20 sessions · medianBurstDays · cut if follow-through absent | DS B1, WR W3.08, REC QS 1.4 | time3_0.5R best of three in coil test (IC) |
| X06 | Swing-low trail / one-timeframe break (first L_t < L_t−1) / close below prior-day low | DS C13, TH R56, DA D08, WR W7.41 | none |
| X07 | State-switch trail: accelerating → 2-day low; day-4 10MA then 5-min ORL | TH R57, MT T4.3 | none |
| X08 | Event exit: exit before results · sell 25–50% before · hold only with ≥ 2R cushion · IPO T+30 anchor exit · gap-down through all MAs exit at open | MT S12, G06, XT14, IE D1, TEST1, TH R78, DA D43, RT S5.08 | D11 +0.07R for exiting before results (PD) |
| X09 | Reversal-bar exit: bearish bar giving back 2 days · ≥ K of 6 key-reversal conditions · climax bar | TH R75, R120, MT B02 | none |
| X10 | Mean-reversion exit: first close > SMA5 · RSI2 > 85 above SMA5 · untapped flat/falling EMA50 ceiling | SQ S18, EGE §C | X4 used in WASHOUT best cell (CS) |
| X11 | Fixed targets: 1/1.5/2/3/5R · next opposing level · destination reference · min-reward gate 2.5R vs 5R | PZ P38, DA D46, RT S5.07, WR W4.51 | X6 triple barrier +1.8R/−1R/5d exists |
| X12 | IPO fast trim: > 2 ADR over EMA10 or upper wick > 45%; earlier trim than leaders | PZ P66, REC QS 5.2 | none |
| X13 | Native stop menu: LoD · 3-day low · swing low − {0, 0.1, 0.25} ADR · ADR-capped · round-number shading · three tranches 33/66/LoD · hard vs close-based | MT S08, XT01, TH R49, R51, PZ P37, WR W1.14, W2.23, W4.47–W4.48, W5.12, W7.43, RT S1.08 | stops ≤ 1 ADR R5 +0.027 vs ≤ −0.017 wider (IC) |
| X14 | Gap/circuit model: stop fill = min(stop, next open); locked day no fill; overnight size × 0.5; replay −9% index minute drop | TH R52, WR W5.20–W5.21, W8.36, RT S1.05, S3.02, S4.06, S6.21 | fill rule in CS harness |
| X15 | Burst partials by day: 50% at day-3 close, all if gap ≥ 20%, +8% → half; partial after 3–5 strong days | DS B1, MT T4.4 | none |
| X16 | Intraday: day-profit floor at 50% of day HWM; 15-minute rule below trail | WR W4.33, PZ P47 | none (Dhan) |

## C. Axes (test as conditioning axes, never as gates until supported)

| ID | Axis (levels) | Main sources | Own evidence |
|---|---|---|---|
| C01 | Index above rising SMA200 / 50 > 200 | PZ P01–P02, MT X06, XT10 | none |
| C02 | 21-EMA cycle switch (ON close > EMA21; OFF 2 closes below, 2nd below prior low); 20-EMA reclaim after N below; post-capitulation 4-step; FTD; day 4–6 stress test; cycle age | TH R80–R84, R114, R121, PZ P03–P04, DS C7, MT X05 | regime FLUSH/STRIKE labels exist |
| C03 | Breadth (% above SMA50; screen-count z; < / > 40%) | TH R86, R91, PAD | breadth 16.6% on 26-Oct (PD) |
| C04 | Regime state / state matrix / jump-model persistence | TH R110, PZ P05, SH H19–H20, WR W7.22, W7.65 | STRIKE hostile for momentum (JL) and WASHOUT lift 0 (CS) |
| C05 | Choppiness: ER15/ER60, Hurst ≷ 0.5, trend-vs-bracket share | SQ S10, WR W7.10–W7.11, W7.20, W8.49, DA D33 | ER switch not supported (CS); ER60 IC +0.0270 |
| C06 | India VIX tercile / bands / < 20 stop-trust | SQ S3, WR W4.30, W7.18, W7.27, RT S6.12 | none |
| C07 | Cross-stock correlation / crowding | WR W1.19–W1.20, W7.26, W8.40, SH H49 | none |
| C08 | Theme follow-through, group rank (top 10/20/40), leader vs laggard | PZ P09–P11, TH R30, MT XT05, RT S6.06 | theme_FT +, theme_leader − (IC) |
| C09 | RS percentile 70/80/90/98; RS line new high before price | TH R26, R89, R116, PZ P08, MT XT08 | RS63 IC +0.0226 (NW 1.46) |
| C10 | 3-day-run skip (with / against) | PAD; contra PZ P27 | none |
| C11 | ADR floor 3–5%; ADR-capped stop ≤ 0.5/1/1.5 ADR; rule-of-three stop cap | MT T05, XT09, TH R15, R50 | stop-ADR bins (IC) |
| C12 | Extension: ATR%-from-SMA50 ≤ 4; > 3.5 ADR over EMA50; > yearly-VWAP + 3σ veto | MT T07, XT13, WR W2.28, W7.14, RT S2.09–S2.10 | stretch IC ≈ 0 (IC) |
| C13 | Liquidity tier / scaled turnover / Amihud; non-index names | IE F-C, TEST3, PZ P07, WR W4.05, W7.48, RT S1.04, S2.05, S4.01 | tier splits in PP |
| C14 | MAX / IVOL lottery avoid | SQ S11–S12, SH H07–H08 | features built, display-only |
| C15 | Low-vol / quality / beta | SQ S13, IE F-G, F-H, SH H06 | none |
| C16 | EPS/sales ≥ 25% YoY, accelerating; guidance raise; earnings content | TH R19–R20, R88, PZ P12–P13 | none (W2 parser) |
| C17 | ASM/GSM/T2T status, F&O ban, exclusion list | IE G1–G3, I1, TEST4, WR W1.05 | ASM ≥ 2 already hard |
| C18 | Event proximity: results within N; anchor T+25..T+33; pledge rise/invocation; PSU OFS; QIP floor; earnings torpedo | IE B5, B8, C4, SH H32, WR W3.35, W7.47, W8.13, W8.28, RT S1.07, S5.32, S6.20 | D11 (PD) |
| C19 | MA structure: stage 2 (30-week), EMA9 > 21 > 50, SMA200 slope, golden cross | PZ P60, MT T01, T11, S07, B03, DS C1, TH R10, WR W7.66, RT S5.19 | TT8 built |
| C20 | Confluence / edge count / weekly & MTF support / Type I–III fusion | MT M01–M04, F01–F02, F07, XT12, TH R12, R87, PZ P59, P62, WR W4.20, W7.68, W8.44, RT S5.17, S5.21 | N ≥ 3 +0.01R UNPROVEN (JL) |
| C21 | Volume character: VDU, volume step-up, RVOL ≥ 1.25/2, HV1 | TH R05, R07, R13–R14 | pullback_VDU IC + (IC) |
| C22 | Character: MA respected, gap-down count, first base/gap, touch count | TH R11, R16 | none |
| C23 | Calendar: turn-of-month, expiry week | SQ S27, IE H1, H3 | none |
| C24 | Close location / delivery: DCR, close vs AVG_PRICE, delivery z, trades | TH R04, R95–R96, MT C04, RT S5.30 | auction-close break (EGE §L) |
| C25 | Momentum-crash / short-covering-rally flag; vol-managed scaling | SQ S8, SH H09, DA D36 | none |
| C26 | Universe breakout-failure rate (as-of, recent N breakouts); also a live brake input (P04) | BO C3 | none |

## D. Risk and process rules (mandates or routine — not backtest families)

| ID | Rule group (key numbers) | Key sources | Maps to |
|---|---|---|---|
| P01 | Fixed risk per trade 0.15–1% (J Law 0.3, Luk 0.5–1, Pryzby 0.5, Wright 0.5–1); units = floor(risk / \|entry − stop\|) | MT R05, XT02, PZ P52, P54, WR W3.50, W4.49, W5.11, W7.44, TH R64, SQ S28 | `risk_profile.py` (W0 mandates) |
| P02 | Open heat cap ~5% (Pryzby), correlated cluster ≤ 10% of risk capital, max positions, one exposure per stock | TH R58, R65, PZ P53, WR W5.18, W7.49, DA D39 | W7 allocator |
| P03 | Loss locks: day −2R, week −6R + review, drawdown kill-switch | WR W5.22–W5.23, W4.35, RT S3.03, S3.08 | `risk_limits.py` (exists −2/−4/−8/−15%) |
| P04 | Post-loss pause: 3 losses → 60-min pause (W4.36) vs half size (W5.24) vs review first (PZ P51); post-win cooldown | WR W4.31, W4.36, W5.24, PZ P51, RT S5.34–S5.35 | mandate rule; conflict G13 |
| P05 | Progressive exposure, performance-state multipliers (cold/neutral/hot, cap 2×), YTD-adjusted risk capital, Type I–III tiers, exposure throttle | MT XT03, R08–R09, TH R59–R63, WR W5.05–W5.08, W5.14–W5.16, W7.25, W7.69–W7.71 | W7 sim before use |
| P06 | Kelly / fractional Kelly / backtest haircut 10–30% | WR W4.55–W4.58, W5.01–W5.02, W6.33–W6.34, W8.30, W8.34 | held: Kelly off (EGE §F) |
| P07 | Evidence gates: sample size (~380 trades for ±5% at p 0.55), effective N, pre-registered falsifier, FDR, survivorship, decay monitor, regime-split reporting | WR W2.01, W3.31, W3.34, W1.29–W1.30, SH H14–H30, SQ S29 | proof protocol (EGE §G) |
| P08 | Pre-trade plan: thesis, invalidation, stop before entry, counterparty field, pre-mortem, checklist AND-gate | WR W2.09, W3.15–W3.16, W4.41–W4.42, W7.50, TH R69, PZ P36, RT S5.01 | UX decision record (Stage A) |
| P09 | Journal + MRA review: edge-count tags, process × outcome matrix, post-exit study, top-5/bottom-10, time-of-day/setup review | MT R01–R11, TH R99–R107, WR W2.06–W2.11, W7.32–W7.35, W7.52–W7.59 | UX journal/review |
| P10 | Execution hygiene: trade-through fills, no chasing (> 1.5% past pivot = late), live broker stop, cancel stale orders, no averaging down | TH R47, PZ P49, WR W2.21, W2.24, W5.26–W5.27, W7.51, W7.53 | ledger + UX |
| P11 | Cost/friction: net expectancy; friction > 20% of gross = problem; hurdle | WR W3.42–W3.46, W7.62–W7.63, IM Q2, SH H24, H33, H35 | proof protocol |
| P12 | Capacity: position ≤ X% of ADV / free float; exit capacity | WR W5.31–W5.32, W8.41, SH H36, RT S2.17, S6.13 | mandates capacity rows |
| P13 | Attribution: beta/factor/residual (IIMA factors), geometric growth, vol drag, skew, path Monte Carlo | IE F-A, TEST5, WR W5.40–W5.42, W6.21, W8.37–W8.38 | proof protocol |
| P14 | Operator routine: pre-session plan, focus caps 1–5, state check, platform lockout | TH R22, R92, R97–R98, WR W4.24–W4.29, W4.37, RT S5.09–S5.11 | UX TONIGHT routine |
| P15 | Go-live gates: paper first, minimum size, halt at −20% of stake, 100-trade progression | WR W8.01–W8.07, RT S3.22–S3.23, S4.11 | forward-paper gate |
| P16 | Benchmarks only: champion win rates 22–42%, SEBI 71% intraday / 91% F&O losers | MT R04, XT11, IM Q3, IE J1–J5, TH R119 | review benchmarks |
| P17 | Harness conventions: signal ≤ t, pivot knowability, fill rules, NSE session facts | DS H01–H11, IM Z/N/H rows, TH R09, WR W2.17 | testlab |
| P18 | Ops/compliance: algo rules (< 10 OPS, static IP — Likely), order guards, broker redundancy, contingency runbook | IM Q4, TH R111, RT S3.09, S4.08–S4.16, S7.10 | ops checklist |

## E. Intraday queue (Dhan; split every test at 2026-08-03 and 2026-09-07)

| ID | Item | Score | Sources |
|---|---|---|---|
| I01 | Stocks-in-play ORB, 5/15/30/60-min OR, top-N by 09:15–09:20 RVOL; skip OR < ~20 bps | 108 | IM T1–T2, DS Q3, TH R43–R44, MT XT07, WR W7.21 |
| I03 | VWAP trend / reclaim / pullback; gap-down VWAP reclaim (Shannon) | 108 | IM T4, MT T4.8 |
| I04 | AVWAP pullback anchored at results gap / breakout | 108 | IM T5 |
| I08 | PDH/PDL sweep fade, auction failure, 80-20 | 72 | IM T9, DA D30, DS C10 |
| I09 | NR4/NR7/inside-day intraday trigger | 54 | IM T8 |
| I02 | Gap-and-go vs fade (+ EOD gap hold/fill measurement, gap = open outside prior range) | 54 | IM T3, DA D22–D24, D44, TH R46, MT F08 |
| I05 | Opening-type classifier: Open-Drive, Test-Drive, Rejection-Reverse, Auction in/out, Judas swing | 48 | DA D16–D21, DS S7 |
| I06 | Market Profile from 30-min bars (estimated): IB, range extension, day types, VA 80% rule, 3-to-1 (book: 94% next-day, one bond market 1986–87), poor highs, rotation factor | 48 | DA D01–D15, D25–D28, D31–D32, D42, D45, IM T10 |
| I07 | Final-hour read redefined 14:30–15:10 (old last half-hour gone for F&O); CAS imbalance forward collection | 36 | IM T6–T7, WR W4.12, W7.04 |
| I10 | Luk first-hour flush → prior 1/5-min high break ≤ 3% off low | 36 | MT T4.1, PZ P31 |
| I12 | Intraday sector leadership (long-only) | 36 | IM T14 |
| I11 | Midday reversion, VWAP ± k·σ fade, block-flow dislocation buy | 24 | IM T12–T13, WR W4.23 |

Intraday filters (not families): IF1 time-of-day buckets/killzones (DS S6, WR W4.38, W7.77) · IF2 order-flow proxies/absorption (IM T11, WR W2.27, RT S5.26) · IF3 expiry-day filter (IM T16, IE I4, WR W4.16, RT S5.39) · IF4 band-magnet/ban proximity (IM T17) · IF5 time-of-day volume run-rate, first-hour pacing (TH R06, PZ PX1) · IF6 15m EMA50 body close + 5× ladder W/D/75m/15m (PZ P58, EGE §C) · IF7 MIS session/square-off rules (RT S3.01). No NSE peer-reviewed evidence for any intraday row (IM §5); ORB net replication ≈ 0R (DS Q3).

## F. Data and feeds we do not have yet

| Need | Families/axes | Status |
|---|---|---|
| Dhan 1/5/15/60-min history (5 years claimed, 90 days per request) | all I-rows, X16, IF* | owner re-auth; entitlement Unverified |
| Live pre-open indicative + CAS indicative/imbalance (forward only); historical depth | I02, I05, I07, IF2 | none historical (IM Q5) |
| Results backfill Dec-2025→Jun-2026; XBRL earnings content | F08, F09, C16 | W1 / W2 running |
| PIT identity history (routine vs opportunistic) | F11 | depth Unverified |
| IPO subscription, anchor lists, lock-in dates | F10, C18 | W2 |
| Index-event dates (Nifty, MSCI) | F15 | W2 / manual |
| Point-in-time NSE industry map; price-band history per stock-day; ASM/GSM history; delisted symbols | F17, C13, C17, P07 | missing (SQ §11) |
| India VIX history and futures curve | C06 | not ingested |
| AMC portfolios, shareholding, free float, SLB | C18, P12, deferred SQ S25 | W2 |
| IIMA factor library, risk-free series | P13, F18 | not local |
| Bid/ask L1 history; news sentiment; M&A/LBO; supplier links; macro factor series | P11, deferred SH/SQ/WR rows | none |
| Owner's own fills/journal | P09, P10, P15 | not in repo |

## G. Conflicts and how each test settles it

| # | Conflict | Settled by |
|---|---|---|
| G1 | Breakeven at +1R (`archetypes.py:328`, per PZ P44) vs Pryzby "do not move until extension" vs TH R54 +2–3R vs Sun day-3; own coil test: scale-1R-BE −0.101R vs time-stop −0.068R, overlapping CIs (IC) | X04 arms on identical F01/F03/F04 entries; absolute net R and round-trip rate |
| G2 | Momentum × STRIKE −0.24R, q 0.02 HARMFUL (JL, PD) vs momentum champions (Luk, Qullamaggie, Stockbee) | F07/F06 pre-register STRIKE as hostile cell; regime × family table, ex-STRIKE arm |
| G3 | theme_leader IC −0.0198 (NW −3.50) vs "buy the leader" (Luk, Flanders RS ≥ 98, PZ P08, TH R30) | F17 laggard vs leader arms on the same theme events |
| G4 | Bulk-deal CAR peaks at day +1 then drifts down (IE A1) vs "follow institutional buying" (SQ S23) | F12 entry t+1/t+2 with CAR from t+1; buyer-class and Partial-buy dials |
| G5 | Sweep-before-CHoCH lost out of sample (PAD claim, D) vs SMC requiring a sweep; own U&R negative | F05 sweep-required dial in the locked holdout; F02 standalone |
| G6 | Breakout champions vs BREAKOUT_CTRL −0.14R in chop | F06 only with ER/regime and theme_FT axes; must beat BREAKOUT20 control |
| G7 | Beach-ball RS (PZ P06, TH R27) vs flush-day RS5 IC −0.0571 (IC) | F16 measures RS over the whole correction, reports flush-only cells separately |
| G8 | Hold through earnings with cushion (MT S12, Soreide) vs D11 exit-before-results +0.07R | X08 arms: exit before / sell half / hold with ≥ 2R cushion |
| G9 | Presence/delivery footprint as entry vs PV −0.79% and PRESENCE_T1 −0.073R | F14 stays discovery; delivery only as C24 axis |
| G10 | US PEAD vs India efficient/negative (IE C1) | F08 positive vs negative legs separately |
| G11 | WASHOUT lift vs touch-fill optimism (REC §1); PP shows trade-through flattery only +0.003R at a shallow limit | W5a trade-through re-run decides; deeper limits may differ |
| G12 | Pryzby 5R minimum reward vs 2.5R focus plan; Luk 22% win rate | X11 min-reward gate 2.5R vs 5R on existing outcomes |
| G13 | Three losses: 60-min pause (W4.36) vs half size (W5.24) vs review first (PZ P51) | W7 sim on own losing streaks (D12 had a 17-trade streak, PD) |
| G14 | Kelly (WR W4.55, W6.33) vs EGE Kelly off | stays off until full payoff tails exist |
| G15 | Momentum lives in low-turnover names (IE F-C) vs liquidity floors (₹5 Cr; Ariel $60M) | C13 tercile on every family; capacity reported |
| G16 | ER/Hurst switch (SQ S10, WR W7.11) vs Phase 1 "switch not supported" | C05 as axis only |
| G17 | Close-based stops (TH R51, R55, PZ P41) vs hard stop better (PAD claim) and EGE hard intrabar stops | X13 hard vs close arms |
| G18 | MF adds contrarian (IE B3) vs flow-following | deferred until W2 AMC data |
| G19 | Size/small-cap premium (high-ADR universes) vs India SMB ≈ 0 (IE F-A) | C13 tiers; no small-cap tilt assumed |
| G20 | "No trades inside the base / in the middle of nowhere" (BO A10, its §E G1) vs WASHOUT (our only robust lift) and MA-pullback lanes | F23 vs F01 vs F04 in the same regime cells, absolute net R after costs |
| G21 | "Intraday ORB is noise" (BO D4, its §E G2; one trader, bear pocket, 1.8–2.5% stops) vs the owner's intraday ask (W9) | I01 stays queued; stop-size sensitivity reported |
| G22 | Fixed 4.5% stop (BO B1, its §E G3) vs ADR-based stops | F23 named version vs lab twin in one funnel; X13 arms |
| G23 | Breakeven after the Qullamägi partial (BO B3, its §E G4) | third source on G1; same X04 test |

## H. Item ledger (every input item → one disposition)

Codes: F = entry family (§A), X = exit version (§B), C = axis (§C), P = process rule (§D), I/IF = intraday family/filter (§E), REJECT(reason), DEFER(missing data). Coverage was checked by a script that extracts every row id from each file and refuses missing, extra or duplicate ids (result: in 1,172, out 1,172).

**MT** (`catalogue_modern_traders.md`) — F02: G05,E04 · F03: M06–M08,S01–S06,S09,S11,E02,E05,B02,T4.2 · F04: T03,T09,T4.1,T4.9c · F05: X04,X08 · F06: T08,S13,C03,T4.7,T4.9a · F07: T06,B01 · F08: T10,S10,G01–G04,E03,E06,T4.4,T4.5,T4.9d · F10: T4.6 · F16: X07 · F19: T02,C01,C02,E01,X01–X03 · X01: XT04 · X02: T4.3 · X03: XT06 · X08: S12,G06,XT14 · X13: S08,XT01 · C01: X06,XT10 · C02: X05 · C04: M09 · C08: XT05 · C09: XT08 · C11: T05,XT09 · C12: T07,XT13 · C19: T01,T11,S07,B03 · C20: M01,M03,M04,F01,F02,F07,XT12 · C24: C04 · P01: R05,XT02 · P05: R08,R09,XT03 · P07: R03 · P08: R10 · P09: M05,R01,R02,R06,R07,R11,XT15 · P10: F03 · P16: R04,XT11 · I01: XT07 · I02: F08 · I03: T4.8 · REJECT(all-short nano caps; no overnight cash shorts): T4.9b · REJECT(intraday short): F05 · REJECT(short side): T04,T12,S14,F04

**DS** (`catalogue_discretionary_smc.md`) — F01: K5 · F02: S1,C11,C12,C14 · F04: K2,C9 · F05: K1,S2 · F06: Q1,B2,K3,C2,C4–C6,C8 · F07: B1 · F08: Q2,B3 · F20: S3–S5 · X02: K4 · X03: C3 · X06: C13 · C02: C7 · C19: C1 · P17: H01–H11 · I01: Q3 · I05: S7 · I08: C10 · IF1: S6 · REJECT(no usable definition): S8 · REJECT(short; reused as X02 overlay): Q4

**SQ** (`catalogue_systematic_quant.md`) — F01: S1–S3,S18,S19 · F08: S14 · F09: S15 · F11: S22 · F12: S23 · F14: S16 · F15: S26 · F17: S7,S20 · F18: S4–S6,S9 · F21: S24 · F22: S17 · C05: S10 · C14: S11,S12 · C15: S13 · C23: S27 · C25: S8 · P01: S28 · P07: S29 · DEFER(AMC portfolios not ingested; W2): S25 · DEFER(no customer-supplier link data): S21

**IM** (`catalogue_intraday_microstructure.md`) — F22: T15 · P11: Q2 · P16: Q3 · P17: Z1–Z4,N01–N10,Q1,Q5,H1–H9 · P18: Q4 · I01: T1,T2 · I02: T3 · I03: T4 · I04: T5 · I06: T10 · I07: T6,T7 · I08: T9 · I09: T8 · I11: T12,T13 · I12: T14 · IF2: T11 · IF3: T16 · IF4: T17

**IE** (`catalogue_india_evidence.md`) — F01: B1,F-I · F07: G4 · F08: C1 · F10: D2,D4 · F11: B6 · F12: A1,A3–A5 · F13: B7,C2,C3,C5 · F14: A2,B9,TEST2 · F15: E1–E4 · F18: F-B,F-D,F-E,F-F · F21: I2 · X08: D1,TEST1 · C04: I3 · C13: F-C,TEST3 · C15: F-G,F-H · C17: G1–G3,I1,TEST4 · C18: B5,B8,C4 · C23: H1,H3 · P13: F-A,TEST5 · P16: J1–J5 · IF3: I4 · REJECT(daily FII/DII follows returns; not a trigger): B2 · REJECT(noise; tiny samples): H2 · DEFER(AMC/MF holdings not ingested; W2): B3,B4 · DEFER(lock-in holder-type dates not ingested): D3

**TH** (`books/traders_handbook.md`) — F02: R37,R40 · F03: R41 · F04: R39,R42,R117 · F06: R08,R31,R33,R34,R38 · F07: R93 · F08: R23–R25,R29,R32,R45,R94,R113 · F10: R17,R21 · F16: R27,R28,R85 · X01: R70–R72,R76 · X02: R73,R74 · X03: R55 · X04: R54 · X06: R56 · X07: R57 · X08: R78 · X09: R75,R120 · X13: R49,R51 · X14: R52 · C02: R80–R84,R114,R121 · C03: R86,R91 · C04: R110 · C08: R30 · C09: R26,R89,R116 · C11: R15,R50 · C16: R19,R20,R88 · C19: R10 · C20: R12,R87 · C21: R05,R07,R13,R14 · C22: R11,R16 · C24: R04,R95,R96 · P01: R64 · P02: R58,R65 · P05: R59–R63,R66–R68 · P07: R90,R108,R112 · P08: R03,R36,R69,R109 · P09: R02,R35,R77,R79,R99–R107,R115 · P10: R47,R53 · P14: R01,R22,R48,R92,R97,R98 · P16: R18,R119 · P17: R09 · P18: R111 · I01: R43,R44 · I02: R46 · IF5: R06 · REJECT(chart layout; MA set covered by C19): R21a · DEFER(image-only chapter unreadable): R118

**PZ** (`books/pinpoint_trading_pryzby.md`) — F02: P25,P30 · F03: P26 · F04: P23,P27–P29,P34 · F05: P22,P24 · F06: P19–P21,P33,P35,P61 · F08: P15–P17 · F10: P63–P65 · F16: P06 · X01: P42 · X02: P45 · X03: P41,P43,P46,P48 · X04: P44 · X11: P38 · X12: P66 · X13: P37 · X16: P47 · C01: P01,P02 · C02: P03,P04 · C04: P05 · C08: P09–P11 · C09: P08 · C13: P07 · C16: P12,P13 · C19: P60 · C20: P59,P62 · P01: P52,P54 · P02: P53,PX3 · P04: P51 · P05: P50 · P08: P36,P55 · P09: P56 · P10: P49 · P13: P40 · P14: P14 · P16: P39,PX2,PX4 · I01: P32 · I10: P31 · IF5: PX1 · IF6: P58 · REJECT(margin leverage; cash long-only): P57 · REJECT(short side): P18

**DA** (`books/mind_over_markets_dalton.md`) — F03: D09,D34 · F06: D29,D35,D37 · X06: D08 · X08: D43 · X11: D46 · C05: D33 · C25: D36 · P01: D38 · P02: D39 · P08: D47 · P09: D40 · P10: D41 · I02: D22–D24,D44 · I05: D16–D21 · I06: D01–D07,D10–D15,D25–D28,D31,D32,D42,D45 · I08: D30

**SH** (`books/quantamental_revolution_sharma.md`) — F08: H04 · F17: H46 · F18: H02,H23 · C04: H19,H20 · C07: H49 · C14: H07,H08 · C15: H06 · C18: H32 · C25: H09 · P07: H10,H11,H13–H18,H21,H22,H26–H30,H47,H48,H52,H53 · P11: H24,H33,H35,H37 · P12: H36 · P13: H01 · P17: H12,H34 · REJECT(India SMB ~0; no swing use): H05 · REJECT(beta-neutral long-short; long-only): H25 · REJECT(crash-basket hedge; long-only cash): H51 · REJECT(market-neutral optimiser; long-only): H31 · REJECT(risk-model-free optimiser; no optimiser book): H50 · DEFER(M&A/LBO data absent): H38–H41 · DEFER(book-value fundamentals not ingested): H03 · DEFER(news-sentiment feed absent): H42–H45

**RT** (`books/real_trading_schlaepfer.md`) — F01: S5.20,S6.19 · F03: S5.24 · F06: S5.22 · F07: S2.08 · F08: S1.15,S4.04,S4.05,S5.27 · F10: S4.03,S6.05 · F13: S5.29 · F20: S5.25 · X03: S5.06 · X08: S5.08 · X11: S5.07 · X13: S1.08 · X14: S1.05,S3.02,S4.06,S6.21 · C04: S2.01,S5.31,S5.37 · C06: S6.12 · C08: S6.06 · C12: S2.09,S2.10 · C13: S1.04,S2.05,S2.06,S2.16,S4.01,S4.02,S5.40,S6.01 · C18: S1.07,S5.32,S6.20 · C19: S5.19 · C20: S5.17,S5.21 · C24: S5.30 · P01: S5.03 · P02: S3.18,S3.20,S4.07,S4.14,S6.09 · P03: S2.13,S3.03,S3.08 · P04: S3.19,S5.34,S5.35 · P05: S3.04,S6.11 · P07: S6.18 · P08: S1.09,S5.01,S5.02,S5.14 · P09: S3.21,S5.12,S6.14 · P10: S5.18,S5.36 · P11: S1.03,S3.14,S3.15 · P12: S2.17,S6.13 · P13: S3.26,S5.04 · P14: S2.14,S5.09–S5.11,S5.15,S5.33 · P15: S3.22,S3.23,S4.11,S5.13,S6.10 · P16: S3.10–S3.12,S3.25,S4.15,S5.05,S7.08 · P17: S1.01,S1.02,S1.10,S1.11,S3.07,S3.16 · P18: S2.12,S3.09,S3.13,S3.17,S3.24,S4.08–S4.10,S4.13,S4.16,S5.38,S6.15–S6.17,S7.10 · IF2: S5.26 · IF3: S5.39 · IF7: S3.01 · REJECT(PFOF absent on NSE): S2.15 · REJECT(US market structure): S2.02–S2.04 · REJECT(US retail share; no data): S2.07 · REJECT(US survey): S7.09 · REJECT(crypto leverage): S6.08 · REJECT(definition only): S1.06 · REJECT(derivatives out of scope): S1.13,S1.14 · REJECT(endnote context; no rule): S7.01–S7.07,S7.11 · REJECT(foreign-market policy; N/A): S6.02–S6.04 · REJECT(human exam): S4.12 · REJECT(macro FX): S5.28 · REJECT(no threshold): S1.12 · REJECT(prop payout): S6.07 · REJECT(prop-firm economics): S3.05,S3.06 · REJECT(short interest; long-only): S2.11 · REJECT(short side): S5.16,S5.23

**WR** (`books/art_business_professional_trading_wright.md`) — F01: W1.10,W1.13,W7.13,W8.50 · F02: W6.19,W6.20 · F05: W7.40 · F06: W6.18,W7.19 · F08: W4.04,W6.12 · F15: W1.11,W1.12,W1.15,W2.26,W4.09–W4.11 · F18: W6.04,W7.08,W7.09,W8.51 · F19: W6.13 · F21: W4.15 · X03: W4.18 · X05: W3.08 · X06: W7.41 · X11: W4.51 · X13: W1.14,W2.23,W4.47,W4.48,W5.12,W7.43 · X14: W5.20,W5.21,W8.36 · X16: W4.33 · C04: W1.18,W2.33,W3.14,W3.20,W4.62,W5.35,W7.01,W7.07,W7.22,W7.65,W8.48 · C05: W7.10,W7.11,W7.20,W8.49 · C06: W4.30,W7.18,W7.27 · C07: W1.19,W1.20,W7.26,W8.40 · C12: W2.28,W7.14 · C13: W4.05,W7.48 · C17: W1.05 · C18: W3.35,W7.47,W8.13,W8.28 · C19: W7.66 · C20: W4.20,W7.68,W8.44 · P01: W1.03,W3.10,W3.17,W3.29,W3.50,W4.45,W4.49,W4.52,W5.04,W5.11,W5.13,W5.19,W6.30,W6.35,W6.36,W7.44,W7.67,W7.73 · P02: W1.21,W1.23,W2.18,W3.11,W5.18,W5.34,W5.37,W5.38,W5.43,W7.49,W7.61 · P03: W1.04,W1.22,W2.20,W3.05,W3.59,W4.35,W5.22,W5.23,W6.24,W7.38,W8.04,W8.11 · P04: W4.31,W4.34,W4.36,W4.46,W5.24,W6.25,W7.46 · P05: W2.37,W3.51,W4.32,W4.50,W5.05–W5.08,W5.14–W5.16,W6.16,W6.31,W7.25,W7.42,W7.60,W7.69–W7.72,W7.80,W8.08,W8.10,W8.35,W8.45 · P06: W3.30,W4.55–W4.58,W5.01,W5.02,W6.33,W6.34,W8.30,W8.34 · P07: W1.24,W1.25,W1.29,W1.30,W2.01,W2.04,W2.05,W2.30,W2.31,W2.35,W3.02–W3.04,W3.21,W3.24,W3.25,W3.31,W3.33,W3.34,W3.39,W3.40,W3.55–W3.57,W4.07,W4.19,W4.53,W5.03,W5.17,W5.39,W6.03,W6.06,W6.07,W6.10,W6.11,W6.37,W7.02,W7.03,W7.24,W7.34,W7.37,W8.47,W8.53,W8.54,W8.56,W8.59 · P08: W1.06,W1.16,W1.17,W2.09,W2.12,W2.14,W2.25,W3.12,W3.13,W3.15,W3.16,W3.41,W3.58,W4.01,W4.02,W4.22,W4.41,W4.42,W5.28–W5.30,W6.15,W6.17,W7.30,W7.31,W7.39,W7.45,W7.50,W8.42,W8.43 · P09: W1.02,W1.32,W2.06–W2.08,W2.10,W2.11,W2.16,W2.36,W3.06,W3.19,W3.26,W3.52,W4.03,W4.06,W4.17,W4.39,W4.60,W4.61,W4.63,W4.64,W4.67,W5.25,W6.09,W7.32,W7.33,W7.35,W7.52,W7.54,W7.56–W7.59,W7.74–W7.76,W7.78,W7.79,W8.05,W8.14,W8.21,W8.23,W8.25 · P10: W1.26,W2.19,W2.21,W2.24,W3.18,W3.44,W4.21,W4.43,W4.44,W4.65,W5.26,W5.27,W7.51,W7.53,W7.55,W8.18,W8.26,W8.27,W8.52 · P11: W1.07,W1.27,W2.15,W3.42,W3.43,W3.45,W3.46,W3.48,W3.49,W4.59,W7.62,W7.63,W8.17,W8.32,W8.55 · P12: W2.34,W5.31,W5.32,W8.41 · P13: W1.28,W2.03,W2.38,W2.39,W3.23,W3.27,W3.28,W3.36–W3.38,W3.47,W3.53,W3.54,W3.60,W3.61,W4.54,W5.09,W5.10,W5.36,W5.40–W5.42,W6.02,W6.05,W6.21,W6.22,W6.26,W6.27,W6.32,W7.05,W7.06,W7.17,W7.23,W8.20,W8.31,W8.33,W8.37–W8.39,W8.57,W8.58 · P14: W2.13,W3.09,W4.24–W4.29,W4.37,W4.40,W4.66,W7.36 · P15: W6.29,W8.01–W8.03,W8.06,W8.07,W8.09 · P16: W2.02,W2.40,W4.08,W6.08,W7.12,W7.15,W8.29 · P17: W1.01,W1.09,W2.17 · P18: W2.22 · I01: W7.21 · I06: W2.29 · I07: W4.12,W7.04 · I11: W4.23 · IF1: W4.38,W7.77 · IF2: W2.27 · IF3: W4.16 · REJECT(AUM operations; N/A): W8.24 · REJECT(Dec tax-loss; India FY is Apr-Mar): W4.13 · REJECT(FX/bond carry; out of scope): W7.16 · REJECT(GIPS; no outside capital): W8.22 · REJECT(US HFT share): W1.31 · REJECT(allocator norms; no outside capital): W8.19 · REJECT(claim not supported by its formula): W3.32 · REJECT(conviction scale undefined): W3.01 · REJECT(definition only): W2.32 · REJECT(framing, not a rule): W1.08 · REJECT(funded-program business rule): W8.15,W8.16 · REJECT(index-short hedge; long-only): W5.33 · REJECT(macro reflexivity; not testable): W6.14 · REJECT(margin liquidation; no margin in delivery): W6.23 · REJECT(no such NSE product): W4.14 · REJECT(no update formula): W8.46 · REJECT(no update function): W3.07 · REJECT(prop-firm rule; not adopted): W8.12 · REJECT(rebalancing harvest; not a swing lane): W6.28 · REJECT(short hedge leg; long-only): W6.01 · REJECT(stock-bond hedge; no bond sleeve): W7.29 · REJECT(unreproducible figures): W3.22 · REJECT(unverified; recompute disagrees): W2.41 · DEFER(India VIX futures curve not ingested): W7.28 · DEFER(macro factor series not ingested): W7.64

**BO** (`books/breakouts_100_trades_transcript.md`) — F06: A12 · F14: A11 · F23: A1–A10 · X01: B3 · X03: B5 · X05: B4 · X11: B2 · X13: B1 · X14: B6 · C01: C1 · C02: C2 · C04: C4 · C08: A13 · C09: A15 · C16: A14 · C26: C3 · P02: D1 · P05: A16,C5,D3 · P15: D2 · P16: D5 · I01: D4

| Source | In | Family | Exit | Axis | Process | Intraday | REJECT | DEFER | Out | In = Out |
|---|---|---|---|---|---|---|---|---|---|---|
| MT | 106 | 50 | 8 | 22 | 17 | 3 | 6 | 0 | 106 | yes |
| DS | 45 | 23 | 3 | 2 | 11 | 4 | 2 | 0 | 45 | yes |
| SQ | 29 | 19 | 0 | 6 | 2 | 0 | 0 | 2 | 29 | yes |
| IM | 45 | 1 | 0 | 0 | 28 | 16 | 0 | 0 | 45 | yes |
| IE | 57 | 27 | 2 | 15 | 7 | 1 | 2 | 3 | 57 | yes |
| TH | 122 | 25 | 16 | 31 | 44 | 4 | 1 | 1 | 122 | yes |
| PZ | 70 | 23 | 11 | 15 | 15 | 4 | 2 | 0 | 70 | yes |
| DA | 47 | 5 | 3 | 2 | 5 | 32 | 0 | 0 | 47 | yes |
| SH | 53 | 4 | 0 | 8 | 27 | 0 | 5 | 9 | 53 | yes |
| RT | 146 | 13 | 8 | 22 | 70 | 3 | 30 | 0 | 146 | yes |
| WR | 420 | 24 | 14 | 35 | 312 | 9 | 24 | 2 | 420 | yes |
| BO | 32 | 12 | 6 | 7 | 6 | 1 | 0 | 0 | 32 | yes |
| **Total** | 1172 | 226 | 71 | 165 | 544 | 77 | 72 | 17 | 1172 | yes |

Risks:
- Dispositions are per-row judgments; P-group counts could move, totals cannot.
- Priority factors are ordinal judgments, not measured; a 1-point change in E moves F17 from 243 to 162 and could reorder Batch 1.
- Theme results rest on a static industry snapshot (IC "Theme" block) — Likely mild look-ahead; F17 needs a point-in-time map before any verdict.
- External-literature numbers are quoted from the catalogues, not re-read at source; several are Likely/Unverified there and stay so here.
- The brief states presence-pullback RECOVERY ≈ 0/+0.05R; PP shows +0.00 to +0.01R. I used the file.
- `archetypes.py:328` behaviour is quoted from PZ P44; I did not open the code.
