#!/usr/bin/env python3
"""design/RIDE_THE_WAVE_2026-11-14.md from design/data/ride_the_wave.json ONLY (every number below is read from the JSON).
Usage, from SatMaps/: python3 tools/research/wave_report.py"""
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "design" / "data" / "ride_the_wave.json"; DST = ROOT / "design" / "RIDE_THE_WAVE_2026-11-14.md"
ATTR = "attr-satmaps-cloud-ride-the-wave-20261114-072"
REF = "E1S1X1A0"


def f(x, n=1, sign=False):
    """half-up rounding of the JSON's decimal value (a stored 0.7545 prints 0.755, not the binary-float 0.754)"""
    if x is None: return "n/a"
    x = float(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-n), rounding=ROUND_HALF_UP))
    return (f"{x:+.{n}f}" if sign else f"{x:.{n}f}")


def rng(b, n=2):
    return "n/a" if not b else f"{b['mean']:+.{n}f} ({b['lo']:+.{n}f} to {b['hi']:+.{n}f})"


def share(c):
    s = (c.get("concentration") or {}).get("top5_share_of_total_gross")
    return "n/a" if s is None else f"{100 * s:.0f}%"


def main():
    d = json.loads(SRC.read_text(encoding="utf-8")); m = d["_meta"]; P1 = d["part1_map"]; G = d["part2_grid"]; AC = d["part3_account"]
    cells = G["cells"]; words = m["recipe_words"]; L = []
    a = lambda s="": L.append(s)
    c3, oc = P1["C3R"]["whole"], P1["OWNER_COMBO"]["whole"]; ef = c3["e_fall_day"]
    pa3, po = c3["a_path_order"], oc["a_path_order"]
    best = {p: G["ranking"][p][0] for p in G["ranking"]}
    ref3, refo = cells["C3R"][REF], cells["OWNER_COMBO"][REF]
    b3, bo = cells["C3R"][best["C3R"]], cells["OWNER_COMBO"][best["OWNER_COMBO"]]
    acc3 = AC["pools"]["C3R"][REF]["by_risk"]; acco = AC["pools"]["OWNER_COMBO"][REF]["by_risk"]
    n_q = G["fdr"]["cells_q_le_0.10"]; n_cells = G["fdr"]["cells_tested"]
    trail_pools = [p for p, rk in G["ranking"].items() if any(c[4:6] in ("X3", "X4") for c in rk[:3])]
    sig = m["first_entries"]; lost = {p: P1[p]["not_fillable_next_open"] for p in P1}
    def med_start(br):
        sd = br["start_dates"]; return sd["median_pct"], sd["worst_pct"], sd["best_pct"], float(np.median([z["max_drawdown_pct"] for z in sd["runs"]])), sd["worst_drawdown_pct"]
    ks3 = ("0.5%", "1.0%", "2.0%")

    a("# Ride the wave: entries, stops and exits inside the volatile pools (14 Nov 2026)"); a()
    a(f"Attribution-ID: {ATTR}"); a()
    a(f"Owner's question: \"Can't we plan our entry and exit in a smart way to ride the moves and exit with lower loss/risk? ... For asymmetric gains we can't we over safe, right?\" "
      f"Every number is read from `design/data/ride_the_wave.json` (`tools/research/ride_the_wave.py`, rules `web/tools/wave_core.py`). "
      f"**EXPLORATORY:** this window ({m['store']}) has been mined many times; nothing is tiered, no recipe is an edge, only forward paper can judge. "
      f"Registration: `design/RIDE_THE_WAVE_PREREG_2026-11-14.md`, md5 {m['prereg_md5']}, written {m['prereg_modified_utc']}, run started {m['run_started_utc']}.")
    a()
    a("## The answer in plain words"); a()
    a(f"1. **Two words first.** R is the amount a trade risks: the distance from the entry to its first stop (+2R = made twice what it risked; -1R = stopped as planned). "
      f"A normal day is the stock's average daily high-to-low range over 20 sessions.")
    a(f"2. **The crashes mostly come first, not after a run.** Of the {pa3['entries']} history-of-big-moves (C3R) entries, {pa3['fallers_close15']} later closed 15%+ below the entry; only {f(pa3['fallers_first_up10_pct'])}% of those had first traded 10% above the entry (intraday high, before that close) and {f(pa3['fallers_first_up20_pct'])}% 20% above "
      f"(owner's combination: {f(po['fallers_first_up10_pct'])}% and {f(po['fallers_first_up20_pct'])}% of {po['fallers_close15']}). So most big falls were trades that never worked: the entry and the first stop decide them, not the trailing exit.")
    a(f"3. **The runs rarely dip deep first, and most falls are slides, not gaps.** Of the {pa3['winners_close20']} C3R entries that closed 20%+ up, {f(pa3['winners_first_down10_pct'])}% had first traded 10% under the entry "
      f"and {f(pa3['winners_first_down15_pct'])}% 15% under (intraday low, before the +20% close; owner's combination {f(po['winners_first_down10_pct'])}% and {f(po['winners_first_down15_pct'])}%), "
      f"while {f(pa3['all_entries_ever_down10_pct'])}% of all C3R entries traded 10% under the entry at some point in 40 sessions. A stop near -10% would have cut only those few winners. "
      f"{f(ef['grind_pct'])}% of the C3R 15% falls had no 5% gap-down before the 15% close (open against the previous close): they slid, so a stop can act on them; {f(ef['with_gapdown5_pct'])}% had such a gap, which a stop cannot fully escape.")
    pc = c3["c_rider_pullback"]; dt = c3["d_time"]; ef = c3["e_fall_day"]
    a(f"4. **The pullback a rider must sit through: about {f(-pc['pullback_close_pct']['p50'], 0)}-{f(-pc['pullback_close_pct']['p10'], 0)}% on closes.** The {pc['big_winners_mfe30']} C3R entries whose high reached 30%+ above the entry pulled back, before their peak, by a median {f(pc['pullback_close_pct']['p50'])}% on closes "
      f"({f(pc['pullback_close_adr']['p50'], 2)} normal days) and one in ten by {f(pc['pullback_close_pct']['p10'])}% ({f(pc['pullback_close_adr']['p10'], 2)} normal days); measured from the intraday low the median is {f(pc['pullback_low_pct']['p50'])}% "
      f"({f(pc['pullback_low_adr']['p50'], 2)} normal days). A close-based trail of {f(-pc['pullback_close_adr']['p50'], 2)} normal days would have stopped half of them before the peak; "
      + (f"one of 3 normal days (wider than the 1-in-10 pullback) kept at least nine in ten.")
      if pc['pullback_close_adr']['p10'] > -3 else "even 3 normal days stopped more than one in ten.")
    a(f"5. **Patience: many winners start slowly, so a time stop cuts winners too.** {f(dt['winners_under3_after5_pct'])}% of the eventual C3R 20% winners were still under +3% at the close of the 5th session (entry day counted) and {f(dt['winners_under3_after10_pct'])}% at the 10th "
      f"(all entries: {f(dt['all_under3_after5_pct'])}% and {f(dt['all_under3_after10_pct'])}%). The median first close at +20% came {f(dt['sessions_to_close20']['p50'], 0)} sessions after the entry day. "
      f"A time stop cuts the dead trades and also that share of the winners.")
    a(f"6. **Managing the trade changed the result, but nothing passed the bar.** For C3R the reference recipe (buy-stop at the 20-session high, stop at the 5-session low, sell half at +3R and trail) made "
      f"{f(ref3['net_pct_per_trade'], 2, True)}% of the entry per trade ({f(ref3['net_R_per_trade'], 3, True)}R); the best-ranked cell ({best['C3R']}, best of {n_cells} in sample) made {f(b3['net_pct_per_trade'], 2, True)}% ({f(b3['net_R_per_trade'], 3, True)}R) "
      f"on {b3['fills']} fills, but {f(b3['concentration']['net_pct_per_trade_without_top5'], 2, True)}% without its five best stocks. "
      f"For the owner's combination: reference {f(refo['net_pct_per_trade'], 2, True)}%, best-ranked ({best['OWNER_COMBO']}, best of {n_cells} in sample) {f(bo['net_pct_per_trade'], 2, True)}% on {bo['fills']} fills ({f(bo['concentration']['net_pct_per_trade_without_top5'], 2, True)}% without its top five), but its margin over same-volatility stocks on the same recipe, {rng(bo.get('excess_pct_per_day'))}% a day, is not clear of zero. "
      + ("Both best cells use the add-on (A1): their R stays per first lot and the planned risk after the add is still 1R, but the % of entry is per first lot while up to about twice that capital is at work, so it flatters A1 cells against A0 cells in % terms." if best['C3R'][6:] == "A1" and best['OWNER_COMBO'][6:] == "A1" else ""))
    a(f"7. **Many recipes, so luck is expected.** {G['recipes']} recipes on {G['pools']} pools = {n_cells} cells; after the correction for testing many cells (BH, q 0.10 or less) {n_q} survive, and "
      f"{len(G['fdr']['candidates_for_forward_paper'])} meets the registered support rule. A wider trail (3 normal days under the highest close, X3 / X4) is in the top three of {len(trail_pools)} of {len(G['ranking'])} pools: a candidate for forward paper, not a finding. No cell is an edge.")
    m3 = {k: med_start(acc3[k]) for k in ks3}; mo = {k: med_start(acco[k]) for k in ks3}
    a(f"8. **\"We cannot be over-safe\": bigger risk per trade scales the average and the drawdown; it never creates an edge.** C3R reference on Rs 1.5 lakh, median of ten start dates at 0.5% / 1% / 2% risk a trade: "
      + " / ".join(f(m3[k][0], 1, True) + "%" for k in ks3) + " (worst start " + " / ".join(f(m3[k][1], 1, True) + "%" for k in ks3) + ", best " + " / ".join(f(m3[k][2], 1, True) + "%" for k in ks3) + "), "
      f"deepest drop: median over the ten starts " + " / ".join(f(m3[k][3]) + "%" for k in ks3) + ", worst start " + " / ".join(f(m3[k][4]) + "%" for k in ks3) + ". "
      f"The owner's combination reference: median " + " / ".join(f(mo[k][0], 1, True) + "%" for k in ks3) + " (worst " + " / ".join(f(mo[k][1], 1, True) + "%" for k in ks3) + ", best " + " / ".join(f(mo[k][2], 1, True) + "%" for k in ks3) + "), "
      f"worst-start drop " + " / ".join(f(mo[k][4]) + "%" for k in ks3) + f", and on the first start net R per trade below zero at every size ({f(acco['0.5%']['net_R_per_trade'], 3, True)} / {f(acco['1.0%']['net_R_per_trade'], 3, True)} / {f(acco['2.0%']['net_R_per_trade'], 3, True)}): "
      f"a bigger bet on a negative average only deepens the drop.")
    a(f"9. **Being \"safe\" is the size, not a tight stop.** Tight stops lose (studies 1 and 3) and a wider stop only renames R, so recipes are compared in % of the entry. No stop for the first 3 sessions (S3) "
      f"gave a worst single loss of {f(b3['worst_loss_R'], 2)}R in C3R's best cell: the gap risk is real. Asymmetry comes from a few big runs paying for many small losses, at a size whose drawdown you can sit through.")
    a(f"10. **What to do with this.** Do not trade any of these recipes for money. The top cells of C3R and the owner's combination, beside the reference, are fair forward paper lanes; "
      f"their account results depend heavily on a few stocks and on which trades got a slot (C3R's reference account, first start at 1%, took {acc3['1.0%']['trades']} of {AC['pools']['C3R'][REF]['lane_trades_offered']} fills and made {f(acc3['1.0%']['net_R_per_trade'], 3, True)}R a trade against {f(ref3['net_R_per_trade'], 3, True)}R over all fills).")
    a()
    # ------------------------------------------------------------------ Part 1
    a("## Part 1: the map of the wave (next-open entry, 40 sessions)"); a()
    same = max(max(v["whole"]["a_path_order"][k] or 0 for k in ("winners_down10_same_session_pct", "winners_down15_same_session_pct", "fallers_up10_same_session_pct", "fallers_up20_same_session_pct")) for v in P1.values())
    a("Unit: a first entry bought at the next open (signals in brackets where a next open could not be filled). Winners = a CLOSE 20%+ above the entry, fallers = a CLOSE 15%+ below, big winners = an intraday HIGH 30%+ above. "
      "\"First -10%\" = the intraday LOW reached 10% under the entry before the winning close; \"first +10%\" = the intraday HIGH reached 10% above before the falling close"
      + (" (never on the same session)" if same == 0 else f" (same-session cases, up to {f(same)}%, in the JSON)") + ". Pullback = deepest close-to-highest-close drop before the peak (the intraday-low version is in the JSON). \"After 5 sessions\" = the close of the 5th session, the entry day counted. "
      "Gap-down = an open 5%+ under the previous close, on any session up to the 15% close.")
    a()
    a("| Pool | Entries (signals) | Winners | of them first -10% / -15% (low) | Fallers | of them first +10% / +20% (high) | Big winners | pullback median / 1 in 10 (normal days) | Winners under +3% after 5 / 10 sessions | Falls with a 5% gap-down |")
    a("|---|---|---|---|---|---|---|---|---|---|")
    for p, v in P1.items():
        w = v["whole"]; x = w["a_path_order"]; c = w["c_rider_pullback"]; t_ = w["d_time"]; e = w["e_fall_day"]
        pb = f"{f(c['pullback_close_pct']['p50'])}% / {f(c['pullback_close_pct']['p10'])}% ({f(c['pullback_close_adr']['p50'], 2)} / {f(c['pullback_close_adr']['p10'], 2)})" if "pullback_close_pct" in c else "too few"
        a(f"| {p} | {x['entries']}{f' ({sig[p]})' if lost[p] else ''} | {x['winners_close20']} ({f(x['winners_share_pct'])}%) | {f(x['winners_first_down10_pct'])}% / {f(x['winners_first_down15_pct'])}% | {x['fallers_close15']} ({f(x['fallers_share_pct'])}%) | "
          f"{f(x['fallers_first_up10_pct'])}% / {f(x['fallers_first_up20_pct'])}% | {c['big_winners_mfe30']} | {pb} | {f(t_['winners_under3_after5_pct'])}% / {f(t_['winners_under3_after10_pct'])}% | {f(e['with_gapdown5_pct'])}% |")
    a()
    a("Best gain and worst loss over 40 sessions, C3R, deciles 10..90 in % of the entry (chart series in the JSON for every pool):"); a()
    a("| Series | " + " | ".join(f"p{k}" for k in range(10, 100, 10)) + " |"); a("|---|" + "---|" * 9)
    for lab, k, grp in (("best gain, ended up", "mfe_pct", "winners_up_at_end"), ("best gain, ended down", "mfe_pct", "losers_down_at_end"), ("worst loss, ended up", "mae_pct", "winners_up_at_end"), ("worst loss, ended down", "mae_pct", "losers_down_at_end")):
        dd = c3["b_excursions"][k][grp]; a(f"| {lab} (n {dd['n']}) | " + " | ".join(f(dd[f'p{q}']) for q in range(10, 100, 10)) + " |")
    a()
    a("By market state on the signal evening (fewer than 30 entries: too few):"); a()
    a("| Pool | State | Entries | Winners first -10% | Fallers first +10% | Big-winner pullback median |"); a("|---|---|---|---|---|---|")
    for p in ("C3R", "OWNER_COMBO"):
        for s, v in P1[p]["by_state"].items():
            if "a_path_order" not in v: a(f"| {p} | {s} | {v['entries']} | too few | too few | too few |"); continue
            x = v["a_path_order"]; c = v["c_rider_pullback"]
            a(f"| {p} | {s} | {x['entries']} | {f(x['winners_first_down10_pct'])}% of {x['winners_close20']} | {f(x['fallers_first_up10_pct'])}% of {x['fallers_close15']} | " + (f"{f(c['pullback_close_pct']['p50'])}%" if "pullback_close_pct" in c else "too few") + " |")
    a()
    # ------------------------------------------------------------------ Part 2
    a("## Part 2: the grid"); a()
    a(f"Recipe code = entry + stop + exit + add-on. E1 {words['E1']}; E2 {words['E2']}; E3 {words['E3']}; E4 {words['E4']}. S1 {words['S1']}; S2 {words['S2']}; S3 {words['S3']}. "
      f"X1 {words['X1']}; X2 {words['X2']}; X3 {words['X3']}; X4 {words['X4']}. A0 {words['A0']}; A1 {words['A1']}. Cost 0.40% round trip; 40 sessions; buy-stops on the pessimistic fill-day bound (optimistic in brackets). "
      f"Ranges: 90% block-bootstrap over signal evenings. Excess: against the same recipe on same-volatility stocks that evening. Top-5 share: the five best stocks' share of the summed gross gain (over 100%: the rest lost in total; n/a: no total gain). "
      f"Fills are out of the pool's first signals ({', '.join(f'{p} {sig[p]}' for p in sig)}). "
      f"Add-on cells (A1): R and % are per first lot; after the add the planned risk is still 1R (the first lot's stop moves to its entry), so R compares fairly with A0 cells, while % of entry is on the first lot although up to about twice that capital is at work. "
      f"On a buy-stop fill bar that opened at or under the stop the trade is sold at that open (study 3's convention, harsher than the true worst case). "
      f"Shown: the two best-ranked (best of {n_cells} in sample, not edges), the reference and the worst per pool; all {n_cells} cells in the JSON.")
    a()
    a("| Pool | Cell | Fills | Net % per trade | Net % per day (range) | Net R per trade | Excess % per day (range) | Top-5 share | Without top 5, % per trade | Worst loss R | q |")
    a("|---|---|---|---|---|---|---|---|---|---|---|")
    for p, rk in G["ranking"].items():
        show = rk[:2] + ([REF] if REF not in rk[:2] else []) + rk[-1:]
        for cid in show:
            c = cells[p][cid]; o = c.get("optimistic")
            npt = f(c["net_pct_per_trade"], 2, True) + (f" ({f(o['net_pct_per_trade'], 2, True)})" if o else "")
            a(f"| {p} | {cid}{' (ref)' if cid == REF else ''} | {c['fills']} | {npt} | {rng(c.get('net_pct_per_day'))} | {f(c['net_R_per_trade'], 3, True)} | {rng(c.get('excess_pct_per_day'))} | {share(c)} | "
              f"{f(c['concentration']['net_pct_per_trade_without_top5'], 2, True)} | {f(c['worst_loss_R'], 2)} | {f(c['q_bh'], 2)} |")
    a()
    a(f"Cells surviving the many-tests correction (q 0.10 or less): {n_q} of {n_cells}. Cells meeting the registered support rule: {len(G['fdr']['candidates_for_forward_paper'])}. "
      f"Early / late and market-state splits of every cell are in the JSON.")
    a()
    # ------------------------------------------------------------------ Part 3
    a("## Part 3: the account (Rs 1,50,000, at most 6 positions, 25% cap)"); a()
    a(f"Rules: {AC['rules']}. Ten staggered starts ({AC['starts'][0]} .. {AC['starts'][-1]}); random = 200 runs of the same recipe on random universe stocks. "
      f"Headline = the MEDIAN of the ten start dates, with the worst and best start beside it; the columns marked 'first start' are the single run from {AC['starts'][0]}.")
    a()
    a("| Pool | Cell | Return, median of ten starts (worst to best), at 0.5% / 1% / 2% risk | Max drop, median over the ten starts (worst start), at 0.5% / 1% / 2% | First start: return at 0.5% / 1% / 2% | First start: net R per trade at 0.5% / 1% / 2% | First start at 1%: trades (fills offered) | Longest losing run | First start at 1%: without top 3 / 5 / 10 stocks | First start at 1%: random runs it beat |")
    a("|---|---|---|---|---|---|---|---|---|---|")
    for p, cs in AC["pools"].items():
        for cid, c in cs.items():
            br = c["by_risk"]; s = br["1.0%"]; sd = s["start_dates"]; ks = ("0.5%", "1.0%", "2.0%")
            ms = {k: med_start(br[k]) for k in ks}
            a(f"| {p} | {cid}{' (ref)' if cid == REF else ''} | " + " / ".join(f"{f(ms[k][0], 1, True)}% ({f(ms[k][1], 1, True)} to {f(ms[k][2], 1, True)})" for k in ks) + " | "
              + " / ".join(f"{f(ms[k][3])}% ({f(ms[k][4])})" for k in ks) + " | " + " / ".join(f(br[k]['return_pct'], 1, True) + "%" for k in ks) + " | "
              + " / ".join(f(br[k]['net_R_per_trade'], 3, True) for k in ks) + f" | {s['trades']} ({c['lane_trades_offered']}) | {s['longest_losing_run']} | "
              f"{f(s['without_top3']['return_pct'], 1, True)} / {f(s['without_top5']['return_pct'], 1, True)} / {f(s['without_top10']['return_pct'], 1, True)}% | {f(s['random_picks']['share_of_random_runs_ending_lower_pct'], 1)}% |")
    hs = AC["hold_every_stock"]; hv = [v["return_pct"] for v in hs.values()]
    a()
    a(f"Holding every universe stock equal-weight from the same ten starts: {f(min(hv), 1, True)}% to {f(max(hv), 1, True)}% (first start {f(hs[AC['starts'][0]]['return_pct'], 1, True)}%, drop {f(hs[AC['starts'][0]]['max_drawdown_pct'])}%). "
      f"Removing a stock, or changing the risk, changes which later trades get a slot (the 25% cap and cash also cut positions and adds at 2%), so results need not move in order.")
    a()
    a("## Limits"); a()
    a(f"- One window of {m['signal_evenings']} signal evenings, already mined by three studies: every result is exploratory and every account return is a path through one window (ten start dates shown). Concentration is high everywhere: see the top-5 column beside each return.")
    a(f"- A buy-stop's fill day cannot be ordered from daily bars: pessimistic bound headline. Gaps through a stop fill at the open (worst-loss column).")
    a(f"- Loader: {m['loader']}. Reproduction of study 3 before reading: " + "; ".join(f"{k} {v['here_trades']} fills {f(v['here_net_R_per_trade'], 4, True)}R (study 3: {v['study3_trades']}, {v['study3_net_R_per_trade']:+.3f})" for k, v in d["reproduction_of_study3"].items()) + ".")
    a("- No intraday bars, results content or 2010 store here. The random control is always fully invested; the pool lanes often are not.")
    a()
    # ------------------------------------------------------------------ correction, 16 Nov 2026 (read from the audit's extra file)
    xa = json.loads((ROOT / "design" / "data" / "rs_group_audit_extra.json").read_text(encoding="utf-8"))
    xc = xa["contamination"]["studies"]; xn = xa["newly_liquid"]["groups"]["turnover_crossers"]; WIDE = "E1S3X4A0"
    a("## Correction, 16 Nov 2026: newly-liquid entries"); a()
    a(f"Added 16 Nov 2026 from `design/data/rs_group_audit_extra.json` (`{xa['_meta']['built_by']}`, the independent audit of the stock-strength / group-strength study; {xa['_meta']['status']}). "
      f"Every entry here is a first entry, and a stock that has just joined the liquid list is very often one: newly liquid = {xa['newly_liquid']['definitions']['first_20_liquid_evenings']}. "
      f"Such stocks have usually already run (first-time turnover crossers: median {f(xn['prior20_return_median_pct'], 1, True)}% in the 20 sessions before, {f(xn['next20_return_median_pct'], 1, True)}% in the 20 after; "
      f"{f(xn['explosion_in_prior_20_pct'], 0)}% with an explosion in the 20 before, against {f(xa['newly_liquid']['all_rows']['explosion_in_prior_20_pct'], 1)}% of all liquid stock-evenings). "
      f"The audit re-derived this study's first entries through the frozen cores and recomputed the headline numbers without them (pessimistic bound, as in Part 2).")
    a()
    a("| Pool | First entries | Newly liquid | Winners, close +20% (with / without) | Fallers, close -15% (with / without) | Reference E1S1X1A0: fills, net R / trade (with / without) | Without top 5 (with / without) | Wide trail E1S3X4A0: fills, net R / trade (with / without) | Without top 5 (with / without) | Material change (the audit's rule) |")
    a("|---" * 10 + "|")
    for p in ("C3R", "OWNER_COMBO"):
        c_ = xc[f"ride_the_wave|{p}"]; wa, wb = c_["all"], c_["without_newly_liquid"]
        a(f"| {p} | {c_['first_entries']} | {c_['in_first_20_liquid_evenings']} ({f(c_['share_pct'])}%) | {f(wa['winners_close20_pct'])}% / {f(wb['winners_close20_pct'])}% | {f(wa['fallers_close15_pct'])}% / {f(wb['fallers_close15_pct'])}% | "
          f"{wa[REF]['fills']}, {f(wa[REF]['net_R_per_trade'], 3, True)} / {wb[REF]['fills']}, {f(wb[REF]['net_R_per_trade'], 3, True)} | {f(wa[REF]['net_R_without_top5'], 3, True)} / {f(wb[REF]['net_R_without_top5'], 3, True)} | "
          f"{wa[WIDE]['fills']}, {f(wa[WIDE]['net_R_per_trade'], 3, True)} / {wb[WIDE]['fills']}, {f(wb[WIDE]['net_R_per_trade'], 3, True)} | {f(wa[WIDE]['net_R_without_top5'], 3, True)} / {f(wb[WIDE]['net_R_without_top5'], 3, True)} | "
          f"{', '.join(c_['material_changes']) or 'none'} |")
    a()
    a(f"The audit's rule for a material change: {xa['contamination']['threshold'].split(' = ', 1)[1]}.")
    a()
    ca, cb = xc["ride_the_wave|C3R"]["all"], xc["ride_the_wave|C3R"]["without_newly_liquid"]
    oa, ob = xc["ride_the_wave|OWNER_COMBO"]["all"], xc["ride_the_wave|OWNER_COMBO"]["without_newly_liquid"]
    assert cb[REF]["net_R_per_trade"] > ca[REF]["net_R_per_trade"] and cb[WIDE]["net_R_per_trade"] > ca[WIDE]["net_R_per_trade"] and not xc["ride_the_wave|OWNER_COMBO"]["material_changes"]  # the words below
    a(f"In plain words: for the history of big moves (C3R) the results improve slightly without its {xc['ride_the_wave|C3R']['in_first_20_liquid_evenings']} newly-liquid entries, which were losers: the reference recipe goes from "
      f"{f(ca[REF]['net_R_per_trade'], 3, True)}R to {f(cb[REF]['net_R_per_trade'], 3, True)}R a trade and the wide trail from {f(ca[WIDE]['net_R_per_trade'], 3, True)}R to {f(cb[WIDE]['net_R_per_trade'], 3, True)}R, "
      f"still resting on its five best stocks ({f(cb[WIDE]['net_R_without_top5'], 3, True)}R without them). The owner's combination barely moves ({xc['ride_the_wave|OWNER_COMBO']['in_first_20_liquid_evenings']} newly-liquid entries; wide trail "
      f"{f(oa[WIDE]['net_R_per_trade'], 3, True)}R to {f(ob[WIDE]['net_R_per_trade'], 3, True)}R). Nothing here becomes an edge; the forward paper lanes read on new sessions, and `design/PAPER_READ_COHORTS_PREREG_2026-11-16.md` adds a seasoned-cohort read beside each lane's registered read.")
    a()
    a("The original numbers above remain as audited; none was changed by this correction.")
    a()
    DST.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {DST}: {len(L)} lines, {len(' '.join(L).split())} words")


if __name__ == "__main__":
    main()
