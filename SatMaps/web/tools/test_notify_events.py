"""W2 notify kinds: SETUP_READY, THEME_ROLLING, RESULTS_TOMORROW.

They rank below POSITION and above cluster stories, share one cap of five per session, dedupe per (kind, symbol or theme, session),
and deliver through the same log-first path as the existing alerts (an unsent one is never marked sent).
"""
import json
import os
from pathlib import Path

import pytest

import notify as NT

DAY = "2026-10-26"


# ------------------------------------------------------------------ fixture docs
def arche_doc(cands, session=DAY, regime="FLUSH"):
    return {"session": session, "regime": {"state": regime}, "candidates": cands}


def cand(sym, status="TRIGGER_READY", archetype="dEP", trig=("dEP-A", 795.7), stop=763.3):
    return {"s": sym, "archetype": archetype, "status": status, "why": f"{sym} reason",
            "trigger": {"type": trig[0], "price": trig[1]}, "stop": {"price": stop}}


def tells_doc(themes, session=DAY):
    return {"session": session, "themes": themes}


def rolling(name="Sugar", gid="sub:Sugar", state="ROLLING_OVER", changed=True, eligible=True, hot=("rrgLeading",), on=2, of=4):
    return {"name": name, "lens": gid.split(":")[0], "exitPressure": dict(
        state=state, changed=changed, eligible=eligible, hot=list(hot), on=on, of=of,
        labels=["RRG weakening", "breadth down 40 pts"])}


def play_doc(rows, session=DAY):
    return {"meta": {"session": session}, "eventsAhead": rows}


def results_row(sym, away=1, purpose="Financial Results", day="2026-10-27"):
    return {"s": sym, "meetingDate": day, "sessionsAhead": away, "purpose": purpose, "intimated": "2026-10-13"}


# ------------------------------------------------------------------ SETUP_READY
def test_setup_ready_wording_and_first_run():
    alerts = NT.setup_ready_alerts(arche_doc([cand("INDHOTEL")]), DAY, {})
    assert len(alerts) == 1 and alerts[0]["kind"] == "SETUP_READY"
    assert alerts[0]["key"] == f"SETUP_READY|{DAY}|INDHOTEL"
    assert alerts[0]["lines"] == [
        "INDHOTEL: delayed-EP flag break above ₹795.7, stop ₹763.3. Untested setup, watch-only in a FLUSH market."]


def test_setup_ready_needs_a_new_transition():
    seen = {"SETUP_READY": {"INDHOTEL": dict(session="2026-10-23", status="TRIGGER_READY")}}
    assert NT.setup_ready_alerts(arche_doc([cand("INDHOTEL")]), DAY, seen) == []
    # the same session re-runs stay eligible, so a capped alert is not swallowed
    seen = {"SETUP_READY": {"INDHOTEL": dict(session=DAY, status="TRIGGER_READY")}}
    assert len(NT.setup_ready_alerts(arche_doc([cand("INDHOTEL")]), DAY, seen)) == 1
    # a status that was not ready before is a new event
    seen = {"SETUP_READY": {"INDHOTEL": dict(session="2026-10-23", status="WATCH")}}
    assert len(NT.setup_ready_alerts(arche_doc([cand("INDHOTEL")]), DAY, seen)) == 1
    # only TRIGGER_READY candidates qualify
    assert NT.setup_ready_alerts(arche_doc([cand("INDHOTEL", status="STALK")]), DAY, {}) == []


def test_setup_ready_ignores_a_stale_artifact_and_keeps_other_regimes_plain():
    assert NT.setup_ready_alerts(arche_doc([cand("X")], session="2026-10-23"), DAY, {}) == []
    line = NT.setup_ready_alerts(arche_doc([cand("X")], regime="NORMAL"), DAY, {})[0]["lines"][0]
    assert line.endswith("Untested setup, watch only.") and "FLUSH" not in line


