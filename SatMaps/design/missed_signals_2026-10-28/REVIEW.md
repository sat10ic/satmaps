# Why SatMaps missed or buried the 27 October moves

Attribution-ID: attr-satmaps-missed-signals-review-20261028-001

Review completed on client date 28 October 2026. Comparison explicitly confirmed by the owner: **26 October scan → 27 October session**. Owner's focused cases: ACUTAAS, BBL, ONESOURCE, ATHERENERG (exchange ticker), LTTS.

## Assessment

**Certain:** There were observable clues before several of these moves. The tool's discovery and promotion paths did not consistently bring those clues together. Its present architecture answers a narrower question—whether a stock fits an approved setup—more reliably than it answers the owner's actual question: what is changing, where is unusual participation appearing, and which names deserve attention before or during an expansion?

There are four distinct failures: missed pre-event attention, hard discovery exclusions, delayed recognition of intraday earnings bursts, and misleading research coverage. These need different corrections. Adding another conjunctive score or another large parameter search would not resolve the missing connections.

**Certain:** It would also be inaccurate to say all five were completely undetected. ATHERENERG was in the archived archetype and in-play lists. LTTS was on the older EP screen. The failure includes surfacing, prioritization, inconsistent definitions and timing, alongside actual candidate omissions.

## Evidence and limits

1. Preserved the existing 27-Oct JSON outputs, source hashes, 26/27 historical snapshots and actual 26-Oct candidate archive before analysis. See `before/manifest.json`.
2. Used the existing completed 27-Oct bhavcopy and Chartforge daily store; a full refresh was unnecessary. A full refresh can send notifications, so it was not invoked for already-current data.
3. Compared the actual 26-Oct symbol archive with 27-Oct returns. The archive was generated at 01:31 IST on 27-Oct, before that cash session. It records membership, **not** an entry, rank, status, trigger, exclusion ledger or proof that the user saw a name.
4. Reconstructed 26-Oct features with the current canonical code and all price/volume history capped at 26-Oct. This is a reconstruction, not an archived prediction. Current share-count, market-cap and float fields were excluded from the evidentiary feature set because their historical availability was not established. `prior_signals_cases.json` and `reconstructed_26_features.json` preserve the results.
5. Independently recomputed named-stock returns from exchange CSVs using Decimal arithmetic, separately from the Chartforge/pandas calculation. See `independent_exchange_checks.json`.
6. Reproduced two research-extractor failures in a synthetic eligible earnings case. No large strategy study or intraday replay was run.

The source tree and one live audit output changed during this investigation; this review uses preserved artifacts and `source_manifest.json`. Current browser inspection failed at browser attachment, so source/output evidence is distinguished from visual acceptance of today's live page.

## The five stocks

| Stock | 26-Oct evidence | Actual location / first exclusion | 27-Oct close-to-close move | Diagnosis |
|---|---|---|---:|---|
| **ACUTAAS** | +6.73%; pocket pivot; reconstructed footprint ACCUMULATION; close location 0.93; delivery-value z 3.40. Results meeting for 27-Oct was intimated on 22-Oct. | Absent from all three archived candidate buckets. Reconstructed RS5 98.5: strong recent acceleration, rather than the weak RS5 required by the leader-pullback engine. No current-quarter results filing existed yet on 26-Oct. | **+13.27%** | Clear missed attention case: participation + strength + scheduled catalyst were available, but no pre-event discovery route combined them. |
| **BBL** | Inside day; 4 pocket pivots over 20 sessions; results meeting for 27-Oct already intimated on 24-Sep. These observations did not establish a directional forecast. | Absent from archived candidate buckets. The new EP engine rejects the 27-Oct reaction as `illiquid`: prior median turnover about ₹6.0Cr versus its ₹20Cr floor. | **+14.65%** | Known-event/compression watch was missing; a trade-capacity threshold also prevents the reaction entering the specialist discovery output. |
| **ONESOURCE** | +4.74%; close location 0.91; results meeting for 27-Oct intimated on 21-Oct. Reconstructed RS63 33.4 and RS5 89.4. No pocket pivot and SAS10=0: do not invent a strong pre-existing accumulation score. | Absent from archived candidate buckets and reconstructed 26-Oct EP output. Actual results filed **27-Oct at 10:07:54 IST**. New engine recognizes the reaction as `DEP_BURST`, then WATCH, with no Day-1 trigger. | **+13.78%** | Could have been on a known-event/early-strength watch beforehand; actual earnings reaction required intraday monitoring. Current policy defers the burst until digestion. |
| **ATHERENERG** | **+14.13% on 26-Oct**; pocket pivot; close location 0.83; RVOL20 3.09; results filed during that session. | **Present** in the archived archetype and in-play lists. New engine classifies it as Day-1 `DEP_BURST`, rather than a qualifying gap EP. On 27-Oct it is STALK: price holds VWAP1 but volume has not dried and no inside-day/NR4 flag exists. | **+6.29%** | Detected, but routed to a policy that waits for a quiet flag. A continuation attention case was treated principally as an unfinished delayed entry. |
| **LTTS** | Older EP screen detected the **21-Oct earnings gap**: +10.7%, about 98.2× its prior-50-day volume baseline. On 26-Oct that screen still calls it actionable/Pulled back; the stock itself rose +3.20% that day. | Absent from the newer archived buckets. Canonical new-engine diagnostic stops at `illiquid`: ₹18.5Cr pre-event median versus ₹20Cr minimum. | **+3.43%** | Cross-engine mismatch: the EP screen accepts a ₹1Cr liquidity floor, while the newer EP/dEP engine uses ₹20Cr. This is the first exclusion, not proof that removing it would make every subsequent setup check pass. |

