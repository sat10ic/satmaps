# tools/lorentzian_eval_glm.py - Lorentzian build Part 3b: the frozen-protocol run.
#
#   py tools/lorentzian_eval_glm.py
#
# Executes design/PROTOCOL_LORENTZIAN_20260920_glm.md: deterministic setups vs
# the Lorentzian classifier per regime era, base-rate denominators per cell,
# SPEC 9.2 censoring, bootstrap CIs, ledger seeding. Cocktail lens (8 names).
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

from lorentzian_features_glm import (  # noqa: E402
    roll_norm_at, rmv_series, coil_parts_series, suspicious_corp_action,
    locked_session, adtv20, rsi, wt_osc, cci, adx)
from lorentzian_knn_glm import classify  # noqa: E402
from build_theme_matrix import compute_pocket_pivot  # noqa: E402  (v1, by import)
from unidesk.momentum.features.activity import activity_score  # noqa: E402 (v1)
from unidesk.momentum.features.rs import percentile_rank  # noqa: E402 (v1)
from v10_range_eval import range_gauge, adrmax_thrust  # noqa: E402  (frozen V10)
from experiment_ledger import (  # noqa: E402
    load as ledger_load, append as ledger_append, save as ledger_save)

ATTR = "attr-satmaps-lorentzian-eval-20260920-151"
OUT = Path(ROOT) / "design" / "data" / "lorentzian_evaluation_glm.json"
DB = os.path.join(ROOT, "..", "manas_os", "data", "manas.db")

COCKTAIL = ["SUZLON", "M&MFIN", "TTML", "RPOWER", "DIXON", "COFORGE", "NETWEB", "IREDA"]
WARMUP, HORIZON, K, FLOOR = 60, 4, 8, 100
ADTV_FLOOR = 1e7
BOOT_N, BOOT_SEED = 1000, 42
SETUPS = ("pp", "tight_break", "donchian", "thrust", "gap_hold")


def load_store(symbols):
    con = sqlite3.connect(DB)
    cur = con.cursor()
    store = {}
    for sym in symbols:
        rows = cur.execute(
            "SELECT trade_date, open, high, low, close, volume, delivery_qty "
            "FROM daily_prices WHERE symbol=? ORDER BY trade_date",
            (sym,)).fetchall()
        if len(rows) >= WARMUP + HORIZON + 1:
            store[sym] = {
                "dates": [r[0] for r in rows],
                "opens": [r[1] for r in rows], "highs": [r[2] for r in rows],
                "lows": [r[3] for r in rows], "closes": [r[4] for r in rows],
                "volumes": [r[5] or 0 for r in rows],
                "delivery": [r[6] for r in rows],
            }
    con.close()
    return store


def load_regimes():
    con = sqlite3.connect(DB)
    rows = con.execute("SELECT snapshot_date, market_mode FROM regime_snapshots").fetchall()
    con.close()
    return {d: m for d, m in rows}


def build_symbol_series(s):
    """One pass per symbol: frozen-sensor series (V08 coil/rmv mirror, V09
    reactor with the declared delivery proxy, V10 range position), censoring
    mask, and the fenced PINE ablation features."""
    highs, lows, closes, vols = s["highs"], s["lows"], s["closes"], s["volumes"]
    parts = coil_parts_series(s["opens"], highs, lows, closes, vols)
    s["coil"] = [p[0] for p in parts]
    s["rmv"] = [p[1] for p in parts]

    reactor, proxy = [None] * len(closes), [False] * len(closes)
    clean_v = [v if v else 0.0 for v in vols]
    for t in range(20, len(closes)):
        dv = s["delivery"][t]
        if dv is not None and vols[t]:
            dpct = dv / vols[t] * 100.0
            lo = t - 20
            a = activity_score(
                volume=float(clean_v[t]), num_trades=float(clean_v[t]),
                delivery_pct=float(dpct),
                prior_volumes=clean_v[lo:t], prior_num_trades=clean_v[lo:t],
                prior_delivery_pcts=[(s["delivery"][j] / vols[j] * 100.0)
                                     for j in range(lo, t)
                                     if s["delivery"][j] is not None and vols[j]])
            r = a.get("activity_score") if a else None
            reactor[t] = float(r) if r is not None else None
        if reactor[t] is None:  # declared fallback, flagged (no fabricated delivery)
            avg = float(np.mean([v for v in clean_v[t - 20:t] if v]) or 0)
            reactor[t] = (clean_v[t] / avg) if avg else None
            proxy[t] = True
    s["reactor"], s["reactor_proxy"] = reactor, proxy

    rpos = []
    for t in range(len(closes)):
        sl = {k: s[k][:t + 1] for k in ("dates", "closes", "highs", "lows")}
        pos, _ = range_gauge(sl)
        rpos.append(pos)
    s["rpos"] = rpos

    hlc3 = [(highs[i] + lows[i] + closes[i]) / 3.0 for i in range(len(closes))]
    s["pine"] = [
        [roll_norm_at(rsi(closes, 14), t), roll_norm_at(wt_osc(hlc3, 10, 11), t),
         roll_norm_at(cci(hlc3, 20), t), roll_norm_at(adx(highs, lows, closes, 20), t),
         roll_norm_at(rsi(closes, 9), t)] for t in range(len(closes))]

    s["censor"] = [censor_mask(s, t) for t in range(len(closes))]
    return s


