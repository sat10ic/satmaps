# -*- coding: utf-8 -*-
"""Canonical as-of router history for PE_STATE (EXPANDING / CHOPPY + phase per session).

Why this module exists
----------------------
The router is a pure function of index bars, breadth and feeds dated on or before session t.
`market_state.compute_series(inp, upto=t)` already enforces that contract. The history was left empty
because two polykit caches disagreed on 194 of 802 overlapping sessions. The disagreement is root-caused in
design/research/ROUTER_HISTORY_DISAGREEMENT_2026-11-04.md; this module rebuilds the history with the current
nightly definition (R81 default) from data <= t only.

Definition source of truth
--------------------------
`web/tools/market_state.py` is unchanged for the nightly path. This module calls the same `compute_series`
and extracts the router/phase fields, so the canonical values are byte-identical to what the nightly writes
for the same inputs. Nothing here redefines the router or the phase.

Output
------
design/data/market_state_history_asof.jsonl: one row per bhav session in [start, end]:
  {session, router, phase, days_since_flush, variant_R55,
   inputs_asof: {index_last, breadth_last, vix_last},
   method_version, computed_at, provenance, warmup_inputs, input_gaps}

- persisted rows in design/data/market_state/<session>.json are authoritative and keep provenance `persisted`;
- all other rows are recomputed from data <= t and carry provenance `recomputed_asof`;
- a router that cannot be measured because the inputs are still short is `UNKNOWN_WARMUP` and
  `warmup_inputs` names the short input (e.g. `index_history: 5 of 200 sessions for the 200-session SMA`).

Chunking
--------
A single pass ending at the last requested session would leave the first ~430 sessions without frames or without
the 271-session W3 warm-up (this is exactly the old-cache warm-up defect). Chunks of CHUNK sessions ending at
their own last session are computed from a window of CHUNK + regime.LOAD_SESSIONS rows (1,100 at the defaults).
That margin matters twice: the W3 flush rule cannot judge the first 260 panel rows, and a flush just inside the
chunk's overlap would otherwise be missed, resetting `days_since_flush` at the chunk boundary (observed at
2012-08-13 in the first 2011-2023 build). With 1,100 rows the first returned row has 700 prior rows, 440 of them
judgeable, and the longest true `days_since_flush` in the 2011-2026 result is 115. Every row is still computed
from data <= its own session; the no-look-ahead tests prove that appending or removing later bars does not
change it. If a future flush gap exceeds ~440 sessions, raise CHUNK (or the lookback) before trusting dsf.
"""
from __future__ import annotations

import bisect
import datetime as dt
import gc
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import atomic_io  # noqa: E402  (replace-with-retry: Windows readers must not fail the write)
import market_state as M  # noqa: E402  (read-only use of the nightly definition)
import regime as RG  # noqa: E402

ROOT = HERE.parents[1]
HISTORY_PATH = ROOT / "design" / "data" / "market_state_history_asof.jsonl"
PERSISTED_DIR = ROOT / "design" / "data" / "market_state"
START, END = "2023-11-01", "2026-11-03"
EXTEND_START = "2011-01-01"    # R0: the earliest calendar year with a bhav store (2010-06-10 onward)
CHUNK = 400
METHOD_VERSION = "market_state.router_history.r81-asof.v1"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def bhav_sessions(start: str = START, end: str = END) -> list:
    """Bhav-store sessions in [start, end] (the nightly's session calendar).

    The CSV store starts 2010-06-10, the wide memmap 2015-01-01; the router history needs the CSV calendar so the
    2011-2014 rows are not mistaken for a missing store.
    """
    import bhav_store as BS  # noqa: WPS433  (read-only; no store write)
    return [str(d)[:10] for d, _p in BS.sessions(since=start, upto=end)]


def all_bhav_sessions() -> list:
    """The full bhav-store session calendar (needed to count a window that starts before `start`)."""
    import bhav_store as BS  # noqa: WPS433
    return [str(d)[:10] for d, _p in BS.sessions()]


