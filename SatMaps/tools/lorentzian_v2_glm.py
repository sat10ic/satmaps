# tools/lorentzian_v2_glm.py - Protocol V2: 16y-depth evaluation,
# discovery (2011-2019) / validation (2020-2025) split, block bootstrap.
#
#   py tools/lorentzian_v2_glm.py [--symbols N] [--stride S]
#
# Compute-bounded, declared here: stratified symbol sample (default 600, seeded),
# event stride 2. Arms: {HOUSE, PINE, COMBINED} x {4, 10} sessions,
# LORENTZIAN-APPROX-TRAILING basis (ablations already graded in Part 3b).
# Verdicts per PROTOCOL_V2: APPROVED only if discovery APPROVED and validation
# CI_lift > 0 (floor 250 validation events).
import json
import os
import sqlite3
import sys
from concurrent.futures import ProcessPoolExecutor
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
from unidesk.momentum.features.activity import activity_score  # noqa: E402 (v1)
from v10_range_eval import range_gauge  # noqa: E402  (frozen V10)

ATTR = "attr-satmaps-lorentzian-v2-eval-20260920-155"
OUT = Path(ROOT) / "design" / "data" / "lorentzian_v2_glm.json"
DB = Path(ROOT) / "data" / "lore_deep_glm.db"

DISCOVERY_END = "2019-12-31"
WARMUP, K, FLOOR_VAL = 60, 8, 250
HORIZONS = (4, 10)
BLOCK = 20
NSYM, STRIDE = 600, 2
BOOT_N, BOOT_SEED = 500, 42


def load_universe(nsym, stride_seed=7):
    con = sqlite3.connect(DB)
    cur = con.cursor()
    syms = [r[0] for r in cur.execute(
        "SELECT symbol FROM prices GROUP BY symbol HAVING COUNT(*) >= 250 "
        "ORDER BY symbol").fetchall()]
    rng = np.random.default_rng(stride_seed)
    pick = sorted(rng.choice(len(syms), size=min(nsym, len(syms)), replace=False)
                  .tolist())
    chosen = [syms[i] for i in pick]
    store = {}
    for sym in chosen:
        rows = cur.execute(
            "SELECT date, o, h, l, c, v, deliv FROM prices WHERE symbol=? "
            "ORDER BY date", (sym,)).fetchall()
        s = {"dates": [r[0] for r in rows],
             "opens": [r[1] for r in rows], "highs": [r[2] for r in rows],
             "lows": [r[3] for r in rows], "closes": [r[4] for r in rows],
             "volumes": [r[5] or 0 for r in rows],
             "delivery": [r[6] for r in rows]}
        if len(s["closes"]) >= WARMUP + max(HORIZONS) + 1:
            store[sym] = s
    con.close()
    return store


def build_series(s):
    highs, lows, closes, vols = s["highs"], s["lows"], s["closes"], s["volumes"]
    parts = coil_parts_series(s["opens"], highs, lows, closes, vols)
    s["coil"] = [p[0] for p in parts]
    s["rmv"] = [p[1] for p in parts]
    n = len(closes)
    reactor, proxy = [None] * n, [False] * n
    clean_v = [v if v else 0.0 for v in vols]
    for t in range(20, n):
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
        if reactor[t] is None:
            avg = float(np.mean([v for v in clean_v[t - 20:t] if v]) or 0)
            reactor[t] = (clean_v[t] / avg) if avg else None
    s["reactor"] = reactor
    rpos = []
    for t in range(n):
        sl = {k: s[k][:t + 1] for k in ("dates", "closes", "highs", "lows")}
        pos, _ = range_gauge(sl)
        rpos.append(pos)
    s["rpos"] = rpos
    hlc3 = [(highs[i] + lows[i] + closes[i]) / 3.0 for i in range(n)]
    s["pine"] = [
        [roll_norm_at(rsi(closes, 14), t), roll_norm_at(wt_osc(hlc3, 10, 11), t),
         roll_norm_at(cci(hlc3, 20), t), roll_norm_at(adx(highs, lows, closes, 20), t),
         roll_norm_at(rsi(closes, 9), t)] for t in range(n)]
    censor = []
    for t in range(n):
        bad = (suspicious_corp_action(closes, t)
               or locked_session(highs, lows, t))
        if not bad:
            a = adtv20(closes, s["volumes"], t)
            bad = a is not None and a < 1e7
        censor.append(bad)
    s["censor"] = censor
    return s


def block_ci(hits, base, seed=BOOT_SEED, block=BLOCK):
    if len(hits) < 30:
        return None
    rng = np.random.default_rng(seed)
    a = np.asarray(hits, dtype=float)
    nb = max(1, int(np.ceil(len(a) / block)))
    starts = rng.integers(0, len(a), (BOOT_N, nb))
    means = []
    for st in starts:
        idx = (st[:, None] + np.arange(block)[None, :]).ravel() % len(a)
        means.append(float(np.mean(a[idx])) - base)
    return [round(float(np.percentile(means, 2.5)), 4),
            round(float(np.percentile(means, 97.5)), 4)]


