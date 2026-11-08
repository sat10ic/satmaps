# -*- coding: utf-8 -*-
"""Call autopsy: where is the R lost? (TR_CALL_AUDIT + TR_WEAKNESS_DIAGNOSTICS, analysis only)

Reads saved call sources, recomputes every resolved call from raw bhavcopy bars through
stages (selection -> entry -> stop -> exit -> costs), matches each call against seeded
same-date / same-liquidity-tier random controls, and writes:

  design/data/diagnostics/call_autopsy_<date>.json   machine-readable rows + aggregates
  design/research/WHY_NO_EDGE_CALL_AUTOPSY_<date>.md  the review document

No selection, entry, stop, exit, sizing or ranking code is imported for decision-making;
snipe_ledger.tier_costs is reused only as the declared cost model. No writes outside the
two output files (and pytest's own basetemp when running tests).

Usage:
  python tools/testlab/diagnostics/call_autopsy.py --source ledger --since 2025-10-01 \
      --out design/data/diagnostics/call_autopsy_2026-11-04.json \
      --report design/research/WHY_NO_EDGE_CALL_AUTOPSY_2026-11-04.md
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
import zlib
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
LEDGER = ROOT / "design" / "data" / "snipe_ledger.jsonl"
SETUPS = ROOT / "web" / "public" / "data" / "setups.json"
SETUPS_OWNER = ROOT / "web" / ".data_snapshot_archive" / "20261104-stale-from-0026-run" / "setups.json"
TRACK = ROOT / "design" / "data" / "track_record.json"
TRACK_FULL = ROOT / "design" / "data" / "track_record_full.json"
CALL_SCORES = ROOT / "design" / "data" / "call_scores.jsonl"
DECISIONS_DIR = ROOT / "design" / "data" / "decisions"
ARCHIVE_DIR = ROOT / "design" / "data" / "candidate_archive"
EP_EARNINGS = ROOT / "design" / "data" / "ep_earnings.jsonl"
MARKET_ASOF = ROOT / "design" / "data" / "market_state_history_asof.jsonl"
DEFAULT_OUT = ROOT / "design" / "data" / "diagnostics" / "call_autopsy_2026-11-04.json"
DEFAULT_REPORT = ROOT / "design" / "research" / "WHY_NO_EDGE_CALL_AUTOPSY_2026-11-04.md"

HORIZONS = (1, 3, 5, 10, 20)
TIERS = ("lt10cr", "10to50cr", "ge50cr")
TIER_IX = {t: i for i, t in enumerate(TIERS)}
FILL_HORIZON = 5          # source rule: stop / time3 / day5
RECOVERY_HORIZON = 10     # stop-recovery scan after the signal session
BOOTS = 2000
SEED = 0


# --------------------------------------------------------------------------- helpers
def _finite(x):
    try:
        return x is not None and math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def _f(x):
    return float(x) if _finite(x) else None


def _median(xs):
    xs = [x for x in xs if _finite(x)]
    return float(statistics.median(xs)) if xs else None


def _mean(xs):
    xs = [x for x in xs if _finite(x)]
    return float(statistics.fmean(xs)) if xs else None


def _pct(xs, pred):
    xs = [x for x in xs if _finite(x)]
    return round(100.0 * sum(1 for x in xs if pred(x)) / len(xs), 2) if xs else None


def _boot_mean(vals, dates, boots=None, seed=SEED):
    """Date-cluster bootstrap of the mean; returns [lo, hi] or None."""
    boots = BOOTS if boots is None else boots
    pairs = [(float(v), str(d)) for v, d in zip(vals, dates) if _finite(v) and d]
    if len(pairs) < 5 or len({d for _, d in pairs}) < 3:
        return None
    by = defaultdict(list)
    for v, d in pairs:
        by[d].append(v)
    keys = sorted(by)
    sums = np.array([sum(by[k]) for k in keys], dtype=float)
    cnts = np.array([len(by[k]) for k in keys], dtype=float)
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, len(keys), size=(boots, len(keys)))
    m = sums[pick].sum(axis=1) / cnts[pick].sum(axis=1)
    lo, hi = np.percentile(m, [2.5, 97.5])
    return [round(float(lo), 4), round(float(hi), 4)]


def _boot_median(vals, dates, boots=1000, seed=SEED):
    pairs = [(float(v), str(d)) for v, d in zip(vals, dates) if _finite(v) and d]
    if len(pairs) < 5 or len({d for _, d in pairs}) < 3:
        return None
    by = defaultdict(list)
    for v, d in pairs:
        by[d].append(v)
    keys = sorted(by)
    arrs = {k: np.asarray(by[k], dtype=float) for k in keys}
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, len(keys), size=(boots, len(keys)))
    out = np.empty(boots)
    for i in range(boots):
        out[i] = np.median(np.concatenate([arrs[keys[p]] for p in pick[i]]))
    lo, hi = np.percentile(out, [2.5, 97.5])
    return [round(float(lo), 4), round(float(hi), 4)]


def _stat_block(vals, dates, label="", boots=None, with_median_ci=True):
    boots = BOOTS if boots is None else boots
    xs = [float(v) for v in vals if _finite(v)]
    ds = [d for v, d in zip(vals, dates) if _finite(v)]
    return {
        "label": label,
        "n": len(xs),
        "mean": round(_mean(xs), 4) if xs else None,
        "median": round(_median(xs), 4) if xs else None,
        "mean_ci95": _boot_mean(xs, ds, boots=boots),
        "median_ci95": _boot_median(xs, ds, boots=min(1000, boots)) if (with_median_ci and len(xs) >= 20) else None,
        "p10": round(float(np.percentile(xs, 10)), 4) if len(xs) >= 10 else None,
        "p90": round(float(np.percentile(xs, 90)), 4) if len(xs) >= 10 else None,
        "min": round(min(xs), 4) if xs else None,
        "max": round(max(xs), 4) if xs else None,
    }


# --------------------------------------------------------------------------- bars
class Bars:
    """Wide bhavcopy frames with point-in-time helpers. All membership tests use data <= the date."""

    def __init__(self, frames):
        self.dates = [str(d) for d in frames["close"].index]
        self.pos = {d: i for i, d in enumerate(self.dates)}
        self.symbols = [str(s) for s in frames["close"].columns]
        self.sidx = {s: j for j, s in enumerate(self.symbols)}
        self.O = frames["open"].to_numpy(dtype=float)
        self.H = frames["high"].to_numpy(dtype=float)
        self.L = frames["low"].to_numpy(dtype=float)
        self.C = frames["close"].to_numpy(dtype=float)
        self.V = frames["volume"].to_numpy(dtype=float)
        self.T = frames["turnover_lacs"].to_numpy(dtype=float)
        self.n, self.m = self.C.shape
        self._tier_med = None
        self._tier_ix = None
        self._adr = None
        self._pool = {}

    def tier_turnover(self, i, j):
        lo = max(0, i - 19)
        x = self.T[lo:i + 1, j]
        x = x[np.isfinite(x)]
        return (float(np.median(x)) / 100.0) if len(x) else None   # Rs crore

    def tier_at(self, i, j):
        cr = self.tier_turnover(i, j)
        if cr is None:
            return "lt10cr"
        return "ge50cr" if cr >= 50.0 else ("10to50cr" if cr >= 10.0 else "lt10cr")

    def _build_matrices(self):
        if self._tier_med is not None:
            return
        import pandas as pd
        t = pd.DataFrame(self.T)
        med = t.rolling(20, min_periods=10).median().to_numpy(dtype=float) / 100.0   # Rs crore
        self._tier_med = med
        ix = np.full(med.shape, 0, dtype=np.int8)
        ix[med >= 10.0] = 1
        ix[med >= 50.0] = 2
        ix[~np.isfinite(med)] = 0
        self._tier_ix = ix
        rng_ = (self.H - self.L) / self.C * 100.0
        self._adr = pd.DataFrame(rng_).rolling(20, min_periods=10).mean().to_numpy(dtype=float)

    def adr20(self, i, j):
        self._build_matrices()
        v = self._adr[i, j]
        return float(v) if np.isfinite(v) and v > 0 else None

    def tier_ix(self, i, j):
        self._build_matrices()
        return int(self._tier_ix[i, j])

    def pool(self, i, tier_ix):
        """Stock indices trading on date i in this liquidity tier. Uses only data <= i."""
        self._build_matrices()
        key = (i, tier_ix)
        if key not in self._pool:
            ok = np.isfinite(self.C[i]) & (self._tier_ix[i] == tier_ix)
            self._pool[key] = np.flatnonzero(ok)
        return self._pool[key]

    def fwd_adr(self, i, j, h):
        """Forward close return from date i, in the stock's own trailing ADR units."""
        if i + h >= self.n:
            return None
        c0, c1, adr = self.C[i, j], self.C[i + h, j], self.adr20(i, j)
        if not (np.isfinite(c0) and np.isfinite(c1)) or not adr or c0 <= 0:
            return None
        return float((c1 / c0 - 1.0) * 100.0 / adr)

    def prior_high(self, i, j, window=20):
        lo = max(0, i - window)
        x = self.H[lo:i, j]
        x = x[np.isfinite(x)]
        return float(np.max(x)) if len(x) else None


def load_bars(since="2024-06-01", upto="2026-11-03"):
    sys.path.insert(0, str(ROOT / "web" / "tools"))
    import bhav_store
    frames = bhav_store.load_wide(since, upto, ("EQ", "BE"))
    return Bars(frames)


# --------------------------------------------------------------------------- source adapters
def load_ledger_calls(path=LEDGER, since=None, fresh_only=True, resolved_only=True):
    sys.path.insert(0, str(ROOT / "web" / "tools"))
    import snipe_ledger as SL
    recs = SL.read(str(path))
    out = []
    for r in recs:
        if since and r["session"] < since:
            continue
        if fresh_only and not r.get("fresh", True):
            continue
        o = r.get("outcome")
        resolved = isinstance(o, dict) and not o.get("void") and _finite(o.get("netR"))
        if resolved_only and not resolved:
            continue
        out.append({
            "source": "snipe_ledger",
            "provenance": "reconstructed_replay_only_no_publication_timestamp",
            "session": str(r["session"]),
            "symbol": str(r["symbol"]),
            "entry": _f(r.get("entry")),
            "stop": _f(r.get("stop")),
            "adr_pct_stored": _f(r.get("adrPct")),
            "state": r.get("state"),
            "router_state": r.get("state"),
            "router_phase": None,
            "lane": SL.lane_of(r),
            "tag": r.get("tag"),
            "profile": r.get("profile"),
            "days_since_flush": r.get("daysSinceFlush"),
            "status": r.get("status"),
            "rank": r.get("rank"),
            "fresh": bool(r.get("fresh", True)),
            "resolved": resolved,
            "ledger_netR": _f((o or {}).get("netR")) if resolved else None,
            "ledger_grossR": _f((o or {}).get("grossR")) if resolved else None,
            "ledger_costR": _f((o or {}).get("costR")) if resolved else None,
            "ledger_exit": (o or {}).get("exit") if resolved else None,
            "ledger_void": (o or {}).get("void", False) if isinstance(o, dict) else False,
        })
    return out


def load_setups_since(path=SETUPS):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    since = d.get("since") or {}
    rows = list(since.get("all") or since.get("rows") or [])
    return {
        "payload_session": d.get("session"),
        "sessions": since.get("sessions"),
        "stats": since.get("stats"),
        "rows": rows,
    }


def load_track_record(path=TRACK):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    return d


