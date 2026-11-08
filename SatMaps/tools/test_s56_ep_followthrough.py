"""S-56 EP follow-through fixtures: frozen rules, chronological walks, partitions.

Covers the node's done condition against crafted, labeled fixtures:
  · chronological walks (strictly increasing sessions; one observation per kind;
    structural-then-delayed order inside a session; state = precedence ladder)
  · equality (close == holdLine holds; close == edLow still holds; high == prior
    episode high is not a new high; close == previous close is not an up close)
  · gaps (a session the name did not trade is exposed, never bridged)
  · missing release / history (timing-unknown, after-close-on-last-session,
    no series, non-earnings surge session, unrecognized timing)
  · history retention (failure + reset retained; unmeasured kept with reasons)
  · future-suffix immutability (appending future candles never rewrites an
    earlier decision - prefix equality + state-at-T equality)
  · count partition + distinct entry/episode label spaces
  · repeated episodes (later links back; earlier records never rewritten)
  · real frozen inputs (bhavcopy / EP.json / extraction / feed hashes + timing set)

Stdlib only; imports the builder (full Python 3.14). PASS/FAIL prints + exit code.

Run: C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s56_ep_followthrough.py
Attribution-ID: attr-satmaps-s56-ep-followthrough-20261004-sub01
"""
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import build_theme_matrix as B

FAILURES = []


def check(condition, label):
    if condition:
        print(f"PASS  {label}")
    else:
        print(f"FAIL  {label}")
        FAILURES.append(label)


# ---------------------------------------------------------------------------
# Fixture sessions: 16 weekdays from 2026-09-01
# ---------------------------------------------------------------------------
DAYS = []
_day = dt.date(2026, 9, 1)
while len(DAYS) < 16:
    if _day.weekday() < 5:
        DAYS.append(_day)
    _day += dt.timedelta(days=1)


def series(dates, closes, highs=None, lows=None, opens=None):
    closes = list(closes)
    highs = list(highs) if highs is not None else [c + 1.0 for c in closes]
    lows = list(lows) if lows is not None else [c - 1.0 for c in closes]
    opens = list(opens) if opens is not None else list(closes)
    return {"dates": list(dates), "closes": closes, "highs": highs, "lows": lows,
            "opens": opens, "volumes": [1000.0] * len(dates)}


def kinds(path):
    return [step["kind"] for step in path]


def precedence_state(path_kinds):
    for kind in B.EP_FT_STATE_PRECEDENCE:
        if kind in path_kinds:
            return kind
    return "first_response"


def event(sym, filing_day, timing, event_id=None, cause="earnings", reaction_session=None,
          state="price_confirmed"):
    return {
        "eventId": event_id or f"EP:{sym}:{filing_day if filing_day else 'na'}:1",
        "symbol": sym, "name": f"{sym} Ltd", "cause": cause,
        "catalyst": {"filingDay": filing_day.isoformat() if isinstance(filing_day, dt.date) else filing_day,
                     "timing": timing, "quarterLabel": "Q12027"},
        "reaction": {"measured": True, "session": reaction_session},
        "state": state,
    }


