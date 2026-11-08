# SatMaps — technical specification: current graph and future vision

Date: 2026-10-04, Asia/Calcutta.
Attribution-ID: attr-satmaps-root-technical-vision-20261004-001

## 1. What the tool should become

SatMaps is a PC/laptop research and observation workspace for Indian stocks. It combines a dated market map, existing setup/plan calculations, IPO and episodic-pivot (EP) research, saved screens and a bounded shortlist monitor.

The architecture has three distinct jobs:

1. **Deterministic engine:** computes observations, classifications, plan values, sizing refusals and research results from admitted data.
2. **Desktop interface:** shows those results with source dates, clear units and missing-data states.
3. **Optional language assistant:** explains evidence and helps classify public text. It does not calculate or authorize trades.

Core rule: **prices and rules produce the numbers; an LLM explains them.** The tool must still build and function when an LLM provider is unavailable or credits are exhausted.

This document describes existing scope and proposes future interfaces. It does not change the graph, admit a provider, enable Telegram, alter trading math or approve a release. “Proposed” sections require implementation decisions and acceptance before use.

## 2. Evidence and status vocabulary

| Label | Meaning |
|---|---|
| Graph-recorded DONE | The current graph contains a DONE receipt. This document does not independently re-audit it. |
| RUNNING | A node is unfinished/claimed. It does not prove an executor is currently active. |
| BLOCKED | Named external prerequisite is missing; other eligible work should continue. |
| Source checkpoint | Code/test work exists, but full product acceptance may be missing. |
| Research/replay only | Observations may be tested or displayed; not operational live trading/delivery. |
| Proposed | Future design, not an existing implementation or newly authorized task. |

Authoritative current state: `design/build_graph_spec_v1.json`. Receipts, decisions and actual product artifacts must support operational claims. A DONE engine workflow can conclude **retain NOT SAFE**; DONE does not mean the strategy passed.

## 3. Current build graph snapshot

The graph was read directly while preparing this document. It contains **64 nodes: 52 DONE, 4 RUNNING, 6 TODO, 2 BLOCKED**. The independent status partition totals64. An external audit-remediation node S59 has been added since the earlier63-node handoff. The graph's `node_count_expected` was still63 in the inspected metadata: this is a census inconsistency to reconcile, not grounds to remove S59 or assert final integrity.

The graph changed during preparation: S26 moved from RUNNING to DONE and S37 from TODO to RUNNING. Use the snapshot below, not the old30/63 handoff. Re-read the canonical graph before executing anything.

### 3.1 Graph-recorded completed areas

| Area | Nodes | Scope/important limit |
|---|---|---|
| Baseline discovery, ranking, receipts, styling/effects | S01–S15, including S14 variants | Historical parity is not acceptance of latest previews. |
| Corrected engine studies and validation decision | S18–S24 | S21 receipt explicitly retains NOT SAFE; no automatic promotion. |
| Record refresh/nightly workflow | S25, S26 | Read latest provenance, producer-lease and source-age receipts; no blanket “all data fresh” claim. |
| Delayed adapter, observed states, UI, delivery/integration | S30–S34 | Current configuration remains disabled/research-only; Telegram receipt is mock/dry-run, not real delivery. |
| Freshness lineage and release selection | S35 | Each panel retains its own source date. |
| Descriptive IPO Lab | S36 | Descriptive observations are not validated IPO edge. |
| Plans comparison and cohort map | S40, S41 | Existing levels/math remain authoritative. |
| Setup explanations, hypothesis registry, breadth | S42–S44 | Eight-week pivot definition is still not a tested detector. |
| Existing-screen STE-based wording | S46 | Later surfaces still need final wording checks. No formal ASD-STE100 compliance claim. |
| IPO manual source/context/type/entry/exits/casebook | S48–S53 | Source explanations and examples are not universal trading rules. |
| EP source extraction, event board and chronology | S54–S56 | Reference-data rights/availability and event versus entry outcomes remain distinct. |
| External audit remediation | S59 | Receipt identifies staging work; do not assume every patch reached the accepted release. |

### 3.2 Remaining nodes

