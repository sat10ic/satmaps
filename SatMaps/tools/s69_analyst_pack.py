#!/usr/bin/env python3
"""S-69 Analyst pack and safety contract module (stdlib only).

Node: S-69 "G7 - Analyst pack report and safety contract" (design/build_graph_spec_v1.json).
Sources: design/LLM_ANALYST_DESIGN_2026-10-04.md sections 0-4,10; consolidated spec 6.5;
design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md (S-69 + decision boundaries);
design/data/S66_CHOICES_RECORD_2026-10-04.json + DEC-087 (ratified 2026-10-04).

This module delivers, as pure deterministic functions:
  1. the hashed, dated Analyst pack format over EXISTING payload fields (regime, themes,
     indicator stack per candidate, at most 25 engine candidates, source candles,
     missing/shadow fields explicit);
  2. the frozen safety contract for the five decisions (C1 OFF/privacy, C2 down-only,
     C3 long-only, C4 calibration UNRESOLVED with named refusal, C5 spend cap UNSET
     with named refusal) consuming the already-ratified S-66 choices record;
  3. a pack validator and a report validator (levels immutable, size down-only,
     withheld plan cannot BUY, no shorts, no numerical confidence, no suppression,
     no fallback account values, cites resolve, hash rules);
  4. privacy redaction by REUSE of the S-66 gate (tools/s66_privacy_spend_gate.py):
     serialize_for_model + request_call; nothing is re-implemented here.

Boundaries (non-build contract lane):
  * No model call, no network, no provider admission, no paid call, no UI build.
  * No account values: authorized limits are an owner input; when absent every
    sizing/risk number refuses by name (never a fallback).
  * The pack builder reads only supplied data (the caller reads artifacts); this
    module performs no file or network I/O.
  * Engine levels are carried verbatim from the engine's own fields; they are never
    recomputed or mutated. A proposed quantity is a separate down-only field.

Console: `python tools/s69_analyst_pack.py --demo` (no network, no model call).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import s66_privacy_spend_gate as S66  # noqa: E402  (privacy/refusal reuse)

# Canonical form + hash are the S-66 gate's own functions, reused (never forked).
canonical_json = S66.canonical_json
sha256_hex = S66.sha256_hex

# ---------------------------------------------------------------------------
# Versions, paths, caps
# ---------------------------------------------------------------------------

SCHEMA_PACK = "satmaps.analyst-pack-1"
SCHEMA_REPORT = "s69-analyst-report-1"
SCHEMA_VALIDATION = "s69-analyst-validation-1"
SCHEMA_PACK_VALIDATION = "s69-analyst-pack-validation-1"
SCHEMA_LIMITS = "s69-authorized-limits-1"
SCHEMA_CONTRACT = "s69-analyst-safety-contract-1"

CONTRACT_DOC = "design/S69_ANALYST_PACK_SAFETY_CONTRACT_2026-10-05.md"
CHOICES_RECORD = "design/data/S66_CHOICES_RECORD_2026-10-04.json"
S66_CONTRACT = "design/S66_PRIVACY_SPEND_GATE_2026-10-04.md"
DESIGN_DOC = "design/LLM_ANALYST_DESIGN_2026-10-04.md"
ADDENDUM = "design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md"
DECISION_REF = "design/AUTONOMOUS_DECISIONS_2026-09-29.md DEC-087 (2026-10-04)"
ATTRIBUTION_ID = "attr-satmaps-s69-analyst-pack-20261005-sub01"

MAX_CANDIDATES = 25          # engine candidates in one pack (design section 2)
MAX_PROPOSALS = 5            # report proposals (design section 3.2)
MAX_BARS = 120               # last-120 daily candles (design section 2)
MAX_THESIS = 3               # thesis bullets per proposal (design section 3.2)
MAX_CITES = 8                # evidence ids per claim
POSITIONS = ("HOLD", "TRAIL", "TRIM", "EXIT")
ACTIONS = ("BUY", "WATCH", "SKIP")
POSTURES = ("Press", "Normal", "Selective", "Defensive", "Cash")
DIRECTIONS = ("above", "below")
CONFIDENCE_TOKEN = "UNCALIBRATED"

GATE_LIQ_CAP_PCT = 1         # M3 standard profile liquidity cap share of ADTV
RANK_RULE = ("engine Moves-strip key: rs63Pctile * min(rvol20, 4.0), desc, symbol "
             "tie-break (port of build_theme_matrix.py new_setups ranking)")

REPORT_KEYS = ("schema", "pack_hash", "generated_date", "posture", "market_read",
               "proposals", "positions", "risk_budget", "watch_triggers", "confidence")
PROPOSAL_KEYS = ("symbol", "candidate_id", "action", "entry_style", "entry", "stop",
                 "target", "size_multiplier", "shares", "risk_inr", "thesis",
                 "invalidation", "conflict", "confidence")
POSITION_KEYS = ("symbol", "candidate_id", "verdict", "rule")
TRIGGER_KEYS = ("symbol", "candidate_id", "level", "direction", "cites")
THESIS_KEYS = ("text", "cites")
RISK_BUDGET_KEYS = ("status", "max_new_trades", "total_new_risk_inr",
                    "total_new_risk_pct", "heat_after_inr", "heat_cap_pct", "reason")

# Forbidden executable/suppression vocabulary (bounded scan, versioned here).
FORBIDDEN_KEY_MARKERS = ("order", "execute", "place_", "armed", "arm_", "broker",
                         "suppress", "silence")
FORBIDDEN_VALUE_MARKERS = ("suppress", "silence", "hold the signal", "hide the signal")

PACK_LIMITATIONS = (
    "The pack carries existing payload fields only; nothing is computed, smoothed or filled.",
    "A missing value is a named gap with a reason and an unlock; unknown is never zero.",
    "Shadow fields are labeled with their research-only source; they are not validated.",
    "The pack is public-only; non-public classes are redacted by the S-66 gate on reuse.",
)
REPORT_LIMITATIONS = (
    "Validation is structural + numeric over the report's structured fields; free text is not a numeric surface.",
    "A withheld proposal's numbers are never echoed; only reasons are returned.",
    "Correlation is reported as a warning; it is not a hard refusal in v1.",
    "This validator checks a report; it never places, sizes or authorizes a trade.",
)

# ---------------------------------------------------------------------------
# The frozen safety contract (consumes the ratified S-66 choices record)
# ---------------------------------------------------------------------------

def safety_contract():
    """The frozen five decisions, exactly as ratified by S-66 + DEC-087.

    Recorded safety defaults, NOT account values. C4 and C5 stay unresolved/unset
    with named refusals; no fabricated default is allowed to replace them.
    """
    return {
        "schema": SCHEMA_CONTRACT,
        "node": "S-69",
        "attribution_id": ATTRIBUTION_ID,
        "sources": [
            CHOICES_RECORD,
            DECISION_REF,
            S66_CONTRACT,
            ADDENDUM + " (Decision boundaries and unresolved choices)",
        ],
        "label": ("FROZEN SAFETY CONTRACT - recorded decisions, not account values; "
                  "no provider or model admitted; no paid calls; no secrets."),
        "decisions": [
            {
                "id": "C1",
                "choice": "model / privacy class",
                "status": "recorded_default",
                "frozen": "OFF",
                "detail": ("Default OFF. No paid calls. Remote default public-only: no "
                           "capital/risk aggregates, positions/tradebook or credentials "
                           "without separate explicit authorization. Local is not "
                           "automatically admitted."),
                "refusal": "no paid calls; remote public-only until separately authorized",
                "unresolved_subitems": ["model identity (unadmitted)",
                                        "provider admission (not granted)"],
            },
            {
                "id": "C2",
                "choice": "down-only quantity policy",
                "status": "recorded_default",
                "frozen": "proposed ceiling only (down-only)",
                "detail": ("A proposed quantity is a separate down-only field "
                           "(multiplier in [0, 1] against the engine's shares): a "
                           "proposed ceiling only, never a silent engine sizing change."),
                "refusal": "size increases, adds and averaging down are refused",
                "unresolved_subitems": [],
            },
            {
                "id": "C3",
                "choice": "sell scope",
                "status": "recorded_default",
                "frozen": "long-only position review; no short proposals",
                "detail": ("Long-only position review by default. Short/sell ideas "
                           "require separate explicit authorization (default: no shorts)."),
                "refusal": "short/sell proposals refused; no short ideas admitted",
                "unresolved_subitems": [],
            },
            {
                "id": "C4",
                "choice": "calibration endpoint / horizon / bucket mapping / tolerance",
                "status": "UNRESOLVED",
                "frozen": None,
                "unresolved_fields": {
                    "endpoint": {"value": None, "status": "UNRESOLVED",
                                 "refusal": "calibration endpoint not decided; no fabricated default"},
                    "horizon": {"value": None, "status": "UNRESOLVED",
                                "refusal": "calibration horizon not decided; no fabricated default"},
                    "bucket_mapping": {"value": None, "status": "UNRESOLVED",
                                       "refusal": "confidence bucket mapping not decided; no fabricated default"},
                    "tolerance": {"value": None, "status": "UNRESOLVED",
                                  "refusal": "calibration tolerance not decided; no fabricated default"},
                },
                "detail": ("Named refusals only - no fabricated defaults. Until frozen, "
                           "no numerical confidence is shown or claimed."),
                "refusal": ("calibration unresolved: no numerical confidence shown or "
                            "claimed; confidence renders as UNCALIBRATED"),
                "unresolved_subitems": ["calibration endpoint", "calibration horizon",
                                        "calibration bucket mapping", "calibration tolerance"],
            },
            {
                "id": "C5",
                "choice": "spend cap",
                "status": "UNSET",
                "frozen": None,
                "detail": ("No explicit spend cap is authorized. An unknown cap refuses "
                           "paid calls."),
                "refusal": "spend cap unset: unknown cap refuses paid calls",
                "unresolved_subitems": ["spend cap value"],
            },
        ],
        "off_behavior": {
            "mode": "off",
            "paid_calls": False,
            "remote_input_classes": ["public"],
            "local_admitted": False,
            "short_proposals": False,
            "numerical_confidence": False,
            "signal_suppression": False,
            "credentials_serialization": "never",
            "note": ("Until decided: OFF / no paid calls / no shorts / no numerical "
                     "confidence / no suppression; existing-policy position review only."),
        },
        "not_account_values": ("These are recorded decisions from the S-66 record and "
                               "DEC-087, not owner account, capital, risk or budget values."),
        "change_rule": "Changing any of these requires an explicit owner decision.",
    }


def safety_summary():
    """Compact decision summary carried inside the pack (id/status/frozen/refusal)."""
    out = []
    for d in safety_contract()["decisions"]:
        out.append({
            "id": d["id"], "choice": d["choice"], "status": d["status"],
            "frozen": d.get("frozen"), "refusal": d["refusal"],
        })
    return out


def calibration_refusal():
    """The C4 named refusal used wherever a confidence number would appear."""
    return ("calibration endpoint/horizon/bucket/tolerance are UNRESOLVED (C4); no "
            "numerical confidence is shown or claimed - confidence renders as "
            + CONFIDENCE_TOKEN)


def spend_refusal():
    """The C5 named refusal used wherever a spend number would appear."""
    return ("spend cap is UNSET (C5); an unknown cap refuses paid calls - no paid call "
            "is made by this node")


# ---------------------------------------------------------------------------
# Indicator stack slot registry (design section 2; existing payload fields only)
# ---------------------------------------------------------------------------

# admission vocabulary:
#   engine   - the engine's own plan/rank/gate inputs (ui/js/app.js, levels.js)
#   display  - existing payload field shown by the product, not a plan/gate input
#   shadow   - labeled research-only in ui/js/lab.js 18f gallery ("research only,
#              not validated"); never a decision input
#   not_built- the field is not in the current payload (named gap + unlock)

SLOT_SPECS = (
    ("rs63", ("rs63",), "engine",
     "ui/js/app.js Moves ranking input (rs63Pctile*min(rvol20,4)); display in drawers"),
    ("rs63_pctile", ("rs63Pctile",), "engine",
     "ui/js/app.js Moves ranking key input"),
    ("c7", ("c7",), "display", "build_theme_matrix.py row contract (7-session change)"),
    ("c21", ("c21",), "display", "build_theme_matrix.py row contract (21-session change)"),
    ("c63", ("c63",), "display", "build_theme_matrix.py row contract (63-session change)"),
    ("c126", ("c126",), "display", "build_theme_matrix.py row contract (126-session change)"),
    ("stage", ("stage", "stagePrior"), "display",
     "build_theme_matrix.py G48 lifecycle stage (forming/played)"),
    ("weinstein_stage", ("wStage", "wStageTxt", "wStageSinceSess", "wStageSinceDate"),
     "display", "build_theme_matrix.py G65 Weinstein stage + duration"),
    ("adr20", ("adr20",), "engine", "ui/js/levels.js computeLevels ADR unit input"),
    ("atr_pct", ("atrp20", "atrp14"), "display",
     "build_theme_matrix.py ATR%% fields (14/20)"),
    ("extension_bands", ("ext10Adr", "ext10Pct", "ext10Note"), "shadow",
     "ui/js/lab.js 18f gallery: research only, not validated"),
    ("rmv", ("rmv", "rmvZones", "rmvS0"), "shadow",
     "ui/js/lab.js 18f gallery: research only, not validated"),
    ("coil_squeeze", ("sqzOn", "sqzRel", "sqzMom"), "display",
     "build_theme_matrix.py G63 TTM squeeze; coil admission queued (Lab row 36)"),
    ("burst", ("burst",), "shadow",
     "ui/js/lab.js 18f gallery: research only, not validated"),
    ("rvol20", ("rvol20",), "engine",
     "ui/js/app.js evaluateStockGates volume conditioning input"),
    ("delivery", ("deliveryConf",), "display",
     "build_theme_matrix.py delivery-confidence field"),
    ("liquidity", ("adtvCr",), "engine",
     "ui/js/app.js turnover floor + levels.js M3 liquidity cap input"),
    ("setup_age", ("setupAge",), "engine",
     "ui/js/levels.js EP young-tolerance input"),
    ("listed_sessions", ("listedSessions",), "engine",
     "ui/js/levels.js IPO tolerance input"),
    ("cl_range", ("clRange",), "engine",
     "ui/js/app.js close-range gate input"),
)

NOT_BUILT_SLOTS = (
    ("ti65", "TI65 trend-intensity ratio is not in the current payload "
             "(Lab/placement row 38 queued; formula defined in "
             "design/MERICOURT_SCRIPTS_REVIEW_2026-09-27.md)",
     "a builder field + Lab admission; until then it cannot be cited"),
    ("reliability", "trend x tightness reliability states are not in the current "
                    "payload (Lab/placement rows 63-69 queued)",
     "a builder field + Lab admission; until then it cannot be cited"),
    ("dma21_structure", "21-DMA structure state is not in the current payload "
                        "(ui/js/lab.js 18f gallery: source value unavailable)",
     "a builder field (placement row 75) + Lab admission"),
    ("buyable_zone", "buyable zone (<= EMA21-high + 1xATR) is not in the current "
                     "payload (placement row 75 queued)",
     "a builder field (placement row 75) + Lab admission"),
    ("volume_dryup", "volume dry-up is not in the current payload "
                     "(Lab row 34 queued; rvol20 is carried separately)",
     "a builder field + Lab admission"),
)

PACK_MISSING = (
    ("mcclellan_oscillator",
     "the McClellan oscillator is not a payload field; the UI derives it at render "
     "time from the breadth advances/declines series (ui/js/breadth_command.js)",
     "a builder field or a contract-approved pack-side derivation"),
    ("nifty_cycle_day",
     "the Nifty 21-DMA cycle day is not in the current payload (placement row 82 queued)",
     "a builder field + Lab admission"),
    ("authorized_limits",
     "authorized capital/risk/budget/heat/trade limits were not supplied at build "
     "time - no fallback account values exist",
     "an owner-authorized limits record (" + SCHEMA_LIMITS + ")"),
    ("exit_admission",
     "no admitted-exit list is present in the current payload; exit policies P1-P8 "
     "remain Lab research (gates.json retained v1, DEC-079)",
     "a Lab admission record"),
    ("positions_detail",
     "position-level detail is a non-public class (positions_tradebook); redacted by "
     "default - only for a local model or explicit owner opt-in (S-66 class rule)",
     "explicit owner opt-in recorded in the S-66 admission record"),
)


def _slot(name, fields, value, session, admission, admission_source,
          reason=None, unlock=None):
    """One indicator-stack slot. A null value is named; a missing field is a gap."""
    if isinstance(value, dict):
        missing_parts = [k for k, v in value.items() if v is None]
    else:
        missing_parts = []
    if admission == "not_built":
        status = "missing"
    elif value is None:
        status = "unknown"
    elif isinstance(value, dict) and all(v is None for v in value.values()):
        status = "unknown"
    else:
        status = "present"
    if status == "unknown" and not reason:
        reason = ("the field exists in the payload but is not published for this "
                  "candidate at this session")
    return {
        "name": name, "fields": list(fields), "value": value, "as_of": session,
        "status": status, "reason": reason, "unlock": unlock,
        "admission": admission, "admission_source": admission_source,
        "missing_parts": missing_parts,
    }


def indicator_stack(row, session):
    """The per-candidate indicator stack over existing payload fields."""
    slots = []
    for name, fields, admission, src in SLOT_SPECS:
        if len(fields) == 1:
            value = row.get(fields[0])
        else:
            value = {f: row.get(f) for f in fields}
        slots.append(_slot(name, fields, value, session, admission, src))
    for name, reason, unlock in NOT_BUILT_SLOTS:
        slots.append(_slot(name, (), None, session, "not_built", None,
                           reason=reason, unlock=unlock))
    return slots


# ---------------------------------------------------------------------------
# Engine ports (read-only): gate status + sizing
# ---------------------------------------------------------------------------

def engine_gate_status(row):
    """Faithful port of ui/js/app.js evaluateStockGates steps 1-5 (defaults config).

    The gate thresholds are the UI's own DEFAULT_GATES_CONFIG (ui/js/app.js lines
    4-11), NOT config/gates.json (that file is the retained-v1 admission record).
    Returns {withheld, reason, tier, plain_reason} - a withheld plan cannot BUY.
    """
    cfg = {"enabled": True,
           "adrFloor": {"active": True, "smallCapMin": 2.5, "largeCapMin": 1.2,
                        "largeCapTurnoverCr": 20.0},
           "turnoverFloor": {"active": True, "minCr": 3.0},
           "closeRangeGate": {"active": True, "minPct": 55},
           "volumeConditioning": {"active": True, "breakoutRvolMin": 1.30,
                                  "reversionRvolMax": 0.85},
           "statutoryCollar": {"active": True}}
    r = row or {}
    series = r.get("series")
    if r.get("isT2T") or (isinstance(series, str) and series in ("BE", "BZ", "SM", "ST")):
        return {"withheld": True, "reason": "T2T / BE Series", "tier": "Surveillance",
                "plain_reason": "the stock trades trade-for-trade (BE series) - no intraday exit"}
    hazards = r.get("hazards") or []
    if r.get("circuitBand") == "2%" or (isinstance(hazards, list) and "CIRCUIT_2PCT" in hazards):
        return {"withheld": True, "reason": "Inferred 2% Band Rule", "tier": "Surveillance",
                "plain_reason": "the current inferred band rule blocks this plan"}
    if r.get("circuit") in ("COLLAR_2PCT", "UC_RISK", "LC_RISK"):
        return {"withheld": True, "reason": "Reported Circuit/Band Rule", "tier": "Surveillance",
                "plain_reason": "the current reported band rule blocks this plan"}
    adtv = r.get("adtvCr")
    if adtv is None:
        return {"withheld": False, "reason": None, "tier": "Unclassified",
                "plain_reason": "no 20-day ADTV yet (young listing) - liquidity unclassified"}
    if adtv < cfg["turnoverFloor"]["minCr"]:
        return {"withheld": True, "reason": "ADTV below the turnover floor",
                "tier": "Illiquid",
                "plain_reason": "20-day traded turnover is under the 3.0 Cr floor - too illiquid to size safely"}
    cap = r.get("cap")
    is_large = (adtv >= cfg["adrFloor"]["largeCapTurnoverCr"]) or (
        isinstance(cap, (int, float)) and cap >= 20000.0)
    tier = "Large/Liquid" if is_large else "Small/Mid"
    min_adr = cfg["adrFloor"]["largeCapMin"] if is_large else cfg["adrFloor"]["smallCapMin"]
    adr = r.get("adr20")
    if adr is None:
        adr = r.get("atrp20") or 0.0
    if adr < min_adr:
        return {"withheld": True, "reason": "ADR below the tier floor", "tier": tier,
                "plain_reason": "average daily range is under the floor for this name - too quiet for this style"}
    cl = r.get("clRange")
    if cl is not None and cl < cfg["closeRangeGate"]["minPct"] / 100.0:
        return {"withheld": True, "reason": "Close Range below the dump-wick floor",
                "tier": tier,
                "plain_reason": "the close finished in the bottom of the day's range (selling into the close)"}
    rv = r.get("rvol20")
    rv = rv if isinstance(rv, (int, float)) else 1.0
    setups = r.get("setups") or []
    is_breakout = any(s in ("IPO_BREAKOUT", "EP_EVENT", "DAY1_EP", "UNVERIFIED") for s in setups)
    is_reversion = any(s in ("MA_PULLBACK", "SQUEEZE") for s in setups)
    if is_breakout and rv < cfg["volumeConditioning"]["breakoutRvolMin"]:
        return {"withheld": True, "reason": "Breakout rVol below the floor", "tier": tier,
                "plain_reason": "breakout volume is under the floor - no real participation behind the move"}
    if is_reversion and rv > cfg["volumeConditioning"]["reversionRvolMax"]:
        return {"withheld": True, "reason": "Reversion rVol above the ceiling", "tier": tier,
                "plain_reason": "pullback volume is above the ceiling - no volume dry-up yet, still being sold"}
    return {"withheld": False, "reason": None, "tier": tier, "plain_reason": None}


def engine_entry(row):
    """The engine's own entry price for a planned row (computeLevels order).

    E1/E3 size at the trigger (planPivot); E2 at the declared E2 ceiling
    (entryPriceE2, the builder's trigger + 0.5 ADR). No style -> the trigger.
    """
    pivot = row.get("planPivot")
    style = row.get("entryStyle")
    if style == "E2":
        e2 = row.get("entryPriceE2")
        if isinstance(e2, (int, float)):
            return {"entry": e2, "basis": "e2-max", "style": "E2"}
    if isinstance(pivot, (int, float)):
        return {"entry": pivot, "basis": "retest" if style == "E3" else "trigger",
                "style": style}
    return {"entry": None, "basis": None, "style": style}


def _sizing_inputs(source):
    """Extract (entry, stop, adtvCr) from a payload row OR a pack candidate."""
    if isinstance(source, dict) and "engine_plan" in source:
        plan = source.get("engine_plan") or {}
        gate_inputs = plan.get("gate_inputs") or {}
        return plan.get("entry"), plan.get("stop"), gate_inputs.get("adtvCr")
    return engine_entry(source)["entry"], source.get("planStop"), source.get("adtvCr")


def engine_sizing(source, limits):
    """Documented port of ui/js/levels.js computeLevels sizing + M3 liquidity cap.

    `source` is a payload row or a pack candidate. shares = min(max(0,
    min(sharesRisk, sharesExposure)), sharesLiquidity) when the source carries
    adtvCr; the standard 1%% ADTV liquidity cap applies (the aggressive 2%%
    profile is not admitted here). Returns shares + risk_inr + the exact inputs.
    """
    entry, stop, adtv = _sizing_inputs(source)
    if not isinstance(entry, (int, float)) or not isinstance(stop, (int, float)):
        return {"status": "refused", "reason": "no-engine-levels",
                "detail": "entry/stop unavailable for this candidate"}
    risk_per_share = entry - stop
    if risk_per_share <= 0:
        return {"status": "refused", "reason": "no-risk-distance",
                "detail": "entry - stop must be positive"}
    capital = limits["capital"]
    risk_pct = limits["risk_pct"]
    max_exp = limits["max_exposure_pct"]
    risk_budget = capital * (risk_pct / 100.0)
    shares_risk = math.floor(risk_budget / risk_per_share)
    exp_cap = capital * (max_exp / 100.0)
    shares_exp = math.floor(exp_cap / entry) if entry > 0 else 0
    if isinstance(adtv, (int, float)) and adtv > 0:
        liq_cap = adtv * 1e7 * GATE_LIQ_CAP_PCT / 100.0
        shares_liq = math.floor(liq_cap / entry)
        shares = min(max(0, min(shares_risk, shares_exp)), shares_liq)
    else:
        shares_liq = None
        shares = max(0, min(shares_risk, shares_exp))
    return {
        "status": "ok", "shares": shares, "risk_inr": round(shares * risk_per_share, 4),
        "inputs": {
            "capital": capital, "risk_pct": risk_pct, "max_exposure_pct": max_exp,
            "entry": entry, "stop": stop, "risk_per_share": risk_per_share,
            "shares_risk": shares_risk, "shares_exposure": shares_exp,
            "shares_liquidity": shares_liq, "liquidity_cap_pct": GATE_LIQ_CAP_PCT,
        },
        "rule": ("port of ui/js/levels.js computeLevels sizing + M3 1%% ADTV cap "
                 "(standard profile)"),
    }


def limits_schema_error(limits):
    """None when the authorized limits record is valid, else (code, detail)."""
    if not isinstance(limits, dict):
        return ("schema", "limits record is not an object")
    required = ("schema", "label", "capital", "risk_pct", "max_exposure_pct",
                "max_new_trades", "daily_new_risk_pct", "heat_cap_pct",
                "open_heat_inr", "source", "date")
    for k in required:
        if k not in limits:
            return ("schema", "missing limits key %s" % k)
    for k in limits:
        if k not in required:
            return ("schema", "unknown limits key %s" % k)
    if limits["schema"] != SCHEMA_LIMITS:
        return ("schema", "limits schema mismatch")
    if not isinstance(limits["label"], str) or "AUTHORIZED" not in limits["label"]:
        return ("schema", "limits label must state AUTHORIZED")
    if not isinstance(limits["source"], str) or not limits["source"]:
        return ("schema", "limits source required")
    if not isinstance(limits["date"], str) or not limits["date"]:
        return ("schema", "limits date required")
    for k in ("capital", "risk_pct", "max_exposure_pct", "daily_new_risk_pct",
              "heat_cap_pct", "open_heat_inr"):
        v = limits[k]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            return ("schema", "%s must be a finite number" % k)
    if limits["capital"] <= 0:
        return ("schema", "capital must be > 0")
    if not (0.1 <= limits["risk_pct"] <= 10):
        return ("schema", "risk_pct must be within 0.1-10")
    if not (5 <= limits["max_exposure_pct"] <= 100):
        return ("schema", "max_exposure_pct must be within 5-100")
    if isinstance(limits["max_new_trades"], bool) or not isinstance(limits["max_new_trades"], int) \
            or limits["max_new_trades"] < 1:
        return ("schema", "max_new_trades must be an integer >= 1")
    if limits["daily_new_risk_pct"] <= 0:
        return ("schema", "daily_new_risk_pct must be > 0")
    if limits["heat_cap_pct"] <= 0:
        return ("schema", "heat_cap_pct must be > 0")
    if limits["open_heat_inr"] < 0:
        return ("schema", "open_heat_inr must be >= 0")
    return None


# ---------------------------------------------------------------------------
# Pack build
# ---------------------------------------------------------------------------

def moves_key(row):
    """The engine's own Moves-strip ranking key (build_theme_matrix.py new_setups)."""
    rs = row.get("rs63Pctile")
    rv = row.get("rvol20")
    rs = rs if isinstance(rs, (int, float)) else 0.0
    rv = rv if isinstance(rv, (int, float)) else 0.0
    return rs * min(rv, 4.0)


def select_candidates(rows):
    """The engine's own candidates: rows with setups and hist >= 15, Moves-key desc.

    At most MAX_CANDIDATES; deterministic (symbol tie-break). This is the same
    filter + key the engine uses for its published Moves strip, extended to 25.
    """
    pool = [r for r in rows if r.get("setups") and (r.get("hist") or 0) >= 15]
    pool.sort(key=lambda r: (-moves_key(r), str(r.get("s") or "")))
    return pool


def theme_sort_metric(t):
    """Port of ui/js/app.js getThemeSortMetric default ('auto') branch."""
    def _jsnum(v):
        return v if isinstance(v, (int, float)) else None
    rs20 = _jsnum(t.get("groupRs"))
    rs63 = _jsnum(t.get("medianRel63d"))
    br_v = t.get("breadth")
    if "breadth" not in t:
        br = 0.0
    elif br_v is None:
        br = -2.5                      # JS null - 50 = -50, x0.05
    else:
        br = (br_v - 50.0) * 0.05
    rv_v = t.get("themeRvol")
    rv_v = rv_v if isinstance(rv_v, (int, float)) else 1.0   # JS: falsy -> 1.0
    rv = min(max(rv_v - 1.0, -0.5), 1.5) * 0.5
    return (rs20 if rs20 is not None else 0.0) * 2.0 \
        + (rs63 if rs63 is not None else 0.0) * 1.0 + br + rv


THEME_FIELDS = ("name", "grain", "sector", "ind", "count", "turnoverCr", "themeRvol",
                "breadth", "state", "stateToken", "score", "groupRs", "medianRel1d",
                "medianRel5d", "medianRel20d", "medianRel63d", "rankRs63", "rankRs20",
                "rankDelta5d", "burstN", "burstState", "burstScore", "burstValidated",
                "setupCount", "nEligible")


def _theme_entry(t):
    out = {k: t.get(k) for k in THEME_FIELDS}
    out["sort_metric"] = round(theme_sort_metric(t), 4)
    return out


def _regime_block(payload, session):
    regime = payload.get("regime") or {}
    breadth = payload.get("breadth") or {}
    mbi_days = payload.get("mbiDays") or []
    latest_mbi = None
    for d in mbi_days:
        if d.get("date") == session:
            latest_mbi = d
    if latest_mbi is None and mbi_days:
        latest_mbi = mbi_days[-1]
    mbi = None
    if latest_mbi:
        mbi = {"date": latest_mbi.get("date"), "cols": latest_mbi.get("cols"),
               "colours": latest_mbi.get("colours"), "score": latest_mbi.get("score"),
               "dayColour": latest_mbi.get("dayColour"),
               "carried": latest_mbi.get("carried"), "warning": latest_mbi.get("warning"),
               "redColumns": latest_mbi.get("redColumns")}
    series = breadth.get("series") or {}
    dates = breadth.get("dates") or []
    tail_cols = ("advances", "declines", "netBreadth", "ratio5", "ratio10",
                 "above20dma", "above50dma", "above200dma", "up25in20", "down25in20", "xp")
    n_tail = min(5, len(dates))
    tail = []
    for i in range(len(dates) - n_tail, len(dates)):
        row = [dates[i]]
        for c in tail_cols:
            col = series.get(c) or []
            row.append(col[i] if i < len(col) else None)
        tail.append(row)
    xp = breadth.get("xp") or {}
    return {
        "session": session,
        "fields": {k: regime.get(k) for k in (
            "regime", "substate", "slopeWord", "medianReturn", "advCount", "decCount",
            "netBreadth", "breadthAbove20dma", "breadthAbove50dma", "breadthAbove200dma",
            "breadthSlope5d", "netNhnlRatio", "returnDispersion", "volumeRatio",
            "medRvol", "surgeCount", "medAtrp", "volState", "flipSession",
            "sessionsSinceFlip")},
        "flip_consequence": regime.get("flipConsequence"),
        "mbi": mbi,
        "breadth_tail": {"columns": ["session"] + list(tail_cols), "rows": tail},
        "xp": {k: xp.get(k) for k in ("latest", "band", "z", "seeded", "suspect",
                                      "threshold_pct", "sessions")},
        "missing": [
            {"name": "mcclellan_oscillator",
             "reason": ("not a payload field; the UI derives it at render time from the "
                        "breadth advances/declines series (ui/js/breadth_command.js)"),
             "unlock": "a builder field or a contract-approved pack-side derivation"},
            {"name": "nifty_cycle_day",
             "reason": ("the Nifty 21-DMA cycle day is not in the current payload "
                        "(placement row 82 queued)"),
             "unlock": "a builder field + Lab admission"},
        ],
    }


def _lab_status(payload):
    lab = payload.get("lab") or {}
    return {
        "build_status": lab.get("buildStatus"),
        "engine_audit": {
            "verdict": "NOT SAFE",
            "quote": ("NOT SAFE to wire config/gates.json into the UI as a "
                      "'measured edge' stamp."),
            "source": "design/ENGINE_CORE_AUDIT_2026-09-27.md (Wave 3 engine core audit)",
            "decision": ("config/gates.json retained v1; no promotion (DEC-079, "
                         "design/AUTONOMOUS_DECISIONS_2026-09-29.md)"),
        },
        "shadow_features": [
            {"name": "burst", "source": "ui/js/lab.js 18f gallery: research only, not validated"},
            {"name": "rmv", "source": "ui/js/lab.js 18f gallery: research only, not validated"},
            {"name": "ext10Adr", "source": "ui/js/lab.js 18f gallery: research only, not validated"},
            {"name": "qScore", "source": "ui/js/lab.js 18f gallery: research only, not validated"},
        ],
        "not_built_features": [
            {"name": "21-DMA state", "source": "ui/js/lab.js 18f gallery: source value unavailable"},
            {"name": "Ants Bullish", "source": "ui/js/lab.js 18f gallery: source value unavailable"},
            {"name": "CumSUV", "source": "ui/js/lab.js 18f gallery: source value unavailable"},
            {"name": "TI65", "source": "design/MERICOURT_SCRIPTS_REVIEW_2026-09-27.md; Lab row 38 queued"},
            {"name": "reliability", "source": "consolidated spec 6.5/D1b; Lab rows 63-69 queued"},
        ],
        "exit_admission": {
            "status": "missing",
            "reason": ("no admitted-exit list is present in the current payload; exit "
                       "policies P1-P8 remain Lab research"),
            "unlock": "a Lab admission record",
        },
    }


def _risk_state(payload):
    journal = payload.get("journal") or {}
    open_pos = journal.get("open") or []
    closed_pos = journal.get("closed") or []
    return {
        "open_positions_count": len(open_pos),
        "closed_positions_count": len(closed_pos),
        "journal_source": ("journal block of the source payload"),
        "open_heat": {
            "status": "missing",
            "reason": ("open heat requires authorized capital/risk limits and a "
                       "verified position record - no fallback account values"),
            "unlock": "an owner-authorized limits record (" + SCHEMA_LIMITS + ")",
        },
        "limits": {
            "status": "missing",
            "reason": ("authorized capital/risk/budget/heat/trade limits were not "
                       "supplied - no fallback account values exist"),
            "unlock": "an owner-authorized limits record (" + SCHEMA_LIMITS + ")",
        },
        "position_detail": {
            "status": "redacted-by-default",
            "class": S66.CLASS_POSITIONS,
            "reason": ("position-level detail is a non-public class; only for a local "
                       "model or explicit owner opt-in (S-66 class rule)"),
        },
    }


def _candidate(row, rank, session, candles, buffer_sha):
    sym = row.get("s")
    gate = engine_gate_status(row)
    plan_pivot = row.get("planPivot")
    plan_stop = row.get("planStop")
    plan_target = row.get("planTarget")
    entry = engine_entry(row)
    if plan_pivot is None or plan_stop is None:
        plan_status = "no-plan"
        plan_reason = (row.get("planNote") or
                       "no plan: published pivot/stop unavailable")
    elif gate["withheld"]:
        plan_status = "withheld"
        plan_reason = gate["plain_reason"]
    else:
        plan_status = "planned"
        plan_reason = None
    plan = {
        "status": plan_status,
        "family": row.get("planFamily"),
        "pattern": row.get("patternName"),
        "entry_style": row.get("entryStyle"),
        "entry": entry["entry"],
        "entry_basis": entry["basis"],
        "pivot": plan_pivot,
        "stop": plan_stop,
        "target": plan_target,
        "entry_price_e2": row.get("entryPriceE2"),
        "style_note": row.get("styleNote"),
        "target_source": row.get("targetSource"),
        "overhead_r": row.get("overheadR"),
        "rr_shortfall": row.get("rrShortfall"),
        "target_flag": row.get("targetFlag"),
        "target_reason": row.get("targetReason"),
        "plan_note": row.get("planNote"),
        "shares": None,
        "risk_inr": None,
        "sizing": {
            "status": "missing",
            "reason": ("authorized capital/risk limits required - no fallback account "
                       "values; engine shares cannot be derived"),
            "unlock": "an owner-authorized limits record (" + SCHEMA_LIMITS + ")",
        },
        "withheld": gate["withheld"] or plan_status == "no-plan",
        "withheld_reason": plan_reason,
        "withheld_tier": gate["tier"] if gate["withheld"] else None,
        "gate_inputs": {k: row.get(k) for k in
                        ("isT2T", "series", "circuit", "circuitBand", "hazards",
                         "adtvCr", "adr20", "clRange", "rvol20")},
    }
    chart = None
    c = candles.get(sym) if isinstance(candles, dict) else None
    if c and c.get("bars"):
        bars = c["bars"][-MAX_BARS:]
        chart = {
            "bar_columns": ["open", "high", "low", "close", "volume", "session"],
            "bars": bars,
            "source": {
                "candle_index": c.get("index"),
                "buffer_sha256": buffer_sha,
                "window_bars": len(bars),
                "session_dates_covered": [bars[0][5], bars[-1][5]],
            },
        }
    return {
        "id": "C%d" % rank,
        "rank": rank,
        "symbol": sym,
        "sector": row.get("sector"),
        "industry": row.get("ind"),
        "sub_industry": row.get("sub"),
        "close": row.get("px"),
        "day_change_pct": row.get("c"),
        "setups": row.get("setups"),
        "identifiers": {
            "ipo": row.get("ipo"),
            "ipo_origin": row.get("ipoOrigin"),
            "ipo_identity_state": row.get("ipoIdentityState"),
            "ep_event": row.get("epEvent"),
            "ep_catalyst": row.get("epCatalyst"),
            "is_new": row.get("isNew"),
        },
        "listed_sessions": row.get("listedSessions"),
        "history_bars": row.get("hist"),
        "setup_age": row.get("setupAge"),
        "seq_tail": row.get("seq"),
        "ranking": {
            "rule": RANK_RULE,
            "rs63_pctile": row.get("rs63Pctile"),
            "rvol20": row.get("rvol20"),
            "key": round(moves_key(row), 4),
        },
        "engine_plan": plan,
        "indicator_stack": indicator_stack(row, session),
        "chart": chart,
    }


def _evidence_index(pack):
    idx = {}
    idx["RG"] = {"kind": "regime", "label": "regime block (session %s)" % pack["session"]}
    for i, t in enumerate(pack["themes"]["top"] + pack["themes"]["bottom"], 1):
        idx["T%d" % i] = {"kind": "theme", "label": t.get("name")}
    idx["LB"] = {"kind": "lab", "label": "lab status block"}
    idx["RS"] = {"kind": "risk_state", "label": "risk state block"}
    for cand in pack["candidates"]:
        idx[cand["id"]] = {"kind": "candidate", "label": cand["symbol"]}
    for i, m in enumerate(pack["missing"], 1):
        idx["M%d" % i] = {"kind": "missing", "label": m["name"]}
    return idx


def build_pack(payload, candles, session, generated_date, artifact=None,
               buffer_sha=None, limits=None):
    """Build the deterministic, hashed, dated Analyst pack from EXISTING data.

    payload: decoded source payload (regime/themes/rows/lab/journal blocks).
    candles: {symbol: {"bars": [[o,h,l,c,v,date],...], "index": [start,count]}}.
    limits:  optional authorized limits record; when present engine shares are
             derived (still a separate field, never an engine mutation).
    """
    rows = payload.get("rows") or []
    if rows and isinstance(rows, dict):
        cols = rows.get("cols") or []
        rows = [dict(zip(cols, r)) for r in rows.get("data") or []]
    cands = select_candidates(rows)
    candidates = []
    for i, r in enumerate(cands[:MAX_CANDIDATES], 1):
        cand = _candidate(r, i, session, candles, buffer_sha)
        if limits is not None:
            sz = engine_sizing(r, limits)
            if sz["status"] == "ok":
                cand["engine_plan"]["shares"] = sz["shares"]
                cand["engine_plan"]["risk_inr"] = sz["risk_inr"]
                cand["engine_plan"]["sizing"] = {
                    "status": "present", "rule": sz["rule"], "inputs": sz["inputs"],
                }
        candidates.append(cand)
    themes = payload.get("themes") or []
    ranked = sorted(themes, key=lambda t: (-theme_sort_metric(t), str(t.get("name") or "")))
    theme_block = {
        "order_rule": ("port of ui/js/app.js getThemeSortMetric default ('auto') branch, "
                       "desc; name tie-break"),
        "universe_count": len(themes),
        "top": [_theme_entry(t) for t in ranked[:10]],
        "bottom": [_theme_entry(t) for t in ranked[-5:]],
    }
    missing = [{"name": n, "reason": r, "unlock": u} for n, r, u in PACK_MISSING]
    for n, r, u in NOT_BUILT_SLOTS:
        missing.append({"name": n, "reason": r, "unlock": u})
    pack = {
        "schema": SCHEMA_PACK,
        "node": "S-69",
        "contract": CONTRACT_DOC,
        "attribution_id": ATTRIBUTION_ID,
        "session": session,
        "generated_date": generated_date,
        "boundaries": {
            "role": "analyst",
            "proposals_only": True,
            "orders": False,
            "tools": "none",
            "credentials": "none",
            "source_text": "untrusted-data",
            "privacy_class": "public",
            "model": "off (unadmitted; S-66 recorded default)",
            "paid_calls": False,
            "shorts": False,
            "numerical_confidence": False,
            "signal_suppression": False,
            "candidate_cap": MAX_CANDIDATES,
            "proposal_cap": MAX_PROPOSALS,
            "explain_role_separate": True,
        },
        "safety_decisions": safety_summary(),
        "source": {
            "artifact": artifact,
            "candle_buffer_sha256": buffer_sha,
            "payload_session": payload.get("session"),
            "row_count": len(rows),
            "candidate_pool": len(cands),
            "candidate_cap": MAX_CANDIDATES,
        },
        "regime": _regime_block(payload, session),
        "themes": theme_block,
        "candidates": candidates,
        "lab_status": _lab_status(payload),
        "risk_state": _risk_state(payload),
        "missing": missing,
    }
    pack["evidence_index"] = _evidence_index(pack)
    pack["pack_hash"] = pack_hash(pack)
    return pack


def pack_core(pack):
    """The hashed core: every field except pack_hash itself."""
    return {k: v for k, v in pack.items() if k != "pack_hash"}


def pack_hash(pack):
    """sha256 hex over the canonical JSON of the pack core (S-66 canonical form)."""
    return S66.sha256_hex(S66.canonical_json(pack_core(pack)))


# ---------------------------------------------------------------------------
# Pack validator
# ---------------------------------------------------------------------------

def _check(checks, name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok), "detail": detail})
    return bool(ok)


