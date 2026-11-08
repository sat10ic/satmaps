# tools/build_rts_metrics.py - emit design/prototype/rts_metrics.js for the RTS cohort.
# Attribution-ID: attr-satmaps-rts-metrics-20260920-158
#
#   "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/build_rts_metrics.py
#
# Deterministic: two runs over the same store produce byte-identical output.
# Every metric is UNCALIBRATED except adrmax, which cites the existing experiment
# EXP-THRUST-ADRMAX-V1 (EXPERIMENTAL) via tools/v10_range_eval.py, and the RMV block,
# which reuses build_theme_matrix.compute_rmv (EXP-BASE-RMV-V1) exactly as
# tools/build_rts_histories.py:100 calls it. Nothing here is a trigger; composites stay
# display-only and H2 stays the only APPROVED edge.
#
# adrmax is the owner-approved TV-PARITY readout (pinned 2026-09-20): PERCENT of the
# previous close, N=365 sessions of the SYMBOL's own bars INCLUDING today, top decile of
# green-session range pcts, green = close > previous close. Anchor on the bhavcopy store,
# NDRAUTO: 15.61 through 2025-06-27 (TV read 15.57 that day) and 10.45 at 2026-09-18.
# adrmaxPct is kept as an ALIAS of adrmax (it used to divide a points value by the close;
# both are percent now) and rangeVsAdrMax = today's range pct / adrmax. The store is loaded
# over its newest generation (v10_range_eval.ADRMAX_HISTORY) so established names clear the
# 365-bar window; short histories fall back to min(365, available) inside the sensor.
#
# Phase 3b (owner amendment 2026-09-20): per symbol the last RMV_WINDOW store sessions are
# emitted as rmvByDate {date: {v, state}} plus rmvMarkers (state-change crossings entering
# TIGHT <=15 / ULTRA <=10) and rmvTightest (window minimum). These feed discrete event tags
# on the dossier pane - no continuous overlay, and ADRMax/Chop stay numbers-only.
#
# V30 (attr-satmaps-v30-20260921-192): the extension-risk lens (display + exit-side, STAGE 1).
# tools/v30_extension_eval.py computes avwap_extension_adr / adrs_from_ema21 / run_adrs_10 /
# up_close_streak + the LOW/ELEVATED/HIGH stretch state over the frozen stores the desk already
# draws (the drawn E2 anchored AVWAP, the pane OHLC, the desk's own adr20) and its metadata block
# is carried here as extensionLens. EXPERIMENTAL/UNCALIBRATED, every threshold a parameter, gaps
# null with a reason. The lens is NEVER a discovery filter and never a chart overlay: no rank,
# filter, verdict, eligibility or sizing path reads it (promotion bar recorded in the payload).
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent))
sys.path.insert(0, str(ROOT / "tools"))

from build_theme_matrix import load_canonical_data, compute_rmv  # noqa: E402
from build_rts_histories import COHORT  # noqa: E402  (the frozen 32-name cohort)
import metric_sensors as ms  # noqa: E402
from v10_range_eval import ADRMAX_HISTORY  # noqa: E402  (store load for the 365-session window)
import v30_extension_eval as ext  # noqa: E402  (the V30 lens: one definition, never restated)

ATTR = "attr-satmaps-rts-metrics-20260920-158"
NOTE = ("UNCALIBRATED reconstructions over pure OHLCV; adrmax imports "
        "EXP-THRUST-ADRMAX-V1 (EXPERIMENTAL) from tools/v10_range_eval.py as the TV-parity "
        "PERCENT (N=365 sessions incl. today, top decile of green-session range pcts "
        "(high-low)/previous_close*100, green = close > previous close; anchor NDRAUTO "
        "2025-06-27 15.61 vs TV 15.57 and 2026-09-18 10.45), so adrmaxPct is an alias of "
        "adrmax (units changed points->percent for TV parity) and rangeVsAdrMax = today's "
        "range pct / adrmax; the RMV block "
        "reuses build_theme_matrix.compute_rmv (EXP-BASE-RMV-V1, EXPERIMENTAL). "
        "Numbers only - nothing here is a trigger; null says unknown and is never smoothed.")

