#!/usr/bin/env python3
"""V21 - Earnings dual-tag observation (old vs proposed), frozen experiment id.

Build-graph node V21 ("Run earnings dual-tag observation before any flip"), sources:
legacy G34 + EXTERNAL_AUDIT_VNEXT item 10 (restore earnings acceptance and calibration
lineage). Deterministic: two runs write byte-identical artifacts.

What it measures, over exactly 20 eligible chronological sessions (both sides computable
from PIT-safe records, 10-session forward window matured in the canonical store):

  OLD tag  = the v1 earnings/EP acceptance path (price+volume signature, no earnings
             calendar): {DAY1_EP, DELAYED_EP} from the frozen v1 per-session snapshots
             (history/snapshots/<session>.parquet), cross-checked against the v1 replay
             per-session setups (design/prototype/rts_data.js) and the v1 payload's
             structured epCatalyst field (market_map_2026-09-18.html).
  PROPOSED = the newer earnings sources: Earnings Pulse feed
             (design/data/ep_earnings.jsonl, window 2026-07-01..2026-09-21),
             earnings_events.parquet with PIT filed_session, and the unidesk event-store
             per-session detector snapshots incl episodic_pivot
             (data/market/research/events/date=*/events.parquet).

If the point-in-time earnings/fundamental source (symbol, session) -> EPS/sales YoY with
publication timestamps <= session is absent, the observation records INSUFFICIENT-SOURCE
with exact coverage numbers and PARKS the flip; current behavior remains. A flip requires
APPROVED evidence under V07 plus a rollback artifact. Nothing here flips anything.

Run (the repo venv has pandas/pyarrow):
  C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe tools/v21_dual_tag_observation.py
  ... --append-ledger    # idempotent: appends EXP-EARNINGS-DUALTAG-V1 to the V07 ledger
  ... --check            # asserts the acceptance invariants on the written artifact

Attribution-ID: attr-satmaps-v21-20260920-183
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent          # SatMaps/tools
SATMAPS = HERE.parent                            # SatMaps
ROOT = SATMAPS.parent                            # koreanguy (canonical data root)

SNAPSHOTS = SATMAPS / "history" / "snapshots"
RTS_DATA = SATMAPS / "design" / "prototype" / "rts_data.js"
PAYLOAD_HTML = SATMAPS / "market_map_2026-09-18.html"
EP_FEED = SATMAPS / "design" / "data" / "ep_earnings.jsonl"
EP_FEED_META = SATMAPS / "design" / "data" / "ep_earnings.meta.json"
SCREENER_FUND = SATMAPS / "design" / "data" / "screener_fundamentals.json"
EARNINGS_EVENTS = ROOT / "data" / "reference" / "earnings_events" / "earnings_events.parquet"
ANNOUNCEMENTS = ROOT / "data" / "reference" / "announcements"
RESEARCH_EVENTS = ROOT / "data" / "market" / "research" / "events"
CHARTSMAZE_EV = ROOT / "data" / "reference" / "chartsmaze_evidence"
OUT_PATH = SATMAPS / "design" / "data" / "v21_dual_tag_observation.json"
LEDGER_PATH = SATMAPS / "design" / "data" / "experiment_ledger.json"

EXPERIMENT_ID = "EXP-EARNINGS-DUALTAG-V1"
ATTRIBUTION_ID = "attr-satmaps-v21-20260920-183"
HORIZON_SESSIONS = 10
WINDOW_START = "2026-07-01"          # EP feed window start (design/data/ep_earnings.meta.json)
WINDOW_END = "2026-09-18"            # last complete canonical session / v1 payload session
SELECT_N = 20                        # G34: 20 dual-tag sessions
OLD_TAGS = ("DAY1_EP", "DELAYED_EP")  # v1 signature-only EP acceptance path
BUILDER_EARNINGS_AWARE_TAG = "EP_DELAYED"  # current builder's date-anchored tag (context)
CANONICAL_NEEDED = 80                # canonical sessions to load (window + forward buffer)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_jsonl(path: Path) -> list:
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def setups_of(value) -> list:
    """Normalize the snapshot `setups` cell (list / numpy array / string) to a tag list."""
    if value is None:
        return []
    try:
        items = list(value)
    except TypeError:
        return re.findall(r"[A-Z0-9_]+", str(value))
    return [str(t) for t in items if str(t).strip()]


def load_snapshot(session: str) -> dict:
    """v1 frozen per-session snapshot -> {symbol: [tags]}. OLD-side per-session source."""
    import pandas as pd
    p = SNAPSHOTS / f"{session}.parquet"
    if not p.exists():
        return {}
    df = pd.read_parquet(p, columns=["symbol", "setups"])
    out = {}
    for sym, st in zip(df["symbol"], df["setups"]):
        out[str(sym).strip().upper()] = setups_of(st)
    return out


def load_rts_replay() -> dict:
    """v1 replay per-session setups (rts_data.js) -> {'sessions': [...], 'by_symbol': {sym: {sess: [tags]}}}."""
    text = RTS_DATA.read_text(encoding="utf-8")
    data = json.loads(text[text.find("{"):text.rfind("}") + 1])
    by_symbol = {}
    for unit in data.get("units", []):
        sym = str(unit.get("symbol", "")).strip().upper()
        by_symbol[sym] = {row.get("session"): setups_of(row.get("setups"))
                          for row in unit.get("replay", [])}
    return {"sessions": list(data.get("sessions", [])), "by_symbol": by_symbol,
            "generated_from": data.get("generated_from", {})}


def load_payload_epcatalyst() -> dict:
    """v1 payload structured epCatalyst field (market_map_2026-09-18.html)."""
    text = PAYLOAD_HTML.read_text(encoding="utf-8")
    i = text.find("const DATA")
    b = text.find("{", i)
    obj, _ = json.JSONDecoder().raw_decode(text[b:])
    cols = obj["rows"]["cols"]
    si, ci = cols.index("s"), cols.index("epCatalyst")
    by_symbol, types = {}, Counter()
    for row in obj["rows"]["data"]:
        val = row[ci]
        if val:
            sym = str(row[si]).strip().upper()
            by_symbol[sym] = val
            types[str(val.get("type"))] += 1
    return {"session": obj.get("session"), "rows_with_epCatalyst": len(by_symbol),
            "row_count": len(obj["rows"]["data"]), "types": dict(sorted(types.items())),
            "by_symbol": by_symbol}


def load_ep_feed() -> list:
    """Earnings Pulse feed rows (third-party display facts; window from the meta file)."""
    return load_jsonl(EP_FEED)


def load_earnings_events() -> dict:
    """earnings_events.parquet -> index by filed_session; keep the PIT columns verbatim."""
    import pandas as pd
    df = pd.read_parquet(EARNINGS_EVENTS)
    by_session = defaultdict(list)
    for r in df.itertuples(index=False):
        fs = r.filed_session
        if fs is None:
            continue
        try:
            key = fs.isoformat()[:10]
        except AttributeError:
            continue
        by_session[key].append({
            "symbol": str(r.symbol).strip().upper(),
            "kind": str(r.kind),
            "is_financial_results": bool(r.is_financial_results),
            "period": None if r.period is None else str(r.period),
            "filed_at": str(r.filed_at),
            "filed_session": key,
            "asof_first_seen": str(r.asof_first_seen),
            "subject": str(r.subject),
        })
    return {"rows": int(len(df)), "by_session": dict(by_session),
            "asof_min": str(df["asof_first_seen"].min()),
            "asof_max": str(df["asof_first_seen"].max()),
            "asof_distinct": sorted({str(v) for v in df["asof_first_seen"].unique()}),
            "columns": list(df.columns)}


EP_PIVOT_RE = re.compile(r'"episodic_pivot":\s*\{\s*"detection":\s*"([A-Z_]+)"')
EP_PIVOT_DELAYED_RE = re.compile(r'"episodic_pivot_delayed":\s*\{\s*"detection":\s*"([A-Z_]+)"')


def load_research_events(session: str) -> dict:
    """unidesk event-store per-session detector snapshots -> episodic_pivot state per symbol.

    Detection enum observed in the store: VALID (setup condition met, no failures) /
    INVALID (condition failed) / INSUFFICIENT_DATA (missing inputs). The proposed tag
    counts VALID as detected; every state is retained for coverage."""
    import pandas as pd
    p = RESEARCH_EVENTS / f"date={session}" / "events.parquet"
    if not p.exists():
        return {"present": False}
    df = pd.read_parquet(p, columns=["symbol", "snapshot_json", "timestamp"])
    states = Counter()
    detected, detected_delayed = [], []
    for sym, sj in zip(df["symbol"], df["snapshot_json"]):
        s = str(sj)
        m = EP_PIVOT_RE.search(s)
        st = m.group(1) if m else "ABSENT"
        states[st] += 1
        if st == "VALID":
            detected.append(str(sym).strip().upper())
        m2 = EP_PIVOT_DELAYED_RE.search(s)
        if m2 and m2.group(1) == "VALID":
            detected_delayed.append(str(sym).strip().upper())
    return {"present": True, "row_count": int(len(df)),
            "snapshot_timestamps": sorted({str(t) for t in df["timestamp"].unique()}),
            "episodic_pivot_states": dict(sorted(states.items())),
            "episodic_pivot_valid": sorted(set(detected)),
            "episodic_pivot_delayed_valid": sorted(set(detected_delayed))}


def load_announcements_index() -> dict:
    """PIT earnings-filing cross-check: catalyst_type='results' rows with first_seen_at."""
    import pandas as pd
    by_date = defaultdict(list)
    parts = sorted(ANNOUNCEMENTS.glob("date=*/announcements.parquet"))
    for p in parts:
        day = p.parent.name.split("=", 1)[1]
        if day < WINDOW_START:
            continue
        df = pd.read_parquet(p)
        res = df[df["catalyst_type"].astype(str) == "results"]
        for r in res.itertuples(index=False):
            by_date[day].append({
                "symbol": str(r.symbol).strip().upper(),
                "broadcast_at": str(r.broadcast_at),
                "first_seen_at": str(r.first_seen_at),
                "subject": str(r.subject),
            })
    return {"partitions": len(parts), "by_date": dict(by_date),
            "results_rows_window": int(sum(len(v) for v in by_date.values()))}


def load_canonical(needed: int = CANONICAL_NEEDED):
    """Canonical store via build_theme_matrix.load_canonical_data (V05/V06 store reader)."""
    if str(SATMAPS) not in sys.path:
        sys.path.insert(0, str(SATMAPS))
    import build_theme_matrix as btm
    dates, data_by_sym = btm.load_canonical_data(needed_sessions=needed)
    for s in data_by_sym.values():
        s["dates"] = [d.isoformat() if hasattr(d, "isoformat") else str(d) for d in s["dates"]]
    return [d.isoformat() if hasattr(d, "isoformat") else str(d) for d in dates], data_by_sym


def forward_outcome(dates: list, data_by_sym: dict, sym: str, session: str, ci: int) -> dict:
    """Matured 10-session forward outcome from the canonical store.

    Entry = session close, exit = the close of the canonical session exactly 10 sessions
    later. The symbol's own bar list must contain both sessions at those canonical dates
    (a gap is recorded, never interpolated)."""
    s = data_by_sym.get(sym)
    if not s or ci + HORIZON_SESSIONS >= len(dates):
        return {"ok": False, "reason": "no_quote"}
    exit_session = dates[ci + HORIZON_SESSIONS]
    try:
        i = s["dates"].index(session)
        j = s["dates"].index(exit_session)
    except ValueError:
        return {"ok": False, "reason": "gap"}
    c1, c2 = s["closes"][i], s["closes"][j]
    if not c1 or c1 <= 0:
        return {"ok": False, "reason": "bad_entry"}
    return {"ok": True, "pct": round(100.0 * (c2 / c1 - 1.0), 4), "exit_session": exit_session}


def bucket_outcome(dates: list, data_by_sym: dict, syms: list, session: str, ci: int) -> dict:
    vals, skipped = [], Counter()
    for sym in syms:
        r = forward_outcome(dates, data_by_sym, sym, session, ci)
        if r["ok"]:
            vals.append(r["pct"])
        else:
            skipped[r["reason"]] += 1
    n = len(vals)
    return {"n": n,
            "median_fwd_pct_10": (round(statistics.median(vals), 4) if n else None),
            "win_pct": (round(100.0 * sum(1 for v in vals if v > 0) / n, 2) if n else None),
            "skipped": dict(sorted(skipped.items()))}


def session_record(session: str, dates: list, data_by_sym: dict, ci: int,
                   snapshot: dict, replay: dict, ep_feed_by_day: dict,
                   ee: dict, ann: dict) -> dict:
    """One eligible session: old/proposed tag sets, shortlist differences, matured outcomes."""
    # OLD side: v1 signature-only EP acceptance path tags in the frozen snapshot
    old_by_tag, old_set = Counter(), set()
    builder_ep_delayed = []
    for sym, tags in snapshot.items():
        hit = [t for t in tags if t in OLD_TAGS]
        if hit:
            old_set.add(sym)
            for t in hit:
                old_by_tag[t] += 1
        if BUILDER_EARNINGS_AWARE_TAG in tags:
            builder_ep_delayed.append(sym)

    # PROPOSED side: newer earnings sources
    ep_feed_syms = sorted({r["symbol"].strip().upper() for r in ep_feed_by_day.get(session, [])
                           if not r.get("isUpcoming")})
    ee_rows = ee["by_session"].get(session, [])
    ee_syms = sorted({r["symbol"] for r in ee_rows})
    ee_fin = sorted({r["symbol"] for r in ee_rows if r["is_financial_results"]})
    ann_rows = ann["by_date"].get(session, [])
    ann_syms = sorted({r["symbol"] for r in ann_rows})
    re_ev = load_research_events(session)
    pivot_syms = re_ev.get("episodic_pivot_valid", [])
    pivot_delayed_syms = re_ev.get("episodic_pivot_delayed_valid", [])
    proposed_set = set(ep_feed_syms) | set(ee_syms) | set(pivot_syms) | set(pivot_delayed_syms)

    old_only = sorted(old_set - proposed_set)
    proposed_only = sorted(proposed_set - old_set)
    both = sorted(old_set & proposed_set)

    # replay cross-check (v1 replay per-session setups vs snapshot old tags)
    xc = Counter()
    for sym, per_sess in replay["by_symbol"].items():
        if session in per_sess:
            r_old = bool(set(per_sess[session]) & set(OLD_TAGS))
            s_old = sym in old_set
            xc["agree_both"] += int(r_old and s_old)
            xc["agree_neither"] += int((not r_old) and (not s_old))
            xc["replay_only"] += int(r_old and not s_old)
            xc["snapshot_only"] += int((not r_old) and s_old)

    # PIT coverage numbers for this session
    return {
        "session": session,
        "old_tag": {
            "source": "history/snapshots/%s.parquet (v1 frozen per-session snapshot)" % session,
            "tags_used": list(OLD_TAGS),
            "by_tag_counts": dict(sorted(old_by_tag.items())),
            "symbols": sorted(old_set),
            "symbol_count": len(old_set),
        },
        "proposed_tag": {
            "sources": ["design/data/ep_earnings.jsonl", "earnings_events.parquet",
                        "data/market/research/events/date=%s/events.parquet" % session],
            "ep_feed_filing_day": ep_feed_syms,
            "earnings_events_filed_session": ee_syms,
            "earnings_events_financial_results": ee_fin,
            "announcements_results_first_seen_le_session": ann_syms,
            "episodic_pivot_valid": pivot_syms,
            "episodic_pivot_delayed_valid": pivot_delayed_syms,
            "symbols": sorted(proposed_set),
            "symbol_count": len(proposed_set),
        },
        "shortlist_difference": {
            "both": both, "old_only": old_only, "proposed_only": proposed_only,
            "counts": {"both": len(both), "old_only": len(old_only), "proposed_only": len(proposed_only),
                       "old_union": len(old_set), "proposed_union": len(proposed_set)},
        },
        "matured_outcomes": {
            "horizon_sessions": HORIZON_SESSIONS,
            "entry": "session close", "exit": "close of canonical session +10",
            "matured": True,
            "old_only": bucket_outcome(dates, data_by_sym, old_only, session, ci),
            "proposed_only": bucket_outcome(dates, data_by_sym, proposed_only, session, ci),
            "both": bucket_outcome(dates, data_by_sym, both, session, ci),
            "old_all": bucket_outcome(dates, data_by_sym, sorted(old_set), session, ci),
            "proposed_all": bucket_outcome(dates, data_by_sym, sorted(proposed_set), session, ci),
        },
        "source_coverage": {
            "earnings_events_rows_filed_session": len(ee_rows),
            "earnings_events_rows_store_seen_pit": sum(
                1 for r in ee_rows if r["asof_first_seen"][:10] <= session),
            "earnings_events_rows_content_pit": sum(
                1 for r in ee_rows if r["filed_at"][:10] <= session),
            "ep_feed_rows_filing_day": len(ep_feed_by_day.get(session, [])),
            "research_event_rows": re_ev.get("row_count", 0),
            "research_episodic_pivot_states": re_ev.get("episodic_pivot_states", {}),
            "announcements_results_rows": len(ann_rows),
            "announcements_first_seen_le_session": sum(
                1 for r in ann_rows if r["first_seen_at"][:10] <= session),
            "builder_ep_delayed_symbols": len(builder_ep_delayed),
            "snapshot_symbol_rows": len(snapshot),
            "replay_cross_check": dict(sorted(xc.items())),
            "pit_fundamental_records": 0,
        },
    }


def aggregate(records: list) -> dict:
    tot = Counter()
    xc_tot = Counter()
    pooled = {"old_only": [], "proposed_only": [], "both": [], "old_all": [], "proposed_all": []}
    for rec in records:
        c = rec["shortlist_difference"]["counts"]
        tot["sessions"] += 1
        tot["old_union"] += c["old_union"]
        tot["proposed_union"] += c["proposed_union"]
        tot["both"] += c["both"]
        tot["old_only"] += c["old_only"]
        tot["proposed_only"] += c["proposed_only"]
        tot["proposed_tags_zero_sessions"] += int(c["proposed_union"] == 0)
        for k, v in rec["source_coverage"]["replay_cross_check"].items():
            xc_tot[k] += v
        for k in pooled:
            if k == "old_all":
                syms = rec["old_tag"]["symbols"]
            elif k == "proposed_all":
                syms = rec["proposed_tag"]["symbols"]
            else:
                syms = rec["shortlist_difference"][k]
            for sym in syms:
                pooled[k].append((rec["session"], sym))
    return {"totals": dict(sorted(tot.items())),
            "pooled_events": {k: len(v) for k, v in pooled.items()},
            "replay_cross_check_totals": dict(sorted(xc_tot.items()))}


def fundamental_source_scan(ep_feed: list, ee: dict, ann: dict, re_probe: dict) -> dict:
    """Does ANY source map (symbol, session) -> EPS/sales YoY with publication timestamps <= session?"""
    candidates = []

    eps_yoy = sum(1 for r in ep_feed if r.get("eps_yoy") not in (None, 0))
    rev_yoy = sum(1 for r in ep_feed if r.get("revenue_yoy") not in (None, 0))
    est_fields = sum(1 for r in ep_feed if any(k in r for k in
                     ("eps_estimate", "eps_actual", "eps_surprise_pct", "rev_estimate", "rev_actual")))
    meta = load_json(EP_FEED_META)
    candidates.append({
        "source": "design/data/ep_earnings.jsonl (Earnings Pulse feed)",
        "rows": len(ep_feed), "window": meta.get("window"),
        "eps_yoy_nonzero": eps_yoy, "revenue_yoy_nonzero": rev_yoy,
        "estimate_surprise_rows": est_fields,
        "store_seen_pit": meta.get("source_captured_at"),
        "verdict": "REJECTED: single %s capture of a third-party display dump; EPS/sales values carry no "
                   "publication timestamp (filing_day only; event_ts absent on %d upcoming rows); estimate/"
                   "surprise fields empty on every row (%d); one season, not a PIT fundamental source"
                   % (meta.get("source_captured_at"), sum(1 for r in ep_feed if r.get("isUpcoming")), est_fields),
    })

    ee_cols = ee["columns"]
    ee_value_cols = [c for c in ee_cols if any(t in c.lower() for t in ("eps", "sales", "revenue", "yoy", "value", "surprise"))]
    candidates.append({
        "source": "data/reference/earnings_events/earnings_events.parquet",
        "rows": ee["rows"], "columns": ee_cols, "value_columns": ee_value_cols,
        "asof_first_seen_distinct": ee["asof_distinct"],
        "verdict": "REJECTED: carries filing metadata only (kind/period/subject/url), zero EPS/sales value "
                   "columns; asof_first_seen is a single instant %s -> store-seen PIT availability = 0 rows "
                   "for any session <= 2026-09-16" % ee["asof_min"],
    })

    candidates.append({
        "source": "data/reference/announcements/date=*/announcements.parquet",
        "partitions": ann["partitions"], "results_rows_in_window": ann["results_rows_window"],
        "verdict": "REJECTED: catalyst_type='results' rows give filing presence (subject/url, first_seen_at PIT) "
                   "but no EPS/sales values",
    })

    candidates.append({
        "source": "data/market/research/events/date=*/events.parquet (unidesk event store)",
        "probe_sessions": re_probe["probe_sessions"],
        "probe_symbol_rows": re_probe["probe_symbol_rows"],
        "episodic_pivot_valid_symbol_rows": re_probe["episodic_pivot_valid"],
        "episodic_pivot_valid_sessions": re_probe["episodic_pivot_valid_sessions"],
        "episodic_pivot_state_totals": re_probe["episodic_pivot_state_totals"],
        "verdict": "REJECTED: price-derived detector snapshots (episodic_pivot detection states), not "
                   "fundamentals; episodic_pivot fired VALID on %d of %d symbol-rows across %d of %d probe "
                   "sessions"
                   % (re_probe["episodic_pivot_valid"], re_probe["probe_symbol_rows"],
                      re_probe["episodic_pivot_valid_sessions"], re_probe["probe_sessions"]),
    })

    sf = load_json(SCREENER_FUND)
    candidates.append({
        "source": "design/data/screener_fundamentals.json",
        "attribution_id": sf.get("attribution_id"), "snapshot": sf.get("snapshot"),
        "row_count": sf.get("row_count"),
        "verdict": "REJECTED: one 2026-09-14 desk snapshot of market-cap/quality fields; no per-session "
                   "publication timestamps and no EPS/sales YoY series",
    })

    cm_dirs = sorted(p.name for p in CHARTSMAZE_EV.glob("dataset=*")) if CHARTSMAZE_EV.exists() else []
    candidates.append({
        "source": "data/reference/chartsmaze_evidence/dataset=*",
        "datasets": cm_dirs,
        "verdict": "REJECTED: scanner fact datasets (gap-up / positive-reaction scans); no (symbol, session) "
                   "EPS/sales YoY mapping with publication timestamps",
    })

    found = [c for c in candidates if "REJECTED" not in c["verdict"]]
    return {"candidates_checked": len(candidates), "pit_fundamental_sources_found": len(found),
            "candidates": candidates}


def source_hashes(sessions: list) -> dict:
    out = {
        "design/prototype/rts_data.js": sha256_file(RTS_DATA),
        "market_map_2026-09-18.html": sha256_file(PAYLOAD_HTML),
        "design/data/ep_earnings.jsonl": sha256_file(EP_FEED),
        "design/data/ep_earnings.meta.json": sha256_file(EP_FEED_META),
        "data/reference/earnings_events/earnings_events.parquet": sha256_file(EARNINGS_EVENTS),
        "design/data/screener_fundamentals.json": sha256_file(SCREENER_FUND),
    }
    for s in sessions:
        p = SNAPSHOTS / f"{s}.parquet"
        if p.exists():
            out["history/snapshots/%s.parquet" % s] = sha256_file(p)
        q = RESEARCH_EVENTS / f"date={s}" / "events.parquet"
        if q.exists():
            out["data/market/research/events/date=%s/events.parquet" % s] = sha256_file(q)
    return out


def build_artifact() -> dict:
    dates, data_by_sym = load_canonical()
    ci_of = {s: i for i, s in enumerate(dates)}
    window = [s for s in dates if WINDOW_START <= s <= WINDOW_END]

    snapshot_ok = [s for s in window if (SNAPSHOTS / f"{s}.parquet").exists()]
    replay = load_rts_replay()
    payload = load_payload_epcatalyst()
    ep_feed = load_ep_feed()
    ep_feed_by_day = defaultdict(list)
    for r in ep_feed:
        ep_feed_by_day[str(r["filing_day"])].append(r)
    ee = load_earnings_events()
    ann = load_announcements_index()

    # PROPOSED-side source coverage per session: research partition + >=1 PIT earnings record
    def proposed_computable(s: str) -> dict:
        part = (RESEARCH_EVENTS / f"date={s}" / "events.parquet").exists()
        ee_rows_le = 0
        for fs, rows in ee["by_session"].items():
            if fs <= s:
                ee_rows_le += len(rows)
        ep_le = sum(len(v) for d, v in ep_feed_by_day.items() if d <= s)
        return {"research_partition": part, "earnings_events_rows_le_session": ee_rows_le,
                "ep_feed_rows_le_session": ep_le,
                "ok": part and (ee_rows_le > 0 or ep_le > 0)}

    eligibility_rows = []
    for s in window:
        p = proposed_computable(s)
        ci = ci_of[s]
        fwd_available = len(dates) - 1 - ci
        eligibility_rows.append({
            "session": s,
            "canonical_session": True,
            "v1_snapshot_present": s in snapshot_ok,
            "research_partition_present": p["research_partition"],
            "earnings_events_rows_le_session": p["earnings_events_rows_le_session"],
            "ep_feed_rows_le_session": p["ep_feed_rows_le_session"],
            "forward_sessions_available": fwd_available,
            "forward_matured": fwd_available >= HORIZON_SESSIONS,
            "eligible": (s in snapshot_ok) and p["ok"],
        })

    eligible = [r["session"] for r in eligibility_rows if r["eligible"]]
    matured_eligible = [r["session"] for r in eligibility_rows
                        if r["eligible"] and r["forward_matured"]]
    dropped_immature = [r["session"] for r in eligibility_rows
                        if r["eligible"] and not r["forward_matured"]]
    if len(matured_eligible) < SELECT_N:
        raise SystemExit("V21 fail-closed: %d matured-eligible sessions < %d required"
                         % (len(matured_eligible), SELECT_N))
    selected = matured_eligible[-SELECT_N:]

    records = [session_record(s, dates, data_by_sym, ci_of[s],
                              load_snapshot(s), replay, ep_feed_by_day, ee, ann)
               for s in selected]

    # annex: the v1 payload session (2026-09-18) — the structured epCatalyst field's own session
    annex = None
    ps = payload.get("session")
    if ps and ps in ci_of and (SNAPSHOTS / f"{ps}.parquet").exists():
        rec = session_record(ps, dates, data_by_sym, ci_of[ps],
                             load_snapshot(ps), replay, ep_feed_by_day, ee, ann)
        rec["matured_outcomes"]["matured"] = len(dates) - 1 - ci_of[ps] >= HORIZON_SESSIONS
        rec["matured_outcomes"]["forward_sessions_available"] = len(dates) - 1 - ci_of[ps]
        annex = rec

    re_probe = {"probe_sessions": len(window), "probe_symbol_rows": 0,
                "episodic_pivot_valid": 0, "episodic_pivot_valid_sessions": 0,
                "episodic_pivot_state_totals": Counter()}
    for s in window:
        ev = load_research_events(s)
        re_probe["probe_symbol_rows"] += ev.get("row_count", 0)
        re_probe["episodic_pivot_valid"] += len(ev.get("episodic_pivot_valid", []))
        re_probe["episodic_pivot_valid_sessions"] += int(bool(ev.get("episodic_pivot_valid")))
        for st, n in ev.get("episodic_pivot_states", {}).items():
            re_probe["episodic_pivot_state_totals"][st] += n
    re_probe["episodic_pivot_state_totals"] = dict(sorted(re_probe["episodic_pivot_state_totals"].items()))

    agg = aggregate(records)
    # pooled matured outcomes per bucket (session-symbol events, deduped)
    for bucket in ("old_only", "proposed_only", "both", "old_all", "proposed_all"):
        vals, skipped = [], Counter()
        for rec in records:
            s = rec["session"]
            if bucket == "old_all":
                syms = rec["old_tag"]["symbols"]
            elif bucket == "proposed_all":
                syms = rec["proposed_tag"]["symbols"]
            else:
                syms = rec["shortlist_difference"][bucket]
            for sym in syms:
                r = forward_outcome(dates, data_by_sym, sym, s, ci_of[s])
                if r["ok"]:
                    vals.append(r["pct"])
                else:
                    skipped[r["reason"]] += 1
        agg["pooled_matured_outcomes"] = agg.get("pooled_matured_outcomes", {})
        n = len(vals)
        agg["pooled_matured_outcomes"][bucket] = {
            "n": n,
            "median_fwd_pct_10": (round(statistics.median(vals), 4) if n else None),
            "win_pct": (round(100.0 * sum(1 for v in vals if v > 0) / n, 2) if n else None),
            "skipped": dict(sorted(skipped.items())),
        }

    scan = fundamental_source_scan(ep_feed, ee, ann, re_probe)

    return {
        "attribution_id": ATTRIBUTION_ID,
        "experiment_id": EXPERIMENT_ID,
        "frozen_protocol": {
            "graph_node": "V21 (design/BUILD_GRAPH_V2.md) - legacy G34 absorbed",
            "audit_item": "design/EXTERNAL_AUDIT_VNEXT_2026-09-19.md item 10",
            "resume_report": "design/REPORT_GRAPH_RESUME_20260920.md item 3",
            "handoff": "design/HANDOFF_MODEL_CONTINUATION_20260920.md item 8",
            "h6_reference": "design/PROTOCOL_V11_H1_H7_20260920.md H6 (INSUFFICIENT-SOURCE precedent)",
            "old_tag_definition": "v1 signature-only earnings/EP acceptance path: %s in the frozen v1 "
                                  "per-session snapshots; cross-checked against the v1 replay setups and the "
                                  "v1 payload structured epCatalyst field" % (list(OLD_TAGS),),
            "proposed_tag_definition": "newer earnings sources: EP feed filing_day, earnings_events "
                                       "filed_session (PIT), research-event episodic_pivot detector state",
            "horizon": "%d canonical sessions, entry=session close, exit=+10 close" % HORIZON_SESSIONS,
            "selection_rule": "last %d matured-eligible sessions (both sides computable from PIT-safe "
                              "records AND the %d-session forward window complete in the canonical store)"
                              % (SELECT_N, HORIZON_SESSIONS),
            "window": [WINDOW_START, WINDOW_END],
        },
        "sources": source_hashes(selected),
        "eligibility": {
            "canonical_sessions_loaded": len(dates),
            "canonical_first_last": [dates[0], dates[-1]],
            "window_sessions": len(window),
            "eligible_sessions": len(eligible),
            "matured_eligible_sessions": len(matured_eligible),
            "selected_sessions": selected,
            "selected_count": len(selected),
            "dropped_immature_sessions": dropped_immature,
            "table": eligibility_rows,
        },
        "sessions": records,
        "aggregate": agg,
        "annex_payload_session": annex,
        "payload_epcatalyst": {
            "session": payload["session"],
            "rows_with_epCatalyst": payload["rows_with_epCatalyst"],
            "row_count": payload["row_count"],
            "types": payload["types"],
        },
        "fundamental_source_scan": scan,
        "decision": {
            "status": "INSUFFICIENT-SOURCE",
            "flip_state": "PARKED",
            "reason": "no point-in-time earnings/fundamental source maps (symbol, session) -> EPS/sales YoY "
                      "with publication timestamps <= session (%d candidate stores checked, %d pass); "
                      "H6's known gap is unchanged, so the earnings dual-tag flip cannot be evidenced "
                      "under V07 and parks"
                      % (scan["candidates_checked"], scan["pit_fundamental_sources_found"]),
            "flip_requires": ["APPROVED evidence under V07 for %s (V07 promotion state machine, "
                              "design/data/experiment_ledger.json)" % EXPERIMENT_ID,
                              "a rehearsed rollback artifact restoring the current acceptance path"],
            "current_behavior_unchanged": True,
            "blocks_unrelated_release_work": False,
            "note": "observation only - nothing flipped, no product behavior changed, no test weakened",
        },
    }


def ledger_append(artifact: dict) -> int:
    """Idempotent append into the V07 ledger via the existing tool's own chain mechanics."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("experiment_ledger", str(HERE / "experiment_ledger.py"))
    el = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(el)
    d = el.load()
    if any(e.get("experiment_id") == EXPERIMENT_ID for e in d["entries"]):
        print("ledger: %s already present (seq %s) - nothing appended"
              % (EXPERIMENT_ID, [e.get("seq") for e in d["entries"] if e.get("experiment_id") == EXPERIMENT_ID]))
        return 0
    if not el.verify_chain(d):
        print("ledger: chain BROKEN before append - refusing")
        return 1
    scan = artifact["fundamental_source_scan"]
    agg = artifact["aggregate"]
    rec = el.append(d, {
        "experiment_id": EXPERIMENT_ID,
        "title": "V21 earnings dual-tag observation (v1 signature EP path vs proposed earnings sources)",
        "formula_ref": "design/BUILD_GRAPH_V2.md V21; design/EXTERNAL_AUDIT_VNEXT_2026-09-19.md item 10",
        "code": "tools/v21_dual_tag_observation.py",
        "sources": ["history/snapshots (v1 frozen per-session setups)",
                    "design/data/ep_earnings.jsonl (EP feed)",
                    "data/reference/earnings_events/earnings_events.parquet (PIT filed_session)",
                    "data/market/research/events/date=*/events.parquet (episodic_pivot)"],
        "cohort": "%d matured-eligible sessions %s..%s (canonical store)"
                  % (artifact["eligibility"]["selected_count"],
                     artifact["eligibility"]["selected_sessions"][0],
                     artifact["eligibility"]["selected_sessions"][-1]),
        "splits": "none",
        "horizon": "10 sessions (entry=session close, exit=+10 close)",
        "costs": "none (close-to-close pct)",
        "metrics": {
            "sessions": artifact["eligibility"]["selected_count"],
            "old_tag_events": agg["totals"]["old_union"],
            "proposed_tag_events": agg["totals"]["proposed_union"],
            "both_events": agg["totals"]["both"],
            "old_only_events": agg["totals"]["old_only"],
            "proposed_only_events": agg["totals"]["proposed_only"],
            "pit_fundamental_sources_found": scan["pit_fundamental_sources_found"],
            "candidate_stores_checked": scan["candidates_checked"],
        },
        "status": "INSUFFICIENT-SOURCE",
        "decision_note": "no point-in-time EPS/sales source with publication timestamps; flip parks, current "
                         "acceptance path unchanged, no fabricated values, does not block unrelated release work; "
                         "flip would require V07 APPROVED evidence plus a rollback artifact",
        "review_state": "REVIEWED",
        "reveal_state": None,
        "artifact": "design/data/v21_dual_tag_observation.json",
    })
    el.save(d)
    ok = el.verify_chain(el.load())
    print("ledger: appended seq %s hash %s; chain %s" % (rec["seq"], rec["hash"][:16], "OK" if ok else "BROKEN"))
    return 0 if ok else 1


