> **Status (2026-09-26): STATE SNAPSHOT — absorbed into master §2 and Waves 0–1.** Canonical plan: `SATMAPS_MASTER_SPEC_2026-09-26.md` (see its §9 index).

# SatMaps — pause handoff (2026-09-26)

Audience: the next coding agent. The owner asked to stop mid-pass. Do not start `SELF_LEARNING_GATES_AND_GROKBOT_V1_2026-09-24.md` until the items in §3 are done, and do not build that stack at all until its own S0 prerequisites pass (§4).

Binding rules remain `DESIGN_UPLIFT_V1_2026-09-23.md` Part 0 (R1–R13). The hero-map spec is `HERO_MAP_AND_ENTRY_STYLES_2026-09-24.md`.

---

## 0. What to open

The page that matches the source is **`SatMaps/market_map_2026-09-25.html`**, written 2026-09-26 00:57. It is newer than `ui/js/app.js`, `card.js`, `levels.js`, `heatmap.js`, `ui/html/shell.html`, and `build_theme_matrix.py`.

Session inside the file: **2026-09-25**. Bhavcopies on disk: `data/bhavcopy/sec_bhavdata_full_24092026.csv` and `sec_bhavdata_full_25092026.csv`. A fetch for `26092026` returned HTTP 404. Nothing downloads the next file by itself.

Words mode still opens on Tonight. The market map is **Numbers → map**. The old ticker grid is **View → classic cards**.

---

## 1. Already in that HTML

| Item | State |
|---|---|
| 23 Sep handoff maths | `below` entry state, absurd-target guard, XP suspect = cap or 21 sessions ≥ 100. Scorecard 22→23 matches the table (liquid n=443, median +0.56%, triggered 219, close-vs-fill −0.05%, 48.4%). |
| Focus card rows | Last 5 days, WATCH, ALERTS, ENTRY, STOP, SIZE, EXIT, DROP IF are on the card face. |
| One status when the close is through the trigger | `fzStatus` returns **Extended — wait** (not green Breakout today). The entry line says "Not a buy tonight" and names the re-arm when one exists. |
| Wide stops out of the zone | `stopBand === "wide"` fails the zone gate in `card.js` and `build_theme_matrix.py`. 25 Sep zone is 3 names (BEAR cap): DIVGIITTS, SUNDRMFAST, COFORGE. AARTIPHARM is not in it. |
| WATCH copy | Three short sentences, stacked with `<br>`, not the old "volume-under-1× rule is relaxed" line. |
| Entry-style maths | `computeLevels(row, {entryStyle})`. Fixtures in `tools/test_levels.cjs`: E1/E3 entry 100, 375 shares, ₹2,250; E2 entry 101.50, 369 shares, ₹2,767.50. 96 passed. Default is E2 in CHOP, E3 in BEAR, E1 in BULL, labelled not validated. `scLevels` reads `DATA.regime.regime`. |
| Map button | Pro view `cards` renamed to `map` and calls `renderHeatmap`. Strata on by default (`localStorage` key `satmaps_strata`). Legend text: `top: today · strips: 5 days \| 1 month`. |
| Policy draft | `design/data/trade_sim_policies_v1.json` is unfrozen, 18 combinations, not run. `tools/trade_sim.py` does not exist. |

25 Sep zone log (`design/data/focus_zone_log.jsonl`):

| Name | Status | Trigger | Stop |
|---|---|---|---|
| DIVGIITTS | Trigger tomorrow | 1159.70 | 1105.00 |
| SUNDRMFAST | Trigger tomorrow | 1190.30 | 1166.00 |
| COFORGE | Trigger tomorrow | 1803.40 | 1758.10 |

RS-leader and Young IPO still place nobody. The build log says why (stop refused, too far under the 52-week high, thin turnover, or no measured IPO base).

---

## 2. Coded, not looked at after the 00:57 rebuild

The last screenshots are from **before** that rebuild (`views/build_checkpoints/HANDOFF_0923/16_pro_map.png` and `17_focus_agree.png`). 16 was Words → Tonight, not Numbers → map. Do not treat them as proof.

Check these on `market_map_2026-09-25.html` at 1600×1000 before calling the gap list closed:

