#!/usr/bin/env python3
"""Results-event guard for SatMaps bake-off (CODER=dsclaude).

Every candidate gets a results-event chip computed in NSE trading sessions
relative to the requested session date:

  RESULTS_AHEAD  a financial-results board meeting 0-3 sessions ahead.
                 HIGH at 0-1 sessions, MEDIUM at 2-3.
  JUST_REPORTED  a results filing inside the reaction window.
                 Reaction day comes from the filing timing: After reacts on the
                 next trading session, During/Pre on the filing session itself,
                 Holiday on the next trading session; Unknown has no anchor.
                 Reaction day 1 and day 2 are covered, and so is an After filing
                 made on the session date (reaction day 1 is next session) -
                 that is the session where entering would meet the gap.
  CLEAR          neither.

Calendar: web/tools/stamps.py + web/tools/nse_holidays.json when importable,
with a weekday + holiday-file fallback. 2026-10-20 is a holiday, not a session.

Assumptions (repeated in the final report):
  * No archived per-session candidate lists exist in the repo, so the current
    setups.json / archetypes.json candidate rows and the current
    in_play.eventsAhead meeting rows are used for every requested session;
    only the relative event maths moves back with --session (a warning says so
    when the run is older than the snapshot).
  * eventsAhead rows count as results events only when the purpose mentions
    "financial results" (RAYMOND's 27-Oct board meeting does).
  * Unknown filing timing has no reaction anchor: a filing 0-2 sessions old is
    still flagged JUST_REPORTED (chip says the timing is unknown) because the
    gap risk is real under either After or During.
  * sessionsAway is signed: >= 0 = sessions from the session date to the event
    date (ahead; 0 = today), < 0 = sessions since the filing (already
    reported), null for CLEAR.
  * No lookahead: a filing dated after --session never counts as JUST_REPORTED,
    and a board meeting intimated after --session never counts as RESULTS_AHEAD
    (a meeting only enters the tapes when the company intimates it).
"""
from __future__ import annotations

import argparse
import json
import sys
import datetime as dt
from pathlib import Path

from atomic_io import write_text_atomic

SCHEMA = 1
DEFAULT_ROOT = Path(__file__).resolve().parents[2]

SETUPS_REL = Path("web/public/data/setups.json")
ARCHETYPES_REL = Path("web/public/data/archetypes.json")
IN_PLAY_REL = Path("web/public/data/in_play.json")
FILINGS_RELS = (
    Path("design/data/feeds/ep_earnings_merged.jsonl"),
    Path("design/data/ep_earnings.jsonl"),
)
OUT_REL = Path("web/public/data/event_guard.json")
HOLIDAYS_REL = Path("web/tools/nse_holidays.json")

AHEAD_WINDOW = 3       # sessions ahead that get a chip
# PROVISIONAL - untested: archetypes that exist to trade the post-results drift. For these a fresh reaction is the catalyst, not a reason to stay out.
EP_ARCHETYPES = ("EP", "dEP", "EP_SPRING")
CATALYST_CHIP = "✓ Post-results catalyst window"
UNKNOWN_FILING_WINDOW = 2  # unknown timing: filing 0..2 sessions old

RESULT_PURPOSE = "financial result"


# --------------------------------------------------------------------------------------
# calendar
# --------------------------------------------------------------------------------------
def _load_stamps(root):
    """Import web/tools/stamps.py (the repo calendar) if it is reachable."""
    tools = Path(root) / "web" / "tools"
    if not (tools / "stamps.py").exists():
        return None
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    try:
        import stamps  # noqa: PLC0415 - deliberate lazy import
        return stamps
    except Exception:
        return None


def _load_holidays(root):
    path = Path(root) / HOLIDAYS_REL
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {y: set(v) for y, v in raw.items() if isinstance(v, list)}


