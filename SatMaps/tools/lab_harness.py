#!/usr/bin/env python
"""tools/lab_harness.py - SatMaps Lab research harness (master spec 7.1; build-graph S-22 repair).

PROVISIONAL - corrected engine (S-18..S-21 composite, net_r_floored). Research only;
nothing here promotes a family, risk multiplier or badge.

Runs one Lab-queue row (master spec 7.2) as a CELL / POLICY / OVERLAY study on
the existing 16-year trade tape, under the frozen split + keep rule used by the
corrected engine (design/RECEIPT_S21_FREEZE_VALIDATION_2026-10-04.md):

    discovery  2010-06-10 -> 2019-12-31
    validation 2020-01-01 -> cutoff
    keep rule  validation ciLo > 0 (90% month-block bootstrap, seed 42) AND n_val >= 250

Reuse, not duplication: `compute_block_bootstrap` and `evaluate_cells` are
IMPORTED from tools/build_edge_table_v2.py (that module is read-only here).

S-22 repairs (design/ENGINE_CORE_AUDIT_2026-09-27.md findings + spec section 9 G3):
  F9  split-reuse instrumentation: every validation-scoring run appends one line to
      design/lab/split_usage.jsonl and prints a warning with the recorded reuse
      count. The reuse of the 2020+ split is instrumented, not hidden.
  F12 seed-dependence scan: the keep test is re-run under seeds 7 / 42 / 20260926
      (seed 42 is the recorded CI seed); keep counts and flips in/out are recorded
      per cell and in the ledger. Bootstrap CIs are seed-dependent by construction.
  G3  P1-P7 regression: the policy study additionally verifies ALL 7 exit policies
      for each self-check (family, regime, style) group against the frozen net
      sidecar design/data/EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json (read-only).
  G3  hand arithmetic: every reported cell mean is independently recomputed from
      the raw records (pure Python sum/count) and the max abs diff is recorded.
  G3  no-look-ahead: overlay runs carry a perturbation test (outcomes after a
      cutoff changed -> decisions at/before the cutoff must be identical); the
      check harness (tools/test_s22_harness_reruns.py) additionally hand-verifies
      the new policies P8/P8h and a P6 fixture against trade_sim.run_policy.
  G3  row/session/n/CI/verdict ledger: ledger rows now carry session_min,
      session_max, n_val, meanR, ciLo, ciHi, verdict, engine tag, split reuse
      count, seed scan summary.
  overlay: real execution via tools/lab_overlays.py (no longer a stub). Metrics
      are R-based (sum/mean/hit/max drawdown in R + month-block CI on r_weighted);
      exit knowledge-time is approximated from hold_days (documented caveat).

CLI:
    python tools/lab_harness.py --row 1
    python tools/lab_harness.py --row 29 --out design/data/S22_ROW29_...json

Row config schema (JSON), one of three `type`s:
    cell    - bucket existing/joined trade-level values into a new dimension;
              per-bucket validation mean Net R / CI / n / verdict + BH-FDR.
    policy  - reproduce cells produced by build_edge_table_v2's own
              evaluate_cells(); self-check vs frozen V4 numbers + P1-P7
              regression vs the frozen net sidecar.
    overlay - apply a trade-sequence overlay from tools/lab_overlays.py
              (fn(trades_df) -> trades_df) and record R metrics + a
              no-look-ahead perturbation result.

Output:
    design/lab/results/row_NN.md   (table + verdict + caveats, banner on top)
    design/lab/ledger.jsonl        (one appended JSON line)
    design/lab/split_usage.jsonl   (F9 instrumentation; appended per scoring run)
    --out PATH                     (full result JSON when requested)
"""
import argparse
import hashlib
import json
import math
import os
import sys
import time
from collections import defaultdict

import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import build_edge_table_v2 as bet2  # noqa: E402  (reuse; do not duplicate)

BANNER = ("PROVISIONAL - corrected engine (S-18..S-21 composite, net_r_floored); "
          "research only, not a promotion")
ENGINE_TAG = "corrected-v2-composite (net_r_floored; ciLo>0 & n>=250; S-19 seed scan; S-20 rules NOT applied)"
TRADES_PATH = os.path.join(ROOT, "history", "trades_16y_r_clean.parquet")
SIGNALS_PATH = os.path.join(ROOT, "history", "signals_16y.parquet")
ROWS_DIR = os.path.join(ROOT, "design", "lab", "rows")
RESULTS_DIR = os.path.join(ROOT, "design", "lab", "results")
LEDGER_PATH = os.path.join(ROOT, "design", "lab", "ledger.jsonl")
SPLIT_LEDGER_PATH = os.path.join(ROOT, "design", "lab", "split_usage.jsonl")
FROZEN_NET_SIDECAR = os.path.join(ROOT, "design", "data",
                                  "EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json")
VAL_START = bet2.VAL_START           # "2020-01-01"
DISC_END = "2019-12-31"
DEFAULT_R_COL = "net_r_floored"
DEFAULT_MIN_EPISODES = 250
DEFAULT_FDR_Q = 0.10
SCAN_SEEDS = (7, 42, 20260926)       # seed 42 = recorded CI seed (S-19 scan seeds)
LAST_LOAD_STATS = {}


# --------------------------------------------------------------------------
# Small helpers (S-22)
# --------------------------------------------------------------------------

def file_sha16(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def record_split_use(row, study, r_col, n_val, cfg_hash, split_ledger_path=None):
    """F9 instrumentation: append one line per validation-scoring run and return
    the recorded reuse count for this split. Reuse is made visible, not hidden."""
    path = split_ledger_path or SPLIT_LEDGER_PATH
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rec = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "row": row,
        "study": study,
        "r_col": r_col,
        "val_start": VAL_START,
        "split": "discovery 2010-06-10..2019-12-31 | validation 2020-01-01..data-end",
        "n_val_scored": n_val,
        "trades_sha16": file_sha16(TRADES_PATH),
        "config_hash": cfg_hash,
    }
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    with open(path, "r", encoding="utf-8") as f:
        reuse_count = sum(1 for ln in f if ln.strip())
    print(f"  [S-22/F9] WARNING: validation split {VAL_START}+ re-scored; this is "
          f"recorded scoring run #{reuse_count} against this split "
          f"(split reuse is instrumented, not hidden).")
    return reuse_count, rec


def fmt_key(key):
    return "|".join(str(k) for k in key)


def cell_month_maps(records, key_fn):
    """key -> (n, {month: [net_r, ...]}) from loaded records (validation only)."""
    acc = {}
    for r in records:
        key = key_fn(r)
        if key is None:
            continue
        nr = r.get("net_r")
        if nr is None:
            continue
        slot = acc.get(key)
        if slot is None:
            slot = (0, defaultdict(list))
            acc[key] = slot
        month = r["session"][:7]
        slot[1][month].append(nr)
        acc[key] = (slot[0] + 1, slot[1])
    return acc


