"""PE_TEACHERS base: the Setup protocol, stock / market contexts, indicators and the two wrapper classes.

Every setup declares: teacher (MANAS | UMANG | SAKATA_DALTON | CHHIRAG | SHARED), setup_id, intended_states (router states
EXPANDING | CHOPPY, optionally narrowed by market phase), mechanism (who is trapped / forced / absorbed), detect(stock, market)
-> Signal | None, a native exit policy id, a horizon, evidence rule ids from the teacher ledgers (design/research/teachers/*.json),
the source label and params with PROVISIONAL flags.

Precedence (binding, PE plan section 0): where a teacher's own manual conflicts with the architecture doc, the manual wins. Doc-only
items are integrated and labelled source = DOC_ONLY with params PROVISIONAL. Every number that is not in the manual is PROVISIONAL.
Nothing here may ACT: the decision layer keeps every teacher lane attention-only and EXPERIMENTAL.
"""
from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass, field
from typing import Any, Optional

import numpy as np

TEACHERS = ('MANAS', 'UMANG', 'SAKATA_DALTON', 'CHHIRAG', 'SHARED')
ROUTER_STATES = ('EXPANDING', 'CHOPPY')
PHASES = ('FLUSH', 'BOUNCE', 'FAILED_RALLY', 'TREND', 'ROTATION')

MANUAL = 'teacher manual'
DOC_ONLY = 'architecture doc (not in teacher manual)'
WRAPPED = 'existing SatMaps builder (wrapped; read from the nightly artifact)'

MANUAL_PARAMS = 'MANUAL'        # every number is copied from the manual
PROVISIONAL = 'PROVISIONAL'     # at least one number is ours or from the doc; untested


# ---------------------------------------------------------------------------------------------------------------- contexts
@dataclass
class StockCtx:
    """One stock's bars (oldest first, today = last element) plus the nightly per-stock artifacts it may read."""
    sym: str
    dates: list
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    v: np.ndarray
    deliv: Optional[np.ndarray] = None      # delivery % per bar, NaN where missing; None = no delivery history loaded
    adtv_cr: Optional[float] = None         # median daily traded value, Rs crore (features.json adtvCr)
    fired: dict = field(default_factory=dict)   # structure.json fired signals
    tags: dict = field(default_factory=dict)    # setups.json tag -> plan dict (build_setups.py output)
    arch: list = field(default_factory=list)    # archetypes.json candidates for this symbol
    filing: Optional[dict] = None               # latest results filing in the window: {date, ts, time, timing}; None = no filing

    @property
    def n(self) -> int:
        return len(self.c)

    def truncated(self, k: int) -> "StockCtx":
        """The same stock as it looked after bar k-1 (used by the no-look-ahead test). Artifact fields are not truncated."""
        dl = None if self.deliv is None else self.deliv[:k]
        return StockCtx(self.sym, self.dates[:k], self.o[:k], self.h[:k], self.l[:k], self.c[:k], self.v[:k], dl,
                        self.adtv_cr, dict(self.fired), dict(self.tags), list(self.arch), self.filing)


@dataclass
class MarketCtx:
    router: str = 'UNKNOWN'                 # EXPANDING | CHOPPY (market_state.json router.state)
    phase: Optional[str] = None             # FLUSH | BOUNCE | FAILED_RALLY | TREND | ROTATION
    days_since_flush: Optional[int] = None
    mbi_state: Optional[str] = None         # Umang MBI-EM: GREEN | NEUTRAL | RED (None = not computed)
    raw: dict = field(default_factory=dict)


