#!/usr/bin/env python
"""tools/edge_table.py — the G1 gate: does any cell have real edge, or not?

THE KEEP RULE (master spec §4.6 / §11.1), unchanged and not negotiable here:
  a cell is KEPT only when the VALIDATION mean R has a 90% confidence-interval LOWER
  BOUND above zero, AND n_episodes >= 250, AND it is reported with the configuration
  counter. The median is NOT the test — the spec is explicit: "mean R CI lower bound
  > 0, not the median".

The split is FROZEN and deterministic: the last 20% of DISTINCT SESSIONS is
validation, everything before it is train. Freezing by session (not by row) prevents
the same session appearing in both halves, which would leak.

What this file refuses to do
  * promote a cell whose ciLo <= 0, however good its mean looks
  * report a cell with n < 250 as anything but INSUFFICIENT
  * re-slice or re-split to find a better answer
  * report an edge for any family/style/regime it did not measure

Run:
  "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/edge_table.py \\
      --outcomes history/outcomes_mc.parquet --min-episodes 250
"""
import argparse
import json
import math
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_COUNTER_PATH = os.path.join(ROOT, "design", "data", "CONFIG_COUNTER.json")
VAL_FRACTION = 0.20          # the last 20% of sessions is validation
CI_Z = 1.645                 # 90% two-sided


def mean(xs):
    return sum(xs) / len(xs) if xs else None


def stdev(xs):
    n = len(xs)
    if n < 2:
        return None
    m = sum(xs) / n
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))


def ci_lo(xs, z=CI_Z):
    """The lower bound of the two-sided CI on the MEAN. None when undefined."""
    n = len(xs)
    if n < 2:
        return None
    sd = stdev(xs)
    if sd is None:
        return None
    return sum(xs) / n - z * sd / math.sqrt(n)


