# Impeccable technical audit — SatMaps

Attribution-ID: attr-satmaps-terra-impeccable-audit-20261103-001

Model: gpt-6.1-terra; host: Codex desktop subagent; identity basis: host_verified by parent dispatch. This is an audit only: no product fix or dependency installation was made.

## Implementation integrity verdict

**PASS for product-specific visual coherence, with material accessibility issues.** The touched MARKET/TONIGHT and study panels retain native ink, paper, square rules and compact type. Their source uses `mk-panel` / `mk-ph` and theme tokens; the parent personally accepted the refreshed 1600/390 EP and IPO plot/table geometry and MARKET/TONIGHT/stock-card framing in `PARENT_NATIVE_HARMONIZATION_2026-11-02.md`. This is not a whole-product visual or WCAG certification. The brief overrides generic detector preferences for cream, hard rules, dense type and native fonts. Preserve blue's approved ACT-only meaning on the touched engine surfaces.

## Scope, method and evidence

The pinned Impeccable v4.8.0 `SKILL.md` and `reference/audit.md` at commit `9fadc41729c38fd47d7ae622b501558653f9d2e9` were read. The parent ran the official context command once: neither PRODUCT.md nor DESIGN.md was found; incumbent implementation is authoritative for this narrow audit. The parent supplied pinned engine 0.1.18 and verified its SHA-256 against the pinned manifest. The executor ran the official static detector once: `impeccable-engine.exe detect --json web/src`, exit 2 (findings), raw output `IMPECCABLE_STATIC_2026-11-03.json`. Rendered evidence and runtime detector are recorded separately below. Graph discovery returned no relevant nodes; source files were then inspected directly.

Primary review: MARKET, TONIGHT, COMMAND stock-card WHY and price pane, and EP/IPO shared study panels, including empty and UNKNOWN_HISTORY states. Parent's fresh 1600px and 390px Chromium captures and browser measurements are in `design/data/rb_vision/impeccable_parent_20261103/`; prior accepted captures are in `design/data/rb_vision/pe_native_parent_20261102/`. Four route page widths equal their viewport widths at 1600 and 390 in `browser_audit.json`, but screenshots reveal clipping and overlap despite that measurement. Explicitly scrollable study content is not counted as page overflow. Parent verified MARKET brush: 40 groups dim, focus-away clears to zero, refocus restores 40; filtered stock card opens; captured page-error list is empty. Screenshot width is not a physical-device or touch-gesture test. The remaining 12-nav universe is only sampled; no all-screen clean claim is made.

## Audit health score — provisional

| Dimension | Score / 4 | Evidence and limit |
|---|---:|---|
| Accessibility | 2 | Source-confirmed mouse-only chart inspection and group table interactions; measured IPO text contrast below 4.5:1. No full assistive-technology audit. |
| Performance | 2 | One production JS asset is 2,675,742 bytes raw, 861,361 gzip; routes are eagerly imported. No timing or memory trace establishes actual user-perceived slowness. |
| Theming | 3 | Shared ink/paper tokens and dark variants work in parent-inspected MARKET, EP and IPO; an isolated IPO light-theme status is 4.36:1, while its dark equivalent is 10.40:1. |
| Responsive | 1 | The 390px full MARKET screenshot shows severely overlapping masthead links and clipped hero content despite viewport-width page metrics. Touch, text zoom and additional navigation remain untested. |
| Implementation integrity | 3 | Strong native system; raw generic detector warnings need contextual rejection, not visual redesign. Functional details still need keyboard-accessible equivalents. |
| **Total** | **11/20** | **Acceptable — significant work needed**. Provisional bounded assessment, not an all-product certification. |

## Executive summary

Seven distinct source/measurement findings: **P0 0 / P1 4 / P2 3 / P3 0**. Priority: restore readable narrow navigation and market hero; make member interactions keyboard accessible; repair measured IPO contrast; assess chart-data equivalents and expose hidden explanations; then measure route-splitting benefits. These are technical corrections within the incumbent visual world, not a request for redesign.

## Findings

### P1 — Narrow masthead navigation overlaps

- **Location:** `web/src/components/nav/nav.css:3–6,15`; `web/src/components/nav/MastNav.tsx:32–40`.
- **Evidence/reproduction:** parent fresh `market_390.png` shows stage labels and 12 navigation labels crowded into the space remaining beside the fixed brand, visibly overlapping. Six `.sm-stage` overflows repeat across MARKET, EP and IPO in the 390px detector. Groups are allowed to shrink to zero while their labels stay on one line. Page-width equality misses this internal overlap.
- **Impact:** navigation becomes difficult to read and select at a narrow viewport; no physical-device claim is made. **Recommendation:** preserve all routes and native visual treatment while giving the masthead a usable narrow arrangement. **Command:** `$impeccable adapt`.

