# Quant Science (TradingView) scripts — recon state, PAUSED 2026-09-21 by owner

Resume point for the "study 23 TradingView scripts (The Quant Science), standalone + merged, on NSE data,
as support for SatMaps" request. Nothing was dispatched; only recon was done. All findings below are
verified this session.

## Inventory (23 URLs, families for the resume)
- ML classifiers / probability: XGBoostMini (SQ2QIdN6, LIBRARY), XGBoost Mini Strategy (69ZFfJ5L),
  Advanced kNN Dip Pattern (Wqeqnvo8), kNNLorentzianMachineLearning (pVSBWUxj),
  k-NN Lorentzian Supervised Learning (d6fBXXZa), Probabilities Module (c59tBqoE), Bias Detector (ZW5kc0FI)
- Forecasting/stat: Autocorrelation Price Forecasting (AMe7s0ig), Autocorrelation (zhqzlxUg),
  Trend Forecasting (1tMgYPnv), Quantitative Price Forecasting (mcyVH7TS), Price Scenarios (99Zt0uFj),
  GARCH (a6jqpmu4), Premium Linear Regression (WOhBM8Va), Ratio To Average (gtt5nayS)
- Grid/execution (likely reject): Hulk Grid V2 (JDeL8FAl), Grid Spot Trading V2 (ZJseWDie),
  Rocket Grid (lm2BJL4V), Grid Indicator (h3CJ9GDY), Mean Reverse Grid (gdNtbzel)
- Portfolio/tooling: Master Portfolio Lab PRO (aO31YFuT), Return Dispersion Matrix Strategy (vrrutnMb),
  Return Dispersion Matrix (ZN19COW6), Chart Box Session (IhMYkTot)

## Extraction recipes — CRACKED this session (reuse, don't re-spend)
1. **Full script DESCRIPTION (works via curl alone)**: `curl -sL -A "<browser UA>" <script URL>` → the raw HTML
   contains `"ssrIdeaData":{...}` inside `window.initData` with `id`, `uuid`, `name`, `description` (the full
   study text). NOTE: my naive non-greedy regex broke at char ~13,674 (nested objects) — parse with a
   balanced-brace scanner, not `\{.*?\}`, or grab `window.initData` and json.loads the whole initData object.
   Internal script id example: XGBoostMini id=23754471, uuid=SQ2QIdN6.
2. **Full Pine SOURCE (works in browser only)**: navigate the script page, then click the **"Source code"**
   button — the source renders into a Monaco editor (`DIV.codeContainer-*` / `DIV.monaco-editor-tv-pine-light`;
   also `view-line` divs). Verified: XGBoostMini source starts `//@version=6 ... library("XGBoostMini", overlay=false)`
   with UDTs (`XGBTreeDepth3`...). Textareas may contain the code as fallback.
3. Dead ends already tested: pine-facade `/get/<id>/last` (404 even with the correct internal id and
   Origin/Referer headers); no public GitHub mirrors found for org thequantscience / search "quant science tradingview".

## Prior-art in-repo (the "don't redo" spine for the resume)
- `design/PROTOCOL_LORENTZIAN_20260920_glm.md` + `PROTOCOL_V2_LORENTZIAN_20260920_glm.md` — the kNN-Lorentzian
  family was ALREADY evaluated on NSE EOD (manas.db daily_prices 2021-07→2026-09; deterministic setups;
  classifier-alone vs conjunction question). Results: `design/data/lorentzian_evaluation_glm.json`,
  `lorentzian_fresh_glm.json`; tools `tools/lorentzian_{eval,fresh,knn,ingest,features,v2}_glm.py`.
- `design/PROTOCOL_V11_H1_H7_20260920.md` + `tools/v11_h_eval.py` + `design/data/v11_h_evaluation.json` —
  H1..H7 evaluated; EXP-H2-V1 = APPROVED in the ledger (component-merge increment was measured).
- `tools/v21_dual_tag_observation.py` — dual-tag observation (context for tag families).
- Ledger holds all promotion states (`design/data/experiment_ledger.json`, chain true).

## Planned resume shape (unchanged)
5 read-only agents: (1) classifier family + our Lorentzian prior art; (2) forecasting family; (3) grid family
(likely reject, documented); (4) portfolio tooling; (5) prior-art audit. Then orchestrator synthesis +
mini-Jev advisory screening of extracted script descriptions; deliverable study MD + shelf entry.
Owner instruction to honor on resume: "don't take shortcuts, do a proper study".
