#!/usr/bin/env python3
"""Polymorphic read (14 Nov 2026): the engine's nightly output. For the latest session in the NSE daily-file store, using nothing after
its close: (1) MARKET, the environment tonight; (2) PLAYBOOKS, the routing table as data, each with its measured record per market
state; (3) one row per universe stock: its state vector, the playbook it routes to and why, the audited evidence for its cell (and
its overlay), its plan levels, flags and the empty extension slots; (4) BOARD, the first view derived from the rows. Definitions and
routing: web/tools/poly_core.py. Evidence: design/data/asym_map.json, design/data/explosion_signs.json, design/data/asym_portfolio.json
(read, never written). Research output, not a recommendation to trade.
Writes web/public/data/poly_read.json and an identical copy at design/data/poly_read.json.
Usage: BHAV=<folder of NSE daily files> python3 web/tools/build_poly_read.py
"""
import hashlib, json, sys, warnings
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
from stalk_core import score_day, PUB, DATA, ROOT
from panel_fixed import load_panel, PRICE_LOADER, LOADER_NOTE   # adjusted chain carried across missing sessions (15 Nov 2026); poly_core takes the panel as an argument and is not edited
import asym_core as A
import explosion_core as X
import poly_core as PC
import build_tier_corrections as TC   # dated tier corrections on top of the audited study files (16 Nov 2026); poly_core is not edited
warnings.simplefilter("ignore", RuntimeWarning)

OUT_PUB, OUT_KEEP = PUB / "poly_read.json", DATA / "poly_read.json"
F_MAP, F_EXP, F_PORT = DATA / "asym_map.json", DATA / "explosion_signs.json", DATA / "asym_portfolio.json"
F_RES, F_FNO, F_SETUPS = DATA / "feeds" / "ep_earnings_merged.jsonl", DATA / "feeds" / "fno_symbols.jsonl", PUB / "setups.json"
F_CORES = [H / "stalk_core.py", H / "panel_fixed.py", H / "asym_core.py", H / "explosion_core.py", H / "poly_core.py"]
F_AXES = PUB / "stock_axes.json"      # optional, built by build_stock_axes.py: DESCRIPTIVE values for three ext slots (15 Nov 2026)
F_TC = TC.OUT                          # optional: design/data/tier_corrections.json (absent = no correction)
AXES_NOTE = "descriptive reading from stock_axes.json (same session); not an audited study, no tier"


def ext_slots(sym, axes):
    """the six extension slots; base / vcp / presence carry stock_axes.json's descriptive values when that file holds tonight's session"""
    ext = {k: None for k in PC.EXT_SLOTS} | {"reason": PC.EXT_REASON}
    r = (axes or {}).get(sym)
    if not r: return ext
    b, g, d = r.get("base") or {}, r.get("garch") or {}, r.get("dvwap120") or {}
    if b.get("label"): ext["base"] = {"label": b["label"], "detail": b.get("detail"), "rule": "BASE_LABEL_v1", "descriptive": True, "tier": None}
    if g.get("word"): ext["vcp"] = {"volatility_word": g["word"], "garch_sigma_pct": g.get("sigma_pct"), "pctile_own_250": g.get("pctile_own_250"), "rule": "GARCH_VOL_v1",
                                    "descriptive": True, "tier": None, "note": "GARCH volatility squeeze reading, not a VCP pattern test"}
    if d.get("value") is not None: ext["presence"] = {"dvwap120": d["value"], "close_vs_dvwap120_pct": d.get("close_vs_pct"), "zone_flag": d.get("flag"),
                                                      "rule": "DVWAP120_v1 / DVWAP120_ZONE_v1", "descriptive": True, "tier": None}
    filled = [k for k in ("base", "vcp", "presence") if ext[k] is not None]
    if filled: ext["filled_descriptive"] = filled; ext["filled_note"] = AXES_NOTE; ext["reason"] = PC.EXT_REASON + " (slots left null)"
    return ext