def censor_mask(s, t):
    if suspicious_corp_action(s["closes"], t) or locked_session(s["highs"], s["lows"], t):
        return True
    a = adtv20(s["closes"], s["volumes"], t)
    return a is not None and a < ADTV_FLOOR


def det_setups(s, t):
    closes = s["closes"]
    pp, _ = compute_pocket_pivot(s["volumes"][:t + 1],
                                 [0.0] + [closes[i] / closes[i - 1] - 1.0
                                          for i in range(1, t + 1)])
    prior20 = closes[max(0, t - 20):t]
    tight_break = (s["rmv"][t] is not None and s["rmv"][t] <= 15 and bool(prior20)
                   and closes[t] >= max(prior20))
    donchian = t >= 20 and closes[t] >= max(s["highs"][t - 20:t])
    sl = {k: s[k][:t + 1] for k in ("dates", "opens", "highs", "lows", "closes",
                                    "volumes", "rmv", "coil")}
    thrust = bool(adrmax_thrust(sl).get("thrust_range"))
    gap_hold = (t >= 1 and s["opens"][t] >= closes[t - 1] * 1.03
                and closes[t] >= s["opens"][t])
    return {"pp": bool(pp), "tight_break": tight_break, "donchian": donchian,
            "thrust": thrust, "gap_hold": gap_hold}


def ci_lift(hits, base, seed=BOOT_SEED):
    """95% CI on (hit rate - era base rate). None when too few events."""
    if len(hits) < 30:
        return None
    rng = np.random.default_rng(seed)
    a = np.asarray(hits, dtype=float)
    means = [float(np.mean(a[rng.integers(0, len(a), len(a))])) - base
             for _ in range(BOOT_N)]
    return [round(float(np.percentile(means, 2.5)), 4),
            round(float(np.percentile(means, 97.5)), 4)]


def verdict(cells_hits, base, floor=FLOOR):
    if len(cells_hits) < floor:
        return "INSUFFICIENT", f"floor {len(cells_hits)} < {floor}"
    ci = ci_lift(cells_hits, base)
    if ci is None:
        return "INSUFFICIENT", "no CI"
    if ci[0] > 0:
        return "APPROVED", f"CI {ci} clears base {base}"
    if ci[1] < 0:
        return "REJECTED", f"CI {ci} below base {base}"
    return "INSUFFICIENT", f"CI {ci} straddles base {base}"


