# 95_tradingview_web — scripts copied out of TradingView

Drop folder. Anything in here is collected by
`chartforge/tools/build_pine_catalog.mjs` like every other theme directory: save
the Pine source as a `.txt` file, re-run the build, and the repair + verification
pipeline handles the rest. No code changes are needed to add a script to the
desk.

## Why this folder exists

Scripts referenced by URL cannot be fetched from here. TradingView serves its
script pages to anonymous clients, but the source field is empty —
`"script":{"id":4624571,"content":"",…}` — and the `pine-facade` endpoints
return 404 without a logged-in session. Every page still reports
`OPEN-SOURCE SCRIPT`, so the source IS visible in a browser; it just is not in
the HTML that a script can read.

So: copy the source out of the browser into this folder.

## How to add one

1. Open the script page in TradingView and switch to the **Source code** tab
   (open-source scripts only).
2. **Copy source** — the whole `//@version=…` text, not the description.
3. Save it here as `<Script Name>.txt`. One script per file.
4. From `chartforge/`:

   ```bash
   node tools/build_pine_catalog.mjs   # collect → repair → run each → manifest
   node tools/pine_check.mjs --all     # coverage of what shipped
   ```

The build prints what it could not run and why, one line per script:

```
  verified: 30/34 run in the engine (4 withheld)
    withheld stockbee_mericourt-pead-screener: request.earnings is not a function
```

Anything that does not run is withheld from the indicator picker rather than
offered and then failing on selection. The desk footer shows the ratio
(`pine 30/34`) and hovering it lists each withheld script with its reason.

The picker shows the title from the script's own `indicator("…")` /
`strategy("…")` declaration, so the file name only decides the asset slug and the
fallback label. Copies that arrive mangled — non-breaking spaces, block
comments, a prose preamble, HTML entities from a rendered paste — are repaired
automatically and counted per file in the manifest.

## Pending: 28 requested — all 28 now fetched (2026-10-03)

**The source IS fetchable, and that was the wrong conclusion for a while.** The
empty `"content":""` on the page is the script *description* field, not the code.
The code is at

```
https://pine-facade.tradingview.com/pine-facade/get/<script_id_part>/<version_maj>?no_4xx=true
```

where both parts are in the page HTML (`"script_id_part":"PUB;<hash>"`,
`"version_maj":1`). It answers `"scriptAccess":"open_no_auth"` with the whole
text in a `"source"` field, anonymously, no session. The `translate/<id>` and
`script/<id>` paths that were probed instead do not exist and 404 — which is
what produced the wrong "cannot be fetched" note this section used to carry.

`chartforge/tools/fetch_tv_sources.mjs` does it for every row here:

```bash
node tools/fetch_tv_sources.mjs          # only what is not on disk
node tools/fetch_tv_sources.mjs --force  # refetch and overwrite
node tools/build_pine_catalog.mjs         # then collect -> repair -> run -> manifest
```

Both scripts this table once listed as invite-only turned out to be served like
any other. Nothing in this queue is unobtainable.

The last two batches (13 URLs, then 14) added **zero** rows: every ID was already
here. Re-sending a URL does nothing; `grep <id> README.md` first.
`chartforge/tools/tv_pending.mjs` projects this table into
`apps/desk/public/pine/pending-tv.json`, which is what the desk's Pine panel
lists, so a queued script is visible in the tool even before the engine runs it.

