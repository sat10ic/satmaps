#!/usr/bin/env python3
"""Tool signals for the screens (16 Nov 2026): MBI-EM, Mswing and the Reactor Scale for the latest session, as DESCRIPTIVE fields
(no verdicts). Same code as the study (web/tools/toolsig_core.py; study tools/research/tool_signals.py, report
design/TOOL_SIGNALS_2026-11-16.md), so what is shown is what was measured.

  web/public/data/tool_signals_daily.json
    _meta    definitions in plain words, sources, what_this_is_not, Reactor status
    market   MBI-EM state, score, seven components with colours, warning flag, 250-session state history; market Mswing
    stocks   per universe stock: mswing, its 9-session line, market mswing, the difference and its 20-session change;
             Reactor score, direction, surge flag and the last 40 sessions' surge days (only when the Reactor reproduction passed)
Byte-stable: no build time is written; a rebuild on the same files gives the same bytes.
Usage, from SatMaps/: BHAV=<folder> python3 web/tools/build_tool_signals_daily.py
"""
import json, sys, warnings
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import panel_fixed
from stalk_core import score_day, PUB, DATA
import asym_core as A
import explosion_core as X
import toolsig_core as TS
import special_sessions as SS
warnings.simplefilter("ignore")

OUT = PUB / "tool_signals_daily.json"
STUDY = DATA / "tool_signals.json"
HIST = 250
SCHEMA = "satmaps-tool-signals-daily-1"
DEFS = {
    "mbi_state": "Umang's MBI-EM breadth read (web/tools/teachers/market.py): seven breadth readings of the liquid universe, each coloured by the manual's zones; "
                 "green or orange +1, red -1, white 0; +3 or more GREEN, -3 or less RED, otherwise NEUTRAL.",
    "mbi_warning": "Warning day: three or more red readings while the state is not RED (manual UM-080).",
    "mswing": "Mswing (TradingView script 'Mswing Homma'): the stock's 20-session move per session plus its 50-session move per session, in % (young listings use the bars they have).",
    "mswing_line": "The script's 9-session exponential average of mswing.",
    "market_mswing": "The same score for an equal-weight index of the liquid universe (the script's own index is not in the daily files).",
    "mswing_vs_market": "mswing minus market mswing; above zero = moving faster than the market. vs_market_chg20 = its change over 20 sessions.",
    "reactor": "Reactor Scale: unusual activity from trade size and delivery share against the stock's last 20 regular sessions (special sessions such as Muhurat are skipped). A usual day scores about 3.15; 5.0 or more is a surge.",
    "reactor_dir": "On a surge day: A = closed above the day's average price, D = at or below it. It says how the day closed, not who traded.",
}
NOT = ("Not a buy or sell signal, not a gate, not an edge. The study (design/TOOL_SIGNALS_2026-11-16.md, EXPLORATORY) found no list from these fields that made money "
       "in the window; an accumulation surge was followed by more next-day explosions, and by fewer over 20 sessions. Forward paper decides.")


def r(x, n=2):
    return None if x is None or not np.isfinite(x) else round(float(x), n)


def reactor_status():
    try:
        v = json.loads(STUDY.read_text(encoding="utf-8"))["C_reactor"]["validation"]
    except (OSError, ValueError, KeyError):
        return None, "the study's validation record (design/data/tool_signals.json) is missing"
    if not v.get("passed"): return None, f"the recovered formula did not reproduce the stored values to the registered thresholds (best variant {v.get('chosen')})"
    q, d = v["chosen"].split("/")
    return (q, d), f"recovered formula, usual trade size = {q} and usual delivery = {d} of the 20 previous prints; reproduced {v['variants'][v['chosen']]['share_within_0.1']:.1%} of the stored {v['session']} scores within 0.1"


