#!/usr/bin/env python
"""tools/exit_sweep.py — the exit-rule sweep (master spec §4.6 "stop sweet spots").

One driver, one child process per configuration, so a rule set can never leak between
runs (an earlier single-process sweep would have silently run the same rules three
times and reported three identical numbers as if they were a result).

Configurations swept, in the order the spec asks for:
  1. P2 + P5 + P7   the current default
  2. P2             target only, no time stop
  3. P5             trailing only
  4. P5 + P7        trailing with a time stop
  5. P2 + P5        target and trailing, no time stop
  6. P7             the time stop alone (what "just wait" is worth)
and a stop sweet-spot probe: the same default rules at holds of 5, 15 and 20 sessions.

Each configuration writes its own outcomes file and its own receipt, and every one
bumps the append-only configuration counter, so the honest denominator - how many
configurations were tried to get here - is a number rather than a claim.

Run: "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/exit_sweep.py --limit 600000
"""
import argparse
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
SIM = os.path.join(ROOT, "tools", "trade_sim.py")
OUTDIR = os.path.join(ROOT, "history", "sweep")
RECDIR = os.path.join(ROOT, "design", "data")

# (label, exit-rules, max-hold or None)
CONFIGS = [
    ("default_P2P5P7", "P2,P5,P7", None),
    ("P2_only", "P2", None),
    ("P5_only", "P5", None),
    ("P5_P7", "P5,P7", None),
    ("P2_P5", "P2,P5", None),
    ("P7_only", "P7", None),
    ("hold05", "P2,P5,P7", 5),
    ("hold15", "P2,P5,P7", 15),
    ("hold20", "P2,P5,P7", 20),
]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=600000)
    ap.add_argument("--only", default=None, help="run one config by label")
    args = ap.parse_args(argv)

    os.makedirs(OUTDIR, exist_ok=True)
    os.makedirs(RECDIR, exist_ok=True)
    rows = []
    t0 = time.time()
    print("# exit_sweep — the stop sweet-spot probe")
    for label, rules, hold in CONFIGS:
        if args.only and label != args.only:
            continue
        out = os.path.join(OUTDIR, f"outcomes_{label}.parquet")
        rec = os.path.join(RECDIR, f"SIM_{label}.json")
        cmd = [PY, "-u", SIM, "--limit", str(args.limit), "--exit-rules", rules,
               "--out", out, "--receipt", rec]
        if hold is not None:
            cmd += ["--max-hold", str(hold)]
        print(f"\n=== {label}  rules={rules} hold={hold or 'default'} ===")
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode != 0:
            print(f"  FAILED rc={p.returncode}: {p.stderr.strip()[:300]}")
            rows.append({"label": label, "rules": rules, "hold": hold, "error": p.stderr.strip()[:300]})
            continue
        try:
            with open(rec, "r", encoding="utf-8") as f:
                d = json.load(f)
        except Exception as e:
            print("  no receipt:", e)
            rows.append({"label": label, "rules": rules, "hold": hold, "error": str(e)})
            continue
        nr = d.get("net_r") or {}
        row = {"label": label, "rules": rules, "hold": hold,
               "filled": d.get("filled"), "outcomes": d.get("outcomes"),
               "median": nr.get("median"), "mean": nr.get("mean"),
               "p25": nr.get("p25"), "p75": nr.get("p75"),
               "positive_share": nr.get("positive_share"),
               "exit_rules": d.get("exit_rules")}
        rows.append(row)
        print(f"  filled {row['filled']:,} · median {row['median']:+.3f} · "
              f"mean {row['mean']:+.3f} · positive {row['positive_share']:.1%} · "
              f"exits {row['exit_rules']}")

    rows_sorted = sorted([r for r in rows if r.get("median") is not None],
                         key=lambda r: -(r["median"] or -9))
    out_path = os.path.join(RECDIR, "EXIT_SWEEP_2026-09-26.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"configs": rows, "best": rows_sorted[0] if rows_sorted else None,
                   "elapsed_s": round(time.time() - t0, 1),
                   "note": "Every row is a full run. A sweep is a search: the BEST row here "
                           "is still subject to the G1 keep rule (validation ciLo > 0, n>=250) "
                           "and is NOT an edge claim on its own."}, f, indent=1)
    print(f"\nwrote {out_path}")
    if rows_sorted:
        print(f"\nBEST configuration by median net R: {rows_sorted[0]['label']} "
              f"({rows_sorted[0]['median']:+.3f}R over {rows_sorted[0]['filled']:,} trades)")
        print("NOTE: the best sweep row is not an edge claim. It must still clear the G1 keep rule.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
