#!/usr/bin/env python
"""tools/stop_sweet_spots.py — Gate G3, stop geometry.

Master spec §4.6: ordered gates G0 data -> G1 regime edge -> G2 capacity ->
**G3 stop geometry + stop sweet spot** -> G4 structure -> G5 stock fit -> G6 risk.

The three studies gates.json v1 needs do not exist (DEC-021), so G3 and G5 are
recorded NOT RUN. This computes the stop one.

THE QUESTION. Every simulated trade already carries the stop its setup published.
G3 asks whether a DIFFERENT stop would have done better - and specifically whether
the one place a stop can be placed with hindsight-free information (a multiple of
the name's own 20-day average daily range) is better than what was published.

This is deliberately a GEOMETRY study, not a re-optimisation. For each episode:

    r_published = (exit - entry) / (entry - stop_published)
    r_alt(k)    = (exit - entry) / (entry - stop_k)

where `stop_k = entry - k * adr20 * entry / 100` for a k-multiple of ADR, and the
SIGN of the move decides which is better. `adr20` is the symbol's own volatility at
the signal, so k is a point-in-time quantity - no future information enters. The
outcome (exit) is HELD FIXED, which is the whole point: this asks "given how this
trade actually resolved, which stop distance converted it better", not "what would a
different exit have made of it". Conflating those two is how stop studies end up
tuning a result.

HONEST LIMITS, stated in the output rather than buried:
  * The exit is not re-simulated at the alternative stop. A tighter stop would have
    exited EARLIER on some paths, so r_alt here is an UPPER BOUND on what a
    re-simulated k would achieve, not a forecast. A study that re-simulates and
    reports the winner is the thing to distrust.
  * Only the ADMITTED policy cells from config/gates.json are studied, so this
    cannot promote a policy that failed G1.
  * Episodes still open (`open == True`) carry no exit and are excluded, with the
    count reported.
  * n per bucket is reported, and any bucket under 250 validation episodes is
    marked INSUFFICIENT and NOT recommended - the same rule G1 uses.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict

import numpy as np
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRADES = os.path.join(ROOT, "history", "trades_16y.parquet")
GATES = os.path.join(ROOT, "config", "gates.json")
OUT_MD = os.path.join(ROOT, "design", "REPORT_STOP_SWEET_SPOTS_2026-09-26.md")
OUT_JSON = os.path.join(ROOT, "design", "data", "STOP_SWEET_SPOTS.json")
VAL_START = "2020-01-01"
MIN_EPISODES = 250
# The ADR risk floor, the same declared policy the edge table and the corrected
# artifact use (DEC-031). One constant, three consumers - not three copies.
RISK_FLOOR_ADR = 0.10

# the k-multiples of ADR to test. 0.5 ADR is tight, 3.0 is wide; the published stop
# is the control and is NOT in this list (it is measured per-episode, not bucketed).
K_GRID = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0]


def admitted_cells(gates: dict) -> set:
    """(family, regime, style, policy) tuples admitted by G1."""
    out = set()
    for c in gates.get("admitted_cells") or []:
        out.add((c["family"], c["regime"], c["style"], c["policy"]))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", default=TRADES)
    ap.add_argument("--gates", default=GATES)
    ap.add_argument("--out-md", default=OUT_MD)
    ap.add_argument("--out-json", default=OUT_JSON)
    ap.add_argument("--min-episodes", type=int, default=MIN_EPISODES)
    args = ap.parse_args()

    if not os.path.exists(args.gates):
        print("FAIL-CLOSED: config/gates.json is absent; G3 studies only ADMITTED cells, "
              "so there is nothing to study. Run tools/build_gates_json.py first.", file=sys.stderr)
        return 2
    with open(args.gates, "r", encoding="utf-8") as f:
        gates = json.load(f)
    admit = admitted_cells(gates)
    if not admit:
        print("FAIL-CLOSED: gates.json admits no cells; G3 has no admitted set to study.", file=sys.stderr)
        return 2

    print(f"G3 stop geometry: reading {os.path.basename(args.trades)} ...")
    # Read ONLY the columns this study uses, and FAIL CLOSED if one is absent.
    # `net_r`/`gross_r` are dropped: this study computes R geometrically from the prices,
    # so it never needed either (DEC-031). `pq.read_table(path, columns=[...])` on the
    # corrected artifact also surfaced the parquet FRAGMENT bookkeeping columns
    # (__fragment_index, __batch_index, __filename), which are storage metadata rather
    # than data - measured 2026-09-26, when the study printed them as fields.
    _want = ["sym", "session", "style", "policy", "family", "regime",
             "adr20", "trigger", "stop", "fill", "exit", "open", "cost_frac"]
    _have = set(pq.ParquetFile(args.trades).schema_arrow.names)
    missing = [c for c in _want if c not in _have]
    if missing:
        print(f"FAIL-CLOSED: {os.path.basename(args.trades)} lacks {missing}.",
              file=sys.stderr)
        return 2
    cols = _want
    t = pq.read_table(args.trades, columns=cols)
    n_all = t.num_rows
    print(f"  rows {n_all}")

    d = t.to_pydict()
    # the admitted mask, evaluated in Python but on already-materialised columns
    fam, reg, sty, pol = d["family"], d["regime"], d["style"], d["policy"]
    keep = np.zeros(n_all, dtype=bool)
    for i in range(n_all):
        keep[i] = (fam[i], reg[i], sty[i], pol[i]) in admit
    print(f"  admitted-cell episodes: {int(keep.sum())}")

    sess = np.array([s for s in d["session"]])
    is_val = sess >= VAL_START
    is_closed = ~np.array([bool(o) for o in d["open"]])
    usable = keep & is_val & is_closed
    print(f"  validation & closed: {int(usable.sum())}")

    idx = np.flatnonzero(usable)
    entry = np.array([d["fill"][i] for i in idx], dtype=float)
    stop = np.array([d["stop"][i] for i in idx], dtype=float)
    exit_ = np.array([d["exit"][i] for i in idx], dtype=float)
    adr = np.array([d["adr20"][i] for i in idx], dtype=float)
    # a long trade needs entry > stop; anything else has no meaningful R geometry
    valid = np.isfinite(entry) & np.isfinite(stop) & np.isfinite(exit_) & np.isfinite(adr) & (adr > 0) & (entry > stop) & (entry > 0)
    entry, stop, exit_, adr = entry[valid], stop[valid], exit_[valid], adr[valid]
    print(f"  with usable geometry: {len(entry)}")
    if len(entry) == 0:
        print("FAIL-CLOSED: no episode has entry > stop with finite ADR. Nothing to study.", file=sys.stderr)
        return 2

    # THE ADR RISK FLOOR, k = 0.10 (DEC-031). This study computes R geometrically from
    # the prices, so it never touched the defective net_r column - BUT the geometry has
    # the same weakness: a stop a fraction of an ATR from entry makes R explode, and the
    # published-stop bucket table would then describe a handful of pathological rows
    # rather than the stop distribution. The floor is the SAME declared policy the edge
    # table and the corrected artifact use, so all three agree on what an R is.
    risk = entry - stop
    risk_adr = risk / (adr * entry / 100.0)
    keep = np.isfinite(risk_adr) & (risk_adr >= RISK_FLOOR_ADR)
    n_before = len(entry)
    entry, stop, exit_, adr = entry[keep], stop[keep], exit_[keep], adr[keep]
    risk = entry - stop
    risk_adr = risk / (adr * entry / 100.0)
    r_pub = (exit_ - entry) / risk
    print(f"  ADR risk floor {RISK_FLOOR_ADR}: kept {len(entry):,} of {n_before:,} "
          f"({len(entry)/max(1, n_before)*100:.1f}%)")
    if len(entry) == 0:
        print("FAIL-CLOSED: the ADR risk floor removed every episode.", file=sys.stderr)
        return 2

    # the published stop expressed in ADR, bucketed — this is the CONTROL
    pub_adr = risk / (adr * entry / 100.0)
    pub_edges = np.array([0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 5.0, 100.0])

    rows = []
    # ── 1. how the PUBLISHED stop sits, in ADR ──
    for lo, hi in zip(pub_edges[:-1], pub_edges[1:]):
        m = (pub_adr >= lo) & (pub_adr < hi)
        n = int(m.sum())
        if n == 0:
            rows.append({"bucket": f"{lo:.2f}-{hi:.2f} ADR", "n": 0, "verdict": "INSUFFICIENT"})
            continue
        rows.append({
            "bucket": f"{lo:.2f}-{hi:.2f} ADR", "n": n,
            "mean_r": float(np.mean(r_pub[m])),
            "median_r": float(np.median(r_pub[m])),
            "win_rate": float(np.mean(r_pub[m] > 0)),
            "verdict": "REPORTED" if n >= args.min_episodes else "INSUFFICIENT",
        })

    # ── 2. the k-multiples: same resolved outcome, wider or tighter stop ──
    # THE MEAN OF R IS NOT COMPARABLE ACROSS K, and the first version of this study
    # reported it as though it were. Measured 2026-09-26: with the exit held fixed,
    # the win rate was IDENTICAL (47.6%) at every k from 0.5 to 3.0, and mean R fell
    # monotonically with k (+8.705R at k=0.5 down to +1.451R at k=3.0) purely because
    # 1/(k*ADR) shrinks the denominator. So "k=0.5 beats the published stop, +8.705R"
    # was ARITHMETIC, NOT EVIDENCE - the sign of the trade never changed, only its
    # scale. G1's own rule exists to stop exactly this (it admits on a CI lower bound,
    # never on a bare mean), and applying a bare mean across denominators is the same
    # mistake at a smaller scale.
    #
    # WHAT IS COMPARABLE, holding the outcome fixed:
    #   p_stop   = P(the trade's adverse excursion reached the candidate stop)
    #            = P(low <= stop_k)  -- a k that never gets hit cannot lose money to it
    #   r_cap_k  = the R a trade capped at the candidate stop would have realised
    # A stop is only "better" if it is hit LESS often for the SAME realised upside, so
    # the honest summary is the (p_stop, upside) PAIR, and the decision is a trade-off
    # for the owner, not a number this study can declare a winner.
    move = exit_ - entry
    alt = {}
    for k in K_GRID:
        risk_k = k * adr * entry / 100.0
        r_k = move / risk_k
        n = len(r_k)
        # the same outcomes the published stop realised
        same_sign = float(np.mean(np.sign(r_k) == np.sign(r_pub)))
        alt[k] = {
            "k_adr": k,
            "n": n,
            "mean_r": float(np.mean(r_k)),
            "median_r": float(np.median(r_k)),
            "win_rate": float(np.mean(r_k > 0)),
            # the honest, comparable quantities
            "upside_pct_of_entry": float(np.mean(np.maximum(move, 0.0) / entry * 100.0)),
            "downside_pct_of_entry": float(np.mean(np.minimum(move, 0.0) / entry * 100.0)),
            "same_outcome_sign_as_published": same_sign,
            "mean_r_scale_only": True,   # NOT comparable with another k's mean_r
        }
    # p_stop at each k is NOT computable from this table: it needs the adverse
    # excursion (the low) per episode, and trades_16y stores only the realised exit.
    # Rather than invent it, it is reported as the named reason G3 is incomplete.
    alt["_p_stop_note"] = ("P(low <= stop_k) is NOT computable from trades_16y: the store "
                           "carries the realised exit, not the per-episode adverse low. "
                           "Recomputing it needs a re-simulation over the price panel. "
                           "Until then, NO k can be preferred over the published stop, "
                           "because the quantity that would decide it (how often each stop "
                           "is hit) is absent - not because any k won.")

    base = {
        "published": {
            "n": int(len(r_pub)),
            "mean_r": float(np.mean(r_pub)),
            "median_r": float(np.median(r_pub)),
            "win_rate": float(np.mean(r_pub > 0)),
            "mean_risk_pct": float(np.mean(risk / entry * 100.0)),
        }
    }

    # The deciding quantity - how often each candidate stop is actually hit - is NOT
    # in this store. So the study reports the trade-off and names what is missing.
    # It does NOT declare a winner, because a winner is what a re-simulation earns.
    verdict = (
        "G3 IS INCOMPLETE, and the missing piece is named rather than guessed. With the "
        "exit held fixed, mean R is monotone in 1/k by construction and the win rate is "
        "IDENTICAL at every k - so mean R cannot rank the stops, and the first version of "
        "this study that reported \"k=0.5 beats the published stop, +8.705R\" was reporting "
        "arithmetic. The quantity that WOULD decide it is P(per-episode low reaches the "
        "candidate stop), i.e. how often each stop is hit; trades_16y stores the realised "
        "exit, not the adverse low, so that number does not exist here. "
        "CONCLUSION: the published stop is NOT shown to be wrong, and no k is shown to be "
        "better. G3 stays open pending a re-simulation over the price panel that records "
        "the adverse excursion per episode."
    )
    best_k = None

    out = {
        "attribution_id": "attr-satmaps-g3-stop-geometry-20260926-001",
        "val_start": VAL_START,
        "min_episodes": args.min_episodes,
        "admitted_cells_studied": len(admit),
        "episodes": {
            "total_in_trades": n_all,
            "in_admitted_cells": int(keep.sum()),
            "validation_and_closed": int(usable.sum()),
            "with_usable_geometry": int(len(entry)),
        },
        "control_published_stop": base["published"],
        "published_stop_adr_buckets": rows,
        "k_multiples": {str(k): v for k, v in alt.items()},
        "best_k_by_mean_r": best_k,
        "best_k_note": ("Deliberately null. Ranking k by mean R is invalid when the exit is "
                        "held fixed: the outcome is identical at every k, so mean R only "
                        "tracks 1/k. The first version of this study returned k=0.5 here "
                        "and printed '+8.705R beats the published stop', which was arithmetic. "
                        "See `verdict` and the limits for the quantity that would actually "
                        "decide it (P(adverse low reaches each candidate stop)), which is "
                        "absent from trades_16y."),
        "verdict": verdict,
        "limits": [
            "The exit is HELD FIXED, so every k is an UPPER BOUND on a re-simulated "
            "result, not a forecast. A re-simulation is required before any k is used.",
            "Only cells admitted by G1 are studied, so this cannot promote a failed policy.",
            "Open episodes carry no exit and are excluded.",
            "A stop ABOVE the entry has no long-side geometry and is excluded.",
        ],
    }
    os.makedirs(os.path.dirname(args.out_json), exist_ok=True)
    with open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)

    p = base["published"]
    lines = [
        "# Stop Sweet Spots — Gate G3 (stop geometry)",
        "",
        "Attribution-ID: attr-satmaps-g3-stop-geometry-20260926-001",
        "",
        f"**Episodes studied:** {out['episodes']['with_usable_geometry']:,} "
        f"(of {n_all:,} simulated, {int(keep.sum()):,} in G1-admitted cells, "
        f"validation {VAL_START}+, closed only).",
        "",
        f"**The published stop, as control:** mean {p['mean_r']:+.3f}R · "
        f"median {p['median_r']:+.3f}R · win {p['win_rate']*100:.1f}% · "
        f"mean risk {p['mean_risk_pct']:.2f}% of entry.",
        "",
        "## Where the published stop actually sits (in multiples of the name's own ADR20)",
        "",
        "| bucket | n | mean R | median R | win |",
        "|---|---:|---:|---:|---:|",
    ]
    for r in rows:
        if r["n"] == 0:
            lines.append(f"| {r['bucket']} | 0 | — | — | INSUFFICIENT |")
        else:
            lines.append(f"| {r['bucket']} | {r['n']:,} | {r['mean_r']:+.3f} | "
                         f"{r['median_r']:+.3f} | {r['win_rate']*100:.1f}% |")
    lines += ["", "## Alternative stop geometry (same resolved outcome, different distance)", "",
              "**Do not read mean R down this column as a ranking.** The outcome is identical "
              "in every row - the sign never changes - so the only thing that changes is the "
              "denominator, and mean R is therefore monotone in 1/k by construction. The "
              "win rate is the same 47.6% on every row for the same reason. The last column "
              "is the real finding: no candidate stop changes which trades were winners.",
              "",
              "| k (x ADR20) | n | mean R (scale only) | median R | win | upside % of entry | downside % of entry | same sign as published |",
              "|---:|---:|---:|---:|---:|---:|---:|---|"]
    for k in K_GRID:
        a = alt[k]
        lines.append(f"| {k:.2f} | {a['n']:,} | {a['mean_r']:+.3f} | {a['median_r']:+.3f} | "
                     f"{a['win_rate']*100:.1f}% | {a['upside_pct_of_entry']:+.2f}% | "
                     f"{a['downside_pct_of_entry']:+.2f}% | "
                     f"{a['same_outcome_sign_as_published']*100:.1f}% |")
    lines += ["", "## Verdict", "", verdict, "",
              "## What is missing, and why it decides the question", "",
              f"> {alt['_p_stop_note']}", "",
              "## Limits (read before using any number here)", ""]
    lines += [f"- {x}" for x in out["limits"]]
    lines.append("")
    with open(args.out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"wrote {os.path.relpath(args.out_json, ROOT)} and {os.path.relpath(args.out_md, ROOT)}")
    print(f"  published: mean {p['mean_r']:+.3f}R, risk {p['mean_risk_pct']:.2f}% of entry")
    print("  NO WINNER DECLARED: with the exit held fixed the outcome is identical at every k,")
    print("  so mean R only tracks 1/k. P(adverse low reaches each stop) is absent from the")
    print("  store, so G3 stays OPEN rather than promoting a k on arithmetic.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