class TradingCalendar:
    """Thin wrapper: repo stamps helper first, weekday + nse_holidays.json fallback."""

    MAX_STEPS = 800

    def __init__(self, root=DEFAULT_ROOT, warnings=None):
        self.root = Path(root)
        self.warnings = warnings if warnings is not None else []
        self._stamps = _load_stamps(self.root)
        self._holidays = _load_holidays(self.root)
        self._unknown_years = set()

    def is_trading_day(self, d):
        d = _as_date(d)
        if self._stamps is not None:
            try:
                return bool(self._stamps.is_trading_day(d))
            except Exception:
                pass  # e.g. holiday list for a future year is not in the repo yet
        if d.weekday() >= 5:
            return False
        year = str(d.year)
        if year in self._holidays:
            return d.isoformat() not in self._holidays[year]
        if year not in self._unknown_years:
            self._unknown_years.add(year)
            self.warnings.append(
                f"no NSE holiday list for {year}; weekday-only calendar used"
            )
        return True

    def sessions_between(self, a, b):
        """Trading sessions from a to b (0 when equal, positive when a is older)."""
        a, b = _as_date(a), _as_date(b)
        sign = 1
        if a > b:
            a, b, sign = b, a, -1
        n, d, steps = 0, a, 0
        while d < b and steps < self.MAX_STEPS:
            d += dt.timedelta(days=1)
            steps += 1
            if self.is_trading_day(d):
                n += 1
        return sign * n

    def next_trading_day(self, d):
        d = _as_date(d)
        for _ in range(self.MAX_STEPS):
            d += dt.timedelta(days=1)
            if self.is_trading_day(d):
                return d
        raise RuntimeError("no trading day found within MAX_STEPS")

    def prev_trading_day(self, d):
        d = _as_date(d)
        for _ in range(self.MAX_STEPS):
            d -= dt.timedelta(days=1)
            if self.is_trading_day(d):
                return d
        raise RuntimeError("no trading day found within MAX_STEPS")


def _as_date(value):
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    return dt.date.fromisoformat(str(value)[:10])


def _parse_date(value):
    try:
        return _as_date(value)
    except (TypeError, ValueError):
        return None


def fmt_chip_date(d):
    """27-Oct style (matches the brief's chip example)."""
    return f"{d.day}-{d.strftime('%b')}"


# --------------------------------------------------------------------------------------
# loaders (each degrades to empty + a warning; never raises on bad input)
# --------------------------------------------------------------------------------------
def _read_json(path, label, warnings):
    path = Path(path)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        warnings.append(f"{label} missing: {path}")
    except (OSError, ValueError) as exc:
        warnings.append(f"{label} unreadable ({type(exc).__name__}): {path}")
    return None


def load_candidates(setups_path, archetypes_path, warnings):
    """Ordered, de-duplicated [{s, source}] from snipes then archetypes."""
    snipes = []
    setups = _read_json(setups_path, "setups.json", warnings)
    if isinstance(setups, dict):
        rows = (setups.get("snipes") or {}).get("candidates")
        if isinstance(rows, list):
            snipes = [r.get("s") for r in rows if isinstance(r, dict) and r.get("s")]
        else:
            warnings.append("setups.json has no snipes.candidates list")

    arch = []
    names = {}  # symbol -> archetype names in file order (a symbol can carry several)
    archetypes = _read_json(archetypes_path, "archetypes.json", warnings)
    if isinstance(archetypes, dict):
        rows = archetypes.get("candidates")
        if isinstance(rows, list):
            arch = [r.get("s") for r in rows if isinstance(r, dict) and r.get("s")]
            for r in rows:
                if isinstance(r, dict) and r.get("s") and r.get("archetype") and r["archetype"] not in names.setdefault(r["s"], []):
                    names[r["s"]].append(r["archetype"])
        else:
            warnings.append("archetypes.json has no candidates list")

    snipes_set = set(snipes)
    arch_set = set(arch)
    merged, seen = [], set()
    for sym in snipes:
        if sym in seen:
            continue
        seen.add(sym)
        source = "both" if sym in arch_set else "snipes"
        merged.append({"s": sym, "source": source, "archetypes": names.get(sym, [])})
    for sym in arch:
        if sym in seen:
            continue
        seen.add(sym)
        merged.append({"s": sym, "source": "both" if sym in snipes_set else "archetypes", "archetypes": names.get(sym, [])})
    return merged


def load_events_ahead(path, warnings, only_results=True):
    """Financial-results board meetings from in_play.json eventsAhead."""
    payload = _read_json(path, "in_play.json", warnings)
    if payload is None:
        return []
    rows = payload.get("eventsAhead") if isinstance(payload, dict) else None
    if not isinstance(rows, list):
        warnings.append("in_play.json has no eventsAhead list")
        return []
    out = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        sym = row.get("s")
        date = _parse_date(row.get("meetingDate"))
        if not sym or date is None:
            continue
        purpose = row.get("purpose") or ""
        if only_results and RESULT_PURPOSE not in purpose.lower():
            continue
        out.append(
            {
                "s": sym,
                "date": date,
                "purpose": purpose,
                "intimated": row.get("intimated"),
            }
        )
    return out


def _norm_timing(value):
    text = str(value or "").strip().lower()
    return {
        "after": "After",
        "during": "During",
        "pre": "Pre",
        "holiday": "Holiday",
    }.get(text, "Unknown")


