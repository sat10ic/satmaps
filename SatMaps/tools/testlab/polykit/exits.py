"""Daily-bar exit simulator for archetypes.EXIT_VERSIONS legs (read-only use of archetypes; round 4: every version is simulable).

Per trade: entry = the day-1 open (E2). 1R = entry - stop (fill-based). Position = 1.0 at entry.
Per bar k (day k+1), in this order (stop-first on every bar):
  1. a trail exit decided on the previous close fills at this open (remaining position);
  2. stop: gap at the open from day 2 (k >= 1, open at or through the stop) fills at the open; otherwise a low through the stop fills
     at the stop. The stop may be the entry (breakeven) once armed;
  3. partial: the trigger is sold for `frac` of the INITIAL position when the high reaches it, filled at max(trigger, open):
       R2            entry + 2R
       R1_OR_5PCT    the nearer of entry + 1R and entry x 1.05
       R1_OR_SUPPLY  the nearer of entry + 1R and the first supply above entry (archetypes.first_supply on bars <= signal day)
     Taken only if the stop did not already exit this bar;
  4. breakeven: AFTER_PARTIAL arms once the partial is taken (stop = entry from the next bar); a number arms at entry + N R on a high;
  5. trims at the close, each once per trade, selling archetypes' fraction of the INITIAL position (capped at what remains):
       ADR_STRETCH   close >= EMA21 + PE_ADR_STRETCH x ADR
       EXT5          close >= EMA5 x (1 + PE_EXT5_PCT)
       BASE_EXT      close >= entry x (1 + PE_BASE_EXT_PCT)   (base extension measured from entry, as archetypes does)
  6. trail: the trail series (EMA10 / EMA21 / SMA50 / KALMAN, or SELECT resolved once at entry by archetypes.ma_respect_selector on
     bars <= signal day) and the close rule ONE / R55 / R81 set a pending exit for the next open;
  7. the hard close: any remainder exits at the close of the last bar.
Costs: buy rate x entry on the full position plus sell rate x fill price on each sold slice (tier costs, snipe_ledger.tier_costs).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
WEB_TOOLS = ROOT / "web" / "tools"
EPS = 1e-9
TRAILS = ("EMA10", "EMA21", "SMA50", "KALMAN", "SELECT")
PARTIALS = (None, "R2", "R1_OR_5PCT", "R1_OR_SUPPLY")
CLOSE_RULES = ("ONE", "R55", "R81")


def _archetypes():
    if str(WEB_TOOLS) not in sys.path:
        sys.path.insert(0, str(WEB_TOOLS))
    import archetypes  # noqa: WPS433
    return archetypes


def trim_frac(name: str) -> float:
    A = _archetypes()
    return {"ADR_STRETCH": A.PE_ADR_FRAC, "EXT5": A.PE_EXT5_FRAC, "BASE_EXT": A.PE_BASE_EXT_FRAC}[name]


def leg_support(leg: dict, close_rule: str) -> list:
    why = []
    if close_rule not in CLOSE_RULES:
        why.append(f"close rule {close_rule} unknown")
    if leg["partial"] not in PARTIALS:
        why.append(f"partial {leg['partial']} unknown")
    if leg["trail"] not in TRAILS:
        why.append(f"trail {leg['trail']} unknown")
    for t in leg["trims"]:
        if t not in ("ADR_STRETCH", "EXT5", "BASE_EXT"):
            why.append(f"trim {t} unknown")
    be = leg["be"]
    if be is not None and be != "AFTER_PARTIAL" and not isinstance(be, (int, float)):
        why.append(f"breakeven {be} unknown")
    return why


def version_support(version_id: str) -> dict:
    """{'CHOPPY': [reasons], 'EXPANDING': [reasons]} for one archetypes.EXIT_VERSIONS id. Empty lists = simulable."""
    A = _archetypes()
    if version_id not in A.EXIT_VERSIONS:
        raise KeyError(f"unknown exit version {version_id!r}")
    v = A.EXIT_VERSIONS[version_id]
    return {st: leg_support(v[st], v["close_rule"]) for st in ("CHOPPY", "EXPANDING")}


def leg_for(version_id: str, router: str) -> dict:
    A = _archetypes()
    v = A.EXIT_VERSIONS[version_id]
    if router not in ("CHOPPY", "EXPANDING"):
        raise ValueError(f"router {router!r}")
    why = leg_support(v[router], v["close_rule"])
    if why:
        raise NotImplementedError(f"{version_id}/{router} not simulable: " + "; ".join(why))
    return dict(v[router], close_rule=v["close_rule"])


def _trail_array(leg, trails, choice, M, K):
    if leg["trail"] != "SELECT":
        return trails[leg["trail"]]
    if choice is None:
        raise ValueError("SELECT leg needs the per-trade choice (archetypes.ma_respect_selector at entry)")
    out = np.full((M, K), np.nan)
    for name in ("EMA10", "EMA21", "SMA50", "KALMAN"):
        rows = np.flatnonzero(np.asarray(choice, dtype=object) == name)
        if rows.size:
            out[rows] = trails[name][rows]
    return out


def simulate_leg(leg: dict, entry, ref, stop, adr, cb, cs, O, H, L, C, trails: dict, hard_k: int,
                 supply=None, choice=None):
    """Vectorised over M trades with one leg. entry = fill price; ref is recorded by callers (not used for R); stop; adr per trade.
    trails: {'EMA5','EMA10','EMA21','SMA50','KALMAN'}: (M,K) forward arrays. supply: (M,) first supply above entry or NaN.
    choice: (M,) object array of trail names for SELECT. Returns netR, grossR and per-trade exit kind / day."""
    entry, stop, adr, cb, cs = (np.asarray(x, dtype=float) for x in (entry, stop, adr, cb, cs))
    O, H, L, C = (np.asarray(x, dtype=float) for x in (O, H, L, C))
    M, K = O.shape
    risk = entry - stop
    base = np.isfinite(risk) & (risk > 0)
    alive = base.copy()
    censored = np.zeros(M, dtype=bool)
    rem = np.where(alive, 1.0, 0.0)
    sp = stop.copy()
    realised = np.zeros(M)
    sold_cost = np.zeros(M)
    xk = np.zeros(M, dtype=np.int8)
    xday = np.zeros(M, dtype=np.int16)
    partial_done = np.zeros(M, dtype=bool)
    trim_done = {t: np.zeros(M, dtype=bool) for t in leg["trims"]}
    trim_taken = np.zeros(M, dtype=bool)
    pend = np.zeros(M, dtype=bool)
    be_arm = np.zeros(M, dtype=bool)
    lead = leg["partial"]
    frac = float(leg["frac"]) if lead else 0.0
    if lead == "R2":
        pt = entry + 2.0 * risk
    elif lead == "R1_OR_5PCT":
        pt = np.minimum(entry + risk, entry * 1.05)
    elif lead == "R1_OR_SUPPLY":
        sup = np.full(M, np.nan) if supply is None else np.asarray(supply, dtype=float)
        pt = np.where(np.isfinite(sup) & (sup > entry), np.minimum(entry + risk, sup), entry + risk)
    else:
        pt = np.full(M, np.nan)
    be = leg["be"]
    be_num = float(be) if isinstance(be, (int, float)) else None
    trail = _trail_array(leg, trails, choice, M, K)
    ema5 = trails.get("EMA5")
    ema21 = trails.get("EMA21")

    def _sell(m, px, k, kind, qty):
        nonlocal realised, sold_cost
        m = m & alive
        q = np.where(m, np.minimum(qty, rem), 0.0)
        pxv = np.where(m, np.broadcast_to(px, (M,)), entry)
        realised = realised + q * (pxv - entry)
        sold_cost = sold_cost + q * cs * pxv
        rem[:] = rem - q
        closed = m & (rem <= EPS)
        xk[closed] = kind
        xday[closed] = k + 1
        alive[closed] = False
        return m

    for k in range(K):
        o, h, l, c = O[:, k], H[:, k], L[:, k], C[:, k]
        if k >= 1:
            _sell(alive & pend & np.isfinite(o), o, k, 4, rem.copy())
            _sell(alive & np.isfinite(o) & (o <= sp + EPS), o, k, 2, rem.copy())
        missing = alive & ~(np.isfinite(o) & np.isfinite(h) & np.isfinite(l) & np.isfinite(c))
        censored |= missing
        alive[missing] = False  # no fabricated exit on a missing or suspended bar
        _sell(alive & (l <= sp + EPS), sp, k, 1, rem.copy())
        if lead is not None and frac > 0:
            tgt_hit = alive & ~partial_done & (h >= pt - EPS)
            _sell(tgt_hit, np.maximum(pt, o), k, 5, np.full(M, frac))
            partial_done |= tgt_hit
            if be == "AFTER_PARTIAL":
                be_arm |= tgt_hit
        if be_num is not None:
            arm = alive & (h >= entry + be_num * risk - EPS)
            sp = np.where(arm, np.maximum(sp, entry), sp)
        if be == "AFTER_PARTIAL":
            sp = np.where(be_arm & alive, np.maximum(sp, entry), sp)
        for name in leg["trims"]:
            done = trim_done[name]
            if name == "ADR_STRETCH" and ema21 is not None:
                cond = alive & ~done & (c >= ema21[:, k] + _archetypes().PE_ADR_STRETCH * adr)
            elif name == "EXT5" and ema5 is not None:
                cond = alive & ~done & (c >= ema5[:, k] * (1 + _archetypes().PE_EXT5_PCT / 100.0))
            elif name == "BASE_EXT":
                cond = alive & ~done & (c >= entry * (1 + _archetypes().PE_BASE_EXT_PCT / 100.0))
            else:
                continue
            _sell(cond, c, k, 5, np.full(M, trim_frac(name)))
            done |= cond
            trim_taken |= cond
        if k < K - 1 and k >= 1:
            below = c < trail[:, k]
            if leg["close_rule"] == "ONE":
                pend = alive & below
            else:
                pb = C[:, k - 1] < trail[:, k - 1]
                if leg["close_rule"] == "R55":
                    pend = alive & below & pb
                else:
                    pend = alive & below & pb & (c < L[:, k - 1])
        elif k < K - 1:
            pend = np.zeros(M, dtype=bool)
    rest = alive.copy()
    _sell(rest, C[:, K - 1], K - 1, 6, rem.copy())
    with np.errstate(all="ignore"):
        grossR = realised / risk
        netR = (realised - cb * entry - sold_cost) / risk
    netR = np.where(base & ~censored, netR, np.nan)
    grossR = np.where(base & ~censored, grossR, np.nan)
    return dict(netR=netR, grossR=grossR, exit_kind=xk, exit_day=xday, partial_taken=partial_done, trim_taken=trim_taken,
                remaining_at_end=rem, censored=censored)
