"""DATA_BY_MOOD 2026-11-08: evidence_cells.json is generated (never typed), every number carries n and asof, and the byMood
study cells come from per-event rows. Uses tmp paths only: the real-data guard forbids touching design or web data here."""
import json

import evidence_cells as EC
import study_by_mood as SBM


def _stat(n, mean, ci, insufficient=None):
    return dict(n=n, mean=mean, mean_r=mean, ci95=ci, insufficient=(n < 20) if insufficient is None else insufficient)


def _census(**cells):
    return {"byMood": {"asof": "2026-11-03", "cells": cells}}


def _ledgers(lanes=None, asof="2026-11-06"):
    return {"asof": asof, "lanes": lanes or {}}


def _cell(doc, cid):
    return next(c for c in doc["cells"] if c["id"] == cid)


def test_history_promising_needs_n_20_and_ci_low_above_zero():
    census = _census(**{"ipo:SHALLOW_NARROW": {"sunny": {"20": _stat(93, 1.12, [0.38, 1.95])},
                                              "bumpy": {"20": _stat(159, 0.62, [0.16, 1.11])},
                                              "stormy": {"20": _stat(24, 1.08, [-0.15, 2.16])}}})
    doc = EC.build(census, _ledgers())
    c = _cell(doc, "IPO_SHALLOW_NARROW")
    assert c["by_mood"]["sunny"]["word"] == "PROMISING-IN-STATE" and c["by_mood"]["sunny"]["source"] == "history"
    assert c["by_mood"]["bumpy"]["word"] == "PROMISING-IN-STATE"
    assert c["by_mood"]["stormy"]["word"] == "UNTESTED"          # n 24 but CI crosses zero
    assert c["verdict_by_state"]["CHOPPY"]["word"] == "PROMISING-IN-STATE"    # CHOPPY reads the bumpy cell
    assert c["verdict_by_state"]["EXPANDING"]["word"] == "PROMISING-IN-STATE"  # EXPANDING reads the sunny cell


def test_small_n_is_insufficient_and_never_promising():
    census = _census(**{"ep:8-12%": {"stormy": {"20": _stat(7, 1.5, [-2.0, 5.5])}}})
    doc = EC.build(census, _ledgers())
    cell = _cell(doc, "EP_8_12_GAP")["by_mood"]["stormy"]
    assert cell["insufficient"] is True and cell["word"] == "UNTESTED"
    assert "insufficient" in cell["number"] and "n 7" in cell["number"] and "asof" in cell["number"]


def test_live_contradiction_needs_n_20_and_ci_high_below_zero():
    lanes = {"WASHOUT": {"byMood": {"sunny": _stat(25, -0.6, [-0.9, -0.2]), "bumpy": _stat(0, None, None),
                                    "stormy": _stat(0, None, None)}}}
    doc = EC.build(_census(), _ledgers(lanes))
    c = _cell(doc, "WASHOUT")
    assert c["by_mood"]["sunny"]["word"] == "CONTRADICTED" and c["by_mood"]["sunny"]["source"] == "live"
    assert "live paper" in c["by_mood"]["sunny"]["number"] and "n 25" in c["by_mood"]["sunny"]["number"]


def test_washout_with_zero_fills_reads_lane_ledger_not_the_old_string():
    lanes = {"WASHOUT": {"byMood": {m: _stat(0, None, None) for m in ("sunny", "bumpy", "stormy", "ALL", "UNASSIGNED")}}}
    doc = EC.build(_census(), _ledgers(lanes))
    c = _cell(doc, "WASHOUT")
    for m in ("sunny", "bumpy", "stormy"):
        assert c["by_mood"][m]["insufficient"] is True and c["by_mood"][m]["word"] == "UNTESTED"
        assert c["by_mood"][m]["source"] == "live"
        assert "-0.58" not in c["by_mood"][m]["number"]
        assert "lane WASHOUT" in c["by_mood"][m]["number"]


