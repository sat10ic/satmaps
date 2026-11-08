> **Status (2026-09-26): BUILT — reference only.** Canonical plan: `SATMAPS_MASTER_SPEC_2026-09-26.md` (see its §9 index).

# HANDOFF — fix the uplift build + land the 2026-09-23 session

Author: Claude Opus 5.5 · Date: 2026-09-23 · Attribution-ID: `attr-satmaps-handoff-fix-0923-20260923-009`
**Audience: the coding agent.** Read this whole file first, then `DESIGN_UPLIFT_V1_2026-09-23.md` Part 0 (rules R1–R13, all binding here), Part A, and Part K.
**Scope:** (1) build the 2026-09-23 session; (2) fix the defects found in the review of `market_map_2026-09-22.html` (built 2026-09-23 17:23); (3) build the Focus Zone (Part K), which was not built; (4) add a daily call scorecard; (5) add entry-policy variants to the trade simulator plan. **Nothing else.** No new visuals (a "hero map" Part L is not approved yet).

---

## 0. Review evidence (what the owner saw)

Captured by Playwright at 1600×1000 (Haiku run, 2026-09-23), file `market_map_2026-09-22.html` (28.5 MB):

| # | Defect | Measured |
|---|---|---|
| D1 | READY bucket is not a shortlist | Setups screen: `556 names · 423 ready · 3 almost · 130 hidden`. TATAINVEST shows **ACT** while 10.0% below its trigger |
| D2 | Focus Zone (Part K) not built | no zone; only the old "Focus Mode" button |
| D3 | Absurd targets | TATAINVEST target ₹11,847 at px ₹682.25 (**82.6R**); ROLEXRINGS ₹1,349.9 at ₹172.50 (**57.7R**) |
| D4 | Trigger ladder and strength map unreadable | hundreds of overlapping symbol labels (R10 requires 0 overlaps) |
| D5 | Chrome too tall | first stock row starts at **y = 445px** on the radar view (limit ≤ 140px). The old DIRECTION block, tape row, "More tape metrics", sector pills and legend strips remain beside the new pulse strip, so "BEAR" appears 3 times |
| D6 | Jargon in Words mode | visible counts: RS63 7 · ADTV 8 · rVol 3 · AVWAP 2 · ACCEL 2 · T2T 1 (limit 0 each) |
| D7 | Wrong edge chip | an `MA pullback hit 11.2%` chip on a base-on-base row (ROLEXRINGS, TATAINVEST) |
| D8 | Layout glitches | the heatmap's BEAR plate covers the Financial Services header; the XP dial's text column is ~50px wide, so the inputs wrap one word per line; the new-listings strip draws candles ~90px tall across 1,000px |
| D9 | XP shows `check inputs` at 8.55 | `XP_SUSPECT_ABOVE = 60.0` (`build_theme_matrix.py:3011`) flags suspect if **any** session in history is > 60. The uplift spec B0 rule is: suspect only if a session equals the cap, or XP ≥ 100 for > 20 consecutive sessions |

What worked, so leave it alone: the XP fix (8.55 LOW, MidSmallcap 400), the pulse strip, regime clock, McClellan, A/D river, RMV strip removal, zero dimmed cards, Unidesk rows with the plain sentence, the corrected distance signs, and zero console errors.

---

## 1. Land the 2026-09-23 session (do this first)

1. Confirm the input exists: `data/bhavcopy/sec_bhavdata_full_23092026.csv` (verified present).
2. Surveillance: run `python SatMaps/tools/fetch_surveillance.py`. It is stale since 2026-09-05 and the UI says so. If NSE blocks the fetch, **do not retry in a loop**; log `surveillance fetch failed: <error>` and keep the stale chip.
3. Earnings feed: `ep_earnings.jsonl` covers filings up to 2026-09-21 only. Do not fabricate later filings. The Focus Zone's Delayed EP cohort uses what exists and states `earnings feed to 2026-09-21`.
4. Build: `cd SatMaps && python build_theme_matrix.py`. Confirm the output is `market_map_2026-09-23.html`, its header says `session 2026-09-23`, and the build log shows `BUILD EXIT 0`.
5. **Rebuild last** (R6): the final build happens after every fix below, and `mtime(html)` must be newer than every file in `ui/` and `build_theme_matrix.py`. Log both.

---

## 2. Fixes (in this order)

### F1 — READY means "can be bought tomorrow" (root cause of D1)
**Root cause:** `computeLevels` returns `entryState = 'at'` for **any** price below the pivot (`pastAdr < 0`), including one 10% below. The bucket rule (uplift A2) trusted `'at'`.

**Fix in `levels.js` (one place, R5):** add a state for "needs to rise":
```
pastAdr < −0.5                 → entryState 'below'   (needs to rise; entryPrice = pivot)
−0.5 ≤ pastAdr ≤ bands.at      → 'at'
(then extended / chase / wait unchanged)
```
- Buckets: READY = `'at'` or `'extended'`, plus the other A2 conditions. ALMOST = `'below'` or `'wait'`.
- The row sentence for `'below'` is `Needs +9.1% to ₹750.50`, never `Buy above`.
- `'below'` rows can never show ACT.