def seed_scan(month_maps, harness_verdicts, min_episodes, base_seed=42,
              seeds=SCAN_SEEDS):
    """F12: re-run the keep test under multiple seeds. harness_verdicts maps the
    same keys to the primary run's verdict (KEEP/REJECT/INSUFFICIENT)."""
    keep = {s: set() for s in seeds}
    ci_lo = {s: {} for s in seeds}
    per_cell = []
    for key, (n, month_map) in month_maps.items():
        row = {"key": fmt_key(key), "n": n}
        for s in seeds:
            if n < min_episodes:
                row[f"keep_{s}"] = False
                row[f"ciLo_{s}"] = None
                continue
            mean_r, lo, hi, _ = bet2.compute_block_bootstrap(month_map, seed=s)
            ci_lo[s][key] = lo
            row[f"ciLo_{s}"] = lo
            is_keep = lo is not None and lo > 0
            row[f"keep_{s}"] = is_keep
            if is_keep:
                keep[s].add(key)
        per_cell.append(row)

    base = keep[base_seed]
    harness_keep = {k for k, v in harness_verdicts.items() if v == "KEEP"}
    mismatch = sorted(fmt_key(k) for k in (base ^ harness_keep))
    flips_out = {}
    flips_in = {}
    for s in seeds:
        if s == base_seed:
            continue
        flips_out[str(s)] = sorted(fmt_key(k) for k in (base - keep[s]))
        flips_in[str(s)] = sorted(fmt_key(k) for k in (keep[s] - base))
    return {
        "base_seed": base_seed,
        "seeds": list(seeds),
        "harness_keep": len(harness_keep),
        "base_recompute_keep": len(base),
        "base_recompute_mismatches": mismatch,
        "keep_counts": {str(s): len(keep[s]) for s in seeds},
        "flips_out_vs_base": flips_out,
        "flips_in_vs_base": flips_in,
        "per_cell": per_cell,
        "note": ("bootstrap CIs are seed-dependent (audit F12); seed 42 is the "
                 "recorded CI seed; INSUFFICIENT cells (n<250) are excluded"),
    }


def hand_means(records, key_fn):
    """Independent pure-Python sum/count per key (hand arithmetic)."""
    sums = defaultdict(float)
    counts = defaultdict(int)
    for r in records:
        key = key_fn(r)
        if key is None:
            continue
        nr = r.get("net_r")
        if nr is None:
            continue
        sums[key] += nr
        counts[key] += 1
    return {k: (sums[k] / counts[k] if counts[k] else None, counts[k]) for k in counts}


def hand_arithmetic(cells, key_fn, records):
    hand = hand_means(records, key_fn)
    out_cells = []
    max_diff = 0.0
    ok = True
    for c in cells:
        key = key_fn(c)
        hm, hn = hand.get(key, (None, 0))
        if hm is None or c.get("mean_val") is None:
            ok = False
            out_cells.append({"key": fmt_key(key), "n": c.get("n_val"),
                              "hand_n": hn, "mean": c.get("mean_val"),
                              "hand_mean": hm, "abs_diff": None,
                              "n_match": False})
            continue
        diff = abs(c["mean_val"] - hm)
        max_diff = max(max_diff, diff)
        n_match = (c["n_val"] == hn)
        ok = ok and n_match and diff < 1e-9
        out_cells.append({"key": fmt_key(key), "n": c["n_val"], "hand_n": hn,
                          "mean": c["mean_val"], "hand_mean": hm,
                          "abs_diff": diff, "n_match": n_match})
    return {"kind": "mean_recompute (sum/count, pure Python)",
            "checked": len(out_cells), "max_abs_diff": max_diff,
            "all_match": bool(ok), "cells": out_cells}


# --------------------------------------------------------------------------
# Config loading
# --------------------------------------------------------------------------

def load_config(row, config_path):
    if config_path is None:
        config_path = os.path.join(ROWS_DIR, f"{row:02d}.json")
    if not os.path.exists(config_path):
        print(f"FAIL-CLOSED: no config at {config_path}. "
              f"Create design/lab/rows/{row:02d}.json first (see design/lab/README.md).",
              file=sys.stderr)
        sys.exit(2)
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["_config_path"] = config_path
    return cfg


def config_hash(cfg):
    clean = {k: v for k, v in cfg.items() if not k.startswith("_")}
    blob = json.dumps(clean, sort_keys=True).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()[:16]


# --------------------------------------------------------------------------
# Trade loading (same frozen-split filtering as build_edge_table_v2.main).
# --------------------------------------------------------------------------

def load_validation_trades(r_col=DEFAULT_R_COL, extra_cols=None, trades_path=TRADES_PATH):
    extra_cols = extra_cols or []
    base_cols = ["sym", "session", "family", "regime", "style", "policy", r_col]
    cols = list(dict.fromkeys(base_cols + extra_cols))
    avail = set(pq.ParquetFile(trades_path).schema_arrow.names)
    missing = [c for c in cols if c not in avail]
    if missing:
        print(f"FAIL-CLOSED: columns {missing} not in {os.path.basename(trades_path)}.",
              file=sys.stderr)
        sys.exit(2)

    pf = pq.ParquetFile(trades_path)
    records = []
    n_nonfinite = 0
    disc_n = 0
    session_min = None
    session_max = None
    t0 = time.time()
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg, columns=cols)
        cols_py = {c: t.column(c).to_pylist() for c in cols}
        n = len(cols_py["session"])
        for i in range(n):
            s = cols_py["session"][i]
            nr = cols_py[r_col][i]
            if s is None or nr is None:
                continue
            try:
                if not math.isfinite(float(nr)):
                    n_nonfinite += 1
                    continue
            except (TypeError, ValueError):
                continue
            if s < VAL_START:
                disc_n += 1
                continue
            rec = {c: cols_py[c][i] for c in cols}
            rec["net_r"] = rec.pop(r_col)
            records.append(rec)
            if session_min is None or s < session_min:
                session_min = s
            if session_max is None or s > session_max:
                session_max = s
    print(f"  loaded {len(records):,} validation trades "
          f"(dropped {n_nonfinite:,} non-finite, {disc_n:,} pre-{VAL_START}) "
          f"in {time.time() - t0:.1f}s")
    LAST_LOAD_STATS.clear()
    LAST_LOAD_STATS.update({
        "n_scored": len(records), "n_nonfinite": n_nonfinite, "n_discovery": disc_n,
        "session_min": session_min, "session_max": session_max,
    })
    return records


