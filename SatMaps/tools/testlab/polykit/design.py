"""Experiment specs for PE_TESTKIT.

A setup is tested ONLY in its intended_states (router x phase). Optional joint conditioning adds stage/footprint/catalyst/
liquidity. Event-time anchors replace calendar pooling. A mechanism filter must be active on the signal day.
Dimensions whose inputs are not built yet are refused (never silently ignored).
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

import numpy as np

from .ops import roll_max, roll_mean, roll_min, shift

ROUTERS = ("EXPANDING", "CHOPPY")
PHASES = ("FLUSH", "BOUNCE", "FAILED_RALLY", "TREND", "ROTATION")
ENTRY_MODES = ("E1", "E2", "E3")
ANCHORS = ("SIGNAL_DAY", "POST_FLUSH_DAY_N", "POST_FLUSH_RECLAIM", "GROUP_FIRST_ROTATION_DAY", "RESULTS_DAY0", "IPO_LISTING_DAY")
FOOTPRINT_CLASSES = ("ABSORPTION", "ACCUMULATION", "CHURN", "DISTRIBUTION", "HEAVY_DELIVERY_UP", "QUIET")
CATALYST_VALUES = ("RESULTS_5D",)
STAGE_VALUES = ("STAGE2",)
LIQ_TIERS = ("ge50cr", "10to50cr", "lt10cr")
# joint dimension -> available now? (False = refused until its PE_* node exists)
JOINT_DIMS = {"liquidity": True, "stage": True, "footprint": True, "catalyst": True}   # stage: stageview.StageView adapter (round 4)
MECHANISMS = {
    "SUPPORT_SWEEP_PRIOR": dict(available=True, note="low undercuts the prior 20-session low and the close reclaims it the same session"),
    "IPO_UNDEROWNERSHIP": dict(available=False, note="no free-float or holder-class proxy joined to the panel (shareholding.jsonl not joined)"),
}
EXIT_RULES = ("HOLD", "EMA21_R55", "EMA21_R81")
STOPS = {"SWEEP_LOW_4": "min low of the last 4 sessions (today included) less 0.2 percent"}
ADR_BAND = (0.5, 2.0)     # stop distance band in ADR units, applied to every trade (event and control)
UR_RECLAIM_DCR = 0.58     # archetypes.py UR_RECLAIM_DCR
UR_STOP_BUF = 0.002       # archetypes.py UR_STOP_BUF


@dataclass(frozen=True)
class Spec:
    name: str
    setup: str
    teacher: str
    intended_states: tuple                 # ((router, phase), ...)
    entry_mode: str = "E2"
    exit: tuple = ("HOLD", 10)             # ("HOLD", n) | ("EMA21_R55", hard_close) | ("EMA21_R81", hard_close)
    stop: str = "SWEEP_LOW_4"
    be_R: tuple = ()                       # ((router, R), ...): breakeven arms at +R once a bar's high reaches it; () = none
    tp_R: float | None = None              # reward floor / target in R; None = none
    anchor: str = "SIGNAL_DAY"
    anchor_n: int = 0
    joint: tuple = ()                      # ((dim, (values...)), ...)
    mechanism: str | None = None

    def validate(self) -> None:
        errs = []
        if not self.intended_states:
            errs.append("intended_states is empty: a setup is never tested outside its intended states")
        for r, p in self.intended_states:
            if r not in ROUTERS:
                errs.append(f"unknown router state {r!r}")
            if p not in PHASES:
                errs.append(f"unknown phase {p!r}")
        if self.entry_mode not in ENTRY_MODES:
            errs.append(f"entry_mode {self.entry_mode!r} not in {ENTRY_MODES}")
        if self.exit[0] not in EXIT_RULES:
            errs.append(f"exit rule {self.exit[0]!r} not in {EXIT_RULES}")
        if self.exit[0] == "HOLD" and not (1 <= int(self.exit[1]) <= 20):
            errs.append("HOLD n must be 1..20")
        if self.exit[0] != "HOLD" and not (1 <= int(self.exit[1]) <= 20):
            errs.append("EMA21 trail hard close must be 1..20")
        if self.stop not in STOPS:
            errs.append(f"stop {self.stop!r} not registered")
        if self.anchor not in ANCHORS:
            errs.append(f"anchor {self.anchor!r} not in {ANCHORS}")
        if self.anchor == "POST_FLUSH_DAY_N" and not (1 <= self.anchor_n <= 20):
            errs.append("POST_FLUSH_DAY_N needs anchor_n in 1..20")
        if self.anchor == "POST_FLUSH_RECLAIM" and not (1 <= self.anchor_n <= 3):
            errs.append("POST_FLUSH_RECLAIM needs anchor_n (reclaim step) in 1..3")
        if self.anchor == "IPO_LISTING_DAY" and not (0 <= self.anchor_n <= 20):
            errs.append("IPO_LISTING_DAY needs anchor_n (sessions after listing) in 0..20")
        for dim, vals in self.joint:
            if dim not in JOINT_DIMS:
                errs.append(f"unknown joint dimension {dim!r}")
            elif not JOINT_DIMS[dim]:
                errs.append(f"joint dimension {dim!r} is not built yet: refused, not ignored")
            else:
                allowed = {"liquidity": LIQ_TIERS, "footprint": FOOTPRINT_CLASSES, "catalyst": CATALYST_VALUES, "stage": STAGE_VALUES}[dim]
                bad = [v for v in vals if v not in allowed]
                if bad:
                    errs.append(f"{dim} values {bad} not in {allowed}")
        if self.mechanism is not None:
            m = MECHANISMS.get(self.mechanism)
            if m is None:
                errs.append(f"mechanism {self.mechanism!r} not registered")
            elif not m["available"]:
                errs.append(f"mechanism {self.mechanism!r} unavailable: {m['note']}")
        if self.setup not in SETUPS:
            errs.append(f"setup {self.setup!r} has no signal definition")
        if errs:
            raise ValueError("; ".join(errs))

    def allows(self, router, phase) -> bool:
        return (router, phase) in set(map(tuple, self.intended_states))

    def horizon(self) -> int:
        return int(self.exit[1]) if self.exit[0] == "HOLD" else 20

    def be_for(self, router):
        for r, v in self.be_R:
            if r == router:
                return float(v)
        return None

    def canonical(self) -> dict:
        return dict(name=self.name, setup=self.setup, teacher=self.teacher, intended_states=[list(x) for x in self.intended_states],
                    entry_mode=self.entry_mode, exit=list(self.exit), stop=self.stop, be_R=[list(x) for x in self.be_R],
                    tp_R=self.tp_R, anchor=self.anchor, anchor_n=self.anchor_n, joint=[[d, list(v)] for d, v in self.joint],
                    mechanism=self.mechanism)

    def sha(self) -> str:
        return hashlib.sha256(json.dumps(self.canonical(), sort_keys=True).encode("utf-8")).hexdigest()


# ------------------------------------------------------------------ mechanism masks (causal, on the signal day)
def sweep_reclaim_mask(P) -> np.ndarray:
    """Support sweep: today's low below the prior 20-session low (t-20..t-1); the close back above that level."""
    l, c = P["l"], P["c"]
    prior_low = shift(roll_min(l, 20, 20), 1)
    with np.errstate(invalid="ignore"):
        return np.isfinite(prior_low) & (l < prior_low) & (c > prior_low)


