EGE WAVE 0 — risk profiles + lane-keyed ledger + registry byCell. Plan: design/EDGE_GENERATION_ENGINE_PLAN_2026-10-31.md §A layer 4–5, §F, §G steps 2 and 5, §I row W0. Read those first.

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps (Windows).
- Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe
- Pytest: ...\Scripts\pytest.exe, always `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_w0`
- Baseline full suite: 1,038 passed, 1 skipped (`pytest web/tools tools/feeds/test_feeds.py tools/testlab tools/test_dhan_token.py tools/test_fetch_bhavcopy_format.py design/test_build_graph.py`).

## Facts (Certain, from code exploration)
- `config/risk.json:4-21` has `risk_profile: "AGGRESSIVE"`, capital 150000, risk 1.0%, heat 5.0%, max_positions 6, loss locks −2/−4/−8/−15, 3 trades/day, 8/week, cooldown 3, min_ticket 10000. Nothing branches on `risk_profile` (`risk_limits.py:156` echoes it; `snipes.py:649` prints a literal; `test_w6_risk_guardrails.py:173` asserts AGGRESSIVE).
- Defaults duplicated in `web/tools/w6_common.py:217-228` (`DEFAULT_RISK`, loaded by `load_risk_config()` :231).
- Hardcoded copies: `web/tools/snipes.py:76-80` (`SIZE_MULT` STRIKE 1.0 / RECOVERY 0.5 / NORMAL 0.5 / FLUSH 0, `CAPITAL, RISK_PCT`, `ADTV_CAP` 0.10, `MAX_OPEN_HEAT_PCT, MAX_CONCURRENT`); `web/tools/build_setups.py:686` CAPITAL/RISK_PCT passed to scan (:756).
- `tools/testlab/portfolio_sim.py:65-71` rejects capital > 150000, risk > 1%, heat > 5%, positions > 6.
- Ledger `web/tools/snipe_ledger.py`: records idempotent by (session, symbol) only (:108); `make_records` :97-101; summary written to `web/public/data/snipe_ledger_summary.json`, split by regime state only.
- Registry `web/tools/registry.py`: `can_promote` :65, `can_act` :130; fallback at :93-97 reads only `byState['STRIKE']`.

## Build
1. **`config/risk.json`**: add `profiles` block with BALANCED / HIGH / ULTRA_HIGH per plan §F table (risk %, heat %, max positions, entries/day, entries/week, evidence multipliers {PROVEN, PROMISING_PILOT, UNTESTED}, pilot rule {min_live_n: 100, min_ci_low: -0.05, enabled: true} for ULTRA only, kelly_cap, loss locks day/week/month/peak, capacity {min_mdvt_cr, max_pct_of_mdvt}, exit style). Keep existing top-level keys for backward compatibility; `risk_profile` selects the profile. Map the existing value "AGGRESSIVE" → HIGH (same numbers as today: 1% / 5%… note plan HIGH says heat 6%: use the plan's numbers for the new profiles, but keep "AGGRESSIVE" resolving to today's exact numbers so nothing changes until the owner switches). Default stays AGGRESSIVE.
2. **`web/tools/profile.py`** (new): `@dataclass(frozen=True) Profile`, `load(path=None, name=None) -> Profile` (reads risk.json; unknown name → ValueError), `size(cell_evidence: str, regime: str, brake: float, stop_pct, price, mdvt_cr, kelly_ci_low: float|None) -> dict(shares, riskRs, binding, reason)` implementing plan §F formula `R = base × regime SIZE_MULT × evidence_mult × brake × min(1, kelly_cap·Kelly_ciLow/base)` then heat/capacity caps. `SIZE_MULT` moves here (one copy). PILOT only when profile allows and the evidence tier is PROMISING_PILOT. Never returns a status; size only.
3. **Delete the duplicates**: `snipes.py:76-80` and `build_setups.py:686` read from `profile.load()`; `w6_common.DEFAULT_RISK` stays as the file-missing fallback but is generated from the same defaults dict (one source). Behaviour with the default AGGRESSIVE profile must be byte-identical: run `python web/tools/snipes.py`-equivalent / `build_setups` unit tests and compare sizing outputs before/after on the existing fixtures.
4. **`portfolio_sim.Limits.from_config(profile)`**: ceilings come from the selected profile; keep the old hard ceiling only for AGGRESSIVE; ULTRA_HIGH (2 / 12 / 8) must be accepted. `--profile NAME` CLI flag.
5. **Ledger key**: `snipe_ledger.py` idempotency becomes (session, symbol, lane); `make_records` writes `lane` (existing snipes → `LEADER_PULLBACK`), `cell` (if the candidate carries one), `profile`. Migration: existing `design/data/snipe_ledger.jsonl` rows without `lane` are read as `LEADER_PULLBACK` (do not rewrite the file in place; reader-side default). `summarize` adds `byLane` and `byCell` blocks alongside the existing ones (do not remove existing keys; UI reads them).
6. **Registry byCell**: `registry.py` gate fallback at :93-97 looks up `byCell[cell]` when a cell is given, else `byLane[lane]`, else the old `byState` path. `can_act(feature_id, ledger_summary, cell=None, lane=None)`.
7. **Tests**: profile load/unknown/override; size formula hand-computed for each profile incl. PILOT and UNTESTED=0; AGGRESSIVE byte-identical sizing on existing snipes fixtures; portfolio_sim accepts ULTRA and still rejects out-of-profile numbers; ledger dedupe with two lanes same (session, symbol) → two records; migration reader default; summarize byLane/byCell; registry byCell lookup. Update `test_w6_risk_guardrails.py:173` only if needed (AGGRESSIVE must remain valid).

## Hard rules
Edit only: config/risk.json, web/tools/{profile.py (new), snipes.py, build_setups.py, w6_common.py, risk_limits.py, guardrails.py, snipe_ledger.py, registry.py}, tools/testlab/portfolio_sim.py, and tests for these. Do NOT touch tools/feeds/ (another session owns it), presence.py, web/src, refresh_all.py. No git. Never read .env. No network. Don't run refresh_all. No backtests. Nothing may become ACT; profiles change size only.

## Final reply (≤ 300 words)
file:line per change; test counts (new + full suite vs 1,038); proof that AGGRESSIVE sizing is unchanged (how compared); `grep -rn "CAPITAL, RISK_PCT" web/tools` output; portfolio_sim ULTRA run result; anything implausible.
