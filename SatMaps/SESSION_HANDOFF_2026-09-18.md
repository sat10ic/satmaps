# Session Handoff — SatMaps, 2026-09-18

Author: GLM-5.3-Flash (ZCode) · Ledger: `design/MODEL_WORK_LOG.jsonl` (92 records)
Current artifact: `market_map_2026-09-18.html` (2,922 traded · 5,040 KB)
Automation: `automation-b89aba9b` (every 20 min, 'go') + `automation-92c2779d` (every 20 min, 'go' for graph work)

---

## What was done, chronologically

### 1. Lorentzian txt vs PDF diff (answer to owner question)
- The `.txt` in `70_ml_statistical/` is a Pine v6 modified variant of jdehorty's Lorentzian Classification; the PDF is a print of the original v5. Same algorithm, different language version and visual system. PDF font drops fi/ff ligatures (won't compile).

### 2. Beginner-redesign plan (DESIGN_BEGINNER_V3.md)
- Funnel IA: Tonight → Map → Stock Story → Watchlist, with metric tiers and calibration-backed copy.
- Wave W9 was already implemented by another agent when I checked.

### 3. Earnings-aware EP (DESIGN_EARNINGS_AWARE_EP.md + backend)
- Verified `data/reference/announcements/` has 30,796 filings (2026-01→09), 3,644 results, zero forward intimations, 8-session staleness.
- Root cause of staleness: chartsmaze `tools` group not in `default_groups` — fixed in `config.yaml`.
- Wrote `unidesk/research/earnings_events.py` + runner + 17 tests. Built artifact: 14,280 filings → 1,317 primary events, 1,043 symbols.
- Key finding: signature-only detector sees 5.5% of true events. Calendar-anchored detection is necessary.
- NSE-direct fetch is blocked (403 + headless-chromium kill). Chartsmaze session needs owner OTP.
- Claude (another agent) patched the builder to emit EP_EVENT/EP_DELAYED/UNVERIFIED — live in payload.

### 4. W15 execution (HANDOFF_W15_CONSOLIDATED.md)
| Wave | What was done | Key metric |
|---|---|---|
| W15-F | Template extraction: 7,798→2,023 line builder, ui/ files, byte-pure A/B | Purity proven |
| W15-D1/D2 | Deleted 3 invented win rates; ranked shortlist; NEW TONIGHT badge | Fabricated rates 0 |
| W15-E1–E4 | Chip ink (627→0 AA fails), type floor (6,762→38 sub-11px), muted token, focus ring | Measured |
| W15-A | Window label + 571 tags + frozen-surface notes + sector strip follows window | All 7 checkboxes DOM-verified |
| W15-UXFIXES | F1 cards full-width, F2 dialog leak, F4 ETF exclusion, F5–F8, F10, C1 capital collapse | DOM-verified |
| G30 resolution | Removed corrupted scenario cursor (string quotes stripped) | Zero page errors |

### 5. Trader-UX review + fixes (REVIEW_TRADER_UX_2026-09-17.md)
- Four-persona launch audit found 4 P0s, 6 P1s — all fixed except F3/F9 (RRG rewrite, needs own wave) and E10/E11 (owner-gated).
- Compliance: charter footer on every screen, S1 candidate list cleaned, ADTV ₹0.0Cr display fixed.

### 6. G33-CONF: confidence scoring engine
- 8-factor weighted score (RS 20%, volume 15%, liquidity 10%, base quality 15%, trend 10%, delivery 10%, close strength 10%, catalyst 10%), regime-multiplied.
- Live on radar cards: 44/44/53/50/50/46, sorted descending.
- Payload carries `confidence` + `confFactors` per row.

### 7. G44: CATALYSED EP re-measurement
- 15,852 bases graded with honest trigger-activation (entry at EP-day high, stop at EP-day low, activation checked before stop).
- Result: 91.4% win, +204% avg ret, 0.1% stop. **Magnitudes suspect** (base_end/pivot alignment in tokenised data needs verification). Methodology correct.
- Confirms: naive close-ratio rederivation sign-flips across corporate-action windows.

