"""Theme-rotation tells: the early signals and the exit modes the Cluster Radar does not give.

Why: sugar / dairy / tea stocks moved together and SatMaps neither flagged the cluster early nor said when to exit
(design/EDGE_ENGINE_DESIGN_2026-10-26.md section 13; critique doc sections 2C, 12, 15). cluster_radar.py says WHICH group is anomalous;
this module says whether the theme's breakouts hold (FADE_PRONE / TRENDING), whether breadth just thrust, who leads and who only sympathises,
where each member sits in the relay, whether members are co-coiling BEFORE the move, and which exit mode a stock should read from its theme
(FAST when the theme is fade-prone or rolling over, TIGHTEN when it is only easing).

Membership is never redefined: it comes from cluster_radar.Radar._static_groups (sub-industry lens + super-theme lens, config/super_themes.json).
Prices come from regime.load_frames / regime.panel (bhav_store memmaps). ADR is adr.adr20_pct. Delivery value (DELIV_QTY x AVG_PRICE) comes from
cluster_radar.load_sessions (the memmaps do not carry it). Catalysts come from web/public/data/in_play.json when it is for the same session.

Past data only: every number at session t uses rows <= t. The only forward-looking array is `up5` (did the close 5 sessions later hold above this
close); it is read only for breakout days d <= t-5 (see follow_through), so it never reaches past t.

Run (from SatMaps):  <python> web/tools/theme_tells.py                         -> web/public/data/theme_tells.json
                     <python> web/tools/theme_tells.py --session 2026-10-16    -> as of that session
                     <python> web/tools/theme_tells.py --replay 2026-10-08 2026-10-23  -> first-fire table for the sugar/dairy/tea themes, writes nothing
NOT wired into refresh_all.

EVERY threshold below is PROVISIONAL - untested. Only followThroughRate has evidence (pooled IC t 2.96, design/data/factor_ic_2026-10-26_v2.md).
co_coil had IC ~0 in that study, so coCoil (and PRE_ROTATION, which needs it) is flagged low-evidence.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys
import warnings
from types import SimpleNamespace
from typing import Optional

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))                    # SatMaps/
DATA_DIR = os.path.join(ROOT, "web", "public", "data")
OUT_DEFAULT = os.path.join(DATA_DIR, "theme_tells.json")
IN_PLAY = os.path.join(DATA_DIR, "in_play.json")

import adr as ADR                                                          # noqa: E402
import regime as R                                                         # noqa: E402
from atomic_io import write_json_atomic                                    # noqa: E402
import cluster_radar as CR                                                 # noqa: E402
import footprint as F                                                      # noqa: E402  DCR / LS / dvz kernel (the one implementation)

SCHEMA = 1
# =========================================================== constants - ALL PROVISIONAL - untested
# --- universe (reused from cluster_radar so the member set is the same one the radar scores)
LIQ_MIN_LACS = CR.LIQ_MIN_LACS              # Rs 1 Cr 20d median turnover to count as a liquid member
LIQ_WINDOW = CR.LIQ_WINDOW
LIQ_MIN_OBS = CR.LIQ_MIN_OBS
FUND_MAX_MEDIAN_RANGE = CR.FUND_MAX_MEDIAN_RANGE
MIN_MEMBERS = CR.MIN_LIQUID_RANKED          # a theme needs >= 5 liquid members to get tells (1-2 stock "themes" were the sugar-case failure)
# --- data shape
LOAD_SESSIONS = 330                         # PROVISIONAL - untested: panel rows loaded (SMA50 + 63d RS + 60d ADR/FT history + RRG window)
DQ_SESSIONS = 100                           # PROVISIONAL - untested: sessions of raw bhavcopy parsed for delivery value
SPLIT_LO, SPLIT_HI = 0.55, 1.80             # same corporate-action band as adr.py / build_theme_matrix.corporate_action_suspect
# --- 1 follow-through
BREAKOUT_LOOKBACK = 20                      # PROVISIONAL - untested: close above the prior 20-session high
FT_WINDOW = 60                              # PROVISIONAL - untested: breakouts in the last 60 sessions
FT_HOLD = 5                                 # PROVISIONAL - untested: still above the breakout close 5 sessions later
FT_FADE_RATE, FT_TREND_RATE, FT_MIN_N = 0.35, 0.60, 8   # PROVISIONAL - untested
# --- 2 breadth thrust
EMA_BREADTH = 20
THRUST_LO, THRUST_HI, THRUST_WINDOW = 0.25, 0.75, 5     # PROVISIONAL - untested: <= 25% to >= 75% within 5 sessions
THRUST_MEMORY = 5                           # PROVISIONAL - untested: a thrust stays "recent" for 5 sessions
SMALL_N = 10                                # fewer members: show k/n and require a change of more than 1 member
SMALL_N_MIN_STEP = 1
# --- 3/4 rank and roles
RS_WINDOW = 63                              # PROVISIONAL - untested: RS = compounded 63-session return, ranked inside the theme
RANK_DELTA = 5
ALPHA_TOP = 2                               # PROVISIONAL - untested: ranks 1-2 (critique 12B) with above-theme-median turnover
SPIKE_ADR = 1.5
# --- 5 stage
STAGE_BREAK_HOLD = 10                       # PROVISIONAL - untested: a breakout in the last 10 sessions that still holds = BROKE_OUT
COIL_BELOW_PIVOT_ADR = 0.5                  # critique 15 stage 2: coiling 0 to -0.5 ADR below the pivot
TREND_SMA = 50                              # PROVISIONAL - untested: BROKEN = below the 50-session average (critique says 200; most rows lack 200 clean bars)
EMA_STAGE = 21
# --- 6/7 co-coil, RRG
COIL_DAYS, COIL_ADR = 5, 1.5                # PROVISIONAL - untested; LOW EVIDENCE (co_coil IC ~0)
PRE_ROT_COIL_SHARE = 0.40
PRE_ROT_HEADING = (0.0, 90.0)
RRG_ROWS, RRG_BENCH_WINDOW, RRG_TAIL, RRG_MIN_MEMBERS = 60, 14, 10, 4   # same as build_theme_matrix.compute_rrg (window 14, tail 10, >= 4 members)
# --- 8 early turn
ET_W15 = 0.6                                # PROVISIONAL - untested: weight on the 15-day excess; 60-day gets 0.4
ET_SHORT, ET_LONG = 15, 60
# --- 10 silent surge
SURGE_MULT = 1.5
SURGE_ADR_DAYS = 60
SURGE_UP_BREADTH = 0.60
SURGE_MKT_FLAT = 0.001                      # PROVISIONAL - untested: market median return <= +0.1% counts as flat
SURGE_LOOKBACK = 5                          # PROVISIONAL - untested: report a surge seen in the last 5 sessions
DZ_LOOKBACK, DZ_MIN_PRIOR, DZ_MIN_MEMBERS = 60, 20, 3
NOT_CATALYST = ("NEW_52W_HIGH",)            # technical event, not an own catalyst
# --- 11 exit pressure. A hot theme that is ending must change the exit its members read.
# Every sign is the theme versus the market. A theme that was not hot in the last 20 sessions gets NONE
# (a market-wide flush must not look like 50 themes rolling over at once).
# Heading uses the same atan2 degrees as rrg_theme (-180..180). The 180-270 band is that angle on a 0-360 circle,
# so -180..-90 (left and down: ratio and momentum both falling). It is not a second tuning of the angle.
EXIT_HEAD_LO, EXIT_HEAD_HI = 180.0, 270.0   # PROVISIONAL - untested
EXIT_BREADTH_PEAK = 10                      # PROVISIONAL - untested: sessions in the breadth peak, theme and market use the same window
EXIT_BREADTH_EXCESS_PTS = 20                # PROVISIONAL - untested: theme EMA20-breadth drop must exceed the liquid universe's drop by this many points
EXIT_RRG_HOT_SESSIONS = 15                  # PROVISIONAL - untested: RRG exit counts only if the theme was LEADING or IMPROVING in this many sessions
EXIT_FT_RECENT = 20                         # PROVISIONAL - untested: recent follow-through window for this exit sign
EXIT_FT_BASE = FT_WINDOW                    # PROVISIONAL - untested: that rate is a drop only against the theme's own rate over this window (60)
EXIT_LEADER_SESSIONS = 3                    # PROVISIONAL - untested: leader return versus the market median over this many sessions
EXIT_LEADER_ADR = 1.0                       # PROVISIONAL - untested: underperformance of at least this many ADRs
EXIT_HOT_SESSIONS = 20                      # PROVISIONAL - untested: exit pressure applies only if the theme was hot in this many sessions
EXIT_FT_MIN_DROP = 0.10                     # PROVISIONAL - untested: follow-through sign needs the recent rate >= 10 points below the theme's own 60-day rate
EXIT_HYST_SESSIONS = 5                      # PROVISIONAL - untested: raw states replayed this far back to settle the two-session hysteresis
EXIT_FLUSH_NOTE = "market-wide flush: exits judged vs market"

# --- 12 next-day ignition tells (wave 4 job B; spec 5.1 items 1-2). DISPLAY ONLY: never a gate, never an ACT input.
FP_SESSIONS = 140                           # raw bhavcopy sessions parsed for the per-member footprint (60 z-score + 63 rsFp + replay window)
LSB_DCR = 0.65                              # PROVISIONAL - untested: member closed in the top 35% of its day's range ...
LSB_LS_ADR = 0.15                           # PROVISIONAL - untested: ... closing VWAP (15:00-15:30) at least 0.15 ADR above the day VWAP ...
LSB_DVZ = 0.5                               # PROVISIONAL - untested: ... on delivery value at least 0.5 z above its own 60-session norm
LSB_IGNITE = 0.50                           # PROVISIONAL - untested: share of members that must pass all three to call a basket ignition
LSB_MIN_N = 5                               # PROVISIONAL - untested: members with a measurable footprint needed to judge at all
LEAD_RS63_PCT = 80.0                        # PROVISIONAL - untested: leader RS63 percentile in the liquid universe
LEAD_RET_ADR = 1.5                          # PROVISIONAL - untested: leader day return in ADR
LEAD_DVZ = 1.5                              # PROVISIONAL - untested: leader delivery z
LEAD_DCR = 0.70                             # PROVISIONAL - untested: leader closing range
PEER_RSFP = 0.45                            # PROVISIONAL - untested: share of a peer's 63-day excess earned on buying days (rs_quality.rs_fp)
PEER_COIL3_ADR = 1.2                        # PROVISIONAL - untested: peer 3-day high-low span in ADR (features.compression coil3)
PEER_NEAR_HIGH_ADR = 1.0                    # PROVISIONAL - untested: peer close within this many ADR of its 10-session high
PEER_HIGH_DAYS = 10                         # PROVISIONAL - untested
MIN_COILED_PEERS = 2                        # PROVISIONAL - untested: coiled peers needed for the handshake
RSFP_WINDOW = 63                            # rs_quality.RSFP_WINDOW (same 63-session window)
BASKET_CHIP = "Basket ignition today: big buyers lifted most of this group's closes (1–3 day follow-through window)"

EVIDENCE = {
    "followThroughRate": "PROMISING (IC t 2.96 pooled)",
    "breadthThrust": "UNTESTED", "rankDelta5": "UNTESTED", "role": "UNTESTED", "stage": "UNTESTED",
    "laggardSpikeVeto": "UNTESTED", "coCoil": "UNTESTED (low evidence: co_coil IC ~0 in the factor study)",
    "preRotation": "UNTESTED (depends on coCoil, low evidence)", "earlyTurnTailwind": "UNTESTED",
    "exitMode": "UNTESTED", "exitPressure": "UNTESTED", "silentSurge": "UNTESTED",
    "themeLsBreadth": "UNTESTED (display only, never a gate)", "basketIgnition": "UNTESTED (display only, never a gate)",
    "leaderFiredPeersCoiled": "UNTESTED (display only, never a gate)", "coiledSympathyPeers": "UNTESTED (display only, never a gate)",
}

DEFS = {
    "followThroughRate": "Of the breakouts (a close above the prior 20-session high, first day of a run) by this theme's members in the last 60 sessions, "
                         "the share that were still above the breakout close 5 sessions later. Under 35% with at least 8 breakouts = FADE_PRONE "
                         "(buy pullbacks, never breakout highs); over 60% = TRENDING (breakouts hold). Fewer than 8 breakouts = INSUFFICIENT.",
    "breadthThrust": "Share of members above their 20-day average jumped from 25% or less to 75% or more within 5 sessions. Themes with fewer than 10 members "
                     "show k/n and the jump must be more than 1 member.",
    "rankDelta5": "How many places a member climbed (+) or fell (-) in the theme's strength ranking (63-day return) over the last 5 sessions.",
    "role": "ALPHA_LEADER = top 2 by strength and trades more than the theme's median member. CHALLENGER = rest of the stronger half. "
            "SYMPATHY_LAGGARD = weaker half.",
    "laggardSpikeVeto": "True for a laggard that jumped more than 1.5 ADR on a day the theme was up, with no catalyst of its own on file. "
                        "Such spikes are usually liquidity traps. catalystChecked says whether in_play.json covered that session.",
    "stage": "BROKE_OUT = closed above its prior 20-day high in the last 10 sessions and still holds that close. COILING = within 0.5 ADR below that high. "
             "PULLING_BACK = above the 50-day average but neither. BROKEN = below the 50-day average.",
    "coCoil": "Share of members whose last-5-day high-low range is at most 1.5 ADR (tight). LOW EVIDENCE: the factor study found no edge in it.",
    "preRotation": "True when the theme sits in the IMPROVING quadrant of the relative rotation graph, heading between 0 and 90 degrees "
                   "(turning up and right), and at least 40% of members are co-coiling.",
    "earlyTurnTailwind": "15-day excess return over the market blended 60/40 with the 60-day excess, so a theme that is negative over 60 days but turning up still scores.",
    "exitMode": "How a stock should be exited, read from its theme. FAST = the theme is fade-prone, or exit pressure is ROLLING_OVER: "
                "take profits fast (fade-prone: T1 at +1R, time stop day 3; rolling over: tighten the stop to the 10-day average). "
                "TIGHTEN = exit pressure is EASING (one of the four exit signs). "
                "LET_RUN = TRENDING, breadth just thrust, and exit pressure is NONE. NORMAL otherwise.",
    "exitPressure": "NONE, EASING, or ROLLING_OVER from four past-only signs, and only if the theme was hot in the last 20 sessions "
                    "(a breadth thrust, pre-rotation, a silent surge, RRG LEADING, or Cluster Radar ACTIVE/EMERGING on a date already in the past). "
                    "RRG counts when the tail moved LEADING to WEAKENING and the theme is still WEAKENING, and it was LEADING or IMPROVING within 15 sessions. "
                    "A down-left heading alone does not count. "
                    "Breadth counts when the share above the 20-day average falls from its 10-session peak by at least 20 points more than the liquid universe over the same window. "
                    "Follow-through counts only on a material drop: the last-20-session rate at least 10 points below the theme's own 60-session rate, with at least 8 recent breakouts (a 1-2 point dip is noise). "
                    "The leader counts when its 3-session return trails the market median by 1 ADR or more. "
                    "Two or more signs = ROLLING_OVER, one = EASING; a theme that was not hot = NONE. "
                    "Hysteresis: the state changes only after two consecutive sessions read the same raw state, so one-day EASING / NONE flapping never reaches a stock. "
                    "rawState is today's raw reading, on is its sign count, changed marks the session the settled state moved. "
                    "Under 10 members, the breadth drop must be more than 1 member. "
                    "On a FLUSH day the same relative signs count, and the note says exits are judged versus the market.",
    "silentSurge": "The theme's median member return is at least 1.5x the theme's 60-day average daily move, on a day the market is flat or down, with at least 60% "
                   "of members up and delivery value above normal. Someone is buying the theme quietly.",
    "themeLsBreadth": "Share of the theme's liquid members that closed strong on real buying: closing range at least 0.65, the 15:00-15:30 closing VWAP "
                      "at least 0.15 ADR above the day VWAP, and delivery value at least 0.5 z above its own 60-day norm. Only members whose footprint can be "
                      "measured count (n); fewer than 5 measurable = not judged.",
    "basketIgnition": "True when themeLsBreadth is 0.50 or more with at least 5 measurable members: big buyers lifted most of the group's closes today. "
                      "Display only, with a 1-3 day follow-through window. None = fewer than 5 members could be measured. Not a gate.",
    "leaderFiredPeersCoiled": "The theme's #1 member by 63-day strength (RS63 percentile 80 or more) broke out today (day return 1.5 ADR or more, delivery z 1.5 or more, "
                              "closing range 0.70 or more) AND at least 2 other members are coiled: 3-day span 1.2 ADR or less, within 1.0 ADR of their 10-day high, "
                              "and at least 45% of their 63-day excess earned on buying days.",
    "coiledSympathyPeers": "Those coiled peers, each with a plain-English reason. Empty unless the leader fired and at least 2 peers are coiled.",
    "bellwether": "The theme's top-ranked ALPHA_LEADER. holds = it is above its 21-day average and not BROKEN. Challengers are only actionable while it holds.",
}


# =========================================================== helpers
def _r(x, nd=2):
    if x is None:
        return None
    try:
        if isinstance(x, (float, np.floating)) and not math.isfinite(float(x)):
            return None
        return round(float(x), nd)
    except (TypeError, ValueError):
        return None


def _nanmed(x):
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    return float(np.median(x)) if x.size else None


def _rank_desc(vals):
    """1 = highest; ties share the better rank. NaN -> 0 (unranked)."""
    v = np.asarray(vals, dtype=float)
    out = np.zeros(len(v), dtype=int)
    ok = np.isfinite(v)
    for i in np.where(ok)[0]:
        out[i] = 1 + int((v[ok] > v[i]).sum())
    return out


# =========================================================== membership (reused, never redefined)
def groups(tax, themes, syms, etfs=()):
    """{gid: dict(lens, name, members[])} for the sub-industry and super-theme lenses, built by cluster_radar.Radar._static_groups itself."""
    shim = CR.Radar.__new__(CR.Radar)
    shim.u = SimpleNamespace(tax=tax, etfs=set(etfs))
    shim.S = {s: None for s in syms}
    shim.themes = themes
    shim.warn = []
    g = shim._static_groups()
    out = {}
    for lens in ("sub", "super"):
        for gid, v in g[lens].items():
            out[gid] = dict(lens=lens, name=v["name"], members=list(v["members"]))
    return out, shim.warn


# =========================================================== data
class Data:
    """Session-aligned arrays (rows ascending). Everything derived here is causal except `up5` (see module doc)."""

    def __init__(self, frames, tax, themes, dvv=None, etfs=None, dq_dates=None, fp_sessions=None, fp_inject=None):
        if etfs is None:
            etfs = R.etf_symbols()
        if etfs is None:
            raise R.RegimeInputError("NSE_ETF_list.csv missing or empty: the ETF exclusion cannot be applied")
        P = R.panel(frames, etf=etfs, max_rows=None)
        self.dates, self.syms = P.dates, [str(s) for s in P.syms]
        self.ix = {s: k for k, s in enumerate(self.syms)}
        self.C, self.H, self.L, self.T = P.close, P.high, P.low, P.turn
        n, m = self.C.shape
        self.n, self.m = n, m
        up = {str(e).strip().upper() for e in etfs}
        self.is_etf = np.array([s.upper() in up for s in self.syms])
        # corporate-action-guarded adjusted close chain (a bar outside the band contributes a 0% return: it is a scale break, not a move)
        Cdf = pd.DataFrame(self.C)
        prev = Cdf.ffill().shift(1)
        ratio = (Cdf / prev).to_numpy()
        with np.errstate(all="ignore"):
            brk = (ratio <= SPLIT_LO) | (ratio >= SPLIT_HI)
        ret = np.where(np.isfinite(ratio) & ~brk, ratio - 1.0, 0.0)
        ret[~np.isfinite(self.C)] = 0.0
        first = np.array([self.C[np.isfinite(self.C[:, j]), j][0] if np.isfinite(self.C[:, j]).any() else np.nan for j in range(m)])
        A = np.cumprod(1.0 + ret, axis=0) * first[None, :]
        A[~np.isfinite(self.C)] = np.nan
        self.A = A
        k = np.where(np.isfinite(self.C) & (self.C > 0), A / self.C, np.nan)
        self.AH, self.AL = self.H * k, self.L * k
        self.R1 = np.full((n, m), np.nan)
        pa = pd.DataFrame(A).ffill().shift(1).to_numpy()
        with np.errstate(all="ignore"):
            self.R1 = np.where(np.isfinite(A) & np.isfinite(pa) & (pa > 0), A / pa - 1.0, np.nan)
        dA = pd.DataFrame(A)
        self.ema20 = dA.ewm(span=EMA_BREADTH, adjust=False).mean().to_numpy()
        self.ema21 = dA.ewm(span=EMA_STAGE, adjust=False).mean().to_numpy()
        self.sma50 = dA.rolling(TREND_SMA, min_periods=int(TREND_SMA * 0.9)).mean().to_numpy()
        piv = pd.DataFrame(self.AH).rolling(BREAKOUT_LOOKBACK, min_periods=int(BREAKOUT_LOOKBACK * 0.75)).max().shift(1).to_numpy()
        self.pivot = piv
        with np.errstate(all="ignore"):
            self.B = np.isfinite(A) & np.isfinite(piv) & (A > piv)
        self.NB = self.B.copy()
        self.NB[1:] &= ~self.B[:-1]
        self.up5 = np.zeros((n, m), dtype=bool)               # forward-looking by design: read only for d <= t - FT_HOLD
        with np.errstate(all="ignore"):
            self.up5[:-FT_HOLD] = A[FT_HOLD:] > A[:-FT_HOLD]
        self.has5 = np.zeros((n, m), dtype=bool)
        self.has5[:-FT_HOLD] = np.isfinite(A[FT_HOLD:]) & np.isfinite(A[:-FT_HOLD])
        # delivery value (Rs, DELIV_QTY x AVG_PRICE): the memmaps do not carry it. dvv = {date: {sym: value}}
        self.DV = np.full((n, m), np.nan)
        di = {d: i for i, d in enumerate(self.dates)}
        self.dq_rows = 0
        for d, row in (dvv or {}).items():
            i = di.get(d)
            if i is None:
                continue
            self.dq_rows += 1
            for s, v in row.items():
                j = self.ix.get(s)
                if j is not None and v is not None and v > 0:
                    self.DV[i, j] = v
        with np.errstate(all="ignore"):
            self.LDV = np.where(self.DV > 0, np.log(self.DV), np.nan)
        self.groups, self.group_warn = groups(tax, themes, self.syms, etfs)
        self._elig, self._adr, self._mkt, self._rrg_cache = {}, {}, {}, {}
        self.regime_by_date = {}                                          # filled by load_data from regime.py; empty in synthetic panels
        # per-member footprint source for the ignition tells: raw bhavcopy sessions [(date, {sym: footprint.Bar})] (load_data), and/or
        # fp_inject {(sym, date): dict(dcr, ls, dvz, retAdr, ret, cls)} (synthetic tests). Neither = ignition tells are not measurable.
        self.date_ix = {d: i for i, d in enumerate(self.dates)}
        self.fp_days = list(fp_sessions or [])
        self.fp_dates = [d for d, _ in self.fp_days]
        self.fp_ix = {d: i for i, d in enumerate(self.fp_dates)}
        self.fp_inject = dict(fp_inject or {})
        self._fp_prep, self._fp, self._rs63pct = {}, {}, {}

    # ---- universe
    def eligible(self, t):
        """(bool mask, median turnover of the prior 20 sessions) at row t: >= Rs 1 Cr, >= 15 prints, not an ETF, not fund-like, bar present."""
        if t not in self._elig:
            lo = max(0, t - LIQ_WINDOW)
            w = self.T[lo:t]
            with np.errstate(all="ignore"), warnings.catch_warnings():
                warnings.simplefilter("ignore")
                med = np.nanmedian(w, axis=0) if len(w) else np.full(self.m, np.nan)
                rg = (self.H[lo:t] - self.L[lo:t]) / self.C[lo:t] * 100.0
                mr = np.nanmedian(rg, axis=0) if len(w) else np.full(self.m, np.nan)
            obs = np.isfinite(w).sum(axis=0)
            fund = np.isfinite(mr) & (mr < FUND_MAX_MEDIAN_RANGE)
            ok = (obs >= LIQ_MIN_OBS) & np.isfinite(med) & (med >= LIQ_MIN_LACS) & ~fund & ~self.is_etf & np.isfinite(self.R1[t])
            self._elig[t] = (ok, med)
        return self._elig[t]

    def mkt_ret(self, s):
        """Market median daily return at row s (liquid universe that day), or None."""
        if s not in self._mkt:
            ok, _ = self.eligible(s)
            self._mkt[s] = _nanmed(self.R1[s][ok]) if s >= LIQ_WINDOW else None
        return self._mkt[s]

    def fp_at(self, j, t):
        """Footprint of column j at panel row t: dict(dcr, ls, dvz, retAdr, ret, cls), or None when no bar / source. Causal: footprint.footprint_at
        reads bars <= the session only (z-score window excludes today)."""
        key = (j, t)
        if key not in self._fp:
            sym, date = self.syms[j], self.dates[t]
            out = self.fp_inject.get((sym, date))
            if out is None and self.fp_days:
                k = self.fp_ix.get(date)
                if k is not None:
                    prep = self._fp_prep.get(sym)
                    if prep is None:
                        prep = self._fp_prep[sym] = F.Prep([day.get(sym) for _, day in self.fp_days])
                    f = F.footprint_at(prep, k)
                    if prep.bars[k] is not None:
                        out = dict(dcr=f["DCR"], ls=f["LS"], dvz=f["dvz"], retAdr=f["ret_adr"], ret=f["ret"], cls=f["class"])
                        if f["auctionClose"]:                                   # RB_AUCTION_FIX: ls is None on an auction close; ls_auction is its own key
                            out.update(auctionClose=True, ls_auction=f["ls_auction"])
            self._fp[key] = out
        return self._fp[key]

    def rs63_pct(self, j, t):
        """RS63 percentile (0..100, snipes.rank_pct ordinal) of column j's compounded 63-session return inside the liquid universe at row t."""
        if t not in self._rs63pct:
            arr = np.full(self.m, np.nan)
            if t - RS_WINDOW >= 0:
                ok, _ = self.eligible(t)
                with np.errstate(all="ignore"):
                    r63 = self.A[t] / self.A[t - RS_WINDOW] - 1.0
                import rs_quality as RQ                                       # lazy: pulls the snipes stack; rank_pct is its one percentile
                arr = RQ.rank_pct(r63, ok)
            self._rs63pct[t] = arr
        v = self._rs63pct[t][j]
        return float(v) if np.isfinite(v) else None

    def adr_pct(self, j, t):
        key = (j, t)
        if key not in self._adr:
            lo = max(0, t - 29)
            try:
                self._adr[key] = ADR.adr20_pct(self.H[lo:t + 1, j], self.L[lo:t + 1, j], self.C[lo:t + 1, j])
            except ValueError:
                self._adr[key] = None
        return self._adr[key]


