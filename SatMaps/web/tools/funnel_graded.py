"""Graded funnel SHADOW + per-row backdrop (brief DS_P3 deliverables 1, 6, 7, 8; DATA_POLY_LAYER 2026-11-08).

Runs after build_setups, presence and market_state in the nightly (refresh_all, non-fatal). It reads the payloads and writes:
  web/public/data/setups.json       stocks[sym].graded, stocks[sym].graded_rank, stocks[sym].backdrop, deskBoard[] graded / graded_rank / backdrop
  web/public/data/presence.json     rows[].L5 / L6 / L7 backdrop words (+ backdrop_sentence)
  web/public/data/market_state.json backdrop {L0..L4 words} + backdrop_sentence (market level)
  design/data/funnel_ab/<session>.json  A/B cohort: boolean survivors vs graded top-15, rescued, dropped, per-row subscores

SHADOW RULE: nothing here changes a call's status, size, ranking or order. The legacy list order stays; graded_rank is added beside it.
Output is rank + subscores. The score is never an ACT and never a gate (the lane gate, registry.can_act, still decides).

GRADED = fillability booleans (separate, hard) + four blocks (0..1 each):
  base       tightness kernel (last contraction / ADR, trapezoid) and wedge band (first / last contraction within 0.5..4.0).
             NOT-COVERED: area_of_interest, pivot_cuts_in_base, base duration ratio, depth-duration, time compression  -> neutral 0.5 kernels
  nature     RS rank ramp 65..95 and VDU band (volume ratio 0.60..1.25, soft edges)
  readiness  proximity to trigger (|pastAdr| ramp down 1.0..3.5) and reward/risk ramp 2.0..5.0
  presence   presence.json score (0..1) for the name; a name not on the presence list scores 0.0 and says so (absent, not unknown)
  score_0_100 = 100 x (0.25 base + 0.25 nature + 0.30 readiness + 0.20 presence)

Every constant below is registered in design/data/feature_registry.json with status UNTESTED, a source and fit_hook null (sync_registry).
Assumptions (tell the owner if wrong): the four block names and the weight order are mapped by us from the ledger's list of constants;
the tightness proxy is the last contraction over ADR (the ledger does not define the unit); the circuit-lock limit is previous close x (1 +/- band %)
because price_bands rows carry band % but upper_limit is null in every row of the feed (checked 2026-11-08, 3,608 rows).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from typing import Optional

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
WEB = os.path.dirname(HERE)
ROOT = os.path.dirname(WEB)
DATA = os.path.join(WEB, "public", "data")
FEEDS = os.path.join(ROOT, "design", "data", "feeds")
MACRO_US10Y = os.path.join(ROOT, "design", "data", "macro_history", "DGS10.csv")
CHARTFORGE_DAILY = os.path.join(os.path.dirname(ROOT), "chartforge", "data", "daily")
AB_DIR = os.path.join(ROOT, "design", "data", "funnel_ab")
REG_SOURCE = "design/agent_briefs/DS_P3_GRADED_FUNNEL_PRESENCE_2026-11-08.md + design/research/POLYDOC_V2_AUTHOR_CODE2_RECONCILED_2026-11-08.md section 2"

# ---------------------------------------------------------------- constants (all UNTESTED, registered by sync_registry)
BLOCK_WEIGHTS = {"base": 0.25, "nature": 0.25, "readiness": 0.30, "presence": 0.20}
RS_RAMP = (65.0, 95.0)            # rs63Pctile ramp up
VDU_BAND = (0.60, 1.25)           # volume dry-up ratio (today / 50-session median) inside this band scores 1
VDU_SOFT = 0.15                   # soft edge width either side of the band
TIGHT_BREAKS = (0.20, 0.45, 1.10, 1.85)   # last contraction / ADR: trapezoid min_ok, opt_low, opt_high, max_ok
WEDGE_BAND = (0.5, 4.0)           # first / last contraction inside this band scores 1
PROX_RAMP = (1.0, 3.5)            # |distance to trigger| in ADR units: 1.0 or less scores 1, 3.5 or more scores 0
RR_RAMP = (2.0, 5.0)              # reward / risk to target
LIQ_FLOOR_CR = 5.0                # turnover floor, the house floor the legacy build uses (R['liqCr'])
ADV_CAP = 0.05                    # position notional at most this share of 20-session turnover
BAND_LIMIT_TOL = 0.0005           # close within this share of the derived upper limit counts as locked
MARKET_CHOP_TOL_PP = 0.10         # L0: US 10Y today vs its 20-observation mean, percentage points
NERVES_EDGES = (33.0, 67.0)       # L1: India VIX own-year percentile: below 33 calm, 67 and above high
IPO_RECENT_DAYS = 365             # L7: a listing this recent or newer carries its base class
SHARE_TREND_PP = 0.25             # L5: foreign holding change between the last two quarters, percentage points

REGISTRY_FEATURES = [
    ("funnel_graded_weight_base", "Graded funnel block weight: base", 0.25, "block weight in score_0_100"),
    ("funnel_graded_weight_nature", "Graded funnel block weight: nature", 0.25, "block weight in score_0_100"),
    ("funnel_graded_weight_readiness", "Graded funnel block weight: readiness", 0.30, "block weight in score_0_100"),
    ("funnel_graded_weight_presence", "Graded funnel block weight: presence", 0.20, "block weight in score_0_100"),
    ("funnel_graded_rs_ramp", "Graded funnel RS ramp (rs63 percentile)", RS_RAMP, "ramp up from 65 to 95"),
    ("funnel_graded_vdu_band", "Graded funnel VDU band (volume dry-up ratio)", VDU_BAND, "1.0 inside 0.60..1.25, soft edge 0.15"),
    ("funnel_graded_tight_breaks", "Graded funnel tightness trapezoid (last contraction / ADR)", TIGHT_BREAKS, "0.20 / 0.45 / 1.10 / 1.85 from the ledger; unit is our proxy"),
    ("funnel_graded_wedge_band", "Graded funnel wedge band (first / last contraction)", WEDGE_BAND, "0.5..4.0 from the ledger; proxy for the upward-wedge test"),
    ("funnel_graded_prox_ramp", "Graded funnel proximity ramp (ADR units from trigger)", PROX_RAMP, "1.0 ideal, 3.5 worst"),
    ("funnel_graded_rr_ramp", "Graded funnel reward / risk ramp", RR_RAMP, "2.0 to 5.0"),
    ("funnel_graded_liq_floor_cr", "Graded funnel turnover floor (Rs crore, 20-session median)", LIQ_FLOOR_CR, "house floor, same as the legacy build"),
    ("funnel_graded_adv_cap", "Graded funnel position cap as a share of turnover", ADV_CAP, "risk-sized notional at most 5 percent of 20-session turnover"),
    ("funnel_graded_band_limit_tol", "Graded funnel circuit-lock tolerance (share of the derived limit)", BAND_LIMIT_TOL, "derived limit = previous close x (1 +/- band %)"),
    ("funnel_graded_market_chop_tol_pp", "L0 world yields: US 10Y move vs 20-observation mean (pp)", MARKET_CHOP_TOL_PP, "steady inside the tolerance"),
    ("funnel_graded_nerves_edges", "L1 nerves: India VIX own-year percentile edges", NERVES_EDGES, "calm below 33, high from 67"),
    ("funnel_graded_ipo_recent_days", "L7 IPO class: listing recency window (days)", IPO_RECENT_DAYS, "class shown only for listings this recent"),
    ("funnel_graded_share_trend_pp", "L5 foreign holding trend threshold (pp, last two quarters)", SHARE_TREND_PP, "rising / falling beyond this"),
]
PRESENCE_REG_FEATURES = [
    ("dvwap120_window", "DVWAP120: delivery-weighted cost window (sessions)", 120, "footprint.DVWAP_WINDOW"),
    ("dvwap120_min_obs", "DVWAP120: fewest sessions before a value is given", 20, "footprint.DVWAP_MIN_OBS"),
    ("dvwap120_absorb_weights", "DVWAP120: absorption weights (delivery z, ticket z, close vs cost)", (0.45, 0.35, 0.20), "author's guess, footprint.DVWAP_W_*"),
    ("dvwap120_extended_pct", "DVWAP120: EXTENDED_ABOVE_DVWAP threshold (% over cost)", 15.0, "footprint.DVWAP_EXTENDED_PCT"),
    ("dvwap120_near_pct", "DVWAP120: AT the cost band (%)", 3.0, "footprint.DVWAP_NEAR_PCT"),
    ("dvwap120_accum_ratio", "DVWAP120: deliv_accum_ratio_10_50 accumulation threshold", 1.10, "footprint.DVWAP_ACCUM_RATIO"),
    ("dvwap120_constructive_ratio", "DVWAP120: constructive ratio above cost", 1.00, "footprint.DVWAP_CONSTRUCTIVE_RATIO"),
    ("dvwap120_absorb_min", "DVWAP120: absorbing threshold (graded_absorption_score)", 0.50, "footprint.DVWAP_ABSORB_MIN"),
    ("dvwap120_chip_states", "DVWAP120: five chip labels", list(("STEALTH_ACCUM_AT_DVWAP", "BELOW_COST_ABSORBING", "CONSTRUCTIVE_ABOVE_DVWAP",
                                                             "EXTENDED_ABOVE_DVWAP", "BELOW_INST_COST_WEAK")), "labels only; chip is context, never a trigger"),
]


def _entry(fid, name, value, source):
    return dict(id=fid, name=name, status="UNTESTED", role="display", fit_hook=None, source=source,
                parameters=dict(value=value if not isinstance(value, tuple) else list(value)),
                evidence="Built, not tested. Constant is a provisional value from the author's ledger or the nearest reading of it; "
                         "it ranks and displays only and cannot produce ACT (registry.can_act).",
                notes_limitations="Shadow only: the legacy boolean funnel decides every call. Fit from the teacher ledger before any use.")


def sync_registry(path: Optional[str] = None) -> list:
    """Append the funnel_graded and DVWAP120 entries (UNTESTED, fit_hook null) to feature_registry.json. Existing ids are never edited."""
    import registry as REG
    entries = [_entry(k, n, v, REG_SOURCE + " (" + src + ")") for k, n, v, src in REGISTRY_FEATURES]
    entries += [_entry(k, n, v, "web/tools/footprint.py PRESENCE_DVWAP120 (" + src + ")") for k, n, v, src in PRESENCE_REG_FEATURES]
    return REG.register(entries, path)


# ---------------------------------------------------------------- kernels
def _clip(x: float) -> float:
    return max(0.0, min(1.0, x))


def ramp_up(x: float, lo: float, hi: float) -> float:
    return _clip((x - lo) / max(hi - lo, 1e-9))


def ramp_down(x: float, lo: float, hi: float) -> float:
    return _clip((hi - x) / max(hi - lo, 1e-9))


def trapezoid(x: float, a: float, b: float, c: float, d: float) -> float:
    """1 on [b, c], linear ramps to 0 at a and d, 0 outside."""
    if x <= a or x >= d:
        return 0.0
    if b <= x <= c:
        return 1.0
    if x < b:
        return (x - a) / max(b - a, 1e-9)
    return (d - x) / max(d - c, 1e-9)


def band_kernel(x: float, lo: float, hi: float) -> float:
    return 1.0 if lo <= x <= hi else 0.0


def vdu_kernel(x: float) -> float:
    lo, hi = VDU_BAND
    return trapezoid(x, lo - VDU_SOFT, lo, hi, hi + VDU_SOFT)


def _num(x) -> Optional[float]:
    try:
        f = float(x)
    except (TypeError, ValueError):
        return None
    return f if f == f and abs(f) != float("inf") else None


# ---------------------------------------------------------------- fillability booleans (separate from the score)
def fillability(row: dict, band: Optional[dict], prev_close: Optional[float], capital: float, risk_pct: float) -> dict:
    """Hard booleans for physical fillability. True = passes, False = fails, None = not covered (named in not_covered, never a silent pass)."""
    out = {"series_eq": None, "circuit_lock_clear": None, "turnover_floor": None, "adv_cap_5pct": None}
    nc = []
    series = (band or {}).get("series")
    if series is None:
        nc.append("series_not_in_price_bands")
    else:
        out["series_eq"] = series == "EQ"
    px = _num(row.get("px"))
    band_pct = (band or {}).get("band")
    if band is None:
        nc.append("circuit_band_row_missing")
    elif band_pct is None:
        out["circuit_lock_clear"] = True          # 'No Band' series: no circuit limit to lock against
    elif prev_close is None or px is None:
        nc.append("previous_close_missing")
    else:
        upper = prev_close * (1.0 + float(band_pct) / 100.0)
        out["circuit_lock_clear"] = not (px >= upper * (1.0 - BAND_LIMIT_TOL))
    adtv = _num(row.get("adtv"))
    if adtv is None:
        nc.append("turnover_missing")
    else:
        out["turnover_floor"] = adtv >= LIQ_FLOOR_CR
    stop_pct = _num((row.get("plan") or {}).get("stopPct"))
    if adtv is None or stop_pct is None or stop_pct <= 0:
        nc.append("stop_pct_missing")
    else:
        notional = capital * (risk_pct / 100.0) / (stop_pct / 100.0)
        out["adv_cap_5pct"] = notional <= ADV_CAP * adtv * 1e7
        out["notional_rs"] = round(notional)
    out["not_covered"] = nc
    return out


def fillable(b: dict) -> bool:
    """No definite failure. Unknowns stay in the pool and are named in not_covered."""
    return all(b.get(k) is not False for k in ("series_eq", "circuit_lock_clear", "turnover_floor", "adv_cap_5pct"))


# ---------------------------------------------------------------- blocks
def grade_row(row: dict, pres: Optional[dict]) -> dict:
    """Four blocks (0..1) and the composite for one candidate. Missing input -> neutral 0.5 kernel + a not_covered reason."""
    nc = []
    # base
    base_parts = []
    vcp = [v for v in (row.get("vcpContractions") or []) if _num(v) is not None]
    adr = _num(row.get("adr"))
    if len(vcp) >= 1 and adr and adr > 0:
        base_parts.append(trapezoid(vcp[-1] / adr, *TIGHT_BREAKS))
    else:
        nc.append("tightness")
    if len(vcp) >= 2 and vcp[-1] > 0:
        base_parts.append(band_kernel(vcp[0] / vcp[-1], *WEDGE_BAND))
    else:
        nc.append("wedge")
    nc += ["area_of_interest", "pivot_cuts_in_base", "base_duration_ratio", "depth_duration", "time_compression"]
    base = sum(base_parts) / len(base_parts) if base_parts else 0.5
    # nature
    nat_parts = []
    rs = _num(row.get("rs"))
    if rs is not None:
        nat_parts.append(ramp_up(rs, *RS_RAMP))
    else:
        nc.append("rs")
    vdu = _num(row.get("vduRatio"))
    if vdu is not None:
        nat_parts.append(vdu_kernel(vdu))
    else:
        nc.append("vdu_ratio")
    nature = sum(nat_parts) / len(nat_parts) if nat_parts else 0.5
    # readiness
    rd_parts = []
    plan = row.get("plan") or {}
    past = _num(plan.get("pastAdr"))
    if past is not None:
        rd_parts.append(ramp_down(abs(past), *PROX_RAMP))
    else:
        nc.append("proximity")
    rr = _num(plan.get("rr"))
    if rr is not None and rr > 0:
        rd_parts.append(ramp_up(rr, *RR_RAMP))
    else:
        nc.append("reward_risk")
    readiness = sum(rd_parts) / len(rd_parts) if rd_parts else 0.5
    # presence
    if pres is None:
        presence, pstate = 0.0, "absent_from_presence_list"
    else:
        sc = _num(pres.get("score"))
        if sc is None:
            presence, pstate = 0.5, "present_no_score"
            nc.append("presence_score")
        else:
            presence, pstate = _clip(sc), "present"
    subs = dict(base=base, nature=nature, readiness=readiness, presence=presence)
    composite = sum(BLOCK_WEIGHTS[k] * subs[k] for k in BLOCK_WEIGHTS)
    return dict(score_0_100=round(100.0 * composite, 2), base=round(base, 4), nature=round(nature, 4), readiness=round(readiness, 4),
                presence=round(presence, 4), presence_state=pstate, not_covered=sorted(set(nc)))


def run_shadow(setups: dict, presence_rows: dict, bands: dict, prev_close: dict, capital: float, risk_pct: float) -> dict:
    """Grade the cohort (bucket ready / almost). Returns {sym: graded}, the A/B document and the ranks. Pure: no file I/O."""
    stocks = setups.get("stocks") or {}
    legacy = list(setups.get("readyAll") or [])
    legacy_set = set(legacy)
    cohort = [s for s, x in stocks.items() if x.get("bucket") in ("ready", "almost")]
    graded, rows_ab = {}, {}
    for s in cohort:
        x = stocks[s]
        b = fillability(x, bands.get(s), prev_close.get(s), capital, risk_pct)
        g = grade_row(x, presence_rows.get(s))
        g["booleans"] = {k: b.get(k) for k in ("series_eq", "circuit_lock_clear", "turnover_floor", "adv_cap_5pct")}
        g["fillable"] = fillable(b)
        g["not_covered"] = sorted(set(g["not_covered"]) | set(b.get("not_covered") or []))
        g["legacy_pass"] = s in legacy_set
        graded[s] = g
    pool = sorted((s for s in cohort if graded[s]["fillable"]), key=lambda s: (-graded[s]["score_0_100"], s))
    for rank, s in enumerate(pool, 1):
        graded[s]["graded_rank"] = rank
    for s in cohort:
        graded[s].setdefault("graded_rank", None)
    top15 = pool[:15]
    top15_set = set(top15)
    for s in cohort:
        graded[s]["rescued_by_graded"] = (s in top15_set) and not graded[s]["legacy_pass"]
    rescued = [s for s in top15 if not graded[s]["legacy_pass"]]
    dropped = [s for s in legacy if s in graded and s not in top15_set]
    ab = dict(session=setups.get("session"), schema="funnel_ab.v1", status="SHADOW - no call, size or order changed",
              cohort_n=len(cohort), fillable_n=len(pool), boolean_survivors=legacy,
              boolean_survivors_n=len(legacy), graded_top15=top15,
              rescued_by_graded=rescued, dropped_by_graded=dropped,
              per_row={s: dict(score_0_100=graded[s]["score_0_100"], base=graded[s]["base"], nature=graded[s]["nature"],
                               readiness=graded[s]["readiness"], presence=graded[s]["presence"], graded_rank=graded[s]["graded_rank"],
                               legacy_pass=graded[s]["legacy_pass"], fillable=graded[s]["fillable"], not_covered=graded[s]["not_covered"])
                       for s in cohort},
              note="rank + subscores only; never an ACT. Legacy boolean funnel = setups.readyAll.")
    return dict(graded=graded, ab=ab)


# ---------------------------------------------------------------- backdrop words (L0..L7)
WORD_L6 = {"MA_PULLBACK": "pullback", "MA_RECLAIM": "shakeout and reclaim", "HVC_RECLAIM": "reclaim of big volume day",
           "UNDERCUT_RALLY": "undercut and rally", "BASE_ON_BASE": "base on base", "FLAT_BASE_CHEAT": "cheat entry",
           "SQUEEZE": "squeeze", "AVWAP_PP": "pocket pivot", "D2_CONTINUATION": "day-2 continuation", "HTF": "high tight flag",
           "EP_EVENT": "results gap", "EP_DELAYED": "results drift", "EP_AHEAD": "quiet before results", "UNVERIFIED": "surge, no news",
           "IPO_BREAKOUT": "new listing breakout", "IPO_SETUP": "new listing near top", "THREE_BAR_RESET": "three-bar reset",
           "REACTOR_SURGE": "unusual activity", "ACCUM_IN_BASE": "steady buying in base"}
WORD_CLASS = {"ACCUMULATION": "accumulation", "HEAVY_DELIVERY_UP": "heavy delivery up", "ABSORPTION": "absorption",
              "DISTRIBUTION": "distribution", "CHURN": "churn", "QUIET": "quiet"}


def market_words(session: str, data_dir: str = DATA) -> dict:
    """L0..L4 market-level words. Each entry: {id, word (None when not covered), not_covered (reason when None)}."""
    out = {}
    ms = _load(os.path.join(data_dir, "market_state.json")) or {}
    mon = _load(os.path.join(data_dir, "monitor.json")) or {}
    # L0 world / rates: US 10Y today vs its 20-observation mean (macro_history DGS10.csv). Null without a fresh row.
    out["L0"] = _l0(session)
    # L1 nerves: India VIX own-year percentile
    p = _val((ms.get("vix") or {}).get("pctile_1y"))
    if p is None:
        out["L1"] = dict(id="L1", word=None, not_covered="India VIX percentile not in market_state")
    else:
        lo, hi = NERVES_EDGES
        out["L1"] = dict(id="L1", word="calm" if p < lo else "high" if p >= hi else "normal", value=round(p, 1))
    # L2 flows: FII / DII cash net of the session (fiidii feed via market_state)
    fd = ms.get("fii_dii") or {}
    fii, dii = _val(fd.get("fii_net_cr")), _val(fd.get("dii_net_cr"))
    if fii is None or dii is None:
        out["L2"] = dict(id="L2", word=None, not_covered="no FII / DII cash row for the session")
    else:
        if fii > 0 and dii < 0:
            w = "foreign funds buying"
        elif dii > 0 and fii < 0:
            w = "domestic funds buying"
        else:
            w = "funds mixed"
        out["L2"] = dict(id="L2", word=w, fii_net_cr=round(fii, 1), dii_net_cr=round(dii, 1))
    # L3 market mood: router state x phase
    state = _val((ms.get("router") or {}).get("state"), key="value")
    phase = _val(ms.get("phase"), key="value")
    mood = None
    if state == "EXPANDING" and phase == "TREND":
        mood = "trending"
    elif state == "EXPANDING" and phase == "BOUNCE":
        mood = "recovering"
    elif state == "CHOPPY" and phase == "BOUNCE":
        mood = "choppy-recovering"
    elif state == "CHOPPY" and phase == "FAILED_RALLY":
        mood = "choppy-weak"
    elif state == "CHOPPY" and phase == "ROTATION":
        mood = "rotating"
    elif phase == "FLUSH":
        mood = "flushing"
    out["L3"] = dict(id="L3", word=mood, state=state, phase=phase) if mood else dict(id="L3", word=None, not_covered=f"router {state} / phase {phase} has no mood word")
    # L4 leading sector: the top row of monitor.json secHeat by latest value
    rows = ((mon.get("secHeat") or {}).get("rows") or [])
    best = None
    for r in rows:
        vs = [v for v in (r.get("v") or []) if _num(v) is not None]
        if vs and (best is None or vs[-1] > best[1]):
            best = (r.get("sector"), vs[-1])
    if best and best[1] > 0 and best[0]:
        out["L4"] = dict(id="L4", word=f"{best[0]} leading", value=best[1])
    else:
        out["L4"] = dict(id="L4", word=None, not_covered="no sector heat row with a positive latest value")
    # L5 is per name (shareholding), so the market-level entry is null by design
    out["L5"] = dict(id="L5", word=None, not_covered="foreign holding trend is per company; see each row's L5")
    return out


def _val(x, key="value"):
    """market_state wraps every field as {value, label}; a bare value passes through."""
    if isinstance(x, dict):
        return x.get(key)
    return x


def _l0(session: str) -> dict:
    try:
        rows = []
        with open(MACRO_US10Y, encoding="utf-8") as fh:
            for line in fh:
                parts = line.strip().split(",")
                if len(parts) == 2 and parts[1] not in ("", "."):
                    try:
                        rows.append((parts[0], float(parts[1])))
                    except ValueError:
                        continue
        rows = [r for r in rows if r[0] <= session]
        if not rows:
            return dict(id="L0", word=None, not_covered="no US 10Y observation on or before the session")
        last_d, last_v = rows[-1]
        if (dt.date.fromisoformat(session) - dt.date.fromisoformat(last_d)).days > 5:
            return dict(id="L0", word=None, not_covered=f"US 10Y last observation {last_d} is stale for {session}")
        win = [v for _, v in rows[-20:]]
        mean = sum(win) / len(win)
        d = last_v - mean
        word = "yields rising" if d >= MARKET_CHOP_TOL_PP else "yields falling" if d <= -MARKET_CHOP_TOL_PP else "neutral"
        return dict(id="L0", word=word, us10y=last_v, vs_mean20_pp=round(d, 3), asof=last_d)
    except OSError as e:
        return dict(id="L0", word=None, not_covered=f"US 10Y file unreadable: {e}")


def _load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def row_backdrop(sym: str, market: dict, owner_or_class: Optional[str], kind: str, ipo_map: dict, share_map: dict, session: str,
                 pattern_map: dict) -> dict:
    """Per-row L0..L7 (L6 pattern, L7 IPO class, L5 foreign holding trend are per name)."""
    out = {}
    for k in ("L0", "L1", "L2", "L3", "L4"):
        out[k] = market[k]["word"]
    out["L5"] = share_map.get(sym)
    if owner_or_class:
        out["L6"] = pattern_map.get(owner_or_class, owner_or_class.lower().replace("_", " "))
    else:
        out["L6"] = None
    out["L7"] = ipo_map.get(sym)
    parts = []
    if out["L0"]: parts.append(f"World: {out['L0']}")
    if out["L1"]: parts.append(f"Nerves: {out['L1']}")
    if out["L2"]: parts.append(out["L2"][:1].upper() + out["L2"][1:])
    if out["L3"]: parts.append(f"Market: {out['L3']}")
    if out["L4"]: parts.append(out["L4"][:1].upper() + out["L4"][1:])
    if out["L5"]: parts.append(f"Holdings: {out['L5']}")
    if out["L6"]: parts.append(f"Pattern: {out['L6']}")
    if out["L7"]: parts.append(f"IPO class: {out['L7']}")
    out["backdrop_sentence"] = " · ".join(parts)
    out["not_covered"] = {k: (market[k].get("not_covered") if k in market else None) for k in ("L0", "L1", "L2", "L3", "L4") if out[k] is None}
    return out


def _ipo_map(session: str) -> dict:
    ipo = _load(os.path.join(DATA, "ipo.json")) or {}
    out = {}
    s_day = dt.date.fromisoformat(session)
    for it in ipo.get("items") or []:
        sym, cls, listed = it.get("s"), it.get("baseClass"), it.get("listed")
        if not sym or not cls or not listed:
            continue
        try:
            age = (s_day - dt.date.fromisoformat(listed)).days
        except ValueError:
            continue
        if 0 <= age <= IPO_RECENT_DAYS:
            out[sym] = cls.lower().replace("_", " ")
    return out


def _share_map() -> dict:
    """L5 per company: change in FPI holding between the last two filed quarters (shareholding feed). Missing history -> no word."""
    hist = {}
    path = os.path.join(FEEDS, "shareholding.jsonl")
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                sym, q, fpi = r.get("symbol"), r.get("quarter_end"), _num(r.get("fpi_pct"))
                if sym and q and fpi is not None:
                    hist.setdefault(sym, {})[q] = fpi
    except OSError:
        return {}
    out = {}
    for sym, by_q in hist.items():
        qs = sorted(by_q)
        if len(qs) < 2:
            continue
        d = by_q[qs[-1]] - by_q[qs[-2]]
        out[sym] = "rising" if d >= SHARE_TREND_PP else "falling" if d <= -SHARE_TREND_PP else "flat"
    return out


def _prev_closes(session: str) -> dict:
    """Previous close (last close strictly before the session) per symbol, from the chartforge daily store. Missing store -> empty."""
    try:
        import pyarrow.parquet as pq
        y = int(session[:4])
        cols = ["symbol", "date", "close", "series"]
        parts = []
        for yy in (y - 1, y):
            p = os.path.join(CHARTFORGE_DAILY, f"daily-{yy}.parquet")
            if os.path.exists(p):
                parts.append(pq.read_table(p, columns=cols).to_pandas())
        if not parts:
            return {}
        import pandas as pd
        d = pd.concat(parts, ignore_index=True)
        d = d[(d["date"].astype(str) < session) & d["series"].isin(["EQ", "BE"])]
        d = d.sort_values(["symbol", "date"]).groupby("symbol").tail(1)
        return {str(r.symbol): float(r.close) for r in d.itertuples()}
    except Exception:  # noqa: BLE001 - the circuit-lock check then reports previous_close_missing
        return {}


def _band_rows(session: str) -> dict:
    out = {}
    try:
        with open(os.path.join(FEEDS, "price_bands.jsonl"), encoding="utf-8") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("trade_date") == session or r.get("as_of") == session:
                    out[r["symbol"]] = dict(series=r.get("series"), band=_num(r.get("band")))
    except OSError:
        pass
    return out


def run(session: Optional[str] = None, data_dir: str = DATA, write: bool = True, ab_dir: str = AB_DIR) -> dict:
    setups = _load(os.path.join(data_dir, "setups.json")) or {}
    session = session or setups.get("session")
    if not session:
        raise RuntimeError("no session: setups.json has none and none was given")
    if setups.get("session") != session:
        raise RuntimeError(f"setups.json is for {setups.get('session')}, not {session}; run build_setups first")
    presence = _load(os.path.join(data_dir, "presence.json")) or {}
    prow = {r["s"]: r for r in (presence.get("rows") or []) if r.get("s")}
    if presence.get("session") != session:
        prow = {}      # a presence file for another session is never graded against this one
    import risk_profile as PROF
    acct = PROF.load()
    bands = _band_rows(session)
    prev = _prev_closes(session)
    res = run_shadow(setups, prow, bands, prev, float(acct.capital), float(acct.risk_pct))
    graded, ab = res["graded"], res["ab"]
    market = market_words(session, data_dir)
    ipo_map, share_map = _ipo_map(session), _share_map()
    stocks = setups.get("stocks") or {}
    for s, x in stocks.items():
        if s in graded:
            x["graded"] = {k: v for k, v in graded[s].items()}
            x["graded_rank"] = graded[s]["graded_rank"]
        x["backdrop"] = row_backdrop(s, market, x.get("owner"), "setup", ipo_map, share_map, session, WORD_L6)
    for d in setups.get("deskBoard") or []:
        s = d.get("s")
        if s in graded:
            d["graded"] = dict(graded[s])
            d["graded_rank"] = graded[s]["graded_rank"]
        if s in stocks:
            d["backdrop"] = stocks[s]["backdrop"]
    # in-state labels: a verdict that was pooled across router states says so (setup_edge_stats has no state axis; presence is untested pooled)
    for e in setups.get("setupTypeEdge") or []:
        if isinstance(e, dict):
            e.setdefault("state_used", "pooled")
    # presence rows: L5 / L6 / L7 + sentence; the UNTESTED presence verdict is pooled across states
    for r in presence.get("rows") or []:
        if presence.get("session") == session:
            bd = row_backdrop(r["s"], market, WORD_CLASS.get(r.get("footprintClass")), "presence", ipo_map, share_map, session,
                              WORD_CLASS)
            r["backdrop"] = bd
            for k in ("L5", "L6", "L7"):
                r[k] = bd[k]
            r["backdrop_sentence"] = bd["backdrop_sentence"]
            r.setdefault("state_used", "pooled")
    strip = _load(os.path.join(data_dir, "decision_strip.json")) or {}
    strip_changed = False
    if strip.get("session") == session:
        for lane in strip.get("lanes") or []:
            if isinstance(lane, dict) and not lane.get("state_used"):
                lane["state_used"] = "pooled"
                strip_changed = True
    market_block = {k: market[k] for k in ("L0", "L1", "L2", "L3", "L4", "L5")}
    mkt_parts = [f"World: {market['L0']['word']}" if market["L0"].get("word") else None,
                 f"Nerves: {market['L1']['word']}" if market["L1"].get("word") else None,
                 (market["L2"]["word"][:1].upper() + market["L2"]["word"][1:]) if market["L2"].get("word") else None,
                 f"Market: {market['L3']['word']}" if market["L3"].get("word") else None,
                 (market["L4"]["word"][:1].upper() + market["L4"]["word"][1:]) if market["L4"].get("word") else None]
    mkt_sentence = " · ".join(p for p in mkt_parts if p)
    ms_path = os.path.join(data_dir, "market_state.json")
    ms = _load(ms_path) or {}
    if ms.get("session") == session:
        ms["backdrop"] = market_block
        ms["backdrop_sentence"] = mkt_sentence
    if write:
        import atomic_io
        atomic_io.write_json_atomic(os.path.join(data_dir, "setups.json"), setups, ensure_ascii=False, separators=(",", ":"))
        if presence.get("session") == session:
            atomic_io.write_json_atomic(os.path.join(data_dir, "presence.json"), presence, ensure_ascii=False, separators=(",", ":"))
        if ms.get("session") == session:
            atomic_io.write_json_atomic(ms_path, ms, ensure_ascii=False, indent=1)
        if strip_changed:
            atomic_io.write_json_atomic(os.path.join(data_dir, "decision_strip.json"), strip, ensure_ascii=False, indent=1)
        os.makedirs(ab_dir, exist_ok=True)
        atomic_io.write_json_atomic(os.path.join(ab_dir, f"{session}.json"), ab, ensure_ascii=False, indent=1)
        tag = tag_lanes_ledger(ab, session)
        import special_sessions as SS   # DATA_SPECIAL_SESSION_MUHURAT: flag today's special session in freshness.json
        SS.stamp_freshness(data_dir)
    else:
        tag = None
    return dict(session=session, boolean_survivors=ab["boolean_survivors"], graded_top15=ab["graded_top15"],
                rescued=ab["rescued_by_graded"], dropped=ab["dropped_by_graded"], cohort_n=ab["cohort_n"], fillable_n=ab["fillable_n"],
                market_sentence=mkt_sentence, market=market_block, prev_close_n=len(prev), band_rows=len(bands), lanes_tag=tag)


LANES_LEDGER = os.path.join(ROOT, "design", "data", "decisions", "lanes_ledger.jsonl")
LANES_INDEX = os.path.join(ROOT, "design", "data", "decisions", "lanes_index.jsonl")


def decisions_session_for(session: str, index_path: str = LANES_INDEX) -> Optional[str]:
    """The decisions session built FROM this bhav session (lanes_index: source_session == session -> session). None when absent."""
    try:
        with open(index_path, encoding="utf-8") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("source_session") == session:
                    return r.get("session")
    except OSError:
        return None
    return None


def tag_lanes_ledger(ab: dict, session: str, ledger_path: str = LANES_LEDGER, index_path: str = LANES_INDEX) -> dict:
    """Tag EXISTING forward-paper rows (never append, never change a value) for the cohort the graded shadow scored:
    funnel='graded_shadow' and funnel_graded_top15=bool. Rows keep their order and every other key. Atomic write."""
    dsess = decisions_session_for(session, index_path)
    if not dsess:
        return dict(tagged=0, reason="no lanes_index row with source_session == " + session)
    cohort = set((ab.get("per_row") or {}).keys())
    top15 = set(ab.get("graded_top15") or [])
    try:
        with open(ledger_path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    except OSError as e:
        return dict(tagged=0, reason=f"lanes ledger unreadable: {e}")
    n_before = len(lines)
    tagged = 0
    out = []
    for line in lines:
        try:
            r = json.loads(line)
        except ValueError:
            out.append(line)
            continue
        if r.get("session") == dsess and r.get("symbol") in cohort:
            r["funnel"] = "graded_shadow"
            r["funnel_graded_top15"] = r.get("symbol") in top15
            tagged += 1
            out.append(json.dumps(r, ensure_ascii=False))
        else:
            out.append(line)
    if len(out) != n_before:
        raise RuntimeError("tagging must not add or drop rows")
    if tagged:
        _write_lines(ledger_path, out)
    return dict(tagged=tagged, decisions_session=dsess, rows=n_before)


def _write_lines(path: str, lines) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    os.replace(tmp, path)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Graded funnel shadow + backdrop (non-fatal nightly step).")
    ap.add_argument("--session", default=None)
    ap.add_argument("--sync-registry", action="store_true", help="append the funnel_graded and DVWAP120 registry entries (never edits)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.sync_registry:
        print(json.dumps(dict(added=sync_registry())))
        return 0
    out = run(a.session, write=not a.dry_run)
    print(json.dumps(dict(out, graded_top15=out["graded_top15"]), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