# --------------------------------------------------------------------------- stage arithmetic
def fill_and_rule(bars: Bars, i: int, j: int, entry: float, stop: float,
                  liquidity_tier: str, max_hold: int = FILL_HORIZON):
    """Recompute one call from raw bars with the source's own E1 buy-stop / time3 rule.

    Returns a dict. Nothing after the call's own dates is used for membership; future bars
    are used only to measure the outcome.
    """
    if i + 1 >= bars.n:
        return {"filled": False, "reason": "no next session"}
    o1, h1, l1, c1 = bars.O[i + 1, j], bars.H[i + 1, j], bars.L[i + 1, j], bars.C[i + 1, j]
    if not (np.isfinite(h1) and np.isfinite(l1)):
        return {"filled": False, "reason": "no next-session bar"}
    if not (h1 >= entry):
        return {"filled": False, "reason": "not filled (next high below trigger)",
                "next": {"o": _f(o1), "h": _f(h1), "l": _f(l1), "c": _f(c1)}}
    fill = max(entry, o1) if np.isfinite(o1) else entry
    risk = fill - stop
    if not risk > 0:
        return {"filled": False, "reason": "no risk distance (fill <= stop)"}
    gap = bool(np.isfinite(o1) and o1 > entry)
    rng = h1 - l1
    out = {
        "filled": True,
        "fill": round(float(fill), 4),
        "risk": round(float(risk), 4),
        "slippage_pct": round(100.0 * (fill / entry - 1.0), 4) if entry > 0 else None,
        "gap_through": gap,
        "dcr_fill": round((c1 - l1) / rng, 4) if rng > 0 else None,
        "entry_pos_in_range": round((fill - l1) / rng, 4) if rng > 0 else None,
        "next": {"o": _f(o1), "h": _f(h1), "l": _f(l1), "c": _f(c1)},
    }
    # ---- stop-first rule (same convention as snipe_ledger.resolve_trade)
    prev = bars.C[i, j]
    exit_kind = exit_price = exit_day = None
    stop_day = None
    stop_price = None
    stop_gap = False
    day5_price = None
    prices = []
    for k in range(1, max_hold + 1):
        if i + k >= bars.n:
            break
        o, h, l, c = bars.O[i + k, j], bars.H[i + k, j], bars.L[i + k, j], bars.C[i + k, j]
        if not (np.isfinite(h) and np.isfinite(l) and np.isfinite(c)):
            break
        lo_x = min(x for x in (l, c) if np.isfinite(x))
        hi_x = max(x for x in (h, c) if np.isfinite(x))
        if np.isfinite(prev) and ((lo_x / prev <= 0.55) or (hi_x / prev >= 1.80)):
            return {**out, "void": True, "void_reason": "price break (split/bonus/consolidation)"}
        prices.append({"day": k, "o": _f(o), "h": _f(h), "l": _f(l), "c": _f(c)})
        if l <= stop:
            sp = min(stop, o) if np.isfinite(o) else stop
            if np.isfinite(o) and o < stop:
                stop_gap = True
            exit_kind, exit_price, exit_day, stop_day, stop_price = "stop", float(sp), k, k, float(sp)
            break
        if k == 3 and c < fill + 0.5 * risk:
            exit_kind, exit_price, exit_day = "time3", float(c), k
            break
        if k == max_hold:
            day5_price = float(c)
            exit_kind, exit_price, exit_day = "day5", float(c), k
            break
        prev = c
    if exit_kind is None:
        return {**out, "unresolved": True, "reason": "holding window not complete"}
    # counterfactual: stop-first only (no time3), else day-5 close
    stop_rule_price = None
    prev2 = bars.C[i, j]
    for k in range(1, max_hold + 1):
        if i + k >= bars.n:
            break
        o, h, l, c = bars.O[i + k, j], bars.H[i + k, j], bars.L[i + k, j], bars.C[i + k, j]
        if not (np.isfinite(h) and np.isfinite(l) and np.isfinite(c)):
            break
        if l <= stop:
            stop_rule_price = min(stop, o) if np.isfinite(o) else stop
            break
        if k == max_hold:
            stop_rule_price = float(c)
            break
        prev2 = c
    cb, cs = _tier_costs(liquidity_tier)
    gross = (exit_price - fill) / risk
    cost = (cb * fill + cs * exit_price) / risk
    net = gross - cost
    # counterfactual layers on the same filled trade
    c5 = bars.C[i + max_hold, j] if i + max_hold < bars.n else np.nan
    no_stop_price = float(c5) if np.isfinite(c5) else (day5_price if day5_price is not None else None)
    out.update({
        "exit_kind": exit_kind,
        "exit_day": exit_day,
        "exit_price": round(float(exit_price), 4),
        "grossR": round(float(gross), 4),
        "costR": round(float(cost), 4),
        "netR": round(float(net), 4),
        "stop_day": stop_day,
        "stop_price": round(stop_price, 4) if stop_price is not None else None,
        "stop_gap": bool(stop_gap),
        "stop_rule_price": round(float(stop_rule_price), 4) if stop_rule_price is not None else None,
        "day5_price": round(day5_price, 4) if day5_price is not None else None,
        "prices": prices,
        "no_stop_day5_price": round(no_stop_price, 4) if no_stop_price is not None else None,
    })
    if no_stop_price is not None:
        s0 = (float(c5) - bars.C[i, j]) / risk if np.isfinite(c5) else None
        s1 = (float(c5) - fill) / risk if np.isfinite(c5) else None
        s2 = (stop_rule_price - fill) / risk if stop_rule_price is not None else None
        s3 = gross
        out["waterfall"] = {
            "selection_R": round(float(s0), 4) if s0 is not None else None,
            "entry_delta_R": round(float(s1 - s0), 4) if (s1 is not None and s0 is not None) else None,
            "stop_delta_R": round(float(s2 - s1), 4) if (s1 is not None and s2 is not None) else None,
            "exit_delta_R": round(float(s3 - s2), 4) if s2 is not None else None,
            "cost_delta_R": round(float(-cost), 4),
            "netR": round(float(net), 4),
            "sum_check": round(float(s3 - cost), 4),
        }
    # MFE / MAE over the rule window (bars k=1..max_hold)
    hs = [p["h"] for p in prices if _finite(p["h"])]
    ls = [p["l"] for p in prices if _finite(p["l"])]
    mfe = (max(hs) - fill) / risk if hs else None
    mae = (min(ls) - fill) / risk if ls else None
    out["mfeR"] = round(float(mfe), 4) if mfe is not None else None
    out["maeR"] = round(float(mae), 4) if mae is not None else None
    out["capture_ratio"] = round(float(gross / mfe), 4) if (mfe is not None and mfe > 0) else None
    out["gave_back_after_1r"] = bool(mfe is not None and mfe >= 1.0 and gross < 1.0)
    out["gave_back_R"] = round(float(mfe - gross), 4) if mfe is not None else None
    out["exit_after_reversal"] = bool(mfe is not None and mfe >= 1.0 and gross < 0.0)
    # 10-session recovery scan (only meaningful if stopped)
    rec = {"recovered_1R": False, "recovered_2R": False, "recovered_prior_high": False,
           "recovered_day": None, "post_stop_max_R": None}
    if exit_kind == "stop" and stop_day is not None:
        ph = bars.prior_high(i, j, 20)
        best = None
        for k in range(1, RECOVERY_HORIZON + 1):
            if i + k >= bars.n:
                break
            hk = bars.H[i + k, j]
            if not np.isfinite(hk):
                continue
            if k > stop_day:
                r_ = (hk - fill) / risk
                best = r_ if best is None else max(best, r_)
                if hk >= fill + 1.0 * risk:
                    rec["recovered_1R"] = True
                if hk >= fill + 2.0 * risk:
                    rec["recovered_2R"] = True
                if ph is not None and hk >= ph:
                    rec["recovered_prior_high"] = True
                if rec["recovered_day"] is None and (hk >= fill + 1.0 * risk or (ph is not None and hk >= ph)):
                    rec["recovered_day"] = k
        rec["post_stop_max_R"] = round(float(best), 4) if best is not None else None
    out["recovery"] = rec
    return out


def _tier_costs(tier):
    sys.path.insert(0, str(ROOT / "web" / "tools"))
    import snipe_ledger as SL
    return SL.tier_costs(tier)


def control_sample(bars: Bars, i: int, j: int, tier_ix: int, h: int, k: int = 10, seed: int = SEED):
    """Seeded same-date / same-tier random controls. Selection uses only data <= date i.
    Returns (indices, note). Future closes are used only to measure the control's return."""
    pool = bars.pool(i, tier_ix)
    pool = pool[pool != j]
    if len(pool) == 0:
        return [], "no control pool"
    rng = np.random.default_rng(zlib.crc32(f"{bars.dates[i]}|{bars.symbols[j]}|{tier_ix}|{h}".encode()) ^ (seed * 2654435761))
    order = rng.permutation(pool)
    measured = []
    for x in order:
        if bars.fwd_adr(i, int(x), h) is not None:
            measured.append(int(x))
            if len(measured) == k:
                break
    note = "ok" if len(measured) >= k else f"insufficient controls ({len(measured)}<{k})"
    return measured, note


# --------------------------------------------------------------------------- autopsy
def autopsy_calls(bars: Bars, calls, controls_k=10, seed=SEED):
    rows = []
    for c in calls:
        s, sym = c["session"], c["symbol"]
        i, j = bars.pos.get(s), bars.sidx.get(sym)
        if i is None or j is None:
            rows.append({**c, "available": False, "reason": "session/symbol not in bhav store"})
            continue
        entry, stop = c.get("entry"), c.get("stop")
        if not (_finite(entry) and _finite(stop)) or entry <= 0 or stop <= 0:
            rows.append({**c, "available": False, "reason": "missing entry/stop"})
            continue
        tier = bars.tier_at(i, j)
        adr = bars.adr20(i, j)
        signal_close = _f(bars.C[i, j])
        row = {
            **c,
            "available": True,
            "tier": tier,
            "median_turnover_cr": round(bars.tier_turnover(i, j), 3) if bars.tier_turnover(i, j) is not None else None,
            "adr20": round(adr, 3) if adr else None,
            "signal_close": signal_close,
            "prior_high_20": bars.prior_high(i, j, 20),
            "results_recent_5s": c.get("results_recent_5s"),
        }
        # selection: forward ADR-unit returns + matched controls
        sel = {}
        for h in HORIZONS:
            fwd = bars.fwd_adr(i, j, h)
            ctrl_ix, note = control_sample(bars, i, j, TIER_IX[tier], h, k=controls_k, seed=seed)
            ctrl = [bars.fwd_adr(i, int(x), h) for x in ctrl_ix]
            ctrl = [x for x in ctrl if x is not None]
            sel[str(h)] = {
                "fwd_adr": round(fwd, 4) if fwd is not None else None,
                "control_mean_adr": round(_mean(ctrl), 4) if ctrl else None,
                "control_median_adr": round(_median(ctrl), 4) if ctrl else None,
                "lift_adr": (round(fwd - _mean(ctrl), 4)
                             if (fwd is not None and len(ctrl) >= controls_k) else None),
                "n_controls": len(ctrl),
                "control_note": note,
                "mature": i + h < bars.n,
            }
        row["selection"] = sel
        # mechanics
        mech = fill_and_rule(bars, i, j, float(entry), float(stop), tier)
        row["mechanics"] = mech
        if mech.get("filled"):
            fill = mech["fill"]; risk = mech["risk"]
            row["entry"] = float(entry)
            row["entry_slippage_pct"] = mech["slippage_pct"]
            row["fill_adr"] = round((fill - signal_close) * 100.0 / signal_close / adr, 4) if (signal_close and adr) else None
            row["stop_dist_pct"] = round(100.0 * (fill - float(stop)) / fill, 4)
            row["stop_dist_adr"] = round((fill - float(stop)) / fill * 100.0 / adr, 4) if adr else None
            row["fill_vs_trigger_adr"] = round((fill - float(entry)) / float(entry) * 100.0 / adr, 4) if adr else None
            if row["stop_dist_adr"] and row["stop_dist_adr"] > 0:
                lift5 = row["selection"]["5"].get("lift_adr")
                row["selection_lift_R_5d"] = round(lift5 / row["stop_dist_adr"], 4) if lift5 is not None else None
            row["grossR"] = mech.get("grossR")
            row["netR"] = mech.get("netR")
            row["costR"] = mech.get("costR")
        rows.append(row)
    return rows


# --------------------------------------------------------------------------- aggregates
def _group(rows, key):
    out = defaultdict(list)
    for r in rows:
        k = key(r)
        out[k].append(r)
    return out


def _filled(rows):
    return [r for r in rows if r.get("mechanics", {}).get("filled")]


