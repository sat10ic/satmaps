# tools/build_session_manifests.py - V05 clause 1: byte-stable source manifests for the
# frozen historical-session set.
#
# Walks history/snapshots/*.parquet (sorted), and for every session records: file sha256,
# bytes, row count, the exact column tuple, and the embedded session date. Emits
# design/data/replay_manifest.json — sorted, timestamp-free, byte-identical across runs of
# the same store (determinism self-checked when passed --twice).
#
#   py tools/build_session_manifests.py [--twice]
#
# These manifests are the V05 foundation: replay proofs, availability-time joins and the
# per-feature readiness report all key off them.
import hashlib
import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SNAP_DIR = os.path.join(ROOT, "history", "snapshots")
OUT = os.path.join(ROOT, "design", "data", "replay_manifest.json")
ATTR = "attr-satmaps-v05-session-manifests-20260920-106"


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest():
    files = sorted(f for f in os.listdir(SNAP_DIR) if f.endswith(".parquet"))
    sessions = []
    for fname in files:
        p = os.path.join(SNAP_DIR, fname)
        df = pd.read_parquet(p)
        session_dates = sorted(set(df["session"].astype(str))) if "session" in df.columns else []
        sessions.append({
            "file": "history/snapshots/" + fname,
            "session": session_dates[0] if len(session_dates) == 1 else (session_dates or None),
            "sha256": sha_file(p),
            "bytes": os.path.getsize(p),
            "rows": int(len(df)),
            "columns": list(df.columns),
            "symbols": int(df["symbol"].nunique()) if "symbol" in df.columns else None,
        })
    # business-day gaps are informational: the store simply has no bar for non-trading days
    dates = [s["session"] for s in sessions if s["session"]]
    manifest = {
        "attribution_id": ATTR,
        "manifest_id": "satmaps.replay-sessions",
        "manifest_version": "1.0.0",
        "source_dir": "history/snapshots",
        "session_count": len(sessions),
        "first_session": dates[0] if dates else None,
        "last_session": dates[-1] if dates else None,
        "sessions": sorted(sessions, key=lambda s: s["file"]),
        "determinism": "sorted inputs, sha256 content hashes, no timestamps - byte-identical across runs of the same store",
    }
    return manifest


def main():
    twice = "--twice" in sys.argv
    m1 = build_manifest()
    payload = json.dumps(m1, indent=1, ensure_ascii=False) + "\n"
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(payload)
    out_sha = hashlib.sha256(payload.encode("utf-8")).hexdigest()

    if twice:
        m2 = build_manifest()
        payload2 = json.dumps(m2, indent=1, ensure_ascii=False) + "\n"
        if payload2 != payload:
            print("NOT DETERMINISTIC")
            return 1

    print(ATTR)
    print(f"  sessions : {m1['session_count']}  ({m1['first_session']} .. {m1['last_session']})")
    print(f"  manifest -> {OUT}")
    print(f"  determinism: " + ("verified (byte-identical rebuild)" if twice else "not checked (pass --twice)"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
