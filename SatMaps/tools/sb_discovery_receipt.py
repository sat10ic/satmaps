"""D2 discovery receipt — one machine-readable record per shown/omitted investigation name.

Consolidated spec §4 Step D2 (design/SATMAPS_V1_CONSOLIDATED_SPEC_2026-09-28.md):

  "Emit a receipt per shown or investigated omitted name with source_session, symbol,
   lane, observed_fields, move_quality_dimensions, timing_state, rank, visible_position,
   plan_state, gate_reasons; distinguish `not in discovery` from `one dimension only`,
   `outside top-five budget` and `plan withheld`. Unknown fields stay unknown."

This mirrors discoveryModel() in ui/js/app.js EXACTLY (same lane predicates, same three
dimension tests, same pre-sort, same five-row / two-per-theme budget) so the receipt and
the screen cannot silently disagree. If the JS ranking changes, this must change with it.

Timing state: the spec forbids manufacturing `timely` or `strong, wait` until an
ADR-distance rule is frozen and replayed, so `timing_state` is `unknown` plus a RAW
distance to the plan pivot when one exists. It is never a bucket.

Usage: py -3.12 tools/sb_discovery_receipt.py [artifact.html] [out.json]
"""
import json
import pathlib
import re
import sys
from datetime import datetime, timezone

ART = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "market_map_preview_signal.html")
# Dated output so each run is preserved (the 2026-09-28 file is history); pass argv[2]
# to override. S-04, 2026-09-29.
OUT = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "design/data/discovery_receipt_2026-09-29.json")
ANCHOR = "const DATA = window.DATA = "

import hashlib

src = ART.read_text(encoding="utf-8")
sha = hashlib.sha256(ART.read_bytes()).hexdigest().upper()

i = src.index(ANCHOR) + len(ANCHOR)
d = 0
instr = False
esc = False
j = i
while j < len(src):
    ch = src[j]
    if instr:
        if esc:
            esc = False
        elif ch == "\\":
            esc = True
        elif ch == '"':
            instr = False
    else:
        if ch == '"':
            instr = True
        elif ch == "{":
            d += 1
        elif ch == "}":
            d -= 1
            if d == 0:
                j += 1
                break
    j += 1

D = json.loads(src[i:j])
cols = D["rows"]["cols"]
data = D["rows"]["data"]
xi = {c: n for n, c in enumerate(cols)}
themes = D.get("themes") or []
session = D.get("session")
session_dates = D.get("sessionDates") or []
g = lambda r, k: r[xi[k]] if k in xi else None
isnum = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)


def num(v):
    return v if isnum(v) else None


# ── Lane A — mirrors app.js discoveryModel() ────────────────────────────────
laneA = []
for t in themes:
    if not t or t.get("burstState") != "BURST":
        continue
    bn, of = num(t.get("burstN")), num(t.get("burstNMembers"))
    share = (bn / of) if (bn is not None and of) else None
    dims = [
        {"key": "burst", "ok": bool(bn is not None and of), "why": f"{bn}/{of} members >=3x volume"},
        {"key": "median-return", "ok": bool(num(t.get("medianC")) is not None and t.get("medianC") > 0),
         "why": f"member median {t.get('medianC')}%"},
        {"key": "thrust+coverage", "ok": bool(num(t.get("thrustN")) is not None and t.get("thrustN") > 0
                                                 and num(t.get("burstNEligible")) is not None),
         "why": f"{t.get('thrustN')} thrust · {t.get('burstNEligible')}/{of} liquid"},
    ]
    laneA.append({
        "kind": "theme", "lane": "A", "name": t.get("name"), "grain": t.get("grain"),
        "share": share, "burstN": bn, "burstNMembers": of, "thrustN": num(t.get("thrustN")),
        "burstNEligible": num(t.get("burstNEligible")), "groupRs": num(t.get("groupRs")),
        "medianC": num(t.get("medianC")), "flowUpFrac": num(t.get("flowUpFrac")),
        "burstValidated": t.get("burstValidated") is True,
        "dims": dims, "have": sum(1 for x in dims if x["ok"]), "theme": t,
    })
laneA.sort(key=lambda x: (-x["have"], -(x["share"] if x["share"] is not None else -1),
                          -(x["thrustN"] or 0), str(x["name"])))

