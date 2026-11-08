"""PIPELINE CHECK ONLY (round 3). Fire counts for the as-of native teacher setups over the last 250 window sessions, then one
fired setup through poly_be_teacher_2r exits with a state-conditioned report. 300-stock subset. Not a sprint, not a verdict.

Run from SatMaps:  python -c "import sys; sys.path.insert(0,'<SatMaps>'); from tools.testlab.polykit import smoke_r3; smoke_r3.main()"
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from . import asof_teachers, hygiene, panel, run, state

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "design" / "data" / "polykit" / "smoke_r3.json"
WIN = ("2023-11-01", "2025-10-31")
WARM_SINCE = "2022-08-01"
VERSION = "poly_be_teacher_2r"
SUBSET = 300
LABEL = "PIPELINE CHECK ONLY - one as-of teacher setup through a poly exit version; no controls; not a sprint"


def _t(msg, t0):
    print(f"[{time.time() - t0:7.1f}s] {msg}", flush=True)


def main() -> dict:
    t0 = time.time()
    P = panel.load_panel(upto=WIN[1], since=WARM_SINCE)
    states = state.load_cache()
    ctx = run.prepare(P, states, window=WIN)
    liq_ever = np.flatnonzero((ctx["liq"] & ctx["in_window"][:, None]).any(axis=0))
    cols = [int(j) for j in liq_ever[:SUBSET]]
    _t(f"panel and context ready; subset {len(cols)} stocks", t0)
    cls = asof_teachers.classify_setups()
    counts = asof_teachers.fire_counts(ctx, cols, last_n=250)
    _t(f"fire counts over last 250 sessions: {counts}", t0)
    fired = {k: v["fired"] for k, v in counts.items() if v["fired"] > 0}
    if not fired:
        out = dict(label=LABEL, classification=cls, fire_counts_250=counts, exit_report=None,
                   note="no as-of setup fired on the subset over 250 sessions; no exit report produced")
    else:
        sid = max(fired, key=lambda k: fired[k])
        rep = asof_teachers.exit_report(sid, VERSION, ctx, cols, pipeline_check=True)
        _t(f"exit report {sid} via {VERSION}: signals={rep['signals']} filled={rep['signals_with_fill']}", t0)
        out = dict(label=LABEL, classification=cls, fire_counts_250=counts, exit_report=rep, setup_id=sid, exit_version=VERSION)
    out["hygiene_prev_close"] = {k: v for k, v in hygiene.prev_close_check(P).items() if k != "jump_ratio_histogram"}
    out["survivorship"] = run.SURVIVORSHIP
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    _t(f"wrote {OUT}", t0)
    return out
