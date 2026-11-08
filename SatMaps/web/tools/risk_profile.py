"""EGE W0: risk profiles and the one position-size formula (design/EDGE_GENERATION_ENGINE_PLAN_2026-10-31.md section F, amended by the owner-reviewed
design reconciliation of 2026-10-31).

MANDATE CONTRACT: a profile changes ELIGIBILITY and ALLOCATION only (how much may be risked, how much total heat, how many positions / entries, which
evidence maturities may be sized and how, the loss locks, the capacity floor). It never changes a call's status and it carries NO exit policy: exits
belong to the lane / strategy version.

config/risk.json `risk_profile` selects a profile.
  AGGRESSIVE   legacy name = the top-level keys of risk.json (1% risk, 5% heat, 6 positions, locks -2/-4/-8/-15). Resolves to the numbers the engine used
               before profiles existed, so nothing changes until the owner switches. No evidence gating and no sleeve: every maturity sizes as before.
  BALANCED / HIGH / ULTRA_HIGH   the `profiles{}` block of risk.json.

Evidence maturity of a call's cell: SUPPORTED -> main budget; EXPERIMENTAL / HISTORICALLY_STUDIED -> sized only inside the profile's experiment sleeve
({heat_pct, risk_mult}; the sleeve heat is carved out of the profile's total heat); CONTRADICTED -> 0.

size(): fixed declared risk   R = base x regime SIZE_MULT x (sleeve risk_mult for experiment maturities) x brake   then the capital, participation
(capacity), heat and sleeve caps. It also reports gapLossRs (a gap scenario loss; reported, not yet a cap).
TODO: Kelly sizing comes later, and only from a full payoff distribution, never from a CI bound. `kelly_cap` stays in the schema as null and size() ignores it.
Stdlib only: w6_common (stdlib-only by design) imports DEFAULT_RISK from here.
"""
from __future__ import annotations

import copy
import json
import math
import os
from dataclasses import dataclass, field
from typing import Optional

H_ = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H_); SAT = os.path.dirname(WEB)
RISK_CONFIG = os.path.join(SAT, 'config', 'risk.json')

LEGACY = 'AGGRESSIVE'
TIERS = ('SUPPORTED', 'EXPERIMENTAL', 'HISTORICALLY_STUDIED', 'CONTRADICTED')   # evidence maturity of a call's cell
SLEEVE_TIERS = ('EXPERIMENTAL', 'HISTORICALLY_STUDIED')
SIZE_MULT = {'STRIKE': 1.0, 'RECOVERY': 0.5, 'NORMAL': 0.5, 'FLUSH': 0.0}        # regime size multiplier: the one copy (was snipes.py:76)


def maturity(registry_status: Optional[str]) -> str:
    """Feature-registry status -> evidence maturity. PROVEN -> SUPPORTED; REJECTED -> CONTRADICTED; UNPROVEN (tested pooled, about zero / negative) ->
    HISTORICALLY_STUDIED; PROMISING / UNTESTED / anything else (incl. unregistered) -> EXPERIMENTAL. A missing status never promotes."""
    s = str(registry_status or '').upper()
    return {'PROVEN': 'SUPPORTED', 'REJECTED': 'CONTRADICTED', 'UNPROVEN': 'HISTORICALLY_STUDIED'}.get(s, 'EXPERIMENTAL')


# The one source of the built-in defaults (used when config/risk.json is missing). w6_common.DEFAULT_RISK is a deepcopy of this.
DEFAULT_RISK = {
    'capital': 150000,
    'risk_profile': LEGACY,
    'risk_per_trade_pct': 1.0,
    'heat_pct': 5.0,
    'max_positions': 6,
    'limits': {'daily_pct': -2.0, 'weekly_pct': -4.0, 'monthly_pct': -8.0, 'account_from_peak_pct': -15.0},
    'warn_fraction': 0.75,
    'account_peak_override': None,
    'guardrails': {'max_trades_per_day': 3, 'max_trades_per_week': 8, 'reentry_cooldown_sessions': 3, 'min_ticket_rs': 10000,
                   'late_exit_escalate_after_sessions': 1},
}
# Legacy-profile extra that is not a top-level key of risk.json (it was hardcoded in snipes.py): participation cap 10% of median traded value.
LEGACY_CAPACITY = {'min_mdvt_cr': 0.0, 'max_pct_of_mdvt': 10.0}

