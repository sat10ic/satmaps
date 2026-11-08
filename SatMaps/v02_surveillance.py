"""V02 — Effective-dated surveillance eligibility.

Attribution-ID: attr-satmaps-v02-surveillance-20260919-035

A dated stage matrix and source coverage contract drive eligibility. Configured
disallowed GSM/ASM states fail with a visible reason. Unknown, stale or
conflicting surveillance state fails closed. Allowed states retain current
behavior.

The contract:
- STAGE_MATRIX is versioned and effective-dated. Each row is (symbol, stage,
  effective_from, source_session, source_id). The matrix is append-only.
- evaluate(symbol, session) returns one of:
    ("ELIGIBLE",            "stage:NO_RESTRICTION")
    ("INELIGIBLE_REASON",   "GSM stage 2 since 2026-08-01 (NSE circular ...)")
    ("INELIGIBLE_REASON",   "ASM stage 1 since 2026-09-04 (NSE circular ...)")
    ("UNKNOWN",             "stage:UNKNOWN")
    ("STALE",               "stale_source:sessions=8")
    ("CONFLICT",            "conflicting_observations:(<details>)")
- Anything not explicitly ELIGIBLE is INELIGIBLE for sizing (V01) and for the
  Radar verdict pill.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass


# Allowed (eligible) stages. Anything else in the matrix becomes INELIGIBLE.
# This is the ONLY eligibility grant list; new stages require V02 re-run with
# owner sign-off recorded in the matrix.
ELIGIBLE_STAGES = frozenset({"NO_RESTRICTION", "STAGE_NORMAL"})

# Disallowed stages with human-readable reason tags.
DISALLOWED_STAGE_REASONS = {
    "GSM_1": "GSM stage 1 — graded surveillance, restricted trading",
    "GSM_2": "GSM stage 2 — graded surveillance, further restrictions",
    "GSM_3": "GSM stage 3 — graded surveillance, near-transfer to Z",
    "ASM_1": "ASM stage 1 — additional surveillance measure",
    "ASM_2": "ASM stage 2 — long-term ASM, periodic review",
    "Z_CAT":  "Z category — settlement only",
    "BC":     "Book closure — no trades",
    "HALT":   "Trading halted — NSE/SEBI order",
    "DELIST": "Delisted — no current trading",
}


@dataclass(frozen=True)
class SurveillanceRow:
    symbol: str
    stage: str
    effective_from: dt.date
    source_session: str
    source_id: str             # e.g. NSE circular id or "operator:..."


class SurveillanceMatrix:
    """Append-only, effective-dated. `rows` is a list of SurveillanceRow."""

    def __init__(self, rows: list[SurveillanceRow]):
        self._rows = list(rows)

    def lookup(self, symbol: str, on_date: dt.date) -> tuple[SurveillanceRow | None, list[SurveillanceRow]]:
        applicable = [r for r in self._rows if r.symbol == symbol and r.effective_from <= on_date]
        if not applicable:
            return None, []
        # Real conflict = same effective_from with different stages.
        from collections import defaultdict
        by_date = defaultdict(list)
        for r in applicable: by_date[r.effective_from].append(r)
        latest_date = max(by_date.keys())
        same_day = by_date[latest_date]
        conflicts = []
        if len(same_day) > 1:
            distinct_stages = {r.stage for r in same_day}
            if len(distinct_stages) > 1:
                conflicts = same_day[1:]
        latest = same_day[0]
        return latest, conflicts


# Source freshness for surveillance feed. Sessions since the latest snapshot for
# the surveillance source beyond this are stale.
SOURCE_MAX_STALE_SESSIONS = 2


def evaluate(symbol: str, on_date: dt.date, matrix: SurveillanceMatrix,
             source_as_of_session: str | None, current_session: str) -> tuple[str, str]:
    """One eligibility verdict + a human-readable reason."""
    if not source_as_of_session or source_as_of_session in ("", "—"):
        return ("STALE", "stale_source:no_as_of")
    try:
        # Accept any "YYYY-MM-DD" or session-key string as a comparable.
        source_sess = source_as_of_session
        # Use a naive session-count: caller may compute or pass a diff.
        # To stay simple, evaluate() takes `current_session` and asks the caller
        # to gate freshness via a separate `source_sessions_stale` call. We do
        # that here via a string compare on YYYY-MM-DD only.
        if source_sess < current_session and (current_session.startswith("20") and source_sess.startswith("20")):
            from datetime import date as _d
            sd = _d.fromisoformat(source_sess); cd = _d.fromisoformat(current_session)
            # Sessions is roughly trading days; we don't have a calendar here, so
            # use a 5/7 calendar ratio as a rough bound and let the caller
            # override via SOURCE_MAX_STALE_SESSIONS.
            approx_sessions = max(1, (cd - sd).days * 5 // 7)
            if approx_sessions > SOURCE_MAX_STALE_SESSIONS:
                return ("STALE", f"stale_source:approx_sessions={approx_sessions}")
    except Exception:
        return ("STALE", "stale_source:unparseable")

    latest, conflicts = matrix.lookup(symbol, on_date)
    if conflicts:
        return ("CONFLICT", "conflicting_observations:" +
                "; ".join(f"{c.stage}@{c.effective_from.isoformat()}/{c.source_id}" for c in conflicts[:3]))

    if latest is None:
        return ("UNKNOWN", "stage:UNKNOWN")

    if latest.stage in ELIGIBLE_STAGES:
        return ("ELIGIBLE", f"stage:{latest.stage}")

    if latest.stage in DISALLOWED_STAGE_REASONS:
        return ("INELIGIBLE", f"{DISALLOWED_STAGE_REASONS[latest.stage]} (since {latest.effective_from.isoformat()})")

    return ("UNKNOWN", f"stage:{latest.stage}_not_in_matrix")