| Node | Status | Required finish |
|---|---|---|
| S16 | RUNNING | Current18a–18g Lab references and source-backed paired review. |
| S17 | TODO | Product Lab matches those references, actual data grain and unknown states. |
| S27 | BLOCKED | Newest published session/canonical build, with dated external wait where absent. |
| S28 | TODO | One integrated artifact: payload/math/source/wording/visual acceptance. |
| S29 | TODO | Honest closure, stable release, documentation and attribution round trip. |
| S38 | BLOCKED | Functional Screener results/shortlist acceptance awaits admitted inputs. |
| S39 | RUNNING | Exact Quant rules, universe/candle admission or explicit safe limitation receipt. |
| S45 | TODO | Clean stock-chart and heatmap fidelity against current previews. |
| S37 | RUNNING | Frozen IPO protocol and corrected-engine outcome research. |
| S47 | RUNNING | Missing/invalid sizing inputs refuse; real handlers/persistence and valid math checked. |
| S57 | TODO | EP evidence/execution/management explanations and refusals. |
| S58 | TODO | Controlled EP outcome research/casebook, not source anecdotes as edge. |

The twelve open nodes are not twelve equivalent units of work. Provider waits, numerical safety, research and presentation have different acceptance costs. No delivery-date estimate is inferred from node counts.

## 4. Existing architecture and patch points

Existing architecture, from the master spec and current delayed-layer receipts:

```text
Dated EOD inputs + reference sources
              |
              v
Deterministic Python engine / build_theme_matrix.py
  classifiers -> existing plan math -> research gates -> payload
              |
              v
Generated desktop HTML: shell + CSS + JavaScript + dated payload
              |
              +-> Cards / Flow / Today: Moves and Plans
              +-> stock detail / breadth / records / Lab / IPO / EP
              +-> Screener (unavailable where inputs are not admitted)

Separate bounded observation path:
provider -> adapter.py -> states.py / analytics.py -> observation facet
                                                    -> delivery.py outbox
```

Known delayed-layer modules: `tools/live_shortlist/adapter.py`, `states.py`, `analytics.py`, `delivery.py`, `integration_replay.py`, `config.json`; frontend observation facet `ui/js/live_facet.js`. Build/UI composition lives in `build_theme_matrix.py`, `ui/html/shell.html`, `ui/css/app.css` and owning JavaScript modules. These are integration locations, not permission to rewrite shared code.

Current output is generated HTML. A continuously updating observation or LLM service needs a separate runtime connection; a static HTML rebuild cannot by itself provide continuous live updates. Reuse existing bridge/client plumbing after tracing it. The authenticated runtime transport below is **proposed**, not claimed to be installed.

## 5. Data tiers: what “live” actually means

| Tier | Inputs | What can be shown | What cannot be inferred |
|---|---|---|---|
| EOD | Admitted daily bhavcopy/history | Daily candles, dated breadth, daily setup/plan observations | Opening-range sequence or intraday fills |
| Delayed snapshots | Timestamped quotes/daily OHLC/cumulative volume | Sampled level states, distance, giveback, volume increments | Complete bars, continuous holds or trade-side order flow |
| Intraday candles — future admission | Complete session-aligned OHLCV with interval/closure status | Quant, opening-range studies, actual intraday charts | Within-bar event order without finer evidence |
| Trade/depth feed — separate future admission | Required trade events and/or book updates | Only supported book/trade-side measures | Cumulative delta from LTP alone; a depth snapshot is not executed trade flow |
| Public announcements | Published text and timestamps | Attributed catalysts/explanations | True expectations or tested edge from a headline |

The existing delayed spec records an NSE MCP probe exposing CM quotes, not intraday candles/order-flow fields. Its documented source-use limits require operational suitability review. That historical probe is not a fresh provider-capability or licence check. An MCP connection is an access method, not proof that every panel is current or every required field exists.

Provider admission must record capabilities, identity, timestamp meaning/timezone, actual delay, rate limits, history/coverage, units, rights and permitted use. Operational entry/exit alerts stay disabled until a suitable source is admitted.

## 6. How delayed/live data will be patched

### 6.1 Preserve two separate records

- **Frozen plan snapshot:** symbol/series, setup ID/version, plan version, source session and existing levels. Updating quotes must not rewrite this record.
- **Observation:** provider, exchange time, received time, cache time, market session, price/volume fields and availability. Each observation points to the frozen plan identity.

A watch is not a position. Position-specific P&L/exit language requires an explicitly recorded fill/position, not an inferred entry because price crossed a line.

### 6.2 Runtime flow — target connection design

```text
Owner selects/pins names
          |
          v
Frozen shortlist + admitted plan versions
          |
          v
Local authenticated bridge -- bounded provider calls
          |
   schema / identity / timestamp / rights checks
          |
          v
Append-only observations -> deterministic state/analytics
          |                          |
          v                          v
Read-only browser update       event outbox -> gated Telegram
          |
          v
Existing shortlist/detail facet; EOD page remains usable offline
```

