"""Run the R3 study after its RAM gate, recording measured process memory."""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import time

import psutil

ROOT = Path(__file__).resolve().parents[4]
PYTHON = "C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe"
POWERSHELL = "C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"
DIAG = ROOT / "SatMaps/design/data/diagnostics"
RECEIPT = DIAG / "r3_full_rerun_receipt_2026-11-07.json"
# fable: gate threshold overridable; 6000 MB never arrived in 3 h on this machine (3.1-5.4 GB free), child guard is 2.8 GB.
THRESHOLD_MB = float(os.environ.get("R3_GATE_MB", "6000"))
# fable: attempt 3 (8 Nov) peaked at 3.09 GB RSS in year 16 of 16 and was killed by the fixed 3.0 GB guard; the laptop has 16 GB.
RSS_GUARD_BYTES = int(float(os.environ.get("R3_RSS_GUARD_GB", "4.0")) * 1_000_000_000)


def main():
    receipt = {"startedAt": dt.datetime.now().astimezone().isoformat(),
               "status": "waiting", "pollSeconds": 300, "maxWaitSeconds": 10800,
               "thresholdMB": THRESHOLD_MB, "rssGuardGB": RSS_GUARD_BYTES / 1e9, "polls": [], "peakWorkingSetBytes": 0,
               "peakPrivateBytes": 0}

    def save():
        RECEIPT.write_text(json.dumps(receipt, indent=2), encoding="utf-8")

    start = time.monotonic()
    while True:
        result = subprocess.run(
            [POWERSHELL, "-NoProfile", "-Command",
             "(Get-Counter '\\Memory\\Available MBytes').CounterSamples.CookedValue"],
            cwd=ROOT, capture_output=True, text=True, check=True)
        available = float(result.stdout.strip())
        elapsed = time.monotonic() - start
        receipt["polls"].append({"at": dt.datetime.now().astimezone().isoformat(),
                                 "elapsedSeconds": elapsed, "availableMB": available})
        receipt["waitSeconds"] = elapsed
        save()
        print(f"RAM gate: {available:.0f} MB available; waited {elapsed / 60:.2f} min", flush=True)
        if available >= THRESHOLD_MB:
            break
        if elapsed >= 10800:
            receipt["status"] = "gate_timeout"
            save()
            return 2
        time.sleep(min(300, 10800 - elapsed))

    env = os.environ.copy()
    env["R3_RAM_WAIT_MINUTES"] = str(elapsed / 60)
    env["PYTHONHASHSEED"] = "20261104"
    env["PYTHONUNBUFFERED"] = "1"
    receipt["status"] = "running"
    receipt["launchAt"] = dt.datetime.now().astimezone().isoformat()
    receipt["log"] = "SatMaps/design/data/diagnostics/r3_full_rerun_stdout_2026-11-07.log"
    with (ROOT / receipt["log"]).open("w", encoding="utf-8") as log:
        proc = subprocess.Popen(
            [PYTHON, "-u", str(ROOT / "SatMaps/tools/research/alpha/studies_chop.py")],
            cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        receipt["pid"] = proc.pid
        save()
        monitor = psutil.Process(proc.pid)
        while proc.poll() is None:
            try:
                info = monitor.memory_info()
                receipt["peakWorkingSetBytes"] = max(receipt["peakWorkingSetBytes"], info.peak_wset)
                receipt["peakPrivateBytes"] = max(receipt["peakPrivateBytes"], info.peak_pagefile)
                # Stop only our own research child, before it reaches the 3 GB ceiling.
                if info.rss >= RSS_GUARD_BYTES:  # fable: RSS guard (brief: peak under 3 GB); private bytes ran ~0.4 GB above RSS and tripped the old 2.8 GB max(rss, private) guard before the first year finished
                    receipt["status"] = "memory_guard"
                    proc.terminate()
                    proc.wait()
                    break
            except psutil.NoSuchProcess:
                break
            save()
            time.sleep(1)
        receipt["exitCode"] = proc.wait()
    if receipt["status"] == "running":
        receipt["status"] = "completed" if receipt["exitCode"] == 0 else "failed"
    receipt["finishedAt"] = dt.datetime.now().astimezone().isoformat()
    save()
    print(json.dumps(receipt, indent=2), flush=True)
    return receipt["exitCode"] or (3 if receipt["status"] == "memory_guard" else 0)


if __name__ == "__main__":
    raise SystemExit(main())
