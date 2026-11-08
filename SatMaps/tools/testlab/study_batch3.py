"""Batch 3 strategy-queue study (design/BATCH3_STUDY_2026-11.md). Families F14, F07, F09 (F15 DEFERRED: no index-event member data).

EXPLORATORY by construction. Verdict labels are ONLY: PROFITABLE AFTER COSTS / LIFT ONLY / NO EDGE SEEN. Never PROVEN.

Shared machinery is imported read-only from study_batch2.py (simulator, cost ledger, matched controls, cluster CIs, BH-FDR, verdicts,
feature builder from study_candidates.py). This file adds the Batch 3 event definitions, the native-stop rule, the pre-registration with
script and helper hash checks, and an append-only runs.log.

Families (design/research/strategy_queue.json Batch 3; design/research/MASTER_STRATEGY_CATALOGUE_2026-11.md section A):
  F14 UNDISCLOSED_ACCUMULATION  discovery window. Footprint fields from study_candidates.compute_features, validated against
                                 web/tools/footprint.py (validate_against_repo). Arms: single-day spike, >=2 of 5 sessions, spike + coil.
  F07 MOMENTUM_BURST            discovery window. 4% / 1.5 ADR / 2 ADR burst up on volume, first-burst dial, upper-circuit proxy.
  F09 PRE_EVENT_SPECULATION     LOCKED-YEAR EXPLORATORY ONLY. Results dates admissible only when the intimation timestamp precedes the
                                 entry open (announcements.jsonl BOARD_MEETING rows exist from 2025-12). results_backfill.jsonl publishes
                                 every row on its filing day, so it yields no admissible date (reported in coverage).
  F15 FORCED_FLOW_CALENDAR      DEFERRED (missing data): index_events.jsonl has 4 seeded member lists out of 473 releases.

Mandatory rules (design/EDGE_GENERATION_ENGINE_PLAN_2026-10-31.md section M): feed coverage windows only; structural stops clipped to
1.25-1.8 ADR; native stop clipped to 1.25-1.5 ADR (never <= 1.0 ADR); 10-20 session holds and trails next to the short exits; rank within
a family only; R and ADR units; F&O closing-auction rule (close features NaN for F&O stocks on/after 2026-08-03, handled in study_batch2).

Discovery window 2023-11-01 .. 2025-10-31 (bars loaded only up to 2025-10-31). The locked year 2025-11-01 .. 2026-10-27 is read by the
F09 exploratory section and by the descriptive F14 case table only; it is never used for selection.
"""
from __future__ import annotations

import argparse
import bisect
import datetime as dt
import hashlib
import json
import re
import sys
import time
import zlib
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import study_batch2 as B2  # noqa: E402  (read-only shared helpers)

SC = B2.SC
ROOT = B2.ROOT
OUT_DIR = ROOT / "design" / "data" / "batch3"
PREREG_PATH = OUT_DIR / "prereg.json"
RESULTS_PATH = OUT_DIR / "results.json"
RUNS_LOG = OUT_DIR / "runs.log"
REPORT_PATH = ROOT / "design" / "BATCH3_STUDY_2026-11.md"
CACHE_DIR = OUT_DIR / "_cache"
ANN_PATH = B2.FEEDS / "announcements.jsonl"
RESULTS_BF_PATH = B2.FEEDS / "results_backfill.jsonl"
CASE_NAMES = ["ACUTAAS", "HILINFRA", "ONESOURCE"]
WARM_FROM = "2024-10-01"                # locked-year panels start ~260 sessions before 2025-11-01 (Batch 2 warm-up convention)
CASE_DATE_END = "2026-10-27"            # first day of the event move; flags are read strictly before it

DISC_START, DISC_END = B2.DISC_START, B2.DISC_END
LOCK_START, LOCK_END = B2.LOCK_START, B2.LOCK_END
WARMUP, MAX_K, SEED, BOOT, FDR, MIN_N, MIN_SESS, K_CTRL = B2.WARMUP, B2.MAX_K, B2.SEED, B2.BOOT, B2.FDR, B2.MIN_N, B2.MIN_SESS, B2.K_CTRL
TIERS = B2.TIERS
TICK = B2.TICK
SC_LO, SC_HI = 1.25, 1.8                 # structural stop clip (ADR), as Batch 2
NAT_LO, NAT_HI = 1.25, 1.5               # native stop distance clip (ADR): never <= 1.0 ADR
COOLDOWN3 = {"F14": 10, "F07": 5, "F09": 1}

# F14 footprint thresholds (registered before outcomes; dvz / tz are the study_candidates footprint z-scores)
F14_DVZ = 2.0                            # single-day delivery z at or above
F14_TZ = 1.0                             # single-day ticket z at or above
MUTED_ADR = 0.5                          # muted price: |return| below 0.5 ADR
F14_PERSIST_N, F14_PERSIST_MIN = 5, 2    # >= 2 spike-muted sessions in the last 5 (today included)
F14_COIL_TZ, F14_COIL_DVZ, F14_COIL_RANGE = 1.5, 1.5, 1.1   # EGE plan T3 COIL_TICKETS: NR7 or inside, coil3 <= 1.1 ADR
# F07 burst thresholds
F07_PCT = 4.0                            # percent
F07_ADR_LO, F07_ADR_HI = 1.5, 2.0
F07_DCR = 0.7                            # close in top 30% of the range
F07_CLOSE_HIGH = 0.999                   # upper-circuit proxy: close at the session high on a >= 4% day (true locks are excluded from the pool)
F07_FIRST_LOOKBACK = 20                  # first 4% burst = no 4% burst in the prior 20 sessions
# F09 pre-results entry
F09_LEAD = 4                             # E2 entry = open of the session 4 before results; signal = close of the session 5 before
F09_VOL_Z = 1.0                          # fixed volume-z threshold (the queue's top tercile needs the locked-year distribution: not used)
F09_EXITS = ["HOLD4", "HOLD5", "HOLD10", "HOLD20"]     # HOLD4 = close of d-1; HOLD5 = close of the results day
EXITS_F14_F07 = ["HOLD1", "HOLD2", "HOLD3", "HOLD10", "HOLD20", "EMA10", "EMA21", "SWING", "X4", "X5"]

ARMS_F14 = ["F14_A1_SINGLE", "F14_A2_PERSIST5", "F14_A3_SPIKE_COIL"]
ARMS_F07 = ["F07_4PCT", "F07_1P5ADR", "F07_2ADR", "F07_4PCT_FIRST", "F07_CLOSE_HIGH"]
ARMS_F09 = ["F09_BASE", "F09_VOL1"]
KEEP_F64 = {"sma5", "ema10", "ema21", "rl5", "ret", "ret_adr", "dcr", "dcr_safe", "ls", "adr"}   # prices and exit / stop inputs stay float64


