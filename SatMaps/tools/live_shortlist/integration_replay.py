#!/usr/bin/env python3
"""S-34 integration replay: wires adapter -> states -> analytics -> delivery (dry-run)
over the LABELED replay fixtures, end to end, and writes the integration evidence under
views/audit/s34/. No live provider, no invented market data, no canonical writes.

Usage: py -3.14 tools/live_shortlist/integration_replay.py [outdir]
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import adapter  # noqa: E402
import analytics  # noqa: E402
import delivery  # noqa: E402
import states  # noqa: E402

RECEIVED = "2026-10-02T22:00:00+05:30"
FROZEN_SESSION = "2026-10-01"
OBS_SESSION = "2026-10-02"
REPLAY_CLOCK = "2026-10-02T15:45:00+05:30"
MAX_AGE = 86400  # harness-explicit staleness budget for replay (documented, not a live default)


def sha256_file(path):
    if not os.path.exists(path):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def run(outdir=None):
    outdir = outdir or os.path.join(REPO, "views", "audit", "s34")
    os.makedirs(outdir, exist_ok=True)
    for f in ("events.jsonl", "outbox.jsonl", "delivery_state.json"):
        p = os.path.join(outdir, f)
        if os.path.exists(p):
            os.remove(p)

    cfg = adapter.load_config(os.path.join(HERE, "config.json"))
    # Harness age budget: the replay spans ~17 minutes of market time; production default (900 s) stays unchanged in config.json.
    cfg.setdefault("delivery", {})["max_age_seconds"] = 3600
    obs_raw = json.load(open(os.path.join(HERE, "fixtures", "observation_sample.json"), encoding="utf-8"))
    eod = json.load(open(os.path.join(HERE, "fixtures", "eod_payload_snippet.json"), encoding="utf-8"))

    normalized = [adapter.normalize_observation(r, provider="fixture", received_at=RECEIVED, session=OBS_SESSION)
                  for r in obs_raw]
    frozen = adapter.freeze_shortlist(eod, source_session=FROZEN_SESSION)

    per_symbol = {}
    for sym in sorted({o.get("symbol") for o in normalized}):
        stream = [o for o in normalized if o.get("symbol") == sym]
        plan = next((dict(p) for p in eod if p.get("symbol") == sym), None)
        if plan is None:
            per_symbol[sym] = {"state": "NOT_EVALUATED", "why": "no frozen plan in fixture", "events": []}
            continue
        plan.update({"observation_session": OBS_SESSION, "session_status": "open"})
        r = states.evaluate(stream, plan, observation_session=OBS_SESSION, session_status="open",
                            max_age_seconds=MAX_AGE, replay_clock=REPLAY_CLOCK)
        per_symbol[sym] = {"state": r["state"], "events": r["events"], "suppressed": r["suppressed"]}

    all_events = [e for sym in per_symbol for e in per_symbol[sym]["events"]]

    # idempotence evidence: duplicate feed never doubles the ledger
    ledger = os.path.join(outdir, "events.jsonl")
    first_new = states.append_events(ledger, all_events)
    second_new = states.append_events(ledger, all_events)

    health = analytics.shortlist_health(frozen, normalized, observation_session=OBS_SESSION)
    review = analytics.alert_review(all_events, source_delay_seconds=None, observations=normalized)

    doc = adapter.build_document(cfg, normalized, eod, generated_at=RECEIVED)
    json.dump(doc, open(os.path.join(outdir, "live_shortlist_document.json"), "w", encoding="utf-8"),
              indent=1, ensure_ascii=False)

    # ---------------- notification layer (dry-run, labeled) ----------------
    clock_state = {"t": "2026-10-02T15:46:00+05:30"}  # replay-now: one minute after the last replay tick

    dlv = delivery.Delivery(cfg, transport=None,
                            state_path=os.path.join(outdir, "delivery_state.json"),
                            outbox_path=os.path.join(outdir, "outbox.jsonl"),
                            clock=lambda: delivery._parse_ts(clock_state["t"]), sleep=lambda s: None, dry_run=True)
    decisions = []
    for e in per_symbol.get("KABRAEXTRU", {}).get("events", []):
        ev = {"kind": e["kind"], "symbol": "KABRAEXTRU", "series": "EQ",
              "price": e.get("price"), "exchange_ts": e["ts"],
              "source": "replay fixture (S-30/31 modules)", "plan_version": "v1", "setup_version": "v1",
              "reason": e.get("reason", "replay observation")}
        decisions.append(dlv.submit(ev, observed={"ltp": e.get("price")}, plan={"plan_version": "v1", "setup_version": "v1"}))
    # LABELED construct for the invalidation path (notification-layer test only; NOT observed market data)
    inv = {"kind": "STOP_INVALIDATED", "symbol": "KABRAEXTRU", "series": "EQ", "price": 468.0,
           "exchange_ts": "2026-10-02T15:44:00+05:30",
           "source": "S-34 integration fixture (constructed for the notification-layer test; not observed data)",
           "plan_version": "v1", "setup_version": "v1", "reason": "constructed invalidation-path fixture"}
    decisions.append(dlv.submit(inv, observed={}, plan={"plan_version": "v1", "setup_version": "v1"}))
    flush = dlv.flush()
    summary = dlv.summary()

    report = {
        "node": "S-34",
        "outdir": outdir,
        "generated_at": RECEIVED,
        "replay_clock": REPLAY_CLOCK,
        "max_age_seconds_harness": MAX_AGE,
        "observation_count": len(normalized),
        "frozen_count": len(frozen),
        "per_symbol": per_symbol,
        "ledger": {"first_append_new": first_new, "second_append_new": second_new},
        "health_states": {r.get("symbol"): r.get("state") for r in health.get("rows", [])},
        "health": health,
        "alert_review_state": review.get("state"),
        "alert_review_counts": review.get("counts"),
        "document_schema": doc.get("schema"),
        "delivery": {"decisions": decisions, "flush": flush, "summary": summary},
    }
    json.dump(report, open(os.path.join(outdir, "integration_report.json"), "w", encoding="utf-8"),
              indent=1, ensure_ascii=False)

    receipt = []
    receipt.append("S-34 integration replay receipt - " + RECEIVED)
    receipt.append("observations %d | frozen plans %d | document schema %s" %
                   (len(normalized), len(frozen), doc.get("schema")))
    for sym, v in per_symbol.items():
        receipt.append("%-12s state=%-24s events=%d" % (sym, v["state"], len(v.get("events", []))))
    receipt.append("ledger: first append +%d, duplicate feed +%d (idempotent)" % (first_new, second_new))
    receipt.append("delivery decisions: " + ", ".join(d["decision"] for d in decisions))
    receipt.append("delivery flush: %s | summary: %s" % (flush, summary))
    receipt.append("NOTIFICATION NOTE: invalidation row was a LABELED construct for the delivery layer; ")
    receipt.append("the two KABRAEXTRU alerts are module-computed from the replay fixture.")
    text = "\n".join(receipt)
    open(os.path.join(outdir, "integration_receipt.txt"), "w", encoding="utf-8").write(text + "\n")
    print(text)
    return report


def main():
    run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