def load_filings(paths, warnings):
    """First existing results feed; returns [{s, filing_day, timing}]."""
    path = None
    for candidate in paths:
        if Path(candidate).exists():
            path = Path(candidate)
            break
    if path is None:
        warnings.append(
            "results feed missing (checked: " + ", ".join(str(p) for p in paths) + ")"
        )
        return [], None

    out, bad = [], 0
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    bad += 1
                    continue
                if not isinstance(row, dict):
                    bad += 1
                    continue
                sym = row.get("symbol") or row.get("s")
                day = _parse_date(
                    row.get("filing_day") or row.get("filingDate") or row.get("date")
                )
                if not sym or day is None:
                    continue
                out.append(
                    {"s": sym, "filing_day": day, "timing": _norm_timing(row.get("timing"))}
                )
    except OSError as exc:
        warnings.append(f"results feed unreadable ({type(exc).__name__}): {path}")
        return [], None
    if bad:
        warnings.append(f"results feed: skipped {bad} malformed line(s) in {path.name}")
    return out, path


# --------------------------------------------------------------------------------------
# event maths
# --------------------------------------------------------------------------------------
def _reaction_session(filing, cal):
    """First trading session that reacts to the filing, or None when timing is unknown."""
    timing = filing["timing"]
    day = filing["filing_day"]
    if timing in ("During", "Pre"):
        return day if cal.is_trading_day(day) else cal.next_trading_day(day)
    if timing in ("After", "Holiday"):
        return cal.next_trading_day(day)
    return None


def _timing_phrase(timing):
    return {
        "After": "after market",
        "During": "during session",
        "Pre": "pre-open",
        "Holiday": "market holiday",
    }.get(timing, "timing unknown")


def _is_result_meeting(row):
    return RESULT_PURPOSE in (row.get("purpose") or "").lower()


def classify(symbol, session, ahead_rows, filing_rows, cal, feed_label, archetypes=()):
    """Return the event dict for one candidate (schema fields only).

    `archetypes` = the archetype names the symbol carries (archetypes.json exact strings). JUST_REPORTED on an EP / dEP / EP_SPRING
    candidate is the catalyst window the setup exists for: catalystWindow is true and the chip says so instead of "no fresh entry".
    RESULTS_AHEAD keeps its warning for every archetype."""
    session = _as_date(session)
    catalyst = bool(set(archetypes or ()) & set(EP_ARCHETYPES))

    ahead = []
    for row in ahead_rows:
        if row["s"] != symbol or not _is_result_meeting(row):
            continue
        event_date = row["date"]
        if event_date < session:
            continue
        intimated = _parse_date(row.get("intimated"))
        if intimated is not None and intimated > session:
            continue  # the company had not announced the meeting yet on this session

        away = cal.sessions_between(session, event_date)
        if 0 <= away <= AHEAD_WINDOW:
            ahead.append((away, event_date, row))

    if ahead:
        away, event_date, row = min(ahead, key=lambda x: (x[0], x[1]))
        severity = "HIGH" if away <= 1 else "MEDIUM"
        when = "today (0 sessions away)" if away == 0 else (
            f"{away} session{'s' if away != 1 else ''} away"
        )
        chip = (
            f"Results {fmt_chip_date(event_date)}, {when}: "
            "don't enter before; EP watch after"
        )
        evidence = (
            f"in_play.eventsAhead: meetingDate {event_date.isoformat()}, "
            f"purpose '{row['purpose']}', intimated {row.get('intimated') or 'n/a'}"
        )
        return _candidate(symbol, "RESULTS_AHEAD", event_date, away, severity, chip, evidence)

    past = [
        f
        for f in filing_rows
        if f["s"] == symbol and f["filing_day"] <= session
    ]
    if past:
        # Latest filing on/before the session; prefer a known timing on a tie.
        latest = max(
            past,
            key=lambda f: (f["filing_day"], 0 if f["timing"] == "Unknown" else 1),
        )
        reaction = _reaction_session(latest, cal)
        if reaction is not None:
            # sessions from the reaction session to S: -1 = reaction is next
            # session (After filing made on S), 0 = reaction day 1, 1 = day 2.
            offset = cal.sessions_between(reaction, session)
            if offset in (-1, 0, 1):
                severity = "MEDIUM" if offset == 1 else "HIGH"
                reported = (
                    f"Reported {fmt_chip_date(latest['filing_day'])} "
                    f"({_timing_phrase(latest['timing'])})"
                )
                if offset == -1:
                    chip = (
                        f"{reported}; reaction day 1 is next session "
                        f"({fmt_chip_date(reaction)}): don't enter before; "
                        "EP watch after"
                    )
                elif offset == 0:
                    chip = (
                        f"{reported}; reaction day 1 began "
                        f"{fmt_chip_date(reaction)}: no fresh entry; "
                        "EP follow-through only"
                    )
                else:
                    chip = (
                        f"{reported}; reaction day 1 began "
                        f"{fmt_chip_date(reaction)}, now reaction day 2: "
                        "no fresh entry; EP follow-through only"
                    )
                evidence = (
                    f"{feed_label}: filing_day {latest['filing_day'].isoformat()}, "
                    f"timing {latest['timing']}"
                )
                return _candidate(
                    symbol,
                    "JUST_REPORTED",
                    latest["filing_day"],
                    -cal.sessions_between(latest["filing_day"], session),
                    severity,
                    chip,
                    evidence,
                    catalyst=catalyst,
                )
        elif latest["timing"] == "Unknown":
            elapsed = cal.sessions_between(latest["filing_day"], session)
            if 0 <= elapsed <= UNKNOWN_FILING_WINDOW:
                severity = "HIGH" if elapsed <= 1 else "MEDIUM"
                chip = (
                    f"Reported {fmt_chip_date(latest['filing_day'])}; "
                    "filing timing unknown: reaction day cannot be placed; "
                    "no fresh entry; EP follow-through only"
                )
                evidence = (
                    f"{feed_label}: filing_day {latest['filing_day'].isoformat()}, "
                    "timing Unknown"
                )
                return _candidate(
                    symbol,
                    "JUST_REPORTED",
                    latest["filing_day"],
                    -elapsed,
                    severity,
                    chip,
                    evidence,
                    catalyst=catalyst,
                )

    checked = "in_play.eventsAhead + " + feed_label
    return _candidate(
        symbol,
        "CLEAR",
        None,
        None,
        "NONE",
        "Clear: no results meeting in the next 3 sessions; "
        "no results reaction in the last 2 sessions",
        f"no event in window (checked {checked})",
    )


