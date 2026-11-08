# SatMaps snapshot, 2026-11-08

## Server captured
- Vite dev server at http://127.0.0.1:5197/ (serves web/ with live public/data). Not the built preview on 4173 (that port was down).
- Captured at 1600x1000 viewport, one fresh page per route, waited for networkidle, the "Loading the frozen pack" text to clear, then 4 s.

## Session on screen
- Header date stamp (G-DATE) reads "6 Nov · EOD" on all 14 app routes. The year is not shown on screen.
- TONIGHT shows "built 7 Nov" in its status line.
- IPO-COMPARE and LIEFLAT show no session date (they do not load the frozen pack).

## Tabs captured (16 route sets)
1. TONIGHT, route `#tonight`, PNG 1600x1000
2. MARKET, route `#market`, PNG 1600x1000, full-page 1600x2771
3. TODAY, route `#today`, PNG 1600x1000
4. MAP, route `#map`, PNG 1600x1000, full-page 1600x1499
5. RADAR, route `#radar`, PNG 1600x1000
6. COMMAND, route `#command`, PNG 1600x1000
7. FLOW, route `#flow`, PNG 1600x1000
8. EP, route `#ep`, PNG 1600x1000, full-page 1600x1457
9. IPO, route `#ipo`, PNG 1600x1000, full-page 1600x1727
10. SETUPS, route `#setups`, PNG 1600x1000, full-page 1600x4918
11. HOLDINGS, route `#holdings`, PNG 1600x1000
12. LAB, route `#lab`, PNG 1600x1000, full-page 1600x10967
13. RECORD (LAB door), route `#record`, PNG 1600x1000, full-page 1600x1980
14. COMPARE (LAB door, matrix), route `#compare`, PNG 1600x1000
15. IPO COMPARE (hash only), route `#ipo-compare`, PNG 1600x1000, full-page 1600x1209
16. LIEFLAT gallery (hash only, not in nav), route `#lieflat`, PNG 1600x1000, full-page 1600x3069

Routes: 12 nav tabs (HOLDINGS captured separately, it has its own step state), 2 LAB doors (#record, #compare), #ipo-compare, #lieflat. Sub-tab states inside each tab were not captured.

## Formats
- **PNG**: pixel-exact viewport capture at the moment of screenshot. Full-page variants are included where the page is taller than 1000 px.
- **MHTML**: Chrome's CDP `Page.captureSnapshot` archive. Holds the DOM, styles and images as of capture. Opens in Chromium-based browsers. Scripts are present but inert offline.
- **HTML**: serialised DOM after load with all stylesheets inlined into one `<style>` and every `<script>` removed. Opens offline with no network. Limits:
  - No live behaviour: buttons, selects, hover, focus and keyboard states do not work. Hover-only tooltips are not shown.
  - Canvas: the capture found **0 canvases** on all 16 routes, so no canvas data-URL inlining was needed. Charts are SVG or DOM, so they survive as markup.
  - Web fonts loaded from Google Fonts (if any) fall back to system fonts offline.
  - Images or data pulled at runtime from /data (e.g. rts_pack.json) are baked into the DOM at capture time, not kept as live data.

## Failures
- None. All 16 routes captured. Every route had 0 console errors and 0 page errors.

## Output files
- index.html: gallery with thumbnails, links and error counts.
- NN_<route>.png, NN_<route>_full.png where scrollable, NN_<route>.mhtml, NN_<route>.html.
