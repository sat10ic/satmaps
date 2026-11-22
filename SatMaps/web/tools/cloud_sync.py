#!/usr/bin/env python3
"""Evening update for the cloud copy (12 Nov 2026): NSE's public daily file only.
  1. download any missing sec_bhavdata_full_DDMMYYYY.csv into BHAV (paced; a holiday returns the prior session's file, the store
     keys files by the date inside them, so duplicates are harmless)
  2. build_stalk_live.py    fresh stalk list on the latest session, saved under design/data/stalk_lists/
  3. sync_bhav_followup.py  candles for desk names, and where the payload session's lists closed since
  4. paper_ledger.py        forward paper ledger for the three frozen candidates (no real orders)
  5. build_tier_corrections.py  design/data/tier_corrections.json: dated tier corrections on top of the audited study files, read by key from the audited
     check's JSON (16 Nov 2026: MOTION_20 EDGE -> LEAD); before the board, the engine, the findings and the report, which apply it
  6. build_asym_board.py    tonight's names in R terms from rows of design/data/asym_map.json that passed its written rule, after the dated tier corrections
  7. paper_ledger_asym.py   forward paper ledger of the three asymmetry leader lanes (frozen 13 Nov 2026; no real orders)
  8. paper_ledger_who.py    forward paper ledger of the two who-is-buying lanes (PI, PS_FII; frozen 14 Nov 2026; no real orders; new events only after the local feed refresh)
  9. paper_ledger_wave.py   forward paper ledger of the six ride-the-wave management lanes (frozen 14 Nov 2026; no real orders; daily files only)
  9b. paper_portfolio_leaders.py, paper_portfolio_dip.py  four Rs 1,50,000 paper accounts from the 16 Nov 2026 close (three leader accounts of edge hunt A,
     leaders-on-a-dip of edge hunt C): equity against holding every stock, every order, tonight's plan (no real orders)
  9b2. paper_portfolio_core.py  four more Rs 1,50,000 paper accounts from the 17 Nov 2026 close (edge hunt D / D2: core-hold exit, wide stop floor, dip and gap
     entries) on the corrected price loader panel_ca.py (no real orders)
  9b3. paper_portfolio_momentum.py  ninth paper account, MOMENTUM_15 (edge hunt F's primary with the lock rule): the strongest 15 liquid stocks, changed at each
     month-end from the first one after the 17 Nov 2026 close; between month-ends it writes a preview of what a month-end tonight would do (no real orders)
  (after the second build_poly_read.py) build_step_bars.py  daily candles (open, high, low, close, volume; split-adjusted) for tonight's shortlist stocks: step_bars.json
  (last, so a missing library cannot stop the evening's other outputs; nothing downstream reads its file) paper_combo_lane.py  COMBO_FORWARD_LANE: the frozen O2 model's 20 against the slow-strength 20, paper entries followed 60 sessions (no real orders; needs scikit-learn and joblib)
  (late in the chain) build_patterns_tonight.py  the seven daily patterns of patterns_core.py (accumulation, liquidity building, trend forming, surges) looked for on
     the latest evening, each beside the grade it earned on 2011-2026 prices (design/data/daily_patterns.json); a noticing layer, no orders
  9b4. paper_portfolio_momentum_soft.py  two softer versions of MOMENTUM_15 from its own daily results (edge hunt H): half size after a 20% fall, and a steady
     70% with 30% in cash as the control; loads no prices
  9c. paper_ledger_results.py  forward paper lane for out-of-hours results gaps (edge hunt B); empty until the results feed is refreshed on the local machine
 10. paper_read_cohorts.py  read only: each forward lane's registered read beside its seasoned-cohort read (design/PAPER_READ_COHORTS_PREREG_2026-11-16.md); writes no ledger
 11. build_track_record.py  track_record.json + design/data/track_record_audit.json: the saved calls (frozen lane calls, Muhurat plans) scored to the latest session, read only (no ledger written); after the paper ledgers, whose summaries it reconciles
 12. build_explosion_watch.py  tonight's names per explosion stack (S1-S8, learned top 20) with the study's buy-stop and record
 13. build_combo_pool.py    tonight's counts per combined-factor pool, with each pool's tier from design/data/combo_factors.json
 14. build_stock_axes.py    stock_axes.json: descriptive per-stock axes (RS velocity, stop trust, GARCH, weekly base, DVWAP120, L0-L7, sizing) + market transitions; before poly_read, whose ext slots read it
 15. build_tool_signals_daily.py  tool_signals_daily.json: descriptive MBI-EM, Mswing and Reactor fields for the latest session (study design/TOOL_SIGNALS_2026-11-16.md, EXPLORATORY)
 16. build_poly_read.py     the polymorphic read: every universe stock's state, playbook, audited evidence (tier corrections applied) and plan levels
 16b. build_stock_axes.py + build_poly_read.py again (16 Nov 2026): stock_axes takes its per-stock sizing from tonight's poly_read and poly_read reads
     stock_axes, so one pass leaves sizing null on every row on a new session; the second stock_axes pass changes only `sizing`, the second
     poly_read pass only its recorded stock_axes md5 (checked on the 16 Nov run)
 17. build_findings.py      the study findings the clean screens print (web/public/data/findings.json), re-read from the study files and tonight's lists
 18. build_outcome_shapes.py --no-audit-loader  outcome_shapes.json: the spread and day-by-day path of past trades per kind of setup (study 1's
     fixed window, descriptive); the evening run skips the second (audited-loader) pass, so _meta.reproduction's audited_loader columns are null that night
 19. build_group_history.py  group_history.json: 26 weekly snapshots of every sector / industry / sub-industry / theme (returns, ranks, rotation
     quarter) and the latest members' moves and turnover (descriptive)
 20. build_cloud_daily.py   cloud_market / cloud_movers / cloud_groups / cloud_buyers / cloud_listings / data_dates from the daily file alone; after poly_read (playbook copied when its session matches) and findings (data_dates reads it)
 21. cloud_build_fresh.py   member_history, rs_quality, features, kalman, footprint/, cluster_radar + alerts rebuilt from the daily files by the unedited builders (derived ETF list and share counts) into the git-ignored web/public/data_fresh/; web/public/data is not touched
  (--replay also re-runs stalk_hindcast.py; about 40 s)
The nightly's own lists (watch list, plans, market state) are NOT rebuilt here: they need the local machine.
Usage: BHAV=<folder> python web/tools/cloud_sync.py [--days 30] [--replay]
"""
import datetime as dt, os, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__)); BHAV = os.environ.get("BHAV")
URL = "https://nsearchives.nseindia.com/products/content/{}"

