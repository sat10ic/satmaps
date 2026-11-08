# Desk V2 scheduled rebuild re-verification

Attribution-ID: attr-satmaps-deskv2-cron-reverify-20260927-002

Completed: 2026-09-27T02:29:55+05:30

## Outcome

Desk V2 Steps 0–7 and the Engine lane remain complete on a fresh canonical rebuild. The scheduled prompt's stated SETUPS blocker was stale: the scoped removal decision already exists in DEC-020 and the source already hides the duplicate `#fz-zone` and `#nl-strip` blocks only inside `#radarwrap`. No product-source edit was justified.

Production artifact:

- file: `market_map_2026-09-25.html`
- payload/build session: `2026-09-25`
- bytes: `29,013,370`
- SHA-256: `06e03eb884c2a5bf83a101c75a2127b7fb95fb883f22a7776f23bcd028876721`

## SETUPS measurement

Fresh `tools/setups_budget.cjs` receipt after the rebuild:

- rendered page height: **1,768px**
- budget: **3,000px**
- headroom: **1,232px**
- visible rows: **12**
- measured row height: **95px**
- `#fz-zone`: **0px**, computed `display:none` inside `#radarwrap`
- `#nl-strip`: **0px** inside `#radarwrap`
- artifact identity in receipt: **29,013,370 bytes**

A second calculation independently confirmed `3,000 - 1,768 = 1,232` and parsed payload session `2026-09-25` directly from the artifact.

The data was not deleted: TODAY still paints the three plan rows; All setups still exposes its New listings tab.

## Verification

- `node --check ui/js/app.js`: exit `0`.
- Canonical build command: exit `0`; session `2026-09-25`; 2,926 traded rows.
- Paint probe: TODAY height `379px`; T0/T1/T2/P0–P3/M0/M1/R1 painted; page errors `0`.
- Explore probe: every named screen painted alone; SETUPS height `1,768px`; page errors `0`.
- Mode-parity probe: `29/29` facts in both modes; tradeable facts identical; page errors `0`.
- Journal probe: log/reload/duplicate refusal/close paths passed; inverted stop withheld R with a stated reason; normal long sign and R matched; page errors `0`.
- `tools/desk_v2_gate.py`: **138 assertions, 0 failed**.
- `tools/test_mbi.py`: **30 assertions, 0 failed**.
- `tools/test_mode_parity.py`: **46 assertions, 0 failed**.
- `tools/test_positions.py`: **8 tests passed**.
- `tools/test_trade_sim.py`: **ALL PASS**.
- `tools/test_levels.cjs`: **96 passed, 0 failed**.
- `tools/breadth_command_test.cjs`: **92 passed, 0 failed**.
- Step-5 rendered audit: 8 breadth blocks, 20 MBI rows, 4 canvases, honest two-session surveillance warning, exactly one Data Health surface, page errors `0`.

The first paint-probe launch returned `stdin is not a tty`; rerunning the same foreground command alone succeeded. This was a harness-launch failure, not a page error.

## Visual inspection

Fresh screenshots were opened and inspected after the rebuild:

- `views/audit/explore/explore_setups.png`: list visibly painted; duplicate Focus Zone/New listings summary blocks absent above Ready; no row overlap, clipping, or control collision.
- `views/audit/today/today_paint.png`: three plan rows legible; no blank, duplicate, clipped, or colliding controls.
- `views/audit/step5/data_health.png`: one Data Health surface; source `2026-09-23`, build `2026-09-25`, and the two-session warning agree; no overlap or clipping.

## Open, not build-blocking

- Track Record sources still end at `2026-09-22`; the builder warns and the UI states the source limit rather than fabricating freshness.
- The builder still reports the G20 themes-history schema warning (`session: large_string`).
- Content-date collision crosschecks still warn that `CLOSE_PRICE` is absent in alternate files; the builder keeps the official bhavcopy and completes.
- The portfolio study's exact 60-session correlation cap remains unavailable because the trade artifact has no per-symbol return history. No proxy was introduced.

No owner decision, product defect, or build blocker remains in the Desk V2/Engine handoff for this artifact.