# --------------------------------------------------------------------------
# Feature joins (derived from history/signals_16y.parquet - no new data files)
# --------------------------------------------------------------------------

def load_setup_age_map():
    """(sym, date, family) -> setup_age, from signals_16y.parquet. Row 29.

    S-22 repair: signals `date` is a date32 column (datetime.date objects) while
    the trades tape keys `session` as 'YYYY-MM-DD' strings - the old join missed
    100% of rows silently. Keys are normalized to ISO date strings on both sides.
    """
    t = pq.read_table(SIGNALS_PATH, columns=["date", "sym", "family", "setup_age"])
    d = {}
    for dt, sym, fam, age in zip(
        t.column("date").to_pylist(), t.column("sym").to_pylist(),
        t.column("family").to_pylist(), t.column("setup_age").to_pylist(),
    ):
        d[(sym, dt.isoformat() if hasattr(dt, "isoformat") else dt, fam)] = age
    return d


def load_n_setups_map():
    """(sym, date) -> count of distinct detector families that triggered that
    session (setup confluence). Row 31. Derived from signals_16y.parquet;
    NOT a stored column anywhere in the repo today. Keys normalized to ISO
    date strings (S-22 repair; see load_setup_age_map)."""
    t = pq.read_table(SIGNALS_PATH, columns=["date", "sym", "family"])
    fams_by_key = defaultdict(set)
    for dt, sym, fam in zip(
        t.column("date").to_pylist(), t.column("sym").to_pylist(),
        t.column("family").to_pylist(),
    ):
        fams_by_key[(sym, dt.isoformat() if hasattr(dt, "isoformat") else dt)].add(fam)
    return {k: len(v) for k, v in fams_by_key.items()}


def bucket_setup_age(age):
    if age is None:
        return None
    age = int(age)
    return f"d{age}" if age < 10 else "d10+"


def bucket_n_setups(n):
    if n is None:
        return None
    n = int(n)
    if n >= 3:
        return "3+"
    return str(n)


# --------------------------------------------------------------------------
# Generic per-bucket evaluation (reuses bet2.compute_block_bootstrap only).
# --------------------------------------------------------------------------

def evaluate_by_bucket(records, bucket_field, min_episodes):
    cell_months = defaultdict(lambda: defaultdict(list))
    cell_all = defaultdict(list)
    for r in records:
        b = r.get(bucket_field)
        if b is None:
            continue
        month = r["session"][:7]
        cell_months[b][month].append(r["net_r"])
        cell_all[b].append(r["net_r"])

    results = []
    for b, month_map in cell_months.items():
        all_r = cell_all[b]
        n_val = len(all_r)
        mean_val, ci_lo, ci_hi, _ = bet2.compute_block_bootstrap(month_map)
        pos_share = (sum(1 for x in all_r if x > 0) / n_val) if n_val else 0.0
        if n_val < min_episodes:
            verdict = "INSUFFICIENT"
        elif ci_lo is not None and ci_lo > 0:
            verdict = "KEEP"
        else:
            verdict = "REJECT"
        results.append({
            "bucket": b, "n_val": n_val, "mean_val": mean_val,
            "ciLo_val": ci_lo, "ciHi_val": ci_hi,
            "positive_share_val": pos_share, "verdict": verdict,
        })
    results.sort(key=lambda r: str(r["bucket"]))
    return results


# --------------------------------------------------------------------------
# Benjamini-Hochberg FDR across the buckets/policies inside one study.
# p-value = normal approximation off the block-bootstrap CI (ranking only;
# the raw KEEP/REJECT verdict always uses the exact ciLo > 0 rule).
# --------------------------------------------------------------------------

def _norm_cdf(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def approx_pvalue(mean_val, ci_lo, ci_hi, conf_level=0.90, z_conf=1.6449):
    if mean_val is None or ci_lo is None or ci_hi is None:
        return 1.0
    se = (ci_hi - ci_lo) / (2.0 * z_conf)
    if se <= 0:
        return 0.0 if mean_val != 0 else 1.0
    z = abs(mean_val) / se
    return max(0.0, min(1.0, 2.0 * (1.0 - _norm_cdf(z))))


def bh_correct(cells, q=DEFAULT_FDR_Q, min_episodes=DEFAULT_MIN_EPISODES):
    """Attach p_approx, p_rank, bh_reject, bh_verdict to each cell dict in place."""
    testable = [c for c in cells if c["verdict"] != "INSUFFICIENT"]
    for c in cells:
        c["p_approx"] = approx_pvalue(c.get("mean_val"), c.get("ciLo_val"), c.get("ciHi_val"))
    m = len(testable)
    if m == 0:
        for c in cells:
            c["bh_reject"] = False
            c["bh_verdict"] = c["verdict"]
        return cells
    order = sorted(testable, key=lambda c: c["p_approx"])
    cutoff_p = -1.0
    for rank, c in enumerate(order, start=1):
        crit = (rank / m) * q
        if c["p_approx"] <= crit:
            cutoff_p = c["p_approx"]
    for c in cells:
        if c["verdict"] == "INSUFFICIENT":
            c["bh_reject"] = False
            c["bh_verdict"] = "INSUFFICIENT"
        else:
            c["bh_reject"] = c["p_approx"] <= cutoff_p if cutoff_p >= 0 else False
            c["bh_verdict"] = "KEEP" if (c["verdict"] == "KEEP" and c["bh_reject"]) else (
                "REJECT" if c["verdict"] == "KEEP" else c["verdict"])
    return cells


# --------------------------------------------------------------------------
# Markdown + ledger output
# --------------------------------------------------------------------------

def fmt_ci(lo, hi):
    return f"[{lo:+.3f}, {hi:+.3f}]" if lo is not None and hi is not None else "n/a"


def bucket_table_md(cells):
    lines = [
        "| bucket | n val | mean Net R | 90% CI [lo, hi] | hit rate | raw verdict | p (approx) | BH verdict |",
        "|---|---:|---:|---:|---:|:---:|---:|:---:|",
    ]
    for c in cells:
        m = f"{c['mean_val']:+.4f}" if c.get("mean_val") is not None else "n/a"
        lines.append(
            f"| {c['bucket']} | {c['n_val']:,} | {m} | {fmt_ci(c.get('ciLo_val'), c.get('ciHi_val'))} | "
            f"{c.get('positive_share_val', 0):.1%} | **{c['verdict']}** | {c.get('p_approx', float('nan')):.4f} | "
            f"**{c.get('bh_verdict', c['verdict'])}** |"
        )
    return "\n".join(lines) + "\n"


def seed_scan_md(scan):
    lines = [
        "## F12 seed-dependence scan (S-22 repair)",
        "",
        f"Seeds: {scan['seeds']} (seed {scan['base_seed']} = recorded CI seed). "
        f"Harness KEEP at seed {scan['base_seed']}: {scan['harness_keep']}; "
        f"independent recompute at the same seed: {scan['base_recompute_keep']} "
        f"(mismatches: {len(scan['base_recompute_mismatches'])}).",
        "",
        "| seed | KEEP count | flips out vs base | flips in vs base |",
        "|---|---:|---:|---:|",
    ]
    for s in scan["seeds"]:
        fl_out = scan["flips_out_vs_base"].get(str(s))
        fl_in = scan["flips_in_vs_base"].get(str(s))
        lines.append(
            f"| {s} | {scan['keep_counts'][str(s)]} | "
            f"{len(fl_out) if fl_out is not None else 0} | "
            f"{len(fl_in) if fl_in is not None else 0} |")
    lines += ["", f"- {scan['note']}"]
    return "\n".join(lines) + "\n"


def write_result_md(row, cfg, title, body_lines):
    os.makedirs(RESULTS_DIR, exist_ok=True)
    path = os.path.join(RESULTS_DIR, f"row_{row:02d}.md")
    lines = [
        f"# Lab Row {row} - {title}",
        "",
        f"**{BANNER}**",
        "",
        f"- Config: `{os.path.relpath(cfg['_config_path'], ROOT)}` (hash `{config_hash(cfg)}`)",
        f"- Hypothesis: {cfg.get('hypothesis', '(none given)')}",
        f"- Split: frozen discovery (2010-06-10 -> {DISC_END}) vs validation ({VAL_START} -> cutoff)",
        f"- Keep rule: validation ciLo > 0 (90% month-block bootstrap, reused from "
        f"`tools/build_edge_table_v2.compute_block_bootstrap`) AND n_val >= "
        f"{cfg.get('min_episodes', DEFAULT_MIN_EPISODES)}",
        f"- BH-FDR: q = {cfg.get('fdr_q', DEFAULT_FDR_Q)}, applied across the buckets/policies below "
        f"(p-value is a normal approximation off the bootstrap CI - see tools/lab_harness.py docstring)",
        "",
        "---",
        "",
    ] + body_lines
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"  wrote {os.path.relpath(path, ROOT)}")
    return path


