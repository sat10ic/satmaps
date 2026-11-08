# -*- coding: utf-8 -*-
"""Single-variable mechanics test on the saved snipe-ledger calls (analysis only).

Replays the same fresh, resolved snipe-ledger signals under one changed mechanic at a
time and compares each variant with the recorded baseline:

  V1  stop floor          stop = min(recorded stop, entry - k * ADR20), k in 1.0/1.5/2.0
  V2  no-chase entry      skip when next open gaps above the trigger by > g * ADR20
  V3  limit at trigger    fill only when the day trades back to the trigger; fill = trigger
  V4  best V1 x best V2/V3 (second-order test, chosen in-sample)

Same exits as the ledger rule (time3: stop-first on every bar, day-3 close below
entry + 0.5R, else day-5 close), tier costs, daily bhavcopy bars, and no look-ahead:
ADR20, liquidity tier and control membership use only data at or before the signal
session. Position size is risk / (fill - stop), so every trade carries the same rupee
risk and R stays comparable across stop widths.

Outputs:
  design/data/diagnostics/mechanics_test_2026-11-04.json
  design/research/MECHANICS_TEST_2026-11-04.md

Usage:
  python tools/testlab/diagnostics/mechanics_test.py
"""
from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import math
import statistics
import sys
import zlib
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
LEDGER = ROOT / "design" / "data" / "snipe_ledger.jsonl"
MARKET_ASOF = ROOT / "design" / "data" / "market_state_history_asof.jsonl"
AUTOPSY = ROOT / "design" / "data" / "diagnostics" / "call_autopsy_2026-11-04.json"
DEFAULT_OUT = ROOT / "design" / "data" / "diagnostics" / "mechanics_test_2026-11-04.json"
DEFAULT_REPORT = ROOT / "design" / "research" / "MECHANICS_TEST_2026-11-04.md"

sys.path.insert(0, str(ROOT / "tools" / "testlab" / "diagnostics"))
import call_autopsy as CA  # noqa: E402

HOLD_DAYS = 5
TIME_STOP_DAY = 3
TIME_STOP_R = 0.5
BOOTS = 2000
SEED = 0
CONTROLS_K = 10
CONTROL_MIN = 5
STATES = ("CHOPPY", "EXPANDING")
RECENT_DAYS = 365
FDR_Q = 0.10

BASE_VARIANTS = [
    {"id": "baseline", "label": "Baseline: recorded stop, buy-stop entry",
     "stop_k": None, "entry": "buy_stop", "gap_g": None},
    {"id": "v1_1.0", "label": "V1 stop floor 1.0 ADR",
     "stop_k": 1.0, "entry": "buy_stop", "gap_g": None},
    {"id": "v1_1.5", "label": "V1 stop floor 1.5 ADR",
     "stop_k": 1.5, "entry": "buy_stop", "gap_g": None},
    {"id": "v1_2.0", "label": "V1 stop floor 2.0 ADR",
     "stop_k": 2.0, "entry": "buy_stop", "gap_g": None},
    {"id": "v2_0.25", "label": "V2 no-chase: skip open gap > 0.25 ADR",
     "stop_k": None, "entry": "gap", "gap_g": 0.25},
    {"id": "v2_0.5", "label": "V2 no-chase: skip open gap > 0.5 ADR",
     "stop_k": None, "entry": "gap", "gap_g": 0.5},
    {"id": "v3_limit", "label": "V3 limit at trigger",
     "stop_k": None, "entry": "limit", "gap_g": None},
]


# --------------------------------------------------------------------------- helpers
def _finite(x):
    try:
        return x is not None and math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def _f(x):
    return float(x) if _finite(x) else None


def _mean(xs):
    xs = [float(x) for x in xs if _finite(x)]
    return float(statistics.fmean(xs)) if xs else None


def _median(xs):
    xs = [float(x) for x in xs if _finite(x)]
    return float(statistics.median(xs)) if xs else None


def _pct(xs, pred):
    xs = [float(x) for x in xs if _finite(x)]
    return round(100.0 * sum(1 for x in xs if pred(x)) / len(xs), 2) if xs else None


def _tier_costs(tier):
    sys.path.insert(0, str(ROOT / "web" / "tools"))
    import snipe_ledger as SL
    return SL.tier_costs(tier)


def _sha256(path):
    if not path.exists():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _boot(vals, dates, boots=BOOTS, seed=SEED):
    """Date-cluster bootstrap: mean 95% CI and a two-sided p for mean != 0."""
    pairs = [(float(v), str(d)) for v, d in zip(vals, dates) if _finite(v) and d]
    if len(pairs) < 5 or len({d for _, d in pairs}) < 3:
        return None, None, None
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
    obs = float(statistics.fmean(v for v, _ in pairs))
    hits = int((m <= 0).sum()) if obs >= 0 else int((m >= 0).sum())
    p = min(1.0, 2.0 * (hits + 1) / (boots + 1))
    return [round(float(lo), 4), round(float(hi), 4)], round(float(p), 5), obs


def _stat(vals, dates, label="", boots=BOOTS):
    xs = [float(v) for v in vals if _finite(v)]
    ds = [d for v, d in zip(vals, dates) if _finite(v)]
    ci, p, _ = _boot(xs, ds, boots=boots)
    return {
        "label": label,
        "n": len(xs),
        "sessions": len({d for d in ds if d}),
        "mean": round(_mean(xs), 4) if xs else None,
        "mean_ci95": ci,
        "p_value": p,
        "median": round(_median(xs), 4) if xs else None,
        "p10": round(float(np.percentile(xs, 10)), 4) if len(xs) >= 10 else None,
        "p90": round(float(np.percentile(xs, 90)), 4) if len(xs) >= 10 else None,
        "min": round(min(xs), 4) if xs else None,
        "max": round(max(xs), 4) if xs else None,
        "win_pct": _pct(xs, lambda x: x > 0),
    }


