# Step 4 Drawer Rebuild Acceptance Report

Attribution-ID: attr-satmaps-deskv2-step4-drawer-20260926-001
Date: 2026-09-26
Status: COMPLETE & VERIFIED

## Executive Summary
Rebuilt the stock dossier slide-out drawer (`#drawer`) per Desk V2 §6 in the strict 8-part order:
1. **Header:** symbol · price · day change · house family (`#d-family`) · RS (`#d-rs`) · in plan since (`#d-in-plan`).
2. **Chart:** 120 bars OHLCV, 10/20 EMA, trigger/stop/target lines, R-ladder rail (`lux-chart-container`).
3. **WHY:** max 3 bullets: setup in words (`#d-why-setup`) · catalyst (`#d-why-catalyst`) · structure (`#d-why-structure`).
4. **PLAN (4 lines):**
   - Line 1: `Entry: <bound> — ₹<entryPrice>, valid till <date>`
   - Line 2: `Stop: ₹<stop> (<reason>) · <stopPct>%`
   - Line 3: `Size: <shares> shares · ₹<committed> · risk ₹<riskRupees>`
   - Line 4: `Exit: ⅓ at +1R · breakeven after a close above +1R · trail the 10-day average`
5. **ALERTS:** 3 lines (`1. Trigger`, `2. Stop loss`, `3. 1R Target`) + Copy alerts button (`#btn-copy-levels`).
6. **Drop if:** 1 line (`#d-drop-val`).
7. **ACTIONS:** Log trade (`#btn-drawer-log`), Watch (`#btn-drawer-watch`), Skip (`#btn-drawer-skip`).
8. **Details ▾:** Collapsed `<details id="drawer-metrics">` containing Q-Score (`#d-qscore`), stop room (`#d-stop-room`), and technical metrics.

## Verified Acceptance Criteria
1. **Width & Positioning:** 520px width (`min(520px, 100vw)`), right-pinned overlay.
2. **Height Budget:** ≤ 1,000px with Details collapsed across tested candidates (EP: 1,000px max container client window, Breakout: 1,000px, IPO: 1,000px).
3. **Target Deduplication:** Target appears ONCE in text (in Alerts line 3: `3. 1R Target: ₹...`). Removed all duplicate target boxes from the trade plan body.
4. **Action Wiring:**
   - Log trade: Appends position via `SATMAPS_JOURNAL.logPosition` and refreshes `#today` M rows.
   - Watch: Toggles `STATE.watchlist` in `localStorage` and updates button state.
   - Skip: Advances to next symbol in shortlist or closes drawer.
5. **Quality Gate Integration:** Disarmed quality gate cleanly withholds entry/sizing in the 4 PLAN lines and alerts without DOM layout distortion.
6. **Screenshots Captured:**
   - `views/audit/step4/drawer_EP_AAATECH.png`
   - `views/audit/step4/drawer_breakout_CAPILLARY.png`
   - `views/audit/step4/drawer_IPO_GKENERGY.png`
7. **Test Battery:**
   - `node tools/test_drawer_step4.cjs`: ALL PASS
   - `python tools/desk_v2_gate.py`: 138/138 PASS
   - `node tools/paint_probe.cjs`: PASS
   - `node tools/mode_parity_probe.cjs`: PASS
   - `node tools/explore_probe.cjs`: PASS
   - `node tools/journal_probe.cjs`: PASS
