# -*- coding: utf-8 -*-
"""Event chips for snipes and archetype candidates.

Windows are NSE trading sessions from stamps.is_trading_day / stamps.sessions_between
(weekends and web/tools/nse_holidays.json, including 2026-10-20). Nothing here is an order.

  RESULTS_AHEAD   meeting date is 0 to 3 sessions ahead of --session.
                  Severity HIGH at 0-1, MEDIUM at 2-3.
  JUST_REPORTED   reaction day 1 or 2. After and Holiday react the next session.
                  During and Pre react the same session (or the next session when the
                  filing day itself is not a session). Unknown timing has no anchor.
  CLEAR           both event inputs were read and nothing sits in those windows.

A filing dated after --session is ignored. A board meeting whose intimation is dated
after --session is ignored. A filing takes the place of a meeting warning only when
the filing day, or that filing's reaction day, is the meeting day and the reaction
has started.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

_FILE = Path(__file__).resolve()
_TOOLS = _FILE.parents[2]  # web/tools
_WEB = _FILE.parents[3]    # web
_SAT = _FILE.parents[4]    # SatMaps
if str(_TOOLS) not in sys.path:
    sys.path.insert(0, str(_TOOLS))
import stamps  # noqa: E402

SCHEMA = 1
AHEAD_MAX = 3
UNKNOWN_LOOKBACK = 3
_MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_FIELDS = ("s", "source", "eventStatus", "eventDate", "sessionsAway", "severity", "chip", "evidenceSource")
_SEV = {"HIGH": 0, "MEDIUM": 1, "UNKNOWN": 2}
_ST = {"RESULTS_AHEAD": 0, "JUST_REPORTED": 1}


def default_paths():
    data = _WEB / "public" / "data"
    merged = _SAT / "design" / "data" / "feeds" / "ep_earnings_merged.jsonl"
    legacy = _SAT / "design" / "data" / "ep_earnings.jsonl"
    return {
        "setups": data / "setups.json",
        "archetypes": data / "archetypes.json",
        "in_play": data / "in_play.json",
        "earnings": merged if merged.is_file() or not legacy.is_file() else legacy,
        "out": data / "_bakeoff" / "grok_event_guard.json",
    }


def _day(value):
    if not value:
        return None
    try:
        return dt.date.fromisoformat(str(value)[:10]).isoformat()
    except ValueError:
        return None


def fmt_day(iso):
    d = dt.date.fromisoformat(iso[:10])
    return f"{d.day}-{_MON[d.month - 1]}"


def _trading(iso):
    return stamps.is_trading_day(dt.date.fromisoformat(iso[:10]))


def next_trading_day(iso):
    d = dt.date.fromisoformat(iso[:10]) + dt.timedelta(days=1)
    for _ in range(14):
        if stamps.is_trading_day(d):
            return d.isoformat()
        d += dt.timedelta(days=1)
    raise RuntimeError(f"no NSE session within 14 days after {iso}")


def sessions_away(session, event):
    """Signed session distance. Positive when event is after session. 0 when equal."""
    return stamps.sessions_between(session[:10], event[:10])


def reaction_day(filing_day, timing):
    """First reaction session, or None when timing has no anchor."""
    if timing in ("After", "Holiday"):
        return next_trading_day(filing_day)
    if timing in ("During", "Pre"):
        if _trading(filing_day):
            return filing_day
        return next_trading_day(filing_day)
    return None


def _norm_timing(value):
    if value is None:
        return "Unknown"
    text = str(value).strip()
    if not text or text.lower() == "unknown":
        return "Unknown"
    if text in ("After", "During", "Pre", "Holiday"):
        return text
    titled = text[:1].upper() + text[1:].lower()
    return titled if titled in ("After", "During", "Pre", "Holiday") else "Unknown"


def _load_json(path):
    if path is None or not Path(path).is_file():
        return None, "missing"
    try:
        return json.loads(Path(path).read_text(encoding="utf-8")), None
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"unreadable ({exc.__class__.__name__})"


def _symbols(doc, which):
    if not isinstance(doc, dict):
        return []
    rows = doc.get("candidates") if which == "archetypes" else (doc.get("snipes") or {}).get("candidates")
    out = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        sym = str(row.get("s") or row.get("symbol") or "").strip().upper()
        if sym:
            out.append(sym)
    return out


def _meetings(doc):
    if not isinstance(doc, dict) or not isinstance(doc.get("eventsAhead"), list):
        return None
    by = {}
    for row in doc["eventsAhead"]:
        if not isinstance(row, dict):
            continue
        sym = str(row.get("s") or row.get("symbol") or "").strip().upper()
        when = _day(row.get("meetingDate"))
        if not sym or not when:
            continue
        by.setdefault(sym, []).append({"meetingDate": when, "intimated": _day(row.get("intimated"))})
    return by


def _filings(path):
    if path is None or not Path(path).is_file():
        return None
    by = {}
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(row, dict) or row.get("isUpcoming"):
            continue
        sym = str(row.get("symbol") or row.get("s") or "").strip().upper()
        filed = _day(row.get("filing_day"))
        if not sym or not filed:
            continue
        by.setdefault(sym, []).append({"filing_day": filed, "timing": _norm_timing(row.get("timing"))})
    return by


def _chip_ahead(event_date, n):
    word = "session" if n == 1 else "sessions"
    return f"Results {fmt_day(event_date)}, {n} {word} away: don't enter before; EP watch after"


def _chip_reported(filing_day, timing, day_n):
    note = {
        "After": "filed after the close; reacts the next session",
        "Holiday": "filed on a non-trading day; reacts the next session",
        "During": "filed during the session; reacts the same session",
        "Pre": "filed before the open; reacts the same session",
    }.get(timing, "timing unknown: no reaction-day anchor")
    if timing == "Unknown":
        return f"Results {fmt_day(filing_day)}, timing unknown: no reaction-day anchor"
    return f"Results {fmt_day(filing_day)}, reaction day {day_n} ({note})"


def _filing_covers(filing, meeting, session):
    """True when this filing is the meeting's print and its reaction has started."""
    filed = filing["filing_day"]
    if filed > session:
        return False
    meet = meeting["meetingDate"]
    anchor = reaction_day(filed, filing["timing"])
    if filed != meet and anchor != meet:
        return False
    if anchor is None:
        return filed == meet
    return session >= anchor