# ====================================================================== declared cells
def declared_cells3() -> list[dict]:
    cells: list[dict] = []

    def add(section, fam, arm, entries, exits, stops, kind="trade"):
        for e in entries:
            for x in exits:
                for s in stops:
                    cells.append(dict(cell_id=f"{arm}|{e}|{x}|{s}", section=section, family=fam, arm=arm, entry=e, exit=x, stop=s, kind=kind))

    for arm in ARMS_F14:
        add("discovery", "F14", arm, ["E2"], EXITS_F14_F07, ["SC", "NAT"])
    for arm in ARMS_F07:
        add("discovery", "F07", arm, ["E1", "E2"], EXITS_F14_F07, ["SC", "NAT"])
    for arm in ARMS_F09:
        add("locked_exploratory", "F09", arm, ["E2"], F09_EXITS, ["SC", "NAT"])
    ids = [c["cell_id"] for c in cells]
    assert len(ids) == len(set(ids)), "duplicate cell ids"
    return cells


# ====================================================================== pre-registration
def _sha_file(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def protocol() -> dict:
    cells = declared_cells3()
    return {
        "study": "BATCH3_STUDY",
        "status": "EXPLORATORY - verdict labels are PROFITABLE AFTER COSTS / LIFT ONLY / NO EDGE SEEN only; never PROVEN",
        "helpers_sha256": {"study_batch2.py": _sha_file(Path(B2.__file__)), "study_candidates.py": _sha_file(Path(SC.__file__))},
        "windows": {
            "discovery": [DISC_START, DISC_END],
            "locked_year": [LOCK_START, LOCK_END],
            "discovery_rule": f"bars loaded only up to {DISC_END}; last signal leaves {MAX_K} observed forward sessions",
            "locked_rule": "the locked year is read only by the F09 exploratory section and the descriptive F14 case table; never for selection",
            "warmup_sessions": WARMUP,
        },
        "universe": "study_candidates liquidity pool (EQ, no BE/BZ in 20 sessions, close >= Rs 20, not ETF, no corporate action in 130 sessions, 20-session median turnover >= Rs 5 Cr, not circuit-locked); prefilter at Rs 4 Cr max-median turnover (as Batch 2) for discovery; the case table uses the unfiltered panel",
        "coverage": {
            "F14": "bhavcopy DELIV_QTY / TTL_TRD_QNTY / TURNOVER / TRADES (footprint fields); stock-days without DELIV_QTY have dvz NaN and cannot signal",
            "F07": "bhavcopy open/high/low/close/prev/volume/avg (EOD only)",
            "F09": "announcements.jsonl BOARD_MEETING rows (intimation ts, subject text) from 2025-12 only; results_backfill.jsonl rows are published on their filing day, so no row is admissible before its own entry (computed in coverage)",
            "F15": "DEFERRED: index_events.jsonl carries member symbols for 4 of 473 releases (hand-read seed)",
        },
        "fills": {
            "E1": "buy-stop at tick_up(high of the burst day) on the next session (Batch 2 rule); fill price max(stop-price, open)",
            "E2": "next session open",
            "stop": "intrabar; same-bar stop and target -> stop; gap through stop -> open",
            "risk": "1R = entry_ref - stop (identical for event and control); ADR unit = ADR in rupees at the signal session",
        },
        "stops": {
            "SC": f"structural low (3-session low for F14 and F09; burst-day low for F07) minus 0.1 ADR, distance from entry_ref clipped to [{SC_LO}, {SC_HI}] ADR",
            "NAT": f"native stop = the family's native reference clipped to a distance of [{NAT_LO}, {NAT_HI}] ADR from entry_ref. F07: the burst-day low, else {NAT_HI} ADR cap. F14 and F09: {NAT_HI} ADR (queue rule: 1.5 ADR). A native low tighter than {NAT_LO} ADR is widened to {NAT_LO} ADR; a wider one is capped at {NAT_HI} ADR (CHANGE vs Batch 2, which skipped NAT trades tighter than 0.5 ADR)",
        },
        "exits": {
            "HOLDn": "time exit at the close of session n after entry (n = 1, 2, 3, 4, 5, 10, 20)",
            "EMA10 / EMA21": "after a close below the EMA on a session >= 1, exit at the next open (stop active meanwhile); hard close at 20",
            "SWING": "stop ratchets to the lowest low of the last 5 completed sessions from session 2; never lowered; hard close at 20",
            "X4": "close > SMA5 exits at the close; else the day-10 close",
            "X5": "half at +1R planned, remainder stop to entry then prior-session low trail; day-10 close",
            "F09": "HOLD4 = close of the session before results (queue: exit close d-1); HOLD5 = close of the results day; HOLD10 / HOLD20 = 10-20 session holds through results",
            "costs": "snipe_ledger.tier_costs(tier) is the total cost: buy rate * entry + sell rate * exit",
        },
        "entries_admissible": {
            "F09": "a results date is admitted only when the earliest BOARD_MEETING intimation for that stock and date has a timestamp at or before the entry open (session d-4, 09:15). Dedupe: one event per (stock, results date). Results date = the 'held on <day> <month> <year>' date in the subject; subjects without it are skipped (counted)",
        },
        "controls": f"K<={K_CTRL} matched random draws per (signal session, liquidity tier) from the liquid pool minus the arm's own signal stocks; same entry mode, same stop distance in ADR, same exit; lift = event net R - mean of filled controls (>= 3 controls)",
        "stats": {
            "ci": f"date-clustered and stock-clustered bootstrap ({BOOT} resamples), the WIDER interval is reported, the larger p is used",
            "halves": "signal sessions split at the arm's median signal session; both halves must be positive",
            "bh_fdr": f"Benjamini-Hochberg q <= {FDR} separately for p_abs and p_lift across ALL cells of a section",
            "seed": SEED,
            "best_cell": f"per family: highest mean net R among cells with n_filled >= {MIN_N} and >= {MIN_SESS} signal sessions; reported WITH its q-values (winner's-curse flag)",
        },
        "verdicts": {
            "PROFITABLE AFTER COSTS": f"n_filled >= {MIN_N}, sessions >= {MIN_SESS}, absolute net R CI lower bound > 0, q_abs <= {FDR}, mean > 0 in both halves",
            "LIFT ONLY": f"not profitable; lift CI lower bound > 0, q_lift <= {FDR}, lift > 0 in both halves, ADR-unit lift CI lower bound > 0",
            "NO EDGE SEEN": f"everything else, including n_filled < {MIN_N} (flagged power=UNDERPOWERED) and zero admissible events",
            "never_used": "PROVEN, SUPPORTED, PROMISING",
        },
        "definitions": {
            "F14": {
                "spike_muted": f"pool and dvz >= {F14_DVZ} and tz >= {F14_TZ} and |ret_adr| < {MUTED_ADR}",
                "A1_SINGLE": "spike_muted on the signal session",
                "A2_PERSIST5": f"spike_muted on the signal session AND at least {F14_PERSIST_MIN} spike_muted sessions in the last {F14_PERSIST_N} (today included)",
                "A3_SPIKE_COIL": f"pool and (NR7 or inside bar) and coil3 <= {F14_COIL_RANGE} ADR and tz >= {F14_COIL_TZ} and dvz >= {F14_COIL_DVZ} and |ret_adr| < {MUTED_ADR} (EGE plan T3)",
                "footprint_reference": "footprint.py class ACCUMULATION or HEAVY_DELIVERY_UP (validated equal in study_candidates.validate_against_repo) is the flag in the locked-year descriptive case table",
                "deferred_dials": "exclude_deal_days: deals.jsonl covers 2026 only, so it cannot be tested in discovery (DEFERRED)",
            },
            "F07": {
                "burst": f"pool and volume > prior-session volume and close >= AVG_PRICE and close in top 30% (DCR >= {F07_DCR}) and (ret >= {F07_PCT} percent OR ret_adr >= {F07_ADR_LO} OR ret_adr >= {F07_ADR_HI} by arm)",
                "F07_4PCT": f"burst with ret >= {F07_PCT} percent",
                "F07_1P5ADR / F07_2ADR": f"burst with ret_adr >= {F07_ADR_LO} / {F07_ADR_HI}",
                "F07_4PCT_FIRST": f"F07_4PCT with no 4% burst in the prior {F07_FIRST_LOOKBACK} sessions",
                "F07_CLOSE_HIGH": f"ret >= {F07_PCT} percent and close at the session high (DCR >= {F07_CLOSE_HIGH}); the upper-circuit lock itself is outside the pool",
                "not_tested": "Arm A anticipation buy-stop at close x 1.04 (needs a coil stock pre-order, not an E1/E2 entry); STRIKE regime cell (regime table not in this study)",
            },
            "F09": {
                "source": "announcements.jsonl BOARD_MEETING rows whose subject matches Financial Results / Unaudited / Audited; results date parsed from 'held on <d> <Month> <yyyy>'",
                "BASE": "every admissible results event",
                "VOL1": f"admissible events with volz >= {F09_VOL_Z} on the signal session (fixed threshold; queue asked for the top tercile, which needs the locked-year distribution)",
                "lookahead_diagnostic": "not computed in this run: no result on the day-of-results basis is used for admission",
            },
        },
        "cells": [{k: c[k] for k in ("cell_id", "section", "family", "arm", "entry", "exit", "stop", "kind")} for c in cells],
        "n_cells": {"discovery": sum(c["section"] == "discovery" for c in cells), "locked_exploratory": sum(c["section"] == "locked_exploratory" for c in cells)},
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
        script_sha256=_sha_file(Path(__file__)),
        note="Written before any Batch 3 outcome was computed. run requires: prereg hash, this script's sha256 and the helper hashes to match.",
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
    if rec.get("script_sha256") != _sha_file(Path(__file__)):
        raise RuntimeError("study_batch3.py changed after the pre-registration was written (script hash differs)")
    return rec


def _log_run(entry: dict) -> None:
    """Append-only run log: one JSON line per run attempt."""
    RUNS_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(RUNS_LOG, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")


# ====================================================================== stop and trade evaluation
def stop_levels3(kind: str, ref: np.ndarray, struct_low: np.ndarray, native_floor: np.ndarray, adr_rs: np.ndarray) -> np.ndarray:
    """SC: Batch 2 structural stop. NAT: native reference clipped to [1.25, 1.5] ADR from the entry reference (see protocol)."""
    if kind == "SC":
        return B2.stop_levels("SC", ref, struct_low, native_floor, adr_rs)
    if kind != "NAT":
        raise ValueError(kind)
    ref = np.asarray(ref, dtype=float)
    adr_rs = np.asarray(adr_rs, dtype=float)
    floor = np.asarray(native_floor, dtype=float)
    with np.errstate(all="ignore"):
        dist = np.where(np.isfinite(floor), ref - floor, NAT_HI * adr_rs)
        dist = np.clip(dist, NAT_LO * adr_rs, NAT_HI * adr_rs)
    return ref - dist


def event_trades3(ctx: dict, blk: dict, entry: str, stop_kind: str, exit_name: str) -> dict:
    ref = B2.entry_refs(ctx, entry, blk["t"], blk["j"], blk["adr_rs"])
    stop = stop_levels3(stop_kind, ref, blk["struct_low"], blk["native_floor"], blk["adr_rs"])
    with np.errstate(all="ignore"):
        sd_adr = (ref - stop) / blk["adr_rs"]
    sim = B2.simulate(entry, ref, stop, blk["adr_rs"], blk["tier"], blk["fwd"], exit_name)
    return dict(sim=sim, ref=ref, stop=stop, sd_adr=sd_adr)


def eval_cell3(ctx: dict, cell: dict, blk: dict, ctrl: dict, ctrl_fwd: dict, half: np.ndarray, seed: int) -> dict:
    """Same statistics as study_batch2.eval_trade_cell (shared helpers), with the Batch 3 stop rule."""
    t0 = time.time()
    entry, exit_name, stop_kind = cell["entry"], cell["exit"], cell["stop"]
    tr = event_trades3(ctx, blk, entry, stop_kind, exit_name)
    sim = tr["sim"]
    M = len(blk["t"])
    f = sim["filled"]
    n = int(f.sum())
    res = dict(cell_id=cell["cell_id"], family=cell["family"], arm=cell["arm"], entry=entry, exit=exit_name, stop=stop_kind,
               n_signals=M, n_filled=n, fill_rate=B2._f(n / M) if M else None)
    if n < 5:
        res.update(sessions=int(len(np.unique(blk["t"][f]))) if n else 0, status="TOO_FEW", p_abs=1.0, p_lift=1.0)
        return res
    r, a, g = sim["netR"][f], sim["netADR"][f], sim["grossR"][f]
    tt, jj = blk["t"][f], blk["j"][f]
    cR, cA = B2.control_means(ctx, blk, ctrl, ctrl_fwd, tr, entry, exit_name)
    cR, cA = cR[f], cA[f]
    pair = np.isfinite(cR) & np.isfinite(cA)
    mean_r, lo_r, hi_r, p_abs = B2.two_way_ci(r, tt, jj, seed)
    mean_a, lo_a, hi_a, _ = B2.two_way_ci(a, tt, jj, seed + 1)
    h0, h1 = half[tt] == 0, half[tt] == 1
    half_abs = [B2._f(r[h0].mean()) if h0.sum() >= 5 else None, B2._f(r[h1].mean()) if h1.sum() >= 5 else None]
    lift = dict(n_paired=int(pair.sum()))
    if pair.sum() >= 5:
        dR, dA = r[pair] - cR[pair], a[pair] - cA[pair]
        m_l, lo_l, hi_l, p_l = B2.two_way_ci(dR, tt[pair], jj[pair], seed + 2)
        m_la, lo_la, hi_la, _ = B2.two_way_ci(dA, tt[pair], jj[pair], seed + 3)
        p0, p1 = h0[pair], h1[pair]
        half_lift = [B2._f(dR[p0].mean()) if p0.sum() >= 5 else None, B2._f(dR[p1].mean()) if p1.sum() >= 5 else None]
        lift.update(lift_R=B2._f(m_l), lift_R_ci95=[B2._f(lo_l), B2._f(hi_l)] if lo_l is not None else None, p_lift=p_l if p_l is not None else 1.0,
                    lift_ADR=B2._f(m_la), lift_ADR_ci95=[B2._f(lo_la), B2._f(hi_la)] if lo_la is not None else None,
                    control_mean_R=B2._f(cR[pair].mean()), control_mean_ADR=B2._f(cA[pair].mean()), lift_by_half=half_lift)
    else:
        lift.update(lift_R=None, lift_R_ci95=None, p_lift=1.0, lift_ADR=None, lift_ADR_ci95=None, control_mean_R=None, control_mean_ADR=None,
                    lift_by_half=[None, None])
    sess = int(len(np.unique(tt)))
    res.update(
        sessions=sess, mean_net_R=B2._f(mean_r), net_R_ci95=[B2._f(lo_r), B2._f(hi_r)] if lo_r is not None else None,
        p_abs=p_abs if p_abs is not None else 1.0, mean_gross_R=B2._f(g.mean()), mean_net_ADR=B2._f(mean_a),
        net_ADR_ci95=[B2._f(lo_a), B2._f(hi_a)] if lo_a is not None else None, win_rate=B2._f((r > 0).mean()), median_net_R=B2._f(np.median(r)),
        p_ge_1R=B2._f((r >= 1.0).mean()), stop_out_rate=B2._f(np.isin(sim["kind"][f], (1, 2)).mean()), mean_hold_days=B2._f(sim["day"][f].mean(), 2),
        mean_risk_ADR=B2._f(np.nanmean(tr["sd_adr"][f]), 3), mean_by_half=half_abs, n_by_half=[int(h0.sum()), int(h1.sum())], **lift,
        runtime_s=B2._f(time.time() - t0, 2))
    return res


def run_arms3(ctx: dict, arm_events: dict, cells: list[dict], log, seed_base: int = 0) -> dict:
    T = ctx["T"]
    results: dict = {}
    by_arm: dict = {}
    for c in cells:
        by_arm.setdefault(c["arm"], []).append(c)
    for arm, acells in by_arm.items():
        ev = arm_events.get(arm)
        if ev is None or len(ev["t"]) == 0:
            for c in acells:
                results[c["cell_id"]] = dict(cell_id=c["cell_id"], family=c["family"], arm=arm, entry=c["entry"], exit=c["exit"], stop=c["stop"],
                                             n_signals=0, n_filled=0, sessions=0, status="NO_SIGNALS", p_abs=1.0, p_lift=1.0)
            log(f"  {arm}: 0 signals")
            continue
        t0 = time.time()
        blk = B2.build_event_block(ctx, ev)
        ctrl = B2.draw_controls(ctx, blk, arm)
        cfwd = B2._gather_ctrl_fwd(ctx, ctrl)
        half = B2._half_array(ev["t"], T)
        log(f"  {arm}: {len(ev['t'])} signals, {len(ctrl['t'])} control trades ({time.time() - t0:.1f}s)")
        for c in acells:
            results[c["cell_id"]] = eval_cell3(ctx, c, blk, ctrl, cfwd, half, SEED + seed_base + 31 * (zlib.crc32(c["cell_id"].encode()) % 1000))
        log(f"  {arm}: {len(acells)} cells done ({time.time() - t0:.1f}s)")
        del cfwd
    return results


# ====================================================================== feature helpers
def to_f32_features(ctx: dict) -> None:
    """Feature arrays go to float32 (memory); prices, forward-exit inputs and the return / DCR / LS fields the thresholds read stay float64."""
    F = ctx["F"]
    for k in list(F.keys()):
        v = F[k]
        if isinstance(v, np.ndarray) and v.dtype == np.float64 and k not in KEEP_F64:
            F[k] = v.astype(np.float32)


def rsum_b(x: np.ndarray, w: int) -> np.ndarray:
    return B2.rsum(np.asarray(x, dtype=float), w)


def f14_masks(ctx: dict) -> dict:
    F = ctx["F"]
    pool = F["pool"]
    dvz, tz, rad, coil3 = F["dvz"], F["tz"], F["ret_adr"], F["coil3"]
    absr = np.abs(rad)
    with np.errstate(invalid="ignore"):
        spike = pool & (dvz >= F14_DVZ) & (tz >= F14_TZ) & (absr < MUTED_ADR)
        persist = spike & (rsum_b(spike.astype(float), F14_PERSIST_N) >= F14_PERSIST_MIN)
        coil = pool & (F["nr7"] | F["inside"]) & (coil3 <= F14_COIL_RANGE) & (tz >= F14_COIL_TZ) & (dvz >= F14_COIL_DVZ) & (absr < MUTED_ADR)
    return {"F14_A1_SINGLE": spike, "F14_A2_PERSIST5": persist, "F14_A3_SPIKE_COIL": coil}


def f07_masks(ctx: dict) -> dict:
    D, F = ctx["D"], ctx["F"]
    v, c, avg = D["v"], D["c"], D["avg"]
    with np.errstate(invalid="ignore"):
        vup = v > SC.shift(v, 1)
        above_avg = c >= avg
        ret = F["ret"]
        rad = F["ret_adr"]
        dcr = F["dcr_safe"]
        common = F["pool"] & vup & above_avg & (dcr >= F07_DCR)
        b4 = common & (ret >= F07_PCT)
        first = b4 & (SC.shift(rsum_b(b4.astype(float), F07_FIRST_LOOKBACK), 1) == 0)
        out = {
            "F07_4PCT": b4,
            "F07_1P5ADR": common & (rad >= F07_ADR_LO),
            "F07_2ADR": common & (rad >= F07_ADR_HI),
            "F07_4PCT_FIRST": first,
            "F07_CLOSE_HIGH": F["pool"] & vup & above_avg & (ret >= F07_PCT) & (dcr >= F07_CLOSE_HIGH),
        }
    return out


def _arm_event(ctx: dict, mask: np.ndarray, fam: str, w0: int, t_hi: int, struct_from: str, native_from: str | None) -> dict:
    t, j = B2._events_from_mask(mask, w0, t_hi, COOLDOWN3[fam])
    D = ctx["D"]
    if struct_from == "l3":
        sl = SC.rmin(D["l"], 3, 3)[t, j] if len(t) else np.array([])
    else:
        sl = D["l"][t, j] if len(t) else np.array([])
    if native_from == "low":
        nf = D["l"][t, j] if len(t) else np.array([])
    else:
        nf = np.full(len(t), np.nan)
    return dict(t=t, j=j, struct_low=sl, native_floor=nf)


def build_discovery_events(ctx: dict, w0: int, t_hi: int) -> dict:
    ev = {}
    m14 = f14_masks(ctx)
    for a in ARMS_F14:
        ev[a] = _arm_event(ctx, m14[a], "F14", w0, t_hi, "l3", None)
    m07 = f07_masks(ctx)
    for a in ARMS_F07:
        ev[a] = _arm_event(ctx, m07[a], "F07", w0, t_hi, "low", "low")
    return ev


# ====================================================================== F09 results dates
_MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
                                        "november", "december"], start=1)}
