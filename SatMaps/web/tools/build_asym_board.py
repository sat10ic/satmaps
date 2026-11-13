#!/usr/bin/env python3
"""Asymmetry board (13 Nov 2026): tonight's liquid stocks in R terms, and ONLY the names from rows of design/data/asym_map.json that
passed the written rule (stated in _meta). Uses the latest session in the store and nothing after it.
For every liquid stock (fund-like instruments excluded, as in the map): its type and tonight's market state; the LOW3 and ADR1 stops
from tonight's bars; risk % for an entry at tonight's close (the tested entry is TOMORROW's open, so the real risk moves with the gap);
the +3R and +5R prices; "room" = distance from tonight's close up to the highest high of the 120 sessions BEFORE tonight, in R of the
LOW3 stop (how many R of clear air before prior supply; null = already above all of it).
The board lists a name only when it falls in a passing row tonight AND its stop for that row is inside the tested bounds (risk between
0.5 and 2.5 normal days; a structure stop tighter than 0.5 normal days is widened to it, as in the test). If no row passes, the board
is empty and says so, with the three nearest misses. The "geometry" list (small LOW3 risk, near the 20-session high, room above) is
shown regardless and is NOT a tested edge.
Usage: BHAV=<folder> python web/tools/build_asym_board.py
"""
import json, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
from stalk_core import load_panel, score_day, PUB, DATA, TOP_N
import engine_rules as ER
import asym_core as A
MAP, OUT = DATA / "asym_map.json", PUB / "asym_board.json"
GEOMETRY_N, GEO_BELOW, GEO_ROOM = 25, 1.0, 5.0
r2 = lambda x, n=2: None if x is None or not np.isfinite(x) else round(float(x), n)


def tonight_members(P, t, S, Sprev, rows_pass, uni, ty, tv, ctx):
    """{row id: set of stock indices} for the passing rows, tonight"""
    out = {}
    need_sets = {r["select"]["set"] for r in rows_pass if r["select"]["kind"] == "set"}
    sig = {}
    if need_sets and Sprev is not None:                                   # replay the lockout over the last 30 sessions, as the paper ledger does
        lock = ER.Lockout(); prev = score_day(P, t - 31)
        for u in range(t - 30, t + 1):
            Su = S if u == t else score_day(P, u)
            if Su is None or prev is None: prev = Su; continue
            sg = ER.day_signals(P, u, Su, prev, ctx)
            for s in need_sets:
                for j, _, _ in sg[s]:
                    if lock.take(s, u, j) and u == t: sig.setdefault(s, set()).add(j)
            prev = Su
    top, fire = set(), set()
    if any(r["select"]["kind"] in ("stalk_top12", "stalk_fire") for r in rows_pass):
        def top_of(Su):
            g0 = np.where(Su["gate"])[0]; return set(g0[np.argsort(-Su["score"][g0], kind="stable")][:TOP_N].tolist())
        top = top_of(S); listed = set()
        for u in range(t - 5, t):
            Su = score_day(P, u)
            if Su is not None: listed |= top_of(Su)
        fire = {j for j in np.where(S["liq"] & (P.AC[t] >= S["pivot"]) & (P.cir[t] >= 0.7))[0] if j in listed}
    for r in rows_pass:
        sl = r["select"]; k = sl["kind"]
        if k == "cell": m = set(np.where(uni & (ty == A.TYPES.index(sl["type"])))[0]) if S["state"] == sl["state"] else set()
        elif k == "set": m = sig.get(sl["set"], set()) & set(np.where(uni)[0])
        elif k == "stalk_top12": m = top & set(np.where(uni)[0])
        elif k == "stalk_fire": m = fire & set(np.where(uni)[0])
        elif k == "trait":
            x = tv[sl["trait"]]; um = uni if sl["universe"] == "ALL" else uni & (ty == A.TYPES.index(sl["universe"]))
            with np.errstate(invalid="ignore"):
                lo_ok = np.ones(P.N, bool) if sl["first"] else (x >= sl["lo"]); hi_ok = np.ones(P.N, bool) if sl["last"] else (x < sl["hi"])
            m = set(np.where(um & np.isfinite(x) & lo_ok & hi_ok)[0])
        else: m = set()
        out[r["id"]] = m
    return out


