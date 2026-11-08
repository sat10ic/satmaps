"""Numeric check of compute_group_burst() before a full build.

Lifts the function out of the builder and drives it with the REAL Sugar member
distribution measured from the 2026-09-25 payload, plus edge cases (all flat, single
outlier, tiny group, big-but-flat group).

Run: py -3.12 _sb_test_burst.py
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent
src = (ROOT / "build_theme_matrix.py").read_text(encoding="utf-8")
i = src.index("def compute_group_burst")
j = src.index("# ---------------------------------------------------------------------------\n# V1 trade-plan engine")
ns = {"math": __import__("math")}
exec(src[i:j], ns)  # noqa: S102 - throwaway diagnostic
f = ns["compute_group_burst"]

# Real Sugar rVol distribution from the 2026-09-25 payload (27 members with rVol).
SUGAR_RVOL = [15.01, 11.67, 11.07, 11.02, 9.05, 8.43, 5.42, 4.10, 3.75, 3.70, 3.43,
              3.26, 3.02, 2.82, 2.32, 1.94, 1.81, 1.68, 1.51, 1.45, 1.42, 1.14,
              1.07, 1.05, 1.02, 0.99, 0.52]
# 8 thrust members and a 0.46 share of members up >= 5% (both measured).


def mk(rvols, n_thrust, up5, n_total=None):
    items = []
    for k, v in enumerate(rvols):
        items.append({"rvol20": v, "thrust": k < n_thrust,
                      "c": 6.0 if k < up5 else 0.5})
    while len(items) < (n_total or len(rvols)):
        items.append({"rvol20": None, "thrust": False, "c": 0.1})
    return items


cases = [
    ("sugar 2026-09-25 (27 rVol, 8 thrust, 13 up>=5%)", mk(SUGAR_RVOL, 8, 13, 28), 13),
    ("all flat (27 x 1.0, no thrust)", mk([1.0] * 27, 0, 0, 28), 13),
    ("one outlier only (1 x 200, rest 1.0)", mk([200.0] + [1.0] * 26, 0, 1, 28), 13),
    ("big but flat (10 x 3.5, rest 0.9, no thrust, no up5)", mk([3.5] * 10 + [0.9] * 17, 0, 0, 28), 13),
    ("tiny group (4 members, 3 firing)", mk([6.0, 5.0, 4.0, 0.9], 2, 3, 4), 3),
    ("borderline (6 members, 2 firing at 4x, 2 thrust)", mk([4.0, 4.0, 1.0, 1.0, 1.0, 1.0], 2, 2, 6), 4),
    ("20 members, 5 firing, 1 thrust, up5=0.15", mk([7.0] * 5 + [1.1] * 15, 1, 3, 20), 12),
]

print(f"{'case':52} {'burstN':>7} {'min':>4} {'thrust':>6} {'up5%':>6} {'p90':>7} {'max':>8} {'state':>7}")
for label, items, elig in cases:
    r = f(items, eligible_n=elig)
    print(f"{label:52} {r['burstN']:>7} {str(r['burstMinFire']):>4} {r['thrustN']:>6} "
          f"{r['flowUpFrac']:>6} {str(r['burstP90']):>7} {str(r['burstMax']):>8} {str(r['burstState']):>7}")

print("\nexpected: sugar=BURST, all-flat=None, one-outlier=None, big-but-flat=None,")
print("          tiny-group=None (n<6 disabled), borderline=None (needs 3), 20-member=None (needs 5)")
