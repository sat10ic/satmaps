# S-70 — V70 mechanical re-probe on orch17 + the V70-06 evidence defect fixed

Attribution-ID: attr-satmaps-s70-v70-mech-orch17-20261006-001

**Status: S-70 stays RUNNING.** This fire closed the *mechanical* half of the owner
audit's V70 findings on a hash-bound artifact and repaired a defect in the probe
itself. It did not complete the owner-facing composition/spacing/colour judgment,
so the node is not DONE.

## Artifact under test

- `views/staging/ux_s70fix_20261006_orch17.html`, SHA256 `78a291a55cbb2c3247aae2eb34428e6b3ad00dce7a5607e97df3e3e14a732b76`.
- Built 2026-10-06 10:10, i.e. AFTER the `ui/js/analyst.js` / `ui/css/analyst.css`
  fixes at 09:45. The prior audit judged **orch09**, so this is a genuinely new
  artifact, not a re-read of the before-state.
- Canonical `market_map_2026-10-05.html` untouched; canonical sha remains
  `61eee99843986e95…`. No promotion.

## What was measured

`tools/s70_v70_mech_probe.cjs` run in FOREGROUND against orch17 →
`views/audit/s70/orch17/mech2/s70_v70_mech_report.json`: **28 pass / 0 fail**.

| Finding | Measurement |
| --- | --- |
| V70-01 contrast | heading 18.42:1 (fg 18,18,18 on 255,253,247); Moves link 5.95:1 — both from computed styles |
| V70-02 composition | one main column, rail right, risk budget + positions both in the rail, 3 proposals in the first viewport, no horizontal overflow at 1600 or 1280 |
| V70-03 plan bar | 2 filled segments, classes `an-pb-risk` + `an-pb-reward`, all three levels labelled |
| V70-04 copy | primary reads "Report withheld. A confidence rate was given before testing was complete. A proposed stop was below the allowed stop."; jargon check false; technical disclosure present |
| V70-05 stamps | CLAIM WITHHELD word bg `rgb(18,18,18)`; hatch retained on the parent, not on the text surface |
| V70-06 drawer | drawer open 560×1000, chart visible, Analyst row on COFORGE (a name that HAS a proposal), not the empty row |

Cold review on the same artifact: 72/72 PASS
(`views/audit/s70/orch17/review.txt`).

## The probe was wrong (V70-06)

The first orch17 probe run reported V70-06 fully green. A visual read of
`s70_mech_drawer_open_1600.png` showed **no drawer at all** — only the briefing
modal. The probe's DOM assertions were all true while the capture showed nothing,
which is precisely the failure mode V70-06 was raised about.

Cause: `inject(page, "ready")` leaves `#analyst-sheet` mounted, and the drawer
opens *under* it. Bounds/visibility checks pass regardless of z-order.

Two repairs, both in `tools/s70_v70_mech_probe.cjs`:

1. Close the sheet via `SatMapsAnalyst.closeSheet()` before the drawer capture.
2. Add a **top-element hit-test** (`elementFromPoint` at the drawer's own centre
   and the row's centre) so a covered drawer fails. New check
   `V70-06 the drawer is NOT covered by an overlay in the capture`.

Re-run: 28/28 with `sheetMounted:false`, top element `DIV.drawer-section-title`.
Vision on the new capture confirms a genuinely open COFORGE drawer with the PLAN
block, the ASSISTANT BUY row, the conflict line and Accept/Dismiss actions.

## Drawer "no published plan" — investigated, NOT a defect

The vision read flagged PLAN showing `— (no published plan)` and the chart saying
"Price scale is not available". Traced with `tools/_s70_plan_join_diag.cjs` and
`tools/_s70_plan_fields.cjs`:

- The artifact payload has 2602 rows; **1083 pass** the `levels.js:44` plan gate
  and 911 produce a full plan.
- COFORGE, TRIDENT and LTF have **no `planPivot` / `planStop`** in the payload, so
  `computeLevels` returns null at `ui/js/levels.js:44` by design.

So the drawer's unavailable PLAN is the engine's honest answer for those names,
not a broken analyst→drawer join. No money maths was touched. The earlier
"no published plan" reading from a diag that used the wrong `computeLevels`
signature (null for all 2602 rows) was a false alarm and is discarded.

## Not done / open

- **No composition/spacing/colour judgment is claimed.** Per DEC-092 vision is
  corroboration only; this note records what was looked at, not acceptance.
- States not captured on orch17: generating/cancel, stale, budget, unavailable,
  empty, conflict-only, Cash fixture consistency, journal placement, Health.
- The audit's **Cash fixture still showing proposed risk ₹59,685** is unresolved.
- No fresh build was run this fire; orch17 was re-probed as-is.
- S-16 and S-73 untouched.

Risks: the orch17 artifact was produced by a prior fire and this note did not
re-derive its build provenance; the build input was resolved
(`sec_bhavdata_full_05102026.csv`, baseline 2950 traded) but not re-run. The
mechanical probe covers the named V70 checks only and cannot clear the node's
visual-parity bar. The two `_s70_*_diag.cjs` tools are diagnostic, not gates.