# The RMV pane window: the last RMV_WINDOW store sessions, matching the frozen OHLC pane.
# RMV_COMPUTE_SPAN gives the warmup the state walk needs before the window opens.
RMV_WINDOW = 33
RMV_COMPUTE_SPAN = 40
RMV_ULTRA = 10.0
RMV_TIGHT = 15.0


def rmv_state(v):
    """Same thresholds as V18 (rmv.is_tight / is_ultra). None -> LOOSE, never smoothed."""
    if v is None:
        return "LOOSE"
    if v <= RMV_ULTRA:
        return "ULTRA"
    if v <= RMV_TIGHT:
        return "TIGHT"
    return "LOOSE"


def rmv_block(s, window_dates):
    """RMV event annotations for the pane window. compute_rmv is imported - never re-derived."""
    h, l, c = s["highs"], s["lows"], s["closes"]
    n = len(c)
    vals = {}
    for i in range(max(0, n - RMV_COMPUTE_SPAN), n):
        v, _tight = compute_rmv(h[:i + 1], l[:i + 1], c[:i + 1], period=5)
        vals[str(s["dates"][i])] = v
    win = [(d, vals.get(d)) for d in window_dates]
    by_date = {}
    for d, v in win:
        if v is None:
            continue  # warmup/gap: omitted with reason, never filled
        by_date[d] = {"v": v, "state": rmv_state(v)}
    markers = []
    for k in range(1, len(win)):
        d, v = win[k]
        st = rmv_state(v)
        # a crossing needs a predecessor inside the window: the first window bar cannot cross
        if v is not None and st != "LOOSE" and st != rmv_state(win[k - 1][1]):
            markers.append({"date": d, "v": v, "state": st})
    nn = [(d, v) for d, v in win if v is not None]
    tightest = None
    if nn:
        d, v = min(nn, key=lambda x: x[1])  # first minimum on ties: deterministic
        tightest = {"date": d, "v": v}
    return {"rmvByDate": by_date, "rmvMarkers": markers, "rmvTightest": tightest}


def build():
    # full-history load: the ADRMAX window counts the SYMBOL's own bars, so a 365-bar window
    # needs more store sessions than 365 (see v10_range_eval.ADRMAX_HISTORY)
    all_dates, series = load_canonical_data(ADRMAX_HISTORY)
    window_dates = [str(d) for d in all_dates[-RMV_WINDOW:]]
    # V30: the extension lens over the frozen stores the desk draws. One definition, imported.
    ext_payload = ext.build()
    ext_syms = ext_payload["symbols"]
    out = {
        "attribution_id": ATTR,
        "asof": "2026-09-18",
        "note": NOTE,
        "rmvWindow": {"sessions": RMV_WINDOW, "first": window_dates[0], "last": window_dates[-1],
                      "rule": "state v<=10 ULTRA, v<=15 TIGHT, else LOOSE; markers are state-change "
                              "crossings inside this window (first bar entering a state)"},
        "symbols": {},
        "missing": [],
    }
    for sym in COHORT:
        s = series.get(sym)
        if not s or not s.get("closes"):
            out["missing"].append({"symbol": sym, "reason": "no canonical series in the store"})
            continue
        h, l, c, o = s["highs"], s["lows"], s["closes"], s["opens"]
        thr = ms.adrmax_thrust(s)
        am = thr.get("adrmax")                      # percent of the previous close (TV parity)
        today_range_pct = thr.get("today_range")    # same unit, straight from the sensor
        ti = ms.trend_intensity(c) or {}
        pu = ms.prior_up_move(o, h, l, c) or {}
        rmv = rmv_block(s, window_dates)
        row = {
            "adrmax": am,
            "adrmaxPct": am,  # alias: adrmax itself is percent now (TV parity, was points)
            "rangeVsAdrMax": ms.range_vs_adrmax(today_range_pct, am),
            "thrustRange": thr.get("thrust_range"),
            "atrMult50": ms.atr_mult_from_50ma(h, l, c),
            "chop": ms.chop_score(o, h, l, c),
            "vscr": ms.vscr(s["volumes"], c),
            "tiRatio": ti.get("ratio"),
            "tiScalar": ti.get("scalar"),
            "tiRegime": ti.get("regime"),
            "priorUpPct": pu.get("priorUpPct"),
            "greenCount": pu.get("greenCount"),
            "pullbackPct": pu.get("pullbackPct"),
            "lodDist": ms.lod_dist(h, l, c),
            "rmvByDate": rmv["rmvByDate"],
            "rmvMarkers": rmv["rmvMarkers"],
            "rmvTightest": rmv["rmvTightest"],
        }
        # V30 extension lens: appended AFTER the frozen keys so the pre-existing payload stays
        # byte-compatible; a name the lens cannot score carries nulls WITH its reasons.
        ex = ext_syms.get(sym)
        if ex is None:
            row.update({"avwap_extension_adr": None, "adrs_from_ema21": None, "run_adrs_10": None,
                        "up_close_streak": None, "stretch_state": None,
                        "stretch_na": {"all": "name absent from the V30 extension eval (frozen pane "
                                              "stores) - no axis computed, nothing imputed"}})
        else:
            row.update({k: ex[k] for k in ("avwap_extension_adr", "adrs_from_ema21", "run_adrs_10",
                                           "up_close_streak", "stretch_state")})
            if ex.get("na"):
                row["stretch_na"] = ex["na"]
        out["symbols"][sym] = row
    # V30 metadata: the lens's own block, carried verbatim (tag, doctrine, promotion bar, params).
    out["extensionLens"] = {
        "attribution_id": ext.ATTR,
        "tag": ext_payload["tag"],
        "stage": ext_payload["stage"],
        "generated_by": ext_payload["generated_by"],
        "source_artifact": "design/data/v30_extension.json",
        "axes": ext_payload["axes"],
        "bucket_rule": ext_payload["bucket_rule"],
        "params": ext_payload["params"],
        "window": ext_payload["window"],
        "doctrine": ext_payload["doctrine"],
        "promotion_bar": ext_payload["promotion_bar"],
        "welent_record": ext_payload["welent_record"],
        "note": ("EXPERIMENTAL/UNCALIBRATED display-only read-out. Never a discovery filter, never "
                 "a chart overlay, never a trigger; no rank, filter, verdict, eligibility or sizing "
                 "path reads it. Gaps are null with a reason - never imputed."),
    }
    return out


