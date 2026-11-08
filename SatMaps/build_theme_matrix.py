#!/usr/bin/env python3
"""Standalone NSE market map — institutional thematic matrix & intelligence terminal.

Rebuilt with:
  * unidesk momentum features: Reactor Scale activity score, ADR/ATR volatility,
    relative strength excess returns, circuit band proximity, and market regime v2;
  * 3 primary screens:
    1. Cards View (Hierarchical grid with Thematic HUD headers and auto-sorting top themes);
    2. Leadership Scatter (4-quadrant strategic momentum: RS vs Acceleration, ADTV sized);
    3. Sector & Thematic RRG (Relative Rotation Graph with fading tails and quadrant table);
  * Slide-out interactive Stock Dossier Drawer with sparklines, moving averages, and Reactor metrics;
  * Smooth animations, live theme leader ribbon, and dynamic color selectors.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import bisect
import csv
import datetime as dt
import base64
import gc  # fable: memory — explicit collect after the big frees in main()
import gzip
import hashlib
import html
import io
import json
import math
import os
import re
import sys
from pathlib import Path

try:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from tools.lab_display_payload import build_lab_display_payload
from tools.theme_rank_history import build_subindustry_rank_history, rank_universe_hash
from tools.theme_window_ranks import assign_window_ranks, finite_member_count
REPO = HERE.parent                          # repo root (SatMaps sits directly under it)
BHAV = REPO / "data" / "bhavcopy"
GATEA = REPO / "unidesk" / "eval" / "gateA"
SCREENER_DIR = Path("C:/Users/satta/Downloads/Tradetm/screener_data")
WORKBOOK = Path("C:/Users/satta/Downloads/Screener - Industry mapping.xlsx")
ETF_LIST = REPO / "NSE_ETF_list.csv"
SERIES_KEEP = {"EQ", "BE", "BZ"}
# C2 builder half / P3-71 (uplift 2026-09-23): the candle window the drawer and the
# expanded charts draw — the ONE switch. 40 -> 120 measured on the 2026-09-22 universe
# (2921 symbols): candleBuffer +3,345,264 b64 chars (+3.19 MiB) and the n_c-windowed
# columns (rmvS/rmvR/ema10S/ema20S/ema50S/sqzS/wStageS/wibS/wtc3S) +6.50 MiB (x3
# projection) => ~+9.70 MiB total, ABOVE the ~8 MB budget check — dial back to 40 here
# (one line) if the payload budget is blown. rmvS/rmvR/ema*S simply get more context.
CANDLE_WINDOW_BARS = 120
UNMAPPED = "(unmapped)"
ETF_SECTOR = "Exchange Traded Funds"
# NSE SME-platform series in the bhavcopy SERIES column (SM = SME equity,
# ST = SME trade-to-trade). They are NOT in SERIES_KEEP, so an SME name never
# reaches the map's price universe today — that is a universe fact the fresh-IPO
# identity layer reports (unmapped), never a reason to fabricate a candle.
IPO_SME_SERIES = {"SM", "ST"}

# ---------------------------------------------------------------------------
# P3-08 slice 1 · fresh-IPO identity layer (builder side, 2026-09-23)
# ---------------------------------------------------------------------------
# The dated NSE-format IPO snapshot. Provenance is OWNER-ATTESTED (2026-09-23):
# downloaded from the NSE IPO tracker; the download time was not recorded, so
# `source_as_of` is the file's own maximum listing date (owner call). The file
# carries no exchange column — the source is the NSE tracker, so every key's
# exchange component is the constant below (the single exchange the source covers).
IPO_IDENTITY_REL = "design/data/ipo_in_year_2026-09-23.csv"
IPO_IDENTITY_SOURCE_URL = "https://www.nseindia.com/ipo-tracker?type=ipo_year"
IPO_IDENTITY_EXCHANGE = "NSE"
# Persisted ingest state (sha256 → first_seen_at, previous row/key census for the
# count-delta refresh check). Written by the live build only.
IPO_IDENTITY_STATE_REL = "design/data/ipo_identity_ingest_state.json"
# The persisted identity TABLE (P3-08 item 1). Parquet is the format of record; when
# pyarrow is unavailable the same rows are written to the `.json` sibling and the
# fallback is logged. Written by the live build only.
IPO_IDENTITY_TABLE_REL = "design/data/ipo_identity.parquet"
# A listing feed more than this many days older than the build clock (file age)
# or this many days behind the session being built (max listing date) is STALE:
# every row reads provisional and no consumer may promote a name to Ready.
IPO_SOURCE_STALE_DAYS = 7
# Market-map price-universe exclusion reasons, in the discovery rows.
IPO_UNMAPPED_SME = "bhavcopy SERIES {series} (NSE SME platform) is outside the loaded universe SERIES_KEEP={keep}"
IPO_UNMAPPED_ABSENT = "no row in the session bhavcopy {file} — the name did not trade that session"
IPO_UNMAPPED_FILTERED = "row present in {file} but dropped by the loader's price filter (PREV_CLOSE > 0 / CLOSE_PRICE)"
# DEC-039 evidence-bound chart quarantine only. These exact legacy snapshot bytes
# have independently verified partial universes; raw ranks remain inspectable,
# but the rank-history chart must break here instead of plotting false #1 jumps.
KNOWN_INCOMPLETE_THEME_SNAPSHOT_SHA256 = {
    "2026-09-24": "538EDD2C3C3D910A035BAA447265FAA23F1AD57BD6E961402F907F289D724745",
    "2026-09-25": "60C21B91596BEAAED1466965EB72AD31E79034FB0C1C70CC8BA334E88F2FA86E",
}


# Insert REPO into sys.path to import unidesk features
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

# Canonical ADR20 (web/tools/adr.py), shared with the web producers. Appended (not inserted) so web/tools never shadows
# anything this file already resolves; imported OUTSIDE the unidesk try so a missing module stops the build.
_ADR_TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web", "tools")
if _ADR_TOOLS not in sys.path:
    sys.path.append(_ADR_TOOLS)
from adr import adr20_detail, ADR_DEFINITION  # noqa: E402  (module `adr`; the unidesk function below is also named `adr`)

UNIDESK_FEATURES_OK = True
# FIX 2026-10-11: USIC detectors are vendored in-repo (vendor/usic_setups.py) and imported OUTSIDE the try, so a missing
# module stops the build instead of silently dropping 9 setup types.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vendor.usic_setups import (
    hvc_reclaim, ma_reclaim, flat_base_cheat, undercut_and_rally,
    three_bar_reset, base_on_base, d2_inside_day_continuation, avwap_pocket_pivot,
)
try:
    from unidesk.momentum.features.activity import activity_score
    from unidesk.momentum.features.adr_atr import adr, atr, true_ranges, today_move_adr
    from unidesk.momentum.features.rs import rs_excess, percentile_rank
    from unidesk.momentum.regime_v2 import classify_substate, REGIME_V2_THRESHOLDS
    # G54: USIC playbook detectors — pure OHLCV(+delivery) functions, spec-frozen
    # thresholds, ILLUSTRATIVE until measured (module charter: evidence tags only)
    USIC_SETUPS_OK = True
except ImportError:
    # W15-D9: degraded builds must fail LOUD — warn + banner, never look identical to a good build
    UNIDESK_FEATURES_OK = False
    USIC_SETUPS_OK = False
    print("[warn] unidesk feature imports failed — ADR/ATR/RS/Reactor/regime will be missing", file=sys.stderr)
    activity_score = None
    adr = None
    atr = None
    true_ranges = None
    today_move_adr = None
    rs_excess = None
    percentile_rank = None
    classify_substate = None
    REGIME_V2_THRESHOLDS = {"bull_breadth": 0.60, "bear_breadth": 0.40}


def etf_underlyings() -> dict[str, str]:
    out: dict[str, str] = {}
    if not ETF_LIST.exists():
        return out
    frame = pd.read_csv(ETF_LIST, encoding="utf-8-sig")
    frame.columns = [c.strip() for c in frame.columns]
    for row in frame.to_dict("records"):
        symbol = str(row.get("Symbol", "")).strip().upper()
        underlying = str(row.get("Underlying Asset") or row.get("ETF Underlying") or "ETF").strip()
        if symbol:
            out[symbol] = underlying or "ETF"
    return out


def file_date(path: Path) -> dt.date:
    name = path.name
    if name.startswith("cm"):
        return dt.datetime.strptime(name[2:-8], "%d%b%Y").date()
    m = re.match(r"sec_bhavdata_full_(\d{2})(\d{2})(\d{4})", name)
    if not m:
        raise ValueError(name)
    return dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))


LENIENT_DATES = False  # G12: --lenient-dates re-enables the old filename fallback


def content_date(path: Path) -> dt.date:
    try:
        head = pd.read_csv(path, encoding="utf-8-sig", nrows=1)
        head.columns = [c.strip() for c in head.columns]
        return dt.datetime.strptime(str(head["DATE1"].iloc[0]).strip(), "%d-%b-%Y").date()
    except Exception as exc:
        if LENIENT_DATES:
            return file_date(path)
        raise SystemExit(
            f"[content-date] {path.name}: DATE1 unreadable ({exc}) — refusing to guess the session "
            f"from the filename. Rebuild with --lenient-dates to allow the old fallback.")


def _ohlc_crosscheck(a: Path, b: Path) -> tuple[bool, str]:
    """G11: do two same-content-date bhavcopy files agree on closes?
    Compares CLOSE_PRICE over the symbol overlap; agreement = no symbol off by >0.5%."""
    try:
        keep = ("SYMBOL", "CLOSE_PRICE")
        da = pd.read_csv(a, encoding="utf-8-sig", usecols=keep)
        dbb = pd.read_csv(b, encoding="utf-8-sig", usecols=keep)
        for fr in (da, dbb):
            fr.columns = [c.strip() for c in fr.columns]
        da["SYMBOL"] = da["SYMBOL"].astype(str).str.strip().str.upper()
        dbb["SYMBOL"] = dbb["SYMBOL"].astype(str).str.strip().str.upper()
        m = da.merge(dbb, on="SYMBOL", suffixes=("_a", "_b"))
        if len(m) < 100:
            return False, f"symbol overlap too small ({len(m)})"
        rel = ((m["CLOSE_PRICE_a"].astype(float) - m["CLOSE_PRICE_b"].astype(float)).abs()
               / m["CLOSE_PRICE_b"].astype(float).clip(lower=0.01))
        bad = int((rel > 0.005).sum())
        return bad == 0, f"{bad}/{len(m)} sampled closes disagree"
    except Exception as exc:
        return False, f"crosscheck error: {exc}"


def session_files(needed: int = 126) -> list[tuple[dt.date, Path]]:
    scan = max(needed + 25, 30)
    by_name = sorted(((file_date(p), p) for p in BHAV.glob("*.csv")), key=lambda x: x[0])[-scan:]
    seen: dict[dt.date, Path] = {}
    for _name_date, path in by_name:
        day = content_date(path)
        if day not in seen:
            seen[day] = path
        elif seen[day].name != path.name:
            # G11: same content-date from two generations — cross-check OHLCV before preferring
            agree, note = _ohlc_crosscheck(seen[day], path)
            incoming_rank = 0 if path.name.startswith("cm") else 1
            current_rank = 0 if seen[day].name.startswith("cm") else 1
            if not agree:
                keep = seen[day] if current_rank <= incoming_rank else path
                print(f"[warn] content-date collision {day}: {note}; keeping {keep.name} (official bhavcopy preferred)", file=sys.stderr)
            if incoming_rank < current_rank or (incoming_rank == current_rank and agree):
                seen[day] = path
    return sorted(seen.items())[-needed:]


def latest_file() -> Path:
    sessions = session_files(needed=1)
    if not sessions:
        raise SystemExit(f"no bhavcopy files under {BHAV}")
    return sessions[-1][1]


def listing_dates() -> dict[str, dt.date]:
    out: dict[str, dt.date] = {}
    for path, sym_col, date_col in (
        (REPO / "EQUITY_L.csv", "SYMBOL", "DATE OF LISTING"),
        (REPO / "SME_EQUITY_L.csv", "SYMBOL", "DATE_OF_LISTING"),
    ):
        if not path.exists():
            continue
        frame = pd.read_csv(path, encoding="utf-8-sig")
        frame.columns = [c.strip() for c in frame.columns]
        if sym_col not in frame.columns or date_col not in frame.columns:
            continue
        for symbol, raw in zip(frame[sym_col], frame[date_col]):
            text = str(raw).strip()
            for fmt in ("%d-%b-%Y", "%d-%b-%y"):
                try:
                    out[str(symbol).strip().upper()] = dt.datetime.strptime(text, fmt).date()
                    break
                except ValueError:
                    continue
    return out


# ---------------------------------------------------------------------------
# P3-08 slice 1 · the fresh-IPO identity table (ingest + refresh audit)
# ---------------------------------------------------------------------------
def ipo_identity_path() -> Path:
    return HERE / IPO_IDENTITY_REL


def ipo_identity_state_path() -> Path:
    return HERE / IPO_IDENTITY_STATE_REL


def _ipo_price(raw: object) -> float | None:
    """CSV price cell → float, or None. `-` (an NSE placeholder), blanks, `₹` and
    thousands separators are all NOT a number — never 0.0 (R3: null is never zero)."""
    text = str(raw if raw is not None else "").replace(",", "").replace("₹", "").strip()
    if not text or text in {"-", "--", "NA", "N/A"}:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _ipo_date(raw: object) -> dt.date | None:
    """The CSV's own `Listed On` format is %d-%m-%Y (e.g. 21-09-2026)."""
    text = str(raw if raw is not None else "").strip()
    for fmt in ("%d-%m-%Y", "%d-%b-%Y", "%d-%b-%y"):
        try:
            return dt.datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def load_ipo_identity(session_day: dt.date, *, path: Path | None = None,
                      state_path: Path | None = None, persist: bool = True) -> dict | None:
    """P3-08 item 1 · ingest the dated IPO snapshot into the identity table.

    KEY = exchange + symbol + first listing date (`NSE|SYMBOL|YYYY-MM-DD`). The source
    carries no exchange column, so the exchange component is IPO_IDENTITY_EXCHANGE —
    the single exchange the NSE tracker covers (owner-attested provenance). Raw CSV
    strings are kept beside the parsed typed values; nothing is guessed.

    REFRESH CHECKS (all emitted as counts in `audit["counts"]` — never swallowed):
      sourceRows/uniqueKeys  ..... the source census
      fileAgeDays ............... (build day − source file mtime date) in days
      maxListingDate/dateAgeDays  max parsed `Listed On` and (session_day − it) in days
      duplicateKeys ............. keys appearing more than once
      futureDates ............... listing date after the session being built
      invalidPrices ............. Issue Price or Listing Day Close missing / not > 0
      unparsedDates ............. `Listed On` did not parse
      countDelta/addedKeys/removedKeys .. vs the PREVIOUS ingest of the same file
                                  (persisted in IPO_IDENTITY_STATE_REL); None on a first ingest
      unmapped .................. filled later, in build_ipo_identity_block (needs the price rows)
    IDENTITY STATE (one string per row, most severe wins):
      conflict ..... duplicate key, a symbol with two listing dates, one company name on
                     two symbols, or a listing date that DISAGREES with our own master
                     (the disagreement mark is applied in apply_ipo_identity)
      provisional .. the row's own required fields are unusable (invalid price / unparsed
                     date) or the source is stale (fileAgeDays / dateAgeDays over the
                     threshold) — the freshness rule: stale or provisional never promotes
      verified ..... the owner-attested source row set (owner call 2026-09-23)
    Returns None when the file is absent or unreadable: the identity layer is then
    ABSENT (key omitted), never fabricated.
    """
    path = path or ipo_identity_path()
    state_path = state_path or ipo_identity_state_path()
    try:
        raw_bytes = path.read_bytes()
    except OSError as _exc:
        print(f"[warn] ipo identity snapshot unreadable ({_exc}) — identity layer absent", file=sys.stderr)
        return None
    sha = hashlib.sha256(raw_bytes).hexdigest()
    rows: dict[str, dict] = {}
    order: list[str] = []
    key_count: dict[str, int] = {}
    sym_dates: dict[str, set] = {}
    name_syms: dict[str, set] = {}
    unparsed: list[str] = []
    future: list[str] = []
    invalid: list[str] = []
    for rec in csv.DictReader(io.StringIO(raw_bytes.decode("utf-8-sig"))):
        sym = str(rec.get("Symbol") or "").strip().upper()
        if not sym:
            continue
        listed_on_raw = str(rec.get("Listed On") or "").strip()
        listing_day = _ipo_date(listed_on_raw)
        issue_raw = str(rec.get("Issue Price") or "").strip()
        ldc_raw = str(rec.get("Listing Day Close") or "").strip()
        issue, ldc = _ipo_price(issue_raw), _ipo_price(ldc_raw)
        key = f"{IPO_IDENTITY_EXCHANGE}|{sym}|{listing_day.isoformat() if listing_day else 'unparsed'}"
        if listing_day is None:
            unparsed.append(sym)
        elif listing_day > session_day:
            future.append(sym)
        if issue is None or issue <= 0 or ldc is None or ldc <= 0:
            invalid.append(sym)
        key_count[key] = key_count.get(key, 0) + 1
        if listing_day:
            sym_dates.setdefault(sym, set()).add(listing_day)
        company = str(rec.get("Company Name") or "").strip()
        name_syms.setdefault(norm_name(company), set()).add(sym)
        if sym not in rows:
            order.append(sym)
        rows[sym] = {
            # raw source strings, verbatim
            "companyName": company, "symbol": sym, "listedOnRaw": listed_on_raw,
            "issuePriceRaw": issue_raw, "listingDayCloseRaw": ldc_raw,
            "ltpRaw": str(rec.get("LTP") or "").strip(),
            "key": key, "exchange": IPO_IDENTITY_EXCHANGE,
            # parsed typed values
            "listingDay": listing_day, "issuePrice": issue, "listingDayClose": ldc,
            "identityState": None, "stateReasons": [],
        }
    if not rows:
        print("[warn] ipo identity snapshot has no usable rows — identity layer absent", file=sys.stderr)
        return None

    # --- source-side state marks -------------------------------------------------
    for sym in order:
        rec = rows[sym]
        reasons: list[str] = []
        if rec["symbol"] in unparsed:
            reasons.append("listing date unparsed")
        if rec["symbol"] in invalid:
            reasons.append("issue price / listing-day close missing or not > 0")
        dup_key = key_count.get(rec["key"], 0) > 1
        multi_date = len(sym_dates.get(sym, ())) > 1
        name_clash = len(name_syms.get(norm_name(rec["companyName"]), ())) > 1
        if dup_key:
            reasons.append(f"duplicate key {rec['key']}")
        if multi_date:
            reasons.append("symbol carries more than one listing date in the source")
        if name_clash:
            reasons.append("company name shared by more than one symbol (name collision)")
        rec["stateReasons"] = reasons
        rec["identityState"] = "conflict" if (dup_key or multi_date or name_clash) else (
            "provisional" if reasons else "verified")

    # --- freshness / refresh checks ---------------------------------------------
    now = dt.datetime.now()
    mtime_day = dt.datetime.fromtimestamp(path.stat().st_mtime).date()
    listed_days = [r["listingDay"] for r in rows.values() if r["listingDay"]]
    max_listing = max(listed_days) if listed_days else None
    counts = {
        "sourceRows": len(rows), "uniqueKeys": len(key_count),
        "duplicateKeys": sum(1 for n in key_count.values() if n > 1),
        "futureDates": len(set(future)), "invalidPrices": len(set(invalid)),
        "unparsedDates": len(set(unparsed)),
        "fileAgeDays": (now.date() - mtime_day).days,
        "maxListingDate": max_listing.isoformat() if max_listing else None,
        "dateAgeDays": (session_day - max_listing).days if max_listing else None,
    }
    stale = bool(counts["fileAgeDays"] > IPO_SOURCE_STALE_DAYS
                 or (counts["dateAgeDays"] is not None and counts["dateAgeDays"] > IPO_SOURCE_STALE_DAYS))
    if stale:
        for rec in rows.values():
            if rec["identityState"] == "verified":
                rec["identityState"] = "provisional"
                rec["stateReasons"].append(
                    f"source is stale (fileAgeDays {counts['fileAgeDays']}, dateAgeDays {counts['dateAgeDays']})")

    # --- count deltas vs the PREVIOUS ingest of the same file --------------------
    state: dict = {}
    try:
        if state_path.exists():
            state = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as _exc:
        print(f"[warn] ipo identity ingest state unreadable ({_exc}) — deltas read as a first ingest", file=sys.stderr)
        state = {}
    files = state.setdefault("files", {})
    seen = state.setdefault("shaFirstSeen", {})
    prev = files.get(IPO_IDENTITY_REL) or {}
    first_seen = seen.get(sha) or now.isoformat(timespec="seconds")
    seen[sha] = first_seen
    keys = sorted(key_count)
    counts["countDelta"] = (len(rows) - int(prev["sourceRows"])) if "sourceRows" in prev else None
    prev_keys = set(prev.get("keys") or [])
    counts["addedKeys"] = len([k for k in keys if k not in prev_keys]) if prev_keys else None
    counts["removedKeys"] = len([k for k in prev_keys if k not in set(keys)]) if prev_keys else None
    counts["firstIngest"] = not bool(prev)
    if persist:
        files[IPO_IDENTITY_REL] = {
            "lastSha256": sha, "lastIngestAt": now.isoformat(timespec="seconds"),
            "sourceRows": len(rows), "uniqueKeys": len(key_count), "keys": keys,
        }
        state["schemaVersion"] = 1
        state["note"] = ("P3-08 slice 1 ingest state: first_seen_at per source sha256 and the "
                         "previous row/key census used by the count-delta refresh check.")
        try:
            state_path.write_text(json.dumps(state, indent=1), encoding="utf-8")
        except OSError as _exc:
            print(f"[warn] ipo identity ingest state not writable ({_exc})", file=sys.stderr)

    for rec in rows.values():
        rec["firstSeenAt"] = first_seen
    print(f"ipoIdentity: ingest {IPO_IDENTITY_REL} sha {sha[:12]} · {counts['sourceRows']} rows · "
          f"{counts['uniqueKeys']} unique keys · fileAgeDays {counts['fileAgeDays']} · "
          f"maxListingDate {counts['maxListingDate']} (age {counts['dateAgeDays']}d) · stale {stale} · "
          f"dupKeys {counts['duplicateKeys']} · future {counts['futureDates']} · "
          f"invalidPrices {counts['invalidPrices']} · unparsed {counts['unparsedDates']} · "
          f"countDelta {counts['countDelta']} (firstIngest {counts['firstIngest']})")
    return {
        "sourceFile": IPO_IDENTITY_REL, "sourceUrl": IPO_IDENTITY_SOURCE_URL,
        "exchange": IPO_IDENTITY_EXCHANGE, "sha256": sha, "bytes": len(raw_bytes),
        "ingestedAt": now.isoformat(timespec="seconds"), "firstSeenAt": first_seen,
        "sourceAsOf": counts["maxListingDate"], "stale": stale,
        "rows": rows, "order": order,
        "audit": {
            "counts": counts,
            "stale": stale,
            "stateTally": {s: sum(1 for r in rows.values() if r["identityState"] == s)
                           for s in ("verified", "provisional", "conflict")},
            "notes": [
                "source_as_of = the file's own maximum listing date (the download time was not recorded; owner call 2026-09-23)",
                "identity_state starts verified for the source row set; provisional/conflict marks carry a reason in every row",
                "raw CSV strings are kept beside the parsed typed values; no value is coerced and no missing price becomes 0",
            ],
        },
    }


def apply_ipo_identity(identity: dict, listed_master: dict[str, dt.date],
                       session_day: dt.date) -> dict[str, dt.date]:
    """Join the identity table to the listing map BEFORE any setup is generated.

    The local masters stay the source of truth for every name they know; the identity
    file FILLS THE GAP for the names they miss (the stale-master false negatives). A
    DISAGREEMENT is never silently resolved: the row reads `conflict` and the master's
    date is kept. Returns a NEW listed map (the caller's dict is not mutated — the
    replay path shares its masters with the snapshot loop).
    """
    out = dict(listed_master)
    newly: list[str] = []
    agree: list[str] = []
    conflicts: list[str] = []
    no_master: list[str] = []
    for sym in identity.get("order", []):
        rec = identity["rows"][sym]
        day = rec.get("listingDay")
        master_day = listed_master.get(sym)
        if not master_day:
            no_master.append(sym)
        if master_day and day and master_day != day:
            rec["identityState"] = "conflict"
            rec["stateReasons"].append(
                f"listing date disagrees with our master ({master_day.isoformat()} vs source {day.isoformat()})")
            conflicts.append(sym)
            continue
        if master_day and day == master_day:
            agree.append(sym)
            continue
        if day and sym not in listed_master and rec["identityState"] != "conflict":
            out[sym] = day
            newly.append(sym)
    identity["join"] = {"newlyMapped": newly, "masterAgree": agree, "conflictSymbols": conflicts,
                        "masterAbsent": no_master,
                        "note": ("listed = our master first; the identity file supplies the date only where "
                                 "the master is silent; a date disagreement reads conflict and keeps the master date")}
    if newly or conflicts:
        print(f"ipoIdentity: join {len(newly)} new listing date(s) from the identity file, "
              f"{len(agree)} agreeing with the masters, {len(conflicts)} conflict(s)"
              + (f" — new: {', '.join(newly[:12])}{'…' if len(newly) > 12 else ''}" if newly else ""))
    return out


def session_series_map(path: Path) -> dict[str, dict]:
    """SYMBOL → {series, priced} for the session bhavcopy the build is reading.

    `series` is the raw SERIES string (the exchange's own lane: EQ/BE/BZ = mainboard,
    SM/ST = NSE SME platform); `priced` mirrors the loader's own filter
    (PREV_CLOSE finite and > 0 and CLOSE_PRICE present). Read once, for the audit and
    the non-tradable discovery rows only — it never feeds a candle.
    """
    out: dict[str, dict] = {}
    try:
        df = pd.read_csv(path, encoding="utf-8-sig", usecols=lambda c: str(c).strip() in
                         {"SYMBOL", "SERIES", "PREV_CLOSE", "CLOSE_PRICE"})
        df.columns = [str(c).strip() for c in df.columns]
    except Exception as _exc:
        print(f"[warn] ipoIdentity session series map: {_exc}", file=sys.stderr)
        return out
    for r in df.itertuples():
        sym = str(getattr(r, "SYMBOL", "")).strip().upper()
        if not sym:
            continue
        try:
            prev = float(getattr(r, "PREV_CLOSE", None))
        except (TypeError, ValueError):
            prev = None
        close = getattr(r, "CLOSE_PRICE", None)
        try:
            close_ok = close is not None and not (isinstance(close, float) and math.isnan(close))
        except TypeError:
            close_ok = False
        out[sym] = {"series": str(getattr(r, "SERIES", "")).strip().upper(),
                    "priced": bool(prev is not None and prev > 0 and close_ok), "used": False}
    return out


def ipo_origin_of(series: str | None) -> str | None:
    """mainboard | sme from the bhavcopy SERIES column; None when the symbol has no
    row in the session file (an unknown lane is reported, never invented)."""
    if not series:
        return None
    return "sme" if series in IPO_SME_SERIES else "mainboard"


def ipo_market_lots() -> tuple[dict[str, int], dict]:
    """Market lot per symbol from the local listing masters — the only board data we hold.

    EQUITY_L.csv carries a `MARKET LOT` column (mainboard); SME_EQUITY_L.csv carries NO
    market-lot column at all, so an SME name's lot is UNKNOWN from local data and reads
    null — never a guess of 1 (R3: a missing value is never a number). The bhavcopy
    itself has no lot column. `ipo_lot_for` below adds the mainboard board-rule lot 1
    for a name whose own bhavcopy SERIES is EQ/BE/BZ.
    """
    lots: dict[str, int] = {}
    audit = {"equityMasterRows": 0, "equityMasterLotRows": 0, "smeMasterRows": 0,
             "smeMasterHasLotColumn": False, "bhavcopyHasLotColumn": False}
    eq = REPO / "EQUITY_L.csv"
    try:
        frame = pd.read_csv(eq, encoding="utf-8-sig")
        frame.columns = [str(c).strip() for c in frame.columns]
        audit["equityMasterRows"] = len(frame)
        if "SYMBOL" in frame.columns and "MARKET LOT" in frame.columns:
            for sym, lot in zip(frame["SYMBOL"], frame["MARKET LOT"]):
                try:
                    val = int(float(lot))
                except (TypeError, ValueError):
                    continue
                if val > 0:
                    lots[str(sym).strip().upper()] = val
        audit["equityMasterLotRows"] = len(lots)
    except (OSError, ValueError) as _exc:
        print(f"[warn] ipoIdentity market lots: {eq.name} unreadable ({_exc})", file=sys.stderr)
    sme = REPO / "SME_EQUITY_L.csv"
    try:
        frame = pd.read_csv(sme, encoding="utf-8-sig")
        frame.columns = [str(c).strip() for c in frame.columns]
        audit["smeMasterRows"] = len(frame)
        audit["smeMasterHasLotColumn"] = any(
            str(c).upper().replace("_", " ").strip() == "MARKET LOT" for c in frame.columns)
    except (OSError, ValueError) as _exc:
        print(f"[warn] ipoIdentity market lots: {sme.name} unreadable ({_exc})", file=sys.stderr)
    return lots, audit


def ipo_lot_for(sym: str, origin: str | None, master_lots: dict[str, int]) -> tuple[int | None, str | None]:
    """(lotSize, lotSource) for one symbol — null when no local source knows the lot.

    Priority: the master's own MARKET LOT cell -> the mainboard board rule (NSE EQ/BE/BZ
    trade in single shares; EQUITY_L.csv agrees for 2582/2585 of its rows) -> None for an
    SME name (no local lot source at all: SME_EQUITY_L.csv has no market-lot column).
    """
    if sym in master_lots:
        return master_lots[sym], "master:EQUITY_L MARKET LOT"
    if origin == "mainboard":
        return 1, "board:mainboard (NSE EQ/BE/BZ market lot = 1)"
    return None, None


def build_ipo_identity_block(identity: dict, rows: list[dict],
                             session_series: dict[str, dict], session_day: dt.date,
                             source_file: str) -> dict:
    """Finish the audit against the built price rows and package the payload block.

    counts added here (the ones only the row set can answer):
      matchedMapRows ... identity symbols that own a price row tonight
      newlyMapped ...... the symbols the join supplied a listing date for (master-silent)
      conflicts ........ identity rows in the conflict state
      unmapped ......... identity symbols with NO price row — each one gets a
                         non-tradable discovery row below and NO candle is ever fabricated
    """
    counts = identity["audit"]["counts"]
    traded = {r["s"] for r in rows}
    join = identity.get("join", {})
    counts["matchedMapRows"] = sum(1 for s in identity["order"] if s in traded)
    counts["newlyMapped"] = sum(1 for s in join.get("newlyMapped", []) if s in traded)
    counts["conflicts"] = sum(1 for s in identity["order"] if identity["rows"][s]["identityState"] == "conflict")
    discoveries: list[dict] = []
    for sym in identity["order"]:
        if sym in traded:
            continue
        rec = identity["rows"][sym]
        info = session_series.get(sym) or {}
        if info:
            info["used"] = True
        series = info.get("series") or None
        if series and series in IPO_SME_SERIES:
            reason = IPO_UNMAPPED_SME.format(series=series, keep=sorted(SERIES_KEEP))
        elif series and not info.get("priced"):
            reason = IPO_UNMAPPED_FILTERED.format(file=source_file)
        elif series:
            reason = IPO_UNMAPPED_ABSENT.format(file=source_file)
        else:
            reason = (IPO_UNMAPPED_ABSENT.format(file=source_file)
                      + " — no row in any loaded session file either (unresolved in our price corpus)")
        discoveries.append({
            "symbol": sym, "exchange": rec["exchange"], "key": rec["key"],
            "listedOnRaw": rec["listedOnRaw"],
            "listingDay": rec["listingDay"].isoformat() if rec["listingDay"] else None,
            "issuePrice": rec["issuePrice"], "listingDayClose": rec["listingDayClose"],
            "ipoOrigin": ipo_origin_of(series),
            "bhavcopySeries": series,
            "ipoIdentityState": rec["identityState"],
            "firstSeenAt": rec.get("firstSeenAt"),
            "tradable": False,
            "why": reason,
        })
    counts["unmapped"] = len(discoveries)
    counts["unmappedSme"] = sum(1 for d in discoveries if d["ipoOrigin"] == "sme")
    counts["unmappedSeriesAbsent"] = sum(1 for d in discoveries if d["bhavcopySeries"] is None)
    counts["sessionFileSymbols"] = len(session_series)
    # the join-side readings of the refresh checks (the source-side ones are counted in
    # load_ipo_identity); `sourceCountDelta` mirrors `countDelta` under the name the
    # refresh-check logger prints.
    counts["listingDateConflicts"] = len(join.get("conflictSymbols") or [])
    counts["masterAgree"] = len(join.get("masterAgree") or [])
    counts["masterAbsentAll"] = len(join.get("masterAbsent") or [])
    counts["sourceCountDelta"] = counts.get("countDelta")
    return {
        "sourceFile": identity["sourceFile"], "sourceUrl": identity["sourceUrl"],
        "sha256": identity["sha256"], "bytes": identity["bytes"], "exchange": identity["exchange"],
        "ingestedAt": identity["ingestedAt"], "firstSeenAt": identity["firstSeenAt"],
        "sourceAsOf": identity["sourceAsOf"], "stale": identity["stale"],
        "counts": counts, "stateTally": identity["audit"]["stateTally"],
        "joinNote": join.get("note"), "discoveries": discoveries,
        "freshnessRule": ("a later first_seen_at can never create an earlier historical alert; a stale or "
                          "provisional identity cannot be promoted to Ready"),
        "replayPolicy": ("the identity snapshot is NOT backfilled into historical replays — a replay built from a "
                         "session older than first_seen_at is counterfactual with today's identity file"),
        "sessionSeriesRead": session_file_name(source_file),
    }


def log_ipo_refresh_checks(counts: dict, join: dict | None = None) -> list[str]:
    """P3-08 item 1 · the refresh checks — ONE log line each, never swallowed in a summary.

    file age · maximum listing date · duplicate keys · future dates · invalid prices ·
    conflicting listing dates · source count deltas. Each line carries the reading, the
    threshold where one exists, and the verdict, so a stale or self-contradictory
    snapshot is visible in the build log without re-reading the payload.
    """
    join = join or {}
    lines: list[str] = []
    age = counts.get("fileAgeDays")
    lines.append(f"ipoRefresh: file age {age} day(s) (threshold {IPO_SOURCE_STALE_DAYS}) — "
                 + ("STALE: every row reads provisional and no name may be promoted to Ready"
                    if (age is not None and age > IPO_SOURCE_STALE_DAYS) else "fresh"))
    lines.append(f"ipoRefresh: max listing date {counts.get('maxListingDate')} "
                 f"(age {counts.get('dateAgeDays')} day(s), threshold {IPO_SOURCE_STALE_DAYS}) — "
                 + ("STALE: behind the session being built"
                    if (counts.get("dateAgeDays") is not None and counts["dateAgeDays"] > IPO_SOURCE_STALE_DAYS)
                    else "fresh"))
    dup = counts.get("duplicateKeys")
    lines.append(f"ipoRefresh: duplicate keys {dup} — "
                 + ("CONFLICT: a duplicated key reads conflict, never the first match" if dup else "ok"))
    fut = counts.get("futureDates")
    lines.append(f"ipoRefresh: future listing dates {fut} — "
                 + ("CONFLICT: a listing date after the session being built" if fut else "ok"))
    inv = counts.get("invalidPrices")
    lines.append(f"ipoRefresh: invalid prices (issue price / listing-day close missing or not > 0) {inv} — "
                 + ("provisional row(s): the value stays null, never 0" if inv else "ok"))
    conf = counts.get("listingDateConflicts")
    lines.append(f"ipoRefresh: conflicting listing dates {conf} (identity symbols: master agree "
                 f"{counts.get('masterAgree')} · master-absent {counts.get('masterAbsentAll')} — of which "
                 f"{counts.get('newlyMapped')} are matched to a price row and take the file's date · disagree "
                 f"{conf}) — "
                 + ("CONFLICT: the master date is kept and the row reads conflict" if conf else "ok"))
    delta = counts.get("sourceCountDelta")
    lines.append(f"ipoRefresh: source count delta "
                 f"{delta if delta is not None else 'first ingest'} "
                 f"(rows {counts.get('sourceRows')}, keys {counts.get('uniqueKeys')}, "
                 f"added {counts.get('addedKeys')}, removed {counts.get('removedKeys')}) — "
                 + ("no delta" if delta == 0 else
                    ("first ingest of this file" if delta is None else
                     "CHANGED: review the added/removed keys before trusting the snapshot")))
    for line in lines:
        print(line)
    return lines


def persist_ipo_identity(identity: dict, block: dict | None, session_day: dt.date, *,
                         origin_of: dict | None = None, series_of: dict | None = None,
                         mapped: set | None = None,
                         dates: list | None = None, path: Path | None = None) -> dict | None:
    """P3-08 item 1 · persist the identity TABLE itself (not only its audit).

    `design/data/ipo_identity.parquet` — one row per exchange+symbol+first-listing-date
    key carrying the raw source strings, the parsed typed values, the provenance
    (source_file, source_url, sha256, ingested_at, first_seen_at, source_as_of) and the
    per-row identity_state. pyarrow writes Parquet; when pyarrow is unavailable the same
    rows are written to `design/data/ipo_identity.json` and the fallback is LOGGED, never
    silent. `replay_label` names the counterfactual rule on every row: a session older
    than the file's first_seen_at reads `counterfactual with today's identity file`.
    Returns None (and logs) when the identity table is absent — never a fabricated file.
    """
    if not identity or not identity.get("order"):
        return None
    origin_of = origin_of or {}
    series_of = series_of or {}
    mapped = mapped or set()
    discs = {d.get("symbol"): d for d in ((block or {}).get("discoveries") or [])}
    first_seen_day = str(identity.get("firstSeenAt") or "")[:10]
    counterfactual = bool(first_seen_day and session_day.isoformat() < first_seen_day)
    replay_label = ("counterfactual with today's identity file" if counterfactual
                    else "identity file first seen before this session")
    ordinals = [d.toordinal() for d in dates] if dates else None
    out_rows: list[dict] = []
    for sym in identity["order"]:
        rec = identity["rows"][sym]
        disc = discs.get(sym)
        listed_day = rec.get("listingDay")
        listed_sessions = (sessions_since_listing(listed_day, dates, ordinals)
                           if (listed_day and dates) else None)
        out_rows.append({
            "exchange": rec["exchange"], "symbol": sym, "key": rec["key"],
            "company_name": rec.get("companyName"), "listed_on_raw": rec.get("listedOnRaw"),
            "listing_day": listed_day.isoformat() if listed_day else None,
            "issue_price": rec.get("issuePrice"), "listing_day_close": rec.get("listingDayClose"),
            "issue_price_raw": rec.get("issuePriceRaw"), "listing_day_close_raw": rec.get("listingDayCloseRaw"),
            "ltp_raw": rec.get("ltpRaw"),
            "identity_state": rec.get("identityState"),
            "state_reasons": "; ".join(rec.get("stateReasons") or []),
            "listed_sessions": listed_sessions,
            "ipo_origin": origin_of.get(sym) or (disc or {}).get("ipoOrigin"),
            "bhavcopy_series": (disc or {}).get("bhavcopySeries") or series_of.get(sym),
            "mapped": sym in mapped, "tradable": sym in mapped,
            "unmapped_reason": (disc or {}).get("why"),
            "first_seen_at": rec.get("firstSeenAt"), "ingested_at": identity.get("ingestedAt"),
            "source_file": identity.get("sourceFile"), "source_url": identity.get("sourceUrl"),
            "sha256": identity.get("sha256"), "source_as_of": identity.get("sourceAsOf"),
            "source_stale": bool(identity.get("stale")), "replay_label": replay_label,
            "session": session_day.isoformat(), "schema_version": 1,
        })
    out_path = path or (HERE / IPO_IDENTITY_TABLE_REL)
    fmt = "parquet"
    try:
        import pyarrow  # noqa: F401  (the Parquet engine; absence is a logged fallback)
        pd.DataFrame(out_rows).to_parquet(out_path, index=False)
    except Exception as _exc:  # noqa: BLE001 — a write failure must not fail the build
        fmt = "json"
        out_path = out_path.with_suffix(".json")
        try:
            out_path.write_text(json.dumps({"schemaVersion": 1, "rows": out_rows}, indent=1), encoding="utf-8")
        except OSError as _exc2:
            print(f"[warn] ipoIdentity table not writable ({_exc2})", file=sys.stderr)
            return None
        print(f"[warn] ipoIdentity table: pyarrow/parquet unavailable ({_exc}) — wrote JSON fallback "
              f"{out_path.relative_to(HERE).as_posix()}", file=sys.stderr)
    size = out_path.stat().st_size if out_path.exists() else 0
    print(f"ipoIdentity table: {len(out_rows)} row(s) · {out_path.relative_to(HERE).as_posix()} "
          f"({fmt}, {size} bytes) · sha {str(identity.get('sha256'))[:12]} · "
          f"replay label {replay_label!r}")
    return {"path": out_path.relative_to(HERE).as_posix(), "format": fmt, "rows": len(out_rows),
            "bytes": size, "counterfactual": counterfactual, "replayLabel": replay_label,
            "sha256": identity.get("sha256")}


def persist_ipo_identity_for_build(identity: dict, block: dict, session_day: dt.date, *,
                                   origin_of: dict, series_of: dict, mapped: set,
                                   dates: list, persist: bool = True) -> dict | None:
    """Persist IPO rows for release builds; expose an explicit non-persisted state in staging."""
    if not persist:
        block["identityTableWrite"] = {
            "status": "not_written", "reason": "--no-persist staging build"
        }
        print("ipoIdentity table: write suppressed by --no-persist staging build")
        return None
    return persist_ipo_identity(identity, block, session_day, origin_of=origin_of,
                                series_of=series_of, mapped=mapped, dates=dates)


def session_file_name(source_file: str) -> str:
    return Path(source_file).name


# ============================================================================
# P3-08 items 3+4 · the fresh-IPO radar — detection funnel + ranking (lane B)
# ============================================================================
# Sources of record: design/FRESH_IPO_FOCUS_ADDENDUM_2026-09-23.md (behaviour) and
# design/archive/market_map_check_20260921/ir2_contract_20260923.md (the FROZEN
# payload.ipoRadar interface). Slice 1 landed the identity table + the join; this
# block is the funnel (item 3) and the watch-first ranking (item 4).
#
# FROZEN NAMES: every field the contract lists is emitted verbatim. Fields marked
# `+ delta` in this block are ADDITIVE and are listed as "contract deltas" in
# design/archive/market_map_check_20260921/ir2_funnel_ranking_20260923.md.
#
# GUARDS (owner call 2026-09-23, verbatim intent): this layer NEVER edits
# computeLevels, the 1%/2% participation caps, the K1.2 stop ceiling, the
# broker-alert rule or the Part K caps. It is a SEPARATE, FLAGGED, PROVISIONAL
# layer, `Ready` stays DISABLED for fresh names (readyEnabled false, stage caps at
# `Watch`, the lamp is never green, every row carries a whyNotReady sentence), and
# a locked / T2T / unsafe name can only ever read `Unsafe`.
#
# `Assumption:` every numeric threshold here is this file's prose→rule translation
# of the addendum — no empirical optimum and no claim from the source study. They
# live in ONE block (IPO_RADAR_RULES) so the owner can tune them in one place.
# ============================================================================

IPO_RADAR_RULES = {
    # --- the discovery window --------------------------------------------
    "windowSessions": 15,          # addendum: age 0-15 post-listing sessions (NOT a new 190-session cap)
    # --- formation (K1.2 / Kedia) ----------------------------------------
    "jCurveMinBars": 3, "jCurveMaxBars": 7,
    "contractBars": 3,             # "shrinking ranges": >= 3 bars of contraction
    "flagMinBars": 7, "flagMaxBars": 14, "flagBars": 7,
    "flagMinAdvancePct": 15.0,     # Assumption: a flag needs a real advance to be called a flag
    "flagHoldPct": 50.0,           # doc: the flag retains >= half the advance
    "baseMinBars": 7, "baseMaxDepthPct": 35.0,
    "tightRunBars": 3,             # a valid tight run is >= 3 consecutive quiet bars
    # --- extension / no-chase --------------------------------------------
    "extendedMult": 2.5,           # mirror of the IPO/EP `extended` band (ui/js/levels.js IPO_EP_BANDS)
    # --- circuit / unsafe execution checks -------------------------------
    "upperCircuitPct": 4.8,        # a >= +4.8% close ...
    "upperCircuitCloseFrac": 0.999,  # ... inside 0.1% of the day's high = a circuit-band day
    "upperCircuitRepeats": 2,
    # --- V-recovery (K1.2 hard watch) ------------------------------------
    "vRecoveryDepthMin": 25.0, "vRecoverySessionsMax": 5, "vRecoveryWithinPct": 3.0,
    # --- ranking penalties -----------------------------------------------
    "lowerTailFrac": 0.34, "lowerTailMin": 3,     # "lower-tail churn"
    "gapPct": 3.0,                                # "wide gaps"
    "largeGainPct": 25.0,                         # "large gains without a pause"
    # --- tradeability / IPO_CAPACITY_RULE (mirrors ui/js/levels.js) ------
    "minNonListingSessions": 3,
    "liqCapPct": {"standard": 1, "aggressive": 2},
    "costRoundTrip": 0.0035, "costMaxShareOfOneR": 0.25, "minPositionValue": 5000.0,
    "refuseStopPct": 25.0,
    "benchmark": "equal-weight universe median change (bhavcopy), same session span",
}
# The stage ladder's rank tiers (item 4): Watch first, then a Developing row that
# already owns a defended pivot, then Extended (triggered, no chase), then rows with
# no controlled entry, then bare discoveries; the red stages rank last (they never
# enter a lane's 3-row strip).
IPO_RADAR_STAGE_TIER = {
    "Watch": 0, "Developing": 1, "Extended": 2, "No controlled entry yet": 3,
    "Discovered": 4, "Unsafe": 5, "Invalidated": 6, "Identity conflict": 7,
}
IPO_RADAR_RED_STAGES = ("Unsafe", "Invalidated", "Identity conflict")
IPO_RADAR_STAGE_ORDER = ("Discover", "Early demand", "Formation", "Supply absorption",
                         "Relative demand", "Pivot/extension", "Tradeability")


def _ir_round(value, digits: int = 2):
    return None if value is None else round(float(value), digits)


def _ir_median(values):
    vals = [v for v in values if v is not None]
    return float(np.median(vals)) if vals else None


def _ir_fmt(value, digits: int = 1, suffix: str = "") -> str:
    """Number or the word `unavailable` — a missing measurement never prints as 0."""
    if value is None:
        return "unavailable"
    return f"{float(value):,.{digits}f}{suffix}"


def ipo_radar_bars(sym_series: dict, listed_day, session_day) -> list[dict]:
    """The name's OWN bars from its first session at/after the listing date to tonight.

    Bars carry prev/change/range/location so every rung reads ONE observation set.
    `range pct` = (high-low)/prev close (the addendum's supply-absorption unit);
    for the first bar PREV_CLOSE is the exchange's own previous close, so it is used
    as-is. A name with no bar at/after the listing date returns [] — the warm-up
    path, never a fabricated candle.
    """
    dates = sym_series.get("dates") or []
    if not dates:
        return []
    start = 0
    if listed_day is not None:
        start = -1
        for i, d in enumerate(dates):
            if d >= listed_day:
                start = i
                break
        if start < 0:
            return []
    closes = sym_series.get("closes") or []
    opens = sym_series.get("opens") or []
    highs = sym_series.get("highs") or []
    lows = sym_series.get("lows") or []
    prevs = sym_series.get("prevs") or []
    vols = sym_series.get("volumes") or []
    turns = sym_series.get("turnovers") or []

    def _at(seq, i):
        return seq[i] if (seq is not None and 0 <= i < len(seq)) else None

    out: list[dict] = []
    for i in range(start, len(dates)):
        if session_day is not None and dates[i] > session_day:
            break
        c, o, h, l = _at(closes, i), _at(opens, i), _at(highs, i), _at(lows, i)
        if c is None or h is None or l is None:
            continue
        o = c if (o is None or o <= 0) else o
        prev = _at(prevs, i)
        if prev is None or prev <= 0:
            prev = _at(closes, i - 1) if i > 0 else None
        out.append({
            "date": dates[i], "o": o, "h": h, "l": l, "c": c, "prev": prev,
            "v": _at(vols, i), "t": _at(turns, i),
            "rngPct": (100.0 * (h - l) / prev) if (prev and prev > 0) else None,
            "chg": (round(100.0 * (c / prev - 1.0), 2)) if (prev and prev > 0) else None,
            "clLoc": ((c - l) / (h - l)) if h > l else None,
        })
    return out


def ipo_radar_position_data(bars: list[dict], session_day=None) -> dict:
    """Dated IPO candles and the frozen ipo-descriptive-v1.0 position coordinates."""
    def date_text(value):
        return value.isoformat() if hasattr(value, "isoformat") else str(value)[:10]

    def valid_bar(bar):
        values = [bar.get(key) for key in ("o", "h", "l", "c")]
        return (isinstance(bar.get("date"), (dt.date, dt.datetime)) and
                all(_is_finite(value) and float(value) > 0 for value in values) and
                float(bar["h"]) >= max(float(bar["o"]), float(bar["c"]), float(bar["l"])) and
                float(bar["l"]) <= min(float(bar["o"]), float(bar["c"]), float(bar["h"])))

    asof = session_day or (bars[-1]["date"] if bars else None)
    source_bars = [bar for bar in bars if not isinstance(bar.get("date"), (dt.date, dt.datetime))
                   or asof is None or bar["date"] <= asof]
    history = [{"date": date_text(bar.get("date")), **{
        key: round(float(bar[key]), 2) if _is_finite(bar.get(key)) else None
        for key in ("o", "h", "l", "c")
    }} for bar in source_bars]
    dates_seen = [bar["date"] for bar in source_bars
                  if isinstance(bar.get("date"), (dt.date, dt.datetime))]
    dates_ordered_unique = False
    if len(dates_seen) == len(source_bars):
        dates_ordered_unique = (len(dates_seen) == len(set(dates_seen)) and
                                dates_seen == sorted(dates_seen))
    candles_valid = all(valid_bar(bar) for bar in source_bars) and dates_ordered_unique
    candle_problem = None if candles_valid else (
        "dated history contains a missing or invalid session date" if len(dates_seen) != len(source_bars)
        else "dated history has duplicate or out-of-order sessions" if not dates_ordered_unique
        else "dated history has missing, non-finite, or inconsistent positive OHLC values")
    closes = [bar.get("c") for bar in source_bars]
    highs = [bar.get("h") for bar in source_bars]
    lows = [bar.get("l") for bar in source_bars]
    daily_ema = compute_ema_series(closes, span=21) if candles_valid else []
    daily_atr = atr(highs, lows, closes, span=14) if atr and candles_valid else []
    daily_ema_value = daily_ema[-1] if daily_ema else None
    daily_atr_value = daily_atr[-1] if daily_atr else None
    last_close = closes[-1] if closes else None
    daily_reason = None
    if candle_problem:
        daily_reason = candle_problem
    elif len(source_bars) < 21 or daily_ema_value is None:
        daily_reason = f"EMA21 needs 21 dated daily bars; {len(source_bars)} available"
    elif daily_atr_value is None:
        daily_reason = f"ATR14 needs 15 dated daily bars; {len(source_bars)} available"
    elif daily_atr_value <= 0:
        daily_reason = "daily ATR14 is zero; distance cannot be divided safely"

    grouped = {}
    for bar in (source_bars if candles_valid else []):
        iso = bar["date"].isocalendar()
        key = (iso.year, iso.week)
        current = grouped.get(key)
        if current is None:
            monday = bar["date"] - dt.timedelta(days=bar["date"].weekday())
            grouped[key] = {"weekStart": monday.isoformat(), "weekEnd": (monday + dt.timedelta(days=6)).isoformat(),
                            "date": bar["date"].isoformat(), "o": bar["o"], "h": bar["h"],
                            "l": bar["l"], "c": bar["c"], "observations": 1}
        else:
            current["date"] = bar["date"].isoformat()
            current["h"] = max(current["h"], bar["h"])
            current["l"] = min(current["l"], bar["l"])
            current["c"] = bar["c"]
            current["observations"] += 1
    weekly_all = list(grouped.values())
    completed = []
    for bar in weekly_all:
        sunday = dt.date.fromisoformat(bar["weekEnd"])
        if asof is not None and sunday < asof and not candle_problem:
            completed.append(bar)
    week_starts = []
    for bar in completed:
        week_starts.append(dt.date.fromisoformat(bar["weekStart"]))
    recent_starts = week_starts
    continuity_15_ok = len(recent_starts) >= 15 and all(
        recent_starts[i] - recent_starts[i - 1] == dt.timedelta(days=7)
        for i in range(1, len(recent_starts)))
    recent_10_starts = week_starts[-10:]
    continuity_10_ok = len(recent_10_starts) >= 10 and all(
        recent_10_starts[i] - recent_10_starts[i - 1] == dt.timedelta(days=7)
        for i in range(1, len(recent_10_starts)))
    wh = [bar["h"] for bar in completed]
    wl = [bar["l"] for bar in completed]
    wc = [bar["c"] for bar in completed]
    gap_10 = any(recent_10_starts[i] - recent_10_starts[i - 1] != dt.timedelta(days=7)
                 for i in range(1, len(recent_10_starts)))
    gap_15 = any(recent_starts[i] - recent_starts[i - 1] != dt.timedelta(days=7)
                 for i in range(1, len(recent_starts)))
    weekly_sma = (sum(wc[-10:]) / 10.0) if continuity_10_ok and not gap_10 else None
    weekly_atr = atr(wh, wl, wc, span=14) if atr and wc and continuity_15_ok and not gap_15 else []
    weekly_atr_value = weekly_atr[-1] if weekly_atr else None
    weekly_close = completed[-1]["c"] if completed else None
    weekly_reason = None
    if candle_problem:
        weekly_reason = candle_problem
    elif gap_15 or gap_10:
        weekly_reason = "weekly history has an unobserved Monday–Sunday interval; required continuity is unknown"
    elif len(recent_starts) >= 15 and not continuity_15_ok:
        weekly_reason = "weekly history has an unobserved Monday–Sunday interval; required continuity is unknown"
    elif weekly_sma is None:
        weekly_reason = (f"SMA10 needs 10 completed listing-week bars; {len(completed)} available")
    elif weekly_atr_value is None:
        weekly_reason = (f"ATR14 needs 15 completed listing-week bars; {len(completed)} available")
    elif weekly_atr_value <= 0:
        weekly_reason = "weekly ATR14 is zero; distance cannot be divided safely"

    def distance(close, average, volatility):
        if close is None or average is None or volatility is None or volatility <= 0:
            return None
        return (close - average) / volatility

    distance_daily = distance(last_close, daily_ema_value, daily_atr_value) if len(source_bars) >= 21 and candles_valid else None
    distance_weekly = distance(weekly_close, weekly_sma, weekly_atr_value)
    state = ipo_position_state(distance_daily, distance_weekly)
    return {
        "definition": "IPO_POSITION_MAP_V1",
        "definitionVersion": "ipo-descriptive-v1.0",
        "researchOnly": True,
        "uncertainty": "Observed bhavcopy sessions only; exchange-calendar completeness and corporate-action adjustment are not certified.",
        "history": history[-CANDLE_WINDOW_BARS:],
        "historyTotalBars": len(history),
        "historyWindowStart": history[max(0, len(history) - CANDLE_WINDOW_BARS)]["date"] if history else None,
        "daily": {
            "ema21": _ir_round(daily_ema_value, 2) if len(source_bars) >= 21 and candles_valid else None,
            "atr14": _ir_round(daily_atr_value, 2) if candles_valid else None,
            "distanceAtr": _ir_round(distance_daily, 3),
            "distanceAtrExact": distance_daily,
            "bars": len(source_bars), "reason": daily_reason,
        },
        "weekly": {
            "bars": [{**bar, "complete": bar in completed} for bar in weekly_all[-CANDLE_WINDOW_BARS:]],
            "totalBars": len(weekly_all),
            "completedBars": len(completed), "sma10": _ir_round(weekly_sma, 2),
            "atr14": _ir_round(weekly_atr_value, 2),
            "distanceAtr": _ir_round(distance_weekly, 3),
            "distanceAtrExact": distance_weekly,
            "reason": weekly_reason,
        },
        "state": state,
    }


IPO_POSITION_STATES = {
    "below_weekly_average": "Below the weekly average",
    "below_daily_within_weekly": "Below daily research band · weekly within research band",
    "near_daily_within_weekly": "Near daily average · weekly within research band",
    "above_daily_within_weekly": "Above daily research band · weekly within research band",
    "below_daily_above_weekly": "Below daily research band · above weekly research band",
    "near_daily_above_weekly": "Near daily average · above weekly research band",
    "above_daily_above_weekly": "Above daily research band · above weekly research band",
}


def ipo_position_state(daily_atr_distance, weekly_atr_distance) -> str:
    """Exhaustive ipo-descriptive-v1.0 map partition; missing coordinates stay out."""
    if not (_is_finite(daily_atr_distance) and _is_finite(weekly_atr_distance)):
        return "unavailable"
    daily = float(daily_atr_distance)
    weekly = float(weekly_atr_distance)
    if weekly < 0:
        return "below_weekly_average"
    daily_band = "below" if daily < -0.5 else "near" if daily <= 1.0 else "above"
    weekly_band = "within" if weekly <= 4.0 else "above"
    return f"{daily_band}_daily_{weekly_band}_weekly"


def build_theme_position_map(rows: list[dict], data_by_sym: dict[str, dict],
                            dates: list[dt.date], session_day: dt.date,
                            source_file: str) -> dict:
    """Build S41's per-member position facts from the existing dated bhavcopy series.

    The metric and seven-state partition reuse the already-frozen IPO descriptive
    position definition; this block adds no signal, rank, threshold, or plan.
    """
    source_dates = [day for day in dates if isinstance(day, dt.date) and day <= session_day]
    symbols = sorted({
        str(row.get("s") or "").strip().upper()
        for row in rows
        if row and row.get("s") and not row.get("etf") and row.get("sub") != UNMAPPED
    })
    by_symbol = {}
    for symbol in symbols:
        series = data_by_sym.get(symbol) or {}
        bars = ipo_radar_bars(series, None, session_day)
        position = ipo_radar_position_data(bars, session_day=session_day)
        daily = position["daily"]
        weekly = position["weekly"]
        weekly_bars = weekly.get("bars") or []
        last_completed = next((bar for bar in reversed(weekly_bars) if bar.get("complete")), None)
        weekly_reason = weekly.get("reason")
        if weekly_reason:
            weekly_reason = weekly_reason.replace(
                "completed listing-week bars", "completed Monday–Sunday bars")
        by_symbol[symbol] = {
            "historyFirstDate": bars[0]["date"].isoformat() if bars else None,
            "historyLastDate": bars[-1]["date"].isoformat() if bars else None,
            "daily": {
                "averageName": "EMA21",
                "average": daily.get("ema21"),
                "atrName": "ATR14",
                "atr14": daily.get("atr14"),
                "distanceAtr": daily.get("distanceAtr"),
                "distanceAtrExact": daily.get("distanceAtrExact"),
                "bars": daily.get("bars", 0),
                "reason": daily.get("reason"),
            },
            "weekly": {
                "averageName": "SMA10",
                "average": weekly.get("sma10"),
                "atrName": "ATR14",
                "atr14": weekly.get("atr14"),
                "distanceAtr": weekly.get("distanceAtr"),
                "distanceAtrExact": weekly.get("distanceAtrExact"),
                "totalBars": weekly.get("totalBars", 0),
                "completedBars": weekly.get("completedBars", 0),
                "closeDate": last_completed.get("date") if last_completed else None,
                "reason": weekly_reason,
            },
            "state": position.get("state", "unavailable"),
        }

    return {
        "definition": "theme-sector-position-v1.0",
        "positionRule": "ipo-descriptive-v1.0 (same distance formulas and state partition)",
        "session": session_day.isoformat(),
        "source": f"data/bhavcopy/{source_file}",
        "sourceFirstDate": source_dates[0].isoformat() if source_dates else None,
        "sourceLastDate": source_dates[-1].isoformat() if source_dates else None,
        "dailyDefinition": "EMA21, seeded with the first observed close; Wilder ATR14; distance = (close − EMA21) / daily ATR14.",
        "weeklyDefinition": "SMA10 of completed Monday–Sunday closes; Wilder ATR14 over completed weeks; distance = (last completed-week close − SMA10) / weekly ATR14.",
        "uncertainty": "Observed bhavcopy sessions only; exchange-calendar completeness and corporate-action adjustment are not certified.",
        "memberCount": len(symbols),
        "bySymbol": by_symbol,
    }


def ipo_lifecycle_events(bars: list[dict], pivot: float) -> dict:
    """Apply the frozen ipo-descriptive-v1.0 end-of-session event rules."""
    if not _is_finite(pivot) or float(pivot) <= 0:
        raise ValueError("frozen pivot must be finite and positive")
    previous = None
    for bar in bars:
        day = bar.get("date")
        if not isinstance(day, (dt.date, dt.datetime)) or not all(
                _is_finite(bar.get(key)) for key in ("l", "c")):
            raise ValueError("event history contains an undated or non-finite session")
        if previous is not None and day <= previous:
            raise ValueError("event history has duplicate or out-of-order sessions")
        previous = day
    state = "waiting_no_break"
    events = []
    failed = False
    for bar in bars:
        close, low, day = bar.get("c"), bar.get("l"), bar.get("date")
        kind = None
        if state == "waiting_no_break" and close > pivot:
            state, kind = "break_observed", "break"
        elif state in {"break_observed", "retest_observed"}:
            if close < pivot:
                state, failed, kind = "failed_break", True, "failed"
            elif low <= pivot and close >= pivot:
                state, kind = "retest_observed", "retest"
        elif state == "failed_break" and close > pivot:
            state, failed, kind = "reclaim_observed", False, "reclaim"
        elif state == "reclaim_observed":
            if close < pivot:
                state, failed, kind = "failed_break", True, "failed"
            elif low <= pivot and close >= pivot:
                state, kind = "retest_observed", "retest"
        if kind:
            events.append({"type": kind, "date": day.isoformat() if hasattr(day, "isoformat") else str(day)[:10],
                           "close": round(float(close), 2), "low": round(float(low), 2)})
    return {"state": state, "events": events}


def build_ipo_lifecycle_cohort(identity: dict | None, data_by_sym: dict, dates: list,
                               session_day, discovery_rows: list | None = None,
                               market_rows: list | None = None,
                               rules: dict | None = None) -> list[dict]:
    """Bound lifecycle descriptions to the admitted identity cohort, never the market universe."""
    if not identity or not isinstance(identity.get("rows"), dict):
        return []
    rules = rules or IPO_RADAR_RULES
    identity_rows = identity.get("rows") or {}
    origin_by_symbol = {row.get("s"): row.get("ipoOrigin") for row in market_rows or [] if row.get("s")}
    discovery_by_symbol = {row.get("symbol"): row for row in discovery_rows or [] if row.get("symbol")}
    output = []
    sessions = sorted(set(d for d in dates if isinstance(d, dt.date)))
    for symbol in identity.get("order") or sorted(identity_rows):
        rec = identity_rows.get(symbol) or {}
        listed_day = rec.get("listingDay")
        listing_text = listed_day.isoformat() if isinstance(listed_day, (dt.date, dt.datetime)) else None
        discovery = discovery_by_symbol.get(symbol) or {}
        bars = ipo_radar_bars(data_by_sym.get(symbol) or {}, listed_day, session_day) if listed_day else []
        valid = (len(bars) >= rules["baseMinBars"] and all(
            _is_finite(bar.get(key)) for bar in bars for key in ("o", "h", "l", "c", "rngPct")
        ) and all(bars[i]["date"] > bars[i - 1]["date"] for i in range(1, len(bars))))
        episodes = []
        reason = None
        source_pattern = None
        if rec.get("identityState") != "verified":
            reason = "; ".join(rec.get("stateReasons") or []) or "listing identity is not verified"
        elif not listed_day:
            reason = "verified listing date is unavailable"
        elif not valid:
            reason = "insufficient or invalid dated price history for the canonical base rule"
        elif identity.get("seriesContinuityVerified") is not True:
            reason = "price-session continuity is not certified by the admitted source"
        else:
            last_signature = None
            candidate_id = 0
            for index in range(rules["baseMinBars"] - 1, len(bars)):
                pattern = ipo_radar_pattern(bars[:index + 1], rules)
                source_pattern = pattern
                pivot, stop = pattern.get("pivot"), pattern.get("stop")
                if (pattern.get("state") != "Base watch" or not _is_finite(pivot) or
                        not _is_finite(stop) or float(pivot) <= 0 or float(stop) <= 0):
                    last_signature = None
                    continue
                signature = (round(float(pivot), 8), round(float(stop), 8))
                if last_signature is not None:
                    continue
                last_signature = signature
                candidate_id += 1
                formed = bars[index]["date"]
                try:
                    if identity.get("sessionCalendarVerified") is not True:
                        raise ValueError("exchange-session calendar continuity is not certified by the admitted source")
                    listing_index = sessions.index(listed_day)
                    formed_index = sessions.index(formed)
                    age = formed_index - listing_index
                    age_bucket = "fresh_base" if 0 <= age <= 15 else "later_base" if age > 15 else "unavailable"
                except ValueError:
                    age, age_bucket = None, "unavailable"
                post_bars = bars[index + 1:]
                observed = ipo_lifecycle_events(post_bars, float(pivot))
                episodes.append({
                    "id": f"{symbol}-base-{candidate_id}", "formedOn": formed.isoformat(),
                    "listingAgeSessionsAtFormation": age, "ageBucket": age_bucket,
                    "pivot": round(float(pivot), 2), "stop": round(float(stop), 2),
                    "latestState": observed["state"], "events": observed["events"],
                    "definition": "ipo-descriptive-v1.0", "episodeDefinition": "ipo-base-episode-v1.0",
                })
            if not episodes:
                reason = "canonical IPO radar rule has not observed a Base watch candidate"
        latest = episodes[-1] if episodes else None
        # Keep only bounded source candles for the current chart; all event checks above
        # still use the full admitted history for this identity symbol.
        map_data = ipo_radar_position_data(bars, session_day=session_day) if bars else None
        # S-49: per-name context facts for the data-sufficiency checklist. Copied from
        # the same admitted identity record this row already reports (issue price /
        # listing-day close, one first-close premium formula shared with the fresh
        # strip) plus the dated bar span of this name's admitted series. A missing or
        # non-positive value stays None — never a default, never 0-by-substitution.
        issue_px = rec.get("issuePrice")
        listing_close = rec.get("listingDayClose")
        listing_response = None
        if (_is_finite(issue_px) and float(issue_px) > 0
                and _is_finite(listing_close) and float(listing_close) > 0):
            listing_response = _ir_round((float(listing_close) / float(issue_px) - 1.0) * 100.0, 2)
        context = {
            "issuePrice": issue_px if _is_finite(issue_px) else None,
            "listingDayClose": listing_close if _is_finite(listing_close) else None,
            "listingResponsePct": listing_response,
            "priceHistoryBars": len(bars),
            "priceHistoryFirst": bars[0]["date"].isoformat() if bars else None,
            "priceHistoryLast": bars[-1]["date"].isoformat() if bars else None,
            "priceHistoryFirstClose": _ir_round(bars[0].get("c"), 2) if bars else None,
            "priceHistoryLastClose": _ir_round(bars[-1].get("c"), 2) if bars else None,
        }
        # S-50: per-name age / depth / duration / supply evidence from the radar's own
        # helpers over the same admitted bars. Measurements that cannot be made yet
        # stay None with a reason; no type assignment or concept score is produced.
        age_supply = ipo_age_supply_evidence(
            bars, rules, sessions=sessions, listed_day=listed_day, episode=latest,
            calendar_verified=(identity.get("sessionCalendarVerified") is True))
        output.append({
            "symbol": symbol, "companyName": rec.get("companyName"),
            "origin": discovery.get("ipoOrigin") or origin_by_symbol.get(symbol),
            "listed": listing_text, "identityState": rec.get("identityState"),
            "identityReasons": rec.get("stateReasons") or [],
            "mapped": bool(data_by_sym.get(symbol)), "stage": "Unavailable" if reason else "Observed",
            "pattern": source_pattern, "positionMap": map_data, "episodes": episodes,
            "latestEpisode": latest, "lifecycleState": latest["latestState"] if latest else "unavailable",
            "lifecycleReason": reason, "candidateAgeBucket": latest["ageBucket"] if latest else "unknown",
            "lifecycleDisposition": ("episode_evaluated" if episodes else
                                     "no_base_observed" if reason == "canonical IPO radar rule has not observed a Base watch candidate" else
                                     "unavailable"),
            "plan": {"status": "unavailable", "reason": "No admissible IPO engine plan is present in this source."},
            "context": context,
            "ageSupply": age_supply,
        })
    return output


def ipo_radar_inside(bar, prev_bar) -> bool:
    """An inside bar: its range sits inside the previous bar's (h <= prev h, l >= prev l)."""
    return bool(prev_bar and bar["h"] <= prev_bar["h"] and bar["l"] >= prev_bar["l"])


def ipo_radar_quiet(bars) -> list:
    """Per-bar 'the action is contracting' flag: a strictly smaller range than the bar
    before it (a contraction) OR an inside bar. Index 0 is always False (no anchor)."""
    flags = [False] * len(bars)
    for i in range(1, len(bars)):
        a, b = bars[i - 1], bars[i]
        shrink = (a["rngPct"] is not None and b["rngPct"] is not None and b["rngPct"] < a["rngPct"])
        flags[i] = bool(shrink or ipo_radar_inside(b, a))
    return flags


def ipo_radar_contraction_bars(bars, rules: dict | None = None):
    """Length of the shrinking-range chain ending tonight (>= 1) or 0. None when the
    window holds fewer than `contractBars` bars — a warm-up name has no 3-bar read, and
    an unmeasured count is null, never 0."""
    r = rules or IPO_RADAR_RULES
    if len(bars) < r["contractBars"]:
        return None
    k, i = 0, len(bars) - 1
    while i >= 1:
        a, b = bars[i - 1], bars[i]
        if a["rngPct"] is None or b["rngPct"] is None or b["rngPct"] >= a["rngPct"]:
            break
        k += 1
        i -= 1
    return k


def ipo_tight_run(bars, rules: dict | None = None) -> dict | None:
    """The MOST RECENT valid tight run — K1.2's tight-area / inside-bar pivot.

    A run = >= `tightRunBars` consecutive bars that are quiet (smaller range than the
    bar before, or an inside bar). pivot = the run's highest high, stop = its lowest
    low. None when no such run exists (then there is no controlled entry — the ladder
    says so instead of inventing a pivot).
    """
    r = rules or IPO_RADAR_RULES
    n = len(bars)
    if n < r["tightRunBars"] + 1:
        return None
    quiet = ipo_radar_quiet(bars)
    best = None
    i = 1
    while i < n:
        if not quiet[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and quiet[j + 1]:
            j += 1
        if j - i + 1 >= r["tightRunBars"]:
            best = (i, j)                      # keep scanning: the LAST valid run wins
        i = j + 1
    if best is None:
        return None
    i, j = best
    return {
        "start": i, "end": j, "bars": j - i + 1,
        "pivot": max(bars[k]["h"] for k in range(i, j + 1)),
        "stop": min(bars[k]["l"] for k in range(i, j + 1)),
        "insideCount": sum(1 for k in range(i, j + 1) if ipo_radar_inside(bars[k], bars[k - 1])),
    }


def ipo_radar_pattern(bars, rules: dict | None = None) -> dict:
    """The Formation rung: classify the name's own contraction into ONE state.

    Order (first match wins): warm-up (< 3 bars) -> repeated upper circuits ->
    V-recovery (hard watch) -> J-curve (3-7 bars: >= 3 shrinking ranges + an inside
    bar) -> IPO flag (7-14 bars: a real advance held >= half over the last 5-7 bars) ->
    base (>= 7 bars, contracting, depth <= 35%) -> `No contraction yet` carrying the
    EXACT failed clause. Returns the frozen `pattern` keys plus the raw evidence.
    """
    r = rules or IPO_RADAR_RULES
    n = len(bars)
    out = {
        "state": "Warm-up", "nearMiss": False, "failedClause": None,
        "pivot": None, "stop": None, "distancePct": None, "distanceRangeMult": None,
        "contractionBars": ipo_radar_contraction_bars(bars, rules),
        "insideCount": None, "rangeMedianPct": None, "advancePct": None, "holdPct": None,
        "upperCircuitDays": [], "vRecovery": None,
    }
    if n == 0:
        out["failedClause"] = "no priced session for this name yet — discovery only, no candles fabricated"
        return out
    first_c = bars[0]["c"]
    highs = [b["h"] for b in bars]
    lows = [b["l"] for b in bars]
    out["rangeMedianPct"] = _ir_round(_ir_median([b["rngPct"] for b in bars]), 2)
    out["insideCount"] = sum(1 for i in range(1, n) if ipo_radar_inside(bars[i], bars[i - 1]))
    if n < r["jCurveMinBars"]:
        out["state"] = "Warm-up"
        out["failedClause"] = (f"only {n} priced session(s) — the formation read needs "
                               f"{r['jCurveMinBars']} (a missing read, not a failed one)")
        return out

    # (1) repeated upper circuits — a ladder, not a base
    uppers = [b for b in bars[1:]
              if b["chg"] is not None and b["chg"] >= r["upperCircuitPct"] and b["h"] > 0
              and b["c"] >= r["upperCircuitCloseFrac"] * b["h"]]
    out["upperCircuitDays"] = [{"date": b["date"].isoformat(), "chg": b["chg"]} for b in uppers]
    if len(uppers) >= r["upperCircuitRepeats"]:
        out["state"] = "Upper-circuit ladder"
        out["failedClause"] = (f"{len(uppers)} upper-circuit session(s) closing on the high "
                               f"({', '.join(b['date'].isoformat() for b in uppers)}) — a circuit ladder, not a base")
        return out

    # (2) V-recovery — K1.2's hard watch
    i_high = max(range(n), key=lambda i: highs[i])
    if 0 < i_high < n - 1:
        after = lows[i_high + 1:]
        dd = (highs[i_high] - min(after)) / highs[i_high] * 100.0 if after else None
        sessions = n - 1 - i_high
        recovered = bars[-1]["c"] >= highs[i_high] * (1.0 - r["vRecoveryWithinPct"] / 100.0)
        if dd is not None and dd >= r["vRecoveryDepthMin"] and sessions <= r["vRecoverySessionsMax"] and recovered:
            out["state"] = "V-recovery (hard watch)"
            out["vRecovery"] = {"depthPct": _ir_round(dd, 1), "sessions": sessions,
                                "withinPct": _ir_round((highs[i_high] - bars[-1]["c"]) / highs[i_high] * 100.0, 2)}
            out["failedClause"] = (f"V-recovery: −{_ir_round(dd, 1)}% drawdown in {sessions} session(s) then a recovery to "
                                   f"within {out['vRecovery']['withinPct']}% of the high — K1.2's hard watch, not a base")
            return out

    contraction = out["contractionBars"] or 0
    run = ipo_tight_run(bars, rules)
    if run is not None:
        out["pivot"] = _ir_round(run["pivot"], 2)
        out["stop"] = _ir_round(run["stop"], 2)
    inside_in_run = None
    if run is not None:
        inside_in_run = sum(1 for k in range(run["start"], run["end"] + 1) if ipo_radar_inside(bars[k], bars[k - 1]))

    # (3) J-curve (3-7 bars) / (4) IPO flag (7-14 bars) / (5) base
    if n <= r["jCurveMaxBars"]:
        if contraction >= r["contractBars"] and (inside_in_run or 0) >= 1:
            out["state"] = "J-curve watch"
            return out
        out["state"] = "No contraction yet"
        out["nearMiss"] = True
        if contraction < r["contractBars"]:
            out["failedClause"] = (f"J-curve: only {contraction} consecutive shrinking range(s) ending tonight "
                                   f"({r['contractBars']} needed)")
        else:
            out["failedClause"] = (f"J-curve: {contraction} shrinking ranges but no inside bar in {n} bar(s) "
                                   f"(the last inside bar is absent)")
        return out

    advance = highs[0]
    for h in highs[1:]:
        advance = max(advance, h)
    out["advancePct"] = _ir_round((advance - first_c) / first_c * 100.0, 2) if first_c else None
    flag_span = min(r["flagBars"], n - 1)
    flag_low = min(lows[n - flag_span:]) if flag_span > 0 else None
    advance_pts = advance - first_c
    out["holdPct"] = (_ir_round((flag_low - first_c) / advance_pts * 100.0, 1) if advance_pts > 0 else None)
    if n <= r["flagMaxBars"]:
        if (out["advancePct"] is not None and out["advancePct"] >= r["flagMinAdvancePct"]
                and out["holdPct"] is not None and out["holdPct"] >= r["flagHoldPct"]):
            out["state"] = "IPO-flag watch"
            return out
        # the flag read failed — remember its clause, then still try the base below
        flag_clause = None
        if out["advancePct"] is None:
            flag_clause = "IPO-flag: the advance from the first close is not measurable"
        elif out["advancePct"] < r["flagMinAdvancePct"]:
            flag_clause = (f"IPO-flag: the advance +{out['advancePct']}% is under the "
                           f"+{r['flagMinAdvancePct']:.0f}% minimum for a flag")
        else:
            flag_clause = (f"IPO-flag: the advance +{out['advancePct']}% is held only "
                           f"{_ir_fmt(out['holdPct'], 0, '%')} over the last {flag_span} bar(s) "
                           f"({r['flagHoldPct']:.0f}% needed)")
    else:
        flag_clause = None

    depth = (max(highs) - min(lows)) / max(highs) * 100.0 if max(highs) > 0 else None
    if contraction >= r["contractBars"] and depth is not None and depth <= r["baseMaxDepthPct"]:
        out["state"] = "Base watch"
        return out
    out["state"] = "No contraction yet"
    out["nearMiss"] = True
    if flag_clause:
        out["failedClause"] = flag_clause
    elif contraction < r["contractBars"]:
        out["failedClause"] = (f"base: only {contraction} consecutive shrinking range(s) ending tonight "
                               f"({r['contractBars']} needed)")
    elif depth is not None and depth > r["baseMaxDepthPct"]:
        out["failedClause"] = (f"base: depth {_ir_round(depth, 1)}% is over the "
                               f"{r['baseMaxDepthPct']:.0f}% ceiling (bottom carving)")
    else:
        out["failedClause"] = "base: no measurable contraction or depth"
    return out


def ipo_radar_supply(bars, rules: dict | None = None) -> dict:
    """The Supply-absorption rung: per-bar range, the 3-bar sequence, the inside-bar
    count, the pullback from the first post-list high, the higher low and the turnover
    through the pause versus the name's OWN earlier bars (no 20-day denominator before
    20 valid sessions). Missing measurements are null with a reason, never 0."""
    r = rules or IPO_RADAR_RULES
    n = len(bars)
    out = {"rangePct": [], "rangeSeq": None, "insideCount": None, "pullbackPct": None,
           "higherLow": None, "turnoverRatio": None, "pass": False, "clause": None}
    if n == 0:
        out["clause"] = "no priced session yet"
        return out
    out["rangePct"] = [_ir_round(b["rngPct"], 2) for b in bars]
    out["insideCount"] = sum(1 for i in range(1, n) if ipo_radar_inside(bars[i], bars[i - 1]))
    hi = max(b["h"] for b in bars)
    out["pullbackPct"] = _ir_round((hi - bars[-1]["c"]) / hi * 100.0, 2)
    if n >= 6:
        out["higherLow"] = bool(min(b["l"] for b in bars[-3:]) > min(b["l"] for b in bars[-6:-3]))
    if n >= 3:
        seq = [bars[i]["rngPct"] for i in range(n - 3, n)]
        if all(v is not None for v in seq):
            if seq[0] > seq[1] > seq[2]:
                out["rangeSeq"] = "shrinking"
            elif seq[0] < seq[1] < seq[2]:
                out["rangeSeq"] = "expanding"
            else:
                out["rangeSeq"] = "mixed"
    run = ipo_tight_run(bars, rules)
    span = 3
    if run is not None:
        span = max(3, run["bars"])
    if n - span >= 3:
        pause_t = _ir_median([b["t"] for b in bars[-span:]])
        early_t = _ir_median([b["t"] for b in bars[:-span]])
        if pause_t and early_t and early_t > 0:
            out["turnoverRatio"] = _ir_round(pause_t / early_t, 2)
    if out["rangeSeq"] is None:
        out["clause"] = f"range sequence unavailable ({n} bar(s))"
    elif out["rangeSeq"] != "shrinking":
        out["clause"] = (f"the last 3 ranges are {out['rangeSeq']} "
                         f"({_ir_fmt(out['rangePct'][-3] if len(out['rangePct']) > 2 else None, 1, '%')} → "
                         f"{_ir_fmt(out['rangePct'][-2] if len(out['rangePct']) > 1 else None, 1, '%')} → "
                         f"{_ir_fmt(out['rangePct'][-1], 1, '%')})")
    elif out["turnoverRatio"] is not None and out["turnoverRatio"] > 1.0:
        out["clause"] = (f"turnover through the pause is {out['turnoverRatio']:.2f}× the name's own earlier bars "
                         f"(wants <= 1.00×)")
    elif out["higherLow"] is False:
        out["clause"] = "the last 3-bar low is below the prior 3-bar low (no higher low)"
    else:
        out["pass"] = True
        turn_word = (f"{out['turnoverRatio']:.2f}× its own earlier bars"
                     if out["turnoverRatio"] is not None else
                     "unavailable (fewer than three earlier bars to compare)")
        out["clause"] = (f"{out['rangeSeq']} 3-bar sequence, {out['insideCount']} inside bar(s), "
                         f"turnover through the pause {turn_word}")
    return out


def ipo_age_supply_evidence(bars, rules: dict | None = None, *, sessions=None, listed_day=None,
                            episode=None, calendar_verified=False) -> dict:
    """S-50: the age / depth / duration / supply evidence for ONE cohort name.

    Reads ONLY what the existing radar helpers already measure, with the same
    formulas and settings: listing age from the admitted session calendar, the
    depth formula the canonical base read uses, the contraction / tight-run
    durations and the supply-absorption rung. A measurement that cannot be made
    yet is null WITH a reason — never 0, never a default. No type assignment and
    no concept score: shallow/deep/bottom-carving naming and the advanced
    candle-reading concepts stay explanations in the source register, not
    detectors.
    """
    r = rules or IPO_RADAR_RULES
    n = len(bars)
    settings = {key: r.get(key) for key in (
        "windowSessions", "jCurveMinBars", "jCurveMaxBars", "contractBars",
        "flagMinBars", "flagMaxBars", "baseMinBars", "baseMaxDepthPct", "tightRunBars")}
    out = {
        "classifier": {
            "formation": "ipo_radar_pattern + IPO_RADAR_RULES",
            "supply": "ipo_radar_supply + IPO_RADAR_RULES",
            "descriptiveDefinition": "ipo-descriptive-v1.0",
            "episodeDefinition": "ipo-base-episode-v1.0",
            "settings": settings,
        },
        "age": {"sessionsTonight": None, "listed": None, "firstSession": None,
                "lastSession": None, "reason": None},
        "depth": {"depthPct": None, "high": None, "highDate": None,
                  "low": None, "lowDate": None, "reason": None},
        "duration": {"contractingRunBars": None, "tightRunBars": None, "tightRunStart": None,
                     "tightRunEnd": None, "episodeAgeSessions": None, "reason": None},
        "supply": {"pass": None, "clause": None, "insideCount": None, "higherLow": None,
                   "pullbackPct": None, "rangeSeq": None, "turnoverRatio": None,
                   "pauseBars": None, "earlierBars": None, "recentRanges": [],
                   "reason": None},
    }
    if n == 0:
        reason = "no priced session for this name yet in the loaded window"
        for section in ("age", "depth", "duration", "supply"):
            out[section]["reason"] = reason
        return out

    # --- age: exchange sessions from the admitted listing date to the last priced bar
    age = out["age"]
    age["listed"] = listed_day.isoformat() if hasattr(listed_day, "isoformat") else None
    age["firstSession"] = bars[0]["date"].isoformat()
    age["lastSession"] = bars[-1]["date"].isoformat()
    day_list = list(sessions or [])
    if listed_day is None:
        age["reason"] = "the admitted record has no listing date"
    elif not calendar_verified:
        age["reason"] = "exchange-session calendar continuity is not certified by the admitted source"
    elif listed_day not in day_list or bars[-1]["date"] not in day_list:
        age["reason"] = "the listing date or the last priced session is not in the admitted session calendar"
    else:
        age["sessionsTonight"] = day_list.index(bars[-1]["date"]) - day_list.index(listed_day)

    # --- depth: the canonical base read's own formula over the admitted series
    depth = out["depth"]
    highs = [b["h"] for b in bars]
    lows = [b["l"] for b in bars]
    hi, lo = max(highs), min(lows)
    if n < 2:
        depth["reason"] = "fewer than two dated sessions — no base range to measure yet"
    elif not _is_finite(hi) or not _is_finite(lo) or float(hi) <= 0:
        depth["reason"] = "high/low values are not finite — depth cannot be measured"
    else:
        depth["high"] = _ir_round(hi, 2)
        depth["highDate"] = bars[highs.index(hi)]["date"].isoformat()
        depth["low"] = _ir_round(lo, 2)
        depth["lowDate"] = bars[lows.index(lo)]["date"].isoformat()
        depth["depthPct"] = _ir_round((float(hi) - float(lo)) / float(hi) * 100.0, 2)

    # --- duration: the contraction / tight-run reads the radar itself makes
    duration = out["duration"]
    duration["contractingRunBars"] = ipo_radar_contraction_bars(bars, r)
    run = ipo_tight_run(bars, r)
    if run is not None:
        duration["tightRunBars"] = run["bars"]
        duration["tightRunStart"] = bars[run["start"]]["date"].isoformat()
        duration["tightRunEnd"] = bars[run["end"]]["date"].isoformat()
    if episode is not None:
        duration["episodeAgeSessions"] = episode.get("listingAgeSessionsAtFormation")
    if (duration["contractingRunBars"] is None and run is None
            and duration["episodeAgeSessions"] is None):
        duration["reason"] = (f"fewer than {r['contractBars']} dated sessions — "
                              "no contraction or tight-run read yet")

    # --- supply: the canonical rung wholesale, plus its own span counts
    s = ipo_radar_supply(bars, r)
    supply = out["supply"]
    supply["pass"] = bool(s.get("pass"))
    supply["clause"] = s.get("clause")
    supply["insideCount"] = s.get("insideCount")
    supply["higherLow"] = s.get("higherLow")
    supply["pullbackPct"] = s.get("pullbackPct")
    supply["rangeSeq"] = s.get("rangeSeq")
    supply["turnoverRatio"] = s.get("turnoverRatio")
    span = 3
    if run is not None:
        span = max(3, run["bars"])
    if n >= span:
        supply["pauseBars"] = span
        supply["earlierBars"] = n - span
    supply["recentRanges"] = [{"date": b["date"].isoformat(),
                               "rangePct": _ir_round(b.get("rngPct"), 2)} for b in bars[-3:]]
    return out


def ipo_radar_compound_pct(changes, start_idx: int, end_idx: int):
    """Compound a per-session % change list over [start_idx+1 .. end_idx] — the equal-window
    convention the RS rung needs (the name and the benchmark are compounded over the SAME
    span of sessions). None when the span is empty or a value is missing."""
    if changes is None or end_idx <= start_idx:
        return None
    factor, seen = 1.0, 0
    for i in range(start_idx + 1, min(end_idx, len(changes) - 1) + 1):
        v = changes[i]
        if v is None:
            return None
        factor *= 1.0 + float(v) / 100.0
        seen += 1
    return round(100.0 * (factor - 1.0), 2) if seen else None


def ipo_radar_universe_changes(data_by_sym: dict, dates: list, session_day, window: int) -> dict:
    """Per-session median % change across the whole bhavcopy universe — the build's OWN
    benchmark convention (`rrg`/`rs` already use it). The NIFTY 50's closes are not loaded
    by this build, so the frozen `vsNiftyPct` stays null with a reason and this composite
    is what the relative-demand rung can actually measure. Alignment follows the builder's
    existing convention (each symbol's own series is aligned to the window end)."""
    if not dates:
        return {}
    end = None
    for i, d in enumerate(dates):
        if d <= session_day:
            end = i
    if end is None:
        return {}
    width = len(dates)
    out: dict[int, float | None] = {}
    for i in range(max(0, end - window + 1), end + 1):
        vals = []
        for s in data_by_sym.values():
            ch = s.get("changes") or []
            j = i - (width - len(ch))
            if 0 <= j < len(ch) and ch[j] is not None:
                vals.append(ch[j])
        out[i] = float(np.median(vals)) if vals else None
    return out


def _ir_turnover_cr(bar: dict) -> tuple[float | None, str | None]:
    """One session's turnover in ₹ crore + its SOURCE — ('exchange'|'proxy'|None).

    The bhavcopy's TURNOVER_LACS column is the EXCHANGE-REPORTED daily turnover (lakhs)
    and is always preferred. A non-positive reading is NOT an observation (the loader
    writes 0 for a missing column), so it falls back to close × traded quantity — and
    that fallback is returned as `proxy` so the caller can FLAG it, never mix it in
    silently. Both readings missing -> (None, None): unmeasured, never a measured 0.
    """
    t = bar.get("t")
    try:
        t_val = float(t) if t is not None else None
    except (TypeError, ValueError):
        t_val = None
    if t_val is not None and t_val > 0:
        return t_val / 100.0, "exchange"            # lakhs -> crore
    c, v = bar.get("c"), bar.get("v")
    try:
        c_val, v_val = float(c), float(v)
    except (TypeError, ValueError):
        return None, None
    if c_val > 0 and v_val > 0:
        return (c_val * v_val) / 1e7, "proxy"       # ₹ → crore
    return None, None


def ipo_capacity_rule(bars: list, entry, stop, origin: str, *, lot_size=None, capital=None,
                      profile: str = "standard", rules: dict | None = None,
                      lot_source: str | None = None) -> dict:
    """IPO_CAPACITY_RULE — the SEPARATE, FLAGGED, PROVISIONAL tradeability layer.

    Never edits computeLevels: it re-runs the SAME chain on the radar's own levels —
      1. listing day EXCLUDED; three completed post-listing sessions needed;
      2. observedTurnover3 = min(median(the last three non-listing sessions' EXCHANGE-REPORTED
         turnover), the latest session's turnover) — listing day EXCLUDED; null until three
         completed post-listing sessions exist. A session whose exchange reading is missing
         falls back to `close × quantity` ONLY as a flagged proxy (`turnoverSource=proxy`),
         never silently mixed into an exchange reading;
      3. the existing participation cap: capRs = liqCapPct/100 × safeTurnover;
      4. the existing sizing chain: shares = min(risk budget, exposure cap, liquidity
         cap) — the first two need the client's capital, so they read null with a reason
         when the build has none;
      5. the existing cost floor: >= 1 share, >= ₹5,000 committed, round-trip cost
         <= 25% of 1R;
      6. SME: shares floored to whole market lots — no affordable full lot -> Watch.
    RISK (logged): EOD turnover measures PAST trading, not the liquidity available at
    the trigger.
    """
    r = rules or IPO_RADAR_RULES
    out = {
        "name": "IPO_CAPACITY_RULE", "status": "provisional", "basis": "exchange-reported daily turnover",
        "listingDayExcluded": True, "profile": profile,
        "liqCapPct": r["liqCapPct"].get(profile, r["liqCapPct"]["standard"]),
        "sessionsUsed": 0, "observedTurnover3": None, "turnoverSource": None, "turnoverNote": None,
        "safeTurnoverCr": None, "capRs": None, "entryPrice": _ir_round(entry, 2),
        "stopPrice": _ir_round(stop, 2), "riskPerShare": None, "shares": None,
        "sharesLiquidity": None, "sharesRisk": None, "sharesExposure": None,
        "lotSize": lot_size, "lotSource": lot_source, "lots": None,
        "committedRs": None, "roundTripRs": None, "oneRRs": None,
        "stopPct": None, "costFloor": None, "binding": None, "pass": False, "note": None,
        "reason": None,
        "risk": ("EOD turnover measures PAST trading, not the liquidity available at the trigger"
                 + (" — SME lot/auction constraints make that gap especially important" if origin == "sme" else "")),
    }
    non_listing = bars[1:] if bars else []
    out["sessionsUsed"] = len(non_listing)
    if len(non_listing) < r["minNonListingSessions"]:
        out["note"] = (f"fewer than {r['minNonListingSessions']} completed post-listing sessions "
                       f"(n={len(non_listing)}, listing day excluded) — no measured liquidity yet")
        out["reason"] = "fewer than 3 completed post-listing sessions — observedTurnover3 unavailable"
        return out
    # --- observedTurnover3 (P3-08 item 3) — a MEASUREMENT, taken BEFORE the plan-level gate
    # so a name without a pivot still publishes its observed turnover. Exchange-reported
    # first; a proxy only where the exchange reading is missing, and always flagged.
    last3 = non_listing[-3:]
    readings = [_ir_turnover_cr(b) for b in last3]
    if any(v is None for v, _s in readings):
        out["note"] = ("exchange-reported turnover is missing or reported as 0 for at least one of the last "
                       "three post-listing sessions — observedTurnover3 stays null (never a partial median)")
        out["reason"] = "turnover unmeasured for one of the last three sessions"
        return out
    vals = [v for v, _s in readings]
    sources = {s for _v, s in readings}
    safe = min(_ir_median(vals), vals[-1])          # the owner's min(median3, latest), in ₹ crore
    out["observedTurnover3"] = _ir_round(safe, 2)
    out["safeTurnoverCr"] = out["observedTurnover3"]  # frozen contract name — the same number
    out["turnoverSource"] = "exchange" if sources == {"exchange"} else "proxy"
    if out["turnoverSource"] == "proxy":
        out["turnoverNote"] = ("at least one of the last three sessions has no exchange-reported turnover — "
                               "observedTurnover3 is a PROXY (close × traded quantity) and is flagged as such")
    if entry is None or stop is None or entry <= 0 or stop <= 0 or stop >= entry:
        out["note"] = "no measurable plan levels (a pivot above the stop is required) — nothing to size"
        out["reason"] = "no measurable plan levels (a pivot above the stop is required)"
        return out
    out["riskPerShare"] = _ir_round(entry - stop, 2)
    out["stopPct"] = _ir_round((entry - stop) / entry * 100.0, 2)
    out["capRs"] = _ir_round(safe * 1e7 * out["liqCapPct"] / 100.0, 0)
    shares_liq = int(math.floor(out["capRs"] / entry)) if out["capRs"] and entry > 0 else 0
    out["sharesLiquidity"] = shares_liq
    if capital:
        risk_rupees = float(capital) * 0.02
        out["sharesRisk"] = int(max(0, math.floor(risk_rupees / (entry - stop))))
        out["sharesExposure"] = int(max(0, math.floor(float(capital) * 0.25 / entry)))
    else:
        out["note"] = ("capital is a client setting (STATE.capital) — the risk and exposure caps are computed "
                       "client-side by computeLevels; this layer publishes the liquidity cap and its cost-floor test")
    caps = [x for x in (out["sharesRisk"], out["sharesExposure"], shares_liq) if x is not None]
    shares = int(min(caps)) if caps else 0
    if lot_size:
        lots = int(shares // lot_size)
        out["lots"] = lots
        out["shares"] = lots * int(lot_size)
        if lots < 1:
            out["note"] = (f"the cap buys {shares} share(s) — under one full {lot_size}-share market lot; "
                           f"no affordable full lot: Watch")
            out["reason"] = "no affordable full lot"
            out["status"] = "no-affordable-lot"
            out["pass"] = False
            return out
    else:
        out["shares"] = shares
        if origin == "sme":
            out["note"] = ("SME lot size is not in the payload — the whole-lot floor is NOT applied; "
                           "an SME name stays Watch until the lot size and trading mode are known")
            out["reason"] = "SME market lot unknown — whole-lot floor not applied, so the name stays Watch"
            out["status"] = "lot-unknown"
            out["pass"] = False
            return out
    committed = (out["shares"] or 0) * entry
    one_r = (out["shares"] or 0) * (entry - stop)
    round_trip = r["costRoundTrip"] * committed
    out["committedRs"] = _ir_round(committed, 0)
    out["roundTripRs"] = _ir_round(round_trip, 0)
    out["oneRRs"] = _ir_round(one_r, 0)
    fails = ((out["shares"] or 0) < 1 or committed < r["minPositionValue"]
             or (one_r > 0 and round_trip > r["costMaxShareOfOneR"] * one_r))
    out["costFloor"] = "pass" if not fails else "fail"
    out["pass"] = not fails
    if not out["pass"] and not out["note"]:
        if (out["shares"] or 0) < 1:
            out["note"] = f"the {out['liqCapPct']}% participation cap buys less than one share — too thin to size"
            out["reason"] = "the participation cap buys less than one share"
        elif committed < r["minPositionValue"]:
            out["note"] = (f"the position is ₹{committed:,.0f} — under the ₹{r['minPositionValue']:,.0f} "
                           f"cost-viability floor")
            out["reason"] = f"position under the ₹{r['minPositionValue']:,.0f} cost-viability floor"
        else:
            out["note"] = (f"round-trip costs ₹{round_trip:,.0f} are over "
                           f"{r['costMaxShareOfOneR'] * 100:.0f}% of 1R (₹{one_r:,.0f})")
            out["reason"] = (f"round-trip cost over {r['costMaxShareOfOneR'] * 100:.0f}% of 1R")
    elif out["pass"] and not out["note"]:
        out["note"] = (f"safe turnover ₹{out['safeTurnoverCr']:,.2f}cr → {out['liqCapPct']}% cap ₹"
                       f"{out['capRs'] / 1e5:,.1f}L → {out['shares']:,} share(s), cost floor pass "
                       f"(the participation CAP ceiling only — never a size to trade)")
    out["binding"] = ("liquidity" if (out["sharesRisk"] is None or shares_liq <= out["sharesRisk"])
                      else ("risk" if out["sharesRisk"] <= (out["sharesExposure"] or 0) else "exposure"))
    return out


def ipo_rank_key(stage: str, evidence: dict) -> tuple:
    """The watch-first ordering from the addendum's ranking section — NOT one opaque score.

    Order: the ladder tier (Watch first) -> fewer penalties -> an actual defended pivot ->
    contraction over >= 3 bars -> own-stock demand + since-listing RS -> a shorter pivot
    distance -> sufficient measured turnover. Every component is exposed in
    `rankEvidence`; the first blocking reason rides on the row itself.
    """
    ev = evidence or {}
    demand_owner = ev.get("ownDemandPct")
    demand_rs = ev.get("sinceListingRsPct")
    measured = [v for v in (demand_owner, demand_rs) if v is not None]
    demand = sum(measured) if measured else None
    dist = ev.get("distancePct")
    return (
        IPO_RADAR_STAGE_TIER.get(stage, 9),
        len(ev.get("penalties") or []),
        0 if ev.get("pivotDefended") else 1,
        -(ev.get("contractionBars") or 0),
        0 if demand is not None else 1,
        -(demand if demand is not None else 0.0),
        abs(dist) if dist is not None else 1e9,
        0 if ev.get("turnoverOk") is True else 1,
    )


def ipo_radar_discovery_row(discovery: dict, age, session_day, rules: dict | None = None,
                            new_arrival: bool = False) -> dict:
    """A non-tradable discovery row: identity known, no price row tonight, NO candle ever
    fabricated. It stays visible in `fresh` (discovery is the point) and never ranks."""
    r = rules or IPO_RADAR_RULES
    return {
        "symbol": discovery.get("symbol"),
        "origin": discovery.get("ipoOrigin") or "mainboard",
        "mapped": False,
        "listed": discovery.get("listingDay"),
        "ageSessions": age,
        "identityState": discovery.get("ipoIdentityState"),
        "issuePrice": discovery.get("issuePrice"),
        "listingDayClose": discovery.get("listingDayClose"),
        "firstClose": None,
        "sinceFirstClosePct": None,
        "vsNiftyPct": None,
        "positiveCloses": None,
        "closeLocation": None,
        "turnover3dCr": None,
        "microchart": [],
        "stage": "Discovered",
        "lamp": "amber",
        "pattern": {"state": "No candles", "nearMiss": False, "failedClause": None,
                    "pivot": None, "stop": None, "distancePct": None, "distanceRangeMult": None},
        "stages": [
            {"name": "Discover", "pass": True,
             "clause": f"identity file lists {discovery.get('key')} (state {discovery.get('ipoIdentityState')})",
             "value": f"age {age} session(s) of the 0-{r['windowSessions']} window · not in the price universe"},
            {"name": "Early demand", "pass": False,
             "clause": "no price row tonight — no candle is fabricated for a discovery",
             "value": "unavailable"},
            {"name": "Formation", "pass": False, "clause": "unmapped — no bars to read", "value": "unavailable"},
            {"name": "Supply absorption", "pass": False, "clause": "unmapped — no bars to read", "value": "unavailable"},
            {"name": "Relative demand", "pass": False, "clause": "unmapped — no bars to read", "value": "unavailable"},
            {"name": "Pivot/extension", "pass": False, "clause": "no controlled entry without candles", "value": "unavailable"},
            {"name": "Tradeability", "pass": False, "clause": "not tradable in this build", "value": "unavailable"},
        ],
        "rank": None,
        "rankEvidence": {"pivotDefended": False, "contractionBars": None, "ownDemandPct": None,
                         "sinceListingRsPct": None, "turnoverOk": None, "penalties": []},
        "firstSeenAt": discovery.get("firstSeenAt"),
        "newArrival": bool(new_arrival),
        "whyHere": (f"day {age} of {r['windowSessions']} · discovered by identity "
                    f"({discovery.get('ipoIdentityState')}) · not tradable: {discovery.get('why')}"),
        "whyNotReady": f"not in the price universe: {discovery.get('why')}",
        "blockingReason": "unmapped",
        "evidence": {"unmapped": True, "bhavcopySeries": discovery.get("bhavcopySeries")},
        "vsNiftyReason": ("the benchmark for this row is unavailable — the name has no candles, so the "
                          "equal-window return cannot be measured"),
        "vsUniversePct": None,
        # + P3-08 item 3 (additive): a non-tradable discovery carries NO turnover and NO lot —
        # null with the reason, never a fabricated reading (no candle exists for this name).
        "observedTurnover3": None,
        "turnoverSource": None,
        "lotSize": None,
        "tradeability": {
            "rule": "IPO_CAPACITY_RULE", "status": "not-tradable", "provisional": True,
            "readyDisabled": True, "observedTurnover3": None, "turnoverSource": None,
            "turnoverNote": None, "capPct": None, "capRs": None, "lotSize": None,
            "lotSource": None, "lots": None, "shares": None, "sessionsUsed": 0, "pass": False,
            "reason": ("not tradable in this build: no price row for this symbol, so no candle and no "
                       "measured turnover"),
            "note": discovery.get("why"),
        },
    }


def ipo_radar_row(row: dict, sym_series: dict, *, identity_rec, session_day, dates,
                  universe_changes, new_arrival, rules: dict | None = None,
                  lot_size=None, lot_source=None, capital=None) -> dict:
    """ONE RadarRow (the contract's frozen key set) for a mapped fresh name.

    Reads only the name's own bars plus the row's own published fields; every
    measurement that cannot be made yet is null WITH a reason — never 0.
    """
    r = rules or IPO_RADAR_RULES
    sym = row.get("s")
    origin = row.get("ipoOrigin") or "mainboard"
    ident_state = row.get("ipoIdentityState")
    listed_iso = row.get("listed") or None
    listed_day = None
    if listed_iso:
        try:
            listed_day = dt.date.fromisoformat(str(listed_iso)[:10])
        except ValueError:
            listed_day = None
    age = row.get("listedSessions")
    bars = ipo_radar_bars(sym_series or {}, listed_day, session_day)
    n = len(bars)
    first_close = _ir_round(bars[0]["c"], 2) if bars else None
    last_close = _ir_round(bars[-1]["c"], 2) if bars else None
    px = row.get("px") if isinstance(row.get("px"), (int, float)) else last_close
    pattern = ipo_radar_pattern(bars, r)
    supply = ipo_radar_supply(bars, r)
    pivot, stop = pattern.get("pivot"), pattern.get("stop")

    # --- relative demand: equal windows. The NIFTY 50 is NOT loaded by this build,
    # so the frozen vsNiftyPct stays null with a reason and the build's own composite
    # benchmark is what can actually be measured (+delta `vsUniversePct`).
    i0 = i1 = None
    if bars:
        try:
            i0 = dates.index(bars[0]["date"])
            i1 = dates.index(bars[-1]["date"])
        except ValueError:
            i0 = i1 = None
    univ_series = [universe_changes.get(i) for i in range(len(dates))] if universe_changes else None
    bench = ipo_radar_compound_pct(univ_series, i0, i1) if (i0 is not None and i1 is not None) else None
    # the name's own equal-window return: from its FIRST EOD close to tonight (never the
    # issue-price return, which is the separate first-close premium on the early rung)
    own_ret = _ir_round((bars[-1]["c"] / bars[0]["c"] - 1.0) * 100.0, 2) if n >= 2 else None
    since_first = _ir_round((bars[-1]["c"] / bars[0]["c"] - 1.0) * 100.0, 2) if n >= 1 else None
    vs_universe = (_ir_round(own_ret - bench, 2)
                   if (own_ret is not None and bench is not None) else None)

    # --- pivot / extension (K1.2's first valid inside-bar / tight-area high+low)
    distance_pct = None
    if pivot and px:
        distance_pct = _ir_round((px - pivot) / pivot * 100.0, 2)
    adr = row.get("adr20") if isinstance(row.get("adr20"), (int, float)) else None
    unit_pct = adr if (adr and adr > 0) else pattern.get("rangeMedianPct")
    unit_name = "ADR" if (adr and adr > 0) else "median daily range"
    distance_unit_mult = _ir_round(distance_pct / unit_pct, 2) if (distance_pct is not None and unit_pct) else None
    extended = bool(distance_pct is not None and distance_pct > 0
                    and distance_unit_mult is not None and distance_unit_mult > r["extendedMult"])

    # --- IPO_CAPACITY_RULE (separate, flagged, provisional)
    entry = _ir_round(pivot if pivot else px, 2)
    capacity = ipo_capacity_rule(bars, entry, stop, origin, lot_size=lot_size,
                                 capital=capital, rules=r, lot_source=lot_source)

    # --- the penalties the ranking subtracts (each one a measured number)
    penalties: list[str] = []
    for uc in pattern.get("upperCircuitDays") or []:
        penalties.append(f"upper circuit {uc['date']}")
    lower_tail = sum(1 for b in bars if b["clLoc"] is not None and b["clLoc"] < r["lowerTailFrac"])
    if lower_tail >= r["lowerTailMin"]:
        penalties.append(f"{lower_tail} closes in the lower third of the bar (lower-tail churn)")
    gaps = [b for b in bars[1:] if b["prev"] and b["o"] > b["prev"] * (1.0 + r["gapPct"] / 100.0)]
    for g in gaps[:2]:
        penalties.append(f"gap {g['date'].isoformat()} "
                         f"+{_ir_round((g['o'] / g['prev'] - 1.0) * 100.0, 1)}%")
    floor = bars[0]["l"] if bars else None
    broke_floor = bool(floor and bars and bars[-1]["c"] < floor)
    if broke_floor:
        penalties.append(f"listing-day low ₹{floor:,.2f} broken (close ₹{bars[-1]['c']:,.2f})")
    half_line = (bars[0]["h"] + bars[0]["l"]) / 2.0 if bars else None
    if half_line and bars and bars[-1]["c"] < half_line:
        penalties.append(f"below the 50% line of the first session's range (₹{half_line:,.2f})")
    if (since_first is not None and since_first > r["largeGainPct"]
            and (pattern.get("contractionBars") or 0) < r["contractBars"]):
        penalties.append(f"gain +{since_first}% with no {r['contractBars']}-bar pause")
    if "CIRCUIT_LADDER" in (row.get("hazards") or []):
        penalties.append("circuit-ladder hazard on the row")

    # --- the tight area's defence: no close under the run's low after it formed
    pivot_defended = bool(pivot is not None)
    if pivot_defended:
        run = ipo_tight_run(bars, r)
        end = run["end"] if run else n - 1
        for k in range(end + 1, n):
            if bars[k]["c"] < stop:
                pivot_defended = False
                break
        if stop is not None and bars and bars[-1]["c"] < stop:
            pivot_defended = False

    # --- last-session circuit read (execution check, never an entry signal)
    last = bars[-1] if bars else None
    last_locked = bool(last and last["chg"] is not None and last["chg"] >= r["upperCircuitPct"]
                       and last["c"] >= r["upperCircuitCloseFrac"] * last["h"])

    # --- gates + the ladder (first match wins)
    early_pass = n >= 1 and first_close is not None
    formation_pass = pattern["state"] in ("J-curve watch", "IPO-flag watch", "Base watch")
    supply_pass = bool(supply.get("pass"))
    pivot_pass = pivot is not None
    trade_pass = bool(capacity.get("pass"))
    unsafe_reasons = []
    if row.get("isT2T"):
        unsafe_reasons.append("a trade-to-trade (T2T) tape — the existing execution gates refuse it")
    if str(row.get("circuit") or "").upper() == "UC_RISK":
        unsafe_reasons.append("the row's circuit read is UC_RISK (at/through the upper band)")
    if last_locked:
        unsafe_reasons.append(f"tonight locked at the upper band ({last['chg']:+.2f}% closing on the high)")
    if capacity.get("stopPct") is not None and capacity["stopPct"] > r["refuseStopPct"]:
        unsafe_reasons.append(f"the stop is {capacity['stopPct']}% of price — over the "
                              f"{r['refuseStopPct']:.0f}% refusal ceiling")
    invalidated = (f"the first session's low ₹{floor:,.2f} is broken (close ₹{bars[-1]['c']:,.2f})"
                   if (broke_floor and not unsafe_reasons) else None)

    if ident_state == "conflict":
        stage, blocking, lamp = "Identity conflict", "identityConflict", "red"
        why_not = "the identity file's listing date disagrees with our master (state conflict) — not tradable until resolved"
    elif unsafe_reasons:
        stage, blocking, lamp = "Unsafe", "executionCheck", "red"
        why_not = "unsafe tape: " + "; ".join(unsafe_reasons[:2])
    elif invalidated:
        stage, blocking, lamp = "Invalidated", "invalidated", "red"
        why_not = invalidated
    elif not pivot_pass:
        stage, blocking, lamp = "No controlled entry yet", "noPivot", "amber"
        why_not = (f"no controlled entry yet: {pattern['failedClause'] or pattern['state']}")
    elif extended:
        stage, blocking, lamp = "Extended", "extended", "amber"
        why_not = (f"extended: {distance_pct:+.2f}% ({distance_unit_mult:.2f}× the {unit_name}) past the pivot "
                   f"₹{pivot:,.2f} — no chase entry; it re-arms on a new pause")
    elif early_pass and formation_pass and supply_pass and trade_pass:
        stage, blocking, lamp = "Watch", "readyDisabled", "amber"
        why_not = ("Ready is disabled this round: a verified identity, >= 3 priced sessions, a valid K1.2 "
                   "pattern/pivot/stop and the IPO_CAPACITY_RULE all pass, but the rule is provisional and has "
                   "not been validated on point-in-time IPO replays")
    elif not early_pass:
        stage, blocking, lamp = "Discovered", "warmUp", "amber"
        why_not = "discovered only: no priced session yet for this name"
    else:
        stage, lamp = "Developing", "amber"
        if not formation_pass:
            blocking, why_not = "formation", f"no completion read: {pattern['failedClause'] or pattern['state']}"
        elif not supply_pass:
            blocking, why_not = "supply", f"the pause has not absorbed supply: {supply['clause']}"
        else:
            blocking, why_not = "tradeability", f"tradeability: {capacity['note']}"

    # --- stages: one entry per rung, in order (Discover -> ... -> Tradeability)
    first_premium = None
    issue_px = row.get("issuePrice") if isinstance(row.get("issuePrice"), (int, float)) else None
    ldc = row.get("listingDayClose") if isinstance(row.get("listingDayClose"), (int, float)) else None
    if issue_px and ldc:
        first_premium = _ir_round((ldc / issue_px - 1.0) * 100.0, 2)
    positive_closes = sum(1 for b in bars[1:] if b["chg"] is not None and b["chg"] > 0) if bars else None
    # turnover observed 3d = the IPO_CAPACITY_RULE's observedTurnover3 (P3-08 item 3): the
    # owner's min(median of the last three POST-LISTING sessions' exchange-reported turnover,
    # the latest session) — listing day excluded, null until three such sessions exist. ONE
    # formula, computed once inside the capacity layer, so the display and the sizing can
    # never disagree. Contract delta: this field previously carried a bare 3-session median.
    turnover3d = capacity.get("observedTurnover3")
    stages = [
        {"name": "Discover", "pass": True,
         "clause": (f"identity file lists {identity_rec.get('key')} (state {ident_state})"
                    if identity_rec else f"our listing master lists {listed_iso} (not in the identity file)"),
         "value": f"age {age} session(s) of the 0-{r['windowSessions']} window · origin {origin}"},
        {"name": "Early demand", "pass": bool(early_pass),
         "clause": "at least one EOD close since listing",
         "value": (f"first-close premium {_ir_fmt(first_premium, 1, '%')} · since first close "
                   f"{_ir_fmt(since_first, 2, '%')} · {_ir_fmt(positive_closes, 0)}/{n - 1} positive closes · "
                   f"close-location {_ir_fmt(bars[-1]['clLoc'] if bars else None, 2)} · turnover tonight "
                   f"{_ir_fmt((bars[-1]['t'] / 100.0) if bars and bars[-1]['t'] is not None else None, 2, 'cr')}")},
        {"name": "Formation", "pass": bool(formation_pass),
         "clause": (pattern["failedClause"] or f"{pattern['state']} (contraction {_ir_fmt(pattern['contractionBars'], 0)} bar(s), "
                                                f"{_ir_fmt(pattern['insideCount'], 0)} inside bar(s))"),
         "value": (f"{pattern['state']} · advance {_ir_fmt(pattern['advancePct'], 1, '%')} · held "
                   f"{_ir_fmt(pattern['holdPct'], 0, '%')} · median range {_ir_fmt(pattern['rangeMedianPct'], 2, '%')}")},
        {"name": "Supply absorption", "pass": bool(supply_pass),
         "clause": supply["clause"],
         "value": (f"ranges {[v for v in (supply['rangePct'] or [])[-5:]]} · {_ir_fmt(supply['insideCount'], 0)} inside "
                   f"bar(s) · pullback from the high {_ir_fmt(supply['pullbackPct'], 2, '%')} · higher low "
                   f"{supply['higherLow'] if supply['higherLow'] is not None else 'unavailable'} · turnover through the "
                   f"pause {'unavailable' if supply['turnoverRatio'] is None else str(supply['turnoverRatio']) + '×'} "
                   f"its own earlier bars")},
        {"name": "Relative demand", "pass": vs_universe is not None,
         "clause": ("since-listing return minus the benchmark over the SAME session span "
                    f"({r['benchmark']})"),
         "value": (f"own {_ir_fmt(own_ret, 2, '%')} · benchmark {_ir_fmt(bench, 2, '%')} · relative "
                   f"{_ir_fmt(vs_universe, 2, 'pp')} · NIFTY 50 unavailable (not loaded by this build)")},
        {"name": "Pivot/extension", "pass": bool(pivot_pass),
         "clause": ("K1.2's first valid inside-bar / tight-area high+low ("
                    + (f"found: the tight run over {_ir_fmt((ipo_tight_run(bars, r) or {}).get('bars'), 0)} bar(s))"
                       if pivot is not None else f"no tight run yet in {n} bar(s))")),
         "value": ((f"pivot ₹{_ir_fmt(pivot, 2)} · stop ₹{_ir_fmt(stop, 2)} · distance "
                    f"{_ir_fmt(distance_pct, 2, '%')} = {_ir_fmt(distance_unit_mult, 2)}× the {unit_name} · "
                    f"{'extended — no chase entry' if extended else 'inside the entry zone'}")
                   if pivot is not None else
                   f"no controlled entry yet — {pattern['failedClause'] or pattern['state']}")},
        {"name": "Tradeability", "pass": bool(trade_pass),
         "clause": ("IPO_CAPACITY_RULE (provisional): participation cap on EXCHANGE-REPORTED turnover, then the "
                    "existing risk/exposure/cost-floor checks"),
         "value": (f"{capacity['note']} · {capacity['status']}"
                   + (f" · {capacity['lots']} lot(s) of {capacity['lotSize']}" if capacity.get("lots") is not None else ""))},
    ]

    micro = [[_ir_round(b["o"], 2), _ir_round(b["h"], 2), _ir_round(b["l"], 2), _ir_round(b["c"], 2)]
             for b in bars[-5:]]
    evidence = {
        "contractionBars": pattern.get("contractionBars"),
        "insideCount": pattern.get("insideCount"),
        "rangeMedianPct": pattern.get("rangeMedianPct"),
        "advancePct": pattern.get("advancePct"),
        "holdPct": pattern.get("holdPct"),
        "upperCircuitDays": pattern.get("upperCircuitDays"),
        "vRecovery": pattern.get("vRecovery"),
        "rangeSeq": supply.get("rangeSeq"),
        "pullbackPct": supply.get("pullbackPct"),
        "higherLow": supply.get("higherLow"),
        "turnoverRatio": supply.get("turnoverRatio"),
        "distanceUnit": unit_name,
        "distanceUnitMult": distance_unit_mult,
        "extended": extended,
        "lastLocked": last_locked,
        "unsafeReasons": unsafe_reasons,
        "bench": bench,
        "ownReturnPct": own_ret,
        "sessions": n,
        "capacity": capacity,
    }
    return {
        "symbol": sym,
        "origin": origin,
        "mapped": True,
        "listed": listed_iso,
        "ageSessions": age,
        "identityState": ident_state,
        "issuePrice": issue_px,
        "listingDayClose": ldc,
        "firstClose": first_close,
        "sinceFirstClosePct": since_first,
        "vsNiftyPct": None,                                  # frozen: never a fabricated 0
        "positiveCloses": positive_closes,
        "closeLocation": (_ir_round(bars[-1]["clLoc"], 2) if bars else None),
        "turnover3dCr": turnover3d,
        "microchart": micro,
        "positionMap": ipo_radar_position_data(bars, session_day=session_day),
        "stage": stage,
        "lamp": lamp,
        "pattern": {"state": pattern["state"], "nearMiss": pattern["nearMiss"],
                    "failedClause": pattern["failedClause"], "pivot": pivot, "stop": stop,
                    "distancePct": distance_pct,
                    # the contract's unit here is median-range multiples, null under 3 bars
                    "distanceRangeMult": (_ir_round(distance_pct / pattern["rangeMedianPct"], 2)
                                          if (distance_pct is not None and pattern.get("rangeMedianPct")
                                              and n >= 3) else None)},
        "stages": stages,
        "rank": None,                                        # assigned lane-by-lane below
        "rankEvidence": {"pivotDefended": pivot_defended,
                         "contractionBars": pattern.get("contractionBars"),
                         "ownDemandPct": since_first,
                         "sinceListingRsPct": vs_universe,
                         "turnoverOk": capacity.get("pass"),
                         "penalties": penalties},
        "firstSeenAt": (identity_rec or {}).get("firstSeenAt"),
        "newArrival": bool(new_arrival and identity_rec),
        "whyHere": (f"day {age} of {r['windowSessions']} · since first close {_ir_fmt(since_first, 2, '%')} · "
                    f"{_ir_fmt(positive_closes, 0)}/{n - 1} positive closes · {pattern['state']} · "
                    + (f"pivot ₹{_ir_fmt(pivot, 2)} ({_ir_fmt(distance_pct, 2, '%')} from the close, "
                       f"{_ir_fmt(distance_unit_mult, 2)}× the {unit_name}), defended"
                       if pivot is not None else "no controlled entry yet")
                    + f" · turnover observed 3d {_ir_fmt(turnover3d, 2, 'cr')}"),
        "whyNotReady": why_not,
        "blockingReason": blocking,
        "evidence": evidence,
        # + contract deltas (additive; see the report)
        "vsNiftyReason": ("the NIFTY 50 close series is not loaded by this build, so the equal-window "
                          "relative return cannot be measured against it — null, never 0"),
        "vsUniversePct": vs_universe,
        # + P3-08 item 3 (additive): the fresh-IPO tradeability fields the UI consumes later.
        # The rule is PROVISIONAL and `readyDisabled` is always true for a fresh name.
        "observedTurnover3": capacity.get("observedTurnover3"),
        "turnoverSource": capacity.get("turnoverSource"),
        "lotSize": capacity.get("lotSize"),
        "tradeability": {
            "rule": "IPO_CAPACITY_RULE", "status": capacity.get("status"),
            "provisional": True, "readyDisabled": True,
            "observedTurnover3": capacity.get("observedTurnover3"),
            "turnoverSource": capacity.get("turnoverSource"),
            "turnoverNote": capacity.get("turnoverNote"),
            "capPct": capacity.get("liqCapPct"), "capRs": capacity.get("capRs"),
            "lotSize": capacity.get("lotSize"), "lotSource": capacity.get("lotSource"),
            "lots": capacity.get("lots"), "shares": capacity.get("shares"),
            "sessionsUsed": capacity.get("sessionsUsed"),
            "pass": capacity.get("pass"), "reason": capacity.get("reason"),
            "note": capacity.get("note"),
        },
    }


def ipo_radar_block(rows: list[dict], data_by_sym: dict, dates: list, session_day,
                    ipo_ident: dict | None, ipo_block: dict | None,
                    rules: dict | None = None, lot_sizes: dict | None = None,
                    capital=None) -> dict | None:
    """Assemble the FROZEN payload.ipoRadar block: the funnel rows (newest listing first),
    the two lanes ranked separately, and the audit. Returns None when the identity layer is
    absent — the caller then omits the key entirely (the UI's only check)."""
    r = rules or IPO_RADAR_RULES
    recs = (ipo_ident or {}).get("rows") or {}
    # market lots (P3-08 item 3): the local masters are the only lot source we hold — see
    # ipo_market_lots(). An SME name's lot is UNKNOWN (SME_EQUITY_L.csv has no market-lot
    # column), so it reads null, its whole-lot floor is not applied and it stays Watch.
    if lot_sizes:
        master_lots, lot_audit = dict(lot_sizes), {"override": True}
    else:
        master_lots, lot_audit = ipo_market_lots()
    ident_first_seen = (ipo_ident or {}).get("firstSeenAt")
    ingested_at = (ipo_ident or {}).get("ingestedAt")
    new_arrival_ingest = bool(ident_first_seen and ingested_at
                              and str(ident_first_seen)[:10] == str(ingested_at)[:10])
    ordinals = [d.toordinal() for d in dates]

    # --- who is fresh: a known listing date inside the 0..windowSessions window
    fresh_rows: list[dict] = []
    for row in rows:
        if row.get("etf"):
            continue
        age = row.get("listedSessions")
        if age is None or age > r["windowSessions"]:
            continue
        fresh_rows.append(row)

    # --- the benchmark: ONE pass, only when a row can use it
    universe_changes = {}
    if any(len((data_by_sym.get(row.get("s")) or {}).get("dates") or []) >= 2 for row in fresh_rows):
        universe_changes = ipo_radar_universe_changes(data_by_sym, dates, session_day,
                                                      r["windowSessions"] + 1)

    out_rows: list[dict] = []
    for row in fresh_rows:
        sym = row.get("s")
        rec = recs.get(sym)
        lot, lot_src = ipo_lot_for(sym, row.get("ipoOrigin"), master_lots)
        out_rows.append(ipo_radar_row(
            row, data_by_sym.get(sym) or {}, identity_rec=rec, session_day=session_day, dates=dates,
            universe_changes=universe_changes, new_arrival=new_arrival_ingest, rules=r,
            lot_size=lot, lot_source=lot_src, capital=capital))

    # --- non-tradable discoveries (identity known, no price row tonight, NO candles)
    traded = {row.get("s") for row in rows}
    seen = set(traded)
    for d in (ipo_block or {}).get("discoveries") or []:
        sym = d.get("symbol")
        ld = d.get("listingDay")
        if not sym or sym in seen or not ld:
            continue
        try:
            age = sessions_since_listing(dt.date.fromisoformat(ld), dates, ordinals)
        except ValueError:
            age = None
        if age is None or age > r["windowSessions"]:
            continue
        seen.add(sym)
        out_rows.append(ipo_radar_discovery_row(
            d, age, session_day, r,
            new_arrival=bool(new_arrival_ingest and d.get("firstSeenAt")
                             and str(d.get("firstSeenAt"))[:10] == str(ingested_at)[:10])))

    # --- newest listing first (the click/audit list)
    out_rows.sort(key=lambda x: (str(x.get("listed") or ""), str(x.get("symbol") or "")), reverse=True)

    # --- rank WITHIN each lane; at most 3 sound rows per lane
    lanes = {}
    for lane in ("mainboard", "sme"):
        lane_rows = [x for x in out_rows if x.get("origin") == lane]
        rankable = [x for x in lane_rows if x.get("mapped")]
        rankable.sort(key=lambda x: ipo_rank_key(x.get("stage"), x.get("rankEvidence") or {}))
        for i, x in enumerate(rankable, start=1):
            x["rank"] = i
        sound = [x for x in rankable if x.get("stage") not in IPO_RADAR_RED_STAGES]
        note = None
        if not sound:
            unmapped = [x for x in lane_rows if not x.get("mapped")]
            if rankable:
                note = (f"no sound row tonight: all {len(rankable)} ranked name(s) read "
                        f"unsafe / invalidated / identity-conflict — nothing is padded in")
            elif unmapped:
                note = (f"no rankable row: {len(unmapped)} fresh name(s) discovered by identity are outside the "
                        f"loaded price universe (NSE SME series SM/ST, no candles) — discovery only, never a candle")
            else:
                note = "no fresh name in this lane"
        lanes[lane] = {
            "label": "Mainboard" if lane == "mainboard" else "SME",
            "count": len(rankable),
            "rows": [x["symbol"] for x in sound[:3]],
            "note": note,
        }
    lane_rows_by_symbol = {x["symbol"]: x for x in out_rows}
    for lane, spec in lanes.items():
        spec["rows"] = [lane_rows_by_symbol[s] for s in spec["rows"]]

    stages_tally: dict[str, int] = {}
    for x in out_rows:
        stages_tally[x["stage"]] = stages_tally.get(x["stage"], 0) + 1
    mapped_n = sum(1 for x in out_rows if x.get("mapped"))
    audit = {
        "freshNames": len(out_rows),
        "mapped": mapped_n,
        "unmapped": len(out_rows) - mapped_n,
        "mainboard": sum(1 for x in out_rows if x.get("origin") == "mainboard"),
        "sme": sum(1 for x in out_rows if x.get("origin") == "sme"),
        "ready": 0,                    # Ready stays DISABLED for fresh names this round — always 0
        "watch": stages_tally.get("Watch", 0),
        "extended": stages_tally.get("Extended", 0),
        "unsafe": stages_tally.get("Unsafe", 0),
        "identityConflict": stages_tally.get("Identity conflict", 0),
        "invalidated": stages_tally.get("Invalidated", 0),
        "noPivot": stages_tally.get("No controlled entry yet", 0),
        "developing": stages_tally.get("Developing", 0),
        "discovered": stages_tally.get("Discovered", 0),
        # P3-08 item 3: the lot coverage of this build's fresh rows (a null lot means the
        # whole-lot floor could not be applied — the name stays Watch).
        "lotKnown": sum(1 for x in out_rows if x.get("mapped") and x.get("lotSize")),
        "lotUnknown": sum(1 for x in out_rows if x.get("mapped") and not x.get("lotSize")),
        "lotMasterRows": lot_audit.get("equityMasterLotRows"),
        "lotSmeMasterHasColumn": bool(lot_audit.get("smeMasterHasLotColumn")),
        "observedTurnover3Known": sum(1 for x in out_rows if x.get("observedTurnover3") is not None),
        "observedTurnover3Proxy": sum(1 for x in out_rows if x.get("turnoverSource") == "proxy"),
    }
    audit["stages"] = stages_tally
    audit["lanesRows"] = {k: len(v["rows"]) for k, v in lanes.items()}
    audit["lanesCount"] = {k: v["count"] for k, v in lanes.items()}
    print(f"ipoCapacity: market lots — {lot_audit.get('equityMasterLotRows')} symbol(s) with a lot in "
          f"EQUITY_L.csv MARKET LOT · SME master has a market-lot column: "
          f"{bool(lot_audit.get('smeMasterHasLotColumn'))} · fresh mapped rows with a known lot "
          f"{audit['lotKnown']}, lot unknown {audit['lotUnknown']} (lotSize null there: the whole-lot floor is "
          f"NOT applied and the name stays Watch) · observedTurnover3 measured on "
          f"{audit['observedTurnover3Known']} row(s), proxy on {audit['observedTurnover3Proxy']}")
    result = {
        "schema": 1,
        "session": session_day.isoformat(),
        "windowSessions": r["windowSessions"],
        "readyEnabled": False,
        "capacityRule": {
            "name": "IPO_CAPACITY_RULE",
            "status": "provisional",
            "basis": "exchange-reported daily turnover",
            "listingDayExcluded": True,
            "formula": "safeTurnover = min(median(last three non-listing sessions), latest session turnover)",
            "note": ("Liquidity is capped by the SMALLER of the last three non-listing sessions' "
                     "exchange-reported turnover and tonight's; provisional, never validated on "
                     "point-in-time IPO replays."),
        },
        "laneOrder": ["mainboard", "sme"],
        "lanes": lanes,
        "fresh": out_rows,
        "audit": audit,
        # + contract deltas
        "benchmark": {"name": r["benchmark"],
                      "nifty50": None,
                      "reason": ("the NIFTY 50 close series is not loaded by this build — vsNiftyPct is null "
                                 "with a reason, never 0; the ranking reads vsUniversePct")},
        "newArrivalBasis": ("the snapshot that introduced a name was first ingested on the build day "
                            "(`shaFirstSeen` in design/data/ipo_identity_ingest_state.json), so the pulse fires "
                            "on the first day a snapshot is used and stays identical across same-day rebuilds"),
        "readyDisabledReason": ("Ready stays DISABLED until IPO_CAPACITY_RULE is validated on point-in-time IPO "
                                "replays including next-session fills and circuits (owner call 2026-09-23)"),
    }
    lifecycle_rules = json.dumps(r, sort_keys=True, separators=(",", ":"), default=str)
    lifecycle = build_ipo_lifecycle_cohort(
        ipo_ident, data_by_sym, dates, session_day,
        discovery_rows=(ipo_block or {}).get("discoveries") or [], market_rows=rows, rules=r)
    radar_by_symbol = {row.get("symbol"): row for row in out_rows}
    for row in lifecycle:
        source_row = radar_by_symbol.get(row["symbol"])
        if source_row:
            row["pattern"] = source_row.get("pattern")
            row["stage"] = source_row.get("stage") or row["stage"]
            row["origin"] = source_row.get("origin") or row.get("origin")
            row["mapped"] = source_row.get("mapped", row["mapped"])
    result["cohort"] = lifecycle
    result["lifecycleDefinition"] = {
        "id": "ipo-descriptive-v1.0", "researchOnly": True,
        "episodeDefinition": "ipo-base-episode-v1.0",
        "episodeBoundary": "First qualifying canonical Base watch observation freezes levels; the uninterrupted run is one episode; a later run after leaving Base watch may form a new episode. Newest episode is the summary; all remain in detail.",
        "rulesSha256": hashlib.sha256(lifecycle_rules.encode("utf-8")).hexdigest(),
        "rulesSnapshot": json.loads(lifecycle_rules),
        "ruleSource": "build_theme_matrix.py IPO_RADAR_RULES and ipo_radar_pattern; source branch precedence retained",
        "eventRules": "Break: later close > frozen pivot; retest: later low <= pivot and close >= pivot; failure: later close < pivot; reclaim: later close > pivot after failure. End-of-session observations only; no fills or outcome test.",
    }
    return result


def hierarchy() -> dict[str, dict]:
    out: dict[str, dict] = {}
    source = SCREENER_DIR / "screener_industries.json"
    if not source.exists():
        return out
    for row in json.loads(source.read_text(encoding="utf-8")):
        sub = str(row.get("sub_industry") or "").strip()
        if not sub:
            continue
        out[sub] = {
            "sector": str(row.get("sector") or "").strip(),
            "group": str(row.get("industry_group") or "").strip(),
            "industry": str(row.get("industry") or "").strip(),
        }
    return out


def _norm_ws_spaces(text: str) -> str:
    """Collapse every whitespace run to ONE space and trim (matching only — stored
    strings keep their original text). S-12 2026-09-29: six symbols failed an exact
    ``tree.get(label)`` because the workbook writes 'Telecom - Equipment & Accessories'
    with one space where the hierarchy has two. That is a join bug, not missing data
    (design/data/unmapped_symbol_proposal_2026-09-28.json)."""
    return re.sub(r"\s+", " ", str(text or "")).strip()


def resolve_tree_meta(tree: dict[str, dict], label: str) -> tuple[str, dict]:
    """Exact hierarchy match first; then a whitespace-normalised match.

    Returns ``(canonical_key, meta)``. ``canonical_key`` is the hierarchy's own key
    when matched, so a caller that groups on it lands in the SAME bucket as every
    other member instead of spawning a whitespace-variant duplicate theme. ``''``
    when unresolved (the caller keeps its existing fallback)."""
    if not label:
        return "", {}
    meta = tree.get(label)
    if meta is not None:
        return label, meta
    norm = _norm_ws_spaces(label)
    if not norm:
        return "", {}
    for key, value in tree.items():
        if _norm_ws_spaces(key) == norm:
            return key, value
    return "", {}


def norm_name(text: str) -> str:
    text = re.sub(r"[^a-z0-9]+", " ", str(text).lower())
    parts = [p for p in text.split() if p and p not in {"ltd", "limited", "company", "co", "corporation", "corp", "india"}]
    return " ".join(parts)


def market_caps() -> dict[str, float]:
    caps: dict[str, float] = {}
    export = SCREENER_DIR / "screener_all_stocks.json"
    if not export.exists():
        return caps
    cap_by_company: dict[str, float] = {}
    cap_by_norm: dict[str, float] = {}
    for row in json.loads(export.read_text(encoding="utf-8")):
        raw, company = row.get("market_cap"), row.get("company")
        if not raw or not company:
            continue
        try:
            value = float(str(raw).replace(",", ""))
        except (TypeError, ValueError):
            continue
        cap_by_company[company] = value
        cap_by_norm.setdefault(norm_name(company), value)
    join = GATEA / "screener_symbol_join_report.json"
    if join.exists():
        for row in json.loads(join.read_text(encoding="utf-8"))["rows"]:
            symbol = (row.get("nse_symbol") or "").upper()
            if symbol and row.get("company") in cap_by_company:
                caps[symbol] = cap_by_company[row["company"]]
    for master, name_col in ((REPO / "EQUITY_L.csv", "NAME OF COMPANY"), (REPO / "SME_EQUITY_L.csv", "NAME_OF_COMPANY")):
        if not master.exists():
            continue
        frame = pd.read_csv(master, encoding="utf-8-sig")
        frame.columns = [c.strip() for c in frame.columns]
        if name_col not in frame.columns:
            continue
        for symbol, name in zip(frame["SYMBOL"], frame[name_col]):
            key = str(symbol).strip().upper()
            if key in caps or not isinstance(name, str):
                continue
            value = cap_by_norm.get(norm_name(name))
            if value:
                caps[key] = value
    return caps


def symbol_labels() -> dict[str, str]:
    out: dict[str, str] = {}
    if WORKBOOK.exists():
        sheet = pd.ExcelFile(WORKBOOK).parse("screener_symbols")
        cols = [c for c in sheet.columns if str(c).startswith("Unnamed")]
        for _, row in sheet.iterrows():
            label = re.sub(r"\s*Companies$", "", re.sub(r"[^\x00-\x7F]+", "", str(row.get("Industry", ""))).strip())
            if not label:
                continue
            for value in row[cols]:
                if isinstance(value, str) and value.strip():
                    out[value.strip().upper()] = label
    fill = GATEA / "symbol_taxonomy_fill.jsonl"
    if fill.exists():
        for line in fill.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            label = row.get("sub_industry") or row.get("industry")
            if label:
                out[row["symbol"].upper()] = label
    join = GATEA / "screener_symbol_join_report.json"
    if join.exists():
        for row in json.loads(join.read_text(encoding="utf-8"))["rows"]:
            symbol = row.get("nse_symbol")
            if symbol and row.get("sub_industry"):
                out[symbol.upper()] = row["sub_industry"]
    return out


def load_canonical_data(needed_sessions: int = 253) -> tuple[list[dt.date], dict[str, dict]]:
    """Single-pass reader across canonical session files.
    Returns:
        dates: list[dt.date] in ascending order
        data_by_sym: dict[symbol, {
            'closes': list[float], 'highs': list[float], 'lows': list[float],
            'prevs': list[float], 'volumes': list[float], 'trades': list[float],
            'turnovers': list[float], 'delivs': list[Optional[float]], 'changes': list[float],
            'dates': list[dt.date]
        }]
    """
    sessions = session_files(needed_sessions)
    dates = [day for day, _ in sessions]
    data_by_sym: dict[str, dict] = {}

    for day, path in sessions:
        try:
            df = pd.read_csv(path, encoding="utf-8-sig")
        except Exception as _exc:
            print(f"[warn] bhavcopy row parse (data_by_sym): {_exc}", file=sys.stderr)
            continue
        df.columns = [c.strip() for c in df.columns]
        if not {"SYMBOL", "SERIES", "CLOSE_PRICE", "PREV_CLOSE"} <= set(df.columns):
            continue
        df = df[df["SERIES"].astype(str).str.strip().isin(SERIES_KEEP)].copy()
        for col in ("PREV_CLOSE", "OPEN_PRICE", "CLOSE_PRICE", "HIGH_PRICE", "LOW_PRICE", "TTL_TRD_QNTY", "TURNOVER_LACS", "NO_OF_TRADES", "DELIV_PER"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        df = df[df["PREV_CLOSE"].notna() & (df["PREV_CLOSE"] > 0) & df["CLOSE_PRICE"].notna()]
        for r in df.itertuples():
            sym = str(r.SYMBOL).strip().upper()
            c = float(r.CLOSE_PRICE)
            p = float(r.PREV_CLOSE)
            o = float(getattr(r, "OPEN_PRICE", c)) if pd.notna(getattr(r, "OPEN_PRICE", None)) else c
            h = float(getattr(r, "HIGH_PRICE", c)) if pd.notna(getattr(r, "HIGH_PRICE", None)) else c
            l = float(getattr(r, "LOW_PRICE", c)) if pd.notna(getattr(r, "LOW_PRICE", None)) else c
            v = float(getattr(r, "TTL_TRD_QNTY", 0.0)) if pd.notna(getattr(r, "TTL_TRD_QNTY", None)) else 0.0
            t = float(getattr(r, "TURNOVER_LACS", 0.0)) if pd.notna(getattr(r, "TURNOVER_LACS", None)) else 0.0
            tr = float(getattr(r, "NO_OF_TRADES", 0.0)) if pd.notna(getattr(r, "NO_OF_TRADES", None)) else 0.0
            d = float(getattr(r, "DELIV_PER", np.nan)) if pd.notna(getattr(r, "DELIV_PER", None)) else None
            av = float(getattr(r, "AVG_PRICE", np.nan)) if pd.notna(getattr(r, "AVG_PRICE", None)) else None  # G16: session VWAP proxy
            chg = round(100.0 * (c / p - 1.0), 2)
            s_series = str(getattr(r, "SERIES", "EQ")).strip().upper()

            if sym not in data_by_sym:
                data_by_sym[sym] = {
                    "closes": [], "opens": [], "highs": [], "lows": [], "prevs": [],
                    "volumes": [], "trades": [], "turnovers": [], "delivs": [],
                    "avgvwap": [], "changes": [], "dates": [], "series": []
                }
            s = data_by_sym[sym]
            s["closes"].append(c)
            s["opens"].append(o)
            s["highs"].append(h)
            s["lows"].append(l)
            s["prevs"].append(p)
            s["volumes"].append(v)
            s["trades"].append(tr)
            s["turnovers"].append(t)
            s["delivs"].append(d)
            s["avgvwap"].append(av)  # G16
            s["changes"].append(chg)
            s["dates"].append(day)
            # fable: memory — intern the 2-letter series code: one shared str instead of
            # ~630k distinct copies (~30 MB); equal strings, so no output can change.
            s["series"].append(sys.intern(s_series))

    return dates, data_by_sym


# G65 rme250 warmup width. The rme250 rank needs WST_RME_L250 + WST_MA50_LEN = 300 bars
# in the symbol's own series (250 prior e-values, each needing a warmed MA50), so the
# 253-session main load can never satisfy it and rme250 ships null. This wider,
# closes-only read exists ONLY to feed that rank: 340 requested resolves to 327 sessions
# on the current corpus (session_files dedupes same-content-date files) and is a
# superset of the main load's window — per symbol the warm series is the main closes
# with older bars prepended, so the tail and the last session are identical.
RME250_LOAD_SESSIONS = 340
_RME_WARM_COLS = ("SYMBOL", "SERIES", "CLOSE_PRICE", "PREV_CLOSE")


def load_rme_warm_closes(needed_sessions: int = RME250_LOAD_SESSIONS,
                         last_dates: dict | None = None) -> dict[str, list[float]]:
    """Closes-only warm series per symbol for the G65 rme250 rank (single pass).

    Same session selection (session_files) and the same row filters as
    load_canonical_data — SERIES_KEEP, PREV_CLOSE finite and > 0, CLOSE_PRICE finite —
    but only CLOSE_PRICE is materialized, so the warm window costs ~30 MB against the
    full loader's 13 field lists. Returns dict[symbol, list[float]] ascending by session;
    when `last_dates` is passed it is filled with each symbol's newest warm session, which
    is what lets the row site refuse the rank for an as-of-sliced (rebuild) row.
    """
    out: dict[str, list[float]] = {}
    for day, path in session_files(needed_sessions):
        try:
            df = pd.read_csv(path, encoding="utf-8-sig",
                             usecols=lambda c: str(c).strip() in _RME_WARM_COLS)
        except Exception as _exc:
            print(f"[warn] bhavcopy row parse (rme250 warm closes): {_exc}", file=sys.stderr)
            continue
        df.columns = [c.strip() for c in df.columns]
        if not {"SYMBOL", "SERIES", "CLOSE_PRICE", "PREV_CLOSE"} <= set(df.columns):
            continue
        df = df[df["SERIES"].astype(str).str.strip().isin(SERIES_KEEP)]
        for col in ("PREV_CLOSE", "CLOSE_PRICE"):
            df[col] = pd.to_numeric(df[col], errors="coerce")
        df = df[df["PREV_CLOSE"].notna() & (df["PREV_CLOSE"] > 0) & df["CLOSE_PRICE"].notna()]
        for sym, close in zip(df["SYMBOL"].astype(str).str.strip().str.upper(), df["CLOSE_PRICE"]):
            out.setdefault(sym, []).append(float(close))
            if last_dates is not None:
                last_dates[sym] = day                # sessions ascend: the final write is the newest
    return out


_RME_WARM_CLOSES: dict[str, list[float]] | None = None
_RME_WARM_LAST: dict[str, dt.date] = {}


def rme_warm_closes() -> dict[str, list[float]]:
    """The closes-only warm store, loaded once per process (G65 rme250 input).

    Never raises: a failed load degrades to an empty store, so every row keeps its
    honest null rme250 + warmup note instead of failing the build.
    """
    global _RME_WARM_CLOSES
    if _RME_WARM_CLOSES is None:
        try:
            _RME_WARM_CLOSES = load_rme_warm_closes(last_dates=_RME_WARM_LAST)
        except Exception as _exc:  # noqa: BLE001 — the rank input must never fail the build
            print(f"[warn] G65 rme250 warm load: {_exc}", file=sys.stderr)
            _RME_WARM_CLOSES = {}
            _RME_WARM_LAST.clear()
    return _RME_WARM_CLOSES


def rme_warm_last_date(sym: str) -> dt.date | None:
    """The newest session the warm store holds for `sym` (None when it has no row).

    The warm rank is only valid when the ROW's own last session IS this session — the
    live build's newest session. In the preloaded / rebuild path the row is sliced to an
    as-of date, so the warm series would reach past it (look-ahead); build_stage_row
    refuses the rank there and rme250 stays null, exactly as it was before this change.
    """
    rme_warm_closes()                                   # loads the store (and its dates) once
    return _RME_WARM_LAST.get(str(sym).strip().upper())


def rme250_last_from_closes(closes) -> int | None:
    """rme250 for the LAST bar of a warm closes series — the G65 engine's own rule.

    e_t = close_t / MA50_t - 1 ; pct = count(e_i <= e_t) / L over the preceding
    WST_RME_L250 e-values (today's own value excluded) ; rme250 = round(2*pct*100 - 100).
    Mirrors compute_stage_series' RME block exactly (same MA50 finite checks, same
    window, same rounding) but ranks only the last bar, so no per-session arrays are
    kept. Returns None when the series cannot warm the rank (< 300 bars).
    """
    n = len(closes or [])
    if n < WST_RME_L250 + WST_MA50_LEN:
        return None
    first = max(WST_MA50_LEN - 1, n - 1 - WST_RME_L250)   # earliest e-value the rank window needs
    e_arr: list = [None] * (n - first)
    for i in range(first, n):
        window = closes[i - WST_MA50_LEN + 1: i + 1]
        if any(not _is_finite(v) for v in window):
            continue
        m = sum(float(v) for v in window) / WST_MA50_LEN
        if not _is_finite(m) or m <= 0 or not _is_finite(closes[i]):
            continue
        e_arr[i - first] = float(closes[i]) / m - 1.0
    e_t = e_arr[-1]
    if e_t is None:
        return None
    rank_window = [v for v in e_arr[:-1] if v is not None]
    if len(rank_window) < WST_RME_L250:
        return None
    pct = sum(1 for v in rank_window if v <= e_t) / float(len(rank_window))
    return int(round(2.0 * pct * 100.0 - 100.0))


def generate_breadth_sparkline_svg(series_50dma: list[float | None], width: int = 140, height: int = 24) -> str:
    """Generate inline SVG sparkline for last 60 sessions of Breadth > 50DMA."""
    valid_vals = [v for v in series_50dma[-60:] if v is not None]
    if len(valid_vals) < 2:
        return ""
    lo = min(valid_vals + [50.0])
    hi = max(valid_vals + [50.0])
    span = (hi - lo) if (hi - lo) > 0 else 1.0
    pts = []
    for i, v in enumerate(valid_vals):
        x = round((i / (len(valid_vals) - 1)) * width, 1)
        y = round(height - 2 - ((v - lo) / span) * (height - 4), 1)
        pts.append(f"{x},{y}")
    line = " ".join(pts)
    ref_y = round(height - 2 - ((50.0 - lo) / span) * (height - 4), 1)
    return (
        f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" class="tape-sparkline" aria-hidden="true">'
        f'<line x1="0" y1="{ref_y}" x2="{width}" y2="{ref_y}" stroke="#334155" stroke-dasharray="3 2" />'
        f'<polyline fill="none" stroke="#60a5fa" stroke-width="1.5" points="{line}" />'
        f'</svg>'
    )


def compute_empirical_base_rates(history_dir: Path, current_regime: str, current_substate: str, slope_word: str) -> dict:
    """Derive empirical EP setup base rates from Snapshot Store."""
    snap_dir = history_dir / "snapshots"
    regime_file = history_dir / "regime.parquet"
    if not snap_dir.exists() or not regime_file.exists():
        return {
            "displayText": f"In {current_regime}·{slope_word.upper()}: insufficient history (n=0). Baseline across all states: —",
            "stateCount": 0,
            "baselineCount": 0,
            "insufficient": True
        }

    try:
        regime_df = pd.read_parquet(regime_file)
        session_to_regime = dict(zip(regime_df["session"], zip(regime_df["regime"], regime_df["substate"])))

        snapshot_files = sorted(snap_dir.glob("*.parquet"))
        sessions = [p.stem for p in snapshot_files]
        sess_to_idx = {s: i for i, s in enumerate(sessions)}
        total_sessions = len(sessions)

        price_map = {}
        ep_records = []

        for p in snapshot_files:
            sess = p.stem
            df = pd.read_parquet(p, columns=["symbol", "px", "setups", "base_hi"])
            for row in df.itertuples():
                if pd.notna(row.px):
                    price_map[(sess, row.symbol)] = row.px
                if row.setups is not None and len(row.setups) > 0 and pd.notna(row.base_hi) and row.base_hi > 0:
                    if any("EP" in str(s) for s in row.setups):
                        reg_info = session_to_regime.get(sess, ("UNKNOWN", "UNKNOWN"))
                        ep_records.append({
                            "session": sess,
                            "symbol": row.symbol,
                            "pivot": row.base_hi,
                            "regime": reg_info[0],
                            "substate": reg_info[1]
                        })

        evaluated = []
        for rec in ep_records:
            s_idx = sess_to_idx.get(rec["session"])
            if s_idx is not None and s_idx + 3 < total_sessions:
                fwd_sess = sessions[s_idx + 3]
                fwd_px = price_map.get((fwd_sess, rec["symbol"]))
                if fwd_px is not None:
                    rec["win"] = 1 if fwd_px > rec["pivot"] else 0
                    evaluated.append(rec)

        if not evaluated:
            return {
                "displayText": f"In {current_regime}·{slope_word.upper()} over {total_sessions} sessions: insufficient history (n=0). Baseline across all states: —",
                "stateCount": 0,
                "baselineCount": 0,
                "insufficient": True
            }

        df_eval = pd.DataFrame(evaluated)
        baseline_cnt = len(df_eval)
        baseline_win_rate = round(float(df_eval["win"].mean() * 100.0), 1)

        # Match current regime/substate
        state_subset = df_eval[(df_eval["regime"] == current_regime) & (df_eval["substate"] == current_substate)]
        if len(state_subset) < 50:
            reg_subset = df_eval[df_eval["regime"] == current_regime]
            if len(reg_subset) >= 50:
                state_cnt = len(reg_subset)
                state_win = round(float(reg_subset["win"].mean() * 100.0), 1)
                display = f"In {current_regime}·{slope_word.upper()} over {total_sessions} sessions: {state_win}% of EP setups closed above pivot +3d (n={state_cnt:,}). Baseline across all states: {baseline_win_rate}% (n={baseline_cnt:,})."
                insufficient = False
            else:
                state_cnt = len(state_subset)
                display = f"In {current_regime}·{slope_word.upper()} over {total_sessions} sessions: insufficient history (n={state_cnt}). Baseline across all states: {baseline_win_rate}% (n={baseline_cnt:,})."
                insufficient = True
                state_win = None
        else:
            state_cnt = len(state_subset)
            state_win = round(float(state_subset["win"].mean() * 100.0), 1)
            display = f"In {current_regime}·{slope_word.upper()} over {total_sessions} sessions: {state_win}% of EP setups closed above pivot +3d (n={state_cnt:,}). Baseline across all states: {baseline_win_rate}% (n={baseline_cnt:,})."
            insufficient = False

        return {
            "regime": current_regime,
            "substate": current_substate,
            "slopeWord": slope_word,
            "totalSessions": total_sessions,
            "stateCount": state_cnt,
            "stateWinRate": state_win,
            "baselineCount": baseline_cnt,
            "baselineWinRate": baseline_win_rate,
            "displayText": display,
            "insufficient": insufficient
        }
    except Exception as e:
        return {
            "displayText": f"In {current_regime}·{slope_word.upper()}: insufficient history (n=0). Baseline across all states: —",
            "stateCount": 0,
            "baselineCount": 0,
            "insufficient": True
        }




# ---------------- W15/U: v2 adaptations (DESIGN_V2_ADAPTATIONS.md) ----------------

def assert_payload_schema(payload: dict) -> None:
    """U6: contracts discipline in miniature — fail the build loudly on payload
    drift instead of rendering undefined in a drawer. Schema: ui/payload_schema.json."""
    schema = json.loads((HERE / "ui" / "payload_schema.json").read_text(encoding="utf-8"))
    problems = []

    def type_ok(value, want):
        return {
            "str": lambda v: isinstance(v, str),
            "int": lambda v: isinstance(v, int) and not isinstance(v, bool),
            "list": lambda v: isinstance(v, list),
            "dict": lambda v: isinstance(v, dict),
            "bool": lambda v: isinstance(v, bool),
        }[want](value)

    for key, want in schema["required"].items():
        if key not in payload:
            problems.append(f"missing key: {key}")
        elif not type_ok(payload[key], want):
            problems.append(f"{key}: expected {want}, got {type(payload[key]).__name__}")
    for key in schema["regimeRequired"]:
        if key not in payload.get("regime", {}):
            problems.append(f"regime.{key} missing")

    # row-level invariants (columnar)
    for label in ("rows", "etfRows"):
        block = payload.get(label) or {}
        cols, data = block.get("cols") or [], block.get("data") or []
        if "setups" not in cols:
            problems.append(f"{label}: setups column missing")
            continue
        i_set = cols.index("setups")
        i_etf = cols.index("etf") if "etf" in cols else None
        i_num = {c: cols.index(c) for c in ("base_hi", "base_lo", "c", "px", "rvol20") if c in cols}
        for ridx, row in enumerate(data[:4000]):
            setups = row[i_set]
            if setups is not None and (not isinstance(setups, list) or any(not isinstance(x, str) for x in setups)):
                problems.append(f"{label}[{ridx}]: setups not a string list")
                break
            if label == "etfRows" and setups:
                problems.append(f"{label}[{ridx}]: ETF row carries setups (F4 contract)")
                break
            for c, i in i_num.items():
                v = row[i]
                if v is not None and not isinstance(v, (int, float)):
                    problems.append(f"{label}[{ridx}]: {c} is {type(v).__name__}, not null/number")
                    break
            if len(problems) > 12:
                break

    if problems:
        print("[payload-schema] FAIL:", file=sys.stderr)
        for p in problems[:15]:
            print(f"  - {p}", file=sys.stderr)
        raise SystemExit(1)


def compute_outcome_scorecard(history_dir: Path, data_by_sym: dict) -> dict:
    """U1: grade the tool's own published setup calls from the as-published
    snapshot store under the honest definition (W15-D10): entry at trigger
    base_hi; stopped if any of the next 5 symbol-sessions' LOW breaches base_lo;
    win if the close 3 sessions later is above base_hi; else flat. Aggregates
    feed the S4 scorecard strip and the drawer family line."""
    insufficient = {
        "insufficient": True, "displayText": "No gradable history yet — outcome scorecard appears once calls age 3+ sessions.",
        "last20": None, "families": {}, "pending": 0,
    }
    try:
        snap_dir = history_dir / "snapshots"
        files = sorted(snap_dir.glob("*.parquet"))
        if len(files) < 2:
            return insufficient
        regime_file = history_dir / "regime.parquet"
        session_to_regime = {}
        if regime_file.exists():
            rdf = pd.read_parquet(regime_file)
            session_to_regime = dict(zip(rdf["session"], rdf["regime"]))

        events = []
        for p in files:
            df = pd.read_parquet(p, columns=["symbol", "setups", "base_hi", "base_lo"])
            for row in df.itertuples(index=False):
                if (row.setups is not None and len(row.setups) > 0
                        and row.base_hi is not None and row.base_lo is not None
                        and row.base_hi > row.base_lo > 0):
                    events.append({
                        "session": p.stem, "symbol": row.symbol,
                        "family": str(row.setups[0]), "n_setups": len(row.setups),
                        "trigger": float(row.base_hi), "stop": float(row.base_lo),
                        "regime": session_to_regime.get(p.stem, "UNKNOWN"),
                    })
        if not events:
            return insufficient

        date_idx_cache: dict[str, dict] = {}
        graded, pending = [], 0
        for ev in events:
            s = data_by_sym.get(ev["symbol"])
            if not s or not s.get("dates"):
                continue
            idx_map = date_idx_cache.setdefault(ev["symbol"], {d: i for i, d in enumerate(s["dates"])})
            day = dt.date.fromisoformat(ev["session"])
            i0 = idx_map.get(day)
            if i0 is None:
                continue
            fwd_lows = s["lows"][i0 + 1: i0 + 6]
            fwd_closes = s["closes"][i0 + 1: i0 + 4]
            if len(fwd_closes) < 3:
                pending += 1
                continue
            if any(l is not None and l < ev["stop"] for l in fwd_lows):
                ev["result"] = "stopped"
            elif fwd_closes[-1] > ev["trigger"]:
                ev["result"] = "win"
            else:
                ev["result"] = "flat"
            graded.append(ev)

        def agg(evs):
            w = sum(1 for e in evs if e["result"] == "win")
            st = sum(1 for e in evs if e["result"] == "stopped")
            fl = sum(1 for e in evs if e["result"] == "flat")
            n = w + st + fl
            return {"n": n, "win": w, "stopped": st, "flat": fl,
                    "winPct": round(w / n * 100, 1) if n else None}

        graded.sort(key=lambda e: e["session"])
        last20 = agg(graded[-20:]) if graded else {"n": 0}
        families: dict[str, dict] = {}
        for ev in graded:
            families.setdefault(ev["family"], []).append(ev)
        fam_agg = {f: agg(v) for f, v in families.items()}
        reg_agg: dict[str, dict] = {}
        for ev in graded:
            reg_agg.setdefault(ev["regime"], []).append(ev)
        reg_out = {r: agg(v) for r, v in reg_agg.items() if len(v) >= 10}

        n20 = last20.get("n", 0)
        if n20 >= 5:
            display = (f"Last {n20} published setup-tag calls: {last20['win']} win / "
                       f"{last20['stopped']} stopped / {last20['flat']} flat "
                       f"({last20['winPct']}% win, entry-at-trigger, 5-session stop).")
        else:
            display = f"Insufficient graded history (n={n20}) — no scorecard quoted yet."

        return {"insufficient": False, "displayText": display, "last20": last20,
                "families": fam_agg, "regimes": reg_out, "pending": pending,
                "definition": "entry at trigger (base_hi); stopped if any of next 5 sessions' low < base_lo; win if +3d close > trigger"}
    except Exception as exc:  # analytics must not kill the build, but must not fail silently
        print(f"[warn] outcome scorecard failed: {exc}", file=sys.stderr)
        insufficient["displayText"] = f"Outcome scorecard unavailable this build ({type(exc).__name__})."
        return insufficient


def load_vision_reads() -> dict | None:
    """U4: consume Unidesk's published vision-desk generation if present.
    SHADOW-labelled in the UI, never gating. Absent file -> absent block."""
    import re as _re
    gen_dir = REPO / "data" / "market" / "analysis" / "generations"
    files = sorted(gen_dir.glob("vision-desk-*.json")) if gen_dir.exists() else []
    if not files:
        return None
    try:
        data = json.loads(files[-1].read_text(encoding="utf-8"))
        by_symbol = {}
        for a in data.get("assessments", []):
            m = _re.search(r"synthesis:([A-Z0-9&^.=]+):", a.get("assessment_id", ""))
            if not m:
                continue
            res = a.get("result") or {}
            by_symbol[m.group(1)] = {
                "attention": res.get("attention"),
                "summary": res.get("summary"),
                "counterEvidence": res.get("counter_evidence") or [],
                "model": a.get("resolved_model"),
                "readDate": data.get("session_date"),
                "mode": data.get("mode"),
            }
        if not by_symbol:
            return None
        return {"generation": data.get("generation_id"), "mode": data.get("mode"),
                "sessionDate": data.get("session_date"), "bySymbol": by_symbol}
    except Exception as exc:
        print(f"[warn] vision reads load failed: {exc}", file=sys.stderr)
        return None


def _ordered_matching_setups(live_tags, historical_tags) -> list[str]:
    """Stable tag intersection for analog eligibility/display; does not rank candidates."""
    return sorted(set(live_tags) & set(historical_tags))


def build_analogs(history_dir: Path, rows: list, n_analogs: int = 3, lookback: int = 60) -> dict:
    """G29: per setup-bearing symbol, 3 closest historical analogs with ~10d outcomes.
    Absent history store => {}. Feature distance on rs63/rvol/dist_hi; same setup tag preferred.
    """
    # BUG G29 2026-09-18
    out = {}
    history_dir = Path(history_dir)
    snap_dir = history_dir / "snapshots"
    if not snap_dir.exists():
        return out
    try:
        import pandas as pd
        import numpy as np
    except Exception:
        return out

    candidates = [r for r in rows if r.get("setups")]
    if not candidates:
        return out

    snaps = sorted(snap_dir.glob("*.parquet"))[-int(lookback):]
    if len(snaps) < 12:
        return out

    frames = []
    for sp in snaps:
        try:
            df = pd.read_parquet(sp, columns=["session", "symbol", "c1", "rs63_pp", "rvol20", "dist_hi", "setups"])
        except Exception:
            continue
        df["session"] = pd.to_datetime(df["session"], errors="coerce").dt.strftime("%Y-%m-%d")
        frames.append(df)
    if not frames:
        return out
    hist = pd.concat(frames, ignore_index=True)
    del frames  # fable: memory — the per-snapshot frames duplicate `hist`; only `hist` is read below

    # normalize setups to list of strings
    def setup_list(v):
        if v is None:
            return []
        if isinstance(v, (list, tuple)):
            return [str(x) for x in v]
        try:
            if hasattr(v, "tolist"):
                return [str(x) for x in v.tolist()]
        except Exception:
            pass
        return [str(v)] if str(v) else []

    hist["setups_list"] = hist["setups"].map(setup_list)
    # explode for tag matching
    # Precompute forward 10-session sum of c1 per symbol
    hist = hist.sort_values(["symbol", "session"])
    hist["c1"] = pd.to_numeric(hist["c1"], errors="coerce")
    fwd = {}
    for sym, g in hist.groupby("symbol"):
        sessions = g["session"].tolist()
        c1s = g["c1"].tolist()
        for i in range(len(sessions)):
            window = c1s[i + 1 : i + 11]
            vals = [x for x in window if x is not None and x == x]
            fwd[(sym, sessions[i])] = (float(sum(vals)) if vals else None)

    # index historical rows that have setups
    hist_setup = hist[hist["setups_list"].map(bool)].copy()
    if hist_setup.empty:
        return out

    def dist(a, b):
        score = 0.0
        for ka, kb, w in (("rs63", "rs63_pp", 1.0), ("rvol", "rvol20", 0.8), ("distHi", "dist_hi", 0.5)):
            va = a.get(ka)
            vb = b.get(kb)
            if va is None or vb is None or (isinstance(va, float) and va != va) or (isinstance(vb, float) and vb != vb):
                score += 2.0 * w
            else:
                score += abs(float(va) - float(vb)) * w
        return score

    live_session = None
    for r in candidates:
        live_session = None
        break
    # use max session in hist as "today" exclude same day
    max_sess = hist["session"].max()
    # fable: memory — `hist` (every snapshot row incl. the per-row setups arrays) is not read
    # again: the scan below uses hist_setup (a .copy()), fwd and max_sess only.
    del hist

    for r in candidates:
        sym = r.get("s")
        tags = set(setup_list(r.get("setups")))
        if not sym or not tags:
            continue
        feat = {
            "rs63": r.get("rs63"),
            "rvol": r.get("rvol20"),
            "distHi": r.get("distHi") if r.get("distHi") is not None else r.get("dist_hi"),
        }
        # pool: same tag historically, not same symbol-session as live if present
        pool = []
        for row in hist_setup.itertuples(index=False):
            if not _ordered_matching_setups(tags, row.setups_list):
                continue
            if row.symbol == sym and row.session == max_sess:
                continue
            pool.append(row)
        if not pool:
            continue
        scored = []
        for row in pool:
            d = dist(feat, {"rs63_pp": row.rs63_pp, "rvol20": row.rvol20, "dist_hi": row.dist_hi})
            # prefer other symbols slightly for diversity
            if row.symbol == sym:
                d += 0.25
            scored.append((d, row))
        scored.sort(key=lambda x: x[0])
        picks = []
        seen = set()
        for d, row in scored:
            key = (row.symbol, row.session)
            if key in seen:
                continue
            seen.add(key)
            picks.append({
                "s": row.symbol,
                "date": row.session,
                "setups": _ordered_matching_setups(tags, row.setups_list)[:2],
                "dist": round(float(d), 2),
                "fwd10": None if fwd.get(key) is None else round(float(fwd[key]), 2),
                "rs63": None if row.rs63_pp is None or row.rs63_pp != row.rs63_pp else round(float(row.rs63_pp), 1),
                "rvol": None if row.rvol20 is None or row.rvol20 != row.rvol20 else round(float(row.rvol20), 1),
            })
            if len(picks) >= n_analogs:
                break
        if picks:
            out[sym] = picks
    return out

def build_replay_series(history_dir: Path, symbols: list[str], n: int = 20) -> dict:
    """G28: last-N session series for scrubber (regime strip + per-symbol day change).
    Reads history/regime.parquet + history/snapshots/<date>.parquet. Absent = empty.
    """
    # BUG G28 2026-09-18
    out = {"dates": [], "regimes": [], "c1": {}, "n": 0}
    history_dir = Path(history_dir)
    reg_p = history_dir / "regime.parquet"
    snap_dir = history_dir / "snapshots"
    if not reg_p.exists() or not snap_dir.exists():
        return out
    try:
        import pandas as pd
    except Exception:
        return out
    try:
        reg = pd.read_parquet(reg_p)
        if "session" not in reg.columns:
            return out
        reg["session"] = pd.to_datetime(reg["session"], errors="coerce")
        reg = reg.dropna(subset=["session"]).sort_values("session")
        tail = reg.tail(int(n))
        dates = [d.date().isoformat() if hasattr(d, "date") else str(d)[:10] for d in tail["session"]]
        regimes = []
        for r in tail.itertuples(index=False):
            regimes.append({
                "regime": getattr(r, "regime", None),
                "substate": getattr(r, "substate", None),
                "breadth_above50": float(getattr(r, "breadth_above50", 0) or 0),
                "breadth_slope5": float(getattr(r, "breadth_slope5", 0) or 0),
                "net_nhnl": float(getattr(r, "net_nhnl", 0) or 0),
                "vol_ratio": float(getattr(r, "vol_ratio", 0) or 0),
            })
        sym_set = set(symbols or [])
        c1 = {s: [None] * len(dates) for s in sym_set}
        for i, d in enumerate(dates):
            sp = snap_dir / f"{d}.parquet"
            if not sp.exists():
                continue
            try:
                df = pd.read_parquet(sp, columns=["symbol", "c1"])
            except Exception:
                try:
                    df = pd.read_parquet(sp)
                    if "symbol" not in df.columns or "c1" not in df.columns:
                        continue
                    df = df[["symbol", "c1"]]
                except Exception:
                    continue
            for row in df.itertuples(index=False):
                s = row.symbol
                if s in c1:
                    try:
                        c1[s][i] = None if row.c1 is None or (isinstance(row.c1, float) and row.c1 != row.c1) else float(row.c1)
                    except Exception:
                        c1[s][i] = None
        # drop symbols with all-null series to slim payload
        c1 = {s: vals for s, vals in c1.items() if any(v is not None for v in vals)}
        out = {"dates": dates, "regimes": regimes, "c1": c1, "n": len(dates)}
        return out
    except Exception as exc:
        print(f"[warn] build_replay_series failed: {exc}", file=sys.stderr)
        return out

def load_market_intel(session_day) -> dict:
    """G10/G42: ASM surveillance + recent block/bulk-deal prints via pandas (no duckdb).
    PIT-filtered; absent = absent. Source carries LTASM/STASM only — no GSM.
    """
    # BUG G42 2026-09-18
    import json as _json
    from datetime import timedelta

    out = {
        "surveillance": {},
        "deals": {},
        "meta": {
            "as_of": None,
            "status": "unavailable",
            "rows": 0,
            "note": "LTASM/STASM only; no GSM",
        },
    }
    ev_dir = REPO / "data" / "reference" / "chartsmaze_evidence"
    if not ev_dir.exists():
        out["meta"]["status"] = "missing"
        return out

    try:
        import pandas as pd
    except Exception as exc:
        print(f"[warn] market intel: pandas unavailable: {exc}", file=sys.stderr)
        return out

    try:
        session = pd.Timestamp(session_day).normalize()
        asm_p = ev_dir / "dataset=asm" / "evidence.parquet"
        if asm_p.exists():
            df = pd.read_parquet(asm_p, columns=["symbol", "payload_json", "event_date"])
            df["event_date"] = pd.to_datetime(df["event_date"], errors="coerce")
            df = df.dropna(subset=["event_date"])
            df = df[df["event_date"] <= session]
            if len(df):
                df = df.sort_values("event_date").groupby("symbol", as_index=False).tail(1)
                as_of = df["event_date"].max()
                out["meta"]["as_of"] = as_of.date().isoformat() if hasattr(as_of, "date") else str(as_of)[:10]
                stale_cut = session - timedelta(days=7)
                out["meta"]["status"] = "stale" if as_of < stale_cut else "ok"
                out["meta"]["rows"] = int(len(df))
                for r in df.itertuples(index=False):
                    try:
                        if isinstance(r.payload_json, str):
                            stage = _json.loads(r.payload_json).get("stage")
                        else:
                            stage = (r.payload_json or {}).get("stage")
                    except Exception as _exc:
                        print(f"[warn] vision surveillance payload_json parse: {_exc}", file=sys.stderr)
                        stage = None
                    if stage:
                        ed = r.event_date
                        out["surveillance"][r.symbol] = {
                            "stage": stage,
                            "date": ed.date().isoformat() if hasattr(ed, "date") else str(ed)[:10],
                        }
            else:
                out["meta"]["status"] = "unavailable"
        else:
            out["meta"]["status"] = "missing"

        # The NSE list fetch (tools/fetch_surveillance.py) is a newer source than
        # the evidence-store stages. When it parsed, the chip's date follows it.
        nse_path = HERE / "design" / "data" / "surveillance_asm_esm.json"
        if nse_path.exists():
            try:
                nse = _json.loads(nse_path.read_text(encoding="utf-8"))
                token = str(nse.get("asof") or "").split()[0]
                nse_day = None
                for fmt in ("%d-%b-%Y", "%Y-%m-%d"):
                    try:
                        nse_day = dt.datetime.strptime(token, fmt).date()
                        break
                    except ValueError:
                        continue
                if nse_day is not None:
                    stage_asof = out["meta"].get("as_of")
                    out["meta"]["as_of"] = nse_day.isoformat()
                    out["meta"]["status"] = "ok" if nse_day >= (session_day - timedelta(days=7)) else "stale"
                    out["meta"]["nse_asof"] = nse_day.isoformat()
                    if stage_asof and stage_asof != nse_day.isoformat():
                        out["meta"]["note"] = (out["meta"].get("note") or "") + f"; NSE lists {nse_day.isoformat()}, symbol stages through {stage_asof}"
            except Exception as exc:
                print(f"[warn] NSE surveillance json: {exc}", file=sys.stderr)

        for kind, label in (("block-deals", "BLOCK"), ("bulk-deals", "BULK")):
            p = ev_dir / f"dataset={kind}" / "evidence.parquet"
            if not p.exists():
                continue
            df = pd.read_parquet(p, columns=["symbol", "payload_json", "event_date"])
            df["event_date"] = pd.to_datetime(df["event_date"], errors="coerce")
            df = df.dropna(subset=["event_date"])
            lo = session - timedelta(days=45)
            df = df[(df["event_date"] <= session) & (df["event_date"] > lo)]
            df = df.sort_values("event_date", ascending=False)
            for r in df.itertuples(index=False):
                try:
                    if isinstance(r.payload_json, str):
                        pay = _json.loads(r.payload_json)
                    else:
                        pay = r.payload_json or {}
                except Exception as _exc:
                    print(f"[warn] vision deal payload_json parse: {_exc}", file=sys.stderr)
                    continue
                ed = r.event_date
                out["deals"].setdefault(r.symbol, []).append({
                    "kind": label,
                    "date": ed.date().isoformat() if hasattr(ed, "date") else str(ed)[:10],
                    "client": (pay.get("client") or "")[:44],
                    "side": pay.get("side"),
                    "qty": pay.get("quantity_raw"),
                    "price": pay.get("price_raw"),
                })
        for k in list(out["deals"].keys()):
            out["deals"][k] = out["deals"][k][:3]
        return out
    except Exception as exc:
        print(f"[warn] market intel load failed: {exc}", file=sys.stderr)
        return out



def compute_flip_consequence(history_dir: Path, current_regime: str, sessions_since_flip: int) -> dict:
    """U3: what followed, historically, the kind of flip we just had."""
    out = {"sentence": None, "n": 0}
    try:
        regime_file = history_dir / "regime.parquet"
        if not regime_file.exists() or sessions_since_flip > 5:
            return out
        rdf = pd.read_parquet(regime_file).sort_values("session").reset_index(drop=True)
        regimes = rdf["regime"].tolist()
        # find the current flip position: last index where regime changed into current_regime
        flip_pos = None
        for i in range(len(regimes) - 1, 0, -1):
            if regimes[i] == current_regime and regimes[i - 1] != current_regime:
                flip_pos = i
                break
        if flip_pos is None:
            return out
        prev_regime = regimes[flip_pos - 1]
        # comparable historical flips into the same regime
        slopes = []
        for i in range(1, len(regimes) - 5):
            if regimes[i] == current_regime and regimes[i - 1] != current_regime and regimes[i - 1] == prev_regime:
                window = rdf["breadth_slope5"].iloc[i + 1: i + 6].dropna()
                if len(window):
                    slopes.append(float(window.median()))
        n = len(slopes)
        out["n"] = n
        if n >= 3:
            med = float(pd.Series(slopes).median())
            out["sentence"] = (
                f"Regime flipped to {current_regime} {sessions_since_flip} session(s) ago. "
                f"After the {n} comparable {prev_regime}→{current_regime} flips in the store, "
                f"median 5-day breadth slope was {med:+.1f}pp — treat fresh breakouts as lower-quality "
                f"until breadth stabilises." if med < 0 else
                f"Regime flipped to {current_regime} {sessions_since_flip} session(s) ago. "
                f"After the {n} comparable {prev_regime}→{current_regime} flips in the store, "
                f"median 5-day breadth slope was {med:+.1f}pp."
            )
        else:
            out["sentence"] = (f"Regime flipped to {current_regime} {sessions_since_flip} session(s) ago. "
                               f"Only {n} comparable flips in store — base rate unavailable.")
        return out
    except Exception as exc:
        print(f"[warn] flip consequence failed: {exc}", file=sys.stderr)
        return out


def compute_transitions(history_dir: Path, rows: list[dict]) -> tuple[dict[str, str], list[str]]:
    """U5: NEW/GONE/UP/DOWN vs the previous session's as-published snapshot."""
    trans: dict[str, str] = {}
    gone: list[str] = []
    try:
        files = sorted((history_dir / "snapshots").glob("*.parquet"))
        if len(files) < 1:
            return trans, gone
        prev_df = pd.read_parquet(files[-1], columns=["symbol", "setups"])
        prev = {row.symbol: (len(row.setups) if row.setups is not None else 0) for row in prev_df.itertuples(index=False)}
        today = {r["s"]: len(r.get("setups") or []) for r in rows}
        for sym, n_today in today.items():
            n_prev = prev.get(sym, 0)
            if n_prev == 0 and n_today > 0:
                trans[sym] = "NEW"
            elif n_prev > 0 and n_today == 0:
                gone.append(sym)
            elif n_today > n_prev:
                trans[sym] = "UP"
            elif n_today < n_prev:
                trans[sym] = "DOWN"
        return trans, gone
    except Exception as exc:
        print(f"[warn] transitions failed: {exc}", file=sys.stderr)
        return trans, gone


# ── V1 Phase 6 (§6.1) — per-session regime history for the Breadth Command ──
def emit_breadth_regime_series(breadth_out: dict, history_dir: Path | None = None) -> dict:
    """Attach `regimeSeries` (+ `regimeSubstate`) to the breadth payload (§6.1).

    The payload carries TONIGHT's regime only (`DATA.regime`), so the Breadth
    Command screen has no regime timeline to shade behind the heartbeat.
    `history/regime.parquet` — the snapshot store's own per-session regime log —
    does have one, for the sessions it covers (~130 of the 253). This emits it
    ALIGNED to `breadth_out["dates"]`: the regime string where the store knows
    the session, `null` everywhere else. The screen draws bands ONLY where the
    value is non-null, so a partial store shades a partial window and never
    invents a regime for a session nobody classified.

    Fail-safe by construction: a missing / unreadable / column-less parquet
    warns on stderr and leaves an all-null series of the right length — a
    secondary store must never break the build. Returns breadth_out.
    """
    dates = list(breadth_out.get("dates") or [])
    breadth_out["regimeSeries"] = [None] * len(dates)
    breadth_out["regimeSubstate"] = [None] * len(dates)   # carried for free; optional field
    if not dates:
        return breadth_out
    path = (Path(history_dir) / "regime.parquet") if history_dir else (HERE / "history" / "regime.parquet")

    def _clean(v):
        if v is None:
            return None
        try:
            if pd.isna(v):
                return None
        except (TypeError, ValueError):
            pass
        return str(v)

    try:
        if not path.exists():
            print(f"[warn] regimeSeries: {path} missing — all-null series emitted", file=sys.stderr)
            return breadth_out
        rdf = pd.read_parquet(path)
        cols = {str(c).lower(): c for c in rdf.columns}
        if "session" not in cols or "regime" not in cols:
            print(f"[warn] regimeSeries: {path.name} has no session/regime column — all-null series emitted", file=sys.stderr)
            return breadth_out
        sub_col = cols.get("substate")
        by_session: dict[str, tuple] = {}
        for row in rdf[[cols["session"], cols["regime"]] + ([sub_col] if sub_col else [])].itertuples(index=False):
            by_session[str(row[0])[:10]] = (_clean(row[1]), _clean(row[2]) if sub_col else None)
        matched = 0
        for _i, _d in enumerate(dates):
            hit = by_session.get(str(_d)[:10])
            if hit is None:
                continue
            breadth_out["regimeSeries"][_i] = hit[0]
            breadth_out["regimeSubstate"][_i] = hit[1]
            matched += 1
        print(f"breadth regimeSeries: {matched}/{len(dates)} sessions from {path.name} "
              f"({len(dates) - matched} null — bands drawn only where known)")
    except Exception as exc:   # never let a secondary store break the build
        print(f"[warn] regimeSeries unavailable: {exc}", file=sys.stderr)
    return breadth_out


# ─────────────────────────────────────────────────────────────────────────────
# XP dial inputs — P0 XP FIX (owner spec 2026-09-23)
# ─────────────────────────────────────────────────────────────────────────────
# manas_os.regime.xp's recursion (weights frozen, module never edited here) was
# calibrated on the NIFTYMIDSML400 index and its 4.5% move buckets. The builder
# used to feed it the WHOLE EOD map (~2,900 names, penny stocks included) at a
# 4% threshold: the smoothed advancer count came out ~187 instead of ~400-names'
# worth, and because XP recurses on yesterday's XP (0.592*log(XP_prev)) the
# inflation compounded until it pinned at xp.py's 250 display cap — which then
# HID the fault. XP inputs are therefore computed on the constituent universe
# only. The whole-map up4/down4/above*dma series are untouched: they feed the
# other instruments (ratios, MBI, lamps) and are not the XP calibration.
MIDSMALL400_CSV = REPO / "manas_os" / "data" / "niftymidsml400_constituents.csv"
XP_UP_THRESHOLD = 4.5       # percent — the 4.5%+ advancer bucket the formula uses
XP_DOWN_THRESHOLD = -4.5    # percent — the 4.5%- decliner bucket (term-5 penalty)
# The buckets are fed as % OF THE CONSTITUENT UNIVERSE (not raw counts), floored at
# one-stock-equivalent — exactly what manas_os/sources/universe_breadth.py stores in
# breadth_daily.up_4pct/down_4pct (the rows xp_for_date reads). Measured reason: raw
# counts blow the recursion up (the whole-map 253-session replay pinned at the 250 cap
# in 10 sessions and read >60 in 69/234, vs the production reference never above 82.8
# in the same window); the floor keeps a zero-count day out of log(0), which would
# otherwise add +1.39 to log_XP (ln(1e-9)*0.067) and spike the dial.
XP_COUNT_FLOOR_PCT = 0.25
XP_SUSPECT_ABOVE = 60.0     # reference tops out ~30; above this the build FLAGS
XP_CAP_DISPLAY = 250.0      # xp.py's own cap, detected (never applied) here


def midsml400_symbols(csv_path: Path | None = None) -> list[str]:
    """NIFTYMIDSML400 constituent symbols — the universe xp.py was calibrated on.

    SURVIVORSHIP CAVEAT: the free feed carries only TODAY's published list, so a
    historic replay applies today's membership to every past session (names added
    to the index later count throughout; names since dropped still count). Against
    a ~400-name index whose membership drifts slowly, the level and the 4.5%
    bucket counts stay on the calibrated scale — the previous whole-map universe
    (~2,900 names incl. penny stocks) did not. Returns [] when the list is absent.
    """
    path = csv_path or MIDSMALL400_CSV
    if not path.exists():
        return []
    try:
        frame = pd.read_csv(path, encoding="utf-8-sig")
    except Exception as exc:
        print(f"[warn] XP: constituent list unreadable ({exc})", file=sys.stderr)
        return []
    cols = {str(c).strip().lower(): c for c in frame.columns}
    sym_col = cols.get("symbol")
    if sym_col is None:
        print(f"[warn] XP: {path.name} has no Symbol column", file=sys.stderr)
        return []
    out: list[str] = []
    seen: set[str] = set()
    for raw in frame[sym_col]:
        sym = str(raw).strip().upper()
        if sym and sym not in seen:
            seen.add(sym)
            out.append(sym)
    return out


def xp_input_series(dates: list[dt.date], data_by_sym: dict[str, dict], const_syms: list[str]) -> dict:
    """Per-session XP inputs on the CONSTITUENT universe only (P0 XP FIX).

    up45   = % of the matched constituent universe up   >= +4.5% (xp.py z_state input)
    down45 = % of the matched constituent universe down <= -4.5% (xp.py term-5 penalty)
    p10    = % of constituents above their 10-DMA (of those with close + DMA)
    p20    = % of constituents above their 20-DMA

    The buckets are percentages, floored at XP_COUNT_FLOOR_PCT — the exact form
    manas_os/sources/universe_breadth.py writes into breadth_daily and therefore the
    form xp.py was calibrated against. Raw counts are kept in the payload as
    up45_count/down45_count for audit, but are NOT fed to the recursion.

    ``n_constituents_matched`` is the per-session LIVE count (data actually present
    that session), so a suspension or a fresh listing shows up in the payload
    instead of being silently counted as a non-mover. A session is None only when
    no constituent had a usable close (warm-up gap) — never zero-filled.
    Returns {"per_session": [ {..}|None ], "up45"/"down45"/"p10"/"p20"/"n_live":
    lists aligned to dates, "n_matched": int, "n_constituents": int}.
    """
    n_days = len(dates)
    matched = [s for s in const_syms if s in data_by_sym]
    out: dict = {
        "per_session": [None] * n_days,
        "up45": [None] * n_days, "down45": [None] * n_days,
        "p10": [None] * n_days, "p20": [None] * n_days, "n_live": [None] * n_days,
        "n_matched": len(matched), "n_constituents": len(const_syms),
    }
    if not matched or n_days == 0:
        return out

    close_matrix: list[list] = []
    chg_matrix: list[list] = []
    for sym in matched:
        s = data_by_sym[sym]
        date_to_idx = {d: i for i, d in enumerate(s["dates"])}
        close_matrix.append([s["closes"][date_to_idx[d]] if d in date_to_idx else np.nan for d in dates])
        chg_matrix.append([s["changes"][date_to_idx[d]] if d in date_to_idx else np.nan for d in dates])

    close_df = pd.DataFrame(close_matrix, index=matched, columns=dates).T
    chg_df = pd.DataFrame(chg_matrix, index=matched, columns=dates).T
    live = close_df.notna()
    n_live = live.sum(axis=1)
    up_cnt = chg_df.ge(XP_UP_THRESHOLD).sum(axis=1)
    down_cnt = chg_df.le(XP_DOWN_THRESHOLD).sum(axis=1)

    pct: dict[int, pd.Series] = {}
    for window in (10, 20):
        dma = close_df.rolling(window).mean()
        ok = close_df.notna() & dma.notna()
        pct[window] = 100 * (close_df > dma).where(ok).sum(axis=1) / ok.sum(axis=1).replace(0, np.nan)

    def _num(v) -> float | None:
        return None if pd.isna(v) else round(float(v), 2)

    for i in range(n_days):
        live_i = int(n_live.iloc[i])
        if live_i == 0:
            continue
        up_i, down_i = int(up_cnt.iloc[i]), int(down_cnt.iloc[i])
        rec = {
            "up45": round(max(up_i / live_i * 100.0, XP_COUNT_FLOOR_PCT), 3),
            "down45": round(max(down_i / live_i * 100.0, XP_COUNT_FLOOR_PCT), 3),
            "up45_count": up_i,
            "down45_count": down_i,
            "p10": _num(pct[10].iloc[i]),
            "p20": _num(pct[20].iloc[i]),
            "n_constituents_matched": live_i,
        }
        out["per_session"][i] = rec
        out["up45"][i] = rec["up45"]
        out["down45"][i] = rec["down45"]
        out["p10"][i] = rec["p10"]
        out["p20"][i] = rec["p20"]
        out["n_live"][i] = live_i
    return out


# ══════════════════════════════════════════════════════════════════════════
# MBI — the market-health block (Desk V2 §4.1-§4.2, handoff Step 2)
# STEP 2 (Desk V2 handoff 2026-09-26): the MBI engine now LIVES in tools/mbi.py
# and is imported here, so the builder and the tests run ONE implementation. The
# block was moved verbatim out of this file on 2026-09-26 - see tools/mbi.py's
# header for the reason. Kept as a single import so there is no second copy to drift.
from tools.mbi import (  # noqa: E402
    MBI_THRESHOLDS, mbi_columns, mbi_day, compute_mbi,
    t2_sentence, describe_mbi_day, _FIXED_SENTENCES,
    to_js as mbi_to_js,
)



def xp_band_edges() -> dict | None:
    """B1 (P3-30): the XP dial's band arcs — thresholds IMPORTED from
    manas_os.regime.snapshot (snapshot.py:33-35), never re-typed here.

    Shape: ``{band_name: exclusive upper bound | None}`` — ``"LOW": 15.0`` reads
    "LOW < 15"; ``"EXTREME": None`` is the open-ended top band (>= 100). Keys are
    in band order (JSON/JS preserve insertion order) so the client can walk them
    to draw the arcs; the client reads these from the payload and never
    hard-codes them. None (not {}) when the module is unimportable — a missing
    band definition is never replaced by a fabricated 0.
    """
    try:
        from manas_os.regime.snapshot import (
            XP_BAND_LOW_MAX,
            XP_BAND_BUILDING_MAX,
            XP_BAND_STRONG_MAX,
        )
        return {
            "LOW": float(XP_BAND_LOW_MAX),
            "BUILDING": float(XP_BAND_BUILDING_MAX),
            "STRONG": float(XP_BAND_STRONG_MAX),
            "EXTREME": None,
        }
    except Exception as _exc:
        print(f"[warn] XP bands unavailable: {_exc}", file=sys.stderr)
        return None


# B4 (P3-33): the per-symbol 16-year panel — the only store with a real per-symbol
# sma50 per session (the breadth frame carries universe-level aggregates only).
PANEL_16Y = HERE / "history" / "panel_16y.parquet"


def sector_above50_payload(date_strs: list[str], sector_of: dict[str, str],
                           sessions: int = 60, panel_path: Path | None = None) -> dict | None:
    """B4 (P3-33): per-sector share of mapped names closing above their 50DMA.

    Inputs: the LAST `sessions` breadth dates (iso strings — aligned to
    ``DATA.breadth.dates``, the same window the heartbeat scrub indexes) and the
    builder's own CURRENT-session sector mapping (`sector_of` — the same resolver
    that writes each map row's ``sector`` field, W15-D8).

    A panel row counts on a date only when it has >= 50 bars of history (panel
    ``sma50`` not null — the panel's own 50-bar min-period rule) and a close;
    ``pct`` = 100 * count(close > sma50) / count(counted rows). A date with no
    counted rows for a sector emits None — a missing observation is never
    rendered as "0% above".

    ETFs, ``(unmapped)`` and ``(lookup failed)`` never enter the join.
    ``n[name]`` = the counted rows (the denominator) of the sector's most recent
    non-null cell in the window — the sample size behind its latest %.

    In addition to the unchanged aggregate, returns per-date numerator,
    denominator, current-mapped cohort, and compact member states so a selected
    date can be checked without borrowing ``n`` from a later date. Duplicate
    eligible rows preserve the old aggregate but mark detail unavailable.
    None when the panel is missing/unreadable — never a silently-empty strip.
    """
    win = list(date_strs)[-sessions:]
    wanted = {s: sec for s, sec in sector_of.items()
              if sec and sec not in (UNMAPPED, "(lookup failed)")}
    if not win or not wanted:
        return None
    path = panel_path or PANEL_16Y
    cols = ["date", "sym", "c", "sma50"]
    try:
        # The panel stores `date` as arrow date32 — filter literals must be date
        # objects (string literals raise inside pyarrow for short lists). A panel
        # stored as text falls back to an unfiltered read; either way the column
        # is normalised to iso strings and the window re-sliced below, so the
        # join is exact whatever the reader hands back.
        days = [dt.date.fromisoformat(str(d)[:10]) for d in win]
        df = pd.read_parquet(path, columns=cols, filters=[("date", "in", days)])
    except Exception:
        try:
            df = pd.read_parquet(path, columns=cols)
        except Exception as _exc:
            print(f"[warn] sectorAbove50: panel unreadable ({_exc}) — key ships null",
                  file=sys.stderr)
            return None
    df = df.assign(date=df["date"].astype(str).str.slice(0, 10))
    df = df[df["date"].isin(win)]
    panel_dates = sorted(set(df["date"].astype(str)))
    panel_through = panel_dates[-1] if panel_dates else None
    df = df[df["sym"].isin(wanted)]
    mapped_rows = df.assign(sector=df["sym"].map(wanted))
    eligible = mapped_rows[mapped_rows["sma50"].notna() & mapped_rows["c"].notna()].copy()
    duplicate_rows = eligible.duplicated(["sym", "date"], keep=False)
    duplicate_cells = {(str(row.sym), str(row.date)) for row in eligible[duplicate_rows].itertuples()}
    eligible = eligible.assign(above=(eligible["c"] > eligible["sma50"]))
    agg = eligible.groupby(["sector", "date"], sort=True)["above"].agg(["sum", "count"])
    cells = {(str(sec), str(day)): (int(row["sum"]), int(row["count"]))
             for (sec, day), row in agg.iterrows()}
    sectors: dict[str, list] = {}
    n_out: dict[str, int | None] = {}
    denominators: dict[str, list[int | None]] = {}
    numerators: dict[str, list[int | None]] = {}
    cohorts: dict[str, list[str]] = {}
    members: dict[str, dict[str, str]] = {}
    detail_status: dict[str, list[str]] = {}
    for sec in sorted(set(wanted.values())):
        vals: list = []
        ns: list[int | None] = []
        ups: list[int | None] = []
        statuses: list[str] = []
        last_n: int | None = None
        sector_rows = eligible[eligible["sector"] == sec]
        mapped_sector_rows = mapped_rows[mapped_rows["sector"] == sec]
        cohort = sorted(sym for sym, member_sector in wanted.items() if member_sector == sec)
        member_states = {sym: ["."] * len(win) for sym in cohort}
        for day in win:
            hit = cells.get((sec, day))
            if hit and hit[1]:
                vals.append(round(100.0 * hit[0] / hit[1], 2))
                ns.append(hit[1])
                ups.append(hit[0])
                last_n = hit[1]
                day_rows = sector_rows[sector_rows["date"] == day]
                for row in day_rows.itertuples(index=False):
                    if (str(row.sym), day) not in duplicate_cells:
                        member_states[str(row.sym)][win.index(day)] = "1" if bool(row.above) else "0"
                statuses.append("duplicate_panel_rows" if any(
                    (sym, day) in duplicate_cells for sym in cohort) else "available")
            else:
                vals.append(None)
                ns.append(None)
                ups.append(None)
                statuses.append("no_eligible_measures" if (mapped_sector_rows["date"] == day).any()
                                 else "no_panel_rows")
        sectors[sec] = vals
        n_out[sec] = last_n
        denominators[sec] = ns
        numerators[sec] = ups
        cohorts[sec] = cohort
        members[sec] = {sym: "".join(state) for sym, state in member_states.items()}
        detail_status[sec] = statuses
    return {
        "dates": list(win), "sectors": sectors, "n": n_out,
        "counts": denominators, "aboveCounts": numerators,
        "cohorts": cohorts, "members": members, "detailStatus": detail_status,
            "panelObservedDates": panel_dates, "panelObservedThrough": panel_through,
            "panelObservedMeaning": "Any symbol rows in the requested window before current-sector filtering.",
            "panelSource": "history/panel_16y.parquet",
        "mappingAsOf": win[-1],
    }


def xp_replay(xp_inputs: dict, n_days: int, seed_xp: float = 15.0, seed_z: float = 20.0) -> tuple[list, dict]:
    """Run manas_os's XP recursion over the constituent inputs (P0 XP FIX).

    The recursion is IMPORTED, never re-implemented (xp.py is formula-frozen).
    Seeds are the manas defaults (15.0 / 20.0). Returns (series_xp, info).

    ``info['suspect']`` follows the uplift B0 rule, over the whole series: True
    when any session equals xp.py's ``_XP_CAP``, or XP stays at or above 100 for
    more than 20 consecutive sessions. A single reading above 60 is not enough.
    The value is NOT clamped or rewritten here. ``suspect_reason`` quotes which
    clause fired (or None). ``sessions_at_cap`` counts values that reached the cap.
    """
    from manas_os.regime.xp import compute_xp
    from manas_os.regime.snapshot import xp_band

    series_xp: list = [None] * n_days
    xp_prev: float = float(seed_xp)
    z_prev: float = float(seed_z)
    for _i in range(n_days):
        rec = xp_inputs["per_session"][_i]
        if rec is None:
            continue  # warm-up gap: hold state, emit no value
        _u45, _d45, _p10, _p20 = rec["up45"], rec["down45"], rec["p10"], rec["p20"]
        if _u45 is None or _d45 is None or _p10 is None or _p20 is None:
            continue
        xp_prev, z_prev = compute_xp(float(_u45), float(_d45), float(_p10), float(_p20), xp_prev, z_prev)
        series_xp[_i] = round(float(xp_prev), 2)

    known = [v for v in series_xp if v is not None]
    delta20 = None
    for _j in range(len(series_xp) - 21, -1, -1):
        if series_xp[_j] is not None:
            delta20 = round(float(xp_prev) - float(series_xp[_j]), 1)
            break
    suspect, suspect_reason = xp_is_suspect(series_xp)
    at_cap = sum(1 for v in known if v >= XP_CAP_DISPLAY)
    over = [v for v in known if v > XP_SUSPECT_ABOVE]
    info: dict = {
        "latest": round(float(xp_prev), 2) if known else None,
        "band": xp_band(float(xp_prev)) if known else None,
        "bands": xp_band_edges(),  # B1 (P3-30): arcs read from the payload, never hard-coded in JS
        "delta20": delta20,
        "z": round(float(z_prev), 2) if known else None,
        "seeded": True,
        "universe": "NIFTYMIDSML400",
        "threshold_pct": XP_UP_THRESHOLD,
        "suspect": suspect,
        "suspect_reason": suspect_reason,
        "sessions": len(known),
        "sessions_over_60": len(over),
        "sessions_at_cap": at_cap,
        "xp_min": round(min(known), 2) if known else None,
        "xp_max": round(max(known), 2) if known else None,
    }
    if suspect:
        print(f"[warn] XP SUSPECT: {suspect_reason} "
              f"(max {max(known):.2f}, latest {info['latest']}, at_cap {at_cap}) — "
              f"value kept as xp.py returned it, never silently pinned",
              file=sys.stderr)
    return series_xp, info


def xp_is_suspect(series) -> tuple[bool, str | None]:
    """B0: suspect only if a session equals ``_XP_CAP``, or XP ≥ 100 for > 20 in a row.

    A gap (None) breaks the run. One session at 72 with the rest below 30 is
    not suspect. The cap constant is xp.py's own ``_XP_CAP``, not a local copy.
    """
    from manas_os.regime.xp import _XP_CAP
    values = list(series or [])
    reasons: list[str] = []
    if any(v is not None and abs(float(v) - float(_XP_CAP)) < 1e-6 for v in values):
        reasons.append(f"session equals _XP_CAP ({_XP_CAP:g})")
    run = 0
    best = 0
    for v in values:
        if v is not None and float(v) >= 100.0:
            run += 1
            if run > best:
                best = run
        else:
            run = 0
    if best > 20:
        reasons.append(f"XP >= 100 for {best} consecutive sessions")
    if not reasons:
        return False, None
    return True, "; ".join(reasons)


def market50_member_payload(dates: list[dt.date], close_df: pd.DataFrame,
                            sma50_df: pd.DataFrame, sessions: int = 60) -> dict:
    """Expose the exact members behind the existing market above-50DMA series.

    This is a descriptive view of the same close/SMA eligibility matrix used by
    ``compute_breadth_and_regime``. A state is ``1`` above, ``0`` at/below, or
    ``.`` when either input is missing. It adds no alternate average or measure.
    """
    win = list(dates)[-sessions:]
    symbols = sorted(str(sym) for sym in close_df.columns)
    states = {sym: [] for sym in symbols}
    counts: list[int] = []
    above_counts: list[int] = []
    for day in win:
        above = eligible = 0
        if day not in close_df.index or day not in sma50_df.index:
            for sym in symbols:
                states[sym].append(".")
            counts.append(0)
            above_counts.append(0)
            continue
        close_row = close_df.loc[day]
        average_row = sma50_df.loc[day]
        for sym in symbols:
            close = close_row[sym]
            average = average_row[sym]
            if pd.isna(close) or pd.isna(average):
                states[sym].append(".")
                continue
            eligible += 1
            is_above = bool(close > average)
            above += int(is_above)
            states[sym].append("1" if is_above else "0")
        counts.append(eligible)
        above_counts.append(above)
    return {
        "dates": [day.isoformat() if hasattr(day, "isoformat") else str(day)[:10] for day in win],
        "symbols": symbols,
        "states": {sym: "".join(state) for sym, state in states.items()},
        "counts": counts,
        "aboveCounts": above_counts,
        "source": "loaded canonical dated bhavcopy sessions",
        "sourceThrough": (win[-1].isoformat() if win else None),
        "sourceSessionCount": len(dates),
        "calendarNote": "Observed source sessions only; exchange-calendar completeness is not certified.",
    }


def compute_breadth_and_regime(dates: list[dt.date], data_by_sym: dict[str, dict],
                               sector_of: dict[str, str] | None = None) -> tuple[dict, dict]:
    """Calculate breadth metrics and institutional regime_v2 state.

    `sector_of` (optional) is the CURRENT session's symbol→sector mapping — the
    same resolver that writes each map row's `sector` field. It only feeds the
    B4 `sectorAbove50` addition; callers that pass no mapping (tests, replays)
    get `sectorAbove50 = null`.
    """
    n_days = len(dates)
    if n_days == 0:
        return {}, {}

    # Build matrix of daily changes and closes aligned by session date
    syms = sorted(data_by_sym.keys())
    chg_matrix = []
    close_matrix = []

    for sym in syms:
        s = data_by_sym[sym]
        date_to_idx = {d: i for i, d in enumerate(s["dates"])}
        c_row = [s["closes"][date_to_idx[d]] if d in date_to_idx else np.nan for d in dates]
        chg_row = [s["changes"][date_to_idx[d]] if d in date_to_idx else np.nan for d in dates]
        close_matrix.append(c_row)
        chg_matrix.append(chg_row)

    chg_df = pd.DataFrame(chg_matrix, index=syms, columns=dates).T
    close_df = pd.DataFrame(close_matrix, index=syms, columns=dates).T

    live = close_df.notna()
    # A day with NO live symbols must read as unavailable, never as a division by
    # zero and never as a fabricated 0. `replace(0, pd.NA)` did express that, but
    # it promoted this int column to pandas' nullable dtype, so the division below
    # produced `NAType` and `nums()`'s `.astype("float64")` raised
    # "float() argument must be ... not 'NAType'" - a crash on the current session
    # (2026-10-06) that killed the whole build. Mask the zero rows to NaN instead:
    # float dtype, genuine NaN, and `nums()` already maps NaN to None.
    universe = live.sum(axis=1).replace(0, np.nan)

    def nums(series_vals) -> list:
        return [None if pd.isna(v) else round(float(v), 2) for v in pd.Series(series_vals).astype("float64")]

    def ints(series_vals) -> list:
        return [None if pd.isna(v) else int(v) for v in pd.Series(series_vals)]

    adv = chg_df.gt(0).sum(axis=1)
    dec = chg_df.lt(0).sum(axis=1)
    up4 = chg_df.ge(4).sum(axis=1)
    down4 = chg_df.le(-4).sum(axis=1)

    series: dict[str, list] = {
        "advances": ints(adv),
        "declines": ints(dec),
        "up4": ints(up4),
        "down4": ints(down4),
        "netBreadth": nums(100 * (adv - dec) / universe),
        "ratio5": nums(up4.rolling(5).sum() / down4.rolling(5).sum().replace(0, np.nan)),
        "ratio10": nums(up4.rolling(10).sum() / down4.rolling(10).sum().replace(0, np.nan)),
    }

    for window in (10, 20, 50, 200):
        dma = close_df.rolling(window).mean()
        ok = close_df.notna() & dma.notna()
        series[f"above{window}dma"] = nums(100 * (close_df > dma).where(ok).sum(axis=1) / ok.sum(axis=1).replace(0, np.nan))
        if window == 50:
            market50_detail = market50_member_payload(dates, close_df, dma)

    hi = close_df.rolling(min(126, n_days), min_periods=min(60, n_days)).max()
    lo = close_df.rolling(min(126, n_days), min_periods=min(60, n_days)).min()
    nh = (close_df >= hi).where(close_df.notna()).sum(axis=1)
    nl = (close_df <= lo).where(close_df.notna()).sum(axis=1)
    series["newHighs"] = ints(nh)
    series["newLows"] = ints(nl)
    nh_pct = 100 * nh / universe
    nl_pct = 100 * nl / universe
    series["netNhNl"] = nums(nh_pct - nl_pct)
    series["hlLogic"] = nums(pd.Series([min(a, b) if pd.notna(a) and pd.notna(b) else np.nan for a, b in zip(nh_pct, nl_pct)]).rolling(10).mean())
    ret_5 = (close_df / close_df.shift(5) - 1.0) * 100.0
    ret_20 = (close_df / close_df.shift(20) - 1.0) * 100.0
    series["up15in5"] = ints(ret_5.ge(15.0).sum(axis=1))
    series["down15in5"] = ints(ret_5.le(-15.0).sum(axis=1))
    series["up25in20"] = ints(ret_20.ge(25.0).sum(axis=1))
    series["down25in20"] = ints(ret_20.le(-25.0).sum(axis=1))

    # OWNER-REQUEST 2026-09-19 / P0 XP FIX 2026-09-23: XP dial + MBI ratios from
    # manas_os. The formulas are reference-calibrated and marked never-tweak, so
    # they are IMPORTED, not re-implemented. XP recurses on its OWN prior value,
    # so it must be fed the inputs it was calibrated on: NIFTYMIDSML400
    # constituents and the 4.5% move buckets — never the whole ~2,900-name map at
    # 4% (that inflated the smoothed advancer count ~187 vs ~400-names' worth and,
    # through the 0.592*log(XP_prev) term, compounded until it pinned at xp.py's
    # 250 cap). The whole-map up4/down4/above*dma series above are deliberately
    # UNCHANGED — they feed the ratios/MBI/lamps, which are not XP inputs.
    series["xp"] = [None] * n_days
    series["xp_inputs"] = [None] * n_days
    xp_info: dict = {"latest": None, "band": None, "z": None, "seeded": True,
                     "universe": "NIFTYMIDSML400", "suspect": False,
                     "bands": xp_band_edges()}
    mbi: dict | None = None
    try:
        from manas_os.regime.snapshot import compute_mbi

        _const = midsml400_symbols()
        if not _const:
            # No silent whole-map fallback: feeding the wrong universe is the P0 bug.
            print("[warn] XP: NIFTYMIDSML400 constituent list missing — XP left empty "
                  "(no whole-map fallback; that was the P0 bug)", file=sys.stderr)
        else:
            _xp_in = xp_input_series(dates, data_by_sym, _const)
            series["xp_inputs"] = _xp_in["per_session"]
            print(f"breadth XP inputs: {_xp_in['n_matched']}/{_xp_in['n_constituents']} constituents "
                  f"matched, threshold {XP_UP_THRESHOLD}%, universe NIFTYMIDSML400")
            if _xp_in["n_matched"] == 0:
                print("[warn] XP: no constituent has corpus data — XP left empty", file=sys.stderr)
            else:
                series["xp"], xp_info = xp_replay(_xp_in, n_days)
                xp_info["constituents_matched"] = _xp_in["n_matched"]
        mbi = compute_mbi({
            "pct_above_10dma": series["above10dma"][-1],
            "pct_above_20dma": series["above20dma"][-1],
            "pct_above_50dma": series["above50dma"][-1],
            "up_4pct": series["up4"][-1],
            "down_4pct": series["down4"][-1],
        })
    except Exception as _exc:
        print(f"[warn] XP/MBI unavailable: {_exc}", file=sys.stderr)

    breadth_out = {
        "dates": [d.isoformat() for d in dates],
        "universe": universe.astype("Int64").tolist(),
        "series": series,
        "market50Detail": market50_detail,
        "xp": xp_info,
        "mbi": mbi,
        "labels": {
            "xp": "XP breadth energy (MidSmallcap 400)",
            "netBreadth": "net breadth: risers minus fallers, per 100",
            "ratio5": "5-day ratio (Stockbee): stocks that rose 4% or more divided by stocks that fell 4% or more",
            "ratio10": "10-day ratio (Stockbee): the same 4% move count over 10 sessions",
            "above10dma": "share of stocks above their 10-day average",
            "above20dma": "share of stocks above their 20-day average",
            "above50dma": "share of stocks above their 50-day average",
            "above200dma": "share of stocks above their 200-day average",
            "netNhNl": "new highs minus new lows, 6-month window",
            "hlLogic": "high-low logic index: 10-session mean of the smaller of the new-high and new-low shares (Fosback)",
            "up15in5": "stocks >=15% up in 5 sessions (compounded)",
            "down15in5": "stocks >=15% down in 5 sessions (compounded)",
            "up25in20": "stocks >=25% up in 20 sessions (compounded)",
            "down25in20": "stocks >=25% down in 20 sessions (compounded)",
        }
    }

    # V1 Phase 6 (§6.1): per-session regime history for the Breadth Command
    # screen's heartbeat bands. Isolated on purpose — see the helper's docstring.
    emit_breadth_regime_series(breadth_out)

    # B4 (P3-33): per-sector 50DMA participation over the last 60 sessions, joined
    # to THIS session's sector mapping (the same resolver that writes each row's
    # `sector` field). None when the mapping or the panel is unavailable — the
    # client hatches what has no data; nothing here fabricates a value.
    breadth_out["sectorAbove50"] = (
        sector_above50_payload(breadth_out["dates"], sector_of) if sector_of else None)

    # B6 (P3-35, optional): index–breadth divergence flag — NOT built. No
    # NIFTYMIDSML400 closes exist for the same 253 sessions anywhere this builder
    # can reach (checked 2026-09-23: SatMaps/history/*.parquet carry no index
    # closes, SatMaps/data/ has none, the breadth series is aggregate-only,
    # koreanguy/data/market/reference/indices.parquet has no MIDSML400, and
    # manas.db sector_index_prices stops at 2026-09-10 and misses 2026-01-01..23
    # — 230/253 sessions). The flag would live HERE, next to this comment, as
    # breadth_out["divergence"] = {"flag": bool, "text": "divergence: index up,
    # fewer stocks joining"}; until an index close series covers the window:
    # skipped: no index closes

    # Market Regime v2 Classification
    curr_above50 = series["above50dma"][-1]
    curr_above50_val = curr_above50 / 100.0 if curr_above50 is not None else 0.50
    past_above50 = series["above50dma"][-6] if len(series["above50dma"]) >= 6 else curr_above50
    slope_5d = (curr_above50 - past_above50) / 100.0 if (curr_above50 is not None and past_above50 is not None) else 0.0

    curr_nhnl = series["netNhNl"][-1]
    curr_nhnl_ratio = (curr_nhnl / 100.0) if curr_nhnl is not None else 0.0

    # Direction & Participation Tape Metrics
    med_ret = round(float(np.nanmedian(chg_df.iloc[-1])), 2)
    adv_count = int(adv.iloc[-1])
    dec_count = int(dec.iloc[-1])
    net_breadth = adv_count - dec_count
    
    slope_pp = round(slope_5d * 100.0, 1)
    slope_word = "narrowing" if slope_pp <= -3.0 else ("broadening" if slope_pp >= 3.0 else "stable")
    
    q75 = float(np.nanpercentile(chg_df.iloc[-1], 75))
    q25 = float(np.nanpercentile(chg_df.iloc[-1], 25))
    dispersion = round(q75 - q25, 2)

    # Volume ratio across the last 25 sessions with constant symbol set
    w_vol = min(25, n_days)
    if w_vol > 1:
        const_syms = [s for s in syms if len(data_by_sym[s]["turnovers"]) >= w_vol]
        if const_syms:
            turnovers_daily = [
                sum(data_by_sym[s]["turnovers"][-w_vol + k] for s in const_syms)
                for k in range(w_vol)
            ]
            baseline_mean = sum(turnovers_daily[:-1]) / (len(turnovers_daily) - 1)
            vol_ratio = (turnovers_daily[-1] / baseline_mean) if baseline_mean > 0 else 1.0
        else:
            vol_ratio = 1.0
    else:
        vol_ratio = 1.0

    top_regime = "BULL" if curr_above50_val >= 0.60 else ("BEAR" if curr_above50_val <= 0.40 else "CHOP")

    # Dynamic flip session and sessions since flip derived from breadth series
    a50_series = series["above50dma"]
    regs = [
        "BULL" if (v is not None and v >= 60.0) else ("BEAR" if (v is not None and v <= 40.0) else "CHOP")
        for v in a50_series
    ]
    flip_idx = 0
    for k in range(len(regs) - 2, -1, -1):
        if regs[k] != top_regime:
            flip_idx = k + 1
            break
    flip_session = dates[flip_idx].isoformat()
    sessions_since_flip = len(regs) - 1 - flip_idx

    substate = "BALANCED"
    if classify_substate:
        substate, _ = classify_substate(
            regime=top_regime, slope=slope_5d, nhnl=curr_nhnl_ratio,
            volume_ratio=vol_ratio, sessions_since_flip=sessions_since_flip, last_flip_to=top_regime
        )
    else:
        substate = f"{top_regime}_EXPANSION" if top_regime == "BULL" else f"{top_regime}_CONSOLIDATION"

    regime_out = {
        "regime": top_regime,
        "substate": substate,
        "slopeWord": slope_word,
        "medianReturn": med_ret,
        "advCount": adv_count,
        "decCount": dec_count,
        "netBreadth": net_breadth,
        "breadthAbove50dma": round(curr_above50_val * 100, 1),
        "breadthAbove20dma": round(float(series["above20dma"][-1]), 1) if series.get("above20dma") and series["above20dma"][-1] is not None else None,
        "breadthAbove200dma": round(float(series["above200dma"][-1]), 1) if series.get("above200dma") and series["above200dma"][-1] is not None else None,
        "breadthSlope5d": slope_pp,
        "netNhnlRatio": round(curr_nhnl_ratio * 100, 1),
        "returnDispersion": dispersion,
        "volumeRatio": round(vol_ratio, 2),
        "flipSession": flip_session,
        "sessionsSinceFlip": sessions_since_flip
    }

    return breadth_out, regime_out


def compute_rrg(dates: list[dt.date], data_by_sym: dict[str, dict], sector_of: dict[str, str], benchmark_window: int = 14, tails: int = 10) -> dict:
    """Relative Rotation Graph: sector composites vs universe benchmark."""
    if len(dates) < benchmark_window + tails:
        return {"sectors": [], "quadrants": {}}

    # Map sector to symbols
    sec_syms: dict[str, list[str]] = {}
    for sym, sec in sector_of.items():
        if sec and not sec.startswith("("):
            sec_syms.setdefault(sec, []).append(sym)

    # Compute universe equal-weight composite
    syms = [s for s in data_by_sym if s in sector_of]
    if not syms:
        return {"sectors": [], "quadrants": {}}

    # Normalized series per stock
    norm_series: dict[str, list[float]] = {}
    for s in syms:
        closes = data_by_sym[s]["closes"]
        if len(closes) == len(dates) and closes[0] > 0:
            norm_series[s] = [c / closes[0] for c in closes]

    if not norm_series:
        return {"sectors": [], "quadrants": {}}

    uni_comp = [sum(norm_series[s][i] for s in norm_series) / len(norm_series) for i in range(len(dates))]

    out_sectors = []
    for sec, members in sorted(sec_syms.items()):
        valid_m = [m for m in members if m in norm_series]
        if len(valid_m) < 4:
            continue
        sec_comp = [sum(norm_series[m][i] for m in valid_m) / len(valid_m) for i in range(len(dates))]

        rs = [s / u if u > 0 else 1.0 for s, u in zip(sec_comp, uni_comp)]
        rs_s = pd.Series(rs)
        ratio_s = 100.0 * rs_s / rs_s.rolling(benchmark_window).mean()
        mom_s = 100.0 * ratio_s / ratio_s.rolling(benchmark_window).mean()

        tail_pts = []
        for i in range(len(dates) - tails, len(dates)):
            if pd.notna(ratio_s.iloc[i]) and pd.notna(mom_s.iloc[i]):
                tail_pts.append({
                    "date": dates[i].isoformat(),
                    "x": round(float(ratio_s.iloc[i]), 2),
                    "y": round(float(mom_s.iloc[i]), 2)
                })

        if not tail_pts:
            continue

        last = tail_pts[-1]
        quadrant = ("LEADING" if last["x"] >= 100 and last["y"] >= 100 else
                    "WEAKENING" if last["x"] >= 100 else
                    "IMPROVING" if last["y"] >= 100 else "LAGGING")

        # Heading angle in degrees
        dx = tail_pts[-1]["x"] - tail_pts[0]["x"]
        dy = tail_pts[-1]["y"] - tail_pts[0]["y"]
        angle = round(math.degrees(math.atan2(dy, dx)), 1) if (dx != 0 or dy != 0) else 0.0

        out_sectors.append({
            "sector": sec,
            "members": len(valid_m),
            "tail": tail_pts,
            "quadrant": quadrant,
            "x": last["x"],
            "y": last["y"],
            "angle": angle
        })

    out_sectors.sort(key=lambda r: -(r["x"] + r["y"]))
    total_sec_syms = sum(len(m) for m in sec_syms.values())
    total_secs = len(sec_syms)
    inc_syms = sum(s["members"] for s in out_sectors)
    inc_secs = len(out_sectors)

    return {
        "sectors": out_sectors,
        "benchmark": "equal-weight universe composite (bhavcopy)",
        "window": benchmark_window,
        "tails": tails,
        "excludedSymbols": total_sec_syms - inc_syms,
        "excludedSectors": total_secs - inc_secs,
        "totalSymbols": total_sec_syms,
        "totalSectors": total_secs,
    }


# ─────────────────────────────────────────────────────────────────────────────
# G62: RMV — Relative Measured Volatility, pine-exact
# Source: indicators/30_volatility/rmv.txt, section "CORE CALCULATION" (lines 149-206).
#
#   numerator  : BODY (= abs(open - close)) when
#                  (a) today's range <= absTightMult(0.75) * ATR(absTightAtrLen=5)[1]  → absolute-tightness gate
#                  or (b) openPos > 50 AND closePos > 50 → "rejection bar" (both endpoints in the upper half),
#                where xPos = (x - low) / max(high - low, syminfo.mintick) * 100
#                otherwise RANGE (= high - low) — a real expansion bar.
#   denominator: max(ATR(atrLen=3)[1], MAX(high - low, atrLen=3)[1]) — PRIOR bars only, today EXCLUDED,
#                so an expansion bar cannot inflate its own baseline.
#   epsilon    : max(0.001, close * 0.0001) guards a zero denominator.
#   rmv        : min(numerator / max(denominator, epsilon) * 50, 100)
#   rmvSmooth  : SMA(rmv, smoothLen=5) — filters single-bar dips, shows *structural* tightness.
#
# Tiers (pine GROUP 2 defaults): very-tight 10 · tight 15 (the A+ eligibility gate) · warm 20.
# Reading guide (pine header): RMV <= 20 very tight · ≈ 50 neutral · >= 75 expansion · 100 capped.
RMV_ATR_LEN = 3                    # atrLen default — tightness baseline horizon
RMV_ABS_TIGHT_ATR_LEN = 5          # absTightAtrLen default
RMV_ABS_TIGHT_MULT = 0.75          # absTightMult default
RMV_SMOOTH_LEN = 5                 # smoothLen default
RMV_VERY_TIGHT_LEVEL = 10.0        # veryTightLevel
RMV_TIGHT_LEVEL = 15.0             # tightLevel — A+ gate ("RMV <= tight")
RMV_WARM_LEVEL = 20.0              # warmLevel — histogram / rank-4 boundary
RMV_MINTICK = 0.01                 # syminfo.mintick for NSE equities — rangeSafe floor
RMV_MIN_BARS = 15                  # below this the smoothed series is all-warmup (no usable value)


def _wilder_rma(values: np.ndarray, length: int) -> np.ndarray:
    """Pine `ta.rma`: seeded with the SMA of the first `length` values, then Wilder smoothing.

    This is what `ta.atr(n)` is built on in Pine v5 (ta.atr = ta.rma(ta.tr, n)) — not a plain
    SMA of true range. NaN until `length` bars have accumulated.
    """
    n = len(values)
    out = np.full(n, np.nan)
    if length < 1 or n < length:
        return out
    acc = float(np.mean(values[:length]))
    out[length - 1] = acc
    for i in range(length, n):
        acc = (acc * (length - 1) + values[i]) / length
        out[i] = acc
    return out


def _rmv_true_range(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray) -> np.ndarray:
    """Pine `ta.tr`: bar 0 = high - low, then max(h-l, |h-c[1]|, |l-c[1]|)."""
    n = len(closes)
    tr = np.empty(n, dtype=float)
    if n == 0:
        return tr
    tr[0] = highs[0] - lows[0]
    if n > 1:
        pc = closes[:-1]
        tr[1:] = np.maximum(highs[1:] - lows[1:],
                            np.maximum(np.abs(highs[1:] - pc), np.abs(lows[1:] - pc)))
    return tr


def _is_finite(value) -> bool:
    """True for a real number (guards None / NaN / non-numeric OHLC entries)."""
    try:
        return value is not None and math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def _iso10(value) -> str:
    """'YYYY-MM-DD' for a date/datetime object or a date-like string."""
    iso = value.isoformat() if hasattr(value, "isoformat") else str(value)
    return iso[:10]


def compute_rmv_raw_series(opens, highs, lows, closes) -> list[float | None]:
    """Bar-by-bar RAW RMV (0-100), pine CORE CALCULATION, before the SMA — None during warmup.

    Pre-warmup bars return None exactly where pine returns na: bar i needs `atrLen` prior bars
    for ta.atr(3)[1] and ta.highest(high-low, 3)[1], i.e. the first usable bar is index atrLen.
    `opens` may be None / short: without it the body and rejection rules are unavailable, so the
    numerator falls back to RANGE (never claims tightness the pine would not — see compute_rmv).
    """
    n = len(closes)
    if n == 0:
        return []
    h = np.asarray(highs, dtype=float)
    l = np.asarray(lows, dtype=float)
    c = np.asarray(closes, dtype=float)
    o = np.full(n, np.nan)
    if opens is not None and len(opens) >= n:
        o = np.asarray(opens, dtype=float)

    rng = h - l
    body = np.abs(o - c)                                   # NaN where opens are unavailable
    tr = _rmv_true_range(h, l, c)
    atr_base = _wilder_rma(tr, RMV_ATR_LEN)                # ta.atr(3)
    atr_abs = _wilder_rma(tr, RMV_ABS_TIGHT_ATR_LEN)       # ta.atr(5)
    rng_safe = np.maximum(rng, RMV_MINTICK)                # pine rangeSafe
    open_pos = (o - l) / rng_safe * 100.0                  # NaN when opens missing → rule False
    close_pos = (c - l) / rng_safe * 100.0

    out: list[float | None] = []
    for i in range(n):
        if i < RMV_ATR_LEN:
            out.append(None)                               # ta.atr(3)[1] / ta.highest(...)[1] still na
            continue
        a3_prior = float(atr_base[i - 1])                   # ATR(3)[1] — prior bars only
        hl3_prior = float(np.max(rng[i - RMV_ATR_LEN:i]))   # MAX(high-low, 3)[1] — prior bars only
        if not math.isfinite(a3_prior) or not math.isfinite(hl3_prior):
            out.append(None)
            continue
        a5_prior = float(atr_abs[i - 1]) if i >= RMV_ABS_TIGHT_ATR_LEN else float("nan")
        abs_tight = bool(math.isfinite(a5_prior) and rng[i] <= a5_prior * RMV_ABS_TIGHT_MULT)
        strong_oc = bool(open_pos[i] > 50.0 and close_pos[i] > 50.0)   # NaN-safe: comparisons are False
        use_body = (abs_tight or strong_oc) and math.isfinite(body[i])
        numerator = float(body[i]) if use_body else float(rng[i])
        denominator = max(a3_prior, hl3_prior)
        epsilon = max(0.001, float(c[i]) * 0.0001)
        out.append(min(numerator / max(denominator, epsilon) * 50.0, 100.0))
    return out


def compute_rmv_series(opens, highs, lows, closes,
                       period: int = RMV_SMOOTH_LEN) -> list[float | None]:
    """Smoothed RMV per bar: SMA(rmv, period) — pine `rmvSmooth`. None per warmup bar.

    Structural tightness reading is done on THIS line, not the raw bars (pine GROUP 4:
    "When this line stays below the tight level, you have *structural* tightness, not noise").
    Fewer than RMV_MIN_BARS (15) bars of history → every element None (no usable reading).
    """
    raw = compute_rmv_raw_series(opens, highs, lows, closes)
    n = len(raw)
    if n < RMV_MIN_BARS:
        return [None] * n
    sma = pd.Series([np.nan if v is None else v for v in raw], dtype="float64").rolling(period).mean()
    return [None if pd.isna(v) else float(v) for v in sma.to_numpy()]


def extract_tight_zones(smoothed: list, highs: list, lows: list, dates: list,
                        tight_level: float = RMV_TIGHT_LEVEL,
                        min_run: int = 2,
                        max_zones: int = 4) -> list[dict]:
    """Tight zones from CONSECUTIVE runs of smoothed RMV <= tight_level (structural compression).

    Runs shorter than `min_run` bars are noise, not structure → ignored. At most `max_zones`
    zones are returned, oldest → newest (the most recent max_zones runs). Each zone:
      {'s': start 'YYYY-MM-DD', 'e': end date, 'hi': max high in the run (2dp),
       'lo': min low in the run (2dp), 'min': trough smoothed RMV in the run (int),
       'tr':  date of that trough (first occurrence on a tie)}
    Empty list when there is no qualifying run.
    """
    n = min(len(smoothed), len(highs), len(lows), len(dates))
    zones: list[dict] = []
    i = 0
    while i < n:
        value = smoothed[i]
        if value is None or not (value <= tight_level):
            i += 1
            continue
        j = i
        while j + 1 < n and smoothed[j + 1] is not None and smoothed[j + 1] <= tight_level:
            j += 1
        if (j - i + 1) >= min_run:
            run_vals = [float(smoothed[k]) for k in range(i, j + 1)]
            trough = min(run_vals)
            trough_idx = i + run_vals.index(trough)  # first occurrence of the trough
            run_hi = [float(highs[k]) for k in range(i, j + 1) if _is_finite(highs[k])]
            run_lo = [float(lows[k]) for k in range(i, j + 1) if _is_finite(lows[k])]
            zones.append({
                "s": _iso10(dates[i]),
                "e": _iso10(dates[j]),
                "hi": round(max(run_hi), 2) if run_hi else None,
                "lo": round(min(run_lo), 2) if run_lo else None,
                "min": int(round(trough)),
                "tr": _iso10(dates[trough_idx]),
            })
        i = j + 1
    if max_zones <= 0:
        return []
    return zones[-max_zones:]


def compute_rmv(highs: list[float], lows: list[float], closes: list[float],
                period: int = RMV_SMOOTH_LEN,
                opens: list[float] | None = None) -> tuple[float | None, bool]:
    """Relative Measured Volatility (RMV) from indicators/30_volatility/rmv.txt — pine-exact.

    Hybrid BODY/RANGE numerator against a prior-bar baseline, then SMA(period):
      numerator   = BODY  when today's range <= 0.75 * ATR(5)[1]  (absolute-tightness gate)
                          or open AND close both land in the top half of today's range (rejection bar)
                    = RANGE otherwise (real expansion)
      denominator = max(ATR(3)[1], MAX(high - low, 3)[1]) — PRIOR bars only, today excluded
      rmv         = min(numerator / max(denominator, epsilon) * 50, 100), epsilon = max(0.001, close*0.0001)
      returned    = SMA(rmv, period) at the latest bar, rounded to 1dp; None when history < 15 bars.

    Tiers (pine GROUP 2 / header reading guide):
      Very-tight RMV <= 10 · Tight RMV <= 15 (the A+ eligibility gate) · Warm RMV <= 20;
      RMV ~50 neutral · RMV >= 75 expansion · RMV 100 = full expansion (capped).
    is_tight is inclusive at the boundary (smoothed RMV <= 15.0 → True).

    `opens` is optional (older/degraded series may lack it): without it the body and rejection
    rules cannot be evaluated, so the numerator falls back to RANGE — never claims tightness
    the pine would not.
    """
    n = len(closes)
    if n < RMV_MIN_BARS:
        return None, False
    series = compute_rmv_series(opens, highs, lows, closes, period=period)
    current = series[-1] if series else None
    if current is None:
        return None, False
    return round(current, 1), bool(current <= RMV_TIGHT_LEVEL)


# ─────────────────────────────────────────────────────────────────────────────
# G63 — TTM Squeeze (Bollinger-in-Keltner) + RME (Relative Measured Extension)
# ─────────────────────────────────────────────────────────────────────────────
# TTM SQUEEZE — port of the PUBLIC TTM Squeeze formula (John Carter, "Mastering the Trade"):
# the squeeze is the Bollinger band contracting INSIDE the Keltner channel, and the momentum
# histogram is the least-squares regression slope of (close - SMA of typical price). Public
# formula only — no vendor implementation is used or copied; every input is a plain OHLC series:
#   Bollinger : SMA20(close) +/- 2 * STDEV20(close, POPULATION stdev, ddof = 0)
#   Keltner   : SMA20(close) +/- 1.5 * ATR20, ATR20 = Wilder RMA of TRUE RANGE (reuses this
#               file's _wilder_rma + _rmv_true_range — the same ta.rma semantics as the RMV block)
#   squeeze   : BB upper < KC upper AND BB lower > KC lower. Both bands share the SMA20 centre,
#               so this is exactly 4 * STDEV20 < 3 * ATR20 on that bar.
#   release   : squeeze ON on the PREVIOUS bar and OFF on this bar (the classic "fire" bar)
#   momentum  : standard least-squares slope of (close - SMA20(typicalPrice)) over the last 20
#               bars, typicalPrice = (high + low + close) / 3; today's value is published
TTM_SQZ_LEN = 20              # Bollinger window + Keltner window
TTM_SQZ_BB_MULT = 2.0         # Bollinger half-width in POPULATION stdev
TTM_SQZ_KC_MULT = 1.5         # Keltner half-width in ATR20
TTM_SQZ_MOM_LEN = 20          # regression window for the momentum slope
TTM_SQZ_STATE_WARMUP = TTM_SQZ_LEN - 1                    # 19: SMA20/STDEV20/ATR20 still forming
TTM_SQZ_MOM_WARMUP = TTM_SQZ_LEN + TTM_SQZ_MOM_LEN - 1    # 39: 19 warmup + a 20-bar regression

# Per-session state chars for sqzS (oldest → newest, same window alignment as rmvS):
SQZ_CHAR_ON = "o"             # squeeze ON on this bar
SQZ_CHAR_OFF = "."            # computable and OFF, no release
SQZ_CHAR_RELEASE = "!"        # release day — ON on the PREVIOUS bar, OFF on this bar
SQZ_CHAR_UNKNOWN = "/"        # warmup / not computable (fewer bars than the 20-bar minimum)


def _rolling_mean(values: np.ndarray, length: int) -> np.ndarray:
    """SMA over `length` bars — NaN until `length` bars accumulated (no partial windows)."""
    n = len(values)
    if n == 0 or length < 1:
        return np.full(n, np.nan)
    return (pd.Series(values, dtype="float64")
            .rolling(length, min_periods=length).mean().to_numpy(dtype=float))


def _rolling_stdev_pop(values: np.ndarray, length: int) -> np.ndarray:
    """POPULATION standard deviation (ddof = 0) over `length` bars — NaN during warmup.

    TTM Squeeze wants the population stdev of the Bollinger window; a sample stdev (ddof = 1)
    would widen the band by sqrt(n/(n-1)) and misread the squeeze state.
    """
    n = len(values)
    if n == 0 or length < 1:
        return np.full(n, np.nan)
    return (pd.Series(values, dtype="float64")
            .rolling(length, min_periods=length).std(ddof=0).to_numpy(dtype=float))


def _series_to_list(values: np.ndarray) -> list[float | None]:
    """NaN → None (an honest, JSON-safe gap — never a silent 0)."""
    return [None if not math.isfinite(float(v)) else float(v) for v in values]


def _linreg_slope(values: np.ndarray) -> float:
    """Standard least-squares slope of `values` against x = 0..n-1 (NaN when n < 2).

    The slope is invariant to the x origin, so x = 0..n-1 and x = 1..n agree exactly.
    """
    n = len(values)
    if n < 2:
        return float("nan")
    y = np.asarray(values, dtype=float)
    xd = np.arange(n, dtype=float)
    xd = xd - xd.mean()
    denom = float((xd * xd).sum())
    if denom <= 0.0:
        return float("nan")
    return float((xd * (y - y.mean())).sum() / denom)


def compute_ttm_squeeze(highs, lows, closes) -> dict:
    """TTM Squeeze per bar — public TTM Squeeze formula, ported to plain OHLC series.

    Per-bar series (all aligned 1:1, oldest → newest, to the input bars):
      bbUpper / bbLower : SMA20(close) +/- 2 * STDEV20(close, POPULATION) — None during warmup
      kcUpper / kcLower : SMA20(close) +/- 1.5 * ATR20 (Wilder RMA of true range) — None warmup
      squeezeOn         : bool | None — BB inside the KC; None for the first 19 bars
      release           : list[bool] — True exactly where squeezeOn[i-1] and not squeezeOn[i]
      momentum          : float | None — linreg slope of (close - SMA20(typical)) over the last
                          20 bars; None until TTM_SQZ_MOM_WARMUP (39) bars are available
      sqzOn / sqzRel / sqzMom : today's values (sqzMom rounded 2dp; None during warmup)
      bars              : number of bars actually used

    Never raises: short / empty / degenerate input comes back as None values, not exceptions.
    """
    closes = closes or []
    h_in = highs if highs is not None else closes
    l_in = lows if lows is not None else closes
    n = min(len(closes), len(h_in), len(l_in))
    if n <= 0:
        return {"bbUpper": [], "bbLower": [], "kcUpper": [], "kcLower": [], "squeezeOn": [],
                "release": [], "momentum": [], "sqzOn": None, "sqzRel": False, "sqzMom": None,
                "bars": 0}
    c = np.asarray(list(closes)[-n:], dtype=float)
    hh = np.asarray(list(h_in)[-n:], dtype=float)
    ll = np.asarray(list(l_in)[-n:], dtype=float)

    sma_c = _rolling_mean(c, TTM_SQZ_LEN)
    sd_c = _rolling_stdev_pop(c, TTM_SQZ_LEN)
    atr20 = _wilder_rma(_rmv_true_range(hh, ll, c), TTM_SQZ_LEN)
    bb_u = sma_c + TTM_SQZ_BB_MULT * sd_c
    bb_l = sma_c - TTM_SQZ_BB_MULT * sd_c
    kc_u = sma_c + TTM_SQZ_KC_MULT * atr20
    kc_l = sma_c - TTM_SQZ_KC_MULT * atr20

    squeeze_on: list[bool | None] = []
    for i in range(n):
        if (math.isfinite(bb_u[i]) and math.isfinite(bb_l[i])
                and math.isfinite(kc_u[i]) and math.isfinite(kc_l[i])):
            squeeze_on.append(bool(bb_u[i] < kc_u[i] and bb_l[i] > kc_l[i]))
        else:
            squeeze_on.append(None)

    release: list[bool] = [False] * n
    for i in range(1, n):
        if squeeze_on[i - 1] is True and squeeze_on[i] is False:
            release[i] = True

    typical = (hh + ll + c) / 3.0
    diff = c - _rolling_mean(typical, TTM_SQZ_LEN)
    momentum: list[float | None] = []
    for i in range(n):
        window = diff[i + 1 - TTM_SQZ_MOM_LEN:i + 1]
        if len(window) < TTM_SQZ_MOM_LEN or not np.all(np.isfinite(window)):
            momentum.append(None)
            continue
        slope = _linreg_slope(window)
        momentum.append(slope if math.isfinite(slope) else None)

    today_mom = momentum[-1]
    return {
        "bbUpper": _series_to_list(bb_u),
        "bbLower": _series_to_list(bb_l),
        "kcUpper": _series_to_list(kc_u),
        "kcLower": _series_to_list(kc_l),
        "squeezeOn": squeeze_on,
        "release": release,
        "momentum": momentum,
        "sqzOn": squeeze_on[-1],
        "sqzRel": bool(release[-1]),
        "sqzMom": None if today_mom is None else round(float(today_mom), 2),
        "bars": n,
    }


def squeeze_state_string(squeeze_on, release, n_c: int) -> str:
    """`n_c`-char squeeze state for the drawer window, oldest → newest (same window as rmvS).

    'o' squeeze on · '.' computable and off · '!' release day (ON on the previous bar, OFF on
    this bar) · '/' warmup / not computable. A series shorter than `n_c` is LEFT-padded with
    '/' — the unknown bars are the older ones we do not have, so the newest bar is always the
    last character. Returns "" for n_c <= 0.
    """
    if n_c <= 0:
        return ""
    on = list(squeeze_on or [])
    rel = list(release or [])
    m = len(on)
    chars: list[str] = [SQZ_CHAR_UNKNOWN] * max(0, n_c - m)
    for i in range(max(0, m - n_c), m):
        state = on[i]
        if state is None:
            chars.append(SQZ_CHAR_UNKNOWN)
        elif state:
            chars.append(SQZ_CHAR_ON)
        elif i < len(rel) and rel[i]:
            chars.append(SQZ_CHAR_RELEASE)
        else:
            chars.append(SQZ_CHAR_OFF)
    return "".join(chars)


def build_squeeze_row(highs, lows, closes, n_c: int) -> dict:
    """G63 squeeze row fields for ONE symbol: sqzS (state string, length n_c), sqzOn today,
    sqzRel today, sqzMom today (2dp).

    Insufficient history is a VALUE — '/' chars, sqzOn None (unknown is not "off"), sqzMom
    None, sqzRel False — never an exception, never a fabricated state.
    """
    squeeze = compute_ttm_squeeze(highs, lows, closes)
    return {
        "sqzS": squeeze_state_string(squeeze["squeezeOn"], squeeze["release"], n_c),
        "sqzOn": squeeze["sqzOn"],
        "sqzRel": bool(squeeze["sqzRel"]),
        "sqzMom": squeeze["sqzMom"],
    }


# ─────────────────────────────────────────────────────────────────────────────
# G63 — RME (Relative Measured Extension): OUR documented definition, NOT a port.
# The vendor that publishes an extension read of this kind (DeepVue) does not publish its
# formula, so this is our own fully-disclosed equivalent:
#   ema10    : standard EMA of closes, alpha = 2 / (10 + 1), seeded with the first close
#              (recursive form; the seed's weight falls below 0.2% after 20 bars and every
#              payload row carries >= 21 sessions, so the seed is a rounding-level detail)
#   ext10Pct : ((px / ema10) - 1) * 100        — % extension beyond the 10-EMA
#   ext10Adr : ext10Pct / adr20                — the same extension in ADR20 units
#              (adr20 = the row's own ADR20 as % of price — r['adr20'], the RMV-block source)
# Null guards — never a silent None: ext10Note names the missing input
#   px missing · ema10 unavailable (no closes) · ema10<=0 · adr20 missing · adr20<=0
# ext10Pct only needs px + a positive ema10; ext10Adr additionally needs a positive adr20,
# so a bad ADR still publishes the honest % extension and names what is missing.
EMA10_SPAN = 10
RME_NOTE_PX = "px missing"
RME_NOTE_NO_EMA = "ema10 unavailable"
RME_NOTE_EMA_ZERO = "ema10<=0"
RME_NOTE_NO_ADR = "adr20 missing"
RME_NOTE_ADR_ZERO = "adr20<=0"


def compute_ema_series(closes, span: int = EMA10_SPAN) -> list[float | None]:
    """Standard EMA, alpha = 2 / (span + 1), seeded with the first close (recursive form).

    Aligned 1:1 to `closes` (oldest → newest). A non-finite bar yields None and does NOT
    update the EMA (no NaN bleeding into every later value). Empty input → empty list.
    """
    if not closes:
        return []
    k = 2.0 / (span + 1.0)
    out: list[float | None] = []
    ema = None
    for value in closes:
        if not _is_finite(value):
            out.append(None)
            continue
        fv = float(value)
        ema = fv if ema is None else fv * k + ema * (1.0 - k)
        out.append(ema)
    return out


def compute_rme(px, closes, adr20) -> dict:
    """RME fields for one row: ext10Adr, ext10Pct, ext10Note (+ the diagnostic ema10).

    Publishes whichever values ARE computable and names the missing input in ext10Note —
    the guard list is the RME_NOTE_* block above. Never raises.
    """
    out: dict = {"ext10Adr": None, "ext10Pct": None, "ext10Note": None, "ema10": None}
    if not _is_finite(px):
        out["ext10Note"] = RME_NOTE_PX
        return out
    series = compute_ema_series(closes)
    ema10 = series[-1] if series else None
    if ema10 is None:
        out["ext10Note"] = RME_NOTE_NO_EMA
        return out
    out["ema10"] = float(ema10)
    if float(ema10) <= 0.0:
        out["ext10Note"] = RME_NOTE_EMA_ZERO
        return out
    pct = (float(px) / float(ema10) - 1.0) * 100.0
    out["ext10Pct"] = round(pct, 2)
    if not _is_finite(adr20):
        out["ext10Note"] = RME_NOTE_NO_ADR
        return out
    if float(adr20) <= 0.0:
        out["ext10Note"] = RME_NOTE_ADR_ZERO
        return out
    out["ext10Adr"] = round(pct / float(adr20), 2)
    return out


# G63 payload-row contract: every row carries every field, so the columnar packer's
# cols = list(rows[0].keys()) always covers them — availability is a VALUE, never a schema
# accident (same rationale as the THRUST_ADRMAX_V1 pre-pass further down the build).
G63_FIELDS = ("sqzS", "sqzOn", "sqzRel", "sqzMom", "ext10Adr", "ext10Pct", "ext10Note")
G63_DEFAULTS = {"sqzS": None, "sqzOn": None, "sqzRel": False, "sqzMom": None,
                "ext10Adr": None, "ext10Pct": None, "ext10Note": None}


def g63_defaults(rows) -> int:
    """G63 stable-schema pre-pass: setdefault every G63 field on EVERY row.

    setdefault (not assignment) so a row that already carries a computed value keeps it.
    Returns the number of rows touched.
    """
    touched = 0
    for row in rows or []:
        for field in G63_FIELDS:
            row.setdefault(field, G63_DEFAULTS[field])
        touched += 1
    return touched


def apply_g63_fields(row: dict, s_data: dict, n_c: int) -> None:
    """Compute + assign the G63 fields on ONE payload row from its symbol's OHLC series.

    Both halves are aligned to the same n_c-session window as the candle buffer / rmvS
    (sqzS[i] pairs with candle i, oldest → newest). Raises on internal failure — the build
    call site wraps this in try/except and prints a [warn] G63 line rather than failing.
    """
    closes = s_data.get("closes") or []
    highs = s_data.get("highs") or closes
    lows = s_data.get("lows") or closes
    squeeze = build_squeeze_row(highs, lows, closes, n_c)
    row["sqzS"] = squeeze["sqzS"]
    row["sqzOn"] = squeeze["sqzOn"]
    row["sqzRel"] = squeeze["sqzRel"]
    row["sqzMom"] = squeeze["sqzMom"]
    rme = compute_rme(row.get("px"), closes, row.get("adr20"))
    row["ext10Adr"] = rme["ext10Adr"]
    row["ext10Pct"] = rme["ext10Pct"]
    row["ext10Note"] = rme["ext10Note"]


# ─────────────────────────────────────────────────────────────────────────────
# G65 — Weinstein stage engine + NORMALIZED RME (DeepVue/TradingView math) +
# WIB / 3WTC weekly flags + the track-record payload embed.
#
# (1) STAGES (Stan Weinstein, "Secrets for Profiting in Bull and Bear Markets").
#     MA150 = SMA(150) of close; slopePct = (MA150[t] / MA150[t-20] - 1) * 100.
#     MA150 is trend, MA50/MA200 only label the alignment (maAlign). Transition rules:
#       |slopePct| > 1.0  -> DECIDED: > +1.0 and close > MA150 = enter 2 (advancing);
#                           < -1.0 and close < MA150 = enter 4 (declining);
#                           a decided slope with price on the wrong side keeps the
#                           last non-flat stage (flicker guard).
#       |slopePct| <= 0.5 -> FLAT: preceded by a strong-negative regime -> 1 (basing),
#                           by a strong-positive regime -> 3 (topping), no prior
#                           regime -> last non-flat stage, else null.
#       0.5 < |slopePct| < 1.0 -> keep the previous stage (no-flicker band).
#     "Strong regime" is judged from the price path, so a flat MA is attributable:
#     a strong regime is on record when the 20-session move
#     (close[t] / close[t-WST_STRONG_LOOKBACK] - 1) clears ±WST_STRONG_MOVE_PCT (%).
#     Needs WST_MIN_SESSIONS (170) sessions of history, else stage null + wStageNote.
#     Every row also carries wStageChecks — the 5 keys are the raw evidence, so the
#     stage is inspectable, never opaque.
#
# (2) RME NORMALIZED (normalized extension, DeepVue/TradingView RME math — we publish
#     a percentile rank, the vendor does not disclose its own formula):
#       e_t = close_t / MA_t - 1
#       rme250: percentile rank of e_t inside the preceding WST_RME_L250 (250) e-values
#               vs MA50 (today's own value is NOT part of the window):
#               pct = count(e_i <= e_t) / L ; rme250 = round(2*pct*100 - 100)
#               -> integer -100..+100 (+100 = a new extension high, -100 = below every
#               prior extension). rme100: same rule, MA20, L = 100.
#     Warmup: needs L + MA sessions (300 / 120) — else None + a named rmeNote.
#
# (3) WIB / 3WTC (weekly, aggregated from the daily series, ISO weeks Mon-Fri; the
#     current PARTIAL week counts as a week with the data so far):
#       WIB  : week_high < prior_week_high AND week_low > prior_week_low
#              (an inside week — the weekly version of NR7/inside day)
#       3WTC : (max(last 3 weekly closes) - min(last 3 weekly closes)) / min(...) * 100
#              <= 1.5 (three weeks closing tight — the base before an expansion week)
#
# (4) WINDOW: wStageS is one char per SESSION (the stage engine is daily); wibS / wtc3S
#     are one char per SESSION but only ever carry 'w' / 't' on the LAST session of a
#     qualifying week (a weekly aggregate settles only when the week closes), '.' = no
#     bar / not qualifying / warmup. All three use the SAME n_c-session window as
#     sqzS / rmvS (left-padded with '.'), so char i pairs with candle i.
WST_MIN_SESSIONS = 170       # 150-bar MA + 20-bar slope lookback, with slack
WST_SLOPE_LEN = 20           # slopePct lookback (sessions)
WST_ENTER_PCT = 1.0          # |slopePct| above this = a decided stage trend
WST_FLAT_PCT = 0.5           # |slopePct| at/below this = a flat MA
WST_STRONG_MOVE_PCT = 8.0    # 20-session % move that counts as a "strong" regime
WST_STRONG_LOOKBACK = 20     # sessions used to judge the strong regime
WST_RME_L250 = 250           # rme250 lookback window (e-values vs MA50)
WST_RME_L100 = 100           # rme100 lookback window (e-values vs MA20)
WST_WTC3_PCT = 1.5           # 3WTC tight-close ceiling (%)
WST_MA150_LEN = 150
WST_MA50_LEN = 50
WST_MA200_LEN = 200
WST_MA20_LEN = 20
WST_CHAR_UNAVAILABLE = "."
WST_STAGE_TXT = {1: "Stage 1 - Basing", 2: "Stage 2 - Advancing",
                 3: "Stage 3 - Topping", 4: "Stage 4 - Declining"}
WST_STAGE_ENTER = {"Stage 1 - Basing": 1, "Stage 2 - Advancing": 2,
                   "Stage 3 - Topping": 3, "Stage 4 - Declining": 4}
WST_NOTE_NO_HISTORY = "history<170 sessions"
WST_NOTE_NO_SLOPE = "ma150 slope unavailable"
WST_NOTE_NO_STAGE = "no decided stage yet"
WST_NOTE_NO_RME = "rme warmup"
WST_CHECKS_KEYS = ("price_above_ma150", "ma150_rising", "align_50_150_200",
                   "rs_positive", "vol_dryup")


def compute_stage_series(highs, lows, closes, volumes, dates, rs_value=None) -> dict:
    """Weinstein stage series + normalized RME + WIB/3WTC weekly flags for ONE symbol.

    Returns per-session arrays aligned 1:1 (oldest -> newest) to `closes`, plus the
    today-levels. Never raises: insufficient history is a VALUE (None / named note),
    exactly like the G62/G63 blocks.
    """
    closes = list(closes or [])
    n = len(closes)
    out: dict = {
        "stage": [None] * n, "slopePct": [None] * n, "ma150": [None] * n,
        "ma50": [None] * n, "ma200": [None] * n, "e50": [None] * n, "e20": [None] * n,
        "rme250": [None] * n, "rme100": [None] * n,
        "weekKey": [None] * n, "weekLast": [False] * n,
        "wib": [False] * n, "wtc3": [False] * n,
        "htf": [None] * n, "ltf": [None] * n, "ohtf": [None] * n, "oltf": [None] * n,
        "note": (WST_NOTE_NO_HISTORY if n < WST_MIN_SESSIONS else None),
        "rmeNote": (WST_NOTE_NO_RME if n == 0 else None),
        "bars": n,
    }
    if n == 0:
        return out
    highs = list(highs or closes)
    lows = list(lows or closes)
    volumes = list(volumes or [0.0] * n)

    def sma_at(length: int, i: int):
        if length < 1 or i + 1 < length:
            return None
        window = closes[i - length + 1: i + 1]
        if any(not _is_finite(v) for v in window):
            return None
        return sum(float(v) for v in window) / length

    ma150 = [sma_at(WST_MA150_LEN, i) for i in range(n)]
    ma50 = [sma_at(WST_MA50_LEN, i) for i in range(n)]
    ma200 = [sma_at(WST_MA200_LEN, i) for i in range(n)]
    ma20 = [sma_at(WST_MA20_LEN, i) for i in range(n)]
    out["ma150"], out["ma50"], out["ma200"] = ma150, ma50, ma200

    # ── 1. stage hysteresis walk (oldest -> newest) ─────────────────────────────
    stage_arr: list = [None] * n
    slope_arr: list = [None] * n
    last_regime = None            # 'strong+' | 'strong-' | 'weak'
    last_non_flat = None
    for i in range(n):
        m = ma150[i]
        if m is None or not _is_finite(m) or m <= 0 or i < WST_SLOPE_LEN:
            continue
        prev = ma150[i - WST_SLOPE_LEN]
        if prev is None or not _is_finite(prev) or prev <= 0:
            continue
        slope = (float(m) / float(prev) - 1.0) * 100.0
        slope_arr[i] = slope
        if not _is_finite(closes[i]):
            continue
        px_above = float(closes[i]) > float(m)
        move = None
        if i >= WST_STRONG_LOOKBACK and _is_finite(closes[i - WST_STRONG_LOOKBACK]) \
                and float(closes[i - WST_STRONG_LOOKBACK]) > 0:
            move = (float(closes[i]) / float(closes[i - WST_STRONG_LOOKBACK]) - 1.0) * 100.0
        if move is None:
            regime = "weak"
        elif move >= WST_STRONG_MOVE_PCT:
            regime = "strong+"
        elif move <= -WST_STRONG_MOVE_PCT:
            regime = "strong-"
        else:
            regime = "weak"
        if abs(slope) > WST_ENTER_PCT:
            if slope > 0 and px_above:
                stage_arr[i] = 2
            elif slope < 0 and not px_above:
                stage_arr[i] = 4
            else:
                stage_arr[i] = last_non_flat      # decided slope, price on the wrong side
        elif abs(slope) <= WST_FLAT_PCT:
            if regime == "strong-":
                stage_arr[i] = 1
            elif regime == "strong+":
                stage_arr[i] = 3
            else:
                stage_arr[i] = last_non_flat
        else:
            stage_arr[i] = last_non_flat          # no-flicker band 0.5 < |slope| <= 1.0
        if stage_arr[i] is not None:
            last_non_flat = stage_arr[i]
        last_regime = regime
    out["stage"], out["slopePct"] = stage_arr, slope_arr
    if n >= WST_MIN_SESSIONS:
        out["note"] = None if stage_arr[-1] is not None else WST_NOTE_NO_STAGE

    # ── 2. normalized RME — percentile rank of the extension e = px/MA - 1 ──────
    # The rank window is the L e-values BEFORE today (self excluded): with today's own
    # value counted, count(e_i <= e_t) >= 1 always and -100 would be unreachable; with
    # the prior-L window both documented edges are exact — +100 when today's extension
    # is >= every one of the prior L (a new extension high) and -100 when it is below
    # every one of them. That window is also what makes the warmup rule exactly L + MA
    # sessions: L prior e-values need MA warmup bars plus L bars of history.
    for warm_len, ma_src, key in ((WST_RME_L250, ma50, "e50"), (WST_RME_L100, ma20, "e20")):
        e_arr: list = [None] * n
        for i in range(n):
            m = ma_src[i]
            if m is None or not _is_finite(m) or m <= 0 or not _is_finite(closes[i]):
                continue
            e_arr[i] = float(closes[i]) / float(m) - 1.0
        out[key] = e_arr
        pct_arr: list = [None] * n
        rk = "rme250" if warm_len == WST_RME_L250 else "rme100"
        for i in range(n):
            if e_arr[i] is None:
                continue
            window = [v for v in e_arr[i - warm_len: i] if v is not None]
            if len(window) < warm_len:
                continue                              # not enough warmup — no invented rank
            pct = sum(1 for v in window if v <= e_arr[i]) / float(len(window))
            pct_arr[i] = int(round(2.0 * pct * 100.0 - 100.0))
        out[rk] = pct_arr
    if n and out["rme250"][-1] is None:
        out["rmeNote"] = WST_NOTE_NO_RME

    # ── 3. weekly aggregation (ISO weeks Mon-Fri, on the daily bar calendar) ────
    week_key: list = [None] * n
    week_last: list = [False] * n
    seen: dict = {}
    for i, d in enumerate(dates or []):
        if d is None:
            continue
        iso = d.isocalendar()
        key = (int(iso[0]), int(iso[1]))
        week_key[i] = key
        seen[key] = i
    for key, idx in seen.items():
        week_last[idx] = True                       # last STORED session of the week
    out["weekKey"], out["weekLast"] = week_key, week_last
    agg: dict = {}
    for i in range(n):
        key = week_key[i]
        if key is None:
            continue
        rec = agg.setdefault(key, {"hi": None, "lo": None, "close": None, "idx": i})
        if _is_finite(highs[i]):
            rec["hi"] = float(highs[i]) if rec["hi"] is None else max(rec["hi"], float(highs[i]))
        if _is_finite(lows[i]):
            rec["lo"] = float(lows[i]) if rec["lo"] is None else min(rec["lo"], float(lows[i]))
        if _is_finite(closes[i]):
            rec["close"] = float(closes[i])
        rec["idx"] = i
    order = sorted(agg.keys())
    wib_arr, wtc_arr = [False] * n, [False] * n
    for j in range(1, len(order)):
        cur, prev = agg[order[j]], agg[order[j - 1]]
        idx = cur["idx"]
        if not week_last[idx]:
            continue                                 # nothing settles before the week closes
        if None not in (cur["hi"], cur["lo"], prev["hi"], prev["lo"]) \
                and cur["hi"] < prev["hi"] and cur["lo"] > prev["lo"]:
            wib_arr[idx] = True
        if j >= 2:
            triplet = [agg[k]["close"] for k in order[j - 2: j + 1]]
            if all(v is not None for v in triplet):
                lo, hi = min(triplet), max(triplet)
                if lo > 0 and (hi - lo) / lo * 100.0 <= WST_WTC3_PCT:
                    wtc_arr[idx] = True
    out["wib"], out["wtc3"] = wib_arr, wtc_arr
    if len(order) >= 2:
        cur, prev = agg[order[-1]], agg[order[-2]]
        out["htf"], out["ltf"] = cur["hi"], cur["lo"]
        out["ohtf"], out["oltf"] = prev["hi"], prev["lo"]
    triplet = [agg[k]["close"] for k in order[-3:]] if len(order) >= 3 else []
    out["c3"] = triplet if len(triplet) == 3 and all(v is not None for v in triplet) else None
    out["rs_positive"] = (bool(float(rs_value) > 50.0) if _is_finite(rs_value) else None)
    out["checks"] = weekly_stage_checks(closes, volumes, ma150, ma50, ma200, out["rs_positive"])
    return out


def weekly_stage_checks(closes, volumes, ma150, ma50, ma200, rs_positive) -> dict:
    """The 5 raw stage checks for the newest session — true / false / null, never guessed.

    vol_dryup  = mean(volume, 10) < 0.9 * mean(volume, 50) — the supply-dry-up tell.
    """
    n = len(closes or [])
    m150 = ma150[-1] if ma150 else None
    m50 = ma50[-1] if ma50 else None
    m200 = ma200[-1] if ma200 else None
    px = float(closes[-1]) if (n and _is_finite(closes[-1])) else None
    if px is not None and m150 is not None and _is_finite(m150):
        price_above = bool(px > float(m150))
    else:
        price_above = None
    rising = None
    if n > WST_SLOPE_LEN:
        prev = ma150[n - 1 - WST_SLOPE_LEN] if len(ma150) == n else None
        cur = ma150[-1] if ma150 else None
        if cur is not None and prev is not None and _is_finite(cur) and _is_finite(prev):
            rising = bool(float(cur) > float(prev))
    if None in (m50, m150, m200):
        align = None
    else:
        align = bool(float(m50) > float(m150) > float(m200))
    vols = list(volumes or [])
    v10 = vols[-10:] if len(vols) >= 10 else []
    v50 = vols[-50:] if len(vols) >= 50 else []
    dryup = None
    if len(v10) == 10 and len(v50) == 50 and all(_is_finite(v) for v in v10 + v50):
        m10 = sum(float(v) for v in v10) / 10.0
        m50v = sum(float(v) for v in v50) / 50.0
        if m50v > 0:
            dryup = bool(m10 < 0.9 * m50v)
    return {"price_above_ma150": price_above, "ma150_rising": rising,
            "align_50_150_200": align, "rs_positive": rs_positive, "vol_dryup": dryup}


def stage_state_string(stage, n_c: int) -> str:
    """`n_c`-char Weinstein stage state for the drawer window, oldest → newest.

    '1'-'4' = the stage on that session · '.' = unavailable (warmup, no bar, no stage).
    LEFT-padded with WST_CHAR_UNAVAILABLE when the series is shorter than n_c — the
    unknown bars are the older ones, so the newest session is always the LAST char.
    Same window convention as sqzS (G63) and rmvS (G62).
    """
    if n_c <= 0:
        return ""
    arr = list(stage or [])
    chars: list = [WST_CHAR_UNAVAILABLE] * max(0, n_c - len(arr))
    for value in arr[max(0, len(arr) - n_c):]:
        chars.append(str(int(value)) if value in (1, 2, 3, 4) else WST_CHAR_UNAVAILABLE)
    return "".join(chars)


def wib_state_string(wib, n_c: int) -> str:
    """`n_c`-char WIB string, oldest → newest: 'w' on each week's LAST session of a
    qualifying inside week, '.' elsewhere. Same window convention as stage_state_string.
    """
    if n_c <= 0:
        return ""
    arr = list(wib or [])
    chars: list = [WST_CHAR_UNAVAILABLE] * max(0, n_c - len(arr))
    for value in arr[max(0, len(arr) - n_c):]:
        chars.append("w" if value else WST_CHAR_UNAVAILABLE)
    return "".join(chars)


def wtc3_state_string(wtc3, n_c: int) -> str:
    """`n_c`-char 3WTC string, oldest → newest: 't' on each week's LAST session of a
    qualifying three-weeks-closing-tight run, '.' elsewhere.
    """
    if n_c <= 0:
        return ""
    arr = list(wtc3 or [])
    chars: list = [WST_CHAR_UNAVAILABLE] * max(0, n_c - len(arr))
    for value in arr[max(0, len(arr) - n_c):]:
        chars.append("t" if value else WST_CHAR_UNAVAILABLE)
    return "".join(chars)


def build_stage_row(s_data: dict, n_c: int, rs_value=None, sym: str | None = None) -> dict:
    """G65 payload-row fields for ONE symbol: the Weinstein stage block, the normalized
    RME block, the WIB/3WTC weekly block and the three compact series.

    Mirrors build_squeeze_row: the three series are exactly n_c chars for the SAME
    session window as sqzS / rmvS, and missing history is a VALUE ('./' chars, None +
    a named note) — never an exception, never a fabricated stage.

    `sym` (when given) also lets the rme250 rank use the wider closes-only warm store:
    the rank needs 300 bars, more than the main load carries, and the warm series is the
    main closes with older bars prepended, so only the rank input widens — the stage,
    rme100, WIB/3WTC and every other field stay on the main series.
    """
    closes = s_data.get("closes") or []
    st = compute_stage_series(s_data.get("highs"), s_data.get("lows"), closes,
                              s_data.get("volumes"), s_data.get("dates"), rs_value)
    n = st["bars"]
    out: dict = {
        "wStageS": stage_state_string(st["stage"], n_c),
        "wStage": None, "wStageTxt": None, "wStageSinceSess": None, "wStageSinceDate": None,
        "wStageNote": None, "ma150SlopePct": None, "maAlign": None, "wStageChecks": None,
        "rme250": None, "rme100": None, "rmeNote": None,
        "wibS": wib_state_string(st["wib"], n_c),
        "wtc3S": wtc3_state_string(st["wtc3"], n_c),
        "wibHi": None, "wibLo": None, "wtc3Lo": None, "wtc3Hi": None,
    }
    if n == 0:
        out["wStageNote"] = WST_NOTE_NO_HISTORY
        out["rmeNote"] = WST_NOTE_NO_RME
        return out
    today = st["stage"][-1]
    out["wStage"] = today
    out["wStageTxt"] = WST_STAGE_TXT.get(today) if today in WST_STAGE_TXT else None
    out["wStageNote"] = None if today is not None else st["note"]
    out["ma150SlopePct"] = None if st["slopePct"][-1] is None else round(float(st["slopePct"][-1]), 2)
    out["maAlign"] = None if st["checks"]["align_50_150_200"] is None \
        else ("50>150>200" if st["checks"]["align_50_150_200"] else "not-aligned")
    out["wStageChecks"] = dict(st["checks"])
    out["rme250"], out["rme100"] = st["rme250"][-1], st["rme100"][-1]
    # rme250 needs 300 bars (250 prior e-values + a warmed MA50) — more than the main load
    # carries — so the rank comes from the wider closes-only warm series when the symbol
    # has one. The warm series is the main closes with older bars prepended: the last bar
    # and its 250-session rank window are the same sessions, so this is the engine's own
    # rule, not an approximation. The store is only used when the ROW's last session IS
    # the store's newest session for that symbol (the live build) — an as-of-sliced
    # rebuild row would otherwise be ranked with bars from the future. rme100 keeps the
    # engine's value (window fully inside the main load); so does every other field. No
    # warm series / short warm series / as-of row = null + the named warmup note, as before.
    if sym:
        key = str(sym).strip().upper()
        row_dates = s_data.get("dates") or []
        warm_last = rme_warm_last_date(key)              # loads the store on first use
        if warm_last is not None and row_dates and row_dates[-1] == warm_last:
            warm_rme250 = rme250_last_from_closes(rme_warm_closes().get(key) or [])
            if warm_rme250 is not None:
                out["rme250"] = warm_rme250
    out["rmeNote"] = None
    if out["rme250"] is None or out["rme100"] is None:
        if n >= WST_RME_L250 + WST_MA50_LEN:
            out["rmeNote"] = WST_NOTE_NO_RME
        else:
            out["rmeNote"] = (f"rme warmup (need {WST_RME_L250 + WST_MA50_LEN} sessions "
                              f"for rme250, {WST_RME_L100 + WST_MA20_LEN} for rme100; have {n})")
    # days in the current stage + the date it began (oldest → newest walk)
    run = 0
    since_idx = None
    for i in range(n - 1, -1, -1):
        if st["stage"][i] is None or st["stage"][i] != today:
            break
        run += 1
        since_idx = i
    if today is not None and run:
        out["wStageSinceSess"] = run
        day_list = s_data.get("dates") or []
        if since_idx is not None and since_idx < len(day_list):
            out["wStageSinceDate"] = _iso10(day_list[since_idx])
    # WIB / 3WTC current levels (latest COMPLETED week; the partial week counts as a week)
    out["wibHi"], out["wibLo"] = st.get("htf"), st.get("ltf")
    triplet = st.get("c3")
    if triplet and st["wtc3"][-1]:
        out["wtc3Lo"], out["wtc3Hi"] = min(triplet), max(triplet)
    return out


# Track-record embed: the page payload carries the published track-record document
# VERBATIM (design/data/track_record.json — written by tools/build_track_record.py).
# Missing/unreadable file -> the key is simply absent, never a failed build.
TRACK_RECORD_PATH = HERE / "design" / "data" / "track_record.json"


def load_track_record() -> dict | None:
    """Parsed design/data/track_record.json, or None when absent/unreadable."""
    try:
        if not TRACK_RECORD_PATH.exists():
            return None
        doc = json.loads(TRACK_RECORD_PATH.read_text(encoding="utf-8"))
        return doc if isinstance(doc, dict) else None
    except Exception as _exc:  # noqa: BLE001 — the embed must never fail the build
        print(f"[warn] G65 trackRecord load: {_exc}", file=sys.stderr)
        return None


# T2: the FULL-HISTORY track record (130 days) packaged as gzip+base64 — schema 3, written by
# `py tools/build_track_record.py --pack design/data/track_record_gz.json`. It travels NEXT TO
# the v1 trackRecord above, whose key and loader stay untouched: the page reads the published
# slice from `trackRecord` and the full history from `trackRecordGz`. The blob is decoded
# client-side (mirror of the candle-store decode) — no runtime file read. Absent/unreadable
# file -> the key is simply absent, never a failed build (same contract as load_track_record).
TRACK_RECORD_GZ_PATH = HERE / "design" / "data" / "track_record_gz.json"


def load_track_record_gz() -> str | None:
    """The packaged full-history blob (base64(gzip(schema-3 document))), or None when absent
    or unreadable. Only the wrapper's `blob` string is embedded — the wrapper's own evidence
    numbers stay in the json file."""
    try:
        if not TRACK_RECORD_GZ_PATH.exists():
            return None
        doc = json.loads(TRACK_RECORD_GZ_PATH.read_text(encoding="utf-8"))
        blob = doc.get("blob") if isinstance(doc, dict) else None
        return blob if isinstance(blob, str) and blob else None
    except Exception as _exc:  # noqa: BLE001 — the embed must never fail the build
        print(f"[warn] G65 trackRecordGz load: {_exc}", file=sys.stderr)
        return None


# T4: TRACK-RECORD FRESHNESS (warn-only). Both records above are written by
# tools/build_track_record.py; when a record's own last day is OLDER than the day this build
# publishes, the page ships history that stops short of the session being built. The check below
# names that, prints the exact refresh command, and NEVER raises — a stale, absent, undatable or
# broken record only warns (the same never-fail-the-build contract as the two loaders above).
#
# Date source per record: the v1 document's own `session_end`, falling back to its `generated_at`
# date; the packed wrapper's `session_end` if a future pack carries one, else its `generated_at`
# date — the packed blob's own session_end sits ~9.8 MB into the gzip stream, so reading it would
# cost a full gunzip of the 2.9 MB blob on every build, while the wrapper's `generated_at` is
# written by the very run that writes the blob (the cheapest honest date for what is embedded).
TRACK_RECORD_REFRESH_CMD = "py tools/build_track_record.py --out design/data/track_record.json"
TRACK_RECORD_GZ_REFRESH_CMD = "py tools/build_track_record.py --pack design/data/track_record_gz.json"


def load_track_record_gz_wrapper() -> dict | None:
    """Parsed design/data/track_record_gz.json WRAPPER (schema / encoding / gz_bytes /
    generated_at / blob), or None when absent/unreadable. Only the freshness check reads it —
    the embed itself keeps taking the wrapper's `blob` string (load_track_record_gz)."""
    try:
        if not TRACK_RECORD_GZ_PATH.exists():
            return None
        doc = json.loads(TRACK_RECORD_GZ_PATH.read_text(encoding="utf-8"))
        return doc if isinstance(doc, dict) else None
    except Exception as _exc:  # noqa: BLE001 — the check must never fail the build
        print(f"[warn] G65 trackRecordGz wrapper: {_exc}", file=sys.stderr)
        return None


# S-53: the IPO casebook / chart-atlas / review-template dataset (design/data/ipo_casebook.json,
# written by tools/build_ipo_casebook.py from the S-48 frozen register - units + coverage
# manifest). It rides with the payload as `ipoCasebook`. A missing or unreadable file leaves the
# key ABSENT — the Lab then renders its explicit unavailable state, never a fabricated case
# (same contract as trackRecord / epBoard: the embed never fails the build).
IPO_CASEBOOK_PATH = HERE / "design" / "data" / "ipo_casebook.json"


def load_ipo_casebook() -> dict | None:
    """Parsed design/data/ipo_casebook.json, or None when absent/unreadable."""
    try:
        if not IPO_CASEBOOK_PATH.exists():
            return None
        doc = json.loads(IPO_CASEBOOK_PATH.read_text(encoding="utf-8"))
        return doc if isinstance(doc, dict) else None
    except Exception as _exc:  # noqa: BLE001 — the embed must never fail the build
        print(f"[warn] S-53 ipoCasebook load: {_exc}", file=sys.stderr)
        return None


def _track_record_day(doc) -> tuple[str | None, str]:
    """(YYYY-MM-DD, field-name) for a track-record document: `session_end`, else the
    `generated_at` date. (None, "") when neither carries a usable ISO day."""
    if not isinstance(doc, dict):
        return None, ""
    for field in ("session_end", "generated_at"):
        raw = doc.get(field)
        if not isinstance(raw, str):
            continue
        day = _iso10(raw)
        try:
            dt.date.fromisoformat(day)
        except ValueError:
            continue
        return day, field
    return None, ""


def check_track_record_freshness(session_day, v1_doc=None, gz_doc=None) -> list[str]:
    """Warn (stderr, one line per stale record) when an embedded track record is OLDER than the
    session day this build is publishing.

    `session_day` is the build's own session day (date / datetime / ISO string). `v1_doc` and
    `gz_doc` default to the two files on disk (the probe injects synthetic documents instead).
    Returns the warning lines it printed. NEVER raises: an absent, undatable or stale record
    only warns — the build always continues (same contract as load_track_record / _gz).
    """
    try:
        build_day = _iso10(session_day) if session_day is not None else ""
        try:
            dt.date.fromisoformat(build_day)
        except ValueError:
            return []                          # no usable build day -> nothing to compare against
        if v1_doc is None:
            v1_doc = load_track_record()
        if gz_doc is None:
            gz_doc = load_track_record_gz_wrapper()
        warnings: list[str] = []
        for key, doc, cmd in (("trackRecord", v1_doc, TRACK_RECORD_REFRESH_CMD),
                              ("trackRecordGz", gz_doc, TRACK_RECORD_GZ_REFRESH_CMD)):
            if doc is None:
                continue                       # absent record: the key is simply not embedded
            rec_day, field = _track_record_day(doc)
            if rec_day is None:
                warnings.append(f"[warn] {key} undatable: no session_end/generated_at day in the "
                                f"record, cannot check it against build session {build_day} "
                                f"- refresh: {cmd}")
                continue
            if rec_day < build_day:
                warnings.append(f"[warn] {key} stale: record {field} {rec_day} < build session "
                                f"{build_day} - refresh: {cmd} "
                                f"(future: build_theme_matrix --refresh-track-record)")
        for line in warnings:
            print(line, file=sys.stderr)
        return warnings
    except Exception as _exc:  # noqa: BLE001 — a freshness check must never fail the build
        try:
            print(f"[warn] track-record freshness check skipped: {_exc}", file=sys.stderr)
        except Exception:
            pass
        return []


# G65 payload-row contract: every row carries every G65 key, so the columnar packer's
# cols = list(rows[0].keys()) always covers them — availability is a VALUE, never a
# schema accident (same rationale as G63_FIELDS / THRUST_ADRMAX_V1).
G65_FIELDS = ("wStageS", "wStage", "wStageTxt", "wStageSinceSess", "wStageSinceDate",
              "wStageNote", "ma150SlopePct", "maAlign", "wStageChecks",
              "rme250", "rme100", "rmeNote",
              "wibS", "wtc3S", "wibHi", "wibLo", "wtc3Lo", "wtc3Hi")
G65_DEFAULTS = {f: None for f in G65_FIELDS}
G65_DEFAULTS["wStageChecks"] = None     # a dict per row (hashed keys, 1-char strings)


def g65_defaults(rows) -> int:
    """G65 stable-schema pre-pass: setdefault every G65 field on EVERY row.

    setdefault (not assignment) so a row that already carries a computed value keeps it.
    Returns the number of rows touched.
    """
    touched = 0
    for row in rows or []:
        for field in G65_FIELDS:
            row.setdefault(field, G65_DEFAULTS[field])
        touched += 1
    return touched


def apply_g65_fields(row: dict, s_data: dict, n_c: int) -> None:
    """Compute + assign the G65 fields on ONE payload row from its symbol's OHLCV series.

    All three series are aligned to the same n_c-session window as the candle buffer /
    rmvS / sqzS (char i pairs with candle i, oldest → newest). Raises on internal
    failure — the build call site wraps this in try/except and prints a [warn] G65 line
    rather than failing the build.
    """
    st = build_stage_row(s_data, n_c, row.get("rs63Pctile"), row.get("s"))
    for field in G65_FIELDS:
        row[field] = st[field]


def compute_pocket_pivot(volumes: list[float], changes: list[float], lookback: int = 10) -> tuple[bool, int]:
    """Pocket Pivot detection from indicators/40_volume/simple vol.txt.
    Bullish pocket pivot = Up bar whose volume > max down-bar volume of the last 10 sessions.
    Returns (is_pocket_pivot, streak_count).
    """
    n = len(volumes)
    if n < lookback + 1:
        return False, 0

    is_up_today = changes[-1] > 0
    today_vol = volumes[-1]

    prior_down_vols = [volumes[-i] for i in range(2, lookback + 2) if i <= n and changes[-i] < 0]
    max_down_vol = max(prior_down_vols) if prior_down_vols else 0
    is_pp = bool(is_up_today and today_vol > max_down_vol and max_down_vol > 0)

    streak = 0
    if is_pp:
        streak = 1
        for past_k in range(2, min(6, n)):
            if changes[-past_k] > 0:
                past_vol = volumes[-past_k]
                p_downs = [volumes[-past_k - j] for j in range(1, lookback + 1) if past_k + j <= n and changes[-past_k - j] < 0]
                if p_downs and past_vol > max(p_downs):
                    streak += 1
                else:
                    break
            else:
                break
    return is_pp, streak


def compute_burst_power(changes: list[float], lookback: int = 126) -> int:
    """Burst Power Score from indicators/10_momentum_rs/Burst Power.txt.
    Counts 5%+, 10%+, and 19%+ up-days over lookback.
    power_value = count5/5 + count10/2 + count19/0.5
    """
    lb = min(lookback, len(changes))
    if lb < 10:
        return 0
    recent = changes[-lb:]
    c5 = sum(1 for x in recent if x >= 5.0 and x < 10.0)
    c10 = sum(1 for x in recent if x >= 10.0 and x < 19.0)
    c19 = sum(1 for x in recent if x >= 19.0)
    score = int(round(c5 / 5.0 + c10 / 2.0 + c19 / 0.5))
    return score


def compute_group_burst(items: list[dict], eligible_n: int | None = None) -> dict:
    """Right-tail burst statistics for a theme/industry/sector GROUP.

    Why this exists (owner-reported miss, 2026-09-27): on 2026-09-25 the Sugar
    sub-industry put 15 of its 28 members through rVol >= 2 with 8 thrust days and
    ranked #1 of 136 sub-industries on members-firing, on share of members up >= 5%,
    and on thrust count — yet the theme state read FADING, because the state machine
    is driven by `grp_rs` (a MEDIAN 20-day relative strength) and the medians are
    structurally insensitive to a right tail. 15 members firing and 13 sitting flat
    produce a median near 1.0 and a negative 20-day RS, so the burst is computed,
    ranked, and then never consulted.

    These are COUNT and TAIL statistics, not medians, and every one is derived from
    fields the payload already carries (rvol20, thrust, c, adtvCr) — no new data
    source and no change to any per-stock calculation.

    NOT VALIDATED. This is a display/state input, not a measured edge. Whether a
    burst state predicts forward return has not been tested; per
    design/ENGINE_CORE_AUDIT_2026-09-27.md the engine basis is still NOT SAFE
    (cells on gross r_geo_floored, gates.json on run #9), so anything downstream of
    this must be labelled unvalidated until the rebuild lands and this is backtested.

    `eligible_n` is the count of members clearing the liquidity floor. A burst is a
    statement about the whole group, so the counts run over ALL members and this
    denominator is returned alongside them — the existing `adtvCoverage` field
    silently reports the eligible subset, which is what made a 15-of-28 burst read as
    a 13-member statistic.
    """
    n_all = len(items)
    rvols = [x["rvol20"] for x in items if x.get("rvol20") is not None]
    n_rvol = len(rvols)

    burst_n = sum(1 for v in rvols if v >= 3.0)
    thrust_n = sum(1 for x in items if x.get("thrust"))
    c_vals = [x["c"] for x in items if x.get("c") is not None]
    frac_up5 = (sum(1 for v in c_vals if v >= 5.0) / len(c_vals)) if c_vals else 0.0

    # p90 rather than max: a single 200x outlier must not define the group. At n < 10
    # the p90 index collapses onto the top member, so report p90 only when it is a
    # real order statistic and let `burstMax` carry the tail for small groups.
    burst_p90 = None
    if n_rvol >= 10:
        burst_p90 = round(sorted(rvols)[-max(1, int(round(n_rvol * 0.10)))], 2)
    burst_max = round(max(rvols), 2) if rvols else None

    # Score kept separate from any rank: the theme score/state ordering is what the
    # ranking consumes, so the burst number is reported beside it, never folded in.
    burst_score = round(burst_n * 1.0 + thrust_n * 0.5 + frac_up5 * 10.0, 2)

    # Size-aware trigger. A flat count of 3 would fire constantly in a 28-member
    # sub-industry and almost never in a 4-member one, so the count threshold scales
    # with membership, and the tail condition stops a set of large-but-flat names
    # from reading as a burst. Small groups (n < 6) are disabled outright rather than
    # given a threshold that cannot be met or is met trivially by one name.
    min_fire = max(3, int(math.ceil(n_all * 0.25))) if n_all >= 6 else None
    is_burst = bool(
        min_fire is not None
        and burst_n >= min_fire
        and (thrust_n >= 2 or (c_vals and frac_up5 >= 0.25))
    )

    return {
        "burstN": burst_n,
        "burstMinFire": min_fire,
        "thrustN": thrust_n,
        "flowUpFrac": round(frac_up5, 3),
        "burstP90": burst_p90,
        "burstMax": burst_max,
        "burstScore": burst_score,
        "burstState": "BURST" if is_burst else None,
        "burstNMembers": n_all,
        "burstNEligible": eligible_n,
        "burstNRvol": n_rvol,
    }


# ---------------------------------------------------------------------------
# V1 trade-plan engine (BUILD_GUIDE_V1_REDESIGN §2.1 · V1_MASTER §2.4 rulebook +
# §2.7 O8 revisions). Per-setup pivot/stop/target are computed from REAL candles
# in the session store, never from a detector's ad-hoc base box. Evidence tags
# never own a plan; EP_AHEAD and AVWAP_PP do (O8, revised 2026-09-22).
# ---------------------------------------------------------------------------

# Evidence tags: they describe the tape, they never publish a trade plan.
PLAN_EVIDENCE_ONLY = ("ACCUM_IN_BASE", "THREE_BAR_RESET", "REACTOR_SURGE")

# Ownership priority, verbatim from the guide: EP > IPO > UNDERCUT_RALLY >
# HVC/MA_RECLAIM > BASE_ON_BASE > MA_PULLBACK > SQUEEZE/FLAT_BASE_CHEAT >
# AVWAP_PP > EP_AHEAD > UNVERIFIED. Members sharing a rank are tie-broken in the
# order written (the more specific event first), deterministically.
PLAN_PRIORITY: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("EP", ("EP_EVENT", "EP_DELAYED")),
    ("IPO", ("IPO_BREAKOUT", "IPO_SETUP")),
    ("UNDERCUT_RALLY", ("UNDERCUT_RALLY",)),
    ("HVC_RECLAIM", ("HVC_RECLAIM",)),
    ("MA_RECLAIM", ("MA_RECLAIM",)),
    ("BASE_ON_BASE", ("BASE_ON_BASE",)),
    ("MA_PULLBACK", ("MA_PULLBACK",)),
    ("SQUEEZE", ("SQUEEZE",)),
    ("FLAT_BASE_CHEAT", ("FLAT_BASE_CHEAT",)),
    ("AVWAP_PP", ("AVWAP_PP",)),
    ("D2_CONTINUATION", ("D2_CONTINUATION",)),   # FIX 2026-10-11: D2 had a tag but no plan
    ("EP_AHEAD", ("EP_AHEAD",)),
    ("UNVERIFIED", ("UNVERIFIED",)),
)

# Schema hardening: EVERY row carries these keys (null when absent). The columnar
# packer takes its cols from rows[0].keys(), so a key missing on row 1 would drop
# the column for the whole payload.
PLAN_ROW_FIELDS = ("planFamily", "planPivot", "planStop", "planTarget", "patternName",
                   "planNote", "listedSessions", "qScore", "qCoverage",
                   "survStage", "survDate",
                   # P3-61 (addendum §2.3): the target ladder's own columns.
                   "targetSource", "overheadR", "rrShortfall", "targetFlag",
                   # Hero-map spec §4.2/§4.4 (2026-09-26): the entry style is
                   # resolved in the BROWSER at click time (levels.js
                   # resolveEntryStyle -> localStorage override -> regime default),
                   # so the builder emitted nothing and the payload carried
                   # "entryStyle" ZERO times. The Tier D style line and the ENTRY row
                   # had no text to render. Emit the REGIME DEFAULT here; the
                   # per-viewer override still wins in the browser.
                   "entryStyle", "entryPriceE2", "styleNote")

# Hero-map spec §4.2 / §4.3 (2026-09-26). These two helpers are the BUILD-TIME half
# of the entry-style feature; the browser half already exists in levels.js
# (defaultEntryStyle + resolveEntryStyle + computeLevels' styleNote). Before this,
# the builder emitted nothing, so the payload carried "entryStyle" zero times and the
# Tier D style line had no text. The browser override still wins per-viewer; this is
# only the regime default, so a card can never disagree with its own drawer.
# NOTHING here claims the style is validated - every note says "not validated" because
# the entry-style evidence is one session (hero spec §4, 2026-09-23: the 219 liquid
# names that hit their trigger intraday closed a median -0.05% from the fill, only
# 48.4% above it) plus a 16-year study that found no edge buying at the trigger.
ENTRY_STYLE_BY_REGIME = {"BULL": "E1", "CHOP": "E2", "BEAR": "E3"}


def default_entry_style(regime) -> str | None:
    """The regime default, identical to levels.js defaultEntryStyle. Never a guess:
    an unknown regime returns None so the caller writes null, not E1."""
    if not isinstance(regime, str):
        return None
    return ENTRY_STYLE_BY_REGIME.get(regime.strip().upper())


def entry_style_note(style, entry_price, pivot, adr_pct) -> str | None:
    """One plain sentence for the card's ENTRY row and the Tier D style line.

    Null in, null out: a row with no pivot, no size price or no ADR prints nothing
    rather than a fabricated number (R3 - null is never rendered as zero). E2 sizes at
    the trigger + 0.5 ADR, which is the WORST allowed fill, so the quote is the ceiling
    a buyer may pay; E1 and E3 size at the trigger itself, so the same number is both
    the entry and the size basis."""
    if not style or not isinstance(entry_price, (int, float)) or not isinstance(pivot, (int, float)):
        return None
    if not isinstance(adr_pct, (int, float)) or adr_pct <= 0:
        return None
    e = f"{entry_price:.2f}"
    p = f"{pivot:.2f}"
    a = f"{adr_pct:.1f}"
    if style == "E2":
        return (f"E2 buy a strong close above {p} - size at {e} (trigger + 0.5 ADR at ADR {a}%), "
                f"the worst allowed fill (not validated)")
    if style == "E3":
        return (f"E3 retest limit at {p} - size at {e}, valid 3 sessions (not validated)")
    if style == "E1":
        return (f"E1 intraday buy-stop at {p} - size at {e} (not validated)")
    return None


def stamp_entry_style(row: dict, regime) -> dict:
    """Write entryStyle / entryPriceE2 / styleNote onto ONE already-built row.

    The E2 size price is trigger + 0.5 * ADR (hero spec §4.2, and the same pad
    levels.js uses), so the builder and the browser quote ONE number. A row with no
    plan pivot gets nulls - the columns still exist, they are just empty."""
    out = row
    if not isinstance(out, dict):
        return out
    style = default_entry_style(regime)
    pivot = out.get("planPivot")
    adr = out.get("adr20")
    if style is None or not isinstance(pivot, (int, float)):
        return out
    out["entryStyle"] = style
    # E2 sizes at trigger + 0.5 ADR (a CEILING: the worst allowed fill). E1 and E3
    # size at the trigger itself, so their size price IS the trigger - write it
    # explicitly rather than leaving the key absent, because the columnar packer and
    # every reader treat a missing key as a dropped column (measured 2026-09-26:
    # E3 rows shipped with no entryPriceE2 key and therefore no styleNote either).
    if style == "E2" and isinstance(adr, (int, float)) and adr > 0:
        out["entryPriceE2"] = round(pivot * (1 + 0.5 * adr / 100.0), 2)
    else:
        out["entryPriceE2"] = round(float(pivot), 2)
    note = entry_style_note(style, out["entryPriceE2"], pivot, adr)
    if note:
        out["styleNote"] = note
    return out


# C4: confidence weights (calibrated from our own outcome scorecard). A factor whose
# INPUT is missing is absent from numerator AND denominator — a missing delivery /
# catalyst / base never earns points.
CONF_WEIGHTS = {
    "rs_strength": 0.20, "volume": 0.15, "liquidity": 0.10,
    "base_quality": 0.15, "trend": 0.10, "delivery": 0.10,
    "close_strength": 0.10, "catalyst": 0.10,
}


def _fnum(value) -> float | None:
    """Finite float or None — never a substituted number."""
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def plan_owner(setups) -> str | None:
    """The setup family that owns the plan, by the guide's priority. Evidence tags
    (ACCUM_IN_BASE / THREE_BAR_RESET / REACTOR_SURGE) never own one; a row with no
    owning family publishes NO plan (nulls), not a guessed one."""
    have = {str(s) for s in (setups or [])} - set(PLAN_EVIDENCE_ONLY)
    for family, members in PLAN_PRIORITY:
        for member in members:
            if member in have:
                return family
    return None


def compute_wide_base(plan_pivot, plan_stop, close, adr20,
                      base_hi=None, base_lo=None, limit_adr: float = 2.5) -> bool:
    """T1: ONE wideBase computation, on the levels the row actually publishes —
    planPivot/planStop (the pivot→stop risk, not the detector's box span; audit R3),
    falling back to the published base box only for rows with no plan. The detector's
    pre-store base_hi/base_lo never decide it."""
    pivot = _fnum(plan_pivot if plan_pivot is not None else base_hi)
    stop = _fnum(plan_stop if plan_stop is not None else base_lo)
    px = _fnum(close)
    adr = _fnum(adr20)
    if pivot is None or stop is None or px is None or adr is None:
        return False
    if pivot <= 0 or px <= 0 or adr <= 0 or stop >= pivot:
        return False
    return ((pivot - stop) / px * 100.0) > limit_adr * adr


def renormalised_confidence(factors: dict, weights: dict | None = None):
    """C4: score over the factors actually PRESENT. Returns (score 0-100, n_present,
    present_names). A factor is present only when its input was observed; a None
    factor is absent from both numerator and denominator."""
    w = weights or CONF_WEIGHTS
    present = {k: _fnum(v) for k, v in (factors or {}).items() if k in w}
    present = {k: v for k, v in present.items() if v is not None}
    denom = sum(w[k] for k in present)
    if denom <= 0:
        return 0.0, 0, []
    score = sum(present[k] * w[k] for k in present) / denom * 100.0
    return score, len(present), sorted(present)


def _ema_last(values: list[float], span: int, seed_index: int = 0) -> float | None:
    """EMA seeded on values[seed_index] — the same windowed recursion the MA_PULLBACK
    detector uses, so the plan's MA equals the MA that fired the trigger."""
    seq = [v for v in values[seed_index:] if v is not None]
    if len(seq) < 2:
        return None
    k = 2.0 / (span + 1.0)
    e = seq[0]
    for v in seq[1:]:
        e = v * k + e * (1.0 - k)
    return e


def _ma_pullback_levels(closes: list[float]) -> float | None:
    """The moving average the pullback tested: the nearest of EMA10 / EMA20 / SMA20
    (identical windows to the detector's `testing_ma`)."""
    if len(closes) < 20:
        return None
    px = closes[-1]
    cands = []
    e10 = _ema_last(closes, 10, seed_index=len(closes) - 20)
    if e10:
        cands.append(e10)
    if len(closes) >= 30:
        e20 = _ema_last(closes, 20, seed_index=len(closes) - 30)
        if e20:
            cands.append(e20)
    cands.append(sum(closes[-20:]) / 20.0)
    return min(cands, key=lambda v: abs(px - v)) if cands else None


def signal_day_undercut(lows: list[float], lookback: int = 20, recent: int = 5) -> bool:
    """True when one of the last `recent` sessions undercut the prior swing low —
    the undercut & reclaim shape (REFEX: the base low is undercut, then the thrust
    day reclaims it). The swing window EXCLUDES the recent sessions, so the undercut
    bar can never define the low it undercuts."""
    clean = [_fnum(v) for v in lows]
    need = lookback + recent
    if len(clean) < need or any(v is None for v in clean[-need:]):
        return False
    swing = min(clean[-need:-recent])
    return any(v < swing for v in clean[-recent:])


def sessions_since_listing(listed_day, dates, ordinals=None) -> int | None:
    """Sessions since listing inside the loaded session window (guide §2.1, for the
    IPO bands). The bands only care about ≤ 90 / ≤ 150, so a name listed before the
    window reads as the window length — a floor, never an invented count."""
    if listed_day is None or not dates:
        return None
    ords = ordinals if ordinals is not None else [d.toordinal() for d in dates]
    return max(0, len(ords) - bisect.bisect_left(ords, listed_day.toordinal()))


# ── P3-61 / addendum §2.3 · THE TARGET LADDER ───────────────────────────────
# The pre-addendum rule (the highest high of the 60 bars before the base, else
# the measured move pivot + (baseHi − baseLo)) degenerated: when the family's
# stop IS the base low and the pivot IS the base high — true for 622 rows — the
# measured-move branch is the identity target − pivot = pivot − stop, so R:R is
# mechanically 1.00 (266 of 931 plans = 29%), and the prior-high branch was
# unbounded below (a high just above the pivot against a wide stop → 0.1–0.9R).
#
# The ladder replaces it: an ASCENDING list of real candidate levels above the
# price the trade acts from; the FIRST candidate that clears minRR wins. When
# none does, the highest candidate is published with rrShortfall = true (a flag,
# never a gate — the plan is never dropped). No candidate above the entry →
# target null + targetFlag "no-overhead" (the card's R-ladder still shows).
# A candidate at or below the close is retired, never republished: a target the
# market has already passed cannot be reached by the plan as drawn.
#
# minRR mirrors ui/js/levels.js RISK_PROFILES.minRR (standard 1.5 / aggressive
# 2.0) — tools/test_levels.cjs asserts the two tables agree, so the number is
# read, never inlined as a literal in the ladder body.
MIN_RR = {"standard": 1.5, "aggressive": 2.0}
TARGET_SWING_LOOKBACK = 250   # swing highs are measured over the last 250 bars
TARGET_GUARD_LOOKBACK = 252   # F3: the bars a 52-week high or a swing high can come from
TARGET_SWING_FLANK = 5        # a pivot high beats the 5 bars either side
TARGET_ADR_K = 4              # the ADR projection's k (swing default)
TARGET_ROUND_STEPS = (50.0, 100.0, 500.0)
TARGET_TIE_PCT = 0.25         # candidates within this % are the same level


def target_ladder(*, pivot, stop, highs, px=None, adr20=None, base_hi=None, base_lo=None,
                  min_rr=None):
    """The ascending candidate list + the chosen target (addendum §2.3).

    Returns {target, targetSource, overheadR, rrShortfall, targetFlag, candidates}.
    Every candidate is a REAL observed price; nothing is interpolated. The entry
    basis is the price the trade actually acts from — the pivot while it is
    still ahead of price, the close once price has run past it — and a candidate
    at or below the close is never published. `min_rr` is the profile's own
    minimum (MIN_RR["standard"] when omitted); the ladder never inlines a literal.
    """
    res = {"target": None, "targetSource": None, "overheadR": None,
           "rrShortfall": None, "targetFlag": None, "candidates": []}
    pv = _fnum(pivot)
    st = _fnum(stop)
    if pv is None or st is None or not (pv > 0) or not (st > 0) or not (st < pv):
        return res
    if min_rr is None:
        min_rr = MIN_RR["standard"]
    pxv = _fnum(px)
    entry = pxv if (pxv is not None and pxv > pv) else pv
    risk = entry - st
    if not (risk > 0):
        return res
    cands: list[tuple[float, str]] = []

    def _add(price, src):
        p = _fnum(price)
        if p is None or not (p > entry):
            return
        cands.append((round(p, 2), src))

    # c1 · every prior swing high (a bar whose high beats the 5 bars either side)
    hs = [_fnum(v) for v in (highs or [])]
    n = len(hs)
    lo_i = max(TARGET_SWING_FLANK, n - TARGET_SWING_LOOKBACK)
    for i in range(lo_i, n - TARGET_SWING_FLANK):
        v = hs[i]
        if v is None:
            continue
        left = [x for x in hs[i - TARGET_SWING_FLANK:i] if x is not None]
        right = [x for x in hs[i + 1:i + 1 + TARGET_SWING_FLANK] if x is not None]
        if not left or not right:
            continue
        if v > max(left) and v > max(right):
            _add(v, "swing-high")
    # c2 · the 52-week high
    if n >= 252:
        h252 = [x for x in hs[-252:] if x is not None]
        if h252:
            _add(max(h252), "52w")
    # c3 · the measured move — SKIPPED when it is the degenerate identity
    # (pivot == baseHi and stop == baseLo make it exactly 1R from the pivot: it
    # carries no information and must never be republished as a target)
    bh, bl = _fnum(base_hi), _fnum(base_lo)
    if bh is not None and bl is not None and bh > bl:
        degenerate = (abs(bh - pv) < 1e-9 and abs(bl - st) < 1e-9)
        if not degenerate:
            _add(entry + (bh - bl), "measured")
    # c4 · the ADR projection (entryPrice + k × adr20% × entryPrice, k = 4)
    a = _fnum(adr20)
    if a is not None and a > 0:
        _add(entry * (1.0 + TARGET_ADR_K * a / 100.0), "adr-proj")
    # c5 · round-number magnets — TIE-BREAKERS ONLY: a magnet never invents a
    # level (a ₹10 stock's next ₹50 step is not a target). When a structural
    # candidate sits within TARGET_TIE_PCT of a round step above the entry, the
    # magnet's price wins the tie and the structural source stays with it.
    def _magnet_near(price):
        for step in TARGET_ROUND_STEPS:
            mag = math.ceil(entry / step) * step
            if mag > entry and abs(price - mag) / price <= TARGET_TIE_PCT / 100.0:
                return round(mag, 2)
        return None

    cands.sort(key=lambda c: c[0])
    dedup: list[tuple[float, str]] = []
    for c in cands:
        if dedup and (c[0] - dedup[-1][0]) / dedup[-1][0] <= TARGET_TIE_PCT / 100.0:
            continue
        dedup.append(c)
    dedup = [((_magnet_near(p) or p), src) for (p, src) in dedup]
    res["candidates"] = dedup
    if not dedup:
        res["targetFlag"] = "no-overhead"
        return res
    # overheadR: the distance to the FIRST resistance in R — honest even when a
    # farther target wins (it is the "how much room before it fights" number).
    res["overheadR"] = round((dedup[0][0] - entry) / risk, 3)
    for price, src in dedup:
        if (price - entry) / risk >= min_rr:
            res["target"] = price
            res["targetSource"] = src
            res["rrShortfall"] = False
            return res
    price, src = dedup[-1]
    res["target"] = price
    res["targetSource"] = src
    res["rrShortfall"] = True
    return res


# F3 counts, reset at the start of each payload build. A row can increment more
# than one reason; `nulled` is the number of targets actually cleared.
TARGET_GUARD_COUNTS = {"ca": 0, "multiple": 0, "rr": 0, "nulled": 0}


def reset_target_guard_counts() -> None:
    for key in TARGET_GUARD_COUNTS:
        TARGET_GUARD_COUNTS[key] = 0


def corporate_action_suspect(opens, prevs, closes, dates, lookback: int = TARGET_GUARD_LOOKBACK):
    """Most recent session in the target lookback that looks like an unadjusted split.

    Both must hold: open / bhavcopy PREV_CLOSE is ≤ 0.55 or ≥ 1.80, and that
    PREV_CLOSE differs from the prior session's close by more than 5%.
    Returns {date, ratio} or None. Ratio is open / PREV_CLOSE.
    """
    op = list(opens or [])
    pv = list(prevs or [])
    cl = list(closes or [])
    ds = list(dates or [])
    n = min(len(op), len(pv), len(cl))
    if n < 2:
        return None
    start = max(1, n - int(lookback))
    found = None
    for i in range(start, n):
        prev = _fnum(pv[i])
        opn = _fnum(op[i])
        prior = _fnum(cl[i - 1])
        if prev is None or opn is None or prior is None or not (prev > 0) or not (prior > 0):
            continue
        ratio = opn / prev
        if not (ratio <= 0.55 or ratio >= 1.80):
            continue
        if abs(prev - prior) / prior <= 0.05:
            continue
        day = ds[i] if i < len(ds) else None
        found = {"date": _iso10(day) if day is not None else None, "ratio": round(ratio, 4)}
    return found


def guard_absurd_target(target, pivot, stop, px, ca):
    """Null a target that is an unadjusted prior high, more than 2.5× the pivot, or > 8R.

    Returns (target_or_None, reason_or_None, hits). `hits` is empty when the
    target is kept or was already null — those rows are not counted as nulled.
    """
    tgt = _fnum(target)
    pv = _fnum(pivot)
    st = _fnum(stop)
    if tgt is None or pv is None or not (pv > 0):
        return target, None, set()
    hits: set[str] = set()
    if ca is not None:
        hits.add("ca")
    if tgt > 2.5 * pv:
        hits.add("multiple")
    pxv = _fnum(px)
    entry = pxv if (pxv is not None and pxv > pv) else pv
    risk = (entry - st) if (st is not None and entry is not None) else None
    rr = ((tgt - entry) / risk) if (risk is not None and risk > 0) else None
    if rr is not None and rr > 8:
        hits.add("rr")
    if not hits:
        return target, None, set()
    if "ca" in hits and ca and ca.get("date"):
        reason = f"prior high looks unadjusted (possible split/bonus on {ca['date']}) — no target"
    elif "ca" in hits:
        reason = "prior high looks unadjusted (possible split/bonus) — no target"
    elif "multiple" in hits:
        reason = f"prior high looks unadjusted (target {tgt / pv:.1f}× pivot) — no target"
    else:
        reason = f"prior high looks unadjusted (implied {rr:.1f}R) — no target"
    return None, reason, hits


def compute_plan_fields(*, setups, highs, lows, closes, opens=None, volumes=None,
                        prevs=None, adr20=None, px=None, rvol20=None, base_hi=None, base_lo=None,
                        base_start=None, dates=None, listed_sessions=None,
                        setup_age: int = 1, ep_age: int | None = None,
                        usic_levels: dict | None = None) -> dict:
    """Per-setup trade plan from real candles (guide §2.1 / master §2.4).

    Returns planFamily / planPivot / planStop / planTarget / patternName / planNote /
    listedSessions. Every level is a real observed price or None — never fabricated.
    `base_hi`/`base_lo` are the FINAL PUBLISHED base levels (post base-store override);
    `usic_levels` carries the detector's cited structure (avwap, swing_low, …) when the
    USIC block ran.
    """
    out = {"planFamily": None, "planPivot": None, "planStop": None, "planTarget": None,
           "patternName": None, "planNote": None, "listedSessions": listed_sessions,
           # P3-61 (addendum §2.3): the ladder's own per-row fields — declared on
           # EVERY row (the columnar packer takes its cols from rows[0].keys(), so
           # a key missing here would drop the column for the whole payload).
           "targetSource": None, "overheadR": None, "rrShortfall": None, "targetFlag": None,
           "targetReason": None, "caSuspect": None,
           # Hero-map §4.2: declared on EVERY row for the same column-packer reason.
           # Populated by stamp_entry_style() once the regime default is known.
           "entryStyle": None, "entryPriceE2": None, "styleNote": None}
    family = plan_owner(setups)
    if family is None:
        return out

    hi = [_fnum(v) for v in (highs or [])]
    lo = [_fnum(v) for v in (lows or [])]
    cl = [_fnum(v) for v in (closes or [])]
    op = [_fnum(v) for v in (opens or [])] or None
    vol = [_fnum(v) for v in (volumes or [])] or None
    n = len(cl)
    if n < 2 or any(v is None for v in hi[-2:]) or any(v is None for v in lo[-2:]) or cl[-1] is None:
        out["planFamily"] = family
        out["patternName"] = None
        out["planNote"] = "no plan: candle history unavailable"
        return out

    px_val = _fnum(px) if px is not None else cl[-1]
    adr = _fnum(adr20)
    adr_rupees = (adr / 100.0 * px_val) if (adr and adr > 0 and px_val) else None
    ul = usic_levels or {}
    day = max(1, int(setup_age or 1))
    pivot: float | None = None
    stop: float | None = None
    base_idx: int | None = None
    label: str | None = None
    notes: list[str] = []

    if family in ("BASE_ON_BASE", "MA_RECLAIM", "HVC_RECLAIM"):
        # §2.4: above the LATEST base's pivot, stop under the LATEST base's low —
        # the published (post base-store override) levels, not the whole span.
        pivot, stop = _fnum(base_hi), _fnum(base_lo)
        if family == "BASE_ON_BASE" and (pivot is None or stop is None):
            # No published base box for this row: the detector's own cited Base-2
            # structure IS the latest base (leg_high = Base 2's ceiling,
            # base2_shelf_low = its floor) — real levels, never invented ones.
            _bob = ul.get("BASE_ON_BASE") or {}
            if pivot is None:
                pivot = _fnum(_bob.get("leg_high"))
            if stop is None:
                stop = _fnum(_bob.get("base2_shelf_low"))
        _bi = _index_of(dates, base_start)
        base_idx = _bi if _bi is not None else max(0, n - 20)
        label = {"BASE_ON_BASE": "base on base",
                 "MA_RECLAIM": "MA reclaim · 10/20 EMA flush",
                 "HVC_RECLAIM": "HVC reclaim · cost-basis reclaim"}[family]
        if pivot is not None and stop is not None and stop >= pivot:
            stop = None
            notes.append("no plan stop: published base low is at/above its pivot")
    elif family == "MA_PULLBACK":
        # pivot = the pullback-day high; stop = min(pullback-day low, MA − 0.25×ADR)
        span = min(5, n)
        pull_i = min(range(n - span, n), key=lambda k: lo[k])
        pivot = hi[pull_i]
        stop = lo[pull_i]
        ma = _ma_pullback_levels([v for v in cl if v is not None])
        if ma is not None and adr_rupees:
            ma_stop = ma - 0.25 * adr_rupees
            if ma_stop < stop:
                stop = ma_stop
                notes.append("stop at the MA − 0.25 ADR (tighter than the pullback low)")
        base_idx = pull_i
        label = "MA pullback"
    elif family == "UNDERCUT_RALLY":
        # §2.4: above the reclaim-day high, stop under the undercut / thrust-day low
        # (current logic, kept). swing_low comes from the detector's own citation.
        swing = _fnum(ul.get("swing_low"))
        if swing is None:
            swing = min(lo[-22:-2]) if n >= 22 else min(lo[:-2]) if n > 2 else lo[-1]
        undercut_bars = [lo[k] for k in range(max(0, n - 3), n) if lo[k] is not None and lo[k] < swing]
        pivot = hi[-1]
        stop = min(undercut_bars) if undercut_bars else lo[-1]
        base_idx = n - 1
        label = f"undercut & reclaim · thrust day {day}"
    elif family == "UNVERIFIED":
        # §2.4 / T7: signal-day high/low, stop capped at 2.5 ADR
        pivot, stop = hi[-1], lo[-1]
        if adr_rupees and (pivot - stop) > 2.5 * adr_rupees:
            stop = pivot - 2.5 * adr_rupees
            notes.append("stop capped at 2.5 ADR (signal day's range is wider)")
        base_idx = n - 1
        if rvol20 is not None and rvol20 < 2.0:
            notes.append(f"no volume confirmation (rVol {rvol20:.1f} < 2)")
        label = (f"undercut & reclaim · thrust day {day}"
                 if signal_day_undercut([v for v in lo if v is not None])
                 else f"unverified surge · thrust day {day}")
    elif family == "EP":
        # §2.4: above the EP-day high (daily bars — a day-2 opening range needs
        # intraday data and is not invented here), stop under the EP-day low.
        d = max(0, int(ep_age)) if ep_age is not None else 0
        idx = max(0, n - 1 - d)
        pivot, stop = hi[idx], lo[idx]
        base_idx = idx
        if d == 0:
            label = "episodic pivot · results day 1"
        else:
            label = f"episodic pivot · drift day {d}"
            notes.append("EP-day levels (day-2 opening range needs intraday data)")
    elif family == "IPO":
        # §2.4: above the prior-base high, stop under the prior-base low
        pivot, stop = _fnum(base_hi), _fnum(base_lo)
        base_idx = max(0, n - 20)
        label = "IPO base breakout" if "IPO_BREAKOUT" in set(setups or []) else "IPO base setup"
        if pivot is not None and stop is not None and stop >= pivot:
            stop = None
            notes.append("no plan stop: prior-base low is at/above its high")
    elif family in ("SQUEEZE", "FLAT_BASE_CHEAT"):
        # §2.4: above the box / cheat high, stop under the box / cheat low
        span = min(10 if family == "SQUEEZE" else 20, n)
        pivot = max(hi[-span:])
        stop = min(lo[-span:])
        base_idx = n - span
        label = "volatility squeeze" if family == "SQUEEZE" else "flat base cheat"
    elif family == "AVWAP_PP":
        # O8 (revised): entry above the pocket-pivot high, stop under AVWAP or the
        # pocket-pivot low. AVWAP is the detector's cited value when it ran.
        avwap = _fnum(ul.get("avwap"))
        pivot = hi[-1]
        cands = [v for v in (avwap, lo[-1]) if v is not None]
        stop = min(cands) if cands else None
        base_idx = n - 1
        label = "AVWAP pocket pivot"
    elif family == "D2_CONTINUATION":
        # FIX 2026-10-11: day-1 high is the trigger (day 3 closed above it), stop under the inside day-2 low.
        d2 = ul.get("D2_CONTINUATION") or {}
        pivot = _fnum(d2.get("day1_high")) if d2 else (hi[-3] if n >= 3 else None)
        stop = _fnum(d2.get("day2_low")) if d2 else (lo[-2] if n >= 2 else None)
        base_idx = max(0, n - 3)
        label = "day-2 inside day continuation"
    elif family == "EP_AHEAD":
        # O8 (revised): entry above the pre-result range, stop under range low,
        # flagged event risk.
        pivot, stop = _fnum(base_hi), _fnum(base_lo)
        if pivot is None and n >= 10:
            pivot = max(hi[-10:])
        if stop is None and n >= 10:
            stop = min(lo[-10:])
        base_idx = max(0, n - 10)
        label = "EP ahead · pre-result range · event risk"
        notes.append("event risk: entering ahead of results")

    out["planFamily"] = family
    if pivot is not None and stop is not None and pivot > 0 and stop > 0 and stop < pivot:
        out["planPivot"] = round(pivot, 2)
        out["planStop"] = round(stop, 2)
        # The target LADDER (P3-61 / addendum §2.3): the ascending candidate list
        # above the price the trade acts from, the FIRST candidate that clears
        # minRR, or the highest candidate + rrShortfall. Passed targets are
        # retired, never republished; no candidate above the entry → target null
        # + targetFlag "no-overhead" (the card's R-ladder still shows).
        _lad = target_ladder(pivot=pivot, stop=stop, highs=hi, px=px_val, adr20=adr,
                             base_hi=_fnum(base_hi), base_lo=_fnum(base_lo))
        _ca = corporate_action_suspect(op, prevs, cl, dates, TARGET_GUARD_LOOKBACK)
        out["caSuspect"] = _ca
        _tgt, _why, _hits = guard_absurd_target(
            _lad["target"], pivot, stop, px_val, _ca if _ca is not None else None)
        out["planTarget"] = _tgt
        if _hits:
            out["targetSource"] = None
            out["overheadR"] = None
            out["rrShortfall"] = None
            out["targetFlag"] = "unadjusted"
            out["targetReason"] = _why
            if _why:
                notes.append(_why)
            for _hit in _hits:
                TARGET_GUARD_COUNTS[_hit] = TARGET_GUARD_COUNTS.get(_hit, 0) + 1
            TARGET_GUARD_COUNTS["nulled"] = TARGET_GUARD_COUNTS.get("nulled", 0) + 1
        else:
            out["targetSource"] = _lad["targetSource"]
            out["overheadR"] = _lad["overheadR"]
            out["rrShortfall"] = _lad["rrShortfall"]
            out["targetFlag"] = _lad["targetFlag"]
    else:
        if pivot is not None and stop is not None and stop >= pivot:
            notes.append("no plan stop: the stop is at/above the pivot (locked day or no range)")
        else:
            notes.append("no plan: published pivot/stop unavailable for this family")
    out["patternName"] = label
    out["planNote"] = "; ".join(notes) if notes else None
    return out


def _index_of(dates, day) -> int | None:
    """Index of an ISO date string in the session list (None when absent)."""
    if not dates or not day:
        return None
    key = str(day)[:10]
    for i, d in enumerate(dates):
        if str(d)[:10] == key:
            return i
    return None


# ============================================================================
# PART K — THE FOCUS ZONE (design/DESIGN_UPLIFT_V1_2026-09-23.md Part K; plan 3
# tasks P3-04 K1/K1.1/K1.2, P3-05 K2/K4, P3-06 K6).
#
# This block is the BUILDER side of Part K: the earnings-feed join (K1.1), the
# IPO base measurement (K1.2), the K2 status ladder, the K4 ranking and the K6
# zone log. It is a mirror of the UI's pure functions in ui/js/card.js (the
# FZ_RULES block there is the normative constants block) — the Checkpoint FZ
# probe (tools/fz_probe.cjs) re-verifies BOTH against tonight's payload, so a
# divergence between the two implementations is a probe failure, never a silent
# disagreement between the log and the screen.
#
# `Assumption:` the numeric thresholds that turn the source documents' prose into
# rules are Claude's translation (uplift Part K, closing note). They live in ONE
# block below, each with its source line.
#
# THE K1.1 JOIN RULE (adjudicated 2026-09-23, documented in FZ_RULES below and in
# build_ep_event's docstring — tools/fz_probe.cjs re-derives exactly this):
#   · the pick = the MOST RECENT filing whose reaction session is at or before
#     tonight (the feed is pre-sorted by (filing_day, event_ts), so a tie keeps
#     the earlier filing); the reaction session = the first session the NAME
#     traded on or after filing_day;
#   · the 3-60 session window is a COHORT predicate (fz_cohort_of), never a join
#     predicate — a fresh filing still stamps row.epEvent for the catalyst line;
#   · reactionRvol = reaction-session volume / the mean of the non-zero, non-null
#     volumes of the 20 sessions before it, 2 dp, null when unavailable;
#   · sessionsSince = NSE sessions from the reaction session to tonight;
#   · every measured field is computed from OUR candles on the NAME's own series
#     (a name that skipped calendar sessions must not read shifted bars).
# ============================================================================

FZ_RULES = {
    # K1 · the three cohorts
    "rsPctileMin": 90,                     # doc: rs63Pctile >= 90
    "leaderFamilies": ["FLAT_BASE_CHEAT", "BASE_ON_BASE", "HVC_RECLAIM", "SQUEEZE", "AVWAP_PP"],
    "barredInWeakTape": ["MA_PULLBACK", "MA_RECLAIM"],   # doc: barred in CHOP and BEAR
    "ipoBaseStartSessions": 25,            # Assumption: base started within 25 sessions of listing
    "ipoMaxListedSessions": 190,           # doc: listedSessions <= 190
    "ipoMaxDepthPct": 35,                  # doc: depth > 35% = bottom carving
    "ipoDayRetraceMaxPct": 50,             # doc (Stocksgeeks): IPO-day range not retraced > 50%
    "ipoMaxPivotAdr": 1,                   # doc: price not more than 1 ADR above the pivot
    "epMinSessions": 3,                    # doc: a filing 3–60 sessions ago
    "epMaxSessions": 60,
    # The K1.1 join rule (build_ep_event): the row's epEvent is the MOST RECENT
    # filing whose reaction session (the first session the NAME traded on or after
    # filing_day) is at or before tonight; epMinSessions/epMaxSessions gate the
    # COHORT only (fz_cohort_of), never the join. reactionRvol = the reaction
    # session's volume / the mean of the non-zero volumes of the 20 sessions
    # before it (the rvol20 baseline), 2 dp, null when unavailable. The window is
    # not a constant here on purpose: it is the same 20-session convention rvol20
    # already carries, so the two implementations cannot drift.
    "epEpsYoyMin": 25,                     # doc: EPS YoY >= 25% ...
    "epRevYoyMin": 15,                     # ... with revenue YoY >= 15%
    "epGapMinPct": 3,                      # doc: gap >= 3% or first day >= +5%
    "epFirstDayMinPct": 5,
    "epQualityVerified": ["Good", "Great", "Excellent"],   # doc: filing + Good-or-better
    "epVerdictVerified": ["BEAT", "STRONG_BEAT"],
    "minAdtvCr": 5,                        # doc: adtvCr >= 5
    "cap": {"BULL": 8, "CHOP": 5, "BEAR": 3},   # doc: regime cap
    # K1.2 · Kedia base types
    "ipo": {
        "jCurveListedMax": 7, "jCurveContractBars": 3,
        "flagUpDays": 3, "flagWindowSessions": 7, "flagBarsMin": 5, "flagBarsMax": 7, "flagHoldPct": 50,
        "shallowDepthLo": 10, "shallowDepthHi": 20, "shallowNarrowDurationMax": 15,
        "shallowWideDurationMin": 15, "shallowWideDurationMax": 130,
        "deepDepthLo": 20, "deepDepthHi": 35, "deepNarrowDurationMin": 10, "deepNarrowDurationMax": 25,
        "deepWideDurationMin": 25,
        "vRecoveryDepthMin": 25, "vRecoverySessionsMax": 5, "vRecoveryWithinPct": 3,
        "tightAreaBars": 3, "tightAreaRmvMax": 15,
        "stopActMaxPct": 5,                # doc: stop <= 5% → ACT; > 5% → WATCH
        "sellIntoStrengthPct": 20, "sellIntoStrengthUpDays": 3,
        "baseFirstTargetLo": 15, "baseFirstTargetHi": 20,
    },
    # K2 · the status ladder
    "triggerTomorrowAdr": (-0.5, 0.0),
    "vcpWindows": 3, "vcpWindowBars": 10, "vcpR3MaxAdr": 3,
    "tightenRmvMax": 15, "tightenFallSessions": 3,
    "epNearPct": (-8.0, 2.0), "ipoNearAdr": 1,
    "pullbackDownCloses": 3, "pullbackRmvMax": 40,
    # K3 · the card
    "gapSkipAdr": 0.5,
    # K6 · the scoreboard
    "minForJudge": 30, "dropSessions": 10, "dropExtendedSessions": 3,
}

EP_FEED_REL = "design/data/ep_earnings.jsonl"
FOCUS_ZONE_LOG_REL = "design/data/focus_zone_log.jsonl"


def load_ep_feed(path: Path) -> dict[str, list[dict]]:
    """K1.1 source: design/data/ep_earnings.jsonl (tools/ingest_ep_earnings.py output).

    One row per filing. Returns {SYMBOL: [rows sorted by filing_day]} — an absent
    or unreadable file is an EMPTY feed (never a failed build); the coverage line
    then says so.
    """
    out: dict[str, list[dict]] = {}
    try:
        if not path.exists():
            print(f"[fz] ep feed missing at {path} — epEvent stays null on every row", file=sys.stderr)
            return out
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    d = json.loads(line)
                except Exception:  # noqa: BLE001 — one bad line never fails the feed
                    continue
                sym = str(d.get("symbol") or "").strip().upper()
                fd = str(d.get("filing_day") or "")[:10]
                if not sym or not fd:
                    continue
                try:
                    d["_filing_day"] = dt.date.fromisoformat(fd)
                except Exception:  # noqa: BLE001
                    continue
                out.setdefault(sym, []).append(d)
        for sym in out:
            out[sym].sort(key=lambda x: (x["_filing_day"], x.get("event_ts") or 0))
    except Exception as exc:  # noqa: BLE001 — the feed is an enhancement, never a hard dependency
        print(f"[warn] ep feed load: {exc}", file=sys.stderr)
    return out


def _fz_next_session(filing_day: dt.date, dates: list) -> int | None:
    """The next NSE session on or after `filing_day` (its index), or None."""
    for i, d in enumerate(dates):
        if d >= filing_day:
            return i
    return None


def build_ep_event(feed_rows: list[dict], dates: list, curr_idx: int,
                   highs: list, lows: list, closes: list, volumes: list | None,
                   sym_dates: list | None = None) -> dict | None:
    """K1.1: join ep_earnings.jsonl on symbol + filing session -> row.epEvent.

    THE ONE RULE (adjudicated 2026-09-23; tools/fz_probe.cjs re-derives exactly
    this, and the Checkpoint FZ probe fails on any divergence):

      · PICK — among the symbol's feed filings whose REACTION SESSION is at or
        before tonight, the MOST RECENT wins (largest calendar index; the feed
        is pre-sorted by (filing_day, event_ts), so a tie keeps the earlier
        filing). The reaction session = the first session the NAME actually
        traded on or after `filing_day` — a bar its own series carries, because
        every measurement below runs on that series. The 3-60 session window is
        a COHORT predicate (fz_cohort_of), never a join predicate: a fresh
        filing still stamps the row, so the card's catalyst line and the
        EP-today detection keep seeing it (2026-09-22: 3 rows carry a filing
        0-2 sessions old; none of them has an in-window filing, so the cohort
        list is identical under either reading).
      · reactionRvol — the volume on the reaction session / the mean of the
        non-zero, non-null volumes of the 20 sessions immediately BEFORE it
        (the same baseline convention as rvol20). 2 dp. Null when the reaction
        session has no volume, or when the baseline is empty — a null is never
        a guess.
      · sessionsSince — the NSE-session distance from the reaction session to
        tonight (the calendar count the spec's "3-60 sessions ago" reads).
      · edLowHeld — RECOMPUTED FROM OUR CANDLES (no close below edLow since the
        filing); the feed's own snapshot flag is never copied. `postBaseHigh`
        and `reactionRvol` are measured from our candles too (the K2 near-rule
        and the K4 modifiers need them; the feed carries neither).

    `sym_dates` = the symbol's own session dates (s["dates"] at the call site).
    The calendar index of a filing is NOT an index into the symbol's series: a
    name that did not trade every calendar session (538 of tonight's 2,573 rows,
    310 of them with an epEvent) would otherwise read shifted bars and publish
    edLowHeld / postBaseHigh / reactionRvol measured on the wrong sessions (the
    2026-09-23 probe failure: 205 of 1,603 comparable rows). With `sym_dates`
    the bar is exact; without it (tools/fz_ep_join_check.py, which feeds the
    payload's own 40-bar window) the calendar mapping stands — correct inside a
    window the name traded in full.
    """
    if not feed_rows or not dates:
        return None
    best_si = None
    best_cal = None
    best = None
    for e in feed_rows:
        if sym_dates:
            si = None
            for i, d in enumerate(sym_dates):
                if d >= e["_filing_day"]:
                    si = i
                    break
            if si is None:
                continue          # filed after the name's last traded session — not measurable
            cal_i = _fz_next_session(sym_dates[si], dates)
        else:
            cal_i = _fz_next_session(e["_filing_day"], dates)
            si = cal_i
        if cal_i is None or cal_i > curr_idx:
            continue
        if best_cal is None or cal_i > best_cal:
            best_cal, best_si, best = cal_i, si, e
    if best is None or best_si is None or best_cal is None:
        return None
    e = best
    ed_high = e.get("ed_high")
    ed_low = e.get("ed_low")
    if not isinstance(ed_high, (int, float)):
        ed_high = highs[best_si] if best_si < len(highs) else None
    if not isinstance(ed_low, (int, float)):
        ed_low = lows[best_si] if best_si < len(lows) else None
    held = None
    if isinstance(ed_low, (int, float)):
        held = True
        for i in range(best_si + 1, min(curr_idx, len(closes) - 1) + 1):
            if isinstance(closes[i], (int, float)) and closes[i] < ed_low:
                held = False
                break
    post_high = None
    for i in range(best_si, min(curr_idx, len(highs) - 1) + 1):
        if isinstance(highs[i], (int, float)) and (post_high is None or highs[i] > post_high):
            post_high = highs[i]
    rvol = None
    if volumes is not None and best_si < len(volumes) and isinstance(volumes[best_si], (int, float)):
        base = [v for v in volumes[max(0, best_si - 20):best_si] if isinstance(v, (int, float)) and v > 0]
        if base:
            avg = sum(base) / len(base)
            if avg > 0:
                rvol = round(volumes[best_si] / avg, 2)
    return {
        "filingSession": dates[best_cal].isoformat(),
        "quality": e.get("quality"),
        "verdict": e.get("verdict"),
        "epsYoy": e.get("eps_yoy"),
        "revYoy": e.get("revenue_yoy"),
        "gapPct": e.get("post_earnings_gap_pct"),
        "firstDayPct": e.get("post_earnings_first_day_pct"),
        "edHigh": round(float(ed_high), 2) if isinstance(ed_high, (int, float)) else None,
        "edLow": round(float(ed_low), 2) if isinstance(ed_low, (int, float)) else None,
        "edLowHeld": held,
        "sessionsSince": curr_idx - best_cal,
        "sourceUrl": e.get("attachment_url") or "",
        # measured from our candles (documented additions; the feed carries neither)
        "postBaseHigh": round(float(post_high), 2) if isinstance(post_high, (int, float)) else None,
        "reactionRvol": rvol,
    }


def ep_quality_verified(ep: dict | None) -> bool:
    """K1.1: what 'verified EP' means now — a filing plus Good-or-better results.

    Good/Great/Excellent quality, or a BEAT / STRONG_BEAT verdict, or EPS YoY
    >= 25% with revenue YoY >= 15%. A filing that fails all three is not verified.
    """
    if not ep:
        return False
    if ep.get("quality") in FZ_RULES["epQualityVerified"]:
        return True
    if ep.get("verdict") in FZ_RULES["epVerdictVerified"]:
        return True
    ey, ry = ep.get("epsYoy"), ep.get("revYoy")
    if isinstance(ey, (int, float)) and isinstance(ry, (int, float)) \
            and ey >= FZ_RULES["epEpsYoyMin"] and ry >= FZ_RULES["epRevYoyMin"]:
        return True
    return False


# ============================================================================
# S-55 · EP Lab event board register (design scope, beside the IPO Lab).
#
# The board is built from the SAME joins the rest of the product already reads:
#   · the K1.1 earnings-feed rows (design/data/ep_earnings.jsonl) for event
#     identity, catalyst dates/times and the source gap status;
#   · build_ep_event per event for the reaction side (reaction session,
#     sessionsSince, reactionRvol, earnings-day low state — measured from OUR
#     candles under the one adjudicated join rule);
#   · the existing delayed-EP join results (collected in the row loop) and the
#     W15-F4 non-earnings signature surges (collected in the row loop);
#   · payload.ipoRadar.cohort for the shared stock identity cross-link.
# No second feed, no parallel detector, no invented event: a missing or changed
# raw reference yields an explicit source_unavailable board (empty, with reason).
# Event identity: one record per source row; the ID is deterministic from
# symbol + filing day + source event time. Duplicate-looking source rows stay
# separate and carry the S-54 flags verbatim. No current-time stamp is ever
# produced; every date shown is a source date.
# ============================================================================

EP_RAW_REF_REL = "indicators/90_reference/EP.json"
EP_RAW_REF_SHA256 = "c625045c59c0036a02587523aa9406f742f766c5e2173c80e7e348f7fcc9d15a"
EP_EXTRACT_REL = "design/data/ep_reference_extract.json"
EP_EXTRACT_SHA256 = "ec3bba6a407ad1c7eea216979b6960c9b95ffc3e6067e1a9e41a5252dd197a98"
EP_FEED_META_REL = "design/data/ep_earnings.meta.json"


def _sha256_file(path: Path) -> str | None:
    """Whole-file sha256, or None when the file cannot be read."""
    try:
        digest = hashlib.sha256()
        with path.open("rb") as source:
            for block in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(block)
        return digest.hexdigest()
    except OSError:
        return None


def _ep_source_file_state(rel: str, frozen_sha: str) -> dict:
    """Presence + hash state of one frozen input, checked against its frozen digest."""
    path = HERE / rel
    state = {"path": rel, "present": False, "sha256": None, "matchesFrozen": False}
    if path.is_file():
        state["present"] = True
        state["sha256"] = _sha256_file(path)
        state["matchesFrozen"] = state["sha256"] == frozen_sha
    return state


def ep_feed_census(path: Path) -> dict:
    """Count every source line and every loader skip reason (mirrors load_ep_feed).

    The K1.1 loader skips bad JSON, missing symbols and missing/unparseable
    filing days without a word; the board reports those counts instead of
    hiding them. Stdlib only; never raises on a missing file.
    """
    census = {"lines": 0, "parsed": 0, "skippedBadJson": 0, "skippedNoSymbol": 0,
              "skippedNoFilingDay": 0, "skippedBadFilingDay": 0}
    try:
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                census["lines"] += 1
                try:
                    row = json.loads(line)
                except Exception:  # noqa: BLE001 — one bad line never fails the census
                    census["skippedBadJson"] += 1
                    continue
                if not str(row.get("symbol") or "").strip():
                    census["skippedNoSymbol"] += 1
                    continue
                day = str(row.get("filing_day") or "")[:10]
                if not day:
                    census["skippedNoFilingDay"] += 1
                    continue
                try:
                    dt.date.fromisoformat(day)
                except Exception:  # noqa: BLE001
                    census["skippedBadFilingDay"] += 1
                    continue
                census["parsed"] += 1
    except OSError:
        pass
    census["skippedTotal"] = (census["skippedBadJson"] + census["skippedNoSymbol"]
                              + census["skippedNoFilingDay"] + census["skippedBadFilingDay"])
    return census


def build_ep_board(ep_feed_by_sym: dict, data_by_sym: dict, dates: list, curr_idx: int,
                   rows: list, ipo_radar: dict | None,
                   delayed_obs: list, nonearnings_obs: list, estimated_ahead_count: int,
                   session_day) -> dict:
    """S-55: assemble payload.epBoard — the EP Lab event board register.

    Statuses: 'ok' carries events + exclusions + counts; 'source_unavailable'
    (missing/changed feed, raw reference or S-54 extraction) carries the exact
    reason and ZERO events — the honest empty board, never fabricated rows.
    """
    feed_rel = EP_FEED_REL
    feed_path = HERE / feed_rel
    census = ep_feed_census(feed_path)
    raw_ref = _ep_source_file_state(EP_RAW_REF_REL, EP_RAW_REF_SHA256)
    extract_state = _ep_source_file_state(EP_EXTRACT_REL, EP_EXTRACT_SHA256)
    meta: dict = {}
    try:
        meta = json.loads((HERE / EP_FEED_META_REL).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 — meta is reporting only
        meta = {}
    extract_doc: dict | None = None
    try:
        extract_doc = json.loads((HERE / EP_EXTRACT_REL).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        extract_doc = None

    source = {
        "feedFile": feed_rel,
        "feedSha256": _sha256_file(feed_path),
        "feedRows": census["parsed"],
        "feedSymbols": len(ep_feed_by_sym),
        "feedCensus": census,
        "sourceCapturedAt": meta.get("source_captured_at"),
        "sourceSha256": meta.get("source_sha256"),
        "sourceWindow": meta.get("window"),
        "rawReference": raw_ref,
        "rawExtract": extract_state,
        "rightsStatus": str(((extract_doc or {}).get("rights") or {}).get("status") or "unverified"),
        "pageDateModifiedUtc": str((((extract_doc or {}).get("time") or {})
                                    .get("embedded_page_dateModified_utc")) or "") or None,
        "session": session_day.isoformat(),
    }

    unavailable_reason = None
    if not feed_path.is_file() or census["parsed"] == 0:
        unavailable_reason = (f"the earnings feed {feed_rel} is not available or carries "
                              "no readable rows")
    elif not raw_ref["present"]:
        unavailable_reason = (f"the frozen raw reference {EP_RAW_REF_REL} is not present "
                              "in this build")
    elif not raw_ref["matchesFrozen"]:
        unavailable_reason = (f"the raw reference {EP_RAW_REF_REL} does not match the frozen "
                              f"hash {EP_RAW_REF_SHA256[:12]}… — the board refuses a changed source")
    elif not extract_state["present"]:
        unavailable_reason = (f"the S-54 extraction {EP_EXTRACT_REL} is not present in this build")
    elif not extract_state["matchesFrozen"]:
        unavailable_reason = (f"the S-54 extraction {EP_EXTRACT_REL} does not match its frozen "
                              f"hash {EP_EXTRACT_SHA256[:12]}…")

    base = {
        "schemaVersion": "ep-board-v1.0",
        "session": session_day.isoformat(),
        "source": source,
        "policy": {
            "stateCandidate": ("the source names a catalyst; this build cannot measure a reaction "
                               "session for it in the admitted window (reason on the record)"),
            "statePriceConfirmed": ("this build measured the reaction session in its own candles "
                                    "(relative volume and the earnings-day low state are "
                                    "observations, not a score)"),
            "noScores": ("the board shows observations and source claims only; it computes no "
                         "recommendation score and no success rate"),
            "timestamps": ("every date and time is a source date; the board prints no current-time "
                           "stamp and no live badge"),
            "identity": ("one stock record per symbol; the event ID is distinct per source row; "
                         "IPO-linked events cross-link the same stock record, never a duplicate"),
            "rights": ("the source is a public web-response capture; rights are unverified — "
                       "internal reference use only"),
        },
    }

    if unavailable_reason:
        base["status"] = "source_unavailable"
        base["reason"] = unavailable_reason
        base["events"] = []
        base["excluded"] = []
        base["counts"] = {
            "events": 0, "earnings": 0, "nonEarnings": 0, "candidates": 0,
            "priceConfirmed": 0, "reverse": 0, "delayed": 0, "ipoLinked": 0,
            "flagged": 0, "excluded": 0, "upcomingExcluded": 0,
            "estimatedAhead": 0, "stocks": 0, "distinctEventIds": 0,
            "filingDays": 0, "windowDays": 0, "zeroRecordDays": 0,
        }
        # S-56: the follow-through register mirrors the board's unavailable state
        base["followThrough"] = {
            "status": "source_unavailable",
            "reason": unavailable_reason,
            "rulesVersion": EP_FT_RULES_VERSION,
            "session": session_day.isoformat(),
            "rules": ep_ft_rulebook(),
            "episodes": [],
            "unmeasured": [],
            "counts": {
                "records": 0, "episodes": 0, "unmeasured": 0,
                "states": {name: 0 for name in ("candidate", "first_response", "delayed_response",
                                                "follow_through", "pullback", "constructive_reset",
                                                "severe_failure")},
                "entryOutcomes": {"not_evaluated": 0},
                "repeated": 0, "firstEpisodes": 0, "unknownTiming": 0,
                "withUntradedSessions": 0, "withSkippedCandles": 0, "pathEntries": 0,
                "transitionsByKind": {}, "responseTiming": {"immediate": 0, "delayed": 0,
                                                            "not_yet": 0, "not_evaluated": 0},
            },
            "checks": {"countPartition": True, "entryEpisodeLabelsDistinct": True,
                       "pathsChronological": True},
        }
        return base

    # ---- S-54 flagged groups, reused verbatim (never re-derived silently) ------
    flagged_by_key: dict[tuple, list] = {}
    flagged_by_symbol: dict[str, list] = {}
    for group in (extract_doc or {}).get("flagged_groups") or []:
        kind = str(group.get("kind") or "")
        for member in group.get("members") or []:
            sym = str(member.get("symbol") or "")
            if kind == "same_symbol_same_filing_day_multiple_records":
                key = (sym, str(member.get("filing_day") or "")[:10])
                flagged_by_key.setdefault(key, []).append(
                    "same symbol and filing day as another source record — kept separate, "
                    "not merged (S-54 flag)")
            elif kind == "same_symbol_quarter_label_multiple_records":
                flagged_by_symbol.setdefault(sym, []).append(
                    "same symbol and quarter as other source records with no quarter label — "
                    "kept separate, not merged (S-54 flag)")
            elif kind == "quarter_label_vs_period_end_mismatch":
                flagged_by_symbol.setdefault(sym, []).append(
                    "the source quarter label and the period end disagree — preserved "
                    "verbatim for source review (S-54 flag)")

    # ---- shared stock identity + IPO cross-link index --------------------------
    ipo_by_sym: dict[str, dict] = {}
    if ipo_radar:
        for rec in ipo_radar.get("cohort") or []:
            sym = str(rec.get("symbol") or "")
            if sym:
                ipo_by_sym[sym] = {
                    "symbol": sym,
                    "companyName": rec.get("companyName"),
                    "listed": rec.get("listed"),
                    "origin": rec.get("origin"),
                    "identityState": rec.get("identityState"),
                    "stage": rec.get("stage"),
                }

    # The board also detects same symbol + same filing day groups in its OWN feed
    # (independent of the S-54 flags): duplicate-looking rows stay separate and are
    # flagged, never merged.
    same_day: dict[tuple, int] = {}
    for _rows in ep_feed_by_sym.values():
        for _row in _rows:
            _key = (str(_row.get("symbol") or ""), _row["_filing_day"].isoformat())
            same_day[_key] = same_day.get(_key, 0) + 1

    events: list[dict] = []
    excluded: list[dict] = []
    upcoming_count = 0
    linked_delayed_keys: set = set()

    for sym in ep_feed_by_sym:
        for feed_row in ep_feed_by_sym[sym]:
            filing_day = feed_row["_filing_day"]
            fd = filing_day.isoformat()
            ts = feed_row.get("event_ts")
            ts = int(ts) if isinstance(ts, (int, float)) and int(ts) > 0 else None
            event_id = f"EP:{sym}:{fd}:{ts}" if ts else f"EP:{sym}:{fd}:na"
            if feed_row.get("isUpcoming") is True:
                upcoming_count += 1
                excluded.append({"eventId": event_id, "symbol": sym,
                                 "reason": ("the source marks this record as upcoming/scheduled — "
                                            "it carries no event facts yet (no event time, quarter "
                                            "or results quality)"),
                                 "filingDay": fd})
                continue
            series = data_by_sym.get(sym)
            if series is None or not (series.get("dates") or []):
                excluded.append({"eventId": event_id, "symbol": sym,
                                 "reason": "no admitted price series for this symbol in this build",
                                 "filingDay": fd})
                continue

            record = build_ep_event([feed_row], dates, curr_idx,
                                    series.get("highs") or [], series.get("lows") or [],
                                    series.get("closes") or [], series.get("volumes"),
                                    sym_dates=series.get("dates") or None)
            if record is not None:
                reaction = {
                    "measured": True, "session": record["filingSession"],
                    "sessionsSince": record["sessionsSince"],
                    "reactionRvol": record["reactionRvol"],
                    "edHigh": record["edHigh"], "edLow": record["edLow"],
                    "edLowHeld": record["edLowHeld"],
                    "postBaseHigh": record["postBaseHigh"], "reason": None, "note": None,
                }
                state = "price_confirmed"
            else:
                first_own = next((d for d in series["dates"] if d >= filing_day), None)
                if first_own is None:
                    why = ("the name has no admitted session on or after the filing day in the "
                           "loaded window")
                else:
                    why = "the reaction session is after the last loaded session"
                reaction = {"measured": False, "session": None, "sessionsSince": None,
                            "reactionRvol": None, "edHigh": None, "edLow": None,
                            "edLowHeld": None, "postBaseHigh": None, "reason": why, "note": None}
                state = "candidate"

            flags = {"reverse": feed_row.get("gap_status_label") == "reversed",
                     "delayed": False, "ipo": sym in ipo_by_sym}
            delayed_block = None
            delayed_obs_row = next((o for o in delayed_obs if o.get("symbol") == sym), None)
            if delayed_obs_row and delayed_obs_row.get("feedMatched") \
                    and record is not None \
                    and record["filingSession"] == delayed_obs_row.get("filedSession"):
                # The delayed join already points at THIS feed event: the event carries
                # the delayed block and no second (EPD) record is created — never a
                # duplicate record for the same filing.
                flags["delayed"] = True
                linked_delayed_keys.add((sym, str(delayed_obs_row.get("filedSession"))))
                delayed_block = {
                    "ageSessions": delayed_obs_row.get("ageSessions"),
                    "close": delayed_obs_row.get("close"),
                    "holdLevel": delayed_obs_row.get("holdLevel"),
                    "sma20": delayed_obs_row.get("sma20"),
                    "consolDriftPct": delayed_obs_row.get("consolDriftPct"),
                    "sourceUrl": delayed_obs_row.get("sourceUrl"),
                }
            flagged = []
            if same_day.get((sym, fd), 0) > 1:
                flagged.append("same symbol and filing day as another source record — kept "
                               "separate, not merged")
            for note in flagged_by_key.get((sym, fd), []):
                # the independent same-day detection already stated this fact
                if not any("same symbol and filing day" in existing for existing in flagged):
                    flagged.append(note)
            for note in flagged_by_symbol.get(sym, []):
                if note not in flagged:
                    flagged.append(note)
            if not feed_row.get("quarter_label"):
                flagged.append("no quarter label in the source record")

            source_utc = None
            if ts:
                source_utc = dt.datetime.fromtimestamp(ts / 1000.0, tz=dt.timezone.utc) \
                    .strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
            events.append({
                "eventId": event_id,
                "symbol": sym,
                "name": feed_row.get("company_name"),
                "cause": "earnings",
                "catalyst": {
                    "filingDay": fd,
                    "sourceEventTsMs": ts,
                    "sourceEventUtc": source_utc,
                    "timing": feed_row.get("timing"),
                    "quarterLabel": feed_row.get("quarter_label"),
                    "note": None,
                },
                "reaction": reaction,
                "state": state,
                "flags": flags,
                "sourceStatus": {
                    "gapStatus": feed_row.get("gap_status_label"),
                    "gapPct": feed_row.get("post_earnings_gap_pct"),
                    "firstDayPct": feed_row.get("post_earnings_first_day_pct"),
                    "edLowBroken": feed_row.get("ed_low_broken"),
                    "edLowBrokenDate": feed_row.get("ed_low_broken_date"),
                    "d1CandleLabel": feed_row.get("d1_candle_label"),
                    "quality": feed_row.get("quality"),
                    "verdict": feed_row.get("verdict"),
                    "epsYoy": feed_row.get("eps_yoy"),
                    "revYoy": feed_row.get("revenue_yoy"),
                    "capType": feed_row.get("cap_type"),
                    "exchange": feed_row.get("exchange"),
                },
                "ipo": ipo_by_sym.get(sym),
                "delayed": delayed_block,
                "flagged": flagged,
            })

    # ---- tonight's non-earnings signature surges (W15-F4 rows) -----------------
    for obs in nonearnings_obs:
        sym = str(obs.get("symbol") or "")
        events.append({
            "eventId": f"EPX:{sym}:{obs.get('session')}",
            "symbol": sym,
            "name": (ipo_by_sym.get(sym) or {}).get("companyName"),
            "cause": "non-earnings",
            "catalyst": {
                "filingDay": None, "sourceEventTsMs": None, "sourceEventUtc": None,
                "timing": None, "quarterLabel": None,
                "note": "no filing — the measured price/volume surge is the observation",
            },
            "reaction": {
                "measured": True, "session": obs.get("session"), "sessionsSince": 0,
                "reactionRvol": obs.get("rvol20"), "edHigh": None, "edLow": None,
                "edLowHeld": None, "postBaseHigh": None, "reason": None,
                "note": "measured on the surge session itself",
            },
            "state": "price_confirmed",
            "flags": {"reverse": False, "delayed": False, "ipo": sym in ipo_by_sym},
            "sourceStatus": {
                "surgeBasis": ("the canonical W15-F4 signature test (move threshold plus relative "
                               "volume and turnover floor)"),
                "sessionChangePct": obs.get("sessionChangePct"),
                "adtvCr": obs.get("adtvCr"),
                "adr20": obs.get("adr20"),
            },
            "ipo": ipo_by_sym.get(sym),
            "delayed": None,
            "flagged": [],
        })

    # ---- tonight's delayed-EP joins (exact values from the row loop) -----------
    for obs in delayed_obs:
        sym = str(obs.get("symbol") or "")
        if (sym, str(obs.get("filedSession"))) in linked_delayed_keys:
            continue  # already carried by the linked feed event — never a duplicate
        events.append({
            "eventId": f"EPD:{sym}:{obs.get('filedSession')}",
            "symbol": sym,
            "name": (ipo_by_sym.get(sym) or {}).get("companyName"),
            "cause": "earnings",
            "catalyst": {
                "filingDay": obs.get("filedSession"), "sourceEventTsMs": None,
                "sourceEventUtc": None, "timing": None, "quarterLabel": None,
                "note": ("filing date from the announcements source (filed session); the feed "
                         "carries no event time for this filing"),
            },
            "reaction": {
                "measured": True, "session": obs.get("filedSession"),
                "sessionsSince": obs.get("ageSessions"), "reactionRvol": None,
                "edHigh": obs.get("edHigh"), "edLow": obs.get("edLow"),
                "edLowHeld": None, "postBaseHigh": None, "reason": None,
                "note": ("delayed-EP join: the close held the 70% line of the earnings-day range, "
                         "stayed above the 20-session average and the consolidation drift was at "
                         "or under 15%"),
            },
            "state": "price_confirmed",
            "flags": {"reverse": False, "delayed": True, "ipo": sym in ipo_by_sym},
            "sourceStatus": {
                "subject": obs.get("subject"),
                "period": obs.get("period"),
                "qualityNote": obs.get("qualityNote"),
                "feedMatched": obs.get("feedMatched"),
                "joinNote": ("the results quality gate used the feed (3–60 sessions, earnings-day "
                             "low held)" if obs.get("feedMatched") else
                             ("the feed has no match for this filing; the older 2–15 session "
                              "window applied and the results quality is unknown")),
            },
            "ipo": ipo_by_sym.get(sym),
            "delayed": {
                "ageSessions": obs.get("ageSessions"),
                "close": obs.get("close"),
                "holdLevel": obs.get("holdLevel"),
                "sma20": obs.get("sma20"),
                "consolDriftPct": obs.get("consolDriftPct"),
                "sourceUrl": obs.get("sourceUrl"),
            },
            "flagged": [],
        })

    events.sort(key=lambda e: (str(e["catalyst"].get("filingDay") or ""), e["symbol"],
                               e["catalyst"].get("sourceEventTsMs") or 0, e["eventId"]))

    # ---- exclusions (counted, with reasons — never silent) ---------------------
    by_reason: dict[str, list] = {}
    for item in excluded:
        by_reason.setdefault(item["reason"], []).append(item)
    excluded_out = [
        {"reason": reason, "count": len(items),
         "examples": [x["symbol"] for x in items[:8]]}
        for reason, items in sorted(by_reason.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    ]
    if census["skippedTotal"] > 0:
        excluded_out.append({
            "reason": ("source lines skipped by the feed loader (malformed JSON, missing symbol, "
                       "missing or unparseable filing day)"),
            "count": census["skippedTotal"], "examples": [],
        })

    # ---- coverage dates: computed from the source rows, never copied -----------
    all_days = sorted({e["_filing_day"] for v in ep_feed_by_sym.values() for e in v})
    filing_days = len(all_days)
    window_days = ((all_days[-1] - all_days[0]).days + 1) if all_days else 0

    counts = {
        "events": len(events),
        "earnings": sum(1 for e in events if e["cause"] == "earnings"),
        "nonEarnings": sum(1 for e in events if e["cause"] == "non-earnings"),
        "candidates": sum(1 for e in events if e["state"] == "candidate"),
        "priceConfirmed": sum(1 for e in events if e["state"] == "price_confirmed"),
        "reverse": sum(1 for e in events if e["flags"]["reverse"]),
        "delayed": sum(1 for e in events if e["flags"]["delayed"]),
        "ipoLinked": sum(1 for e in events if e["flags"]["ipo"]),
        "flagged": sum(1 for e in events if e["flagged"]),
        "excluded": sum(x["count"] for x in excluded_out),
        "upcomingExcluded": upcoming_count,
        "estimatedAhead": int(estimated_ahead_count or 0),
        "stocks": len({e["symbol"] for e in events}),
        "distinctEventIds": len({e["eventId"] for e in events}),
        "filingDays": filing_days,
        "windowDays": window_days,
        "zeroRecordDays": max(0, window_days - filing_days),
    }
    if counts["earnings"] + counts["nonEarnings"] != counts["events"]:
        raise SystemExit("[epBoard] event cause partition broken — refusing to ship")
    if counts["candidates"] + counts["priceConfirmed"] != counts["events"]:
        raise SystemExit("[epBoard] event state partition broken — refusing to ship")
    if counts["distinctEventIds"] != counts["events"]:
        raise SystemExit("[epBoard] duplicate event id — refusing to ship")

    base["status"] = "ok"
    base["reason"] = None
    base["events"] = events
    base["excluded"] = excluded_out
    base["counts"] = counts
    # ---- S-56: the chronological follow-through register (documented addition) --
    follow_through = build_ep_followthrough(events, data_by_sym, dates, curr_idx, session_day)
    if follow_through["counts"]["records"] != len(events):
        raise SystemExit("[epBoard] follow-through record partition broken - refusing to ship")
    base["followThrough"] = follow_through
    return base


# ============================================================================
# S-56 - EP follow-through: chronological, versioned transition rules.
#
# The register walks each S-55 event's episode over the name's OWN dated
# candles, strictly in session order, and records observable transitions only.
# The rulebook below is FROZEN (ep-followthrough-v1.0) and ships in the payload:
# the rules are defined before any outcome is read, they reuse the existing EP
# levels and conventions, and they add NO new numeric detector threshold.
# Undefined or discretionary transitions stay 'Not evaluated'. Every walk is a
# pure function of the candles up to the session being read: appending future
# candles never rewrites an earlier decision (the future-suffix fixtures).
#
# Reused helpers / conventions (never forked):
#   · the release candle and its levels are read from the build's own candle
#     series by the name's OWN session index (the S-55 K1.1 join discipline);
#   · holdLine = edLow + 0.70 * (edHigh - edLow) - the delayed-EP join's 70%
#     line formula (the row-loop join that feeds payload.epBoard);
#   · a close strictly below edLow breaks the earnings-day low (the K1.1
#     edLowHeld recompute); a close at or above holdLine holds (the delayed-EP
#     join's reading); equality is never a crossing and never a new high (the
#     tools/live_shortlist/states.py discipline);
#   · strictly later sessions only - daily bars cannot order same-day events,
#     and a release after a session's close cannot move that session.
# ============================================================================

EP_FT_RULES_VERSION = "ep-followthrough-v1.0"

EP_FT_ENTRY_REASON = (
    "no admitted fill evidence: this build records no fills, orders, stops or intraday "
    "candles, so an entry outcome cannot be assigned; a hypothetical stop-out would not "
    "be an episode failure")

EP_FT_STATE_PRECEDENCE = ("severe_failure", "constructive_reset", "pullback",
                          "follow_through", "delayed_response", "first_response")

EP_FT_LABELS = {
    "candidate": "Candidate - waiting for a measurable response",
    "first_response": "First response",
    "delayed_response": "Delayed response",
    "follow_through": "Follow-through",
    "pullback": "Pullback",
    "constructive_reset": "Constructive reset",
    "severe_failure": "Severe failure",
    "repeated_episode": "Repeated episode",
}

EP_FT_NOT_EVALUATED = [
    "entry trigger, stop-out and fill outcomes - no admitted plan, fill or intraday candles in this build",
    "same-day intrabar sequence - daily bars cannot order events inside one session",
    "returns, outcome horizons and success rates - no authorized horizon, cost model or denominator at this node",
]


def ep_ft_rulebook() -> dict:
    """The frozen S-56 rulebook as shipped: every state with its observable predicate."""
    return {
        "rulesVersion": EP_FT_RULES_VERSION,
        "scope": ("one episode per source event; walked over the name's own dated candles in "
                  "session order; only observable transitions are recorded; each transition kind "
                  "is observed at most once per episode in this version"),
        "alignment": {
            "pre_or_during": ("timing Pre or During: the release session is the first own session "
                              "on or after the filing day (the release-day bar mixes pre-release and "
                              "post-release action when the filing is During)"),
            "after": ("timing After: the release session is the first own session strictly after the "
                      "filing day when the name traded that day (an after-close release cannot move "
                      "a session whose close already printed); otherwise the first own session on or "
                      "after the filing day"),
            "holiday": ("timing Holiday: the source labels the filing day a holiday; the release "
                        "session is the first own session on or after it"),
            "unknown": ("timing missing (delayed-EP records carry no event time): the release session "
                        "is the first own session on or after the filed session; same-day order cannot "
                        "be established and stays Not evaluated"),
            "surge": ("non-earnings records carry no filing: the measured price/volume surge session "
                      "is the observation; there is no release time to align"),
        },
        "levels": ("edLow = the release candle's low, edHigh = its high, holdLine = edLow + 0.70 * "
                   "(edHigh - edLow) - the delayed-EP join's 70% line formula; all read from the "
                   "build's own candles by the name's own session index"),
        "reading": {
            "holds": "a close at or above holdLine holds the 70% line (the delayed-EP join reading)",
            "breaks": "a close strictly below edLow breaks the earnings-day low (the K1.1 edLowHeld recompute)",
            "equality": "equality is never a crossing and never a new high (the delayed-state helper discipline)",
            "order": "strictly later sessions only - daily bars cannot establish same-day intrabar order",
        },
        "states": [
            {"name": "candidate", "kind": "state",
             "definition": ("the source names a catalyst and the frozen alignment cannot measure a "
                            "release session for it in the admitted window (the exact reason is on "
                            "the record); no transition is inferred")},
            {"name": "first_response", "kind": "transition",
             "definition": ("the release session is measured: the first admitted session the news "
                            "could move, aligned from the source timing; recorded with the session's "
                            "candle facts")},
            {"name": "delayed_response", "kind": "transition",
             "definition": ("the release session did not close above the previous close and a later "
                            "session is the first to close above its previous close while the episode "
                            "low still holds; a timing observation, not a score")},
            {"name": "follow_through", "kind": "transition",
             "definition": ("a later session closes at or above the 70% line and prints a high "
                            "strictly above every earlier episode high; equality is not a new high")},
            {"name": "pullback", "kind": "transition",
             "definition": ("a later session closes below the 70% line while the earnings-day low "
                            "still holds (a close strictly below it would be severe failure)")},
            {"name": "constructive_reset", "kind": "transition",
             "definition": ("after an observed pullback, a later session closes at or above the 70% "
                            "line again while the earnings-day low never broke")},
            {"name": "severe_failure", "kind": "transition",
             "definition": ("a later session closes strictly below the earnings-day low - the "
                            "episode's structural level (the existing earnings-day-low rule); an "
                            "entry stop-out alone is not this state")},
            {"name": "repeated_episode", "kind": "overlay",
             "definition": ("the same stock carries an earlier episode in the register; the later "
                            "episode links back to it, separate event IDs are kept, and the earlier "
                            "record is never rewritten")},
        ],
        "entryPolicy": EP_FT_ENTRY_REASON,
        "notEvaluated": list(EP_FT_NOT_EVALUATED),
    }


def ep_ft_release_index(own_dates: list, filing_day, timing) -> dict | None:
    """S-56 release alignment: the first own session the news could move, or None.

    Pre/During -> first own session >= filing_day.
    After      -> first own session strictly after filing_day when the name traded
                  that day; otherwise the first own session >= filing_day.
    Holiday    -> first own session >= filing_day (the source labels it a holiday).
    unknown    -> first own session >= filing_day, timingKnown False.
    """
    if not own_dates or filing_day is None:
        return None
    t = str(timing or "")
    traded_on_day = filing_day in own_dates
    if t == "After":
        if traded_on_day:
            for i, d in enumerate(own_dates):
                if d > filing_day:
                    return {"index": i, "alignment": "after-close-next-session", "timingKnown": True,
                            "note": ("the source times the release after the close of the filing day; "
                                     "the release session is the next session the name traded")}
            return None  # release after the last loaded session - nothing to measure yet
        for i, d in enumerate(own_dates):
            if d >= filing_day:
                return {"index": i, "alignment": "after-close-filing-day-not-traded", "timingKnown": True,
                        "note": ("the name did not trade on the filing day; the release session is "
                                 "its first traded session on or after it")}
        return None
    if t == "Holiday":
        for i, d in enumerate(own_dates):
            if d >= filing_day:
                return {"index": i, "alignment": "holiday-next-session", "timingKnown": True,
                        "note": "the source labels the filing day a holiday; no session traded on it"}
        return None
    if t in ("Pre", "During"):
        for i, d in enumerate(own_dates):
            if d >= filing_day:
                note = None
                if not traded_on_day:
                    note = ("the name did not trade on the filing day; the release session is its "
                            "first traded session on or after it")
                elif t == "During":
                    note = ("the release-day bar mixes pre-release and post-release action; same-day "
                            "order cannot be established")
                return {"index": i, "alignment": "pre-or-during", "timingKnown": True, "note": note}
        return None
    # missing / unrecognized timing (delayed-EP records carry no event time)
    for i, d in enumerate(own_dates):
        if d >= filing_day:
            return {"index": i, "alignment": "timing-unknown", "timingKnown": False,
                    "note": ("the source carries no release time for this filing; the release session "
                             "is the first session on or after the filed session and same-day order "
                             "cannot be established")}
    return None


def ep_ft_walk(series: dict, release_idx: int, upto_idx: int | None = None) -> dict:
    """S-56: one episode's chronological transition walk (pure; candles only).

    Reads ONLY the name's own candles up to `upto_idx` (default: the series
    end), so appending later candles cannot change any output for an earlier
    upto_idx. Each transition kind fires at most once; transitions are strictly
    cross-session; equality is never a crossing or a new high.
    """
    dates = list(series.get("dates") or [])
    closes = list(series.get("closes") or [])
    highs = list(series.get("highs") or [])
    lows = list(series.get("lows") or [])
    opens = list(series.get("opens") or [])

    def num(v) -> bool:
        return isinstance(v, (int, float)) and not isinstance(v, bool)

    def r4(v):
        return round(float(v), 4)

    empty = {"status": "not_evaluated", "reason": None, "path": [], "state": "not_evaluated",
             "levels": None, "responseTiming": "not_evaluated", "skippedCandles": [],
             "lastEvaluatedSession": None}
    if not dates or release_idx is None or not (0 <= int(release_idx) < len(dates)):
        empty["reason"] = "no release session to walk from"
        return empty
    release_idx = int(release_idx)
    aligned = min(len(dates), len(closes), len(highs), len(lows))
    last = (aligned - 1) if upto_idx is None else min(int(upto_idx), aligned - 1)
    if last < release_idx:
        empty["reason"] = "the release session has no candle in the loaded window"
        return empty
    c_r, h_r, l_r = closes[release_idx], highs[release_idx], lows[release_idx]
    if not (num(c_r) and num(h_r) and num(l_r)):
        empty["reason"] = "the release candle carries no usable close/high/low"
        return empty
    ed_low, ed_high = float(l_r), float(h_r)
    rng = ed_high - ed_low
    hold_line = ed_low + 0.70 * rng if rng > 0 else ed_low
    levels = {"edLow": r4(ed_low), "edHigh": r4(ed_high), "range": r4(rng), "holdLine": r4(hold_line)}
    prev_close = None
    if release_idx > 0 and num(closes[release_idx - 1]):
        prev_close = float(closes[release_idx - 1])
    day0_up = None if prev_close is None else bool(float(c_r) > prev_close)

    path = [{
        "kind": "first_response",
        "session": dates[release_idx].isoformat(),
        "sessionsSinceRelease": 0,
        "evidence": {
            "open": r4(opens[release_idx]) if release_idx < len(opens) and num(opens[release_idx]) else None,
            "high": r4(ed_high), "low": r4(ed_low), "close": r4(c_r),
            "previousClose": None if prev_close is None else r4(prev_close),
            "releaseDayUpClose": day0_up,
            "closeAtOrAboveHoldLine": bool(float(c_r) >= hold_line),
        },
    }]
    fired = {"first_response"}
    skipped: list[str] = []
    running_high = ed_high
    pullback_session = None
    for i in range(release_idx + 1, last + 1):
        c, h, l = closes[i], highs[i], lows[i]
        if not (num(c) and num(h) and num(l)):
            skipped.append(dates[i].isoformat())
            continue
        c, h = float(c), float(h)
        session = dates[i].isoformat()
        rel = i - release_idx
        if "severe_failure" not in fired:
            if c < ed_low:
                fired.add("severe_failure")
                path.append({"kind": "severe_failure", "session": session, "sessionsSinceRelease": rel,
                             "evidence": {"close": r4(c), "edLow": levels["edLow"],
                                          "belowBy": r4(ed_low - c)}})
            elif c < hold_line:
                if "pullback" not in fired:
                    fired.add("pullback")
                    pullback_session = session
                    path.append({"kind": "pullback", "session": session, "sessionsSinceRelease": rel,
                                 "evidence": {"close": r4(c), "holdLine": levels["holdLine"],
                                              "edLow": levels["edLow"], "stillAboveEdLow": True}})
            else:
                if "pullback" in fired and "constructive_reset" not in fired:
                    fired.add("constructive_reset")
                    path.append({"kind": "constructive_reset", "session": session,
                                 "sessionsSinceRelease": rel,
                                 "evidence": {"close": r4(c), "holdLine": levels["holdLine"],
                                              "pullbackSession": pullback_session}})
                elif "follow_through" not in fired and h > running_high:
                    fired.add("follow_through")
                    path.append({"kind": "follow_through", "session": session,
                                 "sessionsSinceRelease": rel,
                                 "evidence": {"high": r4(h), "priorEpisodeHigh": r4(running_high),
                                              "close": r4(c), "closeAtOrAboveHoldLine": True}})
        # delayed response: a timing observation, independent of the structural ladder;
        # it fires only while the episode structure still holds (no severe failure yet)
        if ("delayed_response" not in fired and day0_up is False and "severe_failure" not in fired
                and i >= 1 and num(closes[i - 1]) and c > float(closes[i - 1])):
            fired.add("delayed_response")
            path.append({"kind": "delayed_response", "session": session, "sessionsSinceRelease": rel,
                         "evidence": {"close": r4(c), "previousClose": r4(closes[i - 1])}})
        if h > running_high:
            running_high = h
    state = "first_response"
    for kind in EP_FT_STATE_PRECEDENCE:
        if kind in fired:
            state = kind
            break
    if day0_up is None:
        response_timing = "not_evaluated"
    elif day0_up:
        response_timing = "immediate"
    elif "delayed_response" in fired:
        response_timing = "delayed"
    else:
        response_timing = "not_yet"
    return {"status": "ok", "reason": None, "path": path, "state": state, "levels": levels,
            "responseTiming": response_timing, "skippedCandles": skipped,
            "lastEvaluatedSession": dates[last].isoformat()}


def build_ep_followthrough(events: list, data_by_sym: dict, dates: list, curr_idx: int,
                           session_day) -> dict:
    """S-56: assemble payload.epBoard.followThrough - the chronological register.

    One episode per S-55 event. Episodes carry the frozen rulebook, the aligned
    release session, the dated transition path, the distinct entry_outcome and
    episode_outcome labels, gap/skip exposure and the not-evaluated list.
    Records the alignment cannot measure stay in `unmeasured` with the exact
    reason (state 'candidate'); the count partition is hard-checked.
    """
    episodes: list[dict] = []
    unmeasured: list[dict] = []
    canonical = list(dates or [])
    canonical_idx = {d: i for i, d in enumerate(canonical)}
    for e in events:
        sym = str(e.get("symbol") or "")
        cause = e.get("cause")
        catalyst = e.get("catalyst") or {}
        fd_raw = catalyst.get("filingDay")
        filing_day = None
        if fd_raw:
            try:
                filing_day = dt.date.fromisoformat(str(fd_raw)[:10])
            except ValueError:
                filing_day = None
        timing = catalyst.get("timing")
        series = data_by_sym.get(sym) or {}
        own_dates = list(series.get("dates") or [])
        release = None
        reason = None
        if cause == "non-earnings":
            reaction_session = str((e.get("reaction") or {}).get("session") or "")[:10]
            if not own_dates:
                reason = "no admitted price series for this symbol in this build"
            elif not reaction_session:
                reason = "the non-earnings record carries no measured surge session"
            else:
                hit = next((i for i, d in enumerate(own_dates) if d.isoformat() == reaction_session), None)
                if hit is None:
                    reason = "the measured surge session is not in the name's admitted candles"
                else:
                    release = {"index": hit, "alignment": "measured-surge-session", "timingKnown": False,
                               "note": ("no filing exists for a non-earnings surge; the measured "
                                        "price/volume surge session is the observation")}
        elif not own_dates:
            reason = "no admitted price series for this symbol in this build"
        else:
            release = ep_ft_release_index(own_dates, filing_day, timing)
            if release is None:
                if filing_day is None:
                    reason = "no filing day on the source record"
                elif str(timing or "") == "After":
                    reason = ("the release is after the last loaded session: an after-close release "
                              "cannot be measured on its own session and no later session is loaded yet")
                else:
                    reason = ("the name has no admitted session on or after the filing day in the "
                              "loaded window")
        if release is None:
            unmeasured.append({"eventId": e.get("eventId"), "symbol": sym, "cause": cause,
                               "filingDay": fd_raw, "timing": timing, "boardState": e.get("state"),
                               "state": "candidate", "reason": reason,
                               "entryOutcome": {"label": "not_evaluated", "reason": EP_FT_ENTRY_REASON},
                               "episodeOutcome": {"label": "candidate",
                                                  "labelText": EP_FT_LABELS["candidate"],
                                                  "observedTransitions": [], "lastTransitionSession": None,
                                                  "responseTiming": "not_evaluated"}})
            continue
        walk = ep_ft_walk(series, release["index"])
        if walk.get("status") != "ok":
            unmeasured.append({"eventId": e.get("eventId"), "symbol": sym, "cause": cause,
                               "filingDay": fd_raw, "timing": timing, "boardState": e.get("state"),
                               "state": "candidate", "reason": walk.get("reason"),
                               "entryOutcome": {"label": "not_evaluated", "reason": EP_FT_ENTRY_REASON},
                               "episodeOutcome": {"label": "candidate",
                                                  "labelText": EP_FT_LABELS["candidate"],
                                                  "observedTransitions": [], "lastTransitionSession": None,
                                                  "responseTiming": "not_evaluated"}})
            continue
        release_session = own_dates[release["index"]]
        last_session = dt.date.fromisoformat(walk["lastEvaluatedSession"])
        own_set = set(own_dates)
        untraded = [d.isoformat() for d in canonical
                    if release_session <= d <= last_session and d not in own_set]
        untraded_truncated = len(untraded) > 40
        canonical_i = canonical_idx.get(release_session)
        sessions_since = None if canonical_i is None else max(0, int(curr_idx) - canonical_i)
        not_evaluated = list(EP_FT_NOT_EVALUATED)
        if not release.get("timingKnown"):
            if cause == "non-earnings":
                not_evaluated.append("no filing release time exists for a non-earnings surge - "
                                     "same-day order cannot be established")
            else:
                not_evaluated.append("release timing unknown - same-day order cannot be established")
        if walk["responseTiming"] == "not_evaluated":
            not_evaluated.append("the previous close at the release session is missing - the "
                                 "response timing is not evaluated")
        if untraded:
            not_evaluated.append(f"the name did not trade {len(untraded)} session(s) inside the "
                                 "episode window; they are exposed, never bridged")
        if walk["skippedCandles"]:
            not_evaluated.append("sessions with unusable candle values were skipped, never bridged")
        observed = [step["kind"] for step in walk["path"] if step["kind"] != "first_response"]
        episodes.append({
            "eventId": e.get("eventId"),
            "symbol": sym,
            "name": e.get("name"),
            "cause": cause,
            "boardState": e.get("state"),
            "release": {
                "filingDay": fd_raw,
                "timing": timing,
                "timingKnown": bool(release.get("timingKnown")),
                "releaseSession": release_session.isoformat(),
                "alignment": release.get("alignment"),
                "note": release.get("note"),
                "boardReactionSession": (e.get("reaction") or {}).get("session"),
                "sessionsSinceRelease": sessions_since,
            },
            "levels": walk["levels"],
            "path": walk["path"],
            "state": walk["state"],
            "episodeOutcome": {
                "label": walk["state"],
                "labelText": EP_FT_LABELS.get(walk["state"], walk["state"]),
                "observedTransitions": observed,
                "lastTransitionSession": walk["path"][-1]["session"] if walk["path"] else None,
                "responseTiming": walk["responseTiming"],
            },
            "entryOutcome": {"label": "not_evaluated", "reason": EP_FT_ENTRY_REASON},
            "repeatedEpisode": None,  # filled by the second pass, never rewritten later
            "untradedSessions": len(untraded),
            "untradedDates": untraded[:40],
            "untradedTruncated": untraded_truncated,
            "skippedCandles": walk["skippedCandles"],
            "notEvaluated": not_evaluated,
        })

    # ---- repeated-episode pass: later episodes link back; earlier records never change
    ordered = []
    for i, ep in enumerate(episodes):
        ordered.append(((ep["release"]["releaseSession"] or ""), str(ep["symbol"]), i))
    last_by_symbol: dict[str, dict] = {}
    repeated_count = 0
    for key, sym, i in sorted(ordered):
        prior = last_by_symbol.get(sym)
        if prior is not None:
            episodes[i]["repeatedEpisode"] = {
                "priorEventId": prior["eventId"],
                "priorFilingDay": prior["release"]["filingDay"],
                "priorReleaseSession": prior["release"]["releaseSession"],
                "priorState": prior["state"],
            }
            repeated_count += 1
        last_by_symbol[sym] = episodes[i]

    states = {name: 0 for name in ("candidate", "first_response", "delayed_response",
                                   "follow_through", "pullback", "constructive_reset",
                                   "severe_failure")}
    for u in unmeasured:
        states["candidate"] += 1
    for ep in episodes:
        states[ep["state"]] += 1
    response_timing = {"immediate": 0, "delayed": 0, "not_yet": 0, "not_evaluated": 0}
    transitions_by_kind: dict[str, int] = {}
    unknown_timing = 0
    with_untraded = 0
    with_skipped = 0
    path_entries = 0
    paths_chronological = True
    chronological_violations: list[str] = []
    for ep in episodes:
        response_timing[ep["episodeOutcome"]["responseTiming"]] += 1
        if not ep["release"]["timingKnown"]:
            unknown_timing += 1
        if ep["untradedSessions"]:
            with_untraded += 1
        if ep["skippedCandles"]:
            with_skipped += 1
        steps = ep["path"]
        for step in steps:
            path_entries += 1
            transitions_by_kind[step["kind"]] = transitions_by_kind.get(step["kind"], 0) + 1
        if steps and steps[0]["kind"] != "first_response":
            paths_chronological = False
            chronological_violations.append(ep["eventId"])
            continue
        for prev_step, step in zip(steps, steps[1:]):
            if step["session"] < prev_step["session"]:
                paths_chronological = False
                chronological_violations.append(ep["eventId"])
                break
            # two observations may share one session (a structural transition plus the
            # delayed-response timing note) but the timing note is always recorded last
            if step["session"] == prev_step["session"] and prev_step["kind"] == "delayed_response":
                paths_chronological = False
                chronological_violations.append(ep["eventId"])
                break
    counts = {
        "records": len(events),
        "episodes": len(episodes),
        "unmeasured": len(unmeasured),
        "states": states,
        "entryOutcomes": {"not_evaluated": len(events)},
        "repeated": repeated_count,
        "firstEpisodes": len(events) - repeated_count,
        "unknownTiming": unknown_timing,
        "withUntradedSessions": with_untraded,
        "withSkippedCandles": with_skipped,
        "pathEntries": path_entries,
        "transitionsByKind": transitions_by_kind,
        "responseTiming": response_timing,
    }
    # hard checks: a broken partition refuses to ship
    if counts["episodes"] + counts["unmeasured"] != counts["records"]:
        raise SystemExit("[epFT] episode/unmeasured partition broken - refusing to ship")
    if sum(counts["states"].values()) != counts["records"]:
        raise SystemExit("[epFT] state partition broken - refusing to ship")
    if sum(counts["entryOutcomes"].values()) != counts["records"]:
        raise SystemExit("[epFT] entry partition broken - refusing to ship")
    if sum(counts["responseTiming"].values()) != counts["episodes"]:
        raise SystemExit("[epFT] response-timing partition broken - refusing to ship")
    if counts["repeated"] + counts["firstEpisodes"] != counts["records"]:
        raise SystemExit("[epFT] repeated-episode partition broken - refusing to ship")
    if not paths_chronological:
        raise SystemExit("[epFT] a transition path is not chronological - refusing to ship: "
                         + ", ".join(chronological_violations[:3]))
    labels_ok = all(r.get("entryOutcome", {}).get("label") == "not_evaluated"
                    and r.get("episodeOutcome", {}).get("label") == r.get("state")
                    for r in episodes)
    labels_ok = labels_ok and all(u.get("entryOutcome", {}).get("label") == "not_evaluated"
                                  and u.get("episodeOutcome", {}).get("label") == "candidate"
                                  for u in unmeasured)
    if not labels_ok:
        raise SystemExit("[epFT] a record is missing its explicit entry/episode labels - refusing to ship")
    entry_labels = {"not_evaluated"}
    episode_labels = set(states)
    labels_distinct = not (entry_labels & episode_labels)
    if not labels_distinct:
        raise SystemExit("[epFT] entry/episode label spaces collide - refusing to ship")
    return {
        "status": "ok",
        "reason": None,
        "rulesVersion": EP_FT_RULES_VERSION,
        "session": session_day.isoformat(),
        "rules": ep_ft_rulebook(),
        "episodes": episodes,
        "unmeasured": unmeasured,
        "counts": counts,
        "checks": {
            "countPartition": True,
            "entryEpisodeLabelsDistinct": True,
            "pathsChronological": True,
        },
    }


def _fz_ema_last(values: list, n: int) -> float | None:
    """Standard EMA, alpha = 2/(n+1), seeded with the first close (the G63 convention)."""
    vals = [v for v in values if isinstance(v, (int, float))]
    if len(vals) < n:
        return None
    k = 2.0 / (n + 1.0)
    e = float(vals[0])
    for v in vals[1:]:
        e = float(v) * k + e * (1.0 - k)
    return e


def fz_vcp(highs: list, lows: list, adr20) -> dict:
    """K2 · the VCP rule: three 10-bar windows; r1 > r2 > r3, r3 <= 3 × adr20, low defended."""
    bars = FZ_RULES["vcpWindows"] * FZ_RULES["vcpWindowBars"]
    n = min(len(highs), len(lows))
    out = {"vcp": False, "r1": None, "r2": None, "r3": None, "lowHeld": None, "why": ""}
    if n < bars:
        out["why"] = f"VCP needs {bars} bars — this row carries {n}"
        return out
    wins = []
    for k in range(FZ_RULES["vcpWindows"]):
        lo_i = n - bars + k * FZ_RULES["vcpWindowBars"]
        hi_i = lo_i + FZ_RULES["vcpWindowBars"]
        hh = [h for h in highs[lo_i:hi_i] if isinstance(h, (int, float))]
        ll = [l for l in lows[lo_i:hi_i] if isinstance(l, (int, float))]
        if not hh or not ll:
            out["why"] = "VCP: a window carries no high/low"
            return out
        hi, lo = max(hh), min(ll)
        wins.append((hi, lo, ((hi - lo) / hi * 100.0) if hi > 0 else None))
    w1, w2, w3 = wins
    out["r1"], out["r2"], out["r3"] = (round(w1[2]) if w1[2] is not None else None,
                                       round(w2[2]) if w2[2] is not None else None,
                                       round(w3[2]) if w3[2] is not None else None)
    out["lowHeld"] = bool(w3[1] >= w2[1])
    a = adr20 if isinstance(adr20, (int, float)) else None
    out["vcp"] = bool(w1[2] is not None and w2[2] is not None and w3[2] is not None
                      and w1[2] > w2[2] > w3[2] and a is not None and a > 0
                      and w3[2] <= FZ_RULES["vcpR3MaxAdr"] * a and out["lowHeld"])
    out["why"] = (f"VCP: ranges {round(w1[2])}% → {round(w2[2])}% → {round(w3[2])}%, low held at ₹{w3[1]:.2f}"
                  if out["vcp"] else
                  f"VCP: no — ranges {out['r1']}% → {out['r2']}% → {out['r3']}%" + ("" if out["lowHeld"] else ", low not held"))
    return out


def fz_ipo_classify(I: dict) -> dict:
    """K1.2: ONE classifier for the seven Kedia base types + the V-recovery flag.

    Mirror of ui/js/card.js fzIpoClassify — same rules, same order, same numbers.
    `I`: {listedSessions, highs, lows, closes, rmvR (optional, aligned), adr20,
          px, leftHigh, leftHighIdx, baseLow, baseLowIdx, baseStartIdx, depth?,
          duration?} — depth/duration override the measurement when the caller
    already measured them on a longer series (the builder does).
    """
    C = FZ_RULES["ipo"]
    highs = list(I.get("highs") or [])
    lows = list(I.get("lows") or [])
    closes = list(I.get("closes") or [])
    n = min(len(highs), len(lows), len(closes))
    out = {"type": "none", "admitted": False, "depth": None, "duration": None, "vRecovery": False,
           "pivot": None, "pivotKind": None, "pivotStop": None, "stopPct": None, "act": None,
           "why": "", "caption": ""}
    if n < 3:
        out["why"] = "too few bars to measure a base"
        return out
    left_high_idx = I.get("leftHighIdx")
    left_high = I.get("leftHigh")
    if not isinstance(left_high, (int, float)) or left_high <= 0 or left_high_idx is None:
        out["why"] = "no left-side high in the measured window"
        return out
    base_start_idx = I.get("baseStartIdx")
    if base_start_idx is None:
        base_start_idx = left_high_idx + 1
    base_low_idx = I.get("baseLowIdx")
    if base_low_idx is None:
        base_low_idx = base_start_idx
        for i in range(base_start_idx, n):
            if lows[i] is not None and (lows[base_low_idx] is None or lows[i] < lows[base_low_idx]):
                base_low_idx = i
    base_low = I.get("baseLow")
    if not isinstance(base_low, (int, float)):
        base_low = lows[base_low_idx]
    if not isinstance(base_low, (int, float)):
        out["why"] = "no base low in the measured window"
        return out
    depth = (left_high - base_low) / left_high * 100.0
    duration = (n - 1) - base_start_idx
    if isinstance(I.get("depth"), (int, float)):
        depth = float(I["depth"])
    if isinstance(I.get("duration"), (int, float)):
        duration = int(I["duration"])
    out["depth"] = round(depth, 1)
    out["duration"] = duration
    ls = I.get("listedSessions") if isinstance(I.get("listedSessions"), (int, float)) else None

    # V-recovery flag (hard WATCH, never ACT): depth >= 25% and price rose from the
    # base low to within 3% of the left-side high in <= 5 sessions (measured on closes).
    if depth >= C["vRecoveryDepthMin"]:
        target = left_high * (1 - C["vRecoveryWithinPct"] / 100.0)
        for i in range(base_low_idx, min(n, base_low_idx + C["vRecoverySessionsMax"] + 1)):
            if isinstance(closes[i], (int, float)) and closes[i] >= target:
                out["vRecovery"] = True
                break

    def _rng(i):
        if isinstance(highs[i], (int, float)) and isinstance(lows[i], (int, float)) and highs[i] > 0:
            return highs[i] - lows[i]
        return None

    def _inside(i):
        return (i >= 1 and isinstance(highs[i], (int, float)) and isinstance(lows[i], (int, float))
                and isinstance(highs[i - 1], (int, float)) and isinstance(lows[i - 1], (int, float))
                and highs[i] <= highs[i - 1] and lows[i] >= lows[i - 1])

    def _up(i):
        return (i >= 1 and isinstance(closes[i], (int, float)) and isinstance(closes[i - 1], (int, float))
                and closes[i] > closes[i - 1])

    rmvR = I.get("rmvR") if isinstance(I.get("rmvR"), list) else None
    tight = None
    run, run_start = 0, -1
    for i in range(base_start_idx, n):
        tight_bar = bool((rmvR and i < len(rmvR) and isinstance(rmvR[i], (int, float)) and rmvR[i] <= C["tightAreaRmvMax"])
                         or _inside(i))
        if tight_bar:
            if run == 0:
                run_start = i
            run += 1
        else:
            run, run_start = 0, -1
        if run >= C["tightAreaBars"] and tight is None:
            hi = max(highs[run_start:i + 1])
            lo = min(lows[run_start:i + 1])
            tight = {"hi": hi, "lo": lo, "start": run_start, "end": i, "kind": "tight area"}
    if tight is None:
        for i in range(n - 1, base_start_idx - 1, -1):
            if _inside(i):
                tight = {"hi": highs[i], "lo": lows[i], "start": i, "end": i, "kind": "inside bar"}
                break

    typ, caption = "none", ""
    if ls is not None and ls <= C["jCurveListedMax"]:
        contracting, any_inside = True, False
        for i in range(max(1, n - C["jCurveContractBars"]), n):
            a, b = _rng(i - 1), _rng(i)
            if a is None or b is None or not (b < a):
                contracting = False
                break
        for i in range(max(1, n - 7), n):
            if _inside(i):
                any_inside = True
        if contracting and any_inside:
            typ = "J-curve"
            caption = "J-curve: tightening right after listing — pivot = inside-bar high"
    if typ == "none" and ls is not None:
        first = min(7, n)
        ups, first_up, last_up = 0, None, None
        for i in range(1, first):
            if _up(i):
                ups += 1
                if first_up is None:
                    first_up = i
                last_up = i
        if ups >= C["flagUpDays"] and last_up is not None:
            move_lo = min([lows[i] for i in range(max(0, first_up - 1), last_up + 1) if isinstance(lows[i], (int, float))] or [float("nan")])
            move_hi = max([highs[i] for i in range(max(0, first_up - 1), last_up + 1) if isinstance(highs[i], (int, float))] or [float("nan")])
            move = move_hi - move_lo if (move_lo == move_lo and move_hi == move_hi) else 0
            flag_bars = n - 1 - last_up
            flag_lows = [lows[i] for i in range(last_up + 1, n) if isinstance(lows[i], (int, float))]
            flag_lo = min(flag_lows) if flag_lows else None
            if move > 0 and C["flagBarsMin"] <= flag_bars <= C["flagBarsMax"] and flag_lo is not None \
                    and (move_hi - flag_lo) / move * 100.0 <= (100 - C["flagHoldPct"]):
                typ = "IPO flag"
                caption = "IPO flag after the listing run"
    vcp_now = fz_vcp(highs, lows, I.get("adr20"))["vcp"]
    if typ == "none":
        if depth > C["deepDepthHi"]:
            typ, caption = "Bottom carving", "Too deep for an IPO base — watch for an EP instead"
        elif C["shallowDepthLo"] <= depth <= C["shallowDepthHi"] and duration <= C["shallowNarrowDurationMax"]:
            typ, caption = "Shallow & narrow", "Shallow & narrow — historically the most explosive type"
        elif depth < C["shallowDepthHi"] and C["shallowWideDurationMin"] <= duration <= C["shallowWideDurationMax"] and vcp_now:
            typ, caption = "Shallow & wide", "Shallow & wide with contraction — the ideal type"
        elif C["deepDepthLo"] <= depth <= C["deepDepthHi"] and C["deepNarrowDurationMin"] <= duration <= C["deepNarrowDurationMax"]:
            typ, caption = "Deep & narrow", "Deep & narrow — needs clear contraction before entry"
        elif C["deepDepthLo"] <= depth <= C["deepDepthHi"] and duration > C["deepWideDurationMin"] and vcp_now:
            typ, caption = "Deep & wide", "Deep & wide with contraction"
    out["type"] = typ
    out["caption"] = caption
    out["admitted"] = typ in ("J-curve", "IPO flag", "Shallow & narrow", "Shallow & wide", "Deep & narrow", "Deep & wide")

    pivot = pivot_kind = pivot_stop = None
    if tight is not None:
        pivot, pivot_stop = tight["hi"], tight["lo"]
        pivot_kind = "tight area (" + ("inside bar" if tight["kind"] == "inside bar" else "low cheat") + ")"
    if pivot is None and typ in ("J-curve", "IPO flag"):
        for i in range(max(1, n - 10), n):
            if _inside(i):
                pivot, pivot_stop, pivot_kind = highs[i], lows[i], "first inside bar"
                break
    if pivot is None:
        pivot, pivot_stop, pivot_kind = left_high, base_low, "left-side high"
    out["pivot"] = round(float(pivot), 2)
    out["pivotKind"] = pivot_kind
    out["pivotStop"] = round(float(pivot_stop), 2)
    stop_pct = ((pivot - pivot_stop) / pivot * 100.0) if pivot > 0 else None
    out["stopPct"] = round(stop_pct, 1) if stop_pct is not None else None
    if out["vRecovery"]:
        out["act"] = "WATCH"
        out["why"] = "V-shaped return from a deep base — high failure rate; wait for a tight area"
    elif stop_pct is None:
        out["act"] = "WATCH"
        out["why"] = "no measurable stop on this pivot"
    elif stop_pct <= C["stopActMaxPct"]:
        out["act"] = "ACT"
        out["why"] = f"stop {stop_pct:.1f}% — inside the {C['stopActMaxPct']}% IPO limit"
    else:
        out["act"] = "WATCH"
        out["why"] = f"stop {stop_pct:.1f}% — wait for a tighter area"
    if not out["admitted"] and not out["why"]:
        out["why"] = f"not admitted: {typ} — {caption}"
    return out


def fz_ipo_base(listed_day, s: dict, dates: list, curr_idx: int, adr20, px, rmv_smooth: list | None) -> dict | None:
    """K1.2 base measurement on OUR candles, from the listing session to tonight.

    base start = the first bar after the listing-period high (the left-side high)
    that begins a pullback (its close below the prior close); depth = (leftHigh −
    baseLow)/leftHigh × 100; duration = sessions from base start to today.
    Returns None (measured False) when the listing session is outside the loaded
    window — a floor count is not a measurement.
    """
    if not listed_day or not dates:
        return None
    li = None
    for i, d in enumerate(dates):
        if d == listed_day:
            li = i
            break
    if li is None:
        return None
    highs, lows, closes = s.get("highs") or [], s.get("lows") or [], s.get("closes") or []
    opens, volumes = s.get("opens") or [], s.get("volumes") or []
    if curr_idx >= len(closes) or li >= curr_idx:
        return None
    hh = highs[li:curr_idx + 1]
    ll = lows[li:curr_idx + 1]
    cc = closes[li:curr_idx + 1]
    n = len(cc)
    if n < 3:
        return None
    left_high = max(hh)
    left_high_idx = hh.index(left_high)
    base_start = left_high_idx + 1
    for i in range(left_high_idx + 1, n):
        if i >= 1 and isinstance(cc[i], (int, float)) and isinstance(cc[i - 1], (int, float)) and cc[i] < cc[i - 1]:
            base_start = i
            break
    base_low = min(ll[base_start:])
    base_low_idx = base_start + ll[base_start:].index(base_low)
    depth = (left_high - base_low) / left_high * 100.0
    duration = (n - 1) - base_start
    ipo_high, ipo_low = hh[0], ll[0]
    later_closes = [c for c in cc[1:] if isinstance(c, (int, float))]
    deepest = min(later_closes) if later_closes else cc[0]
    rng = (ipo_high - ipo_low) if ipo_high > ipo_low else 0.0
    retrace = ((ipo_high - deepest) / rng * 100.0) if rng > 0 else 0.0
    half_line = ipo_low + 0.5 * rng
    avwap = None
    if opens and volumes and len(opens) >= len(closes) and len(volumes) >= len(closes):
        num = den = 0.0
        for i in range(li, curr_idx + 1):
            v = volumes[i] if isinstance(volumes[i], (int, float)) else 0
            tp = (highs[i] + lows[i] + closes[i]) / 3.0
            num += tp * v
            den += v
        avwap = (num / den) if den > 0 else None
    rmv_tail = None
    if rmv_smooth:
        rmv_tail = rmv_smooth[li:curr_idx + 1]
        if len(rmv_tail) < n:
            rmv_tail = [None] * (n - len(rmv_tail)) + rmv_tail
    cls = fz_ipo_classify({
        "listedSessions": n - 1, "highs": hh, "lows": ll, "closes": cc, "rmvR": rmv_tail,
        "adr20": adr20, "px": px, "leftHigh": left_high, "leftHighIdx": left_high_idx,
        "baseLow": base_low, "baseLowIdx": base_low_idx, "baseStartIdx": base_start,
    })
    out = dict(cls)
    out.update({
        "measured": True,
        "leftHigh": round(float(left_high), 2),
        "leftHighIdx": left_high_idx,
        "baseLow": round(float(base_low), 2),
        "baseLowIdx": base_low_idx,
        "baseStartIdx": base_start,
        "baseStartAfterListing": base_start - 0,
        "depth": round(depth, 1),
        "duration": duration,
        "ipoDayHigh": round(float(ipo_high), 2),
        "ipoDayLow": round(float(ipo_low), 2),
        "retracePct": round(retrace, 1),
        "halfLine": round(float(half_line), 2),
        "listedAvwap": round(avwap, 2) if avwap else None,
        "listedSessions": n - 1,
    })
    return out


def fz_entry_state(px, pivot, adr20, rvol20, regime, family, listed_sessions, setup_age) -> str | None:
    """The §2.5 entry state, mirrored from ui/js/levels.js (standard risk profile).

    Bands: BASE_BANDS for a base, IPO_EP_BANDS while listed <= 90 sessions or on
    an EP day 1–3. entryShift = 0.5 for a volume thrust + 0.5 in BULL − 0.5 in BEAR.
    """
    if not all(isinstance(v, (int, float)) for v in (px, pivot, adr20)) or pivot <= 0 or adr20 <= 0:
        return None
    wide = (isinstance(listed_sessions, (int, float)) and listed_sessions <= 90) or \
           (family == "EP" and isinstance(setup_age, (int, float)) and 1 <= setup_age <= 3)
    bands = {"at": 1.0, "extended": 2.5, "chase": 4.0} if wide else {"at": 0.5, "extended": 1.5, "chase": 3.0}
    shift = (0.5 if (isinstance(rvol20, (int, float)) and rvol20 >= 3) else 0.0) \
        + (0.5 if regime == "BULL" else 0.0) - (0.5 if regime == "BEAR" else 0.0)
    past = ((px - pivot) / pivot * 100.0) / adr20
    # F1: the same fixed −0.5 cutoff as ui/js/levels.js. Not the regime-shifted band.
    if past < -0.5:
        return "below"
    if past <= bands["at"] + shift:
        return "at"
    if past <= bands["extended"] + shift:
        return "extended"
    if past <= bands["chase"] + shift:
        return "chase"
    return "wait"


def fz_status(r: dict, cohort: str | None, regime: str | None) -> dict:
    """K2 · the ladder, first match wins — mirror of ui/js/card.js fzStatus."""
    C = FZ_RULES
    highs = list(r.get("_highs") or [])
    lows = list(r.get("_lows") or [])
    closes = list(r.get("_closes") or [])
    n = min(len(closes), len(highs), len(lows))
    px = r.get("px") if isinstance(r.get("px"), (int, float)) else (closes[-1] if n else None)
    adr20 = r.get("adr20") if isinstance(r.get("adr20"), (int, float)) else None
    pivot = r.get("planPivot") if isinstance(r.get("planPivot"), (int, float)) else None
    stop = r.get("planStop") if isinstance(r.get("planStop"), (int, float)) else None
    entry_state = r.get("_entryState")
    # A close through the trigger with nothing un-crossed above it is not a
    # breakout to buy. Same reading as ui/js/card.js fzBuyLevel.
    if pivot is not None and isinstance(px, (int, float)) and px > pivot:
        ep = r.get("epEvent") or {}
        ipo = r.get("ipoBase") or {}
        last_high = highs[-1] if (n and isinstance(highs[-1], (int, float))) else None
        refs = [x for x in (ep.get("postBaseHigh"), ipo.get("ipoDayHigh"), last_high) if isinstance(x, (int, float)) and x > px]
        rearm = f" Re-arm is above ₹{max(refs):.2f}." if refs else " Nothing un-crossed sits above the close."
        return {"status": "Extended — wait", "tone": "caution",
                "why": "The close is already through the trigger." + rearm}
    # 1 · Breakout today
    if pivot is not None and n >= 2 and isinstance(px, (int, float)) and px > pivot \
            and isinstance(closes[-2], (int, float)) and closes[-2] <= pivot:
        return {"status": "Breakout today", "tone": "positive",
                "why": f"close ₹{px:.2f} above the pivot ₹{pivot:.2f} after yesterday's ₹{closes[-2]:.2f}"}
    # 2 · Trigger tomorrow
    if pivot is not None and isinstance(px, (int, float)) and adr20 and adr20 > 0:
        past = ((px - pivot) / pivot * 100.0) / adr20
        if C["triggerTomorrowAdr"][0] <= past <= C["triggerTomorrowAdr"][1]:
            return {"status": "Trigger tomorrow", "tone": "accent",
                    "why": f"{abs(past):.2f} ADR below the trigger ₹{pivot:.2f} — within half a normal day"}
    # 3 · VCP
    v = fz_vcp(highs, lows, adr20)
    if v["vcp"]:
        return {"status": "VCP", "tone": "accent", "why": v["why"]}
    # 4 · Tightening
    rmvR = r.get("rmv") if isinstance(r.get("rmv"), (int, float)) else None
    rmvS = r.get("rmvS") if isinstance(r.get("rmvS"), list) else None
    falling = 0
    if rmvS:
        tail = [x for x in rmvS if isinstance(x, (int, float))][-4:]
        for i in range(1, len(tail)):
            falling = falling + 1 if tail[i] < tail[i - 1] else 0
    if rmvR is not None and rmvR <= C["tightenRmvMax"] and falling >= C["tightenFallSessions"]:
        return {"status": "Tightening", "tone": "accent",
                "why": f"RMV {int(rmvR)} today and the 5-bar average has fallen {falling} sessions"}
    # 5 · Coiling
    ema20 = _fz_ema_last(closes, 20)
    if r.get("sqzOn") is True and ema20 is not None and isinstance(px, (int, float)) and px > ema20:
        return {"status": "Coiling", "tone": "caution",
                "why": f"squeeze on, price ₹{px:.2f} above the 20 EMA ₹{ema20:.2f}"}
    # 6 · Potential delayed EP
    ep = r.get("epEvent")
    if cohort == "Delayed EP" and ep:
        refs = [x for x in (ep.get("edHigh"), ep.get("postBaseHigh")) if isinstance(x, (int, float))]
        if refs and isinstance(px, (int, float)):
            ref = max(refs)
            dist = (px - ref) / ref * 100.0
            if C["epNearPct"][0] <= dist <= C["epNearPct"][1]:
                return {"status": "Potential delayed EP", "tone": "accent",
                        "why": f"price {dist:+.1f}% from the post-EP reference ₹{ref:.2f} (earnings-day high ₹{ep.get('edHigh'):.2f})"}
    # 7 · Potential IPO base breakout
    b = r.get("ipoBase")
    if cohort == "Young IPO" and b and b.get("measured"):
        ipo = b
        if ipo.get("admitted") and ipo.get("pivot") is not None and not ipo.get("vRecovery"):
            dist_adr = ((ipo["pivot"] - px) / ipo["pivot"] * 100.0) / adr20 if (adr20 and adr20 > 0 and isinstance(px, (int, float))) else None
            if dist_adr is not None and -1e-9 <= dist_adr <= C["ipoNearAdr"]:
                return {"status": "Potential IPO base breakout", "tone": "accent",
                        "why": f"{ipo['type']}, {ipo['depth']}% deep, {ipo['duration']} sessions · pivot: {ipo['pivotKind']} ₹{ipo['pivot']:.2f}"}
    # 8 · Pulling back (orderly)
    if n >= 4 and ema20 is not None:
        down, wide, below = 0, False, False
        for k in range(1, 4):
            i = n - k
            if isinstance(closes[i], (int, float)) and isinstance(closes[i - 1], (int, float)) and closes[i] < closes[i - 1]:
                down += 1
            else:
                break
            rv = rmvS[i] if (rmvS and i < len(rmvS) and isinstance(rmvS[i], (int, float))) else rmvR
            if isinstance(rv, (int, float)) and rv > C["pullbackRmvMax"]:
                wide = True
            if isinstance(closes[i], (int, float)) and closes[i] < ema20:
                below = True
        if down >= C["pullbackDownCloses"] and not wide and not below:
            return {"status": "Pulling back (orderly)", "tone": "ink-2",
                    "why": f"{down} down closes, none wider than RMV {C['pullbackRmvMax']}, none below the 20 EMA ₹{ema20:.2f}"}
    # 9 · Extended — wait
    if entry_state == "chase":
        return {"status": "Extended — wait", "tone": "caution", "why": "past the chase band"}
    # 10 · Failed — drops tomorrow
    if stop is not None and isinstance(px, (int, float)) and px < stop:
        return {"status": "Failed — drops tomorrow", "tone": "negative",
                "why": f"close ₹{px:.2f} below the plan stop ₹{stop:.2f}"}
    return {"status": "Watching", "tone": "ink-2", "why": "no rule of the ladder fires tonight"}


def fz_leader(r: dict) -> bool:
    """The Leaders tag (§7 rule), mirrored from ui/js/card.js isLeader — every
    input must be present and the row must clear all five readings."""
    if r.get("above50") is not True:
        return False
    if r.get("maAlign") != "50>150>200":
        return False
    lo, hi, adtv = r.get("dist52Lo"), r.get("dist52Hi"), r.get("adtvCr")
    if not all(isinstance(v, (int, float)) for v in (lo, hi, adtv)):
        return False
    return lo >= 70 and hi >= -5 and adtv >= FZ_RULES["minAdtvCr"]


def fz_cohort_of(r: dict, regime: str | None) -> str | None:
    """K1 · the three cohorts, one membership per name (EP → RS leader → IPO)."""
    ep = r.get("epEvent")
    if ep:
        age = ep.get("sessionsSince")
        if isinstance(age, (int, float)) and FZ_RULES["epMinSessions"] <= age <= FZ_RULES["epMaxSessions"] \
                and ep.get("edLowHeld") is True and ep_quality_verified(ep):
            gap_ok = isinstance(ep.get("gapPct"), (int, float)) and ep["gapPct"] >= FZ_RULES["epGapMinPct"]
            day_ok = isinstance(ep.get("firstDayPct"), (int, float)) and ep["firstDayPct"] >= FZ_RULES["epFirstDayMinPct"]
            if gap_ok or day_ok:
                return "Delayed EP"
    rs = r.get("rs63Pctile")
    fam = r.get("planFamily")
    if fz_leader(r) and isinstance(rs, (int, float)) and rs >= FZ_RULES["rsPctileMin"] and fam:
        if fam in FZ_RULES["leaderFamilies"]:
            return "RS leader"
        if fam in FZ_RULES["barredInWeakTape"] and regime == "BULL":
            return "RS leader"
    b = r.get("ipoBase")
    if r.get("ipo") is True and r.get("listed") and b and b.get("measured"):
        ls = r.get("listedSessions")
        px, adr = r.get("px"), r.get("adr20")
        if isinstance(ls, (int, float)) and ls <= FZ_RULES["ipoMaxListedSessions"] \
                and b.get("depth") is not None and b["depth"] <= FZ_RULES["ipoMaxDepthPct"] \
                and b.get("baseStartAfterListing") is not None \
                and b["baseStartAfterListing"] <= FZ_RULES["ipoBaseStartSessions"] \
                and b.get("retracePct") is not None and b["retracePct"] <= FZ_RULES["ipoDayRetraceMaxPct"]:
            if b.get("pivot") is not None and isinstance(px, (int, float)) and isinstance(adr, (int, float)) and adr > 0:
                if (px - b["pivot"]) / b["pivot"] * 100.0 / adr > FZ_RULES["ipoMaxPivotAdr"]:
                    return None
            return "Young IPO"
    return None


def fz_common_gates(r: dict) -> tuple[bool, str]:
    """The common gates every cohort shares (K1)."""
    adtv = r.get("adtvCr")
    if not isinstance(adtv, (int, float)) or adtv < FZ_RULES["minAdtvCr"]:
        return False, f"ADTV {'—' if not isinstance(adtv, (int, float)) else f'₹{adtv:.1f}Cr'} under the ₹{FZ_RULES['minAdtvCr']}Cr gate"
    if r.get("isT2T") is True:
        return False, "T2T (trade-to-trade) — cannot exit intraday"
    if r.get("circuit") == "UC_RISK":
        return False, "locked circuit — the day's volume is not comparable"
    pivot, stop = r.get("planPivot"), r.get("planStop")
    if not isinstance(pivot, (int, float)) or not isinstance(stop, (int, float)) or not (stop < pivot):
        return False, "no plan (no pivot/stop in this row)"
    if r.get("_stopBand") == "refuse":
        return False, "plan refused by the stop bands"
    if r.get("_stopBand") == "wide":
        return False, "stop is wider than a normal day — too wide for the five-name zone"
    if r.get("_entryState") == "wait":
        return False, "price is past the chase band — entry state wait"
    return True, ""


FZ_STATUS_ORDER = ["Breakout today", "Trigger tomorrow", "VCP", "Tightening", "Coiling",
                   "Potential delayed EP", "Potential IPO base breakout", "Pulling back (orderly)",
                   "Extended — wait", "Failed — drops tomorrow"]


def fz_explain_empty_cohorts(rows: list[dict], regime: str | None, zone: dict) -> None:
    """Why RS leader and Young IPO put nobody in tonight's capped zone.

    Prints the top 5 candidates of each cohort and the first rule that kept
    them out. A cohort that did place names is named, not re-explained.
    """
    placed = {m.get("cohort") for m in (zone.get("names") or [])}
    for cohort, label in (("RS leader", "RS leader"), ("Young IPO", "Young IPO")):
        if cohort in placed:
            print(f"[fz] {label}: present in the zone")
            continue
        misses: list[tuple] = []
        for r in rows:
            if r.get("etf"):
                continue
            rs = r.get("rs63Pctile") if isinstance(r.get("rs63Pctile"), (int, float)) else -1
            if cohort == "RS leader":
                why = _fz_rs_miss(r, regime)
            else:
                why = _fz_ipo_miss(r)
            if why == "":
                continue
            if why is None:
                ok, gate = fz_common_gates(r)
                why = None if ok else gate
            if why is None:
                why = "passed the cohort rules but did not make the regime cap"
            misses.append((rs, str(r.get("s")), why))
        misses.sort(key=lambda t: -t[0])
        print(f"[fz] {label}: 0 names in the zone. Top candidates and the rule that excluded each:")
        if not misses:
            print(f"[fz]   {label}: no candidate reached a failing rule (no rows to score)")
            continue
        for rs, sym, why in misses[:5]:
            print(f"[fz]   {sym} rs={rs if rs >= 0 else '—'} — {why}")


def _fz_rs_miss(r: dict, regime: str | None) -> str | None:
    """None when the name IS an RS leader. Otherwise the first failed rule."""
    if r.get("above50") is not True:
        return "Leaders tag: not above the 50DMA" if r.get("above50") is False else "Leaders tag: no 50DMA reading"
    if r.get("maAlign") != "50>150>200":
        return f"Leaders tag: MA alignment is {r.get('maAlign') or 'missing'} (needs 50>150>200)"
    lo, hi, adtv = r.get("dist52Lo"), r.get("dist52Hi"), r.get("adtvCr")
    if not isinstance(hi, (int, float)):
        return "Leaders tag: no 52-week high distance"
    if hi < -5:
        return f"Leaders tag: {abs(hi):.1f}% below the 52-week high (needs within 5%)"
    if not isinstance(lo, (int, float)):
        return "Leaders tag: no 52-week low distance"
    if lo < 70:
        return f"Leaders tag: only {lo:.1f}% above the 52-week low (needs 70%)"
    if not isinstance(adtv, (int, float)) or adtv < FZ_RULES["minAdtvCr"]:
        return f"Leaders tag: ADTV under ₹{FZ_RULES['minAdtvCr']}Cr"
    rs = r.get("rs63Pctile")
    if not isinstance(rs, (int, float)) or rs < FZ_RULES["rsPctileMin"]:
        return f"RS {rs} is under {FZ_RULES['rsPctileMin']}"
    fam = r.get("planFamily")
    if not fam:
        return "no plan family"
    if fam in FZ_RULES["leaderFamilies"]:
        return None
    if fam in FZ_RULES["barredInWeakTape"]:
        return f"{fam} is barred in {regime or 'this tape'} (allowed only in BULL)"
    return f"plan family {fam} is not an RS-leader family"


def _fz_ipo_miss(r: dict) -> str | None:
    """None when the name IS a Young IPO. Otherwise the first failed rule, or a
    skip marker when the row is not an IPO candidate at all."""
    if r.get("ipo") is not True:
        return ""
    if not r.get("listed"):
        return "IPO flag set but the listing date is missing"
    b = r.get("ipoBase")
    if not b or not b.get("measured"):
        return "no measured IPO base"
    ls = r.get("listedSessions")
    if not isinstance(ls, (int, float)) or ls > FZ_RULES["ipoMaxListedSessions"]:
        return f"listed {ls} sessions (cap {FZ_RULES['ipoMaxListedSessions']})"
    if b.get("depth") is None or b.get("depth") > FZ_RULES["ipoMaxDepthPct"]:
        return f"base depth {b.get('depth')}% is over the {FZ_RULES['ipoMaxDepthPct']}% cap"
    if b.get("baseStartAfterListing") is None or b.get("baseStartAfterListing") > FZ_RULES["ipoBaseStartSessions"]:
        return f"base started {b.get('baseStartAfterListing')} sessions after listing (cap {FZ_RULES['ipoBaseStartSessions']})"
    if b.get("retracePct") is None or b.get("retracePct") > FZ_RULES["ipoDayRetraceMaxPct"]:
        return f"IPO-day retrace {b.get('retracePct')}% is over {FZ_RULES['ipoDayRetraceMaxPct']}%"
    px, adr = r.get("px"), r.get("adr20")
    if b.get("pivot") is not None and isinstance(px, (int, float)) and isinstance(adr, (int, float)) and adr > 0:
        ext = (px - b["pivot"]) / b["pivot"] * 100.0 / adr
        if ext > FZ_RULES["ipoMaxPivotAdr"]:
            return f"price is {ext:.1f} ADR past the IPO pivot (cap {FZ_RULES['ipoMaxPivotAdr']})"
    return None


def fz_zone(rows: list[dict], regime: str | None) -> dict:
    """K4 · rank and cap: cohort verdict → status priority → RS → EP modifiers →
    quality/tightness. Cut at the regime cap (BULL 8 / CHOP 5 / BEAR 3).

    Mirror of ui/js/card.js fzSelect (2026-09-23): the sort keys, their order and
    the modifier score are the UI's, item for item. Two deliberate readings:
      · `fzEdgeVerdict` — the UI prefers DATA.edge[family][regime].policy when it
        exists; the payload carries no `edge` table (2026-09-22), so both sides
        use the doc's fallback order {Delayed EP: 3, RS leader: 2, Young IPO: 1}.
      · `fzModifierScore` — adr20 in [3,5] +1, reactionRvol in [2,5] +1,
        deliveryPct >= 35 +1. The payload's epEvent carries no deliveryPct today,
        so that term is +0 on both sides; it is mirrored anyway so the two cannot
        drift if the feed ever carries one.
    """
    cap = FZ_RULES["cap"].get(regime or "CHOP", FZ_RULES["cap"]["CHOP"])
    members = []
    outside = 0
    for r in rows:
        if r.get("etf"):
            continue
        cohort = fz_cohort_of(r, regime)
        if not cohort:
            outside += 1
            continue
        ok, _why = fz_common_gates(r)
        if not ok:
            outside += 1
            continue
        st = fz_status(r, cohort, regime)
        _ep = r.get("epEvent") or {}
        _rv = _ep.get("reactionRvol")
        _dv = _ep.get("deliveryPct")
        members.append({"sym": r["s"], "cohort": cohort, "status": st["status"], "tone": st["tone"],
                        "why": st["why"], "rs": r.get("rs63Pctile"), "rmv": r.get("rmv"),
                        "q": r.get("qScore"),
                        "mods": (1 if isinstance(r.get("adr20"), (int, float)) and 3 <= r["adr20"] <= 5 else 0)
                                + (1 if isinstance(_rv, (int, float)) and 2 <= _rv <= 5 else 0)
                                + (1 if isinstance(_dv, (int, float)) and _dv >= 35 else 0),
                        "pivot": r.get("planPivot"), "stop": r.get("planStop"), "target": r.get("planTarget")})
    fallback = {"Delayed EP": 3, "RS leader": 2, "Young IPO": 1}
    members.sort(key=lambda m: (-fallback.get(m["cohort"], 0),
                                FZ_STATUS_ORDER.index(m["status"]) if m["status"] in FZ_STATUS_ORDER else 99,
                                -(m["rs"] if isinstance(m["rs"], (int, float)) else -1),
                                -m["mods"],
                                -(m["q"] if isinstance(m["q"], (int, float)) else -1),
                                (m["rmv"] if isinstance(m["rmv"], (int, float)) else 999)))
    for i, m in enumerate(members[:cap]):
        m["rank"] = i + 1
    return {"regime": regime, "cap": cap, "members": members, "names": members[:cap],
            "more": max(0, len(members) - cap), "outside": outside}


def append_focus_zone_log(zone: dict, session_day: dt.date, path: Path, *, persist: bool = True) -> dict:
    """K6 · write the zone to design/data/focus_zone_log.jsonl.

    THE SAME-SESSION RULE (adjudicated 2026-09-23): a session has exactly ONE
    zone. A build for a date already in the log REPLACES that session's rows
    (last build wins) — the file can never carry two contradictory zones for one
    session, and a rebuild is idempotent. Rows for every other session are kept
    in place (the replaced session's rows are rewritten where they stand; a new
    session's rows are appended). Within a session a (date, sym) pair appears
    once; a symbol that appears on several days keeps its own row per day.

    Returns the header record recomputed from the log:
    {since, n, triggered, above1r, stopped, avgR} + {added, replaced}:
      · `added`    = (date, sym) pairs NEW to the file — a same-zone re-append of
                     tonight's session reports 0 (nothing new, nothing duplicated);
      · `replaced` = rows rewritten for `session_day` (0 when the session is new).
    `persist=False` performs the same read, zone-day, and header calculation in memory,
    but does not create directories or write/replace the log. The returned header then
    carries `writeSuppressed: true`, so a staging payload cannot imply persistence.
    """
    day = session_day.isoformat()
    existing: list[dict] = []
    seen: set[tuple] = set()
    try:
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        d = json.loads(line)
                    except Exception:  # noqa: BLE001
                        continue
                    key = (str(d.get("date"))[:10], str(d.get("sym")))
                    if key in seen:
                        continue          # a duplicate already in the file is reported, never re-written
                    seen.add(key)
                    existing.append(d)
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] focus zone log read: {exc}", file=sys.stderr)

    # the session's own rows go first (last build wins); every other day stays put
    kept = [d for d in existing if str(d.get("date"))[:10] != day]
    replaced = sum(1 for d in existing if str(d.get("date"))[:10] == day)
    # 2026-09-29 guard (incident DEC-019): a degenerate/empty build must never ERASE a
    # session that already has rows. A session's first write has replaced == 0, so the
    # only thing this guard can prevent is silent erasure (measured: a 4-stock build
    # replaced the real 2026-09-25 rows at 02:31:12; those rows are restored and the
    # incident is recorded in design/AUTONOMOUS_DECISIONS_2026-09-29.md).
    class _SkipWriteGuard(Exception):
        pass
    skip_write = bool(replaced and not zone.get("names"))
    if skip_write:
        print(f"[warn] focus zone log: refusing to replace {replaced} existing row(s) for "
              f"{day} with an EMPTY zone (degenerate build?) — existing rows kept as-is",
              file=sys.stderr)
    prior_days: dict[str, int] = {}
    for d in kept:
        prior_days[str(d.get("sym"))] = prior_days.get(str(d.get("sym")), 0) + 1
    new_rows: list[dict] = []
    for m in zone["names"]:
        m["zoneDay"] = prior_days.get(str(m["sym"]), 0) + 1
        new_rows.append({"date": day, "sym": m["sym"], "cohort": m["cohort"], "status": m["status"],
                         "trigger": m["pivot"], "stop": m["stop"], "target": m["target"],
                         "zoneDay": m["zoneDay"],
                         "triggered": None, "triggeredDate": None, "stopped": None, "stoppedDate": None,
                         "r5": None, "r10": None})
    added = sum(1 for r in new_rows if (day, str(r["sym"])) not in seen)

    # The session's rows are replaced in place when it is already there, appended
    # otherwise. Staging mode computes the same result in memory, but must not mkdir,
    # create a temp file, or replace the protected source log.
    try:
        if skip_write:
            raise _SkipWriteGuard()
        out: list[dict] = []
        if replaced:
            emitted = False
            for d in existing:
                if str(d.get("date"))[:10] == day:
                    if not emitted:
                        out.extend(new_rows)
                        emitted = True
                    continue
                out.append(d)
        else:
            out = kept + new_rows
        if persist:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(path.suffix + ".tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                for d in out:
                    f.write(json.dumps(d, separators=(",", ":")) + "\n")
            os.replace(tmp, path)
        existing = out
    except _SkipWriteGuard:
        pass
    except Exception as exc:  # noqa: BLE001 — the log never fails a build
        print(f"[warn] focus zone log write: {exc}", file=sys.stderr)
    n = len(existing)
    triggered = sum(1 for d in existing if d.get("triggered"))
    stopped = sum(1 for d in existing if d.get("stopped"))
    above1r = sum(1 for d in existing if isinstance(d.get("r5"), (int, float)) and d["r5"] >= 1)
    r10 = [d["r10"] for d in existing if isinstance(d.get("r10"), (int, float))]
    header = {"since": existing[0]["date"] if existing else day, "n": n, "triggered": triggered,
              "above1r": above1r, "stopped": stopped,
              "avgR": (round(sum(r10) / len(r10), 2) if r10 else None), "added": added,
              "replaced": replaced}
    if not persist:
        header["writeSuppressed"] = True
        print("focus zone log: write suppressed by --no-persist (header is an in-memory projection)")
    return header


def apply_legacy_theme_rank_context(
    sub_themes: list[dict],
    ind_themes: list[dict],
    sec_themes: list[dict],
    history_themes_dir: Path,
) -> None:
    """Preserve the existing ranking inputs; these remain provisional legacy signals."""
    if history_themes_dir.exists():
        snap_files = sorted(history_themes_dir.glob("*.parquet"))
        if len(snap_files) >= 6:
            try:
                past5_df = pd.read_parquet(snap_files[-6]).set_index("industry")
                past10_df = pd.read_parquet(snap_files[-11]).set_index("industry") if len(snap_files) >= 11 else None
                n_sub = len(sub_themes)
                for theme in sub_themes:
                    name = theme["name"]
                    current_rank63 = theme["rankRs63"]
                    current_rank20 = theme["rankRs20"]
                    if name in past5_df.index:
                        prior_rank63 = past5_df.loc[name, "rank_rs63"]
                        prior_rank20 = past5_df.loc[name, "rank_rs20"]
                        if pd.notna(prior_rank63):
                            theme["rankDelta5d"] = int(prior_rank63 - current_rank63)
                        if pd.notna(prior_rank20) and pd.notna(current_rank20):
                            current_pct = 100.0 * (1.0 - (current_rank20 - 1) / max(1, n_sub - 1))
                            prior5_pct = 100.0 * (1.0 - (prior_rank20 - 1) / max(1, len(past5_df) - 1))
                            prior10_pct = None
                            if past10_df is not None and name in past10_df.index:
                                prior10_rank = past10_df.loc[name, "rank_rs20"]
                                if pd.notna(prior10_rank):
                                    prior10_pct = 100.0 * (1.0 - (prior10_rank - 1) / max(1, len(past10_df) - 1))
                            if current_pct >= 60 and (current_pct - prior5_pct) >= 10:
                                theme["stateToken"] = "ACCEL"
                            elif current_pct >= 70 and abs(current_pct - prior5_pct) < 10:
                                theme["stateToken"] = "PERSIST"
                            elif current_pct >= 50 and (current_pct - prior5_pct) <= -10:
                                theme["stateToken"] = "FADE"
                            elif current_pct < 50 and (prior10_pct is not None and prior10_pct >= 70):
                                theme["stateToken"] = "DETER"
                            else:
                                theme["stateToken"] = "NEUTRAL"
            except Exception as _exc:
                print(f"[warn] theme rank-delta/stateToken aggregation: {_exc}", file=sys.stderr)

    for theme in ind_themes:
        matching_subs = [sub for sub in sub_themes if sub["ind"] == theme["name"]]
        deltas = [sub["rankDelta5d"] for sub in matching_subs if sub["rankDelta5d"] is not None]
        if deltas:
            theme["rankDelta5d"] = int(np.median(deltas))
        tokens = [sub["stateToken"] for sub in matching_subs if sub["stateToken"] not in ("—", "NEUTRAL")]
        if "ACCEL" in tokens:
            theme["stateToken"] = "ACCEL"
        elif "DETER" in tokens:
            theme["stateToken"] = "DETER"
        elif "FADE" in tokens:
            theme["stateToken"] = "FADE"
        elif "PERSIST" in tokens:
            theme["stateToken"] = "PERSIST"
        elif deltas:
            theme["stateToken"] = "NEUTRAL"

    for theme in sec_themes:
        matching_subs = [sub for sub in sub_themes if sub.get("sector") == theme["name"]]
        deltas = [sub["rankDelta5d"] for sub in matching_subs if sub["rankDelta5d"] is not None]
        if deltas:
            theme["rankDelta5d"] = int(np.median(deltas))
        tokens = [sub["stateToken"] for sub in matching_subs if sub["stateToken"] not in ("—", "NEUTRAL")]
        if "ACCEL" in tokens:
            theme["stateToken"] = "ACCEL"
        elif "DETER" in tokens:
            theme["stateToken"] = "DETER"
        elif "FADE" in tokens:
            theme["stateToken"] = "FADE"
        elif "PERSIST" in tokens:
            theme["stateToken"] = "PERSIST"
        elif deltas:
            theme["stateToken"] = "NEUTRAL"


def build_payload_full(
    path: Path,
    preloaded_dates: list[dt.date] | None = None,
    preloaded_data: dict[str, dict] | None = None,
    preloaded_labels: dict[str, str] | None = None,
    preloaded_tree: dict[str, dict] | None = None,
    preloaded_caps: dict[str, float] | None = None,
    preloaded_etfs: dict[str, str] | None = None,
    preloaded_listed: dict[str, dt.date] | None = None,
    preloaded_fno: set[str] | None = None,
    ipo_identity: dict | None = None,
    persist_state: bool = True,
) -> tuple[dict, list[dict], dict[str, dict], dict[str, str], dict[str, dict], dict[str, str]]:
    session_day = content_date(path)
    reset_target_guard_counts()
    if preloaded_data is not None:
        dates = preloaded_dates or [session_day]
        data_by_sym = preloaded_data
        tree = preloaded_tree if preloaded_tree is not None else hierarchy()
        labels = preloaded_labels if preloaded_labels is not None else symbol_labels()
        caps = preloaded_caps if preloaded_caps is not None else market_caps()
        etfs = preloaded_etfs if preloaded_etfs is not None else etf_underlyings()
        listed = preloaded_listed if preloaded_listed is not None else listing_dates()
        fno_set = preloaded_fno if preloaded_fno is not None else set()
    else:
        dates, data_by_sym = load_canonical_data(253)
        tree = hierarchy()
        labels = symbol_labels()
        caps = market_caps()
        etfs = etf_underlyings()
        listed = listing_dates()
        fno_path = HERE / "fno_symbols.json"
        fno_set = set()
        if fno_path.exists():
            try:
                with open(fno_path, "r", encoding="utf-8") as f:
                    fno_set = set(json.load(f))
            except Exception as _exc:
                print(f"[warn] MA_PULLBACK EMA10/20 computation: {_exc}", file=sys.stderr)
                pass

    n_days = len(dates)
    ipo_cutoff = session_day - dt.timedelta(days=365)

    # ---- P3-08 slice 1 · fresh-IPO identity join (BEFORE setup generation) ------
    # The identity table is ingested ONCE here, before any row — and therefore any
    # setup, cohort or K1.2 measurement — is generated. `listed` keeps our masters as
    # the source of truth and takes the identity file's date ONLY where the masters are
    # silent (the stale-master false negatives); a date disagreement is never silently
    # resolved — the row reads `identity_state=conflict` and the master date is kept.
    # REPLAY RULE: the identity load runs on the LIVE build only. The snapshot/history
    # path passes preloaded_data, so it never receives this join — a replay for a
    # session older than the source's first_seen_at stays "counterfactual with today's
    # identity file" instead of pretending the tool had the file back then.
    ipo_ident = ipo_identity
    if ipo_ident is None and preloaded_data is None:
        ipo_ident = load_ipo_identity(session_day, persist=persist_state)
    ipo_rows: dict[str, dict] = {}
    ipo_series: dict[str, dict] = {}
    if ipo_ident:
        listed = apply_ipo_identity(ipo_ident, listed, session_day)
        ipo_rows = ipo_ident.get("rows") or {}
        ipo_series = session_series_map(path)

    # Sector mapping
    sector_of: dict[str, str] = {}
    for sym in data_by_sym:
        label = labels.get(sym, "")
        if not label or label == UNMAPPED or sym in etfs:
            continue
        _, meta = resolve_tree_meta(tree, label)
        sector_of[sym] = meta.get("sector") or "(lookup failed)"  # W15-D8: single resolver policy — never invent a sector from a label

    # Market composite compounding for RS benchmark
    def compound_series(changes: list[float], days: int) -> float | None:
        if len(changes) < days:
            return None
        factor = 1.0
        for chg in changes[-days:]:
            factor *= 1.0 + chg / 100.0
        return round(100.0 * (factor - 1.0), 2)

    # Market median return for each window
    mkt_comp: dict[int, float] = {}
    mkt_comp_rank_coverage: dict[int, int] = {}
    for window in (1, 3, 5, 7, 14, 21, 63, 126):
        vals = [compound_series(s["changes"], window) for s in data_by_sym.values()]
        # Preserve the legacy benchmark calculation exactly; finite-only coverage
        # below is additional display metadata and must not affect existing values.
        clean = [v for v in vals if v is not None]
        mkt_comp_rank_coverage[window] = finite_member_count(clean)
        mkt_comp[window] = float(np.median(clean)) if clean else 0.0

    rows, mapped = [], 0
    all_rs63 = []

    # Load prior session snapshots to derive setup age (🆕 d1 vs d2, d3...)
    prior_session_setups: dict[str, int] = {}
    history_snapshots_dir = HERE / "history" / "snapshots"
    if history_snapshots_dir.exists():
        snap_files = sorted(history_snapshots_dir.glob("*.parquet"))
        prior_snaps = [p for p in snap_files if p.stem < session_day.isoformat()]
        if prior_snaps:
            try:
                consec_counts: dict[str, int] = {}
                for p_idx, p in enumerate(reversed(prior_snaps[-5:])):
                    pdf = pd.read_parquet(p)
                    for _, s_row in pdf.iterrows():
                        s_sym = s_row["symbol"]
                        s_setups = s_row.get("setups")
                        has_setup = bool(s_setups is not None and len(s_setups) > 0)
                        if p_idx == 0:
                            if has_setup:
                                consec_counts[s_sym] = 1
                        else:
                            if s_sym in consec_counts and consec_counts[s_sym] == p_idx and has_setup:
                                consec_counts[s_sym] = p_idx + 1
                prior_session_setups = consec_counts
            except Exception as _exc:
                print(f"[warn] per-symbol window index (date map): {_exc}", file=sys.stderr)
                pass

    # Build session date index for exact trading-session age calculations
    date_to_idx = {d: idx for idx, d in enumerate(dates)}
    curr_idx = date_to_idx.get(session_day, len(dates) - 1)
    # V1 §2.1: listedSessions = sessions since listing inside the loaded session
    # window (the IPO bands only care about ≤ 90 / ≤ 150, so a name listed before the
    # window reads as the window length — a floor, never an invented count).
    _date_ordinals = [d.toordinal() for d in dates]

    # Load earnings events from reference store (Wave E0-E3 per DESIGN_EARNINGS_AWARE_EP.md)
    earnings_by_sym: dict[str, list[dict]] = {}

    # G46/G48: single-definition base store v2. Up to two rows per symbol:
    # current consolidation (open/failed, window ends at the latest session) and
    # the most recent still-running breakout (broken, breakout_session set).
    # v2 fixed a column shift (v1 pivots came from OPENS) — see the writer header.
    base_store: dict[str, dict] = {}
    running_store: dict[str, dict] = {}
    _bs_dir = HERE / "history" / "bases"
    _bs_files = sorted(_bs_dir.glob("*.parquet")) if _bs_dir.exists() else []
    if _bs_files:
        try:
            df_bs = pd.read_parquet(_bs_files[-1])
            for _, brow in df_bs.iterrows():
                entry = {
                    "pivot": float(brow["pivot"]),
                    "base_low": float(brow["base_low"]),
                    "depth_pct": float(brow["depth_pct"]),
                    "weeks": float(brow["weeks"]),
                    "base_start": str(brow["base_start"])[:10],
                    "base_end": str(brow["base_end"])[:10],
                    "young": bool(brow["young"]) if brow.get("young") is not None and str(brow.get("young"))[:4] != "nan" else False,
                    "status": str(brow["status"]),
                    "breakout": (str(brow["breakout_session"])[:10]
                                 if brow.get("breakout_session") is not None and str(brow["breakout_session"])[:4] != "nan"
                                 else None),
                }
                sym_u = str(brow["symbol"]).strip().upper()
                if entry["status"] == "broken":
                    running_store[sym_u] = entry
                elif entry["status"] in ("open", "failed"):
                    base_store[sym_u] = entry
        except Exception as _exc:
            print(f"[warn] G46/G48 base store load: {_exc}", file=sys.stderr)

    ee_path = HERE.parent / "data" / "reference" / "earnings_events" / "earnings_events.parquet"
    if ee_path.exists():
        try:
            df_ee = pd.read_parquet(ee_path)
            f_ee = df_ee[df_ee["primary_flag"] & df_ee["is_financial_results"]]
            for _, ee_row in f_ee.iterrows():
                e_sym = str(ee_row["symbol"]).strip().upper()
                if not e_sym:
                    continue
                fs = ee_row["filed_session"]
                if hasattr(fs, "date"):
                    fs_date = fs.date()
                elif isinstance(fs, dt.date):
                    fs_date = fs
                elif isinstance(fs, str):
                    try:
                        fs_date = dt.datetime.strptime(fs[:10], "%Y-%m-%d").date()
                    except Exception as _exc:
                        print(f"[warn] rs percentile computation: {_exc}", file=sys.stderr)
                        continue
                else:
                    continue
                earnings_by_sym.setdefault(e_sym, []).append({
                    "session": fs_date,
                    "period": str(ee_row.get("period", "") or ""),
                    "source_url": str(ee_row.get("source_url", "") or ""),
                    "subject": str(ee_row.get("subject", "") or ""),
                    "kind": str(ee_row.get("kind", "") or ""),
                })
            for e_sym in earnings_by_sym:
                earnings_by_sym[e_sym].sort(key=lambda x: x["session"])
        except Exception as exc:
            print(f"[warn] could not load earnings_events: {exc}")

    # ── K1.1 (Part K / P3-04): the earnings-feed join ───────────────────────
    # design/data/ep_earnings.jsonl — the Earnings Pulse snapshot parsed by
    # tools/ingest_ep_earnings.py. It is the ONLY source of the results quality,
    # verdict and EPS/revenue YoY the Delayed EP cohort and the card's catalyst
    # line need; a missing file leaves every row's epEvent null (never a build
    # failure) and the coverage line below says so.
    ep_feed_by_sym = load_ep_feed(HERE / "design" / "data" / "ep_earnings.jsonl")
    _ep_feed_rows = sum(len(v) for v in ep_feed_by_sym.values())
    _ep_feed_days = [e["_filing_day"] for v in ep_feed_by_sym.values() for e in v]
    _ep_feed_range = (f"{min(_ep_feed_days).isoformat()}..{max(_ep_feed_days).isoformat()}"
                      if _ep_feed_days else "none")
    print(f"epEvent coverage: {_ep_feed_rows} rows, filing range {_ep_feed_range} "
          f"({len(ep_feed_by_sym)} symbols)")
    ep_event_rows = 0
    # S-55: the EP Lab event board's own collections — tonight's delayed-EP joins,
    # tonight's non-earnings surges and the forward-window estimate count. Stamped
    # from THIS loop so the board reads the exact same join results the cards and
    # cohorts do (never a second, parallel detection).
    ep_delayed_obs: list[dict] = []
    ep_nonearnings_obs: list[dict] = []
    ep_estimated_ahead = 0

    for sym, s in data_by_sym.items():
        if not s["dates"] or s["dates"][-1] != session_day:
            continue  # traded today only

        label = labels.get(sym, "")
        underlying = etfs.get(sym)
        if label and label != UNMAPPED:
            mapped += 1
        canon_key, meta = resolve_tree_meta(tree, label)
        if underlying:
            sector, group, industry, sub = ETF_SECTOR, "ETFs", underlying, underlying
        else:
            if not label or label == UNMAPPED:
                sector, group, industry, sub = "(unmapped)", "(unmapped)", UNMAPPED, UNMAPPED
            else:
                sector = meta.get("sector") or "(lookup failed)"
                group = meta.get("group") or label
                industry = meta.get("industry") or label
                # S-12 (2026-09-29): when the label matched only after whitespace
                # normalisation, group on the HIERARCHY's canonical key so these rows
                # land in the same sub-industry bucket as their true members instead of
                # spawning a whitespace-variant duplicate theme.
                sub = canon_key or label

        close = s["closes"][-1]
        prev = s["prevs"][-1]
        c = round(100.0 * (close / prev - 1.0), 2) if prev > 0 else 0.0

        # Multi-window moves (G13: a window is only valid if the symbol traded every
        # session in it — its Nth-last session must align with the calendar's Nth-last)
        def window_complete(n: int) -> bool:
            return (len(s["dates"]) >= n and len(dates) >= n
                    and s["dates"][-n] == dates[-n])

        c3 = compound_series(s["changes"], 3) if window_complete(3) else None
        c5 = compound_series(s["changes"], 5) if window_complete(5) else None
        c7 = compound_series(s["changes"], 7) if window_complete(7) else None
        c14 = compound_series(s["changes"], 14) if window_complete(14) else None
        c21 = compound_series(s["changes"], 21) if window_complete(21) else None
        c63 = compound_series(s["changes"], 63) if window_complete(63) else None
        c126 = compound_series(s["changes"], 126) if window_complete(126) else None

        # Volatility via adr_atr
        adr20_val = None
        atr14_val = None
        range_util = None
        move_adr_val = None
        adr_why = None   # None = ADR known; otherwise the reason it is unknown (rules that need it must not fire)
        try:
            _ad = adr20_detail(s["highs"], s["lows"], s["closes"], s.get("opens"))
            if _ad.value is not None and close > 0:
                adr20_val = round(float(_ad.value), 2)
                # today's move in ADR units; skipped on a scale-break day (the close-to-close move spans the split)
                if adr20_val > 0 and len(s["closes"]) >= 2 and _ad.break_back != 0:
                    move_adr_val = round((s["closes"][-1] - s["closes"][-2]) / (_ad.value / 100.0 * close), 2)
            else:
                adr_why = _ad.reason if _ad.value is None else "bad_close"
        except Exception as _exc:
            adr_why = "adr_error"
            print(f"[warn] ADR volatility computation: {_exc}", file=sys.stderr)

        atrp20_val = None
        if len(s["highs"]) >= 15 and atr:
            try:
                atr_seq = atr(s["highs"], s["lows"], s["closes"], span=14)
                if atr_seq and atr_seq[-1] and close > 0:
                    atr14_val = round(float(atr_seq[-1]) / close * 100.0, 2)
                    tr_seq = true_ranges(s["highs"], s["lows"], s["closes"])
                    if tr_seq and tr_seq[-1] and atr_seq[-1] > 0:
                        range_util = round(float(tr_seq[-1]) / float(atr_seq[-1]), 2)
                if len(s["highs"]) >= 21:
                    atr20_seq = atr(s["highs"], s["lows"], s["closes"], span=20)
                    if atr20_seq and atr20_seq[-1] and close > 0:
                        atrp20_val = round(float(atr20_seq[-1]) / close * 100.0, 2)
            except Exception as _exc:
                print(f"[warn] ATRP fallback computation: {_exc}", file=sys.stderr)
                pass
        if atrp20_val is None:
            atrp20_val = atr14_val

        # Volume & Reactor Scale Activity
        rvol20 = None
        adtv_cr = None
        reactor_score_val = None
        reactor_streak = 0
        reactor_hist = []
        reactor_streak_scores = []
        q_rat = None
        d_rat = None

        if len(s["volumes"]) >= 21:
            p_vols = s["volumes"][-21:-1]
            p_trades = s["trades"][-21:-1]
            p_delivs = s["delivs"][-21:-1]
            mean_vol = sum(p_vols) / len(p_vols)
            if mean_vol > 0:
                rvol20 = round(s["volumes"][-1] / mean_vol, 2)

            p_turns = s["turnovers"][-21:-1]
            if p_turns:
                adtv_cr = round(float(np.median(p_turns)) / 100.0, 2)

            curr_deliv = s["delivs"][-1]
            if activity_score and s["trades"][-1] > 0 and curr_deliv is not None:
                try:
                    act = activity_score(
                        volume=s["volumes"][-1],
                        num_trades=s["trades"][-1],
                        delivery_pct=curr_deliv,
                        prior_volumes=p_vols,
                        prior_num_trades=p_trades,
                        prior_delivery_pcts=p_delivs,
                    )
                    if act:
                        reactor_score_val = round(float(act["activity_score"]), 1)
                        q_rat = round(float(act.get("q_ratio", 1.0)), 2)
                        d_rat = round(float(act.get("d_ratio", 1.0)), 2)
                except Exception as _exc:
                    print(f"[warn] setup detector gating (EP/PP/squeeze): {_exc}", file=sys.stderr)
                    pass

            # G56: reactor streak — consecutive sessions (ending today) with
            # activity >= 5.0 (see threshold note below), recomputed per past
            # session from own series. A missing/broken past session breaks
            # the streak (honest, not padded).
            reactor_streak = 0
            reactor_streak_scores = []
            if reactor_score_val is not None and reactor_score_val >= 5.0:
                reactor_streak = 1
                reactor_streak_scores.append(float(reactor_score_val))
                reactor_streak = 1
                _n = len(s["volumes"])
                _k = _n - 2
                while _k >= 20 and reactor_streak < 10:
                    _d_hist = s["delivs"][_k]
                    if _d_hist is None:
                        break
                    try:
                        _past = activity_score(
                            volume=s["volumes"][_k],
                            num_trades=s["trades"][_k],
                            delivery_pct=_d_hist,
                            prior_volumes=s["volumes"][_k - 20:_k],
                            prior_num_trades=s["trades"][_k - 20:_k],
                            prior_delivery_pcts=s["delivs"][_k - 20:_k],
                        )
                    except Exception:
                        _past = None
                    if _past and float(_past["activity_score"]) >= 5.0:
                        reactor_streak += 1
                        reactor_streak_scores.append(float(_past["activity_score"]))
                        _k -= 1
                    else:
                        break

                # G57: surge history for drawer chart markers — every session in
                # the last 40 that cleared the surge threshold, with its
                # direction from that session's close-vs-VWAP. Sparse (surge
                # days only); empty when today is quiet but the footprint was
                # not. Client-side recomputation is impossible (candleBuffer
                # has no num_trades/delivery), so the builder embeds it.
                reactor_hist = []
                _hist_span = min(40, _n)
                for _j in range(_n - _hist_span, _n):
                    _dj = s["delivs"][_j]
                    if _dj is None or not s["trades"][_j]:
                        continue
                    try:
                        _aj = activity_score(
                            volume=s["volumes"][_j],
                            num_trades=s["trades"][_j],
                            delivery_pct=_dj,
                            prior_volumes=s["volumes"][_j - 20:_j],
                            prior_num_trades=s["trades"][_j - 20:_j],
                            prior_delivery_pcts=s["delivs"][_j - 20:_j],
                        )
                    except Exception:
                        _aj = None
                    if _aj and float(_aj["activity_score"]) >= 5.0:
                        _vw = s["avgvwap"][_j] if _j < len(s["avgvwap"]) else None
                        if _vw is None or not s["closes"][_j]:
                            _hd = "U"
                        else:
                            _hd = "A" if s["closes"][_j] > _vw else "D"
                        reactor_hist.append([
                            str(s["dates"][_j])[:10],
                            round(float(_aj["activity_score"]), 1),
                            _hd,
                        ])

        # Relative Strength vs Market Median
        rs20_pp = round(c21 - mkt_comp[21], 2) if c21 is not None else None
        rs63_pp = round(c63 - mkt_comp[63], 2) if c63 is not None else None

        # 5-day RS acceleration
        rs_accel_5d = None
        if len(s["changes"]) >= 26:
            past_c20 = compound_series(s["changes"][:-5], 20)
            if past_c20 is not None and c21 is not None:
                rs_accel_5d = round((c21 - mkt_comp[21]) - (past_c20 - mkt_comp[21]), 2)

        if rs63_pp is not None:
            all_rs63.append(rs63_pp)

        # Trend & 52-week distance
        above_20dma = bool(len(s["closes"]) >= 20 and close > np.mean(s["closes"][-20:]))
        above_50dma = bool(len(s["closes"]) >= 50 and close > np.mean(s["closes"][-50:]))
        above_200dma = bool(len(s["closes"]) >= 200 and close > np.mean(s["closes"][-200:])) if len(s["closes"]) >= 200 else None
        hi_extreme = max(s["highs"])
        lo_extreme = min(s["lows"])
        dist_hi = round(100.0 * (close / hi_extreme - 1.0), 1) if hi_extreme > 0 else 0.0
        dist_lo = round(100.0 * (close / lo_extreme - 1.0), 1) if lo_extreme > 0 else 0.0

        # Series & T2T surveillance segment
        stock_series = s["series"][-1] if ("series" in s and s["series"]) else "EQ"
        is_t2t = bool(stock_series in {"BE", "BZ", "SM", "ST"})

        # Circuit Band Memory: inspect last 20 daily changes
        changes_20 = s["changes"][-20:] if len(s["changes"]) >= 20 else s["changes"]
        abs_chgs = [abs(x) for x in changes_20]
        touches_2pct = sum(1 for x in abs_chgs if 1.90 <= x <= 2.05)
        max_chg_20 = max(abs_chgs) if abs_chgs else 0.0

        circuit_band = "20%"
        if is_t2t or (touches_2pct >= 2 and max_chg_20 <= 2.15) or (len(abs_chgs) >= 10 and max_chg_20 <= 2.05):
            circuit_band = "2%"
        elif max_chg_20 <= 5.05 and any(4.80 <= x <= 5.05 for x in abs_chgs):
            circuit_band = "5%"

        # Circuit Risk Flag
        circuit_risk = "NONE"
        if s["highs"][-1] == s["lows"][-1] and abs(c) >= 1.9:
            circuit_risk = "UC_RISK" if c > 0 else "LC_RISK"
        elif s["highs"][-1] > s["lows"][-1] and (s["highs"][-1] - s["lows"][-1]) / close < 0.005:
            if c >= 1.9 and close >= s["highs"][-1] - 0.05:
                circuit_risk = "UC_RISK"
            elif c <= -1.9 and close <= s["lows"][-1] + 0.05:
                circuit_risk = "LC_RISK"
        elif circuit_band == "2%":
            circuit_risk = "COLLAR_2PCT"
        elif circuit_band == "5%":
            circuit_risk = "COLLAR_5PCT"

        # Tradeability Hazards
        hazards = []
        if is_t2t:
            hazards.append("T2T")
        if circuit_band == "2%" or (s["highs"][-1] == s["lows"][-1] and abs(c) >= 1.9):
            hazards.append("CIRCUIT_2PCT")
        elif circuit_band == "5%":
            hazards.append("CIRCUIT_5PCT")
        if adtv_cr is not None and adtv_cr < 1.0:
            hazards.append("LOW_LIQUIDITY")
        if (s["turnovers"][-1] / 100.0) < 0.5:
            hazards.append("ILLIQUID")

        # Strong Start (Wealytics): Opened gap-up and intraday low did not violate prev close by >0.5%
        o_today = s["opens"][-1] if ("opens" in s and s["opens"]) else close
        l_today = s["lows"][-1] if s["lows"] else close
        strong_start = bool(o_today > prev and l_today >= (prev * 0.995))
        is_fno = bool(sym in fno_set)
        is_ipo = bool(listed.get(sym) and listed[sym] > ipo_cutoff)
        # P3-08: the identity row for this symbol — None means "no row in the identity
        # file" (null, never a fabricated identity). Raw strings stay in the identity
        # table; the typed values below are what this row publishes.
        _ipo_rec = ipo_rows.get(sym)
        _ipo_state = _ipo_rec.get("identityState") if _ipo_rec else None
        _ipo_first_seen = _ipo_rec.get("firstSeenAt") if _ipo_rec else None
        _ipo_issue = _ipo_rec.get("issuePrice") if _ipo_rec else None
        _ipo_ldc = _ipo_rec.get("listingDayClose") if _ipo_rec else None

        # Tactical Setup Detectors (IPO Base, EP, Delayed EP, MA Pullback, Squeeze)
        setups = []
        base_hi = None
        base_lo = None
        c_today_turnover = (s["turnovers"][-1] / 100.0) if ("turnovers" in s and s["turnovers"]) else 0.0
        sma20 = float(np.mean(s["closes"][-20:])) if len(s["closes"]) >= 20 else 0.0

        # Quant indicators: RMV (tightness), Pocket Pivots, Burst Power, Thrust
        # G62: pine-exact — body/rejection numerator, prior-bar baseline, SMA(5)
        rmv_val, is_tight = compute_rmv(s.get("highs", []), s.get("lows", []), s.get("closes", []),
                                        period=5, opens=s.get("opens"))
        is_pp, pp_streak = compute_pocket_pivot(s.get("volumes", []), s.get("changes", []), lookback=10)
        burst_power = compute_burst_power(s.get("changes", []), lookback=126)
        # ADR unknown -> the thrust test is off (it was a silent 2.5 ADR before); adr_why says why
        is_thrust = bool(rvol20 and rvol20 >= 2.0 and adr20_val is not None and (c >= max(4.0, 1.5 * adr20_val)))

        # 1. IPO Base Breakout & Setup (§4.4)
        if is_ipo and len(s["closes"]) >= 12:
            n_hist = len(s["closes"])
            prior_hi = max(s["highs"][-20:-1]) if n_hist >= 20 else max(s["highs"][:-1])
            prior_lo = min(s["lows"][-20:-1]) if n_hist >= 20 else min(s["lows"][:-1])
            base_depth = (prior_hi - prior_lo) / prior_hi if prior_hi > 0 else 1.0
            if base_depth <= 0.28:
                if close >= prior_hi and c > 0 and (rvol20 is None or rvol20 >= 1.4 or c_today_turnover >= 1.0):
                    setups.append("IPO_BREAKOUT")
                    base_hi = round(prior_hi, 2)
                    base_lo = round(prior_lo, 2)
                elif close >= prior_lo and close >= prior_hi * 0.96 and close < prior_hi:
                    setups.append("IPO_SETUP")
                    base_hi = round(prior_hi, 2)
                    base_lo = round(prior_lo, 2)

        # G5: locked-circuit day — the day's volume is not comparable to normal volume
        vol_caveat = bool(o_today == s["highs"][-1] == s["lows"][-1] == close) or circuit_risk in ("UC_RISK", "LC_RISK", "COLLAR_2PCT")

        # G16: close-vs-VWAP conviction (close above the session's own average
        # price = strength into the close; below = fade into the close)
        close_vs_vwap_val = None
        if len(s["avgvwap"]) and s["avgvwap"][-1] is not None and s["avgvwap"][-1] > 0 and close > 0:
            close_vs_vwap_val = round(100.0 * (close / s["avgvwap"][-1] - 1.0), 2)

        # G56: direction-resolved surge. Strength into the close on elevated
        # activity = ACCUM-like; fade into the close = DIST-like; circuit-locked
        # or missing VWAP = UNRESOLVED (G5). Resolution is behavioural, never an
        # institutional-identity claim (activity.py charter).
        # Threshold 5.0, provisional until outcome calibration (G53/G59): the
        # inherited 1.8 is NOT hot on this scale — the formula's neutral day
        # computes to ~3.15 and today's universe median is 3.10 (p90 4.80,
        # p95 5.60), so 1.8 tagged 95% of the universe. 5.0 ≈ top ~8%.
        REACTOR_SURGE_THRESHOLD = 5.0
        reactor_surge = bool(reactor_score_val is not None and reactor_score_val >= REACTOR_SURGE_THRESHOLD)
        reactor_dir = None
        if reactor_surge:
            if close_vs_vwap_val is None:
                reactor_dir = "UNRESOLVED"
            else:
                reactor_dir = "ACCUM" if close_vs_vwap_val > 0 else "DIST"

        # G6: circuit-ladder detector — consecutive near-locked up-sessions whose
        # in-lock volume shrinks as the ladder extends (the classic NSE operator play).
        # Exit-only: ladder names are excluded from candidates downstream.
        ladder_len = 0
        for _k in range(1, min(8, len(s["changes"])) + 1):
            _chg = s["changes"][-_k]
            _vol = s["volumes"][-_k]
            if _chg is None or _chg < 4.5:
                break
            if _k >= 2 and _vol < s["volumes"][-(_k - 1)] * 0.95:
                break  # in-lock volume stopped shrinking — ladder broken
            ladder_len = _k
        is_ladder = ladder_len >= 2
        if is_ladder:
            hazards.append("CIRCUIT_LADDER")

        # G48: setup lifecycle from base store v2 — forming / breaking / running /
        # played. Current base -> forming (or played when the base failed); a prior
        # still-running breakout -> breaking/running, so a name can form a new base
        # while an older breakout still runs (rebase, keyed by lc id).
        # Played-out criteria (UI-selectable; backend default ema10):
        #   r1     close below base_low == -1R from a pivot entry. Note: running
        #          bases have not closed below their base low by store
        #          construction, so r1 re-classifies nothing until the nightly
        #          store itself records the failure.
        #   ema10  close below the 10-session EMA after the breakout
        #   nsess  N sessions elapsed since the breakout (N=10)
        lc = None
        stage = None
        lc_prior = None
        stage_prior = None
        _cb = base_store.get(sym)
        if _cb:
            stage = "played" if _cb["status"] == "failed" else "forming"
            lc = {"id": f"{sym}|{_cb['base_start']}", "kind": "cur",
                  "pivot": _cb["pivot"], "lo": _cb["base_low"],
                  "brk": None, "brkAgo": None, "brkVol": None, "post": []}
        _rb = running_store.get(sym)
        if _rb and _rb["breakout"]:
            _didx = {str(d)[:10]: i for i, d in enumerate(s["dates"])}
            _bi = _didx.get(_rb["breakout"])
            if _bi is not None:
                _ema = None
                _emas = []
                _k10 = 2.0 / 11.0
                for _c in s["closes"]:
                    _ema = _c if _ema is None else _c * _k10 + _ema * (1.0 - _k10)
                    _emas.append(_ema)
                _post_all = [
                    [str(s["dates"][j])[:10], round(s["closes"][j], 2), round(_emas[j], 2)]
                    for j in range(_bi, len(s["closes"]))
                ]
                _brk_vol = None
                if _bi >= 20 and s["volumes"][_bi]:
                    _av20 = sum(v for v in s["volumes"][_bi - 20:_bi] if v) / 20.0
                    if _av20 > 0:
                        _brk_vol = round(s["volumes"][_bi] / _av20, 2)
                _brk_ago = len(s["closes"]) - 1 - _bi
                lc_prior = {"id": f"{sym}|{_rb['base_start']}", "kind": "run",
                            "pivot": _rb["pivot"], "lo": _rb["base_low"],
                            "brk": _rb["breakout"], "brkAgo": _brk_ago,
                            "brkVol": _brk_vol, "post": _post_all[-25:]}
                if _brk_ago == 0:
                    stage_prior = "breaking"
                else:
                    stage_prior = "running"
                    for _pc in _post_all:
                        if _pc[1] < _pc[2]:  # post-breakout close below 10EMA
                            stage_prior = "played"
                            break

        # 2. Earnings-Aware Episodic Pivot (EP_EVENT, EP_DELAYED, UNVERIFIED, EP_AHEAD) (§4.2 & DESIGN_EARNINGS_AWARE_EP.md)
        gap_pct = ((o_today - prev) / prev * 100.0) if prev > 0 else 0.0
        # ADR unknown -> the gap / return legs cannot fire (they were a silent 2.5 ADR before); the UC_RISK leg needs no ADR.
        ep_gap_thresh = max(3.5, 1.5 * adr20_val) if adr20_val is not None else None
        ep_ret_thresh = max(5.0, 2.0 * adr20_val) if adr20_val is not None else None
        is_ep_move = bool((adr20_val is not None and (gap_pct >= ep_gap_thresh or c >= ep_ret_thresh)) or circuit_risk == "UC_RISK")
        is_ep_vol = (rvol20 is not None and rvol20 >= 2.2) or (c_today_turnover >= 10.0 and (rvol20 is not None and rvol20 >= 1.8))
        is_signature_ep = bool(is_ep_move and is_ep_vol and c > 0 and c_today_turnover >= 1.0)

        ep_catalyst = None
        ep_delayed_age = None
        sym_events = earnings_by_sym.get(sym, [])

        # K1.1: the earnings-feed join for THIS row. `ep_verified` is the new
        # definition of "verified EP": a filing plus Good-or-better results (or a
        # BEAT verdict, or EPS YoY >= 25% with revenue YoY >= 15%).
        ep_event = build_ep_event(ep_feed_by_sym.get(sym, []), dates, curr_idx,
                                  s.get("highs") or [], s.get("lows") or [], s.get("closes") or [],
                                  s.get("volumes"), sym_dates=s.get("dates") or None)
        if ep_event is not None:
            ep_event_rows += 1
        ep_verified = ep_quality_verified(ep_event)
        ep_today_match = bool(ep_event and ep_event.get("filingSession") == session_day.isoformat())

        # Check today's filing (EP_EVENT)
        today_filings = [e for e in sym_events if e["session"] == session_day]
        if today_filings and is_signature_ep:
            if ep_today_match and not ep_verified:
                # A filing with weak results is NOT verified — it becomes a
                # labelled catalyst line, never an EP setup (§K1.1).
                _ey = ep_event.get("epsYoy")
                _weak = (f"results filed, weak (EPS YoY {_ey:+.0f}%)" if isinstance(_ey, (int, float))
                         else "results filed, weak")
                ep_catalyst = {
                    "type": "RESULTS_WEAK",
                    "period": today_filings[0]["period"],
                    "url": today_filings[0]["source_url"],
                    "subject": today_filings[0]["subject"] or _weak,
                    "quality": ep_event.get("quality"),
                    "note": _weak,
                }
            else:
                setups.append("EP_EVENT")
                ep_catalyst = {
                    "type": "RESULTS",
                    "period": today_filings[0]["period"],
                    "url": today_filings[0]["source_url"],
                    "subject": today_filings[0]["subject"],
                    "quality": ep_event.get("quality") if ep_today_match else None,
                    "note": None if ep_today_match else "results quality unknown",
                }
            if not base_hi:
                base_hi = round(s["highs"][-1], 2)
                base_lo = round(s["lows"][-1], 2)
        else:
            # Check date-anchored delayed earnings drift (EP_DELAYED)
            past_filings = [e for e in sym_events if e["session"] < session_day]
            delayed_found = False
            if past_filings:
                for past_e in reversed(past_filings):
                    f_date = past_e["session"]
                    if f_date in date_to_idx:
                        age = curr_idx - date_to_idx[f_date]
                        # K1.1: widened from 2–15 to 3–60 sessions, PROVIDED the
                        # earnings-day low held (recomputed from our own candles).
                        # A filing with no feed match keeps the old 2–15 window.
                        if ep_event and ep_event.get("filingSession") == f_date.isoformat():
                            feed_ok = (FZ_RULES["epMinSessions"] <= age <= FZ_RULES["epMaxSessions"]
                                       and ep_event.get("edLowHeld") is True and ep_verified)
                            quality_note = None if ep_verified else "results quality unknown"
                        else:
                            feed_ok = (2 <= age <= 15)
                            quality_note = "results quality unknown"
                        if feed_ok and len(s["changes"]) >= age:
                            ep_hi = s["highs"][-age]
                            ep_lo = s["lows"][-age]
                            ep_range = ep_hi - ep_lo
                            hold_level = ep_lo + 0.70 * ep_range if ep_range > 0 else ep_lo
                            consol_drift = (max(s["highs"][-age:]) - min(s["lows"][-age:])) / close if close > 0 else 1.0
                            if close >= hold_level and close >= sma20 and consol_drift <= 0.15:
                                setups.append("EP_DELAYED")
                                delayed_found = True
                                ep_delayed_age = age
                                ep_catalyst = {
                                    "type": "DELAYED_RESULTS",
                                    "period": past_e["period"],
                                    "url": past_e["source_url"],
                                    "age": age,
                                    "subject": past_e["subject"],
                                    "quality": ep_event.get("quality") if (ep_event and ep_event.get("filingSession") == f_date.isoformat()) else None,
                                    "note": quality_note,
                                }
                                # S-55: exact values from this join for the event board.
                                ep_delayed_obs.append({
                                    "symbol": sym,
                                    "filedSession": f_date.isoformat(),
                                    "ageSessions": age,
                                    "period": past_e.get("period"),
                                    "sourceUrl": past_e.get("source_url") or "",
                                    "subject": past_e.get("subject") or "",
                                    "qualityNote": quality_note,
                                    "feedMatched": bool(ep_event and ep_event.get("filingSession") == f_date.isoformat()),
                                    "close": round(close, 2),
                                    "holdLevel": round(hold_level, 2),
                                    "sma20": round(sma20, 2),
                                    "consolDriftPct": round(consol_drift * 100.0, 2),
                                    "edHigh": round(ep_hi, 2),
                                    "edLow": round(ep_lo, 2),
                                })
                                if not base_hi:
                                    base_hi = round(max(s["highs"][-age:]), 2)
                                    base_lo = round(min(s["lows"][-age:]), 2)
                                break

            # If signature fired without corporate results filing -> UNVERIFIED catalyst (§3.4)
            if is_signature_ep and not today_filings and not delayed_found:
                setups.append("UNVERIFIED")
                ep_catalyst = {
                    "type": "UNVERIFIED",
                    "period": "Surge",
                    "url": "",
                    "subject": "Non-earnings volume/momentum surge",
                }
                # S-55: exact surge facts for the event board (same row the card reads).
                ep_nonearnings_obs.append({
                    "symbol": sym,
                    "session": session_day.isoformat(),
                    "close": round(close, 2),
                    "sessionChangePct": c,
                    "rvol20": rvol20,
                    "adtvCr": adtv_cr,
                    "adr20": adr20_val,
                })
                if not base_hi:
                    base_hi = round(s["highs"][-1], 2)
                    base_lo = round(s["lows"][-1], 2)

            # Check forward candidate (EP_AHEAD - Estimated Mode §3.3)
            # Tight setup above moving averages with historical quarterly filing rhythm (~50-70 sessions ago)
            if not setups and is_tight and (rs20_pp and rs20_pp >= 1.0) and above_20dma and above_50dma:
                quarter_ago_filing = any(50 <= (curr_idx - date_to_idx[e["session"]]) <= 70 for e in sym_events if e["session"] in date_to_idx)
                if quarter_ago_filing:
                    setups.append("EP_AHEAD")
                    ep_estimated_ahead += 1  # S-55: counted, never an event record
                    ep_catalyst = {
                        "type": "ESTIMATED_AHEAD",
                        "period": "Upcoming Results (Est.)",
                        "url": "",
                        "subject": "Approaching statutory quarterly filing window with coiled base",
                    }
                    if not base_hi and len(s["highs"]) >= 10:
                        base_hi = round(max(s["highs"][-10:]), 2)
                        base_lo = round(min(s["lows"][-10:]), 2)

        # 3. Moving Average Pullback (MA Pullback) (§4.3)
        trend_ok = (above_50dma is True) and (above_200dma is True)
        if trend_ok and len(s["closes"]) >= 20:
            closes_arr = s["closes"]
            k10 = 2.0 / 11.0
            ema10 = closes_arr[-20]
            for val in closes_arr[-19:]:
                ema10 = val * k10 + ema10 * (1.0 - k10)
            k20 = 2.0 / 21.0
            ema20 = closes_arr[-30] if len(closes_arr) >= 30 else closes_arr[0]
            for val in closes_arr[(-29 if len(closes_arr) >= 30 else 1):]:
                ema20 = val * k20 + ema20 * (1.0 - k20)
            dist_10 = abs(close - ema10) / close
            dist_20 = abs(close - ema20) / close
            dist_sma20 = abs(close - sma20) / close if sma20 > 0 else 1.0
            testing_ma = (dist_10 <= 0.02 or dist_20 <= 0.02 or dist_sma20 <= 0.02)
            vol_dry = (rvol20 is not None and rvol20 <= 1.2)
            recent_10d_hi = max(s["highs"][-10:]) if len(s["highs"]) >= 10 else close
            pulled_back = (recent_10d_hi >= close * 1.02)
            rs_qual = ((rs63_pp is not None and rs63_pp >= 2.5) or (rs20_pp is not None and rs20_pp >= 1.0))
            if testing_ma and vol_dry and pulled_back and rs_qual:
                setups.append("MA_PULLBACK")
                if not base_hi:
                    base_hi = round(recent_10d_hi, 2)
                    base_lo = round(min(s["lows"][-5:]), 2)

        # 4. Volatility Squeeze (SQUEEZE) (§4.1)
        if len(s["closes"]) >= 25 and not (sym in etfs):
            if atrp20_val is not None and atrp20_val >= 1.5:
                tr_list = []
                for i in range(1, min(25, len(s["closes"]))):
                    h_i = s["highs"][-i]
                    l_i = s["lows"][-i]
                    c_prev_i = s["closes"][-i-1]
                    tr_list.append(max(h_i - l_i, abs(h_i - c_prev_i), abs(l_i - c_prev_i)))
                if len(tr_list) >= 20:
                    atr5_now = float(np.mean(tr_list[:5]))
                    atr20_now = float(np.mean(tr_list[:20]))
                    ratio_now = atr5_now / atr20_now if atr20_now > 0 else 1.0
                    atr5_prev1 = float(np.mean(tr_list[1:6]))
                    atr20_prev1 = float(np.mean(tr_list[1:21])) if len(tr_list) >= 21 else atr20_now
                    ratio_prev1 = atr5_prev1 / atr20_prev1 if atr20_prev1 > 0 else 1.0
                    if ratio_now < 0.78 and ratio_prev1 < 0.82:
                        box_10_hi = max(s["highs"][-10:])
                        box_10_lo = min(s["lows"][-10:])
                        if (box_10_hi - box_10_lo) / close <= 0.12 and above_20dma and above_50dma:
                            if rvol20 is not None and rvol20 <= 1.25:
                                setups.append("SQUEEZE")
                                if not base_hi:
                                    base_hi = round(box_10_hi, 2)
                                    base_lo = round(box_10_lo, 2)

        # G54: USIC playbook detectors — evidence tags only (module charter:
        # no gates, no ranking). Thresholds are spec-frozen a-priori and
        # ILLUSTRATIVE until measured against own outcomes; tags say so.
        # V1: each present detector's cited structure is kept in usic_levels so the
        # trade plan can reuse the SAME structure the trigger cited (AVWAP, swing low).
        usic_levels: dict[str, dict] = {}
        if USIC_SETUPS_OK and len(s["closes"]) >= 35:
            _h, _l, _c, _o, _v = s["highs"], s["lows"], s["closes"], s["opens"], s["volumes"]
            try:
                for _fn, _args in (
                    (hvc_reclaim, (_h, _l, _c, _v)),
                    (ma_reclaim, (_h, _l, _c, _v)),
                    (flat_base_cheat, (_h, _l, _c, _v)),
                    (undercut_and_rally, (_h, _l, _c, s["delivs"][-1])),
                    (three_bar_reset, (_h, _c, _v)),
                    (base_on_base, (_h, _l, _c)),
                    (d2_inside_day_continuation, (_o, _h, _l, _c, _v)),
                ):
                    # the three ADR-aware detectors get the canonical ADR20 (same value the web setups use); None = their spec defaults
                    _res = _fn(*_args, **({"adr": adr20_val} if _fn in (three_bar_reset, base_on_base, d2_inside_day_continuation) else {}))
                    if _res and _res.present:
                        if _res.setup_id not in setups:
                            setups.append(_res.setup_id)
                        if _res.levels:
                            usic_levels.setdefault(_res.setup_id, _res.levels)
                # AVWAP pocket pivot anchored at the 20-session swing-low bar
                _sw = min(range(max(0, len(_l) - 20), len(_l)), key=lambda k: _l[k])
                _res = avwap_pocket_pivot(_o, _h, _l, _c, _v, anchor_high=_h[_sw], anchor_low=_l[_sw], anchor_index=_sw)
                if _res and _res.present:
                    if _res.setup_id not in setups:
                        setups.append(_res.setup_id)
                    if _res.levels:
                        usic_levels.setdefault(_res.setup_id, _res.levels)
            except Exception as _exc:
                print(f"[warn] USIC detectors {sym}: {_exc}", file=sys.stderr)

        # Normalize base levels if set
        if base_hi is not None:
            if base_lo is None or base_lo >= base_hi or base_lo <= 0:
                base_lo = round(base_hi * 0.95, 2)

        # G56: reactor surge as an evidence tag (never a gate) — makes the
        # activity event enter the same vocabulary as the setup families.
        if reactor_surge:
            setups.append("REACTOR_SURGE")

        # G58: accumulation composite — a multi-day activity streak INSIDE a
        # forming base (owner concept, 2026-09-19). The streak requirement is
        # what separates accumulation from a one-day spike near results.
        # Evidence tag only: never a gate, never a ranking input.
        acc = None
        if reactor_streak >= 3 and stage == "forming" and lc and close:
            _pct_to_pivot = (lc["pivot"] - close) / close * 100.0
            _adr_to_pivot = (_pct_to_pivot / adr20_val) if adr20_val else None
            # FIX 2026-10-11: mean of the streak scores (was the middle value)
            _med = (sum(reactor_streak_scores) / len(reactor_streak_scores)) if reactor_streak_scores else None
            acc = {
                "streak": reactor_streak,
                "medScore": round(_med, 1) if _med is not None else None,
                "pctToPivot": round(_pct_to_pivot, 1),
                "adrToPivot": round(_adr_to_pivot, 1) if _adr_to_pivot is not None else None,
            }
            setups.append("ACCUM_IN_BASE")

        # Setup age and newness derivation from Snapshot Store
        setup_age = 0
        is_new = False
        if setups:
            prior_consec = prior_session_setups.get(sym, 0)
            setup_age = prior_consec + 1
            is_new = bool(setup_age == 1)

        # G18: 52-week high/low distances + 20-session efficiency ratio
        # (null under 252 sessions — no substitution, per the honesty charter)
        dist_252_high = None
        dist_252_low = None
        eff20 = None
        if len(s["highs"]) >= 252 and len(s["lows"]) >= 252:
            hi252 = max(s["highs"][-252:])
            lo252 = min(s["lows"][-252:])
            if hi252 > 0:
                dist_252_high = round(100.0 * (close / hi252 - 1.0), 2)
            if lo252 > 0:
                dist_252_low = round(100.0 * (close / lo252 - 1.0), 2)
        if len(s["closes"]) >= 21 and close > 0:
            net20 = abs(s["closes"][-1] - s["closes"][-21])
            path20 = sum(abs(s["closes"][i] - s["closes"][i - 1]) for i in range(len(s["closes"]) - 20, len(s["closes"])))
            if path20 > 0:
                eff20 = round(100.0 * net20 / path20, 1)  # 0-100 trend-efficiency
        # G19: relative turnover + relative trade count (today vs 20-session median)
        rturn20 = None
        trades_rel20 = None
        if len(s["turnovers"]) >= 21:
            # FIX 2026-10-11: today vs the 20-session MEAN (was the median)
            _t20 = s["turnovers"][-21:-1]; med_t = sum(_t20) / len(_t20)
            if med_t > 0:
                rturn20 = round(s["turnovers"][-1] / med_t, 2)
            _r20 = s["trades"][-21:-1]; med_tr = sum(_r20) / len(_r20)
            if med_tr > 0:
                trades_rel20 = round(s["trades"][-1] / med_tr, 2)

        # CANDLE_WINDOW_BARS-session OHLCV candles for interactive chart (setup rows only;
        # note: this local is not shipped today — the payload's `candles` column is all-null
        # and the compact candleBuffer below is the shipped source — kept aligned anyway)
        candles = None
        if setups:
            n_c = min(CANDLE_WINDOW_BARS, len(s["closes"]))
            candles = []
            for idx in range(-n_c, 0):
                o_val = s["opens"][idx] if ("opens" in s and len(s["opens"]) > abs(idx)) else s["closes"][idx]
                candles.append([
                    round(o_val, 2),
                    round(s["highs"][idx], 2),
                    round(s["lows"][idx], 2),
                    round(s["closes"][idx], 2),
                    int(s["volumes"][idx])
                ])

        # Swing-Level Z-Score Oscillator (Pine Script: Swing-Level Z-Score Oscillator)
        z_swing = None
        if len(s["closes"]) >= 15:
            c_win = np.array(s["closes"][-25:])
            h_win = np.array(s["highs"][-25:]) if "highs" in s else c_win
            l_win = np.array(s["lows"][-25:]) if "lows" in s else c_win
            piv_h = [h_win[i] for i in range(1, len(h_win) - 1) if h_win[i] >= h_win[i - 1] and h_win[i] >= h_win[i + 1]]
            piv_l = [l_win[i] for i in range(1, len(l_win) - 1) if l_win[i] <= l_win[i - 1] and l_win[i] <= l_win[i + 1]]
            pivs = piv_h + piv_l
            exp_px = float(np.mean(pivs[-8:])) if pivs else float(np.mean(c_win[-20:]))
            err = float(c_win[-1] - exp_px)
            var = float(np.mean((c_win - exp_px) ** 2))
            sd = math.sqrt(var) if var > 0 else 1.0
            z_swing = round(err / sd, 2)

        # Candle close range: (Close - Low) / (High - Low)
        h_today = s["highs"][-1] if ("highs" in s and s["highs"]) else close
        l_today = s["lows"][-1] if ("lows" in s and s["lows"]) else close
        rng_day = h_today - l_today
        cl_range_val = round((close - l_today) / rng_day, 3) if rng_day > 0 else 1.0

        # ---- V1 §2.1 trade plan · T1 wideBase · C4 quality score ---------------
        # The published base levels (G46 base-store override) are resolved ONCE, here,
        # and reused by the plan, the row and the wideBase gate — so the gate and the
        # plan can never disagree about which levels they mean.
        pub_base_hi = base_store.get(sym, {}).get("pivot", base_hi)
        pub_base_lo = base_store.get(sym, {}).get("base_low", base_lo)
        pub_base_start = base_store.get(sym, {}).get("base_start")
        _listed_day = listed.get(sym)
        listed_sessions = sessions_since_listing(_listed_day, dates, _date_ordinals)
        plan = compute_plan_fields(
            setups=setups,
            highs=s.get("highs"), lows=s.get("lows"), closes=s.get("closes"),
            opens=s.get("opens"), volumes=s.get("volumes"), prevs=s.get("prevs"),
            adr20=adr20_val, px=close, rvol20=rvol20,
            base_hi=pub_base_hi, base_lo=pub_base_lo, base_start=pub_base_start,
            dates=s.get("dates"), listed_sessions=listed_sessions,
            setup_age=setup_age, ep_age=(ep_delayed_age or 0),
            usic_levels=usic_levels,
        )
        # T1: ONE wideBase computation, AFTER the base-store override, from the levels
        # the row publishes (planPivot/planStop). The detector's pre-store base box
        # never decides it; rows with no plan fall back to the published base box.
        wide_base_val = compute_wide_base(plan["planPivot"], plan["planStop"], close, adr20_val,
                                          base_hi=pub_base_hi, base_lo=pub_base_lo)

        rows.append({
            "s": sym,
            "px": round(close, 2),
            "c": c,
            "c3": c3,
            "c5": c5,
            "c7": c7,
            "c14": c14,
            "c21": c21,
            "c63": c63,
            "c126": c126,
            "seq": s["changes"][-10:],
            "hist": len(s["closes"]),
            "listed": listed.get(sym).isoformat() if listed.get(sym) else "",
            "ipo": is_ipo,
            # P3-08 slice 1: the fresh-IPO identity join for this row.
            # ipoOrigin = the exchange's own lane from the session bhavcopy SERIES
            # (SM/ST = NSE SME, everything loaded = mainboard);
            # ipoIdentityState = verified|provisional|conflict|null (null = this symbol
            # is not a row in the identity file);
            # firstSeenAt = when the identity snapshot carrying this row was first
            # ingested (an ISO timestamp, so a later snapshot can never claim an
            # earlier historical alert); issuePrice / listingDayClose close P3-04's
            # "listing context: unknown" — null when the source has no such value.
            "ipoOrigin": ipo_origin_of(stock_series),
            "ipoIdentityState": _ipo_state,
            "firstSeenAt": _ipo_first_seen,
            "issuePrice": _ipo_issue,
            "listingDayClose": _ipo_ldc,
            "t": round(s["turnovers"][-1] / 100.0, 2),
            "cap": caps.get(sym),
            "d": s["delivs"][-1],
            "etf": underlying or "",
            "sector": sector,
            "grp": group,
            "ind": industry,
            "sub": sub,
            # Microstructure & Institutional Features
            "adr20": adr20_val,
            "adrWhy": adr_why,
            "atrp14": atr14_val,
            "atrp20": atrp20_val,
            "clRange": cl_range_val,
            "rangeUtil": range_util,
            "moveAdr": move_adr_val,
            "rvol20": rvol20,
            "adtvCr": adtv_cr,
            "reactor": reactor_score_val,
            # G56: surge event semantics (threshold provisional until calibration)
            "reactorSurge": reactor_surge,
            "reactorDir": reactor_dir,
            "reactorStreak": reactor_streak,
            # G57: surge-day history for drawer markers [[iso, score, A/D/U], ...]
            "reactorHist": reactor_hist,
            # G58: accumulation composite context (streak inside forming base)
            "accum": acc,
            "qRatio": q_rat,
            "dRatio": d_rat,
            "rs20": rs20_pp,
            "rs63": rs63_pp,
            "accel5": rs_accel_5d,
            "above20": above_20dma,
            "above50": above_50dma,
            "above200": above_200dma,
            "distHi": dist_hi,
            "distLo": dist_lo,
            "circuit": circuit_risk,
            "series": stock_series,
            "isT2T": is_t2t,
            "circuitBand": circuit_band,
            "hazards": hazards,
            "ss": strong_start,
            "fno": is_fno,
            "setups": ([] if underlying else setups),  # W15-F4: ETFs never carry tactical setups
            "baseHi": pub_base_hi,  # G46: store values take priority
            "baseLo": pub_base_lo,  # G46: store values take priority
            # G61/G58: base box geometry + young-base disclosure for the drawer chart
            "baseStart": pub_base_start,
            "baseYoung": bool(base_store.get(sym, {}).get("young", False)),
            # G48: lifecycle stage + recompute facts (current base + prior running breakout)
            "stage": stage,
            "stagePrior": stage_prior,
            "lc": lc,
            "lcPrior": lc_prior,
            "isNew": is_new,
            "setupAge": setup_age,
            "candles": None,
            "rs20Pctile": None,
            "rs63Pctile": None,
            "z": z_swing,
            "thrust": is_thrust,
            "rmv": rmv_val,
            "tight": is_tight,
            # G62: RMV smoothed series (INT, aligned to the 40-session candle window) +
            # row['rmvS0'] = that window's first date + structural tight zones (smoothed
            # RMV <= 15 for >= 2 consecutive sessions). Filled in the candle-buffer pass;
            # defaults here so the columnar payload always carries the columns.
            "rmvS": None,
            "rmvS0": None,
            "rmvR": None,
            "ema10S": None,
            "ema20S": None,
            "ema50S": None,
            "rmvZones": [],
        # G16: close-vs-VWAP conviction (closes above the session's own average price
        # = strength into the close; below = fade into the close)
        # G5: locked-circuit day — the day's volume is not comparable to normal volume
            # G1 / T1: a base whose PUBLISHED pivot→stop risk spans > 2.5x its own ADR20
            # is not a swing-able base. Computed once, above, from planPivot/planStop.
            "wideBase": wide_base_val,
            "volCaveat": vol_caveat,
            "closeVsVwap": close_vs_vwap_val,
            "ladder": ladder_len,
            "dist52Hi": dist_252_high,
            "dist52Lo": dist_252_low,
            "eff20": eff20,
            "rturn20": rturn20,
            "tradesRel20": trades_rel20,
            # G7: delivery confirmation tag (d_ratio vs its 20-day average) — tag-only
            "deliveryConf": (None if underlying or d_rat is None else
                             ("DELIV+" if d_rat >= 1.15 else ("DELIV-" if d_rat <= 0.7 else None))),
            "pp": is_pp,
            "pp": is_pp,
            "ppStreak": pp_streak,
            "burst": burst_power,
            # Group burst (see compute_group_burst). Declared here as nulls so EVERY
            # row carries the columns — the columnar packer takes cols from rows[0],
            # which can be an ETF/underlying row the post-loop stamp skips. Stamped
            # for real in the post-theme pass.
            "grpBurst": None,
            "grpBurstN": None,
            "grpBurstOf": None,
            "grpBurstMinFire": None,
            "grpBurstScore": None,
            "grpBurstTheme": None,
            "grpBurstGrain": None,
            "grpBurstValidated": False,
            "epCatalyst": (None if underlying else ep_catalyst),  # W15-F4
            # Part K (K1.1): the earnings-feed join for this row — the ONE source
            # of the results quality/verdict/YoY the Delayed EP cohort and the
            # card's catalyst line read. Null = no feed match (never a default).
            "epEvent": (None if underlying else ep_event),
            # Part K (K1.1/K6): the measured IPO base and the Focus Zone record —
            # both filled in the post-candle pass below (keys declared here so
            # EVERY row carries the columns; the packer takes cols from rows[0]).
            "ipoBase": None,
            "fz": None,
            # Hero-map §4.2: declared HERE as well as in PLAN_ROW_FIELDS, because the
            # columnar packer takes its cols from rows[0].keys() and rows[0] can be an
            # ETF / underlying row that the post-loop stamp SKIPS (measured
            # 2026-09-26: "entryStyle" and "styleNote" survived, "entryPriceE2" was
            # dropped, for exactly that reason). Declared on every row = no surprises.
            "entryStyle": None,
            "entryPriceE2": None,
            "styleNote": None,
            # V1 §2.1 per-setup trade plan (nulls on every row that owns none — the
            # columnar packer takes cols from rows[0].keys(), so the keys must exist).
            "planFamily": (None if underlying else plan["planFamily"]),
            "planPivot": (None if underlying else plan["planPivot"]),
            "planStop": (None if underlying else plan["planStop"]),
            "planTarget": (None if underlying else plan["planTarget"]),
            # P3-61 (addendum §2.3): the ladder's per-row fields.
            "targetSource": (None if underlying else plan["targetSource"]),
            "overheadR": (None if underlying else plan["overheadR"]),
            "rrShortfall": (None if underlying else plan["rrShortfall"]),
            "targetFlag": (None if underlying else plan["targetFlag"]),
            "targetReason": (None if underlying else plan.get("targetReason")),
            "caSuspect": (None if underlying else plan.get("caSuspect")),
            "patternName": (None if underlying else plan["patternName"]),
            "planNote": (None if underlying else plan["planNote"]),
            "listedSessions": listed_sessions,
            # C4: filled right after the row is appended (the Q line's score @ n/8);
            # the keys are declared here so EVERY row carries the column.
            "qScore": None,
            "qCoverage": None,
            # C5: per-symbol ASM surveillance stage (filled from the evidence store
            # after the loop; the source carries LTASM/STASM only — absent = absent)
            "survStage": None,
            "survDate": None,
        })

        # G33-CONF / C4: confidence over the factors actually PRESENT. A missing input
        # (delivery, catalyst, base, liquidity, …) is absent from numerator AND
        # denominator — it never earns the old neutral 0.3. qCoverage counts the
        # present factors (n of 8) for the card's `Q score @n/8` line.
        conf_factors = {}
        if rs63_pp is not None:
            conf_factors["rs_strength"] = min(1.0, max(0.0, rs63_pp / 80))  # RS pp vs market median
        if rvol20 is not None:
            conf_factors["volume"] = min(1.0, max(0.0, (rvol20 - 0.5) / 2.5))
        if adtv_cr is not None:
            conf_factors["liquidity"] = min(1.0, max(0.0, adtv_cr / 20))
        if pub_base_hi and pub_base_lo and close > 0:
            conf_factors["base_quality"] = max(0.0, 1 - (pub_base_hi - pub_base_lo) / close * 100 / 35)
        if len(s["closes"]) >= 50:  # a 50DMA must exist for the trend read to be an observation
            conf_factors["trend"] = (0.6 if above_50dma else 0.0) + (0.4 if above_200dma else 0.0)
        if d_rat is not None:
            conf_factors["delivery"] = min(1.0, max(0.0, (d_rat - 0.5) / 1.0))
        if rng_day > 0:  # a locked day has no close-strength observation
            conf_factors["close_strength"] = min(1.0, max(0.0, cl_range_val / 0.8))
        if ep_catalyst:
            conf_factors["catalyst"] = (1.0 if ep_catalyst.get("type") in ("RESULTS", "DELAYED_RESULTS") else 0.5)

        raw_score, q_coverage, _conf_present = renormalised_confidence(conf_factors)
        confidence = int(min(100, max(0, round(raw_score))))

        rows[-1]["confidence"] = confidence
        rows[-1]["qScore"] = confidence      # C4: the card's Q line (score @ n/8)
        rows[-1]["qCoverage"] = q_coverage
        # Every factor keeps its key: value when observed, null when not.
        rows[-1]["confFactors"] = {k: (round(conf_factors[k], 2) if k in conf_factors else None)
                                   for k in CONF_WEIGHTS}
        # regime_mult applied post-loop (same for all rows)

    # Compute cross-sectional RS20 and RS63 percentiles
    all_rs20 = [r["rs20"] for r in rows if r["rs20"] is not None]
    if all_rs20:
        for r in rows:
            if r["rs20"] is not None:
                r["rs20Pctile"] = round(100.0 * sum(1 for x in all_rs20 if x < r["rs20"]) / len(all_rs20), 1)
            else:
                r["rs20Pctile"] = None

    if all_rs63:
        for r in rows:
            if r["rs63"] is not None:
                r["rs63Pctile"] = round(100.0 * sum(1 for x in all_rs63 if x < r["rs63"]) / len(all_rs63), 1)
            else:
                r["rs63Pctile"] = None

    # Compute Thematic Aggregations across Sub-Industry, Industry, and Sector
    by_sub = defaultdict(list)
    by_ind = defaultdict(list)
    by_sec = defaultdict(list)
    for r in rows:
        if not r["etf"] and r["sub"] != UNMAPPED:
            by_sub[r["sub"]].append(r)
            by_ind[r["ind"]].append(r)
            by_sec[r["sector"]].append(r)

    def compute_theme_group(group_dict: dict[str, list[dict]], grain_name: str) -> list[dict]:
        res = []
        for name, items in group_dict.items():
            n = len(items)
            c_vals = [x["c"] for x in items]
            med_c = float(np.median(c_vals)) if c_vals else 0.0
            pos = sum(1 for x in c_vals if x > 0)
            breadth_pct = round(100.0 * pos / n, 1) if n > 0 else 0.0

            turn_cr = round(sum(x["t"] for x in items), 1)
            adtv_tot = round(sum((x["adtvCr"] or 0) for x in items), 1)
            adtv_cov = sum(1 for x in items if x["adtvCr"] and x["adtvCr"] >= 2.0)

            valid_vols = [x["rvol20"] for x in items if x["rvol20"] is not None]
            theme_rvol = round(float(np.median(valid_vols)), 2) if valid_vols else 1.0

            rs20_vals = [x["rs20"] for x in items if x["rs20"] is not None]
            grp_rs = float(np.median(rs20_vals)) if rs20_vals else 0.0

            rs63_vals = [x["rs63"] for x in items if x["rs63"] is not None]
            med_rs63 = float(np.median(rs63_vals)) if rs63_vals else 0.0

            rel_1d_vals = [x["c"] - mkt_comp.get(1, 0.0) for x in items]
            med_rel_1d = float(np.median(rel_1d_vals)) if rel_1d_vals else 0.0
            rank_cov_1d = finite_member_count(x.get("c") for x in items)
            if not mkt_comp_rank_coverage.get(1):
                rank_cov_1d = 0

            rel_5d_vals = [
                compound_series(data_by_sym[x["s"]]["changes"], 5) - mkt_comp.get(5, 0.0)
                for x in items
                if x["s"] in data_by_sym and compound_series(data_by_sym[x["s"]]["changes"], 5) is not None
            ]
            med_rel_5d = float(np.median(rel_5d_vals)) if rel_5d_vals else 0.0
            rank_cov_5d = finite_member_count(
                compound_series(data_by_sym[x["s"]]["changes"], 5)
                for x in items if x["s"] in data_by_sym
            ) if mkt_comp_rank_coverage.get(5) else 0

            rank_cov_20d = finite_member_count(rs20_vals)
            rank_cov_63d = finite_member_count(rs63_vals)

            rvol_vals = [x["rvol20"] for x in items if x["rvol20"] is not None]
            med_rvol = float(np.median(rvol_vals)) if rvol_vals else None

            reactors = [x["reactor"] for x in items if x["reactor"] is not None]
            med_reactor = float(np.median(reactors)) if reactors else 1.0

            setup_cnt = sum(len(x.get("setups", [])) for x in items)

            # Concentration warning: top 2 members contribution to positive return
            items_pos_c = sorted([x["c"] for x in items if x["c"] > 0], reverse=True)
            tot_gain = sum(items_pos_c)
            concentration = "led by 2 members" if (len(items_pos_c) >= 3 and tot_gain > 0 and (sum(items_pos_c[:2]) / tot_gain) > 0.60) else None

            # Thematic Flow Score: combining RS, volume expansion, breadth thrust, and institutional reactor
            rvol_component = (theme_rvol - 1.0) * 15.0 if theme_rvol is not None else 0.0
            score = round(grp_rs * 0.4 + rvol_component + (breadth_pct - 50.0) * 0.2 + (med_reactor - 1.0) * 10.0, 2)

            state = "LOW_SAMPLE" if n < 4 else ("LEADING" if grp_rs >= 2.0 and breadth_pct >= 65 and (theme_rvol or 1.0) >= 1.2 else ("EMERGING" if grp_rs > 0 and (theme_rvol or 1.0) >= 1.0 else ("FADING" if grp_rs < -2.0 else "NEUTRAL")))

            # Group burst: count/tail statistics over ALL members (the medians above
            # are what hid the 2026-09-25 Sugar burst). See compute_group_burst.
            _grp_burst = compute_group_burst(items, eligible_n=adtv_cov)

            # Burst overrides FADING but never LEADING. A group can genuinely be
            # extended and fading over 20 days while setting up over 4, and the
            # burst evidence is strictly newer than grp_rs — but if a group already
            # satisfies the LEADING test there is nothing for burst to add, so it
            # keeps its name and the burst fields ride alongside it. Deliberately
            # NOT folded into `score`: score feeds the ranking, and this metric is
            # unvalidated, so it must not move any ordering until it is backtested.
            burst_state = _grp_burst.get("burstState")
            if burst_state == "BURST" and state != "LEADING":
                state = "BURST"

            res.append({
                "name": name,
                "grain": grain_name,
                "sector": items[0]["sector"],
                "ind": items[0]["ind"],
                "count": n,
                "turnoverCr": turn_cr,
                "themeRvol": theme_rvol,
                "adtvCoverage": f"{adtv_cov}/{n}",
                "medianC": round(med_c, 2),
                "breadth": breadth_pct,
                "groupRs": round(grp_rs, 2),
                "medianRel1d": round(med_rel_1d, 2),
                "medianRel5d": round(med_rel_5d, 2),
                "medianRel20d": round(grp_rs, 2),
                "medianRel63d": round(med_rs63, 2),
                # S-15 cross-window rank inputs use actual finite-member counts;
                # existing median fallbacks/ranks/state fields remain untouched.
                "rankCoverage1d": rank_cov_1d,
                "rankCoverage5d": rank_cov_5d,
                "rankCoverage20d": rank_cov_20d,
                "rankCoverage63d": rank_cov_63d,
                "medianRvol": round(med_rvol, 2) if med_rvol is not None else None,
                "adtvSum": adtv_tot,
                "nEligible": adtv_cov,
                "setupCount": setup_cnt,
                "reactor": round(med_reactor, 1),
                "score": score,
                "state": state,
                "concentration": concentration,
                "rankRs63": None,
                "rankRs20": None,
                "rankDelta5d": None,
                "stateToken": "—",
                # Burst block (see compute_group_burst). Counts are over ALL members;
                # burstNEligible is the liquidity-clearing subset, reported so a
                # 15-of-28 burst can never again be read as a 13-member statistic.
                "burstN": _grp_burst["burstN"],
                "burstMinFire": _grp_burst["burstMinFire"],
                "thrustN": _grp_burst["thrustN"],
                "flowUpFrac": _grp_burst["flowUpFrac"],
                "burstP90": _grp_burst["burstP90"],
                "burstMax": _grp_burst["burstMax"],
                "burstScore": _grp_burst["burstScore"],
                "burstState": _grp_burst["burstState"],
                "burstNMembers": _grp_burst["burstNMembers"],
                "burstNEligible": _grp_burst["burstNEligible"],
                "burstNRvol": _grp_burst["burstNRvol"],
                "burstValidated": False,
            })

        # Rank by RS63 and RS20
        res.sort(key=lambda x: -x["medianRel63d"])
        for idx, t in enumerate(res):
            t["rankRs63"] = idx + 1

        res.sort(key=lambda x: -x["medianRel20d"])
        for idx, t in enumerate(res):
            t["rankRs20"] = idx + 1

        return res

    sub_themes = compute_theme_group(by_sub, "sub_industry")
    ind_themes = compute_theme_group(by_ind, "industry")
    sec_themes = compute_theme_group(by_sec, "sector")
    # Separate current-session cross-sectional ranks from legacy rankRs* and
    # dated rankHistory. The helper only adds windowRanks display metadata.
    assign_window_ranks(sub_themes)
    assign_window_ranks(ind_themes)
    assign_window_ranks(sec_themes)

    # G20 / S-15: dated sub-industry rank history. Legacy snapshots lack a
    # persisted universe manifest, so keep their observed ranks as unverified
    # points but never infer a quartile/persistence denominator from row count.
    history_themes_dir = HERE / "history" / "themes"
    rank_sessions = [d.isoformat() for d in dates if d <= session_day]
    rank_sessions = rank_sessions[-12:]
    rank_snapshot_rows: dict[str, list[dict] | None] = {}
    known_incomplete_rank_days: set[str] = set()
    for day in rank_sessions:
        if day >= session_day.isoformat():
            continue
        snapshot_path = history_themes_dir / f"{day}.parquet"
        if not snapshot_path.is_file():
            rank_snapshot_rows[day] = None
            continue
        try:
            snapshot_digest = hashlib.sha256(snapshot_path.read_bytes()).hexdigest().upper()
            if KNOWN_INCOMPLETE_THEME_SNAPSHOT_SHA256.get(day) == snapshot_digest:
                known_incomplete_rank_days.add(day)
            rank_snapshot_rows[day] = pd.read_parquet(snapshot_path).to_dict(orient="records")
        except Exception as _exc:
            print(f"[warn] G20 rank snapshot {day}: {_exc}", file=sys.stderr)
            rank_snapshot_rows[day] = []

    sub_names = [str(t.get("name") or "").strip() for t in sub_themes]
    sub_rank_values = [t.get("rankRs63") for t in sub_themes]
    sub_member_count = sum(int(t.get("count") or 0) for t in sub_themes)
    partition_mapped = sum(1 for r in rows if not r.get("etf") and r.get("sub") != UNMAPPED)
    partition_unmapped = sum(1 for r in rows if not r.get("etf") and r.get("sub") == UNMAPPED)
    partition_etfs = sum(1 for r in rows if r.get("etf"))
    expected_mapped_pairs: set[tuple[str, str]] = set()
    expected_mapped_rows: list[tuple[str, str]] = []
    input_duplicates: set[str] = set()
    input_source_ok = False
    try:
        source_df = pd.read_csv(path, encoding="utf-8-sig")
        source_df.columns = [str(c).strip() for c in source_df.columns]
        required = {"SYMBOL", "SERIES", "PREV_CLOSE", "CLOSE_PRICE"}
        if required <= set(source_df.columns):
            source_df = source_df[source_df["SERIES"].astype(str).str.strip().isin(SERIES_KEEP)].copy()
            source_df["PREV_CLOSE"] = pd.to_numeric(source_df["PREV_CLOSE"], errors="coerce")
            source_df["CLOSE_PRICE"] = pd.to_numeric(source_df["CLOSE_PRICE"], errors="coerce")
            source_df = source_df[source_df["PREV_CLOSE"].notna() & (source_df["PREV_CLOSE"] > 0) & source_df["CLOSE_PRICE"].notna()]
            source_symbols = [str(v).strip().upper() for v in source_df["SYMBOL"]]
            input_duplicates = {sym for sym, count in Counter(source_symbols).items() if count > 1}
            for sym in source_symbols:
                label = labels.get(sym, "")
                if sym in etfs or not label or label == UNMAPPED:
                    continue
                canon_key, _meta = resolve_tree_meta(tree, label)
                sub_name = canon_key or label
                if sub_name and sub_name != UNMAPPED:
                    expected_mapped_rows.append((sym, sub_name))
                    expected_mapped_pairs.add((sym, sub_name))
            input_source_ok = not input_duplicates and len(expected_mapped_rows) == len(expected_mapped_pairs)
    except Exception as _exc:
        print(f"[warn] G20 independent current mapped-universe crosscheck: {_exc}", file=sys.stderr)
    builder_mapped_pairs = {
        (str(r.get("s") or "").strip().upper(), str(r.get("sub") or ""))
        for r in rows if not r.get("etf") and r.get("sub") != UNMAPPED
    }
    mapped_pair_parity = input_source_ok and expected_mapped_pairs == builder_mapped_pairs
    rank_values_valid = all(
        isinstance(v, (int, float, np.integer, np.floating)) and math.isfinite(float(v)) and float(v).is_integer()
        for v in sub_rank_values
    )
    rank_source_complete = (
        bool(sub_names)
        and all(sub_names)
        and len(set(sub_names)) == len(sub_names)
        and sub_member_count == partition_mapped
        and len(builder_mapped_pairs) == partition_mapped
        and partition_mapped + partition_unmapped + partition_etfs == len(rows)
        and mapped_pair_parity
        and bool(dates) and session_day == dates[-1]
        and rank_values_valid
        and sorted(int(v) for v in sub_rank_values) == list(range(1, len(sub_themes) + 1))
    )
    rank_universe = {
        "grain": "sub_industry",
        "rankMethod": "medianRel63d_desc_v1",
        "rankUniverseSize": len(sub_themes),
        "rankUniverseHash": rank_universe_hash(sub_names),
        "sourcePartitionComplete": rank_source_complete,
        "sourceInput": path.name,
        "inputMappedRows": len(expected_mapped_rows),
        "builderMappedRows": len(builder_mapped_pairs),
        "mappedMembershipMatch": mapped_pair_parity,
        "duplicateInputSymbols": len(input_duplicates),
        "partitionRows": {
            "themeMembers": sub_member_count,
            "mapped": partition_mapped,
            "unmapped": partition_unmapped,
            "etf": partition_etfs,
            "traded": len(rows),
        },
        "coverageBasis": "independent raw-session CSV filter and mapped symbol/sub-industry parity plus mapped/unmapped/ETF conservation; not a broader exchange-listing claim",
    }
    rank_histories = build_subindustry_rank_history(
        rank_sessions,
        rank_snapshot_rows,
        [{"name": t.get("name"), "rankRs63": t.get("rankRs63")} for t in sub_themes],
        expected_names_by_date={session_day.isoformat(): sorted({name for _sym, name in expected_mapped_pairs})},
        session_date=session_day.isoformat(),
        limit=12,
        current_source_complete=rank_source_complete,
        known_incomplete_dates=known_incomplete_rank_days,
    )
    for t in sub_themes:
        history = rank_histories.get(t["name"], {})
        t.update(history)
        t["subIndustryRankPersist"] = history.get("rankPersist")
        points = history.get("rankHistory") or []
        t["rankHistoryDelta5ObservedSessions"] = None
        if len(points) >= 6 and points[-1].get("coverageStatus") == "complete" and points[-6].get("coverageStatus") == "complete":
            current_rank, prior_rank = points[-1].get("rank"), points[-6].get("rank")
            if current_rank is not None and prior_rank is not None:
                t["rankHistoryDelta5ObservedSessions"] = int(prior_rank - current_rank)
        t["rankHistoryStateToken"] = None

    # Compatibility inputs continue to feed ranking/order consumers unchanged.
    # They are distinct from the provenance-aware dated-history fields above.
    apply_legacy_theme_rank_context(sub_themes, ind_themes, sec_themes, history_themes_dir)

    theme_ranks = {t["name"]: idx + 1 for idx, t in enumerate(sub_themes)}

    breadth, regime = compute_breadth_and_regime(dates, data_by_sym, sector_of)
    rrg_data = compute_rrg(dates, data_by_sym, sector_of)

    # ── Row-level group-burst stamp ───────────────────────────────────────────
    # Keyed off the FINE grain (sub-industry, falling back to industry then sector)
    # because that is where a burst is actually localised: on 2026-09-25 the Sugar
    # sub-industry burst while its parent FMCG sector and its parent
    # "Agricultural Food & other Products" industry did not. Falls back so a row whose
    # sub is missing still gets its group's read rather than null.
    # `by_sub`/`by_ind`/`by_sec` hold the same row dicts that `rows` does, and
    # compute_theme_group only reads them, so stamping here mutates the payload rows.
    _burst_theme_by_sym: dict[str, dict] = {}
    for _grain_key, _grain_themes in (("sub", sub_themes), ("ind", ind_themes), ("sector", sec_themes)):
        for _t in _grain_themes:
            for _r in by_sub.get(_t["name"], []) if _grain_key == "sub" else (
                    by_ind.get(_t["name"], []) if _grain_key == "ind" else by_sec.get(_t["name"], [])):
                _burst_theme_by_sym.setdefault(_r["s"], _t)
    for _r in rows:
        _t = _burst_theme_by_sym.get(_r["s"])
        if _t is None:
            _r.update({"grpBurst": None, "grpBurstN": None, "grpBurstOf": None,
                       "grpBurstMinFire": None, "grpBurstScore": None,
                       "grpBurstTheme": None, "grpBurstGrain": None, "grpBurstValidated": False})
            continue
        _r.update({
            "grpBurst": _t.get("burstState"),
            "grpBurstN": _t.get("burstN"),
            "grpBurstOf": _t.get("burstNMembers"),
            "grpBurstMinFire": _t.get("burstMinFire"),
            "grpBurstScore": _t.get("burstScore"),
            "grpBurstTheme": _t.get("name"),
            "grpBurstGrain": _t.get("grain"),
            "grpBurstValidated": False,
        })
    _n_grp_burst_rows = sum(1 for _r in rows if _r.get("grpBurst") == "BURST")
    print(f"[burst] group burst state: {sum(1 for t in sub_themes if t.get('burstState') == 'BURST')} "
          f"sub-industries, {sum(1 for t in ind_themes if t.get('burstState') == 'BURST')} industries, "
          f"{sum(1 for t in sec_themes if t.get('burstState') == 'BURST')} sectors; "
          f"{_n_grp_burst_rows} rows carry grpBurst=BURST (NOT VALIDATED — display only, moves no ranking)")

    # Conviction & Risk metrics across active rows
    med_rvol = round(float(np.median([r["rvol20"] for r in rows if r.get("rvol20") is not None])), 2) if rows else 1.0
    surge_count = sum(1 for r in rows if r.get("rvol20") is not None and r["rvol20"] >= 2.0)
    med_atrp = round(float(np.median([r["atrp20"] for r in rows if r.get("atrp20") is not None])), 2) if rows else 3.0
    vol_state = "wide + falling" if regime.get("breadthSlope5d", 0) < 0 else "narrow + rising"

    regime["medRvol"] = med_rvol
    regime["surgeCount"] = surge_count
    regime["medAtrp"] = med_atrp
    regime["volState"] = vol_state

    # Hero-map spec §4.2/§4.4: stamp the entry style onto every planned row NOW that
    # the regime is known. It must be a post-loop pass, not inside the row builder:
    # compute_breadth_and_regime() runs AFTER the row loop (measured 2026-09-26), so
    # the style is unknown while rows are being built. This is the same shape as the
    # existing regime_mult post-loop pass. Without it the payload carried
    # "entryStyle" zero times and the Tier D style line had no text.
    _regime_label = regime.get("label") or regime.get("name") or regime.get("regime")
    _stamped = 0
    for _r in rows:
        if _r.get("etf") or _r.get("underlying"):
            continue
        before = _r.get("entryStyle")
        stamp_entry_style(_r, _regime_label)
        if before is None and _r.get("entryStyle") is not None:
            _stamped += 1
    print(f"entry style: regime={_regime_label} default={default_entry_style(_regime_label)} "
          f"stamped {_stamped} of {sum(1 for r in rows if r.get('planPivot') is not None)} planned rows")

    # G59: market-level abnormal-activity roll-up (reactor elevation slice 4).
    # Direction split uses the G56 behavioural resolution; industries ranked by
    # median score (G17 map, min 5 scored members). Chartered language:
    # 'abnormal activity' — never institutional identity claims.
    _surge_rows = [r for r in rows if r.get("reactorSurge") and not r.get("etf")]
    _dir_counts = {"ACCUM": 0, "DIST": 0, "UNRESOLVED": 0}
    for _r in _surge_rows:
        _d = _r.get("reactorDir")
        if _d in _dir_counts:
            _dir_counts[_d] += 1
    _ind_scores = defaultdict(list)
    for _r in rows:
        if _r.get("reactor") is not None and not _r.get("etf") and _r.get("ind"):
            _ind_scores[_r["ind"]].append(float(_r["reactor"]))
    _ind_meds = [
        {"ind": _ind, "med": round(float(np.median(_vals)), 1), "n": len(_vals)}
        for _ind, _vals in _ind_scores.items() if len(_vals) >= 5
    ]
    _ind_meds.sort(key=lambda x: x["med"], reverse=True)
    activity_roll = {
        "count": len(_surge_rows),
        "accum": _dir_counts["ACCUM"],
        "dist": _dir_counts["DIST"],
        "unres": _dir_counts["UNRESOLVED"],
        "topIndustries": _ind_meds[:3],
        "traded": len(rows),
    }
    _top_ind_txt = (f"busiest: {activity_roll['topIndustries'][0]['ind']}"
                    if activity_roll["topIndustries"] else "no industry concentration")
    activity_str = (f"{activity_roll['count']} ({activity_roll['accum']}A/{activity_roll['dist']}D)"
                    f" · {_top_ind_txt}")

    # Empirical Base Rates from Snapshot Store
    history_dir = HERE / "history"
    base_rate_info = compute_empirical_base_rates(
        history_dir, regime.get("regime", "CHOP"), regime.get("substate", "CHOP_BALANCED"), regime.get("slopeWord", "stable")
    )

    # Build Beginner V3 S1 Tonight Summary Object (DESIGN_BEGINNER_V3.md §4)
    adv_count = sum(1 for r in rows if r["c"] > 0)
    dec_count = sum(1 for r in rows if r["c"] < 0)
    med_ret = float(np.median([r["c"] for r in rows])) if rows else 0.0
    pct_adv = round(100.0 * adv_count / max(1, len(rows)))

    if regime.get("regime") == "BULL":
        weather_status = "Good conditions"
        weather_badge_class = "good"
    elif regime.get("regime") == "BEAR":
        weather_status = "Danger"
        weather_badge_class = "danger"
    else:
        weather_status = "Wait-and-see"
        weather_badge_class = "wait"
    # W15-D1: the three regime "win rate" sentences here were invented (the
    # calibrated store says n=0 for most states) — render the measured
    # displayText from compute_empirical_base_rates() instead. No advice.
    weather_consequence = base_rate_info.get(
        "displayText",
        "Insufficient measured history for this regime state — no rate quoted.",
    )

    valid_sec_themes = [st for st in sec_themes if not st["name"].startswith("(") and st["name"] != "Exchange Traded Funds"]
    top_up_secs = sorted(valid_sec_themes, key=lambda x: -x.get("groupRs", 0.0))[:3]
    top_dn_secs = sorted(valid_sec_themes, key=lambda x: x.get("groupRs", 0.0))[:3]

    top_sec_name = top_up_secs[0]["name"] if top_up_secs else "Leading sectors"
    standout_fact = f"{top_sec_name} showed the strongest relative strength, {top_up_secs[0].get('groupRs', 0.0):+.1f} against the market, with institutional volume participation." if top_up_secs else "Market participation remained selective."

    headline_text = (
        f"Indian equities closed in a {weather_status.lower()} session today with the universe median returning {med_ret:+0.2f}%. "
        f"{adv_count} stocks advanced while {dec_count} declined ({pct_adv}% of the market rising). "
        f"{top_sec_name} led the market action, while {top_dn_secs[0]['name'] if top_dn_secs else 'lagging groups'} saw profit-taking. "
        f"{standout_fact}"
    )

    unusual_vol_count = sum(1 for r in rows if (r.get("rvol20") or 0) >= 2.0)
    pp_count = sum(1 for r in rows if r.get("pp"))
    tight_count = sum(1 for r in rows if r.get("tight"))
    # W15-D2: was [:8] of an unsorted list (alphabetical picks). Rank by
    # RS63 percentile x capped relative volume. (Handoff formula also had a
    # theme_weight factor — no theme-weight field exists on rows; noted.)
    def _d2_key(r):
        rs = r.get("rs63Pctile")
        rv = r.get("rvol20")
        return (rs if rs is not None else 0.0) * min(rv if rv is not None else 0.0, 4.0)

    new_setups = sorted(
        (r for r in rows if r.get("setups") and r.get("hist", 0) >= 15),
        key=_d2_key, reverse=True,
    )[:8]

    s1_data = {
        "headline": headline_text,
        "weatherStatus": weather_status,
        "weatherBadgeClass": weather_badge_class,
        "weatherConsequence": weather_consequence,
        "breadthAdvRatio": f"{round(pct_adv / 10)} of every 10 stocks rising ({adv_count} adv / {dec_count} dec)",
        "topSectorText": f"{top_sec_name} ({top_up_secs[0].get('groupRs', 0.0):+0.1f} vs market)" if top_up_secs else "—",
        "unusualCount": unusual_vol_count,
        "ppCount": pp_count,
        "tightCount": tight_count,
        "topUpSectors": [{"name": s["name"], "rs": s.get("groupRs", 0.0), "to": round(s.get("turnoverCr", 0))} for s in top_up_secs],
        "topDnSectors": [{"name": s["name"], "rs": s.get("groupRs", 0.0), "to": round(s.get("turnoverCr", 0))} for s in top_dn_secs],
        "newSetups": [
            {
                "s": r["s"],
                "px": r["px"],
                "c": r["c"],
                "setups": r["setups"],
                "sector": r["sector"],
                "rmv": r.get("rmv"),
                "baseHi": r.get("baseHi"),
                "baseLo": r.get("baseLo"),
                "epCatalyst": r.get("epCatalyst"),
                "isNew": bool(r.get("isNew")),
            } for r in new_setups
        ]
    }

    # Universal CANDLE_WINDOW_BARS-session OHLCV binary buffer for all active stocks
    # G63: TTM Squeeze + RME — stable-schema pre-pass so EVERY row carries the fields
    # (the packer's cols come from rows[0].keys(); availability is a value, not a schema
    # accident). Filled per row inside the candle pass below.
    g63_defaults(rows)
    # G65: Weinstein stage + normalized RME + WIB/3WTC weekly flags — same stable-schema
    # pre-pass contract (every row carries every G65 key, so the packer's cols cover them).
    g65_defaults(rows)
    candle_vals = []
    candle_index = {}
    bar_offset = 0

    for r_item in rows:
        sym = r_item["s"]
        s_data = data_by_sym.get(sym)
        if not s_data or not s_data.get("closes"):
            continue
        n_c = min(CANDLE_WINDOW_BARS, len(s_data["closes"]))
        if n_c == 0:
            continue
        candle_index[sym] = [bar_offset, n_c]
        bar_offset += n_c
        for idx in range(-n_c, 0):
            o_val = s_data["opens"][idx] if ("opens" in s_data and len(s_data["opens"]) > abs(idx)) else s_data["closes"][idx]
            o_int = int(round(o_val * 100))
            h_int = int(round(s_data["highs"][idx] * 100))
            l_int = int(round(s_data["lows"][idx] * 100))
            c_int = int(round(s_data["closes"][idx] * 100))
            v_int = max(0, min(int(s_data["volumes"][idx]), 2147483640))
            candle_vals.extend([o_int, h_int, l_int, c_int, v_int])

        # G62: RMV smoothed series + structural tight zones for the drawer chart.
        # rmvS is aligned oldest→newest to the SAME n_c-session window as the candle
        # buffer above (so rmvS[i] pairs with candle i), INT 0-100, null for warmup.
        # rmvS0 names that window's first date. Zones come from the full smoothed
        # series (they carry their own dates) and never raise on short history.
        try:
            sm_series = compute_rmv_series(s_data.get("opens"), s_data["highs"],
                                           s_data["lows"], s_data["closes"])
            tail = sm_series[-n_c:]
            if len(tail) < n_c:
                tail = [None] * (n_c - len(tail)) + tail
            r_item["rmvS"] = [None if v is None else int(round(v)) for v in tail]
            s_dates = s_data.get("dates") or []
            r_item["rmvS0"] = _iso10(s_dates[-n_c]) if len(s_dates) >= n_c else None
            r_item["rmvZones"] = extract_tight_zones(sm_series, s_data["highs"],
                                                     s_data["lows"], s_dates)
            # C7.1 (uplift 2026-09-23): the RAW RMV over the SAME n_c window (ints 0-100,
            # null in warm-up — the annotation rules read THIS, not the smoothed series)
            # + the full-history 10/20/50 EMAs (price units, 2dp, window tail) so the
            # chart draws the builder's own lines instead of the client fallback.
            try:
                raw_series = compute_rmv_raw_series(s_data.get("opens"), s_data["highs"],
                                                    s_data["lows"], s_data["closes"])
                r_tail = raw_series[-n_c:]
                if len(r_tail) < n_c:
                    r_tail = [None] * (n_c - len(r_tail)) + r_tail
                r_item["rmvR"] = [None if v is None else int(round(v)) for v in r_tail]
                closes_all = s_data["closes"]
                for _span, _key in ((10, "ema10S"), (20, "ema20S"), (50, "ema50S")):
                    _e = compute_ema_series(closes_all, _span)
                    _et = _e[-n_c:]
                    if len(_et) < n_c:
                        _et = [None] * (n_c - len(_et)) + _et
                    r_item[_key] = [None if v is None else round(v, 2) for v in _et]
            except Exception as _exc_c7:  # noqa: BLE001 — a chart series must never fail the build
                print(f"[warn] C7 raw/EMA series {sym}: {_exc_c7}", file=sys.stderr)
                r_item["rmvR"], r_item["ema10S"], r_item["ema20S"], r_item["ema50S"] = None, None, None, None
        except Exception as _exc:  # noqa: BLE001 — a chart series must never fail the build
            print(f"[warn] G62 RMV series {sym}: {_exc}", file=sys.stderr)
            r_item["rmvS"], r_item["rmvS0"], r_item["rmvZones"] = None, None, []
            r_item["rmvR"], r_item["ema10S"], r_item["ema20S"], r_item["ema50S"] = None, None, None, None

        # G63: TTM Squeeze state string for this SAME n_c-session window (sqzS[i] pairs with
        # candle i, oldest → newest) + today's squeeze/release/momentum, and the RME extension
        # from the 10-EMA in ADR20 units. Wrapped: G63 must never fail the build.
        try:
            apply_g63_fields(r_item, s_data, n_c)
        except Exception as _exc:  # noqa: BLE001 — G63 fields must never fail the build
            print(f"[warn] G63 SQZ/RME {sym}: {_exc}", file=sys.stderr)
            r_item["sqzS"], r_item["sqzOn"], r_item["sqzRel"], r_item["sqzMom"] = None, None, False, None
            r_item["ext10Adr"], r_item["ext10Pct"] = None, None
            r_item["ext10Note"] = "G63 computation failed"

        # G65: Weinstein stage (+ since/checks) + normalized RME (rme250/rme100) + the
        # WIB / 3WTC weekly flags, all on the SAME n_c-session window as sqzS (wStageS[i] /
        # wibS[i] / wtc3S[i] pair with candle i, oldest → newest). Wrapped: G65 must never
        # fail the build — a broken row degrades to nulls + a named reason.
        try:
            apply_g65_fields(r_item, s_data, n_c)
        except Exception as _exc:  # noqa: BLE001 — G65 fields must never fail the build
            print(f"[warn] G65 STAGE/RME {sym}: {_exc}", file=sys.stderr)
            for _f in G65_FIELDS:
                r_item[_f] = None
            r_item["wStageNote"] = "G65 computation failed"
            r_item["rmeNote"] = "G65 computation failed"

    raw_arr = np.array(candle_vals, dtype=np.int32)
    candle_comp = gzip.compress(raw_arr.tobytes(), compresslevel=9)
    candle_b64 = base64.b64encode(candle_comp).decode("ascii")
    # fable: memory — candle_vals is a list of ~1.7M separate ints (~60 MB) and raw_arr /
    # candle_comp are only stepping stones to candle_b64; none is read again (grep-verified).
    del candle_vals, raw_arr, candle_comp

    # ── PART K · the Focus Zone pass (P3-04 K1.2/K1, P3-05 K2/K4, P3-06 K6) ───
    # Runs AFTER the candle pass so every row carries sqzOn / rmvS / the candle
    # window. It measures the IPO base (K1.2) on OUR series from the listing
    # session, computes the K2 status, ranks and caps the zone (K4), writes
    # row.fz for the zone members and appends the K6 log — once per (date, sym).
    #
    # 2026-09-23 (the zone drift the FZ probe caught): fz_status reads the candle
    # window as `_highs`/`_lows`/`_closes`, exactly like the UI's fzStatus reads
    # row.candles. Those three keys were never populated, so rules 1 (Breakout
    # today), 3 (VCP), 5 (Coiling) and 8 (Pulling back) could never fire in the
    # builder while the UI's ladder fired them — the builder's zone ranked a
    # "Breakout today" name at "Potential delayed EP" priority. The window is the
    # same n_c-session tail the candle buffer ships (the UI's row.candles), so
    # the two ladders now read the same bars.
    fz_regime_name = regime.get("regime") if isinstance(regime, dict) else None
    _fz_ipo_measured = 0
    for r_item in rows:
        if r_item.get("etf"):
            continue
        sym = r_item["s"]
        s_data = data_by_sym.get(sym)
        if not s_data or not s_data.get("closes"):
            continue
        # K2: the candle window fz_status measures on (the payload's own candles).
        # P3-71: MUST track CANDLE_WINDOW_BARS — the comment above is the invariant
        # (the UI's fzStatus reads the shipped candle buffer), so this window is the
        # same one the buffer ships, not a second opinion.
        _n_fz = min(CANDLE_WINDOW_BARS, len(s_data["closes"]))
        r_item["_highs"] = s_data["highs"][-_n_fz:]
        r_item["_lows"] = s_data["lows"][-_n_fz:]
        r_item["_closes"] = s_data["closes"][-_n_fz:]
        # K1.2: the IPO base, measured only for a name the builder flagged as an
        # IPO inside the cohort's 190-session cap (the RMV pine port is costly —
        # nothing else needs it).
        try:
            _ls = r_item.get("listedSessions")
            if r_item.get("ipo") is True and isinstance(_ls, (int, float)) \
                    and _ls <= FZ_RULES["ipoMaxListedSessions"] and listed.get(sym):
                _rmv_full = compute_rmv_series(s_data.get("opens"), s_data["highs"],
                                               s_data["lows"], s_data["closes"])
                r_item["ipoBase"] = fz_ipo_base(listed.get(sym), s_data, dates, curr_idx,
                                                r_item.get("adr20"), r_item.get("px"), _rmv_full)
                if r_item["ipoBase"]:
                    _fz_ipo_measured += 1
        except Exception as _exc:  # noqa: BLE001 — a base measurement never fails the build
            print(f"[warn] K1.2 ipo base {sym}: {_exc}", file=sys.stderr)
            r_item["ipoBase"] = None
        # the §2.5 entry state + the stop-width reading the common gates use
        try:
            r_item["_entryState"] = fz_entry_state(
                r_item.get("px"), r_item.get("planPivot"), r_item.get("adr20"), r_item.get("rvol20"),
                fz_regime_name, r_item.get("planFamily"), r_item.get("listedSessions"), r_item.get("setupAge"))
            _p, _s2 = r_item.get("planPivot"), r_item.get("planStop")
            if isinstance(_p, (int, float)) and isinstance(_s2, (int, float)) and _p > 0:
                _px_now = r_item.get("px")
                _entry_px = _px_now if (r_item["_entryState"] in ("extended", "chase") and isinstance(_px_now, (int, float))) else _p
                _bases = [x for x in (_entry_px, _px_now) if isinstance(x, (int, float)) and x > 0]
                # The card sizes a crossed trigger from the un-crossed re-arm (today's
                # high when it sits above the close). A stop that is more than 25% of
                # that level is the same refusal computeLevels prints.
                _hi = s_data["highs"][-1] if s_data.get("highs") else None
                if isinstance(_px_now, (int, float)) and _px_now > _p and isinstance(_hi, (int, float)) and _hi > _px_now:
                    _bases.append(_hi)
                _stop_pct = max(((_b - _s2) / _b) * 100.0 for _b in _bases) if _bases else None
                _adr = r_item.get("adr20")
                _wide = False
                if _stop_pct is not None and isinstance(_adr, (int, float)) and _adr > 0:
                    _normal = 3.5 if (r_item.get("ipo") is True or r_item.get("planFamily") in ("EP", "DELAYED_EP", "DAY1_EP")) else 2.5
                    _wide = (_stop_pct / _adr) > _normal
                if _stop_pct is not None and _stop_pct > 25.0:
                    r_item["_stopBand"] = "refuse"
                elif _wide:
                    r_item["_stopBand"] = "wide"
                else:
                    r_item["_stopBand"] = "normal"
            else:
                r_item["_stopBand"] = None
        except Exception as _exc:  # noqa: BLE001
            print(f"[warn] K1 gates {sym}: {_exc}", file=sys.stderr)
            r_item["_entryState"], r_item["_stopBand"] = None, None
    # K1/K2/K4: the zone, then row.fz for every member (the UI's re-verification
    # target — tools/fz_probe.cjs recomputes it from the payload's own fields).
    fz_zone_rec = fz_zone(rows, fz_regime_name)
    fz_explain_empty_cohorts(rows, fz_regime_name, fz_zone_rec)
    _fz_by_sym = {m["sym"]: m for m in fz_zone_rec["members"]}
    for r_item in rows:
        m = _fz_by_sym.get(r_item.get("s"))
        if m:
            r_item["fz"] = {"cohort": m["cohort"], "status": m["status"], "why": m["why"],
                            "rank": m.get("rank"), "trigger": m["pivot"], "stop": m["stop"],
                            "target": m["target"], "rs": m["rs"], "mods": m["mods"],
                            "zoneDay": m.get("zoneDay")}
    # K6: the log (design/data/focus_zone_log.jsonl), one row per (date, sym).
    fz_log_header = append_focus_zone_log(fz_zone_rec, session_day, HERE / FOCUS_ZONE_LOG_REL,
                                          persist=persist_state)
    print(f"focus zone: {len(fz_zone_rec['names'])} names of {len(fz_zone_rec['members'])} members "
          f"(cap {fz_zone_rec['cap']} in {fz_regime_name}), {fz_zone_rec['more']} behind the cap, "
          f"{_fz_ipo_measured} IPO bases measured, log +{fz_log_header.get('added')} "
          f"(n={fz_log_header.get('n')})")
    print(f"epEvent coverage: {ep_event_rows} rows of {len(rows)} carry a feed match, "
          f"filing range {_ep_feed_range}")

    # Part K: the temporary FZ keys must not become payload columns (the packer
    # takes cols from rows[0].keys()) — they were inputs to the zone pass only.
    for r_item in rows:
        r_item.pop("_entryState", None)
        r_item.pop("_stopBand", None)
        r_item.pop("_highs", None)
        r_item.pop("_lows", None)
        r_item.pop("_closes", None)

    # G17: industry-relative RS — the stock's 20d RS minus its own industry's median
    from collections import defaultdict as _ddict
    ind_rs = _ddict(list)
    for r in rows:
        if r.get("rs20") is not None:
            ind_rs[r.get("ind")].append(r["rs20"])
    ind_med = {k: float(np.median(v)) for k, v in ind_rs.items() if v}

    # Keep the legacy industry-level row field at its prior unavailable baseline;
    # the new provenance-aware sub-industry value is carried separately.
    theme_persist: dict[str, int] = {}
    subindustry_rank_persist = {t["name"]: t.get("rankPersist") for t in sub_themes}

    # G8: divergent strength — top-decile RS in a bottom-quartile industry
    # (advanced divergence trade — labelled, never served silently to beginners)
    ind_rank = {t["name"]: t.get("rankRs63") for t in ind_themes}
    for r in rows:
        _rp = r.get("rs63Pctile")
        _rk = ind_rank.get(r.get("ind"))
        r["divergent"] = bool(_rp is not None and _rp >= 90 and _rk is not None and _rk >= 45)
        r["themePersist"] = theme_persist.get(r.get("ind"))  # legacy industry-level field; source remains unverified
        r["subIndustryRankPersist"] = subindustry_rank_persist.get(r.get("sub"))
        _m = ind_med.get(r.get("ind"))
        r["indRs20Pp"] = (round(r["rs20"] - _m, 2) if (_m is not None and r.get("rs20") is not None) else None)  # G17

    # G33-CONF: apply regime multiplier to confidence scores (regime now in scope).
    # C4: qScore is the SAME number as confidence (one score, one display), so the
    # card's `Q score @n/8` line can never disagree with the confidence badge.
    regime_label = regime.get("regime", "CHOP") if regime else "CHOP"
    regime_mult = {"BULL": 1.0, "CHOP": 0.85}.get(regime_label, 0.7)
    for r in rows:
        if "confidence" in r:
            r["confidence"] = round(r["confidence"] * regime_mult, 0)
            r["qScore"] = int(r["confidence"])

    # C5: merge the per-symbol ASM surveillance stage into every row (the chip lands
    # on the card in Phase 3). Source carries LTASM/STASM only — absent = absent, and
    # the payload-level `intel.meta` keeps the as-of date + coverage note.
    _intel = load_market_intel(session_day)
    _surveillance = _intel.get("surveillance") or {}
    _surv_merged = 0
    for r in rows:
        _stage = (_surveillance.get(r.get("s")) or {}).get("stage")
        if _stage:
            r["survStage"] = _stage
            r["survDate"] = (_surveillance.get(r.get("s")) or {}).get("date")
            _surv_merged += 1
    print(f"[intel] ASM surveillance merged: {_surv_merged} rows "
          f"(status={_intel.get('meta', {}).get('status')}, as_of={_intel.get('meta', {}).get('as_of')})")

    # U1/U3/U5: build-time adaptations (DESIGN_V2_ADAPTATIONS.md)
    outcome_info = compute_outcome_scorecard(HERE / "history", data_by_sym)
    flip_consequence = compute_flip_consequence(HERE / "history", regime.get("regime", "CHOP"), regime.get("sessionsSinceFlip", 0))
    trans_map, trans_gone = compute_transitions(HERE / "history", rows)
    for r in rows:
        r["trans"] = trans_map.get(r["s"], "")

    s1_data["activityRoll"] = activity_roll

    # THRUST_ADRMAX_V1 (TV parity, imported from tools/v10_range_eval.py - single source of truth):
    # per-row ADR Max for the stock card. Display-only evidence: a range-expansion ceiling,
    # never a trigger, never a rank. Absent history = absent field + a named reason.
    try:
        _tools_dir = str(HERE / "tools")
        if _tools_dir not in sys.path:
            sys.path.insert(0, _tools_dir)
        from v10_range_eval import adrmax_thrust as _adrmax_thrust  # lazy: v10 imports this module
    except Exception as _exc:  # noqa: BLE001
        _adrmax_thrust = None
        print(f"[adrmax] import failed: {_exc}", file=sys.stderr)
    _adrmax_scored = 0
    _adrmax_na = 0
    if _adrmax_thrust:
        # Stable schema: every row carries all five keys, so the columnar packer's cols
        # (taken from rows[0].keys()) always covers the ADR Max fields - availability is a
        # value, never a schema accident.
        for _r in rows:
            _r.setdefault("adrmax", None)
            _r.setdefault("adrmaxPct", None)
            _r.setdefault("rangeVsAdrMax", None)
            _r.setdefault("thrustRange", None)
            _r.setdefault("adrmaxNote", None)
        for _r in rows:
            _s = data_by_sym.get(_r.get("s"))
            if not _s:
                _adrmax_na += 1
                continue
            try:
                _am = _adrmax_thrust(_s)
            except Exception:  # noqa: BLE001
                _am = {"available": False, "note": "adrmax computation failed"}
            if _am.get("available"):
                _r["adrmax"] = _am["adrmax"]
                _r["adrmaxPct"] = _am["adrmax"]          # desk metric-cards contract parity
                _r["rangeVsAdrMax"] = round(_am["today_range"] / _am["adrmax"], 3) if _am["adrmax"] else None
                _r["thrustRange"] = bool(_am["thrust_range"])
                _adrmax_scored += 1
            else:
                _r["adrmaxNote"] = _am.get("note", "unavailable")
                _adrmax_na += 1
        print(f"[adrmax] THRUST_ADRMAX_V1: {_adrmax_scored} rows scored, {_adrmax_na} unavailable")

    # P3-08 slice 1 · fresh-IPO identity audit. The block carries the ingest census, the
    # refresh-check counts and one non-tradable discovery row per identity symbol with no
    # price row tonight. Slice 1 shipped it as a RECORD only; P3-08 items 3+4 (below) now
    # read it for the radar's funnel, ranking and capacity layer.
    ipo_block = None
    if ipo_ident:
        ipo_block = build_ipo_identity_block(ipo_ident, rows, ipo_series, session_day, path.name)
        _c = ipo_block["counts"]
        print(f"ipoIdentity audit: matched {_c['matchedMapRows']} map row(s) · newlyMapped {_c['newlyMapped']} · "
              f"conflicts {_c['conflicts']} · unmapped {_c['unmapped']} "
              f"(sme {_c['unmappedSme']}, no-series {_c['unmappedSeriesAbsent']}) · "
              f"countDelta {_c['countDelta']} · dupKeys {_c['duplicateKeys']} · futureDates {_c['futureDates']} · "
              f"invalidPrices {_c['invalidPrices']} · fileAgeDays {_c['fileAgeDays']} · "
              f"maxListingDate {_c['maxListingDate']} · sourceAsOf {_c['maxListingDate']} · "
              f"states {ipo_block['stateTally']}")
        # P3-08 item 1: the refresh checks, one log line each, then persist the identity
        # TABLE itself (design/data/ipo_identity.parquet) — the artifact a later audit reads
        # without re-running the ingest. Neither call may fail the build.
        log_ipo_refresh_checks(_c, ipo_ident.get("join") or {})
        persist_ipo_identity_for_build(
            ipo_ident, ipo_block, session_day,
            origin_of={r["s"]: r.get("ipoOrigin") for r in rows},
            series_of={s: (info or {}).get("series") for s, info in ipo_series.items()},
            mapped={r["s"] for r in rows}, dates=dates, persist=persist_state)

    # P3-08 items 3+4 · the fresh-IPO radar — the funnel / status ladder, the two lanes'
    # ranking and the provisional IPO_CAPACITY_RULE. Built next to the identity audit and
    # emitted as payload["ipoRadar"] below. It reads the SAME identity block (the unmapped
    # discovery rows ride in `fresh`), never fabricates a candle and never promotes a name
    # to Ready (readyEnabled false).
    ipo_radar = None
    if ipo_ident:
        ipo_radar = ipo_radar_block(rows, data_by_sym, dates, session_day, ipo_ident, ipo_block)
        _ra = ipo_radar["audit"]
        print(f"ipoRadar audit: fresh {_ra['freshNames']} (mainboard {_ra['mainboard']}/sme {_ra['sme']}) · "
              f"mapped {_ra['mapped']} · unmapped {_ra['unmapped']} · stages {_ra['stages']} · "
              f"lanes rows {_ra['lanesRows']['mainboard']}/{_ra['lanesRows']['sme']} "
              f"(ranked {_ra['lanesCount']['mainboard']}/{_ra['lanesCount']['sme']}) · "
              f"ready {_ra['ready']}")

    # S-55 · the EP Lab event board register. Built from the SAME joins above: the
    # K1.1 feed rows, build_ep_event per event, tonight's delayed-EP joins and
    # non-earnings surges collected in the row loop, and the IPO cohort for the
    # shared-identity cross-link. A missing or changed raw reference yields the
    # explicit source_unavailable state (empty board, exact reason), never rows.
    ep_board = build_ep_board(
        ep_feed_by_sym=ep_feed_by_sym,
        data_by_sym=data_by_sym,
        dates=dates,
        curr_idx=curr_idx,
        rows=rows,
        ipo_radar=ipo_radar,
        delayed_obs=ep_delayed_obs,
        nonearnings_obs=ep_nonearnings_obs,
        estimated_ahead_count=ep_estimated_ahead,
        session_day=session_day,
    )
    _ebc = ep_board["counts"]
    print(f"epBoard: status {ep_board['status']} · {_ebc['events']} event record(s) "
          f"({_ebc['earnings']} earnings / {_ebc['nonEarnings']} non-earnings; "
          f"candidates {_ebc['candidates']} / price-confirmed {_ebc['priceConfirmed']}; "
          f"reverse {_ebc['reverse']} · delayed {_ebc['delayed']} · IPO+EP {_ebc['ipoLinked']}; "
          f"excluded {_ebc['excluded']} · flagged {_ebc['flagged']})")
    if ep_board["status"] != "ok":
        print(f"epBoard: source_unavailable — {ep_board['reason']}")
    _eft = (ep_board.get("followThrough") or {}).get("counts") or {}
    if _eft:
        _es = _eft.get("states") or {}
        print(f"epFollowThrough: {_eft.get('episodes')} episode(s) walked / {_eft.get('unmeasured')} "
              f"unmeasured (candidate); states first-response {_es.get('first_response')} / "
              f"delayed {_es.get('delayed_response')} / follow-through {_es.get('follow_through')} / "
              f"pullback {_es.get('pullback')} / reset {_es.get('constructive_reset')} / "
              f"failure {_es.get('severe_failure')}; repeated {_eft.get('repeated')}; "
              f"transitions {_eft.get('pathEntries')}; entry outcomes not evaluated {_eft.get('entryOutcomes', {}).get('not_evaluated')}")

    print(f"target guard: nulled {TARGET_GUARD_COUNTS['nulled']} "
          f"(ca {TARGET_GUARD_COUNTS['ca']}, >2.5x pivot {TARGET_GUARD_COUNTS['multiple']}, "
          f"rr>8 {TARGET_GUARD_COUNTS['rr']})")

    # STEP 2 (Desk V2 handoff 2026-09-26): the MBI per-session counts, then the
    # 60-day roll. The counts come from the SAME session closes the rest of the
    # payload uses, so a name cannot be in the MBI universe and missing from the map.
    # Movers are +/-4.5% (Desk V2 §4.2: 4.5, explicitly NOT 4).
    # 52-week high/lows need ~250 sessions; when the panel cannot supply them the
    # column is None and the MBI engine states the reason rather than inventing a 0.
    _mbi_days: list = []
    try:
        _thr = MBI_THRESHOLDS["movers_threshold_pct"]
        # data_by_sym[sym]["closes"] / ["changes"] are LISTs aligned to that symbol's
        # own ["dates"], which is a SUBSET of the global axis (a name that listed
        # later has no early sessions). Measured 2026-09-26: the first version of
        # this block called .get() on those lists and the whole MBI block was
        # skipped. A per-symbol date->index map is built ONCE, and a session where
        # the symbol is absent simply contributes to no column - it is never
        # counted as below-average.
        _closes_by_sym = []
        _chg_by_sym = []
        # `syms` is LOCAL to compute_breadth_and_regime (build_theme_matrix.py:3370),
        # not to this scope. The first version of this block borrowed that name and
        # the whole MBI block self-skipped with `name 'syms' is not defined`
        # (measured 2026-09-26, caught by the build's own skip line - NOT by a test).
        # The symbol order is only used to zip the two per-symbol lists, so any
        # stable order is correct; sorted() is used so the block is deterministic.
        syms = sorted(data_by_sym.keys())
        for _sym in syms:
            _s = data_by_sym[_sym]
            _idx = {d: j for j, d in enumerate(_s["dates"])}
            _cl = _s["closes"]
            _cg = _s["changes"]
            _g = len(dates)
            _mc = [None] * _g
            _mg = [None] * _g
            for _i, _d in enumerate(dates):
                _j = _idx.get(_d)
                if _j is None:
                    continue
                if _j < len(_cl):
                    _mc[_i] = _cl[_j]
                if _j < len(_cg):
                    _mg[_i] = _cg[_j]
            _closes_by_sym.append(_mc)
            _chg_by_sym.append(_mg)
        for _i in range(len(dates)):
            a10 = b10 = a20 = b20 = a50 = b50 = a200 = b200 = 0
            u45 = d45 = 0
            # 52-week high/lows are a YEAR window, so they are only counted once the
            # axis has 250 sessions to look back over. A shorter axis leaves them
            # None (the engine then states the reason) rather than a 200-session
            # approximation dressed up as a year. The first version initialised the
            # counters at _i >= 250 but INCREMENTED them from _i >= 199, so on an
            # axis between 200 and 250 sessions `None += 1` raised and the whole
            # block self-skipped (measured 2026-09-26).
            nh = nl = None
            if _i >= 250:
                nh = nl = 0
            for _j in range(len(_closes_by_sym)):
                _rowc = _closes_by_sym[_j]
                _c = _rowc[_i] if _i < len(_rowc) else None
                # NaN check: `_c != _c` is True only for a FLOAT NaN. numpy's
                # `missing` sentinel is not a float, so it slipped through the old
                # guard and reached `a10 += 1` as a NoneType (measured 2026-09-26,
                # build line "unsupported operand type(s) for +=: 'NoneType' and
                # 'int'"). Any non-numeric is now excluded explicitly.
                if not isinstance(_c, (int, float)) or isinstance(_c, bool):
                    continue
                _c = float(_c)
                if _c != _c:      # NaN
                    continue
                # A window is usable only if EVERY member is a real number. A numpy
                # `missing` sentinel in the window poisons the mean, so a partially
                # present window counts for NOTHING rather than for a wrong average.
                def _num(v):
                    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v
                if _i >= 9:
                    w = [float(v) for v in _rowc[max(0, _i - 9):_i + 1] if _num(v)]
                    if len(w) == 10:
                        if _c > sum(w) / 10.0:
                            a10 += 1
                        else:
                            b10 += 1
                if _i >= 19:
                    w = [float(v) for v in _rowc[_i - 19:_i + 1] if _num(v)]
                    if len(w) == 20:
                        if _c > sum(w) / 20.0:
                            a20 += 1
                        else:
                            b20 += 1
                if _i >= 49:
                    w = [float(v) for v in _rowc[_i - 49:_i + 1] if _num(v)]
                    if len(w) == 50:
                        if _c > sum(w) / 50.0:
                            a50 += 1
                        else:
                            b50 += 1
                if _i >= 199:
                    w = [float(v) for v in _rowc[_i - 199:_i + 1] if _num(v)]
                    if len(w) == 200:
                        if _c > sum(w) / 200.0:
                            a200 += 1
                        else:
                            b200 += 1
                        w52 = [float(v) for v in _rowc[max(0, _i - 250):_i + 1] if _num(v)]
                        if len(w52) >= 200 and nh is not None:
                            if _c >= max(w52):
                                nh += 1
                            if _c <= min(w52):
                                nl += 1
                _ch = _chg_by_sym[_j][_i] if _i < len(_chg_by_sym[_j]) else None
                if _num(_ch):
                    _ch = float(_ch)
                    if _ch >= _thr:
                        u45 += 1
                    elif _ch <= -_thr:
                        d45 += 1
            _mbi_days.append({
                "date": dates[_i].isoformat(),
                "above10": a10, "below10": b10,
                "above20": a20, "below20": b20,
                "above50": a50, "below50": b50,
                "above200": a200, "below200": b200,
                "up45": u45, "down45": d45,
                "newHighs52w": nh, "newLows52w": nl,
            })
        del _closes_by_sym, _chg_by_sym  # fable: memory — per-symbol x session grids, last read above
        _mbi_days = compute_mbi(_mbi_days)
        _mbi_tail = _mbi_days[-5:]
        print(f"MBI: {len(_mbi_days)} days; last 5: " + " | ".join(
            f"{d['date']} {d['dayColour']} s={d['score']}{' WARN' if d['warning'] else ''}"
            for d in _mbi_tail))
        if isinstance(breadth, dict):
            breadth["mbiDays"] = _mbi_days
    except Exception as _exc:   # the MBI block must never block a build
        _mbi_days = []
        print("MBI block skipped:", _exc)

    call_score = None
    _score_path = HERE / "design" / "data" / "call_scores.jsonl"
    if _score_path.exists():
        try:
            _last = ""
            for _line in _score_path.read_text(encoding="utf-8").splitlines():
                if _line.strip():
                    _last = _line
            if _last:
                _sc = json.loads(_last)
                _liq, _uni, _fill = _sc.get("liquid") or {}, _sc.get("universe") or {}, _sc.get("triggeredFill") or {}
                def _pct(v):
                    return None if not isinstance(v, (int, float)) else round(v * 100.0, 2)
                # STEP 0.2 / D0 (Desk V2 handoff 2026-09-26). This key used to be
                # "session", which put a SECOND "session":"..." key in the payload
                # carrying a different date - measured: 1 x "2026-09-24" against
                # 3 x "2026-09-25" in the built file. It is not stale data: it is the
                # day the scored plans were MADE (yesterday's calls, scored against
                # today), read straight from call_scores.jsonl. Renamed to say what it
                # is, so the build's own session is the only "session" key in the
                # payload. "prev" keeps its name - it is the session before the calls.
                call_score = {
                    "prev": _sc.get("prev"), "planSession": _sc.get("session"),
                    "line": (
                        f"Yesterday's plans: {_pct(_liq.get('median')):+.2f}% median vs market {_pct(_uni.get('median')):+.2f}%"
                        f" · breakouts bought at the trigger: {_pct(_fill.get('median')):+.2f}% median"
                        f" ({_fill.get('above'):.0f}% closed above entry)"
                    ) if all(isinstance(x, (int, float)) for x in (_liq.get("median"), _uni.get("median"), _fill.get("median"), _fill.get("above"))) else None,
                }
        except Exception as _exc:
            print(f"[warn] call scorecard unread: {_exc}", file=sys.stderr)

    # STEP 6 (Desk V2 handoff / master spec §5.3): Nightly position engine
    journal_data = {"open": [], "closed": []}
    _journal_path = HERE / "design" / "data" / "journal.jsonl"
    if _journal_path.exists():
        try:
            from tools.positions import evaluate_journal
            _bars = {}
            for r in rows:
                s = r.get("s")
                if s:
                    _bars[s] = {
                        "o": r.get("o"),
                        "h": r.get("h"),
                        "l": r.get("l"),
                        "c": r.get("c", r.get("px")),
                        "ema10": r.get("ema10"),
                    }
            journal_data = evaluate_journal(_journal_path, _bars)
        except Exception as _j_exc:
            print(f"[warn] journal evaluation skipped: {_j_exc}", file=sys.stderr)

    payload = {
        "journal": journal_data,
        "callScore": call_score,
        "featuresDegraded": (not UNIDESK_FEATURES_OK),
        "adrDefinition": ADR_DEFINITION,
        "outcomes": outcome_info,
        "intel": _intel,
        "replay": build_replay_series(HERE / "history", [r["s"] for r in rows], n=20),
        "analogs": build_analogs(HERE / "history", rows),
        "vision": load_vision_reads(),
        "transitionsGone": trans_gone[:20],
        "schemaVersion": 2,
        "session": session_day.isoformat(),
        "candleBuffer": candle_b64,
        "candleIndex": candle_index,
        "sessionDates": [d.isoformat() for d in dates[-40:]],
        "source": f"data/bhavcopy/{path.name}",
        "sessionDates": [d.isoformat() for d in dates],
        "breadth": breadth,
        # STEP 2 (Desk V2 handoff 2026-09-26): DATA.breadth.mbiDays — the last 60
        # sessions of market-health columns. The per-session counts are computed here
        # from the SAME mapped-EQ universe the MBI source uses, so no separate
        # membership is invented. up45/down45 use +/-4.5% (4.5, NOT 4 — Desk V2 §4.2).
        "mbiDays": _mbi_days,
        "regime": {**regime, "flipConsequence": flip_consequence.get("sentence")},
        "baseRate": base_rate_info,
        "rrg": rrg_data,
        "themes": sub_themes,
        "themeRankUniverse": rank_universe,
        "industryThemes": ind_themes,
        "sectorThemes": sec_themes,
        "themePositionMap": build_theme_position_map(rows, data_by_sym, dates, session_day, path.name),
        "returnBenchmarks": {
            "session": session_day.isoformat(),
            "source": f"data/bhavcopy/{path.name}",
            "population": "Loaded bhavcopy symbols with a complete return window",
            "sourceSymbolCount": len(data_by_sym),
            "windows": {
                str(window): {
                    "medianPct": (mkt_comp[window] if mkt_comp_rank_coverage.get(window, 0) else None),
                    "coveredSymbols": mkt_comp_rank_coverage.get(window, 0),
                }
                for window in (1, 3, 5, 7, 14, 21, 63, 126)
            },
        },
        "lab": build_lab_display_payload(HERE),
        "themeRanks": theme_ranks,
        "traded": len(rows),
        "mapped": mapped,
        "etfs": sum(1 for r in rows if r["etf"]),
        "unmapped": sum(1 for r in rows if not r["etf"] and r["sub"] == UNMAPPED),
        "capKnown": sum(1 for r in rows if not r["etf"] and r["cap"]),
        "rows": {"cols": list(rows[0].keys()), "data": [[r.get(c) for c in list(rows[0].keys())] for r in rows if not r["etf"]]} if rows else {"cols": [], "data": []},
        "etfRows": {"cols": list(rows[0].keys()), "data": [[r.get(c) for c in list(rows[0].keys())] for r in rows if r["etf"]]} if rows else {"cols": [], "data": []},
        "s1": s1_data,
        # Part K (K6): the Focus Zone as the builder logged it — the zone's names,
        # the regime cap and the header recomputed from design/data/focus_zone_log.jsonl.
        # The log holds ONE zone per session: a rebuild for the same date REPLACES
        # that session's rows (last build wins — see append_focus_zone_log), so the
        # header below always describes the zone this payload ships.
        "fzZone": {
            "session": session_day.isoformat(),
            "regime": fz_regime_name,
            "cap": fz_zone_rec["cap"],
            "names": [m["sym"] for m in fz_zone_rec["names"]],
            "members": [m["sym"] for m in fz_zone_rec["members"]],
            "more": fz_zone_rec["more"],
            "header": fz_log_header,
        },
    }

    # G65: track-record embed — the published track-record document
    # (design/data/track_record.json) travels inside the page payload, verbatim, so the
    # desk reads OUR graded history from the same document as the map. A missing or
    # unreadable file leaves the key ABSENT — never a fabricated record, never a failed
    # build (same contract as load_vision_reads / G26).
    _track_record = load_track_record()
    if _track_record is not None:
        payload["trackRecord"] = _track_record

    # T2: the full-history blob rides NEXT TO the v1 document above (untouched). A missing or
    # unreadable pack file leaves the key ABSENT — the page then falls back to the v1 four
    # days, never a fabricated history and never a failed build.
    _track_record_gz = load_track_record_gz()
    if _track_record_gz is not None:
        payload["trackRecordGz"] = _track_record_gz

    # P3-08 slice 1: the fresh-IPO identity / refresh audit rides with the payload when the
    # snapshot resolves; a missing or unreadable snapshot leaves the key ABSENT — never a
    # fabricated identity (same contract as trackRecord / vision).
    if ipo_block is not None:
        payload["ipoIdentity"] = ipo_block

    # P3-08 items 3+4: the fresh-IPO radar (funnel + ranking + the provisional
    # IPO_CAPACITY_RULE) rides next to the identity block. A missing or unusable identity
    # table leaves BOTH keys absent — payload.get("ipoRadar") is the UI's only check, never
    # a half-built strip (contract §1).
    if ipo_radar is not None:
        payload["ipoRadar"] = ipo_radar

    # S-55: the EP Lab event board register rides next to the IPO radar. It is ALWAYS
    # stamped (status ok | source_unavailable) so the UI renders the explicit unavailable
    # state instead of guessing; the events list is empty whenever the source is not ok.
    payload["epBoard"] = ep_board

    # S-53: the IPO casebook / chart atlas / review template dataset rides next to the IPO
    # radar. A missing or unreadable file leaves the key ABSENT — the Lab renders the explicit
    # unavailable state instead of inventing a case (same contract as trackRecord / G26).
    _ipo_casebook = load_ipo_casebook()
    if _ipo_casebook is not None:
        payload["ipoCasebook"] = _ipo_casebook

    # T4: freshness guard — both embeds have resolved, so a record that stops short of the day
    # being built can be named here (with its exact refresh command) instead of shipping a stale
    # track record silently. Warn-only: this call never raises and never fails the build.
    check_track_record_freshness(session_day, v1_doc=_track_record)

    assert_payload_schema(payload)

    return payload, sub_themes, data_by_sym, labels, tree, etfs


def build_payload(path: Path) -> dict:
    return build_payload_full(path)[0]


# W15-F: template extracted to ui/ (css/app.css, js/app.js, html/shell.html).
# Assembly: .format() the shell (its 35 holes), then literal-replace the
# css/js/payload markers — injected AFTER format so their braces never
# touch str.format. Output must stay byte-identical to the pre-split build.
HTML_SHELL = (HERE / "ui" / "html" / "shell.html").read_text(encoding="utf-8")
APP_CSS = (HERE / "ui" / "css" / "app.css").read_text(encoding="utf-8")
# V1-B (VISUAL_UPGRADE_PLAN §10.2): the Cards-hero stylesheet is appended after app.css.
_HERO_CSS_PATH = HERE / "ui" / "css" / "hero.css"
if _HERO_CSS_PATH.exists():
    APP_CSS = APP_CSS + "\n/* ---- hero.css ---- */\n" + _HERO_CSS_PATH.read_text(encoding="utf-8")
_LAB_CSS_PATH = HERE / "ui" / "css" / "lab.css"
if _LAB_CSS_PATH.exists():
    APP_CSS = APP_CSS + "\n/* ---- lab.css ---- */\n" + _LAB_CSS_PATH.read_text(encoding="utf-8")
_LIVE_FACET_CSS_PATH = HERE / "ui" / "css" / "live_facet.css"
if _LIVE_FACET_CSS_PATH.exists():
    APP_CSS = APP_CSS + "\n/* ---- live_facet.css ---- */\n" + _LIVE_FACET_CSS_PATH.read_text(encoding="utf-8")
# S-60 (design/DATA_NEEDED_GRAPHIC_2026-10-04.md §1): the shared "Data needed" graphic
# stylesheet (family sm-needed*). Appended after live_facet.css so its token reads
# resolve last; optional by construction — a missing file leaves consumers with their
# prior prose, never a broken page.
_NEWSPRINT_NEEDED_CSS_PATH = HERE / "ui" / "css" / "newsprint_needed.css"
if _NEWSPRINT_NEEDED_CSS_PATH.exists():
    APP_CSS = APP_CSS + "\n/* ---- newsprint_needed.css ---- */\n" + _NEWSPRINT_NEEDED_CSS_PATH.read_text(encoding="utf-8")
# S-63 (design/LIVE_AND_LLM_VISUAL_DESIGN_2026-10-04.md §1): the observation facet
# stylesheet (family obsf*) + the TODAY watch stamp. Appended after newsprint_needed.css
# so every token it reads resolves; optional by construction — a missing file leaves
# consumers with their prior look, never a broken page.
_OBS_FACET_CSS_PATH = HERE / "ui" / "css" / "obs_facet.css"
if _OBS_FACET_CSS_PATH.exists():
    APP_CSS = APP_CSS + "\n/* ---- obs_facet.css ---- */\n" + _OBS_FACET_CSS_PATH.read_text(encoding="utf-8")
# S-64 (design/LIVE_AND_LLM_VISUAL_DESIGN_2026-10-04.md §1.2): the Watchlist rows +
# FEED cell + Health live-inputs stylesheet (families wl-*/fh-*). Appended after
# obs_facet.css so every obsf token/class it reuses is already defined; optional by
# construction — a missing file leaves consumers with their prior look.
_FEED_HEALTH_CSS_PATH = HERE / "ui" / "css" / "feed_health.css"
if _FEED_HEALTH_CSS_PATH.exists():
    APP_CSS = APP_CSS + "\n/* ---- feed_health.css ---- */\n" + _FEED_HEALTH_CSS_PATH.read_text(encoding="utf-8")
# S-67 (design/LIVE_AND_LLM_VISUAL_DESIGN_2026-10-04.md §2.3-2.4): the inline Explain
# disclosure stylesheet (family exp-*). Appended after feed_health.css; optional by
# construction — a missing file leaves consumers with their prior look, never a
# broken page.
_EXPLAIN_CSS_PATH = HERE / "ui" / "css" / "explain.css"
if _EXPLAIN_CSS_PATH.exists():
    APP_CSS = APP_CSS + "\n/* ---- explain.css ---- */\n" + _EXPLAIN_CSS_PATH.read_text(encoding="utf-8")
# S-70 (design/LLM_ANALYST_DESIGN_2026-10-04.md §8): the Analyst briefing
# stylesheet (family an-*). Appended after explain.css; optional by construction —
# a missing file leaves the surfaces unstyled, never a broken page.
_ANALYST_CSS_PATH = HERE / "ui" / "css" / "analyst.css"
if _ANALYST_CSS_PATH.exists():
    APP_CSS = APP_CSS + "\n/* ---- analyst.css ---- */\n" + _ANALYST_CSS_PATH.read_text(encoding="utf-8")
APP_JS = (HERE / "ui" / "js" / "app.js").read_text(encoding="utf-8")
# Tripwire (after the 2026-09-18 css-truncation incident): a stylesheet or JS
# bundle that lost its body must fail the build loudly, never ship unstyled.
for _name, _txt, _min in (("APP_CSS", APP_CSS, 30000), ("APP_JS", APP_JS, 100000)):
    if len(_txt) < _min:
        raise SystemExit(f"[ui-assembly] {_name} is {len(_txt)} chars (< {_min}) — truncated ui/ file; refusing to build.")

# V0-B (VISUAL_UPGRADE_PLAN_2026-09-27 sec2.2): local Public Sans / IBM Plex Mono
# woff2 files, base64-inlined as one <style id="sm-fonts"> block placed BEFORE the
# app CSS <style> in the head. Fonts are optional by construction — a missing file
# warns and is skipped, it never fails the build (same contract as today_js etc.).
def _build_fonts_style_block() -> str:
    import base64 as _b64

    _fonts_dir = HERE / "ui" / "fonts"
    _specs = [
        # HANDOFF_SIGNAL_BRUTALISM_V1_ADDON_NEWSPRINT_BLUE_2026-09-27 §2.4: the
        # display/UI face for the owner-chosen Newsprint + Electric Blue look.
        # Owner-approved and fetched 2026-09-27 ("ok to fetch space grotesk"),
        # SIL OFL 1.1. Latin subset only — the ₹ glyph is not in it, which is
        # fine: every currency figure renders in IBM Plex Mono, not the UI face.
        ("Space Grotesk", 400, "space-grotesk-latin-400-normal.woff2"),
        ("Space Grotesk", 500, "space-grotesk-latin-500-normal.woff2"),
        ("Space Grotesk", 700, "space-grotesk-latin-700-normal.woff2"),
        ("Public Sans", 400, "public-sans-latin-400-normal.woff2"),
        ("Public Sans", 600, "public-sans-latin-600-normal.woff2"),
        ("Public Sans", 800, "public-sans-latin-800-normal.woff2"),
        ("IBM Plex Mono", 400, "ibm-plex-mono-latin-400-normal.woff2"),
        ("IBM Plex Mono", 700, "ibm-plex-mono-latin-700-normal.woff2"),
        ("Ioskeley Mono", 400, "ioskeley-mono-latin-400-normal.woff2"),
        ("Ioskeley Mono", 500, "ioskeley-mono-latin-500-normal.woff2"),
        ("Ioskeley Mono", 700, "ioskeley-mono-latin-700-normal.woff2"),
    ]
    _faces = []
    for _family, _weight, _fname in _specs:
        _fp = _fonts_dir / _fname
        try:
            _raw = _fp.read_bytes()
        except OSError as _exc:
            print(f"[warn] font asset missing, skipping @font-face: {_fname} ({_exc})")
            continue
        _b64_data = _b64.b64encode(_raw).decode("ascii")
        _faces.append(
            "@font-face{font-family:\"%s\";font-style:normal;font-weight:%d;"
            "font-display:swap;src:url(data:font/woff2;base64,%s) format(\"woff2\")}"
            % (_family, _weight, _b64_data)
        )
    if not _faces:
        print("[warn] no font assets found in ui/fonts — shipping without embedded fonts")
        return ""
    # This block is spliced into HTML_SHELL *before* .format(), so the caller
    # doubles every brace. Write plain CSS braces here.
    _root_vars = (
        "html:root{--font-ui:\"Ioskeley Mono\",\"Space Grotesk\",\"Public Sans\",system-ui,\"Segoe UI\",sans-serif;"
        "--font-num:\"Ioskeley Mono\",\"IBM Plex Mono\",ui-monospace,Consolas,monospace;"
        "font-variant-ligatures:none}"
    )
    return "<style id=\"sm-fonts\">\n" + "\n".join(_faces) + "\n" + _root_vars + "\n</style>\n"


FONTS_STYLE_BLOCK = _build_fonts_style_block()
# Splice the fonts block immediately before the app CSS <style> tag in the shell,
# without editing ui/html/shell.html on disk. Falls back to a no-op if the shell's
# style-tag opening ever changes shape (never crashes the build over this).
_shell_style_anchor = "<style>\n__INLINE_CSS__"
if FONTS_STYLE_BLOCK and _shell_style_anchor in HTML_SHELL:
    # HTML_SHELL is .format()-ed later, so the CSS braces must be doubled here.
    HTML_SHELL = HTML_SHELL.replace(_shell_style_anchor, FONTS_STYLE_BLOCK.replace("{", "{{").replace("}", "}}") + _shell_style_anchor, 1)
elif FONTS_STYLE_BLOCK:
    print("[warn] shell.html style-tag anchor not found — fonts block not spliced in")

# ---- Icons (BUILD_GUIDE_V1_REDESIGN_2026-09-22 Appendix B) -------------------
# ui/icons.manifest.json names every icon, its svg file, its meaning and whether
# it is decorative. The build inlines the svgs twice: as window.SATMAPS_ICONS for
# app.js calls (via ui/js/icons.js) and as a build-time substitution of the
# __ICON:name:size__ tokens that shell.html carries, so static markup is a real
# inline <svg> without waiting for any script.
ICONS_MANIFEST = json.loads((HERE / "ui" / "icons.manifest.json").read_text(encoding="utf-8"))
ICONS_DATA = {}
for _ic in ICONS_MANIFEST.get("icons", []):
    _p = HERE / str(_ic["svgPath"])
    if not _p.exists():
        raise SystemExit(f"[ui-assembly] icons.manifest.json names a missing svg: {_ic['svgPath']}")
    ICONS_DATA[str(_ic["name"])] = {
        "svg": _p.read_text(encoding="utf-8").strip(),
        "meaning": _ic.get("meaning", ""),
        "ariaLabel": _ic.get("ariaLabel"),
        "decorative": bool(_ic.get("decorative")),
    }
if not ICONS_DATA:
    raise SystemExit("[ui-assembly] icons.manifest.json is empty — refusing to build (Appendix B)")
ICONS_DATA_JS = "window.SATMAPS_ICONS = " + json.dumps(ICONS_DATA, separators=(",", ":")) + ";"


def _icon_root_attrs(svg_text: str) -> str:
    """The manifest svg's own root attributes, minus the ones the call site owns.

    The svg files carry their painting on the root (`fill="none"
    stroke="currentColor" stroke-width="1.4"`). Re-emitting only the inside of the
    element dropped those attributes, so every icon fell back to SVG's default
    black fill on a dark UI — measured 2026-09-22 with tools/_p8_iconcolor_probe.cjs
    (11/11 visible icons fill rgb(0,0,0), stroke none). Carrying the root's
    presentation attributes forward is what keeps the icons painting in the colour
    of the text they sit beside (Appendix B: "icons use currentColor").
    """
    import re as _re

    m = _re.match(r"\s*<svg\b([^>]*)>", svg_text, _re.S)
    if not m:
        return ""
    skip = {"class", "width", "height", "role", "aria-label", "aria-hidden",
            "focusable", "style", "id", "viewbox"}
    keep = []
    for key, val in _re.findall(r'([a-zA-Z-:]+)\s*=\s*"([^"]*)"', m.group(1)):
        if key.lower() in skip:
            continue
        keep.append(f'{key}="{val}"')
    return (" " + " ".join(keep)) if keep else ""


def _inline_icons_into_shell(html_text: str) -> str:
    """Replace every __ICON:name:size__ token in the shell with a real inline svg.

    The token is never left behind: an unknown name or a malformed token raises,
    because a silent leftover would ship as literal text on the page.

    The emitted <svg> keeps the manifest file's own presentation attributes (see
    _icon_root_attrs) so the icon paints in `currentColor` instead of black.
    """
    import re as _re

    def _sub(m):
        name, size = m.group(1), m.group(2)
        rec = ICONS_DATA.get(name)
        if rec is None:
            raise SystemExit(f"[ui-assembly] shell.html asks for an icon that is not in the manifest: {name}")
        px = int(size) if size else 12
        label = rec.get("ariaLabel")
        a11y = (f' role="img" aria-label="{label}"' if label else ' aria-hidden="true" focusable="false"')
        body = rec["svg"]
        body = body[body.index(">") + 1: body.rindex("</svg>")] if ">" in body and "</svg>" in body else body
        attrs = _icon_root_attrs(rec["svg"])
        return (f'<svg class="ic" width="{px}" height="{px}" viewBox="0 0 16 16"{attrs}{a11y} '
                f'style="vertical-align:-0.14em;">{body}</svg>')

    out, n = _re.subn(r"__ICON:([a-z0-9\-]+)(?::(\d+))?__", _sub, html_text)
    return out


def _write_text_chunked(out: Path, text: str, chunk_chars: int = 1 << 20) -> None:
    """fable: memory — write `text` to `out` in ~1M-char slices instead of `Path.write_text`.

    write_text() encodes the WHOLE page (~43 MB of utf-8) into one bytes object next to the
    ~86 MB str it came from — that was the allocation that raised MemoryError at the end of
    the 2026-10-26 05:37 nightly. Text mode with the same defaults (utf-8, newline=None, so
    "\\n" is translated exactly as write_text did) keeps the bytes identical; each slice is
    encoded on its own (<= 4 MB at a time).

    The write goes to a sibling temp file and is renamed over `out` only once complete: a
    failed write used to leave a truncated / 0-byte `today_src_<session>.html`, and
    web/tools/build_today.py treats an existing artifact as "already built" and skips the
    rebuild.
    """
    tmp = out.with_name(out.name + ".tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            for start in range(0, len(text), chunk_chars):
                fh.write(text[start:start + chunk_chars])
        os.replace(tmp, out)
    except BaseException:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise



def save_snapshots(
    payload: dict,
    all_themes: list[dict],
    data_by_sym: dict[str, dict],
    labels: dict[str, str],
    tree: dict[str, dict],
    etfs: dict[str, str],
    history_dir: Path,
) -> None:
    history_dir.mkdir(parents=True, exist_ok=True)
    snap_dir = history_dir / "snapshots"
    themes_dir = history_dir / "themes"
    snap_dir.mkdir(exist_ok=True)
    themes_dir.mkdir(exist_ok=True)

    session_day_iso = payload["session"]
    traded_syms = set()

    # 1. Symbol Snapshot: SatMaps/history/snapshots/<session>.parquet
    snap_rows = []
    rows_list = payload["rows"]
    if isinstance(rows_list, dict) and "cols" in rows_list and "data" in rows_list:
        cols = rows_list["cols"]
        rows_list = [dict(zip(cols, d)) for d in rows_list["data"]]
        if "etfRows" in payload and isinstance(payload["etfRows"], dict) and "cols" in payload["etfRows"]:
            etf_cols = payload["etfRows"]["cols"]
            rows_list.extend([dict(zip(etf_cols, d)) for d in payload["etfRows"]["data"]])

    for r in rows_list:
        sym = r["s"]
        traded_syms.add(sym)
        snap_rows.append({
            "session": session_day_iso,
            "symbol": sym,
            "px": r.get("px"),
            "c1": r.get("c"),
            "rs20_pp": r.get("rs20"),
            "rs63_pp": r.get("rs63"),
            "rs20_pctile": r.get("rs20Pctile"),
            "rs63_pctile": r.get("rs63Pctile"),
            "accel5": r.get("accel5"),
            "rvol20": r.get("rvol20"),
            "adtv_cr": r.get("adtvCr"),
            "adr20": r.get("adr20"),
            "atrp20": r.get("atrp20") or r.get("atrp14"),
            "above20": r.get("above20"),
            "above50": r.get("above50"),
            "above200": r.get("above200"),
            "dist_hi": r.get("distHi"),
            "setups": r.get("setups", []),
            "base_hi": r.get("baseHi"),
            "base_lo": r.get("baseLo"),
            "industry": r.get("ind"),
            "sub_industry": r.get("sub"),
            "hist_sessions": r.get("hist"),
        })

    # Missing symbols: writes null for that symbol, NOT carried forward (Check 6)
    for sym in sorted(data_by_sym.keys()):
        if sym not in traded_syms:
            label = labels.get(sym, "")
            underlying = etfs.get(sym)
            canon_key, meta = resolve_tree_meta(tree, label)
            if underlying:
                ind, sub = underlying, underlying
            elif not label or label == UNMAPPED:
                ind, sub = UNMAPPED, UNMAPPED
            else:
                ind = meta.get("industry") or label
                sub = canon_key or label

            snap_rows.append({
                "session": session_day_iso,
                "symbol": sym,
                "px": None,
                "c1": None,
                "rs20_pp": None,
                "rs63_pp": None,
                "rs20_pctile": None,
                "rs63_pctile": None,
                "accel5": None,
                "rvol20": None,
                "adtv_cr": None,
                "adr20": None,
                "atrp20": None,
                "above20": None,
                "above50": None,
                "above200": None,
                "dist_hi": None,
                "setups": [],
                "base_hi": None,
                "base_lo": None,
                "industry": ind,
                "sub_industry": sub,
                "hist_sessions": len(data_by_sym[sym]["closes"]),
            })

    snap_df = pd.DataFrame(snap_rows)
    snap_df.to_parquet(snap_dir / f"{session_day_iso}.parquet", engine="pyarrow")

    # 2. Theme Snapshot: SatMaps/history/themes/<session>.parquet
    theme_rows = []
    for t in all_themes:
        theme_rows.append({
            "session": session_day_iso,
            "industry": t["name"],
            "grain": "sub_industry",
            "rank_rs63": t.get("rankRs63"),
            "rank_rs20": t.get("rankRs20"),
            "rank_universe_size": (payload.get("themeRankUniverse") or {}).get("rankUniverseSize"),
            "rank_universe_hash": (payload.get("themeRankUniverse") or {}).get("rankUniverseHash"),
            "rank_source_complete": bool((payload.get("themeRankUniverse") or {}).get("sourcePartitionComplete")),
            "rank_method": (payload.get("themeRankUniverse") or {}).get("rankMethod"),
            "rank_source_rows": (payload.get("themeRankUniverse") or {}).get("partitionRows", {}).get("traded"),
            "rank_mapped_rows": (payload.get("themeRankUniverse") or {}).get("partitionRows", {}).get("mapped"),
            "rank_theme_member_rows": (payload.get("themeRankUniverse") or {}).get("partitionRows", {}).get("themeMembers"),
            "median_rel_1d": t.get("medianRel1d", 0.0),
            "median_rel_5d": t.get("medianRel5d", 0.0),
            "median_rel_20d": t.get("medianRel20d", 0.0),
            "median_rel_63d": t.get("medianRel63d", 0.0),
            "breadth": t.get("breadth", 0.0),
            "median_rvol": t.get("medianRvol"),
            "adtv_sum": t.get("adtvSum", 0.0),
            "n_eligible": t.get("nEligible", 0),
            "n_total": t.get("count", 0),
            "setup_count": t.get("setupCount", 0),
        })
    theme_df = pd.DataFrame(theme_rows)
    theme_df.to_parquet(themes_dir / f"{session_day_iso}.parquet", engine="pyarrow")

    # 3. Regime Snapshot: SatMaps/history/regime.parquet (upsert, overwrite existing session)
    reg = payload.get("regime", {})
    new_reg_row = {
        "session": session_day_iso,
        "regime": reg.get("regime", "CHOP"),
        "substate": reg.get("substate", "BALANCED"),
        "breadth_above50": reg.get("breadthAbove50dma"),
        "breadth_slope5": reg.get("breadthSlope5d"),
        "net_nhnl": reg.get("netNhnlRatio"),
        "vol_ratio": reg.get("volumeRatio"),
        "flip_session": reg.get("flipSession"),
    }
    reg_file = history_dir / "regime.parquet"
    if reg_file.exists():
        try:
            old_reg_df = pd.read_parquet(reg_file, engine="pyarrow")
            old_reg_df = old_reg_df[old_reg_df["session"] != session_day_iso]
            reg_df = pd.concat([old_reg_df, pd.DataFrame([new_reg_row])], ignore_index=True)
        except Exception as _exc:
            print(f"[warn] regime.parquet history rewrite: {_exc}", file=sys.stderr)
            reg_df = pd.DataFrame([new_reg_row])
    else:
        reg_df = pd.DataFrame([new_reg_row])

    reg_df = reg_df.sort_values("session").reset_index(drop=True)
    reg_df.to_parquet(reg_file, engine="pyarrow")


def rebuild_history(history_dir: Path, needed_sessions: int = 126) -> int:
    sessions = session_files(needed_sessions)
    if not sessions:
        print("No sessions found.")
        return 1

    history_dir.mkdir(parents=True, exist_ok=True)
    (history_dir / "snapshots").mkdir(exist_ok=True)
    (history_dir / "themes").mkdir(exist_ok=True)

    print(f"Loading canonical data for {len(sessions)} sessions...")
    dates, data_by_sym = load_canonical_data(len(sessions))
    labels = symbol_labels()
    tree = hierarchy()
    etfs = etf_underlyings()
    listed = listing_dates()
    caps = market_caps()

    fno_path = HERE / "fno_symbols.json"
    fno_set = set()
    if fno_path.exists():
        try:
            with open(fno_path, "r", encoding="utf-8") as f:
                fno_set = set(json.load(f))
        except Exception as _exc:
            print(f"[warn] sym_dates_map build for outcome grading: {_exc}", file=sys.stderr)
            pass

    sym_dates_map = {sym: {d: i for i, d in enumerate(s["dates"])} for sym, s in data_by_sym.items()}

    def slice_data(target_day: dt.date) -> dict[str, dict]:
        out = {}
        for sym, s in data_by_sym.items():
            if target_day in sym_dates_map[sym]:
                idx = sym_dates_map[sym][target_day]
                out[sym] = {k: v[: idx + 1] for k, v in s.items()}
            else:
                past = [i for i, d in enumerate(s["dates"]) if d <= target_day]
                if past:
                    idx = past[-1]
                    out[sym] = {k: v[: idx + 1] for k, v in s.items()}
                else:
                    out[sym] = {k: [] for k in s}
        return out

    print(f"Rebuilding snapshot history for {len(sessions)} sessions into {history_dir}...")
    for k, (day, path) in enumerate(sessions):
        sliced = slice_data(day)
        payload, themes, _, _, _, _ = build_payload_full(
            path=path,
            preloaded_dates=dates[: k + 1],
            preloaded_data=sliced,
            preloaded_labels=labels,
            preloaded_tree=tree,
            preloaded_caps=caps,
            preloaded_etfs=etfs,
            preloaded_listed=listed,
            preloaded_fno=fno_set,
        )
        save_snapshots(payload, themes, sliced, labels, tree, etfs, history_dir)
        if (k + 1) % 15 == 0 or (k + 1) == len(sessions):
            print(f"[{k+1}/{len(sessions)}] Saved snapshot for {day.isoformat()} ({path.name})")

    print(f"Rebuild history complete: {len(sessions)} session snapshots written to {history_dir}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Standalone NSE market map (uniform card grid & thematic intelligence)")
    ap.add_argument("--file", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--history", default=str(HERE / "history"), help="Directory for snapshot history (default: SatMaps/history/)")
    ap.add_argument("--no-history", action="store_true", help="Disable reading and writing history")
    ap.add_argument("--no-persist", action="store_true",
                    help="Staging only: suppress IPO identity/state and focus-zone writes; also disables history writes")
    ap.add_argument("--prev-strip", default=None,
                    help="S-05: JSON extracted by tools/sb_extract_strip.cjs from the PREVIOUS "
                         "published artifact; embeds DATA.discPrev so the Moves strip prints "
                         "new / moved up / moved down vs that artifact's session.")
    ap.add_argument("--screener-result", default=None,
                    help="S-38 admitted path (DEC-085): path to the S38_QUANT_SCAN payload JSON to embed "
                         "as <script id=\"screener-quant-result\" type=\"application/json\">. Absent -> the "
                         "Quant preset keeps its honest disabled state.")
    ap.add_argument("--rebuild-history", action="store_true", help="Backfill snapshots from stored bhavcopy sessions in one pass")
    ap.add_argument("--lenient-dates", action="store_true", help="G12: fall back to filename dates when DATE1 is unreadable (diagnostics only)")
    args = ap.parse_args(argv)
    if args.no_persist and args.rebuild_history:
        ap.error("--no-persist cannot be combined with --rebuild-history")
    global LENIENT_DATES
    LENIENT_DATES = bool(args.lenient_dates)  # G12

    history_dir = Path(args.history)
    if args.rebuild_history:
        return rebuild_history(history_dir)

    path = Path(args.file) if args.file else latest_file()
    # DEC-090 (2026-10-05): a --file pin goes stale the moment the nightly advances
    # the session, and building a superseded price file against newer shared derived
    # state empties the price join — a silently-shipped ~17 MB / 8-stock artifact whose
    # missing payload reads as a size problem rather than a data problem. Print what
    # was actually read, and flag a pin whose session disagrees with the newest
    # canonical on disk. Never silently "fix" the pin: reproducing a past session is a
    # legitimate request, so this warns rather than overrides.
    try:
        _sha = hashlib.sha256(path.read_bytes()).hexdigest()[:32]
    except OSError:
        _sha = "unreadable"
    print(f"[input] file : {path.name}  sha256 {_sha}", file=sys.stderr)
    if args.file:
        try:
            # the resolver lives in tools/ and the builder runs from the repo root,
            # so add it to the path explicitly — an import that silently fails would
            # turn this warning into a permanent no-op
            _tools = str(HERE / "tools")
            if _tools not in sys.path:
                sys.path.insert(0, _tools)
            import resolve_build_input as _rbi
            _r = _rbi.resolve("from-canonical", None)
            if _r["ok"] and _r["path"].name != path.name:
                print(f"[input] WARNING (DEC-090): --file pins {path.name} but the newest canonical "
                      f"({_r.get('canonical')}) carries session {_r.get('canonical_session')} "
                      f"(input {_r['path'].name}). A superseded pin can empty the price join. "
                      f"Pass --file explicitly only when reproducing a past session on purpose.",
                      file=sys.stderr)
        except Exception as exc:  # noqa: BLE001 - a resolver problem must never block a build
            print(f"[input] note: DEC-090 stale-pin check unavailable ({exc.__class__.__name__}); "
                  f"build continues — verify the input yourself.", file=sys.stderr)
    payload, all_themes, data_by_sym, labels, tree, etfs = build_payload_full(
        path, persist_state=not args.no_persist)
    # DEC-090 degenerate-build tripwire: measured healthy builds report thousands of
    # traded stocks. A near-empty price join is a failure, not a small feature set.
    # payload["rows"] is {cols:[...], data:[[...]]} (build_theme_matrix.py:10794),
    # so count the price COLUMN in `data` — and never let the guard itself become
    # a build failure (it did once: AttributeError on a str).
    _traded = 0
    try:
        _rows = payload.get("rows") if isinstance(payload, dict) else None
        if isinstance(_rows, dict):
            _cols = _rows.get("cols") or []
            _data = _rows.get("data") or []
            if "px" in _cols:
                _pix = _cols.index("px")
                _traded = sum(1 for r in _data
                              if isinstance(r, (list, tuple)) and _pix < len(r)
                              and r[_pix] not in (None, "", "null"))
        elif isinstance(_rows, list) and _rows and isinstance(_rows[0], dict):
            _traded = sum(1 for r in _rows if r.get("px") is not None)
    except Exception:  # noqa: BLE001 - the tripwire must never block a build
        _traded = -1
    if 0 <= _traded < 2000:
        print(f"[input] DEGENERATE BUILD (DEC-090): only {_traded} row(s) carry a price for "
              f"{path.name}. The price join emptied — do NOT accept this artifact. "
              f"Re-run tools/resolve_build_input.py and build with the session it names.",
              file=sys.stderr)

    # G59: tape line source (main scope) — roll-up travels inside s1_data
    _roll = (payload.get("s1", {}) or {}).get("activityRoll") or {}
    _tis = _roll.get("topIndustries") or []
    activity_str = (
        f"{_roll.get('count', 0)} ({_roll.get('accum', 0)}A/{_roll.get('dist', 0)}D)"
        + (" · busiest: " + _tis[0]["ind"] if _tis else " · no industry concentration")
    )

    if not args.no_history and not args.no_persist:
        save_snapshots(payload, all_themes, data_by_sym, labels, tree, etfs, history_dir)
    # fable: memory — save_snapshots was the last reader of the per-symbol history
    # (data_by_sym ~370 MB resident: 13 lists of python floats x 253 sessions x ~3.1k symbols)
    # and of labels / tree / etfs / all_themes. The render below reads only `payload`
    # (and `all_themes` is the same list object as payload["themes"]'s source, so nothing
    # downstream loses it: it is the same list object as payload["themes"]). Free them
    # before the JS bundle / JSON / HTML strings are built.
    del all_themes, data_by_sym, labels, tree, etfs
    gc.collect()

    # Format Hot Theme Pills for the Ticker Ribbon
    hot_pills = []
    for t in payload["themes"][:8]:
        target_id = f"card-{html.escape(t['name'])}"
        hot_pills.append(
            f'<div class="themepill" data-target="{target_id}">'
            f'<b>{html.escape(t["name"])}</b> '
            # V1-C (2026-10-07, amateur-comprehension pass): the ribbon pill read
            # "+11.4pp RS" and "2.3x Vol" — two abbreviations in one pill, on the theme
            # ribbon that sits above Themes, Matrix and Flow. Same numbers, same order;
            # the ribbon scrolls horizontally, so the wider wording costs no layout.
            f'<span class="flow">{t["groupRs"]:+0.1f} vs market</span> · '
            f'<span>{t["themeRvol"]}x usual volume</span> · '
            f'<span>__ICON:bolt:10__{t["reactor"]}</span></div>'
        )

    regime_data = payload.get("regime", {})
    regime_name = regime_data.get("regime", "CHOP")
    substate_name = regime_data.get("substate", "CHOP_BALANCED")
    slope_word = regime_data.get("slopeWord", "stable")
    base_rate_data = payload.get("baseRate", {})
    base_rate_text = base_rate_data.get("displayText", f"In {regime_name}·{slope_word.upper()}: insufficient history (n=0). Baseline across all states: —")

    slope_val = regime_data.get("breadthSlope5d", 0.0)
    sessions_since_flip = regime_data.get("sessionsSinceFlip", 1)
    breadth_spark_svg = generate_breadth_sparkline_svg(payload["breadth"]["series"]["above50dma"])

    vendor_js = (HERE / "ui" / "vendor" / "lightweight-charts.standalone.production.js").read_text(encoding="utf-8")
    d3_hierarchy_js = (HERE / "ui" / "vendor" / "d3-hierarchy.min.js").read_text(encoding="utf-8")
    # S-14 (spec 6.2 effects layer; DEC-007 "d3 approved inline-only, no CDN"): the
    # d3-force layout modules are vendored (ISC, ui/vendor/d3-*.LICENSE) and inlined
    # HERE, before the views that call them. d3-force's UMD reads its three siblings
    # from the SAME `d3` global at call time, so quadtree/dispatch/timer must be
    # registered first — ui/js/breadth_flow.js only uses them inside a guard
    # (`typeof d3.forceSimulation === "function"`), so a missing file degrades to the
    # pre-S-14 spring re-sort rather than throwing.
    d3_quadtree_js = (HERE / "ui" / "vendor" / "d3-quadtree.min.js").read_text(encoding="utf-8")
    d3_dispatch_js = (HERE / "ui" / "vendor" / "d3-dispatch.min.js").read_text(encoding="utf-8")
    d3_timer_js = (HERE / "ui" / "vendor" / "d3-timer.min.js").read_text(encoding="utf-8")
    d3_force_js = (HERE / "ui" / "vendor" / "d3-force.min.js").read_text(encoding="utf-8")
    indicators_js = (HERE / "ui" / "js" / "indicators.js").read_text(encoding="utf-8")
    chart_tv_js = (HERE / "ui" / "js" / "chart_tv.js").read_text(encoding="utf-8")
    levels_js = (HERE / "ui" / "js" / "levels.js").read_text(encoding="utf-8")
    # V1 redesign (BUILD_GUIDE_V1_REDESIGN_2026-09-22 §1.1): d3-hierarchy was vendored
    # but never inlined — register it FIRST so d3.treemap exists before the heatmap
    # consumer runs. Then the five V1 modules, in dependency order: motion.js (the spring
    # core) before everything that animates, then heatmap, breadth_flow, breadth_command,
    # card. A JS file that is not in this bundle does not exist at runtime.
    motion_js = (HERE / "ui" / "js" / "motion.js").read_text(encoding="utf-8")
    heatmap_js = (HERE / "ui" / "js" / "heatmap.js").read_text(encoding="utf-8")
    breadth_flow_js = (HERE / "ui" / "js" / "breadth_flow.js").read_text(encoding="utf-8")
    breadth_command_js = (HERE / "ui" / "js" / "breadth_command.js").read_text(encoding="utf-8")
    card_js = (HERE / "ui" / "js" / "card.js").read_text(encoding="utf-8")
    # STEP 3 (Desk V2 handoff 2026-09-26): the TODAY screen module. It is inlined
    # AFTER card.js and levels.js because its P rows call computeLevels and
    # resolveEntryStyle at render time. Optional by construction: if the file is
    # absent the build still renders and TODAY simply has no renderer.
    try:
        today_js = (HERE / "ui" / "js" / "today.js").read_text(encoding="utf-8")
    except OSError:
        today_js = ""
    # STEP 5: the Explore router. It wraps the eight legacy renderers rather than
    # replacing them, so routing is the only new risk. Optional by construction.
    try:
        explore_js = (HERE / "ui" / "js" / "explore.js").read_text(encoding="utf-8")
    except OSError:
        explore_js = ""
    try:
        screener_eval_js = (HERE / "ui" / "js" / "screener_eval.js").read_text(encoding="utf-8")
    except OSError:
        screener_eval_js = ""
    try:
        screener_js = (HERE / "ui" / "js" / "screener.js").read_text(encoding="utf-8")
    except OSError:
        screener_js = ""
    # S-68: the Screener draft surface (window.SATMapsScreenerDraft) — the editable
    # controlled-catalogue rule tree whose explicit Accept loads the tree into the
    # SAME deterministic evaluator (window.SATMAPS_SCREENER_EVAL) and never a model
    # scan; its optional assistant draft call goes through window.SATMapsAssistant.
    # Inlined right after screener.js; optional by construction.
    try:
        screener_draft_js = (HERE / "ui" / "js" / "screener_draft.js").read_text(encoding="utf-8")
    except OSError:
        screener_draft_js = ""
    # S-38 admitted path (DEC-085): an OPTIONAL scan payload embeds the product's Quant
    # results (one population -> cards/table/detail) into the artifact. Absent -> the
    # preset keeps its honest disabled state. The payload is validated (admitted status +
    # count partition) and HTML-safe-escaped; it carries no credentials (SecretGuard runs
    # in the scan tool before this file is ever written).
    screener_result_script = ""
    if args.screener_result:
        _sr_text = Path(args.screener_result).read_text(encoding="utf-8")
        _sr = json.loads(_sr_text)
        assert _sr.get("status") == "admitted", "screener result payload is not admitted"
        _c = _sr.get("counts") or {}
        _partition = (_c.get("matched", 0) + _c.get("notMatched", 0) + _c.get("unavailable", 0)
                      + _c.get("error", 0))
        assert _partition == _c.get("total") == len(_sr.get("rows") or []), \
            "screener result payload count partition violated"
        _safe = json.dumps(_sr, separators=(",", ":"), sort_keys=False).replace("</", "<\\/")
        screener_result_script = ('<script id="screener-quant-result" type="application/json">\n'
                                  + _safe + "\n</script>\n")
    try:
        lab_js = (HERE / "ui" / "js" / "lab.js").read_text(encoding="utf-8")
    except OSError:
        lab_js = ""
    # STEP 6: the trade journal. Optional, like every other step module.
    try:
        journal_js = (HERE / "ui" / "js" / "journal.js").read_text(encoding="utf-8")
    except OSError:
        journal_js = ""
    # STEP 2/4: the SAME T2 sentence table the Python engine uses, emitted as JS.
    # One literal, two consumers - the browser cannot quote a sentence the builder
    # did not, and the parity test compares against the same nine cells.
    try:
        mbi_js = mbi_to_js()
    except Exception as _exc:
        mbi_js = "/* MBI table unavailable: %s */\n" % _exc
    # V1 Phase 8 (Appendix B): the icon helper is inlined BEFORE app.js (which
    # calls iconSvg at render time) and after the manifest data blob it reads.
    icons_js = (HERE / "ui" / "js" / "icons.js").read_text(encoding="utf-8")
    # V0-B (VISUAL_UPGRADE_PLAN_2026-09-27 sec2.3): the shared chart-grammar helper
    # (window.vz). Inlined right after icons.js so every per-view renderer below
    # (heatmap, breadth_flow, breadth_command, card, today, explore, journal, app.js)
    # can call vz.spark/vz.ramp/vz.tooltip/etc at render time. Optional by
    # construction: a missing file still renders, just without the shared helper.
    try:
        viz_js = (HERE / "ui" / "js" / "viz.js").read_text(encoding="utf-8")
    except OSError:
        viz_js = ""
    # A.1 (hover micro-copy, 2026-09-22): the ONE copy registry, inlined FIRST —
    # every consumer below (chart_tv, heatmap, breadth_flow, breadth_command, card,
    # app.js) reads window.SATMapsCopy at render time. Optional by construction: if
    # the file is absent the build still renders, and the consumers stamp no copy
    # instead of throwing (same rule as ui/js/icons.js on a missing icon).
    try:
        copy_js = (HERE / "ui" / "js" / "copy.js").read_text(encoding="utf-8")
    except OSError:
        copy_js = ""
    live_facet_js = ""
    try:
        live_facet_js = (HERE / "ui" / "js" / "live_facet.js").read_text(encoding="utf-8")
    except OSError:
        live_facet_js = ""
    # S-60: the shared "Data needed" component (window.SATMapsNeeded). Inlined with the
    # other helper modules, BEFORE every consumer (card/lab/screener/today/app.js), and
    # optional by construction: a missing file degrades to the consumers' prior prose.
    try:
        needed_js = (HERE / "ui" / "js" / "needed.js").read_text(encoding="utf-8")
    except OSError:
        needed_js = ""
    # S-63: the observation facet + TODAY watch-stamp reader (window.SatMapsObsFacet).
    # Reads the EXISTING observation store (window.LIVE_SHORTLIST) — no new feed.
    # Inlined before every consumer (today.js, app.js) and optional by construction.
    try:
        obs_facet_js = (HERE / "ui" / "js" / "obs_facet.js").read_text(encoding="utf-8")
    except OSError:
        obs_facet_js = ""
    # S-64: the Watchlist / FEED cell / Health live-inputs module (window.SatMapsFeedHealth).
    # Reads the same EXISTING observation store (window.LIVE_SHORTLIST) and REUSES the
    # S-63 model layer (window.SatMapsObsFacet) + the S-60 graphic (window.SATMapsNeeded).
    # Inlined right after obs_facet.js; optional by construction.
    try:
        feed_health_js = (HERE / "ui" / "js" / "feed_health.js").read_text(encoding="utf-8")
    except OSError:
        feed_health_js = ""
    # S-67: the inline Explain disclosure (window.SATMapsAssistant). Renders explain
    # documents produced by the REAL S-65 validator + S-66 gate (facts / source /
    # generated / missing rows, refusal states); no network, no model call, no timers.
    # Inlined after feed_health.js; optional by construction.
    try:
        explain_js = (HERE / "ui" / "js" / "explain.js").read_text(encoding="utf-8")
    except OSError:
        explain_js = ""
    # S-70: the Analyst briefing surfaces (window.SatMapsAnalyst). Renders the
    # S-69 pack/report documents (posture, proposals, budget, confidence) with
    # PROPOSAL · NOT AN ORDER and named refusals; consumes the S-66 gate
    # semantics. No model call, no network, no timers, no order side effect.
    # Inlined after explain.js; optional by construction.
    try:
        analyst_js = (HERE / "ui" / "js" / "analyst.js").read_text(encoding="utf-8")
    except OSError:
        analyst_js = ""
    theme_analytics_js = (HERE / "ui" / "js" / "theme_analytics.js").read_text(encoding="utf-8")
    scripts_bundle = (
        f"<script>\n{copy_js}\n</script>\n"
        f"<script>\n{ICONS_DATA_JS}\n</script>\n"
        f"<script>\n{icons_js}\n</script>\n"
        f"<script>\n{viz_js}\n</script>\n"
        f"<script>\n{needed_js}\n</script>\n"
        f"<script>\n{obs_facet_js}\n</script>\n"
        f"<script>\n{feed_health_js}\n</script>\n"
        f"<script>\n{explain_js}\n</script>\n"
        f"<script>\n{analyst_js}\n</script>\n"
        f"<script>\n{d3_hierarchy_js}\n</script>\n"
        f"<script>\n{d3_quadtree_js}\n</script>\n"
        f"<script>\n{d3_dispatch_js}\n</script>\n"
        f"<script>\n{d3_timer_js}\n</script>\n"
        f"<script>\n{d3_force_js}\n</script>\n"
        f"<script>\n{vendor_js}\n</script>\n"
        f"<script>\n{indicators_js}\n</script>\n"
        f"<script>\n{levels_js}\n</script>\n"
        f"<script>\n{chart_tv_js}\n</script>\n"
        f"<script>\n{motion_js}\n</script>\n"
        f"<script>\n{heatmap_js}\n</script>\n"
        f"<script>\n{breadth_flow_js}\n</script>\n"
        f"<script>\n{breadth_command_js}\n</script>\n"
        f"<script>\n{card_js}\n</script>\n"
        f"<script>\n{mbi_js}\n</script>\n"
        f"<script>\n{lab_js}\n</script>\n"
        f"{screener_result_script}"
        f"<script>\n{screener_eval_js}\n</script>\n"
        f"<script>\n{screener_js}\n</script>\n"
        f"<script>\n{screener_draft_js}\n</script>\n"
        f"<script>\n{explore_js}\n</script>\n"
        f"<script>\n{journal_js}\n</script>\n"
        f"<script>\n{today_js}\n</script>\n"
        f"<script>\n{theme_analytics_js}\n</script>\n"
        f"<script>\n{(HERE / 'ui' / 'js' / 'setup_explanations.js').read_text(encoding='utf-8')}\n</script>\n"
        f"<script>\n{live_facet_js}\n</script>"
    )

    out = Path(args.out) if args.out else HERE / f"market_map_{payload['session']}.html"
    rendered_html = HTML_SHELL.format(
        session=payload["session"],
        traded=payload["traded"],
        mapped=payload["mapped"],
        unmapped=payload["unmapped"],
        etfs=payload["etfs"],
        source=html.escape(f"NSE end-of-day bhavcopy · session {payload['session']}"),
        regime_class=regime_name,
        regime_text=html.escape(f"{regime_name} ({substate_name})"),
        slope_word=slope_word,
        med_ret_str=f"{regime_data.get('medianReturn', 0.0):+0.2f}",
        med_ret_class="up" if regime_data.get("medianReturn", 0.0) >= 0 else "down",
        net_breadth_str=f"{regime_data.get('netBreadth', 0):+d}",
        adv_count=regime_data.get("advCount", 0),
        dec_count=regime_data.get("decCount", 0),
        breadth_pct=regime_data.get("breadthAbove50dma", 50.0),
        breadth_slope_abs=f"{abs(slope_val):0.1f}",
        slope_symbol="▲" if slope_val >= 0 else "▼",
        slope_class="up" if slope_val >= 0 else "down",
        breadth_20d=regime_data.get("breadthAbove20dma", 0.0),
        breadth_200d=regime_data.get("breadthAbove200dma", 0.0),
        net_nhnl=f"{regime_data.get('netNhnlRatio', 0.0):+0.1f}",
        vol_ratio=regime_data.get("volumeRatio", 1.0),
        med_rvol=regime_data.get("medRvol", 1.0),
        surge_count=regime_data.get("surgeCount", 0),
        med_atrp=regime_data.get("medAtrp", 3.0),
        dispersion_str=f"{regime_data.get('returnDispersion', 0.0):0.2f}",
        vol_state=regime_data.get("volState", "normal"),
        breadth_sparkline_svg=breadth_spark_svg,
        sessions_since_flip=sessions_since_flip,
        flip_plural="" if sessions_since_flip == 1 else "s",
        flip_session=regime_data.get("flipSession", "—"),
        base_rate_text=html.escape(base_rate_text),
        activity_str=html.escape(activity_str),
        hot_theme_pills="".join(hot_pills),
    )

    # markers injected AFTER .format(): their braces/backslashes never touch it
    rendered_html = rendered_html.replace("__INLINE_CSS__", APP_CSS)
    rendered_html = rendered_html.replace("__INLINE_APP_JS__", APP_JS)

    # S-05 (spec `:72`): new / moved up / moved down vs the previous published
    # artifact. The rank map comes from tools/sb_extract_strip.cjs reading that
    # artifact's OWN rendered strip — nothing is re-derived from builder internals.
    # Missing / unreadable file ⇒ the key stays ABSENT and the strip renders NO
    # arrows (unknown, never invented).
    if args.prev_strip:
        _pp = Path(args.prev_strip)
        if _pp.exists():
            try:
                _prev = json.loads(_pp.read_text(encoding="utf-8"))
                _rank: dict = {}
                for _r in _prev.get("rows", []):
                    _sym = str(_r.get("sym") or "").strip().upper()
                    if not _sym:
                        continue
                    _key = ("T:" if _r.get("kind") == "theme" else "S:") + _sym
                    if _r.get("pos") is not None:
                        _rank.setdefault(_key, _r["pos"])
                payload["discPrev"] = {
                    "session": _prev.get("compared_session"),
                    "source": _prev.get("source_artifact"),
                    "extracted_at": _prev.get("extracted_at"),
                    "rank": _rank,
                }
                print(f"discPrev : {len(_rank)} keys vs session {_prev.get('compared_session')} "
                      f"({_prev.get('source_artifact')})")
            except Exception as _ps_exc:
                print(f"[warn] --prev-strip unreadable — arrows stay unknown: {_ps_exc}", file=sys.stderr)
        else:
            print(f"[warn] --prev-strip file not found: {args.prev_strip}", file=sys.stderr)

    payload_json = json.dumps(payload, separators=(",", ":"))
    # fable: memory — the payload dict (~140 MB of python objects) has served its purpose
    # once it is serialised; the page only needs the JSON text. Keep the five scalars the
    # closing report prints, drop every alias into the dict (_rows/_data/_cols point at the
    # biggest member, payload["rows"]) and the dict itself, so dict + JSON + HTML are never
    # all resident together.
    _report = (payload["session"], payload["traded"], payload["mapped"], payload["etfs"], payload["unmapped"])
    _rows = _data = _cols = _roll = _tis = None
    del payload
    gc.collect()
    # G26-incident guard: NaN/Infinity in payload = invalid JS, breaks the whole page
    import re as _re
    nan_count = len(_re.findall(r'NaN|Infinity|-Infinity', payload_json))
    if nan_count:
        payload_json = _re.sub(r'NaN', 'null', payload_json)
        payload_json = _re.sub(r'Infinity', '1e308', payload_json)
        payload_json = _re.sub(r'(?<![\w])Infinity(?![\w])', '1e308', payload_json)
        payload_json = _re.sub(r'-Infinity', '-1e308', payload_json)
        print(f"[warn] payload contained {nan_count} NaN/Infinity values (replaced with null/1e999)")
    rendered_html = rendered_html.replace("__PAYLOAD_JSON__", payload_json)
    del payload_json  # fable: memory — 39 MB of JSON text, now copied into the page string
    rendered_html = rendered_html.replace("<!-- __INLINE_SCRIPTS__ -->", scripts_bundle)
    del scripts_bundle  # fable: memory
    # Appendix B: static shell markup carries __ICON:name:size__ tokens; they
    # become real inline <svg> here (after .format(), so nothing re-formats them).
    rendered_html = _inline_icons_into_shell(rendered_html)
    _write_text_chunked(out, rendered_html)
    print(f"session : {_report[0]} ({path.name})")
    print(f"stocks  : {_report[1]} traded | {_report[2]} industry-mapped | {_report[3]} ETFs | {_report[4]} unclassified")
    print(f"written : {out}  ({out.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