1. **Numbers → map** is the treemap, with week and month strips on tiles at least 24px tall, and the strata legend. The old ticker boxes are only under View → classic cards.
2. Click a sector bar (L1), then an industry bar (L2). Breadcrumb `All › sector › industry`. Esc steps back one level. Tiles that grow show the sparkline (B), then the RS ring and trigger chip (C). Tier D's style line is only partly drawn.
3. A name whose close is above its trigger shows **Extended — wait**, badge **WAIT**, and an entry line that does not also say Breakout today. DIVGIITTS on 25 Sep is **under** its trigger (Trigger tomorrow / READY), so it does not prove this.
4. ENTRY on a BEAR name starts `Style: E3 Buy the retest (default for this tape · not validated)`.
5. WATCH is three separate lines, not one machine sentence.
6. Console errors are 0.

---

## 3. Left to do — hero map (`HERO_MAP_AND_ENTRY_STYLES_2026-09-24.md`)

Finish in this order. Rebuild only at the end (R6).

1. **Tier content is incomplete.** `drawTier` in `ui/js/heatmap.js` draws a sparkline, an RS ring, and a coarse trigger chip. It does not yet draw the status pill, the Pro `RS · RV` line, the Words equivalents, the Tier D rupee/ADR line, or the entry-style line. Labels must stay inside the main (72%) band. Fade tier content in over 150ms after the spring settles. Values do not animate.
2. **Checkpoint HM was not run.** Need, at 1600×1000: `HM_strata_L0.png` (Pro and Words), `HM_L1_healthcare.png`, `HM_L2_pharma.png`, clips `HM_zoom_L0_L1.webm` and `HM_zoom_L1_L2.webm`. Then the table in the spec: band colours ΔRGB ≤ 6, tier counts, sparkline = last 20 closes, RS ring ±1°, trigger-chip text, overlap 0, contrast 0 failures, draw ≤ 8ms, zoom fps median ≥ 55. Stop for the owner's quoted approval. Silence is not approval.
3. **Drawer / R-ladder.** The entry tick must move to the style's `entryPrice` and be labelled `E2 max` or `E3 limit`. Not done. `ui/js/chart_tv.js` `rRailEntries` still labels it "Entry".
4. **Scorecard styles.** Extend `tools/score_calls.py` with E1/E2/E3 outcomes and the Track line `Last 20 sessions: …` or `too early (n<200)`. Not done. `payload.trackRecord` is still generated 2026-09-22; the build warns it is stale.
5. **Map is easy to miss.** Words mode hides the view buttons and opens on Tonight. If the owner stays in Words, they still see step 2 Map (the treemap) and never the Numbers button. Say that in the UI, or make Numbers → map the first screen a new visitor gets without hunting. The caption "one card per name" must not sit on the treemap.
6. **No nightly fetch.** Download `sec_bhavdata_full_DDMMYYYY.csv` from `https://archives.nseindia.com/products/content/` (browser User-Agent; NSE rejects the default). Then `python build_theme_matrix.py`. 26 Sep was 404 when tried. Surveillance chip is still `as_of=2026-09-23`.

---

## 4. Do not start yet — self-learning gates and Grokbot

`SELF_LEARNING_GATES_AND_GROKBOT_V1_2026-09-24.md` is design only. S0 is unmet:

| Prerequisite | State |
|---|---|
| Data-review Gate A | Queued. 10,894 rows jump more than 5 percentage points across a corporate action. |
| Data-review Gate C | Queued. Signal tape exists; membership is not reproducible. |
| `history/trades_16y.parquet` | Missing. `tools/trade_sim.py` missing. Policy file is an unfrozen draft. |

No `config/gates.json`. No edge table. The nightly page must keep building without an agent. The stop sweet-spot in that spec is what would judge "18% is too wide" properly. The zone filter above is only the existing wide band (stop wider than 2.5 ADR, or 3.5 for IPO/EP), not that sweet spot.

---

## 5. First commands for the next session

```
node SatMaps/tools/test_levels.cjs
```

Expect `RECEIPT: 96 passed, 0 failed`.

Open `market_map_2026-09-25.html`, switch to Numbers, click **map**, and run the six checks in §2. Fix only what those checks fail. Then finish §3.1–3.3 before any new design.
