> **Status (2026-09-26): ACTIVE ANNEX (Lab).** Canonical plan: `SATMAPS_MASTER_SPEC_2026-09-26.md` (see its §9 index).

# SatMaps — "Quantum Coil" (Chartink, @wealytics) as a discovery lens + chart-structure labels (gate test secondary)

Author: Claude Opus 5.5 · Date: 2026-09-26 · Attribution-ID: `attr-satmaps-qcoil-gate-20260926-001`
**Audience: the coding agent.** Binding: `DESIGN_UPLIFT_V1_2026-09-23.md` Part 0 (R1–R13), `ML_DL_RL_JEV_BUILD_SPEC_2026-09-26.md` §0 (shadow-first, frozen split, simulator labels) and `SELF_LEARNING_GATES_AND_GROKBOT_V1_2026-09-24.md` §5–§8 (gate stack, versioning, anti-overfit).
**Source:** `https://chartink.com/screener/quantum-coil-pre-bo-by-atwealytics` ("Quantum Coil #Pre #BO + Young #BO — by @wealytics"), public scan conditions read on 2026-09-26.
**Why:** the scan returns **7 names** on a day SatMaps shows **249 READY**, and **all 7 already carry a SatMaps setup** in the 2026-09-22 payload. It is not a new setup; it is an aggressive **quality filter**. This file turns it into a measurable gate candidate and a set of ML features. **Nothing here filters anything until the evidence study (§5) passes and the owner approves.**

---

## 0. Author's intent (owner note, 2026-09-26) — this reframes the file

The scan's framing, relayed by the owner:
- it has **4 independent triggers**: **20D range coil**, **22D momentum burst**, **66D trend acceleration**, **52W high huggers**;
- "the scanner shortlists it; **chart reading identifies the setup**. Focus on the chart, not the gate."

So the **primary** use in SatMaps is **discovery + a structure label on the chart**, not a filter that removes names. This matches the owner's standing rule: *discovery sensitivity before refusal strictness*. The gate test (§5.1) stays, as a **secondary**, evidence-only question.

| Author's trigger | Branch (§1.2) | SatMaps structure label (card + chart) | What the chart should show (C7 annotation) |
|---|---|---|---|
| 20D range coil | B1 (+ B5 pre-breakout quiet day) | `Coil` | a bracket over the 20-day range with its % width, a volume dry-up tag (`vol 10d/30d 0.82`), and the pivot = the 20-day high |
| 22D momentum burst | B2 | `Momentum burst` | the 22-day move as an arrow with `+24% in 22 sessions`; the first pullback or flag after it marked `first rest` |
| 66D trend acceleration | B3 | `Trend acceleration` | the 66-day move `+43%` plus the 5-close tight box (`closes within 2.6%`); higher lows marked |
| 52W high hugger | B4 | `High hugger` | the 52-week high as a line, the distance `−2.1% from 52W high`, and the 5-close tight box |
| (young breakout) | B6 | `Young breakout · day 1` | the breakout bar marked; the `close in top 30%` and `≤ 8% past the old high` checks shown as ticks |

**Flow in the tool:**
1. **Scanner (lens)** — B1–B6 on SatMaps' own data mark a name as `QC shortlist` with its structure label(s). A name can carry more than one.
2. **Chart reading** — the drawer / expanded card opens on the chart with that structure drawn (the table above) plus SatMaps' existing annotations (C7) and base box.
3. **Setup identification** — SatMaps' detectors and Focus Zone statuses (VCP, tight, shakeout → tight, delayed EP, IPO base…) and the entry style decide **whether and where** there is a trade. The structure label says *what is developing*; the setup says *what to do*.
4. **Nothing is removed** from Setups because it fails the QC core. At most, the chip notes it.

**UI changes from this reframe:**
- a `QC lens` view filter showing only QC-shortlisted names, grouped by structure label (Coil · Momentum burst · Trend acceleration · High hugger · Young breakout), each group sorted by RS;
- a structure pill on rows and Focus cards;
- the structure drawn on the drawer chart.

**Evidence (added to §5):** report, per structure label × regime, the 16-year mean R of SatMaps setups that **also** carry that label vs those that don't. This answers "which developing structure pays in CHOP?" without deleting anything.

---

## 1. The scan, decoded exactly

