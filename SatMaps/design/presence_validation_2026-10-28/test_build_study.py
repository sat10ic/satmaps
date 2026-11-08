import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = Path(__file__).with_name("build_study.py")
spec = importlib.util.spec_from_file_location("presence_build_study", MODULE_PATH)
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)


class FakeStock:
    def __init__(self, bars):
        self.bars = bars
        self._adjusted = [None if b is None else b.c for b in bars]

    def chain(self):
        return self._adjusted, self._adjusted


def sample_bars(count=12):
    bars = []
    close = 100.0
    for i in range(count):
        open_ = close
        close = 100.0 + i
        bars.append(study.FP.Bar(o=open_, h=max(open_, close) + 1, l=min(open_, close) - 1,
                                 c=close, prev=open_, qty=1000, turn=1, trades=50, dq=400, avg=close))
    bars[1] = study.FP.Bar(o=100, h=101, l=99, c=100, prev=100, qty=1000, turn=1, trades=50, dq=400, avg=100)
    bars[2] = study.FP.Bar(o=104, h=110, l=103, c=108, prev=100, qty=1000, turn=1, trades=50, dq=400, avg=107)
    bars[6] = study.FP.Bar(o=115, h=122, l=114, c=120, prev=114, qty=1000, turn=1, trades=50, dq=400, avg=119)
    return bars


def series_map(dates):
    return {d: {"TEST": "EQ"} for d in dates}


class StudyRunnerTests(unittest.TestCase):
    def test_exact_five_percent_touch_is_invariant_to_adjustment_scale(self):
        dates = [f"2026-07-{i+1:02d}" for i in range(12)]
        bars = [study.FP.Bar(o=100, h=105, l=99, c=100, prev=100,
                             qty=1000, turn=1, trades=50, dq=400, avg=100) for _ in dates]
        for factor in (.1, .11, .13, .17, .19, .23, .29, .31, .37, .41, .53, .67, .73, 1.01, 1.03, 1.07):
            stock = FakeStock(bars)
            stock._adjusted = [100 * factor for _ in dates]
            result = study._outcome(stock, "EQ", 0, dates[0], "TEST", dates, series_map(dates))
            self.assertEqual(result["mfe5_pct"], 5.)
            self.assertTrue(result["reached_plus5_within5"], factor)

    def test_legacy_header_whitespace_and_EQ_preference(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "session.csv"
            path.write_text("SYMBOL, SERIES, DATE1\nTEST, BE, 01-Jul-2026\nTEST, EQ, 01-Jul-2026\n", encoding="utf-8")
            self.assertEqual(study._load_series({"2026-07-01": path}),
                             {"2026-07-01": {"TEST": "EQ"}})

    def test_frozen_flags_include_exact_boundaries(self):
        flags = study._frozen_flags(2, 1.5, 0.5, 0.85, 2, True, 1.5, 90, True, False, 1.1)
        self.assertEqual(list(flags.values()), [True] * 10)
        missing = study._frozen_flags(None, None, None, None, None, None, None, None, None, None, None)
        self.assertEqual(list(missing.values()), [None] * 10)

    def test_next_open_gap_and_day_five_exit_use_observed_prices(self):
        sd = FakeStock(sample_bars())
        dates = [f"2026-07-{i:02d}" for i in range(1, 13)]
        out = study._outcome(sd, "EQ", 1, dates[1], "TEST", dates, series_map(dates))
        self.assertEqual(out["entry_status"], "filled")
        self.assertAlmostEqual(out["gap_close_to_open_pct"], 4.0)
        self.assertAlmostEqual(out["gross_return_h5_pct"], (120 / 104 - 1) * 100, places=6)
        self.assertTrue(out["reached_plus5_within5"])

    def test_missing_horizon_is_incomplete_not_zero(self):
        bars = sample_bars()
        bars[6] = None
        sd = FakeStock(bars)
        dates = [f"2026-07-{i:02d}" for i in range(1, 13)]
        out = study._outcome(sd, "EQ", 1, dates[1], "TEST", dates, series_map(dates))
        self.assertIsNone(out["gross_return_h5_pct"])
        self.assertFalse(out["path_complete"])
        self.assertEqual(out["incomplete_reason"], "missing_or_invalid_bar")

    def test_scale_break_is_quarantined(self):
        bars = sample_bars()
        bars[4] = study.FP.Bar(o=50, h=51, l=49, c=50, prev=100, qty=1000, turn=1, trades=50, dq=400, avg=50)
        sd = FakeStock(bars)
        dates = [f"2026-07-{i:02d}" for i in range(1, 13)]
        out = study._outcome(sd, "EQ", 1, dates[1], "TEST", dates, series_map(dates))
        self.assertIsNone(out["gross_return_h5_pct"])
        self.assertEqual(out["action_status"], "quarantined")
        self.assertEqual(out["incomplete_reason"], "scale_break")

    def test_be_exit_path_remains_observed_after_eq_entry(self):
        bars = sample_bars()
        sd = FakeStock(bars)
        dates = [f"2026-07-{i:02d}" for i in range(1, 13)]
        series = series_map(dates)
        series[dates[4]]["TEST"] = "BE"
        out = study._outcome(sd, "EQ", 1, dates[1], "TEST", dates, series)
        self.assertEqual(out["entry_status"], "filled")
        self.assertEqual(out["exit_series_path"], "EQ_to_BE")
        self.assertIsNotNone(out["gross_return_h5_pct"])

    def test_horizon_status_is_specific_to_horizon(self):
        sd = FakeStock(sample_bars())
        dates = [f"2026-07-{i:02d}" for i in range(1, 8)]
        out = study._outcome(sd, "EQ", 1, dates[1], "TEST", dates, series_map(dates))
        self.assertEqual(out["h5_path_status"], "complete")
        self.assertEqual(out["h10_path_status"], "horizon_beyond_available_sessions")
        self.assertEqual(out["action_status"], "checked")

    def test_appending_future_observations_does_not_change_historical_features(self):
        bars = sample_bars(40)
        closes = [b.c for b in bars]
        highs = [b.h for b in bars]
        lows = [b.l for b in bars]
        opens = [b.o for b in bars]
        vols = [b.qty for b in bars]
        returns = [0.0] * len(bars)
        adr = lambda j: 2.0
        h1 = study.FE.Hist(opens, highs, lows, closes, vols, returns, adr=adr)
        target = 30
        before = (study.FE.compression(h1, target), study.FE.pocket_pivot_at(h1, target),
                  study.FP.zscore([float(i) for i in range(len(bars))], target))
        future_bars = bars + [study.FP.Bar(o=1000, h=2000, l=1, c=1500, prev=900, qty=10**9,
                                           turn=1, trades=1, dq=1)]
        h2 = study.FE.Hist([b.o for b in future_bars], [b.h for b in future_bars],
                           [b.l for b in future_bars], [b.c for b in future_bars],
                           [b.qty for b in future_bars], returns + [1000], adr=adr)
        after = (study.FE.compression(h2, target), study.FE.pocket_pivot_at(h2, target),
                 study.FP.zscore([float(i) for i in range(len(future_bars))], target))
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
