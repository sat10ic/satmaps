#!/usr/bin/env python3
"""Write design/TRACK_RECORD_AUDIT_2026-11-16.md from design/data/track_record_audit_2026-11-16.json (16 Nov 2026).

The dated report is a point-in-time document: it reads the FROZEN copy of the audit JSON it was written from (the 13 Nov store,
git e7be318), not design/data/track_record_audit.json, which the nightly rebuilds for the screens. --src FILE reads another copy.

Every number in the report is read from the JSON; the script computes nothing new (test_build_track_record.py checks each number
in the Markdown against the JSON). Run after build_track_record.py:  python web/tools/build_track_record_report.py
"""
import json
from pathlib import Path

SAT = Path(__file__).resolve().parents[2]
SRC = SAT / "design" / "data" / "track_record_audit_2026-11-16.json"      # frozen source of the dated report (git e7be318)
NIGHTLY = SAT / "design" / "data" / "track_record_audit.json"            # rebuilt every evening; the screens read it, not this report
OUT = SAT / "design" / "TRACK_RECORD_AUDIT_2026-11-16.md"


def f(x, nd=2):
    if x is None:
        return "n/a"
    if isinstance(x, int):
        return f"{x:,}" if abs(x) >= 10000 else str(x)
    return f"{x:.{nd}f}"


def rng(b, unit="", nd=2):
    """'mean (90% range lo to hi; n calls on k stocks)'"""
    if not b:
        return "n/a"
    s = f"{f(b['mean'], nd)}{unit} [{f(b['lo90'], nd)} to {f(b['hi90'], nd)}; n {f(b['n'])}, {f(b['clusters'])} stocks]"
    return s + (", too few to judge" if b.get("judge") == "too few to judge" else "")


def sh(b):
    return f"{f(b['pct'])}% ({f(b['k'])} of {f(b['n'])}{', too few to judge' if b.get('judge') == 'too few to judge' else ''})"


