"""As-of teacher signals, fire counts, and fired signals through an exit version with MATCHED CONTROLS (round 4).

Classification (import-only read of web/tools/teachers):
  TagWrap / ArchWrap   reads a NIGHTLY builder output (setups.json tags, archetypes.json candidates). Not as-of as built.
  native Setup         detect() reads only the stock context (bars, delivery from DELIV_QTY / TTL_TRD_QNTY). As-of by construction.

Exit report (round 4): events = signal_events of the setup in its intended states; each event exits with the version's leg for its
router state (exitfull.outcomes). Matched controls: for each event, K random stocks on the SAME session, with the SAME router
state, the SAME liquidity tier, NOT firing this setup that session, the same stop distance in ADR units, and the same exit version.
Lift = event net R minus the mean of its filled controls.
"""
from __future__ import annotations

import numpy as np

from . import design as D
from . import exitfull, exits, run, stats, teachers, trials, verdict
from .design import Spec

K_CTRL = 10
CTRL_SEED_OFFSET = 7


def classify_setups() -> list:
    from teachers.base import ArchWrap, TagWrap  # noqa: WPS433  (import-only)
    rows = []
    for sid, s in sorted(teachers._teacher_setups().items()):
        if isinstance(s, TagWrap):
            rows.append(dict(setup_id=sid, teacher=s.teacher, kind="TagWrap", asof=False,
                             reason=f"reads nightly setups.json tag {getattr(s, 'tag', '?')!r}; the builder is not re-run per session"))
        elif isinstance(s, ArchWrap):
            rows.append(dict(setup_id=sid, teacher=s.teacher, kind="ArchWrap", asof=False,
                             reason=f"reads nightly archetypes.json candidates for {getattr(s, 'archetype', '?')!r}; not replayed per session"))
        else:
            needs = tuple(getattr(s, "needs", ()) or ())
            bad = [n for n in needs if n != "deliv"]
            if bad:
                rows.append(dict(setup_id=sid, teacher=s.teacher, kind="native", asof=False, reason=f"needs {bad} (not built)"))
            else:
                rows.append(dict(setup_id=sid, teacher=s.teacher, kind="native", asof=True, reason="bar-derived (delivery from DELIV_QTY)"))
    return rows


def window_subset(ctx: dict, last_n: int) -> dict:
    keep = np.flatnonzero(ctx["in_window"])
    mask = np.zeros(len(ctx["dates"]), dtype=bool)
    mask[keep[-last_n:]] = True
    return dict(ctx, in_window=mask)


def fire_counts(ctx: dict, cols, last_n: int = 250) -> dict:
    sub = window_subset(ctx, last_n)
    out = {}
    for row in classify_setups():
        if not row["asof"]:
            continue
        setup = teachers.get_setup(row["setup_id"])
        ok, ref, stop, adr, diag = teachers.teacher_signals(setup, sub, cols)
        out[row["setup_id"]] = dict(fired=int(ok.sum()), detect_calls=diag["detect_calls"], detect_errors=diag["detect_errors"],
                                    error_sample=diag["error_sample"], sessions=last_n)
    return out


def matched_controls(ctx: dict, fire_mask: np.ndarray, ev: dict, adr_all: np.ndarray, rng, k: int = K_CTRL) -> dict:
    """Same date, same tier, not firing that date, random. Stop distance in ADR units copied from the event."""
    P = ctx["P"]
    T, N = P["c"].shape
    H = 20
    d_adr = ev["d_adr"]
    t_out, j_out, ref_out, stop_out, adr_out, tier_out, ev_out = [], [], [], [], [], [], []
    for e in range(len(ev["t"])):
        t = int(ev["t"][e])
        if t + H > T - 1 or not ctx["in_window"][t]:
            continue
        cand = (ctx["liq"][t] & (ctx["tier"][t] == ev["tier"][e]) & ~fire_mask[t] & np.isfinite(P["c"][t])
                & np.isfinite(adr_all[t]) & (adr_all[t] > 0))
        idx = np.flatnonzero(cand)
        if idx.size == 0:
            continue
        pick = rng.choice(idx, size=min(k, idx.size), replace=False)
        for j in pick:
            ref_c = float(P["c"][t, j])
            adr_c = float(adr_all[t, j])
            t_out.append(t)
            j_out.append(int(j))
            ref_out.append(ref_c)
            stop_out.append(ref_c - float(d_adr[e]) * adr_c)
            adr_out.append(adr_c)
            tier_out.append(int(ctx["tier"][t, j]))
            ev_out.append(e)
    a = lambda x, dt=float: np.asarray(x, dtype=dt)  # noqa: E731
    return dict(t=a(t_out, np.int64), j=a(j_out, np.int64), ref=a(ref_out), stop=a(stop_out), adr=a(adr_out),
                tier=a(tier_out, np.int8), ev=a(ev_out, np.int64))


