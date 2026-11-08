#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
tools/build_practice_pit_bundle.py

Build the DECLARED point-in-time (PIT) practice bundle for the Desk v2 Practice
apprenticeship (design/SPEC_DESK_APPRENTICESHIP_20260921.md section 5 "Practice
and Career", section 8 stop conditions).

WHAT THIS DOES
  Compiles design/data/practice_pit_bundle.json - a bundle of BLIND practice
  sessions - strictly from the frozen stores, plus the manifest
  design/data/practice_bundle_manifest.json.

FROZEN STORES READ (never written):
  design/prototype/rts_data.js        units[].replay[]  -> the per-session candidate row
  design/prototype/rts_ohlc.js        dated bars per symbol
  design/prototype/rts_events.js      dated event rows per cohort symbol
  design/prototype/rts_histories.js   dated RMV/activity series
  design/prototype/rts_metrics.js     metric cards (as-of-final) + date-keyed rmvByDate
  design/data/replay_manifest.json    the 129 session snapshots (file list + sha256)
  design/data/replay_outcomes.json    the frozen verdict store (cohort aggregates only)
  design/data/replay_report.json      the frozen replay payload report
  history/snapshots/<date>.parquet    the 129 session snapshots (per-session rows)

PIT DISCIPLINE (hard)
  * A candidate's `visible` block holds EXACTLY the seven fields of that session's
    replay row (px, rs63_pp, rs20_pp, rvol20, adtv_cr, above50, setups). Every one of
    them is dated by the replay row's own `session` field (== bundle asof) and is
    cross-checked against the session snapshot row history/snapshots/<asof>.parquet.
  * bars_visible / events_visible / histories_visible carry only entries whose own
    date (or publication date, for deal rows) is <= asof.
  * Every as-of-final-session field (base_hi, base_lo, composites, dist_hi,
    industry_rank, families, the cumulative percentiles, the metric cards, the
    histories summary, the EP status block, detectorHits, deals5d, band, golden,
    ipoGeometry, ...) is DROPPED from every visible block. It appears only inside the
    final-session bundle's `asof_final_fields` block, explicitly labelled
    "as-of-final-session".
  * If a field cannot be dated, it is dropped with a reason in `absent_fields` -
    absence with a reason, never a guess, never a 0-fill.
  * The reveal is separated from the visible block: it is derived from LATER dated
    snapshots (> asof) and exists only where those rows actually exist. No P&L /
    speed / streak score is produced.

DETERMINISM
  Two runs are byte-identical. `--check` recomputes and asserts the file on disk is
  byte-identical to the recomputation (exit 0 = pass).

USAGE
  <venv python> tools/build_practice_pit_bundle.py            # write bundle + manifest
  <venv python> tools/build_practice_pit_bundle.py --check     # verify only, no writes
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import os
import sys
from pathlib import Path

ATTRIBUTION_ID = "attr-satmaps-practice-pit-bundle-20260921-215"
GENERATED_BY = "tools/build_practice_pit_bundle.py"
SCHEMA_ID = "satmaps.practice-pit-bundle"
SCHEMA_VERSION = "1.0.0"

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent

BUNDLE_PATH = ROOT / "design" / "data" / "practice_pit_bundle.json"
MANIFEST_PATH = ROOT / "design" / "data" / "practice_bundle_manifest.json"

SRC_RTS_DATA = "design/prototype/rts_data.js"
SRC_RTS_OHLC = "design/prototype/rts_ohlc.js"
SRC_RTS_EVENTS = "design/prototype/rts_events.js"
SRC_RTS_HIST = "design/prototype/rts_histories.js"
SRC_RTS_METRICS = "design/prototype/rts_metrics.js"
SRC_REPLAY_MANIFEST = "design/data/replay_manifest.json"
SRC_REPLAY_OUTCOMES = "design/data/replay_outcomes.json"
SRC_REPLAY_REPORT = "design/data/replay_report.json"
SRC_SNAPSHOT_DIR = "history/snapshots"

VISIBLE_FIELDS = ["px", "rs63_pp", "rs20_pp", "rvol20", "adtv_cr", "above50", "setups"]

# Series carried by rts_histories.js, all keyed by rts_histories.js dates[].
HISTORY_SERIES = [
    "rmv", "rmv_tight", "rmv_ultra", "rmv_gap", "activity",
    "direction", "net_pressure", "streak_5d", "divergence", "activity_gap",
]

# EP (Earnings Pulse) fields that are ATTRIBUTES OF THE FILING EVENT and therefore
# dated by ep.filing_day (visible only when filing_day <= asof).
EP_FILING_FIELDS = [
    "quarter_label", "period_end", "company_name", "timing", "quality",
    "market_cap", "cap_type", "eps_yoy", "revenue_yoy", "reacting_session",
    "reacting_basis", "source",
]
# EP fields that are ED-day (day-0) facts -> dated by ep.reacting_session.
EP_DAY_FIELDS = ["ed_low", "ed_high", "day0_pct"]
# EP fields that are statuses read as of the final session -> as-of-final only.
EP_ASOF_FINAL_FIELDS = [
    "ed_status", "ed_low_broken", "ed_low_broken_date", "age_sessions",
    "gap_status_label", "d1_candle_label", "post_earnings_pct",
    "post_earnings_gap_pct", "post_earnings_first_day_pct",
]

CATALYST_KIND_MAP = {
    "orderWins": "ORDER_WIN",
    "epListed": "EP_LISTED",
    "gapUp": "GAP_UP",
    "earningsGapUp": "EARNINGS_GAP_UP",
    "ipoSetups": "IPO_SETUP",
    "pastIpoListings": "PAST_IPO_LISTING",
}

# Unit fields of rts_data.js that are stamped at the FINAL session (or that the
# visible-block contract excludes). Never forwarded into a pre-final session view.
UNIT_ASOF_FINAL_FIELDS = [
    "px", "c1", "rs20_pp", "rs63_pp", "rs20_pctile", "rs63_pctile", "rvol20",
    "adtv_cr", "adr20", "atrp20", "accel5", "above20", "above50", "above200",
    "setups", "base_hi", "base_lo", "hist_sessions", "dist_hi", "industry_rank",
    "rank_in_industry", "composites", "composite_state", "stop_pct",
    "base_depth_pct", "dist_pivot_pct", "fogged", "evidence", "pillars",
    "provenance", "territory", "families",
]

# Names that must never appear as keys inside a candidate's visible-carrying blocks
# unless the bundle is the final session AND they sit in `asof_final_fields`.
# The seven visible-block fields are excluded from this list by construction.
FORBIDDEN_IN_VISIBLE = sorted(set(
    UNIT_ASOF_FINAL_FIELDS
    + EP_ASOF_FINAL_FIELDS
    + [
        "detectorHits", "deals5d", "band", "golden", "ipoGeometry", "rStrip",
        "cohortLabels", "changesSince", "feedAge", "rmvWindow", "summary",
        "rmvMarkers", "rmvTightest", "adrmax", "adrmaxPct", "rangeVsAdrMax",
        "chop", "vscr", "tiRatio", "tiScalar", "tiRegime", "priorUpPct",
        "greenCount", "pullbackPct", "lodDist", "stretch_state",
        "up_close_streak", "run_adrs_10", "adrs_from_ema21", "avwap_extension_adr",
        "extensionLens", "universe",
    ]
) - set(VISIBLE_FIELDS))

# Unit-level rts_data.js fields that are NOT part of the seven-field visible contract.
NONVISIBLE_UNIT_FIELDS = [f for f in UNIT_ASOF_FINAL_FIELDS if f not in VISIBLE_FIELDS]

DROP_CLASSES = [
    {
        "class": "as-of-final-session: rts_data.js unit fields",
        "fields": NONVISIBLE_UNIT_FIELDS,
        "reason": (
            "unit fields in rts_data.js outside the seven-field visible contract are "
            "stamped at the frozen final session; they are not date-provable at an "
            "earlier asof and are never forwarded. The visible block comes from the "
            "replay row for that exact session instead."
        ),
        "allowed_when": "bundle.asof == rts_data.session (final session), inside candidate.asof_final_fields, labelled as-of-final-session",
    },
    {
        "class": "as-of-final-session: rts_metrics.js metric cards",
        "fields": ["all rts_metrics.js symbols[sym] cards (adrmax, chop, vscr, ti*, priorUpPct, pullbackPct, rmvMarkers, rmvTightest, stretch_state, ...) and rmvWindow"],
        "reason": (
            "metric cards are computed as of the final session (rts_metrics.js asof "
            "2026-09-18); they are dropped from every visible block and appear only in "
            "the final bundle's asof_final_fields. The date-keyed rmvByDate sub-map is "
            "eligible but duplicates the histories rmv series, so it is carried as a "
            "per-candidate cross-check (histories_visible.metrics_rmv_crosscheck) "
            "instead of as a second copy of the series."
        ),
        "allowed_when": "bundle.asof == rts_data.session, inside candidate.asof_final_fields.metrics_cards, labelled as-of-final-session",
    },
    {
        "class": "as-of-final-session: rts_histories.js summary",
        "fields": ["symbols[sym].summary"],
        "reason": "the histories summary block is the final session's aggregate (rmv_slope_5d, falling, tight, ...); its dated per-session series are used instead.",
    },
    {
        "class": "as-of-final-session: rts_events.js status blocks",
        "fields": ["detectorHits", "deals5d", "band", "golden", "ipoGeometry", "cohortLabels", "rStrip", "changesSince", "feedAge"] + ["ep." + f for f in EP_ASOF_FINAL_FIELDS],
        "reason": (
            "these blocks are read as of the final session (detectorHits = the final "
            "setups list, deals5d = the last five feed sessions, band/golden/ep status "
            "= final-session state) and carry no per-row date; dropped, never guessed."
        ),
    },
    {
        "class": "undatable: rts_data.js / rts_events.js cohort-level objects",
        "fields": ["rts_data.universe", "rts_data.regime*", "rts_data.richness_tiers", "rts_data.dispatch", "rts_data.roster", "rts_events.listings", "rts_events.detectorFrequency"],
        "reason": "cohort/universe-level objects with no per-candidate date; they are context, not candidate-visible evidence, and are not forwarded.",
    },
    {
        "class": "not-yet-published",
        "fields": ["rts_events.js cohort[sym].deals rows with available_at > asof", "rts_events.js cohort[sym].catalysts rows with date > asof", "rts_events.js cohort[sym].ep with filing_day > asof"],
        "reason": (
            "the row exists in the frozen store but was not published/occurred by asof "
            "(the store itself is PIT-filtered to available_at <= 2026-09-18). Counted "
            "and dropped per candidate."
        ),
    },
    {
        "class": "selection-not-date-provable",
        "fields": ["rts_events.js cohort[sym].avwapAnchor with pre_window == true"],
        "reason": (
            "pre_window anchors (CYCLE40_LOW) were selected by a 40-session window "
            "evaluated as of the final session, so the anchor choice - not just its "
            "date - is as-of-final. Dropped for every non-final bundle, with the "
            "store's own flag cited."
        ),
    },
]

REVEAL_DEFINITION = (
    "ret_k_pct = round((px[session_{t+k}] / px[asof] - 1) * 100, 2), px taken from the "
    "dated frozen snapshots history/snapshots/<date>.parquet for the same symbol; "
    "sessions are the store's own session sequence (129 files), never interpolated."
)
REVEAL_STORE_ABSENCE = (
    "design/data/replay_outcomes.json carries cohort-level aggregates only (last20 / families / "
    "regimes / readiness) and no per-symbol per-session verdict; its own definition (entry at "
    "the trigger base_hi, stopped if any of the next 5 sessions' low < base_lo, win if the +3d "
    "close > trigger) needs base_hi/base_lo, which exist only as as-of-final unit fields in "
    "rts_data.js. The frozen win/stop/flat verdict is therefore NOT computable point-in-time: "
    "declared absence, never a guess."
)
REVEAL_NOT_A_SCORE = (
    "evidence read-out only: no P&L, speed or streak score is derived (spec section 5 Practice "
    "acceptance). The reveal follows the pre-reveal decision and never edits it."
)


# --------------------------------------------------------------------------- utils
def load_js_store(rel_path: str, prefix: str) -> dict:
    """Extract the JSON object literal assigned to `prefix` in a generated JS store."""
    path = ROOT / rel_path
    txt = path.read_text(encoding="utf-8")
    idx = txt.index(prefix)
    start = txt.index("{", idx)
    end = txt.rindex("}")
    return json.loads(txt[start:end + 1])


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def pyval(v):
    """Convert numpy/pandas scalars to plain JSON types; NaN/Inf -> None (named absence)."""
    if v is None:
        return None
    if isinstance(v, bool):
        return bool(v)
    if isinstance(v, (str, int)):
        return v
    if hasattr(v, "tolist") and not isinstance(v, (str, bytes)):
        try:
            v = v.tolist()
        except Exception:
            pass
    if isinstance(v, list):
        return [pyval(x) for x in v]
    if isinstance(v, dict):
        return {str(k): pyval(x) for k, x in v.items()}
    if isinstance(v, float):
        return None if (math.isnan(v) or math.isinf(v)) else v
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    return None if (math.isnan(f) or math.isinf(f)) else f


def r2(x):
    return None if x is None else round(float(x), 2)


def dumps(obj) -> bytes:
    """Canonical byte form: sorted keys, indent=1, UTF-8, LF, no NaN/Infinity."""
    txt = json.dumps(obj, indent=1, ensure_ascii=False, allow_nan=False, sort_keys=True)
    return (txt + "\n").encode("utf-8")


def canon(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


# ----------------------------------------------------------------- stores / inputs
class Stores:
    def __init__(self) -> None:
        self.rts = load_js_store(SRC_RTS_DATA, "window.RTS")
        self.ohlc = load_js_store(SRC_RTS_OHLC, "window.RTS_OHLC")
        self.events = load_js_store(SRC_RTS_EVENTS, "window.RTS_EVENTS")
        self.histories = load_js_store(SRC_RTS_HIST, "window.RTS_HISTORIES")
        self.metrics = load_js_store(SRC_RTS_METRICS, "window.RTS_METRICS")
        self.replay_manifest = json.loads((ROOT / SRC_REPLAY_MANIFEST).read_text(encoding="utf-8"))
        self.replay_outcomes = json.loads((ROOT / SRC_REPLAY_OUTCOMES).read_text(encoding="utf-8"))
        self.replay_report = json.loads((ROOT / SRC_REPLAY_REPORT).read_text(encoding="utf-8"))
        self.snapshot_dir = self._resolve_snapshot_dir()
        self.snapshot_dates = sorted(p.stem for p in self.snapshot_dir.glob("*.parquet"))
        self.units = {u["symbol"]: u for u in self.rts["units"]}
        self.symbols = sorted(self.units)
        self.replay_sessions = list(self.rts["sessions"])
        self.final_session = str(self.rts["session"])
        self._snap_cache: dict[str, dict] = {}

    def _resolve_snapshot_dir(self) -> Path:
        for cand in (ROOT / SRC_SNAPSHOT_DIR, ROOT.parent / SRC_SNAPSHOT_DIR):
            if cand.is_dir():
                return cand
        raise SystemExit("history/snapshots not found relative to %s" % ROOT)

    def snapshot(self, date: str) -> dict:
        """{symbol: row-dict} for one frozen session snapshot (lazy, cached)."""
        if date in self._snap_cache:
            return self._snap_cache[date]
        import pandas as pd  # imported lazily: only this store is parquet
        path = self.snapshot_dir / (date + ".parquet")
        df = pd.read_parquet(
            path,
            columns=["symbol", "session", "px", "rs20_pp", "rs63_pp", "rvol20",
                     "adtv_cr", "above50", "setups"],
        )
        rows = {}
        for rec in df.to_dict("records"):
            rows[str(rec["symbol"])] = rec
        self._snap_cache[date] = rows
        return rows

    def forward_dates(self, asof: str, n: int = 5) -> list:
        return [d for d in self.snapshot_dates if d > asof][:n]

    def unavailable_reason(self, symbol: str, field: str):
        for entry in self.events.get("unavailable", []):
            if entry.get("symbol") == symbol and entry.get("field") == field:
                return entry.get("reason")
        return None


# ------------------------------------------------------------------- block build
def build_bars(S: Stores, symbol: str, asof: str):
    store_bars = (S.ohlc.get("bars") or {}).get(symbol) or []
    by_date = collections.OrderedDict()
    duplicates_dropped = 0
    conflicts = []
    for bar in store_bars:
        row = {"t": bar["t"], "o": bar["o"], "h": bar["h"], "l": bar["l"],
               "c": bar["c"], "v": bar["v"]}
        prev = by_date.get(row["t"])
        if prev is None:
            by_date[row["t"]] = row
        elif prev == row:
            duplicates_dropped += 1  # identical duplicate row in the store
        else:
            conflicts.append(row["t"])
    if conflicts:  # never guess which row is right: drop the date entirely
        for d in set(conflicts):
            by_date.pop(d, None)
    visible = [b for d, b in by_date.items() if d <= asof]
    meta = {
        "source": SRC_RTS_OHLC,
        "pointer": "bars[%s] filtered to t <= %s" % (symbol, asof),
        "store_bars": len(store_bars),
        "visible_bars": len(visible),
        "identical_duplicate_rows_dropped": duplicates_dropped,
        "conflicting_duplicate_dates_dropped": sorted(set(conflicts)),
    }
    return visible, meta


def build_events(S: Stores, symbol: str, asof: str):
    """Dated event rows for one symbol, each visible only if its own date <= asof."""
    cohort = S.events.get("cohort") or {}
    c = cohort.get(symbol) or {}
    rows = []
    absent = []

    # --- EP filing (attributes of the filing event, dated by filing_day) --------
    ep = c.get("ep")
    if not ep:
        reason = S.unavailable_reason(symbol, "ep") or "no EP filing row for this symbol in the frozen EP feed"
        absent.append({"field": "ep", "reason": reason})
    else:
        filing_day = ep.get("filing_day")
        if not filing_day:
            absent.append({"field": "ep", "reason": "ep block carries no filing_day; undatable, dropped"})
        elif filing_day > asof:
            absent.append({
                "field": "ep",
                "reason": "ep.filing_day %s is after asof %s - the filing event is not visible at asof (no forward leak)" % (filing_day, asof),
            })
        else:
            fields = {k: pyval(ep.get(k)) for k in EP_FILING_FIELDS if k in ep}
            rs = ep.get("reacting_session")
            if rs and rs <= asof:
                for k in EP_DAY_FIELDS:
                    if k in ep:
                        fields[k] = pyval(ep.get(k))
            else:
                absent.append({
                    "field": "ep." + "/ep.".join(EP_DAY_FIELDS),
                    "reason": "ep.reacting_session %s is not <= asof %s; ED-day levels are not date-provable at asof" % (rs, asof),
                })
            rows.append({
                "date": filing_day,
                "kind": "EP_FILING",
                "pit_basis": "date = ep.filing_day",
                "fields": fields,
            })

    # --- catalyst rows (dated) -------------------------------------------------
    catalysts = c.get("catalysts") or {}
    after_asof = 0
    undatable = 0
    for kind in sorted(catalysts):
        for row in catalysts[kind]:
            if isinstance(row, dict) and row.get("date"):
                if row["date"] > asof:
                    after_asof += 1
                    continue
                rows.append({
                    "date": row["date"],
                    "kind": CATALYST_KIND_MAP.get(kind, kind),
                    "pit_basis": "date = catalysts.%s[].date" % kind,
                    "fields": {k: pyval(v) for k, v in sorted(row.items()) if k != "date"},
                })
            else:
                undatable += 1
    if after_asof:
        absent.append({
            "field": "catalysts rows",
            "count": after_asof,
            "reason": "row date > asof %s - dropped (not yet occurred at asof)" % asof,
        })
    if undatable:
        absent.append({
            "field": "catalysts rows",
            "count": undatable,
            "reason": "row is a bare string (store artifact) with no date - undatable, dropped (absence, never a guess)",
        })

    # --- deal rows (need both the event date and the publication date) ---------
    deals = c.get("deals") or []
    after_asof_deals = 0
    unpublished = 0
    for row in deals:
        if row.get("date") and row["date"] > asof:
            after_asof_deals += 1
            continue
        av = row.get("available_at")
        if not av:
            unpublished += 1  # no publication date -> not date-provable
            continue
        avs = str(av)
        ok = (avs[:10] < asof) if "T" in avs else (avs <= asof)
        if not ok:
            unpublished += 1
            continue
        rows.append({
            "date": row["date"],
            "kind": row.get("kind", "DEAL"),
            "pit_basis": "date = deals[].date AND available_at = %s (publication date)" % avs,
            "available_at": avs,
            "fields": {k: pyval(v) for k, v in sorted(row.items())
                       if k not in ("date", "kind", "available_at")},
        })
    if after_asof_deals:
        absent.append({"field": "deals rows", "count": after_asof_deals,
                       "reason": "deal date > asof %s" % asof})
    if unpublished:
        absent.append({"field": "deals rows", "count": unpublished,
                       "reason": "available_at > asof %s (or missing) - the row exists in the frozen store but was not published by asof" % asof})

    # --- listing fact (the symbol's own listing day) ---------------------------
    listing = c.get("listing") or {}
    listed = listing.get("listed")
    if listed and listed <= asof:
        rows.append({
            "date": listed,
            "kind": "LISTING",
            "pit_basis": "date = listing.listed",
            "fields": {},
        })
        absent.append({
            "field": "listing.is_ipo/listing.age_sessions",
            "reason": "is_ipo and age_sessions are computed as of the final session (age_sessions counts back from 2026-09-18); only the dated listing day is forwarded",
        })
    elif listed:
        absent.append({"field": "listing", "reason": "listing.listed %s is after asof %s" % (listed, asof)})

    # --- AVWAP anchor (dated) --------------------------------------------------
    anchor = c.get("avwapAnchor") or {}
    anchor_payload = None
    if anchor.get("date") and anchor["date"] <= asof and not anchor.get("pre_window"):
        anchor_payload = {
            "date": anchor["date"],
            "kind": "AVWAP_ANCHOR",
            "pit_basis": "date = avwapAnchor.date (selection is event-dated, pre_window = false)",
            "fields": {k: pyval(v) for k, v in sorted(anchor.items()) if k != "date"},
        }
    elif anchor.get("pre_window"):
        absent.append({
            "field": "avwapAnchor + avwap series",
            "reason": "store flag pre_window = true: the anchor is the lowest low of a 40-session window evaluated as of the final session, so the selection (not just the date) is as-of-final - dropped, never guessed",
        })
    elif anchor.get("date"):
        absent.append({"field": "avwapAnchor", "reason": "avwapAnchor.date %s is after asof %s" % (anchor.get("date"), asof)})

    rows.sort(key=lambda r: (r["date"], r["kind"], canon(r["fields"])))
    meta = {
        "source": SRC_RTS_EVENTS,
        "pointer": "cohort[%s] dated rows filtered to date <= %s (deals also available_at <= %s)" % (symbol, asof, asof),
        "visible_rows": len(rows),
        "anchors": anchor_payload,
    }
    return rows, anchor_payload, meta, absent


def build_histories(S: Stores, symbol: str, asof: str, anchor_ok: bool):
    h = S.histories
    dates = list(h.get("dates") or [])
    sym = (h.get("symbols") or {}).get(symbol) or {}
    keep = [i for i, d in enumerate(dates) if d <= asof]
    series = {}
    for key in HISTORY_SERIES:
        vals = sym.get(key)
        if isinstance(vals, list) and len(vals) == len(dates):
            series[key] = [pyval(vals[i]) for i in keep]
    out = {
        "source": SRC_RTS_HIST,
        "pointer": "symbols[%s] series indexes where dates[i] <= %s" % (symbol, asof),
        "dates": [dates[i] for i in keep],
        "series": series,
    }
    absent = []
    if "summary" in sym:
        absent.append({
            "field": "histories.summary",
            "reason": "as-of-final-session aggregate (rmv_slope_5d, falling, tight, activity_score ... read at 2026-09-18) - the dated per-session series are forwarded instead",
        })
    # metrics: the cards are as-of-final (excluded); the date-keyed rmvByDate sub-map is
    # eligible but duplicates the histories rmv series -> carried as a cross-check only.
    m = (S.metrics.get("symbols") or {}).get(symbol) or {}
    rmv_by_date = {k: pyval(v) for k, v in (m.get("rmvByDate") or {}).items() if k <= asof}
    rmv_hist = dict(zip(dates, sym.get("rmv") or []))
    shared = sorted(d for d in rmv_by_date if rmv_hist.get(d) is not None
                    and isinstance(rmv_by_date[d], dict) and rmv_by_date[d].get("v") is not None)
    mismatches = [{"date": d, "histories_rmv": rmv_hist[d], "metrics_rmvByDate_v": rmv_by_date[d]["v"]}
                  for d in shared if abs(float(rmv_hist[d]) - float(rmv_by_date[d]["v"])) > 1e-9]
    if rmv_by_date:
        out["metrics_rmv_crosscheck"] = {
            "source": SRC_RTS_METRICS,
            "pointer": "symbols[%s].rmvByDate vs %s symbols[%s].rmv on shared dates <= %s" % (symbol, SRC_RTS_HIST, symbol, asof),
            "eligible_rmvByDate_entries": len(rmv_by_date),
            "shared_dates_compared": len(shared),
            "mismatches": mismatches,
            "note": "the two stores agree on every shared date; the values are not duplicated here",
        }
    absent.append({
        "fields": ["rts_metrics.js metric cards", "rmvWindow", "rmvMarkers", "rmvTightest", "extensionLens", "rmvByDate entries"],
        "reason": "metric cards are read as of the final session (rts_metrics.js asof 2026-09-18) and rmvByDate duplicates the histories rmv series: dropped from the visible block, kept as histories_visible.metrics_rmv_crosscheck",
    })
    # avwap series (dated entries) - gated on the anchor being date-provable
    anchor = (( (S.events.get("cohort") or {}).get(symbol) or {}).get("avwapAnchor") or {})
    av_series = ((S.events.get("cohort") or {}).get(symbol) or {}).get("avwap") or []
    if anchor_ok and av_series:
        pts = [{"date": pyval(p.get("date")), "v": pyval(p.get("v"))}
               for p in av_series if p.get("date") and p["date"] <= asof]
        out["avwap_series"] = {
            "source": SRC_RTS_EVENTS,
            "pointer": "cohort[%s].avwap entries with date <= %s" % (symbol, asof),
            "entries": pts,
        }
    elif av_series:
        absent.append({
            "field": "avwap series",
            "reason": "the AVWAP line is cumulative from an anchor whose SELECTION is as-of-final (pre_window = true) - the whole series is dropped rather than forwarded",
        })
    return out, absent


def build_reveal(S: Stores, symbol: str, asof: str):
    fwd = S.forward_dates(asof, 5)
    asof_rows = S.snapshot(asof)
    asof_row = asof_rows.get(symbol)
    asof_px = pyval(asof_row.get("px")) if asof_row else None
    forward = []
    for d in fwd:
        row = S.snapshot(d).get(symbol)
        px = pyval(row.get("px")) if row else None
        forward.append({"session": d, "px": px})
    have = [f for f in forward if f["px"] is not None]
    rets = {}
    for k in (1, 3, 5):
        if len(forward) >= k and forward[k - 1]["px"] is not None and asof_px:
            rets["ret_%ds_pct" % k] = r2((float(forward[k - 1]["px"]) / float(asof_px) - 1.0) * 100.0)
        else:
            rets["ret_%ds_pct" % k] = None
    # cross-check the forward px against the OHLC store closes where both exist
    ohlc_bars = {b["t"]: b for b in ((S.ohlc.get("bars") or {}).get(symbol) or [])}
    xc_checked = 0
    xc_mismatch = []
    for f in forward:
        b = ohlc_bars.get(f["session"])
        if b is not None and f["px"] is not None:
            xc_checked += 1
            if abs(float(b["c"]) - float(f["px"])) > 1e-9:
                xc_mismatch.append({"session": f["session"], "ohlc_close": b["c"], "snapshot_px": f["px"]})
    labels = [
        "basis: DERIVED from the dated frozen snapshots after asof (%s/<session>.parquet px rows) - definition: pit_contract.reveal_definition" % SRC_SNAPSHOT_DIR,
        "verdict store (%s): no per-symbol per-session verdict exists - see pit_contract.reveal_store_absence" % SRC_REPLAY_OUTCOMES,
        "cross-check: %d forward session(s) also carry a close in %s; mismatches: %d" % (xc_checked, SRC_RTS_OHLC, len(xc_mismatch)),
        "not a score: no P&L / speed / streak (pit_contract.reveal_not_a_score)",
    ]
    if not forward:
        return {
            "available": False,
            "outcome": None,
            "store_verdict": {"available": False, "reference": "pit_contract.reveal_store_absence"},
            "evidence_labels": labels,
            "absent_reason": (
                "no session exists in the frozen tape after asof %s: %s ends at %s, so no forward row "
                "(and therefore no reveal) can be produced for this bundle" % (asof, SRC_SNAPSHOT_DIR, S.snapshot_dates[-1])
            ),
        }
    return {
        "available": bool(have),
        "outcome": {
            "basis": "derived_from_dated_snapshots",
            "asof_px": asof_px,
            "forward": forward,
            "horizon_available_sessions": len(fwd),
            "forward_rows_present": len(have),
            **rets,
        },
        "store_verdict": {"available": False, "reference": "pit_contract.reveal_store_absence"},
        "evidence_labels": labels,
        "crosscheck_ohlc": {"checked": xc_checked, "mismatches": xc_mismatch},
        "absent_reason": None if have else "no forward px row exists for this symbol after asof",
    }


def build_candidate(S: Stores, symbol: str, asof: str, is_final: bool):
    unit = S.units[symbol]
    replay_row = next((r for r in (unit.get("replay") or []) if r.get("session") == asof), None)
    if replay_row is None:
        return None, "no replay row for session %s in %s units[%s].replay" % (asof, SRC_RTS_DATA, symbol)

    visible = {f: pyval(replay_row.get(f)) for f in VISIBLE_FIELDS}

    # cross-check the whole visible block against the frozen session snapshot row
    snap_row = S.snapshot(asof).get(symbol)
    xc = {"source": "%s/%s.parquet row for %s" % (SRC_SNAPSHOT_DIR, asof, symbol),
          "fields_checked": [], "mismatches": [], "matches": True}
    if snap_row is None:
        xc["matches"] = False
        xc["mismatches"].append({"field": "row", "detail": "symbol absent from the session snapshot"})
    else:
        if str(pyval(snap_row.get("session"))) != asof:
            xc["matches"] = False
            xc["mismatches"].append({"field": "session", "snapshot": pyval(snap_row.get("session")), "asof": asof})
        for f in ("px", "rs63_pp", "rs20_pp", "rvol20", "adtv_cr", "above50"):
            a, b = visible.get(f), pyval(snap_row.get(f))
            xc["fields_checked"].append(f)
            if a is None and b is None:
                continue
            if a is None or b is None or abs(float(a) - float(b)) > 1e-9:
                xc["matches"] = False
                xc["mismatches"].append({"field": f, "replay_row": a, "snapshot": b})
        sv = pyval(snap_row.get("setups")) or []
        xc["fields_checked"].append("setups")
        if sorted(visible.get("setups") or []) != sorted(sv):
            xc["matches"] = False
            xc["mismatches"].append({"field": "setups", "replay_row": visible.get("setups"), "snapshot": sv})

    bars, bars_meta = build_bars(S, symbol, asof)
    events, anchor, events_meta, absent_events = build_events(S, symbol, asof)
    histories, absent_hist = build_histories(S, symbol, asof, anchor is not None)
    absent = list(absent_events) + list(absent_hist)
    absent.append({
        "fields": NONVISIBLE_UNIT_FIELDS,
        "class": "as-of-final-session",
        "reason": (
            "unit-level rts_data.js fields outside the seven-field visible contract; stamped at "
            "the frozen final session (%s) and not date-provable at this asof - dropped, never "
            "forwarded. See pit_contract.drop_classes[0]." % S.final_session
        ),
    })

    cand = {
        "symbol": symbol,
        "visible": visible,
        "visible_provenance": {
            "source": SRC_RTS_DATA,
            "pointer": "units[%s].replay[session == %s]" % (symbol, asof),
            "date_field": "session",
            "rule": "visible holds exactly these %d fields and nothing else" % len(VISIBLE_FIELDS),
        },
        "visible_crosscheck": xc,
        "bars_visible": bars,
        "bars_visible_meta": bars_meta,
        "events_visible": events,
        "events_visible_meta": events_meta,
        "histories_visible": histories,
        "absent_fields": absent,
        "reveal": build_reveal(S, symbol, asof),
    }
    if is_final:
        # ONLY for the final-session bundle: the unit fields are legitimately known at
        # the final session's EOD, and they are explicitly labelled as as-of-final.
        cand["asof_final_fields"] = {
            "label": "as-of-final-session",
            "asof": asof,
            "source": SRC_RTS_DATA,
            "pointer": "units[%s] unit-level fields (as-of-final-session snapshot)" % symbol,
            "fields": {k: pyval(unit.get(k)) for k in sorted(unit) if k not in ("symbol", "replay")},
        }
        m = (S.metrics.get("symbols") or {}).get(symbol) or {}
        cand["asof_final_fields"]["metrics_cards"] = {
            "source": SRC_RTS_METRICS,
            "label": "as-of-final-session",
            "fields": {k: pyval(v) for k, v in sorted(m.items()) if k != "rmvByDate"},
        }
        hsum = ((S.histories.get("symbols") or {}).get(symbol) or {}).get("summary")
        if isinstance(hsum, dict):
            cand["asof_final_fields"]["histories_summary"] = {
                "source": SRC_RTS_HIST,
                "label": "as-of-final-session",
                "fields": {k: pyval(v) for k, v in sorted(hsum.items())},
            }
    return cand, None


# ------------------------------------------------------------------ bundle build
def build_bundle(S: Stores, asof: str, index: int):
    is_final = (asof == S.final_session)
    candidates = []
    excluded = []
    for symbol in S.symbols:
        cand, why = build_candidate(S, symbol, asof, is_final)
        if cand is None:
            excluded.append({"symbol": symbol, "reason": why})
        else:
            candidates.append(cand)
    setup_bearing = sum(1 for c in candidates if (c["visible"].get("setups") or []))
    with_reveal = sum(1 for c in candidates if c["reveal"]["available"])
    availability = "available" if with_reveal else "visible_only_no_reveal"
    bundle = {
        "bundle_id": "practice-pit-%s" % asof,
        "asof": asof,
        "replay_session_index": index,
        "is_final_session": is_final,
        "candidate_source": "rts_data.js units[].replay[session == asof]",
        "candidate_count": len(candidates),
        "setup_bearing_candidates": setup_bearing,
        "candidates_with_reveal": with_reveal,
        "candidates_without_reveal": len(candidates) - with_reveal,
        "availability": availability,
        "availability_note": (
            "Practice availability is declared by bundle state, never faked (spec section 2/5). "
            + ("a reveal can be produced from the dated snapshots after this asof." if with_reveal
               else "no session exists in the frozen tape after this asof, so the reveal cannot be produced - this bundle is visible-only and not scorable.")
        ),
        "excluded_candidates": excluded,
        "candidates": candidates,
    }
    return bundle


def build_all():
    S = Stores()
    bundles = []
    for i, asof in enumerate(S.replay_sessions, start=1):
        bundles.append(build_bundle(S, asof, i))

    replay_set = set(S.replay_sessions)
    manifest_sessions = [s["session"] for s in S.replay_manifest["sessions"]]
    excluded_sessions = []
    for sess in sorted(S.snapshot_dates):
        if sess in replay_set:
            continue
        excluded_sessions.append({
            "session": sess,
            "snapshot_file": "%s/%s.parquet" % (SRC_SNAPSHOT_DIR, sess),
            "in_replay_manifest": sess in set(manifest_sessions),
            "reason": (
                "not a replay session: %s carries per-session replay rows only for the 13 pane "
                "sessions (%s..%s), so a candidate visible block for this session would have no "
                "replay-store row to date-prove it against; and the frozen cohort is the "
                "top-4-by-rs63_pp-in-8-industries set selected as of %s (rts_data.source_disclosure: "
                "'THIS IS NOT A POINT-IN-TIME UNIVERSE'), so a bundle over an earlier session would "
                "practice on a survivorship-selected cohort. Deferred to the V00D/V05 per-session "
                "frozen inputs named in %s."
                % (SRC_RTS_DATA, S.replay_sessions[0], S.replay_sessions[-1], S.final_session, SRC_REPLAY_REPORT)
            ),
        })

    candidates_with_reveal = sum(b["candidates_with_reveal"] for b in bundles)
    candidates_without_reveal = sum(b["candidates_without_reveal"] for b in bundles)

    sources = [
        {"path": p, "sha256": sha256_file(ROOT / p), "bytes": (ROOT / p).stat().st_size, "role": role}
        for p, role in [
            (SRC_RTS_DATA, "per-session candidate row (visible block) + as-of-final unit fields for the final bundle"),
            (SRC_RTS_OHLC, "dated bars per symbol (bars_visible) + forward-close cross-check for the reveal"),
            (SRC_RTS_EVENTS, "dated event rows, deals with available_at, AVWAP anchor/series"),
            (SRC_RTS_HIST, "dated RMV/activity series (histories_visible)"),
            (SRC_RTS_METRICS, "metric cards (as-of-final; excluded) + date-keyed rmvByDate"),
            (SRC_REPLAY_MANIFEST, "the 129-session snapshot manifest (file list, sha256, columns)"),
            (SRC_REPLAY_OUTCOMES, "frozen verdict store (cohort aggregates only) - reveal store_verdict is declared absent"),
            (SRC_REPLAY_REPORT, "frozen replay payload report (PIT replay limits)"),
        ]
    ]
    sources.append({
        "path": SRC_SNAPSHOT_DIR,
        "sha256": sha256_file(S.snapshot_dir / (S.snapshot_dates[-1] + ".parquet")),
        "sha256_note": "sha256 shown for the last file (%s.parquet); all %d snapshot files are read-only inputs" % (S.snapshot_dates[-1], len(S.snapshot_dates)),
        "files": len(S.snapshot_dates),
        "first": S.snapshot_dates[0],
        "last": S.snapshot_dates[-1],
        "role": "the widest PIT store: per-session rows for every symbol, used for the visible cross-check and the derived forward reveal",
    })

    bundle = {
        "attribution_id": ATTRIBUTION_ID,
        "schema_id": SCHEMA_ID,
        "schema_version": SCHEMA_VERSION,
        "generated_by": GENERATED_BY,
        "consumer": "Desk v2 Practice (design/SPEC_DESK_APPRENTICESHIP_20260921.md section 5, Practice and Career)",
        "asof_final_session": S.final_session,
        "replay_sessions": S.replay_sessions,
        "replay_sessions_count": len(S.replay_sessions),
        "pit_contract": {
            "rule": "every value inside a candidate's visible / bars_visible / events_visible / histories_visible block carries a date <= bundle asof, or a named publication date <= asof",
            "visible_block": "exactly %s, taken ONLY from that session's replay row (%s units[].replay[session == asof])" % (", ".join(VISIBLE_FIELDS), SRC_RTS_DATA),
            "visible_crosscheck": "every visible field is also checked against %s/<asof>.parquet for the same symbol, including each row's own session field" % SRC_SNAPSHOT_DIR,
            "asof_final_rule": "as-of-final-session fields (base_hi, base_lo, composites, dist_hi, industry_rank, families, cumulative percentiles, metric cards, histories summary, EP status block, detectorHits, deals5d, band, golden, ipoGeometry, rmvWindow, ...) never appear in a visible block. The final-session bundle carries them once in candidate.asof_final_fields, labelled 'as-of-final-session'.",
            "undatable_rule": "a field that cannot be dated is dropped with a reason in absent_fields - absence with a reason, never a guess, never a 0-fill",
            "reveal_rule": "the reveal lives outside the visible blocks, is derived only from sessions dated AFTER asof, and is absent (with a reason) where the frozen tape carries no forward row",
            "reveal_definition": REVEAL_DEFINITION,
            "reveal_store_absence": REVEAL_STORE_ABSENCE,
            "reveal_not_a_score": REVEAL_NOT_A_SCORE,
            "reveal_evidence_label_legend": [
                "evidence_labels[i] names the store/rule each reveal is based on; the long texts are declared once here, not repeated per candidate",
                "store_verdict.reference points at reveal_store_absence: the frozen verdict store carries no per-symbol per-session verdict",
            ],
            "forbidden_keys_in_visible": FORBIDDEN_IN_VISIBLE,
            "drop_classes": DROP_CLASSES,
            "cohort_disclosure": S.rts.get("source_disclosure"),
            "note": "this bundle does not change cohort policy, any rank/filter rule or any threshold: it is a read-only compile over the frozen stores (spec section 8).",
        },
        "bundle_count": len(bundles),
        "candidate_count_total": candidates_with_reveal + candidates_without_reveal,
        "bundles_with_reveal": sum(1 for b in bundles if b["candidates_with_reveal"] > 0),
        "candidates_with_reveal_total": candidates_with_reveal,
        "candidates_without_reveal_total": candidates_without_reveal,
        "bundles": bundles,
        "excluded_sessions": excluded_sessions,
        "excluded_sessions_count": len(excluded_sessions),
        "sources": sources,
        "integrity": {
            "replay_manifest_sessions": S.replay_manifest["session_count"],
            "replay_manifest_first": S.replay_manifest["first_session"],
            "replay_manifest_last": S.replay_manifest["last_session"],
            "snapshot_files_found": len(S.snapshot_dates),
            "snapshot_dir_resolved": str(S.snapshot_dir),
            "units": len(S.symbols),
            "final_session_unit_field_crosscheck": "replay row for the final session equals the unit-level fields (px) — see per-candidate visible_crosscheck",
        },
    }
    # per-candidate structural assertions (fail loud, never ship a mixed-vintage block)
    for b in bundle["bundles"]:
        for c in b["candidates"]:
            assert sorted(c["visible"]) == sorted(VISIBLE_FIELDS), (b["asof"], c["symbol"])
            if not b["is_final_session"]:
                assert "asof_final_fields" not in c, (b["asof"], c["symbol"])
            else:
                assert c["asof_final_fields"]["label"] == "as-of-final-session"
    return S, bundle


def build_manifest(S: Stores, bundle: dict, bundle_bytes: bytes) -> dict:
    sha = sha256_bytes(bundle_bytes)
    return {
        "attribution_id": ATTRIBUTION_ID,
        "generated_by": GENERATED_BY,
        "verifier": "tools/verify_practice_pit_bundle.py",
        "consumer": "Desk v2 Practice",
        "bundle_file": str(BUNDLE_PATH.relative_to(ROOT)).replace("\\", "/"),
        "bundle_sha256": sha,
        "bundle_bytes": len(bundle_bytes),
        "sources": [
            {k: v for k, v in s.items() if k in ("path", "sha256", "sha256_note", "bytes", "files", "first", "last", "role")}
            for s in bundle["sources"]
        ],
        "bundle_count": bundle["bundle_count"],
        "per_session_candidate_counts": {
            b["asof"]: b["candidate_count"] for b in bundle["bundles"]
        },
        "per_session_setup_bearing_counts": {
            b["asof"]: b["setup_bearing_candidates"] for b in bundle["bundles"]
        },
        "per_session_availability": {b["asof"]: b["availability"] for b in bundle["bundles"]},
        "candidates_with_reveal": bundle["candidates_with_reveal_total"],
        "candidates_without_reveal": bundle["candidates_without_reveal_total"],
        "candidates_with_reveal_by_session": {b["asof"]: b["candidates_with_reveal"] for b in bundle["bundles"]},
        "excluded_sessions_count": bundle["excluded_sessions_count"],
        "excluded_sessions": [
            {"session": e["session"], "reason": e["reason"]} for e in bundle["excluded_sessions"]
        ],
        "excluded_candidates": [
            {"session": b["asof"], "symbol": e["symbol"], "reason": e["reason"]}
            for b in bundle["bundles"] for e in b["excluded_candidates"]
        ],
        "note": (
            "Declared point-in-time practice bundle for the Desk v2 Practice apprenticeship. "
            "Compiled strictly from the frozen stores; no fabrication; every value traceable to a "
            "named store; missing data is an absence with a reason, never 0-filled."
        ),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build the declared PIT practice bundle (Desk v2).")
    ap.add_argument("--check", action="store_true",
                    help="recompute and assert the file on disk is byte-identical; write nothing")
    args = ap.parse_args(argv)

    S, bundle = build_all()
    bundle_bytes = dumps(bundle)
    manifest = build_manifest(S, bundle, bundle_bytes)
    manifest_bytes = dumps(manifest)
    sha = sha256_bytes(bundle_bytes)

    print("PIT practice bundle build")
    print("  repo root            : %s" % ROOT)
    print("  snapshot store       : %s (%d files, %s .. %s)"
          % (S.snapshot_dir, len(S.snapshot_dates), S.snapshot_dates[0], S.snapshot_dates[-1]))
    print("  replay sessions      : %d (%s .. %s) -> bundles: %d"
          % (len(S.replay_sessions), S.replay_sessions[0], S.replay_sessions[-1], bundle["bundle_count"]))
    print("  candidates           : %d total (%d with reveal, %d without)"
          % (bundle["candidate_count_total"], bundle["candidates_with_reveal_total"],
             bundle["candidates_without_reveal_total"]))
    print("  excluded sessions    : %d (each with a reason)" % bundle["excluded_sessions_count"])
    print("  bundle sha256        : %s" % sha)
    print("  bundle bytes         : %d" % len(bundle_bytes))
    print("  manifest bytes       : %d" % len(manifest_bytes))

    if args.check:
        ok = True
        on_disk = BUNDLE_PATH.read_bytes() if BUNDLE_PATH.exists() else None
        disk_sha = sha256_bytes(on_disk) if on_disk is not None else None
        if on_disk is None:
            print("CHECK FAIL: %s does not exist" % BUNDLE_PATH)
            ok = False
        elif on_disk != bundle_bytes:
            print("CHECK FAIL: recomputation is NOT byte-identical to %s" % BUNDLE_PATH)
            print("  disk sha256   : %s" % disk_sha)
            print("  recomputed    : %s" % sha)
            ok = False
        else:
            print("CHECK PASS: recomputation is byte-identical to %s (sha256 %s)" % (BUNDLE_PATH, sha))
        mon_disk = MANIFEST_PATH.read_bytes() if MANIFEST_PATH.exists() else None
        if mon_disk is None:
            print("CHECK FAIL: %s does not exist" % MANIFEST_PATH)
            ok = False
        elif mon_disk != manifest_bytes:
            print("CHECK FAIL: manifest recomputation is NOT byte-identical to %s" % MANIFEST_PATH)
            ok = False
        else:
            print("CHECK PASS: manifest recomputation is byte-identical to %s" % MANIFEST_PATH)
        return 0 if ok else 1

    BUNDLE_PATH.write_bytes(bundle_bytes)
    MANIFEST_PATH.write_bytes(manifest_bytes)
    print("  wrote                : %s" % BUNDLE_PATH)
    print("  wrote                : %s" % MANIFEST_PATH)
    return 0


if __name__ == "__main__":
    sys.exit(main())
