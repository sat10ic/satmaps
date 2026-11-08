"""Build honest, point-in-time sub-industry rank histories from snapshots."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date
import hashlib
import json
import math


def _rank(value: object) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number) or number < 1 or not number.is_integer():
        return None
    return int(number)


def _quartile(rank: int, universe_size: int) -> int:
    return min(3, ((rank - 1) * 4) // universe_size)


def rank_universe_hash(names: Sequence[str]) -> str:
    canonical = json.dumps(sorted(set(names)), ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_subindustry_rank_history(
    calendar_sessions: Sequence[str],
    snapshot_rows_by_date: Mapping[str, Sequence[Mapping[str, object]] | None],
    current_rows: Sequence[Mapping[str, object]],
    *,
    expected_names_by_date: Mapping[str, Sequence[str] | None] | None = None,
    session_date: str,
    limit: int = 12,
    current_source_complete: bool = False,
    known_incomplete_dates: set[str] | None = None,
) -> dict[str, dict]:
    """Return dated rank points and persistence for one explicit rank universe.

    Snapshot identity is `(session, grain=sub_industry, industry)`; rank source is
    `rank_rs63`. The current point always comes from the caller's live sub-theme
    calculation, never a same-date persisted snapshot. Missing or incomplete rank
    universes create visible gaps and cannot produce a quartile/persistence claim.
    """
    if limit < 1:
        raise ValueError("limit must be positive")
    cutoff = date.fromisoformat(session_date)
    sessions = sorted({d for d in calendar_sessions if date.fromisoformat(d) <= cutoff})
    if session_date not in sessions:
        sessions.append(session_date)
    sessions = sessions[-limit:]

    normalized: dict[str, list[dict]] = {}
    coverage: dict[str, dict] = {}
    current_session = session_date
    current_snapshot = [
        {"industry": row.get("name"), "grain": "sub_industry", "rank_rs63": row.get("rankRs63")}
        for row in current_rows
    ]
    for day in sessions:
        source_rows = current_snapshot if day == current_session else snapshot_rows_by_date.get(day)
        if source_rows is None:
            normalized[day] = []
            continue
        accepted: list[dict] = []
        seen: set[str] = set()
        duplicates: set[str] = set()
        for row in source_rows:
            if row.get("grain") != "sub_industry":
                continue
            raw_name = row.get("industry")
            name = str(raw_name).strip() if raw_name is not None else ""
            if not name:
                continue
            if name in seen:
                duplicates.add(name)
            seen.add(name)
            rank = _rank(row.get("rank_rs63"))
            accepted.append({"name": name, "rank": rank})
        by_name = {row["name"]: row["rank"] for row in accepted if row["name"] not in duplicates}
        ranks = [value for value in by_name.values() if value is not None]
        expected_raw = (expected_names_by_date or {}).get(day)
        expected = {str(name).strip() for name in expected_raw or () if str(name).strip()}
        metadata = [row for row in source_rows if row.get("grain") == "sub_industry"]
        expected_sizes = {row.get("rank_universe_size") for row in metadata if row.get("rank_universe_size") is not None}
        expected_hashes = {row.get("rank_universe_hash") for row in metadata if row.get("rank_universe_hash")}
        source_flags = {str(row.get("rank_source_complete", "")).strip().lower() for row in metadata}
        rank_methods = {row.get("rank_method") for row in metadata if row.get("rank_method")}
        if day == current_session:
            if not (expected_names_by_date is not None and day in expected_names_by_date):
                expected = {row["name"] for row in accepted}
                expected_raw = list(expected)
            expected_sizes = {len(expected)}
            expected_hashes = {rank_universe_hash(list(expected))}
            source_flags = {"true" if current_source_complete else "false"}
        metadata_valid = (
            len(expected_sizes) == 1
            and next(iter(expected_sizes)) == len(seen)
            and len(expected_hashes) == 1
            and next(iter(expected_hashes)) == rank_universe_hash(list(seen))
            and source_flags == {"true"}
            and rank_methods == {"medianRel63d_desc_v1"}
        )
        # Current data has its expected membership directly from the in-memory
        # sub_themes calculation. Legacy snapshots lack a universe manifest and
        # remain raw, unverified observations rather than denominator evidence.
        explicitly_expected = expected_names_by_date is not None and day in expected_names_by_date
        if day == current_session:
            names_match = expected_raw is not None and expected == seen and current_source_complete
        elif explicitly_expected:
            names_match = expected_raw is not None and expected == seen
        else:
            names_match = metadata_valid
        universe_names = expected if names_match and (day == current_session or explicitly_expected) else seen
        rank_universe_size = len(universe_names) if names_match else 0
        ordered_complete = (
            bool(by_name)
            and not duplicates
            and names_match
            and len(ranks) == len(by_name)
            and sorted(ranks) == list(range(1, rank_universe_size + 1))
        )
        known_bad = day in (known_incomplete_dates or set())
        if known_bad:
            ordered_complete = False
        has_snapshot_source = day == current_session or snapshot_rows_by_date.get(day) is not None
        status = "complete" if ordered_complete else (
            "source-missing" if not has_snapshot_source else
            "legacy-unverified" if not expected_sizes and not expected_hashes and not explicitly_expected and day != current_session else "incomplete"
        )
        if known_bad:
            status = "known-incomplete-source"
        expected_count = (
            len(expected) if expected_raw is not None else
            next(iter(expected_sizes)) if len(expected_sizes) == 1 else None
        )
        coverage[day] = {
            "coverageStatus": status,
            "coverageReason": "exact bytes match DEC-039 incomplete-snapshot registry" if status == "known-incomplete-source" else None,
            "expectedNameCount": expected_count,
            "observedNameCount": len(seen),
            "rankedNameCount": len(ranks),
            "duplicateNameCount": len(duplicates),
            "rankUniverseSize": rank_universe_size if ordered_complete else None,
        }
        day_points = [
            {"name": name, "rank": None, "universeSize": None, "quartile": None,
             "duplicate": True}
            for name in duplicates
        ]
        day_points.extend(
            {"name": name, "rank": rank, "universeSize": rank_universe_size if ordered_complete else None,
             "quartile": _quartile(rank, rank_universe_size) if ordered_complete and rank is not None else None,
             "duplicate": False}
            for name, rank in by_name.items()
        )
        normalized[day] = day_points

    names = sorted({row["name"] for day_rows in normalized.values() for row in day_rows})
    result: dict[str, dict] = {}
    for name in names:
        points: list[dict] = []
        for day in sessions:
            matched = [row for row in normalized[day] if row["name"] == name]
            point = matched[0] if matched else None
            source_exists = day == current_session or snapshot_rows_by_date.get(day) is not None
            points.append({
                "date": day,
                "rank": point["rank"] if point else None,
                "plotRank": (
                    point["rank"]
                    if point
                    and not point["duplicate"]
                    and point["rank"] is not None
                    and coverage.get(day, {}).get("coverageStatus") in {"complete", "legacy-unverified"}
                    else None
                ),
                "universeSize": point["universeSize"] if point else None,
                "quartile": point["quartile"] if point else None,
                "source": "current" if day == current_session else ("snapshot" if source_exists else "missing"),
                "duplicate": bool(point and point["duplicate"]),
                **coverage.get(day, {"coverageStatus": "source-missing", "expectedNameCount": None,
                                     "observedNameCount": 0, "rankedNameCount": 0,
                                     "duplicateNameCount": 0, "rankUniverseSize": None}),
            })
        current = points[-1] if points else None
        persistence: int | None = None
        if current and current["rank"] is not None and current["quartile"] is not None:
            count = 1
            for prior in reversed(points[:-1]):
                if prior["source"] != "snapshot" or prior["quartile"] is None:
                    break
                if prior["quartile"] != current["quartile"]:
                    break
                count += 1
            if count >= 3:
                persistence = count
        valid_points = sum(point["rank"] is not None for point in points)
        verified = sum(point["coverageStatus"] == "complete" for point in points)
        result[name] = {
            "rankHistory": points,
            "rankHistoryStatus": "raw rank observations available" if valid_points >= 2 else "insufficient observations",
            "rankHistoryCoverage": valid_points,
            "rankHistoryVerifiedSessions": verified,
            "rankHistoryCoverageStatus": "verified" if verified == len(points) else "legacy coverage unverified",
            "rankPersist": persistence,
        }
    return result