_HELD_RE = re.compile(r"held on\s+(?:[A-Za-z]+,?\s+)?(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+),?\s+(\d{4})", re.IGNORECASE)
_RESULT_RE = re.compile(r"financial result|unaudited|audited", re.IGNORECASE)


def parse_meeting_date(subject: str) -> str | None:
    """'... will be held on 15th January, 2026 (Thursday)...' -> '2026-01-15'. None when the subject has no such phrase."""
    m = _HELD_RE.search(subject or "")
    if not m:
        return None
    mon = _MONTHS.get(m.group(2).lower())
    if mon is None:
        return None
    try:
        return dt.date(int(m.group(3)), mon, int(m.group(1))).isoformat()
    except ValueError:
        return None


def load_results_intimations(dates: list[str], syms, path: Path | None = None) -> tuple[list[dict], dict]:
    """Admissible results events: one per (symbol, results date), using the EARLIEST intimation timestamp; admitted only when that
    timestamp is at or before the entry open (session k - F09_LEAD, 09:15). Returns (events, coverage counts)."""
    sx = {str(s): k for k, s in enumerate(syms)}
    p = Path(path) if path else ANN_PATH
    cov = dict(board_meeting_rows=0, results_subject_rows=0, date_parsed=0, date_not_in_panel=0, dedupe_dropped=0, admissible=0, too_late=0)
    first: dict = {}
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("kind") != "BOARD_MEETING" or not r.get("ts"):
                continue
            cov["board_meeting_rows"] += 1
            subj = str(r.get("subject") or "")
            if not _RESULT_RE.search(subj):
                continue
            cov["results_subject_rows"] += 1
            md = parse_meeting_date(subj)
            if md is None:
                continue
            cov["date_parsed"] += 1
            k = bisect.bisect_left(dates, md)
            j = sx.get(str(r.get("symbol")))
            if k >= len(dates) or dates[k] != md or j is None or k - F09_LEAD - 1 < 0:
                cov["date_not_in_panel"] += 1
                continue
            key = (j, k)
            if key in first:
                cov["dedupe_dropped"] += 1
                if r["ts"] < first[key]["ts"]:
                    first[key]["ts"] = r["ts"]
                continue
            first[key] = dict(ts=r["ts"], j=j, k=k, symbol=str(r.get("symbol")))
    events = []
    for (j, k), e in sorted(first.items(), key=lambda x: (x[0][1], x[0][0])):
        e_open = k - F09_LEAD
        entry_idx = B2.entry_session(dates, e["ts"])
        if entry_idx > e_open:
            cov["too_late"] += 1
            continue
        cov["admissible"] += 1
        events.append(dict(j=j, t=e_open - 1, k=k, ts=e["ts"], symbol=e["symbol"], results_date=dates[k]))
    return events, cov


