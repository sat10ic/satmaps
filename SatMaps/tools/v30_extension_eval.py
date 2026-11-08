# tools/v30_extension_eval.py - V30 extension-risk lens (stage 1: display + exit-side only).
# Attribution-ID: attr-satmaps-v30-20260921-192
#
#   "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/v30_extension_eval.py
#   ... --check   -> recompute and assert the frozen design/data/v30_extension.json is byte-identical
#
# The lens the concepts-coverage review named as the #1 gap (the exit/ride half): how far a name
# is stretched from the anchors the desk ALREADY draws. It reuses the drawn primitives and never
# restates them:
#   * avwap_extension_adr - distance from the E2 anchored AVWAP (design/prototype/rts_events.js,
#     anchor EP reacting session -> IPO listing -> 40D cycle low; built by tools/build_rts_events.py)
#     in ADR units, the same primitive momentum_burst caps at max_avwap_extension_adr 3.0.
#   * adrs_from_ema21 - distance from EMA21 in ADR units (the owner's WELENT arithmetic:
#     "+12.0% above EMA21 = 2.2 ADR" = pct distance / ADR pct).
#   * run_adrs_10 - the 10-session run in ADR units.
#   * up_close_streak - consecutive closes above the previous close (the source's "7 of 8 green").
#
# EXPERIMENTAL / UNCALIBRATED. Every threshold below is a PARAMETER (R14) awaiting calibration,
# never a rule the builder invents; the promotion bar is recorded in the payload and NO rank,
# filter, verdict, sizing or discovery path reads any of this. A gap is null with a reason -
# never imputed, never smoothed, never zero-filled.
#
# Deterministic: pure functions over the frozen stores; two runs are byte-identical.
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTO = ROOT / "design" / "prototype"
OUT_JSON = ROOT / "design" / "data" / "v30_extension.json"
FROZEN_SESSION = (ROOT / "design" / "archive" / "v00a_astra_light_2026-09-19" /
                  "prototype" / "v00a_frozen_session.json")

ATTR = "attr-satmaps-v30-20260921-192"
TAG = "EXPERIMENTAL / UNCALIBRATED"

# ---- parameters (R14): UNCALIBRATED placeholders, set by calibration - never by the builder ----
# Distance thresholds are in ADR units (pct distance / adr20 pct). They are declared here so the
# bucket rule is auditable and so a later calibration changes ONE table, not a scattered rule.
PARAMS = {
    "adr_from_anchor_elevated": 1.5,
    "adr_from_anchor_high": 2.5,
    "run10_adr_elevated": 2.0,
    "run10_adr_high": 3.0,
    "up_close_streak_elevated": 5,
    "up_close_streak_high": 7,
    "ema_period": 21,
    "run_sessions": 10,
    "window_sessions": 33,      # the desk's own pane window (rts_ohlc.js)
}

# Bucket study (run 2026-09-21, attr-satmaps-v30-bucket-20260921-205; protocol
# design/PROTOCOL_V30_BUCKET_20260921.md predeclared): the bar's clause (1) was RUN against the
# frozen event store. Result recorded verbatim - LOW separates from BOTH extended buckets, but the
# monotone LOW >= ELEVATED >= HIGH ordering was NOT met (HIGH >= ELEVATED on both horizons), so
# clause (1) is NOT satisfied as stated and the tag stands. A revised bar (e.g. two-class LOW vs
# extended) would need a NEW predeclared study; nothing here changed the lens or its inputs.
BUCKET_STUDY = {
    "attribution_id": "attr-satmaps-v30-bucket-20260921-205",
    "protocol": "design/PROTOCOL_V30_BUCKET_20260921.md",
    "run": "2026-09-21",
    "population": {"events": 566592, "graded": 387460, "floor": 30,
                   "notes": "events 2024-01-01..2026-08-25; avwap axis null for 373,204 events "
                            "(EP anchor absent) - the other axes carry the state there"},
    "buckets": {
        "LOW": {"n": 298112, "+5d": {"win_rate": 49.0, "mean": 0.26}, "+10d": {"win_rate": 48.2, "mean": 0.3}},
        "ELEVATED": {"n": 42449, "+5d": {"win_rate": 46.0, "mean": -0.23}, "+10d": {"win_rate": 46.4, "mean": -0.28}},
        "HIGH": {"n": 46899, "+5d": {"win_rate": 46.9, "mean": -0.22}, "+10d": {"win_rate": 48.7, "mean": -0.02}},
    },
    "monotone_met": False,
    "reading": ("LOW vs extended separates (win 49.0% vs 46.0%/46.9% at +5d; mean +0.26% vs "
                "-0.23%/-0.22%); the ELEVATED->HIGH ordering is NOT monotone on either horizon, so "
                "bar clause (1) is not met as stated."),
}

