"""W2 wiring fixes: F2 theme ranking by tw, F3 advisor stock lookup, F4 session-anchored hour bars,
F5 ASM/GSM stage ingest + hazards, F9 room emitted in the selection payload."""
import ast
import importlib.util
import json
import os
from datetime import datetime, timedelta, timezone

import pytest

import advisor_analysis as AA

H = os.path.dirname(os.path.abspath(__file__))
SAT = os.path.abspath(os.path.join(H, "..", ".."))
IST = timezone(timedelta(hours=5, minutes=30))


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


FS = _load(os.path.join(SAT, "tools", "fetch_surveillance.py"), "fetch_surveillance_w2")


def _funcs_from_script(path, names):
    """Pull top-level defs out of a run-on-import script (build_setups.py) without executing the script."""
    tree = ast.parse(open(path, encoding="utf-8").read())
    keep = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert {n.name for n in keep} == set(names)
    ns = {}
    exec(compile(ast.Module(body=keep, type_ignores=[]), path, "exec"), ns)
    return ns


SETUPS = os.path.join(H, "build_setups.py")


# ---------------------------------------------------------------- F3
def test_f3_stock_record_finds_today_row_keyed_s():
    today = {"rows": [{"s": "AAA", "px": 10}, {"s": "BBB", "px": 20}]}
    rec = AA._stock_record("BBB", {"selection": {}}, {"stocks": {}}, today, {}, {})
    assert rec["todayMetrics"] == {"s": "BBB", "px": 20}
    assert AA._stock_record("ZZZ", {"selection": {}}, {"stocks": {}}, today, {}, {})["todayMetrics"] is None


# ---------------------------------------------------------------- F2
def _theme(name, median, tw=None, **extra):
    w1 = {"median": median, "n": 5}
    if tw is not None:
        w1.update(tw=tw, lead=tw + 1, upPct=60)
    return {"name": name, "win": {"1M": w1, "1D": dict(w1)}, "members": [], **extra}


def test_f2_rank_prefers_tw_over_median():
    rows = [_theme("HighMedianLowTw", 30.0, tw=5.0), _theme("LowMedianHighTw", 2.0, tw=20.0)]
    top, rank = AA._rank_themes(rows)
    assert [r["name"] for r in top] == ["LowMedianHighTw", "HighMedianLowTw"]
    assert rank["field"] == "tw" and rank["missingWeighted"] is False


def test_f2_rank_falls_back_to_median_only_when_no_tw():
    top, rank = AA._rank_themes([_theme("A", 3.0), _theme("B", 7.0)])
    assert [r["name"] for r in top] == ["B", "A"]
    assert rank == {"field": "median", "basis": "available 1M median; not weighted ranking", "missingWeighted": True}


def test_f2_rank_never_mixes_bases_inside_one_ranking():
    # one theme has tw, the other only a (much larger) median: the median-only theme is not ranked against tw numbers
    top, rank = AA._rank_themes([_theme("HasTw", 1.0, tw=4.0), _theme("MedianOnly", 99.0)])
    assert [r["name"] for r in top] == ["HasTw"] and rank["field"] == "tw"


def _sources(themes):
    return {
        "setups": {"session": "S", "stocks": {}, "shortlist": []},
        "readings": {"session": "S", "stocks": {}, "groups": {}},
        "today_slice": {"session": "S", "groups": {"theme": themes, "industry": []}, "rows": []},
        "ep": {"session": "S", "recent": []}, "ipo": {"session": "S", "items": []},
    }


def test_f2_request_flag_and_missing_inputs_are_truthful():
    weighted = AA.build_request(_sources([_theme("A", 1.0, tw=9.0)]))["request"]
    assert weighted["sourceMeta"]["missingWeightedThemeInputs"] is False
    assert weighted["themes"]["topByOneMonthReturn"]["rankField"] == "tw"
    rec = weighted["themes"]["selected"]["theme:A"]
    assert not any(x.startswith("1M.") for x in rec["missingInputs"])   # 1M tw/lead/upPct exist
    bare = AA.build_request(_sources([_theme("A", 1.0)]))["request"]
    assert bare["sourceMeta"]["missingWeightedThemeInputs"] is True
    assert "1M.tw" in bare["themes"]["selected"]["theme:A"]["missingInputs"]