def main():
    print(ATTR)
    regimes = load_regimes()
    store = load_store(COCKTAIL)
    print(f"  store: {sorted(store.keys())}")
    for s in store.values():
        build_symbol_series(s)

    # cross-sectional RS63 percentile per DATE, trailing closes (rs.py source)
    closes_by_date = {}
    for sym, s in store.items():
        for i, d in enumerate(s["dates"]):
            if i >= 63 and s["closes"][i] and s["closes"][i - 63]:
                closes_by_date.setdefault(d, {})[sym] = (i, s["closes"][i])
    rs63 = {}
    for d, grp in closes_by_date.items():
        rets = {sym: c / store[sym]["closes"][i - 63] - 1.0
                for sym, (i, c) in grp.items() if store[sym]["closes"][i - 63]}
        if len(rets) < 2:
            continue
        for sym, r in rets.items():
            rs63[(sym, d)] = percentile_rank(list(rets.values()), r)

    # events + normalized feature vectors
    events = []
    for sym, s in store.items():
        for t in range(WARMUP, len(s["closes"]) - HORIZON):
            if s["censor"][t]:
                continue
            d = s["dates"][t]
            era = regimes.get(d, "UNKNOWN")
            det = det_setups(s, t)
            fh = [
                roll_norm_at([v if v is not None else 50.0 for v in s["coil"]], t),
                roll_norm_at([v if v is not None else 50.0 for v in s["reactor"]], t),
                roll_norm_at([v if v is not None else 50.0 for v in s["rpos"]], t),
                roll_norm_at([v if v is not None else 50.0 for v in s["rmv"]], t),
                rs63.get((sym, d), 50.0),
            ]
            events.append({"symbol": sym, "t": t, "date": d, "era": era,
                           "det": det, "det_any": any(det.values()),
                           "outcome": s["closes"][t + HORIZON] / s["closes"][t] - 1.0,
                           "fh": fh, "fp": s["pine"][t]})
    print(f"  scored events: {len(events)}")

    ARMS = {
        "HOUSE-LORENTZIAN-APPROX-TRAIL": ("fh", "lorentzian", "approx", "trailing"),
        "HOUSE-LORENTZIAN-APPROX-FUTURE": ("fh", "lorentzian", "approx", "future"),
        "HOUSE-EUCLIDEAN-APPROX-TRAIL": ("fh", "euclidean", "approx", "trailing"),
        "HOUSE-LORENTZIAN-EXACT-TRAIL": ("fh", "lorentzian", "exact", "trailing"),
        "PINE-LORENTZIAN-APPROX-TRAIL": ("fp", "lorentzian", "approx", "trailing"),
    }

    per_arm = {name: [] for name in ARMS}
    for sym, s in store.items():
        sym_ev = [e for e in events if e["symbol"] == sym]
        if not sym_ev:
            continue
        Fh = [[roll_norm_at([v if v is not None else 50.0 for v in s["coil"]], t),
               roll_norm_at([v if v is not None else 50.0 for v in s["reactor"]], t),
               roll_norm_at([v if v is not None else 50.0 for v in s["rpos"]], t),
               roll_norm_at([v if v is not None else 50.0 for v in s["rmv"]], t),
               float(rs63.get((sym, s["dates"][t]), 50.0))]
              for t in range(len(s["closes"]))]
        Fp = s["pine"]
        masks = [s["censor"][i] or i < 25 for i in range(len(s["closes"]))]
        closes = s["closes"]
        for e in sym_ev:
            t = e["t"]
            for name, (vec, dist, sel, sem) in ARMS.items():
                F = Fh if vec == "fh" else Fp
                end = t if sem == "trailing" else t - HORIZON
                if end < 5:
                    per_arm[name].append((e, 0))
                    continue
                delta = np.abs(np.asarray(F[:end + 1]) - np.asarray(F[t]))
                if dist == "euclidean":
                    dv = np.sqrt((delta ** 2).sum(axis=1))
                else:
                    dv = np.log1p(delta).sum(axis=1)
                r = classify(F, closes, t, k=K, distance=dist, selection=sel,
                             semantics=sem, pool_mask=masks[:end + 1],
                             dist_vec=dv.tolist())
                per_arm[name].append((e, r["prediction"]))

    def agg(rows, pred_filter=None):
        rows = [r for r in rows if pred_filter is None or pred_filter(r[1])]
        hits = [1.0 if e["outcome"] > 0 else 0.0 for e, _ in rows]
        out = {"n": len(rows)}
        if hits:
            out["hit"] = round(float(np.mean(hits)), 4)
            out["avg_fwd"] = round(float(np.mean([e["outcome"] for e, _ in rows])), 5)
        return out, hits

    era_base = {}
    for e in events:
        era_base.setdefault(e["era"], []).append(1.0 if e["outcome"] > 0 else 0.0)
    era_base = {k: round(float(np.mean(v)), 4) for k, v in era_base.items()}
    base_pooled = round(float(np.mean([1.0 if e["outcome"] > 0 else 0.0
                                       for e in events])), 4)

    results = {"attribution_id": ATTR, "n_events": len(events),
               "protocol": "design/PROTOCOL_LORENTZIAN_20260920_glm.md",
               "era_base_rates": era_base, "base_pooled": base_pooled, "arms": {}}

    for name, rows in per_arm.items():
        arm_out = {}
        for era in sorted({e["era"] for e, _ in rows}):
            era_rows = [(e, p) for e, p in rows if e["era"] == era]
            b = era_base.get(era, 0.5)
            up, up_hits = agg(era_rows, lambda p: p > 0)
            up["base"] = b
            up["lift"] = round(up["hit"] - b, 4) if "hit" in up else None
            up["ci_lift"] = ci_lift(up_hits, b)
            dn, _ = agg(era_rows, lambda p: p < 0)
            nu, _ = agg(era_rows, lambda p: p == 0)
            arm_out[era] = {"up": up, "down": dn, "neutral": nu}
        pooled_up, pooled_hits = agg(rows, lambda p: p > 0)
        pooled_up["base"] = base_pooled
        pooled_up["lift"] = (round(pooled_up["hit"] - base_pooled, 4)
                             if "hit" in pooled_up else None)
        pooled_up["ci_lift"] = ci_lift(pooled_hits, base_pooled)
        v, why = verdict(pooled_hits, base_pooled)
        pooled_up["verdict"], pooled_up["verdict_why"] = v, why
        arm_out["POOLED"] = pooled_up
        results["arms"][name] = arm_out

    det_any_rows = [(e, 1) for e in events if e["det_any"]]
    det_out, det_hits = agg(det_any_rows)
    det_out["base"] = base_pooled
    det_out["lift"] = (round(det_out["hit"] - base_pooled, 4)
                       if "hit" in det_out else None)
    det_out["ci_lift"] = ci_lift(det_hits, base_pooled)
    v, why = verdict(det_hits, base_pooled)
    det_out["verdict"], det_out["verdict_why"] = v, why
    results["deterministic_any"] = det_out

    default_rows = per_arm["HOUSE-LORENTZIAN-APPROX-TRAIL"]
    det_h, det_hits = agg([(e, p) for e, p in default_rows
                           if p > 0 and e["det_any"]])
    sil_h, sil_hits = agg([(e, p) for e, p in default_rows
                           if p > 0 and not e["det_any"]])
    results["complementarity"] = {
        "cls_up_on_det_days": det_h, "cls_up_on_silent_days": sil_h,
        "ci_on_det": ci_lift(det_hits, base_pooled),
        "ci_on_silent": ci_lift(sil_hits, base_pooled),
        "note": "different populations; compare each against its own era base"}

    OUT.write_text(json.dumps(results, indent=1, ensure_ascii=False, default=str)
                   + "\n", encoding="utf-8")

    print(f"  era base rates: {era_base} | pooled {base_pooled}")
    print(f"  deterministic any: {det_out}")
    for name, arm in results["arms"].items():
        p = arm["POOLED"]
        print(f"  {name}: up n={p['n']} hit={p.get('hit')} base={base_pooled} "
              f"lift={p.get('lift')} ci={p.get('ci_lift')} -> {p['verdict']}")
        for era in sorted(k for k in arm if k != "POOLED"):
            u = arm[era]["up"]
            print(f"    [{era}] up n={u['n']} hit={u.get('hit')} "
                  f"base={era_base.get(era)} lift={u.get('lift')}")

    d = ledger_load()
    known = {e.get("experiment_id") for e in d["entries"]}
    if "EXP-LORENTZIAN-V1" not in known:
        pooled = results["arms"]["HOUSE-LORENTZIAN-APPROX-TRAIL"]["POOLED"]
        ledger_append(d, {
            "experiment_id": "EXP-LORENTZIAN-V1",
            "title": "Lorentzian analog classifier v1 (house features, faithful ANN)",
            "formula_ref": "design/SPEC_LORENTZIAN_20260920_glm.md",
            "code": "tools/lorentzian_knn_glm.py",
            "sources": ["manas.db daily_prices 5.2y via frozen V08-V10 sensors"],
            "cohort": "cocktail 8 + censoring", "splits": "regime eras",
            "horizon": "4 sessions (source basis)", "costs": "none",
            "metrics": {"n": pooled.get("n"), "hit": pooled.get("hit"),
                        "base": base_pooled, "ci_lift": pooled.get("ci_lift")},
            "status": pooled["verdict"],
            "decision_note": pooled["verdict_why"] +
                "; evidence tag only, never a gate (SPEC 8)",
            "review_state": "REVIEWED", "reveal_state": None,
        })
        ledger_save(d)
        print("  ledger: EXP-LORENTZIAN-V1 seeded", pooled["verdict"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