**Fixtures (add to `tools/test_levels.cjs`):**
| Case | Inputs | Expected |
|---|---|---|
| TATAINVEST (live 09-22) | px 682.25, pivot 750.50, adr20 3.0 | pastAdr = (682.25 − 750.50)/750.50 × 100 / 3.0 = **−3.03** → `'below'` → ALMOST · sentence `Needs +10.0% to ₹750.50` |
| edge | pastAdr −0.50 exactly | `'at'` |
| edge | pastAdr −0.51 | `'below'` |

**Check:** on the 09-23 build, log the READY count. It must equal the number of rows passing A2 with the new state. **Do not hard-cap READY.** The Focus Zone (F2) does the cutting.

### F2 — Build the Focus Zone (Part K, primary deliverable)
Build Part K exactly as written in `DESIGN_UPLIFT_V1_2026-09-23.md` (K1 cohorts incl. K1.1 earnings join and K1.2 Kedia IPO rules, K2 statuses, K3 card, K4 ranking/cap, K5 strip, K6 scoreboard, Checkpoint FZ).
- Placement: the **first thing** under the pulse strip on the Setups screen, and the Beginner Tonight step.
- **Start the K6 log with 2026-09-23** as its first date.
- ⛔ Owner gate FZ: send `FZ_tonight.png` and `FZ_copy_alerts.txt`, then wait.

### F3 — Target sanity (D3)
`planTarget` = "highest high of the 60 bars before the base" reads **unadjusted** history, so a pre-split high becomes the target.
1. **Corporate-action suspect flag** (builder, per row): any session in the lookback where `open / prev_close ≤ 0.55` or `≥ 1.80` **and** the bhavcopy `PREV_CLOSE` differs from the prior session's close by > 5% → `row.caSuspect = {date, ratio}`.
2. **Target guard:** set `planTarget = null` with the reason `prior high looks unadjusted (possible split/bonus on <date>) — no target` when `caSuspect` lies inside the target lookback, **or** `target > 2.5 × pivot`, **or** the implied `rr > 8`.
3. **Fixtures:** TATAINVEST (target 11,847, pivot 750.5 → 15.8× pivot) → null; ROLEXRINGS (1,349.9 vs 181 → 7.5×) → null. Also a normal case: target 1.3 × pivot with rr 2.1 → kept.
4. Log: the count of targets nulled by each of the three reasons.

### F4 — Ladder and strength map readable (D4)
- Only **Focus Zone names** (≤ 8) get a dot with a label.
- All other READY/ALMOST names are 4px unlabelled dots at 35% opacity, shown on hover only.
- The label-lane rule (A9) applies to the labelled set.
- **Check:** `overlapAudit` of all visible labels in both instruments = 0.

### F5 — Chrome ≤ 140px (D5)
- In Pro views, **delete** the DIRECTION block, the tape row ("breadth>50DMA, 60 sessions · flipped BEAR…"), "More tape metrics", the STRONGEST SECTORS pills, the LEADING ribbon and the colour-legend strip.
- The pulse strip (I1) is the only status row. Legends move into the `View` popover and hover tooltips.
- The Beginner stepper stays.
- **Check:** at 1600×1000 the first content pixel is at y ≤ 140 on radar, breadth, flow, cards and track. The regime word is visible exactly once.

### F6 — Words mode: zero jargon (D6)
Apply the A5 word map everywhere Words mode renders, including card rows, tooltips shown by default, and the heatmap tooltip.
**Check:** `bannedAudit` in Words mode for RS63, rVol, ADTV, HVC, AVWAP, T2T, ACCEL, `/@\d\/8/` = 0 each.

### F7 — Edge chip follows `planFamily` only (D7)
The chip reads `DATA.outcomes.families[map[planFamily]]`. A row's other `setups[]` tags never produce a chip. Quote the mapping table in the log.
**Check:** for every row, chip family = `planFamily`.

### F8 — Layout glitches (D8)
- BEAR plate: move it into the empty 40px band above the treemap, left-aligned; it must not overlap any sector header (overlap audit).
- XP instrument: dial left, value column `min-width: 180px` on the right; the inputs (`up45 · down45 · p10 · p20`, MBI) move into the hover. No word-per-line wrapping (overflow audit 0).
- New-listings strip: candle area max 48px tall × 160px wide per name; rows ≤ 64px tall.

### F9 — XP suspect rule (D9)
Replace `any session > 60` with the uplift B0 rule: suspect if **any session equals `_XP_CAP`**, or **XP ≥ 100 for more than 20 consecutive sessions**, evaluated over the whole series.
**Fixture:** a series with one session at 72 and the rest below 30 → not suspect. A series with 21 straight sessions ≥ 100 → suspect.

---

## 3. Daily call scorecard (new; answers "did yesterday's calls work?")

Create `SatMaps/tools/score_calls.py <prev_session> <session>`. It reads the previous session's payload rows (`planPivot`, `planStop`, `planFamily`, `rs63Pctile`, `adtvCr`, the entry state from the saved rows) and the new session's bhavcopy. It writes `design/data/call_scores.jsonl` (one line per session pair) and a short `design/REPORT_CALLS_<prev>_vs_<session>.md`.

