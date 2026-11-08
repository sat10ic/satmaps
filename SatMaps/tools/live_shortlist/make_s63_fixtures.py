#!/usr/bin/env python3
"""S-63 fixture generator: builds labeled observation-store documents (satmaps.live_shortlist.v1)
for the observation-facet fixtures, REUSING the existing store code — tools/live_shortlist
adapter.py (normalization/freeze), states.py (S-31 deterministic events) and analytics.py
(S-32 analytics). No new feed, no network.

Outputs tools/live_shortlist/fixtures/s63_fixture_docs.json:
  { "symbol", "levels", "row", "payload_session",
    "scenarios": [ {id, now_iso, doc, expect:{state, kinds, slot_total, slot_filled,
                    slot_missing, longest_gap, first_above_index, witnessed_index,
                    crossing_blocked, age_seconds, stale, ribbon_current}, ... ] }

The expectations are computed independently in Python:
  - kinds/state: states.evaluate() (the REAL S-31 code) on the same stream;
  - slots: an independent re-implementation of the slot arithmetic;
  - ages: plain timestamp subtraction.

Usage: py -3.14 tools/live_shortlist/make_s63_fixtures.py <artifact.html> <out.json>
Staging evidence only — never touches canonical files.
Attribution-ID: attr-satmaps-s63-observation-facet-20261005-sub01
"""
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import adapter  # noqa: E402
import analytics  # noqa: E402
import states  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
BS = chr(92)
OBS_SESSION = "2026-10-02"
FROZEN_SESSION = "2026-10-01"
RECEIVED = "2026-10-02T15:35:00+05:30"


def payload(path):
    text = open(path, encoding="utf-8").read()
    marker = text.find("const DATA = window.DATA = ")
    start = text.find("{", marker if marker >= 0 else text.find("window.DATA = "))
    depth = 0
    instr = False
    esc = False
    end = -1
    for i in range(start, len(text)):
        ch = text[i]
        if instr:
            if esc:
                esc = False
            elif ch == BS:
                esc = True
            elif ch == '"':
                instr = False
        else:
            if ch == '"':
                instr = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
    return json.loads(text[start:end])


def pick_symbol(data):
    """Prefer OMAXE (probed 2026-10-05: the non-withheld focus-zone plan on this payload,
    so the TODAY stamp path is exercised), then MRPL; else the first focus-zone name with
    plan levels + an ATR unit."""
    cols = data["rows"]["cols"]
    by_sym = {r[cols.index("s")]: dict(zip(cols, r)) for r in data["rows"]["data"]}
    names = (data.get("fzZone") or {}).get("names") or []
    ordered = [n for n in ("OMAXE", "MRPL") if n in names] + [n for n in names if n not in ("OMAXE", "MRPL")]
    for n in ordered:
        r = by_sym.get(n)
        if not r:
            continue
        if isinstance(r.get("planPivot"), (int, float)) and isinstance(r.get("planStop"), (int, float)) \
                and isinstance(r.get("atrp20"), (int, float)) and r.get("px"):
            return n, r
    raise SystemExit("no focus-zone symbol with plan levels + ATR found")


def mk_obs(symbol, series, rows, universe, session=OBS_SESSION):
    out = []
    for raw in rows:
        row = dict(raw)
        row.setdefault("symbol", symbol)
        row.setdefault("series", series)
        ts0 = row.get("exchange_ts")
        received = RECEIVED
        if isinstance(ts0, str) and "+05:30" in ts0:
            # received/cached are recorded relative to the exchange time (+20 s / +46 s),
            # the same shapes the design preview shows on the three clocks.
            base = dt.datetime.fromisoformat(ts0)
            received = (base + dt.timedelta(seconds=20)).isoformat(timespec="seconds")
            row.setdefault("cache_updated_at", (base + dt.timedelta(seconds=46)).isoformat(timespec="seconds"))
        out.append(adapter.normalize_observation(row, provider="fixture-replay",
                                                 received_at=received, session=session,
                                                 universe=universe))
    return out


