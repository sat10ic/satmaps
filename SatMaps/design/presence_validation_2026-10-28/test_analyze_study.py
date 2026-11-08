import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("analyze_study", Path(__file__).with_name("analyze_study.py"))
analysis = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analysis)


class AnalysisTests(unittest.TestCase):
    def test_costs_and_trade_vs_date_weights(self):
        rows = [("2026-07-01", "A", 2., 10., 3., -1., .5),
                ("2026-07-01", "B", 0., 10., 1., -2., .5),
                ("2026-07-02", "C", -2., 10., 0., -3., 0.)]
        value = analysis.summarize(rows)
        self.assertAlmostEqual(value["mean_net_pct"], -.30)
        self.assertAlmostEqual(value["date_equal_mean_net_pct"], -.80)
        self.assertAlmostEqual(value["win_pct"], 100 / 3)

    def test_constant_blocks_and_missing_dates(self):
        ci = analysis.block_ci([None, 2., 2., None, 2., 2., None], resamples=100)
        self.assertEqual(ci["low"], 2.)
        self.assertEqual(ci["high"], 2.)
        self.assertEqual(ci["observed_dates"], 4)

    def test_common_date_comparison_and_cost_cancellation(self):
        a = [("2026-07-01", "A", 2., 1., None, None, None),
             ("2026-07-02", "A", -10., 1., None, None, None)]
        b = [("2026-07-01", "B", .5, 1., None, None, None)]
        result = analysis.compare(a, b, ["2026-07-01", "2026-07-02"])
        self.assertEqual(result["common_dates"], 1)
        self.assertAlmostEqual(result["mean_excess_pp"], 1.5)

    def test_empty_is_not_zero_performance(self):
        self.assertNotIn("mean_net_pct", analysis.summarize([]))
        self.assertIsNone(analysis.block_ci([None, None]))


if __name__ == "__main__":
    unittest.main()
