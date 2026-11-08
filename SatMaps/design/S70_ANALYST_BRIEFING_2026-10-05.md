# S-70 — Analyst briefing proposal and journal UI (2026-10-05)

Implements `design/LLM_ANALYST_DESIGN_2026-10-04.md` §§3, 7–9 against the preview
`design/previews/newsprint_analyst.html` / `newsprint_analyst.css`, consuming the
**S-69 contract** (not a fork) and the S-66 gate semantics recorded inside it.

## What was built

| File | Role |
|---|---|
| `ui/js/analyst.js` | `window.SatMapsAnalyst` — states, posture gauge, plan bar, size bar, proposal cards, budget meter, confidence meter, journal, surfaces |
| `ui/css/analyst.css` | family `an-*` on shared newsprint tokens |
| `tools/s70_analyst_service.py` | builds labeled fixture documents through the **real** S-69 module (host-side) |
| `tools/test_s70_briefing.py` | service + document-shape tests over those fixtures |
| `tools/test_s70_briefing_ui.cjs` | DOM tests (jsdom-free node stub) over `ui/js/analyst.js` |
| `tools/s70_cold_review.cjs` | browser cold review + true-viewport shots + paired reference captures |

## Where it lives (design §7 — no new TODAY panel)

| Surface | Element | Implementation |
|---|---|---|
| Masthead | `Briefing` button next to Ctrl K / Settings; dot only when a report exists for THIS build hash | `mountButton`, `refreshDot` |
| Briefing sheet | posture banner, market read, ranked proposal cards, positions, risk budget, confidence, footer | `briefingSheet`, `openSheet` |
| TODAY Moves strip | ONE line `Assistant: N proposals · posture X →` linking to the sheet | `movesLink` |
| Stock drawer | `Assistant` row under the **unchanged** PLAN section: verdict, invalidation, conflict, Accept/Dismiss | `drawerRow` |
| Health | model / prompt / tokens / spend / last run / validator rejections / pause + last journal entries | `healthBlock` |

## Honesty invariants (the point of this node)

1. **PROPOSAL · NOT AN ORDER** is stamped in the sheet header; `Accept to plan`'s
   tooltip states it is not a fill, not an order, arms no alert. The journal row
   records `is_fill:false, is_order:false, arms_alert:false` — testable.
2. **Accept/Dismiss is append-only** in `localStorage` under `satmaps_analyst_journal_v1`,
   each row carrying `consent` + an **immutable `plan_snapshot`** of the engine
   numbers at consent time (entry/stop/target/shares/risk). Nothing is re-derived later.
3. **No order or network side effect** — the module contains no `fetch`, no
   `XMLHttpRequest`, no `WebSocket`, no `navigator.sendBeacon`, no timers. Static scan only.
4. **Engine vs generated quantities stay separate.** The engine plan is plain mono
   with a ✓ only when a printed number equals a supplied field; generated prose sits
   on the hatched `GENERATED TEXT` block. The size bar prints engine shares and the
   assistant's down-scaled number separately (`▼ down-only · ceiling ×1.00`).
5. **Rank conflict** is its own dashed block (`CONFLICT · engine vs assistant`).
6. **Confidence never prints a rate while C4 is unresolved.** `UNCALIBRATED · n=0`
   is hatched; the footer carries `calibration: not decided — no rate printed`.
7. **Unknown is never zero**: `known()` prints `unavailable`; the withheld budget
   block names its reason instead of substituting an account value.
8. **Cash with no proposals is a valid answer**, stated as such (not as a failure).
9. **No preview dummy data in production.** The product renders the S-66 recorded
   default OFF refusal; every live-looking capture is a labeled fixture built through
   the real S-69 module and injected, never written into the artifact as data.

## States implemented (design §9)

ready · generating (stepped skeleton + cost + **Cancel**) · out-of-date (dimmed,
old text never shown as current) · claim withheld (validator) · unavailable
(off/quota/timeout/offline) · over budget · empty (pack, no report) · Cash ·
withheld plan shown as WATCH only · conflict · UNCALIBRATED.

## Limitations (recorded, not smoothed)

- Product OFF renders the refusal; nothing in the artifact runs a model.
- The paper-outcome ledger and calibration screen are **S-71's** node, not this one;
  this node only renders `UNCALIBRATED · n` from the report document.
- Positions render whatever the report document declares under the existing exit
  policy; the policy engine itself is unchanged product code.
- Rate limits / spend use are not measured (no provider admitted); Health prints
  `not set` refusals from C5.

## Reversal

Remove the `analyst.js` / `analyst.css` embedding block from
`build_theme_matrix.py` and the three mount calls from `app.js` / `today.js`;
the surfaces are additive and own no engine code.