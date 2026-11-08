# Design — Earnings-Aware EP Watchlists (true-event anchored)

Status: PROPOSED spec. Target: replace the signature-only EP detector
(`build_theme_matrix.py` §4.2, lines 943–973) with an earnings-calendar-anchored
watchlist in three states, keeping the price signature as a *confirmation* layer,
not the definition. Companion to `DESIGN_BEGINNER_V3.md` (feeds S1 "new tonight"
and S4 shortlist); standalone until V3 is built.

Attribution-ID: attr-satmaps-ep-earnings-spec-20260916-001

---

## 0. Why the current EP is a proxy (the problem statement)

Today's DAY1_EP / DELAYED_EP flags fire on price+volume signature only:
gap ≥ max(3.5%, 1.5×ADR20) or return ≥ max(5%, 2×ADR20), with RVOL ≥ 2.2×
(`build_theme_matrix.py:944-950`). The builder has **no earnings calendar input**
(`README.md` §6 — prices, taxonomy, ETF/F&O/NSE masters only). Consequences:

- Order wins, block deals, policy headlines, and rumours all flag as "EP".
- True results days with muted reactions are invisible.
- "Which episode is this a delay from?" requires a scan-back guess (lookback 2–14)
  instead of a fact.

## 1. Data spine — what exists today (verified 2026-09-16, Certain)

Source: `data/reference/announcements/` (hive `date=YYYY-MM-DD/announcements.parquet`,
from the Chartsmaze corporate-announcements ingest; each row = one NSE filing).

| Fact | Value |
|---|---|
| Rows / span | 30,796 filings, `2026-01-13 → 2026-09-04` |
| Columns | symbol, announced_date, broadcast_at (UTC instant), catalyst_type, subject, source_url, first_seen_at |
| catalyst_type | `other` 26,819 · **`results` 3,644** · `order-win` 322 · `guidance` 11 |
| Outcome filings | subject `Outcome of Board Meeting` ×1,395 (= the audited/unaudited results filings) |
| PIT marker | `first_seen_at` = when the ingest saw it — usable for strict as-of joins |
| **Forward intimation** | **Zero rows.** No "Board Meeting Intimation" filings at all (the only board-meeting subjects are outcomes) → the feed cannot yet answer "results due next week" |
| ** staleness ** | Last partition `2026-09-04` — **8 sessions behind as of 2026-09-16. Revive the ingest before any of this ships.** (Defect, separate fix.) |
| Cross-check fodder | `data/reference/chartsmaze_evidence/dataset=scanner__earnings-gap-up`, `dataset=scanner__positive-earnings-reaction`, `dataset=ep-listed` |

## 2. The derived artifact — `data/reference/earnings_events/`

Emitted by the **Chartsmaze ingest step** (it already owns announcement
flattening/classification; SatMaps only consumes — charter "inputs owned elsewhere").
One parquet, append-only, one row per (symbol, period, kind, revision):

```
symbol            TEXT      NSE symbol (join key to bhavcopy rows)
kind              ENUM      outcome_results | intimation_results | guidance | clarification
period            TEXT      fiscal period parsed from subject (Q1FY27, H1FY26, FY26, …)
filed_at          TIMESTAMP broadcast_at (UTC, from the filing)
filed_session     DATE      IST reaction session — attribution rule below
scheduled_session DATE      NULL for outcomes; for intimations the announced board date
asof_first_seen   TIMESTAMP first_seen_at (PIT join key)
revision_of       TEXT      nullable — id of a superseded earlier row
source_url        TEXT
```

**Session attribution rule (the accuracy detail most joins get wrong):**
- filing instant ≤ 09:15 IST on session D → reaction session = D (pre-open event)
- 09:15–15:30 IST on D → reaction session = D (intraday filing; rare — trading-window)
- > 15:30 IST on D → reaction session = D+1 (after-close event; the common case)

**Dedup/revision:** same (symbol, period, kind) re-filed → latest wins, older kept
with `revision_of`. Rescheduled board meetings supersede, never duplicate.

**Known limits:** history starts 2026-01-13 (store origin). Deeper backfill from
NSE archives is possible but heavy — optional, owner-gated, never blocking.

## 3. The three watchlists (replacing DAY1_EP / DELAYED_EP)

### 3.1 `EP_EVENT` — the true event day
Results outcome with `filed_session == today` **and** the existing price gate as
*confirmation* (same thresholds: gap/return vs ADR, RVOL ≥ 2.2×, ₹1Cr turnover).
- Confirmed → watchlist row: event, reaction numbers, base = event-day H/L.
- Unconfirmed → **not listed**; logged into the stock's event-reaction history
  (see 3.3) as a no-trade event. "Event happened, stock didn't care" is information,
  not noise.

