import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lorentzian_analog_kimi import (
    NeighborHit, trailing_base_rate, neighbor_margin, confidence_gate,
    BASE_WINDOW, MIN_BASE_WINDOW,
)

def hit(fwd):
    return NeighborHit("S", "2024-01-01", 0.1, fwd)

# trailing_base_rate
assert trailing_base_rate([0.05] * 100) == 1.0
assert trailing_base_rate([-0.05] * 100) == 0.0
assert trailing_base_rate([0.01, -0.01] * 50) == 0.5
assert trailing_base_rate([0.01] * 10) is None          # thin -> unknown
assert trailing_base_rate([]) is None
# window: only last BASE_WINDOW count
long_hist = [-0.01] * 500 + [0.01] * 126
assert trailing_base_rate(long_hist) == 1.0             # old bleeders drop off

# neighbor_margin
ups5 = [hit(0.02)] * 5 + [hit(-0.02)] * 3
assert neighbor_margin(ups5, 1) == 0.625
assert neighbor_margin(ups5, -1) == 0.375
assert neighbor_margin([], 1) == 0.0
assert neighbor_margin(ups5, 0) == 0.0
full8 = [hit(0.02)] * 8
assert neighbor_margin(full8, 1) == 1.0

# confidence_gate: only UP is gated
stands, info = confidence_gate(-1, ups5, 0.30)
assert stands is True and info["reason"] == "not_up"
stands, info = confidence_gate(0, ups5, 0.30)
assert stands is True

# friendly base 0.60 + 5/8 margin -> stands
stands, info = confidence_gate(1, ups5, 0.60)
assert stands is True and info["reason"] == "margin_clears_bar", info
# neutral base 0.50 + 5/8 margin (0.625 < 0.75 bar) -> abstain
stands, info = confidence_gate(1, ups5, 0.50)
assert stands is False and info["reason"] == "thin_margin_hostile_base", info
# neutral base + 6/8 margin -> stands
ups6 = [hit(0.02)] * 6 + [hit(-0.02)] * 2
stands, info = confidence_gate(1, ups6, 0.50)
assert stands is True, info
# hostile base 0.40 -> blocked no matter the margin (even 8/8)
stands, info = confidence_gate(1, full8, 0.40)
assert stands is False, info
# unknown base -> abstain
stands, info = confidence_gate(1, full8, None)
assert stands is False and info["reason"] == "base_unknown"

print("ALL PART-6 CONFIDENCE TESTS PASS")
