# Stage-analysis batch — source provenance & integration ledger

Attribution-ID: `attr-satmaps-stagebatch-provenance-20260922-001`
Date: 2026-09-22 · Owner-supplied TradingView links (received 2026-09-22, ~00:58 IST), recovered from session history and recorded here because nothing of this batch existed on disk.

## The batch (8 scripts)

| # | Script | Link | Graded read | Where it shipped in SatMaps |
|---|---|---|---|---|
| 1 | Improved Weinstein Stage Analysis | https://in.tradingview.com/script/R3y6mh9a-Improved-Weinstein-Stage-Analysis/ | unverified (internals closed) | G65 stage engine (stage label, since-session/date, MA alignment); chart layer quarantined → `a6` |
| 2 | Stage Analysis (EquityCraze) | https://in.tradingview.com/script/tzQaOzmV-Stage-Analysis/ | certain (stated verbatim: label shapes, stage rules) | same stage engine (read replicated; our own deterministic formula documented in `build_theme_matrix.py` WST block) |
| 3 | Kalman Predictor | https://in.tradingview.com/script/Dh70yY2L-Kalman-Predictor/ | — | **SKIPPED BY OWNER LAW** — no future-price projections on an EOD tool |
| 4 | Industry Group Strength — India | https://in.tradingview.com/script/WynGo3lr-Industry-Group-Strength-India/ | certain (table fields stated verbatim) | industry/theme strength surfaces (market-intel); table denominators graded later |
| 5 | Stage Analysis — Short-Term | https://in.tradingview.com/script/OICl7BAm-Stage-Analysis-Short-Term/ | likely (EMA 10/20 cloud read) | EMA 10/20 layer (chart); short-term stage read folded into the stage chip copy |
| 6 | Relative Measured Extension (RME) | https://in.tradingview.com/script/jYt2CBqu-Relative-Measured-Extension-RME/ | certain (±70 zones stated verbatim) | G63/G65 normalized RME (`rme250`/`rme100`, −100..+100 percentile ranks); card readout |
| 7 | Stage 2 Bases | https://in.tradingview.com/script/xmsOHmVA-Stage-2-Bases/ | certain (base-counting rules stated verbatim) | stage engine's base counting; base box annotations |
| 8 | WIB & 3WTC V2 | https://in.tradingview.com/script/3I7pUAIF-WIB-3WTC-V2/ | likely (3WTC 1.5% band denominator not stated) | G65 `wibS`/`wtc3S` (+ `wibHi`/`wibLo`/`wtc3Lo`/`wtc3Hi`); chart layer quarantined → `a6`; 1.5% denominator → `tvval` validation |

Related, same period (already integrated earlier): TTM Squeeze (`sqzS` + chart dots), RMV (Triyambak Pine, local copy `30_volatility/rmv.txt`), Donchian-20.

## Resolved description/snapshot images (for re-validation without a login)

- `https://s3.tradingview.com/r/R3y6mh9a_mid.webp` — Improved Weinstein main preview
- `https://s3.tradingview.com/t/tzQaOzmV_mid.webp` — EquityCraze Stage Analysis preview
- `https://s3.tradingview.com/snapshots/k/kw74T0Ml.png` — Stage Analysis Short-Term (from `x/kw74T0Ml`)
- `https://s3.tradingview.com/snapshots/j/JMEhhQiE.png` — Stage 2 Bases daily (from `x/JMEhhQiE`)
- `https://s3.tradingview.com/snapshots/w/wbvkqxBX.png` — WIB & 3WTC bar-color mode (from `x/wbvkqxBX`)
- `https://s3.tradingview.com/snapshots/q/q5zl80JG.png` — Industry Group Strength table (from `x/q5zl80JG`)
- Additional snapshots: `x/wme5fjU3`, `x/Y0TyfUkK` (Stage-2-Bases weekly/extra), `x/RbGkUZAP`, `x/D0gLXHsQ` (WIB/3WTC shapes), `x/mkLl4AxD`, `x/X5mgSNOo` (industry table variants)

## Standing rules that govern this batch

1. **Only code in what is 100% validated** (owner, 2026-09-22): chart layers ship only through the pixel gate; anything graded *likely/unverified* either gets validated via the vault-login apply-and-diff path or is documented as *our own deterministic formula, labelled as ours* — never claimed as parity with a closed script.
2. **Kalman-style projections are skipped outright** (owner law).
3. The quarantined chart layers (`drawStageW`, `drawWibWtc`) stay hidden until they pass the pixel gate — tracked as `a6`.
4. 3WTC's 1.5% band + the industry-table denominators stay open until validated — tracked as `tvval`.
