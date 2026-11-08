import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lorentzian_analog_kimi import (
    negative_edge_veto, NEG_EDGE_WINDOW, NEG_EDGE_MIN_N, NEG_EDGE_MAX_HIT,
)

# insufficient record -> silent (no veto)
veto, info = negative_edge_veto([-0.05] * 3)
assert veto is False and info["reason"] == "insufficient_record", info

# enough record, bad hit rate -> veto
veto, info = negative_edge_veto([-0.05] * 20)
assert veto is True and info["reason"] == "negative_edge", info
assert info["hit"] == 0.0

# enough record, good hit rate -> no veto
veto, info = negative_edge_veto([0.05] * 20)
assert veto is False and info["reason"] == "ok", info
assert info["hit"] == 1.0

# borderline: exactly at the threshold -> veto (<=)
veto, info = negative_edge_veto([0.01] * 7 + [-0.01] * 13)   # 35% hit
assert veto is True, info
# just above threshold -> no veto
veto, info = negative_edge_veto([0.01] * 8 + [-0.01] * 12)   # 40% hit
assert veto is False, info

# window: only the most recent N count (old good record cannot rescue a bad recent run)
mixed = [0.05] * 30 + [-0.05] * 20
veto, info = negative_edge_veto(mixed)
assert veto is True, info
assert info["n"] == NEG_EDGE_WINDOW

# empty -> silent
veto, info = negative_edge_veto([])
assert veto is False and info["n"] == 0

print("ALL PART-7 NEGATIVE-EDGE TESTS PASS")
