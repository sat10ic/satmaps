"""
web/tools/asymmetric_movers_patch.py
Drop-in upgrade for `winners_polymorphic.py` and `winners_dayone.py`.

Resolves the 3 structural bugs uncovered in the 12 Nov 2026 High-Movers Study:
  1. Replaces symmetric volatility scoring (hit_rate - 0.5 * crash_rate) with
     Right-to-Left Tail Asymmetry scoring (hit_rate - 1.5 * crash_rate + log ratio)
     and hard-vetoes any trait bin with Crash Multiple > 1.30x.
  2. Implements the "Goldilocks First Ignition + Group Thrust / Catalyst" filter
     (stripping out >10% climax bars, >8x blow-off volume, >3.0 Deliv_Z, and 2+ prior spikes).
  3. Replaces the blind 10-session hold with a Horizon-Matched 5-Day Velocity Harvest
     (+14% / +2.5 ADR partial harvest, Day-1 Squat protection, and a Day-3 Time-Stop).
"""

from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd


@dataclass
class AsymmetricBinScore:
    trait_name: str
    bin_label: str
    raw_n: int
    fast_rate: float
    crash_rate: float
    fast_multiple: float
    crash_multiple: float
    tail_asymmetry_ratio: float
    asymmetric_score: float
    vetoed_high_crash: bool


# ============================================================================
# 1. ASYMMETRIC TRAIT SCORER (Replaces `hit_rate - 0.5 * crash_rate`)
# ============================================================================

def score_trait_bins_asymmetric(
    df_train: pd.DataFrame,
    trait_col: str,
    bins: List[float],
    fast_col: str = "is_fast_15pct_5d",
    crash_col: str = "is_crash_10pct_5d",
    crash_penalty_weight: float = 1.50,
    max_allowed_crash_mult: float = 1.30,
    min_bin_samples: int = 100,
) -> Dict[str, AsymmetricBinScore]:
    """
    Fits trait bin weights on the training split (first 60% of sessions).
    Penalizes crash rate by 1.5x (instead of 0.5x) and vetoes bins where
    crash_multiple > max_allowed_crash_mult (1.30x base crash rate).
    """
    base_fast = float(df_train[fast_col].mean())
    base_crash = float(df_train[crash_col].mean())
    if base_fast <= 0 or base_crash <= 0:
        return {}

    binned = pd.cut(df_train[trait_col], bins=bins, right=False)
    grouped = df_train.groupby(binned, observed=False)

    out: Dict[str, AsymmetricBinScore] = {}
    for interval, sub in grouped:
        n = int(len(sub))
        label = str(interval)
        if n < min_bin_samples:
            continue

        f_rate = float(sub[fast_col].mean())
        c_rate = float(sub[crash_col].mean())
        f_mult = f_rate / base_fast
        c_mult = c_rate / base_crash

        # Right-to-left tail ratio (>1.0 means FAST expands faster than Crash)
        tail_ratio = (f_mult + 0.05) / (c_mult + 0.05)
        log_asym = float(np.log(tail_ratio))

        # Hard-veto bins that expand crash risk > 1.30x unless tail_ratio >= 1.50
        is_vetoed = bool(c_mult > max_allowed_crash_mult and tail_ratio < 1.50)

        if is_vetoed:
            score = -5.0  # Heavy negative penalty so high-crash climax bins are excluded
        else:
            # Combine net asymmetric spread and log tail ratio
            net_spread = (f_rate - (crash_penalty_weight * c_rate)) * 100.0
            score = net_spread + (1.25 * log_asym)

        out[label] = AsymmetricBinScore(
            trait_name=trait_col,
            bin_label=label,
            raw_n=n,
            fast_rate=round(f_rate, 4),
            crash_rate=round(c_rate, 4),
            fast_multiple=round(f_mult, 3),
            crash_multiple=round(c_mult, 3),
            tail_asymmetry_ratio=round(tail_ratio, 3),
            asymmetric_score=round(float(score), 4),
            vetoed_high_crash=is_vetoed,
        )
    return out


# ============================================================================
# 2. ENGINE A: GOLDILOCKS FIRST IGNITION + GROUP THRUST / CATALYST FILTER
# ============================================================================