| File name to save as | Status | Watch for | Source |
|---|---|---|---|
| `TASC 2025-03 Removing Moving Average Lag.txt` | open source | v6, no cross-symbol calls; runs | https://in.tradingview.com/script/jnKJZlUb-TASC-2025-03-A-New-Solution-Removing-Moving-Average-Lag/ |
| `Wyckoff theUltimator5.txt` | open source | 173KB, one `request.security` with the symbol from an input; runs | https://in.tradingview.com/script/tJzKloJn-Wyckoff-theUltimator5/ |
| `DTC Intra Intraday Momentum and Context for Day Traders.txt` | open source | **intraday** — meaningless on our daily bars | https://in.tradingview.com/script/Zsjo9cbW-DTC-Intra-Intraday-Momentum-and-Context-for-Day-Traders/ |
| `Minervini Ultimate VCP.txt` | open source | price + volume dashboard, should be fine | https://in.tradingview.com/script/YqIDj8rq-Minervini-Ultimate-VCP/ |
| `Minervini Template Powerplay detector.txt` | open source | v6, no cross-symbol calls; runs | https://in.tradingview.com/script/bqjZejF7-Minervini-Template-Powerplay-detector/ |
| `ORB Visualizer NSE.txt` | open source | **withheld**: `session="Asia/Kolkata"` — the engine rejects IANA zone names. Also needs intraday bars | https://in.tradingview.com/script/vUHHSles-ORB-Visualizer-NSE/ |
| `Dumb Money Concepts theUltimator5.txt` | open source | v6, no cross-symbol calls; runs | https://in.tradingview.com/script/8qgtThms-Dumb-Money-Concepts-theUltimator5/ |
| `Cup Handle Finder theUltimator5.txt` | open source | daily pattern scan, should be fine | https://in.tradingview.com/script/URaWH1Lh-Cup-Handle-Finder-theUltimator5/ |
| `Zeiierman Trend Pressure.txt` | open source | pure OHLC oscillator, no fundamentals | https://in.tradingview.com/script/SEdUWOIJ-Zeiierman-Trend-Pressure-Zeiierman/ |
| `RedK MMTStop.txt` | open source | trailing stop, daily | https://in.tradingview.com/script/ZxCXrnij-RedK-Multi-Modal-TrailingStop-RedK-MMTStop/ |
| `RedK C&B Scout.txt` | open source | chop regime + breakout, may want a lower TF | https://in.tradingview.com/script/jnWK8gZg-RedK-Chop-Breakout-Scout-C-B-Scout/ |
| `Machine Learning Neural Network Engine.txt` | open source | 6-5-1 online net, explicitly Daily; heavy like Deep ML | https://in.tradingview.com/script/7sKZIrbB-Machine-Learning-Neural-Network-Engine/ |
| `Smart Trader Episode 06 Isotropic Trend Lines.txt` | open source | was queued as invite-only; the facade serves it anyway (117KB) | https://in.tradingview.com/script/ZSgx4eSy-Smart-Trader-Episode-06-Isotropic-Trend-Lines/ |
| `Smart Money Concept Modern View.txt` | open source | uses `import TradingView/ta/10` — v6 library import, expect the engine to reject it | https://in.tradingview.com/script/6hFAkoNU-Smart-Money-Concept-Modern-View/ |
| `Swing Structure Forecast BOSWaves.txt` | open source | swing/BOS labelling, daily | https://in.tradingview.com/script/Ft4zyO1F-Swing-Structure-Forecast-BOSWaves/ |
| `Machine Learning Pivot Points KNN.txt` | open source | KNN, heavy; may need `matrix.*` | https://in.tradingview.com/script/PwVoxMSo-Machine-Learning-Pivot-Points-KNN-SS/ |
| `Sugar Baby Scanner.txt` | open source | same-ticker only — no `request.security` at all; runs | https://in.tradingview.com/script/t8K4zxXy-Sugar-Baby-Scanner-Position-Size-US-NSE/ |
| `Stockbee Anticipation Setup.txt` | open source | price + volume only, no earnings — good odds | https://in.tradingview.com/script/CbsQhoDn-Stockbee-Anticipation-Setup/ |
| `Dynamic Relative Strength.txt` | open source | **withheld**: `//@version=4`, engine takes v5+ | https://in.tradingview.com/script/viOkGyHw-Dynamic-Relative-Strength/ |
| `Minervini Trend Template Screener.txt` | open source | **screener** — same cross-symbol `request.security` caveat | https://www.tradingview.com/script/3Dp2SnUT-Minervini-Trend-Template-Pine-Screener-Safe/ |
| `Horizontal Ray from Specified Date.txt` | open source | drawing/line tool, price-only | https://in.tradingview.com/script/orqI6kAw-Horizontal-Ray-from-Specified-Date/ |
| `Coil and Fire.txt` | open source | benchmarks against `NSE:NIFTYMIDSML400` — aliased in the provider | https://in.tradingview.com/script/MoRiEBJZ-Coil-Fire-Ashish/ |
| `BreakStar.txt` | open source | pure OHLCV: Donchian close breakout + Morning/Evening Star — best odds in this batch | https://in.tradingview.com/script/jYl8q6JJ-BreakStar-Ashish/ |
| `SQZ SCAN EMA Ride Scanner.txt` | open source | scanner + relative strength → needs a benchmark symbol | https://in.tradingview.com/script/t8YVrqvj-SQZ-SCAN-EMA-Ride-Scanner-Ashish/ |
| `EMA Ride Scanner V2.txt` | open source | same script family as the row above (published a day apart) | https://in.tradingview.com/script/mqIrbv3y-EMA-Ride-Scanner-V2-a-Toggle-Ashish/ |
| `Momentum Leader Scanner.txt` | open source | "relative strength vs. benchmark" → needs a benchmark symbol | https://in.tradingview.com/script/OnK7L1PJ-Momentum-Leader-Scanner-Ashish/ |
| `Key Indicators Dashboard KID.txt` | open source | multi-metric dashboard, "relative performance" → may need a benchmark | https://www.tradingview.com/script/NokKeoSq-Key-Indicators-Dashboard-KID/ |
| `Swing Data ADR RVol PVol Float Avg Vol.txt` | open source | data table (ADR%, RVol, PVol, float, avg $ vol) — price/volume only | https://in.tradingview.com/script/uloAa2EI-Swing-Data-ADR-RVol-PVol-Float-Avg-Vol/ |
| `Time Range ORB Detector 34ematrader.txt` | open source | runs. Default clock is New York; set the window, and use a minute chart, or the boxes stay empty | https://www.tradingview.com/script/G5VXZFMa-Time-Range-ORB-Detector-34ematrader/ |
| `Trinity Real Move Detector Dashboard.txt` | open source | runs. Defaults are NVDA AAPL MSFT BTC ETH SOL; a symbol other than the chart comes back empty | https://www.tradingview.com/script/pGoZVTJc-Trinity-Real-Move-Detector-Dashboard/ |
| `Trinity ATR Real Move Detector.txt` | open source | runs. Same-symbol daily ATR table | https://www.tradingview.com/script/G5xAWHuw-Trinity-ATR-Real-Move-Detector/ |
| `Trinity ATR Levels.txt` | open source | runs. Daily levels draw. The 10-minute request is empty here; 60 is the 1h feed | https://www.tradingview.com/script/eVg35p7Z-Trinity-ATR-Levels/ |
| `Auto Trend theUltimator5.txt` | open source | runs. Drew trend lines on the daily desk check | https://in.tradingview.com/script/KTcb15E3-Auto-Trend-theUltimator5/ |
| `Pattern Detector theUltimator5.txt` | open source | runs. Draws only when a harmonic, wedge, or head-and-shoulders matches | https://in.tradingview.com/script/Oj3tmxkB-Pattern-Detector-theUltimator5/ |
| `Pattern Radar.txt` | open source | runs. Drew broadening and wedge marks on the daily desk check | https://in.tradingview.com/script/oJoz7E7N-Pattern-Radar/ |
| `Pattern Atlas Geometric AxeAlgo.txt` | open source | withheld: `library()` with `export`. The engine cannot place a library on a chart | https://in.tradingview.com/script/w7TbGKul-Pattern-Atlas-Geometric-AxeAlgo/ |
| `Pattern Scanner AI AlgoCode.txt` | open source | runs. Drew labels, lines, and boxes on the daily desk check | https://in.tradingview.com/script/KlK7GpYE-Pattern-Scanner-AI-AlgoCode/ |
| `Breakout Pattern Setup WillyAlgoTrader.txt` | open source | runs. Tables on the daily desk check | https://in.tradingview.com/script/MaFckffw-Breakout-Pattern-Setup-WillyAlgoTrader/ |
| `Setup Lifecycle Tracker AGPro Series.txt` | open source | runs. Drew the lifecycle marks on the daily desk check | https://in.tradingview.com/script/qE6465pl-Setup-Lifecycle-Tracker-AGPro-Series/ |
| `Setup Quality Scorecard AGPro Series.txt` | open source | runs. Its 4-hour request is empty here; the daily scorecard still draws | https://in.tradingview.com/script/VLxfdJfT-Setup-Quality-Scorecard-AGPro-Series/ |
| `Setup Scanner GBB.txt` | open source | runs. Drew labels, lines, and boxes on the daily desk check | https://in.tradingview.com/script/XWuYNmhD-Setup-Scanner-GBB/ |

