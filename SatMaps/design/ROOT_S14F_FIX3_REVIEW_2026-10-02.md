# Root S14f Fix3 bounded review

Attribution-ID: attr-satmaps-root-s14f-fix3-review-20261002-001

Certain: Fix3 is not S14f acceptance. The existing performance budget and cross-surface/lifecycle proof remain open. Same Luna remains the sole product writer; root reviews. PC/laptop only; retain Cards, Flow renderer and trading math.

## Review checks and evidence

1. Artifact diagnostic: independent root run of `tools/_s14f_effects_check.cjs` against immutable `market_map_preview_visual_v1_s14f_pc_fix3_20261002.html`, SHA-256 `B94013D606CFB27446C6C3FCE1473130BDDD6466D768E7457BB3EAB874CE8E73`. Receipt: `views/audit/spec_s14f/root_fix3_20261002/report_after.json`. Exit 1; 23/24 checks pass. The remaining natural document-hidden check was not exercised by headless Chromium; it is unverified, not a product failure or a pass.
2. Actual rendered screenshots: root inspected `after_ticker.png` and `after_map_halftone.png` from that packet. Ticker fits 1600 px, emits 80 duplicated spans without click controls, pauses at hover and zero-area viewport edge; reduced motion is static. These are bounded diagnostic observations, not a complete Day/Night or contrast census.
3. Existing guide Step 15 requires <16ms/frame. Root receipt records flat full paint 26.6ms, halftone full paint 37.4ms on toggle and 65.9ms cold, 425 tiles and 16,910 dots. `heatmap.js` measures the entire synchronous paint, not halftone alone. Single measurements do not establish incremental cost, p95 or sustained frame rate. The executor report's claim that no timing budget exists is superseded by this correction; preserve the original report.
4. Harness boundary: navigation can use evaluated `.click()` or route API fallback; checkbox has evaluated fallback; cold flag is injected through localStorage. These checks diagnose built behavior but do not certify real-user routing or UI persistence. Repeat with visible locator clicks, real wheel/keyboard where applicable, and UI-toggle then reload in the same context; no injected acceptance state.
5. Source cross-highlight bus exposes registration and generic DOM symbol dimming. It does not yet prove actual Flow canvas integration, keyboard focus parity, subscriber cleanup or route/leave clear. DOM carriers cannot substitute for Flow canvas producer/subscriber evidence. Row equality under hover is bounded evidence only; source-render lifecycle remains open.

## Authorized next coherent correction batch

The same Luna profiles first, implements, tests and builds once source findings are reconciled; root independently reviews the immutable packet. No new writer or graph DONE follows this review.

- E11: compare repeated flat and shaded measurements; report p50/p95/max, initial latency and actual scheduled frame slices separately. Existing synchronous flat baseline is not exempt from the budget. Prefer generation-cancelled offscreen staging with atomic settled-map commit over speculative per-tile caches; preserve geometry and data. Cancel stale work on route, resize, toggle or newer generation. Reduced motion remains static without making necessary rendering block a frame. Label synthetic 2,500-dot stress distinctly from actual payload/tile/dot counts.
- E12: reuse one bus and existing Flow highlighting; trace actual canvas producers/subscribers, keyboard clear/focus parity, route/leave lifecycle and unsubscribe. Presentation only; no ranking, data or trading math changes.
- E10: deterministic visibility handler tests may establish source coverage; natural hidden-browser behavior stays unverified until actually exercised.
- Harness: actual Day/Night desktop and laptop controls at 1600/1280; persisted flag through real toggle/reload. No fabricated proof through state injection.

Performance-optimization skill influenced this review: measure/profile before choosing a change, then remeasure the same boundary. Risks: diagnostic route setup is not actual-user acceptance; natural hidden lifecycle, full visual guide, engine validation and graph completion remain open.
