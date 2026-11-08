# Correction Path — Desk V2 (2026-09-27)

**Supersedes the "done" claims in:** `HERMES_HANDOFF_DESK_V2_STEP_BY_STEP_2026-09-26.md` (Step 7 closure) and `ORCH_LEDGER_NUMBERS_2026-09-26.md` ("PASS CLOSED").
**Still canonical:** `DESK_V2_REBUILD_SPEC_2026-09-26.md` (wireframe, manifest, kill list) · `SATMAPS_MASTER_SPEC_2026-09-26.md` (engine, Lab queue incl. new rows 33–38).
**Author:** Claude Opus 5.5 (orchestrator). **Status:** OPEN — Part C Step C1 not yet proven on a clean build.

How to use this file: do Parts in order. Each step has a **pass check**. A step is DONE only when its check passed on a named build (file name + time + `DATA.session`). Write one ledger line per step in §F. Look-and-feel steps are never self-signed: they close only with the owner's quoted words.

---

## Part A — What went wrong with the last build spec (root causes)

| # | What happened | Root cause in the spec / process | Correction (binding from now) |
|---|---|---|---|
| A1 | Hermes self-signed Step 7 ("owner gate") and the owner found 13 defects in the shots (list: `GATE_CHANGELOG.md` → "REOPENED — Desk V2 Step 7"). | The handoff let the scheduled lane write the closure line. | Look-and-feel gates: only the owner's quoted approval closes them. An agent may write "READY FOR OWNER", never "CLOSED". |
| A2 | The audit passed a build where TODAY showed **no plan rows**. | `desk_audit.cjs` measured the old W1–W4 "Words" screens, which now all render the same page (identical numbers ×4). It never checked the TODAY manifest. | TODAY manifest check added (`tools/desk_audit.cjs` L56–80): T0/T1/T2/T3/P0 must exist; focus names present ⇒ ≥ 1 plan row; exits non-zero on fail. Audit screens must be the Desk V2 screens (TODAY, drawer, Explore→All setups, Explore→Breadth), not W1–W4. |
| A3 | TODAY crashed on first paint: `ReferenceError: Cannot access 'GATES_CONFIG' before initialization` (TDZ), swallowed by 4 silent `catch (e) {}` blocks. | New shared code (`planFor` → `evaluateStockGates`) was called from the boot `render()` that runs before `let GATES_CONFIG` was declared. Spec had no "first-load, no console error, no swallowed error" check. | Gate config block moved to the top of `ui/js/app.js`. New rule: any `catch` around a TODAY render must `console.error` (never silent). Verification always includes a **cold load** (fresh tab, no manual re-render). |
| A4 | Sparklines never drew. | Candles are gzip-decoded asynchronously (`initCandleStore`); TODAY painted before they existed and never repainted. | `initCandleStore` repaints TODAY once when the store is ready (app.js, after `fillVisibleMiniCandles`). |
| A5 | Developer text on screen ("(n=8)", "in the payload"). | Dev-string regex check ran, but hits weren't blocking. | Fixed in `card.js:3023`, `copy.js` ×3, `app.js` ×3. Dev-string hits are **blocking** from now. |
| A6 | Sonnet rescored MBI days from the 6-month NH/NL series (`bcReconcileMbiDays`). | Spec didn't pin the data source per MBI column. | Reverted. MBI scoring source is the builder (`tools/mbi.py`, 52-week NH/NL). UI never rescores. The NH−NL panel is labelled "6-month" in its description. |
| A7 | Row text read "target omitted (rr>5)"-style dev phrasing. | Omit rule had no user wording. | Row omits the target silently; tail joined only when present. |
| A8 | "Numbers" pass was closed with open partials (B1 dial, grey legend swatches, thrust lamps never light). | "PASS CLOSED" allowed with known defects. | A pass closes only with zero open defects in its own scope, or each one moved to a named later step here. |

---

## Part B — What the 2026-09-27 fix pass changed (Sonnet ×2 + Haiku, reviewed by Claude)

Baseline copies for diff review: scratch `baseline2/`. Every item below is **coded**; the "Proven" column says whether a clean build proved it.

