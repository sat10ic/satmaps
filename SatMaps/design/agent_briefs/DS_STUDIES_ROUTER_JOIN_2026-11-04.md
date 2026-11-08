# DeepSeek brief: EP ladder + IPO study read the as-of router history and get rebuilt (SatMaps)

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`; pytest `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_studies`.
Read first: `design/research/ROUTER_HISTORY_DISAGREEMENT_2026-11-04.md` (esp. §7), `web/tools/market_state_history.py`, `design/data/market_state_history_asof.jsonl` (742 sessions, provenance persisted | recomputed_asof; 2023-11-01..2024-08-22 = UNKNOWN_WARMUP), graph nodes EP_HORIZON_LADDER and IPO_OUTCOME_STUDY in `design/build_graph_v2.json`, and the study producers (`ep_study.load_router_history`, `ipo_study` — grep `web/tools`).

## Problem
The EP ladder and the IPO study still read persisted-only router rows, so the EP screen shows "No plotted outcomes" (2 router-known of 705) and the IPO study is not splittable by state. The as-of history now gives EP 608/706 and IPO 20,723/20,723 known states.

## Build
1. Point both producers' router-state join at `market_state_history_asof.jsonl` (through a function in `market_state_history.py`, not a raw file read in two places); keep provenance per observation (`persisted` | `recomputed_asof` | `UNKNOWN_WARMUP`) and expose a per-cell provenance count.
2. IPO study de-duplication (audit H3: 20,373 rows were repeated daily attempts over 136 symbols): one event per (symbol, base/breakout episode) — define the episode from the existing class/breakout fields (first qualifying trigger of a base; a new episode only after the base resets per the class rules); report raw-attempt counts separately. Do not invent a fixed N-session rule; derive it from the class definitions and say how.
3. Rebuild `web/public/data/ep.json` study ladder block and the `ipo.json` study block for session 2026-11-03 by running only those producers (find their CLIs; do NOT run the full nightly). Cells with n < 30 stay greyed / INSUFFICIENT-N.
4. Verify 3 EP and 3 IPO cells by a second route from raw bars (bhav store) in the report.
5. Tests: producers use the as-of source; dedup episodes on a fixture; provenance counts.

## Report `design/research/EP_IPO_STUDIES_ROUTER_JOIN_2026-11-04.md`
EP ladder table by router state × gap bucket × horizon (D1/D3/D5/D10/D20/D60): median, win %, MFE, share reaching +2 ADR before a close under the day-1 low, n — and a plain-English answer to the owner's question "is 30 days the right checkpoint for EP/dEP?". Same for IPO by Chhirag class × listing-age × state. Verdict words only (PROMISING-IN-STATE / WEAK / UNPROVEN / INSUFFICIENT-N).

## Rules
Edit only the study producers' router-join/dedup code, `web/tools/market_state_history.py` (add a reader function only), their tests, the report; write `ep.json`/`ipo.json` only via their producers. Do not touch `web/src`, refresh_all.py, teachers, archetypes, polykit. No git; never read `.env`; never stop processes on ports 8181/4173/5197/5198. Append ONE MODEL_WORK_LOG line `attr-satmaps-ds-studies-router-join-20261104-001`. Final message: before→after known-state counts, the EP answer in one paragraph, test results.
