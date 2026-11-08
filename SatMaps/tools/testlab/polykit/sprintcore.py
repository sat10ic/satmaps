"""PE_TESTKIT round 5: one teacher setup x one sprint configuration -> per-event outcomes with matched controls.

Pipeline per setup (run_setup):
  1. signals  : teachers.teacher_signals_ext(gated=False): detect in EVERY router x phase state (cached as npz). The gate (S3) is
                applied afterwards, so gated and ungated runs share one set of detect calls.
  2. candidate filters (as-of, on the signal day t and the entry-day open t+1 only):
                S2 reward floor  : (nearest prior supply - entry) / (entry - stop) >= floor   (no supply found = passes, counted)
                S2 pivot         : (entry - pivot) / pivot <= pivot_max_pct                   (pivot = trigger, or signal close)
                S4 footprint     : footprint.footprint_at class on t in FOOTPRINT_PRESENCE     (bars <= t)
                S4 IPO taxonomy  : stocks listed inside the panel and <= IPO_AGE_SESSIONS old on t: veto base depth > 40%
  3. events   : run.signal_events (liquidity, ADR band, horizon, 5-session cooldown); gate = spec.intended_states
  4. outcomes : exitfull.outcomes with the trigger fillability audit (exitfull.entry_fill) for the chosen exit version
  5. controls : asof_teachers.matched_controls (same date, same liquidity tier, not firing this setup that session, same
                ADR stop distance, same exit version); controls enter at the open (no trigger)
  6. lift     : event net R minus the mean of its filled controls (>= 3 controls)
Trials are NOT appended here (worker processes); the main process appends them sequentially to the hash-chained ledger.
"""
from __future__ import annotations

import json
import hashlib
import pickle
import time
from pathlib import Path

import numpy as np

from . import asof_teachers as AT
from . import design as D
from . import exitfull, joints, run, sprints, stats, teachers, verdict
from .design import Spec

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "design" / "data" / "polykit"
SIG_DIR = DATA / "r5_signals"
EV_DIR = DATA / "r5_events"
SUM_DIR = DATA / "r5_summary"
PANEL_PKL = DATA / "_cache" / "r5_ctx.pkl"
END = "2026-10-30"
WARM = "2022-08-01"
WIN = ("2023-11-01", "2026-10-30")
LOCKED_FROM, LOCKED_TO = "2025-11-01", "2026-10-27"       # LOCKED_YEAR_LOG: spent, reported only as recent (not a holdout)
RECENT_FROM = "2025-11-01"
ALL_CELLS = tuple((r, p) for r in D.ROUTERS for p in D.PHASES)
MIN_PHASE_N = 30
SEED = 20261101


def _t(msg, t0):
    print(f"[{time.time() - t0:8.1f}s] {msg}", flush=True)


# ------------------------------------------------------------------ context
def build_ctx(save: bool = True):
    from . import panel, state  # noqa: WPS433
    P = panel.load_panel(upto=END, since=WARM)
    states = state.load_cache()
    ctx = run.prepare(P, states, window=WIN)
    if save:
        PANEL_PKL.parent.mkdir(parents=True, exist_ok=True)
        with open(PANEL_PKL, "wb") as fh:
            pickle.dump(ctx, fh, protocol=pickle.HIGHEST_PROTOCOL)
    return ctx


def load_ctx():
    with open(PANEL_PKL, "rb") as fh:
        return pickle.load(fh)


# ------------------------------------------------------------------ 1. signals (ungated, cached)
def signal_source_fingerprint() -> str:
    """Hash detector sources so pre-change or unattributed signal caches cannot be reused."""
    sources = (sorted((ROOT / 'web' / 'tools' / 'teachers').glob('*.py'))
               + sorted((ROOT / 'web' / 'tools').glob('*.py'))
               + sorted(Path(__file__).parent.glob('*.py')))
    digest = hashlib.sha256()
    for path in sources:
        digest.update(str(path.relative_to(ROOT)).encode('utf-8'))
        digest.update(path.read_bytes())
    return digest.hexdigest()