# The bucket rule: HIGH when ANY axis reaches its HIGH parameter, else ELEVATED when any reaches
# its ELEVATED parameter, else LOW. An all-null row is null, never LOW by fiat.
DOCTRINE = (
    "STAGE 1 - display-only and exit-side: this lens is never a discovery filter and never a "
    "chart overlay. EP entries are extended by construction and the source's own staging trades "
    "the FIRST extension, so extension never hard-excludes a name (hiding kills the pullback-watch "
    "flow the EP first-pullback entry depends on). It is a moment-gate read-out (wait for pullback "
    "/ size down), not a name gate. No rank, filter, verdict, eligibility, sizing or confidence "
    "path reads it; every rendered value carries 'display-only, never a trigger'."
)
PROMOTION_BAR = (
    "Promotion (rank demotion or any entry_quality/ranking integration) requires ALL of: "
    "(1) a ledgered bucket study over the frozen event store (data/market/research/events) "
    "showing monotone degradation from LOW to ELEVATED to HIGH; (2) the recorded promotion-bar "
    "record with the experiment id; (3) the owner gate. Only VALIDATED_PRODUCTION_RULE may rank "
    "or filter. NOT part of this slice: this slice writes no ledger entry and changes no rank."
)
WELENT_NOTE = (
    "Owner observation 2026-09-20 (WELENT): a strength-only rank can present an extended name as "
    "actionable. Recorded owner figures: +12.0% above EMA21 = 2.2 ADR, +22.6% above EMA50, "
    "+47.8% off the 40D low, close +17.7% above its EP AVWAP, ED low broken 2026-08-05, quality "
    "Weak. This builder recomputes the axes over the frozen stores with the desk's own adr20 "
    "(the T2 field): the ADR-unit figure therefore differs from the owner's record (a different "
    "ADR basis); the pct distances are reproduced."
)


def _read_window_var(path, var):
    text = path.read_text(encoding="utf-8")
    m = re.search(r"window\." + var + r" = (.*);\s*$", text, re.S)
    if not m:
        raise SystemExit("cannot parse window.%s from %s" % (var, path))
    return json.loads(m.group(1))


def load_stores():
    """The frozen stores the desk renders: the pane OHLC, the drawn AVWAP, the desk's own adr20."""
    ohlc = _read_window_var(PROTO / "rts_ohlc.js", "RTS_OHLC")
    events = _read_window_var(PROTO / "rts_events.js", "RTS_EVENTS")
    session = json.loads(FROZEN_SESSION.read_text(encoding="utf-8"))
    adr20 = {}
    for c in session.get("candidates", []):
        adr20[c["symbol"]] = c.get("adr20")
    return ohlc, events, adr20


def ema_series(closes, period):
    """Standard recursive EMA seeded at the first close (the same recursion both routes use).

    Over the pane window this is an UNCALIBRATED reconstruction: the unidesk axis seeds over the
    full stored series, and this desk only carries the pane. Declared, not hidden."""
    k = 2.0 / (period + 1.0)
    out = []
    e = None
    for c in closes:
        e = c if e is None else c * k + e * (1.0 - k)
        out.append(e)
    return out


def _r(v, nd=2):
    return None if v is None else round(v, nd)


