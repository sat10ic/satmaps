# Intraday execution gate: the spec as SatMaps builds it (23 Nov 2026)

Source: `design/reviews/INTRADAY_EXECUTION_GATE_SPEC_SUPPLIED_2026-11-23.md` (owner-supplied, saved unchanged). This file says what is built, what is changed and why, and what waits. Code: `tools/intraday/gate_config.py`, `gate_adapter.py`, `shortlist_export.py`, `gate_engine.py`, `paper_ledger_intraday.py`, `replay.py`; tests `tools/intraday/test_gate.py`; how to run: `tools/intraday/GATE_README.md`.

**What this is.** A paper tool that watches a short evening list during market hours and says, bar by bar, whether a stock's morning looks like follow-through. It places no orders. Nothing in it is shown to work: every threshold is chosen, not tested, and the forward ledger is the only judge.

**Phase 1 (this commit)** is offline: code, tests and a replay that runs on the owner's machine over the 5-minute bars the collector has stored. The replay is a pre-check of the mechanics. It is never the registered read. **Phase 2** (owner's machine) adds a live Dhan adapter, freezes the registration md5 before live Day 1, and starts the forward ledger. **Phase 3** is the first registered read.

## 1. What changed from the supplied spec (decided by the main session)

a. **One VWAP, one session calendar.** VWAP (typical price times volume, reset each session), the 15-minute opening range, the session windows and the closing-auction rule all come from `tools/intraday/bars.py`. The replay adapter reads the collector's own storage (`design/data/intraday/5m/<SYMBOL>/<YYYY-MM>.csv`, `ts` = bar start in epoch seconds, then OHLCV). There is no second VWAP.

b. **Three arms, not two.**
- Arm A, GATED_LIVE: the triggered stock, filled at the open of the bar after the closed trigger bar (as the spec).
- Arm B, BLIND_OPEN_CONTROL: the same stock bought at that morning's 09:15 open (as the spec). It exists only on days the gate fired, so A minus B measures timing only.
- **Arm C, ALL_CANDIDATES_OPEN (added):** every admitted gate-lane candidate bought at the 09:15 open, every day. B minus C measures selection (did the gate pick better stocks than the list as a whole?), A minus C both together.

c. **Costs.** Primary: the itemised delivery model the owner supplied for edge hunt F3 (`design/EDGE_HUNT_F3_PREREG_2026-11-23.md`, item B2): STT 0.10% each side; levies about 0.02% on the buy and 0.005% on the sale; Rs 16 depository charge per sale; 0.15% slippage each side (moves the fill price); zero brokerage. Reported beside it: the spec's flat 0.50% round trip (0.25% a side). Tax column: 20.80% on a gain (F3 item B1: 20% plus 4% cess), per trade, no set-off; informational only.
   On a Rs 10,000 ticket the itemised model costs about Rs 68.50 a round trip, 0.685%: buy STT 10 + levies 2 + slippage 15; sale STT 10 + levies 0.50 + depository 16 + slippage 15. So the spec's flat 0.50% is lighter than the itemised cost at this ticket size, mostly because Rs 16 is 0.16% of Rs 10,000.

