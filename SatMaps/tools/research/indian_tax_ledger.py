#!/usr/bin/env python3
"""Indian equity capital-gains ledger for paper studies (edge hunt F3, 23 Nov 2026).

Adopted from the reference code in design/reviews/EDGE_HUNT_F3_ISIN_TAX_SPEC_SUPPLIED_2026-11-23.md (section 4), as the
registration design/EDGE_HUNT_F3_PREREG_2026-11-23.md says. Current law (FY2026-27) is applied to every year:
  - FIFO lots; held more than 365 calendar days = long-term, else short-term
  - short-term gains 20% + 4% cess = 20.80%; long-term gains above Rs 1,25,000 a financial year 12.5% + 4% cess = 13.00%
  - within a year: a net short-term loss offsets long-term gains; a net long-term loss offsets long-term gains only
  - unabsorbed losses carry forward for 8 financial years (FIFO by year of origin): brought-forward long-term loss against
    long-term gains only; brought-forward short-term loss against short-term gains first, then long-term gains
  - STT is not part of cost or proceeds (the caller passes unit cost / proceeds without it)
Not modelled: surcharge, the basic exemption limit, grandfathering, other income.

Changes from the reference code (each a clear bug, nothing else changed):
  1. record_sell silently ignored any quantity sold beyond the lots held, so a gain or loss could vanish from the ledger.
     It now raises ValueError.
  2. Lots were removed only when lot.qty == 0 exactly; with fractional quantities (the benchmark holds fractions of a share)
     a float residue left a phantom lot. Quantities are now floats and a lot is removed when what is left is below 1e-9.
  3. settle_fy could be called twice for the same year or out of order, double-counting or mis-ageing losses. It now
     requires strictly increasing financial years.
"""
from collections import deque
from dataclasses import dataclass
from datetime import date
from typing import Deque, Dict, List, Tuple

STCG_EFF_RATE = 0.20 * 1.04   # 20.80% (20% Sec 111A + 4% cess)
LTCG_EFF_RATE = 0.125 * 1.04  # 13.00% (12.5% Sec 112A + 4% cess)
LTCG_EXEMPTION_INR = 125_000.0
CARRY_FORWARD_YEARS = 8
QTY_EPS = 1e-9


@dataclass
class TaxLot:
    buy_date: date
    qty: float
    unit_cost: float  # price + non-STT deductible buy charges per unit


def fy_end_year(d: date) -> int:
    """the calendar year in which the financial year containing d ends (FY2017-18 -> 2018)"""
    return d.year + 1 if d.month >= 4 else d.year


class IndianEquityTaxLedger:
    def __init__(self) -> None:
        self.lots: Dict[str, Deque[TaxLot]] = {}
        self.fy_stcg: float = 0.0
        self.fy_ltcg: float = 0.0
        # Carry-forward queues of (origin_fy_end_year, remaining_loss_inr)
        self.cf_stcl: Deque[Tuple[int, float]] = deque()
        self.cf_ltcl: Deque[Tuple[int, float]] = deque()
        self.total_tax_paid: float = 0.0
        self.last_settled: int = -10 ** 9
        self.gross_st_profit = 0.0; self.gross_lt_profit = 0.0; self.n_st = 0; self.n_lt = 0   # bookkeeping for reports only
        self.history: List[Dict[str, float]] = []

    def record_buy(self, entity_id: str, buy_date: date, qty: float, unit_cost: float) -> None:
        if qty <= 0:
            return
        self.lots.setdefault(entity_id, deque()).append(TaxLot(buy_date, float(qty), float(unit_cost)))

    def held(self, entity_id: str) -> float:
        return sum(l.qty for l in self.lots.get(entity_id, ()))

    def record_sell(self, entity_id: str, sell_date: date, qty: float, unit_proceeds: float) -> None:
        """unit_proceeds = sell_price - non-STT deductible sell charges per unit."""
        remaining = float(qty)
        q = self.lots.get(entity_id, deque())
        while remaining > QTY_EPS and q:
            lot = q[0]
            take = min(remaining, lot.qty)
            gain = take * (unit_proceeds - lot.unit_cost)
            if (sell_date - lot.buy_date).days > 365:
                self.fy_ltcg += gain; self.n_lt += 1; self.gross_lt_profit += max(0.0, gain)
            else:
                self.fy_stcg += gain; self.n_st += 1; self.gross_st_profit += max(0.0, gain)
            lot.qty -= take
            remaining -= take
            if lot.qty <= QTY_EPS * max(1.0, take):
                q.popleft()
        if remaining > QTY_EPS * max(1.0, float(qty)):
            raise ValueError(f"sold {qty} of {entity_id} on {sell_date} but only {qty - remaining} was held")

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
        if fy_end_year <= self.last_settled:
            raise ValueError(f"financial year ending {fy_end_year} settled out of order (last {self.last_settled})")
        self.last_settled = fy_end_year
        self._expire_losses(fy_end_year)
        st, lt = self.fy_stcg, self.fy_ltcg
        raw_st, raw_lt = st, lt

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
        out = {"fy_end": fy_end_year, "stcg_net": raw_st, "ltcg_net": raw_lt, "taxable_st": st, "taxable_lt": lt, "tax_st": tax_st, "tax_lt": tax_lt, "tax_total": tax_total,
               "cf_stcl_after": sum(x for _, x in self.cf_stcl), "cf_ltcl_after": sum(x for _, x in self.cf_ltcl)}
        self.history.append(out)
        return out