@dataclass
class Signal:
    setup_id: str
    teacher: str
    trigger: Optional[float]
    stop: Optional[float]
    exit_policy: str
    horizon: int
    evidence: list
    mechanism: str
    source: str
    params: dict
    params_status: str
    precedence: Optional[str] = None
    breakout: bool = False
    conviction: float = 1.0
    note: Optional[str] = None
    missing: list = field(default_factory=list)
    grade: Optional[dict] = None            # grade.grade(): score, passed, failed, missing, rules_passed, rules_failed, notes

    @property
    def provisional(self) -> bool:
        return self.params_status != MANUAL_PARAMS or self.source == DOC_ONLY

    def as_dict(self) -> dict:
        return dict(setup_id=self.setup_id, teacher=self.teacher, trigger=_r(self.trigger), stop=_r(self.stop), exit_policy=self.exit_policy,
                    horizon=self.horizon, evidence=list(self.evidence), mechanism=self.mechanism, source=self.source, params=dict(self.params),
                    params_status=self.params_status, provisional=self.provisional, cites_manual=bool(self.evidence),
                    calibrated_to_manual=self.params_status == MANUAL_PARAMS, precedence=self.precedence, breakout=self.breakout,
                    conviction=round(self.conviction, 4), note=self.note, missing=list(self.missing), grade=self.grade)


def _r(x: Any) -> Any:
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), 4)


class Setup:
    """Base class. Subclasses set the class attributes and implement detect()."""
    teacher: str = ''
    setup_id: str = ''
    intended_states: tuple = ROUTER_STATES          # router states it may fire in
    intended_phases: Optional[tuple] = None         # narrower: only these market phases (None = any phase)
    mechanism: str = ''
    exit_policy: str = ''
    horizon: int = 10
    breakout: bool = False
    evidence: tuple = ()
    source: str = MANUAL
    params: dict = {}
    params_status: str = MANUAL_PARAMS
    precedence: Optional[str] = None
    disabled_reason: Optional[str] = None           # set = the setup is registered but never fires (manual wins)
    needs: tuple = ()                               # stock inputs it cannot run without ('deliv'); missing = counted, never guessed

    def intended(self, m: MarketCtx) -> bool:
        if self.disabled_reason:
            return False
        if m.router not in self.intended_states:
            return False
        if self.intended_phases is not None and m.phase not in self.intended_phases:
            return False
        return True

    def gate_label(self) -> str:
        ph = '' if self.intended_phases is None else ' / phase ' + '|'.join(self.intended_phases)
        return '|'.join(self.intended_states) + ph

    def detect(self, s: StockCtx, m: MarketCtx) -> Optional[Signal]:
        raise NotImplementedError

    def fire(self, trigger, stop, s: Optional[StockCtx] = None, note: Optional[str] = None, missing: Optional[list] = None,
             extra: Optional[dict] = None) -> Signal:
        params = dict(self.params)
        if extra:
            params.update(extra)
        return Signal(setup_id=self.setup_id, teacher=self.teacher, trigger=None if trigger is None else float(trigger),
                      stop=None if stop is None else float(stop), exit_policy=self.exit_policy, horizon=self.horizon, evidence=list(self.evidence),
                      mechanism=self.mechanism, source=self.source, params=params, params_status=self.params_status, precedence=self.precedence,
                      breakout=self.breakout, note=note, missing=list(missing or []))

    def describe(self) -> dict:
        return dict(setup_id=self.setup_id, teacher=self.teacher, intended_states=list(self.intended_states),
                    intended_phases=None if self.intended_phases is None else list(self.intended_phases), mechanism=self.mechanism,
                    exit_policy=self.exit_policy, horizon=self.horizon, breakout=self.breakout, evidence=list(self.evidence), source=self.source,
                    params=dict(self.params), params_status=self.params_status, provisional=(self.params_status != MANUAL_PARAMS or self.source == DOC_ONLY),
                    cites_manual=bool(self.evidence), calibrated_to_manual=self.params_status == MANUAL_PARAMS,
                    precedence=self.precedence, disabled_reason=self.disabled_reason)


class TagWrap(Setup):
    """Wraps one build_setups.py tag (setups.json tags[sym] / plans). The nightly builder computes it; this only reads it."""
    tag: str = ''
    source = WRAPPED
    params_status = 'BUILDER'
    needs = ('tags',)

    def detect(self, s: StockCtx, m: MarketCtx) -> Optional[Signal]:
        plan = s.tags.get(self.tag)
        if not plan:
            return None
        pivot, stop = plan.get('pivot'), plan.get('stop')
        if pivot is None or stop is None or not (0 < stop < pivot):
            return None
        return self.fire(pivot, stop, s, note=f"builder plan state {plan.get('state')}, stop band {plan.get('band')}")


