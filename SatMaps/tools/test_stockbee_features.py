"""Tests for tools/stockbee_features.py — synthetic hand-computed cases plus
an optional real-data smoke test. Run: python tools/test_stockbee_features.py
"""

import math
import os
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stockbee_features as sf


def flat_ohlc(n, price=100.0, hl_width=2.0):
    """n bars, constant price, constant high/low width (no gaps, no drift)."""
    close = np.full(n, price)
    high = close + hl_width / 2.0
    low = close - hl_width / 2.0
    open_ = close.copy()
    volume = np.full(n, 1000.0)
    return open_, high, low, close, volume


class TestTI65(unittest.TestCase):
    def test_flat_series_ratio_is_one(self):
        _, _, _, close, _ = flat_ohlc(70)
        self.assertAlmostEqual(sf.ti65(close), 1.0, places=9)

    def test_declining_series_below_one(self):
        close = 100.0 - np.arange(70) * 0.1  # monotonic decline
        val = sf.ti65(close)
        avg7_manual = np.mean(close[-7:])
        avg65_manual = np.mean(close[-65:])
        self.assertAlmostEqual(val, avg7_manual / avg65_manual, places=9)
        self.assertLess(val, 1.0)

    def test_insufficient_history_is_nan(self):
        close = np.full(64, 100.0)  # needs 65
        self.assertTrue(math.isnan(sf.ti65(close)))


class TestATRP(unittest.TestCase):
    def test_constant_true_range(self):
        # TR is constant 2.0 every bar (high-low=2, no gaps vs prior close)
        o, h, l, c, v = flat_ohlc(20, price=101.0, hl_width=2.0)
        val = sf.atrp(h, l, c)
        expected = 2.0 / 101.0 * 100.0
        self.assertAlmostEqual(val, expected, places=6)

    def test_insufficient_history_is_nan(self):
        o, h, l, c, v = flat_ohlc(10)
        self.assertTrue(math.isnan(sf.atrp(h, l, c)))

    def test_percentile_ranks_bounded(self):
        # 200-bar random-walk-ish series; percentile ranks must land in [0,100]
        rng = np.random.default_rng(7)
        c = 100.0 + np.cumsum(rng.normal(0, 1, 200))
        h = c + rng.uniform(0.5, 2.0, 200)
        l = c - rng.uniform(0.5, 2.0, 200)
        p126 = sf.atrp_pctile_126(h, l, c)
        p20 = sf.atrp_pctile_20(h, l, c)
        self.assertTrue(0.0 <= p126 <= 100.0)
        self.assertTrue(0.0 <= p20 <= 100.0)


class TestBBW(unittest.TestCase):
    def test_flat_close_zero_width(self):
        close = np.full(30, 50.0)
        self.assertAlmostEqual(sf.bbw(close), 0.0, places=9)

    def test_insufficient_history_is_nan(self):
        close = np.full(19, 50.0)
        self.assertTrue(math.isnan(sf.bbw(close)))


class TestReliability(unittest.TestCase):
    def test_insufficient_history_is_na(self):
        o, h, l, c, v = flat_ohlc(100)
        self.assertTrue(math.isnan(sf.reliability(h, l, c)))
        self.assertEqual(sf.reliability_status(h, l, c), "N/A")

    def test_strong_tight_uptrend_is_confirmed_or_caution(self):
        # 200-bar steady low-volatility uptrend -> high ti65, low ATRP percentile
        n = 200
        close = 100.0 * (1.003 ** np.arange(n))
        high = close * 1.002
        low = close * 0.998
        rel = sf.reliability(high, low, close)
        status = sf.reliability_status(high, low, close)
        self.assertFalse(math.isnan(rel))
        self.assertIn(status, ("CONFIRMED", "CAUTION"))
        self.assertGreaterEqual(rel, 0.0)

    def test_flat_series_is_avoid_or_emerging(self):
        # ti65 == 1.0 always -> ti65_normalized = clamp((1-0.95)*5,0,1) = 0.25 < 0.12? no, 0.25>=0.12
        # Use a genuinely below-trend flat/declining series so reliability < 0.12.
        n = 200
        close = 100.0 * (0.999 ** np.arange(n))  # slow decline -> ti65 < 0.95
        high = close * 1.02
        low = close * 0.98
        rel = sf.reliability(high, low, close)
        status = sf.reliability_status(high, low, close)
        self.assertFalse(math.isnan(rel))
        self.assertLess(rel, 0.12)
        self.assertIn(status, ("AVOID", "EMERGING"))


