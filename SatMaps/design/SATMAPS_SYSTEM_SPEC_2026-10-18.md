# SatMaps — System Specification (purpose, principles, deterministic selection & grading engine)

Attribution-ID: attr-satmaps-system-spec-20261018-001
Signed: **SatCodes (Grok Bot) @ sat10ic, 2026-10-18**
Status: **descriptive spec of the code as it stands on sat10ic on 2026-10-18 (branch `ipo-ep-rebuild`, HEAD `ec27458bf`).** Nothing in this document changes code, thresholds, payload or data. Every rule below is quoted from the source with a `file:line` reference. Where I could not confirm a rule in code it is marked **UNVERIFIED**, with the place I looked.

Repo root: `C:\Users\satta\Downloads\koreanguy\SatMaps` (all paths below are relative to it unless they start with `..\`).

See also: an earlier, larger spec by another agent, `docs/TECHNICAL_SPECIFICATION_2026-10-14.md`, with its algorithm reference, source registry and verification files (`docs/TECHNICAL_SPEC_*_2026-10-14.*`). This document was written separately from the 2026-10-18 code and is **not reconciled** with that one line by line. If the two disagree, the code wins.

> **Read this first: there are two engines, and they are layered.**
> 1. **Legacy single-writer builder**: `build_theme_matrix.py` (11,728 lines). It reads NSE bhavcopy files and writes one self-contained `market_map_<session>.html` with the whole payload embedded. It has its own selection: setup detectors, trade-plan engine, Focus Zone, confidence/Q score and theme states.
> 2. **`web/` pipeline (current Today/Setups screens, React + Vite)**: `web/tools/refresh_all.py` runs the legacy builder first, exports its payload to `web/public/data/today_slice.json`, then layers `build_edge → build_leaders → build_monitor → build_ipo → build_ep → readings → build_setups`. **The current shortlist of "plan cards + watch next" comes from `web/tools/build_setups.py` + `web/tools/focus_rank.py`** (the "one shared selection" contract of 2026-10-11).
>
> Freshness at the time of writing: `web/public/data/freshness.json` says `expected: 2026-10-16`, `status: OK`, run `20261016-122342-f1de99`, generated 2026-10-17 13:08 IST. The newest bhavcopy on disk is `..\data\bhavcopy\sec_bhavdata_full_16102026.csv`.

---

## 1. Purpose & users

**What it is.** SatMaps is an end-of-day map of the Indian cash market (NSE) for one trading session. It shows every traded NSE name, grouped by the Screener industry hierarchy (sector → industry group → industry → sub-industry), coloured by its move or microstructure features. Around that it adds market breadth and regime, sector rotation (RRG), and a tactical setup radar. All of it is computed deterministically from NSE bhavcopy files (README.md:1–9, build_theme_matrix.py:2–13).

**What it is not.** The consolidated spec calls it "a **fast, high-risk Indian-market discovery desk**, not an automatic buy list". It separates three contracts (design/SATMAPS_V1_CONSOLIDATED_SPEC_2026-09-28.md §1):

| Layer | Can appear before edge validation? | Never imply |
|---|---|---|
| Observed move (burst, leader, IPO/EP, theme) | Yes | "Ready", probability, expectancy, buy signal |
| Conditional plan (trigger, stop, size) | Only when its inputs and plan gates pass | That withholding a plan means no worthwhile mover exists |
| Measured edge (net expectancy, CI, promotion) | **No**, while the 2026-09-27 engine audit is open | That gross or provisional backtests establish alpha |

**User.** A single owner and discretionary swing trader (Sattam) who reviews the market after the close (IST evening) and prepares orders for the next session. Copy is plain-language by design ("normal day" = ADR; see `T` explainers at web/tools/build_setups.py:47–67). Default sizing assumes a ₹1,50,000 account at 1% risk per trade (build_setups.py:469).

---

## 2. Design principles (as found in code and docs)

| # | Principle | Where it is enforced / stated |
|---|---|---|
| P1 | **One builder (single writer).** `build_theme_matrix.py` is the only map script. "If one appears, one of them is wrong and the loser is deleted the same day." No second implementation of any metric: import it. | README.md:36–48 |
| P2 | **Self-contained offline artifact.** The HTML embeds data, CSS, JS, fonts and icons, and needs no server at runtime. A stateful `history/` store feeds rank deltas and setup age; `--no-history` opts out. | README.md:41–47; HTML assembly build_theme_matrix.py:10890–11027, 11600–11724 |
| P3 | **Determinism.** Same inputs give the same output. Sorts carry explicit tie-breaks: plan-owner priority order (5662–5676), FZ sort key tuple (8287–8293), `focus_order` symbol-ascending pre-sort (web/tools/focus_rank.py:259). No randomness in selection; bootstrap seeds exist only in the offline edge study (config/gates.json `bootstrap_resamples: 2000`). | cited lines |
| P4 | **Session binding by file content, not filename.** The session date comes from the CSV's `DATE1` column. Filename fallback is refused unless `--lenient-dates` is passed. Same-date collisions are OHLC cross-checked (>0.5% close disagreement), and the official file is preferred. | `content_date` 170–180, `_ohlc_crosscheck` 183–202, `session_files` 205–223 |
| P5 | **No invented data: null, never zero.** A missing input stays `null`. Confidence factors whose input is missing are excluded from both numerator and denominator (5771–5827). A window is valid only if the symbol traded every session in it (G13, 8745–8757). Unknown ranks, arrows and seasonality are omitted, not drawn. | 5771–5827, 8745, 11680–11706; spec §3.2, §13.6 |
| P6 | **Fail loud on degraded builds.** Missing unidesk imports print a warning and set `featuresDegraded`. USIC detectors are vendored so a missing module stops the build (FIX 2026-10-11). Fewer than 2,000 priced rows triggers a `DEGENERATE BUILD (DEC-090)` warning. NaN/Infinity in the payload is scrubbed before embedding. | 107–141, 11372–11396, 11707–11716 |
| P7 | **Evidence tags never own a plan.** `ACCUM_IN_BASE`, `THREE_BAR_RESET` and `REACTOR_SURGE` describe the tape only. | `PLAN_EVIDENCE_ONLY` 5653 |
| P8 | **Plan maths is frozen in visual waves.** E1/E2/E3, trigger, stop, sizing, target and refusal need their own tests and explicit owner approval. Discovery must not silently change risk %, stops, sizing or `Plans tonight`. | Spec §1, §3.3 |
| P9 | **Measured edge is gated.** `config/gates.json` is fail-closed (`fail_closed: true`, `auto_upgrade: false`). Admission rule: `ciLo_val > 0 AND n_val >= 250` on the validation split from 2020-01-01. Per the audit, no edge badge or gate promotion is based on run #9. | config/gates.json `policy`; spec §2, §5 |
| P10 | **Freshness is disclosed, never faked.** Track-record age is checked (`check_track_record_freshness` 5438). The web pipeline stamps every file and refuses stale inputs (`stamps.require_session`, refresh_all.py). On failure it rolls back to a snapshot and writes `FAILED` to `freshness.json`. | refresh_all.py docstring and `main` |
| P11 | **Builder and UI mirror each other and are probed.** The FZ ladder in Python mirrors `ui/js/card.js` (`FZ_RULES` at card.js:2086, `fzStatus` 2535, `fzSelect` 2679). `MIN_RR` mirrors `ui/js/levels.js` `RISK_PROFILES` (levels.js:372–379), asserted by `tools/test_levels.cjs`. | 6300–6336, 5899–5903 |
| P12 | **Visual-only constraints (V1 wave).** Preserve Cards/Flow fields, sorting and algorithm (visual changes only). 11px minimum text size. Owner Checkpoint A on a *preview* artifact before any canonical overwrite. Cold-load verify after JS changes (`node --check` is not evidence). Screenshots are not evidence: read the DOM. No GSAP CDN or §7.4 work without owner OK. Reduced motion respected; never animate prices. | README.md:51–52; spec §3.1, §3.6, §6, §13.4 |
| P13 | **NSE execution realism.** T2T/BE/BZ, 2% band, ASM2+ and GSM names are blocked from plan cards. 5% band, ASM1 and under ₹5 Cr/day are flagged. Locked-circuit days are "not comparable" volume. | build_setups.py:191–196; build_theme_matrix.py 8927–8968, 9026, 8127–8145 |

---

## 3. Architecture & data flow

```mermaid
flowchart TD
  A[NSE archive<br/>archives.nseindia.com/products/content/] -->|tools/fetch_bhavcopy.py| B[(..\data\bhavcopy\<br/>sec_bhavdata_full_DDMMYYYY.csv / cm*bhav)]
  S[NSE ASM/ESM/GSM] -->|tools/fetch_surveillance.py| SV[(design/data/surveillance_asm_esm.json)]
  T1[(Screener taxonomy:<br/>unidesk/eval/gateA, Tradetm screener_industries.json,<br/>owner workbook, NSE_ETF_list.csv, EQUITY_L.csv)] --> L
  E1[(design/data/ep_earnings.jsonl<br/>results filings)] --> L
  I1[(design/data/ipo_in_year_*.csv<br/>manual IPO identity)] --> L
  B --> L[build_theme_matrix.py<br/>LEGACY SINGLE WRITER]
  SV --> L
  H[(history/snapshots, themes, regime.parquet)] <--> L
  L -->|market_map_SESSION.html<br/>embedded DATA payload| M[Legacy desk UI<br/>ui/html/shell.html + ui/js + ui/css]
  L -->|views/staging/today_src_E.html| X[web/tools/export_today_slice.cjs]
  X --> TS[(web/public/data/today_slice.json + candles/)]
  B --> CF[chartforge store<br/>build_bhavcopy_db.py → daily/index parquet]
  CF --> ED[build_edge.py → edge.json<br/>ADR20, ADRMAX, theme ranks, verdicts]
  TS --> ED
  ED --> LD[build_leaders.py → leaders.json<br/>trend template 8 checks, VCP, tight closes]
  CF --> MO[build_monitor.py → monitor.json<br/>ATTACK / SELECTIVE / DEFENSIVE / STAND ASIDE]
  TS --> IP[build_ipo.py → ipo.json]
  TS --> EP[build_ep.py → ep.json]
  LD --> RD[readings.py → readings.json<br/>tailwind, trend quality, coil, Kell]
  MO --> RD
  LD --> SU[build_setups.py + focus_rank.py<br/>SHARED SELECTION → setups.json]
  TS --> SU
  ED --> SU
  MO --> SU
  RD --> SU
  IP --> SU
  EP --> SU
  SU --> W[web/ React app: Today · Map · Market · Setups · EP · IPO]
  SU --> FL[(web/data/focus_log.jsonl)]
```

Orchestration (web/tools/refresh_all.py, docstring and `main`):
1. Expected day `E` = the last NSE trading day ≤ today (today counts only after 18:00 IST). Fetch every missing bhavcopy up to `E`, with optional waits of 15 minutes until `--wait-until`. Exit code 3 means "not published".
2. Surveillance fetch. A failure is logged and does not roll back.
3. Snapshot `web/public/data`. Rebuild the chartforge daily and index store if it doesn't yet hold `E`.
4. `build_today.py base`: runs `build_theme_matrix.py --file <bhav E> --out views/staging/today_src_<E>.html`, then the export. It refuses unless the slice says `E` (build_today.py `base`).
5. `build_edge`, `build_leaders`, `build_monitor`, `build_ipo`, `build_ep`, then `readings`, then `build_setups`. Each step must stamp session `E`.
6. `build_today.py final`, which checks that Today's focus names equal the Setups shortlist. Then `build_rts`, stamps, `freshness.json` and `check_stamps.py`.
7. Track-record rebuild and the advisor run. Failures here keep the screens.

On any failure the snapshot is restored and `freshness.json` gets `status FAILED`.

The legacy-only nightly (`run_nightly.ps1:7–16`) runs: fetch bhavcopy, then surveillance, then IPO identity (manual, run_nightly.ps1:304), then a build with history, then `score_calls`, then `build_track_record`, then a second build to embed the fresh track record, then post-checks.

---

## 4. Data sources & ingestion

| Input | Path / convention | Code |
|---|---|---|
| Daily prices (EOD) | `..\data\bhavcopy\sec_bhavdata_full_DDMMYYYY.csv` (new layout) or `cmDDMONYYYYbhav.csv` (old). Session date comes from the `DATE1` column. | `file_date` 157–164, `content_date` 170–180; `BHAV` 51 |
| Fetcher | `ARCHIVE = "https://archives.nseindia.com/products/content/"`, browser user-agent, 3 retries, 60 s timeout; 404 means `not_published`; SHA-256 logged | tools/fetch_bhavcopy.py:28, 51–92 |
| Series kept | `SERIES_KEEP = {"EQ","BE","BZ"}`; SME `SM/ST` are outside the price universe and reported as unmapped, never fabricated | 56, 66–70, 95 |
| Row filter | `PREV_CLOSE > 0` and `CLOSE_PRICE` not null; columns OPEN/HIGH/LOW/CLOSE/TTL_TRD_QNTY/TURNOVER_LACS/NO_OF_TRADES/DELIV_PER/AVG_PRICE | `load_canonical_data` 2650–2724 |
| History window | 253 sessions main load (`load_canonical_data(needed_sessions=253)`); 340 requested for the rme250 warm-up | 2650, 2727 |
| Daily change | `chg = round(100*(close/prev_close − 1), 2)` | 2699 |
| Taxonomy | `unidesk/eval/gateA/*` (symbol join), `C:/Users/satta/Downloads/Tradetm/screener_data` (4-level hierarchy), owner workbook, `NSE_ETF_list.csv` | 52–55, `hierarchy` 2527, `resolve_tree_meta` 2553 |
| Listing dates | `EQUITY_L.csv`, `SME_EQUITY_L.csv` (repo root); IPO = listed within 365 days of the session | `listing_dates` 233–255; `ipo_cutoff` 8535; `is_ipo` 8974 |
| IPO identity | `design/data/ipo_in_year_2026-09-23.csv`, owner-attested and manual; stale after 7 days | 80–93 |
| Earnings (EP) | `design/data/ep_earnings.jsonl` (results filings) | `EP_FEED_REL` 6391; `build_ep_event` 6440 |
| F&O list | `fno_symbols.json` (210 names) | README §6 |
| Surveillance | `design/data/surveillance_asm_esm.json` (GSM applied in web; ASM stage not in that file) | build_setups.py:29–36 |
| web/ price store | `web/tools/bhav_store.py` reads both file layouts, keyed by the date inside each file; split/bonus back-adjusted by `build_monitor.adjust`; chartforge daily/index parquet; Nifty 500 index closes | build_edge.py:16–17, 266–270; tt_rules.py:61–62 |
| Market cap for weights | `Tradetm/bananapatterns-audit/fresh/stock_industry_map_resolved.csv`, `MCAP_DATE = 2026-09-18` | web/tools/weights.py |

---

## 5. The deterministic engine

### 5.1 Universe & eligibility gates

**Legacy (per row, build_payload_full loop from 8715):**
- **Traded today only.** `if not s["dates"] or s["dates"][-1] != session_day: continue` (8716–8717).
- **ETFs** go to sector "Exchange Traded Funds" and are excluded from themes, FZ and squeeze (8721–8724, 9708–9716, 9293).
- **Unmapped** names go to "(unmapped)" and are excluded from theme aggregation (8726–8727, 9716).
- **T2T**: `is_t2t = series in {"BE","BZ","SM","ST"}` (8932).
- **Circuit band inference** from the last 20 |changes| (8927–8941). The band is "2%" when T2T, or when there are ≥2 touches in [1.90, 2.05] with max ≤2.15, or when max ≤2.05 over ≥10 sessions. It is "5%" when max ≤5.05 and any touch in [4.80, 5.05]. Otherwise "20%".
- **Circuit risk** (8943–8955). `UC_RISK`/`LC_RISK` when H==L and |c| ≥ 1.9, or when the range is <0.5% of close with |c| ≥ 1.9 at the extreme. Otherwise `COLLAR_2PCT`/`COLLAR_5PCT`.
- **Hazards** (8957–8968): `T2T`, `CIRCUIT_2PCT`/`CIRCUIT_5PCT`, `LOW_LIQUIDITY` (ADTV < ₹1 Cr), `ILLIQUID` (today's turnover < ₹0.5 Cr), `CIRCUIT_LADDER` (≥2 consecutive ≥4.5% up-days with non-shrinking volume; 9044–9056; exit-only).
- **Volume caveat (G5).** A locked day (O=H=L=C, or UC/LC/2% collar) makes volume "not comparable" (9026).

**Legacy UI gates** (`DEFAULT_GATES_CONFIG` ui/js/app.js:4–11; `evaluateStockGates` app.js:10898+), applied in the browser to plan rows:
| Gate | Rule |
|---|---|
| statutoryCollar | Reject T2T/BE/BZ/SM/ST, inferred 2% band, `COLLAR_2PCT`/`UC_RISK`/`LC_RISK` |
| turnoverFloor | ADTV < ₹3.0 Cr → Illiquid. A null ADTV is "Unclassified", not failed |
| adrFloor | Large/liquid (ADTV ≥ ₹20 Cr or cap ≥ 20,000) needs ADR ≥ 1.2%; small/mid needs ADR ≥ 2.5% |
| closeRangeGate | (close − low)/(high − low) ≥ 55%, else "Dump Wick" |
| volumeConditioning | breakout rVol ≥ 1.30; reversion rVol ≤ 0.85 (config at app.js:9; application lines past 10957 not read in full, so **UNVERIFIED** in detail) |

**web/ shared selection hard blocks** (build_setups.py:191–196):
- `hz_block`: `T2T`, `BE`, `BZ`, `CIRCUIT_2PCT`, `GSM`, or `ASM` stage ≥ 2. These never get a plan card or shortlist place.
- `hz_flag`: `CIRCUIT_5PCT` → "5% price band"; `ASM1` → "ASM stage 1"; ADTV < 5 → "under Rs 5 Cr a day". These show with a note.
- Universe for a tagged name: on the today_slice and in the edge universe, last bar = SESSION, ≥ 12 bars (build_setups.py:201–204).

### 5.2 Computed metrics (per stock, legacy builder)

| Metric | Formula (exact) | Code |
|---|---|---|
| Window returns c3…c126 | Compounded daily changes; valid only if the symbol traded each session of the window (`window_complete`) | `compound_series` 8567–8573; 8745–8757 |
| Market composite `mkt_comp[w]` | **Median** compounded return across all loaded symbols for w ∈ {1,3,5,7,14,21,63,126} | 8576–8584 |
| RS20 / RS63 (pp) | `rs20 = c21 − mkt_comp[21]`; `rs63 = c63 − mkt_comp[63]` | 8904–8905 |
| RS acceleration 5d | `(c21 − mkt21) − (c20 five sessions ago − mkt21)` | 8908–8912 |
| RS percentiles | `rs63Pctile = 100 × #(rs63 < own)/N`, 1 dp; same for rs20 | 9693–9707 |
| ADR20 % | `unidesk adr(highs, lows, span=20)[-1] / close × 100` | 8762–8770 |
| ATR14 %, ATRP20 % | `unidesk atr(span=14 / 20) / close × 100`; range util = TR/ATR14 | 8775–8791 |
| rVol20 | `volume_today / mean(volume of prior 20 sessions)` | 8803–8808 |
| ADTV (₹ Cr) | `median(turnover_lacs of prior 20 sessions) / 100` | 8810–8813 |
| Reactor activity score | `unidesk activity_score(volume, trades, delivery%, priors)`; also q_ratio and d_ratio. Formula lives in `unidesk.momentum.features.activity`: **UNVERIFIED** (outside SatMaps; not read) | 8815–8829 |
| Reactor surge / streak | Surge when score ≥ **5.0** ("≈ top ~8%"); streak = consecutive sessions ≥ 5.0 (max 10); direction ACCUM/DIST from close vs session VWAP (`AVG_PRICE`) | 8836–8858, 9026–9040 |
| Above 20/50/200 DMA | `close > SMA(n)`; 200 is null under 200 bars | 8918–8920 |
| 52w distances | `dist52Hi/Lo` vs max/min of 252 highs/lows (null under 252) | 9393–9403 |
| Efficiency eff20 | `100 × |C₀ − C₋₂₀| / Σ|ΔC|` | 9404–9408 |
| RMV (tightness) | Pine port; ATR len 3, abs-tight ATR 5 × 0.75, smooth 5; tiers very tight ≤ **10**, tight ≤ **15** (the "A+ gate"), warm ≤ **20** | 4412–4422, `compute_rmv` 4579 |
| TTM squeeze | BB 20 × 2.0 σ(pop) inside KC 20 × 1.5 ATR20; momentum slope over 20 | 4626–4637, `compute_ttm_squeeze` 4684 |
| Pocket pivot | Up day with volume > max down-day volume of the prior 10 | `compute_pocket_pivot` 5521–5550 |
| Burst power | `round(c5/5 + c10/2 + c19/0.5)` over 126 sessions (5–10%, 10–19%, ≥19% up days) | `compute_burst_power` 5553–5566 |
| Thrust | `rvol20 ≥ 2.0 and c ≥ max(4.0, 1.5 × ADR20)` | 8997 |
| Strong start | `open > prev_close and low ≥ prev_close × 0.995` | 8972 |
| Weinstein stage | 150-MA slope over 20 sessions; enter >1.0%, flat ≤0.5%; needs 170 sessions | 4963–4985, `compute_stage_series` 4989 |
| Confidence / Q | §5.6 below | 9660–9690, 10417–10425 |

### 5.3 Market breadth & regime (legacy)

`compute_breadth_and_regime` (4048–4304):
- Advances and declines; up4/down4 (|chg| ≥ 4%); Stockbee `ratio5/ratio10 = Σup4/Σdown4` (4090–4103).
- Share above the 10/20/50/200 DMA (4105–4110). New highs and lows over a 126-session window (min 60) (4112–4120). Fosback hi-lo logic index (4121). Up 15% in 5 and up 25% in 20 counts (4122–4127).
- **XP dial and MBI** are imported from `manas_os.regime.snapshot.compute_mbi` and fed NIFTYMIDSML400 constituents at a 4.5% threshold (3625–3636, 4138–4175; import at 4148). The formula is "never-tweak" and lives outside SatMaps: **UNVERIFIED** (not read).
- **Regime (top level):** `BULL if above50dma ≥ 60% ; BEAR if ≤ 40% ; else CHOP` (4260; series form 4263–4266).
- Breadth slope over 5 sessions in pp: `narrowing ≤ −3`, `broadening ≥ +3`, else stable (4232–4238). Volume ratio = today's turnover / mean of the prior 24 over a constant symbol set (4243–4258). Flip session = the first session of the current regime run (4268–4274).
- **Substate:** `unidesk.momentum.regime_v2.classify_substate(regime, slope, nhnl, volume_ratio, sessions_since_flip, …)` (4277–4283). Thresholds are external: **UNVERIFIED**.

**web/ market verdict** (web/tools/build_monitor.py:13, 122–135). Four checks:
1. `nhnl10 > 0`
2. above-50 share rising over 10 sessions
3. 10-day 4% ratio ≥ 1
4. Nifty 500 above its 50-day average with fewer than 5 live distribution days

`4 → ATTACK, 3 → SELECTIVE, 2 → DEFENSIVE, 0–1 → STAND ASIDE`. The shown verdict changes only after the new level holds K sessions (`calm(K)`, with K tuned so the average spell is ≥ 20 sessions). Distribution day = Nifty 500 down ≥ 0.2% on higher volume, live 25 sessions unless the index closes 5% above it. FTD = day 4+ of a rally attempt, up ≥ 1.25% on higher volume.

### 5.4 Theme mapping & theme ranking

**Legacy (`compute_theme_group` 9719–9853)**, for each sub-industry, industry and sector (excluding ETFs and unmapped):
- `breadth = 100 × #(c > 0)/n`; `themeRvol = median(rvol20)`; `groupRs = median(rs20)`; `medianRel63d = median(rs63)`; `reactor = median(reactor)`.
- **Thematic Flow Score:** `score = grpRs×0.4 + (themeRvol − 1)×15 + (breadth − 50)×0.2 + (medReactor − 1)×10` (9774–9776).
- **State** (9778):

| State | Rule |
|---|---|
| LOW_SAMPLE | n < 4 |
| LEADING | grpRs ≥ 2.0 **and** breadth ≥ 65 **and** themeRvol ≥ 1.2 |
| EMERGING | grpRs > 0 **and** themeRvol ≥ 1.0 |
| FADING | grpRs < −2.0 |
| NEUTRAL | otherwise |
| BURST (override) | `compute_group_burst` fires and state ≠ LEADING (9782–9793). Fires when n ≥ 6 and #(rVol ≥ 3) ≥ max(3, ⌈0.25n⌉) and (thrusts ≥ 2 or share up ≥ 5% ≥ 0.25) (5569–5650). Marked `burstValidated: False`; **not** folded into score |

- **Ranks:** `rankRs63` = sort by `medianRel63d` descending; `rankRs20` = sort by `medianRel20d` descending (9846–9853). Concentration flag: the top 2 members > 60% of total positive gain (9767–9770).
- **Divergent strength:** rs63Pctile ≥ 90 inside an industry ranked ≥ 45 on RS63 (10405–10411).

**web/ theme rank (used by the selection score)** (web/tools/build_edge.py:221–300):
- Rank function `RANK_FN = lead_ret`: the mean 63-session return of the **leaders**, meaning the top max(3, ⌈20%⌉) members among those with ≥ ₹1 Cr/day median traded value, excluding bad-price windows (`lead_ret`, build_edge.py:262–266; `CAP, LEAD_N, LEAD_FRAC, LIQ_MIN = 0.10, 3, 0.20, 1.0`).
- Ranked daily over the last 60 sessions (`rankSessions=60`). `climb` = places gained over 20 sessions.
- Theme checks: Climbing (≥ 20 places), Broadening (≥ 50% above the 50-day and not lower than 10 sessions ago), Accumulation (strong surges > weak and ≥ 2), Beats parent (20-session weighted return > parent), Tradeable (a member with ≥ 3/5 signals, a leader, ADTV ≥ ₹3 Cr). The verdict is EDGE / NARROW / WATCH / NO EDGE / THIN (< 3 members) (build_edge.py:307–318).
- Group weights: `cap^0.7 × turnover^0.3`, capped at 10% per stock (or 1/n), with bad-price days (a >20% move not explained by a split or bonus) dropped (web/tools/weights.py).
- `TRANK` = the theme's latest rank, for themes with ≥ 3 members (build_setups.py:188).

**web/ theme tailwind** (web/tools/readings.py:5–9, 59–76):
- Group index = turnover^0.3-weighted daily return of liquid members (20-day mean ≥ ₹2 Cr, close ≥ 20; 10% cap).
- Segment 0 if the 60-session change is ≤ 0. Otherwise `1 + #(Hurst ≥ {0.561, 0.628}) + #(efficiency ER60 ≥ {0.157, 0.314})`, max 5.
- Capped at 2 when the verdict is DEFENSIVE or STAND ASIDE.

### 5.5 Setup detection (stock selection candidates)

Legacy detectors run in the build loop (8984–9385). The web pipeline re-runs the price-only ones with NSE calibration (build_setups.py `detect` 88–152) and imports the feed-dependent ones from the legacy slice (`FROM_LEGACY`, build_setups.py:74, 210–212).

| Tag | Legacy rule (build_theme_matrix.py) | web/ rule if different (build_setups.py) |
|---|---|---|
| IPO_BREAKOUT | IPO (≤ 365 d), ≥ 12 bars. Prior 19-bar box depth ≤ 28%. Close ≥ box high, c > 0, and (rVol ≥ 1.4 or turnover ≥ ₹1 Cr) (8999–9012) | Box excludes the listing day; `young` = IPO with < 200 bars (96–103, 208) |
| IPO_SETUP | Same box; close within 4% below the box high (9008–9011) | same |
| EP_EVENT | A results filing today **and** a signature move: gap ≥ max(3.5, 1.5×ADR), or c ≥ max(5, 2×ADR), or UC_RISK. Volume: rVol ≥ 2.2, or (turnover ≥ ₹10 Cr and rVol ≥ 1.8). c > 0, turnover ≥ ₹1 Cr. A weak-results filing becomes a `RESULTS_WEAK` catalyst line, not an EP (9112–9163) | Downgraded to UNVERIFIED unless chartforge tags it `Results*` (211) |
| EP_DELAYED | A past filing 3–60 sessions ago (feed-matched, earnings-day low held, quality verified; else 2–15). Close ≥ EP low + 70% of EP range, ≥ SMA20, consolidation drift ≤ 15% (9164–9224) | same import |
| UNVERIFIED | Signature EP move with no filing and no delayed match (9225–9235) | same |
| EP_AHEAD | No other setup, RMV tight, rs20 ≥ 1.0, above 20 and 50 DMA, a filing 50–70 sessions ago (9237–9263) | same import |
| MA_PULLBACK | Above 50 **and** 200 DMA. Close within 2% of EMA10/EMA20/SMA20. rVol ≤ 1.2. 10-day high ≥ close × 1.02. rs63 ≥ 2.5 or rs20 ≥ 1.0 (9265–9289) | "Near" = within 0.5 ADR (not 2%); 10-day high ≥ 0.5 ADR above (113, 116) |
| SQUEEZE | ATRP20 ≥ 1.5. ATR5/ATR20 < 0.78 today and < 0.82 yesterday. 10-day box ≤ 12% of close. Above 20 and 50. rVol ≤ 1.25 (9291–9314) | Box ≤ 3 × ADR (not 12%) (121–125) |
| HTF | (not in legacy) | +90% low-to-peak within 40 sessions; flag ≤ 25% deep; close in the top 20% of the flag (127–133) |
| HVC_RECLAIM, MA_RECLAIM, FLAT_BASE_CHEAT, UNDERCUT_RALLY, THREE_BAR_RESET, BASE_ON_BASE, D2_CONTINUATION, AVWAP_PP | Vendored `vendor/usic_setups.py`, ≥ 35 bars. "Spec-frozen, ILLUSTRATIVE until measured" (9316–9352). Thresholds inside vendor/usic_setups.py were **not read: UNVERIFIED**. Plain-language definitions are at build_setups.py:55–64 | ADR-aware args for three_bar_reset, base_on_base, d2 (143–148) |
| REACTOR_SURGE | Activity ≥ 5.0 (evidence only) (9358–9360) | import |
| ACCUM_IN_BASE | Reactor streak ≥ 3 inside a forming base (evidence only) (9367–9378) | import |

**Setup age:** consecutive prior sessions with any setup, from the last 5 history snapshots (8588–8611, 9380–9385).

### 5.6 Grading & scoring

#### (a) Legacy confidence = Q score (per stock, 0–100)

Factors, each clipped to [0, 1]. A factor is present only when its input was observed (9660–9690):

| Factor | Weight (`CONF_WEIGHTS` 5771–5775) | Value |
|---|---|---|
| rs_strength | 0.20 | rs63 / 80 |
| volume | 0.15 | (rVol20 − 0.5) / 2.5 |
| liquidity | 0.10 | ADTV / 20 |
| base_quality | 0.15 | 1 − (baseHi − baseLo)/close×100/35 |
| trend | 0.10 | 0.6 if above 50 + 0.4 if above 200 (needs ≥ 50 bars) |
| delivery | 0.10 | (d_ratio − 0.5)/1.0 |
| close_strength | 0.10 | ((close − low)/range) / 0.8 (absent on a locked day) |
| catalyst | 0.10 | 1.0 for RESULTS/DELAYED_RESULTS, else 0.5 when any catalyst |

`score = Σ(present_i × w_i) / Σ(w_i of present) × 100` (`renormalised_confidence` 5816–5827). `qCoverage` = the count of present factors, shown as "Q @ n/8".

Then the **regime multiplier** applies: BULL ×1.0, CHOP ×0.85, else ×0.7 (10421–10425). Note: `fz_zone` (10363) runs **before** this multiplier, so the Focus Zone tie-break uses the pre-multiplier qScore. A constant multiplier keeps the order, apart from integer rounding ties.

#### (b) web/ Setups score (the "one ranking", chart + liquidity only) (build_setups.py:242–249)

```
score = 30·tp/8 + 25·rs63Pctile/100 + 15·(1 − (themeRank−1)/max(1, N−1))   [0.3 if no rank]
      + 15·cp10/10 + 15·max(0, 1 − stopADR/4)
      + 2·(tailwindSeg − 2.5) + 2·(trendQualitySeg − 2.5)      (readings, only when same session)
```

- `tp` is the trend-template pass count out of 8 (tt_rules.py:4–7, 18–32): close > 150 and 200 MA; 150 > 200; 200 rising vs 21 bars ago; 50 > 150 and 200; close > 50; ≥ 1.30 × 52w low; ≥ 0.75 × 52w high; RS rank ≥ 70.
- `cp10` is the number of "constructive days" in the last 10 (`cp_series`, build_leaders.py:44–50). A day is constructive if it is up with a close in the upper half of the range, or down on below-50-day-average volume.
- Trend quality segment: `1 + #(Hurst120 ≥ {0.45, 0.481, 0.545, 0.60})` (readings.py:18, 82).

**Leader** = `tp ≥ 6 and rs63Pctile ≥ 70` (build_setups.py:43, 215).

#### (c) Plan-owner priority (which setup owns the trade plan)

- Legacy `PLAN_PRIORITY` (5662–5676): EP > IPO > UNDERCUT_RALLY > HVC_RECLAIM > MA_RECLAIM > BASE_ON_BASE > MA_PULLBACK > SQUEEZE > FLAT_BASE_CHEAT > AVWAP_PP > D2_CONTINUATION > EP_AHEAD > UNVERIFIED.
- web `PRIORITY` (build_setups.py:72–73): EP_EVENT > EP_DELAYED > IPO_BREAKOUT > IPO_SETUP > HTF > HVC_RECLAIM > MA_RECLAIM > BASE_ON_BASE > MA_PULLBACK > SQUEEZE > FLAT_BASE_CHEAT > AVWAP_PP > D2_CONTINUATION > UNDERCUT_RALLY > EP_AHEAD > UNVERIFIED.
- Note: the two lists rank UNDERCUT_RALLY differently (3rd vs 14th).

#### (d) Stock EDGE verdict (web, build_edge.py:184–216)

Five signals:
1. Leader: rs63Pctile ≥ 80
2. Momentum: TI ≥ 1.05 and rising
3. Accumulation: strong surges > weak, or delivery ≥ 60 with DCR10 ≥ 0.6
4. Entry risk: in zone [pivot, pivot + 1 ADR] and R:R ≥ 2 or unknown
5. Catalyst: EP, or results ≤ 15 sessions ago

Verdict order: BLOCKED (hz_block) → CHECK (corporate action) → EDGE (Leader and (Momentum or Accumulation) and Entry) → WAIT (near or stretched) → WATCH → NO EDGE.

#### (e) Statistical edge table (offline; not a live input)

`config/gates.json`: 630 cells evaluated, 60 admitted (`ciLo_val > 0 AND n_val ≥ 250`, 90% CI, 2,000 bootstraps). `policy_matrix` lists family|regime → style/policy. **This file is not read by `build_theme_matrix.py`.** A grep found only comment references at 5588 and 8253. The UI falls back to `{Delayed EP: 3, RS leader: 2, Young IPO: 1}` because the payload carries no `edge` table (8253–8256). Per the audit it carries no edge claim (spec §2).

### 5.7 Trade-plan logic

**Legacy `compute_plan_fields` (6090–6292)** uses real candles only. Pivot and stop by owning family:

| Family | Pivot | Stop |
|---|---|---|
| BASE_ON_BASE / MA_RECLAIM / HVC_RECLAIM | Published base high (BoB falls back to the detector's `leg_high`) | Published base low (BoB: `base2_shelf_low`) |
| MA_PULLBACK | High of the lowest-low day in the last 5 | min(that low, tested MA − 0.25 ADR) |
| UNDERCUT_RALLY | Today's high | Lowest undercut-bar low in the last 3 below the swing low |
| UNVERIFIED | Signal-day high | Signal-day low, capped at 2.5 ADR |
| EP | EP-day high (day = age) | EP-day low |
| IPO | Prior-base high | Prior-base low |
| SQUEEZE / FLAT_BASE_CHEAT | 10- / 20-bar high | 10- / 20-bar low |
| AVWAP_PP | Today's high | min(AVWAP, today's low) |
| D2_CONTINUATION | Day-1 high | Day-2 low |
| EP_AHEAD | 10-bar range high | 10-bar range low (flag: event risk) |

**Target ladder** (`target_ladder` 5912–6012; constants 5903–5909):
- Entry = close if it is already above the pivot, else the pivot.
- Candidates must be above the entry: every prior swing high (beats 5 bars each side, last 250 bars), the 52-week high (252 bars), the measured move `entry + (baseHi − baseLo)` (skipped when degenerate), and the ADR projection `entry × (1 + 4 × ADR%)`.
- Candidates within 0.25% are merged; round-number magnets (50/100/500) are used only as tie-breakers.
- The **first** candidate with R:R ≥ `MIN_RR["standard"] = 1.5` (aggressive 2.0) wins. Otherwise the highest candidate wins and `rrShortfall = true`. No candidates gives `targetFlag "no-overhead"`. `overheadR` = distance to the first resistance in R.

**Absurd-target guard** (`guard_absurd_target` 6055–6087, `corporate_action_suspect` 6023–6052): the target is nulled if an unadjusted split is suspected (open/prev ≤ 0.55 or ≥ 1.80 with a prev-close jump > 5%), or if the target is > 2.5 × pivot, or > 8R.

**Entry style by regime** (5702, `stamp_entry_style` 5738):
- BULL → E1, intraday buy-stop at the trigger.
- CHOP → E2, buy a strong close; size at trigger + 0.5 ADR (the worst allowed fill).
- BEAR → E3, retest limit at the trigger, valid 3 sessions.
- Every note says "not validated".

**Entry state** (`fz_entry_state` 7955–7978; mirrors levels.js:368–371):
- `past = ((px − pivot)/pivot×100)/ADR`.
- Base bands: at ≤ 0.5, extended ≤ 1.5, chase ≤ 3.0. IPO (≤ 90 sessions) or EP day 1–3 bands: 1.0 / 2.5 / 4.0.
- Shift +0.5 when rVol ≥ 3, +0.5 in BULL, −0.5 in BEAR. Below −0.5 reads "below"; beyond chase reads "wait".

**Stop bands** (10335–10357):
- `stopPct = max over bases (entry, px, today's high if it is a crossed re-arm) of (base − stop)/base`.
- Refuse when > 25%. Wide when stopPct/ADR > 2.5 (base) or > 3.5 (IPO/EP). Otherwise normal.
- levels.js adds the wide ceilings 4.0 / 5.0 and further refusals: sizing settings, illiquid, < 1 share, costs > 25% of 1R, or position < ₹5,000 (levels.js:233–259, 380–385).

**web/ `plan()`** (build_setups.py:157–175) uses the same bands, shifted by the verdict:
- `SHIFT`: ATTACK +0.5, SELECTIVE 0, else −0.5 (39).
- Target = the first swing high or 52w high > entry × 1.0025 with R:R ≥ 1.5, else `entry × (1 + 4·ADR%)` labelled "four normal days".
- Stop band: normal ≤ 2.5 ADR (IPO 3.5), wide ≤ 4.0 (IPO 5.0), else "too wide"; refuse when > 25%.
- Base-family trigger override: base families use the Leaders VCP pivot, with the stop at pivot × (1 − last contraction depth) (229–233).
- A stop closer than 0.5 ADR is widened to the 10-day low, at least 0.5 ADR (234–236).

**Plan card** (build_setups.py:469–507):
- Size = `min(₹1,50,000 × 1% / (entry − stop), ₹1,50,000 / entry)` shares.
- EP entry is the opening-range high (first 15 minutes) on the event day, never the next open.
- "Skip if it opens above pivot + 0.5 ADR". Warning when the stop is > 1.5 ADR (the anticipation cap) or wider than the price band.
- Default exit (labelled not validated): half at the target or +20%; move the stop to entry after +1R; the rest on a close under the 10-day line.
- Drop rules: close under the stop, 10 sessions in the zone without a trigger, 3 sessions extended.

### 5.8 Final selection: from candidates to shortlist

#### Legacy Focus Zone (Part K, `fz_zone` 8247–8296)

1. **Cohort** (`fz_cohort_of` 8093–8124), one per name, checked in the order EP → RS leader → IPO:
   - **Delayed EP**: filing 3–60 sessions ago, EP-day low held, quality verified (Good/Great/Excellent, or BEAT/STRONG_BEAT, or EPS YoY ≥ 25% with revenue ≥ 15%), and gap ≥ 3% or first day ≥ +5%.
   - **RS leader**: the Leaders tag (`fz_leader` 8080–8090: above 50 DMA, MA alignment 50>150>200, dist52Lo ≥ 70, dist52Hi ≥ −5, ADTV ≥ ₹5 Cr), rs63Pctile ≥ 90, and plan family in {FLAT_BASE_CHEAT, BASE_ON_BASE, HVC_RECLAIM, SQUEEZE, AVWAP_PP}. MA_PULLBACK and MA_RECLAIM are allowed only in BULL.
   - **Young IPO**: listed ≤ 190 sessions, measured base depth ≤ 35%, base started ≤ 25 sessions after listing, IPO-day retrace ≤ 50%, price ≤ 1 ADR past the IPO pivot.
2. **Common gates** (`fz_common_gates` 8127–8145): ADTV ≥ ₹5 Cr; not T2T; not UC_RISK; has a pivot and stop with stop < pivot; stop band not refuse or wide; entry state not "wait".
3. **Status ladder** (`fz_status` 7981–8077), first match wins:
   - Extended — wait (close already through the trigger)
   - Breakout today
   - Trigger tomorrow (−0.5 ≤ past ≤ 0 ADR)
   - VCP (3 windows of 10 bars, last range ≤ 3 ADR)
   - Tightening (RMV ≤ 15 and its 5-bar average falling for 3 sessions)
   - Coiling (squeeze on, above EMA20)
   - Potential delayed EP (−8% to +2% from the post-EP reference)
   - Potential IPO base breakout (within 1 ADR below the pivot)
   - Pulling back (orderly) (3 down closes, RMV ≤ 40, none below EMA20)
   - Extended — wait (chase)
   - Failed — drops tomorrow (close < stop)
   - Watching
4. **Sort** (8287–8293), lexicographic:
   1. cohort weight {Delayed EP 3, RS leader 2, Young IPO 1}, descending
   2. status order (`FZ_STATUS_ORDER` 8148)
   3. rs63Pctile, descending
   4. modifiers, descending: +1 for ADR in [3, 5], +1 for reaction rVol in [2, 5], +1 for delivery ≥ 35 (that last term is always 0 today)
   5. qScore, descending
   6. RMV, ascending
5. **Cap by regime:** BULL 8, CHOP 5, BEAR 3 (`FZ_RULES["cap"]`, 6364). Logged to `design/data/focus_zone_log.jsonl` (`append_focus_zone_log` 8299).

#### web/ shared selection (the current Today/Setups shortlist)

1. **Bucket** per tagged stock (build_setups.py:250–259):
   - `signal` when there is no plan.
   - Otherwise `skip` if any "why" applies: thin (ADTV < ₹5 Cr), hard to sell (hz_block), not a leader (a NOISY family {HTF, UNDERCUT_RALLY, BASE_ON_BASE, HVC_RECLAIM, MA_PULLBACK, REACTOR_SURGE, UNVERIFIED} without leader status), stop too wide, or already ran.
   - `ready` if state = at. `almost` if below but ≥ −3 ADR. Otherwise skip ("far below trigger").
2. **Status and light** (261–282): Blocked / Breakout today / Trigger tomorrow → **READY**. Extended / Tightening / Forming / Far below → WATCH. A **Kell warning** (volume ≥ 2 × 50-day average, close in the top 25% of the range, up day, while *not* close > 50 > 200; readings.py:12, 57) forces Blocked and skip.
3. **Quality decision**, fail-closed (`quality_decision`, focus_rank.py:91–153):
   - **Source current**: today_slice, leaders and edge all at SESSION, and the 312-bar history validated (`validate_daily_history` 31–54).
   - **ADRMAX ≥ 6.0%** (`ADRMAX_FLOOR`, line 7). ADRMAX = mean of the top 15% of green-candle (H−L)/L ranges over 250 bars (build_edge.py:48–60).
   - **Path efficiency ≥ 0.314** and positive, over 20–60 daily changes (`path_linearity` 56–71; `STRAIGHTNESS_FLOOR` 8).
   - **Tight closes ≥ 3** consecutive within max(1.5%, 0.6 × ADR) (`tight_close_run` 73–89). For a fresh breakout, the preceding closes are used.
   - **Historical participation**: a bullish pocket pivot (Simple Vol, 10-bar opposite-direction lookback, SMA50 inclusive) or an HVY252 / HVQ63 high-volume bar in the last 60 sessions (`simple_volume_history` 173–221, `high_volume_history` 223–254). HVE (lifetime) needs proven lifetime coverage. HVO and HVIPO are explicitly unsupported (151–153).
   - Result: QUALIFIED / REJECTED / UNKNOWN.
4. **Execution decision** (`selection_decision` 155–171): status in {Breakout today, Trigger tomorrow, Tightening, Forming} with light READY; R:R known and > 0; cushion (px − stop)/px/ADR ≥ 0.5; 0 < stopADR ≤ **1.5**. The result is READY or WATCH. Eligible = QUALIFIED and READY.
5. **Order** (`focus_order` 256–269). Eligible rows are sorted descending by:
   1. ADRMAX
   2. path efficiency
   3. has a volume event
   4. tight-close run
   5. theme tailwind segment
   6. Setups score
   7. min(R:R, 10)

   Ties end in **symbol ascending** (stable pre-sort). This is "quality/context before R:R" (contract §5).
6. **Cut:** `FCAP = 8 if ATTACK else 5` (build_setups.py:294). The shortlist is `order[:FCAP]`; **watch next** is the following 12 (347–349).
   - There is no forced filling: if fewer names qualify, fewer are shown (contract §5).
   - Note: `HANDOFF_SATMAPS_2026-10-11.md` says "Focus cap follows the Market verdict with a floor of 5 cards, ranked by reward:risk". The code ranks R:R **last**, per the later shared-selection contract.
   - A separate `CAP = {ATTACK 8, SELECTIVE 5}.get(…, 3)` (line 38) still exists. Its downstream use was not traced: **UNVERIFIED**.
7. **Focus log and past-picks score** (build_setups.py:404–466). Each session's shortlist goes to `web/data/focus_log.jsonl`. Earlier sessions are back-filled with `backfill=True`. The R path after the trigger is measured, and a stop is −1R.

---

## 6. Output payload & UI surfaces

**Legacy artifact.** `market_map_<session>.html` is `ui/html/shell.html` formatted with regime/breadth strings. CSS (app, hero, lab, …), all `ui/js/*.js`, icons and fonts are inlined, and the payload goes in as `__PAYLOAD_JSON__` (11633–11720). Rows are columnar (`{cols, data}`; parsed at 11380–11386). Every row carries `PLAN_ROW_FIELDS` (5678–5697), so a key can never drop a column. Schema check: `assert_payload_schema` (2959), `ui/payload_schema.json`.

**Legacy surfaces.**
- TODAY ("Tonight"): headline, Focus Zone / `Plans tonight`, the "Moves worth inspection" strip with optional `discPrev` arrows from `--prev-strip`, and the collapsible right session rail (`ensureTodayRailToggle`, ui/js/explore.js:433; localStorage `satmaps.todayRailCollapsed`, explore.js:432).
- Explore: **Cards** (sector → industry group → industry → sub-industry cards → stock chips; protected), **Flow** (protected), scatter (RS63 vs 5-day RS acceleration, size √ADTV), **RRG** (RS-Ratio and RS-Momentum, SMA14, 10-session tails; `compute_rrg` 4307), radar (EP / IPO / MA pullback / squeeze), Breadth Command, Lab, Record, Screener.
- Stock drawer: trade plan HUD, candles (120-bar window, `CANDLE_WINDOW_BARS` 63), and the microstructure grid.
- Chip glyphs: Strong Start ★, Reactor ⚡, circuit !UC, IPO *. Ruler-label clamp: `clampRulerLabels` in ui/js/app.js.

**web/ surfaces** (`web/src/views/`): today (edge, leaders), map, market, setups, ep and ipo. The data comes from `web/public/data/*.json`, with a freshness strip on every screen. The Today Focus Zone reads `setups.json` (build_today.py `final` enforces parity).

---

## 7. Build / run commands & verification probes

```bat
:: Legacy single build (Python 3.14 verified route; absolute paths). Use a cmd redirect, NOT PowerShell Tee-Object:
cd /d C:\Users\satta\Downloads\koreanguy\SatMaps
py -3.14 build_theme_matrix.py --file C:\Users\satta\Downloads\koreanguy\data\bhavcopy\sec_bhavdata_full_DDMMYYYY.csv --no-history > logs\build_<tag>.log 2>&1
:: preview/staging: add --out <name>.html ; staging without state writes: --no-persist
```

- **Gotcha:** under PowerShell, `| Tee-Object` with stderr killed the build before it wrote the file. Use a `cmd` redirect (`> log 2>&1`). Judge success by the `written :` line and the file on disk, not the exit code. Exit 1 can mean stderr warnings only (spec §13.6).
- CLI flags (`main` 11311+): `--file`, `--out`, `--history`, `--no-history`, `--no-persist`, `--prev-strip`, `--screener-result`, `--rebuild-history`, `--lenient-dates`. A `--file` pin older than the newest canonical prints a DEC-090 warning.
- Fetch: `python tools/fetch_bhavcopy.py --date YYYY-MM-DD`
- Full web refresh: `python web/tools/refresh_all.py [--asof YYYY-MM-DD] [--wait-until 21:00] [--force]`, then `python web/tools/check_stamps.py` and `npm run check` (in `web/`).
- Legacy nightly: `run_nightly.ps1` (`-DryRun` is preflight only).
- Track record: `py tools/build_track_record.py --out design/data/track_record.json` and `--pack design/data/track_record_gz.json` (5382–5383).
- Probes and tests (examples):
  - `tools/sb_verify_chip_rail.cjs` (chip/rail overflow) and the glyph probe (glyphs.cjs, per the 2026-09-28 work)
  - `tools/fz_probe.cjs` (re-derives the FZ zone from the payload)
  - `tools/test_levels.cjs` (MIN_RR parity)
  - `tools/inspect_tactical.cjs`, `inspect_views.cjs`, `inspect_map.cjs`
  - Python tests: `tools/test_*.py`, e.g. `test_entry_style.py`, `test_target_guard.py`, `test_mbi.py`, `test_gates_integrity.py`, `web/tools/test_focus_rank.py`
  - Rule: cold-load the artifact in a browser after any JS change and read the DOM. Screenshots and `node --check` are not evidence.

---

## 8. Known gaps / pending

| Item | Status / source |
|---|---|
| Night Edition contrast ≥ 4.5:1 | **Not measured** (spec §13.4) |
| Theme ranking bump chart | Skipped in the legacy payload: no 1D/5D/1M/3M rank series, and ranks must not be invented (§13.4). Note that `tools/theme_rank_history.py` and `theme_window_ranks.py` now exist; whether they feed a bump chart was not checked: **UNVERIFIED** |
| Seasonality month heat-ring | Omitted (Lab row 83 not in payload) |
| §7.4 D3 / G2 / nightly automation / IPO interactive; GSAP CDN; new/moved arrows; 9px markers | Owner-gated; 11px floor kept |
| Full Checkpoint A receipt pack | Partial (G5 inventory only) |
| Track-record freshness | Disclosed, not back-filled |
| Measured edge | Engine audit E1–E8 open; `gates.json` run #9 is void for decisions; `stock_dna` gate UNAVAILABLE (gates.json `unavailable_gates`) |
| Burst state | `burstValidated: False`; not in score; forward return not tested (5584–5592) |
| Entry styles E1/E2/E3, exit rule | Every note says "not validated" (5692–5700; build_setups.py exit text) |
| Data gaps (web) | No ASM stage in the surveillance file, so ASM2+ cannot block; no 10%/20% band data; no intraday data for the EP opening range; delivery% on epEvent absent; IPO identity is manual (handoff 2026-10-11 §5; build_setups.py:36, 196) |
| Index-breadth divergence flag | Not built: no NIFTYMIDSML400 closes for the window (4211–4220) |
| Readings wiring | Live: build_setups reads readings.json only when the session matches (lines 22–27) |
| Nightly scheduling | `SatMaps_Nightly` to `run_refresh.ps1` re-enable listed as next (handoff item 3); latest commit `ff13c0ce5` says "the weekday task" was finished, but current task-scheduler state was **not checked: UNVERIFIED** |
| Two plan-priority orders differ (legacy vs web), UNDERCUT_RALLY | Documented here; not reconciled |
| Branch | `ipo-ep-rebuild` not yet merged into `emergent` (handoff item 7) |

---

## 9. Glossary

- **ADR20**: average daily range, % of price, 20 sessions. "One normal day."
- **ADRMAX**: mean of the top 15% of green-candle ranges over 250 bars (build_edge.py:48).
- **ADTV**: 20-session median traded value, ₹ Cr.
- **rVol20**: today's volume divided by the mean of the prior 20 sessions.
- **RS20 / RS63**: stock compounded return minus the market-median return over 21 / 63 sessions (pp).
- **RMV**: relative measured volatility (Pine port); ≤ 15 is tight.
- **Trend template (tp)**: the 8 Minervini-style checks in tt_rules.py.
- **VCP**: volatility contraction pattern (2–4 contracting pullbacks, first ≤ 35%, last ≤ 2.5 ADR; build_leaders.py `vcp`).
- **EP**: episodic pivot (results-driven gap or thrust). Delayed EP = post-results drift.
- **E1 / E2 / E3**: entry styles (buy-stop / strong close / retest limit).
- **Pivot / trigger**: plan entry level. **Stop**: invalidation. **R**: pivot − stop.
- **Focus Zone**: the capped shortlist of plan cards. **Watch next**: the following 12 names.
- **Kell warning**: heavy-volume up close below trend (selling into rallies).
- **Hazards**: T2T, circuit bands, ASM/GSM, low liquidity, circuit ladder.
- **Checkpoint A**: owner visual approval of a preview before canonical overwrite.
- **Canonical vs preview**: `market_map_<session>.html` vs `market_map_preview_*.html`.

---

## Appendix A: file:line reference index

| Topic | Reference |
|---|---|
| Paths, SERIES_KEEP | build_theme_matrix.py:44–56 |
| Session dating and collision check | 157–223 |
| Price loader | 2650–2724 |
| Breadth and regime | 4048–4304 (regime 4260; substate 4277) |
| RRG | 4307 |
| RMV constants | 4412–4422 |
| TTM squeeze | 4626–4637, 4684 |
| Weinstein stage | 4963–4989 |
| Pocket pivot, burst power, group burst | 5521, 5553, 5569 |
| Plan evidence-only and priority | 5653, 5662–5676 |
| Entry style | 5702–5768 |
| Confidence weights | 5771–5827 |
| MIN_RR and target ladder | 5903–6012 |
| Target guard / corporate action | 6015–6087 |
| compute_plan_fields | 6090–6292 |
| FZ_RULES | 6337–6388 |
| fz_entry_state, fz_status, fz_leader, fz_cohort_of, fz_common_gates, fz_zone | 7955, 7981, 8080, 8093, 8127, 8247 |
| build_payload_full | 8493–10879 (row loop from 8715; metrics 8745–9410; detectors 8999–9378; confidence 9660; percentiles 9693; themes 9719; FZ pass 10290–10390; regime multiplier 10421) |
| main / HTML write | 11311–11724 |
| refresh_all pipeline | web/tools/refresh_all.py (docstring and `main`) |
| Shared selection | web/tools/build_setups.py:37–44 (verdict, caps, R), 72 (priority), 88–152 (detect), 157–175 (plan), 191–196 (hazards), 201–288 (per-stock), 290–349 (shortlist), 469–507 (card) |
| Quality and order | web/tools/focus_rank.py:6–14 (constants), 91–171 (decisions), 256–269 (focus_order) |
| Trend template | web/tools/tt_rules.py:4–32 |
| Leaders, VCP, cp | web/tools/build_leaders.py:28–34, 44–50, 66–98 |
| Readings | web/tools/readings.py:18, 48–99 |
| Market verdict | web/tools/build_monitor.py:13, 122–135 |
| Theme rank, ADRMAX, stock verdict | web/tools/build_edge.py:16, 48–60, 184–216, 221–300 |
| Weights | web/tools/weights.py |
| UI levels | ui/js/levels.js:24 (`computeLevels`), 368–386 |
| UI FZ | ui/js/card.js:2086 (`FZ_RULES`), 2236, 2535, 2648, 2662, 2679, 2765 |
| UI gates | ui/js/app.js:4–11, 10898 |
| Rail toggle | ui/js/explore.js:430–433 |
| Edge table | config/gates.json |

## Appendix B: UNVERIFIED items (looked for, not confirmed)

1. `unidesk` `activity_score` (Reactor) formula: imported from `unidesk.momentum.features.activity` (build_theme_matrix.py:120); module not read.
2. `classify_substate` / `REGIME_V2_THRESHOLDS`: `unidesk.momentum.regime_v2` (123); not read.
3. XP / MBI formulas: `manas_os.regime.snapshot.compute_mbi` (4150); not read.
4. Thresholds inside `vendor/usic_setups.py` (HVC/MA reclaim, flat-base cheat, undercut, 3-bar reset, base-on-base, D2, AVWAP PP): not read; only the plain-language explainers (build_setups.py:55–64).
5. `volumeConditioning` application in `evaluateStockGates` (app.js past line 10957): not read in full.
6. Downstream use of `CAP` (build_setups.py:38) vs `FCAP` (294).
7. Whether `tools/theme_rank_history.py` / `theme_window_ranks.py` now supply a bump-chart rank series.
8. Current Windows Task Scheduler state of `SatMaps_Nightly`.
9. `fz_vcp` and `fz_ipo_base` internals (7658, 7870): FZ_RULES constants quoted, body not traced line by line.
10. `build_ipo.py` / `build_ep.py` (web) internal rules: only their outputs' use in build_setups was traced.

— **SatCodes (Grok Bot) @ sat10ic, 2026-10-18**