def _window_valid(session: str, n: int, index_set: set, bhav_dates: list) -> tuple:
    """(valid index rows, first bhav session) in the last n bhav sessions ending at `session`."""
    pos = bisect.bisect_right(bhav_dates, session) - 1
    win = bhav_dates[max(0, pos - n + 1): pos + 1]
    return sum(1 for d in win if d in index_set), (win[0] if win else session)


def _warmup_and_gaps(session: str, row: dict, index_dates: list, bhav_dates: list) -> tuple:
    """Which router input is short (warm-up) or missing (a data gap) at this session."""
    index_set = set(index_dates)
    first_idx, last_idx = (index_dates[0], index_dates[-1]) if index_dates else (None, None)
    warm, gaps = [], []
    if not row["known"]:
        pos = bisect.bisect_right(bhav_dates, session) - 1
        if pos + 1 < RG.MIN_ROWS:
            warm.append(f"bhav_store: fewer than {RG.MIN_ROWS} sessions for the W3 flush rule")
        else:
            gaps.append("bhav_store: W3 regime inputs non-finite at this session "
                        "(no measurable liquid universe / idx3 / flush threshold)")
    if row["close"] is None:
        if first_idx is None:
            warm.append("index_history: no NIFTY 500 close/low on or before this session")
        elif session > last_idx:
            gaps.append(f"index_history: no NIFTY 500 row for this session (feed ends {last_idx})")
        elif session < first_idx:
            warm.append(f"index_history: feed starts {first_idx}; no NIFTY 500 row for this session yet")
        else:
            gaps.append("index_history: no usable NIFTY 500 close/low for this session")

    def _ema_reason(name: str, n: int, value):
        if value is not None:
            return
        valid, win_first = _window_valid(session, n, index_set, bhav_dates)
        if valid < n and first_idx is not None and win_first <= first_idx:
            warm.append(f"index_history: {valid} of {n} usable sessions for the {n}-session {name}")
        elif row["close"] is not None:
            gaps.append(f"index_history: no {n}-session {name} at this session")

    if row["sma200"] is None:
        valid, win_first = _window_valid(session, M.TREND_SMA, index_set, bhav_dates)
        if first_idx is not None and session >= first_idx and win_first <= first_idx:
            warm.append(f"index_history: {valid} of {M.TREND_SMA} usable sessions for the "
                        f"{M.TREND_SMA}-session SMA (feed starts {first_idx})")
        elif row["close"] is not None:
            gaps.append(f"index_history: {valid} of {M.TREND_SMA} valid closes for the {M.TREND_SMA}-session SMA")
    _ema_reason("EMA", M.CYCLE_EMA, row["ema21"])
    _ema_reason("EMA (phase)", M.MID_EMA, row["ema20"])
    _ema_reason("EMA (reclaim)", M.FAST_EMA, row["ema10"])
    if row["close"] is not None and row["cycle_r81"] is None and row["ema21"] is not None:
        gaps.append("index_history: no prior low for the R81 second-close rule")
    return warm, gaps


def _row_from_computed(session: str, row: dict, index_dates: list, bhav_dates: list, computed_at: str) -> dict:
    dsf = row["dsf"] if row["dsf"] is not None and row["dsf"] >= 0 else None
    warm, gaps = _warmup_and_gaps(session, row, index_dates, bhav_dates)
    state = row["state"]
    variant_r55 = row["state_r55"]
    if state == "UNKNOWN":
        state = "UNKNOWN_WARMUP" if warm else "UNKNOWN"
    if variant_r55 == "UNKNOWN" and warm:
        variant_r55 = "UNKNOWN_WARMUP"
    return {
        "session": session,
        "router": state,
        "phase": row["phase"],
        "days_since_flush": dsf,
        "variant_R55": variant_r55,
        "inputs_asof": {
            "index_last": M._r(row["close"], 2),
            "breadth_last": M._r(row["breadth"]["pct_above_50d"], 1),
            "vix_last": M._r(row["vix"]["close"], 2),
        },
        "method_version": METHOD_VERSION,
        "computed_at": computed_at,
        "provenance": "recomputed_asof",
        "warmup_inputs": warm,
        "input_gaps": gaps,
    }