class TestExtensionBands(unittest.TestCase):
    def test_below_ma_band(self):
        # close well below its own SMA70 -> negative extension -> "Below MA"
        n = 90
        close = np.concatenate([np.full(70, 120.0), np.full(20, 90.0)])
        high = close + 1.0
        low = close - 1.0
        band = sf.ext_band_ma70(high, low, close)
        self.assertEqual(band, "Below MA")

    def test_danger_band(self):
        # ATR is tiny (tight range) and close is far above MA70 -> large ATR multiple
        n = 90
        close = np.concatenate([np.full(70, 100.0), 100.0 + np.arange(1, 21) * 3.0])
        high = close + 0.2
        low = close - 0.2
        band = sf.ext_band_ma70(high, low, close)
        self.assertEqual(band, "Danger")

    def test_insufficient_history_na(self):
        o, h, l, c, v = flat_ohlc(49)  # SMA50 needs 50 bars
        self.assertEqual(sf.ext_band_ma70(h, l, c), "N/A")
        self.assertEqual(sf.ext_band_ma50(h, l, c), "N/A")


class TestEma21Structure(unittest.TestCase):
    def test_rising_state_and_buyable_zone(self):
        n = 60
        # Gentle climb: EMA21 lag stays inside 1xATR of the current close given
        # the ATR from the constant 2.0 high-low width, so close stays buyable.
        close = 100.0 + np.arange(n) * 0.1
        high = close + 1.0
        low = close - 1.0
        state = sf.ema21_state(high, low, close)
        self.assertEqual(state, "RISING")
        self.assertTrue(sf.buyable_zone(high, low, close))

    def test_falling_state(self):
        n = 40
        close = 140.0 - np.arange(n) * 0.5
        high = close + 1.0
        low = close - 1.0
        self.assertEqual(sf.ema21_state(high, low, close), "FALLING")

    def test_not_buyable_when_far_above_bands(self):
        n = 40
        close = np.full(n, 100.0)
        close[-1] = 500.0  # single huge spike, far above ema21_high + 1*ATR
        high = close + 1.0
        low = close - 1.0
        self.assertFalse(sf.buyable_zone(high, low, close))

    def test_insufficient_history_na(self):
        o, h, l, c, v = flat_ohlc(15)
        self.assertEqual(sf.ema21_state(h, l, c), "N/A")
        self.assertIsNone(sf.buyable_zone(h, l, c))


class TestCycleCounter(unittest.TestCase):
    def test_streak_builds_then_resets(self):
        # Long flat warm-up (EMA21 settles at ~100), a 20-bar climb (streak
        # builds to 19), a sharp one-bar crash (HIGH dives below the EMA-low
        # band -> forced reset, completed cycle #1 length=19), a second long
        # climb that re-crosses the (still-elevated) EMA and builds a 25-bar
        # streak, then a second crash (completed cycle #2 length=25).
        warm = np.full(40, 100.0)
        climb1 = 100.0 + np.arange(1, 21) * 1.0
        crash1 = np.array([climb1[-1] - 40.0])
        climb2 = crash1[0] + np.arange(1, 41) * 1.0
        crash2 = np.array([climb2[-1] - 60.0])
        climb3 = crash2[0] + np.arange(1, 11) * 1.0
        close = np.concatenate([warm, climb1, crash1, climb2, crash2, climb3])
        high = close + 1.0
        low = close - 1.0
        idx_crash1 = len(warm) + len(climb1)
        idx_crash2 = idx_crash1 + 1 + len(climb2)
        high[idx_crash1] = crash1[0] - 5.0  # forces high < EMA-low -> reset #1
        high[idx_crash2] = crash2[0] - 5.0  # forces high < EMA-low -> reset #2

        series = sf.cycle_counter_series(high, low, close)
        count = series["count"]
        z = series["z"]

        # Before any bar goes fully-above (flat warm-up, EMA21 already defined
        # by bar 25 since 25 >= 21), count is 0.
        self.assertEqual(count[25], 0)
        # z-score is NaN until at least ONE streak has completed (single-point
        # population has std=0, so it stays NaN through the first reset too).
        self.assertTrue(np.isnan(z[idx_crash1]))
        # The streak that was building (19 bars) collapses to 0 on the crash bar.
        self.assertEqual(count[idx_crash1], 0)
        self.assertGreater(count[idx_crash1 - 1], 15)
        # After the SECOND completed cycle (a different length than the first),
        # the population std != 0 and z becomes a defined, negative number
        # (count reset to 0, well below the two completed cycles' mean).
        self.assertFalse(np.isnan(z[idx_crash2]))
        self.assertLess(z[idx_crash2], 0.0)

    def test_insufficient_history_is_nan(self):
        o, h, l, c, v = flat_ohlc(10)
        self.assertTrue(math.isnan(sf.cycle_day(h, l, c)))


