"""Frozen, standalone testlab preregistrations; importing this module writes nothing.

The production experiment ledger's pure hash helper is reused, but its load/save
functions are never called. These separate records can be cited by a later,
explicit ledger integration without changing the production ledger during tests.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from tools.experiment_ledger import h


ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "satmaps-testlab-prereg-1"
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}\Z")
_FIELDS = {"schema", "cells", "pass_bars", "code_files", "data_window", "protocol"}


def _json_copy(value):
    """Reject non-JSON values (including NaN), then detach caller-owned objects."""
    try:
        return json.loads(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False))
    except (TypeError, ValueError) as exc:
        raise ValueError("preregistration inputs must be finite JSON values") from exc


def _safe_id(value):
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError("experiment ID must contain only letters, digits, underscores and hyphens")
    return value


def _safe_path(value):
    path = Path(value)
    if ".." in path.parts:
        raise ValueError("parent traversal is not allowed")
    return path


def _validate_record(record):
    if not isinstance(record, dict) or set(record) != _FIELDS | {"hash"}:
        raise ValueError("invalid preregistration record fields")
    copy = _json_copy(record)
    if copy["schema"] != SCHEMA:
        raise ValueError("unsupported preregistration schema")
    files = copy["code_files"]
    if not isinstance(files, list) or not files:
        raise ValueError("preregistration requires code files")
    names = []
    for item in files:
        if (not isinstance(item, dict) or set(item) != {"path", "sha256"}
                or not isinstance(item["path"], str) or not item["path"]
                or not isinstance(item["sha256"], str)
                or not re.fullmatch(r"[0-9a-f]{64}", item["sha256"])):
            raise ValueError("invalid code-file manifest")
        names.append(item["path"])
    if names != sorted(set(names)):
        raise ValueError("code-file manifest must be sorted and unique")
    body = {key: copy[key] for key in _FIELDS}
    if copy["hash"] != h(body):
        raise ValueError("preregistration hash mismatch")
    return copy


def build_record(*, cells, pass_bars, code_paths, data_window, protocol=None) -> dict:
    """Bind the complete protocol and sorted hashes of exact source-file bytes.

    Source paths under ROOT are recorded relative to ROOT; other explicit paths
    retain their absolute identity. Relative inputs are resolved from the caller's
    current directory. Changing source bytes or any JSON input changes the hash.
    """
    files = {}
    if isinstance(code_paths, (str, bytes, Path)):
        raise ValueError("code_paths must be a collection of file paths")
    for raw_path in code_paths:
        path = _safe_path(raw_path).resolve(strict=True)
        if not path.is_file():
            raise ValueError(f"code path is not a file: {path}")
        try:
            name = path.relative_to(ROOT).as_posix()
        except ValueError:
            name = path.as_posix()
        files[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    if not files:
        raise ValueError("preregistration requires at least one code file")
    body = _json_copy({
        "schema": SCHEMA,
        "cells": cells,
        "pass_bars": pass_bars,
        "code_files": [{"path": name, "sha256": files[name]} for name in sorted(files)],
        "data_window": data_window,
        "protocol": protocol,
    })
    return {**body, "hash": h(body)}


def write_registration(record, experiment_id, directory=None) -> Path:
    """Write a new immutable registration; existing IDs are never overwritten."""
    copy = _validate_record(record)
    experiment_id = _safe_id(experiment_id)
    directory = _safe_path(directory) if directory is not None else ROOT / "design/data/experiment_prereg"
    directory = directory.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{experiment_id}.json"
    payload = json.dumps(copy, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    with path.open("x", encoding="utf-8") as handle:
        handle.write(payload)
    return path


def require_registration(path, expected) -> dict:
    """Require a present, intact registration matching a freshly built record.

    Both full records are rehashed; matching caller-supplied hash strings alone
    cannot hide an edited manifest. Rebuild ``expected`` before a run to detect
    changed source files as well as protocol changes.
    """
    expected = _validate_record(expected)
    try:
        with _safe_path(path).open(encoding="utf-8") as handle:
            stored = _validate_record(json.load(handle))
    except (OSError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("preregistration is missing or unreadable") from exc
    if stored != expected:
        raise ValueError("preregistration mismatch with the expected experiment")
    return stored
