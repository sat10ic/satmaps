#!/usr/bin/env python3
"""Freeze the COMBO_FORWARD_LANE model once (22 Nov 2026): edge hunt O2's classifier, settings and seed, trained on every row of O2's own grid in the
joined store (60-session outcome complete), no year held out. Registration: design/COMBO_FORWARD_LANE_PREREG_2026-11-22.md.
Rows come from runner_model_core.training_rows (tested equal to edge_hunt_o.py's block); before fitting, the rows are checked against
design/data/edge_hunt_o2.json's _meta (rows, evenings, runners and fell-first in 100), so the model sees exactly O2's rows.
Needs scikit-learn and joblib. Heavy: loads the 2020-04-01..2026-11-20 window of the joined store (the store ends 2026-11-17).
Rebuild, bit for bit, from SatMaps/:
  OMP_NUM_THREADS=2 BHAV=<joined 2010-2026 store> EDGE_LONG_CACHE=<cache> python3 web/tools/freeze_runner_model.py [--out-dir DIR] [--o2-check FILE] [--dump-evening YYYY-MM-DD FILE.npz]
Writes web/tools/models/runner_model_o2_v1.joblib and runner_model_o2_v1.json (or into --out-dir).
--o2-check FILE: also refits O2's four yearly models and writes its per-evening runner counts and their spread to FILE (a check, not part of the model).
--dump-evening: saves the store's measures for one evening (to compare loaders)."""
import hashlib, json, os, sys, warnings
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "tools" / "research")); warnings.simplefilter("ignore")
NAME = "runner_model_o2_v1"; O2 = ROOT / "design" / "data" / "edge_hunt_o2.json"


def md5(p): return hashlib.md5(Path(p).read_bytes()).hexdigest()


def main(argv):
    out_dir = Path(argv[argv.index("--out-dir") + 1]) if "--out-dir" in argv else H / "models"
    os.environ["STALK_SINCE"] = "2020-04-01"; os.environ["STALK_UNTIL"] = "2026-11-20"          # edge_hunt_o.py's window, exactly
    import panel_ca, runner_model_core as R, sklearn, joblib
    from sklearn.ensemble import HistGradientBoostingClassifier
    P = panel_ca.load_panel(); dates = [str(d) for d in P.dates]
    X, Y, FELL, TT = R.training_rows(P); o2 = json.loads(O2.read_text(encoding="utf-8"))["_meta"]
    got = {"rows": int(len(Y)), "evenings": int(len(set(TT.tolist()))), "runners_per_100_all_rows": round(100 * float(Y.mean()), 2), "fell_first_per_100_all_rows": round(100 * float(FELL.mean()), 2)}
    want = {k: o2[k] for k in got}; print("rows:", got, "O2:", want)
    if got != want or o2["store"] != f"{dates[0]} .. {dates[-1]}": raise SystemExit("the rows differ from edge hunt O2's: no model written")
    if "--dump-evening" in argv:
        i = argv.index("--dump-evening"); t = dates.index(argv[i + 1]); M, u = R.measures(P, t); np.savez(argv[i + 2], M=M, u=u, syms=np.array([str(s) for s in P.syms]), date=dates[t])
    if "--o2-check" in argv: o2_check(P, X, Y, TT, dates, Path(argv[argv.index("--o2-check") + 1]))
    model = HistGradientBoostingClassifier(**R.MODEL_PARAMS).fit(X, Y)
    out_dir.mkdir(parents=True, exist_ok=True); mf = out_dir / f"{NAME}.joblib"; joblib.dump(model, mf)
    last_t = int(TT.max()); probe = model.predict_proba(X[TT == last_t])[:, 1]
    side = {"model": f"web/tools/models/{NAME}.joblib", "built_by": "web/tools/freeze_runner_model.py", "registration": "design/COMBO_FORWARD_LANE_PREREG_2026-11-22.md",
            "registration_md5": md5(ROOT / "design" / "COMBO_FORWARD_LANE_PREREG_2026-11-22.md"), "joblib_md5": md5(mf), "core_md5": md5(H / "runner_model_core.py"),
            "classifier": "sklearn.ensemble.HistGradientBoostingClassifier", "params": R.MODEL_PARAMS, "iterations_used": int(model.n_iter_), "target": "own-unit runner: a close +6 usual daily moves above the next open before a close -3 below it, within 60 sessions",
            "store": f"{dates[0]} .. {dates[-1]} ({P.T} sessions; STALK_SINCE=2020-04-01, STALK_UNTIL=2026-11-20; the joined store ends {dates[-1]})", "fund_mask": R.context(P)["fund_source"],
            "training_rows": got["rows"], "training_evenings": got["evenings"], "first_training_evening": dates[int(TT.min())], "last_training_evening": dates[last_t],
            "last_training_evening_outcome_ends": dates[last_t + R.LONG], "runners_per_100_training_rows": got["runners_per_100_all_rows"], "fell_first_per_100_training_rows": got["fell_first_per_100_all_rows"],
            "rows_equal_edge_hunt_o2": True, "features": R.FEATS, "versions": {"sklearn": sklearn.__version__, "joblib": joblib.__version__, "numpy": np.__version__, "python": sys.version.split()[0]},
            "omp_num_threads": os.environ.get("OMP_NUM_THREADS"), "probe": {"evening": dates[last_t], "rows": int(probe.size), "mean_score": float(probe.mean()), "first_10_scores": [float(x) for x in probe[:10]]},
            "rebuild": "OMP_NUM_THREADS=2 BHAV=<joined 2010-2026 store> EDGE_LONG_CACHE=<cache> python3 web/tools/freeze_runner_model.py --out-dir <dir>; compare joblib_md5 (or the probe scores to 1e-9)"}
    (out_dir / f"{NAME}.json").write_text(json.dumps(side, indent=1) + "\n", encoding="utf-8"); print(json.dumps(side, indent=1))


