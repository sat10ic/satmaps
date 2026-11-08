import math
import numpy as np

from tools.research.flow.flow_panel import prior_streaks, rolling_z, expanding_p10
from tools.research.flow.flow_streak_study import hac_mean, bh_fdr


def test_streaks_lag_and_break_on_missing():
    sell, buy = prior_streaks([-2, -3, 4, 5, None, -1, 0])
    assert sell == [None, 1, 2, 0, 0, None, 1]
    assert buy == [None, 0, 0, 1, 2, None, 0]


def test_z60_minimum_and_session_window():
    x = list(range(80))
    z = rolling_z(x, 60, 20)
    assert all(v is None for v in z[:19])
    assert math.isclose(z[19], (19 - 9.5) / np.std(x[:20], ddof=1))
    assert math.isclose(z[-1], (79 - np.mean(x[-60:])) / np.std(x[-60:], ddof=1))
    assert rolling_z([1] * 30, 60, 20)[-1] is None


def test_expanding_threshold_has_no_future_leak():
    x = list(range(25, 0, -1))
    old = expanding_p10(x, .1, 20)
    new = expanding_p10(x + [1000, -1000], .1, 20)
    assert old == tuple(a[:len(x)] for a in new)
    assert old[0][:19] == [None] * 19


def test_hac_ar1_is_less_confident_than_naive():
    rng = np.random.default_rng(71)
    x = np.zeros(2000)
    for i in range(1, len(x)):
        x[i] = .85 * x[i - 1] + rng.normal()
    x += .2
    result = hac_mean(x, 20)
    naive = x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))
    assert abs(result['t']) < abs(naive) / 2
    # Second route: explicit Bartlett covariance matrix identity, no library estimator.
    u = x - x.mean()
    longvar = np.dot(u, u)
    for lag in range(1, 21):
        longvar += 2 * (1 - lag / 21) * sum(u[i] * u[i - lag] for i in range(lag, len(u)))
    se = math.sqrt(longvar) / len(x)
    assert math.isclose(result['t'], x.mean() / se, rel_tol=1e-10)


def test_bh_preserves_missing_cells_and_order():
    assert bh_fdr([.01, None, .04, .2]) == [.03, None, .06, .20000000000000004]