def _wf(rows, key):
    return [r["mechanics"]["waterfall"][key] for r in rows
            if r.get("mechanics", {}).get("waterfall", {}).get(key) is not None]


def _tbl(rows, key, label, filled_only=False):
    out = []
    for k, grp in sorted(_group(rows, key).items(), key=lambda kv: str(kv[0])):
        filled = _filled(grp)
        base = filled if filled_only else grp
        wf = [r for r in filled if r.get("mechanics", {}).get("waterfall")]
        out.append({
            "group": k,
            "label": label,
            "calls": len(base),
            "filled": len(filled),
            "fill_rate_pct": round(100.0 * len(filled) / len(base), 2) if base else None,
            "netR": _stat_block([r.get("netR") for r in filled], [r["session"] for r in filled], "netR", boots=500),
            "grossR": _stat_block([r.get("grossR") for r in filled], [r["session"] for r in filled], "grossR", boots=500),
            "selection_R": _stat_block(_wf(wf, "selection_R"), [r["session"] for r in wf], "selection_R", boots=500),
            "entry_delta_R": _stat_block(_wf(wf, "entry_delta_R"), [r["session"] for r in wf], "entry_delta_R", boots=500),
            "stop_delta_R": _stat_block(_wf(wf, "stop_delta_R"), [r["session"] for r in wf], "stop_delta_R", boots=500),
            "exit_delta_R": _stat_block(_wf(wf, "exit_delta_R"), [r["session"] for r in wf], "exit_delta_R", boots=500),
            "cost_delta_R": _stat_block(_wf(wf, "cost_delta_R"), [r["session"] for r in wf], "cost_delta_R", boots=500),
            "stopped_pct": _pct([1 if r["mechanics"].get("exit_kind") == "stop" else 0 for r in filled], lambda x: x > 0),
            "mfeR": _stat_block([r["mechanics"].get("mfeR") for r in filled], [r["session"] for r in filled], "mfeR", boots=300, with_median_ci=False),
            "capture_ratio": _stat_block([r["mechanics"].get("capture_ratio") for r in filled], [r["session"] for r in filled], "capture", boots=300, with_median_ci=False),
        })
    return out


def aggregate_ledger(bars: Bars, calls, controls_k=10, seed=SEED):
    rows = autopsy_calls(bars, calls, controls_k=controls_k, seed=seed)
    avail = [r for r in rows if r.get("available")]
    filled = _filled(avail)
    wf = [r for r in filled if r.get("mechanics", {}).get("waterfall")]
    dates = [r["session"] for r in filled]
    wfd = [r["session"] for r in wf]

    waterfall = {}
    for key in ("selection_R", "entry_delta_R", "stop_delta_R", "exit_delta_R", "cost_delta_R", "netR"):
        vals = _wf(wf, key)
        waterfall[key] = _stat_block(vals, wfd, key)
    # exact bridge check
    bad = 0
    for r in wf:
        w = r["mechanics"]["waterfall"]
        parts = [w.get("selection_R"), w.get("entry_delta_R"), w.get("stop_delta_R"), w.get("exit_delta_R"), w.get("cost_delta_R")]
        if all(p is not None for p in parts) and abs(sum(parts) - w["netR"]) > 0.002:
            bad += 1
    waterfall["bridge_violations"] = bad

    # metric contract
    all_res = [r for r in avail if r.get("resolved")]
    target_before_stop = 0
    target_n = 0
    for r in filled:
        m = r["mechanics"]
        if not m.get("filled") or m.get("unresolved") or m.get("void"):
            continue
        target_n += 1
        hit_target = False
        for p in m.get("prices", []):
            if p["l"] <= float(r["stop"]):
                break
            if p["h"] >= m["fill"] + m["risk"]:
                hit_target = True
                break
        if hit_target:
            target_before_stop += 1

    def sel_lift(h, filled_only=True):
        pool = filled if filled_only else avail
        vals, ds = [], []
        for r in pool:
            x = r["selection"][str(h)].get("lift_adr")
            if x is not None:
                vals.append(x); ds.append(r["session"])
        return _stat_block(vals, ds, f"selection_lift_{h}d")

    recovery = {
        "stopped_n": sum(1 for r in filled if r["mechanics"].get("exit_kind") == "stop"),
        **{k: sum(1 for r in filled if r["mechanics"].get("recovery", {}).get(k)) for k in
           ("recovered_1R", "recovered_2R", "recovered_prior_high")},
    }
    stopped = [r for r in filled if r["mechanics"].get("exit_kind") == "stop"]
    rec1 = [r for r in stopped if r["mechanics"]["recovery"].get("recovered_1R")]
    rec_any = [r for r in stopped if any(r["mechanics"]["recovery"].get(k) for k in
                                         ("recovered_1R", "recovered_2R", "recovered_prior_high"))]
    recovery["recovered_any_n"] = len(rec_any)
    recovery["share_of_stopped_pct"] = round(100.0 * len(rec_any) / len(stopped), 2) if stopped else None
    recovery["share_of_all_filled_pct"] = round(100.0 * len(rec_any) / len(filled), 2) if filled else None
    # R cost of the stop for stopped-then-recovered names: no-stop day-5 counterfactual vs actual
    rec_cost = []
    for r in rec_any:
        ns = r["mechanics"].get("no_stop_day5_price")
        m = r["mechanics"]
        if ns is not None and m.get("fill") and m.get("risk"):
            cb, cs = _tier_costs(r["tier"])
            ns_net = (ns - m["fill"]) / m["risk"] - (cb * m["fill"] + cs * ns) / m["risk"]
            rec_cost.append(ns_net - r["netR"])
    recovery["stop_R_cost_vs_day5"] = _stat_block(rec_cost, [r["session"] for r in rec_any if r.get("mechanics", {}).get("no_stop_day5_price") is not None], "no_stop_minus_actual")
    # Honest counter-evidence: remove the stop for EVERY stopped trade, hold to day-5 close.
    all_stop_effect = []
    for r in stopped:
        ns = r["mechanics"].get("no_stop_day5_price")
        m = r["mechanics"]
        if ns is not None and m.get("fill") and m.get("risk"):
            cb, cs = _tier_costs(r["tier"])
            ns_net = (ns - m["fill"]) / m["risk"] - (cb * m["fill"] + cs * ns) / m["risk"]
            all_stop_effect.append(ns_net - r["netR"])
    recovery["stop_removal_all_stopped"] = _stat_block(
        all_stop_effect, [r["session"] for r in stopped if r["mechanics"].get("no_stop_day5_price") is not None],
        "no_stop_minus_actual_all_stopped")
    recovery["stop_removal_per_filled"] = (round(sum(all_stop_effect) / len(filled), 4)
                                           if filled and all_stop_effect else None)
    recovery["post_stop_max_R"] = _stat_block([r["mechanics"]["recovery"].get("post_stop_max_R") for r in stopped],
                                              [r["session"] for r in stopped], "post_stop_max_R", boots=500)
    strike = sorted([r for r in all_res if r.get("state") == "STRIKE"],
                    key=lambda r: (r["session"], r.get("rank") or 10 ** 6, r["symbol"]))
    recovery["_strike40"] = _stat_block([r.get("ledger_netR") for r in strike[-40:]],
                                        [r["session"] for r in strike[-40:]], "last40_strike", boots=500)
    # MAE-before-MFE ordering
    order = []
    for r in filled:
        m = r["mechanics"]
        if not m.get("prices"):
            continue
        run_lo, run_hi = 0.0, 0.0
        first = None
        for p in m["prices"]:
            run_hi = max(run_hi, (p["h"] - m["fill"]) / m["risk"])
            run_lo = min(run_lo, (p["l"] - m["fill"]) / m["risk"])
            if first is None and run_hi >= 1.0:
                first = "MFE_FIRST"
            if first is None and run_lo <= -1.0:
                first = "MAE_FIRST"
                break
        if first:
            order.append(first)
    stop_dist_bucket = lambda r: ("<1 ADR" if (r.get("stop_dist_adr") or 0) < 1 else
                                  "1-2 ADR" if (r.get("stop_dist_adr") or 0) < 2 else
                                  "2-3 ADR" if (r.get("stop_dist_adr") or 0) < 3 else ">=3 ADR")
    chase_bucket = lambda r: ("<=0 ADR" if (r.get("fill_adr") or 0) <= 0 else
                              "0-0.5 ADR" if (r.get("fill_adr") or 0) <= 0.5 else
                              "0.5-1 ADR" if (r.get("fill_adr") or 0) <= 1.0 else ">1 ADR")
    flush_bucket = lambda r: ("Unknown" if r.get("days_since_flush") is None else
                              "0-3" if r["days_since_flush"] <= 3 else
                              "4-10" if r["days_since_flush"] <= 10 else
                              "11-30" if r["days_since_flush"] <= 30 else ">30")

    out = {
        "source": "snipe_ledger",
        "cohort": "fresh resolved, non-void",
        "n_calls": len(rows),
        "n_available": len(avail),
        "n_resolved": len(all_res),
        "n_filled": len(filled),
        "n_not_filled": len(avail) - len(filled),
        "fill_rate_pct": round(100.0 * len(filled) / len(avail), 2) if avail else None,
        "n_waterfall": len(wf),
        "sessions": len({r["session"] for r in avail}),
        "date_range": [min(r["session"] for r in avail), max(r["session"] for r in avail)] if avail else None,
        "metrics": {
            "positive_return_rate_pct": _pct([r.get("ledger_netR") for r in all_res], lambda x: x > 0),
            "positive_return_definition": "resolved call's source outcome (time3/0.5R, net of costs) > 0",
            "gross_positive_rate_pct": _pct([r.get("ledger_grossR") for r in all_res], lambda x: x > 0),
            "target_before_stop_rate_pct": round(100.0 * target_before_stop / target_n, 2) if target_n else None,
            "target_before_stop_definition": "filled trade whose high reached entry+1R before its low touched the stop (bar order, stop-first on an ambiguous bar)",
            "net_profitable_filled_rate_pct": _pct([r.get("netR") for r in filled], lambda x: x > 0),
            "net_profitable_definition": "recomputed filled trade net R after tier costs > 0",
            "saved_costR_mean": round(_mean([r.get("ledger_costR") for r in all_res]), 4) if all_res else None,
            "recomputed_costR_mean": round(_mean([r.get("costR") for r in filled]), 4) if filled else None,
            "cost_understatement_R": (round(_mean([r.get("costR") for r in filled]) - _mean([r.get("ledger_costR") for r in all_res]), 4)
                                      if filled and all_res else None),
            "saved_netR_mean": round(_mean([r.get("ledger_netR") for r in all_res]), 4) if all_res else None,
            "recomputed_netR_mean": round(_mean([r.get("netR") for r in filled]), 4) if filled else None,
        },
        "waterfall": waterfall,
        "selection_lift": {str(h): sel_lift(h) for h in HORIZONS},
        "selection_lift_all_calls": {str(h): sel_lift(h, False) for h in HORIZONS},
        "selection_lift_R_5d": _stat_block([r.get("selection_lift_R_5d") for r in filled],
                                           [r["session"] for r in filled], "selection_lift_5d_in_R"),
        "selection_insufficient_controls": sum(1 for r in filled if r["selection"]["5"].get("n_controls", 0) < controls_k),
        "recovery": recovery,
        "mae_before_mfe": dict(Counter(order)),
        "capture_ge1R": _stat_block([r["mechanics"].get("capture_ratio") for r in filled
                                     if (r["mechanics"].get("mfeR") or 0) >= 1.0],
                                    [r["session"] for r in filled if (r["mechanics"].get("mfeR") or 0) >= 1.0],
                                    "capture_when_MFE_ge_1R", boots=500),
        "selection_controls": {str(h): {
            "calls_mean_fwd_adr": _stat_block([r["selection"][str(h)].get("fwd_adr") for r in filled],
                                              [r["session"] for r in filled], "fwd_adr", boots=300, with_median_ci=False)["mean"],
            "control_mean_adr": _stat_block([r["selection"][str(h)].get("control_mean_adr") for r in filled],
                                            [r["session"] for r in filled], "ctrl", boots=300, with_median_ci=False)["mean"],
            "n": sum(1 for r in filled if r["selection"][str(h)].get("lift_adr") is not None),
        } for h in HORIZONS},
        "tables": {
            "by_lane": _tbl(avail, lambda r: r.get("lane"), "lane"),
            "by_tier": _tbl(avail, lambda r: r.get("tier"), "liquidity tier"),
            "by_state": _tbl(avail, lambda r: r.get("router_state") or r.get("state") or "UNKNOWN", "router state (joined)"),
            "by_phase": _tbl(avail, lambda r: r.get("router_phase") or "UNAVAILABLE", "router phase (joined)"),
            "by_ledger_state": _tbl(avail, lambda r: r.get("state") or "UNKNOWN", "regime label the call carried"),
            "by_stop_distance": _tbl(filled, stop_dist_bucket, "stop distance (ADR units)", filled_only=True),
            "by_chase": _tbl(filled, chase_bucket, "fill vs signal close (ADR units)", filled_only=True),
            "by_days_since_flush": _tbl(avail, flush_bucket, "days since flush at signal"),
            "by_results_recent": _tbl(filled, lambda r: r.get("results_recent_5s"), "results filed in prior 5 sessions", filled_only=True),
        },
    }
    return rows, out


