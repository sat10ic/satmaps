# SatMaps Visual V1 — executor wave 1 report

Attribution-ID: attr-satmaps-visual-v1-wave1-20260930-001

## Scope

Implemented the first visual slice against the captured 2026-09-29 baseline payload. No product JavaScript, ranking/filter logic, risk/exposure math, or `ui/js/levels.js` was changed. CSS-synced captures are overlays, not a canonical rebuilt artifact; root owns independent review and sign-off.

## Changes and evidence

- `ui/css/app.css`: rebound existing legacy color aliases within `html[data-theme="signal"]`; corrected the stale explanatory comment.
- `ui/css/hero.css`: restyled Settings as a paper form while preserving tabs/controls; fixed mixed-mood flag contrast; set TODAY cards to two columns at desktop width and one at the narrow breakpoint; removed the hero value's box and changed chip layout to thin internal dividers.
- `tools/sb_contrast.cjs`: added actual Settings / Gates UI navigation and made the measured text-pair threshold 4.5:1 for all sizes. It measures DOM text nodes, not input-rendered values, canvas labels, or every graphical mark.
- `design/VISUAL_V1_ISSUE_LEDGER_2026-09-30.md`: recorded baseline evidence, implementation references, unresolved diagnostics, and artifact mismatch.

Baseline TODAY contrast had 95 failures, all `.cardhead-mood.mixed`, at 1:1. CSS-synced TODAY recheck by root reported 0; root's current strict audit says 0 visible text nodes below 4.5:1 (minimum 5.08), while canvas labels are outside the audit. Settings capture is `views/audit/visual_v1_wave1_settings_synced_20260930/supplement/settings-display.png` and Gates capture `.../settings-gates.png`; matching source artifact is `.sb_synccss/contrast_market_map_preview_visual_baseline_20260930.html`, SHA256 `3ED6BB4A023AEF00DEA9EEF55F6D7A10A8C2D7138B6705A40C0D2E466DE39A35`. Settings audit: 0 strict text-node failures / 5,928 nodes, 0 named token-pair failures. Root visually reviewed the matching Settings PNG and confirmed the paper treatment/readability.

The first attempted Settings evidence folder `views/audit/visual_v1_wave1_settings_20260930/` does not match the CSS-synced artifact; it is preserved and marked discrepant, not used as proof. Do not overwrite baseline evidence.

Latest card geometry capture: `views/audit/visual_v1_wave1_cards_20260930/1600x1000/today.png`, CSS-synced from the baseline. Overlay SHA256 `7B6B094C93F2B64D2FDEEBB824127CE79D56C76B35D3ACD4C62C1FAB9E473171`; strict contrast: 0 failures / 5,906 DOM text nodes, 0 token-pair failures (`contrast_today_strict.json`). Capture reports 186 cards, 1,304 symbols, zero console/page errors, zero remote requests, and no viewport overflow. Visual comparison shows two broad cards per row, paper hero under ink flag, and thin internal chip rules; this is not owner approval. Canvas text remains outside contrast measurement. The masthead/rail remain outside this first slice.

## Open evidence / limitations

- Words/Numbers control has a confirmed persistence/display mismatch; it changes actual row universe (source filter branches differ), so no analytics edits were made. Owner choice remains required before semantic redesign.
- Settings risk/cap (2% / 25%) versus masthead (3% / 8%) remains a diagnostic candidate; no math changed.
- OS dark preference does not activate Night theme. Mobile request 390×844 still reports 980×2121 CSS pixels; not responsive proof.
- Root's separate CSS overlays found 6 Setups and 101 Breadth text-pair failures. They are not baseline claims and remain tab-specific work. Map canvas labels were not counted by the text-node contrast tool.
- Final rebuilt artifact, Settings input-value contrast, root independent geometry review, owner sign-off, and remaining guide steps are pending.

## Status

Implementation is partial; verification status is partial. V04 is marked `FIX_IMPLEMENTED_AWAITING_REVIEW`; broader V01/V03 remain open. No guide completion is claimed.
