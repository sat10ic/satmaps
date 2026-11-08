# DeepSeek brief: TONIGHT decision strip (owner-approved wireframe), 2026-11-05

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`; pytest `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_strip`; front end in `web/` (`npx vitest run`, `npx tsc --noEmit`).

Read first:
- `design/UX_DIRECTOR_AUDIT_2026-11-05.md`: the **wireframe and element manifest, which are binding**; the owner approved them on 5 Nov;
- `design/data/evidence_cells.json`: the curated evidence source, one row per cell;
- `web/src/views/tonight/TonightScreen.tsx`, `TonightView.tsx`, `tonight.css`, `web/src/lib/tonight.ts`;
- data in `web/public/data/`: `market_state.json` (router, phase, breadth, fii_dii), `ipo.json` (items with class, near-buy-point), `ep.json` (recent events, gap %, holding status), `presence.json`, `lane_ledgers.json`;
- `design/data/decisions/decisions_<latest>.json` (rows with lane, symbol, entry, stop);
- `design/data/feeds/participant_oi.jsonl` (FII future_index_long/short);
- `design/data/feeds/index_history.jsonl` (NIFTY 50, NIFTY SMALLCAP 250).

## Build
1. **`web/tools/decision_strip.py --session <S>` → `web/public/data/decision_strip.json`** (atomic write via `atomic_io.write_json_atomic`; add the safe_path guard line used in `event_guard.py` before importing it). As-of only.
   - **state block:**
     - router state + phase;
     - % of stocks above the 50-day;
     - Nifty 50 and Smallcap 250 1-month returns (21 sessions);
     - FII index-futures long share = long / (long + short), latest, plus the direction of its 10-session average.
   - **sentence:** generated from rules, never free text. Template: "MARKET: <CHOPPY|EXPANDING> for small/mid · large caps <lifting|lagging> (<FII covering shorts|FII adding shorts|FII flat>)". The small/mid word comes from the Smallcap 250 1-month return plus breadth; state the thresholds in code comments. Add a numbers line and an implication line chosen from a fixed table keyed by state × spread sign.
   - **lanes:** one row per evidence cell:
     - `label`;
     - `tonight_count` and up to 3 example symbols from that cell's `match` (IPO: class + near buy point; EP: gap 8–12% and still holding; decisions: lane ids; presence: unusual rows);
     - `evidence_word` and `evidence_number` for the current router state from `verdict_by_state`;
     - `action` from `action_rules`. PILOT only if the cell asks for it AND `config/risk.json` `risk_profile` is ULTRA_HIGH; otherwise WATCH;
     - `source` path.
   - **forward_paper line:** decision days frozen in the last 5 sessions / 5, and unresolvable rows per lane, from `lane_ledgers.json` and `design/data/decisions/`.
   - Missing inputs → that field is `null` with a `missing` reason. Never guess.
2. **Front end:** a `DecisionStrip` component in `web/src/views/tonight/`, rendered on TONIGHT step 1 in the empty canvas under the weather card, exactly per the wireframe:
   - header line, numbers line, implication line;
   - the lane table (LANE · TONIGHT · EVIDENCE · ACTION);
   - the forward-paper line.
   - Brutalist house style (existing `tonight.css` tokens).
   - **No blue anywhere** (blue = ACT only; nothing is PROVEN).
   - `why ▸` opens the evidence source path as text; example symbols open the existing stock drawer.
   - Also give the "Engine tonight" bar units ("setups fired tonight").
   - Remove nothing.
3. **Tests:**
   - pytest for the sentence rules (4 fixtures: chop + large up + FII covering, etc.), the action mapping, and the missing-input path;
   - vitest render test for the strip (rows, words, no blue class);
   - `tsc` clean.

## Rules
- Do NOT edit `web/tools/refresh_all.py`. The orchestrator wires the nightly step.
- Do not touch the files the UX-P0 data-fix job is editing: lane producer, `lane_ledger.py`, `build_ipo.py`, setups label code. Read them only.
- No git. Never read `.env`. Don't stop processes on ports 8181/4173/5197/5198. The dev server on 5198 is already running.
- Run `python web/tools/decision_strip.py --session 2026-11-04` and report the JSON summary (sentence, lane rows).
- Append ONE MODEL_WORK_LOG line `attr-satmaps-ds-strip-20261105-001`.
- Final message:
  - files changed;
  - test counts;
  - the generated sentence + lane rows for 2026-11-04;
  - any input that was missing.
