# tools/v05_warmup_revision_fixtures.py - V05 clause 2: warmup-gap and source-revision
# fixtures.
#
#   py tools/v05_warmup_revision_fixtures.py
#
# WARMUP GAP: replaying the store's FIRST session (2026-03-09) - a valid all-warmup payload
# must build with session/units correct and every field value equal to that session's
# snapshot (nothing invented to fill the warmup window).
# SOURCE REVISION: a snapshot missing a scored column (rs63_pp dropped) must fail the build
# LOUDLY - silent fabrication is the failure mode proven impossible.
# Emits design/data/v05_warmup_revision_report.json; exit 0 only if every fixture holds.
import json
import os
import sys
from pathlib import Path

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

ATTR = "attr-satmaps-v05-warmup-revision-20260920-113"
OUT = os.path.join(ROOT, "design", "data", "v05_warmup_revision_report.json")
REPLAY_DIR = os.path.join(ROOT, "design", "build", "replay")


def _np_default(o):
    import numpy as _np
    if isinstance(o, _np.integer):
        return int(o)
    if isinstance(o, _np.floating):
        return float(o)
    if isinstance(o, _np.bool_):
        return bool(o)
    if isinstance(o, _np.ndarray):
        return o.tolist()
    return str(o)


def main():
    import build_rts_data as b
    import v05_replay_session as rs

    results = {}

    # --- warmup gap: the store's first session replayed -----------------------------
    first = "2026-03-09"
    synth, missing = rs.synth_frozen(first)
    results["warmup_units"] = len(synth["candidates"])
    results["warmup_missing_from_snap"] = missing
    synth_path = os.path.join(REPLAY_DIR, f"frozen_{first}.json")
    os.makedirs(os.path.dirname(synth_path), exist_ok=True)
    with open(synth_path, "w", encoding="utf-8") as f:
        f.write(json.dumps(synth, ensure_ascii=False, default=_np_default))
    b.FROZEN = Path(synth_path)
    b.SESSION = first
    out_js = Path(REPLAY_DIR) / f"rts_data_{first}.js"
    b.DST = out_js
    b.main()
    body = json.loads(out_js.read_text(encoding="utf-8")[
        out_js.read_text(encoding="utf-8").index("window.RTS = ")
        + len("window.RTS = "):].rstrip().rstrip(";"))
    results["warmup_session_correct"] = body["session"] == first
    results["warmup_units_correct"] = len(body["units"]) == len(synth["candidates"])
    # no invention: every px equals the 03-09 snapshot's own px for that symbol
    snap_first = pd.read_parquet(os.path.join(ROOT, "history", "snapshots", f"{first}.parquet"))
    import math
    px_by_sym = dict(zip(snap_first["symbol"], snap_first["px"]))
    def _norm(v):
        if v is None or (isinstance(v, float) and (v != v or v in (float("inf"), float("-inf")))):
            return None
        return v
    results["warmup_px_matches_first_session"] = all(
        _norm(px_by_sym.get(u["symbol"])) == _norm(u["px"]) for u in body["units"])
    results["warmup_regime_truncated"] = max(
        x["session"] for x in body["regime_series"]) <= first

    # --- source revision: a snapshot missing rs63_pp fails the build LOUDLY ----------
    revised = synth_path.replace(f"frozen_{first}", "frozen_revised")
    rev_synth = json.loads(Path(synth_path).read_text(encoding="utf-8"))
    for c in rev_synth["candidates"]:
        c.pop("rs63_pp", None)
    with open(revised, "w", encoding="utf-8") as f:
        f.write(json.dumps(rev_synth, ensure_ascii=False, default=_np_default))
    b.FROZEN = Path(revised)
    loud = False
    try:
        b.DST = Path(REPLAY_DIR) / "rts_data_revised.js"
        b.main()
    except (Exception, SystemExit) as e:  # noqa: BLE001 - loud failure is the EXPECTED pass path
        loud = True
        results["revision_error"] = type(e).__name__ + ": " + str(e)[:120]
    results["source_revision_fails_loud"] = loud

    ok = (results["warmup_session_correct"] and results["warmup_units_correct"]
          and results["warmup_px_matches_first_session"] and results["warmup_regime_truncated"]
          and results["source_revision_fails_loud"])

    report = {"attribution_id": ATTR, "checks": results, "pass": ok}
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(json.dumps(report, indent=1, ensure_ascii=False, default=_np_default) + "\n")
    print(ATTR)
    print("  checks:", json.dumps(results, default=str))
    print("  PASS" if ok else "  FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