### P1 — Narrow MARKET hero clips its content

- **Location:** `web/src/views/market/market.css:70,121–122`; `web/src/views/market/MarketScreen.tsx:116–119`.
- **Evidence/reproduction:** `market_390.png` shows the second breadth chart cut off and the hero unusually tall. The first hero grid column is fixed at 590px; its two child columns total 584px; the enclosing `.mm-scroll` hides horizontal overflow. This affects the whole MARKET hero, distinct from the separately accepted responsive PE switchboard.
- **Impact:** market context and chart content are unavailable in the initial narrow view. **Recommendation:** reflow hero columns within available width without hiding data. **Command:** `$impeccable adapt`.

### P1 — IPO dry-volume text falls below normal-text contrast

- **Location:** `web/src/views/ipo/ipo.css:64,98`, `web/src/views/ipo/IpoTilesV2.tsx:28–30`, `web/src/theme/tokens.css:12,27`. On a light `.iv-row.is-zone`, `.iv-vol.is-dry` is 12px `#007a50` on `#ece7da`.
- **Evidence:** parent `theme_audit.json` measures `rgb(0,122,80)` on `rgb(236,231,218)` in light, and `rgb(46,229,157)` on `rgb(28,28,28)` in dark. Independent sRGB relative-luminance calculations yield **4.3618:1** light and **10.3963:1** dark; official rendered detector reports rounded 4.4:1 light. The light result is below the 4.5:1 threshold for ordinary text (WCAG 1.4.3). It affects dry-volume values on highlighted IPO rows.
- **Recommendation:** retain status semantics and native palette but choose a token/background combination with verified ≥4.5:1 in each theme. **Command:** `$impeccable audit`.

### P2 — OHLC chart detail is pointer-only

- **Location:** `web/src/components/lieflat/F17Candlestick.tsx:27,75–88`, consumed by stock card `web/src/views/today/edge/EdgeDrawer.tsx:260,296` and EP/IPO price panes.
- **Evidence/reproduction:** the SVG is `role="img"` with a general chart label; its per-day crosshair and numeric OHLC readout are populated only by a `mousemove` listener on a transparent rectangle, and cleared by `mouseleave`. Parent settled DOM check found no chart tabindex or focusable descendants. A keyboard-only user cannot drive that readout; native SVG titles are not a reliable equivalent keyboard interface. A complete audit of equivalent data elsewhere remains open, so this is not classified as a proven WCAG failure.
- **Recommendation:** provide keyboard-operable indexed day navigation and a readable value summary or an equivalent accessible OHLC table. **Command:** `$impeccable harden`.

### P1 — Group member sorting and opening are mouse-only

- **Location:** `web/src/views/today/edge/EdgeDrawer.tsx:542–543`, group-detail member table sampled adjacent to stock card.
- **Evidence/reproduction:** header `<th>` elements have `onClick` sorting and rows have `onClick` opening, with no keyboard handler, focusability or native button. Keyboard users cannot sort or open members from these controls (WCAG 2.1.1); row order and stock selection are affected. Parent runtime reproduction remains pending.
- **Recommendation:** put native buttons inside the headers and stock cells while retaining `aria-sort` and table semantics. **Command:** `$impeccable harden`.

### P2 — Explanatory and sizing information relies on nonfocusable title attributes

- **Location:** `web/src/components/pe/PeLinks.tsx:129–147,161–185`. Teacher/stage chips, hidden `+N` names, exit alternatives and the size-rule ladder are carried in `title` on nonfocusable spans.
- **Impact/reproduction:** hover can expose details, but keyboard and touch users lack a dependable way to request the same explanation; visual labels alone omit the hidden names or rule breakdown. This is a source-confirmed access gap, without claiming every individual tooltip is a separate WCAG failure.
- **Recommendation:** use explicit, keyboard-operable disclosure with accessible text, preserving the existing meanings and sizing policy. **Command:** `$impeccable harden`.

### P2 — All major screens are eagerly loaded in one large JS asset

