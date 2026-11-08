# Handoff to Grok: SatMaps Live, an in-market companion app for OnePlus Pad 2

Paste everything below the line into Grok.

---

## 1. What you are building and why

Build **SatMaps Live**, an Android app for a OnePlus Pad 2 (12.1", 3000×2120, landscape, docked on a desk). It runs all session, 09:00–15:35 IST, on the owner's Dhan API data. It is the **in-market companion** to SatMaps, the owner's personal NSE swing and intraday edge engine, which runs end-of-day on his PC.

**The running app never contacts the PC.** No LAN service, no shared token, no socket to the machine that builds SatMaps. Plans are a file already stored on the tablet. If that file is old, the app still opens and marks the plans stale. Research stays on the PC. The session does not.

**No login wall (owner, 2026-11-01).** This is a personal tool. The desk is the first screen. The owner is not asked to sign in before seeing plans. A Dhan token already stored on the tablet is used for prices. Without one, the desk still opens and prices stay blank.

Attribution-ID: attr-satmaps-live-nopc-dhan-20261101-001

**The division of labour is the most important design rule. Keep it exact.**

| | SatMaps (PC, end of day, 18:00–21:30 IST) | SatMaps Live (tablet, market hours) |
|---|---|---|
| Job | Research desk: scans ~1,600 liquid NSE stocks, detects institutional footprint, classifies the market regime, builds the next session's plans | Execution desk: watches the plans live, fires triggers, manages open positions, shows the market's intraday state |
| Authors risk? | **Yes.** Every entry, stop, target, size and lane is decided here the night before | **No new risk.** It only (a) triggers plans SatMaps froze the night before, (b) manages exits on open positions, (c) shows analytics. An intraday-only idea is shown as "Watch", never as a buy signal |
| Data | NSE bhavcopy, delivery, filings, flows | Dhan live feed + intraday candles, plus the SatMaps bundle |

Reason: the owner's rule is "live-first, but live never authors risk". Morning execution must be zero-hesitation if/then from a plan approved the night before. Intraday noise must not create impulse trades.

Do not add disclaimers about strategies being untested. Show each plan's `maturity` field as a small, quiet badge, exactly as SatMaps does, and nothing more.

## 2. Is it sensible? (keep this review short in your answer)

Yes, as long as the tablet is a monitoring and trigger desk for pre-built plans and not a second research engine. The four operating constraints, decided 2026-11-01:

- **No login wall.** The desk opens first. A Dhan token already in the Keystore is renewed while it is still valid. A missing token does not hide the plans. The app never uses the PC's token.
- **The session runs with the PC off.** Foreground service 08:55–15:35 IST on trading days, keep-screen-on, one-time unrestricted battery. OxygenOS autostart is an owner toggle the app cannot set. See §4.1.
- **The feed reconnects on its own** and the header shows live / delayed / down. A quote that is not live cannot change a signal. See §4.
- **75-minute bars are resampled from Dhan 5-minute bars**, anchored at 09:15. Staircase, lunch anomaly, and session volume factor are Watch lights in M5. They are not buy or sell signals, and they are not part of M2. F&O names show "auction close" from 15:15. See §4.2.

## 3. Data sync with SatMaps (the contract; keep it in sync)

SatMaps writes JSON files nightly to `SatMaps/web/public/data/` on the PC. The owner copies the files onto the tablet. The app reads that local copy through **one adapter layer** (`data/satmaps/…`) so field changes stay in one place.

**Transport.** The app reads a bundle that is already on the device. The owner imports it (Files, share sheet, or a cloud file the tablet's own sync client has already downloaded). The app never fetches it from the PC. After import, the copy in app storage is the one the session uses, including with Wi-Fi off except for Dhan.

Cache the last good bundle. If the bundle is older than the last trading session, show a calm amber "Plans are from <date>". Never present stale plans as tonight's. A missing bundle does not block Dhan login, positions from the broker, or charts.

**The SatMaps bundle exists now** (built nightly by `web/tools/companion.py`): `web/public/data/companion/companion_latest.json` and `companion_<session>.json`, schema `satmaps-companion-1`, about 1 MB. The 2026-10-30 build held 112 plans (55 from the decision record + 57 frozen lane rows). The owner imports it as described above. Code against this shape; the existing files below are for reference only:
```
{ "schema": "satmaps-companion-1", "session": "2026-10-30", "generated": "...",
  "router": { "state": "EXPANDING|CHOPPY", "regime": "STRIKE|FLUSH|RECOVERY|NORMAL",
              "daysSinceFlush": 4, "breadthPct": 23, "sizeMultiplier": 0.5, "brake": {...} },
  "profile": { "name": "ULTRA_HIGH", "riskPct": 2.0, "heatPct": 12.0, "maxPositions": 8,
               "experiment": {"heatPct": 4.0, "riskMult": 0.25}, "lossLocks": {...} },
  "plans": [ decision rows with lifecycle ARMED/TRIGGERED: subject, lane, variant, trigger, invalidation,
             exit_policy, horizon, expiry, sizing, maturity, evidence[], countercase[] ],
  "positions": [...], "presence": [...], "groups": {...}, "ep": {...}, "ipo": {...},
  "glossary": {code: {face, hover}}, "fnoAuction": [symbols], "holidays": [...] }
```

**Existing files and their key fields today** (all in `web/public/data/`):
- **`decisions.json`:** the decision record, one row per stock × lane. Fields:
  - `subject, lane, variant, strategy_version, lifecycle_state` (DISCOVERED / FORMING / ARMED / TRIGGERED / INVALIDATED / EXPIRED)`, maturity`;
  - `interesting / actionable / suitable {value, reasons[]}`;
  - `evidence[] {ref, kind: disclosed|inferred, text}`, `countercase[]`;
  - `trigger, invalidation, exit_policy, horizon, expiry`;
  - sizing, labelled PILOT when not proven;
  - top-level `run_status` (OK / STALE / BUILD_DEGRADED), `regime`, `profile`.

  Example row: IGIL, EARNINGS_REACTION / dEP, ARMED, "entry 420.65, stop 372.04".
- **Frozen lane decisions:** `design/data/decisions/decisions_<next_session>.json`, written once and never changed. These are the plans for that session.
- **`setups.json`:**
  - `regime {state, daysSinceFlush, breadthPct, label…}`;
  - `snipes {status, sizeMultiplier, brake, candidates…}`;
  - `cards` (setup cards with trigger/stop);
  - `flowCohort[] {s, ind, theme, adr20Pct, rmvTrue, tightState, primeCoil, rvol20, rsPct, distToPivotPct, pocketPivotToday, vduQuiet}`;
  - `since.all`, `setupTypeEdge`.
- **`presence.json`:** unusual buying tonight.
  - `rows[] {s, tier (IGNITED/PRESENT/BUILDING), score, rank, dimensions, dim_scores, sequenceTags, microTells, chips, footprintClass, retPct, adrPct, catalystKey, meetingDate, liqTier, mdvtCr, entry}`;
  - `regime`, `hindcast`.
- **`structure.json`:** per-stock pattern detectors that fired (flag, pennant, VCP / 3-weeks-tight, CHoCH, order block, FVG, EMA50 break-retest, BO100 confirmations, micro-tells), plus `flowCounts`.
- **`today_slice.json`:**
  - `rows[] {s, px, ind, sector, ret, rs63Pctile, adtvCr, rvol20, distHi, stage, above50, above200, reactor…}`;
  - `groups.industry/theme[]` with `up20` (share of members up in each of the last 20 sessions).
- **`member_history.json`:** `dates[20]`, `members {SYM: {d1, r5}}`, for the group-constellation replay.
- **`cluster_radar.json`:** group lenses, emergent clusters, history, RRG.
- **`ep.json`:** earnings-gap jumpers (`recent`, `study`, `counts`).
- **`ipo.json`:** recent IPOs (`items`, `cohort`, `history`, `rsBench`).
- **`positions_copilot.json`:** open positions with Hold/Trim/Exit states, alerts, `limits`, `guardrails`, `summary`.
- **`freshness.json`:** what is stale.

**Journal stays on the tablet.** The app appends `companion_journal_<session>.jsonl` in app storage. Each line is one of: signal fired, the owner's manual fill (symbol, qty, avg price, time), exits, notes. The owner can export that file. The app does not push it anywhere, and the session is complete without that copy. When the owner drops the exported file into SatMaps' `web/public/data/companion/` folder, SatMaps imports it that night into his holdings. Use this exact line format (the bundle also carries this field dictionary):
```
{"type": "signal_fired" | "fill" | "exit" | "note", "symbol": "IGIL", "qty": 7, "price": 421.0,
 "time": "2026-11-02T09:31:05+05:30" (or "HH:MM[:SS]"), "row_id": "<plan row_id or null>",
 "side": "BUY" | "SELL" (optional; fill = BUY, exit = SELL), "text": "<note only>"}
```
How SatMaps imports it:
- it validates each line (EQ symbol, positive whole qty, price within the day's range);
- re-importing is idempotent;
- rejected lines go to a rejects file with reasons;
- signal_fired and note lines never change positions.

## 4. Live data: Dhan API, logged in on the tablet

The app talks to Dhan itself. It does not read `.env`, `Dhan Login.cmd`, or `tools/dhan_token.py`.

- **Token.** There is no sign-in screen. If the Keystore already holds an access token and client id, the app uses them. It never stores a PIN or a TOTP secret, and it never logs a token.
- **Renew.** While the saved token is still valid, the app calls Dhan `GET /v2/RenewToken` with headers `access-token` and `dhanClientId`, and replaces the Keystore entry. If renew fails, the desk stays up. Prices go blank when the token is dead. Plans stay visible.
- **Feed.** Official DhanHQ v2 market-feed WebSocket for LTP / quote on the plan names, position names, and the index tiles (about 50–150 instruments). REST intraday candles for history. The app keeps those bars in Room.
- **Feed status in the header**, from the age of the last good tick. Defaults, stored in the app settings file so they can change: live under 5 seconds, delayed from 5 to 30 seconds, down after that or when the socket is closed. A quote that is not live cannot change a signal. The last price stays on screen, greyed, and the previous signal stays latched.
- **Reconnect.** Backoff 1s, 2s, 4s, 8s, then 30s, reset after one good tick. The header shows down for the whole gap.
- **Orders:** v1 is signals only. Optional v1.1: place a Dhan order or GTT after a one-tap confirm showing symbol / qty / price / stop. Never auto-trade.

## 4.1 Session clock, with the PC off

The holiday list ships inside the APK, copied from `web/tools/nse_holidays.json`. The 2026 dates in that file are the NSE holiday-master list. For a year that file marks unverified (2027 today), weekdays are treated as trading days and the header says the holiday list is inexact. Weekends never arm the session.

- 08:55 IST on a trading day: AlarmManager starts a foreground service (persistent notification) and opens the desk. The service runs until 15:35 IST.
- Quotes and triggers run 09:15–15:30 IST. Before 09:15 the desk shows the imported plans and the login state, and it does not fire.
- From 15:15 IST, names in the bundle's `fnoAuction` list (else the shipped `fno_symbols` snapshot) show "auction close". Their bars from 15:15 onward are not continuous-session bars.
- The desk activity sets keep-screen-on for as long as the service is running. Leave the tablet plugged in.
- First launch asks for unrestricted battery, then opens the system app-info screen so the owner can allow OxygenOS autostart. The app cannot flip that OEM switch itself. A "Test wake" button schedules an alarm one minute out. `BOOT_COMPLETED` only reschedules the next 08:55 alarm. If OxygenOS drops that boot alarm, the session still starts when the owner opens the app. That boot path is unverified until the test wake succeeds on this Pad.

## 4.2 Bars and watch lights

Dhan has no 75-minute interval. The app requests 5-minute candles and resamples them into five session bars anchored at 09:15 IST: 09:15, 10:30, 11:45, 13:00, 14:15.

Staircase, lunch anomaly (12:15–13:45), and the 30-minute session volume factor are Watch lights on plan names and presence names. They never produce a buy or a sell. They are not part of M2. They ship with M5.

## 5. Engine logic the app must run live (mirror SatMaps; do not invent new rules)

1. **Router (from the nightly bundle):** EXPANDING vs CHOPPY/DEFENSIVE.
   - Intraday, show the Nifty 500 vs its 21-EMA and 200-SMA, breadth (advancers/decliners), and India VIX live.
   - The router state does not change intraday; it only shows warnings.
2. **Trigger engine,** for each ARMED plan:
   - live distance to trigger in ₹ and in ADR;
   - **trigger fired** when the plan's entry rule is met (buy-stop crossed, limit traded through by 1 tick, etc., per `variant` and `exit_policy`);
   - pre-checks:
     - first-15-minute volume run-rate ≥ 150% of its 15-minute average;
     - gap-hold vs gap-fill;
     - price vs VWAP;
     - EQ series only, and not circuit-locked;
     - **no new entries after 12:00 IST** that are not on the plan list;
     - heat and position caps from `profile`.
3. **Position manager:** live R multiple, distance to stop, MAE/MFE.
   - **A stop breach is always EXIT** (hard rule).
   - Regime-dependent breakeven: in CHOPPY, move to breakeven after a +1R / +5% trim. In EXPANDING, hold the original stop until +2.5–3R.
   - Extension trims: ≥ 2× ADR above the 21-EMA, or 20% above the 5-EMA.
   - Two consecutive 15-minute closes below the entry-candle low on dead volume → early-exit warning.
   - Time stop per `horizon`.
   - Daily −R lock, and size halving after 3 consecutive losses.
4. **Intraday footprint (Watch lights only, M5, never a signal):**
   - 30-minute session volume factor per period, VF_k = V_k / 7-day average of the same period, from the app's own 5-minute bars;
   - "Staircase" (rising consecutive VF) and "Lunch anomaly" (VF ≥ 1.5 in 12:15–13:45 while holding above VWAP) on plan and presence names;
   - opening range 5 / 15 / 30 min;
   - 75-minute bars resampled as in §4.2;
   - late-session lift (cash-only names; for F&O after 3 Aug 2026, label "auction close").
5. **Alerts:** sound plus a large on-screen banner for trigger fired, stop hit, trim level, staircase / lunch anomaly on a plan name, and token or feed problems. Nothing else, so it stays quiet.

## 6. Screens (landscape, one-glance; we will brainstorm each as we go)

**Visual identity: a real trading terminal, NOT an "AI-sloppy" app.** Do not use the generic AI look:
- no soft gradient cards, glassmorphism or purple-blue gradients;
- no rounded-everything, no emoji icons, no stock illustrations;
- no oversized empty hero sections, no "dashboard template" sameness.

Design it as a professional **trading-terminal aesthetic built for a 12" landscape tablet on a desk**:
- dense but disciplined grids, crisp hairline rules, tabular monospace numerals;
- a high-contrast dark theme suited to all-day viewing;
- information hierarchy by weight and size, not by colour noise;
- status lights and tickers that update in place without layout jumps.

It does **not** need to copy SatMaps' brutalist newsprint look. If you can pull off a **brutalist-terminal hybrid** (stark ink-on-dark grids, heavy rules, raw mono type, zero decoration), that's welcome.

To level up the craft, study open-source GitHub repos (professional trading-terminal UIs, charting libraries, design systems, anti-"AI-slop" frontend design guides) and adopt their patterns. Cite which repos you learned from.

Keep these meanings consistent with SatMaps so both tools read the same way:
- **one accent colour is reserved for a buy-ready / trigger-fired state only**;
- red/green only for signed numbers and exit words;
- plain words on the face, jargon behind a tap.

Readable from about 1 m. Every chart animates on touch (press = focus + dim the rest; group members cluster; floating detail card; pinch-zoom), never loops.

1. **Pulse (home):**
   - router state in plain words ("Bounce window, day 4");
   - Nifty / Nifty 500 / Midcap / Smallcap live tiles with sparklines;
   - a live breadth river (advancers vs decliners through the day);
   - VIX;
   - the session clock with phases (pre-open, opening drive, lunch, closing auction);
   - feed / token status.
2. **Plans & triggers:** tonight's ARMED plans as large cards. Each card shows:
   - a live price ruler (stop ← entry → target) and distance to trigger;
   - R:R and size (PILOT label when not proven);
   - pre-check lights;
   - a "fired" state in blue.
3. **Positions:** each holding with its live R, a stop ruler, and Hold / Trim / Exit words; portfolio heat gauge; the day's P&L in ₹ and R; buttons to record a fill or an exit (these feed the journal).
4. **Groups live:** the **group constellation** (industries placed by intraday move vs share of members up, members clustering on touch, today's path as a trail) plus a ranked "who is leading now" list. SatMaps built this view; match it.
5. **Unusual now:** tonight's presence names as the **presence wheel** grouped by industry, with intraday volume-factor staircase / lunch-anomaly lights added live.
6. **EP (standalone):** results-day jumpers.
   - Today's earnings gaps with gap %, opening-range break / hold, VWAP hold, volume run-rate.
   - **NSE intraday-results trap:** many Indian companies file results *during* market hours. Read the filing timestamp and treat an intraday reaction as Day 0, not only next-morning gaps.
   - Delayed-EP plans (day 3–8 flags) with live triggers.
   - Follow-through board for the last 60 days (holding / pulled back / gave it all back).
7. **IPO bases (standalone):** recent listings classified into Chhirag's 5 base types:
   - IPO flag / J-curve;
   - shallow-narrow (7–21 days, 10–20% deep);
   - shallow-wide (3–8 weeks, < 25%);
   - deep-wide / market-adjusted VCP (20–35%, needs a right-side dry-up "cheat" pocket);
   - bottom carving (> 40%, no breakout entries).

   Also: listing-day AVWAP, initial-high breakout level, base depth vs duration plot, live distance to pivot, lock-in expiry dates as "stand aside" markers.
8. **Stock chart:** candles 5 / 15 / 75-min / daily, with overlays for trigger, stop, target, VWAP, anchored VWAP, opening range, prior-day high/low, 21/50 EMA, and volume coloured by close position. One tap from any card.
9. **Journal & close:** signals fired vs acted, fills vs plan price (slippage), an end-of-day summary, and a 15:30 "cancel stale orders / GTT check" reminder. The journal is a file on the tablet. The owner can export it. The app does not send it to the PC.

## 7. Technical suggestions (choose and justify)

- Kotlin + Jetpack Compose. Foreground service 08:55–15:35 IST as in §4.1. Holiday list baked into the APK. Room for bars and the journal. OkHttp for the Dhan socket. Charts on Canvas or a fast chart library.
- Keep-screen-on while the service is in front. Doze is handled by the foreground service plus the one-time unrestricted-battery step, not by a promise that OxygenOS will boot the app.
- Feed ages, reconnect caps, and the live-quote latch live in the app settings file. Plan numbers come from the imported bundle.
- An offline demo mode that replays a saved session, so we can build the UI on weekends.

## 8. What I want from you first

1. A short review of the plan (≤ 1 page): risks and fixes.
2. Architecture: modules, data flow, the sync contract, and token handling.
3. A screen list with a low-fidelity layout for Pulse, Plans, Positions, EP and IPO.
4. A build order in milestones:
   - M1: on-device Dhan login, local bundle import, Pulse + Plans with live prices, feed status, stale-plan banner;
   - M2: trigger engine + alerts, using only the plan row's trigger and the hard stop exit. No volume-factor lights;
   - M3: positions from Dhan + the on-device journal;
   - M4: EP + IPO screens;
   - M5: groups constellation + presence wheel, plus staircase / lunch / volume-factor Watch lights;
   - M6: optional order placement.
5. Then start M1.

Keep field names exactly as listed in section 3. When SatMaps ships `companion_<session>.json`, switch the adapters to it without touching the screens.
