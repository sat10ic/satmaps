# Receipt - S-51 IPO manual entry and multi-time-frame checklist (2026-10-04)

Attribution-ID: attr-satmaps-s51-ipo-entry-timeframes-20261004-hermes06
Node: S-51 (deps S-48, S-50, S-42; owner_gate false). Spec: consolidated spec sec 20; DEC-075; owner JSON S1-S5.

## Delivered

- Extended the existing setup explanation registry (no second product): source alternatives (left-side-high, low/mid cheat, tight area, first inside bar/mini coil, expansion reversal, PDH/ORB), daily/75-minute/15-minute standings that say Data needed wherever admitted intraday candles are absent (never synthesized from daily bars), structural refusal/invalidation text, and exact conservation of the existing admitted plans (no new stops/sizing/orders/signals).
- Artifact: views/staging/s51_entry_timeframes_20261004_hermes06.html - 35,813,422 B, sha256 cd799c9b0fd1910a90ac2303a6777e0a8b843f54c6209f46c5be1140e4b4a23e, --no-history --no-persist, session 2026-10-01, 2,934 stocks.

## Gates (all re-run)

1. Unit tests: tools/test_s51_entry_timeframes.py ALL PASS (21 claims trace two-way to the frozen owner JSON sha 39DAF4E3...; 29 units; banned tokens); DOM suite PASS (43 unit refs).
2. Payload conservation vs accepted S-50 candidate: PASS (0 added/removed keys; only the 2 documented volatiles; 14 projections byte-equal).
3. Embed verify: PASS (current sources byte-exact in the artifact; 10 S-51 markers present in S-51 / absent in S-50).
4. Cold browser review: 3 symbols x 1600x1000 + 1280x800; stages 5; alternatives 8 (all "not selected"); timeframe standings [available, Data needed, Data needed]; refusal; invalidation; plan lines stable; keyboard cycle; 0 console errors.
5. Protection compare: PASS (appJs delta vs S-50 accepted documented; history equal).

## Desktop audit addendum (resolves the open vision item)

- The 12:14 fire flagged s51-setup-ABDL-1600.png for large blank areas and left-clipped fragments and left the node unrecorded pending a re-look.
- Resolution: two independent vision reads of the element shots confirm the blanks/clips are tall-element CAPTURE ARTIFACTS, not rendering defects. True-viewport shots (s51-panel-ABDL-{1600,1280}-p0/p1 + s51-viewport-*) show the panel rendering cleanly in a normal viewport: Source labels + detector status + Pullback concept box + the five source stages (Context/Setup/Trigger/Entry visible across scroll pages), no blank bands, no clipping, 0 console errors.
- Preview consistency (reference: design/previews/newsprint_screens.html artboard 03 / views/audit/full_graph_audit_20261004/screen_03_stock_drawer.png): the S-51 panel follows the preview design language - uppercase micro-headers, thin rules, compact bulleted explanations with bold key terms, monospace data. The added provenance citations (S1-SEC-04 / NOL-STEP-05 etc.) are required by the node acceptance.

## Evidence (clean repo paths)

- views/staging/s51_entry_timeframes_20261004_hermes06.html
- views/audit/s51/acceptance_stdout_hermes07.txt
- views/audit/s51/payload_diff_report.json
- views/audit/s51/embed_verify.json
- views/audit/s51/protection_compare.json
- views/audit/s51/s51-panel-ABDL-1600-p0.png
- views/audit/s51/s51_viewport_report.json

## Limits

- Intraday standings honestly show Data needed (no admitted 15-minute candles); detector status Not evaluated; no new rules/orders.
