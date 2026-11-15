#!/usr/bin/env python3
"""Tests for web/tools/liquid_age.py. Synthetic checks always; with BHAV set, also the real store against the group-strength audit's
own counts (design/data/rs_group_audit_extra.json: 271,519 liquid stock-evenings on its 301 signal evenings, 7,806 of them in the
stock's first 20 evenings on the list). Run from SatMaps/:  [BHAV=<folder>] python3 web/tools/test_liquid_age.py   (exit 1 on a failure)"""
import json, os, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import liquid_age as LA
fails, passes = [], [0]


def check(ok, name, info=""):
    (passes.__setitem__(0, passes[0] + 1) if ok else fails.append(f"FAIL  {name}  {info}"))


# ---- synthetic: the audit's own loop (rs_group_audit.py: for u in range(T): ever[u] = run; run = run + U[u])
rng = np.random.default_rng(3)
U = rng.random((60, 7)) < 0.6
U[:, 0] = False; U[:, 1] = True; U[:30, 2] = False; U[30:, 2] = True
ever = np.zeros(U.shape, int); run = np.zeros(U.shape[1], int)
for u in range(U.shape[0]):
    ever[u] = run; run = run + U[u]
A = LA.liquid_age(U)
check(np.array_equal(A, ever), "liquid_age equals the audit's loop (evenings in the list strictly before t)")
check(A[0].sum() == 0, "no age on the first evening")
check((A[:, 0] == 0).all(), "a stock never in the list has age 0 throughout")
check(np.array_equal(A[:, 1], np.arange(60)), "a stock always in the list has age t on evening t")
check(A[49, 2] == 19 and A[50, 2] == 20 and not LA.seasoned(A)[49, 2] and LA.seasoned(A)[50, 2], "seasoned from the 21st evening in the list (20 before it)")
check((np.diff(A, axis=0) == U[:-1].astype(int)).all(), "age rises by one exactly after an evening in the list")
check(LA.SEASONED_AT == 20, "the threshold is 20 evenings")
check(LA.age_of(A, ["d0", "d1"], ["X", "Y"], "Y", "d1") == int(A[1, 1]) and LA.age_of(A, ["d0"], ["X"], "Z", "d0") is None and LA.age_of(A, ["d0"], ["X"], "X", "d9") is None,
      "age_of: one stock-evening, None when the symbol or evening is missing")
check(LA.liquid_age(np.zeros((1, 3), bool)).shape == (1, 3), "one evening: shape kept")

# ---- real store against the audit's counts
if os.environ.get("BHAV"):
    import panel_fixed as PF
    P = PF.load_panel(); dates = [str(d) for d in P.dates]
    Ur = LA.liquid_list(P); Ar = LA.liquid_age(Ur)
    X = json.loads((H.parents[1] / "design" / "data" / "rs_group_audit_extra.json").read_text())["newly_liquid"]
    tf = next(i for i, d in enumerate(dates) if d >= "2025-06-17"); tl = P.T - 1 - 39 - 10
    sig = [t for t in range(tf, tl + 1) if Ur[t].any()]
    rows = int(Ur[sig].sum()); new = int((Ur[sig] & ~LA.seasoned(Ar[sig])).sum())
    check(len(sig) == 301, "real store: 301 signal evenings (the group-strength window)", len(sig))
    check(rows == X["all_rows"]["rows"], "real store: liquid stock-evenings equal the audit's", [rows, X["all_rows"]["rows"]])
    check(new == X["groups"]["first_20_liquid_evenings"]["rows"], "real store: stock-evenings in the first 20 liquid evenings equal the audit's", [new, X["groups"]["first_20_liquid_evenings"]["rows"]])
    print(f"real store {dates[0]}..{dates[-1]}: {rows:,} liquid stock-evenings, {new:,} newly liquid")
else:
    print("BHAV not set: real-store checks skipped")
for x in fails: print(x)
print(f"{passes[0]} of {passes[0] + len(fails)} PASS")
sys.exit(1 if fails else 0)