def _persisted_row(session: str, warm: list, gaps: list) -> dict | None:
    """The nightly row for a session, when one was persisted. Nightly rows stay authoritative."""
    path = PERSISTED_DIR / f"{session}.json"
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as fh:
        d = json.load(fh)
    if str(d.get("session") or path.stem)[:10] != session:
        return None
    router = d.get("router") or {}
    state = ((router.get("state") or {}).get("value"))
    phase = ((d.get("phase") or {}).get("value"))
    dsf = ((d.get("days_since_flush") or {}).get("value"))
    r55 = (((router.get("variants") or {}).get("R55") or {}).get("value"))
    return {
        "session": session,
        "router": state if state is not None else "UNKNOWN",
        "phase": phase if phase is not None else "UNKNOWN",
        "days_since_flush": dsf,
        "variant_R55": r55,
        "inputs_asof": {
            "index_last": M._r(((router.get("index_close") or {}).get("value")), 2),
            "breadth_last": M._r((((d.get("breadth") or {}).get("pct_above_50d") or {}).get("value")), 1),
            "vix_last": M._r((((d.get("vix") or {}).get("close") or {}).get("value")), 2),
        },
        "method_version": str(d.get("schema") or M.SCHEMA),
        "computed_at": str(d.get("built_at") or ""),
        "provenance": "persisted",
        "warmup_inputs": warm,
        "input_gaps": gaps,
    }


def _window_covered(frames: dict, session: str, bhav_dates: list, sessions: int) -> bool:
    """True when the loaded price frames hold every bhav session of the window ending at `session`."""
    try:
        ix = [str(d)[:10] for d in frames["close"].index]
    except (KeyError, TypeError):
        return False
    if not ix or ix[-1] != session:
        return False
    pos = bisect.bisect_right(bhav_dates, session) - 1
    need = bhav_dates[max(0, pos - sessions + 1)]
    return ix[0] <= need


def _inputs_with_window(session: str, bhav_dates: list, sessions: int = RG.LOAD_SESSIONS):
    """`M.load_inputs(session)` with a price window of `sessions` bhav rows ending at `session`.

    The wide bhav memmap starts 2015-01-01, while the bhav CSVs start 2010-06-10. A session before 2015 (or a chunk
    whose window straddles that date) gets frames parsed from the CSVs by breadth_regime.window_frames, so the router
    sees the same window it would have seen from a store built from 2010. Every frame row is still dated on or before
    `session`. `compute_history` asks for `chunk + RG.LOAD_SESSIONS` rows: the W3 flush rule cannot judge its first 260
    panel rows, so a 700-row window with 400-session chunks would miss a flush just inside the overlap and reset
    `days_since_flush` at a chunk boundary.
    """
    inp = M.load_inputs(session)
    if not _window_covered(inp.frames, session, bhav_dates, sessions):
        import breadth_regime as BR  # noqa: WPS433  (local import: breadth_regime has no router dependency)
        inp.frames = BR.window_frames(session, sessions=sessions)
    return inp


