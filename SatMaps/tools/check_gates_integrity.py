#!/usr/bin/env python
"""tools/check_gates_integrity.py — prove config/gates.json has not been hand-edited.

Master spec §4.6 line 179: "config/gates.json is versioned with a SHA stamped in the
payload, plus a pre-commit hook and a nightly hash check."

This is the single checker both callers use, so the pre-commit hook and the nightly
check can never disagree about what "unchanged" means.

It verifies three things, and each is a real attack on the file:

  1. PAYLOAD SHA. `payload_sha256` is a hash of the payload with that field removed.
     If anyone edits a threshold, a policy, a ciLo or the version and does not
     recompute the stamp, this fails. Re-stamping by hand is possible but then
     config_counter_n / the cells sha have to line up too - which is why the
     provenance block is checked separately.

  2. PROVENANCE SHA. `provenance.cells_sha256` must equal a fresh hash of the
     cell sidecar. If the EDGE TABLE was recomputed with different results but the
     gates file was left alone, the two no longer agree and this fails. That is
     the "auto-downgrade on drift" hook: it catches a stale gates file.

  3. FAIL-CLOSED SHAPE. A gates file whose `policy.fail_closed` is not true, or
     which sets `auto_upgrade`, is rejected outright - regardless of its hash. A
     file that fails open is worse than no file.

Exit codes: 0 clean · 1 drift/tamper · 2 absent or unreadable.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GATES = os.path.join(ROOT, "config", "gates.json")


def sha_of_payload(gates: dict) -> str:
    """The stamp is a hash of the payload EXCLUDING payload_sha256 itself."""
    body = {k: v for k, v in gates.items() if k != "payload_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def main() -> int:
    if not os.path.exists(GATES):
        print(f"FAIL: {os.path.relpath(GATES, ROOT)} does not exist", file=sys.stderr)
        return 2
    try:
        with open(GATES, "r", encoding="utf-8") as f:
            gates = json.load(f)
    except Exception as e:
        print(f"FAIL: gates.json is unreadable: {e}", file=sys.stderr)
        return 2

    problems = []

    # ── 3. fail-closed shape, checked FIRST because it is not hash-covered ──
    pol = gates.get("policy") or {}
    if pol.get("fail_closed") is not True:
        problems.append("policy.fail_closed is not true - this gates file fails OPEN")
    if pol.get("auto_upgrade") is not False:
        problems.append("policy.auto_upgrade is not false - master spec forbids auto-upgrade")
    if pol.get("ordering_statistic") != "ciLo_val":
        problems.append(
            f"policy.ordering_statistic is {pol.get('ordering_statistic')!r}, expected 'ciLo_val' "
            "(G1 admits on the CI lower bound, so the ordering must use the same statistic)")

    # ── 1. payload stamp ──
    stamped = gates.get("payload_sha256")
    if not stamped:
        problems.append("payload_sha256 is missing - the file is unversioned (master spec line 179)")
    else:
        actual = sha_of_payload(gates)
        if actual != stamped:
            problems.append(
                f"payload_sha256 mismatch: stamped {stamped[:16]}… but the payload hashes to "
                f"{actual[:16]}… - the file was edited without re-stamping")

    # ── 2. provenance: the gates must still describe the current cell sidecar ──
    prov = gates.get("provenance") or {}
    cells_rel = prov.get("cells_source")
    cells_sha = prov.get("cells_sha256")
    if not cells_rel or not cells_sha:
        problems.append("provenance is incomplete - cannot tell which cells this was built from")
    else:
        cp = os.path.join(ROOT, cells_rel)
        if not os.path.exists(cp):
            problems.append(f"provenance names {cells_rel}, which no longer exists")
        else:
            try:
                with open(cp, "r", encoding="utf-8") as f:
                    cells = json.load(f).get("cells")
                fresh = hashlib.sha256(
                    json.dumps(cells, sort_keys=True, separators=(",", ":")).encode("utf-8")
                ).hexdigest()
                if fresh != cells_sha:
                    problems.append(
                        f"DRIFT: {cells_rel} has been recomputed (sha {fresh[:16]}…) but gates.json "
                        f"was built from {cells_sha[:16]}… - the gates file is STALE and must be "
                        "rebuilt, or the edges it admits no longer match the table")
            except Exception as e:
                problems.append(f"provenance check could not read {cells_rel}: {e}")

    if problems:
        print("GATES INTEGRITY: FAIL")
        for p in problems:
            print(f"  - {p}")
        return 1

    t = gates.get("admission_tally") or {}
    print("GATES INTEGRITY: OK")
    print(f"  version {gates.get('version')} · payload_sha256 {gates['payload_sha256'][:16]}…")
    print(f"  admitted {t.get('admitted')} of {t.get('cells_evaluated')} cells · "
          f"{len(gates.get('policy_matrix') or {})} family x regime policies")
    if gates.get("unavailable_gates"):
        # report the ACTUAL reason per study. The first version printed one flat
        # "study absent" line for all of them, which called a study that ran and
        # reached no conclusion "absent" - the same present-vs-proven confusion
        # DEC-024 fixed in the builder (measured 2026-09-26).
        for name, st in (gates.get("companion_studies") or {}).items():
            if st.get("status") == "ABSENT":
                print(f"  gate {name}: NOT RUN (study absent)")
            elif st.get("status") == "PRESENT_BUT_INCONCLUSIVE":
                print(f"  gate {name}: NOT RUN (study present, did not conclude)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
