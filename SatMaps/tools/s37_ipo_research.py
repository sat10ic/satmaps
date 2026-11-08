#!/usr/bin/env python3
"""S-37 - G6 predeclared IPO research register + corrected-engine validation.

Lane: engine only. No product build, no promotion, no spec_loop --record.
Reads (never writes) the frozen inputs:
  history/panel_16y.parquet, history/regime_16y.parquet
  design/data/ipo_identity.json           (S-36/S-49 identity register, 199 rows)
  design/data/ipo_manual_units.json       (S-48, 253 units, sha256 frozen)
  design/data/ipo_manual_coverage_manifest.json (S-48)
  design/data/S20_CORP_ACTION_QUARANTINE_2026-10-04.json (S-20 E5 quarantine log)
  tools/trade_sim.py                      (ROUND_TRIP_COST + SLIPPAGE_PER_SIDE)
  config/gates.json                       (read-only; NOT modified)

ORDER IS BINDING.  `--phase register` writes design/data/S37_RESEARCH_REGISTER_
2026-10-04.json (params, hypotheses, definitions, control construction, matching,
exclusions, manual-derived definitions/exceptions) and seals it BEFORE any outcome
is computed.  `--phase evaluate` refuses to run unless the register exists and its
seal verifies, and it records the register file sha256.  `--phase verify`
re-verifies the seal after Phase 2.

Nothing here is a validated-edge claim. Every parameter is either traced to a
frozen receipt/decision or declared as a frozen research choice of THIS node.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import sys
from collections import defaultdict

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

PANEL = os.path.join(ROOT, "history", "panel_16y.parquet")
REGIME = os.path.join(ROOT, "history", "regime_16y.parquet")
IDENTITY = os.path.join(ROOT, "design", "data", "ipo_identity.json")
MANUAL_UNITS = os.path.join(ROOT, "design", "data", "ipo_manual_units.json")
MANUAL_MANIFEST = os.path.join(ROOT, "design", "data", "ipo_manual_coverage_manifest.json")
QUARANTINE = os.path.join(ROOT, "design", "data", "S20_CORP_ACTION_QUARANTINE_2026-10-04.json")
REGISTER = os.path.join(ROOT, "design", "data", "S37_RESEARCH_REGISTER_2026-10-04.json")
RESULTS = os.path.join(ROOT, "design", "data", "S37_IPO_RESEARCH_RESULTS_2026-10-04.json")
COHORT_JSON = os.path.join(ROOT, "design", "data", "S37_IPO_COHORT_2026-10-04.json")
CONSOLE = os.path.join(ROOT, "tmp", "S37_ipo_console.txt")

ATTRIBUTION = "attr-satmaps-s37-ipo-research-20261004-sub01"
GENERATED = "2026-10-04"

# ─────────────────────────── traced constants (never invented here) ──────────
# tools/trade_sim.py:59  SLIPPAGE_PER_SIDE  (Rs cr ADTV bucket -> per-side slippage)
SLIPPAGE_PER_SIDE = {0.5: 0.0050, 2: 0.0030, 5: 0.0015, 10: 0.0005, 50: 0.0002}
# tools/trade_sim.py:58  ROUND_TRIP_COST = 0.0035
ROUND_TRIP_COST = 0.0035
# S-18 receipt: net_r_floored applies the 0.10-ADR risk floor
RISK_FLOOR_ATR_MULT = 0.10
# S-19 receipt: 2,000 bootstrap draws, seed 42, 90% two-sided month-block CI,
# p floored at 1/2000, BH q=0.10
N_BOOTSTRAP = 2000
SEED = 42
SCAN_SEEDS = (7, 42, 20260926)
CONF = 0.90
Q_LEVEL = 0.10
# S-23 receipt: era boundary (frozen split from S-21/audit sec.7)
VAL_START = "2020-01-01"
SUB1 = ("2020-01-01", "2022-12-31")
SUB2 = ("2023-01-01", "9999-12-31")
# S-20 E6: locked-bar roll bound (sessions)
ROLL_BOUND = 70

# ─────────────────────────── frozen parameters of THIS node ───────────────────
# Every entry is a declared research choice of S-37 (or traced, with the trace in
# `trace`).  Nothing is borrowed from a product threshold; no target/R multiple is
# invented; the plan maths is not touched.
PARAMS = {
    "grid_base_window_sessions": [10, 15, 20, 25],
    "grid_depth_band_pct": {"conventional_20_30": [20.0, 30.0],
                            "wide_10_30": [10.0, 30.0],
                            "broad_5_40": [5.0, 40.0],
                            "extreme_20_50": [20.0, 50.0]},
    "primary_band_arm": "conventional_20_30",
    "breakout_rule": "close_strictly_above_trailing_base_high",
    "base_depth_formula": "100*(max_high-min_low)/max_high over the trailing window",
    "breakout_window_priority": "smallest qualifying window length (L ascending)",
    "ipo_age_bands_sessions": {"fresh": [1, 15], "later_16_25": [16, 25], "extended_26_60": [26, 60]},
    "fresh_boundary_trace": "build_theme_matrix.py IPO_RADAR_RULES['windowSessions']=15 "
                            "(age 0-15 post-listing sessions); S-50 receipt: fresh/later "
                            "boundary at 15/16 sessions",
    "five_week_rule_trace": "S1-SEC-06 / S2-RULE-SETUP-02: a consolidation beginning within "
                            "the first five weeks (25 sessions) of listing is a conventional IPO base",
    "control_min_listed_sessions": 250,
    "control_min_listed_sessions_trace": "declared control rule: a non-IPO arm is a panel symbol "
                                          "with >= 250 listed sessions at the signal, so no IPO-age "
                                          "confound (panel column listed_sessions)",
    "eligibility_adtv_cr": None,
    "eligibility_adtv_note": "no hard liquidity refusal is applied to either arm: refusing the "
                             "0.5-2 Cr bucket would delete most of the admitted IPO cohort. "
                             "Slippage is charged per the trade_sim bucket for the bucket each "
                             "event actually sits in; names below 0.5 Cr are charged the 0.5 Cr "
                             "floor rate exactly as tools/trade_sim.slippage_per_side does.",
    "atr_bands_pct": {"v_lt_1": [0.0, 1.0], "v_1_2": [1.0, 2.0], "v_2_3": [2.0, 3.0],
                      "v_3_5": [3.0, 5.0], "v_ge_5": [5.0, 1e9]},
    "match_keys": ["era_subera", "regime", "adtv_bucket", "atr_band", "window_L", "depth_bucket",
                   "band_arm"],
    "match_distance": ["abs_adtv20_inr_delta", "abs_atr20_pct_delta"],
    "match_without_replacement": True,
    "purge_sessions": 10,
    "purge_rule": "one event per symbol per band_arm: a new breakout within 10 sessions of a "
                  "kept event is purged (overlapping-event purge, S-18/S-23 discipline)",
    "fill_rule": "next session open after the breakout session (S-19 E4 / E2b admissible fill)",
    "no_fill_rule": "next open at or below the raw stop -> not filled, counted as a tradability "
                    "refusal, never scored as zero (S-19 E4)",
    "stop_rule": "raw stop = min low of the selected base window (mechanical; no discretionary "
                 "tightening, S4-CON-02/S4-CON-12 keep refinement discretionary)",
    "risk_floor": "risk = max(fill_open - raw_stop, 0.10*atr20) (S-18 net_r_floored 0.10-ADR floor)",
    "horizons_sessions": [5, 10, 20, 40],
    "horizon_primary": 20,
    "cost_arms": {"1x_declared": {"round_trip": ROUND_TRIP_COST, "slip_sides": 2},
                  "2x_declared": {"round_trip": 2 * ROUND_TRIP_COST, "slip_sides": 4}},
    "cost_arm_primary": "1x_declared",
    "cost_arm_validation": "2x_declared",
    "circuit_rule": "S-20 E6 - a locked bar (h==l) at or below the executed stop is NOT filled; "
                    "the exit rolls to the first subsequent tradable open (bound 70 sessions, "
                    "else unresolved). S-20 E6 gap rule: an open at/below the stop fills at the open.",
    "series_rule": "panel series BZ excluded from both arms (S-20 E6); BE kept (S-20 E6)",
    "gate_a_rule": "-RE symbols excluded (tools/trade_sim.load_panel, DEC-009), applied identically "
                   "to both arms",
    "corporate_action_rule": "S-20 E5 quarantine branch: any event whose breakout session falls in "
                             "a +/-60-session window of a detected suspect action (open/prev_close-1 "
                             "<= -0.30) is excluded and counted, never silently unadjusted",
    "pit_identity_rule": "listing identity is read from the S-36/S-49 identity register; a cohort "
                         "symbol whose panel series does not contain its listing session (or 3 "
                         "sessions after it) is a MISSING identity, counted, never substituted",
    "censoring_rule": "an event without H sessions after the fill session is CENSORED at H: excluded "
                      "from the H statistic and counted; never a zero return and never a loss",
    "multiplicity": "BH q=0.10 across the declared family (band_arm x window_L x age_band x horizon "
                    "cells, development partition only), two p routes as in S-19/S-23/S-24 "
                    "(month-block bootstrap, normal approximation on block SE)",
    "holdout_rule": "chronological: IPO events sorted by breakout session, first 75% = DEVELOPMENT, "
                    "last 25% = HOLDOUT. Matching is done inside each partition; the HOLDOUT is "
                    "scored exactly once with no re-selection and no parameter change",
    "maturity_rule": "mature coverage is reported per horizon as scored / eligible-filled",
    "era_note": "every admitted IPO listing_day lies in 2025-09-29..2026-09-21, so the frozen "
                "sub-era 2020-2022 has ZERO cohort events; era stability cannot be shown and no "
                "claim is made (recorded, not smoothed)",
    "eight_week_hold": "the manual's historical eight-week HOLD (S2-RULE-TM-03) is NOT applied: it "
                       "is conditional on an undefined manual pivot and is kept distinct from the "
                       "S-43 eight-week PIVOT (DEC-072/073 keep S-43 'Definition needed' / "
                       "'Not tested'). Recorded as Not tested.",
    "no_promotion": "no gate, ranking, plan level, sizing, signal or product surface is written; "
                    "config/gates.json is read-only",
}

# Manual-derived definitions / exceptions carried from S48-S52 (S1-S5 + NOL units).
MANUAL_DEFS = [
    {"uid": "S1-SEC-06", "layer": "S1", "use": "band", "statement": "A consolidation that begins "
     "within the first five weeks of listing qualifies as an IPO base in the conventional "
     "framework; a stock can form multiple IPO bases (IPO-base family).",
     "how_used": "age_bands_sessions.later_16_25 ends at the five-week (25-session) boundary; "
                 "multi-base formation is what the 10-session purge covers.",
     "not_used": "the source's own depth/duration preferences are treated as SOURCE STATEMENTS "
                 "shown as a frozen grid, never as an admitted filter."},
    {"uid": "S2-RULE-SETUP-02", "layer": "S2", "use": "band", "statement": "Prefer the left-side "
     "high to form within the first five weeks of trading.",
     "how_used": "age band boundary 25 sessions (see S1-SEC-06).", "not_used": "'prefer' is a "
     "discretionary preference, not an admission rule."},
    {"uid": "S2-RULE-SETUP-03", "layer": "S2", "use": "grid_band", "statement": "Preferred depth in "
     "the original rule set is about 20%-30%.", "how_used": "primary depth band arm "
     "conventional_20_30; three wider arms declared for sensitivity.", "not_used": "no depth value "
     "is promoted to a threshold; the study is conditional on the band and says so."},
    {"uid": "S2-RULE-SETUP-04", "layer": "S2", "use": "grid_band", "statement": "Preferred duration "
     "is about 2-5 weeks, with exceptions when supportive action appears.",
     "how_used": "window grid 10/15/20/25 sessions (2-5 weeks ~ 10-25 sessions).",
     "not_used": "the 'exceptions when supportive action appears' clause is discretionary: Not tested."},
    {"uid": "S2-RULE-TM-01", "layer": "S2", "use": "event_definition", "statement": "Standard entry "
     "is the breakout of the left-side high into new-high ground.",
     "how_used": "event = a session whose CLOSE is strictly above the trailing base high, with the "
     "fill at the NEXT session open (S-19 E2b admissibility).",
     "not_used": "no intraday trigger is used: S-51 admits no 15-minute candles (Data needed)."},
    {"uid": "S1-SEC-08", "layer": "S1", "use": "age_context", "statement": "A J-Curve is described "
     "as a rare, very early formation occurring roughly 3-7 days after listing.",
     "how_used": "falls inside the fresh (1-15 sessions) band; counted separately in the "
     "manual-derived context, not as a separate claim.",
     "not_used": "no J-curve detector is admitted (S-50 states the five broad types stay Not "
     "evaluated as name assignments)."},
    {"uid": "S1-SEC-09", "layer": "S1", "use": "age_context", "statement": "IPO Flags can develop "
     "during the first 5-7 days after listing and then form a flag for another 5-7 days.",
     "how_used": "inside the fresh band (context only).", "not_used": "no flag detector; the "
     "flag/advance state stays Not evaluated."},
    {"uid": "S1-SEC-12", "layer": "S1", "use": "hypothesis_context", "statement": "A significantly "
     "deep base that approaches the left-side high too quickly is described as having a high "
     "failure rate (BLSE, UNIECOM, TRACXN examples).",
     "how_used": "the failure-rate statistic (stop-out share of filled events) is reported per "
     "depth band, and the deep/extended arms are declared in the family.",
     "not_used": "'high failure rate' is a source statement, not a numeric threshold."},
    {"uid": "S1-SEC-13", "layer": "S1", "use": "grid_band", "statement": "Bases deeper than roughly "
     "40% encounter substantial overhead supply; a better-developed bottom structure is required.",
     "how_used": "depth_bucket very_deep = [40,50] and the extreme_20_50 arm.",
     "not_used": "'required bottom structure' has no admitted detector: Not tested."},
    {"uid": "S2-RULE-TM-03", "layer": "S2", "use": "recorded_not_used", "statement": "The historical "
     "study applies an eight-week hold when the stock sustains above the pivot for about three "
     "weeks after breakout, unless the initial stop is hit.",
     "how_used": "NOT applied. Horizons are the frozen session grid 5/10/20/40.",
     "not_used": "conditional on an undefined manual pivot; kept DISTINCT from the S-43 eight-week "
     "PIVOT (DEC-072/073: S-43 Definition needed / Not tested)."},
    {"uid": "S4-CON-11", "layer": "S4", "use": "recorded_not_used", "statement": "A 6%-8% stop "
     "requires roughly a 20% move to reach about 3R; partial profit at 3R with the rest exiting at "
     "breakeven can reduce the realized result to about 1R.",
     "how_used": "NOT used. No target, no R multiple and no partial exit is modelled.",
     "not_used": "inventing a 2R or any target here is forbidden by the node acceptance; the "
     "statistic is net R of the price path after costs."},
    {"uid": "S2-RULE-SETUP-01", "layer": "S2", "use": "conflict_not_used", "statement": "Prefer clear "
     "demand for the IPO; the original rule prefers a premium listing and a few days of buying "
     "after listing.",
     "how_used": "NOT used as a filter.",
     "not_used": "S2-EVO-01 records the source's own conflict: the PSP case softens the "
     "premium-listing rule; subscription data is not admitted by S-49."},
    {"uid": "S1-SEC-19", "layer": "S1", "use": "not_admitted", "statement": "Very large issue sizes "
     "and IPOs dominated by offer-for-sale face similar problems; the source avoids these.",
     "how_used": "NOT testable: issue size / OFS are not admitted data (S-49).",
     "not_used": "Not tested; recorded as a data gap."},
    {"uid": "NOL-STEP-01", "layer": "NOL", "use": "rule", "statement": "Missing facts stay UNKNOWN; "
     "no favorable default and no zero-substitution.",
     "how_used": "every missing identity, ATR, ADTV, regime or forward session is counted in the "
     "denominators instead of being defaulted.", "not_used": "n/a."},
]

NOT_TESTED = [
    {"item": "Premium-listing / demand preference (S2-RULE-SETUP-01, PSP conflict S2-EVO-01)",
     "why": "subscription/premium data not admitted (S-49) and the source itself softens the rule"},
    {"item": "J-curve / IPO-flag / shallow / deep / bottom-carving type assignment (S1-SEC-07..13)",
     "why": "S-50 keeps the five broad types Not evaluated as name assignments; no admitted detector"},
    {"item": "Cheat / tight-area / PDH-ORB entries (S1-SEC-14, S2-RULE-TM-02, S-51 alternatives)",
     "why": "discretionary/undefined and S-51 admits no intraday candles (Data needed)"},
    {"item": "Averaging up, scaling out, 50-EMA decisive exit (S2-RULE-TM-04/05/06)",
     "why": "trade-management discretionary; would change plan maths (forbidden here)"},
    {"item": "Historical eight-week hold (S2-RULE-TM-03)",
     "why": "conditional on an undefined pivot; distinct from the S-43 eight-week PIVOT"},
    {"item": "Any 2R/target/partial-exit accounting (S4-CON-11)",
     "why": "inventing an R multiple is forbidden; no admitted target exists"},
    {"item": "Issue size / OFS / float / institutional ownership (S1-SEC-02, S1-SEC-19)",
     "why": "not admitted data (S-49 checklist: subscription, result dates, market, theme, float, "
            "issue size, listing type all UNKNOWN for every name)"},
    {"item": "Regime stability / 2020-2022 sub-era evidence for this cohort",
     "why": "structurally empty: all admitted listings are 2025-09-29..2026-09-21"},
]

HYPOTHESES = [
    {"id": "H1", "statistic": "paired mean net_R difference (IPO event - its matched non-IPO control)",
     "arm": "1x_declared costs", "horizon": 20, "primary_band_arm": "conventional_20_30",
     "partition": "DEVELOPMENT", "declared": True,
     "rationale": "the node's central question: does an IPO base breakout behave differently from a "
                  "matched non-IPO base breakout on the corrected engine?"},
    {"id": "H2", "statistic": "IPO fresh (<=15 sessions) minus IPO later (16-60) mean net_R",
     "arm": "1x_declared", "horizon": 20, "primary_band_arm": "conventional_20_30",
     "partition": "DEVELOPMENT", "declared": True,
     "rationale": "fresh-versus-later is the register's second pre-declared question"},
    {"id": "H3", "statistic": "failure rate (stop-out share of filled events) IPO minus control",
     "arm": "n/a", "horizon": 20, "primary_band_arm": "conventional_20_30",
     "partition": "DEVELOPMENT", "declared": True,
     "rationale": "S1-SEC-12 time-compression failure claim"},
    {"id": "H4", "statistic": "H1 recomputed at 2x declared costs",
     "arm": "2x_declared", "horizon": 20, "primary_band_arm": "conventional_20_30",
     "partition": "DEVELOPMENT", "declared": True,
     "rationale": "S-19 2x validation arm; also reported for every family cell"},
    {"id": "H5", "statistic": "family cells: paired net_R difference by band_arm x L x age_band x horizon",
     "arm": "1x_declared + 2x_declared", "horizon": "all", "primary_band_arm": "see grid",
     "partition": "DEVELOPMENT (BH) then HOLDOUT (single pass)", "declared": True,
     "rationale": "the pre-declared family whose size m is reported for BH accounting"},
]


def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ─────────────────────────── PHASE 1: the register ────────────────────────────
def build_register() -> dict:
    manual = read_json(MANUAL_UNITS)
    manifest = read_json(MANUAL_MANIFEST)
    payload = {
        "schema_version": "s37-research-register-v1",
        "node": "S-37",
        "node_title": "G6 - predeclared IPO research register and corrected-engine validation",
        "attribution_id": ATTRIBUTION,
        "phase": "PHASE-1 PREDECLARATION (written and sealed BEFORE any outcome is computed)",
        "order_binding": "This file must exist with a verifying seal before --phase evaluate runs. "
                         "Evaluate records this file's sha256 and re-verifies the seal afterwards.",
        "generated": GENERATED,
        "created_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "claim_status": "RESEARCH REGISTER ONLY - no validated-edge claim, no promotion",
        "parameters": PARAMS,
        "definitions": {
            "IPO universe": "rows of design/data/ipo_identity.json (199 admitted IPO identities, "
                            "listing_day 2025-09-29..2026-09-21) that have a dated panel series; "
                            "independent IPO count = distinct symbols, event count = distinct "
                            "(symbol, band_arm, breakout session) events after the purge",
            "base breakout event": "a session whose close is strictly above the max high of a "
                                   "trailing base window of L sessions ending the previous session, "
                                   "with the window chosen as the smallest L whose depth falls in "
                                   "the declared band arm",
            "base depth": "100*(max_high - min_low)/max_high over the trailing window",
            "listing age": "1-based count of the symbol's OWN panel sessions up to and including "
                           "the breakout session; for the IPO arm the panel series must start at "
                           "the admitted listing session (PIT identity check, else MISSING)",
            "breakout-fill": "next session open (S-19 E4); no fill when that open is at/below the "
                             "raw stop",
            "net R": "(exit - fill)/risk - cost_frac*fill/risk with risk floored at 0.10*ATR20",
            "net %": "100*((exit/fill) - 1) - 100*cost_frac",
            "cost_frac": "round_trip + slip_sides*slippage_per_side(ADTV Cr bucket of the signal "
                         "session), exactly as tools/trade_sim.py:655 (1x) and the S-19 2x arm",
            "MAE/MFE": "min low / max high over the sessions from the fill session to the exit "
                       "session, in % of the fill and in R of the floored risk",
            "failure": "exit rule STOP, GAP_OPEN or ROLL_OPEN before the horizon close",
            "censored": "fewer than H sessions after the fill session; excluded from the H "
                        "statistic and counted, never zero",
            "control": "a panel symbol with >= 250 listed sessions at the signal and NOT an IPO "
                       "identity symbol, running the IDENTICAL detector, grid, purge, fill, stop, "
                       "cost and circuit/CA rules",
        },
        "control_construction": {
            "universe": "history/panel_16y.parquet rows with listed_sessions >= 250 on the "
                        "signal session, restricted to sessions on/after "
                        "params.control_window_start so controls are contemporaneous with the "
                        "whole IPO cohort",
            "identity_exclusion": "every symbol present in ipo_identity.json is removed from the "
                                  "control arm (no IPO can be its own control)",
            "detector_parity": "one detector, one parameter set, one purge, applied to both arms; "
                               "the IPO label enters ONLY the stratifier and the reported arm, "
                               "never the detector",
            "gate_a_and_series": "identical -RE and BZ exclusions in both arms",
        },
        "matching": {
            "keys": PARAMS["match_keys"],
            "distance": PARAMS["match_distance"],
            "without_replacement": True,
            "greedy_rule": "IPO events in chronological order; each takes the unused control in "
                           "its stratum minimizing (|ADTV20 delta|, |ATR20% delta|), earliest date "
                           "breaking ties; an unmatched IPO event is recorded as UNMATCHED and "
                           "excluded from the paired statistic, never dropped silently",
            "partition_rule": PARAMS["holdout_rule"],
            "balance_report": "per-arm ADTV/ATR/depth/age/regime medians are reported so residual "
                              "imbalance is visible instead of assumed away",
        },
        "exclusions_and_missingness": [
            "symbol absent from the panel (no dated series): counted, excluded",
            "listing session not in the panel series or later than 3 sessions after (PIT identity): "
            "counted as MISSING identity, excluded",
            "listed_sessions < 250 for a control candidate: counted, excluded",
            "non-finite close/open/ATR20/ADTV20 at the signal or fill session: counted, excluded",
            "series BZ: excluded from both arms (S-20 E6)",
            "symbol ending in -RE: excluded from both arms (DEC-009 gate A)",
            "no next session after the breakout: CENSORED (no fill), counted",
            "next open at/below raw stop: NOT FILLED (tradability refusal), counted",
            "breakout session inside an S-20 E5 +/-60-session quarantine window: excluded, counted",
            "an event inside the 10-session purge window of a kept event of the same symbol and band "
            "arm: purged, counted",
            "fewer than H sessions after the fill: CENSORED at H, counted, never zero/loss",
            "regime missing on the signal session: counted, excluded from stratified matching",
        ],
        "manual_derived_definitions_and_exceptions": MANUAL_DEFS,
        "not_tested": NOT_TESTED,
        "hypotheses": HYPOTHESES,
        "outcome_fields_required": ["independent_ipo_count", "event_count", "eligible_denominator",
                                    "exclusions", "missingness", "mature_coverage_per_horizon",
                                    "net_returns_after_costs_1x_and_2x", "failure_rate", "mae", "mfe",
                                    "horizon_specific_outcomes", "censoring_table", "bh_family_size",
                                    "development_holdout_split"],
        "engine_traces": {
            "cost": "tools/trade_sim.py:58-59 (ROUND_TRIP_COST 0.0035, SLIPPAGE_PER_SIDE buckets) and "
                    ":655 net_r formula",
            "risk_floor": "S-18 receipt net_r_floored (0.10-ADR floor)",
            "next_open_fill": "S-19 E4/E2b output design/data/E2B_NEXT_OPEN_2026-10-04.json",
            "circuit_and_roll": "S-20 E6 output design/data/S20_CIRCUIT_BZ_2026-10-04.json",
            "corporate_actions": "S-20 E5 output design/data/S20_CORP_ACTION_QUARANTINE_2026-10-04.json",
            "era_and_split": "S-21 freeze / S-19 era convention",
            "membership_caveat": "S-23/S-24: current membership is not point-in-time; this node uses "
                                 "NO industry membership, so no sector label is attached (recorded "
                                 "caveat retained for anything that reads the casebook)",
            "keep_rule": "S-21/S-22 Lab rule (ciLo>0 AND n>=250) is NOT applied as a promotion "
                         "test: this cohort cannot reach n>=250 events, so the rule is reported as "
                         "UNREACHABLE rather than passed or failed",
        },
        "frozen_inputs": {
            "history/panel_16y.parquet": sha256_file(PANEL),
            "history/regime_16y.parquet": sha256_file(REGIME),
            "design/data/ipo_identity.json": sha256_file(IDENTITY),
            "design/data/ipo_manual_units.json": sha256_file(MANUAL_UNITS),
            "design/data/ipo_manual_coverage_manifest.json": sha256_file(MANUAL_MANIFEST),
            "design/data/S20_CORP_ACTION_QUARANTINE_2026-10-04.json": sha256_file(QUARANTINE),
            "tools/trade_sim.py": sha256_file(os.path.join(ROOT, "tools", "trade_sim.py")),
            "config/gates.json": sha256_file(os.path.join(ROOT, "config", "gates.json")),
            "manual_units_declared_sha256": manual["meta"]["source_sha256"],
            "manual_units_unit_count": manual["meta"]["unit_count"],
            "manual_manifest_unit_count": manifest["meta"]["unit_count"],
        },
        "control_window_start": "2025-08-25",
        "control_window_start_reason": "earliest admitted listing is 2025-09-29; a 20-session "
                                        "lookback before it gives the longest control base window "
                                        "contemporaneous with every IPO breakout session",
    }
    payload["frozen_inputs"]["manual_units_sha256_matches_S48_receipt"] = (
        payload["frozen_inputs"]["design/data/ipo_manual_units.json"].upper()
        == "AA7ECA92B72C3F69298B42288159D7935129A4E29B541170F9A8254A1B54CE17")
    payload["frozen_inputs"]["manual_manifest_sha256_matches_S48_receipt"] = (
        payload["frozen_inputs"]["design/data/ipo_manual_coverage_manifest.json"].upper()
        == "D5B7B54EBAE2A94B334456548497B10DD8C0F558E7235F3EB777DA31056FB5F3")
    seal = sha256_bytes(canonical(payload))
    doc = {"payload": payload,
           "seal": {"algorithm": "sha256", "canonicalization": "json sort_keys, separators (,:), "
                            "ensure_ascii, over the payload object only",
                    "payload_sha256": seal, "sealed_utc": dt.datetime.now(dt.timezone.utc)
                    .strftime("%Y-%m-%dT%H:%M:%SZ")}}
    return doc


def register_seal_ok(path: str = REGISTER) -> tuple[bool, dict]:
    if not os.path.exists(path):
        return False, {"error": "register file missing"}
    doc = read_json(path)
    payload = doc["payload"]
    recomputed = sha256_bytes(canonical(payload))
    return recomputed == doc["seal"]["payload_sha256"], {
        "recomputed_payload_sha256": recomputed,
        "sealed_payload_sha256": doc["seal"]["payload_sha256"],
        "file_sha256": sha256_file(path),
    }


def phase_register(force: bool = False) -> int:
    if os.path.exists(REGISTER) and not force:
        ok, info = register_seal_ok()
        if ok:
            print("PHASE1 register already frozen; seal verified (no rewrite):")
            print("  file sha256     :", info["file_sha256"])
            print("  payload sha256  :", info["sealed_payload_sha256"])
            print("  created_utc     :", read_json(REGISTER)["payload"]["created_utc"])
            return 0
        print("PHASE1 register exists but its seal does NOT verify:", info)
        return 2
    doc = build_register()
    os.makedirs(os.path.dirname(REGISTER), exist_ok=True)
    with open(REGISTER, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, sort_keys=True)
    ok, info = register_seal_ok()
    print("PHASE1 register written and sealed BEFORE any outcome computation:")
    print("  path            :", REGISTER)
    print("  file sha256     :", info["file_sha256"])
    print("  payload sha256  :", info["sealed_payload_sha256"])
    print("  seal verifies   :", ok)
    print("  hypotheses      :", len(doc["payload"]["hypotheses"]),
          "| manual defs:", len(doc["payload"]["manual_derived_definitions_and_exceptions"]),
          "| not tested:", len(doc["payload"]["not_tested"]),
          "| exclusions:", len(doc["payload"]["exclusions_and_missingness"]))
    return 0 if ok else 2


# ─────────────────────────── data loading (read-only) ────────────────────────
def load_inputs():
    ident = read_json(IDENTITY)
    rows = ident["rows"]
    ipo_syms = {}
    for r in rows:
        s = str(r.get("symbol") or "").upper()
        if not s:
            continue
        ipo_syms[s] = r
    q = read_json(QUARANTINE)["quarantine"]["per_action_log"]
    quar = defaultdict(list)
    for a in q:
        quar[str(a["sym"]).upper()].append((a["window_start"], a["window_end"]))
    regime = {}
    rt = pq.read_table(REGIME, columns=["session", "regime"]).to_pandas()
    for s, g in zip(rt["session"].astype(str), rt["regime"]):
        regime[s] = g
    return ipo_syms, quar, regime


def load_panel_slice(ipo_syms, control_start: str):
    """Return per-symbol series dicts for the IPO cohort and the control arm."""
    cols = ["date", "sym", "series", "o", "h", "l", "c", "atr20", "adtv20_inr", "listed_sessions"]
    pf = pq.ParquetFile(PANEL)
    cohort_syms = sorted(ipo_syms)
    out = {"ipo": {}, "control": {}, "counters": {}}
    symset = set(cohort_syms)
    for batch in pf.iter_batches(batch_size=500_000, columns=cols):
        df = batch.to_pandas()
        df["sym"] = df["sym"].astype(str).str.upper()
        df = df[~df["sym"].str.endswith("-RE")]
        df["d"] = df["date"].astype(str).str.slice(0, 10)
        ipo_part = df[df["sym"].isin(symset)]
        if len(ipo_part):
            for sym, g in ipo_part.groupby("sym"):
                out["ipo"].setdefault(sym, []).append(g)
        ctrl = df[(df["listed_sessions"] >= PARAMS["control_min_listed_sessions"])
                  & (df["d"] >= control_start) & (~df["sym"].isin(symset))]
        if len(ctrl):
            for sym, g in ctrl.groupby("sym"):
                out["control"].setdefault(sym, []).append(g)
    out["counters"]["ipo_series_symbols"] = len(out["ipo"])
    out["counters"]["control_series_symbols"] = len(out["control"])

    def finalize(bucket):
        fin = {}
        for sym, parts in bucket.items():
            df = pd.concat(parts, ignore_index=True)
            df = df.drop_duplicates(subset=["d"]).sort_values("d")
            fin[sym] = {
                "d": df["d"].tolist(),
                "series": df["series"].fillna("EQ").tolist(),
                "o": df["o"].astype(float).tolist(),
                "h": df["h"].astype(float).tolist(),
                "l": df["l"].astype(float).tolist(),
                "c": df["c"].astype(float).tolist(),
                "atr": df["atr20"].astype(float).tolist(),
                "adtv": df["adtv20_inr"].astype(float).tolist(),
                "ls": df["listed_sessions"].astype(float).tolist(),
            }
        return fin

    return finalize(out["ipo"]), finalize(out["control"]), out["counters"]


def bucket_of(value: float, table: dict) -> str:
    for key in sorted(table, reverse=True):
        lo, hi = table[key]
        if lo <= value < hi:
            return key
    return sorted(table)[-1]


def adtv_bucket(cr: float) -> str:
    for lo in (50, 10, 5, 2, 0.5):
        if cr >= lo:
            return f"adtv_{lo}_plus" if lo == 0.5 else f"adtv_{lo}_{cr if False else ''}".rstrip("_")
    return "adtv_below_0.5"


def slippage_per_side(adtv_cr: float) -> float:
    for lo in (50, 10, 5, 2, 0.5):
        if adtv_cr >= lo:
            return SLIPPAGE_PER_SIDE[lo]
    return SLIPPAGE_PER_SIDE[0.5]


def era_of(dstr: str) -> str:
    if dstr < VAL_START:
        return "discovery"
    if SUB1[0] <= dstr <= SUB1[1]:
        return "val_2020_2022"
    return "val_2023_2026"


def depth_bucket(depth: float, arm: str) -> str:
    if arm == "conventional_20_30":
        lo, hi = PARAMS["grid_depth_band_pct"][arm]
        return "pref_20_30" if depth < hi else "over_30"
    if depth < 15:
        return "d_lt_15"
    if depth < 30:
        return "d_15_30"
    if depth < 40:
        return "d_30_40"
    return "d_ge_40"


def age_band(age: int) -> str:
    if 1 <= age <= 15:
        return "fresh"
    if 16 <= age <= 25:
        return "later_16_25"
    if 26 <= age <= 60:
        return "extended_26_60"
    return "out_of_bands"


def detect_events(sym: str, ser: dict, arm: str, identity: dict | None, quar: dict,
                  regime: dict, counters: dict) -> list:
    dates, o, h, l, c = ser["d"], ser["o"], ser["h"], ser["l"], ser["c"]
    atr, adtv, ls, series = ser["atr"], ser["adtv"], ser["ls"], ser["series"]
    n = len(dates)
    events = []
    maxL = max(PARAMS["grid_base_window_sessions"])
    if n < maxL + 2:
        counters["sym_series_too_short"] = counters.get("sym_series_too_short", 0) + 1
        return events
    ipo_listing_idx = None
    if identity is not None:
        ld = str(identity.get("listing_day") or "")
        pos = [i for i, d in enumerate(dates) if d >= ld]
        if not pos:
            counters["ipo_identity_missing_from_panel"] = counters.get(
                "ipo_identity_missing_from_panel", 0) + 1
            return events
        ipo_listing_idx = pos[0]
        gap = dates.index(ld) if ld in dates else None
        if gap is None:
            j = next((i for i, d in enumerate(dates) if d > ld), None)
            if j is None or j > 3:
                counters["ipo_identity_session_gap"] = counters.get("ipo_identity_session_gap", 0) + 1
                return events
        counters["ipo_identity_verified"] = counters.get("ipo_identity_verified", 0) + 1
    wins = quar.get(sym, [])
    qidx = set()
    for w_start, w_end in wins:
        for i, d in enumerate(dates):
            if w_start <= d <= w_end:
                qidx.add(i)
    for band_arm, (dlo, dhi) in PARAMS["grid_depth_band_pct"].items():
        last_kept = -10 ** 9
        for i in range(maxL, n - 1):
            if i in qidx:
                continue
            if series[i] == "BZ":
                continue
            if not (math.isfinite(c[i]) and math.isfinite(atr[i]) and math.isfinite(adtv[i])):
                counters["signal_field_not_finite"] = counters.get("signal_field_not_finite", 0) + 1
                continue
            if series[i + 1] == "BZ":
                counters["fill_series_BZ"] = counters.get("fill_series_BZ", 0) + 1
                continue
            if not math.isfinite(o[i + 1]):
                counters["next_open_not_finite"] = counters.get("next_open_not_finite", 0) + 1
                continue
            if arm == "control" and not (ls[i] >= PARAMS["control_min_listed_sessions"]):
                counters["control_age_below_250"] = counters.get("control_age_below_250", 0) + 1
                continue
            chosen = None
            for L in PARAMS["grid_base_window_sessions"]:
                seg = range(i - L, i)
                bhi = max(h[k] for k in seg)
                blo = min(l[k] for k in seg)
                if not (math.isfinite(bhi) and math.isfinite(blo)) or bhi <= 0:
                    continue
                depth = 100.0 * (bhi - blo) / bhi
                if dlo <= depth <= dhi:
                    chosen = (L, bhi, blo, depth)
                    break
            if chosen is None:
                counters["no_base_in_band"] = counters.get("no_base_in_band", 0) + 1
                continue
            if not (c[i] > chosen[1]):
                counters["no_breakout_close"] = counters.get("no_breakout_close", 0) + 1
                continue
            if i - last_kept < PARAMS["purge_sessions"]:
                counters["purged_overlapping"] = counters.get("purged_overlapping", 0) + 1
                continue
            gap_sessions = i - last_kept if last_kept > -10 ** 8 else None
            last_kept = i
            events.append({
                "sym": sym, "arm": arm, "band_arm": band_arm,
                "gap_sessions_since_prev_kept": gap_sessions,
                "breakout_session": dates[i], "signal_index": i,
                "window_L": chosen[0], "base_high": chosen[1], "base_low": chosen[2],
                "depth_pct": round(chosen[3], 4), "depth_bucket": depth_bucket(chosen[3], band_arm),
                "close_at_signal": round(c[i], 4),
                "atr20": atr[i], "adtv20_inr": adtv[i],
                "adr20_pct": round(100.0 * atr[i] / c[i], 4) if c[i] else None,
                "adtv_bucket": f"adtv_{_bucket_label(adtv[i] / 1e7)}",
                "signal_index": i,
                "atr_band": bucket_of(100.0 * atr[i] / c[i], PARAMS["atr_bands_pct"]) if c[i] else None,
                "regime": regime.get(dates[i]),
                "era_subera": era_of(dates[i]),
                "listing_age_sessions": (i - ipo_listing_idx + 1) if ipo_listing_idx is not None else None,
                "panel_age_sessions": i + 1,
                "listed_sessions": ls[i],
            })
    return events


def _bucket_label(cr: float) -> str:
    """Stratum label only. The COST rate comes from slippage_per_side (the
    trade_sim bucket), never from this label."""
    for lo, name in ((50, "ge_50"), (10, "10_50"), (5, "5_10"), (2, "2_5")):
        if cr >= lo:
            return name
    return "lt_0.5"


# ─────────────────────────── scoring (corrected engine rules) ─────────────────
def score_event(ev: dict, ser: dict) -> dict:
    dates, o, h, l, c, atr = ser["d"], ser["o"], ser["h"], ser["l"], ser["c"], ser["atr"]
    i = ev["signal_index"]
    fill_i = i + 1
    fill = o[fill_i]
    raw_stop = ev["base_low"]
    adtv_cr = ev["adtv20_inr"] / 1e7
    slip = slippage_per_side(adtv_cr)
    ev["adtv_cr_at_signal"] = round(adtv_cr, 4)
    ev["slippage_per_side"] = slip
    out = {"sym": ev["sym"], "arm": ev["arm"], "band_arm": ev["band_arm"],
           "breakout_session": ev["breakout_session"], "window_L": ev["window_L"],
           "depth_pct": ev["depth_pct"], "depth_bucket": ev["depth_bucket"],
           "age_band": age_band(ev["listing_age_sessions"]) if ev["listing_age_sessions"] else "non_ipo",
           "listing_age_sessions": ev["listing_age_sessions"], "panel_age_sessions": ev["panel_age_sessions"],
           "regime": ev["regime"], "era_subera": ev["era_subera"], "adtv_bucket": ev["adtv_bucket"],
           "atr_band": ev["atr_band"], "atr20": ev["atr20"], "close_at_signal": ev["close_at_signal"],
           "adtv20_inr": ev["adtv20_inr"], "listed_sessions": ev["listed_sessions"],
           "base_high": ev["base_high"], "base_low": ev["base_low"],
           "series": ser["series"][i], "fill_series": ser["series"][i + 1],
           "gap_sessions_since_prev_kept": ev.get("gap_sessions_since_prev_kept")}
    out["fill_session"] = dates[fill_i]
    out["fill_price"] = round(fill, 4)
    out["raw_stop"] = round(raw_stop, 4)
    out["adtv_cr_at_signal"] = round(adtv_cr, 4)
    out["slippage_per_side"] = slip
    out["cost_frac_1x"] = round(ROUND_TRIP_COST + 2 * slip, 6)
    out["cost_frac_2x"] = round(2 * ROUND_TRIP_COST + 4 * slip, 6)
    if fill <= raw_stop:
        out["fillable"] = False
        out["no_fill_reason"] = "next_open_at_or_below_raw_stop (S-19 E4 tradability refusal)"
        out["horizons"] = {}
        return out
    risk = fill - raw_stop
    atr_ref = atr[fill_i] if math.isfinite(atr[fill_i]) else ev["atr20"]
    floor = RISK_FLOOR_ATR_MULT * atr_ref
    out["risk_raw"] = round(risk, 4)
    out["risk_floor_price"] = round(floor, 4)
    out["risk_floor_applied"] = bool(risk < floor)
    risk_f = max(risk, floor)
    out["risk_used"] = round(risk_f, 4)
    out["fillable"] = True
    n = len(dates)
    horizons = {}
    for H in PARAMS["horizons_sessions"]:
        last = fill_i + H - 1
        rec = {"horizon": H, "sessions_available": n - fill_i}
        if last > n - 1:
            rec["status"] = "censored"
            rec["reason"] = f"needs {H} sessions after the fill session; only {n - fill_i} available"
            horizons[H] = rec
            continue
        exit_i = None
        exit_price = None
        rule = None
        j = fill_i
        rolled = 0
        while j <= last:
            if o[j] <= raw_stop:
                exit_i, exit_price, rule = j, o[j], "GAP_OPEN"
                break
            if l[j] <= raw_stop:
                if h[j] == l[j]:
                    rolled += 1
                    if rolled > ROLL_BOUND:
                        break
                    j += 1
                    continue
                exit_i, exit_price, rule = j, raw_stop, "STOP"
                break
            j += 1
        if exit_i is None:
            if rolled > ROLL_BOUND:
                rec["status"] = "censored"
                rec["reason"] = (f"every remaining bar through H={H} is locked at/below the stop "
                                 f"(> {ROLL_BOUND} bars, S-20 E6 bound): unresolved, not a loss")
                horizons[H] = rec
                continue
            exit_i, exit_price, rule = last, c[last], "HORIZON_CLOSE"
        seg_low = min(l[fill_i:exit_i + 1])
        seg_high = max(h[fill_i:exit_i + 1])
        gross_pct = 100.0 * (exit_price / fill - 1.0)
        gross_r = (exit_price - fill) / risk_f
        rec.update({"status": "scored", "exit_session": dates[exit_i], "exit_price": round(exit_price, 4),
                    "exit_rule": rule, "failed": rule in ("GAP_OPEN", "STOP"),
                    "exit_index_offset": exit_i - fill_i,
                    "gross_pct": round(gross_pct, 4), "gross_r": round(gross_r, 4),
                    "mae_pct": round(100.0 * (seg_low / fill - 1.0), 4),
                    "mfe_pct": round(100.0 * (seg_high / fill - 1.0), 4),
                    "mae_r": round((seg_low - fill) / risk_f, 4),
                    "mfe_r": round((seg_high - fill) / risk_f, 4)})
        for arm, spec in PARAMS["cost_arms"].items():
            cost = spec["round_trip"] + spec["slip_sides"] * slip
            rec[f"net_pct_{arm}"] = round(gross_pct - 100.0 * cost, 4)
            rec[f"net_r_{arm}"] = round(gross_r - cost * fill / risk_f, 4)
        horizons[H] = rec
    out["horizons"] = horizons
    return out


# ─────────────────────────── statistics ───────────────────────────────────────
def block_boot(values_by_month: dict, seed: int) -> dict:
    months = sorted(values_by_month)
    sums = np.array([float(np.sum(values_by_month[m])) for m in months], dtype=float)
    cnts = np.array([float(len(values_by_month[m])) for m in months], dtype=float)
    if len(months) == 0 or cnts.sum() == 0:
        return {"ciLo": None, "ciHi": None, "p_one_sided": None, "n_months": len(months)}
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(months), size=(N_BOOTSTRAP, len(months)))
    draws = sums[idx].sum(axis=1) / cnts[idx].sum(axis=1)
    lo, hi = np.percentile(draws, [(1 - CONF) / 2 * 100.0, (1 - (1 - CONF) / 2) * 100.0])
    p = max(1.0 / N_BOOTSTRAP, float(np.mean(draws <= 0.0)))
    return {"ciLo": round(float(lo), 4), "ciHi": round(float(hi), 4),
            "p_one_sided": round(p, 6), "n_months": len(months), "n_boot": N_BOOTSTRAP, "seed": seed}


def block_se(values_by_month: dict) -> float:
    months = sorted(values_by_month)
    S = np.array([float(np.sum(values_by_month[m])) for m in months])
    n = np.array([float(len(values_by_month[m])) for m in months])
    N = n.sum()
    if N == 0:
        return float("nan")
    mu = S.sum() / N
    return math.sqrt(float(np.sum((S - n * mu) ** 2)) / (N * N))


def normal_p(values_by_month: dict) -> float:
    se = block_se(values_by_month)
    if not (se > 0) or not np.isfinite(se):
        return 1.0
    months = sorted(values_by_month)
    S = np.array([float(np.sum(values_by_month[m])) for m in months])
    n = np.array([float(len(values_by_month[m])) for m in months])
    N = n.sum()
    mu = S.sum() / N
    z = mu / se
    return max(1.0 / N_BOOTSTRAP, 0.5 * (1.0 - math.erf(z / math.sqrt(2.0))))


def bh(pvals: list, q: float = Q_LEVEL):
    m = len(pvals)
    if m == 0:
        return 0, []
    order = sorted(range(m), key=lambda i: pvals[i])
    qv = [0.0] * m
    prev = 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        prev = min(prev, pvals[i] * m / rank)
        qv[i] = prev
    return sum(1 for v in qv if v <= q), [round(v, 6) for v in qv]


def by_month(values: list, months: list) -> dict:
    d = defaultdict(list)
    for v, m in zip(values, months):
        d[m].append(float(v))
    return d


# ─────────────────────────── PHASE 2: evaluate ───────────────────────────────
def run(res_json: str, cohort_json: str, seed: int = SEED) -> int:
    t0 = dt.datetime.now()
    phase2_started_utc = t0.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ok, info = register_seal_ok()
    if not ok:
        print("PHASE2 REFUSED: register seal does not verify:", info)
        return 2
    reg_file_sha = info["file_sha256"]
    reg = read_json(REGISTER)["payload"]
    print("PHASE2 starting. register file sha256:", reg_file_sha)
    print("       register payload sha256:", info["sealed_payload_sha256"])

    ipo_syms, quar, regime = load_inputs()
    print("identity rows:", len(ipo_syms))
    ipo_series, ctrl_series, counters = load_panel_slice(ipo_syms, reg["control_window_start"])
    print("panel series: ipo symbols", counters["ipo_series_symbols"],
          "control symbols", counters["control_series_symbols"])

    missing_panel = sorted(set(ipo_syms) - set(ipo_series))
    counters["ipo_identity_symbols"] = len(ipo_syms)
    counters["ipo_symbols_without_panel_series"] = len(missing_panel)

    ipo_events, ctrl_events = [], []
    for sym in sorted(ipo_series):
        ipo_events += detect_events(sym, ipo_series[sym], "ipo", ipo_syms.get(sym), quar, regime, counters)
    for sym in sorted(ctrl_series):
        ctrl_events += detect_events(sym, ctrl_series[sym], "control", None, quar, regime, counters)
    print("events: ipo", len(ipo_events), "control", len(ctrl_events))

    scored_ipo = [score_event(e, ipo_series[e["sym"]]) for e in ipo_events]
    scored_ctrl = [score_event(e, ctrl_series[e["sym"]]) for e in ctrl_events]

    ipo_unfillable = [s for s in scored_ipo if not s["fillable"]]
    ctrl_unfillable = [s for s in scored_ctrl if not s["fillable"]]
    counters["ipo_events_no_fill"] = len(ipo_unfillable)
    counters["control_events_no_fill"] = len(ctrl_unfillable)
    fillable_ipo = [s for s in scored_ipo if s["fillable"]]
    fillable_ctrl = [s for s in scored_ctrl if s["fillable"]]

    # chronological holdout split on IPO breakouts (frozen in the register)
    order = sorted(fillable_ipo, key=lambda s: s["breakout_session"])
    cut = int(math.floor(0.75 * len(order))) if order else 0
    cut_date = order[cut - 1]["breakout_session"] if cut else "9999-12-31"
    # every IPO event carries its partition, including the no-fill rows, so the cohort
    # artifact is self-describing and the holdout cut is auditable
    for s in scored_ipo:
        s["partition"] = "DEVELOPMENT" if s["breakout_session"] <= cut_date else "HOLDOUT"
    # controls inherit the SAME chronological boundary (declared in the register:
    # "matching is done inside each partition"); no control crosses the boundary.
    for s in fillable_ctrl:
        s["partition"] = "DEVELOPMENT" if s["breakout_session"] <= cut_date else "HOLDOUT"

    # matching, inside each partition
    pairs = []
    unmatched = []
    used = set()
    ctl_index = defaultdict(list)
    for s in fillable_ctrl:
        ctl_index[(s["band_arm"], s["era_subera"], s["regime"], s["adtv_bucket"], s["atr_band"],
                   s["window_L"], s["depth_bucket"], s["partition"])].append(s)
    for part in ("DEVELOPMENT", "HOLDOUT"):
        ipo_part = [s for s in fillable_ipo if s["partition"] == part]
        for s in sorted(ipo_part, key=lambda x: (x["breakout_session"], x["sym"])):
            key = (s["band_arm"], s["era_subera"], s["regime"], s["adtv_bucket"], s["atr_band"],
                   s["window_L"], s["depth_bucket"], part)
            cands = [c for c in ctl_index.get(key, []) if id(c) not in used]
            if not cands:
                unmatched.append({"sym": s["sym"], "breakout_session": s["breakout_session"],
                                  "band_arm": s["band_arm"], "partition": part, "stratum": list(key)})
                continue
            best = min(cands, key=lambda c: (abs(c["adtv20_inr"] - s["adtv20_inr"]),
                                             abs((c["atr20"] / c["close_at_signal"]) -
                                                 (s["atr20"] / s["close_at_signal"])),
                                             c["breakout_session"]))
            used.add(id(best))
            pairs.append({"ipo": s, "control": best})

    def paired_stat(plist, H, field, part=None, band=None, L=None, age=None):
        vals, months, n_fail_ipo, n_fail_ctl = [], [], 0, 0
        for p in plist:
            i, c = p["ipo"], p["control"]
            if part and i["partition"] != part:
                continue
            if band and i["band_arm"] != band:
                continue
            if L and i["window_L"] != L:
                continue
            if age and i["age_band"] != age:
                continue
            hi, hc = i["horizons"].get(H, {}), c["horizons"].get(H, {})
            if hi.get("status") != "scored" or hc.get("status") != "scored":
                continue
            vals.append(hi[field] - hc[field])
            months.append(hi["exit_session"][:7])
            n_fail_ipo += 1 if hi["failed"] else 0
            n_fail_ctl += 1 if hc["failed"] else 0
        if not vals:
            return {"n": 0, "mean_diff": None, "ciLo": None, "ciHi": None,
                    "p_one_sided_boot": None, "p_normal": None, "n_months": 0,
                    "ipo_fail": None, "control_fail": None}
        d = by_month(vals, months)
        boot = block_boot(d, seed)
        return {"n": len(vals), "mean_diff": round(float(np.mean(vals)), 4),
                "mean_ipo": round(float(np.mean([p["ipo"]["horizons"][H][field]
                                                 for p in plist
                                                 if p["ipo"]["horizons"].get(H, {}).get("status") == "scored"
                                                 and (not part or p["ipo"]["partition"] == part)
                                                 and (not band or p["ipo"]["band_arm"] == band)
                                                 and (not L or p["ipo"]["window_L"] == L)
                                                 and (not age or p["ipo"]["age_band"] == age)])), 4),
                "ciLo": boot["ciLo"], "ciHi": boot["ciHi"],
                "p_one_sided_boot": boot["p_one_sided"], "p_normal": round(normal_p(d), 6),
                "n_months": boot["n_months"],
                "ipo_fail": n_fail_ipo, "control_fail": n_fail_ctl}

    H = PARAMS["horizon_primary"]
    f1 = f"net_r_{PARAMS['cost_arm_primary']}"
    f2 = f"net_r_{PARAMS['cost_arm_validation']}"

    primary = paired_stat(pairs, H, f1, part="DEVELOPMENT", band=PARAMS["primary_band_arm"])
    primary2x = paired_stat(pairs, H, f2, part="DEVELOPMENT", band=PARAMS["primary_band_arm"])
    holdout = paired_stat(pairs, H, f1, part="HOLDOUT", band=PARAMS["primary_band_arm"])
    holdout2x = paired_stat(pairs, H, f2, part="HOLDOUT", band=PARAMS["primary_band_arm"])

    # H2 fresh vs later inside the IPO arm
    def ipo_arm_stat(age_a, age_b, H, field, part="DEVELOPMENT", band=PARAMS["primary_band_arm"]):
        rows = []
        for s in fillable_ipo:
            if s["partition"] != part or s["band_arm"] != band:
                continue
            if s["age_band"] not in (age_a, age_b):
                continue
            h = s["horizons"].get(H, {})
            if h.get("status") != "scored":
                continue
            # tag with the ACTUAL band, never with the queried group label
            rows.append((s["age_band"], h[field], h["exit_session"][:7], h))
        byg = defaultdict(list)
        for tag, v, m, _h in rows:
            byg[tag].append((v, m))
        out = {}
        for tag, pairs2 in sorted(byg.items()):
            vals = [v for v, _ in pairs2]
            months = [m for _, m in pairs2]
            d = by_month(vals, months)
            boot = block_boot(d, seed)
            out[tag] = {"n": len(vals), "mean": round(float(np.mean(vals)), 4),
                        "ciLo": boot["ciLo"], "ciHi": boot["ciHi"],
                        "p_one_sided_boot": boot["p_one_sided"], "n_months": boot["n_months"]}
        diffs = []
        dmonths = []
        # month-matched difference of the two age groups (unpaired by construction)
        ma = dict(byg.get(age_a, []))
        mb = dict(byg.get(age_b, []))
        for m in sorted(set(ma) | set(mb)):
            if m in ma and m in mb:
                diffs.append(ma[m] - mb[m])
                dmonths.append(m)
        dd = by_month(diffs, dmonths)
        boot = block_boot(dd, seed)
        out["difference"] = {"mean": round(float(np.mean(diffs)), 4) if diffs else None,
                             "ciLo": boot["ciLo"], "ciHi": boot["ciHi"],
                             "p_one_sided_boot": boot["p_one_sided"],
                             "p_normal": round(normal_p(dd), 6) if diffs else None,
                             "n_months_shared": len(dmonths)}
        return out

    h2 = {a: ipo_arm_stat(a, b, H, f1) for a, b in
          (("fresh", "later_16_25"), ("fresh", "extended_26_60"), ("later_16_25", "extended_26_60"))}

    # family cells for BH (development), both cost arms
    family = []
    for band_arm in PARAMS["grid_depth_band_pct"]:
        for L in PARAMS["grid_base_window_sessions"]:
            for age in ("fresh", "later_16_25", "extended_26_60", "non_ipo"):
                for Hh in PARAMS["horizons_sessions"]:
                    for field, arm in ((f1, "1x_declared"), (f2, "2x_declared")):
                        st = paired_stat(pairs, Hh, field, part="DEVELOPMENT", band=band_arm, L=L,
                                         age=age)
                        st2 = paired_stat(pairs, Hh, field, part="HOLDOUT", band=band_arm, L=L, age=age)
                        if st["n"] == 0 and st2["n"] == 0:
                            continue
                        family.append({"band_arm": band_arm, "L": L, "age_band": age, "H": Hh,
                                       "cost_arm": arm, "dev": st, "holdout": st2})
    dev_cells = [c for c in family if c["dev"]["n"] > 0]
    hold_cells = [c for c in family if c["holdout"]["n"] > 0]
    m_dev, q_dev = bh([c["dev"]["p_one_sided_boot"] for c in dev_cells])
    m_hold, q_hold = bh([c["holdout"]["p_one_sided_boot"] for c in hold_cells])
    for c, qv in zip(dev_cells, q_dev):
        c["q_boot"] = qv
        c["dev_survivor"] = bool(qv <= Q_LEVEL)
    for c, qv in zip(hold_cells, q_hold):
        c["q_boot_holdout"] = qv
        c["holdout_survivor"] = bool(qv <= Q_LEVEL)

    # arm-level descriptive statistics with honest denominators
    def arm_stats(rows, label):
        out = {"label": label, "events": len(rows), "fillable": 0, "no_fill": 0}
        by_h = {}
        for Hh in PARAMS["horizons_sessions"]:
            scored = [r for r in rows if r["horizons"].get(Hh, {}).get("status") == "scored"]
            cen = [r for r in rows if r["horizons"].get(Hh, {}).get("status") == "censored"]
            rec = {"eligible_events": len(rows), "scored": len(scored), "censored": len(cen),
                   "mature_coverage": (round(len(scored) / len(rows), 4) if rows else None)}
            for field in (f1, f2):
                if scored:
                    vals = [r["horizons"][Hh][field] for r in scored]
                    rec[field + "_mean"] = round(float(np.mean(vals)), 4)
                    rec[field + "_median"] = round(float(np.median(vals)), 4)
                    rec[field + "_win_rate"] = round(sum(1 for v in vals if v > 0) / len(vals), 4)
                    months = [r["horizons"][Hh]["exit_session"][:7] for r in scored]
                    b = block_boot(by_month(vals, months), seed)
                    rec[field + "_ciLo"] = b["ciLo"]
                    rec[field + "_ciHi"] = b["ciHi"]
                    rec[field + "_p"] = b["p_one_sided"]
                else:
                    rec[field + "_mean"] = None
                    rec[field + "_ciLo"] = None
                    rec[field + "_ciHi"] = None
                    rec[field + "_p"] = None
                if field == f1:
                    pv = [r["horizons"][Hh]["gross_pct"] for r in scored]
                    gp = [r["horizons"][Hh]["gross_pct_1x"] if "gross_pct_1x" in r["horizons"][Hh]
                          else r["horizons"][Hh]["gross_pct"] for r in scored]
                    rec["gross_pct_mean"] = round(float(np.mean(pv)), 4) if pv else None
                    rec["failure_rate"] = (round(sum(1 for r in scored if r["horizons"][Hh]["failed"])
                                                 / len(scored), 4) if scored else None)
                    rec["mae_pct_mean"] = round(float(np.mean([r["horizons"][Hh]["mae_pct"]
                                                             for r in scored])), 4) if scored else None
                    rec["mfe_pct_mean"] = round(float(np.mean([r["horizons"][Hh]["mfe_pct"]
                                                             for r in scored])), 4) if scored else None
                    rec["mae_r_mean"] = round(float(np.mean([r["horizons"][Hh]["mae_r"]
                                                            for r in scored])), 4) if scored else None
                    rec["mfe_r_mean"] = round(float(np.mean([r["horizons"][Hh]["mfe_r"]
                                                            for r in scored])), 4) if scored else None
                    rec["risk_floor_applied"] = sum(1 for r in rows if r.get("risk_floor_applied"))
                    rec["exit_rules"] = dict(_count([r["horizons"][Hh]["exit_rule"] for r in scored]))
            by_h[Hh] = rec
            out.setdefault("by_horizon", {})[Hh] = rec
        out["fillable"] = sum(1 for r in rows if r["fillable"])
        out["no_fill"] = sum(1 for r in rows if not r["fillable"])
        return out

    arms = {
        "ipo_all_bands": arm_stats(fillable_ipo, "IPO base breakouts (all band arms)"),
        "ipo_primary_band": arm_stats([s for s in fillable_ipo if s["band_arm"] == PARAMS["primary_band_arm"]],
                                      "IPO base breakouts (primary band conventional_20_30)"),
        "ipo_fresh": arm_stats([s for s in fillable_ipo if s["age_band"] == "fresh"],
                               "IPO, age band fresh (1-15 sessions)"),
        "ipo_later": arm_stats([s for s in fillable_ipo if s["age_band"] in ("later_16_25", "extended_26_60")],
                               "IPO, age band later (16-60 sessions)"),
        "control_all_bands": arm_stats(fillable_ctrl, "matched-eligible non-IPO control universe (unmatched pool)"),
        "control_used_in_pairs": arm_stats([p["control"] for p in pairs], "non-IPO controls actually used in pairs"),
    }

    # balance report
    def med(rows, key):
        vals = [r[key] for r in rows if isinstance(r.get(key), (int, float)) and math.isfinite(r[key])]
        return round(float(np.median(vals)), 4) if vals else None

    balance = {
        "ipo_pairs": {k: med([p["ipo"] for p in pairs], k) for k in
                      ("adtv20_inr", "atr20", "close_at_signal", "depth_pct", "risk_used",
                       "listing_age_sessions", "panel_age_sessions")},
        "control_pairs": {k: med([p["control"] for p in pairs], k) for k in
                          ("adtv20_inr", "atr20", "close_at_signal", "depth_pct", "risk_used",
                           "panel_age_sessions")},
        "ipo_regime": dict(_count([p["ipo"]["regime"] for p in pairs])),
        "control_regime": dict(_count([p["control"]["regime"] for p in pairs])),
        "ipo_age_band": dict(_count([p["ipo"]["age_band"] for p in pairs])),
        "control_era": dict(_count([p["control"]["era_subera"] for p in pairs])),
    }

    seed_scan = {}
    if primary["n"] > 0:
        for s in SCAN_SEEDS:
            st = paired_stat(pairs, H, f1, part="DEVELOPMENT", band=PARAMS["primary_band_arm"])
            vals, months = [], []
            for p in pairs:
                i, c = p["ipo"], p["control"]
                if i["partition"] != "DEVELOPMENT" or i["band_arm"] != PARAMS["primary_band_arm"]:
                    continue
                hi, hc = i["horizons"].get(H, {}), c["horizons"].get(H, {})
                if hi.get("status") != "scored" or hc.get("status") != "scored":
                    continue
                vals.append(hi[f1] - hc[f1])
                months.append(hi["exit_session"][:7])
            b = block_boot(by_month(vals, months), s)
            seed_scan[str(s)] = {"n": len(vals), "mean_diff": st["mean_diff"],
                                 "ciLo": b["ciLo"], "ciHi": b["ciHi"]}

    cohort = {
        "generated": GENERATED, "attribution_id": ATTRIBUTION,
        "ipo_identity_symbols": len(ipo_syms),
        "ipo_symbols_with_panel_series": len(ipo_series),
        "ipo_symbols_without_panel_series": missing_panel,
        "independent_ipo_count_with_events": len({e["sym"] for e in ipo_events}),
        "independent_ipo_count_fillable": len({s["sym"] for s in fillable_ipo}),
        "ipo_event_count_all_bands": len(ipo_events),
        "ipo_event_count_fillable": len(fillable_ipo),
        "ipo_event_count_primary_band": len([s for s in fillable_ipo
                                             if s["band_arm"] == PARAMS["primary_band_arm"]]),
        "control_event_count_all_bands": len(ctrl_events),
        "control_event_count_fillable": len(fillable_ctrl),
        "pairs": len(pairs), "unmatched_ipo_events": unmatched,
        "counters": counters,
        "events": scored_ipo,
    }
    with open(cohort_json, "w", encoding="utf-8") as f:
        json.dump(cohort, f, indent=1, sort_keys=True)

    results = {
        "node": "S-37", "title": "G6 - predeclared IPO research register and corrected-engine validation",
        "attribution_id": ATTRIBUTION, "generated": GENERATED,
        "claim_status": "PROVISIONAL / EXPLORATORY - no validated-edge claim, no promotion",
        "phase": "PHASE-2 EVALUATION on the corrected engine",
        "register": {"path": "design/data/S37_RESEARCH_REGISTER_2026-10-04.json",
                     "file_sha256_before_evaluation": reg_file_sha,
                     "payload_sha256": info["sealed_payload_sha256"],
                     "seal_verified_before_evaluation": True,
                     "predeclaration_order_evidence": {
                         "basis": "content timestamps, not filesystem mtime: the register's own "
                                  "sealed_utc is written by --phase register and the evaluation's "
                                  "started_utc by --phase evaluate. mtime is NOT used because the "
                                  "tamper control restores the file byte-identically, which moves "
                                  "mtime without touching content.",
                         "register_created_utc": reg["created_utc"],
                         "register_sealed_utc": read_json(REGISTER)["seal"]["sealed_utc"],
                         "evaluation_started_utc": phase2_started_utc,
                     }},
        "denominators": {
            "ipo_identity_rows": len(ipo_syms),
            "ipo_symbols_without_panel_series": len(missing_panel),
            "ipo_symbols_with_panel_series": len(ipo_series),
            "ipo_events_detected": len(ipo_events),
            "ipo_events_no_fill": len(ipo_unfillable),
            "ipo_events_fillable": len(fillable_ipo),
            "control_events_detected": len(ctrl_events),
            "control_events_no_fill": len(ctrl_unfillable),
            "control_events_fillable": len(fillable_ctrl),
            "pairs_matched": len(pairs),
            "unmatched_ipo_events": len(unmatched),
            "independent_ipo_count_with_events": len({e["sym"] for e in ipo_events}),
            "independent_ipo_count_fillable": len({s["sym"] for s in fillable_ipo}),
            "development_holdout_cut_session": cut_date,
            "development_events_fillable": sum(1 for s in fillable_ipo
                                               if s["partition"] == "DEVELOPMENT"),
            "holdout_events_fillable": sum(1 for s in fillable_ipo if s["partition"] == "HOLDOUT"),
            "exclusion_counters": counters,
        },
        "arms": arms,
        "matched_pairs_summary": {
            "primary_H1_development_1x": primary,
            "primary_H4_development_2x": primary2x,
            "holdout_1x_single_pass": holdout,
            "holdout_2x_single_pass": holdout2x,
            "H2_fresh_vs_later": h2,
            "H3_failure_rate": {"development": primary["ipo_fail"] if primary["n"] else None,
                                "control": primary["control_fail"] if primary["n"] else None,
                                "n_pairs": primary["n"],
                                "ipo_failure_rate": (round(primary["ipo_fail"] / primary["n"], 4)
                                                     if primary["n"] else None),
                                "control_failure_rate": (round(primary["control_fail"] / primary["n"], 4)
                                                         if primary["n"] else None)},
        },
        "multiplicity": {
            "family_definition": PARAMS["multiplicity"],
            "cells_tested_development": len(dev_cells),
            "cells_tested_holdout": len(hold_cells),
            "bh_q_level": Q_LEVEL,
            "development_survivors_boot_route": m_dev,
            "holdout_survivors_boot_route": m_hold,
            "expected_false_at_q": round(Q_LEVEL * max(len(dev_cells), 1), 2),
            "keep_rule_applied": False,
            "keep_rule_note": "the S-21/S-22 keep rule (ciLo>0 AND n>=250) is UNREACHABLE for this "
                              "cohort (max pairs far below 250) and is reported as unreachable, "
                              "not passed or failed",
            "cells": family,
        },
        "balance_report": balance,
        "seed_scan": seed_scan,
        "hard_rules": {
            "no_invented_2R": "no target, R multiple, partial exit or 2R anywhere in this engine",
            "no_borrowed_thresholds": "every parameter is either traced (PARAMS[*_trace]) or "
                                       "declared as an S-37 frozen choice",
            "no_plan_math_change": "stop = mechanical base low; risk floored exactly as S-18 "
                                   "net_r_floored; no plan level, sizing or order touched",
            "admissible_fills": PARAMS["fill_rule"],
            "circuit_rule": PARAMS["circuit_rule"],
            "no_fill_rule": PARAMS["no_fill_rule"],
            "corporate_actions": PARAMS["corporate_action_rule"],
            "pit_identity": PARAMS["pit_identity_rule"],
            "purge": PARAMS["purge_rule"],
            "holdout": PARAMS["holdout_rule"],
            "eight_week": PARAMS["eight_week_hold"],
            "censoring": PARAMS["censoring_rule"],
            "membership_caveat": "no industry membership is used; the S-23/S-24 current-membership "
                                 "caveat therefore does not touch these results, and no sector label "
                                 "is attached to any event",
        },
        "structural_limitations": {
            "fresh_band_empty": {
                "declared_band": PARAMS["ipo_age_bands_sessions"]["fresh"],
                "events_in_band": sum(1 for s in fillable_ipo if s["age_band"] == "fresh"),
                "min_listing_age_sessions_observed": min(
                    [s["listing_age_sessions"] for s in fillable_ipo
                     if s["listing_age_sessions"]] or [None]),
                "max_listing_age_sessions_observed": max(
                    [s["listing_age_sessions"] for s in fillable_ipo
                     if s["listing_age_sessions"]] or [None]),
                "cause": "the detector requires a trailing base window of at least 10 sessions "
                         "before a breakout close, so no event can be dated earlier than listing "
                         "session 11 by construction; combined with the smallest qualifying L "
                         "(the grid priority is L ascending) every kept event has listing age "
                         ">= 26 sessions.",
                "consequence": "the predeclared fresh-versus-later contrast H2 CANNOT be evaluated "
                               "on this cohort. It is reported as STRUCTURALLY UNTESTABLE, not as "
                               "a null result, and H2 is NOT claimed.",
                "what_would_be_needed": "an admitted listing-age-aware detector that can score "
                                        "the first-week J-curve/flag structures (S1-SEC-08/09) "
                                        "without a prior 10-session base window. No such detector "
                                        "is admitted (S-50: the five broad types stay Not "
                                        "evaluated), so none was invented here.",
            },
            "out_of_bands_events": sum(1 for s in fillable_ipo if s["age_band"] == "out_of_bands"),
            "out_of_bands_note": "679 of 889 events have listing age > 60 sessions. The manual's "
                                 "conventional five-week ceiling (S1-SEC-06 / S2-RULE-SETUP-02) "
                                 "does NOT bound the study population: the grid is a "
                                 "conditional-on-band family, so a majority of events are outside "
                                 "the manual's conventional IPO-base age. This is a population "
                                 "mismatch with the manual, recorded, not smoothed, and it means "
                                 "the family results are NOT a test of the manual's setup.",
            "sub_era_empty": "all 890 events fall in the frozen sub-era val_2023_2026; the "
                             "2020-2022 sub-era has ZERO cohort events, so era-stability evidence "
                             "(S-19 E3 pattern) is structurally unavailable for this cohort",
        },
        "membership_and_pit_caveats": [
            "S-49/S-50: 82/199 admitted identities have no dated series in the loaded window; they "
            "are counted as no-panel-series, not silently dropped",
            "S-49: issue price/subscription/result dates/float/issue size remain UNKNOWN for every "
            "name, so no IPO-quality covariate exists to match on (residual bias recorded)",
            "S-50: listing age refuses for all 199 rows in the product path because the source does "
            "not certify session continuity; THIS node measures age in the symbol's OWN panel "
            "session sequence and cross-checks it against the admitted listing session (counted)",
            "S-23/S-24: current membership is not point-in-time; no membership filter is applied here",
        ],
        "consecutive_rerun_seconds": round((dt.datetime.now() - t0).total_seconds(), 2),
    }
    with open(res_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=1, sort_keys=True)

    ok2, info2 = register_seal_ok()
    results["register"]["file_sha256_after_evaluation"] = info2["file_sha256"]
    results["register"]["seal_verified_after_evaluation"] = bool(ok2)
    results["register"]["unchanged_during_phase2"] = bool(
        ok2 and info2["file_sha256"] == reg_file_sha)
    with open(res_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=1, sort_keys=True)

    print("PHASE2 complete in", results["consecutive_rerun_seconds"], "s")
    print("  pairs:", len(pairs), "unmatched:", len(unmatched))
    print("  H1 dev 1x:", json.dumps(primary))
    print("  H1 dev 2x:", json.dumps(primary2x))
    print("  holdout 1x:", json.dumps(holdout))
    print("  family cells dev/hold:", len(dev_cells), len(hold_cells), "BH survivors:",
          m_dev, m_hold)
    print("  register unchanged during Phase 2:",
          results["register"]["unchanged_during_phase2"])
    print("  results:", res_json)
    print("  cohort :", cohort_json)
    return 0 if results["register"]["unchanged_during_phase2"] else 3


def _count(items):
    c = defaultdict(int)
    for i in items:
        c[str(i)] += 1
    return c


def phase_verify() -> int:
    ok, info = register_seal_ok()
    print("register seal:", ok)
    print(json.dumps(info, indent=1))
    if os.path.exists(RESULTS):
        res = read_json(RESULTS)
        same = res.get("register", {}).get("file_sha256_before_evaluation") == info["file_sha256"]
        print("results record the same register file sha256:", same)
        return 0 if (ok and same) else 3
    print("no results file yet (run --phase evaluate)")
    return 0 if ok else 3


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["register", "evaluate", "verify"], required=True)
    ap.add_argument("--results", default=RESULTS)
    ap.add_argument("--cohort", default=COHORT_JSON)
    ap.add_argument("--force-register", action="store_true")
    args = ap.parse_args()
    os.makedirs(os.path.dirname(CONSOLE), exist_ok=True)
    if args.phase == "register":
        return phase_register(force=args.force_register)
    if args.phase == "verify":
        return phase_verify()
    return run(args.results, args.cohort)


if __name__ == "__main__":
    raise SystemExit(main())
