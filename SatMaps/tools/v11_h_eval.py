# tools/v11_h_eval.py - V11: frozen H1-H7 conjunction evaluation.
#
#   py tools/v11_h_eval.py
#
# Executes design/PROTOCOL_V11_H1_H7_20260920.md (frozen + PRE-RUN CORRECTION 1).
# Sensor logic is IMPORTED from the frozen V08/V09/V10 tools - no sensor formula
# or constant is copied here (protocol execution-order rule 3). H6 coverage runs
# BEFORE any evaluation (protocol rule 2).
#
# Runner-owned primitives declared by the protocol (not sensor copies): the
# event-slicing to availability-time t, ATR14 as the simple mean of true ranges
# ending at t (R denominator), Donchian-20 pivot, ADTV20 in Rs crore, bootstrap
# CI (seed 42, 1000 resamples), and the verdict rule.
import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, ".."))
sys.path.insert(0, HERE)

from build_theme_matrix import load_canonical_data  # noqa: E402
from v08_coil_composite import coil_composite  # frozen V08 sensor
from v09_accum_eval import evaluate_symbol as v09_evaluate  # frozen V09 sensor
from v10_range_eval import adrmax_thrust as v10_thrust  # V10 sensor
# NOTE (2026-09-20, attr …-179): the sensor was re-pinned to the TV-parity spec (N=365, top
# decile of bullish-day ranges, percent of previous close). Re-running this evaluator now
# changes every per-event thrust flag vs the ledgered EXP-H2-V1 run (thrust is far rarer
# under the parity spec) - re-run only with the owner gate; the ledgered result stays the
# record until then.
from experiment_ledger import load as ledger_load, append as ledger_append, save as ledger_save  # noqa: E402

ATTR = "attr-satmaps-v11-h-eval-20260920-136"
OUT = Path(ROOT) / "design" / "data" / "v11_h_evaluation.json"
REPORT = Path(ROOT) / "design" / "REPORT_V11_H_EVAL_20260920.md"
EVIDENCE_DIR = Path(ROOT).parent / "data" / "reference" / "chartsmaze_evidence"

# Frozen protocol constants (quoted from PROTOCOL_V11_H1_H7_20260920.md, incl.
# PRE-RUN CORRECTION 1; not derived here)
HORIZON = 10
FLOOR = 30
COILED = 30.0        # correction 1: lower = more coiled; coiled arm is COIL <= 30
STREAK_ARM = 3       # H5: streak >= 3
STREAK_LOW = 1       # H5: streak <= 1
WARMUP = 30          # max sensor warmup across frozen sensors (protocol: >= 25)
ATR_N = 14
PIVOT_N = 20
ADTV_FLOOR_CR = 2.0  # H7 liquidity band
BOOT_N = 1000
BOOT_SEED = 42


def atr14(highs, lows, closes, t):
    trs = []
    for j in range(t - ATR_N + 1, t + 1):
        if j < 1:
            return None
        h, l, pc = highs[j], lows[j], closes[j - 1]
        if None in (h, l, pc):
            return None
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    return float(np.mean(trs)) if trs else None


def bootstrap_ci(arm_rs, comp_rs):
    rng = np.random.default_rng(BOOT_SEED)
    a = np.asarray(arm_rs, dtype=float)
    c = np.asarray(comp_rs, dtype=float)
    diffs = np.empty(BOOT_N)
    for k in range(BOOT_N):
        am = np.median(a[rng.integers(0, len(a), len(a))])
        cm = np.median(c[rng.integers(0, len(c), len(c))])
        diffs[k] = am - cm
    return [round(float(np.percentile(diffs, 2.5)), 3),
            round(float(np.percentile(diffs, 97.5)), 3)]


