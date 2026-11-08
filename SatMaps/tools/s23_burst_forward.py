#!/usr/bin/env python
"""tools/s23_burst_forward.py -- build-graph node S-23, "G2/G3 -- burst
forward-return validation".

WHAT THIS DOES (per the node acceptance + handoff sec.S23)
----------------------------------------------------------
Reconstructs the group-burst rows the LIVE builder computes with the actual
`compute_group_burst()` function (lifted verbatim from build_theme_matrix.py,
never re-implemented for the study arm) over the 16y panel, then measures the
burst family's forward outcomes on the corrected engine's own recorded columns:

  * forward 5 / 10 / 20 / 21-session returns (percent, close-to-close within the
    member's own panel series -- the house convention of tools/build_history_panel.py)
  * adverse excursion = mae21 (max adverse excursion over the next 21 rows)
  * eligible / missing / censored denominators per horizon (incomplete horizon is
    never treated as zero -- it is excluded and counted)
  * era-aware: discovery (<2020) vs validation sub-eras 2020-2022 / 2023-2026
  * multiplicity-aware: BH q=0.10 across sub-industries, bootstrap-p route and
    normal-approx route side by side (S-19 pattern), family-definition sensitivity
  * contradictions vs the engine audit are RECORDED, never smoothed.

STATE (read, quoted; nothing invented)
--------------------------------------
- design/AUTONOMOUS_DECISIONS_2026-09-29.md DEC-079: corrected engine frozen
  (S-18..S-21 composite); gates v1; ENGINE NOT SAFE; no promotion.
- design/RECEIPT_S21_FREEZE_VALIDATION_2026-10-04.md: frozen inputs; one
  untouched validation pass; keep rule ciLo_val>0 & n_val>=250 (Lab rule).
- design/RECEIPT_S22_HARNESS_RERUNS_2026-10-04.md: harness state; seed
  sensitivity 72-74; sticky-breaker OPEN.
- design/ENGINE_CORE_AUDIT_2026-09-27.md F6 (multiplicity, 532 cells, ~26.6
  expected false KEEPs), F10 (no forward test existed), F11 (BZ included),
  F12 (seed dependence), F7 (unadjusted prices) -- contexts this study honours.
- design/DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md: compute_group_burst is
  observational; "Do not label it predictive until forward tests exist".
- S-20 rules (CA quarantine / circuit roll / BZ exclusion) NOT applied (frozen
  state, S-21 gates 6-7) -- same convention as S-22.

READ-ONLY LANE. No builds, no promotion, no spec_loop --record. config/gates.json,
tools/trade_sim.py, tools/build_edge_table_v2.py, history/ parquets and all
EDGE_TABLE_V2_* artifacts are read-only here; build_theme_matrix.py is READ and
its function LIFTED but never executed as a builder and never modified.

PARAMETERS (each traced; none invented)
---------------------------------------
- burst trigger: build_theme_matrix.py compute_group_burst (lifted): burst_n >=
  max(3, ceil(n_all*0.25)) [n_all>=6] and (thrust_n >= 2 or frac_up5 >= 0.25);
  firing member rvol20 >= 3.0; thrust = rvol20>=2.0 and c >= max(4.0, 1.5*adr20);
  eligible_n = members with adtvCr >= 2.0 (builder :9712).
- eras: VAL_START 2020-01-01, sub-eras 2020-2022 / 2023+ (S-19 / audit sec.7).
- bootstrap: 2000 draws, seed 42, 90% two-sided (5/95 pct), p floored 1/2000,
  calendar-month blocks (S-19 conventions).
- keep rule: ciLo_val > 0 AND n_val >= 250 (S-21/S-22 Lab keep rule).
- BH q=0.10 across collapsed findings (audit fix 3 / S-19).

Run (project interpreter):
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s23_burst_forward.py
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import re
import sys
import time

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PANEL = os.path.join(ROOT, "history", "panel_16y.parquet")
THEME_BUILDER = os.path.join(ROOT, "build_theme_matrix.py")
GATES = os.path.join(ROOT, "config", "gates.json")
TRADE_SIM = os.path.join(ROOT, "tools", "trade_sim.py")
WORKBOOK = "C:/Users/satta/Downloads/Screener - Industry mapping.xlsx"
SCREENER = "C:/Users/satta/Downloads/Tradetm/screener_data"
OUT_JSON = os.path.join(ROOT, "design", "data", "S23_BURST_FORWARD_RETURNS_2026-10-04.json")

ATTRIBUTION_ID = "attr-satmaps-s23-burst-forward-20261004-sub01"
VAL_START = "2020-01-01"
SUB1 = ("2020-01-01", "2022-12-31")
SUB2 = ("2023-01-01", "9999-12-31")
N_BOOTSTRAP = 2000
SEED = 42
CONF_LEVEL = 0.90
CI_LO_PCT = (1.0 - CONF_LEVEL) / 2.0 * 100.0
CI_HI_PCT = 100.0 - CI_LO_PCT
P_FLOOR = 1.0 / N_BOOTSTRAP
Q_LEVEL = 0.10
MIN_EPISODES = 250  # Lab keep rule n (S-21/S-22)
HORIZONS = (5, 10, 20, 21)
ADTV_FLOOR_CR = 2.0          # build_theme_matrix.py:9712
RVOL_FIRE = 3.0              # build_theme_matrix.py:5591
UNMAPPED = "(unmapped)"


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ─────────────────────────── compute_group_burst (lifted) ────────────────────
def lift_group_burst():
    """Lift the ACTUAL compute_group_burst from build_theme_matrix.py (the same
    pattern as the repo's own _sb_test_burst.py). The builder is never executed."""
    src = open(THEME_BUILDER, "r", encoding="utf-8").read()
    i = src.index("def compute_group_burst")
    j = src.index("# ---------------------------------------------------------------------------\n# V1 trade-plan engine")
    ns = {"math": math}
    exec(src[i:j], ns)  # noqa: S102 -- deliberate, read-only lift
    return ns["compute_group_burst"]


# ─────────────────────────── membership (builder-equivalent) ─────────────────
def norm_ws(text) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def resolve_tree_meta(tree: dict, label: str):
    if not label:
        return "", {}
    meta = tree.get(label)
    if meta is not None:
        return label, meta
    norm = norm_ws(label)
    if not norm:
        return "", {}
    for key, value in tree.items():
        if norm_ws(key) == norm:
            return key, value
    return "", {}


def load_membership() -> tuple[dict, dict]:
    """Replicate build_theme_matrix.symbol_labels() + hierarchy() (GATEA fill
    files are absent in this checkout -- recorded, not fabricated)."""
    tree = {}
    src = os.path.join(SCREENER, "screener_industries.json")
    for row in json.loads(open(src, encoding="utf-8").read()):
        sub = str(row.get("sub_industry") or "").strip()
        if not sub:
            continue
        tree[sub] = {"sector": str(row.get("sector") or "").strip(),
                     "group": str(row.get("industry_group") or "").strip(),
                     "industry": str(row.get("industry") or "").strip()}
    labels: dict[str, str] = {}
    sheet = pd.ExcelFile(WORKBOOK).parse("screener_symbols")
    cols = [c for c in sheet.columns if str(c).startswith("Unnamed")]
    for _, row in sheet.iterrows():
        label = re.sub(r"\s*Companies$", "", re.sub(r"[^\x00-\x7F]+", "", str(row.get("Industry", "")).strip()))
        if not label:
            continue
        for value in row[cols]:
            if isinstance(value, str) and value.strip():
                labels[value.strip().upper()] = label
    sym_sub: dict[str, str] = {}
    for sym, label in labels.items():
        if not label or label == UNMAPPED:
            continue
        canon, _meta = resolve_tree_meta(tree, label)
        sym_sub[sym] = canon or label
    return sym_sub, tree


# ─────────────────────────── statistics helpers ──────────────────────────────
def block_bootstrap(values_by_month: dict, seed: int) -> dict:
    months = sorted(values_by_month)
    sums = np.array([float(np.sum(values_by_month[m])) for m in months])
    cnts = np.array([float(len(values_by_month[m])) for m in months])
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(months), size=(N_BOOTSTRAP, len(months)))
    draws = sums[idx].sum(axis=1) / cnts[idx].sum(axis=1)
    lo, hi = np.percentile(draws, [CI_LO_PCT, CI_HI_PCT])
    p = max(P_FLOOR, float(np.mean(draws <= 0.0)))
    return {"ciLo": round(float(lo), 4), "ciHi": round(float(hi), 4),
            "p_one_sided": round(p, 6), "n_boot": N_BOOTSTRAP, "seed": seed,
            "n_months": len(months)}


