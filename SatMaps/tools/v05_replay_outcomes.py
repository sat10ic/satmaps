# tools/v05_replay_outcomes.py - V05: replay outcomes via the v1 scorecard engine (ported
# by import, not rewritten - one implementation per computation).
#
# Runs build_theme_matrix.compute_outcome_scorecard over the frozen snapshot store (the same
# 129-session set design/data/replay_manifest.json covers) and emits
# design/data/replay_outcomes.json: the graded setup outcomes plus a per-symbol readiness
# summary (usable history per feature; insufficient history stays unavailable).
#
#   py tools/v05_replay_outcomes.py
import json
import os
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from build_theme_matrix import compute_outcome_scorecard, load_canonical_data  # noqa: E402

ATTR = "attr-satmaps-v05-replay-outcomes-20260920-108"
HISTORY = Path(ROOT) / "history"
SNAPSHOTS = HISTORY / "snapshots"
MANIFEST = Path(ROOT) / "design" / "data" / "replay_manifest.json"
PAYLOAD = Path(ROOT) / "design" / "prototype" / "rts_data.js"
OUT = Path(ROOT) / "design" / "data" / "replay_outcomes.json"


def main():
    import json
    import re

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    raw = PAYLOAD.read_text(encoding="utf-8")
    body = raw[raw.index("window.RTS = ") + len("window.RTS = "):].rstrip().rstrip(";")
    D = json.loads(body)

    # readiness per cohort symbol: usable history = min(hist_sessions, sessions covered)
    sessions = manifest["sessions"]
    dates, data_by_sym = load_canonical_data(253)
    readiness = []
    for u in D["units"]:
        sym = u["symbol"]
        hist = u.get("hist_sessions")
        canonical = len(data_by_sym.get(sym, {}).get("dates", []))
        usable = min(hist if hist is not None else 0, canonical)
        sufficient = usable >= 21
        readiness.append({
            "symbol": sym,
            "usable_history": usable,
            "sufficient": sufficient,
            "evidence": u.get("evidence"),
            "note": None if sufficient
                    else "insufficient history - stays unavailable, never imputed",
        })

    # the availability-time series comes from the v1 canonical bhavcopy loader (ported by
    # import - one implementation per computation)
    scorecard = compute_outcome_scorecard(HISTORY, data_by_sym)

    out = {
        "attribution_id": ATTR,
        "manifest_ref": "design/data/replay_manifest.json",
        "session_count": manifest["session_count"],
        "outcomes": scorecard,
        "readiness": readiness,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str) + "\n",
                   encoding="utf-8")

    insufficient = sum(1 for r in readiness if not r["sufficient"])
    print(ATTR)
    print(f"  sessions  : {manifest['session_count']}")
    print(f"  scorecard : insufficient={scorecard.get('insufficient')} "
          f"pending={scorecard.get('pending')} families={len(scorecard.get('families') or {})}")
    print(f"  readiness : {len(readiness)} cohort symbols, {insufficient} with insufficient history")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