# ---------------------------------------------------------------------------
# 1 · chronological walk: follow-through -> pullback -> constructive reset
# ---------------------------------------------------------------------------
def test_chronological_followthrough():
    s = series(DAYS[:10],
               closes=[97, 99, 100, 101, 105, 104, 100.2, 99.8, 101.5, 103],
               highs=[98, 100, 101, 102, 106, 105, 101, 100.5, 102, 104],
               lows=[96, 98, 99, 100, 104, 103, 99.5, 99, 100.5, 102])
    w = B.ep_ft_walk(s, 2)
    check(w["status"] == "ok", "walk ok (follow-through fixture)")
    check(w["levels"] == {"edLow": 99.0, "edHigh": 101.0, "range": 2.0, "holdLine": 100.4},
          "levels from the release candle: holdLine = edLow + 0.70 * range")
    check(kinds(w["path"]) == ["first_response", "follow_through", "pullback", "constructive_reset"],
          f"path kinds in order: {kinds(w['path'])}")
    sessions = [step["session"] for step in w["path"]]
    check(sessions == sorted(sessions) and len(set(sessions)) == len(sessions),
          "path sessions strictly increasing")
    rels = [step["sessionsSinceRelease"] for step in w["path"]]
    check(rels == sorted(rels) and len(set(rels)) == len(rels), "sessionsSinceRelease strictly increasing")
    check(w["state"] == "constructive_reset", "state = highest-precedence observation (reset over pullback)")
    check(w["path"][1]["session"] == DAYS[3].isoformat(), "follow-through on the first new-high session")
    check(w["path"][2]["session"] == DAYS[6].isoformat(), "pullback on the first close below the line")
    check(w["path"][3]["session"] == DAYS[8].isoformat(), "reset on the first close back at/above the line")
    check(w["path"][3]["evidence"]["pullbackSession"] == DAYS[6].isoformat(),
          "reset evidence names the pullback session")
    check(w["responseTiming"] == "immediate", "release-day up close = immediate response")
    check(all(step["kind"] != "delayed_response" for step in w["path"]), "no delayed response when day zero closed up")
    check(len(kinds(w["path"])) == len(set(kinds(w["path"]))), "each transition kind observed at most once")


# ---------------------------------------------------------------------------
# 2 · severe failure is terminal for the v1.0 ladder; failure + reset retained
# ---------------------------------------------------------------------------
def test_severe_failure_and_history():
    s = series(DAYS[:9],
               closes=[98, 100, 101, 98.5, 97.8, 96.9, 97.5, 99.5, 100.6],
               highs=[99, 101, 102, 99, 98.5, 97.5, 98.5, 100, 101.5],
               lows=[97, 99, 100, 98, 97, 96, 97, 99, 100])
    w = B.ep_ft_walk(s, 1)
    check(kinds(w["path"]) == ["first_response", "follow_through", "severe_failure"],
          f"severe failure path: {kinds(w['path'])}")
    check(w["state"] == "severe_failure", "state = severe failure")
    failure = w["path"][2]
    check(failure["session"] == DAYS[3].isoformat() and failure["evidence"]["close"] < failure["evidence"]["edLow"],
          "severe failure fires on the first close strictly below edLow")
    check(all(step["kind"] != "pullback" for step in w["path"][3:]), "no pullback after severe failure")
    check(all(step["kind"] != "constructive_reset" for step in w["path"]),
          "no constructive reset after a structural break (v1.0 ladder)")
    check(kinds(w["path"])[:2] == ["first_response", "follow_through"],
          "previous events retained in the path after the later failure")


# ---------------------------------------------------------------------------
# 3 · delayed response (day zero did not close up; fires only while structure holds)
# ---------------------------------------------------------------------------
def test_delayed_response():
    s = series(DAYS[:6],
               closes=[100, 99, 99.2, 99.6, 99.4, 99.5],
               highs=[100.2, 99.5, 99.3, 99.4, 99.45, 99.5],
               lows=[99.5, 98.5, 98.6, 99.0, 99.1, 99.2])
    w = B.ep_ft_walk(s, 1)
    check("delayed_response" in kinds(w["path"]), "delayed response fires when day zero closed down")
    step = next(x for x in w["path"] if x["kind"] == "delayed_response")
    check(step["session"] == DAYS[2].isoformat(), "delayed response on the first later up close")
    check(step["evidence"]["close"] > step["evidence"]["previousClose"], "delayed response evidence: close > previous close")
    check(w["responseTiming"] == "delayed", "responseTiming = delayed")
    check(w["state"] == "delayed_response", "state = delayed response when nothing else fired")
    # a breakdown day is not a delayed response
    s2 = series(DAYS[:6],
                closes=[100, 99, 97.5, 98.0],
                highs=[100.2, 99.5, 98.0, 98.5],
                lows=[99.5, 98.5, 96.5, 97.0])
    w2 = B.ep_ft_walk(s2, 1)
    check("delayed_response" not in kinds(w2["path"]), "no delayed response once the episode low broke")
    check(w2["responseTiming"] == "not_yet", "responseTiming stays not_yet when the structure broke first")
    # equality: close == previous close is not an up close
    s3 = series(DAYS[:5],
                closes=[100, 99, 99.0, 99.3],
                highs=[100.2, 99.5, 99.2, 99.4],
                lows=[99.5, 98.5, 98.6, 98.8])
    w3 = B.ep_ft_walk(s3, 1)
    check("delayed_response" not in kinds(w3["path"][:2]), "close equal to previous close is not an up close")