def exit_report(setup_id: str, version_id: str, ctx: dict, cols, *, seed: int = 20261101, pan=None, trials_path=None,
                pipeline_check: bool = True, k_ctrl: int = K_CTRL) -> dict:
    setup = teachers.get_setup(setup_id)
    ok, ref, stop, adr, diag = teachers.teacher_signals(setup, ctx, cols)
    routers = tuple(setup.intended_states)
    phases = tuple(setup.intended_phases) if setup.intended_phases else D.PHASES
    spec = Spec(name=f"EXIT_{setup_id}_{version_id}", setup=setup_id, teacher=setup.teacher,
                intended_states=tuple((r, p) for r in routers for p in phases), entry_mode="E2", exit=("HOLD", 20), stop="SWEEP_LOW_4",
                be_R=(), tp_R=None, anchor="SIGNAL_DAY", joint=(), mechanism=None)
    D.SETUPS[setup_id] = lambda _P: (ok, ref, stop, adr)
    ev = run.signal_events(spec, ctx, (ok, ref, stop, adr))
    P = ctx["P"]
    if pan is None:
        pan = exitfull.Panel(P, reinit=exitfull.reinit_matrix(P))
    cb_tab, cs_tab = run.cost_tables()
    router_at = lambda tt: np.array([ctx["router"][x] for x in tt], dtype=object)  # noqa: E731
    evo = exitfull.outcomes(version_id, pan, ev["t"], ev["j"], ev["stop"], ev["adr"], ev["tier"], router_at(ev["t"]), cb_tab, cs_tab)
    rng = np.random.default_rng(seed + CTRL_SEED_OFFSET)
    adr_all = ops_roll(P)
    ev_d = dict(ev, d_adr=(ev["ref"] - ev["stop"]) / ev["adr"])
    ctl = matched_controls(ctx, ok, ev_d, adr_all, rng, k=k_ctrl)
    cto = exitfull.outcomes(version_id, pan, ctl["t"], ctl["j"], ctl["stop"], ctl["adr"], ctl["tier"], router_at(ctl["t"]), cb_tab, cs_tab) \
        if ctl["t"].size else dict(netR=np.zeros(0), kind=np.zeros(0, np.int8), day=np.zeros(0, np.int16))
    ctl_sum = np.zeros(ev["t"].size)
    ctl_n = np.zeros(ev["t"].size)
    cf = np.isfinite(cto["netR"])
    np.add.at(ctl_sum, ctl["ev"][cf], cto["netR"][cf])
    np.add.at(ctl_n, ctl["ev"][cf], 1.0)
    ctl_mean = np.where(ctl_n > 0, ctl_sum / np.maximum(ctl_n, 1), np.nan)
    lift = np.where(np.isfinite(evo["netR"]) & (ctl_n >= 3), evo["netR"] - ctl_mean, np.nan)
    good = np.isfinite(evo["netR"])
    rows = []
    rt = router_at(ev["t"])
    groups = [("ALL", good), ("CHOPPY", good & (rt == "CHOPPY")), ("EXPANDING", good & (rt == "EXPANDING"))]
    p_all = None
    for label, m in groups:
        x = evo["netR"][m]
        dts, stk = ev["t"][m], ev["j"][m]
        two = stats.two_way(x, dts, stk, seed=seed) if x.size else None
        lf = lift[m]
        lm = np.isfinite(lf)
        l2 = stats.two_way(lf[lm], dts[lm], stk[lm], seed=seed + 3) if lm.any() else None
        if label == "ALL":
            p_all = l2[3] if l2 else None
        sessions = int(np.unique(dts).size) if x.size else 0
        if x.size:
            srt = np.argsort(dts, kind="stable")
            neff = stats.n_eff((x[srt] > 0).astype(float))
            split = int(np.median(dts))
            halves = [float(x[dts <= split].mean()) if (dts <= split).any() else None, float(x[dts > split].mean()) if (dts > split).any() else None]
        else:
            neff, halves = None, [None, None]
        lo, hi = (two[1], two[2]) if two and two[1] is not None else (None, None)
        verd = verdict.state_verdict(n=int(x.size), sessions=sessions, ci_lo=lo, ci_hi=hi, mean=float(x.mean()) if x.size else None,
                                     half_means=halves, q_fdr=None)
        rows.append(dict(setup=setup_id, exit_version=version_id, state=label, n=int(x.size), sessions=sessions,
                         net_R_mean=float(x.mean()) if x.size else None, net_R_ci95=[lo, hi],
                         win_rate=float((x > 0).mean()) if x.size else None, n_eff=neff, halves=halves,
                         control_mean_R=float(np.nanmean(ctl_mean[m])) if np.isfinite(ctl_mean[m]).any() else None,
                         lift_n=int(lm.sum()),
                         lift_mean_R=float(lf[lm].mean()) if lm.any() else None,
                         lift_ci95=[l2[1], l2[2]] if l2 and l2[1] is not None else None,
                         lift_p_two_sided=l2[3] if l2 else None,
                         label=verd["label"], reasons=verd["reasons"]))
    rec = trials.append_trial(dict(spec=f"EXIT_{setup_id}_{version_id}", spec_sha256=spec.sha(), n_filled=rows[0]["n"],
                                   netR_mean=rows[0]["net_R_mean"], netR_ci95=rows[0]["net_R_ci95"],
                                   p_two_sided=p_all, seed=seed, pipeline_check=pipeline_check, window=None,
                                   note="p is the lift (event minus matched controls) two-sided bootstrap"), trials_path)
    return dict(setup_id=setup_id, exit_version=version_id, signals=int(ev["t"].size), signals_with_fill=int(good.sum()),
                controls_drawn=int(ctl["t"].size), controls_filled=int(cf.sum()), report=rows, detect_diag=diag,
                trial_id=rec["trial_id"], pipeline_check=pipeline_check,
                exit_kinds={int(k): int((evo["kind"][good] == k).sum()) for k in np.unique(evo["kind"][good])} if good.any() else {})


def ops_roll(P) -> np.ndarray:
    from . import ops  # noqa: WPS433
    return ops.roll_mean(P["h"] - P["l"], 20, 15)