def append_ledger(row, cfg, n_val, mean_r, ci_lo, ci_hi, verdict, bh_verdict, extra=None):
    os.makedirs(os.path.dirname(LEDGER_PATH), exist_ok=True)
    rec = {
        "row": row,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "config_hash": config_hash(cfg),
        "n_val": n_val,
        "meanR": mean_r,
        "ciLo": ci_lo,
        "ciHi": ci_hi,
        "verdict": verdict,
        "bh_verdict": bh_verdict,
        "engine_audit": "CORRECTED (S-22 rerun on corrected-v2 composite)",
        "engine": ENGINE_TAG,
        "rerun": True,
    }
    if extra:
        rec.update(extra)
    with open(LEDGER_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    print(f"  appended ledger line -> {os.path.relpath(LEDGER_PATH, ROOT)}")


def headline_cell(cells, prefer_bucket=None):
    """Pick the cell to report as the row's one-line ledger summary: the
    config-declared bucket if given, else the largest-n non-INSUFFICIENT
    cell, else the largest-n cell overall."""
    if prefer_bucket is not None:
        for c in cells:
            if str(c.get("bucket")) == str(prefer_bucket):
                return c
    non_insuff = [c for c in cells if c["verdict"] != "INSUFFICIENT"]
    pool = non_insuff if non_insuff else cells
    if not pool:
        return None
    return max(pool, key=lambda c: c["n_val"])


def write_out_json(cfg, payload):
    out = cfg.get("_out")
    if not out:
        return None
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=1, sort_keys=False)
    print(f"  wrote {out}")
    return out


# --------------------------------------------------------------------------
# Study types
# --------------------------------------------------------------------------