def bump_config_counter(label):
    """Every configuration tried is counted, so research velocity is a real number
    (spec §11.6). Append-only: a mistake is corrected by a new record, never by
    editing history."""
    n = 0
    hist = []
    if os.path.exists(CONFIG_COUNTER_PATH):
        try:
            with open(CONFIG_COUNTER_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            n = int(data.get("count", 0))
            hist = data.get("history", [])
        except Exception:
            n, hist = 0, []
    n += 1
    hist.append({"n": n, "config": label})
    os.makedirs(os.path.dirname(CONFIG_COUNTER_PATH), exist_ok=True)
    with open(CONFIG_COUNTER_PATH, "w", encoding="utf-8") as f:
        json.dump({"count": n, "history": hist}, f, indent=1)
    return n


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--outcomes", default=os.path.join(ROOT, "history", "outcomes_mc.parquet"))
    ap.add_argument("--min-episodes", type=int, default=250)
    ap.add_argument("--out", default=os.path.join(ROOT, "history", "edge_table.json"))
    ap.add_argument("--report", default=os.path.join(ROOT, "design", "REPORT_EDGE_TABLE_2026-09-26.md"))
    args = ap.parse_args(argv)

    import pyarrow.parquet as pq

    if not os.path.exists(args.outcomes):
        print("no outcomes file:", args.outcomes)
        print("run tools/trade_sim.py first")
        return 2

    t = pq.read_table(args.outcomes)
    rows = t.to_pylist()
    print(f"# edge_table — the G1 keep rule (validation ciLo > 0, n >= {args.min_episodes})")
    print(f"  outcomes loaded: {len(rows):,}")

    # ── the frozen split, by DISTINCT SESSION ────────────────────────────────
    sessions = sorted({str(r.get("session"))[:10] for r in rows if r.get("session")})
    if not sessions:
        print("no sessions in the outcomes file")
        return 2
    cut = sessions[max(0, int(len(sessions) * (1 - VAL_FRACTION)) - 1)]
    val_sessions = set(s for s in sessions if s >= cut)
    print(f"  sessions: {len(sessions):,} · frozen cut at {cut} · validation {len(val_sessions):,} ({VAL_FRACTION:.0%})")

    # ── group by cell: family x style (regime joins later from the regime store) ─
    cells = defaultdict(lambda: {"train": [], "val": []})
    for r in rows:
        nr = r.get("net_r")
        if nr is None:
            continue                      # an unfilled trade is not an outcome
        fam = str(r.get("family") or "UNKNOWN")
        style = str(r.get("style") or "UNKNOWN")
        c = cells[(fam, style)]
        if str(r.get("session"))[:10] in val_sessions:
            c["val"].append(float(nr))
        else:
            c["train"].append(float(nr))

    config_n = bump_config_counter(f"edge_table:v1:val{VAL_FRACTION}:min{args.min_episodes}:cells{len(cells)}")
    print(f"  configuration #{config_n} (counted, append-only)")

    results = []
    kept, rejected, insufficient = [], [], []
    for (fam, style), c in sorted(cells.items()):
        n_val = len(c["val"])
        m_val = mean(c["val"])
        lo = ci_lo(c["val"])
        rec = {
            "family": fam, "style": style,
            "n_train": len(c["train"]), "n_val": n_val,
            "mean_train": mean(c["train"]), "median_train": (
                sorted(c["train"])[len(c["train"]) // 2] if c["train"] else None),
            "mean_val": m_val, "ciLo_val": lo,
            "positive_share_val": (sum(1 for x in c["val"] if x > 0) / n_val) if n_val else None,
        }
        if n_val < args.min_episodes:
            rec["verdict"] = "INSUFFICIENT"
            insufficient.append(rec)
        elif lo is not None and lo > 0:
            rec["verdict"] = "KEEP"
            kept.append(rec)
        else:
            rec["verdict"] = "REJECT"
            rejected.append(rec)
        results.append(rec)

    order = {"KEEP": 0, "REJECT": 1, "INSUFFICIENT": 2}
    results.sort(key=lambda r: (order[r["verdict"]],
                                -(r["mean_val"] if r["mean_val"] is not None else -9)))

    out = {
        "generated_by": "tools/edge_table.py",
        "keep_rule": f"validation 90% CI lower bound > 0 AND n_val >= {args.min_episodes}",
        "split": {"fraction_validation": VAL_FRACTION, "cut_session": cut,
                  "n_sessions": len(sessions), "n_validation_sessions": len(val_sessions),
                  "frozen": True, "by": "distinct session"},
        "config_counter": config_n,
        "cells": results,
        "summary": {"KEEP": len(kept), "REJECT": len(rejected), "INSUFFICIENT": len(insufficient)},
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print(f"  wrote {args.out}")

    # ── the report, which says plainly when there is no edge ────────────────
    lines = ["# Edge table — 16-year outcome study (G1)", "",
             f"- configuration **#{config_n}** (append-only counter)",
             f"- keep rule: **{out['keep_rule']}**",
             f"- split: frozen by distinct session, last {VAL_FRACTION:.0%} validation "
             f"(cut {cut})",
             f"- cells measured: **{len(results)}**", ""]
    if kept:
        lines += ["## KEEP — validation ciLo > 0", "",
                  "| family | style | n val | mean val | ciLo | pos share |",
                  "|---|---|---:|---:|---:|---:|"]
        for r in kept:
            lines.append(f"| {r['family']} | {r['style']} | {r['n_val']} | {r['mean_val']:+.3f} | "
                         f"{r['ciLo_val']:+.3f} | {r['positive_share_val']:.1%} |")
        lines.append("")
    else:
        lines += ["## KEEP — none", "",
                  "**No cell clears the keep rule.** No family, at any entry style, has a "
                  "validation confidence-interval lower bound above zero. Per the spec this is "
                  "a valid and final result for this configuration: nothing is promoted, and "
                  "every exit/entry default stays labelled `not validated`.", ""]
    if rejected:
        lines += ["## REJECT — measured, no edge", "",
                  "| family | style | n val | mean val | ciLo |", "|---|---|---:|---:|---:|"]
        for r in rejected[:25]:
            lines.append(f"| {r['family']} | {r['style']} | {r['n_val']} | {r['mean_val']:+.3f} | {r['ciLo_val']:+.3f} |")
        lines.append("")
    if insufficient:
        lines += [f"## INSUFFICIENT — under {args.min_episodes} validation episodes "
                  f"({len(insufficient)} cells)", ""]
    lines += ["## What this does and does not license", "",
              "- It does NOT license any alpha claim, any gate change, or any live entry/exit change.",
              "- A REJECT is evidence about THIS configuration (these exit rules, this cost model, "
              "this horizon), not a permanent verdict on the pattern.",
              "- Cells marked INSUFFICIENT are not rejections: they were not measured to the bar.",
              "- The configuration counter means the honest denominator: this is how many "
              "configurations were tried to get here."]
    os.makedirs(os.path.dirname(args.report), exist_ok=True)
    with open(args.report, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"  wrote {args.report}")
    print(f"  VERDICT: KEEP {len(kept)} · REJECT {len(rejected)} · INSUFFICIENT {len(insufficient)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