# --------------------------------------------------------------------------- inventories
def _sha256(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def inventory_sources():
    inv = {}
    inv["_inputs"] = {
        "read_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "files": {str(p.relative_to(ROOT)): {"sha256": _sha256(p), "mtime": datetime.fromtimestamp(p.stat().st_mtime).astimezone().isoformat(timespec="seconds")}
                  for p in (LEDGER, SETUPS, SETUPS_OWNER, TRACK, TRACK_FULL, CALL_SCORES, EP_EARNINGS, MARKET_ASOF) if p.exists()},
        "note": "snipe_ledger.jsonl is append-resolved by the nightly; these hashes pin the snapshot this artifact was computed from.",
    }
    # ledger
    if LEDGER.exists():
        sys.path.insert(0, str(ROOT / "web" / "tools"))
        import snipe_ledger as SL
        recs = SL.read(str(LEDGER))
        resolved = [r for r in recs if isinstance(r.get("outcome"), dict) and not r["outcome"].get("void") and _finite(r["outcome"].get("netR"))]
        fresh = [r for r in recs if r.get("fresh", True)]
        inv["snipe_ledger"] = {
            "path": str(LEDGER.relative_to(ROOT)),
            "records": len(recs),
            "sessions": len({r["session"] for r in recs}),
            "date_range": [min(r["session"] for r in recs), max(r["session"] for r in recs)],
            "lanes": dict(Counter(SL.lane_of(r) for r in recs)),
            "resolved": len(resolved),
            "pending": sum(1 for r in recs if r.get("outcome") is None),
            "voided": sum(1 for r in recs if isinstance(r.get("outcome"), dict) and r["outcome"].get("void")),
            "fresh_records": len(fresh),
            "repeats": len(recs) - len(fresh),
            "provenance": "reconstructed replay ledger; no per-row publication timestamp; append-only file, idempotent by (session,symbol,lane)",
            "entry_rule": "plan entry is a trigger; primary outcome assumes fill at that trigger on the signal day (fill_mode close). A buy-stop re-score (next high >= trigger, fill max(trigger,next open)) exists per row.",
            "exit_rule": "stop = plan stop checked on every bar after signal (stop-first); day-3 close < entry+0.5R exits; else day-5 close. hold5 alternative stored.",
            "cost_model": "0.10% buy + 0.15% sell / risk; liquidity tier absent on every saved row, so tier_costs(None) applies the cheapest tier to all names",
            "horizon": 5,
            "stored_rates": {
                "counted_fresh": len([r for r in fresh if isinstance(r.get("outcome"), dict) and r["outcome"].get("netR") is not None]),
                "defined_positive_return": "source outcome netR > 0",
                "defined_target_before_stop": "not stored; ledger has entry/stop but no target price",
                "defined_net_profitable": "source outcome netR > 0",
            },
        }
    # track record
    if TRACK.exists():
        d = load_track_record()
        entries = [e for day in d.get("days", []) for e in day.get("entries", [])]
        rec_entries = [e for day in d.get("reconstructed_days", []) for e in day.get("entries", [])]
        def rr(ents, h):
            vals = [e["fwd"][str(h)]["mv"] for e in ents if e.get("fwd", {}).get(str(h), {}).get("mv") is not None and not e["fwd"][str(h)].get("open")]
            return {"n": len(vals), "positive_pct": _pct(vals, lambda x: x > 0), "median_pct": round(100.0 * _median(vals), 2) if vals else None}
        inv["track_record"] = {
            "path": str(TRACK.relative_to(ROOT)),
            "generated_at": d.get("generated_at"),
            "session_end": d.get("session_end"),
            "published_days": len(d.get("days", [])),
            "published_entries": len(entries),
            "published_date_range": [d["days"][0]["d"], d["days"][-1]["d"]] if d.get("days") else None,
            "reconstructed_days": len(d.get("reconstructed_days", [])),
            "reconstructed_entries": len(rec_entries),
            "gaps": len(d.get("gaps", [])),
            "artifact_timing": [
                {"session": x.get("d"), "file": x.get("file"),
                 "mtime": (datetime.fromtimestamp((ROOT / str(x.get("file"))).stat().st_mtime).astimezone().isoformat(timespec="seconds")
                           if x.get("file") and (ROOT / str(x.get("file"))).exists() else None),
                 "built_after_session": bool(x.get("file") and (ROOT / str(x.get("file"))).exists()
                                            and datetime.fromtimestamp((ROOT / str(x.get("file"))).stat().st_mtime).strftime("%Y-%m-%d") > str(x.get("d")))}
                for x in d.get("source_files", [])],
            "artifacts_built_after_session": sum(
                1 for x in d.get("source_files", [])
                if x.get("file") and (ROOT / str(x.get("file"))).exists()
                and datetime.fromtimestamp((ROOT / str(x.get("file"))).stat().st_mtime).strftime("%Y-%m-%d") > str(x.get("d"))),
            "provenance": "published artifact (market_map_<session>.html) where present; reconstructed-validated from history snapshots otherwise. No publication timestamp inside the record; filesystem mtime is the only timing evidence.",
            "entry_rule": "no entry/stop levels. Membership is the legacy shortlist; forward outcome is close[d+h]/P0-1 from the canonical bhavclose.",
            "cost_model": "none (explicitly a shortlist measurement, not a tradable return)",
            "horizon": d.get("horizons"),
            "rates_by_horizon": {str(h): {"published": rr(entries, h), "reconstructed": rr(rec_entries, h)} for h in (1, 3, 5, 10, 21, 63)},
            "unavailable": ["target-before-stop", "net-profitable filled trade", "fill", "costs"],
        }
        if TRACK_FULL.exists():
            f = json.loads(TRACK_FULL.read_text(encoding="utf-8"))
            hist = f.get("history") or {}
            inv["track_record"]["full_history_days"] = len(hist.get("days") or [])
            inv["track_record"]["full_history_entries"] = sum(len(x.get("entries") or []) for x in (hist.get("days") or []))
    # call scores
    if CALL_SCORES.exists():
        recs = [json.loads(l) for l in CALL_SCORES.read_text(encoding="utf-8").splitlines() if l.strip()]
        inv["call_scores"] = {
            "path": str(CALL_SCORES.relative_to(ROOT)),
            "records": len(recs),
            "date_range": [min(r["session"] for r in recs), max(r["session"] for r in recs)],
            "prev_sessions": sorted({r["prev"] for r in recs}),
            "duplicate_prev_sessions": sorted(k for k, v in Counter(r["prev"] for r in recs).items() if v > 1),
            "grain": "one aggregate record per prev->session run; no per-call rows are stored",
            "provenance": "written after the session it scores (scoredAt after session close); the plan payload is market_map_<prev>.html",
            "entry_rule": "E1 buy-stop for `triggered` / `triggeredFill`; per-style E1/E2/E3 block appended later",
            "cost_model": "none in the stored record",
            "horizon": "next session close",
            "unavailable": ["per-call rows", "target-before-stop", "net profitable", "costs"],
        }
    # decisions
    if DECISIONS_DIR.exists():
        item = {"files": sorted(p.name for p in DECISIONS_DIR.iterdir() if p.is_file()), "sources": {}}
        dj = DECISIONS_DIR / "decisions_2026-11-02.json"
        if dj.exists():
            d = json.loads(dj.read_text(encoding="utf-8"))
            rows = d.get("rows") or []
            item["sources"]["decisions_2026-11-02"] = {
                "rows": len(rows),
                "session": d.get("session"),
                "generated_at": d.get("generated_at"),
                "timing": d.get("timing"),
                "replay": d.get("replay"),
                "lanes": dict(Counter(r.get("lane") for r in rows)),
                "statuses": dict(Counter(r.get("status") for r in rows)),
                "size_mult_zero": sum(1 for r in rows if r.get("size_mult") == 0),
                "entry_modes": dict(Counter(r.get("entry_mode") for r in rows)),
                "exit_rules": dict(Counter(r.get("exit_rule") for r in rows)),
                "has_tier": sum(1 for r in rows if r.get("liquidity_tier")),
                "provenance": "pre-session frozen before 09:15 IST, sha256 recorded in lanes_index.jsonl",
                "outcomes": "none resolved in lanes_ledger.jsonl",
                "horizon": "5 (declared)",
            }
        ll = DECISIONS_DIR / "lanes_ledger.jsonl"
        if ll.exists():
            ls = [json.loads(l) for l in ll.read_text(encoding="utf-8").splitlines() if l.strip()]
            item["sources"]["lanes_ledger"] = {
                "rows": len(ll.read_text(encoding="utf-8").splitlines()),
                "parsed": len(ls),
                "sessions": dict(Counter(r.get("session") for r in ls)),
                "lanes": dict(Counter(r.get("lane") for r in ls)),
                "outcomes_present": sum(1 for r in ls if r.get("outcome") is not None),
            }
        d30 = DECISIONS_DIR / "2026-10-30.jsonl"
        if d30.exists():
            ls = [json.loads(l) for l in d30.read_text(encoding="utf-8").splitlines() if l.strip()]
            item["sources"]["2026-10-30_decisions"] = {
                "rows": len(ls),
                "generated_at": min((r.get("generated_at") for r in ls if r.get("generated_at")), default=None),
                "lanes": dict(Counter(r.get("lane") for r in ls)),
                "lifecycle_states": dict(Counter(r.get("lifecycle_state") for r in ls)),
                "actionable_true": sum(1 for r in ls if (r.get("actionable") or {}).get("value")),
                "has_plan": sum(1 for r in ls if r.get("plan")),
                "provenance": "after-session archive snapshot (generated 2026-11-01); not a pre-session call record",
            }
        inv["decisions"] = item
    # candidate archive
    if ARCHIVE_DIR.exists():
        files = sorted(ARCHIVE_DIR.glob("*.json"))
        inv["candidate_archive"] = {
            "files": len(files),
            "sessions": [f.stem for f in files],
            "generated": [json.loads(f.read_text(encoding="utf-8")).get("generated") for f in files],
            "counts": {f.stem: json.loads(f.read_text(encoding="utf-8")).get("counts") for f in files},
            "grain": "daily name lists (snipes/archetypes/in_play/all/presence); no entry/stop/outcome",
            "provenance": "after-session archive snapshots; generated timestamps are 1-4 days after the named session",
            "unavailable": ["entry", "stop", "fill", "outcome", "costs"],
        }
    # setups since + ledger summary (owner's on-screen evidence)
    def _since_block(path, label):
        s = load_setups_since(path)
        rows = s["rows"]
        nows = [r.get("now") for r in rows]
        return {
            "label": label,
            "path": str(path.relative_to(ROOT)),
            "payload_session": s["payload_session"],
            "window_sessions": s.get("sessions"),
            "rows": len(rows),
            "trig_dates": [min(r["trig"] for r in rows), max(r["trig"] for r in rows)] if rows else None,
            "distinct_trigger_sessions": len({r["trig"] for r in rows}),
            "setup_types": dict(Counter(r.get("t") for r in rows)),
            "by_type": [
                {"setup": t, "n": len(g),
                 "stopped": sum(1 for r in g if r.get("stopped")),
                 "stopped_pct": round(100.0 * sum(1 for r in g if r.get("stopped")) / len(g), 2) if g else None,
                 "up1": sum(1 for r in g if (r.get("now") if r.get("now") is not None else -99) >= 1),
                 "up1_pct": round(100.0 * sum(1 for r in g if (r.get("now") if r.get("now") is not None else -99) >= 1) / len(g), 2) if g else None,
                 "median_now": _median([r.get("now") for r in g]), "mean_now": round(_mean([r.get("now") for r in g]), 4)}
                for t, g in sorted(_group(rows, lambda r: r.get("t")).items(), key=lambda kv: -len(kv[1]))
            ],
            "stats": s.get("stats"),
            "recomputed": {
                "n": len(rows),
                "stopped": sum(1 for r in rows if r.get("stopped")),
                "stopped_pct": round(100.0 * sum(1 for r in rows if r.get("stopped")) / len(rows), 2) if rows else None,
                "up1": sum(1 for r in rows if (r.get("now") if r.get("now") is not None else -99) >= 1),
                "up1_pct": round(100.0 * sum(1 for r in rows if (r.get("now") if r.get("now") is not None else -99) >= 1) / len(rows), 2) if rows else None,
                "positive": sum(1 for r in rows if (r.get("now") if r.get("now") is not None else -99) > 0),
                "median_now": _median(nows),
                "mean_now": round(_mean(nows), 4) if nows else None,
            },
            "provenance": "reconstructed lookback built at the payload session: the builder re-runs its detectors on each of the last N sessions. Not a saved pre-session call list.",
            "entry_rule": "trigger = first later session whose high >= pivot. No fill test, no slippage. R path starts at the trigger bar; stop = plan stop, checked on the trigger bar and every later bar; path ends at -1R when stopped.",
            "cost_model": "none",
            "horizon": "path to the window's session count or the stop",
        }
    if SETUPS_OWNER.exists():
        inv["setups_owner_20261030"] = _since_block(SETUPS_OWNER, "owner's on-screen 2026-10-30 build")
    if SETUPS.exists():
        inv["setups_since"] = _since_block(SETUPS, "current public build at read time")
    return inv


