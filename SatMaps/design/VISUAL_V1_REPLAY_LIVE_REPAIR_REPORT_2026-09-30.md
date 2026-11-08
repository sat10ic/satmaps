# SatMaps replay/live boundary repair — 2026-09-30

Attribution-ID: attr-satmaps-visual-v1-replay-live-20260930-001

Status: implementation in progress; rebuilt artifact and independent root review pending.

## Confirmed before state

The 2026-09-29 baseline artifact `market_map_preview_visual_baseline_20260930.html` has SHA256 `7C1F534CFB1C91131481213886181582085652227271E0A31F963AA7BBFB201E`. Its `DATA.session` is 2026-09-29 but replay dates end at 2026-09-25. In `ui/js/app.js`, `wireSessionScrubber()` maps an absent live date to the last history index and calls `applyReplayIndex()`; that marks replay active and overwrites row `c` from replay `c1`. The LIVE control repeats that fallback. Root decoded the old replay endpoint and matched its QMSMEDI +2.13% and NURECA +2.67% values to the incorrect baseline TODAY screenshot; canonical current values in the current payload are QMSMEDI +5.00% and NURECA −0.29%. This is a date-selection defect, not a visual-only difference or economic calculation change.

Before visual evidence: `views/audit/visual_v1_baseline_20260930/1600x1000/today.png`. The preserved failed comparison is `views/audit/visual_v1_s2_s4_20260930/rail-tabs/report.json` (1,113 ticker-order mismatches; root independently reproduced). Pre-fix browser regression receipt against artifact SHA `D88B00A0B3C44115015370390B617EBE6BCE285E04542F6053C3F480CF5B31D9`: `views/audit/visual_v1_replay_pre_fix_20260930/replay-live/report.json`, which fails missing-live boot, missing-live Prev/LIVE, and truthful date-label checks. Do not erase or relabel these as passes.

## Bounded implementation

DEC-029 authorizes preserving canonical live rows at boot and LIVE, while allowing explicit scrub/Prev/Play to use history. The source patch is in `ui/js/app.js`: separate live restoration, absent-live sentinel handling, explicit Play from the oldest history row, no-op Next from live when live is not in the replay window, dual-clock effective-date copy, live regime restoration, and unavailable output for historical symbols with no c1 value. No ranking, sort, risk/sizing, trade-level calculations, payload data, or `ui/js/levels.js` edits are in scope.

`tools/sb_replay_live_check.cjs` drives the real UI and tests latest-present boot, explicit Play, explicit Prev, LIVE restoration, missing-live boot, missing-live Prev/LIVE, and missing historical c1. Its replay-fixture case is deliberately marked fixture-only: it uses the baseline-observed 2026-09-25 NURECA c1 value +2.67% and a missing QMSMEDI value; these values are not written into product data. Canonical row returns are captured from the payload setter before app initialization.

## After evidence

Pending source syntax and browser regression rerun, builder output/hash, cold capture, replay interaction receipt, current-date value/order proof, screenshot review and independent root verification. The stale baseline screenshot is intentionally not the chosen-date parity oracle. Root controls issue-ledger status; no final guide acceptance is claimed here.

## Limitations

Replay currently changes selected-session return values and limited regime display; it is not point-in-time reconstruction of plans, health, rankings or all derived analytics. The UI explicitly says other panels remain live during historical return scrubbing. Stale lifecycle/history datasets are not refreshed by this repair.
