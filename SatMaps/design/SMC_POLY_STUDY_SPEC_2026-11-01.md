# SMC / Wyckoff / Fib-book setups: polymorphic NSE study (spec)

Date: 2026-11-01. Owner ask: "Yes, spec + run". This retests the book setups the way the owner's rule requires: conditioned by regime, chop, sector and footprint, not pooled.

Sources:
- *The Unicorn Model* (Tominaga).
- *Wyckoff 2.0* (Villahermosa); digest at `scratchpad/pdf_wyckoff/digest.md`.
- *Advanced Technical Analysis* (Jon Fibonacci); digest at `scratchpad/pdf_fib/digest.md`.
- Prior pooled results: `design/PA_DIALS_STUDY_2026-11.md`. FVG midpoint −0.379R (n 3446), SMC sweep −0.486R (n 2260), SMC zone −0.321R (n 2053). Those were pooled with on/off regime filters only.

Owner rules this obeys:
- Tests run last; preregister before outcomes.
- 2-year window; strict holdout of the last 4 months.
- Pooled ≈ 0 or negative means UNPROVEN, not REJECTED.
- Condition on regime × character × footprint × theme with shrinkage, FDR and walk-forward.

## 0. Why a new module, not an edit of `study_phase_d.py`

`study_phase_d.py` is marked LEGACY (header line 3) and has four defects this study must not inherit:

1. **No paired baseline.** It never sets `baseline_r`, so `grid._stats` returns `p_value = 1.0` for every cell (`tools/testlab/grid.py:183`). Its "0 cells pass FDR" is therefore structural, not evidence.
2. **Entry ignores the setup's own level.** `resolve_phase_d_trades` always buys stop above the signal-bar high (E1) or limits at close − 0.75 ADR (E3). Zone setups (FVG, order block, Unicorn) need their own limit level, valid for several sessions.
3. **`theme_state` is fake.** It is `favorable` whenever a stock has any theme mapping (line 414). That is membership, not sector strength.
4. **No family-level primary.** It scores E1–E4 × 7 exits as separate grid runs with no correction across them.

## 1. Deliverables (paths)

- `SatMaps/tools/testlab/study_smc_poly.py`: new module, with the same CLI shape as Phase D (`--dry-run`, `--preregister`, `--final`, `--upto`).
- `SatMaps/tools/testlab/test_study_smc_poly.py`: pytest.
- Outputs go under `SatMaps/design/data/smc_poly/`: `dryrun.json`, `smc_poly_prereg.json`, `edge_map.json`, `REPORT.md`.
- Final write-up: `SatMaps/design/SMC_POLY_STUDY_2026-11.md`. The orchestrator writes it.

Reuse; do not re-implement:
- `JLAW.load_panel`, `JLAW.load_opens`, `JLAW._theme_map`, `JLAW.liquidity_tier`.
- `RGM` regime rows and `RGM._core` / `RGM.market_er15`.
- `GRID` (GridConfig, PassBars, registration_record, run_grid, holdout_start).
- `PREREG.write_registration`.
- `LEDGER.resolve_trade`, `LEDGER.tier_costs`, `LEDGER._tranche_exit`.
- `adr.adr20_pct`.
- The annotation block for the existing axes (`chop_er15`, `confluence`, `footprint_cls`, `quant_trend`, `ddr20`, `rsi2_band`, `rank_tier`): import or copy the logic of `study_phase_d.extract_all_events` section 3 unchanged.

Do not edit `study_phase_d.py`, `snipe_ledger.py`, `grid.py` or any `web/` file.

## 2. Window, universe, ticks

- Window: `WINDOW_START = "2024-10-28"`, end = `--upto` (default latest session). Holdout = `GRID.holdout_start(end)` .. end, sealed until `--final`.
- Universe: `RGM.liquid_row(p, t)`. Skip `t < 60`. Skip the regime states Phase D skips. Skip scale breaks in the prior 260 sessions (same `JLAW._scale_breaks` gate as Phase D, lines 210–232).
- Tick = 0.05. ATR14 = Wilder ATR of the stock on bars ≤ t. Long only.
- Cooldown: 5 sessions per (family, symbol), same `_fresh_gate` logic.
- Every signal uses bars ≤ t only. Entry and fill use bars > t.