def main():
    out = build()
    js = ("// GENERATED by tools/build_rts_metrics.py - do not edit.\n"
          "// attribution-id: " + ATTR + "\n"
          "// note: " + NOTE + "\n"
          "window.RTS_METRICS = " + json.dumps(out, separators=(",", ":"), ensure_ascii=False) + ";\n")
    path = ROOT / "design" / "prototype" / "rts_metrics.js"
    path.write_text(js, encoding="utf-8", newline="\n")
    thrust = sorted(k for k, v in out["symbols"].items() if v.get("thrustRange") is True)
    print("wrote design/prototype/rts_metrics.js %d bytes, %d symbols, missing %d"
          % (len(js), len(out["symbols"]), len(out["missing"])))
    print("thrustRange true: %d %s" % (len(thrust), thrust))
    if out["missing"]:
        for m in out["missing"]:
            print("  MISSING %s - %s" % (m["symbol"], m["reason"]))
    n_null = {}
    for v in out["symbols"].values():
        for k, x in v.items():
            if x is None:
                n_null[k] = n_null.get(k, 0) + 1
    print("null counts:", json.dumps(n_null, sort_keys=True))
    n_mark = sum(len(v["rmvMarkers"]) for v in out["symbols"].values())
    n_tight = sum(1 for v in out["symbols"].values() if v["rmvTightest"])
    print("rmv window %s..%s (%d sessions): %d markers over %d symbols, %d tightest readings"
          % (out["rmvWindow"]["first"], out["rmvWindow"]["last"], out["rmvWindow"]["sessions"],
             n_mark, len(out["symbols"]), n_tight))
    # V30 extension lens summary: counts only, and the states are UNCALIBRATED parameters.
    states = {}
    n_ext_null = 0
    for v in out["symbols"].values():
        if v.get("stretch_state") is None:
            n_ext_null += 1
        states[v.get("stretch_state") or "NULL"] = states.get(v.get("stretch_state") or "NULL", 0) + 1
    print("V30 extension lens (%s): states %s, %d names with a withheld state; promotion bar "
          "recorded, no rank/filter reads it" % (out["extensionLens"]["tag"],
                                                 json.dumps(states, sort_keys=True), n_ext_null))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
