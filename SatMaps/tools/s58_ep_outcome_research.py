#!/usr/bin/env python3
"""S-58 - EP controlled outcome research + casebook (frozen protocol runner).

Node: G6 - EP controlled outcome research and casebook.
Acceptance (consolidated spec section 21; DEC-076): reuse the Lab corrected-engine
research harness, NOT a parallel backtester; predeclare the testable EP
alternatives / version / controls / costs / regime / liquidity / timing / circuit /
no-fill / holdout / multiple-tests; keep event count AND independent-stock count,
missing/excluded/untriggered and censored outcomes, failure cases, MAE/MFE/net
outcomes, with independent recomputation; keep source cases / heuristics / claims /
editorial extensions SEPARATE from tested edge; unsupported intraday/discretionary
methods stay "Not tested"; never reuse illustrative preview curves/counts as data;
never change trading math automatically.

REUSE, NOT DUPLICATION (the acceptance's first clause):
  * price tape      -> build_theme_matrix.load_canonical_data (the corrected engine's
                       canonical bhavcopy reader)
  * CI machinery    -> build_edge_table_v2.compute_block_bootstrap (IMPORTED)
  * keep rule shape -> lab_harness DEFAULT_MIN_EPISODES / DEFAULT_FDR_Q / VAL_START
  * p-value + BH    -> lab_harness.approx_pvalue / bh_correct (IMPORTED)
This file adds NO new backtester. It runs no order simulation, emits no net_r and
promotes nothing. Where it reuses the engine's keep rule on a NON-engine quantity
(forward % return instead of engine net_r) it says so explicitly in the protocol.

DETERMINISM: no timestamp, no clock, no dict-order dependence in the JSON output.
Byte-stable output is the pass condition (tools/test_s58_ep_outcome_research.py).

Run:
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe
      tools/s58_ep_outcome_research.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
for _p in (ROOT, TOOLS):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_theme_matrix as btm                     # noqa: E402  (canonical tape)
import build_edge_table_v2 as bet2                  # noqa: E402  (CI machinery)
import lab_harness as lh                            # noqa: E402  (keep rule + BH)

# ---------------------------------------------------------------------------
# FROZEN PROTOCOL - declared BEFORE looking at any outcome number.
# Nothing below is tuned after seeing results; the file hash is recorded.
# ---------------------------------------------------------------------------

SCHEMA_VERSION = "s58-ep-controlled-outcomes/1.0"

ENGINE_TAG = ("corrected-v2-composite (net_r_floored); ciLo>0 & n>=250; "
              "S-19 seed scan; S-20 rules NOT applied")

# Inputs. Exactly these files. Illustrative preview HTML and the six fictional
# preview cases are NOT inputs (acceptance: never reuse preview curves/counts as data).
EP_JSONL = os.path.join(ROOT, "design", "data", "ep_earnings.jsonl")
EP_META = os.path.join(ROOT, "design", "data", "ep_earnings.meta.json")
KB_PATH = r"C:/Users/satta/Downloads/episodic_pivot_llm_knowledge_base_exhaustive.json"
FORBIDDEN_INPUT_SUBSTRINGS = [
    "views/staging", "design/previews", "catalysed_ep_results.json",
    "design/data/ep_avwap_backtest_20260920.json", "market_map_", "surprise",
]

SESSIONS_LOADED = 300          # >= 20 pre-event + 20 post-event + margin
H_MAX = 20                     # forward horizon in SESSIONS (declared, not tuned)
PRE_WINDOW = 20                # pre-event context window in sessions

# Frozen keep-rule SHAPE, reused from the corrected engine.
MIN_EPISODES = lh.DEFAULT_MIN_EPISODES   # 250
FDR_Q = lh.DEFAULT_FDR_Q                 # 0.10
VAL_START = bet2.VAL_START               # 2020-01-01
DISC_END = "2019-12-31"
CI_SEED = 42
CI_SEEDS_SCAN = lh.SCAN_SEEDS            # (7, 42, 20260926)

# Frozen cost, taken from the frozen cost ladder (EDGE_TABLE_V2_COST_LADDER_2026-10-04.json).
ROUND_TRIP_COST_FRAC = 0.0035

# Frozen MINIMUM BOOTSTRAP BLOCKS. The engine blocks the bootstrap by calendar
# month. A month-block bootstrap over 2-3 blocks produces a spuriously tight CI,
# which manufactured 11 false "KEEP" cells in the first run of this file. Any
# cell below this block count is reported as INSUFFICIENT_BLOCKS - a data
# limitation, never a verdict. Declared here, before the re-run, not tuned.
MIN_BOOTSTRAP_BLOCKS = 12

# Anchor semantics, declared. The reaction session is the first tape session on
# which the market could trade the news:
#   timing After / During / Holiday -> first session STRICTLY AFTER filing_day
#   timing Pre                     -> filing_day itself (pre-open filing)
# Out of tape end -> censored, never zero-filled.
ANCHOR_RULES = {
    "After":   "next_session_after_filing_day",
    "During":  "next_session_after_filing_day",
    "Holiday": "next_session_after_filing_day",
    "Pre":     "filing_day_session",
    "MISSING": "next_session_after_filing_day",
}

# Metric definitions. Entry reference is the REACTION-SESSION CLOSE. This is a
# descriptive price-behaviour anchor, NOT an executable entry: no admitted source
# supplies a trigger price or trigger time, so every trigger-based method is
# labelled "Not tested" in the casebook rather than simulated here.
METRIC_DEFS = {
    "ret_h":      "100*(close[reaction+h]/close[reaction] - 1), h in 1..H_MAX",
    "net_ret_h":  "ret_h - 100*ROUND_TRIP_COST_FRAC  (buy-side cost only)",
    "mae_h":      "min over k in 1..h of 100*(low[reaction+k]/close[reaction] - 1)",
    "mfe_h":      "max over k in 1..h of 100*(high[reaction+k]/close[reaction] - 1)",
    "pre_ret_20": "100*(close[reaction]/close[reaction-PRE_WINDOW] - 1)",
}

# Predeclared testable EP alternatives. Each is a bucketing of a SOURCE field over
# the tape. No field, threshold or bucket was chosen after seeing outcomes.
TESTS = [
    ("T1", "timing_bucket",      "timing (After/During/Holiday/Pre)"),
    ("T2", "quality_bucket",     "quality (Excellent/Great/Good/Ok/Weak)"),
    ("T3", "cap_type_bucket",    "cap_type (Mega/Large/Mid/Small/Micro/Unknown)"),
    ("T4", "liquidity_bucket",   "illiquid (True/False) - liquidity distinct from rel volume"),
    ("T5", "gap_bucket",         "post_earnings_gap_pct tercile (source-reported gap)"),
    ("T6", "ed_low_broken",      "ed_low_broken (source day-zero low break)"),
    ("T7", "source_status",      "gap_status_label (continued/faded/reversed/recovered)"),
]
CONTROL = ("T0", "all_joined_events", "pooled control: every event with a tape anchor")

OUT_DIR = os.path.join(ROOT, "views", "audit", "s58")
OUT_JSON = os.path.join(OUT_DIR, "ep_controlled_outcomes.json")
EVENTS_JSONL = os.path.join(OUT_DIR, "ep_event_records.jsonl")
CASEBOOK = os.path.join(ROOT, "design", "data", "EP_CASEBOOK_2026-10-06.json")

# Horizons kept in the event sidecar (the full 1..20 curve stays in the payload).
SIDECAR_H = (1, 5, 10, 20)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _d(s):
    return dt.date(int(s[:4]), int(s[5:7]), int(s[8:10]))


def _r(x, nd=4):
    """Deterministic rounding; None-safe."""
    if x is None:
        return None
    if isinstance(x, float) and (x != x or x in (float("inf"), float("-inf"))):
        return None
    return round(float(x), nd)


def _mean(xs):
    return (sum(xs) / len(xs)) if xs else None


def _median(xs):
    if not xs:
        return None
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2.0


def _win_share(xs):
    return (sum(1 for x in xs if x > 0) / len(xs)) if xs else None


def load_ep_rows():
    rows = []
    with open(EP_JSONL, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    rows.sort(key=lambda r: (r["filing_day"], r["symbol"], str(r.get("quarter_label"))))
    return rows


def reaction_index(sym_dates, filing_day, timing):
    """Index of the first tape session on which the news was tradable, or None."""
    rule = ANCHOR_RULES.get(timing or "MISSING", ANCHOR_RULES["MISSING"])
    try:
        fd = _d(filing_day)
    except Exception:
        return None
    if rule == "filing_day_session":
        return sym_dates.get(fd)
    nxt = None
    for d in sym_dates:
        if d > fd and (nxt is None or d < nxt):
            nxt = d
    if nxt is None:
        return None
    return sym_dates[nxt]


def gap_bucket(v):
    """Predeclared tercile cut of the source-reported gap percentage."""
    if not isinstance(v, (int, float)):
        return None
    if v < 0:
        return "gap_neg"
    if v < 5:
        return "gap_0_5"
    return "gap_ge_5"


def _month(reaction_day):
    return "%04d-%02d" % (reaction_day.year, reaction_day.month)


# ---------------------------------------------------------------------------
# core study
# ---------------------------------------------------------------------------

def build_universe(rows, days, series):
    """Attach anchors + tape outcomes to every event. Never drops silently."""
    u = {
        "events_total": len(rows),
        "anchor_found": 0,
        "no_price_series": 0,
        "anchor_after_tape_end": 0,
        "untriggered_no_reaction_session": 0,
        "censored_h20": 0,
        "complete_h20": 0,
        "independent_symbols_anchored": set(),
        "independent_symbols_total": {r["symbol"] for r in rows},
        "events": [],
    }
    for r in rows:
        sym = r["symbol"]
        sy = series.get(sym)
        rec = {
            "symbol": sym,
            "filing_day": r["filing_day"],
            "timing": r.get("timing") or "MISSING",
            "quality": r.get("quality") or "MISSING",
            "cap_type": r.get("cap_type") or "MISSING",
            "illiquid": r.get("illiquid"),
            "ed_low_broken": r.get("ed_low_broken"),
            "gap_status_label": r.get("gap_status_label") or "MISSING",
            "src_gap_pct": r.get("post_earnings_gap_pct"),
            "src_post_earnings_pct": r.get("post_earnings_pct"),
            "src_cmp": r.get("cmp"),
        }
        if sy is None:
            rec["status"] = "EXCLUDED_no_price_series"
            u["no_price_series"] += 1
            u["events"].append(rec)
            continue
        closes, highs, lows, sdates = sy["closes"], sy["highs"], sy["lows"], sy["dates"]
        sdate_idx = {d: i for i, d in enumerate(sdates)}
        ri = reaction_index(sdate_idx, r["filing_day"], r.get("timing"))
        if ri is None:
            rec["status"] = "EXCLUDED_no_reaction_session"
            u["untriggered_no_reaction_session"] += 1
            u["events"].append(rec)
            continue
        rec["reaction_day"] = sdates[ri].isoformat()
        rec["status"] = "ANCHORED"
        u["anchor_found"] += 1
        u["independent_symbols_anchored"].add(sym)

        base = closes[ri]
        if not base or base <= 0:
            rec["status"] = "EXCLUDED_nonpositive_anchor_close"
            u["anchor_found"] -= 1
            u["events"].append(rec)
            continue

        # pre-event context
        p = ri - PRE_WINDOW
        rec["pre_ret_20"] = _r(100.0 * (base / closes[p] - 1.0), 4) if (p >= 0 and closes[p] > 0) else None

        # forward window, with explicit censoring
        last = len(closes) - 1
        avail = min(H_MAX, last - ri)
        if avail < H_MAX:
            u["censored_h20"] += 1
        else:
            u["complete_h20"] += 1
        rec["horizon_available"] = avail
        rec["censored"] = avail < H_MAX
        if avail <= 0:
            rec["status"] = "CENSORED_at_tape_end"
            u["events"].append(rec)
            continue

        fwd = {}
        for h in range(1, avail + 1):
            j = ri + h
            ret = 100.0 * (closes[j] / base - 1.0)
            seg_lo = min(lows[ri + 1:j + 1])
            seg_hi = max(highs[ri + 1:j + 1])
            fwd["h%d" % h] = {
                "gross_ret_pct": _r(ret),
                "net_ret_pct": _r(ret - 100.0 * ROUND_TRIP_COST_FRAC),
                "mae_pct": _r(100.0 * (seg_lo / base - 1.0)),
                "mfe_pct": _r(100.0 * (seg_hi / base - 1.0)),
                "close": _r(closes[j], 4),
            }
        rec["fwd"] = fwd
        rec["month"] = _month(sdates[ri])
        u["events"].append(rec)
    return u


def build_cells(anchored, key_fn, h_max=H_MAX):
    """Bucket anchored events by key_fn and score each bucket with the engine's
    CI machinery. NO verdict is assigned here - only the numbers and the honest
    sufficiency flags. BH is applied ONCE across the whole predeclared family by
    apply_bh(), because BH inside each family separately would not control the
    multiple-tests rate across the 7 predeclared families."""
    buckets = {}
    for rec in anchored:
        b = key_fn(rec)
        if b is None:
            continue
        if (rec.get("horizon_available") or 0) < h_max:
            continue          # censored events never enter a complete-case cell
        v = rec["fwd"].get("h%d" % h_max)
        if v is None:
            continue
        buckets.setdefault(b, {}).setdefault(rec["month"], []).append(v["net_ret_pct"])

    cells = []
    for b in sorted(buckets):
        mm = buckets[b]
        vals = [x for m in sorted(mm) for x in mm[m]]
        n = len(vals)
        mean_r, lo, hi, nbt = bet2.compute_block_bootstrap(mm, seed=CI_SEED)
        cells.append({
            "bucket": b,
            "n_events": n,
            "n_months": len(mm),
            "n_bootstrap": nbt,
            "mean_net_ret_pct": _r(mean_r),
            "ciLo_net_ret_pct": _r(lo),
            "ciHi_net_ret_pct": _r(hi),
            "median_net_ret_pct": _r(_median(vals)),
            "win_share": _r(_win_share(vals), 4),
            # engine-native key names so lab_harness.bh_correct actually reads them
            "mean_val": _r(mean_r),
            "ciLo_val": _r(lo),
            "ciHi_val": _r(hi),
            "n_val": n,
            "verdict": "PENDING",
            "insufficient_n": n < MIN_EPISODES,
            "insufficient_blocks": len(mm) < MIN_BOOTSTRAP_BLOCKS,
        })
    cells.sort(key=lambda c: (c["n_events"], c["bucket"]), reverse=True)
    return cells


def apply_bh(all_cells):
    """Single BH pass over every predeclared cell (control excluded), then the
    verdict. Order matters:
      1. BH is computed ONLY over cells that clear BOTH gates (n>=250 and
         >=12 month blocks). A cell that cannot support an interval must not
         enter a multiple-tests comparison pretending to have one.
      2. verdict KEEP requires BH reject AND ciLo>0, i.e. the engine's keep rule
         AND the multiplicity control. Anything else is reported as REJECT or,
         when a gate failed, as a named insufficiency."""
    testable = [c for c in all_cells
                if not c["insufficient_n"] and not c["insufficient_blocks"]]
    for c in testable:
        c["bh_eligible"] = True
    for c in all_cells:
        if c not in testable:
            c["bh_eligible"] = False
    if testable:
        lh.bh_correct(testable, q=FDR_Q, min_episodes=MIN_EPISODES)
    else:
        for c in all_cells:
            c["p_approx"] = None
            c["p_rank"] = None
            c["bh_reject"] = False
    for c in all_cells:
        if c.get("p_approx") is None:
            c["p_approx"] = None
        if c["insufficient_n"]:
            c["verdict"] = "INSUFFICIENT_N"
        elif c["insufficient_blocks"]:
            c["verdict"] = "INSUFFICIENT_BLOCKS"
        elif c.get("bh_reject") and (c["ciLo_net_ret_pct"] or 0) > 0:
            c["verdict"] = "KEEP"
        else:
            c["verdict"] = "REJECT"
        c["bh_verdict"] = ("KEEP" if c["verdict"] == "KEEP"
                           else c["verdict"] if c["verdict"].startswith("INSUFFICIENT")
                           else "REJECT")
        c["ci_weak_few_months"] = c["n_months"] < MIN_BOOTSTRAP_BLOCKS
    return all_cells


KEYFNS = {
    "timing_bucket":   lambda r: r["timing"],
    "quality_bucket":  lambda r: r["quality"],
    "cap_type_bucket": lambda r: r["cap_type"],
    "liquidity_bucket": lambda r: (None if r["illiquid"] is None
                                   else ("illiquid" if r["illiquid"] else "liquid")),
    "gap_bucket":      lambda r: gap_bucket(r["src_gap_pct"]),
    "ed_low_broken":   lambda r: (None if r["ed_low_broken"] is None
                                  else ("ed_low_broken" if r["ed_low_broken"] else "ed_low_held")),
    "source_status":   lambda r: r["gap_status_label"],
}


def horizon_curve(anchored):
    """Pooled descriptive forward curve + MAE/MFE envelope. Descriptive only:
    it is not a keep test, it is the casebook's evidence surface."""
    curve = []
    for h in range(1, H_MAX + 1):
        key = "h%d" % h
        seg = [r["fwd"][key] for r in anchored if key in r.get("fwd", {})]
        gross = [s["gross_ret_pct"] for s in seg]
        net = [s["net_ret_pct"] for s in seg]
        curve.append({
            "h": h,
            "n": len(seg),
            "mean_gross_ret_pct": _r(_mean(gross)),
            "mean_net_ret_pct": _r(_mean(net)),
            "median_net_ret_pct": _r(_median(net)),
            "win_share_net": _r(_win_share(net), 4),
            "mean_mae_pct": _r(_mean([s["mae_pct"] for s in seg])),
            "mean_mfe_pct": _r(_mean([s["mfe_pct"] for s in seg])),
        })
    return curve