def compute_history(start: str = START, end: str = END, chunk: int = CHUNK, *,
                    use_persisted: bool = True, computed_at: str | None = None) -> dict:
    """Canonical as-of rows for every bhav session in [start, end]. One causally-safe chunk at a time."""
    if chunk < 1:
        raise ValueError("chunk must be positive")
    sessions = bhav_sessions(start, end)
    if not sessions:
        raise RG.RegimeInputError(f"no bhav sessions in [{start}, {end}]")
    stamp = computed_at or dt.datetime.now(IST).isoformat(timespec="seconds")
    rows, mismatches, index_dates = [], [], []
    bhav_dates = all_bhav_sessions()
    lookback = chunk + RG.LOAD_SESSIONS
    for a in range(0, len(sessions), chunk):
        part = sessions[a:a + chunk]
        inp = _inputs_with_window(part[-1], bhav_dates, sessions=lookback)
        index_dates = sorted(inp.index)
        computed = M.compute_series(inp, upto=part[-1])
        by = {r["date"]: r for r in computed}
        del computed
        for session in part:
            row = by.get(session)
            if row is None:
                raise RG.RegimeInputError(f"compute_series returned no row for {session} (chunk ending {part[-1]})")
            warm, gaps = _warmup_and_gaps(session, row, index_dates, bhav_dates)
            out = _row_from_computed(session, row, index_dates, bhav_dates, stamp)
            persisted = _persisted_row(session, warm, gaps) if use_persisted else None
            if persisted is not None:
                if (persisted["router"], persisted["phase"], persisted["days_since_flush"]) != (
                        row["state"], row["phase"], (row["dsf"] if row["dsf"] is not None and row["dsf"] >= 0 else None)):
                    mismatches.append({
                        "session": session,
                        "persisted": [persisted["router"], persisted["phase"], persisted["days_since_flush"]],
                        "recomputed": [row["state"], row["phase"],
                                       (row["dsf"] if row["dsf"] is not None and row["dsf"] >= 0 else None)],
                    })
                out = persisted
            rows.append(out)
        del by, inp
        gc.collect()
    return {"rows": rows, "sessions": sessions, "mismatches": mismatches,
            "provenance_counts": _counts(rows, "provenance"), "router_counts": _counts(rows, "router"),
            "phase_counts": _counts(rows, "phase"), "first": rows[0]["session"], "last": rows[-1]["session"],
            "computed_at": stamp, "start": start, "end": end, "chunk": chunk, "method_version": METHOD_VERSION}


def _counts(rows: list, key: str) -> dict:
    out = {}
    for r in rows:
        out[str(r.get(key))] = out.get(str(r.get(key)), 0) + 1
    return dict(sorted(out.items()))


