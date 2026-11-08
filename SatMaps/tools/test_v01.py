"""V01 — frozen sizing fixtures.

Attribution-ID: attr-satmaps-v01-test-20260919-035

Each fixture is a (inputs, expected) pair. Every consumer (V13 radar, V15 dossier,
Radar UI) calls the same `compute_sizing(inputs)` and displays the same result.
"""
from __future__ import annotations

import sys, os, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from v01_sizing import compute_sizing, SizingInputs


def base(**over):
    d = dict(
        symbol="XYZ",
        px=100.0,
        base_lo=95.0,                # stop 5 below px
        risk_per_share=5.0,
        adtv_cr=20.0,
        lot_size=10,
        cash_cr=5.0,
        commitments_cr=0.5,
        proceeds_available_cr=5.0,
        source_as_of_session="2026-09-18",
    )
    d.update(over); return SizingInputs(**d)


class V01Tests(unittest.TestCase):

    def test_normal_ok_rounds_down_to_lots(self):
        r = compute_sizing(base())
        # equity at risk = 5 * 0.005 = 0.025 Cr = 250000 INR
        # risk_qty = 250000 / 5 = 50000 shares / lot 10 = 5000 lots
        # cash free 4.5 Cr = 4.5e7 INR / 100 = 450000 shares = 45000 lots
        # proceeds 5 Cr = 5e7 / 100 = 500000 shares = 50000 lots
        # liquidity 20 Cr * 0.10 = 2e7 INR / 100 = 200000 shares = 20000 lots
        # binding = risk = 5000 lots = 50000 shares
        self.assertEqual(r.verdict, "OK")
        self.assertEqual(r.planned_quantity, 50000)
        self.assertEqual(r.per_input_limit["binding"]["which"], "risk")

    def test_thin_name_liquidity_binds(self):
        # ADTV so thin that participation cap becomes binding.
        # liq_lots = adtv * 1e5 / (px * lot) = 2 * 1e5 / (100 * 10) = 200 lots
        # risk_lots = cash * 0.005 * 1e7 / (risk_per_share * lot) = 5 * 5e4 / (5 * 10) = 5000 lots
        # cash 4500 lots, proceeds 5000 lots → binding = liquidity at 200 lots
        r = compute_sizing(base(adtv_cr=2.0))
        self.assertEqual(r.verdict, "OK")
        self.assertEqual(r.per_input_limit["binding"]["which"], "liquidity")

    def test_unaffordable_lot_yields_INELIGIBLE(self):
        # lot cost = 10 * 100 = 1000 INR = 0.0001 Cr.
        # free cash 100 INR = 0.00001 Cr < 0.0001 Cr lot cost.
        r = compute_sizing(base(cash_cr=0.00001, commitments_cr=0.0, proceeds_available_cr=0.00001))
        self.assertEqual(r.verdict, "INELIGIBLE")
        self.assertEqual(r.planned_quantity, 0)
        self.assertIn("lot_unaffordable", r.limiting_reasons)

    def test_stale_source_yields_INELIGIBLE(self):
        r = compute_sizing(base(source_as_of_session="—"))
        self.assertEqual(r.verdict, "INELIGIBLE")
        self.assertIn("source_stale", r.limiting_reasons)

    def test_missing_cash_yields_INELIGIBLE(self):
        r = compute_sizing(base(cash_cr=None))
        self.assertEqual(r.verdict, "INELIGIBLE")
        self.assertIn("missing_cash", r.limiting_reasons)

    def test_settlement_unavailable_yields_INELIGIBLE(self):
        r = compute_sizing(base(proceeds_available_cr=None))
        self.assertEqual(r.verdict, "INELIGIBLE")
        self.assertIn("settlement_unavailable", r.limiting_reasons)

    def test_missing_lot_size_yields_INELIGIBLE(self):
        r = compute_sizing(base(lot_size=None))
        self.assertEqual(r.verdict, "INELIGIBLE")
        self.assertIn("missing_or_invalid_lot_size", r.limiting_reasons)

    def test_locked_market_no_base_yields_INELIGIBLE(self):
        r = compute_sizing(base(base_lo=None, risk_per_share=None))
        self.assertEqual(r.verdict, "INELIGIBLE")
        self.assertIn("missing_or_invalid_base", r.limiting_reasons)

    def test_every_consumer_displays_identical_result(self):
        """Idempotence: re-running with the same inputs returns the same payload."""
        i = base()
        a = compute_sizing(i)
        b = compute_sizing(i)
        self.assertEqual(a.to_dict(), b.to_dict())

    def test_no_new_policy_default_introduced(self):
        """The two CURRENT_* constants are not user-tunable here — V03 owns them."""
        import v01_sizing as m
        self.assertEqual(m.CURRENT_RISK_PCT, 0.005)
        self.assertEqual(m.CURRENT_PARTICIPATION_PCT, 0.10)


if __name__ == "__main__":
    unittest.main(verbosity=2)