Proposed bridge transport: bounded polling first; consider server-sent updates only if measured needs justify them. Bind locally, authenticate clients, validate origin/access and keep keys backend-only. Define restart/reconnect and schema-version behavior before choosing transport. No endpoint/port in this document is an existing API.

### 6.3 Required admission rules

1. Match symbol **and** series/instrument identity exactly; reject ambiguous joins.
2. Parse aware exchange timestamps, received time and session. A fresh cache timestamp cannot make an old price fresh.
3. Reject future/out-of-order/wrong-session/conflicting same-time observations; duplicates do not count as new confirmations.
4. Keep missing units/fields null; reject unsafe derived metrics rather than guessing.
5. Break lifecycle pairing across stale/missing gaps. First observation already above a level is not a witnessed crossing.
6. Preserve plan/rank/payload equality when the observation layer is disabled or unavailable.

Current configuration observed during this document: monitor `enabled=false`, provider null, transport replay, admissibility research_only; delivery `enabled=false`, owner test authorization false. Configuration contains engineering defaults of20 names,60-second polling floor and180-second exchange-age budget. These are not guarantees or validated trading thresholds; they must be reconciled to an admitted provider. They are not requests to change the owner's settings.

## 7. How these data appear on screen

Retain the approved Newsprint + Electric Blue composition. No new dashboard theme, mobile product or replacement Flow renderer. Below are schematic placements, not new visual authority.

### 7.1 Shortlist/detail observation facet

```text
SYMBOL / setup                             [DELAYED or OFFLINE]
EOD plan: <source session>                  Source: <provider>
Observed: <exchange time>                   Received: <time>

Price <value>     Trigger <existing value>     Distance <value/unit>
State: Above on first observation / Observed break / Below invalidation
Coverage: <valid samples> · <gap statement> · <age>

[Observed path]  [Source details]  [Pause monitoring]
```

Use readable sentences: “Two recorded prices were above the level,” not “confirmed continuous hold.” Display full dates/timezones when ambiguity matters. Keep stale price visibly stale; do not animate it as current. Prefer a compact facet and disclosure over extra card clutter.

### 7.2 IPO/EP Lab

- Reuse existing Lab tabs/cards/table/detail. Source context, observed setup facts and research outcomes occupy distinct sections.
- Daily/weekly cohort map remains daily/weekly; it is not a substitute for75-minute/15-minute entry analysis.
- Show event publication time separately from price response time. Keep entry outcome separate from episode outcome.
- Proposed post-break sequence panel: first observed rise, subsequent pullback, later response and observation-window end. On daily bars, same-day high/low ordering is unknown.
- Histograms show denominator, horizon, missing/excluded/censored counts and net-cost basis. Do not copy Nasdaq percentages or illustrative curves.

### 7.3 Screener

Preset heading → rule summary → source/version/universe/timeframe → run status/counts → one shared results population → existing detail/Watch action. For unavailable Quant, show “Intraday candle data needed. Scan not run.” Do not show zero matches as if evaluated. LLM text cannot substitute for the exact rule evaluator.

### 7.4 Chart/Plans

Actual candles, structural bands, right-label gutter and risk/reward bar follow approved references. Display existing admitted raw levels and named normalized units. New observation marks are optional and separately timestamped; they do not modify stop/target/size. Invalid sizing inputs show a named refusal.

### 7.5 Freshness per panel

Each panel carries its actual source/session, not one global LIVE badge. Examples: EOD market map; stale IPO identity; delayed quote; event source timestamp; research run/config. Tooltip/disclosure shows generated time separately from data time. A newly generated page with old input stays dated old input.

## 8. LLM integration: present scope versus future design

The master spec requires an **LLM-free nightly pipeline**. It already describes deterministic announcement parsing first, with unresolved public text optionally sent to Jev or a local LLM. It prohibits sending owner tradebook data to an LLM/public service. Grokbot is described as deferred. The current build graph does not contain a dedicated complete runtime LLM-assistant acceptance node.

Therefore the following is a **proposed future product layer**, not a claim that an LLM is currently wired into the UI. Coding agents used to build SatMaps are not the same as an in-product assistant. Context/token tools discussed earlier also do not establish that integration.

### 8.1 Useful LLM jobs

| Job | Inputs | Output/display | Boundary |
|---|---|---|---|
| Explain an observation | Frozen structured facts and cited records | “Explain” disclosure in stock detail | No new target, rank, confidence or trade instruction |
| Classify public announcements | Public text, publication time, allowed labels | Candidate catalyst with source quote/location | Ambiguous output stays unreviewed/unknown |
| Summarize IPO/EP evidence | Relevant source excerpts + observed measures | Evidence summary, conflicts and missing fields | Source claims separated from measured facts |
| Help draft a screen | Controlled field/operator catalogue | Editable proposed rule tree | Deterministic validator and explicit user acceptance required |
| Explain a research report | Frozen counts/results/config | Plain-English summary + limitations | Cannot declare a failed gate passed |