# ---------------------------------------------------------------------------
# 3b · same-session co-occurrence: structural transition + delayed response
# ---------------------------------------------------------------------------
def test_same_session_cooccurrence():
    # day zero closes down; the first later up close also prints a new episode high
    s = series(DAYS[:5],
               closes=[100, 99, 100.5, 100.8, 100.9],
               highs=[100.2, 99.5, 101, 101.1, 101.2],
               lows=[99.5, 98.5, 99.8, 100, 100.1])
    w = B.ep_ft_walk(s, 1)
    ks = kinds(w["path"])
    check(ks == ["first_response", "follow_through", "delayed_response"],
          f"same-session pair recorded once, structural first: {ks}")
    pair = w["path"][1:]
    check(pair[0]["session"] == pair[1]["session"], "the pair shares one session")
    check(pair[0]["kind"] != "delayed_response", "the delayed note is always recorded last")
    ev = event("COOC", DAYS[1], "Pre")
    reg = B.build_ep_followthrough([ev], {"COOC": s}, DAYS[:5], 4, DAYS[4])
    check(reg["status"] == "ok" and reg["counts"]["episodes"] == 1,
          "register accepts the same-session pair (chronology check passes)")
    check(reg["episodes"][0]["state"] == "follow_through", "state ladder over the co-occurring pair")


# ---------------------------------------------------------------------------
# 4 · equality fixtures
# ---------------------------------------------------------------------------
def test_equality():
    # close exactly at the hold line holds; close exactly at edLow still holds
    s = series(DAYS[:6],
               closes=[99, 100, 100.4, 99.0, 99.6, 100.5],
               highs=[100, 101, 100.9, 99.5, 100, 101],
               lows=[98, 99, 99.5, 98.7, 99, 100])
    w = B.ep_ft_walk(s, 1)
    check(kinds(w["path"])[:2] == ["first_response", "pullback"],
          f"close at the line holds; equality at edLow is a pullback not a failure: {kinds(w['path'])}")
    pull = w["path"][1]
    check(pull["session"] == DAYS[3].isoformat(), "pullback fires at the equality-at-edLow session")
    check(pull["evidence"]["stillAboveEdLow"] is True, "equality at edLow still holds the low")
    check("severe_failure" not in kinds(w["path"]), "no severe failure at equality")
    # high exactly at the prior episode high is not a new high
    s2 = series(DAYS[:5],
                closes=[99, 100, 101.5, 101.6, 101.7],
                highs=[100, 101, 101.0, 101.01, 101.02],
                lows=[98, 99, 100.5, 100.6, 100.7])
    w2 = B.ep_ft_walk(s2, 1)
    step = next((x for x in w2["path"] if x["kind"] == "follow_through"), None)
    check(step is not None and step["session"] == DAYS[3].isoformat(),
          "high equal to the prior episode high is not a new high; the next strict high is")