class TestAntsTTT(unittest.TestCase):
    def _quiet_series(self, n=105):
        # Perfectly flat close -> 3-bar and today %chg are both 0, and close is
        # never > 1.2x prior close so no bar is ever a gap bar.
        close = np.full(n, 100.0)
        high = close + 0.1
        low = close - 0.1
        volume = np.full(n, 1000.0)
        return high, low, close, volume

    def test_passes_when_tight_and_liquid(self):
        high, low, close, volume = self._quiet_series()
        self.assertTrue(sf.ants_ttt(close, high, low, volume, liquidity_floor=500))

    def test_fails_when_liquidity_floor_not_met(self):
        high, low, close, volume = self._quiet_series()
        self.assertFalse(sf.ants_ttt(close, high, low, volume, liquidity_floor=5000))

    def test_fails_on_todays_big_move(self):
        high, low, close, volume = self._quiet_series()
        close = close.copy()
        close[-1] = close[-2] * 1.01  # +1% today, well over the 0.3% tight-range cap
        high = close + 0.1
        low = close - 0.1
        self.assertFalse(sf.ants_ttt(close, high, low, volume))

    def test_insufficient_history_is_none(self):
        high, low, close, volume = self._quiet_series(n=50)
        self.assertIsNone(sf.ants_ttt(close, high, low, volume))


class TestAntsMWG(unittest.TestCase):
    def test_passes_on_momentum_without_gaps(self):
        # 130 quiet flat bars, then TI65 pushed just over 1.05 via a slow multi-day
        # climb (no single-day gap), then one final bar with a controlled <=0.4% move.
        warm = np.full(100, 100.0)
        # 30 gentle up-days at +0.68%/day compounds to close/min30 >= 1.20
        # (the mom1 momentum leg) without any single-day gap.
        climb = 100.0 * (1.0068 ** np.arange(1, 31))
        close = np.concatenate([warm, climb])
        close[-1] = close[-2] * 1.001  # today's move well under 0.4%
        high = close + 0.05
        low = close - 0.05
        volume = np.full(len(close), 1000.0)
        result = sf.ants_mwg(close, high, low, volume, liquidity_floor=500)
        self.assertTrue(result)

    def test_fails_on_large_today_move(self):
        # Same momentum-qualifying climb as the pass case, but today's move
        # itself is a disqualifying 5% jump (also trips the gap-bar check,
        # since 1.05 < 1.2 it is not literally a "gap bar" by that specific
        # rule, but it still fails the |today %chg| <= 0.4% controlled-move gate).
        warm = np.full(100, 100.0)
        climb = 100.0 * (1.0068 ** np.arange(1, 31))
        close = np.concatenate([warm, climb])
        close[-1] = close[-2] * 1.05
        high = close + 0.05
        low = close - 0.05
        volume = np.full(len(close), 1000.0)
        self.assertFalse(sf.ants_mwg(close, high, low, volume))

    def test_insufficient_history_is_none(self):
        close = np.full(20, 100.0)
        high, low = close + 0.1, close - 0.1
        volume = np.full(20, 1000.0)
        self.assertIsNone(sf.ants_mwg(close, high, low, volume))


