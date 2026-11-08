"""Bulk-add new graph nodes from all audit extractions."""
import json

g = json.load(open("design/build_graph.json", encoding="utf-8"))
existing = {n["id"] for n in g["nodes"]}
next_id = 41
new_nodes = []

def add(title, deps, priority, acceptance, sources):
    global next_id
    while f"G{next_id}" in existing:
        next_id += 1
    nid = f"G{next_id}"
    next_id += 1
    new_nodes.append({"id": nid, "title": title, "deps": deps, "priority": priority,
                      "status": "TODO", "acceptance": acceptance, "sources": sources})

# P0 structural/correctness
add("Fix scatter Y-axis: accel5 is not RS-adjusted (benchmark cancels algebraically)", [],
    1, "accel5 uses benchmark-adjusted RS momentum; quadrant labels correct when market moves",
    ["DEEPSEEK P0"])
add("Fix AVWAP EP-catalyst anchor dead code (session key never written by builder)", [],
    1, "Builder writes epCatalyst.session; chart uses it as Priority-1 anchor instead of 40D low",
    ["DEEPSEEK P0"])
add("Fix beginner S3 chart: connect to candleBuffer instead of always-null candles field", [],
    1, "S3 chart renders for every stock; universal candleBuffer store is the data source",
    ["DEEPSEEK P0"])
add("Fix second set of invented S3 statistics (median +3.8%, 51.4% win, RMV<15 claim)", [],
    1, "All S3 Historical Evidence stats trace to CALIBRATION.md or are removed",
    ["DEEPSEEK P0"])
add("Fix circuit-band inference false-positives on liquid large caps (13 blue chips gated)", [],
    1, "Inferred 2pct band labelled inferred not asserted; liquid names exempt from inference",
    ["DEEPSEEK P0", "MIMO P0"])
add("Exclude 348 ETFs from RS benchmark median (systematic ~1.18pp understatement)", [],
    1, "RS percentile computed over equity-only universe; benchmarks disclosed per surface",
    ["DEEPSEEK P0", "GROK P0"])
add("Remove hardcoded FYERS App ID/User ID from shipped HTML", [],
    1, "Credentials in localStorage/config not the shareable single-file HTML",
    ["MIMO P0"])
add("Add regime flip hysteresis (3-session persistence before label change)", [],
    1, "Breadth holds threshold 3 consecutive sessions before regime label changes",
    ["MIMO P0"])
add("Fix Trade Management panel dead markup (zero JS writers)", [],
    1, "Panel wired from payload or deleted",
    ["GROK P0"])

# P1 correctness/consistency
add("Fix above-200 gate: None passes is-not-False check", [],
    2, "None above200 fails the gate (unknown cannot pass)",
    ["DEEPSEEK P1", "MIMO P1"])
add("Strong Start requires minimum gap (>=1.5pct or 0.5x ADR above prev close)", [],
    2, "0.01pct opens dont get the star badge",
    ["DEEPSEEK P1"])
add("Fix dual R-multiple inconsistency (1.5R radar vs 2.5R dossier)", [],
    2, "One canonical R target; partial/runner labels if both retained",
    ["DEEPSEEK P1", "SOLAR/MUSE"])
add("DAY1_EP cards carry do-not-chase warning (43.1pct calibrated win)", [],
    2, "Every DAY1_EP card shows the calibrated loss rate and promotes delayed-EP",
    ["MIMO P0"])
add("SQUEEZE rendered as coiling watch never a buy signal; liquid ETFs excluded", [],
    2, "Coiling cards show resting-order framing; liquid ETFs excluded",
    ["MIMO P1"])
add("IPO breakout requires breakout-day rVol >= 2.0", [],
    2, "IPO_BREAKOUT checks actual breakout-day volume expansion",
    ["MIMO P1"])
add("Rights entitlements excluded from universe", [],
    2, "~39 RE symbols excluded; -B/-L decision documented",
    ["DEEPSEEK P1"])
add("Corporate-action adjustment: back-adjust indicators across splits/bonus", [],
    2, "Base boxes pivots 52W DMA states rVol continuous through corporate actions",
    ["DEEPSEEK P1", "MIMO P1", "GROK P1"])
add("SME lot-size handling: round to lot or exclude from sizing", [],
    2, "Published share counts viable for SME lots",
    ["GROK P1"])
add("Fix 200DMA gate: None passes as unknown", [],
    2, "above_200dma None fails the gate (unknown cannot pass)",
    ["DEEPSEEK P1"])
add("Fix above200 None rendered as negative for 409 no-history rows", [],
    2, "None above200 shows no-data not a fabricated cross/fail",
    ["DEEPSEEK P1"])
add("EP detector: remove c>0 requirement (down-gaps are EPs too)", [],
    2, "Negative-catalyst dislocations visible; EP_AHEAD achievable on 128-session store",
    ["DEEPSEEK P1"])
add("Fix ILLIQUID (1-day) vs LOW_LIQUIDITY (20-day) window mismatch", [],
    2, "Both use 20-day ADTV; one-day quiet on liquid name doesnt fire ILLIQUID",
    ["DEEPSEEK P1"])
