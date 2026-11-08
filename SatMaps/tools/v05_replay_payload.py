# tools/v05_replay_payload.py - V05 clause 1: deterministic reproduction of the frozen
# session payload + the fail-closed session/input guard.
#
#   py tools/v05_replay_payload.py
#
# (a) reproduces the frozen session twice via build_rts_data.main() into a build-scoped
#     output - byte-identical across runs, and semantically equal to the committed
#     design/prototype/rts_data.js (same JSON body);
# (b) proves the guard: replaying with a mismatched SESSION/input pair raises the honest
#     SystemExit instead of shipping a mixed-vintage payload.
# Writes design/data/replay_report.json.
import json
import os
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools'))

ATTR = "attr-satmaps-v05-replay-payload-20260920-109"
OUT = os.path.join(ROOT, "design", "data", "replay_report.json")

import build_rts_data as b  # noqa: E402

REPLAY_DIR = os.path.join(ROOT, "design", "build", "replay")
os.makedirs(REPLAY_DIR, exist_ok=True)


def build_to(path_out):
    b.DST = path_out
    return b.main()


def load_body(js_path):
    raw = open(js_path, encoding="utf-8").read()
    marker = "window.RTS = "
    body = raw[raw.index(marker) + len(marker):].rstrip().rstrip(";")
    return json.loads(body)


def main():
    report = {"attribution_id": ATTR, "checks": {}}

    # (a) deterministic reproduction of the frozen session, twice
    digests = []
    for run in (1, 2):
        out_js = os.path.join(REPLAY_DIR, f"rts_data_replay_r{run}.js")
        b.DST = Path(out_js)
        b.main()
        digests.append(open(out_js, "rb").read())
    report["checks"]["deterministic"] = digests[0] == digests[1]

    # semantic equality with the committed prototype payload
    committed = os.path.join(ROOT, "design", "prototype", "rts_data.js")
    report["checks"]["semantically_equal_to_committed"] = (
        digests[0] == open(committed, "rb").read())

    # (b) the guard: a mismatched SESSION/input pair fails closed
    b.SESSION = "2026-09-11"  # regime has this row; the frozen input does not
    refused = False
    try:
        b.DST = Path(os.path.join(REPLAY_DIR, "rts_data_mismatch.js"))
        b.main()
    except SystemExit:
        refused = True
    report["checks"]["mismatch_fails_closed"] = refused
    b.SESSION = "2026-09-18"

    out = {
        "attribution_id": ATTR,
        "session": "2026-09-18",
        "checks": report["checks"],
        "note": "Replaying an EARLIER decision session is not possible today: the candidates "
                "input is a single frozen JSON (2026-09-18). Per-session frozen inputs are the "
                "V00D/V05 snapshot-replay work; the guard above guarantees no mixed-vintage "
                "payload ships in the meantime.",
    }
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(json.dumps(out, indent=1, ensure_ascii=False) + "\n")

    ok = all(report["checks"].values())
    print(ATTR)
    print("  checks:", json.dumps(report["checks"]))
    print("  PASS" if ok else "  FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