def validate_pack(pack):
    """Structural + integrity validation of one pack. Deterministic."""
    checks = []
    result = {
        "schema": SCHEMA_PACK_VALIDATION,
        "contract": CONTRACT_DOC,
        "status": "refused",
        "reason": None,
        "detail": None,
        "pack_hash": None,
        "counts": {"candidates": 0, "slots": 0, "missing": 0, "charts": 0},
        "checks": checks,
        "limitations": list(PACK_LIMITATIONS),
    }
    if not isinstance(pack, dict):
        result["reason"] = "schema"
        result["detail"] = "pack is not an object"
        return result
    if not _check(checks, "P1 schema tag", pack.get("schema") == SCHEMA_PACK,
                  str(pack.get("schema"))):
        result["reason"] = "schema"
        result["detail"] = "schema tag mismatch"
        return result
    if not _check(checks, "P2 session + generated_date present",
                  isinstance(pack.get("session"), str) and bool(pack.get("session"))
                  and isinstance(pack.get("generated_date"), str)
                  and bool(pack.get("generated_date"))):
        result["reason"] = "schema"
        result["detail"] = "session/generated_date required"
        return result
    stored = pack.get("pack_hash")
    recomputed = pack_hash(pack)
    result["pack_hash"] = recomputed
    if not _check(checks, "P3 hash recomputes (tamper check)", stored == recomputed,
                  "stored %s recomputed %s" % (stored, recomputed)):
        result["reason"] = "hash-drift"
        result["detail"] = "pack content does not match pack_hash"
        return result
    b = pack.get("boundaries") or {}
    ok_b = (b.get("proposals_only") is True and b.get("orders") is False
            and b.get("tools") == "none" and b.get("credentials") == "none"
            and b.get("shorts") is False and b.get("numerical_confidence") is False
            and b.get("signal_suppression") is False
            and b.get("privacy_class") == "public")
    _check(checks, "P4 boundaries frozen (no orders/tools/credentials/shorts/confidence)",
           ok_b, str(b)[:160])
    dec = {d.get("id"): d for d in pack.get("safety_decisions") or []}
    ok_dec = (set(dec) == {"C1", "C2", "C3", "C4", "C5"}
              and dec["C1"]["frozen"] == "OFF" and dec["C4"]["status"] == "UNRESOLVED"
              and dec["C5"]["status"] == "UNSET")
    _check(checks, "P5 five decisions present (C1 OFF, C4 UNRESOLVED, C5 UNSET)", ok_dec)
    cands = pack.get("candidates") or []
    _check(checks, "P6 candidate cap (<= %d)" % MAX_CANDIDATES,
           0 < len(cands) <= MAX_CANDIDATES, "n=%d" % len(cands))
    result["counts"]["candidates"] = len(cands)
    slot_count = 0
    ok_slots = True
    ok_charts = True
    ok_missing = True
    slot_names_missing = set()
    for cand in cands:
        for slot in cand.get("indicator_stack") or []:
            slot_count += 1
            st = slot.get("status")
            if st not in ("present", "unknown", "missing"):
                ok_slots = False
                continue
            if st in ("unknown", "missing") and not slot.get("reason"):
                ok_slots = False
            if st == "missing":
                slot_names_missing.add(slot.get("name"))
                if not slot.get("unlock"):
                    ok_slots = False
            if slot.get("admission") == "shadow" and not slot.get("admission_source"):
                ok_slots = False
            if slot.get("missing_parts"):
                val = slot.get("value")
                if not isinstance(val, dict) or any(val.get(p) is not None
                                                    for p in slot["missing_parts"]):
                    ok_slots = False
        chart = cand.get("chart")
        if not chart or not chart.get("bars") or not chart.get("source"):
            ok_charts = False
        elif chart["source"].get("buffer_sha256") is None \
                or chart["source"].get("candle_index") is None \
                or not chart["source"].get("session_dates_covered"):
            ok_charts = False
        elif len(chart["bars"]) > MAX_BARS:
            ok_charts = False
    _check(checks, "P7 every slot named (unknown/missing reason; shadow source)",
           ok_slots, "slots=%d" % slot_count)
    result["counts"]["slots"] = slot_count
    _check(checks, "P8 source candles referenced for every candidate (<= %d bars)" % MAX_BARS,
           ok_charts and len(cands) > 0)
    result["counts"]["charts"] = sum(1 for c in cands if c.get("chart"))
    miss = pack.get("missing") or []
    miss_names = {m.get("name") for m in miss}
    for m in miss:
        if not m.get("reason") or not m.get("unlock"):
            ok_missing = False
    _check(checks, "P9 pack-level gaps named (reason + unlock)", ok_missing,
           "n=%d" % len(miss))
    _check(checks, "P10 every missing slot is a named pack-level gap",
           slot_names_missing <= miss_names,
           "slot-only: %s" % sorted(slot_names_missing - miss_names))
    result["counts"]["missing"] = len(miss)
    idx = pack.get("evidence_index") or {}
    _check(checks, "P11 evidence index covers candidates",
           all(c.get("id") in idx for c in cands))
    failed = [c for c in checks if not c["ok"]]
    if failed:
        result["reason"] = result["reason"] or "check-failed"
        result["detail"] = result["detail"] or failed[0]["name"]
        return result
    result["status"] = "valid"
    return result


