"""Round 2: run one teacher setup (web/tools/teachers) inside its intended states with the polykit joints.

A teacher setup exposes intended_states (routers), optional intended_phases, horizon and detect(StockCtx, MarketCtx) -> Signal|None.
Each detect call sees only bars <= t (the StockCtx is truncated at t). Signals become (ok, ref, stop, adr) arrays and go through the
same run_spec machinery as every other setup. Its exit_policy string is NOT simulated: the exit is HOLD(horizon clipped to 1..20).
Detect exceptions are counted, never swallowed silently.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

from . import design as D
from . import ops, run
from .design import PHASES, Spec

ROOT = Path(__file__).resolve().parents[3]
WEB_TOOLS = ROOT / "web" / "tools"
TEACHER_MODULES = ("manas", "umang", "sakata_dalton", "chhirag", "shared")


def _teacher_setups() -> dict:
    if str(WEB_TOOLS) not in sys.path:
        sys.path.insert(0, str(WEB_TOOLS))
    import importlib  # noqa: WPS433
    out = {}
    for name in TEACHER_MODULES:
        mod = importlib.import_module(f"teachers.{name}")
        for s in getattr(mod, "SETUPS", []):
            out[s.setup_id] = s
    return out


def get_setup(setup_id: str):
    reg = _teacher_setups()
    if setup_id not in reg:
        raise KeyError(f"no teacher setup {setup_id!r}; known: {sorted(reg)[:12]}...")
    return reg[setup_id]


def _market(ctx: dict, t: int):
    from teachers.base import MarketCtx  # noqa: WPS433
    dsf = ctx["dsf"][t]
    return MarketCtx(router=str(ctx["router"][t]), phase=str(ctx["phase"][t]),
                     days_since_flush=None if not np.isfinite(dsf) else int(dsf), mbi_state=None, raw={})


def teacher_signals(setup, ctx: dict, cols) -> tuple:
    """(ok, ref, stop, adr, diag). Calls detect only where the router / phase is intended, liquidity holds and the close is finite."""
    ok, ref, stop, adr, _trig, diag = teacher_signals_ext(setup, ctx, cols, gated=True)
    return ok, ref, stop, adr, diag


def teacher_signals_ext(setup, ctx: dict, cols, *, gated: bool = True) -> tuple:
    """(ok, ref, stop, adr, trig, diag). round 5.

    gated=True  : detect runs only where setup.intended(market) holds (the router x phase gate, as before).
    gated=False : detect runs in EVERY router x phase state (the S3 comparison). Disabled setups still never fire.
    trig[t, j]  : True where the signal carries an explicit trigger price (a buy-stop level, ref = trigger); False where
                  ref is the signal-day close (fill = next open). Used by the trigger fillability audit in exitfull.outcomes.
    """
    from teachers.base import StockCtx  # noqa: WPS433
    P = ctx["P"]
    T, N = P["c"].shape
    with np.errstate(invalid="ignore", divide="ignore"):
        deliv_all = (P["dq"] / P["v"]) * 100.0 if ("dq" in P and "v" in P) else None
    ok = np.zeros((T, N), dtype=bool)
    trig = np.zeros((T, N), dtype=bool)
    ref = np.full((T, N), np.nan)
    stop = np.full((T, N), np.nan)
    adr = ops.roll_mean(P["h"] - P["l"], 20, 15)
    diag = dict(detect_calls=0, fired=0, detect_errors=0, error_sample=None, columns=len(cols), gated=bool(gated))
    dates = list(P["dates"])
    for j in cols:
        sym = str(P["syms"][j])
        for t in range(20, T):
            if not ctx["in_window"][t] or not ctx["liq"][t, j] or not np.isfinite(P["c"][t, j]):
                continue
            m = _market(ctx, t)
            if gated:
                if not setup.intended(m):
                    continue
            elif setup.disabled_reason:
                continue
            s = StockCtx(sym=sym, dates=dates[:t + 1], o=P["o"][:t + 1, j].copy(), h=P["h"][:t + 1, j].copy(),
                         l=P["l"][:t + 1, j].copy(), c=P["c"][:t + 1, j].copy(), v=P["v"][:t + 1, j].copy(),
                         deliv=None if deliv_all is None else deliv_all[:t + 1, j].copy())
            diag["detect_calls"] += 1
            try:
                sig = setup.detect(s, m)
            except Exception as exc:  # noqa: BLE001  (counted, never hidden)
                diag["detect_errors"] += 1
                diag["error_sample"] = diag["error_sample"] or repr(exc)[:200]
                continue
            if sig is None or sig.stop is None:
                continue
            r = sig.trigger if sig.trigger is not None else P["c"][t, j]
            if not (np.isfinite(r) and sig.stop < r):
                continue
            ok[t, j] = True
            trig[t, j] = sig.trigger is not None
            ref[t, j] = float(r)
            stop[t, j] = float(sig.stop)
            diag["fired"] += 1
    return ok, ref, stop, adr, trig, diag


def run_teacher_setup(setup_id: str, ctx: dict, *, cols=None, seed: int = 20261101, register: bool = True, trials_path=None,
                      pipeline_check: bool = False) -> dict:
    setup = get_setup(setup_id)
    P = ctx["P"]
    if cols is None:
        cols = list(range(P["c"].shape[1]))
    routers = tuple(setup.intended_states)
    phases = tuple(setup.intended_phases) if setup.intended_phases else PHASES
    horizon = int(min(20, max(1, setup.horizon)))
    spec = Spec(name=f"TEACHER_{setup_id}", setup=setup_id, teacher=setup.teacher,
                intended_states=tuple((r, p) for r in routers for p in phases), entry_mode="E2",
                exit=("HOLD", horizon), stop="SWEEP_LOW_4", be_R=(), tp_R=None, anchor="SIGNAL_DAY", joint=(), mechanism=None)
    ok, ref, stop, adr, diag = teacher_signals(setup, ctx, cols)
    D.SETUPS[setup_id] = lambda _P: (ok, ref, stop, adr)
    res = run.run_spec(spec, ctx, (ok, ref, stop, adr), seed=seed, register=register, trials_path=trials_path,
                       pipeline_check=pipeline_check,
                       extra=dict(teacher_diag=diag, exit_policy_simulated=False, exit_policy=setup.exit_policy,
                                  setup_mechanism=setup.mechanism, horizon_declared=setup.horizon, horizon_used=horizon))
    return res
