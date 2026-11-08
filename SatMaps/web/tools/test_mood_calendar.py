"""DATA_BY_MOOD 2026-11-08: mood per session, the byMood blocks of the snipe ledger and the lane ledger."""
import json

import mood_calendar as MC
import lane_ledger as LL
import snipe_ledger as SL


def _hist_row(session, router, phase):
    return json.dumps({"session": session, "router": router, "phase": phase})


def test_mood_rule_flush_wins_and_router_maps():
    assert MC.mood_of("EXPANDING", "BOUNCE") == "sunny"
    assert MC.mood_of("CHOPPY", "BOUNCE") == "bumpy"
    assert MC.mood_of("CHOPPY", "FLUSH") == "stormy"          # FLUSH wins over the router
    assert MC.mood_of("EXPANDING", "FLUSH") == "stormy"
    assert MC.mood_of("UNKNOWN_WARMUP", "UNKNOWN") is None     # no mood: unassigned
    assert MC.mood_of(None, None) is None


def test_read_history_and_missing_file(tmp_path):
    p = tmp_path / "h.jsonl"
    p.write_text("\n".join([_hist_row("2026-11-02", "CHOPPY", "BOUNCE"), "", _hist_row("2026-11-03", "EXPANDING", "FLUSH")]) + "\n", encoding="utf-8")
    h = MC.read_history(str(p))
    assert h["2026-11-02"]["mood"] == "bumpy" and h["2026-11-02"]["basis"] == "router"
    assert h["2026-11-03"]["mood"] == "stormy"
    assert MC.read_history(str(tmp_path / "absent.jsonl")) == {}


def test_read_history_corrupt_line_raises(tmp_path):
    p = tmp_path / "bad.jsonl"
    p.write_text("{not json\n", encoding="utf-8")
    try:
        MC.read_history(str(p))
    except ValueError as e:
        assert "corrupt" in str(e)
    else:
        raise AssertionError("a corrupt history line must not be skipped silently")


def test_tonight_overrides_history_and_covers_every_session():
    history ={"2026-11-02": MC._entry("2026-11-02", "CHOPPY", "BOUNCE", "router"),
               "2026-11-03": MC._entry("2026-11-03", "EXPANDING", "BOUNCE", "router")}
    tonight = MC.tonight_entry({"session": "2026-11-03", "router": {"state": "CHOPPY"}, "phase": {"value": "FLUSH"}})
    assert tonight[0] == "2026-11-03" and tonight[1]["mood"] == "stormy"
    doc = MC.build(history, tonight, asof_now="2026-11-08T00:00:00+05:30")
    assert sorted(doc["sessions"]) == ["2026-11-02", "2026-11-03"]
    assert doc["sessions"]["2026-11-03"]["mood"] == "stormy"           # tonight beats the history row
    assert doc["counts"]["bumpy"] == 1 and doc["counts"]["stormy"] == 1 and doc["counts"]["sunny"] == 0
    assert sum(doc["counts"][k] for k in ("sunny", "bumpy", "stormy", "unassigned")) == len(doc["sessions"])


def test_build_is_idempotent_with_fixed_timestamp():
    history = {"2026-11-02": MC._entry("2026-11-02", "CHOPPY", "BOUNCE", "router")}
    a = MC.build(history, None, asof_now="FIXED")
    b = MC.build(history, None, asof_now="FIXED")
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def test_mood_for_unknown_session_is_none():
    cal = MC.build({"2026-11-02": MC._entry("2026-11-02", "EXPANDING", "BOUNCE", "router")}, None, asof_now="X")
    assert MC.mood_for(cal, "2026-11-02") == "sunny"
    assert MC.mood_for(cal, "2030-01-01") is None
    assert MC.mood_for(None, "2026-11-02") is None


def _snipe_rec(session, symbol, net, exit_kind="time3"):
    return {"v": 1, "session": session, "symbol": symbol, "tag": "LEADER_PULLBACK", "state": "NORMAL", "fresh": True,
            "outcome": {"rule": "time3_0.5R", "exit": exit_kind, "day": 3, "date": session, "price": 1.0, "grossR": net, "costR": 0.0,
                        "netR": net, "hold5NetR": net, "hold5Exit": "day5"}}


def test_snipe_summary_by_mood_sums_to_counted(tmp_path):
    cal = {"sessions": {
        "2026-10-01": {"mood": "sunny"}, "2026-10-02": {"mood": "bumpy"}, "2026-10-05": {"mood": "stormy"}}}
    recs = [_snipe_rec("2026-10-01", "AAA", 0.5), _snipe_rec("2026-10-02", "BBB", -1.0), _snipe_rec("2026-10-05", "CCC", 0.2),
            _snipe_rec("2026-09-30", "DDD", 0.1)]                    # 2026-09-30 is not in the calendar -> UNASSIGNED
    p = tmp_path / "ledger.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")
    out = SL.summarize(path=str(p), write=False, calendar=cal)
    bm = out["byMood"]
    assert bm["sunny"]["all"]["n"] == 1 and bm["bumpy"]["all"]["n"] == 1 and bm["stormy"]["all"]["n"] == 1
    assert bm["UNASSIGNED"]["all"]["n"] == 1
    assert bm["ALL"]["all"]["n"] == out["counted"] == 4
    assert sum(bm[m]["all"]["n"] for m in ("sunny", "bumpy", "stormy", "UNASSIGNED")) == out["counted"]
    assert bm["sunny"]["all"]["insufficient"] is True             # n 1 < 20
    assert set(out["byState"]) >= {"STRIKE", "NORMAL", "ALL"}      # the byState shape is unchanged


def test_lane_by_mood_counts_fills_only_in_entry_session_mood():
    cal = {"sessions": {"2026-10-01": {"mood": "sunny"}, "2026-10-02": {"mood": "bumpy"}}}
    entries = {"e1": {"session": "2026-10-01"}, "e2": {"session": "2026-10-02"}, "e3": {"session": "2026-10-02"}}
    res = {"e1": {"filled": True, "netR": 0.4}, "e2": {"filled": True, "netR": -0.2},
           "e3": {"filled": False, "netR": None}}                      # not filled: not a fill
    m = LL._mood_by_lane(entries, res, cal)
    assert m["sunny"]["n"] == 1 and m["bumpy"]["n"] == 1 and m["stormy"]["n"] == 0
    assert m["ALL"]["n"] == 2 and m["ALL"]["insufficient"] is True
    assert m["stormy"]["insufficient"] is True and m["stormy"]["ci95"] is None


def test_tonight_block_effective_and_large_cap_moods_and_note():
    row = {"small_mid_state": "CHOPPY", "effective_state": "CHOPPY"}
    tb = MC.tonight_block("2026-11-06", "EXPANDING", "BOUNCE", row)
    assert tb["effective_mood"] == "bumpy" and tb["large_cap_mood"] == "sunny" and tb["mood"] == "sunny" and tb["basis"] == "router"
    assert tb["note"] == "small and mid caps bumpy (choppy); large caps sunny (expanding)"
    none = MC.tonight_block("2026-11-06", None, None, None)
    assert none["effective_mood"] is None and none["large_cap_mood"] is None and none["small_mid_basis"] == "not available"


def test_router_parses_nested_value_from_market_state():
    entry = MC.tonight_entry({"session": "2026-11-06", "router": {"state": {"value": "CHOPPY"}}, "phase": {"value": "BOUNCE"}})
    assert entry[1]["router"] == "CHOPPY" and entry[1]["mood"] == "bumpy"