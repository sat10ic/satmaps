# tools/v05_feature_readiness.py - V05 clause 4: the per-feature readiness report.
#
# Streams the frozen snapshot store column-by-column and measures, per FEATURE, the usable
# history: sessions carrying the field, non-null coverage over the stored universe, and the
# first/last session where the field exists. Features below the sufficiency floor are
# reported as INSUFFICIENT - they stay unavailable and are never imputed (V00E contract).
#
#   py tools/v05_feature_readiness.py
#
# Emits design/data/feature_readiness.json (sorted, timestamp-free, deterministic).
import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SNAP_DIR = os.path.join(ROOT, "history", "snapshots")
MANIFEST = os.path.join(ROOT, "design", "data", "replay_manifest.json")
OUT = os.path.join(ROOT, "design", "data", "feature_readiness.json")
ATTR = "attr-satmaps-v05-feature-readiness-20260920-110"

# the analytic features the desk scores on; identity columns are carried separately
FEATURES = ["px", "c1", "rs20_pp", "rs63_pp", "rs20_pctile", "rs63_pctile", "accel5",
            "rvol20", "adtv_cr", "adr20", "atrp20", "above20", "above50", "above200",
            "dist_hi", "base_hi", "base_lo", "hist_sessions", "setups"]
SUFFICIENT_SESSIONS = 21  # the standing sufficiency floor (young-base rule)


def main():
    manifest = json.loads(open(MANIFEST, encoding="utf-8").read())
    files = [s["file"] for s in manifest["sessions"]]
    feats = {f: {"sessions": 0, "non_null_rows": 0, "rows_seen": 0, "first": None, "last": None} for f in FEATURES}

    feats = {f: {"sessions": 0, "non_null_rows": 0, "rows_seen": 0,
                 "first": None, "last": None} for f in FEATURES}
    for rel in files:
        p = os.path.join(ROOT, rel)
        df = pd.read_parquet(p)
        session = str(df["session"].iloc[0])
        for f in FEATURES:
            if f not in df.columns:
                continue
            col = df[f]
            non_null = int(col.notna().sum())
            if non_null == 0:
                continue
            feats[f]["sessions"] += 1
            feats[f]["non_null_rows"] += non_null
            feats[f]["rows_seen"] += int(len(df))
            if feats[f]["first"] is None:
                feats[f]["first"] = session
            feats[f]["last"] = session

    report = {
        "attribution_id": ATTR,
        "report_id": "satmaps.feature-readiness",
        "report_version": "1.0.0",
        "sufficiency_floor_sessions": SUFFICIENT_SESSIONS,
        "features": [],
    }
    for f in sorted(feats):
        d = feats[f]
        coverage = round(d["non_null_rows"] / d["rows_seen"] * 100, 1) if d["rows_seen"] else 0.0
        sufficient = d["sessions"] >= SUFFICIENT_SESSIONS and coverage >= 50.0
        report["features"].append({
            "feature": f,
            "sessions_with_data": d["sessions"],
            "coverage_pct": coverage,
            "first_session": d["first"],
            "last_session": d["last"],
            "sufficient": sufficient,
            "state": "available" if sufficient else "insufficient",
        })
    insuff = [x["feature"] for x in report["features"] if not x["sufficient"]]
    report["insufficient_features"] = insuff
    report["note"] = ("Insufficient features stay unavailable and are never imputed "
                      "(V00E honest-state contract).")

    with open(OUT, "w", encoding="utf-8") as f:
        f.write(json.dumps(report, indent=1, ensure_ascii=False) + "\n")

    print(ATTR)
    for x in report["features"]:
        print(f"  {x['feature']:<16} sessions={x['sessions_with_data']:>3}  coverage={x['coverage_pct']:>5}%  "
              f"{'AVAILABLE' if x['sufficient'] else 'INSUFFICIENT'}")
    print("  insufficient:", insuff or "none")


if __name__ == "__main__":
    raise SystemExit(main())
