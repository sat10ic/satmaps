# SatMaps — independent end-to-end review (Fable, 2026-10-26)

Reviewer stance: senior quant swing trader who also designs trading UIs. Read-only. Everything cited is file:line, a JSON field, or a screenshot name under `design/screenshots/live_audit_2026-10-26_v2/`. Markers: **Certain** (checked in code or data) · **Likely:** · **Assumption: … — tell me if wrong.** · **Unverified:**. No number below is invented; every one was read from a file.

Paths: `WT` = `SatMaps/web/tools/`, `SRC` = `SatMaps/web/src/`, `DD` = `SatMaps/design/data/`, `PUB` = `SatMaps/web/public/data/`.

---

## Executive summary (10 lines)

1. **The one PROVEN edge is not proven as traded.** The registry says `lp_post_flush` = +0.24R, N 2,017, 2021–26 (`DD/feature_registry.json:47-58`). Neither cited study contains that number; the nearest cell is +0.185R, N 985, days-since-flush 0–2, hold5 (`DD/regime_cells_2026-10-26.md:9`), which includes flush day 0 that production sizes at 0. It was 1 of 5 passing cells out of 84 with no multiple-testing correction. The live ledger over the last year is −0.07R on N 3,637 and STRIKE buys are −0.077R on N 373 (`PUB/snipe_ledger_summary.json` byState). Certain.
2. **The plan price cannot be bought.** Entry = "today's close" computed after 18:00 (`WT/snipes.py:737`, `WT/refresh_all.py:20`). The fillable variant (reclaim of today's high) tests −0.098R (`DD/snipe_stack_2026-10-26_v2.md:74`). Certain.
3. **Three fail-opens in the risk chain:** ACT ignores every demotion, so results-tomorrow / supply-wall / distribution names still get ACT at full size in STRIKE (`WT/snipes.py:750`); open-heat 5% and max 6 positions are echoed, never enforced (`:597-598, :734`); the daily loss lock resets at the next open, so it can never demote the next session's plan (`WT/risk_limits.py:221-224, :271`). Certain.
4. **Two regime engines and four breadth numbers on the same day:** FLUSH (`setups.json regime`) vs BEAR / STAND ASIDE (`today_slice.json`, `monitor.json`); % above 50-day = 16.6 / 13.0 / 12.6 / 11.8 across COMMAND, MARKET, MAP, TODAY (screenshots `00_command`, `tab_market`, `tab_map`, `tab_today`). Certain.
5. **Position management exists but is not live:** copilot has a catastrophic stop, breach episodes, a flush exemption and results HOLD_WATCH (`WT/copilot.py:179-183, :729-749, :793-795`), but 0 positions are loaded, the Dhan token is EXPIRED (`PUB/freshness.json`), and the LP time-stop note is text-only (`copilot.py:985-990`). Nothing handles the APOLLO case (drop into results, then +13%).
6. **NSE fit is half-built:** circuit lock is inferred from price with no band feed and no lower-lock logic (`WT/snipes.py:266-274`); no corporate-action feed at all (price-gap inference only, `WT/adr.py:8-14`); F&O list is a static file from 2026-09-16; delivery-value footprint (DVz, LS from AVG_PRICE) is the genuinely Indian datapoint and is correctly EOD-only, but UNTESTED and unadjusted for F&O arbitrage (`WT/footprint.py:17`).
7. **Evidence honesty is good at card level, broken at row level:** "▶ Buy now: reclaim bar" renders on a FLUSH day with 0 shares (`SRC/components/visual/SnipeChips.tsx:11`, screenshot `00_command`), and every row carries "PROVEN · WEAK" for a strategy currently at −0.57R over 40 trades.
8. **Phase D harness is well designed** (BH FDR 10%, date-cluster bootstrap, walk-forward, sealed holdout, prereg hash; `tools/testlab/grid.py:36-46, 311-317, 359-368`) **but nothing has run**, the prereg hash is already stale (140 registered cells vs 144 in the dry run), and the "sealed" holdout window (Jun 27–Oct 26) is data the owner has already looked at.
9. **The clutter complaint is correct and diagnosable:** 10 tabs + 2 hidden routes, the stock drawer renders about 24 distinct chart primitives, SETUPS is a 5,322-pixel page of legacy v1 charts for a strategy that is −0.88R on 83 trades since 2026-09-15 (`PUB/setups.json score`), and the regime clock is drawn on four screens. COMMAND and LAB are the two screens worth keeping as they are.
10. **Do these before any new feature:** make the entry fillable and re-score the ledger on that fill; close the three fail-opens; demote `lp_post_flush` until it passes the harness; collapse to 5 tabs and a 3-layer drawer. The full ranked list is §6.

**Risks:** I read code and data, not a running app; screenshots are from 22:30 on 10-26 and some JSON (e.g. `setups.json`, mtime 21:45) may post-date them. Subagent extracts were spot-checked on ~12 claims (all held); the rest are Likely unless marked Certain.

---

## 1. Trading logic — is the chain coherent?

### 1.1 The chain as coded (Certain)

| Stage | Rule as coded | Where |
|---|---|---|
| Regime | IDX = median daily return of the liquid non-ETF universe (20-session median turnover ≥ ₹10 Cr, close ≥ ₹20, median range ≥ 0.4%); flush = 3-day IDX ≤ 10th percentile of prior 250; FLUSH day 0, STRIKE 1–2, RECOVERY 3–10, NORMAL after. Missing data → UNKNOWN (fail-closed). | `WT/regime.py:37-39, :111, :161-178, :144-150, :203-241` |
| Candidate | RS63 pct ≥ 70, RS5 pct ≤ 50, close > SMA50 > SMA50[−10], ≥ 260 sessions, no |ret| > 21.5% in 251 days, ASM ≥ 2 / GSM / T2T / BE / BZ / CIRCUIT_2PCT blocked, upper circuit lock blocked, stop width ≥ 0.5 ADR20. | `WT/snipes.py:603-626, :277-301, :671-691` |
| Rank | tiers (supply wall or gave-back, results in 0–1 sessions, DISTRIBUTION footprint, not RECLAIMED, theme rolling over) then −impulseER, −ER60, −RS63, −theme breadth. | `WT/snipes.py:391-396` |
| Trigger | None. Entry = today's close. RECLAIMED / WAIT_RECLAIM changes a chip and a rank tier only. | `WT/snipes.py:250-263, :737` |
| Stop | min(low, last 5 sessions incl. today); floor 0.5 ADR, no ceiling. | `WT/snipes.py:683-691` |
| Size | shares = min(capital×1%×mult ÷ risk, capital ÷ price, 10% of 20-day ₹ turnover ÷ price); mult STRIKE 1.0 / RECOVERY 0.5 / NORMAL 0.5 / FLUSH 0; brake ×0.5 on STRIKE when last 40 STRIKE trades average < 0. | `WT/snipes.py:76, :337-340, :732-736` |
| Exit | day-3 close < +0.5R → exit; else day-5 close; optional half at +1R then trail prior-day low (tested=False). Display only. | `WT/snipes.py:72, :738-742` |
| Loss limits | −2% day / −4% week / −8% month / −15% from peak; breach → `snipe_status='STALK'`; `apply_risk_lock` rewrites ACT → STALK in setups.json. | `WT/risk_limits.py:207-213`, `WT/refresh_all.py:150-182` |
| ACT gate | ACT only if state == STRIKE and registry status == PROVEN. | `WT/snipes.py:593-594, :750`, `WT/registry.py:65-67` |

### 1.2 Where it contradicts itself (Certain unless marked)

- **Rank and verdict are disconnected.** `status_for(state, act_ok)` reads nothing about the candidate (`snipes.py:750`). The rank tiers that say "results tomorrow", "supply wall under 1R", "DISTRIBUTION" demote the row to the bottom and leave ACT + full shares intact. On 10-26 SKYGOLD is rank 1 with RESULTS_AHEAD HIGH, DISTRIBUTION footprint, −10.35% on the day, WAIT_RECLAIM at ₹1,075 vs plan entry ₹938.5 (`setups.json snipes.candidates[0]`, screenshot `00_command`, `drawer_lp_top`). The screen shows two different entries for the same row.
- **Entry is un-fillable.** Plan entry is the close that generated the signal; the bhavcopy run starts after 18:00. The UI tells the owner to "enter at today's close" (`SRC/views/command/CommandScreen.tsx:43`). The ledger scores that same close (`WT/snipe_ledger.py:96-100`) and fills stops at the stop price even on gaps (`:136-138`), so the ledger R is optimistic on both legs. Likely: the real fillable version of this strategy is worse than the ledger shows; the research says −0.098R for the reclaim fill (`DD/snipe_stack_2026-10-26_v2.md:74-77`).
- **Two regimes.** `build_monitor.py:13,131` emits ATTACK/SELECTIVE/DEFENSIVE/STAND ASIDE and `build_setups.py:56-59,368` sizes the legacy desk from it (CAP 8/5/3) while snipes read FLUSH/STRIKE from `regime.py`. On 10-26 the owner sees FLUSH on COMMAND and BEAR / STAND ASIDE on TODAY, MAP and the legacy verdict line. The docs also disagree with each other (plan uses ATTACK… with mults 1/1/0.75/0.5, `BUILD_GRAPH_POLYMORPHIC_OVERHAUL:181,420`; spec uses FLUSH… with 0/1/0.5/0.5, `W3_SPEC:34,72`).
- **Room is a hard veto in the plan and a warning in code.** Plan: room ≥ 1.0R hard veto (`BUILD_GRAPH…:156`), 1.5R for VCP in DEFENSIVE (`:397`); spec: warning only (`W3_SPEC:64`); code: warning (`snipes.py:728`). Pick one.
- **Stop width** has a floor only in snipes (0.5 ADR) and a ceiling only in v1 (`focus_rank.py:197`, ≤ 1.5 ADR). SKYGOLD's plan stop is 1.32 ADR / 6.23% below entry (`drawer_lp_top`). At 1% risk that is ₹24k notional on ₹1.5L — fine — but DPABHUSHAN at 2,119 with stop 2,039 (3.8%) would be ₹39k. A 2% stop is ₹75k = 50% of the account (arithmetic from `snipes.py:732-736`; the plan's own note at `BUILD_GRAPH…:423` says the same).
- **Time stop vs max hold.** Spec max hold day 5 (`W3_SPEC:62`); plan says 8 sessions in DEFENSIVE (`BUILD_GRAPH…:410`); copilot flags max-hold at `days_held > 5`, i.e. day 6 (`copilot.py:987`), and counts from the fill day while the ledger counts from the signal close.

