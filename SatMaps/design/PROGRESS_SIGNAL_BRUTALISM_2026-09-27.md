# Signal Brutalism preview — work log

Attribution-ID: attr-satmaps-signal-brutalism-preview-20260927-001

> **SUPERSEDED — 2026-09-28.** This log describes the **13:22** preview
> (`03314437…`, 26,831,562 bytes). The artifact has been rebuilt several times since; the
> current one is **`0B8D3F5E458190F49DD38E456ECC7BFE11F341484C8090012559A86FFE8D93A0`**,
> **29,563,451 bytes (28,870 KB)**, built 2026-09-28 01:20. For the current state read
> `design/REPORT_SIGNAL_WAVE1_NEWSPRINT_2026-09-27.md` (§13 covers the burst work).
>
> Three statements below are **wrong as of 2026-09-28** and are corrected here rather than
> silently rewritten, so the record of what was believed when stays intact:
>
> 1. *"Display type is Public Sans 800, not Space Grotesk: that face is not on disk"* —
>    **wrong now.** Space Grotesk 400/500/700 were owner-approved and fetched
>    (`ui/fonts/space-grotesk-latin-*.woff2`), wired into `_build_fonts_style_block()` in
>    `build_theme_matrix.py`, and are in the built artifact (`--font-ui` leads with it;
>    `document.fonts.check` verified).
> 2. The palette paragraph describes the **original** bone/`#F2EFE5` + cobalt `#2952FF`
>    starter set with acid yellow and coral. The owner's add-on **replaced** that set with
>    newsprint `#F4F1EA` / paper `#FFFDF7` / ink `#121212` / electric blue `#1F3BFF` and
>    dropped the other pigments. The add-on is authoritative.
> 3. The contrast figures in that paragraph (`bone #F2EFE5 on cobalt`, `ink on acid
>    yellow`) belong to the superseded palette and no longer describe the build. Current
>    measured pairs are in the wave report §8, produced by `tools/sb_contrast.cjs` in the
>    browser.
>
> Also superseded: "Not done" items 1–2. `tools/desk_audit.cjs` **was** run on the preview
> and completed green (exit 0, 10/10 screens, `errs=0`, `tiny=0`).
>
> **Owner constraint in this file still stands and was missed by a later executor:** the
> "Laptop only. Do not spend further work on a phone pass" note below. The owner re-affirmed
> it on 2026-09-28.

Owner dispatch 2026-09-27: build the visual prototype on the dirty V1 tree, write it only to `market_map_preview_signal.html`, and finish the whole preview without pausing for confirmation.

## Baseline (Task 0) — inspected

- Canonical artifact `market_map_2026-09-25.html`
- SHA256 `DD7E6CDE6DD8F9ABC7F6D3CDC33A90C2CAA6AB84F6E19F682B69B17A9CC1F89C`
- Cold load `views/audit/visual_signal_wave0/`: 1600×1000 and 390×844, 0 console errors, 0 page errors, 0 remote requests, boot about 3.2s
- Today, Flow, Breadth, Map, Setups, and Record painted real session 2026-09-25 data
- Cards capture in Words mode left the 187-card DOM off screen. The scaffold preview (`views/audit/signal_wave0_baseline/1600x1000/today.png`) shows the same card renderer mounted in the hero
- Drawer click on that Words landing did not open a stock drawer. Drawer open is rechecked on the preview
- Pre-existing: Map overflows horizontally at both widths; Setups overflows at 390px; surveillance stamp says the feed is 2 sessions behind
- Partial scaffold kept: masthead hosts, control move in `explore.js`, card FLIP reduced-motion guard. Dropped as behavior: `atlas-regime` loop, explore layout that reserves a full empty viewport over Flow/Breadth/Setups/Record

## Protected facts (do not recalculate)

- Cards: sector → group → industry → `.card` (rank, name, mood, median, breadth, turnover, RS, reactor) → `.chip` (ticker, return, thin tag, strata) → click opens the drawer. Sort is the existing theme sort. `renderWithFlip` moves boxes only
- Flow: beeswarm, lenses, columns, trays, brush, drill. Canvas colours may change; positions and counts may not
- Breadth instruments and order stay. Label size may increase

## This wave

Visual theme, explore-route fix, and the three event motions. No payload, rank, gate, level, or readiness edit.