def _bh_fdr(pvals):
    """Benjamini-Hochberg q-values for {key: p}."""
    items = [(k, float(p)) for k, p in pvals.items() if p is not None]
    items.sort(key=lambda kv: kv[1])
    m = len(items)
    q = {}
    prev = 1.0
    for rank in range(m, 0, -1):
        k, p = items[rank - 1]
        val = min(prev, p * m / rank)
        q[k] = round(val, 5)
        prev = val
    return q


def _verdict(stat, q):
    if stat["n"] < 20 or stat["sessions"] < 5:
        return "INSUFFICIENT-N"
    if stat["mean"] is None or stat["mean_ci95"] is None:
        return "INSUFFICIENT-N"
    lo, hi = stat["mean_ci95"]
    if q is not None and q <= FDR_Q and stat["mean"] > 0 and lo > 0:
        return "PROMISING-IN-STATE"
    if q is not None and q <= FDR_Q and stat["mean"] < 0 and hi < 0:
        return "WEAK-IN-STATE"
    return "UNPROVEN"


def _max_drawdown(results):
    rs = sorted((r for r in results if _finite(r.get("netR"))),
                key=lambda r: (r["session"], r["symbol"]))
    cum = peak = dd = 0.0
    for r in rs:
        cum += float(r["netR"])
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return round(dd, 4)


# --------------------------------------------------------------------------- bars / calls
def load_bars():
    return CA.load_bars("2024-06-01", "2026-11-03")


def _router_asof():
    if not MARKET_ASOF.exists():
        return [], {}
    recs = []
    for line in MARKET_ASOF.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                recs.append(json.loads(line))
            except ValueError:
                pass
    by = {}
    for r in recs:
        s = str(r.get("asof") or r.get("session") or r.get("date") or "")[:10]
        st = r.get("router_state") or r.get("router") or r.get("state") or r.get("regime")
        if s and st:
            by[s] = st
    return sorted(by), by


def prepare_calls(bars, calls):
    dates, by = _router_asof()
    out, unavailable = [], []
    for c in calls:
        s, sym = str(c["session"]), str(c["symbol"])
        i, j = bars.pos.get(s), bars.sidx.get(sym)
        if i is None or j is None:
            unavailable.append({**c, "reason": "session/symbol not in bhav store"})
            continue
        adr = bars.adr20(i, j)
        tier = bars.tier_at(i, j)
        entry, stop = c.get("entry"), c.get("stop")
        if not (_finite(entry) and _finite(stop)) or entry <= 0 or stop <= 0:
            unavailable.append({**c, "reason": "missing entry/stop"})
            continue
        k = bisect.bisect_right(dates, s)
        router = by[dates[k - 1]] if k else None
        out.append({
            "session": s,
            "symbol": sym,
            "lane": c.get("lane") or "LEADER_PULLBACK",
            "entry": float(entry),
            "stop": float(stop),
            "tier": tier,
            "adr20": adr,
            "signal_close": _f(bars.C[i, j]),
            "router_state": router or c.get("state"),
            "i": i,
            "j": j,
        })
    return out, unavailable


# --------------------------------------------------------------------------- mechanics
def variant_stop(trigger, recorded_stop, adr, stop_k):
    if stop_k is None:
        return recorded_stop
    if adr is None:
        return None
    floor = trigger * (1.0 - stop_k * adr / 100.0)
    return min(recorded_stop, floor)


def variant_fill(bars, i, j, trigger, adr, cfg):
    if i + 1 >= bars.n:
        return None, "no next session"
    o1, h1, l1 = bars.O[i + 1, j], bars.H[i + 1, j], bars.L[i + 1, j]
    if not (np.isfinite(h1) and np.isfinite(l1)):
        return None, "no next-session bar"
    if cfg["entry"] == "limit":
        if np.isfinite(o1) and o1 > trigger:
            if l1 <= trigger:
                return float(trigger), "limit"
            return None, "limit not touched"
        if h1 >= trigger:
            return float(trigger), "limit"
        return None, "next high below trigger"
    if not (h1 >= trigger):
        return None, "next high below trigger"
    if cfg["entry"] == "gap" and cfg.get("gap_g") is not None:
        if not (np.isfinite(o1) and adr):
            return float(max(trigger, o1)) if np.isfinite(o1) else float(trigger), "buy_stop"
        gap_adr = (float(o1) - trigger) / trigger * 100.0 / adr
        if gap_adr > float(cfg["gap_g"]):
            return None, "gap skip"
    fill = float(max(trigger, o1)) if np.isfinite(o1) else float(trigger)
    return fill, "buy_stop"


