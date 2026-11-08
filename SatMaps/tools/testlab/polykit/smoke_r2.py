"""PIPELINE CHECK ONLY (round 2). One teacher setup run through PE_TESTKIT inside its intended states, 2023-11-01..2025-10-31.

Subset: the first 300 stocks (by symbol order) that are liquid on at least one window session. The subset is a smoke
convenience, not a sample design. Not a sprint, not a verdict. Run from the SatMaps root:
    python -c "import sys; sys.path.insert(0,'<SatMaps>'); from tools.testlab.polykit import smoke_r2; smoke_r2.main()"
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from . import hygiene, panel, run, state, teachers

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "design" / "data" / "polykit" / "smoke_teacher_r2.json"
WIN = ("2023-11-01", "2025-10-31")
WARM_SINCE = "2022-08-01"
LABEL = "PIPELINE CHECK ONLY - one teacher setup, 300-stock subset; not a verdict and not a sprint"
SUBSET = 300


def _t(msg, t0):
    print(f"[{time.time() - t0:7.1f}s] {msg}", flush=True)


def pick_setup() -> str:
    reg = teachers._teacher_setups()
    for sid in sorted(reg):
        s = reg[sid]
        if s.disabled_reason is None and s.intended_states:
            return sid
    raise RuntimeError("no enabled teacher setup in the registry")


def main() -> dict:
    t0 = time.time()
    P = panel.load_panel(upto=WIN[1], since=WARM_SINCE)
    _t(f"panel {len(P['dates'])} x {len(P['syms'])}", t0)
    states = state.load_cache()
    if P["dates"][-1] not in states:
        raise RuntimeError("states cache lacks the panel's last session; rebuild it first")
    from .run import prepare
    ctx = prepare(P, states, etf=None, window=WIN)
    liq_ever = np.flatnonzero((ctx["liq"] & ctx["in_window"][:, None]).any(axis=0))
    cols = [int(j) for j in liq_ever[:SUBSET]]
    sid = pick_setup()
    _t(f"setup {sid}; subset {len(cols)} stocks", t0)
    res = teachers.run_teacher_setup(sid, ctx, cols=cols, pipeline_check=True)
    res.pop("_daily_returns", None)
    _t(f"result: filled={res['n_filled']} netR={res['netR_mean']} label={res['verdict']['label']} diag={res['extra']['teacher_diag']}", t0)
    hyg = dict(prev_close=hygiene.prev_close_check(P), delisted=hygiene.delisted_report(P),
               known_bonus_case=hygiene.known_bonus_case())
    out = dict(label=LABEL, setup_id=sid, window=list(WIN), subset_stocks=len(cols), result=res, hygiene=hyg,
               survivorship=run.SURVIVORSHIP)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    _t(f"wrote {OUT}", t0)
    return out
