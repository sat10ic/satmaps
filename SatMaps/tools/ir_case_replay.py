#!/usr/bin/env python3
"""tools/ir_case_replay.py — P3-08 item 6, the KANOHAR + GLASSWALL case replays.

Point-in-time replay of the REAL funnel for the two names the identity reconcile flagged
as false `ipo` flags, one row per session from the listing day to 2026-09-22:

  * bars      — canonical bhavcopy (load_canonical_data), truncated at each session day
                (the SAME `ipo_radar_bars` / `ipo_radar_pattern` / `ipo_capacity_rule`
                the build runs; this script adds no rules of its own);
  * identity  — today's identity file (design/data/ipo_in_year_2026-09-23.csv), so the
                replay is COUNTERFACTUAL WITH TODAY'S IDENTITY FILE by construction
                (the build's own replayPolicy) — labelled as such in the report;
  * row shell — px / listed / listedSessions / issuePrice / listingDayClose are read from
                the day's own published artifact where one exists (route 1), and the
                hazards / circuit / isT2T / etf fields likewise; days with no artifact use
                the canonical close and an empty hazards list (named in the report);
  * fillability — the NEXT session's real bar vs the day's pivot / stop.

Calibration (the load-bearing check): the 2026-09-22 replay row must reproduce the
published `payload.ipoRadar.fresh[]` row for the same symbol field-for-field; any
mismatch is a FAIL and the replay is not evidence.

Run (plain foreground):
  "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" -u tools/ir_case_replay.py
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import build_theme_matrix as B  # noqa: E402

ARCH = REPO / "design/archive/market_map_check_20260921"
PUBLISHED = ARCH / "_ir_case_published_rows.json"
OUT_JSON = ARCH / "ir_case_replay_20260923.json"

CASES = {
    "KANOHAR": {"listed": "2026-09-16", "issuePrice": 632.0, "listingDayClose": 751.5},
    "GLASSWALL": {"listed": "2026-09-16", "issuePrice": 182.0, "listingDayClose": 214.85},
}
CALIB_FIELDS = ("stage", "lamp", "blockingReason", "sinceFirstClosePct", "turnover3dCr",
                "vsUniversePct", "positiveCloses", "closeLocation")
CALIB_PATTERN = ("state", "nearMiss", "failedClause", "pivot", "stop", "distancePct", "distanceRangeMult")

FAILS: list[str] = []


def main() -> int:
    load_n = int(sys.argv[1]) if len(sys.argv) > 1 else 253
    dates, data_by_sym = B.load_canonical_data(load_n)
    print(f"canonical load: {len(dates)} sessions {dates[0]} -> {dates[-1]} | "
          f"{len(data_by_sym)} symbols (requested {load_n})")
    session_last = dates[-1]
    assert session_last == dt.date(2026, 9, 22), f"last canonical session is {session_last}"

    identity = B.load_ipo_identity(session_last, persist=False)
    assert identity and identity.get("rows"), "identity table failed to load"
    recs = identity["rows"]
    print(f"identity file: {Path(identity['sourceFile']).name} rows={len(recs)} "
          f"firstSeenAt={identity.get('firstSeenAt')} ingestedAt={identity.get('ingestedAt')}")

    # one benchmark pass (index-addressed; a day D reads only indices <= D, so the
    # 09-22 window is identical to a per-day computation)
    universe_changes = B.ipo_radar_universe_changes(data_by_sym, dates, session_last,
                                                    B.IPO_RADAR_RULES["windowSessions"] + 1)
    ordinals = [d.toordinal() for d in dates]

    published = json.loads(PUBLISHED.read_text(encoding="utf-8")) if PUBLISHED.exists() else {}
    out = {"generated_at": dt.datetime.now().isoformat(timespec="seconds"),
           "canonical": {"sessions": len(dates), "first": str(dates[0]), "last": str(session_last)},
           "identity_file": Path(identity["sourceFile"]).name,
           "identity_first_seen": identity.get("firstSeenAt"),
           "method": "point-in-time funnel replay on canonical bars; counterfactual with today's identity file",
           "cases": {}}

    for sym, spec in CASES.items():
        series = data_by_sym.get(sym) or {}
        rec = recs.get(sym)
        if not rec:
            FAILS.append(f"{sym}: not in the identity table")
            continue
        listed_day = dt.date.fromisoformat(spec["listed"])
        days = [d for d in dates if d >= listed_day]
        rows_out = []
        print(f"\n=== {sym} — listed {listed_day} · {len(days)} sessions to replay "
              f"· identity key {rec.get('key')} ===")
        for i, day in enumerate(days):
            s_data = data_by_sym.get(sym) or {}
            # the day's own published row fields where an artifact exists (route 1)
            pub = ((published.get(day.isoformat()) or {}).get("rows") or {}).get(sym) or {}
            bars_today = B.ipo_radar_bars(s_data, listed_day, day)
            if not bars_today:
                FAILS.append(f"{sym} {day}: no bar at/after the listing date")
                continue
            px = pub.get("px") if isinstance(pub.get("px"), (int, float)) else bars_today[-1]["c"]
            age = sum(1 for d in dates if listed_day <= d <= day)
            row = {
                "s": sym, "px": px, "adr20": None,
                "ipoOrigin": pub.get("ipoOrigin") or "mainboard",
                "ipoIdentityState": pub.get("ipoIdentityState") or rec.get("identityState"),
                "listed": spec["listed"], "listedSessions": age,
                "issuePrice": pub.get("issuePrice") if isinstance(pub.get("issuePrice"), (int, float)) else spec["issuePrice"],
                "listingDayClose": pub.get("listingDayClose") if isinstance(pub.get("listingDayClose"), (int, float)) else spec["listingDayClose"],
                "isT2T": bool(pub.get("isT2T")), "circuit": pub.get("circuit") or "NONE",
                "hazards": pub.get("hazards") or [], "etf": pub.get("etf") or "",
            }
            r = B.ipo_radar_row(row, s_data, identity_rec=rec, session_day=day, dates=dates,
                                universe_changes=universe_changes, new_arrival=False,
                                rules=None, lot_size=None, capital=None)
            # next session's real bar (the fill day)
            nxt = days[i + 1] if i + 1 < len(days) else None
            nxt_bar = None
            if nxt is not None:
                nb = B.ipo_radar_bars(s_data, listed_day, nxt)
                nxt_bar = nb[-1] if nb else None
            pivot, stop = (r.get("pattern") or {}).get("pivot"), (r.get("pattern") or {}).get("stop")
            fill = None
            if nxt_bar:
                o, h, l, c = nxt_bar["o"], nxt_bar["h"], nxt_bar["l"], nxt_bar["c"]
                fill = {
                    "date": str(nxt_bar["date"]), "o": o, "h": h, "l": l, "c": c,
                    "chgPct": nxt_bar.get("chg"), "rngPct": nxt_bar.get("rngPct"),
                }
                if pivot:
                    fill.update({
                        "pivot": pivot, "stop": stop,
                        "openVsPivotPct": round((o / pivot - 1.0) * 100.0, 2),
                        "touchedPivot": bool(l <= pivot <= h),
                        "gapAbovePivot": bool(l > pivot),
                        "closedAbovePivot": bool(c > pivot),
                        "stopTouched": bool(stop is not None and l <= stop),
                        "closeVsPivotPct": round((c / pivot - 1.0) * 100.0, 2),
                    })
                else:
                    fill["noPivot"] = True
                    fill["note"] = ("no pivot existed at this session's close — nothing to fill; the next "
                                    "session's bar is recorded as context only")
            row_out = {
                "date": str(day), "ageSessions": age, "px": px,
                "publishedPx": pub.get("px"),
                "stage": r.get("stage"), "lamp": r.get("lamp"),
                "blockingReason": r.get("blockingReason"), "whyNotReady": r.get("whyNotReady"),
                "pattern": {k: (r.get("pattern") or {}).get(k) for k in
                            ("state", "nearMiss", "failedClause", "pivot", "stop",
                             "distancePct", "distanceRangeMult", "contractionBars",
                             "insideCount", "rangeMedianPct")},
                "sinceFirstClosePct": r.get("sinceFirstClosePct"),
                "turnover3dCr": r.get("turnover3dCr"),
                "vsUniversePct": r.get("vsUniversePct"),
                "positiveCloses": r.get("positiveCloses"), "closeLocation": r.get("closeLocation"),
                "rankEvidence": r.get("rankEvidence"),
                "evidence": {k: (r.get("evidence") or {}).get(k) for k in
                             ("extended", "lastLocked", "unsafeReasons", "bench",
                              "ownReturnPct", "distanceUnit", "distanceUnitMult",
                              "contractionBars", "insideCount", "rangeMedianPct",
                              "advancePct", "holdPct", "upperCircuitDays", "vRecovery",
                              "sessions")},
                "capacity": {k: (r.get("evidence") or {}).get("capacity", {}).get(k)
                             for k in ("status", "sessionsUsed", "safeTurnoverCr", "capRs",
                                       "shares", "pass", "note", "binding")}
                             if isinstance((r.get("evidence") or {}).get("capacity"), dict) else None,
                "stages": [{"name": s.get("name"), "pass": s.get("pass"), "clause": s.get("clause")}
                           for s in (r.get("stages") or [])],
                "nextFill": fill,
            }
            rows_out.append(row_out)
            pat = row_out["pattern"]
            ev = row_out["evidence"]
            print(f"  {day} age {age}: {row_out['stage']}/{row_out['lamp']} · "
                  f"pattern={pat['state']} pivot={pat['pivot']} stop={pat['stop']} "
                  f"dist={pat['distancePct']}% · turnover3d={row_out['turnover3dCr']} "
                  f"· sinceFirstClose={row_out['sinceFirstClosePct']}% "
                  f"· bench={ev.get('bench')} · unsafe={ev.get('unsafeReasons')} "
                  f"· locked={ev.get('lastLocked')} · cap={(row_out['capacity'] or {}).get('status')}")
            print(f"        whyNotReady: {row_out['whyNotReady']}")
            if fill:
                print(f"        next {fill['date']}: o/h/l/c={fill['o']}/{fill['h']}/{fill['l']}/{fill['c']} "
                      f"chg={fill.get('chgPct')}% {fill.get('note') or ''}")
            if pub.get("px") is not None and abs(float(pub["px"]) - float(px)) > 0.005:
                FAILS.append(f"{sym} {day}: canonical close {px} != published px {pub['px']}")
        out["cases"][sym] = {
            "listed": spec["listed"], "identity_key": rec.get("key"),
            "identity_state": rec.get("identityState"), "firstSeenAt": rec.get("firstSeenAt"),
            "days": rows_out,
        }

    # ---- calibration: the 09-22 replay row vs the published ipoRadar row
    calib = {}
    art = (published.get("2026-09-22") or {})
    for sym in CASES:
        pub_ir = art.get(f"ipoRadar_fresh_{sym.lower()}")
        replay = next((d for d in (out["cases"].get(sym) or {}).get("days", [])
                       if d["date"] == "2026-09-22"), None)
        if not pub_ir or not replay:
            FAILS.append(f"calibration: missing published or replay row for {sym}")
            continue
        diffs = []
        for f in CALIB_FIELDS:
            if pub_ir.get(f) != replay.get(f):
                diffs.append(f"{f}: published={pub_ir.get(f)!r} replay={replay.get(f)!r}")
        for f in CALIB_PATTERN:
            if (pub_ir.get("pattern") or {}).get(f) != (replay.get("pattern") or {}).get(f):
                diffs.append(f"pattern.{f}: published={(pub_ir.get('pattern') or {}).get(f)!r} "
                             f"replay={(replay.get('pattern') or {}).get(f)!r}")
        calib[sym] = {"diffs": diffs, "ok": not diffs,
                      "published": {k: pub_ir.get(k) for k in CALIB_FIELDS},
                      "replay": {k: replay.get(k) for k in CALIB_FIELDS}}
        if diffs:
            FAILS.append(f"calibration {sym}: {len(diffs)} field(s) differ")
            for d in diffs:
                print(f"  CALIB DIFF {sym}: {d}")
        else:
            print(f"  CALIB OK {sym}: 09-22 replay == published ipoRadar row "
                  f"({len(CALIB_FIELDS)}+{len(CALIB_PATTERN)} fields)")
    out["calibration"] = calib
    out["fails"] = FAILS
    OUT_JSON.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print(f"\nwrote {OUT_JSON}")
    print(f"IR CASE REPLAY RECEIPT: {len(CASES)} cases, "
          f"{sum(len((out['cases'].get(s) or {}).get('days', [])) for s in CASES)} day-rows, "
          f"{len(FAILS)} FAIL")
    for f in FAILS:
        print(f"  FAIL {f}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