def ts(hhmm, sec=0):
    return "2026-10-02T%s:%02d+05:30" % (hhmm, sec)


def build_stream(ltps_by_slot, start="10:18", step_min=1):
    """slot index -> (hh:mm, ltp); None ltp = missing slot (no observation emitted)."""
    rows = []
    h0, m0 = [int(x) for x in start.split(":")]
    for slot, ltp in enumerate(ltps_by_slot):
        if ltp is None:
            continue
        total = h0 * 60 + m0 + slot * step_min
        hh, mm = divmod(total, 60)
        rows.append({"ltp": ltp, "exchange_ts": ts("%02d:%02d" % (hh, mm)),
                     "day_open": ltp, "day_high": ltp + 0.4, "day_low": ltp - 0.4,
                     "cum_volume": 100000 + slot * 1000, "value_unit": "INR",
                     "volume_unit": "shares", "price_unit": "INR"})
    return rows


def slot_expect(obs_list, floor=60):
    """Independent re-implementation of the expected-slot arithmetic (seconds)."""
    stamps = sorted(dt.datetime.fromisoformat(o["exchange_ts"]).timestamp() for o in obs_list)
    if not stamps:
        return {"total": 0, "filled": 0, "missing": 0, "longest": 0}
    first, last = stamps[0], stamps[-1]
    total = int(round((last - first) / floor)) + 1
    cells = []
    for i in range(total):
        start, end = first + i * floor, first + (i + 1) * floor
        cells.append(any(start - 1 <= s < end for s in stamps))
    filled = sum(1 for c in cells if c)
    best = run = 0
    for c in cells:
        run = 0 if c else run + 1
        best = max(best, run)
    return {"total": total, "filled": filled, "missing": total - filled, "longest": best}


def evaluate(symbol, frozen_rec, obs, session_status="open", clock="2026-10-02T15:35:00+05:30"):
    return states.evaluate([dict(o, symbol=symbol) for o in obs], frozen_rec,
                           observation_session=OBS_SESSION, session_status=session_status,
                           max_age_seconds=86400, replay_clock=clock)


