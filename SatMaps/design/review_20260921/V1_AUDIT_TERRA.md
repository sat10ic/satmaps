# SatMaps V1 runtime audit — 2026-09-21

Attribution-ID: attr-satmaps-v1-audit-terra-20260921

## Scope

**V1 is `market_map_2026-09-21.html`: Tonight, Map, Stock Story, Watchlist, and Pro Cockpit.** `design/build/desk_2026-09-21.html` is a V2/game reference and excluded. README's 2026-09-16 file is stale, not runtime authority.

Read-only Playwright audit: offline load, errors, all Pro views, Radar-to-Stock-Story drawer, defaults, source dates, 1440/390 captures.

## Findings

### P1 — incompatible active dates

**Reproduce:** load V1. Browser title and payload/session say `2026-09-21`; masthead and Flow Replay scrubber say `2026-08-21`.

**Impact:** ranks, levels, and replay lack one unambiguous decision date.

**Evidence:** live DOM; `DATA.session = 2026-09-21`. Source gate: `market_map_2026-09-21.html:3291`.

### P1 — known-bad taxonomy offered as normal sector filters

**Reproduce:** Map sector dropdown includes `(lookup failed)` and `(unmapped)` alongside sectors.

**Impact:** a known-invalid classification can look like a valid zero-result filter. Make it diagnostic-only or label coverage/error state.

**Source:** `market_map_2026-09-21.html:6414-6416` recognizes these values as invalid, yet exposes them.

### P1 — freshness split across decision surfaces

**Reproduce:** V1 header says `2026-09-21`; banner says surveillance stale as of `2026-09-05`, source LTASM/STASM only (no GSM). Shortlist/risk decisions do not carry equivalent local source/lag disclosure.

**Impact:** EOD technical data can be read as complete surveillance/risk state. Put date, trading-session lag, coverage, and fail-closed consequence beside each affected candidate.

**Source:** `market_map_2026-09-21.html:5520`.

### P2 — IPO/catalyst provenance insufficient, not proven wrong

**Reproduce:** Beginner shortlist: `FEDDERSHOL` is `IPO_BREAKOUT` and `UNVERIFIED`; its catalyst is “Non-earnings volume/momentum surge” with empty URL. `INDORAMA`, `QUINT`, and `AHCL` also carry `UNVERIFIED`.

**Impact:** listing identity, catalyst evidence, and technical trigger are mixed. Show separately, with listing source/date and linked/timestamped primary event; empty link stays visibly unverified.

**Certain:** provenance finding only; no issuer misclassification asserted.

### P2 — desktop Pro flow works; narrow interaction/a11y remains unverified

**Certain:** no console/page errors. Matrix, Cards (187), Scatter, RRG (12 rows), Radar (16 cards) transitioned correctly. First Radar EP card opened Stock Story for `BHAGERIA`: pivot `₹342.0 -5.4% away`, stop `₹286.0 15.7 ADR`, target `₹482.0`, eight chart canvases.

**Unverified:** 390px captures exist, but no full narrow overflow/focus matrix.

### P2 — sizing defaults exist and need explicit decision-level provenance

**Certain:** defaults: All Stocks, today, nominal-return colour, Auto thematic sort; ETFs/mini-history off; Safe Execution plus ADR, turnover, close-range, volume, T2T gates on; lifecycle close-below-10EMA. Settings expose capital **₹150,000** and risk **2.0%**; the mirrored Watchlist inputs are ₹150,000 and 2%.

**Recommendation:** label these as stored/default values, show their source and last-change state at decision point, and retain no silent fallback.

## Coverage

| Surface | Result |
|---|---|
| Tonight / Beginner | loaded; story, shortlist, date contradiction checked |
| Matrix / Cards / Scatter / RRG / Radar | loaded; desktop evidence captured |
| Stock Story | opened from Radar; plan fields/chart canvases present |
| Filters/defaults | DOM checked; invalid taxonomy found |
| Replay | date contradiction found; playback unverified |
| Watchlist | navigation visible; persistence/export unverified |
| Responsive | captures only; interaction/a11y unverified |

## Evidence

`map_desktop.png`, `map_narrow.png`, `map_matrix.png`, `map_cards.png`, `map_bubbles.png`, `map_rrg.png`, `map_radar.png`, `map_stock_story_drawer.png`, `map_radar_drawer.png` in this folder.

## Recommended V1 order

1. Fix date contradiction before trading-facing use.
2. Localize freshness/coverage and fail closed for stale surveillance.
3. Separate listing identity, catalyst evidence, technical trigger.
4. Isolate invalid taxonomy rows.
5. Add DOM tests for filters/sorts, Replay, drawer, Watchlist persistence, narrow focus/overflow.

Risks: market efficacy, historical claims, IPO-master accuracy, catalyst truth, replay, Watchlist persistence, and mobile accessibility are unverified. No V2/game assessment is made.
