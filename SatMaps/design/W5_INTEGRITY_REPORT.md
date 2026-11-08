# Wave 5 Integrity Fixes Completion Report

Attribution-ID: attr-satmaps-wave5-integrity-fixes-20261027-001

## 1. Overview
Implemented all six integrity items specified in `SatMaps/design/agent_briefs/wave5_integrity_task.md` following the findings in `design/FABLE_REVIEW_2026-10-26.md`.

## 2. Deliverables & Changes

### Item 1: Evidence Gate
- **Files**: `SatMaps/web/tools/registry.py:44-150`, `SatMaps/design/data/feature_registry.json:7-36`
- `registry.py`: Added `can_promote()` and updated `can_act()`. Requires machine validation fields:
  - `n >= 300`
  - `ciLow > 0`
  - `last12mMeanR >= 0` (validated against ledger summary)
  - `source` path verified with verifiable numbers in file.
- `feature_registry.json`: Demoted `lp_post_flush` to `UNPROVEN` (`ciLow: -0.18`, `last12mMeanR: -0.07`, `ciHigh: 0.66`). True evidence string recorded.
- **Consumer handling**: `snipes.py` marks `act_ok = False`, preventing any ACT promotion; candidates fall back to `STALK` or `WATCH`.

### Item 2: Fillable Entry
- **Files**: `SatMaps/web/tools/snipes.py:108-164`, `SatMaps/web/tools/snipe_ledger.py:114-145, 175-220`
- `snipes.py`: Primary `entry` is now next-session buy-stop above today's high (`round(max(high * 1.001, high + 0.05), 2)`), `entryBasis: "buy-stop above today's high, next session"`. `entryAlt` set to "today's close (not fillable after 18:00)". Added `entryNextOpen`. Risk, R-levels, and sizing recomputed off fillable entry.
- `snipe_ledger.py`: Added `fill_mode='buy_stop'` in `resolve_trade`, `buyStop` evaluation in `score_record` and `resolve_pending` (void if next session high < entry; fill at `max(entry, open)`). Added `buyStop` block in `summarize`.

### Item 3: Risk Vetoes on Size
- **Files**: `SatMaps/web/tools/snipes.py:168-245`, `SatMaps/web/tools/guardrails.py`
- Sizing overrides enforce `shares = 0` and `qty = 0`, `binding = 'veto'`, with explicit `sizeVetoReason`:
  - Results 0–1 sessions ahead (`results in 0-1 sessions`)
  - `firstSupplyR < 1.0` (`supply obstacle too close (< 1.0R)`)
  - Footprint `DISTRIBUTION` (`distribution footprint today`)
  - Circuit-lock / UNBUYABLE (`circuit-locked or UNBUYABLE`)
  - Portfolio capacity check against `positions_copilot.json` and `config/risk.json` (`portfolio heat >= 5.0%` or `positions >= 6`: `portfolio full`).

### Item 4: Loss-Lock Clock
- **Files**: `SatMaps/web/tools/risk_limits.py:221-224, 271`, `SatMaps/web/tools/refresh_all.py:150-165`
- `risk_limits.py`: Fixed `when <= reset_at` in `is_locked` so daily/weekly loss-locks active at plan time (09:15 inclusive) protect next morning plans.
- `refresh_all.py`: `apply_risk_lock` zeroes `shares` and `qty`, and writes `riskLock: True` into `setups.json`.

### Item 5: One Regime, One Breadth Number
- **Files**: `SatMaps/web/tools/regime.py:25-95`, `SatMaps/web/tools/build_monitor.py:75-92`
- `regime.py`: Canonical breadth definition established: `Percent of the liquid non-ETF universe closing above its own 50-session simple moving average`. Emits `breadthPct` (16.6 on 2026-10-26) and `breadthDef`.
- `build_monitor.py`: Rewired `verdict` to read `regime.py` state (`FLUSH`). Preserved legacy label as `legacyVerdict` (`STAND ASIDE`). Exposes `breadthPct` and `breadthDef`.

### Item 6: Pipeline Order and Clustered N
- **Files**: `SatMaps/web/tools/refresh_all.py:205-245`, `SatMaps/web/tools/snipe_ledger.py:260-295`
- `refresh_all.py`: Reordered pipeline so `cluster radar`, `W4C_STEPS` (`rs_quality`), and `w2_wire` (`theme_tells`) run before `readings` and `build_setups`.
- `snipe_ledger.py`: Distinct sessions counted alongside trade N in `_stats`. Brake threshold requires `sessions >= 15` (`BRAKE_MIN_SESSIONS = 15`) rather than just clustered trade counts.

## 3. Verification & Test Suite
- Comprehensive suite `test_w5_integrity.py` (12 tests) created and 100% passing.
- Full regression suite run:
  ```bash
  pytest SatMaps/web/tools SatMaps/tools/feeds/test_feeds.py SatMaps/tools/testlab -q -p no:cacheprovider --basetemp SatMaps/design/agent_briefs/_pyt_w5
  ```
  Result: **875 passed, 1 skipped, 0 failed** in 328.60s.
