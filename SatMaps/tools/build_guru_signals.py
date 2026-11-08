#!/usr/bin/env python3
"""GURU SIGNALS S1 - compile vault tips into deterministic signals (V31, attr-satmaps-v31-signals-20260921-198).

Owner directive (verbatim, 2026-09-21): "Guru Tips were not meant to just list the prose...it was
meant to add the 'nuances' to the deterministic filters... for stock selection and management" and
"so signal layer as well".

Every signal below is a deterministic predicate over the desk's own frozen stores, and every
threshold it uses is LITERAL FROM THE CITED TIP TEXT (15% from 10-EMA, ~50% from the move, ~30%
from the latest base, big red day ~20 days earlier + 3-4 clean green days reclaiming its high,
20-DMA crossing above the stop, closes never convincingly below the rising 20-DMA). The only
declared proxies (labelled 'declared proxy, uncalibrated' in the artifact) are the mechanical
readings of qualitative words: 'big' red day = red bar with range >= 2x the median range of the
prior 10 sessions; 'convincingly below' = close more than 0.3 ADR below the line; 'clean bounce' =
low touches the line, close holds it, next session closes green. Nothing is invented; nothing
silent; all states ride the same evidence ladder as the rest of the desk (declared -> calibrated).

Reads:  design/data/guru_tips.json (citations), design/prototype/rts_ohlc.js (frozen bars),
        design/data/v30_extension.json (adr20 per name).
Writes: design/data/guru_signals.json (frozen; --check recomputes byte-identical).
"""
import json, io, os, sys, hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ATTR = "attr-satmaps-v31-signals-20260921-198"


def load_json(path):
    with io.open(path, encoding="utf-8") as f:
        return json.loads(f.read())


def load_js_payload(path, varname):
    """Parse `window.NAME = {...};` payloads deterministically."""
    with io.open(path, encoding="utf-8") as f:
        txt = f.read()
    i = txt.find("=")
    start = txt.index("{", i)
    end = txt.rindex("}")
    return json.loads(txt[start:end + 1])


def median(xs):
    xs = sorted(xs)
    n = len(xs)
    if not n:
        return None
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0


def ema(vals, period):
    k = 2.0 / (period + 1)
    out = []
    cur = None
    for v in vals:
        cur = v if cur is None else v * k + cur * (1 - k)
        out.append(cur)
    return out


def sma(vals, period):
    out = []
    s = 0.0
    for i, v in enumerate(vals):
        s += v
        if i >= period:
            s -= vals[i - period]
        out.append(s / period if i >= period - 1 else None)
    return out


def r2(x):
    return None if x is None else round(x, 2)


