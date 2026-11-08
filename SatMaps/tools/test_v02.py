"""V02 — frozen surveillance fixtures."""
from __future__ import annotations
import sys, os, unittest, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from v02_surveillance import SurveillanceMatrix, SurveillanceRow, evaluate


def matrix(rows):
    return SurveillanceMatrix([SurveillanceRow(**r) for r in rows])


class V02Tests(unittest.TestCase):
    def test_no_restriction_eligible(self):
        m = matrix([{"symbol":"ABC","stage":"NO_RESTRICTION","effective_from":dt.date(2026,1,1),"source_session":"2026-09-18","source_id":"nse:auto"}])
        v, r = evaluate("ABC", dt.date(2026,9,18), m, "2026-09-18", "2026-09-18")
        self.assertEqual(v, "ELIGIBLE"); self.assertEqual(r, "stage:NO_RESTRICTION")

    def test_gsm2_ineligible_with_reason(self):
        m = matrix([{"symbol":"SHARDUL","stage":"GSM_2","effective_from":dt.date(2026,8,1),"source_session":"2026-09-18","source_id":"NSE/2026-08-01/circular-12"}])
        v, r = evaluate("SHARDUL", dt.date(2026,9,18), m, "2026-09-18", "2026-09-18")
        self.assertEqual(v, "INELIGIBLE"); self.assertIn("GSM stage 2", r); self.assertIn("2026-08-01", r)

    def test_unknown_stage_unknown_verdict(self):
        m = matrix([{"symbol":"XYZ","stage":"NEW_UNLISTED_STAGE","effective_from":dt.date(2026,9,1),"source_session":"2026-09-18","source_id":"nse:auto"}])
        v, r = evaluate("XYZ", dt.date(2026,9,18), m, "2026-09-18", "2026-09-18")
        self.assertEqual(v, "UNKNOWN"); self.assertIn("not_in_matrix", r)

    def test_effective_date_boundary_uses_latest(self):
        m = matrix([
            {"symbol":"X","stage":"NO_RESTRICTION","effective_from":dt.date(2026,1,1),"source_session":"2026-09-18","source_id":"nse:auto"},
            {"symbol":"X","stage":"GSM_1","effective_from":dt.date(2026,9,15),"source_session":"2026-09-18","source_id":"NSE/2026-09-15/circular-7"},
        ])
        v, r = evaluate("X", dt.date(2026,9,18), m, "2026-09-18", "2026-09-18")
        self.assertEqual(v, "INELIGIBLE"); self.assertIn("GSM stage 1", r)

    def test_stale_source_yields_STALE(self):
        m = matrix([])
        v, r = evaluate("ABC", dt.date(2026,9,18), m, "2026-09-04", "2026-09-18")
        self.assertEqual(v, "STALE"); self.assertIn("stale_source", r)

    def test_absent_feed_yields_STALE(self):
        m = matrix([])
        v, r = evaluate("ABC", dt.date(2026,9,18), m, "—", "2026-09-18")
        self.assertEqual(v, "STALE")

    def test_conflicting_observations_yields_CONFLICT(self):
        m = matrix([
            {"symbol":"X","stage":"NO_RESTRICTION","effective_from":dt.date(2026,9,10),"source_session":"2026-09-18","source_id":"feed:A"},
            {"symbol":"X","stage":"ASM_1","effective_from":dt.date(2026,9,10),"source_session":"2026-09-18","source_id":"feed:B"},
        ])
        v, r = evaluate("X", dt.date(2026,9,18), m, "2026-09-18", "2026-09-18")
        self.assertEqual(v, "CONFLICT"); self.assertIn("conflicting_observations", r)

    def test_allowed_state_retains_current_behavior(self):
        # ASM (additional surveillance measure) is in DISALLOWED list → INELIGIBLE.
        # But "STAGE_NORMAL" is in ELIGIBLE list → ELIGIBLE.
        m = matrix([{"symbol":"Y","stage":"STAGE_NORMAL","effective_from":dt.date(2026,1,1),"source_session":"2026-09-18","source_id":"nse:auto"}])
        v, _ = evaluate("Y", dt.date(2026,9,18), m, "2026-09-18", "2026-09-18")
        self.assertEqual(v, "ELIGIBLE")

    def test_z_category_ineligible(self):
        m = matrix([{"symbol":"Z","stage":"Z_CAT","effective_from":dt.date(2026,5,1),"source_session":"2026-09-18","source_id":"nse:auto"}])
        v, r = evaluate("Z", dt.date(2026,9,18), m, "2026-09-18", "2026-09-18")
        self.assertEqual(v, "INELIGIBLE"); self.assertIn("Z category", r)


if __name__ == "__main__":
    unittest.main(verbosity=2)