# SatMaps cliff notes, 25 Oct – 4 Nov 2026

This is the short version of `SATMAPS_ANALYSIS_COMPILATION_2026-11-04.docx` (~90k words: 237 chat analyses plus 11 research reports). It is organised by topic, not by date. The date tags [26 Oct] etc. point back to the full compilation.

Markers:
- **Certain** = measured on repo data;
- **Reported** = web sources;
- **Likely** = my reading.

Nothing here is PROVEN; forward paper decides.

## 1. Bottom line in eight lines
1. **Market regime:** 2025 was 84% CHOPPY and 2026 68%. The tool was built for breakouts and tested mostly in chop. [ROUTER_HISTORY]
2. **Why no edge so far:**
   - generic selection doesn't beat random (+0.06R, CI crosses 0);
   - costs (−0.10R) and chasing entries (−0.09R) bleed;
   - tight-in-the-wrong-place stops make it worse.

   [AUTOPSY]
3. **Our tests were too one-dimensional:**
   - mostly 2023–26 chop only;
   - medians and short time exits cut off the tail;
   - payoff 2.2–2.5× against Luk 8.0× / Qullamaggie 9.1×. The gap is stop placement and holding winners, not picks.

   [4 Nov]
4. **Where conditional edge shows** (PROMISING-IN-STATE, not proven):
   - **IPO bases**: SHALLOW_NARROW +0.68 ADR in CHOPPY, +1.12 in EXPANDING; the 2016–26 base breakout +0.20R vs +0.06R random;
   - **EP 8–12% gap in CHOPPY** (D20 +3.9%, n 63);
   - **WASHOUT** dips (contested);
   - **Sakata Stage-2 pivot in EXPANDING** (+0.55 ADR, n 561).
5. **Flows today:**
   - FIIs are short-covering from an extreme (index-futures long ≈ 11%) after record selling;
   - DIIs accumulate large caps and block supply but hold cash in small-cap funds;
   - the rally is large-cap only.
6. **Playbook implied for chop:**
   - pullback reclaims at the 9/21 EMA + AVWAP in sponsored liquid names;
   - washouts in strong names;
   - dEP 8–12% in liquid names;
   - IPO bases only with sponsorship;
   - no small-cap breakout chasing.
7. **Frame:**
   - the owner's **Polymorphic Trading Engine Architecture** is the blueprint (§2b): route each stock to one of four teacher engines by state and stock character;
   - plus one 8-layer market model (macro → flows → breadth → sector → sponsorship → setup → execution); every study is stamped with the same state. [MARKET_MODEL_HOLISTIC]
8. **Next:** the R3 chop studies across every chop episode 2011–2026, with state vector, tight-stop variants and Luk exits → lanes → forward paper.

## 2. The frame: holistic market model (4 Nov)
- **The chain:**
  - L0 global liquidity (US10Y, Fed, Brent, AI-capex pull);
  - L1 India macro (INR, crude→CAD, RBI);
  - L2 institutional flows and positioning;
  - L3 breadth and cap-tier rotation;
  - L4 sector/theme;
  - L5 stock sponsorship and lifecycle (IPO age, FPI/MF QoQ, blocks, delivery, EP, lock-ins);
  - L6 setup;
  - L7 execution and risk (stop width, exits, sizing by own streak).
