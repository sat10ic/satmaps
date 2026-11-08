"""Single source of numeric constants for PA-DIALS (windows, seeds, costs, fills, bands, thresholds)."""
from __future__ import annotations

DISC_START, DISC_END = "2023-11-01", "2025-10-31"
ERA_SPLIT = "2024-11-01"            # era 1: DISC_START..2024-10-31, era 2: 2024-11-01..DISC_END
HOLD_START, HOLD_END = "2025-11-01", "2026-10-27"      # SEALED
LOAD_FROM = "2022-06-01"
UNLOCK_ENV = "PA_DIALS_UNLOCK"
UNLOCK_VALUE = "PROMPT4_FINAL_TEST"

SEED = 20261101                      # master seed
AB_SEED = 20261102
TICK = 0.05                          # Unverified for all NSE price bands (EQ tick is Rs 0.05 for most; some bands/ETFs differ)
ADJ_THRESH = 0.05
TURN_MIN_LAKH = 500.0                # Rs 5 Cr median 20-session turnover
MIN_CLOSE = 20.0
LARGE_CR, MID_CR = 50.0, 10.0
ATR_N = 14

# costs (v3): snipe_ledger.tier_costs already returns the TOTAL cost per side - COST_BUY 0.10% + COST_SELL 0.15% is the statutory base (the large tier
# pays exactly that) and the lower tiers add slippage on top (snipe_ledger.py:131-141). The base is charged on every fill; the tier increment over the
# base is charged on market-type fills only (market entry, hard stop, close stop, structure / trail exit). Nothing else is added.
STAT_BUY, STAT_SELL = 0.0010, 0.0015

R_MIN_ATR, R_MAX_ATR = 0.25, 3.0     # a trade whose entry-stop distance is outside this band (in setup-chart ATR) is void
PCT_STOP, PCT_TARGET = 0.045, 0.12
WICK_CAP_ATR = 1.5                   # stop_ref wick_cap: confirmation-bar low - buf x ATR, but never wider than this many ATR below entry
PARTIAL_FRAC = 1.0 / 3.0
NEXT_SWING_MIN_R = 0.5
MIN_TRADES = 30
SHARPE_MIN = 0.5
SHARPE_B_MIN = 0.3
TWIN_SETS = 2000
TWIN_P = 0.05
MIN_SIGNALS_A = 40
ANN = 252
BOOT = 2000