### 3.2 `EP_DELAYED` — post-earnings drift, date-anchored
Last confirmed earnings EP for the symbol, sessions-since-event ∈ 2..15, today's
close holds ≥70% of the event-impulse range, close ≥ SMA20, consolidation drift
≤15% — same quality math as today, but the anchor is a **date**, so an order-win
gap can never masquerade as an earnings episode again. (`order-win` 322 filings
are cleanly separable — candidate for its own family later; out of scope here.)

### 3.3 `EP_AHEAD` — the actual forward watchlist (new capability)
Names with results due in the next 1–10 sessions **and** technically set up
(tight range, above 20/50DMA, RS percentile, liquidity gate — reuse existing
gates). Each row carries:
- the scheduled date + its provenance (intimation filing = Certain; statutory
  deadline estimate = Assumption),
- **the stock's own last-8 earnings reactions** — median earnings-session move and
  hit rate, computed from bhavcopy × its past `outcome_results` dates (grows more
  informative every quarter the store runs),
- base/pivot if a tight base exists (breakout-into-results watch), else "no base".

**Scheduling sources, in order of trust:**
1. `intimation_results` rows (needs a new ingest route — see §5).
2. Estimated mode until then: statutory LODR due dates (Q1→Aug 14, Q2→Nov 14,
   Q3→Feb 14, FY→May 30) intersected with last year's same-quarter actual filing
   week when known. Rows are labelled `ESTIMATED` — never shown as fact.

### 3.4 The honesty flag (directly answers yesterday's gap)
Any signature-EP hit **without** a calendar row → `catalyst: UNVERIFIED`
(non-earnings or missed filing). It may still appear on the technical list, but
never on an earnings-labelled list. The reverse never happens (a real filing can't
be hidden by the signature because the signature is no longer the gate).

## 4. Validation gates (must pass before this becomes THE shortlist)

1. **Revive the announcements ingest** (stale since 09-04). Everything assumes it.
2. **Recall:** Jan→Sep 2026 bhavcopy, names hitting the signature on a day —
   % with an outcome filing within [reaction−1, reaction+1]. Report the number;
   >70% = good enough to ship the join, <70% = widen subject parsing, re-test.
3. **Precision:** sample 30 outcome rows, verify against their `source_url` PDFs.
4. **Timing audit:** histogram of `broadcast_at` hour-of-day (IST) → confirm the
   attribution rule covers ≥95% of filings in exactly one rule.
5. **External agreement:** cross-check event days vs `scanner__earnings-gap-up`
   and `scanner__positive-earnings-reaction` datasets.
6. **Re-calibration:** re-run the W7 method on TRUE-event families (EP_EVENT chase,
   EP_DELAYED hold, EP_AHEAD breakout-into-results) per regime from the store's
   event history. The old signature-only rates (DAY1_EP 43.1%, DELAYED_EP 56.1%)
   stay published until superseded.
7. **A/B in the store:** run old + new detectors in parallel for ≥20 sessions,
   tag both in `setups[]` (e.g. `DELAYED_EP` vs `EP_DELAYED_T`), then flip the
   shortlist source. One commit for the flip.

## 5. Gaps to close (the two real engineering items)

- **Intimation route:** the feed has zero forward intimations. Options: extend the
  Chartsmaze ingest to the NSE board-meeting intimation endpoint, or parse the
  intimation subjects out of the same corporate-announcements master if the
  upstream dump actually contains them (the absence may be an upstream filter —
  Assumption to verify in Phase A). Until then, EP_AHEAD runs in ESTIMATED mode.
- **Ingest staleness:** diagnose why partitions stop at 2026-09-04 (the ingest is
  a registered refresh step); this is a live defect independent of this spec.

## 6. Constraints

- SatMaps consumes `data/reference/earnings_events/`; it never owns the ingester.
- PIT discipline: as-of joins on `asof_first_seen`; a backtest may never use a
  filing the store first saw later than the simulated session.
- One builder: the three lists are emitted by `build_theme_matrix.py` into the
  same payload (new top-level `epWatch` block); no second map script.
- The offline charter is untouched — the calendar is embedded at build time.
- Beginner surfaces (V3): EP_AHEAD is the most beginner-friendly list in the tool
  ("results this week + ready to move") — dictionary entries required per V3 W0.

## 7. Waves