- **Macro/flow layers condition results, never trigger trades.** Price leads flow data by 2–3 sessions (owner's doc).
- **Rule:** every new example or reference gets filed into a layer; it never resets the analysis (owner, 4 Nov).

## 2b. The backbone blueprint: "Polymorphic Trading Engine Architecture" (owner docx, 1 Nov)
**What it says:**
- turn SatMaps from fixed rule checklists into a **polymorphic research-desk state machine**;
- read the market state and stock character, then route each stock to one of four teacher engines with its own setups, stops and exits;
- ingested 1 Nov as a 256-item ledger; most components are now in code.

**Teachers:**
- **Manas:** EOD SVRO, 20/50 EMA VDU pullbacks, strict risk math, size cut when the daily range blows out.
- **Umang:** MBI breadth gate, EP/PEAD, early entries via recursions and spurts, sell into strength.
- **Sakata/Dalton:** San-po with delivery drying up in the rest bars, flush-and-reclaim, Oops reversal, 3-to-1 days. Dalton's 94% figure comes from a 1986–87 US T-bond sample, so it is unverified for NSE.
- **Chhirag:** mother-child pattern nesting, depth-to-duration, VCP contractions, the **5-class IPO taxonomy** (J-curve/flag, shallow-narrow, shallow-wide, deep-wide, bottom-carving > 40% veto).

**Presence (EOD bhavcopy):**
- Deliv_Z ≥ 2 + Ticket_Z ≥ 1.5 + DCR ≥ 0.70 + close > AVG_PRICE;
- accumulation/distribution delta;
- volume step-up;
- HV1/HVIPO;
- **never buy the delivery-spike day; wait for day 2**.

**Freshness:**
- Stage-2 base count: bases 1–2 favoured, 3 cut, 4+ veto;
- the first MA touch is best;
- RS new high before price.

**Regime:** Nifty vs 200 SMA/21 EMA, plus Hurst + mean pairwise correlation + VIX 18/25. The doc itself says to start with 2 modes and use Hurst only as a secondary signal.

**Exits:** a Kalman trail (re-initialised on gaps); in chop, harvest 33–50% at +1–1.5R. This **disagrees with Luk** (trim 15%, trail 85%) and with the owner's rule of thirds; R3 tests all three by state.

**Sizing:**
- non-ergodic: risk capital = start + YTD P&L;
- quarter-Kelly with haircuts;
- Cold/Hot from the last 5 trades;
- conviction sizing only after 100 live trades.

The doc's 0.5% flat risk **conflicts with the owner's ULTRA_HIGH 2%**; the owner's decision stands.

**Method warnings it gives (adopted):**
- residual alpha vs the momentum factor (does a setup beat plain momentum?);
- 108 buckets would starve each cell; ~380 trades are needed to tell 55% from 50%;
- run single-variable ablation sprints: exits → entry → regime → presence/IPO → sizing.

**Evidence so far for its ideas:** IPO SHALLOW_NARROW is PROMISING in both CHOPPY and EXPANDING, and the Sakata Stage-2 pivot is PROMISING in EXPANDING. Its other components are untested in a multi-state study until R3.

## 3. Evidence ledger: what was measured, by state
| Family | State | N | Result | Verdict / note | Src |
|---|---|---|---|---|---|
| Snipe/pullback selection vs random | 2023–26 | 3,381 | net −0.16R; selection +0.06 [−0.01, +0.10] at 5d | UNPROVEN; costs −0.10, entry −0.09 | AUTOPSY |
| Stops removed (counterfactual) | same | 1,171 stopped | +0.10 [−0.04, +0.24]R; 471 stopped trades later hit +1R/+2R/prior high | stops hurt but not the main leak | AUTOPSY |
| Stop floor 2.0 ADR | same | 3,384 | −0.155 → −0.063R | generic: random controls improve more (+0.127R); lift shrinks to +0.005 | MECHANICS |
| Limit at trigger (skip gap-ups) | same | — | −0.172R | refused gap-ups averaged **+0.466R**: chasing isn't the leak | MECHANICS |
| **IPO SHALLOW_NARROW base** | CHOPPY / EXPANDING | 183 / 93 | +0.68 [+0.22, +1.14] / +1.12 [+0.38, +1.95] ADR lift at D20, q 0.08 | PROMISING-IN-STATE | SEL_VS_RANDOM |
| **IPO base breakout 2016–26** (persistent buy-stop, EMA21 trail) | all / chop / non-chop | 2,168 / 1,718 / 450 | +0.20R / +0.13R / +0.47R vs seasoned +0.11R, random +0.06R; payoff 2.5 | vintage-dependent: 2017 +0.41, 2021 +0.83, 2023 +0.34; 2018 −0.40, 2025 −0.08, 2026 −0.02; cohort contaminated by renames/SME migrations → rebuild | 4 Nov |
| Young IPO d15–75 | 2025–26 | 60 | +0.35R [+0.12, +0.89] | heavy-tailed | 28 Oct |
| Old IPO study (next-day fill only) | — | 461 episodes, 47 fills | INSUFFICIENT-N | starved test, **not "no edge"** | EP_IPO |
| **EP gap 8–12%, next-open** | CHOPPY | 63 | D20 median +3.9%, win 59%, 73% reach +2 ADR | PROMISING-IN-STATE; 30 days is not the right single checkpoint | EP_IPO |
| EP gap < 6% | EXPANDING | — | D20 −5.2%, D60 −13.0% | WEAK | EP_IPO |
| dEP 6–8% / 8–12% | CHOPPY | — | D20 +1.3% / +2.6% | UNPROVEN | EP_IPO |
| Sakata Stage-2 pivot | EXPANDING | 561 | +0.55 ADR, q 0.04 | PROMISING-IN-STATE | SEL_VS_RANDOM |
| WASHOUT_RSI2 limit dip | 2025–26 chop | 1,085 | +0.16R lift [+0.07, +0.26], but +0.02R absolute | later: fresh-data lift +0.024R; paper −0.58R over the last 40 trades → **Contradicted** in forward paper | 28 Oct → 1 Nov |
| Presence (footprint-first list) | live | 1,538 | next-day big moves 13.8% vs 3.2% market; as an entry −0.07R | **attention ≠ entry**: a WATCH list, not a trigger | 31 Oct |
| Quiet accumulation | — | 74 locked-year events | +0.259R lift (q 0.011) → failed in the locked year | UNPROVEN | 1 Nov |
| Price-action discovery | — | 43,226 tests | 41 passed; 0 of 41 held in the locked year | overfit risk is real | 1 Nov |
| Leader pullback 1–2 sessions post-flush | 2016–26 | ~2,000 | +0.24R overall, +0.03–0.05R in 2025–26 | demoted PROVEN → UNPROVEN by Fable review | 26 Oct |
| All 2026 candidates taken | 2026 | 373 | 34% win, −0.08R, max DD −50R | baseline | 26 Oct |
| Breakout chase | chop | — | −0.14R | fails in chop (owner doc + Luk agree) | 28 Oct |
| PETRONET U&R "+4.36R" | 1 stock | 8 | recomputes to ≈ +4.32R | a template, not evidence | 26 Oct / 4 Nov |

## 4. Why the tool hasn't produced edge yet (diagnosis)
1. **Sample.** Tests sat mostly in 2023–26, and that was mostly chop. 16 years of bars (2010–2026, 4,045 sessions) were unused.
2. **Metric.** Medians and 5–20-day exits truncate the tail. Top traders win 19–25% and earn ~73% of the year from ~10 trades (Luk: 10 trades = +220.6R of +300.1R).
3. **Risk denominator.** Our structure stops run up to 15%; their stops are 1.3–2.4%. The same move pays 3–6× the R. We also cut winners early (1/3 at +1.2R). Luk trims only 15% at +3–5R and trails 85% on 9/21 EMA closes.
4. **Selection was generic.** No state conditioning, no sponsorship, no flows. Pooled ≈ 0 hides conditional cells (IPO, EP, Stage-2) that are positive.
5. **Look-ahead bugs.** `regime.py` changed 131 of 2,916 labels when fixed. Gap-through stops had been priced at the stop, not the open. Some earlier studies were partly wrong. [1 Nov]

## 5. Flows and macro thesis (4 Nov)
**Why FIIs sold (Reported, ≈ ₹2.95–3.1 lakh cr YTD):**
- the US10Y–India spread compressed to ~190 bp (US10Y 5.3%), so hedged carry is negative;
- INR −7% (record 96.9) on $100+ crude;
- AI-capex money pulled to North Asia;
- they hedged rather than sold outright (Certain): index-futures long share 13.9% → 10.1%, puts long +553k.

**They rotated rather than left (Certain):** FPI stakes rose in new-age listings:
- Lenskart 12.8 → 18.3%;
- Meesho 5.2 → 9.8%;
- Shadowfax 8.8 → 16.3%;
- Groww 6.9 → 10.9%;
- Eternal 27.4 → 31.5%.

Primary-market buying stayed positive (Reported).

**Why they're back (late Oct):**
- US10Y down to 5.08% and the Fed on hold;
- INR to 94.9;
- Nifty −14% YTD made large caps cheaper;
- FII ownership at a 14-year low.

The sequence was futures covering first (27 Oct: −280k → −221k contracts), then cash (+₹17.7k cr over 3 sessions). The rally is large-cap only: Nifty50 +6.2% vs Smallcap250 −3.0% over 1 month (Certain).

**DIIs:**
- SIP inflows are a record ₹32.5k cr/month (Reported);
- MF + insurers bought +₹41k cr of block supply over 120 sessions, mostly from promoters (−₹29.7k cr) and FPIs (Certain);
- equity-scheme cash is ₹1.83–1.85 lakh cr (~4–4.6%), while small-cap funds hold 13–16% cash;
- **accumulating in large caps and supply events; sitting on cash in small caps;**
- right now they are supplying into FII buying (−₹8.2k cr over 3 sessions).

Retail is the counterparty: clients are 83% long index futures.

**Hypotheses to test (axes, not triggers):**
- **H1** absorption regime → pullback reclaims work, breakouts fail;
- **H2** FII short-covering → large caps lead small (live now);
- **H3** MF/Ins block buy → the block price acts as a floor;
- **H4** dual sponsor (FPI + MF up) → bases resolve up;
- **H5** INR/crude sector routing;
- **H6** small-cap sponsor gap;
- **H7** IPO lock-in calendar.

## 6. Practitioner rules
**Chop playbook (owner docs + teacher ledgers; test ranges in PRACTITIONER_RULE_SPECS):**
- **A1 U&R / MA reclaim:** close back above the 21 EMA / 50 SMA after a ≥2-session pullback with VDU (vol 0.5–1.0× of 50-day); DCR 0.50–0.75. Stop 0.25–1.0 ADR under the pullback low. Exit thirds (1.0–3.0R, stretch 1.5–3.0 ADR, runner on a 9/10/20 EMA close).
- **A2 Washout:** 1.0–3.0 ADR below the 21 EMA / RSI2 < 10 in a strong stock. Limit entry. Exit at the first close above the 5 SMA.
- **A3 dEP days 3–8:** liquid (₹10–35 cr). Flag above the day-1 low / VWAP. Exclude circuit-locked day 1 and > 15% pre-runs.
- **A4 Down-day resilience + RS new high before price,** entered on a pullback reclaim.
- **A5 IPO windows:** d15–75 and d95–150 above the listing AVWAP; blackout d160–195 (pre-IPO unlock).
- **A6 Four-pillar model** (distance to MA, VDU, DCR, liquidity): test vs all features by rank IC.
- **A7 Breakout baseline:** 20-day high.
- **A8 PETRONET thresholds:** fitted on 8 trades, not usable as-is.

**Martin Luk** (461 trades, 2026; Kinfo-verified 20.4% win, $4.2M over 12 months):
- win 19.3%, median stop 1.28% (1m/5m AVWAP), payoff 8.0× (+10.4% / −1.3%), expectancy ≈ +0.74R;
- 65.9% of longs are pullbacks into a rising 9/21 EMA + AVWAP after 3–7 days; base breakouts 2.3%;
- winners held 7–9 days; losers 0.5 days; 45.8% stop out on day 1;
- trim 15% at +3–5R, then trail 85% on the daily close;
- risk 0.3% (0.15–0.25% when cold, 1–1.5% on rare A+); 4–8 positions; < 2.5% open risk;
- regime flip from his own stop-outs plus watchlist breadth, not macro;
- Dec-2025 chop: 74 trades, 12% win, −26.6% month. Over-trading is the chop killer.

**Qullamaggie** (905): win 24.6%, stop 2.40% (daily low), payoff 9.1×, multi-week hold on a 10-day SMA (≈ +1.49R).

## 7. Owner decisions and standing rules
- **Product scope:** a personal NSE swing + intraday edge engine. Long-only. ULTRA_HIGH = 2% risk / 12% heat / 8 positions (owner numbers). Cash is a valid position.
- **Studies are not vetoes.** Verdict words are PROMISING-IN-STATE / WEAK / UNPROVEN / INSUFFICIENT-N, never "REJECTED". Grade, don't block. Forward paper is the judge.
- **Testing standard:**
  - multi-dimensional and conditional (state × setup × stock character × sponsorship);
  - holistic frame;
  - tail-aware metrics;
  - matched random twins;
  - FDR;
  - walk-forward.
- **Macro/FII as a gate:** rejected. Use it as an axis only.
- **Screens:**
  - never remove or merge without OK (the 12→5 merge was reverted);
  - layman-readable;
  - every chart answers an edge question in 3 seconds;
  - blue = ACT only;
  - brutalist newsprint identity (Claude-style restyle rejected).
- **Modern traders over classics:** Luk, JLaw, TraderLion speakers.
- **Model routing:** bulk coding → OpenCode DeepSeek (scoped config) or Codex; Haiku for subagents; the main thread verifies.
- **OpenRouter:** $0 models only. Never read `.env` or tokens; owner does logins (Dhan).
- **Locked year:** spent. Forward paper from 28 Oct is the only clean test.

## 8. System state (what got built or fixed)
**Architecture:**
- router (EXPANDING/CHOPPY + phase) with an as-of history (742 sessions, 0 look-ahead);
- four teacher engines + dispatcher;
- lanes with frozen pre-09:15 decisions and a nightly paper ledger;
- survival sizing (2% × capital ratio, clamped 0.5–1.5×);
- Presence footprint list;
- build graph v2 (97+ nodes).

**Fixed 3–4 Nov:**
- nightly blocked by snapshot locks → atomic writes + per-file rollback;
- missing positions file zeroed all sizing → empty book;
- index_history data loss → merged, and 8 feeds made merge-safe;
- router history disagreement explained (warm-up + definition change, 0 look-ahead).

**Still open:**
- review of the atomic-writes sweep and the R0/R2 runs;
- nightly re-run for 4 Nov;
- UI items (COMMAND filter, old labels, H4 "Expired");
- 75 DONE nodes without evidence;
- results feed gap Dec-25 → Jun-26 (EP lanes starved);
- Dhan re-auth for intraday;
- nothing committed since checkpoint `7bf22498f`.

## 9. Next steps (in order)
1. Accept the R0 regime history to 2010 and the R2 alpha engine (panel + tail-aware sim + portfolio).
2. **Backfill:**
   - participant OI and FII/DII to ~2012;
   - FRED US10Y / INR / Brent;
   - IPO cohort from the NSE list.
3. **R3 chop studies:**
   - families A1–A9 across every chop episode (2011, 2015–16, 2018–19, 2022, 2025–26);
   - full state vector;
   - tight-stop + X-LUK exit variants;
   - self-feedback state;
   - portfolio at 1% and at ULTRA_HIGH;
   - walk-forward by episode;
   - FDR;
   - feature ablation.
4. **R4 edge book** → lane definitions → forward paper.
5. **Intraday entries** (the Luk-style tight-stop edge), once Dhan minute bars exist.

## 10. Caveats
- Web numbers are secondary and conflict with each other.
- Repo flow history is thin: FII/DII cash 3 days, participant OI 1 year, shareholding 4 quarters.
- The IPO 2016–26 test needs its cohort rebuilt, and uses unadjusted prices.
- Daily bars can't reproduce intraday-stop methods.
- Every PROMISING cell is a spent sample until forward paper confirms it.
