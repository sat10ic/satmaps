"""PE_TESTKIT round 5: extend the cached market-state history as-of through 2026-10-30.

One causal pass (state.compute_states -> market_state.compute_series(upto=last)). Every session's row uses sessions <= that session.
The previous cache ended 2025-10-31; the overlap is compared with the new pass and every disagreement is written to the report.
Output: design/data/polykit/states_cache.json (extended) and design/data/polykit/states_extend_r5.json (overlap audit).
The pre-extension cache is kept beside it as states_cache_pre_r5.json.
"""
from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

from . import panel, state

ROOT = Path(__file__).resolve().parents[3]
OUT_AUDIT = ROOT / "design" / "data" / "polykit" / "states_extend_r5.json"
PRE_CACHE = ROOT / "design" / "data" / "polykit" / "states_cache_pre_r5.json"
SINCE = "2022-08-01"
CHUNK = 400
CANDIDATE = ROOT / "design" / "data" / "polykit" / "states_cache_candidate_r5.json"
UPTO = "2026-10-30"


def extend(upto: str = UPTO, since: str = SINCE) -> dict:
    t0 = time.time()
    old = state.load_cache() if state.CACHE_PATH.exists() else {}
    if old and not PRE_CACHE.exists():
        shutil.copyfile(state.CACHE_PATH, PRE_CACHE)
    P = panel.load_panel(upto=upto, since=since)
    sessions = list(P["dates"])
    # market_state loads only the last LOAD_SESSIONS (700) frames up to its `last`, so one pass ending 2026-10-30 leaves the early
    # history without frames (the first attempt gave UNKNOWN for 617 sessions). Chunks of CHUNK sessions: each chunk's pass ends at
    # its own last session, so every session in the chunk has at least 700 - CHUNK sessions of frame history behind it.
    new = {}
    for a in range(0, len(sessions), CHUNK):
        part = sessions[a:a + CHUNK]
        new.update(state.compute_states(part))
        print(f"chunk {part[0]}..{part[-1]} done", flush=True)
    overlap = [s for s in old if s in new]
    disagree = [dict(session=s, old=(old[s]["router"], old[s]["phase"]), new=(new[s]["router"], new[s]["phase"]))
                for s in overlap if (old[s]["router"], old[s]["phase"]) != (new[s]["router"], new[s]["phase"])]
    dsf_disagree = sum(1 for s in overlap if old[s].get("days_since_flush") != new[s].get("days_since_flush"))
    if not disagree and len(new) >= len(old):
        state.save_cache(new)            # only a pass that reproduces the old overlap exactly replaces the live cache
        saved = str(state.CACHE_PATH)
    else:
        state.save_cache(new, CANDIDATE)  # kept beside the live cache; the live cache is NOT replaced
        saved = str(CANDIDATE)
    counts = {}
    for s in sessions:
        k = (new[s]["router"], new[s]["phase"])
        counts[str(k)] = counts.get(str(k), 0) + 1
    audit = dict(
        schema="polykit-states-extend-r5-1", upto=upto, since=since, sessions=len(sessions),
        first=sessions[0], last=sessions[-1], overlap_sessions=len(overlap),
        router_phase_disagreements=len(disagree), days_since_flush_disagreements=dsf_disagree,
        disagreement_sample=disagree[:20], state_counts=counts,
        note="New pass recomputes every session from one causal pass (compute_series upto=last). Overlap disagreements are reported, not hidden.",
        seconds=round(time.time() - t0, 1), saved_to=saved,
    )
    OUT_AUDIT.write_text(json.dumps(audit, indent=1, ensure_ascii=False), encoding="utf-8")
    return audit


if __name__ == "__main__":
    a = extend()
    print(json.dumps({k: v for k, v in a.items() if k != "disagreement_sample"}, indent=1))
