Attribution-ID: attr-satmaps-night-ticket-capture-correlation-20261001-001

# Ticket screenshot correlation correction

The earlier ticket probe used one shared browser page for its five states and accepted a visible `STATE.selectedSymbol` plus a positive drawer width as capture readiness. That did not prove the screenshot depicted an active, viewport-visible drawer, and its first gated/refused candidates were both KMCSHIL. Root review rejected the old refused screenshot as evidence; its failure is preserved at `views/audit/visual_v1_night_dec042_ticket_probe_20261001/drawer-states/report.json`.

Updated `tools/sb_drawer_step5_check.cjs` to close any previously open drawer before each real chip click, select a different refused symbol from the gated symbol when one exists, and assert that the active drawer and ticket graphic intersect the viewport, the visible header matches the clicked symbol, and no morph overlay remains. It now saves a ticket crop as well as the viewport screenshot for every state.

Verification on immutable artifact `market_map_preview_visual_v1_night_native_badges_dec042_20261001.html` (SHA-256 `C14892A426A172E09D937DE5E24BED628B0C7583977006E17D25F4E2A06EAB4A`): `node --check tools/sb_drawer_step5_check.cjs` passed; the new run reported five distinct symbols (GULFOILLUB, KMCSHIL, POLYMED, GANESHBE, VALIANTORG), all with matching visible drawer headers, viewport-intersecting ticket rectangles and zero morph nodes; 0 browser errors, remote requests or test failures. Report: `views/audit/visual_v1_night_dec042_ticket_unique_refusal_20261001/drawer-states/report.json`.

The new five-state capture is diagnostic, not independent owner acceptance. It used the artifact's default Day appearance; it does not close Night contrast, all ticket states, or the full guide. The broad census receipt remains separate and records 28 unresolved paint/offscreen categories rather than a Night pass.