def signals(setup_id: str, ctx: dict, *, force: bool = False) -> dict:
    path = SIG_DIR / f"{setup_id}.npz"
    fingerprint = signal_source_fingerprint()
    if path.exists() and not force:
        with np.load(path, allow_pickle=True) as z:
            if 'source_fingerprint' not in z or str(z['source_fingerprint']) != fingerprint:
                raise RuntimeError(f'stale or unattributed signal cache: {path}; rebuild explicitly with force=True')
            return {k: z[k] for k in ("ok", "ref", "stop", "adr", "trig")} | {"diag": json.loads(str(z["diag"]))}
    setup = teachers.get_setup(setup_id)
    cols = list(range(ctx["P"]["c"].shape[1]))
    ok, ref, stop, adr, trig, diag = teachers.teacher_signals_ext(setup, ctx, cols, gated=False)
    SIG_DIR.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, ok=ok, ref=ref, stop=stop, adr=adr, trig=trig, diag=np.array(json.dumps(diag)),
                        source_fingerprint=np.array(fingerprint))
    return dict(ok=ok, ref=ref, stop=stop, adr=adr, trig=trig, diag=diag)


# ------------------------------------------------------------------ 2. candidate-level as-of aux
def candidate_aux(sig: dict, ctx: dict, pan, need_fp: bool, need_ipo: bool) -> dict:
    if need_ipo:
        raise RuntimeError('S4 IPO taxonomy unavailable: panel has no authoritative IPO kind or verified listing date; first observed bar is not a verified listing')
    P = ctx["P"]
    T, N = P["c"].shape
    ok, ref, stop, trig = sig["ok"], sig["ref"], sig["stop"], sig["trig"]
    O1 = np.full((T, N), np.nan)
    O1[:-1] = P["o"][1:]
    with np.errstate(invalid="ignore"):
        entry_est = np.where(trig, np.maximum(O1, ref), O1)
        pivot = np.where(trig, ref, P["c"])
    supply = np.full((T, N), np.nan)
    cand = np.argwhere(ok & np.isfinite(entry_est))
    A = exitfull._mods()[0]
    for t, j in cand:
        b = pan.bars_of(int(j))
        sup = A.first_supply(b.h, int(t), float(entry_est[t, j]))
        supply[t, j] = np.nan if sup is None else float(sup)
    fp_ok = np.zeros((T, N), dtype=bool)
    if need_fp:
        for t, j in cand:
            fp_ok[t, j] = joints.footprint_class(P, int(j), int(t)) in sprints.FOOTPRINT_PRESENCE
    ipo_veto = np.zeros((T, N), dtype=bool)
    if need_ipo:
        first = ctx["listing"]
        for t, j in cand:
            f = int(first[j])
            if f < 0 or t - f > sprints.IPO_AGE_SESSIONS or t - f < 1:
                continue
            ipo_veto[t, j] = _ipo_depth(P, j, f, int(t)) > sprints.IPO_DEPTH_VETO_PCT
    return dict(entry_est=entry_est, pivot=pivot, supply=supply, fp_ok=fp_ok, ipo_veto=ipo_veto,
                n_cand=int(cand.shape[0]))


def _ipo_depth(P, j: int, f: int, t: int) -> float:
    """Base depth in percent as build_ipo.classify_ipo_base defines it: highest high before today since listing, lowest low after it."""
    h = P["h"][f:t + 1, j]
    l = P["l"][f:t + 1, j]
    if h.size < 2 or not np.isfinite(h).all() or not np.isfinite(l).all():
        return 0.0
    k = int(np.argmax(h[:-1]))
    top = float(h[k])
    low = float(np.min(l[k:]))
    return (top - low) / top * 100.0 if top > 0 else 0.0