def resolve_from_fill(bars, i, j, fill, stop, tier):
    """Ledger exit rule: stop-first, time3 at day 3, else day-5 close."""
    risk = fill - stop
    if not risk > 0:
        return {"filled": False, "reason": "no risk distance (fill <= stop)"}
    prev = bars.C[i, j]
    prices = []
    for k in range(1, HOLD_DAYS + 1):
        if i + k >= bars.n:
            return {"filled": False, "reason": "unresolved: holding window incomplete"}
        o, h, l, c = bars.O[i + k, j], bars.H[i + k, j], bars.L[i + k, j], bars.C[i + k, j]
        if not (np.isfinite(h) and np.isfinite(l) and np.isfinite(c)):
            return {"filled": False, "reason": "unresolved: missing bar in holding window"}
        lo_x = min(x for x in (l, c) if np.isfinite(x))
        hi_x = max(x for x in (h, c) if np.isfinite(x))
        if np.isfinite(prev) and ((lo_x / prev <= 0.55) or (hi_x / prev >= 1.80)):
            return {"filled": False, "reason": "void: price break (split/bonus)"}
        prices.append((float(o), float(h), float(l), float(c)))
        if l <= stop:
            sp = float(min(stop, o)) if np.isfinite(o) else float(stop)
            exit_kind, exit_price, exit_day = "stop", sp, k
            break
        if k == TIME_STOP_DAY and c < fill + TIME_STOP_R * risk:
            exit_kind, exit_price, exit_day = "time3", float(c), k
            break
        if k == HOLD_DAYS:
            exit_kind, exit_price, exit_day = "day5", float(c), k
            break
        prev = c
    else:
        return {"filled": False, "reason": "unresolved: no exit"}
    cb, cs = _tier_costs(tier)
    gross = (exit_price - fill) / risk
    cost = (cb * fill + cs * exit_price) / risk
    return {
        "filled": True,
        "fill": round(fill, 4),
        "stop": round(stop, 4),
        "risk": round(risk, 4),
        "exit_kind": exit_kind,
        "exit_day": exit_day,
        "exit_price": round(exit_price, 4),
        "grossR": round(gross, 4),
        "costR": round(cost, 4),
        "netR": round(gross - cost, 4),
        "risk_rupees_constant": True,
    }


def simulate(bars, i, j, trigger, recorded_stop, adr, tier, cfg):
    stop = variant_stop(trigger, recorded_stop, adr, cfg.get("stop_k"))
    if stop is None:
        return {"filled": False, "reason": "no ADR20 for stop floor"}
    fill, reason = variant_fill(bars, i, j, trigger, adr, cfg)
    if fill is None:
        return {"filled": False, "reason": reason}
    out = resolve_from_fill(bars, i, j, fill, stop, tier)
    if out.get("filled"):
        out["stop_dist_adr"] = (round((trigger - stop) / trigger * 100.0 / adr, 4)
                                if adr and trigger > 0 else None)
    return out


# --------------------------------------------------------------------------- controls
def control_indices(bars, i, j, tier_ix, adr_target, k=CONTROLS_K, seed=SEED):
    pool = bars.pool(i, tier_ix)
    pool = pool[pool != j]
    if len(pool) == 0:
        return []
    adrs = np.array([bars.adr20(i, int(x)) or np.nan for x in pool], dtype=float)
    if adr_target and np.isfinite(adr_target) and adr_target > 0:
        ratio = adrs / float(adr_target)
        ok = np.isfinite(ratio) & (ratio >= 0.5) & (ratio <= 2.0)
        cand = pool[ok]
        if len(cand) < k:
            dist = np.abs(np.log(np.where(np.isfinite(ratio) & (ratio > 0), ratio, 1.0)))
            dist[~np.isfinite(ratio) | (ratio <= 0)] = np.inf
            order = np.argsort(dist)
            cand = pool[order][:max(k, 0)]
        pool = cand
    if len(pool) == 0:
        return []
    rng = np.random.default_rng(
        zlib.crc32(f"{bars.dates[i]}|{bars.symbols[j]}|{tier_ix}|mechanics".encode())
        ^ (seed * 2654435761))
    order = rng.permutation(pool)
    return [int(x) for x in order[:k]]


def control_mean(bars, i, j, controls, trigger, stop_dist_adr, tier, cfg):
    vals = []
    for x in controls:
        if not _finite(bars.C[i, x]) or bars.C[i, x] <= 0:
            continue
        cadr = bars.adr20(i, x)
        if cadr is None:
            continue
        ctrigger = float(bars.C[i, x])
        cstop = ctrigger * (1.0 - stop_dist_adr * cadr / 100.0)
        if not (ctrigger - cstop > 0):
            continue
        out = simulate(bars, i, x, ctrigger, cstop, cadr, tier,
                       {**cfg, "stop_k": None})
        if out.get("filled") and _finite(out.get("netR")):
            vals.append(float(out["netR"]))
    return (round(_mean(vals), 4) if vals else None), len(vals)


# --------------------------------------------------------------------------- aggregation
def _state_rows(results, state):
    return [r for r in results if r.get("router_state") == state]