# ── Lane B — mirrors app.js discoveryModel() ────────────────────────────────
RS_FLOOR = 90   # provisional display threshold; must match app.js
laneB, laneB_near = [], []
for r in data:
    if r[xi["etf"]]:
        continue
    c63 = num(g(r, "c63"))
    if c63 is None:
        continue
    stage = g(r, "wStageTxt")
    if not stage or "advancing" not in str(stage).lower():
        continue
    since, rsP = num(g(r, "wStageSinceSess")), num(g(r, "rs63Pctile"))
    c21, c7, c126 = num(g(r, "c21")), num(g(r, "c7")), num(g(r, "c126"))
    dims = [
        {"key": "far", "ok": bool(c21 is not None and c21 > 0 and c63 > 0), "why": f"c21 {c21}% · c63 {c63}%"},
        {"key": "relative", "ok": bool(rsP is not None and rsP >= RS_FLOOR), "why": f"RS63 pctile {rsP}"},
        {"key": "persistent", "ok": bool(since is not None and since > 0), "why": f"{stage} · {since} sessions"},
    ]
    have = sum(1 for x in dims if x["ok"])
    entry = {
        "kind": "stock", "lane": "B", "symbol": g(r, "s"), "row": r,
        "c7": c7, "c21": c21, "c63": c63, "c126": c126,
        "rs63Pctile": rsP, "rs20Pctile": num(g(r, "rs20Pctile")),
        "wStageTxt": stage, "wStageSinceSess": since, "distHi": num(g(r, "distHi")),
        "planPivot": num(g(r, "planPivot")), "px": num(g(r, "px")),
        "planFamily": g(r, "planFamily"), "rrShortfall": g(r, "rrShortfall"),
        "setups": g(r, "setups") or [], "hazards": g(r, "hazards") or [],
        "series": g(r, "series"), "isT2T": g(r, "isT2T") is True, "circuit": g(r, "circuit"),
        "dims": dims, "have": have,
    }
    if have >= 3 and rsP is not None and rsP >= RS_FLOOR:
        laneB.append(entry)
    else:
        laneB_near.append(entry)

# ordering: liquidity first (an ordering input, never a gate), then RS percentile, then c63
_adtv = lambda x: num(g(x["row"], "adtvCr"))
laneB.sort(key=lambda x: (0 if (_adtv(x) is not None and _adtv(x) >= 5) else 1,
                          -(x["rs63Pctile"] if x["rs63Pctile"] is not None else -1),
                          -x["c63"],
                          -(x["wStageSinceSess"] if x["wStageSinceSess"] is not None else -1),
                          str(x["symbol"])))
laneB.sort(key=lambda x: (-x["have"],
                          -(x["rs63Pctile"] if x["rs63Pctile"] is not None else -1),
                          -x["c63"],
                          -(x["wStageSinceSess"] if x["wStageSinceSess"] is not None else -1),
                          str(x["symbol"])))

# ── Lane C — fresh listings (mirrors app.js) ────────────────────────────────
laneC = []
_ir = D.get("ipoRadar") or {}
for f in (_ir.get("fresh") or []):
    if not f or not f.get("symbol"):
        continue
    since_first = num(f.get("sinceFirstClosePct"))
    t3 = num(f.get("turnover3dCr"))
    pat = f.get("pattern") if isinstance(f.get("pattern"), dict) else None
    p_state = str(pat.get("state") or "") if pat else ""
    dims = [
        {"key": "age-matched-return", "ok": bool(since_first is not None and since_first > 0),
         "why": f"since first close {since_first}%"},
        {"key": "participation", "ok": bool(t3 is not None and t3 > 0),
         "why": "turnover unknown" if t3 is None else f"3-session turnover ₹{t3}Cr"},
        {"key": "holding/contracting", "ok": bool(p_state and "no contraction" not in p_state.lower()),
         "why": p_state or "pattern state unknown"},
    ]
    laneC.append({
        "kind": "ipo", "lane": "C", "symbol": f.get("symbol"), "ipo": f,
        "listed": f.get("listed"), "ageSessions": num(f.get("ageSessions")),
        "sinceFirstClosePct": since_first, "turnover3dCr": t3,
        "stage": f.get("stage"), "blockingReason": f.get("blockingReason"),
        "patternState": p_state or None,
        "dims": dims, "have": sum(1 for x in dims if x["ok"]),
    })