def main():
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--src", default=str(SRC)); a = ap.parse_args()
    A = json.loads(Path(a.src).read_text(encoding="utf-8"))
    M, R, F, L, C = A["_meta"], A["reconciliation"], A["families"], A["leaks"], A["counts"]
    K = M["constants"]
    src = {s["source"]: s for s in A["sources"]}
    s1, s2 = src["S1 frozen lane calls"], src["S2 Muhurat-evening plans"]
    rec = {r["file"]: r for r in R}
    ll = rec["web/public/data/lane_ledgers.json"]
    rep = rec["design/data/lane_ledgers/*.jsonl (repeats)"]
    dec = rec["design/data/decisions/2026-11-08.jsonl"]
    sn = rec["web/public/data/snipe_ledger_summary.json"]
    pl = rec["web/public/data/paper_ledger.json"]
    pa = rec["web/public/data/paper_ledger_asym.json"]
    cs = rec["design/data/call_scores.jsonl"]
    tr = rec["design/data/track_record_full.json"]
    lc, lk = ll["counted"], ll["claims"]
    D, S, E, FI, FT, X = F["data"], F["selection"], F["entry"], F["fill"], F["follow_through"], F["exit"]
    w = []
    a = w.append
    a(f"# Track record audit, 16 Nov 2026")
    a("")
    bs = C["by_status"]
    a(f"**Only {f(lc['stated_rule_closed_by_13nov'])} of the {f(s1['with_plan'])} frozen lane calls have closed under their own lane's rule by {M['latest_price_session']}; "
      f"the {f(s2['with_plan'])} Muhurat-evening plans have no machine exit. Three call days, a small early sample: not a verdict on the tool's calls.**")
    a("")
    a("| Scoring | Closed | Not filled | Still running, marked at the latest close | Void | Waiting |")
    a("|---|---|---|---|---|---|")
    a(f"| The lane's own rule ({f(s1['with_plan'])} frozen lane calls) | {f(lc['stated_rule_closed_by_13nov'])} | {f(lc['stated_rule_not_filled_by_13nov'])} | "
      f"{f(lc['stated_rule_open_13nov'])} | {f(lc['stated_rule_void'])} | - |")
    a(f"| The uniform rule (all {f(C['calls_with_plan'])} calls) | {f(bs.get('CLOSED', 0))} | {f(bs.get('NOT_FILLED', 0))} | {f(bs.get('OPEN', 0))} | "
      f"{f(bs.get('VOID', 0))} | {f(bs.get('WAITING', 0))} |")
    a("")
    pv = C["by_provenance"]
    g_git = [g for g in pv if g.startswith("git shows")][0]
    g_st = [g for g in pv if g.startswith("saved before")][0]
    a(f"Save times: git shows {f(pv[g_git])} were saved before their session: "
      f"{f(s1['by_session_with_plan'].get('2026-11-09', 0))} frozen lane calls and {f(s2['with_plan'])} Muhurat plans, all for 9 Nov. "
      f"{f(pv[g_st])} ({f(s1['by_session_with_plan'].get('2026-11-02', 0))} for 2 Nov, {f(s1['by_session_with_plan'].get('2026-11-05', 0))} for 5 Nov) "
      f"rest on their files' own freeze stamps only: the repository's history starts on 8 Nov, after those sessions traded.")
    a("")
    a(f"Prices: NSE daily files to {M['latest_price_session']} ({f(M['price_sessions'])} sessions). Built by `web/tools/build_track_record.py` and "
      f"`web/tools/build_track_record_report.py`. Saved calls, not a backtest.")
    a("")
    a("## 1. What each file claims against what is there")
    a("")
    a("| File | Claims | Counted | Why they differ |")
    a("|---|---|---|---|")
    a(f"| lane_ledgers.json (as of {ll['asof']}) | {f(lk['n_frozen'])} frozen, {f(lk['open'])} open, {f(lk['resolved'])} resolved, {f(lk['filled'])} filled | "
      f"{f(lc['entries'])} entries; {f(lc['no_plan'])} have no entry/stop; by {M['latest_price_session']}: {f(lc['stated_rule_closed_by_13nov'])} closed with a full window, "
      f"{f(lc['stated_rule_not_filled_by_13nov'])} not filled, {f(lc['stated_rule_open_13nov'])} open, {f(lc['stated_rule_void'])} void (table above) | "
      f"\"resolved\" counts the {f(lk['unresolvable'])} rows that never had a plan; the resolver has not run since {ll['asof']}; "
      f"{f(lc['stopped_but_window_open'])} calls already hit a stop or trail but stay open until the {f(K['ledger_window_sessions'])}-session window ends |")
    a(f"| lane ledger repeats | {f(rep['claims']['calls'])} calls | {f(rep['counted']['stock_sessions'])} stock-sessions; {f(rep['counted']['stock_sessions_in_2plus_lanes'])} stocks in 2 or more lanes (up to {f(rep['counted']['max_lanes_one_stock'])}) | "
      f"one stock in several lanes is one bet counted several times |")
    a(f"| resolve_trade on a short window | - | {f(lc['resolver_time_exit_on_short_window'])} calls | X5 ends at the last bar it is given: any caller without lane_ledger's guard scores these before they can close |")
    a(f"| decisions 2026-11-08.jsonl | {f(dec['claims']['armed'])} armed | {f(dec['counted']['armed_with_plan'])} with a plan, {f(dec['counted']['stocks'])} stocks; {f(dec['counted']['stocks_also_frozen_for_9nov'])} also frozen for 9 Nov, "
      f"{f(dec['counted']['rows_with_a_different_entry'])} with a different entry | two plans for one session; all {f(dec['counted']['armed_with_plan'])} marked not stale on a special-session close |")
    a(f"| snipe_ledger_summary.json | {f(sn['claims']['counted'])} counted, {f(sn['claims']['pending'])} pending, {f(sn['claims']['voided'])} voided | "
      f"{f(sn['counted']['fresh_scored'])} scored, {f(sn['counted']['fresh_pending'])} pending, {f(sn['counted']['fresh_void'])} void (fresh rows) | "
      f"pending includes the void rows; {f(sn['counted']['records'])} rows from {sn['counted']['first_session']} have no write time and a replay mode: not saved calls |")
    a(f"| paper_ledger.json | {f(pl['claims']['signals'])} signals, {f(pl['claims']['open'])} open, {f(pl['claims']['closed'])} closed | "
      f"{f(pl['counted']['by_window'].get('forward', 0))} forward rows, {f(pl['counted']['by_window'].get('gap', 0))} replayed gap rows | gap rows were written after their outcome |")
    a(f"| call_scores.jsonl | {f(cs['claims']['lines'])} days, {f(cs['claims']['triggered_sum'])} triggered | {f(cs['counted']['distinct_days'])} distinct days | "
      f"repeated days; day totals only; the scored pages are not in this copy |")
    a(f"| track_record_full.json | {f(tr['claims']['family_entries'])} entries | {f(tr['counted']['entries_in_days'])} | agree; but these are shortlists with no stop or fill, not calls |")
    a("")
    a("Not counted as saved calls: the snipe ledger (no write time), the 8 Nov conviction list (committed after two of its sessions had traded), "
      "the 3 Nov decision rows (no freeze record), the legacy shortlists and the Sept-Oct call scores (day totals only).")
    a("")
    a("## 2. Where the record is weak")
    a("")
    a(f"Uniform rule: the entry as the call states it, {f(K['cost_pct'])}% cost per trade, the stop first when one day reaches both stop and target, a gap through the stop "
      f"sold at the open, the lane's exit, the stated horizon; a call still running is marked at the latest close. Brackets: 90% range from resampling whole stocks; n calls, stocks; under {f(K['min_n'])} calls, too few to judge. "
      f"There are only {len(set(s1['sessions']) | set(s2['sessions']))} call days, so calls on one day share the market's move: every range understates the uncertainty, and nothing here is a verdict on the tool's calls.")
    a("")
    a("**(a) Data.**")
    for g in D["calls_by_data"]:
        a(f"- {g['group']}: {f(g['n'])} calls ({f(g['share_pct'])}%); against the average stock {rng(g['selection_excess'], ' points')}.")
    a(f"- {sh(D['entry_reached_before_session'])} of the frozen 9 Nov calls had already reached their entry on the Muhurat session, before their own session.")
    a(f"- {sh(D['window_includes_muhurat'])} of calls count the one-hour Muhurat session as a full bar.")
    a("")
    a(f"**(b) Selection.** Pick bought at the call's open and held {f(K['selection_hold_sessions'])} sessions (or to the latest), against the average liquid stock bought the same way:")
    a(f"- against the average stock: {rng(S['vs_average_stock'], ' points')}; against stocks of the same normal-day band: {rng(S['vs_same_volatility'], ' points')}.")
    a(f"- picks that beat the average stock: {rng(S['beat_average_share'], '%')}.")
    for b in S["by_session"]:
        a(f"- {b['source']} {b['session']}: {f(b['n'])} calls, picks {f(b['pick_mean'])}% against {f(b['avg_stock'])}% for the average stock.")
    a("")
    a("**(c) Entry.**")
    a(f"- realistic fill above the stated entry: {rng(E['gap_nd'], ' normal days')}, or {rng(E['gap_pct'], '%')}.")
    a(f"- filled after a gap of half a normal day or more: {sh(E['filled_after_gap_half_nd'])}; one normal day or more: {sh(E['filled_after_gap_one_nd'])}.")
    a(f"- never filled: buy-stop on the call's session only {sh(E['never_filled_by_rule']['E1'])}; buy-stop working to expiry {sh(E['never_filled_by_rule']['BS_EXPIRY'])}; "
      f"buy limit working to expiry {sh(E['never_filled_by_rule']['LIMIT_EXPIRY'])}.")
    a(f"- move before the call: {rng(E['prior_move_5_pct'], '%')} in 5 sessions, {rng(E['prior_move_20_pct'], '%')} in 20 sessions ({rng(E['prior_move_20_nd'], ' normal days')}), {rng(E['prior_move_20_vs_avg'], ' points')} above the average liquid stock; "
      f"up {f(K['prior_move_big_pct'])}% or more in 20 sessions: {sh(E['up_20pct_in_20'])}.")
    a(f"- newly liquid (under {f(K['seasoned_at'])} evenings in the liquid list): {rng(E['newly_liquid'], '%')}; not in the liquid list at all: {sh(E['not_in_liquid_list'])}.")
    rn = E["result_newly_vs_seasoned"]
    a(f"- result per 1 rupee risked, newly liquid {rng(rn['newly'])} against seasoned {rng(rn['seasoned'])}; closed and still-running calls together "
      f"({f(rn['rows_marked']['newly'])} and {f(rn['rows_marked']['seasoned'])} of them marked at the latest close).")
    a("")
    a("**By save-time evidence** (the same measures, never pooled in a headline):")
    for g in F["by_provenance"]:
        a(f"- {'save time shown by git' if g['group'].startswith('git') else 'save time on the file stamp only'} ({f(g['calls'])} calls): fill above the entry {rng(g['gap_nd'], ' normal days')}; move before the call above the average stock "
          f"{rng(g['prior_move_20_vs_avg'], ' points')}.")
    a("")
    a(f"**(d) Fill.** The first bar that reached the stop or the +1R target reached both in {rng(FI['both_in_bar'], '%')}; scored stop first, since daily bars cannot order them. "
      f"Opened through the stop: {sh(FI['gap_through_stop_at_open'])}.")
    a("")
    a(f"**(e) Follow-through** (within {f(K['follow_through_sessions'])} sessions of the fill, as far as the store reaches):")
    a(f"- best gain {rng(FT['best_gain_nd'], ' normal days')}; worst loss {rng(FT['worst_loss_nd'], ' normal days')}.")
    a(f"- never worked (stop before +1 normal day): {rng(FT['never_worked'], '%')}; {f(FT['undecided'])} calls have reached neither yet.")
    a("")
    a(f"**(f) Exit.** On the {f(X['n'])} calls whose stated horizon has passed (horizons {', '.join(str(h['horizon']) for h in X['by_horizon'])} sessions only):")
    a(f"- stated exit {rng(X['stated_pct'], '%')}; hold to the horizon {rng(X['hold_pct'], '%')}.")
    a(f"- hold minus stated: {rng(X['hold_minus_stated'], ' points')}. "
      + (f"A wide trail ({f(K['wide_trail_normal_days'])} normal days under the highest close) never fired inside these horizons, so it equals holding." if X["trail_differs_from_hold"] == 0
         else f"The wide trail differs from holding on {f(X['trail_differs_from_hold'])} calls."))
    a("")
    a("## 3. The owner's known leaks")
    a("")
    le = L["late_entries"]["evidence"]
    a(f"- **Late entries: {L['late_entries']['link']}.** Calls came after {f(le['prior_move_20_pct']['mean'])}% in 20 sessions, "
      f"{rng(le['prior_move_20_vs_avg'], ' points')} more than the average liquid stock that evening; fills sat {f(le['gap_nd']['mean'])} normal days above the stated entry; "
      f"{f(le['newly_liquid']['mean'])}% were newly liquid.")
    lx = L["late_exits"]["evidence"]
    a(f"- **Late exits: not shown.** On {f(lx['n'])} matured short-horizon calls the stated exit gave up {f(lx['hold_minus_stated']['mean'])} points against simply holding, and the range crosses zero: "
      f"not shown either way; the longer horizons have not closed.")
    lm = L["micro_size"]["evidence"]
    a(f"- **Micro-size: not testable on the frozen calls.** {sh(lm['s1_size_zero'])} were attention-only with size 0. Of the Muhurat plans, {f(lm['s2_size_none'])} carry no size; "
      f"the {f(lm['s2_with_risk'])} sized ones risk a median {f(lm['s2_risk_pct_of_capital_median'])}% of the stated capital, by design (2% x 0.125).")
    lo = L["over_trading"]["evidence"]
    a(f"- **Over-trading: not testable as trades; the call volume is high.** " + ", ".join(f"{f(v)} for {k}" for k, v in lo["calls_per_session"].items())
      + f", and {f(lo['s2_calls_one_evening'])} plans on {f(lo['s2_stocks'])} stocks in one evening. No record shows which were taken.")
    a("")
    a("## 4. What cannot be judged yet")
    a("")
    a(f"- Exits on the {', '.join(str(h) for h in X['horizons_not_matured'])}-session horizons: none has passed. The Muhurat plans' exit is text and untested, so only stop-or-expiry is scored.")
    a("- Sizing, taken trades, real fills: not recorded.")
    a("- Save times: the 8 Nov plans rest on the git commit and GitHub's push log, not a freeze stamp; the 2 and 5 Nov lane calls on their own stamps only.")
    a("- Paper ledgers (begun 12-13 Nov): no closed trade yet.")
    a("")
    a("Repairs worth testing are registered, not run, in `design/TR_PATCH_PLAN_PREREG_2026-11-16.md`.")
    OUT.write_text("\n".join(w) + "\n", encoding="utf-8")
    words = len([t for t in " ".join(w).split() if any(ch.isalnum() for ch in t)])
    print(f"wrote {OUT.relative_to(SAT)} ({words} words)")


if __name__ == "__main__":
    main()
