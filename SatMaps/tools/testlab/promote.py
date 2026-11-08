"""Reviewable proposals for exact proven cells; never mutate the live registry.

The live feature registry is feature-wide and has no conditional-cell schema.
This separate proposal format preserves cell boundaries for explicit review and
future integration; it does not grant a global ACT default or save a ledger.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from .prereg import ROOT, _json_copy, _safe_id, _safe_path


SCHEMA = "satmaps-testlab-promotion-proposal-1"
_METRICS = ("N", "raw_mean_r", "shrunk_mean_r", "ci", "q_value")


def _finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _proven_row(row):
    if not isinstance(row, dict) or row.get("status") != "PROVEN":
        raise ValueError("proposal updates must contain only PROVEN cells")
    cell = row.get("cell")
    if not isinstance(cell, list) or not cell:
        raise ValueError("a proposal requires an explicit nonempty exact cell")
    axes = []
    for pair in cell:
        if (not isinstance(pair, list) or len(pair) != 2
                or not isinstance(pair[0], str) or not pair[0]
                or not isinstance(pair[1], (str, int, float, bool))
                or pair[1] == "" or (isinstance(pair[1], float) and not math.isfinite(pair[1]))):
            raise ValueError("cell must contain explicit [axis, level] pairs")
        axes.append(pair[0])
    if len(set(axes)) != len(axes):
        raise ValueError("cell axes must be unique")
    if any(key not in row for key in _METRICS):
        raise ValueError("proven cell is missing evidence metrics")
    if not isinstance(row["N"], int) or isinstance(row["N"], bool) or row["N"] < 100:
        raise ValueError("PROVEN cell requires at least 100 trades")
    if not all(_finite(row[key]) for key in ("raw_mean_r", "shrunk_mean_r", "q_value")):
        raise ValueError("cell evidence must be finite")
    ci = row["ci"]
    if not isinstance(ci, list) or len(ci) != 2 or not all(_finite(x) for x in ci) or ci[0] > ci[1]:
        raise ValueError("invalid confidence interval")
    if not 0 <= row["q_value"] <= .10 or ci[0] <= 0 or row["shrunk_mean_r"] <= 0 or row["raw_mean_r"] <= 0:
        raise ValueError("PROVEN evidence must have positive means/CI and FDR <=10%")
    return _json_copy({key: row[key] for key in ("cell", *_METRICS, "status")})


def _validate_proposal(proposal):
    fields = {"schema", "preregistration_id", "final", "scope", "requires_review", "updates"}
    if not isinstance(proposal, dict) or set(proposal) != fields:
        raise ValueError("invalid proposal fields")
    if (proposal["schema"] != SCHEMA or proposal["final"] is not True
            or proposal["scope"] != "exact_cells_only" or proposal["requires_review"] is not True):
        raise ValueError("proposal must be final, cell-scoped and subject to review")
    _safe_id(proposal["preregistration_id"])
    if not isinstance(proposal["updates"], list):
        raise ValueError("proposal updates must be a list")
    updates = [_proven_row(row) for row in proposal["updates"]]
    keys = [json.dumps(sorted(row["cell"]), sort_keys=True) for row in updates]
    if len(keys) != len(set(keys)):
        raise ValueError("proposal contains duplicate cells")
    return {**proposal, "updates": updates}


def propose_updates(edge_map, *, preregistration_id) -> dict:
    """Select only final PROVEN rows, retaining their exact conditioning cells."""
    preregistration_id = _safe_id(preregistration_id)
    if not isinstance(edge_map, dict) or edge_map.get("final") is not True:
        raise ValueError("promotion requires a final edge map")
    if edge_map.get("preregistration_id") != preregistration_id:
        raise ValueError("edge map preregistration ID differs")
    rows = edge_map.get("rows")
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("edge map rows must be a list of records")
    proposal = {
        "schema": SCHEMA,
        "preregistration_id": preregistration_id,
        "final": True,
        "scope": "exact_cells_only",
        "requires_review": True,
        "updates": [_proven_row(row) for row in rows if row.get("status") == "PROVEN"],
    }
    return _validate_proposal(proposal)


def write_proposal(proposal, path) -> Path:
    """Exclusively create a PROPOSAL JSON; refuse every live-registry alias."""
    proposal = _validate_proposal(proposal)
    path = _safe_path(path)
    if "PROPOSAL" not in path.name or path.suffix.lower() != ".json":
        raise ValueError("proposal filename must include PROPOSAL and end in .json")
    resolved = path.resolve()
    registry = (ROOT / "design/data/feature_registry.json").resolve()
    if path.name.casefold() == "feature_registry.json" or resolved == registry:
        raise ValueError("cannot write a live feature registry")
    if resolved.name.casefold() == "feature_registry.json":
        raise ValueError("cannot write a live feature registry")
    payload = json.dumps(proposal, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    resolved.parent.mkdir(parents=True, exist_ok=True)
    with resolved.open("x", encoding="utf-8") as handle:
        handle.write(payload)
    return resolved
