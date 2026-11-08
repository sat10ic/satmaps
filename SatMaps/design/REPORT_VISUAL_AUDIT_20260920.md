# SatMaps Visual Audit — Discovery Desk Hierarchy

Attribution-ID: attr-satmaps-visual-audit-20260920-150
Date: 2026-09-20
Reviewer: deepseek-v4.1-flash · OpenCode Go · max effort
Status: APPROVED TO IMPLEMENT after product-direction repair slice 1
Screens: `design/archive/captures_20260921/pixel_views/pixel_tonight_1080.png`, `pixel_themes_1080.png`, `pixel_name.png`, `pixel_ohlc.png`

## Verdict

Keep ivory pixel paperwork. Loop not visually complete. Themes mostly blank. Name prose-first. ACT enabled with incomplete plan. HAND smaller than FILE.

## P0

1. Themes: searchable grouped RS matrix in empty lower half. Persistent selection. Sector → sub-industry → constituents. 6–8 named leaders only.
2. ACT disabled until ENTRY + EXIT sheets complete. WATCH/SKIP stay live. ACT records hypothetical plan only. No order/fill/holding.
3. Name: chart-first. Full OHLC in first 1080px. Fix pivot-label collision, axes, right gutter, labeled volume band.
4. Tonight: HAND > FILE. Use empty HAND right for compare rail. Compact FILE.

## P1

- Text selected states, not border-only.
- STOP ≠ CLOSE-ONLY INVALIDATION.
- Liquidity next to pivot/stop, or UNAVAILABLE.
- Carry BAFNAPH/GCSL/SANSERA into Name.
- Collapse experiment IDs below chart.
- Unclip JUMP/turn selector.
- Hover optional. Click/focus show full names.

## P2

- Short STAMP/FILE rows.
- Align COIL/ACCUM/THRUST and FAMILY A/B.
- One DATA STATUS stamp for honesty warnings.
- Detector selected treatment. VOL label.

## Layout 1920×1080

Centered 1280px stage, x≈320–1600. Header y≈0–112.

Tonight:
- TAPE y≈128–254 (126px)
- HAND y≈266–502 (236px)
- STAMP/PLAN y≈514–794 (280px)
- FILE from y≈806, ~254px before fold

HAND inner: three 260px tickets + ~428px COMPARE rail (PX/PIVOT/STOP/TO-PIVOT/RVOL).

STAMP/PLAN: two ~610px columns ENTRY / EXIT. Bottom 56–64px W/A/S. ACT disabled until both complete.

Themes: ~860px browser + 20px + ~400px rail.
- 52px search/sort/breadcrumb
- 76px 6–8 leaders
- 480px grouped heat matrix
- ~230px selected sub-industry / constituents

Matrix: 180px sticky group labels + ~40 cells/row at 14×14 + 2px. Virtualize rows.

Name:
- 44px three-name switcher
- 460px band: ~360px facts + ~900px chart
- 280px ENTRY/EXIT sheet
- 64px W/A/S
- provenance below

OHLC ~900×390: 28px annotation top, 64px right price gutter, 780×250 plot, 780×70 VOL, 24px dates.

## Themes at scale

Keep unlabeled RS cells. Cap labeled leaders at 6–8. Group sector → industry → sub-industry. Sticky labels. Persistent name+RS63. Five-swatch legend. Search. Sort/filter only real fields. Single-click select. Explicit SHOW CONSTITUENTS. Right rail: theme summary → constituents → CARD. No isometric map. No hundreds of text chips. No fake breadth/rank.

## ENTRY / EXIT before ACT

ENTRY: DIRECT|CONDITIONAL, trigger basis, buffer, no-chase, expiry, gap, liquidity condition.
EXIT: structural level, mechanical vs close-only, gap-stop, failed-breakout, time stop, target|partials|trail|no-fixed-target.
`TARGET —` / `GAP —` = INCOMPLETE or UNAVAILABLE. Not a choice.
Review sentence before ACT. Missing fields listed in text. After ACT stamp rule on Tonight. Proposal stays separate from user decision.

## Do not change

Ivory pixel desk. SATMAPS DESK. Hard navy frames. 4px blocks. Square lamps. 1280px box. 8px data / 16px titles (9–10px OK). TAPE→HAND→STAMP→FILE. Three tickets together. Equal W/A/S. Honest UNAVAILABLE. Deepvue OHLC bars not candles/line. No newspaper/dark terminal/RTS kingdom. No portfolio heat/P&L/XP/confetti. No inventing missing numbers.

## Feed-in rule

Implement only after product-direction repair slice 1 (`deleg_fba78b8a`) is reviewed green. Do not collide with that agent's files while it runs.