# =========================================================== per-theme metrics
def follow_through(D, t, cols, window=FT_WINDOW):
    """(rate, N): breakouts (first day of a run) by `cols` in the last `window` sessions whose close 5 sessions later is still above the breakout close.
    Only breakout rows d <= t-5 are read, so the forward `up5` array never reaches past t."""
    d0, d1 = max(0, t - window + 1), t - FT_HOLD
    if d1 < d0:
        return None, 0
    ev = D.NB[d0:d1 + 1][:, cols] & D.has5[d0:d1 + 1][:, cols]
    N = int(ev.sum())
    if N == 0:
        return None, 0
    return float((ev & D.up5[d0:d1 + 1][:, cols]).sum() / N), N


def tag_from_ft(rate, N):
    if rate is None or N < FT_MIN_N:
        return "INSUFFICIENT"
    if rate < FT_FADE_RATE:
        return "FADE_PRONE"
    if rate > FT_TREND_RATE:
        return "TRENDING"
    return "NEUTRAL"


def thrust_step_ok(k_now, k_then, n):
    """Small-N guard: with fewer than SMALL_N members a change counts only if it exceeds a 1-member step."""
    return True if n >= SMALL_N else (k_now - k_then) > SMALL_N_MIN_STEP


def breadth_thrust(D, t, cols, lo=THRUST_LO, hi=THRUST_HI, win=THRUST_WINDOW, memory=THRUST_MEMORY):
    """Share above EMA20 at each of the last `memory`+1 sessions (members fixed as of t); thrust at s = share_s >= hi and some share in s-win..s-1 <= lo."""
    n = len(cols)
    k = {}
    for s in range(max(0, t - memory - win), t + 1):
        k[s] = int((D.A[s, cols] > D.ema20[s, cols]).sum())
    fired_on, fired_idx, detail = None, None, None
    for s in range(t, max(-1, t - memory - 1), -1):
        past = [j for j in range(s - win, s) if j in k]
        if not past or s not in k:
            continue
        jmin = min(past, key=lambda j: (k[j], -j))
        if k[s] / n >= hi and k[jmin] / n <= lo and thrust_step_ok(k[s], k[jmin], n):
            fired_idx, fired_on, detail = s, D.dates[s], (k[jmin], k[s])
            break
    now_k = k[t]
    past5 = [k[j] for j in range(max(0, t - win), t) if j in k]
    out = dict(fired=fired_idx is not None, firedOn=fired_on, sessionsAgo=None if fired_idx is None else t - fired_idx,
               now=f"{now_k}/{n}", nowPct=_r(100.0 * now_k / n, 0),
               low5=f"{min(past5)}/{n}" if past5 else None, low5Pct=_r(100.0 * min(past5) / n, 0) if past5 else None,
               smallN=n < SMALL_N, fromTo=None if detail is None else f"{detail[0]}/{n} -> {detail[1]}/{n}")
    return out


