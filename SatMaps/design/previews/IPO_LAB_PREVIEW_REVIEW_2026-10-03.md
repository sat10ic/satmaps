# IPO Lab design preview — 2026-10-03

Attribution-ID: attr-satmaps-root-ipo-design-preview-20261003-001
Attribution-ID: attr-satmaps-root-ledger-serialization-correction-20261003-001

## Deliverable

`design/previews/newsprint_ipo_lab.html` contains three desktop views: overview, linked daily/weekly position map, and AEQUS stock detail. It uses the existing newsprint stylesheet and local fonts. No production source, graph status, accepted release, or provider integration was changed.

Visual thesis: cream paper, a black masthead, strong type, and one clear chart per working surface.
Content plan: cohort scope first, price-position comparison second, source-backed stock detail third.
Interaction thesis: quick tab reveal, selected map-label reveal, and quiet button/dot hover feedback; reduced motion is supported.

## Evidence and limits

Data was extracted from `views/staging/s36_ipo_lab_20261003_luna01.html`, session 2026-10-01.
Counts recomputed: 199 cohort identities; segments 116 mainboard + 74 SME + 9 missing = 199; 65 map points + 134 missing-coordinate names = 199.
The seven independently classified map counts are 36, 8, 16, 5, 0, 0, 0; sum 65. All points use unrounded distances.
The source's 15-name discovery window is a separate denominator, not the full cohort.
AEQUS last saved close: ₹275.05. Chart shows the last 60 saved bars; daily measures use 197 source bars and weekly measures use 42 completed weeks.
All listing identities remain provisional. Plan and lifecycle history are unavailable. No detector, outcome edge, target, stop, signal, live date, or compliance certification was invented.

Static JavaScript/DOM harness passed: script execution, all 65 rows/dots, count reconciliation, click navigation, keyboard tab navigation, and chart/source window disclosure. This is not browser acceptance.
Browser rendering and screenshot capture were not performed because earlier browser access was denied; no alternate browser or renderer was used to bypass that restriction.
STE-based short wording guided copy; this is not formal ASD-STE100 compliance.
The frontend-skill guided restrained workspace composition rather than a card mosaic.

## Append-only process correction

The prior root render-preview review log entry was inserted before an already-present Luna repair record because patch context targeted an earlier line during overlapping writes. Existing records are retained unchanged; this correction records the deviation instead of deleting or reordering history. Root now holds the ledger-write lease and appends after the actual EOF. Product source remains Luna-owned.

## Screener add-on — 2026-10-03

Attribution-ID: attr-satmaps-root-screener-preview-20261003-001

Added a fourth tab in the same HTML; no new product build or graph acceptance. The frontend-skill informed a plain filter rail, black section header, and results table rather than more dashboard cards. Existing three views remain intact; this addition does not repair the previously acknowledged broader reference-fidelity gap.

The Screener filters the 65 saved IPO map rows by symbol, daily position, and optional weekly distance from 0 to +4 ATR. It is not a whole-market scanner. The remaining 134 cohort names are explicitly not evaluated. Default conditions are daily distance −0.5 through +1 ATR and weekly distance 0 through +4 ATR, inclusive, using unrounded source values. These are existing descriptive position bands, not imported Chartink conditions. Matches are alphabetic, not a new trading rank.

Chartink reference https://chartink.com/screener/quant could not be read with the web tool; its rules remain Not verified, with no fabricated Quant results. An explicit external reference link is provided; the preview makes no remote request automatically.

Static DOM checks passed: four-tab navigation, default 16 matches, unfiltered 65 matches, trimmed/case-insensitive AEQUS search, empty result, reset, results-to-map selection, inclusive boundary fixtures, and missing-value exclusion. Default count also reconciles to independently classified near-daily/within-weekly state count 16. The reused harness's legacy JSON labels three original views; the four-tab array and added screen assertions exercise the new view. First shell attempt failed due quote parsing; corrected invocation passed. Browser rendering remains unverified; no access-denial bypass was used. Frozen data, provisional identities, unavailable plans, and non-certified STE-based copy remain explicit.

## Reference-structure correction — 2026-10-03

Attribution-ID: attr-satmaps-root-ipo-preview-fidelity-20261003-001

Owner repeated the reference-fidelity requirement after the Screener addition. The addition had left the custom layout intact; this was a process failure. The preview now links the original newsprint_lab.css and uses actual reference component classes: sm-masthead/sm-brand/sm-mark/sm-wordmark/sm-nav, lab-sub, lab-ladder/lad, lab-two/lab-rail/lab-res, lab-card/lab-h, and lab-svg grid/zero-line styles. Removed the oversized custom title, custom metrics strip, custom masthead, and fixed right rail. The content is IPO-specific; source reference's research promotion counts and trade outputs were not copied as data.