### 1.3 Fail-open register (the ones that lose money)

| Where | What | Severity |
|---|---|---|
| `snipes.py:750` | ACT ignores every demotion tier | **H** |
| `snipes.py:597-598, :734` | heat 5% / max 6 never enforced; per-name cap is the whole account | **H** |
| `risk_limits.py:221-224, :271` | daily lock resets at next open; `is_locked(for_session=next)` is always False → never demotes the plan; weekly lock lapses Friday night | **H** |
| `refresh_all.py:195-205` | copilot error or `apply_risk_lock` exception → stale `risk_state.json` or ACT stands | **H** |
| `refresh_all.py:251-252`, `snipes.py:162-169, :426` | surveillance and results feeds have existence checks, no freshness checks; a dead feed = no ASM block, no results penalty | M |
| `refresh_all.py:267-304` | `rs_quality`, `theme_tells`, `cluster_radar` run AFTER `build_setups`, so snipes rank on yesterday's theme state and `rsQuality` is always null nightly (`snipes.py:513-519`) | M |
| `snipes.py:266-274` | lower-circuit lock not detected; no "cannot exit" state anywhere in copilot/positions | M |
| `copilot.py:759-765, :1049-1053`, `guardrails.py:101-103` | ADD_BACK / RE_ENTER are buy-like, bypass the registry and lift the cooldown | M |

### 1.4 Untested assumptions presented as fact

- `W3_SPEC:13-14` "+0.242R [+.10, +.40], verified twice" — the CI is unclustered across ~14 flush episodes (`W3_SELECTION_DEBATE:252`); trades inside an episode are the same bet. Likely: the true interval straddles zero. The year-split in the same line (2025 +0.05, 2026 +0.03) already says the edge is a 2021–24 artefact.
- Regime multipliers 1 / 0.5 / 0.5 / 0 and the brake ×0.5 (`W3_SPEC:72,75`) — no study. The spec's own table says LP outside flush is −0.01R (`W3_SPEC:15`), yet it is traded at half size, not zero.
- Impulse-ER floor 0.28, velocity tiers 4% / 2.5%, stop caps 1.2–2.5 ADR, theme cut-offs 30% / +25 pts / z ≥ 2 — all "provisional", none derived (`W3_SELECTION_DEBATE:51, :117-122, :188`; `EDGE_ENGINE_DESIGN:186-189`).
- The owner's own docs carry invented round numbers that leaked into the plan: "70% of earnings gaps sell off from 9:15" (`satmaps_swing_trading_architecture_analytics_critique.md:320`), "+2.57R vs +0.53R" anticipation (`fact_check…:224`, adopted at `BUILD_GRAPH…:401`, then tested at −0.19R, `W3_SELECTION_DEBATE:244`). The YTD backtest doc is N = 1 stock, 8 trades, thresholds tuned on the tape it reports (`ytd_2026_backtest…:3-21, :67-81`); it must not be cited as evidence anywhere.

### 1.5 Too conservative or too loose for a ₹1.5L aggressive account?

