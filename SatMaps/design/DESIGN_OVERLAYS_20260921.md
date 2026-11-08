# DESIGN: dynamic surfaces — the overlay ("pop-up") fabric

Owner directive 2026-09-21: start adding the dynamic nature to the desk — surfaces that open and close
within the same screen. The stock pinning/comparison surface becomes a POP-UP, never a fixed section;
the same treatment applies to other similar elements (program below). This note is the law; every
conversion cites it.

## Why this is consistent with the desk

- SPEC already calls compare "on demand" (dossier row), "comparison tray holds two selected entities"
  (Inspector and compare), "compare selects up to two" (heat hero), "Compare overlays require a
  deliberate C/compare action and named scale" (chart). The current build ships compare STATE
  (`compareIds`, `compare.toggled`, `C` key) and a one-line stub in the inspector — no surface.
- The desk already opens/closes in place elsewhere: the W/A/S command forms and the non-modal coach.
  The overlay fabric generalizes that behaviour instead of inventing a new interaction language.

## The law (all overlays)

1. Open and close inside the same screen. No route change, no navigation, no fixed always-on section.
2. Opening is ALWAYS a deliberate action (button, `C`, Inspect). Overlays never auto-open, never
   re-open after close in the same session, never stack (one at a time; opening closes the previous).
3. Close paths: visible Close control + Escape + backdrop click. Closing NEVER loses state (the pin
   set, compare set, filters and records survive open/close cycles).
4. Focus discipline: focus moves into the overlay on open (first meaningful control), is trapped while
   open (Tab cycles inside), and RETURNS to the invoking element on close. Same for keyboard routes.
5. Aria: `role="dialog"`, `aria-modal="true"` (modal overlays), `aria-labelledby` the visible title,
   close control >= 44x44px with a plain-text label ("Close").
6. Motion: the panel budget (180ms) at most, state-carrying only (open/close), killed entirely under
   `prefers-reduced-motion: reduce` (content still appears/disappears instantly).
7. Display-only by definition: an overlay shows or groups declared information; it never decides,
   ranks, sizes or acts. The W/A/S decision flow keeps its own forms.
8. Pixel paperwork styling: desk tokens only (panel background, 4px border, offset shadow, radius 0),
   16px body floor, no new colours, no decorative motion. A pop-up is a paper slip on the desk.
9. Scroll: modal overlays freeze background scroll (restored on close); tall overlay content scrolls
   inside the panel. Z-order: above sticky chrome.
10. Tested per overlay: open/close cycle, Esc, focus trap + return-to-invoker, aria attributes,
    reduced-motion parity, state survival, and never-auto-open.

## API contract (what the primitive exposes; conversions consume it)

`window.DeskV2Overlay.open({ title, body (Node), labelledBy?, modal (default true), onOpen?, onClose? })`
`window.DeskV2Overlay.close(reason)` / `.isOpen()`
Returns nothing; the caller builds the body DOM (same discipline as other views: tokens only, 16px
floor, declared content only).

## Conversion program (each lands in the node that owns the surface)

| # | Surface | From | To | Node |
|---|---------|------|----|------|
| P1 | Pin / compare tray | inspector stub line, no surface | pop-up tray: pinned name + up to two compare entities, synchronized cursor, named scales | SELECTION_FABRIC (first consumer) |
| P2 | Recorded decisions | fixed `dv2-cand-records` box in the decision footer | "Decisions" drawer pop-up (append-only list, same content) | candidate follow-up slice |
| P3 | Candidate queue / "all names" | inline expansion | picker pop-up (searchable, display-only order) | SELECTION_FABRIC follow-up |
| P4 | Heat "why this group?" / near misses | not built yet | evidence pop-up | THEME_HEAT_SEMANTICS |
| P5 | W/A/S command forms | custom open/close today | restyle onto the primitive, behaviour frozen | later polish slice |

Leave exactly as they are (already correct): the non-modal Context Coach (SPEC: non-modal, in normal
flow), the source-strip collapse ("Show/Hide source details"), raw drills (`<details>` disclosures),
the scale-details disclosure. Disclosures for reading stay inline; overlays are for surfaces you
open, use, and dismiss.

## Robustness notes

- 2026-09-21 (F20, logged during SELECTION_FABRIC acceptance): the open-state application (dim + backdrop
  interactivity) rides a requestAnimationFrame callback. In rAF-throttled contexts (headless runs, a tab that
  is not visible at the moment of open, some embedded webviews) the panel can render before the state flips -
  a visible panel with no scrim and no backdrop interactivity until a frame runs. Keep the two-frame
  painted-start trick, but flip the state with a bounded fallback (idempotent, setTimeout 0-50ms guard) so
  open() is correct even when rAF is deferred. Tests keep waiting for [data-dv2-state=open].

## Sequencing

1. Primitive first, standalone: `views/overlay.js` + `styles/overlay.css` + `tests/test_overlay.cjs`
   (new files; no wiring into shell/candidate while the EOD_THEME_HERO slice holds those files).
2. Boot wiring (src.html + builder lists) rides the first conversion slice.
3. P1 lands inside SELECTION_FABRIC; P2-P5 as above.