def fetch(days):
    os.makedirs(BHAV, exist_ok=True); today = dt.date.today(); got = 0
    for k in range(days, -1, -1):
        d = today - dt.timedelta(days=k); n = f"sec_bhavdata_full_{d:%d%m%Y}.csv"; p = os.path.join(BHAV, n)
        if os.path.exists(p) and os.path.getsize(p) > 50000: continue
        r = subprocess.run(["curl", "-sS", "-m", "40", "-o", p, "-w", "%{http_code}", "-A", "Mozilla/5.0 (X11; Linux x86_64)", "-H", "Referer: https://www.nseindia.com/", URL.format(n)], capture_output=True, text=True)
        if r.stdout.strip() == "200" and os.path.getsize(p) > 50000: got += 1
        elif os.path.exists(p): os.remove(p)
        time.sleep(0.6)
    print("new files:", got)

def main():
    if not BHAV: raise SystemExit("set BHAV to the folder that holds the bhavcopy files")
    days = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 10
    fetch(days)
    steps = (["stalk_hindcast.py"] if "--replay" in sys.argv else []) + ["build_stalk_live.py", "sync_bhav_followup.py", "paper_ledger.py", "build_tier_corrections.py", "build_asym_board.py", "paper_ledger_asym.py", "paper_ledger_who.py", "paper_ledger_wave.py", "paper_portfolio_leaders.py", "paper_portfolio_dip.py", "paper_portfolio_core.py", "paper_portfolio_momentum.py", "paper_portfolio_momentum_soft.py", "paper_ledger_results.py", "paper_read_cohorts.py", "build_track_record.py", "build_explosion_watch.py", "build_combo_pool.py", "build_stock_axes.py", "build_tool_signals_daily.py", "build_poly_read.py", "build_stock_axes.py", "build_poly_read.py", "build_step_bars.py", "build_findings.py", ("build_outcome_shapes.py", "--no-audit-loader"), "build_group_history.py", "build_patterns_tonight.py", "build_cloud_daily.py", ("cloud_build_fresh.py", "--out-dir", os.path.join(H, "..", "public", "data_fresh")), "paper_combo_lane.py"]
    for s in steps:
        s, *args = (s,) if isinstance(s, str) else s
        r = subprocess.run([sys.executable, "-W", "ignore", os.path.join(H, s), *args], capture_output=True, text=True)
        print(f"== {s}: rc {r.returncode}"); print("\n".join((r.stdout or r.stderr).strip().splitlines()[:3 if r.returncode == 0 else 12]))
        if r.returncode: raise SystemExit(1)

if __name__ == "__main__":
    main()
