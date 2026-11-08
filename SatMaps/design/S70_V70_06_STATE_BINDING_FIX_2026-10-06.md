# S-70 — V70-06 root cause: `window.STATE` is never a thing in the browser

Attribution-ID: attr-satmaps-root-s70-v7006-state-binding-20261006-001

## Verdict

**Real product bug, found and fixed.** The Analyst drawer row could never match a proposal. Every stock that genuinely had one printed *"no proposal for this name in this briefing"*. This is the second browser-only defect in this module after the `SVGElement.className` crash, and it survived a 108/108 node suite for the same reason: the stub modelled a browser the product does not run.

## Root cause

`ui/js/app.js:722` declares:

```js
const STATE = {
```

In a **classic** script, a top-level `const` is created in the *global lexical environment*, not on the global object. So:

- other classic scripts reach it as a bare `STATE` identifier — **works**;
- `window.STATE` is `undefined` — **always**.

The builder inlines every module into separate classic `<script>` blocks (`build_theme_matrix.py:11572-11589`), so `analyst.js` sits in its own script and can only see the lexical binding. `ui/js/analyst.js:723` read:

```js
var sym = (window.STATE && window.STATE.selectedSymbol) ? window.STATE.selectedSymbol : null;
```

which always evaluated to `null`. With `sym` null, the `.filter()` at line 724 matches nothing, `p` is undefined, and the row takes the "no proposal" branch.

Corroboration that the value existed and only the read was wrong: the mechanical probe found `COFORGE` **both** in the injected report's proposals **and** in `DATA.rows` (`inPayload: true`), opened its drawer, and still got the empty row — see the recorded failure in `views/audit/s70/orch10/mech/s70_v70_mech_report.json`.

## The stub defect that hid it

`tools/test_s70_briefing_ui.cjs` ran the module as:

```js
new Function("window", "document", src)(global.window, global.document);
```

with `global.window.STATE = { selectedSymbol: "COFORGE" }`. So the test injected exactly the property the browser does not have, and every drawer-row assertion passed against a fiction. The stub had already been hardened once for the same class of bug — `createElementNS` now throws on `className` assignment, with the comment *"A real browser: SVGElement.className is a read-only SVGAnimatedString … which is exactly how the plan-bar crash got shipped once."* The `window.STATE` hole was the remaining instance of that lesson.

## The fix

`ui/js/analyst.js` — a layered resolver, `selectedSymbol()`, used by `drawerRow()`:

1. `window.STATE.selectedSymbol` — correct if a host ever assigns it explicitly;
2. bare `STATE.selectedSymbol`, `typeof`-guarded — the real global lexical binding; a missing or failed `app.js` yields `undefined` instead of a strict-mode throw;
3. `#d-symbol`'s text — `openDrawer` writes the open row's symbol into the drawer header, so the row stays correct even if both bindings are gone.

Sources are ordered by authority and all three are read-only. **No engine, level, sizing or plan arithmetic was touched** — this reads identity only.

The stub was corrected to model the browser: `window` now carries **no** `STATE` property, and the app's `STATE` is passed as a real third `new Function` parameter, i.e. the bare lexical binding, resolving exactly as the browser resolves it.

## RED / GREEN proof

The regression was proved by reverting only the one-line product read while keeping the corrected stub:

| Run | Result |
| --- | --- |
| Fixed code, corrected stub | **108/108 pass** |
| Old code (`window.STATE`), corrected stub | **102/108 — 6 FAIL** |
| Fixed code restored | **108/108 pass**, byte-identical to the backup (`diff` empty) |

The six RED failures are exactly the drawer-row behaviour:

```
FAIL drawer row shows the verdict for the selected symbol
FAIL drawer row shows the invalidation
FAIL drawer row carries the conflict line
FAIL drawer Accept denies arming an alert
FAIL drawer row for a WATCH-only name
FAIL drawer row names the engine reason
```

A test that cannot fail is worse than no test; this one demonstrably can.

## G-01 — evidence-format repair

The owner audit's G-01 lists 14 nodes whose evidence is packed prose/semicolons rather than literal paths, which fails the verifier's file-existence check. Re-measured this turn: **13 of those 14 were already normalised**; only **S-70** still held one packed string. All 16 paths inside it were checked and **all 16 exist** on disk. The entry is split into 16 separate array elements, so `--verify` now tests 16 real paths instead of one fictitious one.

## Files touched

- `ui/js/analyst.js` — `selectedSymbol()` resolver + `drawerRow()` call site.
- `tools/test_s70_briefing_ui.cjs` — stub now models the real global-binding semantics; three test writes moved off `window.STATE`.
- `design/build_graph_spec_v1.json` — S-70 evidence split into 16 literal paths (via `design/spec_loop.py`, never a raw JSON round-trip).

## Not done / limits

- **No rebuild and no browser re-probe of the repaired artifact.** The mechanical probe result quoted above is the *pre-fix* orch10 run that surfaced the failure; the fix is proven by the RED/GREEN node regression, not by a fresh Playwright capture. A fresh build + probe is owed before S-70 clears V70-06.
- `tools/s70_fixture_docs.json` is a stale single-document fixture; the suite needs the `s70_fixtures.json` state map and is currently invoked with it explicitly. Left in place, not deleted — it is untracked and another probe may reference it.
- V70-01 through V70-05 were verified as already repaired **in source** (scoped header colours, main-column + rail layout, segmented plan bar, plain withheld copy, solid-patch stamps), but their acceptance still rests on the same un-rebuilt artifact, so no visual pass is claimed.
- No provider/model admission, no live data, no trading-efficacy claim. Confidence remains UNCALIBRATED.
- The full-tool findings (F-01, F-02, F-03, CARD-04) were already closed by UX-01 this session and were not re-opened; S-57 moved to DONE, which the prior run's script had listed as RUNNING.

Risks: the `#d-symbol` fallback is a DOM read, so a drawer opened by a path that never writes that header would fall through to "no proposal" — an honest refusal, not a wrong match. The stub still cannot prove keyboard focus behaviour in a real browser; that remains owed to S-73.