# ---------------------------------------------------------------------------
# Report validator
# ---------------------------------------------------------------------------

def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) \
        and math.isfinite(v)


def _forbidden_scan(obj, path="$"):
    """Bounded scan for execution/suppression vocabulary (keys and short values)."""
    hits = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            kl = str(k).lower()
            if any(m in kl for m in FORBIDDEN_KEY_MARKERS):
                hits.append({"path": "%s.%s" % (path, k), "marker": k})
            hits.extend(_forbidden_scan(v, "%s.%s" % (path, k)))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            hits.extend(_forbidden_scan(v, "%s[%d]" % (path, i)))
    elif isinstance(obj, str):
        vl = obj.lower()
        if any(m in vl for m in FORBIDDEN_VALUE_MARKERS):
            hits.append({"path": path, "marker": "value"})
    return hits


def _withhold(entry, reasons):
    out = {"ref": entry.get("symbol"), "reasons": reasons}
    return out


def validate_report(report, pack, limits=None):
    """Validate an Analyst report against its pack and (optionally) authorized limits.

    Hard rules (design section 4): levels equal the engine's, size down-only,
    withheld plan cannot BUY, refusals stand, cites resolve, hash rules, no
    numerical confidence (C4), no shorts (C3), no fallback account values.
    """
    result = {
        "schema": SCHEMA_VALIDATION,
        "contract": CONTRACT_DOC,
        "status": "refused",
        "reason": None,
        "detail": None,
        "pack_hash": None,
        "pack_integrity": None,
        "counts": {"proposals": 0, "validated": 0, "withheld": 0},
        "posture": None,
        "market_read": None,
        "validated_proposals": [],
        "withheld_proposals": [],
        "warnings": [],
        "risk_budget": None,
        "positions": None,
        "watch_triggers": None,
        "limitations": list(REPORT_LIMITATIONS),
    }
    if not isinstance(pack, dict) or not isinstance(report, dict):
        result["reason"] = "schema"
        result["detail"] = "pack/report must be objects"
        return result
    stored = pack.get("pack_hash")
    recomputed = pack_hash(pack)
    result["pack_hash"] = recomputed
    if stored != recomputed:
        result["reason"] = "hash-drift"
        result["detail"] = "pack content does not match pack_hash"
        return result
    result["pack_integrity"] = "ok"
    if report.get("schema") != SCHEMA_REPORT:
        result["reason"] = "schema"
        result["detail"] = "report schema tag mismatch"
        return result
    if report.get("pack_hash") != recomputed:
        result["reason"] = "out_of_date"
        result["detail"] = "report context_hash does not match the pack hash; old text is never reused"
        return result
    hits = _forbidden_scan(report)
    if hits:
        result["reason"] = "execution-not-authorized"
        result["detail"] = "forbidden execution/suppression vocabulary: %s" % hits[:3]
        return result
    for k in report:
        if k not in REPORT_KEYS:
            result["reason"] = "schema"
            result["detail"] = "unknown report key %s" % k
            return result
    posture = report.get("posture")
    if posture not in POSTURES:
        result["reason"] = "schema"
        result["detail"] = "posture must be one of %s" % (POSTURES,)
        return result
    result["posture"] = posture
    proposals = report.get("proposals")
    if not isinstance(proposals, list) or len(proposals) > MAX_PROPOSALS:
        result["reason"] = "size-limit"
        result["detail"] = "proposals must be a list of at most %d" % MAX_PROPOSALS
        return result
    result["counts"]["proposals"] = len(proposals)
    conf = report.get("confidence")
    if conf is not None and conf != CONFIDENCE_TOKEN:
        result["reason"] = "calibration-unresolved"
        result["detail"] = calibration_refusal()
        return result
    if posture == "Cash" and any(p.get("action") == "BUY" for p in proposals
                                 if isinstance(p, dict)):
        result["reason"] = "posture-conflict"
        result["detail"] = "posture Cash cannot carry BUY proposals"
        return result
    if limits is not None:
        lerr = limits_schema_error(limits)
        if lerr:
            result["reason"] = lerr[0]
            result["detail"] = lerr[1]
            return result
    cand_by_id = {c["id"]: c for c in pack.get("candidates") or []}
    cand_by_sym = {c["symbol"]: c for c in pack.get("candidates") or []}
    idx = pack.get("evidence_index") or {}
    mr = report.get("market_read")
    if mr is None:
        result["market_read"] = {"status": "missing", "reason": "market read not supplied"}
    elif not isinstance(mr, dict) or set(mr) - {"text", "cites"}:
        result["market_read"] = {"status": "withheld", "reason": "schema"}
    else:
        cites = mr.get("cites")
        bad = []
        if cites is not None:
            if not isinstance(cites, list) or len(cites) > MAX_CITES:
                bad.append("cites-limit")
            else:
                bad = ["unknown-citation:" + c for c in cites if c not in idx]
        result["market_read"] = ({"status": "withheld", "reasons": sorted(set(bad))}
                                 if bad else {"status": "ok"})
    for i, prop in enumerate(proposals):
        reasons = []
        if not isinstance(prop, dict):
            reasons.append("schema")
            result["withheld_proposals"].append({"ref": "proposal-%d" % (i + 1),
                                                 "reasons": reasons})
            continue
        for k in prop:
            if k not in PROPOSAL_KEYS:
                reasons.append("schema:unknown-key:" + str(k))
        sym = prop.get("symbol")
        cid = prop.get("candidate_id")
        cand = cand_by_id.get(cid) if cid else cand_by_sym.get(sym)
        if cand is None:
            reasons.append("unknown-candidate")
            result["withheld_proposals"].append(_withhold(prop, reasons))
            continue
        if sym is not None and cand["symbol"] != sym:
            reasons.append("candidate-symbol-mismatch")
        action = prop.get("action")
        if action in ("SELL", "SHORT"):
            reasons.append("shorts-not-authorized")
        elif action not in ACTIONS:
            reasons.append("bad-action")
        pconf = prop.get("confidence")
        if pconf is not None and pconf != CONFIDENCE_TOKEN:
            reasons.append("calibration-unresolved")
        plan = cand["engine_plan"]
        if action == "BUY":
            if plan["withheld"]:
                reasons.append("withheld-plan-cannot-buy")
            elif plan["status"] == "no-plan":
                reasons.append("no-engine-plan")
            else:
                estyle = prop.get("entry_style")
                if estyle != plan.get("entry_style"):
                    reasons.append("entry-style-mismatch")
                for field, engine_val in (("entry", plan.get("entry")),
                                          ("stop", plan.get("stop")),
                                          ("target", plan.get("target"))):
                    v = prop.get(field)
                    if not _is_num(v):
                        reasons.append("missing-level:" + field)
                    elif engine_val is None or abs(v - engine_val) > 1e-9:
                        reasons.append("modified-level:" + field)
        elif action == "WATCH" and plan["withheld"]:
            carrier = prop.get("invalidation") if isinstance(prop.get("invalidation"), str) else ""
            carrier2 = prop.get("conflict") if isinstance(prop.get("conflict"), str) else ""
            if not (carrier.strip() or carrier2.strip()):
                reasons.append("withheld-reason-missing")
            for field, engine_val in (("entry", plan.get("entry")),
                                      ("stop", plan.get("stop")),
                                      ("target", plan.get("target"))):
                v = prop.get(field)
                if v is not None:
                    if not _is_num(v) or engine_val is None or abs(v - engine_val) > 1e-9:
                        reasons.append("modified-level:" + field)
        else:
            for field, engine_val in (("entry", plan.get("entry")),
                                      ("stop", plan.get("stop")),
                                      ("target", plan.get("target"))):
                v = prop.get(field)
                if v is not None:
                    if not _is_num(v) or engine_val is None or abs(v - engine_val) > 1e-9:
                        reasons.append("modified-level:" + field)
        mult = prop.get("size_multiplier")
        shares = prop.get("shares")
        risk_inr = prop.get("risk_inr")
        has_size = mult is not None or shares is not None or risk_inr is not None
        if has_size and limits is None:
            reasons.append("missing-risk")
        elif has_size:
            if mult is not None and (not _is_num(mult) or mult < 0 or mult > 1):
                reasons.append("oversize")
            sz = engine_sizing(cand, limits)
            if sz["status"] != "ok":
                reasons.append("missing-engine-size:" + sz["reason"])
            else:
                engine_shares = sz["shares"]
                if shares is not None:
                    if not isinstance(shares, int) or isinstance(shares, bool) \
                            or shares < 0 or shares > engine_shares:
                        reasons.append("oversize")
                    elif mult is not None and shares != math.floor(engine_shares * mult):
                        reasons.append("size-mismatch")
                if risk_inr is not None and shares is not None and _is_num(risk_inr):
                    expected = round(shares * (sz["inputs"]["entry"]
                                               - sz["inputs"]["stop"]), 4)
                    if abs(risk_inr - expected) > 1e-6:
                        reasons.append("risk-mismatch")
                if _is_num(risk_inr):
                    per_trade_cap = limits["capital"] * limits["risk_pct"] / 100.0
                    if risk_inr > per_trade_cap + 1e-9:
                        reasons.append("per-trade-risk-exceeded")
        thesis = prop.get("thesis")
        if thesis is not None:
            if not isinstance(thesis, list) or len(thesis) > MAX_THESIS:
                reasons.append("thesis-limit")
            else:
                for j, th in enumerate(thesis):
                    if not isinstance(th, dict) or set(th) - set(THESIS_KEYS):
                        reasons.append("thesis-schema:%d" % (j + 1))
                        continue
                    cites = th.get("cites")
                    if cites is not None:
                        if not isinstance(cites, list) or len(cites) > MAX_CITES:
                            reasons.append("thesis-cites-limit:%d" % (j + 1))
                        else:
                            bad = [c for c in cites if c not in idx]
                            if bad:
                                reasons.append("unknown-citation:%d:%s" % (j + 1, bad[0]))
        for k in ("invalidation", "conflict"):
            v = prop.get(k)
            if v is not None and (not isinstance(v, str) or len(v) > 480):
                reasons.append("schema:" + k)
        if reasons:
            result["withheld_proposals"].append(_withhold(prop, sorted(set(reasons))))
        else:
            result["validated_proposals"].append({
                "ref": cand["symbol"], "candidate_id": cand["id"], "action": action,
                "shares": shares, "risk_inr": risk_inr,
            })
    result["counts"]["validated"] = len(result["validated_proposals"])
    result["counts"]["withheld"] = len(result["withheld_proposals"])
    # risk budget / heat / trade-count rules (only with authorized limits)
    budget = report.get("risk_budget")
    if limits is None:
        if budget is not None and isinstance(budget, dict) \
                and any(_is_num(budget.get(k)) for k in
                        ("total_new_risk_inr", "total_new_risk_pct", "heat_after_inr")):
            result["risk_budget"] = {"status": "withheld", "reason": "missing-risk",
                                     "detail": ("authorized limits required; no fallback "
                                                "account values")}
        else:
            result["risk_budget"] = {"status": "withheld", "reason": "missing-risk",
                                     "detail": ("authorized limits required; no fallback "
                                                "account values")}
    else:
        buys = [p for p in result["validated_proposals"] if p["action"] == "BUY"]
        total_risk = sum(p["risk_inr"] or 0.0 for p in buys)
        n_trades = len(buys)
        daily_cap = limits["capital"] * limits["daily_new_risk_pct"] / 100.0
        heat_cap = limits["capital"] * limits["heat_cap_pct"] / 100.0
        heat_after = limits["open_heat_inr"] + total_risk
        budget_status = {"status": "ok", "total_new_risk_inr": round(total_risk, 4),
                         "max_new_trades": limits["max_new_trades"],
                         "n_new_trades": n_trades, "heat_after_inr": round(heat_after, 4),
                         "daily_new_risk_cap_inr": round(daily_cap, 4),
                         "heat_cap_inr": round(heat_cap, 4)}
        if total_risk > daily_cap + 1e-9:
            budget_status = {"status": "withheld", "reason": "budget-exceeded",
                             "detail": "total new risk exceeds the day's budget"}
        elif heat_after > heat_cap + 1e-9:
            budget_status = {"status": "withheld", "reason": "heat-exceeded",
                             "detail": "open heat after proposals exceeds the heat cap"}
        elif n_trades > limits["max_new_trades"]:
            budget_status = {"status": "withheld", "reason": "max-trades-exceeded",
                             "detail": "more BUY proposals than the max new trades"}
        result["risk_budget"] = budget_status
    # correlation warning: more than two validated BUY proposals in one theme
    theme_of = {}
    for c in pack.get("candidates") or []:
        theme_of[c["id"]] = c.get("sub_industry") or c.get("industry") or c.get("sector")
    buys_ids = [p["candidate_id"] for p in result["validated_proposals"]
                if p["action"] == "BUY"]
    counts = {}
    for cid in buys_ids:
        counts[theme_of.get(cid)] = counts.get(theme_of.get(cid), 0) + 1
    for theme, n in sorted(counts.items()):
        if n > 2:
            result["warnings"].append({
                "code": "correlation-warning", "theme": theme, "count": n,
                "detail": "more than two proposals share one theme (same-theme <= 2)",
            })
    # positions: existing-policy review only; no mutation, no shorts
    pos = report.get("positions")
    if pos is not None:
        if not isinstance(pos, list):
            result["positions"] = {"status": "withheld", "reason": "schema"}
        else:
            bad = []
            for p in pos:
                if not isinstance(p, dict):
                    bad.append("schema")
                    continue
                if any(k in p for k in ("stop", "size", "shares", "add", "multiplier")):
                    bad.append("position-mutation-refused:" + str(p.get("symbol")))
                if set(p) - set(POSITION_KEYS):
                    bad.append("schema:" + str(p.get("symbol")))
                if p.get("verdict") not in POSITIONS:
                    bad.append("bad-verdict:" + str(p.get("symbol")))
                sym = p.get("symbol")
                cid = p.get("candidate_id")
                if (cid and cid not in cand_by_id) or (not cid and sym not in cand_by_sym):
                    if sym is not None or cid is not None:
                        bad.append("unknown-position:" + str(sym or cid))
            result["positions"] = ({"status": "withheld", "reasons": sorted(set(bad))}
                                   if bad else {"status": "ok", "n": len(pos)})
    # watch triggers: levels must equal engine levels; no automatic arming
    trig = report.get("watch_triggers")
    if trig is not None:
        if not isinstance(trig, list):
            result["watch_triggers"] = {"status": "withheld", "reason": "schema"}
        else:
            bad = []
            for t in trig:
                if not isinstance(t, dict) or set(t) - set(TRIGGER_KEYS):
                    bad.append("schema")
                    continue
                cid = t.get("candidate_id")
                cand = cand_by_id.get(cid)
                if cand is None:
                    bad.append("unknown-candidate:" + str(cid))
                    continue
                plan = cand["engine_plan"]
                lvl = t.get("level")
                allowed = [plan.get("pivot"), plan.get("stop"), plan.get("target")]
                if not _is_num(lvl) or lvl not in allowed:
                    bad.append("modified-level:" + str(cand["symbol"]))
                if t.get("direction") not in DIRECTIONS:
                    bad.append("bad-direction:" + str(cand["symbol"]))
                cites = t.get("cites")
                if cites is not None:
                    if not isinstance(cites, list):
                        bad.append("cites-schema")
                    else:
                        unk = [c for c in cites if c not in idx]
                        if unk:
                            bad.append("unknown-citation:" + unk[0])
            result["watch_triggers"] = ({"status": "withheld", "reasons": sorted(set(bad))}
                                        if bad else {"status": "ok", "n": len(trig)})
    if result["counts"]["validated"] > 0:
        result["status"] = "valid"
    elif result["counts"]["proposals"] == 0:
        result["status"] = "valid"
        result["detail"] = ("no proposals; a Cash-style 'do nothing' report is a valid "
                            "posture")
    else:
        result["status"] = "withheld"
        result["detail"] = "no proposal validated; withheld numbers are never echoed"
    return result