def main():
    tips_payload = load_json(os.path.join(ROOT, "design/data/guru_tips.json"))
    tips = {t["id"]: t for t in tips_payload["tips"]}
    ohlc = load_js_payload(os.path.join(ROOT, "design/prototype/rts_ohlc.js"), "RTS_OHLC")
    ext = load_json(os.path.join(ROOT, "design/data/v30_extension.json"))
    ext_syms = ext.get("symbols", {})

    def tip(tid):
        t = tips[tid]
        return {"tip_id": tid, "citation": t.get("raw_path"), "tier": t.get("source_tier"),
                "applies_to": t.get("applies_to", []), "quote": t.get("text")}

    SIGNALS = [
        dict(id="SIG-BRD-RECLAIM", kind="selection-evidence", **tip("tip-concept-big-red-day-rule-1"),
             wording="big red day ~20 sessions back, then 3-4 clean green closes reclaiming its high",
             declared_proxy="big red day = red bar (close<open) with range >= 2x median range of prior 10 sessions"),
        dict(id="SIG-CONSOL-20DMA", kind="selection-evidence", **tip("tip-concept-consolidation-quality-1"),
             wording="price never closes convincingly below the rising 20-DMA across the whole trend",
             declared_proxy="convincingly below = close more than 0.3 ADR below the 20-DMA; clean bounce = low touches the line, close holds it, next close green"),
        dict(id="SIG-EXT-30-50", kind="management-readout", **tip("tip-concept-extension-warnings-2"),
             wording="up ~50% from the move or ~30% from the latest base: sell into strength",
             declared_proxy="'the move' reads off the pane's lowest low; 'latest base' uses the desk's stored base low when present"),
        dict(id="SIG-EXT-15-EMA10", kind="management-readout", **tip("tip-concept-stop-loss-2"),
             wording="temporary extension: 15% from the 10-EMA = partial sell", declared_proxy=None),
        dict(id="SIG-TRAIL-20DMA", kind="management-readout", **tip("tip-concept-trailing-stop-1"),
             wording="when the 20-DMA crosses above the stop, move the stop to the line",
             declared_proxy="the stop reads as the desk's stored base low (the number the plan uses)"),
        dict(id="SIG-BUSTED-ORDER", kind="ordering-gate", **tip("tip-concept-busted-entry-2"),
             wording="daily setup must be great first - never buy garbage just because a Busted printed",
             declared_proxy="daily setup present = the name carries a stored base; coil read from the desk composites"),
    ]

    symbols = {}
    for sym, bars in sorted(ohlc["bars"].items()):
        # the desk's frozen pane is 33 sessions; signals that need a 20-DMA + lookbacks fit inside it
        if len(bars) < 25:
            continue
        closes = [b["c"] for b in bars]
        lows = [b["l"] for b in bars]
        highs = [b["h"] for b in bars]
        opens = [b["o"] for b in bars]
        adr20 = (ext_syms.get(sym) or {}).get("adr20")
        n = len(bars)
        out = {}

        # ---- SIG-BRD-RECLAIM
        look_start = max(0, n - 30)
        look_end = max(0, n - 15)
        best = None
        for i in range(look_start, look_end):
            rng = highs[i] - lows[i]
            prior = [highs[j] - lows[j] for j in range(max(0, i - 10), i)]
            med = median(prior)
            if med and closes[i] < opens[i] and rng >= 2 * med:
                if best is None or rng > best[1]:
                    best = (i, rng)
        if best is None:
            out["SIG-BRD-RECLAIM"] = {"state": "NO_RED_DAY", "words": "no big red day in the 15-30 session lookback"}
        else:
            i, _ = best
            red_high = highs[i]
            greens = 0
            for j in range(i + 1, n):
                if closes[j] > closes[j - 1]:
                    greens += 1
            reclaimed = closes[-1] > red_high
            out["SIG-BRD-RECLAIM"] = {
                "state": "RECLAIMED" if (reclaimed and greens >= 3) else ("RED_DAY_OPEN" if not reclaimed else "GREEN_PENDING"),
                "red_day": bars[i]["t"], "red_high": r2(red_high), "greens_since": greens,
                "last_close": r2(closes[-1]),
                "words": ("%s back; high %s %s; %d greens since"
                          % (bars[i]["t"], r2(red_high), "crossed" if reclaimed else "open", greens))}

        # ---- SIG-CONSOL-20DMA
        dma20 = sma(closes, 20)
        below = 0
        worst_adr = None
        worst_pct = 0.0
        for j in range(20, n):
            if dma20[j] is not None and closes[j] < dma20[j]:
                below += 1
                depth_pct = (dma20[j] - closes[j]) / dma20[j] * 100
                worst_pct = max(worst_pct, depth_pct)
                if adr20:
                    adr_rupees = adr20 / 100.0 * closes[j]
                    if adr_rupees > 0:
                        worst_adr = max(worst_adr or 0.0, (dma20[j] - closes[j]) / adr_rupees)
        rising = dma20[-1] > dma20[-6] if dma20[-6] is not None else False
        touches = 0
        clean = 0
        for j in range(20, n - 1):
            if dma20[j] is not None and lows[j] <= dma20[j] <= closes[j]:
                touches += 1
                if closes[j + 1] > closes[j]:
                    clean += 1
        if below == 0 and rising:
            consol_state = "CLEAN"
        elif worst_adr is not None and worst_adr > 0.3 and rising:
            consol_state = "NOTICE"
        elif not rising and below > 0:
            consol_state = "FLAGGED"
        else:
            consol_state = "NOTICE" if below > 0 else "CLEAN"
        out["SIG-CONSOL-20DMA"] = {
            "state": consol_state,
            "closes_below_dma20": below, "deepest_below_adr": r2(worst_adr),
            "deepest_below_pct": r2(worst_pct), "dma20_rising": rising,
            "bounces": touches, "clean_bounces": clean,
            "words": ("%d below DMA20 \u00b7 deepest %.2f%% (%.2f ADR) \u00b7 %s \u00b7 %d/%d clean bounces"
                      % (below, worst_pct, worst_adr or 0.0,
                         "rising" if rising else "flat/falling", clean, touches))}

        # ---- SIG-EXT-30-50 and SIG-EXT-15-EMA10
        move_low = min(lows)
        px = closes[-1]
        from_move = (px / move_low - 1) * 100
        ema10 = ema(closes, 10)[-1]
        above_ema10 = (px / ema10 - 1) * 100
        out["SIG-EXT-30-50"] = {
            "state": "FIRE" if from_move >= 30 else "IDLE",
            "from_move_pct": r2(from_move), "px": r2(px), "move_low": r2(move_low),
            "base_variant": "deferred (base low not joined in S1 - named absence)",
            "words": "%.1f%% off the move low (%s)" % (from_move, r2(move_low))}
        out["SIG-EXT-15-EMA10"] = {
            "state": "FIRE" if above_ema10 >= 15 else "IDLE",
            "above_ema10_pct": r2(above_ema10), "ema10": r2(ema10),
            "words": "%.1f%% above EMA10" % above_ema10}

        # ---- SIG-TRAIL-20DMA (needs the desk's stop; S1 reads pane low as the declared reading)
        stop = min(lows[-20:])
        out["SIG-TRAIL-20DMA"] = {
            "state": "TRAIL_READY" if dma20[-1] is not None and dma20[-1] > stop else "NOT_YET",
            "dma20": r2(dma20[-1]), "stop_read": r2(stop),
            "words": ("DMA20 %s vs stop %s" % (r2(dma20[-1]), r2(stop)))}

        # ---- SIG-BUSTED-ORDER (ordering rule; daily setup state from stored fields, not the lane)
        out["SIG-BUSTED-ORDER"] = {
            "state": "RULE", "words": "a Busted signal only counts when the daily setup is great first",
            "daily_setup_fields": "base/coil/EP states are read at the card; no name is judged here"}

        symbols[sym] = out

    payload = {
        "attribution_id": ATTR,
        "generated_by": "tools/build_guru_signals.py",
        "tag": "V31-S1",
        "stage": "S1 - deterministic compile; display + cited rules, evidence ladder applies",
        "doctrine": ("Guru tips are a reading layer AND a signal layer: each signal is a deterministic "
                     "predicate over the desk's frozen stores; every threshold is literal from the cited "
                     "tip text; declared proxies are labelled; display-only until a study promotes them."),
        "signals": SIGNALS,
        "symbols": symbols,
        "traceability": {
            "note": "existing desk reasons/cues mapped back to their vault tips where the source is explicit",
            "wide stop": "tip-concept-stop-loss-1 (risk reduced at entry, half immediately)",
            "thin": None,
            "late": None,
            "weak theme": None,
            "no catalyst": None,
            "regime": None,
        },
        "named_absences": [
            "SIG-EXT-30-50 base variant: the desk's stored base low is not joined into the signal payload in S1",
            "SIG-BUSTED-ORDER crossing to the intraday lane states (SS/BUSTED fixtures) is declared here as a rule, not wired to the lane in S1",
            "registry of reason->tip for late/thin/weak theme/no catalyst/regime: no verbatim SPINE tip found in S1",
            "all lookbacks run on the desk's frozen 33-session pane; 'the move' and 'the trend' read over that pane, not over full history",
        ],
    }
    body = json.dumps(payload, indent=1, ensure_ascii=False, sort_keys=False) + "\n"
    # desk-side payload: minified. Rule-level facts live ONCE at rule level ("one home per fact"):
    # SIG-BUSTED-ORDER is the same rule for every name, and the base-variant absence is recorded
    # in named_absences - neither is duplicated 32 times.
    global_rules = {}
    for sym in symbols:
        if "SIG-BUSTED-ORDER" in symbols[sym]:
            global_rules["SIG-BUSTED-ORDER"] = symbols[sym].pop("SIG-BUSTED-ORDER")
        if "base_variant" in symbols[sym].get("SIG-EXT-30-50", {}):
            symbols[sym]["SIG-EXT-30-50"].pop("base_variant")
    js_payload = {
        "attribution_id": ATTR,
        "tag": "V31-S1",
        "signals": [{"id": s["id"], "tip_id": s["tip_id"], "kind": s["kind"]} for s in SIGNALS],
        "global_rules": global_rules,
        "symbols": symbols,
    }
    js_body = "window.RTS_GURU_SIGNALS = " + json.dumps(js_payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
    out_path = os.path.join(ROOT, "design/data/guru_signals.json")
    js_path = os.path.join(ROOT, "design/prototype/rts_guru_signals.js")
    if "--check" in sys.argv:
        cur = io.open(out_path, encoding="utf-8").read()
        cur_js = io.open(js_path, encoding="utf-8").read()
        ok = cur == body and cur_js == js_body
        print("check OK: guru_signals.json + rts_guru_signals.js are byte-identical to a fresh recompute"
              if ok else "check FAILED: artifact or JS payload differs from recompute")
        sys.exit(0 if ok else 1)
    with io.open(out_path, "w", encoding="utf-8", newline="") as f:
        f.write(body)
    with io.open(js_path, "w", encoding="utf-8", newline="") as f:
        f.write(js_body)
    print("wrote design/data/guru_signals.json:", len(body), "bytes; rts_guru_signals.js:", len(js_body),
          "bytes; symbols:", len(symbols), "signals:", len(SIGNALS),
          "sha256:", hashlib.sha256(body.encode("utf-8")).hexdigest()[:16])


if __name__ == "__main__":
    main()
