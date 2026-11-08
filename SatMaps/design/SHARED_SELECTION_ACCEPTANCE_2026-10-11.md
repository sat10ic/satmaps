# Shared selection and stock/theme card review

## Implemented scope

Luna implemented one session-bound stock selection payload for Focus, current-stock cards, EP/IPO views and related advice. Quality requires known ADRMAX ≥ 6%, positive close-path efficiency ≥ 0.314 over 20–60 changes, at least three tight closes using the existing Leaders tolerance, and supported historical participation within 60 sessions. Simple Vol bullish pocket pivots and full-window HVQ63/HVY252 records supply participation. Fresh breakout/event thrusts use the preceding base for tightness. Quality precedes existing execution gates; reward:risk ranks last. Missing required inputs fail closed.

The 0.314 threshold, minimum history and recency are explicit selection policy, not validated profitability claims. HVE, HVIPO and earnings-anchored records need additional historical provenance. HVO has no verified acronym mapping in the supplied sources. EP/IPO specialist event classifications remain descriptive and separate from current-stock eligibility.

## Independent verification

- Parent ran the focused suite: 19 passed. The project check completed successfully: TypeScript and Market checks passed; panel checks passed where opened, with Today stock/theme and Setups stock cases explicitly skipped by that check.
- Parent rebuilt setups using the existing cached inputs; historical focus-log writes were redirected to a temporary file. The public current-session payload was updated. No full refresh or broker backfill was run.
- Strict JSON parsing passed. All 997 common stock plans matched the saved before snapshot exactly. Current shortlist, watch and readyAll membership obeyed shared READY/eligible; card decisions matched their stock records.
- Independent recomputation from exported chart close series matched efficiency for SYRMA (0.161073), PETRONET (0.068803) and AVADHSUGAR (0.354664).
- An independent pandas rolling-mask implementation previously matched Simple Vol flags across 7,957 seeded bar snapshots. The reviewed indicator calculation was unchanged afterward.
- Live browser checks confirmed Focus contains AVADHSUGAR alone, and SYRMA/PETRONET drawers show shared REJECTED. EP list entries expose shared status alongside event identity. IPO entries expose shared status alongside listing/setup identity. Browser navigation occasionally timed out; fresh tabs and subsequent loaded-state inspection supplied the evidence.

The session is 2026-10-09. Current raw Ready count is 76; shared Ready count is one. This is the result of the current rule policy and data, not evidence that the sole admitted stock will perform well.

## Stock card findings

| Stock | Shared decision | Principal quality failures |
|---|---|---|
| SYRMA | REJECTED | Efficiency 0.161 below 0.314; two tight closes instead of three. ADRMAX 8.17% meets the floor; historical participation exists. |
| PETRONET | REJECTED | ADRMAX 4.41% below 6%; efficiency 0.069 below 0.314; two tight closes. Historical participation exists. |

Prioritized UI improvements:

1. Put one current selection headline and failed criteria first. Display four compact evidence rows: volume participation, path efficiency, tight closes and ADRMAX. Expand event dates on demand; the current participation sentence can overwhelm the card.
2. Distinguish setup observations from current eligibility. PETRONET can display a specialist Base READY while shared selection is REJECTED; the Readings Coil role also says READY. Rename these observations so READY is reserved for a clearly specified decision.
3. Present one selected plan with named setup, entry style, target basis and session. SYRMA's legacy Edge entry-risk diagnostic shows R:R 1.3 while its preserved Setups plan uses another geometry. Multiple target models must not appear as interchangeable R:R readings.
4. Annotate volume events directly on the volume chart, expose unique participation dates and the strongest supported record, and separate current quiet volume from historical participation.
5. Use the main chart to explain the failed base/path test. Keep secondary momentum, delivery and peer plots in expandable sections. A ticker search should reveal the matching stock immediately; SYRMA currently requires opening its 77-member theme table.

## Theme card findings