def main():
    nsym = 600
    if "--symbols" in sys.argv:
        nsym = int(sys.argv[sys.argv.index("--symbols") + 1])
    stride = 2
    if "--stride" in sys.argv:
        stride = int(sys.argv[sys.argv.index("--stride") + 1])
    print(ATTR, f"universe={nsym} stride={stride}", flush=True)

    store = load_universe(nsym)
    print(f"  store: {len(store)} symbols", flush=True)
    # serial build: ProcessPoolExecutor workers were terminated abruptly on this
    # box (BrokenProcessPool, Python 3.14 + wrapper env) - serial is slower but
    # verified. Compute-bounded by design; runs unattended.
    for i, (sym, s) in enumerate(store.items()):
        build_series(s)
        if (i + 1) % 100 == 0:
            print(f"  features {i+1}/{len(store)}", flush=True)

    events = []
    for sym, s in store.items():
        n = len(s["closes"])
        fh_list, ev = [], []
        for t in range(WARMUP, n - max(HORIZONS), stride):
            if s["censor"][t]:
                continue
            fh_list.append([
                roll_norm_at([v if v is not None else 50.0 for v in s["coil"]], t),
                roll_norm_at([v if v is not None else 50.0 for v in s["reactor"]], t),
                roll_norm_at([v if v is not None else 50.0 for v in s["rpos"]], t),
                roll_norm_at([v if v is not None else 50.0 for v in s["rmv"]], t),
                50.0,  # rs slot reserved (cross-section too heavy at this scale)
                float(np.mean([v for v in s["pine"][t] if v is not None]))
                if s["pine"][t] else 50.0,
            ])
            ev.append(t)
        s["fh_mat"] = np.asarray(fh_list, dtype=float) if fh_list else None
        s["ev_t"] = ev
        for k, t in enumerate(ev):
            for H in HORIZONS:
                if t + H < n:
                    events.append({"symbol": sym, "k": k, "t": t,
                                   "date": s["dates"][t], "H": H,
                                   "outcome": s["closes"][t + H] / s["closes"][t] - 1.0})
    print(f"  events: {len(events)}", flush=True)

    # per-symbol feature matrices (5 house slots; slot 5 = pine composite mean)
    for sym, s in store.items():
        if s["fh_mat"].size:
            pine_mean = np.asarray(
                [np.mean(s["pine"][t]) if s["pine"][t] else 50.0
                 for t in range(len(s["closes"]))], dtype=float)
            s["fh_mat"][:, 4] = pine_mean[s["ev_t"]] if len(s["ev_t"]) else s["fh_mat"][:, 4]

    # classify per horizon, split eras at aggregation
    per_arm = {"HOUSE": [], "PINE": [], "COMBINED": []}
    for sym, s in store.items():
        sym_ev = [e for e in events if e["symbol"] == sym]
        if not sym_ev or s["fh_mat"] is None or not len(s["fh_mat"]):
            continue
        Fh = s["fh_mat"]
        Fp = np.asarray(s["pine"], dtype=float)
        Fc = np.hstack([Fh[:, :4], Fp])
        masks = [s["censor"][i] or i < 25 for i in range(len(s["closes"]))]
        closes = s["closes"]
        mats = {"HOUSE": Fh, "PINE": Fp, "COMBINED": Fc}
        for e in sym_ev:
            t, k_i, H = e["t"], e["k"], e["H"]
            for name, M in mats.items():
                end = t
                if end < 5 or k_i >= len(M):
                    continue
                dv = np.log1p(np.abs(M[:end + 1] - M[k_i])).sum(axis=1)
                r = classify(M.tolist(), closes, t, k=K, pool_mask=masks[:end + 1],
                             dist_vec=dv.tolist())
                per_arm[name].append((e, r["prediction"]))
        if sym in list(store)[-1:]:
            print(f"  classified through {sym}", flush=True)

    def block_verdict(rows, split):
        sel = [(e, p) for e, p in rows
               if (e["date"] <= DISCOVERY_END) == (split == "discovery")]
        hits = [1.0 if e["outcome"] > 0 else 0.0 for e, _ in sel]
        out = {"n": len(hits)}
        if hits:
            out["hit"] = round(float(np.mean(hits)), 4)
            out["base"] = round(float(np.mean(
                [1.0 if x["outcome"] > 0 else 0.0 for x in
                 (ev2 for ev2 in events
                  if (ev2["date"] <= DISCOVERY_END) == (split == "discovery"))])), 4)
            out["lift"] = round(out["hit"] - out["base"], 4)
            out["ci_lift"] = block_ci(hits, out["base"])
        return out, hits

    results = {"attribution_id": ATTR, "n_events": len(events),
               "protocol": "design/PROTOCOL_V2_LORENTZIAN_20260920_glm.md",
               "universe": len(store), "stride": stride, "arms": {}}
    for name, rows in per_arm.items():
        disc, disc_hits = block_verdict(rows, "discovery")
        val, val_hits = block_verdict(rows, "validation")
        disc_v = "APPROVED" if (disc.get("ci_lift") and disc["ci_lift"][0] > 0) else "INSUFFICIENT"
        if disc_v != "APPROVED":
            final = "INSUFFICIENT (discovery not approved)"
        elif not val.get("ci_lift"):
            final = "INSUFFICIENT (validation floor)"
        elif val["ci_lift"][0] > 0 and val["n"] >= FLOOR_VAL:
            final = "APPROVED"
        else:
            final = "INSUFFICIENT (failed validation replication)"
        results["arms"][name] = {
            "discovery": disc, "validation": val, "final": final,
            "by_horizon": {
                str(H): {
                    "disc": block_verdict([(e, p) for e, p in rows
                                           if e["H"] == H], "discovery")[0],
                    "val": block_verdict([(e, p) for e, p in rows
                                          if e["H"] == H], "validation")[0],
                } for H in HORIZONS}}

    OUT.write_text(json.dumps(results, indent=1, ensure_ascii=False, default=str)
                   + "\n", encoding="utf-8")
    for name, arm in results["arms"].items():
        print(f"  {name}: disc={arm['discovery'].get('lift')} "
              f"val={arm['validation'].get('lift')} -> {arm['final']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
