"""Special trading sessions (DATA_SPECIAL_SESSION_MUHURAT 2026-11-08).

Calendar: design/data/special_sessions.json. A special session's prices count everywhere; its volume and turnover are excluded from
every 20-session normal (volume_excluded). This module is the only reader of the calendar. Dates are never hard-coded elsewhere.

Wiring status (honest): the calendar, the lookup, the freshness flag and the registry entry are live. The volume-window exclusion is NOT
yet wired into panel.py / features / footprint.py / monitor windows; volume_excluded() is the function those builders must call.
"""
from __future__ import annotations

import datetime as dt
import json
import os
from typing import Optional

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CAL = os.path.join(ROOT, "design", "data", "special_sessions.json")
DATA = os.path.join(HERE, "..", "public", "data")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
KINDS = ("MUHURAT", "SPECIAL_SESSION")


def load(path: str = CAL) -> list:
    """Validated entries, sorted by date. A malformed entry raises (never silently ignored)."""
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    out = []
    for e in doc.get("sessions") or []:
        d = dt.date.fromisoformat(e["date"])
        if e.get("kind") not in KINDS:
            raise ValueError(f"unknown kind for {e['date']}: {e.get('kind')}")
        mins = e.get("minutes")
        if mins is not None and (not isinstance(mins, int) or mins <= 0):
            raise ValueError(f"minutes must be a positive int or null for {e['date']}")
        out.append({"date": d.isoformat(), "kind": e["kind"], "minutes": mins,
                    "volume_excluded": bool(e.get("volume_excluded", True)), "note": e.get("note", "")})
    return sorted(out, key=lambda x: x["date"])


def for_date(date: str, entries: Optional[list] = None) -> Optional[dict]:
    for e in (entries if entries is not None else load()):
        if e["date"] == date:
            return e
    return None


def volume_excluded(dates, entries: Optional[list] = None):
    """Shared volume mask. A single date string -> bool; any iterable of dates -> list[bool] in the same order.
    True means the session's volume and turnover must not enter a 20-session normal or a z-score window."""
    cal = entries if entries is not None else load()
    if isinstance(dates, str):
        e = for_date(dates, cal)
        return bool(e and e["volume_excluded"])
    flags = {e["date"]: bool(e["volume_excluded"]) for e in cal}
    return [bool(flags.get(str(d)[:10], False)) if d else False for d in dates]


def stamp_freshness(data_dir: str = DATA, today: Optional[dt.date] = None, path: Optional[str] = None) -> dict:
    """Write `special_session` into freshness.json: the entry for `today` (IST) or null. Atomic. Returns the block written."""
    today = today or dt.datetime.now(IST).date()
    entry = for_date(today.isoformat())
    block = ({"date": entry["date"], "kind": entry["kind"], "minutes": entry["minutes"],
              "volume_excluded": entry["volume_excluded"],
              "line": f"Data as of {today.day} {today:%b} {entry['kind'].title()} session "
                      + (f"({entry['minutes']} min): " if entry["minutes"] else ": ") + "prices counted, volume not compared"}
             if entry else None)
    p = path or os.path.join(data_dir, "freshness.json")
    try:
        with open(p, encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, ValueError):
        doc = {}
    doc["special_session"] = block
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, p)
    return {"special_session": block}


REG = [
    dict(id="special_session_volume_excluded", name="Special session: volume and turnover excluded from 20-session normals",
         status="UNTESTED", role="display", fit_hook=None,
         source="design/ux_overhaul/briefs/DATA_SPECIAL_SESSION_MUHURAT_2026-11-08.md; design/data/special_sessions.json (NSE circular not in repo)",
         evidence="Rule from the owner's brief: prices count, volume does not compare. Window wiring not yet done; see special_sessions.py docstring.",
         notes_limitations="Calendar holds 2 confirmed entries; 2016-2025 Muhurat dates are not listed (not confirmable in the repo)."),
]


def sync_registry(path: Optional[str] = None) -> list:
    import registry as REGI
    return REGI.register(REG, path)


# ---- shared volume-window helpers (second pass). Flags come from special_flags(dates); True = the bar's volume is excluded.
# Windows are "as if the special bars were absent": they take the last n NON-special values, never a shrunk window.
_CAL_CACHE = {}


def _cal():
    """Calendar loaded once per process (the nightly and the builders call the helpers many times)."""
    if "cal" not in _CAL_CACHE:
        _CAL_CACHE["cal"] = load()
    return _CAL_CACHE["cal"]


def special_flags(dates):
    """Per-bar bool array for a list of session dates (ISO strings or dates). Calendar-driven."""
    import numpy as _np
    return _np.asarray(volume_excluded(list(dates), _cal()), dtype=bool)


def tail_list(values, special, end, n):
    """Up to n most recent NON-special values strictly before index `end`, oldest first."""
    out = []
    j = end - 1
    while j >= 0 and len(out) < n:
        if not special[j]:
            out.append(values[j])
        j -= 1
    return out[::-1]


def tail_mean(values, special, end, n):
    xs = tail_list(values, special, end, n)
    return float(sum(xs) / len(xs)) if xs else float("nan")


def slice_mean(values, special, lo, hi):
    """Mean of the NON-special values in [lo, hi)."""
    xs = [values[j] for j in range(max(0, lo), hi) if not special[j]]
    return float(sum(xs) / len(xs)) if xs else float("nan")


def index_mean(values, special, idxs):
    xs = [values[j] for j in idxs if not special[j]]
    return float(sum(xs) / len(xs)) if xs else float("nan")


def keep_list(values, special):
    return [x for x, s_ in zip(values, special) if not s_]


def roll_stat(values, special, n, minp, how="mean", shift=0):
    """Rolling stat over the NON-special rows only (compressed series), mapped back to the full index. Special rows get NaN.
    shift=1 gives the prior-session stat (today excluded), exactly like the builders' .shift(1) over normal sessions."""
    import numpy as _np
    import pandas as _pd
    keep = ~_np.asarray(special, dtype=bool)
    comp = _pd.Series(_np.asarray(values, dtype="float64")[keep])
    r = getattr(comp.rolling(n, min_periods=minp), how)()
    if shift:
        r = r.shift(shift)
    out = _np.full(len(keep), _np.nan)
    out[keep] = r.to_numpy()
    return out