# ---------------------------------------------------------------------------
# 5 · gaps: an untraded session is exposed, never bridged
# ---------------------------------------------------------------------------
def test_gaps():
    own_dates = [d for i, d in enumerate(DAYS[:9]) if i not in (4, 5)]
    s = series(own_dates,
               closes=[99, 100, 101, 105, 104, 102, 103],
               highs=[100, 101, 102, 106, 105, 103, 104],
               lows=[98, 99, 100, 104, 103, 101, 102])
    w = B.ep_ft_walk(s, 1)
    check(w["status"] == "ok", "walk spans a series with untraded sessions")
    path_sessions = [step["session"] for step in w["path"]]
    check(DAYS[4].isoformat() not in path_sessions and DAYS[5].isoformat() not in path_sessions,
          "no transition on an untraded session date")
    check(path_sessions == sorted(path_sessions), "sessions stay chronological across the gap")
    # register-level gap exposure
    ev = event("GAPA", DAYS[1], "After")
    reg = B.build_ep_followthrough([ev], {"GAPA": s}, DAYS[:9], 8, DAYS[8])
    ep = reg["episodes"][0]
    check(ep["untradedSessions"] == 2, "untraded sessions counted (2)")
    check(ep["untradedDates"] == [DAYS[4].isoformat(), DAYS[5].isoformat()],
          "untraded dates exposed verbatim")
    check(any("never bridged" in note for note in ep["notEvaluated"]),
          "gap note present in notEvaluated")


# ---------------------------------------------------------------------------
# 6 · release alignment + missing release / history
# ---------------------------------------------------------------------------
def test_alignment_and_missing_release():
    # After on a traded day -> next session; Pre/During -> same day; Holiday -> next session
    own = DAYS[:8]
    s = series(own, closes=[100 + i for i in range(8)])
    r_after = B.ep_ft_release_index(own, DAYS[2], "After")
    check(r_after and r_after["index"] == 3 and r_after["alignment"] == "after-close-next-session",
          "After on a traded day aligns to the next session")
    r_pre = B.ep_ft_release_index(own, DAYS[2], "Pre")
    check(r_pre and r_pre["index"] == 2, "Pre aligns to the filing day")
    r_during = B.ep_ft_release_index(own, DAYS[2], "During")
    check(r_during and r_during["index"] == 2 and "same-day" in (r_during["note"] or ""),
          "During aligns to the filing day with the same-day-order note")
    r_holiday = B.ep_ft_release_index(own, DAYS[3], "Holiday")
    check(r_holiday and r_holiday["index"] == 3 and r_holiday["alignment"] == "holiday-next-session",
          "Holiday aligns to the first session on/after the filing day")
    # filing on a non-traded day (Saturday 2026-09-05) with After -> first session on/after
    r_after_nt = B.ep_ft_release_index(own, dt.date(2026, 9, 5), "After")
    check(r_after_nt and r_after_nt["index"] == 4
          and r_after_nt["alignment"] == "after-close-filing-day-not-traded",
          "After on a non-traded filing day aligns to the first session on/after it")
    # unknown timing
    r_unknown = B.ep_ft_release_index(own, DAYS[2], None)
    check(r_unknown and r_unknown["index"] == 2 and r_unknown["timingKnown"] is False
          and "cannot be established" in (r_unknown["note"] or ""),
          "missing timing -> timing-unknown alignment with the same-day note")
    r_weird = B.ep_ft_release_index(own, DAYS[2], "Weird")
    check(r_weird and r_weird["alignment"] == "timing-unknown", "unrecognized timing -> timing-unknown")
    # After on the last loaded session -> unmeasured (nothing to measure yet)
    r_last = B.ep_ft_release_index(own, own[-1], "After")
    check(r_last is None, "After on the last loaded session has no measurable release")
    ev_last = event("LASTA", own[-1], "After")
    reg = B.build_ep_followthrough([ev_last], {"LASTA": s}, own, len(own) - 1, own[-1])
    check(reg["counts"]["unmeasured"] == 1 and reg["unmeasured"][0]["state"] == "candidate",
          "after-close-on-last-session record kept as candidate (unmeasured)")
    check("after the last loaded session" in reg["unmeasured"][0]["reason"],
          "unmeasured reason names the after-close/last-session fact")
    # no series -> unmeasured
    ev_ns = event("NOSER", DAYS[1], "Pre")
    reg2 = B.build_ep_followthrough([ev_ns], {}, own, 7, own[-1])
    check(reg2["counts"]["unmeasured"] == 1 and "no admitted price series" in reg2["unmeasured"][0]["reason"],
          "no series -> unmeasured with reason")
    # non-earnings surge session
    evx = event("SURG", None, None, event_id="EPX:SURG:2026-09-03", cause="non-earnings",
                reaction_session=DAYS[2].isoformat())
    reg3 = B.build_ep_followthrough([evx], {"SURG": s}, own, 7, own[-1])
    epx = reg3["episodes"][0]
    check(epx["release"]["alignment"] == "measured-surge-session"
          and epx["release"]["releaseSession"] == DAYS[2].isoformat(),
          "non-earnings surge aligns to its measured surge session")
    check(epx["release"]["timingKnown"] is False, "surge has no release timing (timingKnown False)")
    check(any("no filing release time" in note for note in epx["notEvaluated"]),
          "surge notEvaluated note present")
    # missing release timing on an earnings record (delayed-EP shape)
    evd = event("DELY", DAYS[2], None, event_id="EPD:DELY:2026-09-03")
    reg4 = B.build_ep_followthrough([evd], {"DELY": s}, own, 7, own[-1])
    epd = reg4["episodes"][0]
    check(epd["release"]["alignment"] == "timing-unknown" and epd["release"]["timingKnown"] is False,
          "delayed-EP record -> timing-unknown alignment")
    check(any("release timing unknown" in note for note in epd["notEvaluated"]),
          "timing-unknown note present in notEvaluated")
    # missing candle values inside a session -> skipped, never a transition
    s_skip = series(DAYS[:6], closes=[99, 100, None, 101, 102, 103],
                    highs=[100, 101, None, 102, 103, 104], lows=[98, 99, None, 100, 101, 102])
    w_skip = B.ep_ft_walk(s_skip, 1)
    check(w_skip["skippedCandles"] == [DAYS[2].isoformat()], "unusable candle value recorded as skipped")
    check(DAYS[2].isoformat() not in [step["session"] for step in w_skip["path"]],
          "no transition on a skipped session")


