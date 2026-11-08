# Member access and Night census checkpoint

Attribution-ID: attr-satmaps-member-access-night-census-20261001-001

## Member access

The 8B0 artifact preserves Theme member data and point geometry while adding an explicit ordered member chooser for overlapping points. The exact artifact is `market_map_preview_visual_v1_member_access_20261001.html`, SHA256 `8B0CA2E77C7DC4C7A591B535A20A1212A45488BAD3BB6EC14DF679B10B38C99A` (session 2026-09-30). The bounded probe at `views/audit/visual_v1_member_access_final_20261001/theme-member-access/report.json` passed 14/14 with 0 browser errors or remote requests. It covers pointer and keyboard selection for AEROENTER and TEMBO, actual selected-stock identity, back/Escape, and unchanged ordered member/return/point data; a 390px screenshot is included in the same folder. Root independently reran the immutable artifact: four target/input flows passed (two pointer at 390px, two keyboard at desktop), correct stock detail, Back/Escape, and no page errors. This addresses the overlapping hit-target defect only; full Theme fidelity remains open.

## Night census harness

The strict Night harness was updated to recognize `.theme-drawer.open` and `#drawer.open` as active owners, include the active dialog surface rather than hidden background content, calculate nested alpha/group opacity with a numeric fixture, capture uniquely named canvas screenshots, and separate keyboard-only skip/help-description text from painted text. Syntax check passed. Earlier failed harness receipts remain in their original uniquely named folders.

The final exact-8B0 report is `views/audit/visual_v1_night_census_final_8b0_20261001/night-edition/report.json`: 24 states across 1600×1000 and 390×844, 0 page/console errors and 0 remote requests. It is not a Night pass. Remaining blockers are visible canvas pixels not yet machine-audited, unresolved SVG/background-image pairs, Theme/stock drawer table content that the harness could not scroll into the viewport, input placeholder contrast findings, and contrast rows whose actual rendered background still needs screenshot-correlated verification. The harness reports contrast below 4.5 for 13 Breadth rows and one Track caption; because computed ancestor background and captured screenshot samples did not yet reconcile for Breadth, these are diagnostic findings, not confirmed product defects. No Night product colors were changed from this census.

## S-15 current partition evidence

The same artifact embeds session `2026-09-30` and `themeRankUniverse`: grain `sub_industry`, rank method `medianRel63d_desc_v1`, 185 themes, hash `2880d3fe745ab6d9398b397a3804e53805127fcbb6f6cf63207076c3e16452ab`, `sourcePartitionComplete=true`, 2,552 mapped rows, exact mapped-membership match, zero duplicate input symbols; conservation is 2,552 mapped + 30 unmapped + 348 ETF = 2,930 traded.

The builder's exact mapping path is `build_theme_matrix.py`: filter the session CSV to `SERIES` EQ/BE/BZ, numeric `PREV_CLOSE>0` and numeric `CLOSE_PRICE`; derive symbols' labels from the screener workbook, then taxonomy fill and symbol-join report (later sources override earlier); exclude symbols in `NSE_ETF_list.csv`, missing labels, and `(unmapped)`; canonicalize against `screener_industries.json` with exact then whitespace-normalized matching; compare the exact `(symbol, canonical sub-industry)` set against builder rows. Builder code also checks partition conservation, duplicate symbols, latest loaded session, unique finite contiguous rank values, and member counts. This proves the builder's mapped partition only, not a broader exchange universe.

Input provenance hashes:

- `data/bhavcopy/sec_bhavdata_full_30092026.csv`: `D7C50DBB8C51D6DEC20CEE52BB478887A5D3C95946FA27539E89B83476CE0D89`
- `NSE_ETF_list.csv`: `F246CDF059B005DB06E71D19C6288B135A6D19BA49E4DEE09347C0094A45D420`
- `unidesk/eval/gateA/symbol_taxonomy_fill.jsonl`: `11FAA98384FB54A73ECE83C161361F07B386C1848D47CD1C6410F5D9EF37D310`
- `unidesk/eval/gateA/screener_symbol_join_report.json`: `9794AAA28CEAB43DB696A2D46BD582E613EBB7640DC7BA50AF84992A45F59230`
- `Screener - Industry mapping.xlsx`: `BB3D9FF18A023BFF4DAF580462F57AE4F40DB9930F2157A3718DD5865B2965E6`

## Changed files and limits

Changed: `ui/js/app.js`, `ui/css/hero.css`, `tools/sb_theme_member_access_check.cjs`, and `tools/sb_night_edition_check.cjs`. No rank, price, plan, sizing, or `levels.js` math changed. No release artifact was overwritten, no commit made, and no canonical graph transition performed. Full guide, complete Night census, and graph acceptance remain open.