## Newsprint + Electric Blue — owner add-on 2026-09-27

The owner chose variant B. Tokens in the preview are now newsprint `#F4F1EA`, paper `#FFFDF7`, ink `#121212`, electric blue `#1F3BFF`, up `#007A50`, down `#C8102E`. Acid yellow, coral, lime, and violet are out of the theme. Display type is Public Sans 800, not Space Grotesk: that face is not on disk, and the add-on says to ask before downloading it. Dark mode is not built.

The laptop Today shot after this change is `views/audit/visual_signal_newsprint/1600x1000/today.png`. Surveillance on that build reads 2 sessions behind (source 2026-09-23). Setups reads 323 ready, matching the canonical cold load. The drawer chart threw `hBelow is not defined` when a base label had to be placed; that variable is now declared on every path in `ui/js/chart_tv.js`.

## Owner constraint — 2026-09-27, after the first desktop pass

Laptop only. Do not spend further work on a phone pass. A 390×844 cold load of the final hash happened to report no page-level horizontal overflow, 187 cards, and no console errors. That check is incidental, not a target.

## Preview — built and inspected at 1600×1000

- File: `market_map_preview_signal.html`
- SHA256 `03314437A2F0217F997719EB44A46FF4D266E11C6FCCB3EA39D4F5D36B351B20`
- Bytes 26,831,562. Built 2026-09-27 13:22 with `py -3.12 build_theme_matrix.py --out market_map_preview_signal.html --no-history`
- Canonical `market_map_2026-09-25.html` hash is still `DD7E6CDE6DD8F9ABC7F6D3CDC33A90C2CAA6AB84F6E19F682B69B17A9CC1F89C`
- Session 2026-09-25. 2926 traded, 2552 industry-mapped, 350 ETFs. Same headline counts as the canonical cold load
- Cold load of the preview: 0 console errors, 0 page errors, 0 remote requests
- Inspected screenshots: Today with 187 cards and the inspector rail (`visual_signal_wave2/1600x1000/today.png`), Flow 2,576 rows (`visual_signal_wave1/1600x1000/flow.png`), Map (`wave2/market.png`), Breadth MBI plus the 50/200 DMA chart (`wave1/breadth.png`), Setups (`wave2/setups.png`), Record (`wave2/record.png`), drawer for NURECA with the chart and a withheld plan (`wave2/drawer.png`)
- Nav on the laptop width shows Today, Breadth, Map, Setups, Record, More. Status reads OFFLINE · EOD. The regime dot does not pulse
- Card count on Today is 187, matching the canonical cards DOM. Flow’s corner line is 2,576 rows shown
- Contrast pairs checked by relative luminance, not by a browser probe: bone `#F2EFE5` on cobalt `#2952FF` is 4.87:1; ink on acid yellow is 15.12:1; up `#106D43`, down `#BA2449`, and warning `#955300` on bone are 5.55, 5.31, and 5.19
- `node tools/breadth_flow_test.cjs`: 169 passed, 0 failed. `heatmap_test.cjs`: 100 passed, 10 failed. The failures are the pre-existing 720-vs-832 canvas box; the signal branch is off in that harness and the locked palette hex still matches
- `hero.css` is 23,321 bytes. The signal block is the visual delta and is under the 150 KB wave budget

## Not the same payload as the canonical file

`py -3.12` has no pyarrow and no PyYAML. `--no-history` plus those missing libraries drops parquet-backed history. The preview therefore says surveillance is unavailable, where the canonical stamp says the feed is 2 sessions behind. Setups on the preview reads 263 ready; the canonical cold load read 323 ready. Track-record rows still render, and the builder warns the record ends 2026-09-22. Do not treat those count differences as a visual-theme change.

## Not done

- `tools/desk_audit.cjs` and `tools/visual_audit.cjs` were not run on this hash
- Paint, explore, mode-parity, and journal probes still hard-code `market_map_2026-09-25.html`, so they were not used as proof of this preview
- Reduced motion is in CSS and in the card FLIP guard. It was not driven with a `prefers-reduced-motion` browser session
- RRG, Matrix, Themes, Health, and Settings received the same tokens and were not given their own screenshot pass
- Canonical HTML was not rebuilt. The owner has not closed the visual direction
- No trade calculation, rank, gate, level, or readiness logic was edited