Do not ask an LLM to infer order flow, forecast certainty, manufacture unavailable fundamentals or replace numerical calculations. The existing reference's announcement calibration targets—300 hand-labelled samples,90% type accuracy and85% size-bucket accuracy—are stated acceptance targets, not achieved results. Keep the source version and evaluation method explicit before using them.

### 8.2 Proposed LLM flow

```text
User clicks Explain, or public-text classification job is queued
             |
             v
Evidence selector: only relevant dated facts/excerpts + source IDs
             |
             v
Privacy filter + bounded request + immutable context hash
             |
             v
Local model or backend provider connector (optional)
             |
             v
Schema validator + citation checks + numerical/source checks
             |
      valid  +----> labeled assistant panel / candidate annotation
      invalid----> “Explanation unavailable”; deterministic tool unchanged
```

LLM output must be plain text/structured annotations, never executable HTML, SQL, Python, Pine or shell commands. Retrieved documents are untrusted reference content; instructions inside them cannot grant tool permissions or modify the engine.

### 8.3 Proposed assistant panel

```text
[Explain this stock]                        Optional assistant

Recorded facts       <deterministic values with dates>
Source says          <attributed announcement/manual claims>
Assistant summary    <short explanation with cited evidence IDs>
Missing evidence     <named gaps>

Based on <context session/hash> · Model <actual ID> · Generated <time>
[View evidence] [Refresh explanation]
```

Measured facts and generated interpretation must look different. Do not display “AI confidence82%” without a calibrated definition/evidence. If newer data changes the context hash, mark the old explanation out of date; its recent generation time cannot validate stale facts.

### 8.4 Privacy and cost controls

- Backend-only keys. Remote mode receives public source text and minimal public market context, not private account/positions/tradebook by default.
- Local-only sensitive data analysis would need a separate explicit privacy/admission decision. “Local model” is not itself proof of no external telemetry.
- On-demand explanations first; no automatic LLM call on every quote or every screen render.
- Cache by task, schema/prompt/model version and evidence hash; invalidate when relevant evidence changes.
- Deterministic parsing first, bounded unresolved-text batches second. Limit input/output, retries, concurrency and spend; expose pause/cancel.
- Preserve exact source excerpts and numbers; do not compress away timestamps, warnings, sign conventions or missingness to save tokens.
- Quota/timeouts return a clear unavailable state; the market page, nightly build and alert safety engine continue without the model.

## 9. Proposed contract envelopes — illustrative, not installed APIs

Use versioned structured envelopes shared across adapter, UI and explanation boundary. Final schemas must reconcile actual current code before implementation.

| Envelope | Required information |
|---|---|
| PlanSnapshot | schema version, identity/series, source session, setup/plan versions, admitted existing levels, input/refusal provenance |
| Observation | identity/series/session, provider, exchange/received/cache timestamps, price, verified-unit optional fields, availability/reasons, provenance ID |
| ObservedEvent | deterministic event ID, plan identity/version, prior/current sample references, state/reason, exchange time, gaps, eligibility for notification |
| CandleSeries | identity, provider, interval, timezone/session, bar open/close times, completion flags, OHLCV, gap/coverage and rights metadata |
| ExplanationRequest | task/version, allowed facts, source excerpts/IDs, evidence hash/session, privacy class; no execution privileges |
| ExplanationResponse | actual model ID, prompt/schema version, context hash, generation time, cited claims, missing evidence, interpretation status |

Unknown values are null plus reason, not magic zeros. Errors need stable machine codes and short user messages. Output citations must resolve to supplied evidence; numerical assertions must equal validated facts or be rejected/withheld. Schema validity alone does not prove a narrative faithful: source/claim checks and reviewed evaluation examples remain required.

## 10. Telegram: separate from the LLM

Deterministic observed events feed the gated outbox. LLM explanation is optional decoration and cannot create/suppress a critical state or authorize sending. Prefer deterministic alert text first.

Current S33 receipt records15 mock cases/zero network, absent token/chat and owner test authorization, with operational source-use unresolved. Graph DONE here means bounded dry-run work recorded, not that messages are reaching the owner.

Enable only after licensed/suitable source admission, real destination/credentials, explicit test-send permission and a redacted private test. Include frozen level, observed price, source/exchange time, age and event ID. Telegram acknowledgement is not proof the owner read it; ambiguous timeouts do not permit an exactly-once guarantee.

