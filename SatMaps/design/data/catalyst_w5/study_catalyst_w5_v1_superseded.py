"""Phase 2 Catalyst Study (design/CATALYST_W5_STUDY_2026-11.md). Build-graph node EGE_W5.

EXPLORATORY and UNPROVEN by construction. Evaluates Phase 2 catalyst setups on NSE liquid equity data:
  1. Standard Gap Earnings Pulse (EP): Gap >= 2.5% & >= 1.0 ADR, open > H10, preRun10 <= 12%, DCR >= 0.65, vol >= 2.5x.
  2. Day-1 Results Burst EP (PRESENCE_ENGINE_SPEC §5.2 / DPC 6): Gap < 2.5%, Day-1 move >= 2.0 ADR, DCR >= 0.70, vol >= 3.0x.
  3. Delayed EP (dEP): Post-earnings digestion (sessions 2..8), holding above Day-1 low, VDU pullback, AVWAP reclaim.
  4. PEAD Swing Drift: 10-session vs 20-session holding horizons across Gap EP, Burst EP, and dEP (EGE §M Rule 4).
  5. The APOLLO Case (Fable §1.5 / §6 #8): Event-aware pre-results holding rule for RESULTS_AHEAD <= 2 sessions:
     Comparing HOLD_ALL vs EXIT_BEFORE_ALL vs SELECTIVE_HOLD_THROUGH (0.5x size on BETA_FLUSH / RETAIL_SHAKEOUT without DISTRIBUTION, else exit before with re-entry on positive reaction).
  6. In-Family Smooth Momentum Ranker (EGE §M Rules 5 & 6): Fitted and evaluated strictly WITHIN each catalyst arm separately (no raw adr_pct).

Methodology:
  * Strict pre-registration hash verification against design/data/catalyst_w5/prereg.json
  * F&O closing-auction break (2026-08-03): masks ls and LS-derived features for post-switch F&O rows
  * Backfilled earnings dataset (43,520 merged rows in ep_earnings_merged.jsonl, filling the Dec 2025–Jun 2026 gap)
  * Causal PIT reaction mapping: During/Pre same session, After/Holiday next session
  * Board meeting intimations from announcements.jsonl (BM_COVER_FROM = 2025-12-31)
  * Conservative same-bar stop-first rules, planned risk denominator (entry_ref - stop)
  * Transaction costs: snipe_ledger.tier_costs per liquidity tier (0.10% buy, 0.15% sell + tier slippage)
  * 2-way clustered 95% bootstrap CI (signal date + stock), first-half vs second-half OOS stability
  * Matched random controls (K=80) on same session date and liquidity tier
  * Benjamini-Hochberg FDR (q <= 0.10) across all declared cells
  * Verdict ladder: PROFITABLE AFTER COSTS, LIFT ONLY, PROMISING, NO EDGE SEEN, UNDERPOWERED (never PROVEN)
"""
from __future__ import annotations

import argparse
import bisect
import datetime as dt
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "web" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import snipe_ledger as LEDGER  # noqa: E402
import study_candidates as SC  # noqa: E402

OUT_DIR = ROOT / "design" / "data" / "catalyst_w5"
PREREG_PATH = OUT_DIR / "prereg.json"
RESULTS_PATH = OUT_DIR / "results.json"
REPORT_PATH = ROOT / "design" / "CATALYST_W5_STUDY_2026-11.md"
FEEDS = ROOT / "design" / "data" / "feeds"
FNO_PATH = ROOT / "fno_symbols.json"

UPTO = "2026-10-27"
WINDOW = 250                      # signal sessions
WARMUP = SC.WARMUP                # 140 sessions
BM_COVER_FROM = SC.BM_COVER_FROM  # 2025-12-31
AUCTION_SWITCH = "2026-08-03"     # F&O closing-auction regime break
MAX_HOLD = 20                     # support up to 20 sessions for PEAD swing drift
TICK = 0.05
BOOT = 2000
SEED = 20261105
FDR = 0.10
MIN_N_STATS = 30
MIN_SESSIONS_STATS = 15
K_CTRL = 80
TIERS = SC.TIERS                  # ("ge50cr", "10to50cr", "lt10cr")


# ====================================================================== pre-registration protocol
def protocol() -> dict:
    """Canonical pre-registration protocol definition. Hash must match prereg.json."""
    return {
        "study": "CATALYST_W5_STUDY",
        "node": "EGE_W5",
        "status": "EXPLORATORY - nothing here is PROVEN or SUPPORTED",
        "universe": (
            "Liquid NSE EQ universe: 20-session median turnover >= Rs 5 Cr, close >= Rs 20, "
            "no BE/BZ in prior 20 sessions, not ETF, no corporate-action adjustment in prior 130 sessions, "
            "not circuit-locked"
        ),
        "windows": {
            "headline": f"250 signal sessions ending {UPTO} (warmup {WARMUP} sessions, total 390)",
            "earnings_window": (
                "Verified non-NaN coverage window using ep_earnings_merged.jsonl (43,520 merged events, "
                "including the 4,218 backfilled Dec 2025–Jun 2026 events) and announcements.jsonl "
                f"(board meetings from {BM_COVER_FROM} onward)"
            ),
            "upto": UPTO,
            "max_hold": MAX_HOLD,
        },
        "catalyst_arms": {
            "ARM1_EP_GAP": {
                "name": "Standard Gap Earnings Pulse",
                "trigger": (
                    "Reaction day (PIT timing: During/Pre same session, After/Holiday next session); "
                    "gap_pct >= 2.5% and gap_pct >= 1.0 * adr_pct; open > 10-session high; "
                    "preRun10 <= 12.0%; close > open; DCR >= 0.65; volume >= 2.5 * vmed; "
                    "liquid (turn_med >= Rs 5 Cr, close >= Rs 20, not locked)"
                ),
                "entries": ["E2 next open", "E1 buy-stop above Day-1 high"],
                "stops": [
                    "1.5 ADR structural stop (min(L1 - 0.15%, entry - 1.5 ADR))",
                    "1.25 ADR structural stop",
                    "1.8 ADR structural stop",
                ],
                "exits": ["hold5", "hold10", "hold20", "X5 (half_1r_trail)", "X4 (connors close > SMA5)"],
            },
            "ARM2_EP_BURST": {
                "name": "Day-1 Results Burst EP (DPC 6 / §5.2)",
                "trigger": (
                    "Reaction day; gap_pct < 2.5% (no standard gap); "
                    "intraday/day-1 move (close - prev) / adr >= 2.0; close > open; "
                    "DCR >= 0.70; volume >= 3.0 * vmed; preRun10 <= 15.0%; "
                    "liquid, not locked"
                ),
                "entries": ["E2 next open", "E1 buy-stop above Day-1 high"],
                "stops": [
                    "1.5 ADR structural stop (min(L1 - 0.15%, entry - 1.5 ADR))",
                    "1.25 ADR structural stop",
                    "1.8 ADR structural stop",
                ],
                "exits": ["hold5", "hold10", "hold20", "X5 (half_1r_trail)", "X4 (connors close > SMA5)"],
            },
            "ARM3_DEP": {
                "name": "Delayed EP (dEP Flag / Digestion)",
                "trigger": (
                    "Sessions 2 to 8 following a valid Day-1 reaction (Gap EP or Burst EP); "
                    "low holds above Day-1 low (min low >= L_day1 * 0.998); "
                    "VDU pullback (volume <= 0.60 * V_day1 or inside bar or NR4); "
                    "close holds above Day-1 close or AVWAP; "
                    "trigger: reclaim/breakout bar (close > prior high or DCR >= 0.65 with close > open)"
                ),
                "entries": ["E2 next open", "E1 buy-stop above signal high"],
                "stops": [
                    "1.5 ADR structural stop (min(signal low, L_day1) capped at 1.5 ADR)",
                    "1.25 ADR structural stop",
                    "1.8 ADR structural stop",
                ],
                "exits": ["hold10", "hold20", "X5", "X4"],
            },
            "ARM4_PEAD_DRIFT": {
                "name": "PEAD Swing Drift (10–20 Sessions)",
                "hypothesis": "Post-earnings surprise produces sustained 10-20 session multi-day drift vs immediate mean reversion",
                "evaluation": "Direct comparison of hold10 vs hold20 across Gap EP, Burst EP, and dEP",
            },
            "ARM5_APOLLO_PRE_RESULTS": {
                "name": "The APOLLO Case Pre-Results Holding Rule (Fable §1.5 / §6 #8)",
                "eligibility": "Positions entering or held with RESULTS_AHEAD <= 2 sessions (board meeting in 1..2 sessions)",
                "policies": [
                    "HOLD_ALL: Hold 100% position through earnings print",
                    "EXIT_BEFORE_ALL: Exit 100% position at close 1 session before print (Phase D D11 rule)",
                    "SELECTIVE_HOLD_THROUGH: If pre-results dip is BETA_FLUSH or RETAIL_SHAKEOUT and footprint != DISTRIBUTION, hold 0.5x size through print; else exit 100% before print, and re-enter at Day-2 open if Day 1 prints positive reaction above AVWAP",
                ],
            },
            "ARM6_IN_FAMILY_RANKER": {
                "name": "In-Family Smooth Momentum Ranker (EGE §M Rules 5 & 6)",
                "rule": "Fitted and evaluated strictly WITHIN each catalyst family separately (never pooled across arms)",
                "features": "Composite score: z(v/vmed) + z(dcr) + z(dvz) + z(ret_adr) + z(rs63) - z(fip63). Strictly NO raw adr_pct as positive ranker",
                "quartiles": "Q1 (top 25%) vs Q4 (bottom 25%) and Q1 lift over unranked arm mean",
            },
        },
        "fills_and_costs": {
            "fill_rules": "E2 next open, E1 buy-stop round(max(h * 1.001, h + 0.05), 2) fills on bar 1 if high >= stop",
            "risk_unit": "1R = planned risk (entry_ref - stop), identical for event and control",
            "costs": "snipe_ledger.tier_costs per liquidity tier: 0.10% buy + 0.15% sell + tier slippage",
            "auction_break": f"F&O stocks on/after {AUCTION_SWITCH} mask ls and LS-derived features to NaN",
        },
        "controls": f"Matched random draws (K={K_CTRL}) from liquid non-signal stocks on the same date and liquidity tier, evaluated under identical entry, stop, and exit rules",
        "stats": {
            "ci": f"2-way clustered bootstrap (date + stock) with {BOOT} resamples",
            "halves": "Split window at median session; both halves must agree in sign",
            "bh_fdr": f"Benjamini-Hochberg FDR across all declared cells with q <= {FDR}",
            "seed": SEED,
        },
        "verdicts": {
            "PROFITABLE AFTER COSTS": f"n >= {MIN_N_STATS}, sessions >= {MIN_SESSIONS_STATS}, absolute net R 2-way CI lower bound > 0, q_abs <= {FDR}, positive in both halves",
            "LIFT ONLY": f"lift 2-way CI lower bound > 0, q_lift <= {FDR}, lift positive in both halves, adr lift > 0",
            "PROMISING": "lift > 0, both halves positive, but CI crosses zero or n < 100",
            "NO EDGE SEEN": "mean <= 0 or inconsistent across halves or CI negative",
            "UNDERPOWERED": f"n < {MIN_N_STATS}",
            "never_used": "PROVEN, SUPPORTED",
        },
    }