# ---------------------------------------------------------------------------
# 7 · future-suffix immutability: appending future candles never rewrites a decision
# ---------------------------------------------------------------------------
def test_future_suffix_immutability():
    base_dates = DAYS[:10]
    closes = [99, 100, 101, 105, 104, 100.2, 99.8, 101.5, 103, 102]
    highs = [100, 101, 102, 106, 105, 101, 100.5, 102, 104, 103]
    lows = [98, 99, 100, 104, 103, 99.5, 99, 100.5, 102, 101]
    s_full = series(base_dates, closes, highs, lows)
    cutoff = 6
    at_cut = B.ep_ft_walk(s_full, 1, upto_idx=cutoff)
    full = B.ep_ft_walk(s_full, 1)
    cutoff_session = base_dates[cutoff].isoformat()
    prefix = [step for step in full["path"] if step["session"] <= cutoff_session]
    check(at_cut["path"] == prefix, "walk(upto=T) equals the full walk's prefix at T")
    check(at_cut["state"] == precedence_state(kinds(prefix)),
          "state at T equals the independent precedence over the T-prefix")
    check(at_cut["lastEvaluatedSession"] == cutoff_session, "lastEvaluatedSession is T")
    # appending future candles (a crash, a new high - anything) cannot move T
    s_appended = series(base_dates + DAYS[10:13], closes + [80, 79, 81],
                        highs + [81, 80, 82], lows + [79, 78, 80])
    at_cut_again = B.ep_ft_walk(s_appended, 1, upto_idx=cutoff)
    check(json.dumps(at_cut, sort_keys=True) == json.dumps(at_cut_again, sort_keys=True),
          "identical output for T after appending future candles (byte-level)")
    full_after = B.ep_ft_walk(s_appended, 1)
    check(full_after["path"][:len(prefix)] == prefix, "the T-prefix is unchanged in the extended full walk")
    check("severe_failure" in kinds(full_after["path"][len(prefix):]),
          "the appended crash appears only after T (never in the earlier decision)")
    # register-level: the same series truncated vs full at the walk boundary
    ev = event("FUTR", DAYS[1], "After")
    short_series = series(base_dates[:cutoff + 1], closes[:cutoff + 1], highs[:cutoff + 1], lows[:cutoff + 1])
    reg_short = B.build_ep_followthrough([ev], {"FUTR": short_series}, base_dates[:cutoff + 1], cutoff, base_dates[cutoff])
    reg_full = B.build_ep_followthrough([ev], {"FUTR": s_full}, base_dates, len(base_dates) - 1, base_dates[-1])
    short_ep = reg_short["episodes"][0]
    full_ep = reg_full["episodes"][0]
    check(short_ep["path"] == full_ep["path"][:len(short_ep["path"])],
          "register walk is a prefix of the extended register walk")
    check(short_ep["state"] == precedence_state(kinds(short_ep["path"])),
          "register state derives from the short path only (independent precedence)")
    check(full_ep["state"] == "severe_failure",
          "the appended crash is visible only in the extended register state")