def write_history(rows: list, path: Path | str = HISTORY_PATH) -> str:
    """Atomic JSONL write: one row per line, sorted by session; never touches web/public/data."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    ordered = sorted(rows, key=lambda r: r["session"])
    with tmp.open("w", encoding="utf-8", newline="\n") as fh:
        for row in ordered:
            fh.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    atomic_io.replace_with_retry(str(tmp), str(p))
    return str(p)


def load_history(path: Path | str = HISTORY_PATH) -> dict:
    """{session: row} from the JSONL history (empty when the file does not exist)."""
    p = Path(path)
    if not p.exists():
        return {}
    out = {}
    with p.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                row = json.loads(line)
                out[str(row["session"])[:10]] = row
    return out


def router_map(path: Path | str = HISTORY_PATH) -> dict:
    """{session: router} with warm-up/missing rows resolved to UNKNOWN (the analysis-safe view)."""
    out = {}
    for session, row in load_history(path).items():
        state = row.get("router")
        out[session] = state if state in ("EXPANDING", "CHOPPY") else "UNKNOWN"
    return out


def extend_history(start: str = EXTEND_START, end: str | None = None, chunk: int = CHUNK, *,
                   path: Path | str = HISTORY_PATH, computed_at: str | None = None) -> dict:
    """Prepend rows to an existing history file without touching the rows already in it.

    The file is append-only in time: rows dated on or after the current first session are loaded verbatim and
    re-written unchanged; only sessions strictly before it are computed. This is the R0 extension rule (existing
    rows unchanged), and it also means a rerun after the index feed grew cannot silently rewrite an older
    warm-up row. `end=None` uses the last bhav session before the current first row.
    """
    p = Path(path)
    existing = load_history(p)
    bhav_dates = all_bhav_sessions()
    if existing:
        first = min(existing)
        pos = bisect.bisect_left(bhav_dates, first)
        last_new = bhav_dates[pos - 1] if pos > 0 else None
        if end is not None and (last_new is None or end < last_new):
            last_new = end
        if last_new is None or last_new < start:
            return {"rows_added": 0, "rows_existing": len(existing), "first": first,
                    "last": max(existing), "out": str(p), "note": "no earlier sessions to add"}
        result = compute_history(start, last_new, chunk, computed_at=computed_at)
    else:
        result = compute_history(start, end or bhav_dates[-1], chunk, computed_at=computed_at)
    added = {r["session"]: r for r in result["rows"]}
    for session, row in existing.items():
        if session not in added:
            added[session] = row
    ordered = sorted(added.values(), key=lambda r: r["session"])
    write_history(ordered, p)
    return {**{k: v for k, v in result.items() if k not in ("rows", "sessions")},
            "rows_added": len(result["rows"]), "rows_existing": len(existing),
            "rows_total": len(ordered), "first": ordered[0]["session"], "last": ordered[-1]["session"],
            "existing_rows_unchanged": all(added[s] is existing[s] for s in existing), "out": str(p)}


STUDY_ROUTER_STATES = ("EXPANDING", "CHOPPY")
STUDY_ROUTER_PROVENANCE = ("persisted", "recomputed_asof", "UNKNOWN_WARMUP")


def study_router_history(path: Path | str = HISTORY_PATH) -> dict:
    """Router-state join for the EP/IPO study producers.

    One source for both producers: the canonical as-of JSONL. A session absent from the file is
    left out of `states` (the caller maps it to UNKNOWN_HISTORY). A row whose router is measurable
    carries the row's provenance (`persisted` or `recomputed_asof`); a warm-up row carries
    `UNKNOWN_WARMUP`; a present row with no measurable router maps its state to UNKNOWN and keeps
    the row provenance. No state is read from the legacy persisted-only directory or a cache.
    """
    rows = load_history(path)
    states, provenance = {}, {}
    for session, row in rows.items():
        state = str(row.get("router") or "UNKNOWN")
        source = "persisted" if row.get("provenance") == "persisted" else "recomputed_asof"
        if state == "UNKNOWN_WARMUP":
            states[session] = "UNKNOWN_WARMUP"
            provenance[session] = "UNKNOWN_WARMUP"
        else:
            states[session] = state if state in STUDY_ROUTER_STATES else "UNKNOWN"
            provenance[session] = source
    dates = sorted(states)
    return {
        "states": states,
        "provenance": provenance,
        "sources": ["design/data/market_state_history_asof.jsonl"],
        "sessions": len(states),
        "from": dates[0] if dates else None,
        "to": dates[-1] if dates else None,
        "persisted_sessions": sum(1 for p in provenance.values() if p == "persisted"),
        "recomputed_sessions": sum(1 for p in provenance.values() if p == "recomputed_asof"),
        "warmup_sessions": sorted(s for s, p in provenance.items() if p == "UNKNOWN_WARMUP"),
        "router_counts": _counts([{"router": s} for s in states.values()], "router"),
        "provenance_counts": _counts([{"provenance": p} for p in provenance.values()], "provenance"),
        "point_in_time_basis": "as-of rows recomputed from data dated on or before each session; "
                               "persisted nightly rows keep precedence",
        "missing_policy": "UNKNOWN_HISTORY when the session is absent; a present row with no "
                          "measurable router is UNKNOWN_STATE; warm-up stays UNKNOWN_WARMUP in provenance",
    }


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Build the canonical as-of router history (JSONL).")
    ap.add_argument("--start", default=START)
    ap.add_argument("--end", default=END)
    ap.add_argument("--chunk", type=int, default=CHUNK)
    ap.add_argument("--out", default=str(HISTORY_PATH))
    ap.add_argument("--extend", action="store_true",
                    help="prepend rows before the current first session; existing rows are kept verbatim")
    ap.add_argument("--no-persisted", action="store_true", help="recompute every row, ignore persisted nightly rows")
    a = ap.parse_args(argv)
    if a.extend:
        result = extend_history(a.start, a.end, a.chunk, path=a.out)
        print(json.dumps({k: v for k, v in result.items() if k not in ("sessions",)}, indent=1))
        return 0
    result = compute_history(a.start, a.end, a.chunk, use_persisted=not a.no_persisted)
    path = write_history(result["rows"], a.out)
    summary = {k: v for k, v in result.items() if k not in ("rows", "sessions")}
    summary["out"] = path
    summary["rows"] = len(result["rows"])
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())


def append_live_row(session: str, market_state: dict, path: Path | str = HISTORY_PATH, root: Path | str | None = None, write: bool = True) -> dict:
    """DATA_BY_MOOD round 2: persist small/mid for a live session as an APPENDED history row (never rewrites existing rows).
    Inputs are on disk only: router/phase/days_since_flush/breadth from market_state.json, Smallcap 250 and Nifty 50 closes from
    design/data/feeds/index_history.jsonl. Returns {'row', 'status': 'exists' | 'appended' | 'skipped:<reason>'}.
    Assumption: market_state breadth.pct_above_50d is the same measure as the history breadth_last input."""
    import decision_strip as DS  # lazy: decision_strip imports mood_calendar only, no cycle at import time
    p = Path(path)
    existing = load_history(p)
    if session in existing:
        return {"row": existing[session], "status": "exists"}
    if not isinstance(market_state, dict) or market_state.get("session") != session:
        return {"row": None, "status": "skipped:market_state is not for this session"}
    rt = Path(root) if root else ROOT
    router = DS._value(market_state, "router", "state")
    phase = DS._value(market_state, "phase") if isinstance(market_state.get("phase"), dict) else market_state.get("phase")
    breadth = DS._value(market_state, "breadth", "pct_above_50d")
    dsf = market_state.get("days_since_flush")
    dsf = dsf.get("value") if isinstance(dsf, dict) else dsf
    missing: dict = {}
    closes = DS._index_closes(rt)
    smallcap = DS._index_return(closes, "NIFTY SMALLCAP 250", session, missing)
    nifty = DS._index_return(closes, "NIFTY 50", session, missing)
    if smallcap is None or breadth is None or not isinstance(router, str):
        return {"row": None, "status": "skipped:" + "; ".join(sorted(set(missing.values()) or {"router or breadth missing"}))}
    breadth = float(breadth)
    small_mid = DS.small_mid_state(smallcap, breadth)
    row = {
        "session": session, "router": router, "phase": phase, "days_since_flush": dsf,
        "variant_R55": router,
        "inputs_asof": {"index_last": (closes.get("NIFTY 50") or {}).get(session), "breadth_last": breadth, "vix_last": None},
        "method_version": "market_state.live_append.v1",
        "computed_at": dt.datetime.now(IST).isoformat(timespec="seconds"),
        "provenance": "live_append", "warmup_inputs": [], "input_gaps": [],
        "small_mid_state": small_mid, "effective_state": DS.effective_state(router, small_mid),
        "small_mid_inputs": {"smallcap_1m_pct": smallcap, "nifty_1m_pct": nifty, "breadth_pct": breadth,
                             "rule": "EXPANDING when Smallcap250 1m >= SMALL_MID_EXPANDING_RETURN_PCT and breadth >= SMALL_MID_EXPANDING_BREADTH_PCT, else CHOPPY (decision_strip.small_mid_state)"},
    }
    if existing and session < max(existing):
        return {"row": None, "status": "skipped:session precedes the last history row"}
    if not write:                                  # computed only: the history file is not touched (regime_dynamics stored outputs must match it)
        return {"row": row, "status": "computed"}
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    return {"row": row, "status": "appended"}