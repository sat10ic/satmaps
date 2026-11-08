"""Walk-Forward Polymorphic Swing Study (tools/testlab/study_polymorphic_ai.py).

EXPLORATORY study testing whether a 4-layer contextual model (Macro Breadth, Sub-Industry Theme Flow,
Footprint/Alpha, and Multi-Timeframe Structure) over 8 candidate swing archetypes improves out-of-sample
expectancy under fillable entries and NSE tier costs.

Methodological & data-integrity rules (design/agent_briefs/NOTE_TO_POLYMORPHIC_AI_STUDY_2026-10-31.md):
1. Pre-registered protocol: refuses to run unless design/data/polymorphic_ai/prereg.json exists, its
   sha256 verifies, and its embedded protocol equals PROTOCOL in this file.
2. Stop-width dial (not a bug fix): study_candidates.py:266 (`min(L5*0.998, close - 1.5 ADR)`) is the
   pre-registered wide stop (`stop_wide`). We publish the exact empirical distribution of stop distances
   in ADR units for both `stop_wide` and the tighter structural stop dial (`stop_tight` clamped to
   [0.65, 1.25] ADR), and compare both stops on identical entry/exit modes in R units and ADR units.
3. F&O closing-auction break (`2026-08-03`): from 2026-08-03 onward, F&O stocks close via a closing
   auction (`CLOSE == LAST_PRICE` in ~99% of rows vs 1-3% in July). All close-vs-VWAP (`ls`),
   5-day LS persistence (`ls_5d_pos_days`), `last_sweep_adr` (`LAST - CLOSE`), and close-range
   `kyle_inverse` features are set to `NaN` for F&O rows on/after 2026-08-03, with an explicit
   `auction_close` indicator. LightGBM uses native missing-value handling (never pooling NaN with 0);
   Ridge imputes using training-fold medians only. The full walk-forward is run both on `all_rows`
   (with auction-affected features set to NaN) and on `exclude_auction` (dropping auction_close rows
   from train and test), taking the weaker verdict.
4. Zero selection on the outcome:
   - Conviction quantile cutoffs (`Q75`, `Q85`, `Q90`, `Q95`) are computed strictly from the active
     purged training fold's predictions (`train_preds`), never from pooled OOS predictions.
   - Purge gap is `PURGE_GAP = 10` sessions (matching the 10-session `X5` max hold) so no training
     outcome window overlaps any test session.
   - Evaluates a Fixed Mode chosen in advance (`FIXED_E2_X5`: next open + half-at-1R trail on all
     candidates) alongside a Walk-Forward Exit Router (`ROUTED_EXIT_E2`: choosing `E2_X5` vs `E2_X6`
     from training-fold models only) and a Walk-Forward 4-Action Router (`ROUTED_ALL4`: trained on
     unconditional signal-time net R where non-fills count as 0R). Reports the exact share/delta of
     OOS P&L coming from the routing choice versus Fixed `E2_X5`.
5. Uncertainty, ADR units, halves, and baselines:
   - Two-way clustered bootstrap 95% CI (wider of date-clustered and stock-clustered, 2000 resamples)
     for both net R and ADR units.
   - First-half and second-half OOS means in both R and ADR units.
   - Compared against (a) Matched Random Controls (same session and liquidity tier, `M=25` random
     liquid non-candidate stocks per session-tier) and (b) Simple Baseline Ranker (3-factor linear
     ranker on `rs63`, `dvz`, `ddr20` fit on the training fold).
   - Benjamini-Hochberg FDR across verdict cells. The word PROVEN is never used.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
import lightgbm as lgb

ROOT = Path(__file__).resolve().parents[2]
WEB_TOOLS = ROOT / "web" / "tools"
TESTLAB = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(WEB_TOOLS))
sys.path.insert(0, str(TESTLAB))

import snipe_ledger as LEDGER  # noqa: E402
import study_candidates as SC  # noqa: E402
import study_presence_pullback as PP  # noqa: E402

OUT_DIR = ROOT / "design" / "data" / "polymorphic_ai"
PREREG_PATH = OUT_DIR / "prereg.json"
RESULTS_PATH = OUT_DIR / "results.json"
REPORT_PATH = ROOT / "design" / "POLYMORPHIC_AI_STUDY_2026-10-31.md"
FNO_PATH = ROOT / "fno_symbols.json"

UPTO = "2026-10-27"
AUCTION_SWITCH = "2026-08-03"
WINDOW = 250                    # signal sessions
WARMUP = 140                    # sessions loaded before the window
HOLD = 10                       # max holding sessions for X5 trailing exit
COOLDOWN = 5
BOOT = 2000
SEED = 20261031
TURN_MIN_LAKH = 500.0           # Rs 5 Cr median 20-session turnover
MIN_CLOSE = 20.0
PURGE_GAP = 10                  # matches HOLD=10 so no training trade overlaps t_test
REFIT_STEP = 20                 # sessions between walk-forward model refits
WALK_FORWARD_START = 80         # first out-of-sample signal session index within WINDOW
CTRL_PER_CELL = 25              # matched random controls sampled per (test_session, tier)
MIN_N = 30
MIN_SESSIONS = 15
Q_MAX = 0.10

ARCHETYPES = [
    "EMA50_BREAK_RETEST",
    "EMA50_DETERMINATION_PULLBACK",
    "SMC_LIQUIDITY_SWEEP",
    "SMC_OB_FVG_RETEST",
    "HIGH_TIGHT_FLAG_COIL",
    "THEME_SYMPATHY_IGNITION",
    "WASHOUT_ABSORB_BOUNCE",
    "CATALYST_EP_CONTINUATION",
]

ACTIONS = ["E1_X5", "E2_X5", "E2_X6", "E3_X4"]
E2_ACTIONS = ["E2_X5", "E2_X6"]

FEATURE_NAMES = [
    # Layer 1: Macro & Breadth Velocity (8)
    "mkt_ret_1d", "mkt_ret_5d", "mkt_er15", "breadth_ema21", "breadth_sma50",
    "breadth_thrust_5d", "nh_nl_20d", "mkt_dispersion",
    # Layer 2: Theme Flow (6)
    "theme_ret5_rank", "theme_ret21_rank", "theme_rank_delta5",
    "theme_ls_breadth", "theme_dvz_mean", "leader_fired_peer_coiled",
    # Layer 3: Footprint, Alpha & Auction-Break Flag (12)
    "residual_alpha_63d", "ddr20", "fip63", "dvz", "dvz_5d_mean",
    "tz", "tz_5d_mean", "ls", "ls_5d_pos_days", "kyle_inverse",
    "last_sweep_adr", "auction_close",
    # Layer 4: Structure (10)
    "dist_ema21_adr", "dist_ema50_adr", "dist_sma200_adr", "ema50_slope_adr",
    "ema50_crosses_20d", "run_from_20d_high_adr", "coil3", "vdu_ratio",
    "rs63", "rsi2",
]

SIMPLE_BASELINE_FEATURES = ["rs63", "dvz", "ddr20"]
AUCTION_MASKED_FEATURES = ("ls", "ls_5d_pos_days", "kyle_inverse", "last_sweep_adr")

PROTOCOL = {
    "study": "polymorphic_ai",
    "question": (
        "Does walk-forward contextual ranking (LightGBM + Ridge over 36 macro/theme/footprint/structure features) "
        "or walk-forward exit routing beat a fixed execution mode (E2_X5 chosen in advance), a simple 3-factor "
        "baseline ranker, and matched random controls across 8 swing archetypes after NSE tier costs?"
    ),
    "stop_dial": {
        "wide_stop": "study_candidates.py:266 pre-registered stop: min(L5 * 0.998, close * (1 - 1.5 * ADR% / 100))",
        "tight_stop": "structural stop dial: close - clip(close - min(L_t, L_{t-1}) * 0.998, 0.65 * ADR_rs, 1.25 * ADR_rs)",
        "note": "Tested strictly as a stop-width dial on identical E2_X5 and E2_X6 trades in both R units and ADR units, with full empirical stop-distance distribution in ADR units.",
    },
    "data_integrity": {
        "auction_switch_date": AUCTION_SWITCH,
        "rule": (
            "From 2026-08-03 onward, F&O stocks close via a closing auction (CLOSE == LAST_PRICE in ~99% of rows). "
            "For F&O rows on/after 2026-08-03, `auction_close` = 1 and `ls`, `ls_5d_pos_days`, `kyle_inverse`, and "
            "`last_sweep_adr` are set to NaN (and excluded from `theme_ls_breadth` and archetype `ls` gates). "
            "LightGBM uses native NaN handling; Ridge imputes with training-fold medians only."
        ),
        "sensitivity": "The entire walk-forward is run on `all_rows` and on `exclude_auction` (dropping auction_close rows from train and test); cell verdicts take the weaker of the two runs.",
    },
    "walk_forward": {
        "window_sessions": WINDOW,
        "warmup_sessions": WARMUP,
        "first_test_offset": WALK_FORWARD_START,
        "refit_step_sessions": REFIT_STEP,
        "purge_gap_sessions": PURGE_GAP,
        "hold_horizon_sessions": HOLD,
        "quantile_cutoffs": "Q75, Q85, Q90, Q95 thresholds computed strictly on active training-fold predictions (`train_preds`) at each refit; never on test predictions.",
        "tracks": {
            "FIXED_E2_X5": "Fixed mode chosen in advance: every candidate uses E2_X5 (next_open + half_1r_trail, 100% fillable), ranked by walk-forward E2_X5 model.",
            "FIXED_E2_X6": "Fixed mode chosen in advance: every candidate uses E2_X6 (next_open + triple_barrier, 100% fillable), ranked by walk-forward E2_X6 model.",
            "ROUTED_EXIT_E2": "Walk-forward exit router between E2_X5 and E2_X6 (both next_open, 100% fillable) using training-fold models only.",
            "ROUTED_ALL4": "Walk-forward 4-action router across E1_X5, E2_X5, E2_X6, E3_X4 trained on unconditional signal-time net R (non-fills = 0R at signal time).",
            "SIMPLE_BASELINE_E2_X5": "Simple 3-factor Ridge ranker (rs63, dvz, ddr20) fit on the training fold, evaluated on Fixed E2_X5.",
        },
    },
    "controls_and_uncertainty": {
        "matched_random": f"Same session and liquidity tier on liquid non-candidate stock-days ({CTRL_PER_CELL} random controls per session-tier, seed {SEED}), resolved under E2_X5.",
        "simple_ranker": "Paired difference (FIXED_E2_X5 - SIMPLE_BASELINE_E2_X5) at matching training-fold quantiles.",
        "routing_delta": "Paired difference (ROUTED_EXIT_E2 - FIXED_E2_X5) and (ROUTED_ALL4 - FIXED_E2_X5) on OOS events.",
        "ci95": f"PP.two_way: wider of date-clustered and stock-clustered bootstrap CI95 ({BOOT} resamples, seed {SEED}) for both R units and ADR units.",
        "multiple_testing": "Benjamini-Hochberg across the 10 pre-registered verdict cells (FIXED_E2_X5 and ROUTED_EXIT_E2 across ALL, Q75, Q85, Q90, Q95).",
    },
    "verdict_rules": {
        "UNDERPOWERED": f"n < {MIN_N} or sessions < {MIN_SESSIONS}",
        "PROMISING": f"absolute mean net R CI-low > 0 AND both OOS halves > 0 AND ADR-unit mean CI-low > 0 AND lift vs matched random CI-low > 0 AND BH q <= {Q_MAX}",
        "LIFT ONLY": "not PROMISING, but lift vs matched random CI-low > 0",
        "NO EDGE SEEN": "otherwise",
        "forbidden_word": "PROVEN",
    },
    "constants": dict(
        UPTO=UPTO, AUCTION_SWITCH=AUCTION_SWITCH, WINDOW=WINDOW, WARMUP=WARMUP, HOLD=HOLD,
        COOLDOWN=COOLDOWN, BOOT=BOOT, SEED=SEED, TURN_MIN_LAKH=TURN_MIN_LAKH, MIN_CLOSE=MIN_CLOSE,
        PURGE_GAP=PURGE_GAP, REFIT_STEP=REFIT_STEP, WALK_FORWARD_START=WALK_FORWARD_START,
        CTRL_PER_CELL=CTRL_PER_CELL, MIN_N=MIN_N, MIN_SESSIONS=MIN_SESSIONS, Q_MAX=Q_MAX,
        ARCHETYPES=ARCHETYPES, ACTIONS=ACTIONS, FEATURE_NAMES=FEATURE_NAMES,
    ),
}


# ====================================================================== Pre-registration
class PreregError(RuntimeError):
    pass


def canon(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def protocol_sha256(protocol: Optional[dict] = None) -> str:
    return hashlib.sha256(canon(PROTOCOL if protocol is None else protocol)).hexdigest()


def write_prereg(path: Path = PREREG_PATH) -> str:
    path = Path(path)
    rec = dict(
        schema="satmaps-polymorphic-ai-prereg-1",
        protocol=PROTOCOL,
        protocol_sha256=protocol_sha256(),
        registered_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        note="Written before running the walk-forward evaluation. Runner verifies protocol_sha256 and protocol == PROTOCOL.",
    )
    if path.exists():
        old = json.loads(path.read_text(encoding="utf-8"))
        if old.get("protocol_sha256") == rec["protocol_sha256"]:
            return old["protocol_sha256"]
        raise PreregError("A different prereg.json already exists; refusing to overwrite without explicit removal.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    return rec["protocol_sha256"]


def load_prereg(path: Path = PREREG_PATH) -> dict:
    path = Path(path)
    if not path.exists():
        raise PreregError(f"{path} is missing: write pre-registration (--write-prereg) before running the study.")
    rec = json.loads(path.read_text(encoding="utf-8"))
    if protocol_sha256(rec.get("protocol")) != rec.get("protocol_sha256"):
        raise PreregError("prereg protocol_sha256 does not match its embedded protocol.")
    if canon(rec["protocol"]) != canon(PROTOCOL):
        raise PreregError("prereg protocol differs from PROTOCOL in code.")
    rec["file_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    return rec


# ====================================================================== Numeric helpers (causal: rows <= t only)
def shift(a: np.ndarray, k: int = 1) -> np.ndarray:
    out = np.full(a.shape, np.nan, dtype=a.dtype if a.dtype.kind == "f" else float)
    if k < a.shape[0]:
        out[k:] = a[:-k] if k else a
    return out


def rmean(a: np.ndarray, w: int, minp: int) -> np.ndarray:
    return pd.DataFrame(a).rolling(w, min_periods=minp).mean().to_numpy()


def rmed(a: np.ndarray, w: int, minp: int) -> np.ndarray:
    return pd.DataFrame(a).rolling(w, min_periods=minp).median().to_numpy()


def rmax(a: np.ndarray, w: int, minp: int) -> np.ndarray:
    return pd.DataFrame(a).rolling(w, min_periods=minp).max().to_numpy()


def rmin(a: np.ndarray, w: int, minp: int) -> np.ndarray:
    return pd.DataFrame(a).rolling(w, min_periods=minp).min().to_numpy()


def rstd(a: np.ndarray, w: int, minp: int) -> np.ndarray:
    return pd.DataFrame(a).rolling(w, min_periods=minp).std().to_numpy()


def ema_cols(c: np.ndarray, span: int = 21) -> np.ndarray:
    k = 2.0 / (span + 1)
    e = np.full(c.shape, np.nan)
    for t in range(c.shape[0]):
        prev = e[t - 1] if t else np.full(c.shape[1], np.nan)
        cur = c[t]
        new = np.where(np.isfinite(prev), prev + k * (cur - prev), cur)
        e[t] = np.where(np.isfinite(cur), new, prev)
    return e


def tick_up(h: np.ndarray) -> np.ndarray:
    return np.round(np.maximum(h * 1.001, h + 0.05), 2)


def load_fno_mask(syms: np.ndarray, fno_path: Path = FNO_PATH) -> np.ndarray:
    """Return boolean mask of length N indicating whether each symbol is in the F&O list."""
    if not fno_path.exists():
        return np.zeros(len(syms), dtype=bool)
    try:
        raw = json.loads(fno_path.read_text(encoding="utf-8"))
        fno_set = {str(s).strip().upper() for s in (raw if isinstance(raw, list) else raw.get("symbols", []))}
        return np.array([str(s).strip().upper() in fno_set for s in syms], dtype=bool)
    except Exception:
        return np.zeros(len(syms), dtype=bool)


def compute_auction_close_mask(dates: List[str], syms: np.ndarray, D: Optional[dict] = None) -> np.ndarray:
    """Return (T, N) boolean mask True for F&O stocks on or after AUCTION_SWITCH (2026-08-03)."""
    T, N = len(dates), len(syms)
    if D is not None and "auction_close" in D:
        return np.asarray(D["auction_close"], dtype=bool)
    fno_mask = load_fno_mask(syms)
    date_ge = np.array([str(d)[:10] >= AUCTION_SWITCH for d in dates], dtype=bool)
    return date_ge[:, None] & fno_mask[None, :]


# ====================================================================== Layer 1: Macro & Breadth Velocity
def compute_layer1_macro(D: dict, F: dict, ext: dict) -> dict:
    """Layer 1: 8 features per session t strictly using rows <= t."""
    c, ret, liq = D["c"], F["ret"], F["liq"]
    T, N = c.shape

    mkt_ret_1d = np.zeros(T)
    for t in range(T):
        v = ret[t, liq[t]]
        v = v[np.isfinite(v)]
        mkt_ret_1d[t] = float(np.median(v)) if v.size else 0.0

    lvl = np.cumprod(1.0 + mkt_ret_1d / 100.0)
    mkt_ret_5d = np.full(T, np.nan)
    mkt_ret_5d[5:] = (lvl[5:] / lvl[:-5] - 1.0) * 100.0

    mkt_er15 = np.full(T, np.nan)
    for t in range(15, T):
        net_move = abs(lvl[t] - lvl[t - 15])
        path = np.sum(np.abs(np.diff(lvl[t - 15:t + 1])))
        mkt_er15[t] = net_move / (path + 1e-8)

    above_ema21 = (c > F["ema21"]) & liq
    above_sma50 = (c > F["sma50"]) & liq
    n_liq = np.sum(liq, axis=1)
    n_liq_safe = np.maximum(1, n_liq)

    breadth_ema21 = np.where(n_liq >= 10, np.sum(above_ema21, axis=1) / n_liq_safe * 100.0, np.nan)
    breadth_sma50 = np.where(n_liq >= 10, np.sum(above_sma50, axis=1) / n_liq_safe * 100.0, np.nan)

    breadth_thrust_5d = np.full(T, np.nan)
    breadth_thrust_5d[5:] = breadth_ema21[5:] - breadth_ema21[:-5]

    h20 = F["H20"]
    l20 = rmin(D["l"], 20, 20)
    at_h20 = (c >= h20 * 0.995) & liq
    at_l20 = (c <= l20 * 1.005) & liq
    nh_nl_20d = np.where(n_liq >= 10, (np.sum(at_h20, axis=1) - np.sum(at_l20, axis=1)) / n_liq_safe * 100.0, 0.0)

    mkt_dispersion = np.full(T, np.nan)
    for t in range(T):
        ra = F["ret_adr"][t, liq[t]]
        ra = ra[np.isfinite(ra)]
        mkt_dispersion[t] = float(np.std(ra)) if ra.size > 10 else 1.0

    return dict(
        mkt_ret_1d=mkt_ret_1d,
        mkt_ret_5d=mkt_ret_5d,
        mkt_er15=mkt_er15,
        breadth_ema21=breadth_ema21,
        breadth_sma50=breadth_sma50,
        breadth_thrust_5d=breadth_thrust_5d,
        nh_nl_20d=nh_nl_20d,
        mkt_dispersion=mkt_dispersion,
        mkt_lvl=lvl,
    )


# ====================================================================== Layer 2: Sub-Industry / Theme Flow
def compute_layer2_theme(D: dict, F: dict, groups: list, auction_close: Optional[np.ndarray] = None) -> dict:
    """Layer 2: 6 features per (t, j). Excludes auction_close rows from theme_ls_breadth."""
    c, liq, ls, dcr, dvz, ret_adr = D["c"], F["liq"], F["ls"], F["dcr"], F["dvz"], F["ret_adr"]
    T, N = c.shape
    if auction_close is None:
        auction_close = compute_auction_close_mask(D["dates"], D["syms"], D)

    theme_ret5_rank = np.full((T, N), np.nan)
    theme_ret21_rank = np.full((T, N), np.nan)
    theme_rank_delta5 = np.full((T, N), np.nan)
    theme_ls_breadth = np.full((T, N), np.nan)
    theme_dvz_mean = np.full((T, N), np.nan)
    leader_fired_peer_coiled = np.zeros((T, N), dtype=bool)

    if not groups:
        return dict(
            theme_ret5_rank=theme_ret5_rank,
            theme_ret21_rank=theme_ret21_rank,
            theme_rank_delta5=theme_rank_delta5,
            theme_ls_breadth=theme_ls_breadth,
            theme_dvz_mean=theme_dvz_mean,
            leader_fired_peer_coiled=leader_fired_peer_coiled,
        )

    ret5_stock = c / shift(c, 5) - 1.0
    ret21_stock = c / shift(c, 21) - 1.0

    G = len(groups)
    g_ret5 = np.full((T, G), np.nan)
    g_ret21 = np.full((T, G), np.nan)
    g_ls_breadth = np.full((T, G), np.nan)
    g_dvz = np.full((T, G), np.nan)

    group_members = [np.asarray([m for m in mem if 0 <= m < N], dtype=int) for _, mem in groups]

    for gi, mem in enumerate(group_members):
        if mem.size < 4:
            continue
        L = liq[:, mem]
        with np.errstate(all="ignore"):
            for t in range(T):
                active = mem[L[t]]
                if active.size >= 3:
                    g_ret5[t, gi] = np.nanmedian(ret5_stock[t, active])
                    g_ret21[t, gi] = np.nanmedian(ret21_stock[t, active])
                    g_dvz[t, gi] = np.nanmean(dvz[t, active])
                    # Exclude auction_close rows from LS breadth calculation
                    non_auc = active[~auction_close[t, active] & np.isfinite(ls[t, active]) & np.isfinite(dcr[t, active])]
                    if non_auc.size >= 3:
                        ls_pass = (ls[t, non_auc] >= 0.25) & (dcr[t, non_auc] >= 0.60)
                        g_ls_breadth[t, gi] = float(np.sum(ls_pass) / non_auc.size)

    g_ret5_rank = np.full((T, G), np.nan)
    g_ret21_rank = np.full((T, G), np.nan)
    for t in range(T):
        v5 = g_ret5[t]
        ok5 = np.isfinite(v5)
        if ok5.sum() >= 3:
            s5 = np.sort(v5[ok5])
            g_ret5_rank[t, ok5] = np.searchsorted(s5, v5[ok5], side="right") / s5.size * 100.0

        v21 = g_ret21[t]
        ok21 = np.isfinite(v21)
        if ok21.sum() >= 3:
            s21 = np.sort(v21[ok21])
            g_ret21_rank[t, ok21] = np.searchsorted(s21, v21[ok21], side="right") / s21.size * 100.0

    ra_max2 = rmax(ret_adr, 2, 1)

    for gi, mem in enumerate(group_members):
        for j in mem:
            theme_ret5_rank[:, j] = g_ret5_rank[:, gi]
            theme_ret21_rank[:, j] = g_ret21_rank[:, gi]
            theme_ls_breadth[:, j] = g_ls_breadth[:, gi]
            theme_dvz_mean[:, j] = g_dvz[:, gi]

            peers = mem[mem != j]
            if peers.size > 0:
                with np.errstate(all="ignore"):
                    peer_fired = np.nanmax(ra_max2[:, peers], axis=1) >= 1.5
                    stock_coiled = np.abs(ret_adr[:, j]) <= 0.8
                    leader_fired_peer_coiled[:, j] = peer_fired & stock_coiled

    theme_rank_delta5 = theme_ret5_rank - theme_ret21_rank

    return dict(
        theme_ret5_rank=theme_ret5_rank,
        theme_ret21_rank=theme_ret21_rank,
        theme_rank_delta5=theme_rank_delta5,
        theme_ls_breadth=theme_ls_breadth,
        theme_dvz_mean=theme_dvz_mean,
        leader_fired_peer_coiled=leader_fired_peer_coiled,
    )


# ====================================================================== Layer 3: Footprint, Alpha & Auction-Close Handling
def compute_layer3_footprint(D: dict, F: dict, L1: dict, L2: dict, auction_close: Optional[np.ndarray] = None) -> dict:
    """Layer 3: 12 features per (t, j). Masks LS, last_sweep_adr, and kyle_inverse to NaN on auction_close rows."""
    c, h, l, ret, adr, dvz, tz, ls_raw = D["c"], D["h"], D["l"], F["ret"], F["adr"], F["dvz"], F["tz"], F["ls"]
    T, N = c.shape
    if auction_close is None:
        auction_close = compute_auction_close_mask(D["dates"], D["syms"], D)

    ret63 = c / shift(c, 63) - 1.0
    mkt_ret_63d = np.full(T, np.nan)
    lvl = L1["mkt_lvl"]
    mkt_ret_63d[63:] = lvl[63:] / lvl[:-63] - 1.0

    with np.errstate(all="ignore"):
        med_adr = np.nanmedian(adr, axis=1)
        mkt_ret_adr_1d = np.where(med_adr > 0, L1["mkt_ret_1d"] / med_adr, 0.0)
        res_daily = F["ret_adr"] - mkt_ret_adr_1d[:, None]
        res_std20 = rstd(res_daily, 20, 10)
        alpha_num = ret63 - mkt_ret_63d[:, None]
        residual_alpha_63d = alpha_num / (res_std20 + 0.05)

    down_day = L1["mkt_ret_1d"] < -0.4
    excess_down = np.where(down_day[:, None], res_daily, np.nan)
    ddr20 = rmean(excess_down, 60, 5)

    pos_day = np.where(np.isfinite(ret), (ret > 0).astype(float), np.nan)
    share_pos = rmean(pos_day, 63, 40)
    abs_ret = np.abs(ret)
    sum_abs_ret = rmean(abs_ret, 63, 40) * 63.0
    top3_proxy = rmax(ret, 63, 40) * 2.2
    with np.errstate(all="ignore"):
        conc = np.where(sum_abs_ret > 1.0, top3_proxy / sum_abs_ret, 0.5)
        fip63 = share_pos - np.clip(conc, 0.0, 1.0)

    dvz_5d_mean = rmean(dvz, 5, 3)
    tz_5d_mean = rmean(tz, 5, 3)

    # Mask LS to NaN on auction_close rows so pre- and post-switch definitions are never pooled
    ls_clean = np.where(auction_close, np.nan, ls_raw)
    ls_pos = np.where(np.isfinite(ls_clean), (ls_clean > 0.05).astype(float), np.nan)
    # Require all 5 days finite (min_periods=5) so windows crossing the switch date are also NaN
    ls_5d_pos_days = pd.DataFrame(ls_pos).rolling(5, min_periods=5).sum().to_numpy()

    # Kyle inverse: masked to NaN on auction_close rows per orchestrator note #2
    with np.errstate(all="ignore"):
        day_rng_adr = (h - l) / c * 100.0 / np.maximum(0.1, adr)
        kyle_raw = np.maximum(0.0, dvz) / np.maximum(0.25, day_rng_adr)
    kyle_inverse = np.where(auction_close | ~np.isfinite(kyle_raw), np.nan, kyle_raw)

    # LAST_PRICE sweep vs CLOSE_PRICE: masked to NaN on auction_close rows
    last_px = D.get("last", np.full((T, N), np.nan))
    adr_rs = c * adr / 100.0
    with np.errstate(all="ignore"):
        last_sweep_raw = (last_px - c) / (adr_rs + 1e-6)
    last_sweep_adr = np.where(auction_close | ~np.isfinite(last_sweep_raw), np.nan, last_sweep_raw)

    return dict(
        residual_alpha_63d=residual_alpha_63d,
        ddr20=ddr20,
        fip63=fip63,
        dvz=dvz,
        dvz_5d_mean=dvz_5d_mean,
        tz=tz,
        tz_5d_mean=tz_5d_mean,
        ls=ls_clean,
        ls_5d_pos_days=ls_5d_pos_days,
        kyle_inverse=kyle_inverse,
        last_sweep_adr=last_sweep_adr,
        auction_close=auction_close.astype(np.float32),
    )


# ====================================================================== Layer 4: Structure & Archetypes
def compute_layer4_structure_and_archetypes(
    D: dict, F: dict, L1: dict, L2: dict, L3: dict, ext: dict, auction_close: Optional[np.ndarray] = None
) -> Tuple[dict, dict]:
    """Layer 4: 10 structural features and the 8 Candidate Archetypes."""
    c, h, l, v = D["c"], D["h"], D["l"], D["v"]
    T, N = c.shape
    if auction_close is None:
        auction_close = compute_auction_close_mask(D["dates"], D["syms"], D)

    adr = F["adr"]
    adr_rs = c * adr / 100.0
    c1 = F["c1"]

    ema21 = F["ema21"]
    ema50 = ema_cols(c, 50)
    sma200 = rmean(c, 200, 140)
    ema100 = ema_cols(c, 100)

    ema50_slope_adr = (ema50 - shift(ema50, 10)) / (10.0 * adr_rs + 1e-6)
    cross_ema50 = (np.sign(c - ema50) != np.sign(c1 - shift(ema50, 1))) & np.isfinite(c) & np.isfinite(c1)
    ema50_crosses_20d = pd.DataFrame(cross_ema50.astype(float)).rolling(20, min_periods=1).sum().to_numpy()

    ema50_determination = (
        (ema50_slope_adr >= 0.05) &
        (ema50_crosses_20d <= 2) &
        (c > ema50) &
        (c > ema100)
    )

    dist_ema21_adr = (c - ema21) / (adr_rs + 1e-6)
    dist_ema50_adr = (c - ema50) / (adr_rs + 1e-6)
    dist_sma200_adr = (c - sma200) / (adr_rs + 1e-6)
    h20 = F["H20"]
    run_from_20d_high_adr = (c - h20) / (adr_rs + 1e-6)
    vdu_ratio = v / (F["vmed"] + 1e-6)

    structure_features = dict(
        dist_ema21_adr=dist_ema21_adr,
        dist_ema50_adr=dist_ema50_adr,
        dist_sma200_adr=dist_sma200_adr,
        ema50_slope_adr=ema50_slope_adr,
        ema50_crosses_20d=ema50_crosses_20d,
        run_from_20d_high_adr=run_from_20d_high_adr,
        coil3=F["coil3"],
        vdu_ratio=vdu_ratio,
        rs63=F["rs63"],
        rsi2=F["rsi2"],
    )

    liq = F["liq"]
    dcr = F["dcr"]
    dvz = F["dvz"]
    tz = F["tz"]
    ls_clean = L3["ls"]  # already NaN where auction_close is True
    ret_adr = F["ret_adr"]
    vmed = F["vmed"]

    archetypes = {}

    # 1. EMA50_BREAK_RETEST
    cross_up_break = (c > ema50) & (c1 <= shift(ema50, 1)) & (dcr >= 0.65) & (dvz >= 0.8)
    recent_break = shift(rmax(cross_up_break.astype(float), 8, 1), 2) > 0
    held_retest = (
        recent_break &
        (ema50 >= shift(ema50, 3)) &
        (l <= ema50 * (1.0 + 0.5 * adr / 100.0)) &
        (c > ema50) &
        (dcr >= 0.60) &
        (v <= 0.95 * vmed) &
        liq
    )
    archetypes["EMA50_BREAK_RETEST"] = held_retest

    # 2. EMA50_DETERMINATION_PULLBACK
    det_pb = (
        ema50_determination &
        (F["rs63"] >= 70.0) &
        (run_from_20d_high_adr <= -1.2) &
        (l <= ema21 * (1.0 + 0.35 * adr / 100.0)) &
        (v <= 0.85 * vmed) &
        (dcr >= 0.55) &
        liq
    )
    archetypes["EMA50_DETERMINATION_PULLBACK"] = det_pb

    # 3. SMC_LIQUIDITY_SWEEP (LS branch disabled on auction_close rows)
    prior_swing_lo = shift(rmin(l, 10, 5), 1)
    sweep_dist = prior_swing_lo - l
    sweep_ok = (sweep_dist >= 0.1 * adr_rs) & (sweep_dist <= 1.0 * adr_rs)
    reclaimed = c > prior_swing_lo
    ls_ok_sweep = (~auction_close) & np.isfinite(ls_clean) & (ls_clean >= 0.15)
    footprint_inst = (tz >= 0.75) | (dvz >= 1.0) | ls_ok_sweep
    trend_ok = (F["rs63"] >= 65.0) & ((c > ema50) | (np.isfinite(sma200) & (c > sma200)))
    smc_sweep = sweep_ok & reclaimed & (dcr >= 0.65) & footprint_inst & trend_ok & liq
    archetypes["SMC_LIQUIDITY_SWEEP"] = smc_sweep

    # 4. SMC_OB_FVG_RETEST
    disp_bar = (ret_adr >= 1.8) & (dcr >= 0.70) & (dvz >= 1.2)
    recent_disp = shift(rmax(disp_bar.astype(float), 12, 1), 2) > 0
    ob_hi = shift(rmax(np.where(disp_bar, D["o"], np.nan), 12, 1), 2)
    ob_lo = shift(rmin(np.where(disp_bar, l, np.nan), 12, 1), 2)
    ob_retest = (
        recent_disp &
        np.isfinite(ob_hi) &
        (l <= ob_hi * 1.005) &
        (c >= ob_lo * 0.995) &
        (dcr >= 0.60) &
        (v <= 0.90 * vmed) &
        liq
    )
    archetypes["SMC_OB_FVG_RETEST"] = ob_retest

    # 5. HIGH_TIGHT_FLAG_COIL
    run10_adr = (c1 - shift(c, 11)) / (shift(adr_rs, 1) + 1e-6)
    prior_surge = (run10_adr >= 2.8) & (shift(rmax(dvz, 10, 5), 1) >= 1.2)
    coil_tight = (F["coil3"] <= 1.05) | F["inside"] | F["nr7"]
    range10_h = rmax(h, 10, 10)
    range10_l = rmin(l, 10, 10)
    in_upper_range = (c - range10_l) >= 0.55 * (range10_h - range10_l + 1e-6)
    pos_footprint = (L3["dvz_5d_mean"] >= 0.3) | (L3["tz_5d_mean"] >= 0.3)
    htf_coil = prior_surge & coil_tight & in_upper_range & pos_footprint & liq
    archetypes["HIGH_TIGHT_FLAG_COIL"] = htf_coil

    # 6. THEME_SYMPATHY_IGNITION (requires non-auction valid LS >= 0.10 or dvz >= 1.0 on auction rows)
    ls_symp_ok = np.where(auction_close, dvz >= 1.0, np.isfinite(ls_clean) & (ls_clean >= 0.10))
    theme_symp = (
        np.isfinite(L2["theme_ret5_rank"]) &
        (L2["theme_ret5_rank"] >= 75.0) &
        L2["leader_fired_peer_coiled"] &
        (F["rs63"] >= 70.0) &
        (c > ema21) &
        (ema21 > ema50) &
        (dcr >= 0.65) &
        ls_symp_ok &
        liq
    )
    archetypes["THEME_SYMPATHY_IGNITION"] = theme_symp

    # 7. WASHOUT_ABSORB_BOUNCE (LS branch disabled on auction_close rows)
    ls_wash_ok = (~auction_close) & np.isfinite(ls_clean) & (ls_clean >= 0.0)
    wash_absorb = (
        ((F["rsi2"] < 12.0) | F["consec3"]) &
        (F["rs63"] >= 65.0) &
        (np.isfinite(sma200) & (c > sma200)) &
        ((dvz >= 1.0) | (tz >= 0.8) | ls_wash_ok) &
        liq
    )
    archetypes["WASHOUT_ABSORB_BOUNCE"] = wash_absorb

    # 8. CATALYST_EP_CONTINUATION
    react = np.asarray(ext.get("react", np.zeros((T, N), dtype=bool)))
    cat_shock = react & (ret_adr >= 2.2) & (v >= 2.5 * vmed) & (dcr >= 0.70) & ~F["locked"] & liq
    recent_cat = shift(rmax(cat_shock.astype(float), 4, 1), 1) > 0
    cat_pause = recent_cat & (dcr >= 0.55) & (v <= 0.90 * vmed) & (c >= shift(D["avg"], 1)) & liq
    archetypes["CATALYST_EP_CONTINUATION"] = cat_shock | cat_pause

    return structure_features, archetypes


# ====================================================================== Stop Dial Calculations & Distribution
def compute_stops(D: dict, F: dict) -> Tuple[np.ndarray, np.ndarray]:
    """Compute both pre-registered wide stop (`study_candidates.py:266`) and tight structural stop dial."""
    c, l = D["c"], D["l"]
    adr = F["adr"]
    adr_rs = c * adr / 100.0

    # 1. Pre-registered wide stop from study_candidates.py:266: min(L5 * 0.998, c - 1.5 ADR)
    stop_wide = np.round(np.minimum(F["L5"] * 0.998, c * (1.0 - 1.5 * adr / 100.0)), 2)

    # 2. Tight structural stop dial: 2-bar low clamped to [0.65, 1.25] ADR
    l2 = np.minimum(l, shift(l, 1)) * 0.998
    dist = c - l2
    clip_dist = np.clip(dist, 0.65 * adr_rs, 1.25 * adr_rs)
    stop_tight = np.round(c - clip_dist, 2)

    return stop_wide, stop_tight


def summarize_stop_distance_adr(dist_adr: np.ndarray) -> dict:
    """Publish empirical distribution of stop distance in ADR units (Note #1 requirement)."""
    v = dist_adr[np.isfinite(dist_adr) & (dist_adr > 0)]
    if v.size == 0:
        return {}
    return dict(
        n=int(v.size),
        mean=float(np.round(v.mean(), 4)),
        std=float(np.round(v.std(), 4)),
        p05=float(np.round(np.percentile(v, 5), 4)),
        p10=float(np.round(np.percentile(v, 10), 4)),
        p25=float(np.round(np.percentile(v, 25), 4)),
        p50=float(np.round(np.percentile(v, 50), 4)),
        p75=float(np.round(np.percentile(v, 75), 4)),
        p90=float(np.round(np.percentile(v, 90), 4)),
        p95=float(np.round(np.percentile(v, 95), 4)),
        share_gt_2adr_pct=float(np.round((v > 2.0).mean() * 100.0, 2)),
        share_gt_3adr_pct=float(np.round((v > 3.0).mean() * 100.0, 2)),
        share_gt_4adr_pct=float(np.round((v > 4.0).mean() * 100.0, 2)),
    )


# ====================================================================== Trade Resolution Pipeline (R units + ADR units)
def _score_with_adr(
    res: Optional[dict],
    entry_ref: float,
    stop_ref: float,
    fill_mode: str,
    op_fwd: np.ndarray,
    adr_rs: float,
) -> Optional[dict]:
    """Convert LEDGER.resolve_trade result into both R units (`netR`) and ADR units (`net_adr`)."""
    if res is None:
        return None
    if "void" in res:
        if res["void"] == "not filled":
            return dict(
                filled=False,
                signal_netR=0.0,
                signal_net_adr=0.0,
                netR=np.nan,
                grossR=np.nan,
                net_adr=np.nan,
                day=int(res.get("day", 1)),
                exit="not_filled",
            )
        return None

    # Compute actual risk distance used by snipe_ledger.resolve_trade
    orig_risk = entry_ref - stop_ref
    if fill_mode in ("next_open", "E2"):
        o1 = float(op_fwd[0])
        actual_risk = orig_risk if o1 <= stop_ref else max(o1 - stop_ref, orig_risk)
    elif fill_mode in ("buy_stop", "E1"):
        o1 = float(op_fwd[0]) if (len(op_fwd) > 0 and np.isfinite(op_fwd[0])) else entry_ref
        actual_risk = max(entry_ref, o1) - stop_ref
    elif fill_mode in ("limit", "E3"):
        o1 = float(op_fwd[0]) if (len(op_fwd) > 0 and np.isfinite(op_fwd[0])) else entry_ref
        actual_risk = min(entry_ref, o1) - stop_ref
    else:
        actual_risk = orig_risk

    net_r = float(res["netR"])
    gross_r = float(res["grossR"])
    net_adr = float(net_r * actual_risk / adr_rs) if adr_rs > 0 else np.nan
    return dict(
        filled=True,
        signal_netR=net_r,
        signal_net_adr=net_adr,
        netR=net_r,
        grossR=gross_r,
        net_adr=net_adr,
        risk_adr=float(actual_risk / adr_rs) if adr_rs > 0 else np.nan,
        day=int(res["day"]),
        exit=str(res["exit"]),
    )


def resolve_all_actions_for_event(
    t: int,
    j: int,
    D: dict,
    F: dict,
    stop_tight: np.ndarray,
    stop_wide: np.ndarray,
    tier_idx: int,
) -> dict:
    """Resolve trade outcomes for all 4 candidate actions (with tight stop) plus wide-stop dial pairs."""
    c, h, l, o = D["c"], D["h"], D["l"], D["o"]
    T = c.shape[0]
    adr_rs = float(c[t, j] * F["adr"][t, j] / 100.0)
    if not (np.isfinite(adr_rs) and adr_rs > 0):
        return {}
    sma5 = F["sma5"][:, j]
    tier = SC.TIERS[tier_idx]

    t_end = min(T, t + 1 + HOLD)
    hi_fwd = h[t + 1:t_end, j]
    lo_fwd = l[t + 1:t_end, j]
    cl_fwd = c[t + 1:t_end, j]
    op_fwd = o[t + 1:t_end, j]
    sma5_fwd = sma5[t + 1:t_end]

    if len(cl_fwd) < 1 or F["fwd_adj"][t, j]:
        return {}

    st_tight = float(stop_tight[t, j])
    st_wide = float(stop_wide[t, j])
    c_today = float(c[t, j])
    h_today = float(h[t, j])
    eb1 = float(tick_up(np.array(h_today)))
    eb3 = float(np.round(c_today - 0.75 * adr_rs, 2))
    st3 = float(np.round(eb3 - 1.0 * adr_rs, 2))

    outcomes = {}

    # 1. E1_X5: buy_stop, half_1r_trail (tight stop)
    r1 = LEDGER.resolve_trade(
        entry=eb1, stop=st_tight, hi=hi_fwd, lo=lo_fwd, cl=cl_fwd,
        rule="half_1r_trail", fill_mode="buy_stop", op=op_fwd, liquidity_tier=tier, adr_rs=adr_rs
    )
    s1 = _score_with_adr(r1, eb1, st_tight, "buy_stop", op_fwd, adr_rs)
    if s1 is not None:
        outcomes["E1_X5"] = s1

    # 2. E2_X5: next_open, half_1r_trail (tight stop)
    r2 = LEDGER.resolve_trade(
        entry=c_today, stop=st_tight, hi=hi_fwd, lo=lo_fwd, cl=cl_fwd,
        rule="half_1r_trail", fill_mode="next_open", op=op_fwd, liquidity_tier=tier, adr_rs=adr_rs
    )
    s2 = _score_with_adr(r2, c_today, st_tight, "next_open", op_fwd, adr_rs)
    if s2 is not None and s2["filled"]:
        outcomes["E2_X5"] = s2

    # 3. E2_X6: next_open, triple_barrier (tight stop)
    r3 = LEDGER.resolve_trade(
        entry=c_today, stop=st_tight, hi=hi_fwd, lo=lo_fwd, cl=cl_fwd,
        rule="triple_barrier", fill_mode="next_open", op=op_fwd, liquidity_tier=tier, adr_rs=adr_rs
    )
    s3 = _score_with_adr(r3, c_today, st_tight, "next_open", op_fwd, adr_rs)
    if s3 is not None and s3["filled"]:
        outcomes["E2_X6"] = s3

    # 4. E3_X4: limit at c - 0.75 ADR, connors exit
    r4 = LEDGER.resolve_trade(
        entry=eb3, stop=st3, hi=hi_fwd, lo=lo_fwd, cl=cl_fwd,
        rule="connors", fill_mode="limit", op=op_fwd, liquidity_tier=tier, sma5=sma5_fwd, adr_rs=adr_rs
    )
    s4 = _score_with_adr(r4, eb3, st3, "limit", op_fwd, adr_rs)
    if s4 is not None:
        outcomes["E3_X4"] = s4

    # 5. Stop-width dial pairs: E2_X5_WIDE and E2_X6_WIDE using pre-registered wide stop (study_candidates.py:266)
    r2_wide = LEDGER.resolve_trade(
        entry=c_today, stop=st_wide, hi=hi_fwd, lo=lo_fwd, cl=cl_fwd,
        rule="half_1r_trail", fill_mode="next_open", op=op_fwd, liquidity_tier=tier, adr_rs=adr_rs
    )
    s2_wide = _score_with_adr(r2_wide, c_today, st_wide, "next_open", op_fwd, adr_rs)
    if s2_wide is not None and s2_wide["filled"]:
        outcomes["E2_X5_WIDE"] = s2_wide

    r3_wide = LEDGER.resolve_trade(
        entry=c_today, stop=st_wide, hi=hi_fwd, lo=lo_fwd, cl=cl_fwd,
        rule="triple_barrier", fill_mode="next_open", op=op_fwd, liquidity_tier=tier, adr_rs=adr_rs
    )
    s3_wide = _score_with_adr(r3_wide, c_today, st_wide, "next_open", op_fwd, adr_rs)
    if s3_wide is not None and s3_wide["filled"]:
        outcomes["E2_X6_WIDE"] = s3_wide

    return outcomes


# ====================================================================== Feature Assembly & Walk-Forward Models
def assemble_feature_vector(t: int, j: int, L1: dict, L2: dict, L3: dict, L4_feats: dict) -> np.ndarray:
    """Extract the 36 numeric features for (t, j), preserving NaNs for native LightGBM handling."""
    vec = [
        L1["mkt_ret_1d"][t], L1["mkt_ret_5d"][t], L1["mkt_er15"][t], L1["breadth_ema21"][t],
        L1["breadth_sma50"][t], L1["breadth_thrust_5d"][t], L1["nh_nl_20d"][t], L1["mkt_dispersion"][t],
        L2["theme_ret5_rank"][t, j], L2["theme_ret21_rank"][t, j], L2["theme_rank_delta5"][t, j],
        L2["theme_ls_breadth"][t, j], L2["theme_dvz_mean"][t, j], float(L2["leader_fired_peer_coiled"][t, j]),
        L3["residual_alpha_63d"][t, j], L3["ddr20"][t, j], L3["fip63"][t, j], L3["dvz"][t, j],
        L3["dvz_5d_mean"][t, j], L3["tz"][t, j], L3["tz_5d_mean"][t, j], L3["ls"][t, j],
        L3["ls_5d_pos_days"][t, j], L3["kyle_inverse"][t, j], L3["last_sweep_adr"][t, j], L3["auction_close"][t, j],
        L4_feats["dist_ema21_adr"][t, j], L4_feats["dist_ema50_adr"][t, j], L4_feats["dist_sma200_adr"][t, j],
        L4_feats["ema50_slope_adr"][t, j], L4_feats["ema50_crosses_20d"][t, j], L4_feats["run_from_20d_high_adr"][t, j],
        L4_feats["coil3"][t, j], L4_feats["vdu_ratio"][t, j], L4_feats["rs63"][t, j], L4_feats["rsi2"][t, j],
    ]
    return np.array(vec, dtype=np.float32)


class WalkForwardEnsemble:
    """LightGBM (native NaN handling) + Ridge (train-fold median imputation & scaling) ensemble."""

    def __init__(self, lgb_model, ridge_model, med: np.ndarray, scale: np.ndarray):
        self.lgb_model = lgb_model
        self.ridge_model = ridge_model
        self.med = med
        self.scale = scale

    def _prep_ridge(self, X: np.ndarray) -> np.ndarray:
        X_imp = np.where(np.isfinite(X), X, self.med[None, :])
        return (X_imp - self.med[None, :]) / self.scale[None, :]

    def predict(self, X_eval: np.ndarray) -> np.ndarray:
        X_arr = np.asarray(X_eval, dtype=np.float32)
        if X_arr.ndim == 1:
            X_arr = X_arr.reshape(1, -1)
        p_lgb = self.lgb_model.predict(X_arr)
        p_ridge = self.ridge_model.predict(self._prep_ridge(X_arr))
        return 0.5 * p_lgb + 0.5 * p_ridge


class SimpleRidgeRanker:
    """Simple 3-factor linear ranker (`rs63`, `dvz`, `ddr20`) fit on the training fold only."""

    def __init__(self, ridge_model, col_indices: List[int], med: np.ndarray, scale: np.ndarray):
        self.ridge_model = ridge_model
        self.col_indices = col_indices
        self.med = med
        self.scale = scale

    def predict(self, X_eval: np.ndarray) -> np.ndarray:
        X_arr = np.asarray(X_eval, dtype=np.float32)
        if X_arr.ndim == 1:
            X_arr = X_arr.reshape(1, -1)
        X_sub = X_arr[:, self.col_indices]
        X_imp = np.where(np.isfinite(X_sub), X_sub, self.med[None, :])
        X_std = (X_imp - self.med[None, :]) / self.scale[None, :]
        return self.ridge_model.predict(X_std)


def _compute_train_quantiles(preds: np.ndarray) -> Dict[str, float]:
    v = preds[np.isfinite(preds)]
    if v.size < 10:
        return {"Q75": 0.0, "Q85": 0.0, "Q90": 0.0, "Q95": 0.0}
    q75, q85, q90, q95 = np.percentile(v, [75, 85, 90, 95])
    return {"Q75": float(q75), "Q85": float(q85), "Q90": float(q90), "Q95": float(q95)}


def fit_meta_models(train_events: list[dict], feat_names: list[str]) -> dict:
    """Fit walk-forward LightGBM + Ridge ensemble on purged training events and compute train-only quantiles."""
    models: Dict[str, Any] = {}
    top_imp: Dict[str, float] = {}

    for act in ACTIONS:
        rows_X, rows_y = [], []
        for ev in train_events:
            out = ev["outcomes"].get(act)
            if out is None:
                continue
            # Use unconditional signal_netR (non-fills = 0.0R) so E1/E3 are not flattered by fill-conditioning
            y_val = out.get("signal_netR", out.get("netR"))
            if y_val is None or not np.isfinite(y_val):
                continue
            feat_row = np.hstack([ev["features"], ev["arch_onehot"]])
            rows_X.append(feat_row)
            rows_y.append(float(y_val))

        if len(rows_X) < 40:
            continue

        X = np.array(rows_X, dtype=np.float32)
        y = np.array(rows_y, dtype=np.float32)

        # 1. LightGBM Regressor (native missing value routing: NaN stays NaN)
        lgb_model = lgb.LGBMRegressor(
            max_depth=3,
            num_leaves=7,
            min_child_samples=20,
            learning_rate=0.05,
            n_estimators=80,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=SEED,
            deterministic=True,
            force_row_wise=True,
            verbose=-1,
        )
        lgb_model.fit(X, y)

        # 2. Ridge Regressor with strictly training-fold median imputation & scaling
        with np.errstate(all="ignore"):
            med = np.nanmedian(X, axis=0)
            med = np.where(np.isfinite(med), med, 0.0).astype(np.float32)
            X_imp = np.where(np.isfinite(X), X, med[None, :])
            scale = np.std(X_imp, axis=0)
            scale = np.where(scale > 1e-6, scale, 1.0).astype(np.float32)
            X_std = (X_imp - med[None, :]) / scale[None, :]

        ridge_model = Ridge(alpha=100.0)
        ridge_model.fit(X_std, y)

        ens = WalkForwardEnsemble(lgb_model, ridge_model, med, scale)
        train_preds = ens.predict(X)
        models[act] = dict(
            ensemble=ens,
            train_quantiles=_compute_train_quantiles(train_preds),
        )

        imp = lgb_model.feature_importances_
        if len(imp) == len(feat_names):
            for fn, v in zip(feat_names, imp):
                top_imp[fn] = top_imp.get(fn, 0.0) + float(v)

    # Fit Simple 3-Factor Baseline Ranker on E2_X5 training events
    simple_cols = [feat_names.index(c) for c in SIMPLE_BASELINE_FEATURES if c in feat_names]
    rows_X_e2, rows_y_e2 = [], []
    for ev in train_events:
        out = ev["outcomes"].get("E2_X5")
        if out is not None and out.get("filled", True) and np.isfinite(out["netR"]):
            rows_X_e2.append(np.hstack([ev["features"], ev["arch_onehot"]]))
            rows_y_e2.append(float(out["netR"]))

    if len(rows_X_e2) >= 40 and simple_cols:
        X_e2 = np.array(rows_X_e2, dtype=np.float32)
        y_e2 = np.array(rows_y_e2, dtype=np.float32)
        X_sub = X_e2[:, simple_cols]
        with np.errstate(all="ignore"):
            s_med = np.nanmedian(X_sub, axis=0)
            s_med = np.where(np.isfinite(s_med), s_med, 0.0).astype(np.float32)
            X_sub_imp = np.where(np.isfinite(X_sub), X_sub, s_med[None, :])
            s_scale = np.std(X_sub_imp, axis=0)
            s_scale = np.where(s_scale > 1e-6, s_scale, 1.0).astype(np.float32)
            X_sub_std = (X_sub_imp - s_med[None, :]) / s_scale[None, :]
        s_ridge = Ridge(alpha=50.0)
        s_ridge.fit(X_sub_std, y_e2)
        s_ranker = SimpleRidgeRanker(s_ridge, simple_cols, s_med, s_scale)
        s_preds = s_ranker.predict(X_e2)
        models["SIMPLE_BASELINE"] = dict(
            ensemble=s_ranker,
            train_quantiles=_compute_train_quantiles(s_preds),
        )

    # Compute training-fold quantiles for routed tracks on training events
    if "E2_X5" in models and "E2_X6" in models and len(rows_X_e2) >= 40:
        X_all_tr = np.array([np.hstack([ev["features"], ev["arch_onehot"]]) for ev in train_events], dtype=np.float32)
        p_e2x5 = models["E2_X5"]["ensemble"].predict(X_all_tr)
        p_e2x6 = models["E2_X6"]["ensemble"].predict(X_all_tr)
        routed_e2_tr = np.maximum(p_e2x5, p_e2x6)
        models["ROUTED_EXIT_E2_QUANTILES"] = _compute_train_quantiles(routed_e2_tr)

        avail_acts = [a for a in ACTIONS if a in models]
        all4_tr = np.column_stack([models[a]["ensemble"].predict(X_all_tr) for a in avail_acts]).max(axis=1)
        models["ROUTED_ALL4_QUANTILES"] = _compute_train_quantiles(all4_tr)

    sorted_imp = sorted(top_imp.items(), key=lambda x: x[1], reverse=True)[:15]
    models["top_importances"] = dict(sorted_imp)
    return models


# ====================================================================== Matched Random Control Pool
def build_matched_random_controls(
    test_sessions: List[int],
    D: dict,
    F: dict,
    stop_tight: np.ndarray,
    stop_wide: np.ndarray,
    tier_arr: np.ndarray,
    candidate_mask: np.ndarray,
    seed: int = SEED,
) -> dict:
    """Sample CTRL_PER_CELL random liquid non-candidate stock-days per (test_session, tier) and score E2_X5."""
    T, N = D["c"].shape
    rng = np.random.default_rng(seed)

    Ssum_r = np.zeros((T, 3), dtype=float)
    Csum_r = np.zeros((T, 3), dtype=float)
    Ssum_adr = np.zeros((T, 3), dtype=float)

    eligible = F["liq"] & ~F["locked"] & ~F["fwd_adj"] & np.isfinite(F["adr"]) & (F["adr"] > 0) & ~candidate_mask

    for t in test_sessions:
        if t + 1 >= T:
            continue
        for ti in range(3):
            cand_j = np.flatnonzero(eligible[t] & (tier_arr[t] == ti))
            if cand_j.size == 0:
                continue
            pick_j = cand_j if cand_j.size <= CTRL_PER_CELL else rng.choice(cand_j, size=CTRL_PER_CELL, replace=False)
            for j in pick_j:
                out = resolve_all_actions_for_event(t, int(j), D, F, stop_tight, stop_wide, ti)
                e2 = out.get("E2_X5")
                if e2 is not None and e2.get("filled", True) and np.isfinite(e2["netR"]):
                    Ssum_r[t, ti] += float(e2["netR"])
                    Ssum_adr[t, ti] += float(e2["net_adr"])
                    Csum_r[t, ti] += 1.0

    return dict(Ssum_r=Ssum_r, Csum=Csum_r, Ssum_adr=Ssum_adr)


# ====================================================================== Walk-Forward Evaluation Engine
def run_walk_forward_study(
    events: list[dict],
    t_start: int,
    t_end: int,
    regime_series: np.ndarray,
    ctrl_pool: Optional[dict] = None,
    exclude_auction: bool = False,
) -> dict:
    """Walk-forward expanding window evaluation with train-only quantiles and fixed vs routed comparison."""
    filtered_events = [ev for ev in events if not (exclude_auction and ev.get("auction_close", False))]

    by_session: Dict[int, List[dict]] = {}
    for ev in filtered_events:
        by_session.setdefault(ev["t"], []).append(ev)

    signal_sessions = sorted(by_session.keys())
    if not signal_sessions:
        return {}

    test_sessions = [t for t in signal_sessions if t >= t_start + WALK_FORWARD_START]
    scored_records = []
    current_models: Dict[str, Any] = {}
    last_train_t = -1

    arch_names = [f"arch_{a}" for a in ARCHETYPES]
    all_col_names = FEATURE_NAMES + arch_names

    for t_test in test_sessions:
        train_cutoff = t_test - PURGE_GAP - 1
        if (train_cutoff - last_train_t >= REFIT_STEP) or not current_models:
            train_events = [ev for ev in filtered_events if ev["t"] <= train_cutoff]
            if len(train_events) >= 60:
                current_models = fit_meta_models(train_events, all_col_names)
                last_train_t = train_cutoff

        if not current_models or "E2_X5" not in current_models:
            continue

        day_events = by_session.get(t_test, [])
        for ev in day_events:
            out_map = ev["outcomes"]
            if "E2_X5" not in out_map or "E2_X6" not in out_map:
                continue

            feat_row = np.hstack([ev["features"], ev["arch_onehot"]]).reshape(1, -1)

            action_preds = {}
            for act in ACTIONS:
                if act in current_models:
                    action_preds[act] = float(current_models[act]["ensemble"].predict(feat_row)[0])
                else:
                    action_preds[act] = -999.0

            # 1. Fixed E2_X5 (chosen in advance)
            pred_e2x5 = action_preds["E2_X5"]
            q_e2x5 = current_models["E2_X5"]["train_quantiles"]

            # 2. Fixed E2_X6 (chosen in advance)
            pred_e2x6 = action_preds["E2_X6"]
            q_e2x6 = current_models.get("E2_X6", {}).get("train_quantiles", q_e2x5)

            # 3. Walk-Forward Exit Router (between 100%-fillable E2_X5 and E2_X6, chosen from train models only)
            routed_e2_act = "E2_X5" if pred_e2x5 >= pred_e2x6 else "E2_X6"
            routed_e2_pred = max(pred_e2x5, pred_e2x6)
            q_routed_e2 = current_models.get("ROUTED_EXIT_E2_QUANTILES", q_e2x5)

            # 4. Walk-Forward 4-Action Router (chosen from train models fit on unconditional signal_netR)
            routed_all4_act = max(ACTIONS, key=lambda a: action_preds[a])
            routed_all4_pred = action_preds[routed_all4_act]
            q_routed_all4 = current_models.get("ROUTED_ALL4_QUANTILES", q_e2x5)

            # 5. Simple 3-Factor Baseline Ranker on E2_X5
            if "SIMPLE_BASELINE" in current_models:
                simple_pred = float(current_models["SIMPLE_BASELINE"]["ensemble"].predict(feat_row)[0])
                q_simple = current_models["SIMPLE_BASELINE"]["train_quantiles"]
            else:
                simple_pred = float(ev["features"][FEATURE_NAMES.index("rs63")])
                q_simple = {"Q75": 75.0, "Q85": 85.0, "Q90": 90.0, "Q95": 95.0}

            res_e2x5 = out_map["E2_X5"]
            res_e2x6 = out_map["E2_X6"]
            res_routed_e2 = out_map[routed_e2_act]
            res_routed_all4 = out_map.get(routed_all4_act, dict(filled=False, signal_netR=0.0, signal_net_adr=0.0, netR=np.nan, net_adr=np.nan))
            res_e2x5_wide = out_map.get("E2_X5_WIDE")
            res_e2x6_wide = out_map.get("E2_X6_WIDE")

            scored_records.append(dict(
                t=int(t_test),
                j=int(ev["j"]),
                archetype=ev["archetype"],
                regime=str(regime_series[t_test]),
                tier_idx=int(ev["tier_idx"]),
                auction_close=bool(ev.get("auction_close", False)),
                stop_wide_adr=float(ev.get("stop_wide_adr", np.nan)),
                stop_tight_adr=float(ev.get("stop_tight_adr", np.nan)),
                # Fixed E2_X5
                pred_e2x5=pred_e2x5,
                e2x5_netR=float(res_e2x5["netR"]),
                e2x5_grossR=float(res_e2x5["grossR"]),
                e2x5_net_adr=float(res_e2x5["net_adr"]),
                e2x5_q75=bool(pred_e2x5 >= q_e2x5["Q75"]),
                e2x5_q85=bool(pred_e2x5 >= q_e2x5["Q85"]),
                e2x5_q90=bool(pred_e2x5 >= q_e2x5["Q90"]),
                e2x5_q95=bool(pred_e2x5 >= q_e2x5["Q95"]),
                # Fixed E2_X6
                pred_e2x6=pred_e2x6,
                e2x6_netR=float(res_e2x6["netR"]),
                e2x6_net_adr=float(res_e2x6["net_adr"]),
                e2x6_q75=bool(pred_e2x6 >= q_e2x6["Q75"]),
                e2x6_q85=bool(pred_e2x6 >= q_e2x6["Q85"]),
                e2x6_q90=bool(pred_e2x6 >= q_e2x6["Q90"]),
                e2x6_q95=bool(pred_e2x6 >= q_e2x6["Q95"]),
                # Routed Exit E2 (E2_X5 vs E2_X6)
                routed_e2_action=routed_e2_act,
                routed_e2_pred=routed_e2_pred,
                routed_e2_netR=float(res_routed_e2["netR"]),
                routed_e2_grossR=float(res_routed_e2["grossR"]),
                routed_e2_net_adr=float(res_routed_e2["net_adr"]),
                routed_e2_q75=bool(routed_e2_pred >= q_routed_e2["Q75"]),
                routed_e2_q85=bool(routed_e2_pred >= q_routed_e2["Q85"]),
                routed_e2_q90=bool(routed_e2_pred >= q_routed_e2["Q90"]),
                routed_e2_q95=bool(routed_e2_pred >= q_routed_e2["Q95"]),
                # Routed All-4 Actions (E1_X5, E2_X5, E2_X6, E3_X4)
                routed_all4_action=routed_all4_act,
                routed_all4_pred=routed_all4_pred,
                routed_all4_filled=bool(res_routed_all4.get("filled", False)),
                routed_all4_signal_netR=float(res_routed_all4.get("signal_netR", 0.0)),
                routed_all4_signal_net_adr=float(res_routed_all4.get("signal_net_adr", 0.0)),
                routed_all4_filled_netR=float(res_routed_all4.get("netR", np.nan)),
                routed_all4_q75=bool(routed_all4_pred >= q_routed_all4["Q75"]),
                routed_all4_q85=bool(routed_all4_pred >= q_routed_all4["Q85"]),
                routed_all4_q90=bool(routed_all4_pred >= q_routed_all4["Q90"]),
                routed_all4_q95=bool(routed_all4_pred >= q_routed_all4["Q95"]),
                # Simple Baseline Ranker (evaluated on Fixed E2_X5)
                simple_pred=simple_pred,
                simple_q75=bool(simple_pred >= q_simple["Q75"]),
                simple_q85=bool(simple_pred >= q_simple["Q85"]),
                simple_q90=bool(simple_pred >= q_simple["Q90"]),
                simple_q95=bool(simple_pred >= q_simple["Q95"]),
                # Stop-width dial comparisons on identical events
                e2x5_wide_netR=float(res_e2x5_wide["netR"]) if res_e2x5_wide else np.nan,
                e2x5_wide_net_adr=float(res_e2x5_wide["net_adr"]) if res_e2x5_wide else np.nan,
                e2x6_wide_netR=float(res_e2x6_wide["netR"]) if res_e2x6_wide else np.nan,
                e2x6_wide_net_adr=float(res_e2x6_wide["net_adr"]) if res_e2x6_wide else np.nan,
                # Legacy aliases for unit test compatibility
                chosen_action=routed_e2_act,
                pred_netR=pred_e2x5,
                actual_netR=float(res_e2x5["netR"]),
                actual_grossR=float(res_e2x5["grossR"]),
                flawed_netR=float(res_e2x5_wide["netR"]) if res_e2x5_wide else np.nan,
            ))

    return evaluate_sniper_tiers(
        scored_records,
        current_models.get("top_importances", {}),
        ctrl_pool=ctrl_pool,
    )


# ====================================================================== Two-Way Clustered Statistics & Tier Evaluation
def _two_way_ci(values: np.ndarray, dates: np.ndarray, stocks: np.ndarray, seed: int = SEED) -> dict:
    """Compute wider of date-clustered and stock-clustered 95% bootstrap CI and two-sided p-value."""
    ok = np.isfinite(values)
    v, d, s = values[ok], dates[ok], stocks[ok]
    if v.size < 5 or np.unique(d).size < 3:
        m = float(np.mean(v)) if v.size else 0.0
        return dict(mean=m, ci95=[m, m], p=1.0, oneway={})
    res = PP.two_way(v, d, s, seed=seed)
    if res is None or res[1] is None:
        m = float(np.mean(v))
        return dict(mean=m, ci95=[m, m], p=1.0, oneway={})
    mean, lo, hi, p, oneway = res
    return dict(
        mean=float(np.round(mean, 4)),
        ci95=[float(np.round(lo, 4)), float(np.round(hi, 4))],
        p=float(np.round(p, 5)) if p is not None else 1.0,
        oneway=oneway,
    )


def _cell_verdict(
    n: int,
    sessions: int,
    ci_lo: float,
    h1_mean: float,
    h2_mean: float,
    adr_ci_lo: float,
    lift_ci_lo: Optional[float],
    q: Optional[float],
) -> str:
    if n < MIN_N or sessions < MIN_SESSIONS:
        return "UNDERPOWERED"
    halves_ok = (h1_mean is not None and np.isfinite(h1_mean) and h1_mean > 0) and (
        h2_mean is not None and np.isfinite(h2_mean) and h2_mean > 0
    )
    lift_ok = lift_ci_lo is not None and lift_ci_lo > 0
    if ci_lo > 0 and halves_ok and adr_ci_lo > 0 and lift_ok and (q is not None and q <= Q_MAX):
        return "PROMISING"
    if lift_ok:
        return "LIFT ONLY"
    return "NO EDGE SEEN"


def _evaluate_track_subset(
    tdf: pd.DataFrame,
    r_col: str,
    adr_col: str,
    act_col: str,
    ctrl_pool: Optional[dict],
    seed_offset: int = 0,
) -> dict:
    if len(tdf) == 0:
        return {}
    valid = tdf[np.isfinite(tdf[r_col]) & np.isfinite(tdf[adr_col])]
    if len(valid) == 0:
        return {}

    net_r = valid[r_col].to_numpy(dtype=float)
    net_adr = valid[adr_col].to_numpy(dtype=float)
    tt = valid["t"].to_numpy(dtype=int)
    jj = valid["j"].to_numpy(dtype=int)
    tiers_ev = valid["tier_idx"].to_numpy(dtype=int)
    sessions = sorted(np.unique(tt).tolist())

    stat_r = _two_way_ci(net_r, tt, jj, seed=SEED + seed_offset)
    stat_adr = _two_way_ci(net_adr, tt, jj, seed=SEED + seed_offset + 11)

    wins = net_r > 0
    p_1r = net_r >= 1.0
    pos_sum = net_r[net_r > 0].sum()
    neg_sum = np.abs(net_r[net_r < 0].sum())
    profit_factor = float(pos_sum / neg_sum) if neg_sum > 1e-6 else 999.0

    t_mid = (sessions[0] + sessions[-1]) / 2.0
    h1_mask = tt <= t_mid
    h2_mask = tt > t_mid
    h1_r = float(np.round(net_r[h1_mask].mean(), 4)) if h1_mask.any() else np.nan
    h2_r = float(np.round(net_r[h2_mask].mean(), 4)) if h2_mask.any() else np.nan
    h1_adr = float(np.round(net_adr[h1_mask].mean(), 4)) if h1_mask.any() else np.nan
    h2_adr = float(np.round(net_adr[h2_mask].mean(), 4)) if h2_mask.any() else np.nan

    # Matched random control comparison (same session and liquidity tier)
    ctrl_stat = {}
    if ctrl_pool is not None:
        cm_r = SC.paired_control(tt, tiers_ev, ctrl_pool["Ssum_r"], ctrl_pool["Csum"])
        cm_adr = SC.paired_control(tt, tiers_ev, ctrl_pool["Ssum_adr"], ctrl_pool["Csum"])
        have = np.isfinite(cm_r) & np.isfinite(cm_adr)
        if have.sum() >= 5:
            diff_r = net_r[have] - cm_r[have]
            diff_adr = net_adr[have] - cm_adr[have]
            lift_r_stat = _two_way_ci(diff_r, tt[have], jj[have], seed=SEED + seed_offset + 23)
            lift_adr_stat = _two_way_ci(diff_adr, tt[have], jj[have], seed=SEED + seed_offset + 29)
            ctrl_stat = dict(
                n_paired=int(have.sum()),
                control_mean_netR=float(np.round(cm_r[have].mean(), 4)),
                control_mean_net_adr=float(np.round(cm_adr[have].mean(), 4)),
                lift_netR=lift_r_stat["mean"],
                lift_ci95_netR=lift_r_stat["ci95"],
                lift_p_netR=lift_r_stat["p"],
                lift_net_adr=lift_adr_stat["mean"],
                lift_ci95_net_adr=lift_adr_stat["ci95"],
            )

    reg_breakdown = {}
    for reg in ["FLUSH", "STRIKE", "RECOVERY", "NORMAL"]:
        sub = valid[valid["regime"] == reg]
        if len(sub) > 0:
            reg_breakdown[reg] = dict(
                n=int(len(sub)),
                mean_netR=float(np.round(sub[r_col].mean(), 4)),
                mean_net_adr=float(np.round(sub[adr_col].mean(), 4)),
                win_rate=float(np.round((sub[r_col] > 0).mean() * 100.0, 2)),
            )

    act_breakdown = {}
    if act_col in valid.columns:
        for act in sorted(valid[act_col].unique()):
            sub = valid[valid[act_col] == act]
            if len(sub) > 0:
                act_breakdown[str(act)] = dict(
                    n=int(len(sub)),
                    share_pct=float(np.round(len(sub) / len(valid) * 100.0, 1)),
                    mean_netR=float(np.round(sub[r_col].mean(), 4)),
                    mean_net_adr=float(np.round(sub[adr_col].mean(), 4)),
                    win_rate=float(np.round((sub[r_col] > 0).mean() * 100.0, 2)),
                )

    arch_breakdown = {}
    for arch in ARCHETYPES:
        sub = valid[valid["archetype"] == arch]
        if len(sub) > 0:
            arch_breakdown[arch] = dict(
                n=int(len(sub)),
                mean_netR=float(np.round(sub[r_col].mean(), 4)),
                mean_net_adr=float(np.round(sub[adr_col].mean(), 4)),
                win_rate=float(np.round((sub[r_col] > 0).mean() * 100.0, 2)),
            )

    out = dict(
        n=int(len(valid)),
        sessions=int(len(sessions)),
        trades_per_day=float(np.round(len(valid) / max(1, len(sessions)), 2)),
        win_rate_pct=float(np.round(wins.mean() * 100.0, 2)),
        p_ge_1r_pct=float(np.round(p_1r.mean() * 100.0, 2)),
        mean_netR=stat_r["mean"],
        ci95_netR=stat_r["ci95"],
        ci95_netR_oneway=stat_r["oneway"],
        p_netR=stat_r["p"],
        median_netR=float(np.round(np.median(net_r), 4)),
        total_netR=float(np.round(net_r.sum(), 2)),
        mean_net_adr=stat_adr["mean"],
        ci95_net_adr=stat_adr["ci95"],
        total_net_adr=float(np.round(net_adr.sum(), 2)),
        profit_factor=float(np.round(profit_factor, 2)),
        half1_mean_netR=h1_r,
        half2_mean_netR=h2_r,
        half1_mean_net_adr=h1_adr,
        half2_mean_net_adr=h2_adr,
        matched_control=ctrl_stat,
        by_regime=reg_breakdown,
        by_action=act_breakdown,
        by_archetype=arch_breakdown,
    )
    return out


def evaluate_sniper_tiers(
    scored_records: list[dict],
    top_importances: dict,
    ctrl_pool: Optional[dict] = None,
) -> dict:
    """Evaluate Fixed Mode (E2_X5), Walk-Forward Routed Exit Mode, All-4 Router, and Simple Baseline using train-only quantiles."""
    if not scored_records:
        return {}

    df = pd.DataFrame(scored_records)
    tt_all = df["t"].to_numpy(dtype=int)
    jj_all = df["j"].to_numpy(dtype=int)

    # 1. Stop-width dial comparison (Note #1: wide vs tight stop on identical E2_X5 and E2_X6 trades, R & ADR units)
    stop_dial = {
        "wide_stop_distance_adr_dist": summarize_stop_distance_adr(df["stop_wide_adr"].to_numpy(dtype=float)),
        "tight_stop_distance_adr_dist": summarize_stop_distance_adr(df["stop_tight_adr"].to_numpy(dtype=float)),
    }
    for mode_key, t_r, t_adr, w_r, w_adr in [
        ("E2_X5", "e2x5_netR", "e2x5_net_adr", "e2x5_wide_netR", "e2x5_wide_net_adr"),
        ("E2_X6", "e2x6_netR", "e2x6_net_adr", "e2x6_wide_netR", "e2x6_wide_net_adr"),
    ]:
        sub = df[np.isfinite(df[t_r]) & np.isfinite(df[w_r]) & np.isfinite(df[t_adr]) & np.isfinite(df[w_adr])]
        if len(sub) > 0:
            diff_r = (sub[t_r] - sub[w_r]).to_numpy(dtype=float)
            diff_adr = (sub[t_adr] - sub[w_adr]).to_numpy(dtype=float)
            st_diff_r = _two_way_ci(diff_r, sub["t"].to_numpy(dtype=int), sub["j"].to_numpy(dtype=int), seed=SEED + 501)
            st_diff_adr = _two_way_ci(diff_adr, sub["t"].to_numpy(dtype=int), sub["j"].to_numpy(dtype=int), seed=SEED + 509)
            stop_dial[mode_key] = dict(
                n_paired=int(len(sub)),
                wide_mean_netR=float(np.round(sub[w_r].mean(), 4)),
                tight_mean_netR=float(np.round(sub[t_r].mean(), 4)),
                tight_minus_wide_netR=st_diff_r["mean"],
                tight_minus_wide_ci95_netR=st_diff_r["ci95"],
                wide_mean_net_adr=float(np.round(sub[w_adr].mean(), 4)),
                tight_mean_net_adr=float(np.round(sub[t_adr].mean(), 4)),
                tight_minus_wide_net_adr=st_diff_adr["mean"],
                tight_minus_wide_ci95_net_adr=st_diff_adr["ci95"],
                wide_win_rate_pct=float(np.round((sub[w_r] > 0).mean() * 100.0, 2)),
                tight_win_rate_pct=float(np.round((sub[t_r] > 0).mean() * 100.0, 2)),
            )

    # Legacy alias for existing unit test compatibility
    e2x5_dial = stop_dial.get("E2_X5", {})
    stop_comparison_compat = {
        "n_evaluated": e2x5_dial.get("n_evaluated", e2x5_dial.get("n_paired", 0)),
        "flawed_mean_netR": e2x5_dial.get("wide_mean_netR", 0.0),
        "structural_mean_netR": e2x5_dial.get("tight_mean_netR", 0.0),
        "netR_lift_from_stop_fix": e2x5_dial.get("tight_minus_wide_netR", 0.0),
        "flawed_win_rate": e2x5_dial.get("wide_win_rate_pct", 0.0),
        "structural_win_rate": e2x5_dial.get("tight_win_rate_pct", 0.0),
    }

    # 2. Evaluate Tracks across Train-Only Quantile Tiers
    tier_defs = [
        ("ALL_UNFILTERED", None),
        ("POLYMORPHIC_AI_Q75", "q75"),
        ("POLYMORPHIC_AI_Q85_SELECT", "q85"),
        ("POLYMORPHIC_AI_Q90_SNIPER", "q90"),
        ("POLYMORPHIC_AI_Q95_ULTRA", "q95"),
    ]

    tracks_out: Dict[str, Dict[str, dict]] = {
        "FIXED_E2_X5": {},
        "FIXED_E2_X6": {},
        "ROUTED_EXIT_E2": {},
        "ROUTED_ALL4_SIGNAL": {},
        "SIMPLE_BASELINE_E2_X5": {},
    }

    df["fixed_e2x5_act"] = "E2_X5"
    df["fixed_e2x6_act"] = "E2_X6"

    track_specs = [
        ("FIXED_E2_X5", "e2x5", "e2x5_netR", "e2x5_net_adr", "fixed_e2x5_act", 100),
        ("FIXED_E2_X6", "e2x6", "e2x6_netR", "e2x6_net_adr", "fixed_e2x6_act", 200),
        ("ROUTED_EXIT_E2", "routed_e2", "routed_e2_netR", "routed_e2_net_adr", "routed_e2_action", 300),
        ("ROUTED_ALL4_SIGNAL", "routed_all4", "routed_all4_signal_netR", "routed_all4_signal_net_adr", "routed_all4_action", 400),
        ("SIMPLE_BASELINE_E2_X5", "simple", "e2x5_netR", "e2x5_net_adr", "fixed_e2x5_act", 500),
    ]

    for tr_name, prefix, r_col, adr_col, act_col, s_off in track_specs:
        for idx, (t_label, q_suffix) in enumerate(tier_defs):
            sub_df = df if q_suffix is None else df[df[f"{prefix}_{q_suffix}"]]
            res_blk = _evaluate_track_subset(sub_df, r_col, adr_col, act_col, ctrl_pool, seed_offset=s_off + idx * 17)
            if tr_name == "ROUTED_ALL4_SIGNAL" and len(sub_df) > 0:
                filled_sub = sub_df[sub_df["routed_all4_filled"] & np.isfinite(sub_df["routed_all4_filled_netR"])]
                res_blk["fill_rate_pct"] = float(np.round(len(filled_sub) / len(sub_df) * 100.0, 2))
                res_blk["filled_mean_netR"] = float(np.round(filled_sub["routed_all4_filled_netR"].mean(), 4)) if len(filled_sub) else np.nan
            tracks_out[tr_name][t_label] = res_blk

    # 3. Apply Benjamini-Hochberg FDR across the 10 primary verdict cells (FIXED_E2_X5 & ROUTED_EXIT_E2 x 5 tiers)
    verdict_pairs = []
    p_vals = []
    for tr_name in ("FIXED_E2_X5", "ROUTED_EXIT_E2"):
        for t_label, _ in tier_defs:
            blk = tracks_out[tr_name].get(t_label, {})
            if blk:
                verdict_pairs.append((tr_name, t_label))
                p_vals.append(blk.get("p_netR", 1.0))

    q_vals = SC.bh_qvalues(p_vals) if p_vals else []
    for (tr_name, t_label), q_v in zip(verdict_pairs, q_vals):
        blk = tracks_out[tr_name][t_label]
        blk["bh_q"] = float(np.round(q_v, 5)) if q_v is not None else 1.0
        lift_ci = blk.get("matched_control", {}).get("lift_ci95_netR", [None, None])
        blk["verdict"] = _cell_verdict(
            n=blk.get("n", 0),
            sessions=blk.get("sessions", 0),
            ci_lo=blk.get("ci95_netR", [-1.0, -1.0])[0],
            h1_mean=blk.get("half1_mean_netR", -1.0),
            h2_mean=blk.get("half2_mean_netR", -1.0),
            adr_ci_lo=blk.get("ci95_net_adr", [-1.0, -1.0])[0],
            lift_ci_lo=lift_ci[0],
            q=blk["bh_q"],
        )

    # 4. Walk-Forward Routing Attribution vs Fixed Mode E2_X5 (Note #3 requirement)
    routing_attribution = {}
    for t_label, q_suffix in tier_defs:
        sub_df = df if q_suffix is None else df[df[f"e2x5_{q_suffix}"]]
        if len(sub_df) == 0:
            continue
        tt_s = sub_df["t"].to_numpy(dtype=int)
        jj_s = sub_df["j"].to_numpy(dtype=int)

        fixed_r = sub_df["e2x5_netR"].to_numpy(dtype=float)
        routed_e2_r = sub_df["routed_e2_netR"].to_numpy(dtype=float)
        routed_all4_r = sub_df["routed_all4_signal_netR"].to_numpy(dtype=float)

        delta_e2 = routed_e2_r - fixed_r
        delta_all4 = routed_all4_r - fixed_r

        st_d_e2 = _two_way_ci(delta_e2, tt_s, jj_s, seed=SEED + 701)
        st_d_all4 = _two_way_ci(delta_all4, tt_s, jj_s, seed=SEED + 719)

        tot_fixed = float(fixed_r.sum())
        tot_routed_e2 = float(routed_e2_r.sum())
        tot_routed_all4 = float(routed_all4_r.sum())

        routing_attribution[t_label] = dict(
            n_events=int(len(sub_df)),
            fixed_e2x5_mean_netR=float(np.round(fixed_r.mean(), 4)),
            fixed_e2x5_total_netR=float(np.round(tot_fixed, 2)),
            routed_exit_e2_mean_netR=float(np.round(routed_e2_r.mean(), 4)),
            routed_exit_e2_total_netR=float(np.round(tot_routed_e2, 2)),
            routing_delta_e2_mean_netR=st_d_e2["mean"],
            routing_delta_e2_ci95=st_d_e2["ci95"],
            routing_pnl_delta_e2_total_R=float(np.round(tot_routed_e2 - tot_fixed, 2)),
            routed_all4_signal_mean_netR=float(np.round(routed_all4_r.mean(), 4)),
            routed_all4_signal_total_netR=float(np.round(tot_routed_all4, 2)),
            routing_delta_all4_mean_netR=st_d_all4["mean"],
            routing_delta_all4_ci95=st_d_all4["ci95"],
            routing_pnl_delta_all4_total_R=float(np.round(tot_routed_all4 - tot_fixed, 2)),
            pct_switched_from_e2x5_in_e2_router=float(np.round((sub_df["routed_e2_action"] != "E2_X5").mean() * 100.0, 1)),
            pct_switched_from_e2x5_in_all4_router=float(np.round((sub_df["routed_all4_action"] != "E2_X5").mean() * 100.0, 1)),
        )

    # 5. AI Ranker vs Simple 3-Factor Baseline Ranker on Fixed E2_X5 (Note #5 requirement)
    vs_simple_baseline = {}
    for t_label, _ in tier_defs:
        ai_blk = tracks_out["FIXED_E2_X5"].get(t_label, {})
        sm_blk = tracks_out["SIMPLE_BASELINE_E2_X5"].get(t_label, {})
        if ai_blk and sm_blk:
            vs_simple_baseline[t_label] = dict(
                ai_n=ai_blk["n"],
                ai_mean_netR=ai_blk["mean_netR"],
                ai_ci95_netR=ai_blk["ci95_netR"],
                ai_mean_net_adr=ai_blk["mean_net_adr"],
                simple_n=sm_blk["n"],
                simple_mean_netR=sm_blk["mean_netR"],
                simple_ci95_netR=sm_blk["ci95_netR"],
                simple_mean_net_adr=sm_blk["mean_net_adr"],
                ai_minus_simple_netR=float(np.round(ai_blk["mean_netR"] - sm_blk["mean_netR"], 4)),
                ai_minus_simple_net_adr=float(np.round(ai_blk["mean_net_adr"] - sm_blk["mean_net_adr"], 4)),
            )

    return dict(
        stop_dial_analysis=stop_dial,
        stop_bug_demonstration=stop_comparison_compat,
        tiers=tracks_out["FIXED_E2_X5"],  # primary track is Fixed E2_X5 (train-only quantiles)
        tracks=tracks_out,
        routing_vs_fixed_e2x5=routing_attribution,
        ai_vs_simple_ranker=vs_simple_baseline,
        top_15_features=top_importances,
    )


# ====================================================================== Data Loader
def load_bars_with_last(upto: str, n_sessions: int, progress: bool = True) -> dict:
    """Load bars and extract standard price/volume fields PLUS `last` (LAST_PRICE from raw bhavcopy)."""
    import bhav_store as BS
    ss = BS.sessions(upto=upto)[-n_sessions:]
    dates = [d for d, _ in ss]
    per = []
    symset = set()
    t0 = time.time()
    for i, (d, p) in enumerate(ss):
        best = {}
        for r in BS.rows(p):
            k = SC.SER_RANK.get(r["ser"])
            if k is None or r["c"] is None or r["h"] is None or r["l"] is None:
                continue
            b = best.get(r["sym"])
            if b is None or k < SC.SER_RANK[b["ser"]]:
                best[r["sym"]] = r
        per.append(best)
        symset.update(s for s, r in best.items() if r["ser"] == "EQ")
        if progress and (i + 1) % 100 == 0:
            print(f"  bhav {i + 1}/{len(ss)}  {time.time() - t0:.0f}s", flush=True)
    syms = sorted(symset)
    sx = {s: k for k, s in enumerate(syms)}
    T, N = len(dates), len(syms)
    D = {k: np.full((T, N), np.nan) for k in ("o", "h", "l", "c", "prev", "v", "turn", "avg", "trades", "dq", "last")}
    ser = np.zeros((T, N), dtype=np.int8)
    for t, best in enumerate(per):
        for s, r in best.items():
            j = sx.get(s)
            if j is None:
                continue
            for k, key in (
                ("o", "o"), ("h", "h"), ("l", "l"), ("c", "c"), ("prev", "prev"),
                ("v", "v"), ("turn", "turn"), ("avg", "avg"), ("trades", "trades"),
                ("dq", "dq"), ("last", "last"),
            ):
                x = r.get(key)
                if x is not None:
                    D[k][t, j] = x
            ser[t, j] = 1 if r["ser"] == "EQ" else 2
    D.update(dates=dates, syms=np.array(syms, dtype=object), ser=ser)
    return D


# ====================================================================== Main Study Runner
def run_study(
    upto: str = UPTO,
    window: int = WINDOW,
    warmup: int = WARMUP,
    prereg_path: Path = PREREG_PATH,
    progress: bool = True,
) -> dict:
    """Run pre-registered walk-forward Polymorphic AI study on real bhavcopy."""
    prereg = load_prereg(prereg_path)
    t0 = time.time()
    n_sessions = window + warmup
    if progress:
        print(f"Verified prereg sha256={prereg['protocol_sha256'][:16]}... Loading {n_sessions} sessions up to {upto}...", flush=True)

    D = load_bars_with_last(upto, n_sessions, progress=progress)
    dates, syms = D["dates"], D["syms"]
    T, N = D["c"].shape
    auction_close = compute_auction_close_mask(dates, syms, D)
    D["auction_close"] = auction_close

    # Verify F&O closing-auction break directly on loaded bhavcopy
    fno_mask = load_fno_mask(syms)
    pre_dates = np.array([("2026-07-01" <= str(d)[:10] < AUCTION_SWITCH) for d in dates], dtype=bool)
    post_dates = np.array([str(d)[:10] >= AUCTION_SWITCH for d in dates], dtype=bool)
    eq_close_last = np.isfinite(D["c"]) & np.isfinite(D["last"]) & (np.abs(D["c"] - D["last"]) < 1e-4)
    valid_px = np.isfinite(D["c"]) & np.isfinite(D["last"])

    def _share_eq(d_mask, s_mask):
        sub_v = valid_px[np.ix_(d_mask, s_mask)]
        sub_e = eq_close_last[np.ix_(d_mask, s_mask)]
        return float(np.round(sub_e.sum() / max(1, sub_v.sum()) * 100.0, 2))

    auction_audit = dict(
        switch_date=AUCTION_SWITCH,
        n_fno_symbols_in_panel=int(fno_mask.sum()),
        fno_close_eq_last_pre_switch_pct=_share_eq(pre_dates, fno_mask),
        fno_close_eq_last_post_switch_pct=_share_eq(post_dates, fno_mask),
        cash_close_eq_last_pre_switch_pct=_share_eq(pre_dates, ~fno_mask),
        cash_close_eq_last_post_switch_pct=_share_eq(post_dates, ~fno_mask),
        total_auction_close_stock_days=int(auction_close.sum()),
    )

    regime, chop, idx_below200, notetf = SC.load_regime(upto, dates, syms)
    D["notetf"] = notetf
    react, bm, _ = SC.load_calendars(dates, syms)
    lord, lidx, _ = SC.load_ipo(dates, syms)
    date_ord = np.array([dt.date.fromisoformat(d).toordinal() for d in dates])
    groups, g_status = SC.load_groups(syms)

    ext = dict(
        regime=regime, chop=chop, idx_below200=idx_below200,
        react=react, bm_ahead=bm, listing_ord=lord, listing_idx=lidx, date_ord=date_ord,
    )

    F = SC.compute_features(D, ext)
    L1 = compute_layer1_macro(D, F, ext)
    L2 = compute_layer2_theme(D, F, groups, auction_close=auction_close)
    L3 = compute_layer3_footprint(D, F, L1, L2, auction_close=auction_close)
    L4_feats, archetypes = compute_layer4_structure_and_archetypes(D, F, L1, L2, L3, ext, auction_close=auction_close)

    stop_wide, stop_tight = compute_stops(D, F)
    adr_rs_mat = D["c"] * F["adr"] / 100.0
    with np.errstate(all="ignore"):
        wide_dist_adr_mat = (D["c"] - stop_wide) / adr_rs_mat
        tight_dist_adr_mat = (D["c"] - stop_tight) / adr_rs_mat

    t_start = warmup
    t_end = T - HOLD
    tier_arr = SC.tier_index(F["turn_med"])

    # Universe-wide stop distance distribution on liquid stock-days in the signal window
    win_liq = F["liq"].copy()
    win_liq[:t_start, :] = False
    win_liq[t_end:, :] = False
    universe_stop_dist = dict(
        wide_stop_liquid_pool_adr=summarize_stop_distance_adr(wide_dist_adr_mat[win_liq]),
        tight_stop_liquid_pool_adr=summarize_stop_distance_adr(tight_dist_adr_mat[win_liq]),
    )

    events = []
    candidate_mask = np.zeros((T, N), dtype=bool)

    for arch_idx, arch_name in enumerate(ARCHETYPES):
        mask = archetypes[arch_name]
        t_hits, j_hits = np.nonzero(mask)
        keep_idx = SC.apply_cooldown(t_hits, j_hits, cooldown=COOLDOWN)
        t_kept = t_hits[keep_idx]
        j_kept = j_hits[keep_idx]

        for t, j in zip(t_kept, j_kept):
            if t < t_start or t >= t_end:
                continue
            candidate_mask[t, j] = True
            tier_i = int(tier_arr[t, j])

            outcomes = resolve_all_actions_for_event(t, j, D, F, stop_tight, stop_wide, tier_i)
            if not outcomes or "E2_X5" not in outcomes:
                continue

            feat_vec = assemble_feature_vector(t, j, L1, L2, L3, L4_feats)
            onehot = np.zeros(len(ARCHETYPES), dtype=np.float32)
            onehot[arch_idx] = 1.0

            events.append(dict(
                t=int(t),
                j=int(j),
                archetype=arch_name,
                tier_idx=tier_i,
                auction_close=bool(auction_close[t, j]),
                stop_wide_adr=float(wide_dist_adr_mat[t, j]),
                stop_tight_adr=float(tight_dist_adr_mat[t, j]),
                features=feat_vec,
                arch_onehot=onehot,
                outcomes=outcomes,
            ))

    test_sessions = sorted({ev["t"] for ev in events if ev["t"] >= t_start + WALK_FORWARD_START})
    if progress:
        print(f"Building matched random control pool across {len(test_sessions)} test sessions...", flush=True)
    ctrl_pool = build_matched_random_controls(
        test_sessions, D, F, stop_tight, stop_wide, tier_arr, candidate_mask, seed=SEED
    )

    if progress:
        print("Running primary walk-forward (`all_rows` with auction_close features masked to NaN)...", flush=True)
    res_all = run_walk_forward_study(events, t_start, t_end, regime, ctrl_pool=ctrl_pool, exclude_auction=False)

    if progress:
        print("Running sensitivity walk-forward (`exclude_auction`: F&O auction rows dropped from train & test)...", flush=True)
    res_excl = run_walk_forward_study(events, t_start, t_end, regime, ctrl_pool=ctrl_pool, exclude_auction=True)

    # Combine verdicts: take the weaker of all_rows and exclude_auction
    rank_order = {"PROMISING": 3, "LIFT ONLY": 2, "NO EDGE SEEN": 1, "UNDERPOWERED": 0}
    inv_rank = {v: k for k, v in rank_order.items()}
    combined_verdicts = {}
    for tr_name in ("FIXED_E2_X5", "ROUTED_EXIT_E2"):
        combined_verdicts[tr_name] = {}
        for t_label in res_all.get("tracks", {}).get(tr_name, {}):
            v_all = res_all["tracks"][tr_name][t_label].get("verdict", "NO EDGE SEEN")
            v_ex = res_excl.get("tracks", {}).get(tr_name, {}).get(t_label, {}).get("verdict", "NO EDGE SEEN")
            weaker = inv_rank[min(rank_order.get(v_all, 1), rank_order.get(v_ex, 1))]
            combined_verdicts[tr_name][t_label] = dict(
                all_rows_verdict=v_all,
                exclude_auction_verdict=v_ex,
                final_verdict=weaker,
            )

    results = dict(
        metadata=dict(
            study="polymorphic_ai",
            status="EXPLORATORY; not a registry input; the word PROVEN is never used",
            prereg_protocol_sha256=prereg["protocol_sha256"],
            prereg_file_sha256=prereg["file_sha256"],
            upto=upto,
            window=window,
            warmup=warmup,
            purge_gap=PURGE_GAP,
            hold_horizon=HOLD,
            n_sessions=T,
            n_symbols=N,
            signal_window_dates=[dates[t_start], dates[t_end - 1]],
            n_candidate_events=len(events),
            n_auction_close_events=int(sum(1 for ev in events if ev["auction_close"])),
            completed_at=dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).isoformat(),
            duration_seconds=float(np.round(time.time() - t0, 1)),
        ),
        auction_close_audit=auction_audit,
        universe_stop_distance_adr=universe_stop_dist,
        stop_dial_analysis=res_all.get("stop_dial_analysis", {}),
        stop_bug_demonstration=res_all.get("stop_bug_demonstration", {}),
        tiers=res_all.get("tiers", {}),
        tracks=res_all.get("tracks", {}),
        routing_vs_fixed_e2x5=res_all.get("routing_vs_fixed_e2x5", {}),
        ai_vs_simple_ranker=res_all.get("ai_vs_simple_ranker", {}),
        exclude_auction_sensitivity=dict(
            tiers=res_excl.get("tiers", {}),
            tracks=res_excl.get("tracks", {}),
            routing_vs_fixed_e2x5=res_excl.get("routing_vs_fixed_e2x5", {}),
        ),
        combined_verdicts=combined_verdicts,
        top_15_features=res_all.get("top_15_features", {}),
    )
    return results