def _quadrant(x, y):
    return "LEADING" if x >= 100 and y >= 100 else "WEAKENING" if x >= 100 else "IMPROVING" if y >= 100 else "LAGGING"


def rs_values(D, t, cols):
    lo = t - RS_WINDOW
    if lo < 0:
        return np.full(len(cols), np.nan)
    with np.errstate(all="ignore"):
        return D.A[t, cols] / D.A[lo, cols] - 1.0


def rrg_theme(D, t, cols_mask):
    """Relative rotation: theme equal-weight composite of normalised closes vs the liquid-universe composite; ratio = 100*rs/SMA14(rs),
    momentum = 100*ratio/SMA14(ratio); quadrant on the last point, heading = atan2 over the 10-point tail. Same maths as
    build_theme_matrix.compute_rrg (parity-tested), vectorised so 200 themes x many sessions is cheap. None when it cannot be computed."""
    n0 = t - RRG_ROWS + 1
    if n0 < 0:
        return None
    A = D.A[n0:t + 1]
    ok_u, _ = D.eligible(t)
    with np.errstate(all="ignore"):
        full = np.isfinite(A).all(axis=0) & (A[0] > 0)
    uni = ok_u & full
    mem = cols_mask & uni
    if mem.sum() < RRG_MIN_MEMBERS or uni.sum() < RRG_MIN_MEMBERS:
        return None
    norm = A / A[0]
    uc, sc = norm[:, uni].mean(axis=1), norm[:, mem].mean(axis=1)
    rs = pd.Series(sc / uc)
    ratio = 100.0 * rs / rs.rolling(RRG_BENCH_WINDOW).mean()
    mom = 100.0 * ratio / ratio.rolling(RRG_BENCH_WINDOW).mean()
    pts = [(round(float(ratio.iloc[i]), 2), round(float(mom.iloc[i]), 2)) for i in range(len(rs) - RRG_TAIL, len(rs))   # rounded like compute_rrg
           if pd.notna(ratio.iloc[i]) and pd.notna(mom.iloc[i])]
    if not pts:
        return None
    x, y = pts[-1]
    quad = _quadrant(x, y)
    dx, dy = pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]
    head = round(math.degrees(math.atan2(dy, dx)), 1) if (dx != 0 or dy != 0) else 0.0
    series_q = [_quadrant(round(float(ratio.iloc[i]), 2), round(float(mom.iloc[i]), 2))
                for i in range(len(rs)) if pd.notna(ratio.iloc[i]) and pd.notna(mom.iloc[i])]
    return dict(quadrant=quad, heading=head, x=round(x, 2), y=round(y, 2), n=int(mem.sum()),
                tailQuadrants=[_quadrant(px, py) for px, py in pts],
                recentQuadrants=series_q[-EXIT_RRG_HOT_SESSIONS:])


