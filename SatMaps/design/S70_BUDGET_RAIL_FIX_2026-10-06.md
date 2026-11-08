# S-70 — budget-paused sheet had no risk summary; fixed, rebuilt, re-probed

Attribution-ID: attr-satmaps-s70-budget-rail-orch22-20261006-001

**Status: S-70 stays RUNNING.** This fire closed one real product defect in the
S-70 lane and rebuilt/re-probed on a hash-bound artifact. The owner's
composition/spacing/colour judgment is now partly discharged for the `budget`
state only; the other states and S-16/S-73 remain open, so the node is not DONE.

## The defect

The single failing check in `views/audit/s70/orch21/cash/s70_cash_render_report.json`:

```
budget: rendered remaining matches cap - used (98800)   ::  (empty detail)
```

`cash` and `zero_pack` passed the same check with **identical** `risk_budget`
fixtures (cap 100000, used 1200, proposed 0, remaining 98800). The only
difference between the three fixtures is `report.gate.state`:

- `cash` / `zero_pack` → no `gate` → `resolveState` returns `ready`
  (`ui/js/analyst.js:95`)
- `budget` → `gate.state === "over_budget"` → returns `budget` (`:94`)

So all three carry the same numbers and the same `posture: "Cash"`, but the
`budget` one rendered a **different surface**.

Root cause: `briefingSheet` early-returned for every non-`ready` state at
`ui/js/analyst.js:572`, so the summary rail — the block that renders
`budgetMeter`, `positionsBlock` and `confidenceMeter` — was never reached. Vision
on the orch21 capture confirmed the visible consequence: the sheet showed
`OVER BUDGET / Assistant paused · over budget / spend cap: not set` and **no
rupee figure at all**. A user asking "so how much risk budget is left?" on a
paused day got prose, while the same question on a Cash day got the meter.

## The fix

`ui/js/analyst.js` — the `budget` state now builds the same `.an-layout` main +
rail structure the ready path uses, scoped to `budget` with a non-withheld
`risk_budget`. Deliberately **not** applied to `withheld`: there the numbers are
precisely what the validator refused, so they stay in the technical disclosure
and must not reappear as a rail.

`tools/test_s70_briefing_ui.cjs` — 12 new checks (block §3b), covering: rail
present, meter present, legend present, cap shown, remaining equals cap − used,
the audit's literal ₹59,685 absent, no proposal card, confidence refusal still
visible, exactly one main column and one rail, the main column is not empty, and
the withheld state still shows **no** budget meter while keeping its disclosure.

## RED / GREEN, twice

| Run | Result |
| --- | --- |
| fix v1 + new tests | **118/118 pass** |
| v1 reverted (`if (false)` guard), tests kept | **112/118 — 6 FAIL** |
| fix v1 restored | 118/118, byte-identical to backup (`diff -q` clean) |
| fix v2 (notice moved into `.an-main`) + geometry test | **120/120 pass** |
| v2 reverted (`gateMain.appendChild` removed), tests kept | **117/120 — 3 FAIL** |
| fix v2 restored | 120/120 pass |

The v2 revert also failed the pre-existing `budget: prints 'OVER BUDGET'` and
`budget: prints its reason` checks, because hoisting the notice out of the layout
also broke the existing state-content assertions. Both regress sets are the
product change, not the test.

## A residual the vision read caught and the DOM settled

Vision on the first fixed capture reported `cap ₹1,90,000`. The fixture says
`cap_rs: 100000.0` and the render check asserts remaining 98800. Disagreement
between a pixel read and a numeric assertion is settled by the DOM, not by
choosing one (DEC-092). `tools/_s70_budget_dom_dump.cjs` printed the real text
nodes:

```
cap ₹1,00,000 · used (open heat) ₹1,200 · proposed ₹0 · remaining ₹98,800
```

**Certain: the vision read was wrong; the product is right.** Second route:
1200 + 0 + 98800 = 100000 = cap.

The same dump found a defect vision could not have: `.an-main` measured
**836 × 0 px** — a full-width dead void beside a populated rail, i.e. the rail
fix had merely relocated the emptiness. v2 puts the state notice inside
`.an-main`; a `mainIsPopulated` assertion now guards it. Measured after v2 on
orch23 (see below).

## Artifacts

- `views/staging/ux_s70fix_20261006_orch22.html`, SHA256
  `2f0bc9351f6b33a8e4c0b9e397ad3fbb4d743040a446e1267bc6496f21cc4df2`,
  41 380 KB, **2 950 traded** — passes the DEC-090 tripwire (>2000 traded,
  >25 MB). `EMPTY zone`/degenerate: 0 matches in the build console.
- `views/staging/ux_s70fix_20261006_orch23.html` — rebuilt after the v2 layout
  change; sha recorded in the continuation section below.
- Canonical `market_map_2026-10-05.html` untouched: sha
  `756ba2ebad9d425ebbaeb8790e7cf0c78baaa219d17d7c0b8e0f6829c7d9cce9`. No promotion.

Probes on orch22 (`views/audit/s70/orch22/`):

| Probe | Result |
| --- | --- |
| `tools/s70_v70_mech_probe.cjs` | **30 pass / 0 fail** (was 28 checks; the 2 extra are this fire's) |
| `tools/s70_cash_render_check.cjs` | **21 pass / 0 fail** (orch21 was 20/1 — the defect) |
| `tools/s70_cold_review.cjs` | **72/72 PASS** |

## Judgement recorded (this fire, `budget` state only)

- **Composition: pass.** Main column + right summary rail, the preview's shape.
  Measured: rail at x=1074, w=300; main at x=226, w=836; scrollW 1600 =
  clientW 1600, no horizontal overflow.
- **Spacing: pass after v2.** In v1 the empty main column was a dead 836×0
  region (above). v2 fills it with the notice.
- **Colour: pass.** Heading `Briefing` computed fg `rgb(18,18,18)` on bg
  `rgb(255,253,247)` at 20px — dark ink on paper, the V70-01 failure mode
  (dark-on-dark) is absent. Confidence shows `UNCALIBRATED`, never a rate.

Per DEC-092 these judgements are corroboration recorded next to DOM/numeric
evidence, not the evidence itself.

## Not done / open

- **The `budget` state is the only state judged visually this fire.** ready,
  withheld, stale, generating/cancel, unavailable, empty, conflict, Cash,
  missing-plan, Health and journal placement still lack a fresh paired visual
  judgement on a current artifact. The prior orch17/orch21 receipts are on
  earlier artifacts and this note does not inherit them.
- **Journal placement and Health** were not captured at all this fire.
- No provider/model admission, no live data, no efficacy or calibration claim.
  Confidence stays UNCALIBRATED.
- S-16 and S-73 untouched.
- `tools/_s70_budget_dom_dump.cjs` is a diagnostic, untracked, not a gate.

Risks: the fix changes only the `budget` render path; `cash`/`zero_pack` were
already correct and are unaffected. The visual judgements come from one desktop
width (1600×1000); the 1280 laptop layout for this state was not judged. Money
arithmetic is untouched — the meter renders values it read, and remaining is
cap − used by the existing formula.