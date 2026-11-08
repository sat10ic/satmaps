"""Synthetic-only tests for the canonical router-history source of tools/testlab/polykit/state.py."""
from __future__ import annotations

import json

from tools.testlab.polykit import state


def _history(path, rows):
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return path


def _legacy(path, rows):
    path.write_text(json.dumps({"schema": "polykit-states-1", "states": rows}), encoding="utf-8")
    return path


def test_load_history_resolves_warmup_to_unknown_and_keeps_provenance(tmp_path):
    path = _history(tmp_path / "hist.jsonl", [
        {"session": "2024-01-02", "router": "UNKNOWN_WARMUP", "phase": "BOUNCE", "days_since_flush": 4,
         "inputs_asof": {"breadth_last": 55.5, "vix_last": 14.2}, "provenance": "recomputed_asof"},
        {"session": "2024-01-03", "router": "EXPANDING", "phase": "TREND", "days_since_flush": None,
         "inputs_asof": {"breadth_last": 61.0, "vix_last": 13.9}, "provenance": "persisted"},
    ])
    out = state.load_history(path)
    assert out["2024-01-02"]["router"] == "UNKNOWN"
    assert out["2024-01-02"]["router_label"] == "UNKNOWN_WARMUP"
    assert out["2024-01-02"]["router_code"] is None
    assert out["2024-01-02"]["phase"] == "BOUNCE"
    assert out["2024-01-02"]["pct_above_50d"] == 55.5
    assert out["2024-01-03"]["router"] == "EXPANDING" and out["2024-01-03"]["router_code"] == 1.0
    assert out["2024-01-03"]["router_provenance"] == "persisted"


def test_load_cache_history_wins_for_router_core_but_legacy_extras_survive(tmp_path):
    legacy = _legacy(tmp_path / "legacy.json", {
        "2024-01-02": {"router": "CHOPPY", "phase": "ROTATION", "router_code": 0.0, "days_since_flush": 2,
                       "reclaim_stage": 3, "first_rotation_5d": ["Power"], "mean_corr_20d": 0.21},
    })
    hist = _history(tmp_path / "hist.jsonl", [
        {"session": "2024-01-02", "router": "EXPANDING", "phase": "TREND", "days_since_flush": 7,
         "inputs_asof": {"breadth_last": 70.0, "vix_last": 12.0}, "provenance": "recomputed_asof"},
        {"session": "2024-01-03", "router": "CHOPPY", "phase": "FAILED_RALLY", "days_since_flush": 0,
         "inputs_asof": {"breadth_last": 20.0, "vix_last": 25.0}, "provenance": "recomputed_asof"},
    ])
    out = state.load_cache(legacy, hist)
    assert out["2024-01-02"]["router"] == "EXPANDING" and out["2024-01-02"]["phase"] == "TREND"
    assert out["2024-01-02"]["days_since_flush"] == 7
    assert out["2024-01-02"]["reclaim_stage"] == 3 and out["2024-01-02"]["first_rotation_5d"] == ["Power"]
    assert out["2024-01-02"]["mean_corr_20d"] == 0.21
    assert out["2024-01-03"]["router"] == "CHOPPY" and out["2024-01-03"]["reclaim_stage"] is None


def test_load_cache_without_history_returns_legacy(tmp_path):
    legacy = _legacy(tmp_path / "legacy.json", {"2024-01-02": {"router": "CHOPPY", "phase": "ROTATION"}})
    out = state.load_cache(legacy, tmp_path / "absent.jsonl")
    assert out == {"2024-01-02": {"router": "CHOPPY", "phase": "ROTATION"}}