def results_backfill_check(bhav_dates: list[str], path: Path | None = None) -> dict:
    """How many results_backfill rows could be admitted under the known-before-entry rule (published_at at or before the entry open)."""
    p = Path(path) if path else RESULTS_BF_PATH
    out = dict(rows=0, published_eq_filing_day=0, admissible=0, by_window={"discovery": 0, "locked_year": 0, "other": 0})
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            out["rows"] += 1
            fd, pa = r.get("filing_day"), r.get("published_at")
            if not fd or not pa:
                continue
            if pa[:10] == fd:
                out["published_eq_filing_day"] += 1
            k = bisect.bisect_left(bhav_dates, fd)
            if k - F09_LEAD < 0 or k >= len(bhav_dates):
                out["by_window"]["other"] += 1
                continue
            entry_date = bhav_dates[k - F09_LEAD]
            entry_dt = dt.datetime.fromisoformat(f"{entry_date}T09:15:00+05:30")
            pub = dt.datetime.fromisoformat(pa)
            if pub.tzinfo is None:
                pub = pub.replace(tzinfo=dt.timezone(dt.timedelta(hours=5, minutes=30)))
            if pub <= entry_dt:
                out["admissible"] += 1
            win = "discovery" if DISC_START <= fd <= DISC_END else ("locked_year" if LOCK_START <= fd <= LOCK_END else "other")
            out["by_window"][win] += 1
    return out


