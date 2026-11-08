"""Cross-comparison: USIC rule-based setups vs the Lorentzian analog classifier.

Attribution-ID: attr-satmaps-lorentzian-backtest-20260920-052

NOT a head-to-head hit-rate race — the samples are not comparable in size
(USIC `outcomes` has ~2 months of history on these names; the classifier has
~2 years). This answers a different question:

    When USIC fires a real setup, does the classifier agree?
    When the classifier calls and USIC is silent, was it right?

Inputs:
  - `manas.db` `outcomes` table (symbol, candidate_date, setup, horizon=10,
    forward_return_pct) — the USIC ground truth.
  - `votes_<SYMBOL>.csv` — the classifier's per-session gated vote + realised
    forward return, produced by `BT_DUMPVOTES=1 backtest_lorentzian_kimi.py`.

Output: a 2x2 cross-tab per name, plus pooled totals.
No look-ahead: both sides are point-in-time; classifier votes are walk-forward.
"""

from __future__ import annotations

import csv
import os
import sqlite3
from collections import defaultdict

DB = r"C:\Users\satta\Downloads\koreanguy\manas_os\data\manas.db"
HERE = os.path.dirname(os.path.abspath(__file__))
SYMBOLS = ("NETWEB", "ETERNAL", "COFORGE", "DIXON")
HORIZON = 10


def load_classifier_votes(sym):
    """session -> gated vote key, plus session -> realised fwd return."""
    path = os.path.join(HERE, f"votes_{sym}.csv")
    if not os.path.exists(path):
        return None, None
    votes, fwds = {}, {}
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            votes[row["session"]] = row["gated_vote"]
            fwds[row["session"]] = float(row["fwd_return"])
    return votes, fwds


def load_usic_fires(cur, sym):
    """date -> list of setup names fired that day (horizon=10)."""
    fires = defaultdict(list)
    rows = cur.execute(
        "SELECT candidate_date, setup FROM outcomes "
        "WHERE symbol=? AND horizon=? AND forward_return_pct IS NOT NULL",
        (sym, HORIZON)).fetchall()
    for d, s in rows:
        fires[d].append(s)
    return fires


def main():
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cells = defaultdict(list)          # (usic, classifier) -> [fwd]
    per_name = {}

    for sym in SYMBOLS:
        votes, fwds = load_classifier_votes(sym)
        if votes is None:
            print(f"{sym}: no vote dump, run with BT_DUMPVOTES=1")
            continue
        fires = load_usic_fires(cur, sym)
        name_cells = defaultdict(list)
        for sess, vote in votes.items():
            usic = sess in fires
            cls = vote
            fwd = fwds[sess]
            key = ("USIC" if usic else "no-USIC", cls)
            name_cells[key].append(fwd)
            cells[key].append(fwd)
        per_name[sym] = (name_cells, len(fires))

    def show(cellmap, title):
        print(f"\n--- {title} ---")
        print(f"  {'cell':28s} {'n':>4s}  {'hit%':>6s}  {'avg fwd%':>9s}")
        for uk in ("USIC", "no-USIC"):
            for ck in ("up", "down", "neutral", "abstain", ""):
                rows = cellmap.get((uk, ck))
                if not rows:
                    continue
                hit = sum(1 for f in rows if f > 0) / len(rows) * 100
                avg = sum(rows) / len(rows) * 100
                label = f"{uk} + classifier {ck or '(none)'}"
                print(f"  {label:28s} {len(rows):4d}  {hit:6.1f}  {avg:+9.2f}")

    for sym, (cm, nf) in per_name.items():
        show(cm, f"{sym} (USIC fired on {nf} dates)")
    show(cells, "POOLED across 4 names")

    con.close()


if __name__ == "__main__":
    main()