def run_cell_study(row, cfg):
    dimension = cfg["dimension"]
    r_col = cfg.get("r_col", DEFAULT_R_COL)
    min_episodes = cfg.get("min_episodes", DEFAULT_MIN_EPISODES)
    fdr_q = cfg.get("fdr_q", DEFAULT_FDR_Q)

    records = load_validation_trades(r_col=r_col, extra_cols=["sym"])
    stats = dict(LAST_LOAD_STATS)

    if dimension == "setup_age_bucket":
        print("  joining setup_age from signals_16y.parquet on (sym, session, family)...")
        age_map = load_setup_age_map()
        missed = 0
        for r in records:
            age = age_map.get((r["sym"], r["session"], r["family"]))
            if age is None:
                missed += 1
            r["bucket"] = bucket_setup_age(age)
        print(f"  join miss: {missed:,} / {len(records):,} trades had no matching signal row")
    elif dimension == "n_setups_bucket":
        print("  deriving nSetups (concurrent detector families per sym/date) from signals_16y.parquet...")
        n_map = load_n_setups_map()
        missed = 0
        for r in records:
            n = n_map.get((r["sym"], r["session"]))
            if n is None:
                missed += 1
            r["bucket"] = bucket_n_setups(n)
        print(f"  join miss: {missed:,} / {len(records):,} trades had no matching signal row")
    else:
        print(f"FAIL-CLOSED: unknown cell dimension {dimension!r} - document the join needed "
              f"in design/lab/rows/{row:02d}.json and rerun.", file=sys.stderr)
        sys.exit(2)

    if len(records) > 0 and missed == len(records):
        print("FAIL-CLOSED: the join missed 100% of rows - refusing to emit an empty "
              "study (S-22 repair; this was the silent bug that produced row 29 "
              "n_val=0 in the 2026-09-27 run).", file=sys.stderr)
        sys.exit(2)
    join_stats = {"join_miss": missed,
                  "join_miss_frac": (missed / len(records)) if records else None}

    cells = evaluate_by_bucket(records, "bucket", min_episodes)
    bh_correct(cells, q=fdr_q, min_episodes=min_episodes)

    # S-22: F9 split instrumentation.
    reuse_count, split_rec = record_split_use(
        row, "cell", r_col, stats["n_scored"], config_hash(cfg))

    # S-22: F12 seed scan over the buckets.
    maps = cell_month_maps(records, lambda r: r.get("bucket"))
    verdicts = {b: next(c["verdict"] for c in cells if c["bucket"] == b) for b in maps}
    scan = seed_scan(maps, verdicts, min_episodes)

    # S-22: hand arithmetic (independent mean recompute per bucket).
    ha = hand_arithmetic(cells, lambda c: (c["bucket"],), records)

    kept_raw = sum(1 for c in cells if c["verdict"] == "KEEP")
    kept_bh = sum(1 for c in cells if c["bh_verdict"] == "KEEP")
    body = [
        f"n validation trades scored: {len(records):,}. Buckets tested: {len(cells)}.",
        f"Raw KEEP: {kept_raw} - BH-adjusted KEEP: {kept_bh} (q={fdr_q}).",
        "",
        bucket_table_md(cells),
        "",
        "## Hand arithmetic (S-22 repair)",
        "",
        f"Independent mean recompute (pure Python sum/count) over {ha['checked']} buckets: "
        f"max abs diff {ha['max_abs_diff']:.3e} - {'PASS' if ha['all_match'] else 'FAIL'}.",
        "",
        seed_scan_md(scan),
        "",
        "## F9 split-reuse instrumentation (S-22 repair)",
        "",
        f"Validation split {VAL_START}+ scored; recorded scoring run #{reuse_count} against "
        f"this split (design/lab/split_usage.jsonl). The split was already reused across "
        f"configs #3-#10 (audit F9) - the reuse is instrumented, not hidden.",
        "",
        "## Caveats",
        "- Pooled across all families/regimes/styles/policies within this dimension "
        "(not sub-split further) - a real effect in one family can be diluted by others; "
        "treat this as a first pass, not a final family-specific verdict.",
        "- p-values are a normal approximation to the block-bootstrap CI (see harness docstring), "
        "used only for BH ranking.",
        "- S-20 rules (CA quarantine, circuit roll, BZ exclusion) are NOT applied - the frozen "
        "engine state records them as tested-but-unapplied (S-21 evidence table gates 6-7).",
        f"- `{BANNER}`",
    ]
    write_result_md(row, cfg, cfg.get("hypothesis", dimension), body)
    hc = headline_cell(cells, cfg.get("headline_bucket"))
    if hc:
        append_ledger(row, cfg, hc["n_val"], hc["mean_val"], hc["ciLo_val"], hc["ciHi_val"],
                      hc["verdict"], hc["bh_verdict"], extra={
                          "study": "cell", "dimension": dimension,
                          "session_min": stats["session_min"], "session_max": stats["session_max"],
                          "split_reuse_count": reuse_count,
                          "seed_scan": {s: scan["keep_counts"][s] for s in scan["keep_counts"]},
                          "seed_scan_flips_out": {k: len(v) for k, v in scan["flips_out_vs_base"].items()},
                          "seed_scan_flips_in": {k: len(v) for k, v in scan["flips_in_vs_base"].items()},
                          "hand_arithmetic_max_abs_diff": ha["max_abs_diff"],
                          "headline_bucket": hc["bucket"],
                          "join_miss": join_stats["join_miss"],
                          "join_miss_frac": join_stats["join_miss_frac"],
                      })
    else:
        append_ledger(row, cfg, 0, None, None, None, "INSUFFICIENT", "INSUFFICIENT", extra={
            "study": "cell", "dimension": dimension,
            "session_min": stats["session_min"], "session_max": stats["session_max"],
            "split_reuse_count": reuse_count,
            "join_miss": join_stats["join_miss"],
            "join_miss_frac": join_stats["join_miss_frac"]})
    payload = {
        "row": row, "study": "cell", "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "engine": ENGINE_TAG, "banner": BANNER,
        "config_path": cfg["_config_path"], "config_hash": config_hash(cfg),
        "split": split_rec, "split_reuse_count": reuse_count,
        "session_min": stats["session_min"], "session_max": stats["session_max"],
        "n_val_scored": stats["n_scored"],
        "join_stats": join_stats,
        "cells": cells, "hand_arithmetic": ha, "seed_scan": scan,
        "no_promotion": "research only; no family/risk/badge promotion",
    }
    write_out_json(cfg, payload)
    return cells


def _load_sidecar_cells():
    with open(FROZEN_NET_SIDECAR, "r", encoding="utf-8") as f:
        d = json.load(f)
    by_key = {}
    for c in d.get("cells", []):
        by_key[(c["family"], c["regime"], c["style"], c["policy"])] = c
    return by_key, file_sha16(FROZEN_NET_SIDECAR)