def announcement_coverage(path: Path | None = None) -> dict:
    p = Path(path) if path else ANN_PATH
    months: dict = {}
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if r.get("kind") == "BOARD_MEETING" and r.get("ts"):
                months[r["ts"][:7]] = months.get(r["ts"][:7], 0) + 1
    ks = sorted(months)
    return dict(board_meeting_rows_by_month_first=ks[0] if ks else None, board_meeting_rows_by_month_last=ks[-1] if ks else None,
                rows_before_2025_12=int(sum(v for k, v in months.items() if k < "2025-12")), total=int(sum(months.values())))


# ====================================================================== discovery run
def _prefilter_and_context(n_sess: int, upto: str, cache: Path | None):
    D0 = B2.load_panel(upto, n_sess, cache)
    D = B2.prefilter_columns(D0)
    del D0
    return D


def run_discovery3(cache: Path | None = None, progress: bool = True) -> dict:
    prereg = require_prereg(PREREG_PATH)
    t_start = time.time()

    def log(msg):
        if progress:
            print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

    n = B2._count_sessions(DISC_START, DISC_END) + WARMUP
    D = _prefilter_and_context(n, DISC_END, cache)
    dates = D["dates"]
    if dates[-1] > DISC_END:
        raise RuntimeError("discovery panel contains locked-year bars")
    log(f"discovery panel {len(dates)} sessions {dates[0]}..{dates[-1]}, {D['c'].shape[1]} columns after prefilter")
    ctx = B2.build_context(D, None)
    T = ctx["T"]
    validation = SC.validate_against_repo(ctx["D"], ctx["F"], dates, n=60, seed=1)
    to_f32_features(ctx)
    w0 = bisect.bisect_left(dates, DISC_START)
    t_hi = T - 1 - MAX_K
    pool = ctx["F"]["pool"]
    dq_share = {}
    for y in sorted({d[:4] for d in dates}):
        idx = [i for i, d in enumerate(dates) if d.startswith(y)]
        dq_share[y] = round(float(np.isfinite(ctx["D"]["dq"][idx][:, :]).mean()), 4)
    log(f"features done; signals {dates[w0]}..{dates[t_hi]}; footprint agreement checked on 60 stock-days")
    cells = [c for c in declared_cells3() if c["section"] == "discovery"]
    arm_events = build_discovery_events(ctx, w0, t_hi)
    counts = {a: int(len(e["t"])) for a, e in arm_events.items()}
    log(f"signal counts: {counts}")
    results = run_arms3(ctx, arm_events, cells, log)
    B2.finalize_section(results, cells)
    best = B2.best_cells(results, cells)
    out = dict(section="discovery", window=[dates[w0], dates[t_hi]], panel=[dates[0], dates[-1]], n_cells=len(cells),
               signal_counts=counts, cells=results, best=best, verdict_counts=_verdict_counts(results), footprint_validation=validation,
               dq_finite_share_by_year_after_prefilter=dq_share, pool_stock_days=int(pool[w0:t_hi + 1].sum()),
               runtime_s=B2._f(time.time() - t_start, 1), prereg_sha256=prereg["protocol_sha256"])
    return out


