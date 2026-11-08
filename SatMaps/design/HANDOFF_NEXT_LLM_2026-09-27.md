
> **SUPERSEDED 2026-09-28** by `SATMAPS_V1_CONSOLIDATED_SPEC_2026-09-28.md` (owner). Section 5 (the visual pack) moved to its §6.1. Keep this file only as an interrupted-work snapshot.
# Handoff to the next coding LLM — SatMaps, where the orchestrator stopped (2026-09-27 ~17:30 IST)

Attribution-ID: attr-satmaps-orch-handoff-20260927-001
Written by: Claude Opus 5.5 (orchestrator). Reason: the owner asked for a handoff. All Sonnet lanes hit the account session limit at ~17:20 (it resets 21:30 IST), and three agents died mid-task.

## 0. Read first (binding)
1. `../STANDING_INSTRUCTIONS.md` and `../AGENTS.md`: exact markers (Certain / Likely: / Assumption: / Unverified:), mandatory `Risks:` line, terse replies, a work-log record per task in `design/MODEL_WORK_LOG.jsonl` with your real model id + an `Attribution-ID:`.
2. **Never touch ports 8181 / 4173.** Never spend OpenRouter credits. No logins, no auth-token extraction. No git commits unless the owner asks. Look-and-feel gates are closed only by the owner's quoted words.
3. Build command (always this form; `py -3.12` lacks pyarrow and silently drops history):
   `cd SatMaps; $env:PYTHONIOENCODING='utf-8'; & 'C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe' -u build_theme_matrix.py --file ..\data\bhavcopy\sec_bhavdata_full_25092026.csv --out market_map_preview_signal.html --no-history`
   About 12 minutes. One writer at a time. Never overwrite `market_map_2026-09-25.html` without the owner's OK.
4. Audit: `$env:NODE_PATH='C:\Users\satta\Downloads\koreanguy\unidesk_terminal\node_modules'; node tools/desk_audit.cjs <outdir> market_map_preview_signal.html`. It opens the TODAY screen, all Explore screens and the drawer, and exits non-zero on failure. Then look at the screenshots yourself. A green audit is not done.

## 1. Owner decisions PENDING (ask; don't assume)
| # | Question | Blocks |
|---|---|---|
| D1 | Can the owner buy at the **closing price** (NSE post-close session 15:40–16:00, broker Fyers)? If not, E2 is judged on the next-open fill and its edge mostly vanishes (+0.29R at the close vs +0.01R at the next open). | Engine fix 4, any E2 promotion |
| D2 | OK to **download NSE corporate-actions history** (bonus/split/rights CSV from nseindia.com, a few MB)? Otherwise use the gap-inference fallback. | Engine fix 5 |
| D3 | The buyable-zone anchor: `close ≤ EMA21(high) + 1×ATR`? (the digest is ambiguous) | Feature integration |
| D4 | The PrimeTrading cycle-counter "reset after 4 days" input is unused in its own Pine; we use the single-bar reset. Confirm. | cycleDay field |
| D5 | Newsprint visual direction: the owner has not closed the gate yet; send screenshots. | Canonical rebuild |
| D6 | Regime band opacity: the add-on says 10%, two locked breadth tests assert 6%. Which one? | Breadth styling |

## 2. State of work

### 2.1 Engine core — **NOT SAFE** (`design/ENGINE_CORE_AUDIT_2026-09-27.md`)
- `config/gates.json` encodes run #9 on `r_geo_floored` (gross, no costs, wrong for partials) → 172 KEEP / 60 after the ladder. The correct basis is `net_r_floored` (run #7): 74 KEEP / 458 REJECT / 98 INSUFFICIENT.
- The edge is fragile:
  - 45 of 74 cells lose money in 2010–19;
  - chance alone predicts about 27 KEEPs;
  - BH q=.05 leaves 18, Holm leaves 5 (all BASE_ON_BASE/BULL/E2).
- **Prices are unadjusted for corporate actions.** The orchestrator verified this: INFY −51%/−50%/−49% on 2014-12-02 / 2015-06-15 / 2018-09-04; RELIANCE 2017-09-07, 2024-10-28; WIPRO 2017-06-13, 2024-12-03 (`history/panel_16y.parquet`, `c` vs `prev_close`).
- Also missing: a circuit rule (8.3% of E2 stop exits land on locked bars); the BZ series is included; the spec's leakage/replay/ablation tests were never run.
- The UI does **not** read gates.json (verified by grep). Keep it that way: at most show "research only — not a measured edge".
- **Do the audit's §9 minimal fix list in order** (after D1/D2):
  1. rebuild cells on net_r;
  2. ladder on validation;
  3. discovery-sign + BH;
  4. E2b next-open arm;
  5. corporate actions;
  6. circuit + BZ;
  7. freeze + leakage-shift + replay;
  8. then re-stamp gates.json;
  9. then Gate T0/SL1 to the owner.

