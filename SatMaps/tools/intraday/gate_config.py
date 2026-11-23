"""Frozen constants for the intraday execution gate (Phase 1, offline).

Spec: design/reviews/INTRADAY_EXECUTION_GATE_SPEC_SUPPLIED_2026-11-23.md (owner-supplied, unchanged).
As built: design/INTRADAY_GATE_SPEC_ADAPTED_2026-11-23.md (item ledger).

Every threshold below is CHOSEN, NOT TESTED. The values are the supplied spec's, unchanged. None of them
was fitted to data and none may be tuned after a result is seen. Stdlib only. All clock times are IST.
"""
from __future__ import annotations

CHOSEN_NOT_TESTED = "chosen, not tested"

# ---- session clock (bar END times; the collector stores bar START times) ----
BAR_MINUTES = 5
OR_MINUTES = 15                  # ORH_15 / ORL_15 = bars starting 09:15, 09:20, 09:25 (ending 09:30)
FIRST_EVAL_END = "09:35"         # first closed bar the gate evaluates
LAST_ENTRY_END = "14:45"         # last closed bar that may fire ACTIONABLE_ENTRY
SESSION_END = "15:30"            # abort monitor runs to the session end (15:15 for F&O names from 2026-08-03: bars.continuous)
POLL_DELAY_SECONDS = 5           # a bar ending HH:MM is read at HH:MM:05 or later, never before

# ---- the four signals ([chosen, not tested]) ----
BAR_POS_MIN = 0.60               # sig_structure: (close - low) / max(high - low, 1e-6)
BAR_RANGE_EPS = 1e-6
REL_VOL_MIN = 1.80               # sig_relvol: cum_volume / slot median cumulative volume
CUM_TURNOVER_MIN_CR = 1.0        # sig_relvol: cum_volume * vwap / 1e7
RS_DIFF_MIN = 0.010              # sig_rs_intraday: stock return minus benchmark return, from prev_close
OFF_HIGH_ADR_MAX = 0.35          # sig_rs_intraday: (day_high - close) / (prev_close * adr20)
MOVE_ADR_MAX = 1.25              # sig_not_extended: (close - prev_close) / (prev_close * adr20)
GAP_ADR_MAX = 0.80               # sig_not_extended: (day_open - prev_close) / (prev_close * adr20)
CIRCUIT_UPPER_FRAC = 0.995       # close < upper_circuit * 0.995 (skipped and flagged when no band is known)
CIRCUIT_LOWER_FRAC = 1.005       # MOMENTUM_15 sells: close > lower_circuit * 1.005

# ---- breadth veto ([chosen, not tested]) ----
VETO_BREADTH_MIN = 0.35
VETO_BREADTH_SURGE_MIN = 0.50
BREADTH_TOP_N = 100              # breadth set = the 100 most-traded liquid stocks by 20-session median turnover (evening file)
BREADTH_MIN_COVERAGE = 0.50      # added in the adaptation: under half the set reporting -> breadth unknown -> veto
BREADTH_5D_SURGE_PTS = 3.0       # tools/research/situation_map.py: "breadth rising over 5 sessions" = 50-day breadth up more than 3 points

# ---- Day-1 abort ([chosen, not tested]) ----
ABORT_VWAP_FRAC = 0.992
ABORT_VOL_MULT = 1.5

# ---- MOMENTUM_15 rebalance checklist ([chosen, not tested]) ----
REBAL_WINDOW_START_END = "09:35"  # first closed bar after the 09:15-09:30 skip
REBAL_WINDOW_LAST_END = "10:30"
VWAP_LIMIT_BAND = 0.0025          # limit within +/-0.25% of session VWAP

# ---- shortlist admission ----
SEASONED_DAYS_MIN_EXCLUSIVE = 20  # spec: reject seasoned_days <= 20 (SatMaps calls 20+ seasoned; this is one stricter)
LEADER_RS63_MIN = 95.0            # "strongest 5 in 100 over 63 sessions" (situation map; LEADER_ACCOUNT rule)
PROMOTER_LOOKBACK_SESSIONS = 60   # catalyst tag PROMOTER_BUY_60D
MAX_CANDIDATES = 30               # spec: 15-30 candidates; order: promoter, then leaders by rs63 (chosen)
LANES = ("LEADER_SEASONED", "CATALYST_PROMOTER", "MOMENTUM_15_REBALANCE")
GATE_LANES = ("LEADER_SEASONED", "CATALYST_PROMOTER")   # MOMENTUM_15 bypasses the gate (spec section 7)
SLOT_LOOKBACK_SESSIONS = 20

# ---- paper ledger ----
TICKET_RS = 10000.0               # spec section 7 ticket; also a fifteenth of Rs 1,50,000
STOP_ADR_MULT = 2.5               # spec read rule: wide 2.5 x ADR20 stop for the 20/60-session holds
HOLD_SESSIONS = (20, 60)
CLOSE_STRENGTH_TOP = 0.70         # "closing in the top 30% of the day's range"

# Primary cost model: itemised delivery costs the owner supplied for edge hunt F3
# (design/EDGE_HUNT_F3_PREREG_2026-11-23.md, item B2). Zero brokerage assumed there too.
COST_ITEMISED = {
    "stt_each_side": 0.0010,
    "levies_buy": 0.0002,
    "levies_sell": 0.00005,
    "dp_per_sale_rs": 16.0,
    "slippage_each_side": 0.0015,   # moves the fill price
}
# Reported beside it: the supplied spec's flat 0.50% round trip (0.25% a side, covers slippage).
COST_FLAT_EACH_SIDE = 0.0025
STCG_RATE = 0.208                 # 20% + 4% cess, as F3 item B1; informational column only

# ---- registered read (frozen on the owner's machine before live Day 1; Phase 2) ----
READ_MIN_TRADES = 100
READ_MIN_DISTINCT_DAYS = 60
BOOT_BLOCK_DAYS = 20
BOOT_DRAWS = 2000
BOOT_CI = 0.90
BOOT_SEED = 20261123
ML_UNLOCK_TRADES = 200
WEIGHTS = (1, 1, 1, 1)            # fixed until the ML unlock bar is met

THRESHOLD_LABELS = {name: CHOSEN_NOT_TESTED for name in (
    "BAR_POS_MIN", "REL_VOL_MIN", "CUM_TURNOVER_MIN_CR", "RS_DIFF_MIN", "OFF_HIGH_ADR_MAX", "MOVE_ADR_MAX",
    "GAP_ADR_MAX", "CIRCUIT_UPPER_FRAC", "CIRCUIT_LOWER_FRAC", "VETO_BREADTH_MIN", "VETO_BREADTH_SURGE_MIN",
    "BREADTH_MIN_COVERAGE", "ABORT_VWAP_FRAC", "ABORT_VOL_MULT", "VWAP_LIMIT_BAND", "MAX_CANDIDATES")}


def snapshot() -> dict:
    """Every upper-case constant, for freezing into a payload or a registration."""
    return {k: v for k, v in globals().items() if k.isupper() and not k.startswith("_")}
