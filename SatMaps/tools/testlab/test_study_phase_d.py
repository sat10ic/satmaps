"""Unit tests for Phase D polymorphic study tools/testlab/study_phase_d.py."""
import pytest
import numpy as np

from tools.testlab import study_phase_d as SPD
from tools.testlab import grid as GRID


def test_phase_d_axes_are_pure_and_deterministic():
    sample = {
        "archetype": "LP",
        "regime": "STRIKE",
        "chop_er15": "CHOP",
        "fno": "fno",
        "liquidity": "ge50cr",
        "footprint_cls": "ACCUM_ABSORB",
        "confluence": "ge3",
        "quant_trend": "smooth_fip_clenow",
        "ddr20": "resilient",
        "rsi2_band": "washout_lt10",
        "theme_state": "favorable",
        "rank_tier": "clean_top_tier"
    }
    for ax_name, ax_fn in SPD.AXES.items():
        assert ax_fn(sample) == sample[ax_name]
        assert isinstance(ax_fn(sample), str)
        assert len(ax_fn(sample)) > 0


def test_phase_d_declared_cells_gates_at_min_n():
    events = []
    # 35 trades in cell LP x CHOP
    for i in range(35):
        events.append({
            "archetype": "LP",
            "regime": "STRIKE",
            "chop_er15": "CHOP",
            "fno": "fno",
            "liquidity": "ge50cr",
            "fresh": True
        })
    # 20 trades in cell UR x TRENDING (below MIN_N = 30)
    for i in range(20):
        events.append({
            "archetype": "UR",
            "regime": "NORMAL",
            "chop_er15": "TRENDING",
            "fno": "cash",
            "liquidity": "lt10cr",
            "fresh": True
        })

    cells, two_c, three_c = SPD.declared_phase_d_cells(events)
    # The cell (('archetype', 'LP'), ('chop_er15', 'CHOP')) should be funded
    assert (("archetype", "LP"), ("chop_er15", "CHOP")) in cells
    # The cell (('archetype', 'UR'), ('chop_er15', 'TRENDING')) should NOT be funded (N=20 < 30)
    assert (("archetype", "UR"), ("chop_er15", "TRENDING")) not in cells


def test_phase_d_config_and_registration():
    cells = [
        (("archetype", "LP"), ("chop_er15", "CHOP")),
        (("archetype", "LP"), ("regime", "STRIKE"))
    ]
    cfg = SPD.build_phase_d_config("2026-10-26", cells, boots=100)
    assert cfg.window_start == SPD.WINDOW_START
    assert cfg.window_end == "2026-10-26"
    assert len(cfg.cells) == 2
    rec = GRID.registration_record(SPD.AXES, cfg)
    assert "hash" in rec
    assert rec["pass_bars"]["min_n"] == 100
    assert rec["pass_bars"]["thin_n"] == 30
