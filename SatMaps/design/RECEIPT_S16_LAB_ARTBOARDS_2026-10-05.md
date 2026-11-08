# RECEIPT — S-16 Lab screen artboards 18a–18g (2026-10-05) — PARTIAL

Attribution-ID: `attr-satmaps-s16-lab-artboards-20261005-orch01`
Model: `space-bunny-free` · host_tool: Hermes desktop (orchestrator-executed lane; owner directive 2026-10-05: no subagents)
Node: S-16 (G5) · spec §6.4 · references: `design/previews/newsprint_lab.html`, `newsprint_screens.html`, `design/previews/screens/18a…18g`

**Status: NOT DONE.** Structure and honesty verified; the visual reconciliation half is still open. This
receipt records what is proven and what remains, so the next pass inherits evidence rather than a claim.

## 1. Tooling (new)

| File | Role |
|---|---|
| `tools/s16_lab_pair_review.cjs` | 18a + 18e paired render at 1600/1280, structure presence from the DOM, honesty scan |
| `tools/s16_lab_artboards.cjs` | 18b/18c/18d/18e/18f/18g pairing by the Lab's OWN contract handle |

## 2. What is proven

All **ten** reference artboards are on disk (18a/18b/18c/18d/18e/18f/18g + night variants for 18a/18e) and
are paired into `views/audit/s16/` at the same 1600 viewport as the product.

**All six remaining artboards exist in the product**, located by the Lab's own contract
(`addArtboard()` stamps `data-lab-artboard="18x"` + `id="lab-v1-artboard-18x"`, lab.js:3551). For each:
the artboard renders with content (>40 chars), has real size, and **states its own honesty status**
(`unverified` / `not evaluated` / `unavailable` / `no admitted` / `rejected` / `insufficient`).
**38/40 checks pass.**

A first probe pass reported 18c/18d/18f/18g as "design-only" — that was **my probe guessing class
names**, not missing product. The surfaces were there the whole time (lab.js:3941 overlay, 4159 policy
grid, 4224 ledger timeline). The probes were rewritten against the real contract. Recorded because
"the surface doesn't exist" is exactly the kind of wrong finding this audit pass is supposed to prevent.

## 3. Defect found and fixed — F15 (P2, layout)

`.lab-board` declared `overflow-y: auto` only. Its `columns: 7` multicol children propagated sideways, so
**the entire Lab page scrolled 44 px past the viewport at BOTH 1600 and 1280**
(`lab-board` scrollWidth 3952 vs clientWidth 1532 — a 2420 px excess).

Fix in `ui/css/lab.css`: `overflow-x: auto` + `overflow-wrap: anywhere` on `.lab-board`, so the scrollbar
lives inside the panel and long tokens wrap instead of widening a column. Logged as F15 in
`design/AUDIT_OWNER_TEXT_PASS_2026-10-04.md`.

This was invisible to every prior probe because the *numbers* were fine and the page still rendered —
only a geometric check at both viewports catches it.

## 4. What is NOT done (open)

1. **The visual reconciliation itself.** Structure is proven from the DOM; the human-facing comparison
   of each artboard against its reference PNG has not been done. This is the node's actual bar.
2. **The overflow fix is unverified in a built artifact.** orch04 (measured: still 1644 px) predates the
   fix; the rebuild carrying it was still running when this receipt was written.
3. 18b–18g were paired but not individually reviewed for composition/terminology vs their artboards.

## 5. Evidence

`views/audit/s16/` — `s16_pair_review_report.json`, `s16_artboards_report.json`,
`s16_reference_18{a,b,c,d,e,f,g}_1600.png`, `s16_product_18a_lab_overview_{1600,1280}.png`,
`s16_product_lab_full_{1600,1280}.png`, consoles at `views/audit/s16_console_20261005.txt` and
`views/audit/s16_artboards_console2_20261005.txt`.

## 6. Reversal

Delete the two tools and the `.lab-board` CSS block. Nothing else depends on them.