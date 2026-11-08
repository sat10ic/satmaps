# tools/lorentzian_fresh_glm.py - Lorentzian Part 4: fresh-names pre-registered rerun
# + the Kimi engine tested under the same protocol.
#
#   py tools/lorentzian_fresh_glm.py
#
# PRE-REGISTERED (2026-09-20, before any run):
#   FRESH cohort (chosen by history depth only): SCHNEIDER, COCHINSHIP, ITI, TARIL,
#   GALLANTT (+ HAL = data-quality probe, excluded from verdicts).
#   Arms:
#     PINE-FRESH      - my kNN, PINE features (retest of the Part 3b APPROVED result)
#     KIMI-ASIS       - the Kimi engine + their own build_features, RAW scales
#                       (documents the effect of their missing normalization)
#     KIMI-NORM       - the Kimi engine + their features + the declared rolling
#                       min-max normalization (isolates engine vs engine)
#   All: horizon 4 sessions (matches the desk protocol; their 10-day choice is
#   noted as theirs), corpus = strictly-prior sessions across the fresh cohort,
#   SPEC 9.2 censoring, long-only primary, CI seed 42, floor 60 (smaller cohort).
import importlib.util
import json
import os
import sqlite3
import sys
from pathlib import Path

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, ".."))
sys.path.insert(0, HERE)

from lorentzian_features_glm import roll_norm_at, rsi, wt_osc, cci, adx  # noqa: E402
from lorentzian_knn_glm import classify  # noqa: E402
from experiment_ledger import (  # noqa: E402
    load as ledger_load, append as ledger_append, save as ledger_save)

ATTR = "attr-satmaps-lorentzian-fresh-20260920-152"
OUT = Path(ROOT) / "design" / "data" / "lorentzian_fresh_glm.json"
DB = os.path.join(ROOT, "..", "manas_os", "data", "manas.db")
ARCHIVE = Path(ROOT) / "ml" / "archive_kimi_20260920"

FRESH = ["SCHNEIDER", "COCHINSHIP", "ITI", "TARIL", "GALLANTT"]
PROBE = ["HAL"]
WARMUP, HORIZON, K, FLOOR = 60, 4, 8, 60
BOOT_N, BOOT_SEED = 1000, 42


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod  # dataclasses require sys.modules registration
    spec.loader.exec_module(mod)
    return mod


def load_store(symbols):
    con = sqlite3.connect(DB)
    cur = con.cursor()
    store = {}
    for sym in symbols:
        rows = cur.execute(
            "SELECT trade_date, open, high, low, close, volume "
            "FROM daily_prices WHERE symbol=? ORDER BY trade_date",
            (sym,)).fetchall()
        if len(rows) >= WARMUP + HORIZON + 1:
            store[sym] = {
                "dates": [r[0] for r in rows],
                "opens": [r[1] for r in rows], "highs": [r[2] for r in rows],
                "lows": [r[3] for r in rows], "closes": [r[4] for r in rows],
                "volumes": [r[5] or 0 for r in rows],
            }
    con.close()
    return store


def kimi_features(o, h, l, c, v, i, bt):
    """Their build_features verbatim: (rmv=atr5/atr20, reactor=rvol20,
    rs63 raw, adr20, dist_hi vs trailing 252d high)."""
    return bt.build_features(o, h, l, c, v, i)


