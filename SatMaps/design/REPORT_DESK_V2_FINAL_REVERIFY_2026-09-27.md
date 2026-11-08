# Desk V2 final rebuild and visual closeout

Attribution-ID: attr-satmaps-deskv2-final-20260927-001

Completed: 2026-09-27T00:20:24+05:30

## Outcome

Desk V2 Steps 0–7 and the handoff's Engine lane are closed for this build. The scheduled-job instruction explicitly replaces the old wait-for-owner gate: make routine owner decisions, record them, and proceed. The existing SETUPS decision (DEC-020) remains correct and was re-measured after a canonical rebuild.

Production artifact:

- file: `market_map_2026-09-25.html`
- payload/build session: `2026-09-25`
- bytes: `29,012,571`
- SHA-256: `9fff341a12ec4e3356673b6604f2c8dbb9be3788728c43d29362eebbcc271e48`

## Changes in this closeout

1. `ui/js/explore.js`
   - Data Health now reads the surveillance feed's own `DATA.intel.meta.as_of` date and derives the gap from `DATA.sessionDates`.
   - The prior false line `Aligned to session 2026-09-25` is replaced by the measured line `As of 2026-09-23 · 2 sessions behind build 2026-09-25`.
   - Data Health no longer calls the legacy renderer. That call fell through to classic cards and reopened `#map`, painting a 24,681px market-card screen below Data Health.
2. `tools/audit_step5_shots.cjs`
   - Added rendered assertions for surveillance date/session honesty.
   - Added exact visible-surface assertion: Data Health must expose only `datahealthwrap`.

Both defects were pinned RED before production code changed:

- age assertion: payload said source `2026-09-23`, build `2026-09-25`, gap `2`; UI falsely said aligned;
- surface assertion: visible surfaces were `["map", "datahealthwrap"]`.

Final GREEN receipt:

- source date `2026-09-23`;
- build session `2026-09-25`;
- session gap `2`;
- `surveillanceAgeHonest: true`;
- visible surfaces `["datahealthwrap"]`;
- `oneScreenOnly: true`;
- page errors `0`.

## SETUPS budget

Final rendered measurement from `tools/setups_budget.cjs`:

- page height: **1,768px**;
- budget: **3,000px**;
- headroom: **1,232px**;
- visible rows: **12**;
- row height: **95px**;
- first-row overflow: **false**;
- `#fz-zone`: **0px**, computed `display:none` inside `#radarwrap`;
- `#nl-strip`: **0px** inside `#radarwrap`;
- artifact identity in receipt: **29,012,571 bytes**.

The duplicated blocks remain available where they belong: Focus plans on TODAY and New listings in the All-setups tab. They are not deleted.

## Verification

- Four rebuilt-artifact probes: paint, explore, mode parity, journal — exit `0`, page errors `0`.
- `tools/desk_v2_gate.py`: **138 passed / 0 failed**.
- `tools/test_mbi.py`: **30 passed / 0 failed**.
- `tools/test_mode_parity.py`: **46 passed / 0 failed**.
- `tools/test_positions.py`: **8 passed**.
- `tools/test_trade_sim.py`: **ALL PASS**.
- `tools/test_levels.cjs`: **96 passed / 0 failed**.
- `tools/breadth_command_test.cjs`: **92 passed / 0 failed**.
- Step-5 visual/audit run: 8 breadth blocks, 20 MBI rows, 4 canvases, page errors `0`.
- Visual inspection of `views/audit/step5/data_health.png`: one Data Health surface only; source date, build date and two-session gap readable; no overlap, clipping or broken layout.
- Visual inspection of `views/audit/step5/setups_ready.png`: All setups visible; duplicate Focus-zone/New-listings blocks absent from the Ready view; no row overlap or broken layout.
- Raw RED/GREEN and suite receipts: `design/archive/desk_v2_final_20260927/`.

## Open, not build-blocking

- The builder still reports stale Track Record sources ending `2026-09-22`; the UI states source limits rather than manufacturing fresh outcomes.
- The builder reports a G20 themes-history schema warning (`session: large_string`); this closeout did not alter theme research.
- The portfolio study's exact 60-session correlation cap remains unavailable because the trade artifact has no per-symbol return history. No proxy was invented.
- Lab ideas remain research backlog, not unfinished Desk V2 work.