**Metrics:**
- the universe median 1-day return and % up (the baseline);
- for liquid plan rows (`adtvCr ≥ 5`): median return, % up, triggered count (`high ≥ pivot`), stopped count (`low ≤ stop`);
- for triggered rows: median `close / max(pivot, open) − 1` (the result of buying the breakout);
- splits by RS band, entry state, family, and Focus Zone vs rest (once the zone exists).

**Must reproduce these numbers for 09-22 → 09-23** (computed 2026-09-23 by Claude from the 09-22 payload + `sec_bhavdata_full_23092026.csv`, EQ/BE/BZ):

| Metric | Value |
|---|---|
| universe median / % up | **+0.66% / 65.5%** (n = 2,571 matched) |
| liquid plan rows | n = **443**, median **+0.56%**, 63.7% up, triggered **219**, stopped **18** |
| RS 90+ liquid | n = 132, median +0.25%, 53.8% up |
| RS < 50 liquid | n = 61, median +1.04%, 73.8% up |
| triggered liquid, close vs fill | median **−0.05%**, **48.4%** closed above the fill |
| worst triggered | BLUESTONE −9.18%, CORDSCABLE −7.12%, PFOCUS −7.01% |
| HVC_RECLAIM (liquid) | n = 52, median −0.12%, 48.1% up (the only large family below zero) |

Small differences from row matching are acceptable (± 2 rows); explain any larger gap. Show the latest scorecard in the Track record screen as one line: `Yesterday's plans: +0.56% median vs market +0.66% · breakouts bought at the trigger: −0.05% median (48% closed above entry)`.

---

## 4. Trade-sim addendum: entry policies (plan only, do not run yet)

Yesterday, buying at the trigger intraday had no edge: the median result was −0.05%, and only 48% closed above the fill. The trade-edge plan (`TRADE_EDGE_16Y_PLAN_2026-09-23.md`) currently tests **only** that entry. `trade_sim_policies_v1.json` is **not yet frozen** (the file does not exist), so add these entry variants to v1 **before** freezing it:

| ID | Entry | Rule |
|---|---|---|
| E1 | intraday buy-stop (current) | as §4.2 of the plan |
| E2 | close confirmation | enter at the **close** of the trigger day only if `close ≥ pivot` **and** `close ≥ low + 0.7 × (high − low)`; stop and R from that close |
| E3 | retest limit | after a close above the pivot, place a limit at the pivot for the next 3 sessions; fill if `low ≤ pivot`; cancel otherwise |

Every exit policy P1–P6 runs with each of E1–E3 (18 combinations). Report them per family × regime alongside the others. The owner sees the file at Gate T0 before any run.

---

## 5. Order, gates, log

1. §1 steps 1–3 (data inputs)
2. F1 → F3 → F9 (maths first) + fixtures green
3. F5 → F6 → F7 → F8 → F4
4. F2 Focus Zone → ⛔ **Gate FZ**
5. §3 scorecard (09-22 → 09-23 reproduces the table)
6. §4 edit to the trade-sim plan (text + the not-yet-frozen policy file)
7. **Rebuild last** → `market_map_2026-09-23.html`
8. Re-capture at 1600×1000 (same shot list as the 2026-09-23 Haiku run: first load, first paint 300/800/1500ms, 4 Beginner steps, Pro breadth/flow/radar/cards/rrg/track/matrix, 3 row crops, the Focus Zone, the drawer) and a `report.json` with: chromeHeight per view, READY/ALMOST/hidden counts, Focus Zone count, label-overlap counts, the Words-mode banned-word counts, and console errors.

Log one JSON line per step in `design/MODEL_WORK_LOG.jsonl`, with `checks` holding the measured numbers, never "looks good".

### ✅ Done means
| Check | Threshold |
|---|---|
| header session | 2026-09-23 |
| READY contains no `'below'` rows; TATAINVEST in ALMOST | 100% |
| Focus Zone present, ≤ regime cap, every name passes its cohort rule | pass + owner quote |
| targets with rr > 8 or > 2.5× pivot | 0 |
| chromeHeight (radar, breadth, flow, cards, track) | ≤ 140px each |
| Words-mode banned words | 0 each |
| label overlaps (ladder, strength map, heatmap plate) | 0 |
| XP suspect on the 09-23 build | false unless the B0 rule fires (quote which) |
| scorecard 09-22 → 09-23 | matches §3 within ± 2 rows |
| console errors | 0 |
| build mtime newer than all sources | yes |

## Risks
- **F1 will shrink READY sharply.** That is the intended result; the owner has asked for fewer, better names.
- **F3 hides real targets too:** a stock that genuinely ran 2.5× will lose its target. That is acceptable until the corporate-action adjustment (data review Gate A4) lands.
- **One day is not evidence.** The 09-22 → 09-23 scorecard is one up-day in a BEAR/CHOP tape. The scorecard exists so the evidence accumulates daily; no rule changes on one day's result.
- The surveillance fetch may be blocked by NSE; the UI keeps showing the stale date honestly.
