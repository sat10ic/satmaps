# tools/intraday: minute-bar collector and pre-registered intraday studies

Stdlib only. Run from `C:\Users\satta\Downloads\koreanguy\SatMaps`.

## Run after the token is refreshed

The collector checks the token first. If it is not VALID it prints
`Dhan token expired: run SatMaps\Dhan Login.cmd`, exits 2, and makes no data call.
Refresh the token with `Dhan Login.cmd`, then:

```
python tools\intraday\collect.py --since 2026-08-01 --tf 5 --symbols top50
python tools\intraday\studies.py --init-prereg design\data\intraday\prereg\I01_orb.json
```

Edit the `hypothesis` line and, if needed, the `grid` in that JSON. The loader refuses the
template until the hypothesis is written. Then freeze and run it:

```
python tools\intraday\studies.py --prereg design\data\intraday\prereg\I01_orb.json
```

Dry check with no token and no API call: `python tools\intraday\collect.py --plan --tf 1,5,15,75 --symbols inplay`.

## collect.py

- `--symbols`: `top<N>` (presence.json rank), `inplay` (in_play.json IN PLAY), a `.txt` or `.json` file, or a comma list. Index targets NIFTY and MIDCAP are added unless `--no-index`.
- `--tf`: `1`, `5`, `15`, `75`. 75m is resampled from 5m anchored at 09:15, because Dhan has no 75-minute interval. Asking for 75 also writes the 5m file.
- Storage: `design/data/intraday/<tf>/<SYMBOL>/<YYYY-MM>.csv` (`1m`, `5m`, `15m`, `75m`). Columns: `ts` (epoch seconds, bar start), OHLCV.
- Resumable: `design/data/intraday/manifest.json` records every finished month job. Re-running skips done and empty months. The current month is always refetched. A 401 mid-run stops the run with the token message. 429 retries after 5 s and 10 s, then records an error for that month.
- Calls reuse `chartforge/tools/dhan_history.py` (`chunks`, `one_chunk`, `creds`, `security_id`). Token status comes from `SatMaps/tools/dhan_token.py` `status(quiet=True)`. The index request reuses the same endpoint and headers, because `one_chunk` is hard-wired to `NSE_EQ`.

### API limits (from dhan_history.py)

- Window: `chunks()` steps 89 days, so each request spans at most 90 calendar days inclusive. The collector asks for one calendar month at a time.
- Intervals in the client: `1m`, `5m`, `15m`, `1h` (60). No 75-minute interval.
- Timeout 30 s per request. No retry and no rate limit inside the client. The collector adds its own spacing (`--rate`, default 1.5 s) and 429 backoff.
- Dhan's published rate limit is not verified here (no network).

## bars.py

Loader, session calendar, VWAP (typical price times volume, reset each session), opening range (5, 15, 30, 60 min), first hour, last hour, final hour 14:30–15:10, and resample.

Closing auction: for F&O names from 2026-08-03, bars starting at or after 15:15 are dropped by `continuous()`. The rule comes from `web/tools/auction.py`, the one source for that decision.

## studies.py

| Study | Signal (completed bars only) | Entry | Stop | Exit |
|---|---|---|---|---|
| `orb` (I01) | Top-N by 09:15–09:20 RVOL; close above opening-range high; OR width at least 20 bps | next bar open | opening-range low | target R, stop, or 15:10 |
| `gap_go` (I02) | Gap up at least `gap_bps`, top-N RVOL; close above first-5m high | next bar open | first-5m low | same |
| `gap_fade` (I02) | Gap down, below-median RVOL; close back above prior close (long-only mirror) | next bar open | lowest low since the open | same |
| `reclaim` (I03/I04) | VWAP lost after 09:30, then reclaimed on above-average volume | next bar open | pullback low | target, stop, VWAP loss, or 15:10 |
| `final_hour` (I07) | 14:45 bar closes above VWAP and the 14:30 open; window volume at or above `vol_ratio` times the day's pace | next bar open | 14:30–14:45 low | target, stop, or 15:10 |

- Same-bar stop-first. Gap-through fills at the open. Slippage `slip_bps` per side, plus half the bar range for first-5-minute entries and last-15-minute exits.
- Costs (catalogue 1.3, Rs 1 lakh each way): STT 0.025% sell, stamp 0.003% buy, transaction 0.00307% each side, SEBI Rs 10 per crore, brokerage lower of 0.03% or Rs 20 per order, GST 18%. The cost is about 82.7 rupees per lakh each way, or 8.3 bps.
- Control: per trade, random entries 10:00–14:00 on the same symbol-day, same stop %, same target R, time exit only.
- Verdicts. `PROFITABLE AFTER COSTS`: lower bound of mean net R above 0 AND lower bound of lift over control above 0. `LIFT ONLY`: lift lower bound above 0 only. `NO EDGE SEEN`: otherwise, or under `min_trades`. Bounds are one-sided bootstrap at alpha divided by the number of variants (Assumption: Bonferroni across the grid).
- Regimes: results are split at 2026-08-03 and 2026-09-07 (`by_regime`).
- Pre-registration: the spec is identified by its sha256. A run needs a `registered` date and a real hypothesis. Each run writes `design/data/intraday/results/<name>_<sha8>.json` and trades CSV, and appends a line to `design/data/intraday/trials.jsonl`.

## Unverified (check on the first live run)

- Dhan timestamps read as true epoch seconds with a 09:15 IST first bar, as in `web/tools/barfi_15m.py`.
- Whether candles after 15:15 include the closing-auction print for F&O names.
- Index request: `exchangeSegment` `IDX_I`, `instrument` `INDEX`, and scrip-master segment `I` with names NIFTY and NIFTY MIDCAP SELECT. If a job errors with "no security id found", check the master's index columns.
- Dhan brokerage schedule and rate limits.

## Tests

```
python -m pytest -p no:cacheprovider --basetemp design/agent_briefs/_pyt_intraday tools/intraday
```

56 tests, synthetic bars only. The token-expired path is tested with a mocked status and a mocked data call that fails the test if reached. No real Dhan call is made by the tests.