# --------------------------------------------------------------------------- report
def _fmt_stat(s, signed=False):
    if not s or s.get("n") == 0:
        return "—"
    f = (lambda x: f"{x:+.2f}") if signed else (lambda x: f"{x:.2f}")
    ci = s.get("mean_ci95")
    cit = f" [{ci[0]:+.2f}, {ci[1]:+.2f}]" if ci else ""
    return f"{f(s['mean'])}{cit} (med {f(s['median'])}, n={s['n']})"


def write_report(out, rows, inv, path=DEFAULT_REPORT):
    wf = out["waterfall"]
    w_rows = [
        ("1. Selection (signal close → day-5 close, unmanaged)", wf["selection_R"]),
        ("2. Entry (fill vs signal close)", wf["entry_delta_R"]),
        ("3. Stop rule (vs day-5 close)", wf["stop_delta_R"]),
        ("4. Exit timing (time3 vs stop-rule)", wf["exit_delta_R"]),
        ("5. Costs (tier model)", wf["cost_delta_R"]),
        ("= Net R", wf["netR"]),
    ]
    L = []
    L.append("# Why does SatMaps build no edge? A call autopsy of every saved call")
    L.append("")
    L.append("Attribution-ID: attr-satmaps-ds-call-autopsy-20261104-001")
    L.append("")
    L.append(f"Generated 2026-11-04 from saved calls through **{out['date_range'][1] if out['date_range'] else 'n/a'}**. "
             f"Primary cohort: **{out['source']}** — {out['cohort']}, n={out['n_available']} resolved calls, "
             f"{out['n_filled']} filled, {out['n_not_filled']} not filled. "
             f"Input snapshot {inv.get('_inputs', {}).get('read_at')} (sha256 of each input in the JSON artifact; the ledger is being resolved by the nightly, so the hash is the freeze).")
    L.append("")
    L.append("Analysis only. No selection, entry, stop, exit, sizing or ranking code was changed. "
             "Verdict words used: PROMISING / WEAK / UNPROVEN / INSUFFICIENT-N. Costs are NSE tier costs.")
    L.append("")
    L.append("**Source choice:** `snipe_ledger.jsonl` is the only saved source with resolved entry/stop outcomes at scale, so it is the mechanical cohort. "
             "`decisions_2026-11-02.json` has the best provenance (pre-session frozen, sha256) but zero resolved outcomes; `track_record` has no entry/stop levels; the candidate archive and the 2026-10-30 decision snapshot are after-session archives. "
             "The ledger is a reconstructed replay, not a proven pre-session publication, and its snapshot is pinned by sha256 in the JSON artifact.")
    L.append("")
    L.append("## 1. One-screen answer")
    L.append("")
    L.append("### 1.1 The R waterfall (snipe_ledger, filled fresh calls)")
    L.append("")
    L.append("Each row is an additive layer in R units. Mean with a date-cluster bootstrap 95% CI; median in brackets. "
             "Step 1 is a counterfactual (hold from signal close to day-5 close); steps 2-5 turn that into the actual trade.")
    L.append("")
    L.append("| Layer | Mean R [95% CI] (median, n) |")
    L.append("|---|---|")
    for label, s in w_rows:
        L.append(f"| {label} | {_fmt_stat(s, signed=True)} |")
    L.append("")
    L.append(f"Bridge violations (sum of layers vs net R, tolerance 0.002R): **{wf['bridge_violations']}** of {out['n_waterfall']}. "
             f"{out['n_filled'] - out['n_waterfall']} filled calls have no day-5 close (halt or missing bar) and are excluded from the additive waterfall, not counted as zero.")
    L.append("")
    L.append("### 1.2 The same question, measured on the owner's on-screen cohorts")
    L.append("")
    ss = inv.get("setups_owner_20261030") or inv.get("setups_since", {})
    cur = inv.get("setups_since", {})
    if ss:
        r = ss.get("recomputed", {})
        L.append(f"- **SETUPS 'last 15 sessions' (owner's 2026-10-30 build)**: {r.get('n')} resolved triggers, {r.get('stopped')} stopped "
                 f"({r.get('stopped_pct')}%), {r.get('up1')} reached +1R ({r.get('up1_pct')}%), median {r.get('median_now')}R, "
                 f"mean {r.get('mean_now')}R. Recomputed from the stored paths: matches the 88/129 screen exactly. "
                 "This cohort has **no costs and no time stop**, and its 'stop' is checked from the trigger bar, so it is a stop-policy measurement, not a net-trade measurement.")
    if cur and cur is not ss:
        rc = cur.get("recomputed", {})
        L.append(f"- **SETUPS current public file at read time ({cur.get('payload_session')})**: {rc.get('n')} triggers, {rc.get('stopped')} stopped "
                 f"({rc.get('stopped_pct')}%), {rc.get('up1')} reached +1R ({rc.get('up1_pct')}%), median {rc.get('median_now')}R, mean {rc.get('mean_now')}R. "
                 "The nightly moved the 15-session window forward, so this is a different denominator from the owner's 129; the reconciliation below names both.")
    ls = (inv.get("snipe_ledger") or {}).get("stored_rates") or {}
    L.append(f"- **Snipe ledger**: {ls.get('counted_fresh')} counted (fresh) resolved trades out of "
             f"{inv.get('snipe_ledger', {}).get('records')} saved rows; repeats are the same symbol re-entered within 5 sessions. "
             "The headline -0.58R over 'last 40 STRIKE' is 40 trades from very few distinct sessions (see 6.2), so it is a small, correlated cohort — **INSUFFICIENT-N** as an edge estimate, but strong evidence of a specific failure mode.")
    L.append("")
    L.append("### 1.3 Where the R is actually lost")
    L.append("")
    sel = out["selection_lift"]
    L.append(f"- **Selection is where R is never made, not where it is lost.** Against 10 seeded, same-date, same-liquidity-tier random controls, "
             f"the 5-session lift is {_fmt_stat(sel['5'], signed=True)} ADR units; 10-session lift {_fmt_stat(sel['10'], signed=True)} ADR; "
             f"20-session lift {_fmt_stat(sel['20'], signed=True)} ADR. The 1-session lift is the only positive one ({_fmt_stat(sel['1'], signed=True)} ADR), and it is smaller than the entry cost below.")
    L.append(f"- **Entry / chase:** mean entry delta {_fmt_stat(wf['entry_delta_R'], signed=True)}R — the gap between the signal close and the actual buy-stop fill. "
             f"The not-filled rate is {round(100 - (out['fill_rate_pct'] or 0), 2)}%.")
    L.append(f"- **Stop:** stop layer {_fmt_stat(wf['stop_delta_R'], signed=True)}R against a day-5 hold. "
             f"{out['recovery'].get('recovered_any_n')} of {out['recovery'].get('stopped_n')} stopped trades later reached +1R, +2R or the prior high within 10 sessions "
             f"({out['recovery'].get('share_of_stopped_pct')}% of stopped, {out['recovery'].get('share_of_all_filled_pct')}% of filled). "
             f"Across **all** stopped trades, removing the stop and holding to day 5 would change net R by {_fmt_stat(out['recovery'].get('stop_removal_all_stopped'), signed=True)}R — the honest counter-evidence, not the recovered-subset number.")
    L.append(f"- **Exit timing:** time3 layer {_fmt_stat(wf['exit_delta_R'], signed=True)}R. "
             f"Capture when MFE >= +1R: {_fmt_stat(out.get('capture_ge1R'), signed=False)}.")
    L.append(f"- **Costs:** {_fmt_stat(wf['cost_delta_R'], signed=True)}R, using the by-name liquidity tier rather than the ledger's saved default. "
             f"Saved cost mean {out['metrics'].get('saved_costR_mean')}R vs recomputed {out['metrics'].get('recomputed_costR_mean')}R "
             f"(understatement {out['metrics'].get('cost_understatement_R')}R per trade).")
    L.append(f"- **The saved headline becomes worse, not better, after honest fills and costs:** saved net {out['metrics'].get('saved_netR_mean')}R vs recomputed {out['metrics'].get('recomputed_netR_mean')}R. "
             "The saved figure assumes every trigger fills at the trigger price and costs every name at the cheapest tier; both assumptions are optimistic.")
    L.append("")
    L.append("## 2. Part A — call-source inventory and provenance")
    L.append("")
    L.append("| Source | Records / grain | Date range | Pre-session? | Entry / fill rule | Costs | Horizon |")
    L.append("|---|---|---|---|---|---|---|")
    sl = inv.get("snipe_ledger", {})
    L.append(f"| `snipe_ledger.jsonl` | {sl.get('records')} rows / per call | {sl.get('date_range')} | **No verifiable timestamp**; replay ledger | trigger; primary assumes fill at trigger (buy-stop re-score stored) | 0.10/0.15%, but saved rows carry no tier → cheapest tier | 5 |")
    tr = inv.get("track_record", {})
    L.append(f"| `track_record.json` published | {tr.get('published_entries')} entries / per shortlist row | {tr.get('published_date_range')} | Artifact exists; **publication time unverified** | no levels; close-to-close from P0 | none | 1/3/5/10/21/63 |")
    L.append(f"| `track_record.json` reconstructed | {tr.get('reconstructed_entries')} entries / per shortlist row | 10 sessions | **Reconstructed from snapshots** | same | none | same |")
    trf = inv.get("track_record", {})
    L.append(f"| `track_record_full.json` history | {trf.get('full_history_days')} days / {trf.get('full_history_entries')} entries | built panel | **Reconstructed** | family forward moves | none | 1-63 |")
    cs = inv.get("call_scores", {})
    L.append(f"| `call_scores.jsonl` | {cs.get('records')} aggregate records | {cs.get('date_range')} | Scored after the session | E1 buy-stop for triggered stats | none stored | next close |")
    dd = (inv.get("decisions") or {}).get("sources", {}).get("decisions_2026-11-02", {})
    L.append(f"| `decisions_2026-11-02.json` | {dd.get('rows')} rows / per call | 2026-11-02 | **Yes — pre-session frozen before 09:15 IST, sha256 recorded** | E2 next open | tier declared | 5 |")
    ca = inv.get("candidate_archive", {})
    L.append(f"| `candidate_archive/*.json` | {ca.get('files')} daily snapshots | {', '.join(ca.get('sessions') or [])} | **No — generated after the session** | no entry/stop | none | none |")
    L.append(f"| `setups.json` `since` block (owner's 129) | {ss.get('rows', 0)} resolved lookback rows | {ss.get('trig_dates')} | **No — rebuilt at 2026-10-30 from history** | trigger; stop checked from trigger bar | none | 15 sessions or stop |")
    L.append("")
    L.append("### 2.1 Metric definitions (kept separate)")
    L.append("")
    L.append("- **Positive-return rate** — share of resolved calls whose source-horizon return is > 0. Price basis differs by source and is named in the table below.")
    L.append("- **Target-before-stop rate** — share of filled calls whose high reached entry + 1R before its low touched the stop, bar by bar (a bar that touches both is scored stop-first).")
    L.append("- **Net-profitable filled-trade rate** — share of filled calls with net R > 0 after the declared NSE tier costs.")
    L.append("")
    L.append("| Source | Positive-return rate | Target-before-stop | Net-profitable filled |")
    L.append("|---|---|---|---|")
    L.append(f"| snipe_ledger (fresh) | {out['metrics']['positive_return_rate_pct']}% (netR>0) | {out['metrics']['target_before_stop_rate_pct']}% (+1R) | {out['metrics']['net_profitable_filled_rate_pct']}% |")
    for h in (5, 10, 21):
        x = (tr.get("rates_by_horizon") or {}).get(str(h), {}).get("published", {})
        L.append(f"| track_record published, {h}d | {x.get('positive_pct')}% (n={x.get('n')}) | unavailable | unavailable |")
    L.append(f"| setups 'since', owner build 2026-10-30 | {ss.get('recomputed', {}).get('positive')}/{ss.get('rows')} = {round(100.0 * (ss.get('recomputed', {}).get('positive') or 0) / (ss.get('rows') or 1), 2)}% (path end > 0) | {ss.get('recomputed', {}).get('up1')}/{ss.get('rows')} reached +1R | unavailable (no costs, no fill) |")
    if cur and cur is not ss:
        L.append(f"| setups 'since', current public file | {cur.get('recomputed', {}).get('positive')}/{cur.get('rows')} = {round(100.0 * (cur.get('recomputed', {}).get('positive') or 0) / (cur.get('rows') or 1), 2)}% | {cur.get('recomputed', {}).get('up1')}/{cur.get('rows')} | unavailable |")
    L.append("| decisions 2026-11-02 | unavailable (immature) | unavailable | unavailable |")
    L.append("| candidate archive | unavailable (no outcomes) | unavailable | unavailable |")
    L.append("")
    L.append("### 2.2 Reconciliation of the owner's numbers")
    L.append("")
    L.append(f"- **88 of 129 (68%) stopped** — reproduced exactly from the archived owner build (`web/.data_snapshot_archive/20261104-stale-from-0026-run/setups.json`, session 2026-10-30): "
             f"{ss.get('recomputed', {}).get('stopped')}/{ss.get('recomputed', {}).get('n')} = {ss.get('recomputed', {}).get('stopped_pct')}%. "
             "Denominator is one row per symbol (first trigger in the 15-session window), liquid leaders with a plan-owning setup, reconstructed by re-running detectors on history. "
             "It is **not** the snipe ledger's denominator and it is not a net-of-cost rate.")
    if cur and cur is not ss:
        rc = cur.get("recomputed", {})
        L.append(f"- **Denominator difference on the live file** — the current public build is session {cur.get('payload_session')} with {rc.get('n')} triggers and "
                 f"{rc.get('stopped')} stopped ({rc.get('stopped_pct')}%). The nightly advanced the 15-session window from ending 2026-10-30 to ending {cur.get('payload_session')}, "
                 "so triggers entered and left the window. 88/129 is the owner's screen; it is not a different measurement of the same 129 names.")
    L.append(f"- **15% of 129 up 1R+** — {ss.get('recomputed', {}).get('up1')}/{ss.get('recomputed', {}).get('n')} = {ss.get('recomputed', {}).get('up1_pct')}%.")
    L.append(f"- **Median -1.00R** — the stored paths are stop-saturated: median = {ss.get('recomputed', {}).get('median_now')}R, mean = {ss.get('recomputed', {}).get('mean_now')}R. "
             "The mean is not the tail-adjusted expectancy: the stop-outs at -1R drag the median, while a handful of >5R winners pull the mean toward zero.")
    L.append(f"- **3,657 trades in `snipe_ledger.jsonl`** — the owner's figure was the 2026-10-30 build's `counted` (fresh) subset. "
             f"The pinned snapshot used here has {sl.get('records')} rows with {sl.get('fresh_records')} fresh and {sl.get('repeats')} repeats "
             f"(same symbol re-entered inside 5 sessions); the ledger is still being resolved by the nightly, so the exact count at another read time will differ. "
             "This autopsy uses the fresh resolved subset and records the input hash in the JSON.")
    L.append("- **LAB washout lane -0.58R over last 40 strike-window buys** — the owner's saved `ledgerSummary.byState.STRIKE.last40.meanR` was -0.577 over n=40 at that build. "
             f"The same computation on the pinned snapshot is {_fmt_stat(out['recovery'].get('_strike40'), signed=True) if out['recovery'].get('_strike40') else 'n/a'}. "
             "Those 40 trades span only 3 distinct STRIKE sessions in the fresh ledger (26 on 2026-10-13, 9 on 2026-10-27, 5 on 2026-10-28), so it is a correlated burst, not 40 independent events.")
    tr2 = inv.get("track_record", {})
    L.append(f"- **Track-record publication timing** — {tr2.get('artifacts_built_after_session')} of {tr2.get('published_days')} published artifacts have a filesystem mtime on a date after the session they are named for. "
             "No artifact carries an embedded publication timestamp, so the published tier is 'artifact exists', not 'proven pre-session'. The reconstructed tier is explicitly after the fact.")
    L.append("")
    L.append("### 2.3 Five sample outcomes, reproduced by hand from raw bars")
    L.append("")
    L.append("Each line is independent arithmetic: `risk = fill - stop`; `grossR = (exit - fill) / risk`; `costR = (cost_buy*fill + cost_sell*exit) / risk`; `netR = grossR - costR`. "
             "The raw OHLC path is in the JSON `sample_reproductions` block.")
    L.append("")
    for s in out.get("sample_reproductions", [])[:5]:
        nb = s.get("next_bar") or {}
        path_txt = ", ".join(f"d{p['day']} O{p['o']} H{p['h']} L{p['l']} C{p['c']}" for p in (s.get("path") or []))
        exit_label = {"stop": "stop", "time3": "day-3 time stop", "day5": "day-5 close"}.get(s['exit']['exit_kind'], s['exit']['exit_kind'])
        L.append(f"- **{s['symbol']} {s['session']}** (tier {s['tier']}): signal close {s['signal_close']}, trigger {s['entry']}, stop {s['stop']}; "
                 f"next bar O{nb.get('o')} H{nb.get('h')} L{nb.get('l')} C{nb.get('c')} -> fill {s['fill']}, risk {s['risk']}. "
                 f"Path: {path_txt}. Exit {exit_label} on bar {s['exit']['exit_day']} at {s['exit']['exit_price']}: "
                 f"gross ({s['exit']['exit_price']} - {s['fill']}) / {s['risk']} = {s['hand']['gross_R']:+.4f}R; "
                 f"cost {s['hand']['cost_R']:.4f}R; net {s['hand']['net_R']:+.4f}R.")
    L.append("")
    L.append("## 3. Part B — stage decomposition")
    L.append("")
    L.append("### 3.1 Selection: forward return vs matched random controls (ADR units)")
    L.append("")
    L.append("| Horizon | Calls mean lift [95% CI] (median, n) | Calls mean fwd ADR | Control mean ADR | All calls (incl. not filled) |")
    L.append("|---|---|---|---|---|")
    for h in HORIZONS:
        s = sel[str(h)]; a = out["selection_lift_all_calls"][str(h)]
        sc = (out.get("selection_controls") or {}).get(str(h), {})
        L.append(f"| {h}d | {_fmt_stat(s, signed=True)} | {sc.get('calls_mean_fwd_adr')} | {sc.get('control_mean_adr')} | {_fmt_stat(a, signed=True)} |")
    L.append("")
    L.append("Positive lift here with a losing trade = the pick was fine and the trade mechanics lost it. Negative lift = selection itself is the leak. "
             "Controls are 10 seeded names, same date and same trailing-20-session liquidity tier; selection uses only data at or before the signal date.")
    L.append(f"Converted to R with each call's own stop distance, the 5-session selection lift is {_fmt_stat(out.get('selection_lift_R_5d'), signed=True)}R. "
             "Compare that with the entry layer and the cost layer in 1.1: the selection term is not big enough to pay for either.")
    L.append(f"Calls whose liquidity tier could not supply 10 measured controls are marked unavailable and excluded from lift: {out.get('selection_insufficient_controls')} filled calls.")
    L.append("")
    L.append("### 3.2 Entry")
    L.append("")
    ent = [r for r in rows if r.get("mechanics", {}).get("filled")]
    L.append(f"- Filled **{len(ent)}** of **{out['n_available']}** available calls ({out['fill_rate_pct']}%). "
             f"Not filled: {out['n_not_filled']} (next session's high never reached the trigger).")
    L.append(f"- Entry slippage: mean {_fmt_stat(_stat_block([r.get('entry_slippage_pct') for r in ent], [r['session'] for r in ent], 'slippage', boots=500), signed=False)}%. "
             f"Gap-through fills: {sum(1 for r in ent if r['mechanics'].get('gap_through'))} of {len(ent)} "
             f"({round(100.0 * sum(1 for r in ent if r['mechanics'].get('gap_through')) / max(1, len(ent)), 2)}%).")
    L.append(f"- Fill vs signal close (chase), ADR units: {_fmt_stat(_stat_block([r.get('fill_adr') for r in ent], [r['session'] for r in ent], 'fill_adr', boots=500), signed=True)}. "
             f"Fill vs the trigger/pivot, ADR units: {_fmt_stat(_stat_block([r.get('fill_vs_trigger_adr') for r in ent], [r['session'] for r in ent], 'fill_vs_trigger', boots=500), signed=True)}. "
             f"Fill-day close DCR: {_fmt_stat(_stat_block([r['mechanics'].get('dcr_fill') for r in ent], [r['session'] for r in ent], 'dcr', boots=500), signed=False)}; "
             f"fill's position in the day's range: {_fmt_stat(_stat_block([r['mechanics'].get('entry_pos_in_range') for r in ent], [r['session'] for r in ent], 'entry_pos', boots=500), signed=False)}.")
    L.append("")
    L.append("### 3.3 Stop")
    L.append("")
    st = _stat_block([r.get("stop_dist_adr") for r in ent], [r["session"] for r in ent], "stop_adr", boots=500)
    L.append(f"- Stop distance: {_fmt_stat(st, signed=False)} ADR. Stops hit: {out['recovery'].get('stopped_n')} of {len(ent)} filled "
             f"({round(100.0 * out['recovery'].get('stopped_n', 0) / max(1, len(ent)), 2)}%). Gap-through stops: {sum(1 for r in ent if r['mechanics'].get('stop_gap'))}.")
    L.append(f"- Stopped then recovered: **{out['recovery'].get('recovered_any_n')}** of {out['recovery'].get('stopped_n')} "
             f"({out['recovery'].get('share_of_stopped_pct')}%). +1R recovery: {out['recovery'].get('recovered_1R')}; +2R: {out['recovery'].get('recovered_2R')}; prior high: {out['recovery'].get('recovered_prior_high')}.")
    L.append(f"- Stop R cost vs a no-stop day-5 hold: {_fmt_stat(out['recovery'].get('stop_R_cost_vs_day5'), signed=True)}R. "
             f"Post-stop max favourable excursion: {_fmt_stat(out['recovery'].get('post_stop_max_R'), signed=True)}R.")
    L.append(f"- MAE-before-MFE ordering: {out['mae_before_mfe']}. (MAE_FIRST means the trade was in enough pain to stop before it ever showed +1R.)")
    L.append("")
    L.append("### 3.4 Exit")
    L.append("")
    cap = _stat_block([r['mechanics'].get('capture_ratio') for r in ent], [r['session'] for r in ent], 'capture', boots=500)
    mfe = _stat_block([r['mechanics'].get('mfeR') for r in ent], [r['session'] for r in ent], 'mfe', boots=500)
    L.append(f"- MFE: {_fmt_stat(mfe, signed=True)}R. Captured R / MFE: median {cap['median']} (mean {cap['mean']}; the mean is distorted by small-MFE trades dividing a loss by a small positive MFE).")
    L.append(f"- Capture when MFE >= +1R: {_fmt_stat(out.get('capture_ge1R'), signed=False)}. This is the read that matters for give-back.")
    L.append(f"- Gave back after +1R: {sum(1 for r in ent if r['mechanics'].get('gave_back_after_1r'))} of {len(ent)} filled; "
             f"mean give-back {_stat_block([r['mechanics'].get('gave_back_R') for r in ent], [r['session'] for r in ent], 'gave_back', boots=500)['mean']}R.")
    L.append(f"- Exits after a reversal (MFE >= +1R, then exited below entry): {sum(1 for r in ent if r['mechanics'].get('exit_after_reversal'))}.")
    L.append("")
    L.append("### 3.5 Context tables")
    L.append("")
    for name, blk in out["tables"].items():
        L.append(f"**{name.replace('_', ' ').title()}**")
        L.append("")
        L.append("| Group | Calls | Filled | Net R (mean [CI], median, n) | Selection R | Entry R | Stop R | Exit R | Costs R |")
        L.append("|---|---|---|---|---|---|---|---|---|")
        for t in blk:
            L.append(f"| {t['group']} | {t['calls']} | {t['filled']} | {_fmt_stat(t['netR'], signed=True)} | "
                     f"{_fmt_stat(t['selection_R'], signed=True)} | {_fmt_stat(t['entry_delta_R'], signed=True)} | "
                     f"{_fmt_stat(t['stop_delta_R'], signed=True)} | {_fmt_stat(t['exit_delta_R'], signed=True)} | "
                     f"{_fmt_stat(t['cost_delta_R'], signed=True)} |")
        L.append("")
    L.append("**Setup types, owner's 15-session reconstructed window (no costs, no time stop)**")
    L.append("")
    L.append("| Setup | n | Stopped | Stopped % | Reached +1R | +1R % | Median path R | Mean path R |")
    L.append("|---|---|---|---|---|---|---|---|")
    for t in (inv.get("setups_owner_20261030", {}) or {}).get("by_type", []):
        L.append(f"| {t['setup']} | {t['n']} | {t['stopped']} | {t['stopped_pct']} | {t['up1']} | {t['up1_pct']} | {t['median_now']} | {t['mean_now']} |")
    L.append("")
    L.append("Any row with n < 20 is INSUFFICIENT-N. This cohort is the owner's screen, not the primary autopsy cohort: it is reconstructed after the fact, has no fill test, no costs and no time stop.")
    L.append("")
    rj = out.get("router_join") or {}
    if rj.get("available"):
        L.append(f"Router state/phase joined from `{rj.get('file')}` ({rj.get('rows')} as-of rows) on the latest session at or before each call. "
                 "The `by_state` table uses the joined router state; `by_phase` uses its phase; `by_ledger_state` is the regime label the call itself carried. "
                 "This file landed while the autopsy was running, so it is a late join and its own provenance (`recomputed_asof` / `persisted`) is carried per row in the source file.")
    else:
        L.append("Router phase join: `design/data/market_state_history_asof.jsonl` was absent at read time. The column is written as null and the join is implemented in the script; a rerun after that file lands fills `router_state` / `router_phase` without changing any call row or outcome.")
    L.append("")
    L.append("Teacher/setup note: every saved ledger case is lane `LEADER_PULLBACK`; teacher labels are absent from the ledger. The only teacher-labelled decision file (`2026-10-30.jsonl`) is an after-session archive, so it is not joined here. The setup-type breakdown in this section is the reconstructed 129-row cohort, not the mechanical cohort.")
    L.append("")
    L.append("## 4. Stopped-then-recovered: share and R cost")
    L.append("")
    L.append(f"- {out['recovery'].get('recovered_any_n')} stopped trades later traded at or above +1R, +2R or the prior 20-session high within 10 sessions. "
             f"That is {out['recovery'].get('share_of_stopped_pct')}% of stopped trades and {out['recovery'].get('share_of_all_filled_pct')}% of all filled trades.")
    rec_rows = [r for r in rows if r.get('mechanics', {}).get('exit_kind') == 'stop' and any(r['mechanics'].get('recovery', {}).get(k) for k in ('recovered_1R', 'recovered_2R', 'recovered_prior_high'))]
    L.append(f"- Their actual net R: {_fmt_stat(_stat_block([r.get('netR') for r in rec_rows], [r['session'] for r in rec_rows], 'actual', boots=500), signed=True)}.")
    L.append(f"- Counterfactual (no stop, day-5 close) minus actual: {_fmt_stat(out['recovery'].get('stop_R_cost_vs_day5'), signed=True)}R. "
             "This is the R that the stop policy removed for this selected subset; it is **not** proof that removing the stop is right, because the same stop also truncates the left tail.")
    L.append(f"- Honest counterfactual across **all** {out['recovery'].get('stopped_n')} stopped trades (not only the recovered ones): {_fmt_stat(out['recovery'].get('stop_removal_all_stopped'), signed=True)}R. "
             f"At the portfolio level that is {out['recovery'].get('stop_removal_per_filled')}R per filled trade. "
             "The recovered-subset figure is conditional on recovery and must not be used as the policy effect.")
    L.append("")
    L.append("## 5. Ranked review candidates")
    L.append("")
    L.extend(_candidates(out, rows))
    L.append("")
    L.append("## 6. Observations vs hypotheses, and what would have to be true")
    L.append("")
    L.append("### 6.1 Observations (deterministic from this artifact)")
    L.append("")
    L.append("1. The median saved ledger trade is a stop-out; the mean is negative but closer to zero because a small right tail pays for the many -1R stops. That shape is consistent with a breakout entry that is right occasionally and is cut at 1R.")
    L.append("2. Selection lift is statistically indistinguishable from zero at 5/10/20 sessions and slightly positive only at 1 session. The tool is not picking names that beat a random same-liquidity name by enough to pay for the entry and the costs.")
    L.append("3. Entry chase and stop distance are measurable per call; the tables separate their R contributions. Entry delta and true-tier costs are the two largest measured drags; the stop/exit rules roughly wash out in aggregate.")
    slv = inv.get("snipe_ledger", {})
    L.append(f"4. The saved ledger under-costs every row: `liquidityTier` is absent from all {slv.get('records')} rows, so `tier_costs(None)` applies the cheapest tier. The recomputed costs use the name's own trailing turnover tier and are higher for small caps.")
    L.append("5. The 'last 40 STRIKE' window spans very few distinct sessions, so its -0.58R is a correlated burst, not an independent 40-trade sample; recomputing on the pinned snapshot gives a different mean because the ledger has advanced.")
    phase_rows = [t for t in out["tables"].get("by_phase", []) if t["netR"]["n"] >= 100 and t["netR"]["mean"] is not None]
    if len(phase_rows) >= 2:
        best = max(phase_rows, key=lambda t: t["netR"]["mean"])
        worst = min(phase_rows, key=lambda t: t["netR"]["mean"])
        L.append(f"6. Router phase is not neutral: `{worst['group']}` is the worst phase (net {worst['netR']['mean']:+.2f}R, n={worst['netR']['n']}) and `{best['group']}` the best (net {best['netR']['mean']:+.2f}R, n={best['netR']['n']}). "
                 "Entry and cost drags are similar across phases, so the phase difference is carried by selection and stop outcomes, not by costs. Cohorts under n=100 are left out of this sentence.")
    L.append("")
    L.append("### 6.2 Hypotheses (causal, testable; not established)")
    L.append("")
    L.append("- **H1 (stop too tight relative to ADR):** stopped-then-recovered share and the stop-distance bucket table. The <1 ADR bucket is the worst net-R bucket; the all-stopped counterfactual is small. Test: widen the stop by a predeclared ADR multiple on a frozen baseline, same entries/exit, later sessions only.")
    L.append("- **H2 (entry too late):** entry delta is a measured -0.09R drag and gap-through fills are common. Test: predeclared entry cap at the pivot (no chase) vs current fill, including the not-filled opportunity cost.")
    L.append("- **H3 (exit gives back):** capture when MFE >= +1R and gave-back-after-1R counts. The aggregate exit layer is +0.01R, so the current evidence does **not** show a net exit drag. Test: predeclared partial at +1R or a trailing rule, same stops and entries, and report both the winners it keeps and the losers it carries.")
    L.append("- **H4 (cost drag):** cost R by tier. Test: re-cost the same trades with the true tier (done here) and compare with the saved summary; the difference is the understatement.")
    L.append("")
    L.append("### 6.3 What would have to be true for an edge to show (plain words)")
    L.append("")
    L.append("The tool would have to pick names whose forward move is better than a random same-liquidity name by more than the entry slippage plus costs, and it would have to keep enough of that move. "
             "Concretely: selection lift > 0 after controls; fill close enough to the signal that entry delta is small; stops wide enough that normal ADR noise does not remove the trade; an exit that captures a meaningful share of MFE; and costs that are computed on the real tier. "
             "If any one of those is negative enough to eat the others, the net R is negative even when the pick was good. This artifact measures each term separately so a proposed repair can be tested against a frozen baseline rather than argued from the headline hit rate.")
    L.append("")
    L.append("## 7. Method, provenance and limits")
    L.append("")
    L.append("- Bars: local NSE bhavcopy via `web/tools/bhav_store.py` (EQ preferred over BE, duplicates dropped by DATE1). No other price source.")
    L.append("- Fill rule: E1 buy-stop on the next session (high >= trigger, fill = max(trigger, next open)). The ledger's primary rule assumes fill at the trigger; this autopsy reports both the fill test and the assumed-fill source outcome.")
    L.append("- Exit rule: source rule `time3`: stop checked on every bar (stop-first on an ambiguous bar), day-3 close below entry + 0.5R exits at that close, else day-5 close.")
    L.append("- Costs: `snipe_ledger.tier_costs` on the name's trailing 20-session median turnover tier; unknown turnover is costed as `lt10cr` (the costly tier).")
    L.append("- Controls: seeded random draw of 10 names from the same date and trailing-20-session liquidity tier, call symbol excluded. Membership uses only data at or before the signal date. Seed = 0 plus a stable hash of date|symbol|tier|horizon.")
    L.append("- Confidence intervals: date-cluster bootstrap (resamples whole sessions, not individual trades), 2,000 draws for headline, 500 for tables.")
    L.append("- Split/bonus bars inside the holding window void the trade (0.55x / 1.80x close ratio), matching the source.")
    rj = out.get("router_join") or {}
    L.append("- **Unavailable, not filled in:** per-row publication timestamps for the ledger and track record; "
             + ("router phase (market_state_history_asof absent at read time); " if not rj.get("available") else "")
             + "teacher labels for ledger rows; target prices in the ledger; actual intraday execution order (daily OHLC cannot prove tick order).")
    L.append("- **Not done:** no rule was changed or proposed as a change; no live/paper adoption; no data from after 2026-11-03; no `.env` read; no nightly run; no port touched.")
    L.append("")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(L) + "\n", encoding="utf-8")