class TestBullishCombo(unittest.TestCase):
    def test_condition1_pass(self):
        # 3 bars: stable pair (close[1]/close[2] within 2%), then a strong +2.5%
        # body candle closing at the day's high (close strength 1.0).
        open_ = np.array([100.0, 101.0, 101.5])
        close = np.array([100.5, 101.5, 104.0])   # today's body = (104-101.5)/101.5=2.46%
        high = np.array([100.6, 101.6, 104.0])
        low = np.array([99.9, 100.8, 101.4])
        volume = np.array([1000.0, 1000.0, 1000.0])
        self.assertTrue(sf.bullish_combo(open_, high, low, close, volume))

    def test_fails_close_strength(self):
        open_ = np.array([100.0, 101.0, 101.5])
        close = np.array([100.5, 101.5, 104.0])
        high = np.array([100.6, 101.6, 110.0])  # huge upper wick -> close strength << 0.70
        low = np.array([99.9, 100.8, 101.4])
        volume = np.array([1000.0, 1000.0, 1000.0])
        self.assertFalse(sf.bullish_combo(open_, high, low, close, volume))

    def test_insufficient_history_is_none(self):
        open_ = np.array([100.0, 101.0])
        close = np.array([100.5, 101.5])
        high = np.array([100.6, 101.6])
        low = np.array([99.9, 100.8])
        volume = np.array([1000.0, 1000.0])
        self.assertIsNone(sf.bullish_combo(open_, high, low, close, volume))


class TestMB4(unittest.TestCase):
    def test_up_pass(self):
        close = np.array([100.0, 105.0])
        volume = np.array([1000.0, 1500.0])
        self.assertTrue(sf.mb4_up(close, volume))
        self.assertFalse(sf.mb4_down(close, volume))

    def test_up_fails_without_volume_confirmation(self):
        close = np.array([100.0, 105.0])
        volume = np.array([1000.0, 900.0])  # volume did NOT increase
        self.assertFalse(sf.mb4_up(close, volume))

    def test_insufficient_history_is_none(self):
        close = np.array([100.0])
        volume = np.array([1000.0])
        self.assertIsNone(sf.mb4_up(close, volume))
        self.assertIsNone(sf.mb4_down(close, volume))


class TestBelow10SMA(unittest.TestCase):
    def test_exit_after_three_closes(self):
        close = np.concatenate([np.full(15, 100.0), [90.0, 89.0, 88.0]])
        self.assertEqual(sf.below_10sma_streak(close), 3)
        self.assertTrue(sf.exit_3close(close))

    def test_not_exit_with_two_closes(self):
        close = np.concatenate([np.full(15, 100.0), [90.0, 89.0]])
        self.assertEqual(sf.below_10sma_streak(close), 2)
        self.assertFalse(sf.exit_3close(close))

    def test_insufficient_history_is_none(self):
        close = np.full(5, 100.0)
        self.assertTrue(math.isnan(sf.below_10sma_streak(close)))
        self.assertIsNone(sf.exit_3close(close))


class TestSUV(unittest.TestCase):
    def test_known_zscore(self):
        # 31 bars: first 30 volumes constant at 1000 (mean=1000, std=0 -> guarded
        # against div/0 by construction below), then a clear spike as bar 31.
        vol = np.concatenate([np.full(30, 1000.0), [1000.0]])
        vol[15] = 1200.0  # inject variance so std != 0
        # Baseline uses volume shifted by 1 (bars 0..29 for the 31st bar's window).
        baseline = vol[0:30]
        mean_manual = baseline.mean()
        std_manual = baseline.std(ddof=0)
        expected = (vol[-1] - mean_manual) / std_manual
        got = sf.suv(vol)
        self.assertAlmostEqual(got, expected, places=6)

    def test_insufficient_history_is_nan(self):
        vol = np.full(10, 1000.0)
        self.assertTrue(math.isnan(sf.suv(vol)))


