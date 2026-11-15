#!/usr/bin/env python3
"""Price loader with the adjusted chain carried across missing sessions (15 Nov 2026; build-graph node LOAD_PANEL_CHAIN_FIX).

load_panel() has the same signature and returns the same Panel as stalk_core.load_panel, with AC, AO, AH, AL and lnc recomputed
by fix_chain; every other field is stalk_core's own (rng and cir are same-day ratios and do not change). The originals stay on the
panel as AC_orig, AO_orig, AH_orig, AL_orig, and P.chain_fixed is True.

WHY. stalk_core.load_panel builds the adjusted close backwards (AC[t] = AC[t+1] / (1 + RET[t+1]), or AC[t+1] across a corporate-action
day) only when the stock printed on t+1; after a session with no print the chain restarts at the raw close. A ratio across that gap
then misses a split or dividend in or right after it and depends on later files (audit 14 Nov 2026, git 9f40358: 198 of 3,123 stocks
have a gap, 7 with look-ahead inside a 250-session window). fix_chain chains from the next session that HAS a print, so a ratio between
two sessions depends only on the files between them: a store cut at t gives the same adjusted ratios as the full store.

WHY stalk_core IS NOT EDITED. Four forward-paper ledgers (paper_ledger.py, paper_ledger_asym.py, paper_ledger_who.py on stalk_core's
loader; paper_ledger_wave.py on this one) were frozen with their loader; changing the shared loader under them would change frozen
rules mid-test. They keep the loader they were frozen with until each lane is read. paper_ledger_wave.py's fingerprint includes the
source text of fix_chain below (through tools/research/chain_fix_rerun.py, which imports it from here): do not edit fix_chain.
Builders of what the owner sees (cloud_sync.py steps that are not frozen ledgers) import load_panel from here.
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stalk_core

PRICE_LOADER = "panel_fixed"
LOADER_NOTE = ("Prices now use the corrected loader (web/tools/panel_fixed.py): a split or dividend next to a day a stock did not trade "
               "is adjusted through that day instead of restarting, so no adjusted price depends on later files.")


def fix_chain(P):
    """recompute the adjusted arrays of panel P with the chain carried across missing sessions (in place; originals kept as *_orig)"""
    C, RET, CA = P.C, P.RET, P.CA; T, N = C.shape
    AC = np.full((T, N), np.nan)
    nAC, nRET, nCA = C[-1].copy(), RET[-1].copy(), CA[-1].copy()
    AC[-1] = C[-1]
    with np.errstate(invalid="ignore", divide="ignore"):
        for t in range(T - 2, -1, -1):
            fin = np.isfinite(C[t])
            nxt = np.where(nCA, nAC, nAC / (1 + nRET))
            AC[t] = np.where(fin, np.where(np.isfinite(nxt), nxt, C[t]), np.nan)
            nAC = np.where(fin, AC[t], nAC); nRET = np.where(fin, RET[t], nRET); nCA = np.where(fin, CA[t], nCA)
        F = AC / C
        P.AC_orig, P.AH_orig, P.AL_orig, P.AO_orig = P.AC, P.AH, P.AL, P.AO
        P.AC, P.AO, P.AH, P.AL = AC, P.O * F, P.Hh * F, P.L * F
        P.lnc = np.log(AC)
    P.chain_fixed = True
    return P


def load_panel():
    """stalk_core.load_panel with the adjusted chain carried across missing sessions (same environment knobs: BHAV, STALK_SINCE, STALK_UNTIL)"""
    return fix_chain(stalk_core.load_panel())