d. **Citation corrections** (checked against the files):
- Barrier curve (`design/BARRIER_CURVE_2026-11-18.md`, study #22): **an exit 0.5 usual daily moves under the entry stopped 76.8 of 100 later +50% winners first.** The spec says "within 10 sessions"; the 10-session column for that row is 86.0 of 100 signals touched, a different figure. The study is descriptive, on one used window, and "No rule is tested".
- **The ADR-stretch guard is not supported by the barrier study**, which is about exit prices. Stretch at entry was tested in edge hunt K (`design/EDGE_HUNT_K_2026-11-21.md`): "Reading: not shown here ... The sign flipped, so there is no rule here in either direction." The gate keeps `move_adr` and `gap_adr` as chosen thresholds with no study behind them.
- **"2.5x-3.0x ADR wide stop" is not a tested SatMaps rule.** The wider stop floor in `design/EDGE_HUNT_D2_2026-11-18.md` is "the larger of 1.0 move and 3.5%", a lead on a used window ("EXPLORATORY on a used window"). The barrier curve shows far exits stop fewer later winners (2.5 moves: 14.5 of 100; 3.0: 8.7), descriptively. In this build the 2.5 x ADR20 stop is only the read's measuring stick, as the spec's read rule says; it is not an exit rule for the owner's trades.
- **The promoter lane is a lead.** Edge hunt J (`design/EDGE_HUNT_J_2026-11-21.md`): promoter market purchases +2.10% net over 127 events, "worth a forward lane", "Nothing here is proven"; +0.97% without its five best events. Its range came from evenings redrawn one by one with 20-session outcomes, the kind `design/COMBO_FORWARD_LANE_READ_AMENDMENT_2026-11-22.md` shows gives a range that is too narrow; the studies report lists the +2.10% among positive readings "not yet been re-read" (`design/DAILY_DATA_STUDIES_REPORT_2026-11-22.md`, caution 9).
- **The reason reader is unproven** (`design/REASON_READER_2026-11-18.md`; studies report: "the splits are too few to print"). It tags filing subject lines; it does not identify promoter purchases. The spec's "Studies #20 and #31" for CATALYST_PROMOTER therefore rests on #31 alone.

e. **Every threshold is labelled "chosen, not tested", values unchanged:** bar_pos 0.60, rel_vol 1.80, Rs 1 crore cumulative turnover, rs_diff 1.0%, off_high 0.35 ADR, move 1.25 ADR, gap 0.80 ADR, circuit 0.995 (and 1.005 for MOMENTUM_15 sales), veto 0.35 / 0.50, abort 0.992 and 1.5x, VWAP limit band 0.25%. The label is in `gate_config.THRESHOLD_LABELS` and in every payload's config snapshot.

f. **Breadth veto on a fixed set of 100.** A live VWAP breadth over every liquid stock (968 rows in tonight's `poly_read.json`; the spec says about 875) may exceed the broker feed's instrument limit (Unverified). So: **live VWAP breadth = the share above session VWAP of the 100 most-traded liquid stocks by 20-session median turnover from the evening file, fixed in the shortlist for the day.** If fewer than half of the 100 have printed a bar with volume, breadth is unknown and the veto holds (added; chosen, not tested).

g. **Circuit prices and depth come from the live feed at 09:15.** They are not in the daily file. In replay, the circuit check uses a band only if the CSV carries `upper_circuit` / `lower_circuit` columns (the collector does not write them today); otherwise the check is skipped and the row is flagged `circuit_checked: false`. Depth is unknown in replay and flagged.

h. **Read rule, block bootstrap and the 200-trade ML lock: as the spec.** The registration md5 is frozen on the owner's machine before live Day 1 (Phase 2), not now. A Phase 1 historical replay on collected bars is a pre-check only, never the registered read: it uses one symbol list for every day (chosen later than most of those days), has no per-day seasoning, no live band or depth, and its previous close is the last continuous 5-minute bar rather than the exchange close.

## 2. Item ledger

Adopted = built as written. Changed = built differently, reason given. Deferred = not built now, reason given.

### Purpose and guardrails (spec section 1)

| # | Spec item | Status | Note |
|---|---|---|---|
| 1.1 | Evaluate only a 15-30 name evening shortlist | Adopted | Gate lanes capped at 30 (chosen): promoter names first, then leaders by 63-session strength. The breadth set of 100 is read for breadth only and never signals. |
| 1.2 | Four orthogonal signals | Adopted | "Orthogonal" is the spec's claim; not measured here (Unverified). |
| 1.3 | Live market-breadth veto | Changed | Item f above. |
| 1.4 | Day-1 abort only, then hand back to daily rules | Adopted | Hard-disabled from holding day 1 on. The daily rule it hands to is the owner's; see 6.6. |
| 1.5 | Paired forward ledger, net R after small-account costs | Changed | Arm C added (b); itemised costs primary (c). |
| 1.6 | Never run on all ~875 liquid stocks | Adopted | |
| 1.7 | Never emit intraday SELL past Day 1; barrier study cited | Adopted, citation corrected | (d). |
| 1.8 | "Study #34 confirmed that extra mechanical exits degraded R" | Adopted, wording corrected | Edge hunt M: "none helped"; two closes under the 20-day average -0.147R and -0.106R (studies report #34). |
| 1.9 | No ML weights until 200 trades and a passed read | Adopted | `paper_ledger_intraday.ml_unlocked`; weights fixed 1/1/1/1. |

### Layout and schedule (section 2)

| # | Spec item | Status | Note |
|---|---|---|---|
| 2.1 | `tools/intraday/config.py` | Changed | Named `gate_config.py` so it cannot be confused with the collector's or the studies' settings. |
| 2.2 | `broker_adapter.py`: protocol + broker + CSV | Changed | `gate_adapter.py`: the protocol, `Bar5m` and `CsvReplayAdapter`. The live broker adapter is deferred to Phase 2 (owner's machine, his login). |
| 2.3 | `shortlist_export.py` | Adopted | Sources in section 3 below. |
| 2.4 | `gate_engine.py` | Adopted | |
| 2.5 | `paper_ledger_intraday.py` (GATED_LIVE v BLIND_OPEN) | Changed | Three arms (b). |
| 2.6 | `web/public/data/intraday_shortlist.json` | Adopted | Written on the owner's machine each evening; none is committed from the cloud (seasoning is not known here, so it would admit nobody). |
| 2.7 | `web/public/data/intraday_gate_live.json` | Deferred | The payload and its atomic writer exist (`gate_engine.live_payload`, `write_live`); the live runner that calls them each bar is Phase 2. |
| 2.8 | `web/public/data/paper_ledger_intraday.json` | Deferred | Reserved for the live ledger (Phase 2). The replay writes its own ledger under `design/data/intraday/gate_replay/`. |
| 2.9 | Exporter at 08:45-09:05 | Changed | The inputs are evening payloads, so it runs after the nightly. The freeze is enforced in code: it refuses to write a shortlist at or after 09:15 IST on its trade date. |
| 2.10 | 09:15-09:30 warmup, no entries | Adopted | Bars ending 09:20, 09:25, 09:30 build ORH_15 / ORL_15 (`bars.opening_range(..., 15)`). |
| 2.11 | Evaluate closed bars ending 09:35 to 14:45 | Adopted | |
| 2.12 | 14:45-15:30 close-only; abort monitor continues | Adopted | For F&O names from 2026-08-03 the continuous session ends 15:15 (`bars.continuous`); later bars are the closing auction and are dropped. |
| 2.13 | 15:40 settlement to the NSE close | Changed | Day-1 metrics use the last continuous bar's close. Phase 2 can settle Day 1 to the daily file's close; replay cannot (that close is the last-30-minute VWAP before 2026-08-03 and an auction print for F&O names after). |

### Shortlist (section 3)

| # | Spec item | Status | Note |
|---|---|---|---|
| 3.1 | Freeze before 09:15 | Adopted | Code-enforced; `frozen_md5` of the candidates, breadth set and market context. |
| 3.2 | `market_context.breadth_5d_surge_flag` | Adopted | `cloud_market.json` `today.breadth_change_5_sessions_pts > 3`: the situation map's own cut for "breadth rising over 5 sessions" (`tools/research/situation_map.py`). Both measure the share of liquid stocks above their 50-day average. If unknown, the stricter 0.50 bar applies. |
| 3.3 | `nifty50_prev_close`, `equal_weight_liquid_prev_close` | Changed (null) | No index series in the daily file (studies report, caution 8). Replay reads the collector's NIFTY bars; if they are missing it uses the equal-weight return of the breadth set from each stock's own previous close. |
| 3.4 | Candidate fields | Changed in part | See section 3 below for each field's source or null. |
| 3.5 | Reject `seasoned_days <= 20` (Study #13) | Adopted, citation corrected | SatMaps calls a stock seasoned at 20+ evenings on the liquid list (`web/tools/liquid_age.py`); the spec's "> 20" is one evening stricter and is kept. The +21.3% / -0.7% figures are the group-strength audit's (`design/STUDY_METHOD_ADDENDUM_2026-11-16.md`), not study #13's. Unknown seasoning = not admitted. |
| 3.6 | Lanes: LEADER_SEASONED (#36), CATALYST_PROMOTER (#20, #31), MOMENTUM_15_REBALANCE (#25) | Adopted, citations qualified | Leader = 63-session strength rank 95+ tonight (`poly_read.json` `rs63`; the situation map's leader is "a stock entering the strongest 5 in 100 over 63 sessions", a lead: about 1.6 times the runners and more falls). Promoter: (d). MOMENTUM_15: the one rule "shown" on one history; its paper account B9 has not made its first monthly change. |
| 3.7 | 20-session time-of-day volume curve | Adopted | From the collector's 5-minute store, median cumulative volume by bar end over the last 20 sessions before the trade date. |
| 3.8 | Fallback: a standard U-shaped curve scaled by the 20-day median volume | Changed | No "standard" curve exists in the repo and none is drawn by hand. Fallback = the median share of the day's volume reached by each slot, pooled over the candidates that do have 20 sessions, times the stock's 20-session median turnover over its close (an estimate). With no collected bars at all the curve is null and `sig_relvol` fails. Each candidate carries `relvol_basis` so the read can split by it. |

### Data entry (section 4)

| # | Spec item | Status | Note |
|---|---|---|---|
| 4.1 | `Bar5m` | Adopted, extended | Adds `missing` and optional circuit bands. `vwap` may be null until volume prints. |
| 4.2 | `IntradayFeedAdapter` protocol | Adopted | `get_benchmark_return` and `get_universe_vwap_breadth` may return null (unknown). |
| 4.3 | Closed bars only; read at HH:MM:05; verify the bar end | Adopted | `gate_adapter.is_closed`; the engine treats a bar whose end is not the expected slot as missing; steps must arrive in time order. |
| 4.4 | Compute session VWAP from 09:15 if the feed lacks it | Changed | Always `bars.vwap_series`, in replay and live, so both use the same number (catalogue T4: this is an approximation of the exchange VWAP). |
| 4.5 | Missing bar: carry the last close, volume 0, cum and VWAP kept, `sig_relvol` fails | Adopted | A zero-volume bar is handled the same way. Before any print today, the carried price is the previous close and VWAP is null (structure fails). |

### Signals (section 5)

| # | Spec item | Status | Note |
|---|---|---|---|
| 5.1 | `sig_structure`: close > ORH_15, close > VWAP, bar_pos >= 0.60 | Adopted | Chosen, not tested. |
| 5.2 | `sig_relvol`: rel_vol >= 1.80, cumulative turnover >= Rs 1 crore | Adopted | Chosen, not tested. A missing bar fails. |
| 5.3 | `sig_rs_intraday`: rs_diff >= 1.0%, off_high <= 0.35 ADR | Adopted | Chosen, not tested. Unknown benchmark fails. |
| 5.4 | `sig_not_extended`: move <= 1.25 ADR, gap <= 0.80 ADR, close < 0.995 x upper band | Adopted; circuit part changed | Chosen, not tested. Circuit: (g). ADR20 = SatMaps' "normal day": mean(high / low - 1) over 20 sessions (`poly_read.json` `normal_day_pct`; the replay recomputes it from collected bars). |
| 5.5 | Rationale: stretch normalised "(Study #22)" | Citation corrected | (d): #22 is about exits; stretch at entry was "not shown here" (K). |
| 5.6 | Rationale: circuit rule mirrors Study #25's locked-day rule | Adopted | Edge hunt F: "no trade on a day pinned at its limit". |

### Veto and states (section 6)

| # | Spec item | Status | Note |
|---|---|---|---|
| 6.1 | `compute_market_veto` (0.35; 0.50 when the surge flag is on) | Adopted | Unknown breadth vetoes; unknown surge flag takes 0.50. |
| 6.2 | Rationale: "breakout failure rates spike" under 35%; surge flag = #36's worst regime | Qualified | No SatMaps intraday study measures the first. #36's cell is about 60-session results of leader signals, a lead ("deserves a look on the long store before anyone leans on it"), not intraday breakouts. |
| 6.3 | States and their order | Adopted | Score 4 first (ACTIONABLE / SUPPRESSED), then EXTENDED_SKIP, then WATCH_READY, else NO_ACTION. Display-only WARMUP (before 09:35) and CLOSE_ONLY (after 14:45) added. |
| 6.4 | ACTIONABLE at most once per symbol per day; SUPPRESSED_VETO logged once | Adopted | EXTENDED_SKIP is also logged once a day as an audit cohort (needed for the secondary metric; no alert). A veto that clears later the same day can still fire once. |
| 6.5 | Day-1 abort: close < min(entry bar low, VWAP x 0.992), volume >= 1.5 x today's median 5-minute volume, entered today | Adopted, defined | Entry bar = the fill bar; monitoring starts on the bar after it; the median is over today's printed bars up to and including the current one. One warning per position. |
| 6.6 | Day 2+: hand exits to "SatMaps' daily wide-stop rule (2.5x-3.0x ADR)" or the month-end rank buffer | Citation corrected | No such tested stop rule (d). The month-end buffer is edge hunt F's top-30 rule. The gate emits nothing for Day 2+. |

### MOMENTUM_15 rebalance (section 7)

| # | Spec item | Status | Note |
|---|---|---|---|
| 7.1 | Lane bypasses the four-signal gate | Adopted | Not in Arms A, B or C. |
| 7.2 | Skip 09:15-09:30 | Adopted | First check on the bar ending 09:35. |
| 7.3 | Circuit and depth check, buy and sell | Adopted with (g) | Locked buy: defer to the next session; locked sale: carry until unlocked. No band: skipped and flagged; depth only from the live feed. |
| 7.4 | VWAP limit within +/-0.25%, 09:30-10:30 | Adopted | A suggested band, not an order. |
| 7.5 | Rs 10,000 tickets | Adopted | A fifteenth of Rs 1,50,000. |
| 7.6 | (not in the spec) | Note | Paper account B9's registered entry is "at the next open" (`paper_portfolio_momentum.json` rule). The checklist is an aid for the owner's own orders and does not change B9. Rebalance day = the payload's `month_end_tonight_likely`, or `--rebalance yes`. |

### Ledger and read (section 8)

| # | Spec item | Status | Note |
|---|---|---|---|
| 8.1 | Arm A at the next bar's open | Adopted | If that bar did not print, the fill waits for the next bar that did. |
| 8.2 | Arm B at the 09:15 open | Adopted | If the 09:15 bar did not print, the first printed bar's open is used and `entry_at` says which. |
| 8.3 | (added) Arm C | Added | (b). Every gate-lane candidate with a 09:15 print. |
| 8.4 | Flat 0.50% round trip | Changed | Reported beside the itemised primary (c). |
| 8.5 | STCG 20% informational column | Changed | 20.80% (F3 B1, with cess), per trade, no set-off. |
| 8.6 | Append-only ledger | Adopted | Row ids written once; finished rows never altered (enforced on save); atomic writes with fsync. |
| 8.7 | Read trigger: 100 closed non-overlapping trades over 60+ distinct days | Adopted, defined | Non-overlapping: in entry order, a symbol's trade counts only when its previous counted trade's 20-session outcome ended before this entry date. |
| 8.8 | Primary: paired net R (A - B) on 20- and 60-session holds, 2.5 x ADR20 stop | Adopted, defined | Session 1 = entry day; stop hit on Day 1 by any low after the fill; later days fill at an open under the stop, else at the stop; else the close of the last session. The pass bar is applied to each hold and the gate passes only if both pass (the spec names both as primary). |
| 8.9 | Secondary: Day-1 close in the top 30% of the range, v SUPPRESSED_VETO and EXTENDED_SKIP | Adopted | (close - low) / (high - low) >= 0.70. |
| 8.10 | 20-trading-day block bootstrap, 90% range | Adopted | Moving blocks of 20 consecutive trade days (per-day means), starts uniform, 2,000 draws, seed 20261123: the same construction as the COMBO amendment. |
| 8.11 | Pass: A - B range above 0 and A's own net R above 0 | Adopted | "A's own net R" read as its mean per trade day. |
| 8.12 | Commit the md5 before Day 1 | Changed | Frozen on the owner's machine before live Day 1 (Phase 2), not now (h). |

### Live payload and phases (sections 9, 10)

| # | Spec item | Status | Note |
|---|---|---|---|
| 9.1 | `intraday_gate_live.json` fields | Adopted, extended | Adds `missing_bar`, `circuit_checked`, `relvol_basis`, `benchmark_basis`, `paper_only`, `rebalance`. |
| 9.2 | Atomic overwrite each bar | Adopted | `write_live`; called by the Phase 2 runner. |
| 10.1 | Phase 1: exporter, engine, CSV replay on 30-60 days of bars | Adopted in part | Code and tests here; the replay runs on the owner's machine, where the bars are. Whether the collected symbols cover the shortlist names is Unverified. |
| 10.2 | Phase 2: broker adapter, freeze, live shadow paper | Deferred | Owner's machine; he logs in himself; no token is handled or printed by this code. |
| 10.3 | Phase 3: first read | Deferred | After 100 counted trades over 60+ days. |

## 3. Shortlist fields: sourced or null

| Field | Source | Status |
|---|---|---|
| prev_close | `poly_read.json` `rows[].close` (session of the evening) | Sourced |
| adr20_pct | `poly_read.json` `state.normal_day_pct` / 100 | Sourced |
| median_20d_turnover_cr | `poly_read.json` `turnover_20d_median_cr` | Sourced |
| lane LEADER_SEASONED | `poly_read.json` `state.rs63 >= 95` | Sourced |
| lane CATALYST_PROMOTER, `promoter_filed` | `in_play.json` catalysts of type PROMOTER_BUY filed within 60 sessions (calendar: `cloud_market.json` history dates); insider-only purchases are not admitted | Sourced; this copy's filings end 2026-11-07 |
| lane MOMENTUM_15_REBALANCE, side | `paper_portfolio_momentum.json` `tonight.rows` with action buy or sell, on a rebalance evening | Sourced |
| breadth_set | top 100 of `poly_read.json` by `turnover_20d_median_cr` | Sourced |
| breadth_5d_surge_flag | `cloud_market.json` `today.breadth_change_5_sessions_pts > 3` | Sourced |
| slot_median_cum_vol | the collector's 5-minute store (owner's machine) | Sourced there; null in the cloud |
| seasoned_days | a liquid-age file written on the owner's machine (`web/tools/liquid_age.py`; command in GATE_README) | **Null without it; such names are not admitted** |
| isin | none | **Null** |
| upper_circuit_price, lower_circuit_price | none in the daily file; live feed at 09:15 | **Null** |
| nifty50_prev_close | none (no index series in the daily file) | **Null**; replay uses NIFTY bars |
| equal_weight_liquid_prev_close | none | **Null**; not needed (the fallback uses each stock's own previous close) |
| catalyst tag RESULTS_FILED | not sourced | Deferred: no rule in the spec uses it, and edge hunt J found buying every results filing lost to the average stock (-0.75% and -0.94% net) |

Run on this copy's payloads for 24 Nov (evening session 2026-11-20): 56 names fall in a lane (52 leaders, 4 promoter filings, no rebalance), 55 wait on seasoning and 1 promoter name is not on tonight's liquid list; so 0 are admitted until the owner's machine supplies the liquid-age file.

## 4. Things in the spec found wrong or unbuildable, beyond the list in section 1

1. **The flat 0.50% understates small-ticket cost.** On Rs 10,000 the itemised model is about 0.685% (section 1c); the Rs 16 depository charge alone is 0.16%.
2. **Study numbers point at the wrong source** in three places: #13 for the newly-liquid figures (they are the group-strength audit's), #20 for promoter purchases (it reads filing subjects and is unproven), #22 for stretch at entry (it is about exits).
3. **#36's "breadth rose for five sessions" cell is a 60-session lead on leader signals**, not evidence about intraday breakout failures.
4. **No "standard NSE U-shaped curve" exists to fall back to**; replaced by a curve pooled from collected bars (3.8).
5. **No index level in the daily file**, so `nifty50_prev_close` cannot be filled in the evening; ISIN is not in any payload.
6. **"seasoned_days > 20" differs by one from SatMaps' own definition (20+).** Kept as written; stated.
7. **The 15:30 close does not exist as a continuous price for F&O names since 2026-08-03**: the continuous session ends at 15:15 and the close is an auction print.
8. **MOMENTUM_15's VWAP-limit staging differs from B9's registered next-open entry.** The checklist cannot feed B9's paper account without changing its registration.
9. **Power.** With 100 trades over about 60 days, a 20-day block bootstrap has only a few blocks, so the range will be wide. As in the COMBO amendment, a "not shown" at the first read may mean "this ledger could not tell", not "no difference".
10. **Unbuildable here:** the live adapter, circuit bands, depth, and every number that needs collected bars. All are owner's-machine work (GATE_README).

## 5. Limits

The replay checks mechanics, not results. No threshold has been tested. The tool never places an order and never says buy or sell; its words are states on a screen and rows in a paper ledger.