Two were once listed as invite-only and could not be copied at all. Both were
wrong; the fetch is now the authority. The 2026-10-04 batch added the 13 rows
above (ORB, Trinity, Ultimator pattern tools, and the setup scanners). They
stay separate studies. None of them is folded into the NSE base map.

## What will bite you, and when

- **A green run is not a filled chart.** 1m, 5m, 15m, and 1h come from Fyers.
  Daily and higher stay on bhavcopy. A 10-minute or 4-hour `request.security`
  still returns no bars. An opening-range script can run and still draw nothing
  on a daily chart, or on NSE while its clock is New York.
- **A second ticker returns no bars.** `request.security` on a symbol other
  than the one on screen comes back empty, so the chart's own feed is not
  marked failed. Same-ticker weekly and monthly calls are filled.
- **The index is here now — but not under the name Pine asks for.** `tools/build_index_db.py`
  pulled 232 NSE indices (3,524 of 3,960 sessions, 2012-02-21 onward) into
  `chartforge/data/daily/index-*.parquet`, and `index-universe.json` is what
  makes the provider resolve them. A script asking for `request.security("NSE:NIFTY", …)`
  still gets nothing, because the bare name "Nifty" is not an index row; the
  tickers are mangled — spaces and punctuation stripped and upper-cased. The
  ones you want are `NSE:CNXNIFTY` (the index TradingView calls NIFTY 50),
  `NSE:NIFTY50` (2,621 sessions) and `NSE:NIFTYMIDSMALLCAP400` (2,527 sessions,
  now the default benchmark on the desk's own NSE studies). `NSE:NIFTYBEES` also
  works if you would rather benchmark against the ETF. Roughly a third of the
  queue above computes relative strength against a benchmark, so this one edit is
  what makes those scripts say anything.
- **The engine gaps already found still apply**: `request.earnings`,
  `request.financial`, Pine v6 `import`, Pine v4. The build reports each one and
  withholds the script.
- **Heavy scripts freeze the tab.** Pine runs in-process; "Deep Machine
  Learning" blocks for ~20–30s. The two ML scripts here are in the same class.
- **A benchmark symbol does resolve.** Measured, not assumed: `request.security`
  against a second ticker works through the bridge, and the desk's own NSE
  studies default to `NSE:NIFTYMIDSMALLCAP400`. So a queued scanner that asks
  for a benchmark gets bars IF the ticker is in the archive or the index
  universe. Pine strips the `NSE:` prefix itself — but a direct HTTP call to
  the bridge's `/v1/bars?symbol=NSE:CNXNIFTY` returns **zero bars with no
  error**, so verify index coverage with a bare ticker
  (`?symbol=CNXNIFTY`), never a prefixed one.