add("Fix market-cap null on 66.5pct of rows degrading tiered ADR gate", [],
    2, "Gate reason discloses which tier ran",
    ["DEEPSEEK P1"])
add("History keyed on ISIN not SYMBOL (renames split series)", [],
    2, "490/3075 window symbols absent from master; renames dont create false new-listings",
    ["DEEPSEEK P1"])
add("Chase guardrail fires in the common direction (trigger 3-11pct ABOVE price)", [],
    2, "Trigger distance shown on radar cards; wide-gap plans flagged",
    ["DEEPSEEK P1"])
add("Docs regenerated from code each build + docsVersion in payload", [],
    2, "CALIBRATION taxonomy matches emitted codes; README gate/view numbers current",
    ["DEEPSEEK P1"])
add("Verification asserts a number not just element existence", [],
    2, "Golden-payload detector tests + lookahead canary; invented strings fail the suite",
    ["DEEPSEEK P1"])
add("Reactor copy stops claiming institutional thrust (math is direction-neutral)", [],
    3, "UI text says activity score not institutional identity",
    ["DEEPSEEK P1"])
add("S1 weather card shows regime sentence not an EP base rate", [],
    3, "Beginners dont read 44.8 vs 66.8 as their trades probability",
    ["DEEPSEEK P2"])
add("S1 headline and DANGER card use consistent horizons", [],
    3, "One-day bounce doesnt contradict a BEAR regime label",
    ["DEEPSEEK P2"])
add("Candidate list retitled when not isNew-only", [],
    3, "Title says Top candidates or list filters to isNew",
    ["DEEPSEEK P2"])
add("Cost model uses real per-order+proportional curve", [],
    3, "Round-trip cost at actual position sizes computed from dated cost inputs",
    ["DEEPSEEK P2", "hy3 16.6"])
add("Backtest hygiene: block bootstrap, multiple-comparison correction, regime-conditional always", [],
    3, "Overlapping horizons use block bootstrap; buckets corrected; always by regime",
    ["DEEPSEEK P2"])
add("No-short-side-in-cash disclosure on UNVERIFIED cards", [],
    3, "Cash segment cant short overnight; cards dont imply tradeable shorts",
    ["DEEPSEEK P2"])
add("AVG_PRICE vs CLOSE_PRICE divergence as fill-quality gate", [],
    3, "Divergence > 1pct flags thin or manipulated closes in the payload",
    ["DEEPSEEK P2"])
add("Copy-levels format matches Indian broker order pads", [],
    3, "Copy output directly usable in Zerodha/Upstox/Fyers order entry",
    ["MIMO P2"])
add("Portfolio heat display (aggregate open risk across watchlist)", [],
    3, "S4 shows total risk as pct of capital; same-theme cluster count",
    ["MIMO P2", "hy3 4.3"])
add("Per-trade absolute rupee risk cap", [],
    3, "Sizing helper caps absolute rupee risk regardless of percentage settings",
    ["MIMO P2"])
add("Theme rank history in matrix/shortlist", [],
    3, "Rank-duration context from the snapshot store",
    ["MIMO P2"])
add("40-session chart limit disclosed; longer option for base structure", [],
    3, "Chart window choice documented and user-selectable",
    ["MIMO P2"])
add("PIT metadata snapshots started (taxonomy/F&O/ASM/GSM per session)", [],
    3, "history/meta/<kind>/<session>.json started now; cannot backfill later",
    ["DEEPSEEK P2"])
add("Backtest fill model: circuit locks, lookahead canary, participation cap, PIT universes, no cash shorts, T+1", [],
    3, "Engine refuses locked-circuit fills, detects lookahead, caps participation",
    ["GEMINI 7.1", "hy3 16.5"])
add("Suspended/insolvent names excluded from universe counts", [],
    3, "Names not traded in 5 sessions excluded from breadth/participation counts",
    ["MIMO P2"])
add("Radar sector-concentration warning", [],
    3, "Sector concentration count + warning on the shortlist",
    ["GROK P1"])
add("Tape regime resolves into a descriptive exposure posture band", [],
    3, "Regime strip carries one line: this regime historically implies N positions at R pct risk",
    ["GROK P1"])
add("Per-trade absolute rupee risk cap in sizing helper", [],
    3, "Sizing helper caps absolute rupee risk regardless of percentage settings",
    ["MIMO P2"])
add("No earnings-through-gap warning on open plans", [],
    3, "Plans crossing a filing date flagged holds-through-earnings",
    ["MIMO P2", "SOLAR/MUSE 6.15"])

for n in new_nodes:
    g["nodes"].append(n)

json.dump(g, open("design/build_graph.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
open("design/build_graph.json", "a", encoding="utf-8").write("\n")
print(f"added {len(new_nodes)} new nodes")
print(f"total: {len(g['nodes'])}")
from collections import Counter
print("statuses:", dict(Counter(n["status"] for n in g["nodes"])))
