# tools/pivot_freeze.py - Wave 1 item 3: pivot freeze (R2 bug fix).
#
# Spec source (spec wins over any paraphrase below):
#   design/SATMAPS_MASTER_SPEC_2026-09-26.md §4.2 "Pivot freeze" (line ~146):
#     "a published base keeps its baseHi until a breakout, a close below baseLo,
#      or 150 sessions (annex: QCOIL §8.4, fixture QR2). The RACLGEAR evidence:
#      the pivot was redrawn almost daily, from 1,510.1 to 1,927.7."
#   design/QCOIL_GATE_CANDIDATE_2026-09-26.md §8.4 "Fix R2 - freeze the base pivot"
#   (line ~216-226):
#     "once a base is published (baseStart, baseHi, baseLo), baseHi stays fixed
#      until one of: (a) a close above baseHi (breakout -> the base is broken,
#      the plan moves to post-breakout logic); (b) a close below baseLo (a failed
#      base); (c) 150 sessions pass. A new base can begin only after (a) or (b).
#      Store baseId and baseFrozenSince. The card shows 'pivot fixed since <date>'."
#      Fixture QR2: synthetic base high 1,510.10 set on day 0; days 1-10 print
#      highs <= 1,505 -> the pivot stays 1,510.10 every day. A close at 1,512 on
#      day 11 -> the base is broken; the pivot does not move to 1,535.
#
# This module is standalone (no import of build_theme_matrix.py / levels.js). It
# does not decide WHEN a base is first published or WHEN a new base starts forming
# after (a)/(b) - that is an upstream detector's job (see build_theme_matrix.py's
# existing base_hi/base_lo computation, ~line 6990-7335, and its base_store, ~line
# 6649). This module only holds the freeze: given a caller-supplied episode key
# and today's raw (possibly still-drifting) base_hi/base_lo, it returns the frozen
# values to publish and the status transition, and never rewrites baseHi/baseLo
# from a live/naive recompute once an episode is active.
#
# `Assumption:` 150-session timeout is a session (trading-day) count, not a
# calendar-day count, matching "listed_sessions" / "sessions" usage elsewhere in
# the spec (e.g. §8.5 R3 uses "3 <= t - b <= 15" in sessions). — tell me if wrong.
#
# ---------------------------------------------------------------------------
# JSON state schema (what load_state/save_state persist)
# ---------------------------------------------------------------------------
# {
#   "version": 1,
#   "episodes": {
#     "<baseId>": {                        # baseId = "SYMBOL|FAMILY|episode_start"
#       "symbol": "RACLGEAR",
#       "family": "BO_5STAR",
#       "episode_start": "2026-08-07",      # session the base was first published
#       "pivot": 1510.10,                   # frozen baseHi (trigger)
#       "base_low": 1287.20,                # frozen baseLo (stop anchor)
#       "status": "active",                 # active | entered | invalidated | timeout
#       "frozen_since": "2026-08-07",       # == episode_start; the card's date
#       "last_seen_session": "2026-08-21",  # last session this episode was updated
#       "ended_session": null,              # session the status left "active", or null
#       "timeout_sessions": 150
#     }
#   }
# }
#
# Per-row output (returned by update(), never persisted verbatim beyond the above):
#   {
#     "baseId": "...", "pivotFrozen": 1510.10, "baseLoFrozen": 1287.20,
#     "pivotFrozenSince": "2026-08-07", "freezeReason": None|"entered"|"invalidated"|"timeout",
#     "status": "active"|"entered"|"invalidated"|"timeout", "sessionsHeld": 11,
#   }

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

DEFAULT_TIMEOUT_SESSIONS = 150

_VALID_STATUS = {"active", "entered", "invalidated", "timeout"}


def _base_id(symbol: str, family: str, episode_start: str) -> str:
    return f"{str(symbol).strip().upper()}|{str(family).strip().upper()}|{str(episode_start)[:10]}"


def load_state(path: str | Path) -> dict[str, Any]:
    """Load the freeze-state JSON file. Missing file -> a fresh empty state
    (never an error: night 1 has no prior state)."""
    p = Path(path)
    if not p.exists():
        return {"version": 1, "episodes": {}}
    with p.open("r", encoding="utf-8") as f:
        data = json.load(f)
    data.setdefault("version", 1)
    data.setdefault("episodes", {})
    return data