# ====================================================================== Report Generator
def save_results_and_generate_report(results: dict, out_path: Path = RESULTS_PATH, report_path: Path = REPORT_PATH):
    """Save JSON results and generate a transparent, caveated markdown report adhering to all standing rules."""
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2, default=SC._json_default)

    meta = results.get("metadata", {})
    auc = results.get("auction_close_audit", {})
    u_stop = results.get("universe_stop_distance_adr", {})
    s_dial = results.get("stop_dial_analysis", {})
    tracks = results.get("tracks", {})
    routing = results.get("routing_vs_fixed_e2x5", {})
    vs_simple = results.get("ai_vs_simple_ranker", {})
    excl = results.get("exclude_auction_sensitivity", {})
    comb = results.get("combined_verdicts", {})
    top_feats = results.get("top_15_features", {})

    fixed_e2x5 = tracks.get("FIXED_E2_X5", {})
    routed_e2 = tracks.get("ROUTED_EXIT_E2", {})
    excl_e2x5 = excl.get("tracks", {}).get("FIXED_E2_X5", {})

    w_dist = s_dial.get("wide_stop_distance_adr_dist", {})
    t_dist = s_dial.get("tight_stop_distance_adr_dist", {})
    uw_dist = u_stop.get("wide_stop_liquid_pool_adr", {})

    L = [
        "# Walk-Forward Polymorphic Swing Study — Corrected & Pre-Registered Report",
        "",
        "Attribution-ID: attr-satmaps-polymorphic-ai-20261031-001",
        "Attribution-ID: attr-satmaps-polymorphic-ai-orchestrator-audit-20261031-003",
        "Attribution-ID: attr-satmaps-polymorphic-ai-defect-fixes-20261031-004",
        f"Status: **EXPLORATORY** (not a production registry input; the word PROVEN is not used). "
        f"Protocol sha256: `{meta.get('prereg_protocol_sha256', 'n/a')}`; "
        f"prereg file sha256: `{meta.get('prereg_file_sha256', 'n/a')}` (`Certain`: runner refuses to execute without verified pre-registration).",
        "",
        "## 1. Summary of Methodological Corrections (`NOTE_TO_POLYMORPHIC_AI_STUDY_2026-10-31.md`)",
        "",
        "This report replaces the earlier un-preregistered run and fixes all five methodological and framing defects:",
        "1. **Stop-Width Dial (Not a Bug Fix):** `study_candidates.py:266` (`min(L5 * 0.998, close - 1.5 ADR)`) deliberately takes the wider of the 5-day low and `1.5 ADR` (`Certain`). Below we publish the exact empirical distribution of stop distances in ADR units and evaluate the tighter `[0.65, 1.25] ADR` stop strictly as a **stop-width dial** on identical entry/exit pairs in both **R units** and **ADR units**.",
        f"2. **F&O Closing-Auction Break (`{auc.get('switch_date', '2026-08-03')}`, `Certain` from bhavcopy):** For `{auc.get('n_fno_symbols_in_panel', 0)}` F&O symbols, `CLOSE_PRICE == LAST_PRICE` jumped from `{auc.get('fno_close_eq_last_pre_switch_pct', 0):.2f}%` (July 2026) to `{auc.get('fno_close_eq_last_post_switch_pct', 0):.2f}%` on/after `{auc.get('switch_date', '2026-08-03')}` (cash stocks stayed at `{auc.get('cash_close_eq_last_pre_switch_pct', 0):.2f}%` -> `{auc.get('cash_close_eq_last_post_switch_pct', 0):.2f}%`). All close-vs-VWAP (`ls`), `ls_5d_pos_days`, `last_sweep_adr` (`LAST - CLOSE`), and `kyle_inverse` features are set to `NaN` on `auction_close` rows (`{meta.get('n_auction_close_events', 0)}` candidate events), excluded from `theme_ls_breadth`, and never pooled with `0.0`.",
        f"3. **Walk-Forward Only Routing & Train-Only Quantiles (`PURGE_GAP = {meta.get('purge_gap', 10)}` sessions):** All conviction cutoffs (`Q75`–`Q95`) are computed strictly from training-fold predictions (`train_preds`) at each refit. We evaluate **Fixed Mode `E2_X5` (chosen in advance)** alongside **Walk-Forward Routed Exit (`E2_X5` vs `E2_X6`)** and **Walk-Forward All-4 Action Router**, reporting the exact OOS P&L delta from routing.",
        "4. **Two-Way Clustered CIs, Halves, ADR Units & Baselines:** Every cell reports the wider of date-clustered and stock-clustered 95% bootstrap CIs (`2,000` resamples), both OOS halves, ADR-unit expectancy, paired lift against **Matched Random Controls**, and comparison against a **Simple 3-Factor Baseline Ranker (`rs63`, `dvz`, `ddr20`)**.",
        "",
        "---",
        "",
        "## 2. Stop-Width Dial Analysis & Empirical ADR Distance Distribution (`Certain`)",
        "",
        "### A. Stop Distance Distribution in ADR Units (`(Close - Stop) / ADR_rs`)",
        "",
        "| Population & Stop Rule | N | Mean ADR | Median (p50) | p10 | p25 | p75 | p90 | p95 | Share > 2 ADR | Share > 3 ADR | Share > 4 ADR |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
        f"| **Liquid Pool — Wide Stop (`min(L5*0.998, c - 1.5 ADR)`)** | {uw_dist.get('n', 0):,} | `{uw_dist.get('mean', 0):.2f}` | `{uw_dist.get('p50', 0):.2f}` | `{uw_dist.get('p10', 0):.2f}` | `{uw_dist.get('p25', 0):.2f}` | `{uw_dist.get('p75', 0):.2f}` | `{uw_dist.get('p90', 0):.2f}` | `{uw_dist.get('p95', 0):.2f}` | `{uw_dist.get('share_gt_2adr_pct', 0):.1f}%` | `{uw_dist.get('share_gt_3adr_pct', 0):.1f}%` | `{uw_dist.get('share_gt_4adr_pct', 0):.1f}%` |",
        f"| **OOS Candidates — Wide Stop (`min(L5*0.998, c - 1.5 ADR)`)** | {w_dist.get('n', 0):,} | `{w_dist.get('mean', 0):.2f}` | `{w_dist.get('p50', 0):.2f}` | `{w_dist.get('p10', 0):.2f}` | `{w_dist.get('p25', 0):.2f}` | `{w_dist.get('p75', 0):.2f}` | `{w_dist.get('p90', 0):.2f}` | `{w_dist.get('p95', 0):.2f}` | `{w_dist.get('share_gt_2adr_pct', 0):.1f}%` | `{w_dist.get('share_gt_3adr_pct', 0):.1f}%` | `{w_dist.get('share_gt_4adr_pct', 0):.1f}%` |",
        f"| **OOS Candidates — Tight Stop Dial (`[0.65, 1.25] ADR`)** | {t_dist.get('n', 0):,} | `{t_dist.get('mean', 0):.2f}` | `{t_dist.get('p50', 0):.2f}` | `{t_dist.get('p10', 0):.2f}` | `{t_dist.get('p25', 0):.2f}` | `{t_dist.get('p75', 0):.2f}` | `{t_dist.get('p90', 0):.2f}` | `{t_dist.get('p95', 0):.2f}` | `{t_dist.get('share_gt_2adr_pct', 0):.1f}%` | `{t_dist.get('share_gt_3adr_pct', 0):.1f}%` | `{t_dist.get('share_gt_4adr_pct', 0):.1f}%` |",
        "",
        "### B. Paired Stop-Width Dial on Identical Entry/Exit Modes (R Units vs. ADR Units)",
        "",
        "| Execution Mode | N Paired | Wide Stop Mean R | Tight Stop Mean R | Tight − Wide R `[Two-Way CI95]` | Wide Stop Mean ADR | Tight Stop Mean ADR | Tight − Wide ADR `[Two-Way CI95]` |",
        "|---|---|---|---|---|---|---|---|",
    ]

    for m_key in ("E2_X5", "E2_X6"):
        md = s_dial.get(m_key, {})
        if md:
            ci_r = md.get("tight_minus_wide_ci95_netR", [0, 0])
            ci_a = md.get("tight_minus_wide_ci95_net_adr", [0, 0])
            L.append(
                f"| **`{m_key}`** | {md.get('n_paired', 0):,} | `{md.get('wide_mean_netR', 0):+.4f}R` | `{md.get('tight_mean_netR', 0):+.4f}R` | "
                f"**`{md.get('tight_minus_wide_netR', 0):+.4f}R`** `[{ci_r[0]:+.4f}, {ci_r[1]:+.4f}]` | "
                f"`{md.get('wide_mean_net_adr', 0):+.4f}` | `{md.get('tight_mean_net_adr', 0):+.4f}` | "
                f"**`{md.get('tight_minus_wide_net_adr', 0):+.4f}`** `[{ci_a[0]:+.4f}, {ci_a[1]:+.4f}]` |"
            )

    L.extend([
        "",
        "---",
        "",
        "## 3. Primary Evaluation: Fixed Mode `E2_X5` (Chosen in Advance, Train-Only Quantiles)",
        "",
        "| Conviction Tier (Train-Fold Cutoff) | N | Pace | Win % | Mean Net R `[Two-Way CI95]` | Mean ADR Units `[Two-Way CI95]` | H1 / H2 Mean R | Lift vs Random R `[CI95]` | BH q | Verdict (`All` / `Excl-Auc`) |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ])

    tier_labels = [
        ("ALL_UNFILTERED", "All Unfiltered (Baseline)"),
        ("POLYMORPHIC_AI_Q75", "Top 25% (`Q75_train`)"),
        ("POLYMORPHIC_AI_Q85_SELECT", "Top 15% (`Q85_train`)"),
        ("POLYMORPHIC_AI_Q90_SNIPER", "Top 10% (`Q90_train`)"),
        ("POLYMORPHIC_AI_Q95_ULTRA", "Top 5% (`Q95_train`)"),
    ]

    for t_key, t_lab in tier_labels:
        td = fixed_e2x5.get(t_key, {})
        if not td:
            continue
        ci_r = td.get("ci95_netR", [0, 0])
        ci_a = td.get("ci95_net_adr", [0, 0])
        mc = td.get("matched_control", {})
        l_ci = mc.get("lift_ci95_netR", [0, 0])
        lift_str = f"`{mc.get('lift_netR', 0):+.4f}R` `[{l_ci[0]:+.4f}, {l_ci[1]:+.4f}]`" if mc else "n/a"
        cv = comb.get("FIXED_E2_X5", {}).get(t_key, {})
        v_str = f"**{cv.get('final_verdict', td.get('verdict', 'n/a'))}** (`{cv.get('all_rows_verdict', 'n/a')}` / `{cv.get('exclude_auction_verdict', 'n/a')}`)"
        L.append(
            f"| **{t_lab}** | {td.get('n', 0):,} | {td.get('trades_per_day', 0):.1f}/d | {td.get('win_rate_pct', 0):.1f}% | "
            f"**`{td.get('mean_netR', 0):+.4f}R`** `[{ci_r[0]:+.4f}, {ci_r[1]:+.4f}]` | "
            f"`{td.get('mean_net_adr', 0):+.4f}` `[{ci_a[0]:+.4f}, {ci_a[1]:+.4f}]` | "
            f"`{td.get('half1_mean_netR', 0):+.4f}` / `{td.get('half2_mean_netR', 0):+.4f}` | "
            f"{lift_str} | `{td.get('bh_q', 1.0):.3f}` | {v_str} |"
        )

    L.extend([
        "",
        "---",
        "",
        "## 4. Walk-Forward Exit Routing vs. Fixed Mode `E2_X5` (Note #3 Attribution)",
        "",
        "Does walk-forward routing (chosen strictly from training folds) add out-of-sample expectancy over locking every trade to `E2_X5` in advance?",
        "",
        "| Tier (Fixed `E2_X5` Sample) | N | Fixed `E2_X5` Mean R (Total R) | Routed `E2_X5/X6` Mean R (Total R) | Routing Delta `E2` `[Two-Way CI95]` | Routed All-4 Signal Mean R (Total R) | Routing Delta All-4 `[Two-Way CI95]` | % Switched (`E2` / `All-4`) |",
        "|---|---|---|---|---|---|---|---|",
    ])

    for t_key, t_lab in tier_labels:
        rd = routing.get(t_key, {})
        if not rd:
            continue
        ci_e2 = rd.get("routing_delta_e2_ci95", [0, 0])
        ci_a4 = rd.get("routing_delta_all4_ci95", [0, 0])
        L.append(
            f"| **{t_lab}** | {rd.get('n_events', 0):,} | "
            f"`{rd.get('fixed_e2x5_mean_netR', 0):+.4f}R` (`{rd.get('fixed_e2x5_total_netR', 0):+.1f}R`) | "
            f"`{rd.get('routed_exit_e2_mean_netR', 0):+.4f}R` (`{rd.get('routed_exit_e2_total_netR', 0):+.1f}R`) | "
            f"**`{rd.get('routing_delta_e2_mean_netR', 0):+.4f}R`** `[{ci_e2[0]:+.4f}, {ci_e2[1]:+.4f}]` | "
            f"`{rd.get('routed_all4_signal_mean_netR', 0):+.4f}R` (`{rd.get('routed_all4_signal_total_netR', 0):+.1f}R`) | "
            f"**`{rd.get('routing_delta_all4_mean_netR', 0):+.4f}R`** `[{ci_a4[0]:+.4f}, {ci_a4[1]:+.4f}]` | "
            f"`{rd.get('pct_switched_from_e2x5_in_e2_router', 0):.1f}%` / `{rd.get('pct_switched_from_e2x5_in_all4_router', 0):.1f}%` |"
        )

    L.extend([
        "",
        "---",
        "",
        "## 5. Polymorphic AI Ranker vs. Simple 3-Factor Baseline Ranker (`rs63`, `dvz`, `ddr20`) on `E2_X5`",
        "",
        "| Conviction Tier (Train-Fold Cutoff) | AI Ranker N | AI Mean Net R `[CI95]` | Simple Ranker N | Simple Mean Net R `[CI95]` | AI − Simple Net R | AI − Simple ADR Units |",
        "|---|---|---|---|---|---|---|",
    ])

    for t_key, t_lab in tier_labels:
        vd = vs_simple.get(t_key, {})
        if not vd:
            continue
        ai_ci = vd.get("ai_ci95_netR", [0, 0])
        sm_ci = vd.get("simple_ci95_netR", [0, 0])
        L.append(
            f"| **{t_lab}** | {vd.get('ai_n', 0):,} | `{vd.get('ai_mean_netR', 0):+.4f}R` `[{ai_ci[0]:+.4f}, {ai_ci[1]:+.4f}]` | "
            f"{vd.get('simple_n', 0):,} | `{vd.get('simple_mean_netR', 0):+.4f}R` `[{sm_ci[0]:+.4f}, {sm_ci[1]:+.4f}]` | "
            f"**`{vd.get('ai_minus_simple_netR', 0):+.4f}R`** | `{vd.get('ai_minus_simple_net_adr', 0):+.4f}` |"
        )

    L.extend([
        "",
        "---",
        "",
        "## 6. Exclude-Auction Sensitivity Run (`auction_close == 0` in Train and Test)",
        "",
        "| Conviction Tier (`FIXED_E2_X5`) | All-Rows N | All-Rows Mean R `[CI95]` | Excl-Auction N | Excl-Auction Mean R `[CI95]` | Excl-Auction Mean ADR `[CI95]` | Excl-Auction Lift vs Random `[CI95]` |",
        "|---|---|---|---|---|---|---|",
    ])

    for t_key, t_lab in tier_labels:
        ad = fixed_e2x5.get(t_key, {})
        ed = excl_e2x5.get(t_key, {})
        if not ad or not ed:
            continue
        a_ci = ad.get("ci95_netR", [0, 0])
        e_ci = ed.get("ci95_netR", [0, 0])
        ea_ci = ed.get("ci95_net_adr", [0, 0])
        emc = ed.get("matched_control", {})
        el_ci = emc.get("lift_ci95_netR", [0, 0])
        L.append(
            f"| **{t_lab}** | {ad.get('n', 0):,} | `{ad.get('mean_netR', 0):+.4f}R` `[{a_ci[0]:+.4f}, {a_ci[1]:+.4f}]` | "
            f"{ed.get('n', 0):,} | **`{ed.get('mean_netR', 0):+.4f}R`** `[{e_ci[0]:+.4f}, {e_ci[1]:+.4f}]` | "
            f"`{ed.get('mean_net_adr', 0):+.4f}` `[{ea_ci[0]:+.4f}, {ea_ci[1]:+.4f}]` | "
            f"`{emc.get('lift_netR', 0):+.4f}R` `[{el_ci[0]:+.4f}, {el_ci[1]:+.4f}]` |"
        )

    L.extend([
        "",
        "---",
        "",
        "## 7. Top 15 Feature Importances (Descriptive Only)",
        "",
        "| Rank | Feature | Importance |",
        "|---|---|---|",
    ])
    for rank, (fn, imp) in enumerate(top_feats.items(), 1):
        L.append(f"| {rank} | **`{fn}`** | `{imp:.1f}` |")

    L.extend([
        "",
        "---",
        "",
        "## 8. Risks & Limitations",
        "",
        "- **Retrospective Single Window (`Certain`):** Evaluated over one 250-session window (`160` OOS test sessions after warmup and walk-forward burn-in); regime splits and archetype breakdowns are descriptive and carry small sample sizes in upper quantiles.",
        "- **Static F&O List (`Certain`):** `fno_symbols.json` is the current 210-symbol F&O list applied across the window.",
        "- **No Production Promotion Without Forward Paper Evidence (`Certain`):** Per EGE proof protocol §G, historical walk-forward cells remain `EXPLORATORY` / `HISTORICALLY_STUDIED` until verified on frozen forward paper decisions.",
    ])

    Path(report_path).write_text("\n".join(L) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Walk-Forward Polymorphic Swing Study")
    ap.add_argument("--write-prereg", action="store_true", help="Write prereg.json and print its protocol sha256")
    ap.add_argument("--report", action="store_true", help="Regenerate markdown report from results.json")
    ap.add_argument("--upto", default=UPTO)
    ap.add_argument("--window", type=int, default=WINDOW)
    ap.add_argument("--warmup", type=int, default=WARMUP)
    ap.add_argument("--out", default=str(RESULTS_PATH))
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)

    if args.write_prereg:
        print(write_prereg(PREREG_PATH))
        return 0
    if args.report:
        res = json.loads(Path(args.out).read_text(encoding="utf-8"))
        save_results_and_generate_report(res, out_path=Path(args.out), report_path=REPORT_PATH)
        return 0

    results = run_study(upto=args.upto, window=args.window, warmup=args.warmup, prereg_path=PREREG_PATH, progress=not args.quiet)
    save_results_and_generate_report(results, out_path=Path(args.out), report_path=REPORT_PATH)
    return 0


if __name__ == "__main__":
    sys.exit(main())