def block_se(values_by_month: dict) -> float:
    """Clustered (month-block) SE of the mean: Var(mu) ~ sum_m (S_m - n_m*mu)^2 / N^2."""
    months = sorted(values_by_month)
    S = np.array([float(np.sum(values_by_month[m])) for m in months])
    n = np.array([float(len(values_by_month[m])) for m in months])
    N = n.sum()
    mu = S.sum() / N
    var = float(np.sum((S - n * mu) ** 2)) / (N * N)
    return math.sqrt(var)


def normal_p(values_by_month: dict) -> float:
    se = block_se(values_by_month)
    if not (se > 0):
        return 1.0
    N = sum(len(v) for v in values_by_month.values())
    mu = sum(float(np.sum(v)) for v in values_by_month.values()) / N
    z = mu / se
    p = 0.5 * (1.0 - math.erf(z / math.sqrt(2.0)))
    return max(P_FLOOR, p)


def bh_survivors(pvals: list[float], q: float) -> tuple[int, list[float]]:
    m = len(pvals)
    if m == 0:
        return 0, []
    order = sorted(range(m), key=lambda i: pvals[i])
    qv = [0.0] * m
    prev = 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        val = pvals[i] * m / rank
        prev = min(prev, val)
        qv[i] = prev
    return sum(1 for v in qv if v <= q), [round(v, 6) for v in qv]


