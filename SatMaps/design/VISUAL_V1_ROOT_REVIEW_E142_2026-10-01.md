# Independent E142 review — bounded acceptance, not guide closure

Attribution-ID: attr-satmaps-root-e142-runtime-review-20261001-001

## Artifact and scope

`market_map_preview_visual_v1_mobile_breadth_drawer_20261001.html` is 30,004,905 bytes, SHA256 `E142D5932F40B19DEB6DF3910D5AF6B56041F54D82C093252F7B739A8E67D8B1`. Its data session is 2026-09-30; the filename is the build date, not a new market session. Root independently decoded this artifact and compared it to immutable 945B: complete rows, ETF rows, themes, breadth, regime and IPO radar are exactly equal. Decoded gzip candles are also equal. This does not claim whole-payload parity: analog setup selection and build/persistence metadata have separately documented differences. Protected levels.js remains unchanged.

## Independent checks and actual visuals

- Root reran `tools/sb_move_labels_check.cjs` against the built artifact in the unique `visual_v1_e142_root_20261001` wave: 11 checks pass, no failures, page errors or remote requests. Real mobile Moves-tab tap, keyboard behavior and 5D selection pass. The actual 390px screenshot was inspected: all six pulse facts fit in the two-column layout; the earlier pointer interception is repaired in this artifact. This is bounded TODAY/mobile acceptance, not every mobile surface.
- Root separately cold-opened Breadth through its actual button, inspected the live instance and performed a real pinned mouse drag on its heartbeat. The latest selected date is 30Sep, count mode is explicit, target −184 equals 1,342 advances minus 1,526 declines, and the domain is ±2,320. Latest historical regime is still null, not inferred from the masthead. Pinned drag selects 30Jun, index 189; target +281 equals that session's advances minus declines. Python independently recomputed both count values and the domain ceiling from the actual decoded series. Seven painter canvases remain mounted.
- Root captured and visually inspected `views/audit/visual_v1_e142_root_20261001/breadth-dials.png` and `breadth-advanced.png`. Stockbee needles now point within the upper semicircle, with their tick labels visible inside the canvas; the old clipping is repaired. The gauge uses the count domain rather than falsely labelling a percentage scale as counts. The separate runtime probe recorded no page errors or remote requests and closed its browser.
- Root independently reran the source Breadth suite: 106 pass, zero fail. Its 21Sep fixture is not current-session runtime proof; the separate live checks above supply dated evidence. The corrected dial helper and count option preserve default percentage semantics. No engine metric or trading formula changed in this review.

## Open acceptance failures and required continuation

Full Step 9 is not signed. Gauge, ridge and dial panels still need clearly visible current numeric values; needles alone do not satisfy the reference's value-first treatment. Breadth MBI bullet instruments remain outstanding. The faint explanatory text above the added gauge is visibly unreadable and requires measured contrast plus source/evidence status review. Panel 5's title says 52-week highs/lows while its description correctly says six-month bars; rename the title to the real horizon and retain the MBI's distinct 52-week interpretation. Do not relabel six-month data as 52-week data to match a dummy artboard.

The executor's E142 drawer probe remains failed and preserved: KMCSHIL has both a gate refusal and a stop-band refusal, but the display omits one reason. Root requested axis-specific disclosure: Entry gate, Stop structure/width, Size liquidity capacity. Fixing one axis must not erase another. No drawer-wide acceptance is implied by the repaired Stockbee/gauge/mobile checks.

Theme history, RRG, Night contrast, Lab bindings, advanced effects and original graph nodes remain open. Existing Cards hierarchy and Flow renderer are retained. Root transferred the closed browser back to the same Luna executor for source corrections and the next combined wave. No graph node marked DONE, automation paused or chat archived.

## Risks

These checks do not validate predictive edge, engine cost basis, historical outcome coverage, empirical setup agreement, all mobile routes or Night contrast. Known G20 history schema mismatch, stale feeds and analog coverage/determinism defects remain tracked separately. Actual next-built fixes require fresh review; source checks and CSS-synced diagnostics alone are not built acceptance.

## Bounded follow-up: first-seen timestamps in the failed older-session build

Attribution-ID: attr-satmaps-root-ipo-firstseen-review-20261001-001

Root compared preserved 312644 before-state, the invalid explicit-29Sep artifact, and the correct current-session FF040 retry. Each records identity firstSeenAt `2026-09-23T03:17:23`, firstIngest=false and addedKeys=0. Shared discovery keys have no firstSeenAt differences. The failed artifact's discovery list contains 116 additional keys relative to the before artifact because near-empty price coverage makes formerly mapped identities unresolved; the correct retry has no added discovery keys versus before. This is not evidence of 116 new identity-file admissions. IngestedAt records the actual 30Sep ingestion times; it does not masquerade as 29Sep in these payloads.

No firstSeenAt backdating was observed in this unchanged-source case. This narrows a previously flagged risk; it does not prove safety for a newly changed identity file, restore failed-build side effects, validate the persisted table's entire history, or close S21/S26. General as-of, pre-write coverage and ingestion protections still require tests. No source modification or graph status change.