Sources: `five_ep_diagnostics_26.jsonl`, `five_ep_diagnostics_27.jsonl`, `focused_five_cases.json`, preserved archetypes/in-play outputs, reconstructed EP output, raw announcement feed and the exchange checks. RS percentiles in the table use the feature universe; the LP engine ranks a different eligible population, so these are not presented as exact LP percentile diagnostics.

### What was available before the move versus after it

ACUTAAS, BBL and ONESOURCE had **known results dates**, not known positive results, on 26-Oct. ACUTAAS and ONESOURCE additionally showed price strength. This is sufficient evidence for an explicit catalyst watch with conditional triggers; it does not justify labeling a favorable earnings surprise as known beforehand.

The 27-Oct filings were during the session: ONESOURCE at 10:07, ACUTAAS at 12:50, BBL at 14:01 according to the saved feed. The normal build ran around 19:00. Describing a 3:20pm confirmation inside a nightly builder does not make it an operational intraday scanner.

The code explicitly defers intraday ORB/VWAP filters (`web/tools/archetypes.py:25-26`). Dhan supports minute candles and a live market feed, so the data capability exists; using it for an actual event-reaction detector requires a connected runtime and timestamped decisions. The API's existence alone does not establish that this detector is running. Sources: [Dhan historical data](https://dhanhq.co/docs/v2/historical-data/) and [Dhan live feed](https://dhanhq.co/docs/v2/live-market-feed/).

## Why the architecture produces this result

### 1. Qualification precedes discovery

The LP selector requires RS63≥70, RS5≤50 and a close above a rising SMA50 (`web/tools/snipes.py:676-678`). Strong recent movers can fail by design. These are legitimate pullback-family conditions, but they are not a sufficient market-wide discovery engine.

The new EP family independently imposes ₹20Cr median turnover (`web/tools/archetypes.py:64`), while the older EP tab uses ₹1Cr (`web/tools/build_ep.py:16`). `classify_day1` returns no candidate on a failed liquidity check. Thus the UI cannot express “interesting event, smaller capacity” through that specialist path. BBL and LTTS demonstrate the consequence.

The actual archive had 207 unique names, including 14 snipes and 177 archetype symbols. Therefore “no viable setups” cannot be read as “no candidates existed.” Current ACT also depends on a global PROVEN registry gate (`registry.py:130-135`); current LP is UNPROVEN. Evidence status, pattern readiness, attention priority and trade authorization are being compressed into the apparent absence of opportunities.

### 2. Existing inputs do not form an independent early-signal queue

`in_play.py` builds an `eventsAhead` array from dated board-meeting announcements. `event_guard.py` applies event chips to names already present in setup/archetype lists. The COMMAND in-play panel consumes news rows, and the frontend has no direct `eventsAhead` display path. This prevents an upcoming earnings calendar from independently recruiting ACUTAAS, BBL or ONESOURCE into the user's attention list.

SAS10, pocket pivots, NR7, inside days and delivery/late-strength measures are already calculated. SAS10 is emitted in `features.json`, but has no frontend consumer in the inspected tree. Its mere implementation is not delivery of an accumulation-discovery workflow.

The reconstructed 26-Oct feature universe contained 1,533 names, 84 current pocket pivots, 164 NR7 bars and 390 inside days. These signs are common enough that “a sign exists” cannot itself mean “high confidence.” SAS10≥2 selected only seven names; none belonged to this day's +5% mover cohort. That one-day observation does not validate or invalidate SAS10, but it directly argues against promising that another strict accumulation gate will solve these misses.

### 3. The existing missed-mover audit overstates what it measures

Across the broad, explicitly defined +5%/₹1Cr cohort, 135 EQ names rose on 27-Oct. Only 24 appeared in any of the archived buckets; 6 of the top 30 did. All top-30 return calculations matched the exchange CSV by the independent route. These are **membership coverage counts**, not trade recall or profitability.

