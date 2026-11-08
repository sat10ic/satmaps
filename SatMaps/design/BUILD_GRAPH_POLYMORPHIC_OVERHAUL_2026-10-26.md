# Build Graph — Polymorphic Overhaul

**Date:** 2026-10-26 · **Branch:** `ipo-ep-rebuild` · **HEAD:** `ec27458bf`
**Author:** Opus 5 (orchestration + review) · executors: Sonnet subagents
**Inputs:** 5 owner-supplied analysis docs (`~/Downloads/*.md`, 2026-10-14→18 vintage) + in-repo `design/RESEARCH_POLYMORPHIC_EDGE_INDIA_2026-10-18.md`, `design/HANDOFF_SATMAPS_2026-10-11.md`, `design/VISUAL_ANALYTICS_REBUILD_GRAPH_2026-10-21.md`, `design/BUILD_GRAPH_V2.md`, `CALIBRATION.md`

---

> **Read §9 first.** Revision 2026-10-26b adds Snipe mode (early entry, quick exit, AGGRESSIVE risk by default), a coverage ledger for every item in the supplied docs, and a reversal of three conservative calls made below. Where §9 conflicts with §0–§8, §9 wins.

## 0. Verdict in one line

The detectors are already good. **The selection layer is a monolithic bull-market VCP filter that starves them** — verified on disk: `setups.json` shows `readyRaw 79 → ready 0`, shortlist and watch empty, posture `STAND ASIDE`. "Polymorphic" means making **selection, exits, and sizing functions of (regime × archetype × character)** instead of one fixed gate set. That is this overhaul.

**This is not a rewrite.** `vendor/usic_setups.py` already implements `undercut_and_rally`, `ma_reclaim`, `hvc_reclaim`, `avwap_pocket_pivot`, `d2_inside_day_continuation`, `three_bar_reset`, `base_on_base`, and `target_ladder` with first-obstacle `overheadR`. The work is routing, calibration, and surfacing — plus nine named bugs.

### What I changed vs. the supplied docs

| Doc said | I decided | Why |
|---|---|---|
| Model 3 earns +4.36R at 75% win rate; adopt the strategy | **Reject as evidence. Re-derive on our own tape.** | N=1 symbol, 8 LLM-selected trades, look-ahead in selection. See §2.1. |
| Flip from breakout buying to mean-reversion buying | **Reject the flip. Adopt regime-conditional *preference*.** | A permanent flip is a falling-knife system at a range's end. §2.2 |
| Cut the stock card from 16 charts to 4 | **Reject deletion. Adopt progressive disclosure.** | Owner constraint: "Look ≠ load", advanced viz never regresses. §2.3 |
| Add a FII+DII liquidity valve | **Reject as entry gate.** Optional size governor only. | Flow lags price 2–3 sessions; a flow gate guarantees buying day 4 of a 4-day spurt. §2.4 |
| Add a short / F&O-put book for bear phases | **Reject — out of scope.** | Long-only unleveraged is a locked decision. CASH is the bear state. |
| 15m ORB gates for EP day-1 | **Daily-bar only for gates + backtest.** Intraday live-only, forward. | Zero intraday store in SatMaps; 15m arrives live via Dhan→Chartforge. §3.4 |
| Ship the polymorphic gates first | **Hygiene + reliability first, then harness, then gates.** | 2,525 dirty paths; data 10 days stale. Can't attribute breakage or trust a screenshot. §4 W0 |

---

## 1. Diagnosis — verified, with evidence

### 1.1 The starvation, measured

| Evidence | Source | Status |
|---|---|---|
| `readyRaw 79 → ready 0`, shortlist+watch empty, `STAND ASIDE` | `setups.json` on disk | **Verified** |
| 941/997 REJECTED, 1 READY, 46 UNKNOWN | `docs/TECHNICAL_SPEC_VERIFICATION_2026-10-14.md` Check #4 | Doc-claimed, consistent with above |
| One 4-gate filter applied to every setup type | `web/tools/focus_rank.py` | **Verified by file existence + F1–F9 refs** |

The gate set is `ADRMAX ≥ 6%`, rolling 60D efficiency `≥ 0.314`, `tight_close_run ≥ 3`, 60D volume event. Applied to all archetypes it produces three structural false-negative classes:

1. **Bases reject themselves.** Rolling 60D Kaufman ER is `|C_t − C_{t−60}| / Σ|ΔC|`. A 6–8 week flat base drives the numerator toward zero *by definition*. Using ER₆₀ as a minimum eligibility floor rejects every stock that builds a base — the exact structure the tool hunts. Kaufman designed ER to adapt KAMA smoothing, never as an eligibility filter. **First-principles correct, not opinion.**
2. **EPs reject themselves.** An episodic pivot erupts *out of* neglect — flat-to-down 3–6 months. Low prior RS and low ER₆₀ are the *setup's signature*, and the gate reads them as disqualifying.
3. **Young IPOs are structurally `UNKNOWN`.** No 150/200 SMA exists under ~150 sessions; `MIN_PATH_CHANGES = 20` marks anything under 20 sessions unknown. The trend template is mathematically `NaN`.

### 1.1a Measured funnel (W0.5, session 2026-10-16, `design/data/funnel_baseline_2026-10-26.{json,md}`)

Verified two ways: the agent's recompute, and my independent count (911 / 850 REJECTED / 47 UNKNOWN / 14 WATCH; readyRaw 79 → 0; almostRaw 100).

- **Waterfall of the 79 ready-raw:** 79 → 65 (G1 ADRMAX ≥ 6%) → **2 (G2 path efficiency ≥ 0.314)** → 1 (G3 tight closes) → 0 (E4 stop ≤ 1.5 ADR). **G2 is the killer:** it is the first failing gate on 63 of 79 and the sole killer on 13. This confirms the docs' central claim on our own data.
- **Every setup tag is wiped:** BASE_ON_BASE 11→0, UNDERCUT_RALLY 13→0, HVC_RECLAIM 14→0, MA_PULLBACK 18→0, MA_RECLAIM 13→0, AVWAP_PP 7→0. The pullback/reclaim family, which is exactly the snipe family, accounts for 65 of the 79.
- **Structural block on early entries:** the 100-row "almost" bucket can **never** reach READY. E1 fails all 100 because Tightening/Forming setups carry a light-WATCH status (`focus_rank.py:6,:159`; `build_setups.py:279`). Coil-stage names, the anticipation entries in §9.2, are excluded by construction. **W3 must make coil-stage plans eligible under an anticipation trigger.**
- **E4 stop ≤ 1.5 ADR fails 514 rows.** One flat stop cap for every archetype. W3 replaces it with per-archetype caps; snipe stops sit under coil, flag, or undercut lows.
- **`room` never reaches selection:** confirmed. The `selection_decision` input dict (`build_setups.py:365-370`) has no room key. Room only feeds the advisory softMargin ordering (`shared_selection.py:85-88,116-125`).
- **Sort:** ADRMAX is the first key (`focus_rank.py:261`), confirmed.
- **Line-ref corrections:** owner selection is `build_setups.py:243` (PRIORITY `:76-77`); `room` is at `:174`; `focus_row` is `:338-415` and calls selection at `:371`. F9's refs above are off by a few lines.
- **Not measurable this session:** EP_EVENT, EP_DELAYED, D2_CONTINUATION, THREE_BAR_RESET, HTF and ACCUM_IN_BASE had zero detections. EP coverage depends on the stale earnings feed (F7).

### 1.2 F1–F9 — already documented in-repo

`design/RESEARCH_POLYMORPHIC_EDGE_INDIA_2026-10-18.md:383-391`. The supplied blueprint restates these with matching file:line refs; treat as corroboration, not new discovery.

| ID | Defect | Location |
|---|---|---|
| F1 | VCP dry-up check commented out mid-expression | `web/tools/build_leaders.py:96` (`vcpDryUp 0.85` defined :32, unused) |
| F2 | `group_weights.py` never runs → themes rank by bare median | `web/tools/refresh_all.py:112–122`; `advisor_analysis.py:138–140` |
| F3 | Advisor stock lookup can never match (`kind`/`sym` vs `s`) | `web/tools/advisor_analysis.py:51` |
| F4 | Barfi buckets by clock hour, not 09:15 session start | `web/tools/barfi_15m.py:70` |
| F5 | ASM2+ cannot block — no stage in feed | `web/tools/build_setups.py:29–36` |
| F6 | IPO identity list stale → every IPO provisional | `build_theme_matrix.py:80–93`; `build_ipo.py:23` |
| F7 | Results ingest ends 2026-09-21 → Q2 FY27 uncovered | `tools/ingest_ep_earnings.py:1–7` |
| F8 | **Four different ADR formulas** across producers | `build_edge.py:40–42`, `build_ep.py:94–95`, `build_ipo.py:280`, `readings.py:52` |
| F9 | `room` (first-obstacle R) computed but never gated or emitted | `build_setups.py:170` vs `focus_row:329–334` |