def _hits_for(sym, session, meetings, filings, evidence_name):
    hits = []
    for meeting in meetings.get(sym, []):
        intimated = meeting["intimated"]
        if intimated and intimated > session:
            continue
        if meeting["meetingDate"] < session:
            continue
        if any(_filing_covers(f, meeting, session) for f in filings.get(sym, [])):
            continue
        away = sessions_away(session, meeting["meetingDate"])
        if not 0 <= away <= AHEAD_MAX:
            continue
        severity = "HIGH" if away <= 1 else "MEDIUM"
        hits.append({
            "eventStatus": "RESULTS_AHEAD",
            "eventDate": meeting["meetingDate"],
            "sessionsAway": away,
            "severity": severity,
            "chip": _chip_ahead(meeting["meetingDate"], away),
            "evidenceSource": "in_play.eventsAhead",
            "_sev": _SEV[severity],
            "_st": _ST["RESULTS_AHEAD"],
            "_dist": away,
            "_date": meeting["meetingDate"],
        })
    for filing in filings.get(sym, []):
        filed = filing["filing_day"]
        if filed > session:
            continue
        timing = filing["timing"]
        anchor = reaction_day(filed, timing)
        if anchor is None:
            back = sessions_away(filed, session)
            if 0 <= back <= UNKNOWN_LOOKBACK:
                hits.append({
                    "eventStatus": "JUST_REPORTED",
                    "eventDate": filed,
                    "sessionsAway": None,
                    "severity": "UNKNOWN",
                    "chip": _chip_reported(filed, "Unknown", None),
                    "evidenceSource": evidence_name,
                    "_sev": _SEV["UNKNOWN"],
                    "_st": _ST["JUST_REPORTED"],
                    "_dist": back,
                    "_date": filed,
                })
            continue
        day_n = 1 if session == anchor else (2 if session == next_trading_day(anchor) else None)
        if day_n is None:
            continue
        severity = "HIGH" if day_n == 1 else "MEDIUM"
        away = sessions_away(session, anchor)
        hits.append({
            "eventStatus": "JUST_REPORTED",
            "eventDate": filed,
            "sessionsAway": away,
            "severity": severity,
            "chip": _chip_reported(filed, timing, day_n),
            "evidenceSource": evidence_name,
            "_sev": _SEV[severity],
            "_st": _ST["JUST_REPORTED"],
            "_dist": abs(away),
            "_date": filed,
        })
    return hits


def _row(sym, source, **fields):
    base = {
        "s": sym,
        "source": source,
        "eventStatus": fields["eventStatus"],
        "eventDate": fields.get("eventDate"),
        "sessionsAway": fields.get("sessionsAway"),
        "severity": fields.get("severity"),
        "chip": fields["chip"],
        "evidenceSource": fields.get("evidenceSource"),
    }
    return {k: base[k] for k in _FIELDS}


def _clear(sym, source):
    return _row(
        sym, source,
        eventStatus="CLEAR",
        chip="Clear: no results within 0-3 sessions ahead or reaction day 1-2",
    )


def _unavailable(sym, source, missing):
    joined = ", ".join(missing)
    return _row(
        sym, source,
        eventStatus="UNAVAILABLE",
        chip=f"Event check incomplete: {joined} missing; not marked clear",
    )


def _stamp():
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30))
    return dt.datetime.now(ist).isoformat(timespec="seconds")


def _empty_counts():
    return {
        "candidates": 0,
        "RESULTS_AHEAD": 0,
        "JUST_REPORTED": 0,
        "CLEAR": 0,
        "UNAVAILABLE": 0,
        "HIGH": 0,
        "MEDIUM": 0,
        "UNKNOWN": 0,
        "bySource": {"snipes": 0, "archetypes": 0, "both": 0},
    }


