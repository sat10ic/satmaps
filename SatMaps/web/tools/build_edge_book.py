"""Edge book: which setup families have after-cost evidence in tonight's market regime, and which of
tonight's names belong to them.

Reads only files that ship with the repo (runs on the cloud copy and locally):
  design/data/EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json  16-year trade tape, validation 2020+, after-cost net R per
                                                         family x regime x entry style x exit policy (KEEP = CI low > 0)
  design/data/snipe_ledger.jsonl                         leader dip-buy paper ledger (per-trade net R)
  web/public/data/setups.json                            tonight's plans, regime breadth, live trigger outcomes
Writes web/public/data/edge_book.json. No rule, rank or size is changed anywhere; this is a read-only lens.

Regime rule is the edge table's own (design/ENGINE_CORE_AUDIT_2026-09-27.md section 2): share of liquid names above
their 50-day average, BULL >= 60, BEAR <= 40, else CHOP.
Robustness notes (eras, close-fill dependence, multiple testing) are transcribed from that audit, sections 2, 6, 7.
"""
import collections
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "design" / "data"
PUB = ROOT / "web" / "public" / "data"

NAMES = {
    "BASE_ON_BASE": "Base on base", "EP": "Results-day jump", "UNDERCUT_RALLY": "Undercut and rally",
    "HVC_RECLAIM": "Big-volume-day reclaim", "MA_RECLAIM": "20-day-line reclaim",
    "MA_PULLBACK": "10/20-day pullback", "FLAT_BASE_CHEAT": "Flat-base early entry",
    "IPO": "New-listing base", "SQUEEZE": "Tight squeeze", "AVWAP_PP": "Pocket pivot at anchored average",
}
# plan keys in setups.json that belong to an edge-table family
PLAN_FAMILY = {"BASE_ON_BASE": "BASE_ON_BASE", "UNDERCUT_RALLY": "UNDERCUT_RALLY", "HVC_RECLAIM": "HVC_RECLAIM",
               "MA_RECLAIM": "MA_RECLAIM", "MA_PULLBACK": "MA_PULLBACK", "FLAT_BASE_CHEAT": "FLAT_BASE_CHEAT",
               "SQUEEZE": "SQUEEZE", "IPO_SETUP": "IPO", "IPO_BREAKOUT": "IPO", "EP_EVENT": "EP", "EP_DELAYED": "EP",
               "EP_AHEAD": "EP"}
ENTRY_WORDS = {
    "E1": "buy-stop above the trigger next session (skipped if it opens more than half a normal day above)",
    "E2": "buy at the close on the day it closes at or above the trigger and in the top 30% of the day's range",
    "E3": "E3 entry (see design/lab/results/row_01.md)",
}
EXIT_WORDS = {
    "P6": "no target, no partial sale: once a close is 1R up, trail the stop under the lowest low of the last 3 "
          "finished days; out at the stop or after 63 sessions",
}
# design/ENGINE_CORE_AUDIT_2026-09-27.md section 7 (top net-KEEP cells): mean (CI low) per era, concentration.
AUDIT_ERAS = {
    ("BASE_ON_BASE", "BULL", "E2", "P6"): {"disc_2010_19": [0.073, -0.093], "val_2020_22": [0.611, 0.372], "val_2023_26": [0.266, 0.142], "top5_share_pct": 23, "next_open_net_r": 0.247},
    ("EP", "BEAR", "E2", "P6"): {"disc_2010_19": [-0.099, -0.249], "val_2020_22": [1.141, 0.478], "val_2023_26": [0.272, -0.008], "top5_share_pct": 52, "next_open_net_r": 0.101},
    ("UNDERCUT_RALLY", "BEAR", "E2", "P6"): {"disc_2010_19": [-0.480, -0.599], "val_2020_22": [1.015, 0.383], "val_2023_26": [0.253, 0.027], "top5_share_pct": 38, "next_open_net_r": 0.458},
    ("BASE_ON_BASE", "CHOP", "E2", "P6"): {"disc_2010_19": [0.199, 0.058], "val_2020_22": [0.901, 0.492], "val_2023_26": [0.144, -0.046], "top5_share_pct": 23},
    ("HVC_RECLAIM", "BEAR", "E2", "P6"): {"disc_2010_19": [-0.862, -1.878], "val_2020_22": [1.242, 0.399], "val_2023_26": [0.217, -0.069], "top5_share_pct": 67},
    ("BASE_ON_BASE", "BEAR", "E2", "P6"): {"disc_2010_19": [-0.420, -1.339], "val_2020_22": [0.662, 0.336], "val_2023_26": [0.253, 0.031], "top5_share_pct": 35},
    ("UNDERCUT_RALLY", "BULL", "E2", "P6"): {"disc_2010_19": [-0.145, -0.419], "val_2020_22": [0.163, -0.157], "val_2023_26": [0.981, 0.505], "top5_share_pct": 37},
    ("EP", "BULL", "E2", "P6"): {"next_open_net_r": -0.144},
}
AUDIT_SOURCE = "design/ENGINE_CORE_AUDIT_2026-09-27.md sections 2, 6, 7"