def axes_for(sym, ohlc, events, adr20):
    """The four axes for one frozen-cohort name. Nulls carry reasons; nothing is imputed."""
    na = {}
    bars = (ohlc.get("bars") or {}).get(sym)
    if not bars:
        return {"symbol": sym, "avwap_extension_adr": None, "adrs_from_ema21": None,
                "run_adrs_10": None, "up_close_streak": None, "stretch_state": None,
                "na": {"all": "symbol absent from the frozen OHLC pane store (rts_ohlc.js)"}}
    closes = [b["c"] for b in bars]
    n = len(closes)
    adr = adr20.get(sym)
    if adr is None:
        na["adr20"] = "adr20 not carried by the frozen session store - ADR-unit axes not computable"
    elif not (isinstance(adr, (int, float)) and adr > 0):
        na["adr20"] = "adr20 is not a positive number in the frozen session store"

    e21 = ema_series(closes, PARAMS["ema_period"])
    ema21 = e21[-1] if n else None

    adrs_from_ema21 = None
    if adr and ema21:
        adrs_from_ema21 = _r((closes[-1] / ema21 - 1.0) * 100.0 / adr)
    elif adr and not ema21:
        na["adrs_from_ema21"] = "EMA21 not computable from the pane window"

    run_adrs_10 = None
    run = PARAMS["run_sessions"]
    if n >= run + 1 and adr:
        run_adrs_10 = _r((closes[-1] / closes[-1 - run] - 1.0) * 100.0 / adr)
    elif n < run + 1:
        na["run_adrs_10"] = "pane window carries %d sessions, fewer than run_sessions+1 (%d)" % (n, run + 1)
    elif not adr:
        na["run_adrs_10"] = "adr20 unavailable - run not computable in ADR units"

    streak = None
    if n >= 2:
        streak = 0
        for i in range(n - 1, 0, -1):
            if closes[i] > closes[i - 1]:
                streak += 1
            else:
                break
    else:
        na["up_close_streak"] = "pane window carries %d session(s) - streak not computable" % n

    avwap_ext = None
    cohort = ((events.get("cohort") or {}).get(sym))
    anchor = (cohort or {}).get("avwapAnchor")
    pts = [p for p in ((cohort or {}).get("avwap") or []) if p.get("v") is not None]
    if cohort is None:
        na["avwap_extension_adr"] = "symbol absent from the frozen event store (rts_events.js)"
    elif not pts:
        na["avwap_extension_adr"] = "no defined AVWAP point in the pane window - anchor not resolvable"
    elif not adr:
        na["avwap_extension_adr"] = "adr20 unavailable - extension not computable in ADR units"
    else:
        last = pts[-1]
        if last.get("date") != bars[-1].get("t"):
            na["avwap_extension_adr"] = ("last defined AVWAP point is %s, not the pane's last session %s"
                                         % (last.get("date"), bars[-1].get("t")))
        else:
            avwap_ext = _r((closes[-1] / last["v"] - 1.0) * 100.0 / adr)

    state = None
    if all(v is None for v in (avwap_ext, adrs_from_ema21, run_adrs_10, streak)):
        na["stretch_state"] = "no axis computable - state withheld rather than assumed LOW"
    else:
        highs = [(avwap_ext, PARAMS["adr_from_anchor_high"]),
                 (adrs_from_ema21, PARAMS["adr_from_anchor_high"]),
                 (run_adrs_10, PARAMS["run10_adr_high"]),
                 (streak, PARAMS["up_close_streak_high"])]
        elevs = [(avwap_ext, PARAMS["adr_from_anchor_elevated"]),
                 (adrs_from_ema21, PARAMS["adr_from_anchor_elevated"]),
                 (run_adrs_10, PARAMS["run10_adr_elevated"]),
                 (streak, PARAMS["up_close_streak_elevated"])]
        if any(v is not None and v >= t for v, t in highs):
            state = "HIGH"
        elif any(v is not None and v >= t for v, t in elevs):
            state = "ELEVATED"
        else:
            state = "LOW"

    return {
        "symbol": sym,
        "adr20": adr,
        "close": bars[-1].get("c"),
        "ema21": _r(ema21),
        "avwap_anchor": None if anchor is None else
            {"kind": anchor.get("kind"), "date": anchor.get("date"), "label": anchor.get("label")},
        "avwap_last": None if not pts else pts[-1]["v"],
        "avwap_extension_adr": avwap_ext,
        "adrs_from_ema21": adrs_from_ema21,
        "run_adrs_10": run_adrs_10,
        "up_close_streak": streak,
        "stretch_state": state,
        "na": na,
    }


