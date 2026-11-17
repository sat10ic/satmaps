# Local checklist: what only your machine can do (16 Nov 2026)

One list, top to bottom: every "ASK LOCAL" item from `SatMaps/TASKS.md` and section 4 of `design/BUILD_GRAPH_RECONCILE_2026-11-15.md`. Commands are PowerShell. "Repo" means your clone of this cloud branch: once, `git clone -b ccr-4138f02b-agagxt https://github.com/sat10ic/satmaps.git C:\Users\satta\Downloads\satmaps-cloud`; then `git pull` in it before each session. "Monorepo" means `C:\Users\satta\Downloads\koreanguy`. Nothing here puts a token, password or `.env` into git; you do every login yourself.

## 1. Run the nightly for the latest session and send its files up

```
cd C:\Users\satta\Downloads\koreanguy
python SatMaps\web\tools\refresh_all.py            # add --asof 2026-11-13 for a set day
cd C:\Users\satta\Downloads\satmaps-cloud
git pull
robocopy C:\Users\satta\Downloads\koreanguy\SatMaps\web\public\data SatMaps\web\public\data /E
robocopy C:\Users\satta\Downloads\koreanguy\SatMaps\design\data\feeds SatMaps\design\data\feeds /E /XD _cache /XF announcements_archive.jsonl
git add SatMaps/web/public/data SatMaps/design/data/feeds
git commit -m "local nightly payloads + feeds <date>"
git push origin ccr-4138f02b-agagxt
```
Before the push: `git status` must not list `.env`, any token file, or `positions.json` if it holds broker data; no file over 50 MB.
- **Unblocks:** every card that still says "8 Nov": market mood and breadth, movers, groups on MAP and TODAY, tonight's plans, presence (who is buying), decisions, teachers, IPO and EP tables, the paper ledgers. The feeds (deals, insider trades, shareholding) let the who-is-buying paper lanes get new events. Build-graph nodes: RB_OPS (the run log), and the session counts for PRESENCE_WEIGHT_FIT, DISCOVERY_REASONER and FUNNEL_GRADED start moving.
- **It worked when:** `SatMaps\web\public\data\freshness.json` says `"status": "OK"` with the new date in `expected`; the date pill at the top of each screen shows that date; the run log has no FAILED or STALE step.

## 2. Copy your standing rules (`.claude/memory`) into the repo

`CLAUDE.md` points every agent at `.claude/memory/` and `.claude/skills/`, but neither is in this repository (`ls -a` at the repo root shows no `.claude`), so cloud agents have worked from one-line summaries only.
```
robocopy C:\Users\satta\Downloads\koreanguy\.claude\memory C:\Users\satta\Downloads\satmaps-cloud\.claude\memory /E
robocopy C:\Users\satta\Downloads\koreanguy\.claude\skills C:\Users\satta\Downloads\satmaps-cloud\.claude\skills /E
cd C:\Users\satta\Downloads\satmaps-cloud
Select-String -Path .claude\* -Pattern "token|password|secret|api_key" -List
git add .claude/memory .claude/skills; git commit -m "standing rules for cloud agents"; git push origin ccr-4138f02b-agagxt
```
If your memory files live in Claude Code's own folder instead (`C:\Users\satta\.claude\projects\<project>\memory`), copy from there. The `Select-String` line must print nothing; if it prints a file, open it and remove the secret first.
- **Unblocks:** cloud agents read every standing rule in full. No screen changes directly.
- **It worked when:** the repo on GitHub shows `.claude/memory/MEMORY.md`.

## 3. Install the volatility package

`pip install arch` in the Python the nightly uses (`C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe -m pip install arch`).
- **Unblocks:** the volatility-squeeze reading (GARCH: a model of how jumpy a stock has been lately) in `stock_axes.json` when it is rebuilt on your machine. Node: GARCH_VOL_AXIS.
- **It worked when:** `python -c "import arch; print(arch.__version__)"` prints a version.

## 4. Put the official NSE ETF list where the tools look