- **Too loose:** ACT at full size with results tomorrow (§1.2). No notional cap: 1% risk with a 2% stop is 50% of capital in one name; cash runs out at 2 names (Certain, from `snipes.py:732-736`). For this account the binding constraint is cash, not risk, and the tool never says so — `binding` reports 'risk' or 'adtv', never 'cash across the book'.
- **Too conservative, wrongly:** FLUSH day = 0 shares even when a reclaim bar fires (`SIZE_MULT['FLUSH']=0`). The research cell that passed is days 0–2 inclusive (`regime_cells…md:9`). The brake halves size on a strategy that is −0.57R over 40 trades — a brake that halves instead of stopping is a half-measure; on this evidence it should go to zero and the tool should say "stand aside, strategy failing".
- **The time stop may be the leak, not the fix.** In the ledger, STRIKE trades held a flat 5 days average +0.04R (`byState.STRIKE.hold5All`, n 328) versus −0.077R with the day-3/+0.5R time stop. Same sample, so Likely: not Certain — but the owner's known leak is late exits, and the rule chosen to fix it is the one that scores worse. Test it (T32) before trusting it.
- **Dynamic management (APOLLO):** the only event-aware logic is HOLD_WATCH + a text block (`copilot.py:704, :793-795`). There is no "thesis = event, not level" path: a pre-results drop of 1.5 ADR on QUIET footprint with no distribution is scored exactly like a breakdown. The copilot already computes decline forensics (BETA_FLUSH / RETAIL_SHAKEOUT / DISTRIBUTION) — the piece missing is a rule that, for RESULTS_AHEAD ≤ 2 sessions, replaces "stop hit → EXIT" with a sized two-way plan (hold through at reduced size, or exit before and re-enter on the reaction). See §6 item 8. Assumption: the APOLLO example is the owner's own trade, not in any supplied doc — tell me if wrong (grep of all five Downloads docs found no APOLLO).

---

## 2. NSE edge logic

### 2.1 What is handled, and how well (Certain)

| Microstructure fact | Handling | Verdict |
|---|---|---|
| Circuit bands 5/10/20% | Price-only proxy: high==low, or close==high within 0.3 pts of a band (`snipes.py:266-274`, copied in `archetypes.py:241-249`, `in_play.py:467-482`); 2% band as a token from a legacy slice (`build_setups.py:232` knows only 2 and 5) | Weak. No band feed, so a 20%-band stock up 10% at the high reads as locked; lower locks invisible; nothing in exit logic knows a stock can be unsellable |
| T+1 | Nothing explicit; a day-1 exit is legal under T+1 | Fine for 2–3 day snipes |
| Delivery % / value | `lndv = ln(DELIV_QTY × AVG_PRICE)`, DVz vs own prior 60 sessions, classes ACCUMULATION / ABSORPTION / DISTRIBUTION / CHURN (`footprint.py:91-114, :160-176`) | The right raw material. It is the only "who is buying" signal in the tool. UNTESTED; no F&O-arbitrage discount (`footprint.py:17`); only usable after ~18:00, which the pipeline respects (`stamps.py:17-19`) |
| Close = last-30-min VWAP | Used on purpose: LS = (close − AVG_PRICE)/AVG_PRICE/ADR as late strength (`footprint.py:153`). But every DCR cut-off (reclaim ≥ 0.55, EP confirm ≥ 0.70) is biased low because a VWAP close rarely equals the high (`snipes.py:72`, `archetypes.py:79-80`) | Half right. `LAST_PRICE` is loaded (`bhav_store.py:15`) and never used as the tradable-print proxy |
| Results timing | `event_guard.py`: filings with After/During/Pre/Holiday timing, board-meeting intimations, RESULTS_AHEAD 0–3 sessions, JUST_REPORTED day 1–2, no lookahead (`:35-37, :53-63, :263-270, :321-329`) | Good. Gap: board-meeting rows have no time-of-day, so "results tomorrow" cannot say pre-open vs post-close |
| F&O vs cash | Static `fno_symbols.json`, 210 names, mtime 2026-09-16; used only for circuit-lock buyability and one OI catalyst (`snipes.py:53,172`, `in_play.py:259-277`) | Stale list; no ban-period, no lot logic, no delivery adjustment |
| ASM / GSM | Live NSE JSON fetched each run (`tools/fetch_surveillance.py:80-82`); ASM ≥ 2 and GSM block; ASM 1 info only; replays skip the check (`snipes.py:583`) | Fetch failure is non-fatal with no age check → silent stale list. ASM-1 on a non-F&O name is a regulator tell and should at least halve size |
| Operator-prone smallcaps | ₹10 Cr median turnover, ₹20 price, no SME series (`regime.py:37-39`, `bhav_store` EQ/BE); no pledge, free-float or promoter filters | Thin. The liquidity screen alone lets pump names through |
| Holiday calendar | 15 dates for 2026 only (`WT/nse_holidays.json`); `stamps.is_trading_day` raises for a missing year (`stamps.py:8-12`) | Pipeline halts on 2027-01-01 until the file is updated. No Muhurat / special-session handling |
| Corporate actions | None. Gap inference in `adr.py:8-14`, `build_edge.py:145-148`, `build_monitor.py:3-4`; dividends never adjusted | A 2–3 day hold across an ex-date produces a fake stop-hit or a voided ledger trade |

### 2.2 Edge-bearing vs noise (my judgement)