# ------------------------------------------------------------------ 3. configuration masks
def config_ok(cfg: dict, sig: dict, aux: dict, P: dict) -> np.ndarray:
    m = sig["ok"].copy()
    stop, ref = sig["stop"], sig["ref"]
    if cfg["reward_floor_R"] is not None:
        with np.errstate(invalid="ignore", divide="ignore"):
            risk = aux["entry_est"] - stop
            rr = (aux["supply"] - aux["entry_est"]) / risk
        keep = ~np.isfinite(aux["supply"]) | (rr >= float(cfg["reward_floor_R"]))
        m &= keep
    if cfg["pivot_max_pct"] is not None:
        with np.errstate(invalid="ignore", divide="ignore"):
            dist = (aux["entry_est"] - aux["pivot"]) / aux["pivot"] * 100.0
        m &= np.isfinite(dist) & (dist <= float(cfg["pivot_max_pct"]) + 1e-9)
    if cfg["footprint"] == "ON":
        m &= aux["fp_ok"]
    if cfg["ipo_taxonomy"] == "ON":
        m &= ~aux["ipo_veto"]
    return m


def _spec(setup, cells) -> Spec:
    return Spec(name=f"R5_{setup.setup_id}", setup=setup.setup_id, teacher=setup.teacher, intended_states=tuple(cells),
                entry_mode="E2", exit=("HOLD", 20), stop="SWEEP_LOW_4", be_R=(), tp_R=None, anchor="SIGNAL_DAY", joint=(), mechanism=None)


# ------------------------------------------------------------------ 4-6. one configuration
def run_config(setup, cfg: dict, sig: dict, aux: dict, ctx: dict, pan, cb_tab, cs_tab, *, k_ctrl: int = AT.K_CTRL) -> dict:
    P = ctx["P"]
    lock = sprints.sprint_of(cfg)
    if cfg["gate"] == "ON":
        cells = tuple((r, p) for r in setup.intended_states for p in (setup.intended_phases or D.PHASES))
    else:
        cells = ALL_CELLS
    m = config_ok(cfg, sig, aux, P)
    D.SETUPS[setup.setup_id] = lambda _P: None
    spec = _spec(setup, cells)
    ev = run.signal_events(spec, ctx, (m, sig["ref"], sig["stop"], sig["adr"]))
    t_e, j_e = ev["t"], ev["j"]
    trig_e = sig["trig"][t_e, j_e] if t_e.size else np.zeros(0, bool)
    router = np.array([ctx["router"][x] for x in t_e], dtype=object)
    phase = np.array([ctx["phase"][x] for x in t_e], dtype=object)
    rng = np.random.default_rng(SEED + AT.CTRL_SEED_OFFSET)
    ev_d = dict(ev, d_adr=ev["d_adr"])
    ctl = AT.matched_controls(ctx, sig["ok"], ev_d, sig["adr"], rng, k=k_ctrl)
    version = cfg["exit_version"]
    evo = exitfull.outcomes(version, pan, t_e, j_e, ev["stop"], ev["adr"], ev["tier"], router, cb_tab, cs_tab,
                            trig_arr=trig_e, ref_arr=ev["ref"]) if t_e.size else _empty_out()
    ctl_router = np.array([ctx["router"][x] for x in ctl["t"]], dtype=object)
    cto = exitfull.outcomes(version, pan, ctl["t"], ctl["j"], ctl["stop"], ctl["adr"], ctl["tier"], ctl_router, cb_tab, cs_tab) \
        if ctl["t"].size else _empty_out()
    cf = np.isfinite(cto["netR"])
    ctl_sum = np.zeros(t_e.size)
    ctl_n = np.zeros(t_e.size)
    np.add.at(ctl_sum, ctl["ev"][cf], cto["netR"][cf])
    np.add.at(ctl_n, ctl["ev"][cf], 1.0)
    ctl_mean = np.where(ctl_n > 0, ctl_sum / np.maximum(ctl_n, 1), np.nan)
    netR = evo["netR"]
    good = np.isfinite(netR)
    lift = np.where(good & (ctl_n >= 3), netR - ctl_mean, np.nan)
    unfillable = int((trig_e & ~evo["filled"] & ~evo['entry_missing']).sum()) if t_e.size else 0
    out = dict(setup_id=setup.setup_id, cfg=cfg, cfg_name=sprints.config_name(cfg), sprint=lock,
               cells=[list(c) for c in cells], n_signal_cells_base=int(ev["n_base"]),
               events=int(t_e.size), events_trigger=int(trig_e.sum()), events_filled=int(good.sum()),
               trigger_unfillable_refused=unfillable, events_censored=int(evo['censored'].sum()),
               events_entry_missing=int(evo['entry_missing'].sum()), controls_entry_missing=int(cto['entry_missing'].sum()),
               controls_censored=int(cto['censored'].sum()), controls_drawn=int(ctl["t"].size), controls_filled=int(cf.sum()),
               t=t_e, j=j_e, netR=netR, lift=lift, ctl_mean=ctl_mean, router=router, phase=phase,
               tier=np.asarray(ev["tier"]), kind=evo["kind"], day=evo["day"], trig=trig_e, ref=ev["ref"], stop=ev["stop"],
               entry=evo["entry"], date=np.array([ctx["dates"][x] for x in t_e], dtype=object) if t_e.size else np.zeros(0, object))
    return out