def regime_of(breadth_pct):
    if breadth_pct is None:
        return None
    return "BULL" if breadth_pct >= 60 else "BEAR" if breadth_pct <= 40 else "CHOP"


def grade(cell, eras):
    """Plain strength word for a KEEP cell, from the audit's era table when the cell is in it."""
    if cell["verdict"] != "KEEP":
        return None
    if not eras or "val_2023_26" not in eras:
        return "held 2020-26"
    recent_lo = eras["val_2023_26"][1]
    disc_mean = eras["disc_2010_19"][0]
    if recent_lo > 0 and disc_mean > 0:
        return "held in every era"
    if recent_lo > 0:
        return "held 2020-26, not 2010-19"
    return "held 2020-22, weaker since"


def dip_buy_by_washout_age():
    """Leader dip-buy paper ledger, split by sessions since the last washout day; CI by flush-episode blocks."""
    path = DATA / "snipe_ledger.jsonl"
    if not path.exists():
        return None
    rows = [json.loads(line) for line in path.open(encoding="utf-8")]
    sessions = sorted({r["session"] for r in rows})
    idx = {s: i for i, s in enumerate(sessions)}
    scored = [r for r in rows if r.get("outcome") and r["outcome"].get("netR") is not None and r.get("daysSinceFlush") is not None]

    def bucket(d):
        return "0-2" if d <= 2 else "3-5" if d <= 5 else "6-10" if d <= 10 else "11-20" if d <= 20 else "21+"

    rng = random.Random(7)
    out = []
    for b in ["0-2", "3-5", "6-10", "11-20", "21+"]:
        sel = [r for r in scored if bucket(r["daysSinceFlush"]) == b]
        eps = collections.defaultdict(list)
        for r in sel:
            eps[idx[r["session"]] - r["daysSinceFlush"]].append(r["outcome"]["netR"])
        groups = list(eps.values())
        if not sel:
            continue
        mean = sum(sum(g) for g in groups) / len(sel)
        boots = []
        for _ in range(4000):
            pick = [rng.choice(groups) for _ in groups]
            boots.append(sum(sum(g) for g in pick) / sum(len(g) for g in pick))
        boots.sort()
        out.append({"sessions_since_washout": b, "n": len(sel), "mean_net_r": round(mean, 3),
                    "episodes": len(groups), "episodes_positive": sum(1 for g in groups if sum(g) / len(g) > 0),
                    "ci90_by_episode": [round(boots[200], 3), round(boots[3800], 3)]})
    return {"source": "design/data/snipe_ledger.jsonl", "window": [scored[0]["session"], scored[-1]["session"]] if scored else None,
            "n_scored": len(scored), "unit": "net R per trade after costs", "buckets": out}


