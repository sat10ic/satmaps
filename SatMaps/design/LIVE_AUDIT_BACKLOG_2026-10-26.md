# SatMaps Comprehensive Review: Live Visual Audit, Edge-Detection Potential & Zero-Quality-Loss Declutter Blueprint (`http://localhost:5197/`)

Attribution-ID: attr-satmaps-combined-reviews-20261026-003
Supersedes: `attr-satmaps-live-audit-backlog-20261026-001` (17:49 IST audit), `attr-satmaps-live-audit-backlog-20261026-002` (22:40 IST post-W2c audit)
Audited build: `DATA AS OF Mon 26 Oct` (`2026-10-26 · EOD`, built `19:41 IST 26 Oct`, audited `22:40–22:52 IST 26 Oct` after Waves `W1–W7`, `W4c–W6`, `W2`, `W2b`, `W2c`)
Scope:
- **Part I — Review 1: Live State Audit, Edge-Detection Potential & Vision Checks** (17:49 IST baseline $\rightarrow$ 22:40 IST post-`W2c` scorecard, `P0`–`P2` edge leaks, orphaned alpha engines, and `1600×1000` vision checks across all 10 tabs, Dark Mode, and `EdgeStockDrawer`).
- **Part II — Review 2: Zero-Quality-Loss Declutter & Cognitive-Load Blueprint** (Why the dashboard feels cluttered with micro-datapoints despite strong underlying math, and the 5 structural moves to cut ~60% of visual noise without losing a single datapoint or edge gate).
- **Part III — Unified Master Execution Backlog (`P0` $\rightarrow$ `P3`)** combining both reviews into an ordered engineering queue.

---

# Part I — Review 1: Live State Audit, Edge-Detection Potential & Vision Checks

## 1. Executive Verdict (`Certain`)