| # | File | Change | Reviewer action | Proven |
|---|---|---|---|---|
| B1 | `ui/js/today.js` | T1 = `<COLOUR> DAY (warning) · Health n of 6 green · <REGIME> since <date>`; T3 20-cell MBI ribbon; T4 "why" popover with plain column names | accepted | patched copy 05:2x ✔ |
| B2 | `ui/js/today.js` | T2 = fixed §4.4 table sentence + "(rule of thumb · not validated)" | accepted | ✔ |
| B3 | `ui/js/today.js` | family short names (Breakout / Pullback / IPO / EP); `UNDERCUT_RALLY` → Pullback added by Claude | accepted + fixed | pending build |
| B4 | `ui/js/today.js` | 40×16 sparkline per plan row | accepted; repaint fix A4 | pending build |
| B5 | `ui/js/app.js` | `planFor(row)` — ONE call for style + levels + gate, used by TODAY and drawer (fixes DIVGIITTS 32 sh vs withheld) | accepted; TDZ fix A3 | patched copy ✔ ("1 plan · 2 withheld") |
| B6 | `ui/js/app.js` | withheld rows: "Plan withheld — <plain reason>."; header "n plans · m withheld" | accepted | ✔ |
| B7 | `ui/js/app.js` | drawer RS header reads `rs63Pctile`; catalyst line "Relative strength: top n%" only if ≥ 80 else "No catalyst on record" | accepted | pending shot |
| B8 | `ui/js/app.js` | status line blank + pulse strip hidden on TODAY; legacy radar chrome hidden (`hideRadarLegacyChrome`) | accepted (hide ≠ delete — see C6) | pending shot |
| B9 | `ui/js/app.js` | "new vs carried: unavailable" when ≥ 98% rows are `isNew` (no prior snapshot) | accepted (root cause is builder — see C7) | pending shot |
| B10 | `ui/js/card.js` | row grid inline columns; room/reward cells removed from rows; symbol truncation; no target when rr > 5 | accepted; A7 wording fix | pending shot |
| B11 | `ui/js/chart_tv.js` | drawer shows only Trigger/Stop/Target/last tags; max 4 annotations; no footnote; base-start label finds a clear lane | accepted | pending shot |
| B12 | `tools/mbi.py` + `tools/test_mbi.py` | NH/NL value in every branch + `nhnlNh/nhnlNl`; tests 30/30 | accepted | ✔ tests |
| B13 | `ui/js/breadth_command.js` | NH/NL pair attached for display only (rescoring reverted, A6); panel description says 6-month | Claude edit | pending shot |
| B14 | `ui/js/breadth_command.js` | (earlier pass) gauge angle, ratio dial 0–4, dated regime timeline + `.bc-seg` override, "pin date" | accepted | ✔ earlier shots |
| B15 | `tools/desk_audit.cjs` | TODAY manifest check (A2) | Claude reviewed L56–80 | pending run |
| B16 | `ui/js/app.js` | gate config moved to file top (A3); TODAY repaint on candle ready (A4); 3 dev strings | Claude | pending build |

Tests green before the last edits: `test_levels` 96/96 · `breadth_command_test` 92/92 · `test_mbi` 30/30 · `test_v19_gates` 47/47 · earlier: desk_v2_gate 140/140, mode_parity 46/46, entry_style 29/29, gates_integrity 10/10, chart_annot 73/73.

---

## Part C — Finish and prove the fix pass (do first)

**C1. Clean preview build.**
`cd SatMaps && PYTHONIOENCODING=utf-8 python -u build_theme_matrix.py --file ../data/bhavcopy/sec_bhavdata_full_25092026.csv --out market_map_preview_orch.html --no-history`
Pass: exit 0; log ends with `written : market_map_preview_orch.html`; `DATA.session` = 2026-09-25.

**C2. Cold-load check (fresh tab, 1600×1000, wait 8 s, no manual calls).**
Pass: console has 0 errors except the known live-socket `ws://…/ws/live` failures (offline build); `#today` contains data-el T0,T1,T2,T3,P0 and ≥ 1 plan row; `#today svg.p-spark` count = number of plan rows with candles; no row family reads "Other" unless its code is genuinely unmapped.

**C3. Audit.** `node tools/desk_audit.cjs` against the C1 file.
Pass: exit 0; TODAY check has no fails; dev-string hits 0; duplicate-token ("pin pin") hits 0.