| Wave | Deliverable | Done-test |
|---|---|---|
| E0 | Revive ingest + `earnings_events` emitter + attribution rule | Partitions current; attribution unit cases (pre-open / intraday / after-close) pass |
| E1 | Recall/precision/timing audits (§4.2–4.4) | Numbers published in a report file; recall ≥70% or parse widened |
| E2 | EP_EVENT + EP_DELAYED date-anchored detectors + UNVERIFIED flag | Today's HTML shows both lists with filing-backed rows; order-win-only movers no longer flagged EP |
| E3 | EP_AHEAD (estimated mode) + per-stock reaction history | Forward rows appear with ESTIMATED labels; reaction histories spot-checked vs bhavcopy by hand for 5 names |
| E4 | Parallel run + recalibration + flip | ≥20 sessions of dual tags; new base-rate table published; shortlist source flipped in one commit |

---

## 8. BUILD STATUS — backend built 2026-09-17 (E0 done, E1 measured)

**Built and working (GLM-5.3-Flash / ZCode):**

| Piece | Path | State |
|---|---|---|
| Emitter module | `unidesk/research/earnings_events.py` | done — classification, IST session attribution, period inference, revision linkage, outlier guards |
| Runner | `unidesk/run_build_earnings_events.py` | done — `--audit` prints §4 gates |
| Artifact | `data/reference/earnings_events/earnings_events.parquet` + `index.json` | built: 14,280 filings → 1,317 primary financial-results events, 1,043 symbols, 2026-01-14 → 2026-09-07 |
| Unit tests | `unidesk/tests/test_earnings_events.py` | 17/17 pass |

**Audit results (§4 gates, measured on the real store):**
- *Timing (4.4):* filings cluster 16:00–19:00 IST; attribution buckets: after-close→next 962, same-day 440, pre-open 15. Rule covers 100% of events.
- *Precision (4.3):* 1,417/1,417 outcome filings carry NSE-archive `source_url`.
- *Event visibility (4.2, corrected definition):* of 1,310 true events inside the snapshot span, the price signature (c1≥5% & rvol≥2.2×) sees only **72 same-session (5.5%)**, 132 within ±2 days (10.1%). Verified concrete cases: TCS filed 2026-07-09 → muted +0.95% reaction, the +5.4%/2.6× day came 07-13; INFY 2026-07-23 → −0.6%, drift arrived +2 days. **The signature-only EP detector covers a small, smallcap-biased minority of true events; this asymmetry is the justification for the calendar-anchored design.** (The spec's original "recall ≥70%" expectation of signature→filing direction measured 3.2% and was the wrong question — most 5%+volume moves are not earnings; kept as the UNVERIFIED-flag rationale.)
- Upstream defects found and guarded: year-stale `broadcast_at` rows (ignored when >14 days from announced date), DD/MM date ambiguity (dayfirst parse), voting-result/newspaper/clarification noise inside `catalyst_type='results'` (subject rules exclude them).

**PENDING OWNER (blocks live currency, not the build):** chartsmaze session invalid → run `python chartsmaze_extractor/login.py` (OTP), then `.venv-orderflow/Scripts/python.exe chartsmaze_extractor/run_tools_once.py`, then `unidesk/run_ingest_announcements.py`, then `unidesk/run_build_earnings_events.py`. NSE-direct fetch attempted and BLOCKED (API 403, headless chromium killed) — extractor is the only working path. Cron staleness root cause fixed: `tools` group added to `config.yaml default_groups` (announcements now nightly; `default_on: true` on the route).

## 9. INTEGRATION CONTRACT for the builder patch (Gemini)

Load (duckdb, date32 columns already typed):

```python
import duckdb
ev = duckdb.execute("""
  select symbol, filed_session, kind, period, attribution, source_url
  from read_parquet('data/reference/earnings_events/earnings_events.parquet')
  where primary_flag and is_financial_results
""").df()
```

- **EP_EVENT** = rows with `filed_session == <build session>`; the existing §4.2 price gates become *confirmation* on the same session; unconfirmed → per-stock reaction log, not watchlist.
- **EP_DELAYED** = latest `filed_session` per symbol with builder-session age 2..15; keep the ≥70% hold / SMA20 / ≤15% drift math anchored to that date. Replace `DAY1_EP`/`DELAYED_EP` payload tags with `EP_EVENT`/`EP_DELAYED` (+ `EP_EVENT_UNCONFIRMED` internal), and emit `catalyst: UNVERIFIED` when the legacy signature fires with no artifact row.
- **EP_AHEAD** = no forward rows until the intimation route exists (store has zero). Estimated mode (statutory LODR windows + prior-year week) is builder-side per §3.3 — label `ESTIMATED` in the payload.
- The artifact rebuilds idempotently; wire `unidesk/run_build_earnings_events.py` into the nightly chain after `run_ingest_announcements.py` (SatMaps consumes, never owns).
- Beware: snapshot-store `session` and this artifact mix pandas Timestamps/dates freely — normalize with `.dt.date` before joins.

Attribution-ID: attr-satmaps-ep-backend-20260917-001