def filter_goldilocks_ignitions(df: pd.DataFrame) -> pd.DataFrame:
    """
    Replaces the naive Day-1 Ignition ranker in `winners_dayone.py` (which lost -0.91%
    by chasing 15-26% moves on 10x+ volume).

    Enforces the exact low-crash sweet spots proven in Section 11 of the Nov 12 study:
      1. Market state in ('rising', 'choppy') -> blocks 'falling' market ignitions.
      2. First Ignition only: `other_5pct_days_10d == 0` (5.8% crash vs 13.9% on repeat spikes).
      3. Goldilocks Day-1 move: `5.0% <= day_ret_pct <= 9.5%` (blocks 10-26% climax traps).
      4. Controlled volume expansion: `2.0 <= vol_vs_med50 <= 5.5` (blocks 10x+ blow-off churn).
      5. Constructive delivery: `1.0 <= deliv_z_20d <= 2.6` (blocks Z > 3.0 distribution tops).
      6. Close position (DCR): `0.80 <= dcr <= 0.96` and `0.15 <= open_share_of_move <= 0.70`.
      7. Not already overextended: `ret_5d_prior_pct <= 12.0` and `adr_pct` between 3.0% and 6.5%.
      8. Asymmetric driver required:
         - Group Ignition (`theme_peers_up_5pct >= 2`), OR
         - Verified Catalyst (`has_catalyst == True` from Reg 30 / Earnings archive), OR
         - Fresh Quiet Awakening (`stock_type == 'QUIET'` and `market_state == 'rising'`).
    """
    cond_market = df["market_state"].isin(["rising", "choppy"])
    cond_first_ign = df["other_5pct_days_10d"] == 0
    cond_move = df["day_ret_pct"].between(5.0, 9.5)
    cond_vol = df["vol_vs_med50"].between(2.0, 5.5)
    cond_deliv = df["deliv_z_20d"].between(1.0, 2.6)
    cond_dcr = df["dcr"].between(0.80, 0.96)
    cond_open_share = df["open_share_of_move"].between(0.15, 0.70)
    cond_not_extended = (df["ret_5d_prior_pct"] <= 12.0) & df["adr_pct"].between(3.0, 6.5)

    has_group_thrust = df["theme_peers_up_5pct"] >= 2
    has_catalyst = df["has_catalyst"].fillna(False).astype(bool) if "has_catalyst" in df.columns else False
    is_quiet_rising = (df["stock_type"] == "QUIET") & (df["market_state"] == "rising")
    cond_driver = has_group_thrust | has_catalyst | is_quiet_rising

    mask = (
        cond_market
        & cond_first_ign
        & cond_move
        & cond_vol
        & cond_deliv
        & cond_dcr
        & cond_open_share
        & cond_not_extended
        & cond_driver
    )
    filtered = df[mask].copy()

    # Rank survivors by Group Ignition + Open Share + Delivery Z (not raw range/extension!)
    filtered["goldilocks_rank_score"] = (
        2.0 * filtered["theme_peers_up_5pct"].clip(upper=5)
        + 3.0 * (filtered["has_catalyst"].astype(float) if "has_catalyst" in filtered.columns else 0.0)
        + 1.5 * filtered["open_share_of_move"]
        + 1.0 * filtered["deliv_z_20d"]
        - 0.5 * (filtered["adr_pct"] - 4.5).abs()
    )
    return filtered.sort_values(["date", "goldilocks_rank_score"], ascending=[True, False])


# ============================================================================
# 3. ENGINE B: STEALTH DELIVERY NEAR-HIGH FILTER (Section 10 Choppy Winner)
# ============================================================================

def filter_stealth_near_high(df: pd.DataFrame) -> pd.DataFrame:
    """
    Isolates the exact Section 10 cell that delivered +1.9% (+0.5 to +4.7) OOS extra move
    with a low 4.1% crash rate in choppy markets:
      - `stock_type == 'NEAR_HIGH'` (3m strength >= 70, within 3 normal days under 20d high)
      - `market_state in ('choppy', 'rising')`
      - `heavy_deliv_up_closes_10d >= 4` (multi-day institutional demat absorption)
      - `adr_pct` between 4.0% and 6.5%
      - Conditional Tightness bonus: inside `NEAR_HIGH + heavy_deliv >= 4`, calm 3d span
        reduces crash rate without starving hits.
    """
    mask = (
        (df["stock_type"] == "NEAR_HIGH")
        & df["market_state"].isin(["choppy", "rising"])
        & (df["heavy_deliv_up_closes_10d"] >= 4)
        & df["adr_pct"].between(4.0, 6.5)
        & df["dist_20d_high_norm"].between(0.0, 2.5)
        & (df["ret_5d_prior_pct"].between(0.0, 15.0))
    )
    sub = df[mask].copy()

    sub["stealth_near_high_score"] = (
        1.5 * sub["heavy_deliv_up_closes_10d"].clip(upper=8)
        + 2.0 * sub["theme_peers_up_5pct"].clip(upper=5)
        + 1.0 * sub["theme_5d_rel_pct"].clip(lower=-2.0, upper=5.0)
        - 1.0 * sub["dist_20d_high_norm"]
    )
    return sub.sort_values(["date", "stealth_near_high_score"], ascending=[True, False])


# ============================================================================
# 4. HORIZON-MATCHED 5-DAY VELOCITY HARVEST + 3-DAY TIME-STOP SIMULATOR
# ============================================================================