**C4. Tests.** `node tools/test_levels.cjs` · `node tools/breadth_command_test.cjs` · `python tools/test_mbi.py` · `node tools/test_v19_gates.cjs` · the desk_v2 gate test.
Pass: all counts equal or above Part B numbers.

**C5. Screenshots for the owner** (save to `views/audit/owner_gate_20260927b/`): TODAY; drawer for one plan row and one withheld row; Explore→All setups; Explore→Breadth. Reviewer (Claude) checks each against the 13 defects in `GATE_CHANGELOG.md` and the Desk V2 wireframe, element by element, then marks "READY FOR OWNER". Owner closes.

**C6. Delete, don't hide.** Legacy status line, pulse strip on TODAY, legacy radar toolbar in `shell.html`: remove the DOM, not `display:none` via JS. Pass: `grep` finds no element ids for them in the built HTML; C2 still passes.

**C7. Builder `isNew` root cause.** Builder has no prior snapshot in `--no-history` runs, so every row is "new". Pass: production build (with history) shows a real new/carried split; preview shows "unavailable" (B9) — both correct.

**C8. Housekeeping.** Remove stale `t2_sentence` table from `tools/mbi.py` (today.js owns the sentence); update `tools/tgt_probe.cjs` for rows without room/reward cells. Pass: both tests still green.

---

## Part D — New additions agreed 2026-09-27

### D1. Privacy fix (do before any visual work)
`ui/html/shell.html` ~L977 hardcodes the FYERS App ID, the owner's full name and client ID, plus a permanent "ACTIVE" badge, into every built file.
Do: delete the name, client ID and App ID text; the auth link reads the client id from local settings (localStorage) the owner enters once; the status badge shows real state or "unknown". Pass: `grep -c "MKT9KSNTC7\|FAI41640\|SATTAM" market_map_*.html` = 0 on a fresh build.

### D2. UI picks from `UI_UX_UPGRADE_PATH_2026-09-27.md` (only these; the rest is rejected — see §E)
| # | Item | Pass check |
|---|---|---|
| D2.1 | T1 health: 6 MBI columns as 6 coloured blocks (green / neutral / red), sentence kept as caption | same data-el ids; block colours match `DATA.mbiDays` last day's column states |
| D2.2 | Plan row: distance-to-trigger chip (`+0.4%` from last close to trigger). No R:R chip. | value = (trigger − close) ÷ close, 1 decimal, matches drawer levels |
| D2.3 | Drawer Details: 20 rows grouped under 4 subheads (Quality / Liquidity / Theme / Structure) | same 20 facts, none lost (diff the row labels before/after) |
| D2.4 | One banner-stack component for session-clock / surveillance / degraded / frozen banners | count of banner DOM components drops; each banner still reachable |
| D2.5 | (later wave) Ctrl+K symbol/setup search | opens drawer for a typed symbol |
| D2.6 | (later wave) drag entry/stop on drawer chart with live ₹ risk readout | readout equals `computeLevels` for the dragged values |
| D2.7 | (after edge exists) Track-record equity curve | shown only when the edge table has an admitted cell |

### D3. Lab wave L1 (TradingView-derived) — spec'd in master spec §7.2 rows 33–38
Inventory: `design/TV_SCRIPT_INVENTORY_2026-09-27.md`. Order: 33 Burst Power → 35 ChopScore → 34 volume dry-up → 38 TI65 + MB4/2Lynch → 36 TIGHT_COIL (QCOIL+VCP+RMV as ONE detector) → 37 TQS merges M1–M5.
Rules: Lab only (Explore → All setups → "Lab setups" tab + edge table); no TODAY element; reimplement ideas, never copy Pine; keep only if validation (2020→) mean corrected R CI excludes 0 and beats the family baseline; otherwise drop the row AND delete any UI depending on it (ChopScore fails ⇒ delete the card cleanliness meter).
Depends on: Wave 3 simulator (regime join from `regime_16y` `_fc`, episode dedup, full run, frozen split) + pivot freeze.

### D4. Audit rules (permanent)
Blocking: TODAY manifest, dev strings, duplicate tokens, console errors on cold load. Audit screens = Desk V2 screens only.