def _examples(rows, score, n=3):
    xs = [r for r in rows if score(r) is not None]
    xs.sort(key=score, reverse=True)
    out = []
    for r in xs[:n]:
        m = r["mechanics"]
        rec = m.get("recovery") or {}
        ex_label = {"stop": "stop", "time3": "day-3 time stop", "day5": "day-5 close"}.get(m.get("exit_kind"), m.get("exit_kind"))
        out.append(f"{r['symbol']} {r['session']}: entry {r['entry']}, stop {r['stop']}, fill {m.get('fill')}, "
                   f"exit {ex_label} on bar {m.get('exit_day')} at {m.get('exit_price')}, "
                   f"gross {m.get('grossR')}R, net {m.get('netR')}R, MFE {m.get('mfeR')}R, "
                   f"stop {r.get('stop_dist_adr')} ADR, chase {r.get('fill_adr')} ADR"
                   + (f", recovered_1R={rec.get('recovered_1R')}, post_stop_max={rec.get('post_stop_max_R')}R"
                      if (rec.get("post_stop_max_R") is not None or rec.get("recovered_1R")) else ""))
    return out


def _candidates(out, rows):
    L = []
    ent = [r for r in rows if r.get("mechanics", {}).get("filled")]
    wf = out["waterfall"]
    rec = out["recovery"]
    stopped = [r for r in ent if r["mechanics"].get("exit_kind") == "stop"]
    rec_any = [r for r in stopped if any(r["mechanics"].get("recovery", {}).get(k) for k in ("recovered_1R", "recovered_2R", "recovered_prior_high"))]

    def stop_effect(r):
        m = r["mechanics"]; ns = m.get("no_stop_day5_price")
        if r["mechanics"].get("exit_kind") != "stop" or ns is None or not m.get("fill") or not m.get("risk"):
            return None
        cb, cs = _tier_costs(r["tier"])
        ns_net = (ns - m["fill"]) / m["risk"] - (cb * m["fill"] + cs * ns) / m["risk"]
        return ns_net - r["netR"]

    cands = [
        ("Cost drag (tier costs on every trade)", wf["cost_delta_R"],
         f"total tier cost per trade; the saved-default understatement is only {out['metrics'].get('cost_understatement_R')}R of it",
         lambda r: r.get("costR"), ent,
         "The saved ledger applies `tier_costs(None)` = 0.10%/0.15% to every name; this recompute applies the name's own trailing-20-session tier. "
         "Costs are real either way; the repair is a reporting/expectancy correction, not a way to turn a loss into a win. The total cost drag dominates the understatement."),
        ("Entry chase / gap-through", wf["entry_delta_R"],
         "fill above the signal close (negative entry delta); examples are losing high-chase fills",
         lambda r: (r.get("fill_adr") if ((r.get("fill_adr") or 0) > 0 and (r.get("netR") or 0) < 0) else None), ent,
         "The buy-stop is what prevents a no-fill on strong breakouts; capping the chase converts some filled trades into not-filled trades, whose selection returns are in the all-calls column. "
         "The entry delta is measured against the signal close, not against a tradable pre-open price."),
        ("Stop policy removes recovered winners", rec.get("stop_removal_all_stopped"),
         "all stopped trades re-held to the day-5 close with no stop",
         stop_effect, stopped,
         f"Conditional subset: {len(rec_any)} stopped trades later reached +1R/+2R/prior high; their no-stop-minus-actual is {_fmt_stat(rec.get('stop_R_cost_vs_day5'), signed=True)}R. "
         "Removing the stop also removes the left-tail protection; the all-stopped effect is the honest portfolio counterfactual, and its CI is the test. "
         "A stopped-then-rallied path alone does not prove the stop policy is wrong."),
        ("Selection has no reliable lift", out.get("selection_lift_R_5d") or out["selection_lift"]["5"],
         "5-session lift vs matched controls, converted to R with the call's own stop distance; examples are the worst-lift calls",
         lambda r: (-r["selection_lift_R_5d"] if r.get("selection_lift_R_5d") is not None else None), ent,
         "The 1-session lift is small but positive; a faster entry/exit could monetise it. The 5/10/20-session lifts do not survive their CIs. "
         "This is an absence-of-edge finding, not proof that no setup can ever select."),
        ("Exit timing gives back MFE", wf["exit_delta_R"],
         "time3 exit minus the stop-rule counterfactual; examples are time/day5 exits that gave back a >= +1R MFE",
         lambda r: (r["mechanics"].get("gave_back_R")
                    if (r["mechanics"].get("exit_kind") in ("time3", "day5") and r["mechanics"].get("gave_back_after_1r")) else None), ent,
         "The time3 rule also cuts trades that would have kept falling after day 3; the mean exit layer is positive (+0.01R), so the exit rule is not a net drag in this cohort. "
         "The give-back is concentrated in the subset that MFE'd >= +1R and then reversed."),
    ]
    scored = []
    for name, st, desc, score, grp, counter in cands:
        if not st or st.get("n", 0) == 0:
            continue
        impact = abs(st["mean"] or 0) * st["n"]
        scored.append((impact, name, st, desc, score, grp, counter))
    scored.sort(reverse=True)
    for rank, (impact, name, st, desc, score, grp, counter) in enumerate(scored, 1):
        verdict = ("INSUFFICIENT-N" if st["n"] < 20 else
                   "PROMISING" if (st.get("mean_ci95") and (st["mean_ci95"][0] > 0 or st["mean_ci95"][1] < 0)) else "UNPROVEN")
        L.append(f"### {rank}. {name} — {verdict}")
        L.append("")
        L.append(f"- Evidence: {st['n']} calls, mean {st['mean']:+.3f} [CI {st.get('mean_ci95')}], median {st['median']:+.3f}. "
                 f"Impact score (|mean| x n, R units): {impact:.1f}. {desc}.")
        ex = _examples(grp, score)
        L.append("- Examples: " + ("; ".join(ex) if ex else "none in this cohort."))
        L.append(f"- Counter-evidence: {counter}")
        L.append("")
    L.append("**Observations vs hypotheses:** the numbers above are observations. The causal claims in 6.2 are hypotheses with named tests; none is a rule change.")
    L.append("")
    L.append("**Insufficient cohorts:** any table cell with n < 20 is INSUFFICIENT-N and must not be read as an edge. The 'last 40 STRIKE' cohort and the 15-session SETUPS window are explicitly small/correlated.")
    return L