def seed_stability(anchored, key_fn, top_buckets):
    """F12 discipline: re-run the keep test under the engine's scan seeds."""
    out = {}
    for b in top_buckets:
        mm = {}
        for rec in anchored:
            if key_fn(rec) != b:
                continue
            if (rec.get("horizon_available") or 0) < H_MAX:
                continue
            v = rec["fwd"].get("h%d" % H_MAX)
            if v is None:
                continue
            mm.setdefault(rec["month"], []).append(v["net_ret_pct"])
        if not mm:
            continue
        row = {}
        for s in CI_SEEDS_SCAN:
            mean_r, lo, hi, n = bet2.compute_block_bootstrap(mm, seed=s)
            row["seed_%d" % s] = {"ciLo": _r(lo), "verdict":
                                  "INSUFFICIENT" if n < MIN_EPISODES
                                  else ("KEEP" if (lo is not None and lo > 0) else "REJECT")}
        verdicts = {v["verdict"] for v in row.values()}
        row["stable"] = len(verdicts) == 1
        out[b] = row
    return out


# ---------------------------------------------------------------------------
# casebook: source-side material, kept SEPARATE from anything tested
# ---------------------------------------------------------------------------

TESTED_NOTES = {
    "timing_bucket": "Tested as a bucketing only; it does not test the source's claim that "
                     "'feedback often by 09:45-10:00' (intraday, no admitted tape).",
    "quality_bucket": "Tested as a bucketing of the source's own Good/Ok/Weak label, which is a "
                      "source classification, NOT an independent quality measure.",
    "cap_type_bucket": "Liquidity/size stratification.",
    "liquidity_bucket": "Source illiquid flag only. Relative volume and circuit room are NOT "
                        "computable from the canonical tape (see limitations).",
    "gap_bucket": "Tests the distribution of the source-reported gap terciles, not the source's "
                  "'~3% next-day gap' filter as an entry rule.",
    "ed_low_broken": "Source day-zero low-break flag.",
    "source_status": "Source's own continued/faded/reversed/recovered label.",
}