def test_every_number_carries_n_and_asof():
    doc = EC.build(_census(), _ledgers({"F17_LEADER_N10": {"byMood": {m: _stat(0, None, None) for m in ("sunny", "bumpy", "stormy")}}}))
    for c in doc["cells"]:
        for m, v in c["by_mood"].items():
            assert " n " in v["number"] or "n " in v["number"], (c["id"], m)
            assert "asof" in v["number"], (c["id"], m)
            assert v["asof"] is not None, (c["id"], m)


def test_generation_is_idempotent_and_reads_no_manual_file(tmp_path):
    census_p = tmp_path / "census.json"
    ledgers_p = tmp_path / "ledgers.json"
    census_p.write_text(json.dumps(_census()), encoding="utf-8")
    ledgers_p.write_text(json.dumps(_ledgers()), encoding="utf-8")
    out = tmp_path / "evidence_cells.json"
    EC.run(out_path=str(out), census_path=str(census_p), ledgers_path=str(ledgers_p))
    first = out.read_bytes()
    EC.run(out_path=str(out), census_path=str(census_p), ledgers_path=str(ledgers_p))
    assert out.read_bytes() == first
    assert "manual" not in EC.OUT_PATH and EC.OUT_PATH.endswith("evidence_cells.json")


def test_study_by_mood_counts_events_per_setup_mood_and_horizon(tmp_path):
    cal = {"sessions": {"2026-10-01": {"mood": "sunny"}, "2026-10-02": {"mood": "bumpy"}}}
    rows = [
        {"session": "2026-10-01", "setup_id": "ipo:SHALLOW_NARROW", "selection": {"20": {"lift": 1.0}, "5": {"lift": None}}},
        {"session": "2026-10-02", "setup_id": "ipo:SHALLOW_NARROW", "selection": {"20": {"lift": -0.5}}},
        {"session": "2026-10-02", "setup_id": "ipo:SHALLOW_NARROW", "selection": {"20": {"lift": 0.5}}},
        {"session": "2026-10-09", "setup_id": "ipo:SHALLOW_NARROW", "selection": {"20": {"lift": 2.0}}},   # no mood
    ]
    p = tmp_path / "events.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    res = SBM.census_by_mood(str(p), cal)
    cells = res["cells"]["ipo:SHALLOW_NARROW"]
    assert res["rows"] == 4 and res["rows_without_mood"] == 1
    assert cells["sunny"]["20"]["n"] == 1 and cells["bumpy"]["20"]["n"] == 2
    assert cells["bumpy"]["20"]["mean"] == 0.0 and cells["bumpy"]["20"]["insufficient"] is True
    assert cells["UNASSIGNED"]["20"]["n"] == 1
    assert cells["ALL"]["20"]["n"] == 4
    assert "5" not in cells["sunny"]                                # a null lift is not a row


def test_fdr_gate_blocks_promising_when_census_q_fails():
    census = _census(**{"ep:8-12%": {"bumpy": {"20": _stat(56, 1.38, [0.39, 2.35])}}})
    census["cells"] = {"ep:8-12%|CHOPPY|20": {"q_value": 0.16}}
    doc = EC.build(census, _ledgers())
    cell = _cell(doc, "EP_8_12_GAP")["by_mood"]["bumpy"]
    assert cell["word"] == "UNTESTED" and cell["fdr_q"] == 0.16
    assert "not past the multiple-testing check (q=0.16)" in cell["number"] and "n 56" in cell["number"]


def test_fdr_gate_passes_promising_when_census_q_at_or_under_0_10():
    census = _census(**{"ipo:SHALLOW_NARROW": {"bumpy": {"20": _stat(159, 0.62, [0.16, 1.11])}}})
    census["cells"] = {"ipo:SHALLOW_NARROW|CHOPPY|20": {"q_value": 0.08211}}
    doc = EC.build(census, _ledgers())
    cell = _cell(doc, "IPO_SHALLOW_NARROW")["by_mood"]["bumpy"]
    assert cell["word"] == "PROMISING-IN-STATE" and cell["fdr_q"] == 0.08211
    assert "FDR q=0.08" in cell["number"]