def main():
    table = json.loads((DATA / "EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json").read_text(encoding="utf-8"))
    setups = json.loads((PUB / "setups.json").read_text(encoding="utf-8"))
    ctx = (setups.get("regime") or {}).get("context") or {}
    breadth = ctx.get("breadthPct")
    regime = regime_of(breadth)

    by_fam = collections.defaultdict(dict)  # family -> regime -> best cell (KEEP by CI low, else the E2/P6 cell)
    for c in table["cells"]:
        slot = by_fam[c["family"]].setdefault(c["regime"], {"keep": None, "ref": None})
        if c["verdict"] == "KEEP" and (slot["keep"] is None or c["ciLo_val"] > slot["keep"]["ciLo_val"]):
            slot["keep"] = c
        if c["style"] == "E2" and c["policy"] == "P6":
            slot["ref"] = c

    live = {e["setupType"]: e for e in setups.get("setupTypeEdge") or []}
    stocks = setups.get("stocks") or {}
    tonight = collections.defaultdict(list)
    for sym, s in stocks.items():
        for plan_key, plan in (s.get("plans") or {}).items():
            fam = PLAN_FAMILY.get(plan_key)
            if not fam or not isinstance(plan, dict):
                continue
            px, dcr, pivot = s.get("px"), s.get("dcr"), plan.get("pivot")
            past = plan.get("pastAdr")
            # close-entry test as far as one session's payload can show it: closed at or above the trigger, no more than
            # one normal day past it, and in the top 30% of the day's range
            closed_strong = bool(px is not None and pivot is not None and dcr is not None and past is not None
                                 and px >= pivot and 0 <= past <= 1.0 and dcr >= 0.7)
            tonight[fam].append({"s": sym, "plan": plan_key, "state": plan.get("state"), "pivot": pivot, "stop": plan.get("stop"),
                                 "px": px, "dcr": dcr, "past_adr": plan.get("pastAdr"), "stop_pct": plan.get("stopPct"),
                                 "adtv_cr": s.get("adtv"), "rs": s.get("rs"), "theme": s.get("th"),
                                 "hard_block": bool(s.get("hard")), "liquid": bool((s.get("adtv") or 0) >= 5),
                                 "closed_strong_today": closed_strong})

    families = []
    for fam in sorted(by_fam, key=lambda f: NAMES.get(f, f)):
        regs = {}
        for reg in ("BULL", "CHOP", "BEAR"):
            slot = by_fam[fam].get(reg) or {}
            cell = slot.get("keep") or slot.get("ref")
            if not cell:
                continue
            eras = AUDIT_ERAS.get((fam, reg, cell["style"], cell["policy"]))
            regs[reg] = {"verdict": cell["verdict"], "entry": cell["style"], "exit": cell["policy"], "n": cell["n_val"],
                         "mean_net_r": None if cell["mean_val"] is None else round(cell["mean_val"], 3),
                         "ci_low": None if cell["ciLo_val"] is None else round(cell["ciLo_val"], 3),
                         "ci_high": None if cell["ciHi_val"] is None else round(cell["ciHi_val"], 3),
                         "strength": grade(cell, eras), "eras": eras}
        here = regs.get(regime) if regime else None
        if here and here["verdict"] == "KEEP":
            word = "edge here"
        elif any(r["verdict"] == "KEEP" for r in regs.values()):
            word = "edge in another market"
        elif here and here["verdict"] == "INSUFFICIENT":
            word = "too few cases"
        else:
            word = "no edge on file"
        names = [n for n in tonight.get(fam, []) if not n["hard_block"] and n["liquid"]]  # Rs 5 Cr a day or more
        at = [n for n in names if n["state"] == "at"]
        strong = [n for n in names if n["closed_strong_today"]]
        names_sorted = sorted(names, key=lambda n: (not n["closed_strong_today"], n["state"] != "at", -(n["rs"] or 0)))
        lv = live.get(fam) or (live.get("EP_EVENT") if fam == "EP" else None)
        families.append({"family": fam, "name": NAMES.get(fam, fam), "tonight_word": word, "by_regime": regs,
                         "live_15_sessions": None if not lv else {"n": lv.get("meanR15dN"), "mean_net_r": lv.get("meanR15d"),
                                                                 "ci95": lv.get("meanR15dCI95"), "status": lv.get("status")},
                         "tonight": {"with_plan": len(names), "at_trigger": len(at), "closed_strong_today": len(strong),
                                     "names": names_sorted[:15]}})
    order = {"edge here": 0, "edge in another market": 1, "too few cases": 2, "no edge on file": 3}
    families.sort(key=lambda f: (order[f["tonight_word"]], -((f["by_regime"].get(regime) or {}).get("ci_low") or -9)))

    fam_word = {f["family"]: f["tonight_word"] for f in families}
    desk = []
    for row in setups.get("deskBoard") or []:
        plan_key = row.get("setupType") or row.get("type")
        fam = PLAN_FAMILY.get(plan_key, plan_key)
        desk.append({"s": row.get("s") or row.get("symbol"), "plan": plan_key, "family": fam, "tonight_word": fam_word.get(fam, "no edge on file")})

    special = None
    sp = DATA / "special_sessions.json"
    if sp.exists():
        try:
            raw = json.loads(sp.read_text(encoding="utf-8"))
            items = raw.get("sessions", raw) if isinstance(raw, dict) else raw
            for it in (items.values() if isinstance(items, dict) else items):
                if isinstance(it, dict) and (it.get("date") or it.get("session")) == setups.get("session"):
                    special = it.get("kind") or it.get("type") or "special session"
            if isinstance(items, dict) and setups.get("session") in items and special is None:
                special = "special session"
        except Exception:
            special = None

    book = {
        "special_session": special,
        "_meta": {"built_by": "web/tools/build_edge_book.py", "session": setups.get("session"),
                  "sources": ["design/data/EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json", "design/data/snipe_ledger.jsonl",
                              "web/public/data/setups.json", AUDIT_SOURCE],
                  "note": "Backtest evidence (validation 2020+, after costs), not forward-proven. A lens only: no rank, rule or size is changed."},
        "regime": {"label": regime, "breadth_pct": breadth, "rule": "share of liquid names above their 50-day average: 60 or more = BULL, 40 or less = BEAR, else CHOP"},
        "table": {"val_start": table.get("val_start"), "unit": "mean net R per trade after costs", "keep_rule": "bootstrap CI low above 0",
                  "tally": table.get("tally"), "trade_tape": table.get("source")},
        "entry_words": ENTRY_WORDS, "exit_words": EXIT_WORDS,
        "cautions": [
            "Most of the close-entry edge is the overnight move: across the close-entry cells with an edge the trade made +0.291 R filled at the close and +0.013 R filled at the next open. Buy in the last minutes or the post-close session, not next morning.",
            "After multiple-testing correction about 12 to 18 of the 74 cells with an edge survive; base on base in a rising market is the one family that survives the strictest test.",
            "45 of those 74 cells lost money in 2010-19. Read the era columns before trusting a cell.",
            "8.27% of simulated stop exits fall on a locked (circuit) day where no sale could fill.",
        ],
        "cautions_source": AUDIT_SOURCE,
        "families": families,
        "desk_check": {"rows": desk, "with_edge_here": sum(1 for d in desk if d["tonight_word"] == "edge here"), "total": len(desk)},
        "dip_buy_by_washout_age": dip_buy_by_washout_age(),
    }
    out = PUB / "edge_book.json"
    out.write_text(json.dumps(book, indent=1), encoding="utf-8")
    print("wrote", out.relative_to(ROOT), "| regime", regime, breadth)
    for f in families:
        here = f["by_regime"].get(regime) or {}
        print(f"  {f['family']:16} {f['tonight_word']:24} here: {here.get('verdict')} {here.get('entry')}/{here.get('exit')} n {here.get('n')} mean {here.get('mean_net_r')} lo {here.get('ci_low')}"
              f" | tonight plan {f['tonight']['with_plan']} at {f['tonight']['at_trigger']} strong-close {f['tonight']['closed_strong_today']}")
    print("  desk:", [(d["s"], d["family"], d["tonight_word"]) for d in desk])


if __name__ == "__main__":
    main()