# ---------------------------------------------------------------- F4
try:
    import barfi_15m as barfi
except Exception:  # chartforge dhan_history missing on this machine
    barfi = None
needs_barfi = pytest.mark.skipif(barfi is None, reason="chartforge dhan_history is not importable here")


def _ist(day, hh, mm):
    return datetime(2026, 10, day, hh, mm, tzinfo=IST).timestamp()


@needs_barfi
def test_f4_hour_bars_anchor_to_0915():
    k = barfi.session_hour_key
    assert k(_ist(16, 9, 15)) == k(_ist(16, 10, 0)) == k(_ist(16, 10, 14))      # 09:15-10:15
    assert k(_ist(16, 10, 15)) != k(_ist(16, 10, 14))
    assert k(_ist(16, 10, 15)) == k(_ist(16, 11, 14))                          # 10:15-11:15
    assert k(_ist(16, 15, 15)) == k(_ist(16, 15, 29))                          # final partial 15:15-15:30
    assert k(_ist(16, 15, 15)) != k(_ist(16, 14, 59))
    assert k(_ist(16, 9, 15)) != k(_ist(19, 9, 15))                            # days never merge


@needs_barfi
def test_f4_full_session_makes_seven_bars_with_last_partial():
    starts = [_ist(16, 9, 15) + 900 * i for i in range(25)]                      # 09:15 .. 15:15 bar starts (25 bars)
    keys = sorted({barfi.session_hour_key(t) for t in starts})
    assert len(keys) == 7
    last = [t for t in starts if barfi.session_hour_key(t) == keys[-1]]
    assert len(last) == 1                                                       # only the 15:15 bar


# ---------------------------------------------------------------- F5
def test_f5_asm_stage_num():
    f = FS.asm_stage_num
    assert (f("Stage I"), f("Stage II"), f("Stage III"), f("Stage IV")) == (1, 2, 3, 4)
    assert f("LT-ASM Stage 2") == 2 and f("Stage 4") == 4 and f("II") == 2
    assert f("") is None and f(None) is None and f("garbage") is None


def test_f5_gsm_stage_num_ignores_category_code_numerals():
    f = FS.gsm_stage_num
    assert f("VI", "GSM - VI (6)", "Graded Surveillance Measure - Stage VI") == 6
    assert f("0", "GSM - 0 (99)", "Shortlisted under Graded Surveillance Measure") == 0
    # raw 'LVIII' is the code (58) of 'IBC I & GSM 0', not stage 58
    assert f("LVIII", "IBC I & GSM 0 (58)", "ASM IBC Stage I and GSM Stage 0") == 0
    assert f("XXXVI", "ESM I & GSM 0 (36)", "ESM Stage I and GSM Stage 0") == 0
    assert f("LXVI", "GSM IV & IBC - Receipt (66)", "GSM stage IV and Insolvency and Bankruptcy Code (IBC) - Receipt of Disclosure or Recommenced scrip") == 4
    assert f("LXX", "SOMETHING NEW (70)", "A category we have never seen") is None


ASM_PAYLOAD = {"longterm": {"data": [
    {"symbol": "aaa ", "asmSurvIndicator": "Stage I", "survCode": "LTASM - I (13)", "asmTime": "26-Oct-2026"},
    {"symbol": "BBB", "asmSurvIndicator": "Stage IV", "survCode": "LTASM - IV (16)", "asmTime": "26-Oct-2026"}]},
    "shortterm": {"data": [
        {"symbol": "AAA", "asmSurvIndicator": "Stage II", "survCode": "STASM - II (12)", "asmTime": "26-Oct-2026"}]}}
GSM_PAYLOAD = [
    {"symbol": "CCC", "gsmStage": "VI", "survCode": "GSM - VI (6)", "survDesc": "Graded Surveillance Measure - Stage VI", "gsmTime": "23-Oct-2026 08:07:02"},
    {"symbol": "DDD", "gsmStage": "LVIII", "survCode": "IBC I & GSM 0 (58)", "survDesc": "ASM IBC Stage I and GSM Stage 0", "gsmTime": "23-Oct-2026 08:07:02"}]