def verdict(n_arm, ci):
    if n_arm < FLOOR:
        return "INSUFFICIENT", f"floor: {n_arm} < {FLOOR} events"
    if ci is None:
        return "INSUFFICIENT", "no comparison possible"
    lo, hi = ci
    if lo > 0:
        return "APPROVED", "95% CI excludes 0 on the positive side"
    if hi < 0:
        return "REJECTED", "95% CI excludes 0 on the negative side"
    return "INSUFFICIENT", "CI straddles 0"


def h6_coverage_check():
    """Acceptance 2: point-in-time fundamental source coverage, checked FIRST."""
    idx_path = EVIDENCE_DIR / "index.json"
    datasets, fundamental_hits = [], []
    if idx_path.exists():
        idx = json.loads(idx_path.read_text(encoding="utf-8"))
        ds = idx.get("datasets", {})
        names = list(ds.keys()) if isinstance(ds, dict) else list(ds)
        for name in names:
            if name:
                datasets.append(name)
                low = name.lower()
                if any(k in low for k in ("eps", "sales", "quarterly", "result",
                                          "fundamental", "financial")):
                    fundamental_hits.append(name)
    # earnings_events holds announcement DATES only, not EPS/sales values
    return {
        "datasets_found": len(datasets),
        "fundamental_datasets": fundamental_hits,
        "verdict": "INSUFFICIENT-SOURCE" if not fundamental_hits else "SOURCE-PRESENT",
        "note": "chartsmaze store carries surveillance/deals/scanner price datasets "
                "only; earnings_events carries announcement dates, not EPS/sales "
                "values with publication timestamps; no PIT fundamental source exists",
        "inventory": sorted(datasets)[:40],
    }


