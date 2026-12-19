# Rev 2.4 + FII Institutional Integration Ledger (2026-12-19)

- **Branch:** `feat/rev24-fii-integration-plan` (branched from `ccr-4138f02b-agagxt` at `78cb788d`)
- **Frozen source spec:** `SatMaps/design/SATMAPS_SPEC_2026_12_LLM_REV24.md` (Document ID `SATMAPS-SPEC-2026.12-LLM`, Rev 2.4)
- **Machine-readable graph:** `SatMaps/design/integration_graph_2026_12.json` (**schema v3**, `satmaps-master-consolidation-2026-12` — 65 build-loop nodes across L0–L5 + CUT, linked to `build_graph_v2.json` via `v2_node_ref`, integer priority)
- **Master consolidation blueprint:** `SatMaps/design/MASTER_CONSOLIDATION_PLAN_2026-12-19.md` (includes 14 live `BUG-*`, `INT-*`, `MRG-*`, `IMP-*`, tiered `REM-*`, `ADD-*`, and `OD-1..OD-7` owner gates)
- **External audit reference:** `x:\AI\satmaps_external_repo_audit.md` (72 repos audited; 47 recommended mirrored in `x:\AI\satmaps-reference-repos\`)
- **Status taxonomy:** `BUILT` | `PARTIAL` | `MISSING` | `CONFLICT` | `DEFER` | `REJECTED`

## 0. Binding Rulings & Reconciliation Against `78cb788d` (45 Daily Studies)

1. **Daily-bar veto vs. new-data rule (`DAILY_DATA_STUDIES_REPORT_2026-11-22.md` §6):**
   - 45 studies on 15y NSE daily bars showed short-horizon daily setups/checklists/ML composites did **not** beat equal-weight holding after cost (`#1–#24`, `#27`, `#32–#35`, `#37`, `#40–#44`).
   - **Surviving rule (`#45` Edge Hunt F3):** Slow strength rule (top 15 liquid 12-1 momentum, monthly rebalance, exit outside top 30, no stop) -> **+23.1%/yr after Indian tax & Rs 10k-ticket costs vs. +9.7%** (worst drawdown `-56.9%`; continuity unsettled on 3 of 13 renamed joins).
   - **Open institutional lead (`#31`):** *Footprint before a named institutional deal* showed a **1.53x lift**. Reopening research is justified **only with new data** (named-buyer/FII flows, intraday bars, results, symbol-change list).
   - **Implication:** **Track B (FII/institutional flows)** and **Spine 1 data integrity** (`nse-symbolchange.csv`, `cost_r`, PIT lineage) are the highest-leverage build items. Standalone MTO delivery stays demoted to confirmation/veto only (never an entry trigger).
2. **12-route preservation (`feedback-edge-engine-over-ui-polish.md`):**
   - Do **not** collapse or delete any existing hash-routed screen (`#desk`, `#tonight`, `#market`, `#command`, `#today`, `#map`, `#radar`, `#flow`, `#ep`, `#ipo`, `#setups`, `#holdings`, `#lab`, plus `#journal` added in `c4ef1336`).
   - `TODAY / CANDIDATES / POSITIONS` ships as the default `DESK` overlay + `Simple / Quant` toggle (`humanize.ts`).
3. **Cloud vs. Local split (`CLAUDE.md`):**
   - `SatMaps/web/src`, `SatMaps/design`, and pure Python tests on shipped payloads run anywhere.
   - `refresh_all.py`, scrapers, feed builders, and `~20 GB` local history/DuckDB run on the owner's canonical local machine.
4. **License hygiene (corrected 2026-12-19):**
   - `AGPL-3.0` (**clean-room math only**): `YoungCan-Wang/WyckoffTradingAgent`, `prateekladha/rockstar-radar`.
   - `NO_LICENSE_FILE` (All Rights Reserved by default — **clean-room concepts/math only**): `randan96mk/bananapatterns`, `dj2828404/mymarketdashboard`, `Anar-kali/liquidity-radar`, `purntripathi-cmd/HNI-Institutional-Investor-Trend`, `siddham-jain/alpha`, `sanjay-mech/nse-screener`, `cbzhang86/stock-picker`, `haridutt12/indian-stock-screener`, `RL-MLDM/alphagen`.
   - `POLYFORM_NC_NONCOMM`: `ReaperOAK/survivorship-free-backtester`, `rancy777/quantdash-ai-stock`.
   - `MODIFIED_MIT_ATTR` (**mandatory attribution incl. `.npz` weights**): `RohitSwami33/nse-alpha-rl`.
   - `APACHE_2` / `MIT`: `Kaustubh-Rathi/nse-alpha-lab`, `xang1234/stock-screener`, `simonlin1212/vibe-astock`, `myhhub/stock`, `atomicpillar/tuned-in-markets`, `heysanjeevv/market-intelligence-terminal`.

---

## Track A — Rev 2.4 Unified Architecture Spec (`SATMAPS-SPEC-2026.12-LLM`)

| ID | Node | Item | Status | Target File(s) / Anchor on `78cb788d` | Study / Evidence | Acceptance Check |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `REV24-01` | `SPINE1_LINEAGE` | Dated `(isin, effective_from, effective_to)` identity lineage from official `nse-symbolchange.csv` + fail-closed `DATA_GAP` | `MISSING` | `SatMaps/tools/feeds/`, `SatMaps/tools/research/edge_hunt_f3_isin_tax.py` | `#45` F3 (3/13 renamed joins wrong by name) | Resolves all 13 F3 renamed holdings deterministically; flags unmapped reuse |
| `REV24-02` | `SPINE1_COST_R` | Ticket-size parameterized Indian statutory + DP + slippage `cost_r` gate (`<= 0.15R` delivery; `0.625%–1.025%` retail) | `PARTIAL` | `SatMaps/tools/research/indian_tax_ledger.py` (exists for F3); `SatMaps/web/tools/risk_limits.py` | `#45` F3 | Paise-rounded `Decimal` test matches F3 costs; blocks delivery cards with `cost_r > 0.15R` |
| `REV24-03` | `SPINE1_CAUSALITY` | Automated `prefix-invariance` CI test + 60d unadjusted split guard (`O_t/C_{t-1} <= 0.65` or `>= 1.55`) | `MISSING` | `SatMaps/web/tools/` + `pytest` | Rev 2.4 §2.1 | Truncating panel at `T` yields bit-identical features at `T` |
| `REV24-04` | `SPINE1_CAS` | Aug 2026 NSE CAS clock split (`15:15` F&O vs `15:30` non-F&O) across bar/VWAP/`ToD_RVOL` engines | `PARTIAL` | `SatMaps/web/tools/presence.py:20` (masks F&O `LS` from `2026-08-03`) | Owner CAS rule | Intraday gate & `ToD_RVOL` branch explicitly on `is_fno` |
| `REV24-05` | `SPINE3_FTR` | Strictly causal `FTR_10` (`[T-14, T-5]`) & `FTR_3` (`[T-12, T-3]`) resolved cohorts (excludes right-censored bars) | `MISSING` | `SatMaps/web/tools/market_state.py` | Rev 2.4 §2.3 fencepost fix | `prefix-invariance` passes; denominator excludes `T-4..T-1` |
| `REV24-06` | `SPINE3_WATERFALL` | Exhaustive 3-state waterfall (`BROAD_LIQUIDATION` / `THRUST_EXPANSION` / `NARROW_ROTATION`) keeping two-tier JSON contract | `PARTIAL` | `SatMaps/web/tools/market_state.py` | `#39, #40` (lead, never veto) | No undefined dead-zones; backward-compatible with `market_state.json` |
| `REV24-07` | `SPINE3_EMOTION` | Circuit-break emotion (`rej`, `seal_rate_pct`, `brokenRepairRate`, `aKillCount`) + Index-Masking Divergence flag | `MISSING` | `SatMaps/web/tools/market_state.py` | Rev 2.4 §2.3 | All 4 metrics emitted with null-safe fallbacks on missing intraday feed |
| `REV24-08` | `SPINE4_WEIGHT_CEDE` | Replace neutral `0.5` fill for uncovered base sub-features with active-weight ceding (re-normalize to `1.0`) | `MISSING` | `SatMaps/web/tools/funnel_graded.py:14` | Rev 2.4 §2.4, §9.4 | Uncovered features drop out of denominator; `DATA_GAP` never prints `50` |
| `REV24-09` | `SPINE4_HOSTILE_LAB` | `t_days >= 2.0`, `n >= 20`, `unique_signal_days >= 15`, 1:1 momentum-matched pairwise swap, `net_without_best3 > 0`, `after_pct` | `PARTIAL` | `SatMaps/tools/testlab/`, `SatMaps/tools/research/` | `#1–#45` hygiene | Reusable validator in `tools/testlab/` runnable on any candidate lane |
| `REV24-10` | `BOOK1_CYQ` | Delivery-weighted CYQ (`benefit_part`, `conc_70`, `conc_90`) with discrete mass conservation (`sum = 1.0`) & PIT `FreeFloatShares` | `MISSING` | `SatMaps/web/tools/funnel_graded.py` + Stock Card rail | Rev 2.4 §3.1 | `sum(C_t) == 1.0 ± 1e-9` including locked-circuit (`H==L`) bars |
| `REV24-11` | `BOOK2_SIP3D` | `SIP_3D_BOOK` offline/intraday gate: `09:30–15:07` windows, `15:08–15:10` hold/scratch rule, 1x cash, 3-arm ablation | `PARTIAL` | `SatMaps/design/INTRADAY_GATE_SPEC_ADAPTED_2026-11-23.md` (Phase 1 offline built) | Rev 2.4 §4 + 23 Nov Phase 1 | Extends Phase 1 offline replay with Window 3 calibrated `15:08` rule |
| `REV24-12` | `UX_OVERLAY_HUMANIZE` | `TODAY / CANDIDATES / POSITIONS` default `DESK` overlay + `Simple / Quant` toggle (`humanize.ts`), keeping all 12+1 routes | `CONFLICT` (resolved) | `SatMaps/web/src/lib/routes.ts`, `SatMaps/web/src/views/desk/` | 2026-11-01 owner rule | Zero routes removed; `vitest` + `tsc --noEmit` green; `<=180` words/face |
| `REV24-13` | `CORE_F3_SLEEVE` | Core Monthly Sleeve (`Edge Hunt F3`) + live `entry_slippage_atr` logging + `PLAN_ROOM_AND_MAX_FILL` link to `#journal` | `PARTIAL` | `SatMaps/web/src/views/journal/`, `SatMaps/web/src/views/steps/` | `#45` F3 (`+23.1% vs +9.7%`) | `journal` pre-fills max fill from plan step; `entry_slippage_atr` logged |
| `REV24-14` | `HARD_CUT_RL` | Exclude `alphagen` PPO / `QuantGPT` / `GRPO` / `LambdaMART` / DTW & overlapping pattern zoo from production | `REJECTED` | Production `web/tools/` | Rev 2.4 §5.2 | Documented cut; zero RL/pattern-zoo dependencies added to nightly |

---

## Track B — Verified FII & Institutional-Presence Gaps (Anchor: Study `#31`, 1.53x Lift Lead)

Every feed below **already sits on disk** in `SatMaps/design/data/feeds/` as of `78cb788d` (no diffs since `37c0be6`).

| ID | Node | Gap Verified on `78cb788d` | Status | Target File(s) & Feed Size | Reference Source | Acceptance Check |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `FII-01` | `FII_NSDL_PROVENANCE` | `flow.py:36-37,57` says quarterly **`nsdl_fpi.jsonl` (sector holding)** is absent; meanwhile `fpi_investment.jsonl` (`2.86 MB`, daily NSDL equity flow since 2010 — **different grain!**) sits unwired to live `flow.py`. Do **not** splice with `fiidii_cash.jsonl` (`3.2 KB`). | `MISSING` | `SatMaps/web/tools/flow.py:57`, `market_state.py`, `design/data/feeds/fpi_investment.jsonl` | Rev 2.4 §10.1 | Emits separate `nsdl_fpi_cash` series tagged `source_kind: NSDL_FPI_EQUITY_STOCK_EXCHANGE` + `reporting_date` lag; keeps `fpi_rotation` honest (`None`) until quarterly sector holding exists |
| `FII-02` | `FII_PARTICIPANT_OI` | `decision_strip.py:162-178` reads only `future_index_long / (long + short)` from `participant_oi.jsonl` (`13.84 MB`). Ignores `future_stock`, **heuristic `NPAH`** (`mymarketdashboard/docs/index.html:L2023-2025`, `0.8/0.3` untested weights — NOT in `update_oi.py`!), `fao_participant_vol`, and `fii_stats` per-index (`MIDCPNIFTY` vs `NIFTY` vs `BANKNIFTY`). | `MISSING` | `SatMaps/web/tools/decision_strip.py:162-178`, `market_state.py`, `design/data/feeds/participant_oi.jsonl` | `mymarketdashboard/docs/index.html:L2023-2025` + `scripts/update_oi.py` | Emits `fii_stock_fut_net`, `fii_npah_exposure` (`basis: heuristic_0.8_0.3`), and `midcp_vs_nifty_fii_spread` (null-safe when `fii_stats` absent) |
| `FII-03` | `FII_DEALS_HYGIENE` | `tools/feeds/deals.py:198` checks `round_trip` only on exact `(date, symbol, client, kind)`. Missing cross-file `BULK+BLOCK` dedup, ratio prop-netting (`|B-S|/(B+S) < 0.50`), `±25%` off-market/ESOP filter, 90d salami-slice aggregation. | `PARTIAL` | `SatMaps/tools/feeds/deals.py:198`, `design/data/feeds/deals.jsonl` (`11.77 MB`) | `bananapatterns:holders.py`, `HNI-Trend`, `liquidity-radar` | Synthetic tests catch cross-file dupes, Graviton-style HFT churn (`DATAPATTNS`), `>25%` off-market prints, and 90d salami-slicing |
| `FII-04` | `FII_CLIENT_MAP` | `tools/feeds/client_map.json:1-12` leaves **AIFs, PMS, and family offices as `UNKNOWN`**. | `PARTIAL` | `SatMaps/tools/feeds/client_map.json:1-12` | Rev 2.4 §10.1 | Adds explicit `AIF`, `PMS`, `FAMILY_OFFICE` rules (no silent mis-tagging; unmatched stay `UNKNOWN`) |
| `FII-05` | `FII_SAST_SHORT_WIRE` | `sast.jsonl` (`5.37 MB`) & `deals_short.jsonl` (`13.07 MB`) are **not** surfaced in `presence.py` or `in_play.py`. | `MISSING` | `SatMaps/web/tools/presence.py`, `SatMaps/web/tools/in_play.py` | Rev 2.4 §10.1 | Adds PIT `sast_net_90d` and `short_cover_flag` fields additively without altering existing keys |
| `FII-06` | `FII_SHAREHOLDING_FLOAT` | `shareholding.jsonl` (`5.22 MB`, XBRL) feeds only text label `L5` (`funnel_graded.py:451` / `SHARE_TREND_PP = 0.25`) — not PIT `FreeFloatShares` for CYQ or `Float %` UI chip. | `PARTIAL` | `SatMaps/web/tools/funnel_graded.py:61`, `presence.py`, `design/data/feeds/shareholding.jsonl` | Rev 2.4 §3.1, §10.1 | Emits PIT `free_float_shares` + `free_float_pct` per symbol; `DATA_GAP` fallback when historical XBRL missing |
| `FII-07` | `FII_FO_OPT_CROWDING` | Weekly stock-option put-heavy vs. call-heavy volume ratio on F&O names not tested (`+0.46%/wk`, `t=3.08` OOS in source). | `DEFER` | `SatMaps/tools/research/` (`LAB` only) | `Arnav8452/nse-retail-edge-research` | Pre-register in `LAB` before running on `fo_oi.jsonl` (`8.73 MB`) |

---

## Track C — Dec 14–16 Live Screenshot Upgrades

| ID | Node | Upgrade | Status | Target File(s) | Screenshot Source | Acceptance Check |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `UI-01` | `UI_FUT_BREADTH` | Futures-calibrated breadth: `U2/D2` (±2% daily) & `W8/D8` (±8% weekly) alongside Cash `U4-v/D4-v` + `W20/Dw20` | `MISSING` | `SatMaps/web/tools/market_state.py`, `web/src/views/market/` | Market Monitor `CASH · ATLAS` vs `FUTURES · FC SA` (Dec 7–14) | Both Cash & Futures rows emitted in payload + rendered side-by-side |
| `UI-02` | `UI_DELTA_MR20` | `ΔMr20` 5-day velocity pill strip + `Down >2 pts streak: x/3d` beside `StateRibbon` | `MISSING` | `SatMaps/web/tools/market_state.py`, `web/src/views/desk/` | `T3A - Cash Equity` (Dec 16 EOD) | 5d delta array + streak count match recomputation from `Mr20` history |
| `UI-03` | `UI_MA_STACK_BREADTH` | Structural MA-alignment breadth: `% > 10-DMA`, `% 10-DMA > 20-DMA`, `% 20-DMA > 40-DMA` | `MISSING` | `SatMaps/web/tools/market_state.py` | Ashwin Raghavan Oct 2024 India table | All 3 series emitted (0–100%) + shown in expandable `TODAY` / `MARKET` panel |
| `UI-04` | `UI_ROLLING_BP_DEDUP` | Replace 5y cumulative `EPV↑ + MB↑` count with **rolling 20–60d density**, add `Float %` chip, enforce alert deduplication | `MISSING` | `SatMaps/web/tools/presence.py`, `in_play.py` | `DATAPATTNS` (`5y · 117`), `BBOX` (dup alert) | No duplicate same-day alerts; counts bounded to rolling 20–60d window |
| `UI-05` | `UI_WATCHLIST_COPY` | 1-click **Copy-for-TradingView** watchlist buckets (`EPV IN`, `DEPV`, `ANTS`, `IN LL`, `Fund Ownership`) | `MISSING` | `SatMaps/web/src/views/setups/` or `desk/` | `India Market` watchlists (Dec 8) | Comma-separated `NSE:SYM` copy matches active bucket rows |
| `UI-06` | `UI_LOG_SCALE` | Default `1Y+` / multi-year Stock Card charts to **log scale** with linear/log toggle | `MISSING` | `SatMaps/web/src/views/` Stock Card chart | Face2Face #301 slide | `1Y+` view initializes on log scale; toggle switches cleanly |

---

## Track D — External Repo Reference Picks (72 Audited; 47 Mirrored Locally)

Local mirror: `x:\AI\satmaps-reference-repos\`

| ID | Node | Source Repo(s) | License Note | Integration Target | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `REF-01` | `SPINE1_LINEAGE`, `SPINE1_COST_R` | `Kaustubh-Rathi/nse-alpha-lab` | Apache-2.0 | Dated ISIN lineage, PIT universe, corp actions, paise-exact `Decimal` fees, `prefix-invariance` | `MISSING` |
| `REF-02` | `FII_DEALS_HYGIENE`, `SPINE3_FTR` | `randan96mk/bananapatterns` | **NO_LICENSE_FILE (clean-room)** | Prop round-trip netting, SAST Reg 29, rolling `breakout_success_rate`, `squat`/base tracking | `MISSING` |
| `REF-03` | `THEME_TAXONOMY` | `xang1234/stock-screener` | Apache-2.0 | 4,927-row (**2,900 unique ISINs**, prefer `XNSE`) `data/india-deep.csv` taxonomy + Kleene tri-state | `MISSING` |
| `REF-04` | `INTEL_LAYA_SENTIMENT` | `RohitSwami33/nse-alpha-rl` | **Modified MIT (credit Rohit Swami)** | Zero-PyTorch 129 KB NumPy `Laya` Hash-Ridge filing sentiment + causal 2h/6h/24h decay | `DEFER` |
| `REF-05` | `BOOK1_CYQ`, `SPINE4_HOSTILE_LAB` | `simonlin1212/vibe-astock` | Apache-2.0 | Delivery-CYQ, circuit-band fill lock, `net_without_best3`, `Plan\|Refusal` UX | `MISSING` |
| `REF-06` | `SPINE4_HOSTILE_LAB`, `SPINE3_EMOTION` | `YoungCan-Wang/WyckoffTradingAgent` | **AGPL-3.0 (clean-room only)** | 1:1 momentum-matched swap, 1m `washout` vs `distribution`, `after_pct`, `DATA_GAP` vs `UNKNOWN` | `MISSING` |
| `REF-07` | `BOOK2_SIP3D` | `prateekladha/rockstar-radar` | **AGPL-3.0 (clean-room only)** | Dual-mode `ToD_RVOL`, streaming replay + `fidelity_diff` gate | `DEFER` |
| `REF-08` | `HARD_CUT_RL` | `RL-MLDM/alphagen` | **NO_LICENSE_FILE** | Offline `LAB` only (`MaskablePPO` alpha miner excluded from production) | `DEFER` |