MECHANISM_MASKS = {"SUPPORT_SWEEP_PRIOR": sweep_reclaim_mask}


def mechanism_mask(name: str, P) -> np.ndarray:
    spec = MECHANISMS.get(name)
    if spec is None or not spec["available"]:
        raise ValueError(f"mechanism {name!r} unavailable")
    return MECHANISM_MASKS[name](P)


# ------------------------------------------------------------------ setup signals
def ur_sweep_signal(P):
    """Simplified undercut-and-rally (the archetypes UR_* constants, not the archetype state machine).
    Returns (ok, ref, stop, adr) as (T, N) arrays; ref = signal close, stop = SWEEP_LOW_4, adr = 20-session mean true range (Rs)."""
    h, l, c = P["h"], P["l"], P["c"]
    rng = h - l
    with np.errstate(invalid="ignore", divide="ignore"):
        dcr = (c - l) / rng
    ok = sweep_reclaim_mask(P) & (dcr >= UR_RECLAIM_DCR) & np.isfinite(dcr)
    stop = roll_min(l, 4, 4) * (1.0 - UR_STOP_BUF)
    adr = roll_mean(rng, 20, 15)
    return ok, c, stop, adr


SETUPS = {"UR_SWEEP": ur_sweep_signal}


# ------------------------------------------------------------------ registered specs
SMOKE_SPEC = Spec(
    name="UR_SWEEP_SMOKE",
    setup="UR_SWEEP",
    teacher="smoke (pipeline check, not a teacher engine)",
    intended_states=(("CHOPPY", "BOUNCE"), ("CHOPPY", "FAILED_RALLY"), ("CHOPPY", "ROTATION")),
    entry_mode="E2",
    exit=("HOLD", 10),
    stop="SWEEP_LOW_4",
    be_R=(),
    tp_R=None,
    anchor="SIGNAL_DAY",
    joint=(),
    mechanism="SUPPORT_SWEEP_PRIOR",
)
REGISTERED = {SMOKE_SPEC.name: SMOKE_SPEC}


def spec_from_registry(name: str) -> Spec:
    if name not in REGISTERED:
        raise KeyError(f"no registered spec {name!r}")
    s = REGISTERED[name]
    s.validate()
    return s


