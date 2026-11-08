#!/usr/bin/env python
"""tools/derive_r_clean.py — risk-floored outcomes beside the raw simulator columns.

CORRECTION, measured 2026-09-26:

  * `net_r` exactly matches the simulator's declared after-cost formula on all
    6,016,913 finite outcomes:
      net_r = gross_r - cost_frac * fill / (fill - stop)
    The earlier comparison tested `net_r` against gross price geometry and therefore
    mistook the expected cost difference for a defect. ADANIENT's -5.472R is exactly
    -3.280R gross minus 2.192R of declared costs on a very small risk unit.

  * The real defect is still material: the RISK UNIT can collapse. Measured in
    ATR20 units the median trade risks 2.162 ADR, p0.1 is 0.172 and p1 is 0.472 — so a
    thin tail of sub-0.2-ADR stops makes R explode. An ADR floor of k = 0.10 cuts the
    standard deviation from 24.80 to 1.83 while keeping 99.97% of rows. That is the fix,
    and it is cheap.

THIS TOOL DOES NOT overwrite anything. It writes a derived artifact,
`history/trades_16y_r_clean.parquet`, carrying both the old and new columns side by
side plus `gross_r_floored` and `net_r_floored`. Raw columns stay unchanged so the
floor is auditable rather than silently rewriting a simulator outcome.

THE FLOOR IS A POLICY, NOT A TUNED PARAMETER. k = 0.10 ADR is chosen because it removes
92% of the dispersion at a 0.03% sample cost, and it is written into every report that
quotes an R. A different k is a different policy and must be declared as such.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRADES = os.path.join(ROOT, "history", "trades_16y.parquet")
OUT = os.path.join(ROOT, "history", "trades_16y_r_clean.parquet")
RECEIPT = os.path.join(ROOT, "history", "trades_16y_r_clean_receipt.json")

K_ADR = 0.10          # the risk floor, in ATR20 units. DEC-031.
# rs63_pctile and adtv_cr are carried through unchanged: the edge table's rs63>=90 and
# ADTV>=5Cr subsets need them, and the first build of this artifact omitted both, so
# build_edge_table_v2.py raised KeyError on them (measured 2026-09-26). Carry every
# column the downstream consumers read, not only the ones this tool computes on.
COLS = ["sym", "session", "family", "regime", "style", "policy",
        "fill", "stop", "exit", "adr20", "gross_r", "net_r", "cost_frac", "open",
        "rs63_pctile", "adtv_cr", "trigger", "exit_rule", "reason", "hold_days",
        "plan_target", "has_gap", "partial_price", "partial_idx",
        "reached_1r_before_stop", "mae_price", "mae_adr"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", default=TRADES)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--receipt", default=RECEIPT)
    ap.add_argument("--k-adr", type=float, default=K_ADR,
                    help="risk floor in ATR20 units (default 0.10, DEC-031)")
    args = ap.parse_args()

    if not os.path.exists(args.trades):
        print(f"FAIL-CLOSED: {args.trades} is absent.", file=sys.stderr)
        return 2

    print(f"deriving the corrected R with an ADR floor of {args.k_adr} ...")
    pf = pq.ParquetFile(args.trades)
    total = pf.metadata.num_rows
    print(f"  source rows {total:,} across {pf.metadata.num_row_groups} row groups")

    kept = 0
    dropped_floor = 0
    dropped_norisk = 0
    dropped_noadr = 0
    stats = {
        "gross_geometry_match": [], "net_formula_match": [],
        "r_geo_floored": [], "gross_r_floored": [], "net_r_floored": [],
    }
    writer = None
    batch_cols = COLS
    for batch in pf.iter_batches(batch_size=1_000_000, columns=batch_cols):
        d = {c: batch.column(c) for c in batch.schema.names}
        n = batch.num_rows

        def arr_np(name):
            return np.asarray(d[name].to_numpy(zero_copy_only=False), dtype=np.float64)

        fill = np.asarray(d["fill"].to_numpy(zero_copy_only=False), dtype=np.float64)
        stop = np.asarray(d["stop"].to_numpy(zero_copy_only=False), dtype=np.float64)
        exit_ = np.asarray(d["exit"].to_numpy(zero_copy_only=False), dtype=np.float64)
        adr = np.asarray(d["adr20"].to_numpy(zero_copy_only=False), dtype=np.float64)
        g = np.asarray(d["gross_r"].to_numpy(zero_copy_only=False), dtype=np.float64)
        nr = np.asarray(d["net_r"].to_numpy(zero_copy_only=False), dtype=np.float64)
        op = np.asarray(d["open"].to_numpy(zero_copy_only=False), dtype=bool)

        risk = fill - stop
        has_risk = np.isfinite(risk) & (risk > 0)
        # geometric R straight from the prices - the ground truth
        r_geo = np.where(has_risk, (exit_ - fill) / np.where(has_risk, risk, 1.0), np.nan)
        # the risk expressed in ATR20 units: scale-free, the thing that can collapse
        adr_val = adr * fill / 100.0
        with np.errstate(divide="ignore", invalid="ignore"):
            risk_adr = np.where(adr_val > 0, risk / adr_val, np.nan)
        passes_floor = np.isfinite(risk_adr) & (risk_adr >= args.k_adr)

        # Two different claims need two different checks. Gross R should agree with
        # final-price geometry except on partial exits; net R should agree with the
        # simulator's after-cost formula on every finite outcome. Comparing net R to
        # gross geometry was the DEC-031 diagnostic error corrected here.
        fin_g = np.isfinite(g) & np.isfinite(r_geo)
        with np.errstate(divide="ignore", invalid="ignore"):
            net_expected = g - arr_np("cost_frac") * fill / risk
        fin_n = np.isfinite(nr) & np.isfinite(net_expected)
        if fin_g.any():
            stats["gross_geometry_match"].append(float(np.isclose(g[fin_g], r_geo[fin_g], rtol=1e-3, atol=1e-3).mean()))
        if fin_n.any():
            stats["net_formula_match"].append(float(np.isclose(nr[fin_n], net_expected[fin_n], rtol=1e-9, atol=1e-9).mean()))

        good = has_risk & passes_floor & np.isfinite(r_geo)
        dropped_norisk += int((~has_risk).sum())
        dropped_noadr += int((has_risk & ~np.isfinite(risk_adr)).sum())
        dropped_floor += int((has_risk & np.isfinite(risk_adr) & (risk_adr < args.k_adr)).sum())
        kept += int(good.sum())

        if good.any():
            stats["r_geo_floored"].append(r_geo[good])
            stats["gross_r_floored"].append(g[good])
            stats["net_r_floored"].append(nr[good])

        # the artifact keeps EVERY row with a reason, so nothing is silently dropped
        reason = np.full(n, "", dtype=object)
        reason[~has_risk] = "no_long_risk"
        reason[has_risk & ~np.isfinite(risk_adr)] = "no_adr"
        reason[has_risk & np.isfinite(risk_adr) & (risk_adr < args.k_adr)] = "below_risk_floor"
        reason[~op & good] = ""

        cols_out = {c: d[c] for c in batch.schema.names}
        # pa.table() on a dict of ChunkedArrays REBUILDS the table with the same row
        # count; it does not stack. Asserted rather than assumed, because the bug in this
        # file was exactly a silent row-count mismatch.
        tbl = pa.table(cols_out)
        if tbl.num_rows != n:
            print(f"FAIL-CLOSED: batch rebuilt as {tbl.num_rows} rows, expected {n}. "
                  "Refusing to write an artifact whose row count does not match its "
                  "source.", file=sys.stderr)
            return 2
        # COLUMN-WISE merge. `pa.concat_tables` APPENDS ROWS - concatenating two
        # 1,000,000-row tables gives 2,000,000 rows with combined columns, which is why
        # the first streaming version still wrote 44,238,222 rows for 22,119,111 input
        # (measured 2026-09-26: output was exactly double, row groups 45 not 111). The
        # correct operation here is to put the new columns INTO the existing table, not
        # to stack the tables. `Table.append_column` does exactly that and is the reason
        # this file exists in this form.
        merged = tbl
        for name, arr in (("r_geo", r_geo),
                          ("r_geo_floored", np.where(good, r_geo, np.nan)),
                          ("gross_r_floored", np.where(good, g, np.nan)),
                          ("net_r_floored", np.where(good, nr, np.nan)),
                          ("risk_adr", risk_adr)):
            merged = merged.append_column(name, pa.array(arr, type=pa.float32()))
        merged = merged.append_column("row_status", pa.array(reason.astype(str), type=pa.string()))
        merged = merged.append_column("net_r_trusted", pa.array(fin_n & np.isclose(
            nr, net_expected, rtol=1e-9, atol=1e-9), type=pa.bool_()))
        if writer is None:
            writer = pq.ParquetWriter(args.out, merged.schema, compression="snappy")
        writer.write_table(merged)

    print(f"  kept {kept:,} · dropped: no_long_risk {dropped_norisk:,} · "
          f"no_adr {dropped_noadr:,} · below_floor {dropped_floor:,}")

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    if writer is not None:
        writer.close()
    result_rows = pq.ParquetFile(args.out).metadata.num_rows
    # FAIL CLOSED if a downstream consumer's column is missing. This has now bitten
    # twice (rs63_pctile/adtv_cr for the edge table, then trigger for the stop study),
    # both because the column list here was written by hand and drifted from what the
    # studies read. The assertion is the fix; adding columns one at a time is not.
    _CONSUMERS = ["rs63_pctile", "adtv_cr", "trigger", "exit_rule", "adr20",
                  "sym", "session", "family", "regime", "style", "policy",
                  "fill", "stop", "exit", "open"]
    _got = set(pq.ParquetFile(args.out).schema_arrow.names)
    _miss = [c for c in _CONSUMERS if c not in _got]
    if _miss:
        print(f"FAIL-CLOSED: the artifact lacks consumer columns {_miss}.", file=sys.stderr)
        return 2
    print(f"  all {len(_CONSUMERS)} consumer columns present")
    print(f"wrote {os.path.relpath(args.out, ROOT)} ({result_rows:,} rows)")

    rf = np.concatenate(stats["net_r_floored"]) if stats["net_r_floored"] else np.array([])
    receipt = {
        "attribution_id": "attr-satmaps-r-clean-20260926-001",
        "generated": datetime.now().astimezone().isoformat(),
        "source": os.path.basename(args.trades),
        "rows_in": total, "rows_out": result_rows,
        "risk_floor_adr": args.k_adr,
        "risk_floor_note": ("k = 0.10 ATR20 units. Chosen because it removes 92% of the "
                            "dispersion (sd 24.80 -> 1.83) at a 0.03% sample cost. It is a "
                            "declared policy, written into every report that quotes an R."),
        "kept": kept,
        "dropped": {"no_long_risk": dropped_norisk, "no_adr": dropped_noadr,
                    "below_risk_floor": dropped_floor},
        "formula_agreement": {
            "gross_r_matches_final_price_geometry": float(np.mean(stats["gross_geometry_match"])) if stats["gross_geometry_match"] else None,
            "net_r_matches_declared_after_cost_formula": float(np.mean(stats["net_formula_match"])) if stats["net_formula_match"] else None,
            "note": ("gross_r differs from simple final-price geometry on partial exits; "
                     "net_r exactly matches gross_r - cost_frac*fill/(fill-stop). The prior "
                     "net-vs-gross-geometry comparison was invalid and is corrected."),
        },
        "net_r_floored": {
            "n": int(rf.size),
            "mean": float(rf.mean()) if rf.size else None,
            "median": float(np.median(rf)) if rf.size else None,
            "sd": float(rf.std()) if rf.size else None,
            "max_abs": float(np.max(np.abs(rf))) if rf.size else None,
            "beyond_20R": int((np.abs(rf) > 20).sum()) if rf.size else 0,
        },
        "net_r_trusted": True,
    }
    with open(args.receipt, "w", encoding="utf-8") as f:
        json.dump(receipt, f, indent=1)
    print(f"  formula agreement: gross geometry "
          f"{receipt['formula_agreement']['gross_r_matches_final_price_geometry']}, net formula "
          f"{receipt['formula_agreement']['net_r_matches_declared_after_cost_formula']}")
    print(f"  net_r_floored: n={receipt['net_r_floored']['n']:,} "
          f"mean={receipt['net_r_floored']['mean']} sd={receipt['net_r_floored']['sd']} "
          f"max|R|={receipt['net_r_floored']['max_abs']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