def _verdict_counts(results: dict) -> dict:
    out: dict = {}
    for r in results.values():
        out[r.get("verdict")] = out.get(r.get("verdict"), 0) + 1
    return out


# ====================================================================== locked-year exploratory: F09
def run_locked3(progress: bool = True) -> dict:
    prereg = require_prereg(PREREG_PATH)
    t_start = time.time()

    def log(msg):
        if progress:
            print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

    n = B2._count_sessions(WARM_FROM, LOCK_END)
    D = _prefilter_and_context(n, LOCK_END, None)
    dates = D["dates"]
    ctx = B2.build_context(D, None)
    T = ctx["T"]
    to_f32_features(ctx)
    log(f"locked-year panel {len(dates)} sessions {dates[0]}..{dates[-1]}")
    events, cov = load_results_intimations(dates, ctx["syms"])
    pool = ctx["F"]["pool"]
    kept = [e for e in events if 0 <= e["t"] < T - 1 - MAX_K and pool[e["t"], e["j"]]]
    cov["admissible_in_pool_with_forward_bars"] = len(kept)
    t = np.array([e["t"] for e in kept], dtype=int)
    j = np.array([e["j"] for e in kept], dtype=int)
    l3 = SC.rmin(ctx["D"]["l"], 3, 3)
    volz = ctx["F"]["volz"]
    vmask = np.zeros(len(t), dtype=bool)
    if len(t):
        vz = volz[t, j]
        vmask = np.isfinite(vz) & (vz >= F09_VOL_Z)
    arm_events = {
        "F09_BASE": dict(t=t, j=j, struct_low=l3[t, j] if len(t) else np.array([]), native_floor=np.full(len(t), np.nan)),
        "F09_VOL1": dict(t=t[vmask], j=j[vmask], struct_low=l3[t[vmask], j[vmask]] if len(t) else np.array([]),
                         native_floor=np.full(int(vmask.sum()), np.nan)),
    }
    counts = {a: int(len(e["t"])) for a, e in arm_events.items()}
    log(f"F09 admissible signals: {counts}")
    cells = [c for c in declared_cells3() if c["section"] == "locked_exploratory"]
    results = run_arms3(ctx, arm_events, cells, log, seed_base=500)
    B2.finalize_section(results, cells)
    best = B2.best_cells(results, cells)
    out = dict(section="locked_exploratory", label="in-locked-year, exploratory, NOT for selection", panel=[dates[0], dates[-1]], n_cells=len(cells),
               intimation_coverage=announcement_coverage(), event_coverage=cov, signal_counts=counts, cells=results, best=best,
               verdict_counts=_verdict_counts(results), runtime_s=B2._f(time.time() - t_start, 1), prereg_sha256=prereg["protocol_sha256"])
    return out


# ====================================================================== descriptive case table (locked year, not for selection)
def run_case_table(progress: bool = True) -> dict:
    """Footprint buy classes (ACCUMULATION, HEAVY_DELIVERY_UP) before 2026-10-27, universe base rate, and the three named cases."""
    prereg = require_prereg(PREREG_PATH)

    def log(msg):
        if progress:
            print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

    n = B2._count_sessions(WARM_FROM, LOCK_END)
    D0 = B2.load_panel(LOCK_END, n, None)
    dates = D0["dates"]
    ctx = B2.build_context(D0, None)
    F, D = ctx["F"], ctx["D"]
    syms = ctx["syms"]
    T = ctx["T"]
    c = D["c"]
    fwd = {}
    for k in (1, 3, 10):
        with np.errstate(all="ignore"):
            fw = np.full_like(c, np.nan)
            fw[:-k] = c[k:] / c[:-k] - 1.0
        fwd[k] = fw
    with np.errstate(all="ignore"):
        to_end = c[-1][None, :] / c - 1.0
    buy = (F["cls_acc"] | F["cls_hdu"]) & np.isfinite(c)
    t_lo = bisect.bisect_left(dates, LOCK_START)
    t_end = bisect.bisect_left(dates, CASE_DATE_END)
    rows_t = np.arange(T)[:, None]
    window = (rows_t >= t_lo) & (rows_t < t_end)
    pool = F["pool"] & window
    base_mask = buy & pool
    base_n = int(pool.sum())
    flag_n = int(base_mask.sum())

    def stats(mask, k):
        v = fwd[k][mask]
        v = v[np.isfinite(v)]
        if v.size == 0:
            return dict(n=0)
        return dict(n=int(v.size), mean_pct=B2._f(100 * v.mean(), 3), median_pct=B2._f(100 * np.median(v), 3), share_positive=B2._f((v > 0).mean(), 3))

    base = {"flag_stock_days": flag_n, "pool_stock_days": base_n, "flag_rate_per_100_stock_days": B2._f(100 * flag_n / max(base_n, 1), 3),
            "flagged": {f"fwd{k}": stats(base_mask, k) for k in (1, 3, 10)},
            "unflagged_pool": {f"fwd{k}": stats(pool & ~buy, k) for k in (1, 3, 10)}}
    cases = {}
    for name in CASE_NAMES:
        if name not in syms:
            cases[name] = dict(status="not in panel")
            continue
        j = syms.index(name)
        rows = []
        for t in np.nonzero(buy[:, j] & (rows_t[:, 0] >= t_lo) & (rows_t[:, 0] < t_end))[0]:
            rows.append(dict(
                date=dates[t], klass="HEAVY_DELIVERY_UP" if (F["cls_hdu"][t, j] and not F["cls_acc"][t, j]) else "ACCUMULATION",
                ret_pct=B2._f(F["ret"][t, j], 3), ret_adr=B2._f(F["ret_adr"][t, j], 3), dvz=B2._f(F["dvz"][t, j], 3),
                tz=B2._f(F["tz"][t, j], 3), dcr=B2._f(F["dcr_safe"][t, j], 3),
                fwd1_pct=B2._f(100 * fwd[1][t, j], 2) if np.isfinite(fwd[1][t, j]) else None,
                fwd3_pct=B2._f(100 * fwd[3][t, j], 2) if np.isfinite(fwd[3][t, j]) else None,
                fwd10_pct=B2._f(100 * fwd[10][t, j], 2) if np.isfinite(fwd[10][t, j]) else None,
                to_2026_10_27_close_pct=B2._f(100 * to_end[t, j], 2) if np.isfinite(to_end[t, j]) else None))
        move = None
        if dates[-1] == CASE_DATE_END:
            move = dict(day_ret_pct=B2._f(F["ret"][T - 1, j], 3), day_ret_adr=B2._f(F["ret_adr"][T - 1, j], 3))
        cases[name] = dict(flag_days=len(rows), rows=rows, event_day=move)
        log(f"  case {name}: {len(rows)} flagged days before {CASE_DATE_END}")
    return dict(section="descriptive_locked_year", label="in-locked-year DESCRIPTIVE case table, NOT for selection", window=[dates[t_lo], dates[t_end - 1]],
                flag_definition="footprint.py buy classes ACCUMULATION or HEAVY_DELIVERY_UP, as reproduced in study_candidates.compute_features; "
                                "F&O stock-days on/after 2026-08-03 have no late-session feature, so cannot be flagged (auction rule)",
                base_rate=base, cases=cases, prereg_sha256=prereg["protocol_sha256"])


