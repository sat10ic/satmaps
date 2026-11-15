#!/usr/bin/env python3
"""Script-style tests for web/tools/group_core.py (16 Nov 2026): leave-one-out, the counting rule, the group rank, every registered
cell at its boundary, the placebo shuffle, and no look-ahead (a store cut at t gives the same figures on 3 evenings; needs $BHAV).
Usage, from SatMaps/: python3 web/tools/test_group_core.py   (exit 1 on any failure)"""
import os, sys, warnings
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import group_core as GC
warnings.simplefilter("ignore", RuntimeWarning)
FAIL = []


def check(ok, what):
    print(("PASS " if ok else "FAIL ") + what)
    if not ok: FAIL.append(what)


# ================================================================== a hand-made panel: 80 sessions, 13 stocks
T, N = 80, 13
AC = np.ones((T, N)) * 100.0; AH = AC * 1.01
lab = np.array([0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 2, -1])      # group 0: 6 members, group 1: 5 members, group 2: 1 member, stock 12 none
t = 79
AC[t, 0] = 200.0                                               # stock 0 doubled over 60 sessions; everyone else flat
AC[t, 6:11] = 110.0                                            # group 1 up 10%
AH[t] = AC[t] * 1.01
U = np.ones(N, bool); rs = np.linspace(10, 100, N)
f = GC.features(AC, AH, t, U, U, lab, 3, rs)
check(abs(f["r60_loo"][0] - 0.0) < 1e-12, "leave-one-out: stock 0's own +100% is not in its group's figure (others flat -> 0)")
check(abs(f["r60_loo"][1] - 0.2) < 1e-12, "leave-one-out: stock 1's group figure includes stock 0 (1.0 / 5 = 0.2)")
check(f["others"][0] == 5 and f["others"][6] == 4, "others counted: 5 in group 0, 4 in group 1")
check(np.isfinite(f["pct60"][6]), "group of 5 counts (each member has 4 others)")
check(not np.isfinite(f["pct60"][11]) and not np.isfinite(f["pct60"][12]), "group of 1 and no group: no group rank")
# two counting groups (0 full = 1/6, 1 full = 0.1); stock 0 loo 0.0 -> below group 1 -> pct = 100 * (1 + 0) / 2 = 50
check(abs(f["pct60"][0] - 50.0) < 1e-9, "rank: stock 0 (loo 0.0 < group 1's 0.1) -> 50")
check(abs(f["pct60"][1] - 100.0) < 1e-9, "rank: stock 1 (loo 0.2 > group 1's 0.1) -> 100")
check(abs(f["pct60"][6] - 50.0) < 1e-9, "rank: group 1 member (loo 0.1 < group 0's 1/6) -> 50")
# a group of 4 does not count
lab4 = lab.copy(); lab4[10] = -1
f4 = GC.features(AC, AH, t, U, U, lab4, 3, rs)
check(not np.isfinite(f4["pct60"][6]), "group of 4 does not count")
# stock outside the universe does not enter its group's figures
U2 = U.copy(); U2[0] = False
f2 = GC.features(AC, AH, t, U2, U2, lab, 3, rs)
check(abs(f2["r60_loo"][1] - 0.0) < 1e-12, "a stock outside the universe is left out of its group's figures")
# in-group rank by 63-session move: stock 0 is the leader of group 0; ties at the top
check(bool(f["top2"][0]) and f["in_pct"][0] == 100.0, "in-group: stock 0 top-2 and in-group percentile 100")
check(bool(f["top2"][1]) and abs(f["in_pct"][1] - 100 / 6) < 1e-9, "in-group ties: five equal members each have 1 higher -> top-2; percentile 100 x 1 / 6")
# breadth: stock 0 above its 50-day mean, others at it (not above) -> for stock 1: 1 of 5 others = 20%
check(abs(f["breadth"][1] - 20.0) < 1e-9 and abs(f["breadth"][0] - 0.0) < 1e-9, "breadth leave-one-out (stock 1: 20%, stock 0: 0%)")
# thrust: breadth 10 sessions earlier all flat (0) -> thrust = breadth
check(abs(f["thrust"][1] - 20.0) < 1e-9, "thrust = breadth now minus breadth 10 sessions ago")
# near the 60-session high (0.90 boundary)
AC2 = AC.copy(); AH2 = AH.copy(); AH2[50, 3] = 125.0; AC2[t, 3] = 112.5; AH2[t, 3] = 113.0
f5 = GC.features(AC2, AH2, t, U, U, lab, 3, rs)
check(bool(f5["near_hi"][3]), "within 10% of the 60-session high: close = 0.90 x high counts")
AC2[t, 3] = 112.49; f5 = GC.features(AC2, AH2, t, U, U, lab, 3, rs)
check(not bool(f5["near_hi"][3]), "close just under 0.90 x high does not count")
AH2[19, 4] = 1000.0; f5 = GC.features(AC2, AH2, t, U, U, lab, 3, rs)
check(bool(f5["near_hi"][4]), "a high 61 sessions back is outside the 60-session window")

# ================================================================== cells at their boundaries (hand-made feature rows)
def mk(**kw):
    base = {"pct60": np.nan, "top2": False, "in_pct": np.nan, "thrust": np.nan, "near_hi": False}
    base.update(kw); return {k: np.array([v]) for k, v in base.items()}


def cell(name, rs_, chg=np.nan, **kw):
    return bool(GC.cells(mk(**kw), np.array([rs_], float), np.array([chg], float), np.array([True]))[name][0])


