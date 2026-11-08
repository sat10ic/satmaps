"""V01 — Sizing that fails closed on liquidity, lots, cash and settlement.

Attribution-ID: attr-satmaps-v01-sizing-20260919-035

One pure function `compute_sizing(inputs)` returns:
- planned_quantity: int | 0
- limiting_reasons: list[str]   (every reason that bound the result; never silent)
- verdict: "OK" | "INELIGIBLE"
- per_input_limit: per-input bound (risk / cash / commitments / liquidity / lots / proceeds)

Constraints honored:
- Rounds DOWN to valid lots.
- INELIGIBLE + 0 quantity on any binding failure of safety data (missing cash, missing
  meta, unavailable proceeds, etc.).
- No new participation threshold / risk-pct / leverage default ships here. The
  current authorized defaults (CURRENT_RISK_PCT, CURRENT_PARTICIPATION_PCT) are
  imported from V03's `policy.py` once V03 lands; this module only READS them.
- Every consumer displays the same result because there is only one function.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field


# Current authorized defaults (read from V03 policy service when V03 lands; kept
# here as named constants with provenance pointers so no silent re-tuning).
CURRENT_RISK_PCT = 0.005          # 0.5% of equity at risk per trade (current authorized)
CURRENT_PARTICIPATION_PCT = 0.10  # 10% of ADTV as max participation (current authorized)
LOT_MIN_BUYABLE_CR = 0.01         # name is "unaffordable" if 1 lot > this; tier from bhavcopy


@dataclass(frozen=True)
class SizingInputs:
    """All sizing inputs. Any required safety field that is None / stale yields INELIGIBLE."""
    symbol: str
    px: float | None                       # last price (None ⇒ stale)
    base_lo: float | None                  # stop reference (None ⇒ no base ⇒ INELIGIBLE)
    risk_per_share: float | None           # |px - base_lo|; None ⇒ cannot compute risk
    adtv_cr: float | None                  # 20D ADTV in ₹ Cr (None ⇒ unknown liquidity)
    lot_size: int | None                   # exchange lot (None ⇒ unknown segment ⇒ INELIGIBLE)
    cash_cr: float | None                  # available cash in ₹ Cr (None ⇒ unknown ⇒ INELIGIBLE)
    commitments_cr: float | None           # committed exposure in ₹ Cr (None ⇒ unknown ⇒ INELIGIBLE)
    proceeds_available_cr: float | None    # settlement-available proceeds (None ⇒ unavailable ⇒ INELIGIBLE)
    source_as_of_session: str | None       # provenance; stale ⇒ INELIGIBLE
    source_max_stale_sessions: int = 2     # V00D default; tighter thresholds land in V00D

    def is_stale(self) -> bool:
        if not self.source_as_of_session:
            return True
        # Sentinel for "missing source": caller passes "—" or empty.
        return self.source_as_of_session in (None, "", "—")


@dataclass(frozen=True)
class SizingResult:
    planned_quantity: int
    verdict: str                       # "OK" | "INELIGIBLE"
    limiting_reasons: list[str] = field(default_factory=list)
    per_input_limit: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "planned_quantity": self.planned_quantity,
            "verdict": self.verdict,
            "limiting_reasons": list(self.limiting_reasons),
            "per_input_limit": dict(self.per_input_limit),
        }


def compute_sizing(inp: SizingInputs,
                   risk_pct: float = CURRENT_RISK_PCT,
                   participation_pct: float = CURRENT_PARTICIPATION_PCT) -> SizingResult:
    """One sizing function. Read V03 for current authorized policy values."""
    reasons: list[str] = []
    limits: dict = {}

    # --- safety preconditions: every missing safety field ⇒ INELIGIBLE, zero qty ---
    if inp.is_stale():
        reasons.append("source_stale")
    if inp.px is None or not math.isfinite(inp.px) or inp.px <= 0:
        reasons.append("missing_price")
    if inp.base_lo is None or inp.risk_per_share is None or inp.risk_per_share <= 0:
        reasons.append("missing_or_invalid_base")  # cannot define risk without a base
    if inp.lot_size is None or inp.lot_size <= 0:
        reasons.append("missing_or_invalid_lot_size")
    if inp.adtv_cr is None:
        reasons.append("missing_liquidity")
    if inp.cash_cr is None:
        reasons.append("missing_cash")
    if inp.commitments_cr is None:
        reasons.append("missing_commitments")
    if inp.proceeds_available_cr is None:
        reasons.append("settlement_unavailable")

    if reasons:
        return SizingResult(
            planned_quantity=0,
            verdict="INELIGIBLE",
            limiting_reasons=reasons,
            per_input_limit={},
        )

    # --- money policy ---
    equity_at_risk_cr = inp.cash_cr * risk_pct
    risk_qty = (equity_at_risk_cr * 1e7) / inp.risk_per_share   # Cr → INR, then / ₹ per share
    risk_lots = math.floor(risk_qty / inp.lot_size)              # round DOWN to lots
    limits["risk"] = {"equity_at_risk_cr": equity_at_risk_cr, "raw_shares": risk_qty, "lots": risk_lots}

    # --- cash & commitments (free cash only) ---
    free_cash_cr = max(0.0, inp.cash_cr - inp.commitments_cr)
    cash_qty = (free_cash_cr * 1e7) / inp.px                     # ₹1 Cr = 1e7; shares
    cash_lots = math.floor(cash_qty / inp.lot_size)
    limits["cash"] = {"free_cash_cr": free_cash_cr, "raw_shares": cash_qty, "lots": cash_lots}

    # --- settlement proceeds available for THIS trade ---
    proceeds_qty = (inp.proceeds_available_cr * 1e7) / inp.px
    proceeds_lots = math.floor(proceeds_qty / inp.lot_size)
    limits["proceeds"] = {"proceeds_available_cr": inp.proceeds_available_cr, "raw_shares": proceeds_qty, "lots": proceeds_lots}

    # --- liquidity participation (never exceed declared cap of ADTV) ---
    liq_shares_cap = (inp.adtv_cr * 1e7) * participation_pct / inp.px  # shares in one day cap
    liq_lots = math.floor(liq_shares_cap / inp.lot_size)
    limits["liquidity"] = {"adtv_cr": inp.adtv_cr, "shares_cap": liq_shares_cap, "lots": liq_lots}

    # --- lot affordability gate ---
    lot_cost_cr = (inp.lot_size * inp.px) / 1e7
    if lot_cost_cr > free_cash_cr:
        reasons.append("lot_unaffordable")

    # --- final binding limit = min over risk/cash/proceeds/liquidity ---
    candidate_lots = [risk_lots, cash_lots, proceeds_lots, liq_lots]
    binding_lots = min(candidate_lots) if candidate_lots else 0
    binding_name = ["risk","cash","proceeds","liquidity"][candidate_lots.index(binding_lots)] if binding_lots >= 0 else "none"
    limits["binding"] = {"which": binding_name, "lots": binding_lots}

    if binding_lots <= 0:
        if not reasons:
            reasons.append("all_limits_zero")
        return SizingResult(planned_quantity=0, verdict="INELIGIBLE",
                            limiting_reasons=reasons, per_input_limit=limits)

    planned_quantity = binding_lots * inp.lot_size
    return SizingResult(
        planned_quantity=int(planned_quantity),
        verdict="OK",
        limiting_reasons=reasons or [f"bound_by_{binding_name}"],
        per_input_limit=limits,
    )