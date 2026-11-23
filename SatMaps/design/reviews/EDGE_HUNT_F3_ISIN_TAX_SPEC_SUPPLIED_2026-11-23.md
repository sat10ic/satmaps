# Edge Hunt F3 — ISIN Continuity, Delisting Haircut, and Indian Post-Tax Audit (Pre-Registration & Spec)

**Document Type:** Pre-Registration & Drop-In Engineering Spec  
**Date:** 23 November 2026  
**Target Scripts:** `tools/research/edge_hunt_f3_isin_tax.py` (extending `tools/research/edge_hunt_f.py`)  
**Target Output:** `design/data/edge_hunt_f3_isin_tax.json` and `design/EDGE_HUNT_F3_2026-11-23.md`

---

## 1. Objective

Edge Hunt F (#25) and its Execution Audit (#30) left the only surviving SatMaps rule (`MOMENTUM_15`, top-15 12–1 month strength, buffer 30, monthly rebalance, no stop-loss) with two unresolved gaps:

1. **An 800 bps symbol-continuity spread (`+20.9%` to `+28.9%`/yr):** Caused by 13 of 708 sales where a held symbol stopped pricing—at least 10 of which were corporate renames or mergers (e.g., `MERCK` to `PGHL`, `GET&D` to `GVT&D`, `MAGMA` to `POONAWALLA`, `TWL` to `TITAGARH`).
2. **Unmodeled Indian tax and small-ticket friction:** With ~92 trades/year and a 52-session median holding period, nearly all realized gains incur India's short-term capital gains tax, and a Rs 1,50,000 account (~Rs 10,000 per stock) absorbs disproportionately higher statutory and depository charges than institutional backtests assume.

Edge Hunt F3 resolves both gaps in a single, parity-preserving rerun across the strategy, the equal-weight liquid benchmark, and 100 random portfolios.

---

## 2. Part A — Symbol Continuity & True Delisting Resolver

### Canonical security key (ISIN-first)

All holdings, rankings, benchmark constituents, and random portfolios must be keyed by **`entity_id`** rather than raw trading symbol.

1. **Primary key (`ISIN`):** Where the NSE bhavcopy file includes `ISIN` (standard in modern NSE equity bhavcopies), map `symbol -> isin` directly. Any pure name change (`MAGMA -> POONAWALLA`, `TWL -> TITAGARH`, `MERCK -> PGHL`, `GET&D -> GVT&D`) preserves the same `ISIN`, giving automatic zero-gap price continuity.
2. **Legacy fallback table (`data/nse_symbol_changes.csv`):** For older 2010–2015 bhavcopy rows missing an `ISIN` column, apply NSE's official historical symbol-change archive (`old_symbol`, `new_symbol`, `effective_date`, `isin`). Chain multi-hop renames via Union-Find so all historical symbols resolve to one canonical `entity_id`.
3. **Zero look-ahead rule:** A symbol rename is resolved strictly on or after `effective_date`. Never backfill a future symbol name onto prior dates when checking liquidity or membership.

### True delisting / suspension sensitivity (applied identically to rule, benchmark, and randoms)

If an `entity_id` genuinely stops trading (no subsequent `ISIN` match and no entry in `nse_symbol_changes.csv` within 10 sessions), run **three explicit sensitivity arms** instead of assuming last-close liquidation:

| Arm | Treatment of genuinely delisted / suspended holding | Purpose |
| :--- | :--- | :--- |
| `DELIST_LAST_CLOSE` | Booked at last traded close (parity with original F) | Upper bound |
| `DELIST_HAIR_50` | Booked at `50%` of last traded close | Realistic distressed-exit stress test |
| `DELIST_ZERO` | Written down to `Rs 0` (`100%` loss) | Harsh lower bound |

Log every vanished `entity_id` into the output JSON (`vanished_audit_log`) with `old_symbol`, `resolved_symbol`, `resolution_type` (`ISIN_MATCH`, `SYMBOL_CHANGE_TABLE`, or `TRUE_DELIST`), `last_trade_date`, and `pnl_impact_inr`.

---

## 3. Part B — Indian Financial-Year Tax & Small-Account Friction Engine

### Tax regime modeled (FY 2026–27 current law applied uniformly across 2011–2026)

Apply current Indian equity capital-gains rules uniformly across the full 15-year test so the output reflects what a Rs 1,50,000 investor faces *going forward* (also output a secondary `pre_tax` column for direct comparison with Edge Hunt F):

- **Holding-period split (FIFO lot tracking):** Every buy creates a tax lot `(entity_id, buy_date, qty, buy_price_per_share, buy_deductible_fees)`. Sales match oldest lots first (FIFO).
  - **Short-Term (STCG/STCL):** `holding_days <= 365` calendar days.
  - **Long-Term (LTCG/LTCL):** `holding_days > 365` calendar days.
- **Tax rates (including 4% Health & Education Cess):**
  - **STCG (Section 111A):** `20%` tax + `4%` cess = **`20.80%` effective rate** ([NISM 2026–27 Capital Gains Guide](https://www.nism.ac.in/how-capital-gains-tax-works-in-india-a-2026-27-investors-guide/); [Tax Garden AY 2026–27](https://taxgarden.in/blog/capital-gains-tax-rates-asset-class-ready-reckoner-india-ay-2026-27)).
  - **LTCG (Section 112A):** First `Rs 1,25,000` of net LTCG per financial year exempt; excess taxed at `12.5%` + `4%` cess = **`13.00%` effective rate** ([NISM 2026–27 Capital Gains Guide](https://www.nism.ac.in/how-capital-gains-tax-works-in-india-a-2026-27-investors-guide/)).
- **Intra-year set-off and 8-year carry-forward:** Per [Indian capital loss set-off rules](https://www.bajajfinserv.in/about-section-74-of-income-tax-act) and [NISM](https://www.nism.ac.in/how-capital-gains-tax-works-in-india-a-2026-27-investors-guide/):
  - Net **STCL** offsets both **STCG** and **LTCG**.
  - Net **LTCL** offsets **LTCG** only.
  - Unabsorbed net STCL and LTCL carry forward in FIFO annual buckets for up to **8 financial years** (expiring after year 8).
- **STT non-deductibility:** Per Indian tax rules, Securities Transaction Tax (STT) is **not** added to cost of acquisition or deducted from sale proceeds when computing taxable capital gains ([Jiraaf STT Guide](https://www.jiraaf.com/blogs/taxation/stt-securities-transaction-tax-india)).
- **Cash-out timing:** On the last trading day of each Indian Financial Year (**March 31**), compute net tax payable for that FY and deduct it from portfolio cash (if cash is insufficient, fund it proportionally from the next month-end rebalance).

### Realistic Rs 1,50,000 small-account transaction cost model

Replace the flat `0.20%/side` assumption with an itemized delivery cost model (plus a `0.50%/side` flat stress test):

| Cost component | Buy side | Sell side | Basis |
| :--- | :--- | :--- | :--- |
| **Equity delivery STT** | `0.10%` | `0.10%` | Verified statutory rate ([Bajaj Finserv AMC](https://www.bajajamc.com/knowledge-centre/securities-transaction-tax)) |
| **Exchange + SEBI + stamp + GST** | `~0.02%` | `~0.005%` | Standard NSE cash delivery statutory levies |
| **Depository (DP) sell charge** | `Rs 0` | `Rs 16.00` / ISIN | Fixed per-sell debit (~`0.16%` on a Rs 10,000 ticket) |
| **Opening-bell slippage** | `0.15%` | `0.15%` | Conservative half-spread on Rs 5–20 Cr/day stocks |

*(Note: Zero-brokerage delivery assumed; if using a broker charging delivery brokerage, add it as a parameter in `CostConfig`.)*

---

## 4. Reference Python Tax Ledger Implementation

Drop this module into `tools/research/indian_tax_ledger.py` and invoke `settle_fy()` on every March 31 boundary inside `edge_hunt_f3_isin_tax.py`:

```python
from collections import deque
from dataclasses import dataclass
from datetime import date
from typing import Deque, Dict, List, Tuple

STCG_EFF_RATE = 0.20 * 1.04   # 20.80% (20% Sec 111A + 4% cess)
LTCG_EFF_RATE = 0.125 * 1.04  # 13.00% (12.5% Sec 112A + 4% cess)
LTCG_EXEMPTION_INR = 125_000.0
CARRY_FORWARD_YEARS = 8

@dataclass
class TaxLot:
    buy_date: date
    qty: int
    unit_cost: float  # price + non-STT deductible buy charges per share

class IndianEquityTaxLedger:
    def __init__(self) -> None:
        self.lots: Dict[str, Deque[TaxLot]] = {}
        self.fy_stcg: float = 0.0
        self.fy_ltcg: float = 0.0
        # Carry-forward queues of (origin_fy_end_year, remaining_loss_inr)
        self.cf_stcl: Deque[Tuple[int, float]] = deque()
        self.cf_ltcl: Deque[Tuple[int, float]] = deque()
        self.total_tax_paid: float = 0.0

    def record_buy(self, entity_id: str, buy_date: date, qty: int, unit_cost: float) -> None:
        if qty <= 0:
            return
        self.lots.setdefault(entity_id, deque()).append(TaxLot(buy_date, qty, unit_cost))

    def record_sell(self, entity_id: str, sell_date: date, qty: int, unit_proceeds: float) -> None:
        """unit_proceeds = sell_price - non-STT deductible sell charges per share."""
        remaining = qty
        q = self.lots.get(entity_id, deque())
        while remaining > 0 and q:
            lot = q[0]
            take = min(remaining, lot.qty)
            gain = take * (unit_proceeds - lot.unit_cost)
            if (sell_date - lot.buy_date).days > 365:
                self.fy_ltcg += gain
            else:
                self.fy_stcg += gain
            lot.qty -= take
            remaining -= take
            if lot.qty == 0:
                q.popleft()

    def _expire_losses(self, current_fy_end_year: int) -> None:
        while self.cf_stcl and (current_fy_end_year - self.cf_stcl[0][0]) > CARRY_FORWARD_YEARS:
            self.cf_stcl.popleft()
        while self.cf_ltcl and (current_fy_end_year - self.cf_ltcl[0][0]) > CARRY_FORWARD_YEARS:
            self.cf_ltcl.popleft()

    def _apply_queue(self, queue: Deque[Tuple[int, float]], gain: float) -> float:
        while gain > 0 and queue:
            yr, loss = queue[0]
            used = min(gain, loss)
            gain -= used
            loss -= used
            if loss <= 1e-6:
                queue.popleft()
            else:
                queue[0] = (yr, loss)
        return gain

    def settle_fy(self, fy_end_year: int) -> Dict[str, float]:
        """Call once at each March 31 FY close. Returns tax payable to deduct from cash."""
        self._expire_losses(fy_end_year)
        st, lt = self.fy_stcg, self.fy_ltcg

        # 1. Intra-year set-off: STCL can offset LTCG; LTCL cannot offset STCG
        if st < 0 and lt > 0:
            offset = min(-st, lt)
            st += offset
            lt -= offset

        # 2. Apply brought-forward losses (LTCL vs LTCG only; STCL vs STCG then LTCG)
        if lt > 0:
            lt = self._apply_queue(self.cf_ltcl, lt)
        if st > 0:
            st = self._apply_queue(self.cf_stcl, st)
        if lt > 0:
            lt = self._apply_queue(self.cf_stcl, lt)

        # 3. Record new unabsorbed losses for carry-forward
        if st < 0:
            self.cf_stcl.append((fy_end_year, -st))
            st = 0.0
        if lt < 0:
            self.cf_ltcl.append((fy_end_year, -lt))
            lt = 0.0

        # 4. Compute tax payable
        tax_st = st * STCG_EFF_RATE
        tax_lt = max(0.0, lt - LTCG_EXEMPTION_INR) * LTCG_EFF_RATE
        tax_total = tax_st + tax_lt
        self.total_tax_paid += tax_total

        # Reset FY accumulators
        self.fy_stcg = 0.0
        self.fy_ltcg = 0.0
        return {"fy_end": fy_end_year, "tax_st": tax_st, "tax_lt": tax_lt, "tax_total": tax_total}
```

---

## 5. Pre-Registered Read Rules (Commit MD5 Before Running)

Run `edge_hunt_f3_isin_tax.py` once on the full 2011-02-01 to 2026-11-17 store with Rs 1,50,000 starting capital, locked-day rule active, and identical `entity_id` resolution across all portfolios.

### Primary comparison matrix to emit

1. `MOMENTUM_15` (`100%` invested) — Pre-tax vs. Post-tax, across all 3 delisting arms (`DELIST_LAST_CLOSE`, `DELIST_HAIR_50`, `DELIST_ZERO`).
2. `MOMENTUM_15_CASH70` (`70%` MOMENTUM_15 / `30%` liquid cash at `0%` and `6%` debt-fund reference) — Pre-tax vs. Post-tax.
3. `BENCHMARK_EW_LIQUID` (Equal-weight liquid stocks, monthly rebalance) — Pre-tax vs. Post-tax.
4. `RANDOM_15` (100 random portfolios, matched turnover) — Pre-tax vs. Post-tax.

### Pre-registered go/no-go decision bars for real Rs 1,50,000 deployment

| Criterion | Threshold | Why it matters |
| :--- | :--- | :--- |
| **Rename resolution completeness** | `>= 10` of the 13 vanished holdings cleanly stitched via `ISIN` or `nse_symbol_changes.csv` | Closes the 800 bps execution-audit gap |
| **Post-tax CAGR (`DELIST_HAIR_50`)** | `>= +16.0%` net CAGR AND `>= +5.0%`/yr ahead of post-tax `BENCHMARK_EW_LIQUID` | Justifies active monthly execution and drawdown pain over a passive index fund |
| **Post-tax superiority vs. randoms** | Beats `>= 98` of `100` post-tax random portfolios | Confirms alpha survives Indian STCG tax and Rs 10k ticket friction |
| **Liquidity realism check** | Report Rs 20 Cr+ and Rs 50 Cr+ post-tax CAGRs alongside Rs 5 Cr+ | Shows whether the edge still clears taxes once micro-cap slippage is removed |
| **Independent verification** | Recompute `IndianEquityTaxLedger` on 2 hand-checked FYs (one winning FY like 2017/2021, one losing FY like 2018–2019 carrying STCL into 2020) | Prevents double-charging or carry-forward bugs (Caution #6) |