def build_casebook(u, control_cells, family_cells, horizon, kb):
    """Source topics/cases vs tested edge. Explicit 'Not tested' for everything the
    canonical tape cannot support. No source claim is upgraded to a validated one."""
    h20 = next(c for c in horizon if c["h"] == H_MAX)
    anchored = [r for r in u["events"] if r.get("status") in ("ANCHORED",)]

    tests = []
    for tid, dim, desc in TESTS:
        cells = family_cells[dim]
        tests.append({
            "id": tid, "dimension": dim, "description": desc,
            "n_cells": len(cells),
            "n_events_complete": sum(c["n_events"] for c in cells),
            "cells": cells,
            "outcome": ("no_bucket_reached_a_verdict"
                        if cells and all(str(c["verdict"]).startswith("INSUFFICIENT")
                                         for c in cells)
                        else ("tested_with_at_least_one_testable_bucket" if cells
                              else "no_cells")),
            "n_buckets_keep": sum(1 for c in cells if c["verdict"] == "KEEP"),
            "n_buckets_insufficient_blocks": sum(1 for c in cells
                                                 if c.get("insufficient_blocks")),
            "note": TESTED_NOTES[dim],
        })

    covered_statuses = {c["bucket"] for c in family_cells["source_status"]}
    heuristics = kb.get("numeric_heuristics_and_claims", [])

    # Map each declared EP family (source topic) to whether this run touches it.
    fam_state = {}
    for fam in sorted(kb.get("ep_family", {})):
        fam_state[fam] = "NOT TESTED - no admitted data for this family in this run"

    source_items = []
    for i, h in enumerate(heuristics):
        rule = str(h.get("rule", ""))
        status = str(h.get("status", ""))
        low = rule.lower()
        if "gap" in low and "next-day" in low:
            label = "PARTIALLY TESTED (distribution only; not an entry filter)"
            note = "T5 buckets the source-reported gap; the ~3% threshold as an entry rule is NOT tested."
        elif "gap" in low:
            label = "NOT TESTED - entry filter"
            note = "A gap threshold is an entry rule; entry rules need a trigger price this run does not assume."
        elif "ema" in low or "dma" in low or "% above" in low:
            label = "NOT TESTED - moving-average level not computable here"
            note = "Needs a moving-average series joined at the event; out of this node's frozen scope."
        elif "pre-ep" in low or "lookback" in low:
            label = "TESTED (context only)"
            note = "T-pre: pre_ret_20 is reported per event as context, not as a validated predictor."
        elif "growth" in low or "eps" in low or "sales" in low:
            label = "NOT TESTED - fundamentals absent"
            note = "The admitted EP dump carries no estimate/actual/surprise fields (ep_earnings.meta.json)."
        elif "win rate" in low or "stop" in low or "return" in low or "fail" in low or "triggered" in low:
            label = "NOT TESTED - requires trade-level R and entry rule"
            note = "No entry trigger is assumed, so win-rate/stop/return claims are not recomputed."
        elif "cycle" in low or "quarter" in low:
            label = "NOT TESTED - multi-quarter sample absent"
            note = "The admitted window is a single quarter; no cycle length is observable."
        elif "trade" in low or "ep trades" in low or "year" in low:
            label = "NOT TESTED - frequency claim"
            note = "Requires a trader's own trade log; none admitted."
        elif "feedback" in low or "pullback window" in low or "9:45" in low:
            label = "NOT TESTED - intraday"
            note = "Intraday timing/feedback has no admitted tape in this repo."
        else:
            label = "NOT TESTED - no admitted data"
            note = "No admitted source in this run can evaluate the claim."
        source_items.append({
            "idx": i, "rule_verbatim": rule, "source_status": status,
            "sources": h.get("sources", []), "meaning": h.get("meaning"),
            "label": label, "label_note": note,
        })

    controls = [{
        "id": "CONTROL_fwd20", "definition": METRIC_DEFS["net_ret_h"].replace("h", "%d" % H_MAX),
        "n": h20["n"], "mean_net_ret_pct": h20["mean_net_ret_pct"],
        "median_net_ret_pct": h20["median_net_ret_pct"], "win_share_net": h20["win_share_net"],
        "mean_mae_pct": h20["mean_mae_pct"], "mean_mfe_pct": h20["mean_mfe_pct"],
        "verdict": control_cells[0]["verdict"] if control_cells else "NO_CELLS",
        "n_months_blocks": control_cells[0]["n_months"] if control_cells else None,
        "blocks_below_frozen_minimum": bool(control_cells and control_cells[0].get("insufficient_blocks")),
        "note": "Descriptive pooled outcome. NOT a validated edge and NOT a tradable return.",
    }]

    failures = {
        "severe_negative_h20": sum(1 for r in anchored
                                   if (r.get("fwd") or {}).get("h%d" % H_MAX, {}).get("net_ret_pct") is not None
                                   and r["fwd"]["h%d" % H_MAX]["net_ret_pct"] < -10.0),
        "negative_h20": sum(1 for r in anchored
                            if (r.get("fwd") or {}).get("h%d" % H_MAX, {}).get("net_ret_pct") is not None
                            and r["fwd"]["h%d" % H_MAX]["net_ret_pct"] < 0.0),
        "source_ed_low_broken": sum(1 for r in anchored if r.get("ed_low_broken") is True),
        "definition": "severe_negative_h20 = net forward return below -10%% at h=%d; "
                      "these are counted and kept, never dropped as outliers." % H_MAX,
    }

    return {
        "schema_version": "s58-ep-casebook/1.0",
        "separation_rule": ("Source topics/heuristics/claims/editorial extensions and the tested "
                            "edge are separate objects. A source claim is NEVER promoted by being "
                            "bucketed here; a tested cell is NEVER described as a source claim."),
        "tested_edge": {"tests": tests, "controls": controls,
                        "forward_curve_net_ret_pct": horizon},
        "source_side": {
            "numeric_heuristics_and_claims": source_items,
            "ep_family_topics": fam_state,
            "common_misconceptions": kb.get("common_misconceptions", []),
            "what_not_to_infer": kb.get("what_not_to_infer", []),
            "source_tensions": kb.get("source_tensions_and_evolution", []),
        },
        "failure_cases": failures,
        "labels_summary": {
            "tested": sum(1 for s in source_items if s["label"].startswith(("TESTED", "PARTIALLY"))),
            "not_tested": sum(1 for s in source_items if s["label"].startswith("NOT TESTED")),
        },
    }


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main():
    if not os.path.exists(EP_JSONL) or not os.path.exists(KB_PATH):
        print("FAIL-CLOSED: missing EP source or knowledge base.", file=sys.stderr)
        return 2
    for bad in FORBIDDEN_INPUT_SUBSTRINGS:
        if bad in EP_JSONL or bad in EP_META or bad in KB_PATH:
            print("FAIL-CLOSED: an illustrative-preview artifact is wired as an input.", file=sys.stderr)
            return 2

    print("# s58_ep_outcome_research - frozen protocol runner")
    print("  engine tag : %s" % ENGINE_TAG)

    rows = load_ep_rows()
    kb = json.load(open(KB_PATH, encoding="utf-8"))
    meta = json.load(open(EP_META, encoding="utf-8"))

    print("  loading canonical tape (%d sessions) ..." % SESSIONS_LOADED)
    days, series = btm.load_canonical_data(SESSIONS_LOADED)
    print("  tape sessions %d  %s .. %s   symbols %d"
          % (len(days), days[0], days[-1], len(series)))

    u = build_universe(rows, days, series)
    anchored = [r for r in u["events"] if r.get("status") == "ANCHORED"]
    complete = [r for r in anchored if not r.get("censored")]
    print("  events %d -> anchored %d  complete-h%d %d  censored %d  no-series %d  no-reaction %d"
          % (u["events_total"], u["anchor_found"], H_MAX, len(complete),
             u["censored_h20"], u["no_price_series"], u["untriggered_no_reaction_session"]))

    ep_days = sorted({_d(r["filing_day"]) for r in rows})
    has_disc = ep_days[0] <= _d(DISC_END)
    has_val = ep_days[-1] >= _d(VAL_START)

    control_cells = build_cells(anchored, lambda r: "all")
    family_cells = {dim: build_cells(anchored, KEYFNS[dim]) for _, dim, _ in TESTS}
    # ONE BH pass over every predeclared family cell (control excluded).
    apply_bh([c for cells in family_cells.values() for c in cells])
    # The control is reported with the same gates but never enters BH (it is the
    # pooled reference, not one of the predeclared alternatives).
    for c in control_cells:
        c["insufficient_n"] = c["n_events"] < MIN_EPISODES
        c["insufficient_blocks"] = c["n_months"] < MIN_BOOTSTRAP_BLOCKS
        c["bh_eligible"] = False
        c["p_approx"] = None
        c["p_rank"] = None
        c["bh_reject"] = False
        c["ci_weak_few_months"] = c["n_months"] < MIN_BOOTSTRAP_BLOCKS
        if c["insufficient_n"]:
            c["verdict"] = "INSUFFICIENT_N"
        elif c["insufficient_blocks"]:
            c["verdict"] = "INSUFFICIENT_BLOCKS"
        elif (c["ciLo_net_ret_pct"] or 0) > 0:
            c["verdict"] = "KEEP_UNADJUSTED"
        else:
            c["verdict"] = "REJECT"
        c["bh_verdict"] = c["verdict"]
    horizon = horizon_curve(anchored)
    top = [c["bucket"] for c in control_cells] or ["all"]
    stability = seed_stability(anchored, KEYFNS["timing_bucket"], ["After", "During"])

    cohort_months = len({r["month"] for r in anchored if r.get("month")})
    max_blocks = max([c["n_months"] for cells in family_cells.values() for c in cells] or [0])

    payload = {
        "schema_version": SCHEMA_VERSION,
        "node": "S-58",
        "phase": "G6",
        "engine_tag": ENGINE_TAG,
        "no_promotion": ("research evidence only; this file changes no gate, ranking, plan, "
                         "signal, family badge or trading math"),
        "reuse_manifest": {
            "price_tape": "build_theme_matrix.load_canonical_data (canonical bhavcopy reader)",
            "ci_machinery": "build_edge_table_v2.compute_block_bootstrap (imported)",
            "keep_rule": "lab_harness DEFAULT_MIN_EPISODES=%d DEFAULT_FDR_Q=%s VAL_START=%s"
                         % (MIN_EPISODES, FDR_Q, VAL_START),
            "pvalue_and_bh": "lab_harness.approx_pvalue / bh_correct (imported)",
            "parallel_backtester_built": False,
            "engine_net_r_used": False,
            "keep_rule_reused_as": ("SHAPE ONLY, on net forward %% return rather than engine net_r "
                                    "- declared, not an equivalence"),
        },
        "protocol": {
            "frozen_before_outcomes": True,
            "h_max_sessions": H_MAX,
            "pre_window_sessions": PRE_WINDOW,
            "min_episodes": MIN_EPISODES,
            "min_bootstrap_blocks": MIN_BOOTSTRAP_BLOCKS,
            "fdr_q": FDR_Q,
            "ci_seed": CI_SEED,
            "ci_seed_scan": list(CI_SEEDS_SCAN),
            "ci_block": "calendar month (as the engine does)",
            "round_trip_cost_frac": ROUND_TRIP_COST_FRAC,
            "cost_source": "design/data/EDGE_TABLE_V2_COST_LADDER_2026-10-04.json split block",
            "anchor_rules": ANCHOR_RULES,
            "metric_defs": METRIC_DEFS,
            "entry_reference": ("reaction-session close; DESCRIPTIVE anchor only. No admitted source "
                                "supplies a trigger price or trigger time, so no entry rule is "
                                "simulated and every trigger-based method is 'Not tested'."),
            "circuit": ("NOT COMPUTABLE from the canonical tape (no circuit-limit field); recorded "
                        "as a limitation rather than estimated"),
            "no_fill_rule": ("events with no price series, no reaction session or a non-positive "
                             "anchor close are EXCLUDED with a reason; censored events at the tape "
                             "end are CENSORED. None is scored as zero and none is silently dropped."),
            "holdout": ("NONE POSSIBLE - see limitations.holdout_impossible"),
            "multiple_tests": ("BH q=%s over the %d predeclared families, %d cells total"
                              % (FDR_Q, len(TESTS), sum(len(v) for v in family_cells.values()))),
            "regime": ("NOT TESTED - no admitted regime series joins these events at the reaction "
                       "session in this run; recorded as a limitation, not estimated"),
        },
        "inputs": {
            "ep_earnings_jsonl": {"path": EP_JSONL, "sha256": _sha256(EP_JSONL),
                                  "rows": len(rows)},
            "ep_earnings_meta": {"path": EP_META, "sha256": _sha256(EP_META),
                                 "window": meta.get("window"),
                                 "source_captured_at": meta.get("source_captured_at"),
                                 "omitted_fields_note": meta.get("note")},
            "knowledge_base": {"path": KB_PATH, "sha256": _sha256(KB_PATH),
                               "bytes": os.path.getsize(KB_PATH)},
            "tape": {"sessions": len(days), "first": days[0].isoformat(),
                     "last": days[-1].isoformat(), "symbols": len(series),
                     "loaded_sessions_requested": SESSIONS_LOADED},
            "illustrative_preview_artifacts_used_as_data": False,
        },
        "cohort": {
            "events_total": u["events_total"],
            "independent_symbols_total": len(u["independent_symbols_total"]),
            "events_anchored": u["anchor_found"],
            "independent_symbols_anchored": len(u["independent_symbols_anchored"]),
            "events_excluded_no_price_series": u["no_price_series"],
            "events_excluded_no_reaction_session": u["untriggered_no_reaction_session"],
            "events_untriggered": u["untriggered_no_reaction_session"],
            "events_censored_at_tape_end": u["censored_h20"],
            "events_complete_h20": u["complete_h20"],
            "event_window": [ep_days[0].isoformat(), ep_days[-1].isoformat()],
            "event_window_distinct_filing_days": len(ep_days),
            "in_discovery_split": has_disc,
            "in_validation_split": has_val,
        },
        "control": control_cells,
        "families": [{"id": tid, "dimension": dim, "description": desc,
                      "cells": family_cells[dim]} for tid, dim, desc in TESTS],
        "forward_curve_net_ret_pct": horizon,
        "seed_stability": stability,
        "failures": {
            "events_with_negative_h%d" % H_MAX: sum(
                1 for r in anchored
                if (r.get("fwd") or {}).get("h%d" % H_MAX, {}).get("net_ret_pct") is not None
                and r["fwd"]["h%d" % H_MAX]["net_ret_pct"] < 0.0),
            "events_below_minus_10pct_h%d" % H_MAX: sum(
                1 for r in anchored
                if (r.get("fwd") or {}).get("h%d" % H_MAX, {}).get("net_ret_pct") is not None
                and r["fwd"]["h%d" % H_MAX]["net_ret_pct"] < -10.0),
            # One row per EVENT, not per event x horizon sample. The previous
                        # revision counted (event, horizon) pairs but named the field
                        # "events_with_...", so it reported 5118 where the true event
                        # count is 496. Every counter below is emitted twice: once over
                        # the FULL 1..H_MAX curve the runner holds in memory, and once
                        # over the SAMPLED horizons the sidecar stores. Only the sampled
                        # variants are re-derivable from the written artifact, so the
                        # names carry their basis explicitly.
                        "events_with_mae_below_minus_10pct_any_h": sum(
                            1 for r in anchored
                            if any(isinstance(v, dict) and v.get("mae_pct") is not None
                                   and v["mae_pct"] < -10.0 for v in (r.get("fwd") or {}).values())),
                        "events_with_mae_below_minus_10pct_any_h_sidecar_basis": sum(
                            1 for r in anchored
                            if any(isinstance(r.get("fwd", {}).get("h%d" % h), dict)
                                   and r["fwd"]["h%d" % h].get("mae_pct") is not None
                                   and r["fwd"]["h%d" % h]["mae_pct"] < -10.0 for h in SIDECAR_H)),
                        "horizon_paths_with_mae_below_minus_10pct_any_h": sum(
                            1 for r in anchored for v in (r.get("fwd") or {}).values()
                            if isinstance(v, dict) and v.get("mae_pct") is not None
                            and v["mae_pct"] < -10.0),
                        "horizon_paths_with_mae_below_minus_10pct_any_h_sidecar_basis": sum(
                            1 for r in anchored for h in SIDECAR_H
                            if isinstance(r.get("fwd", {}).get("h%d" % h), dict)
                            and r["fwd"]["h%d" % h].get("mae_pct") is not None
                            and r["fwd"]["h%d" % h]["mae_pct"] < -10.0),
                        "counter_basis": {
                                        "full_curve": "all horizons h1..h%d as held by the runner" % H_MAX,
                                        "sidecar_basis": "sampled horizons %s, the only basis an outside "
                                                         "reader can re-derive from ep_event_records.jsonl"
                                                         % (list(SIDECAR_H),),
                                        "sidecar_horizons": list(SIDECAR_H),
                                    },
                        "kept_not_dropped": True,
        },
    }

    # Named limitations - the done_condition demands insufficient data produce a
    # NAMED limitation, not a validation.
    all_cells = [c for cells in family_cells.values() for c in cells]
    insuf = [c["bucket"] for c in all_cells
             if str(c["verdict"]).startswith("INSUFFICIENT")]
    n_blocks_fail = sum(1 for c in all_cells if c.get("insufficient_blocks"))
    n_n_fail = sum(1 for c in all_cells if c.get("insufficient_n"))
    payload["limitations"] = [
        {"id": "L1_holdout_impossible",
         "statement": ("No holdout exists. Every admitted EP event falls in %s..%s, entirely inside "
                       "the frozen validation split (%s -> cutoff). There are zero discovery-era EP "
                       "events, so no out-of-sample confirmation is possible for any cell."
                       % (ep_days[0].isoformat(), ep_days[-1].isoformat(), VAL_START)),
         "consequence": "Every bucket verdict is INSUFFICIENT or, if n>=250, a validation-split "
                        "observation only. None may be called validated."},
        {"id": "L2_single_quarter_no_cycles",
         "statement": ("The admitted window is one quarter across %d distinct filing days. Market "
                       "cycles (source claim '3-8 quarters'), multi-year frequency claims and any "
                       "era-consistency test are unobservable." % len(ep_days)),
         "consequence": "No era-consistency or regime interaction may be claimed."},
        {"id": "L3_no_intraday",
         "statement": "No intraday tape is admitted. Trigger times, opening-range 30s/1m/3m/5m "
                      "breaks and the source's '09:45-10:00 feedback' heuristic are NOT testable.",
         "consequence": "All day-zero execution methods remain 'Not tested'."},
        {"id": "L4_no_entry_rule",
         "statement": "Outcomes are anchored on the reaction-session close. That is a descriptive "
                      "price anchor, not an executable entry.",
         "consequence": "No cell is a tradable return; MAE/MFE describe the path, not a position."},
        {"id": "L5_source_labels_not_ground_truth",
         "statement": ("The source's own post_earnings_pct has no fixed horizon in the tape "
                       "(best-fitting a single horizon reproduces at most a minority of rows at a "
                       "material median absolute error), so it is recorded but never used as an "
                       "outcome ground truth or a cross-check."),
         "consequence": "Source outcome fields cannot validate or refute the tape outcomes."},
        {"id": "L6_no_circuit_no_regime",
         "statement": ("Circuit room and a regime series do not join these events at the reaction "
                       "session in this run."),
         "consequence": "Circuit-limited and regime-conditional EP behaviour stays NOT TESTED."},
        {"id": "L7_insufficient_cells",
         "statement": ("%d of %d predeclared cells fail a frozen sufficiency gate: %d on "
                       "min_episodes=%d, %d on min_bootstrap_blocks=%d."
                       % (len(insuf), len(all_cells), n_n_fail, MIN_EPISODES,
                          n_blocks_fail, MIN_BOOTSTRAP_BLOCKS)),
         "consequence": "Those cells produce a named limitation, never a validation."},
        {"id": "L8_block_count_forbids_any_keep",
         "statement": ("The admitted EP window spans %d calendar months, so every cell carries "
                       "at most %d month-blocks against a frozen minimum of %d. The engine's "
                       "month-block bootstrap cannot support a confidence interval at that "
                       "block count: in an earlier run of this same file, ciLo>0 fired on 11 "
                       "cells purely because the block count was tiny. Those 11 KEEPs were an "
                       "artifact and were withdrawn."
                       % (cohort_months, max_blocks, MIN_BOOTSTRAP_BLOCKS)),
         "consequence": ("No cell can reach a KEEP verdict in this run. The honest outcome is "
                        "INSUFFICIENT BLOCKS across the board, not a validated EP edge.")},
    ]

    payload["bottom_line"] = {
        "tested_edge_found": any(c["verdict"] == "KEEP" for c in all_cells),
        "cells_kipped": sum(1 for c in all_cells if c["verdict"] == "KEEP"),
        "cells_insufficient": len(insuf),
        "cells_insufficient_n": n_n_fail,
        "cells_insufficient_blocks": n_blocks_fail,
        "cells_reject": sum(1 for c in all_cells if c["verdict"] == "REJECT"),
        "bh_passed": sum(1 for c in all_cells if c.get("bh_reject")),
        "bh_eligible_cells": sum(1 for c in all_cells if c.get("bh_eligible")),
        "statement": ("The predeclared EP alternatives were run on the corrected engine's tape and "
                      "the honest result is INSUFFICIENT DATA, recorded as named limitations "
                      "L1..%s. No source claim is validated, no trading math changed, no promotion."
                      % payload["limitations"][-1]["id"].split("_")[0]),
    }

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=1, ensure_ascii=False, sort_keys=True)
        fh.write("\n")

    # Event-level sidecar: the substrate the independent recomputation re-derives
    # every cell number from. Written last, sorted, no timestamps -> byte-stable.
    with open(EVENTS_JSONL, "w", encoding="utf-8") as fh:
        for rec in sorted(u["events"],
                          key=lambda r: (r["filing_day"], r["symbol"], r["status"])):
            row = {
                "symbol": rec["symbol"], "filing_day": rec["filing_day"],
                "status": rec["status"], "timing": rec["timing"],
                "quality": rec["quality"], "cap_type": rec["cap_type"],
                "illiquid": rec["illiquid"], "ed_low_broken": rec["ed_low_broken"],
                "gap_status_label": rec["gap_status_label"],
                "src_gap_pct": rec["src_gap_pct"],
                "reaction_day": rec.get("reaction_day"),
                "pre_ret_20": rec.get("pre_ret_20"),
                "horizon_available": rec.get("horizon_available"),
                "censored": bool(rec.get("censored")),
                "month": rec.get("month"),
                "fwd": {("h%d" % h): rec["fwd"].get("h%d" % h) for h in SIDECAR_H
                        if ("h%d" % h) in rec.get("fwd", {})},
            }
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")

    cb = build_casebook(u, control_cells, family_cells, horizon, kb)
    with open(CASEBOOK, "w", encoding="utf-8") as fh:
        json.dump(cb, fh, indent=1, ensure_ascii=False, sort_keys=True)
        fh.write("\n")

    print("  cells: KEEP=%d  INSUFFICIENT=%d"
          % (payload["bottom_line"]["cells_kipped"], len(insuf)))
    print("  limitations: %s" % ", ".join(x["id"] for x in payload["limitations"]))
    print("  casebook labels: tested/partial=%d  not tested=%d"
          % (cb["labels_summary"]["tested"], cb["labels_summary"]["not_tested"]))
    print("wrote %s" % OUT_JSON)
    print("wrote %s" % CASEBOOK)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())