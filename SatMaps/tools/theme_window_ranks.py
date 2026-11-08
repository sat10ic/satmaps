"""Display-only cross-sectional ranks from existing theme return fields.

These ranks are not dated rank history and never replace legacy rank fields.
"""
from __future__ import annotations

import math
from collections.abc import Iterable
WINDOWS = (
    ("1d", "1D", 1, "medianRel1d", "rankCoverage1d"),
    ("5d", "5D", 5, "medianRel5d", "rankCoverage5d"),
    ("20d", "20D", 20, "medianRel20d", "rankCoverage20d"),
    ("63d", "63D", 63, "medianRel63d", "rankCoverage63d"),
)


def _finite_number(value: object) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


def finite_member_count(values: Iterable[object]) -> int:
    """Count raw measured numeric member values; zero is valid, bool/null is not."""
    return sum(1 for value in values if _finite_number(value))


def assign_window_ranks(themes: list[dict]) -> None:
    """Attach per-grain competition ranks using measured coverage and existing values.

    Equal rounded values share a rank (1, 1, 3). Missing/zero coverage remains
    unavailable. No sort order or pre-existing rank/state field is changed.
    """
    by_grain: dict[str, list[dict]] = {}
    for theme in themes:
        # This field is owned by this helper; replacement makes reassignment safe.
        theme["windowRanks"] = []
        by_grain.setdefault(str(theme.get("grain") or ""), []).append(theme)

    for grain_themes in by_grain.values():
        n_themes = len(grain_themes)
        for key, label, sessions, value_field, coverage_field in WINDOWS:
            eligible = []
            for theme in grain_themes:
                coverage = theme.get(coverage_field)
                value = theme.get(value_field)
                if (isinstance(coverage, int) and not isinstance(coverage, bool)
                        and coverage > 0 and _finite_number(value)):
                    eligible.append((theme, float(value), coverage))

            ordered_values = sorted((value for _, value, _ in eligible), reverse=True)
            eligible_n = len(eligible)
            ranks: dict[int, int] = {}
            for theme, value, _ in eligible:
                # Competition rank, based on the existing two-decimal payload value.
                ranks[id(theme)] = 1 + sum(1 for candidate in ordered_values if candidate > value)

            for theme in grain_themes:
                value = theme.get(value_field)
                coverage = theme.get(coverage_field)
                valid = (isinstance(coverage, int) and not isinstance(coverage, bool)
                         and coverage > 0 and _finite_number(value))
                entry = {
                    "key": key,
                    "label": label,
                    "sessions": sessions,
                    "value": float(value) if valid else None,
                    "memberCoverage": coverage if valid else 0,
                    "rank": ranks.get(id(theme)),
                    "eligibleThemeCount": eligible_n,
                    "themeCount": n_themes,
                    "status": "available" if valid else "no-valid-members",
                }
                theme.setdefault("windowRanks", []).append(entry)