def doc_for(symbol, series, trigger, invalidation, obs, *, transport="local-bridge",
            admissibility="research_only", delay=900, status=None, error=None,
            session_status="open", outbox=None, generated_at=RECEIVED):
    eod_rows = [{"symbol": symbol, "series": series, "setup_id": "TREND", "setup_version": "v1",
                 "plan_version": "v1", "trigger": trigger, "invalidation": invalidation}]
    cfg = adapter.load_config()
    cfg["source"] = {"provider": "fixture-replay", "transport": transport, "delay_seconds": delay,
                     "admissibility": admissibility, "session": OBS_SESSION,
                     "provenance": {"label": "s63-fixture", "token": "REDACT-ME"}}
    if status:
        cfg["source"]["status"] = status
    if error:
        cfg["source"]["error"] = error
    if session_status:
        cfg["source"]["session_status"] = session_status
    doc = adapter.build_document(cfg, obs, eod_rows, generated_at=generated_at)
    doc["frozen"] = adapter.freeze_shortlist(eod_rows, source_session=FROZEN_SESSION)
    # Additive STAGING-FIXTURE fields (the adapter's public_source copies only the
    # contract keys): the facet reads them when present and never invents them.
    if status:
        doc["source"]["status"] = status
    if error:
        doc["source"]["error"] = error
    if session_status:
        doc["source"]["session_status"] = session_status
    if outbox is not None:
        doc["outbox"] = outbox
    return doc


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    artifact, out_path = sys.argv[1], sys.argv[2]
    data = payload(artifact)
    symbol, row = pick_symbol(data)
    series = row.get("series") or "EQ"
    trigger = float(row["planPivot"])
    invalidation = float(row["planStop"])
    atrp20 = float(row["atrp20"])
    px = float(row["px"])
    universe = {(symbol, series)}
    frozen_rec = {"symbol": symbol, "series": series, "setup_id": "TREND", "setup_version": "v1",
                  "plan_version": "v1", "trigger": trigger, "invalidation": invalidation}

    # streams are expressed in the row's OWN ATR units (never a fixed price grid)
    atr = atrp20 / 100.0 * px
    def below(k):
        return round(trigger - k * atr, 2)
    def above(k):
        return round(trigger + k * atr, 2)

    # base stream: 24 slots 10:18..10:41, below the trigger, above the invalidation
    base = [below(0.45), below(0.38), below(0.42), below(0.35), below(0.40), below(0.44),
            below(0.50), below(0.55), below(0.48), below(0.42), below(0.36), below(0.40),
            below(0.46), below(0.52), below(0.57), below(0.50), below(0.44), below(0.38),
            below(0.43), below(0.49), below(0.54), below(0.47), below(0.41), below(0.40)]
    scenarios = []

    def add(sid, obs_rows, now, expect_extra=None, **doc_kw):
        obs = mk_obs(symbol, series, obs_rows, universe)
        doc = doc_for(symbol, series, trigger, invalidation, obs, **doc_kw)
        ev = evaluate(symbol, frozen_rec, [dict(o) for o in obs],
                      session_status=doc_kw.get("session_status") or "open")
        scoped = [dict(e, symbol=symbol, series=series, plan_version="v1", session=OBS_SESSION)
                  for e in ev["events"]]
        doc.setdefault("analytics", {})
        doc["analytics"]["events"] = scoped
        doc["analytics"]["lifecycle"] = analytics.breakout_lifecycle(scoped)
        now_ts = dt.datetime.fromisoformat(now)
        last_ts = max(dt.datetime.fromisoformat(o["exchange_ts"]) for o in obs)
        age = (now_ts - last_ts).total_seconds()
        slot = slot_expect([dict(o) for o in obs])
        kinds = [e["kind"] for e in ev["events"]]
        expect = {
            "kinds": kinds, "python_state": ev["state"],
            "slot_total": slot["total"], "slot_filled": slot["filled"],
            "slot_missing": slot["missing"], "longest_gap": slot["longest"],
            "age_seconds": age,
        }
        if expect_extra:
            expect.update(expect_extra)
        scenarios.append({"id": sid, "now_iso": now, "doc": doc, "expect": expect})

    # 03 fresh — full window, all below, last 130 s old
    add("fresh", build_stream(base), "2026-10-02T10:43:10+05:30",
        {"state": "fresh", "first_above_index": None, "witnessed_index": None,
         "crossing_blocked": False, "stale": False, "ribbon_current": 0})

    # 04 stale — same stream, 425 s old
    add("stale", build_stream(base), "2026-10-02T10:48:05+05:30",
        {"state": "stale", "stale": True, "ribbon_current": 0})

    # 05 gap — slots 6..8 missing, and the straddle sits ACROSS the gap
    gap_stream = list(base)
    gap_stream[6] = gap_stream[7] = gap_stream[8] = None
    gap_stream[9] = above(0.15)    # first above sample, but 4 slots after the last below sample
    add("gap", build_stream(gap_stream), "2026-10-02T10:43:10+05:30",
        {"state": "gap", "crossing_blocked": True, "slot_total": 24, "slot_filled": 21,
         "slot_missing": 3, "longest_gap": 3, "witnessed_index": 6})

    # 06 first-above — first sample already above the trigger
    first_above = [above(0.10), above(0.20), above(0.28), above(0.16), above(0.08),
                   above(0.22), above(0.30), above(0.18)]
    add("first-above", build_stream(first_above), "2026-10-02T10:26:10+05:30",
        {"state": "first-above", "first_above_index": 0, "witnessed_index": None,
         "crossing_blocked": False, "ribbon_current": 1})

    # 07 break — below, then two adjacent slots straddling the trigger
    brk = [below(0.50), below(0.30), below(0.12), above(0.10), above(0.25), above(0.15), above(0.30), above(0.20)]
    add("break", build_stream(brk), "2026-10-02T10:26:10+05:30",
        {"state": "break", "witnessed_index": 3, "crossing_blocked": False,
         "first_above_index": None, "ribbon_current": 2})

    # 08 invalidation — a later sample at/below the frozen invalidation
    inv = [below(0.30), below(0.38), below(0.45), below(0.62), below(0.72), below(0.80), below(0.88), below(0.95)]
    add("invalidation", build_stream(inv), "2026-10-02T10:26:10+05:30",
        {"state": "invalidation", "breach": True, "ribbon_current": 3})

    # 09 error / rate-limited — last good sample 6 min old, an explicit missing window
    err_stream = list(base[:10]) + [None, None, None] + [base[13]]
    add("error", build_stream(err_stream), "2026-10-02T10:47:00+05:30",
        {"state": "error", "status": "error", "slot_total": 14, "slot_filled": 11,
         "slot_missing": 3, "longest_gap": 3},
        status="error", error={"code": "ERR_RATE_LIMITED", "retry_in_seconds": 40})

    # 10 missing series identity — the quote arrives unverified (no canonical universe)
    raw_unverified = mk_obs(symbol, series, [{"ltp": 165.5, "exchange_ts": ts("10:18")}], None)
    doc = doc_for(symbol, series, trigger, invalidation, raw_unverified)
    scenarios.append({"id": "missing-identity", "now_iso": "2026-10-02T10:20:00+05:30", "doc": doc,
                      "expect": {"state": "missing-identity", "identity_status": "unverified",
                                 "slot_total": 0, "slot_filled": 0, "slot_missing": 0, "longest_gap": 0}})

    # 11 closed — session closed; last sample 15:29
    closed_stream = [{"ltp": v, "exchange_ts": ts(t)} for v, t in
                     zip([166.0, 165.6, 165.9, 165.3, 165.5],
                         ["15:25", "15:26", "15:27", "15:28", "15:29"])]
    add("closed", closed_stream, "2026-10-02T15:35:00+05:30",
        {"state": "closed", "session_status": "closed", "slot_total": 5, "slot_filled": 5,
         "slot_missing": 0, "longest_gap": 0},
        session_status="closed")

    # 12 outbox dry-run — a normal stream plus the delivery dry-run block (no receipt)
    add("dry-run", build_stream(base[:14]), "2026-10-02T10:33:10+05:30",
        {"state": "fresh", "outbox_state": "dry_run"},
        outbox={"state": "dry_run", "rows": [
            {"event_id": "EVT-D07", "state": "Dry-run", "destination": "redacted", "receipt": None}]})

    # 02 replay — a recorded file, not today's market
    add("replay", build_stream([below(0.50), below(0.40)]), "2026-10-02T10:22:10+05:30",
        {"state": "replay"}, transport="replay")

    out = {
        "generated_by": "tools/live_shortlist/make_s63_fixtures.py",
        "artifact": os.path.basename(artifact),
        "payload_session": data.get("session"),
        "symbol": symbol,
        "levels": {"trigger": trigger, "invalidation": invalidation},
        "row": {"s": symbol, "px": px, "atrp20": atrp20, "adr20": row.get("adr20")},
        "scenarios": scenarios,
    }
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("wrote", out_path, "| symbol", symbol, "| scenarios", len(scenarios))
    for sc in scenarios:
        print(" ", sc["id"], "->", sc["expect"].get("state"),
              "| py state:", sc["expect"].get("python_state"),
              "| kinds:", ",".join(sc["expect"].get("kinds", [])) or "-")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