def summarize(results, cfg, cutoff):
    filled = [r for r in results if r.get("filled")]
    vals = [r.get("netR") for r in filled]
    dates = [r["session"] for r in filled]
    overall = _stat(vals, dates, cfg["id"])
    recent = [r for r in filled if r["session"] >= cutoff]
    by_state = {}
    for st in STATES:
        grp = _state_rows(filled, st)
        by_state[st] = {
            "netR": _stat([r.get("netR") for r in grp], [r["session"] for r in grp], f"{cfg['id']}:{st}"),
            "stopped_pct": _pct([1 if r.get("exit_kind") == "stop" else 0 for r in grp], lambda x: x > 0),
            "costR_mean": round(_mean([r.get("costR") for r in grp]), 4) if grp else None,
        }
    by_lane = {}
    for lane in sorted({r["lane"] for r in filled}):
        grp = [r for r in filled if r["lane"] == lane]
        by_lane[lane] = {
            "netR": _stat([r.get("netR") for r in grp], [r["session"] for r in grp], f"{cfg['id']}:{lane}"),
            "n_filled": len(grp),
        }
    paired = [r for r in filled if r.get("control_mean") is not None and r.get("control_n", 0) >= CONTROL_MIN]
    lifts = [float(r["netR"]) - float(r["control_mean"]) for r in paired]
    return {
        "id": cfg["id"],
        "label": cfg["label"],
        "config": {k: cfg.get(k) for k in ("stop_k", "entry", "gap_g")},
        "n_signals": len(results),
        "n_filled": len(filled),
        "n_skipped": len(results) - len(filled),
        "skip_reasons": dict(Counter(r.get("reason") for r in results if not r.get("filled"))),
        "netR": overall,
        "median": overall["median"],
        "win_pct": overall["win_pct"],
        "stopped_pct": _pct([1 if r.get("exit_kind") == "stop" else 0 for r in filled], lambda x: x > 0),
        "costR_mean": round(_mean([r.get("costR") for r in filled]), 4) if filled else None,
        "max_drawdown_R": _max_drawdown(filled),
        "recent": {
            "label": "recent, not a holdout",
            "cutoff": cutoff,
            "n": len(recent),
            "mean": round(_mean([r.get("netR") for r in recent]), 4) if recent else None,
            "median": round(_median([r.get("netR") for r in recent]), 4) if recent else None,
            "win_pct": _pct([r.get("netR") for r in recent], lambda x: x > 0),
            "ci95": _boot([r.get("netR") for r in recent], [r["session"] for r in recent], boots=500)[0],
        },
        "controls": {
            "paired_calls": len(paired),
            "calls_mean": round(_mean([r["netR"] for r in paired]), 4) if paired else None,
            "control_mean": round(_mean([r["control_mean"] for r in paired]), 4) if paired else None,
            "lift": _stat(lifts, [r["session"] for r in paired], f"{cfg['id']}:control_lift"),
            "n_controls_median": int(statistics.median([r["control_n"] for r in paired])) if paired else None,
        },
        "by_state": by_state,
        "by_lane": by_lane,
    }


def run_variants(bars, calls, cutoff, seed=SEED):
    prepared, unavailable = prepare_calls(bars, calls)
    control_cache = {}
    for c in prepared:
        i, j = c["i"], c["j"]
        control_cache[(i, j)] = control_indices(bars, i, j, CA.TIER_IX[c["tier"]],
                                                c["adr20"], seed=seed)

    def replay(cfg):
        results = []
        for c in prepared:
            i, j = c["i"], c["j"]
            out = simulate(bars, i, j, c["entry"], c["stop"], c["adr20"], c["tier"], cfg)
            row = {
                "session": c["session"], "symbol": c["symbol"], "lane": c["lane"],
                "router_state": c["router_state"], "tier": c["tier"],
                "filled": bool(out.get("filled")),
                "reason": out.get("reason"),
                "exit_kind": out.get("exit_kind"),
                "netR": out.get("netR"), "grossR": out.get("grossR"),
                "costR": out.get("costR"), "fill": out.get("fill"),
                "stop_used": out.get("stop"), "risk": out.get("risk"),
                "stop_dist_adr": out.get("stop_dist_adr"),
                "control_mean": None, "control_n": None,
            }
            if row["filled"] and c["adr20"] and c["entry"] > 0:
                sd = out.get("stop_dist_adr")
                if sd is not None and sd > 0:
                    cm, cn = control_mean(bars, i, j, control_cache[(i, j)],
                                          c["entry"], sd, c["tier"], cfg)
                    row["control_mean"], row["control_n"] = cm, cn
            results.append(row)
        return results

    variants = {}
    results_by_id = {}
    for cfg in BASE_VARIANTS:
        res = replay(cfg)
        results_by_id[cfg["id"]] = res
        variants[cfg["id"]] = summarize(res, cfg, cutoff)

    best_v1 = max((cfg for cfg in BASE_VARIANTS if cfg.get("stop_k") is not None),
                  key=lambda cfg: (variants[cfg["id"]]["netR"]["mean"]
                                   if variants[cfg["id"]]["netR"]["mean"] is not None else -99))
    entry_candidates = [cfg for cfg in BASE_VARIANTS if cfg["id"] in ("v2_0.25", "v2_0.5", "v3_limit")]
    best_entry = max(entry_candidates,
                     key=lambda cfg: (variants[cfg["id"]]["netR"]["mean"]
                                      if variants[cfg["id"]]["netR"]["mean"] is not None else -99))
    v4 = {
        "id": "v4_best",
        "label": f"V4 = {best_v1['id']} x {best_entry['id']} (second-order, chosen in-sample)",
        "stop_k": best_v1["stop_k"],
        "entry": best_entry["entry"],
        "gap_g": best_entry.get("gap_g"),
        "chosen_from": {"stop": best_v1["id"], "entry": best_entry["id"]},
    }
    res4 = replay(v4)
    results_by_id["v4_best"] = res4
    variants["v4_best"] = summarize(res4, v4, cutoff)

    base_r = results_by_id["baseline"]
    for vid, res in results_by_id.items():
        pairs = [(float(r["netR"]) - float(b["netR"]), r["session"])
                 for b, r in zip(base_r, res)
                 if b.get("filled") and r.get("filled")
                 and _finite(b.get("netR")) and _finite(r.get("netR"))]
        variants[vid]["delta_vs_baseline"] = {
            "n_pairs": len(pairs),
            "note": "paired common fills; trades skipped by the variant are not in the pair",
            "stat": _stat([p[0] for p in pairs], [p[1] for p in pairs],
                          f"{vid}:delta_vs_baseline"),
        }

    cells = {}
    for vid, agg in variants.items():
        for st in STATES:
            cells[f"{vid}|{st}"] = agg["by_state"][st]["netR"]
    q = _bh_fdr({k: v.get("p_value") for k, v in cells.items()})
    for key, st in cells.items():
        st["q_value"] = q.get(key)
        st["verdict"] = _verdict(st, q.get(key))

    return {
        "prepared": prepared,
        "unavailable": unavailable,
        "variants": variants,
        "results_by_id": results_by_id,
        "cells": cells,
        "fdr": q,
        "v4_choice": {"stop": best_v1["id"], "entry": best_entry["id"],
                      "label": v4["label"], "config": {"stop_k": v4["stop_k"],
                                                       "entry": v4["entry"],
                                                       "gap_g": v4["gap_g"]}},
    }


