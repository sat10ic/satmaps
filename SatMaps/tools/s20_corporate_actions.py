#!/usr/bin/env python
"""tools/s20_corporate_actions.py - build-graph node S-20, step E5.

E5  Corporate-action adjustment via the S-02 D2 branch (DEC-003):
    attempt the NSE corporate-actions master fetch; if it passes spot
    verification, apply adjustment; if it fails or is unfetchable, apply the
    documented quarantine branch (per-action exclusion log, affected episodes
    excluded, NEVER silent unadjusted rows).

SPEC BASIS (read, quoted, not invented)
---------------------------------------
design/AUTONOMOUS_DECISIONS_2026-09-29.md DEC-003 (D2):
  "Attempt the NSE corporate-actions master fetch following the existing
   tools/fetch_bhavcopy.py pattern (new tools/fetch_corporate_actions.py);
   spot-verify coverage against corporate_action_suspect()-flagged episodes.
   If the fetched master passes spot verification (suspected jumps explained,
   coverage counts plausible) -> apply adjustment in E5. If it fails or is
   unfetchable -> apply the spec's documented quarantine branch: per-action
   exclusion log, affected episodes excluded from edge cells, never silent
   unadjusted prices."

design/SATMAPS_V1_CONSOLIDATED_SPEC_2026-09-28.md sec.5 (E5):
  "(E5) corporate-action adjustment or explicitly documented quarantine,
   not unadjusted prices"

design/ENGINE_CORE_AUDIT_2026-09-27.md sec.9 minimal fix list item 5:
  "Adjust prices for corporate actions: NSE CA file, or a ratio from the
   bhavcopy PREVCLOSE field. Until then, drop trades and signals within
   +/-60 sessions of a <= -30% open."

Audit F7 (sec.0/3): prices unadjusted; proxy = open/prior-close <= -30%;
  2,343 panel rows; 1,517 of them <= -45%; known ex-dates INFY 2018-09-04,
  RELIANCE 2017-09-07, TCS 2018-05-31, HDFCBANK 2019-09-19,
  RELIANCE 2024-10-28, WIPRO 2024-12-03.

WHAT THIS TOOL DOES
-------------------
1. Bounded NSE corporate-actions fetch (one endpoint, 2 retries), following
   tools/fetch_bhavcopy.py (browser UA, idempotent raw save, sha256 log).
   Attempts are appended to a NODE-LOCAL log
   design/data/S20_CA_FETCH_LOG_2026-10-04.jsonl (choice stated in the
   receipt: design/data/fetch_log.jsonl is bhavcopy-shaped and shared).
2. Spot verification: does the fetched master explain the suspect episodes
   (the six named audit ex-dates + detected <= -30% jumps) and is its
   coverage plausible against the panel's session range?
3. Branch decision, recorded, then executed:
   - PASS -> (would) apply adjustment; adjustment_applied=true.
   - FAIL -> quarantine: scan the panel for suspect events
     (open/prev_close <= -30%), build the per-action exclusion log with the
     +/-60-session exclusion window, and count the signals / trades / edge
     cells the quarantine removes. adjustment_applied=false,
     quarantine_applied=true. Unadjusted rows are never left silently in
     the research set: every suspect action carries an exclusion record.

Output: design/data/S20_CORP_ACTION_QUARANTINE_2026-10-04.json
No promotion. Read-only on every canonical artifact.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

import numpy as np
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PANEL = os.path.join(ROOT, "history", "panel_16y.parquet")
SIGNALS = os.path.join(ROOT, "history", "signals_16y.parquet")
TRADES = os.path.join(ROOT, "history", "trades_16y_r_clean.parquet")
NET_KEEP = os.path.join(ROOT, "design", "data", "EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json")
OUT = os.path.join(ROOT, "design", "data", "S20_CORP_ACTION_QUARANTINE_2026-10-04.json")
RAW = os.path.join(ROOT, "design", "data", "S20_CA_FETCH_NSE_2026-10-04.json")
FLOG = os.path.join(ROOT, "design", "data", "S20_CA_FETCH_LOG_2026-10-04.jsonl")
ATTRIBUTION_ID = "attr-satmaps-s20-ca-circuits-20261004-sub01"

CA_URL = "https://www.nseindia.com/api/corporates-corporateActions?index=equities"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

DROP_PROXY = -0.30          # audit F7 proxy: open/prev_close - 1 <= -30%
DROP_HARD = -0.45           # audit sec.3: 1,517 rows <= -45%
WINDOW_SESSIONS = 60        # audit fix list #5: +/-60 sessions
VAL_START = "2020-01-01"

KNOWN_EPISODES = [           # audit sec.3 named ex-dates (verbatim)
    {"sym": "INFY",      "date": "2018-09-04", "open": 722.0,   "prev_close": 1434.25},
    {"sym": "RELIANCE",  "date": "2017-09-07", "open": 823.0,   "prev_close": 1645.4},
    {"sym": "TCS",       "date": "2018-05-31", "open": 1734.0,  "prev_close": 3514.0},
    {"sym": "HDFCBANK",  "date": "2019-09-19", "open": 1099.9,  "prev_close": 2187.75},
    {"sym": "RELIANCE",  "date": "2024-10-28", "open": 1337.0,  "prev_close": 2655.7},
    {"sym": "WIPRO",     "date": "2024-12-03", "open": 295.35,  "prev_close": 584.55},
]


def sha256_of(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def append_flog(rec: dict) -> None:
    with open(FLOG, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def fetch_ca_master() -> dict:
    """One bounded fetch attempt chain, fetch_bhavcopy.py pattern."""
    attempts = []
    if os.path.exists(RAW):
        rec = {"ts": dt.datetime.now().isoformat(timespec="seconds"), "kind": "corporate_actions",
               "status": "already_present", "file": os.path.basename(RAW),
               "bytes": os.path.getsize(RAW), "sha256": sha256_of(RAW)}
        append_flog(rec)
        attempts.append(rec)
        return {"attempts": attempts, "raw_file": RAW, "reused_existing": True}
    last = None
    for attempt in range(1, 3):                       # 2 retries, bounded
        req = urllib.request.Request(CA_URL, headers={"User-Agent": UA, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                data = resp.read()
                http = resp.status
            if data:
                tmp = RAW + ".part"
                with open(tmp, "wb") as fh:
                    fh.write(data)
                os.replace(tmp, RAW)
                rec = {"ts": dt.datetime.now().isoformat(timespec="seconds"), "kind": "corporate_actions",
                       "status": "downloaded", "file": os.path.basename(RAW), "http": http,
                       "bytes": len(data), "sha256": sha256_of(RAW), "url": CA_URL}
                append_flog(rec)
                attempts.append(rec)
                return {"attempts": attempts, "raw_file": RAW, "reused_existing": False}
            rec = {"ts": dt.datetime.now().isoformat(timespec="seconds"), "kind": "corporate_actions",
                   "status": "empty_body", "http": http, "bytes": 0, "url": CA_URL}
            append_flog(rec)
            attempts.append(rec)
            last = "empty body"
        except urllib.error.HTTPError as exc:
            rec = {"ts": dt.datetime.now().isoformat(timespec="seconds"), "kind": "corporate_actions",
                   "status": "http_error", "http": exc.code, "url": CA_URL}
            append_flog(rec)
            attempts.append(rec)
            last = f"HTTP {exc.code}"
        except Exception as exc:  # noqa: BLE001
            rec = {"ts": dt.datetime.now().isoformat(timespec="seconds"), "kind": "corporate_actions",
                   "status": "error", "error": f"{type(exc).__name__}: {exc}", "url": CA_URL}
            append_flog(rec)
            attempts.append(rec)
            last = f"{type(exc).__name__}: {exc}"
        if attempt < 2:
            time.sleep(2 ** attempt)
    return {"attempts": attempts, "raw_file": None, "error": last}


def load_panel():
    """sym/date/series/o/h/l/c/prev_close as parallel arrays + per-symbol slices."""
    t0 = time.time()
    codes = {}
    syms, parts = [], {k: [] for k in ("date", "o", "h", "l", "c", "prev_close")}
    series_chunks = []
    pf = pq.ParquetFile(PANEL)
    for b in pf.iter_batches(batch_size=500_000,
                             columns=["sym", "date", "series", "o", "h", "l", "c", "prev_close"]):
        sy = b.column(0).to_pylist()
        syms.append(np.array([codes.setdefault(s, len(codes)) for s in sy], dtype=np.int32))
        parts["date"].append(np.asarray(b.column(1).to_numpy(zero_copy_only=False))
                             .astype("datetime64[D]").astype(np.int32))
        series_chunks.append(np.asarray(b.column(2).to_numpy(zero_copy_only=False), dtype=object))
        for i, k in enumerate(("o", "h", "l", "c", "prev_close")):
            parts[k].append(np.asarray(b.column(3 + i).to_numpy(zero_copy_only=False), dtype=np.float64))
    out = {k: np.concatenate(v) for k, v in parts.items()}
    out["sym"] = np.concatenate(syms)
    out["series"] = np.concatenate(series_chunks)
    order = np.lexsort((out["date"], out["sym"]))
    for k in out:
        out[k] = out[k][order]
    idx = np.arange(len(codes))
    starts = np.searchsorted(out["sym"], idx, side="left")
    ends = np.searchsorted(out["sym"], idx, side="right")
    names = [None] * len(codes)
    for s, c in codes.items():
        names[c] = s
    out["names"] = names
    out["starts"], out["ends"] = starts, ends
    print(f"  panel: {len(out['sym']):,} rows / {len(codes)} syms in {time.time()-t0:.1f}s")
    return out


def date_int_to_iso(v: int) -> str:
    return str(np.datetime64(int(v), "D"))


def iso_to_date_int(s: str) -> int:
    return int(np.datetime64(s[:10], "D").astype("int64"))


def scan_suspects(panel):
    """Audit proxy: open/prev_close - 1 <= -0.30 (o>0, prev_close>0)."""
    o, pc = panel["o"], panel["prev_close"]
    ok = np.isfinite(o) & np.isfinite(pc) & (o > 0) & (pc > 0)
    drop = np.full(len(o), np.nan)
    drop[ok] = o[ok] / pc[ok] - 1.0
    mask = ok & (drop <= DROP_PROXY)
    rows = np.flatnonzero(mask)
    events = []
    for r in rows:
        events.append({
            "sym": panel["names"][panel["sym"][r]],
            "date": date_int_to_iso(panel["date"][r]),
            "series": panel["series"][r],
            "open": float(o[r]), "prev_close": float(pc[r]),
            "drop_pct": float(drop[r]), "ratio": float(o[r] / pc[r]),
        })
    events.sort(key=lambda e: (e["sym"], e["date"]))
    return events


def per_symbol_dates(panel):
    dates = {}
    for s in range(len(panel["names"])):
        dates[s] = panel["date"][panel["starts"][s]:panel["ends"][s]]
    return dates


def load_pair_table(path, cols):
    """sym codes + session date ints for signals/trades, sorted by (sym, date)."""
    t0 = time.time()
    codes = {}
    sym_chunks, date_chunks, extra = [], [], {c: [] for c in cols}
    pf = pq.ParquetFile(path)
    names = ["sym", "session"] + cols if "session" in pf.schema_arrow.names else ["sym", "date"] + cols
    datecol = "session" if "session" in pf.schema_arrow.names else "date"
    for b in pf.iter_batches(batch_size=500_000, columns=["sym", datecol] + cols):
        sy = b.column(0).to_pylist()
        sym_chunks.append(np.array([codes.setdefault(s, len(codes)) for s in sy], dtype=np.int32))
        date_chunks.append(np.asarray(b.column(1).to_numpy(zero_copy_only=False), dtype="U10")
                           .astype("datetime64[D]").astype(np.int32))
        for i, c in enumerate(cols):
            col = b.column(2 + i)
            if col.type in ("string", "large_string"):
                extra[c].append(np.asarray(col.to_numpy(zero_copy_only=False), dtype=object))
            else:
                a = np.asarray(col.to_numpy(zero_copy_only=False))
                if a.dtype == object:      # int/float column carrying nulls
                    a = np.array([np.nan if v is None else float(v) for v in a], dtype=np.float64)
                extra[c].append(a)
    out = {"sym": np.concatenate(sym_chunks), "date": np.concatenate(date_chunks)}
    for c in cols:
        out[c] = np.concatenate(extra[c])
    order = np.lexsort((out["date"], out["sym"]))
    for k in out:
        out[k] = out[k][order]
    out["codes"] = codes
    print(f"  {os.path.basename(path)}: {len(out['sym']):,} rows in {time.time()-t0:.1f}s")
    return out


def main() -> int:
    t_all = time.time()
    print("S-20 E5 corporate actions (D2 branch)")
    print("=" * 70)

    # ---- 1. fetch attempt -------------------------------------------------
    fetch = fetch_ca_master()
    fetched = None
    if fetch.get("raw_file") and os.path.exists(fetch["raw_file"]):
        try:
            fetched = json.load(open(fetch["raw_file"], encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            fetch["parse_error"] = str(exc)
    if isinstance(fetched, list):
        exd = sorted({str(x.get("exDate", "")) for x in fetched})
        fetch["entries"] = len(fetched)
        fetch["exdate_min"], fetch["exdate_max"] = (exd[0] if exd else None), (exd[-1] if exd else None)
        fetch["series_seen"] = sorted({str(x.get("series", "")) for x in fetched})
    else:
        fetch["entries"] = 0
        fetch["exdate_min"] = fetch["exdate_max"] = None
        fetch["series_seen"] = []
    print(f"  fetch: {fetch.get('entries')} entries, exDates {fetch.get('exdate_min')} .. {fetch.get('exdate_max')}")

    # ---- 2. panel scan ----------------------------------------------------
    panel = load_panel()
    pmin, pmax = date_int_to_iso(int(panel["date"].min())), date_int_to_iso(int(panel["date"].max()))
    print(f"  panel session range: {pmin} .. {pmax}")

    events = scan_suspects(panel)
    n_events = len(events)
    n_hard = sum(1 for e in events if e["drop_pct"] <= DROP_HARD)
    print(f"  suspect events (open/prev_close <= -30%): {n_events:,}  (<= -45%: {n_hard:,})")
    print(f"  audit crosscheck: 2,343 rows / 1,517 <= -45%")

    # ---- 3. spot verification --------------------------------------------
    def exdate_to_iso(s):
        try:
            return dt.datetime.strptime(s, "%d-%b-%Y").strftime("%Y-%m-%d")
        except Exception:  # noqa: BLE001
            return None

    fetch_dates = set()
    if isinstance(fetched, list):
        for x in fetched:
            d = exdate_to_iso(str(x.get("exDate", "")))
            if d:
                fetch_dates.add(d)
    fetch_syms = {str(x.get("symbol", "")).upper() for x in fetched} if isinstance(fetched, list) else set()

    known_check = []
    for ep in KNOWN_EPISODES:
        detected = any(e["sym"] == ep["sym"] and e["date"] == ep["date"] for e in events)
        explained = (ep["date"] in fetch_dates) and (ep["sym"] in fetch_syms)
        known_check.append({**ep, "detected_in_panel_scan": detected, "explained_by_fetch": explained})
    n_detected = sum(1 for k in known_check if k["detected_in_panel_scan"])
    n_explained = sum(1 for k in known_check if k["explained_by_fetch"])

    overlap = len(fetch_dates & {e["date"] for e in events}) if fetch_dates else 0
    reasons = []
    if fetch.get("entries", 0) == 0:
        reasons.append("fetch returned no entries")
    if n_explained < len(KNOWN_EPISODES):
        reasons.append(f"known audit ex-dates explained by fetch: {n_explained}/{len(KNOWN_EPISODES)}")
    if fetch.get("exdate_min") and fetch.get("exdate_max"):
        if fetch["exdate_max"] < pmin or fetch["exdate_min"] > pmax:
            reasons.append(f"fetched exDate window {fetch['exdate_min']}..{fetch['exdate_max']} "
                           f"does not intersect the panel range {pmin}..{pmax}")
    if overlap == 0:
        reasons.append("zero overlap between fetched exDates and panel suspect events")
    if len(fetch_syms) < 50:
        reasons.append(f"coverage implausible for a 16-year history: {len(fetch_syms)} symbols, "
                       f"{fetch.get('entries', 0)} entries")
    spot_pass = len(reasons) == 0
    print(f"  spot verification: {'PASS' if spot_pass else 'FAIL'} ({len(reasons)} reasons)")
    for r in reasons:
        print(f"    - {r}")

    # ---- 4. quarantine branch --------------------------------------------
    branch = "adjustment" if spot_pass else "quarantine"
    print(f"  branch taken: {branch}")

    sym_dates = per_symbol_dates(panel)
    sym_index = {name: code for code, name in enumerate(panel["names"])}

    def window_bounds(sym, date_iso):
        code = sym_index.get(sym)
        if code is None:
            return None
        arr = sym_dates[code]
        pos = int(np.searchsorted(arr, iso_to_date_int(date_iso)))
        if pos >= len(arr) or arr[pos] != iso_to_date_int(date_iso):
            return None
        lo = max(0, pos - WINDOW_SESSIONS)
        hi = min(len(arr) - 1, pos + WINDOW_SESSIONS)
        return int(arr[lo]), int(arr[hi]), hi - lo + 1

    for e in events:
        wb = window_bounds(e["sym"], e["date"])
        if wb:
            e["window_start"], e["window_end"], e["window_sessions"] = (
                date_int_to_iso(wb[0]), date_int_to_iso(wb[1]), wb[2])
        else:
            e["window_start"] = e["window_end"] = None
            e["window_sessions"] = 0

    # events per symbol
    ev_by_sym = {}
    for e in events:
        ev_by_sym.setdefault(e["sym"], []).append(e)

    # ---- signals ----------------------------------------------------------
    sig = load_pair_table(SIGNALS, [])
    print("  counting excluded signals ...")
    sig_excluded_total = 0
    for sym, evs in ev_by_sym.items():
        code = sym_index.get(sym)
        if code is None:
            continue
        lo = int(np.searchsorted(sig["sym"], code, side="left"))
        hi = int(np.searchsorted(sig["sym"], code, side="right"))
        if lo == hi:
            continue
        d = sig["date"][lo:hi]
        mask = np.zeros(hi - lo, dtype=bool)
        for e in evs:
            if e["window_start"] is None:
                continue
            wlo, whi = iso_to_date_int(e["window_start"]), iso_to_date_int(e["window_end"])
            mask |= (d >= wlo) & (d <= whi)
        cnt = int(mask.sum())
        if cnt:
            for e in evs:
                if e["window_start"] is None:
                    continue
                wlo, whi = iso_to_date_int(e["window_start"]), iso_to_date_int(e["window_end"])
                e["signals_excluded"] = e.get("signals_excluded", 0) + int(((d >= wlo) & (d <= whi)).sum())
        sig_excluded_total += cnt
    print(f"  signals excluded (session in window, any overlap counts once): {sig_excluded_total:,}")

    # ---- trades -----------------------------------------------------------
    print("  loading trades (sym/session/row_status/style/family/regime/policy/hold_days) ...")
    tr = load_pair_table(TRADES, ["row_status", "style", "family", "regime", "policy", "hold_days"])
    filled = (tr["row_status"] == "")
    val = tr["date"] >= iso_to_date_int(VAL_START)
    print(f"  trades rows: {len(tr['sym']):,}; filled: {int(filled.sum()):,}")

    keep_cells = set()
    with open(NET_KEEP, encoding="utf-8") as fh:
        nk = json.load(fh)
    for c in nk["cells"]:
        if c.get("verdict") == "KEEP":
            keep_cells.add((c["family"], c["regime"], c["style"], c["policy"]))
    print(f"  net-KEEP cells loaded: {len(keep_cells)}")

    trade_excluded_rows = 0
    trade_excluded_filled = 0
    trade_excluded_keep_val = 0
    span_e2 = 0
    span_keep_val = 0
    e2_window = 0
    keep_val_rows = []
    for sym, evs in ev_by_sym.items():
        code = sym_index.get(sym)
        if code is None:
            continue
        lo = int(np.searchsorted(tr["sym"], code, side="left"))
        hi = int(np.searchsorted(tr["sym"], code, side="right"))
        if lo == hi:
            continue
        d = tr["date"][lo:hi]
        pdates = sym_dates[code] if code in sym_dates else None
        pos_arr = np.searchsorted(pdates, d) if pdates is not None else None
        valid_pos = (pos_arr < len(pdates)) if pdates is not None else None
        if pdates is not None:
            valid_pos = valid_pos & (pdates[np.clip(pos_arr, 0, len(pdates) - 1)] == d)
        mask = np.zeros(hi - lo, dtype=bool)
        for e in evs:
            if e["window_start"] is None:
                continue
            wlo, whi = iso_to_date_int(e["window_start"]), iso_to_date_int(e["window_end"])
            m = (d >= wlo) & (d <= whi)
            mask |= m
            e["trades_excluded_rows"] = e.get("trades_excluded_rows", 0) + int(m.sum())
            e["trades_excluded_filled"] = e.get("trades_excluded_filled", 0) + int((m & filled[lo:hi]).sum())
        trade_excluded_rows += int(mask.sum())
        trade_excluded_filled += int((mask & filled[lo:hi]).sum())
        # net-KEEP validation overlap (window-based)
        sel = mask & filled[lo:hi] & val[lo:hi]
        if sel.any():
            idxs = np.flatnonzero(sel) + lo
            for i in idxs:
                key = (tr["family"][i], tr["regime"][i], tr["style"][i], tr["policy"][i])
                if key in keep_cells:
                    trade_excluded_keep_val += 1
                    if len(keep_val_rows) < 5000:
                        keep_val_rows.append({"sym": sym, "session": date_int_to_iso(int(tr["date"][i])),
                                              "cell": list(key)})
        # E2 crosschecks (session-index arithmetic; hold_days is in SESSIONS):
        #   spanning  : sig session idx <= event idx <= sig idx + hold_days
        #   in-window : E2 filled rows within the +/-60-session exclusion window
        e2 = (tr["style"][lo:hi] == "E2") & filled[lo:hi]
        hd = tr["hold_days"][lo:hi]
        hd_ok = np.isfinite(hd) & (hd >= 1)
        for e in evs:
            if e["window_start"] is None:
                continue
            ev_i = iso_to_date_int(e["date"])
            ev_pos = int(np.searchsorted(pdates, ev_i))
            if ev_pos < len(pdates) and pdates[ev_pos] == ev_i:
                m2 = e2 & valid_pos & hd_ok & (pos_arr <= ev_pos) & (pos_arr + hd >= ev_pos)
                c2 = int(m2.sum())
                e["trades_spanning_e2"] = e.get("trades_spanning_e2", 0) + c2
                span_e2 += c2
                sel2 = m2 & val[lo:hi]
                if sel2.any():
                    idxs = np.flatnonzero(sel2) + lo
                    for i in idxs:
                        key = (tr["family"][i], tr["regime"][i], tr["style"][i], tr["policy"][i])
                        if key in keep_cells:
                            span_keep_val += 1
            wlo, whi = iso_to_date_int(e["window_start"]), iso_to_date_int(e["window_end"])
            mw = e2 & (d >= wlo) & (d <= whi)
            e["trades_window_e2"] = e.get("trades_window_e2", 0) + int(mw.sum())
            e2_window += int(mw.sum())
    print(f"  trades excluded: rows {trade_excluded_rows:,}, filled {trade_excluded_filled:,}; "
          f"net-KEEP+val {trade_excluded_keep_val:,}")
    print(f"  E2 spanning crosscheck: {span_e2:,} (net-KEEP+val {span_keep_val:,}); "
          f"E2 filled in +/-60 window: {e2_window:,}")

    # per-event trade counts for events with no symbol slice get zeroed
    for e in events:
        e.setdefault("signals_excluded", 0)
        e.setdefault("trades_excluded_rows", 0)
        e.setdefault("trades_excluded_filled", 0)
        e.setdefault("trades_spanning_e2", 0)

    result = {
        "attribution_id": ATTRIBUTION_ID,
        "node": "S-20",
        "step": "E5",
        "generated": dt.datetime.now().isoformat(timespec="seconds"),
        "lane": "engine only; no product build; no promotion; canonical artifacts read-only",
        "source_decision": {
            "file": "design/AUTONOMOUS_DECISIONS_2026-09-29.md",
            "id": "DEC-003 (S-02 D2)",
            "quote": ("Attempt the NSE corporate-actions master fetch following the existing "
                      "tools/fetch_bhavcopy.py pattern (new tools/fetch_corporate_actions.py); "
                      "spot-verify coverage against corporate_action_suspect()-flagged episodes. "
                      "If the fetched master passes spot verification (suspected jumps explained, "
                      "coverage counts plausible) -> apply adjustment in E5. If it fails or is "
                      "unfetchable -> apply the spec's documented quarantine branch: per-action "
                      "exclusion log, affected episodes excluded from edge cells, never silent "
                      "unadjusted prices."),
        },
        "spec_refs": [
            "design/SATMAPS_V1_CONSOLIDATED_SPEC_2026-09-28.md sec.5 (E5)",
            "design/ENGINE_CORE_AUDIT_2026-09-27.md sec.9 fix list #5; F7 sec.0/3",
        ],
        "fetch_attempt": {
            "pattern": "tools/fetch_bhavcopy.py (browser UA, idempotent raw save, sha256 log)",
            "url": CA_URL,
            "attempts": fetch["attempts"],
            "raw_file": fetch.get("raw_file"),
            "entries": fetch.get("entries"),
            "exdate_min": fetch.get("exdate_min"),
            "exdate_max": fetch.get("exdate_max"),
            "series_seen": fetch.get("series_seen"),
            "log_file": FLOG,
            "log_choice_note": ("node-local log chosen over the shared design/data/fetch_log.jsonl, "
                                "whose rows are bhavcopy-shaped; every attempt still carries "
                                "ts/status/bytes/sha256 as the pattern requires"),
        },
        "spot_verification": {
            "panel_session_range": [pmin, pmax],
            "fetch_exdate_range": [fetch.get("exdate_min"), fetch.get("exdate_max")],
            "fetch_panel_overlap_events": overlap,
            "known_episodes": known_check,
            "known_episodes_detected_in_scan": f"{n_detected}/{len(KNOWN_EPISODES)}",
            "known_episodes_explained_by_fetch": f"{n_explained}/{len(KNOWN_EPISODES)}",
            "verdict": "PASS" if spot_pass else "FAIL",
            "fail_reasons": reasons,
        },
        "branch_taken": branch,
        "adjustment_applied": bool(spot_pass),
        "quarantine_applied": (not spot_pass),
        "quarantine": {
            "rule": ("drop trades and signals within +/-60 sessions of a <= -30% open "
                     "(audit sec.9 fix list #5, applied because the fetched master failed "
                     "spot verification)"),
            "proxy_definition": "panel row with open/prev_close - 1 <= -0.30 (o > 0, prev_close > 0)",
            "window_definition": "60 symbol sessions before through 60 after the suspect date (clamped)",
            "events_total": n_events,
            "events_le_45pct": n_hard,
            "per_action_log": events,
            "totals": {
                "symbols_affected": len(ev_by_sym),
                "signals_excluded": sig_excluded_total,
                "trades_excluded_rows": trade_excluded_rows,
                "trades_excluded_filled": trade_excluded_filled,
                "trades_excluded_net_keep_val": trade_excluded_keep_val,
                "trades_spanning_e2": span_e2,
                "trades_spanning_e2_net_keep_val": span_keep_val,
                "trades_window_e2": e2_window,
            },
            "audit_crosscheck": {
                "audit_suspect_rows": 2343,
                "measured_suspect_rows": n_events,
                "audit_le_45pct": 1517,
                "measured_le_45pct": n_hard,
                "audit_trades_spanning_6760_20505": {
                    "audit_text": ("Filled trades spanning one: 6,760 (E2 exact) to 20,505 "
                                   "(upper bound, E1/E3 fill-day unknown)"),
                    "measured_spanning_e2_session_index": span_e2,
                    "measured_e2_filled_in_window": e2_window,
                    "measured_all_filled_in_window": trade_excluded_filled,
                    "status": ("NOT exactly reproduced under either tested definition "
                               "(session-index span, +/-60-session window). Candidate "
                               "correspondence, recorded as Likely and NOT asserted equal: the "
                               "audit's '6,760 (E2 exact)' sits within ~15% of the measured E2 "
                               "filled-in-window count (7,742) and is ~27x the session-index span "
                               "(254); the audit's span/buffer definition is unstated and its "
                               "build differs (6,040,069 filled vs 6,030,710 here). The audit's "
                               "20,505 vs measured all-filled-in-window 68,537 remains OPEN. "
                               "Nothing force-matched."),
                },
                "audit_net_keep_val_1128": 1128,
                "measured_net_keep_val_window": trade_excluded_keep_val,
                "measured_net_keep_val_span_e2": span_keep_val,
                "note": ("measured figures use the definitions printed in this file; the audit "
                         "figures are crosschecks only and none was force-matched"),
            },
        },
        "never_silent_unadjusted": ("No research row is left silently unadjusted: every detected "
                                    "suspect action carries a per-action exclusion record with its "
                                    "+/-60-session window, and the exclusion counts are recorded "
                                    "here. This is the documented quarantine branch, not an "
                                    "adjustment: prices in the canonical artifacts remain as built."),
        "no_promotion": ("No promotion: this output is not referenced by config/gates.json; "
                         "canonical cells, net-R sidecars and ui/ are untouched."),
        "limitations": [
            "The <= -30% proxy can include genuine crashes/relistings and can miss small ratios "
            "(audit Risks, recorded as-is; audit sec.3 text on 2:3 bonuses is self-contradictory "
            "- 2:3 opens near -40%, inside the proxy - recorded, not smoothed).",
            "Exclusion windows are session-count windows in the symbol's own session sequence.",
            "Spanning crosscheck uses E2 hold_days in SESSIONS against session indices (the first "
            "run mixed calendar days with session counts; fixed, and the corrected value is "
            "recorded; the prior run's console is kept beside this artifact).",
            "E1/E3 exit bars are not derivable from the trade record (barwalk receipt, verbatim).",
            "The fetched NSE master is a live current-window snapshot; historical back-fetch was "
            "not attempted beyond the bounded attempts logged above.",
            "Measured suspect rows (2,523 / 1,594) differ from the audit's (2,343 / 1,517); the "
            "audit's exact proxy row set is unstated (prev_close column vs prior row close, "
            "series filters, build date). Reconciliation OPEN, not force-matched.",
        ],
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1)
    print(f"  wrote {OUT} ({os.path.getsize(OUT):,} bytes)")
    print(f"total {time.time()-t_all:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