laneC.sort(key=lambda x: (-x["have"],
                          -(x["sinceFirstClosePct"] if x["sinceFirstClosePct"] is not None else -1),
                          -(x["turnover3dCr"] if x["turnover3dCr"] is not None else -1),
                          str(x["symbol"])))

# ── merge, dedupe, budget (same as the JS) ──────────────────────────────────
seen, merged = set(), []
for x in laneB + laneC + laneA:
    key = ("T:" + str(x["name"])) if x["kind"] == "theme" else ("S:" + str(x["symbol"]))
    if key in seen:
        continue
    seen.add(key)
    merged.append(x)

TOP, PER_THEME = 5, 2
def theme_key_of(x):
    if x["kind"] == "theme":
        return x["name"]
    if x["kind"] == "ipo":
        return "IPO:" + str(x.get("symbol") or "?")
    return (g(x["row"], "sub") or "(none)") if x.get("row") is not None else "(none)"

per_theme, top, rest = {}, [], []
reserved_ids = set()


def take(x):
    k = theme_key_of(x)
    n = per_theme.get(k, 0)
    if n >= PER_THEME:
        return False
    top.append(x)
    per_theme[k] = n + 1
    return True


# pass 1 — reserve one slot per lane that has a qualifying candidate
for lane_list in (laneA, laneB, laneC):
    if len(top) >= TOP:
        break
    cand = next((x for x in lane_list if id(x) not in reserved_ids), None)
    if cand is None:
        continue
    if take(cand):
        reserved_ids.add(id(cand))
# pass 2 — fill remaining slots from the merged ranked list
for x in merged:
    if len(top) >= TOP:
        break
    if id(x) in reserved_ids:
        continue
    take(x)
# pass 3 — everything not shown, in merged order
shown_ids = {id(x) for x in top}
for x in merged:
    if id(x) not in shown_ids:
        rest.append(x)

visible = {id(x): k + 1 for k, x in enumerate(top)}


def plan_state(x):
    """The receipt must separate plan withholding from not being observed at all.
    `planFor` lives in the UI; here the plan is read from the row's own published
    fields, which is what the UI annotates from, and the distinction is kept explicit."""
    if x["kind"] == "theme":
        return "n/a (theme lane)"
    fam = x.get("planFamily")
    if not fam:
        return "plan withheld: no published family for this row"
    if x.get("rrShortfall") is True:
        return "plan published, flagged rrShortfall (target below the plan's min R:R)"
    return "plan published"


def timing_state(x):
    """Spec D1c: until an ADR-distance rule is frozen and replayed, show a RAW distance
    and `unknown` — never a manufactured `timely` / `strong, wait` bucket."""
    if x["kind"] != "stock":
        return {"state": "unknown", "raw": None}
    piv, px = x.get("planPivot"), x.get("px")
    if piv and px:
        return {"state": "unknown", "raw": {"to_plan_pivot_pct": round((piv - px) / px * 100, 2)}}
    return {"state": "unknown", "raw": None}


def observed_fields(x):
    if x["kind"] == "theme":
        return {k: x.get(k) for k in ("burstN", "burstNMembers", "burstNEligible", "thrustN",
                                      "flowUpFrac", "groupRs", "medianC", "burstValidated")}
    return {k: x.get(k) for k in ("c7", "c21", "c63", "c126", "rs63Pctile", "rs20Pctile",
                                  "wStageTxt", "wStageSinceSess", "distHi", "px")}


def gate_reasons(x):
    if x["kind"] != "stock":
        return []
    out = []
    if not x["setups"]:
        out.append("no setup tag on this row (this lane does not require one)")
    for h in x["hazards"]:
        out.append(f"execution constraint: {h}")
    if x["isT2T"]:
        out.append("execution constraint: trade-to-trade tape")
    if x["circuit"] and x["circuit"] != "NONE":
        out.append(f"execution constraint: circuit {x['circuit']}")
    if x["have"] < 2:
        out.append("move-quality: fewer than two evidenced dimensions")
    return out