def build():
    ohlc, events, adr20 = load_stores()
    cohort = sorted((ohlc.get("bars") or {}).keys())
    symbols = {}
    for sym in cohort:
        symbols[sym] = axes_for(sym, ohlc, events, adr20)
    nulls = []
    for sym, v in symbols.items():
        for k, reason in sorted(v["na"].items()):
            nulls.append({"symbol": sym, "field": k, "reason": reason})
    counts = {}
    for v in symbols.values():
        key = v["stretch_state"] or "NULL"
        counts[key] = counts.get(key, 0) + 1
    welent = symbols.get("WELENT")
    return {
        "attribution_id": ATTR,
        "asof": ohlc.get("asof"),
        "tag": TAG,
        "generated_by": "tools/v30_extension_eval.py",
        "stage": "STAGE 1 (display + exit-side; never a discovery filter, never a chart overlay)",
        "note": ("UNCALIBRATED reconstruction over the frozen stores the desk already draws: the "
                 "pane OHLC (design/prototype/rts_ohlc.js), the E2 anchored AVWAP the desk draws "
                 "(design/prototype/rts_events.js, anchor = EP reacting session -> IPO listing -> "
                 "40D cycle low, built by tools/build_rts_events.py) and the desk's own adr20 "
                 "(v00a_frozen_session.json, the T2 field). ADR units = pct distance / adr20 pct. "
                 "The ADR-unit axis reuses the momentum_burst primitive (max_avwap_extension_adr 3.0). "
                 "Every threshold is an UNCALIBRATED parameter. Gaps are null with a reason - never "
                 "imputed. The lens is display-only, never a trigger: nothing here ranks, filters, "
                 "sizes or plots, and a rendered value never becomes a gate. Bucket study run "
                 "2026-09-21 (attr-satmaps-v30-bucket-20260921-205, see bucket_study): LOW separates "
                 "from the extended buckets; the monotone LOW>=ELEVATED>=HIGH bar is NOT met; the "
                 "tag stands."),
        "doctrine": DOCTRINE,
        "promotion_bar": PROMOTION_BAR,
        "bucket_study": BUCKET_STUDY,
        "welent_record": {"note": WELENT_NOTE,
                          "recomputed": None if welent is None else {
                              "avwap_extension_adr": welent["avwap_extension_adr"],
                              "adrs_from_ema21": welent["adrs_from_ema21"],
                              "run_adrs_10": welent["run_adrs_10"],
                              "up_close_streak": welent["up_close_streak"],
                              "stretch_state": welent["stretch_state"],
                              "adr20": welent["adr20"]}},
        "params": PARAMS,
        "window": {"sessions": PARAMS["window_sessions"],
                   "rule": "the desk's drawn pane window (rts_ohlc.js bars); EMA21 seeded at the "
                           "window's first close - UNCALIBRATED over the pane, declared"},
        "axes": ["avwap_extension_adr", "adrs_from_ema21", "run_adrs_10", "up_close_streak"],
        "bucket_rule": ("HIGH when any axis >= its high parameter; else ELEVATED when any axis >= "
                        "its elevated parameter; else LOW; all-null -> state withheld (null)"),
        "symbols": symbols,
        "nulls": nulls,
        "summary": {"names": len(symbols), "states": counts},
    }


def main(argv):
    out = build()
    js = json.dumps(out, separators=(",", ":"), ensure_ascii=False, sort_keys=False)
    payload = js + "\n"
    if "--check" in argv:
        if not OUT_JSON.exists():
            print("FAIL: %s does not exist" % OUT_JSON)
            return 1
        if OUT_JSON.read_text(encoding="utf-8") != payload:
            print("FAIL: %s is not byte-identical to a fresh recompute" % OUT_JSON)
            return 1
        print("check OK: %s is byte-identical to a fresh recompute" % OUT_JSON.name)
        return 0
    OUT_JSON.write_text(payload, encoding="utf-8", newline="\n")
    print("wrote design/data/v30_extension.json %d bytes, %d names, states %s"
          % (len(payload), len(out["symbols"]), json.dumps(out["summary"]["states"], sort_keys=True)))
    print("nulls: %d %s" % (len(out["nulls"]), json.dumps(out["nulls"], ensure_ascii=False)))
    w = out["welent_record"]["recomputed"]
    print("WELENT: state %s | avwap_extension_adr %s | adrs_from_ema21 %s | run_adrs_10 %s | streak %s"
          % (w["stretch_state"], w["avwap_extension_adr"], w["adrs_from_ema21"], w["run_adrs_10"],
             w["up_close_streak"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
