# Track record audit, 16 Nov 2026

**Only 33 of the 2604 frozen lane calls have closed under their own lane's rule by 2026-11-13; the 1056 Muhurat-evening plans have no machine exit. Three call days, a small early sample: not a verdict on the tool's calls.**

| Scoring | Closed | Not filled | Still running, marked at the latest close | Void | Waiting |
|---|---|---|---|---|---|
| The lane's own rule (2604 frozen lane calls) | 33 | 507 | 2061 | 3 | - |
| The uniform rule (all 3660 calls) | 667 | 511 | 2320 | 4 | 158 |

Save times: git shows 2391 were saved before their session: 1335 frozen lane calls and 1056 Muhurat plans, all for 9 Nov. 1269 (33 for 2 Nov, 1236 for 5 Nov) rest on their files' own freeze stamps only: the repository's history starts on 8 Nov, after those sessions traded.

Prices: NSE daily files to 2026-11-13 (476 sessions). Built by `web/tools/build_track_record.py` and `web/tools/build_track_record_report.py`. Saved calls, not a backtest.

## 1. What each file claims against what is there

| File | Claims | Counted | Why they differ |
|---|---|---|---|
| lane_ledgers.json (as of 2026-11-08) | 2687 frozen, 2604 open, 83 resolved, 0 filled | 2687 entries; 83 have no entry/stop; by 2026-11-13: 33 closed with a full window, 507 not filled, 2061 open, 3 void (table above) | "resolved" counts the 83 rows that never had a plan; the resolver has not run since 2026-11-08; 401 calls already hit a stop or trail but stay open until the 10-session window ends |
| lane ledger repeats | 2687 calls | 1625 stock-sessions; 653 stocks in 2 or more lanes (up to 7) | one stock in several lanes is one bet counted several times |
| resolve_trade on a short window | - | 1660 calls | X5 ends at the last bar it is given: any caller without lane_ledger's guard scores these before they can close |
| decisions 2026-11-08.jsonl | 1056 armed | 1056 with a plan, 690 stocks; 489 also frozen for 9 Nov, 487 with a different entry | two plans for one session; all 1056 marked not stale on a special-session close |
| snipe_ledger_summary.json | 3709 counted, 56 pending, 0 voided | 3709 scored, 48 pending, 8 void (fresh rows) | pending includes the void rows; 7603 rows from 2025-10-01 have no write time and a replay mode: not saved calls |
| paper_ledger.json | 52 signals, 30 open, 0 closed | 16 forward rows, 36 replayed gap rows | gap rows were written after their outcome |
| call_scores.jsonl | 7 days, 1568 triggered | 5 distinct days | repeated days; day totals only; the scored pages are not in this copy |
| track_record_full.json | 2188 entries | 2188 | agree; but these are shortlists with no stop or fill, not calls |

Not counted as saved calls: the snipe ledger (no write time), the 8 Nov conviction list (committed after two of its sessions had traded), the 3 Nov decision rows (no freeze record), the legacy shortlists and the Sept-Oct call scores (day totals only).

## 2. Where the record is weak

Uniform rule: the entry as the call states it, 0.40% cost per trade, the stop first when one day reaches both stop and target, a gap through the stop sold at the open, the lane's exit, the stated horizon; a call still running is marked at the latest close. Brackets: 90% range from resampling whole stocks; n calls, stocks; under 30 calls, too few to judge. There are only 3 call days, so calls on one day share the market's move: every range understates the uncertainty, and nothing here is a verdict on the tool's calls.

**(a) Data.**
- Muhurat-session data: 1056 calls (28.85%); against the average stock -0.14 points [-0.44 to 0.15; n 1056, 690 stocks].
- regular data: 1269 calls (34.67%); against the average stock -0.37 points [-0.75 to 0.02; n 1266, 758 stocks].
- stale data (Muhurat session unseen): 1335 calls (36.48%); against the average stock -0.19 points [-0.50 to 0.12; n 1333, 790 stocks].
- 69.74% (931 of 1335) of the frozen 9 Nov calls had already reached their entry on the Muhurat session, before their own session.
- 33.77% (1236 of 3660) of calls count the one-hour Muhurat session as a full bar.

**(b) Selection.** Pick bought at the call's open and held 5 sessions (or to the latest), against the average liquid stock bought the same way:
- against the average stock: -0.24 points [-0.48 to 0.02; n 3655, 1059 stocks]; against stocks of the same normal-day band: -0.18 points [-0.42 to 0.08; n 3655, 1059 stocks].
- picks that beat the average stock: 43.31% [40.72 to 45.97; n 3655, 1059 stocks].
- S1 2026-11-02: 33 calls, picks 2.90% against 3.96% for the average stock.
- S1 2026-11-05: 1233 calls, picks 0.24% against 0.59% for the average stock.
- S1 2026-11-09: 1333 calls, picks 0.76% against 0.94% for the average stock.
- S2 2026-11-09: 1056 calls, picks 0.80% against 0.94% for the average stock.

