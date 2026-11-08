# S38 source checkpoint — 2026-10-04

Attribution-ID: attr-satmaps-s38-quant-unavailable-tab-20261004-luna01

## Implemented

Added the Screener route and a versioned registry entry for the source-observed Quant preset. The page displays the source URL and check date, version, source-labeled universe, 15-minute timeframe, required candle fields, rule summary, and missing-data state. It does not display a computed result population or a zero-match count. It states that the scan was not run and is not a zero-match result. The note points future admitted results to the existing stock detail and Watch control; it adds no second shortlist store.

The Quant preset remains unavailable. A dated futures universe and complete, session-aligned 15-minute candles are not admitted. The page preserves the observed first/second-of-day candle meaning and signed-denominator expression in the disclosure. It does not claim source parity, compute matches, or create an alternative daily preset.

## Files

- `ui/js/screener.js` — preset metadata and unavailable-state renderer.
- `ui/js/explore.js` — More-menu route, screen host, and dedicated mount path.
- `ui/html/shell.html` — Screener host.
- `ui/css/app.css` — desktop Screener surface styles.
- `build_theme_matrix.py` — inline the Screener module in the generated page.
- `tools/screener_surface_test.cjs` — registry, disabled-state, no-false-results, route, and bundling tests.

## Verification

- `node tools/screener_surface_test.cjs` — 26/26 PASS.
- `node --check ui/js/screener.js` — PASS.
- `node --check ui/js/explore.js` — PASS.
- `git diff --check` on the six files — PASS (line-ending warnings only).

## Not completed

This is a source checkpoint, not S38 acceptance. No eligible data source exists to produce true results for the only admitted preset. Therefore result sorting, result-to-detail selection, per-result provenance, and explicit shortlist add/remove/duplicate cases cannot be exercised against product results yet. S39 source/data admission remains separate. No build, browser capture, provider action, or parity claim was performed.

## Source hashes

- `ui/js/explore.js`: `FC15982C0F40A696D9B818385481EB8B7BD11EF700955D0B037A8635D6A80E8B`
- `ui/js/screener.js`: `25C1CF10BE27FD16D897EE206A9A51A244B1472318EA2D3A23D6091DCECC19D8`
- `ui/html/shell.html`: `66B870F3E70922E5ADBCC3137A912A0DE19FE2B222098CFFF6C07799EA3238FD`
- `ui/css/app.css`: `E190BB5083CBA81724DC012A410B3D884452E55E1952168AAE6C7691D39B8B32`
- `build_theme_matrix.py`: `C88BD5C6A1BF7D6190A5031D111BF4BF584F81A6DA1540CA303614F323F0FE03`
- `tools/screener_surface_test.cjs`: `939CE97C1C67828517FB537E3AD3C2FFD403C5A7BA2BF4AF20863621C2B5733A`

Planned unique artifact, pending root source review and build clearance: `views/staging/s38_screener_quant_unavailable_20261004_luna01.html`, built from the already frozen Oct 1 bhavcopy input with the complete Python runtime, `--no-history --no-persist`. No build preflight or producer check has been run; this file is not yet authorized.