def main():
    print(ATTR)
    h6 = h6_coverage_check()
    print(f"  H6 coverage check FIRST: {h6['verdict']} "
          f"({h6['datasets_found']} datasets, fundamental hits: {h6['fundamental_datasets']})")

    dates, by_sym = load_canonical_data(253)
    raw = (Path(ROOT) / "design" / "prototype" / "rts_data.js").read_text(encoding="utf-8")
    js = raw[raw.index("window.RTS = ") + len("window.RTS = "):].rstrip().rstrip(";")
    D = json.loads(js)
    cohort = [u["symbol"] for u in D["units"]]
    regime_by_session = {r["session"]: r["regime"] for r in D.get("regime_series", [])}

    events = []
    for sym in cohort:
        s = by_sym.get(sym)
        if not s or len(s["dates"]) < WARMUP + HORIZON + 1:
            continue
        n = len(s["dates"])
        for t in range(WARMUP, n - HORIZON):
            sl = {k: s[k][:t + 1] for k in s}
            coil_rec = coil_composite(sl["highs"], sl["lows"], sl["closes"],
                                      sl["opens"], sl["volumes"])
            v09 = v09_evaluate(sym, sl)
            thr = v10_thrust(sl)
            a = atr14(sl["highs"], sl["lows"], sl["closes"], t)
            if coil_rec is None or not v09.get("available") or a in (None, 0):
                continue
            pivot = max(x for x in sl["highs"][t - PIVOT_N + 1:t + 1] if x is not None)
            close = sl["closes"][t]
            sess = sl["dates"][t]
            sess_iso = sess.isoformat() if hasattr(sess, "isoformat") else str(sess)
            regime = None
            for back in range(10):
                regime = regime_by_session.get(
                    (sl["dates"][t - back].isoformat()
                     if hasattr(sl["dates"][t - back], "isoformat")
                     else str(sl["dates"][t - back])))
                if regime:
                    break
            r_fwd = (s["closes"][t + HORIZON] - close) / a  # outcome reads the full series
            events.append({
                "symbol": sym, "t": t, "session": sess_iso,
                "coil": coil_rec["coil"], "rmv": coil_rec["rmv"],
                "tight": coil_rec["tight"],
                "accum_score": v09.get("activity_score"),
                "streak": v09.get("streak_5d"),
                "thrust": bool(thr.get("thrust_range")),
                "nearpivot": bool(close >= pivot - a),
                "atr": round(a, 3),
                "adtv_cr": round(float(np.mean(
                    [c * v for c, v in zip(sl["closes"][t - 19:t + 1],
                                           sl["volumes"][t - 19:t + 1])])) / 1e7, 2),
                "regime": regime,
                "stage": "absent",  # protocol enum value: no PIT stage source exists
                "r": round(float(r_fwd), 3),
            })

    arm = lambda pred: [e["r"] for e in events if pred(e)]
    cnt = lambda pred: sum(1 for e in events if pred(e))
    med = lambda xs: round(float(np.median(xs)), 3) if len(xs) else None
    results = {}

    def evaluate(hid, arm_pred, comp_preds, complement_pred, corr=False):
        a_rs = arm(arm_pred)
        c_best, c_best_med = None, None
        for name, cp in comp_preds.items():
            m = med(arm(cp))
            if m is not None and (c_best_med is None or m > c_best_med):
                c_best, c_best_med = name, m
        comp_rs = arm(complement_pred) if complement_pred else []
        ci = bootstrap_ci(a_rs, comp_rs) if len(a_rs) >= 5 and len(comp_rs) >= 5 else None
        v, why = verdict(len(a_rs), ci)
        inc = (round(med(a_rs) - c_best_med, 3)
               if (med(a_rs) is not None and c_best_med is not None) else None)
        entry = {
            "n_arm": len(a_rs), "median_r_arm": med(a_rs),
            "best_component": c_best, "median_r_best_component": c_best_med,
            "increment_vs_best_component": inc,
            "n_complement": len(comp_rs), "median_r_complement": med(comp_rs),
            "ci95_increment_vs_complement": ci,
            "verdict": v, "reason": why,
        }
        if corr:
            coils = [e["coil"] for e in events if pred_key_ok(e)]
            rmvs = [e["rmv"] for e in events if pred_key_ok(e)]
            if len(coils) > 2:
                entry["spearman_coil_rmv"] = round(float(
                    __import__("pandas").Series(coils).corr(
                        __import__("pandas").Series(rmvs), method="spearman")), 3)
        results[hid] = entry
        print(f"  {hid}: {v} | n={len(a_rs)} medR={med(a_rs)} inc={inc} ci={ci}")
        return entry

    # placeholder key filter for the disclosed correlation (all events with sensors)
    pred_key_ok = lambda e: e.get("coil") is not None and e.get("rmv") is not None

    # H1 coil+accum conjunction - STAGE(t) = "absent" for every historical t
    # (protocol enum; no PIT stage source exists), so the arm admits zero events.
    evaluate("H1", lambda e: False,
             {"coil_only": lambda e: e["coil"] <= COILED,
              "accum_only": lambda e: e["streak"] >= 2,
              "stage_only": lambda e: False,
              "nearpivot_only": lambda e: e["nearpivot"]},
             complement_pred=lambda e: not (e["coil"] <= COILED and e["streak"] >= 2
                                            and e["stage"] == "forming" and e["nearpivot"]),
             corr=True)
    results["H1"]["stage_note"] = ("stage is 'absent' at every historical t (snapshots "
                                   "carry no lifecycle history) -> arm structurally empty")
    # H3 and H7 condition on H1's arm -> inherit INSUFFICIENT (protocol-faithful)
    results["H3"] = {"verdict": "INSUFFICIENT", "n_arm": 0,
                     "reason": "conditions on H1's arm, which is structurally empty "
                               "(no PIT stage source); regime split not computable"}
    results["H7"] = {"verdict": "INSUFFICIENT", "n_arm": 0,
                     "reason": "conditions on H1's arm, which is structurally empty "
                               "(no PIT stage source); liquidity split not computable"}

    # H2 thrust-on-coil: thrust at t AND coiled at t-1 (coil values lagged via prev_coil)
    prev_coil = {}
    for e in events:
        prev_coil[(e["symbol"], e["t"] + 1)] = e["coil"]

    def h2(e):
        c1 = prev_coil.get((e["symbol"], e["t"]))
        return e["thrust"] and c1 is not None and c1 <= COILED

    def h2_comp_thrust_only(e):
        c1 = prev_coil.get((e["symbol"], e["t"]))
        return e["thrust"] and (c1 is None or c1 > COILED)

    def h2_comp_coil_only(e):
        c1 = prev_coil.get((e["symbol"], e["t"]))
        return (not e["thrust"]) and c1 is not None and c1 <= COILED

    evaluate("H2", h2, {"thrust_only": h2_comp_thrust_only,
                        "coil_only": h2_comp_coil_only},
             complement_pred=lambda e: not h2(e), corr=True)

    # H4 base-quality gradient: tight vs loose within NEARPIVOT
    evaluate("H4", lambda e: e["tight"] and e["nearpivot"],
             {"nearpivot_only": lambda e: e["nearpivot"]},
             complement_pred=lambda e: e["nearpivot"] and not e["tight"], corr=True)

    # H5 streak persistence: streak >= 3 vs <= 1 within coiled subset
    evaluate("H5", lambda e: e["coil"] <= COILED and e["streak"] >= STREAK_ARM,
             {"coil_only": lambda e: e["coil"] <= COILED},
             complement_pred=lambda e: e["coil"] <= COILED and e["streak"] <= STREAK_LOW)

    # H6 verdict from the coverage check (acceptance 2)
    results["H6"] = {"verdict": h6["verdict"], "n_arm": 0,
                     "datasets_found": h6["datasets_found"],
                     "fundamental_datasets": h6["fundamental_datasets"],
                     "reason": "no point-in-time EPS/sales source with publication "
                               "timestamps; deferred experiment, no fabricated values, "
                               "does not block other hypotheses"}

    out = {
        "attribution_id": ATTR,
        "protocol": "design/PROTOCOL_V11_H1_H7_20260920.md (incl. PRE-RUN CORRECTION 1)",
        "events": len(events),
        "sessions_span": [events[0]["session"], events[-1]["session"]] if events else None,
        "cohort": len(cohort),
        "metric": f"median forward R over {HORIZON} sessions, ATR{ATR_N} denominator",
        "hypotheses": results,
        "note": "INSUFFICIENT is a result; rejected and insufficient remain visible "
                "(V11 acceptance 3); nothing here affects production (acceptance 4)",
    }
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str) + "\n",
                   encoding="utf-8")

    # ledger: one experiment per hypothesis with its verdict (acceptance 4)
    d = ledger_load()
    known = {e.get("experiment_id") for e in d["entries"]}
    for hid, res in results.items():
        eid = f"EXP-{hid.upper()}-V1"
        if eid in known:
            continue
        ledger_append(d, {
            "experiment_id": eid,
            "title": f"V11 frozen hypothesis {hid}",
            "formula_ref": "design/PROTOCOL_V11_H1_H7_20260920.md",
            "code": "tools/v11_h_eval.py",
            "sources": ["canonical bhavcopy via frozen V08-V10 sensors"],
            "cohort": "frozen 32", "splits": "regime/liquidity where protocol requires",
            "horizon": f"{HORIZON} sessions", "costs": "none (ATR-relative R)",
            "metrics": {k: res.get(k) for k in ("n_arm", "median_r_arm",
                        "increment_vs_best_component", "ci95_increment_vs_complement")
                        if res.get(k) is not None},
            "status": res["verdict"],
            "decision_note": res.get("reason", ""),
            "review_state": "REVIEWED", "reveal_state": None,
        })
    ledger_save(d)

    print(f"  events {out['events']} span {out['sessions_span']}")
    print(f"  verdicts: " + ", ".join(f"{h}={r['verdict']}" for h, r in results.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