---

## Part E — Rejected / dropped (do not build)
> **AMENDED 2026-09-27 (owner overrule):** the visual items in the first bullet are no longer rejected; they are built under `VISUAL_UPGRADE_PLAN_2026-09-27.md` rules (look ≠ load, numbers snap, reduced motion). The TradingView drop list stands.
- From the UI/UX doc: ambient regime wash, Fraunces display font, "a bar on every number", pulse/tilt/magnetic-hover motion, WebGL pilot, radar 9-row card upgrades, horizon charts / comet tails / particle glow, PNG export. Reason: adds visual load to screens being simplified (owner, 2026-09-26: "info overload").
- From TradingView scripts: mswing, MARs (duplicate RS63); persistency (duplicates trend template); Lorentzian (failed to replicate; the running 16y V2 evaluator may finish, no UI); TradeINski corpus as a whole (M1–M5 kept); the 15 intraday/duplicate scripts listed in master spec §7.2 L1 note.

---

## Part F — Ledger (one line per step: time · step · build file + time · session · result · evidence path)

- 2026-09-27 · A3 TDZ found by cold load on `market_map_preview_orch.html` (05:14) · fixed in source · proven on patched copy only
- 2026-09-27 · D3 L1 wave written into master spec §7.2 (rows 33–38) + Wave 4 line
- 2026-09-27 · B15 TODAY audit check added (desk_audit.cjs L56–80), `node --check` OK, not yet run
- 2026-09-27 05:27 · C1 PASS · market_map_preview_orch.html (28,365 KB) exit 0 · session 2026-09-25
- 2026-09-27 · C2 PASS · cold load: data-el T0,T1,T4,T3,T2,P0,P1,P2,P3,M0,M1,R1 · 3 plan rows · 3 sparklines · SUNDRMFAST=Pullback · console errors only ws://…/ws/live (offline, expected)
- 2026-09-27 · C3 PASS · desk_audit exit 0 · todayCheck fails [] on all screens · bad 0 · errs 0 · evidence design/archive/audit_fixpass2b_20260927/
- 2026-09-27 · C4 PASS · test_levels 96/96 · breadth_command_test PASS · test_mbi PASS · v19_gates results written · desk_v2_gate 140/140
- 2026-09-27 · V0 build (market_map_preview_orch.html 28,486 KB, session 2026-09-25) · PII grep 0 · fonts Public Sans + IBM Plex Mono load offline · audit now drives real Explore screens (10 E_* + drawer), exit 0, errs 0 · regressions fixed: self-referencing tokens (--info/--neutral/--surface-3) killed ~70 styles incl. all selected states; T2 mono; dead Numbers tabs → Explore.go · evidence design/archive/audit_v0b_20260927/
- 2026-09-27 · MBI NH vs NL "–" root cause: tools/mbi.py mbi_day() dropped nhnlNh/nhnlNl from `cols`; fixed (carried as display fields), test_mbi PASS; needs rebuild to show
- OPEN from real audit: E_breadth tiny 50 / overlaps 26; E_record overlaps 40 / dead 19 + developer text ("rows: v1 entry objects", "ui-gated out", "no basis field", aggregates_by_tier[...]); audit drawer probe screenshots too early (drawer itself works, verified by click) → all go to V3 / next audit fix

---

## Part G — Data freshness: why Track record (and parts of Breadth) look out of date (diagnosed 2026-09-27)