1. **Major Progress Between `17:49 IST` and `22:40 IST` (`W4c–W6`, `W2`, `W2b`, `W2c`):**
   - **Resolved `P0-1` (Polymorphic Two-Speed Stock Drawer):** Clicking a `COMMAND` snipe (`SKYGOLD`) now renders [`LpPanel.tsx`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/src/views/today/edge/LpPanel.tsx) (`STALK — Leader pullback`, 3 LP gates, `ENTRY ₹939`, `STOP ₹880`, `+1R ₹997`), and clicking an `OtherSetups` row (`LEMONTREE U&R`) renders [`ArchPanel.tsx`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/src/views/today/edge/ArchPanel.tsx) with the **Side-by-Side Dual-Mode Ruler** ([`DualRuler.tsx`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/src/views/today/edge/DualRuler.tsx): `Reclaim +2.1R vs Breakout +0.31R — breakout chases into supply`). Layer 2 (`StockCharacter`, `Breakout Checklist`, `8 Forensics Tiles`) is collapsed into `<details>`.
   - **Resolved `P0-3` (Missing Setup Archetypes):** [`archetypes.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/archetypes.py) now detects `UR_PULLBACK` (`U&R`), `TIGHT_PIVOT` (`VCP`), `EP`, `DELAYED_EP` (`dEP`), `EP_SPRING`, and `HTF_POWER`, surfacing 5 armed setups on `COMMAND` ([`OtherSetups.tsx`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/src/views/command/OtherSetups.tsx)) and 56 total setups on `SETUPS`.
   - **Resolved `P2-1` (`COMMAND` Bottom Cards):** `InPlay` is wired to `in_play.json` (`5 BUYABLE NAMES HAVE NEWS BEHIND THEM: SGMART, ATHERENERG, ANTELOPUS, ASTEC, DALBHARAT`), `Exits` is wired to `positions_copilot.json`, and `PullbackMap` moved from `COMMAND` to `LAB`.
   - **Built 5 New Edge Engines:** `archetypes.py`, `theme_tells.py`, `event_guard.py`, `features.py`, and `jlaw_edges.py` now run in the data pipeline.

2. **Why Edge-Detection Potential Is Currently ~55% Realized (Where Alpha Still Leaks):**
   - **`COMMAND` #1 Slot Leak (`P0-A`):** `#1 SKYGOLD` on `COMMAND` crashed **$-10.35\%$ today** on heavy institutional **`DISTRIBUTION`** (`dvz = +1.88`, down-days `209%` of normal volume, `dcr = 0.30`), has **quarterly results tomorrow** (`✕ Results tomorrow: don't enter`), and has **no reclaim trigger** (`◷ Wait: buy above ₹1,075`, $+14.5\%$ away) — yet [`snipes.py:339-343`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/snipes.py#L339-L343) ranks it **`#1`** ahead of `#3 SAMBHV`, `#4 ONEPOINT`, `#5 FILATEX`, `#6 KOPRAN`, and `#7 SMSPHARMA` (all of which actually triggered `▶ Buy now: reclaim bar` on quiet volume with clean event windows!). Worse, because `SnipeTable` fits only 4 rows (`useFitRows`), `#5 FILATEX`, `#6 KOPRAN`, and `#7 SMSPHARMA` are pushed completely off-screen.
   - **Catalyst vs. Event-Guard Contradiction (`P0-B`):** On `COMMAND` (`OtherSetups`), `CYIENT` (`dEP` — Delayed Earnings Pivot) is stamped **`⚠ Results just out: no fresh entry`** by [`event_guard.py:9-16`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/event_guard.py#L9-L16). A `dEP` / `EP` setup *requires* recent earnings/results as its catalyst; flagging `JUST_REPORTED` as `"no fresh entry"` on a `dEP` contradicts the setup's own thesis.
   - **Three Orphaned Alpha Engines on Disk (`P1-A`):** `jlaw_edges.json` (`Support Confluence Stack 0..6`, `Momentum-First Burst`, `Sympathy Laggard`), `rs_quality.json` (`RS_fp` institutional footprint share of RS, `FRESH_EARNED` vs `BORROWED`), and `edge_stats.json` are generated into `web/public/data/` but **never fetched anywhere in `web/src/` and never read by `snipes.py` or `archetypes.py`**.
   - **Disconnected Top-Down / Bottom-Up Handshake (`P1-B`):** [`theme_tells.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/theme_tells.py) computes `followThroughRate` (the **only** newly tested factor in [`factor_ic_2026-10-26_v2.md`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/design/data/edge_eval/factor_ic_2026-10-26_v2.md) with proven pooled IC $t = +2.96$), `SILENT_SURGE` (`PSU banks`), and `ROLLING_OVER` (`Sugar`, `Specialty Chemicals`, etc.), yet neither `snipes.py` nor `archetypes.py` reads `theme_tells.json` to boost `SILENT_SURGE` pullbacks, penalize `ROLLING_OVER` / `LOSING STEAM` themes (`SKYGOLD` & `DPABHUSHAN` in `Gems & Jewellery`), or switch exit plans between `FAST` (`FADE_PRONE`) and `LET_RUN` (`TRENDING`).

---

## 2. Scorecard: `17:49 IST` Baseline Audit vs. `22:40 IST` Post-`W2c` Build (`Certain`)

| Baseline ID | Issue Logged at `17:49 IST` | Status at `22:40 IST` | Verification Detail |
|---|---|---|---|
| `P0-1` | Stock Drawer 1-of-5 Breakout Rejection Contradicts `COMMAND` Pullback Model | **FIXED (`W2`)** | [`EdgeDrawer.tsx`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/src/views/today/edge/EdgeDrawer.tsx#L251-L280) renders `LpPanel` for `COMMAND` snipes and `ArchPanel` (`DualRuler`) for `archetypes.json` rows. Layer 2 collapsed into `<details>`. |
| `P0-2` | `er60` Unsegmented Window Penalizes Healthy Multi-Day Pullbacks | **PARTIAL (`W2`)** | [`snipes.py:213-226`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/snipes.py#L213-L226) computes `prior_impulse_er` (`ONEPOINT 0.795`, `DPABHUSHAN 0.768`), **but** `rank_key` (`snipes.py:341`) still sorts by `-round(er60, 2)` first and puts `-impulseEr` last (6th tie-breaker). |
| `P0-3` | Missing 4 Setup Archetypes (`U&R`, `VCP`, `EP/dEP`, `HTF`) | **FIXED (`W2`/`W2c`)** | [`archetypes.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/archetypes.py) computes all 6 non-LP models (`UR_PULLBACK`, `TIGHT_PIVOT`, `EP`, `DELAYED_EP`, `EP_SPRING`, `HTF_POWER`) and wires them to `OtherSetups.tsx`, `SetupsScreen.tsx`, and `ArchPanel.tsx`. |
| `P0-4` | Footprint, Supply Ceiling (`<1R`) & Failed-Gap Guards Not Enforced in Ranking | **PARTIAL (`W2`/`W2c`)** | `supplyWall` (`<1.0R`) and `gaveItBack` are demoted to the bottom of `snipes.json` (`#8–#14`), **but** `footprint == 'DISTRIBUTION'`, `trigger != 'RECLAIMED'`, and `eventStatus == 'RESULTS_AHEAD'` are still not demoted (`#1 SKYGOLD`). |
| `P1-1` | `F11TickGauge` Renders Only Left Half-Arc (`0..50`) | **OPEN** | [`F11TickGauge.tsx:31-37`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/src/components/primitives/F11TickGauge.tsx#L31-L37) still draws a left-leaning quarter-arc on `COMMAND`, `TODAY`, and `MARKET`. |
| `P1-2` | `EP` Screen `G4DotWaffle` Clipping, Dumbbell Overlap & Short Scroll Box | **OPEN** | [`EpScreen.tsx`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/src/views/ep/EpScreen.tsx) ([`v2_tab_ep.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_tab_ep.png)) still clips row 3 of dots, stacks `GAP -0.1%` / `NO GAP -3.5%` on the center line, and clips `AARTIPHARM` above 250px of blank space. |
| `P1-3` | `EdgeStockDrawer` Price-Line & Axis Label Collisions | **OPEN** | [`v2_drawer_lp_top.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_drawer_lp_top.png) (`STOP ₹880` / `AVWAP event ₹870` crowd on right rail) & [`v2_drawer_arch_mid.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_drawer_arch_mid.png) (`₹123` printed twice at top-left; `CONSTRUCTIVE 14/20 · WEAK 3` clipped at right SVG edge). |
| `P2-1` | `COMMAND` Bottom Row Placeholder/Diagnostic Cards | **FIXED (`W4c–W6`, `W2`)** | `InPlay` wired to `in_play.json`, `Exits` wired to `positions_copilot.json`, `PullbackMap` moved to `LAB`, replaced by `OtherSetups`. |
| `P2-2` | `IPO` Screen Clean Lifecycle Windows & Center Dumbbell | **PARTIAL (`W2`)** | Clean window badges (`✓ Clean window`, `Anchor unlock watch`, `180D blackout`) and left-column height fixed ([`v2_tab_ipo.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_tab_ipo.png)), but center column right-side text (`IPO 6% · 1 mo ...`) still truncates with `...`. |
| `P2-3` | `SETUPS` Screen Raw Code Strings & Dense Text | **PARTIAL (`W2`)** | `ARMED · UNTESTED` badge and plain-English `CHART` / `MONEY` blocks added ([`v2_tab_setups.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_tab_setups.png)), but the 12 yellow `WATCH NEXT` cards repeat near-identical boilerplate paragraphs 12 times. |

---

## 3. Deep Audit of Edge-Detection Potential (`Certain`)

### A. `#1 SKYGOLD` Ranking Failure on `COMMAND` (`snipes.py:339-343`)
- **Live Data Inspection (`web/public/data/setups.json` & `event_guard.json` on `2026-10-26`):**

| Rank | Ticker | 1D Action & Close (`dcr`) | Footprint (`latest` / `dvz`) | Reclaim Trigger (`status`) | Event Guard | Prior Impulse `impEr` | Room (`firstSupplyR`) | Visible on `COMMAND`? |
|---|---|---|---|---|---|---|---|---|
| **#1** | **`SKYGOLD`** | **$-10.35\%$ crash (`dcr = 0.30`)** | **`DISTRIBUTION` (`dvz = +1.88`, `209%` down-vol)** | **`WAIT_RECLAIM` (`> ₹1,075`, $+14.5\%$ away)** | **`RESULTS_AHEAD` (`2026-10-27`: don't enter)** | `0.629` | `open sky` | **Yes (Row 1)** |
| **#2** | **`DPABHUSHAN`** | Weak close (`dcr = 0.17`) | `QUIET` (`dvz = -0.57`) | **`WAIT_RECLAIM` (`> ₹2,248`)** | `CLEAR` | `0.768` | `+4.68R` | **Yes (Row 2)** |
| **#3** | **`SAMBHV`** | Strong close (`dcr = 0.72`) | `QUIET` (`dvz = -0.82`) | **`RECLAIMED` (`▶ Buy now: reclaim bar`)** | `CLEAR` | `0.587` | `+2.04R` | **Yes (Row 3)** |
| **#4** | **`ONEPOINT`** | Strong close (`dcr = 0.63`) | `QUIET` (`dvz = -0.38`) | **`RECLAIMED` (`▶ Buy now: reclaim bar`)** | `CLEAR` | **`0.795`** | **`+7.86R`** | **Yes (Row 4)** |
| **#5** | **`FILATEX`** | Strong close (`dcr = 0.65`) | `QUIET` (`dvz = -1.03`) | **`RECLAIMED` (`▶ Buy now: reclaim bar`)** | `CLEAR` | `0.427` | `+2.62R` | **HIDDEN (Clipped by `useFitRows`)** |
| **#6** | **`KOPRAN`** | Strong close (`dcr = 0.79`) | `QUIET` (`dvz = -0.26`) | **`RECLAIMED` (`▶ Buy now: reclaim bar`)** | `CLEAR` | `0.471` | **`+5.10R`** | **HIDDEN (Clipped by `useFitRows`)** |
| **#7** | **`SMSPHARMA`** | Mid close (`dcr = 0.44`) | `ABSORPTION` (`dvz = +0.58`) | **`RECLAIMED` (`▶ Buy now: reclaim bar`)** | `CLEAR` | `0.436` | `+3.47R` | **HIDDEN (Clipped by `useFitRows`)** |

- **Why This Hurts Edge Detection:** A trader opening `COMMAND` sees `#1 SKYGOLD` at the top of the table — a stock in active institutional distribution crashing $-10.35\%$ the day before earnings — while `#5 FILATEX`, `#6 KOPRAN`, and `#7 SMSPHARMA` (which actually printed quiet-volume reclaim triggers with `+2.6R` to `+5.1R` of clear room) are completely invisible because `useFitRows` truncates the table to 4 rows.
- **Exact Fix in [`snipes.py:339-348`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/snipes.py#L339-L348):**
  ```python
  def rank_key(c: dict) -> tuple:
      return (
          1 if c.get("supplyWall") or c.get("gaveItBack") else 0,
          1 if c.get("eventStatus") == "RESULTS_AHEAD" else 0,
          1 if c.get("footprint", {}).get("latest") == "DISTRIBUTION" else 0,
          0 if c.get("trigger", {}).get("status") == "RECLAIMED" else 1,
          -round(c.get("impulseEr", c["er60"]), 2),
          -c["rs63"],
          -c["themeBreadth"],
      )
  ```

### B. Catalyst vs. Event-Guard Contradiction (`CYIENT dEP` in `event_guard.py`)
- In [`v2_00_command.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_00_command.png), `CYIENT` (`dEP` — Delayed Earnings Pivot) is stamped **`⚠ Results just out: no fresh entry`**.
- **Why This Hurts Edge Detection:** `EP`, `DELAYED_EP` (`dEP`), and `EP_SPRING` exist specifically to trade the post-earnings repricing drift (`PEAD`). Telling the user *"Results just out: no fresh entry"* on a `dEP` setup invalidates the exact catalyst that created the setup.
- **Exact Fix:** Pass `archetype` into [`EventChip.tsx`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/src/views/command/EventChip.tsx) (or `archetypes.py`): when `archetype in ("EP", "DELAYED_EP", "EP_SPRING")` and `status == "JUST_REPORTED"`, render **`✓ Post-results catalyst window`** instead of `"⚠ Results just out: no fresh entry"`.

### C. Three Orphaned Alpha Engines on Disk (`jlaw_edges.json`, `rs_quality.json`, `edge_stats.json`)
- **Verified by full-repo search (`web/src/`):**
  1. **[`jlaw_edges.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/jlaw_edges.py) $\rightarrow$ `public/data/jlaw_edges.json` (NEVER FETCHED IN UI):**
     - Computes **Support Confluence Stack (`0..6` floors: 20-week MA, weekly pivot low, AVWAP base low, prior breakout top, EMA21, SMA50)**, **Momentum-First Burst (`>= +15%` in 10d)**, **Sympathy Role (`LEADER` vs `LAGGARD` in crowded themes)**, and **Zero-Cost Trail (`1/3` trim target to make remainder risk-free)**.
     - In [`dryrun.json`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/design/data/jlaw_study/dryrun.json) (`2021–2026`, `44,985` total events across `LP` `16,661` fresh + `UR` `8,122` fresh), requiring `confluence >= 3` isolates the top **11.7%** (`5,248` events) with multi-timeframe institutional support.
  2. **[`rs_quality.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/rs_quality.py) $\rightarrow$ `public/data/rs_quality.json` (NEVER FETCHED IN UI):**
     - Computes `rsFp` (fraction of 63d excess return earned on high-delivery accumulation/absorption days), `rsCons` (13-week benchmark beat consistency), `betaUp / betaDown` capture asymmetry, and classifies RS into **`FRESH_EARNED`** vs **`BORROWED`** vs **`SPENT`**.
  3. **[`edge_stats.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/edge_stats.py) $\rightarrow$ `public/data/edge_stats.json` (NEVER FETCHED IN UI).**

### D. Disconnected Top-Down / Bottom-Up Handshake (`theme_tells.py` $\leftrightarrow$ `snipes.py` & `archetypes.py`)
- [`factor_ic_2026-10-26_v2.md`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/design/data/edge_eval/factor_ic_2026-10-26_v2.md) proved that theme 20-day breakout **`followThroughRate`** ([`theme_tells.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/theme_tells.py)) is the **only** newly tested factor with statistically significant positive pooled IC ($+0.0258$, $t = +2.96$).
- Today (`2026-10-26`), `theme_tells.json` flags **`Public Sector Bank`** as **`SILENT_SURGE`** (`33%` quiet accumulation, `0` breakouts yet) and 8 themes as **`ROLLING_OVER`** (`exitTells >= 2`), while `Gems, Jewellery And Watches` is in **`LOSING STEAM` (`0/27`)**.
- Yet neither `snipes.py` nor `archetypes.py` reads `theme_tells.json` to boost `SILENT_SURGE` setups, demote `ROLLING_OVER` themes, or switch exit plans between `FAST` (`FADE_PRONE` theme `< 35%` follow-through) and `LET_RUN` (`TRENDING` theme `> 60%` follow-through).

---

## 4. Vision Check Findings Across All 10 Live Screens, Drawers & Dark Mode (`Certain`)

All 15 screenshots from the post-`W2c` audit (`22:30–22:36 IST`) are saved in the artifact directory (`v2_*.png`):

1. **`COMMAND` ([`v2_00_command.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_00_command.png)) & Dark Mode ([`v2_00_command_dark.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_00_command_dark.png)):**
   - **Truncated Buy Trigger Prices (`P0-C`):** In `OtherSetups` (bottom-left), 3 of 5 rows cut off the exact trigger price with an ellipsis:
     - `INDHOTEL dEP`: **`buy above ₹7...`** (hides `₹792.45`)
     - `CYIENT dEP`: **`buy above ₹1,...`** (hides `₹1,277.05`)
     - `SANSERA U&R`: **`buy near ₹4,1...`** (hides `₹4,154.9`)
     - *Cause:* [`OtherSetups.tsx:34`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/src/views/command/OtherSetups.tsx#L34) sets `gridTemplateColumns: "84px 34px 118px minmax(0, 1fr) 120px"`, leaving only `~82px` for the price string.
   - **Quarter-Arc Gauge (`P1-1`):** `F11TickGauge` (`17 in 100 stocks are in an uptrend`) still renders only the left half (`0..50`) of the semicircle (also on [`v2_tab_today.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_tab_today.png) and [`v2_tab_market.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_tab_market.png)).
   - **Dark Mode Badge Inversion (`P2-D`):** In [`v2_00_command_dark.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_00_command_dark.png), `.ebadge--weak` (`PROVEN · WEAK`) inverts to a solid bright-white pill, visually overpowering the ticker names and `STALK` badges.
2. **`EdgeStockDrawer` ([`v2_drawer_lp_top.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_drawer_lp_top.png), [`v2_drawer_arch_top.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_drawer_arch_top.png), [`v2_drawer_arch_mid.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_drawer_arch_mid.png), [`v2_drawer_layer2_forensics.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_drawer_layer2_forensics.png)):**
   - **Right-Edge SVG Clipping & Label Collisions (`P1-3`):** In [`v2_drawer_arch_mid.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_drawer_arch_mid.png) (`LEMONTREE`), bottom-right **`CONSTRUCTIVE 14/20 · WEAK 3`** is clipped at the SVG right border (`WEAK 3` cuts off `/20`), `₹123` prints twice at the top-left of the candle chart, and right-rail labels `ENTRY ₹110` / `AVWAP event ₹109` (and on `SKYGOLD`, `STOP ₹880` / `AVWAP event ₹870`) crowd within ~8px.
   - **Gate #2 vs `StockCharacter` Volume Contradiction (`P1-C`):** On `LEMONTREE`, `ArchPanel` Gate #2 ([`v2_drawer_arch_top.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_drawer_arch_top.png)) says **`PASS · 2-day dip to 21/50-day average with a quiet-volume day`** (`any rvol <= 0.65`), while `StockCharacter` ([`v2_drawer_layer2_forensics.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_drawer_layer2_forensics.png)) says **`Selling dried up on this pullback: ✗ no (down days traded 81% of normal volume)`** (`mean down/up vol <= 0.65`).
   - **Layer 2 Forensics Tile Overlap:** In [`v2_drawer_layer2_forensics.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_drawer_layer2_forensics.png) tile 2 (`Is it fresh or spent?`), `spent zone: top 20% of its own days` is drawn straight across the black price curve.
3. **`EP` ([`v2_tab_ep.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_tab_ep.png)):**
   - `G4DotWaffle` (`6 of 84 jumpers`) slices row 3 of dots in half horizontally; top-right `F12DumbbellQueue` (`GAP -0.1%` vs `NO GAP -3.5%`) stacks both beads on the center line; middle table (`Worth watching`) clips row 4 (`AARTIPHARM`) inside a short scroll box above 250px of empty whitespace.
4. **`RADAR` ([`v2_tab_radar.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_tab_radar.png)), `IPO` ([`v2_tab_ipo.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_tab_ipo.png)), `SETUPS` ([`v2_tab_setups.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_tab_setups.png)), `MAP` ([`v2_tab_map.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_tab_map.png)), `FLOW` ([`v2_tab_flow.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_tab_flow.png)), `LAB` ([`v2_tab_lab.png`](file:///C:/Users/satta/.gemini/antigravity/brain/989509a7-08d4-4937-baf7-f9e00fae3a62/v2_tab_lab.png)):**
   - `RADAR`: Top `ThemeTells` card pushes the bottom row (`TREEMAP` / `GROUP DETAIL`) below the 1000px fold and clips `Hotels` at the bottom of `LIFECYCLE BOARD`.
   - `IPO`: Center column right-side text (`IPO 6% · 1 mo ...`) still truncates with `...`.
   - `SETUPS`: Top 5 `ARMED` cards are clean, but the 12 yellow `WATCH NEXT` cards repeat the same 4-line paragraph 12 times.

---
---

# Part II — Review 2: Zero-Quality-Loss Declutter & Cognitive-Load Blueprint

## Why SatMaps Feels "Cluttered With Small and Mini Datapoints" (`Certain`)

The clutter does **not** come from having too much quantitative depth. It comes from **4 UI anti-patterns** that force raw forensic numbers, table-wide constants, and internal component names onto Layer 1:
1. **Repeating Table-Wide Constants on Every Single Row:** Printing `STATUS: STALK`, `TIME-STOP: 29 Oct`, `QTY: 0`, and `EVIDENCE: PROVEN · WEAK` on every row of `SnipeTable` wastes 4 entire columns (~320px) on values that do not vary across rows.
2. **Micro-Charts in Table Cells Instead of Synthesized Verdicts:** Cramming 20 microscopic delivery lollipops + 20 `▲/▼` triangles (`6px` tall) + a 15-bar barcode into every row of `SnipeTable` forces the eye to squint at 55 tiny marks per row instead of reading **one synthesized institutional verdict** (`3 floors · Quiet dip` vs `✕ Distributing today`) and viewing the 20-day pin strip on the drawer chart.
3. **Stacking 3 Generations of UI in the Stock Drawer:** Opening `EdgeStockDrawer` shows the new `ArchPanel` / `LpPanel`, **plus** the old grey `READINGS` bars (`Theme tailwind / Trend quality / Coil`), **plus** the 7 old red breakout KPI boxes (`RS 75 needs 80`, `TI 1.01 ▼ falling`) above the hero candle chart.
4. **Printing Developer/Scaffold Captions as Visible Text:** `RegimeClock` prints `TICK GAUGE · REGIME ENGINE`, `TICK GAUGE · MARKET MONITOR`, `DUMBBELL QUEUE · REGIME ENGINE`, and `legacy verdict: STAND ASIDE · 0/4 breadth checks` directly on the primary morning card.

---

## The 5 Structural Moves to Cut ~60% of Visual Noise With Zero Quality Loss

### Move 1 · Collapse `SnipeTable` From 11 Columns to 6 Spacious Columns (Move Constants to the Card Header)
- **What moves to the `SnipeTable` card header once:**
  - `Mode: STALK (Flush day — size 0x) · Time-stop: 3 sessions (29 Oct) · Model: Proven 2021–26`
- **How the 11 columns consolidate into 6 high-signal columns (100% of information preserved + `jlaw_edges` & `rs_quality` surfaced):**

| New Column (6 total) | Replaces Old Columns | What It Shows at a Glance |
|---|---|---|
| **1. `#` & Stock + Theme** | `#`, `STOCK` (name + sector) | `1 · SAMBHV` + muted `Iron & Steel` subtitle |
| **2. Action & Catalyst Guard** | `TriggerChip` + `EventChip` (previously crammed under ticker name) | **`▶ Buy now: reclaim > ₹157.8`** (green pill) or **`◷ Wait > ₹1,075`** + **`✕ Results tomorrow`** |
| **3. Leader Quality (`RS` + `RS Quality`)** | `STRENGTH` (15-bar micro-barcode + number) | **`RS 95 · Fresh-Earned`** (combines `rs63` + `rs_quality.json` classification; hover shows `impulseEr` & `rsFp`) |
| **4. Support & Footprint** | `20-DAY FOOTPRINT` (40 tiny pins/triangles) | **`3 floors · Quiet dip`** or **`✕ Distributing (209% vol)`** (synthesizes `jlaw_edges` Confluence Stack + `footprint.latest` + `StockCharacter` volume dry-up; full 20d pin track lives on the drawer chart) |
| **5. Trade Plan (`Stop → Entry → +1R`)** | `ENTRY`, `STOP`, `PLAN` (3 separate columns) | Single clean horizontal R-ruler with `Stop ₹151 · Entry ₹157.8 · +1R ₹164.6` |
| **6. Room to Supply** | `ROOM` (mini bars + R) | **`+7.86R`** (`open sky` / `firstSupplyR` pill) |

- **Same rule for `OtherSetups` (`CommandScreen` bottom-left):**
  - Remove the repeated `ARMED · UNTESTED` badge from all 5 rows (put `5 ARMED SETUPS · Watch-only in Flush` in the header once).
  - That frees `118px` per row so `buy above ₹1,277.05` and `buy near ₹4,155` **never truncate with `...`**.

---

### Move 2 · Clean Up `EdgeStockDrawer` Above the Fold (Verdict $\rightarrow$ Dual-Mode Ruler $\rightarrow$ Hero Chart)
- **Current state (`v2_drawer_arch_top.png` & `v2_drawer_arch_mid.png`):** User must scroll past `ArchPanel` + 3 legacy `READINGS` sliders + 7 legacy breakout KPI tiles just to see the candlestick chart, and the red breakout KPI tiles (`RS 75 needs 80`, `TI 1.01 ▼ falling`) contradict the green pullback gates above them.
- **Target state (`EdgeDrawer.tsx`):**
  1. **Block 1 (Top): `LpPanel` or `ArchPanel`** — Verdict banner, Side-by-Side Dual-Mode Ruler (`Reclaim +2.1R vs Breakout +0.31R`), 4 orthogonal gates, and a compact **Structural Edge Strip** from `jlaw_edges.json` + `rs_quality.json` (`Support Confluence: 2 floors [EMA20 + Weekly Pivot] · RS Quality: Fresh-Earned · Theme: Cooling [Take +1R fast]`).
  2. **Block 2 (Immediately Below, Visible Without Scrolling): Hero Candlestick Chart + Institutional Volume + RS Line.**
  3. **Block 3 (Collapsed `<details>` Layer 2):**
     - `▸ LAYER 2 · Stock character & raw readings` (contains `StockCharacter` + the 7 raw KPI tiles `ADR`, `RVOL`, `REACTOR`, `DCR10`, `TI` + `READINGS`).
     - `▸ LAYER 2 · Forensics: the 8 stock tiles` (for deep inspection).

---

### Move 3 · Merge the Hero Chart's 5 Sub-Tracks Into 2 Clean Tracks & Strip Scaffold Labels
- **On `COMMAND` (`RegimeClock.tsx`):**
  - Delete the printed component-type captions: `TICK GAUGE · REGIME ENGINE`, `TICK GAUGE · MARKET MONITOR`, `DUMBBELL QUEUE · REGIME ENGINE`, and `legacy verdict: STAND ASIDE · 0/4 breadth checks`.
- **In `EdgeStockDrawer` (`EdgeDrawer.tsx` hero chart):**
  - Currently, beneath the candles, the chart draws **4 separate mini-tracks** (Volume bars + 60 delivery lollipops + 60 `▲/▼` late-strength triangles + 20 blue/black footprint squares) plus the `RS Line` and a 4-line fine-print legend.
  - **Consolidation without losing a single bar's data:**
    - **Color the volume bars directly by institutional footprint** (`Blue` = Accumulation / Absorption, `Black` = Distribution, `Light Grey` = Quiet / Churn, with a small `▲` dot only on `REACTOR` surge days) and place the **RS Line vs Nifty 500** directly underneath.
    - Move the 4-line text legend into a compact `? Legend` hover pill in the chart header.
    - Add right-rail label collision avoidance (`min 14px` vertical spacing on `STOP / ENTRY / AVWAP / +1R / FIRST SUPPLY`) and widen the right margin so `CONSTRUCTIVE 14/20 · WEAK 3/20` never clips.

---

### Move 4 · Consolidate the 10 Top-Level Navigation Tabs Into 5 Workflow Tabs
- **Current state:** `COMMAND · RADAR · TODAY · MARKET · MAP · IPO · EP · FLOW · SETUPS · LAB` (10 top-level tabs; `RADAR`, `TODAY`, `MARKET`, and `MAP` split group rotation across 4 separate places, while `SETUPS`, `EP`, and `IPO` split candidate lists across 3 separate places).
- **Target 5-Tab Workflow Architecture (all 10 views preserved via clean sub-switches):**
  1. **`COMMAND`** — Morning 60-second execution cockpit (`RegimeClock` + `SnipeTable` + `OtherSetups` + `ClusterRadar` + `InPlay` + `Exits`).
  2. **`THEMES`** — Unified top-down group & breadth hub with a 3-pill sub-switch: **`Rotation & Tells` (`RADAR`) | `Treemap` (`MAP`) | `Breadth & Monitor` (`TODAY` / `MARKET`)**.
  3. **`SETUPS`** — Unified candidate workbench with a filter bar: **`All Armed (5)` | `Pullbacks (LP / U&R)` | `Catalysts & Jumps (`EP` view)` | `IPO Lifecycle (`IPO` view)` | `Tight Pivots & HTF`**.
  4. **`FLOW`** — Institutional delivery & bulk/block footprint (`FLOW`).
  5. **`LAB`** — Empirical backtest ledger, factor IC tables, and `PullbackMap` (`LAB`).

---

### Move 5 · Replace Repetitive 4-Line Paragraphs on `SETUPS` Cards With 3-Chip Gate Verdicts
- **Current state (`v2_tab_setups.png`):** The 12 yellow `WATCH NEXT` cards repeat the same 4-line prose block 12 times (*"The path is choppier than its own usual path. Closes sit in the middle of the bars..."*).
- **Target state (`SetupsScreen.tsx`):**
  - On each card in the grid, replace the 4-line paragraph with **3 compact pass/fail chips**:
    - e.g., `[✓ RS 92 Fresh]` `[✗ Wicks 0.70 (Noisy)]` `[✓ Pullback Vol 0.58x]`
  - Clicking the card opens `EdgeStockDrawer` where the full plain-English explanation lives inside `StockCharacter`.

---
---

# Part III — Unified Master Execution Backlog (`P0` $\rightarrow$ `P3`)

| Priority | ID | Slice | Files to Touch | Done Criteria |
|---|---|---|---|---|
| **P0** | `P0-A` | Fix `snipes.py` ranking so `RESULTS_AHEAD`, `DISTRIBUTION`, and `WAIT_RECLAIM` (`#1 SKYGOLD`, `#2 DPABHUSHAN`) are demoted below triggered `RECLAIMED` setups (`SAMBHV`, `ONEPOINT`, `FILATEX`, `KOPRAN`, `SMSPHARMA`), and make all 8 snipes reachable on `COMMAND`. | `web/tools/snipes.py`, `web/src/views/command/CommandScreen.tsx` | Top 4 visible slots on `COMMAND` are `RECLAIMED` setups with `CLEAR` event windows and non-distribution footprints; `SKYGOLD` (`RESULTS_AHEAD` + `DISTRIBUTION` + `WAIT_RECLAIM`) is demoted to the bottom of the stalk list. |
| **P0** | `P0-B` | Fix `event_guard.py` / `EventChip.tsx` contradiction on `dEP` / `EP` catalyst setups (`CYIENT dEP`). | `web/tools/event_guard.py`, `web/src/views/command/EventChip.tsx`, `web/tools/archetypes.py` | `CYIENT dEP` shows a positive catalyst badge (`✓ Post-results catalyst`) instead of `⚠ Results just out: no fresh entry`. |
| **P0** | `P0-C` | Declutter `SnipeTable` (11 cols $\rightarrow$ 6 cols) & `OtherSetups` (remove repeated `ARMED · UNTESTED` row badge so trigger prices `₹792.45`, `₹1,277.05`, `₹4,154.9` never truncate with `...`). | `web/src/views/command/CommandScreen.tsx`, `web/src/views/command/OtherSetups.tsx`, `web/src/views/command/RegimeClock.tsx` | Zero truncated prices (`...`) in `OtherSetups`; `STALK / 29 Oct / QTY 0 / PROVEN·WEAK` moved to `SnipeTable` header; `TICK GAUGE` / `DUMBBELL QUEUE` / `legacy verdict` scaffold labels removed from `RegimeClock`. |
| **P1** | `P1-A` | Wire orphaned `jlaw_edges.json` (Support Confluence `0..6`, Momentum-First, Sympathy Role) and `rs_quality.json` (`FRESH_EARNED` vs `BORROWED`, `rsFp`) into `snipes.py`, `archetypes.py`, `CommandScreen.tsx`, and `EdgeDrawer.tsx`. | `web/tools/snipes.py`, `web/tools/archetypes.py`, `web/src/views/today/edge/EdgeDrawer.tsx` | Every setup row and drawer displays Support Confluence floor count and `FRESH_EARNED` vs `BORROWED` RS quality; `UR_PULLBACK` enforces an RS/confluence floor. |
| **P1** | `P1-B` | Connect `theme_tells.json` (`followThroughRate` IC $t = +2.96$, `SILENT_SURGE`, `ROLLING_OVER`, `exitMode`) to `snipes.py` & `archetypes.py`. | `web/tools/snipes.py`, `web/tools/archetypes.py` | Setups in `SILENT_SURGE` themes are boosted, `ROLLING_OVER` themes are penalized, and exit plans adapt to theme `exitMode` (`FAST` vs `LET_RUN`). |
| **P1** | `P1-C` | Declutter `EdgeStockDrawer` above the fold: move legacy `READINGS` bars and 7 red breakout KPI tiles into Layer 2 `<details>`, fix hero chart right-rail label collisions (`STOP`/`AVWAP`) & `CONSTRUCTIVE 14/20 · WEAK 3/20` right-edge clipping, and reconcile Gate #2 vs `StockCharacter` volume text. | `web/src/views/today/edge/EdgeDrawer.tsx`, `web/src/views/today/edge/ArchPanel.tsx`, `web/src/views/today/edge/StockCharacter.tsx` | Opening `EdgeStockDrawer` shows `LpPanel`/`ArchPanel` $\rightarrow$ Hero Candle Chart above the fold with zero colliding or clipped labels. |
| **P1** | `P1-D` | Fix `F11TickGauge.tsx` quarter-arc bug (`0..50` $\rightarrow$ full `0..100` semicircle) and `EpScreen.tsx` (`G4DotWaffle` clipping, dumbbell overlap, short `Worth watching` scroll container). | `web/src/components/primitives/F11TickGauge.tsx`, `web/src/views/ep/EpScreen.tsx` | `F11TickGauge` spans full $180^\circ$ arc on `COMMAND`/`TODAY`/`MARKET`; `EP` screen shows all 84 waffle dots and full `Worth watching` table without clipping. |
| **P2** | `P2-A` | Replace repetitive 4-line boilerplate paragraphs on `SETUPS` `WATCH NEXT (12)` cards with 3-chip pass/fail tags; fix `RADAR` bottom-row overflow and `IPO` center-column right-edge `...` truncation; mute `.ebadge--weak` in dark mode. | `web/src/views/setups/SetupsScreen.tsx`, `web/src/views/radar/RadarScreen.tsx`, `web/src/views/ipo/IpoScreen.tsx`, `web/src/styles/` | `SETUPS` cards scan in 3 chips; `RADAR` fits `1600×1000`; `IPO` center column shows full base text; dark mode badges preserve visual hierarchy. |
| **P3** | `P3-A` | Consolidate 10 top-level nav tabs into 5 workflow tabs (`COMMAND · THEMES · SETUPS · FLOW · LAB`) with sub-view pills, and run `study_jlaw.py --preregister --force-prereg` & `--final` (`2025–2026` OOS). | `web/src/App.tsx`, `web/tools/study_jlaw.py` | 5 top-level workflow tabs; `jlaw_edges` 3-way cells evaluated out-of-sample and badged `PROVEN` or `NO EDGE`. |
