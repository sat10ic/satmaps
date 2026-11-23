# tools/intraday: the intraday execution gate (Phase 1, offline)

What is built and why: `design/INTRADAY_GATE_SPEC_ADAPTED_2026-11-23.md`. Supplied spec: `design/reviews/INTRADAY_EXECUTION_GATE_SPEC_SUPPLIED_2026-11-23.md`.
Paper only. Nothing here places an order, reads a token or makes a network call. Stdlib only. Every threshold is chosen, not tested.

| File | Job |
|---|---|
| `gate_config.py` | Frozen constants (thresholds, clock, costs, read rule) |
| `gate_adapter.py` | `Bar5m`, the `IntradayFeedAdapter` protocol, `CsvReplayAdapter` over the collector's CSVs (VWAP, opening range, sessions and the closing-auction rule from `bars.py`) |
| `shortlist_export.py` | `web/public/data/intraday_shortlist.json` from the evening payloads; refuses to write at or after 09:15 on the trade date |
| `gate_engine.py` | Closed 5-minute bars only: four signals, breadth veto, states, once per symbol per day, Day-1 abort, MOMENTUM_15 checklist, live JSON |
| `paper_ledger_intraday.py` | Arms A, B, C; itemised and flat costs; 20/60-session settlement; append-only, atomic; the read |
| `replay.py` | Runs the engine day by day over collected bars and writes a pre-check report |
| `test_gate.py` | Synthetic-bar tests |

## What runs where

| | Cloud copy | Owner's machine |
|---|---|---|
| Tests | yes | yes |
| Shortlist export | yes, but admits nobody: seasoning and the volume curve need local data | yes |
| Replay (pre-check) | no: `design/data/intraday/` is not in the cloud | yes |
| Live gate (Phase 2) | no | yes, after the live adapter is written |

## Phase 1 on the owner's machine

Run from `C:\Users\satta\Downloads\koreanguy\SatMaps`, after the nightly.

1. Bars: the collector must have 5-minute bars for the shortlist names, the breadth set and NIFTY (see `README.md`; the token step is the owner's).
   `python tools\intraday\collect.py --since 2026-08-01 --tf 5 --symbols top50`
2. Liquid age for tonight (needs numpy and the daily store; writes no token or price):
   ```
   python -c "import sys,json; sys.path.insert(0,'web/tools'); import panel_fixed as pf, liquid_age as la; P=pf.load_panel(); A=la.liquid_age(la.liquid_list(P)); t=P.T-1; json.dump({'session': str(P.dates[t]), 'ages': {s: int(A[t, i]) for i, s in enumerate(P.syms)}}, open('design/data/intraday/liquid_age_latest.json', 'w'))"
   ```
   The exporter ignores the file if its session is not the evening payloads' session. (Unverified: `P.dates[t]` prints as `YYYY-MM-DD`.)
3. Shortlist (before 09:15 on the trade date):
   `python tools\intraday\shortlist_export.py --liquid-age design\data\intraday\liquid_age_latest.json`
   Add `--trade-date YYYY-MM-DD` on the eve of a holiday (the default is the next weekday), `--rebalance yes` on the first session after a month-end if the momentum payload did not flag it.
4. Replay pre-check over the collected range:
   `python tools\intraday\replay.py --since 2026-09-01 --until 2026-11-20 --shortlist web\public\data\intraday_shortlist.json --lookahead-check`
   or with a plain list: `--symbols A,B,C` or `--symbols names.txt`. Output: `design\data\intraday\gate_replay\<since>_<until>\` (`precheck_report.json`, `events.json`, `paper_ledger_intraday_replay.json`). It refuses to overwrite a run unless `--overwrite`. Exit code 1 if the look-ahead self-check finds a trigger that changes when later bars are hidden.

The replay is a check of the mechanics, never the registered read: one symbol list for every day, no per-day seasoning, no band or depth, previous close = last continuous 5-minute bar.

## Phase 2 needs

- **A live Dhan adapter** implementing `IntradayFeedAdapter` (`get_closed_bars`, `get_benchmark_return`, `get_universe_vwap_breadth`), reading bars only at bar end + 5 seconds, plus circuit bands and ask/bid depth at 09:15. It is written and run on the owner's machine. **The owner logs in himself; the adapter reuses his existing token flow and never handles, stores or prints a token.**
- Check the broker's instrument limit for the 100-stock breadth set plus the shortlist and NIFTY (Unverified).
- A small runner: each bar, `GateEngine.step`, `write_live` to `web/public/data/intraday_gate_live.json`, ledger `save` to `web/public/data/paper_ledger_intraday.json`; at 15:40, Day-1 settlement; each evening, hold settlement from the daily file's closes.
- **Freeze the registration md5** of `gate_config.py`, the adapted spec and the read rule before live Day 1, and commit it before the first live bar.

## Tests

```
python -m pytest -p no:cacheprovider tools/intraday
```

`test_gate.py`: 35 tests, synthetic bars only. In the cloud copy `test_collect.py` cannot be collected (it imports `chartforge`'s `dhan_history`, not in this copy); the other existing tests pass.