# Built-in copy of the profiles, used only when risk.json has no `profiles` block. Percent units. EVERY number is PROVISIONAL - owner-tunable.
# ULTRA_HIGH risk 2% / heat 12% / 8 positions is the owner's 2026-10-31 decision; the rest derived. Assumption: BALANCED/HIGH participation cap 10% of
# MDVT (today's ADTV_CAP; the plan states only ULTRA's 2%) - tell me if wrong.
DEFAULT_PROFILES = {
    'BALANCED': {'risk_per_trade_pct': 0.5, 'heat_pct': 4.0, 'max_positions': 6, 'entries_per_day': 2, 'entries_per_week': 6,      # PROVISIONAL - owner-tunable
                 'experiment': {'heat_pct': 0.5, 'risk_mult': 0.25},                                                               # PROVISIONAL - owner-tunable
                 'kelly_cap': None, 'gap_scenario_pct': 8.0,                                                                       # PROVISIONAL - owner-tunable
                 'loss_locks': {'day_pct': -1.0, 'week_pct': -2.5, 'month_pct': -5.0, 'peak_pct': -10.0},                          # PROVISIONAL - owner-tunable
                 'capacity': {'min_mdvt_cr': 20.0, 'max_pct_of_mdvt': 10.0}, 'lanes': 'SUPPORTED + sleeve, excl. IPO'},            # PROVISIONAL - owner-tunable
    'HIGH': {'risk_per_trade_pct': 1.0, 'heat_pct': 6.0, 'max_positions': 6, 'entries_per_day': 3, 'entries_per_week': 8,          # PROVISIONAL - owner-tunable
             'experiment': {'heat_pct': 2.0, 'risk_mult': 0.25},                                                                   # PROVISIONAL - owner-tunable
             'kelly_cap': None, 'gap_scenario_pct': 12.0,                                                                          # PROVISIONAL - owner-tunable
             'loss_locks': {'day_pct': -2.0, 'week_pct': -4.0, 'month_pct': -8.0, 'peak_pct': -15.0},                              # PROVISIONAL - owner-tunable
             'capacity': {'min_mdvt_cr': 5.0, 'max_pct_of_mdvt': 10.0}, 'lanes': 'SUPPORTED + sleeve'},                            # PROVISIONAL - owner-tunable
    'ULTRA_HIGH': {'risk_per_trade_pct': 2.0, 'heat_pct': 12.0, 'max_positions': 8, 'entries_per_day': 4, 'entries_per_week': 12,  # PROVISIONAL - owner-tunable
                   'experiment': {'heat_pct': 4.0, 'risk_mult': 0.25},                                                             # PROVISIONAL - owner-tunable
                   'kelly_cap': None, 'gap_scenario_pct': 20.0,                                                                    # PROVISIONAL - owner-tunable
                   'loss_locks': {'day_pct': -4.0, 'week_pct': -8.0, 'month_pct': -15.0, 'peak_pct': -25.0},                       # PROVISIONAL - owner-tunable
                   'capacity': {'min_mdvt_cr': 1.0, 'max_pct_of_mdvt': 2.0}, 'lanes': 'SUPPORTED + sleeve, incl. IPO, EP'},        # PROVISIONAL - owner-tunable
}