Save NSE's current ETF list as `C:\Users\satta\Downloads\koreanguy\NSE_ETF_list.csv` (with a `SYMBOL` column).
- **Unblocks:** funds are removed from the stock universe by name instead of by the guessing screen (243 symbols now). It is also an input of step 11.
- **It worked when:** the file has 50 or more rows and a `SYMBOL` header.

## 5. Export the MidSmall 400 index series (for Mswing)

Add the NIFTYMIDSML400 daily closes to `SatMaps\design\data\feeds\index_history.jsonl` (the nightly's index feed), then repeat the robocopy and push of step 1.
- **Unblocks:** Mswing (the pace score) can use the script's own market series instead of the equal-weight stand-in (correlation 0.76 with NIFTY 500). Shows on the Mswing chip on COMMAND, SETUPS and watch cards.
- **It worked when:** `Select-String -Path SatMaps\design\data\feeds\index_history.jsonl -Pattern NIFTYMIDSML400 | Select-Object -Last 1` shows the latest session.

## 6. Reactor source check

From the monorepo root:
```
mkdir SatMaps\design\notes -Force
python -c "import inspect, unidesk.momentum.features.activity as a; print(inspect.getsource(a))" | Out-File -Encoding utf8 SatMaps\design\notes\activity_py_2026-11-16.txt
```
Copy that file into the repo's `SatMaps\design\notes\` and push.
- **Unblocks:** the cloud can check the recovered Reactor formula (the activity-surge score) line by line against the original; the surge chips on TODAY and COMMAND then rest on the confirmed formula.
- **It worked when:** the text file starts with Python source, not an error. (`Out-File -Encoding utf8` keeps it a plain text file; a bare `>` in Windows PowerShell writes UTF-16, which git shows as binary.)

## 7. Results documents (quarterly results PDFs)

In the repo's `SatMaps` folder (the fetcher was written in the cloud; the monorepo has it only once you merge this branch): `python web\tools\fetch_results_docs.py pilot C:\Users\satta\results_docs` (60 filings, paced), check a few, then `python web\tools\fetch_results_docs.py all C:\Users\satta\results_docs` (7,892 filings; slow on purpose and can be stopped and resumed). The folder stays outside git.
- **Unblocks:** sales, operating-profit and profit growth for each results filing, so the results sign can separate good results from bad. Node: RESULTS_GROWTH_DOCS; then the results line on EP and the stock card.
- **It worked when:** the folder fills with PDFs and the script ends without refusals.

## 8. Fix share counts after splits and bonuses

`web\tools\weights.py` `shares()` uses an 18 Sep market-cap file and ignores later splits and bonuses, so market cap and the radar's size weights are wrong for 10 names (CONCORDBIO 14,067 Cr on 27 Oct against 6,262 on 8 Nov). Export a fresh Tradetm market-cap file to the path `MCAP_CSV` names, set `MCAP_DATE` in `weights.py` to its date, and rerun step 1.
- **Unblocks:** correct market cap and "float velocity" (how fast the free float trades) on the stock card and RADAR.
- **It worked when:** CONCORDBIO's market cap in `features.json` is about 6,000 Cr, not 14,000.

## 9. Two readings that wait for a small code change

The stop-trust band (are stops holding?) and the up-base / down-base label are computed in the cloud (`stock_axes.json`), but the nightly's `market_state.json` (`stop_trust`) and `structure.json` (base label) do not carry them yet. Nothing to run until that change is merged; then step 1 fills them.
- **Unblocks:** MARKET's stop line from the nightly (node STOP_TRUST_BAND) and the base label on the stock card's weekly pane (CARD_UP_DOWN_BASE_LABEL).
- **It worked when:** `market_state.json` `stop_trust.band_active` is not empty.

## 10. Broker login (Dhan) for minute bars

First, in the monorepo's `SatMaps` folder, `python -m pytest tools\test_dhan_token.py` (pytest tests: plain `python` runs none of them; a 26 Oct test of the `.env` write failed; do not log in until they all pass). Then double-click `SatMaps\Dhan Token Status.cmd`; if it is not OK, `SatMaps\Dhan Login.cmd` and log in yourself. The token stays in `.env`, never in git.
- **Unblocks:** minute-bar backfill (EGE_W9: strong-start and busted-move rules), and the fill-day bars that step 11 needs.
- **It worked when:** `Dhan Token Status.cmd` reports OK.

## 11. The long-history re-run (2010 onward)

In the repo's `SatMaps` folder:
```
python tools\research\run_local_2010.py --store <bhav folder from 2010> --fund-list C:\Users\satta\Downloads\koreanguy\NSE_ETF_list.csv --board-meetings <board_meetings.jsonl> --deals <deals_all.jsonl> --insider <insider_all.jsonl> --shareholding <shareholding_all.jsonl> --intraday <folder of SYMBOL_YYYY-MM-DD.csv fill-day bars> --out <empty folder>
```
It checks every input first and stops, naming each missing one, before running anything. Corrected prices throughout. It runs studies 1 to 3, the follow-up tests, ride the wave, stock × group strength, the tool's own signals, and the first-entry check (how much of each headline came from stocks new to the liquid list, and the headline without them). Results go only under `--out`.
- **Unblocks:** node LOCAL_2010_RERUN: LAB studies judged on many market phases, not one 23-month window.
- **It worked when:** it ends with `done: results in <out>\data` and `<out>\FIRST_ENTRY_CHECK_STUDIES_1_2_2010.md` exists.

## 12. Close the frozen lane calls (lane ledger resolver)

The lane resolver books each frozen lane call once its whole 10-session window exists; it runs inside the nightly (step 1, `lane_ledger_step` in `refresh_all.py`) and has not run since 8 Nov (`web\public\data\lane_ledgers.json` is as of 2026-11-08). If you skip the nightly, run it alone from the monorepo root (it reads the local wide price store, `SatMaps\web\tools\.bhav_wide`, which the cloud does not have):
```
cd C:\Users\satta\Downloads\koreanguy
python SatMaps\web\tools\lane_ledger.py --asof 2026-11-13
cd C:\Users\satta\Downloads\satmaps-cloud
robocopy C:\Users\satta\Downloads\koreanguy\SatMaps\design\data\lane_ledgers SatMaps\design\data\lane_ledgers /E
copy C:\Users\satta\Downloads\koreanguy\SatMaps\web\public\data\lane_ledgers.json SatMaps\web\public\data\
git add SatMaps/design/data/lane_ledgers SatMaps/web/public/data/lane_ledgers.json; git commit -m "lane ledger resolutions <date>"; git push origin ccr-4138f02b-agagxt
```
It appends rows (resolutions, and any frozen decisions file on your machine not yet in the ledger); it never rewrites an existing row.
- **Closes:** on the 13 Nov store, the 33 calls for 2 Nov with a plan (their 10 sessions are complete). The 1,236 calls for 5 Nov close once the store holds their 10th session (about 18 Nov) and the 1,335 for 9 Nov at about 23 Nov; until then the cloud Track Record marks them at the latest close (`design/TRACK_RECORD_AUDIT_2026-11-16.md`).
- **It worked when:** `lane_ledgers.json` has the new `asof` and `n_filled` above 0; the cloud's `python web/tools/build_track_record.py` then reports the same closed count under the lane's own rule.

## 13. Results feed for the results paper lane (RESULTS_GAP6)

The forward results lane (`web/tools/paper_ledger_results.py`, registration `design/PAPER_PORTFOLIOS_PREREG_2026-11-16.md`) reads `SatMaps\design\data\feeds\ep_earnings_merged.jsonl`, which ends 7 Nov 2026 in the repo. Step 1's nightly and robocopy of `design\data\feeds` carry it; make sure that file is in the push. Do it before the December-quarter season: about 10% of filings arrive by 22-23 Jan 2027.
- **Unblocks:** RESULTS_GAP6 and its comparison lane (both empty until then; the cloud evening run fills them once the feed is in the branch).
- **It worked when:** after the cloud run, `web/public/data/paper_ledger_results.json` `_meta.feed.last_filing_date` shows the new date.
