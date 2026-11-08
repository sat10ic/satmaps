"""PE_IPO: IPO_BREAKOUT in build_setups.py is class-gated (build_ipo.classify_ipo_base + breakout_permitted); the static 28% rule is kept as
`legacy` in the gate record. build_setups.py is a run-on-import script, so ipo_breakout_gate and IPO_GATE are pulled out with ast (as
test_wave2b_fixes.py does) and run against the real build_ipo module."""
import ast
import os

import build_ipo as B
from test_build_ipo_pe import base_bars

HERE = os.path.dirname(os.path.abspath(__file__))


def _load_gate():
    src = open(os.path.join(HERE, "build_setups.py"), encoding="utf-8").read()
    tree = ast.parse(src)
    nodes = [n for n in tree.body
             if (isinstance(n, ast.FunctionDef) and n.name == "ipo_breakout_gate")
             or (isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "IPO_GATE" for t in n.targets))]
    assert len(nodes) == 2, "ipo_breakout_gate / IPO_GATE not found in build_setups.py"
    ns = {"IPOB": B}
    exec(compile(ast.Module(nodes, []), "build_setups.py", "exec"), ns)
    return ns["ipo_breakout_gate"], ns["IPO_GATE"]


GATE, IPO_GATE = _load_gate()


def _breakout_series(depth, since):
    """Base from test_build_ipo_pe, then a breakout session: close 100.5 above the 100 base high, on 3000 volume."""
    b = base_bars(depth, since)
    b["h"][-1], b["c"][-1], b["o"][-1], b["v"][-1], b["l"][-1] = 101.0, 100.5, 99.8, 3000.0, 99.7
    return b


def _gate(depth, since):
    b = _breakout_series(depth, since)
    return GATE(b["o"], b["h"], b["l"], b["c"], b["v"], rvol=3.0)


def test_shallow_narrow_breakout_is_permitted_and_uses_the_class_pivot():
    g = _gate(15.0, 8)
    assert g["baseClass"] == "SHALLOW_NARROW" and g["breakPermit"] is True
    assert g["tag"] == "IPO_BREAKOUT" and g["pivot"] == 100.0 and g["stop"] is not None and g["stop"] < 100.0


def test_deep_wide_breakout_is_blocked_without_recent_dry_up_but_legacy_still_fires():
    g = _gate(30.0, 60)
    assert g["baseClass"] == "DEEP_WIDE" and g["breakPermit"] is False and g["tag"] is None
    assert g["legacy"]["tag"] == "IPO_BREAKOUT"           # the static 28% rule would have fired here
    assert g["legacy"]["maxDepthPct"] == 28.0 and g["legacy"]["depthPct"] <= 28.0


def test_legacy_rule_reads_depth_on_the_19_bar_box_and_both_rules_agree_to_block():
    # the legacy 28% test reads a 19-bar box, which here is itself deeper than 28%, so it blocks too; the class gate blocks on the base class
    g = _gate(33.0, 15)
    assert g["baseClass"] == "DEEP_NARROW" and g["tag"] is None
    assert g["legacy"]["depthPct"] > 28.0 and g["legacy"]["tag"] is None


def test_gate_record_carries_legacy_and_class_pivot_for_the_setups_row():
    b = _breakout_series(15.0, 8)
    IPO_GATE.pop("ZZZ", None)
    IPO_GATE["ZZZ"] = GATE(b["o"], b["h"], b["l"], b["c"], b["v"], rvol=3.0)
    assert IPO_GATE["ZZZ"]["legacy"]["maxDepthPct"] == 28.0 and IPO_GATE["ZZZ"]["classPivot"] == 100.0