# ---------------------------------------------------------------------------
# 8 · count partition + distinct entry/episode labels
# ---------------------------------------------------------------------------
def fixture_register():
    """A labeled fixture register spanning every state and the unmeasured class."""
    s_ft = series(DAYS[:10],
                  closes=[97, 99, 100, 101, 105, 104, 100.2, 99.8, 101.5, 103],
                  highs=[98, 100, 101, 102, 106, 105, 101, 100.5, 102, 104],
                  lows=[96, 98, 99, 100, 104, 103, 99.5, 99, 100.5, 102])
    s_fail = series(DAYS[:9],
                    closes=[98, 100, 101, 98.5, 97.8, 96.9, 97.5, 99.5, 100.6],
                    highs=[99, 101, 102, 99, 98.5, 97.5, 98.5, 100, 101.5],
                    lows=[97, 99, 100, 98, 97, 96, 97, 99, 100])
    s_delay = series(DAYS[:6],
                     closes=[100, 99, 99.2, 99.6, 99.4, 99.5],
                     highs=[100.2, 99.5, 99.3, 99.4, 99.45, 99.5],
                     lows=[99.5, 98.5, 98.6, 99.0, 99.1, 99.2])
    s_flat = series(DAYS[:6],
                    closes=[99, 100, 100.5, 100.6, 100.7, 100.8],
                    highs=[100, 101, 100.9, 100.95, 100.97, 100.99],
                    lows=[98, 99, 99.8, 99.9, 99.95, 99.97])
    s_pull = series(DAYS[:5],
                    closes=[99, 100, 100.2, 99.9, 99.8],
                    highs=[100, 101, 100.3, 100.0, 99.9],
                    lows=[98, 99, 99.5, 99.2, 99.1])
    s_golf = series(DAYS[:12],
                    closes=[99 + 0.05 * i for i in range(12)],
                    highs=[100 + 0.05 * i for i in range(12)],
                    lows=[98 + 0.05 * i for i in range(12)])
    s_juli = series(DAYS[:5],
                    closes=[99, 100, 102, 102.5, 102.4],
                    highs=[100, 101, 103, 102.8, 102.7],
                    lows=[98, 99, 101, 101.5, 101.4])
    events = [
        event("ALFA", DAYS[1], "After", event_id="EP:ALFA:2026-09-02:1"),      # follow->pull->reset
        event("BRAV", DAYS[1], "After", event_id="EP:BRAV:2026-09-02:1"),      # severe failure
        event("CHAR", DAYS[1], "Pre", event_id="EP:CHAR:2026-09-02:1"),        # delayed response
        event("DLTA", DAYS[1], "Pre", event_id="EP:DLTA:2026-09-02:1"),        # first_response only
        event("ECHO", DAYS[1], "After", event_id="EP:ECHO:2026-09-02:1", state="candidate",
              reaction_session=None),                                          # unmeasured candidate
        event("FOXT", DAYS[13], "After", event_id="EP:FOXT:2026-09-18:1"),     # after-close, no next session
        event("GOLF", DAYS[1], "After", event_id="EP:GOLF:2026-09-02:1"),      # second filing -> repeated
        event("GOLF", DAYS[6], "After", event_id="EP:GOLF:2026-09-09:1"),
        event("HOTL", DAYS[1], "Pre", event_id="EP:HOTL:2026-09-02:1"),        # pullback state
        event("JULI", DAYS[1], "Pre", event_id="EP:JULI:2026-09-02:1"),        # follow-through state
    ]
    data = {"ALFA": s_ft, "BRAV": s_fail, "CHAR": s_delay, "DLTA": s_flat,
            "GOLF": s_golf, "FOXT": s_flat, "HOTL": s_pull, "JULI": s_juli}
    return events, data