def silent_surge(D, t, cols, lookback=SURGE_LOOKBACK):
    """Scan the last `lookback` sessions; most recent True wins. flag None = the other tests passed but delivery value is unavailable.
    The published tell uses SURGE_LOOKBACK. Exit-pressure eligibility passes a longer lookback and does not change that tell."""
    n = len(cols)
    best, partial, last = None, None, None
    for s in range(t, max(-1, t - lookback), -1):
        if s < SURGE_ADR_DAYS // 2:
            continue
        r = D.R1[s, cols]
        fin = np.isfinite(r)
        if fin.sum() < math.ceil(0.6 * n):
            continue
        med_r = float(np.median(r[fin]))
        lo = max(1, s - SURGE_ADR_DAYS)
        hist = np.abs(np.array([_nanmed(D.R1[j, cols]) if np.isfinite(D.R1[j, cols]).sum() >= math.ceil(0.6 * n) else np.nan for j in range(lo, s)], dtype=float))
        hist = hist[np.isfinite(hist)]
        adr60 = float(hist.mean()) if hist.size >= SURGE_ADR_DAYS * 2 // 3 else None
        mk = D.mkt_ret(s)
        up = float((r[fin] > 0).mean())
        dz = None
        lw = D.LDV[max(0, s - DZ_LOOKBACK):s][:, cols]
        zs = []
        for q in range(n):
            pr = lw[:, q]
            pr = pr[np.isfinite(pr)]
            x = D.LDV[s, cols[q]]
            if len(pr) >= DZ_MIN_PRIOR and np.isfinite(x):
                sd = float(pr.std())
                if sd > 1e-12:
                    zs.append((x - float(pr.mean())) / sd)
        if len(zs) >= DZ_MIN_MEMBERS:
            dz = float(np.median(zs))
        row = dict(date=D.dates[s], medRetPct=_r(med_r * 100), themeAdr60Pct=_r(adr60 * 100) if adr60 is not None else None,
                   mktRetPct=_r(mk * 100) if mk is not None else None, breadthUpPct=_r(up * 100, 0), deliveryZ=_r(dz))
        if last is None:
            last = row
        if adr60 is None or mk is None:
            continue
        core = med_r > 0 and med_r >= SURGE_MULT * adr60 and mk <= SURGE_MKT_FLAT and up >= SURGE_UP_BREADTH
        if not core:
            continue
        if dz is None:
            partial = partial or row
        elif dz > 0:
            best = row
            break
    if best:
        return dict(flag=True, date=best["date"], daysAgo=t - D.dates.index(best["date"]), **{k: v for k, v in best.items() if k != "date"})
    if partial:
        return dict(flag=None, date=partial["date"], daysAgo=t - D.dates.index(partial["date"]), note="surge shape seen but delivery value unavailable",
                    **{k: v for k, v in partial.items() if k != "date"})
    return dict(flag=False if last else None, date=None, daysAgo=None, **({k: v for k, v in last.items() if k != "date"} if last else {}))