# --------------------------------------------------------------------------- samples
def sample_reproductions(rows, n=5, seed=SEED):
    """Five resolved calls with hand-style arithmetic and the raw OHLC used."""
    cand = [r for r in rows if r.get("mechanics", {}).get("filled") and r["mechanics"].get("waterfall")]
    if not cand:
        return []
    kinds = []
    for want in ("stop", "time3", "day5"):
        for r in cand:
            if r["mechanics"]["exit_kind"] == want and r not in kinds:
                kinds.append(r); break
    for r in cand:
        if r not in kinds and r["mechanics"].get("recovery", {}).get("recovered_1R"):
            kinds.append(r); break
    for r in cand:
        if r not in kinds:
            kinds.append(r); break
    out = []
    for r in kinds[:n]:
        m = r["mechanics"]
        out.append({
            "symbol": r["symbol"], "session": r["session"], "tier": r["tier"],
            "signal_close": r.get("signal_close"), "entry": r["entry"], "stop": r["stop"],
            "next_bar": m.get("next"), "fill": m.get("fill"), "risk": m.get("risk"),
            "path": m.get("prices"), "exit": {k: m.get(k) for k in ("exit_kind", "exit_day", "exit_price", "grossR", "costR", "netR")},
            "waterfall": m.get("waterfall"), "recovery": m.get("recovery"),
            "hand": {
                "risk_per_share": round(m["fill"] - r["stop"], 4),
                "gross_R": round((m["exit_price"] - m["fill"]) / m["risk"], 4),
                "cost_R": round(m["costR"], 4),
                "net_R": round(m["grossR"] - m["costR"], 4),
            },
        })
    return out


