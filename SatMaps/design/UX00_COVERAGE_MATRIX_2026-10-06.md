# UX-00 — feature / indicator / control coverage matrix

Date: 2026-10-06 (Asia/Calcutta)
Attribution-ID: attr-satmaps-root-ux00-coverage-matrix-20261006-001
Status: MEASURED BASELINE — this is a census, not an acceptance

## Method

Every number below is measured from the delivered staging artifact, not assumed:

- Artifact: `views/staging/s70_analyst_briefing_20261005_orch09.html`
- Row frame: **2602 rows x 165 columns**, parsed from the payload's `cols`/`data` pair.
- Column coverage = rows carrying a non-null value / 2602.
- Theme level: **185 themes**, each publishing 53 fields.
- This is UX-00 of `design/UX_OVERHAUL_PLAN_2026-10-06.md` §8 (a work package, NOT a graph node — §8 states the plan does not mutate the graph).

## Headline

| Class | Count |
| --- | --- |
| Always present (>=95% of rows) | 92 |
| Partial (some rows) | 65 |
| Always null | 8 |

**Always-null columns (8):** `etf`, `candles`, `grpBurst`, `ipoBase`, `caSuspect`, `themePersist`, `subIndustryRankPersist`, `trans`

`etf`, `candles`, `grpBurst`, `ipoBase`, `caSuspect`, `themePersist`, `subIndustryRankPersist`, `trans`
carry no value in this build. `candles` is expected — the chart loads candle data from a
separate frame — but that must be verified at the consumer, not assumed. `caSuspect` and
`ipoBase` being empty means no UI may present them as measured.

## Audit-critical metrics: producer -> unit -> UI home -> missing state

| Metric | Non-null | % | Producer field | Verified UI home | Status |
| --- | ---: | ---: | --- | --- | --- |
| `reactor` | 2217 | 85.2% | row col | ui/js/card.js scStatsHtml/reactor chips; drawer d-reactor + d-reactor-strip | FIXED CARD-02: history host added; absent history now says so |
| `reactorHist` | 78 | 3.0% | row col | drawer d-reactor-strip | FIXED CARD-02: was written into an id the shell never defined |
| `reactorDir` | 79 | 3.0% | row col | drawer d-reactor-strip chips | FIXED CARD-02 |
| `accum` | 4 | 0.2% | row col | drawer G58 accumulation chip | FIXED CARD-02 (shares the same host) |
| `adr20` | 2561 | 98.4% | row col | card.js scStatsHtml ADR stat; drawer d-adr; card ruler | ok |
| `atrp20` | 2569 | 98.7% | row col | card.js scStatsHtml (fallback only) | FIXED CARD-07: no longer labelled ADR; labelled ATR 20-day of price |
| `atrp14` | 2569 | 98.7% | row col | card.js/indicators.js | distinct from atrp20 - not interchangeable |
| `above50` | 2602 | 100.0% | row col | breadth_command.js sector strip; universe ABOVE 50 DMA panel | per-SECTOR share exists (sectorAbove50); no per-theme equivalent |
| `dist52Hi` | 2061 | 79.2% | row col | drawer 52W Range / Dist 52W High | ok |
| `dist52Lo` | 2061 | 79.2% | row col | drawer 52W Range | ok |
| `stage` | 2294 | 88.2% | row col | card.js traffic light B; plan bands | ok |
| `setups` | 1129 | 43.4% | row col | card.js setup chips + scFamilyKey glyph | FIXED CARD-04: structure tags no longer become EP |
| `planFamily` | 1087 | 41.8% | row col | card.js scFamilyKey | FIXED CARD-04 |
| `rs63Pctile` | 2325 | 89.4% | row col | card.js scStatsHtml RS63 | ok |
| `entryStyle` | 1083 | 41.6% | row col | drawer plan; card geometry row | ok |
| `epEvent` | 1943 | 74.7% | row col | lab.js EP event board | F-02 fixed: AFTER NEWS now conditional |
| `epCatalyst` | 27 | 1.0% | row col | lab.js EP board | ok |
| `ipoIdentityState` | 116 | 4.5% | row col | screener/IPO Lab identity line | ok |
| `circuit` | 2602 | 100.0% | row col | drawer Circuit State row | A06 fixed earlier: renders "Not known" not NONE (Safe) |
| `rvol20` | 2562 | 98.5% | row col | see coverage census | ok |
| `adtvCr` | 2562 | 98.5% | row col | see coverage census | ok |
| `qScore` | 2602 | 100.0% | row col | see coverage census | ok |
| `candles` | 0 | 0.0% | row col | ALWAYS NULL in row frame | chart candles load from a separate frame - verify consumer |

