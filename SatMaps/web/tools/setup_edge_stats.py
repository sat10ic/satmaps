"""Setup-type edge summary for the SETUPS chart (VISUAL_REDESIGN_SPEC_2026-11-01 SU3, section 0.2).

The old field medianR15d was the median of a stop-heavy sample: about half the trades sit at exactly -1R, so the median was -1.0 for
every type that triggered. These helpers replace it with a win rate, a mean R with a 95% bootstrap CI, and n.

Net R uses the same cost model as snipe_ledger._exit: cost (in R) = (cost_buy * entry + cost_sell * exit_price) / risk, with the tier
from snipe_ledger.liquidity_tier_cr. The caller passes the costs; this module does no lookups of its own."""
import math
import random

BOOT_N = 2000
BOOT_SEED = 20261101   # fixed, so the CI is reproducible for the same trades
WIN_R = 1.0


def _clean(values):
    return [float(v) for v in values if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)]


def net_r(gross_r, entry, stop, cost_buy, cost_sell):
    """Net R of a trade that ends at `gross_r` (in R from the entry), with entry and stop prices. Matches snipe_ledger._exit."""
    risk = entry - stop
    if risk <= 0:
        return None
    exit_px = entry + gross_r * risk
    cost = (cost_buy * entry + cost_sell * exit_px) / risk
    return gross_r - cost


def mean_ci95(values, n_boot=BOOT_N, seed=BOOT_SEED):
    """(mean, [lo, hi]) with a percentile bootstrap 95% CI. CI is None under two values. (None, None) when empty."""
    v = _clean(values)
    n = len(v)
    if n == 0:
        return None, None
    mean = sum(v) / n
    if n < 2:
        return round(mean, 3), None
    rng = random.Random(seed)
    boots = sorted(sum(v[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    lo = boots[int(0.025 * (n_boot - 1))]
    hi = boots[int(0.975 * (n_boot - 1))]
    return round(mean, 3), [round(lo, 3), round(hi, 3)]


def win_rate_pct(values, threshold=WIN_R):
    """Percent of values at or above the threshold, rounded to a whole number. None when empty."""
    v = _clean(values)
    if not v:
        return None
    return round(100.0 * sum(1 for x in v if x >= threshold) / len(v))