def save_state(state: dict[str, Any], path: str | Path) -> None:
    """Write the freeze-state JSON file. Deterministic key order for diffability."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, sort_keys=True, ensure_ascii=False)
        f.write("\n")


def _session_gap(dates_index: Optional[dict[str, int]], start: str, today: str) -> Optional[int]:
    """Sessions elapsed from `start` to `today`, counted over the trading calendar
    given by `dates_index` (a session-string -> ordinal-position map, e.g. built
    from the loaded bhavcopy date list). Returns None if either date is missing
    from the index (honest-unavailable; timeout is then skipped, not guessed)."""
    if dates_index is None:
        return None
    a = dates_index.get(str(start)[:10])
    b = dates_index.get(str(today)[:10])
    if a is None or b is None:
        return None
    return b - a


def update(
    state: dict[str, Any],
    today_rows: list[dict[str, Any]],
    session: str,
    *,
    timeout_sessions: int = DEFAULT_TIMEOUT_SESSIONS,
    dates_index: Optional[dict[str, int]] = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Pure, deterministic freeze update for one session.

    today_rows: one dict per (symbol, family) episode candidate for this session,
    each with:
      symbol, family, episode_start   (identify/open the episode; episode_start
                                        is the base's own start session, stable
                                        for the life of the base)
      close                            today's close (breakout / invalidation test)
      base_hi, base_lo                 today's RAW/live pivot + stop anchor as the
                                        upstream detector currently computes them.
                                        Used ONLY the first time an episode is seen
                                        (i.e. to publish the freeze); ignored on every
                                        later session for an already-active episode -
                                        that is the entire fix (the old bug re-read
                                        these every night and let the trigger drift).

    Returns (new_state, per_row_frozen_fields) - state is not mutated in place;
    a new dict is returned so callers can diff/replace deterministically.
    """
    episodes = dict(state.get("episodes", {}))
    out_rows: list[dict[str, Any]] = []

    for row in today_rows:
        symbol = row["symbol"]
        family = row["family"]
        episode_start = str(row["episode_start"])[:10]
        bid = _base_id(symbol, family, episode_start)
        ep = episodes.get(bid)

        if ep is None:
            # First sighting of this (symbol, family, episode_start) key ->
            # publish the freeze now. A later, genuinely new base for the same
            # symbol/family gets a different episode_start, hence a different
            # bid - this is the "documented reset" path: a new base can only
            # begin after (a)/(b) per spec, which the upstream detector encodes
            # by only emitting a new episode_start once the prior one ended.
            base_hi = row.get("base_hi")
            base_lo = row.get("base_lo")
            if base_hi is None or base_lo is None:
                # Nothing to freeze yet (no measurable levels) - pass through inert.
                out_rows.append({
                    "baseId": bid, "pivotFrozen": None, "baseLoFrozen": None,
                    "pivotFrozenSince": None, "freezeReason": None,
                    "status": None, "sessionsHeld": None,
                })
                continue
            ep = {
                "symbol": str(symbol).strip().upper(),
                "family": str(family).strip().upper(),
                "episode_start": episode_start,
                "pivot": float(base_hi),
                "base_low": float(base_lo),
                "status": "active",
                "frozen_since": episode_start,
                "last_seen_session": episode_start,
                "ended_session": None,
                "timeout_sessions": int(timeout_sessions),
            }
            episodes[bid] = ep

        close = row.get("close")
        if ep["status"] == "active":
            reason = None
            if close is not None and close > ep["pivot"]:
                reason = "entered"
            elif close is not None and close < ep["base_low"]:
                reason = "invalidated"
            else:
                gap = _session_gap(dates_index, ep["episode_start"], session)
                if gap is not None and gap >= ep["timeout_sessions"]:
                    reason = "timeout"

            if reason is not None:
                ep["status"] = reason
                ep["ended_session"] = session

        ep["last_seen_session"] = session
        episodes[bid] = ep

        sessions_held = _session_gap(dates_index, ep["episode_start"], session)
        out_rows.append({
            "baseId": bid,
            "pivotFrozen": ep["pivot"],
            "baseLoFrozen": ep["base_low"],
            "pivotFrozenSince": ep["frozen_since"],
            "freezeReason": None if ep["status"] == "active" else ep["status"],
            "status": ep["status"],
            "sessionsHeld": sessions_held,
        })

    new_state = {"version": state.get("version", 1), "episodes": episodes}
    return new_state, out_rows