def _empty_out():
    z = np.zeros(0)
    return dict(netR=z, kind=np.zeros(0, np.int8), day=np.zeros(0, np.int16), filled=np.zeros(0, bool), entry=z, supply=z,
                choice=np.zeros(0, object), censored=np.zeros(0, bool), entry_missing=np.zeros(0, bool))


# ------------------------------------------------------------------ statistics per configuration
def rows_for(res: dict, ctx: dict) -> list:
    dates = res["date"]
    x_net, x_lift = res["netR"], res["lift"]
    groups = [("ALL", np.ones(res["t"].size, bool)), ("CHOPPY", res["router"] == "CHOPPY"), ("EXPANDING", res["router"] == "EXPANDING")]
    phase_groups = []
    for r in ("CHOPPY", "EXPANDING"):
        for p in D.PHASES:
            m = (res["router"] == r) & (res["phase"] == p)
            if np.isfinite(x_lift[m]).sum() >= MIN_PHASE_N:
                phase_groups.append((f"{r}/{p}", m))
    out = []
    for label, m in groups + phase_groups:
        out.append(_row(label, m, res, x_net, x_lift, dates, ctx))
    return out


def _row(label, m, res, x_net, x_lift, dates, ctx) -> dict:
    fn = np.isfinite(x_net) & m
    fl = np.isfinite(x_lift) & m
    d_f = dates[fn] if fn.any() else np.array([], dtype=object)
    stk_f = res["j"][fn]
    nr = x_net[fn]
    lf = x_lift[fl]
    d_l = dates[fl]
    stk_l = res["j"][fl]
    two_net = stats.two_way(nr, d_f, stk_f) if nr.size else None
    two_lift = stats.two_way(lf, d_l, stk_l, seed=SEED + 3) if lf.size else None
    sessions = int(np.unique(d_l).size) if lf.size else 0
    if lf.size:
        ds = np.array([str(x) for x in d_l])
        order = np.argsort(ds, kind="stable")
        neff = stats.n_eff((lf[order] > 0).astype(float))
        split_d = ds[np.argsort(ds, kind="stable")[len(ds) // 2]]
        first = ds <= split_d
        halves = [float(lf[first].mean()) if first.any() else None, float(lf[~first].mean()) if (~first).any() else None]
    else:
        neff, halves = None, [None, None]
    lo, hi = (two_lift[1], two_lift[2]) if two_lift and two_lift[1] is not None else (None, None)
    ver = verdict.state_verdict(n=int(lf.size), sessions=sessions, ci_lo=lo, ci_hi=hi,
                                mean=float(lf.mean()) if lf.size else None, half_means=halves, q_fdr=None)
    rec = np.array([str(x) >= RECENT_FROM for x in d_f], dtype=bool) if d_f.size else np.zeros(0, bool)
    recent_mean = float(nr[rec].mean()) if rec.any() else None
    return dict(group=label, n_filled=int(nr.size), sessions=int(np.unique(d_f).size) if nr.size else 0,
                n_eff=None if neff is None else round(float(neff), 2), n_lift=int(lf.size),
                lift_mean=None if not lf.size else float(lf.mean()),
                lift_ci95=None if lo is None else [lo, hi],
                lift_p=None if not two_lift or two_lift[3] is None else float(two_lift[3]),
                net_R_mean=None if not nr.size else float(nr.mean()),
                net_R_ci95=None if not two_net or two_net[1] is None else [two_net[1], two_net[2]],
                win_rate=None if not nr.size else float((nr > 0).mean()),
                halves_lift=halves, recent_n=int(rec.sum()), recent_net_R_mean=recent_mean,
                control_mean_R=None if not np.isfinite(res["ctl_mean"][m]).any() else float(np.nanmean(res["ctl_mean"][m])),
                verdict_hist=ver["label"], reasons=ver["reasons"], q_fdr=None, trial_id=None)


# ------------------------------------------------------------------ per-setup worker
def run_setup(setup_id: str, configs: list, ctx: dict | None = None, pan=None) -> dict:
    t0 = time.time()
    ctx = ctx or load_ctx()
    P = ctx["P"]
    setup = teachers.get_setup(setup_id)
    sig = signals(setup_id, ctx)
    _t(f"{setup_id}: signals ok={int(sig['ok'].sum())} trig={int((sig['ok'] & sig['trig']).sum())}", t0)
    need_fp = any(c["footprint"] == "ON" for c in configs)
    need_ipo = any(c["ipo_taxonomy"] == "ON" for c in configs)
    if pan is None:
        pan = exitfull.Panel(P, reinit=exitfull.reinit_matrix(P))
    cb_tab, cs_tab = run.cost_tables()
    aux = candidate_aux(sig, ctx, pan, need_fp, need_ipo)
    _t(f"{setup_id}: candidates={aux['n_cand']} aux built", t0)
    fingerprint = signal_source_fingerprint()
    summary = dict(setup_id=setup_id, source_fingerprint=fingerprint, teacher=setup.teacher, intended_states=list(setup.intended_states),
                   intended_phases=None if setup.intended_phases is None else list(setup.intended_phases),
                   signal_diag=sig["diag"], candidates=aux["n_cand"], configs=[])
    EV_DIR.mkdir(parents=True, exist_ok=True)
    SUM_DIR.mkdir(parents=True, exist_ok=True)
    for cfg in configs:
        res = run_config(setup, cfg, sig, aux, ctx, pan, cb_tab, cs_tab)
        name = res["cfg_name"]
        safe = name.replace("=", "-").replace("+", "__")
        np.savez_compressed(EV_DIR / f"{setup_id}__{safe}.npz", t=res["t"], j=res["j"], netR=res["netR"], lift=res["lift"],
                            ctl_mean=res["ctl_mean"], router=res["router"].astype(str), phase=res["phase"].astype(str),
                            tier=res["tier"], kind=res["kind"], day=res["day"], trig=res["trig"], date=res["date"].astype(str),
                            source_fingerprint=np.array(fingerprint))
        rows = rows_for(res, ctx)
        summary["configs"].append(dict(cfg_name=name, cfg=cfg, sprint=res["sprint"], cells=res["cells"], events=res["events"],
                                       events_trigger=res["events_trigger"], events_filled=res["events_filled"],
                                       trigger_unfillable_refused=res["trigger_unfillable_refused"],
                                       events_censored=res['events_censored'], controls_censored=res['controls_censored'],
                                       events_entry_missing=res['events_entry_missing'], controls_entry_missing=res['controls_entry_missing'],
                                       controls_drawn=res["controls_drawn"], controls_filled=res["controls_filled"], rows=rows,
                                       events_by_year=_by_year(res["date"])))
        _t(f"{setup_id}: {name} events={res['events']} filled={res['events_filled']} ctl={res['controls_filled']}", t0)
    (SUM_DIR / f"{setup_id}.json").write_text(json.dumps(summary, indent=1, default=lambda x: x if not isinstance(x, np.generic) else x.item()),
                                              encoding="utf-8")
    return summary


def _by_year(dates) -> dict:
    out: dict = {}
    for d in dates:
        y = str(d)[:4]
        out[y] = out.get(y, 0) + 1
    return out