check(cell("SS_GS", 80, pct60=80.01) and not cell("SS_GS", 79.99, pct60=90) and not cell("SS_GS", 85, pct60=80.0), "SS_GS: rank 80 in, 79.99 out; group pct 80.0 out, 80.01 in")
check(cell("SS_GN", 80, pct60=80.0) and not cell("SS_GN", 80, pct60=np.nan), "SS_GN: group pct 80.0 is 'not strong'; no counting group is outside")
check(cell("SN_GS", 79.99, pct60=81) and cell("SN_GN", 79.99, pct60=10), "SN_GS / SN_GN")
check(cell("GROUP_WEAK", 50, pct60=20.0) and not cell("GROUP_WEAK", 50, pct60=20.01), "GROUP_WEAK: pct 20 in, 20.01 out")
check(cell("LEADER_IN_LEADER", 90, pct60=81, top2=True) and not cell("LEADER_IN_LEADER", 89.99, pct60=81, top2=True)
      and not cell("LEADER_IN_LEADER", 95, pct60=81, top2=False) and not cell("LEADER_IN_LEADER", 95, pct60=80, top2=True), "LEADER_IN_LEADER: rank 90, top-2, top fifth")
check(cell("LAGGARD_IN_LEADER", 10, pct60=81, in_pct=50) and not cell("LAGGARD_IN_LEADER", 10, pct60=81, in_pct=50.01), "LAGGARD_IN_LEADER: in-group pct 50 in, 50.01 out")
check(cell("LEADER_IN_LAGGARD", 90, pct60=40) and not cell("LEADER_IN_LAGGARD", 90, pct60=40.01), "LEADER_IN_LAGGARD: group pct 40 in, 40.01 out")
check(cell("GROUP_THRUST", 10, thrust=25, near_hi=True) and not cell("GROUP_THRUST", 10, thrust=24.99, near_hi=True)
      and not cell("GROUP_THRUST", 10, thrust=30, near_hi=False), "GROUP_THRUST: +25 points and near the high")
check(cell("RISING_STRENGTH", 60, 10, pct60=60.01) and not cell("RISING_STRENGTH", 90, 10, pct60=70) and not cell("RISING_STRENGTH", 59.99, 10, pct60=70)
      and not cell("RISING_STRENGTH", 70, 9.99, pct60=70) and not cell("RISING_STRENGTH", 70, 12, pct60=60.0) and not cell("RISING_STRENGTH", 70, np.nan, pct60=70),
      "RISING_STRENGTH: rank 60 to under 90, +10 points, group pct over 60, strength change known")
check(GC.rs_word(10) == "rising" and GC.rs_word(-10) == "fading" and GC.rs_word(9.9) == "flat", "strength change words at +/-10")
check(list(GC.strength_decile(np.array([0.5, 9.99, 10, 99.9, 100, np.nan]))) == [0, 0, 1, 9, 9, -1], "strength decile")

# ================================================================== placebo shuffle keeps the decile composition
rng = np.random.default_rng(3); labs = rng.integers(-1, 6, 400); dec = rng.integers(0, 10, 400); Ur = rng.random(400) < 0.8
sh = GC.shuffle_within(labs, dec, Ur, np.random.default_rng(1))
same = all(sorted(labs[Ur & (dec == d)]) == sorted(sh[Ur & (dec == d)]) for d in range(10))
check(same and (sh[~Ur] == labs[~Ur]).all() and (sh != labs).any(), "shuffle: labels permuted only within deciles of universe rows")
br = GC.boot_ratio(np.ones(40), np.full(40, 0.5))
check(br is not None and br["lift"] == 2.0 and br["lo"] == 2.0, "boot_ratio: constant series -> lift 2.0")

# ================================================================== no look-ahead: a store cut at t gives the same figures (3 evenings)
if os.environ.get("BHAV"):
    import panel_fixed as PF, stalk_core as SC, explosion_core as X, build_cloud_daily as BCD
    tax, themes, _ = BCD.taxonomy()
    full = PF.load_panel(); LB, _ = GC.labels_from_taxonomy(full.syms, tax, themes)
    for date in ("2025-09-01", "2026-02-02", "2026-06-15"):
        tf = full.dates.index(date)
        os.environ["STALK_UNTIL"] = date; cut = PF.load_panel(); del os.environ["STALK_UNTIL"]
        tc = cut.T - 1; jc = np.array([full.syms.index(s) for s in cut.syms])
        Sf, Sc = SC.score_day(full, tf), SC.score_day(cut, tc)
        Uf = X.universe_mask(full, tf, Sf)[jc]; Uc = X.universe_mask(cut, tc, Sc)
        Uf10 = X.universe_mask(full, tf - 10, SC.score_day(full, tf - 10))[jc]
        lab_c = LB["industry"][0][jc]; G = len(LB["industry"][1])
        ff = GC.features(full.AC[:, jc], full.AH[:, jc], tf, Uf, Uf10, lab_c, G, Sf["rs"][jc])
        fc = GC.features(cut.AC, cut.AH, tc, Uf, Uf10, lab_c, G, Sc["rs"])
        same = all(np.allclose(ff[k], fc[k], equal_nan=True, rtol=1e-9, atol=1e-9) for k in ("pct60", "pct20", "r60_loo", "breadth", "thrust", "in_pct", "top2", "near_hi"))
        check(same and np.allclose(Sf["rs"][jc], Sc["rs"], equal_nan=True), f"cut store at {date}: group figures and rank identical (same universe)")
        nd = int((Uf != Uc).sum())
        print(f"NOTE {date}: universe rows differing between full and cut store = {nd} (fund screen clause (c) reads the whole store; frozen, inherited)")
else:
    print("SKIP cut-store test: set BHAV")

print(f"{'ALL PASS' if not FAIL else str(len(FAIL)) + ' FAILED'}")
sys.exit(1 if FAIL else 0)