def stage_of(close, sma, dist_pivot_adr, broke_and_holding):
    """Relay stage. BROKEN below the trend average; BROKE_OUT = a 20-day-high close in the last 10 sessions that still holds;
    COILING = 0 to -0.5 ADR below the pivot (critique 15, stage 2); else PULLING_BACK (above the trend average, neither)."""
    if close < sma:
        return "BROKEN"
    if broke_and_holding:
        return "BROKE_OUT"
    if -COIL_BELOW_PIVOT_ADR <= dist_pivot_adr < 0:
        return "COILING"
    return "PULLING_BACK"


def pressure_state(n_on):
    """Two or more exit signs = ROLLING_OVER, one = EASING, none = NONE."""
    if n_on >= 2:
        return "ROLLING_OVER"
    if n_on == 1:
        return "EASING"
    return "NONE"


def rrg_exit_signal(rrg, recent_quads=None):
    """One sign. The counted rollover is the tail moving LEADING then WEAKENING while the theme is still WEAKENING.
    That counts only when the theme was also LEADING or IMPROVING within the last EXIT_RRG_HOT_SESSIONS sessions.
    The 180-270 heading (atan2 degrees; -90 -> 270, -180 -> 180) is reported as headingBand. It does not count by itself:
    on 2026-10-09 Sugar was still LEADING with that heading, and on a flush day the same heading is how beta shows up.
    `recent_quads` is the causal quadrant history when the caller has it; otherwise the series on `rrg` (or its tail) is used."""
    if not rrg:
        return dict(on=False, move=False, headingBand=False, wasHot=False, quadrant=None, heading=None, heading360=None, label=None)
    h360 = float(rrg["heading"]) % 360.0
    band = EXIT_HEAD_LO <= h360 <= EXIT_HEAD_HI
    quads = rrg.get("tailQuadrants") or []
    move = bool(quads) and quads[-1] == "WEAKENING" and any(a == "LEADING" and b == "WEAKENING" for a, b in zip(quads, quads[1:]))
    if recent_quads is None:
        recent_quads = rrg.get("recentQuadrants")
        if recent_quads is None:
            recent_quads = quads
    was_hot = any(q in ("LEADING", "IMPROVING") for q in recent_quads)
    on = bool(move and was_hot)
    if move:
        label = "RRG weakening"
    elif band:
        label = f"RRG heading {int(round(h360))}°"
    else:
        label = None
    return dict(on=on, move=bool(move), headingBand=bool(band), wasHot=bool(was_hot), quadrant=rrg["quadrant"], heading=rrg["heading"],
                heading360=_r(h360, 1), label=label)


def _share_above_ema(D, s, idx):
    """(pct, k, n) of `idx` closing above EMA20 at row s. pct is None when no finite pair exists."""
    if len(idx) == 0:
        return None, 0, 0
    a, e = D.A[s, idx], D.ema20[s, idx]
    ok = np.isfinite(a) & np.isfinite(e)
    n = int(ok.sum())
    if n == 0:
        return None, 0, 0
    k = int((a[ok] > e[ok]).sum())
    return 100.0 * k / n, k, n


def breadth_decay(D, t, cols, excess_pts=EXIT_BREADTH_EXCESS_PTS, peak=EXIT_BREADTH_PEAK):
    """Theme share above EMA20 versus its peak over the last `peak` sessions, minus the same drop for the liquid universe
    (membership fixed as of t, the same window). On when the theme's drop exceeds the market's by at least `excess_pts`
    points. Small-N guard, same rule as a breadth thrust: under SMALL_N members the drop must be more than 1 member.
    No market read (a session with no finite breadth) -> the sign stays off."""
    n = len(cols)
    if n == 0 or t < 0:
        return dict(on=False, dropPts=None, mktDropPts=None, excessPts=None, peakK=0, nowK=0, n=n,
                    smallN=n < SMALL_N, stepOk=False, fromTo=None, label=None)
    sessions = list(range(max(0, t - peak + 1), t + 1))
    ks = [int((D.A[s, cols] > D.ema20[s, cols]).sum()) for s in sessions]
    now_k, peak_k = ks[-1], max(ks)
    drop = 100.0 * (peak_k - now_k) / n
    step_ok = thrust_step_ok(peak_k, now_k, n)
    ok_m, _ = D.eligible(t)
    mkt_idx = np.where(ok_m)[0]
    mkt_pct = [_share_above_ema(D, s, mkt_idx)[0] for s in sessions]
    if any(p is None for p in mkt_pct):
        mkt_drop, excess, on = None, None, False
    else:
        mkt_drop = max(mkt_pct) - mkt_pct[-1]
        excess = drop - mkt_drop
        on = excess + 1e-9 >= excess_pts and step_ok
    label = f"breadth down {int(round(drop))} pts vs market {int(round(mkt_drop))}" if on else None
    return dict(on=bool(on), dropPts=_r(drop, 1), mktDropPts=None if mkt_drop is None else _r(mkt_drop, 1),
                excessPts=None if excess is None else _r(excess, 1), peakK=int(peak_k), nowK=int(now_k), n=n,
                smallN=n < SMALL_N, stepOk=bool(step_ok), fromTo=f"{peak_k}/{n} -> {now_k}/{n}", label=label)


def ft_exit_signal(D, t, cols):
    """Follow-through over the last EXIT_FT_RECENT sessions versus the theme's own EXIT_FT_BASE rate. On only when the recent
    rate is at least EXIT_FT_MIN_DROP (10 points) below that own rate AND there are at least FT_MIN_N recent breakouts — the same
    sample floor the tag uses, so one failed breakout is not an exit sign. A flat 35% line is not the test, and a 1-2 point dip is
    noise, not a sign."""
    rate, n = follow_through(D, t, cols, window=EXIT_FT_RECENT)
    base, nb = follow_through(D, t, cols, window=EXIT_FT_BASE)
    drop = None if rate is None or base is None else base - rate
    on = drop is not None and n >= FT_MIN_N and drop >= EXIT_FT_MIN_DROP - 1e-9
    label = f"follow-through {int(round(rate * 100))}% vs {int(round(base * 100))}% over 60d" if on else None
    return dict(on=bool(on), rate=None if rate is None else _r(rate, 3), n=int(n),
                baseRate=None if base is None else _r(base, 3), baseN=int(nb),
                dropPts=None if drop is None else _r(drop * 100, 0), minDropPts=int(round(EXIT_FT_MIN_DROP * 100)), label=label)


def leader_failure(D, t, j, sym):
    """The ALPHA_LEADER's last EXIT_LEADER_SESSIONS return trails the liquid-universe median return over the same sessions
    by at least EXIT_LEADER_ADR of the leader's own ADR. A leader that only fell with the market does not count."""
    out = dict(on=False, sym=sym, ret3Pct=None, mktRet3Pct=None, excessAdr=None, adrPct=None, label=None)
    if t < EXIT_LEADER_SESSIONS:
        return out
    a0, a1 = D.A[t - EXIT_LEADER_SESSIONS, j], D.A[t, j]
    if not (np.isfinite(a0) and a0 > 0 and np.isfinite(a1)):
        return out
    lead = float(a1 / a0 - 1.0)
    ok, _ = D.eligible(t)
    with np.errstate(all="ignore"):
        u = D.A[t, ok] / D.A[t - EXIT_LEADER_SESSIONS, ok] - 1.0
    mkt = _nanmed(u)
    adr = D.adr_pct(j, t)
    out["ret3Pct"] = _r(lead * 100)
    out["mktRet3Pct"] = None if mkt is None else _r(mkt * 100)
    out["adrPct"] = _r(adr)
    if mkt is None or adr is None or adr <= 0:
        return out
    excess_adr = (lead - mkt) * 100.0 / adr
    out["excessAdr"] = _r(excess_adr, 2)
    on = excess_adr <= -EXIT_LEADER_ADR
    out["on"] = bool(on)
    if on:
        out["label"] = f"leader {sym} lagged the market by {abs(_r(excess_adr, 1))} ADR over {EXIT_LEADER_SESSIONS} sessions"
    return out


def exit_mode_of(tag, thrust_recent, pressure="NONE"):
    """Theme -> stock handshake. FAST when fade-prone or ROLLING_OVER. TIGHTEN when EASING.
    LET_RUN only when TRENDING, a breadth thrust, and exit pressure is NONE. Else NORMAL."""
    if pressure == "ROLLING_OVER":
        return "FAST", "take profits fast, tighten stop to the 10-day average"
    if tag == "FADE_PRONE":
        return "FAST", "take T1 at +1R, time stop day 3"
    if pressure == "EASING":
        return "TIGHTEN", "one exit sign: tighten the stop, don't add"
    if tag == "TRENDING" and thrust_recent and pressure == "NONE":
        return "LET_RUN", "theme trending and breadth thrust: trail, do not cap at T1"
    return "NORMAL", "standard exit ladder"