def run_policy_selfcheck(row, cfg):
    """Row 1: reproduce V4's own family x regime x style x policy cells via the
    UNMODIFIED bet2.evaluate_cells(), diff the named cells against the frozen V4
    numbers, then (S-22) regress ALL of P1-P7 per self-check group against the
    frozen net sidecar, hand-recompute means, and run the F12 seed scan."""
    r_col = cfg.get("r_col", DEFAULT_R_COL)
    min_episodes = cfg.get("min_episodes", DEFAULT_MIN_EPISODES)
    fdr_q = cfg.get("fdr_q", DEFAULT_FDR_Q)

    records = load_validation_trades(r_col=r_col)
    stats = dict(LAST_LOAD_STATS)
    main_cells = bet2.evaluate_cells(records, min_episodes=min_episodes)
    bh_correct(main_cells, q=fdr_q, min_episodes=min_episodes)

    # S-22: F9 split instrumentation.
    reuse_count, split_rec = record_split_use(
        row, "policy", r_col, stats["n_scored"], config_hash(cfg))

    by_key = {(c["family"], c["regime"], c["style"], c["policy"]): c for c in main_cells}
    check_rows = []
    all_match = True
    for chk in cfg["check_cells"]:
        key = (chk["family"], chk["regime"], chk["style"], chk["policy"])
        got = by_key.get(key)
        if got is None:
            all_match = False
            check_rows.append({**chk, "got_n": None, "got_mean": None, "got_ciLo": None,
                                "got_ciHi": None, "match": False})
            continue
        match = (
            got["n_val"] == chk["expect_n"]
            and abs(got["mean_val"] - chk["expect_mean"]) < 1e-3
            and abs(got["ciLo_val"] - chk["expect_ciLo"]) < 1e-2
            and abs(got["ciHi_val"] - chk["expect_ciHi"]) < 1e-2
        )
        all_match = all_match and match
        check_rows.append({**chk, "got_n": got["n_val"], "got_mean": got["mean_val"],
                            "got_ciLo": got["ciLo_val"], "got_ciHi": got["ciHi_val"], "match": match})

    # S-22: P1-P7 regression vs the frozen net sidecar (read-only).
    sidecar, sidecar_sha = _load_sidecar_cells()
    matrix_groups = []
    p1p7_all = True
    for chk in cfg["check_cells"]:
        fam, reg, sty = chk["family"], chk["regime"], chk["style"]
        policies = {}
        group_ok = True
        for pol in ("P1", "P2", "P3", "P4", "P5", "P6", "P7"):
            key = (fam, reg, sty, pol)
            got = by_key.get(key)
            sc = sidecar.get(key)
            if got is None or sc is None:
                policies[pol] = {"match": False, "reason": "missing cell",
                                 "got_n": got["n_val"] if got else None,
                                 "sidecar_n": sc["n_val"] if sc else None}
                group_ok = False
                continue
            m = (got["n_val"] == sc["n_val"]
                 and abs(got["mean_val"] - sc["mean_val"]) < 1e-9
                 and abs(got["ciLo_val"] - sc["ciLo_val"]) < 1e-9
                 and abs(got["ciHi_val"] - sc["ciHi_val"]) < 1e-9)
            group_ok = group_ok and m
            policies[pol] = {
                "got_n": got["n_val"], "sidecar_n": sc["n_val"],
                "got_mean": got["mean_val"], "sidecar_mean": sc["mean_val"],
                "got_ciLo": got["ciLo_val"], "sidecar_ciLo": sc["ciLo_val"],
                "got_ciHi": got["ciHi_val"], "sidecar_ciHi": sc["ciHi_val"],
                "verdict": got["verdict"], "match": m,
            }
        p1p7_all = p1p7_all and group_ok
        matrix_groups.append({"family": fam, "regime": reg, "style": sty,
                              "all_match": group_ok, "policies": policies})

    # S-22: hand arithmetic over all cells (independent mean recompute).
    ha = hand_arithmetic(main_cells, lambda c: (c["family"], c["regime"], c["style"], c["policy"]),
                         records)

    # S-22: F12 seed scan over ALL cells.
    maps = cell_month_maps(records, lambda r: (r["family"], r["regime"], r["style"], r["policy"]))
    verdicts = {(c["family"], c["regime"], c["style"], c["policy"]): c["verdict"]
                for c in main_cells}
    scan = seed_scan(maps, verdicts, min_episodes)
    scan_ok = len(scan["base_recompute_mismatches"]) == 0

    kept_raw = sum(1 for c in main_cells if c["verdict"] == "KEEP")
    kept_bh = sum(1 for c in main_cells if c["bh_verdict"] == "KEEP")

    lines = [
        f"n validation trades scored: {len(records):,}. Cells (family x regime x style x policy): {len(main_cells)}.",
        f"Raw KEEP: {kept_raw} - BH-adjusted KEEP: {kept_bh} (q={fdr_q}).",
        "",
        "## Harness self-check vs REPORT_EDGE_TABLE_V4_2026-09-26.md",
        "",
        "| family | regime | style | pol | V4 n | harness n | V4 mean | harness mean | V4 CI | harness CI | exact match |",
        "|---|---|---|---|---:|---:|---:|---:|---|---|:---:|",
    ]
    for cr in check_rows:
        v4_ci = f"[{cr['expect_ciLo']:+.3f}, {cr['expect_ciHi']:+.3f}]"
        h_ci = fmt_ci(cr["got_ciLo"], cr["got_ciHi"]) if cr["got_ciLo"] is not None else "n/a"
        h_mean = f"{cr['got_mean']:+.4f}" if cr["got_mean"] is not None else "n/a"
        lines.append(
            f"| {cr['family']} | {cr['regime']} | {cr['style']} | {cr['policy']} | "
            f"{cr['expect_n']:,} | {cr['got_n'] if cr['got_n'] is not None else 'MISSING'} | "
            f"{cr['expect_mean']:+.4f} | {h_mean} | {v4_ci} | {h_ci} | "
            f"{'YES' if cr['match'] else 'NO'} |"
        )
    lines += [
        "",
        f"**Self-check verdict: {'PASS - harness reproduces V4 exactly' if all_match else 'FAIL - see mismatches above'}**",
        "",
        "## P1-P7 regression vs frozen net sidecar (S-22 repair)",
        "",
        f"Sidecar: `design/data/EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json` "
        f"(sha16 {sidecar_sha}). All 7 policies x 3 self-check groups, exact n and "
        f"mean/CI within 1e-9.",
        "",
        "| family | regime | style | P1 | P2 | P3 | P4 | P5 | P6 | P7 | all |",
        "|---|---|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|",
    ]
    for g in matrix_groups:
        marks = []
        for pol in ("P1", "P2", "P3", "P4", "P5", "P6", "P7"):
            marks.append("OK" if g["policies"][pol]["match"] else "NO")
        lines.append(f"| {g['family']} | {g['regime']} | {g['style']} | " +
                     " | ".join(marks) + f" | {'OK' if g['all_match'] else 'NO'} |")
    lines += [
        "",
        f"**P1-P7 regression verdict: {'PASS' if p1p7_all else 'FAIL'}**",
        "",
        "## Hand arithmetic (S-22 repair)",
        "",
        f"Independent mean recompute over {ha['checked']} cells: max abs diff "
        f"{ha['max_abs_diff']:.3e} - {'PASS' if ha['all_match'] else 'FAIL'}.",
        "",
        seed_scan_md(scan),
        "",
        "## F9 split-reuse instrumentation (S-22 repair)",
        "",
        f"Validation split {VAL_START}+ scored; recorded scoring run #{reuse_count} against "
        f"this split (design/lab/split_usage.jsonl). The split was already reused across "
        f"configs #3-#10 (audit F9) - the reuse is instrumented, not hidden.",
        "",
        "## Caveats",
        "- This row is a harness self-check (reused, unmodified bet2.evaluate_cells + "
        "compute_block_bootstrap, same seed=42), not a new hypothesis test.",
        "- S-20 rules (CA quarantine, circuit roll, BZ exclusion) are NOT applied - the frozen "
        "engine state records them as tested-but-unapplied (S-21 evidence table gates 6-7).",
        f"- `{BANNER}`",
    ]
    write_result_md(row, cfg, "Entry styles E1/E2/E3 x regime (harness self-check + P1-P7 regression)", lines)

    # Ledger headline = the first check cell.
    first = check_rows[0]
    if first["got_n"] is not None:
        got_cell = by_key[(first["family"], first["regime"], first["style"], first["policy"])]
        append_ledger(row, cfg, got_cell["n_val"], got_cell["mean_val"], got_cell["ciLo_val"],
                      got_cell["ciHi_val"], got_cell["verdict"], got_cell["bh_verdict"], extra={
                          "study": "policy",
                          "session_min": stats["session_min"], "session_max": stats["session_max"],
                          "split_reuse_count": reuse_count,
                          "p1p7_all_match": p1p7_all,
                          "hand_arithmetic_max_abs_diff": ha["max_abs_diff"],
                          "seed_scan": {s: scan["keep_counts"][s] for s in scan["keep_counts"]},
                          "seed_scan_flips_out": {k: len(v) for k, v in scan["flips_out_vs_base"].items()},
                          "seed_scan_flips_in": {k: len(v) for k, v in scan["flips_in_vs_base"].items()},
                      })
    else:
        append_ledger(row, cfg, 0, None, None, None, "INSUFFICIENT", "INSUFFICIENT", extra={
            "study": "policy", "session_min": stats["session_min"],
            "session_max": stats["session_max"], "split_reuse_count": reuse_count})
    payload = {
        "row": row, "study": "policy", "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "engine": ENGINE_TAG, "banner": BANNER,
        "config_path": cfg["_config_path"], "config_hash": config_hash(cfg),
        "split": split_rec, "split_reuse_count": reuse_count,
        "session_min": stats["session_min"], "session_max": stats["session_max"],
        "n_val_scored": stats["n_scored"],
        "tally": {"KEEP": kept_raw,
                  "REJECT": sum(1 for c in main_cells if c["verdict"] == "REJECT"),
                  "INSUFFICIENT": sum(1 for c in main_cells if c["verdict"] == "INSUFFICIENT"),
                  "cells_total": len(main_cells)},
        "check_cells": check_rows,
        "p1p7_matrix": {"groups": matrix_groups, "all_match": p1p7_all,
                        "sidecar": os.path.relpath(FROZEN_NET_SIDECAR, ROOT),
                        "sidecar_sha16": sidecar_sha},
        "hand_arithmetic": ha,
        "seed_scan": scan,
        "cells": main_cells,
        "no_promotion": "research only; no family/risk/badge promotion",
    }
    write_out_json(cfg, payload)
    return (all_match and p1p7_all and ha["all_match"] and scan_ok), check_rows