### 2.2 Lab lane (spec §7.1–7.2; queue in `design/lab/queue.json`, 82 rows, verified)
| File | State | Next |
|---|---|---|
| `tools/lab_harness.py` (23 KB, compiles) | **Interrupted.** The row-1 self-check reproduced the V4 numbers exactly; `design/lab/results/row_01.md`, `row_29.md` exist, `design/lab/ledger.jsonl` started; **row 31 not run; `tools/test_lab_harness.py` missing.** It did NOT yet receive the post-audit instructions. | Apply them: outcome = `net_r_floored`; keep = val ciLo>0 AND n≥250 AND discovery mean>0 AND BH q=.05 (report Holm too); flag/exclude trades whose window contains a symbol close/prev_close ≤ −0.35 (corporate-action proxy), report raw + excluded; banner every result "VOID FOR DECISIONS — engine rebuild pending". Write the tests; run rows 1, 29, 31. |
| `tools/trade_sim.py` + `tools/test_trade_sim.py` (both **untracked in git** — no baseline) | **Interrupted** mid-implementation of P8/P8h/P9/P10 + `partials="1/3@2R"`. Tests: all pass **except `F7 realized_R = +1.4099`** (P8 trend-ride fixture, `test_trade_sim.py:130–142`). | Fix F7 (fixture math or implementation; hand-compute), confirm P1–P7 outputs unchanged (regression), finish P9/P10/partials fixtures. Spec: master §7.2 rows 39/40/75, `design/knowledge/PRIMETRADING_DIGEST_2026-09-27.md`, Stockbee 3-close rule. No look-ahead; close-based exits fill at the next open; gaps fill at the open. Do NOT run the 16y sim until the engine fixes land. |
| `tools/lab_overlays.py` + `tools/test_lab_overlays.py` | **Interrupted** at the smoke-run step; the agent reported 29/29 hand checks passing, but `python tools/test_lab_overlays.py` currently fails with `ModuleNotFoundError: No module named 'lab_overlays'` (an import-path issue — add `sys.path.insert(0, os.path.dirname(__file__))`). | Fix the import, re-run, then the 2-year read-only smoke (PROVISIONAL). Rows 41/42/46/48/52 + entry-type risk 0.25/0.5/1% + 1% max-pain; must keep the no-look-ahead test. |
| `tools/stockbee_features.py` + test | **Done**, 42 pass / 1 skip. 27 camelCase fields (ti65, relStatus, extMa70Atr, ema21State, buyableZone, cycleDay, antsTtt, antsMwg, bullishCombo, mb4Up/Down, exit3Close, cumSuv …). Liquidity floors default None (re-derive in ₹). | Integration (§2.4). Check how many bars the builder holds per symbol at `build_theme_matrix.py:~7457` (fields need 100–126+ bars). |
| `tools/pivot_freeze.py` + test | **Done**, tests pass, RACLGEAR replay pivot frozen at 1510.10 (old drift reached 1927.7). | Integration: replace `build_theme_matrix.py:7439–7441` (`base_store` keyed by symbol) with `pivot_freeze.update()` keyed (sym, family, base_start); persist the state JSON next to `history/bases/`. |
| `tools/score_calls.py` + `tools/test_score_calls.py` | **Done**, 37 pass. styleOutcomes E1/E2/E3 + reviewLine. The 24→25 pair can't run: `market_map_2026-09-24.html` was never built. | Integration: call after each production build; the UI reader is the TODAY rail R1 ("Yesterday's plans…" — find its source in today.js/app.js). Fix the cp1252 `→` print crash (reconfigure stdout utf-8). |

### 2.3 Wave 0 / data freshness
- `run_nightly.ps1` + `design/RUN_NIGHTLY_README.md` exist (the orchestrator verified `-DryRun`; Python314 has pandas+pyarrow). **Not run for real, not scheduled.** The owner schedules it (schtasks command in the README).
- The track record is frozen at 2026-09-22; surveillance at 09-23; IPO list at 09-23. History snapshots for 09-23..25 are possibly missing (previews used `--no-history`). Luna handoff: `design/LUNA_HANDOFF_DATA_REFRESH_2026-09-27.md`.
- IPO identity has no non-interactive refresh tool (a gap).

