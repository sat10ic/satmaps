#!/usr/bin/env python3
"""Writes design/TOOL_SIGNALS_2026-11-16.md from design/data/tool_signals.json and the audit's design/data/tool_signals_audit_extra.json only (every number is read from them).
Usage, from SatMaps/: python3 tools/research/tool_signals_report.py"""
import json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
SRC, OUT = ROOT / "design" / "data" / "tool_signals.json", ROOT / "design" / "TOOL_SIGNALS_2026-11-16.md"
EXTRA = ROOT / "design" / "data" / "tool_signals_audit_extra.json"   # written by the independent audit (tools/research/tool_signals_audit.py)
ATTR = "attr-satmaps-cloud-tool-signals-20261116-093"


def f(x, n=2, sign=False):
    if x is None: return "n/a"
    s = f"{x:+.{n}f}" if sign else f"{x:.{n}f}"
    return s


def lift(c):
    if not c or not c.get("lift"): return "n/a"
    L = c["lift"]; return f"{L['lift']:.2f}x ({L['lo']:.2f}-{L['hi']:.2f})"


def rng(b, n=2):
    if not b: return "n/a"
    return f"{b['mean']:+.{n}f} ({b['lo']:+.{n}f} to {b['hi']:+.{n}f})"


def pct(x, n=1): return "n/a" if x is None else f"{100 * x:.{n}f}%"