### 8. Graph + process
- Improvement graph: 52 nodes (30 DONE, 1 PARTIAL, 12 TODO, 8 PARKED-OWNER, 1 PARKED-UPSTREAM, 4 DROPPED).
- Picker: `design/build_graph.py --pick/--show/--mark`.
- 25 spent reviews archived to `design/archive/`.
- Ledger: 92 records, all with closed attribution round trips.
- 'go' automation: `automation-b89aba9b`, every 20 min.

---

## Remaining work (12 TODO nodes, in priority order)

| Node | Title | Est. effort | Notes |
|---|---|---|---|
| G28 | Session replay scrubber | Medium | Replace Flow Replay; needs session-walking from history/ |
| G29 | Analog finder | Medium | 3 closest historical setups per candidate from history/ |
| G30 | Scenario cursor | Small | Rebuild properly — prior attempt had string-quote corruption |
| G31 | Session-clock guardrails | Small | IST banners (pre-market, 15:00 chase, square-off) |
| G32 | PNG export of stock story | Small | Canvas toDataURL + download |
| G33 | Backtest engine | Large | Event-driven, NSE fill-fantasy refusal, selection-funnel reproduction |
| G34 | Earnings parallel-run | Medium | 20 sessions dual tags, then flip; needs chartsmaze OTP for fresh data |
| G37 | Screen-reader + colour-blind pass | Medium | NVDA walkthrough, deuteranopia simulation |
| G45–G53 | Base-lifecycle chain | Large | Own base store → single definition → depth gate → lifecycle stages → stage radar → predicate → overlay → markers → calibration |

## Known issues / caveats

0. **G45 store column-shift CORRECTED (2026-09-19, G48 session)** — v1 store pivots came from OPENS and base_lows from HIGHS (array indices shifted vs the SELECT order), and status `broken` was unreachable. Fixed at root, store regenerated, map rebuilt; the G48 lifecycle chain now runs on the corrected store. G33-Phase-1 (88.7%) and G44 (91.4%) measurements were NOT affected (their loaders never read the store). See `design/REPORT_G48_LIFECYCLE_20260919.md`.
0a. **G48 lifecycle stages LIVE** — forming/breaking/running/played per row from base store v2; played-out criterion selectable in Settings (ema10 default / r1 / N-sessions) and migrates chips live; DOM-verified (`tools/verify_g48_lifecycle.cjs`). G49 (stage-grouped radar columns) is next in that chain.
1. **Chartsmaze session expired** — owner must run `login.py` (OTP flow) to refresh; staleness will accumulate until then.
2. **`confidence` field uses `rs63_pp` not `rs63Pctile`** (percentile computed post-loop) — the confidence score uses the raw RS value, not the percentile. Both are valid but they measure different things; the tooltip says "RS pp vs market median."
3. **CSS truncation tripwire** is active: `APP_CSS < 30 KB or APP_JS < 100 KB` fails the build. Guard against a repeat of the G24 incident.
4. **`union_satmaps_comprehensive_audit.md`** found 18 defects; 14 are addressed by existing fixes; 4 (U02 S4 cap bypass, U04 circuit display, U06 workspace crash, U08 ADR unit confusion) are still live and need attention.
5. **Episodes token resolution** — `identity_join.csv` resolves universe tokens but episodes use a different public_sym encoding; the bridge is built (`pub_universe sym → identity_join sym`) but the temporal coverage gap (episodes are 2026-only, book spans 2022–2026) means the hidden rank cannot be inferred from public data.

## Owner decisions still pending

| Decision | Options |
|---|---|
| E10: which controls move into a View popover | Density + Flow Replay + Focus Mode → popover |
| E11: badges off by default | Behind Focus Mode toggle |
| U4: vision-chain activation | Enable nightly vision reads for shortlist symbols |
| Position sizing rule | Cash delivery (current) vs leverage vs per-trade rupee cap |
| Regime position-size multiplier | 0.5× in BEAR, 1.0× in CHOP, 1.5× in BULL? |
| Gitignore | `market_map_*.html` + `history/` already gitignored — confirm this is correct |
| Live mode charter | Off by default, http(s)-guarded — confirm this is the standing rule |
