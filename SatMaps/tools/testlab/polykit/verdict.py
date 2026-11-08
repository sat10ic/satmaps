"""Verdict vocabulary. Historical (state-conditioned) and forward (lane paper) labels. PROVEN and REJECTED are never produced.

Historical:
  UNPROVEN (state-conditioned)  default: thin N, unknown CI, or a result that is neither clearly positive nor clearly negative
  PROMISING-IN-STATE            mean net R > 0, CI lower bound > 0 within its state, both halves > 0, and BH q across ALL trials <= 0.10
  WEAK-IN-STATE                 mean net R < 0 and CI upper bound < 0 within its state (adequate N)
Forward (primary once n >= 30 resolved paper trades per lane, read from the lane ledger):
  FORWARD-PENDING (n<30) | FORWARD-POSITIVE (CI lower > 0) | FORWARD-NEGATIVE (CI upper < 0) | FORWARD-INCONCLUSIVE
"""
from __future__ import annotations

import json
from pathlib import Path

from . import stats

ROOT = Path(__file__).resolve().parents[3]
LEDGER_PATH = ROOT / "design" / "data" / "decisions" / "lanes_ledger.jsonl"
HIST_LABELS = ("UNPROVEN (state-conditioned)", "PROMISING-IN-STATE", "WEAK-IN-STATE")
FORWARD_LABELS = ("FORWARD-PENDING (n<30)", "FORWARD-POSITIVE", "FORWARD-NEGATIVE", "FORWARD-INCONCLUSIVE")
FORBIDDEN = ("PROVEN", "REJECTED")
MIN_N = 30
MIN_SESSIONS = 15
FDR_Q = 0.10


def state_verdict(n, sessions, ci_lo, ci_hi, mean, half_means, q_fdr) -> dict:
    reasons = []
    if n is None or n < MIN_N:
        reasons.append(f"n_filled {n} < {MIN_N}")
    if sessions is None or sessions < MIN_SESSIONS:
        reasons.append(f"sessions {sessions} < {MIN_SESSIONS}")
    if ci_lo is None or ci_hi is None or mean is None:
        reasons.append("no CI or mean")
    if reasons:
        label = HIST_LABELS[0]
    elif mean > 0 and ci_lo > 0 and all(h is not None and h > 0 for h in half_means) and q_fdr is not None and q_fdr <= FDR_Q:
        label = HIST_LABELS[1]
    elif mean < 0 and ci_hi < 0:
        label = HIST_LABELS[2]
    else:
        label = HIST_LABELS[0]
        reasons.append("CI straddles zero or halves disagree or FDR not met")
    assert label in HIST_LABELS and label not in FORBIDDEN
    return dict(label=label, reasons=reasons, n=n, sessions=sessions, ci95=[ci_lo, ci_hi], mean=mean,
                halves=list(half_means), q_fdr_all_trials=q_fdr)


def _read_jsonl(path) -> list:
    p = Path(path)
    if not p.exists():
        return []
    with open(p, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def forward_score(lane: str, path=None) -> dict:
    """Forward paper verdict for one lane from the lane ledger: resolved rows (outcome.netR present) of that lane only."""
    src = Path(path or LEDGER_PATH)
    rows = _read_jsonl(src)
    res = [r for r in rows if r.get("lane") == lane and isinstance(r.get("outcome"), dict) and r["outcome"].get("netR") is not None]
    n = len(res)
    out = dict(lane=lane, n_resolved=n, min_n=MIN_N, source=str(src), mean_netR=None, ci95=None, sessions=0)
    if n < MIN_N:
        out.update(verdict=FORWARD_LABELS[0])
        return out
    x = [float(r["outcome"]["netR"]) for r in res]
    g = [str(r.get("session")) for r in res]
    out["sessions"] = len(set(g))
    ci = stats.cluster_boot(x, g)
    mean, lo, hi, p = ci
    out.update(mean_netR=mean, ci95=[lo, hi], p_two_sided=p)
    if lo is None:
        out.update(verdict=FORWARD_LABELS[3])
    elif lo > 0:
        out.update(verdict=FORWARD_LABELS[1])
    elif hi < 0:
        out.update(verdict=FORWARD_LABELS[2])
    else:
        out.update(verdict=FORWARD_LABELS[3])
    assert out["verdict"] in FORWARD_LABELS and out["verdict"] not in FORBIDDEN
    return out