def exit_why(name, mode, pressure, labels, flush=False):
    """Plain-English reason stored on the theme and copied onto every member."""
    n_on = len(labels)
    bits = ", ".join(labels)
    if mode == "FAST" and pressure == "ROLLING_OVER":
        why = f"{name} is rolling over: {n_on} of 4 exit signs ({bits}) — take profits fast, tighten stop to the 10-day average"
    elif mode == "FAST":
        why = f"{name} is fade-prone: take T1 at +1R, time stop day 3"
    elif mode == "TIGHTEN":
        why = f"{name} is easing: {n_on} of 4 exit signs ({bits}) — tighten the stop, don't add"
    elif mode == "LET_RUN":
        why = f"{name} is trending and breadth just thrust — let it run, trail, do not cap at T1"
    else:
        why = f"{name}: standard exit ladder"
    if flush:
        why = f"{why} — {EXIT_FLUSH_NOTE}"
    return why


def _no_leader():
    return dict(on=False, sym=None, ret3Pct=None, mktRet3Pct=None, excessAdr=None, adrPct=None, label=None)


def _mute_sign(s):
    """A sign that must not count. Diagnostics stay; `on` and the counted label do not."""
    s = dict(s)
    s["on"] = False
    s["label"] = None
    return s


def assemble_exit(name, tag, thrust_recent, rrg_s, br_s, ft_s, ld_s, eligible=True, hot=None, flush=False):
    """(mode, rule, why, exitPressure dict) from the four signs. Signs that did not fire are false, never omitted, so the count stays out of 4.
    A theme that was not hot in the last EXIT_HOT_SESSIONS sessions is not eligible: every sign is forced off and the state is NONE.
    On a FLUSH day the relative signs still count; the note says they were judged against the market."""
    if not eligible:
        rrg_s, br_s, ft_s, ld_s = _mute_sign(rrg_s), _mute_sign(br_s), _mute_sign(ft_s), _mute_sign(ld_s)
    signs = (rrg_s, br_s, ft_s, ld_s)
    labels = [s["label"] for s in signs if s["on"] and s.get("label")]
    n_on = sum(1 for s in signs if s["on"])
    state = pressure_state(n_on)
    mode, rule = exit_mode_of(tag, thrust_recent, state)
    why = exit_why(name, mode, state, labels, flush=flush)
    pressure = dict(state=state, on=n_on, of=4, labels=labels, eligible=bool(eligible), hot=list(hot or []),
                    note=(EXIT_FLUSH_NOTE if flush else None),
                    rrg=rrg_s, breadth=br_s, followThrough=ft_s, leader=ld_s)
    return mode, rule, why, pressure


def leader_q(rk_now, med, cols):
    """Column position of the ALPHA_LEADER, or None. The same rule the member roles use: rank 1-2 with above-theme-median turnover."""
    if not len(cols):
        return None
    mt = float(np.median(med[cols]))
    picks = [q for q in range(len(cols)) if rk_now[q] and rk_now[q] <= ALPHA_TOP and med[cols[q]] >= mt]
    return min(picks, key=lambda q: rk_now[q]) if picks else None


def raw_pressure(D, t, gid, g):
    """Exit-pressure state BEFORE the two-session hysteresis, from rows <= t only. Cached on D (a build settles t and t-1..t-k)."""
    cache = getattr(D, "_pressure_raw", None)
    if cache is None:
        cache = D._pressure_raw = {}
    if (gid, t) in cache:
        return cache[(gid, t)]
    ok, med = D.eligible(t)
    cols = np.array([D.ix[s] for s in g["members"] if s in D.ix and ok[D.ix[s]]], dtype=int)
    state = "NONE"
    if len(cols) >= MIN_MEMBERS:
        syms = [D.syms[j] for j in cols]
        hot, hist = theme_was_hot(D, t, gid, g["members"], cols)
        recent_cut = t - EXIT_RRG_HOT_SESSIONS + 1
        recent_quads = [hrrg["quadrant"] for s, hrrg in hist if hrrg and s >= recent_cut]
        rrg_s = rrg_exit_signal(_rrg_at(D, t, g["members"], gid), recent_quads=recent_quads)
        br_s = breadth_decay(D, t, cols)
        ft_s = ft_exit_signal(D, t, cols)
        q = leader_q(_rank_desc(rs_values(D, t, cols)), med, cols)
        ld_s = leader_failure(D, t, int(cols[q]), syms[q]) if q is not None else _no_leader()
        if not hot:
            rrg_s, br_s, ft_s, ld_s = (_mute_sign(x) for x in (rrg_s, br_s, ft_s, ld_s))
        state = pressure_state(sum(1 for x in (rrg_s, br_s, ft_s, ld_s) if x["on"]))
    cache[(gid, t)] = state
    return state


def settle_pressure(D, t, gid, g, raw=None, sessions=EXIT_HYST_SESSIONS):
    """Hysteresis: the emitted state changes only after two consecutive sessions read the same raw state, so a theme that
    flaps EASING / NONE almost daily stays put. Replays the raw state `sessions` back (the oldest reading seeds the chain,
    which only bounds the replay - readings that old rarely matter) and returns (settled now, settled at t-1)."""
    if raw is None:
        raw = raw_pressure(D, t, gid, g)
    else:
        cache = getattr(D, "_pressure_raw", None)
        if cache is None:
            cache = D._pressure_raw = {}
        cache[(gid, t)] = raw
    chain = [raw]
    s = t
    for _ in range(sessions + 1):
        s -= 1
        if s < 0:
            break
        chain.append(raw_pressure(D, s, gid, g))
    settled = [None] * len(chain)
    settled[-1] = chain[-1]
    for i in range(len(chain) - 2, -1, -1):
        settled[i] = chain[i] if chain[i] == chain[i + 1] else settled[i + 1]
    return settled[0], (settled[1] if len(settled) > 1 else None)


def _rrg_at(D, s, members, gid):
    """RRG for this theme at session s, using only who was liquid at s. Cached on D so a replay reuses each session."""
    key = (s, gid)
    cache = D._rrg_cache
    if key not in cache:
        ok, _ = D.eligible(s)
        idx = [D.ix[sym] for sym in members if sym in D.ix and ok[D.ix[sym]]]
        mask = np.zeros(D.m, dtype=bool)
        if idx:
            mask[np.asarray(idx, dtype=int)] = True
            cache[key] = rrg_theme(D, s, mask)
        else:
            cache[key] = None
    return cache[key]


def _rotation_hist(D, t, members, gid, sessions):
    """[(session, rrg or None)] for the last `sessions` rows ending at t, each one causal at that row."""
    lo = max(0, t - sessions + 1)
    return [(s, _rrg_at(D, s, members, gid)) for s in range(lo, t + 1)]


def _coil_share_at(D, s, members):
    """Share of members liquid at s whose last COIL_DAYS range is at most COIL_ADR. None when nobody can be measured."""
    ok, _ = D.eligible(s)
    cols = [D.ix[sym] for sym in members if sym in D.ix and ok[D.ix[sym]]]
    if s < COIL_DAYS - 1 or not cols:
        return None
    k, nn = 0, 0
    for j in cols:
        adr = D.adr_pct(j, s)
        a_t = D.A[s, j]
        if not adr or not np.isfinite(a_t):
            continue
        hh, ll = D.AH[s - COIL_DAYS + 1:s + 1, j], D.AL[s - COIL_DAYS + 1:s + 1, j]
        if not (np.isfinite(hh).all() and np.isfinite(ll).all()):
            continue
        rng5 = (float(hh.max()) - float(ll.min())) / a_t * 100.0 / adr
        nn += 1
        k += int(rng5 <= COIL_ADR)
    return (k / nn) if nn else None


def radar_states(path=None):
    """{gid: {session: state code}} from cluster_radar.json `history`. Empty when the file has no usable history.
    The file is a snapshot; callers must only look up sessions <= the as-of date."""
    cached = getattr(radar_states, "_cache", None)
    if cached is not None and path is None:
        return cached
    src = path or os.path.join(DATA_DIR, "cluster_radar.json")
    out = {}
    try:
        with open(src, encoding="utf-8") as fh:
            raw = json.load(fh)
        hist = raw.get("history") or {}
        dates = hist.get("dates") or []
        for gid, g in (hist.get("groups") or {}).items():
            code = g.get("state") or ""
            out[gid] = {d: (code[i] if i < len(code) else ".") for i, d in enumerate(dates)}
    except (OSError, ValueError):
        out = {}
    if path is None:
        radar_states._cache = out
    return out