SIZE_LIMIT = 3 * 1024 * 1024
LIMITS = [
    "Evidence window: one store of NSE daily files (December 2024 to November 2026); study 1's signals fall in 41 short market phases and study 2's late 40% holds one long falling stretch. Short phases make every per-state number fragile.",
    "No news or announced results dates: the results feed in the cloud copy is a filing calendar that ends where it was last refreshed; board-meeting dates and the content of results are not here.",
    "No intraday data: the order of events inside a day is unknown (the studies take the stop first, or give both bounds).",
    "The theme map is tonight's (setups.json) applied as it stands.",
    "The evidence comes from studies over the whole window, and tonight's board is read against it: it is NOT an out-of-sample forecast. History ranks; forward paper is the judge.",
    "The fund screen is a heuristic built from return correlations over the whole store (an instrument label that uses later data), as in both studies.",
    "Next-open plans use tonight's close as the reference entry; the measured entry is the next open, so a gap moves the real risk.",
]
NOT_ADVICE = "Research output. Not a recommendation to trade."


def md5(p):
    p = Path(p)
    return hashlib.md5(p.read_bytes()).hexdigest() if p.exists() else None


def file_info(p):
    p = Path(p)
    if not p.exists(): return {"file": str(p.relative_to(ROOT)), "exists": False}
    return {"file": str(p.relative_to(ROOT)), "md5": md5(p), "bytes": p.stat().st_size, "mtime_utc": datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%MZ")}


def load_inputs():
    """everything the build reads besides the daily files"""
    amap = json.loads(F_MAP.read_text(encoding="utf-8")); esig = json.loads(F_EXP.read_text(encoding="utf-8"))
    aport = json.loads(F_PORT.read_text(encoding="utf-8")) if F_PORT.exists() else None
    feed = [json.loads(l) for l in open(F_RES, encoding="utf-8")] if F_RES.exists() else []
    feed_last = max((r.get("filing_day") or "" for r in feed), default=None) or None
    fno = [json.loads(l) for l in open(F_FNO, encoding="utf-8")] if F_FNO.exists() else []
    ax = json.loads(F_AXES.read_text(encoding="utf-8")) if F_AXES.exists() else None
    mrows = {r["id"]: r.get("tier") for r in amap["rows"]}
    corrs = TC.load(F_TC, known_rows=set(mrows), tiers=mrows)      # absent file -> []; unknown row id / stale original tier -> SystemExit
    return {"corrections": corrs, "amap": amap, "esig": esig, "aport": aport, "feed": feed, "feed_last": feed_last,
            "axes_session": ((ax or {}).get("_meta") or {}).get("session"), "axes_rows": (ax or {}).get("rows"),
            "fno": {r["symbol"] for r in fno if r.get("symbol")}, "fno_date": max((r.get("as_of") or "" for r in fno), default=None) or None}


def day_cache(P, u):
    """(state, explosions in study 2's universe) for session u, cached on the panel (data at or before u only)"""
    c = getattr(P, "_POLYDAY", None)
    if c is None: c = P._POLYDAY = {}
    if u not in c:
        S = score_day(P, u) if u >= 62 else None
        if S is None: c[u] = (None, np.nan)
        else: c[u] = (S["state"], float((P._EV["expl"][u] & X.universe_mask(P, u, S)).sum()))
    return c[u]


# ---------------------------------------------------------------- dated tier corrections (design/data/tier_corrections.json, 16 Nov 2026)
# Applied AFTER poly_core.build_matrix, so poly_core and the audited study files stay as they are. A corrected cell carries the corrected
# pooled record (every figure from the correction file, read there by key from the check's JSON), the poly_core original under `original`,
# and a `correction` note. Figures the check holds no corrected value for stay as before and are named in correction.not_corrected.
CORR_KEYS = ("trades", "stocks", "days", "net_r_per_trade", "net_r_per_day", "excess_over_random_per_day", "q", "lacks_for_edge")


def correction_note(c, not_corrected=()):
    return {"date": c["date"], "original_tier": c["original_tier"], "corrected_tier": c["corrected_tier"], "short": c["tier_words"]["short"],
            "original_short": c["tier_words"]["original_short"], "reason": c["reason"], "file": str(F_TC.relative_to(ROOT)),
            "source": c["source"]["file"] + " " + "/".join(c["source"]["row_path"]), "audit_commit": c["audit_commit"], "note": TC.note(c),
            "not_corrected": list(not_corrected),
            "not_corrected_note": ("these figures are the audited study's, before the correction (the check holds no without-newly-liquid value for them; "
                                  "for concentration, the corrected row's five best stocks and its result without them are in concentration_after)") if not_corrected else None}


def correct_cell(ev, c):
    ev = dict(ev); rec = TC.corrected_record(c)
    orig = {k: ev[k] for k in ("tier", "tier_words", "tier_class") + CORR_KEYS if k in ev}
    for k in CORR_KEYS:
        if k in ev: ev[k] = rec[k]
    suffix = f" ({PC.POOLED})" if PC.POOLED in (ev.get("tier_words") or "") else ""
    ev["tier"], ev["tier_words"], ev["tier_class"] = c["corrected_tier"], c["tier_words"]["long"] + suffix, c["tier_words"]["class"]
    nc = [k for k in ("market_phases", "p_3r_before_stop_pct", "median_risk_pct", "late_net_r_per_day", "concentration", "tonight_state", "best_in_sample", "portfolio_rs_150000") if k in ev]
    ev["original"] = orig; ev["correction"] = correction_note(c, nc)
    if "concentration" in ev:            # the corrected row's own concentration, as far as the check stores it (no share of the gain is stored)
        F = c["figures"]
        ev["correction"]["concentration_after"] = {
            "top5_stocks": F["corrected.top5_stocks"], "net_r_per_trade_without_top5": F["corrected.without_top5_per_trade"],
            "net_r_per_day_without_top5": F["corrected.without_top5_per_day"], "top5_share_of_gross_r": None,
            "note": "the corrected row's five best stocks and its result without them (first_entry_check_s12.json); the check stores no share of the gain"}
    return ev


def correct_matrix(matrix, corrs):
    """in place: every cell whose study row has a correction. Returns {playbook: correction}. A correction no cell carries is a hard error."""
    hit = {}
    for c in corrs:
        for pb, cells in matrix.items():
            for s, ev in cells.items():
                if ev.get("row") == c["row"]:
                    cells[s] = correct_cell(ev, c); hit[pb] = c
        if c["row"] not in {ev.get("row") for cells in matrix.values() for ev in cells.values()}:
            raise SystemExit(f"tier correction for row {c['row']!r}: no playbook cell reads that row")
    return hit


def annotate_corrected(out, corr_pbs, state):
    """the parts poly_core.compact / board drop: original + note on the board's cells and on every row's evidence that points at the
    corrected playbook; the board's empty-list reason, sentence and header rewritten for the corrected tiers"""
    B, PBk = out["board"], out["playbooks"]
    for pb in corr_pbs:
        for s, cell in B["matrix"][pb].items():
            full = PBk[pb]["by_state"][s]; cell["original"] = full["original"]; cell["correction"] = full["correction"]
    tab = out.get("evidence_table") or {}
    for r in out["rows"]:
        ev = r["evidence"]; pb = r["playbook"]["id"]
        if pb in corr_pbs:
            full = PBk[pb]["by_state"][state]
            ev["original"] = {k: full["original"][k] for k in ("tier", "tier_words", "tier_class")}; ev["correction"] = full["correction"]
        for o, v in (ev.get("overlays") or {}).items():
            if o not in corr_pbs: continue
            full = PBk[o]["by_state"][state]
            tgt = v if isinstance(v, dict) else tab.get(v)
            if tgt is not None and "correction" not in tgt: tgt["original"] = full["original"]; tgt["correction"] = full["correction"]
    names = [PC.PLAYBOOKS[pb]["name"] for pb in corr_pbs]
    money_left = [pb for pb, cells in B["matrix"].items() if any(c_.get("tier_class") == "money" for c_ in cells.values())]
    if money_left:                       # a correction that leaves another money record: keep poly_core's own sentences, add the note only
        B["correction"] = {"playbooks": list(corr_pbs), "names": names, "date": max(c["date"] for c in corr_pbs.values()), "note": " ".join(correction_note(c)["note"] for c in corr_pbs.values())}
        return
    pb0 = next(iter(corr_pbs)); c0 = corr_pbs[pb0]; nm = PC.PLAYBOOKS[pb0]["name"]
    routed = [r for r in out["rows"] if r["playbook"]["id"] == pb0]; wide = [r for r in routed if r["plan"]["status"] != "plan"]
    why = (f"no playbook has been shown to make money since the {int(c0['date'][8:])} Nov correction: {nm} ({pb0}), the only one that was, "
           f"now beats a random stock only")
    sm = B["shown_to_make_money"]
    sm["why_empty"] = why
    sm["header"] = (f"Stocks that fit tonight a record 'shown to make money': none since the {int(c0['date'][8:])} Nov correction ({nm} was downgraded once stocks newly on the "
                    "liquid list were removed). Past data, not a forecast: forward paper trading is the judge.")
    B["nothing_to_do_sentence"] = (f"Nothing to do tonight: {why}. Every stock fits a record that at best beats a random stock, or one never tested as a trade; "
                                   "the forward-paper lanes are the test now.")
    B["correction"] = {
        "playbooks": list(corr_pbs), "names": names, "playbook": pb0, "name": nm, "date": c0["date"],
        "face": f"No playbook has been shown to make money; the nearest, {nm}, beats a random stock only, and the forward-paper lanes are the test now.",
        "routed_tonight": len(routed), "routed_stop_too_wide": len(wide),
        "wide_note": (f"{nm} tonight: {len(wide)} {'stock' if len(wide) == 1 else 'stocks'}, each with a stop wider than the study tested (description, not a plan)." if wide else None),
        "headline_part": f"Nothing to do: no playbook has been shown to make money since the {int(c0['date'][8:])} Nov correction ({nm} now beats a random stock only).",
        "legend_money": f"none tonight or in the studies after the {int(c0['date'][8:])} Nov correction",
        "note": correction_note(c0)["note"]}


def compute(P, t, I, inline_evidence=True):
    """the whole output for session t of panel P (no file writes). I = load_inputs()."""
    if getattr(P, "_EV", None) is None: P._EV = X.events(P); P._XC = X.precompute(P, P._EV)
    ev, Xc = P._EV, P._XC; date = str(P.dates[t]); amap, esig, aport = I["amap"], I["esig"], I["aport"]
    S = score_day(P, t)
    if S is None: return {"_meta": {"session": date, "status": "the session could not be scored"}, "market": None, "playbooks": None, "rows": [], "board": None}
    checks = {"state_thresholds_match_score_day": PC.classify_state(S["breadth"]) == S["state"]}
    mrow = {r["id"]: r for r in amap["rows"]}
    checks["motion_row_lo_matches"] = float(mrow[PC.MOTION_ROW]["select"]["lo"]) == PC.MOTION_MIN_RET5
    if not all(checks.values()): raise SystemExit(f"self-check failed: {checks}")
    U = A.universe(P, t, S); Ux = X.universe_mask(P, t, S); js = np.where(U)[0]
    # market history (data at or before t)
    hist = [day_cache(P, u) for u in range(62, t + 1)]
    runs = PC.runs_of([h[0] for h in hist]); nexp = [day_cache(P, u)[1] for u in range(t - 59, t + 1)]
    er = PC.explosion_rank(nexp); hot = np.nan if er is None or er["hot_tape"] is None else float(er["hot_tape"])
    f = X.day_features(P, t, S, Ux, Xc, ev, hot_tape=hot)
    ty = A.stock_types(P, t, S, Xc.first)
    covered = I["feed_last"] is not None and I["feed_last"] >= date
    res = PC.results_tonight(I["feed"], date, P.syms) if covered else None
    ov = PC.overlays(f, ty, res); pbs = PC.route(ov, ty)
    AC, AH, AL, C = P.AC, P.AH, P.AL, P.C; adr = S["adr"]
    low3 = A.stop_raw(P, "LOW3", t, np.arange(P.N), AC[t], adr)
    hi_prior = np.nanmax(AH[t - 120:t], axis=0); hi120 = (AC[t] / np.nanmax(AH[t - 119:t + 1], axis=0) - 1) * 100
    to_raw = C[t] / AC[t]; locked = np.isfinite(AH[t]) & (AH[t] == AL[t]); a250 = max(0, t - 249)
    counts_pb = {pb: int((pbs[js] == pb).sum()) for pb in PC.PLAYBOOK_IDS}
    matrix = PC.build_matrix(amap, esig, aport, S["state"], counts_pb)
    corr_pbs = correct_matrix(matrix, I.get("corrections") or [])   # {playbook: correction}; the rows, board and playbooks below read the corrected cells
    # sign bin lookups (study 2) for the per-stock values
    def bins_of(sign):
        return {b["bin"]: b for b in ((esig.get("signs") or {}).get(sign) or {}).get("bins") or []}
    SB = {s: bins_of(s) for s in ("n10_250", "deliv_z", "ticket_x", "accum10", "adr")}
    def lab(sign, x):
        k = int(X.bin_index(sign, np.array([x]))[0]); labs = X.SIGNS[sign][1]
        return labs[k] if k < len(labs) else "n/a"
    def signv(sign, x, n=2):
        l = lab(sign, x); b = SB.get(sign, {}).get(l) or {}
        return {"value": PC._f(x, n), "bin": l, "lift_next_day": PC._f(b.get("lift"), 3)}
    ev_table = {}
    def ev_ref(key, val):
        val = PC.compact(val); ev_table.setdefault(key, val); return key if not inline_evidence else val
    cells = {(pb, s): matrix[pb][s] for pb in PC.PLAYBOOK_IDS for s in A.STATES}
    rows = []
    fno = I["fno"]
    axes = I.get("axes_rows") if I.get("axes_session") == date else None
    for j in sorted(js, key=lambda j: P.syms[j]):
        sym = P.syms[j]; tname = A.TYPES[ty[j]]; pb = str(pbs[j]); on = [o for o in PC.OVERLAY_ORDER if ov[o][j]]
        l10 = Xc.last10[t, j]; since_last = int(t - l10) if (l10 >= 0 and l10 >= a250) else None
        n10 = f["n10_250"][j]
        v = {"ret5": f["ret5"][j], "ret_today": f["ret_today"][j], "vol_x": f["vol_x"][j], "cir_pct": f["cir"][j] * 100, "since_last": np.nan if since_last is None else since_last,
             "age": t - Xc.first[j], "under_hi120": -hi120[j], "rs": S["rs"][j], "below": S["below"][j], "ret20": f["ret20"][j]}
        state = {"market": S["state"], "type": tname,
                 "character": {"ten_pct_days_250": int(n10), "label": PC.char_label(n10), "sessions_since_last_10pct_day": since_last},
                 "normal_day_pct": PC._f(adr[j], 2), "normal_day_band": lab("adr", adr[j]), "rs63": PC._f(S["rs"][j], 1),
                 "normal_days_under_20d_high": PC._f(S["below"][j], 2), "pct_under_250d_high": PC._f(f["from_hi250"][j], 2),
                 "move_5d_pct": PC._f(f["ret5"][j], 2), "move_20d_pct": PC._f(f["ret20"][j], 2), "today_normal_days": PC._f(f["today_adr"][j], 2),
                 "volume_x_50d_median": PC._f(f["vol_x"][j], 2), "delivery_z": signv("deliv_z", f["deliv_z"][j]), "ticket_size_x": signv("ticket_x", f["ticket_x"][j], 3),
                 "accumulation_days_10": signv("accum10", f["accum10"][j], 0), "overlays": on, "results_overlay_known": covered}
        cell = cells[(tname, S["state"])]
        evd = {"tier": None, "tier_words": None, "tier_class": None, "cell": ev_ref(f"cell:{tname}|{S['state']}", cell), "overlays": {}}
        for o in on: evd["overlays"][o] = ev_ref(f"overlay:{o}|{S['state']}", cells[(o, S["state"])])
        gov = cells[(pb, S["state"])]
        evd["tier"], evd["tier_words"], evd["tier_class"], evd["routed_record"] = gov.get("tier"), gov.get("tier_words"), gov["tier_class"], f"{pb}|{S['state']}"
        cb = SB["n10_250"].get(lab("n10_250", n10)) or {}
        evd["explosion_odds"] = {"next_20_sessions": None, "by_character_bin": lab("n10_250", n10), "next_day_pct": PC._f(cb.get("p_pct")), "within_3_sessions_pct": PC._f(cb.get("p_within3_pct")), "lift_next_day": PC._f(cb.get("lift"))}
        kind = PC.PLAYBOOKS[pb]["entry"]["kind"]
        # plan inputs on tonight's raw price scale, snapped to 4 dp, so float noise from a later rescaling of the adjusted chain cannot move them
        rw = lambda x: round(float(x * to_raw[j]), 4) if np.isfinite(x) else np.nan
        if kind == "NEXT_OPEN": pl = PC.plan(kind, round(float(C[t, j]), 4), rw(low3[j]), adr[j], rw(hi_prior[j]), locked_tonight=bool(locked[j]))
        else: pl = PC.plan(kind, round(float(P.Hh[t, j]) * X.TRIG_X, 4), round(float(P.L[t, j]), 4), adr[j], rw(hi_prior[j]), locked_tonight=bool(locked[j]))
        pl["stop_rule"] = PC.PLAYBOOKS[pb]["stop"]["kind"]; pl["exit"] = PC.PLAYBOOKS[pb]["exit"]["kind"]
        flags = {"results_feed_stale": not covered, "in_fno_list": (sym in fno) if fno else None, "under_rs20": bool(C[t, j] < X.MIN_PRICE),
                 "fund_screen_passed": True, "locked_tonight": bool(locked[j])}
        rows.append({"sym": sym, "theme": P.th_map.get(sym), "close": PC._f(C[t, j], 2), "turnover_20d_median_cr": PC._f(f["turnover"][j], 2),
                     "state": state, "playbook": {"id": pb, "name": PC.PLAYBOOKS[pb]["name"], "why": PC.why_line(pb, v)}, "evidence": evd, "plan": pl, "flags": flags,
                     "ext": ext_slots(sym, axes)})
    bd = PC.board(rows, S["state"], matrix)
    prev = runs[:-1][-6:]
    market = {"source": "computed tonight from NSE's daily file (stalk_core.score_day on the store); NOT the screens' older mood words, which come from a different, older file",
              "session": date, "state": S["state"], "breadth_pct_above_50d_average": PC._f(S["breadth"], 2),
              "breadth_rule": f"share of liquid stocks whose close is above their 50-session average: {PC.BREADTH_RISING:g}%+ rising, {PC.BREADTH_FALLING:g}% or less falling, else choppy",
              "thresholds": {"rising_at_or_above_pct": PC.BREADTH_RISING, "falling_at_or_below_pct": PC.BREADTH_FALLING},
              "liquid_stocks": int(S["liq"].sum()), "universe_stocks": int(U.sum()),
              "current_run": {"state": runs[-1][0], "sessions": runs[-1][1]},
              "previous_six_runs": [{"state": s, "sessions": n} for s, n in prev], "runs_counted_from": str(P.dates[62]),
              "explosions_today": er, "explosion_definition": "explosion_core EXPLOSION (inferred upper circuit at the 20% or 10% band, or a 10%+ close) among study 2's universe (liquid, fund screens, Rs 20+)",
              "hot_tape_sign": PC.sign_bin(esig, "hot_tape", "yes" if hot == 1 else "no") if np.isfinite(hot) else None,
              "study_explosions_a_day_in_this_state": PC._f(((esig.get("base") or {}).get("by_state") or {}).get(S["state"], {}).get("explosions_a_day"), 2),
              "types_tonight": {ty_: int((ty[js] == k).sum()) for k, ty_ in enumerate(A.TYPES)}, "playbooks_tonight": counts_pb,
              "overlays_on_tonight": {o: int(ov[o][js].sum()) for o in PC.OVERLAY_ORDER}}
    playbooks = {pb: dict(PC.PLAYBOOKS[pb], id=pb, by_state={s: matrix[pb][s] for s in A.STATES}, routed_tonight=counts_pb[pb]) for pb in PC.PLAYBOOK_IDS}
    out = {"headline": None, "_meta": {"session": date, "checks": checks, "results_feed": {"covered": covered, "last_filing_day": I["feed_last"],
                                                                                         "stale": not covered,
                                                                                         "reason": None if covered else f"{PC.RESULTS_STALE_REASON}: it ends {I['feed_last']}, so the results-filed sign (RESULTS_OUT) cannot fire tonight"}},
           "market": market, "playbooks": playbooks, "board": bd, "rows": rows}
    if not inline_evidence: out["evidence_table"] = ev_table
    m = bd["shown_to_make_money"]
    if corr_pbs:
        annotate_corrected(out, corr_pbs, S["state"])
        out["headline"] = (f"Market {S['state']} tonight: {S['breadth']:.1f}% of liquid stocks closed above their 50-day average. " + bd["correction"]["headline_part"] +
                           f" In all, {bd['beats_random_only']['count']} stocks fit records that beat a random stock but are not shown to make money, {bd['no_advantage']['count']} fit records with no advantage shown,"
                           f" and {bd['not_tested']['count']} fit signs never tested as a trade." +
                           ("" if covered else f" The results-day sign is off tonight: the results feed ends {I['feed_last']}."))
        return out
    out["headline"] = (f"Market {S['state']} tonight: {S['breadth']:.1f}% of liquid stocks closed above their 50-day average. " +
                       (f"{m['count']} stock(s) fit a record shown to make money (all market states pooled; its gain rests on five stocks)." if m["count"] else "Nothing to do: " + (m["why_empty"] or "") + ".") +
                       f" Of the rest, {bd['beats_random_only']['count']} fit records that beat a random stock but are not shown to make money, {bd['no_advantage']['count']} fit records with no advantage shown,"
                       f" and {bd['not_tested']['count']} fit signs never tested as a trade." +
                       ("" if covered else f" The results-day sign is off tonight: the results feed ends {I['feed_last']}."))
    return out


def meta_static(P, I, t):
    fm = A.fund_symbol_mask(P); excl = sorted(s for s, m in zip(P.syms, fm) if m)
    return {"built_by": "web/tools/build_poly_read.py", "core": "web/tools/poly_core.py (tests: web/tools/test_poly_core.py; replay: tools/research/poly_replay_check.py)",
            "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "store": {"first": str(P.dates[0]), "last": str(P.dates[-1]), "sessions": P.T},
            "uses_no_data_after": str(P.dates[t]), "price_loader": PRICE_LOADER, "price_loader_note": LOADER_NOTE + " The study evidence printed here is still the audited old-loader numbers (differences: design/data/chain_fix_comparison.json).",
            "inputs": {"capital_rs": PC.CAPITAL, "risk_pct_per_trade": PC.RISK_PCT, "position_cap_pct": PC.POS_CAP_PCT, "cost_round_trip_pct": A.COST * 100,
                       "sizing": "shares = floor(min(capital x risk% / (entry - stop), capital x cap% / entry)), raw rupees"},
            "fund_screen": {"excluded_symbols": len(excl), "md5_sorted_tickers_newline": hashlib.md5("\n".join(excl).encode()).hexdigest(),
                            "study_2_recorded_md5": ((I["esig"].get("_meta") or {}).get("fund_screen") or {}).get("md5_sorted_tickers_newline")},
            "evidence_files": [file_info(p) for p in (F_MAP, F_EXP, F_PORT)], "other_files": [file_info(p) for p in (F_RES, F_FNO, F_SETUPS, F_AXES)],
            "ext_axes": {"file": "web/public/data/stock_axes.json", "session": I.get("axes_session"), "used": I.get("axes_session") == str(P.dates[t]),
                         "note": "ext.base / ext.vcp / ext.presence carry DESCRIPTIVE values from stock_axes.json when it holds this session; no tier; stage, rhs and catalyst_dates stay null"},
            "code_files": [file_info(p) for p in F_CORES],
            "tier_corrections": file_info(F_TC) | {"applied": [{"row": c["row"], "key": c["key"], "from": c["original_tier"], "to": c["corrected_tier"], "date": c["date"]} for c in I.get("corrections") or []],
                                                   "rule": "applied after poly_core.build_matrix (web/tools/build_tier_corrections.py): a corrected cell carries the corrected pooled record, `original` and `correction`; absent file = no change, unknown row id = hard error"},
            "evidence_built": {"asym_map": (I["amap"].get("_meta") or {}).get("generated_on_session"), "explosion_signs": (I["esig"].get("_meta") or {}).get("built_at")},
            "fno_file_date": I["fno_date"],
            "tiers": {"words": PC.TIER_WORDS, "study_1_rule": (I["amap"].get("_meta") or {}).get("pass_rule_v2"), "study_2_rule": (I["esig"].get("_meta") or {}).get("pass_rule"),
                      "not_tested": PC.NOT_TESTED_TRADE},
            "routing": {"order": PC.OVERLAY_ORDER + ["the stock's type"], "rule": "the first overlay that holds routes the stock; else its type (poly_core header)"},
            "derivations": {
                "state.market": "stalk_core.score_day state (breadth thresholds in market.thresholds)",
                "state.type": "asym_core.stock_types on tonight's bars (YOUNG listed within 120 sessions of its first print in the store; BOUNCE 30%+ under the 120-session high and strength under 50; IN_MOTION 20-session move 20%+ or strength 90+ and at/above the 20-session high; NEAR_HIGH strength 70+ and 0-3 normal days under; PULLBACK strength 70+ and more than 3 under; QUIET the rest)",
                "state.character": "explosion_core n10_250: 10%+ close-to-close days in sessions t-249..t (tonight included); sessions since the last one counted from tonight (0 = tonight), null when none in that window",
                "state.normal_day_pct": "stalk_core adr: mean (high/low - 1) over 20 sessions, %; band = study 2's adr bins",
                "state.rs63": "stalk_core rs: percentile of the 63-session move among liquid stocks",
                "state.normal_days_under_20d_high": "stalk_core below: (prior 20-session high / close - 1) / normal day; negative = above it",
                "state.pct_under_250d_high": "explosion_core from_hi250", "state.move_5d_pct / move_20d_pct": "explosion_core ret5 / ret20 (adjusted closes)",
                "state.today_normal_days": "explosion_core today_adr: today's return / normal day", "state.volume_x_50d_median": "explosion_core vol_x",
                "state.delivery_z / ticket_size_x / accumulation_days_10": "explosion_core deliv_z (log delivered quantity vs its prior 20 sessions), ticket_x (rupees per trade, last 5 vs the 55 before), accum10 (up-closes on delivery z > 1 in 10 sessions); bin and next-day lift from explosion_signs.json signs",
                "evidence.cell": "asym_map.json row B|<type>|<tonight's state>|LOW3, HALF3_TRAIL net of 0.40% cost; best_in_sample over that row and its ADR1 twin, six exits each (descriptive)",
                "evidence.overlays": "MOTION_20: asym_map row D|IN_MOTION|ret5_pct|20..999|LOW3 + its robustness block + asym_portfolio lane; DAY_TWO: explosion_signs verdict/capture/stacks S5 (late 40%, pessimistic); RESULTS_OUT / JUST_EXPLODED: the sign's next-day explosion odds only (no trade record exists)",
                "evidence.tier_words": "EDGE / MAKES MONEY = shown to make money; LEAD / BEATS RANDOM ONLY = beats a random stock; not shown to make money; NONE / NOTHING = no advantage shown",
                "evidence.explosion_odds": "next_20_sessions is null: no study file holds a 20-session explosion rate. Next-day and within-3-session rates are study 2's n10_250 bin for the stock's character (whole window)",
                "plan": "poly_core.plan: NEXT_OPEN playbooks use tonight's close as the reference entry and the LOW3 stop; buy-stop playbooks use tonight's high x 1.001 and tonight's low; floor 0.5 / ceiling 2.5 normal days (asym_core.apply_bounds); +3R/+5R = entry + k x risk; room = (highest high of the 120 sessions before tonight - entry) / risk, null when the entry is above it; cost_r = 0.004 x entry / risk",
                "board": "poly_core.board over the rows; matrix = playbook x market state from the study files, with tonight's routed counts in tonight's column",
            },
            "limits": LIMITS, "not_a_recommendation": NOT_ADVICE}


def main():
    I = load_inputs(); P = load_panel(); t = P.T - 1
    out = compute(P, t, I, inline_evidence=True)
    out["_meta"] = meta_static(P, I, t) | out["_meta"]
    txt = json.dumps(out, separators=(",", ":"), ensure_ascii=False)
    if len(txt.encode()) > SIZE_LIMIT:
        out2 = compute(P, t, I, inline_evidence=False); out2["_meta"] = meta_static(P, I, t) | out2["_meta"]
        out2["_meta"]["evidence_inline"] = False; out2["_meta"]["evidence_note"] = "row evidence holds keys into evidence_table (the full output was over 3 MB)"
        txt = json.dumps(out2, separators=(",", ":"), ensure_ascii=False); out = out2
    else:
        out["_meta"]["evidence_inline"] = True
        txt = json.dumps(out, separators=(",", ":"), ensure_ascii=False)
    OUT_PUB.write_text(txt, encoding="utf-8"); OUT_KEEP.write_text(txt, encoding="utf-8")
    b = out["board"]
    print(f"poly read {out['_meta']['session']}: {len(out['rows'])} rows, {len(txt.encode()) / 1e6:.2f} MB; {out['headline']}")
    if b: print("playbooks tonight:", out["market"]["playbooks_tonight"])


if __name__ == "__main__":
    main()
