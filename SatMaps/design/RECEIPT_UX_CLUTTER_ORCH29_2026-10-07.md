# UX clutter pass — measured reading order per panel, and the fixes

Attribution-ID: attr-satmaps-root-ux-clutter-orch29-20261007-001

Deliverable: the clutter fixes the owner asked for ("each panel has its own clutter …
fix the clutter and UI defects"), measured per panel with a repeatable sweep, on one
built artifact. Wording follows the ASD-STE100 writing rules (short sentences, one
idea per sentence, plain terms, abbreviations expanded). No formal STE compliance is
claimed.

## 1. Method — how "clutter above the answer" is measured

`tools/ux_screen_sweep.cjs` opens one artifact, navigates to each route through the
real controls, and records:

- a true-viewport PNG at 1600×1000 and 1280×900 per route
  (`views/audit/ux_sweep*/sweep_<route>_*.png`);
- the visible top-to-bottom reading order (element text + class + y position);
- `host top` — the y of that route's own working host (`#labwrap`, `#breadthwrap`, …);
- `clutterAbove` — the count of visible text items between the masthead and the
  working host. This is the number the owner's complaint is about: how much a reader
  must pass before the screen's own result.

A second probe, `tools/ux_above_probe.cjs`, dumps every visible item between the
masthead and the host for one route, with its class and id, so the owning band of each
line is named.

## 2. Before — measured on `ux_s70fix_20261006_orch26.html`

Artifact sha256 `8685b82ad7da01ef9ef4cabe7bde8497de37a922ec711cad769dbb8a51529671`
(session 2026-10-06, 2 942 traded).

| Route | Host top (y) | Text items above the working area |
| --- | --- | --- |
| today | — (no host id) | 0 |
| market | 175 | 30 |
| breadth | 386 | 44 |
| setups | 386 | 44 |
| record | 386 | 44 |
| rrg | 386 | 44 |
| flow | 409 | 71 |
| themes | 577 | 90 |
| matrix | 577 | 90 |
| health | 577 | 90 |
| watchlist | 577 | 90 |
| lab | 577 | 90 |
| screener | 593 | 90 |

### What actually sits above the Lab working area (probe, `#labwrap` top y=657)

Four separate market bands, in this order:

| y | Band | Example lines |
| --- | --- | --- |
| 171–333 | `#rank-strips` | "Top industries", 16 ticker pills, "+50 more", "Leading sub-industries", "+177 more" |
| 363–496 | `.tape-direction` | "DIRECTION", median return, session, net breadth · instruments, advancers / decliners, instrument-counts note |
| 521–552 | `.tape-subbar` | "Stocks above 50-day average, 60 sessions", flip text, and the full EP baseline sentence |
| 579–581 | `#themeribbon` | seven theme pills + `tagline` |

This is the same finding the comparative audit records: "industry strips, Direction, a
regime study and a ticker all appear before the Lab working tabs".

## 3. Fixes applied (display only — no engine value, unit, ranking or date changed)

| File | Change | Why |
| --- | --- | --- |
| `ui/css/app.css` | new rule: on `html[data-screen="lab"]` and `html[data-screen="screener"]`, hide `#band-tape`, `#rank-strips`, `#themeribbon` (`display:none !important`, because the shared renderer re-shows them with inline `display` on each data refresh) | the work screens must show purpose + tabs + first result together; every hidden band stays on Today |
| `ui/js/explore.js` | publishes the current screen on `<html>` (`dataset.screen`) in `go()` and `goToday()` | the rule above needs a reliable "which screen am I on" signal |
| `ui/html/shell.html` | `.tape-direction` moved inside the existing collapsed `<details id="tape-more">`; summary renamed to "Market direction and more tape metrics (participation, conviction, liquidity, risk)" | direction is context, not the answer; one click keeps every value |
| `ui/html/shell.html` | the EP baseline sentence is now `<details class="tape-baserate-section">` with summary "EP baseline rate"; every ID kept | a full sentence of research prose sat under every screen's answer |
| `ui/js/breadth_command.js` | table headers `r10 (>75) / r20 (>75) / r50 (≥85) / r200 (≥85) / NH vs NL / Burst 4.5% / Score / Colour / Warning` → `above 10-day avg / above 20-day avg / above 50-day avg / above 200-day avg / new highs vs new lows / up 4.5% or more / score / colour / warning` | coded headers on the first table a reader meets |
| `ui/js/breadth_flow.js` | corner line `N rows shown = P plotted + T in trays · E excluded (unmapped 19 · lookup failed 6)` → `N rows: P plotted · T in the trays · E left out (no group 19 · group lookup failed 6)`; new display-only `BUCKET_WORDS` rename map (row keys unchanged) | the sums line is user copy; the exclusion buckets were internal names |
| `ui/js/today.js` | MBI bullet labels `10-day ratio / 20-day ratio / 50-day ratio / 200-day ratio / +4.5% up / down` → `share above 10-day average / … / 200-day average / big movers up vs down` | the tile showed a bare number under a name that did not say what it counts |
| `ui/js/today.js` | tooltips: `group RS 4.4pp` → `group relative strength 4.4 points`; `burstValidated false (not validated)` → `burst state validated: no (display only, not validated)`; near-filter tooltip split into short sentences | internal camelCase keys and undefined abbreviations in user-visible text |
| `build_theme_matrix.py` | breadth label map: `% above 10 DMA` → `share of stocks above their 10-day average`; `Net breadth (adv% - dec%) x 100` → `net breadth: risers minus fallers, per 100`; `5-day ratio (Stockbee): sum 4%+ up / sum 4%+ down` → "stocks that rose 4% or more divided by stocks that fell 4% or more"; same for 10-day; `HL Logic Index (…min(NH%,NL%))` → "high-low logic index: 10-session mean of the smaller of the new-high and new-low shares (Fosback)" | tiles carried formulae and undefined abbreviations; the names are kept, the explanation is plain |

Test expectations updated on the expectation side only, because the user-visible string
intentionally changed: `tools/breadth_flow_test.cjs` (3 pinned corner-line strings + the
formatter check). No product behaviour was altered to make a check pass.

## 4. Verification

- `node tools/breadth_flow_test.cjs` → **184 passed, 0 failed**.
- `node tools/breadth_command_test.cjs` → **133 passed, 0 failed**.
- `node --check` clean on every edited JS file; `ast.parse` clean on
  `build_theme_matrix.py`.
- Build through the DEC-068 lease wrapper: exit 0, session 2026-10-06,
  **2 942 traded**, 41 521 KB — above the 2 000-traded / 25 MB tripwire.
- Artifact string check on the built file: new strings present, old strings **0**
  (`rows shown = 0`, `NH vs NL 0`, `Burst 4.5% 0`).

### After — measured on the rebuilt artifact

Artifact `views/staging/ux_clutter2_20261007_orch29.html`, sha256
`d9ae28092a55e40f7f92cbac59bbdbd25cb8f4370e9e35ebc0033dda1c54b5a9`, 42 518 597 bytes,
build exit 0 through the DEC-068 lease wrapper, session 2026-10-06. Same sweep, same
probe, same viewports.

| Route | Before: host top / items above | After: host top / items above | Change |
| --- | --- | --- | --- |
| market | 175 / 30 | 175 / 30 | unchanged (Today-side screen, by design) |
| breadth | 386 / 44 | 213 / 35 | −9 items, host up 173px |
| setups | 386 / 44 | 213 / 35 | −9, up 173px |
| record | 386 / 44 | 213 / 35 | −9, up 173px |
| rrg | 386 / 44 | 213 / 35 | −9, up 173px |
| flow | 409 / 71 | 236 / 62 | −9, up 173px |
| themes | 577 / 90 | 405 / 81 | −9, up 172px |
| matrix | 577 / 90 | 405 / 81 | −9, up 172px |
| health | 577 / 90 | 405 / 81 | −9, up 172px |
| watchlist | 577 / 90 | 405 / 81 | −9, up 172px |
| **lab** | **577 / 90** | **167 / 30** | **−60 items (67% cut), host up 410px** |
| **screener** | **593 / 90** | **183 / 30** | **−60 items (67% cut), host up 410px** |

What the numbers mean, in plain words:

1. **Lab, IPO, EP and Screener** — the screen's own purpose, tabs and first result now
   start at y≈167–183 instead of y≈577–593. The 60 removed items are exactly the four
   market bands named in §2 (rank strips, Direction, the EP baseline sentence, the theme
   ribbon). Every one of them is still on Today, and the Direction block and the EP
   baseline sentence keep their full text inside the collapsed disclosures.
2. **Every other screen** — 9 fewer items before the answer on all of them, because the
   Direction block (7 rows) and the EP baseline sentence moved into one-click
   disclosures instead of printing above the result.
3. **market** is unchanged on purpose: it is the market screen, so the market bands are
   its own content, not clutter.

Screenshots for the paired visual read: `views/audit/ux_sweep_before/sweep_<route>_{1600,1280}.png`
and `views/audit/ux_sweep_after/sweep_<route>_{1600,1280}.png` — the same 13 routes at
both viewports, before and after. The per-route reading order is in
`ux_screen_sweep.json` in each directory, and the Lab band-by-band breakdown is in
`views/audit/ux_sweep_after/lab_above.json`.

## 5. Design skills — how they were applied

Seven design skills were read and applied as a review checklist, not as a new design
language: `frontend-design` (anthropic), `interface-design`, `redesign-skill`,
`taste-skill`, `web-design-guidelines` (Vercel), `ui-ux-pro-max`, `ui-styling` /\n`design-system`. The project's approved newsprint direction wins wherever a skill's\ndefault disagrees — `frontend-design` states that rule itself ("Where the brief pins\ndown a visual direction, follow it exactly").

**Applied**

- **One focal point per view; demote everything else deliberately** (`interface-design`) —
  on the work screens the Lab/IPO/EP/Screener result is now the focal point; the market
  bands that competed with it are demoted to Today or to a labelled disclosure.
- **Hierarchy through space and weight, not lines** (`interface-design`) — the removed
  bands were pure structure above the answer, not content.
- **Progressive disclosure / expand option** (`ui-ux-pro-max`, `redesign-skill` content
  audit — "truncate with ellipsis and expand option") — the Direction block and the EP
  baseline sentence keep 100% of their text behind a `<details>` summary.
- **Sticky/global navigation must not obscure content** (`ui-ux-pro-max` layout audit) —
  the work-screen rule stops the market bands from pushing the first result below the fold.
- **Targeted upgrades, no rewrite** (`redesign-skill`) — every change is a label, a
  placement or a disclosure; the frozen palette, tokens, chart renderers and engine stay.
- **Plain, specific language; no filler copy** (`redesign-skill` content audit,
  `frontend-design` copy notes) — matches the ASD-STE100 pass in §3.
- **Chart selection stays as approved** (`ui-ux-pro-max` chart database) — its rules
  support the existing choices (trend → line, comparison → bar, hierarchy → treemap); no
  chart type is changed.
- **Tabular figures for data** (`redesign-skill` typography audit) — already present
  (`.num { font-variant-numeric: tabular-nums }`), so nothing to change.

**Recorded as findings, deliberately NOT applied**

- **3–5 primary tabs, extras in More** (`ui-ux-pro-max`) — SatMaps carries six primary
  tabs plus More. The approved navigation topology is out of scope for a repair packet
  (`UX_OVERHAUL_PLAN_2026-10-06.md` §4).
- **"All-caps subheaders everywhere ⇒ use sentence case"** (`redesign-skill`,
  `frontend-design` AI-tell list) — the tape's all-caps block titles are the approved
  broadsheet convention and part of the frozen design language. Changing them is a design
  decision for the owner, not a clutter repair.
- **Palette, typeface and radius generation** (`frontend-design`, `design-system`,
  `ui-styling`) — the newsprint/ink/warm-paper system is frozen and approved; generating
  a new palette or type scale would replace the identity the owner asked to keep.
- **Middle-dot meta chains** (`frontend-design` AI-tell list) — several remaining meta
  strings still join facts with `·` (for example "953 moves · as of 2026-10-06 · observed,
  not validated"). Thinning those is a copy decision that changes accepted wording; it is
  recorded here for the owner rather than done unilaterally.

## 6. Not claimed

- This is a **clutter and wording** pass. It is not whole-tool usability acceptance and
  not an independent novice study.
- No engine value, threshold, denominator, ranking, plan level, unit, source date or
  money calculation changed. Every fix is label/placement/disclosure.
- No claim of formal ASD-STE100 compliance; the STE rules are used as the writing
  standard.
- Composition, spacing and colour judgement (DEC-092) is not asserted by these
  measurements — the PNGs are written for that review, which remains a separate step.
- The Lab/IPO/EP screens keep every value: the hidden bands are all still on Today, and
  the collapsed details hold their full original text.
