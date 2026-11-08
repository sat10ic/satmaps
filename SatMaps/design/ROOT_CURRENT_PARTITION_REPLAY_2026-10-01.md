# Independent current mapped-partition replay

Attribution-ID: attr-satmaps-root-current-partition-replay-20261001-001

## Scope and method

Root decoded immutable `market_map_preview_visual_v1_night_breadth_route_20261001.html` (20C) and independently reproduced classification from raw source inputs in a separate Python process without importing the builder or trusting `themeRankUniverse.sourcePartitionComplete`. Inputs: `../data/bhavcopy/sec_bhavdata_full_30092026.csv`, `C:/Users/satta/Downloads/Screener - Industry mapping.xlsx` sheet screener_symbols, `../unidesk/eval/gateA/symbol_taxonomy_fill.jsonl`, `../unidesk/eval/gateA/screener_symbol_join_report.json`, `C:/Users/satta/Downloads/Tradetm/screener_data/screener_industries.json`, and `../NSE_ETF_list.csv`.

Filter SERIES EQ/BE/BZ, numeric nonmissing PREV_CLOSE>0 and CLOSE_PRICE. Labels are workbook then fill then join overrides. ETF symbols are partitioned separately. Missing/unmapped labels form the unmapped partition; other labels use exact hierarchy keys then whitespace-normalized keys, retaining the label fallback if unresolved. Compare the resulting exact (symbol, canonical sub-industry) membership set against decoded mapped rows. Separately inspect eligible numeric values for nonfiniteness and symbols for duplicates.

## Actual result

Raw input SHA256: D7C50DBB8C51D6DEC20CEE52BB478887A5D3C95946FA27539E89B83476CE0D89. Eligible rows2930; mapped2552; unmapped30; ETF348. Conservation:2552+30+348=2930. Distinct mapped sub-industries185. Duplicate eligible symbols0; nonfinite eligible PREV_CLOSE/CLOSE_PRICE0. Exact mapped membership equality true; missing0; extra0. Separate process exited0.

This independently verifies current mapped membership for this raw-session input and classification policy, not exchange-wide coverage, historical denominator completeness, analytical edge, or whole Theme acceptance. Source's `.notna()` filters do not generically reject infinity despite some finite-worded comments; this session has zero such values. Any finite-guard behavior change belongs in explicit analytics work, not an unannounced visual edit. No source/payload changes, build, graph transition or validation promotion occurred.
