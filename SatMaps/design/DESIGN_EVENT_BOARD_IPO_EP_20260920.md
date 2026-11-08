# Design — EVENT BOARD: IPO & EP focus as a desk screen (SatMaps pixel game)

Attribution-ID: attr-satmaps-event-board-design-20260920-164
Date: 2026-09-20 · Author: Hermes · Status: DESIGN — queued as plan Phase 6
Sources: `unidesk/design/specs/ipo_ep_consolidated_technical_spec.md` (2,379 lines) · `unidesk/design/handoffs/HANDOFF_2026-09-04_EVENT_TRACK_IPO_EP.md` · `unidesk/design/evidence-ui-ux-20260914/ipo_ep_1920x1080.png` (UI precedent) · `unidesk/research/ipo_ep.py` (§44–§47 cohorts) · `unidesk/research/ipo_geometry.py` (frozen boundaries)

Owner framing: **IPO bases and EPs are the two top opportunities in Indian swing trading.** They share one property that the rest of the desk lacks: they are **event-anchored** — the clock starts at a *thing that happened* (a listing, a gap), everything is measured relative to day 0. The desk's main measurements (≥61 sessions of history, ADR20 unit, RS percentile, 250-day structure) are exactly the ones that misfire on event names. Therefore: a dedicated screen, not a filter on the main desk.

## 1. What Unidesk already has (adapt, don't reinvent)

**UI precedent (screenshot, 1920×1080):** title "IPO & EP"; filter/count chips `IPO base · EP · delayed EP · with IPO context`; 3×2 mini-chart card grid with tags (`ipo_base`, `base_on_base`); an R-multiple metric strip; rows = rank · symbol+price · sector/theme chips · sparkline · setup metric (volume percentile) · change% · quality label (Clean/Fair/Choppy/Very choppy) · note · status chip (READY/PRIME/WATCH/NEAR PIVOT); subtitle *"ideas to research, not recommendations."* Keep the subtitle verbatim.