**(c) Entry.**
- realistic fill above the stated entry: 0.56 normal days [0.51 to 0.61; n 2990, 983 stocks], or 2.30% [2.11 to 2.50; n 2990, 983 stocks].
- filled after a gap of half a normal day or more: 33.95% (1015 of 2990); one normal day or more: 20.40% (610 of 2990).
- never filled: buy-stop on the call's session only 21.74% (506 of 2327); buy-stop working to expiry 0.57% (5 of 870); buy limit working to expiry 0.00% (0 of 28, too few to judge).
- move before the call: 5.33% [4.97 to 5.71; n 3658, 1059 stocks] in 5 sessions, 4.10% [3.34 to 4.76; n 3660, 1059 stocks] in 20 sessions (1.09 normal days [0.92 to 1.24; n 3660, 1059 stocks]), 5.07 points [4.32 to 5.74; n 3660, 1059 stocks] above the average liquid stock; up 20% or more in 20 sessions: 8.63% (316 of 3660).
- newly liquid (under 20 evenings in the liquid list): 11.28% [9.42 to 13.16; n 3660, 1059 stocks]; not in the liquid list at all: 27.02% (989 of 3660).
- result per 1 rupee risked, newly liquid -0.11 [-0.22 to 0.01; n 289, 111 stocks] against seasoned 0.08 [0.04 to 0.12; n 2689, 870 stocks]; closed and still-running calls together (211 and 2109 of them marked at the latest close).

**By save-time evidence** (the same measures, never pooled in a headline):
- save time shown by git (2391 calls): fill above the entry 0.57 normal days [0.51 to 0.64; n 1878, 851 stocks]; move before the call above the average stock 5.33 points [4.63 to 6.05; n 2391, 992 stocks].
- save time on the file stamp only (1269 calls): fill above the entry 0.53 normal days [0.48 to 0.58; n 1112, 693 stocks]; move before the call above the average stock 4.58 points [3.75 to 5.42; n 1269, 760 stocks].

**(d) Fill.** The first bar that reached the stop or the +1R target reached both in 1.95% [0.98 to 3.01; n 616, 365 stocks]; scored stop first, since daily bars cannot order them. Opened through the stop: 0.30% (9 of 2990).

**(e) Follow-through** (within 10 sessions of the fill, as far as the store reaches):
- best gain 1.23 normal days [1.16 to 1.29; n 2978, 981 stocks]; worst loss 0.84 normal days [0.80 to 0.87; n 2978, 981 stocks].
- never worked (stop before +1 normal day): 18.06% [15.64 to 20.64; n 1672, 671 stocks]; 1306 calls have reached neither yet.

**(f) Exit.** On the 188 calls whose stated horizon has passed (horizons 3, 5 sessions only):
- stated exit 0.09% [-0.51 to 0.71; n 188, 137 stocks]; hold to the horizon 0.25% [-0.43 to 0.97; n 188, 137 stocks].
- hold minus stated: 0.16 points [-0.02 to 0.36; n 188, 137 stocks]. A wide trail (3 normal days under the highest close) never fired inside these horizons, so it equals holding.

## 3. The owner's known leaks

- **Late entries: supported for the tool's calls, not the owner's trades (none recorded).** Calls came after 4.10% in 20 sessions, 5.07 points [4.32 to 5.74; n 3660, 1059 stocks] more than the average liquid stock that evening; fills sat 0.56 normal days above the stated entry; 11.28% were newly liquid.
- **Late exits: not shown.** On 188 matured short-horizon calls the stated exit gave up 0.16 points against simply holding, and the range crosses zero: not shown either way; the longer horizons have not closed.
- **Micro-size: not testable on the frozen calls.** 100.00% (2687 of 2687) were attention-only with size 0. Of the Muhurat plans, 1009 carry no size; the 47 sized ones risk a median 0.24% of the stated capital, by design (2% x 0.125).
- **Over-trading: not testable as trades; the call volume is high.** 57 for 2026-11-02, 1295 for 2026-11-05, 1335 for 2026-11-09, and 1056 plans on 690 stocks in one evening. No record shows which were taken.

## 4. What cannot be judged yet

- Exits on the 8, 10, 15, 20-session horizons: none has passed. The Muhurat plans' exit is text and untested, so only stop-or-expiry is scored.
- Sizing, taken trades, real fills: not recorded.
- Save times: the 8 Nov plans rest on the git commit and GitHub's push log, not a freeze stamp; the 2 and 5 Nov lane calls on their own stamps only.
- Paper ledgers (begun 12-13 Nov): no closed trade yet.

Repairs worth testing are registered, not run, in `design/TR_PATCH_PLAN_PREREG_2026-11-16.md`.