A stock passes if it matches **any one** of 6 branches (Chartink "passes any 1"). Each branch is an AND of the listed conditions. `max20H(y)` means the 20-session max of highs **as of yesterday** (Chartink's "1 day ago Max(20, High)"). "Turnover" = `close × SMA(volume, 20)`. The scan's `Market Cap > 1` condition is trivial and dropped.

### 1.1 Shared quality core (appears in every branch; exceptions noted)
| ID | Condition | Exact form |
|---|---|---|
| C1 | liquid | `close × SMA(vol,20) > 1e8` (₹10 Cr/day) |
| C2 | long-term trend rising | `count(20, ema200_t > ema200_{t−1}) ≥ 20` (the 200 EMA rose on all of the last 20 sessions) |
| C3 | above the 200 | `close > SMA(close,200)` |
| C4 | momentum | `CCI(34) > 55` |
| C5 | weekly momentum | `weeklyRSI(14) > 50` |
| C6 | volatility contracting | `ATR(14)_t < ATR(14)_{t−20}` (in B1–B5; **not** in B6) |

### 1.2 Branches (in addition to the core)
| Branch | Name | Extra conditions |
|---|---|---|
| **B1** | coil near the high | `close > SMA50` · `(max20H − min20L)/min20L < 0.08` · `SMA(vol,10) < 0.95 × SMA(vol,30)` · `close > 0.92 × max252H(y)` · weekly `close > EMA(close,20)` · `close > min20L + 0.75 × (max20H − min20L)` |
| **B2** | momentum 20% | `close / close_{t−22} > 1.20` |
| **B3** | momentum 40% + tight | `close / close_{t−66} ≥ 1.40` · `max5C / min5C ≤ 1.03` (last 5 closes within 3%) |
| **B4** | tight at the high | `close > SMA50` · `close > 0.95 × max252H(y)` · `max5C / min5C ≤ 1.03` · `CCI(34) > 100` · `close > min20L + 0.75 × (max20H − min20L)` · `(max20H − min20L)/min20L < 0.10` |
| **B5** | pre-breakout quiet day | `close < max60H(y)` · `close > 0.97 × max60H(y)` · `(h − l) < 0.5 × (max20H(y) − min20L(y))` · `vol < 0.8 × SMA(vol,20)` · `close > EMA20 > EMA50 > EMA200` |
| **B6** | "young breakout" (first day) | `EMA10 > EMA20` · `min20L(y) > 0.70 × max20H(y)` · `min10L(y) > 0.88 × max10H(y)` · `close > max20H(y)` · `close_{t−1} ≤ max20H(t−2)` (yesterday had not broken out) · `close < 1.08 × max20H(y)` (≤ 8% past the old high) · `close > 0.7h + 0.3l` (top 30% of the day's range) · `vol > 1.5 × SMA(vol,20)(y)` · `close > SMA50` · no C6 |

**Independent confirmation:** B6's `close in the top 30% of the day's range` is the same rule as SatMaps' **E2 "buy a strong close"** entry (hero-map spec §4.1). Two sources arrived at the same filter.

### 1.3 Indicator definitions (implement once, in the panel builder; R5)
- **CCI(34):** `TP = (h + l + c)/3`; `SMA_TP = SMA(TP, 34)`; `MD = mean(|TP − SMA_TP|)` over the same 34 bars; `CCI = (TP − SMA_TP) / (0.015 × MD)`. `MD = 0` → null.
- **Weekly RSI(14):** Wilder RSI on **completed** weekly closes (a week = Mon–Fri NSE sessions; its close = the last session of that week). On a mid-week signal date, use the **last completed week**. Chartink's own backtest warns that it repaints because it spreads the unfinished week across daily bars; SatMaps must not repaint.
- **Weekly EMA(20):** on the same completed weekly closes.
- **ATR(14):** Wilder smoothing of the true range.
- **EMAs:** full-history EMAs (addendum C1), never the 40-bar client EMA.
- All point-in-time: the leakage tests of ML spec §4.2 apply.

---

## 2. What it becomes in SatMaps

| Piece | Name | Use |
|---|---|---|
| `qcStructure` | labels from B1–B6 (§0 table) | **primary:** discovery lens + chart structure label |
| `qcCore` | C1 ∧ C2 ∧ C3 ∧ C4 ∧ C5 | secondary: gate candidate G4b, evidence-only (§5.1); never removes names unless promoted |
| `qcAtrContract` | C6 | feature + part of the gate candidate variant `qcCore+C6` |
| `qcB1` … `qcB6` | the six branches (core included) | features; B6 also as a **detector candidate** `YOUNG_BO` (§5.3) |
| continuous features | `cci34`, `wRsi14`, `ema200RiseDays20` (0–20), `atrRatio20` (= ATR_t / ATR_{t−20}), `volDry10_30` (= SMA10 vol / SMA30 vol), `range20Pct`, `pos20` (position in the 20-day range, 0–1), `close5Spread` (= max5C/min5C − 1), `distHigh252`, `turnoverCr` | added to the ML feature store (ML spec §4.1, a new "Quality filter" group) |

**Liquidity note:** C1 (₹10 Cr) is stricter than SatMaps' ₹5 Cr line. The study reports results at both lines; the owner picks.

---

## 3. UI (shadow now)
- **Setups rows and Focus cards:** a small grey chip `QC core ✓` / `QC core ✗ (C2: 200 EMA rose 14/20 days)`, naming the first failed condition, plus `QC B6` etc. when a branch fires. Tagged `shadow` until §5 passes.
- **View filter** (Setups screen): `QC core only` toggle, **off by default**, labelled `untested filter` until promoted.
- **Words mode:** `passes the quality checklist (strong long-term trend, momentum, liquid)`, with the failed item in plain words.

---

## 4. Live comparison (sanity check on the current session)
After the 2026-09-25 session is built (ML spec §13.1), run the six branches on SatMaps' data for that session and compare with the Chartink result list for the **same date** (the owner exports it from Chartink as CSV into `design/data/qcoil_chartink_<date>.csv`; the agent does not scrape Chartink).

**Report:**
- overlap (in both · SatMaps only · Chartink only);
- for every mismatch, the condition that differs, with both values.

Expected differences: the weekly-RSI repaint, Chartink's near-real-time prices vs EOD bhavcopy, and corporate-action adjustments. **Target:** ≥ 80% overlap, with every mismatch explained.

Reference: the Chartink list read on 2026-09-26 (date not stated on the page): SBC, AETHER, SHRIPISTON, GCSL, RGL, AKUMS, IPCALAB. In the SatMaps 2026-09-22 payload:

| Symbol | SatMaps setups | planFamily | RS63 | ADTV ₹Cr | state |
|---|---|---|---|---|---|
| SBC | BASE_ON_BASE | BASE_ON_BASE | 84.1 | 38.8 | at |
| AETHER | MA_PULLBACK, MA_RECLAIM, BASE_ON_BASE | MA_RECLAIM | 95.8 | 33.6 | at |
| SHRIPISTON | MA_PULLBACK | MA_PULLBACK | 87.6 | 31.9 | chase |
| GCSL | HVC_RECLAIM, BASE_ON_BASE | HVC_RECLAIM | 94.2 | 37.4 | extended |
| RGL | BASE_ON_BASE | BASE_ON_BASE | 95.2 | 13.4 | at |
| AKUMS | BASE_ON_BASE | BASE_ON_BASE | 92.5 | 26.5 | extended |
| IPCALAB | MA_PULLBACK, BASE_ON_BASE | BASE_ON_BASE | 88.6 | 48.0 | at |

(The dates differ, so this table is indicative only.)

---

## 5. Evidence study (decides everything)

Runs on the simulator trades (`trades_16y.parquet`, ML spec §3), frozen split (discovery 2010–2019 / validation 2020 → cutoff), episode-deduplicated, costs included. Report: `design/REPORT_QCOIL_16Y_<date>.md`.

### 5.1 Gate test: does `qcCore` improve SatMaps' own setups?
For every family × regime (and for the Focus Zone cohorts), compare trades whose signal **passed** `qcCore` vs **failed**:
- n (and the **share of trades kept**);
- mean R [90% block-bootstrap CI];
- hit rate;
- stop-hit %;
- median MAE (R);
- trades per year.

Also run the variants `qcCore+C6` and `qcCore` at ₹5 Cr instead of ₹10 Cr.

**Keep rule (gate G4b):** in **validation CHOP**, pass-group mean R exceeds fail-group mean R with non-overlapping 90% CIs, **and** the pass group keeps ≥ 20% of trades (a filter that leaves nothing is not a tool). The same test must not be significantly negative in BULL.

### 5.2 Feature test
Add the §2 features to M2/M3 (ML spec §5–§6). Report their SHAP importance and the ablation (the model with vs without the QC feature group) on validation.

### 5.3 Detector test: `YOUNG_BO` (B6 as a family)
Generate B6 signals over 16 years. Simulate under P1–P7 × E1–E3. Compare with SatMaps' breakout families on the same sessions.

**Keep rule:** validation mean R > 0 with `ciLo > 0` in at least one regime, n_episodes ≥ 250. Otherwise it stays a feature only.

### 5.4 Overfit controls
- The configuration counter records the scan's ~40 thresholds as **pre-set by its author** (not tuned by SatMaps: `configsTried = 1` for the as-published version).
- Any SatMaps re-tuning of a threshold starts a new count and is reported as exploratory.
- No threshold is changed to fit validation.

---

## 6. Build steps
| Step | Deliverable | Done when |
|---|---|---|
| Q1 | indicators (§1.3) in the panel builder + the 16-year panel columns `cci34`, `wRsi14`, `wEma20`, `atr14`, `ema200RiseDays20`, `volDry10_30`, `range20Pct`, `pos20`, `close5Spread` | fixtures §7 pass; the leakage truncation test passes |
| Q2 | `qcCore`, C6 and B1–B6 flags per symbol-session + the ML feature additions | flags reproduce §7 fixtures |
| Q3 | live comparison §4 on the 2026-09-25 session | overlap report written |
| Q4 | structure labels + `QC lens` view + structure drawn on the drawer chart (§0) + shadow chips (§3) | chips show the first failed condition byte-equal to the engine |
| Q5 | evidence study §5, **led by the per-structure report (§0)**, then the gate test | report written with keep/archive verdicts stated plainly |
| Q6 | ⛔ owner gate: promote `qcCore` to gate G4b and/or `YOUNG_BO` to a family, or archive | quoted approval in `GATE_CHANGELOG.md` |

---

## 7. Fixtures
| # | Case | Expected |
|---|---|---|
| QF1 | CCI(34) on 3 real symbols vs a reference implementation (pandas-ta or TA-Lib) over 2025 | equal within 0.01 |
| QF2 | weekly RSI on a Wednesday signal date | uses the previous Friday's completed week; the value is unchanged when Thursday and Friday bars are appended (no repaint) |
| QF3 | synthetic B6: 20-day range 12% (low 88, high 100), 10-day range 8%, yesterday close 99.5, today h 104 l 100 c 103.5, volume 2× average, EMA10 > EMA20 | B6 = true (103.5 > 100; 103.5 < 108; 103.5 > 0.7×104 + 0.3×100 = 102.8) |
| QF4 | QF3 but c = 102.5 | B6 = false (102.5 < 102.8: not in the top 30% of the range) |
| QF5 | QF3 but c = 108.5 | B6 = false (≥ 1.08 × 100) |
| QF6 | C2 with the 200 EMA rising on 19 of the last 20 sessions | C2 = false |
| QF7 | B3: last 5 closes 100, 101.5, 102, 102.8, 103.1 | `max5C/min5C = 1.031` → false (> 1.03) |

---

---

## 8. Case study: RACLGEAR (@wealytics post, 2026-09-25) — four fixes it exposes

### 8.1 The chart (read from the owner's screenshot; levels approximate)
- **Feb 2026:** a high-volume thrust around an earnings marker, from ~₹1,100 to ~₹1,500 (an EP-style event).
- **Mar–Aug:** a ~6-month flat base at ~₹1,300–1,510 above a rising 50/200 EMA, with higher lows and a shakeout low in early August.
- **Late Aug:** the base breaks out. **11 Sep:** a second high-volume push, to a high of ~₹1,925.
- **2026-09-23:** px ₹1,689.60 (−8.78% over 5 sessions); a first pullback toward the rising 20 EMA.

The post says "pyramid an existing position": it is written for holders from the ~₹1,510–1,535 breakout. For a new entry it is a **first pullback after a breakout**.

### 8.2 What SatMaps did (16-year signals to 2026-09-21 + the 2026-09-23 payload)
| Date | SatMaps | Verdict |
|---|---|---|
| Aug 2026 (the base) | BASE_ON_BASE ×12, **FLAT_BASE_CHEAT 2026-08-27 and 08-31** (pivot ₹1,574.80), SQUEEZE 09-02 | found before the move |
| same period | RS63 **50–78** | the Focus Zone's RS ≥ 90 rule would have excluded it until 09-11 (after the breakout) |
| Aug → Sep | pivot redrawn almost daily: 1,510.1 → 1,535.0 → 1,574.8 → 1,597.0 → 1,617.9 → 1,647.8 → 1,669.9 → 1,856.0 → 1,927.7 | noise: the trigger chases price |
| 2026-09-11 | EP detected (the second push) | correct |
| 2026-09-23 | patternName `MA reclaim · 10/20 EMA flush` (correct), **but** plan pivot ₹1,927.70 / stop ₹1,523.10 (stop band `wide`), entryState `below` | the plan contradicts the pattern: it targets the new high instead of planning the pullback |
| liquidity | ADTV ₹7.59 Cr | passes SatMaps' ₹5 Cr line; **fails** QC core C1 (₹10 Cr) |

### 8.3 Fix R1 — RS for long-base names (discovery must not wait for the breakout)
**Problem:** a stock resting in a 60+ session base has a low 63-day RS right before it breaks out (RACLGEAR: 50–78).

**Rule:** when the stock is in a base of ≥ 60 sessions (`baseLenSessions ≥ 60`), the RS requirement in the Focus Zone cohorts and the RS-leader tag is met by **any** of:
- **RS-line new high:** `rsLine = close / benchmarkClose`, where the benchmark is the NIFTY MIDSMALLCAP 400 closes from ML spec §4.3 (null → this test is skipped, not failed). Holds when `rsLine_t ≥ max(rsLine, 252 sessions)` while `close_t < max252H` (the RS line leads price);
- `rs126_pctile ≥ 80`;
- `rs252_pctile ≥ 85`.

Emit `rsLineHigh`, `rs126Pctile`, `rs252Pctile` (point-in-time) into the payload and the feature store.

**Evidence:** in the 16-year study, measure how many **sessions earlier** long-base breakouts are first admitted under R1 vs the RS63 ≥ 90 rule, and whether their mean R holds (discovery vs validation). Keep R1 only if it admits earlier **without** a lower validation mean R (CIs overlapping at worst).

### 8.4 Fix R2 — freeze the base pivot
**Problem:** BASE_ON_BASE re-defines its base every session, so the trigger ratchets up with price.

**Rule:** once a base is published (`baseStart`, `baseHi`, `baseLo`), `baseHi` stays fixed until one of:
- (a) a close above `baseHi` (breakout → the base is `broken`, the plan moves to post-breakout logic);
- (b) a close below `baseLo` (a failed base);
- (c) 150 sessions pass.

A new base can begin only after (a) or (b). Store `baseId` and `baseFrozenSince`. The card shows `pivot fixed since <date>`.

**Fixture QR2:** synthetic base high 1,510.10 set on day 0; days 1–10 print highs ≤ 1,505 → the pivot stays 1,510.10 every day. A close at 1,512 on day 11 → the base is broken; the pivot does not move to 1,535.

### 8.5 Fix R3 — new detector `POST_BREAKOUT_PULLBACK` (PBP)
**Problem:** the most common "pyramid / add" moment in a trend has no family. RACLGEAR's plan today points at the high.

**Rule** (point-in-time; uses full-history `ema10S/ema20S`), session t:
```
B  breakout:   a base (frozen per R2) broke out on session b, with 3 ≤ t − b ≤ 15
H  high:       peakHigh = max(high, b … t−1)
D  depth:      pullback = (peakHigh − low_t) / peakHigh, with 0.05 ≤ pullback ≤ 0.15
S  support:    low_t ≥ baseHi × 0.98 (holds the old base high, 2% tolerance)
               AND close_t ≥ ema20S_t, AND ema20S rising over 5 sessions
R  reclaim:    close_t > high_{t−1}   (the reclaim bar; the setup is "armed" on the prior session when D and S hold)
Plan:
  pivot = high_{t−1} on the armed session (buy-stop), or today's close under E2
  stop  = max(min(low, pullback window), baseHi − 0.25 × ADR20 in ₹)
  planFamily = POST_BREAKOUT_PULLBACK · houseFamily = BO_5STAR
  patternName = "first pullback after base breakout · day {t − b}"
  K2 status = "Pullback — armed" / "Pullback — reclaimed"
```
When PBP fires, it **owns the plan** over MA_PULLBACK / MA_RECLAIM / BASE_ON_BASE on that name. That removes the RACLGEAR contradiction (the pattern said "MA reclaim" while the plan pointed at the high).

**Fixtures:**

| # | Case | Expected |
|---|---|---|
| QR3a | baseHi 1,510, breakout close 1,512 on b; peak high 1,925 on b+12; day b+14 low 1,640, close 1,690 above a rising ema20S of 1,650 | pullback = (1,925 − 1,640)/1,925 = **14.8%** → D holds; S holds (1,640 ≥ 1,479.8); armed. Pivot = high_{b+14}; stop = max(pullback low 1,640, 1,510 − 0.25 × ADR₹) = **1,640** |
| QR3b | same, but low 1,600 | pullback 16.9% → D fails → not armed |
| QR3c | same, but t − b = 18 | B fails → not armed |

`Assumption:` the thresholds (3–15 sessions, 5–15% depth, 2% tolerance) are Claude's translation. The simulator study decides: run PBP under P1–P7 × E1–E3 and report it per regime like every family.

### 8.6 Fix R4 — the long-base delayed EP (catalyst → long base → breakout)
**Problem:** `EP_DELAYED` looks 3–60 sessions after the filing (widened in Part K). RACLGEAR's Feb catalyst → Aug breakout is ~120 sessions.

**Rule:** a variant `EP_LONG_BASE`:
- a verified EP (earnings feed: quality Good+, or the SatMaps EP signature with an earnings filing) on session e, with 60 ≤ t − e ≤ 150;
- a frozen base (R2) since e whose low has stayed **above the EP day's low**;
- base depth ≤ 30%.

It triggers on the base breakout (the base high), with the stop = the base's last tight area low (K1.2-style) or the base low, whichever is **higher**. `houseFamily = EP_FAM`. Focus Zone cohort: Delayed EP (the status says `long base`).

**Fixture QR4:** EP session e (low 1,080); base from e+20 to e+120 with low 1,290 and high 1,510.10; close 1,512 on e+125 → EP_LONG_BASE fires; pivot 1,510.10.

### 8.7 Where these go
| Item | Also update |
|---|---|
| R1 | ML spec §4.1 features (`rsLineHigh`, `rs126Pctile`, `rs252Pctile`) and the Part K cohort rules |
| R2 | the builder's base store; every family reading `baseHi` |
| R3, R4 | `config/families.json` (§1 of the ML spec), `trade_sim_policies_v1.json` signal generation, K2 statuses |
| all | the QC `High hugger` / `Coil` structure labels (§0) show on the same chart as the PBP / long-base annotations |

### 8.8 Build steps (append to §6)
| Step | Deliverable | Done when |
|---|---|---|
| Q7 | R2 pivot freeze + QR2 | fixture passes; RACLGEAR replay (Aug–Sep 2026) shows one frozen base and a single pivot of ₹1,510.10 until the breakout |
| Q8 | R1 RS rules + benchmark closes | RACLGEAR is admitted in Aug 2026 if R1 holds that month (log which sub-rule, with its value) |
| Q9 | R3 PBP + QR3a–c; R4 EP_LONG_BASE + QR4 | fixtures pass; on the 2026-09-23 session RACLGEAR's plan reads PBP (armed / not armed, with the reason), not "needs +14% to ₹1,927.70" |
| Q10 | 16-year runs for R1, R3, R4 in the evidence study (§5) | report sections written with keep/archive verdicts |

## Risks
- **The scan's author may have tuned it on recent winners.** About 40 thresholds across 6 OR-branches is easy to fit by eye. Only the frozen validation decides, and the as-published thresholds are not re-tuned.
- **C1 (₹10 Cr) removes many small caps** where the owner's practitioner edge lives (`feedback: filters miss Arora stocks`). The study reports ₹5 Cr and ₹10 Cr side by side, and the owner chooses.
- **CCI and weekly RSI are standard but new to SatMaps.** QF1 and QF2 guard against implementation drift and weekly repaint.
- **The dates in the §4 table differ** (Chartink's list vs the 09-22 payload). The live comparison on the same date (Q3) is the real check.
- **Chartink is a third-party site.** The agent must not scrape it; the owner exports the list manually if the comparison is wanted.
- **RACLGEAR fixes (§8) come from one chart.** R1–R4 are general rules, but each must earn its place in the 16-year study; the thresholds are Claude's translation, not tested values.