def main():
    d = json.loads(SRC.read_text(encoding="utf-8")); m = d["_meta"]; A = d["A_mbi"]; B = d["B_mswing"]; C = d["C_reactor"]; D = d["D_combined"]; Q = d["fdr"]
    v = C["validation"]; vb = v["variants"][v["chosen"]]; ds = A["describe"]; lt = A["latest"]; sep = A["separation"]; W = A["warning"]
    Bm = B["_meta"]; sp = Bm["spearman_mswing_vs_strength"]; n5 = Bm["nifty500_cross_check"]
    surv = [k for k, x in Q.items() if x["q_le_0.10"]]
    X = json.loads(EXTRA.read_text(encoding="utf-8")) if EXTRA.exists() else {}
    L = []; w = L.append
    w("# Tool signals: can Mswing, MBI-EM and the Reactor Scale be leveraged? (16 Nov 2026)\n")
    w(f"Attribution-ID: {ATTR} (builder) · independent audit: attr-satmaps-cloud-tool-signals-audit-20261116-095 (`tools/research/tool_signals_audit.py`)\n")
    w(f"Owner's question (16 Nov 2026): \"The tool also has other things computed like Mswing, MBI/EM, reactor scale... Can't they also be leveraged?\"\n")
    w(f"**EXPLORATORY**: nothing can be tiered; forward paper judges. Registration `{m['prereg']}` (md5 `{m['prereg_md5']}`, written {m['prereg_written_utc']}, file time {m['prereg_mtime_utc']}); this run started {m['run_started_utc']} (container clock; it reads one day behind the file-name date). "
      f"Store {m['store'][0]}..{m['store'][1]}; signal evenings {m['evenings']['rates'][0]}..{m['evenings']['rates'][1]} ({m['evenings']['rates'][2]}), late 40% from {m['evenings']['late_from']}. "
      f"Ranges: 90%, 10-session block bootstrap over evenings. Cost 0.40% round trip.\n")
    w("## The answer\n")
    tM = B["M_TOP10"]; tA = B["M_ABOVE_RISING"]; tC = B["M_CROSS5"]; r80 = B["RS80"]; r95 = B["RS95"]
    msets = ("M_TOP10", "M_ABOVE_RISING", "M_CROSS5"); money = [k for k in msets for rk in ("ref", "wave") if (B[k][rk].get("net_per_day") or {}).get("lo", -1) > 0]
    fe = X.get("first_entry_test") or {}; lat = X.get("latest") or {}; sd = (X.get("mbi_seeding") or {}).get("drop_first_250") or {}; ru = X.get("reactor_unstored_events") or {}
    L1 = lambda d_: "n/a" if not d_ else f"{d_['lift']:.2f}x ({d_['lo']:.2f}-{d_['hi']:.2f})"
    a = C.get("A_SURGE", {}); dd = C.get("D_SURGE", {}); ns = C.get("A_NOSIGN", {}); cb = D.get("COMB")
    gr = sep["MOTION_20_ref_net_R"]["mbi_whole"]
    w(f"**What this window shows** ({m['evenings']['rates'][0]} to {m['evenings']['rates'][1]}, one window read many times): none of the three, as tested here, made money as an entry, "
      f"and none separated good from bad evenings as a market gate. That is UNPROVEN, not rejected: one window, some states too rare to test, and only forward paper on new sessions decides.\n")
    w(f"**Mswing** (TradingView script: the 20-session move per session plus the 50-session move per session, compared with the market's).")
    w(f"- Where it stood ({lat.get('session')}): market Mswing {f(lat.get('market_mswing'), 2, True)}; {lat.get('above_market_and_rising')} of {lat.get('stocks')} stocks above the market and above their own line.")
    w(f"- What the test says: it orders stocks much like the 63-session strength rank (median rank correlation {f(sp['median'])}). Stocks just entering its lists had more 20-session big moves than "
      f"same-strength stocks (top 10%: {lift(tM['x20']['str'])}; above the market and rising: {lift(tA['x20']['str'])}; fresh cross: {lift(tC['x20']['str'])}), but stocks just entering strength 80+ did as well "
      f"({lift(r80['x20']['str'])}). Most of that is stocks that had just joined the liquid list: top-10% entries new to the list {L1((fe.get('M_TOP10') or {}).get('first_new'))}, the rest "
      f"{L1((fe.get('M_TOP10') or {}).get('first_old'))}, the same as strength 80+ entries that were not new ({L1((fe.get('RS80') or {}).get('first_old'))}). Counting every evening a stock sits in the top 10%, "
      f"what is left is {L1((fe.get('M_TOP10') or {}).get('member'))} against same-strength stocks and {L1((fe.get('M_TOP10') or {}).get('member_vol'))} against same-volatility stocks: it leans to livelier stocks. "
      f"15% falls rise with it (top 10%: {lift(tM['fall20']['str'])}). Lists with a per-day money range above zero, either recipe: {len(money)}.")
    w("- Next: show it as a plain daily field; no paper lane from this window. Re-test like for like (stocks already on the liquid list, against same-volatility stocks) on forward sessions.\n")
    w(f"**MBI-EM** (Umang's breadth model: seven colour-zoned breadth readings scored GREEN, NEUTRAL or RED; computed in `web/tools/teachers/market.py`, used to hold back teacher setups, never used by the studies).")
    w(f"- Where it stood ({lt['session']}): {lt['state']}, score {lt['score']}. The stored 8 Nov read is reproduced ({A['stored_comparison']['ours_state']}, score {A['stored_comparison']['ours_score']}).")
    w(f"- What the test says: GREEN on {ds['counts']['GREEN']}, NEUTRAL on {ds['counts']['NEUTRAL']}, RED on only {ds['counts']['RED']} of {ds['evenings']} evenings, so GREEN against RED is too few to test (not \"no difference\"). "
      f"GREEN against NEUTRAL: the ranges overlap on all {len(sep)} targets; the largest gap is MOTION_20 at {f(gr['GREEN']['mean'], 2, True)}R a day on GREEN evenings against {f(gr['NEUTRAL']['mean'], 2, True)}R on NEUTRAL. "
      f"It changed state {ds['mbi_changes']} times against breadth's {ds['breadth_changes']}. Warning day (three or more red readings while not RED): {ds['warning_days']} sessions, {W['r10']['warning_evenings']} with a full outcome window, too few to test; "
      f"stocks then rose {f(W['r10']['warning_mean'], 2, True)}% over 10 sessions against {f(W['r10']['other_mean'], 2, True)}% on other evenings. Dropping the store's first 250 sessions (the 200-EMA's warm-up) changes none of this "
      f"({sd.get('evenings')} evenings, RED {(sd.get('counts') or {}).get('RED')}, separation {sd.get('non_overlap')} of {len(sep)}).")
    w("- Next: show it beside the breadth state, no gate; let forward sessions collect RED evenings.\n")
    if a:
        w("**Reactor Scale** (unusual activity: today's trade size and delivery share against the stock's usual over 20 sessions; 5.0+ = surge; close above the day's average price = accumulation).")
        w(f"- Where it stood ({lat.get('session')}): {lat.get('accumulation_surges')} accumulation and {lat.get('distribution_surges')} distribution surges among {lat.get('stocks')} stocks. The formula, recovered from text here, "
          f"reproduces the stored 8 Nov values: {pct(vb['share_within_0.1'])} of {vb['stocks_scored']} stocks within 0.1, surge flag {pct(vb['surge_flag_agree'])}, stored surge days {pct(vb['hist_recall'])} found ({pct(vb['hist_precision'])} of ours stored; "
          f"{ru.get('score_4_95_to_5')} of the {ru.get('not_stored')} extra days score 4.95-4.99, which round to 5.0 but the stored history counts only unrounded 5.0+).")
        w(f"- What the test says: an accumulation surge was followed by more big moves the NEXT day than same-volatility stocks ({lift(a['x1']['vol'])}, q {f(Q['C|A_SURGE|x1_vs_same_volatility']['q'], 3)}), "
          f"but by fewer over 20 sessions than same-strength stocks ({lift(a['x20']['str'])}). {f(a['signs_share_pct']['any'], 0)}% of its days already carry a volume, delivery or pocket-pivot sign; without them {lift(ns['x20']['str'])}. "
          f"Trade lists with a per-day range above zero: {sum(1 for x in (a, dd) for rk in ('ref', 'wave') if (x[rk].get('net_per_day') or {}).get('lo', -1) > 0)} of 4.")
        w("- Next: show the surge as a next-day field only; ASK LOCAL for the monorepo formula text to confirm the recovery.\n")
    else:
        w("**Reactor Scale**: " + C.get("not_run", "not run") + "\n")
    if cb:
        w(f"**The combined look** (strength 80+, MBI not RED, an accumulation surge in the last 5 sessions): {cb['ref']['fills']} trades, {rng(cb['ref'].get('net_per_day'))}R a day; {cb['support']} in this window.\n")
    w(f"**Many tests:** {m['cells_q_le_0.10']} of {m['cells_in_fdr']} cells have q 0.10 or less: " + "; ".join(surv) + f". {sum(1 for k in surv if k.endswith('x20_vs_same_strength'))} are big-move rate lifts against same-strength stocks, "
      f"{sum(1 for k in surv if k.startswith('B|RS'))} of them the strength controls; {sum(1 for k in surv if 'net' in k)} are money results. No cell is called an edge.\n")
    rn = B["RS_NOT_MS"]
    w(f"**Where Mswing and strength disagree** (descriptive, chosen after the fact): strength 95+ with Mswing under its 70th percentile, {rn['first_entries']} entries, {f(rn['ref']['net_per_trade'], 2, True)}R a trade "
      f"({rn['ref']['concentration']['distinct_stocks']} stocks; without the top five {f(rn['ref']['concentration']['net_per_trade_without_top5'], 2, True)}R).\n")
    inv = d["inventory"]; ny = sum(1 for r in inv if r["testable_now"].startswith("yes"))
    w(f"**Other computed signals never used as a conditioning axis:** {len(inv)} (table below); {ny} testable in this copy now or after a replay.\n")
    w("The three signals go to the screens only as descriptive fields (`web/public/data/tool_signals_daily.json`), no verdict words. Nothing here is an edge; forward paper decides.\n")
    w("## Other computed signals (the map for the next rounds)\n")
    w("| Signal | Where computed | History here | Testable now (why) |\n|---|---|---|---|")
    for r in inv: w(f"| {r['signal']} | {r['where']} | {r['history_here']} | {r['testable_now']} ({r['why']}) |")
    w("\n## A. MBI-EM against the breadth state\n")
    w("Per-day mean (90% range; none under 30 evenings). Net R: study 1's recipe.\n")
    w("| Target | GREEN | NEUTRAL | RED | rising | choppy | falling | late gap MBI / breadth | support |\n|---|---|---|---|---|---|---|---|---|")
    for k, x in sep.items():
        mw, bw = x["mbi_whole"], x["breadth_whole"]
        cell = lambda s: f"{f(s['mean'], 3, True)}" + (f" ({f(s['range'][0], 3, True)} to {f(s['range'][1], 3, True)})" if s["range"] else "")
        w(f"| {k} | {cell(mw['GREEN'])} | {cell(mw['NEUTRAL'])} | {cell(mw['RED'])} | {cell(bw['rising'])} | {cell(bw['choppy'])} | {cell(bw['falling'])} | {f(x['mbi_late']['_separation'], 3)} / {f(x['breadth_late']['_separation'], 3)} | {x['support']} |")
    ag = ds["agreement_mbi_x_breadth"]
    w("\nEvenings by state (MBI rows, breadth columns):\n\n| | rising | choppy | falling |\n|---|---|---|---|")
    for s in ("GREEN", "NEUTRAL", "RED"): w(f"| {s} | {ag[s]['rising']} | {ag[s]['choppy']} | {ag[s]['falling']} |")
    w(f"\nMBI changed state {ds['mbi_changes']} times, breadth {ds['breadth_changes']} times. At the last six breadth changes MBI changed this many sessions earlier (negative = later): "
      + "; ".join(f"{t['breadth_change']} to {t['to']}: {t['mbi_lead_sessions'] if t['mbi_lead_sessions'] is not None else 'none within 20'}" for t in ds["last_six_breadth_changes"]) + ".")
    w(f"\nWarning day ({W['r5']['warning_evenings']} evenings) against the other {W['r5']['other_evenings']} (too few for a range):\n\n| Measure | warning | other |\n|---|---|---|")
    for k, lab in (("r5", "5-session return, %"), ("r10", "10-session return, %"), ("x5", "explosion within 5"), ("x10", "explosion within 10")):
        w(f"| {lab} | {f(W[k]['warning_mean'], 3, True)} | {f(W[k]['other_mean'], 3, True)} |")
    w("\n## B. Mswing against the strength rank\n")
    w("First entries; late = last 40%.\n")
    w("| Set | entries | explosion 20 rate | vs all | vs same volatility | vs same strength | late | 15% fall vs same strength |\n|---|---|---|---|---|---|---|---|")
    for k in ("M_TOP10", "M_ABOVE_RISING", "M_CROSS5", "RS95", "RS80", "RS_NOT_MS"):
        x = B[k]; ll = x["x20"]["str"]["late_lift"]
        w(f"| {k} | {x['first_entries']} | {pct(x['x20']['rate'])} | {lift(x['x20']['all'])} | {lift(x['x20']['vol'])} | {lift(x['x20']['str'])} | {f(ll['lift']) if ll else 'n/a'}x | {lift(x['fall20']['str'])} |")
    w("\nTrades: ref = study 1 recipe, net R; wave = E1 S3 X4 A0, net % of entry.\n")
    w("| Set | ref fills | ref per day | ref excess same strength | ref without top 5 | wave fills | wave per day | wave excess same strength |\n|---|---|---|---|---|---|---|---|")
    for k in ("M_TOP10", "M_ABOVE_RISING", "M_CROSS5", "RS95", "RS80"):
        c, g = B[k]["ref"], B[k]["wave"]
        w(f"| {k} | {c['fills']} | {rng(c.get('net_per_day'))} | {rng(c.get('excess_str_per_day'))} | {f((c.get('concentration') or {}).get('net_per_trade_without_top5'), 2, True)} | {g['fills']} | {rng(g.get('net_per_day'))} | {rng(g.get('excess_str_per_day'))} |")
    w(f"\nMarket series: equal-weight universe index (the script's index is not in the daily files). Cross-check with NIFTY 500 to {n5['last_date']}: correlation of the two market Mswing series {f(n5['corr_market_mswing_proxy_vs_nifty500'])}; "
      f"same side of the market for {pct(n5['same_side_share'])} of stock-evenings; above-market-and-rising lift against same strength {lift(n5['M_ABOVE_RISING_nifty500_x20_vs_same_strength'])} with NIFTY 500, "
      f"{lift(n5['M_ABOVE_RISING_proxy_same_evenings_x20_vs_same_strength'])} with the proxy on the same evenings.\n")
    w("## C. Reactor Scale\n")
    w("Reproduction of the stored 8 Nov values (thresholds: 90% within 0.1, 97% surge agreement, 90% of events both ways):\n")
    w("| Usual trade size / usual delivery | within 0.1 | surge agree | events found | ours stored |\n|---|---|---|---|---|")
    for k, x in v["variants"].items(): w(f"| {k}{' (chosen)' if k == v['chosen'] else ''} | {pct(x['share_within_0.1'])} | {pct(x['surge_flag_agree'])} | {pct(x['hist_recall'])} | {pct(x['hist_precision'])} |")
    if a:
        w(f"\nResult: {'passed' if v['passed'] else 'failed'}. Rank correlation of Reactor with volume against its median: {f(C['spearman_reactor_vs_vol_x']['median'])}.\n")
        w("| Set | entries | next-day explosion vs same volatility | explosion 20 vs same strength | 15% fall vs same strength | with a study 2 sign |\n|---|---|---|---|---|---|")
        for k, x in (("A_SURGE", a), ("D_SURGE", dd), ("A_NOSIGN", ns)):
            w(f"| {k} | {x['first_entries']} | {lift(x['x1']['vol'])} | {lift(x['x20']['str'])} | {lift(x['fall20']['str'])} | {f((x.get('signs_share_pct') or {}).get('any'), 0)}{'%' if x.get('signs_share_pct') else ''} |")
        w("\n| Set | ref fills | ref per day | ref without top 5 | wave fills | wave per day | wave without top 5 |\n|---|---|---|---|---|---|---|")
        for k, x in (("A_SURGE", a), ("D_SURGE", dd)):
            c, g = x["ref"], x["wave"]
            w(f"| {k} | {c['fills']} | {rng(c.get('net_per_day'))} | {f((c.get('concentration') or {}).get('net_per_trade_without_top5'), 2, True)} | {g['fills']} | {rng(g.get('net_per_day'))} | {f((g.get('concentration') or {}).get('net_per_trade_without_top5'), 2, True)} |")
    if cb:
        w("\n## D. The combined look (study 1 recipe, net R)\n\n| Set | fills | per trade | per day | without top 5 |\n|---|---|---|---|---|")
        for k, x in D.items():
            c = x["ref"]; w(f"| {k} | {c['fills']} | {f(c.get('net_per_trade'), 2, True)} | {rng(c.get('net_per_day'))} | {f((c.get('concentration') or {}).get('net_per_trade_without_top5'), 2, True)} |")
    if X.get("first_entry_test"):
        w("\n## First entries and newly liquid stocks (audit, descriptive)\n")
        w("Big moves within 20 sessions against same-strength stocks. Every evening = every evening the stock is in the set; new = not on the liquid list on all of the 20 evenings before. "
          "Strength 80+ / 90+ rows read 1.00x on every evening by construction (the set is whole strength deciles).\n")
        w("| Set | every evening | every evening vs same volatility | first entries | first, new to the list | first, not new |\n|---|---|---|---|---|---|")
        for k, v in X["first_entry_test"].items():
            w(f"| {k} | {L1(v['member'])} | {L1(v['member_vol'])} | {L1(v['first'])} | {L1(v['first_new'])} (n {v['first_new']['n']}) | {L1(v['first_old'])} (n {v['first_old']['n']}) |")
        w("")
    w("\n## Checks, changes, limits\n")
    cs = m["cut_store_checks"]
    w(f"- No look-ahead: stores cut at {', '.join(c['cut_session'] for c in cs)} give identical values (largest Mswing difference {max(c['mswing_max_abs_diff'] for c in cs)}, "
      f"MBI state differences {sum(c['mbi_state_or_warning_differences'] for c in cs)}, largest Reactor difference {max(c['reactor_max_abs_diff'] for c in cs)}).")
    w(f"- MBI universe: {A['mbi_universe']['rule']}.")
    nc = sum(1 for x in sep.values() if x["green_minus_red"] is None) + sum(1 for x in W.values() if x["contrast"] is None)
    w(f"- FDR family: {m['cells_in_fdr']} cells; {nc} of the 8 MBI contrasts had too few RED or warning evenings and count with p = 1, as registered.")
    w("- Changed after registration: " + "; ".join(m["changed_after_registration"]) + ".")
    if X.get("cut_stores"):
        w("- Independent audit (`tools/research/tool_signals_audit.py`, own code): stores cut at " + ", ".join(c["cut"] for c in X["cut_stores"]) + f" give identical Mswing, MBI and Reactor values "
          f"(largest differences {max(c['mswing_max_diff'] for c in X['cut_stores'])}, {sum(c['mbi_differences'] for c in X['cut_stores'])}, {max(c['reactor_max_diff'] for c in X['cut_stores'])}) with the universe's fund list held fixed; "
          f"the frozen fund screen reads the whole store, so with each cut store's own list the market Mswing moves by up to {max(c['market_mswing_max_diff_cut_fund_mask'] for c in X['cut_stores'])} "
          f"({max(c['fund_symbols_flagged_differently'] for c in X['cut_stores'])} fund-like symbols flagged differently).")
    w("- Limits: one window read many times; MBI from October 2025 only; the market Mswing is a proxy for the script's index; daily bars only; the fund screen is heuristic.")
    txt = "\n".join(L) + "\n"
    OUT.write_text(txt, encoding="utf-8")
    words = len(re.findall(r"\S+", txt))
    print(f"wrote {OUT} ({words} words)")


if __name__ == "__main__":
    main()