def o2_check(P, X, Y, TT, dates, out):
    """edge_hunt_o.py's yearly fits (train on evenings whose outcome ends before the year, test on the year) and its per-evening top-20 runner counts,
    re-derived from these rows; gives the per-evening spread of (model minus the slow list) the registration's 283 was estimated from"""
    import runner_model_core as R
    from sklearn.ensemble import HistGradientBoostingClassifier
    fi = {k: i for i, k in enumerate(R.FEATS)}; YR = np.array([int(dates[t + 1][:4]) for t in TT]); rows = []; years = {}
    for yr in ("2023", "2024", "2025", "2026"):
        first = next(i for i, d in enumerate(dates) if d[:4] == yr); te = YR == int(yr); tr = TT + R.LONG + 1 < first
        sc = HistGradientBoostingClassifier(**R.MODEL_PARAMS).fit(X[tr], Y[tr]).predict_proba(X[te])[:, 1]; tt = TT[te]; yy = Y[te]; ryr = X[te][:, fi["rkyear"]]; yrows = []
        for t in sorted(set(tt.tolist())):
            m = np.nonzero(tt == t)[0]; pick = lambda v: m[np.argsort(-np.nan_to_num(v[m], nan=-1e9))[:20]]
            yrows.append({"evening": dates[t], "model_runners_of_20": int(yy[pick(sc)].sum()), "plain_runners_of_20": int(yy[pick(ryr)].sum())})
        years[yr] = {"evenings": len(yrows), "model_per_100": round(5 * float(np.mean([r["model_runners_of_20"] for r in yrows])), 1), "plain_per_100": round(5 * float(np.mean([r["plain_runners_of_20"] for r in yrows])), 1)}; rows += yrows
    d = np.array([r["model_runners_of_20"] - r["plain_runners_of_20"] for r in rows], float); n = d.size
    rng = np.random.default_rng(R.SEED); idx = rng.integers(0, n, (2000, n)); bs = d[idx].mean(1) * 5
    from statistics import NormalDist
    z = NormalDist().inv_cdf(0.95) + NormalDist().inv_cdf(0.80); sd100 = 5 * float(d.std(ddof=1)); lead = 5 * float(d.mean())
    lag1 = float(np.corrcoef(d[:-1], d[1:])[0, 1])
    res = {"evenings": n, "years": years, "lead_per_100": round(lead, 2), "range90": [round(float(np.percentile(bs, 5)), 2), round(float(np.percentile(bs, 95)), 2)],
           "sd_per_20": round(float(d.std(ddof=1)), 3), "sd_per_100": round(sd100, 2), "lag1_autocorrelation_across_evenings": round(lag1, 3),
           "evenings_for_80pct_at_lead_2.76": round((z * sd100 / 2.76) ** 2, 1), "registration_used": {"sd_per_100": 18.66, "evenings": 283}, "per_evening": rows}
    out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8"); print("o2 check:", {k: v for k, v in res.items() if k != "per_evening"})


if __name__ == "__main__":
    main(sys.argv[1:])