# ------------------------------------------------------------------ THEME_ROLLING
def test_theme_rolling_wording_and_gates():
    doc = tells_doc({"sub:Sugar": rolling()})
    alerts = NT.theme_rolling_alerts(doc, DAY, NT.load_config(NT.CONFIG))
    assert len(alerts) == 1
    assert alerts[0]["lines"][0] == ("Sugar is rolling over: 2 of 4 exit signs. "
                                     "If you hold sugar stocks, take profits fast.")
    assert alerts[0]["key"] == f"THEME_ROLLING|{DAY}|sub:Sugar"
    # unchanged state, not hot, or not eligible: no alert
    assert NT.theme_rolling_alerts(tells_doc({"sub:Sugar": rolling(changed=False)}), DAY, {}) == []
    assert NT.theme_rolling_alerts(tells_doc({"sub:Sugar": rolling(hot=())}), DAY, {}) == []
    assert NT.theme_rolling_alerts(tells_doc({"sub:Sugar": rolling(eligible=False)}), DAY, {}) == []
    assert NT.theme_rolling_alerts(tells_doc({"sub:Sugar": rolling(state="EASING", on=1)}), DAY, {}) == []
    assert NT.theme_rolling_alerts(tells_doc({"sub:Sugar": rolling()}, session="2026-10-23"), DAY, {}) == []


def test_theme_rolling_keeps_short_or_caps_names_verbatim():
    doc = tells_doc({"sub:IT": rolling(name="IT", gid="sub:IT")})
    assert "If you hold IT stocks" in NT.theme_rolling_alerts(doc, DAY, NT.load_config(NT.CONFIG))[0]["lines"][0]


# ------------------------------------------------------------------ RESULTS_TOMORROW
def test_results_tomorrow_for_a_held_position_and_a_snipe():
    in_play = play_doc([results_row("LT"), results_row("SAIL", away=0, day=DAY), results_row("OTHER")])
    positions = {"asof": DAY, "positions": [{"symbol": "LT"}]}
    setups = {"session": DAY, "snipes": {"candidates": [{"s": "SAIL"}]}}
    alerts = NT.results_tomorrow_alerts(in_play, positions, setups, DAY)
    assert [a["key"] for a in alerts] == [f"RESULTS_TOMORROW|{DAY}|LT", f"RESULTS_TOMORROW|{DAY}|SAIL"]
    assert alerts[0]["lines"] == ["LT reports results tomorrow. You hold it: decide before the close today; "
                                  "do not add into the print."]
    assert alerts[1]["lines"] == ["SAIL reports results today. It is on tonight's snipe list: "
                                  "no fresh entry today before the print."]


def test_results_tomorrow_ignores_far_meetings_non_results_and_unrelated_symbols():
    rows = [results_row("LT", away=2), results_row("LT", purpose="Dividend"), results_row("ZZZ")]
    assert NT.results_tomorrow_alerts(play_doc(rows), {"positions": [{"symbol": "LT"}]}, {}, DAY) == []
    assert NT.results_tomorrow_alerts(play_doc([]), {}, {}, DAY) == []
    assert NT.results_tomorrow_alerts(None, None, None, DAY) == []
    # sessionsAhead missing: no calendar here, so the row is skipped rather than guessed
    row = results_row("LT")
    row.pop("sessionsAhead")
    assert NT.results_tomorrow_alerts(play_doc([row]), {"positions": [{"symbol": "LT"}]}, {}, "not-a-date") == []


# ------------------------------------------------------------------ ranking + shared cap
def test_rank_new_events_shared_cap_and_kind_order():
    made = ([NT._event("THEME_ROLLING", DAY, f"t{i}", "t", []) for i in range(4)]
            + [NT._event("SETUP_READY", DAY, f"s{i}", "s", []) for i in range(3)]
            + [NT._event("RESULTS_TOMORROW", DAY, "R", "r", [])])
    keep, over = NT.rank_new_events(made, 5)
    assert len(keep) == 5 and len(over) == 3
    assert [a["kind"] for a in keep] == ["RESULTS_TOMORROW", "SETUP_READY"] * 0 + ["RESULTS_TOMORROW"] + ["SETUP_READY"] * 3 + ["THEME_ROLLING"]
    assert all(a["kind"] == "THEME_ROLLING" for a in over)


