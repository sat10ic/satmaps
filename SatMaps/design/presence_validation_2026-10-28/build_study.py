"""Rebuild the frozen presence study from point-in-time bhavcopy observations.

Run from the SatMaps repository root:
    python design/presence_validation_2026-10-28/build_study.py

The runner loads one canonical context and writes only under this study folder.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import hashlib
import json
import math
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
STUDY = Path(__file__).resolve().parent
WEB_TOOLS = ROOT / "web" / "tools"
if str(WEB_TOOLS) not in sys.path:
    sys.path.insert(0, str(WEB_TOOLS))

import cluster_radar as CR
import features as FE
import footprint as FP
import w4c_common as W
from snipes import rank_pct

START = dt.date(2026, 7, 1)
END = dt.date(2026, 10, 27)
LOAD_SESSIONS = 420
HORIZONS = (1, 3, 5, 10)
PARTICIPATION = ("delivery_z", "ticket_size_z", "volume_z", "pocket_pivot")
FLAGS = (
    "delivery_z", "ticket_size_z", "closing_lift", "closing_range", "volume_z",
    "pocket_pivot", "return_adr", "rs21", "nr7_or_inside", "span3_adr",
)
CORE = PARTICIPATION
IST = ZoneInfo("Asia/Kolkata")
SIGNAL_FIELDS = (
    "signal_date", "symbol", "series", "source_date", "source_file", "eligible", "liq_median_turnover_lacs",
    "close", "adr_pct", "delivery_z", "ticket_size_z", "closing_lift_adr", "closing_range", "volume_z",
    "pocket_pivot", "return_pct", "return_adr", "rs21_pct", "nr7", "inside_day", "span3_adr",
    "k", "core_count", "primary_calendar_known", "known_next_results", "pre_results_primary",
    "post_results_known", "post_results_participation", "general_participation", "general_top20",
    "volume_top20", "universe_baseline", "known_results_baseline", "pre_results_complement",
    "post_results_baseline", "flags_json", "evidence_json",
)
OUTCOME_FIELDS = (
    "signal_date", "symbol", "series", "entry_date", "entry_status", "entry_open_adj", "signal_close_adj",
    "gap_close_to_open_pct", "action_status", "path_complete", "incomplete_reason",
    "gross_return_h1_pct", "gross_return_h3_pct", "gross_return_h5_pct", "gross_return_h10_pct",
    "mfe5_pct", "mae5_pct", "reached_plus5_within5", "exit_series_path",
    "h1_path_status", "h3_path_status", "h5_path_status", "h10_path_status",
)


def _num(value):
    return value if value is not None and math.isfinite(float(value)) else None


def _ln(value):
    return math.log(value) if value is not None and value > 0 else None


def _round(value, digits=6):
    return None if value is None or not math.isfinite(float(value)) else round(float(value), digits)


def _bar_valid(bar):
    return bool(bar is not None and bar.o is not None and bar.h is not None and bar.l is not None
                and bar.c is not None and bar.o > 0 and bar.h >= bar.l > 0 and bar.c > 0)


def _load_series(raw_paths):
    """Recover EQ/BE from source CSV; canonical Bar intentionally omits series."""
    by_day = {}
    for date, path in raw_paths.items():
        chosen = {}
        with open(path, encoding="utf-8", errors="ignore", newline="") as fh:
            reader = csv.DictReader(fh)
            reader.fieldnames = [name.strip().lstrip("\ufeff") for name in reader.fieldnames or ()]
            for row in reader:
                symbol, series = (row.get("SYMBOL") or "").strip(), (row.get("SERIES") or "").strip()
                if not symbol or series not in ("EQ", "BE"):
                    continue
                if symbol not in chosen or series == "EQ":
                    chosen[symbol] = series
        if not chosen:
            raise RuntimeError(f"No EQ/BE series mapped for {date}: {path}")
        by_day[date] = chosen
    return by_day


def _parse_publication(value, fallback_day=None):
    """Return an IST-aware publication time and whether evidence was date-only."""
    if isinstance(value, (int, float)):
        # Feed event_ts values are Unix milliseconds.
        return dt.datetime.fromtimestamp(float(value) / 1000.0, dt.timezone.utc).astimezone(IST), False
    if value:
        raw = str(value).strip()
        try:
            parsed = dt.datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            parsed = None
        if parsed is not None:
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=IST)
            return parsed.astimezone(IST), len(raw) == 10
        try:
            day = dt.date.fromisoformat(raw[:10])
            return dt.datetime.combine(day, dt.time(23, 59, 59), IST), True
        except ValueError:
            pass
    if fallback_day:
        try:
            day = dt.date.fromisoformat(str(fallback_day)[:10])
            return dt.datetime.combine(day, dt.time(23, 59, 59), IST), True
        except ValueError:
            pass
    return None, False


def _read_jsonl(path):
    rows = []
    errors = []
    with open(path, encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except ValueError as exc:
                errors.append({"line": line_no, "error": str(exc)})
    if errors:
        raise ValueError(f"{path}: malformed JSON lines: {errors[:3]}")
    return rows


def _load_events(dates):
    feed_dir = ROOT / "design" / "data" / "feeds"
    announce = feed_dir / "announcements.jsonl"
    results = feed_dir / "ep_earnings_merged.jsonl"
    announce_meta = feed_dir / "announcements.meta.json"
    results_meta = feed_dir / "results_nse.meta.json"
    meta = {}
    for name, path in (("announcements", announce_meta), ("results", results_meta)):
        meta[name] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    board_rows = _read_jsonl(announce) if announce.exists() else []
    result_rows = _read_jsonl(results) if results.exists() else []
    board_by_symbol = defaultdict(list)
    board_stats = Counter()
    for row in board_rows:
        if row.get("kind") != "BOARD_MEETING" or not row.get("is_results"):
            continue
        symbol = row.get("symbol")
        meeting_day = row.get("meeting_date")
        published, date_only = _parse_publication(row.get("ts"), row.get("date"))
        if not symbol or not meeting_day or published is None:
            board_stats["missing_symbol_date_or_publication"] += 1
            continue
        board_stats["usable_rows"] += 1
        if str(meeting_day) <= published.date().isoformat():
            board_stats["meeting_not_after_intimation_day"] += 1
            continue
        board_by_symbol[symbol].append({
            "meeting_date": str(meeting_day), "published": published,
            "date_only": date_only, "seq_id": row.get("seq_id"),
        })

    # Dedupe filing rows by source identity; preserve the earliest known public filing per event.
    filings = defaultdict(list)
    filing_seen = set()
    filing_stats = Counter()
    for row in result_rows:
        if row.get("isUpcoming") is True:
            filing_stats["upcoming_not_a_released_result"] += 1
            continue
        symbol = row.get("symbol")
        filing_day = row.get("filing_day")
        if not symbol or not filing_day:
            filing_stats["missing_symbol_or_filing_day"] += 1
            continue
        if row.get("source") not in (None, "nse_announcements") and not row.get("nse_filed_at") and not row.get("event_ts"):
            filing_stats["no_publication_timestamp"] += 1
            continue
        published, date_only = _parse_publication(row.get("nse_filed_at") or row.get("event_ts"), filing_day)
        if published is None:
            filing_stats["no_publication_timestamp"] += 1
            continue
        key = (symbol, str(filing_day), str(row.get("quarter_label") or ""),
               str(row.get("period_end") or ""), str(row.get("nse_seq_id") or ""))
        if key in filing_seen:
            filing_stats["duplicate_rows"] += 1
            continue
        filing_seen.add(key)
        filings[symbol].append({
            "filing_day": str(filing_day), "published": published, "date_only": date_only,
            "source": row.get("source"), "seq_id": row.get("nse_seq_id"),
        })
        filing_stats["usable_rows"] += 1
    for rows in board_by_symbol.values():
        rows.sort(key=lambda x: x["published"])
    for rows in filings.values():
        rows.sort(key=lambda x: x["published"])
    date_index = {d: i for i, d in enumerate(dates)}
    return board_by_symbol, filings, meta, date_index, dict(board_stats), dict(filing_stats), (announce, results)


def _events_asof(symbol, cutoff, next_date, i, board_by_symbol, filings, session_dates):
    board_records = [x for x in board_by_symbol.get(symbol, ()) if x["published"] <= cutoff]
    latest_board = board_records[-1] if board_records else None
    known_next = bool(latest_board and latest_board["meeting_date"] == next_date)
    filing_records = [x for x in filings.get(symbol, ()) if x["published"] <= cutoff]
    recent = []
    for event in filing_records:
        event_day = event["filing_day"]
        prior_i = bisect.bisect_right(session_dates, event_day) - 1
        if prior_i >= 0 and i - 3 <= prior_i <= i:
            recent.append(event)
    latest_filing = max(recent, key=lambda x: x["published"]) if recent else None
    evidence = {
        "board_seq_id": latest_board.get("seq_id") if latest_board else None,
        "board_published_ist": latest_board["published"].isoformat() if latest_board else None,
        "board_date_only": latest_board["date_only"] if latest_board else None,
        "latest_board_meeting_date": latest_board.get("meeting_date") if latest_board else None,
        "result_seq_id": latest_filing.get("seq_id") if latest_filing else None,
        "result_published_ist": latest_filing["published"].isoformat() if latest_filing else None,
        "result_date_only": latest_filing["date_only"] if latest_filing else None,
        "result_filing_day": latest_filing.get("filing_day") if latest_filing else None,
        "result_source": latest_filing.get("source") if latest_filing else None,
    }
    return known_next, bool(latest_filing), evidence, bool(board_records)


def _adjusted_ohlc(sd, i):
    bar = sd.bars[i]
    if not _bar_valid(bar):
        return None
    adjusted, _ = sd.chain()
    if adjusted[i] is None or bar.c <= 0:
        return None
    factor = adjusted[i] / bar.c
    return tuple(v * factor for v in (bar.o, bar.h, bar.l, bar.c))


def _outcome(sd, series, i, signal_date, symbol, dates, series_by_day):
    row = {key: None for key in OUTCOME_FIELDS}
    row.update(signal_date=signal_date, symbol=symbol, series=series, entry_date=dates[i + 1] if i + 1 < len(dates) else None,
               entry_status="no_next_session", action_status="unassessed", path_complete=False,
               exit_series_path="", **{f"h{h}_path_status": "entry_unfilled" for h in HORIZONS})
    if series != "EQ":
        row.update(entry_status="non_EQ_series", action_status="not_applicable")
        return row
    if i + 1 >= len(dates):
        return row
    entry_series = series_by_day.get(dates[i + 1], {}).get(symbol)
    if entry_series != "EQ":
        row.update(entry_status="entry_non_EQ_or_unclassified_series", action_status="incomplete")
        return row
    entry_bar = sd.bars[i + 1]
    if not _bar_valid(entry_bar) or entry_bar.o is None or entry_bar.o <= 0:
        row.update(entry_status="missing_or_invalid_open", action_status="incomplete")
        return row
    if entry_bar.qty is None or entry_bar.qty <= 0:
        row.update(entry_status="zero_or_missing_entry_volume", action_status="incomplete")
        return row
    if entry_bar.h == entry_bar.l:
        row.update(entry_status="locked_entry_bar", action_status="incomplete")
        return row
    entry_ohlc = _adjusted_ohlc(sd, i + 1)
    signal_ohlc = _adjusted_ohlc(sd, i)
    if entry_ohlc is None or signal_ohlc is None:
        row.update(entry_status="unresolved_adjusted_entry", action_status="quarantined")
        return row
    entry = entry_ohlc[0]
    close_signal = signal_ohlc[3]
    row.update(entry_status="filled", entry_open_adj=_round(entry), signal_close_adj=_round(close_signal),
               gap_close_to_open_pct=_round((entry / close_signal - 1) * 100) if close_signal > 0 else None,
               action_status="checked", exit_series_path="EQ")

    path = []
    for j in range(i + 1, min(len(dates), i + 11)):
        bar = sd.bars[j]
        path_series = series_by_day.get(dates[j], {}).get(symbol)
        if path_series not in ("EQ", "BE"):
            path.append((j, None, "missing_or_unclassified_series"))
            continue
        if path_series == "BE":
            row["exit_series_path"] = "EQ_to_BE"
        ohlc = _adjusted_ohlc(sd, j)
        if not _bar_valid(bar) or ohlc is None:
            path.append((j, None, "missing_or_invalid_bar"))
            continue
        # A bad prior-close ratio marks an unresolved scale transition in the raw source.
        if bar.prev is not None and bar.prev > 0:
            ratio = bar.c / bar.prev
            if ratio <= 0.55 or ratio >= 1.80:
                path.append((j, ohlc, "scale_break"))
                continue
        path.append((j, ohlc, None))
    for horizon in HORIZONS:
        end = i + horizon
        if end >= len(dates):
            row[f"h{horizon}_path_status"] = "horizon_beyond_available_sessions"
            continue
        steps = [x for x in path if x[0] <= end]
        if len(steps) < horizon or any(x[2] for x in steps):
            row[f"h{horizon}_path_status"] = next((x[2] for x in steps if x[2]), "incomplete_observed_path")
            continue
        exit_close = steps[-1][1][3]
        row[f"gross_return_h{horizon}_pct"] = _round((exit_close / entry - 1) * 100)
        row[f"h{horizon}_path_status"] = "complete"
    first5 = [x for x in path[:5] if x[1] is not None and x[2] is None]
    if len(first5) == 5:
        high = max(x[1][1] for x in first5)
        low = min(x[1][2] for x in first5)
        row["mfe5_pct"] = _round((high / entry - 1) * 100)
        row["mae5_pct"] = _round((low / entry - 1) * 100)
        # Compare at the exported metric precision; arbitrary adjustment-chain
        # scale must not turn an exact +5% touch into a floating-point miss.
        row["reached_plus5_within5"] = bool(row["mfe5_pct"] >= 5.0)
    row["path_complete"] = row["gross_return_h5_pct"] is not None
    row["incomplete_reason"] = None if row["path_complete"] else row["h5_path_status"]
    if row["incomplete_reason"]:
        row["action_status"] = "quarantined" if row["incomplete_reason"] == "scale_break" else "incomplete"
    return row


def _write_csv(path, fields, rows):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _canonical_z(series, i):
    return FP.zscore(series, i)


def _frozen_flags(delivery_z, trade_z, closing_lift, closing_range, volume_z, pocket,
                  return_adr, rs21, nr7, inside, span3):
    return {
        "delivery_z": delivery_z >= 2 if delivery_z is not None else None,
        "ticket_size_z": trade_z >= 1.5 if trade_z is not None else None,
        "closing_lift": closing_lift >= 0.5 if closing_lift is not None else None,
        "closing_range": closing_range >= 0.85 if closing_range is not None else None,
        "volume_z": volume_z >= 2 if volume_z is not None else None,
        "pocket_pivot": pocket,
        "return_adr": return_adr >= 1.5 if return_adr is not None else None,
        "rs21": rs21 >= 90 if rs21 is not None else None,
        "nr7_or_inside": (bool(nr7) or bool(inside)) if nr7 is not None or inside is not None else None,
        "span3_adr": span3 <= 1.1 if span3 is not None else None,
    }


def _latest_parity(ctx, series_by_day, rs_pct_by_day):
    saved_features_path = ROOT / "web" / "public" / "data" / "features.json"
    saved_fp_dir = ROOT / "web" / "public" / "data" / "footprint"
    saved_features = json.loads(saved_features_path.read_text(encoding="utf-8")) if saved_features_path.exists() else {}
    latest_day = ctx.dates[ctx.i]
    result = {"session": latest_day, "features_file_session": saved_features.get("session"),
              "feature_comparisons": {}, "footprint_comparisons": {},
              "note": "Comparisons are meaningful only when saved session equals the reconstructed session."}
    if saved_features.get("session") == latest_day:
        mismatches = Counter()
        compared = Counter()
        for symbol, expected in (saved_features.get("stocks") or {}).items():
            sd = ctx.S.get(symbol)
            if sd is None or not sd.bars[ctx.i] or not sd.liq(ctx.i)[0]:
                continue
            H = FE.hist_from_stock(sd)
            i = ctx.i
            coil, nr4, nr7, inside = FE.compression(H, i)
            pp = FE.pocket_pivot_at(H, i)
            computed = {
                "adrPct": sd.adr(i), "coil3Adr": coil, "nr7": nr7, "insideDay": inside,
                "pocketPivot": pp, "returnAdr": (sd.ret[i] / sd.adr(i)) if sd.ret[i] is not None and sd.adr(i) else None,
                "volumeZ": _canonical_z([_ln(b.qty) if b is not None else None for b in sd.bars], i),
                "rs21": rs_pct_by_day.get(i, {}).get(symbol),
            }
            for field, actual in computed.items():
                if field not in expected:
                    continue
                compared[field] += 1
                if expected[field] is None or actual is None:
                    mismatch = (expected[field] is None) != (actual is None)
                elif isinstance(expected[field], bool):
                    mismatch = bool(expected[field]) != bool(actual)
                else:
                    precision = 1 if field == "rs21" else 4
                    mismatch = round(float(expected[field]), precision) != round(float(actual), precision)
                mismatches[field] += int(mismatch)
        result["feature_comparisons"] = {k: {"compared": compared[k], "mismatches": mismatches[k]} for k in sorted(compared)}
    else:
        result["feature_comparisons"] = {"status": "saved feature session differs; no parity claim"}

    # Footprint output files are per-symbol; compare latest metrics for the matched session only.
    matched = 0
    mismatch = Counter()
    for symbol, sd in ctx.S.items():
        p = saved_fp_dir / f"{symbol}.json"
        if not p.exists() or not sd.bars[ctx.i]:
            continue
        saved = json.loads(p.read_text(encoding="utf-8"))
        if saved.get("session") != latest_day:
            continue
        actual = sd.fp(ctx.i)
        matched += 1
        if saved.get("latest") != actual.get("class"):
            mismatch["class"] += 1
        for src, dst in (("dvz", "dvz"), ("tz", "tz"), ("ls", "LS"), ("dcr", "DCR"), ("svz", "svz")):
            exp, got = saved.get(src), actual.get(dst)
            if exp is None or got is None:
                mismatch[src] += int((exp is None) != (got is None))
            elif round(float(exp), 2) != round(float(got), 2):
                mismatch[src] += 1
    result["footprint_comparisons"] = {"matched_symbols": matched, "mismatches": dict(mismatch)}
    return result


def build(ctx, output_dir=STUDY):
    """Pure runner over one already-loaded context; returns coverage diagnostics."""
    dates = ctx.dates
    date_index = {d: i for i, d in enumerate(dates)}
    start_i = next((i for i, d in enumerate(dates) if d >= START.isoformat()), len(dates))
    end_i = max((i for i, d in enumerate(dates) if d <= END.isoformat()), default=-1)
    if start_i >= len(dates) or end_i < start_i:
        raise RuntimeError(f"requested study window absent; loaded {dates[0] if dates else None}..{dates[-1] if dates else None}")

    import bhav_store as B
    sessions = B.sessions(upto=END.isoformat())
    wanted = set(dates)
    raw_paths = {d: p for d, p in sessions if d in wanted}
    missing_sources = sorted(wanted - set(raw_paths))
    missing_dates = sorted(wanted - set(raw_paths))
    if missing_sources:
        raise RuntimeError(f"raw source paths absent for loaded sessions: {missing_sources[:5]}")
    series_end = min(len(dates), end_i + 11)
    series_by_day = _load_series({d: raw_paths[d] for d in dates[start_i:series_end]})
    board_by_symbol, filings, feed_meta, _event_date_index, board_stats, filing_stats, feed_paths = _load_events(dates)

    symbols = sorted(ctx.S)
    # Keep only the two log series needed by the frozen z checks. The full bars stay
    # in the one canonical context; no second dataframe or price store is created.
    log_volume = {s: [_ln(b.qty) if b is not None else None for b in ctx.S[s].bars] for s in symbols}
    rs_pct_by_day = {}
    eligible_by_day = {}
    hist_by_symbol = {}
    for i in range(start_i, end_i + 1):
        eligible = []
        returns = []
        for symbol in symbols:
            sd = ctx.S[symbol]
            bar = sd.bars[i]
            if not _bar_valid(bar) or sd.ret[i] is None or not sd.liq(i)[0]:
                continue
            eligible.append(symbol)
            returns.append(sd.retn(i, 21))
        import numpy as np
        vals = np.array([x if x is not None else np.nan for x in returns], dtype=float)
        ranks = rank_pct(vals, np.ones(len(vals), dtype=bool))
        rs_pct_by_day[i] = {symbol: (float(ranks[j]) if np.isfinite(ranks[j]) else None)
                            for j, symbol in enumerate(eligible)}
        eligible_by_day[i] = eligible

    # Event cohort labels must not narrow the row universe before the join.
    quality = {
        "period": {"requested_start": START.isoformat(), "requested_end": END.isoformat(),
                    "loaded_start": dates[0], "loaded_end": dates[-1], "signal_start": dates[start_i],
                    "signal_end": dates[end_i], "mature_end_by_horizon": {}},
        "sessions_loaded": len(dates), "missing_source_dates": missing_dates,
        "feed_meta": feed_meta, "board_event_source_counts": board_stats, "result_filing_source_counts": filing_stats,
        "eligible_rows": 0, "eq_eligible_rows": 0, "signal_counts": Counter(), "entry_counts": Counter(),
        "incomplete_paths": Counter(), "horizon_coverage": {str(h): Counter() for h in HORIZONS},
        "calendar_coverage": Counter(), "warnings": [],
    }

    os.makedirs(output_dir, exist_ok=True)
    signal_path, outcome_path = Path(output_dir) / "signal_rows.csv", Path(output_dir) / "outcomes.csv"
    with open(signal_path, "w", encoding="utf-8", newline="") as signal_fh, \
            open(outcome_path, "w", encoding="utf-8", newline="") as outcome_fh:
      signal_writer = csv.DictWriter(signal_fh, fieldnames=SIGNAL_FIELDS, extrasaction="raise")
      outcome_writer = csv.DictWriter(outcome_fh, fieldnames=OUTCOME_FIELDS, extrasaction="raise")
      signal_writer.writeheader()
      outcome_writer.writeheader()
      for i in range(start_i, end_i + 1):
        signal_date = dates[i]
        next_date = dates[i + 1] if i + 1 < len(dates) else ""
        cutoff = dt.datetime.combine(dt.date.fromisoformat(signal_date), dt.time(23, 59, 59), IST)
        daily_rows = []
        # Cross-sectional order fixed by symbol, matching snipes.rank_pct tie behavior.
        for symbol in eligible_by_day[i]:
            series = series_by_day[signal_date].get(symbol)
            if series not in ("EQ", "BE"):
                continue
            sd = ctx.S[symbol]
            bar = sd.bars[i]
            hist = hist_by_symbol.get(symbol)
            if hist is None:
                hist = FE.hist_from_stock(sd)
                hist_by_symbol[symbol] = hist
            fp = sd.fp(i)
            adr = sd.adr(i)
            delivery_z = fp.get("dvz")
            trade_z = fp.get("tz")
            volume_z = _canonical_z(log_volume[symbol], i)
            closing_lift = fp.get("LS")
            closing_range = fp.get("DCR")
            pocket = FE.pocket_pivot_at(hist, i)
            return_adr = (sd.ret[i] / adr) if sd.ret[i] is not None and adr else None
            raw_rs21 = rs_pct_by_day[i].get(symbol)
            rs21 = round(raw_rs21, 1) if raw_rs21 is not None else None
            span3, _, nr7, inside = FE.compression(hist, i)
            flags = _frozen_flags(delivery_z, trade_z, closing_lift, closing_range, volume_z,
                                  pocket, return_adr, rs21, nr7, inside, span3)
            k = sum(v is True for v in flags.values())
            core = sum(flags[x] is True for x in CORE)
            known_next, post_known, evidence, board_seen = _events_asof(
                symbol, cutoff, next_date, i, board_by_symbol, filings, dates)
            core_pass = k >= 3 and core >= 1
            primary = series == "EQ" and known_next and core_pass
            post = series == "EQ" and post_known and core_pass
            row = {
                "signal_date": signal_date, "symbol": symbol, "series": series,
                "source_date": signal_date, "source_file": str(raw_paths[signal_date]), "eligible": True,
                "liq_median_turnover_lacs": _round(sd.liq(i)[2]), "close": _round(bar.c),
                "adr_pct": _round(adr), "delivery_z": _round(delivery_z),
                "ticket_size_z": _round(trade_z), "closing_lift_adr": _round(closing_lift),
                "closing_range": _round(closing_range), "volume_z": _round(volume_z),
                "pocket_pivot": pocket, "return_pct": _round(sd.ret[i]),
                "return_adr": _round(return_adr), "rs21_pct": _round(rs21),
                "nr7": nr7, "inside_day": inside, "span3_adr": _round(span3),
                "k": k, "core_count": core, "primary_calendar_known": board_seen,
                "known_next_results": known_next, "pre_results_primary": primary,
                "post_results_known": post_known, "post_results_participation": post,
                "general_participation": series == "EQ" and core_pass, "general_top20": False, "volume_top20": False,
                "universe_baseline": series == "EQ", "known_results_baseline": series == "EQ" and known_next,
                "pre_results_complement": series == "EQ" and known_next and not core_pass,
                "post_results_baseline": series == "EQ" and post_known,
                "flags_json": json.dumps(flags, separators=(",", ":")),
                "evidence_json": json.dumps(evidence, separators=(",", ":")),
            }
            daily_rows.append((row, k, delivery_z, trade_z, volume_z, symbol,
                               _outcome(sd, series, i, signal_date, symbol, dates, series_by_day)))
            quality["eligible_rows"] += 1
            quality["eq_eligible_rows"] += int(series == "EQ")
            quality["calendar_coverage"]["board_row_seen_asof"] += int(board_seen)
            quality["calendar_coverage"]["board_known_next_session"] += int(known_next)
            quality["calendar_coverage"]["post_results_known"] += int(post_known)
            quality["signal_counts"]["k_ge_3_core_ge_1"] += int(core_pass)
            quality["signal_counts"]["primary_pre_results"] += int(primary)
            quality["signal_counts"]["post_results"] += int(post)
        # General top20 is selected from the prefiltered cohort, after joining the full universe.
        eligible_ranked = [x for x in daily_rows if x[0]["general_participation"]]
        ranked = sorted(eligible_ranked, key=lambda x: (-x[1],
                         -(x[2] if x[2] is not None else -math.inf),
                         -(x[3] if x[3] is not None else -math.inf), x[5]))
        general_top = {x[5] for x in ranked[:20]}
        vol_ranked = sorted((x for x in daily_rows if x[0]["series"] == "EQ"),
                            key=lambda x: (-(x[4] if x[4] is not None else -math.inf), x[5]))
        volume_top = {x[5] for x in vol_ranked[:20]}
        for row, _, _, _, _, symbol, outcome in daily_rows:
            row["general_top20"] = symbol in general_top
            row["volume_top20"] = symbol in volume_top
            signal_writer.writerow(row)
            outcome_writer.writerow(outcome)
            quality["entry_counts"][outcome["entry_status"]] += 1
            for h in HORIZONS:
                quality["horizon_coverage"][str(h)][outcome[f"h{h}_path_status"]] += 1
            if not outcome["path_complete"]:
                quality["incomplete_paths"][outcome["incomplete_reason"] or outcome["entry_status"]] += 1
        if (i - start_i) % 10 == 0 or i == end_i:
            print(f"Built {signal_date}: {quality['eligible_rows']} historical stock-date rows", flush=True)

    if not quality["eq_eligible_rows"]:
        raise RuntimeError("Historical study has zero eligible EQ rows; refuse an empty success")
    quality["signal_counts"] = dict(quality["signal_counts"])
    quality["entry_counts"] = dict(quality["entry_counts"])
    quality["incomplete_paths"] = dict(quality["incomplete_paths"])
    quality["horizon_coverage"] = {h: dict(c) for h, c in quality["horizon_coverage"].items()}
    quality["calendar_coverage"] = dict(quality["calendar_coverage"])
    for horizon in HORIZONS:
        latest = min(end_i, len(dates) - horizon - 1)
        quality["period"]["mature_end_by_horizon"][str(horizon)] = (
            {"last_signal_date": dates[latest], "last_exit_date": dates[latest + horizon]}
            if latest >= start_i else None)
    if feed_meta.get("announcements") is None:
        quality["warnings"].append("No announcements metadata; historical board-intimation cohort is not interpretable.")
    if feed_meta.get("results") is None:
        quality["warnings"].append("No results metadata; historical post-results cohort is not interpretable.")
    quality["point_in_time_sources"] = {
        "raw_session_sha256": {d: _sha256(raw_paths[d]) for d in dates},
        "feed_sha256": {str(p.relative_to(ROOT)): _sha256(p) for p in feed_paths if p.exists()},
        "policy_sha256": _sha256(STUDY / "PREREG.md"),
        "runner_sha256": _sha256(Path(__file__)),
    }
    quality["feature_parity_latest"] = _latest_parity(ctx, series_by_day, rs_pct_by_day)

    with open(Path(output_dir) / "quality_summary.json", "w", encoding="utf-8") as fh:
        json.dump(quality, fh, indent=2, ensure_ascii=False, default=str)
        fh.write("\n")
    return quality


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", type=Path, default=STUDY)
    args = ap.parse_args(argv)
    ctx = W.load_ctx(upto=END.isoformat(), sessions=LOAD_SESSIONS)
    print(f"Loaded {len(ctx.dates)} sessions and {len(ctx.S)} historical symbols", flush=True)
    summary = build(ctx, args.out_dir)
    print(json.dumps({"loaded_sessions": summary["sessions_loaded"], "eligible_rows": summary["eligible_rows"],
                      "signal_counts": summary["signal_counts"], "entry_counts": summary["entry_counts"],
                      "feature_parity_latest": summary["feature_parity_latest"]}, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