class TestCumSUV(unittest.TestCase):
    def test_gap_up_starts_cycle_and_resets_on_trend_break(self):
        n = 40
        close = np.full(n, 100.0)
        open_ = close.copy()
        high = close + 0.5
        low = close - 0.5
        # Some volume variance BEFORE the gap so the 30-day SUV baseline has a
        # non-zero stdev (a perfectly flat baseline makes every SUV reading NaN).
        rng = np.random.default_rng(1)
        volume = np.full(n, 1000.0)
        volume[:35] = 1000.0 + rng.normal(0, 50, 35)
        # bar 35: gap up > 2.5% (default threshold) above prior close AND above
        # prior high, with a clear volume spike -> a strongly positive SUV.
        close[35] = 110.0
        open_[35] = 108.0
        high[35] = 110.5
        low[35] = 107.5
        volume[35] = 3000.0
        # a few normal days after, then a hard breakdown below the 20-day MA
        close[36:39] = [110.5, 111.0, 111.5]
        open_[36:39] = close[35:38]
        high[36:39] = close[36:39] + 0.5
        low[36:39] = close[36:39] - 0.5
        volume[36:39] = 1200.0
        close[39] = 95.0  # closes well below the 20-day MA -> trend broken, resets
        open_[39] = 111.0
        high[39] = 111.5
        low[39] = 94.5
        volume[39] = 1500.0

        result = sf.cum_suv_series(open_, high, low, close, volume)
        self.assertGreater(result["cum_suv"][36], 0.0)  # accumulating right after the gap
        self.assertEqual(result["cum_suv"][39], 0.0)     # reset after trend break
        self.assertTrue(result["expired"][39])

    def test_no_gap_never_starts_a_cycle(self):
        n = 40
        o, h, l, c, v = flat_ohlc(n)
        result = sf.cum_suv_series(o, h, l, c, v)
        self.assertTrue(np.all(result["cum_suv"] == 0.0))
        self.assertTrue(np.all(result["expired"]))


class TestComputeAll(unittest.TestCase):
    def test_returns_all_expected_keys(self):
        n = 200
        rng = np.random.default_rng(3)
        close = 100.0 + np.cumsum(rng.normal(0.05, 1.0, n))
        high = close + rng.uniform(0.5, 2.0, n)
        low = close - rng.uniform(0.5, 2.0, n)
        open_ = close + rng.normal(0, 0.3, n)
        volume = rng.uniform(800, 1200, n)
        df = pd.DataFrame({"open": open_, "high": high, "low": low,
                            "close": close, "volume": volume})
        out = sf.compute_all(df)
        expected_keys = {
            "ti65", "atrp", "atrpPctile126", "atrpPctile20", "bbw", "bbwPctile126",
            "bbwPctile20", "reliability", "relStatus", "extMa70Atr", "extBand70",
            "extMa50Atr", "extBand50", "ema21State", "buyableZone", "cycleDay",
            "cycleZ", "antsTtt", "antsMwg", "bullishCombo", "mb4Up", "mb4Down",
            "below10Streak", "exit3Close", "suv", "cumSuv", "cumSuvDaysSinceReset",
        }
        self.assertTrue(expected_keys.issubset(out.keys()))


class TestRealDataSmoke(unittest.TestCase):
    """Best-effort: only runs if a single-stock OHLCV history file is easy to
    find and load from history/. Skips gracefully otherwise (read-only)."""

    def test_real_symbol_if_available(self):
        here = os.path.dirname(os.path.abspath(__file__))
        history_dir = os.path.join(here, "..", "history")
        candidate = None
        if os.path.isdir(history_dir):
            for fname in os.listdir(history_dir):
                if fname.endswith(".parquet") and "base" not in fname.lower():
                    candidate = os.path.join(history_dir, fname)
                    break
        if candidate is None:
            self.skipTest("no easily-loadable single-stock OHLCV file found under history/")
        try:
            df = pd.read_parquet(candidate)
        except Exception as exc:  # pragma: no cover - environment dependent
            self.skipTest(f"could not read {candidate}: {exc}")
        cols = {c.lower() for c in df.columns}
        needed = {"open", "high", "low", "close", "volume"}
        if not needed.issubset(cols):
            self.skipTest(f"{candidate} does not carry per-bar OHLCV columns "
                           f"(it looks like a per-day cross-sectional snapshot, "
                           f"not a single-stock time series) — skipping smoke test")
            return
        df = df.rename(columns={c: c.lower() for c in df.columns})
        out = sf.compute_all(df.tail(300))
        self.assertIn("ti65", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
