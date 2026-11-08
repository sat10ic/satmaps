# Desk V2 scheduled rebuild re-verification — tick 03

Attribution-ID: attr-satmaps-deskv2-cron-reverify-20260927-003

Completed: 2026-09-27T04:15:02+05:30

## Outcome

Desk V2 Steps 0–7 and the Engine lane remain complete on a fresh canonical rebuild. The scheduled prompt's 4,972px SETUPS blocker is stale; DEC-020 and DEC-049 already govern the correct solution. No product-source edit was justified.

Production artifact:

- file: `market_map_2026-09-25.html`
- payload/build session: `2026-09-25`
- traded rows reported by the builder: `2,926`
- bytes: `29,013,373`
- SHA-256: `dd7e6cde6dd8f9abc7f6d3cdc33a90c2caa6ab84f6e19f682b69b17a9cc1f89c`

## SETUPS measurement

Fresh `tools/setups_budget.cjs` receipt after the rebuild:

- rendered page height: **1,768px**
- budget: **3,000px**
- headroom: **1,232px** (`3,000 - 1,768`; independently agrees with receipt `over_by = -1,232`)
- visible rows: **12**
- measured row height: **95px**
- row overflow: **false**
- `#fz-zone`: **0px**, computed `display:none` inside `#radarwrap`
- `#nl-strip`: **0px** inside `#radarwrap`
- artifact identity in receipt: **29,013,373 bytes**

The data was not deleted: TODAY still paints three plan rows, while All setups keeps the New listings tab.

## Verification

- Canonical build command: exit `0`; session `2026-09-25`; 2,926 traded rows.
- Paint probe: TODAY content painted; 3 plan rows; page errors `0`.
- Explore probe: named screens paint alone; page errors `0`.
- Mode-parity probe: tradeable facts identical; 3 plan rows in Words, Numbers, and Words-again; page errors `0`.
- Journal probe: close path and inverted-stop R suppression remained correct; page errors `0`.
- `tools/desk_v2_gate.py`: **138 assertions, 0 failed**.
- `tools/test_mbi.py`: **30 assertions, 0 failed**.
- `tools/test_mode_parity.py`: **46 assertions, 0 failed**.
- `tools/test_positions.py`: **8 tests passed**.
- `tools/test_trade_sim.py`: **ALL PASS**.
- `tools/test_levels.cjs`: **96 passed, 0 failed**.
- `tools/breadth_command_test.cjs`: **92 passed, 0 failed**.
- Step-5 rendered audit: **8 breadth blocks**, **20 MBI rows**, **4 canvases**, honest two-session surveillance warning, exactly one Data Health surface, page errors `0`.

No JavaScript source changed this tick, so the conditional `node --check on any edited JS` step was not applicable.

## Visual inspection

Fresh post-build screenshots were opened and inspected:

- `views/audit/step5/setups_ready.png`: list visibly populated; duplicate Focus Zone/New-listings summary blocks absent above Ready; rows do not overlap, clip, or collide. Compact metadata is deliberately ellipsized in collapsed rows and remains available through the existing tooltip/expanded-card path.
- `views/audit/explore/explore_today.png`: market-health verdict, three plan rows, position empty state, record line, and footer all visibly painted; no overlap or clipping. The unused lower viewport is a consequence of the accepted compact 500px page height, not missing paint.

## Open, not build-blocking

- Track Record sources still end at `2026-09-22`; the builder warns rather than fabricating freshness.
- The builder still reports the G20 themes-history schema warning (`session: large_string`).
- Content-date collision crosschecks still warn that `CLOSE_PRICE` is absent in alternate files; the builder keeps the official bhavcopy and completes.
- Surveillance is two sessions behind (`2026-09-23` source vs `2026-09-25` build); Data Health states that gap and warning explicitly.

No owner decision, product defect, or build blocker remains in the Desk V2/Engine handoff for this artifact.