## 3. Setup families (daily, long)

Each event row carries:
- `family`, `date`, `symbol`, `row`, `col`;
- `entry`, `stop`, `entry_mode` ∈ {`buy_stop`, `zone_limit`}, `valid_sessions`;
- `tp1`, `tp2` (price levels, may be None);
- `atr14`, `adrPct`;
- plus all axis fields (§4).

Swing high/low = 3-bar fractal (high[k] > high[k±1], high[k] > high[k±2]), confirmed only once bar k+2 ≤ t exists.

**F1 SWEEP_RECLAIM.** Sources: Unicorn sweep, Wyckoff spring R01, Fib stop run R01.
- Signal: `ref = min(low[t-20 : t])`, where the bar holding `ref` is at least 4 sessions old (index ≤ t−4), and `low[t] < ref` and `close[t] > ref`.
- Entry: buy_stop at `high[t] + tick`, valid 1 session.
- Stop: `low[t] − tick`. Skip if `entry − stop > 1.5 × atr14`.
- TP1 = highest high of bars t−5..t. TP2 = most recent confirmed swing high above entry within 60 sessions, else None.

**F2 FVG_RETRACE.** Source: Unicorn FVG.
- Signal at t (the third candle), all of:
  - `low[t] > high[t−2]` (bullish gap);
  - gap size `low[t] − high[t−2] ≥ 0.5 × atr14`;
  - middle bar t−1 is the displacement bar: body ≥ 60% of its range, and range ≥ 1.2 × atr14.
- Entry: zone_limit at the midpoint (consequent encroachment) `(high[t−2] + low[t]) / 2`, valid 10 sessions.
- Stop: `high[t−2] − tick` (zone bottom).
- TP1 = `high[t]`. TP2 = next confirmed swing high above `high[t]` within 60 sessions, else None.

**F3 UNICORN.** Source: Unicorn model, the full three-phase rule.
- An F1-style sweep low `s` at bar ts, with t−10 ≤ ts ≤ t−1.
- Then market-structure shift: `close[t] > H`, where H = the last confirmed swing high before ts.
- Breaker = the last up-close candle (close > open) at or before that swing high's bar; zone = [open, close] of that body.
- An F2 FVG formed within ts+1..t whose zone overlaps the breaker body. The overlap zone = intersection of the two.
- Entry: zone_limit at the top of the overlap zone, valid 10 sessions.
- Stop: `s − tick`.
- TP1 = highest high from ts..t (internal liquidity). TP2 = next confirmed swing high above TP1 within 120 sessions, else None.

**F4 ORDER_BLOCK_RETEST.** Source: Fib "institutional candle" R03/R04, SMC order block.
- Bar k (t−10 ≤ k ≤ t−1) is down-close.
- Bar k+1 closes > `high[k] + 1.5 × atr14(k)` and breaks the last confirmed swing high.
- Event at t = the first bar where those conditions are complete. Only one event per k.
- Entry: zone_limit at the body midpoint of bar k, valid 10 sessions.
- Stop: `low[k] − tick`.
- TP1 = high of the impulse leg up to t. TP2 = None.

**F5 SOS_BAR.** Source: Wyckoff R03 + R18.
- Bar t has range ≥ 1.5 × atr14, DCR = (c−l)/(h−l) ≥ 0.667, and volume ≥ 1.5 × median volume of t−20..t−1.
- Entry: buy_stop at `high[t] + tick`, valid 1 session.
- Stop: `low[t] − tick`.
- TP1 = entry + 1 × (entry − stop). TP2 = most recent confirmed swing high above entry within 120 sessions, else None.

**F6 SECTOR_DIVERGENCE_LEADER.** Source: Fib correlation divergence R09.
- Peer basket = equal-weight close of `theme_peers[sym]` excluding sym (needs ≥ 4 peers with data).
- Signal at t, both legs within t−15..t, all of:
  - the stock prints a higher low: its latest confirmed swing low > its previous confirmed swing low;
  - the peer basket prints a lower low: its latest confirmed swing low < its previous one;
  - `close[t]` is above the stock's latest swing low.
