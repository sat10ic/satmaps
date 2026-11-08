# tools/family_rule_study.py - clear the family-rule "declared, uncalibrated" tag with evidence.
# Attribution-ID: attr-satmaps-family-study-20260921-206
#
#   "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/family_rule_study.py
#
# Predeclared criteria: design/PROTOCOL_FAMILY_RULE_20260921.md (fixed before this run).
# Conditions ported from build_rts_data.py (family rule) + build_theme_matrix.py (rvol20, rs63_pp,
# rs_accel_5d). Declared deviations in the protocol: young approximation, IPO_SETUP disjunct
# absent, dist_hi proxied by the trailing-60-session high. Deterministic; no imputation.
import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
KOREANGUY = ROOT.parent
OUT = ROOT / "design" / "data" / "family_rule_study.json"
ATTR = "attr-satmaps-family-study-20260921-206"
BHAV_GLOB = str(KOREANGUY / "data/bhavcopy" / "sec_bhavdata_full_*.csv")
START, END = "2024-01-01", "2026-08-25"
FLOOR = 30


def main():
    con = duckdb.connect()
    print("reading bhavcopy EQ >= 2022-06-01 ...")
    df = con.sql(f"""
        select trim(symbol) as sym, strptime(trim(date1), '%d-%b-%Y')::DATE as dt,
               try_cast(close_price as double) as c, try_cast(high_price as double) as h,
               try_cast(low_price as double) as low, try_cast(ttl_trd_qnty as double) as v
        from read_csv('{BHAV_GLOB}', header=true, normalize_names=true, union_by_name=true, files_to_sniff=-1)
        where trim(series)='EQ' and strptime(trim(date1), '%d-%b-%Y')::DATE >= DATE '2022-06-01'
    """).df()
    print("rows:", len(df))
    df = df.dropna(subset=["c"]).sort_values(["sym", "dt"]).reset_index(drop=True)
    g = df.groupby("sym", sort=False)
    df["sess"] = g.cumcount()
    first_seen = g["dt"].transform("min")
    df["young"] = (df["sess"] < 253) & (first_seen > pd.Timestamp("2022-06-30"))
    df["sma200"] = g["c"].transform(lambda s: s.rolling(200, min_periods=200).mean())
    df["above200"] = df["c"] > df["sma200"]
    m20 = g["v"].transform(lambda s: s.rolling(20, min_periods=20).mean())
    df["rvol20"] = df["v"] / m20
    df["rs63"] = (df["c"] / g["c"].shift(63) - 1.0) * 100.0
    df["c21"] = (df["c"] / g["c"].shift(21) - 1.0) * 100.0
    df["p_c20"] = (g["c"].shift(5) / g["c"].shift(25) - 1.0) * 100.0
    df["accel5"] = df["c21"] - df["p_c20"]
    df["hi60"] = g["h"].transform(lambda s: s.rolling(60, min_periods=20).max())
    df["dist_hi"] = (df["c"] / df["hi60"] - 1.0) * 100.0
    df["fwd3"] = (g["c"].shift(-3) / df["c"] - 1.0) * 100.0
    df["fwd10"] = (g["c"].shift(-10) / df["c"] - 1.0) * 100.0

    med = df.dropna(subset=["rs63"]).groupby("dt")["rs63"].transform("median")
    df["rs63_pp"] = df["rs63"] - med
    df["rs63_pct"] = df.dropna(subset=["rs63_pp"]).groupby("dt")["rs63_pp"].rank(pct=True) * 100.0

    w = df[(df["dt"] >= START) & (df["dt"] <= END)].copy()
    w["fresh"] = ((w["young"].fillna(False)) | (w["accel5"] > 0)) & (w["rvol20"] >= 1.2)
    w["proven"] = (w["above200"] == True) & (w["rs63_pct"] >= 90) & w["dist_hi"].between(-15, -10)
    print("window rows:", len(w), "| fresh:", int(w["fresh"].sum()), "| proven:", int(w["proven"].sum()))

    def arm(mask):
        out = {}
        for h, col in ((3, "fwd3"), (10, "fwd10")):
            xs = w.loc[mask, col].dropna()
            if len(xs):
                out[f"+{h}d"] = {"n": int(len(xs)), "win_rate": round(float((xs > 0).mean() * 100), 1),
                                 "mean": round(float(xs.mean()), 2), "median": round(float(xs.median()), 2)}
        return out

    arms = {"baseline": arm(w["fwd3"].notna()),
            "fresh": arm(w["fresh"]), "fresh_complement": arm(~w["fresh"]),
            "proven": arm(w["proven"]), "proven_complement": arm(~w["proven"]),
            "union": arm(w["fresh"] | w["proven"]), "neither": arm(~(w["fresh"] | w["proven"])),
            "cond_rvol20>=1.2": arm(w["rvol20"] >= 1.2),
            "cond_above200": arm(w["above200"] == True),
            "cond_rs63_pct>=90": arm(w["rs63_pct"] >= 90),
            "cond_dist_hi_-15_-10": arm(w["dist_hi"].between(-15, -10)),
            "cond_accel5>0": arm(w["accel5"] > 0),
            "cond_young": arm(w["young"] == True)}

    def carries(name):
        a, b = arms.get(name), arms.get("baseline")
        if not a or not b or "+3d" not in a or "+10d" not in a:
            return None
        if a["+3d"]["n"] < FLOOR or a["+10d"]["n"] < FLOOR:
            return False
        return (a["+3d"]["win_rate"] > b["+3d"]["win_rate"] and a["+10d"]["win_rate"] > b["+10d"]["win_rate"]
                and a["+3d"]["mean"] > b["+3d"]["mean"] and a["+10d"]["mean"] > b["+10d"]["mean"])

    out = {"attribution_id": ATTR, "generated_by": "tools/family_rule_study.py",
           "protocol": "design/PROTOCOL_FAMILY_RULE_20260921.md",
           "population": {"window_rows": int(len(w)),
                          "deviations": ["young approximation (first appearance > 2022-06-30)",
                                         "IPO_SETUP disjunct absent (not replicable)",
                                         "dist_hi proxied by trailing-60-session high"]},
           "floor": FLOOR, "arms": arms,
           "carries_signal": {"fresh": carries("fresh"), "proven": carries("proven"),
                              "union": carries("union")}}
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print("=" * 78)
    for k in ("baseline", "fresh", "proven", "union", "neither"):
        print(k, "| +3d:", json.dumps(arms[k].get("+3d")), "| +10d:", json.dumps(arms[k].get("+10d")))
    print("carries:", out["carries_signal"])
    print("wrote", OUT)


if __name__ == "__main__":
    main()