def _candidate(symbol, status, event_date, sessions_away, severity, chip, evidence, catalyst=False):
    window = bool(catalyst and status == "JUST_REPORTED")
    return {
        "s": symbol,
        "source": None,  # filled by build_report
        "eventStatus": status,
        "eventDate": event_date.isoformat() if event_date else None,
        "sessionsAway": sessions_away,
        "severity": "INFO" if window else severity,   # a positive catalyst must not read as a warning
        "chip": CATALYST_CHIP if window else chip,
        "catalystWindow": window,
        # the filing / reaction-day part of the old chip, kept so the timing is still readable (the "no fresh entry" advice is dropped)
        "chipDetail": chip.split(": no fresh entry")[0].split(": don't enter before")[0] if window else None,
        "evidenceSource": evidence,
    }


# --------------------------------------------------------------------------------------
# report
# --------------------------------------------------------------------------------------
def default_session(setups, archetypes, in_play):
    for payload, key in ((setups, "session"), (archetypes, "session")):
        if isinstance(payload, dict) and payload.get(key):
            return str(payload[key])[:10]
    if isinstance(setups, dict):
        snipes_session = (setups.get("snipes") or {}).get("session")
        if snipes_session:
            return str(snipes_session)[:10]
    if isinstance(in_play, dict):
        meta = in_play.get("meta") or {}
        if meta.get("session"):
            return str(meta["session"])[:10]
    return None