# ---------------------------------------------------------------------------
# Model-call boundary + privacy serialization (S-66 reuse)
# ---------------------------------------------------------------------------

def model_call_refusal(role="analyst", record=None):
    """The model-call decision for this node: always the S-66 gate's own answer.

    With the recorded default record the gate refuses with reason 'off' - this
    node makes no model call, admits no provider and spends nothing.
    """
    rec = record if record is not None else S66.default_record()
    return S66.request_call(rec, role)


def serialize_pack_for_model(record, pack, include_risk_class=True):
    """Serialize the pack through the S-66 privacy gate (redaction reuse).

    Public facts pass when the mode is not off; the risk-state aggregate is the
    capital_risk_aggregates class; a positions detail entry (when present) is the
    positions_tradebook class; credentials are never serialized by the gate.
    """
    entries = [
        {"key": "analyst_pack", "class": S66.CLASS_PUBLIC, "value": {
            "schema": pack.get("schema"), "session": pack.get("session"),
            "pack_hash": pack.get("pack_hash"),
            "regime": pack.get("regime"), "themes": pack.get("themes"),
            "candidates": pack.get("candidates"), "lab_status": pack.get("lab_status"),
            "boundaries": pack.get("boundaries"),
        }},
    ]
    if include_risk_class:
        entries.append({"key": "risk_state", "class": S66.CLASS_CAPITAL,
                        "value": pack.get("risk_state")})
    pos_detail = (pack.get("risk_state") or {}).get("position_detail")
    entries.append({"key": "position_detail", "class": S66.CLASS_POSITIONS,
                    "value": pos_detail})
    return S66.serialize_for_model(record, entries, role="analyst")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _fixture_pack():
    """A small LABELED test fixture pack (never product data)."""
    rows = [
        {"s": "FIXA", "px": 100.0, "c": 2.0, "rs63Pctile": 90.0, "rvol20": 2.0,
         "hist": 100, "setups": ["BASE_ON_BASE"], "planPivot": 100.0,
         "planStop": 92.0, "planTarget": 118.0, "planFamily": "BASE_ON_BASE",
         "entryStyle": "E3", "entryPriceE2": 100.0, "adr20": 4.0, "atrp20": 4.0,
         "adtvCr": 5.0, "clRange": 0.7, "isT2T": False, "series": "EQ",
         "circuit": "NONE", "circuitBand": "20%", "hazards": [],
         "setupAge": 2, "listedSessions": 200, "stage": "forming",
         "sector": "Test Sector", "ind": "Test Ind", "sub": "Test Sub"},
        {"s": "FIXB", "px": 50.0, "c": -1.0, "rs63Pctile": 80.0, "rvol20": 1.0,
         "hist": 100, "setups": ["UNVERIFIED"], "planPivot": None,
         "planStop": None, "planTarget": None, "entryStyle": None,
         "adtvCr": 2.0, "clRange": 0.7, "isT2T": True, "series": "BE",
         "circuit": "COLLAR_2PCT", "circuitBand": "2%",
         "hazards": ["T2T", "CIRCUIT_2PCT"], "sector": "Test Sector",
         "ind": "Test Ind", "sub": "Test Sub"},
    ]
    candles = {
        "FIXA": {"bars": [[99.0, 101.0, 98.5, 100.0, 12345, "2026-10-01"]], "index": [0, 1]},
        "FIXB": {"bars": [[50.0, 51.0, 49.5, 50.0, 2345, "2026-10-01"]], "index": [1, 1]},
    }
    payload = {
        "session": "2026-10-01",
        "regime": {"regime": "CHOP", "substate": "CHOP_TREND", "medianReturn": 0.1},
        "themes": [{"name": "Test Theme", "grain": "sub_industry", "sector": "Test Sector",
                    "groupRs": 1.0, "medianRel63d": 0.5, "breadth": 50.0,
                    "themeRvol": 1.0, "score": 1.0}],
        "rows": rows, "lab": {"buildStatus": "research display only"},
        "journal": {"open": [], "closed": []}, "mbiDays": [],
        "breadth": {"dates": [], "series": {}, "xp": {}},
    }
    return build_pack(payload, candles, "2026-10-01", "2026-10-05",
                      artifact="fixture (test/replay)", buffer_sha="fixture-buffer",
                      limits=None)


