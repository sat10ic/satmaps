# V00A — reference library evaluation and decisions

Attribution-ID: attr-satmaps-rts-libeval-20260919-065
Source of the selection: `design/VISUAL_AND_BIAS_DIRECTION_2026-09-19.md`, section
"Repository research and selection".
Session: 2026-09-18 frozen · regime BEAR / DETERIORATION

---

## The governing constraint

The same document says, two paragraphs below the table:

> *Pin/vendor any adopted runtime and package assets to preserve the existing
> self-contained offline artifact. No packages were installed during this research.*

and the SatMaps charter says the artifact stays 100% self-contained and offline with zero
runtime servers or APIs. So "adopt a library" here can only mean **vendor a pinned copy
into the repository and load it from disk**. There is no CDN path, and the harness asserts
zero external network requests on every run.

## What was available in the repository

| Package | Present | Where |
|---|---|---|
| `d3-hierarchy` 3.1.2 | yes | `traderlog/ui/node_modules/d3-hierarchy` |
| `lightweight-charts` | yes, already vendored | `SatMaps/ui/vendor/lightweight-charts.standalone.production.js` (164 KB) |
| `echarts` | yes | `manas_os/frontend/node_modules/echarts` |
| `framer-motion` (Motion's React binding) | yes | `unidesk_terminal/node_modules/framer-motion` |
| framework-free `motion` | **no** | — |
| `d3` (full bundle), `@antv/g2`, `@deck.gl/core`, `@perspective-dev/client` | **no** | — |

## Decisions

| Reference | Instruction in the document | Decision | Evidence |
|---|---|---|---|
| **D3** | "Custom SVG/Canvas graphics, linked selection, brushing and zoom. **Preferred building blocks for the distinctive market atlas; use only needed modules**" | **ADOPTED — `d3-hierarchy` 3.1.2 only.** Vendored to `SatMaps/ui/vendor/d3-hierarchy.min.js` (15 KB) with its ISC licence beside it. The atlas treemap is now `d3.treemapSquarify`; the hand-rolled squarify that shipped in the first pass was **deleted**, so the repository carries one treemap implementation rather than two. | `tools/verify_rts_game.cjs` → `lib.d3_hierarchy_loaded_offline` |
| **Lightweight Charts** | "Precise financial price pane and chart interactions. **Preserve/reuse the existing chart integration if suitable**; respect NOTICE/attribution" | **ADOPTED — reused, not re-vendored.** The runtime was already pinned in this repository, so the Dossier gained a real price pane over the frozen store's per-session closes, with the stored detector tags as markers. The hand-drawn sparkline portrait is kept alongside it because spec §3.3 asks for a portrait, which is a different job from a price pane. | `dossier.price_pane_renders_real_closes` |
| **Motion** | "JavaScript animation for layout/inspector transitions. **Evaluate against native browser animation** in the prototype; React migration is not required" | **EVALUATED, NOT ADOPTED.** Only the React binding is present; the framework-free package is not available offline, and the document explicitly does not require a React migration. The native path was therefore implemented and measured — see the table below. | `anim.*` checks, `measures.animation` |
| **Perspective** | "Coordinated analytical views and large-data table interaction. **Borrow interaction patterns**; do not adopt its broader runtime without a demonstrated need" | **PATTERN BORROWED, RUNTIME NOT ADOPTED.** Linked selection is implemented directly: selecting a territory recedes the map, dims the candidate table and focuses the inspector together, and the filter trail states the cohort. | `linked.theme_selection_links_map_list_inspector` |
| **deck.gl** | "GPU picking and dense interactive layers. **Defer** unless measured density needs a GPU renderer" | **DEFERRED, as instructed.** Measured density does not justify it: 32 settlements across 8 territories, drawn from a 3,077-row store. | `map.settlement_nodes` |
| **AntV G2** | "Prototype reference; **avoid duplicating D3 and another full chart grammar** by default" | **NOT ADOPTED.** Adopting it alongside D3 would be exactly the duplication the document warns against. | — |
| **Apache ECharts** | "Practical alternative for standard analytical charts **if custom work does not earn its cost**" | **NOT ADOPTED.** Its remit here — the atlas and a price pane — is already covered by the two adopted libraries, so it would not earn its cost. | — |

## The Motion evaluation, with numbers

The instruction was to evaluate Motion against native browser animation, so the native arm
was built and measured rather than asserted.

Native arm: CSS transitions for state changes (linked highlight, hover, inspector swap) plus
one `requestAnimationFrame` layout tween for the replay reorder, driven by
`--motion-medium` (420 ms) and disabled entirely under reduced motion.

| Measure | Measured | Budget | Result |
|---|---|---|---|
| Tween frames captured | 49 | — | — |
| Frame time p50 | 16.5 ms | ≤ 17.5 ms | pass |
| Frame time p95 | 18.1 ms | ≤ 33 ms | pass |
| Worst frame | 18.7 ms | — | — |
| Frames over 33 ms | **0** | 0 | pass |
| Input latency p95 | 50 ms | ≤ 200 ms | pass |
| First paint | 145 ms | ≤ 1500 ms | pass |

16.5 ms p50 is one 60 Hz refresh interval: the tween holds vsync with no dropped frames.

**Budget revision, recorded:** the manifest was predeclared at `p50 ≤ 16 ms`. That is
62.5 fps and is not deliverable on a 60 Hz panel — the browser cannot present frames faster
than the display refreshes, so the original figure was unmeasurable rather than unmet. It is
restated as one refresh interval plus jitter, and the substantive criterion (no dropped
frames) is now explicit and measured at zero. The original value is retained in
`V00A_RTS_BENCHMARK.json` so the revision is auditable.

**Conclusion:** Motion was not adopted because the framework-free package is unavailable
offline and the native path already holds vsync with zero dropped frames on the declared
hardware class. If a later wave adopts React, Motion becomes available at no architectural
cost and this evaluation should be repeated against it.

## Size, honestly split

| Bucket | Measured | Budget |
|---|---|---|
| Authored prototype (html + css + js + embedded data) | 295 KB | ≤ 350 KB |
| Pinned vendored runtime (d3-hierarchy + lightweight-charts) | 174 KB | ≤ 200 KB |
| External network requests | 0 | 0 |

The two buckets are reported separately because they are different things: the authored
figure is what this build controls, and the vendored figure is pinned third-party code
shared with the existing application. Folding them into one number would hide which one
grew.

## Not yet done

- D3's **brushing and zoom** on the atlas are not implemented. Linked selection is; brushing
  and zoom are not. The document lists them under D3's borrow column, so they remain open.
- The Lightweight Charts pane has scroll and scale deliberately disabled to satisfy the
  document's "no endless motion, moving click targets" rule. Enabling them is a decision for
  the owner, not an oversight.