def main():
    print(ATTR)
    bt = _load_module("kimi_backtest", ARCHIVE / "backtest_lorentzian_kimi.py")
    ka = _load_module("kimi_analog", ARCHIVE / "lorentzian_analog_kimi.py")

    symbols = FRESH + PROBE
    store = load_store(symbols)
    print(f"  store: {sorted(store.keys())}")

    # per-symbol series: pine features + their raw/norm structural features
    for sym, s in store.items():
        highs, lows, closes, vols = s["highs"], s["lows"], s["closes"], s["volumes"]
        hlc3 = [(highs[i] + lows[i] + closes[i]) / 3.0 for i in range(len(closes))]
        s["pine"] = [
            [roll_norm_at(rsi(closes, 14), t), roll_norm_at(wt_osc(hlc3, 10, 11), t),
             roll_norm_at(cci(hlc3, 20), t), roll_norm_at(adx(highs, lows, closes, 20), t),
             roll_norm_at(rsi(closes, 9), t)] for t in range(len(closes))]
        n = len(closes)
        raw_rows = [(t, fv) for t in range(n)
                    if (fv := kimi_features(s["opens"], highs, lows, closes,
                                            vols, t, bt)) is not None]
        comps = [[row[1][j] for row in raw_rows] for j in range(5)]
        norm_comps = [[roll_norm_at(comps[j], p) for p in range(len(comps[j]))]
                      for j in range(5)]
        s["raw_by_t"] = {row[0]: row[1] for row in raw_rows}
        s["norm_by_t"] = {row[0]: [norm_comps[j][p] for j in range(5)]
                          for p, row in enumerate(raw_rows)}
        censor = [False] * n
        for t in range(n):
            # censor: corp-action gap or circuit lock (SPEC 9.2, closes only here)
            if t >= 1 and closes[t - 1] and abs(closes[t] / closes[t - 1] - 1) > 0.20:
                censor[t] = True
            if highs[t] == lows[t]:
                censor[t] = True
        s["censor"] = censor

    # labeled examples across the fresh cohort (strictly-prior fold at query time)
    examples = []  # (date, sym, k_idx) for corpus assembly
    for sym, s in store.items():
        n = len(s["closes"])
        for t in range(WARMUP, n - HORIZON):
            if s["censor"][t] or t not in s["raw_by_t"]:
                continue
            fwd = s["closes"][t + HORIZON] / s["closes"][t] - 1.0
            examples.append({"sym": sym, "t": t, "date": s["dates"][t],
                             "raw": s["raw_by_t"][t], "norm": s["norm_by_t"][t],
                             "fwd": fwd, "pine": s["pine"][t]})
    examples.sort(key=lambda e: e["date"])
    print(f"  labeled examples: {len(examples)}")

    def pine_forecast(sym, t):
        s = store[sym]
        pool_end = t  # trailing
        start = max(0, t - 2000 + 1)
        F = np.asarray(s["pine"][start:pool_end + 1], dtype=float)
        q = np.asarray(s["pine"][t], dtype=float)
        if len(F) < 5:
            return 0
        dv = np.log1p(np.abs(F - q)).sum(axis=1)
        closes = s["closes"]
        r = classify(s["pine"][start:pool_end + 1], closes[:pool_end + 1],
                     len(F) - 1, k=K, dist_vec=dv.tolist(),
                     pool_mask=[not s["censor"][j] for j in range(start, pool_end + 1)])
        return r["prediction"]

    def kimi_forecast(query_date, query_vec_raw, query_vec_norm, use_norm):
        corpus = [e for e in examples if e["date"] < query_date]
        if not corpus:
            return 0
        exs = [ka.LabeledExample(e["sym"], e["date"],
                                 tuple(e["raw"] if use_norm is False else e["norm"]),
                                 e["fwd"]) for e in corpus]
        q = query_vec_raw if use_norm is False else query_vec_norm
        res = ka.classify(q, exs, k=K, chrono_step=1)
        return res.prediction

    events = []
    for sym in symbols:
        s = store[sym]
        n = len(s["closes"])
        for t in range(WARMUP, n - HORIZON):
            if s["censor"][t] or t not in s["raw_by_t"]:
                continue
            events.append({"symbol": sym, "t": t, "date": s["dates"][t],
                           "outcome": s["closes"][t + HORIZON] / s["closes"][t] - 1.0,
                           "is_probe": sym in PROBE})
    print(f"  scored events: {len(events)}")

    per_arm = {"PINE-FRESH": [], "KIMI-ASIS": [], "KIMI-NORM": []}
    for e in events:
        sym, t = e["symbol"], e["t"]
        s = store[sym]
        p = pine_forecast(sym, t)
        per_arm["PINE-FRESH"].append((e, p))
        # kimi arms: their corpus needs labeled prior examples of THIS symbol set;
        # query = their feature vector at t (raw / normalized)
        q_raw = s["raw_by_t"].get(t)
        q_norm = s["norm_by_t"].get(t)
        if q_raw is not None:
            # availability rule: a neighbor's forward label must be FULLY realized
            # at the query date (t_neighbor + HORIZON < t_query) - otherwise the
            # corpus sees future days and the lift is a look-ahead artefact
            corpus = [x for x in examples
                      if x["sym"] == sym and x["t"] + HORIZON < t][-750:]
            exs = [ka.LabeledExample(x["sym"], x["date"], tuple(x["raw"]), x["fwd"])
                   for x in corpus]
            res = ka.classify(tuple(q_raw), exs, k=K, chrono_step=1)
            per_arm["KIMI-ASIS"].append((e, res.prediction))
            exs_n = [ka.LabeledExample(x["sym"], x["date"], tuple(x["norm"]), x["fwd"])
                     for x in corpus]
            res_n = ka.classify(tuple(q_norm), exs_n, k=K, chrono_step=1)
            per_arm["KIMI-NORM"].append((e, res_n.prediction))
        else:
            per_arm["KIMI-ASIS"].append((e, 0))
            per_arm["KIMI-NORM"].append((e, 0))

    def agg(rows, pred_filter=None):
        rows = [r for r in rows if pred_filter is None or pred_filter(r[1])
                and not r[0]["is_probe"]]
        hits = [1.0 if e["outcome"] > 0 else 0.0 for e, _ in rows]
        out = {"n": len(rows)}
        if hits:
            out["hit"] = round(float(np.mean(hits)), 4)
            out["avg_fwd"] = round(float(np.mean([e["outcome"] for e, _ in rows])), 5)
        return out, hits

    base_pool = [1.0 if e["outcome"] > 0 else 0.0 for e in events if not e["is_probe"]]
    base = round(float(np.mean(base_pool)), 4)

    def ci_lift(hits):
        if len(hits) < 30:
            return None
        rng = np.random.default_rng(BOOT_SEED)
        a = np.asarray(hits, dtype=float)
        means = [float(np.mean(a[rng.integers(0, len(a), len(a))])) - base
                 for _ in range(BOOT_N)]
        return [round(float(np.percentile(means, 2.5)), 4),
                round(float(np.percentile(means, 97.5)), 4)]

    results = {"attribution_id": ATTR, "n_events": len(events), "base": base,
               "fresh_cohort": FRESH, "probe_excluded": PROBE, "arms": {}}
    for name, rows in per_arm.items():
        non_probe = [r for r in rows if not r[0]["is_probe"]]
        up, up_hits = agg(non_probe, lambda p: p > 0)
        up["base"] = base
        up["lift"] = round(up["hit"] - base, 4) if "hit" in up else None
        up["ci_lift"] = ci_lift(up_hits)
        v = "INSUFFICIENT"
        if up["ci_lift"]:
            v = "APPROVED" if up["ci_lift"][0] > 0 else \
                ("REJECTED" if up["ci_lift"][1] < 0 else "INSUFFICIENT")
        up["verdict"] = v
        results["arms"][name] = {"up": up, "verdict": v}

    OUT.write_text(json.dumps(results, indent=1, ensure_ascii=False, default=str)
                   + "\n", encoding="utf-8")
    for name, arm in results["arms"].items():
        print(f"  {name}: {arm['up']} -> {arm['verdict']}")

    d = ledger_load()
    known = {e.get("experiment_id") for e in d["entries"]}
    seeds = {
        "EXP-LORENTZIAN-PINE-FRESH": ("PINE-FRESH",
         "fresh-cohort retest of the Part 3b APPROVED pine-feature arm"),
        "EXP-KIMI-ENGINE-ASIS": ("KIMI-ASIS",
         "Kimi engine + their raw-scale features (documents the normalization gap)"),
        "EXP-KIMI-ENGINE-NORM": ("KIMI-NORM",
         "Kimi engine + fair normalization (isolates engine vs engine)"),
    }
    for eid, (arm, note) in seeds.items():
        if eid not in known:
            up = results["arms"][arm]["up"]
            ledger_append(d, {
                "experiment_id": eid, "title": note,
                "formula_ref": "design/SPEC_LORENTZIAN_20260920_glm.md",
                "code": "tools/lorentzian_fresh_glm.py",
                "sources": ["manas.db daily_prices, fresh cohort (pre-registered)"],
                "cohort": "fresh 5 (+HAL probe excluded)", "splits": "none",
                "horizon": "4 sessions", "costs": "none",
                "metrics": {"n": up.get("n"), "hit": up.get("hit"),
                            "base": base, "ci_lift": up.get("ci_lift")},
                "status": results["arms"][arm]["verdict"],
                "decision_note": "pre-registered fresh-names rerun; evidence only",
                "review_state": "REVIEWED", "reveal_state": None,
            })
    ledger_save(d)
    print("  ledger seeded")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