### 2.4 Integration pass (placement) — `design/PLACEMENT_PLAN_STOCKBEE_PRIMETRADING_2026-09-27.md`
One writer, after the Lab files above are green:
- builder hooks: features, frozen pivots, score_calls fields, a zone-log price for "since flagged";
- payload;
- UI:
  - plan-card anti-chase stamp `EXTENDED · x.x× ATR above 21-DMA` (display only);
  - reliability stamp;
  - 21-DMA band + frozen-trigger marker on the drawer chart;
  - new Details rows;
  - "Lab setups" shadow tab in Explore → Setups;
  - "shadow · not validated" on everything new;
  - leftover overlaps: the "More ▾" caret, the "1d" superscript in the theme header.
- One build → audit → screenshots → owner.
- **Nothing new on TODAY** except the stamps that replace text.

### 2.5 Visual — Newsprint + Electric Blue (owner-chosen)
- Specs:
  - `design/HANDOFF_SIGNAL_BRUTALISM_V1_2026-09-27.md` (the process) + `..._ADDON_NEWSPRINT_BLUE_2026-09-27.md` (look, tokens with contrast values, per-element direction §5.1–5.16, **theme drawer §5.17**);
  - reference `design/previews/brutal_B_light.png`.
  - Space Grotesk woff2 is in `ui/fonts/` (owner-approved) but **not yet wired** into `_build_fonts_style_block()` (remember: double the braces — the block is spliced before `.format()`).
- Last build `market_map_preview_signal.html` (≈17:00) + audit `design/archive/audit_signal_orch2_20260927/`: errs 0; Breadth tiny 0 / overlaps 1; TODAY overlaps 40 (the chip-tag regression) — **fixed in hero.css since, not yet built**. Record: 40 overlaps / 28 "dead" (the agent says they are wired buttons that don't look like buttons — re-check).
- Token remap for the signal theme is in `app.css:118–165`; the seq ramp values are agent-derived (verify the render).
- Pending: Space Grotesk wiring; theme drawer §5.17; RRG/Matrix/Themes/Health/Settings screenshot pass; owner Checkpoint A.

## 3. Recommended next order
1. Fix the three interrupted Lab files (F7, overlay import, harness post-audit changes + tests). Small, unblocked.
2. Ask the owner D1–D6.
3. Engine fix list (audit §9) → re-run → Gate T0/SL1.
4. Integration pass (§2.4) + Space Grotesk → one build → audit → screenshots → owner.
5. Theme drawer §5.17.
6. Lab runs in queue order (leak-targeting rows first: 39, 40, 42, 41, 49, 68, 69, 75, 81) on the rebuilt engine only.
7. Run nightly / Luna data refresh; rebuild 09-24 for score_calls.

## 4. Key documents
- Master spec (Lab rows 1–82, waves): `design/SATMAPS_MASTER_SPEC_2026-09-26.md`.
- Correction path + ledger (Parts A–H): `design/CORRECTION_PATH_DESK_V2_2026-09-27.md`.
- Reviews: `design/CORPUS_PICKS_2026-09-27.md`, `design/MERICOURT_SCRIPTS_REVIEW_2026-09-27.md`, `design/knowledge/PRIMETRADING_DIGEST_2026-09-27.md`, `design/knowledge/PRIMETRADING_GAP_ANALYSIS_2026-09-27.md`, `design/TV_SCRIPT_INVENTORY_2026-09-27.md`.
- Indicators (local study only, never copy code): `indicators/15_stockbee_mericourt/`, `indicators/16_primetrading/`, catalogue `indicators/README.md`.

Risks:
- trade_sim.py has no git baseline, so the P1–P7 regression must be proven by tests, not by diff.
- Every Lab number to date is void for decisions until the engine fixes land.
- The canonical HTML is stale (09-25) and still carries the old dark UI.

## 5. Visual reference pack (in progress 2026-09-28 — use it instead of designing blind)
- `design/previews/newsprint.css`: the design system (tokens + every component class, with forced-state classes).
- `design/previews/newsprint_styleguide.html` + `design/previews/styleguide/NN_*.png`: every token, type style, button, input, stamp, chip, card, rail block, table, tooltip, banner, drawer, chart grammar and motion filmstrip, in light and dark.
- `design/previews/newsprint_screens.html` + `design/previews/screens/NN_*.png`: 17 full-screen targets (TODAY, hover/tooltip, stock drawer, theme drawer, Map, Flow, Breadth, Setups + Lab tab, Record, RRG, Matrix, Health, Settings, Ctrl-K, Night TODAY, Night drawer, mobile) built with real 25-Sep values.
- **Rule:** implement UI to these PNGs element for element. The addon spec is the text; these PNGs are the picture. Map `.sm-*` classes onto the product's existing selectors; do not rename product DOM ids that audits and tests depend on.
