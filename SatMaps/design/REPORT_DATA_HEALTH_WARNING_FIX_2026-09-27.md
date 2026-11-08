# Desk V2 Data Health warning correction

Attribution-ID: attr-satmaps-datahealth-warning-20260927-001

Completed: 2026-09-27T01:32:20+05:30

## Outcome

The Desk V2 build remains complete. A fresh visual pass found and fixed one rendered contradiction on Data Health: the screen stated that surveillance was two sessions behind while its Active Warnings block said all feeds were nominal.

## Change

- `ui/js/explore.js`: Active Warnings now aggregates independent warnings. A stale, ahead-of-build, missing-date, or unmeasurable surveillance feed gets an explicit reason. The nominal sentence appears only when no warning exists.
- `tools/audit_step5_shots.cjs`: the rendered audit now compares Active Warnings with the payload's surveillance source date and build session. It fails on stale-as-nominal, ahead-as-nominal, or unavailable-as-nominal states.

## RED / GREEN evidence

RED before the product fix:

- payload source: `2026-09-23`;
- build session: `2026-09-25`;
- measured gap: `2` sessions;
- rendered warning: `All market feeds and breadth series are nominal.`;
- `surveillanceWarningHonest: false`;
- Step-5 audit exit: `1`.

GREEN after rebuild:

- rendered warning: `Surveillance feed is 2 sessions behind build 2026-09-25 (source 2026-09-23).`;
- the nominal sentence is absent;
- `surveillanceWarningHonest: true`;
- only `datahealthwrap` is visible;
- Step-5 audit page errors: `0`.

## Rebuilt artifact

- file: `market_map_2026-09-25.html`;
- payload/build session: `2026-09-25`;
- bytes: `29,013,368` by both `wc -c` and the paint/journal receipts;
- SHA-256: `2f5cf506a6aa253a99340a4019bf66bf32cd48a5080a3dd8a6644ed188afac59`.

## Verification

- `node --check ui/js/explore.js`: pass.
- `node --check tools/audit_step5_shots.cjs`: pass.
- Rendered probes after the final rebuild: paint, explore, mode parity, journal — exit `0`; page errors `0`.
- `tools/setups_budget.cjs`: `1,768px` against `3,000px`, leaving `1,232px` headroom.
- `tools/desk_v2_gate.py`: `138` assertions, `0` failed.
- `tools/test_mbi.py`: `30` assertions, `0` failed.
- `tools/test_mode_parity.py`: `46` assertions, `0` failed.
- `tools/test_positions.py`: `8` tests passed.
- `tools/test_trade_sim.py`: all pass.
- `tools/test_levels.cjs`: `96` passed, `0` failed.
- `tools/breadth_command_test.cjs`: `92` passed, `0` failed.
- Step-5 audit: 8 breadth blocks, 20 MBI rows, 4 canvases, one Data Health surface, page errors `0`.
- Visual inspection of `views/audit/step5/data_health.png`: the two-session warning and both dates are visible; the stale-as-nominal contradiction is gone; no overlap, clipping, duplication, or blank surface is visible.

## Limitations

- The build still reports stale Track Record sources ending `2026-09-22`; the UI keeps their source limits explicit.
- The builder still reports the pre-existing G20 themes-history schema warning.
- An attempted multi-command Node probe invocation returned `stdin is not a tty`; every required Node probe was rerun individually in the foreground and passed. This was a harness invocation failure, not a page result.
