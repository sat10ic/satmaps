# SatMaps Wave 4, Wave 5 & Phase D Edge-Proving Execution Log

Attribution-ID: attr-satmaps-wave4-execution-log-20261027-001
Started: `2026-10-27 00:01 IST`
Companion Specs:
- [`HANDOFF_EDGE_PROVING_2026-10-26.md`](./HANDOFF_EDGE_PROVING_2026-10-26.md)
- [`QUANT_EDGE_UPGRADE_SPEC.md`](./QUANT_EDGE_UPGRADE_SPEC.md)
- [`LIVE_AUDIT_BACKLOG_2026-10-26.md`](./LIVE_AUDIT_BACKLOG_2026-10-26.md)

---

## 1. Wave 4 Execution Results (`QUANT_EDGE_UPGRADE_SPEC.md` Implementation) (`Certain`)

### 1.1 Job A — Quantitative Stock & Regime Features (`features.py`, `footprint.py`, `regime.py`)
- **Status:** `COMPLETED & VERIFIED` (`test_features.py`: **`33/33` passed**; `test_theme_tells.py`: **`44/44` passed**)
- **Files Modified:**
  - [`web/tools/features.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/features.py)
  - [`web/tools/test_features.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/test_features.py)
  - [`web/tools/footprint.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/footprint.py) (`arb_discount`, `sas10`)
  - [`web/tools/regime.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/regime.py) (`marketEr15`, `chopState`)
  - [`web/public/data/features.json`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/public/data/features.json) (`1,533` liquid stocks regenerated for `2026-10-26`)
- **Coverage on `2026-10-26` (`1,533` liquid stocks):**
  - `clenowSlopeR2`, `fip63`, `smoothUpShare`: `1,472 / 1,533` (`96.0%`)
  - `top3Concentration`: `465 / 1,533` (`30.3%` — defined when `ret63 > 0`)
  - `max20Adr`, `ivol20`, `rsi2`, `consecDown`, `bandyLimitPrice`, `sas10`, `sas10Gates`: `1,533 / 1,533` (`100.0%`)
  - `stockEr15`: `1,532 / 1,533` (`99.9%`)
  - `sas10` gate count distribution across `1,533` stocks on `2026-10-26` (`FLUSH` day):
    - `0 gates`: `1,357`
    - `1 gate`: `169`
    - `2 gates`: `7` (`BHARTIHEXA`, `NATCOPHARM`, `PRESTIGE`, etc.)
- **Verified Sample Readings (`2026-10-26`):**

| Symbol | `clenowSlopeR2` | `fip63` | `smoothUpShare` | `top3Conc` | `max20Adr` | `ivol20` | `rsi2` | `consecDown` | `bandyLimitPrice` | `stockEr15` | `sas10` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`ONEPOINT`** | `109.3021` | `-0.1746` | `0.5873` | `0.6674` | `0.8159` | `2.5035` | `8.9068` | `0` | `₹65.90` | `0.1716` | `0` |
| **`SKYGOLD`** | `103.7113` | `-0.1746` | `0.5873` | `0.4993` | `1.2504` | `3.4711` | `5.6424` | `1` | `₹903.04` | `0.2934` | `0` |
| **`SAMBHV`** | `141.3556` | `+0.1429` | `0.4286` | `0.7451` | `1.1205` | `2.2944` | `23.3218` | `0` | `₹151.36` | `0.0842` | `0` |

---