**Data + logic already built (dormant infrastructure — connect, don't invent):**

| Source | What it gives | PIT quality |
|---|---|---|
| `data/reference/earnings_events/earnings_events.parquet` | **16,552 rows** — symbol, kind, is_financial_results, period, announced_date, `filed_at` (broadcast ts), **`filed_session`** (knowable-session — post-close filings roll to next session), source_url, subject, primary_flag, event_id | ✅ timestamp-aware |
| `data/reference/announcements/date=* ` | 187 date partitions 2026-01-13→09-16, `first_seen_at` per record | ✅ |
| `SatMaps/design/data/ep_earnings.jsonl` | **1,985 filings** (2026-07-01→09-21) with post-earnings tracking: `post_earnings_gap_pct`, `ed_low/ed_high`, **`ed_low_broken`**, `gap_status_label` (continued/faded/reversed/recovered), `d1_candle_label`, eps/rev yoy | ✅ filing_day |
| chartsmaze `ep-listed` (255) · `scanner__earnings-gap-up` (899) · `scanner__gap-up` (156) · `order-wins` (1,102 w/ subject+ai_note) | event snapshots per date | ✅ available_at |
| `data/market/reference/listing_calendar.parquet` (+ `listing_calendar/`) | listing facts (E-1 landed) | ✅ |
| `data/reference/ipo_context/ipo_context_*.jsonl` | issue size/price, fresh/OFS split, listing open/premium, `available_at` | ✅ |
| chartsmaze `scanner__past-ipo-listings` (3,509) · `scanner__ipo-setups` (1,546) | listing dates; IPO-setup pattern payloads | ✅ available_at |
| `unidesk/research/ipo_geometry.py` | frozen boundaries: `shallow_max_pct=20`, `BOTTOM_CARVING >35`, depth×duration matrix, `freely_traded_sessions`, `base_geometry` | pure fn |
| `unidesk/research/ipo_ep.py` | §47 cohort labeler: `IPO_BASE_ONLY · IPO_BASE_PLUS_EP · DEEP_IPO_PLUS_EP · SHALLOW_IPO_PLUS_EP · ISOLATED_EP · THEME_CONFIRMED_EP` (theme = context, never a gate) | pure fn |
| `data/reference/theme_state/session=*` | theme state joined for THEME_CONFIRMED_EP | ✅ |
| `manas_os/scanner/ep_quality.py` | burst-nature + location doctrine (EP vs SIP) | pure fn |
| `SatMaps/catalysed_ep_results.json` | graded EP archive (15,852 graded) — stats strip source | research |

## 2. The screen — layout (pixel paperwork grammar)

New screen `EVENTS`, reachable from the desk nav + keyboard (`E`). 1280px boxed stage, 8px mono, ivory, radius 0, no color-only cues.

```
┌ EVENTS ──────────────────────────────────────────────────────────────┐
│ [ALL 41] [EP 17] [IPO BASE 10] [EP×IPO 6] [ORDER 8]     wire · 09-18 │
├────────────────────────────────┬─────────────────────────────────────┤
│ EP — CATALYST TICKETS (17)     │ IPO — LISTING CLOCK (10)            │
│ ┌────────────────────────────┐ │ ┌─────────────────────────────────┐ │
│ │ BAFNAPH · ₹317.20 · EARN   │ │ │ WAKEFIT · ₹155.13 · listed +34  │ │
│ │ day0 08-11 · +27 sess      │ │ │ base 22 sess · shallow 12%      │ │
│ │ gap −1.7% · ED lo 273.75   │ │ │ quiet-vol top 5% · +3.1% piv    │ │
│ │ BROKE ED low · continued   │ │ │ AT PIVOT · [IPO_BASE]           │ │
│ │ [IPO_BASE+EP] [THEME ok]   │ │ │ W   A   S                       │ │
│ │ W   A   S                  │ │ └─────────────────────────────────┘ │
│ └────────────────────────────┘ │  … 9 more rows …                    │
│  … 16 more tickets …           │                                     │
├────────────────────────────────┴─────────────────────────────────────┤
│ COHORTS: IPO_BASE_ONLY 4 · IPO_BASE+EP 6 · SHALLOW+EP 2 · DEEP+EP 1  │
│          ISOLATED_EP 3 · THEME_CONFIRMED_EP 3                        │
│ R-MULTIPLE STRIP — median +0.5R · n=… · [LOW SAMPLE below MIN_N]     │
│ "ideas to research, not recommendations" · absent = omitted, no dash │
└──────────────────────────────────────────────────────────────────────┘
```

### 2.1 Ticket fields (facts only, each traced to a source above)

**EP ticket** — `SYM · px · catalyst (EARN/ORDER/POLICY) · day0 date + age in sessions · gap% · ED low/high · HELD/BROKE (text) · follow-through status · D1 candle word · cohort chips · theme state · W/A/S`
**IPO ticket** — `SYM · px · listed N sessions ago · listing premium % · base: sessions · depth % + class (SHALLOW/DEEP/BOTTOM_CARVING) · duration class · quiet-volume percentile · % to pivot · status (AT PIVOT / NEAR / WATCH — facts, not scores) · W/A/S`

### 2.2 Interactions (same grammar as the rest of the desk)

- `Enter` on a ticket → opens the **dossier** (Name screen) for that symbol — chart + T2 as-is.
- `W` / `A` / `S` — same stamps; **ACT stays behind the ENTRY+EXIT sheet gate** (one decision grammar, no exceptions).
- Tabs are stamped paper filters; counts are live from the store; zero = shown as 0, never hidden.
- **Confluence sort** (tradl.in review, 2026-09-20): tickets carry `N of M detectors` — the auditable `detectorHits` list (which detector families fired). A fact like any other column, sortable; never a score. Source: `design/REVIEW_DISCOVERY_TRADL_20260920.md`.
- No new commands, no urgency timers: **event age is a fact, not a deadline.**

### 2.3 Hard rules (inherited, non-negotiable)

- "Ideas to research, not recommendations" footer stays.
- Stats honesty (spec §68/§86): no average below `MIN_N` (LOW_SAMPLE, denominator shown); third-party fields (verdict/tone/quality) keep their provenance; absent → omitted-with-reason, never a placeholder.
- No P&L, no confetti, no risk-as-reward; nothing here is a trigger.
- Chart additions for this phase: **only** the anchored AVWAP (§2.4, approved 2026-09-20). MAs / AVWAP / base annotations + RMV tags remain the full chart scope; nothing else is plotted.

### 2.4 Anchored AVWAP — APPROVED (owner, 2026-09-20)

Follows the v1 `chart_tv.js` rule exactly (that rule **is** the finetune). Precedence, first match wins:

1. **EP catalyst** — anchor = the EP's *reacting session*: `filing_day` when `timing == "Before"`, else the **next trading session** (post-close filings roll forward — the E-2 handoff rule). Valid only if that session is inside the pane window. Label: `EP {quarter_label}` (e.g. `EP Q1FY27`).
2. **IPO listing day** — anchor = `listed`, only when the name is `is_ipo` **and** the date falls inside the pane window. Label: `IPO Listing`.
3. **Fallback: 40D cycle low** — the lowest low across the last 40 sessions in the store; anchor = that session. Label: `40D Low (₹{low})`. Values exist from the anchor onward; if the anchor is before the pane start, the line spans the whole pane and the chip appends `(pre-window)`.

Series: cumulative `Σ((H+L+C)/3 × V) ÷ ΣV` from the anchor index, rounded 2dp, `None` before the anchor — mirrors `calculateAVWAP` (`SatMaps/ui/js/indicators.js:21`), **computed in Python in E1, never in the UI**. Drawing (E2): dashed 1px polyline in the existing annotation ink (no new colors), an anchor glyph at the anchor bar, a chip in the 28px annotation band, and one accessible entry in the chart-events list. No back-fill, no smoothing, no second VWAP variant.

**Exactly one AVWAP is drawn (v1 parity) — the precedence above picks it, and the chart says which one you got three ways:**

| Anchor kind | Selection rule | Anchor glyph | Marker label | Band chip |
|---|---|---|---|---|
| `EP` | reacting session inside the pane window (filing_day if Before, else next session) | `○` hollow circle | `EP Q1FY27` | `AVWAP · EP Q1FY27 (08-12)` |
| `IPO` | `is_ipo` and `listed` inside the pane window (and no EP match) | `▲` triangle up | `IPO Listing` | `AVWAP · IPO Listing (03-12)` |
| `40D Low` | always available fallback — lowest low of the last 40 store sessions | `◆` diamond | `40D Low ₹273.75` | `AVWAP · 40D Low ₹273.75 (08-25)` · `(pre-window)` if the anchor is left of the pane |

Color is banned on this desk, so **shape + words** carry the differentiation (never a color-only cue). If a recent listing *also* printed an EP inside the window, `EP` wins — the fresher information event anchors the line (v1 order: :411 EP → :422 IPO → :435 low). The tooltip and the chart-events list entry state the full provenance: kind, anchor session, and (for EP) the reacting-session roll rule.

### 2.5 Institutional deals (bulk / block) — third event family (added 2026-09-20)

Disclosed, **named** transfers — complementary to reactor (the inferred tape footprint), never a substitute: reactor says *someone acted*; a deal row says **who, how much, at what price**.

- **Data (verified on disk):** chartsmaze `bulk-deals` **3,783 rows** (2026-06-29 → 09-03, 25 sessions) + `block-deals` **169 rows** (13 sessions); payload `{client, side, quantity_raw, price_raw}`, PIT `available_at`; parsers already exist (`_parse_deals`, master CSVs); NSE publishes both daily (separate files — **not inside bhavcopy**) → nightly ingest later.
- **Ticket:** `SYM · side (BUY/SELL) · value ₹Cr (qty × price) · client(s) verbatim · deal px vs CMP (premium/discount %) · date + age · cap tier`.
- **Discovery touchpoints (never standalone):** (a) `EVENTS` screen `DEALS` tab; (b) stock card / T2 footprint row `DEALS 5d: +₹321Cr (buyers) · −₹57Cr (sellers)`; (c) theme cards — deal count/value aggregate; (d) nightly ACCUM input *candidate* — display-only until ledgered.
- **Guardrails:** client names verbatim; `client_class` only from an **exact-match curated allowlist** (default `unknown`, no fuzzy matching; the distinct client-name list is emitted for owner curation); **no generated conviction prose** — "strong BUY interest" is the vendor's flavor, not ours; HFT/prop churn is never presented as accumulation; short window → no scores, no ranks.

## 3. Finetuned assets already built in the two repos — reuse ledger (do not re-derive)

Owner note (2026-09-20): a lot of finetuning went into IPO data calculation + graph plotting across SatMaps and Unidesk. Verified inventory — every item below is imported, joined or echoed as-is; **nothing is recomputed**:

| Finetuned asset | Where it lives | What it already fixes | How the board uses it |
|---|---|---|---|
| `listing_dates()` · `is_ipo` (365-day cutoff) · `listed` field | `SatMaps/build_theme_matrix.py` :165, :1858, :2261 | IPO age from real listing facts | E1 join — age in sessions fed from the listing calendar, never re-guessed |
| `IPO_BREAKOUT` / `IPO_SETUP` detectors (§4.4) | `SatMaps/build_theme_matrix.py` :1860-1885 | the IPO-base detector, finetuned on the v1 pipeline | IPO ticket `setup` chip — **no new detector** |
| **AVWAP anchoring rule**: auto-anchor to **EP catalyst date → IPO listing day → 40D cycle low** | `SatMaps/ui/js/chart_tv.js` :6, :405-448 + formula `ui/js/indicators.js:21` | the graph-plotting finetune — anchor chosen per event type | **ACTIVE — dossier AVWAP per §2.4 (approved 2026-09-20)** |
| v1 IPO family card ("IPO Base Breakouts" / "Running Breakouts", ranked, badge counts) | `SatMaps/ui/js/app.js` :1395-1521 | v1's already-good IPO presentation | board vocabulary + the fields worth surfacing |
| `ipo_geometry.py` + `run_export_ipo_geometry.py` → `ipo_geometry.json` — versioned (`ipo-geometry-v1-beea29fa`, `ipo-entries-v1-e8b7be13`): `baseType` (SHALLOW_NARROW / SHALLOW_WIDE / …), `depthPct`, `durationSessions`, entry ladder (`lowCheat`/`midCheat`), time-compression inputs | unidesk | the IPO data-calculation finetune | E1 **imports the JSON** — geometry is never recomputed here; `geometry_version` echoed in tooltips |
| `new_listings.json` + `NewListingsStrip` pattern (21-session carve-out; "not scanned, not ranked"; a row with no bars is a **named absence**) | unidesk_terminal (NL-1/NL-2) | pre-universe listings honesty | IPO wing rows for too-new names + the wording discipline |
| `IpoContextPanel` (§85 display-only · §86 absence = one named line, never placeholder rows · §77 Pro-only figures) | unidesk_terminal (N-114) | absence + mode-mapping discipline | ticket absence rule + "context only" label |
| Chhirag/TraderLion addendum tags (`SOURCE_CONVENTIONAL` / `SOURCE_CHHIRAG_OBSERVATION` / `RESEARCH_HYPOTHESIS` / `VALIDATED_PRODUCTION_RULE`) | `unidesk/design/reviews/ipo_base_chhirag_traderlion_addendum_technical_spec.md` §1 | promotion discipline: **only `VALIDATED_PRODUCTION_RULE` may rank or hard-filter** | the board is display-only; any later ranking needs the validated tag |
| Integration addendum path (classify as DATA/FEATURE/DETECTOR/CONTEXT/… → validate → promote only if supported) | `unidesk/design/specs/ipo_ep_tool_integration_addendum.md` §0 | stops "source says X → score → trade X" | E1/E2 acceptance rule |

Rules carried into E1/E2: import/join the finetuned detectors + geometry, never reimplement; event tickets display-only, never ranked; absences named, never zero-filled; AVWAP anchor for event names follows the existing SatMaps rule; versioned provenance echoed.

## 4. Build tasks (plan Phase 6 — after the current metrics waves)

- **E1 — data slice (Python, data-only):** `tools/build_rts_events.py` → `design/prototype/rts_events.js`. Join for the cohort first: ep_earnings ∥ earnings_events (filed_session) ∥ order-wins ∥ gap-up ∥ ep-listed ∥ listing_calendar ∥ ipo_context ∥ ipo_geometry ∥ ipo_ep cohort label ∥ theme_state. Deterministic, PIT-labelled, `available_at` respected; missing = `unavailable + reason`. Tests: `tools/test_rts_events.py`.
- **E2 — UI slice:** `modules/desk_events.js` + screen wiring in `rts_game.js`/`rts_game.html` (tabs, two wings, cohort strip, R-strip, footer); tests: `tools/test_events_board.cjs` (counts = store counts; ticket fields = store fields; ACT gated; no color-only status word; screenshot capture).
- **E3 — review + log:** parent reviews diff, reruns full gate sweep, appends MODEL_WORK_LOG.

**Coverage note (prototype):** the frozen desk is the 32-name cohort — the EVENTS board shows cohort events in-window (25/32 names have EP filings 2026-07-01→09-21; IPO wing shows recent listings regardless of cohort membership, flagged `off-cohort`). Full-universe boards arrive with the nightly pipeline (V22 era).

## 5. Pick-ups from `SPEC_IPO_EP_FOCUS_20260920.md` (claude, PROPOSED; counts verified live 2026-09-20)

Adopted (better than the original design — merged into E1/E2):
- **Wing vocabulary**: `NEW BLOOD` (IPO) · `CATALYST WATCH` (EP) — the spec's territory names become the board's wing labels. Map-territory rendering deferred (owner's eye arbitrates; board first).
- **EP wing = three bands** (replaces the single list): 1) *Reacting now* (Day 0/1, ED held/broke) · 2) *Delayed / circuit-stalled* — the payload's `EP_DELAYED` set (36 names) · 3) *Pullback / reset* — EP names retesting AVWAP/10-21EMA (the second-chance entry).
- **Evidence line per EP ticket** — catalyst text + filing date + eps/revenue growth, traced to `ep_earnings.jsonl`. Never a bare "EP" badge.
- **Golden marker** — `ipo && epCatalyst` = **11 names** (full list incl. **ALUFLUOR** in the spec's verification addendum §7); a stricter `ipo && EP-family setup` intersection = 5. Chip states which definition it uses; display-only.
- **Nightly dispatch block** — `CATALYSTS TONIGHT` (New Blood / Reacting / Delayed / Golden clauses, every clause traced; `catalyst feed N days old` when stale) **plus a changes-since-last-session clause** (entered/left HAND, new EP/IPO/deal — from the tradl.in review).
- **Port candidates (deferred, V07-gated)** — unidesk `ep_signature.py` (S_ep, honest coverage + circuit guard) and `episodic_pivot_delayed.py` (REVIEW_REQUIRED-at-birth). Logic + guards ported later; nothing calibrated here.

Corrections to the spec (now in its §7 addendum): the §0 golden list printed 10 of 11 names (ALUFLUOR missing); `DAY1_EP x3 / DELAYED_EP x2` not reproducible — the frozen payload's only EP-family setup value is `EP_DELAYED x36`; the "Float% not in any store" limit is outdated at cohort scale (`design/data/float_cohort.json` exists, 31/32 + named absence).

Where the settings live: `design/SETTINGS_TIERS_20260920.md` — three tiers: **REGULAR** (desk-wide defaults), **IPO-specific**, **EP-specific** (tuned 2026-09-20 from the 12-name mini-backtest: During→filing-day anchor, ED HELD/BROKE headline, AVWAP-retest entry, EP-day-low stop, **VOID rule** when the retest sits at/below the EP-day low, coverage guard, staleness clause). Nothing in any tier is a trigger; `EXP-EP-PULLBACK-AVWAP-V1` = INSUFFICIENT (n=12).
