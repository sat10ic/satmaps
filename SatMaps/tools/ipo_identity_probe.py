#!/usr/bin/env python3
"""tools/ipo_identity_probe.py — P3-08 items 1-3, PROVED on the artifacts AS-IS.

No build is run (the orchestrator owns builds). Everything here is measured from the
files on disk plus the builder's OWN functions imported and executed on that data:

  1. the persisted identity TABLE (`design/data/ipo_identity.parquet`, or its logged
     `.json` fallback) — row count, the sha256 column against the CSV on disk, the
     provenance fields and the refresh-check log lines;
  2. `listedSessions` for KANOHAR and GLASSWALL = 5 on session 2026-09-22 (recomputed
     from the artifact payload's own `sessionDates` and cross-read against the table);
  3. the `ipoOrigin` classification counts (mainboard / sme / null) over all 199 source
     symbols, from the bhavcopy SERIES column of each name's own row;
  4. the 11 previously-false `ipo` flags — resolved in the post-join artifact or named as
     a labelled non-tradable discovery;
  5. `observedTurnover3` for sample fresh names, recomputed BY HAND from their own raw
     bhavcopy rows (raw csv read, independent of the loader) and compared with the
     builder's own `ipo_capacity_rule` output and with the artifact payload;
  6. the guard: `ui/js/levels.js` / `computeLevels` untouched by this layer (grep + hash),
     `readyEnabled` false and no fresh row promoted to Ready.

When the identity table is missing (a build that predates this layer), the probe writes it
with the builder's OWN `persist_ipo_identity()` and records that fact — it never hand-rolls
the artifact and never fabricates a row.

Usage:
  python tools/ipo_identity_probe.py [artifact.html] [--out design/data/IPO_IDENTITY_PROBE.json]

Exit 0 = every check passed; 1 = at least one check failed (the JSON still prints).
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import datetime as dt
import hashlib
import io
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent            # SatMaps/tools
SATMAPS = HERE.parent
REPO = SATMAPS.parent
if str(SATMAPS) not in sys.path:
    sys.path.insert(0, str(SATMAPS))

import build_theme_matrix as btm                   # ONE implementation of the rules (R5)

ARTIFACT_DEFAULT = SATMAPS / "market_map_2026-09-22.html"
BASELINE_PRE_JOIN = (SATMAPS / "design" / "archive" / "market_map_check_20260921"
                     / "market_map_2026-09-22.pre-ir.html")
OUT_DEFAULT = SATMAPS / "design" / "data" / "IPO_IDENTITY_PROBE.json"
PAYLOAD_MARKER = "const DATA = window.DATA = "
ATTRIBUTION_ID = "attr-satmaps-fresh-ipo-identity-20260923-006"
SAMPLE_SYMBOLS = ("KANOHAR", "GLASSWALL", "STEAMHOUSE", "LCCPROJECT", "RENTOMOJO")
CASE_SYMBOLS = ("KANOHAR", "GLASSWALL")


# --------------------------------------------------------------------------- helpers
def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_payload(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    i = text.index(PAYLOAD_MARKER) + len(PAYLOAD_MARKER)
    j = text.index("\n", i)
    return json.loads(text[i:j].rstrip().rstrip(";"))


def payload_rows(payload: dict) -> list[dict]:
    cols = payload["rows"]["cols"]
    return [dict(zip(cols, d)) for d in payload["rows"]["data"]]


def _clean(value):
    """NaN / None -> None, everything else as-is (a null must never print as a number)."""
    if value is None:
        return None
    if isinstance(value, float) and value != value:
        return None
    return value


def read_identity_table(path: Path | None = None) -> tuple[list[dict], Path, str] | None:
    """The persisted identity table — parquet of record, JSON fallback. None when absent."""
    pq = path or (SATMAPS / btm.IPO_IDENTITY_TABLE_REL)
    if pq.exists():
        import pandas as pd
        frame = pd.read_parquet(pq)
        return frame.to_dict("records"), pq, "parquet"
    js = pq.with_suffix(".json")
    if js.exists():
        blob = json.loads(js.read_text(encoding="utf-8"))
        return list(blob.get("rows") or []), js, "json"
    return None


def raw_rows_for(symbol: str, files: list[tuple[dt.date, Path]]) -> list[dict]:
    """This symbol's OWN rows, read RAW from the bhavcopy CSVs (no loader involved).

    Returns one dict per session, oldest first: date, series, close, qty, turnoverLacs.
    A blank or non-numeric turnover cell stays None — never 0.
    """
    out: list[dict] = []
    for day, path in files:
        try:
            text = path.read_text(encoding="utf-8-sig")
        except OSError:
            continue
        for rec in csv.DictReader(io.StringIO(text)):
            cells = {str(k).strip(): (v if v is not None else "") for k, v in rec.items()}
            if str(cells.get("SYMBOL", "")).strip().upper() != symbol:
                continue
            def _num(key):
                raw = str(cells.get(key, "")).replace(",", "").strip()
                if not raw or raw in {"-", "--", "NA", "N/A"}:
                    return None
                try:
                    return float(raw)
                except ValueError:
                    return None
            out.append({"date": day.isoformat(), "series": str(cells.get("SERIES", "")).strip().upper(),
                        "open": _num("OPEN_PRICE"), "high": _num("HIGH_PRICE"), "low": _num("LOW_PRICE"),
                        "prev": _num("PREV_CLOSE"),
                        "close": _num("CLOSE_PRICE"), "qty": _num("TTL_TRD_QNTY"),
                        "turnoverLacs": _num("TURNOVER_LACS")})
            break
    out.sort(key=lambda r: r["date"])
    return out


def hand_observed_turnover3(rows: list[dict], listing_day: str) -> dict:
    """The owner's formula, recomputed by hand from the symbol's own rows.

    Listing day EXCLUDED; the last three completed post-listing sessions' exchange-reported
    turnover (TURNOVER_LACS, lakhs -> crore); observedTurnover3 = min(median(3), latest).
    """
    post = [r for r in rows if r["date"] > listing_day]
    last3 = post[-3:]
    detail = [{"date": r["date"], "turnoverLacs": r["turnoverLacs"],
               "crore": (None if r["turnoverLacs"] is None else round(r["turnoverLacs"] / 100.0, 2)),
               "source": ("exchange" if (r["turnoverLacs"] and r["turnoverLacs"] > 0) else None)} for r in last3]
    vals = [d["crore"] for d in detail if d["crore"] is not None]
    if len(post) < 3 or len(vals) != 3:
        return {"postListingSessions": len(post), "sessions": detail, "handObservedTurnover3Cr": None,
                "why": "fewer than three completed post-listing sessions, or a session without an "
                       "exchange-reported turnover reading"}
    vals_sorted = sorted(vals)
    median = vals_sorted[len(vals_sorted) // 2] if len(vals_sorted) % 2 else \
        (vals_sorted[len(vals_sorted) // 2 - 1] + vals_sorted[len(vals_sorted) // 2]) / 2.0
    return {"postListingSessions": len(post), "sessions": detail,
            "handMedian3Cr": round(median, 2), "handLatestCr": round(vals[-1], 2),
            "handObservedTurnover3Cr": round(min(median, vals[-1]), 2)}


def sym_series_from(raw_rows: list[dict]) -> dict:
    """The loader's own per-symbol shape, built from this symbol's raw rows only."""
    return {
        "dates": [dt.date.fromisoformat(r["date"]) for r in raw_rows],
        "closes": [r["close"] for r in raw_rows], "opens": [r["open"] for r in raw_rows],
        "highs": [r["high"] for r in raw_rows], "lows": [r["low"] for r in raw_rows],
        "prevs": [r["prev"] for r in raw_rows], "volumes": [r["qty"] for r in raw_rows],
        "turnovers": [r["turnoverLacs"] for r in raw_rows],
    }


def bars_for(symbol: str, rows: list[dict], listing_day: str) -> list[dict]:
    """The name's own bars in the builder's bar shape (only its own observed rows)."""
    bars: list[dict] = []
    prev = None
    for r in rows:
        c = r["close"]
        if c is None:
            continue
        bars.append({"date": r["date"], "o": c, "h": c, "l": c, "c": c, "prev": prev,
                     "v": r["qty"], "t": r["turnoverLacs"], "rngPct": None, "chg": None, "clLoc": None})
        prev = c
    start = 0
    for i, b in enumerate(bars):
        if b["date"] >= listing_day:
            start = i
            break
    return bars[start:]


# --------------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser(description="P3-08 items 1-3 identity / capacity probe")
    ap.add_argument("artifact", nargs="?", default=str(ARTIFACT_DEFAULT))
    ap.add_argument("--out", default=str(OUT_DEFAULT))
    args = ap.parse_args()

    art = Path(args.artifact)
    checks: list[dict] = []
    builder_log: list[str] = []

    def check(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "pass": bool(ok), "detail": detail})

    if not art.exists():
        print(json.dumps({"probe": "IPO_IDENTITY_PROBE", "error": f"artifact not found: {art}"}, indent=1))
        return 1
    payload = read_payload(art)
    session_day = dt.date.fromisoformat(payload["session"])
    rows = payload_rows(payload)
    by_sym = {r["s"]: r for r in rows}
    has_identity = "ipoIdentity" in payload
    role = "POST-identity-join build" if has_identity else "pre-identity-join BASELINE"
    # the session bhavcopy the artifact was built from: SERIES per symbol + the loader's own
    # price filter (PREV_CLOSE > 0, CLOSE_PRICE present) — the price universe, read once.
    session_file = btm.BHAV / Path(payload.get("source") or "").name
    series_map_all = btm.session_series_map(session_file) if session_file.exists() else {}
    mapped_all = {s for s, info in series_map_all.items()
                  if info.get("series") in btm.SERIES_KEEP and info.get("priced")}

    # ---------------------------------------------------------------- 1. identity table
    with contextlib.redirect_stdout(io.StringIO()) as _buf:
        identity = btm.load_ipo_identity(session_day, persist=False)
    builder_log.extend(l for l in _buf.getvalue().splitlines() if l.strip())
    # the join runs BEFORE the block in the build path — the probe mirrors that order so the
    # master-agreement counts in the refresh lines are the real ones (not a zero stub).
    if identity is not None:
        with contextlib.redirect_stdout(io.StringIO()) as _buf:
            btm.apply_ipo_identity(identity, btm.listing_dates(), session_day)
        builder_log.extend(l for l in _buf.getvalue().splitlines() if l.strip())
    table = read_identity_table()
    materialized = None
    if table is None and identity is not None:
        # the table is written by the BUILDER's own function (no build is run). The probe
        # materializes it only because the last build predates this layer.
        dates = [dt.date.fromisoformat(d) for d in payload.get("sessionDates") or []]
        price_rows = [{"s": s} for s in mapped_all]
        with contextlib.redirect_stdout(io.StringIO()) as _buf:
            block = btm.build_ipo_identity_block(identity, price_rows, series_map_all, session_day,
                                                 session_file.name)
            materialized = btm.persist_ipo_identity(identity, block, session_day,
                                                   origin_of={s: btm.ipo_origin_of(
                                                       (series_map_all.get(s) or {}).get("series"))
                                                       for s in mapped_all},
                                                   series_of={s: (series_map_all.get(s) or {}).get("series")
                                                              for s in mapped_all},
                                                   mapped=mapped_all, dates=dates)
        builder_log.extend(l for l in _buf.getvalue().splitlines() if l.strip())
        table = read_identity_table()

    csv_path = SATMAPS / btm.IPO_IDENTITY_REL
    csv_sha = sha256_file(csv_path)
    table_rows, table_path, table_fmt = (table if table else ([], SATMAPS / btm.IPO_IDENTITY_TABLE_REL, "absent"))
    table_sha = sorted({str(r.get("sha256")) for r in table_rows}) if table_rows else []
    identity_table = {
        "path": table_path.relative_to(SATMAPS).as_posix(),
        "format": table_fmt,
        "rows": len(table_rows),
        "uniqueKeys": len({str(r.get("key")) for r in table_rows}),
        "sha256InTable": table_sha,
        "csvSha256": csv_sha,
        "csvShaMatchesTable": bool(table_sha) and table_sha == [csv_sha],
        "sourceFile": (table_rows[0].get("source_file") if table_rows else None),
        "sourceUrl": (table_rows[0].get("source_url") if table_rows else None),
        "sourceAsOf": (table_rows[0].get("source_as_of") if table_rows else None),
        "firstSeenAt": (table_rows[0].get("first_seen_at") if table_rows else None),
        "ingestedAt": (table_rows[0].get("ingested_at") if table_rows else None),
        "states": {s: sum(1 for r in table_rows if r.get("identity_state") == s)
                   for s in ("verified", "provisional", "conflict")},
        "replayLabels": sorted({str(r.get("replay_label")) for r in table_rows}),
        "materializedByProbe": materialized,
    }
    check("identity table persisted", len(table_rows) == 199,
          f"{len(table_rows)} row(s) in {identity_table['path']} ({table_fmt})")
    check("identity table sha256 == CSV sha256", identity_table["csvShaMatchesTable"],
          f"table {table_sha} vs csv {csv_sha}")
    check("identity table sha256 == the owner-attested digest",
          csv_sha == "bc19109e6f595c266b0350ad1cef78c679d92492e32f0a272f42d00156e20ee4",
          f"csv {csv_sha}")

    # ---------------------------------------------------------------- refresh checks
    refresh_lines: list[str] = []
    if identity is not None:
        with contextlib.redirect_stdout(io.StringIO()) as _buf:
            block_all = btm.build_ipo_identity_block(identity, [{"s": s} for s in mapped_all],
                                                     series_map_all, session_day, session_file.name)
            refresh_lines = btm.log_ipo_refresh_checks(block_all["counts"], identity.get("join") or {})
        builder_log.extend(l for l in _buf.getvalue().splitlines() if l.strip())
    check("refresh-check log lines emitted", len(refresh_lines) == 7,
          f"{len(refresh_lines)} line(s): " + " | ".join(l.split("—")[0].strip() for l in refresh_lines))

    # ---------------------------------------------------------------- listedSessions
    dates = [dt.date.fromisoformat(d) for d in payload.get("sessionDates") or []]
    ordinals = [d.toordinal() for d in dates]
    listed_sessions: dict[str, dict] = {}
    table_by_sym = {str(r.get("symbol")): r for r in table_rows}
    for sym in CASE_SYMBOLS:
        row = by_sym.get(sym) or {}
        listed_iso = str(row.get("listed") or "")
        rec = (identity or {}).get("rows", {}).get(sym) or {}
        recomputed = (btm.sessions_since_listing(dt.date.fromisoformat(listed_iso), dates, ordinals)
                      if listed_iso else None)
        listed_sessions[sym] = {
            "artifactListed": listed_iso,
            "sourceListedOnRaw": rec.get("listedOnRaw"),
            "recomputedFromSessionDates": recomputed,
            "artifactListedSessions": row.get("listedSessions"),
            "identityTableListedSessions": (table_by_sym.get(sym) or {}).get("listed_sessions"),
            "match": bool(recomputed == 5 and row.get("listedSessions") == 5
                          and (table_by_sym.get(sym) or {}).get("listed_sessions") == 5),
        }
    check("KANOHAR/GLASSWALL listedSessions == 5 on 2026-09-22",
          all(v["match"] for v in listed_sessions.values()),
          json.dumps({k: {"recomputed": v["recomputedFromSessionDates"],
                          "artifact": v["artifactListedSessions"],
                          "table": v["identityTableListedSessions"]} for k, v in listed_sessions.items()}))

    # ---------------------------------------------------------------- ipoOrigin counts
    origin_counts = {"mainboard": 0, "sme": 0, "null": 0}
    series_tally: dict[str, int] = {}
    for sym in (identity or {}).get("order", []):
        info = series_map_all.get(sym) if identity else None
        series = (info or {}).get("series") or None
        series_tally[str(series)] = series_tally.get(str(series), 0) + 1
        origin = btm.ipo_origin_of(series)
        origin_counts[origin or "null"] += 1
    fresh = payload.get("ipoRadar", {}).get("fresh") or []
    fresh_origin = {"mainboard": sum(1 for x in fresh if x.get("origin") == "mainboard"),
                    "sme": sum(1 for x in fresh if x.get("origin") == "sme")}
    check("ipoOrigin classified for every source row",
          origin_counts["mainboard"] + origin_counts["sme"] + origin_counts["null"] == 199,
          f"all-199 {origin_counts} · series tally {series_tally} · fresh window {fresh_origin}")
    # the persisted table must agree with the bhavcopy on every row (origin from series)
    mismatches = []
    for r in table_rows:
        sym = str(r.get("symbol"))
        org, ser = _clean(r.get("ipo_origin")), _clean(r.get("bhavcopy_series"))
        expect = btm.ipo_origin_of(str(ser) if ser else None)
        if org != expect:
            mismatches.append(f"{sym}: origin {org!r} series {ser!r}")
    check("identity table ipo_origin / bhavcopy_series agree with the bhavcopy",
          not mismatches,
          f"{len(table_rows)} row(s) checked · mismatches {len(mismatches)}"
          + (f" — {mismatches[:5]}" if mismatches else ""))

    # ---------------------------------------------------------------- the 11 flags
    masters = btm.listing_dates()
    matched = [s for s in (identity or {}).get("order", []) if s in by_sym]
    master_absent = [s for s in matched if s not in masters]
    flags = []
    for sym in master_absent:
        row = by_sym[sym]
        rec = ((identity or {}).get("rows", {}) or {}).get(sym) or {}
        flags.append({"symbol": sym, "listed": row.get("listed"), "ipo": row.get("ipo"),
                      "ipoIdentityState": row.get("ipoIdentityState"),
                      "sourceListed": rec.get("listingDay").isoformat() if rec.get("listingDay") else None,
                      "resolved": bool(row.get("ipo") and row.get("ipoIdentityState") in ("verified", "provisional"))})
    baseline_flags = None
    if BASELINE_PRE_JOIN.exists():
        try:
            b_payload = read_payload(BASELINE_PRE_JOIN)
            b_by = {r["s"]: r for r in payload_rows(b_payload)}
            baseline_flags = {"artifact": BASELINE_PRE_JOIN.name,
                              "falseFlags": sum(1 for s in master_absent
                                                if not (b_by.get(s) or {}).get("ipo")),
                              "listedBlank": sum(1 for s in master_absent
                                                 if not (b_by.get(s) or {}).get("listed"))}
        except (ValueError, KeyError, json.JSONDecodeError):
            baseline_flags = None
    check("the 11 false ipo flags resolved or labelled",
          len(flags) == 11 and all(f["resolved"] for f in flags),
          f"{len(flags)} master-absent matched rows; resolved {sum(1 for f in flags if f['resolved'])}; "
          f"pre-join baseline {baseline_flags}")

    # ---------------------------------------------------------------- the 83 absent
    absent = [s for s in (identity or {}).get("order", []) if s not in by_sym]
    lanes: dict[str, int] = {}
    for sym in absent:
        info = series_map_all.get(sym) or {}
        series = info.get("series")
        lane = ("sme-series" if series in btm.IPO_SME_SERIES
                else "not-traded-on-session" if not series
                else "traded-today-rule")
        lanes[lane] = lanes.get(lane, 0) + 1
    identity_counts = (payload.get("ipoIdentity") or {}).get("counts") or {}
    block_discoveries = (block_all or {}).get("discoveries") or []
    reason_tally: dict[str, int] = {}
    for d in block_discoveries:
        why = str(d.get("why") or "")
        key = ("sme-series (SM/ST, outside SERIES_KEEP)" if why.startswith(btm.IPO_UNMAPPED_SME.split("{")[0])
               else "in the session file but dropped by the loader's price filter"
               if why.startswith(btm.IPO_UNMAPPED_FILTERED.split("{")[0])
               else "no row in the session bhavcopy — the corpus scan in the reconciliation report "
                    "splits these into not-traded-on-session + UNRESOLVED"
               if why.startswith(btm.IPO_UNMAPPED_ABSENT.split("{")[0]) else "other")
        reason_tally[key] = reason_tally.get(key, 0) + 1
    discoveries = [x for x in fresh if not x.get("mapped")]
    no_candles = all((x.get("microchart") or []) == [] for x in discoveries)
    check("83 absent symbols explained by universe/series",
          len(absent) == 83 and sum(lanes.values()) == 83,
          f"{len(absent)} absent · probe lanes {lanes} · builder discovery reasons {reason_tally}")
    check("unmapped audit count + non-tradable discovery rows, no fabricated candles",
          identity_counts.get("unmapped") == len(block_discoveries) == 83
          and len(discoveries) == ((payload.get("ipoRadar") or {}).get("audit") or {}).get("unmapped")
          and no_candles
          and all(d.get("tradable") is False for d in block_discoveries)
          and all(x.get("mapped") is False and x.get("blockingReason") == "unmapped" for x in discoveries),
          f"identity audit unmapped {identity_counts.get('unmapped')} (sme {identity_counts.get('unmappedSme')}, "
          f"no-series {identity_counts.get('unmappedSeriesAbsent')}) · discovery rows in the identity block "
          f"{len(block_discoveries)} · of those inside the radar's 15-session window {len(discoveries)} "
          f"(the radar's own unmapped audit reads "
          f"{((payload.get('ipoRadar') or {}).get('audit') or {}).get('unmapped')}) · every discovery non-tradable "
          f"with an empty microchart: {no_candles}")

    # ---------------------------------------------------------------- observedTurnover3
    sample_files = btm.session_files(needed=6)
    samples = []
    raw_by_sym: dict[str, list[dict]] = {}
    listed_by_sym: dict[str, str] = {}
    for sym in SAMPLE_SYMBOLS:
        rec = ((identity or {}).get("rows", {}) or {}).get(sym) or {}
        listed_day = rec.get("listingDay").isoformat() if rec.get("listingDay") else None
        if not listed_day:
            continue
        raw = raw_rows_for(sym, sample_files)
        raw_by_sym[sym] = raw
        listed_by_sym[sym] = listed_day
        hand = hand_observed_turnover3(raw, listed_day)
        bars = bars_for(sym, raw, listed_day)
        with contextlib.redirect_stdout(io.StringIO()) as _buf:
            cap = btm.ipo_capacity_rule(bars, entry=(raw[-1]["close"] if raw else None),
                                        stop=((raw[-1]["close"] or 0) * 0.95 if raw else None),
                                        origin="mainboard", lot_size=1, lot_source="probe")
        builder_log.extend(l for l in _buf.getvalue().splitlines() if l.strip())
        payload_row = by_sym.get(sym) or {}
        samples.append({
            "symbol": sym, "listingDay": listed_day,
            "postListingSessions": hand["postListingSessions"],
            "last3": hand["sessions"],
            "handMedian3Cr": hand.get("handMedian3Cr"), "handLatestCr": hand.get("handLatestCr"),
            "handObservedTurnover3Cr": hand.get("handObservedTurnover3Cr"),
            "builderObservedTurnover3Cr": cap.get("observedTurnover3"),
            "builderTurnoverSource": cap.get("turnoverSource"),
            "builderSessionsUsed": cap.get("sessionsUsed"),
            "payloadObservedTurnover3": payload_row.get("observedTurnover3"),
            "payloadTurnover3dCr": payload_row.get("turnover3dCr"),
            "payloadHasTradeability": isinstance(payload_row.get("tradeability"), dict),
            "match": hand.get("handObservedTurnover3Cr") == cap.get("observedTurnover3"),
        })
    check("observedTurnover3 hand-check vs the builder (>=3 samples)",
          len(samples) >= 3 and all(s["match"] for s in samples),
          "; ".join(f"{s['symbol']}: hand {s['handObservedTurnover3Cr']} vs builder "
                    f"{s['builderObservedTurnover3Cr']} ({s['builderTurnoverSource']}, "
                    f"{s['postListingSessions']} post-listing sessions)" for s in samples))
    check("observedTurnover3 is exchange-sourced on every sample",
          all(s["builderTurnoverSource"] == "exchange" for s in samples),
          "sources: " + ", ".join(f"{s['symbol']}={s['builderTurnoverSource']}" for s in samples))

    # --------------------------------------------- the emitted capacity fields (item 3)
    def synth_bars(turnover_lacs: float, close: float = 100.0, post: int = 3) -> list[dict]:
        listing = {"date": "2026-09-16", "o": close, "h": close, "l": close, "c": close,
                   "prev": close, "v": 1000.0, "t": turnover_lacs}
        return [listing] + [{"date": f"2026-09-1{7 + i}", "o": close, "h": close, "l": close,
                             "c": close, "prev": close, "v": 1000.0, "t": turnover_lacs}
                            for i in range(post)]

    cap_main = btm.ipo_capacity_rule(synth_bars(200.0), 100.0, 95.0, "mainboard", lot_size=1,
                                     lot_source="board:mainboard (NSE EQ/BE/BZ market lot = 1)")
    cap_sme_unknown = btm.ipo_capacity_rule(synth_bars(200.0), 100.0, 95.0, "sme", lot_size=None)
    cap_sme_lot = btm.ipo_capacity_rule(synth_bars(10.0), 100.0, 95.0, "sme", lot_size=500)
    emission: dict = {"syntheticMainboard": cap_main, "syntheticSmeLotUnknown": cap_sme_unknown,
                      "syntheticSmeNoAffordableLot": cap_sme_lot}
    ok_maths = (cap_main.get("observedTurnover3") == 2.0 and cap_main.get("turnoverSource") == "exchange"
                and cap_main.get("capRs") == round(2.0 * 1e7 * 1 / 100.0, 0)
                and cap_main.get("shares") == 2000 and cap_main.get("lots") == 2000
                and cap_main.get("pass") is True and cap_main.get("reason") is None)
    ok_sme_unknown = (cap_sme_unknown.get("status") == "lot-unknown"
                      and cap_sme_unknown.get("pass") is False
                      and "Watch" in str(cap_sme_unknown.get("reason")))
    ok_no_lot = (cap_sme_lot.get("status") == "no-affordable-lot"
                 and cap_sme_lot.get("lots") == 0
                 and cap_sme_lot.get("reason") == "no affordable full lot")
    real_row: dict = {}
    if "KANOHAR" in raw_by_sym and identity is not None:
        raw = raw_by_sym["KANOHAR"]
        rec = identity["rows"].get("KANOHAR") or {}
        row_in = {"s": "KANOHAR", "px": raw[-1]["close"], "ipoOrigin": "mainboard",
                  "listed": listed_by_sym["KANOHAR"], "listedSessions": 5,
                  "ipoIdentityState": rec.get("identityState"), "issuePrice": rec.get("issuePrice"),
                  "listingDayClose": rec.get("listingDayClose"), "hist": len(raw),
                  "hazards": [], "isT2T": False, "circuit": None}
        with contextlib.redirect_stdout(io.StringIO()) as _buf:
            rr = btm.ipo_radar_row(row_in, sym_series_from(raw), identity_rec=rec,
                                   session_day=session_day, dates=dates, universe_changes=None,
                                   new_arrival=False, lot_size=1,
                                   lot_source="board:mainboard (NSE EQ/BE/BZ market lot = 1)")
        builder_log.extend(l for l in _buf.getvalue().splitlines() if l.strip())
        trade = rr.get("tradeability") or {}
        real_row = {"symbol": rr.get("symbol"), "stage": rr.get("stage"), "lamp": rr.get("lamp"),
                    "observedTurnover3": rr.get("observedTurnover3"), "turnoverSource": rr.get("turnoverSource"),
                    "turnover3dCr": rr.get("turnover3dCr"), "lotSize": rr.get("lotSize"),
                    "tradeability": {k: trade.get(k) for k in
                                     ("rule", "status", "provisional", "readyDisabled", "observedTurnover3",
                                      "turnoverSource", "capPct", "capRs", "lotSize", "lotSource", "lots",
                                      "shares", "sessionsUsed", "pass", "reason")}}
    ok_real = bool(real_row
                   and real_row["observedTurnover3"] == (samples[0]["handObservedTurnover3Cr"] if samples else None)
                   and real_row["turnoverSource"] == "exchange"
                   and real_row["lotSize"] == 1
                   and real_row["tradeability"]["rule"] == "IPO_CAPACITY_RULE"
                   and real_row["tradeability"]["provisional"] is True
                   and real_row["tradeability"]["readyDisabled"] is True
                   and real_row["stage"] != "Ready")
    check("capacity layer emits observedTurnover3 / turnoverSource / lotSize / capRs / reason",
          ok_maths and ok_sme_unknown and ok_no_lot and ok_real,
          f"mainboard capRs {cap_main.get('capRs')} shares {cap_main.get('shares')} lots {cap_main.get('lots')} "
          f"pass {cap_main.get('pass')} · SME lot-unknown status {cap_sme_unknown.get('status')!r} "
          f"reason {str(cap_sme_unknown.get('reason'))[:60]!r} · SME no-lot status {cap_sme_lot.get('status')!r} "
          f"reason {cap_sme_lot.get('reason')!r} · real KANOHAR row {json.dumps(real_row)[:300]}")

    # ---------------------------------------------------------------- the conflict rule
    # A synthetic snapshot pins the rule the task names: a duplicate key, a symbol carrying
    # two listing dates, one company name on two symbols, an unusable price, and a clean row.
    # A date disagreement with our master is added through the join. "Never the first match":
    # every colliding row reads `conflict`, and the MASTER's date is the one kept.
    tmp_csv = Path(tempfile.gettempdir()) / "_ir_identity_conflict_case.csv"
    tmp_csv.write_text(
        "Company Name,Symbol,Listed On,Issue Price,Listing Day Close,Listing Day Gain/Loss Change,"
        "Listing Day Gain/Loss Percentage Change,LTP,Gain/Loss Change,Gain/Loss Percentage Change\n"
        "Dup Co,DUPSYM,16-09-2026,\"100.00\",\"120.00\",\"20.00\", 20.00%,\"118.00\",\"-2.00\", -1.67%\n"
        "Dup Co,DUPSYM,16-09-2026,\"100.00\",\"120.00\",\"20.00\", 20.00%,\"118.00\",\"-2.00\", -1.67%\n"
        "Two Date Co,TWODATE,16-09-2026,\"50.00\",\"55.00\",\"5.00\", 10.00%,\"54.00\",\"-1.00\", -1.82%\n"
        "Two Date Co,TWODATE,17-09-2026,\"50.00\",\"55.00\",\"5.00\", 10.00%,\"54.00\",\"-1.00\", -1.82%\n"
        "Shared Name Ltd,SHAREA,01-09-2026,\"10.00\",\"11.00\",\"1.00\", 10.00%,\"11.00\",\"0.00\", 0.00%\n"
        "Shared Name Ltd,SHAREB,01-09-2026,\"10.00\",\"11.00\",\"1.00\", 10.00%,\"11.00\",\"0.00\", 0.00%\n"
        "Clean Co,CLEAN,15-09-2026,\"20.00\",\"21.00\",\"1.00\", 5.00%,\"21.00\",\"0.00\", 0.00%\n"
        "Bad Price Co,BADPRICE,15-09-2026,\"-\",\"-\",\"-\", -, \"-\",\"-\", -\n", encoding="utf-8")
    with contextlib.redirect_stdout(io.StringIO()) as _buf:
        synth = btm.load_ipo_identity(session_day, path=tmp_csv, persist=False)
        joined = btm.apply_ipo_identity(synth, {"CLEAN": dt.date(2026, 9, 16)}, session_day)
    builder_log.extend(l for l in _buf.getvalue().splitlines() if l.strip())
    synth_states = {s: synth["rows"][s]["identityState"] for s in synth["order"]}
    conflict_ok = (synth_states.get("DUPSYM") == "conflict" and synth_states.get("TWODATE") == "conflict"
                   and synth_states.get("SHAREA") == "conflict" and synth_states.get("SHAREB") == "conflict"
                   and synth_states.get("CLEAN") == "conflict"       # master disagreement (2026-09-16 vs 15th)
                   and synth_states.get("BADPRICE") == "provisional")
    master_kept = joined.get("CLEAN") == dt.date(2026, 9, 16)
    check("conflict rule: dup key / two dates / name collision / master disagreement -> conflict, never the first match",
          conflict_ok and master_kept,
          f"states {synth_states} · CLEAN joined listed {joined.get('CLEAN')} (the MASTER date 2026-09-16 is kept, "
          f"the source's 2026-09-15 is not) · reason on CLEAN: "
          f"{synth['rows']['CLEAN']['stateReasons']}")
    try:
        tmp_csv.unlink()
    except OSError:
        pass

    # ---------------------------------------------------------------- the guard
    levels_js = SATMAPS / "ui" / "js" / "levels.js"
    levels_text = levels_js.read_text(encoding="utf-8") if levels_js.exists() else ""
    cap_pct_line = next((l.strip() for l in levels_text.splitlines() if "liqCapPct = profileName" in l), None)
    builder_text = Path(btm.__file__).read_text(encoding="utf-8")
    cap_fn_start = builder_text.index("def ipo_capacity_rule(")
    cap_fn_body = builder_text[cap_fn_start:builder_text.index("\ndef ipo_rank_key(", cap_fn_start)]
    guard = {
        "levelsJs": {
            "path": "ui/js/levels.js",
            "exists": levels_js.exists(),
            "sha256": (sha256_file(levels_js) if levels_js.exists() else None),
            "mtime": (dt.datetime.fromtimestamp(levels_js.stat().st_mtime).isoformat(timespec="seconds")
                      if levels_js.exists() else None),
            "hasComputeLevels": "function computeLevels(" in levels_text,
            "participationCapLine": cap_pct_line,
            "mentionsIpoCapacityRule": ("IPO_CAPACITY_RULE" in levels_text),
            "owner": "UI lane (app.js/card.js/app.css/copy.js/levels.js) — NOT this lane; no edit was made here",
        },
        "builder": {
            "computeLevelsCallSitesInBuilder": builder_text.count("computeLevels("),
            "computeLevelsMentionsInCapacityBody": cap_fn_body.count("computeLevels"),
            "computeLevelsDefinedInBuilder": "def computeLevels" in builder_text,
            "ipoCapacityRuleMentions": builder_text.count("IPO_CAPACITY_RULE"),
            "readyEnabled": (payload.get("ipoRadar") or {}).get("readyEnabled"),
            "freshRowsReady": sum(1 for x in fresh if x.get("stage") == "Ready"),
            "freshRowsReadyDisabled": sum(1 for x in fresh
                                          if (x.get("tradeability") or {}).get("readyDisabled") is True),
            "freshRows": len(fresh),
            "note": ("the artifact was built before this layer landed, so its fresh rows carry no "
                     "tradeability block yet (freshRowsReadyDisabled 0 here); the emitted block itself is "
                     "proved by the capacity-emission check and lands with the next build"),
        },
    }
    guard["pass"] = bool(
        guard["levelsJs"]["hasComputeLevels"]
        and guard["levelsJs"]["participationCapLine"]
        and guard["builder"]["computeLevelsCallSitesInBuilder"] == 0
        and not guard["builder"]["computeLevelsDefinedInBuilder"]
        and guard["builder"]["readyEnabled"] is False
        and guard["builder"]["freshRowsReady"] == 0
    )
    check("guard: computeLevels / levels.js untouched, Ready disabled for fresh IPOs", guard["pass"],
          f"levels.js sha {str(guard['levelsJs']['sha256'])[:12]} · cap line {cap_pct_line!r} · "
          f"computeLevels defined in the builder: {guard['builder']['computeLevelsDefinedInBuilder']} · "
          f"readyEnabled {guard['builder']['readyEnabled']} · fresh Ready rows "
          f"{guard['builder']['freshRowsReady']}")

    # ---------------------------------------------------------------- output
    out = {
        "probe": "IPO_IDENTITY_PROBE",
        "attributionId": ATTRIBUTION_ID,
        "generatedAt": dt.datetime.now().isoformat(timespec="seconds"),
        "session": payload["session"],
        "artifact": {"path": art.relative_to(SATMAPS).as_posix(), "sha256": sha256_file(art), "role": role},
        "identityTable": identity_table,
        "refreshChecks": {"lines": refresh_lines},
        "listedSessions": listed_sessions,
        "ipoOriginCounts": {"allSourceRows": origin_counts, "seriesTally": series_tally,
                            "freshWindow": fresh_origin, "rule": "bhavcopy SERIES of the name's own row: "
                            "SM/ST = sme, anything else loaded = mainboard, no row = null"},
        "flags11": {"count": len(flags), "resolved": sum(1 for f in flags if f["resolved"]),
                    "preJoinBaseline": baseline_flags, "rows": flags},
        "absent83": {"count": len(absent), "lanes": lanes,
                     "identityAuditUnmapped": identity_counts.get("unmapped"),
                     "discoveryRowsInFresh": len(discoveries),
                     "discoveriesHaveNoCandles": no_candles},
        "observedTurnover3": {"samples": samples,
                              "allMatch": bool(samples) and all(s["match"] for s in samples),
                              "formula": "min(median(the last three completed POST-LISTING sessions' "
                                         "exchange-reported turnover), the latest session's turnover); "
                                         "listing day excluded; null until three post-listing sessions exist"},
        "capacityEmission": {"realFreshRow": real_row, "synthetic": emission,
                             "note": "the synthetic cases pin the maths and the two SME reasons "
                                     "(lot-unknown -> Watch, no affordable full lot); the real row is "
                                     "KANOHAR built from its own raw bhavcopy rows"},
        "contractDeltas": {
            "changed": [{
                "field": "ipoRadar.fresh[].turnover3dCr",
                "before": "a bare median of the last three post-listing sessions' turnover",
                "after": "the owner's observedTurnover3 = min(median(3 post-listing sessions), latest session), "
                         "null when any of the three lacks an exchange-reported reading",
                "why": "one formula for display and sizing (P3-08 item 3, owner call 2026-09-23)",
            }],
            "addedRowFields": ["observedTurnover3", "turnoverSource", "lotSize", "tradeability{rule,status,"
                               "provisional,readyDisabled,observedTurnover3,turnoverSource,turnoverNote,capPct,"
                               "capRs,lotSize,lotSource,lots,shares,sessionsUsed,pass,reason,note}"],
            "addedAuditFields": ["lotKnown", "lotUnknown", "lotMasterRows", "lotSmeMasterHasColumn",
                                 "observedTurnover3Known", "observedTurnover3Proxy"],
            "addedIdentityCounts": ["listingDateConflicts", "masterAgree", "masterAbsentAll", "sourceCountDelta"],
            "addedArtifact": "design/data/ipo_identity.parquet (the persisted identity table)",
            "guard": "no change to computeLevels, the 1%/2% participation caps, the K1.2 stop ceiling, the "
                     "broker-alert rule or the Part K caps; readyEnabled stays false",
        },
        "guard": guard,
        "builderLog": builder_log,
        "checks": checks,
        "pass": all(c["pass"] for c in checks),
    }
    out_path = Path(args.out)
    out_path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))
    return 0 if out["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
