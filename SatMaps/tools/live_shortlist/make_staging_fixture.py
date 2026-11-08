#!/usr/bin/env python3
"""S-32 staging fixture injector: splices a REAL module-computed LIVE_SHORTLIST doc
into a copy of the staging artifact. Staging evidence only — never touches canonical files.

Usage: py -3.14 tools/live_shortlist/make_staging_fixture.py <staging.html> <out.html>
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import adapter  # noqa: E402
import analytics  # noqa: E402
import states  # noqa: E402

RECEIVED = "2026-10-02T22:00:00+05:30"
FROZEN_SESSION = "2026-10-01"
OBSERVATION_SESSION = "2026-10-02"


def build_replay_document(cfg: dict, observations: list, eod_rows: list) -> dict:
    """Keep the EOD snapshot date separate from the later observation date."""
    doc = adapter.build_document(cfg, observations, eod_rows, generated_at=RECEIVED)
    doc["frozen"] = adapter.freeze_shortlist(eod_rows, source_session=FROZEN_SESSION)
    return doc


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    src_path, out_path = sys.argv[1], sys.argv[2]

    with open(os.path.join(HERE, "fixtures", "observation_sample.json"), encoding="utf-8") as f:
        raw_rows = json.load(f)
    with open(os.path.join(HERE, "fixtures", "eod_payload_snippet.json"), encoding="utf-8") as f:
        eod_rows = json.load(f)

    universe = {(r["symbol"], r["series"]) for r in eod_rows} | {("INDORAMA", "EQ")}
    # universe validation is exercised in test_adapter.py, not here.
    observations = [adapter.normalize_observation(r, provider="fixture-replay", received_at=RECEIVED,
                                                  session=OBSERVATION_SESSION, universe=universe) for r in raw_rows]
    frozen = adapter.freeze_shortlist(eod_rows, source_session=FROZEN_SESSION)

    cfg = adapter.load_config()
    cfg["source"] = {"provider": "fixture-replay", "transport": "replay", "delay_seconds": 900,
                     "admissibility": "research_only", "session": OBSERVATION_SESSION,
                     "provenance": {"label": "staging-fixture", "token": "REDACT-ME",
                                    "url": "https://example.invalid/quote?key=REDACT-ME"}}
    doc = build_replay_document(cfg, observations, eod_rows)

    stream = [o for o in observations if o["symbol"] == "KABRAEXTRU"]
    plan = next((f for f in frozen if f["symbol"] == "KABRAEXTRU"), {})
    events = states.evaluate(stream, plan, observation_session="2026-10-02",
                             session_status="open", max_age_seconds=86400,
                             replay_clock="2026-10-02T15:30:00+05:30")["events"]
    event_scope = {"symbol": plan.get("symbol"), "series": plan.get("series"),
                   "plan_version": plan.get("plan_version"), "session": "2026-10-02"}
    scoped_events = [dict(event, **event_scope) for event in events]
    scoped_observations = [dict(row, **event_scope) for row in stream]
    doc["analytics"] = {
        "health": analytics.shortlist_health(frozen, observations, observation_session="2026-10-02",
                                             adr_by_symbol={"KABRAEXTRU": 6.0}),
        "lifecycle": analytics.breakout_lifecycle(scoped_events),
        "giveback": analytics.giveback(stream, monitoring_start_ts="2026-10-02T15:28:00+05:30",
                                        observation_session="2026-10-02"),
        "peers": analytics.peer_confirmation(["KABRAEXTRU", "TBZ"], {"KABRAEXTRU": stream, "TBZ": [o for o in observations if o["symbol"] == "TBZ"]},
                                              monitoring_start_ts="2026-10-02T15:28:00+05:30",
                                              observation_session="2026-10-02"),
        "volume": analytics.volume_pulse(stream, observation_session="2026-10-02"),
        "alerts": analytics.alert_review(scoped_events, source_delay_seconds=900,
                                          observations=scoped_observations),
    }

    html = open(src_path, encoding="utf-8").read()
    inject = "<script>window.LIVE_SHORTLIST = " + json.dumps(doc, ensure_ascii=False) + ";</script>\n</body>"
    assert "</body>" in html, "no </body> in staging artifact"
    html = html.replace("</body>", inject, 1)
    open(out_path, "w", encoding="utf-8", newline="").write(html)
    print("injected ->", out_path, "| bytes:", len(html), "| symbols:", len(doc["observations"]))
    print("source admissibility:", doc["source"]["admissibility"], "| delay:", doc["source"]["delay_seconds"])
    print("provenance keys (redacted):", sorted(doc["source"]["provenance"].keys()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