The standalone `top_movers_audit.py` has a narrower ₹10Cr/2,000-trade filter, calls any archived membership CAUGHT, and labels even same-session filings under OVERNIGHT_NEWS_SHOCK (`:545-580`). Its reasoning can therefore credit a broken WATCH candidate as a catch or treat a 10:07 filing as an overnight explanation. Its thresholds also remove some of the small names whose discovery the owner wants assessed. The original preserved audit was as-of 26-Oct; another producer wrote a 27-Oct audit during this investigation. Neither file repairs the measurement semantics above.

## Research claims: two confirmed defects

**Certain:** The Phase D saved dataset contains **zero EP/dEP/DEP cases**. Its family axis contains LP, UR, SNAPBACK and BREAKOUT_CTRL. This is a coverage failure, not a negative EP result.

1. `tools/testlab/study_phase_d.py:300-301` passes the tuple returned by `day1_anchors` directly into `classify_day1`, which expects the anchors dictionary. The call raises TypeError.
2. After unpacking that return, the synthetic state has an empty `inv` dictionary; `build_event_candidate` reads missing `crap/dump/vwap2/l1` flags and raises KeyError.

Both are inside `except Exception: pass` (`:316-317`). The saved fixture `repro_dep_extraction.py` reproduces both failures, while the correctly unpacked qualifying fixture classifies successfully. The parent reran it independently.

The prior report's +0.222R/N122 dEP result does exist in a **different** study, but only as a particular price-only dEP-B, period-A, prior-run>12% subgroup. Its relative-return interval includes zero, and the full-period result is weaker. It cannot be generalized into “Phase D verified delayed EP superiority.” See `research_trace.md` for the exact cell and intervals.

Phase D's proposal has `updates: []`. Positive descriptive subgroups did not become a deployed per-family policy. Searching 14,280 table rows and writing a positive narrative is separate from implementing and evaluating a useful discovery rule. The report's last-12-month window also overlaps its nominal holdout, so it is not independent confirmation.

## Corrective product decision

**Recommendation:** Give SatMaps an independent discovery list populated by observable changes and scheduled catalysts, then preserve setup readiness and execution constraints beside each name. A negative pooled backtest must not erase an observable event from this list.

The minimum concrete implementation is:

1. **Pre-event attention:** publish the already-built dated earnings calendar independently of LP eligibility; rank current strength/participation/compression as evidence, not earnings-direction certainty. ACUTAAS/BBL/ONESOURCE become explicit acceptance cases.
2. **Participation and continuation attention:** recruit unusual-volume/price/delivery transitions even when RS5 is hot or RS63 is below 70; retain capacity and contrary evidence. HILINFRA and ACUTAAS are missed-attention fixtures. ATHERENERG is a continuation fixture. MAHLOG's 26-Oct distribution footprint is a useful negative-evidence fixture: unusual volume must not automatically become a buy.
3. **Event reaction runtime:** connect known-event names and unexpected material filings to live candles, with a recorded first-alert time, reference price, condition to enter and condition that invalidates it. Preserve gap EP and intraday burst as separate entry hypotheses. Keep the delayed-flag path alongside them.
4. **Unified meaning:** one shared event identity and source dates across EP, dEP, in-play, cards and alerts; show liquidity capacity as measured turnover. Keep visibility, readiness, historical evidence and size eligibility distinct. LTTS must not disappear between the ₹1Cr and ₹20Cr definitions without an explicit reason.
5. **Close the measurement loop:** archive complete ranked rows and every exclusion at each decision time; evaluate attention coverage, false alerts, time to first alert, executable outcomes and probability calibration on all candidates. Repair the DEP extractor and require family coverage/error-count assertions before any study can claim to have evaluated EPs.

These are acceptance-scoped recommendations, not changes silently applied to the strategy during this review. No new predictive model, gate promotion or calibration is claimed.

## Completion and operational record

Deliverables: source-backed review, preserved inputs/hashes, 135-name mover reconciliation, focused diagnostics, causal feature reconstruction, independent exchange arithmetic and executable DEP failure fixture. Luna performed bulk preservation/reconciliation and research extraction; the parent checked raw exchange arithmetic, the saved study families, canonical five-stock diagnostics and the failure fixture.

An inspection command in the delegated work inadvertently ran the EP builder because it has no `--help` parser. Its generated 27-Oct output was restored byte-for-byte to the preserved original and the restored hash was verified. This incident and a separate concurrent audit-file update are documented in `pipeline_report_2026-10-27.md`; they were not used to manufacture a prior-day prediction.

**Risks:** This is a retrospective single-session diagnosis. Several feature values are current-code reconstructions, not immutable 26-Oct output. Archived symbol membership omits ranks/statuses and excludes the separate EP-screen list. Public filing dates establish event timing, but ingestion timestamps do not establish when SatMaps first saw every row. No intraday executable replay, full repaired Phase D rerun, calibrated upside probability or prospective trading edge was established.