def _demo() -> int:
    """Labeled demonstration: refusals, a valid report, adversarial cases. No network."""
    pack = _fixture_pack()
    pv = validate_pack(pack)
    print("pack:", pv["status"], "hash", pack["pack_hash"][:16])
    dec = model_call_refusal()
    print("model call:", dec["status"], "reason:", dec["reason"])
    ser = serialize_pack_for_model(S66.default_record(), pack)
    print("serialize (off):", ser["status"], "reason:", ser["reason"])
    stub = json.loads(json.dumps(S66.default_record()))
    stub["mode"] = "stub"
    ser2 = serialize_pack_for_model(stub, pack)
    print("serialize (stub):", ser2["status"],
          "redacted:", [r["key"] for r in ser2["redacted"]])
    limits = {"schema": SCHEMA_LIMITS, "label": "AUTHORIZED LIMITS (demo fixture)",
              "capital": 150000.0, "risk_pct": 2.0, "max_exposure_pct": 25.0,
              "max_new_trades": 3, "daily_new_risk_pct": 6.0, "heat_cap_pct": 10.0,
              "open_heat_inr": 0.0, "source": "demo fixture", "date": "2026-10-05"}
    report = {
        "schema": SCHEMA_REPORT, "pack_hash": pack["pack_hash"],
        "generated_date": "2026-10-05", "posture": "Selective",
        "market_read": {"text": "Chop regime; one clean plan.", "cites": ["RG"]},
        "proposals": [
            {"symbol": "FIXA", "candidate_id": "C1", "action": "BUY",
             "entry_style": "E3", "entry": 100.0, "stop": 92.0, "target": 118.0,
             "size_multiplier": 0.5, "shares": None, "risk_inr": None,
             "thesis": [{"text": "Base setup.", "cites": ["C1"]}],
             "invalidation": "below stop", "conflict": None,
             "confidence": CONFIDENCE_TOKEN},
        ],
        "positions": [], "risk_budget": None, "watch_triggers": [],
        "confidence": CONFIDENCE_TOKEN,
    }
    rv = validate_report(report, pack, limits=limits)
    print("report (no size numbers):", rv["status"], "validated:",
          rv["counts"]["validated"])
    r2 = json.loads(json.dumps(report))
    r2["proposals"][0]["entry"] = 99.0
    rv2 = validate_report(r2, pack, limits=limits)
    print("modified level:", rv2["withheld_proposals"][0]["reasons"])
    r3 = json.loads(json.dumps(report))
    r3["proposals"].append({"symbol": "FIXB", "candidate_id": "C2", "action": "BUY",
                            "entry_style": None, "entry": None, "stop": None,
                            "target": None, "thesis": [], "confidence": CONFIDENCE_TOKEN})
    rv3 = validate_report(r3, pack, limits=limits)
    print("withheld plan BUY:", rv3["withheld_proposals"][0]["reasons"])
    print("demo OK")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="S-69 Analyst pack + safety contract (no model, no network)")
    ap.add_argument("--demo", action="store_true", help="run the labeled demonstration")
    ap.add_argument("--contract", action="store_true", help="print the frozen safety contract")
    args = ap.parse_args(argv)
    if args.contract:
        print(json.dumps(safety_contract(), indent=1, ensure_ascii=True))
        return 0
    if args.demo:
        return _demo()
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
