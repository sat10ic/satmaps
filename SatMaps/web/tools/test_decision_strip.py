"""TONIGHT decision strip tests: sentence rules, action mapping, the missing-input path, and a full
synthetic build (counts, examples, as-of filters, forward paper).

Every file write goes to tmp_path. No test reads web/public/data or design/data.
Run from SatMaps/:  python -m pytest web/tools/test_decision_strip.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_strip
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import decision_strip as DS  # noqa: E402

SESSION = "2026-11-04"


def weekdays(end: str, n: int) -> list[str]:
    d = dt.date.fromisoformat(end)
    out: list[str] = []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d -= dt.timedelta(days=1)
    return list(reversed(out))


def write_json(path: Path, doc: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=1), encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def cells_doc() -> dict:
    return {
        "cells": [
            {"id": "IPO", "label": "IPO shallow-narrow base", "universe": "small_mid", "match": {"source": "ipo.json", "class": "SHALLOW_NARROW", "near_buy_point": True},
             "verdict_by_state": {"CHOPPY": {"word": "PROMISING-IN-STATE", "number": "chop +0.68"}, "EXPANDING": {"word": "PROMISING-IN-STATE", "number": "+1.12 ADR"}},
             "action_if_promising": "PILOT", "source": "design/research/ipo.md"},
            {"id": "EP", "label": "EP gap 8-12%", "universe": "small_mid", "match": {"source": "ep.json", "gap_pct_min": 8, "gap_pct_max": 12, "still_holding": True},
             "verdict_by_state": {"CHOPPY": {"word": "PROMISING-IN-STATE", "number": "D20 +3.9%"}, "EXPANDING": {"word": "UNTESTED", "number": "no cell with n >= 30"}},
             "action_if_promising": "WATCH", "source": "design/research/ep.md"},
            {"id": "A1", "label": "Pullback reclaim", "universe": "mixed", "match": {"source": "decisions", "lane": ["F17_LEADER_N10"]},
             "verdict_by_state": {"CHOPPY": {"word": "UNTESTED", "number": "pending"}, "EXPANDING": {"word": "UNTESTED", "number": "pending"}},
             "action_if_promising": "WATCH", "source": "design/agent_briefs/r3.md"},
            {"id": "WASHOUT", "label": "Washout dip", "universe": "mixed", "match": {"source": "decisions", "lane": ["WASHOUT"]},
             "verdict_by_state": {"CHOPPY": {"word": "CONTRADICTED", "number": "-0.58R"}, "EXPANDING": {"word": "CONTRADICTED", "number": "-0.58R"}},
             "action_if_promising": "STAND ASIDE", "source": "design/washout.md"},
            {"id": "PRESENCE", "label": "Presence / unusual buying", "universe": "mixed", "match": {"source": "presence.json"},
             "verdict_by_state": {"CHOPPY": {"word": "ATTENTION-ONLY", "number": "13.8% vs 3.2%"}, "EXPANDING": {"word": "ATTENTION-ONLY", "number": "13.8% vs 3.2%"}},
             "action_if_promising": "WATCH LIST", "source": "design/presence.md"},
            {"id": "LARGE_TEST", "label": "Large-cap control", "universe": "large", "match": {"source": "presence.json"},
             "verdict_by_state": {"CHOPPY": {"word": "UNTESTED", "number": "chop-only study"}, "EXPANDING": {"word": "UNTESTED", "number": "router-only study"}},
             "action_if_promising": "WATCH", "source": "design/large.md"},
        ]
    }


def fixture_root(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    days = weekdays(SESSION, 30)
    write_json(root / "config/risk.json", {"risk_profile": "ULTRA_HIGH"})
    write_json(root / "web/public/data/market_state.json", {
        "session": SESSION,
        "router": {"state": {"value": "EXPANDING"}},
        "phase": {"value": "BOUNCE"},
        "breadth": {"pct_above_50d": {"value": 38.5}},
    })
    closes = [100.0] * 29 + [106.2]
    small = [100.0] * 29 + [98.5]
    write_jsonl(root / "design/data/feeds/index_history.jsonl",
                [{"index": "NIFTY 50", "date": d, "close": c} for d, c in zip(days, closes)]
                + [{"index": "NIFTY SMALLCAP 250", "date": d, "close": c} for d, c in zip(days, small)])
    write_jsonl(root / "design/data/feeds/participant_oi.jsonl",
                [{"participant": "fii", "date": d, "future_index_long": int(10_000 + 1_000 * i), "future_index_short": 90_000}
                 for i, d in enumerate(days[-20:])])
    write_json(root / "web/public/data/ipo.json", {
        "session": SESSION, "rules": {"nearPct": 5.0},
        "items": [
            {"s": "NEARCO", "kind": "ipo", "liq": True, "retI": 0.5, "dist": 2.0, "bo": False, "baseClass": "SHALLOW_NARROW"},
            {"s": "FARCO", "kind": "ipo", "liq": True, "retI": 0.5, "dist": 9.0, "bo": False, "baseClass": "SHALLOW_NARROW"},
            {"s": "OTHER", "kind": "ipo", "liq": True, "retI": 0.5, "dist": 1.0, "bo": False, "baseClass": "DEEP_WIDE"},
        ],
    })
    write_json(root / "web/public/data/ep.json", {
        "session": SESSION,
        "recent": [
            {"s": "HOLDER", "d": SESSION, "gap": 9.0, "state": "Holding"},
            {"s": "BROKEN", "d": SESSION, "gap": 10.0, "state": "Broken"},
            {"s": "WIDE", "d": SESSION, "gap": 13.0, "state": "Holding"},
            {"s": "FUTURE", "d": "2026-11-05", "gap": 9.0, "state": "Holding"},
        ],
    })
    write_json(root / "web/public/data/presence.json", {
        "session": SESSION,
        "rows": [
            {"s": "PRESENTCO", "tier": "PRESENT", "rank": 1, "score": 0.9},
            {"s": "IGNITEDCO", "tier": "IGNITED", "rank": 2, "score": 0.8},
            {"s": "BUILDINGCO", "tier": "BUILDING", "rank": 3, "score": 0.7},
        ],
    })
    write_json(root / "design/data/evidence_cells.json", cells_doc())
    write_json(root / "design/data/decisions/decisions_2026-11-05.json", {
        "session": "2026-11-05", "source_session": SESSION, "generated_at": "2026-11-05T01:20:00+05:30",
        "rows": [
            {"session": "2026-11-05", "symbol": "AAA", "lane": "F17_LEADER_N10", "entry": 100.0, "stop": 95.0},
            {"session": "2026-11-05", "symbol": "BBB", "lane": "F17_LEADER_N10", "entry": 200.0, "stop": 190.0},
            {"session": "2026-11-05", "symbol": "CCC", "lane": "WASHOUT", "entry": 50.0, "stop": 48.0},
        ],
    })
    write_json(root / "design/data/decisions/decisions_2026-11-06.json", {
        "session": "2026-11-06", "source_session": "2026-11-05", "generated_at": "2026-11-06T01:20:00+05:30",
        "rows": [{"session": "2026-11-06", "symbol": "FUTURE", "lane": "F17_LEADER_N10", "entry": 1.0, "stop": 0.9}],
    })
    write_json(root / "web/public/data/lane_ledgers.json", {
        "asof": SESSION,
        "backfill": {"sessions": ["2026-11-02", "2026-11-05"]},
        "lanes": {
            "EP": {"n_unresolvable": 74},
            "WASHOUT": {"n_unresolvable": 9},
            "F17_LEADER_N10": {"n_unresolvable": 0},
        },
    })
    return root


# ------------------------------------------------------------------ sentence rules
def test_sentence_rules_four_fixtures():
    assert DS.small_mid_state(-3.0, 38.5) == "CHOPPY"
    assert DS.small_mid_state(3.0, 50.0) == "EXPANDING"
    assert DS.small_mid_state(2.9, 80.0) == "CHOPPY"
    assert DS.small_mid_state(5.0, 49.9) == "CHOPPY"
    assert DS.large_word(6.2) == "lifting" and DS.large_word(-1.0) == "lagging"

    assert DS.header_line("CHOPPY", "lifting", "up") == "MARKET: CHOPPY for small/mid · large caps lifting (FII covering shorts)"
    assert DS.header_line("CHOPPY", "lagging", "down") == "MARKET: CHOPPY for small/mid · large caps lagging (FII adding shorts)"
    assert DS.header_line("EXPANDING", "lifting", "flat") == "MARKET: EXPANDING for small/mid · large caps lifting (FII flat)"
    assert DS.header_line("EXPANDING", "lagging", "up") == "MARKET: EXPANDING for small/mid · large caps lagging (FII covering shorts)"


def test_numbers_and_implication_are_fixed_rules():
    assert DS.numbers_line(6.23, -1.46, 38.5, 11.12, "up") == (
        "Nifty50 +6.2% vs Smallcap250 −1.5% (1M) · 39/100 in uptrend · FII futures long 11% ↑"
    )
    assert DS.numbers_line(None, -1.4, 38.5, 11.0, "up") is None
    assert DS.implication_line("CHOPPY", 7.69) == "favour liquid pullback reclaims; skip small-cap breakouts"
    assert DS.implication_line("CHOPPY", -2.0) == "favour small/mid leaders; skip large-cap breakouts"
    assert DS.implication_line("EXPANDING", 0.0) == "press liquid leaders; no size on a flat spread"
    assert DS.implication_line(None, 1.0) is None


def test_numbers_line_says_when_the_fii_reading_is_older_than_the_session():
    old = DS.numbers_line(6.23, -1.46, 38.5, 11.12, "up", fii_asof="2026-10-30", session=SESSION)
    assert old.endswith("FII futures long 11% ↑ (as of 2026-10-30)")
    same = DS.numbers_line(6.23, -1.46, 38.5, 11.12, "up", fii_asof=SESSION, session=SESSION)
    assert "(as of" not in same
    assert "(as of" not in DS.numbers_line(6.23, -1.46, 38.5, 11.12, "up")
    assert "(as of" not in DS.numbers_line(6.23, -1.46, 38.5, 11.12, "up", fii_asof="2026-11-05", session=SESSION)


# ------------------------------------------------------------------ effective evidence state
def test_effective_state_is_chop_when_either_the_router_or_small_mid_says_chop():
    assert DS.effective_state("CHOPPY", "CHOPPY") == "CHOPPY"
    assert DS.effective_state("CHOPPY", "EXPANDING") == "CHOPPY"
    assert DS.effective_state("EXPANDING", "CHOPPY") == "CHOPPY"
    assert DS.effective_state("EXPANDING", "EXPANDING") == "EXPANDING"
    assert DS.effective_state(None, "CHOPPY") == "CHOPPY"
    assert DS.effective_state("EXPANDING", None) == "EXPANDING"
    assert DS.effective_state(None, None) is None


def test_lane_state_uses_the_effective_state_only_for_small_mid_or_mixed_cells():
    assert DS.lane_state({"universe": "small_mid"}, "EXPANDING", "CHOPPY") == "CHOPPY"
    assert DS.lane_state({"universe": "small/mid"}, "EXPANDING", "CHOPPY") == "CHOPPY"
    assert DS.lane_state({"universe": "mixed"}, "EXPANDING", "CHOPPY") == "CHOPPY"
    assert DS.lane_state({"universe": "large"}, "EXPANDING", "CHOPPY") == "EXPANDING"
    assert DS.lane_state({}, "EXPANDING", "CHOPPY") == "EXPANDING"
    assert DS.state_tag("CHOPPY") == "chop" and DS.state_tag("EXPANDING") == "expansion" and DS.state_tag(None) is None


# ------------------------------------------------------------------ action mapping
def test_action_mapping():
    assert DS.action_for("PROMISING-IN-STATE", "PILOT", "ULTRA_HIGH") == "PILOT 0.25×"
    assert DS.action_for("PROMISING-IN-STATE", "PILOT", "HIGH") == "WATCH"
    assert DS.action_for("PROMISING-IN-STATE", "WATCH", "ULTRA_HIGH") == "WATCH"
    assert DS.action_for("UNTESTED", "WATCH", "ULTRA_HIGH") == "WATCH"
    assert DS.action_for("CONTRADICTED", "STAND ASIDE", "ULTRA_HIGH") == "STAND ASIDE"
    assert DS.action_for("ATTENTION-ONLY", "WATCH LIST", "ULTRA_HIGH") == "WATCH LIST"
    assert DS.action_for("PROVEN", "ACT", "ULTRA_HIGH") == "ACT"
    assert DS.action_for(None, "PILOT", "ULTRA_HIGH") is None
    assert DS.action_for("SOMETHING-NEW", "WATCH", "ULTRA_HIGH") is None


# ------------------------------------------------------------------ missing inputs
def test_missing_inputs_are_null_with_reasons(tmp_path):
    doc = DS.build(SESSION, root=tmp_path)
    assert doc["state"]["router"] is None
    assert doc["state"]["nifty_1m_pct"] is None
    assert doc["state"]["fii_long_share_pct"] is None
    assert doc["sentence"] == {"header": None, "numbers": None, "implication": None}
    assert doc["lanes"] is None
    assert doc["forward_paper"] is None
    for key in ("state.router", "state.nifty_1m_pct", "state.smallcap_1m_pct", "state.fii_long_share_pct",
                "sentence.header", "sentence.numbers", "sentence.implication", "lanes", "forward_paper", "risk_profile"):
        assert key in doc["missing"], key


def test_bad_session_is_rejected():
    with pytest.raises(ValueError):
        DS.build("4 Nov 2026")


# ------------------------------------------------------------------ full synthetic build
def test_full_build_counts_examples_actions_and_forward(tmp_path):
    root = fixture_root(tmp_path)
    doc = DS.build(SESSION, root=root, now=dt.datetime(2026, 11, 5, 8, 0, tzinfo=DS.IST))
    st = doc["state"]
    assert st["router"] == "EXPANDING" and st["phase"] == "BOUNCE"
    assert st["pct_above_50d"] == 38.5
    assert st["nifty_1m_pct"] == 6.2 and st["smallcap_1m_pct"] == -1.5
    assert st["spread_pct"] == 7.7
    assert st["fii_long_share_pct"] > 0 and st["fii_long_share_dir"] == "up"
    assert st["small_mid_state"] == "CHOPPY" and st["large_caps"] == "lifting"
    assert st["effective_state"] == "CHOPPY"
    assert doc["sentence"]["header"] == "MARKET: CHOPPY for small/mid · large caps lifting (FII covering shorts)"
    assert doc["sentence"]["implication"] == "favour liquid pullback reclaims; skip small-cap breakouts"

    lanes = {lane["id"]: lane for lane in doc["lanes"]}
    assert lanes["IPO"]["tonight_count"] == 1 and lanes["IPO"]["examples"] == ["NEARCO"]
    assert lanes["IPO"]["action"] == "PILOT 0.25×"
    assert lanes["IPO"]["state_used"] == "CHOPPY" and lanes["IPO"]["state_tag"] == "chop"
    assert lanes["IPO"]["evidence_number"] == "chop +0.68"
    assert lanes["EP"]["tonight_count"] == 1 and lanes["EP"]["examples"] == ["HOLDER"]
    assert lanes["EP"]["evidence_word"] == "PROMISING-IN-STATE" and lanes["EP"]["action"] == "WATCH"
    assert lanes["EP"]["state_used"] == "CHOPPY" and lanes["EP"]["state_tag"] == "chop"
    assert lanes["A1"]["tonight_count"] == 2 and lanes["A1"]["examples"] == ["AAA", "BBB"]
    assert lanes["A1"]["state_used"] == "CHOPPY"
    assert lanes["WASHOUT"]["tonight_count"] == 1
    assert lanes["WASHOUT"]["action"] == "STAND ASIDE"
    assert lanes["PRESENCE"]["tonight_count"] == 2
    assert lanes["PRESENCE"]["examples"] == ["PRESENTCO", "IGNITEDCO"]
    assert lanes["PRESENCE"]["action"] == "WATCH LIST"
    assert lanes["PRESENCE"]["source"] == "design/presence.md"
    assert lanes["LARGE_TEST"]["state_used"] == "EXPANDING" and lanes["LARGE_TEST"]["state_tag"] == "expansion"
    assert lanes["LARGE_TEST"]["evidence_number"] == "router-only study"

    fwd = doc["forward_paper"]
    assert fwd["decision_days_frozen"] == 2 and fwd["sessions"] == 5
    assert fwd["unresolvable"] == [{"lane": "EP", "rows": 74}, {"lane": "WASHOUT", "rows": 9}]
    assert fwd["text"].startswith("Forward paper: 2 of 5 decision days frozen in the last 5 sessions")
    assert "EP 74 unresolvable" in fwd["text"]
    assert doc["missing"] == {}


def test_small_mid_expanding_reads_the_router_state(tmp_path):
    root = fixture_root(tmp_path)
    days = weekdays(SESSION, 30)
    write_json(root / "web/public/data/market_state.json", {
        "session": SESSION,
        "router": {"state": {"value": "EXPANDING"}},
        "phase": {"value": "BOUNCE"},
        "breadth": {"pct_above_50d": {"value": 60.0}},
    })
    write_jsonl(root / "design/data/feeds/index_history.jsonl",
                [{"index": "NIFTY 50", "date": d, "close": c} for d, c in zip(days, [100.0] * 29 + [106.2])]
                + [{"index": "NIFTY SMALLCAP 250", "date": d, "close": c} for d, c in zip(days, [100.0] * 29 + [105.0])])
    doc = DS.build(SESSION, root=root)
    lanes = {lane["id"]: lane for lane in doc["lanes"]}
    assert doc["state"]["small_mid_state"] == "EXPANDING"
    assert doc["state"]["effective_state"] == "EXPANDING"
    assert doc["sentence"]["header"].startswith("MARKET: EXPANDING for small/mid")
    assert lanes["EP"]["state_used"] == "EXPANDING" and lanes["EP"]["state_tag"] == "expansion"
    assert lanes["EP"]["evidence_word"] == "UNTESTED" and lanes["EP"]["evidence_number"] == "no cell with n >= 30"
    assert lanes["IPO"]["evidence_number"] == "+1.12 ADR"
    assert lanes["LARGE_TEST"]["state_used"] == "EXPANDING"


def test_pilot_is_never_granted_without_ultra_high(tmp_path):
    root = fixture_root(tmp_path)
    write_json(root / "config/risk.json", {"risk_profile": "HIGH"})
    doc = DS.build(SESSION, root=root)
    lanes = {lane["id"]: lane for lane in doc["lanes"]}
    assert lanes["IPO"]["action"] == "WATCH"
    assert "risk_profile" not in doc["missing"]