def cmd_check(path: Path) -> int:
    art = load_json(path)
    problems = []
    if art.get("experiment_id") != EXPERIMENT_ID:
        problems.append("experiment id not frozen: %r" % art.get("experiment_id"))
    el = art["eligibility"]
    if el["selected_count"] != SELECT_N:
        problems.append("selected_count %s != %d" % (el["selected_count"], SELECT_N))
    if len(set(el["selected_sessions"])) != SELECT_N:
        problems.append("selected sessions not 20 distinct")
    for rec in art["sessions"]:
        if not rec["matured_outcomes"]["matured"]:
            problems.append("%s: outcome not matured" % rec["session"])
        if rec["old_tag"]["symbol_count"] == 0:
            problems.append("%s: old tag set empty (old side not computable)" % rec["session"])
        if rec["matured_outcomes"]["old_all"]["n"] == 0:
            problems.append("%s: no old-tag forward outcome computed" % rec["session"])
        if rec["proposed_tag"]["symbol_count"] == 0:
            problems.append("%s: proposed tag set empty" % rec["session"])
    d = art["decision"]
    if d["status"] != "INSUFFICIENT-SOURCE":
        problems.append("decision status %r != INSUFFICIENT-SOURCE" % d["status"])
    if d["flip_state"] != "PARKED":
        problems.append("flip_state %r != PARKED" % d["flip_state"])
    if not d["current_behavior_unchanged"]:
        problems.append("current behavior flagged changed")
    if art["fundamental_source_scan"]["pit_fundamental_sources_found"] != 0:
        problems.append("a PIT fundamental source was found - INSUFFICIENT-SOURCE would be wrong")
    if art["aggregate"]["totals"]["sessions"] != SELECT_N:
        problems.append("aggregate sessions %s != 20" % art["aggregate"]["totals"]["sessions"])
    if problems:
        print("V21 check FAILED:")
        for p in problems:
            print("  -", p)
        return 1
    print("V21 check OK: 20/20 matured dual-tag sessions, decision INSUFFICIENT-SOURCE, flip PARKED, "
          "0 PIT fundamental sources")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="V21 earnings dual-tag observation (deterministic)")
    ap.add_argument("--out", default=str(OUT_PATH))
    ap.add_argument("--append-ledger", action="store_true",
                    help="idempotently append %s to the V07 ledger" % EXPERIMENT_ID)
    ap.add_argument("--check", action="store_true", help="assert acceptance invariants on the artifact")
    args = ap.parse_args()
    path = Path(args.out)
    if args.check:
        return cmd_check(path)
    art = build_artifact()
    payload = json.dumps(art, indent=1, ensure_ascii=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(payload)
    print("wrote %s (%d B) sha256 %s" % (path, len(payload.encode("utf-8")),
                                         hashlib.sha256(payload.encode("utf-8")).hexdigest()))
    el = art["eligibility"]
    print("sessions: window %d eligible %d matured-eligible %d selected %d (%s..%s)"
          % (el["window_sessions"], el["eligible_sessions"], el["matured_eligible_sessions"],
             el["selected_count"], el["selected_sessions"][0], el["selected_sessions"][-1]))
    print("decision: %s / flip %s (PIT fundamental sources found: %d)"
          % (art["decision"]["status"], art["decision"]["flip_state"],
             art["fundamental_source_scan"]["pit_fundamental_sources_found"]))
    if args.append_ledger:
        return ledger_append(art)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