def record(x, status):
    rec = {
        "source_session": session,
        "symbol": x.get("symbol") or x.get("name"),
        "kind": x["kind"],
        "lane": x["lane"],
        "observed_fields": observed_fields(x),
        "move_quality_dimensions": {"evidenced": x["have"], "of": 3,
                                    "detail": [{"key": dd["key"], "ok": dd["ok"], "why": dd["why"]} for dd in x["dims"]]},
        "timing_state": timing_state(x),
        "rank": (merged.index(x) + 1),
        "visible_position": visible.get(id(x)),
        "plan_state": plan_state(x),
        "gate_reasons": gate_reasons(x),
        "status": status,
    }
    return rec


receipts = [record(x, "shown") for x in top] + [record(x, "outside top-five budget") for x in rest]

# investigation cases from the owner's screenshots + brief
CASES = ["MAWANASUG", "UTTAMSUGAR", "DHAMPURSUG", "AVADHSUGAR", "UGARSUGAR", "RAJSREESUG",
         "WELCORP", "WELSPUNLIV", "WELENT", "COFORGE", "NAZARA", "LLOYDSENT", "HBLENGINE"]
by_sym = {}
for r in data:
    by_sym[str(g(r, "s")).upper()] = r
investigation = []
in_receipt = {rec["symbol"] for rec in receipts}
for sym in CASES:
    r = by_sym.get(sym)
    if r is None:
        investigation.append({"symbol": sym, "status": "not in discovery: absent from the payload universe"})
        continue
    if sym in in_receipt:
        rec = next(x for x in receipts if x["symbol"] == sym)
        investigation.append({"symbol": sym, "status": "in discovery: " + rec["status"],
                              "lane": rec["lane"], "visible_position": rec["visible_position"],
                              "rank": rec["rank"], "plan_state": rec["plan_state"],
                              "move_quality_dimensions": rec["move_quality_dimensions"]})
        continue
    # explain the omission precisely
    c63 = num(g(r, "c63"))
    stage = str(g(r, "wStageTxt") or "")
    grp = g(r, "grpBurst")
    if c63 is None:
        why = "not in discovery: no valid c63"
    elif "advancing" not in stage.lower():
        why = f"not in discovery: not an advancing Stage-2 row (wStageTxt={stage or 'unknown'})"
    else:
        why = "not in discovery: lane B qualified but fell outside the ranked set"
    if grp == "BURST":
        why += " (its sub-industry does carry grpBurst=BURST, so its THEME is shown in lane A)"
    investigation.append({"symbol": sym, "status": why, "setups": g(r, "setups") or [],
                          "planFamily": g(r, "planFamily"), "grpBurst": grp})

receipt = {
    "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "source_artifact": str(ART),
    "source_sha256": sha,
    "source_bytes": ART.stat().st_size,
    "source_session": session,
    "session_dates_tail": session_dates[-3:],
    "spec": "design/SATMAPS_V1_CONSOLIDATED_SPEC_2026-09-28.md §4 D1/D1c/D2",
    "top_budget": TOP,
    "per_theme_cap": PER_THEME,
    "rs_floor": RS_FLOOR,
    "counts": {"laneA_themes": len(laneA), "laneB_stocks": len(laneB),
               "laneB_near_miss": len(laneB_near),
               "merged": len(merged), "shown": len(top), "rest": len(rest)},
    "receipts": receipts,
    "investigation_cases": investigation,
}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False, default=str), encoding="utf-8")

print(f"session {session}   artifact sha {sha[:16]}…")
print(f"lane A (BURST themes): {len(laneA)}   lane B (persistent leaders): {len(laneB)}   merged {len(merged)}")
print(f"shown in the top strip: {len(top)} (budget {TOP}, max {PER_THEME} per theme)   rest: {len(rest)}")
print("\n--- SHOWN ---")
for k, x in enumerate(top, 1):
    nm = x.get("symbol") or x.get("name")
    print(f"  {k}. [{x['lane']}] {nm:<14} dims {x['have']}/3   plan: {plan_state(x)[:62]}")
print("\n--- investigation cases ---")
for c in investigation:
    print(f"  {c['symbol']:<12} {c['status'][:104]}")
print(f"\nreceipt -> {OUT}")