def test_counts_and_labels():
    events, data = fixture_register()
    reg = B.build_ep_followthrough(events, data, DAYS, len(DAYS) - 1, DAYS[-1])
    counts = reg["counts"]
    check(counts["records"] == len(events), "records == fixture events")
    check(counts["episodes"] + counts["unmeasured"] == counts["records"], "episodes + unmeasured partition")
    check(sum(counts["states"].values()) == counts["records"], "state partition sums to records")
    check(sum(counts["entryOutcomes"].values()) == counts["records"], "entry partition sums to records")
    check(counts["repeated"] + counts["firstEpisodes"] == counts["records"], "repeated partition sums")
    check(sum(counts["responseTiming"].values()) == counts["episodes"], "response-timing partition sums to episodes")
    check(sum(counts["transitionsByKind"].values()) == counts["pathEntries"], "kind counts sum to path entries")
    recomputed_path_entries = sum(len(ep["path"]) for ep in reg["episodes"])
    check(recomputed_path_entries == counts["pathEntries"], "path entries recomputed equal declared")
    # distinct label spaces: entry vs episode
    entry_labels = {ep["entryOutcome"]["label"] for ep in reg["episodes"]}
    episode_labels = {ep["episodeOutcome"]["label"] for ep in reg["episodes"]}
    check(entry_labels == {"not_evaluated"}, f"entry label space = not_evaluated: {entry_labels}")
    check(episode_labels <= set(counts["states"]), "episode labels within the declared state space")
    check(not (entry_labels & episode_labels), "entry and episode label spaces are disjoint")
    check(all(ep["entryOutcome"]["label"] == "not_evaluated" for ep in reg["episodes"])
          and all(u["entryOutcome"]["label"] == "not_evaluated" for u in reg["unmeasured"]),
          "every record (episode and unmeasured) carries exactly one entry outcome, not evaluated")
    check(all(u["episodeOutcome"]["label"] == "candidate" and u["episodeOutcome"]["label"] == u["state"]
              for u in reg["unmeasured"]),
          "unmeasured records carry an explicit candidate episode label")
    check(all(ep["episodeOutcome"]["label"] == ep["state"] for ep in reg["episodes"]),
          "episodeOutcome.label equals state for every episode")
    check(all("stop-out" not in json.dumps(ep["episodeOutcome"]) for ep in reg["episodes"]),
          "no stop-out language in episode outcomes (entry/episode never collapsed)")
    # states actually spanned by the fixture (every state observed at least once)
    check(all(counts["states"][name] > 0 for name in
              ["first_response", "follow_through", "pullback", "constructive_reset",
               "severe_failure", "delayed_response", "candidate"]),
          f"fixture observes every state: {counts['states']}")
    check(counts["states"]["candidate"] == counts["unmeasured"], "candidate count == unmeasured count")
    check(reg["checks"] == {"countPartition": True, "entryEpisodeLabelsDistinct": True,
                            "pathsChronological": True}, "payload checks block all true")
    check(counts["pathEntries"] == sum(len(ep["path"]) for ep in reg["episodes"])
          and all(len(ep["path"]) == len(set(kinds(ep["path"]))) for ep in reg["episodes"]),
          "every path keeps one observation per kind")
    return reg