class ArchWrap(Setup):
    """Wraps one archetypes.py archetype (archetypes.json candidates). Invalidated / expired candidates never fire."""
    archetype: str = ''
    source = WRAPPED
    params_status = 'BUILDER'
    needs = ('arch',)

    def detect(self, s: StockCtx, m: MarketCtx) -> Optional[Signal]:
        for c in s.arch:
            if c.get('archetype') != self.archetype or c.get('state') in ('INVALIDATED', 'EXPIRED'):
                continue
            trig = (c.get('trigger') or {}).get('price')
            stp = (c.get('stop') or {}).get('price')
            if trig is None or stp is None or not (0 < stp < trig):
                return None
            return self.fire(trig, stp, s, note=f"archetype {c.get('status')} / {c.get('state')}")
        return None


# ---------------------------------------------------------------------------------------------------------------- indicators
def sma(x, n: int) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        cs = np.concatenate([[0.0], np.cumsum(x)])
        out[n - 1:] = (cs[n:] - cs[:-n]) / n
    return out


def ema(x, n: int) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    if len(x) == 0:
        return out
    a = 2.0 / (n + 1)
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = a * x[i] + (1 - a) * out[i - 1]
    return out


def true_range(h, l, c) -> np.ndarray:
    h, l, c = (np.asarray(a, dtype=float) for a in (h, l, c))
    prev = np.concatenate([[c[0]], c[:-1]]) if len(c) else c
    return np.maximum(h - l, np.maximum(np.abs(h - prev), np.abs(l - prev)))


def adr_pct(h, l, n: int = 20, end: Optional[int] = None) -> Optional[float]:
    """Average daily range in percent: mean of (high / low - 1) over n bars ending at index end (exclusive; None = today)."""
    h, l = np.asarray(h, float), np.asarray(l, float)
    e = len(h) if end is None else end
    if e < n or e > len(h):
        return None
    return float(np.mean(h[e - n:e] / l[e - n:e] - 1) * 100)


def mean_range_pct(h, l, c, n: int, end: int) -> Optional[float]:
    """Mean daily range as percent of close over bars [end-n, end)."""
    if end - n < 0:
        return None
    h, l, c = (np.asarray(a, float)[end - n:end] for a in (h, l, c))
    return float(np.mean((h - l) / c) * 100)


def dcr(o, h, l, c, i: int = -1) -> float:
    """Daily close range: where the close sits in the day's range, 0 = low, 1 = high (manual DCR)."""
    rng = h[i] - l[i]
    return float((c[i] - l[i]) / rng) if rng > 0 else 0.5


def vol_ratio(v, n: int = 20, special=None) -> Optional[float]:
    """Today's volume over the mean of the n sessions before today. With `special` (per-bar special-session flags) the prior n
    are NON-special sessions and a special today gives None (its volume is not comparable)."""
    if special is not None:
        if len(v) < n + 1 or special[-1]:
            return None
        import special_sessions as SS
        m = SS.tail_mean(v, special, len(v) - 1, n)
        if not (m > 0):
            return None
        return float(v[-1] / m)
    if len(v) < n + 1 or np.mean(v[-n - 1:-1]) <= 0:
        return None
    return float(v[-1] / np.mean(v[-n - 1:-1]))


def _special_of(s):
    """Per-bar special-session flags for a stock context (its session dates)."""
    import special_sessions as SS
    return SS.special_flags(s.dates)


def vtail(s, end: int, n: int) -> float:
    """Mean of the n most recent NON-special volumes before index `end` (replaces v[a:b].mean() with the special bars removed)."""
    import special_sessions as SS
    return SS.tail_mean(s.v, _special_of(s), end, n)


def vslice(s, lo: int, hi: int) -> float:
    import special_sessions as SS
    return SS.slice_mean(s.v, _special_of(s), lo, hi)


def vindex(s, idxs) -> float:
    import special_sessions as SS
    return SS.index_mean(s.v, _special_of(s), idxs)


