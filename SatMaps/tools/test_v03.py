"""V03 — frozen policy fixtures."""
from __future__ import annotations
import sys, os, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from v03_policy import (
    get_current_policy, risk_dollars, normalize_regime,
    consumer_agreement, CURRENT_POLICY, POLICY_VERSION, ALLOWED_REGIMES,
)


class V03Tests(unittest.TestCase):
    def test_current_authorized_defaults(self):
        p = get_current_policy()
        self.assertEqual(p.risk_pct, 0.005)
        self.assertEqual(p.participation_pct, 0.10)

    def test_bull_full_size(self):
        self.assertAlmostEqual(risk_dollars(10.0, "BULL"), 10.0 * 0.005 * 1.0)

    def test_bear_half_size(self):
        self.assertAlmostEqual(risk_dollars(10.0, "BEAR"), 10.0 * 0.005 * 0.5)

    def test_unknown_regime_uses_UNKNOWN_multiplier(self):
        self.assertAlmostEqual(risk_dollars(10.0, "UNKNOWN"), 10.0 * 0.005 * 0.5)

    def test_every_regime_returns_identical_for_identical_inputs(self):
        # Snapshot for cash=10Cr across all regimes.
        a = consumer_agreement(10.0, "BULL")
        b = consumer_agreement(10.0, "CHOP")
        c = consumer_agreement(10.0, "BEAR")
        # The structure is identical except for regime+risk_cr (by design).
        for k in ("policy_version", "participation_pct", "max_position_pct_of_book",
                  "stop_loss_label", "adverse_gap_disclosure"):
            self.assertEqual(a[k], b[k]); self.assertEqual(b[k], c[k])

    def test_invalid_regime_normalized_to_UNKNOWN(self):
        for bad in [None, "", "—", "FOO", "BULL_2X"]:
            self.assertEqual(normalize_regime(bad), "UNKNOWN")

    def test_no_consumer_can_inject_new_default(self):
        # The module has no public setter; the dataclass is frozen.
        import dataclasses
        self.assertTrue(dataclasses.is_dataclass(CURRENT_POLICY))
        with self.assertRaises(dataclasses.FrozenInstanceError):
            CURRENT_POLICY.risk_pct = 0.02  # type: ignore[misc]

    def test_policy_version_is_pinned(self):
        self.assertEqual(POLICY_VERSION, "v1-current-authorized")
        self.assertIn("BULL", ALLOWED_REGIMES); self.assertIn("UNKNOWN", ALLOWED_REGIMES)

    def test_adverse_gap_label_distinct_from_stop_loss(self):
        a = consumer_agreement(10.0, "BULL")
        self.assertIn("adverse gap", a["adverse_gap_disclosure"])
        self.assertIn("NOT a guaranteed", a["stop_loss_label"])
        self.assertNotEqual(a["adverse_gap_disclosure"], a["stop_loss_label"])

    def test_v91_cannot_leak_into_policy(self):
        # V91 is a separate module name; V03 must not import it.
        import v03_policy as m
        src = open(m.__file__).read()
        self.assertNotIn("import v91", src)
        self.assertNotIn("from v91", src)
        self.assertNotIn("import V91", src)
        self.assertNotIn("from V91", src)


if __name__ == "__main__":
    unittest.main(verbosity=2)