# ---------------------------------------------------------------------------
# 9 · repeated episode: later links back; earlier record never rewritten
# ---------------------------------------------------------------------------
def test_repeated_episode():
    events, data = fixture_register()
    reg = B.build_ep_followthrough(events, data, DAYS, len(DAYS) - 1, DAYS[-1])
    golf = [ep for ep in reg["episodes"] if ep["symbol"] == "GOLF"]
    check(len(golf) == 2, "two GOLF episodes kept separate")
    check(golf[0]["repeatedEpisode"] is None, "first GOLF episode is not marked repeated")
    check(golf[1]["repeatedEpisode"] is not None
          and golf[1]["repeatedEpisode"]["priorEventId"] == golf[0]["eventId"],
          "second GOLF episode links back to the first")
    check(golf[0]["eventId"] != golf[1]["eventId"], "separate event IDs kept")
    # building with only the first filing yields an identical first-episode record
    only_first = [e for e in events if e["eventId"] == golf[0]["eventId"]]
    reg1 = B.build_ep_followthrough(only_first, data, DAYS, len(DAYS) - 1, DAYS[-1])
    check(json.dumps(reg1["episodes"][0], sort_keys=True) == json.dumps(golf[0], sort_keys=True),
          "adding the later filing never rewrites the earlier episode record")


# ---------------------------------------------------------------------------
# 10 · determinism
# ---------------------------------------------------------------------------
def test_determinism():
    events, data = fixture_register()
    a = B.build_ep_followthrough(events, data, DAYS, len(DAYS) - 1, DAYS[-1])
    b = B.build_ep_followthrough(events, data, DAYS, len(DAYS) - 1, DAYS[-1])
    check(json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True), "two runs are byte-identical")


# ---------------------------------------------------------------------------
# 11 · frozen real inputs + rulebook shape
# ---------------------------------------------------------------------------
def test_real_inputs():
    import hashlib

    def sha256(path):
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
        return digest.hexdigest()

    bhav = ROOT / ".." / "data" / "bhavcopy" / "sec_bhavdata_full_02102026.csv"
    check(bhav.is_file() and sha256(bhav).upper() == "A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336",
          "frozen bhavcopy sha matches (A59EF1A6...)")
    raw = ROOT / "indicators" / "90_reference" / "EP.json"
    check(raw.is_file() and sha256(raw) == B.EP_RAW_REF_SHA256, "frozen raw reference sha matches")
    extract = ROOT / "design" / "data" / "ep_reference_extract.json"
    check(extract.is_file() and sha256(extract) == B.EP_EXTRACT_SHA256, "frozen S-54 extraction sha matches")
    feed = ROOT / "design" / "data" / "ep_earnings.jsonl"
    check(feed.is_file() and sha256(feed) == "7e142433210296ad3bc2d1cdd39431a25244860beeb4d25ecb557f92b723345f",
          "frozen earnings feed sha matches (7e142433...)")
    timings = set()
    multi = {}
    rows = 0
    with feed.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            rows += 1
            timings.add(row.get("timing"))
            sym = str(row.get("symbol") or "")
            multi[sym] = multi.get(sym, 0) + 1
    check(timings <= {"After", "During", "Pre", "Holiday", None},
          f"feed timings inside the known set: {sorted(str(t) for t in timings)}")
    check(rows == 1985, "feed row count 1985")
    check(sum(1 for v in multi.values() if v > 1) == 15, "15 multi-filing symbols in the real feed")
    rules = B.ep_ft_rulebook()
    check(rules["rulesVersion"] == "ep-followthrough-v1.0", "rulebook version frozen")
    names = [r["name"] for r in rules["states"]]
    check(names == ["candidate", "first_response", "delayed_response", "follow_through",
                    "pullback", "constructive_reset", "severe_failure", "repeated_episode"],
          "rulebook covers the eight required states")
    check(all(r["definition"] for r in rules["states"]), "every state carries an observable definition")


def main():
    test_chronological_followthrough()
    test_severe_failure_and_history()
    test_delayed_response()
    test_same_session_cooccurrence()
    test_equality()
    test_gaps()
    test_alignment_and_missing_release()
    test_future_suffix_immutability()
    test_counts_and_labels()
    test_repeated_episode()
    test_determinism()
    test_real_inputs()
    print()
    if FAILURES:
        print(f"RESULT: FAIL ({len(FAILURES)} check(s))")
        for label in FAILURES:
            print("  FAILED:", label)
        return 1
    print("RESULT: ALL PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