def simulate_asymmetric_mover_trade(
    ohlcv_df: pd.DataFrame,
    signal_idx: int,
    adr_pct: float,
    require_day2_strong_start: bool = True,
    harvest_target_pct: float = 0.14,
    harvest_adr_mult: float = 2.5,
    harvest_weight: float = 0.60,
    initial_stop_adr_mult: float = 1.5,
    time_stop_day: int = 3,
    time_stop_min_adr_gain: float = 0.75,
    max_hold_days: int = 10,
    round_trip_cost_pct: float = 0.0040,
) -> Optional[Dict[str, float]]:
    """
    Fixes the Horizon Mismatch bug in `winners_polymorphic.py` and `winners_dayone.py`:
      - Instead of holding blindly to Session 10 close with zero profit-taking at +15%,
        harvests `harvest_weight` (60%) as soon as price hits +14% or +2.5 normal days (ADR).
      - Optional Day-2 Strong-Start confirmation: since 82.7% of FAST winners still have
        10%+ left after Day 1, requires t+1 to hold above t0's midpoint and cross t0's high
        (or if entering at t+1 open, cuts 50% at t+1 close if t+1 squats below t0's midpoint).
      - Enforces a Day-3 Sluggish Follow-Through Time-Stop (Wright W3.08): if the trade
        has not achieved at least +0.75 normal days by Day 3 close, exits immediately
        before Day 4-10 mean-reversion/crashes hit.
    """
    if signal_idx + max_hold_days >= len(ohlcv_df):
        return None

    sig_bar = ohlcv_df.iloc[signal_idx]
    t1_bar = ohlcv_df.iloc[signal_idx + 1]

    # Block unbuyable upper-circuit locks at t+1 open
    if t1_bar["high"] == t1_bar["low"]:
        return None

    sig_mid = 0.5 * (float(sig_bar["high"]) + float(sig_bar["low"]))
    sig_high = float(sig_bar["high"])
    norm_day_frac = max(adr_pct / 100.0, 0.02)

    # Entry mechanics: Day-2 Strong Start vs Next-Open Entry
    if require_day2_strong_start:
        # Must open within +4.5% of signal close, hold above signal midpoint, and cross signal high
        open_gap = (float(t1_bar["open"]) / float(sig_bar["close"])) - 1.0
        if open_gap > 0.045 or float(t1_bar["low"]) < sig_mid or float(t1_bar["high"]) < sig_high:
            return None
        entry_px = max(float(t1_bar["open"]), sig_high)
    else:
        entry_px = float(t1_bar["open"])

    stop_px = entry_px * (1.0 - initial_stop_adr_mult * norm_day_frac)
    target_px = entry_px * (1.0 + min(harvest_target_pct, harvest_adr_mult * norm_day_frac))

    rem_w = 1.0
    realized_gross_ret = 0.0
    harvested = False
    peak_close_ret = 0.0

    for day_step in range(1, max_hold_days + 1):
        bar = ohlcv_df.iloc[signal_idx + day_step]
        b_open = float(bar["open"])
        b_high = float(bar["high"])
        b_low = float(bar["low"])
        b_close = float(bar["close"])

        # 1. Check stop-loss (gap-through aware)
        if b_low <= stop_px:
            fill_px = min(b_open, stop_px) if b_open < stop_px else stop_px
            realized_gross_ret += rem_w * ((fill_px / entry_px) - 1.0)
            rem_w = 0.0
            break

        # 2. Check 5-Day Velocity Harvest Target (+14% or +2.5 normal days)
        if not harvested and b_high >= target_px:
            fill_px = max(b_open, target_px) if b_open > target_px else target_px
            realized_gross_ret += harvest_weight * ((fill_px / entry_px) - 1.0)
            rem_w -= harvest_weight
            harvested = True
            # Move runner stop to breakeven once +14% / +2.5 ADR is banked
            stop_px = max(stop_px, entry_px)

        # 3. Day-1 Squat Protection (if entered at t+1 open without Strong Start filter)
        if day_step == 1 and not require_day2_strong_start and b_close < sig_mid and rem_w == 1.0:
            realized_gross_ret += 0.50 * ((b_close / entry_px) - 1.0)
            rem_w -= 0.50

        # 4. Day-3 Sluggish Follow-Through Time-Stop (Wright W3.08)
        close_ret = (b_close / entry_px) - 1.0
        peak_close_ret = max(peak_close_ret, close_ret)
        if day_step == time_stop_day and not harvested and peak_close_ret < (time_stop_min_adr_gain * norm_day_frac):
            realized_gross_ret += rem_w * close_ret
            rem_w = 0.0
            break

        # 5. Trail remaining runner on prior 2-day low once harvested
        if harvested and day_step >= 3:
            two_day_low = min(
                float(ohlcv_df.iloc[signal_idx + day_step - 1]["low"]),
                float(ohlcv_df.iloc[signal_idx + day_step - 2]["low"]),
            )
            stop_px = max(stop_px, two_day_low)

    if rem_w > 0.0:
        final_close = float(ohlcv_df.iloc[signal_idx + max_hold_days]["close"])
        realized_gross_ret += rem_w * ((final_close / entry_px) - 1.0)

    net_ret = realized_gross_ret - round_trip_cost_pct
    return {
        "entry_px": round(entry_px, 2),
        "gross_ret_pct": round(realized_gross_ret * 100.0, 3),
        "net_ret_pct": round(net_ret * 100.0, 3),
        "harvested_fast_target": float(harvested),
    }
