#!/usr/bin/env python3
"""S1 — the historical signal tape (DATA-16Y → SETUP_ANALYTICS phase S1).

Plan: design/SETUP_ANALYTICS_PLAN_2026-09-22.md §2 (authoritative for this file).
Reads history/panel_16y.parquet (as-of indicators + fwd/mfe/mae) and replays the
live tool's setup families over it → history/signals_16y.parquet.

Flags
-----
  (default)          build every year, one part per year (history/.parts_signals_16y/)
  --years 2010,2011  build only those years
  --assemble         concatenate the parts -> history/signals_16y.parquet
  --max-date D       as-of test hook: ignore every session after D
  --out PATH / --parts DIR   overrides (the verifier's determinism / as-of runs)

═══════════════════════════════════════════════════════════════════════════════
1. FAMILY INVENTORY — the canonical list, with file:line provenance
═══════════════════════════════════════════════════════════════════════════════
The live tool tags a symbol-session with zero or more *setup tags*; exactly one
owns the published trade plan by the guide's priority (build_theme_matrix.py
:2688-2742 PLAN_PRIORITY / plan_owner). Evidence tags never own a plan (:2686).

The 130-day track record speaks four families (tools/build_track_record.py:189-194):

    FAMILIES      = ("EP","IPO","PULLBACK","SQUEEZE")
    FAMILY_SETUPS = {"EP":("EP_EVENT","EP_DELAYED","UNVERIFIED","EP_AHEAD",
                           "DAY1_EP","DELAYED_EP"),
                     "IPO":("IPO_BREAKOUT","IPO_SETUP"),
                     "PULLBACK":("MA_PULLBACK",), "SQUEEZE":("SQUEEZE",)}

The tape carries the TEN plan-owning families (tag→family collapse of
build_track_record.py:190-194 applied to the payload's own vocabulary) plus a
`tr_family` column, so the S2 cube can cut either way:

 tape family     live tag(s)                rule (provenance)                       tr_family
 -------------   ------------------------   -------------------------------------   ---------
 EP              EP_EVENT, EP_DELAYED,      build_theme_matrix.py:3577-3644         EP
                 UNVERIFIED                 (OUR: signature only — header §2b)
 IPO             IPO_BREAKOUT, IPO_SETUP    build_theme_matrix.py:3464-3478         IPO
 MA_PULLBACK     MA_PULLBACK                build_theme_matrix.py:3662-3686         PULLBACK
 SQUEEZE         SQUEEZE                    build_theme_matrix.py:3688-3712         SQUEEZE
 UNDERCUT_RALLY  UNDERCUT_RALLY             unidesk/research/usic_setups.py:154-185  —
 HVC_RECLAIM     HVC_RECLAIM                unidesk/research/usic_setups.py:40-76    —
 MA_RECLAIM      MA_RECLAIM                 unidesk/research/usic_setups.py:79-116   —
 BASE_ON_BASE    BASE_ON_BASE               unidesk/research/usic_setups.py:216-267  —
 FLAT_BASE_CHEAT FLAT_BASE_CHEAT            unidesk/research/usic_setups.py:119-151  —
 AVWAP_PP        AVWAP_PP                   usic_setups.py:318-373 +                —
                                            build_theme_matrix.py:3738-3745
Not in the tape (disclosed, never silently dropped):
  EP_AHEAD  (:3646-3660) — needs the earnings calendar; the store
            (data/reference/earnings_events) covers 2026-01-14..2026-09-16 only,
            so it cannot be replayed over 16 years.
  REACTOR_SURGE / ACCUM_IN_BASE / THREE_BAR_RESET / D2_CONTINUATION — evidence
            tags (:2686, usic_setups.py:188,270): no pivot, no stop, no R.

`owner` = the first tape family present in PLAN_PRIORITY order
EP > IPO > UNDERCUT_RALLY > HVC_RECLAIM > MA_RECLAIM > BASE_ON_BASE >
MA_PULLBACK > SQUEEZE > FLAT_BASE_CHEAT > AVWAP_PP (:2692-2705). Every row
carries ITS OWN family's §2.4 pivot/stop (compute_plan_fields' branch for that
family, :2872-2976), so a symbol-session's owner row reproduces the live
published planPivot/planStop; non-owner rows are additional per-family readings.

═══════════════════════════════════════════════════════════════════════════════
2. THE PIVOT / BASE PORT — and every OUR-DEFINITION in this file
═══════════════════════════════════════════════════════════════════════════════
(a) BASE BOX (ported). The payload's baseHi/baseLo come from the nightly base
store (tools/write_base_store.py, G45/G48 v2) via build_theme_matrix.py:3125-3154
→ the CURRENT consolidation (status open/failed). detect_base() below reproduces
write_base_store.py:70-180 bar for bar: >= 10 sessions, depth <= 35%, window ends
at t, shortest window first (start_off 10,15,…), trend context close[start_idx] >=
0.95 x EMA50(start_idx) with EMA50 seeded on the symbol's first close
(:94-103,150-153), min_ctx 50 / young-listing gate (:159-160). Divergences
(disclosed): the store reads raw bhavcopy, this port reads the panel (float32;
EQ/BE/BZ; rows the panel dropped per build_theme_matrix.py:282-350 are absent) →
a pivot/base_low can move by <=0.01.
    When the store has NO current base for the symbol, the payload publishes the
box a firing detector set as a side effect (:3854-3856) — the chain IPO → EP →
MA_PULLBACK → SQUEEZE, each filling only while the box is still empty
(:3473-3478, :3600-3601/:3643-3644, :3684-3686, :3710-3712), then normalised
(base_lo = base_hi*0.95 when missing/>= pivot, :3749-3752). Both are ported: the
tape's base_hi/base_lo are the PUBLISHED box (store first, else the chain), and
the base families' plans use exactly those levels. baseStart/baseYoung stay
store-only (the payload publishes them from the store only, :3856,:3938).
(b) EP — OUR PROXY. The live EP tags need the earnings store (EP_EVENT = a
same-day results filing, EP_DELAYED = a filing 2-15 sessions back with
hold_level / consol_drift gates, :3589-3644); that store covers 2026 only. The
tape's EP is therefore the signature gate alone (:3578-3583): gap >=
max(3.5,1.5xADR) or change >= max(5.0,2xADR) or an upper-circuit lock, with
rvol >= 2.2 (or rvol >= 1.8 and turnover >= 10 Cr) and turnover >= 1 Cr. Tape
EP = {EP_EVENT, UNVERIFIED} plus the signature part of EP_DELAYED; the
non-signature EP_DELAYED branch is NOT reproduced. Circuit lock (live UC_RISK) is
OUR rule: o == h == l == c and c > prev_close.
(c) IPO listing gate — PORTED from the live store: is_ipo = the symbol's listing
date (REPO/EQUITY_L.csv + SME_EQUITY_L.csv via build_theme_matrix.py:166-186)
is within 365 calendar days of t (:3058,3447); a symbol with no listing date is
never IPO (as in the live tool). `listed_sessions` is the payload's own quantity
(sessions at/after the listing date inside the loaded window, 253-bar cap,
:3117-3127) — NOT the panel's corpus-based column, which counts from the corpus
start and would call every 2010 symbol "young"; the tape also carries `bars`
(the symbol's panel bars at t) so that era bias stays visible.
(d) MA_PULLBACK rs_qual — PORTED, not proxied: rs63_pp/rs20_pp are recomputed
from the panel as the symbol's 63/21-session compounded change minus the
session's market MEDIAN of the same window (:3070-3083,3377-3382).
(e) SQUEEZE skips ETFs in the live detector (:3689) and the payload strips setups from
every ETF row (W15-F4, :3933). The panel carries no ETF flag, so the port applies the
ETF_SYMBOLS list below (the payload's own etfRows on 2026-09-21/22, 350 names) to all
history — OUR rule, disclosed.
(f) AVWAP_PP — the AVWAP is anchored at the loaded window's first bar, so the
port uses a trailing 253-bar window (load_canonical_data(253)).
(g) ADR band — OUR rule (the plan names tight/normal/wide but fixes no cut):
tight < 3.5%, normal 3.5-5.5%, wide > 5.5% (panel adr20_pct p33/p67 = 3.56/5.15).
(h) RS tercile — OUR rule: rs63_pctile <= 33.3 low, <= 66.7 mid, else high.
(i) listed bucket — OUR rule: young <= 90 (the §2.5 IPO band), 91-252 first year,
253-756 1-3y, > 756 seasoned.
(j) dist bucket — the plan's own buckets (§2): below (price still under the
pivot), past 0-1 / 1-2 / 2-5 / 5+ percent past the pivot.
(k) EP setup-age proxy — OUR rule: the family's consecutive firing streak
(session gap <= 7 days), capped at 3, feeding levels.js's EP_YOUNG band.
(l) levels.js ported: stopPct = ((pivot-stop)/pivot)*100 (:128); stopAdr =
stopPct/adr20_pct (:129,217-220); bands normal 2.5 / wide 4.0 (base), 3.5 / 5.0
(IPO or young EP), refuse when stopPct > 25 (:199-207,140-143); distPct =
((pivot-px)/min(px,pivot))*100 (:86-87); wideTolerance = listed_sessions <= 90
(IPO) or (EP and age 1..3) (:72-74). The cost-viability floor needs capital and
is not applied; risk profile = standard (:203-206).
(m) BASE_ON_BASE pivot/stop: the tool uses the published base box and falls back
to the detector's cited leg_high / base2_shelf_low only when the box is missing
(:2876-2884) — both ported; the box wins when it exists.
(n) The live SQUEEZE/FLAT_BASE_CHEAT/UNDERCUT_RALLY/AVWAP_PP pivots use the
signal-day or box high/low as written in compute_plan_fields (:2907-2976).

As-of law: every field is computed from data <= t (the base scan, all rolling
windows and the rs medians end at t). fwd/mfe/mae come from the panel; fwd126 is
recomputed with the panel's own formula (tools/build_history_panel.py:146-147).
Determinism: no wall clock, no dict-order dependence; one part file per year.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent            # SatMaps/tools
SATMAPS = HERE.parent                             # SatMaps
HISTORY = SATMAPS / "history"
PANEL = HISTORY / "panel_16y.parquet"
OUT = HISTORY / "signals_16y.parquet"
PARTS = HISTORY / ".parts_signals_16y"

BACK_BUFFER = 260        # sessions of lookback loaded before each year
FWD_BUFFER = 130         # sessions after each year (fwd126)

FAMILIES = ("EP", "IPO", "UNDERCUT_RALLY", "HVC_RECLAIM", "MA_RECLAIM",
            "BASE_ON_BASE", "MA_PULLBACK", "SQUEEZE", "FLAT_BASE_CHEAT", "AVWAP_PP")
OWNER_ORDER = FAMILIES                      # PLAN_PRIORITY order, collapsed to tape families
TR_FAMILY = {"EP": "EP", "IPO": "IPO", "MA_PULLBACK": "PULLBACK", "SQUEEZE": "SQUEEZE"}
FAM_CODE = {f: i for i, f in enumerate(FAMILIES)}

# The live payload's ETF universe (etfRows of market_map_2026-09-21/22) — ETFs never
# carry tactical setups (build_theme_matrix.py:3933, W15-F4), so the tape excludes
# them. OUR rule: the panel has no ETF flag, so the CURRENT published list is applied
# to all history (a name that became an ETF later is excluded from its earlier bars).
ETF_SYMBOLS = frozenset((
    "ABGSEC", "ABSL10BANK", "ABSLBANETF", "ABSLLIQUID", "ABSLMSCIN", "ABSLNN50ET", "ABSLPSE", "ALPHA", "ALPHAETF", "ALPL30IETF",
    "AONEGOLD", "AONELIQUID", "AONENIFTY", "AONESILVER", "AONETMMQ50", "AONETOTAL", "AUTOBEES", "AUTOIETF", "BANK10ADD", "BANK10BETF",
    "BANKADD", "BANKBEES", "BANKBETA", "BANKBETF", "BANKETF", "BANKIETF", "BANKNIFTY1", "BANKPSU", "BBETF0432", "BBNPNBETF",
    "BBNPPGOLD", "BFSI", "BNKETFAXIS", "BSE500IETF", "BSLGOLDETF", "BSLNIFTY", "BSLSENETFG", "CASHIETF", "CEMNTGROWW", "CHEMICAL",
    "CHOICEGOLD", "COMMOIETF", "CONS", "CONSUMAXIS", "CONSUMBEES", "CONSUMER", "CONSUMIETF", "CPSEETF", "DEFENCE", "DIVIDEND",
    "DIVOPPBEES", "EBANK10", "EBANKNIFTY", "EBBETF0430", "EBBETF0431", "EBBETF0433", "ECAPINSURE", "EGOLD", "ELIQUID", "ELM250",
    "ELMDIV", "EMETAL", "EMULTIMQ", "ENERGY", "ENERGYAXIS", "ENEXT50", "ENIFTY", "EQUAL200", "EQUAL50", "EQUAL50ADD",
    "ESENSEX", "ESG", "ESILVER", "EVIETF", "EVINDIA", "FINIETF", "FLEXIADD", "FMCGADD", "FMCGIETF", "GILT10BETA",
    "GILT5BETA", "GILT5YBEES", "GOLD1", "GOLD360", "GOLDADD", "GOLDAXIS", "GOLDBEES", "GOLDBETA", "GOLDBND", "GOLDCASE",
    "GOLDETF", "GOLDIETF", "GROWWCAPM", "GROWWCHEM", "GROWWDEFNC", "GROWWEV", "GROWWGOLD", "GROWWHOSPI", "GROWWLIQID", "GROWWLOVOL",
    "GROWWMC150", "GROWWMETAL", "GROWWMOM50", "GROWWN200", "GROWWNET", "GROWWNIFTY", "GROWWNXT50", "GROWWPOWER", "GROWWPSE", "GROWWPSUBK",
    "GROWWRAIL", "GROWWRLTY", "GROWWSC250", "GROWWSLVR", "GSEC10ABSL", "GSEC10ADD", "GSEC10IETF", "GSEC10YEAR", "GSEC5IETF", "HDFCBSE500",
    "HDFCGOLD", "HDFCGROWTH", "HDFCLIQUID", "HDFCLOWVOL", "HDFCMID150", "HDFCMOMENT", "HDFCNEXT50", "HDFCNIF100", "HDFCNIFBAN", "HDFCNIFIT",
    "HDFCNIFTY", "HDFCNIMEG", "HDFCPSUBK", "HDFCPVTBAN", "HDFCQUAL", "HDFCSENSEX", "HDFCSILVER", "HDFCSML250", "HDFCVALUE", "HEALTHADD",
    "HEALTHAXIS", "HEALTHCARE", "HEALTHIETF", "HEALTHY", "HNGSNGBEES", "HSBCGOLD", "HYBRIDETF", "ICICIB22", "IDFNIFTYET", "INFRA",
    "INFRABEES", "INFRAIETF", "INSUREIETF", "INTERNET", "IT", "ITADD", "ITAXIS", "ITBEES", "ITBETA", "ITETF",
    "ITIETF", "IVZBANKNF", "IVZINGOLD", "IVZINNIFTY", "IVZSENSEX", "JUNIORBEES", "LARGEMID50", "LICMFGOLD", "LICNETFGSC", "LICNETFN50",
    "LICNETFSEN", "LICNFNHGP", "LICNMID100", "LIQGRWBEES", "LIQUID", "LIQUID1", "LIQUIDADD", "LIQUIDBEES", "LIQUIDBETA", "LIQUIDBETF",
    "LIQUIDCASE", "LIQUIDETF", "LIQUIDIETF", "LIQUIDPLUS", "LIQUIDSBI", "LIQUIDSHRI", "LOWVOL", "LOWVOL1", "LOWVOLIETF", "LTGILTBEES",
    "LTGILTCASE", "MAFANG", "MAHKTECH", "MAKEINDIA", "MANUFGBEES", "MASPTOP50", "METAL", "METALIETF", "MID150", "MID150BEES",
    "MID150CASE", "MIDBANKADD", "MIDCAP", "MIDCAPADD", "MIDCAPBETA", "MIDCAPETF", "MIDCAPIETF", "MIDQ50ADD", "MIDSELIETF", "MIDSMALL",
    "MNC", "MOALPHA50", "MOBANK10", "MOCAPITAL", "MODEFENCE", "MOENERGY", "MOGOLD", "MOGSEC", "MOHEALTH", "MOINFRA",
    "MOIPO", "MOLOWVOL", "MOM100", "MOM30IETF", "MOM50", "MOMENTUM", "MOMENTUM30", "MOMENTUM50", "MOMETAL", "MOMGF",
    "MOMIDMTM", "MOMMIDCAP", "MOMNC", "MOMOMENTUM", "MON100", "MON50EQUAL", "MONEXT50", "MONIFTY100", "MONIFTY500", "MONQ50",
    "MOOILGAS", "MOPSE", "MOQUALITY", "MOREALTY", "MOSERVICE", "MOSILVER", "MOSMALL250", "MOTOUR", "MOVALUE", "MSCI360",
    "MSCIADD", "MSCIINDIA", "MULTICAP", "NETF", "NEXT30ADD", "NEXT50", "NEXT50ADD", "NEXT50BETA", "NEXT50ETF", "NEXT50IETF",
    "NIF100BEES", "NIF100IETF", "NIF500BETA", "NIFTY1", "NIFTY100EW", "NIFTYADD", "NIFTYAXIS", "NIFTYBEES", "NIFTYBETA", "NIFTYBETF",
    "NIFTYCASE", "NIFTYETF", "NIFTYIETF", "NIFTYJBLK", "NIFTYQLITY", "NPBET", "NV20", "NV20BEES", "NV20IETF", "OILIETF",
    "PHARMABEES", "PSUBANK", "PSUBANKADD", "PSUBNKBEES", "PSUBNKIETF", "PVTBANIETF", "PVTBANK", "PVTBANKADD", "PVTBKGROWW", "QGOLDHALF",
    "QNIFTY", "QUAL30IETF", "QUALITY30", "SBIBPB", "SBIETFCON", "SBIETFIT", "SBIETFPB", "SBIETFQLTY", "SBILIQETF", "SBIMIDMOM",
    "SBINEQWETF", "SBINMID150", "SBISILVER", "SBISMLETF", "SBIVALETF", "SELECTIPO", "SENSEXADD", "SENSEXAXIS", "SENSEXBETA", "SENSEXETF",
    "SENSEXIETF", "SETF10GILT", "SETFGOLD", "SETFNIF50", "SETFNIFBK", "SETFNN50", "SHARIABEES", "SILVER", "SILVER001", "SILVER1",
    "SILVER360", "SILVERADD", "SILVERAG", "SILVERAXIS", "SILVERBEES", "SILVERBETA", "SILVERBND", "SILVERCASE", "SILVERIETF", "SMALL250",
    "SMALLADD", "SMALLCAP", "SMALLGROWW", "SMALLIETF", "SML100CASE", "SNXT30BEES", "SNXT50BETA", "TATAGOLD", "TATSILV", "TECH",
    "TNIDETF", "TOP100CASE", "TOP10ADD", "TOP15IETF", "TOP20", "TWCGOLDETF", "UNIONGOLD", "VAL30IETF", "VALUE", "VALUEAXIS",
))

PANEL_COLS = ["date", "sym", "o", "h", "l", "c", "prev_close", "volume", "turnover_inr",
              "adr20_pct", "atr20", "rvol20", "sma50", "sma200", "rs63_pctile",
              "listed_sessions", "stage_w", "rmv", "is_tight", "squeeze_ttm",
              "pocket_pivot", "tightness",
              "fwd1", "fwd3", "fwd5", "fwd10", "fwd21", "fwd63",
              "mfe21", "mae21", "mfe63", "mae63"]

# levels.js constants (ported; file:line in the header)
BASE_STOP_NORMAL, BASE_STOP_WIDE = 2.5, 4.0            # levels.js:201
IPO_STOP_NORMAL, IPO_STOP_WIDE = 3.5, 5.0              # levels.js:202
REFUSE_STOP_PCT = 25.0                                 # levels.js:207
IPO_SESSIONS = 90                                      # levels.js:211
EP_YOUNG_SESSIONS = 3                                  # levels.js:212
ADR_TIGHT_MAX, ADR_WIDE_MIN = 3.5, 5.5                 # (g) OUR
BASE_WIDTHS = tuple(range(10, 120, 5))                 # write_base_store.py:164

OUT_SCHEMA = pa.schema([
    ("date", pa.date32()), ("sym", pa.string()), ("family", pa.string()),
    ("tr_family", pa.string()), ("owner", pa.bool_()),
    ("close", pa.float32()), ("pivot", pa.float32()), ("stop", pa.float32()),
    ("stop_pct", pa.float32()), ("stop_adr", pa.float32()), ("stop_band", pa.string()),
    ("dist_to_pivot_pct", pa.float32()), ("dist_bucket", pa.string()),
    ("adr20_pct", pa.float32()), ("adr_band", pa.string()),
    ("rs63_pctile", pa.float32()), ("rs_tercile", pa.string()),
    ("stage_w", pa.float32()), ("wStage", pa.float32()),
    ("rmv", pa.float32()), ("tight", pa.bool_()), ("squeeze_ttm", pa.float32()),
    ("pocket_pivot", pa.float32()), ("tightness", pa.float32()),
    ("listed_sessions", pa.float32()), ("bars", pa.int32()), ("listed_bucket", pa.string()),
    ("base_hi", pa.float32()), ("base_lo", pa.float32()), ("base_start", pa.date32()),
    ("base_status", pa.string()), ("base_young", pa.bool_()), ("setup_age", pa.int8()),
    ("fwd1", pa.float32()), ("fwd3", pa.float32()), ("fwd5", pa.float32()),
    ("fwd10", pa.float32()), ("fwd21", pa.float32()), ("fwd63", pa.float32()),
    ("fwd126", pa.float32()),
    ("mfe21", pa.float32()), ("mae21", pa.float32()), ("mfe63", pa.float32()), ("mae63", pa.float32()),
    ("r1", pa.float32()), ("r3", pa.float32()), ("r5", pa.float32()),
    ("r10", pa.float32()), ("r21", pa.float32()), ("r63", pa.float32()), ("r126", pa.float32()),
])


# ═══════════════════════════════════════════════════════════════════════════
# rolling helpers (trailing windows inclusive of t; NaN outside warmup)
# ═══════════════════════════════════════════════════════════════════════════

def roll(a: np.ndarray, w: int, how: str) -> np.ndarray:
    n = a.shape[0]
    out = np.full(n, np.nan, dtype=np.float64)
    if w <= 0 or n < w:
        return out
    sw = np.lib.stride_tricks.sliding_window_view(a, w)
    out[w - 1:] = sw.max(axis=1) if how == "max" else (sw.min(axis=1) if how == "min" else sw.mean(axis=1))
    return out


def shift(a: np.ndarray, k: int) -> np.ndarray:
    """out[t] = a[t-k]; NaN for t < k."""
    out = np.full(a.shape[0], np.nan, dtype=np.float64)
    if k < a.shape[0]:
        out[k:] = a[:a.shape[0] - k]
    return out


def true_range(h, l, c) -> np.ndarray:
    pc = shift(c, 1)
    return np.maximum(np.maximum(h - l, np.abs(h - pc)), np.abs(l - pc))


def windowed_ema(c: np.ndarray, span: int, seed_len: int) -> np.ndarray:
    """The detector's windowed EMA (build_theme_matrix.py:3666-3673, _ema_last
    :2776-2786): seed = closes[t-seed_len+1], then seed_len-1 EMA steps → the
    value at t is a fixed kernel of the last seed_len closes."""
    n = c.shape[0]
    out = np.full(n, np.nan, dtype=np.float64)
    if n < seed_len:
        return out
    k = 2.0 / (span + 1.0)
    kern = np.empty(seed_len, dtype=np.float64)
    kern[0] = (1.0 - k) ** (seed_len - 1)
    for j in range(1, seed_len):
        kern[j] = k * (1.0 - k) ** (seed_len - 1 - j)
    out[seed_len - 1:] = np.lib.stride_tricks.sliding_window_view(c, seed_len) @ kern
    return out


def ema_full(c: np.ndarray, span: int) -> np.ndarray:
    """Full-series EMA seeded on the first value (write_base_store.py:150-153,
    usic_setups.py:21-28). The seed's weight decays by (1-2/(span+1))^k → <1e-6
    after 60 bars, so the port matches the live 253-bar window."""
    return pd.Series(c).ewm(alpha=2.0 / (span + 1.0), adjust=False).mean().to_numpy()


def listing_dates() -> dict:
    """Port of build_theme_matrix.py:166-186 — the live tool's own listing store
    (REPO/EQUITY_L.csv + SME_EQUITY_L.csv, 'DATE OF LISTING'). Symbols absent
    from both files have no listing date (the live tool then never tags them IPO)."""
    out = {}
    repo = SATMAPS.parent
    for path, sym_col, date_col in ((repo / "EQUITY_L.csv", "SYMBOL", "DATE OF LISTING"),
                                    (repo / "SME_EQUITY_L.csv", "SYMBOL", "DATE_OF_LISTING")):
        if not path.exists():
            continue
        frame = pd.read_csv(path, encoding="utf-8-sig")
        frame.columns = [c.strip() for c in frame.columns]
        if sym_col not in frame.columns or date_col not in frame.columns:
            continue
        for symbol, raw in zip(frame[sym_col], frame[date_col]):
            text = str(raw).strip()
            for fmt in ("%d-%b-%Y", "%d-%b-%y"):
                try:
                    out[str(symbol).strip().upper()] = dt.datetime.strptime(text, fmt).date()
                    break
                except ValueError:
                    continue
    return out


# ═══════════════════════════════════════════════════════════════════════════
# base box port (write_base_store.py:70-180 — current base only)
# ═══════════════════════════════════════════════════════════════════════════

def detect_base(h, l, c):
    """Current consolidation as of every t. Returns (pivot, base_low, start_idx,
    status, young) — NaN/-1/'' where no base exists.

    Every n-dependent gate uses the bar count AS OF t (write_base_store.py loads
    the symbol's full history up to the session: :132-137), never the chunk's
    total, so the port is causal and chunk-boundary independent."""
    n = c.shape[0]
    i = np.arange(n)
    navail = i + 1                                        # bars up to t (= the store's n)
    pivot = np.full(n, np.nan)
    low = np.full(n, np.nan)
    start = np.full(n, -1, dtype=np.int64)
    young = navail < 50                                   # :159
    min_ctx = np.where(navail >= 50, 50, np.maximum(10, (navail * 40) // 100))   # :160
    e50 = ema_full(c, 50)
    ema_ok_pt = c >= 0.95 * e50                      # :101
    chosen = np.zeros(n, dtype=bool)
    for w in BASE_WIDTHS:
        rmax = roll(h, w, "max")
        rmin = roll(l, w, "min")
        with np.errstate(invalid="ignore", divide="ignore"):
            depth_ok = (rmax > rmin) & ((rmax - rmin) / rmax * 100.0 <= 35.0)   # :86-90
        sidx = i - w + 1
        ctx_ok = sidx >= min_ctx                                             # :166-167
        in_scan = (w < 120) & (w < navail - 5)                               # range(10, min(120, n-5), 5)
        eok = np.zeros(n, dtype=bool)
        m = sidx >= 0
        eok[m] = ema_ok_pt[sidx[m]]                                          # :94-102
        take = depth_ok & ctx_ok & eok & (sidx >= 0) & in_scan & ~chosen
        pivot[take] = np.round(rmax[take], 2)
        low[take] = np.round(rmin[take], 2)
        start[take] = sidx[take]
        chosen |= take
    status = np.where(chosen, np.where(c < low, "failed", "open"), "")
    return pivot, low, start, status, young


# ═══════════════════════════════════════════════════════════════════════════
# the ten detectors — one symbol at a time, vectorised over its bars
# ═══════════════════════════════════════════════════════════════════════════

def symbol_signals(A: dict, store_hi, store_lo):
    """A = one symbol's chronological arrays. Returns a list of
    (idx, family, pivot, stop) — one entry per firing family."""
    n = A["n"]
    o, h, l, c, pc, v = A["o"], A["h"], A["l"], A["c"], A["prev_close"], A["volume"]
    adr, rvol = A["adr20_pct"], A["rvol20"]
    turn_cr = A["turnover_inr"] / 1e7
    i = np.arange(n)
    out = []
    # (adr20_val or 2.5) — the live EP thresholds use 2.5 when ADR is absent
    adr_eff = np.where(np.isfinite(adr) & (adr > 0), adr, 2.5)

    # ── EP (:3577-3592) — OUR proxy, header §2(b) ──────────────────────────
    with np.errstate(invalid="ignore", divide="ignore"):
        gap = 100.0 * (o / pc - 1.0)
        chg = 100.0 * (c / pc - 1.0)
    ep_move = ((gap >= np.maximum(3.5, 1.5 * adr_eff)) | (chg >= np.maximum(5.0, 2.0 * adr_eff))
               | ((o == h) & (h == l) & (l == c) & (c > pc)))
    ep_vol = (rvol >= 2.2) | ((turn_cr >= 10.0) & (rvol >= 1.8))
    ep_fire = ep_move & ep_vol & (c > 0) & (turn_cr >= 1.0)
    out.append((np.flatnonzero(ep_fire), "EP", h.copy(), l.copy()))

    # ── IPO (:3464-3478) — the listing gate is the live store, ported ──────
    # highs[-20:-1] is 19 bars ([t-19, t-1]); n_hist >= 20 is i >= 19
    ph20, pl20 = shift(roll(h, 19, "max"), 1), shift(roll(l, 19, "min"), 1)
    ph_all, pl_all = shift(np.maximum.accumulate(h), 1), shift(np.minimum.accumulate(l), 1)
    use20 = i >= 19
    prior_hi = np.where(use20, ph20, ph_all)
    prior_lo = np.where(use20, pl20, pl_all)
    with np.errstate(invalid="ignore", divide="ignore"):
        base_depth = (prior_hi - prior_lo) / prior_hi
    is_ipo = A["is_ipo"] & (i >= 11) & (base_depth <= 0.28)
    ipo_bo = is_ipo & (c >= prior_hi) & (np.isnan(rvol) | (rvol >= 1.4) | (turn_cr >= 1.0))
    ipo_set = is_ipo & ~ipo_bo & (c >= prior_lo) & (c >= 0.96 * prior_hi) & (c < prior_hi)
    ipo_fire = ipo_bo | ipo_set
    # (the IPO plan is appended below: it uses the PUBLISHED box — compute_plan_fields
    #  :2942-2946 — which is the store box when the store has one, else prior_hi/lo)

    # ── MA_PULLBACK (:3662-3686) ───────────────────────────────────────────
    e10w, e20w = windowed_ema(c, 10, 20), windowed_ema(c, 20, 30)
    sma20 = roll(c, 20, "mean")
    trend_ok = (np.isfinite(A["sma50"]) & (c > A["sma50"])
                & np.isfinite(A["sma200"]) & (c > A["sma200"]))
    with np.errstate(invalid="ignore", divide="ignore"):
        d10 = np.abs(c - e10w) / c
        d20 = np.abs(c - e20w) / c
        ds20 = np.where(sma20 > 0, np.abs(c - sma20) / c, 1.0)
    mp_fire = (trend_ok & ((d10 <= 0.02) | (d20 <= 0.02) | (ds20 <= 0.02))
               & (rvol <= 1.2) & (roll(h, 10, "max") >= c * 1.02)
               & ((A["rs63_pp"] >= 2.5) | (A["rs20_pp"] >= 1.0)) & (i >= 19))
    pv = np.full(n, np.nan)
    st = np.full(n, np.nan)
    if n >= 5 and mp_fire.any():
        pull_i = np.full(n, -1, dtype=np.int64)
        pull_i[4:] = np.arange(n - 4) + np.argmin(np.lib.stride_tricks.sliding_window_view(l, 5), axis=1)
        ok = mp_fire & (pull_i >= 0)
        pi = pull_i[ok]
        pv[ok] = h[pi]
        st[ok] = l[pi]
        ma_cands = np.vstack([e10w[ok], e20w[ok], sma20[ok]])
        px = c[ok]
        dist = np.where(np.isfinite(ma_cands), np.abs(ma_cands - px), np.inf)
        ma = ma_cands[np.argmin(dist, axis=0), np.arange(px.shape[0])]
        ma_stop = ma - 0.25 * (adr[ok] / 100.0 * px)
        st[ok] = np.where(np.isfinite(ma_stop) & (ma_stop < st[ok]), ma_stop, st[ok])
    out.append((np.flatnonzero(mp_fire), "MA_PULLBACK", pv, st))

    # ── SQUEEZE (:3688-3712) ───────────────────────────────────────────────
    tr = true_range(h, l, c)
    with np.errstate(invalid="ignore", divide="ignore"):
        ratio_now = roll(tr, 5, "mean") / roll(tr, 20, "mean")
        ratio_prev = shift(roll(tr, 5, "mean"), 1) / shift(roll(tr, 20, "mean"), 1)
        atrp20 = A["atr20"] / c * 100.0
    box_hi, box_lo = roll(h, 10, "max"), roll(l, 10, "min")
    sq_fire = ((i >= 24) & (atrp20 >= 1.5) & (ratio_now < 0.78) & (ratio_prev < 0.82)
               & ((box_hi - box_lo) / c <= 0.12) & (c > A["sma50"]) & (sma20 < c)
               & (rvol <= 1.25))
    out.append((np.flatnonzero(sq_fire), "SQUEEZE", box_hi.copy(), box_lo.copy()))

    # ── the detector-chain ad-hoc base box (:3464-3712, normalised :3749-3752) ──
    # The payload publishes base_store.pivot when the store has a current base for
    # the symbol, else the box a firing detector set as a side effect (:3854-3856).
    # Chain order = execution order: IPO → EP → MA_PULLBACK → SQUEEZE, each filling
    # only while the box is still empty.
    adhoc_hi = np.full(n, np.nan)
    adhoc_lo = np.full(n, np.nan)

    def _fill(mask, hi_v, lo_v):
        m = mask & ~np.isfinite(adhoc_hi)
        adhoc_hi[m] = hi_v[m]
        adhoc_lo[m] = lo_v[m]

    _fill(ipo_bo | ipo_set, prior_hi, prior_lo)          # :3473-3478
    _fill(ep_fire, h, l)                                 # :3600-3601 / :3643-3644 (day 1)
    _fill(mp_fire, roll(h, 10, "max"), roll(l, 5, "min"))  # :3684-3686
    _fill(sq_fire, box_hi, box_lo)                       # :3710-3712
    bad_lo = np.isfinite(adhoc_hi) & (~np.isfinite(adhoc_lo) | (adhoc_lo >= adhoc_hi) | (adhoc_lo <= 0))
    adhoc_lo[bad_lo] = np.round(adhoc_hi[bad_lo] * 0.95, 2)   # :3750-3752

    # published box = store box when the store has a current base, else the ad-hoc box
    eff_hi = np.where(np.isfinite(store_hi), store_hi, adhoc_hi)
    eff_lo = np.where(np.isfinite(store_hi), store_lo, adhoc_lo)
    # the IPO plan is the published box (:2942-2946), so it lands here
    out.append((np.flatnonzero(ipo_fire), "IPO", eff_hi.copy(), eff_lo.copy()))

    # ── USIC block (only when the loaded window has >= 35 bars, :3720) ─────
    if n >= 35:
        # HVC_RECLAIM (usic_setups.py:40-76)
        vma20 = roll(v, 20, "mean")
        hvc_flag = np.isfinite(vma20) & (v >= 2.5 * vma20)
        run = np.maximum.accumulate(np.where(hvc_flag, i, -1))
        anchor = np.full(n, -1, dtype=np.int64)
        anchor[1:] = run[:-1]                                  # scan ends at n-2 (today excluded)
        # the live scan is range(n-2, max(n-1-15, 0), -1) → i in [n-15, n-2] = [t-15, t-1]
        valid_anchor = (anchor >= 0) & (anchor >= i - 15) & (i >= 34)
        lvl = c[np.maximum(anchor, 0)]
        undercut = np.zeros(n, dtype=bool)
        for d in range(1, 16):                                 # anchor = t-d, window (anchor, t]
            sel = valid_anchor & (anchor == i - d)
            if sel.any():
                undercut |= sel & (roll(l, d, "min") < lvl)
        reclaim = (c >= lvl) & ((shift(c, 1) < lvl) | (l < lvl))
        out.append((np.flatnonzero(valid_anchor & undercut & reclaim), "HVC_RECLAIM",
                    eff_hi.copy(), eff_lo.copy()))

        # MA_RECLAIM (usic_setups.py:79-116)
        e10s, e20s = ema_full(c, 10), ema_full(c, 20)
        trend_r = (e10s > e20s) & (e20s > shift(roll(c, 50, "mean"), 1)) & (i >= 50)
        flushed = (shift(l, 1) < shift(e20s, 1)) | (shift(c, 1) < e20s) | (l < e20s)
        reclaimed = (c > e20s) & ((shift(c, 1) <= shift(e20s, 1)) | (l < e20s))
        mr_fire = trend_r & flushed & reclaimed & (v > shift(v, 1))
        out.append((np.flatnonzero(mr_fire), "MA_RECLAIM", eff_hi.copy(), eff_lo.copy()))

        # FLAT_BASE_CHEAT (usic_setups.py:119-151)
        ceiling = shift(roll(h, 19, "max"), 1)                 # highs[-20:-1] = 19 bars
        fbc_fire = ((0.97 * ceiling <= c) & (c <= ceiling)
                    & ((h - l) <= 0.65 * roll(tr, 15, "mean"))
                    & (v < 0.70 * shift(roll(v, 20, "mean"), 1)) & (i >= 34))
        out.append((np.flatnonzero(fbc_fire), "FLAT_BASE_CHEAT",
                    roll(h, 20, "max").copy(), roll(l, 20, "min").copy()))

        # UNDERCUT_RALLY (usic_setups.py:154-185; plan :2907-2917)
        swing = shift(roll(l, 18, "min"), 2)                   # lows[-20:-2]
        ur_fire = ((shift(l, 1) < swing) | (l < swing)) & (c > swing) & (i >= 21)
        ur_stop = l.copy()
        for k in (3, 2, 1):                                    # bars n-3..n-1
            cand = shift(l, k - 1)
            ur_stop = np.where((cand < swing) & (cand < ur_stop), cand, ur_stop)
        out.append((np.flatnonzero(ur_fire), "UNDERCUT_RALLY", h.copy(), ur_stop))

        # BASE_ON_BASE (usic_setups.py:216-267; plan fallback :2876-2884)
        if n >= 40:
            W = np.lib.stride_tricks.sliding_window_view(c, 40)
            rows = W.shape[0]
            tix = np.arange(39, n)
            first25 = W[:, :25]
            t1i = np.argmin(first25, axis=1)
            t1 = first25[np.arange(rows), t1i]
            ar = np.arange(40)
            masked = np.where(ar[None, :] >= t1i[:, None], W, -np.inf)
            lmi = np.argmax(masked, axis=1)
            leg_max = masked[np.arange(rows), lmi]
            shelf_min = np.where(ar[None, :] >= lmi[:, None], W, np.inf).min(axis=1)
            with np.errstate(invalid="ignore", divide="ignore"):
                depth1 = (leg_max - t1) / t1 * 100.0
                depth2 = (leg_max - shelf_min) / leg_max * 100.0
            n50 = np.minimum(50, i)          # n50 = min(50, n-1), n = the live window (<=253)
            # sma50_now = mean(closes[-n50:]); sma50_prev = sum(closes[-(n50+10):-10])/n50
            # — the prev slice is CLIPPED at bar 0 and still divided by n50 (:244-245)
            cum = np.cumsum(c)
            sma50_now = np.where(i >= 50, roll(c, 50, "mean"),
                                 (cum - c[0]) / np.maximum(i, 1))
            st_prev = np.maximum(0, i - n50 - 9)
            en_prev = i - 9                                     # exclusive; empty when <= st_prev
            ok_prev = en_prev > st_prev
            ps = np.zeros(n)
            last = np.maximum(en_prev - 1, 0)
            ps[ok_prev] = cum[last[ok_prev]] - np.where(st_prev[ok_prev] > 0,
                                                        cum[np.maximum(st_prev[ok_prev] - 1, 0)], 0.0)
            sma50_prev = np.where(n50 > 0, ps / np.maximum(n50, 1), 0.0)
            ma_rising = (sma50_now[tix] > sma50_prev[tix]) & (c[tix] > sma50_now[tix]) & (i[tix] >= 39)
            leg_mid = t1 + 0.5 * (leg_max - t1)
            bob_fire = ((depth2 <= 0.50 * depth1) & (c[tix] >= shelf_min) & (leg_max > t1)
                        & ma_rising & (shelf_min >= leg_mid))
            bob_idx = tix[bob_fire]
            bob_pivot = np.full(n, np.nan)
            bob_stop = np.full(n, np.nan)
            if bob_idx.size:
                bob_pivot[bob_idx] = leg_max[bob_fire]
                bob_stop[bob_idx] = shelf_min[bob_fire]
                has_box = np.isfinite(eff_hi[bob_idx]) & np.isfinite(eff_lo[bob_idx])
                bob_pivot[bob_idx[has_box]] = eff_hi[bob_idx[has_box]]
                bob_stop[bob_idx[has_box]] = eff_lo[bob_idx[has_box]]
            out.append((bob_idx, "BASE_ON_BASE", bob_pivot, bob_stop))

        # AVWAP_PP (usic_setups.py:318-373; :3738-3745)
        if n >= 11:
            anchor_i = np.zeros(n, dtype=np.int64)
            if n >= 20:
                anchor_i[19:] = np.arange(n - 19) + np.argmin(
                    np.lib.stride_tricks.sliding_window_view(l, 20), axis=1)
            down_vol = np.where(c < o, v, np.nan)
            max_down = pd.Series(down_vol).rolling(10, min_periods=1).max().shift(1).to_numpy()
            max_down = np.where(np.isfinite(max_down), max_down, 0.0)
            pp = (v >= 1.5 * max_down) & (c > o)
            typ = (h + l + c) / 3.0
            pv_cum, v_cum = np.cumsum(typ * v), np.cumsum(v)
            win = np.minimum(253, i + 1)
            sidx = i - win + 1
            prev_pv = np.where(sidx > 0, pv_cum[np.maximum(sidx - 1, 0)], 0.0)
            prev_v = np.where(sidx > 0, v_cum[np.maximum(sidx - 1, 0)], 0.0)
            ai = anchor_i
            typ_sub = (h[ai] + l[ai] + c[sidx]) / 3.0
            delta = (typ_sub - typ[sidx]) * v[sidx]
            with np.errstate(invalid="ignore", divide="ignore"):
                avwap = (pv_cum - prev_pv + delta) / (v_cum - prev_v)
            av_fire = pp & (np.abs(c - avwap) / avwap * 100.0 <= 2.0) & (c >= avwap) & (i >= 10)
            out.append((np.flatnonzero(av_fire), "AVWAP_PP", h.copy(), np.minimum(avwap, l)))
    return out, eff_hi, eff_lo


# ═══════════════════════════════════════════════════════════════════════════
# chunk driver
# ═══════════════════════════════════════════════════════════════════════════

def _owner_and_age(keys: np.ndarray, prio: np.ndarray, dates: np.ndarray):
    """owner = top-priority family on the same (date,sym); age = consecutive
    firing streak (gap <= 7 days), capped at 3. Vectorised."""
    order = np.lexsort((dates.astype("datetime64[D]").astype(np.int64), keys))
    sk = keys[order]
    starts = np.r_[0, np.flatnonzero(sk[1:] != sk[:-1]) + 1]
    ends = np.r_[starts[1:], sk.size]
    grp = np.repeat(np.arange(starts.size), ends - starts)
    minp = np.minimum.reduceat(prio[order], starts)
    own_sorted = prio[order] == minp[grp]
    owner = np.empty(keys.size, dtype=bool)
    owner[order] = own_sorted
    d_sorted = dates[order].astype("datetime64[D]")
    same_key = np.r_[False, sk[1:] == sk[:-1]]
    day_gap = np.r_[True, (d_sorted[1:] - d_sorted[:-1]).astype("timedelta64[D]").astype(np.int64) > 7]
    new = ~(same_key & ~day_gap)
    grp_start = np.maximum.accumulate(np.where(new, np.arange(sk.size), 0))
    streak = np.minimum(3, np.arange(sk.size) - grp_start + 1).astype(np.int8)
    age = np.empty(keys.size, dtype=np.int8)
    age[order] = streak
    return owner, age


def build_year(con, year: int, sessions: list, max_date):
    year_dates = [d for d in sessions if d.year == year and (max_date is None or d <= max_date)]
    if not year_dates:
        return None
    first_i = sessions.index(year_dates[0])
    last_i = sessions.index(year_dates[-1])
    start, end = sessions[max(0, first_i - BACK_BUFFER)], sessions[min(len(sessions) - 1, last_i + FWD_BUFFER)]
    cols = ", ".join(PANEL_COLS)
    df = con.execute(f"SELECT {cols} FROM '{PANEL.as_posix()}' "
                     f"WHERE date >= DATE '{start.isoformat()}' AND date <= DATE '{end.isoformat()}' "
                     f"ORDER BY sym, date").df()
    if df.empty:
        return None
    syms = df["sym"].to_numpy()
    A = {k: df[k].to_numpy() for k in df.columns if k != "sym"}
    A["sym"] = syms
    dates = A["date"].astype("datetime64[D]")
    bounds = np.r_[0, np.flatnonzero(syms[1:] != syms[:-1]) + 1, syms.size]
    m = syms.size
    # ── pass 1: base box, raw rs windows, fwd126 (chunk-aligned) ───────────
    b_hi, b_lo = np.full(m, np.nan), np.full(m, np.nan)
    b_start = np.full(m, -1, dtype=np.int64)
    b_status = np.empty(m, dtype=object)
    b_young = np.zeros(m, dtype=bool)
    rs63, rs20 = np.full(m, np.nan), np.full(m, np.nan)
    llive = np.full(m, np.nan)
    eff_hi, eff_lo = np.full(m, np.nan), np.full(m, np.nan)
    bars = np.zeros(m, dtype=np.int32)
    f126 = np.full(m, np.nan)
    for g in range(bounds.size - 1):
        a, b = bounds[g], bounds[g + 1]
        c = A["c"][a:b].astype(np.float64)
        p, lo_, si, st, yg = detect_base(A["h"][a:b].astype(np.float64),
                                         A["l"][a:b].astype(np.float64), c)
        b_hi[a:b], b_lo[a:b], b_start[a:b], b_status[a:b], b_young[a:b] = p, lo_, si, st, yg
        n = b - a
        bars[a:b] = np.arange(1, n + 1, dtype=np.int32)
        # rs63_pp/rs20_pp: compound_series of the ROUNDED daily changes
        # (build_theme_matrix.py:324,3070-3076) — the close ratio differs on
        # corporate-action sessions, the compounded changes are the live formula
        chg = np.round(100.0 * (c / A["prev_close"][a:b].astype(np.float64) - 1.0), 2)
        cum = np.cumsum(np.log1p(chg / 100.0))
        if n > 63:
            rs63[a + 63:b] = 100.0 * (np.exp(cum[63:] - cum[:-63]) - 1.0)
        if n > 21:
            rs20[a + 21:b] = 100.0 * (np.exp(cum[21:] - cum[:-21]) - 1.0)
        if n > 126:
            f126[a:b - 126] = 100.0 * (c[126:] / c[:-126] - 1.0)
    # market median per session (:3079-3083)
    med = pd.DataFrame({"d": dates, "a": rs63, "b": rs20}).groupby("d").median()
    med63 = med["a"].reindex(dates).to_numpy()
    med20 = med["b"].reindex(dates).to_numpy()
    # ── pass 2: detectors ──────────────────────────────────────────────────
    LISTED = listing_dates()
    out_idx, out_fam, out_piv, out_stop = [], [], [], []
    for g in range(bounds.size - 1):
        a, b = bounds[g], bounds[g + 1]
        if str(syms[a]).strip().upper() in ETF_SYMBOLS:
            continue                                  # ETFs never carry setups (W15-F4)
        S = {"n": b - a}
        for k in ("o", "h", "l", "c", "prev_close", "volume", "turnover_inr", "adr20_pct",
                  "atr20", "rvol20", "sma50", "sma200", "listed_sessions", "rs63_pctile",
                  "stage_w", "rmv", "squeeze_ttm", "pocket_pivot", "tightness"):
            S[k] = A[k][a:b].astype(np.float64)
        S["rs63_pp"] = rs63[a:b] - med63[a:b]
        S["rs20_pp"] = rs20[a:b] - med20[a:b]
        # the live listing store: is_ipo = listed within 365 calendar days
        # (build_theme_matrix.py:3058,3447) and listedSessions = sessions at/after
        # the listing date inside the loaded window (:3117-3127, 253-bar cap)
        ld = LISTED.get(str(syms[a]).strip().upper())
        n_loc = b - a
        if ld is not None:
            ld64 = np.datetime64(ld, "D")
            gap = (dates[a:b] - ld64).astype("timedelta64[D]").astype(np.int64)
            S["is_ipo"] = (gap >= 0) & (gap < 365)
            idx0 = int(np.searchsorted(dates[a:b], ld64))
            S["listed_live"] = np.full(n_loc, float(min(253, n_loc - idx0)))
        else:
            S["is_ipo"] = np.zeros(n_loc, dtype=bool)
            S["listed_live"] = np.full(n_loc, np.nan)
        llive[a:b] = S["listed_live"]
        res, e_hi, e_lo = symbol_signals(S, b_hi[a:b], b_lo[a:b])
        eff_hi[a:b], eff_lo[a:b] = e_hi, e_lo
        for idx, fam, piv, stp in res:
            if idx.size:
                out_idx.append(idx + a)
                out_fam.append(np.full(idx.size, FAM_CODE[fam], dtype=np.int16))
                out_piv.append(piv[idx])
                out_stop.append(stp[idx])
    if not out_idx:
        return None
    ridx = np.concatenate(out_idx)
    rfam = np.concatenate(out_fam)
    piv = np.concatenate(out_piv).astype(np.float64)
    stp = np.concatenate(out_stop).astype(np.float64)
    # the year's own sessions only
    dnum = dates.astype("datetime64[D]").astype(np.int64)
    ys = np.datetime64(year_dates[0], "D").astype(np.int64)
    ye = np.datetime64(year_dates[-1], "D").astype(np.int64)
    inyear = (dnum[ridx] >= ys) & (dnum[ridx] <= ye)
    ridx, rfam, piv, stp = ridx[inyear], rfam[inyear], piv[inyear], stp[inyear]
    valid = np.isfinite(piv) & np.isfinite(stp) & (piv > 0) & (stp > 0) & (stp < piv)
    drop = np.bincount(rfam[~valid], minlength=len(FAMILIES))
    if os.environ.get("SIG_DEBUG"):
        print(f"[debug] {year} chunk_rows={m} fires={ridx.size} "
              f"valid={int(valid.sum())} piv[:3]={piv[:3]} stp[:3]={stp[:3]} "
              f"fam[:3]={rfam[:3]}", flush=True)
    ridx, rfam, piv, stp = ridx[valid], rfam[valid], piv[valid], stp[valid]
    if ridx.size == 0:
        return None
    fam = np.array(FAMILIES, dtype=object)[rfam]
    g_ = lambda k: A[k][ridx]
    with np.errstate(invalid="ignore", divide="ignore"):
        stop_pct = (piv - stp) / piv * 100.0
        adr20 = g_("adr20_pct")
        stop_adr = np.where(adr20 > 0, stop_pct / adr20, np.nan)
        px = g_("c")
        dist_pct = (piv - px) / np.minimum(px, piv) * 100.0
        R = {f"r{k}": g_(f"fwd{k}") / stop_pct for k in (1, 3, 5, 10, 21, 63)}
        R["r126"] = f126[ridx] / stop_pct
    listed = llive[ridx]
    keys = np.array([f"{d}|{s}" for d, s in zip(dnum[ridx], g_("sym"))], dtype=object)
    kcodes = pd.factorize(keys)[0]
    prio = rfam.astype(np.int64)
    owner, age = _owner_and_age(kcodes, prio, dates[ridx])
    wide = (listed <= IPO_SESSIONS) | ((fam == "EP") & (age <= EP_YOUNG_SESSIONS))
    normal = np.where(wide, IPO_STOP_NORMAL, BASE_STOP_NORMAL)
    stop_band = np.where(stop_pct > REFUSE_STOP_PCT, "refuse",
                         np.where(stop_adr <= normal, "normal", "wide"))
    dist_bucket = np.where(dist_pct > 0, "below",
                           np.where(-dist_pct < 1.0, "past-0-1",
                                    np.where(-dist_pct < 2.0, "past-1-2",
                                             np.where(-dist_pct < 5.0, "past-2-5", "past-5+"))))
    rs63v = g_("rs63_pctile")
    bstart = np.full(ridx.size, np.datetime64("NaT", "D"))
    has_b = b_start[ridx] >= 0
    bstart[has_b] = dates[b_start[ridx[has_b]]]
    frame = pd.DataFrame({
        "date": dates[ridx], "sym": g_("sym"), "family": fam,
        "tr_family": np.array([TR_FAMILY.get(f) for f in fam], dtype=object),
        "owner": owner, "close": px, "pivot": piv, "stop": stp,
        "stop_pct": stop_pct, "stop_adr": stop_adr, "stop_band": stop_band,
        "dist_to_pivot_pct": dist_pct, "dist_bucket": dist_bucket,
        "adr20_pct": adr20,
        "adr_band": np.where(adr20 < ADR_TIGHT_MAX, "tight",
                             np.where(adr20 <= ADR_WIDE_MIN, "normal", "wide")),
        "rs63_pctile": rs63v,
        "rs_tercile": np.where(rs63v <= 33.3, "low", np.where(rs63v <= 66.7, "mid", "high")),
        "stage_w": g_("stage_w"), "wStage": g_("stage_w"),
        "rmv": g_("rmv"), "tight": g_("is_tight") > 0.5, "squeeze_ttm": g_("squeeze_ttm"),
        "pocket_pivot": g_("pocket_pivot"), "tightness": g_("tightness"),
        "listed_sessions": listed, "bars": bars[ridx],
        "listed_bucket": np.where(listed <= 90, "young<=90",
                                  np.where(listed <= 252, "91-252",
                                           np.where(listed <= 756, "253-756", "756+"))),
        "base_hi": eff_hi[ridx], "base_lo": eff_lo[ridx], "base_start": bstart,
        "base_status": b_status[ridx], "base_young": b_young[ridx] & (b_start[ridx] >= 0),
        "setup_age": age,
        "fwd1": g_("fwd1"), "fwd3": g_("fwd3"), "fwd5": g_("fwd5"), "fwd10": g_("fwd10"),
        "fwd21": g_("fwd21"), "fwd63": g_("fwd63"), "fwd126": f126[ridx],
        "mfe21": g_("mfe21"), "mae21": g_("mae21"), "mfe63": g_("mfe63"), "mae63": g_("mae63"),
        **R})
    for f in FAMILIES:
        print(f"[signals] {year} {f:15s} rows={int((fam == f).sum()):7d} "
              f"no-plan-dropped={int(drop[FAM_CODE[f]])}", flush=True)
    return frame


def to_table(frame: pd.DataFrame) -> pa.Table:
    cols = {}
    for fld in OUT_SCHEMA:
        name, typ = fld.name, fld.type
        v = frame[name].to_numpy()
        if typ == pa.date32():
            cols[name] = pa.array(v.astype("datetime64[D]"), type=pa.date32())
        elif typ == pa.string():
            arr = np.asarray(v, dtype=object)
            mask = pd.isna(arr)
            if mask.any():
                arr = arr.copy()
                arr[mask] = None
            cols[name] = pa.array(arr, type=pa.string())
        elif typ == pa.bool_():
            cols[name] = pa.array(v.astype(bool), type=pa.bool_())
        elif typ == pa.int8():
            cols[name] = pa.array(v.astype(np.int8), type=pa.int8())
        elif typ == pa.int32():
            cols[name] = pa.array(v.astype(np.int32), type=pa.int32())
        else:
            cols[name] = pa.array(v.astype(np.float32), type=pa.float32())
    return pa.table(cols)


def main() -> int:
    ap = argparse.ArgumentParser(description="S1 — historical signal tape")
    ap.add_argument("--years", default=None, help="comma list, e.g. 2010,2011 (default: all)")
    ap.add_argument("--assemble", action="store_true")
    ap.add_argument("--max-date", default=None)
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--parts", default=str(PARTS))
    args = ap.parse_args()
    parts = Path(args.parts)
    parts.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    sessions = [r[0] for r in con.execute(
        f"SELECT DISTINCT date FROM '{PANEL.as_posix()}' ORDER BY date").fetchall()]
    max_date = dt.date.fromisoformat(args.max_date) if args.max_date else None
    years = ([int(y) for y in args.years.split(",")] if args.years
             else sorted({d.year for d in sessions}))
    for y in years:
        t0 = time.time()
        frame = build_year(con, y, sessions, max_date)
        if frame is None:
            print(f"[signals] {y}: no rows", flush=True)
            continue
        tbl = to_table(frame)
        pq.write_table(tbl, parts / f"{y}.parquet")
        print(f"[signals] {y}: {tbl.num_rows} rows in {time.time() - t0:.1f}s "
              f"-> {parts / (str(y) + '.parquet')}", flush=True)
    if args.assemble:
        files = sorted(parts.glob("*.parquet"))
        if not files:
            print("[signals] assemble: no parts")
            return 1
        tbl = pa.concat_tables([pq.read_table(f) for f in files])
        pq.write_table(tbl, Path(args.out))
        print(f"[signals] assembled {tbl.num_rows} rows from {len(files)} parts -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