def build(session, paths):
    """Return the event-guard document. Missing inputs degrade; they do not raise."""
    paths = dict(paths)
    problems = []
    setups, setups_err = _load_json(paths.get("setups"))
    arch, arch_err = _load_json(paths.get("archetypes"))
    play, play_err = _load_json(paths.get("in_play"))
    if setups_err:
        problems.append(f"setups.json {setups_err}")
    if arch_err:
        problems.append(f"archetypes.json {arch_err}")
    if play_err:
        problems.append(f"in_play.json {play_err}")

    meetings = _meetings(play) if play_err is None else None
    if play_err is None and meetings is None:
        problems.append("in_play.json has no eventsAhead list")
        meetings = {}
        meetings_ok = False
    else:
        meetings_ok = meetings is not None
        meetings = meetings or {}

    earn_path = paths.get("earnings")
    filings = _filings(earn_path)
    if filings is None:
        problems.append("earnings feed missing")
        filings = {}
        filings_ok = False
        earnings_name = None
    else:
        filings_ok = True
        earnings_name = Path(earn_path).name
    evidence_name = "ep_earnings_merged" if earnings_name == "ep_earnings_merged.jsonl" else (
        Path(earnings_name).stem if earnings_name else "ep_earnings_merged")

    session_day = _day(session)
    if session and session_day is None:
        problems.append(f"session {session!r} is not YYYY-MM-DD")
    if session_day is None and not session:
        problems.append("no session (setups.json missing and --session not set)")

    snipes_set = set(_symbols(setups, "snipes")) if setups_err is None else set()
    arch_set = set(_symbols(arch, "archetypes")) if arch_err is None else set()

    def _source(sym):
        if sym in snipes_set and sym in arch_set:
            return "both"
        return "snipes" if sym in snipes_set else "archetypes"

    sources = {sym: _source(sym) for sym in (snipes_set | arch_set)}

    candidates = []
    if session_day is None:
        for sym in sorted(sources):
            candidates.append(_unavailable(sym, sources[sym], ["session"]))
    else:
        missing = []
        if not meetings_ok:
            missing.append("in_play.json")
        if not filings_ok:
            missing.append("ep_earnings_merged.jsonl")
        for sym in sorted(sources):
            try:
                hits = _hits_for(
                    sym, session_day,
                    meetings if meetings_ok else {},
                    filings if filings_ok else {},
                    evidence_name,
                ) if (meetings_ok or filings_ok) else []
            except RuntimeError:
                candidates.append(_unavailable(sym, sources[sym], ["NSE trading calendar"]))
                continue
            if hits:
                hits.sort(key=lambda h: h["_date"], reverse=True)
                hits.sort(key=lambda h: (h["_sev"], h["_st"], h["_dist"]))
                best = hits[0]
                candidates.append(_row(sym, sources[sym], **best))
            elif missing:
                candidates.append(_unavailable(sym, sources[sym], missing))
            else:
                candidates.append(_clear(sym, sources[sym]))

    counts = _empty_counts()
    counts["candidates"] = len(candidates)
    for row in candidates:
        counts[row["eventStatus"]] = counts.get(row["eventStatus"], 0) + 1
        if row["severity"] in ("HIGH", "MEDIUM", "UNKNOWN"):
            counts[row["severity"]] += 1
        bucket = row["source"] if row["source"] in counts["bySource"] else None
        if bucket:
            counts["bySource"][bucket] += 1

    status = "OK" if not problems else "DEGRADED: " + "; ".join(problems)
    return {
        "schema": SCHEMA,
        "session": session_day,
        "generated": _stamp(),
        "counts": counts,
        "candidates": candidates,
        "status": status,
        "unavailable": problems,
        "inputs": {
            "setupsSession": (setups or {}).get("session") if isinstance(setups, dict) else None,
            "archetypesSession": (arch or {}).get("session") if isinstance(arch, dict) else None,
            "inPlaySession": ((play or {}).get("meta") or {}).get("session") if isinstance(play, dict) else None,
            "earningsFile": earnings_name,
            "meetingsRead": meetings_ok,
            "filingsRead": filings_ok,
        },
    }


def latest_session(paths=None):
    paths = paths or default_paths()
    doc, err = _load_json(paths["setups"])
    if err or not isinstance(doc, dict):
        return None
    return _day(doc.get("session")) or _day((doc.get("snipes") or {}).get("session"))


def write_doc(doc, out_path):
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Event chips for SatMaps snipes and archetype candidates")
    ap.add_argument("--session", help="as-of session YYYY-MM-DD (default: latest session in setups.json)")
    ap.add_argument("--out", help="output JSON path (default: web/public/data/_bakeoff/grok_event_guard.json)")
    args = ap.parse_args(argv)
    paths = default_paths()
    session = args.session or latest_session(paths)
    doc = build(session, paths)
    out = write_doc(doc, args.out or paths["out"])
    summary = {"wrote": str(out), "session": doc["session"], "status": doc["status"], "counts": doc["counts"]}
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
