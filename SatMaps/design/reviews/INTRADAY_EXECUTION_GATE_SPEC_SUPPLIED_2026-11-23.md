# SatMaps Intraday Execution Gate — Technical Specification

**Version:** 1.0 (Draft for Pre-Registration)  
**Date:** 23 November 2026  
**Target Market:** NSE Cash Equity (IST, 09:15–15:30)  
**Primary Repo Integration:** `tools/intraday/` and `web/public/data/`

---

## 1. Purpose, Scope, and Design Constraints

This specification defines a Python-based intraday execution gate that complements SatMaps during live NSE market hours. It adapts the structural concept of a multi-indicator composite monitor while eliminating the two core flaws found in retail "ML composite" scripts—collinear lagging indicators and overlapping multi-bar accuracy scoring—and enforcing the empirical guardrails established across SatMaps' 42 daily-data studies.

### What this module does

- **Filters live entries for a pre-market shortlist only:** Evaluates 15–30 candidate stocks exported by SatMaps' evening pipeline rather than scanning the full NSE universe.
- **Replaces EOD blind-open chasing:** Uses four orthogonal intraday signals (Opening Range/VWAP structure, time-of-day relative volume pace, live relative strength, and ADR extension/circuit guard) to separate institutional follow-through from failed gap-ups.
- **Enforces a live market-breadth veto:** Suppresses breakout alerts when intraday broad-market participation deteriorates.
- **Protects Day-1 entries without killing swing winners:** Provides an intraday abort warning strictly for same-day breakout failures, then hands exit control back to SatMaps' wide daily/monthly rules on Day 2+.
- **Logs a paired, pre-registered forward paper ledger:** Measures whether live intraday gating actually beats SatMaps' legacy next-open entry in net R after realistic small-account costs.

### Explicit non-goals (hard guardrails)

- **Not a standalone stock picker:** Must never run across all ~875 liquid NSE stocks or generate signals on stocks absent from the evening SatMaps shortlist.
- **Not a swing-trade exit engine:** Must never emit intraday `SELL` signals on positions held past Day 1. Study #22 (Barrier Curve) established that tight stops (0.5x usual daily move) eject 76.8% of eventual 50%+ winners within 10 sessions, and Study #34 confirmed that extra mechanical exits degraded R.
- **Not an online ML weight-optimizer (Phase 1):** Adaptive weight tuning is disabled by default until at least 200 non-overlapping live trades are recorded and the fixed-rule gate demonstrates positive excess return over a paired blind-open control.

---

## 2. Repository Layout and Daily Lifecycle

The module follows existing SatMaps conventions (`tools/` for runnable engines, `web/public/data/` for JSON state consumed by the UI, and `design/` for pre-registrations).

| Path | Role |
| :--- | :--- |
| `tools/intraday/config.py` | Frozen threshold constants, market hours, and cost parameters |
| `tools/intraday/broker_adapter.py` | Abstract `IntradayFeedAdapter` + concrete broker/CSV implementations |
| `tools/intraday/shortlist_export.py` | Evening exporter generating `intraday_shortlist.json` from SatMaps EOD data |
| `tools/intraday/gate_engine.py` | Core 5-minute closed-bar evaluator, breadth veto, and alert state machine |
| `tools/intraday/paper_ledger_intraday.py` | Paired forward paper logger (`GATED_LIVE` vs. `BLIND_OPEN` control) |
| `web/public/data/intraday_shortlist.json` | Frozen pre-market candidate list (written before 09:00 IST) |
| `web/public/data/intraday_gate_live.json` | Live 5-minute dashboard state for SatMaps UI |
| `web/public/data/paper_ledger_intraday.json` | Append-only forward paper ledger for pre-registered read |

### Daily execution schedule (IST)

