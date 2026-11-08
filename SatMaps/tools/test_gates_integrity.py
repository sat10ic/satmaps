#!/usr/bin/env python
"""tools/test_gates_integrity.py — attack the gates checker, then confirm it bites.

A checker that has never rejected anything is indistinguishable from no checker. So
each case below TAMPERS with a copy of the real config/gates.json and asserts the
checker FAILS, and then asserts the untouched file PASSES.

The three attacks are the three things the spec actually cares about:
  A. someone tightens or loosens a threshold and does not re-stamp  -> payload sha
  B. the edge table is recomputed and gates.json is left stale      -> provenance sha
  C. someone flips the file to fail-open                          -> shape check
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GATES = os.path.join(ROOT, "config", "gates.json")
CHECK = os.path.join(ROOT, "tools", "check_gates_integrity.py")
PY = sys.executable

CHECKS = []


def check(name: str, cond: bool, detail: str = "") -> None:
    CHECKS.append((name, bool(cond), detail))


def run_check(gates_path: str, root: str) -> tuple[int, str]:
    """Run the checker against whatever is currently at gates_path.

    The caller owns the save/restore. The first version of this helper snapshotted and
    restored the file on every call, which meant six sequential runs each copied the
    PREVIOUS run's tampered file into place as the new "backup" - so the final restore
    left case E's `ordering_statistic: mean_val` on disk. The real file survived only by
    luck (measured 2026-09-26: assertion F failed for exactly that reason). Restoration
    is now done once, by main(), from a snapshot taken before any tampering.
    """
    r = subprocess.run([PY, CHECK], capture_output=True, text=True, cwd=root)
    return r.returncode, (r.stdout + r.stderr)


def write_tampered(gates_path: str, obj: dict) -> None:
    with open(gates_path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1)


def restamp(obj: dict) -> dict:
    """Recompute payload_sha256 so ONLY the shape checks can catch the tamper."""
    import hashlib
    body = {k: v for k, v in obj.items() if k != "payload_sha256"}
    obj["payload_sha256"] = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    return obj


def main() -> int:
    if not os.path.exists(GATES):
        print(f"FATAL: {GATES} not found - run tools/build_gates_json.py first")
        return 2
    with open(GATES, "r", encoding="utf-8") as f:
        good = json.load(f)
    # ONE snapshot before any tampering; ONE restore in the finally block below.
    _tmpdir = tempfile.mkdtemp(prefix="gates_backup_")
    _snapshot = os.path.join(_tmpdir, "gates.json")
    shutil.copy2(GATES, _snapshot)

    try:
        rc_attacks = _attacks(good, _snapshot)
    finally:
        shutil.copy2(_snapshot, GATES)
        shutil.rmtree(_tmpdir, ignore_errors=True)

    # ── F. runs AFTER the restore, not before it ──
    # The first version of this assertion sat inside _attacks(), so it read GATES
    # while case E's tampered file was still on disk and reported a leak that the
    # finally block then fixed anyway - a false failure that taught the test to
    # distrust its own restore (measured 2026-09-26). Ordering is the whole point:
    # read the file only once it has been put back.
    with open(GATES, "r", encoding="utf-8") as f:
        restored = json.load(f)
    ok = json.dumps(restored, sort_keys=True) == json.dumps(good, sort_keys=True)
    CHECKS.append(("F: the on-disk gates file is identical to the pre-attack state", ok,
                   "a tamper leaked to disk - the restore path is broken"))
    _report()
    return rc_attacks


def _report() -> None:
    fails = [c for c in CHECKS if not c[1]]
    print("# test_gates_integrity — attack the checker, confirm it bites")
    for name, ok, detail in CHECKS:
        if not ok:
            print(f"  FAIL  {name}   {detail[:180]}")
    print(f"RECEIPT: {len(fails)} failed of {len(CHECKS)} assertions")
    print("test_gates_integrity: " + ("PASS" if not fails else "FAILED"))


def _attacks(good: dict, _snapshot: str) -> int:
    # ── 0. the real file passes ──
    rc, out = run_check(GATES, ROOT)
    check("the real gates.json passes its own checker", rc == 0, out.strip()[:200])
    check("the pass message states the admitted count",
          "admitted" in out, out.strip()[:200])

    # ── A. tamper without re-stamping ──
    bad = copy.deepcopy(good)
    if bad.get("policy_matrix"):
        k = sorted(bad["policy_matrix"])[0]
        bad["policy_matrix"][k]["ciLo_val"] = 9.999   # an absurd, self-serving bound
    bad["admission_tally"]["admitted"] = 99999
    write_tampered(GATES, bad)
    rc, out = run_check(GATES, ROOT)
    check("A: an edited payload without re-stamping is REJECTED", rc == 1, out.strip()[:200])
    check("A: the rejection names the sha mismatch", "payload_sha256 mismatch" in out, out.strip()[:200])

    # ── B. provenance drift (stale gates) ──
    bad = copy.deepcopy(good)
    bad["provenance"]["cells_sha256"] = "0" * 64
    write_tampered(GATES, bad)
    rc, out = run_check(GATES, ROOT)
    # a changed provenance sha is itself a payload edit, so it is caught either way;
    # what matters is that it is caught and that the reason is legible
    check("B: a forged provenance sha is REJECTED", rc == 1, out.strip()[:200])

    # ── C. fail-open shape ──
    bad = copy.deepcopy(good)
    bad["policy"]["fail_closed"] = False
    restamp(bad)  # re-stamped, so ONLY the shape check can catch it
    write_tampered(GATES, bad)
    rc, out = run_check(GATES, ROOT)
    check("C: a RE-STAMPED fail-open file is still REJECTED", rc == 1, out.strip()[:200])
    check("C: the rejection names the fail-open policy", "fails OPEN" in out, out.strip()[:200])

    # ── D. auto-upgrade forbidden ──
    bad = copy.deepcopy(good)
    bad["policy"]["auto_upgrade"] = True
    restamp(bad)
    write_tampered(GATES, bad)
    rc, out = run_check(GATES, ROOT)
    check("D: auto_upgrade=true is REJECTED even when re-stamped", rc == 1, out.strip()[:200])

    # ── E. wrong ordering statistic ──
    bad = copy.deepcopy(good)
    bad["policy"]["ordering_statistic"] = "mean_val"
    restamp(bad)
    write_tampered(GATES, bad)
    rc, out = run_check(GATES, ROOT)
    check("E: ordering on the mean instead of ciLo is REJECTED", rc == 1, out.strip()[:200])

    # NOTE: there is deliberately no restore check here. The restore assertion runs
    # in main() AFTER the finally block has put the file back, because reading GATES
    # before that restore reads the tampered file and reports a phantom leak.
    return 0


if __name__ == "__main__":
    sys.exit(main())