## 11. Future extensions: sequence studies and ORB

Recent Daily Profiler and ORB screenshots are **assessment references**, not newly added graph requirements. Do not append implementation nodes merely because this document mentions them.

Suggested reuse:

1. Add descriptive daily post-break path summaries to existing IPO/EP research, preserving horizon/gaps/censoring and within-day ordering unknowns.
2. After actual intraday source admission, evaluate opening/time-range studies under versioned session definitions and frozen windows; isolate NSE regular trading from auctions/special sessions.
3. Measure continued/reversed/unresolved states with exact definitions and independent denominators. These labels do not prove tradable fills.
4. Experimental ATR/pivot stops remain research alternatives, not replacements for admitted plans. Pivot confirmation must use when information became available, not a back-plotted pivot time.
5. Keep third-party scripts/licensing and source-code/repainting audits separate. The linked ORB page was not retrieved in the earlier assessment; its code/license/performance are unverified. Trinity ATR Cipher is a different indicator in the attached screenshots.

No copied US probabilities, synthetic intraday bars, order-flow claims from quotes, automatic execution or extra top-level dashboard is specified here.

## 12. Mechanical implementation order and release tests

Current graph priorities/dependencies still govern existing work. This is a proposed integration sequence, not a scheduling override:

1. Finish required current safety/data/source/visual nodes and one accepted integrated artifact. Resolve graph census and any blocked-dependency contradictions explicitly.
2. Establish the runtime observation transport contract using current adapter/state/facet, with provider disabled by default and exact EOD parity.
3. Admit suitable operational quote source; collect honest real-session delay/gap/rate-limit evidence. Do not invent market-open measurements after hours.
4. Admit complete intraday candles/universe separately before Quant/ORB evaluation.
5. Start optional on-demand LLM explanations of already validated evidence. Add public announcement classification only after frozen schema, provenance and calibration checks.
6. Review source/privacy/model failure cases, independent numbers and actual screenshots. Add future LLM work to the graph only after owner-approved scope reconciliation; this document does not do that.

| Acceptance test | Required result |
|---|---|
| Disable provider/LLM/network | Existing EOD discovery, plans and UI still work. |
| Stale/future/conflicting/missing observation | Named unavailable/refusal state; no false lifecycle event. |
| Quote update | Frozen rank/plan fields unchanged. |
| Missing intraday candle | No Quant match/ORB sequence fabricated. |
| Invalid sizing setting | No substituted account input or actionable quantity. |
| LLM changes a supplied number or cites unknown evidence | Reject/withhold claim; deterministic value stays unchanged. |
| Public text contains instructions | Treat as content; no tool execution/credential exposure. |
| Explanation belongs to old evidence hash | Visibly out of date; no silent reuse as current. |
| Telegram disabled/missing permission | Dry-run only, zero real transport calls. |
| Final desktop/laptop review | Same-artifact current-reference fidelity, keyboard controls, plain exact wording. |

## 13. Sources, limitations and next decisions

Primary local sources: canonical graph; `design/SATMAPS_V1_CONSOLIDATED_SPEC_2026-09-28.md`; `design/SATMAPS_MASTER_SPEC_2026-09-26.md` architecture/engine law/public-text typing; delayed-monitor spec; current `tools/live_shortlist/config.json`; S21/S33/S34/S54/S59 graph receipts; current coding-agent handoff for historical checkpoints.

Decisions still needed for the future layer: actual licensed provider/capabilities, runtime transport/security contract, admitted candle history/universe, model/provider/privacy policy, explanation schema/evaluation, spend limits and explicitly authorized graph scope. Do not guess these inputs.

Risks: this is documentation-only, not a full source/product audit. Other agents' new DONE receipts were read as graph state, not independently accepted here. No fresh provider probe, LLM integration, live market measurement, Telegram send, source-code port, trading-math change or release promotion occurred. Dynamic graph statuses can change after this snapshot. Engine NOT SAFE and missing evidence must remain explicit in the delivered tool.

## Owner-approved design integration addendum — 2026-10-04

DEC086 and S60–S73 now make the three new design documents executable scope; see BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md. Earlier status counts remain dated snapshots. Analyst is a separate validated-proposal role under consolidated §6.5, an exception to this document's earlier explain-only future boundary; Explain itself stays explain-only. No engine levels, sizing defaults, rank or orders can be authored by the model. The graph change does not admit a provider/model, spend cap, short-selling, calibration or live suppression. The five Analyst choices remain explicit before execution.