def build(P):
    T = P.T; t = T - 1
    U_asym = np.zeros((T, P.N), bool); S_last = None
    for u in range(62, T):
        S = score_day(P, u)
        if S is None: continue
        U_asym[u] = A.universe(P, u, S)
        if u == t: S_last = S
    if S_last is None: raise SystemExit("latest session cannot be scored")
    U = X.universe_mask(P, t, S_last)
    fund = A.fund_symbol_mask(P); fund_syms = frozenset(s for s, m in zip(P.syms, fund) if m)
    MS, MSE = TS.mswing_panel(P.AC); lev = TS.market_index(P.AC, U_asym); MM, MME = TS.market_mswing(lev)
    ts = list(range(T - HIST, T)); MB = TS.mbi_series(P, ts, fund_syms); mb = MB[t]
    var, rnote = reactor_status()
    SK = SS.special_flags(P.dates)                     # house rule: special sessions enter no volume-type normal and are not scored
    RE = TS.round1(TS.reactor_panel(P, var, skip=SK)) if var else None; DIR = TS.reactor_dir(P)
    market = {"session": P.dates[t],
              "mbi": {"state": mb.get("state"), "score": mb.get("score"), "warning_day": mb.get("warning_day"), "universe_n": mb.get("universe_n"),
                      "components": {k: {"value": c["value"], "colour": c["colour"]} for k, c in (mb.get("components") or {}).items()},
                      "not_scored": mb.get("not_scored")},
              "mbi_history": [[P.dates[u], MB[u].get("state"), MB[u].get("score"), bool(MB[u].get("warning_day"))] for u in ts],
              "market_mswing": r(MM[t]), "market_mswing_line": r(MME[t]), "market_mswing_chg20": r(MM[t] - MM[t - 20])}
    stocks = {}
    for j in np.where(U)[0]:
        s = P.syms[j]; dif = MS[t, j] - MM[t]; dif20 = MS[t - 20, j] - MM[t - 20]
        row = {"mswing": r(MS[t, j]), "mswing_line": r(MSE[t, j]), "vs_market": r(dif), "vs_market_chg20": r(dif - dif20)}
        if RE is not None:
            sc = RE[t, j]; surge = bool(np.isfinite(sc) and sc >= TS.SURGE)
            own = np.where(np.isfinite(P.C[:t + 1, j]))[0][-40:]
            hist = [[P.dates[u], r(RE[u, j], 1), "A" if DIR[u, j] == 1 else "D" if DIR[u, j] == 0 else "U"] for u in own if np.isfinite(RE[u, j]) and RE[u, j] >= TS.SURGE]
            row.update({"reactor": r(sc, 1), "reactor_surge": surge, "reactor_dir": ("A" if DIR[t, j] == 1 else "D" if DIR[t, j] == 0 else "U") if surge else None, "reactor_surges_40": hist})
        stocks[s] = row
    meta = {"schema": SCHEMA, "builder": "web/tools/build_tool_signals_daily.py", "session": P.dates[t], "store": [P.dates[0], P.dates[-1]],
            "universe": "explosion_core.universe_mask: liquid (score_day), minus the asym_core fund screens, raw close Rs 20+", "stocks": len(stocks),
            "definitions": DEFS, "what_this_is_not": NOT,
            "sources": ["NSE daily files (bhavcopy) through web/tools/panel_fixed.load_panel", "web/tools/toolsig_core.py", "web/tools/teachers/market.py",
                        "indicators/10_momentum_rs/mswing.txt", "design/data/tool_signals.json (Reactor validation)"],
            "mbi_universe": "teachers.dispatcher.liquid_universe minus the asym_core fund symbols (the NSE ETF list is not in this copy)",
            "reactor": "included: " + rnote if var else "omitted: " + rnote,
            "reactor_special_sessions": ("Special sessions (design/data/special_sessions.json, volume_excluded: "
                                         + (", ".join(d for d, s in zip(P.dates, SK) if s) or "none in this store") + ") get no Reactor score and are "
                                         "left out of every stock's 20 previous prints, so the usual day here is the 20 previous regular sessions. "
                                         "The stored 8 Nov values (today_slice.json) scored the Muhurat print itself against the 20 before it; "
                                         "the study's reproduction check follows that stored behaviour."),
            "study": "design/TOOL_SIGNALS_2026-11-16.md (EXPLORATORY)"}
    return {"_meta": meta, "market": market, "stocks": stocks}


def dumps(doc):
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n"


def main():
    P = panel_fixed.load_panel(); doc = build(P); txt = dumps(doc)
    OUT.write_text(txt, encoding="utf-8")
    print(f"wrote {OUT} ({len(txt.encode()) / 1e6:.2f} MB, {doc['_meta']['stocks']} stocks, session {doc['_meta']['session']}, MBI {doc['market']['mbi']['state']}; reactor {doc['_meta']['reactor'][:9]})")


if __name__ == "__main__":
    main()