# ====================================================================== report
def _ci(x):
    return "n/a" if not x or x[0] is None else f"[{x[0]:+.3f}, {x[1]:+.3f}]"


def _cid(c):
    return str(c).replace("|", " ~ ")


LIMITS3 = [
    "R is planned risk (entry_ref - stop); ADR units are rupees of ADR at the signal session. Both are reported for absolute and lift numbers.",
    "Costs are snipe_ledger.tier_costs (total, per liquidity tier) on both legs; controls pay the same costs.",
    "Date- and stock-clustered bootstrap intervals are computed separately and the wider one is shown (a conservative stand-in for a two-way cluster bootstrap).",
    "Best cells are chosen by outcome inside a family, so their CIs carry winner's-curse bias: read them with the BH q-values across ALL cells of the section.",
    "Native stop changed versus Batch 2: the native reference is clipped to 1.25-1.5 ADR (Batch 2 skipped native trades tighter than 0.5 ADR). Stated in the prereg.",
    "F14 features are float32 (study_candidates.compute_features, validated equal to footprint.py on 60 stock-days); prices and exit inputs are float64.",
    "F09 is locked-year exploratory only: the admissible results dates begin with the 2025-12 intimation feed, so discovery has no F09 events.",
    "results_backfill.jsonl publishes every row on its filing day: no row is admissible before its entry, so the queue's results backfill cannot give an ex-ante date.",
    "F09 volume dial is a fixed threshold (volz >= 1.0), not the queue's top tercile, which needs the locked-year distribution (in-sample).",
    "F15 FORCED_FLOW_CALENDAR: DEFERRED (index-event member data covers 4 of 473 releases).",
    "F14 dial exclude_deal_days: DEFERRED (deals.jsonl covers 2026 only).",
    "F07 regime (STRIKE) cells and Arm A anticipation entries were not run (not in the E1/E2 framework; regime table not built here).",
    "Survivorship: the universe is today's EQ listings from bhavcopy history; delisted names are absent.",
    "Nothing here is PROVEN. A discovery-window result would still have to survive the untouched locked year before it could be relied on.",
]


def compose_answer3(d: dict, lk: dict, case: dict) -> str:
    def fam_line(sec, fam):
        b = sec["best"].get(fam)
        if b is None:
            return f"{fam}: no cell reached n>=30 on 15+ sessions - NO EDGE SEEN (underpowered)."
        x = b["best_by_mean_net_R"]
        return (f"{fam}: best cell `{x['cell_id']}` n={x['n_filled']}, net R {x['mean_net_R']:+.3f} {_ci(x['net_R_ci95'])}, "
                f"lift {('n/a' if x['lift_R'] is None else format(x['lift_R'], '+.3f'))} {_ci(x['lift_R_ci95'])}, q_abs {x['q_abs']}, q_lift {x['q_lift']} -> {x['verdict']}.")
    head = (f"Discovery (F14, F07): {sum(r.get('verdict') == 'NO EDGE SEEN' for r in d['cells'].values())} of {len(d['cells'])} cells NO EDGE SEEN, "
            f"{sum(r.get('verdict') == 'PROFITABLE AFTER COSTS' for r in d['cells'].values())} PROFITABLE AFTER COSTS, "
            f"{sum(r.get('verdict') == 'LIFT ONLY' for r in d['cells'].values())} LIFT ONLY. "
            f"Locked-year F09 exploratory: {lk['verdict_counts']}. F15 DEFERRED.")
    bfl = case["base_rate"]
    cline = (f"Case table (descriptive, locked year): footprint buy flags occur on {bfl['flag_rate_per_100_stock_days']} per 100 liquid stock-days; "
             + "; ".join(f"{k}: {v.get('flag_days', 0)} flagged days" for k, v in case["cases"].items() if "flag_days" in v) + ".")
    return "\n\n".join([head, fam_line(d, "F14"), fam_line(d, "F07"), fam_line(lk, "F09"), cline])


