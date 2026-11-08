"""Shutdown-when-done watcher (SatMaps).

Fires ONLY when the orchestrator has deliberately written `_SHUTDOWN_WHEN_DONE`
(whose content is the VERIFIED artifact sha) and that verification still holds:
  * the marker exists and is < 24 h old
  * the artifact's sha256 still equals the marker's sha (no rebuild happened since)
  * freshness is 0 (no source file is newer than the artifact -> nothing was edited since)

Any of those failing means work resumed or the state changed -> never fire.
Dry-run by default; --arm performs `shutdown /s /f /t 300` (5 min grace).
Cancel an armed shutdown with:  shutdown /a
"""
import argparse
import hashlib
import os
import subprocess
import sys
import time

REPO = r"C:\Users\satta\Downloads\koreanguy\SatMaps"
ARTIFACT = os.path.join(REPO, "market_map_2026-09-22.html")
MARKER = os.path.join(REPO, "_SHUTDOWN_WHEN_DONE")

# DEC-013 (owner's standing order): the queue keeps building after tonight's verified
# wave; the shutdown marker is written at this deadline REGARDLESS of the remaining
# backlog — but only when nothing is mid-flight (freshness 0: every source edit is
# already inside the artifact). After the deadline the watcher therefore needs no
# orchestrator to be alive: it verifies the state itself and writes the marker.
DEADLINE_ISO = "2026-09-23T11:30:00"   # local (IST) time


def past_deadline():
    try:
        import datetime
        return datetime.datetime.now() >= datetime.datetime.fromisoformat(DEADLINE_ISO)
    except Exception:  # noqa: BLE001
        return False


def marker_state():
    if not os.path.exists(MARKER):
        return None, "no marker"
    age_h = (time.time() - os.path.getmtime(MARKER)) / 3600.0
    if age_h > 24:
        return None, f"marker stale ({age_h:.1f} h) - ignoring"
    try:
        want = open(MARKER, encoding="utf-8").read().strip()
    except Exception as exc:  # noqa: BLE001
        return None, f"marker unreadable: {exc}"
    if not want:
        return None, "marker empty"
    return want, f"marker age {age_h:.2f} h"


def artifact_sha():
    h = hashlib.sha256()
    with open(ARTIFACT, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def freshness_zero():
    out = subprocess.run(
        ["bash", "-lc", f'cd "{REPO}" && find ui build_theme_matrix.py -type f -newer "{os.path.basename(ARTIFACT)}" | wc -l'],
        capture_output=True, text=True)
    try:
        return int(out.stdout.strip().splitlines()[-1]) == 0, out.stdout.strip()
    except Exception:  # noqa: BLE001
        return False, out.stdout.strip() or "find failed"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", action="store_true", help="perform the shutdown when the conditions hold")
    args = ap.parse_args()

    want, why = marker_state()

    # DEC-013: after the deadline the watcher writes the marker ITSELF — but only when
    # nothing is mid-flight (freshness 0 means every source edit already lives inside
    # the artifact, i.e. no build/lane is running). This is the shutdown's autonomous
    # path: it needs no orchestrator alive.
    if not want and past_deadline():
        fresh0, raw0 = freshness_zero()
        if fresh0:
            try:
                sha = artifact_sha()
                with open(MARKER, "w", encoding="utf-8") as fh:
                    fh.write(sha + "\n")
                print(f"[shutdown-watch] DEADLINE {DEADLINE_ISO} passed, freshness 0 -> wrote the marker ({sha[:16]})")
                want, why = marker_state()
            except Exception as exc:  # noqa: BLE001
                print(f"[shutdown-watch] deadline marker write failed: {exc}")
        else:
            print(f"[shutdown-watch] past deadline but freshness != 0 ({raw0}) - a lane/build is mid-flight, NOT firing")

    sha_ok, sha_now = (False, "")
    fresh, fresh_raw = False, ""
    if want:
        sha_now = artifact_sha()
        sha_ok = (sha_now == want)
        fresh, fresh_raw = freshness_zero()

    fire = bool(want) and sha_ok and fresh
    print(f"[shutdown-watch] marker: {'yes' if want else 'no'} ({why}) | sha match: {sha_ok} | freshness 0: {fresh} ({fresh_raw})")
    if fire:
        if args.arm:
            print("[shutdown-watch] ARMED: shutdown /s /f /t 300 - cancel within 5 min with: shutdown /a")
            os.system("shutdown /s /f /t 300")
        else:
            print("[shutdown-watch] DRY-RUN: conditions hold; would shut down.")
    else:
        print("[shutdown-watch] not firing (work may still be running, or nothing is verified-complete).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
