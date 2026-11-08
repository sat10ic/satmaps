#!/usr/bin/env python
"""tools/build_track_record.py - shortlist TRACK RECORD (published + full snapshot history).

  py tools/build_track_record.py                        # rebuild the v1 file AND the full-history file
  py tools/build_track_record.py --out <path>           # write the v1-compatible document elsewhere
  py tools/build_track_record.py --full-out <path>      # write the full-history document elsewhere
  py tools/build_track_record.py --skip-v1              # do not write the v1 file at all
  py tools/build_track_record.py --limit 5              # fast iteration: 5 newest non-published days
  py tools/build_track_record.py --from-date 2026-08-01 --to-date 2026-08-31
  py tools/build_track_record.py --generated-at 2026-09-22T00:00:00Z   # byte-deterministic runs
  py tools/build_track_record.py --compare-v1 design/data/track_record.json   # compare only, no build
  py tools/build_track_record.py --pack-only --pack design/data/track_record_gz.json
                                                       # package the EXISTING full file (no rebuild)
  py tools/build_track_record.py --compare-v1 design/data/track_record.json --full-out design/data/track_record_gz.json
                                                       # packed files are decoded first: the
                                                       # published-day regression gate

WHAT THIS IS
  For every day the market map shipped (a published market_map_YYYY-MM-DD.html in the
  repo ROOT carrying the embedded payload `const DATA = window.DATA = {...}`), this
  script reads the payload's columnar `rows` block, replicates the Tactical Radar
  shortlist membership rules from ui/js/app.js (renderRadar: base pool -> per-family
  columns -> getRankScore ordering) and then measures what happened AFTER the shortlist
  day, straight from the canonical bhavcopy store via build_theme_matrix.load_canonical_data.

  It is a DATA artifact: no UI, no html rebuild, no change to app.js or the builder.

  TWO OUTPUTS, ONE ENGINE
    --out       (default design/data/track_record.json) - schema 1, the PUBLISHED slice:
                days / aggregates / gaps / reconstructed_days / reconstruction_validation.
                This is the file build_theme_matrix.py embeds as payload.trackRecord.
    --full-out  (default design/data/track_record_full.json) - schema 2, the same v1 keys
                BYTE-IDENTICAL plus `history`: EVERY session the repo has a state record
                for (the 3 published days + all history/snapshots/*.parquet days), oldest
                -> newest, each day labelled with its tier.
  The two documents are produced from one computation: the v1 document is a strict view
  of the full document (v1_view()), so the published numbers cannot drift between them.

FULL HISTORY (schema 2 `history` block)
  tiers       `published` (a shipped artifact exists - entries come from the HTML path,
              never recomputed), `reconstructed-validated` (the session the v1 engine
              reconstructed and validated, currently 2026-09-17), `snapshot` (every other
              history/snapshots/<d>.parquet session, rebuilt through the SAME membership +
              outcome path with the variant the validation chose).
  entry shape the three published days and the reconstructed-validated day carry their v1
              OBJECT entries verbatim (`"entry_format": "v1"`); the bulk `snapshot` days
              carry compact ARRAY rows (`"entry_format": "array-v2"`) laid out by
              history.entry_cols - the pre-agreed fallback for a raw file far above the
              6 MB threshold (113k entries x ~570 B/entry would be ~65 MB of repeated key
              names). Same numbers, same open-cell semantics: a cell is OPEN iff
              elapsed < h (elapsed == h iff closed), so `open` is implied, never dropped.
  aggregates  top-level `aggregates` stays the published slice (v1 semantics); the new
              history.aggregates_by_tier re-runs the SAME build_aggregates over each tier.
  filters     --limit / --from-date / --to-date narrow the NON-published days only (the
              published days are always carried) and are recorded in history.filter.

FULL-HISTORY PACKAGING (`--pack`, schema 3 - payload.trackRecordGz)
  The full document is 22.8 MB raw / 5.52 MB gzipped, far above a page payload. --pack writes
  a trimmed copy of it as ONE deterministic gzip+base64 blob (gzip mtime pinned to 0, keys
  sorted, compact separators) inside design/data/track_record_gz.json - the builder embeds
  the wrapper's `blob` string as payload.trackRecordGz, NEXT TO the untouched v1
  payload.trackRecord (same loader pattern: absent/broken file -> key absent, warn, never a
  failed build). Same trick as the candle store's candleBuffer, with mtime=0 for determinism.
  The blob carries {schema, generated_at, session_end, tiers, entry_cols, symbols, days,
  aggregates_by_tier, notes}:
    published + reconstructed-validated days  the v1 day objects VERBATIM - decoding the blob
        must reproduce design/data/track_record.json's published numbers byte-for-byte
        (compare_packed_published(); --compare-v1 decodes a packed file first, so the gate is
        one command: 0 mismatches).
    snapshot days  day metadata + per-day aggregates kept; entries trimmed to PACK_ENTRY_COLS
        (s = index into `symbols`, k, p0, r1..r63 = mv, mfe, mae, on, ba). Dropped because
        derivable or constant, never adjusted: rank, conf (null in every stored entry), the
        per-horizon mfe/mae (kept as the single widest-window extreme), the per-horizon
        elapsed/open flags (a cell at horizon h is OPEN iff on < h; `on` = the stored elapsed
        at the widest horizon = min(63, sessions available)).
    ba  basis alert: 1 iff one single-session |change| above 35% sits inside the window the
        entry's outcomes were measured over (the symbol's own sessions d+1 .. d+on). A
        corporate-action suspicion is FLAGGED, never adjusted; a flagged row keeps its numbers.
  SIZE  the plan's 1.2 MB budget is NOT reachable at the stored precision - the blob ships at
        the measured floor: 5,519,968 gz (raw file) -> 5,366,938 (per-day aggregates dropped)
        -> 3,159,894 (28 -> 13 entry columns) -> 2,855,776 gz / 3,806,144 base64 chars (the
        shipped floor, 2.38x the budget). Even 1%-granularity numbers (2dp, mfe/mae dropped)
        measure 1,498,481 gz = 1.25x. The budget stays OPEN with its number printed (see
        PACK_FLOOR_NOTE); the byte-identical published days are never traded away for it.

DETERMINISM
  Same inputs -> same bytes: keys are dumped sorted, every value is rounded at its source
  (4dp fractions / 2dp percent / 6dp scores) and no set/dict iteration order reaches the
  output. `generated_at` is the one wall-clock field - pass --generated-at to freeze it
  and two runs are byte-identical.

RUNTIME
  One canonical-store load (~15-20 s for 253 sessions) + ~0.1-0.25 s per snapshot day;
  the full 130-day run measures ~60 s wall clock, well inside the 3-minute budget.

MEMBERSHIP (ported from ui/js/app.js, read at the pinned revision of 2026-09-21)
  base pool        row.setups non-empty AND (row.ladder or 0) < 2 AND NOT row.wideBase
                   then a STABLE confidence-descending pre-sort (app.js renders the pool
                   in that order before splitting the columns).
  EP               setups include any of EP_EVENT, EP_DELAYED, UNVERIFIED, EP_AHEAD,
                   DAY1_EP, DELAYED_EP
  IPO              setups include IPO_BREAKOUT or IPO_SETUP
  PULLBACK         setups include MA_PULLBACK
  SQUEEZE          setups include SQUEEZE
  rank             getRankScore descending, stable: rs63Pctile(or rs63 or 50)
                   x min(rvol20(or 1.0), 4.0) x themeWeight, themeWeight from the theme
                   whose name == row.sub (DATA.themes) else row.ind (DATA.industryThemes):
                   ACCEL 1.2, PERSIST 1.0, FADE 0.8, DETER 0.6.
  A row matching two setup lists appears in BOTH columns (they are separate columns, not
  one deduped list) - n_entries is therefore the sum of the four family counts.

  NOT applied: UI-state filters (safeExecOnly, hideFreshListings, minPrice,
  hideCarriedOver, universe/sector/industry/search, liquidity hide). Those are user
  toggles, not published-column membership; the safe-exec gate engine impact is reported
  per day as a diagnostic count only (ui_gates_excluded).

OUTCOMES (expanding, in the symbol's own sessions after the shortlist day)
  P0          = canonical store close on the shortlist session
  mv   (h)    = close[d+h] / P0 - 1                    (close-to-close, EOD, no slippage)
  mfe  (h)    = max(high[d+1..d+h]) / P0 - 1
  mae  (h)    = min(low[d+1..d+h])  / P0 - 1
  horizons    1, 3, 5, 10, 21, 63 sessions
  closed      h sessions exist after d -> open=False, elapsed=h
  open        fewer than h sessions exist -> open=True, elapsed=n_available and mv/mfe/mae
              are the TO-DATE values over sessions 1..n_available (mv = last close).
  mv/mfe/mae are FRACTIONS of P0 (0.0123 = +1.23%) rounded to 4dp, i.e. 2dp on the
  percent scale; pct_pos is a percentage rounded to 2dp.

MISSING-DATA POLICY
  Missing payload fields in an older schema are defaulted (wideBase -> False, ladder -> 0,
  confidence -> null, rvol20 -> 1.0, rs63Pctile -> rs63 -> 50), recorded per day in
  source_files[].missing_fields, and never imputed for prices: a symbol/day with no
  canonical close is skipped and counted in that day's `omissions`.

RECONSTRUCTION MODE (sessions with no artifact, e.g. 2026-09-17)
  A gap session that has history/snapshots/<d>.parquet (the as-of-that-day snapshot the
  builder wrote) is rebuilt through the SAME membership + outcome path and emitted in
  `reconstructed_days` with source='reconstructed-validated'. Reconstructed days are not
  mixed into `days` / `aggregates` (published days only).
  Recomputes (never guesses):
    setups     taken from the snapshot
    ladder     G6 rule re-run on the canonical store (changes >= 4.5% with shrinking
               in-lock volume) - measured 100% agreement with the payload flag
    wideBase   G1 predicate applied to the snapshot's STORED base box. MEASURED CAVEAT:
               this is NOT the geometry the shipped flag used. build_theme_matrix.py
               ~2517 computes wideBase from the detector's pre-store base_hi/base_lo,
               while the row (and the snapshot) expose the base-store pivot/base_low
               override (~2487), so the stored-box recompute over-flags. Both variants
               ('stored_box_wb_gate' and 'ladder_only') are therefore measured against
               the days that have BOTH a snapshot and an artifact, and the variant with
               the higher measured per-family match rate is the one shipped for the
               reconstructed day; both are reported in validation.by_variant.
  Genuinely unavailable inputs are listed per entry in `approx` and explained in the day's
  `approximations`: confidence (the app.js pool pre-sort by confidence is approximated by
  snapshot row order), and the getRankScore themeWeight (no payload theme tables exist for
  a reconstructed session -> weight 1.0). hazards/clRange/cap are not stored either, so the
  live-ui gate diagnostic is not computed for reconstructed days.
  VALIDATION RECIPE (the acceptance): for every day with both a snapshot and an artifact,
  run the snapshot path, diff its entry sets per family against the HTML-derived sets and
  report matched/missing/extra + match rate (matched / published). Those measured rates are
  carried into the reconstructed day's metadata as fidelity evidence. Known, documented,
  NOT fixed: setup counts jump sharply across the week (non-empty setups 2026-09-16: 407,
  2026-09-17: 433, 2026-09-18: 1184, 2026-09-21: 1063), so each day reflects that day's own
  detector rules.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import gzip
import hashlib
import json
import math
import os
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent))

from build_theme_matrix import load_canonical_data  # noqa: E402

HORIZONS = (1, 3, 5, 10, 21, 63)
FAMILIES = ("EP", "IPO", "PULLBACK", "SQUEEZE")
FAMILY_SETUPS = {
    "EP": ("EP_EVENT", "EP_DELAYED", "UNVERIFIED", "EP_AHEAD", "DAY1_EP", "DELAYED_EP"),
    "IPO": ("IPO_BREAKOUT", "IPO_SETUP"),
    "PULLBACK": ("MA_PULLBACK",),
    "SQUEEZE": ("SQUEEZE",),
}
# fields whose absence from a day's payload schema is reported in metadata
TRACKED_FIELDS = (
    "setups", "ladder", "wideBase", "confidence",
    "rs63Pctile", "rs63", "rvol20", "sub", "ind", "px",
)
LADDER_EXCL = 2
DEFAULT_OUT = ROOT / "design" / "data" / "track_record.json"
DEFAULT_FULL_OUT = ROOT / "design" / "data" / "track_record_full.json"
DEFAULT_PACK = ROOT / "design" / "data" / "track_record_gz.json"

# --- full-history tiers (schema 2 `history` block)
TIER_PUBLISHED = "published"                      # a shipped market_map_*.html exists
TIER_RECON_VALIDATED = "reconstructed-validated"  # the session the v1 engine reconstructed
TIER_SNAPSHOT = "snapshot"                        # every other history/snapshots/*.parquet day
TIERS = (TIER_PUBLISHED, TIER_RECON_VALIDATED, TIER_SNAPSHOT)
ENTRY_FORMAT_V1 = "v1"                            # v1 object entries (published / reconstructed)
ENTRY_FORMAT_ARRAY = "array-v2"                   # compact array rows (bulk snapshot days)
FAMILY_INDEX = {f: i for i, f in enumerate(FAMILIES)}
# Compact array-row layout for the bulk days. Same numbers as the v1 entry object; `open`
# is NOT dropped - it is implied (a cell is open iff elapsed < h, because the engine sets
# elapsed = h exactly when the window closed), and elapsed is carried per horizon.
ARRAY_ENTRY_COLS = (
    "s", "k", "rank", "p0",
    *[f"mv{h}" for h in HORIZONS],
    *[f"mfe{h}" for h in HORIZONS],
    *[f"mae{h}" for h in HORIZONS],
    *[f"el{h}" for h in HORIZONS],
)
V1_KEYS = ("schema", "generated_at", "session_end", "horizons", "source_files", "gaps",
           "days", "aggregates", "reconstructed_days", "reconstruction_validation", "notes")

PAYLOAD_MARKER_RE = re.compile(r"(?:const|let|var)\s+DATA\s*=\s*(?:window\.DATA\s*=\s*)?")
THEME_WEIGHTS = {"ACCEL": 1.2, "PERSIST": 1.0, "FADE": 0.8, "DETER": 0.6}


# ----------------------------------------------------------------- payload reading
def extract_payload(html_text: str) -> dict:
    """Pull the embedded `const DATA = window.DATA = {...}` JSON object out of an html."""
    dec = json.JSONDecoder()
    for m in PAYLOAD_MARKER_RE.finditer(html_text):
        start = m.end()
        if start >= len(html_text) or html_text[start] != "{":
            continue
        try:
            obj, _end = dec.raw_decode(html_text, start)
        except ValueError:
            continue
        if isinstance(obj, dict) and "rows" in obj:
            return obj
    raise ValueError("no embedded DATA payload with a rows block found")


def read_payload(path: Path) -> dict:
    return extract_payload(path.read_text(encoding="utf-8", errors="replace"))


def payload_rows(payload: dict) -> list[dict]:
    """De-columnarise payload['rows'] ({'cols': [...], 'data': [[...], ...]})."""
    block = payload.get("rows")
    if isinstance(block, dict):
        cols = list(block.get("cols") or [])
        data = block.get("data") or []
    elif isinstance(block, list):  # already a list of row dicts (older/hand-made payload)
        return [dict(r) for r in block if isinstance(r, dict)]
    else:
        raise ValueError("payload rows block is neither columnar nor a row list")
    out = []
    for raw in data:
        if not isinstance(raw, (list, tuple)):
            continue
        rec = {}
        for i, name in enumerate(cols):
            rec[name] = raw[i] if i < len(raw) else None
        for f in TRACKED_FIELDS:  # stable schema: absent fields read as None (JS undefined)
            rec.setdefault(f, None)
        out.append(rec)
    return out


def day_missing_fields(cols: list[str], rows: list[dict]) -> list[str]:
    """Tracked fields absent from the schema, or present but null for every row."""
    missing = []
    for f in TRACKED_FIELDS:
        if f not in cols:
            missing.append(f)
            continue
        if not any(r.get(f) is not None for r in rows):
            missing.append(f)
    return missing


# ----------------------------------------------------------------- membership (app.js parity)
def theme_token_maps(payload: dict) -> tuple[dict, dict]:
    def one(key):
        out = {}
        for t in (payload.get(key) or []):
            if isinstance(t, dict) and t.get("name") is not None:
                out.setdefault(t["name"], t.get("stateToken"))
        return out
    return one("themes"), one("industryThemes")


def theme_weight(row: dict, sub_tokens: dict, ind_tokens: dict) -> float:
    """getThemeContext(r) + stateToken weight, exactly as app.js getRankScore does."""
    sub, ind = row.get("sub"), row.get("ind")
    token = None
    if sub in sub_tokens:
        token = sub_tokens[sub]
    elif ind in ind_tokens:
        token = ind_tokens[ind]
    if token is None:
        return 1.0
    return THEME_WEIGHTS.get(token, 1.0)


def rank_score(row: dict, sub_tokens: dict, ind_tokens: dict) -> float:
    rp = row.get("rs63Pctile")
    if rp is None:
        rp = row.get("rs63")
        if rp is None:
            rp = 50
    try:
        rp = float(rp)
    except (TypeError, ValueError):
        rp = 50.0
    rv = row.get("rvol20")
    if rv is None:
        rv = 1.0
    try:
        rv = float(rv)
    except (TypeError, ValueError):
        rv = 1.0
    if not math.isfinite(rp):
        rp = 50.0
    if not math.isfinite(rv):
        rv = 1.0
    return rp * min(rv, 4.0) * theme_weight(row, sub_tokens, ind_tokens)


def _num(v, default: float = 0.0) -> float:
    """JS `(v || default)` for numbers: None/''/non-numeric -> default."""
    if v is None or isinstance(v, bool):
        return default
    try:
        f = float(v)
    except (TypeError, ValueError):
        return default
    return f if math.isfinite(f) else default


def base_pool(rows: list[dict]) -> list[dict]:
    """app.js: setups non-empty AND ladder < 2 AND not wideBase, then confidence-desc."""
    pool = [r for r in rows
            if (r.get("setups") or []) and _num(r.get("ladder")) < LADDER_EXCL
            and not r.get("wideBase")]
    return sorted(pool, key=lambda r: -_num(r.get("confidence")))


def family_entries(pool: list[dict], sub_tokens: dict, ind_tokens: dict) -> dict:
    """{family: [ {s, conf, rank, score, row} ... ]} in getRankScore-descending order."""
    out = {}
    for fam in FAMILIES:
        wanted = FAMILY_SETUPS[fam]
        members = [r for r in pool if any(t in (r.get("setups") or []) for t in wanted)]
        members.sort(key=lambda r: -rank_score(r, sub_tokens, ind_tokens))
        out[fam] = [
            {"s": r.get("s"), "conf": r.get("confidence"), "rank": i + 1,
             "score": round(rank_score(r, sub_tokens, ind_tokens), 6), "row": r}
            for i, r in enumerate(members)
        ]
    return out


# ----------------------------------------------------------------- ui diagnostic (not membership)
def ui_gate_exclusion(row: dict) -> str | None:
    """Port of the LIVE-DEFAULT UI exclusions (safeExecOnly block + evaluateStockGates
    with DEFAULT_GATES_CONFIG, no localStorage). DIAGNOSTIC ONLY - never used to build
    the membership, see module docstring."""
    haz = row.get("hazards") or []
    if "T2T" in haz or "CIRCUIT_2PCT" in haz:
        return "hazard_T2T_or_2pct"
    adtv = row.get("adtvCr")
    if adtv is not None and adtv < 1.0:
        return "adtv_lt_1cr"
    if row.get("isT2T") or row.get("series") in ("BE", "BZ", "SM", "ST"):
        return "t2t_series"
    if row.get("circuitBand") == "2%" or "CIRCUIT_2PCT" in haz:
        return "circuit_2pct"
    if row.get("circuit") in ("COLLAR_2PCT", "UC_RISK", "LC_RISK"):
        return "collar"
    if adtv is None:
        return None  # young listing: liquidity unclassified -> gate passes
    if adtv < 3.0:
        return "turnover_floor_3cr"
    is_large = adtv >= 20.0 or float(row.get("cap") or 0) >= 20000.0
    min_adr = 1.2 if is_large else 2.5
    adr = row.get("adr20")
    if adr is None:
        adr = row.get("atrp20") or 0
    if adr < min_adr:
        return "adr_floor"
    cl = row.get("clRange")
    if cl is not None and cl < 0.55:
        return "close_range_55"
    rv = row.get("rvol20")
    if rv is None:
        rv = 1.0
    setups = row.get("setups") or []
    if any(s in setups for s in ("IPO_BREAKOUT", "EP_EVENT", "DAY1_EP", "UNVERIFIED")) and rv < 1.30:
        return "breakout_rvol_130"
    if any(s in setups for s in ("MA_PULLBACK", "SQUEEZE")) and rv > 0.85:
        return "reversion_rvol_085"
    return None


# ----------------------------------------------------------------- outcomes
def _finite(values) -> list[float]:
    out = []
    for v in values:
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            continue
        fv = float(v)
        if math.isfinite(fv):
            out.append(fv)
    return out


def _r4(x):
    return None if x is None else round(float(x), 4)


def forward_outcomes(closes, highs, lows, i0: int, horizons=HORIZONS) -> dict:
    """Expanding windows after index i0 (the shortlist session) for one symbol."""
    p0 = closes[i0] if 0 <= i0 < len(closes) else None
    if p0 is None or not isinstance(p0, (int, float)) or not math.isfinite(float(p0)) or float(p0) <= 0:
        return {}
    p0 = float(p0)
    n_avail = max(0, len(closes) - i0 - 1)
    out = {}
    for h in horizons:
        if n_avail >= h:
            k = i0 + h
            win_hi = _finite(highs[i0 + 1:k + 1])
            win_lo = _finite(lows[i0 + 1:k + 1])
            cell_c = closes[k]
            mv = (float(cell_c) / p0 - 1.0) if isinstance(cell_c, (int, float)) and math.isfinite(float(cell_c)) else None
            out[h] = {
                "mv": _r4(mv),
                "mfe": _r4(max(win_hi) / p0 - 1.0) if win_hi else None,
                "mae": _r4(min(win_lo) / p0 - 1.0) if win_lo else None,
                "open": False,
                "elapsed": h,
            }
        else:
            n = n_avail
            if n >= 1:
                to_hi = _finite(highs[i0 + 1:])
                to_lo = _finite(lows[i0 + 1:])
                last = closes[-1]
                mv = (float(last) / p0 - 1.0) if isinstance(last, (int, float)) and math.isfinite(float(last)) else None
                out[h] = {
                    "mv": _r4(mv),
                    "mfe": _r4(max(to_hi) / p0 - 1.0) if to_hi else None,
                    "mae": _r4(min(to_lo) / p0 - 1.0) if to_lo else None,
                    "open": True,
                    "elapsed": n,
                }
            else:
                out[h] = {"mv": None, "mfe": None, "mae": None, "open": True, "elapsed": 0}
    return out


def series_index(data_by_sym: dict) -> dict:
    """{symbol: {date: position}} - the symbol's OWN session list (halts/absences are
    skipped, never filled)."""
    return {sym: {d: i for i, d in enumerate(s.get("dates") or [])}
            for sym, s in data_by_sym.items()}


# ----------------------------------------------------------------- aggregation
def _agg_cell(cells: list[dict]) -> dict:
    closed = [c for c in cells if not c.get("open") and c.get("mv") is not None]
    mvs = [c["mv"] for c in closed]
    exc = [c for c in cells if c.get("mfe") is not None or c.get("mae") is not None]
    mfes = [c["mfe"] for c in exc if c.get("mfe") is not None]
    maes = [c["mae"] for c in exc if c.get("mae") is not None]
    return {
        "n": len(mvs),
        "avg_mv": round(sum(mvs) / len(mvs), 4) if mvs else None,
        "med_mv": round(statistics.median(mvs), 4) if mvs else None,
        "pct_pos": round(100.0 * sum(1 for m in mvs if m > 0) / len(mvs), 2) if mvs else None,
        "avg_mfe": round(sum(mfes) / len(mfes), 4) if mfes else None,
        "avg_mae": round(sum(maes) / len(maes), 4) if maes else None,
    }


def aggregate(entries: list[dict]) -> dict:
    """{horizon_key: cell} over a flat entry list (each entry carries fam + fwd)."""
    out = {}
    for h in HORIZONS:
        out[str(h)] = _agg_cell([e["fwd"].get(str(h)) or e["fwd"].get(h) or {}
                                 for e in entries if e.get("fwd")])
    return out


def build_aggregates(days: list[dict]) -> dict:
    by_family = {}
    all_entries = []
    for fam in FAMILIES:
        fam_entries = [e for d in days for e in d["entries"] if e["fam"] == fam]
        all_entries.extend(fam_entries)
        by_family[fam] = {
            "entries": len(fam_entries),
            "horizons": aggregate(fam_entries),
        }
    return {
        "by_family": by_family,
        "overall": {"entries": len(all_entries), "horizons": aggregate(all_entries)},
    }


# ----------------------------------------------------------------- outcome pass (shared)
def entries_for_families(fams: dict, data_by_sym: dict, pos_by_sym: dict, session_date,
                         conf_field: str = "conf", extra_approx=None) -> tuple[list, list]:
    """One entry per (family, symbol) with P0 + expanding forward outcomes, plus the
    per-day omission log. Shared by the published-day and reconstruction paths."""
    entries, omissions = [], []
    for fam in FAMILIES:
        for fe in fams[fam]:
            sym = fe["s"]
            rec = {"s": sym, "fam": fam, conf_field: fe["conf"], "rank": fe["rank"],
                   "p0": None, "fwd": {}}
            if extra_approx:
                rec["approx"] = list(extra_approx)
            key = str(sym).strip().upper() if sym else ""
            s = data_by_sym.get(key)
            idx = pos_by_sym.get(key, {}).get(session_date) if s else None
            if s is None or idx is None:
                omissions.append(f"{sym or '?'}:{fam}: no canonical session "
                                 + (session_date.isoformat() if session_date else "?"))
            else:
                p0 = s["closes"][idx]
                if p0 is None or not isinstance(p0, (int, float)) or float(p0) <= 0:
                    omissions.append(f"{sym}:{fam}: non-positive P0")
                else:
                    rec["p0"] = round(float(p0), 2)
                    fwd = forward_outcomes(s["closes"], s["highs"], s["lows"], idx)
                    if not fwd:
                        omissions.append(f"{sym}:{fam}: forward window unavailable")
                    rec["fwd"] = {str(k): v for k, v in fwd.items()}
            entries.append(rec)
    return entries, omissions


# ----------------------------------------------------------------- reconstruction (snapshot path)
SNAPSHOT_DIR = ROOT / "history" / "snapshots"
# fields the published payload carries that a snapshot does NOT store
SNAPSHOT_ABSENT_FIELDS = ("wideBase", "ladder", "confidence", "hazards", "clRange", "cap",
                          "stage/lc", "theme stateToken (themes/industryThemes)")
RECON_APPROX = {
    "confidence_not_stored": "confidence is not stored in the snapshot; the app.js pool pre-sort "
                             "(confidence desc) is approximated by snapshot row order - rank order can "
                             "differ from the live UI where rank scores tie",
    "theme_weight_unavailable": "no payload themes/industryThemes exist for this session; getRankScore "
                                "themeWeight = 1.0 (the published app.js uses ACCEL 1.2 / PERSIST 1.0 / "
                                "FADE 0.8 / DETER 0.6 from the day's own theme tables)",
    "wideBase_recomputed": "wideBase recomputed from the STORED base box (G1: (base_hi - base_lo)/close*100 "
                           "> 2.5*adr20); the live flag used the detector's pre-store box, so this "
                           "over-flags - see validation.by_variant",
    "wideBase_gate_disabled": "wideBase gate not applied (variant B): the flag is not reproducible from "
                              "snapshot fields - see validation.by_variant and notes",
    "ladder_recomputed": "ladder recomputed from the canonical store with the G6 rule (changes >= 4.5% "
                         "with shrinking in-lock volume)",
    "ladder_unavailable": "no canonical session for this symbol on the snapshot day; ladder treated as 0",
    "hazards_not_stored": "hazards/clRange/cap are not stored in the snapshot, so the live-ui gate "
                          "diagnostic is not computed for reconstructed days",
}
# the two measurable reconstruction variants: (name, apply the stored-box wideBase gate?)
VARIANTS = (("stored_box_wb_gate", True), ("ladder_only", False))
VARIANT_GATES = dict(VARIANTS)


def _fv(v):
    """float or None, NaN-safe (snapshot parquet columns carry NaN)."""
    if v is None or isinstance(v, bool):
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def ladder_from_store(changes, volumes, i: int) -> int:
    """G6 circuit-ladder length exactly as build_theme_matrix.py computes it: consecutive
    in-lock up-sessions (change >= 4.5%) whose volume keeps shrinking by > 5%."""
    n = 0
    if not changes or not volumes or i < 0 or i >= len(changes) or i >= len(volumes):
        return 0
    for k in range(1, min(8, i + 1) + 1):
        chg, vol = changes[i - k + 1], volumes[i - k + 1]
        if chg is None or chg < 4.5:
            break
        if k >= 2 and vol < volumes[i - k + 2] * 0.95:
            break
        n = k
    return n


def wide_base_from_stored_box(base_hi, base_lo, adr20, close) -> bool:
    """The builder's wideBase predicate applied to the STORED base box. NOTE: the live
    payload flag was built from the detector's pre-store box (build_theme_matrix.py line
    ~2517 uses the local base_hi/base_lo, while the row exposes the base-store pivot /
    base_low override), so this recompute is stricter than the shipped flag; the
    measured size of that gap is reported in validation.by_variant."""
    bhi, blo, adr, c = _fv(base_hi), _fv(base_lo), _fv(adr20), _fv(close)
    if not bhi or not blo or not adr or adr <= 0 or not c:
        return False
    return ((bhi - blo) / c * 100.0) > 2.5 * adr


def snapshot_frame_to_rows(df, session: str, data_by_sym: dict, pos_by_sym: dict,
                           wide_base_gate: bool = True, extra_approx=None) -> tuple[list, dict]:
    """Snapshot parquet frame -> payload-shaped row dicts + approximation counts."""
    day = dt.date.fromisoformat(session) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(session)) else None
    rows, approx = [], {}
    for r in df.itertuples():
        sym = str(r.symbol).strip().upper()
        setups = list(r.setups) if r.setups is not None else []
        s = data_by_sym.get(sym)
        i = pos_by_sym.get(sym, {}).get(day) if s else None
        lad = None
        if s is not None and i is not None:
            lad = ladder_from_store(s["changes"], s["volumes"], i)
        px, adr = _fv(r.px), _fv(r.adr20)
        bhi, blo = _fv(r.base_hi), _fv(r.base_lo)
        wb = wide_base_from_stored_box(bhi, blo, adr, px) if wide_base_gate else False
        rows.append({
            "s": sym, "setups": setups, "ladder": lad, "wideBase": wb,
            "confidence": None, "rs63Pctile": _fv(r.rs63_pctile), "rs63": _fv(r.rs63_pp),
            "rvol20": _fv(r.rvol20), "sub": r.sub_industry, "ind": r.industry, "px": px,
            "baseHi": bhi, "baseLo": blo, "adr20": adr, "atrp20": _fv(r.atrp20),
            "adtvCr": _fv(r.adtv_cr), "hist": r.hist_sessions,
        })
        if (s is None or i is None) and setups:
            approx["ladder_unavailable"] = approx.get("ladder_unavailable", 0) + 1
    if extra_approx:
        approx.update(extra_approx)
    return rows, approx


def read_snapshot_frame(session: str):
    import pandas as pd
    path = SNAPSHOT_DIR / f"{session}.parquet"
    if not path.exists():
        return None, path
    return pd.read_parquet(path), path


def snapshot_membership(session: str, frame, data_by_sym: dict, pos_by_sym: dict,
                        wide_base_gate: bool = True) -> dict:
    """One snapshot session -> membership + outcomes, through the SAME functions the
    published path uses (base_pool / family_entries / entries_for_families). Shared by the
    v1 reconstruction pass and the full-history pass so the two cannot diverge."""
    rows, approx = snapshot_frame_to_rows(frame, session, data_by_sym, pos_by_sym,
                                          wide_base_gate=wide_base_gate)
    pool = base_pool(rows)
    fams = family_entries(pool, {}, {})
    day = dt.date.fromisoformat(session)
    entries, omissions = entries_for_families(fams, data_by_sym, pos_by_sym, day)
    return {"rows": rows, "fams": fams, "entries": entries, "omissions": omissions,
            "approx": approx, "frame_rows": len(frame), "pool": len(pool),
            "non_empty_setups": sum(1 for r in rows if r["setups"])}


def diff_entry_sets(html_entries: list, recon_entries: list) -> dict:
    """Per-family matched / missing / extra + match rate of a reconstructed set against
    the published one (matched / published count)."""
    out = {}
    tot_pub = tot_match = tot_missing = tot_extra = 0
    for fam in FAMILIES:
        a = {e["s"] for e in html_entries if e["fam"] == fam}
        b = {e["s"] for e in recon_entries if e["fam"] == fam}
        m = len(a & b)
        missing, extra = sorted(a - b), sorted(b - a)
        out[fam] = {"published": len(a), "reconstructed": len(b), "matched": m,
                    "missing": len(missing), "extra": len(extra),
                    "match_rate": round(m / len(a), 4) if a else None,
                    "missing_sample": missing[:10], "extra_sample": extra[:10]}
        tot_pub += len(a)
        tot_match += m
        tot_missing += len(missing)
        tot_extra += len(extra)
    out["overall"] = {"published": tot_pub, "matched": tot_match, "missing": tot_missing,
                      "extra": tot_extra,
                      "match_rate": round(tot_match / tot_pub, 4) if tot_pub else None}
    return out


def field_fidelity(session: str, html_rows: list, snap_rows: list) -> dict:
    """Direct recompute-fidelity measures on a day that has BOTH an artifact and a snapshot:
    setups set equality, and wideBase/ladder agreement where the payload carries them."""
    hmap = {r["s"]: r for r in html_rows if r.get("s")}
    smap = {r["s"]: r for r in snap_rows if r.get("s")}
    common = sorted(set(hmap) & set(smap))
    out = {"common_symbols": len(common)}
    if not common:
        return out
    su = sum(1 for s in common if set(smap[s]["setups"]) == set(hmap[s]["setups"]))
    out["setups_set_equal"] = {"agree": su, "of": len(common), "rate": round(su / len(common), 4)}
    wb = [(bool(hmap[s].get("wideBase")), bool(smap[s]["wideBase"])) for s in common
          if hmap[s].get("wideBase") is not None]
    if wb:
        agree = sum(1 for a, b in wb if a == b)
        out["wideBase"] = {"agree": agree, "of": len(wb), "rate": round(agree / len(wb), 4),
                           "published_true": sum(1 for a, _ in wb if a),
                           "recomputed_true": sum(1 for _, b in wb if b),
                           "over_flagged": sum(1 for a, b in wb if b and not a),
                           "missed": sum(1 for a, b in wb if a and not b)}
    ld = [(hmap[s].get("ladder"), smap[s]["ladder"]) for s in common if hmap[s].get("ladder") is not None]
    if ld:
        agree = sum(1 for a, b in ld if a == b)
        out["ladder"] = {"agree": agree, "of": len(ld), "rate": round(agree / len(ld), 4)}
    return out


# ----------------------------------------------------------------- full history (all sessions)
def snapshot_sessions() -> list:
    """Every history/snapshots/<d>.parquet session, oldest -> newest: [(date, path)]."""
    out = []
    for path in sorted(SNAPSHOT_DIR.glob("*.parquet")):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", path.stem):
            continue
        out.append((dt.date.fromisoformat(path.stem), path))
    out.sort(key=lambda t: t[0])
    return out


def history_dates(published, from_date=None, to_date=None, limit=None, sessions=None) -> tuple:
    """Sessions the history block covers: every snapshot session that has no published
    artifact (those come from the HTML path), narrowed by the date range and capped to the
    NEWEST `limit`. Published days are ALWAYS carried, whatever the filter says."""
    sessions = snapshot_sessions() if sessions is None else sessions
    all_dates = [d for d, _ in sessions]
    pub = set()
    for value in published:
        try:
            parsed = dt.date.fromisoformat(str(value))
        except (TypeError, ValueError):
            continue
        if parsed.isoformat() == str(value):
            pub.add(parsed)
    keep = [d for d in all_dates if d not in pub]
    if from_date is not None:
        keep = [d for d in keep if d >= from_date]
    if to_date is not None:
        keep = [d for d in keep if d <= to_date]
    if limit is not None:
        keep = keep[-limit:] if limit > 0 else []
    # Published artifacts are independent sources; always carry their dates even
    # when no snapshot parquet exists for that session.
    dates = sorted(set(keep) | pub)
    filt = {
        "from_date": from_date.isoformat() if from_date else None,
        "to_date": to_date.isoformat() if to_date else None,
        "limit": limit,
        "non_published_sessions_available": sum(1 for d in all_dates if d not in pub),
        "non_published_sessions_selected": len(keep),
        "note": "filters narrow the NON-published days only; published days are always carried",
    }
    return dates, filt


def compact_entry(entry: dict) -> list:
    """v1 entry object -> one ARRAY_ENTRY_COLS row. Same values, key names factored out;
    `open` is implied by elapsed (a cell is open iff elapsed < h)."""
    fwd = entry.get("fwd") or {}
    cells = {h: (fwd.get(str(h)) or {}) for h in HORIZONS}
    row = [entry.get("s"), FAMILY_INDEX.get(entry.get("fam")), entry.get("rank"), entry.get("p0")]
    for h in HORIZONS:
        row.append(cells[h].get("mv"))
    for h in HORIZONS:
        row.append(cells[h].get("mfe"))
    for h in HORIZONS:
        row.append(cells[h].get("mae"))
    for h in HORIZONS:
        row.append(cells[h].get("elapsed"))
    return row


def build_history(dates, days_out_by_date, source_files_by_date, recon_by_date,
                  data_by_sym, pos_by_sym, chosen_variant, chosen_gate, verbose=True,
                  frame_loader=None) -> dict:
    """The full-history block: EVERY session the repo has a state record for, oldest ->
    newest, one tier label per day.

      published              the v1 day object + its source_files metadata, entries VERBATIM
                             from the HTML path (never recomputed from the snapshot)
      reconstructed-validated the v1 reconstructed day document + its tier
      snapshot               the remaining history/snapshots/*.parquet sessions through the
                             same membership + outcome functions, entries in array form

    Per-day `aggregates` reuse build_aggregates (the SAME statistic as the top level, run
    over one day) - no new metric is introduced."""
    days, counts, entries_by_tier = [], {t: 0 for t in TIERS}, {t: 0 for t in TIERS}
    fams_by_tier = {t: {f: 0 for f in FAMILIES} for t in TIERS}
    zero_entry_days = []
    obj_entries = {}          # day -> the OBJECT entries (aggregates need fam, not the array rows)
    for d in dates:
        key = d.isoformat()
        if key in days_out_by_date:                       # published: v1 record, verbatim
            day = days_out_by_date[key]
            entries = day["entries"]
            doc = dict(source_files_by_date.get(key) or {})
            doc.update({"d": key, "tier": TIER_PUBLISHED, "source": "published-html",
                        "entry_format": ENTRY_FORMAT_V1, "variant": None,
                        "entries": entries, "omissions": day["omissions"]})
        elif key in recon_by_date:                        # the validated reconstruction
            doc = dict(recon_by_date[key])
            doc["tier"] = TIER_RECON_VALIDATED
            doc["entry_format"] = ENTRY_FORMAT_V1
            entries = doc.get("entries") or []
        else:                                             # bulk snapshot day
            frame, path = (frame_loader or read_snapshot_frame)(key)
            if frame is None:
                continue
            got = snapshot_membership(key, frame, data_by_sym, pos_by_sym,
                                      wide_base_gate=chosen_gate)
            entries = got["entries"]
            approx_keys = ["confidence_not_stored", "theme_weight_unavailable",
                           "wideBase_recomputed" if chosen_gate else "wideBase_gate_disabled",
                           "ladder_recomputed"]
            doc = {
                "d": key,
                "tier": TIER_SNAPSHOT,
                "source": "snapshot-reconstructed",
                "entry_format": ENTRY_FORMAT_ARRAY,
                "variant": chosen_variant,
                "snapshot_file": str(path).replace(str(ROOT), "").replace("\\", "/").lstrip("/"),
                "rows": got["frame_rows"],
                "non_empty_setups": got["non_empty_setups"],
                "pool": got["pool"],
                "n_entries": len(entries),
                "families": {f: len(got["fams"][f]) for f in FAMILIES},
                "omissions": len(got["omissions"]),
                "approx_counts": got["approx"],
                "approximations": approx_keys,
                "entries": [compact_entry(e) for e in entries],
            }
        if "aggregates" not in doc:
            doc["aggregates"] = build_aggregates([{"d": key, "entries": entries}])
        obj_entries[key] = entries
        tier = doc["tier"]
        counts[tier] += 1
        entries_by_tier[tier] += len(entries)
        for f in FAMILIES:
            fams_by_tier[tier][f] += len([e for e in entries if e.get("fam") == f])
        if not entries:
            zero_entry_days.append(key)
        days.append(doc)
        if verbose:
            print(f"[track-record] history {key} [{tier}] entries={len(entries)} "
                  f"pool={doc.get('pool')} format={doc['entry_format']}")
    days.sort(key=lambda x: x["d"])
    tier_of = {x["d"]: x["tier"] for x in days}
    by_tier = {t: [{"d": k, "entries": v} for k, v in obj_entries.items() if tier_of[k] == t]
               for t in TIERS}
    return {
        "entry_cols": list(ARRAY_ENTRY_COLS),
        "entry_formats": {
            ENTRY_FORMAT_V1: "v1 entry objects (s, fam, conf, rank, p0, fwd{h:{mv,mfe,mae,open,elapsed}})",
            ENTRY_FORMAT_ARRAY: "array rows laid out by entry_cols; open iff elapsed < h",
        },
        "days": days,
        "counts": {
            "days": len(days),
            "entries": sum(entries_by_tier.values()),
            "by_tier": counts,
            "entries_by_tier": entries_by_tier,
            "families_by_tier": fams_by_tier,
            "zero_entry_days": zero_entry_days,
        },
        "aggregates_by_tier": {t: build_aggregates(by_tier[t]) for t in TIERS},
        "approximations": {k: RECON_APPROX[k] for k in
                           ("confidence_not_stored", "theme_weight_unavailable",
                            "wideBase_recomputed", "wideBase_gate_disabled",
                            "ladder_recomputed", "ladder_unavailable", "hazards_not_stored")},
        "notes": [
            "history.days carries EVERY session with a state record: the published days (v1 entry "
            "objects, verbatim from the HTML path) + the reconstructed-validated day + every "
            "history/snapshots/*.parquet session not covered by an artifact (compact array entries).",
            "Tiers never blend: published days are never recomputed from snapshots; snapshot days "
            "carry the variant the validation chose (see reconstruction_validation.chosen_variant) "
            "and their own per-day approximations list (text in history.approximations).",
            "A day with zero entries is a real measurement, not a gap: the early snapshot sessions "
            "(see counts.zero_entry_days) carry no setups in the stored row state, so the base pool "
            "is empty - the tool would have printed an empty shortlist.",
            "Aggregates: top-level `aggregates` stays the published slice (v1 semantics); "
            "history.aggregates_by_tier runs the same build_aggregates over each tier's days; each "
            "day carries its own per-day aggregates. Open cells are never zero-filled.",
        ],
    }


def v1_view(doc: dict) -> dict:
    """The schema-1 document carried inside the full document (published slice +
    reconstruction). Key order matches design/data/track_record.json."""
    out = {k: doc.get(k) for k in V1_KEYS}
    out["schema"] = 1
    return out


def dumps_full_document(doc: dict) -> str:
    """Serialize the full document: structure indented (readable), the bulk ARRAY-format
    entry blocks written one row per line with compact separators - 111k rows x 28 numbers
    would otherwise spend ~26 MB on indentation alone. Deterministic (sorted keys, stable
    row order). The caller MUST verify the splice by parsing the text back."""
    hist = doc.get("history") or {}
    days = hist.get("days") or []
    stub_days, blocks = [], {}
    for day in days:
        rows = day.get("entries")
        if day.get("entry_format") == ENTRY_FORMAT_ARRAY and rows:
            token = f"@@TRACK_ENTRIES::{day['d']}@@"
            stub_days.append({**day, "entries": token})
            blocks[token] = rows
        else:
            stub_days.append(day)
    if not blocks:
        return json.dumps(doc, indent=1, sort_keys=True)
    stub_doc = dict(doc)
    stub_doc["history"] = {**hist, "days": stub_days}
    text = json.dumps(stub_doc, indent=1, sort_keys=True)
    for token, rows in blocks.items():
        needle = json.dumps(token)
        idx = text.index(needle)
        line_start = text.rfind("\n", 0, idx) + 1
        lead = text[line_start:idx]
        pad = " " * (len(lead) - len(lead.lstrip()) + 1)
        body = ",\n".join(pad + json.dumps(r, separators=(",", ":")) for r in rows)
        text = text[:idx] + "[\n" + body + "\n" + pad[:-1] + "]" + text[idx + len(needle):]
    return text


# ----------------------------------------------------------------- comparison (v1 -> full)
def _subset_diff(old, new, path: str = "") -> tuple:
    """Every path present in `old` must exist in `new` with an equal value. Returns
    (mismatches, added_paths) - added fields are reported separately, never as mismatches."""
    mism, added = [], []
    if isinstance(old, dict):
        if not isinstance(new, dict):
            return [f"{path}: type {type(old).__name__} -> {type(new).__name__}"], []
        for k in old:
            if k not in new:
                mism.append(f"{path}.{k}: MISSING in the new document")
            else:
                m, a = _subset_diff(old[k], new[k], f"{path}.{k}")
                mism.extend(m)
                added.extend(a)
        added.extend(f"{path}.{k}" for k in new if k not in old)
        return mism, added
    if isinstance(old, list):
        if not isinstance(new, list):
            return [f"{path}: type list -> {type(new).__name__}"], []
        if len(old) != len(new):
            mism.append(f"{path}: length {len(old)} -> {len(new)}")
            return mism, added
        for i, (a_, b_) in enumerate(zip(old, new)):
            m, a = _subset_diff(a_, b_, f"{path}[{i}]")
            mism.extend(m)
            added.extend(a)
        return mism, added
    if old != new:
        mism.append(f"{path}: {old!r} -> {new!r}")
    return mism, added


def _by_date(seq, key="d"):
    return {x[key]: x for x in (seq or []) if isinstance(x, dict) and x.get(key)}


def compare_published_days(v1_doc: dict, full_doc: dict, verbose=True) -> dict:
    """Per-day, per-field comparison of the PUBLISHED days the v1 file carries against the
    full-history document, plus the carried top-level blocks and the reconstructed day.

    Compares, for every published day: (a) v1 days[i], (b) v1 source_files[i], (c) the same
    day inside full history.days. Then the carried blocks (aggregates, gaps, source_files,
    reconstructed_days, reconstruction_validation, notes, horizons, session_end) and the
    reconstructed day in both places. `schema` and `generated_at` are declared metadata
    deltas, reported but never counted as mismatches."""
    mism, added = [], []
    pub_dates = [d["d"] for d in v1_doc.get("days") or []]
    new_days = _by_date(full_doc.get("days"))
    new_sf = _by_date(full_doc.get("source_files"))
    v1_sf = _by_date(v1_doc.get("source_files"))
    hist_days = _by_date((full_doc.get("history") or {}).get("days"))
    per_day = {}
    for day in v1_doc.get("days") or []:
        d = day["d"]
        row = {}
        for label, target in (("days", new_days.get(d)), ("source_files", new_sf.get(d)),
                              ("history.days", hist_days.get(d))):
            if target is None:
                row[label] = {"mismatches": [f"{label}: day {d} not present in the new document"], "added": []}
                continue
            old = v1_sf.get(d) if label == "source_files" else day
            m, a = _subset_diff(old, target, f"{label}[{d}]")
            row[label] = {"mismatches": m, "added": a}
        per_day[d] = row
        for r in row.values():
            mism.extend(r["mismatches"])
            added.extend(r["added"])
    blocks = {}
    for key in ("horizons", "session_end", "gaps", "aggregates", "source_files",
                "reconstructed_days", "reconstruction_validation", "notes"):
        m, a = _subset_diff(v1_doc.get(key), full_doc.get(key), key)
        blocks[key] = {"mismatches": m, "added": a}
        mism.extend(m)
        added.extend(a)
    # the reconstructed day, in both places
    recon_blocks = {}
    for label, target in (("reconstructed_days", _by_date(full_doc.get("reconstructed_days"))),
                          ("history.days", hist_days)):
        m, a = [], []
        for rd in v1_doc.get("reconstructed_days") or []:
            t = target.get(rd["d"])
            if t is None:
                m.append(f"{label}: reconstructed day {rd['d']} not present in the new document")
                continue
            mm, aa = _subset_diff(rd, t, f"{label}[{rd['d']}]")
            m.extend(mm)
            a.extend(aa)
        recon_blocks[label] = {"mismatches": m, "added": a}
        mism.extend(m)
        added.extend(a)
    metadata = [f"schema: {v1_doc.get('schema')} -> {full_doc.get('schema')} (declared)",
                f"generated_at: {v1_doc.get('generated_at')} -> {full_doc.get('generated_at')} (declared)"]
    report = {"mismatches": mism, "added": added, "published_days": pub_dates,
              "per_day": per_day, "blocks": blocks, "reconstructed": recon_blocks,
              "declared_metadata_deltas": metadata}
    if verbose:
        print(f"[track-record] COMPARE v1 -> full | published days: {', '.join(pub_dates) or 'none'}")
        for d, row in per_day.items():
            n = sum(len(r["mismatches"]) for r in row.values())
            print(f"[track-record]   day {d}: mismatches days[]={len(row['days']['mismatches'])} "
                  f"source_files[]={len(row['source_files']['mismatches'])} "
                  f"history.days[]={len(row['history.days']['mismatches'])}  (total {n})")
        for k, v in blocks.items():
            print(f"[track-record]   block {k}: mismatches={len(v['mismatches'])} added={len(v['added'])}")
        for k, v in recon_blocks.items():
            print(f"[track-record]   reconstructed via {k}: mismatches={len(v['mismatches'])}")
        for line in metadata:
            print(f"[track-record]   metadata delta (declared): {line}")
        print(f"[track-record] COMPARE TOTAL MISMATCHES: {len(mism)} | added fields (informational): {len(added)}")
        for line in mism[:20]:
            print(f"[track-record]   MISMATCH {line}")
    return report


# ------------------------------------------------- T2 packaging (schema 3, gz+base64 blob)
# payload.trackRecordGz: the full-history document packaged for the page payload, NEXT TO
# the untouched v1 payload.trackRecord. Mirrors the candle store's base64(gzip(bytes)) with
# ONE difference that matters here: the gzip header mtime is pinned to 0, so two runs over
# the same inputs produce the same blob bytes (the candle buffer is not mtime-pinned).
#
# The trim is a PRESENTATION trim, never a measurement edit: every kept number is the stored
# value, copied. The published + reconstructed-validated days are not trimmed at all - they
# are the regression gate (compare_packed_published).
PACK_SCHEMA = 3
PACK_GZ_BUDGET = 1_200_000          # plan T2 size budget, gz bytes (see PACK_FLOOR_NOTE)
PACK_GZ_LEVEL = 6
PACK_ENTRY_COLS = ("s", "k", "p0", "r1", "r3", "r5", "r10", "r21", "r63", "mfe", "mae", "on", "ba")
PACK_ENTRY_FORMAT = "array-v3-trim"
PACK_BASIS_GAP_PCT = 35.0           # >35% single-session move inside the measured window
PACK_BASIS_WINDOW = 63
PACK_SNAPSHOT_DAY_KEYS = ("d", "tier", "source", "entry_format", "variant", "snapshot_file",
                          "rows", "non_empty_setups", "pool", "n_entries", "families",
                          "omissions", "approximations", "approx_counts", "aggregates")
# Measured 2026-09-22 on the 130-day document (sha fd94d2d6...): the 1.2 MB budget is NOT
# reachable without either touching the published bytes or destroying measured precision.
# gzip is already at the entropy floor of the stored numbers (per-column gz sums to 2.48 MB
# for the 111,409 snapshot entries alone; column-major layout saves ~4%, the global symbol
# table ~10%). The measured ladder: raw file 5,519,968 -> 5,366,938 (per-day aggregates
# dropped) -> 3,159,894 (28 -> 13 columns) -> 2,855,776 (symbol table + packer metadata, the
# shipped floor). Gutting fidelity to 1%-granularity numbers (2dp returns, mfe/mae dropped,
# per-day aggregates dropped) still measures 1,498,481 = 1.25x the budget. So the blob ships
# at the full-precision floor and the budget stays OPEN with its number printed.
PACK_FLOOR_NOTE = (
    "SIZE BUDGET (plan T2, <=1.2 MB gz) IS NOT MET at stored precision: measured 2026-09-22, "
    "the 111,409 snapshot entries are ~2.5 MB of gzip entropy on their own (per-column gz sums "
    "to 2.48 MB), plus ~0.1 MB of published/reconstructed v1 entries and aggregates. Even "
    "gutting fidelity to 1%-granularity numbers - every return rounded to 2dp, mfe/mae dropped, "
    "per-day aggregates dropped - measures 1,498,481 gz bytes, still 1.25x the budget. The blob "
    "therefore ships at the full-precision floor; the budget stays OPEN with its number printed, "
    "never silently traded for byte-identical published days."
)
PACK_NOTES = (
    "Schema 3 = the full-history document packaged for payload.trackRecordGz: gzip+base64 of "
    "this object, mtime pinned to 0 (deterministic), embedded NEXT TO the untouched v1 "
    "trackRecord (which still carries the published slice).",
    "days[]: the published and reconstructed-validated days are the v1 day objects VERBATIM "
    "(their entry objects included) - the regression gate is that decoding this blob "
    "reproduces design/data/track_record.json's published numbers exactly.",
    "days[].entry_format 'array-v3-trim': rows laid out by entry_cols. s = an index into the "
    "top-level `symbols` table; k = family (0 EP, 1 IPO, 2 PULLBACK, 3 SQUEEZE); p0 = close on "
    "the shortlist session; r{h} = mv at horizon h (fraction of p0, 4dp); mfe/mae = the "
    "widest-window extreme (max of the per-horizon mfe / min of the per-horizon mae, fraction "
    "of p0); on = sessions available after the day (the stored elapsed at the widest horizon, "
    "min(63, n)); ba = basis alert.",
    "OPEN CELLS ARE NEVER ZERO-FILLED: a cell at horizon h is OPEN iff on < h (the v1 rule - "
    "elapsed == h exactly when the window closed), and an open cell carries its to-date value. "
    "rank/conf and the per-horizon mfe/mae/elapsed flags are dropped because they are "
    "derivable or constant (conf is null in every stored entry) - nothing is recomputed.",
    "ba = 1 iff one single-session |change| above 35% sits inside the window the entry's "
    "outcomes were measured over (the symbol's own sessions d+1 .. d+on). Corporate-action "
    "suspicion: FLAGGED, never adjusted - a flagged row keeps its measured numbers.",
    "aggregates_by_tier is the full document's block, copied; each snapshot day keeps its own "
    "per-day aggregates. The v1 top-level blocks (aggregates/gaps/source_files/"
    "reconstruction_validation/horizons/session_end) are NOT duplicated here - the page "
    "payload already carries them in the untouched v1 trackRecord.",
    PACK_FLOOR_NOTE,
)


def pack_symbol_table(days) -> list:
    """Global sorted symbol table for the trimmed snapshot rows. Published/reconstructed days
    keep their v1 string entries verbatim, so their symbols are not in here."""
    syms = set()
    for day in days:
        if day.get("entry_format") == ENTRY_FORMAT_ARRAY:
            for r in day.get("entries") or []:
                if r and r[0]:
                    syms.add(r[0])
    return sorted(syms)


def basis_alert(changes, i0, on, window=PACK_BASIS_WINDOW, gap_pct=PACK_BASIS_GAP_PCT) -> int:
    """1 iff one single-session |change| above `gap_pct` sits inside the window the entry's
    outcomes were measured over: the symbol's own sessions i0+1 .. i0+min(on, window).

    `on` is the row's stored elapsed (sessions available when the day was measured), so the
    flag describes EXACTLY the window r63/mfe/mae were computed on - a later store extension
    cannot widen it. `changes` are the canonical store's per-session percent changes (2dp).
    Pure function: fixtures feed a synthetic change series. Never an adjustment."""
    if i0 is None or not changes:
        return 0
    try:
        i0 = int(i0)
        n = min(int(on), window) if on is not None else window
    except (TypeError, ValueError):
        return 0
    if i0 < 0 or n <= 0:
        return 0
    for c in changes[i0 + 1:i0 + 1 + n]:
        if isinstance(c, (int, float)) and not isinstance(c, bool) and abs(float(c)) > gap_pct:
            return 1
    return 0


def pack_entry_row(row, sym_index, changes=None, i0=None) -> list:
    """One array-v2 row -> one PACK_ENTRY_COLS row. Values are COPIED, never recomputed:
    r{h} = the stored mv; mfe/mae = max(mfe_h) / min(mae_h) over the horizons, which is the
    widest observable window (mfe is monotone in h, and every open cell carries its to-date
    value, so the widest horizon holds the extreme); on = the stored elapsed at the widest
    horizon; ba = the basis alert over that same window."""
    n = len(HORIZONS)
    mv = list(row[4:4 + n])
    mfe = [v for v in row[4 + n:4 + 2 * n] if v is not None]
    mae = [v for v in row[4 + 2 * n:4 + 3 * n] if v is not None]
    on = row[4 + 3 * n + n - 1] if len(row) >= 4 + 4 * n else None
    return [sym_index.get(row[0], row[0]), row[1], row[3], *mv,
            max(mfe) if mfe else None, min(mae) if mae else None, on,
            basis_alert(changes, i0, on)]


def pack_store_index(needed_sessions: int = 253, verbose: bool = True):
    """(pos_by_sym, changes_by_sym) from the canonical store: the only input the trimmed rows
    need beyond the full-history document (the basis flag's window)."""
    _dates, data_by_sym = load_canonical_data(needed_sessions=needed_sessions)
    pos_by_sym = series_index(data_by_sym)
    changes_by_sym = {s: (d.get("changes") or []) for s, d in data_by_sym.items()}
    if verbose:
        print(f"[track-record] pack: store loaded for the basis flag "
              f"({len(changes_by_sym)} symbols, {needed_sessions} sessions requested)")
    return pos_by_sym, changes_by_sym


def pack_document(full_doc: dict, pos_by_sym=None, changes_by_sym=None,
                  verbose: bool = True) -> dict:
    """The trimmed schema-3 document that gets gzipped+base64'd.

    published / reconstructed-validated days -> verbatim (the regression gate).
    snapshot days -> metadata + per-day aggregates kept, entries in PACK_ENTRY_COLS form."""
    hist = full_doc.get("history") or {}
    days = hist.get("days") or []
    if not days:
        raise SystemExit("pack: the document carries no history.days - nothing to package")
    symbols = pack_symbol_table(days)
    sym_index = {s: i for i, s in enumerate(symbols)}
    out_days = []
    counts = {t: 0 for t in TIERS}
    entries_by_tier = {t: 0 for t in TIERS}
    flagged = unobserved = 0
    for day in days:
        tier = day.get("tier")
        counts[tier] = counts.get(tier, 0) + 1
        entries = day.get("entries") or []
        entries_by_tier[tier] = entries_by_tier.get(tier, 0) + len(entries)
        if day.get("entry_format") == ENTRY_FORMAT_ARRAY:
            key = day.get("d")
            day_date = dt.date.fromisoformat(key) if key else None
            rows = []
            for r in entries:
                sym = r[0]
                i0 = (pos_by_sym or {}).get(sym, {}).get(day_date)
                if i0 is None:
                    unobserved += 1
                packed = pack_entry_row(r, sym_index, (changes_by_sym or {}).get(sym), i0)
                flagged += packed[-1] or 0
                rows.append(packed)
            doc = {k: day[k] for k in PACK_SNAPSHOT_DAY_KEYS if k in day}
            doc["entry_format"] = PACK_ENTRY_FORMAT
            doc["entries"] = rows
        else:
            doc = day                     # v1 objects, verbatim - never re-serialized
        out_days.append(doc)
    out_days.sort(key=lambda x: x["d"])
    packed = {
        "schema": PACK_SCHEMA,
        "generated_at": full_doc.get("generated_at"),
        "session_end": full_doc.get("session_end"),
        "tiers": counts,
        "entry_cols": list(PACK_ENTRY_COLS),
        "entry_formats": {
            ENTRY_FORMAT_V1: "v1 entry objects (s, fam, conf, rank, p0, fwd{h:{mv,mfe,mae,open,elapsed}}) - verbatim",
            PACK_ENTRY_FORMAT: "array rows laid out by entry_cols; open iff on < h",
        },
        "symbols": symbols,
        "days": out_days,
        "aggregates_by_tier": hist.get("aggregates_by_tier") or {},
        "counts": {
            "days": len(out_days),
            "by_tier": counts,
            "entries_by_tier": entries_by_tier,
            "entries": sum(entries_by_tier.values()),
            "snapshot_rows_trimmed": entries_by_tier.get(TIER_SNAPSHOT, 0),
            "basis_flagged_rows": flagged,
            "basis_unobserved_rows": unobserved,
            "symbols": len(symbols),
        },
        "notes": list(PACK_NOTES),
    }
    if verbose:
        print(f"[track-record] pack: trimmed document days={len(out_days)} "
              f"symbols={len(symbols)} snapshot_rows={entries_by_tier.get(TIER_SNAPSHOT, 0)} "
              f"basis_flagged={flagged} basis_unobserved={unobserved}")
    return packed


def pack_blob(doc: dict) -> tuple:
    """(base64_text, gz_bytes, raw_bytes). Deterministic: sorted keys, compact separators,
    gzip header mtime pinned to 0 (two runs -> identical bytes)."""
    raw = json.dumps(doc, separators=(",", ":"), sort_keys=True).encode("utf-8")
    gz = gzip.compress(raw, PACK_GZ_LEVEL, mtime=0)
    return base64.b64encode(gz).decode("ascii"), gz, raw


def decode_pack(blob_text: str) -> dict:
    """base64 -> gunzip -> parsed schema-3 document. The ONLY reader of the blob format."""
    return json.loads(gzip.decompress(base64.b64decode(blob_text)).decode("utf-8"))


def load_maybe_packed(path: Path) -> dict:
    """Parse a track-record json file; a packed wrapper ({"blob": <base64>}) is decoded back
    to the document it carries, so every comparison flag accepts packed and plain files."""
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(doc, dict) and isinstance(doc.get("blob"), str):
        return decode_pack(doc["blob"])
    return doc


def write_pack(full_doc: dict, out_path: Path, pos_by_sym=None, changes_by_sym=None,
               verbose: bool = True) -> dict:
    """Package `full_doc` and write the wrapper json (blob + its own evidence numbers).
    Returns the wrapper. Prints the receipt: gz_bytes, the budget verdict, the sha."""
    doc = pack_document(full_doc, pos_by_sym=pos_by_sym, changes_by_sym=changes_by_sym,
                        verbose=verbose)
    blob, gz, raw = pack_blob(doc)
    wrapper = {
        "schema": PACK_SCHEMA,
        "encoding": "gzip+base64",
        "generated_at": doc["generated_at"],
        "gz_bytes": len(gz),
        "raw_bytes": len(raw),
        "gz_sha256": hashlib.sha256(gz).hexdigest(),
        "raw_sha256": hashlib.sha256(raw).hexdigest(),
        "days": len(doc["days"]),
        "entries": doc["counts"]["entries"],
        "entry_cols": list(PACK_ENTRY_COLS),
        "budget_gz_bytes": PACK_GZ_BUDGET,
        "budget_met": len(gz) <= PACK_GZ_BUDGET,
        "budget_note": PACK_FLOOR_NOTE,
        "blob": blob,
    }
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(wrapper, indent=1, sort_keys=True)
    out_path.write_text(text, encoding="utf-8", newline="\n")
    c = doc["counts"]
    print(f"PACK OK: days={c['days']} published={c['by_tier'].get(TIER_PUBLISHED, 0)} "
          f"reconstructed-validated={c['by_tier'].get(TIER_RECON_VALIDATED, 0)} "
          f"snapshot={c['by_tier'].get(TIER_SNAPSHOT, 0)} entries={c['entries']} "
          f"gz_bytes={len(gz)} raw_bytes={len(raw)} b64_bytes={len(blob)} "
          f"budget={PACK_GZ_BUDGET} budget_met={wrapper['budget_met']} "
          f"gz_sha256={wrapper['gz_sha256'][:16]} file_bytes={len(text)}")
    if not wrapper["budget_met"]:
        print(f"[track-record] PACK WARN: gz_bytes {len(gz)} > budget {PACK_GZ_BUDGET} "
              f"({len(gz) / PACK_GZ_BUDGET:.2f}x) - {PACK_FLOOR_NOTE}")
    return wrapper


def compare_packed_published(v1_doc: dict, packed_doc: dict, full_doc: dict = None,
                             verbose: bool = True) -> dict:
    """THE T2 regression gate: the packed blob's published days (and the reconstructed day)
    against the v1 file. Two comparisons per day: (a) the day object field-by-field, (b) the
    entry block serialized canonically and byte-compared - the numbers must be IDENTICAL, not
    merely equivalent. With `full_doc`, the carried aggregates_by_tier is verified too."""
    packed_days = _by_date(packed_doc.get("days"))
    mism, added, per_day = [], [], {}
    for day in v1_doc.get("days") or []:
        d = day["d"]
        target = packed_days.get(d)
        if target is None:
            mism.append(f"days[{d}]: day not present in the packed document")
            per_day[d] = {"mismatches": [f"days[{d}]: missing"], "added": []}
            continue
        m, a = _subset_diff(day, target, f"days[{d}]")
        mism.extend(m)
        added.extend(a)
        per_day[d] = {"mismatches": m, "added": a}
    recon = {}
    for rd in v1_doc.get("reconstructed_days") or []:
        d = rd["d"]
        target = packed_days.get(d)
        if target is None:
            mism.append(f"reconstructed_days[{d}]: day not present in the packed document")
            recon[d] = {"mismatches": [f"reconstructed_days[{d}]: missing"]}
            continue
        m, a = _subset_diff(rd, target, f"reconstructed_days[{d}]")
        mism.extend(m)
        added.extend(a)
        recon[d] = {"mismatches": m, "added": a}
    blocks = {}
    if full_doc is not None:
        m, a = _subset_diff((full_doc.get("history") or {}).get("aggregates_by_tier"),
                            packed_doc.get("aggregates_by_tier"), "aggregates_by_tier")
        blocks["aggregates_by_tier"] = {"mismatches": m, "added": a}
        mism.extend(m)
        added.extend(a)
    entry_bytes = {}
    for day in list(v1_doc.get("days") or []) + list(v1_doc.get("reconstructed_days") or []):
        d = day["d"]
        target = packed_days.get(d)
        if target is None:
            continue
        a = json.dumps(day.get("entries"), sort_keys=True, separators=(",", ":"))
        b = json.dumps(target.get("entries"), sort_keys=True, separators=(",", ":"))
        entry_bytes[d] = {"equal": a == b, "v1_chars": len(a), "packed_chars": len(b)}
        if a != b:
            mism.append(f"days[{d}].entries: serialized entry bytes differ "
                        f"(v1 {len(a)} chars vs packed {len(b)} chars)")
    report = {"mismatches": mism, "added": added, "published_days": sorted(per_day),
              "per_day": per_day, "reconstructed": recon, "blocks": blocks,
              "entry_bytes": entry_bytes,
              "packed_schema": packed_doc.get("schema"),
              "packed_tiers": packed_doc.get("tiers")}
    if verbose:
        print(f"[track-record] COMPARE PACKED -> v1 | published days: "
              f"{', '.join(sorted(per_day)) or 'none'}")
        for d, row in per_day.items():
            print(f"[track-record]   day {d}: field mismatches={len(row['mismatches'])} "
                  f"added={len(row['added'])} entry_bytes_equal="
                  f"{entry_bytes.get(d, {}).get('equal')}")
        for d, row in recon.items():
            print(f"[track-record]   reconstructed {d}: field mismatches={len(row['mismatches'])} "
                  f"entry_bytes_equal={entry_bytes.get(d, {}).get('equal')}")
        for k, v in blocks.items():
            print(f"[track-record]   block {k}: mismatches={len(v['mismatches'])}")
        print(f"[track-record] COMPARE TOTAL MISMATCHES: {len(mism)} | "
              f"added fields (informational): {len(added)}")
        for line in mism[:20]:
            print(f"[track-record]   MISMATCH {line}")
    return report


# ----------------------------------------------------------------- main
_PUBLISHED_FILE_RE = re.compile(r"^market_map_(\d{4}-\d{2}-\d{2})\.html$")


def _published_file_session(path: Path) -> str | None:
    """Return a canonical session only for an exact dated publication filename."""
    match = _PUBLISHED_FILE_RE.fullmatch(Path(path).name)
    if not match:
        return None
    session = match.group(1)
    try:
        parsed = dt.date.fromisoformat(session)
    except ValueError:
        return None
    return session if parsed.isoformat() == session else None


def _published_payload_session(path: Path, payload: dict) -> str:
    """Reject guessed/fallback dates; filename and embedded publication date must agree."""
    file_session = _published_file_session(path)
    if file_session is None:
        raise ValueError("not an exact market_map_YYYY-MM-DD.html publication filename")
    payload_session = payload.get("session") if isinstance(payload, dict) else None
    if not isinstance(payload_session, str):
        raise ValueError("payload session is missing or not a string")
    try:
        parsed = dt.date.fromisoformat(payload_session)
    except ValueError as exc:
        raise ValueError(f"payload session is not a valid ISO date: {payload_session!r}") from exc
    if parsed.isoformat() != payload_session:
        raise ValueError(f"payload session is not canonical ISO date: {payload_session!r}")
    if payload_session != file_session:
        raise ValueError(f"filename session {file_session} disagrees with payload session {payload_session}")
    return payload_session


def _load_published_days(files: list[Path], payload_reader=read_payload):
    """Parse only filename/session-consistent artifacts; preserve real gaps and first duplicate."""
    days_raw = []
    seen_dates: dict[str, str] = {}
    dup_notes = []
    unsupported = []
    for path in files:
        try:
            payload = payload_reader(path)
            session = _published_payload_session(path, payload)
        except Exception as exc:  # unreadable/corrupt/mismatched artifact: report, never invent
            unsupported.append(f"{path.name} ({exc})")
            continue
        cols = list((payload.get("rows") or {}).get("cols") or [])
        rows = payload_rows(payload)
        if session in seen_dates:
            dup_notes.append(f"{path.name} duplicate session {session} - kept {seen_dates[session]}")
            continue
        seen_dates[session] = path.name
        days_raw.append({"d": session, "file": path.name, "rows": rows, "cols": cols,
                         "payload": payload})
    days_raw.sort(key=lambda x: x["d"])
    return days_raw, dup_notes, unsupported


def published_files(root: Path) -> list[Path]:
    dated = []
    for path in root.glob("market_map_*.html"):
        if not path.is_file():
            continue
        session = _published_file_session(path)
        if session is not None:
            dated.append((session, path))
    return [path for _, path in sorted(dated, key=lambda item: (item[0], item[1].name))]


def build(root: Path = ROOT, needed_sessions: int = 253, verbose: bool = True,
          do_reconstruct: bool = True, do_history: bool = True,
          from_date=None, to_date=None, limit=None, generated_at=None,
          store_out: dict = None) -> dict:
    """Returns the schema-2 document: the schema-1 published slice (v1_view() of it is
    byte-compatible with design/data/track_record.json) plus the `history` block. With
    do_history=False the schema-1 document is returned unchanged.

    `store_out` (optional dict) receives {"pos_by_sym", "changes_by_sym"} from the ONE
    canonical-store load, so the T2 packer can compute the basis flag without loading the
    store a second time."""
    files = published_files(root)
    if not files:
        raise SystemExit(f"no market_map_*.html under {root}")

    # --- dated, filename/session-consistent published days; real gaps stay gaps
    days_raw, dup_notes, unsupported = _load_published_days(files)
    if not days_raw:
        raise SystemExit(f"no readable exact-session publications under {root}; "
                         f"rejected artifacts: {unsupported or 'none'}")

    # --- canonical store (single loader, no re-implementation)
    dates, data_by_sym = load_canonical_data(needed_sessions=needed_sessions)
    pos_by_sym = series_index(data_by_sym)
    if store_out is not None:                     # T2: the packer's basis-flag input
        store_out["pos_by_sym"] = pos_by_sym
        store_out["changes_by_sym"] = {s: (d.get("changes") or []) for s, d in data_by_sym.items()}
    store_end = dates[-1].isoformat() if dates else None

    # --- membership + outcomes
    days_out = []
    source_files = []
    totals = {f: 0 for f in FAMILIES}
    total_entries = 0
    omissions_total = 0
    for day in days_raw:
        d = day["d"]
        sub_tokens, ind_tokens = theme_token_maps(day["payload"])
        pool = base_pool(day["rows"])
        fams = family_entries(pool, sub_tokens, ind_tokens)
        missing = day_missing_fields(day["cols"], day["rows"])

        # diagnostic: rows the LIVE DEFAULT ui toggles would additionally hide
        gate_removed = {}
        for r in pool:
            why = ui_gate_exclusion(r)
            if why:
                gate_removed[why] = gate_removed.get(why, 0) + 1
        gate_total = sum(gate_removed.values())

        session_date = dt.date.fromisoformat(d) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) else None
        entries, omissions = entries_for_families(fams, data_by_sym, pos_by_sym, session_date)
        for fam in FAMILIES:
            totals[fam] += len(fams[fam])
        total_entries += len(entries)
        omissions_total += len(omissions)
        days_out.append({"d": d, "entries": entries, "omissions": len(omissions)})
        source_files.append({
            "d": d,
            "file": day["file"],
            "rows": len(day["rows"]),
            "pool": len(pool),
            "n_entries": len(entries),
            "families": {f: len(fams[f]) for f in FAMILIES},
            "missing_fields": missing,
            "omissions": len(omissions),
            "ui_gates_excluded": {"total": gate_total, "by_reason": gate_removed},
        })
        if verbose:
            print(f"[track-record] {d}  {day['file']}  rows={len(day['rows'])} pool={len(pool)} "
                  + " ".join(f"{f}={len(fams[f])}" for f in FAMILIES)
                  + f"  entries={len(entries)} omissions={len(omissions)}"
                  + (f"  missing_fields={missing}" if missing else "")
                  + (f"  (live-ui gates would hide {gate_total})" if gate_total else ""))

    # --- gaps: store sessions inside the published range without an artifact
    gaps = []
    pub_dates = [dt.date.fromisoformat(d["d"]) for d in days_raw]
    if pub_dates:
        first, last = min(pub_dates), max(pub_dates)
        have = {d["d"] for d in days_raw}
        for sd in dates:
            if first <= sd <= last and sd.isoformat() not in have:
                gaps.append({"d": sd.isoformat(),
                             "reason": "no published market_map_*.html artifact (tool did not ship / artifact missing)"})

    aggregates = build_aggregates(days_out)

    # --- reconstruction: sessions with no artifact, rebuilt from history/snapshots/*.parquet
    #     via the same membership rules; fidelity is MEASURED on the days that have both.
    reconstructed_days = []
    recon_notes = []
    recon_summary = {}
    if do_reconstruct:
        try:
            reconstructed_days, recon_notes, recon_summary = _reconstruct(
                days_raw=days_raw, days_out=days_out, gaps=gaps, dates=dates,
                data_by_sym=data_by_sym, pos_by_sym=pos_by_sym, verbose=verbose)
        except Exception as exc:  # never let the reconstruction break the published slice
            recon_notes.append(f"reconstruction skipped: {type(exc).__name__}: {exc}")

    notes = [
        "Basis: mv = close[d+h]/P0 - 1 close-to-close EOD; mfe/mae from session highs/lows over sessions d+1..d+h; "
        "no slippage, spreads, fees or taxes - a measurement of the shortlist, not a tradable return.",
        "P0 is the canonical bhavcopy close on the shortlist session (build_theme_matrix.load_canonical_data); "
        "the payload's own px is not used as a price source.",
        "mv/mfe/mae are FRACTIONS of P0 rounded to 4dp (0.0123 = +1.23%, i.e. 2dp on the percent scale); "
        "pct_pos is a percentage 0-100 rounded to 2dp.",
        "Horizons are EXPANDING windows in the symbol's own sessions after the shortlist day "
        "(halts/absences are skipped, never filled); open=True means fewer than h sessions exist yet, "
        "elapsed = sessions available, and mv/mfe/mae are TO-DATE values (mv = last available close).",
        "Aggregate cell n / avg_mv / med_mv / pct_pos count CLOSED cells only; avg_mfe / avg_mae are TO-DATE "
        "based and may therefore include open cells.",
        "Membership replicated from ui/js/app.js renderRadar: base pool = setups non-empty AND (ladder or 0) < 2 "
        "AND NOT wideBase, confidence-descending stable pre-sort, then per-family setup match and getRankScore "
        "descending (stable). A row matching two setup lists is listed in both columns, so n_entries is the sum "
        "of the four family counts.",
        "UI-state filters are NOT part of membership (safeExecOnly, hideFreshListings, minPrice, hideCarriedOver, "
        "universe/sector/industry/search, liquidity hide). ui_gates_excluded per day is a DIAGNOSTIC count of how "
        "many pool rows the live default toggles would additionally hide.",
        "Older payload schemas: absent fields are defaulted (wideBase -> False, ladder -> 0, confidence -> null, "
        "rvol20 -> 1.0, rs63Pctile -> rs63 -> 50) and listed per day in source_files[].missing_fields; no price is "
        "ever imputed - a symbol/day with no canonical close is skipped and counted in that day's omissions.",
        "gaps = canonical sessions inside [first published day, last published day] with no artifact. Sessions "
        "outside that range were never published/shipped and are not counted as gaps.",
        "design/archive copies of market_map_*.html are excluded by design (root artifact preferred); "
        "duplicate-session and unreadable-artifact notes are recorded below.",
        "reconstructed_days: a session with no published artifact is rebuilt from "
        "history/snapshots/<d>.parquet (the as-of-that-day snapshot the builder wrote) through the same "
        "membership + outcome path, labelled source='reconstructed-validated'. Reconstructed days are NOT "
        "part of `days` / `aggregates` (published days only) and are printed separately - never mixed.",
        "RECONSTRUCTION CAVEAT (measured, not assumed): the snapshot does not store wideBase or ladder; "
        "ladder is recomputed exactly from the canonical store (G6 rule) but wideBase is NOT reproducible "
        "from the snapshot's stored base box, because the shipped flag was computed from the detector's "
        "pre-store base box while the row (and the snapshot) expose the base-store pivot/base_low override "
        "(build_theme_matrix.py ~line 2517 vs ~line 2487). Applying the wideBase predicate to the stored "
        "box over-flags; the validation below measures both variants (stored-box gate vs ladder-only) "
        "against the three days that have BOTH a snapshot and an artifact and prints per-family "
        "matched/missing/extra + match rate. The variant with the higher measured match rate is the one "
        "shipped for the reconstructed day.",
        "RECONSTRUCTION VALIDATION (per-day rule drift): setup counts jump sharply across the week - "
        "non-empty setups 2026-09-16: 407, 2026-09-17: 433, 2026-09-18: 1184, 2026-09-21: 1063 - so each "
        "day reflects that day's own detector rules; a reconstructed day is only as faithful as the "
        "snapshot + the recomputable gate inputs of that day. Documented, not fixed.",
    ]
    for n in recon_notes:
        notes.append(f"reconstruction: {n}")
    for n in dup_notes:
        notes.append(f"dedupe: {n}")
    for n in unsupported:
        notes.append(f"skipped artifact: {n}")
    if not gaps:
        notes.append("gaps: none inside the published range")

    generated_at = generated_at or dt.datetime.now(dt.timezone.utc).replace(
        microsecond=0).isoformat().replace("+00:00", "Z")
    v1_doc = {
        "schema": 1,
        "generated_at": generated_at,
        "session_end": store_end,
        "horizons": list(HORIZONS),
        "source_files": source_files,
        "gaps": gaps,
        "days": days_out,
        "aggregates": aggregates,
        "reconstructed_days": reconstructed_days,
        "reconstruction_validation": recon_summary,
        "notes": notes,
    }
    if not do_history:
        return v1_doc

    # --- full history: every session with a state record, tier-labelled, oldest -> newest
    chosen_variant = (recon_summary or {}).get("chosen_variant") or "ladder_only"
    hist_dates, hist_filter = history_dates({d["d"] for d in days_raw},
                                            from_date=from_date, to_date=to_date, limit=limit)
    if verbose:
        print(f"[track-record] history: {len(hist_dates)} sessions "
              f"(filter {json.dumps(hist_filter)}) variant='{chosen_variant}'")
    history = build_history(dates=hist_dates,
                            days_out_by_date={d["d"]: d for d in days_out},
                            source_files_by_date={s["d"]: s for s in source_files},
                            recon_by_date={r["d"]: r for r in reconstructed_days},
                            data_by_sym=data_by_sym, pos_by_sym=pos_by_sym,
                            chosen_variant=chosen_variant,
                            chosen_gate=VARIANT_GATES.get(chosen_variant, False),
                            verbose=verbose)
    history["filter"] = hist_filter
    history["published_slice_note"] = (
        "the v1 keys on this document (schema 1 view) are the same computation's published "
        "slice - days/source_files entries for a published day are the SAME objects the "
        "history block carries, so the two can never disagree")
    full = dict(v1_doc)
    full["schema"] = 2
    full["history"] = history
    if verbose:
        c = history["counts"]
        print(f"[track-record] history counts: days={c['days']} entries={c['entries']} "
              f"by_tier={json.dumps(c['by_tier'])} zero_entry_days={len(c['zero_entry_days'])}")
    return full


def _reconstruct(days_raw, days_out, gaps, dates, data_by_sym, pos_by_sym, verbose=True):
    """Snapshot-path membership for sessions with no artifact, validated on the days that
    have BOTH a snapshot and an artifact. Returns (reconstructed_days, notes, summary)."""
    notes = []
    notes.append(f"snapshot dir: {SNAPSHOT_DIR} | snapshot files found for "
                 + ", ".join(sorted(p.stem for p in SNAPSHOT_DIR.glob("*.parquet"))[-6:])
                 + " (last six)")
    published_entries = {d["d"]: d["entries"] for d in days_out}
    targets = [g["d"] for g in gaps]
    if not targets:
        notes.append("no gap sessions inside the published range - nothing to reconstruct")
    frame_cache = {}

    def frame_for(session):
        if session not in frame_cache:
            frame_cache[session] = read_snapshot_frame(session)
        return frame_cache[session]

    def membership(session, wide_base_gate):
        frame, path = frame_for(session)
        if frame is None:
            return None
        got = snapshot_membership(session, frame, data_by_sym, pos_by_sym,
                                  wide_base_gate=wide_base_gate)
        got["path"] = path
        return got

    variants = VARIANTS
    by_variant = {}
    for name, gate in variants:
        for session in [d["d"] for d in days_raw]:
            if session not in published_entries:
                continue
            got = membership(session, gate)
            if got is None:
                continue
            by_variant.setdefault(name, {})[session] = {
                "diff": diff_entry_sets(published_entries[session], got["entries"]),
                "field_fidelity": field_fidelity(session, next(d["rows"] for d in days_raw
                                                               if d["d"] == session), got["rows"]),
            }

    # overall measured match per variant (weighted: matched / published over all days)
    rates = {}
    for name, per_day in by_variant.items():
        pub = sum(v["diff"]["overall"]["published"] for v in per_day.values())
        mat = sum(v["diff"]["overall"]["matched"] for v in per_day.values())
        rates[name] = round(mat / pub, 4) if pub else None
    chosen = max((k for k in rates if rates[k] is not None), key=lambda k: rates[k], default="ladder_only")
    chosen_gate = dict(variants)[chosen]
    notes.append("variant match rates (matched/published over the artifact days): "
                 + ", ".join(f"{k}={rates[k]}" for k in sorted(rates, key=lambda x: -(rates[x] or 0)))
                 + f" -> shipped variant for reconstructed days: '{chosen}'")
    if verbose:
        for name, per_day in by_variant.items():
            for session, v in sorted(per_day.items()):
                o = v["diff"]["overall"]
                fams = " ".join(f"{f}:{v['diff'][f]['matched']}/{v['diff'][f]['published']}"
                                + (f"(+{v['diff'][f]['extra']},-{v['diff'][f]['missing']})" if v['diff'][f]['missing'] or v['diff'][f]['extra'] else "")
                                for f in FAMILIES)
                print(f"[track-record] validate {session} [{name}] matched={o['matched']}/{o['published']} "
                      f"missing={o['missing']} extra={o['extra']} rate={o['match_rate']}")
                print(f"[track-record]   per-family {fams}")

    reconstructed_days = []
    for session in targets:
        got = membership(session, chosen_gate)
        if got is None:
            notes.append(f"{session}: no snapshot under {SNAPSHOT_DIR} - not reconstructed")
            continue
        entry_approx_keys = ["confidence_not_stored", "theme_weight_unavailable",
                             "wideBase_recomputed" if chosen_gate else "wideBase_gate_disabled",
                             "ladder_recomputed"]
        # re-run the outcome pass so every entry carries its own approximation labels
        day_date = dt.date.fromisoformat(session)
        entries, omissions = entries_for_families(got["fams"], data_by_sym, pos_by_sym, day_date,
                                                 extra_approx=entry_approx_keys)
        non_empty = sum(1 for r in got["rows"] if r["setups"])
        day_doc = {
            "d": session,
            "source": "reconstructed-validated",
            "snapshot_file": str(got["path"]).replace(str(ROOT), "").replace("\\", "/").lstrip("/"),
            "rows": got["frame_rows"],
            "non_empty_setups": non_empty,
            "pool": len(base_pool(got["rows"])),
            "n_entries": len(entries),
            "families": {f: len(got["fams"][f]) for f in FAMILIES},
            "omissions": len(omissions),
            "variant": chosen,
            "validation": {
                "days_compared": sorted({s for per_day in by_variant.values() for s in per_day}),
                "chosen_variant": chosen,
                "variant_match_rates": rates,
                "live_gate_impact_estimate": {
                    "measured_extra_entries_when_gate_disabled": {
                        s: v["diff"]["overall"]["extra"]
                        for s, v in sorted(by_variant.get("ladder_only", {}).items())},
                    "note": "rows the reconstructed day keeps but the live wideBase gate removed on the "
                            "artifact days (measured extras of the shipped variant); the same order of "
                            "magnitude is expected for this session, so the reconstructed pool is an "
                            "UPPER BOUND on the shortlist the tool would have printed",
                },
                "by_variant": {name: {s: {"diff": v["diff"], "field_fidelity": v["field_fidelity"]}
                                      for s, v in sorted(per_day.items())}
                               for name, per_day in by_variant.items()},
            },
            "approximations": {k: RECON_APPROX[k] for k in entry_approx_keys
                               + ["ladder_unavailable", "hazards_not_stored"]},
            "approx_counts": got["approx"],
            "entries": entries,
            "aggregates": build_aggregates([{"d": session, "entries": entries}]),
        }
        reconstructed_days.append(day_doc)
        notes.append(f"{session}: reconstructed from {day_doc['snapshot_file']} variant='{chosen}' "
                     f"rows={day_doc['rows']} non-empty setups={non_empty} pool={day_doc['pool']} "
                     f"entries={day_doc['n_entries']} "
                     + " ".join(f"{f}={day_doc['families'][f]}" for f in FAMILIES)
                     + f" omissions={day_doc['omissions']}")
        if verbose:
            print(f"[track-record] reconstructed {session} variant={chosen} rows={day_doc['rows']} "
                  f"pool={day_doc['pool']} "
                  + " ".join(f"{f}={day_doc['families'][f]}" for f in FAMILIES)
                  + f" entries={day_doc['n_entries']} omissions={day_doc['omissions']}")
    summary = {"variant_match_rates": rates, "chosen_variant": chosen,
               "reconstructed": [d["d"] for d in reconstructed_days]}
    return reconstructed_days, notes, summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build the shortlist track record (published slice + full snapshot history).")
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="schema-1 (v1-compatible) json path")
    ap.add_argument("--full-out", default=str(DEFAULT_FULL_OUT), help="schema-2 full-history json path")
    ap.add_argument("--root", default=str(ROOT), help="repo root holding market_map_*.html")
    ap.add_argument("--needed-sessions", type=int, default=253, help="canonical store sessions to load")
    ap.add_argument("--no-reconstruct", action="store_true",
                    help="skip the snapshot reconstruction pass (implies --no-history: the variant choice comes from it)")
    ap.add_argument("--no-history", action="store_true",
                    help="skip the full-history pass and the full-history write (published slice only)")
    ap.add_argument("--skip-v1", action="store_true", help="do not write the schema-1 document")
    ap.add_argument("--limit", type=int, default=None,
                    help="fast iteration: at most N non-published days (newest first); published days always carried")
    ap.add_argument("--from-date", default=None, help="non-published days on/after this ISO date")
    ap.add_argument("--to-date", default=None, help="non-published days on/before this ISO date")
    ap.add_argument("--generated-at", default=None,
                    help="freeze the generated_at stamp (ISO 8601) so two runs are byte-identical")
    ap.add_argument("--compare-v1", default=None,
                    help="compare this v1 file against --full-out and exit (no build): per-day, per-field mismatches")
    ap.add_argument("--pack", default=None,
                    help=f"write the schema-3 gz+base64 blob wrapper (payload.trackRecordGz) to this path "
                         f"(default: {DEFAULT_PACK})")
    ap.add_argument("--pack-only", action="store_true",
                    help="skip the build: package the EXISTING --full-out file (the published-day gate is --compare-v1)")
    ap.add_argument("--quiet", action="store_true", help="suppress the per-day progress lines")
    args = ap.parse_args(argv)

    if args.compare_v1:
        v1_doc = load_maybe_packed(Path(args.compare_v1))
        full_doc = load_maybe_packed(Path(args.full_out))
        if not (full_doc.get("history") or {}).get("days"):
            # a packed document (schema 3) carries no history block: run the packed gate
            report = compare_packed_published(v1_doc, full_doc, verbose=True)
            n = len(report["mismatches"])
            print(f"[track-record] COMPARE {args.compare_v1} vs {args.full_out} (packed): "
                  f"{n} mismatches over {len(report['published_days'])} published days "
                  f"+ {len(report['reconstructed'])} reconstructed day(s)")
            return 1 if n else 0
        report = compare_published_days(v1_doc, full_doc, verbose=True)
        n = len(report["mismatches"])
        print(f"[track-record] COMPARE {args.compare_v1} vs {args.full_out}: "
              f"{n} mismatches over {len(report['published_days'])} published days")
        return 1 if n else 0

    def _date(s):
        return dt.date.fromisoformat(s) if s else None

    if args.pack_only:
        full_out = Path(args.full_out)
        if not full_out.exists():
            raise SystemExit(f"--pack-only: {full_out} does not exist (nothing to package)")
        full_doc = json.loads(full_out.read_text(encoding="utf-8"))
        pos_by_sym, changes_by_sym = pack_store_index(args.needed_sessions, verbose=not args.quiet)
        write_pack(full_doc, Path(args.pack or DEFAULT_PACK), pos_by_sym=pos_by_sym,
                   changes_by_sym=changes_by_sym, verbose=not args.quiet)
        return 0

    do_history = not (args.no_history or args.no_reconstruct)
    store: dict = {}
    if args.no_reconstruct and not args.no_history:
        print("[track-record] --no-reconstruct implies --no-history (the variant choice is validated "
              "inside the reconstruction pass)")
    doc = build(root=Path(args.root), needed_sessions=args.needed_sessions,
                do_reconstruct=not args.no_reconstruct, do_history=do_history,
                from_date=_date(args.from_date), to_date=_date(args.to_date),
                limit=args.limit, generated_at=args.generated_at,
                verbose=not args.quiet, store_out=store)
    v1_doc = v1_view(doc)

    totals = {f: 0 for f in FAMILIES}
    total_entries = 0
    for sf in v1_doc["source_files"]:
        for f in FAMILIES:
            totals[f] += sf["families"][f]
        total_entries += sf["n_entries"]
    cells = v1_doc["aggregates"]["overall"]["horizons"]

    print(f"[track-record] store {v1_doc['session_end']} | published days: "
          + ", ".join(sf["d"] for sf in v1_doc["source_files"])
          + f" | gaps: {', '.join(g['d'] for g in v1_doc['gaps']) or 'none'}")
    print("[track-record] totals: entries=" + str(total_entries)
          + " (" + " ".join(f"{f}={totals[f]}" for f in FAMILIES) + ")"
          + f" omissions={sum(sf['omissions'] for sf in v1_doc['source_files'])}")
    print("[track-record] closed cells per horizon: "
          + " ".join(f"h{k}={cells[k]['n']}" for k in map(str, HORIZONS)))
    sample = None
    for day in reversed(v1_doc["days"]):
        if day["entries"]:
            sample = (day["d"], day["entries"][0])
            break
    if sample:
        print(f"[track-record] sample entry {sample[0]} {sample[1]['fam']} rank {sample[1]['rank']} "
              f"{sample[1]['s']} conf={sample[1]['conf']} p0={sample[1]['p0']}")
        print("[track-record]   fwd: " + json.dumps(sample[1]["fwd"]))
    print("[track-record] aggregates overall: " + json.dumps(cells))
    for rd in v1_doc.get("reconstructed_days") or []:
        v = rd["validation"]
        print(f"[track-record] {rd['d']} source={rd['source']} variant={rd['variant']} "
              f"entries={rd['n_entries']} (validated on {', '.join(v['days_compared'])}, "
              f"match rates {json.dumps(v['variant_match_rates'])})")

    written = []
    if not args.skip_v1:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(v1_doc, indent=1)
        out.write_text(payload, encoding="utf-8")
        written.append(f"{out} ({len(payload)} bytes)")
        print(f"[track-record] wrote {out} ({len(payload)} bytes, {len(v1_doc['days'])} days, "
              f"{total_entries} entries, {len(v1_doc.get('reconstructed_days') or [])} reconstructed days)")
    if do_history:
        full_out = Path(args.full_out)
        full_out.parent.mkdir(parents=True, exist_ok=True)
        payload = dumps_full_document(doc)
        full_out.write_text(payload, encoding="utf-8", newline="\n")
        back = json.loads(payload)                 # splice proof: the text must BE the doc
        if back != doc:
            raise SystemExit(f"FATAL: {full_out} does not parse back to the built document")
        written.append(f"{full_out} ({len(payload)} chars)")
        c = doc["history"]["counts"]
        print(f"[track-record] wrote {full_out} ({len(payload)} chars, {c['days']} days, "
              f"{c['entries']} entries, parse-back verified)")
        print("TRACK OK: days=%d published=%d reconstructed-validated=%d snapshot=%d entries=%d "
              "published_entries=%d full_bytes=%d"
              % (c["days"], c["by_tier"][TIER_PUBLISHED], c["by_tier"][TIER_RECON_VALIDATED],
                 c["by_tier"][TIER_SNAPSHOT], c["entries"], total_entries, len(payload)))
        if args.pack:
            # T2: package the full history for payload.trackRecordGz. The store index comes
            # from the build's own single canonical load (no second 253-session read).
            write_pack(doc, Path(args.pack), pos_by_sym=store.get("pos_by_sym"),
                       changes_by_sym=store.get("changes_by_sym"), verbose=not args.quiet)
    else:
        print(f"[track-record] history pass skipped (--no-history/--no-reconstruct); wrote {written or 'nothing'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
