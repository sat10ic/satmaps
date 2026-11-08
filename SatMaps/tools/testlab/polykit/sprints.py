"""Doc section 8.5 single-variable sprints S1-S5 (PE_TESTKIT round 5). S5 covers halving only, not the full survival layer.

Each variant changes exactly one configuration key; every other key stays at BASELINE. BASELINE is the configuration in force
(legacy_be1r exits, the 2.5R reward floor from previews.py:930, no pivot filter, ungated, no footprint or IPO filter, no survival layer).

  S1  exit_version      every archetypes.EXIT_VERSIONS id except legacy_be1r (full exit simulator, exitfull.py)
  S2  reward_floor_R    5.0 (Pryzby 5R floor) vs the 2.5R baseline; pivot_max_pct  1.5 (late-chase filter, as-of)
  S3  gate              ON: a setup fires only in its intended_states (router x phase) vs OFF (ungated) baseline
  S4  footprint         ON: footprint.py presence classes only; ipo_taxonomy ON: unavailable without verified IPO kind and listing date
  S5  survival_sizing   ON: pe_survival halving rule on the pooled equity curve (equity-level, CAGR-free stats only)

Trigger fills are audited in every run (exitfull.entry_fill): a trigger is filled only when the entry-day high reached it.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WEB_TOOLS = ROOT / "web" / "tools"

BASELINE = dict(
    exit_version="legacy_be1r",    # archetypes.EXIT_VERSIONS id: the exit in force before 2026-11-01
    reward_floor_R=2.5,            # S2: minimum reward to the nearest prior supply, in R (previews.py:930 focus floor); None = no floor
    pivot_max_pct=None,            # S2: maximum entry distance above the pivot, in percent; None = no late-chase filter
    gate="OFF",                    # S3: "ON" = fire only in intended_states; "OFF" = ungated
    footprint="OFF",               # S4: "ON" = footprint presence classes only
    ipo_taxonomy="OFF",            # S4: "ON" = veto IPO-age bases deeper than 40%
    survival_sizing="OFF",         # S5: "ON" = survival halving applied to the pooled equity curve
)

SPRINT_DIMS = {
    "S1": ("exit_version",),
    "S2": ("reward_floor_R", "pivot_max_pct"),
    "S3": ("gate",),
    "S4": ("footprint", "ipo_taxonomy"),
    "S5": ("survival_sizing",),
}

# S2 reward floor: 5.0 is the variant (2.5 is BASELINE). S2 pivot: 1.5 is the variant (None is BASELINE).
FOOTPRINT_PRESENCE = ("ABSORPTION", "ACCUMULATION", "HEAVY_DELIVERY_UP")   # ASSUMPTION: presence classes kept, rest dropped
IPO_DEPTH_VETO_PCT = 40.0                                                   # doc S4: hard veto of bases deeper than 40%
IPO_AGE_SESSIONS = 252                                                      # ASSUMPTION: IPO taxonomy applies in the first year after listing
PIVOT_LATE_PCT = 1.5


def _archetypes():
    if str(WEB_TOOLS) not in sys.path:
        sys.path.insert(0, str(WEB_TOOLS))
    import archetypes  # noqa: WPS433  (read-only: EXIT_VERSIONS)
    return archetypes


def s1_exit_versions() -> list:
    """Every EXIT_VERSIONS id except the baseline, in table order."""
    return [v for v in _archetypes().EXIT_VERSIONS if v != BASELINE["exit_version"]]


def sprint_dims(sprint: str) -> tuple:
    if sprint not in SPRINT_DIMS:
        raise KeyError(f"unknown sprint {sprint!r}")
    return SPRINT_DIMS[sprint]


def variant_values(sprint: str) -> dict:
    """{dimension: [values]} for one sprint (the value set per dimension, not including BASELINE)."""
    if sprint == "S1":
        return {"exit_version": s1_exit_versions()}
    if sprint == "S2":
        return {"reward_floor_R": [5.0], "pivot_max_pct": [PIVOT_LATE_PCT]}
    if sprint == "S3":
        return {"gate": ["ON"]}
    if sprint == "S4":
        return {"footprint": ["ON"], "ipo_taxonomy": ["ON"]}
    if sprint == "S5":
        return {"survival_sizing": ["ON"]}
    raise KeyError(sprint)


def variants(sprint: str) -> list:
    """One config per variant value; each differs from BASELINE in exactly one key."""
    out = []
    for dim, vals in variant_values(sprint).items():
        for v in vals:
            cfg = dict(BASELINE)
            cfg[dim] = v
            out.append(cfg)
    return out


def changed_keys(cfg: dict) -> list:
    return sorted(k for k in BASELINE if cfg.get(k) != BASELINE[k])


def config_name(cfg: dict) -> str:
    ch = changed_keys(cfg)
    if not ch:
        return "BASELINE"
    return "+".join(f"{k}={cfg[k]}" for k in ch)


def lock_check(cfg: dict, sprint: str) -> None:
    """Raises if cfg has unknown keys, changes a key outside the sprint's dimensions, or changes more than one key."""
    unknown = sorted(set(cfg) - set(BASELINE))
    if unknown:
        raise ValueError(f"unknown configuration key(s) {unknown}")
    allowed = set(sprint_dims(sprint))
    extra = [k for k in changed_keys(cfg) if k not in allowed]
    if extra:
        raise ValueError(f"{sprint} locks {sorted(BASELINE)} except {sorted(allowed)}; also changed {extra}")
    if len(changed_keys(cfg)) > 1:
        raise ValueError(f"{sprint} is single-variable: changed {changed_keys(cfg)}")
    if "exit_version" in changed_keys(cfg):
        _ = _archetypes().EXIT_VERSIONS[cfg["exit_version"]]


def sprint_of(cfg: dict) -> str:
    ch = changed_keys(cfg)
    if not ch:
        return "BASELINE"
    for s, dims in SPRINT_DIMS.items():
        if ch[0] in dims:
            return s
    raise ValueError(f"no sprint owns {ch}")


def all_configs() -> list:
    """BASELINE first, then every sprint variant (S1..S5), each a single-variable change."""
    out = [dict(BASELINE)]
    for s in SPRINT_DIMS:
        out.extend(variants(s))
    return out