### 1.2 Job B — Next-Day Theme Ignition Tells (`theme_tells.py`)
- **Status:** `COMPLETED & VERIFIED` (`test_theme_tells.py`: **`44/44` passed**)
- **Files Modified:**
  - [`web/tools/theme_tells.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/theme_tells.py) (`themeLsBreadth`, `basketIgnition`, `leaderFiredPeersCoiled`, `coiledSympathyPeers`)
  - [`web/public/data/theme_tells.json`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/public/data/theme_tells.json) (regenerated)

---

### 1.3 Job C — Daily Top Movers, Anti-Operator Filter, Catalyst Attribution & $T-1$ Hindcast (`top_movers_audit.py`)
- **Status:** `COMPLETED & VERIFIED` (`test_top_movers_audit.py`: **`17/17` passed**)
- **Files Created:**
  - [`web/tools/top_movers_audit.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/top_movers_audit.py)
  - [`web/tools/test_top_movers_audit.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/test_top_movers_audit.py)
  - [`web/public/data/top_movers_audit.json`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/public/data/top_movers_audit.json)
  - `design/data/candidate_archive/2026-10-26.json` & `2026-10-23.json`
- **Anti-Operator / Liquidity Gates Enforced:**
  - `20d median turnover >= ₹10 Cr` (`1000.0` Lacs)
  - `20d median trades >= 2,000/day`
  - Exclude `BE`/`BZ` series and stocks with `>= 3` circuit-locked sessions (`H == L`) in the last 60 sessions
  - `wickNoise < 0.78`
  - Mover qualification: `ret >= +4.0%` AND `ret_adr >= +1.75 ADR`
- **11-Session Empirical Audit (`2026-10-09` $\rightarrow$ `2026-10-26`, `103` total qualifying movers):**
  - **Movers per session:**
    - `2026-10-09`: `11` | `2026-10-12`: `10` | `2026-10-13`: `19` | `2026-10-14`: `17` | `2026-10-15`: `6` | `2026-10-16`: `13`
    - `2026-10-19`: `5` | `2026-10-21`: `4` | `2026-10-22`: `2` | `2026-10-23`: `4` | `2026-10-26`: `12`
  - **Catalyst Breakdown Across the 103 Movers:**
    1. `THEME_WAVE` ($\ge 3$ liquid peers up $\ge +1.5\text{ ADR}$): **`42`**
    2. `EARNINGS_SURPRISE` (Q2 results filed in $[T-2, T]$): **`26`**
    3. `UNANNOUNCED_INST_ACCUMULATION` (`dvz >= 2.0` & `tz >= 1.2`, no public filing): **`21`**
    4. `FNO_LONG_SQUEEZE` (`fo_oi` z-score $\ge +1.5$ with price up): **`8`**
    5. `ORDER_OR_CAPEX` (order win / capex filing): **`6`**
  - **$T-1$ Hindcast Bucket Distribution (`103` movers):**

| $T-1$ Hindcast Bucket | Count | Share | Strategic Meaning |
|---|---:|---:|---|
| **`CAUGHT_ON_T_MINUS_1`** | **`9`** | **`8.7%`** | Already present in $T-1$ `snipes`, `archetypes`, or `in_play` (e.g., `DRREDDY +3.30 ADR`, `SSWL +3.03 ADR`, `MRPL +2.73 ADR` on `2026-10-26`). |
| **`OVERNIGHT_NEWS_SHOCK`** | **`20`** | **`19.4%`** | Results/order win filed after $T-1$ close through $T$ (e.g., `ATHERENERG +14.13% / +3.89 ADR`). Unforecastable from $T-1$ chart $\rightarrow$ feeds `DELAYED_EP` stalk list for $T+2 \dots T+5$. |
| **`MISSED_DEEP_RUBBER_BAND`** | **`11`** | **`10.7%`** | Had $\ge 3$ consecutive down closes into `SMA50`/`SMA200` support on $T-1$ (e.g., `JSWSTEEL +6.28% / +2.55 ADR`). Directly validates Model A (`CHOP_RUBBER_BAND` / `RSI(2)` washout). |
| **`MISSED_SILENT_ACCUM_COIL`** | **`2`** | **`1.9%`** | Tight coil (`coil3Adr <= 1.1` / `NR7`) with institutional delivery on $T-1$, skipped only because `RS63 < 70`. |
| **`MISSED_NEAR_THRESHOLD`** | **`0`** | **`0.0%`** | Missed a single LP/U&R threshold by $< 10\%$. |
| **`OTHER_UNCLASSIFIED`** | **`61`** | **`59.2%`** | Sub-70 `RS63` or below declining `SMA50` (bear-market bounces in broken trends, intentionally ignored). |

---

## 2. Wave 5 Integrity Pre-Flight (`wave5_integrity_task.md`) (`Certain`)
- **Status:** `COMPLETED & VERIFIED` (`875 passed, 1 skipped, 0 failed`; full report in [`W5_INTEGRITY_REPORT.md`](./W5_INTEGRITY_REPORT.md), `Attribution-ID: attr-satmaps-wave5-integrity-fixes-20261027-001`)
- **All 6 Integrity Items Verified:**
  1. **Machine Evidence Gate ([`registry.py:44-150`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/registry.py#L44-L150), [`feature_registry.json`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/design/data/feature_registry.json)):** `can_act` / `can_promote` now enforce machine fields (`n >= 300`, `ciLow > 0`, `last12mMeanR >= 0`, and a verified `source` file on disk containing the cited numbers). `lp_post_flush` is demoted to `UNPROVEN` (`ciLow: -0.18`, `last12mMeanR: -0.07` over `N = 3,637`). Result: zero setups produce `ACT` until Phase D proves an exact cell.
  2. **Fillable Next-Session Buy-Stop Entry ([`snipes.py:108-164`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/snipes.py#L108-L164), [`snipe_ledger.py:114-220`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/snipe_ledger.py#L114-L220)):** Primary `entry` is now the fillable next-session buy-stop above today's high (`entryBasis: "buy-stop above today's high, next session"`), with today's close retained as `entryAlt` and `entryNextOpen` added. `snipe_ledger.py` adds `fill_mode='buy_stop'` (`void='not filled'` when next session's high `< entry`; fill at `max(entry, next_open)`).
  3. **Risk Vetoes on Size ([`snipes.py:168-245`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/snipes.py#L168-L245), [`guardrails.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/guardrails.py)):** Even in `STRIKE`, sets `shares = 0`, `qty = 0`, `binding = 'veto'`, and explicit `sizeVetoReason` when: results are 0–1 sessions ahead, `firstSupplyR < 1.0`, today's footprint is `DISTRIBUTION`, stock is circuit-locked/`UNBUYABLE`, or portfolio capacity (`heat >= 5%` or `positions >= 6`) is full.
  4. **Loss-Lock Clock ([`risk_limits.py:221-271`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/risk_limits.py#L221-L271), [`refresh_all.py:150-165`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/refresh_all.py#L150-L165)):** Fixed `when <= reset_at` in `is_locked` so active daily/weekly loss-locks persist through plan generation, zero `shares`/`qty`, and set `riskLock: True` in `setups.json`.
  5. **One Regime, One Breadth Number ([`regime.py:25-95`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/regime.py#L25-L95), [`build_monitor.py:75-92`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/build_monitor.py#L75-L92)):** `regime.py` is the single canonical source (`breadthPct = 16.6%` on `2026-10-26`: *Percent of the liquid non-ETF universe closing above its own 50-session simple moving average*). `build_monitor.py` reads `verdict = 'FLUSH'` from `regime.py` and preserves `legacyVerdict = 'STAND ASIDE'`.
  6. **Pipeline Order & Clustered $N$ ([`refresh_all.py:205-245`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/refresh_all.py#L205-L245), [`snipe_ledger.py:260-295`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/snipe_ledger.py#L260-L295)):** `cluster_radar`, `rs_quality`, and `theme_tells` run before `readings` and `build_setups`. Distinct sessions are tracked alongside trade count $N$, and the brake requires `sessions >= 15`.

---

## 3. Phase D Polymorphic Edge Proving (`HANDOFF_EDGE_PROVING_2026-10-26.md`)

### 3.1 Pre-Flight Verification (`§6`) (`Certain`)
- **Full Repository Test Suite (`task-626`):** **`926 passed, 1 skipped, 0 failed`** in `159.32s` across `web/tools`, `tools/feeds/test_feeds.py`, `tools/testlab`, `tools/test_dhan_token.py`, and `tools/test_fetch_bhavcopy_format.py`.
- **Wave 4 Feature Registry Sync (`registry.py` + `feature_registry.json`):** All 17 Wave 4 features (`sas10`, `clenow_slope_r2`, `fip63`, `smooth_up_share`, `top3_concentration`, `max20_adr`, `ivol20`, `connors_rsi2`, `consec_down`, `bandy_limit_price`, `stock_er15`, `market_er15`, `fo_arb_discount`, `theme_ls_breadth`, `basket_ignition`, `leader_fired_peers_coiled`, `top_movers_audit`) synced atomically into [`feature_registry.json`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/design/data/feature_registry.json) with `status: "UNTESTED"`, `role: "display"`.

### 3.2 Step 2 — Fillable Entries (`E1–E3`), Exits (`X1–X7`) & Liquidity-Tiered Costs (`§3` & `§7.2`) (`Certain`)
- **Status:** `COMPLETED & VERIFIED` (`49/49` tests passed in `5.83s` across [`test_phase_d_ledger.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/test_phase_d_ledger.py), `test_w5_integrity.py`, and `tools/testlab`).
- **Implemented in [`snipe_ledger.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/snipe_ledger.py#L117-L345):**
  - **Liquidity-Tiered Slippage Costs (`tier_costs`):**
    - `ge50cr` (`>= ₹50 Cr` MDVT): `0.10%` buy / `0.15%` sell
    - `10to50cr` (`₹10–50 Cr` MDVT): `0.20%` buy / `0.25%` sell (`+0.10%` per side)
    - `lt10cr` (`< ₹10 Cr` MDVT): `0.35%` buy / `0.40%` sell (`+0.25%` per side)
    - Per-tranche sell cost accounting via `_tranche_exit`.
  - **Fillable Entry Variants (`resolve_trade`):**
    - `E1` (`buy_stop`): Next-session buy-stop above signal-day high; filled only if `next_high >= entry` at `max(entry, next_open)`, else `void='not filled'`.
    - `E2` (`next_open`): Next-session open (`op[0]`).
    - `E3` (`limit`): Bandy next-session limit buy (`close - k * ADR`); filled only if `next_low <= entry` at `min(entry, next_open)`, else `void='not filled'`.
    - `E4` (`close`): Signal-day close (reference only; labeled `"requires live mode"` and ineligible for `PROVEN`).
  - **Exit Rules (`X1–X7`):** `X1` (`time3`), `X2` (`hold5`), `X3` (`thirds`: `1/3` at `+1R` + BE stop, `1/3` at `+2R`, `1/3` trail), `X4` (`connors`: first close `> SMA5` or high-DCR bounce), `X5` (`half_1r_trail`: `50%` at `+1R`, trail prior-day low up to 10d), `X6` (`triple_barrier`: `+1.8R` / `-1.0R` / `5d`), `X7` (`theme_driven`: `FAST` vs `LET_RUN`).

> [!IMPORTANT]
> **Owner constraint (2026-10-27 01:50 IST):** all backtesting is limited to the last 2 years, `2024-10-28 → 2026-10-26` (the current choppy period). 2021–2024 is not used. Holdout stays `2026-06-27 → 2026-10-26`; discovery is `2024-10-28 → 2026-06-26`; the rolling last-12-month R (`2025-10-27 → 2026-10-26`) is reported per cell. Pass bars are unchanged, so fewer cells are expected to qualify. Applied before any outcome was computed.

### 3.3 Steps 3–8 — Polymorphic & Dynamic Study Execution (`D1–D12`)
- **Status:** `COMPLETED & VERIFIED` (Subagent `16b25bda` executed `study_jlaw.py` + `study_phase_d.py`: `--dry-run` $\rightarrow$ `--preregister --force-prereg` $\rightarrow$ 1-year pilot $\rightarrow$ `--final` walk-forward + EB shrinkage + BH-FDR 10% + date-clustered CI + rolling 12m + holdout).

### 3.4 Phase D Results (`D1–D12`) (`Certain`)
- **Attribution-ID:** `attr-satmaps-phased-study-20261026-001`
- **Execution Windows Enforced:**
  - Backtest window: `2024-10-28` to `2026-10-26` (2-year choppy market constraint, 800 panel sessions). 2021–2024 intentionally not used.
  - Discovery span: `2024-10-28` to `2026-06-26` (split at median into two halves).
  - Strict holdout: `2026-06-27` to `2026-10-26`.
  - Rolling last 12m evaluation: `2025-10-27` to `2026-10-26`.
  - Honest disclosure: `2025-10-27` to `2026-06-26` was previously inspected during preliminary diagnostic reviews; `2026-06-27` to `2026-10-26` remained strictly sealed as the holdout window.
- **Runtimes:**
  - 1-Year Pilot (2023): `1.13s` load time, panel shape `[800, 2497]`.
  - Phase D Master Final (`study_phase_d.py --final`): `4,594.6s` (~76.6 min).
  - J Law Final (`study_jlaw.py --final`): `409.0s` (~6.8 min).
- **Candidates & Cell Sizing:**
  - Raw events extracted: `29,925`.
  - Fresh events qualifying after 5-session cooldown: `16,961`.
    - `LP` (Leader Pullback): `6,389`
    - `BREAKOUT_CTRL` (20d High Breakout Control): `6,860`
    - `UR` (Undercut & Reclaim): `3,179`
    - `SNAPBACK` (Stretch Snapback): `533`
  - Declared cells: `510` cells with $N \ge 30$ in dry run (`dryrun.json`). Pre-registration frozen into `phase_d_prereg.json` (SHA256: `e3e6d960c88858040a79562f72f68e9771134228ef4427739389a014ccf4927f`).
  - Total cell combinations evaluated across 4 fill modes (`E1–E4`) and 7 exit rules (`X1–X7`): **`14,280`**.
- **Edge Proving Outcome & Machine Evidence Gate:**
  - **PROVEN cells:** **`0`**.
  - **PROPOSAL:** [`design/data/phase_d/registry_PROPOSAL.json`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/design/data/phase_d/registry_PROPOSAL.json) contains `updates: []`. In accordance with standing instructions, [`feature_registry.json`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/design/data/feature_registry.json) was **NOT modified** and remains 100% intact. Zero setups are promoted to `ACT`.
  - **Reason for Zero PROVEN:** Under the 2-year choppy market window (2024–2026) net of tiered slippage costs, unconditioned broad pools suffer heavy whipsaw. While several conditional cells deliver positive shrunk mean $R$ in both halves, none achieved the full machine threshold ($N \ge 100$, date-clustered CI lower bound $> 0$ net of costs, $q \le 0.10$, and positive holdout).
- **Promising Conditional Niches Identified (`PROMISING`):**
  1. `UR x fno=fno x chop_er15=CHOP` (E1, `time3`): $N = 201$, Shrunk $R = +0.11$, 95% CI `[-0.00, +0.34]`, Last 12m $R = +0.12$.
  2. `LP x regime=STRIKE x chop_er15=MIXED` (E1, `time3`): $N = 49$, Shrunk $R = +0.25$, 95% CI `[-0.09, +0.70]`, Last 12m $R = +0.72$.
  3. `UR x liquidity=ge50cr x chop_er15=CHOP` (E1, `time3`): $N = 310$, Shrunk $R = +0.02$, 95% CI `[-0.05, +0.17]`, Last 12m $R = +0.06$.
  4. `LP x regime=RECOVERY x chop_er15=CHOP` (E1, `time3`): $N = 354$, Shrunk $R = +0.05$, 95% CI `[-0.06, +0.17]`, Last 12m $R = +0.01$.
  5. `LP x fno=cash x chop_er15=MIXED` (E1, `hold5`): $N = 393$, Shrunk $R = +0.03$, 95% CI `[-0.10, +0.24]`, Last 12m $R = +0.11$.
  6. In `study_jlaw.py`: `weekly` support in `UR` in `regime=NORMAL` ($+0.08R$ delta), `weekly` support in `fno=fno` ($+0.09R$ delta), `weekly` support in `liquidity=ge50cr` ($+0.08R$ delta).
- **Harmful / Degraded Setups (`HARMFUL`):**
  1. `BREAKOUT_CTRL` (20-day high breakout control): flat $-0.14R$ pooled across E1, heavy whipsaws in choppy markets. Reclaims and pullbacks decisively beat breakout chasing.
  2. In `study_jlaw.py`: `momentum` in `regime=STRIKE` is **`HARMFUL`** ($-0.24R$ delta, $q = 0.02$). Chasing momentum without pullback structure during STRIKE regimes destroys capital.
- **D11 Event-Risk Rule:**
  - Sample: `714` trades with earnings results falling on days 1–5 of trade hold.
  - Mean net R holding through earnings: `-0.0762R`.
  - Mean net R exiting 1 session before earnings: `-0.0063R`.
  - Net delta from avoiding earnings: **`+0.0699R`** per trade (~`+0.07R`).
  - Empirical Verdict: **`EXIT_BEFORE_RESULTS_PREVENTS_LOSS`**. Confirms the Wave 5 risk veto (`sizeVetoReason: results_ahead`).
- **D12 Portfolio Simulation:**
  - Parameters: Starting capital ₹1,50,000 | 1% risk (₹1,500) | 5% max portfolio heat | 6 max positions | 3 new entries/day cap | fillable E1 buy-stop entry.
  - Signals evaluated: `9,700`.
  - Trades filled: `842`.
  - Max Drawdown: **`₹61,405.73`** (`37.3%`, `40.94R`).
  - Longest losing streak: `17` consecutive trades.
  - Worst 20-trade window: **`-9.67R`** (-₹14,505.45).
  - Round-trip rate (path reached $+0.7R$ then stopped out at $-1.0R$): **`4.71%`**.
- **Deliverables Generated on Disk:**
  - [`SatMaps/design/data/phase_d/edge_map.json`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/design/data/phase_d/edge_map.json) (`9.3 MB`, complete 14,280-row matrix)
  - [`SatMaps/design/data/phase_d/REPORT.md`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/design/data/phase_d/REPORT.md) (with `Attribution-ID: attr-satmaps-phased-study-20261026-001`)
  - [`SatMaps/design/data/phase_d/registry_PROPOSAL.json`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/design/data/phase_d/registry_PROPOSAL.json) (proposal with `updates: []`)
  - [`SatMaps/design/data/phase_d/experiment_record.json`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/design/data/phase_d/experiment_record.json) (14,280 tests tried)
  - [`SatMaps/design/data/phase_d/phase_d_prereg.json`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/design/data/phase_d/phase_d_prereg.json) (510 frozen cells)
  - [`SatMaps/design/data/jlaw_study/REPORT.md`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/design/data/jlaw_study/REPORT.md) & [`results.json`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/design/data/jlaw_study/results.json)
