# S-70 — owner-directed plain-language pass: screenshot review of the tabs, five copy fixes, rebuilt and re-verified

Attribution-ID: attr-satmaps-s70-plain-language-orch26-20261006-001

**Status: S-70 recorded DONE.** This fire answers the owner's two asks: continue the
build graph from `design/`, and judge the UI by screenshots — "all the tabs are filled
with text / jargon … make the tool easy for any layman to pick up (but not oversimplify)".

## 1. Loop state at entry

`python design/spec_loop.py --pick` returned **STALL / PICK S-70** (exit 3): S-70 was
RUNNING with no recorded progress since the previous session's 16:54 `analyst.js` edit.
The graph was read, not rewritten raw (DEC-094 G-01).

## 2. Artifact under test

- Built through the lease wrapper (DEC-068): `tools/run_manual_build.ps1 --no-history
  --no-persist --file …sec_bhavdata_full_06102026.csv --out views/staging/ux_s70fix_20261006_orch26.html`
- Input resolved by `tools/resolve_build_input.py` (DEC-090), mode `from-canonical`,
  session **2026-10-06**, sha `98badad6…`.
- Build exit 0, **2 942 traded**, 41 519 KB — above the 2 000-traded / 25 MB tripwire;
  zero `EMPTY zone` lines. Artifact sha256
  `8685b82ad7da01ef9ef4cabe7bde8497de37a922ec711cad769dbb8a51529671`.
- Console: `views/audit/s70/build_console_orch26_20261006.txt`. Canonical
  `market_map_*.html` untouched; no promotion.

Pre-fix baseline kept for comparison: `views/staging/ux_s70fix_20261006_orch25.html`
(sha `80519043125e69c1…`, 2 942 traded).

## 3. What the screenshots showed (visual review, 1600×1000 and 857×1000)

Reviewed live on-screen: TODAY, MAP/Flow (sector violins), BREADTH, and the Analyst
Briefing sheet (ready state, proposals + plan bars), plus the on-disk probe captures
`views/audit/s70/orch25/mech/s70_mech_ready_1600.png` and `…_drawer_open_1600.png`.

Confirmed defects a layman hits first:

1. Masthead label carried an internal build code: **"Market breadth energy (XP)"**.
2. FEED button printed the same words twice: **"FEED OFF · MONITOR OFF · monitor off"**.
3. Theme-card meta line was code, not language: **"3 · 0% setups · members up
   (filtered)"**, **"1d · 5d · (20d on the RS line)"**, **"reactor 2.8×"**.
4. Today's guidance box ended with a code glossary: **"E1 means break-trigger entry,
   E2 strong-close entry, and E3 a fixed retest-price limit."**
5. Moves rail header repeated itself: **"953 OBSERVED · AS OF 2026-10-05 · OBSERVED,
   NOT VALIDATED"**.

Still open, recorded here so the next owner sees them (not fixed this fire — see §6):
the DIRECTION block and the EP statistics line print above the answer on every tab; the
BREADTH table keeps code headers `R10 (>75) / NH VS NL / BURST 4.5% / (CARRIED)` with
the method paragraph inside the black banner; the Flow corner line still prints
`1,396 rows shown = 1,361 plotted + 0 in trays · 35 excluded (unmapped 35)` (test-pinned
string, `tools/breadth_flow_test.cjs:586,601,994`); the market rail keeps a full
ratio-method paragraph and unlabeled `10-day ratio 27` tiles; Moves rows still lead
with internal codes (`C63`, `RS63`).

## 4. Fixes applied (wording only — no value, unit, denominator or engine output changed)

| File | Change |
| --- | --- |
| `ui/js/app.js` | pulse label `Market breadth energy (XP)` → `Market breadth energy` (the XP definition stays in the help/copy popover) |
| `ui/js/app.js` | card meta `1d · 5d · (20d on the RS line)` → `1-day · 5-day · 20-day on the RS line below` |
| `ui/js/app.js` | card meta `setups · members up (filtered)` → `set-ups found · members up (filters applied)` (both sites) |
| `ui/js/app.js` | card meta `reactor 2.8×` → `Reactor activity 2.8×` (same value, named measure) |
| `ui/js/today.js` | guidance suffix → `Rule of thumb; not validated. Entry styles: E1 breaks the trigger price, E2 needs a strong close, E3 waits for a fixed retest price.` (the honesty clause is kept verbatim) |
| `ui/js/today.js` | moves header `953 observed · as of … · observed, not validated` → `953 moves · as of … · observed, not validated` (duplicate word gone, the required phrase kept) |
| `ui/js/feed_health.js` | masthead FEED cell no longer prints `chip.detail` when it equals the status line — the duplicate "monitor off" is gone; the model (`chip.detail`, `status`, aria-label) is unchanged |
| `tools/test_s70_briefing_ui.cjs` | stub `appendChild` now sets `parentElement` like a browser. The check "plan bar is a direct child of the card" was **structurally unable to pass** (it read `parentElement`, which the stub never set) and was failing 123/124 before this fire; with a faithful stub it passes against unmodified product code |

## 5. Verification (two routes per claim)

- **Built artifact contains the new wording, not the old:** all five old strings grep to
  `0`, all five new strings to `1` in `ux_s70fix_20261006_orch26.html`.
- **Rendered DOM on that artifact:** `#pulse-xp` = `MARKET BREADTH ENERGY 5.1 LOW`;
  FEED button = `Feed OFF monitor off Health ›` (one copy); card meta =
  `+1.0% · +2.8% 1-day · 5-day · 20-day on the RS line below`.
- `node --check` clean on `app.js`, `today.js`, `feed_health.js`.
- `tools/test_s46_copy_checkpoint.cjs` → **20/20 PASS** (the S-46 wording bar, including
  the two substrings it pins in `today.js`).
- `tools/test_s64_feed_health.cjs` → **71 passed, 0 failed**.
- `tools/test_s70_briefing_ui.cjs tools/s70_fixtures.json` → **124/124** (was 123/124).
- Against the pre-fix baseline `…orch25.html`: `tools/s70_v70_mech_probe.cjs` **30/30**,
  `tools/s70_cash_render_check.cjs` **21/21**, `tools/s70_cold_review.cjs` **72/72**
  with paired reference captures written under `views/audit/s70/`.

## 6. What is NOT claimed

- No claim of ASD-STE100 compliance. This is a bounded copy pass, not the whole-tool
  wording gate (S-46 stays as recorded; S-28 still rechecks every later-added surface).
- The tab-level findings listed in §3 that were *not* fixed this fire remain open for
  their own owners (Breadth table headers/method banner, Flow sums line, market rail
  method prose, Moves row codes).
- Vision: screenshots were taken and read directly in this session (composition of the
  Briefing sheet read at 857 px wide plus the 1600 px probe captures). The preview
  webview composited stale frames several times, so **pixel-level judgement of the
  1600 px sheet is corroborating only**; the mechanical probe (V70-01…06, 30/30) and the
  cold review carry the acceptance per DEC-092.
- No provider/model admitted, no order path touched, no money maths touched, no engine
  value, unit, denominator or date changed, no promotion, no deletion.