| Window (IST) | Process | Behavior |
| :--- | :--- | :--- |
| **08:45–09:05** | `shortlist_export.py` | Loads latest SatMaps evening shortlist, verifies `seasoned_days > 20` (Study #13), computes 20-session time-of-day volume curves, and freezes `intraday_shortlist.json`. |
| **09:15–09:30** | `gate_engine.py` (Warmup) | Collects the first three 5-minute bars to establish `ORH_15` and `ORL_15`. No breakout entries are triggered during the opening 15 minutes. |
| **09:30–14:45** | `gate_engine.py` (Active) | Evaluates every closed 5-minute bar (`09:35`, `09:40`, ..., `14:45`). Emits state-change alerts and appends new entries to the paper ledger. |
| **14:45–15:30** | `gate_engine.py` (Close-Only) | Stops new breakout entries to avoid late-session whipsaws; continues monitoring `DAY1_ABORT_WARNING` and logs closing range strength at `15:30`. |
| **15:40** | `paper_ledger_intraday.py` | Settles Day-1 close metrics, marks open positions to NSE EOD close, and updates paired `BLIND_OPEN` control outcomes. |

---

## 3. Input Contract: Pre-Market Shortlist Schema

`web/public/data/intraday_shortlist.json` must be frozen before `09:15 IST` so no intraday look-ahead leaks into candidate selection.

```json
{
  "trade_date": "2026-11-24",
  "generated_at_ist": "2026-11-24T08:50:00+05:30",
  "market_context": {
    "breadth_5d_surge_flag": false,
    "equal_weight_liquid_prev_close": 100.0,
    "nifty50_prev_close": 25170.30
  },
  "candidates": [
    {
      "symbol": "TITAGARH",
      "isin": "INE615H01020",
      "lane": "LEADER_SEASONED",
      "catalyst_tags": ["PROMOTER_BUY_60D", "RESULTS_FILED"],
      "seasoned_days": 142,
      "prev_close": 1240.50,
      "adr20_pct": 0.0485,
      "median_20d_turnover_cr": 84.2,
      "upper_circuit_price": 1364.55,
      "lower_circuit_price": 1116.45,
      "slot_median_cum_vol": {
        "09:30": 95000,
        "09:35": 118000,
        "10:00": 210000,
        "10:30": 295000
      }
    }
  ]
}
```

### Mandatory candidate admission rules

1. **Seasoned liquidity filter (Study #13):** Reject any candidate with `seasoned_days <= 20` on the Rs 5 Cr+ liquid list (newly-liquid stocks rose a median +21.3% pre-entry and moved -0.7% post-entry).
2. **Permitted lanes:** Only `LEADER_SEASONED` (top 5% 63-session strength, Study #36), `CATALYST_PROMOTER` (fresh promoter purchase or verified filing, Studies #20 and #31), or `MOMENTUM_15_REBALANCE` (month-end execution queue, Study #25).
3. **Time-of-day volume baseline:** `slot_median_cum_vol` stores the median cumulative volume reached by each 5-minute clock timestamp over the prior 20 trading sessions. If intraday historical bars are unavailable at launch, fall back to a standard NSE U-shaped intraday volume curve scaled by the stock's 20-day median daily volume until 20 live sessions accumulate.

---

## 4. Data Ingestion and Broker Adapter Interface

To keep the engine broker-agnostic and testable on historical 5-minute CSV archives, all live and replay data enters through a single interface in `tools/intraday/broker_adapter.py`:

```python
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, List, Dict

@dataclass(frozen=True)
class Bar5m:
    symbol: str
    bar_end_ist: datetime  # e.g., 2026-11-24 09:35:00+05:30
    open: float
    high: float
    low: float
    close: float
    volume: int
    cum_volume: int
    vwap: float            # session VWAP reset at 09:15 IST

class IntradayFeedAdapter(Protocol):
    def get_closed_bars(self, symbols: List[str], bar_end_ist: datetime) -> Dict[str, Bar5m]:
        """Return only fully closed 5m bars ending at bar_end_ist."""
        ...

    def get_benchmark_return(self, bar_end_ist: datetime) -> float:
        """Return intraday % change from prev_close for Nifty 50 (or liquid equal-weight proxy)."""
        ...

    def get_universe_vwap_breadth(self, bar_end_ist: datetime) -> float:
        """Return fraction [0.0, 1.0] of SatMaps liquid universe currently trading > session VWAP."""
        ...
```

### Anti-repainting and data hygiene rules

- **Closed bars only:** Never evaluate an in-progress 5-minute candle. Poll at `MM:05` seconds past each 5-minute boundary (`09:35:05`, `09:40:05`, etc.) and verify `bar.bar_end_ist == expected_slot`.
- **Session VWAP calculation:** If the broker feed does not supply session VWAP, compute it incrementally from 09:15 IST using `typical_price = (high + low + close) / 3.0` and `vwap_t = sum(typical_price * volume) / sum(volume)`.
- **Missing bar handling:** If a symbol prints zero volume in a 5-minute slot, carry forward `prev_close` / last close with `volume = 0`, keep `cum_volume` and `vwap` unchanged, and automatically fail `sig_relvol` on that bar.

---

## 5. The Four Orthogonal Live Signals

Each closed 5-minute bar `t` (from `09:35` to `14:45 IST`) computes four binary signals (`0` or `1`). Unlike the original TradingView script—where SuperTrend, 20 MA, VWAP, Linear Regression, and CPR all track the same trend—each signal below measures a distinct dimension of intraday behavior.

| Signal | Dimension | Formula (evaluated on closed 5m bar `t`) | Default Pass Condition |
| :--- | :--- | :--- | :--- |
| `sig_structure` | Price control | `ORH_15 = max(high[09:15..09:30])`; `bar_pos = (close - low) / max(high - low, 1e-6)` | `close > ORH_15` AND `close > vwap` AND `bar_pos >= 0.60` |
| `sig_relvol` | Participation | `rel_vol = cum_volume / slot_median_cum_vol[t]`; `cum_turnover_cr = (cum_volume * vwap) / 1e7` | `rel_vol >= 1.80` AND `cum_turnover_cr >= 1.0` |
| `sig_rs_intraday` | Relative alpha | `stock_ret = (close / prev_close) - 1`; `rs_diff = stock_ret - bench_ret`; `off_high_adr = (day_high - close) / (prev_close * adr20_pct)` | `rs_diff >= 0.010` (+1.0% vs. tape) AND `off_high_adr <= 0.35` |
| `sig_not_extended` | Risk & lock guard | `move_adr = (close - prev_close) / (prev_close * adr20_pct)`; `gap_adr = (day_open - prev_close) / (prev_close * adr20_pct)` | `move_adr <= 1.25` AND `gap_adr <= 0.80` AND `close < upper_circuit_price * 0.995` |

### Why each threshold is set this way

- **`bar_pos >= 0.60`:** Filters out 5-minute breakout spikes that immediately reject and leave a long upper wick.
- **`cum_turnover_cr >= 1.0`:** Prevents thinly traded morning prints from triggering a 2x relative volume alert on tiny rupee value.
- **`move_adr <= 1.25` and `gap_adr <= 0.80`:** Normalizes stretch to each stock's own volatility (Study #22) so high-ADR leaders aren't penalized on a flat percentage rule while preventing chasing stocks that have already exhausted their daily range.
- **`close < upper_circuit_price * 0.995`:** Mirrors Study #25's locked-day rule—never fire an actionable buy into a stock pinned at upper circuit where fills are impossible or trapped.

---

## 6. Market-Breadth Veto and Alert State Machine

### Live market-breadth veto

Before promoting any symbol to an actionable alert, evaluate the broad tape:

```python
def compute_market_veto(live_vwap_breadth: float, breadth_5d_surge_flag: bool) -> bool:
    if live_vwap_breadth < 0.35:
        return True
    if breadth_5d_surge_flag and live_vwap_breadth < 0.50:
        return True
    return False
```

- When fewer than 35% of SatMaps' liquid universe holds above session VWAP, breakout failure rates spike; alerts are suppressed.
- When SatMaps' evening `breadth_5d_surge_flag` is active (Study #36's worst-performing leader regime), the bar for live breadth tightens to 50%.

### Composite score and state transitions

Let `gate_score = sig_structure + sig_relvol + sig_rs_intraday + sig_not_extended` (integer `0` to `4`).

| State | Condition | Action / Alert | Duplicate Prevention |
| :--- | :--- | :--- | :--- |
| `ACTIONABLE_ENTRY` | `gate_score == 4` AND `market_veto == False` | Send alert; log paper entry at next 5m bar open | Fires **at most once per symbol per trading day** |
| `SUPPRESSED_VETO` | `gate_score == 4` AND `market_veto == True` | Log silently to audit table (no push alert) | Logged once per symbol per day for veto validation |
| `EXTENDED_SKIP` | `sig_structure == 1` AND `sig_relvol == 1` AND `sig_not_extended == 0` | Mark as over-extended / circuit-locked in UI | No alert |
| `WATCH_READY` | `gate_score == 3` AND `sig_structure == 1` AND `sig_not_extended == 1` | Highlight in live UI table | No alert |
| `NO_ACTION` | All other states | Display current signal breakdown only | No alert |

### Day-1 failure monitor (strictly same-day entries only)

Once a position is entered on Day 1, the engine tracks `entry_bar_low` and `vwap`. It emits a single `DAY1_ABORT_WARNING` only if a closed 5-minute bar satisfies **all three** conditions:

1. `bar.close < min(entry_bar_low, bar.vwap * 0.992)`
2. `bar.volume >= 1.5 * median_5m_bar_vol_today`
3. Position was opened on the current `trade_date` (`holding_days == 0`)

On `holding_days >= 1`, this monitor is **hard-disabled** for that symbol. Exit management transfers exclusively to SatMaps' daily wide-stop rule (2.5x–3.0x `adr20_pct`) or Slow Strength's month-end rank buffer.

---

## 7. Special Execution Mode: `MOMENTUM_15` Monthly Rebalance

When `lane == "MOMENTUM_15_REBALANCE"` (first trading session after month-end, Study #25), the engine bypasses the 4-signal breakout gate and runs a dedicated low-slippage execution checklist designed for small (`Rs 10,000`) equity delivery tickets:

1. **Skip opening volatility (`09:15–09:30 IST`):** Do not place market orders at 09:15 when bid-ask spreads on Rs 5–20 Cr/day stocks are widest.
2. **Circuit lock check (Study #25):**
   - For **Buys:** Verify `bar.close < upper_circuit_price * 0.995` and non-zero ask depth. If locked at upper circuit, defer order to the next session.
   - For **Sells:** Verify `bar.close > lower_circuit_price * 1.005` and non-zero bid depth. If locked at lower circuit, carry unsold until unlocked.
3. **VWAP limit staging (`09:30–10:30 IST`):** Suggest a limit order anchored within `±0.25%` of session VWAP rather than crossing a wide spread.

---

## 8. Pre-Registered Forward Paper Ledger and Validation Protocol

Following SatMaps' research standard, no real capital should rely on the intraday gate until it passes a pre-registered forward test recorded in `web/public/data/paper_ledger_intraday.json`.

### Paired A/B design (measuring incremental value)

Every time a shortlisted stock fires `ACTIONABLE_ENTRY`, the paper logger records **two paired trades**:

- **Arm A (`GATED_LIVE`):** Simulated fill at the **open of the next 5-minute bar** (`t + 1`) after the closed-bar trigger.
- **Arm B (`BLIND_OPEN_CONTROL`):** The exact same stock bought at that morning's `09:15 IST` opening price (SatMaps' legacy EOD execution rule).

This directly isolates whether waiting for intraday structure, volume pace, and extension checks improves results over blind next-open buying.

### Realistic Indian small-account friction model

- **Round-trip transaction cost:** `0.50%` (`0.25%` per side) applied to all paper equity delivery trades—conservatively covering India's 0.10% per-side delivery STT, exchange/SEBI fees, stamp duty, GST, fixed DP sell charges on Rs 10,000 tickets, and opening slippage.
- **Tax reporting column (informational):** Track gross P&L alongside estimated post-STCG P&L (applying India's 20% Section 111A rate to realized gains held 12 months or less) so net small-account compounding stays visible.

### Pre-registered read rule (commit MD5 before Day 1)

| Parameter | Registered Value |
| :--- | :--- |
| **Read trigger** | First `100` closed non-overlapping `ACTIONABLE_ENTRY` trades spanning at least `60` distinct calendar days |
| **Primary metric** | Paired net R difference (`GATED_LIVE` minus `BLIND_OPEN_CONTROL`) over 20-session and 60-session holds using a wide `2.5x ADR20` stop |
| **Secondary metric** | Day-1 close-strength rate (% of `ACTIONABLE_ENTRY` triggers closing in the top 30% of the day's range) vs. `SUPPRESSED_VETO` and `EXTENDED_SKIP` cohorts |
| **Uncertainty method** | **20-trading-day block bootstrap** (90% CI) to respect overlapping 20- and 60-session outcomes and avoid Caution #9's autocorrelation bias |
| **Pass bar** | Paired net R 90% CI strictly above `0.00R` AND own net R of `GATED_LIVE` strictly above `0.00R` |
| **Adaptive ML unlock bar** | Weights remain fixed (`1/1/1/1`) until at least `200` non-overlapping trades are logged AND the fixed gate passes the primary read bar |

---

## 9. Output Payload for SatMaps UI (`intraday_gate_live.json`)

The live runner overwrites `web/public/data/intraday_gate_live.json` atomically (write `.tmp`, then `os.replace`) after each 5-minute bar so the SatMaps dashboard can poll it without read races:

```json
{
  "as_of_ist": "2026-11-24T10:05:05+05:30",
  "live_vwap_breadth": 0.62,
  "breadth_5d_surge_flag": false,
  "market_veto": false,
  "rows": [
    {
      "symbol": "TITAGARH",
      "lane": "LEADER_SEASONED",
      "price": 1278.40,
      "vwap": 1266.10,
      "orh_15": 1272.00,
      "rel_vol": 2.34,
      "rs_vs_bench_pct": 2.41,
      "move_adr": 0.63,
      "signals": {
        "structure": 1,
        "relvol": 1,
        "rs_intraday": 1,
        "not_extended": 1
      },
      "gate_score": 4,
      "state": "ACTIONABLE_ENTRY",
      "triggered_at_ist": "2026-11-24T10:05:00+05:30",
      "day1_abort_warning": false
    }
  ]
}
```

---

## 10. Phased Implementation Plan

1. **Phase 1 — Offline Replay & Contract Verification (Days 1–4):** Implement `shortlist_export.py`, `gate_engine.py`, and a `CsvReplayAdapter`. Run on 30–60 days of historical 5-minute NSE bars (if available from your broker API) to verify zero look-ahead bias, atomic JSON writes, and exact circuit/VWAP math.
2. **Phase 2 — Live Broker Hookup & Shadow Paper Run (Days 5–10):** Implement your broker's `IntradayFeedAdapter` (Kite, Dhan, Fyers, or Upstox), freeze the config and pre-registration MD5 hash, and run `paper_ledger_intraday.py` live every session alongside SatMaps without placing automated orders.
3. **Phase 3 — First Registered Read (After 100 Closed Trades / 60+ Days):** Evaluate `GATED_LIVE` vs. `BLIND_OPEN_CONTROL` with 20-day block bootstrapping. Keep the gate if it beats blind-open entries net of costs; retire or redesign if it does not.
