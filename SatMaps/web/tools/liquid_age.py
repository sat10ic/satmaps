#!/usr/bin/env python3
"""Liquid age of every stock-evening (16 Nov 2026): a guard for first-entry studies and forward reads.

A stock's LIQUID AGE on evening t = the number of evenings BEFORE t on which it was in the liquid list (explosion_core.universe_mask:
stalk_core.score_day's liquid mask, i.e. 20-session median turnover of Rs 5 crore or more with 63 sessions of prices, minus the
asym_core fund screens, raw close at least Rs 20). Evening t itself does not count. A stock with liquid age under SEASONED_AT (20) is
"newly liquid" on t; 20 or more is "seasoned". This is the definition the group-strength audit used for its contamination test
(tools/research/rs_group_audit.py: `ever[t] < 20`, "fewer than 20 evenings in the liquid list before evening t";
design/data/rs_group_audit_extra.json, newly_liquid.definitions.first_20_liquid_evenings).

Why it matters (design/STUDY_METHOD_ADDENDUM_2026-11-16.md): a rule that counts a stock's first evening in a pool over-samples stocks that
have just joined the list, and those have usually already run. Every future first-entry study reports the newly-liquid share of its
entries and a seasoned-versus-seasoned control.

The age counts only evenings the panel holds from T_LO on (the first evening score_day can score); on a longer store the age of an old
stock is larger, but whether it is under 20 changes only for stocks that joined within the first 20 listed evenings of the shorter store.
No look-ahead of its own: the age on t counts only evenings before t, and score_day's liquid mask is the same on a store cut at t
(checked on cuts at 2025-09-15 and 2026-06-01). The one exception is inherited from the frozen asym_core.fund_symbol_mask, a
whole-store fund label: on the 2026-06-01 cut it changed 21 cells for two fund-like symbols (BANKBETA, SILVER360), no ordinary stock.

Usage:
    import panel_fixed, liquid_age
    P = panel_fixed.load_panel()
    U = liquid_age.liquid_list(P)          # (T, N) bool, one score_day per evening (about a minute on the cloud store)
    AGE = liquid_age.liquid_age(U)         # (T, N) int
    liquid_age.seasoned(AGE)               # (T, N) bool, AGE >= 20
Test: python web/tools/test_liquid_age.py
"""
import warnings
import numpy as np

SEASONED_AT = 20
T_LO = 62           # score_day needs 63 sessions of prices (the audit's score_all(P, 62))


def liquid_list(P, t_lo=T_LO):
    """(T, N) bool: in the liquid list on each evening (explosion_core.universe_mask on stalk_core.score_day); False before t_lo or
    where score_day returns None"""
    import explosion_core as X
    from stalk_core import score_day
    U = np.zeros((P.T, P.N), bool)
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore", RuntimeWarning)
        for t in range(t_lo, P.T):
            S = score_day(P, t)
            if S is not None:
                U[t] = X.universe_mask(P, t, S)
    return U


def liquid_age(U):
    """(T, N) int: evenings in the list strictly before each evening (row t counts rows 0..t-1)"""
    U = np.asarray(U, bool)
    out = np.zeros(U.shape, int)
    if U.shape[0] > 1:
        out[1:] = np.cumsum(U[:-1], axis=0)
    return out


def seasoned(age, k=SEASONED_AT):
    """True where the stock had been in the list on k or more evenings before"""
    return np.asarray(age) >= k


def age_of(AGE, dates, syms, sym, date):
    """liquid age of one stock-evening, or None when the symbol or the evening is not in the panel"""
    try:
        t = [str(d) for d in dates].index(str(date))
        j = [str(x) for x in syms].index(str(sym))
    except ValueError:
        return None
    return int(AGE[t, j])