def base_number(s: StockCtx) -> Optional[int]:
    """Base count since stage-2 ignition (1st, 2nd, ... base). Ignition = last SMA50 cross above SMA200 within 250 bars.
    A base breakout = close above the prior 20-bar high where that 20-bar range is at most 25% deep, 10+ bars after the last one.
    Returns None when no ignition is found (the weight is then not applied and the signal says so). PROVISIONAL definition."""
    c, h, l = s.c, s.h, s.l
    n = len(c)
    if n < 230:
        return None
    s50, s200 = sma(c, 50), sma(c, 200)
    ign = None
    for i in range(n - 1, max(n - 251, 201), -1):
        if s50[i] > s200[i] and s50[i - 1] <= s200[i - 1]:
            ign = i
            break
    if ign is None:
        return None
    count, last = 0, -999
    for j in range(ign + 20, n - 1):
        hh = h[j - 20:j].max()
        depth = (hh - l[j - 20:j].min()) / hh if hh > 0 else 1.0
        if c[j] > hh and depth <= 0.25 and j - last >= 10:
            count += 1
            last = j
    return count + 1


def base_weight(base_no: Optional[int], breakout: bool) -> tuple:
    """Conviction weight from the doc (PE plan / architecture doc section 3): 1st-2nd base 1.25, 3rd 0.75, 4th+ veto breakouts.
    Returns (weight, vetoed, label). Unknown base count = weight 1.0, labelled. Non-breakout 4th+ bases: weight 1.0 (doc silent)."""
    if base_no is None:
        return 1.0, False, 'base count unknown (no stage-2 ignition found): weight 1.0'
    if base_no <= 2:
        return 1.25, False, f'base {base_no}: weight 1.25'
    if base_no == 3:
        return 0.75, False, 'base 3: weight 0.75'
    if breakout:
        return 0.0, True, f'base {base_no}: breakout vetoed (4th+ base)'
    return 1.0, False, f'base {base_no}: non-breakout, weight 1.0 (doc silent on 4th+ non-breakouts)'


def count_true(arr) -> int:
    return int(np.count_nonzero(np.asarray(arr, dtype=bool)))


def week_key(date_str: str) -> tuple:
    d = dt.date.fromisoformat(date_str[:10])
    iso = d.isocalendar()
    return iso[0], iso[1]


def timing_from_clock(hhmm: Optional[str]) -> Optional[str]:
    """Filing clock time (IST, HH:MM) to the NSE timing class used by the results feed: During = 09:15-15:30, Pre = before 09:15,
    After = after 15:30. Checked against results_backfill.jsonl: every 'During' row's event_ts falls inside 09:15-15:30 IST."""
    if not hhmm or len(hhmm) < 5:
        return None
    t = hhmm[:5]
    if '09:15' <= t <= '15:30':
        return 'During'
    return 'Pre' if t < '09:15' else 'After'


def reaction_day_index(filing_date: Optional[str], timing: Optional[str], dates: list) -> Optional[int]:
    """NSE intraday-results timestamp rule (architecture doc section 2 Tier 2; manual UM-051 context).
    A filing made during market hours (09:15-15:30 IST) makes the filing day Day 0; a filing after the close makes the next session
    Day 0. Unknown timing is returned as None so the caller can flag it. PROVISIONAL (doc rule; not in the Umang manual)."""
    if not filing_date or filing_date[:10] not in dates:
        return None
    i = dates.index(filing_date[:10])
    t = (timing or '').lower()
    if t.startswith('during') or t.startswith('before') or t.startswith('pre'):
        return i
    if t.startswith('after') or t.startswith('post'):
        return i + 1 if i + 1 < len(dates) else None
    return None


def level_break(c, level: float) -> bool:
    """Today closed above a level that yesterday's close had not."""
    return c[-1] > level and c[-2] <= level


def make(base: type, **attrs) -> Setup:
    """Instance of a wrapper class built from attributes (one class per wrapped builder type or archetype)."""
    if issubclass(base, (TagWrap, ArchWrap)) and not attrs.pop('builder_thresholds_manual', False):
        attrs['params_status'] = 'BUILDER'
    name = ''.join(part.capitalize() for part in attrs['setup_id'].split('_')) + 'Wrap'
    return type(name, (base,), attrs)()
