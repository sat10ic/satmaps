"""PE_TESTKIT round 5: run S1-S5 over the 28 native as-of teacher setups, log every trial, write the report and forward candidates.

Run ONLY after the orchestrator's go-signal. Steps:
  1. build_ctx (panel 2022-08-01..2026-10-30 with warm-up, extended market-state cache, window 2023-11-01..2026-10-30) -> pickle
  2. per setup, in a worker pool: signals (ungated, cached), candidate aux, every per-setup configuration (BASELINE + S1-S4 variants)
  3. S5 pooled equity simulation on the BASELINE filled trades (survival OFF vs ON)
  4. trials: one ledger record per reported row (sequential append; BH-FDR across the whole ledger)
  5. verdicts, forward candidates, report markdown, count sanity checks
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import multiprocessing as mp
import time
from pathlib import Path

import numpy as np

from . import sprints, sprintcore as S, survival, trials, verdict

ROOT = Path(__file__).resolve().parents[3]
REPORT = ROOT / "design" / "research" / "PE_SPRINTS_S1_S5_2026-11-01.md"
CANDIDATES = ROOT / "design" / "data" / "pe_forward_candidates.json"
SUMMARY_JSON = ROOT / "design" / "data" / "polykit" / "r5_sprints_summary.json"
WORKERS = 3

_CTX = None
_PAN = None


def _init_worker():
    global _CTX, _PAN
    from . import exitfull  # noqa: WPS433
    _CTX = S.load_ctx()
    _PAN = exitfull.Panel(_CTX["P"], reinit=exitfull.reinit_matrix(_CTX["P"]))


def _job(args):
    setup_id, configs = args
    return S.run_setup(setup_id, configs, ctx=_CTX, pan=_PAN)


def per_setup_configs() -> list:
    """Every configuration evaluated per setup: BASELINE and all single-variable variants except the pooled S5 arm."""
    return [c for c in sprints.all_configs() if c["survival_sizing"] == "OFF"]


def run_all(setups: list, workers: int = WORKERS) -> list:
    configs = per_setup_configs()
    jobs = [(s, configs) for s in setups]
    t0 = time.time()
    if workers <= 1:
        global _CTX, _PAN
        _init_worker()
        out = [_job(j) for j in jobs]
    else:
        with mp.get_context("spawn").Pool(workers, initializer=_init_worker) as pool:
            out = pool.map(_job, jobs, chunksize=1)
    print(f"all setups done in {time.time() - t0:.0f}s", flush=True)
    return out


def load_summaries(setups: list) -> dict:
    out = {}
    for s in setups:
        out[s] = json.loads((S.SUM_DIR / f"{s}.json").read_text(encoding="utf-8"))
        if out[s].get('source_fingerprint') != S.signal_source_fingerprint():
            raise RuntimeError(f'stale or unattributed summary for {s}; rebuild the setup')
    return out


# ------------------------------------------------------------------ trials and verdicts
def log_trials(summ: dict) -> dict:
    """Appends one ledger record per reported row, in fixed order. Refuses to double-log: the ledger is append-only."""
    existing = trials.read_trials()
    if any(str(r.get("spec", "")).startswith("R5|") for r in existing):
        raise RuntimeError("round-5 trials are already in the ledger; re-running would double-count them (append-only)")
    ids = {}
    for s in sorted(summ):
        for c in summ[s]["configs"]:
            for row in c["rows"]:
                spec = f"R5|{s}|{c['cfg_name']}|{row['group']}"
                rec = trials.append_trial(dict(
                    spec=spec, spec_sha256=hashlib.sha256(spec.encode("utf-8")).hexdigest(), n_filled=row["n_lift"],
                    netR_mean=row["lift_mean"], netR_ci95=row["lift_ci95"], p_two_sided=row["lift_p"], seed=S.SEED,
                    pipeline_check=False, window=list(S.WIN), note="lift vs matched controls (headline); PE_SPRINTS_S1_S5"))
                ids[(s, c["cfg_name"], row["group"])] = rec["trial_id"]
    qs = trials.bh_q_all()
    return dict(ids=ids, qs=qs, ledger_size=len(trials.read_trials()))


def finalize_rows(summ: dict, lg: dict) -> None:
    for s, d in summ.items():
        for c in d["configs"]:
            for row in c["rows"]:
                tid = lg["ids"][(s, c["cfg_name"], row["group"])]
                row["trial_id"] = tid
                row["q_fdr"] = lg["qs"].get(tid)
                ci = row["lift_ci95"] or [None, None]
                row["verdict"] = verdict.state_verdict(n=row["n_lift"], sessions=row["sessions"], ci_lo=ci[0], ci_hi=ci[1],
                                                       mean=row["lift_mean"], half_means=row["halves_lift"],
                                                       q_fdr=row["q_fdr"])["label"]


# ------------------------------------------------------------------ S5: pooled equity simulation on the BASELINE trades
def week_index(dates) -> np.ndarray:
    keys = {}
    out = np.zeros(len(dates), dtype=int)
    for i, d in enumerate(dates):
        y, w, _ = dt.date.fromisoformat(str(d)[:10]).isocalendar()
        out[i] = keys.setdefault((y, w), len(keys))
    return out


def pooled_trades(setups: list, ctx: dict) -> list:
    trades, seen = [], set()
    order = 0
    for s in setups:
        z = np.load(S.EV_DIR / f"{s}__BASELINE.npz", allow_pickle=True) if (S.EV_DIR / f"{s}__BASELINE.npz").exists() else None
        if z is None:
            continue
        if 'source_fingerprint' not in z or str(z['source_fingerprint']) != S.signal_source_fingerprint():
            z.close()
            raise RuntimeError(f'stale or unattributed event cache for {s}; rebuild the setup')
        ok = np.isfinite(z["netR"]) & (z["day"] > 0)
        for t, j, r, d in zip(z["t"][ok], z["j"][ok], z["netR"][ok], z["day"][ok]):
            key = (int(t), int(j))
            if key in seen:
                continue
            seen.add(key)
            trades.append(dict(entry=int(t) + 1, exit=int(t) + int(d), netR=float(r), order=order, stock=int(j), setup=s))
            order += 1
        z.close()
    return trades


def s5(setups: list, ctx: dict) -> dict:
    trades = pooled_trades(setups, ctx)
    wk = week_index(ctx["dates"])
    prof = survival.profile_ultra()
    off = survival.simulate(trades, False, wk, prof)
    on = survival.simulate(trades, True, wk, prof)
    nets = np.array([t["netR"] for t in trades])
    return dict(profile=prof, trades_pooled=len(trades), off=off, on=on,
                ruin_proxy_off=survival.ruin_proxy(nets, False), ruin_proxy_on=survival.ruin_proxy(nets, True),
                note="Halving-only sensitivity, not the full survival layer: RC, historical positions/theme, ADV, turnover, gap and other rules are unavailable. Ruin proxy resamples pooled candidates rather than capacity-filtered trades.")


# ------------------------------------------------------------------ forward candidates
def forward_candidates(summ: dict) -> list:
    out = []
    created = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    for s in sorted(summ):
        for c in summ[s]["configs"]:
            for row in c["rows"]:
                if row.get("verdict") != verdict.HIST_LABELS[1]:
                    continue
                g = row["group"]
                if g == "ALL":
                    continue
                state, phase = (g.split("/") + [None])[:2] if "/" in g else (g, None)
                out.append(dict(setup_id=s, state=state, phase=phase, exit_version=c["cfg"]["exit_version"], sprint=c["sprint"],
                                cfg=c["cfg_name"], evidence=dict(n_lift=row["n_lift"], lift_mean=row["lift_mean"], lift_ci95=row["lift_ci95"],
                                                                 q_fdr=row["q_fdr"], halves_lift=row["halves_lift"]),
                                created=created))
    CANDIDATES.parent.mkdir(parents=True, exist_ok=True)
    CANDIDATES.write_text(json.dumps(dict(schema="pe-forward-candidates-1", note="PROMISING-IN-STATE triples for forward paper; "
                                          "no lanes/decisions code edited", candidates=out), indent=1, ensure_ascii=False), encoding="utf-8")
    return out


def main(setups: list | None = None, workers: int = WORKERS) -> dict:
    from .asof_teachers import classify_setups  # noqa: WPS433
    names = [r["setup_id"] for r in classify_setups() if r["asof"]]
    setups = setups or names
    if not S.PANEL_PKL.exists():
        S.build_ctx(save=True)
    summ_list = run_all(setups, workers)
    summ = load_summaries(setups)
    lg = log_trials(summ)
    finalize_rows(summ, lg)
    cands = forward_candidates(summ)
    ctx = S.load_ctx()
    s5r = s5(setups, ctx)
    SUMMARY_JSON.write_text(json.dumps(dict(summaries=summ, s5=s5r, ledger_size=lg["ledger_size"]), indent=1, default=str), encoding="utf-8")
    return dict(n_setups=len(setups), candidates=len(cands), s5=s5r, ledger_size=lg["ledger_size"], n_runs=len(summ_list))


if __name__ == "__main__":
    print(json.dumps(main(), indent=1, default=str))
