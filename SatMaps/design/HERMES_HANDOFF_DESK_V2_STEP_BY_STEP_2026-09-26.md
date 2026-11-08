# HERMES HANDOFF — Desk V2, step by step (hand-holding edition)

Author: Claude Opus 5.5 · Written 2026-09-26 ~10:40 IST · Attribution-ID: `attr-satmaps-hermes-handoff-deskv2-20260926-001`
**Audience:** the Hermes coding agent, resuming after the owner paused it for Claude's orchestration pass.
**Specs this implements:** `DESK_V2_REBUILD_SPEC_2026-09-26.md` (the UI) · `SATMAPS_MASTER_SPEC_2026-09-26.md` (Engine/Lab) · ledger `ORCH_LEDGER_NUMBERS_2026-09-26.md` (what Claude's pass did).
**How to use this file:** do the steps **in order**. Each step lists exactly what to open, what to change, how to check it, and where to stop. **Do not skip a check. Do not start the next step until the current step's checks pass and its ledger line is written.**

---

## PART A — Where things stand when you pick up

### A.1 What Claude's pass changed (all in the working tree, uncommitted)
| File | Change | Verified by |
|---|---|---|
| `ui/js/breadth_command.js` | ratio dial fixed domain 0–4 with a 1.0 mark and labelled needles; net-breadth needle fixed (`gaugeRad` = angle − 90°); regime clock → horizontal dated timeline (+ its CSS injected by `injectV2Styles()`, including an override of the legacy `.bc-seg{position:absolute;inset:0}` that painted a full-page red block); sector name / n= no longer overlap; heartbeat date axis + band legend; "worked" → "hit"; "pin pin" → one "pin date" label | `node tools/breadth_command_test.cjs` 92/92 (test line 464 updated to the correct −π/2), `test_breadth_sector` 42/42, `test_breadth_math` 33/33, `breadth_flow_test` 169/169 |
| `ui/js/app.js`, `ui/js/card.js`, `ui/css/app.css` | radar rows collapsed by default; track aggregate shows one line when nothing has closed; New-listings developer text moved into a `title` tooltip; no edge chip for unmapped families; no cleanliness meter when chopscore is missing; the map view has its own caption; the closed drawer is `visibility:hidden`; "1 session" grammar | `test_levels` 96/96, `tracktab_test` 52/52 |
| `tools/pa_probe.cjs` | clicks a row before reading its mini chart (rows no longer auto-expand) | not run (needs a live build) |
| `tools/trade_sim.py` + `tools/test_trade_sim.py` | **simulator rebuilt:** exits walked from the fill bar; no base_hi fake target; spec policies P1–P7; horizon 70; gross + net R | `python tools/test_trade_sim.py` → ALL PASS |

**Preview artifact:** `market_map_preview_orch.html`, built with `--no-history` so it doesn't touch history. **The production artifact `market_map_2026-09-25.html` was NOT rebuilt by Claude**; your first production build is Step 0.6.

### A.2 Measured after Claude's pass (preview, session 2026-09-25)
Radar page 9,849 → **5,321px**. Strings "Nifty 50 unavailable", "no history for this setup type", "chop score not computed", "pin pin", "1 sessions": **all 0**. Console errors 0. Numbers in `ORCH_LEDGER_NUMBERS_2026-09-26.md` §2.

### A.3 Known problems you inherit (fix in Step 0 unless noted)
1. **Words → Tonight is 28,043px tall.** Cause: your earlier change "Cards as the default view (Pro classic, Words step 1)" appends the full sector-cards grid ("Every name tonight, by sector", `app.js` ≈ line 3960) under Tonight. This contradicts Desk V2 and is the single worst overload on the page.
2. **Session key mismatch (D0):** the built file for 2026-09-25 still contains one `"session":"2026-09-24"` key next to three `"2026-09-25"` keys.
3. **`tierForCard` TypeError** when clicking the plain "cards" view: `Cannot read properties of undefined (reading 'D') at tierForCard` (your heatmap.js lane).
4. **`tools/ir_ui_probe.cjs` expects the old New-listings strings** (≈ lines 114–126, 312, 363, 366, 539–540), which are now tooltip-only. It will fail until updated.
5. **The build crashes on a Windows console** (`UnicodeEncodeError` on `₹` in `fz_explain_empty_cohorts`, `build_theme_matrix.py` ≈ line 6289) unless `PYTHONIOENCODING=utf-8` is set.
6. From Claude's visual review of the final preview: the ratio dial needles are drawn ~15px long and ticks 1/2/3 are missing (partial fix; the dial is deleted in Step 5); the legend swatches are grey instead of the regime colours; the thrust lamps never light.
7. Your own open items: the card-collision probe (2,085 collisions, `heatmap.js`); `since flagged` blocked (the zone log has no price).
8. **Engine:** the old `REPORT_EDGE_TABLE_2026-09-26.md` verdict is **INVALID** (pre-fix simulator). The rebuilt simulator's 20k sample took the FIRST 20,000 rows in file order: not random, not deduplicated, no regime. It is not evidence. See Part C.

---

## PART B — Ground rules (read before any edit)
1. **One writer.** Only you build. Never two builds at once. Every build command:
   ```
   cd /c/Users/satta/Downloads/koreanguy/SatMaps
   PYTHONIOENCODING=utf-8 python -u build_theme_matrix.py --file ../data/bhavcopy/sec_bhavdata_full_<DDMMYYYY>.csv --out market_map_<YYYY-MM-DD>.html
   ```
   Use `--out market_map_preview_<name>.html --no-history` for trial builds.
2. **Every check states the session it proved**, e.g. "session 2026-09-25 (payload `DATA.session`)", never just the filename.
3. **Rebuild last:** before calling a step done, the artifact's mtime must be newer than every file in `ui/` and `build_theme_matrix.py`.
4. **Delete before add** (Desk V2 §8.2). Where a step says delete, delete; don't hide with CSS unless the step says so.
5. **No self-signing** of Steps 3, 4, 5 and 7 (look-and-feel gates). They stop for Claude's review, then the owner's quoted approval.
6. **Never touch ports 8181 / 4173.** No git commits unless the owner asks.
7. **After every step:** append one line to `ORCH_LEDGER_NUMBERS_2026-09-26.md` §4 (time · step · result · evidence path) and one JSON record to `design/MODEL_WORK_LOG.jsonl` with the real wall-clock time (`datetime.now()`, never typed by hand).
8. **The audit tool:** copy Claude's scratch script into the repo as `tools/desk_audit.cjs` (Step 0.5). Run it after every build:
   ```
   NODE_PATH=/c/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules node tools/desk_audit.cjs views/audit/<step> <artifact.html>
   ```

---

## PART C — The steps

### Step 0 — Housekeeping (no new UI)
| # | Do exactly this | Check |
|---|---|---|
| 0.1 | **Remove the sector-cards grid from Words → Tonight.** In `app.js` find the block that sets `head.textContent = "Every name tonight, by sector"` (≈ line 3960) and the code that mounts it on the Words s1 step. Stop mounting it on s1. The cards grid stays reachable only from Pro → `View ▸ classic cards` | the audit shows W1 page height **≤ 3,500px** (it was 3,457 before your change) |
| 0.2 | **D0 session key.** `grep -o '"session":"[0-9-]*"' market_map_2026-09-25.html` → find which payload block writes the stale 2026-09-24 value (search `build_theme_matrix.py` for `"session"` assignments; likely a block reading the previous session's snapshot). Make every block write the build's own session, or rename that key to what it really is (e.g. `"sourceSession"`) | the grep shows **one** distinct session value |
| 0.3 | **Fix the `tierForCard` TypeError** (heatmap.js): guard the missing object and find why it is undefined for plain cards | click Pro → View → classic cards; **0 console errors** |
| 0.4 | **Update `tools/ir_ui_probe.cjs`** so it reads the New-listings strings from the `.nl-head` `title` attribute instead of visible text (lines listed in A.3.4) | the probe passes on a preview build |
| 0.5 | **Create `tools/desk_audit.cjs`** by copying `C:/Users/satta/AppData/Local/Temp/claude/C--Users-satta-Downloads-koreanguy/7e87f92a-1c39-4f65-84a1-e17482df0771/scratchpad/audit.cjs`. Add three checks: (a) repeated adjacent word in any control's visible text (catches "pin pin"); (b) text concatenation must include child elements (the scraper once reported blank "Risk if stopped" lines because it skipped `<b>`/`<span>` children); (c) a fail if any §8.3 developer string is visible (regex in Desk V2 §8.3) | it runs on the preview and prints per-screen JSON |
| 0.6 | **Production rebuild** for 2026-09-25 (Part B.1 command), then `node tools/pa_probe.cjs`, `node tools/test_levels.cjs`, `node tools/breadth_command_test.cjs`, and `desk_audit.cjs` | all pass; session proved; ledger line |

**Stop and report to the owner:** Step 0 results (5 lines). Continue only if they say go.

### Step 1 (Desk V2 D1) — Deletions that need no replacement
Delete only these now. Items whose replacement comes later (the Focus cards K3, the pulse strip K9, navigation K10, breadth dials K8) wait for their steps.

| Kill | Where (anchors) | Delete |
|---|---|---|
| K1 | `app.js` Tonight s1 builder: the brief paragraphs (≈ line 4031, keys `brief-breadth`, `brief-participation`, `brief-shortlist`), the heatmap mount on s1 (the "BEAR" plate + treemap on Tonight), the breadth sparkline under it, the `s1-btn-goto-map` button (≈ line 4099) | these blocks and their mount calls; keep the functions if other views use them |
| K1b | the New-listings strip on Tonight (`nl2StripHtml`, ≈ line 8567) | unmount from Tonight; it moves to Explore → All setups in Step 5 (keep the function) |
| K4 | radar list (`app.js` ≈ lines 2620–2720 plus `card.js` row/expanded-card builders): the **trigger ladder**, **strength map**, **heat bar**, **`L T B E` lights**, the `1R … 2R … 3R … first overhead` row line, the **duplicate target line**, the **`Q nn@n/8`** chip on rows | removed from radar rows and the page header (the Q score moves to drawer Details in Step 4) |
| K6 | Watchlist s4 (the old card design; the "record ends …" and "on list 0 consecutive published sessions" lines) | the s4 content; it becomes Explore → All setups with a Watch filter in Step 5. Until then s4 shows one line: `Watchlist moves to Explore → All setups (Watch filter).` |
| K11 | copy everywhere: `worked` → `hit`; remove `n=` asides and field names (`vsNiftyPct`, `rmvR`, …) from visible text | grep the built HTML's visible text: 0 hits |

**Checks:** `desk_audit.cjs` — W1 page height ≤ 2,200px; radar ≤ 3,000px; 0 developer strings; 0 console errors; tests from 0.6 pass. Screenshots of W1, W4 and Pro radar into `views/audit/step1/`.
**Stop:** Claude reviews the screenshots (owner forwards them). Do not start Step 2 before the "go".

### Step 2 (D2) — MBI market health (builder + data only, no UI yet)
1. In `build_theme_matrix.py`, find where breadth series are built (`grep -n "series\[\"up4\"\]\|compute_mbi" build_theme_matrix.py`). Add per-session counts over the **same universe as the MBI source** (the whole mapped EQ universe, as today):
   - `above10`, `below10`, `above20`, `below20`, `above50`, `below50`, `above200`, `below200` (counts, not %);
   - `up45` / `down45` (1-day return ≥ +4.5% / ≤ −4.5%; **4.5, not 4**);
   - `newHighs52w` / `newLows52w`.
2. Compute the six columns and day colour exactly per Desk V2 §4.1–4.2:

   | Column | GREEN | WHITE | RED |
   |---|---|---|---|
   | ratio10 = above10/below10×100 | > 75 | 50–75 | < 50 |
   | ratio20 | > 75 | 50–75 | < 50 |
   | ratio50 | ≥ 85 | 60–85 | < 60 |
   | ratio200 | ≥ 85 | 60–85 | < 60 |
   | NH vs NL | NH ≥ 2×NL | between | NL > NH |
   | r45 = up45/down45×100 | 200–400 (> 400 = ORANGE, counts +1) | 50–200 | < 50 |

   Score +1 / 0 / −1 per column. Sum ≥ +3 → GREEN; ≤ −3 → RED; else carry the previous colour and mark `carried: true`. Warning = ≥ 3 columns red.
3. Emit `DATA.breadth.mbiDays` = the last 60 sessions: `[{date, cols:{r10,r20,r50,r200,nhnl,r45}, colours:{…}, score, dayColour, carried, warning, flip}]`.
4. **Fixtures** `tools/test_mbi.py`: one synthetic session per rule (a GREEN sum +3, a RED sum −3, a WHITE carried from GREEN, a warning day with exactly 3 red, r45 = 450 → ORANGE counts +1, NL > NH → red, a zero denominator → column null with the reason `no stocks below the average` and scored 0).
5. `Assumption:` the ratio10 / ratio200 / NH-vs-NL thresholds are Claude's fill-ins (Desk V2 §4.1). Put them in one constants block `MBI_THRESHOLDS` with that comment.

**Checks:** fixtures pass; a preview build; `DATA.breadth.mbiDays.length == 60`; print the last 5 days to the log and quote them in the ledger.
**Stop:** report the last 5 days (date · colour · score · warning) to the owner. Continue on "go".

### Step 3 (D3) — the TODAY screen (the core of Desk V2)
**Read Desk V2 §3 fully first. The ASCII wireframe is the done-test.**
1. **New module** `ui/js/today.js`. Register it in the build bundle: `grep -n "scripts_bundle" build_theme_matrix.py` and add `today.js` after `card.js` and `levels.js` (it uses `computeLevels`). Confirm in the browser console: `typeof renderToday === "function"`.
2. **New host** in `ui/html/shell.html`: `<main id="today" data-el-wrap="today">…</main>` placed right after the header.
3. **Render exactly the manifest elements** T0, T1, T2, T3, T4, P0, P1…P8, M0, M1…M6, R1 (Desk V2 §3 table), each with a `data-el="<id>"` attribute:
   - **T1/T2/T3** from `DATA.breadth.mbiDays` (Step 2) + `DATA.regime`. T2 = the fixed sentence table Desk V2 §4.4, keyed by `dayColour` × regime.
   - **P rows** from the Focus Zone rows (the same source `renderFocusZone`, `app.js` ≈ line 2927, uses; reuse its selection and ranking, **not its markup**). Each row = `symbol · family short · RS (Numbers) / "top n%" (Words) · 40×16 sparkline (last 20 closes via getStockCandles) · one sentence (style verb + trigger + stop + shares + ₹ risk from computeLevels(row,{entryStyle})) · ▸`. **Copy all alerts** = the same text the Focus card's Copy alerts produces, joined for all rows.
   - **M rows** from `design/data/journal.jsonl` via the payload (if the builder doesn't carry it yet, show the empty state `No open positions. Log a trade from any plan row.`; Step 6 wires it).
   - **R1** from `design/data/call_scores.jsonl` (the last pair) and `focus_zone_log.jsonl` (the record line; `too early (n)` while n < 30).
4. **Make TODAY the landing** for both modes. The Words / Numbers toggle changes wording only.
5. **Delete now (their replacements exist):**
   - K3: the big Focus cards on the daily path (`renderFocusZone` stays for Explore → All setups if needed);
   - K9: the pulse strip (`#pulse-strip`, `shell.html` ≈ line 109; `pulseItemsHtml`, `app.js` ≈ line 3818). Its content lives in T0/T1;
   - K10: the 4-step stepper (`shell.html` lines 113–116, `.step-btn`), the Pro view-button bar (`shell.html` lines 37–43) and the window buttons on the daily path. Keep the view renderers; Step 5 routes to them from the Explore menu. **Until Step 5, add a temporary `Explore ▾` menu in T0 listing the old views** so nothing becomes unreachable.
6. **`ui/desk_manifest.json`:** list every allowed `data-el` on TODAY. Extend `desk_audit.cjs` with `--manifest`: a visible element on TODAY without a manifest id (or a `data-el-wrap` ancestor) → fail.

**Checks (all must pass):** TODAY page height ≤ 1,000px at 1600×1000; ≤ 45 visible numbers; 0 manifest violations; 0 developer strings; font ≥ 12px; 0 console errors; every P-row number equals `computeLevels` (a Node check over the payload rows); screenshots `views/audit/step3/today_words.png`, `today_numbers.png`, `today_empty_plan.png` (force 0 zone names), `today_3rows.png`.
**Stop:** ⛔ Claude compares the screenshots to the Desk V2 §3 wireframe **element by element**; then the owner. No self-signing.

### Step 4 (D4) — the drawer
Rebuild the drawer content (`shell.html` ≈ line 515 `#drawer`, plus the drawer render code in `app.js`) in the exact order of Desk V2 §6: header → chart (120 bars, 10/20 EMA, trigger/stop/target, ≤ 4 annotations, R-ladder) → WHY (≤ 3 bullets) → PLAN (4 lines) → Alerts (3 lines + Copy) → Drop if (1 line) → actions (Log trade · Watch · Skip) → `Details ▾` (collapsed: Q-score, stop room, liquidity, theme rank, shadow chips). Delete the old drawer tiles (the `.d-card` grid, `shell.html` ≈ lines 562+) and the old "computed base levels" boxes.
**Checks:** opening any P row shows the drawer with 0 audit violations; drawer height ≤ 1,000px with Details collapsed; the target appears **once**; screenshots of 3 drawers (EP, a breakout, an IPO if present).
**Stop:** ⛔ Claude review → owner.

### Step 5 (D5) — Explore menu + the Breadth page rebuild
1. **Explore ▾** (in T0) lists: Map · Breadth · Themes · All setups · Track record · Flow · RRG · Matrix · Data health. Each opens its existing renderer on its own page, with a back link to TODAY.
2. **All setups** = the radar list after Step 1's deletions, plus tabs `Ready · Almost · Not tradeable · Watch · New listings` (New listings = the `nl2StripHtml` content).
3. **Breadth page:** rebuild per Desk V2 §5 in this order:
   - MBI 20-day table (from Step 2);
   - % above 50/200 DMA (lines, 253 sessions, date axis);
   - XP line with band shading;
   - Stockbee 5/10-day ratio lines with a 1.0 reference;
   - NH−NL bars + the Fosback HL Logic line (10-day mean of min(NH%, NL%));
   - McClellan (keep);
   - sector participation strip (keep);
   - regime timeline (keep, Claude's fix).

   **Then delete** K8: the XP dial, the A/D river, the thrust-lamp grid + ratio dial, the net-breadth gauge and the participation ridgelines. Every chart gets a date x-axis, a y-axis with units, threshold bands and a one-line meaning.
4. **Data health** page: the surveillance age, the build session, the stale warnings that used to sit in the pulse strip.

**Checks:** every Explore page opens with 0 console errors and 0 developer strings; the Breadth page has 8 blocks, each with a date axis (the audit checks the axis-label count); screenshots of each Explore page.
**Stop:** ⛔ Claude review → owner.

### Step 6 (D6) — Positions (journal + next-action engine)
Implement master spec §5.3:
- the journal form (Log trade from a P row, the drawer or an M row);
- `design/data/journal.jsonl` append (the file is written by a small local Python helper run at build time, since the HTML is offline; the form produces a line to copy until then. `Assumption:` Claude's interim design; ask the owner if they prefer a paste box);
- the nightly position engine in the builder with the 7 next-action rules and **7 fixtures** (`tools/test_positions.py`);
- M rows on TODAY.

**Checks:** fixtures pass; a synthetic journal with 2 positions shows the 2 correct actions on TODAY.

### Step 7 (D7) — the owner gate
Send the owner the TODAY, drawer, Explore → Breadth and All setups screenshots plus the audit JSON. Log their quoted words in `GATE_CHANGELOG.md`. Only then is Desk V2 done.

---

## PART D — The Engine lane (can run in parallel with Steps 1–2; it touches no UI files)
1. **Regime join:** the signal tape has no regime column. Join `history/regime_16y.parquet` `regime_fc` by signal date inside `tools/trade_sim.py` (read-only join; record which column was used).
2. **Episode dedup:** one signal per `sym × family` within 10 sessions (master §4.1.3, data review Gate C).
3. **Full run**, not `--limit`: all deduplicated signals; E1–E3 × P1–P7; write `history/trades_16y.parquet`.
4. **Edge table v2** (`tools/build_gate_tables.py` or a report script): per family × regime × style × policy, validation (2020 → cutoff) mean net R with a 90% block-bootstrap CI (by calendar month), plus subsets `rs63_pctile ≥ 90`, `adtv ≥ ₹5 Cr`, and liquidity buckets. Write `design/REPORT_EDGE_TABLE_V2_<date>.md`. Mark `REPORT_EDGE_TABLE_2026-09-26.md` as `INVALID (pre-fix simulator)` at its top.
5. **Stop:** the owner decides what to do with the verdicts. Nothing in the UI changes on this lane's results without the owner's approval.

---

## PART E — If you get stuck
- A check fails and the cause isn't obvious within 20 minutes → stop, write what you tried in the ledger, and report. Don't paper over it with CSS.
- A spec line is ambiguous → pick the reading closest to Desk V2 §1 (one screen, sentences before charts, nothing "not computed"), log it as `DEC-…` in `AUTONOMOUS_DECISIONS_2026-09-26.md`, and mark it for owner review. **Look-and-feel gates are never self-signed.**
