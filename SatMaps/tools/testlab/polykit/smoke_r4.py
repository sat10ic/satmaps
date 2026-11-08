"""PIPELINE CHECK ONLY (round 4). SAKATA_SHAKEOUT_RECLAIM (as-of native, the round-3 fire leader) through poly_default exits with
matched controls, 2023-11-01..2025-10-31, 300-stock subset. Not a sprint, not a verdict.

Run from SatMaps:  python -c "import sys; sys.path.insert(0,'<SatMaps>'); from tools.testlab.polykit import smoke_r4; smoke_r4.main()"
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from . import asof_teachers, exitfull, hygiene, panel, run, state

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "design" / "data" / "polykit" / "smoke_r4.json"
WIN = ("2023-11-01", "2025-10-31")
WARM_SINCE = "2022-08-01"
SETUP = "SAKATA_SHAKEOUT_RECLAIM"
VERSION = "poly_default"
SUBSET = 300
LABEL = "PIPELINE CHECK ONLY - one as-of teacher setup, poly_default exits, matched controls; not a verdict; not a sprint"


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
    pan = exitfull.Panel(P, reinit=exitfull.reinit_matrix(P))
    _t("panel indicators (EMA10/21, SMA50, Kalman, reinit) built", t0)
    rep = asof_teachers.exit_report(SETUP, VERSION, ctx, cols, pan=pan, pipeline_check=True)
    _t(f"exit report: signals={rep['signals']} filled={rep['signals_with_fill']} controls={rep['controls_filled']}", t0)
    out = dict(label=LABEL, setup_id=SETUP, exit_version=VERSION, window=list(WIN), subset_stocks=len(cols), exit_report=rep,
               hygiene_prev_close={k: v for k, v in hygiene.prev_close_check(P).items() if k != "jump_ratio_histogram"},
               survivorship=run.SURVIVORSHIP)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    for r in rep["report"]:
        print(f"ROW {r['setup']} | {r['exit_version']} | {r['state']} | n={r['n']} sess={r['sessions']} | netR={None if r['net_R_mean'] is None else round(r['net_R_mean'], 4)} "
              f"CI={[None if x is None else round(x, 3) for x in r['net_R_ci95']]} | ctrl={None if r['control_mean_R'] is None else round(r['control_mean_R'], 4)} "
              f"lift={None if r['lift_mean_R'] is None else round(r['lift_mean_R'], 4)} lift_CI={[None if x is None else round(x, 3) for x in (r['lift_ci95'] or [None, None])]} | {r['label']}", flush=True)
    _t(f"wrote {OUT}", t0)
    return out