Visual thesis: extend the original compact newsprint Lab rather than invent another dashboard.
Content plan: the saved-cohort ladder leads into the existing left-rail/results layout; map, stock readout, and Screener retain their existing data/actions.
Interaction thesis: original compact navigation with brief panel reveal; selected chart annotations and quiet hover feedback retained.

Necessary preview adapters: desktop artboard width capped at 1600px but can fit laptop widths; auto height and visible overflow prevent the original fixed-height artboard from hiding content; navigation uses accessible tab buttons instead of non-interactive reference anchors. Product-context navigation is presentation-only, not working product routing. No mobile scope.

Before state preserved at views/staging/evidence/ipo_preview_fidelity_20261003/before.html (SHA256 573E93C370709D21DA4742BCA225E71F4642B1251D4CEE1FEFB00286FA36E92E).
After HTML SHA256 F4FB00B0ED31AD411AC8B8A6AE8CD12E38571876C0B7E624112D50EC9F7C99FB.

Static checks: balanced nested HTML; embedded source data byte-identical before/after; original Lab stylesheet/classes present; custom metrics removed; all four tabs, default16/all65 Screener results, AEQUS search, and selected-map action pass. Seven state counts still36/8/16/5/0/0/0, chart60 bars, source197 daily bars/42 completed weeks. No production edits or graph acceptance.

Limits: this is verified source-level component reuse, not proven pixel-for-pixel fidelity. Actual browser render and paired screenshots remain unverified because of the prior access denial; no alternate route was used. Missing accepted trade levels mean no invented target/trigger/stop bands or risk/reward bar. Main frontend-skill guided restrained adaptation but the owner's reference overrides generic redesign preferences.

## Browser-reviewed composition repair — 2026-10-03

Attribution-ID: attr-satmaps-root-ipo-browser-fidelity-20261003-001

User explicitly restored browser permission. Chrome DevTools could not connect (missing DevToolsActivePort); Playwright CLI help returned a Windows UV_HANDLE_CLOSING assertion failure. Used the already-installed Playwright library with a fresh isolated Chromium context, local files only. No personal browser profile, credential storage, production build, or provider action was involved.

Paired source screenshots: output/playwright/reference-overview.png (actual ab-18a, not the identifiers section at the top of the source file) and reference-detail.png (ab-18b).
Before evidence: output/playwright/ipo-before-browser-review.html and ipo-before-overview.png.
After evidence: output/playwright/ipo-after-overview-1680.png, ipo-after-map-1680.png, ipo-after-stock-1680.png, ipo-after-screener-1680.png, and corresponding -1280.png files. Additional artboard capture is ipo-after-overview-1680.png; repeated final run overwrote only after snapshots, retaining before/reference evidence.

Observed main mismatch: original overview is a dense seven-column queue board; earlier IPO preview substituted explanatory panels with large empty areas. Replaced those panels with actual 65-stock cards grouped by independently derived saved daily/weekly position. Reused original lab-board/qg/qg-h/qc classes, 41px stock-card treatment, black group headers, compact numeric readouts, selected blue shadow, status mini-panels, and summary bars. Summary counts are not promotion stages; no funnel arrows or fake research verdicts were copied.

Measured reference/product parity at 1680px viewport: masthead60px, subnavigation40px, ladder134px, seven board columns. First browser check found subnavigation42px; reduced button minimum height to38px so border-inclusive row matches40px. Second found horizontal overflow from mini-panel flex min-width; corrected flex minimum widths and text overflow. Balanced65 cards over7 columns instead of leaving2 unused columns. Laptop uses5 balanced columns; no mobile work. Shortened Screener options and put ATR in the label so units remain visible at laptop width.

Real browser checks pass at1680×1050 and1280×1050: four tabs,65 board cards, board-to-selected-map, default16 and all65 Screener counts, trimmed/case-insensitive search, empty/reset, result-to-map, keyboard arrow navigation, and no horizontal page overflow. Zero collected page errors, console errors/warnings, or HTTP(S) requests. Tab accessibility snapshot exposes four correctly named tabs with selected state. Root inspected reference overview/detail plus final overview, stock, laptop Screener, and laptop map screenshots.

Embedded data is byte-identical to the before state. Independent state recount remains36/8/16/5/0/0/0, sum65; unavailable134 remains explicit. Final HTML SHA2563983822D981E2A46E50C64BAF7D158BD04E36869B2912A511FC11EC711A0CFEA.

Limits: browser checks supersede earlier render-unverified notes only for this version and these paths. This is not pixel-identical content or formal accessibility/performance certification. IPO map/candlestick/Screener replace different original research charts; confidence intervals, returns, targets, stops, and risk/reward bars were not fabricated. Plan/history status remains unavailable and identities provisional. Reference ab-18a has82 research rows; IPO board has65 observed stocks, so row fill differs honestly. This is a preview, not production acceptance or graph DONE evidence.