The exported `public/data/today_slice.json` contains 185 themes. All lack the money-weighted `win['1D'].tw` and `win['1M'].tw` values expected by GroupCard; leader-return fields used by computeFlow are also absent. For Industrial Products and LPG/CNG/PNG/LNG Supplier, relative money-weighted return and reactor-top fields are absent while median returns, member breadth, volume ratios and surge counts exist. Live cards consequently show blank headline returns, blank relative-strength readings and unmeasured reactor dials. The no-emerging-themes result cannot be interpreted as market evidence when the required rank inputs are absent.

Priority is to restore the export/enrichment contract and display unavailable coverage honestly before adding new scores. Do not substitute median return while labelling it money-weighted.

Then improve cards with:

- Broad participation: median/equal-weight return, percentage above key averages, and improving breadth, with measured-member denominators.
- Concentration: largest contributor and top-three contribution share alongside weighted return. Rank improvement reflects relative performance; it should not be called observed money inflow without a corresponding flow measurement.
- Opportunity count: shared READY, quality-qualified WATCH, rejected and unknown members, followed by the best qualifying stocks. Theme strength alone does not qualify an individual stock.
- Comparable periods and coverage: selected-window performance, clearly fixed-window RS, data dates and missing-input reasons. Compact trend/sparkline first; one busiest-stock dial should not represent the whole theme.

These broader card and theme improvements are an assessment, not implemented redesigns. No analytical backtest was added.

## Dhan feasibility

Chartforge already supplies Dhan credential loading and NSE symbol/security-ID mapping. Parent reused those facilities for a read-only daily-history request: RELIANCE returned five matched OHLCV/timestamp entries for October 5–9, 2026, all with positive volume. Dhan access to this daily endpoint is verified for that instrument/window. Full inception coverage, corporate-action conventions and earnings dates remain unverified. No credentials were printed, no trading calls were made, and no daily broker adapter was implemented.

## Attribution

Attribution-ID: attr-satmaps-shared-selection-luna-20261011-001
Attribution-ID: attr-satmaps-shared-selection-review-20261011-001

Final UI follow-up verification is recorded below before acceptance.

## Final follow-up verification

Parent visually rechecked the IPO screen after the layout repair: shared selection appears below specialist rows, compact with expandable reasons. Specialist IPO EDGE is explicitly named separately from shared READY. The primary stock drawer now includes a session-bound AI analysis section; pending state was observed on PETRONET and AVADHSUGAR. Existing specialist verdicts and plan geometries still differ and require clearer visual hierarchy, as documented in the card-review prompt. These are not claims of complete UI harmonization.

## Structured advisor preparation and display

Luna added a separate adapter-neutral request/response contract and compact expandable stock/theme AI sections. The primary Edge stock drawer, Today StockPanel, Focus cards, and theme cards now show explicit pending/current-session state. Preparation includes canonical READY and quality-qualified WATCH plus owner review-only examples. Current input: 2026-10-09, 12 stocks, 27 groups, eight actual Chartforge images. Theme selection uses available 1M median, with missing weighted inputs disclosed; it does not fabricate emerging themes.

Import/run reject changed source payloads and changed image hashes. Chart sessions, timestamps, and files are validated; timeframe claims must cite the corresponding supplied image. Model interpretation never changes canonical selection. No actual LLM run, Hermes/OpenClaw invocation, automated chart capture, or scheduled structured generation was verified. Production refresh still has legacy advisor notes; new generation is an explicit prepare/run/import operation. Analytical quality of generated prose remains unverified.

Parent verification: 34 targeted Python tests passed, TypeScript exited 0, Vite production build exited 0. Pytest emitted a Windows temp-cleanup PermissionError (WinError 5) after all tests passed. Vite emitted existing config-loader and large-chunk warnings. Parent visually observed current-session pending sections on PETRONET, AVADHSUGAR, Industrial Products and Gas. Live completed/stale response interactions have not been visually verified; response validation is covered by tests.

Attribution-ID: attr-satmaps-structured-advisor-luna-20261011-001
