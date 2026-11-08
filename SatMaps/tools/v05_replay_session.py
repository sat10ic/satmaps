# tools/v05_replay_session.py - V05 clause 1 core: per-decision-time payload reproduction.
#
#   py tools/v05_replay_session.py 2026-09-11
#
# Synthesizes the frozen-session input for an EARLIER decision session S from
# history/snapshots/<S>.parquet (same 32-symbol cohort - membership was frozen at 2026-09-18;
# the availability-time join takes each symbol's FIELD VALUES as of S), then runs the builder
# with SESSION=S. Verifies: payload session == S, regime_series and replay truncated <= S,
# per-symbol px equal to the S snapshot (no future leakage).
#
# synth_frozen(target) is importable: the V05 warmup/revision fixtures reuse it.
import json
import os
import sys
from pathlib import Path

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

ATTR = "attr-satmaps-v05-session-replay-20260920-112"
FROZEN = Path(ROOT) / "design" / "archive" / "v00a_astra_light_2026-09-19" / "prototype" / "v00a_frozen_session.json"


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


def synth_frozen(target):
    """Synthesized frozen-session envelope for decision session `target`:
    same cohort, every candidate field from history/snapshots/<target>.parquet.
    Returns (synth, missing_symbols)."""
    frozen = json.loads(FROZEN.read_text(encoding="utf-8"))
    snap = pd.read_parquet(Path(ROOT) / "history" / "snapshots" / f"{target}.parquet")
    snap_by_sym = {row["symbol"]: row for row in snap.to_dict("records")}

    synth = json.loads(json.dumps(frozen))  # deep copy of the envelope
    synth["session"] = target
    synth["candidates"] = []
    missing = []
    for sym in [c["symbol"] for c in frozen["candidates"]]:
        row = snap_by_sym.get(sym)
        if row is None:
            missing.append(sym)
            continue
        cand = {}
        for k in frozen["candidates"][0].keys():
            if k == "replay":
                cand[k] = []  # replay rebuilds from sessions <= S inside the builder
                continue
            v = row.get(k)
            if v is not None and hasattr(v, "item") and getattr(v, "ndim", 0) == 0:
                v = v.item()  # numpy scalar -> python scalar
            if isinstance(v, list):
                v = [x.item() if hasattr(x, "item") and getattr(x, "ndim", 0) == 0 else x for x in v]
            cand[k] = None if (v is None or (isinstance(v, float) and v != v)) else v
        cand["symbol"] = sym
        cand["industry"] = row.get("industry")
        cand["sub_industry"] = row.get("sub_industry")
        synth["candidates"].append(cand)
    return synth, missing


def main():
    if len(sys.argv) < 2:
        print("usage: py tools/v05_replay_session.py <YYYY-MM-DD>")
        return 2
    target = sys.argv[1]
    snap_path = Path(ROOT) / "history" / "snapshots" / f"{target}.parquet"
    if not snap_path.exists():
        print(f"no snapshot for {target}")
        return 2

    synth, missing = synth_frozen(target)

    tmp = Path(ROOT) / "design" / "build" / "replay"
    tmp.mkdir(parents=True, exist_ok=True)
    synth_path = tmp / f"frozen_{target}.json"
    synth_path.write_text(json.dumps(synth, ensure_ascii=False, default=_np_default), encoding="utf-8")

    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import build_rts_data as b
    b.FROZEN = Path(synth_path)
    b.SESSION = target
    out_js = tmp / f"rts_data_{target}.js"
    b.DST = out_js
    b.main()

    body = json.loads(out_js.read_text(encoding="utf-8")[out_js.read_text(encoding="utf-8").index("window.RTS = ") + len("window.RTS = "):].rstrip().rstrip(";"))
    rs_max = max(x["session"] for x in body["regime_series"])
    checks = {
        "payload_session_is_target": body["session"] == target,
        "regime_series_truncated": rs_max <= target,
        "units": len(body["units"]),
        "unit_sessions_match": all(
            (not u.get("replay")) or (max(r["session"] for r in u["replay"]) <= target)
            for u in body["units"]),
        "missing_from_snap": missing,
    }

    # future-leak spot check: px of every replayed unit at S equals the S snapshot
    snap = pd.read_parquet(snap_path)
    snap_by_sym = {row["symbol"]: row for row in snap.to_dict("records")}
    leak = []
    for u in body["units"]:
        row = snap_by_sym.get(u["symbol"])
        if row is not None and u["px"] != row["px"]:
            leak.append(u["symbol"])
    checks["px_matches_S_snapshot"] = not leak

    print(ATTR)
    print(json.dumps(checks, indent=1))
    ok = (checks["payload_session_is_target"] and checks["regime_series_truncated"]
          and checks["px_matches_S_snapshot"])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