def build_report(
    session=None,
    *,
    setups_path=None,
    archetypes_path=None,
    in_play_path=None,
    filings_paths=None,
    root=DEFAULT_ROOT,
    calendar=None,
    now=None,
):
    root = Path(root)
    warnings = []
    cal = calendar or TradingCalendar(root, warnings)

    setups_path = Path(setups_path) if setups_path else root / SETUPS_REL
    archetypes_path = Path(archetypes_path) if archetypes_path else root / ARCHETYPES_REL
    in_play_path = Path(in_play_path) if in_play_path else root / IN_PLAY_REL
    if filings_paths is None:
        filings_paths = [root / rel for rel in FILINGS_RELS]

    raw_setups = _read_json(setups_path, "setups.json", warnings)
    raw_archetypes = _read_json(archetypes_path, "archetypes.json", warnings)
    raw_in_play = _read_json(in_play_path, "in_play.json", warnings)

    if session is None:
        session = default_session(raw_setups, raw_archetypes, raw_in_play)
        if session is None:
            warnings.append("no session in any input; falling back to today")
            session = dt.date.today().isoformat()

    try:
        requested = _as_date(session)
    except (TypeError, ValueError):
        raise SystemExit(f"invalid --session {session!r}: expected YYYY-MM-DD")
    if not cal.is_trading_day(requested):
        floored = cal.prev_trading_day(requested)
        warnings.append(
            f"{requested.isoformat()} is not an NSE trading session; "
            f"using previous session {floored.isoformat()}"
        )
        requested = floored
    session = requested.isoformat()

    snapshot = default_session(raw_setups, raw_archetypes, raw_in_play)
    if snapshot and str(snapshot)[:10] > session:
        warnings.append(
            f"requested session {session} is older than the current input snapshot "
            f"{str(snapshot)[:10]}; current candidate/meeting rows are reused and "
            "only the event maths moves back"
        )

    candidates = load_candidates(setups_path, archetypes_path, warnings)
    ahead_rows = load_events_ahead(in_play_path, warnings)
    filings, feed_path = load_filings(filings_paths, warnings)
    feed_label = (
        str(Path(feed_path).relative_to(root)).replace("\\", "/")
        if feed_path is not None and Path(feed_path).is_relative_to(root)
        else str(feed_path) if feed_path is not None else "results feed unavailable"
    )

    if feed_path is not None and not filings:
        warnings.append("results feed produced no rows")

    rows = []
    for cand in candidates:
        row = classify(cand["s"], session, ahead_rows, filings, cal, feed_label, cand.get("archetypes") or ())
        row["source"] = cand["source"]
        rows.append(row)

    counts = {
        "candidates": len(rows),
        "RESULTS_AHEAD": sum(r["eventStatus"] == "RESULTS_AHEAD" for r in rows),
        "JUST_REPORTED": sum(r["eventStatus"] == "JUST_REPORTED" for r in rows),
        "CLEAR": sum(r["eventStatus"] == "CLEAR" for r in rows),
        "HIGH": sum(r["severity"] == "HIGH" for r in rows),
        "MEDIUM": sum(r["severity"] == "MEDIUM" for r in rows),
        "bySource": {
            "snipes": sum(r["source"] == "snipes" for r in rows),
            "archetypes": sum(r["source"] == "archetypes" for r in rows),
            "both": sum(r["source"] == "both" for r in rows),
        },
    }

    generated = (now or dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))))
    if isinstance(generated, dt.datetime) and generated.tzinfo is None:
        generated = generated.replace(tzinfo=dt.timezone(dt.timedelta(hours=5, minutes=30)))

    return {
        "schema": SCHEMA,
        "session": session,
        "generated": generated.isoformat(timespec="seconds"),
        "counts": counts,
        "candidates": rows,
        "warnings": list(dict.fromkeys(warnings)),  # keep order, drop repeats
    }


def write_report(report, out_path):
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    write_text_atomic(str(out_path), json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    return out_path


def main(argv=None):
    ap = argparse.ArgumentParser(description="Results-event chip for every SatMaps candidate.")
    ap.add_argument("--session", help="YYYY-MM-DD; defaults to the latest session in setups.json")
    ap.add_argument("--root", default=str(DEFAULT_ROOT), help="repo root (default: auto-detected)")
    ap.add_argument("--setups")
    ap.add_argument("--archetypes")
    ap.add_argument("--in-play")
    ap.add_argument("--filings", nargs="+", help="results feed path(s); first existing wins")
    ap.add_argument("--out", help="output JSON (default: web/public/data/event_guard.json)")
    ap.add_argument("--dry-run", action="store_true", help="build and print counts, write nothing")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)

    root = Path(args.root)
    out_path = Path(args.out) if args.out else root / OUT_REL
    report = build_report(
        args.session,
        setups_path=args.setups,
        archetypes_path=args.archetypes,
        in_play_path=args.in_play,
        filings_paths=args.filings,
        root=root,
    )
    if not args.dry_run:
        write_report(report, out_path)
    if not args.quiet:
        c = report["counts"]
        print(
            f"event_guard {report['session']}: candidates={c['candidates']} "
            f"RESULTS_AHEAD={c['RESULTS_AHEAD']} JUST_REPORTED={c['JUST_REPORTED']} "
            f"CLEAR={c['CLEAR']} HIGH={c['HIGH']} MEDIUM={c['MEDIUM']}"
            + ("" if args.dry_run else f" -> {out_path}")
        )
        for warning in report["warnings"]:
            print(f"warning: {warning}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
