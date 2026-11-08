# "Data needed" graphic and the IPO/EP screen changes (owner-approved 2026-10-04)

Attribution-ID: attr-satmaps-data-needed-graphic-20261004-001
Owner: "can add the 'data needed' graphic"; "can you change the htmls accordingly". Context: `TECHNICAL_SPEC_CURRENT_AND_FUTURE_2026-10-04.md` §7.2/§7.5, previews `previews/newsprint_ipo_lab.html`, `previews/newsprint_ep_lab.html`, `previews/IPO_LAB_PREVIEW_REVIEW_2026-10-03.md`.

## 1. The graphic
**Purpose:** wherever data, a plan or a source is missing, show *what is missing, why it matters and what unlocks it* as a graphic, never a paragraph. Replaces "Trade plan unavailable", "Source needed", "Scan not run" prose. It never implies a result.

**Anatomy** (compact panel, hatched paper ground, dashed 2px ink border, no shadow):
1. Header: hollow-circle icon + `DATA NEEDED` (11px mono caps) + panel name.
2. **Requirement bar:** a segmented bar, one segment per required input. Present = ink fill; missing = hatched; not applicable = ink-muted outline. Right side: `1 of 4 present`.
3. **Missing-input list:** one line per missing input: name, why it matters (≤ 10 words), and its unlock chip (`needs: admitted intraday candles`, `needs: dated primary filing`, `needs: owner decision D2`).
4. **Ghost chart:** grey dashed silhouette of the chart that will appear (risk/reward bar outline, candle skeleton, timeline strip, table skeleton), no axis values, stamped `PLACEHOLDER · NO VALUES`.
5. Footer stamp: `NOT EVALUATED` (never "0 matches", never "0%"); Screener uses `Scan not run`.

**Variants:** Plan unavailable (ghost = risk/reward bar; missing = admitted plan, entry/stop/target, sizing inputs) · Source stale (freshness bar: data date vs session, hatched gap) · Quant/intraday unavailable (ghost = results table; footer `Scan not run`) · Event data missing (ghost = timeline strip; missing = primary filing, release time, price-response window) · Setup history unknown (copy rule: "Unknown does not mean no base").
**Distinct from "gate failed":** a withheld plan with data present uses the close-location bar (close at 28% of range vs the 55% requirement), not this graphic.
**Component contract:** `dataNeeded({title, inputs:[{name, state:'present|missing|na', why, unlock}], ghost:'riskbar|candles|timeline|table', footer})`, built from flags the panel already computes, never hard-coded text. CSS family `sm-needed*` (put in a new `newsprint_needed.css` until `newsprint.css` appends are permitted).

## 2. IPO Lab changes
1. **Position map = scatter** (replaces 65 text cards as default): X = weekly distance from the weekly average (ATR), Y = daily distance (ATR); the 7 classifier states as tinted regions with labels inside and counts 36/8/16/5/0/0/0; dot per stock (selected = blue ring), hover tooltip, click → stock detail, arrow keys move between dots; the 134 names with a missing measure in a hatched null tray (count only). Cards remain as the accessible list toggle.
2. **Stock detail:** keep flag header, real candles, honesty copy. Add (display-only, existing fields): 5-day persistence strip, small identifier glyphs (§6.3 of the consolidated spec), multi-clock momentum glyph, ATR-extension gauge, listing-age bar (sessions since listing vs the 60-session window). Candles in the thick newsprint style. "Trade plan unavailable" → the **Plan-unavailable data-needed graphic**.
3. **Screener tab:** unmeasured names and any unavailable rule use the data-needed graphic (`Scan not run` / `134 names not evaluated`).
4. Keep: banners, PROVISIONAL stamps, 4 sub-tabs, IPO/EP switch.

## 3. EP Lab changes
1. **Event board = timeline strips** (replaces six text cards): per event, a vertical "news released" line, the response as thick columns (schematic, stamped), and a state stamp (Waiting / Response / Pause / Follow-through / Failed / Data missing) as shape + word.
2. **Event detail:** the schematic becomes thick columns (`SCHEMATIC · NOT PRICE HISTORY` stays); the cause list becomes a 5-row **checklist graphic** (Primary filing · Sales/profit quality · One-offs · Earlier rise · Liquidity/circuit), each a stamp Known / Unknown / Needed, with the **Event-data-missing data-needed graphic** below.
3. Event time and price-response time as two separate marks. Entry outcome ≠ episode outcome.
4. Keep: DESIGN FIXTURES ONLY banner, ILLUSTRATIVE stamps, 4 sub-tabs.

## 4. Honesty rules (all screens)
Unknown ≠ none; event time ≠ response time; daily/weekly maps never stand in for 75/15-minute analysis; histograms show denominator, horizon, excluded/censored and net-cost basis; never copy Nasdaq/US percentages or illustrative curves as data.
