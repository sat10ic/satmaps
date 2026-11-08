#!/usr/bin/env python
"""tools/s21_freeze_validation.py - build-graph node S-21, step E7 (engine lane).

E7  Freeze config/code/input hashes BEFORE evaluating the untouched validation
    set; run ONE validation pass; run leakage-shift + replay checks.
    E8 is PREPARED here (evidence table + recommendation in the receipt); the
    gates.json stamp decision belongs to the owner/orchestrator. This tool NEVER
    writes config/gates.json and never promotes anything.

SPEC BASIS (read, quoted, not invented)
---------------------------------------
design/ENGINE_CORE_AUDIT_2026-09-27.md sec.9 item 7:
  "Freeze the new config as a version, run it once on validation, and run the
   sec.11.2 leakage-shift test and a replay spot-check. Only then stamp
   gates.json v2."
design/SATMAPS_V1_CONSOLIDATED_SPEC_2026-09-28.md sec.5:
  "(E7) freeze config, one untouched validation pass, leakage-shift and replay
   checks; (E8) only then version/stamp gates.json and request owner gate
   approval."
design/HANDOFF_CODING_AGENT_2026-10-04.md S21 runbook:
  "Freeze config/code/input hashes before evaluating the untouched validation
   set. Record what was frozen and how holdout was kept untouched. Execute one
   validation pass with leakage-shift/replay checks. Do not tune after seeing
   results then relabel the same data untouched."
design/SATMAPS_MASTER_SPEC_2026-09-26.md sec.11.2:
  "Leakage test: shifting events one session earlier must not change any
   simulator result dated before the original effectiveSession."

WHAT EACH STEP DOES
-------------------
freeze : sha256 + size + mtime of the frozen set (config, counter, engine code,
         inputs, S-18/S-19/S-20 evidence artifacts) -> S21_FREEZE_SNAPSHOT.
         Written BEFORE the pass; re-verified before and after the pass.
pass   : ONE invocation of the frozen engine (tools/build_edge_table_v2.py,
         --r-col net_r_floored --counter keep) on the frozen trades parquet.
         The produced sidecar is compared cell-for-cell against the frozen S-18
         net-R sidecar (a reproducibility check, not a new decision). Single
         pass; no tuning after seeing results; --counter keep so the append-only
         CONFIG_COUNTER does not register a new config.
checks : (A) replay spot-check - sampled recorded trades recomputed from the raw
             panel with tools/trade_sim (imported, not reimplemented): fill,
             exit, rule, reason, net R must reproduce the recorded row.
         (B) leakage-shift - engine adaptation of the master-spec test:
             B1: shifting a signal one session earlier must not change any
                 episode-dedup decision for a signal dated before it (the
                 simulator's only cross-signal coupling), verified by replaying
                 tools/trade_sim.should_dedup_episode on sampled streams.
             B2: outcome sensitivity - recompute a shifted signal's outcomes
                 (t-1) with trade_sim.simulate_one and record the direction
                 versus the recorded t outcomes; every produced row must be
                 dated t-1 (no result is manufactured before the shifted date).

Honesty notes: no check here re-runs the 10 detectors (code-read only, audit
sec.2); corporate actions (F7), the circuit roll (F8) and BZ (F11) are S-20
scope and are NOT applied to a cell rebuild here; the audit's BH 44-vs-38 and
Holm 0-vs-5 reconciliation stays OPEN (S-19). Contradictions are recorded, not
smoothed. Stdlib + numpy + pandas + pyarrow only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import trade_sim  # noqa: E402  (read-only import; the frozen simulator)

DATA = os.path.join(ROOT, "design", "data")
TMP = os.path.join(ROOT, "tmp")
IST = timezone(timedelta(hours=5, minutes=30))
DATE = "2026-10-04"
ATTR = "attr-satmaps-s21-freeze-validation-20261004-sub01"
K_ADR = 0.10                       # tools/derive_r_clean.py K_ADR (DEC-031)
VAL_START = "2020-01-01"

TRADES = os.path.join(ROOT, "history", "trades_16y_r_clean.parquet")
PANEL = os.path.join(ROOT, "history", "panel_16y.parquet")
SIGNALS = os.path.join(ROOT, "history", "signals_16y.parquet")
GATES = os.path.join(ROOT, "config", "gates.json")
NET_SIDECAR = os.path.join(DATA, "EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json")

SNAP_PATH = os.path.join(DATA, f"S21_FREEZE_SNAPSHOT_{DATE}.json")
PASS_PATH = os.path.join(DATA, f"S21_VALIDATION_PASS_{DATE}.json")
PASS_SIDECAR_PATH = os.path.join(DATA, f"S21_VALIDATION_PASS_SIDECAR_{DATE}.json")
REPLAY_PATH = os.path.join(DATA, f"S21_REPLAY_CHECK_{DATE}.json")
LEAK_PATH = os.path.join(DATA, f"S21_LEAKAGE_SHIFT_{DATE}.json")

PASS_SIDECAR_TMP = os.path.join(TMP, f"S21_validation_pass_sidecar_{DATE}.json")
PASS_REPORT_TMP = os.path.join(TMP, f"S21_validation_pass_report_{DATE}.md")
PASS_RUN_TMP = os.path.join(TMP, f"S21_validation_pass_run_{DATE}.json")
PASS_CONSOLE_TMP = os.path.join(TMP, f"S21_validation_pass_console_{DATE}.txt")

GATES_SHA_S18_RECEIPT = "ecae99a6ff5bd81dd3cd673fac70a15039e79c9a17c365cd31e5d2ad591297c7"

FREEZE_SET = [
    ("config", "config/gates.json"),
    ("config_counter", "design/data/CONFIG_COUNTER.json"),
    ("code", "tools/trade_sim.py"),
    ("code", "tools/build_edge_table_v2.py"),
    ("code", "tools/derive_r_clean.py"),
    ("code", "tools/rebuild_s18_net_r_cells.py"),
    ("code", "tools/s19_cost_ladder_era.py"),
    ("code", "tools/s19_e2b_next_open.py"),
    ("code", "tools/s20_corporate_actions.py"),
    ("code", "tools/s20_circuit_rules.py"),
    ("code", "tools/s21_freeze_validation.py"),
    ("input", "history/trades_16y_r_clean.parquet"),
    ("input", "history/panel_16y.parquet"),
    ("input", "history/signals_16y.parquet"),
    ("artifact", "design/data/EDGE_TABLE_V2_CELLS.json"),
    ("artifact", "design/data/EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json"),
    ("artifact", "design/data/EDGE_TABLE_V2_NET_R_DIFF_2026-10-04.json"),
    ("artifact", "design/data/EDGE_TABLE_V2_COST_LADDER_2026-10-04.json"),
    ("artifact", "design/data/EDGE_TABLE_V2_ERA_MULTIPLICITY_2026-10-04.json"),
    ("artifact", "design/data/E2B_NEXT_OPEN_2026-10-04.json"),
    ("artifact", "design/data/S20_CORP_ACTION_QUARANTINE_2026-10-04.json"),
    ("artifact", "design/data/S20_CIRCUIT_BZ_2026-10-04.json"),
]

FROZEN_CONFIG = {
    "name": "satmaps-engine corrected-v2 candidate (S-18..S-20 composite)",
    "admission_column": "net_r_floored",
    "cost_form": ("net_r = gross_r - (0.35% + 2 x bucket slippage) x fill/(fill-stop); "
                  "0.10-ADR risk floor (K_ADR=0.10, DEC-031)"),
    "engine_keep_rule": "ciLo_val > 0 AND n_val >= 250 on the frozen 2020-01-01+ split",
    "s19_overlay_rules": ("E3: discovery mean > 0 AND both validation sub-era means > 0; "
                          "BH q=0.10 with correlated (family, regime, style) policy variants "
                          "collapsed into one finding; Holm reported beside it"),
    "s20_rules": ("E5: corporate-action quarantine branch (fetch FAILED spot verification; "
                  "adjustment_applied=false, quarantine log with +/-60-session window, "
                  "exclusions NOT yet applied to a cell rebuild); E6: locked exit bar "
                  "(h==l at/below stop) rolls to the next tradable open (70-session bound), "
                  "BZ series excluded, BE kept"),
    "gates_json_state": ("v1 (gross r_geo) - UNTOUCHED by S-21. The E8 stamp decision "
                         "(version/stamp vs retain NOT SAFE) is prepared in the receipt "
                         "and adjudicated by the owner/orchestrator."),
}


def now_ist() -> str:
    return datetime.now(IST).isoformat(timespec="seconds")


def sha256_file(path: str, bufsize: int = 1 << 22) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(bufsize)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def norm_sha(obj: dict, drop=("generated",)) -> str:
    d = {k: v for k, v in obj.items() if k not in drop}
    return hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def write_json(path: str, obj: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, ensure_ascii=True)


def _f(x):
    """pandas NaN/None -> None; else float."""
    if x is None:
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if not np.isfinite(v) else v


# ---------------------------------------------------------------------------
# step 1: freeze
# ---------------------------------------------------------------------------

def do_freeze() -> int:
    files = []
    for kind, rel in FREEZE_SET:
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            files.append({"kind": kind, "path": rel, "missing": True})
            continue
        st = os.stat(p)
        files.append({
            "kind": kind, "path": rel, "sha256": sha256_file(p),
            "size_bytes": st.st_size,
            "mtime": datetime.fromtimestamp(st.st_mtime, IST).isoformat(timespec="seconds"),
        })
    gates_rec = next((r for r in files if r.get("path") == "config/gates.json"), {})
    prev_cmp = {"previous_snapshot": None, "changed_since_previous": None}
    if os.path.exists(SNAP_PATH):
        try:
            with open(SNAP_PATH, encoding="utf-8") as f:
                prev = json.load(f)
            prev_by = {r["path"]: r.get("sha256") for r in prev.get("files", []) if not r.get("missing")}
            changed = sorted(r["path"] for r in files
                             if not r.get("missing") and prev_by.get(r["path"]) != r["sha256"])
            prev_cmp = {"previous_snapshot": os.path.relpath(SNAP_PATH, ROOT),
                        "changed_since_previous": changed}
        except Exception as e:  # noqa: BLE001
            prev_cmp = {"previous_snapshot": "unreadable", "error": str(e)}
    snap = {
        "attribution_id": ATTR,
        "node": "S-21",
        "step": "E7-freeze",
        "generated": now_ist(),
        "purpose": ("freeze config/code/input hashes BEFORE the one untouched validation "
                    "pass (audit sec.9 item 7; consolidated spec sec.5 E7)"),
        "validation_split": {
            "val_start": VAL_START, "min_episodes": 250, "conf_level": 0.90,
            "n_bootstrap": 2000, "seed": 42, "bootstrap_block": "calendar month",
        },
        "holdout_statement": (
            "The validation split is sessions >= 2020-01-01 of the frozen trades parquet "
            "(2,971,234 trades). It was NOT re-tuned after this freeze: every rule choice "
            "(net_r_floored column, keep rule, cost ladder, era/BH overlay, CA quarantine, "
            "circuit roll, BZ exclusion) was fixed in S-18/S-19/S-20 BEFORE this snapshot; "
            "the E7 pass is a single recorded run of the frozen engine on the frozen "
            "inputs. Caveat, recorded not smoothed (audit F9): the split was already "
            "reused across earlier engine runs (configs #3-#9); 'untouched' here means "
            "no tuning after THIS freeze, not virgin data."),
        "frozen_config": FROZEN_CONFIG,
        "gates_json_not_modified": (
            "config/gates.json is hashed as evidence only. S-21 does not version, modify "
            "or re-stamp it; the E8 stamp decision is prepared for the owner/orchestrator."),
        "files": files,
        "cross_checks": {
            "gates_json_sha256_expected_from_s18_receipt": GATES_SHA_S18_RECEIPT,
            "gates_json_match": bool(gates_rec.get("sha256") == GATES_SHA_S18_RECEIPT),
        },
        "previous_snapshot_compare": prev_cmp,
        "no_promotion": ("No family/risk/badge promotion anywhere; no spec_loop --record; "
                         "engine lane only."),
    }
    write_json(SNAP_PATH, snap)
    n_missing = sum(1 for r in files if r.get("missing"))
    print(f"[freeze] wrote {os.path.relpath(SNAP_PATH, ROOT)} "
          f"({len(files)} files, {n_missing} missing)")
    print(f"[freeze] gates.json sha256 = {gates_rec.get('sha256')} "
          f"(match S-18 receipt: {snap['cross_checks']['gates_json_match']})")
    return 0


# ---------------------------------------------------------------------------
# step 2: ONE untouched validation pass
# ---------------------------------------------------------------------------

def do_pass() -> int:
    with open(SNAP_PATH, encoding="utf-8") as f:
        snap = json.load(f)
    snap_by_path = {r["path"]: r for r in snap["files"] if not r.get("missing")}

    pre = {}
    for rel in ["config/gates.json", "history/trades_16y_r_clean.parquet",
                "history/panel_16y.parquet", "history/signals_16y.parquet",
                "tools/build_edge_table_v2.py", "tools/trade_sim.py",
                "design/data/EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json"]:
        cur = sha256_file(os.path.join(ROOT, rel))
        exp = snap_by_path[rel]["sha256"]
        pre[rel] = {"sha256": cur, "unchanged_since_freeze": cur == exp}

    cmd = [sys.executable, os.path.join("tools", "build_edge_table_v2.py"),
           "--trades", os.path.join("history", "trades_16y_r_clean.parquet"),
           "--r-col", "net_r_floored", "--counter", "keep",
           "--sidecar", PASS_SIDECAR_TMP, "--report", PASS_REPORT_TMP,
           "--out", PASS_RUN_TMP]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    dur = time.time() - t0
    with open(PASS_CONSOLE_TMP, "w", encoding="utf-8") as f:
        f.write("$ " + " ".join(cmd) + "\n\n--- stdout ---\n" + proc.stdout +
                "\n--- stderr ---\n" + proc.stderr)

    if proc.returncode != 0:
        print(f"[pass] engine FAILED rc={proc.returncode}; console: {PASS_CONSOLE_TMP}")
        write_json(PASS_PATH, {"attribution_id": ATTR, "node": "S-21", "step": "E7-pass",
                               "generated": now_ist(), "exit_code": proc.returncode,
                               "command": cmd, "duration_s": round(dur, 1),
                               "console": os.path.relpath(PASS_CONSOLE_TMP, ROOT),
                               "status": "FAILED - no pass recorded"})
        return 1

    with open(PASS_SIDECAR_TMP, encoding="utf-8") as f:
        sidecar = json.load(f)
    with open(NET_SIDECAR, encoding="utf-8") as f:
        frozen = json.load(f)
    cells = {(c["family"], c["regime"], c["style"], c["policy"]): c for c in sidecar["cells"]}
    fcells = {(c["family"], c["regime"], c["style"], c["policy"]): c for c in frozen["cells"]}
    keys = sorted(set(cells) | set(fcells))
    mism = []
    max_diffs = {"n_val": 0, "mean_val": 0.0, "ciLo_val": 0.0, "ciHi_val": 0.0}
    for k in keys:
        a, b = cells.get(k), fcells.get(k)
        if a is None or b is None:
            mism.append({"cell": list(k), "reason": "cell only in one file"})
            continue
        if int(a["n_val"]) != int(b["n_val"]) or a["verdict"] != b["verdict"]:
            mism.append({"cell": list(k), "reason": "n_val/verdict",
                         "pass": [a["n_val"], a["verdict"]], "frozen": [b["n_val"], b["verdict"]]})
        max_diffs["mean_val"] = max(max_diffs["mean_val"], abs(a["mean_val"] - b["mean_val"]))
        max_diffs["ciLo_val"] = max(max_diffs["ciLo_val"], abs(a["ciLo_val"] - b["ciLo_val"]))
        max_diffs["ciHi_val"] = max(max_diffs["ciHi_val"], abs(a["ciHi_val"] - b["ciHi_val"]))

    # copy the pass sidecar verbatim into design/data (dated deliverable)
    with open(PASS_SIDECAR_TMP, "rb") as f:
        raw = f.read()
    with open(PASS_SIDECAR_PATH, "wb") as f:
        f.write(raw)

    post = {}
    for rel in ["config/gates.json", "history/trades_16y_r_clean.parquet"]:
        cur = sha256_file(os.path.join(ROOT, rel))
        post[rel] = {"sha256": cur, "unchanged_since_freeze": cur == snap_by_path[rel]["sha256"]}

    rec = {
        "attribution_id": ATTR, "node": "S-21", "step": "E7-pass",
        "generated": now_ist(),
        "single_pass": True,
        "pass_count": 1,
        "command": " ".join(cmd),
        "cwd": ROOT,
        "exit_code": proc.returncode,
        "duration_s": round(dur, 1),
        "console": os.path.relpath(PASS_CONSOLE_TMP, ROOT),
        "sidecar_path": os.path.relpath(PASS_SIDECAR_PATH, ROOT),
        "sidecar_sha256": hashlib.sha256(raw).hexdigest(),
        "sidecar_normalized_sha256": norm_sha(sidecar),
        "tally": sidecar["tally"],
        "cells_total": len(sidecar["cells"]),
        "frozen_net_sidecar": os.path.relpath(NET_SIDECAR, ROOT),
        "frozen_compare": {
            "cells_equal": len(keys) - len(mism),
            "cells_total": len(keys),
            "n_val_verdict_equal": all(m["reason"] != "n_val/verdict" for m in mism),
            "max_abs_diffs": max_diffs,
            "mismatches": mism[:25],
        },
        "pre_pass_hash_reverify": pre,
        "post_pass_hash_reverify": post,
        "no_tuning_statement": ("This is the single frozen-config validation pass. Its "
                                "results were not used to change any rule; nothing was "
                                "tuned after seeing them. --counter keep: no new config "
                                "registered in CONFIG_COUNTER.json."),
        "no_promotion": "gates.json untouched; no family/risk/badge promotion.",
    }
    write_json(PASS_PATH, rec)
    print(f"[pass] rc={proc.returncode} dur={dur:.0f}s tally={sidecar['tally']}")
    print(f"[pass] frozen-compare equal {rec['frozen_compare']['cells_equal']}/{len(keys)}; "
          f"max diffs {max_diffs}")
    return 0


# ---------------------------------------------------------------------------
# step 3: replay + leakage-shift checks
# ---------------------------------------------------------------------------

TRADE_COLS = ["sym", "session", "family", "style", "policy", "trigger", "stop", "fill",
              "exit", "exit_rule", "reason", "hold_days", "open", "adr20", "adtv_cr",
              "rs63_pctile", "partial_price", "partial_idx", "gross_r", "net_r",
              "net_r_floored", "row_status"]
PANEL_COLS = ["date", "sym", "o", "h", "l", "c", "ema10", "adtv20_inr"]


def sample_trades(n_per_rg: int = 12) -> pd.DataFrame:
    pf = pq.ParquetFile(TRADES)
    frames = []
    for rg in range(pf.num_row_groups):
        df = pf.read_row_group(rg, columns=TRADE_COLS).to_pandas()
        df = df[(df["row_status"] == "") & (~df["open"].astype(bool))]
        if len(df) == 0:
            continue
        stride = max(1, len(df) // n_per_rg)
        frames.append(df.iloc[::stride].head(n_per_rg))
    out = pd.concat(frames, ignore_index=True)
    return out


def load_panel_syms(syms) -> dict:
    tab = pq.read_table(PANEL, columns=PANEL_COLS, filters=[("sym", "in", sorted(syms))])
    df = tab.to_pandas()
    df["date"] = df["date"].astype(str).str[:10]
    by_sym: dict = {}
    for sym, g in df.groupby("sym", sort=False):
        by_sym[str(sym).upper()] = {
            r["date"]: {"o": _f(r["o"]), "h": _f(r["h"]), "l": _f(r["l"]), "c": _f(r["c"]),
                        "ema10": _f(r["ema10"]), "adtv20_inr": _f(r["adtv20_inr"])}
            for r in g.to_dict("records")}
    return by_sym


def build_bars(series: dict, t: str, sig_bar: dict) -> list:
    days = sorted(series.keys())
    if t not in series:
        return None
    i0 = days.index(t)
    fwd = days[i0 + 1: i0 + 1 + trade_sim.HORIZON]
    bars = []
    prev_c = sig_bar["c"]
    for d in fwd:
        row = series[d]
        c = row.get("c")
        gap = None
        if prev_c not in (None, 0) and c is not None:
            gap = (c - prev_c) / prev_c * 100.0
        bars.append({"d": d, "o": row.get("o"), "h": row.get("h"), "l": row.get("l"),
                     "c": c, "ema10": row.get("ema10"), "gap": gap,
                     "struct_lo": None, "sma10": None})
        if c is not None:
            prev_c = c
    return bars


def recompute_net(fill, stop, adr, adtv, res) -> dict:
    risk = fill - stop
    out = {"open": res["open"], "rule": res["rule"], "reason": res["reason"]}
    if res["open"]:
        return out
    fp = res["final_price"]
    if res["partial_price"] is not None and res["partial_frac"]:
        frac_p = res["partial_frac"]
        frac_f = 1.0 - frac_p
        gross = frac_p * (res["partial_price"] - fill) / risk + frac_f * (fp - fill) / risk
    else:
        gross = (fp - fill) / risk
    sl = trade_sim.slippage_per_side(adtv) * 2 + trade_sim.ROUND_TRIP_COST
    net = gross - sl * (fill / risk)
    adr_price = adr * fill / 100.0 if adr is not None else None
    risk_adr = (risk / adr_price) if (adr_price and adr_price > 0) else None
    passes = risk_adr is not None and np.isfinite(risk_adr) and risk_adr >= K_ADR
    out.update({"exit": fp, "gross_r": gross, "net_r": net,
                "risk_adr": risk_adr, "net_r_floored": net if passes else None,
                "hold_days": res["final_idx"] - (res.get("entry_idx", 0))})
    return out


def replay_one(row: dict, by_sym: dict) -> dict:
    sym = str(row["sym"]).upper()
    t = str(row["session"])[:10]
    series = by_sym.get(sym)
    if not series or t not in series:
        return {"sym": sym, "session": t, "style": row["style"], "policy": row["policy"],
                "skipped": "panel series/day missing"}
    sr = series[t]
    sig_bar = {"o": sr["o"], "h": sr["h"], "l": sr["l"], "c": sr["c"], "struct_lo": None}
    adr = _f(row["adr20"])
    adtv = _f(row["adtv_cr"])
    if adtv is None and sr.get("adtv20_inr") is not None:
        adtv = sr["adtv20_inr"] / 1e7
    bars = build_bars(series, t, sig_bar)
    if bars is None or not bars:
        return {"sym": sym, "session": t, "style": row["style"], "policy": row["policy"],
                "skipped": "no forward bars"}
    style, policy = row["style"], row["policy"]
    trigger = _f(row["trigger"])
    stop = _f(row["stop"])
    fill, entry_idx = trade_sim.fill_price(style, bars, trigger, adr, sig_bar)
    rec = {"sym": sym, "session": t, "style": style, "policy": policy,
           "trigger": trigger, "stop": stop, "fill": fill, "entry_idx": entry_idx}
    if fill is None:
        rec["recomputed"] = {"fill": None}
        rec["recorded"] = {"fill": _f(row["fill"])}
        rec["fill_match"] = _f(row["fill"]) is None
        return rec
    res = trade_sim.run_policy(policy, style, bars, entry_idx, fill, stop,
                               struct_lo_init=None, partials=None)
    res["entry_idx"] = entry_idx
    comp = recompute_net(fill, stop, adr, adtv, res)
    rec["recomputed"] = comp
    rec["recorded"] = {"fill": _f(row["fill"]), "exit": _f(row["exit"]),
                       "exit_rule": row["exit_rule"], "reason": row["reason"],
                       "gross_r": _f(row["gross_r"]), "net_r": _f(row["net_r"]),
                       "net_r_floored": _f(row["net_r_floored"]),
                       "hold_days": (None if pd.isna(row["hold_days"]) else int(row["hold_days"]))}
    r = rec["recorded"]
    rec["fill_match"] = (r["fill"] is not None and abs(fill - r["fill"]) <= 1e-6)
    if comp.get("open"):
        rec["exit_match"] = r["exit"] is None
        rec["rule_match"] = comp["rule"] == r["exit_rule"]
        rec["reason_match"] = comp["reason"] == r["reason"]
        rec["net_match"] = r["net_r"] is None
        rec["floored_match"] = r["net_r_floored"] is None
    else:
        rec["exit_match"] = (r["exit"] is not None and abs(comp["exit"] - r["exit"]) <= 1e-6)
        rec["rule_match"] = comp["rule"] == r["exit_rule"]
        rec["reason_match"] = comp["reason"] == r["reason"]
        rec["net_match"] = (r["net_r"] is not None and
                            abs(comp["net_r"] - r["net_r"]) <= max(1e-6, 1e-6 * abs(r["net_r"])))
        rec["floored_match"] = ((comp["net_r_floored"] is None and r["net_r_floored"] is None) or
                                (comp["net_r_floored"] is not None and r["net_r_floored"] is not None
                                 and abs(comp["net_r_floored"] - r["net_r_floored"]) <= 1e-4))
    if not comp.get("open") and r["net_r"] is not None:
        rec["net_abs_diff"] = abs(comp["net_r"] - r["net_r"])
    return rec


def do_replay(sample: pd.DataFrame, by_sym: dict, keep_cells: set) -> dict:
    rows = []
    for r in sample.to_dict("records"):
        rows.append(replay_one(r, by_sym))
    ok = [r for r in rows if "skipped" not in r]
    bad = [r for r in ok if not (r["fill_match"] and r.get("exit_match", True)
                                 and r.get("rule_match", True) and r.get("reason_match", True)
                                 and r.get("net_match", True) and r.get("floored_match", True))]
    diffs = [r.get("net_abs_diff") for r in ok if r.get("net_abs_diff") is not None]
    eras = {}
    for r in ok:
        era = "validation" if r["session"] >= VAL_START else "discovery"
        eras[era] = eras.get(era, 0) + 1
    by_style = {}
    for r in ok:
        by_style[r["style"]] = by_style.get(r["style"], 0) + 1
    out = {
        "attribution_id": ATTR, "node": "S-21", "step": "E7-replay",
        "generated": now_ist(),
        "method": ("sampled recorded trades (stride across 23 row groups, row_status=='' "
                   "and not open) recomputed from history/panel_16y.parquet with "
                   "tools/trade_sim.fill_price + run_policy (imported, not reimplemented); "
                   "cost and the 0.10-ADR floor recomputed with the same declared formulas; "
                   "fill tol 1e-6, exit tol 1e-6, net_r tol 1e-6 rel, net_r_floored tol 1e-4 "
                   "(recorded float32)"),
        "sample": {"n_sampled": len(rows), "n_replayed": len(ok),
                   "n_skipped": len(rows) - len(ok),
                   "skipped_reasons": sorted({r.get("skipped") for r in rows if "skipped" in r}),
                   "by_era": eras, "by_style": by_style},
        "results": {
            "n_compared": len(ok),
            "fill_matches": sum(1 for r in ok if r["fill_match"]),
            "exit_matches": sum(1 for r in ok if r.get("exit_match")),
            "rule_matches": sum(1 for r in ok if r.get("rule_match")),
            "reason_matches": sum(1 for r in ok if r.get("reason_match")),
            "net_r_matches": sum(1 for r in ok if r.get("net_match")),
            "net_r_floored_matches": sum(1 for r in ok if r.get("floored_match")),
            "mismatch_count": len(bad),
            "max_abs_net_r_diff": (max(diffs) if diffs else None),
        },
        "mismatches": bad[:25],
        "rows": rows,
        "reading": ("Exact reproduction of the recorded outcomes from the raw panel with "
                    "the frozen simulator code. A mismatch is a traceability finding "
                    "(recorded, not smoothed): note trade_sim.py was modified 2026-09-27, "
                    "after the trades parquet was generated 2026-09-26, and the file is "
                    "untracked in git (no baseline)."),
        "no_promotion": "read-only check; nothing promoted.",
    }
    write_json(REPLAY_PATH, out)
    print(f"[replay] compared {len(ok)}/{len(rows)} rows; mismatches {len(bad)}; "
          f"max |net_r diff| {out['results']['max_abs_net_r_diff']}")
    return out


def do_leakage(by_sym: dict, sample: pd.DataFrame, keep_cells: set) -> dict:
    sess_to_reg, sess_to_idx = trade_sim.load_regime_fc()
    idx_to_sess = {v: k for k, v in sess_to_idx.items()}

    sig = pq.read_table(SIGNALS, columns=["date", "sym", "family"]).to_pandas()
    sig["date"] = sig["date"].astype(str).str[:10]
    tape_sorted = bool(sig["date"].is_monotonic_increasing)
    streams: dict = {}
    for r in sig.itertuples(index=False):
        streams.setdefault((str(r.sym).upper(), str(r.family)), []).append(r.date)
    cand = sorted(k for k, v in streams.items()
                  if len(v) >= 3 and v[-1] >= VAL_START and len(set(v)) == len(v))
    stride = max(1, len(cand) // 120)
    picked = cand[::stride][:120]

    def replay_decisions(sym, fam, seq):
        last = {}
        return [(d, trade_sim.should_dedup_episode(sym, fam, d, last, sess_to_idx))
                for d in seq]

    n_streams_total = len(streams)
    n_streams_order_ok = sum(1 for v in streams.values() if v == sorted(v))

    b1_targets = []
    n_viol = 0
    n_dec_cmp = 0
    n_skipped = 0
    skip_reasons: dict = {}

    def _skip(why):
        nonlocal n_skipped
        n_skipped += 1
        skip_reasons[why] = skip_reasons.get(why, 0) + 1

    for sym, fam in picked:
        dates = sorted(streams[(sym, fam)])
        t = dates[-1]
        if t < VAL_START:
            _skip("target_before_val_start")
            continue
        idx = sess_to_idx.get(t)
        if idx is None or idx == 0:
            _skip("no_prior_session_index")
            continue
        t_prev = idx_to_sess[idx - 1]
        if t_prev in dates:                      # collision: skip (would be ambiguous)
            _skip("collision_signal_at_t_minus_1")
            continue
        if not (dates[-2] < t_prev):             # keep order stable: no reordering
            _skip("would_reorder_with_previous_signal")
            continue
        orig = replay_decisions(sym, fam, dates)
        shifted = replay_decisions(sym, fam, sorted(dates[:-1] + [t_prev]))
        viol = []
        for i in range(len(dates) - 1):
            n_dec_cmp += 1
            if orig[i][1] != shifted[i][1]:
                viol.append({"date": dates[i], "orig_dropped": orig[i][1],
                             "shifted_dropped": shifted[i][1]})
        n_viol += len(viol)
        b1_targets.append({
            "sym": sym, "family": fam, "t": t, "t_prev": t_prev,
            "n_signals_before": len(dates) - 1,
            "kept_before": sum(1 for _, d in orig[:-1] if not d),
            "violations": viol,
            "target_decision_orig": orig[-1][1], "target_decision_shifted": shifted[-1][1],
        })

    # B2: outcome sensitivity on sampled trades whose signal exists
    sig_set = set(zip(sig["sym"].str.upper(), sig["family"], sig["date"]))
    tgt = sample.drop_duplicates(subset=["sym", "session", "family"])
    targets = []
    for r in tgt.to_dict("records"):
        if len(targets) >= 40:
            break
        sym = str(r["sym"]).upper()
        t = str(r["session"])[:10]
        fam = r["family"]
        idx = sess_to_idx.get(t)
        if idx is None or idx == 0:
            continue
        t_prev = idx_to_sess[idx - 1]
        if (sym, fam, t_prev) in sig_set:
            continue
        series = by_sym.get(sym)
        if not series or t not in series or t_prev not in series:
            continue
        targets.append((sym, t, fam, t_prev, r))

    # recorded rows for every target signal, from the frozen parquet (all styles, P1-P7)
    keyset = {f"{s}|{t}|{f}" for s, t, f, _, _ in targets}
    rec_lookup: dict = {}
    if keyset:
        pf = pq.ParquetFile(TRADES)
        rcols = ["sym", "session", "family", "style", "policy", "net_r_floored", "row_status"]
        for rg in range(pf.num_row_groups):
            df = pf.read_row_group(rg, columns=rcols).to_pandas()
            df["k"] = (df["sym"].str.upper() + "|" + df["session"].astype(str).str[:10]
                       + "|" + df["family"])
            m = df[df["k"].isin(keyset)]
            for x in m.itertuples(index=False):
                rec_lookup.setdefault(tuple(x.k.split("|")), []).append(
                    {"style": x.style, "policy": x.policy,
                     "net_r_floored": x.net_r_floored, "row_status": x.row_status})

    P17 = ("P1", "P2", "P3", "P4", "P5", "P6", "P7")

    def net_summary(rows, adr):
        vals, fills = [], 0
        for x in rows:
            if x.get("fill") is not None:
                fills += 1
            nr = x.get("net_r")
            if nr is None or not np.isfinite(nr):
                continue
            risk = x["fill"] - x["stop"]
            ap = (adr * x["fill"] / 100.0) if adr else None
            if ap and ap > 0 and (risk / ap) >= K_ADR:
                vals.append(nr)
        return {"n_rows": len(rows), "n_filled": fills, "n_scored": len(vals),
                "mean_net_r": (float(np.mean(vals)) if vals else None)}

    b2 = []
    n_sess_viol = 0
    for sym, t, fam, t_prev, r in targets:
        sig_row = {"sym": sym, "session": t, "family": fam, "trigger": _f(r["trigger"]),
                   "stop": _f(r["stop"]), "adr20": _f(r["adr20"]), "adtv_cr": _f(r["adtv_cr"]),
                   "rs63_pctile": _f(r["rs63_pctile"])}
        rows_orig = trade_sim.simulate_one(dict(sig_row), by_sym)
        rows_shift = trade_sim.simulate_one(dict(sig_row, session=t_prev), by_sym)

        s = net_summary([x for x in rows_shift if x["policy"] in P17], _f(r["adr20"]))
        o = net_summary([x for x in rows_orig if x["policy"] in P17], _f(r["adr20"]))

        rec_rows = rec_lookup.get((sym, t, fam), [])
        rec_vals = [v for v in (_f(x["net_r_floored"]) for x in rec_rows
                                if x["policy"] in P17) if v is not None]
        rec_map = {(x["style"], x["policy"]): _f(x["net_r_floored"]) for x in rec_rows
                   if x["policy"] in P17}
        matched = eq = 0
        adr = _f(r["adr20"])
        for x in rows_orig:
            if x["policy"] not in P17 or x.get("net_r") is None:
                continue
            if not np.isfinite(x["net_r"]):
                continue
            k = (x["style"], x["policy"])
            if k not in rec_map or rec_map[k] is None:
                continue
            risk = x["fill"] - x["stop"]
            ap = (adr * x["fill"] / 100.0) if adr else None
            if not (ap and ap > 0 and (risk / ap) >= K_ADR):
                continue
            matched += 1
            if abs(x["net_r"] - rec_map[k]) <= 1e-4:
                eq += 1
        for x in rows_shift:
            if str(x.get("session")) != t_prev:
                n_sess_viol += 1
        b2.append({
            "sym": sym, "t": t, "t_prev": t_prev, "family": fam,
            "shift": s, "orig_recompute": o,
            "orig_vs_recorded": {"matched_rows": matched, "equal_rows": eq},
            "recorded": {"n_scored_rows": len(rec_vals), "n_all_rows": len(rec_rows),
                         "mean_net_r_floored": (float(np.mean(rec_vals)) if rec_vals else None)},
            "delta_shift_minus_recorded": (None if (s["mean_net_r"] is None or not rec_vals)
                                           else s["mean_net_r"] - float(np.mean(rec_vals))),
        })

    deltas = [b["delta_shift_minus_recorded"] for b in b2
              if b["delta_shift_minus_recorded"] is not None]
    out = {
        "attribution_id": ATTR, "node": "S-21", "step": "E7-leakage-shift",
        "generated": now_ist(),
        "spec_basis": [
            "design/ENGINE_CORE_AUDIT_2026-09-27.md sec.9 item 7 (leakage-shift + replay)",
            "design/SATMAPS_MASTER_SPEC_2026-09-26.md sec.11.2: shifting [a signal] one "
            "session earlier must not change any simulator result dated before the "
            "original effectiveSession",
        ],
        "test_definition": (
            "Engine adaptation of the spec test. The simulator's only cross-signal "
            "coupling is episode dedup (tools/trade_sim.should_dedup_episode, window=10 "
            "sessions per sym x family); every other outcome is computed per signal from "
            "its own forward bars. B1 shifts one signal one session earlier and requires "
            "every dedup decision for signals dated before it to be unchanged. B2 "
            "recomputes the shifted signal's own outcomes and requires every produced row "
            "to be dated at the shifted session (nothing is manufactured before it)."),
        "B1_dedup_backpropagation": {
            "n_streams_checked": len(b1_targets),
            "n_streams_skipped": n_skipped,
            "skip_reasons": skip_reasons,
            "n_decisions_compared": n_dec_cmp,
            "n_violations": n_viol,
            "tape_date_sorted_ascending": tape_sorted,
            "per_stream_file_order_is_date_ascending": f"{n_streams_order_ok}/{n_streams_total}",
            "targets": b1_targets,
        },
        "B2_outcome_shift": {
            "n_targets": len(b2),
            "session_invariant_violations": n_sess_viol,
            "summary": {
                "n_shift_rows_with_fill": sum(b["shift"]["n_filled"] for b in b2),
                "n_shift_rows_scored": sum(b["shift"]["n_scored"] for b in b2),
                "n_recorded_rows_scored": sum(b["recorded"]["n_scored_rows"] for b in b2),
                "orig_vs_recorded_matched_rows": sum(b["orig_vs_recorded"]["matched_rows"] for b in b2),
                "orig_vs_recorded_equal_rows": sum(b["orig_vs_recorded"]["equal_rows"] for b in b2),
                "mean_of_deltas": (float(np.mean(deltas)) if deltas else None),
                "n_targets_with_delta": len(deltas),
                "n_targets_shift_worse": sum(1 for d in deltas if d < 0),
                "n_targets_shift_better": sum(1 for d in deltas if d > 0),
            },
            "targets": b2,
        },
        "does_not_prove": (
            "This does not re-run the 10 detectors (code-read only, audit sec.2); it does "
            "not prove the E2 close fill is executable (S-02 D1 stays open); it does not "
            "cover corporate actions (F7), the circuit roll (F8) or BZ (F11) - all S-20 "
            "scope and not applied to a cell rebuild. It tests causality/invariance of "
            "the simulator, not profitability."),
        "reading": (
            "B1 violations must be 0 for the spec invariant to hold; any violation is a "
            "finding, recorded. B2's delta direction is informational: a shifted-earlier "
            "arm that matched or beat the recorded arm would flag a timing artefact; a "
            "degraded shifted arm is consistent with (but not proof of) causal signals."),
        "no_promotion": "read-only check; nothing promoted.",
    }
    write_json(LEAK_PATH, out)
    print(f"[leakage] B1 streams={len(b1_targets)} decisions={n_dec_cmp} violations={n_viol}; "
          f"B2 targets={len(b2)} session_violations={n_sess_viol}")
    return out


def do_checks() -> int:
    with open(NET_SIDECAR, encoding="utf-8") as f:
        keep_cells = {(c["family"], c["regime"], c["style"], c["policy"])
                      for c in json.load(f)["cells"] if c["verdict"] == "KEEP"}
    sample = sample_trades(12)
    syms = {str(s).upper() for s in sample["sym"].unique()}
    print(f"[checks] sampled {len(sample)} trades across {len(syms)} symbols")
    by_sym = load_panel_syms(syms)
    do_replay(sample, by_sym, keep_cells)
    do_leakage(by_sym, sample, keep_cells)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["freeze", "pass", "checks", "all"])
    args = ap.parse_args()
    rc = 0
    if args.step in ("freeze", "all"):
        rc |= do_freeze()
    if args.step in ("pass", "all"):
        rc |= do_pass()
    if args.step in ("checks", "all"):
        rc |= do_checks()
    return rc


if __name__ == "__main__":
    sys.exit(main())