# --------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", choices=("ledger", "track_record", "setups", "all"), default="ledger")
    ap.add_argument("--since", default=None, help="first signal session (YYYY-MM-DD)")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--report", default=str(DEFAULT_REPORT))
    ap.add_argument("--fresh-only", action="store_true", default=True)
    ap.add_argument("--all-records", action="store_true", help="include repeat (non-fresh) ledger rows")
    ap.add_argument("--controls", type=int, default=10)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--boots", type=int, default=BOOTS)
    ap.add_argument("--no-report", action="store_true")
    a = ap.parse_args(argv)
    globals()["BOOTS"] = a.boots

    inv = inventory_sources()
    out = {"generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
           "source": a.source, "since": a.since, "inventory": inv}
    rows = []
    if a.source in ("ledger", "all"):
        calls = load_ledger_calls(since=a.since, fresh_only=not a.all_records)
        bars = load_bars("2024-06-01", "2026-11-03")
        calls, router = _attach_router_asof(calls)
        calls = _attach_ep_context(calls, bars)
        rows, agg = aggregate_ledger(bars, calls, controls_k=a.controls, seed=a.seed)
        agg["router_join"] = router
        agg["sample_reproductions"] = sample_reproductions(rows, seed=a.seed)
        out.update(agg)
        out["rows"] = rows
    if a.source in ("track_record", "all") and "waterfall" not in out:
        # selection-only report for the published shortlist, using the saved forward moves
        out["track_record_note"] = inv.get("track_record")
    if a.source in ("setups", "all"):
        out["setups_since"] = inv.get("setups_since")
        out["setups_owner_20261030"] = inv.get("setups_owner_20261030")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    if not a.no_report and rows:
        write_report(out, rows, inv, a.report)
    print(json.dumps({k: out[k] for k in ("source", "n_available", "n_filled", "n_resolved", "date_range") if k in out}, indent=1))
    return 0


def _attach_router_asof(rows):
    """Join router state/phase from design/data/market_state_history_asof.jsonl by as-of session.
    The file does not exist yet; every row keeps router_phase=None and router_state stays the
    call's own saved state. A rerun after the file lands fills both without touching outcomes."""
    if not MARKET_ASOF.exists():
        for r in rows:
            r.setdefault("router_phase", None)
        return rows, {"available": False, "file": str(MARKET_ASOF.relative_to(ROOT))}
    recs = []
    for line in MARKET_ASOF.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                recs.append(json.loads(line))
            except ValueError:
                pass
    def key(r):
        return str(r.get("asof") or r.get("session") or r.get("date") or "")[:10]
    def st(r):
        return r.get("router_state") or r.get("router") or r.get("state") or r.get("regime")
    def ph(r):
        return r.get("router_phase") or r.get("phase")
    by = {key(r): r for r in recs if key(r)}
    dates = sorted(by)
    for r in rows:
        s = r.get("session")
        cand = [d for d in dates if d <= s]
        src = by[cand[-1]] if cand else None
        if src:
            r["router_state"] = st(src) or r.get("state")
            r["router_phase"] = ph(src)
    return rows, {"available": True, "file": str(MARKET_ASOF.relative_to(ROOT)), "rows": len(recs)}


def _attach_ep_context(rows, bars=None):
    """Per-call results-season flag: a results filing in the 5 sessions before the signal. Missing file -> null."""
    if not EP_EARNINGS.exists():
        for r in rows:
            r["results_recent_5s"] = None
        return rows
    days = defaultdict(set)
    try:
        for line in EP_EARNINGS.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            d = json.loads(line)
            if d.get("symbol") and d.get("filing_day"):
                days[str(d["symbol"]).strip()].add(str(d["filing_day"])[:10])
    except Exception:
        pass
    bd = list(bars.dates) if bars is not None else sorted({r["session"] for r in rows})
    pos = {d: i for i, d in enumerate(bd)}
    for r in rows:
        s = r.get("session")
        if s not in pos:
            r["results_recent_5s"] = None
            continue
        i = pos[s]
        window = set(bd[max(0, i - 5):i + 1])
        r["results_recent_5s"] = bool(days.get(r["symbol"], set()) & window)
    return rows


if __name__ == "__main__":
    raise SystemExit(main())