- Entry: buy_stop at `high[t] + tick`, valid 1 session.
- Stop: stock's latest swing low − tick.
- TP1 = entry + 1R. TP2 = None.

**Ambiguity rulings (2026-11-01, orchestrator; these override the family text above):**
- **Q-F3.** Use the MOST RECENT qualifying sweep bar ts in t−10..t−1. Among FVGs in ts+1..t whose zone overlaps the breaker body, use the MOST RECENT one (latest third candle). Fire only on the first t at which the MSS close completes for that ts, so there is one event per ts.
- **Q-F4.** Window reading, with "last down candle before the move" made explicit:
  - For each down-close bar k, the impulse bar is the first m in k+1..k+3 where all of:
    - bars k+1..m are all up-close;
    - `close[m] > high[k] + 1.5 × atr14(k)`;
    - `close[m] >` the last swing high confirmed as of m.
  - The event fires at t = m, one per k. If no such m exists, there is no event.
  - The "t−10 ≤ k ≤ t−1" text is superseded.
- **Q-F6.** The basket is the CHAINED mean of peer daily returns (equal-weight index, base 100 at the first common date; a peer missing on a day is left out of that day's mean). `sector_state` (a) uses the 20-session return of this same index.

Delivery arm, applied to F1 only, as an axis not a separate family. `deliv_spike` ∈ {`yes`, `no`, `na`}: yes when delivery % on t ≥ 1.2 × its median over t−20..t−1. Delivery comes from `bhav_store` (`dp` field).

> **Stop-and-report point A.** `bhav_store.py:52` says UDiFF files carry no delivery %. Before building the axis, measure the share of (symbol, session) rows in the window with a finite delivery %. If under 80%, set the axis to `na` everywhere, record the coverage number, and continue; do not invent a source.

## 4. Conditioning axes

All axes are point-in-time ≤ t.
- Phase D axes, same definitions: `regime`, `chop_er15`, `fno`, `liquidity`, `footprint_cls`, `confluence`, `quant_trend`, `ddr20`, `rsi2_band`, `rank_tier`.
- Drop `theme_state` (defect 3). Replace it with **`sector_state`** ∈ {`leading`, `neutral`, `lagging`, `na`}:
  - Peer basket as in F6. Score = mean of two percentile ranks across all stocks' baskets on date t:
    - (a) 20-session basket return minus market 20-session return;
    - (b) share of peers with close > SMA50.
  - Leading = top tercile; lagging = bottom tercile; `na` if fewer than 4 peers.
  - Assumption: theme membership comes from today's taxonomy (`JLAW._theme_map`), not a dated one, which leaks a little survivorship. Record this in the report.
- `deliv_spike` (F1 only; see §3).
- `family` replaces `archetype` as the first cell key.

Cells, declared from fresh events in the dry run (outcome-free):
- 2-way: (family, axis=level) for every axis above.
- 3-way: (family, A, B) with A ∈ {`regime`, `chop_er15`, `sector_state`, `liquidity`} and B ∈ {`chop_er15`, `sector_state`, `footprint_cls`, `confluence`, `rsi2_band`, `deliv_spike`}, A ≠ B.
- Keep a cell only if N ≥ 30 (`MIN_N`). The grid's PassBars: `min_n=100`, `thin_n=30`, `fdr=0.10`, as Phase D.

## 5. Fills and exits

**Fill rule:**
- buy_stop: call `LEDGER.resolve_trade(..., fill_mode="buy_stop")` with bars from t+1.
- zone_limit: scan k = 1..`valid_sessions`. The first k where the trade-through test passes (`open[t+k] < entry` or `low[t+k] ≤ entry − tick`, and high ≠ low) is the fill day. Call `LEDGER.resolve_trade(entry, stop, hi, lo, cl, fill_mode="limit", op=...)` with arrays starting at bar t+k.
  - If no fill occurs in the window, record `void="not filled"` and exclude the trade (count the voids per family).
  - If price closes below `stop` before any fill, the setup is invalidated; void it as `invalidated`.

**Exits:**
- One preregistered PRIMARY exit per family:
  - F1, F5, F6: `hold5`.
  - F2, F3, F4: `tp1_be` (the book's own exit, defined below).
- Also score `time3`, `half_1r_trail` and `hold5` (where it isn't primary) as EXPLORATORY.
- Only the primary exit enters the FDR grid run. Exploratory runs are reported in a separate table labelled "exploratory, not corrected".

`tp1_be` lives in the study module, built on `LEDGER._tranche_exit` and the same stop-fill semantics as `LEDGER._stop_fill` (gap through stop fills at the open):
- Sell 50% at TP1 (fill at TP1, or at the open if the open is above TP1).
- After the TP1 fill, the stop for the rest moves to entry.
- The rest exits at TP2 if set, else at the close of session 10 after fill.
- A stop hit before TP1 exits 100% at the stop.
- If TP1 ≤ entry, fall back to TP1 = entry + 1R.
- Costs use `tier_costs(liquidity)` for each tranche.

## 6. Paired baseline (fixes defect 1)

For every scored event, build one twin on the SAME date:
- Use a seeded RNG (`SEED = 0`, keyed on family + symbol + date so reruns are identical).
- Pick a random liquid symbol in the same `liquidity` tier with no event of any family that day.
- Copy the event's geometry in ATR units: entry offset = (entry − close[t]) / atr14, stop distance = (entry − stop) / atr14, TP levels likewise.
- Use the same entry mode, `valid_sessions` and exit rule.
- `baseline_r` = the twin's net R.

If the twin does not fill, draw again, up to 20 tries. If still unfilled, set `baseline_r = None` and log the count. The grid requires a complete pairing for a p-value below 1, so report how many rows lacked a twin.

## 7. CLI flow (the orchestrator runs it, in this order)

1. `--dry-run`. Writes event counts per family and per axis level, the declared cells, the delivery coverage figure and void counts. Outcome-free: it must not call `resolve_trade`.
2. `--preregister`. Freezes cells + pass bars + primary exits via `GRID.registration_record` / `PREREG.write_registration`.
3. `--final`. Resolves trades, attaches `baseline_r`, runs `GRID.run_grid(final=True)` on the primary exit, then runs the exploratory exits. Writes `edge_map.json` and `REPORT.md`.

The REPORT must include:
- per family: pooled N, mean net R, paired delta vs twin (CI);
- the cell table: family | cell | N | shrunk R | 95% CI | q | holdout R | status;
- per-family sector_state × chop_er15 heat table of mean net R (N in each cell);
- void counts, delivery coverage, missing-twin counts.

## 8. Tests (`test_study_smc_poly.py`, pytest, synthetic panels)

1. Each family detector fires on a hand-built bar sequence that satisfies its rule, and does not fire when one condition is removed (one negative case per condition).
2. **No look-ahead.** For 5 random real (symbol, t) events, overwrite every bar after t with garbage. The event's entry, stop, tp1, tp2 and every axis value must be unchanged.
3. zone_limit fill: fills on the first trade-through day; voids after `valid_sessions`; voids as `invalidated` if price closes below stop first; a gap through the stop on the fill day is booked as a stop at the open.
4. `tp1_be`: hand-computed net R for (a) stop before TP1, (b) TP1 then BE, (c) TP1 then TP2, (d) TP1 then time exit, including tier costs.
5. Baseline twin: same date, same liquidity tier, never the event's own symbol, deterministic under the seed.
6. `sector_state` on a toy universe with known basket returns lands in the expected tercile.
7. Dry run never calls `LEDGER.resolve_trade` (monkeypatch it to raise).

## 9. Done-test

- Tests pass.
- Dry run, preregister and final complete on the real panel.
- REPORT.md exists with every §7 table.
- The orchestrator has spot-checked 3 random trades by hand against bhav bars and confirmed the q-values are not all 1.0 (the baseline is wired).

## 10. Out of scope (recorded so it is not lost)

- Intraday: killzones, value-area 80% rule (catalogue T10), footprint/delta. These need 5/15-minute bars or tick data.
- OTE 62–79% band (catalogue S5) and gap fill: deferred to keep the FDR family small.
- Shorts.