## Repairs this census already forced

These were defects where a metric was computed but unreachable, or reachable but mislabelled.
Each is fixed in source with a regression; none changes engine arithmetic.

| ID | Defect | Evidence | Fix |
| --- | --- | --- | --- |
| CARD-01 | `adrmax` published by the builder, written by app.js, but its only element sat inside a `display:none; aria-hidden` compat block | audit pixel+source; shell.html hook | visible drawer row `d-adrmax-visible`, labelled a range-expansion THRESHOLD, null -> `unavailable` |
| CARD-02 | `reactorHist` history painted into `d-reactor-strip`, an id absent from the shell, so `if (rStrip)` always skipped | grep: 0 shell hits | host added; absent history now states `no past activity sessions recorded for this name` instead of vanishing |
| CARD-04 | `scFamilyKey` mapped FLAT_BASE, BASE_ON_BASE, HVC and REACTOR to `EP`, asserting a news event the row never carried | executed the real function: FLAT_BASE->EP etc. | EP requires explicit event evidence; BASE / VCP / ACT are their own keys with own labels and CSS |
| CARD-07 | `adr20` missing -> silently substituted `atrp20` and still printed `average daily range` | producer read: `atrp20` = ATR(20) % of price | true ADR labelled ADR; ATR stand-in labelled `ATR n% (20-day, of price)` |
| F-01 | Ready/Almost/Not-tradeable tested `lv.refused`; `levels.js` never returns that field, so `!lv.refused` was ALWAYS true and refused rows could not reach the refusal bucket | levels.js return shape + all other callers using `stopBand` | all three read `stopBand === "refuse"` |
| F-02 | `AFTER NEWS` emitted unconditionally, implying a filing-time anchor for a surge that has none | lab.js:2629 | branches on `model.newsMissing` -> `AFTER THE SURGE` |
| (theme card) | `b 0% breadth` counted only members surviving active filters, so the number changed meaning as chips changed; turnover described size not direction | app.js cardmeta | 1d/5d/20d relative shape + setups beside the filtered share; turnover moved to tooltip |
| (theme card) | `setupCount > count` in 10 of 185 themes (Construction Vehicles 7/4) - a ratio between them would be false | measured over the live payload | reported side by side, never divided |

## Gaps that remain open (not fixed by this packet)

1. **No per-theme 50-DMA share.** `sectorAbove50` exists per SECTOR (60 sessions, nulls stay
   null). Theme cards carry `sector` but no theme-level equivalent. Showing a sector
   number on a theme card would imply per-theme breadth that does not exist.
2. **Chart candle source unverified.** `candles` is null in the row frame; the consumer path
   was not traced in this packet.
3. **`reactorHist` covers 3.0% of rows** (78/2602). The host now exists, but most rows will
   legitimately read `no past activity sessions recorded` — that is a correct absence, not a bug.
4. **`setups`/`planFamily`/`entryStyle` present on only ~42% of rows**, so most cards show no
   named setup. Whether that is correct selectivity or a join gap is not decided here.
5. **Layperson task validation (UX plan §9) is unverified** — no independent participant.
6. **UX-06 blocked**: `themes.png` and `matrix.png` are byte-identical (SHA256 FDEE9B87...),
   so they cannot pass separate-view review.