def _artifact():
    entries = []
    for name, payload in (("ASM", ASM_PAYLOAD), ("GSM", GSM_PAYLOAD)):
        syms, date = FS.parse_json_payload(name, payload)
        entries.append({"name": name, "url": "u", "http_status": 200, "symbols": syms, "date": date, "error": None,
                        "stages": FS.extract_stages(name, payload)})
    return FS.build_artifact(entries)


def test_f5_artifact_keeps_lists_and_adds_verbatim_stages():
    doc = _artifact()
    assert doc["lists"] == {"ASM": ["AAA", "BBB"], "GSM": ["CCC", "DDD"]}
    assert doc["stages"] == {"ASM": {"AAA": "Stage II", "BBB": "Stage IV"}, "GSM": {"CCC": "VI", "DDD": "LVIII"}}   # AAA keeps the higher stage
    assert doc["stageNum"] == {"ASM": {"AAA": 2, "BBB": 4}, "GSM": {"CCC": 6, "DDD": 0}}


def test_f5_hazards_block_asm2_plus_and_any_gsm_with_reason():
    doc = _artifact()
    hz = _funcs_from_script(SETUPS, ["hz_block"])["hz_block"]
    tok, why = FS.surveillance_hazards(doc, "AAA")
    assert tok == ["ASM2"] and hz(tok) == ["ASM2"] and "ASM stage 2" in why[0] and "blocked" in why[0]
    tok, why = FS.surveillance_hazards(doc, "BBB")
    assert tok == ["ASM4"] and hz(tok)
    tok, why = FS.surveillance_hazards(doc, "CCC")
    assert tok == ["GSM"] and hz(tok) and "GSM stage 6" in why[0]
    tok, why = FS.surveillance_hazards(doc, "DDD")      # GSM stage 0 stays blocked, as the list-only code did
    assert tok == ["GSM"] and hz(tok) and "GSM stage 0" in why[0]
    assert FS.surveillance_hazards(doc, "ZZZ") == ([], [])


def test_f5_asm_stage_one_is_a_flag_not_a_block():
    doc = {"lists": {"ASM": ["EEE"]}, "stages": {"ASM": {"EEE": "Stage I"}}, "stageNum": {"ASM": {"EEE": 1}}}
    hz = _funcs_from_script(SETUPS, ["hz_block"])["hz_block"]
    tok, why = FS.surveillance_hazards(doc, "EEE")
    assert tok == ["ASM1"] and hz(tok) == [] and why[0].endswith("flag only")


def test_f5_old_artifact_without_stages_cannot_block_asm_but_still_blocks_gsm():
    doc = {"lists": {"ASM": ["FFF"], "GSM": ["GGG"]}}
    assert FS.surveillance_hazards(doc, "FFF")[0] == []
    assert FS.surveillance_hazards(doc, "GGG")[0] == ["GSM"]


# ---------------------------------------------------------------- F9
def test_f9_room_payload_and_selection_wiring():
    room_payload = _funcs_from_script(SETUPS, ["room_payload"])["room_payload"]
    r = room_payload(110.0, 100.0, 4.0, None)
    assert r["firstSupplyR"] == 2.5 and r["openSky"] is False and r["firstSupplyPrice"] == 110.0
    sky = room_payload(None, 100.0, 4.0, None)
    assert sky["firstSupplyR"] is None and sky["openSky"] is True
    # the selection payload is wired from that dict inside focus_row (emit only: selection_decision does not read it)
    src = open(SETUPS, encoding="utf-8").read()
    body = src[src.index("def focus_row(x):"):src.index("rows = [focus_row(x)")]
    assert "q.update(room=room['firstSupplyR'], openSky=room['openSky'])" in body
    assert "decision['execution'] = dict(decision['execution'], metrics=dict(room=room['firstSupplyR'], openSky=room['openSky']))" in body
    assert body.index("q.update(room=") < body.index("decision = selection_decision(q)") < body.index("decision['execution'] = ")