| Surface | What it shows | Latest available | Root cause (evidence) |
|---|---|---|---|
| Track record (all tabs) | "record ends 2026-09-22 · generated 2026-09-22T15:29:02Z" | bhavcopy 2026-09-25 exists (`data/bhavcopy/sec_bhavdata_full_25092026.csv`) | The record is NOT built by `build_theme_matrix.py`. It is embedded verbatim from `design/data/track_record.json` + `track_record_gz.json`, written by a separate step, `tools/build_track_record.py`, last run **2026-09-22 22:46**. The builder only warns: `[warn] trackRecord stale: record session_end 2026-09-22 < build session 2026-09-25` (build log line 106–107). Nobody has run the refresh since: the nightly lane was the Hermes cron, which the owner paused. |
| Track record horizons | R5/R10/R21/R63 "open" on every row | — | Partly correct (a 09-22 entry cannot have a closed R5 until ~09-29) and partly a consequence of the stale record: the entries from 09-23 → 09-25 don't exist at all, and R1/R3 that closed on 09-23..25 are not filled in. |
| Breadth + MBI | 253 sessions, 2025-09-12 → 2026-09-25 | 2026-09-25 (Fri); 26–27 Sep are weekend | **Current.** Built from the bhavcopies in the same run. |
| Surveillance chip | "surv feed 2026-09-23 · 2 sessions behind" | — | The ASM/GSM feed file is 2026-09-23 (`[intel] ASM surveillance merged: 316 rows (as_of=2026-09-23)`); its fetch step wasn't run for 24–25 Sep. |
| IPO identity | `ipo_in_year_2026-09-23.csv` (age 4d) | — | Same: a manual/cron ingest not re-run. |

**The track-record screen also prints developer internals** ("rows: v1 entry objects", "source: reconstructed-validated", "variant: ladder_only", "pool 430", "snapshot rows 3,075", "history/snapshots/…parquet", "basis flags (ba) are recorded on snapshot-tier rows only", "aggregates_by_tier[...]", "no basis field" in every FLAGS cell). These are blocking dev strings under D4.

### G1. Fix (in order; each has a pass check)
1. **One nightly command, owned by SatMaps, not by an agent's cron.** Create `SatMaps/run_nightly.ps1` that runs, in order, stopping on the first failure and logging each step with its time:
   (a) the bhavcopy fetch (existing tool);
   (b) the surveillance ASM/GSM fetch;
   (c) the IPO ingest;
   (d) `py tools/build_track_record.py --out design/data/track_record.json` and `--pack design/data/track_record_gz.json`;
   (e) the production build `build_theme_matrix.py` with `PYTHONIOENCODING=utf-8`.
   The owner schedules it (Task Scheduler); agents never self-schedule.
   Pass: after one run, the build log has **zero** `[warn] … stale` lines, and the Track record header says `record ends <build session>`.
2. **Make staleness loud, not silent.** When any feed is older than the build session, show one amber banner-stack chip ("Track record 3 sessions behind — run nightly") on every screen, including TODAY. A stale record must never look current. Pass: a build with a stale record shows the chip; a fresh one doesn't.
3. **`--refresh-track-record` flag** on the builder (already named in the warning as "future") so a single command does (d)+(e). Pass: the flag exists and the build log shows the record refreshed.
4. **Track-record screen language pass (V3):**
   - one headline sentence;
   - day list;
   - per-family table;
   - the stock table with FLAGS removed when every row says the same thing ("no basis field" → drop the column when it's uniform);
   - all the internals above moved behind a "details" disclosure or deleted.
   Pass: the dev-string audit gives 0 on E_record.

---

## Part H — Coding PAUSED (owner, 2026-09-27 ~06:05)

Owner: "you can pause the coding, and limit it to the MD". Both V1 Sonnet agents were stopped mid-task.
- **V1-A (header)** had started editing: `ui/css/app.css` (modified 06:04:29) and `ui/js/app.js` (modified 06:05:00). The edits are partial and **unreviewed**. Both files still pass `node --check`.
- **V1-B (cards hero)** had not written yet (`ui/js/today.js` unchanged since 05:18; `ui/css/hero.css` empty, 0 bytes).
- The builder already inlines `ui/css/hero.css` when present (`build_theme_matrix.py` ~L8684–8687).
- **Before any next build:** review or revert the V1-A partial edits in app.css/app.js (compare against the V0-fix-up state; no clean snapshot of that exact state exists — the nearest is `scratchpad/baseline_v0/` = pre-V0, so review by reading the header/pulse/viewmodes rules and `document.body.dataset.regime` code paths).
- Last good build: `market_map_preview_orch.html` 28,486 KB (V0 + V0 fix-up; its audit is at `design/archive/audit_v0b_20260927/`). `tools/mbi.py` has the NH/NL fix (not yet in a build).
- When resuming: V1 per `VISUAL_UPGRADE_PLAN_2026-09-27.md` §10 (the owner's direction #2: SatMaps header + cards hero), and G1 above.