# ------------------------------------------------------------------ new_event_alerts paths + seen
def test_new_event_alerts_reads_files_next_to_the_alerts_file(tmp_path):
    for name, doc in (("archetypes.json", arche_doc([cand("INDHOTEL")])),
                      ("theme_tells.json", tells_doc({"sub:Sugar": rolling()})),
                      ("in_play.json", play_doc([results_row("LT")])),
                      ("positions_copilot.json", {"asof": DAY, "positions": [{"symbol": "LT"}]}),
                      ("setups.json", {"session": DAY, "snipes": {"candidates": []}})):
        (tmp_path / name).write_text(json.dumps(doc), encoding="utf-8")
    alerts, seen = NT.new_event_alerts(DAY, {}, str(tmp_path), {})
    assert {a["kind"] for a in alerts} == {"SETUP_READY", "THEME_ROLLING", "RESULTS_TOMORROW"}
    assert seen["SETUP_READY"]["INDHOTEL"] == {"session": DAY, "status": "TRIGGER_READY"}
    # missing files degrade to no alerts, never a crash
    alerts, seen = NT.new_event_alerts(DAY, {}, str(tmp_path / "empty"), {})
    assert alerts == [] and seen["SETUP_READY"] == {}


# ------------------------------------------------------------------ run() integration
def _cfg(tmp_path, events=(), positions=(), max_new=5, digest=False):
    alerts, pos = tmp_path / "alerts.json", tmp_path / "position_alerts.json"
    alerts.write_text(json.dumps(dict(latestSession=DAY, events=list(events))), encoding="utf-8")
    pos.write_text(json.dumps(dict(latestSession=DAY, events=list(positions))), encoding="utf-8")
    cfg = dict(alerts_file=str(alerts), position_alerts_file=str(pos), sent_file=str(tmp_path / "sent.json"),
               log_file=str(tmp_path / "alerts.log"), channels=dict(toast=dict(enabled=True), telegram=dict(enabled=False)),
               policy=dict(max_new_events=max_new), digest=dict(enabled=digest, channels=["log"], max_lines=1))
    path = tmp_path / "notify.json"
    path.write_text(json.dumps(cfg), encoding="utf-8")
    return str(path)


def _write_docs(tmp_path, n_setups=1, theme=True, results=True):
    (tmp_path / "archetypes.json").write_text(
        json.dumps(arche_doc([cand(f"S{i}") for i in range(n_setups)])), encoding="utf-8")
    (tmp_path / "theme_tells.json").write_text(
        json.dumps(tells_doc({"sub:Sugar": rolling()} if theme else {})), encoding="utf-8")
    (tmp_path / "in_play.json").write_text(
        json.dumps(play_doc([results_row("LT")] if results else [])), encoding="utf-8")
    (tmp_path / "positions_copilot.json").write_text(
        json.dumps({"asof": DAY, "positions": [{"symbol": "LT"}]}), encoding="utf-8")
    (tmp_path / "setups.json").write_text(json.dumps({"session": DAY, "snipes": {"candidates": []}}), encoding="utf-8")


def story(group, score=1):
    return dict(group=group, lens="sub", members=[group], state="EMERGING", session=DAY, score=score, name=group, nullPassed=True)


def position(symbol, state="EXIT"):
    return dict(type="POSITION", lens="position", session=DAY, group="pos:" + symbol, name=symbol, symbol=symbol,
                state=state, action="sell shares", reason="Reason from copilot", reasons=["Reason from copilot"])