**F8 — measured 2026-10-26, priority revised down.** Across 958 liquid names the four definitions differ by median 1.09×, p90 1.17× (`scratchpad/adr_spread.py`). Real, but not the headline. The bigger ADR defects: (a) the dominant Edge definition breaks on unadjusted bhavcopy splits (CCAVENUE 1.81 vs ≈4.5; BUILDPRO 13.53 vs ≈5.5); (b) missing-ADR fallbacks fail in opposite directions (`build_ep.py:106` → 99, never fires; `build_theme_matrix.py:8997` → 2.5, fires blind), which violates the unknown-is-null rule; (c) legacy calls USIC detectors without `adr` (`build_theme_matrix.py:9331-9333` → fixed 7/15% defaults) while web passes it, so the same detector behaves differently. Canonical = Edge/unidesk (prior 20 bars, mean(H−L) ÷ today's close; frozen in `unidesk/momentum/features/adr_atr.py:3-8`; every calibrated threshold and the 16y panel use it), plus a split guard. ADRMAX also has two implementations (`build_edge.py:49-57` vs `tools/v10_range_eval.py:78-151`); unifying them is a separate node (W2.7). Original line follows: ~~F8 is the highest-leverage fix in the list.~~ Four rival definitions mean "1.0 ADR" is a different rupee distance on every screen — so every ADR-normalised threshold, stop cap, and coil ratio in the system is quietly inconsistent. Everything downstream inherits the error. Fix first.

**F9 is the second.** `build_setups.py:170` already computes `room = (first_overhead_swing_high − entry) / risk`. It is thrown away. Gating on it is the single change that stops approving breakouts into a supply ceiling 0.5R overhead.

### 1.3 Operational state — blocks everything downstream

| Issue | Evidence |
|---|---|
| Working tree: 2,525 changed paths (1,883 untracked / 612 modified / 30 deleted) | `git status --porcelain` |
| 559 untracked under `web/` alone; 10-21 work contradicts the work log | agent sweep + `WORK_LOG.md` |
| Nightly refresh dead since 10-23, `result 0x8007042B` | `SatMaps_Nightly` task history |
| Newest stamped session 2026-10-16 (10 days stale) | `freshness.json` |
| Earnings pulse + IPO list stale since 09-21; deals since 09-03 | F6/F7 |
| Trade-level backtest never built; `gates.json` admits 60 of 630 cells | `setups.json` "pending" |

**Consequence:** no measured-edge claim currently stands anywhere in the system, and no screenshot taken today shows current data. Both get fixed before feature work.

---

## 2. Doc adjudication

### 2.1 The backtest is not evidence — this is the most important call in this document

`ytd_2026_backtest_*.md` claims Model 3 (pullback + rule-of-thirds) returns **+4.36R net at 75% win rate** vs Model 2 (breakout + fixed target) at **−3.96R, 14.3%**.

Arithmetic is internally consistent — I verified it: trade R's `−1.00, +1.88, +1.65, −1.00, +0.35, +1.61, +0.36, +1.31` sum to `+5.16R`; avg winner `7.16/6 = 1.19R`; friction `0.25%` round-trip at `1R ≈ 2.0–2.9%` price risk ≈ `0.1R/trade × 8 = 0.8R`, giving `+4.36R`. All tie out.

**Internal consistency is not validity.** Three defects, in descending severity:

1. **Selection bias.** PETRONET had many 21-EMA/50-SMA touches with volume dry-up across 192 sessions in 2026. Exactly 8 became trades. No deterministic scan is specified that yields those 8 and only those 8. Until one runs mechanically bar-by-bar, the win rate is unfalsifiable.
2. **Confounded comparison — the costly one.** Model 2 got a single fixed 2.07R target, no partials, no breakeven stop. Model 3 got three tranches *and* a breakeven stop. The doc attributes the gain to **entry location**. Its own evidence says otherwise: **6 of 7 Model-2 breakouts peaked at +0.53R to +1.05R before reversing to −1R.** A tranche-1-at-+1R rule alone rescues most of them *without touching the entry*. The difference matters enormously — it separates "rewrite the entry engine" from "add an exit ladder."
3. **Friction understated for Model 3.** The same 0.25% round-trip was applied to a 1-exit and a 3-exit system. Three partial sells carry 3× sell-side STT, brokerage, and slippage. Real cost gap ≈ 0.3–0.5R over 8 trades. Doesn't flip the sign; the stated net is still wrong.

**Resolution — and the reason W1 is the harness:** this repo has **4,135 bhavcopy files** (`data/bhavcopy/`, 2010→current). We do not need to trust a narration of one symbol. We can settle it as a **2×2** — {breakout entry, pullback/U&R entry} × {single target, tranche ladder} — across the liquid universe, bucketed by regime. That also satisfies the owner's standing rule that thresholds come from backtest.

**Independent corroboration that already exists:** `CALIBRATION.md` (126 sessions, Sep) measured **"Day-1 EP chase has no edge; delayed EP is best."** That is real, on-tape, and it agrees with the docs' dEP-over-EP-day-1 conclusion. It is the one strategy claim in the whole set that arrives pre-validated.

### 2.2 Adopt the regime conditioning, reject the flip

`fact_check_macro_*.md` §10 argues resistance is where you sell, not buy. True *inside* a range; catastrophic *at a range's end* — the one time a range breaks is the whole point of a breakout. Buying every −2.5 ADR flush is a falling-knife system in a real downtrend.

The correct form is what that doc itself lands on in Balance Point #2: **regime-conditional entry preference with a measured classifier.** The best idea in the set is **breakout follow-through rate of the last N breakouts** — self-calibrating, and it measures the owner's actual complaint ("breakouts don't sustain more than 2–3 days") directly rather than by proxy.

### 2.3 Adopt decision-path simplification, reject chart deletion

"Type II error machine" is a fair diagnosis of the *decision path*. The prescription — delete 10 charts — collides with locked owner constraints: advanced viz never regresses, "Look ≠ load", Flow/Breadth/treemap/RRG protected. Resolution: fewer **hard gates**, archetype-scoped, two-speed progressive disclosure. Charts move into a forensics drawer; none is deleted. Nothing in Layer 2 may raise a `REJECT`.

### 2.4 Reject the macro valve as a gate

The phase-shift argument is correct and worth stating plainly: FII/DII flow is net-negative on days 1–2 of every rebound and only turns positive by day 4 — exactly when a 4-day spurt exhausts. A flow gate systematically buys the top. Additional defect: daily NSE "FII Cash" nets include cash-futures arbitrage unwinds, index option delta-hedging, and passive ETF baskets — reading the cash leg alone is half a ledger. **Price resilience on red index days (DDR₂₀) is the same signal without the lag.** Flow may govern size at most; never permission.

### 2.5 Adopt, calibrate ourselves (mechanism sound, numbers illustrative)

The architecture doc is honest about its own evidence tiers — Tier 4 explicitly flags its cutoffs as "illustrative priors, NOT empirically proven constants." Respect that: implement as features, calibrate on our tape, admit to gates only after they earn it.

| Feature | Provenance | Note |
|---|---|---|
| Segmented impulse ER (ER on the rally leg *before* the base) | Fixes F-class bug | Core fix. Replaces rolling ER₆₀ as floor. |
| Pullback VDU (red/pullback days only vs 50D median) | Fixes "149% = dry" bug | Blind N-day mean lets up-volume inflate the average. |
| Pocket Pivot (up-day, DCR≥x, vol > max down-vol of prior 10) | Morales & Kacher, *Trade Like an O'Neil Disciple* (2010) | Published canon. Detects quiet accumulation inside bases where `Reactor ≥ 5.0` finds nothing. |
| RS New High Before Price (RSNHBP) | O'Neil; Minervini | **Already coded in SatMaps** as a hidden tooltip. Promote to a visible badge. |
| Down-day resilience DDR₂₀ | Up/down capture; conditional downside beta | Replaces the macro valve. |
| Asymmetric beta β⁺/β⁻ | Up/down capture decomposition | Stops high-beta names faking RS leadership after a 4-day index bounce. |
| Own-history stretch ceiling (rolling percentile of `mag`) | Keltner/ATR extension bands | **Zero magic numbers** — uses the stock's own distribution. Legacy `rme100`/`rme250` already formalises this. |
| Burst anatomy (median impulse duration, extension ceiling) | — | Directly answers "breakouts don't sustain >2–3 days": make expected hold a measured per-stock property. |
| Coil ratio (3D/5D H-L envelope in ADR units), NR4/NR7, inside day | Crabel (1990); Raschke & Connors (1995) | Owner already has a calibrated 5-day spread percentile — reuse it, don't add a rival 1.35× constant. |
| IBOR (bar overlap), wick noise | Doc's own formalization, self-flagged Tier 4 | Features only. No gate until decile-tested. |
| **Circuit-band adverse selection** | India microstructure | **Sharpest India insight in the set.** The EPs you *can* buy on day 1 are disproportionately the ones being distributed into; genuine catalysts lock at upper circuit, unfillable. Needs circuit state + band width — SatMaps already carries both. |
| Pre-announcement leakage (prior 10D run ≤ ~12–14%) | NSE pre-announcement drift | Cheap, testable. |
| Liquidity tier (F&O / ≥₹20Cr / thin) | — | `fno_symbols.json` (210 names) sits unused by `focus_rank.py`. F&O names have no hard circuits and heavy algo mean-reversion → favour PULLBACK_RECLAIM; cash-only names have hard circuits and higher path linearity → favour VCP_BREAKOUT. |
| ADR as velocity *profile*, not reject gate | Doc's own Tier-4 self-correction | ADRMAX/ADR₂₀ measures **burstiness**, not **velocity** — for any fat-tailed daily distribution the top 15% of up-days is ~1.8–2.4× mean range, so the ratio is near-constant and cannot replace an absolute floor. Correct fix: absolute ADR drives **size and expected hold**; expansion-vs-own-history drives capacity. Never a blanket block. |
| Overhead VBP supply integral (VOSR) | Volume-by-price | Upgrade over naive 5-bar swing highs: a 1-day illiquid wick from 3 months ago is not supply; a 4-week shelf where 35% of float changed hands is a wall. **Defer to W6** — real gain, not on the critical path. |
| SEBI anchor lock-in 30/90d + pre-IPO 180d cliff | SEBI ICDR (amended 2022-04-01) | Deterministic calendar dates from listing. **Regulatory claim — verify text before it hard-blocks money.** Ship as a visible flag first, gate later. |

### 2.6 Engine architecture — resolves the owner's locked constraint

Owner has locked: *"Large R:R cannot rescue failed quality"* (`design/SHARED_SELECTION_CONTRACT_2026-10-11.md`). A naive continuous `qScore` violates this — high RS and ADTV can carry a 0.10 DCR dump wick to 72/100. But pure boolean `AND` chains give the cliff we have now, where `tight_close_run = 2` instead of `3` rejects a stock with `RMV = 9.2` and `pullbackVdu = 0.42`.

Three layers resolve both:

- **Layer A — hard non-compensatory vetoes.** Structural/data/risk invalidations only, where nothing can compensate: surveillance hazard (T2T/GSM/ASM2+/2% band), `sourceCurrent == True`, thesis invalidation (`close < stop`, EP `state == Broken`, IPO below issue/listing-low or in the 180d cliff), minimum payoff geometry (`stopAdr ≤ cap`, `room ≥ 1.0R`).
- **Layer B — within-pillar ensemble substitution.** Complementary evidence substitutes *inside* a pillar, never across pillars. Compression is satisfied by any of `RMV ≤ 15` **or** `tight_close_run ≥ 3` **or** coil segment **or** `pullbackVdu ≤ 0.75`. Quality still gates; one brittle estimator no longer decides.
- **Layer C — geometric expectancy ranking.** Replaces `focus_rank.py:260`'s lexicographic sort by ADRMAX (which ranks a 9.5% ADRMAX with barely-passing quality above a 6.2% name with 5/5 theme tailwind and 3.2R clear room). Geometric mean across pillars × `min(room, rr, 4.0)` × `√ADR₂₀` — a candidate must be *balanced* and have real room before resistance.

Fail-closed throughout: any missing required input yields `UNKNOWN`, never a default-true. `unknown ≠ 0` is a locked SatMaps invariant.

---

## 3. Target architecture

### 3.1 Three axes

```
          REGIME  (market, measured daily)
             ×
       ARCHETYPE  (per setup)
             ×
       CHARACTER  (per symbol, own history)
             ↓
     PLAYBOOK RESOLVER
             ↓
 { entry style, trigger, stop geometry,
   tranche ladder, max hold, size mult }
```

**Axis 1 — Regime.** Inputs: Nifty-500 % above 50DMA, 5-day breadth slope, **breakout follow-through rate (last N breakouts that held ≥3 sessions)**, net new-high/low ratio, index ADR expansion. Output: `ATTACK | SELECTIVE | DEFENSIVE | STAND_ASIDE`. Hysteresis required — no daily flapping.

**Axis 2 — Archetype.** Routed from existing `owner` tags, no new detectors:

| Archetype | Mapped tags | Core edge |
|---|---|---|
| `EP_DAY1` | `EP_EVENT` (age 0–1) | Day-1 catalyst repricing. **Pre-validated as weakest** — `CALIBRATION.md`. |
| `DELAYED_EP` | `EP_DELAYED`, `EP_EVENT` (age 2–10), `D2_CONTINUATION` | Post-EP flag above daily EP-AVWAP. **Pre-validated as best.** Cuts stop from ~8% to ~3%. |
| `IPO_BASE` | `IPO_BREAKOUT`, `IPO_SETUP`, listed ≤150 sessions | Clean float; listing-AVWAP + lock-in calendar. |
| `PULLBACK_RECLAIM` | `UNDERCUT_RALLY`, `MA_RECLAIM`, `HVC_RECLAIM`, `AVWAP_PP`, `MA_PULLBACK`, `THREE_BAR_RESET` | Preferred in DEFENSIVE/CHOP. |
| `VCP_BREAKOUT` | `SQUEEZE`, `FLAT_BASE_CHEAT`, `BASE_ON_BASE`, `HTF`, `EP_AHEAD` | Active in ATTACK; stricter room in DEFENSIVE. |

Also: **preserve `plansByTag`.** `build_setups.py:92` currently detects multiple tags, picks one `owner` by fixed priority, and discards the rest — so an unready high-priority tag masks a ready lower-priority setup. Keep all plans; let `owner` select the highest-priority **qualified + ready** one.

**Axis 3 — Character.** ADR tier, burst anatomy, own stretch percentile (`rme100`), wick noise, liquidity tier, circuit-band risk, F&O vs cash.

### 3.2 Exit ladder — regime-conditional

| Tranche | DEFENSIVE / CHOP | ATTACK |
|---|---|---|
| 1/3 | +1.0–1.2R **or** first supply band → stop to breakeven | +1.5–2.0R → stop to −0.25R/BE |
| 1/3 | +2.0R **or** own-history stretch ceiling (`rme100 ≥ +80`) | trail 10-EMA close basis |
| 1/3 | trail 8/10-EMA | trail 21-EMA to climax or decisive violation |

Breakeven-after-tranche-1 is what structurally kills the round-trip: once it's set, a 3-day spurt cannot become a loss. Per §2.1 defect 2, this is probably where most of the claimed edge actually lives — W1 will say.

### 3.3 Trade state machine

`STALKING → TRIGGERED → MANAGING → SHAKEOUT_WATCH → RE_ENTRY | DEAD`

`SHAKEOUT_WATCH` is the answer to "crashes 2–3 days, stops me out, then rips." Distinguish shakeout from terminal breakdown on four reads: market-contagion attribution (stock 3D return vs index × β), volume/delivery decay across crash days (terminal = relentless 2.5×→2.2×→1.8×; shakeout = 1.5×→0.85×→0.6× with a narrow-range or long-lower-wick bar), structural undercut-and-reclaim within 1–3 sessions, then a mechanical re-entry trigger with a stop at the shakeout low.

### 3.4 Intraday — scoped honestly

`data/bhavcopy/` has 4,135 files; **SatMaps stores no intraday history.** 15m arrives live via `barfi_15m.py` → `chartforge/tools/dhan_history`.

- **Gates + backtest: daily bars only.** Anchored VWAP computed daily as `Σ(typical_price × vol)/Σ(vol)` from the anchor bar forward — standard, and labelled `basis="daily_bar_approximation"` per SatMaps' epistemic-honesty convention.
- **Intraday: live-only, forward.** 15m ORB, intraday VWAP, FHAR are a live-path concern. EP day-1 uses the 3:20pm EOD confirmation rule instead. Never on the gate critical path, never claimed as backtested.

---

## 4. Build graph

Dependency-ordered. Every node carries a done-test. `[P]` = parallelisable within its wave.

### W0 — Baseline (blocks everything)

| # | Node | Done-test |
|---|---|---|
| W0.1 | Triage 2,525 dirty paths; commit the 10-21 `web/` work as its own labelled commit; `.gitignore` the junk (`_backup_web_premerge_*`, `*.bak_*`, `_c7_*`, `tmp/`) | `git status --porcelain \| wc -l` < 50; 10-21 work attributable to one commit |
| W0.2 | Diagnose nightly `0x8007042B`; restore refresh; backfill 10-19→10-26 | `freshness.json` stamps today; nightly exits 0 twice running |

**W0.2 — DIAGNOSED 2026-10-26. Two distinct faults, neither is `build_theme_matrix` logic:**

1. **No retry on transient network failure (the 10-23 abort).** `logs/nightly_20261023.log`: Step 1 `fetch_bhavcopy.py` returned `URLError: <urlopen error [Errno 11001] getaddrinfo failed>` — a **DNS resolution blip**, not an NSE outage. `run_nightly.ps1` treats it as `FATAL: Step 1 failed with exit 1` and aborts the entire run. One momentary DNS failure at 10:26 killed that night's pipeline and nothing retried. **Fix: bounded retry with backoff on fetch steps, and distinguish transient (DNS/timeout/5xx) from terminal (404 not_published, which is already handled correctly).**
2. **Triggered when there is nothing to fetch, then a silent Step-4 abort (the 10-26 run).** `logs/nightly_20261026.log`: ran at 03:06 IST, NSE correctly returned `404 not_published` ("normal before ~18:00 IST") and exited 0. The run proceeded to Step 4 at `03:06:58` and **the log ends there** — process aborted with nothing written. For contrast, `logs/nightly_20261020.log:134` shows Step 4 completing `exit=0 elapsed=00:05:42` and `:691` Step 7 `exit=0 elapsed=00:07:30`. So Step 4 normally works; this was a crash. **Fix: capture Step-4 stderr to the log (currently lost), reproduce manually, and stop scheduling a build for a session that has no bhavcopy.**

3. ~~THE ACTUAL CAUSE OF THE ONGOING STALENESS: an orphaned producer lease.~~ **RETRACTED 2026-10-26 04:50 — disproved by test.** With a leftover `producer_lease.lock` from dead pid 43296 on disk, `run_nightly.ps1 -LeaseProbe` still reports `acquire OK`. The lease is handle-based, as the `:110` comment says; a stale file does not block, and no runs occurred between 03:06 and 04:19 for it to have blocked. Archiving the file was harmless and changed nothing. Lease reaping is dropped from W0.2. **ROOT CAUSE FOUND (2026-10-26 04:56, `web/audit_20261010/freshness/runs.log`):** `refresh_all.py` step 2, the Chartforge price+index store, dies with `MemoryError` at `chartforge/tools/build_bhavcopy_db.py:234`. The script rebuilds all 16 years of bhavcopy as Python dicts in memory on every run, and the machine has 15.5 GB RAM with about 5.7 GB free. `refresh_all` then rolls `public/data` back to the snapshot, so every screen stays at 10-16. Bhavcopy itself is fetched through 10-23. **Fix (W0.2, in flight):** process one year at a time, make it incremental by default, add a `--full` flag, and A/B-verify the parquet output against a backup. Contributing factors: the scheduled `refresh_all.py` run for 10-19 never logged completion (likely the same MemoryError or a hang), the 10-23 run aborted (machine sleep / DNS), and the 10-26 03:06 legacy run crashed in Step 4. A rerun at 04:20 passed Step 4 (build OK) and died at Step 6a `build_track_record` with `0xC0000142` (DLL init failure, 0.07 s in) as the app quit, which looks environmental. Original text kept below for the record: `logs/producer_lease.lock` + `logs/producer_lease.holder.json` were still on disk holding `pid=36728` from `2026-10-26T03:06:54` — the Step-4 process that aborted in fault (2) and **never released the lease**. `tasklist /FI "PID eq 36728"` confirms that process is dead. `run_nightly.ps1:112` is fail-closed by design (DEC-068): *"Conflict => exit 3 without fetching or building."* So **every run after the crash exited 3 before fetching anything.** The comment at `:110` asserts "the OS releases the handle on process exit even on a [crash]", but the lock *file* persists and `Get-SatMapsProducerLeaseStatus` (`:234`) reads it, so one crashed producer wedges the pipeline permanently and silently.
   - **Done 2026-10-26:** orphaned lease archived to `logs/_orphaned_lease_20261026/` (copied, not deleted; PID verified dead first). `run_nightly.ps1 -LeaseProbe` now reports `acquire OK, released; exiting 0`. Pipeline unwedged.
   - **Still to fix (W0.2 code):** `tools/producer_lease.ps1` must **reap a stale lease** — if the recorded PID is not alive (or the lease is older than a max-age), log it and take the lease instead of refusing forever. A fail-closed lock with no liveness check is a single point of permanent failure. This is the highest-value reliability fix in W0.

**Correction (backend sweep, 2026-10-26):** `run_nightly.ps1` is the **superseded legacy runner**. The scheduled `SatMaps_Nightly` task runs `web/tools/run_refresh.ps1` → `web/tools/refresh_all.py` Mon–Fri 18:45/19:30/21:00, which runs the legacy build as stage A (`build_today.py base`) and then writes `web/public/data/*.json`. Restoring freshness means a clean `refresh_all.py` run, not `run_nightly.ps1`. The lease is shared between both, so the orphaned-lease fix still applies to both. The 10-23 DNS failure coincided with UniDesk and TraderLog task aborts at the same moment — likely machine sleep, not a network outage. The no-retry finding stands.

**Unification debts found (add to W1/W3):**
- **Two regime engines:** legacy BULL ≥60% / BEAR ≤40% above 50DMA else CHOP (`build_theme_matrix.py:4260`) vs web ATTACK…STAND ASIDE (`web/tools/build_monitor.py:122`). They set different caps. W1.3 produces one classifier; both consumers import it.
- **USIC detectors run with different parameters:** legacy omits `adr` (`build_theme_matrix.py:9331-9333`), web passes it (`build_setups.py:147-151`). `history/` tags and `setups.json` tags therefore disagree for the same symbol and session. Fixed as a side effect of W1.1 if both call sites pass canonical `adr20_pct`.
- **Reuse, don't write:** `v02_surveillance.py:87` already implements an effective-dated ASM/GSM/Z stage matrix (ELIGIBLE/INELIGIBLE/UNKNOWN/STALE/CONFLICT), and `v01_sizing.py:71` already implements ADTV-capped, settlement-aware sizing. Both are imported only by tests. W2.5 and W5.4 wire these in instead of writing new code.
- **Dead config:** `config/gates.json` has no reader in builder, ui, or web. Do not treat it as the live gate source.

**Correction to F5 — cheaper than the bug list implies.** The repo's bug list says ASM2+ cannot block because there is "no stage in the feed." The feed is in fact healthy and current: `ASM http=200 rows=195`, `ESM http=200 rows=236`, `GSM http=200 rows=77`, `asof=26-Oct-2026`. The stage is **present at the source and discarded at ingest**: `tools/fetch_surveillance.py` documents in its own docstring that ASM rows carry `asmSurvIndicator` (`:10`) and GSM rows carry `gsmStage` (`:14`), but `:160` does `syms = [r.get("symbol") for r in rows]` — keeping only the symbol — and `:29` writes `"lists": {"ASM": ["SYM", ...]}`. Verified on disk: `lists` is `{ASM: [194 bare strings], ESM: [236], GSM: [77]}`. **F5 is a ~10-line fetcher change to preserve the stage field, not a missing data source.** Retain the symbols-only key for backward compatibility and add a parallel `stages` map.

| W0.3 [P] | Re-run `ingest_ep_earnings.py` → Q2 FY27 coverage (F7) | Earnings rows exist for 10-20→10-26 |
| W0.4 [P] | Refresh IPO identity list (F6) | No IPO flagged provisional on staleness alone |
| W0.5 | Snapshot pre-change funnel: counts by archetype × gate, every skip reason | `design/data/funnel_baseline_2026-10-26.json` committed — **the control for every later claim** |

### W1 — Canonical ADR + backtest harness

| # | Node | Done-test |
|---|---|---|
| W1.1 | **One versioned `adr20_pct()` helper**; replace all four call sites (F8); log before/after diffs | All producers import one helper; diff report committed; no bare ADR math survives `grep` |
| W1.2 | Bar-by-bar replay harness over `data/bhavcopy/`, no look-ahead (signals from bars ≤ t, fills at t+1) | Replays a known window and reproduces `setups.json` decisions for that session |
| W1.3 | Regime classifier + labelled history 2010→2026 | Every session labelled; March-2026 crash reads DEFENSIVE/STAND_ASIDE; hysteresis holds (no >1 flip/5 sessions) |
| W1.4 | **The 2×2:** {breakout, pullback/U&R} × {single target, tranche ladder}, across F&O + ≥₹20Cr universe, bucketed by regime × ADR tier × F&O-vs-cash. Friction modelled **per exit**, not per trade | Expectancy table with trade counts and CIs; **entry effect and exit effect reported separately** |
| W1.5 | Threshold calibration from W1.4 deciles: segmented-ER floor, pullback-VDU cap, stop caps, `room` floor, stretch percentile | `design/data/calibrated_thresholds_2026-10-26.json`; every number traceable to a decile test |

**W1.4 is the gate for the whole build.** If the entry effect is small and the exit effect large, W3 keeps breakouts in ATTACK and the ladder carries DEFENSIVE — a much smaller change than the docs imply. If both are large, the full archetype split is justified. Either way the answer is measured, not asserted.

### W2 — Bug fixes (parallel after W1.1)

| # | Node | Done-test |
|---|---|---|
| W2.1 [P] | F1 restore VCP dry-up check | Unit test: `vcpDryUp 0.85` actually blocks; PETRONET-class case no longer READY at 1.49× |
| W2.2 [P] | F2 wire `group_weights.py` into `refresh_all.py` + `advisor_analysis.py:139` | `today_slice.json` carries `tw` and `lead`; themes rank money-weighted |
| W2.3 [P] | F3 fix advisor lookup key; route `refresh_all` → `advisor_analysis` | Advisor resolves a known symbol; no permanent "Pending" |
| W2.4 [P] | F4 bucket Barfi by 09:15 session start | 60m bars are 09:15–10:15…, final partial 15:15–15:30 |
| W2.5 [P] | F5 ingest ASM/GSM stage → make hazard veto real | ASM2+ name is vetoed in Layer A |
| W2.6 | **F9 emit + gate `room`** | `room` in `selection`; a breakout 0.5R under supply is rejected with that reason |

### W3 — Polymorphic selection (shadow mode)

| # | Node | Done-test |
|---|---|---|
| W3.1 | `resolve_archetype()` + preserve `plansByTag` | Multi-tag stock keeps all plans; ready lower-priority setup no longer masked |
| W3.2 | Layer A hard vetoes | Each veto has a unit test; no default-true anywhere |
| W3.3 | Layer B pillar ensembles (reuse legacy `RMV`, coil, `rme100` — **import, never reimplement**) | `tight_close_run = 2` + `RMV = 9` passes Compression; fail-closed preserved |
| W3.4 | Layer C geometric expectancy rank | Replaces ADRMAX lexicographic sort; ranking stable, explainable per candidate |
| W3.5 | **Dual shadow mode:** `selection_v1` + `selection_v2_polymorphic` side by side + `funnelByArchetype` telemetry | Both in `setups.json`; gate-by-gate diff logged; **v1 still drives the UI** |
| W3.6 | 40-session parallel run, v1 vs v2 | Candidate counts by archetype; every v2-admitted name has a named reason; no silent-fail class |

### W4 — Archetype specialisation

| # | Node | Done-test |
|---|---|---|
| W4.1 | `build_ep.py`: daily `epAvwap`, `dEpPivot`/`dEpStop` from post-day-1 flag, `volDecay`, `preRun10d`, `intraday_undercut` vs closing invalidation | dEP stop ≈3% not ≈8%; `state` semantics unchanged |
| W4.2 | **Circuit-band adverse-selection filter** | Upper-circuit-locked day-1 EP is excluded/penalised with that reason |
| W4.3 | `build_ipo.py`: daily `listingAvwap`, `lockinState` calendar with explicit provenance (`allotment_date` vs `listing_date_proxy`) | Lock-in windows flagged; 180d cliff visible; **flag only, not yet a hard block** |
| W4.4 | Liquidity tier + F&O-vs-cash split wired into `focus_rank.py` from `fno_symbols.json` | F&O and cash names evaluated against their own distributions |
| W4.5 | Character pack: burst anatomy, stretch percentile, DDR₂₀, β⁺/β⁻, wick noise | Per-symbol, computed from own history; present in payload |

### W5 — Exits, sizing, state machine

| # | Node | Done-test |
|---|---|---|
| W5.1 | Playbook resolver `f(regime, archetype, character)` | One table; every cell traceable to a W1.5 threshold |
| W5.2 | 3-tranche ladder, regime-conditional | Replay shows no qualified trade round-trips from >+0.7R to −1R |
| W5.3 | Trade state machine + `SHAKEOUT_WATCH` / U&R re-entry | Re-entry fires on a replayed shakeout, not on a terminal breakdown |
| W5.4 | Size from ADR + regime (never a blanket block) | Low-ADR name sizes up, not out |

### W6 — Deferred alpha (only after W1–W5 land)

VOSR overhead supply integral · theme co-coiling detector · parent/sibling leader visibility (the `AEGISLOG`-hidden-by-sub-theme bug) · comet trails on peer scatter · FHAR intraday (live-only).

### W7 — UI surfacing + visual review

| # | Node | Done-test |
|---|---|---|
| W7.1 | Regime posture badge + archetype chip per candidate | Visible on SETUPS and TODAY |
| W7.2 | First-obstacle R + tranche ladder in `TradePlanRuler` | Dual-mode: pullback R vs breakout R side by side |
| W7.3 | `GateFunnelBar` → `funnelByArchetype` | Funnel shows per-archetype attrition, not one blended bar |
| W7.4 | RSNHBP + pocket-pivot badges; constructive/weak barcode strip under volume | Rendered, time-aligned to the price pane |
| W7.5 | Two-speed card: execution fold + collapsed forensics drawer | Nothing in the drawer raises REJECT; no chart deleted |
| W7.6 | **Screenshot every tab on live data; I review vs `WIREFRAMES.md` element-for-element** | Screenshots in `views/`; newsprint + Electric Blue + 11px floor intact; TODAY no-scroll at 1600×1000 |

### W8 — Cutover + audit

| # | Node | Done-test |
|---|---|---|
| W8.1 | Promote v2 to primary after W3.6 + W1.4 both clear | v1 retained one release as fallback |
| W8.2 | Funnel delta vs W0.5 baseline | Admitted counts by archetype, each with a reason; **no unexplained admissions** |
| W8.3 | Work-log + TASKS.md entries, one commit per wave | `MODEL_WORK_LOG.jsonl` appended with attribution per CLAUDE.md §2 |
| W8.4 | Ship-grade review: QC · rendered UX ("what can't the user do here?") · big picture · adoption sweep | Loop until clean |

---

## 5. Threshold policy

1. No constant from the supplied docs enters a gate unless a decile test on our tape earns it. The architecture doc's own Tier 4 says its cutoffs are illustrative priors — honour that.
2. Prefer own-history percentiles over absolute constants wherever one exists (`rme100`, existing calibrated 5-day spread percentile). Zero magic numbers beats a tuned magic number.
3. Reuse before adding. `RMV`, Weinstein stage, `rme100`, RRG, `target_ladder` already exist in `build_theme_matrix.py`. Import them. "No second implementation" is a locked repo constraint.
4. Fail closed. Missing input → `UNKNOWN`, never default-true, never 0.
5. Every threshold change logs a before/after funnel delta.

---

## 6. Human-patch list (deferred to the very end, per instruction)

1. **Verify SEBI ICDR lock-in text** (30d/50% + 90d/50%, 2022-04-01 amendment; 180d pre-IPO non-promoter) before `lockinState` hard-blocks anything. Ships as a visible flag until then.
2. **Risk-per-trade %** and max concurrent positions — owner's call; harness assumes 1.0%.
3. **ASM/GSM feed source** for F5 — needs a real data source decision.
4. **Promote v2 over v1** (W8.1) — I'll present the funnel delta and expectancy table; cutover is the owner's call.
5. **Macro flow as size governor** — rejected as a gate; if wanted as a governor at all, that's a preference, not a finding.
6. Confirm `ipo-ep-rebuild` → `emergent` merge intent (open item in `HANDOFF_SATMAPS_2026-10-11.md`).
7. **Commit the 10-21 work** (50 files: 36 `web/src`, 8 `web/tools`, TASKS.md, 4 docs). It is uncommitted and contradicts the work log; it also contains the `softMargin` / `impulseEfficiency` / `room` layer W3 builds on. Manifest with hashes: `scratchpad/tree_baseline_2026-10-26.json` (3,256 real paths).
8. **Already tracked that should never have been** (needs `git rm --cached`, not run): `unidesk_terminal/output/` (800 MB), two 28 MB `.xlsm`, `manas_os/db/manas.db`, `fyersApi.log`, 30 `.bak`, 407 `public/data` JSONs, 159 `views` PNGs.
9. **Deliberate source deletion outside SatMaps:** `traderlog/derive/reconcile_all.py` (HEAD copy ran a blanket `DELETE FROM positions WHERE is_mock = 0`; an untracked test asserts it stays unimportable). Confirm the deletion; restore from `a1f508786` if not intended. Also, `unidesk_terminal/tests/fixtures/deskApi.ts` silently falls back since `tonight_2026-09-11.json` was deleted; check that test.
10. Root `.gitignore` gained a delimited "W0.1 … 2026-10-26" section (63 lines, hides 10,885 generated/scratch paths, verified to hide no `web/src`/`web/tools` source). Review or revert at will.

---

## 7. Risks

| Risk | Mitigation |
|---|---|
| W1.4 shows the pullback entry adds little and the ladder carries it all | That's a *finding*, not a failure. W3 narrows accordingly. Pre-committing to this is what keeps the build honest. |
| Opening the gates floods the funnel with low-quality names | W0.5 baseline + per-archetype telemetry + Layer A vetoes. Every admission needs a reason. |
| Dirty tree causes attribution loss mid-build | W0.1 first, hard blocker. One commit per wave. |
| Legacy/`web/` divergence — two engines, two graphs | Import legacy metrics, never reimplement. Reconcile with `BUILD_GRAPH_V2.md` + `VISUAL_ANALYTICS_REBUILD_GRAPH_2026-10-21.md`, don't fork a third. |
| Backtest overfits to 2026 chop | Bucket by regime across 2010–2026; require the edge to survive in ≥2 distinct choppy eras (2018, 2022, 2025–26). |
| Intraday scope creep | Hard rule: daily-bar only in gates + backtest. Intraday is live-only, forward, never claimed as validated. |
| EP archetype blocked on a stale earnings feed | W0.3 is a blocker for W4.1, not a nice-to-have. |

---

## 8. Reconciliation with existing plans

This graph **does not replace** `BUILD_GRAPH_V2.md` or `VISUAL_ANALYTICS_REBUILD_GRAPH_2026-10-21.md`. Mapping:

- F1–F9 ← already in `RESEARCH_POLYMORPHIC_EDGE_INDIA_2026-10-18.md` §6.1. W2 executes them.
- "Archetype router + 40-session parallel run" ← already specced there, unbuilt. W3 builds it.
- "Trade-level backtest (pending)" ← open in `setups.json`. W1 builds it.
- VG-01..18 visual nodes ← `VISUAL_ANALYTICS_REBUILD_GRAPH_2026-10-21.md`. W7 touches only what the polymorphic contract needs; the rest stays on that graph.
- Backtest, ASM/GSM data, `ipo-ep-rebuild`→`emergent` merge ← open in `HANDOFF_SATMAPS_2026-10-11.md`. W1, W2.5, §6.6.


---

## 9. REVISION 2026-10-26b — Snipe mode + coverage audit

**Supersedes:** §0 rows "flip" and "gates first", §2.2, the W1→W3 gating in §4, and the 0.5–1.0% sizing assumption in §6.2.

**Owner direction (2026-10-26):** the tool exists to generate edge in the current choppy/bear tape through swing **snipes**: find stocks showing early signs of going up, enter early, exit quickly. The method needs real risk. Do not be conservative.

### 9.1 Three conservative calls reversed

1. **The harness no longer gates shipping.** The v2 polymorphic selection drives a live **SNIPE list** as soon as W2 lands. Doc-default thresholds ship labelled `provisional`. W1 runs in parallel, and each provisional number is replaced as its decile result arrives. (Owner rule: grade and re-plan, never blanket-block.)
2. **Mean reversion comes in as a bounded archetype; the earlier rejection is withdrawn.** New archetype **`STRETCH_SNAPBACK`**. Conditions: close ≤ 21EMA − 1.5–2.5×ADR₂₀, with the 50SMA rising or flat and price above the 200SMA (where it exists). The flush must show the shakeout signature: volume decaying across the flush days, and the last flush bar either narrow-range or long-lower-wick. Entry is on reclaim of the prior-day high with DCR ≥ 0.5. Exits: tranche 1 at the 21EMA, tranche 2 at first supply, time stop 4 sessions. The falling-knife guard is the rising 50SMA plus the decay signature; the whole system does not flip to mean reversion. This is the doc's "buy ₹286, sell ₹298" edge, kept out of real downtrends.
3. **The regime never empties the list.** *(Correction 2026-10-26, funnel baseline: posture does NOT zero today's list. `focus_rank.py` takes no posture input. Posture only caps focus at 5 for non-ATTACK (`build_setups.py:300`) and shifts the "at" band −0.5 (`:43`, `:165`), which shrinks readyRaw by an unmeasured amount. The zero comes from the gates; see §1.1a. The rule below stays as a design guard so the regime can't empty the list in v2.)* ~~Today `STAND ASIDE` gives `ready 0`, which is a second source of starvation on top of the gates.~~ New rule: **the regime sets entry style, size and exit speed, never whether trading is allowed.** In DEFENSIVE and STAND_ASIDE the active archetypes are `PULLBACK_RECLAIM`, `STRETCH_SNAPBACK`, `DELAYED_EP`, `EP_SPRING`, and the IPO absorption-reclaim. They trade at reduced size with hit-and-run exits. `VCP_BREAKOUT` stays active but needs room ≥ 1.5R, or an anticipation entry.

### 9.2 Early-entry kit (enter before the crowd)

- **Anticipation entry** for `VCP_BREAKOUT` and `IPO_BASE`: buy inside the coil when the stock is 0 to −0.5 ADR below the pivot and the 3D/5D envelope is in the tightest decile of its own 50-session history. The stop goes under the coil low. This gives roughly 2–3× better R to first supply than a buy-stop above the pivot, which is the doc's dual-mode ruler point (+2.57R vs +0.53R), applied to breakouts.
- **Early-tell stack**, used for ranking: RSNHBP, a pocket pivot inside the base, DDR₂₀ (holds on red Nifty days), β⁺/β⁻ asymmetry, RS term structure (5D > 21D > 63D slope), step asymmetry (median up-day vs down-day), a delivery Z-score with an effort-vs-result absorption bar, and theme co-coil.
- **Relay sort for tomorrow's focus list:** (1) bellwether broke out and is holding, (2) peers coiling 0 to −0.5 ADR under pivot, (3) peers pulling back to 21EMA, (4) broken names, ignored. Stage 2 is the snipe list.

### 9.3 Quick-exit kit (the "doesn't sustain 2–3 days" answer)

- **Time stop:** exit if the trade has not reached +0.5R within N sessions. N is the stock's own median burst duration (burst anatomy), default 3. This rule was missing from the first version of the graph.
- **Failed-follow-through exit:** on day 1–2, a close back inside the base or below the trigger-bar low means exit at that close. Don't wait for the stop.
- **Tranche 1** at +1R or first supply, then stop to breakeven. **Tranche 2** at the stock's own stretch percentile (`rme100 ≥ +80`) or the supply band. **Runner** trails the 8/10EMA in chop.
- **Max hold** in DEFENSIVE: 8 sessions by default, overridden by the per-stock burst profile.
- **Theme handshake:** if the stock's theme is tagged `FADE_PRONE` (4 of its last 5 breakouts failed within 3 days) or `NARROW` (≤1/5 theme gates), the stock card switches to hit-and-run exits and pullback-only entries automatically.

### 9.4 Risk profile — AGGRESSIVE by default

| Param | AGGRESSIVE (default) | BALANCED | CONSERVATIVE |
|---|---|---|---|
| Risk per snipe | 1.0% | 0.75% | 0.5% (= frozen `v03_policy.py`) |
| Max open heat | 5% | 4% | 2.5% |
| Max concurrent | 6 | 5 | 4 |
| Regime size mult (ATTACK/SELECTIVE/DEFENSIVE/STAND_ASIDE) | 1.0 / 1.0 / 0.75 / 0.5 | 1.0 / 0.85 / 0.6 / 0.4 | 1.0 / 0.7 / 0.5 / 0 |
| Position cap | 10% ADTV (liquidity, not timidity) | same | same |

Snipe stops typically run 2–4%, so 1% risk means a 25–50% capital position on ₹1.5L. That concentration is how the method works. The ADTV cap and the circuit-band filter handle liquidity risk. Stated once: at 1% risk, 8 consecutive losers is about −7.7% equity. The harness reports all three profiles; the owner picks the profile at the end (§6).

### 9.5 Coverage ledger — every doc item

Key: **IN** = already in §1–8 · **PARTIAL** = present but under-specified · **MISSING** = was dropped, now added · **REJECTED** = with reason.

**Architecture critique doc**

| Item | Status | Node |
|---|---|---|
| Segmented impulse ER (fixes base-rejection) | IN | W3.3 |
| Pullback VDU (fixes "149% = dry") | IN | W2.1, W3.3 |
| ADR as profile/size, not gate; ADRMAX/ADR₂₀ self-critique | IN | §2.5, W5.4 |
| RS term structure 5D/21D/63D slope | MISSING → added | W4.5 |
| RSNHBP visible badge | IN | W7.4 |
| DDR₂₀ down-day resilience | IN | W4.5 |
| Intra-theme rank delta; theme 20EMA breadth thrust (25%→75% in 5D) | MISSING → added | W4.6 |
| IBOR, wick noise as features | IN | W4.5 |
| Wick noise ≥ 0.70 → pullback-only entries, never breakout stops | PARTIAL → routing rule | W5.1 |
| Up/down step asymmetry | MISSING → added | W4.5 |
| 3D coil ratio, NR4/NR7, inside day | IN | W4.5 |
| Pocket pivots | IN | W4.5 |
| Delivery Z-score + effort-vs-result absorption bar | MISSING → added | W4.5 |
| Burst anatomy; own-history stretch ceiling | IN | W4.5, W5.2 |
| Rule of thirds, regime-conditional | IN | W5.2 |
| Shakeout forensics (contagion, volume decay, U&R, re-entry) | IN | W5.3 |
| Theme follow-through rate → `FADE_PRONE` tag | MISSING → added | W4.6 |
| Alpha leader / challenger / sympathy-laggard matrix; laggard-spike auto-veto | MISSING → added | W4.6, Layer A |
| Polymorphic gates by archetype | IN | W3 |
| EP 5 gates (shock, participation, close quality, neglect, overhead clearance) | IN | W4.1 |
| IPO gates (depth ≤35%, short-MA stack, listing AVWAP, ATH proximity, post-listing VDU) | IN | W4.3 |
| Anchor 30/90d absorption **reclaim** as an entry trigger | PARTIAL (flag only) → trigger | W4.3 |
| Theme↔stock handshake (theme state sets stock exit mode) | MISSING → added | W5.1 |
| Liquidity tier per stock; liquidity-weighted theme leadership | PARTIAL → both | W4.4, W2.2 |
| Co-coil (theme compression breadth) | deferred W6 → **promoted** (early tell) | W4.6 |
| Relay / stage sort | MISSING → added | W4.6, W7.7 |
| Sibling/parent leader visibility | IN (deferred) | W6 |
| DCR-coded constructive heatmap; replace ChopScore with stage + pivot distance + first-supply R | MISSING → added | W7.7 |
| Constructive/weak barcode strip under volume | IN | W7.4 |
| Empty Reactor box → swap to PP/VDU when surges = 0 | MISSING → added | W7.5 |
| Comet trails on peer scatter | IN (deferred) | W6 |
| VBP overhead supply (VOSR) | IN (deferred) | W6 |
| Opening range / VWAP context | IN (live-only) | §3.4 |

**Macro / contrarian doc**

| Item | Status | Node |
|---|---|---|
| Type-II-machine diagnosis; two-speed card; dual-mode ruler | IN | W7.2, W7.5 |
| 3 orthogonal gates / 4-pillar diet | IN (as Layer B pillars) | W3.3 |
| Feature ablation in choppy eras (2018, 2022, 2025–26) | PARTIAL → explicit node | W1.6 |
| Macro FII/DII valve | REJECTED (lags 2–3 sessions, half-ledger) | — |
| Regime = breadth + last-N-breakout follow-through | IN | W1.3 |
| dEP only in liquid ≥ ₹20Cr; circuit adverse selection; pre-leakage | IN | W4.1, W4.2 |
| IPO windows d15–75, d95–150; blackout d160–195 | IN | W4.3 |
| IPO multiple-compression guard (loss-making / >80× P/E in rate-hike cycle) | MISSING → added if Screener fundamentals are present, else §6 | W4.3 |
| Mean-reversion capitulation buys | REJECTED → **REVERSED** (bounded) | `STRETCH_SNAPBACK` |
| Short / F&O-put book | REJECTED (long-only, unleveraged, locked decision) | — |
| Sample starvation in IPO-only specialization | IN (multi-archetype) | §3.1 |

**Backtest doc**

| Item | Status | Node |
|---|---|---|
| Model 1 paralysis proof (er60 never ≥ 0.314) | IN (re-verified by funnel baseline) | W0.5 |
| 2×2 entry × exit attribution | IN | W1.4 |
| Round-tripped-winner KPI (> +0.7R → −1R); max DD in R | MISSING → KPI | W1.4 |
| 20-symbol stress basket (5 behaviour buckets) | MISSING → named validation set + screenshot set | W1.4, W7.6 |
| `Close > rising 50SMA` as a cash switch | IN (character / regime) | W1.3 |
| Per-exit friction | IN (my correction) | W1.4 |

**EP / dEP playbook**

| Item | Status | Node |
|---|---|---|
| Day 1 = first **market-reaction** bar, from filing timestamp (after-market filing → next session) | MISSING → added; needs filing time in `ep_earnings.jsonl` | W0.3, W4.1 |
| dEP day counter; window: d3–8 prime, d9+ expired → base/IPO rules | PARTIAL → explicit + UI chip | W4.1, W7.1 |
| Healthy digestion (closes > VWAP₁, vol ≤ 0.45×V₁, ID/NR4, depth ≤ 1.8 ADR) | IN | W4.1 |
| dEP-A flag-high trigger | IN | W4.1 |
| dEP-B VWAP₁ / 10EMA undercut-and-reclaim trigger | MISSING → added | W4.1 |
| 4 invalidations: gap-and-crap DCR ≤ 0.35; day-2 dump V₂ ≥ 0.8V₁ and DCR ≤ 0.25; 2 closes < VWAP₁ − 0.5 ADR; L₁ kill switch | PARTIAL (L₁ only) → all four | W4.1, Layer A |
| Max-gap cap (> 10% or > 3.5 ADR → route to dEP) | MISSING → added | W4.1 |
| EOD 3:20 confirmation (DCR ≥ 0.70, RVOL ≥ 3) | IN | W4.1 |
| Bad-results gap-down + green close (Wyckoff spring) | MISSING → `EP_SPRING` archetype | W4.1 |
| 15m ORB / intraday VWAP | IN (live-only, not in backtest) | §3.4 |
| Symbol/date-specific watchlist content | REJECTED (stale, unverifiable — never hardcoded) | — |

### 9.6 Revised sequencing

```
W0 baseline (in flight)
 └─► W2 bug fixes ──► W3 v2 selection LIVE as SNIPE list (provisional thresholds)
                        ├─► W4 archetypes + early-tell stack + theme layer (W4.6 new)
                        ├─► W5 snipe exits: time stop, FFT exit, tranches, handshake
                        └─► W7 UI + screenshot review
 W1 harness + ablation (parallel from W0) ──► replaces provisional thresholds ──► W8
```

New nodes: **W1.6** ablation by choppy era · **W4.6** theme layer (FADE_PRONE, co-coil, relay sort, leader matrix, breadth thrust, rank delta) · **W4.7** `STRETCH_SNAPBACK` + `EP_SPRING` archetypes · **W5.5** time stop + failed-follow-through exit · **W7.7** theme table restage (stage, pivot distance, first-supply R, DCR heatmap).


### 9.7 Second-pass gaps (blueprint doc + theme items not in 9.5)

| Item | Source | Status | Node |
|---|---|---|---|
| **Static 3M RS ≥ 80 demoted from hard gate to label** for every archetype; ranks only by RS term structure + RSNHBP + DDR₂₀ + β⁺/β⁻ | critique §2, macro §14 | MISSING → added | W3.2 (remove from Layer A), W4.5 |
| RS percentile restricted to **within-liquidity-tier** (stops high-beta names reaching the 90th percentile after a 4-day bounce) | blueprint Frontier 1.2 | MISSING → added | W4.5 |
| **Small-N breadth guard**: themes with < 10 members show breadth as `k/n`, and a breadth change counts only if it beats a 1-member step | critique §15A.2 | MISSING → added | W4.6 |
| **Theme early-turn tailwind**: 15D blend so a 60D-negative theme that is turning up isn't zeroed | blueprint IX.3 | MISSING → added | W4.6 |
| **RRG heading × co-coil fusion**: theme in IMPROVING with heading 0–90° plus ≥ 40% of members co-coiling = PRE-ROTATION flag (earliest sector tell) | blueprint IX.3 | MISSING → added | W4.6 |
| Thematic flow score money-weighted (`tw`, `lead`), not median | blueprint I.2 / F2 | IN | W2.2 |
| Legacy `RMV ≤ 15`, `WIB`/`3WTC`, Weinstein stage, `rme100` fused into Layer B pillars (import, not reimplement) | blueprint IX.1–2 | IN (now explicit) | W3.3 |
| Float velocity (5D turnover ÷ est. free float) on EP/IPO | blueprint Frontier 1.3 | MISSING → added (free float ≈ 0.35 × mcap until real float data exists) | W4.5 |
| Cash vs F&O microstructure split | blueprint Frontier 1.5 | IN | W4.4 |
| **AI layer as co-pilot, not parrot**: `catalystForensics` (core beat vs one-off/other-income trap), VLM chart audit (orderly vs ragged base, missed overhead shelves), `crossThemeSympathy` (supply-chain peers), 3-box `bullCase / preMortem / tomorrow's trigger script` | blueprint Frontier 3 | MISSING → added. Depends on advisor credits (xAI 403, Gemini out 2026-10-17) and F3 fix | **W6.5** new; contract designed now, model run at the end (§6) |
| Pre-IPO multiple-compression guard | macro §8A | ledgered 9.5 | W4.3 |


## 10. Edge engine extension (2026-10-26c)

**Controlling design for everything after W3:** `EDGE_ENGINE_DESIGN_2026-10-26.md`.

It adds the following waves:
- **W4a data feeds:** the bhavcopy field extension (`AVG_PRICE`, `NO_OF_TRADES`, `DELIV_QTY`), F&O OI, bulk/block deals, earnings restore, PIT, AMFI, IPO data.
- **W4b analytics:** signed footprint Reactor v2, RS quality, theme lifecycle + seismograph + SILENT_SURGE, the catalyst layer, the SIP list.
- **W4c feature registry** with evidence status, which the engine gates on.
- **W5 live layer:** Dhan morning strike panel, exit alerts.
- **W6 personal layer:** traderlog integration.
- **W7 visuals:** Command screen + drill-downs.

Tests T01–T35 are listed there with pre-registered pass bars. P1 runs first: T31, T01–T10, T12–T14, T17, T21, T33.


## 11. Status 2026-10-26 (afternoon)

- **W3 engine built and validated.** The modules are `web/tools/regime.py`, `snipes.py` and `snipe_ledger.py`, wired into `build_setups`, `build_monitor` and `refresh_all`; 136 tests pass.
  - Production reproduces the independent research script on common trades (1,835 common trades, R difference ≤ 5e-5). Totals: N 2,017 at +0.240R vs the script's 1,930 at +0.242R.
  - Real ledger backfilled from 2025-10-01 to 2026-10-16: 7,338 records.
  - **The live brake is ACTIVE:** the last 40 STRIKE trades average −0.574R, so STRIKE size is ×0.5. STRIKE across all of 2026: N 373, −0.08R [−0.32, +0.21]. The edge is thin or absent this year, and the brake is doing its job.
  - Regime on 10-23 = FLUSH (idx3 −6.13% vs cut −2.34%; breadth 15.3%), so 10-26 = STRIKE day 1.
- **Builder memory:**
  - Peak fell from about 1.05 GB to 0.87 GB, and the output is byte-identical with timestamps masked.
  - The HTML is now written atomically (tmp file + `os.replace`).
  - **Root cause of the 10-26 OOMs was machine-wide:** `explorer.exe` leaked 48 GB of committed memory (system commit 64.8 / 65.1 GB). Explorer has since restarted.
  - A 0-byte `views/staging/today_src_2026-10-23.html` left by the crash would have blocked the rebuild; it was removed after confirming it was 0 bytes.
  - Ops note for the owner: restart Explorer when the system slows.
- **W7:** the UX review and COMMAND spec are in `W7_UX_REVIEW_AND_COMMAND_SPEC_2026-10-26.md`. W7-A (subtract and unify) is in build.
- **Cluster Radar + footprint + alerts:** in build.


---

## 12. CONSOLIDATED BUILD GRAPH v2 — single controlling sequence (2026-10-26, late)

Folds §4 (W0–W8), §9 (snipe revision), §10 (edge-engine waves), `EDGE_ENGINE_DESIGN` §3–§16, and the W7 redesign (`W7_UX_REVIEW_AND_COMMAND_SPEC` §1–§11) into one order. **Tests run last** (owner, 2026-10-26). Status: ✅ done (verified) · 🔄 in build · ⏳ next · ⬜ later.

### Phase A — Foundations (reliability first)
| Node | What | Status |
|---|---|---|
| W0.1 | tree baseline + `.gitignore` | ✅ |
| W0.2 | refresh unblocked: chartforge store per-year, builder memory, 0-byte artifact; OOM root cause = Explorer leak | ✅ (refresh to 10-23 🔄, past the legacy build) |
| W0.5 | funnel baseline (10-16) | ✅ |
| W1.1 | canonical split-guarded ADR, wired | ✅ |
| W2 | F1–F5, F9 bug fixes | ✅ |
| W2.7 | unify the two ADRMAX implementations | ⬜ |

### Phase B — Decision engine
| Node | What | Status |
|---|---|---|
| W3 | regime engine + LP snipes + live ledger + brake | ✅ (replay matches research) |
| W3.6 | edge-stats panel data (drawdown in R, losing streaks, worst 20-trade window, by regime/year) | ⏳ |
| W4a | **data feeds:** bhav fields (`AVG_PRICE`, `NO_OF_TRADES`, `DELIV_QTY`, `LAST_PRICE`) · earnings restore (F7, earningspulse) · NSE/BSE bulk & block deals · announcements incl. board-meeting (results) dates · insider/PIT · F&O bhavcopy OI · IPO identity refresh (F6) · freshness registry | ⏳ (next to spawn) |
| W4b | analytics: **footprint** (Reactor v2) + **Cluster Radar** (lenses, states, alerts) | 🔄 |
| W4b' | RS quality (fresh/spent/borrowed), theme lifecycle extras, catalyst layer, SIP in-play list | ⏳ after W4a |
| W4c | feature registry (PROVEN / PROMISING / UNPROVEN-pooled / UNTESTED) read by the engine and the UI | ⏳ |
| W6.1 | Position Copilot (decline forensics, event clock, HOLD / TRIM / EXIT / RE-ENTER) — Dhan positions | ⬜ (needs W4a, W4b; owner: Dhan only vs + Zerodha CSV) |
| W6.2 | loss-limit governor (day / week / month / account) | ⬜ |
| W6.3 | execution guardrails from the owner's leaks (exit nag, trade cap, re-entry cooldown, size floor) | ⬜ |

### Phase C — Experience (the redesign slots in here, consuming Phase B outputs)
| Node | What | Status |
|---|---|---|
| W7-A | subtract and unify: RegimeClock, TODAY collapse, EP/IPO status chips, LAB menu | 🔄 |
| W7-L | layman layer: plain top lines, hero visuals, one verdict per row (MARKET / EP / IPO) + §10 edge-relevance verdicts on those screens | 🔄 (queued on the same agent) |
| W7-S | design system: Claude-inspired tokens (light/dark), Source Serif 4 + Inter, hex → tokens, lieflat chart grammar | ⏳ (after W7-L, same agent, avoids file conflicts) |
| W7-B | **COMMAND** screen (regime clock + live edge · exits · snipe table · leader-pullback map · radar top-5 · in-play) | ⏳ needs W3 ✅ + W4b + refresh |
| W7-C | STOCK drawer: footprint strip, exact AVWAP rails, decline forensics, fresh/spent tile, badges | ⏳ needs W4b |
| W7-D | RADAR tab: seismograph + lifecycle board + lenses + treemap (anomaly colour) | ⏳ needs W4b |
| W7-E | POSITIONS tab (copilot) | ⬜ needs W6 |
| W7-F | LAB tab: breadth details, EP/IPO research, setup diagnostics, registry, ledger + edge-stats | ⏳ |
| W5 | STRIKE live panel (Dhan: pre-open, ORB, time-normalised rVol, alerts) | ⬜ |

### Phase D — Prove and promote (LAST)
| Node | What | Status |
|---|---|---|
| T-battery | T01–T44 + the **polymorphic edge grid** (`EDGE_ENGINE_DESIGN` §16: conditional cells, shrinkage, walk-forward, holdout, FDR) | ⬜ last |
| Registry update | promote/demote per cell → ACT only for PROVEN cells | ⬜ |
| W8 | cutover, funnel delta vs baseline, ship-grade review (QC · rendered UX · big picture · adoption) | ⬜ |
| Owner patches | §6 list + W7 §11.5 installs + risk profile + loss limits + Telegram on + positions source | ⬜ end |

**Critical path:** refresh ✅ → W4a feeds → W4b' / W4c → W7-B/C/D → W6 → W7-E → Phase D.
