#!/usr/bin/env python
"""Hand-checkable fixtures for Gate G5a character fields."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

from tools.character_study import (  # noqa: E402
    block_bootstrap_diff,
    character_bucket,
    chop_persistence,
    efficiency_ratio_prior,
    gap_fade_rate_prior,
    rolling_mean_prior,
)

CHECKS = []


def check(name: str, cond: bool, detail: str = "") -> None:
    CHECKS.append((name, bool(cond), detail))


def approx(a, b, tol=1e-9) -> bool:
    return a is not None and b is not None and abs(float(a) - float(b)) <= tol


print("# test_character_fields — pin point-in-time character maths")

# eff20 = |net 20-session move| / sum(|daily moves|), using only closes before t.
straight = np.arange(100.0, 131.0)
eff = efficiency_ratio_prior(straight, 20)
check("eff20 on a straight line is exactly 1", approx(eff[30], 1.0), f"got {eff[30]!r}")
check("eff20 is undefined until 21 prior closes exist", not np.isfinite(eff[20]),
      f"eff[20]={eff[20]!r}")
check("eff20 excludes the signal close", approx(eff[21], 1.0), f"got {eff[21]!r}")

# Alternating between the same two prices returns to its start after 20 moves.
choppy_close = np.array([100.0 if i % 2 == 0 else 105.0 for i in range(33)])
eff_c = efficiency_ratio_prior(choppy_close, 20)
check("eff20 on pure chop is 0", approx(eff_c[-1], 0.0), f"got {eff_c[-1]!r}")
check("eff20 is bounded to [0,1]", bool(np.nanmin(eff_c) >= 0 and np.nanmax(eff) <= 1),
      f"range {np.nanmin(eff_c)}..{np.nanmax(eff)}")
check("pure chop lands in the choppy bucket",
      character_bucket(float(eff_c[-1]), 0.1) == "choppy")

# chopPersistence: each flag s is scored on s+1..s+3 against ADR known at s.
N = 80
adr = np.full(N, 4.0)            # 0.5 ADR = 2%
quiet = np.full(N, 0.005)        # 0.5% — inside
loud = np.full(N, 0.05)          # 5% — outside
tight_all = np.ones(N, dtype=bool)
cp_quiet = chop_persistence(tight_all, quiet, adr)
cp_loud = chop_persistence(tight_all, loud, adr)
check("chopPersistence = 1 when every flagged path stays quiet",
      approx(cp_quiet[79], 1.0), f"got {cp_quiet[79]!r}")
check("chopPersistence = 0 when every flagged path breaks out",
      approx(cp_loud[79], 0.0), f"got {cp_loud[79]!r}")
none_on = np.zeros(N, dtype=bool)
cp_none = chop_persistence(none_on, quiet, adr)
check("chopPersistence is NaN when no prior session was flagged",
      not np.isfinite(cp_none[79]), f"got {cp_none[79]!r}")

# At t=79, t-4 is 75. Its next three are 76,77,78: all strictly before t.
flag_t4 = np.zeros(N, dtype=bool)
flag_t4[75] = True
check("chopPersistence includes t-4 without reading t",
      approx(chop_persistence(flag_t4, quiet, adr)[79], 1.0))
flag_t3 = np.zeros(N, dtype=bool)
flag_t3[76] = True
check("chopPersistence excludes t-3",
      not np.isfinite(chop_persistence(flag_t3, quiet, adr)[79]))

# The threshold must be ADR at the flag, not an ADR learned in the following sessions.
adr_shift = adr.copy()
adr_shift[40] = 2.0              # 0.5 ADR at flag = 1%
adr_shift[41:44] = 20.0          # future ADR would incorrectly make 5% look quiet
ret_shift = quiet.copy()
ret_shift[41:44] = 0.05
one_flag = np.zeros(N, dtype=bool)
one_flag[40] = True
check("chopPersistence uses ADR known at the flagged session",
      approx(chop_persistence(one_flag, ret_shift, adr_shift)[79], 0.0))

# Character bucket boundaries from the spec.
check("bucket: high eff20, low chop -> clean", character_bucket(0.90, 0.10) == "clean")
check("bucket: low eff20 -> choppy", character_bucket(0.05, 0.10) == "choppy")
check("bucket: high chop -> choppy", character_bucket(0.90, 0.60) == "choppy")
check("bucket: between cuts -> mixed", character_bucket(0.30, 0.40) == "mixed")
check("bucket: clean boundary inclusive", character_bucket(0.35, 0.30) == "clean")
check("bucket: choppy boundary inclusive", character_bucket(0.90, 0.50) == "choppy")

# rolling_mean_prior never consumes the value at the signal index.
x = np.arange(1.0, 31.0)
r = rolling_mean_prior(x, 20, 10)
check("prior mean undefined before 20 prior observations", not np.isfinite(r[19]))
check("prior mean at t=20 is mean(1..20)",
      approx(r[20], np.mean(np.arange(1.0, 21.0))), f"got {r[20]!r}")
check("prior mean excludes current value",
      approx(r[29], np.mean(np.arange(10.0, 30.0))), f"got {r[29]!r}")
with_nan = x.copy()
with_nan[10] = np.nan
rn = rolling_mean_prior(with_nan, 20, 10)
expected = np.mean(np.array([v for v in np.arange(1.0, 21.0) if v != 11.0]))
check("prior mean averages available values when one is NaN",
      approx(rn[20], expected), f"got {rn[20]!r} expected {expected!r}")
mostly_nan = x.copy()
mostly_nan[1:12] = np.nan
rm = rolling_mean_prior(mostly_nan, 20, 10)
check("prior mean refuses a window below its count floor", not np.isfinite(rm[20]))

# gapFadeRate means close below the session OPEN, and excludes signal t.
gap = np.array([0.0, 4.0, 5.0, 2.0, 6.0, 0.0])
opn = np.array([100.0, 104.0, 105.0, 102.0, 106.0, 100.0])
cls = np.array([100.0, 103.0, 106.0, 101.0, 105.0, 100.0])
gf = gap_fade_rate_prior(gap, opn, cls, window=5, min_gaps=2)
check("gapFadeRate uses close < open", approx(gf[5], 2.0 / 3.0), f"got {gf[5]!r}")
check("gapFadeRate excludes the signal session", not np.isfinite(gf[2]),
      f"got {gf[2]!r}; only one prior qualifying gap exists")

# Only YYYY-MM keys may enter the calendar-month bootstrap. Summary arrays carried in
# the same dictionaries must not be resampled as if they were months.
a_month = {"2026-01": [2.0] * 250, "all": [-100.0] * 1000, "eff20": [-50.0] * 1000}
b_month = {"2026-01": [1.0] * 250, "all": [100.0] * 1000, "chop": [50.0] * 1000}
obs, lo, hi, na, nb = block_bootstrap_diff(a_month, b_month, n_boot=100, seed=7)
check("bootstrap ignores non-month summary keys", approx(obs, 1.0) and approx(lo, 1.0)
      and approx(hi, 1.0), f"got obs={obs!r}, ci={lo!r}..{hi!r}")
check("bootstrap counts only calendar-month outcomes", na == 250 and nb == 250,
      f"got n={na}/{nb}")

fails = [c for c in CHECKS if not c[1]]
for name, ok, detail in CHECKS:
    if not ok:
        print(f"  FAIL  {name}   {detail[:170]}")
print(f"RECEIPT: {len(fails)} failed of {len(CHECKS)} assertions")
print("test_character_fields: " + ("PASS" if not fails else "FAILED"))
sys.exit(1 if fails else 0)