def era_of(dstr: str) -> str:
    if dstr < VAL_START:
        return "discovery"
    if SUB1[0] <= dstr <= SUB1[1]:
        return "val_2020_2022"
    return "val_2023_2026"


def r4(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 4)


def main() -> int:
    t0 = time.time()
    ap = argparse.ArgumentParser()
    ap.add_argument("--panel", default=PANEL)
    ap.add_argument("--out", default=OUT_JSON)
    ap.add_argument("--limit-sessions", type=int, default=0, help="debug: first N sessions only")
    args = ap.parse_args()

    f_burst = lift_group_burst()
    sym_sub, _tree = load_membership()
    print(f"[s23] lifted compute_group_burst; membership mapped symbols: {len(sym_sub)}")

    cols = ["date", "sym", "series", "c", "prev_close", "rvol20", "adr20_pct",
            "adtv20_inr", "fwd5", "fwd10", "fwd21", "mae21"]
    df = pq.read_table(args.panel, columns=cols).to_pandas()
    df["date_s"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
    if args.limit_sessions:
        keep = sorted(df["date_s"].unique())[: args.limit_sessions]
        df = df[df["date_s"].isin(keep)].copy()
    print(f"[s23] panel rows: {len(df)}")

    mono = df.groupby("sym", sort=False)["date"].is_monotonic_increasing.all()
    if not bool(mono):
        df = df.sort_values(["sym", "date"], kind="stable").reset_index(drop=True)
        print("[s23] NOTE: panel was not sym-monotonic; sorted (recorded).")

    # member fields (builder-equivalent, causal as-of t)
    prev = df["prev_close"].to_numpy(dtype=float)
    close = df["c"].to_numpy(dtype=float)
    rv = df["rvol20"].to_numpy(dtype=float)
    adr = df["adr20_pct"].to_numpy(dtype=float)
    adtv = df["adtv20_inr"].to_numpy(dtype=float)
    with np.errstate(invalid="ignore", divide="ignore"):
        cp = np.where((prev > 0) & np.isfinite(close),
                      np.round(100.0 * (close / prev - 1.0), 2), 0.0)
    adr_f = np.where(np.isfinite(adr) & (adr != 0.0), adr, 2.5)
    thrust = (rv >= 2.0) & (cp >= np.maximum(4.0, 1.5 * adr_f))
    thrust = np.where(np.isfinite(rv), thrust, False)

    # within-symbol row position (causal censoring accounting)
    pos_in_sym = df.groupby("sym", sort=False).cumcount().to_numpy()
    size_sym = df.groupby("sym", sort=False)["sym"].transform("size").to_numpy()
    rows_after = size_sym - 1 - pos_in_sym

    # fwd20 computed the house way (build_history_panel.py:987): 100*(c[t+20]/c[t]-1)
    cser = df.groupby("sym", sort=False)["c"]
    fwd20 = (100.0 * (cser.shift(-20) / df["c"] - 1.0)).to_numpy(dtype=float)

    # engine cross-check: my fwd20 vs nothing (house has fwd21 only); check fwd5/10 against panel
    fwd5 = df["fwd5"].to_numpy(dtype=float)
    fwd10 = df["fwd10"].to_numpy(dtype=float)
    fwd21 = df["fwd21"].to_numpy(dtype=float)
    mae21 = df["mae21"].to_numpy(dtype=float)
    fx = {}
    for k, panel_col in ((5, fwd5), (10, fwd10)):
        mine = (100.0 * (cser.shift(-k) / df["c"] - 1.0)).to_numpy(dtype=float)
        both = np.isfinite(mine) & np.isfinite(panel_col)
        dif = np.abs(mine[both] - panel_col[both])
        fx[f"fwd{k}_engine_vs_panel"] = {
            "both_finite": int(both.sum()),
            "max_abs_diff_pct_points": round(float(dif.max()), 8) if len(dif) else None,
            "mismatches_gt_1e-6": int((dif > 1e-6).sum()),
            "mismatches_gt_1e-2": int((dif > 1e-2).sum()),
            "note": "panel stores float32; float64 recompute vs stored fwd differs at float32 epsilon (max ~1e-3); mismatch tolerance 1e-2",
        }
    print(f"[s23] fwd cross-checks: {fx}")

    sub = df["sym"].map(sym_sub).fillna("").to_numpy()
    df["sub"] = sub
    mapped = sub != ""
    print(f"[s23] member rows mapped: {int(mapped.sum())} / {len(df)} "
          f"(unmapped symbols: {len(set(df.loc[~mapped, 'sym']))})")
    cov = {}
    for lo, hi, name in (("0000", "2019-12-31", "discovery"),
                         ("2020-01-01", "2022-12-31", "val_2020_2022"),
                         ("2023-01-01", "9999", "val_2023_2026")):
        w = (df["date_s"] >= lo) & (df["date_s"] <= hi)
        cov[name] = {"rows": int(w.sum()), "mapped_rows": int((w & mapped).sum()),
                     "mapped_pct": round(100.0 * float((w & mapped).sum()) / max(1, int(w.sum())), 1),
                     "symbols": int(df.loc[w, "sym"].nunique()),
                     "mapped_symbols": int(df.loc[w & mapped, "sym"].nunique())}
    print(f"[s23] membership coverage: {cov}")

    arr = {
        "rv": rv, "th": thrust, "cp": cp, "adtv": adtv, "sub": sub,
        "series": df["series"].to_numpy(), "rows_after": rows_after,
        "fwd5": fwd5, "fwd10": fwd10, "fwd20": fwd20, "fwd21": fwd21, "mae21": mae21,
        "date_s": df["date_s"].to_numpy(),
    }

    gb_raw = df[mapped].groupby(["date_s", "sub"], sort=False).indices
    mask_idx = np.flatnonzero(mapped)
    # .indices returns positions into the FILTERED frame; remap to df positions
    gb = {k: mask_idx[pos] for k, pos in gb_raw.items()}
    print(f"[s23] group-session combos: {len(gb)}")

    mism = {"burstN": 0, "thrustN": 0, "flowUpFrac": 0, "burstState": 0, "burstMinFire": 0}
    events = []
    event_pos = []
    combos = 0
    for (ds, sname), pos in gb.items():
        combos += 1
        rvp = arr["rv"][pos]
        thp = arr["th"][pos]
        cpp = arr["cp"][pos]
        items = [{"rvol20": (float(rvp[i]) if np.isfinite(rvp[i]) else None),
                  "thrust": bool(thp[i]), "c": float(cpp[i])}
                 for i in range(len(pos))]
        elig = int(np.sum((arr["adtv"][pos] / 1e7) >= ADTV_FLOOR_CR))
        res = f_burst(items, eligible_n=elig)

        n_all = len(pos)
        bn_v = int(np.sum(rvp >= RVOL_FIRE))
        tn_v = int(np.sum(thp))
        fu_v = float(np.sum(cpp >= 5.0) / len(cpp)) if len(cpp) else 0.0
        mf_v = max(3, int(math.ceil(n_all * 0.25))) if n_all >= 6 else None
        bs_v = bool(mf_v is not None and bn_v >= mf_v and (tn_v >= 2 or (len(cpp) and fu_v >= 0.25)))
        if res["burstN"] != bn_v:
            mism["burstN"] += 1
        if res["thrustN"] != tn_v:
            mism["thrustN"] += 1
        if abs(res["flowUpFrac"] - round(fu_v, 3)) > 1e-9:
            mism["flowUpFrac"] += 1
        if res["burstMinFire"] != mf_v:
            mism["burstMinFire"] += 1
        if (res["burstState"] == "BURST") != bs_v:
            mism["burstState"] += 1

        if res["burstState"] != "BURST":
            continue

        rec = {"date": ds, "sub": sname, "n_members": n_all, "n_eligible": elig,
               "burstN": res["burstN"], "thrustN": res["thrustN"],
               "flowUpFrac": res["flowUpFrac"], "burstMinFire": res["burstMinFire"],
               "bz_rows": int(np.sum(arr["series"][pos] == "BZ"))}
        fire = rvp >= RVOL_FIRE
        nobz = arr["series"][pos] != "BZ"
        for h, key in ((5, "fwd5"), (10, "fwd10"), (20, "fwd20"), (21, "fwd21")):
            F = arr[key][pos]
            fin = np.isfinite(F)
            cens = (~fin) & (arr["rows_after"][pos] < h)
            miss = (~fin) & ~cens
            rec[f"{key}_mean"] = r4(F[fin].mean()) if fin.any() else None
            rec[f"{key}_n"] = int(fin.sum())
            rec[f"{key}_censored"] = int(cens.sum())
            rec[f"{key}_missing"] = int(miss.sum())
        Fm = arr["mae21"][pos]
        finm = np.isfinite(Fm)
        censm = (~finm) & (arr["rows_after"][pos] < 21)
        rec["mae21_mean"] = r4(Fm[finm].mean()) if finm.any() else None
        rec["mae21_n"] = int(finm.sum())
        rec["mae21_censored"] = int(censm.sum())
        rec["mae21_missing"] = int((~finm & ~censm).sum())
        # firing-member arm
        F20f = arr["fwd20"][pos][fire]
        f20f = np.isfinite(F20f)
        rec["fwd20_fire_mean"] = r4(F20f[f20f].mean()) if f20f.any() else None
        rec["fwd20_fire_n"] = int(f20f.sum())
        Fmf = arr["mae21"][pos][fire]
        fmf = np.isfinite(Fmf)
        rec["mae21_fire_mean"] = r4(Fmf[fmf].mean()) if fmf.any() else None
        rec["mae21_fire_n"] = int(fmf.sum())
        # no-BZ arm
        F20n = arr["fwd20"][pos][nobz]
        f20n = np.isfinite(F20n)
        rec["fwd20_nobz_mean"] = r4(F20n[f20n].mean()) if f20n.any() else None
        rec["fwd20_nobz_n"] = int(f20n.sum())
        rec["n_nobz_members"] = int(nobz.sum())
        events.append(rec)
        event_pos.append(pos)

    print(f"[s23] combos={combos} events={len(events)} vectorized_crosscheck={mism} "
          f"elapsed={time.time()-t0:.1f}s")

    # ── same-session baseline (ablation, audit F10 context): the session's mapped
    #    members EXCLUDING the members of that session's burst groups. Per-event
    #    delta = event member mean - same-session baseline mean (paired ablation).
    ds_arr = df["date_s"].to_numpy()
    base_cols = {"fwd5": fwd5, "fwd10": fwd10, "fwd20": fwd20, "fwd21": fwd21, "mae21": mae21}
    sess_tot = {}
    for k, a in base_cols.items():
        s = pd.Series(np.where(mapped, a, np.nan))
        g = s.groupby(ds_arr)
        sess_tot[k] = (g.sum(min_count=1), g.count())
    session_excl = {}
    for rec, pos in zip(events, event_pos):
        session_excl.setdefault(rec["date"], []).append(pos)
    baseline = {}
    for dsk, poss in session_excl.items():
        upos = np.concatenate(poss)
        baseline[dsk] = {}
        for k, a in base_cols.items():
            ex = a[upos]
            exfin = np.isfinite(ex)
            bs = float(sess_tot[k][0].get(dsk, np.nan))
            bc = int(sess_tot[k][1].get(dsk, 0))
            base_sum = bs - float(np.sum(ex[exfin]))
            base_cnt = bc - int(exfin.sum())
            baseline[dsk][k] = (base_sum / base_cnt) if (base_cnt > 0 and np.isfinite(bs)) else None
    for rec in events:
        b = baseline.get(rec["date"], {})
        for k in ("fwd5", "fwd10", "fwd20", "fwd21", "mae21"):
            ev = rec.get(f"{k}_mean")
            bv = b.get(k)
            rec[f"{k}_delta"] = r4(ev - bv) if (ev is not None and bv is not None) else None
        rec["baseline_fwd20"] = r4(b.get("fwd20"))
        rec["baseline_n_members"] = int(sess_tot["fwd20"][1].get(rec["date"], 0))
    print(f"[s23] baselines computed for {len(baseline)} burst sessions")

    # ── aggregation ──────────────────────────────────────────────────────────
    def month_of(ds: str) -> str:
        return ds[:7]

    metrics = [("fwd5", "fwd5_mean"), ("fwd10", "fwd10_mean"), ("fwd20", "fwd20_mean"),
               ("fwd21", "fwd21_mean"), ("mae21", "mae21_mean")]
    arms = {"all_members": None, "firing_members": ("fwd20_fire_mean", "mae21_fire_mean"),
            "no_bz_members": ("fwd20_nobz_mean",),
            "delta_vs_same_session_baseline": ("fwd5_delta", "fwd10_delta", "fwd20_delta",
                                               "fwd21_delta", "mae21_delta")}

    pooled = {}
    for arm, keys in arms.items():
        pooled[arm] = {}
        metric_keys = [m[1] for m in metrics] if keys is None else list(keys)
        for mk in metric_keys:
            vals = [e[mk] for e in events if e.get(mk) is not None]
            if not vals:
                pooled[arm][mk] = None
                continue
            by_era = {}
            for era in ("discovery", "val_2020_2022", "val_2023_2026"):
                ev = [e[mk] for e in events if e.get(mk) is not None and era_of(e["date"]) == era]
                by_era[era] = {
                    "n_events": len(ev),
                    "mean": r4(np.mean(ev)) if ev else None,
                    "median": r4(np.median(ev)) if ev else None,
                }
            pooled[arm][mk] = by_era

    # bootstrap (all_members arm, and firing/no-bz fwd20) on validation pools
    boot = {}
    for arm, keys in arms.items():
        metric_keys = [m[1] for m in metrics] if keys is None else list(keys)
        boot[arm] = {}
        for mk in metric_keys:
            boot[arm][mk] = {}
            for scope, lo_d, hi_d in (("validation", VAL_START, "9999"),
                                      ("val_2020_2022", SUB1[0], SUB1[1]),
                                      ("val_2023_2026", SUB2[0], SUB2[1])):
                vb = {}
                for e in events:
                    if e.get(mk) is None:
                        continue
                    if lo_d <= e["date"] <= hi_d:
                        vb.setdefault(month_of(e["date"]), []).append(e[mk])
                boot[arm][mk][scope] = block_bootstrap(vb, SEED) if vb else None

    # seed sensitivity on the primary (validation pooled fwd20, all members)
    seed_scan = {}
    vb20 = {}
    for e in events:
        if e.get("fwd20_mean") is not None and e["date"] >= VAL_START:
            vb20.setdefault(month_of(e["date"]), []).append(e["fwd20_mean"])
    for sd in (7, 42, 20260926):
        seed_scan[sd] = block_bootstrap(vb20, sd) if vb20 else None

    # era consistency (all_members arm)
    era_consistency = {}
    for _, mk in metrics:
        d = pooled["all_members"][mk]
        if d is None:
            era_consistency[mk] = None
            continue
        dm = d["discovery"]["mean"]
        v1 = d["val_2020_2022"]["mean"]
        v2 = d["val_2023_2026"]["mean"]
        era_consistency[mk] = {
            "discovery_mean": dm, "val1_mean": v1, "val2_mean": v2,
            "all_three_positive": bool(dm is not None and v1 is not None and v2 is not None
                                       and dm > 0 and v1 > 0 and v2 > 0)}

    # multiplicity: per-sub-industry pooled validation fwd20
    per_group: dict[str, list[float]] = {}
    per_group_months: dict[str, dict] = {}
    group_events: dict[str, int] = {}
    for e in events:
        if e.get("fwd20_mean") is None or e["date"] < VAL_START:
            continue
        per_group.setdefault(e["sub"], []).append(e["fwd20_mean"])
        per_group_months.setdefault(e["sub"], {}).setdefault(month_of(e["date"]), []).append(e["fwd20_mean"])
        group_events[e["sub"]] = group_events.get(e["sub"], 0) + 1
    multiplicity = {"family": "sub-industries with >= min events in validation; metric = pooled event-mean fwd20",
                    "sensitivity": {}}
    for min_ev in (1, 10, 30):
        fam = [g for g, n in group_events.items() if n >= min_ev and len(per_group_months.get(g, {})) >= 2]
        p_boot = [block_bootstrap(per_group_months[g], SEED)["p_one_sided"] for g in fam]
        p_norm = [normal_p(per_group_months[g]) for g in fam]
        s_boot, _ = bh_survivors(p_boot, Q_LEVEL)
        s_norm, _ = bh_survivors(p_norm, Q_LEVEL)
        multiplicity["sensitivity"][f"min_events_{min_ev}"] = {
            "m": len(fam), "bh_q10_survivors_bootstrap": s_boot,
            "bh_q10_survivors_normal": s_norm,
            "expected_false_at_q10_if_independent": round(len(fam) * Q_LEVEL, 1),
        }
    # primary family = min_events 10 (recorded; sensitivity above shows the choice's effect)
    fam10 = [g for g, n in group_events.items() if n >= 10 and len(per_group_months.get(g, {})) >= 2]
    multiplicity["primary_family_min_events_10"] = {
        "m": len(fam10),
        "top_groups_by_mean": sorted(
            ({"sub": g, "n_events": group_events[g],
              "mean_fwd20": r4(float(np.mean(per_group[g])))} for g in fam10),
            key=lambda r: -(r["mean_fwd20"] or -1e9))[:10],
    }

    # keep rule (Lab): ciLo_val>0 and n_val>=250; n_val = validation events (primary)
    keep = {}
    keep_specs = [(mk, "all_members") for _, mk in metrics] + [("fwd20_delta", "delta_vs_same_session_baseline")]
    for mk, arm in keep_specs:
        b = boot[arm][mk]["validation"]
        n_val_events = pooled[arm][mk]["val_2020_2022"]["n_events"] + \
            pooled[arm][mk]["val_2023_2026"]["n_events"]
        base_key = mk.replace("_mean", "").replace("_delta", "")
        n_val_scored = sum(e.get(base_key + "_n", 0) or 0 for e in events
                           if e.get(mk) is not None and e["date"] >= VAL_START)
        pass_events = bool(b and b["ciLo"] > 0 and n_val_events >= MIN_EPISODES)
        pass_scored = bool(b and b["ciLo"] > 0 and n_val_scored >= MIN_EPISODES)
        keep[mk] = {"n_val_events": n_val_events, "n_val_scored_members": int(n_val_scored),
                    "ciLo_val": b["ciLo"] if b else None,
                    "mean_val": None,
                    "pass_rule_events": pass_events, "pass_rule_scored": pass_scored,
                    "era_consistency": (era_consistency.get(mk) or {}).get("all_three_positive")
                    if mk.endswith("_mean") else None}
    prim = keep["fwd20_mean"]
    dd = pooled["delta_vs_same_session_baseline"]["fwd20_delta"]
    db = boot["delta_vs_same_session_baseline"]["fwd20_delta"]["validation"]
    decision = {
        "rule": "ciLo_val>0 AND n_val>=250 (S-21/S-22 Lab keep rule); era consistency + BH recorded alongside",
        "primary_metric": "fwd20 (all burst-event members, equal weight)",
        "n_val_events": prim["n_val_events"], "n_val_scored_members": prim["n_val_scored_members"],
        "ciLo_val": prim["ciLo_val"],
        "era_consistency_all_three_positive": prim["era_consistency"],
        "ablation_same_session_delta_fwd20": {
            "disc_mean": dd["discovery"]["mean"], "val1_mean": dd["val_2020_2022"]["mean"],
            "val2_mean": dd["val_2023_2026"]["mean"],
            "ciLo_val": db["ciLo"] if db else None,
            "survives_same_session_baseline": bool(db and db["ciLo"] > 0)},
        "bh_q10_survivors_min_events_10_bootstrap": multiplicity["sensitivity"]["min_events_10"]["bh_q10_survivors_bootstrap"],
        "bh_q10_survivors_min_events_10_normal": multiplicity["sensitivity"]["min_events_10"]["bh_q10_survivors_normal"],
    }
    passed = bool(prim["pass_rule_events"] and prim["era_consistency"])
    decision["verdict"] = "PASS" if passed else "FAIL"
    if passed:
        decision["burstValidated_recommendation"] = (
            "keep-rule PASS on the pooled event mean; read with the ablation (same-session delta), "
            "multiplicity (BH survivors), membership-coverage and seed caveats; any burstValidated change "
            "remains an owner/orchestrator decision - NO promotion in this lane")
    else:
        decision["burstValidated_recommendation"] = (
            "retain burstValidated=false (failing evidence keeps false, per handoff sec.S23)")
    decision["burstValidated_state_now"] = "false (build_theme_matrix.py:9825, unchanged by this node)"

    # denominators totals
    denom = {}
    for key in ("fwd5", "fwd10", "fwd20", "fwd21", "mae21"):
        scored = sum(e.get(f"{key}_n", 0) or 0 for e in events)
        cens = sum(e.get(f"{key}_censored", 0) or 0 for e in events)
        miss = sum(e.get(f"{key}_missing", 0) or 0 for e in events)
        mem = sum(e["n_members"] for e in events)
        denom[key] = {"scored": int(scored), "censored_incomplete_horizon": int(cens),
                      "missing_data_gap": int(miss), "member_slots": int(mem),
                      "note": "incomplete horizon excluded and counted, never treated as zero"}

    out = {
        "attribution_id": ATTRIBUTION_ID,
        "node": "S-23 (G2/G3 - burst forward-return validation)",
        "generated": dt.datetime.now(dt.timezone.utc).isoformat(),
        "lane": "engine only; no builds; no promotion; no spec_loop --record",
        "engine_state": {
            "state": "corrected-v2 composite frozen (DEC-079): net_r_floored admission; S-19 era+BH overlay; S-20 rules tested NOT applied (frozen state)",
            "gates_json": "v1, sha256 " + sha256(GATES) + " (read-only)",
            "trade_sim": "sha256 " + sha256(TRADE_SIM) + " (read-only, not modified)",
            "panel": os.path.relpath(args.panel, ROOT).replace("\\", "/") + " sha256 " + sha256(args.panel),
        },
        "parameters": {
            "val_start": VAL_START, "sub_eras": [list(SUB1), list(SUB2)],
            "bootstrap": {"n": N_BOOTSTRAP, "seed": SEED, "ci_pct": [CI_LO_PCT, CI_HI_PCT], "p_floor": P_FLOOR, "blocks": "calendar month"},
            "keep_rule": {"ciLo_gt": 0, "n_min": MIN_EPISODES, "n_units": "validation burst events (member-count sensitivity recorded)"},
            "bh_q": Q_LEVEL, "adtv_floor_cr": ADTV_FLOOR_CR, "rvol_fire": RVOL_FIRE,
            "burst_fn": "build_theme_matrix.py compute_group_burst (lifted verbatim, not re-implemented)",
            "membership": "screener workbook 'screener_symbols' + screener_industries.json hierarchy; CURRENT membership, not point-in-time (S-24 scope)",
            "horizons": {"returns": [5, 10, 20, 21], "adverse_excursion": "mae21 (panel column; min low over next 21 rows vs close t)"},
        },
        "reconstruction": {
            "combos": combos, "events": len(events),
            "vectorized_crosscheck_mismatches": mism,
            "fwd_engine_vs_panel": fx,
            "mapped_symbols": len(sym_sub),
            "membership_coverage_by_era": cov,
            "membership_note": "CURRENT screener workbook membership (screener_symbols sheet + screener_industries.json hierarchy); GATEA fill files absent in this checkout; unmapped/delisted symbols excluded -> group sizes smaller than the live payload's; burst trigger scales with membership so the reconstruction is self-consistent, not identical to live counts.",
        },
        "events_by_era": {era: sum(1 for e in events if era_of(e["date"]) == era)
                          for era in ("discovery", "val_2020_2022", "val_2023_2026")},
        "pooled": pooled,
        "bootstrap": boot,
        "seed_scan_fwd20_validation": seed_scan,
        "era_consistency": era_consistency,
        "multiplicity": multiplicity,
        "keep_rule_decision": keep,
        "decision": decision,
        "denominators": denom,
        "audit_crosscheck": {
            "note": "the 2026-09-27 audit publishes NO burst forward-return numbers; its contexts are recorded beside this study's analogous measures - different families/units, never force-matched",
            "F6_multiplicity_cells": {"audit": {"BH q0.05 bootstrap": 18, "BH q0.10 bootstrap": 38, "BH q0.05 normal": 12, "Holm 0.05": 5, "expected_false_keeps": 26.6},
                                      "this_study": "see multiplicity (burst-event family; different unit of analysis)"},
            "F10": "this node IS the forward test the audit said did not exist (no replay/leakage/ablation prerequisite for burst)",
            "F11_bz": {"audit_filled_trades_bz": 38367,
                       "this_study_bz_member_rows_in_events": int(sum(e["bz_rows"] for e in events)),
                       "no_bz_arm": "see pooled.no_bz_members + bootstrap.no_bz_members"},
            "F7": "panel prices are unadjusted for corporate actions; forward returns/MAE inherit that (audit F7 stands, S-20 quarantine not applied)",
            "F12": "seed sensitivity of the keep test recorded in seed_scan_fwd20_validation",
        },
        "contradictions": [
            f"horizon wording: node says 5/10/20-session; repo tape records 5/10/21 (fwd21). Both fwd20 (house-style recompute) and fwd21 (panel column) are reported; neither is presented as the other.",
            f"vectorized recompute vs lifted compute_group_burst mismatches: {mism} (0 expected; non-zero would be a recorded contradiction).",
            "membership is CURRENT, not point-in-time; industry reclassification moves historical members (S-24 scope).",
            "burst events cluster in time (regime months); month-block CIs capture within-month clustering only (audit sec.6 dependence note).",
            "S-20 rules (CA quarantine / circuit roll / BZ exclusion) NOT applied - frozen state; results are what-if-free only in that sense.",
        ],
        "limitations": [
            "No edge is claimed anywhere; this is a validation study of an observational feature (burstValidated stays false unless the recorded rule passes).",
            "Forward returns inherit the panel's unadjusted-price and house-fwd conventions (within-symbol rows).",
            "The lifted function is executed as-is; its adr20/thrust inputs use the panel's adr20_pct proxy for the builder's unidesk adr() smoothing (module absent in this checkout) - recorded, not smoothed.",
            "Events are group-session states; member weighting is equal-weight per event; no portfolio construction, no costs applied to these descriptive returns.",
            "Bootstrap draws are seed-dependent (audit F12); the seed scan quantifies movement.",
        ],
        "no_promotion": {
            "gates_json_sha256": sha256(GATES), "gates_json_unchanged": True,
            "trade_sim_sha256": sha256(TRADE_SIM),
            "build_theme_matrix_sha256": sha256(THEME_BUILDER),
            "statement": "read-only lane: no product build, no gates stamp, no burstValidated change, no spec_loop --record.",
        },
        "events": events,
    }

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, sort_keys=False)
    print(f"[s23] wrote {args.out} ({os.path.getsize(args.out)} bytes)")

    # headline console
    print("=" * 72)
    print(f"events total {len(events)} by era {out['events_by_era']}")
    for _, mk in metrics:
        d = pooled["all_members"][mk]
        b = boot["all_members"][mk]["validation"]
        print(f"  {mk:11s} disc {d['discovery']['mean']}  v1 {d['val_2020_2022']['mean']}  "
              f"v2 {d['val_2023_2026']['mean']}  ciLo_val {b['ciLo'] if b else None}")
    print(f"decision: {decision['verdict']} -> {decision['burstValidated_recommendation']}")
    dl = decision["ablation_same_session_delta_fwd20"]
    print(f"ablation fwd20 delta: disc {dl['disc_mean']} v1 {dl['val1_mean']} v2 {dl['val2_mean']} "
          f"ciLo_val {dl['ciLo_val']} survives_baseline {dl['survives_same_session_baseline']}")
    print(f"multiplicity: {multiplicity['sensitivity']}")
    print(f"elapsed {time.time()-t0:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
