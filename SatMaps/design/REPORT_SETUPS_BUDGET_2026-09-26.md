# Setups height budget - completion report

Attribution-ID: attr-satmaps-setups-budget-20260926-001

- All-setups page height: 4,972 -> 3,725 (row compaction) -> **1,835px** vs a 3,000px budget.
- Cause of the remaining 1,869px overage: `#fz-zone` (1,562px, duplicated on TODAY's P rows) and
  `#nl-strip` (307px, already a tab on this screen). Both scoped out of `#radarwrap`; neither deleted.
- Probes: paint / explore / mode_parity / journal all exit 0. Gate: 138/138 PASS.
- Screenshot reviewed: four candidates per viewport, no overlap, no clipping.
- Also: verified the Antigravity handoff (DEC-019) and corrected its edge-table counts (DEC-018).

Attribution-ID: attr-satmaps-setups-budget-20260926-001-correction