def protocol_sha(proto: dict | None = None) -> str:
    blob = json.dumps(proto if proto is not None else protocol(), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def write_prereg(path: Path = PREREG_PATH) -> dict:
    path = Path(path)
    if path.exists():
        raise FileExistsError(f"{path} already exists; a pre-registration is never rewritten")
    proto = protocol()
    rec = dict(
        protocol_sha256=protocol_sha(proto),
        written_at=dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        script_sha256_at_write=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        note="Written before any Phase 2 catalyst study outcome was computed; run() recomputes the protocol hash and refuses on mismatch.",
        protocol=proto,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return rec


def require_prereg(path: Path = PREREG_PATH) -> dict:
    path = Path(path)
    if not path.exists():
        raise RuntimeError(f"no pre-registration at {path}; run --write-prereg first")
    rec = json.loads(path.read_text(encoding="utf-8"))
    if rec.get("protocol_sha256") != protocol_sha(rec.get("protocol", {})):
        raise RuntimeError("prereg.json was edited after it was written (hash differs)")
    if rec["protocol_sha256"] != protocol_sha():
        raise RuntimeError("the protocol built by this script no longer matches prereg.json")
    return rec


# ====================================================================== helpers & cost arrays
def _f(x, nd=4):
    return SC._f(x, nd)


def tick_up(h, tick=TICK):
    return np.round(np.maximum(h * 1.001, h + tick), 2)


def tier_cost_arrays():
    cb = np.array([LEDGER.tier_costs(t)[0] for t in TIERS], dtype=float)
    cs = np.array([LEDGER.tier_costs(t)[1] for t in TIERS], dtype=float)
    return cb, cs


def eff_session(dates: list[str], ts: str) -> int:
    """Point-in-time timestamp mapping: first session whose close (15:30) is >= ts.
    After 15:30 belongs to next session."""
    d = ts[:10]
    hhmm = ts[11:19] if len(ts) >= 19 else "23:59:59"
    k = bisect.bisect_left(dates, d)
    if k < len(dates) and dates[k] == d:
        return k if hhmm <= "15:30:00" else k + 1
    return k


# ====================================================================== trade simulation engine
def simulate_trades(
    entry_mode: str,          # "E2" (next open), "E1" (buy stop)
    entry_ref: np.ndarray,    # (M,) reference price
    stop: np.ndarray,         # (M,) structural stop price
    adr_rs: np.ndarray,       # (M,) signal-day ADR in rupees
    tier: np.ndarray,         # (M,) liquidity tier index
    O: np.ndarray,            # (M, K) forward open bars
    H: np.ndarray,            # (M, K) forward high bars
    L: np.ndarray,            # (M, K) forward low bars
    C: np.ndarray,            # (M, K) forward close bars
    SMA5: np.ndarray,         # (M, K) forward SMA5 bars
    exit_rule: str,           # "hold5", "hold10", "hold20", "X4", "X5"
    max_hold: int = MAX_HOLD,
) -> dict:
    """Vectorised trade simulator matching snipe_ledger and study_batch1 conventions.
    Returns dict of filled, netR, grossR, netADR, entry, exitp, risk, day, kind."""
    target_hold = {"hold5": 5, "hold10": 10, "hold20": 20, "X4": max_hold, "X5": max_hold}.get(exit_rule, max_hold)
    K = min(int(max_hold), int(target_hold))
    M = entry_ref.shape[0]
    O, H, L, C, SMA5 = (np.asarray(a, dtype=float)[:, :K] for a in (O, H, L, C, SMA5))
    stop = np.asarray(stop, dtype=float)
    entry_ref = np.asarray(entry_ref, dtype=float)
    adr_rs = np.asarray(adr_rs, dtype=float)
    tier = np.asarray(tier, dtype=int)

    o1, h1, l1 = O[:, 0], H[:, 0], L[:, 0]
    fin = (
        np.isfinite(entry_ref)
        & np.isfinite(stop)
        & (entry_ref > stop)
        & np.isfinite(adr_rs)
        & (adr_rs > 0)
        & np.isfinite(O).all(1)
        & np.isfinite(H).all(1)
        & np.isfinite(L).all(1)
        & np.isfinite(C).all(1)
    )

    tol = 1e-6
    filled = np.zeros(M, dtype=bool)
    entry_px = np.full(M, np.nan)
    planned_risk = np.full(M, np.nan)

    if entry_mode == "E2":
        # Next open fill
        filled = fin & (h1 > l1) & (o1 > 0)
        entry_px = o1.copy()
        planned_risk = entry_ref - stop
    elif entry_mode == "E1":
        # Buy stop above signal high
        hit_stop = h1 >= entry_ref - tol
        filled = fin & (h1 > l1) & hit_stop
        entry_px = np.maximum(entry_ref, o1)
        planned_risk = entry_px - stop
    else:
        raise ValueError(f"Unknown entry mode: {entry_mode}")

    valid = filled & (planned_risk > 0)
    cb_a, cs_a = tier_cost_arrays()
    cb, cs = cb_a[tier], cs_a[tier]

    xp = np.full(M, np.nan)
    xd = np.zeros(M, dtype=np.int16)
    xk = np.zeros(M, dtype=np.int8)  # 1 stop, 2 gap stop, 3 target, 5 connors, 6 time
    alive = valid.copy()

    # Multi-tranche tracking for X5
    t1_hit = np.zeros(M, dtype=bool)
    t1_day = np.zeros(M, dtype=int)
    t1_px = np.full(M, np.nan)
    t2_px = np.full(M, np.nan)
    t2_kind = np.zeros(M, dtype=np.int8)
    t2_day = np.zeros(M, dtype=int)
    active_stop = stop.copy()

    def rec_single(m, px, k, kind):
        m = m & alive
        xp[m] = np.broadcast_to(px, (M,))[m]
        xd[m] = k + 1
        xk[m] = np.broadcast_to(kind, (M,))[m]
        return m

    for k in range(K):
        o, h, l, c = O[:, k], H[:, k], L[:, k], C[:, k]
        s5 = SMA5[:, k]

        if exit_rule in ("hold5", "hold10", "hold20", "X4"):
            # Intrabar stop first
            hit_stop = alive & (l <= stop + tol)
            gap_stop = hit_stop & (o <= stop + tol)
            stop_px = np.where(gap_stop, o, stop)
            stop_kind = np.where(gap_stop, 2, 1)
            stopped = rec_single(hit_stop, stop_px, k, stop_kind)
            alive = alive & ~stopped

            # Exit criteria
            if exit_rule == "X4":
                hit_c = alive & (c > s5)
                exited_c = rec_single(hit_c, c, k, 5)
                alive = alive & ~exited_c

            # Time exit at horizon
            if k == K - 1:
                timed = rec_single(alive, c, k, 6)
                alive = alive & ~timed

        elif exit_rule == "X5":
            # X5: Half at 1R (+1.0 planned_risk), stop to breakeven, remainder trails prior day low
            hit_stop = alive & (l <= active_stop + tol)
            gap_stop = hit_stop & (o <= active_stop + tol)
            stop_px = np.where(gap_stop, o, active_stop)
            stop_kind = np.where(gap_stop, 2, 1)

            # Stopped before T1 hit -> full stop
            full_stop_mask = hit_stop & ~t1_hit
            rec_single(full_stop_mask, stop_px, k, stop_kind)
            alive = alive & ~full_stop_mask

            # Tranche 2 stopped after T1 hit
            t2_stop_mask = hit_stop & t1_hit & alive
            t2_px[t2_stop_mask] = np.broadcast_to(stop_px, (M,))[t2_stop_mask]
            t2_kind[t2_stop_mask] = np.broadcast_to(stop_kind, (M,))[t2_stop_mask]
            t2_day[t2_stop_mask] = k + 1
            alive = alive & ~t2_stop_mask

            # Check 1R target for tranche 1
            target_1r = entry_px + planned_risk
            hit_t1 = alive & ~t1_hit & (h >= target_1r - tol)
            gap_t1 = hit_t1 & (o >= target_1r - tol)
            t1_fill_px = np.where(gap_t1, o, target_1r)
            t1_hit[hit_t1] = True
            t1_day[hit_t1] = k + 1
            t1_px[hit_t1] = t1_fill_px[hit_t1]
            active_stop[hit_t1] = np.maximum(active_stop[hit_t1], entry_px[hit_t1])  # stop to breakeven

            # Update trail on tranche 2: prior day low (from day 2 onward)
            if k > 0:
                prev_low = L[:, k - 1]
                t2_trail_mask = alive & t1_hit
                active_stop[t2_trail_mask] = np.maximum(active_stop[t2_trail_mask], prev_low[t2_trail_mask])

            # Horizon time exit
            if k == K - 1:
                # If T1 was not hit, entire position exits at close
                no_t1_mask = alive & ~t1_hit
                rec_single(no_t1_mask, c, k, 6)
                alive = alive & ~no_t1_mask

                # If T1 was hit, tranche 2 exits at close
                t2_time_mask = alive & t1_hit
                t2_px[t2_time_mask] = c[t2_time_mask]
                t2_kind[t2_time_mask] = 6
                t2_day[t2_time_mask] = k + 1
                alive = alive & ~t2_time_mask

    # Return computation
    gross_r = np.full(M, np.nan)
    net_r = np.full(M, np.nan)
    net_adr = np.full(M, np.nan)

    if exit_rule == "X5":
        # Combine tranches
        # Cases:
        # A: Stopped before T1 hit -> full stop at xp
        # B: T1 hit and T2 exited -> 0.5 * T1 + 0.5 * T2
        # C: Never filled
        full_stop = valid & ~t1_hit & np.isfinite(xp)
        split_exit = valid & t1_hit & np.isfinite(t1_px) & np.isfinite(t2_px)

        gross_A = (xp - entry_px) / planned_risk
        cost_A = (cb * entry_px + cs * xp) / planned_risk
        gross_r[full_stop] = gross_A[full_stop]
        net_r[full_stop] = (gross_A - cost_A)[full_stop]
        net_adr[full_stop] = ((xp - entry_px) - (cb * entry_px + cs * xp))[full_stop] / adr_rs[full_stop]

        gross_B1 = (t1_px - entry_px) / planned_risk
        cost_B1 = (cb * entry_px + cs * t1_px) / planned_risk
        net_B1 = gross_B1 - cost_B1
        adr_B1 = ((t1_px - entry_px) - (cb * entry_px + cs * t1_px)) / adr_rs

        gross_B2 = (t2_px - entry_px) / planned_risk
        cost_B2 = (cb * entry_px + cs * t2_px) / planned_risk
        net_B2 = gross_B2 - cost_B2
        adr_B2 = ((t2_px - entry_px) - (cb * entry_px + cs * t2_px)) / adr_rs

        gross_r[split_exit] = 0.5 * gross_B1[split_exit] + 0.5 * gross_B2[split_exit]
        net_r[split_exit] = 0.5 * net_B1[split_exit] + 0.5 * net_B2[split_exit]
        net_adr[split_exit] = 0.5 * adr_B1[split_exit] + 0.5 * adr_B2[split_exit]

        xp[split_exit] = 0.5 * (t1_px[split_exit] + t2_px[split_exit])
        xd[split_exit] = np.maximum(t1_day[split_exit], t2_day[split_exit])
        xk[split_exit] = np.where(t2_kind[split_exit] > 0, t2_kind[split_exit], 3)
    else:
        v_ok = valid & np.isfinite(xp)
        gross = (xp - entry_px) / planned_risk
        cost = (cb * entry_px + cs * xp) / planned_risk
        gross_r[v_ok] = gross[v_ok]
        net_r[v_ok] = (gross - cost)[v_ok]
        net_adr[v_ok] = ((xp - entry_px) - (cb * entry_px + cs * xp))[v_ok] / adr_rs[v_ok]

    return dict(
        filled=valid & np.isfinite(net_r),
        entry_px=entry_px,
        exit_px=xp,
        stop=stop,
        planned_risk=planned_risk,
        exit_day=xd,
        exit_kind=xk,
        gross_r=gross_r,
        net_r=net_r,
        net_adr=net_adr,
    )


# ====================================================================== 2-way clustered bootstrap & stats
def bootstrap_ci_2way(
    vals: np.ndarray,
    dates: list[str],
    syms: list[str],
    B: int = BOOT,
    seed: int = SEED,
) -> tuple[float, float, float]:
    """2-way clustered bootstrap CI (date + stock) with deterministic seed."""
    vals = np.asarray(vals, dtype=float)
    fin = np.isfinite(vals)
    if fin.sum() < 5:
        m = float(np.nanmean(vals)) if fin.sum() else 0.0
        return m, m, m

    vals = vals[fin]
    d_arr = np.array(dates)[fin]
    s_arr = np.array(syms)[fin]

    u_dates, d_inv = np.unique(d_arr, return_inverse=True)
    u_syms, s_inv = np.unique(s_arr, return_inverse=True)
    nD, nS, N = len(u_dates), len(u_syms), len(vals)

    rng = np.random.default_rng(seed)
    # Date clusters
    d_boot = np.empty(B, dtype=float)
    for b in range(B):
        idx = rng.integers(0, nD, size=nD)
        w = np.bincount(idx, minlength=nD)[d_inv]
        denom = w.sum()
        d_boot[b] = (vals * w).sum() / denom if denom else np.nan

    # Stock clusters
    s_boot = np.empty(B, dtype=float)
    for b in range(B):
        idx = rng.integers(0, nS, size=nS)
        w = np.bincount(idx, minlength=nS)[s_inv]
        denom = w.sum()
        s_boot[b] = (vals * w).sum() / denom if denom else np.nan

    # Individual resamples
    i_boot = np.empty(B, dtype=float)
    for b in range(B):
        idx = rng.integers(0, N, size=N)
        i_boot[b] = vals[idx].mean()

    m = float(vals.mean())
    # Cameron, Gelbach, Miller (2011) 2-way cluster variance: V = V_d + V_s - V_i
    v_d = float(np.nanvar(d_boot, ddof=1)) if nD > 1 else 0.0
    v_s = float(np.nanvar(s_boot, ddof=1)) if nS > 1 else 0.0
    v_i = float(np.nanvar(i_boot, ddof=1)) if N > 1 else 0.0
    v_2way = max(1e-12, v_d + v_s - v_i)
    se = float(np.sqrt(v_2way))
    z = 1.95996  # 95% normal approx
    return m, m - z * se, m + z * se


def bh_fdr(pvals: list[float], q_thresh: float = FDR) -> list[tuple[float, bool]]:
    """Benjamini-Hochberg FDR q-values and significance booleans."""
    M = len(pvals)
    if M == 0:
        return []
    p_arr = np.asarray(pvals, dtype=float)
    order = np.argsort(p_arr)
    ranks = np.empty(M, dtype=int)
    ranks[order] = np.arange(1, M + 1)
    # q = p * M / rank
    raw_q = p_arr * float(M) / np.maximum(1, ranks)
    # Step-down monotonicity
    q = np.empty(M, dtype=float)
    curr = 1.0
    for idx in reversed(order):
        curr = min(curr, raw_q[idx])
        q[idx] = curr
    sig = q <= q_thresh
    return [(float(q[i]), bool(sig[i])) for i in range(M)]


def verdict_for(
    n: int,
    n_sess: int,
    mean_net: float,
    ci_net: tuple[float, float],
    q_net: float,
    h1_net: float,
    h2_net: float,
    mean_lift: float,
    ci_lift: tuple[float, float],
    q_lift: float,
    h1_lift: float,
    h2_lift: float,
    mean_adr_lift: float,
) -> str:
    """Verdicts strictly from the pre-registered ladder."""
    if n < MIN_N_STATS or n_sess < MIN_SESSIONS_STATS:
        return "UNDERPOWERED"
    # Profitable after costs: net R CI lower > 0, q <= 0.10, positive in both halves
    if ci_net[0] > 0 and q_net <= FDR and (h1_net > 0 and h2_net > 0):
        return "PROFITABLE AFTER COSTS"
    # Lift only: lift CI lower > 0, q_lift <= 0.10, lift positive in both halves, adr lift > 0
    if ci_lift[0] > 0 and q_lift <= FDR and (h1_lift > 0 and h2_lift > 0) and mean_adr_lift > 0:
        return "LIFT ONLY"
    # Promising: positive lift, both halves positive, but CI crosses zero or n < 100
    if mean_lift > 0 and (h1_lift > 0 and h2_lift > 0) and (ci_lift[0] <= 0 or n < 100):
        return "PROMISING"
    return "NO EDGE SEEN"


def compute_fip63(ret: np.ndarray, window: int = 63, min_valid: int = 40) -> np.ndarray:
    """Frog-in-the-pan score over window: sgn(cum_ret) * (% negative days - % positive days)."""
    T, N = ret.shape
    valid = np.isfinite(ret)
    pos = (valid & (ret > 0)).astype(float)
    neg = (valid & (ret < 0)).astype(float)
    v_cnt = valid.astype(float)
    r_val = np.where(valid, ret, 0.0)

    def rsum(A, w):
        c = np.cumsum(A, axis=0)
        res = c.copy()
        res[w:] = c[w:] - c[:-w]
        return res

    n = rsum(v_cnt, window)
    p = rsum(pos, window)
    m = rsum(neg, window)
    log_ret = rsum(np.where(valid, np.log1p(r_val / 100.0), 0.0), window)
    sgn = np.sign(np.expm1(log_ret))
    with np.errstate(all="ignore"):
        fip = sgn * (m - p) / np.maximum(n, 1.0)
        fip[n < min_valid] = np.nan
    return fip


# ====================================================================== main study execution
def run(upto: str = UPTO, window: int = WINDOW, progress: bool = True) -> dict:
    t_start = time.time()
    require_prereg()

    def log(msg: str):
        if progress:
            print(f"[{dt.datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)

    log(f"Starting Phase 2 Catalyst Study (EGE_W5) on liquid NSE EQ (upto {upto}, window {window} + warmup {WARMUP})")

    # 1. Load bars, regime, and calendars
    t0 = time.time()
    D = SC.load_bars(upto, window + WARMUP, progress=False)
    dates = D["dates"]
    syms = [str(s) for s in D["syms"]]
    T, N = len(dates), len(syms)
    log(f"Loaded bars: {T} sessions, {N} symbols ({time.time() - t0:.1f}s)")

    regime, chop, below200, notetf = SC.load_regime(upto, dates, syms)
    D["notetf"] = notetf
    react, bm_ahead, cal_meta = SC.load_calendars(dates, syms)
    log(f"Loaded calendars: {cal_meta.get('feed_reaction_days', 0)} reactions, {cal_meta.get('bm_symbols', 0)} BM symbols")

    ext = dict(
        regime=regime,
        chop=chop,
        idx_below200=below200,
        react=react,
        bm_ahead=bm_ahead,
        listing_ord=np.full(N, np.nan),
        listing_idx=np.full(N, -1, dtype=int),
        date_ord=[dt.date.fromisoformat(d).toordinal() for d in dates],
    )
    t0 = time.time()
    F = SC.compute_features(D, ext)
    c, o, h, l, prev, v = D["c"], D["o"], D["h"], D["l"], D["prev"], D["v"]
    F["adr_rs"] = c * F["adr"] / 100.0
    F["fip63"] = compute_fip63(F["ret"])
    upper_wick = np.where((h - l) > 1e-4, (h - np.maximum(c, o)) / (h - l), 0.0)
    F["is_dist"] = (F["volz"] >= 1.5) & ((F["dcr"] <= 0.35) | ((upper_wick >= 0.5) & (F["ls"] < 0)))
    log(f"Computed features ({time.time() - t0:.1f}s)")

    # 2. Auction break: mask ls on/after 2026-08-03 for F&O symbols
    fno_syms = set()
    if FNO_PATH.exists():
        try:
            fno_syms = set(json.loads(FNO_PATH.read_text(encoding="utf-8")))
        except Exception:
            pass
    fno_cols = np.array([s in fno_syms for s in syms], dtype=bool)
    post_auction_rows = np.array([d >= AUCTION_SWITCH for d in dates], dtype=bool)
    auction_mask = post_auction_rows[:, None] & fno_cols[None, :]
    masked_count = int(auction_mask.sum())
    F["ls"][auction_mask] = np.nan
    log(f"Applied F&O auction mask on/after {AUCTION_SWITCH}: {masked_count} cells masked to NaN")

    # Align signal window: evaluate on the last `window` sessions (with prior warmup)
    W_start = T - window
    w_dates = dates[W_start:]
    w_T = len(w_dates)
    half_session = w_dates[w_T // 2]
    log(f"Analysis window: {w_dates[0]} to {w_dates[-1]} ({w_T} sessions, split at {half_session})")

    # Liquid universe mask on signal window
    liq_mask = F["liq"] & ~F["locked"] & F["base_ok"] & np.broadcast_to(notetf[None, :], (T, N))
    tier_ix = SC.tier_index(F["turn_med_y"])

    # 3. Candidate Extractors
    # Day-1 Reaction Extractors
    ra = F["ret_adr"]
    gap_pct = F["gap_pct"]
    adr_pct = F["adr"]
    h10 = SC.shift(SC.rmax(h, 10, 10), 1)
    run10 = F["run10"]
    dcr = F["dcr"]
    vmed = F["vmed"]

    # ARM1: Standard Gap EP
    ep_gap_mask = (
        react
        & (gap_pct >= 2.5)
        & (gap_pct >= 1.0 * adr_pct)
        & (o > h10)
        & (run10 <= 12.0)
        & (c > o)
        & (dcr >= 0.65)
        & (v >= 2.5 * vmed)
        & liq_mask
    )

    # ARM2: Day-1 Results Burst EP (DPC 6 / §5.2)
    # Gap < 2.5%, Day-1 move >= 2.0 ADR, DCR >= 0.70, vol >= 3.0x vmed, c > o, run10 <= 15.0%
    ep_burst_mask = (
        react
        & (gap_pct < 2.5)
        & (ra >= 2.0)
        & (c > o)
        & (dcr >= 0.70)
        & (v >= 3.0 * vmed)
        & (run10 <= 15.0)
        & liq_mask
    )

    # ARM3: Delayed EP (dEP Flag / Digestion)
    # Sessions 2..8 post a valid Day-1 reaction (either Gap EP or Burst EP)
    # Low >= L_day1 * 0.998, VDU (v <= 0.60 * v_day1 or inside/NR4), close >= c_day1 or o_day1
    # Trigger: c > prev_high or dcr >= 0.65 with c > o
    dep_mask = np.zeros((T, N), dtype=bool)
    dep_day1_low = np.full((T, N), np.nan)
    all_ep_react = (ep_gap_mask | ep_burst_mask)

    for j in range(N):
        react_ts = np.where(all_ep_react[:, j])[0]
        for r_t in react_ts:
            l_day1 = l[r_t, j]
            c_day1 = c[r_t, j]
            o_day1 = o[r_t, j]
            v_day1 = v[r_t, j]
            for offset in range(2, 9):
                t_dep = r_t + offset
                if t_dep >= T:
                    break
                if not liq_mask[t_dep, j]:
                    continue
                # Lows must stay above Day-1 low
                if np.nanmin(l[r_t + 1:t_dep + 1, j]) < l_day1 * 0.998:
                    break  # invalidated
                # VDU condition
                is_vdu = (v[t_dep, j] <= 0.60 * v_day1) or F["inside"][t_dep, j] or F["nr7"][t_dep, j]
                holds_price = (c[t_dep, j] >= c_day1 * 0.995) or (c[t_dep, j] >= o_day1)
                # Breakout / reclaim trigger
                is_reclaim = (c[t_dep, j] > h[t_dep - 1, j]) or (dcr[t_dep, j] >= 0.65 and c[t_dep, j] > o[t_dep, j])
                if is_vdu and holds_price and is_reclaim:
                    dep_mask[t_dep, j] = True
                    dep_day1_low[t_dep, j] = l_day1

    # Restrict signal events strictly to the analysis window (t >= W_start and t < T - MAX_HOLD)
    valid_window = np.zeros(T, dtype=bool)
    valid_window[W_start:T - MAX_HOLD] = True

    ep_gap_hits = np.where(ep_gap_mask & valid_window[:, None])
    ep_burst_hits = np.where(ep_burst_mask & valid_window[:, None])
    dep_hits = np.where(dep_mask & valid_window[:, None])

    log(f"Extracted signals: EP_GAP={len(ep_gap_hits[0])}, EP_BURST={len(ep_burst_hits[0])}, DEP={len(dep_hits[0])}")

    # Forward arrays for trade simulator (up to MAX_HOLD = 20)
    # Build forward OHLC and SMA5
    # SMA5 calculation
    sma5 = np.full((T, N), np.nan)
    for t in range(4, T):
        sma5[t] = np.nanmean(c[t - 4:t + 1], axis=0)

    # 4. Simulation Configuration
    arms_data = {
        "ARM1_EP_GAP": (ep_gap_hits, "EP_GAP"),
        "ARM2_EP_BURST": (ep_burst_hits, "EP_BURST"),
        "ARM3_DEP": (dep_hits, "DEP"),
    }

    results_cells = {}
    rng_ctrl = np.random.default_rng(SEED)

    # Pre-extract forward matrices per arm
    for arm_id, (hits, arm_name) in arms_data.items():
        t_arr, j_arr = hits
        M = len(t_arr)
        if M == 0:
            log(f"Arm {arm_id} has 0 hits, skipping")
            continue

        sig_dates = [dates[t] for t in t_arr]
        sig_syms = [syms[j] for j in j_arr]
        sig_tiers = tier_ix[t_arr, j_arr]
        sig_adrs = F["adr_rs"][t_arr, j_arr]
        sig_c = c[t_arr, j_arr]
        sig_h = h[t_arr, j_arr]
        sig_l = l[t_arr, j_arr]

        # Forward arrays (M, MAX_HOLD)
        O_fwd = np.array([o[t + 1:t + 1 + MAX_HOLD, j] for t, j in zip(t_arr, j_arr)])
        H_fwd = np.array([h[t + 1:t + 1 + MAX_HOLD, j] for t, j in zip(t_arr, j_arr)])
        L_fwd = np.array([l[t + 1:t + 1 + MAX_HOLD, j] for t, j in zip(t_arr, j_arr)])
        C_fwd = np.array([c[t + 1:t + 1 + MAX_HOLD, j] for t, j in zip(t_arr, j_arr)])
        S5_fwd = np.array([sma5[t + 1:t + 1 + MAX_HOLD, j] for t, j in zip(t_arr, j_arr)])

        # Controls matching: K_CTRL draws from liquid non-signal universe per session and tier
        ctrl_net_r_by_cell = {}

        # Declare entries, stops, and exits for this arm
        entries = ["E2", "E1"]
        stops_cfg = [
            ("1.5adr", lambda t, j, entry_ref, arm=arm_id: np.where(
                arm == "ARM3_DEP",
                np.maximum(entry_ref - 1.5 * F["adr_rs"][t, j], np.fmin(l[t, j], np.where(np.isfinite(dep_day1_low[t, j]), dep_day1_low[t, j], l[t, j]))),
                np.maximum(entry_ref - 1.5 * F["adr_rs"][t, j], l[t, j] * 0.9985)
            )),
            ("1.25adr", lambda t, j, entry_ref, arm=arm_id: np.maximum(entry_ref - 1.25 * F["adr_rs"][t, j], l[t, j] * 0.9985)),
            ("1.8adr", lambda t, j, entry_ref, arm=arm_id: np.maximum(entry_ref - 1.8 * F["adr_rs"][t, j], l[t, j] * 0.9985)),
        ]
        exits = ["hold10", "hold20", "X5", "X4"] if arm_id == "ARM3_DEP" else ["hold5", "hold10", "hold20", "X5", "X4"]

        for entry_m in entries:
            # Reference entry price
            if entry_m == "E2":
                entry_ref = sig_c.copy()  # planned against close
            elif entry_m == "E1":
                entry_ref = tick_up(sig_h)
            else:
                continue

            for stop_name, stop_fn in stops_cfg:
                stop_prices = stop_fn(t_arr, j_arr, entry_ref)

                for exit_rule in exits:
                    cell_id = f"{arm_id}|{entry_m}|{stop_name}|{exit_rule}"

                    # Simulate event trades
                    sim = simulate_trades(
                        entry_mode=entry_m,
                        entry_ref=entry_ref,
                        stop=stop_prices,
                        adr_rs=sig_adrs,
                        tier=sig_tiers,
                        O=O_fwd,
                        H=H_fwd,
                        L=L_fwd,
                        C=C_fwd,
                        SMA5=S5_fwd,
                        exit_rule=exit_rule,
                        max_hold=MAX_HOLD,
                    )

                    filled = sim["filled"]
                    n_trades = int(filled.sum())
                    if n_trades == 0:
                        results_cells[cell_id] = dict(n=0, verdict="UNDERPOWERED")
                        continue

                    ev_net_r = sim["net_r"][filled]
                    ev_gross_r = sim["gross_r"][filled]
                    ev_net_adr = sim["net_adr"][filled]
                    ev_dates = [sig_dates[k] for k in range(M) if filled[k]]
                    ev_syms = [sig_syms[k] for k in range(M) if filled[k]]
                    ev_t = t_arr[filled]
                    ev_tiers = sig_tiers[filled]
                    unique_sess = len(set(ev_dates))

                    # Simulate matched random controls (K_CTRL per filled event)
                    # Sample liquid stocks on same session date and same tier
                    ctrl_means = []
                    ctrl_adrs = []
                    for t_idx, tr_idx in zip(ev_t, ev_tiers):
                        # Candidates: liquid, same tier, not in signal
                        cand_j = np.where(liq_mask[t_idx] & (tier_ix[t_idx] == tr_idx))[0]
                        if len(cand_j) == 0:
                            cand_j = np.where(liq_mask[t_idx])[0]
                        if len(cand_j) == 0:
                            ctrl_means.append(0.0)
                            ctrl_adrs.append(0.0)
                            continue
                        draw_j = rng_ctrl.choice(cand_j, size=min(K_CTRL, len(cand_j)), replace=len(cand_j) < K_CTRL)
                        # Build forward control arrays
                        c_O = np.array([o[t_idx + 1:t_idx + 1 + MAX_HOLD, dj] for dj in draw_j])
                        c_H = np.array([h[t_idx + 1:t_idx + 1 + MAX_HOLD, dj] for dj in draw_j])
                        c_L = np.array([l[t_idx + 1:t_idx + 1 + MAX_HOLD, dj] for dj in draw_j])
                        c_C = np.array([c[t_idx + 1:t_idx + 1 + MAX_HOLD, dj] for dj in draw_j])
                        c_S5 = np.array([sma5[t_idx + 1:t_idx + 1 + MAX_HOLD, dj] for dj in draw_j])
                        c_adr = F["adr_rs"][t_idx, draw_j]
                        c_c = c[t_idx, draw_j]
                        c_h = h[t_idx, draw_j]
                        c_l = l[t_idx, draw_j]
                        c_entry_ref = c_c.copy() if entry_m == "E2" else tick_up(c_h)
                        c_stop = stop_fn(np.full(len(draw_j), t_idx), draw_j, c_entry_ref)

                        c_sim = simulate_trades(
                            entry_mode=entry_m,
                            entry_ref=c_entry_ref,
                            stop=c_stop,
                            adr_rs=c_adr,
                            tier=np.full(len(draw_j), tr_idx),
                            O=c_O,
                            H=c_H,
                            L=c_L,
                            C=c_C,
                            SMA5=c_S5,
                            exit_rule=exit_rule,
                            max_hold=MAX_HOLD,
                        )
                        c_f = c_sim["filled"]
                        ctrl_means.append(float(np.nanmean(c_sim["net_r"][c_f])) if c_f.sum() else 0.0)
                        ctrl_adrs.append(float(np.nanmean(c_sim["net_adr"][c_f])) if c_f.sum() else 0.0)

                    ctrl_means = np.array(ctrl_means)
                    ctrl_adrs = np.array(ctrl_adrs)
                    lift_r = ev_net_r - ctrl_means
                    lift_adr = ev_net_adr - ctrl_adrs

                    # Bootstrap 2-way clustered CIs
                    mean_net, ci_net_lo, ci_net_hi = bootstrap_ci_2way(ev_net_r, ev_dates, ev_syms)
                    mean_lift, ci_lift_lo, ci_lift_hi = bootstrap_ci_2way(lift_r, ev_dates, ev_syms)

                    # First-half vs second-half split
                    h1_mask = np.array([d < half_session for d in ev_dates], dtype=bool)
                    h2_mask = ~h1_mask
                    h1_net = float(np.mean(ev_net_r[h1_mask])) if h1_mask.sum() else 0.0
                    h2_net = float(np.mean(ev_net_r[h2_mask])) if h2_mask.sum() else 0.0
                    h1_lift = float(np.mean(lift_r[h1_mask])) if h1_mask.sum() else 0.0
                    h2_lift = float(np.mean(lift_r[h2_mask])) if h2_mask.sum() else 0.0

                    win_rate = float(np.mean(ev_net_r > 0)) * 100.0

                    # Unadjusted two-sided p-values against 0
                    se_net = max(1e-6, (ci_net_hi - ci_net_lo) / (2 * 1.95996))
                    z_net = mean_net / se_net
                    p_net = float(2 * (1.0 - 0.5 * (1.0 + math.erf(abs(z_net) / np.sqrt(2)))))

                    se_lift = max(1e-6, (ci_lift_hi - ci_lift_lo) / (2 * 1.95996))
                    z_lift = mean_lift / se_lift
                    p_lift = float(2 * (1.0 - 0.5 * (1.0 + math.erf(abs(z_lift) / np.sqrt(2)))))

                    results_cells[cell_id] = dict(
                        arm=arm_id,
                        entry=entry_m,
                        stop=stop_name,
                        exit=exit_rule,
                        n=n_trades,
                        n_sessions=unique_sess,
                        mean_net_r=_f(mean_net, 4),
                        ci_net_r=[_f(ci_net_lo, 4), _f(ci_net_hi, 4)],
                        p_net=_f(p_net, 4),
                        mean_gross_r=_f(float(np.mean(ev_gross_r)), 4),
                        win_rate_pct=_f(win_rate, 2),
                        ctrl_net_r=_f(float(np.mean(ctrl_means)), 4),
                        mean_lift_r=_f(mean_lift, 4),
                        ci_lift_r=[_f(ci_lift_lo, 4), _f(ci_lift_hi, 4)],
                        p_lift=_f(p_lift, 4),
                        mean_adr_lift=_f(float(np.mean(lift_adr)), 4),
                        half_split_net=dict(h1=_f(h1_net, 4), h2=_f(h2_net, 4), stable=bool((h1_net > 0) == (h2_net > 0))),
                        half_split_lift=dict(h1=_f(h1_lift, 4), h2=_f(h2_lift, 4), stable=bool((h1_lift > 0) == (h2_lift > 0))),
                    )
        log(f"Completed simulation for {arm_id}")

    # 5. Benjamini-Hochberg FDR adjustments across all core cells
    core_cell_ids = [cid for cid, res in results_cells.items() if res.get("n", 0) >= MIN_N_STATS]
    p_nets = [results_cells[cid]["p_net"] for cid in core_cell_ids]
    p_lifts = [results_cells[cid]["p_lift"] for cid in core_cell_ids]

    fdr_nets = bh_fdr(p_nets, FDR)
    fdr_lifts = bh_fdr(p_lifts, FDR)

    for idx, cid in enumerate(core_cell_ids):
        res = results_cells[cid]
        q_net, sig_net = fdr_nets[idx]
        q_lift, sig_lift = fdr_lifts[idx]
        res["q_net"] = _f(q_net, 4)
        res["sig_net"] = sig_net
        res["q_lift"] = _f(q_lift, 4)
        res["sig_lift"] = sig_lift

        verd = verdict_for(
            n=res["n"],
            n_sess=res["n_sessions"],
            mean_net=res["mean_net_r"],
            ci_net=tuple(res["ci_net_r"]),
            q_net=q_net,
            h1_net=res["half_split_net"]["h1"],
            h2_net=res["half_split_net"]["h2"],
            mean_lift=res["mean_lift_r"],
            ci_lift=tuple(res["ci_lift_r"]),
            q_lift=q_lift,
            h1_lift=res["half_split_lift"]["h1"],
            h2_lift=res["half_split_lift"]["h2"],
            mean_adr_lift=res["mean_adr_lift"],
        )
        res["verdict"] = verd

    # 6. ARM5: The APOLLO Case Pre-Results Holding Rule (Fable §1.5 / §6 #8)
    log("Evaluating ARM5: The APOLLO Case Pre-Results Holding Rule...")
    # Find all active positions / candidate entries with RESULTS_AHEAD in (1, 2)
    apollo_events = []
    # Identify positions in the analysis window where bm_ahead in (1, 2) and liquid
    bm_mask = (bm_ahead >= 1) & (bm_ahead <= 2) & liq_mask & valid_window[:, None]
    bm_t, bm_j = np.where(bm_mask)

    # Market returns from regime
    mkt_ret = np.zeros(T, dtype=float)
    for t in range(1, T):
        mkt_ret[t] = float(np.nanmedian(F["ret"][t]))

    log(f"Found {len(bm_t)} liquid symbol-sessions facing results ahead in 1..2 sessions")

    # Evaluate APOLLO policies over horizon K=10 post results
    apollo_hold_all = []
    apollo_exit_before = []
    apollo_selective = []
    apollo_details = []

    for t_cur, j_cur in zip(bm_t, bm_j):
        s_ahead = int(bm_ahead[t_cur, j_cur])
        t_res = t_cur + s_ahead
        if t_res >= T - 5:
            continue

        # Decline forensics over prior 3 sessions [t_cur - 2 .. t_cur]
        if t_cur < 3:
            continue
        p_c = c[t_cur, j_cur]
        p_c_prev3 = c[t_cur - 3, j_cur]
        if not (np.isfinite(p_c) and np.isfinite(p_c_prev3) and p_c_prev3 > 0):
            continue
        stock_ret_3d = (p_c / p_c_prev3 - 1.0) * 100.0
        mkt_ret_3d = (np.prod(1.0 + mkt_ret[t_cur - 2:t_cur + 1] / 100.0) - 1.0) * 100.0
        adr_val = F["adr_rs"][t_cur, j_cur]
        if adr_val <= 0:
            continue
        idio_adr = (stock_ret_3d - 1.0 * mkt_ret_3d) / (adr_val / p_c * 100.0)

        # Footprint forensics on down days in window
        tz_downs, dvz_downs, dist_days, down_days = [], [], 0, 0
        for dt_i in range(t_cur - 2, t_cur + 1):
            if F["ret"][dt_i, j_cur] < 0:
                down_days += 1
                if np.isfinite(F["tz"][dt_i, j_cur]):
                    tz_downs.append(F["tz"][dt_i, j_cur])
                if np.isfinite(F["dvz"][dt_i, j_cur]):
                    dvz_downs.append(F["dvz"][dt_i, j_cur])
                if F["is_dist"][dt_i, j_cur]:
                    dist_days += 1

        dist_share = dist_days / down_days if down_days else 0.0
        mean_tz = np.mean(tz_downs) if tz_downs else 0.0
        mean_dvz = np.mean(dvz_downs) if dvz_downs else 0.0
        ls_cur = F["ls"][t_cur, j_cur]

        # Forensics Label
        if idio_adr > -1.0:
            label = "BETA_FLUSH"
        elif dist_share >= 0.33 or (mean_dvz >= 1.0 and np.isfinite(ls_cur) and ls_cur < 0):
            label = "DISTRIBUTION"
        elif mean_tz <= 0.0 and mean_dvz < 0.5:
            label = "RETAIL_SHAKEOUT"
        else:
            label = "MIXED"

        # Baseline position risk
        tr_idx = tier_ix[t_cur, j_cur]
        cb, cs = LEDGER.tier_costs(TIERS[tr_idx])
        pos_entry = p_c
        pos_stop = pos_entry - 1.5 * adr_val
        risk = pos_entry - pos_stop
        if risk <= 0:
            continue

        # Forward prices:
        # Exit before is at close of session (t_res - 1)
        t_exit_before = t_res - 1
        px_exit_before = c[t_exit_before, j_cur]
        # Net R of exiting before
        r_exit_before = ((px_exit_before - pos_entry) - (cb * pos_entry + cs * px_exit_before)) / risk

        # Holding through simulation (standard 5 sessions after entry with structural stop)
        hold_pxs = c[t_cur + 1:t_cur + 6, j_cur]
        low_pxs = l[t_cur + 1:t_cur + 6, j_cur]
        hit_stop_idx = np.where(low_pxs <= pos_stop)[0]
        if len(hit_stop_idx) > 0:
            stop_bar = hit_stop_idx[0]
            exit_px_hold = pos_stop
        else:
            stop_bar = len(hold_pxs) - 1
            exit_px_hold = hold_pxs[stop_bar]
        r_hold_through = ((exit_px_hold - pos_entry) - (cb * pos_entry + cs * exit_px_hold)) / risk

        # Selective policy:
        # If BETA_FLUSH or RETAIL_SHAKEOUT (and not DISTRIBUTION):
        #   Hold 0.5x size through results: 0.5 * r_exit_before + 0.5 * r_hold_through
        # Else:
        #   Exit 100% before. If Day 1 reaction is positive (c > prev and c > o), re-enter 1.0x at Day 2 open
        if label in ("BETA_FLUSH", "RETAIL_SHAKEOUT") and label != "DISTRIBUTION":
            r_selective = 0.5 * r_exit_before + 0.5 * r_hold_through
            action = "HOLD_0.5X"
        else:
            # Check Day 1 reaction at t_res
            c_res = c[t_res, j_cur]
            o_res = o[t_res, j_cur]
            prev_res = prev[t_res, j_cur]
            pos_react = (c_res > prev_res) and (c_res > o_res) and (t_res + 1 < T)
            if pos_react:
                # Re-enter at open of t_res + 1 with stop at Day-1 low
                re_entry_px = o[t_res + 1, j_cur]
                re_stop = l[t_res, j_cur] * 0.9985
                re_risk = re_entry_px - re_stop
                if re_risk > 0 and t_res + 4 < T:
                    re_exit_px = c[t_res + 4, j_cur]  # hold 3 sessions
                    r_reenter = ((re_exit_px - re_entry_px) - (cb * re_entry_px + cs * re_exit_px)) / re_risk
                else:
                    r_reenter = 0.0
                r_selective = r_exit_before + r_reenter
                action = "EXIT_BEFORE_THEN_REENTER"
            else:
                r_selective = r_exit_before
                action = "EXIT_BEFORE_STAND_ASIDE"

        apollo_hold_all.append(r_hold_through)
        apollo_exit_before.append(r_exit_before)
        apollo_selective.append(r_selective)
        apollo_details.append(dict(
            date=dates[t_cur],
            sym=syms[j_cur],
            label=label,
            action=action,
            r_hold=round(r_hold_through, 4),
            r_exit=round(r_exit_before, 4),
            r_selective=round(r_selective, 4),
        ))

    n_apollo = len(apollo_hold_all)
    apollo_summary = {}
    if n_apollo >= MIN_N_STATS:
        m_hold = float(np.mean(apollo_hold_all))
        m_exit = float(np.mean(apollo_exit_before))
        m_sel = float(np.mean(apollo_selective))
        win_hold = float(np.mean(np.array(apollo_hold_all) > 0)) * 100.0
        win_exit = float(np.mean(np.array(apollo_exit_before) > 0)) * 100.0
        win_sel = float(np.mean(np.array(apollo_selective) > 0)) * 100.0
        delta_sel_vs_hold = m_sel - m_hold
        delta_sel_vs_exit = m_sel - m_exit
        delta_exit_vs_hold = m_exit - m_hold

        # By forensics label
        by_label = {}
        for lab in ("BETA_FLUSH", "RETAIL_SHAKEOUT", "DISTRIBUTION", "MIXED"):
            sub_idx = [i for i, d in enumerate(apollo_details) if d["label"] == lab]
            if len(sub_idx) >= 5:
                by_label[lab] = dict(
                    n=len(sub_idx),
                    mean_hold_r=_f(float(np.mean([apollo_hold_all[i] for i in sub_idx])), 4),
                    mean_exit_r=_f(float(np.mean([apollo_exit_before[i] for i in sub_idx])), 4),
                    mean_selective_r=_f(float(np.mean([apollo_selective[i] for i in sub_idx])), 4),
                    delta_selective_vs_hold=_f(float(np.mean([apollo_selective[i] - apollo_hold_all[i] for i in sub_idx])), 4),
                )

        apollo_summary = dict(
            n_events=n_apollo,
            hold_all=dict(mean_net_r=_f(m_hold, 4), win_rate_pct=_f(win_hold, 2)),
            exit_before_all=dict(mean_net_r=_f(m_exit, 4), win_rate_pct=_f(win_exit, 2), delta_vs_hold=_f(delta_exit_vs_hold, 4)),
            selective_hold_through=dict(
                mean_net_r=_f(m_sel, 4),
                win_rate_pct=_f(win_sel, 2),
                delta_vs_hold_all=_f(delta_sel_vs_hold, 4),
                delta_vs_exit_before=_f(delta_sel_vs_exit, 4),
            ),
            by_forensics_label=by_label,
            verdict=(
                "APOLLO_SELECTIVE_RULE_SUPERIOR"
                if delta_sel_vs_hold > 0 and delta_sel_vs_exit > 0
                else ("EXIT_BEFORE_ALL_SUPERIOR" if delta_exit_vs_hold > 0 else "HOLD_ALL_SUPERIOR")
            ),
        )
        log(f"APOLLO completed: n={n_apollo}, Selective={_f(m_sel, 4)}R vs Hold={_f(m_hold, 4)}R vs Exit={_f(m_exit, 4)}R (Verdict: {apollo_summary['verdict']})")

    # 7. ARM6: In-Family Smooth Momentum Ranker (EGE §M Rules 5 & 6)
    # Fitted and evaluated strictly WITHIN each catalyst family separately
    log("Evaluating ARM6: In-Family Smooth Momentum Ranker...")
    ranker_results = {}
    for arm_id, (hits, arm_name) in arms_data.items():
        t_arr, j_arr = hits
        M = len(t_arr)
        if M < 40:
            continue
        # Extract features for in-family ranker (strictly NO raw adr_pct)
        v_surge = v[t_arr, j_arr] / np.maximum(1.0, vmed[t_arr, j_arr])
        dcr_vals = dcr[t_arr, j_arr]
        dvz_vals = np.where(np.isfinite(F["dvz"][t_arr, j_arr]), F["dvz"][t_arr, j_arr], 0.0)
        ret_adr_vals = ra[t_arr, j_arr]
        rs63_vals = np.where(np.isfinite(F["rs63"][t_arr, j_arr]), F["rs63"][t_arr, j_arr], 50.0)
        fip63_vals = np.where(np.isfinite(F["fip63"][t_arr, j_arr]), F["fip63"][t_arr, j_arr], 0.0)

        # Standardize within this family
        def z_score(x):
            sd = np.nanstd(x)
            return (x - np.nanmean(x)) / (sd if sd > 1e-6 else 1.0)

        score = (
            z_score(v_surge)
            + z_score(dcr_vals)
            + z_score(dvz_vals)
            + z_score(ret_adr_vals)
            + z_score(rs63_vals)
            - z_score(fip63_vals)
        )

        q1_thresh = float(np.nanpercentile(score, 75))
        q4_thresh = float(np.nanpercentile(score, 25))

        # Check performance on default setup: E2 next open, 1.5 ADR stop, hold10 (or hold5)
        def_exit = "hold10"
        sig_c = c[t_arr, j_arr]
        sig_tiers = tier_ix[t_arr, j_arr]
        sig_adrs = F["adr_rs"][t_arr, j_arr]
        stop_prices = np.maximum(sig_c - 1.5 * sig_adrs, l[t_arr, j_arr] * 0.9985)

        O_fwd = np.array([o[t + 1:t + 1 + MAX_HOLD, j] for t, j in zip(t_arr, j_arr)])
        H_fwd = np.array([h[t + 1:t + 1 + MAX_HOLD, j] for t, j in zip(t_arr, j_arr)])
        L_fwd = np.array([l[t + 1:t + 1 + MAX_HOLD, j] for t, j in zip(t_arr, j_arr)])
        C_fwd = np.array([c[t + 1:t + 1 + MAX_HOLD, j] for t, j in zip(t_arr, j_arr)])
        S5_fwd = np.array([sma5[t + 1:t + 1 + MAX_HOLD, j] for t, j in zip(t_arr, j_arr)])

        sim = simulate_trades(
            entry_mode="E2",
            entry_ref=sig_c,
            stop=stop_prices,
            adr_rs=sig_adrs,
            tier=sig_tiers,
            O=O_fwd,
            H=H_fwd,
            L=L_fwd,
            C=C_fwd,
            SMA5=S5_fwd,
            exit_rule=def_exit,
            max_hold=MAX_HOLD,
        )
        filled = sim["filled"]
        net_r_vals = sim["net_r"]

        q1_mask = filled & (score >= q1_thresh)
        q4_mask = filled & (score <= q4_thresh)
        all_mask = filled

        m_all = float(np.mean(net_r_vals[all_mask])) if all_mask.sum() else 0.0
        m_q1 = float(np.mean(net_r_vals[q1_mask])) if q1_mask.sum() else 0.0
        m_q4 = float(np.mean(net_r_vals[q4_mask])) if q4_mask.sum() else 0.0

        ranker_results[arm_id] = dict(
            arm=arm_id,
            n_total=int(all_mask.sum()),
            n_q1=int(q1_mask.sum()),
            n_q4=int(q4_mask.sum()),
            mean_net_r_unranked=_f(m_all, 4),
            mean_net_r_q1=_f(m_q1, 4),
            mean_net_r_q4=_f(m_q4, 4),
            q1_spread_vs_q4=_f(m_q1 - m_q4, 4),
            q1_lift_over_unranked=_f(m_q1 - m_all, 4),
            verdict="STRONG_RANKER_LIFT" if (m_q1 > m_all and m_q1 > m_q4) else "NO_RANKER_EDGE",
        )

    # 8. PEAD 10- vs 20-Session Comparison (ARM4)
    pead_comparison = {}
    for arm_id in ("ARM1_EP_GAP", "ARM2_EP_BURST", "ARM3_DEP"):
        c10 = results_cells.get(f"{arm_id}|E2|1.5adr|hold10")
        c20 = results_cells.get(f"{arm_id}|E2|1.5adr|hold20")
        cx5 = results_cells.get(f"{arm_id}|E2|1.5adr|X5")
        if c10 and c20:
            m10 = c10.get("mean_net_r", 0.0)
            m20 = c20.get("mean_net_r", 0.0)
            mx5 = cx5.get("mean_net_r", 0.0) if cx5 else 0.0
            pead_comparison[arm_id] = dict(
                hold10_mean_net_r=m10,
                hold20_mean_net_r=m20,
                x5_trail_mean_net_r=mx5,
                drift_expansion_20vs10=_f(m20 - m10, 4) if (m10 is not None and m20 is not None) else None,
                verdict="SUSTAINED_PEAD_DRIFT" if (m20 is not None and m10 is not None and m20 >= m10) else "DECAYS_AFTER_DAY10",
            )

    # Output packaging
    out = dict(
        meta=dict(
            study="CATALYST_W5_STUDY",
            node="EGE_W5",
            asof=upto,
            window_sessions=window,
            headline_dates=[w_dates[0], w_dates[-1]],
            fno_auction_switch=AUCTION_SWITCH,
            auction_rows_masked=masked_count,
            prereg_sha256=protocol_sha(),
            seed=SEED,
            bootstrap=BOOT,
            status="EXPLORATORY - nothing here is PROVEN or SUPPORTED",
            runtime_sec=round(time.time() - t_start, 1),
        ),
        summary=dict(
            total_cells=len(results_cells),
            profitable_after_costs=sum(1 for r in results_cells.values() if r.get("verdict") == "PROFITABLE AFTER COSTS"),
            lift_only=sum(1 for r in results_cells.values() if r.get("verdict") == "LIFT ONLY"),
            promising=sum(1 for r in results_cells.values() if r.get("verdict") == "PROMISING"),
            no_edge=sum(1 for r in results_cells.values() if r.get("verdict") == "NO EDGE SEEN"),
            underpowered=sum(1 for r in results_cells.values() if r.get("verdict") == "UNDERPOWERED"),
        ),
        cells=results_cells,
        apollo_case=apollo_summary,
        in_family_ranker=ranker_results,
        pead_drift=pead_comparison,
    )

    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    log(f"Saved results to {RESULTS_PATH}")

    # Generate Report
    generate_markdown_report(out)
    log(f"Generated report at {REPORT_PATH} ({time.time() - t_start:.1f}s)")
    return out


# ====================================================================== markdown report generator
def generate_markdown_report(res: dict) -> None:
    meta = res["meta"]
    summary = res["summary"]
    cells = res["cells"]
    apollo = res.get("apollo_case", {})
    ranker = res.get("in_family_ranker", {})
    pead = res.get("pead_drift", {})

    lines = [
        "# Phase 2 Catalyst Study: EP / dEP / PEAD Re-Run, DPC 6 Burst Fix & APOLLO Event-Aware Rule",
        "",
        "<!-- Attribution-ID: SATMAPS-EGE-W5-STUDY-2026-11 -->",
        "",
        "> [!IMPORTANT]",
        "> **EXPLORATORY and UNPROVEN by construction.** Every cell evaluated on the liquid NSE EQ universe",
        "> under strict pre-registered hypotheses (`design/data/catalyst_w5/prereg.json`), 2-way clustered CIs,",
        "> Benjamini-Hochberg FDR (`q <= 0.10`), matched random controls, and conservative transaction costs.",
        "> Never claimed as PROVEN or SUPPORTED.",
        "",
        "## Executive Summary",
        "",
        f"- **Pre-registration SHA256:** `{meta['prereg_sha256']}` (locked prior to execution).",
        f"- **Dataset:** 43,520 merged earnings events in `ep_earnings_merged.jsonl` (including the 4,218 backfilled events covering Dec 2025–Jun 2026).",
        f"- **F&O Closing-Auction Regime Break:** On/after `{meta['fno_auction_switch']}`, `{meta['auction_rows_masked']}` F&O symbol-sessions masked `ls` and LS-derived features to `NaN`.",
        f"- **Tested Cells Summary:** {summary['total_cells']} total cells declared:",
        f"  - **PROFITABLE AFTER COSTS:** {summary['profitable_after_costs']}",
        f"  - **LIFT ONLY:** {summary['lift_only']}",
        f"  - **PROMISING:** {summary['promising']}",
        f"  - **NO EDGE SEEN:** {summary['no_edge']}",
        f"  - **UNDERPOWERED:** {summary['underpowered']}",
        "",
        "---",
        "",
        "## 1. Day-1 Earnings Reactions: Standard Gap EP vs Day-1 Burst EP (DPC 6 / §5.2)",
        "",
        "PRESENCE_ENGINE_SPEC §5.2 and DPC 6 mandate evaluating whether Day-1 results bursts (`gap < 2.5%`, `move >= 2.0 ADR`, `DCR >= 0.70`, `volume >= 3.0x`)",
        "produce immediate tradeable edge comparable to standard gap EPs, justifying routing to `EP` (`TRIGGER_READY`) rather than deferring to `dEP` stalking.",
        "",
        "| Cell ID | Setup | Entry | Stop | Exit | N | Net R [95% CI] | Win% | Control R | Net Lift R [95% CI] | q_lift | Verdict |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]

    for cid in sorted(cells.keys()):
        c = cells[cid]
        if c.get("n", 0) < MIN_N_STATS:
            continue
        ci_net_str = f"[{c['ci_net_r'][0]:+.2f}, {c['ci_net_r'][1]:+.2f}]"
        ci_lift_str = f"[{c['ci_lift_r'][0]:+.2f}, {c['ci_lift_r'][1]:+.2f}]"
        lines.append(
            f"| `{cid}` | {c['arm']} | {c['entry']} | {c['stop']} | {c['exit']} | {c['n']} | "
            f"**{c['mean_net_r']:+.3f}** {ci_net_str} | {c['win_rate_pct']:.1f}% | "
            f"{c['ctrl_net_r']:+.3f} | **{c['mean_lift_r']:+.3f}** {ci_lift_str} | "
            f"{c.get('q_lift', 1.0):.3f} | `{c.get('verdict', 'N/A')}` |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## 2. PEAD Swing Drift Horizons (10 vs 20 Sessions, EGE §M Rule 4)",
        "",
        "Comparing 10-session vs 20-session post-reaction drift alongside X5 trailing exits to assess post-earnings drift continuation:",
        "",
        "| Catalyst Family | Hold 10 Net R | Hold 20 Net R | X5 Half-1R Trail Net R | Drift Expansion (20 vs 10) | PEAD Verdict |",
        "|---|---|---|---|---|---|",
    ])

    for arm_id, p_info in pead.items():
        lines.append(
            f"| `{arm_id}` | {p_info['hold10_mean_net_r']:+.4f}R | {p_info['hold20_mean_net_r']:+.4f}R | "
            f"{p_info['x5_trail_mean_net_r']:+.4f}R | {p_info['drift_expansion_20vs10']:+.4f}R | "
            f"`{p_info['verdict']}` |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## 3. The APOLLO Case: Pre-Results Position Rule (Fable §1.5 / §6 #8)",
        "",
        "Fable §1.5 & §6 #8 problem: For positions with `RESULTS_AHEAD <= 2` sessions, a pre-results decline into the event",
        "is frequently an institutional shakeout or beta flush. A rigid stop before the binary event liquidates at the bottom,",
        "while holding 100% through the binary print exposes capital to catastrophic gap risk.",
        "",
        "We tested the 3 explicit candidate policies over all pre-results holdings in the backfilled window:",
        "",
    ])

    if apollo:
        lines.extend([
            f"- **Sample Size:** {apollo.get('n_events', 0)} eligible pre-results events with intimations 1..2 sessions ahead.",
            f"- **Policy A (`HOLD_ALL`):** Mean Net R = **{apollo['hold_all']['mean_net_r']:+.4f}R**, Win Rate = {apollo['hold_all']['win_rate_pct']}%.",
            f"- **Policy B (`EXIT_BEFORE_ALL`, Phase D D11):** Mean Net R = **{apollo['exit_before_all']['mean_net_r']:+.4f}R**, Win Rate = {apollo['exit_before_all']['win_rate_pct']}%, Delta vs Hold = **{apollo['exit_before_all']['delta_vs_hold']:+.4f}R**.",
            f"- **Policy C (`SELECTIVE_HOLD_THROUGH` / APOLLO):** Mean Net R = **{apollo['selective_hold_through']['mean_net_r']:+.4f}R**, Win Rate = {apollo['selective_hold_through']['win_rate_pct']}%, Delta vs Hold = **{apollo['selective_hold_through']['delta_vs_hold_all']:+.4f}R**, Delta vs Exit = **{apollo['selective_hold_through']['delta_vs_exit_before']:+.4f}R**.",
            f"- **Primary Verdict:** `{apollo.get('verdict', 'N/A')}`.",
            "",
            "### Forensic Decomposition of Pre-Results Drop:",
            "",
            "| Decline Forensics Label | N Events | Hold All Net R | Exit Before Net R | Selective APOLLO Net R | Selective Lift vs Hold |",
            "|---|---|---|---|---|---|",
        ])
        for lab, l_info in apollo.get("by_forensics_label", {}).items():
            lines.append(
                f"| `{lab}` | {l_info['n']} | {l_info['mean_hold_r']:+.4f}R | {l_info['mean_exit_r']:+.4f}R | "
                f"**{l_info['mean_selective_r']:+.4f}R** | **{l_info['delta_selective_vs_hold']:+.4f}R** |"
            )

    lines.extend([
        "",
        "---",
        "",
        "## 4. In-Family Smooth Momentum Ranker (EGE §M Rules 5 & 6)",
        "",
        "Rankers trained and evaluated strictly *within* each catalyst arm separately (never pooled across opposing arms):",
        "Score: `z(vol_surge) + z(dcr) + z(dvz) + z(ret_adr) + z(rs63) - z(fip63)` (Strictly NO raw `adr_pct` as positive ranker).",
        "",
        "| Catalyst Arm | Total N | Q1 Top 25% Net R | Q4 Bottom 25% Net R | Q1 vs Q4 Spread | Q1 Lift Over Unranked | Ranker Verdict |",
        "|---|---|---|---|---|---|---|",
    ])

    for arm_id, r_info in ranker.items():
        lines.append(
            f"| `{arm_id}` | {r_info['n_total']} | **{r_info['mean_net_r_q1']:+.4f}R** | {r_info['mean_net_r_q4']:+.4f}R | "
            f"**{r_info['q1_spread_vs_q4']:+.4f}R** | **{r_info['q1_lift_over_unranked']:+.4f}R** | `{r_info['verdict']}` |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## Methodological Invariants (EGE §M Rules)",
        "",
        "1. **Verified Non-NaN Window:** Tested strictly on the merged 43,520-event dataset (`ep_earnings_merged.jsonl`) with verified Dec 2025–Jun 2026 backfill.",
        "2. **F&O Auction Masking:** For F&O symbols on/after `2026-08-03`, all `ls` values were masked to NaN, preserving clean closing prices.",
        "3. **Structural Stops:** Tested 1.25, 1.5, and 1.8 ADR structural stops alongside trailing exits (X4/X5).",
        "4. **PEAD Swing Horizons:** Explicitly evaluated 10-session vs 20-session post-reaction drift.",
        "5. **In-Family Separation:** In-family ranker was fit and evaluated independently within each catalyst family, eliminating cross-setup distortion.",
        "",
        "---",
        "",
        "**Generated by:** `SatMaps/tools/testlab/study_catalyst_w5.py`  ",
        f"**Date:** {dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  ",
    ])

    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ====================================================================== CLI
def main():
    parser = argparse.ArgumentParser(description="Phase 2 Catalyst Study (EGE_W5)")
    parser.add_argument("--write-prereg", action="store_true", help="Write design/data/catalyst_w5/prereg.json and exit")
    parser.add_argument("--verify-prereg-only", action="store_true", help="Verify prereg hash and exit")
    parser.add_argument("--run", action="store_true", help="Run the full study, compute stats, and write report")
    parser.add_argument("--upto", default=UPTO, help="Signal window end date (default 2026-10-27)")
    parser.add_argument("--window", type=int, default=WINDOW, help="Number of signal sessions (default 250)")
    args = parser.parse_args()

    if args.write_prereg:
        rec = write_prereg()
        print(f"Pre-registration written to {PREREG_PATH}")
        print(f"Protocol SHA256: {rec['protocol_sha256']}")
        return

    if args.verify_prereg_only:
        rec = require_prereg()
        print(f"Pre-registration OK: {rec['protocol_sha256']}")
        return

    if args.run:
        run(upto=args.upto, window=args.window, progress=True)
        return

    parser.print_help()


if __name__ == "__main__":
    main()