- **Location:** `web/src/App.tsx:2–25`; generated `web/dist/assets/index-Bugsm698.js`.
- **Evidence:** 2,675,742 bytes uncompressed and 861,361 bytes gzip by independent Python `gzip.compress`; the distribution contains one `.js` asset. Eager screen imports increase the bytes exposed to startup transfer and parsing; no claim of a measured load-time failure or exact network cost is made.
- **Recommendation:** profile cold/warm starts and evaluate route-level lazy loading only if it improves measured user experience without navigation regressions. **Command:** `$impeccable optimize`.

## Detector findings and verification

Static detector: **6 raw warnings**, all `side-tab`: `market.css:42` twice and `:84`, `focus.css:8,55`, and `newsprint_screens.scoped.css:136`. Their contexts are existing directional/status cues and newsprint framing, not independent proof of AI-generated UI or system drift. **0 accepted as defects solely on this heuristic; 6 rejected as aesthetic false positives under the pinned brief.**

Desktop rendered detector: **208 raw observations**: hard-offset-shadow 3, unbalanced-heading 1, tiny-text 22, undersized-ui-text 168, low-contrast 5, body-text-viewport-edge 2, line-length 1, overused-font 2, cream-palette 3, repeating-stripes-gradient 1. One IPO low-contrast observation is independently verified above. Four MARKET `.pe-off-group summary` observations sample `#6b6558` on the 1px `#cfc8b8` hatch (3.4753:1), but the 5px `#fffdf7` paper segment gives 5.6912:1; a mixed gradient needs pixel/context assessment before calling those four violations. Small type and target dimensions are leads for usability review, not automatic WCAG failures. Do not treat <44px as AA failure: 2.5.8 uses 24px and specified spacing/equivalent exceptions. Cream, native fonts, hard-offset visual motifs and hatching are explicit incumbent design choices, not defects just because the heuristic flagged them.

The narrow rendered detector produced **181 raw observations**: text-overflow 18, hard-offset-shadow 3, unbalanced-heading 1, tiny-text 24, undersized-ui-text 121, low-contrast 4, overused-font 2, body-text-viewport-edge 2, cream-palette 3, repeating-stripes-gradient 1, cramped-padding 2. The 18 stage overflows represent six shared masthead elements repeated across three routes; screenshot verification establishes one systemic responsive defect, not 18 distinct defects. The four hatch contrast reports remain unverified as individual AA failures. Other narrow flags are raw leads, not automatic defects; deliberate study chart/table horizontal scrolling is labelled and was not treated as full-page overflow.

The first stock-card screenshot showed a nearly invisible price pane, but `F17Candlestick.tsx:61–65` and `lf.css:11–14` animate candle opacity for up to 2.1 seconds after mounting. Parent inspected `stock_card_settled.png` after 5.5 seconds: essential levels and candles are crisp. The early image is an entrance-animation artifact, **not a verified persistent contrast defect**. `ux2.css:67–68` changes color/saturation only when focus mode and a focus panel are both active; `viz-scope.css:9,15` dims marked elements under defined hover/group states. Neither alone proves unconditional price-pane opacity.

## Systemic patterns and positives

Pointer-only inspection and `title`-only supplemental details recur across charts, rows and chips. They should be corrected as a consistent interaction pattern rather than by changing the visual system. The route bundle is concentrated in a single entry asset; investigate measured costs before optimizing. Current positive practices include labelled select controls, a semantic outcome table beside the plot, explicit missing/unknown cohorts, reduced-motion alternatives in the lieflat chart layer, and verified keyboard restoration of MARKET brushing.

## Ordered recommendations

1. **[P1] `$impeccable adapt`** — restore readable, operable 390px masthead and reflow the MARKET hero without removing content.
2. **[P1] `$impeccable harden`** — provide native controls for member-table sorting/opening and verify focus.
3. **[P1] `$impeccable audit`** — correct and retest IPO dry-volume contrast in light and dark; investigate MARKET hatch text with rendered pixel evidence.
4. **[P2] `$impeccable harden`** — provide keyboard-accessible OHLC inspection or verify equivalent data; expose chip, exit and sizing explanations through keyboard/touch-accessible disclosures.
5. **[P2] `$impeccable optimize`** — measure cold/warm startup and test route-level splitting against a baseline.
6. **`$impeccable polish`** — finish compact native-newsprint visual checks after fixes, then rerun `$impeccable audit`.

Commands can be run one at a time, all at once, or in any preferred order. This report does not authorize applying them.

Explicit limits: physical-device touch, 200% text zoom, all legacy routes, and performance timing were not tested.
