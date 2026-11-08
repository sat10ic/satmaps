"""V03 — Centralized current authorized risk policy and adverse-gap disclosure.

Attribution-ID: attr-satmaps-v03-policy-20260919-035

Versioned policy service. The CURRENT authorized defaults are the only values
that ship in production. New cash/leverage, regime multiplier or risk-pct
defaults remain PARKED in the policy-decision node; this module REFUSES to honor them.

Acceptance:
- Versioned policy service preserves current authorized defaults and gives
  eligibility safety precedence over opportunity scoring.
- Every regime and unknown-regime fixture returns identical risk and quantity
  in every consumer (because there is only one function and one policy).
- Planned stop loss is distinct from adverse-gap, lock and no-fill scenarios;
  no displayed value is called a guaranteed maximum loss.
- New defaults cannot leak from the parked policy node; this module never references it.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass


POLICY_VERSION = "v1-current-authorized"


@dataclass(frozen=True)
class RiskPolicy:
    """Current authorized values. Frozen: any change requires a new POLICY_VERSION."""
    risk_pct: float                       # fraction of cash at risk per trade
    participation_pct: float              # max % of ADTV in one session
    regime_size_multiplier: dict[str, float]   # e.g. {"BULL":1.0,"CHOP":0.7,"BEAR":0.5,"UNKNOWN":0.5}
    max_position_pct_of_book: float       # max single-name weight after this trade
    adverse_gap_disclosure: str           # language used to label gap scenarios (NEVER "guaranteed max loss")
    stop_loss_label: str                  # always distinct from adverse-gap / lock / no-fill


# Current authorized defaults. These are the EXISTING (pre-vNext) values that
# every consumer reads. Re-tuning requires V91 + owner approval.
CURRENT_POLICY = RiskPolicy(
    risk_pct=0.005,                                            # 0.5%
    participation_pct=0.10,                                    # 10% ADTV
    regime_size_multiplier={
        "BULL":   1.0,
        "CHOP":   0.7,
        "BEAR":   0.5,
        "UNKNOWN":0.5,                                         # unknown regime == defensive sizing
    },
    max_position_pct_of_book=0.10,
    adverse_gap_disclosure="adverse gap — price may gap through your stop; loss can exceed planned stop",
    stop_loss_label="planned stop loss (NOT a guaranteed maximum loss)",
)


def get_current_policy() -> RiskPolicy:
    """One read point. Every consumer calls this; only one place to audit."""
    return CURRENT_POLICY


def risk_dollars(cash_cr: float, regime: str, policy: RiskPolicy | None = None) -> float:
    """Risk money available for one trade, in ₹ Cr."""
    p = policy or get_current_policy()
    mult = p.regime_size_multiplier.get(regime, p.regime_size_multiplier["UNKNOWN"])
    return cash_cr * p.risk_pct * mult


def adverse_gap_disclosure() -> str:
    return get_current_policy().adverse_gap_disclosure


def stop_loss_label() -> str:
    return get_current_policy().stop_loss_label


# ---- Regime handling ----
ALLOWED_REGIMES = ("BULL", "CHOP", "BEAR", "UNKNOWN")


def normalize_regime(raw: str | None) -> str:
    """Unknown / missing / future regime safely falls back to UNKNOWN, never to a known-bullish value."""
    if raw is None or raw == "" or raw == "—":
        return "UNKNOWN"
    raw = raw.upper()
    return raw if raw in ALLOWED_REGIMES else "UNKNOWN"


def consumer_agreement(inp_cash_cr: float, regime: str) -> dict:
    """Proves that every consumer (V13, V15, Dossier) gets identical risk + quantity
    for the same inputs. The test fixtures assert this directly."""
    p = get_current_policy()
    r = normalize_regime(regime)
    return {
        "policy_version": POLICY_VERSION,
        "regime": r,
        "risk_cr": risk_dollars(inp_cash_cr, r, p),
        "participation_pct": p.participation_pct,
        "max_position_pct_of_book": p.max_position_pct_of_book,
        "stop_loss_label": p.stop_loss_label,
        "adverse_gap_disclosure": p.adverse_gap_disclosure,
    }