def run_overlay_study(row, cfg):
    """S-22 repair: real overlay execution via tools/lab_overlays.py (the old
    stub is gone). R-based metrics + a no-look-ahead perturbation test.

    exit knowledge-time approximation (disclosed): exit_date = next business day
    at entry_date + hold_days + 2 sessions; the +2 buffer makes outcomes known
    LATER than they truly were (conservative for no-look-ahead). NSE holidays are
    not modelled - the buffer is the guard."""
    import numpy as np  # available via the engine stack
    import pandas as pd

    r_col = cfg.get("r_col", DEFAULT_R_COL)
    stride = int(cfg.get("sample_stride", 20))
    records = load_validation_trades(r_col=r_col, extra_cols=["hold_days"])
    stats = dict(LAST_LOAD_STATS)

    sample = records[::stride]
    n_sample_raw = len(sample)
    keep_rows = []
    skipped_hold = 0
    for r in sample:
        if r.get("hold_days") is None:
            skipped_hold += 1
            continue
        keep_rows.append(r)
    n_used = len(keep_rows)

    entry = np.array([r["session"] for r in keep_rows], dtype="datetime64[D]")
    hold = np.array([int(r["hold_days"]) for r in keep_rows], dtype="int64")
    exit_ = np.busday_offset(entry, hold + 2, roll="forward")

    df = pd.DataFrame({
        "symbol": [r["sym"] for r in keep_rows],
        "entry_date": pd.to_datetime(entry),
        "exit_date": pd.to_datetime(exit_),
        "r_net": [float(r["net_r"]) for r in keep_rows],
        "family": [r["family"] for r in keep_rows],
        "regime": [r["regime"] for r in keep_rows],
        "style": [r["style"] for r in keep_rows],
        "policy": [r["policy"] for r in keep_rows],
    })

    overlay_path = os.path.join(TOOLS_DIR, "lab_overlays.py")
    if not os.path.exists(overlay_path):
        print(f"FAIL-CLOSED: {overlay_path} does not exist. Overlay studies need "
              f"`overlay(trades_df) -> trades_df` from tools/lab_overlays.py.",
              file=sys.stderr)
        sys.exit(3)
    import lab_overlays  # noqa: E402
    fn_name = cfg["overlay_fn"]
    if not hasattr(lab_overlays, fn_name):
        print(f"FAIL-CLOSED: lab_overlays.{fn_name} not found.", file=sys.stderr)
        sys.exit(3)
    fn = getattr(lab_overlays, fn_name)
    params = cfg.get("params", {})
    print(f"  overlay: lab_overlays.{fn_name}({params}) on {n_used:,} rows "
          f"(stride {stride} of {stats['n_scored']:,} validation trades)")

    df2 = fn(df, **params)
    for col in ("size_mult", "r_weighted"):
        if col not in df2.columns:
            print(f"FAIL-CLOSED: overlay result lacks required column {col!r}.",
                  file=sys.stderr)
            sys.exit(3)

    rw = df2["r_weighted"].to_numpy(dtype=float)
    sm = df2["size_mult"].to_numpy(dtype=float)
    rn = df2["r_net"].to_numpy(dtype=float)
    ent = df2["entry_date"]
    ext = df2["exit_date"]
    n = len(df2)
    n_skipped = int((sm == 0).sum())
    blocked_frac = (n_skipped / n) if n else None
    sum_r = float(rw.sum())
    mean_r = sum_r / n if n else None
    mean_r_net = float(rn.mean()) if n else None
    hit_rate = float((rw > 0).mean()) if n else None
    mean_size = float(sm.mean()) if n else None
    # max drawdown in R, exit-ordered cumulative
    order = np.argsort(ext.to_numpy(dtype="datetime64[D]"), kind="stable")
    cum = np.cumsum(rw[order])
    if len(cum):
        dd = cum - np.maximum.accumulate(cum)
        max_dd = float(dd.min())
    else:
        max_dd = None
    # month-block CI on r_weighted by entry month
    mm = defaultdict(list)
    for m, v in zip(ent.dt.strftime("%Y-%m"), rw):
        mm[m].append(float(v))
    mean2, ci_lo, ci_hi, _ = bet2.compute_block_bootstrap(mm)

    # S-22 no-look-ahead perturbation test.
    T0 = ent.median()
    mask = (ext > T0).to_numpy()
    dfp = df.copy()
    dfp.loc[mask, "r_net"] = -dfp.loc[mask, "r_net"].abs() - 5.0
    df2p = fn(dfp, **params)
    smp = df2p["size_mult"].to_numpy(dtype=float)
    pre = (ent <= T0).to_numpy()
    nla_violations = int((np.abs(sm[pre] - smp[pre]) > 1e-12).sum())
    nla_compared = int(pre.sum())
    nla = {
        "cutoff": str(pd.Timestamp(T0).date()),
        "perturbed_rows": int(mask.sum()),
        "compared_rows": nla_compared,
        "violations": nla_violations,
        "delta_mean_r_weighted": float(smp[pre].size and
                                       (float(df2p["r_weighted"].to_numpy(dtype=float)[pre].mean())
                                        - float(rw[pre].mean()))),
        "rule": ("outcomes of trades exiting after the cutoff were replaced "
                 "(-abs(r)-5); size_mult decisions for entries at/before the "
                 "cutoff must be identical (no look-ahead)"),
    }

    reuse_count, split_rec = record_split_use(
        row, "overlay", r_col, stats["n_scored"], config_hash(cfg))

    verdict = "TEST-OK" if nla_violations == 0 else "TEST-VIOLATION"
    body = [
        f"Overlay: `lab_overlays.{fn_name}` params {params}. Sample: every {stride}th "
        f"validation trade ({n_used:,} of {stats['n_scored']:,}; {skipped_hold:,} rows "
        f"skipped for missing hold_days).",
        "",
        "| metric | value |",
        "|---|---:|",
        f"| n rows | {n:,} |",
        f"| skipped by overlay (size_mult=0) | {n_skipped:,} |",
        f"| sum r_weighted | {sum_r:+.4f} R |",
        f"| mean r_weighted | {mean_r:+.4f} R |",
        f"| mean r_net (no overlay) | {mean_r_net:+.4f} R |",
        f"| hit rate (r_weighted>0) | {hit_rate:.1%} |",
        f"| mean size_mult | {mean_size:.4f} |",
        f"| max drawdown (exit-ordered cum R) | {max_dd:+.4f} R |",
        f"| month-block 90% CI on mean r_weighted | {fmt_ci(ci_lo, ci_hi)} |",
        "",
        "## Behavioral finding (recorded, not smoothed)",
        "",
        f"The overlay blocked {n_skipped:,}/{n:,} entries ({blocked_frac:.1%}). Read at "
        "code level (lab_overlays.circuit_breaker; NOT modified by S-22): once a >=3-loss "
        "streak occurs, every subsequent loss exit while the streak is alive re-arms the "
        "cooldown (lock_release_session_count = len(seen_dates) + cooldown_sessions), so on "
        "a tape with frequent losses the lock is effectively sticky. Whether that is "
        "intended (hard breaker) or a defect is OPEN - recorded, not fixed, not smoothed.",
        "",
        "## No-look-ahead perturbation test (S-22 repair)",
        "",
        f"Cutoff {nla['cutoff']}; {nla['perturbed_rows']:,} rows perturbed; "
        f"{nla['compared_rows']:,} decisions compared; violations: **{nla_violations}** "
        f"-> {'PASS' if nla_violations == 0 else 'FAIL'}.",
        "",
        "## F9 split-reuse instrumentation (S-22 repair)",
        "",
        f"Validation split {VAL_START}+ scored; recorded scoring run #{reuse_count} against "
        f"this split (design/lab/split_usage.jsonl).",
        "",
        "## Caveats",
        "- Overlay test only - not a product verdict, not a promotion. R-based metrics; "
        "no equity/rupee curve exists on this tape.",
        "- exit_date is approximated as entry + hold_days + 2 business days (NSE holidays "
        "not modelled; the +2 buffer delays outcome knowledge - conservative direction).",
        "- Sample = deterministic stride over the validation loader order (documented, "
        "reproducible); full-tape overlay runs are a later, heavier step.",
        "- S-20 rules NOT applied (frozen engine state).",
        f"- `{BANNER}`",
    ]
    write_result_md(row, cfg, f"Overlay test: {fn_name} (S-22)", body)
    append_ledger(row, cfg, n, mean_r, ci_lo, ci_hi, verdict, "n/a", extra={
        "study": "overlay", "overlay_fn": fn_name, "params": params,
        "session_min": stats["session_min"], "session_max": stats["session_max"],
        "split_reuse_count": reuse_count,
        "n_sample_raw": n_sample_raw, "n_skipped_hold": skipped_hold,
        "sample_stride": stride, "n_skipped_by_overlay": n_skipped,
        "blocked_frac": blocked_frac,
        "max_drawdown_R": max_dd, "hit_rate": hit_rate, "mean_size_mult": mean_size,
        "no_look_ahead_violations": nla_violations,
    })
    payload = {
        "row": row, "study": "overlay", "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "engine": ENGINE_TAG, "banner": BANNER,
        "config_path": cfg["_config_path"], "config_hash": config_hash(cfg),
        "split": split_rec, "split_reuse_count": reuse_count,
        "session_min": stats["session_min"], "session_max": stats["session_max"],
        "n_val_scored": stats["n_scored"],
        "overlay_fn": fn_name, "params": params,
        "sample_stride": stride, "n_sample_raw": n_sample_raw,
        "n_skipped_hold": skipped_hold, "n_used": n,
        "metrics": {"n": n, "n_skipped": n_skipped, "blocked_frac": blocked_frac,
                    "sum_r_weighted": sum_r,
                    "mean_r_weighted": mean_r, "mean_r_net": mean_r_net,
                    "hit_rate": hit_rate, "mean_size_mult": mean_size,
                    "max_drawdown_R": max_dd, "ciLo": ci_lo, "ciHi": ci_hi},
        "no_look_ahead": nla,
        "r_net": [float(x) for x in rn],
        "size_mult": [float(x) for x in sm],
        "r_weighted": [float(x) for x in rw],
        "entry_date": [str(pd.Timestamp(x).date()) for x in ent],
        "exit_date": [str(pd.Timestamp(x).date()) for x in ext],
        "no_promotion": "research only; overlay test, not a promotion",
    }
    write_out_json(cfg, payload)
    return nla_violations == 0


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--row", type=int, required=True)
    ap.add_argument("--config", default=None)
    ap.add_argument("--out", default=None, help="write the full result JSON here (S-22)")
    args = ap.parse_args()

    cfg = load_config(args.row, args.config)
    if args.out:
        cfg["_out"] = os.path.abspath(args.out)
    study_type = cfg.get("type")
    print(f"# lab_harness - row {args.row} ({study_type}) - {BANNER}")

    if study_type == "cell":
        run_cell_study(args.row, cfg)
    elif study_type == "policy":
        ok, _ = run_policy_selfcheck(args.row, cfg)
        if not ok:
            print("SELF-CHECK FAILED - recorded honestly (see result md / ledger).",
                  file=sys.stderr)
            return 1
    elif study_type == "overlay":
        ok = run_overlay_study(args.row, cfg)
        if not ok:
            print("OVERLAY NO-LOOK-AHEAD VIOLATION - recorded honestly.",
                  file=sys.stderr)
            return 1
    else:
        print(f"FAIL-CLOSED: unknown study type {study_type!r} in config.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
