import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lorentzian_analog_kimi import (
    LabeledExample, classify_with_regime, gate_corpus_by_regime,
    regime_of, transition_downgrade,
)

def ex(sym, sess, fwd):
    return LabeledExample(sym, sess, (1.0, 1.0, 50.0, 4.0, -5.0), fwd)

REG = {"s1": "SELECTIVE", "s2": "SELECTIVE", "s3": "DEFENSIVE", "s4": "DEFENSIVE"}

# regime_of
assert regime_of(REG, "s1") == "SELECTIVE"
assert regime_of(REG, "zz") == "unknown"

# gate: query SELECTIVE keeps only s1/s2 analogs
corpus = [ex("A", "s1", 0.05), ex("B", "s2", 0.04), ex("C", "s3", -0.06), ex("D", "s4", -0.05)]
gated = gate_corpus_by_regime(corpus, "SELECTIVE", REG)
assert [x.symbol for x in gated] == ["A", "B"], [x.symbol for x in gated]
gated_d = gate_corpus_by_regime(corpus, "DEFENSIVE", REG)
assert [x.symbol for x in gated_d] == ["C", "D"]
# unknown query -> ungated
assert len(gate_corpus_by_regime(corpus, "unknown", REG)) == 4

# count-based 2-of-5: s3 window [s1,s2,s3] has 1 bad day -> ok
assert transition_downgrade(REG, "s3", lookback=5) == "ok"
REG2 = {"s1": "SELECTIVE", "s2": "SELECTIVE", "s3": "DEFENSIVE", "s4": "DEFENSIVE",
        "s5": "DEFENSIVE", "s6": "DEFENSIVE", "s7": "DEFENSIVE", "s8": "DEFENSIVE",
        "s9": "DEFENSIVE"}
# s4 window [s1..s4] has 2 bad days (s3,s4) -> block_up under 2-of-5
assert transition_downgrade(REG, "s4", lookback=5) == "block_up"
# s9 in REG2: window all DEFENSIVE (6 bad) -> block_up under count rule
assert transition_downgrade(REG2, "s9", lookback=5) == "block_up"
# s2: window all SELECTIVE -> ok
assert transition_downgrade(REG, "s2", lookback=5) == "ok"
# unknown session -> ok (never fabricate a block)
assert transition_downgrade(REG, "zz") == "ok"

# classify_with_regime: up-vote in fresh-flip DEFENSIVE gets downgraded
q = (1.0, 1.0, 50.0, 4.0, -5.0)
res, info = classify_with_regime(q, corpus, REG, "s4", k=2, chrono_step=1, min_gated=2)
assert info["query_regime"] == "DEFENSIVE", info
assert info["downgrade"] == "block_up", info
# gated corpus = C,D both down -> vote is down anyway; force an up corpus:
up_corpus = [ex("E", "s3", 0.05), ex("F", "s4", 0.04)]
res2, info2 = classify_with_regime(q, up_corpus, REG, "s4", k=2, chrono_step=1, min_gated=2)
assert res2.prediction == 0, (res2.prediction, info2)  # up blocked -> neutral
assert info2["downgrade"] == "block_up"
# pass-through needs a CLEAN window: all-SELECTIVE map, zero bad days
CLEAN = {"c1": "SELECTIVE", "c2": "SELECTIVE", "c3": "SELECTIVE",
         "c4": "SELECTIVE", "c5": "SELECTIVE", "c6": "SELECTIVE"}
clean_corpus = [ex("E", "c5", 0.05), ex("F", "c6", 0.04)]
res3, info3 = classify_with_regime(q, clean_corpus, CLEAN, "c6", k=2,
                                   chrono_step=1, min_gated=2)
assert res3.prediction == 1, (res3.prediction, info3)
assert info3["downgrade"] == "ok"

# abstain: gated corpus thinner than min_gated (stable DEFENSIVE s9)
thin = [ex("E", "s3", 0.05)]
res4, info4 = classify_with_regime(q, thin, REG2, "s9", k=8, chrono_step=1, min_gated=4)
assert info4["abstained"] is True and res4.prediction == 0 and res4.neighbor_count == 0

print("ALL PART-5 TESTS PASS")