- **Genuinely edge-bearing, in this order:** (1) event timing from `event_guard` — the thing that kills snipes in chop is holding into a print; (2) delivery-value footprint + LS — the Indian-specific "who" signal, but it must be tested before it ranks anything; (3) the regime decile rule — crude but honest and fail-closed; (4) first-supply room — the right idea for 2–3 day targets; the owner's trades die under overhead supply, and the tool computes it (`snipes.py:728`) then only warns.
- **Likely noise, as built:** rolling ER60 as the first numeric rank key (a smoothness measure that punishes flat bases — the owner's own critique at D1:60 is right); theme boost of +0.05 on impulse ER (untested); cluster "EMERGING" alerts (334 events, 101 DORMANT→EMERGING transitions in `PUB/alerts.json`; 112 EMERGING vs 111 EXIT_WATCH — a state machine that flips this often is not a tell); RS-acceleration (IC negative, t −2.7 to −3.3, `W3_SELECTION_DEBATE:236`) still shown as "momentum fresh or fading" in LAB; the FLOW "prime coil" zone (coil pooled ≈ 0, registry UNPROVEN).
- **Specifically Indian and done right:** the EP/dEP study found the close-fill "edge" on circuit-locked names is unfillable and the day-2 open on the same names is −0.12R, N 866 (`DD/ep_dep_study_2026-10-26.md:5-9`). That is the correct conclusion and the registry marks `ep`/`dep` UNPROVEN. Keep it that way; the owner's playbook (D4) with 9:30 ORB rules is intraday execution the tool cannot evaluate from bhavcopy.

### 2.3 Missing and it matters most for 2–3 day snipes in chop

1. **A fillable entry model.** Nothing in the tool, research or ledger uses an open-based or next-session fill. Without it every number on screen is a different trade from the one the owner can place.
2. **Lower-circuit / unsellable state** on held positions and a band feed (NSE publishes price-band files daily).
3. **Corporate-action calendar** (ex-dates) before any multi-day hold logic can be trusted.
4. **Pre-open gap handling:** results filed during market hours vs after close produce different day-1 bars; `event_guard` knows this for filings but the stop logic does not.
5. **Liquidity-scaled slippage:** the cost model is a flat 25 bps (`snipe_ledger.py:36`). On ₹10–20 Cr names with a ₹37–75k order that is optimistic. Likely.
6. **Theme co-movement with evidence:** the sugar/dairy/tea example is a sympathy play; `jlaw_edges` has a sympathy helper with 17 events in 5.3 years (`DD/jlaw_edges_report.md` via subagent; Unverified count). Too thin to rank on; fine to display.

---

## 3. Evidence discipline

### 3.1 Is "only PROVEN may ACT" honoured?

- **In the engine: yes, mechanically.** `registry.can_act` is PROVEN-only and fails closed on unknown ids (`WT/registry.py:49-67`); `snipes.py:593-594` is the only ACT emitter; `archetypes.py:4`, `in_play.py`, `edge_stats.py:124` all say "never ACT". Certain.
- **But the PROVEN label is a hand-typed string with no machine link to the evidence.** `feature_registry.json:47-58` carries `n: 2017, meanR: 0.24`, no CI, no holdout, `caveat: "2026 weak"` that nothing reads. The number traces to a script (`flush_lp_check.py`, named at `regime.py:13`) that is not in the repo (find returned nothing), and to `BUILD_GRAPH…:559` ("N 2,017 at +0.240R vs the script's 1,930 at +0.242R"). The two cited studies say: regime_cells LP pooled +0.045 [−0.008, 0.098] (`regime_cells…md:62`); snipe_stack period-A flush LP −0.051 [−0.521, 0.431] with "164 cells with N ≥ 100; with CI95 lower bound > 0: 0" (`snipe_stack…v2.md:25, :213`). By the harness's own bar (`EDGE_ENGINE_DESIGN:326`: positive from 2025-10 to present, CI lower > 0, both halves) this is **UNPROVEN**. Certain.
- **On screens:** card-level badges are present and good (RegimeClock, snipe card header, OtherSetups, ThemeTells, LAB registry — `SRC/components/evidence/EvidenceBadge.tsx`, `UntestedBadge.tsx`). Row-level verdict words are not badged: "Buy now: reclaim bar" (`SnipeChips.tsx:11`), drawer BUY WINDOW / STALK stamp (`EdgeDrawer.tsx:204-210`), "Take profits fast / Let it run" (`ThemeTells.tsx:59-60`), "Near buy point" (`ipoPlain.tsx:10`), "ACT NOW · TONIGHT'S DESK" on SETUPS (`SetupsScreen.tsx:124`, screenshot `tab_setups`) for a v1 desk that is −0.88R on 83 trades. The "weak lately" qualifier appears only while the brake is active (`EvidenceBadge.tsx:8,14`) — i.e. the badge gets honest only after 40 losing trades.
- **In alerts:** `alerts.json` 334 events carry no evidence field (0 of 334); `in_play.json` catalysts each carry UNTESTED (good); `theme_tells.json` labels followThroughRate "PROMISING (IC t 2.96 pooled)" — but period B IC is 0.0005 (`DD/factor_ic_2026-10-26_v2.md`), the research definition is a 3-session hold on the last 5 breakouts and production is a 5-session hold over 60 sessions (`theme_tells.py:63-67` vs `factor_ic…v2.json meta.theme_FT_def`), and the feature is not in the registry at all. PROMISING is unearned. Certain.

### 3.2 Is the Phase D design sound?

**Strengths (Certain):** N ≥ 100 floor, BH FDR 10%, date-cluster bootstrap, paired baseline, both-halves sign, 60/20 purged walk-forward, sealed 4-month holdout, CVaR floor, prereg SHA-256 over harness+ledger+axes with exclusive-create, and `promote.py` writes a proposal, never the registry (`tools/testlab/grid.py:36-46, :187-222, :266, :311-317, :359-368`; `prereg.py:70-113`; `promote.py:43-52`). This is better than most retail research stacks.

**Holes:**
1. **Prereg is already stale.** Registered hash of `study_jlaw.py` ≠ current file; 140 registered cells vs 144 in `dryrun.json`; `jlaw_edges.py` not in the hashed set; `preregister(force=True)` unlinks the freeze (`study_jlaw.py:466-468`). A dry run with outcomes was produced before registration was frozen. Certain.
2. **Holdout contamination.** The "sealed" window (last 4 months to 2026-10-26) sits inside period A that every prior study and the owner have already examined. Likely: it is a holdout in name only. A real holdout now has to be forward.
3. **Leakage in the research flush threshold:** full-span decile (−2.74%, `regime_cells…md:3`) vs production trailing-250 (`regime.py:174-178`). The W3 spec's re-derivation claims past-only; the regime_cells file does not.
4. **Survivorship / static maps:** theme membership from a single parquet snapshot, F&O from today's list, surveillance skipped in replays (`snipes.py:583`). Replay candidate sets are looser than live.
5. **Cost model:** flat 25 bps, no slippage tier, stop fills at the stop on gaps, entry at the signal close. All four push R up.
6. **Multiple testing across studies:** BH is applied inside each family; nothing links the ~1,500 looks across regime_cells (84), snipe_stack (164), ep_dep (1,148), factor_ic (~234). Five of 84 cells passing at 95% is about what chance gives.
7. **Clustered N:** `edge_stats` counts every candidate-day as a trade (ACT and STALK, all ranks). 3,637 "trades" from a strategy that proposes ~14 names on the same days are a few hundred independent bets. The brake's 40-trade window spans two sessions (`byState.STRIKE.last40.from/to` = 2026-10-12 to 10-13). Certain.

**Verdict:** the harness is the right tool; the first thing to put through it is the strategy already labelled PROVEN, with a fillable entry and a forward holdout.

---

## 4. Visuals and analytics — what earns its place

Test applied to every element: does it answer one of (a) is it unusual, (b) who is buying, (c) act / hold / exit, (d) is the edge working? Everything else is Layer 3 or cut. Chart names from `CHART_AUDIT_2026-10-26.md` where they exist.

**COMMAND (`00_command`, `00_command_dark`)** — the best screen; keep its skeleton.
- Earns: regime word + day + one sentence; phase tick strip (C01); 3-day index vs flush-line dumbbell (C02 — the regime in one glyph); snipe table rows with STATUS, ENTRY, STOP, PlanRuler (C07), ROOM, EventChip; "group losing steam" card (R-exit tell); OtherSetups rows with their ruler; In-play list as text.
- Noise / duplicate / decoration: the 17/100 tick gauge with a second "hollow bead" (C03) — the number and the sentence already say it; "Last 40 buys" sparkline — belongs to LAB; legacy verdict line "STAND ASIDE · 0/4 breadth checks" — second regime; STRENGTH tick bars per row (the number 97 suffices); EVIDENCE column repeated on every row (header already has it); ClusterRadar 10-session sparklines ×5 (C11 — unreadable at that size, and the 2/12 k-of-n already tells it); the scaffold captions "TICK GAUGE · MARKET MONITOR", "DUMBBELL QUEUE · REGIME ENGINE" (they name the chart type, not what to do); "size ×0 · risk 1%" in the header while rows say "Buy now".
- Fix, don't cut: the 20-DAY FOOTPRINT strip (C09) is the one "who is buying" datapoint and at 20 one-pixel bars it is illegible. Replace with a 3-block glyph (last 5 / 10 / 20 sessions, block colour = dominant class, height = DVz) and put the 60-session lollipop in the drawer.
- Dark mode: the tick gauge loses its scale and the dumbbell beads disappear (`00_command_dark`). Certain from the screenshot.

**Stock drawer, LP context (`drawer_lp_top/mid/bot`, `drawer_layer2_forensics`)**
- Earns: STALK stamp + one-line why; the single plan line (entry · stop · room · time-stop · shares); three gate cards (compress to pills); hero candlestick with entry/stop/+1R/AVWAP rails (D01) — the one chart; the 6 "stock character" rows in plain words (Layer 2, good); footprint lollipop (D03) — in Layer 2, not under the hero; RS line.
- Noise: "AI ANALYSIS Pending for 2026-10-26" bar (advisor 12/12 batches failed, `PUB/advisor.json`) — hide until it works; READINGS (theme tailwind / trend quality / coil with CONFIDENCE / READY labels) — v1, UNPROVEN, and "Coil … READY" contradicts the STALK stamp; the 7 KPI tiles with sparklines (PRICE, RS PERCENTILE, TREND INTENSITY, ADR vs ADRMAX, RVOL, REACTOR, DCR10) — seven numbers, five of them already elsewhere, sparklines decorative; the triangle "late strength" row and the CONSTRUCTIVE 13/20 block strip under the volume pane (D04) — duplicate of candle colour; the "WHERE IS THE EDGE?…" 150-character chart title.
- Layer 2 forensics (8 tiles): keep collapsed; the "fresh or spent" line (D06) and "big players" lollipop earn Layer 3; the rebased-return line vs theme is fine; the rest I could not see in the capture.
- Contradiction on screen: Gate "DIPPED · PASS" and character row "Selling dried up on this pullback ✗ no (down days traded 209% of normal volume)" (`drawer_lp_mid`) — the pullback is on heavy selling and the drawer calls it a pass. Certain.

**Stock drawer, archetype context (`drawer_arch_top/mid`)**
- Earns and is the best new piece in the tool: "TWO WAYS IN, SAME R SCALE" dual ruler with "WHICH IS BETTER: reclaim +2.1R vs breakout +0.3R"; the four gate cards; "What would kill it" / "If it works" lines — this is the seed of the dynamic plan the owner asked for.
- Noise: same READINGS and 7 KPI tiles; "RS PERCENTILE 75 needs 80" contradicts the LP rule of ≥ 70 (two leader thresholds: `edge.rules.leaderRs` 80 vs snipes 70).

**RADAR (`tab_radar`)**
- Earns: ThemeTells rows with the 4 exit-sign dots and the one-line "Take profits fast: breadth down 82 pts vs market 30" (act/hold/exit for a theme — good); Seismograph dot-heat (R01) for the top ~8 groups (is it unusual).
- Noise: Lifecycle board (R02) — the seismograph already encodes rank/time; the six-way lens tabs (Sub-industry / Theme / Data-found / Industry / Micro / Illiquid) — one lens on screen, the rest in LAB; the "PROVISIONAL – untested; thresholds in cluster_radar.py constants block" caption (developer text on a trading screen).

**TODAY (`tab_today`)** — merge into RADAR + MARKET; nothing here is unique.
- Duplicates: regime clock (full, same as COMMAND) in the rail; 6-KPI strip identical to MAP; "EMERGING · 7 THEMES" cards with mini gauges and "100 places" climbs (rank-change noise); Top 6 themes table — a third theme ranking after RADAR and COMMAND; legacy v1 leaders (UNPROVEN) folded at the bottom.

**MARKET (`tab_market`)**
- Earns: the hero sentence ("Sharp sell-off today. Don't buy into it.") + gauge + barcode lollipop (M02) + the one Nifty 500 vs Smallcap hairline with buying/selling-day triangles (M03). This is the right shape for a Layer-1 screen.
- Noise: the compact regime clock again; six breadth ECharts + KPI tiles under "Breadth details (LAB)" — correctly folded.

**MAP (`tab_map`)**
- Earns: treemap (P01) — the only "where is the money today" picture; "What changed this week" NEW/LOST lists; sector 1D/1M/3M dumbbell.
- Noise: the 6-KPI strip (copy of TODAY's, with a different breadth number — 12.6 vs 11.8); "Which industries are rising" dumbbell (P03) — TODAY's "climbing the ranks" again; 8 window buttons + 3 group levels + 6 colour modes + 4 filters = 21 controls on one screen.

**IPO (`tab_ipo`)**
- Earns: jitter strip (I01) and the "1 near a buy point · UNPROVEN" line; the "within 5% of the buy point" table with "to go" % and volume arrows.
- Noise: the left card list and the right table are the same eight names twice; "Above first-day high 33 in 100" vs headline "55 in 100 trade above IPO price" vs "67 of 123" — three framings of one fact; SEBI unlock chips flagged UNVERIFIED in `archetypes.json` (36 rows) — keep the flag.

**EP (`tab_ep`)**
- Earns: dot waffle (E01: 6 hold / 30 pulled back / 48 gave back — "is it unusual/working": no); gap vs no-gap dumbbell with "Jumps have not paid much lately" — honest; the "Worth watching" list with risk %.
- Noise: the per-row hold bar + close bar pair (E03/E06) for 84 rows; "Did the next day confirm? 1 of 7 did." is a good line buried as a link.

**FLOW (`tab_flow`)** — cut the tab. Coil is UNPROVEN (registry), header count 21 disagrees with 47 green dots (`FlowScreen.tsx:74,99,124`), dots do nothing (`App.tsx:73` passes a handler to a screen that renders no drawer). The scatter can live in LAB.

**SETUPS (`tab_setups`)** — 5,322 px; 19 setup types; `setupTypeEdge` shows 4–16% 1R win rates and median R −1.0; score since 09-15: n 83, avgR −0.88 (`PUB/setups.json`). It says "ACT NOW · TONIGHT'S DESK" and "21 PASS 4/4 HARD GATES". Move the whole page to LAB → "Legacy v1" and keep only two charts anywhere: "After the trigger · last 15 sessions" R-paths and the setup-type scorecard — both answer "is the edge working" (answer: no).

**LAB (`tab_lab`)** — the most honest screen. Ledger dumbbells by regime (L01) with N, CI and "worse lately" arrows; brake hairline (L02); plumb scatter of the 8 leaders; the 37-row registry with STATUS and WHAT WE KNOW. Keep all four. Only fix: the registry row for `lp_post_flush` says "N 2,017 … 2026 has been weak" while the dumbbell two panels up says −0.57R — the two should be one sentence.

**Previous reviewers, where I disagree.** `LIVE_AUDIT_BACKLOG`: P0-2 "er60-first sort is a defect" — it is what `W3_SPEC:56` orders; the defect is that rank does not reach the verdict. Its SKYGOLD fix (sort RECLAIMED first, then impulseER) is untested rank churn; the fix is a veto, not a sort. Its item C (wire `jlaw_edges`/`rs_quality` into ranking) breaks the plan's own rule (`EDGE_ENGINE_DESIGN:524`: UNPROVEN stays off COMMAND). Its followThroughRate claim ("the only significant positive IC") omits period B ≈ 0 and the definition mismatch. "~55% realized" and "~60% of visual noise cut" are unmeasured. And the working-copy rewrite dropped P1-1/P1-2/P1-3 (ADR denominator, ledger missing-low stop, regime fail-open) without marking them fixed — `git diff` shows 194 insertions / 145 deletions vs HEAD; those bugs are now untracked. `CHART_AUDIT`: 36 replace / 15 restyle / 14 keep is a form audit against the lieflat catalogue; restyling the lifecycle board or the FLOW scatter into a cleaner form does not make them earn their place.

---

## 5. Declutter without losing depth

### 5.1 Three layers

- **Layer 1 — verdict words (always visible, no scrolling).** Regime word + day + one sentence. Per stock: STATUS word (BUY WINDOW / STALK / BLOCKED / HOLD / EXIT), trigger chip (one), entry · stop · shares, one risk flag (results / supply / circuit), room in R. Per theme: state word + one sentence. Evidence badge once per panel, in the header. Nothing in Layer 1 is UNTESTED unless its header says so.
- **Layer 2 — evidence on demand (one click or hover, inside the drawer).** The hero chart with rails; the dual ruler; gate pills with their numbers; the 20/60-session footprint lollipop; the six plain-word character rows; event timeline; the ledger line for this setup.
- **Layer 3 — forensics (collapsed by default, LAB or drawer fold).** The 8 tiles, readings, KPI tiles, rebased lines, peer scatter, v1 panels, seismograph history, research tables, registry.

### 5.2 Per-screen keep / merge / move / cut

| Screen | Keep | Merge | Move | Cut |
|---|---|---|---|---|
| COMMAND | regime line, phase ticks, 3-day dumbbell, snipe rows (6 cols), OtherSetups rows, exit-watch card, in-play list | OtherSetups into the snipe table as a second section "Other archetypes · UNTESTED" | "last 40 buys" sparkline → LAB; cluster sparklines → RADAR | tick gauge, legacy verdict line, per-row STRENGTH bars, per-row EVIDENCE badges, chart-type captions |
| Drawer | stamp + why, plan line, gate pills, dual ruler, hero chart, character rows, footprint lollipop (L2), RS line | 7 KPI tiles → one text line under the stamp | 8 tiles, readings → Layer 3 | AI ANALYSIS bar (until it works), constructive strip, triangle row, 150-char chart title |
| MARKET | hero sentence, gauge, barcode, Nifty/Smallcap hairline, "why this call" | MAP's treemap + NEW/LOST lists become MARKET's second fold | breadth ECharts → LAB (already) | compact regime clock duplicate |
| RADAR (→ THEMES) | ThemeTells rows + exit dots, seismograph top 8 | TODAY's top-themes table and emerging strip fold in here as one ranking | lens tabs → one select; lifecycle board → LAB | "PROVISIONAL – thresholds in cluster_radar.py" caption |
| TODAY | — | into THEMES and MARKET | legacy leaders → LAB | the screen |
| MAP | treemap, NEW/LOST, sector dumbbell | into MARKET | industries-rising dumbbell → LAB | 6-KPI strip, 15 of 21 controls |
| IPO + EP (→ PLAYS) | jitter strip, buy-point table, EP waffle, gap dumbbell, worth-watching | one PLAYS screen with an archetype filter (LP · U&R · dEP · IPO · in-play), one row format, one drawer | research folds → LAB | duplicate left card list on IPO, per-row hold/close bar pair on EP |
| FLOW | scatter | — | → LAB | the tab |
| SETUPS | R-paths chart, setup-type scorecard | — | → LAB "Legacy v1" | the tab, the 5 focus cards, 12 watch cards, 4 leader scatters, heatmap, 3 ECharts |
| LAB | all four panels + registry + doors | — | receives: brake history, FLOW scatter, SETUPS diagnostics, lifecycle board, research tables | — |

### 5.3 Navigation

`COMMAND · MARKET · THEMES · PLAYS · LAB` + global stock drawer. Five tabs, no hidden hash routes (`#ipo-compare`, `#lieflat` → LAB doors). Default COMMAND. One regime source (`setups.json regime`) feeds every header; one breadth series.

### 5.4 Clutter budget (a rule, not a taste)

1. Per screen: ≤ 1 hero visual, ≤ 3 panels above the fold, no page taller than 2 viewports.
2. Per row: ≤ 1 glyph + 1 chip + 3 numbers. Everything else is hover.
3. Per drawer above the fold: ≤ 7 elements (stamp, why, plan line, pills, ruler, chart, character).
4. Every number on screen must answer one of the four questions (unusual / who / act-hold-exit / working); otherwise it is Layer 3. Audit by deleting a number and asking what decision changed.
5. A number appears once per screen. Two breadth figures on one page is a defect.
6. Evidence badge once per panel, in the header; verdict words inherit it.
7. Captions say what the reader does, never the chart's name ("TICK GAUGE · REGIME ENGINE" is banned).
8. Motion only on state change (brake on/off, regime flip, new reclaim bar), never ambient.
9. Newsprint + Electric Blue stays: blue = today / action / selected only; red and green reserved for up/down and EXIT/PASS; grey for everything untested.

### 5.5 ASCII wireframes

**COMMAND (evening, one viewport, 1600 wide)**

```
┌ SatMaps  COMMAND · MARKET · THEMES · PLAYS · LAB            26 Oct · EOD · built 19:41 ┐
├────────────────────────────────────────────────────────────────────────────────────────┤
│ FLUSH  day 0   Market fell 3.0% in 3 days. No new buys today; the window opens tomorrow│
│ |▌ · · │ · · · · · · · │ · ·      3-day idx ●──○ cut      breadth 17/100   brake ON ×0 │
│ FLUSH STRIKE   RECOVERY   NORMAL                       [PROVEN 2021-26 · −0.57R last 40]│
├──────────────────────────────────────────────────────┬─────────────────────────────────┤
│ STRONG LEADERS PULLED BACK · 8 · 0 buyable today     │ YOUR BOOK · 0 positions          │
│ #  STOCK        STATUS   ENTRY   STOP   RULER   ROOM │ (import Zerodha CSV / Dhan)      │
│ 1  DPABHUSHAN   STALK    2,119   2,039  ▪──◆─▶  4.7R │ heat 0% · cash ₹1.50L · day 0/3  │
│    ◷ wait > ₹2,248                                   ├─────────────────────────────────┤
│ 2  SAMBHV       STALK      158     151  ▪──◆─▶  2.0R │ EXIT WATCH · 1 group             │
│    ▶ reclaim bar · 0 sh (flush)                      │ ▼ Personal Care · 4% off high    │
│ 3  ONEPOINT     STALK     69.5    67.2  ▪──◆─▶  7.9R │                                  │
│ …  SKYGOLD      BLOCKED  results tomorrow            │ THEMES MOVING TOGETHER · 2       │
│                                                      │ ▲ Oil refiners  2/12 · ▲ Telecom │
│ OTHER ARCHETYPES · UNTESTED · watch only             ├─────────────────────────────────┤
│ LEMONTREE  U&R  110.1 / 106.4  ▪─◆──▶ 2.1R           │ IN PLAY · 5 names with news       │
│ INDHOTEL   dEP  buy > 763      ▪─◆──▶ open           │ SGMART funds buying   +0.4%      │
│ SANSERA    U&R  …                                    │ ATHERENERG results+order +14.1%  │
└──────────────────────────────────────────────────────┴─────────────────────────────────┘
 row click → drawer · every number on this screen is Layer 1 · nothing untested says "buy"
```

**Stock drawer (opened from a snipe row)**

```
┌ SKYGOLD  ₹938.5  −10.35%   Gems, Jewellery & Watches        ✕ results tomorrow ─ CLOSE ┐
├────────────────────────────────────────────────────────────────────────────────────────┤
│ ██ BLOCKED ██  Leader pullback, but results are tomorrow: no entry before the print.   │
│ RS63 97 ≥70 ✓ · RS5 16 ≤50 ✓ · above rising 50d ✓ · stop 1.32 ADR · supply: open sky   │
│ PLAN   entry 938.5 (close) · alt: tomorrow > 1,075 · stop 880 · 0 sh · time-stop 29 Oct │
│ TWO WAYS IN   reclaim  ▪───◆────────▶ +2.1R        breakout ▪──◆─▶ +0.3R  (reclaim wins)│
├────────────────────────────────────────────────────────────────────────────────────────┤
│ 90 sessions · entry / stop / +1R / AVWAP rails · E = results                           │
│   ┊                                                        ╱──── +1R 997               │
│   ┊        ▄▖▗▄▖     ▗▄▟▄▖▗▄▄▖▗▄▄▟▟▄▄▖▗▄▖▗▄▄▟▟▄▟▄▄▖▗▄▄▄▄▄▟▟▟▀▀▀▀ ── entry 939            │
│   ┊ ▗▄▖▗▄▄▀▘   ▀▀▀▀▀▘                                  ─ ─ ─ ─ ─ stop 880 · AVWAP 870  │
│   ┊▟▀▘             E                                                                   │
│   ▁▂▁▁▃▁▁▂▁▁▁▂▁▁█▂▁▁▁▂▁▁▁▂▁▁▁▂▁▁▂▂▃▃▂▄▃▂▃   volume, bar colour = footprint class         │
├────────────────────────────────────────────────────────────────────────────────────────┤
│ ▸ LAYER 2  character (6 rows: holds up on red days ✓ · selling dried up ✗ 209% …)       │
│ ▸ LAYER 2  who is buying (60-session delivery lollipop, late strength, RS line)         │
│ ▸ LAYER 3  forensics (8 tiles) · readings · v1 panel · AI read (when available)         │
└────────────────────────────────────────────────────────────────────────────────────────┘
 Layer 1 = first two bands. Layer 2 opens on click. Layer 3 never changes the stamp.
```

---

## 6. Top 10 changes, ranked by trading impact per effort

| # | What | Why (evidence) | Files | Done-test |
|---|---|---|---|---|
| 1 | **Demote `lp_post_flush` to UNPROVEN until it passes the harness; make `can_act` require n, CI lower > 0 and last-12-month ≥ 0 from machine fields, not a label.** | Registry +0.24R has no source in the repo; live −0.07R N 3,637, STRIKE −0.077R; last 40 −0.57R; 0 of 164 cells pass in the latest year (`feature_registry.json:47-58`, `snipe_ledger_summary.json`, `snipe_stack…v2.md:25`). The owner is being told to stalk a failing strategy with a PROVEN badge. | `WT/registry.py:65-67`, `DD/feature_registry.json`, `tools/testlab/promote.py` | With today's ledger, no screen shows PROVEN for LP; `snipes.py` emits STALK in STRIKE with the reason "withheld: UNPROVEN"; a unit test feeds a registry row with CI lower ≤ 0 and asserts `can_act` is False. |
| 2 | **Make the entry fillable: plan = next-session buy-stop above today's high (or next open), ledger scores that fill, UI copy changes.** | Plan close is computed after 18:00 (`snipes.py:737`, `refresh_all.py:20`); fillable reclaim tests −0.098R vs close −0.001R (`snipe_stack…v2.md:70-77`). Every R on screen is for a trade the owner cannot place. | `WT/snipes.py:737`, `WT/snipe_ledger.py:96-138`, `SRC/views/command/CommandScreen.tsx:43`, `SnipeChips.tsx:11-12` | `snipe_ledger_summary.json` carries a second series `fill=next_open` (or `buy_stop_high`); COMMAND shows "buy tomorrow above ₹X"; no string "enter at today's close" remains in `SRC`. |
| 3 | **Rank demotions become vetoes: results in 0–1 sessions, supply < 1R, DISTRIBUTION, circuit lock → STALK/BLOCKED with 0 shares, even in STRIKE.** | `status_for` ignores the candidate (`snipes.py:750`); SKYGOLD rank 1 with results tomorrow (`00_command`). Plan itself calls room a hard veto (`BUILD_GRAPH…:156`). | `WT/snipes.py:391-396, :750`, `WT/test_w3_snipes.py` | Fixture with RESULTS_AHEAD HIGH in STRIKE asserts status STALK, shares 0, reason "results tomorrow"; the SKYGOLD row shows BLOCKED. |
| 4 | **Fix the loss-lock clock and make locks bite: evaluate `is_locked` for the plan session at 09:15 inclusive, zero `plan.size.shares` on lock, render `riskLock` on COMMAND.** | Daily lock resets at next open so `is_locked(for_session=next)` is always False; weekly lapses Friday; lock changes the label only; UI never reads it (`risk_limits.py:221-224, :271`, `refresh_all.py:150-182`, grep of `SRC`). | `WT/risk_limits.py`, `WT/refresh_all.py:150-205`, `SRC/views/command/CommandScreen.tsx` | `test_w6_risk_guardrails.py` case: a −2.1% day on 10-26 → next-session plan has STALK everywhere, shares 0, and COMMAND header shows "LOCKED · resets …". |
| 5 | **One regime, one breadth number.** Delete ATTACK/STAND ASIDE from headers; `today_slice`/`monitor` read `setups.regime`; one `% above 50-day` series. | FLUSH vs BEAR/STAND ASIDE on the same day; 16.6 / 13.0 / 12.6 / 11.8 (`setups.json`, `today_slice.json`, `monitor.json`; `MapScreen.tsx:251` claims "same figure as Today"). | `WT/build_monitor.py:13,131`, `WT/build_setups.py:56-59`, `SRC/components/regime/RegimeClock.tsx`, `MarketHero.tsx`, `MapScreen.tsx` | Grep of all rendered screenshots finds exactly one regime word and one breadth value per session. |
| 6 | **Nav 10 → 5 (COMMAND · MARKET · THEMES · PLAYS · LAB); SETUPS, FLOW, TODAY to LAB; EP + IPO + OtherSetups into PLAYS with one row format.** | SETUPS is 5,322 px of a −0.88R desk labelled "ACT NOW"; FLOW's dots are dead and its counts disagree (21 vs 47); TODAY duplicates COMMAND/MAP (`tab_setups`, `tab_flow`, `tab_today`, `App.tsx:62-73`). | `SRC/App.tsx`, `SRC/components/nav/MastNav.tsx`, new `views/plays/` | Five tabs in `MastNav`; no screen exceeds 2 viewports at 1600×1000; `FlowView.tsx`, `SetupsView.tsx` deleted or moved under `views/lab/`. |
| 7 | **Snipe table 11 → 6 columns; evidence badge once in the header; footprint strip → 3-block glyph; drawer above-fold ≤ 7 elements (cut READINGS, merge 7 KPI tiles into one line, hide AI bar when pending).** | Per-row PROVEN · WEAK ×14; footprint strip illegible at 20 px; drawer ~24 primitives (`00_command`, `drawer_lp_*`, `EdgeDrawer.tsx:227-308`). | `SRC/views/command/CommandScreen.tsx`, `SRC/components/visual/FootprintStrip.tsx` (currently never rendered), `EdgeDrawer.tsx` | Element count script over the rendered DOM: COMMAND ≤ 3 panels + 1 hero, drawer ≤ 7 above `LAYER 2`; one `EvidenceBadge` per panel. |
| 8 | **Event-aware position rule (the APOLLO case):** for RESULTS_AHEAD ≤ 2 sessions, copilot emits a two-way plan — HOLD_THROUGH at reduced size when decline label ∈ {BETA_FLUSH, RETAIL_SHAKEOUT} and footprint ≠ DISTRIBUTION, else EXIT_BEFORE with RE_ENTER on a day-1 reaction above AVWAP. Tie `lp_note` and the time stop into `decide()`. | Results handling is HOLD_WATCH + text only; `lp_note` is cosmetic and one day late (`copilot.py:704, :793-795, :985-990`). The owner's stated need. | `WT/copilot.py:694-823, :985-990`, `WT/test_w6_copilot.py` | Fixture: position −1.6 ADR into results, QUIET footprint, BETA_FLUSH label → decision HOLD_THROUGH with size cut; same path with DISTRIBUTION → EXIT_BEFORE. LP position at day 3 < +0.5R → decision TIME_STOP, not a note. |
| 9 | **NSE data hygiene: NSE price-band file + lower-circuit "cannot exit" flag; corporate-action (ex-date) feed into `event_guard`; refresh `fno_symbols.json` nightly; age check on surveillance and results feeds.** | Band inferred from price (`snipes.py:266-274`); no CA feed (`adr.py:8-14` gap inference); F&O list mtime 2026-09-16; feeds existence-checked only (`snipes.py:162-169, :426`). | `WT/snipes.py:266-305, :426`, `WT/event_guard.py`, `WT/refresh_all.py:249-254`, `WT/copilot.py` | Fixture with a lower lock marks the position UNSELLABLE and the plan BLOCKED; a feed older than the session makes `hazardsChecked=false` and the header shows "surveillance stale"; `fno_symbols.json` mtime equals the session date after a run. |
| 10 | **Pipeline order: run `cluster_radar`, `rs_quality`, `theme_tells` before `build_setups`; and clustered N everywhere (`edge_stats`, brake window counted in sessions, not rows).** | Snipes rank on yesterday's theme state and null `rsQuality` (`refresh_all.py:267-304`, `snipes.py:513-519`); brake's 40 "trades" are two sessions (`byState.STRIKE.last40.from/to`); `edge_stats` N counts clustered candidate-days. | `WT/refresh_all.py`, `WT/edge_stats.py:95-99`, `WT/snipe_ledger.py:257-265` | Nightly run: every snipe candidate has non-null `rsQuality` and `themeStatus` dated the same session; `snipe_ledger_summary.brake` reports `sessions` and requires ≥ 10 distinct sessions; `edge_stats.json` shows `nDates` beside `n`. |

**What I deliberately did not rank:** adding archetype engines, the AI advisor, the lieflat restyle round 3, and any new rank key. None of them move P&L until items 1–4 are done; all of them add clutter.

---

## Appendix — method and limits

- Read: the seven design docs listed in the brief, the five owner docs in Downloads, the engine files in `WT/` and `tools/testlab/`, `DD/feature_registry.json` and the four research outputs, every top-level `PUB/*.json` header, the React tree under `SRC/`, and all 17 screenshots.
- Four Sonnet extraction passes were used for bulk reading; I spot-checked their load-bearing claims directly in `snipes.py`, `risk_limits.py`, `feature_registry.json`, `snipe_ledger_summary.json`, `regime_cells…md`, `snipe_stack…v2.md`, `refresh_all.py`, `CommandScreen.tsx`, `SnipeChips.tsx`, `EvidenceBadge.tsx`. All held.
- Not done: running the app, running tests, opening `.env`, network. Unverified throughout: the completeness of the 2026 holiday list, the upstream producer of the T2T/BE tokens in `today_slice.json`, and whether `flush_lp_check.py` exists outside the repo.