def test_run_orders_position_then_events_then_clusters_and_caps(tmp_path, monkeypatch):
    _write_docs(tmp_path, n_setups=3)
    cfg = _cfg(tmp_path, [story("G1"), story("G2")], [position("AAA")], max_new=3)
    sent = []
    monkeypatch.setattr(NT, "send_toast", lambda title, *a: sent.append(title) or (True, "fake"))
    monkeypatch.setattr(NT, "load_env", lambda *a: pytest.fail("telegram is off; no .env may be read"))
    rep = NT.run(config_path=cfg, out=lambda *a: None)
    assert sent[0] == "Exit AAA"                                        # POSITION first
    assert sent[1] == "LT results tomorrow"                             # then the shared-cap event block
    assert all(s.endswith(" setup ready") for s in sent[2:4])           # two of the three setups fit under the cap
    assert rep["newEvents"] and len(rep["newEvents"]) == 3 and rep["newDropped"] == 2   # 5 candidates (result, 3 setups, theme)
    assert "G1 is moving together" in sent[4:]
    assert sent.index("LT results tomorrow") < sent.index("G1 is moving together")
    state = json.loads((tmp_path / "sent.json").read_text())
    assert len(state["sent"]) == 1 + 3 + len(rep["notified"])


def test_run_second_time_sends_nothing_and_unsent_events_stay_unsent(tmp_path, monkeypatch):
    _write_docs(tmp_path, n_setups=3)
    cfg = _cfg(tmp_path, [], [], max_new=2)                             # 5 candidates (1 result + 3 setups + 1 theme) against a cap of 2
    sent = []
    monkeypatch.setattr(NT, "send_toast", lambda title, *a: sent.append(title) or (True, "fake"))
    rep1 = NT.run(config_path=cfg, out=lambda *a: None)
    assert len(rep1["newEvents"]) == 2 and rep1["newDropped"] == 3
    assert len(sent) == 2
    sent.clear()
    rep2 = NT.run(config_path=cfg, out=lambda *a: None)                 # same session: the capped two are still pending
    assert len(rep2["newEvents"]) == 2 and len(sent) == 2
    assert not set(rep2["newEvents"]) & set(rep1["newEvents"])
    sent.clear()
    NT.run(config_path=cfg, out=lambda *a: None)                        # the fifth candidate, still unsent, goes now
    assert sent == ["Sugar is rolling over"]
    sent.clear()
    NT.run(config_path=cfg, out=lambda *a: None)
    assert sent == []                                                   # all sent for this session


def test_run_dry_run_prints_events_and_writes_nothing(tmp_path, monkeypatch):
    _write_docs(tmp_path)
    cfg = _cfg(tmp_path)
    lines = []
    monkeypatch.setattr(NT, "send_toast", lambda *a: pytest.fail("dry run must not send"))
    rep = NT.run(dry_run=True, config_path=cfg, out=lambda s: lines.append(s))
    assert len(rep["newEvents"]) == 3 and set(rep["channels"].values()) == {"would-send"}
    assert any("SETUP_READY" in s or "THEME_ROLLING" in s or "RESULTS_TOMORROW" in s for s in lines)
    assert not (tmp_path / "sent.json").exists() and not (tmp_path / "alerts.log").exists()


def test_run_event_delivery_failure_leaves_it_unsent(tmp_path, monkeypatch):
    _write_docs(tmp_path)
    cfg = _cfg(tmp_path)
    real_log = NT.send_log

    def fail_setup(title, *a):
        if "setup" in title:
            raise OSError("fake disk failure")
        return real_log(title, *a)

    monkeypatch.setattr(NT, "send_log", fail_setup)
    monkeypatch.setattr(NT, "send_toast", lambda *a: (True, "fake"))
    rep = NT.run(config_path=cfg, out=lambda *a: None)
    sent = json.loads((tmp_path / "sent.json").read_text())["sent"]
    assert len(rep["newEvents"]) == 3
    assert not any(k.startswith("SETUP_READY|") for k in sent)          # log is the record of delivery
    assert any(k.startswith("RESULTS_TOMORROW|") for k in sent)
