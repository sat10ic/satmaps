"""Build heartbeat — REPORTER ONLY, no LLM, never writes the artifact (R15).

Prints exactly one line and exits 0 unless a build is overdue. "Overdue" means:
a bhavcopy newer than the artifact's own session exists on disk, AND no build log
has been touched in the last OVERDUE_MINUTES (so a running build is never reported
as overdue).

    python tools/build_heartbeat.py            # one line, exit 0 / 1
    python tools/build_heartbeat.py --json     # machine-readable
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BHAV = os.path.abspath(os.path.join(REPO, "..", "data", "bhavcopy"))
ARTIFACT = os.path.join(REPO, "market_map_2026-09-25.html")
LOGS = os.path.join(REPO, "design", "archive", "market_map_check_20260921", "rebuild_*.log")
OVERDUE_MINUTES = 40

# sec_bhavdata_full_DDMMYYYY.csv -> the date the NAME claims
NAME_DATE = re.compile(r"sec_bhavdata_full_(\d{2})(\d{2})(\d{4})\.csv$")


def latest_bhavcopy_date():
    best = None
    for path in glob.glob(os.path.join(BHAV, "*.csv")):
        m = NAME_DATE.search(os.path.basename(path))
        if not m:
            continue
        try:
            d = dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except ValueError:
            continue
        if best is None or d > best:
            best = d
    return best


def artifact_session(path=ARTIFACT):
    """The payload's OWN top-level session key — never the filename (R14).

    `DATA.callScore.session` is the PRIOR session, so the first `"session":"` in
    the file is wrong; the top-level key sits next to schemaVersion.
    """
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            head = fh.read(40_000_000)
    except Exception:
        return None
    m = re.search(r'"schemaVersion"\s*:\s*\d+\s*,\s*"session"\s*:\s*"(\d{4}-\d{2}-\d{2})"', head)
    if m:
        return m.group(1)
    m = re.search(r'window\.DATA\s*=\s*\{.*?"session"\s*:\s*"(\d{4}-\d{2}-\d{2})"', head, re.S)
    return m.group(1) if m else None


def newest_build_log_age_min():
    newest = 0.0
    now = time.time()
    for path in glob.glob(LOGS):
        age = (now - os.path.getmtime(path)) / 60.0
        newest = max(newest, age)
    return newest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    sess = artifact_session()
    latest = latest_bhavcopy_date()
    age = newest_build_log_age_min()
    have = bool(sess) and bool(latest)
    behind = (dt.date.fromisoformat(sess) < latest) if have else False
    build_running = age < OVERDUE_MINUTES

    overdue = behind and not build_running
    if not sess:
        line, code = "no artifact session readable — build overdue", 1
    elif overdue:
        line = (f"OVERDUE: artifact session {sess} is behind the newest bhavcopy "
                f"{latest.isoformat()} and no build log in {OVERDUE_MINUTES}m "
                f"(last log {age:.0f}m ago) — run tools/nightly.py")
        code = 1
    elif behind:
        line = f"build in flight: newest log touched {age:.0f}m ago (target {latest.isoformat()})"
        code = 0
    else:
        line = f"build {sess} is current (newest bhavcopy {latest.isoformat() if latest else '?'})"
        code = 0

    if args.json:
        print(json.dumps({"artifact_session": sess, "newest_bhavcopy": latest.isoformat() if latest else None,
                          "last_log_age_min": round(age, 1), "overdue": overdue}, ensure_ascii=False))
    else:
        print(line)
    return code


if __name__ == "__main__":
    sys.exit(main())