def _radar_hot(gid, window_dates):
    """True when Cluster Radar history shows ACTIVE or EMERGING on one of `window_dates` (already limited to <= as-of)."""
    states = radar_states().get(gid)
    if not states:
        return False
    return any(states.get(d) in ("A", "E") for d in window_dates)


def theme_was_hot(D, t, gid, members, cols):
    """Reasons the theme was hot in the last EXIT_HOT_SESSIONS sessions, from past rows only.
    Hot means any of: a breadth thrust, preRotation, a silent surge, RRG LEADING, Cluster Radar ACTIVE/EMERGING.
    Also returns the causal RRG history used for the RRG-exit 'was LEADING or IMPROVING' gate."""
    reasons = []
    if len(cols) >= MIN_MEMBERS and breadth_thrust(D, t, cols, memory=EXIT_HOT_SESSIONS)["fired"]:
        reasons.append("breadthThrust")
    hist = _rotation_hist(D, t, members, gid, EXIT_HOT_SESSIONS)
    leading, pre = False, False
    for s, rrg in hist:
        if not rrg:
            continue
        if rrg["quadrant"] == "LEADING":
            leading = True
        if (not pre and rrg["quadrant"] == "IMPROVING"
                and PRE_ROT_HEADING[0] <= rrg["heading"] <= PRE_ROT_HEADING[1]):
            share = _coil_share_at(D, s, members)
            if share is not None and share >= PRE_ROT_COIL_SHARE:
                pre = True
    if leading:
        reasons.append("rrgLeading")
    if pre:
        reasons.append("preRotation")
    if len(cols) >= 1 and silent_surge(D, t, cols, lookback=EXIT_HOT_SESSIONS).get("flag") is True:
        reasons.append("silentSurge")
    lo = max(0, t - EXIT_HOT_SESSIONS + 1)
    if _radar_hot(gid, D.dates[lo:t + 1]):
        reasons.append("clusterRadar")
    return reasons, hist


def _own_catalyst(cats, sym):
    """True/False when the catalyst file covers this session, None when it does not."""
    if cats is None:
        return None
    return any(c not in NOT_CATALYST for c in cats.get(sym, []))


def theme_tells(D, t, gid, g, cats=None, rrg_cache=None):
    ok, med = D.eligible(t)
    cols = np.array([D.ix[s] for s in g["members"] if s in D.ix and ok[D.ix[s]]], dtype=int)
    n = len(cols)
    nTotal = len(g["members"])
    if n < MIN_MEMBERS:
        return None
    syms = [D.syms[j] for j in cols]
    rate, ftN = follow_through(D, t, cols)
    tag = tag_from_ft(rate, ftN)
    bt = breadth_thrust(D, t, cols)
    # --- RS ranks now and 5 sessions ago, on the members ranked at both times
    rs_now = rs_values(D, t, cols)
    rs_then = rs_values(D, t - RANK_DELTA, cols) if t - RANK_DELTA >= 0 else np.full(n, np.nan)
    both = np.isfinite(rs_now) & np.isfinite(rs_then)
    rk_now = _rank_desc(rs_now)                       # role ranking: every member ranked at t
    rk_b_now, rk_b_then = np.zeros(n, dtype=int), np.zeros(n, dtype=int)
    if both.sum() >= 2:
        rk_b_now[both] = _rank_desc(rs_now[both])
        rk_b_then[both] = _rank_desc(rs_then[both])
    n_rs = int((rk_now > 0).sum())
    med_turn = float(np.median(med[cols]))
    day_r = D.R1[t, cols]
    theme_med_ret = _nanmed(day_r)
    theme_day = theme_med_ret is not None and theme_med_ret > 0 and float((day_r[np.isfinite(day_r)] > 0).mean()) >= 0.5
    # --- co-coil and stage need ADR
    members, coil_k, coil_n = [], 0, 0
    rows = []
    for q, j in enumerate(cols):
        adr = D.adr_pct(j, t)
        a_t = D.A[t, j]
        rng5 = None
        coiling = None
        if adr and np.isfinite(a_t) and t >= COIL_DAYS - 1:
            hh, ll = D.AH[t - COIL_DAYS + 1:t + 1, j], D.AL[t - COIL_DAYS + 1:t + 1, j]
            if np.isfinite(hh).all() and np.isfinite(ll).all():
                rng5 = (hh.max() - ll.min()) / a_t * 100.0 / adr
                coiling = bool(rng5 <= COIL_ADR)
                coil_n += 1
                coil_k += int(coiling)
        rows.append((j, adr, rng5, coiling))
    co_share = coil_k / coil_n if coil_n else None
    # --- role
    role = [None] * n
    for q in range(n):
        if rk_now[q] == 0:
            continue
        if rk_now[q] <= ALPHA_TOP and med[cols[q]] >= med_turn:
            role[q] = "ALPHA_LEADER"
        elif rk_now[q] <= math.ceil(n_rs / 2):
            role[q] = "CHALLENGER"
        else:
            role[q] = "SYMPATHY_LAGGARD"
    # --- stage
    stage, dist_adr = [None] * n, [None] * n
    for q, (j, adr, rng5, coiling) in enumerate(rows):
        a_t, e21, s50, pv = D.A[t, j], D.ema21[t, j], D.sma50[t, j], D.pivot[t, j]
        if not (adr and np.isfinite(a_t) and np.isfinite(s50) and np.isfinite(pv)):
            continue
        dist_adr[q] = (a_t - pv) / a_t * 100.0 / adr
        d0 = max(0, t - STAGE_BREAK_HOLD + 1)
        bk = np.where(D.B[d0:t + 1, j])[0]
        stage[q] = stage_of(a_t, s50, dist_adr[q], bool(bk.size and a_t >= D.A[d0 + bk[-1], j]))
    # --- bellwether (the ALPHA_LEADER the exit sign watches; top of the alpha ranks, same name challengers key off)
    bell = None
    ldr_q = leader_q(rk_now, med, cols)       # same pick the roles above made; one helper so raw_pressure agrees
    if ldr_q is not None:
        q = ldr_q
        j = cols[q]
        holds = bool(stage[q] is not None and stage[q] != "BROKEN" and np.isfinite(D.ema21[t, j]) and D.A[t, j] >= D.ema21[t, j])
        bell = dict(sym=syms[q], holds=holds, stage=stage[q],
                    note=(f"{syms[q]} leads and holds above its 21-day average ({stage[q]}): challengers are actionable"
                          if holds else f"{syms[q]} leads but is not holding ({stage[q]}): challengers are NOT confirmed"))
    # --- RRG / pre-rotation. Same liquid members as `cols`; cached so the hot-window scan reuses this session.
    rrg = _rrg_at(D, t, g["members"], gid)
    pre = None
    if rrg is not None and co_share is not None:
        pre = bool(rrg["quadrant"] == "IMPROVING" and PRE_ROT_HEADING[0] <= rrg["heading"] <= PRE_ROT_HEADING[1] and co_share >= PRE_ROT_COIL_SHARE)
    # --- early turn tailwind (excess vs market median)
    et = None
    if t - ET_LONG >= 0:
        def tr(k):
            with np.errstate(all="ignore"):
                v = D.A[t, cols] / D.A[t - k, cols] - 1.0
                u = D.A[t, ok] / D.A[t - k, ok] - 1.0
            vv = v[np.isfinite(v)]
            return (float(np.median(vv)) - _nanmed(u)) * 100.0 if vv.size >= math.ceil(0.6 * n) and _nanmed(u) is not None else None
        e15, e60 = tr(ET_SHORT), tr(ET_LONG)
        if e15 is not None and e60 is not None:
            et = dict(score=_r(ET_W15 * e15 + (1 - ET_W15) * e60), excess15=_r(e15), excess60=_r(e60), turningUp=bool(e15 > 0 and e60 < 0))
    # --- exit pressure, then the mode each member reads. All four signs use rows <= t (follow-through only through t-5).
    # Hot history is causal per session. RRG counts only if that history was LEADING or IMPROVING inside the shorter window.
    hot, hist = theme_was_hot(D, t, gid, g["members"], cols)
    recent_cut = t - EXIT_RRG_HOT_SESSIONS + 1
    recent_quads = [hrrg["quadrant"] for s, hrrg in hist if hrrg and s >= recent_cut]
    rrg_s = rrg_exit_signal(rrg, recent_quads=recent_quads)
    br_s = breadth_decay(D, t, cols)
    ft_s = ft_exit_signal(D, t, cols)
    ld_s = leader_failure(D, t, int(cols[ldr_q]), syms[ldr_q]) if ldr_q is not None else _no_leader()
    flush = D.regime_by_date.get(D.dates[t]) == "FLUSH"
    exit_mode, exit_rule, exit_why_s, exit_pressure = assemble_exit(
        g["name"], tag, bool(bt["fired"]), rrg_s, br_s, ft_s, ld_s, eligible=bool(hot), hot=hot, flush=flush)
    # Hysteresis: the state handed to the members moves only after two consecutive sessions agree. The signs above stay today's
    # readings; rawState is what they add up to, state is the settled one, changed marks the session the theme actually rolled.
    raw_state = exit_pressure["state"]
    settled, prev_settled = settle_pressure(D, t, gid, g, raw=raw_state)
    if settled != raw_state:
        # The settled state is held while today's signs disagree. Say so, so the reason never counts fewer signs than the state needs.
        held = list(exit_pressure["labels"])
        while len(held) < (2 if settled == "ROLLING_OVER" else 1):
            held.append("held from the previous session")
        exit_mode, exit_rule = exit_mode_of(tag, bool(bt["fired"]), settled)
        exit_why_s = exit_why(g["name"], exit_mode, settled, held, flush=flush)
        exit_pressure["labels"] = held
    exit_pressure.update(state=settled, rawState=raw_state, prevState=prev_settled,
                         changed=bool(prev_settled is None or settled != prev_settled))
    ss = silent_surge(D, t, cols)
    # --- members
    out_m = []
    for q, (j, adr, rng5, coiling) in enumerate(rows):
        ret1 = D.R1[t, j]
        spike = None
        catalyst = _own_catalyst(cats, syms[q])
        if role[q] is not None:
            if role[q] == "SYMPATHY_LAGGARD" and theme_day and adr and np.isfinite(ret1):
                spike = bool(ret1 * 100.0 > SPIKE_ADR * adr and catalyst is not True)
            else:
                spike = False
        rd = int(rk_b_then[q] - rk_b_now[q]) if rk_b_now[q] and rk_b_then[q] else None
        out_m.append(dict(sym=syms[q], role=role[q], rankDelta5=rd, rsRank=int(rk_now[q]) if rk_now[q] else None,
                          rs63Pct=_r(rs_now[q] * 100) if np.isfinite(rs_now[q]) else None, stage=stage[q],
                          distPivotAdr=_r(dist_adr[q]), range5Adr=_r(rng5), coiling=coiling, adrPct=_r(adr),
                          retDayPct=_r(ret1 * 100) if np.isfinite(ret1) else None,
                          laggardSpikeVeto=spike, catalystChecked=catalyst is not None, exitMode=exit_mode, exitWhy=exit_why_s,
                          note=(bell["note"] if (bell and role[q] == "CHALLENGER") else None)))
    out_m.sort(key=lambda r: (r["rsRank"] is None, r["rsRank"] or 0, r["sym"]))
    return dict(lens=g["lens"], name=g["name"], n=n, nTotal=nTotal, memberSyms=sorted(syms), members=out_m,
                followThroughRate=_r(rate, 3), ftN=ftN, tag=tag, breadthThrust=bt,
                coCoil=dict(share=_r(co_share, 3), k=coil_k, n=coil_n, lowEvidence=True),
                rrg=rrg and dict(quadrant=rrg["quadrant"], heading=rrg["heading"], x=rrg["x"], y=rrg["y"]),
                preRotation=pre, earlyTurnTailwind=et, silentSurge=ss, bellwether=bell,
                exitMode=exit_mode, exitRule=exit_rule, exitWhy=exit_why_s, exitPressure=exit_pressure,
                themeDay=theme_day, themeMedRetPct=_r(theme_med_ret * 100) if theme_med_ret is not None else None)