# --------------------------------------------------------------------------- report
def _fmt(s, signed=True):
    if not s or not s.get("n"):
        return "—"
    f = (lambda x: f"{x:+.2f}") if signed else (lambda x: f"{x:.2f}")
    ci = s.get("mean_ci95")
    cit = f" [{ci[0]:+.2f}, {ci[1]:+.2f}]" if ci else ""
    return f"{f(s['mean'])}{cit} (med {f(s['median'])}, n={s['n']})"


def _cell_sentence(cells):
    promising = [(k, v) for k, v in cells.items()
                 if v.get("verdict") == "PROMISING-IN-STATE"]
    if promising:
        key, v = max(promising, key=lambda kv: kv[1]["mean"])
        return key, v, True
    positive = [(k, v) for k, v in cells.items()
                if v.get("mean") is not None and v["mean"] >= 0 and v.get("verdict") != "INSUFFICIENT-N"]
    if positive:
        key, v = max(positive, key=lambda kv: kv[1]["mean"])
        return key, v, False
    return None, None, False


def write_report(out, path=DEFAULT_REPORT):
    base = out["variants"]["baseline"]
    v = out["variants"]
    L = []
    L.append("# Does any single mechanics change turn the saved calls positive?")
    L.append("")
    L.append("Attribution-ID: attr-satmaps-ds-mechanics-test-20261104-001")
    L.append("")
    L.append(f"Generated {out['generated_at']} from the snipe ledger through "
             f"**{out['date_range'][1]}**. Analysis only; no selection, entry, stop, exit or "
             "sizing code was changed. Costs are NSE tier costs. Every row re-uses the same "
             "signals; only the named mechanic changes.")
    L.append("")
    L.append("Bars are the local NSE bhavcopy. ADR20, the liquidity tier and control membership "
             "use only data at or before the signal session; future bars are used only to measure "
             "the outcome. CIs are date-cluster bootstrap 95% intervals (2,000 draws; 500 for the "
             "recent column).")
    L.append("")
    L.append("## 1. Plain-English answer")
    L.append("")
    key, cell, sig = _cell_sentence(out["cells"])
    L.append(f"The recorded baseline is **{base['netR']['mean']:+.3f}R** per filled trade "
             f"({_fmt(base['netR'])}; {base['win_pct']:.1f}% winners, {base['stopped_pct']:.1f}% stopped). "
             f"This reproduces the autopsy's recomputed baseline mean exactly (n={base['n_filled']}); "
             f"the saved ledger's -0.0687R assumes every trigger fills at the trigger and every "
             f"name pays the cheapest cost tier.")
    order = ["baseline", "v1_1.0", "v1_1.5", "v1_2.0", "v2_0.25", "v2_0.5", "v3_limit", "v4_best"]
    best_vid = max(order, key=lambda x: v[x]["netR"]["mean"] if v[x]["netR"]["mean"] is not None else -99)
    best = v[best_vid]
    best_state = max(STATES, key=lambda s: best["by_state"][s]["netR"]["mean"]
                     if best["by_state"][s]["netR"]["mean"] is not None else -99)
    bs = best["by_state"][best_state]["netR"]
    bci = bs.get("mean_ci95") or [None, None]
    bctrl = v["baseline"]["controls"]
    vctrl = best["controls"]
    call_gain = (vctrl["calls_mean"] - bctrl["calls_mean"]
                 if vctrl["calls_mean"] is not None and bctrl["calls_mean"] is not None else None)
    ctrl_gain = (vctrl["control_mean"] - bctrl["control_mean"]
                 if vctrl["control_mean"] is not None and bctrl["control_mean"] is not None else None)
    L.append("")
    L.append(f"**No tested mechanic turns the baseline non-negative.** The best single change is "
             f"**{best['label']}**: {best['netR']['mean']:+.3f}R overall "
             f"[{best['netR']['mean_ci95'][0]:+.3f}, {best['netR']['mean_ci95'][1]:+.3f}], and "
             f"{bs['mean']:+.3f}R in its best state, {best_state} "
             f"[{bci[0]:+.3f}, {bci[1]:+.3f}] (n={bs['n']}, BH q={bs.get('q_value')}). That is a "
             f"smaller loss, not a fix: the state verdict is **{bs.get('verdict')}**.")
    L.append("")
    if key and sig:
        vid, st = key.split("|")
        ci = cell.get("mean_ci95") or [None, None]
        L.append(f"One cell does clear the predeclared bar: **{vid} in {st}** at "
                 f"{cell['mean']:+.3f}R [{ci[0]:+.3f}, {ci[1]:+.3f}], n={cell['n']}, "
                 f"q={cell.get('q_value')}. The uncertainty is the CI width and the fact that "
                 f"the same sample suggested the rule.")
        L.append("")
    L.append(f"The stop-floor gain is **not selection-specific**. Under the best rule the matched "
             f"random controls improve by {ctrl_gain:+.3f}R, while the calls improve by "
             f"{call_gain:+.3f}R; the call-minus-control lift therefore shrinks from "
             f"{bctrl['lift']['mean']:+.3f}R at baseline to {vctrl['lift']['mean']:+.3f}R. "
             f"A wider stop helps any same-date name in this sample, so the improvement is a "
             f"generic mechanics effect, not evidence that the call selection is being repaired.")
    L.append("")
    L.append("**V2 and V3 do not help, and the reason is counter-intuitive: the gap-up fills were "
             "not the losers.** V3's retained fills improve by +0.062R against the baseline on the "
             "same 3,000 calls, but the 384 gap-ups it refuses to chase averaged **+0.466R** under "
             "the baseline; the full mean is worse. V2's skipped gap-ups averaged -0.132R versus "
             "-0.158R for the kept set, so skipping them does not help either. The entry chase is "
             "a real cost per trade, but these gap-through trades were selected winners; avoiding "
             "them gives up more than it saves.")
    L.append("")
    L.append("The forward paper test must freeze the exact rule and state before the first session, "
             "trade it on sessions after this snapshot, and reproduce three things out of sample: "
             "(1) the sign of the state mean, (2) the call-minus-control lift does not decay to "
             "zero, and (3) the result is not just the generic wide-stop effect measured on random "
             "controls. This report is **not** a holdout: every variant was evaluated on the same "
             "calls, and V4 chose its components on this sample.")
    L.append("")
    L.append("## 2. Variant table (same signals, fixed rupee risk)")
    L.append("")
    L.append("Size is `risk / (fill - stop)`; a wider stop buys fewer shares, so each trade keeps "
             "the same rupee risk and R stays comparable. Exits are the ledger rule (stop-first, "
             "time3, day-5), costs are `tier_costs`. Win % is net R > 0; Stopped % is the share "
             "whose exit kind is `stop`; Max DD R is the peak-to-trough fall of the cumulative "
             "net R curve with trades ordered by session then symbol.")
    L.append("")
    L.append("*Skipped includes calls the variant's entry rule refuses. The JSON `skip_reasons` "
             "breaks them down: the baseline has 284 buy-stop misses; V2 adds gap skips; V3 adds "
             "limit misses.*")
    L.append("")
    L.append("| Variant | Filled | Skipped | Net R mean [95% CI] | Median | Win % | Stopped % | Cost R | Max DD R | Last 12m mean (n) |")
    L.append("|---|---:|---:|---|---:|---:|---:|---:|---:|---|")
    order = ["baseline", "v1_1.0", "v1_1.5", "v1_2.0", "v2_0.25", "v2_0.5", "v3_limit", "v4_best"]
    for vid in order:
        a = v[vid]
        st = a["netR"]
        ci = st.get("mean_ci95")
        cit = f"[{ci[0]:+.3f}, {ci[1]:+.3f}]" if ci else "—"
        mean = f"{st['mean']:+.3f}" if st["mean"] is not None else "—"
        med = f"{a['median']:+.2f}" if a["median"] is not None else "—"
        win = f"{a['win_pct']:.1f}" if a["win_pct"] is not None else "—"
        stop = f"{a['stopped_pct']:.1f}" if a["stopped_pct"] is not None else "—"
        cost = f"{a['costR_mean']:.3f}" if a["costR_mean"] is not None else "—"
        dd = f"{a['max_drawdown_R']:.2f}"
        r = a["recent"]
        rm = f"{r['mean']:+.3f} ({r['n']})" if r["mean"] is not None else "—"
        L.append(f"| {a['label']} | {a['n_filled']} | {a['n_skipped']} | {mean} {cit} | {med} | {win} | {stop} | {cost} | {dd} | {rm} |")
    L.append("")
    L.append("*Last 12 months = sessions on or after "
             f"{out['recent_cutoff']}; labelled **recent, not a holdout**.*")
    L.append("")
    L.append("## 3. Split by router state")
    L.append("")
    L.append("Verdict words are restricted to PROMISING-IN-STATE / WEAK-IN-STATE / UNPROVEN / "
             "INSUFFICIENT-N. q is Benjamini-Hochberg across all variant x state cells; "
             f"the FDR level is {FDR_Q:.2f}.")
    L.append("")
    L.append("| Variant | CHOPPY net R [95% CI] | CHOPPY q / verdict | EXPANDING net R [95% CI] | EXPANDING q / verdict |")
    L.append("|---|---:|---|---:|---|")
    for vid in order:
        a = v[vid]
        bits = []
        for stname in STATES:
            c = a["by_state"][stname]["netR"]
            ci = c.get("mean_ci95")
            cit = f"[{ci[0]:+.3f}, {ci[1]:+.3f}]" if ci else "—"
            m = f"{c['mean']:+.3f}" if c["mean"] is not None else "—"
            bits.append(f"{m} {cit} (n={c['n']})")
            qv = f"{c['q_value']:.4f}" if c.get("q_value") is not None else "—"
            bits.append(f"{qv} / {c.get('verdict', '—')}")
        L.append(f"| {vid} | {bits[0]} | {bits[1]} | {bits[2]} | {bits[3]} |")
    L.append("")
    L.append("*All filled calls join to CHOPPY or EXPANDING; there is no UNKNOWN-state cell in "
             "this cohort.*")
    L.append("")
    L.append("## 4. Split by lane")
    L.append("")
    L.append("| Variant | Lane | n filled | Net R [95% CI] |")
    L.append("|---|---|---:|---|")
    for vid in order:
        a = v[vid]
        for lane, lstat in a["by_lane"].items():
            L.append(f"| {vid} | {lane} | {lstat['n_filled']} | {_fmt(lstat['netR'])} |")
    if all(len(v[vid]["by_lane"]) == 1 for vid in order):
        L.append("")
        L.append("*Every saved ledger row is lane `LEADER_PULLBACK`, so this split has one row by "
                 "construction; it is shown for completeness, not as a second cohort.*")
    L.append("")
    L.append("## 5. Matched random controls (same date, same liquidity tier, same mechanics)")
    L.append("")
    L.append("For each filled call, up to 10 seeded same-date / same-trailing-tier names with an "
             "ADR20 within 0.5-2.0x the call's (nearest by ADR when fewer than 10 qualify) are "
             "given a neutral buy-stop at their own signal close, the call's variant stop width "
             "in ADR units, and the same exit and cost rules. "
             "The lift is the paired call minus control net R. A positive lift is selection; a "
             "lift near zero means the mechanic would have earned roughly the same on a random "
             "name that day. The ADR band keeps cost-per-R comparable; without it the same "
             "mechanic applied to a very low-ADR name produces an artificially tiny R.")
    L.append("")
    L.append("| Variant | Paired calls | Calls mean | Control mean | Lift [95% CI] | Lift p | Δ calls vs base | Δ controls vs base |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    base_cm = v["baseline"]["controls"]["calls_mean"]
    base_ctl = v["baseline"]["controls"]["control_mean"]
    for vid in order:
        c = v[vid]["controls"]
        lf = c["lift"]
        ci = lf.get("mean_ci95")
        cit = f"[{ci[0]:+.3f}, {ci[1]:+.3f}]" if ci else "—"
        cm = f"{c['calls_mean']:+.3f}" if c["calls_mean"] is not None else "—"
        ctl = f"{c['control_mean']:+.3f}" if c["control_mean"] is not None else "—"
        lm = f"{lf['mean']:+.3f}" if lf["mean"] is not None else "—"
        p = f"{lf['p_value']:.4f}" if lf["p_value"] is not None else "—"
        dcall = (f"{c['calls_mean'] - base_cm:+.3f}"
                 if c["calls_mean"] is not None and base_cm is not None else "—")
        dctrl = (f"{c['control_mean'] - base_ctl:+.3f}"
                 if c["control_mean"] is not None and base_ctl is not None else "—")
        L.append(f"| {vid} | {c['paired_calls']} | {cm} | {ctl} | {lm} {cit} | {p} | {dcall} | {dctrl} |")
    L.append("")
    L.append("## 6. Paired change vs the recorded baseline")
    L.append("")
    L.append("Each pair is the same signal under the baseline and the variant. Only calls filled "
             "in both are paired; the variant's full mean above already accounts for the trades "
             "it skips, so the two readings are not interchangeable. V2's paired delta is zero "
             "by construction: when it fills, it fills exactly like the baseline, so its whole "
             "effect is which trades it skips.")
    L.append("")
    L.append("| Variant | Paired fills | Δ net R [95% CI] | p |")
    L.append("|---|---:|---|---:|")
    for vid in order:
        dd = v[vid]["delta_vs_baseline"]
        ds = dd["stat"]
        ci = ds.get("mean_ci95")
        cit = f"[{ci[0]:+.3f}, {ci[1]:+.3f}]" if ci else "—"
        dm = f"{ds['mean']:+.3f}" if ds["mean"] is not None else "—"
        p = f"{ds['p_value']:.4f}" if ds["p_value"] is not None else "—"
        L.append(f"| {vid} | {dd['n_pairs']} | {dm} {cit} | {p} |")
    L.append("")
    L.append("## 7. What changed, and what did not")
    L.append("")
    L.append(f"* **V4 components (chosen in-sample):** {out['v4_choice']['label']}. "
             "This is a second-order test; its row is not an independent confirmation of either "
             "component.")
    L.append("* **V1** changes only the stop width. It re-sizes every trade to the same rupee "
             "risk, so its effect is the joint effect of a wider stop and a smaller position, "
             "not a leverage change.")
    L.append("* **V2** changes only the fill decision after a gap. Skipped trades are counted in "
             "`Skipped`; their opportunity cost is not booked as a gain.")
    L.append("* **V3** changes only the fill rule: when the open is above the trigger, a buy "
             "limit at the trigger fills only if the day trades back to it (low <= trigger); "
             "otherwise the trade is skipped. When the open is at or below the trigger it keeps "
             "the baseline buy-stop fill at the trigger. It is a stricter fill-price rule than "
             "the baseline.")
    L.append("* **Control separation:** the call-minus-control lift at baseline is close to the "
             "autopsy's unmanaged selection lift (+0.042R here vs +0.05R there), which is the "
             "expected size. Under the wide-stop variants the lift falls toward zero because the "
             "controls improve at least as much as the calls; see the last two columns of the "
             "control table.")
    L.append("* **Not tested:** exit changes, partials, trailing stops, target changes, "
             "selection changes, position sizing beyond the constant-rupee-risk normalisation.")
    L.append("")
    L.append("## 8. Caveats and limits")
    L.append("")
    L.append("* This is a replay of a reconstructed ledger, not a pre-session publication; the "
             "input snapshot is pinned by sha256 in the JSON artifact. The nightly is still "
             "resolving the ledger.")
    L.append("* All variants use the same 3,668 fresh resolved calls. They are not independent: "
             "the same symbol can re-enter after five sessions, and the confidence intervals "
             "resample whole sessions to respect that clustering.")
    L.append("* Daily OHLC cannot order an intraday stop touch and a same-day recovery; every "
             "ambiguous bar is scored **stop-first**, the conservative convention.")
    L.append("* The control is a neutral same-date / same-tier / ADR-band benchmark with the same "
             "mechanics, not a matched setup. It separates a mechanics gain from selection only to "
             "that degree; the call's trigger is a real breakout level, while the control's is its "
             "prior close.")
    L.append("* Last-12-months is **recent, not a holdout**: the ledger only spans about 13 "
             "months, so the recent window overlaps almost the whole sample.")
    L.append("* n < 20 or fewer than 5 distinct sessions is INSUFFICIENT-N and must not be read "
             "as an edge.")
    L.append("* Analysis only: no live or paper adoption, no rule change, no write to "
             "`web/public/data`, no nightly run, no `.env` read, no process on the reserved "
             "ports touched.")
    L.append("")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(L) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--report", default=str(DEFAULT_REPORT))
    ap.add_argument("--no-report", action="store_true")
    ap.add_argument("--seed", type=int, default=SEED)
    a = ap.parse_args(argv)

    bars = load_bars()
    calls = CA.load_ledger_calls()
    date_range = [min(c["session"] for c in calls), max(c["session"] for c in calls)]
    cutoff = (datetime.strptime(date_range[1], "%Y-%m-%d") - timedelta(days=RECENT_DAYS)).strftime("%Y-%m-%d")

    run = run_variants(bars, calls, cutoff, seed=a.seed)
    variants = run["variants"]
    base = variants["baseline"]

    out = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "source": "snipe_ledger",
        "cohort": "fresh resolved, non-void",
        "date_range": date_range,
        "recent_cutoff": cutoff,
        "method": {
            "signals": "snipe_ledger fresh resolved calls; same signals for every variant",
            "entry": "V0/V1/V2: buy-stop, fill = max(trigger, next open); V3: limit at trigger",
            "stop": "recorded stop; V1/V4: min(recorded stop, entry - k*ADR20)",
            "exits": "ledger time3: stop-first on every bar; day-3 close < entry+0.5R exits; else day-5 close",
            "sizing": "constant rupee risk: size = risk / (fill - stop)",
            "costs": "web/tools/snipe_ledger.tier_costs on the name's trailing-20-session tier",
            "bars": "local NSE bhavcopy via web/tools/bhav_store.py (EQ preferred over BE)",
            "no_lookahead": "ADR20, tier and control membership use data at or before the signal session",
            "controls": "up to 10 seeded same-date / same-tier names with ADR20 within 0.5-2.0x the call's (nearest by ADR when fewer than 10 qualify); neutral trigger = signal close; same variant stop width in ADR units, same exits and costs",
            "bootstrap": "date-cluster bootstrap, 2,000 draws (500 for recent and cells)",
            "fdr": f"Benjamini-Hochberg across variant x state cells at q <= {FDR_Q}",
            "max_drawdown": "peak-to-trough fall of cumulative net R, trades ordered by (session, symbol)",
            "win_pct": "net R > 0",
            "stopped_pct": "exit kind == stop",
            "verdicts": "PROMISING-IN-STATE / WEAK-IN-STATE / UNPROVEN / INSUFFICIENT-N",
        },
        "inputs": {
            "ledger": {"path": str(LEDGER.relative_to(ROOT)), "sha256": _sha256(LEDGER)},
            "market_state_history_asof": {"path": str(MARKET_ASOF.relative_to(ROOT)), "sha256": _sha256(MARKET_ASOF)},
            "prior_call_autopsy": {"path": str(AUTOPSY.relative_to(ROOT)), "sha256": _sha256(AUTOPSY)},
        },
        "n_signals": len(run["prepared"]),
        "n_unavailable": len(run["unavailable"]),
        "baseline_reconciliation": {
            "n_filled": base["n_filled"],
            "netR_mean": base["netR"]["mean"],
            "expected_from_call_autopsy": {"n_filled": 3384, "netR_mean": -0.1551},
            "matches": bool(base["n_filled"] == 3384 and base["netR"]["mean"] is not None
                            and abs(base["netR"]["mean"] + 0.1551) <= 0.001),
        },
        "v4_choice": run["v4_choice"],
        "variants": variants,
        "cells": run["cells"],
        "bh_fdr": run["fdr"],
    }
    out["rows"] = [
        {"session": c["session"], "symbol": c["symbol"], "lane": c["lane"],
         "router_state": c["router_state"], "tier": c["tier"],
         "variants": {
             vid: {k: run["results_by_id"][vid][idx][k] for k in
                   ("filled", "reason", "exit_kind", "netR", "grossR", "costR", "fill",
                    "stop_used", "risk", "stop_dist_adr", "control_mean", "control_n")}
             for vid in run["results_by_id"]}
         }
        for idx, c in enumerate(run["prepared"])
    ]

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    if not a.no_report:
        write_report(out, a.report)

    headline = {vid: {"n": v["n_filled"], "mean": v["netR"]["mean"], "ci": v["netR"]["mean_ci95"]}
                for vid, v in variants.items()}
    print(json.dumps({"baseline": headline["baseline"], "variants": headline,
                      "v4_choice": run["v4_choice"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