def main():
    P = load_panel(); t = P.T - 1; date = str(P.dates[t]); S = score_day(P, t); amap = json.loads(MAP.read_text(encoding="utf-8"))
    mm = amap["_meta"]; rows = {r["id"]: r for r in amap["rows"]}
    meta = {"built_by": "web/tools/build_asym_board.py", "session": date, "map_built_on": mm["generated_on_session"], "map_window": mm["window"], "pass_rule": mm["pass_rule"],
            "entry_note": "Risk %, stops and R prices use tonight's close as the entry. The tested trade enters at TOMORROW's open: a gap moves the real risk (a gap up widens it, a gap down narrows it; an open at or under a structure stop was widened to 0.5 normal days in the test).",
            "room_note": "room = (highest high of the 120 sessions before tonight - tonight's close) / LOW3 risk; null = tonight's close is above all of it (no prior supply in 120 sessions).",
            "geometry_note": f"GEOMETRY ONLY, not a tested edge: the {GEOMETRY_N} liquid names with the smallest LOW3 risk % (after the 0.5-normal-day floor; too-wide stops excluded) that sit within {GEO_BELOW:g} normal day of their prior 20-session high (above or below) with at least {GEO_ROOM:g}R of room or no prior supply.",
            "paper_only": True, "not_advice": "A research list for paper trading; no orders."}
    if S is None:
        OUT.write_text(json.dumps({"_meta": meta | {"status": "tonight's session could not be scored"}, "board": [], "geometry": []}, indent=1), encoding="utf-8"); print("board: session not scored"); return
    ctx = ER.prep(P); first = ctx["first"]; AC, AH, AL = P.AC, P.AH, P.AL; f = P.C[t] / AC[t]
    uni = S["liq"] & ~A.fund_like(P, t); ty = A.stock_types(P, t, S, first); tv = A.traits(P, t, S, ctx["lDQ"]); adr = S["adr"]; js = np.arange(P.N)
    px = AC[t]
    stops = {}
    for sk in ("LOW3", "ADR1", "MID", "CL15", "LOW5P"):
        st = A.stop_raw(P, sk, t, js, px, adr); st, wid, tw, under = A.apply_bounds(px, st, adr); stops[sk] = (st, wid, tw)
    with np.errstate(invalid="ignore", divide="ignore"):
        hi_prior = np.nanmax(AH[t - 120:t], axis=0); rk3 = px - stops["LOW3"][0]
        room = np.where(px >= hi_prior, np.nan, (hi_prior - px) / rk3)
    def card(j, row_ids):
        st3, w3, tw3 = (a[j] for a in stops["LOW3"]); sa = stops["ADR1"][0][j]; c = f[j]; cell = rows.get(f"B|{A.TYPES[ty[j]]}|{S['state']}|LOW3", {})
        rec = None
        if cell:
            rec = {"row": cell["id"], "n": cell.get("n"), "days": cell.get("days"), "episodes": cell.get("episodes"), "p_3r_pct": (cell.get("p_hit_pct") or {}).get("3R"),
                   "net_mean_r_half3": cell.get("day_net_mean_r_primary_exit"), "excess_vs_base": (cell.get("excess") or {}).get("HALF3_TRAIL"), "q": cell.get("q"), "passes": cell.get("passes")}
        return {"sym": P.syms[j], "type": A.TYPES[ty[j]], "market": S["state"], "close": r2(P.C[t, j]), "normal_day_pct": r2(adr[j], 2),
                "low3": {"stop": r2(st3 * c), "risk_pct": r2((px[j] - st3) / px[j] * 100), "widened_to_floor": bool(w3), "too_wide": bool(tw3), "plus3r": r2((px[j] + 3 * (px[j] - st3)) * c), "plus5r": r2((px[j] + 5 * (px[j] - st3)) * c)},
                "adr1": {"stop": r2(sa * c), "risk_pct": r2((px[j] - sa) / px[j] * 100), "plus3r": r2((px[j] + 3 * (px[j] - sa)) * c), "plus5r": r2((px[j] + 5 * (px[j] - sa)) * c)},
                "room_r": r2(room[j], 1), "no_prior_supply_120": bool(px[j] >= hi_prior[j]), "below_20d_high_adr": r2(S["below"][j], 2), "cell_record": rec, "passing_rows": row_ids}
    rows_pass = [rows[i] for i in mm["passing_rows"]]
    board = []; by = {}
    if rows_pass:
        mem = tonight_members(P, t, S, score_day(P, t - 1), rows_pass, uni, ty, tv, ctx)
        for rid, ms in mem.items():
            sk = rows[rid]["stop"]
            for j in ms:
                if stops[sk][2][j] or not np.isfinite(stops[sk][0][j]): continue          # outside the tested trade (too wide tonight)
                by.setdefault(j, []).append(rid)
        board = sorted((card(j, sorted(v)) for j, v in by.items()), key=lambda c: (-len(c["passing_rows"]), c["low3"]["risk_pct"] if c["low3"]["risk_pct"] is not None else 99))
        meta["status"] = f"{len(rows_pass)} rows pass the written rule; {len(board)} names fall in them tonight with a stop inside the tested bounds"
        meta["passing_rows"] = [{"id": r["id"], "label": r["label"], "n": r["n"], "days": r["days"], "episodes": r["episodes"], "p_3r_pct": r["p_hit_pct"]["3R"], "net_mean_r_half3": r["day_net_mean_r_primary_exit"],
                                 "excess_vs_base": r["excess"]["HALF3_TRAIL"], "excess_before_cost": r.get("excess_gross_primary_exit"), "late": r["excess_late"], "q": r["q"], "names_tonight": sum(1 for c in board if r["id"] in c["passing_rows"])} for r in rows_pass]
    else:
        meta["status"] = "Nothing passes the written rule. The board is empty on purpose: no names are shown from rows that did not pass."
    meta["nearest_misses"] = mm["nearest_misses"]
    geo = []
    with np.errstate(invalid="ignore"):
        rp = (px - stops["LOW3"][0]) / px * 100
        ok = uni & ~stops["LOW3"][2] & np.isfinite(rp) & (np.abs(S["below"]) <= GEO_BELOW) & ((px >= hi_prior) | (room >= GEO_ROOM))
    on_board = {c["sym"]: c["passing_rows"] for c in board}
    for j in np.where(ok)[0][np.argsort(rp[ok], kind="stable")][:GEOMETRY_N]: geo.append(card(j, on_board.get(P.syms[j], [])))
    out = {"_meta": meta, "board": board, "geometry": geo}
    txt = json.dumps(out, indent=1); OUT.write_text(txt, encoding="utf-8")
    print(f"asym board {date}: {meta['status']}; geometry {len(geo)} names")


if __name__ == "__main__":
    main()