def compute(D, t, cats=None):
    themes = {}
    for gid, g in D.groups.items():
        r = theme_tells(D, t, gid, g, cats)
        if r is not None:
            themes[gid] = r
    return themes


def payload(D, t, cats=None, status_note=None):
    themes = compute(D, t, cats)
    tags = {}
    for v in themes.values():
        tags[v["tag"]] = tags.get(v["tag"], 0) + 1
    return dict(schema=SCHEMA, session=D.dates[t], generated=dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                status="PROVISIONAL - untested; every threshold is a constant in web/tools/theme_tells.py. Only followThroughRate has evidence.",
                evidence=EVIDENCE, defs=DEFS,
                dataQuality=dict(panelSessions=D.n, deliverySessions=D.dq_rows, symbols=D.m, themesScored=len(themes), tagCounts=tags,
                                 catalystsChecked=cats is not None, groupWarnings=D.group_warn[:20],
                                 minMembers=MIN_MEMBERS, rrgNote="same maths as build_theme_matrix.compute_rrg, vectorised; parity-tested"),
                themes=themes)


# =========================================================== loading and entry points
def load_catalysts(session, path=IN_PLAY):
    """{sym: [catalyst types]} when in_play.json is for `session`, else None (own-catalyst test not possible)."""
    try:
        ip = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if (ip.get("meta") or {}).get("session") != session:
        return None
    return {r["s"]: [c.get("type") for c in r.get("catalysts", [])] for r in ip.get("rows", []) if r.get("s")}


def load_data(upto=None, sessions=LOAD_SESSIONS, dq_sessions=DQ_SESSIONS):
    frames = R.load_frames(upto=upto, sessions=sessions, refresh=False)
    asof = str(frames["close"].index[-1])[:10]
    sess, _warn = CR.load_sessions(dq_sessions, asof)
    dvv = {}
    for d, day in sess:
        dvv[d] = {s: b.dq * b.avg for s, b in day.items() if b.dq is not None and b.avg is not None and b.avg > 0}
    D = Data(frames, CR.load_taxonomy(), CR.load_themes(), dvv=dvv, etfs=R.etf_symbols())
    try:
        D.regime_by_date = {row["date"]: row["state"] for row in R.regime_series(frames)}
    except R.RegimeInputError:
        D.regime_by_date = {}
    return D


def build(session=None, out=None, D=None):
    """Compute the tells as of `session` (default: the newest session in the store) and write theme_tells.json (path `out`, default the web data dir)."""
    D = D or load_data(upto=session)
    t = D.n - 1
    if session is not None and D.dates[t] != session:
        raise R.RegimeInputError(f"no bar for {session} (latest {D.dates[t]})")
    pl = payload(D, t, load_catalysts(D.dates[t]))
    path = out or OUT_DEFAULT
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    write_json_atomic(path, pl, ensure_ascii=False, separators=(",", ":"))
    return pl


def replay(D, first, last, ids):
    """{session: {gid: tells}} for sessions first..last on ONE loaded Data (each session uses only rows <= that session)."""
    out = {}
    for t, d in enumerate(D.dates):
        if first <= d <= last:
            out[d] = {gid: theme_tells(D, t, gid, D.groups[gid], load_catalysts(d)) for gid in ids if gid in D.groups}
    return out


def first_fires(rep):
    """For each theme id: first session at which breadthThrust / preRotation / silentSurge appears in the replay."""
    res = {}
    for d in sorted(rep):
        for gid, v in rep[d].items():
            r = res.setdefault(gid, dict(breadthThrust=None, preRotation=None, silentSurge=None, fadeProne=None, trending=None))
            if v is None:
                continue
            if v["breadthThrust"]["fired"] and r["breadthThrust"] is None:
                r["breadthThrust"] = d
            if v["preRotation"] and r["preRotation"] is None:
                r["preRotation"] = d
            if v["silentSurge"]["flag"] and r["silentSurge"] is None:
                r["silentSurge"] = d
            if v["tag"] == "FADE_PRONE" and r["fadeProne"] is None:
                r["fadeProne"] = d
            if v["tag"] == "TRENDING" and r["trending"] is None:
                r["trending"] = d
    return res


SUGAR_IDS = ("super:agri_rural_staples", "sub:Sugar", "sub:Dairy Products", "sub:Tea & Coffee")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Theme-rotation tells")
    ap.add_argument("--session", help="as-of session YYYY-MM-DD (default newest)")
    ap.add_argument("--out", help="output path (default web/public/data/theme_tells.json)")
    ap.add_argument("--replay", nargs=2, metavar=("FROM", "TO"), help="print first-fire dates for the sugar/dairy/tea themes, write nothing")
    a = ap.parse_args(argv)
    if a.replay:
        D = load_data(upto=a.replay[1])
        rep = replay(D, a.replay[0], a.replay[1], SUGAR_IDS)
        for gid, r in first_fires(rep).items():
            print(gid, r)
        for d in sorted(rep):
            for gid, v in rep[d].items():
                if v:
                    print(d, gid, "tag", v["tag"], f"ft={v['followThroughRate']}/{v['ftN']}", "thrust", v["breadthThrust"]["now"], v["breadthThrust"]["fired"],
                          "rrg", (v["rrg"] or {}).get("quadrant"), (v["rrg"] or {}).get("heading"), "coCoil", v["coCoil"]["share"], "pre", v["preRotation"],
                          "surge", v["silentSurge"]["flag"], v["silentSurge"].get("date"),
                          "exit", v["exitMode"], v["exitPressure"]["state"], v["exitPressure"]["on"], v["exitWhy"])
        return 0
    pl = build(a.session, a.out)
    print(f"session {pl['session']}: {len(pl['themes'])} themes, tags {pl['dataQuality']['tagCounts']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