@dataclass(frozen=True)
class Profile:
    name: str
    capital: float                       # as written in risk.json (an int stays an int, so printed bases do not change)
    risk_pct: float                      # percent of capital risked per trade (base R)
    heat_pct: float                      # total open-risk cap, percent of capital (the experiment sleeve is carved out of it)
    max_positions: int
    entries_per_day: int
    entries_per_week: int
    experiment: Optional[dict] = None    # {heat_pct, risk_mult}; None = no evidence gating (legacy AGGRESSIVE)
    kelly_cap: Optional[float] = None    # schema only; null, and size() does not use it (see TODO in the module docstring)
    gap_scenario_pct: Optional[float] = None   # gap-down scenario used for the reported gapLossRs; None = not reported
    loss_locks: dict = field(default_factory=dict)         # {day_pct, week_pct, month_pct, peak_pct} (negative)
    capacity: dict = field(default_factory=dict)           # {min_mdvt_cr, max_pct_of_mdvt}
    lanes: str = ''
    size_mult: dict = field(default_factory=lambda: dict(SIZE_MULT))
    source: str = ''

    @property
    def adtv_cap(self) -> float:
        """Participation cap as a fraction of median daily traded value (0.10 = 10%)."""
        return float(self.capacity.get('max_pct_of_mdvt', 0.0)) / 100.0

    @property
    def sleeve_heat_pct(self) -> float:
        return float((self.experiment or {}).get('heat_pct', 0.0))

    @property
    def main_heat_pct(self) -> float:
        """Heat available to SUPPORTED calls: the total minus the carved-out sleeve."""
        return float(self.heat_pct) - self.sleeve_heat_pct

    def sleeve_factor(self, cell_evidence: str) -> float:
        """The risk multiplier the experiment sleeve applies to this maturity (1.0 for SUPPORTED and for legacy AGGRESSIVE, which has no sleeve)."""
        if self.experiment is not None and cell_evidence in SLEEVE_TIERS:
            return float(self.experiment.get('risk_mult', 0.0))
        return 1.0

    def size(self, cell_evidence: str, regime: str, brake: float, stop_pct, price, mdvt_cr, *,
             risk_per_share: Optional[float] = None, capital: Optional[float] = None, risk_pct: Optional[float] = None,
             open_heat_rs: Optional[float] = None, open_experiment_heat_rs: Optional[float] = None, mdvt_rs: Optional[float] = None,
             open_cash_rs: Optional[float] = None, available_cash_rs: Optional[float] = None) -> dict:
        """Shares for one entry. Returns dict(shares, riskRs, gapLossRs, binding, reason, mult, budgetRs, caps). Never returns a status.

        cell_evidence  evidence maturity: SUPPORTED | EXPERIMENTAL | HISTORICALLY_STUDIED | CONTRADICTED (see maturity()). SUPPORTED uses the main
                       budget; the two experiment maturities are sized only inside the sleeve (risk x sleeve risk_mult, sleeve heat cap); CONTRADICTED sizes 0.
                       Legacy AGGRESSIVE has no sleeve and ignores the maturity (it sized every call before profiles existed).
        regime         STRIKE / RECOVERY / NORMAL / FLUSH (SIZE_MULT); anything else sizes 0.
        brake          live-evidence brake in [0,1] (1.0 = none).
        stop_pct       percent distance entry->stop of `price`; `risk_per_share` (rupees) overrides it so callers holding an exact stop avoid a round trip.
        mdvt_cr        median daily traded value, Rs crore (None/<=0 -> participation cap is 0); `mdvt_rs` (rupees) overrides it.
        open_heat_rs / open_experiment_heat_rs   open risk in rupees already on the main book / in the sleeve; None skips that heat cap (snipes vetoes
                       portfolio heat separately and the caller enforces the aggregate).
        capital/risk_pct  per-call overrides of the profile's account numbers (snipes callers pass their own)."""
        cap_rs = float(self.capital if capital is None else capital)
        rpct = float(self.risk_pct if risk_pct is None else risk_pct)
        out = dict(shares=0, riskRs=0.0, gapLossRs=0.0, binding=None, reason=None, mult=0.0, budgetRs=0.0, caps={})

        def refuse(binding, reason):
            out.update(shares=0, riskRs=0.0, gapLossRs=0.0, binding=binding, reason=reason)
            return out

        if not (math.isfinite(cap_rs) and cap_rs > 0 and math.isfinite(rpct) and rpct > 0):
            return refuse('input', f'capital {cap_rs!r} / risk {rpct!r}% must be finite and positive')
        if not _num(price) or price <= 0:
            return refuse('input', f'price {price!r} must be positive')
        rps = float(risk_per_share) if risk_per_share is not None else (float(price) * float(stop_pct) / 100.0 if _num(stop_pct) else None)
        if rps is None or not math.isfinite(rps) or rps <= 0:
            return refuse('input', 'risk per share (stop distance) missing or not positive; no default is assumed')
        if cell_evidence not in TIERS:
            return refuse('evidence', f'unknown evidence maturity {cell_evidence!r}')
        if not _num(brake) or not 0.0 <= brake <= 1.0:
            return refuse('input', f'brake {brake!r} must be in [0,1]')

        reg = float(self.size_mult.get(regime, 0.0))
        if reg <= 0:
            return refuse('regime', f'regime {regime!r} sizes 0')
        in_sleeve = False
        sleeve_mult = 1.0
        if self.experiment is not None:                      # profiles with evidence gating (everything except legacy AGGRESSIVE)
            if cell_evidence == 'CONTRADICTED':
                return refuse('evidence', f'CONTRADICTED evidence sizes 0 in {self.name}')
            if cell_evidence in SLEEVE_TIERS:
                in_sleeve = True
                sleeve_mult = float(self.experiment.get('risk_mult', 0.0))
                if sleeve_mult <= 0 or self.sleeve_heat_pct <= 0:
                    return refuse('sleeve', f'{self.name} has no experiment sleeve for {cell_evidence}')
        if brake <= 0:
            return refuse('brake', 'live-evidence brake is 0')
        mult = reg * sleeve_mult * float(brake)          # same grouping as the pre-profile code: capital * risk% / 100 * (regime x brake)
        out['mult'] = mult
        budget = cap_rs * rpct / 100.0 * mult
        out['budgetRs'] = budget

        # Account cash across open positions (Fable §1.2 / §1.4 / EGE_W7 cash-binding constraint)
        cash_avail = cap_rs if available_cash_rs is None else float(available_cash_rs)
        if open_cash_rs is not None:
            cash_avail = max(0.0, cap_rs - float(open_cash_rs))
        cash_shares = max(0, int(cash_avail // price))

        caps = {'risk': int(budget // rps), 'cash': cash_shares, 'capital': cash_shares}
        mdvt_known = _num(mdvt_rs) or _num(mdvt_cr)
        mdvt_rs = float(mdvt_rs) if _num(mdvt_rs) else (float(mdvt_cr) * 1e7 if _num(mdvt_cr) else 0.0)
        floor = float(self.capacity.get('min_mdvt_cr', 0.0) or 0.0)
        if floor > 0 and not mdvt_known:      # m5: an unknown ADTV is not a zero ADTV; the reason must not print "0.00 Cr"
            out['caps'] = caps
            return refuse('capacity', f'ADTV unknown: the {floor:g} Cr floor of {self.name} cannot be checked; sized 0')
        if floor > 0 and not (mdvt_rs >= floor * 1e7):
            out['caps'] = caps
            return refuse('capacity', f'median traded value {mdvt_rs / 1e7:.2f} Cr is under the {floor:g} Cr floor of {self.name}')
        caps['adtv'] = int(self.adtv_cap * mdvt_rs // price) if mdvt_rs > 0 else 0
        if in_sleeve:
            if open_experiment_heat_rs is not None:
                caps['sleeve'] = max(0, int((cap_rs * self.sleeve_heat_pct / 100.0 - float(open_experiment_heat_rs)) // rps))
        elif open_heat_rs is not None:
            caps['heat'] = max(0, int((cap_rs * self.main_heat_pct / 100.0 - float(open_heat_rs)) // rps))
        out['caps'] = caps
        binding = min(caps, key=caps.get)
        if binding == 'capital':
            binding = 'cash'
        shares = max(0, caps[binding])
        gap = None if self.gap_scenario_pct is None else shares * float(price) * float(self.gap_scenario_pct) / 100.0
        out.update(shares=shares, riskRs=shares * rps, gapLossRs=gap, binding=binding,
                   reason=f'{self.name}: {cap_rs:,.0f} capital, {rpct:g}% risk x {mult:g} multiplier'
                          f'{" (experiment sleeve)" if in_sleeve else ""}; binding cap {binding}')
        return out


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _read(path: str):
    try:
        with open(path, encoding='utf-8') as fh:
            doc = json.load(fh)
        return doc if isinstance(doc, dict) else None
    except (OSError, ValueError):
        return None


def available(path: Optional[str] = None) -> list:
    """Profile names risk.json knows: the legacy name plus its `profiles` block (or the built-in set when the block is absent)."""
    raw = _read(os.fspath(path) if path else RISK_CONFIG) or {}
    blk = raw.get('profiles') if isinstance(raw.get('profiles'), dict) else DEFAULT_PROFILES
    return [LEGACY] + [k for k in blk if not str(k).startswith('_') and k != LEGACY]


def _from_block(name: str, blk: dict, capital: float, src: str) -> Profile:
    def g(k, default=None):
        return blk.get(k, default)
    exp = g('experiment')
    if not isinstance(exp, dict) or not _num(exp.get('heat_pct')) or not _num(exp.get('risk_mult')):
        raise ValueError(f'profile {name!r} needs experiment: {{heat_pct, risk_mult}}')
    return Profile(name=name, capital=capital, risk_pct=float(g('risk_per_trade_pct')), heat_pct=float(g('heat_pct')),
                   max_positions=int(g('max_positions')), entries_per_day=int(g('entries_per_day')), entries_per_week=int(g('entries_per_week')),
                   experiment={'heat_pct': float(exp['heat_pct']), 'risk_mult': float(exp['risk_mult'])},
                   kelly_cap=None if g('kelly_cap') is None else float(g('kelly_cap')),
                   gap_scenario_pct=None if g('gap_scenario_pct') is None else float(g('gap_scenario_pct')),
                   loss_locks=dict(g('loss_locks') or {}), capacity=dict(g('capacity') or {}), lanes=str(g('lanes') or ''), source=src)


def load(path=None, name: Optional[str] = None) -> Profile:
    """The selected Profile. `name` overrides everything; else env SATMAPS_RISK_PROFILE (when set) overrides risk.json's `risk_profile`. An unknown name raises ValueError (fail closed, never a guess).
    AGGRESSIVE (the legacy value) = the top-level keys of risk.json, or the built-in defaults when the file is missing / unreadable (source says so)."""
    p = os.fspath(path) if path else RISK_CONFIG
    raw = _read(p)
    d = copy.deepcopy(DEFAULT_RISK)
    src = os.path.relpath(p, SAT).replace('\\', '/') if os.path.isabs(p) and p.startswith(SAT) else str(p)
    if raw is None:
        src = 'defaults (config/risk.json missing or unreadable)'
        raw = {}
    for k, v in raw.items():
        if not str(k).startswith('_'):
            d[k] = v
    env_name = (os.environ.get('SATMAPS_RISK_PROFILE') or '').strip() if name is None else ''   # test pin / ops override; ignored when name is given
    want = str(name or env_name or d.get('risk_profile') or LEGACY)
    names = available(p) if raw else [LEGACY] + list(DEFAULT_PROFILES)
    if want not in names:
        raise ValueError(f'unknown risk profile {want!r}; known: {", ".join(names)}')
    capital = d['capital']
    if want == LEGACY:
        lim, gr = {**DEFAULT_RISK['limits'], **(d.get('limits') or {})}, {**DEFAULT_RISK['guardrails'], **(d.get('guardrails') or {})}
        return Profile(name=LEGACY, capital=capital, risk_pct=float(d['risk_per_trade_pct']), heat_pct=float(d['heat_pct']),
                       max_positions=int(d['max_positions']), entries_per_day=int(gr['max_trades_per_day']), entries_per_week=int(gr['max_trades_per_week']),
                       experiment=None, kelly_cap=None, gap_scenario_pct=None,
                       loss_locks=dict(day_pct=lim['daily_pct'], week_pct=lim['weekly_pct'], month_pct=lim['monthly_pct'], peak_pct=lim['account_from_peak_pct']),
                       capacity=dict(LEGACY_CAPACITY), lanes='LEADER_PULLBACK (legacy)', source=src)
    blocks = raw.get('profiles') if isinstance(raw.get('profiles'), dict) else DEFAULT_PROFILES
    return _from_block(want, blocks[want], capital, src)