def build_report3(res: dict, out_path: Path = REPORT_PATH) -> str:
    d, lk, case = res["discovery"], res["locked_exploratory"], res["case_table"]
    sha = res["prereg_sha256"]
    L: list[str] = []
    w = L.append
    w("# Batch 3 strategy study - undisclosed accumulation, momentum burst, pre-results run-up (F15 deferred)")
    w("")
    w(f"Attribution-ID: attr-satmaps-batch3-study-20261101-001 | prereg sha256 `{sha}` | status EXPLORATORY, nothing here is PROVEN")
    w("")
    w("## Answer")
    w("")
    w(res["answer"])
    w("")
    w("## Verdict table (best cell per family; rank within family only)")
    w("")
    w("| Family | Section | Best cell (by mean net R, n>=30) | n | net R [CI] | net ADR [CI] | lift R [CI] | lift ADR [CI] | q_abs / q_lift | Verdict |")
    w("|---|---|---|---|---|---|---|---|---|---|")
    for sec, name in ((d, "discovery"), (lk, "LOCKED, exploratory, not for selection")):
        for fam, b in sec["best"].items():
            if b is None:
                w(f"| {fam} | {name} | no cell reached n>=30 and 15 sessions | - | - | - | - | - | - | NO EDGE SEEN (UNDERPOWERED) |")
                continue
            x = b["best_by_mean_net_R"]
            w(f"| {fam} | {name} | `{_cid(x['cell_id'])}` | {x['n_filled']} | {x['mean_net_R']:+.3f} {_ci(x['net_R_ci95'])} | {x['mean_net_ADR']:+.3f} {_ci(x['net_ADR_ci95'])} | "
              f"{'n/a' if x['lift_R'] is None else format(x['lift_R'], '+.3f')} {_ci(x['lift_R_ci95'])} | "
              f"{'n/a' if x['lift_ADR'] is None else format(x['lift_ADR'], '+.3f')} {_ci(x['lift_ADR_ci95'])} | {x['q_abs']} / {x['q_lift']} | {x['verdict']} |")
    w("| F15 | - | DEFERRED (missing data) | - | - | - | - | - | - | DEFERRED |")
    w("")
    w("Verdict counts, discovery: " + json.dumps(d["verdict_counts"]) + "; locked exploratory: " + json.dumps(lk["verdict_counts"]))
    w("")
    w("## Coverage (train and test only inside these windows)")
    w("")
    w("| Family | Data | Verified window | Section |")
    w("|---|---|---|---|")
    w(f"| F14, F07 | bhavcopy (open/high/low/close/volume/avg/DELIV_QTY/turnover/trades) | bars to 2025-10-31; signals {d['window'][0]} .. {d['window'][1]} | discovery |")
    w(f"| F09 | announcements.jsonl BOARD_MEETING (intimation ts, subject) | {json.dumps(lk['intimation_coverage'])} | locked year only |")
    w("| F09 | results_backfill.jsonl | every row's published_at equals its filing day; admissible rows under the known-before-entry rule: "
      f"{res['results_backfill_check']['admissible']} of {res['results_backfill_check']['rows']} | not used for admission |")
    w("| F15 | index_events.jsonl | 4 of 473 releases carry member symbols | DEFERRED |")
    w("| F14 deal-day dial | deals.jsonl | 2026 only | DEFERRED |")
    w("")
    w(f"F14 footprint validation against web/tools/footprint.py (60 random liquid stock-days): `{json.dumps(d['footprint_validation'])}`")
    w(f"DELIV_QTY finite share by year (after prefilter): `{json.dumps(d['dq_finite_share_by_year_after_prefilter'])}`")
    w(f"F09 event coverage: `{json.dumps(lk['event_coverage'])}`")
    w("")
    w("## Signal counts")
    w("")
    w("```")
    w(json.dumps({"discovery": d["signal_counts"], "locked_exploratory": lk["signal_counts"]}, indent=1))
    w("```")
    w("")
    w("## F14 case table: footprint flags on ACUTAAS, HILINFRA, ONESOURCE before 27-Oct-2026 (descriptive, locked year, not for selection)")
    w("")
    w(f"Flag = {case['flag_definition']}. Forward returns are close to close from the flag day; the case window ends at the 27-Oct close (the event day, not a flag day).")
    w("")
    bfl = case["base_rate"]
    w("Universe base rate (liquid pool, flag days before 27-Oct-2026):")
    w("")
    w("```")
    w(json.dumps(bfl, indent=1))
    w("```")
    w("")
    w("| Name | flag day | class | ret % | ret ADR | dvz | tz | DCR | fwd 1d % | fwd 3d % | fwd 10d % | to 27-Oct close % |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for name, cs in case["cases"].items():
        if "rows" not in cs:
            w(f"| {name} | {cs.get('status')} | | | | | | | | | | |")
            continue
        if not cs["rows"]:
            w(f"| {name} | no footprint buy flag before 27-Oct | | | | | | | | | | |")
        for r in cs["rows"]:
            w(f"| {name} | {r['date']} | {r['klass']} | {r['ret_pct']} | {r['ret_adr']} | {r['dvz']} | {r['tz']} | {r['dcr']} | {r['fwd1_pct']} | {r['fwd3_pct']} | {r['fwd10_pct']} | {r['to_2026_10_27_close_pct']} |")
        if cs.get("event_day"):
            w(f"| {name} | 2026-10-27 (event day) | - | {cs['event_day']['day_ret_pct']} | {cs['event_day']['day_ret_adr']} | | | | | | | |")
    w("")
    w("## Discovery cells (F14, F07)")
    w("")
    w(_cell_table(d["cells"]))
    w("")
    w("## Locked-year exploratory cells (F09, NOT for selection)")
    w("")
    w(_cell_table(lk["cells"]))
    w("")
    w("## Method notes, deviations and deferrals")
    w("")
    for line in res["limits"]:
        w(f"- {line}")
    text = "\n".join(L) + "\n"
    Path(out_path).write_text(text, encoding="utf-8")
    return text


def _cell_table(cells: dict) -> str:
    rows = ["| cell | n sig | n fill | sess | net R [CI] | net ADR [CI] | lift R [CI] | lift ADR [CI] | stop-out | q_abs | q_lift | halves | verdict |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for cid, r in cells.items():
        if r.get("mean_net_R") is None:
            rows.append(f"| `{_cid(cid)}` | {r.get('n_signals')} | {r.get('n_filled')} | {r.get('sessions')} | - | - | - | - | - | - | - | - | {r.get('verdict')} ({r.get('power')}) |")
            continue
        lr = "n/a" if r.get("lift_R") is None else f"{r['lift_R']:+.3f} {_ci(r['lift_R_ci95'])}"
        la = "n/a" if r.get("lift_ADR") is None else f"{r['lift_ADR']:+.3f} {_ci(r['lift_ADR_ci95'])}"
        rows.append(f"| `{_cid(cid)}` | {r['n_signals']} | {r['n_filled']} | {r['sessions']} | {r['mean_net_R']:+.3f} {_ci(r['net_R_ci95'])} | "
                    f"{r['mean_net_ADR']:+.3f} {_ci(r['net_ADR_ci95'])} | {lr} | {la} | {r['stop_out_rate']} | {r['q_abs']} | {r['q_lift']} | "
                    f"{r['mean_by_half']} | {r['verdict']} ({r['power']}) |")
    return "\n".join(rows)


# ====================================================================== CLI
def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def run_all(cache: Path | None = None) -> int:
    sha = require_prereg(PREREG_PATH)["protocol_sha256"]
    _log_run(dict(event="start", at=dt.datetime.now().astimezone().isoformat(timespec="seconds"), prereg_sha256=sha, script_sha256=_sha_file(Path(__file__))))
    try:
        disc = run_discovery3(cache=cache)
        lk = run_locked3()
        case = run_case_table()
        import bhav_store as BS
        bdates = [d for d, _ in BS.sessions(upto=LOCK_END)]
        rbc = results_backfill_check(bdates)
        res = dict(prereg_sha256=sha, status="EXPLORATORY - nothing here is PROVEN", discovery=disc, locked_exploratory=lk, case_table=case,
                   results_backfill_check=rbc, answer=compose_answer3(disc, lk, case), limits=LIMITS3)
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        RESULTS_PATH.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=_json_default) + "\n", encoding="utf-8")
        build_report3(res)
        _log_run(dict(event="complete", at=dt.datetime.now().astimezone().isoformat(timespec="seconds"), prereg_sha256=sha,
                      results_sha256=hashlib.sha256(RESULTS_PATH.read_bytes()).hexdigest()))
    except Exception as e:  # noqa: BLE001
        _log_run(dict(event="failed", at=dt.datetime.now().astimezone().isoformat(timespec="seconds"), prereg_sha256=sha, error=repr(e)[:500]))
        raise
    print(f"wrote {RESULTS_PATH} and {REPORT_PATH}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-prereg", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--cache", default=None, help="float64 panel cache (npz); keyed by window, never mixes ranges")
    ap.add_argument("--report-only", action="store_true", help="rebuild the markdown from results.json")
    a = ap.parse_args(argv)
    if a.write_prereg:
        rec = write_prereg()
        print(rec["protocol_sha256"])
        return 0
    if a.report_only:
        res = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
        res["limits"] = LIMITS3
        build_report3(res)
        print(f"rebuilt {REPORT_PATH}")
        return 0
    if a.run:
        cache = Path(a.cache) if a.cache else None
        return run_all(cache)
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
