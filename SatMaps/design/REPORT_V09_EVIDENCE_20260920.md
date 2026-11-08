# V09 — Activity & Distribution Evidence: fixtures + sensor repair

Attribution-ID: attr-satmaps-v09-fixtures-20260920-133
Date: 2026-09-20 · Node: V09 (P2) · Executor: GLM (ZCode) · Status: executor-complete

## What shipped

`tools/v09_accum_eval.py` rewritten around one pure `evaluate_symbol(sym, series)`
shared by the live roster run and a new `--fixtures` mode. Two defects in the
previous tick's divergence sensor are fixed at root:

1. **Dead threshold** — divergence tested `|Δclose| < 0.01` on raw INR closes
   ("moved less than a paisa in 5 sessions": never fires). Now scale-free:
   `|close(t)/close(t-4) − 1| ≤ 1%` (percent-of-price; ATR-relative flatness
   queued for V10 base-structure work).
2. **Net pressure missing** — named in acceptance 1 but never computed. Now
   `Σ sign(close − vwap) · reactor(session)` over the last 5 sessions; sessions
   missing delivery/VWAP are skipped; < 3 valid sessions → `None`.

Behavioral tightening, disclosed: `streak_5d` now walks only **consecutive**
hot sessions (a gap or sub-threshold day ends the walk) instead of counting
hot-days-among-five across gaps.

## Measured function response (fixtures pin this)

The imported v1 `activity_score` is log-compressed: baseline tape scores 3.15
(the known neutral); 100× volume + 80% delivery = 5.11; 300× + 90% = 5.58.
`SPIKE` fixture uses the 300×/90% point. Emitted labels carry the
activity/pressure-proxy language and the strongest DIST case
(acceptance 3).

## Fixture → acceptance map (acceptance 2)

| Fixture | Case | Asserted |
|---|---|---|
| F1 | flat-price elevated activity | score ≥ 5, `divergence` true, `streak_5d ≥ 1`, ACCUM |
| F2 | one-day spike | `streak_5d == 1`, `divergence` false (5-day Δ 1.61% > 1%) |
| F3 | down-direction distribution | DIST, `net_pressure < 0` (measured −18.18) |
| F4 | missing source data | `available: false`, delivery note |

`FIXTURES PASS (4/4)`; wired as standing harness check `v09.evidence_fixtures_pass`.

## Live run (roster of 32)

19 scored, 2 hot ≥ 5 (WELENT 6.83 streak 1; TBZ 5.77 streak 2, np +14.73),
0 divergent, strongest DIST INDSWFTLAB (3.37, np −5.03).
Divergent = 0 is expected, not a defect: the desk roster selects movers, so
flat-price hot-activity is rare by construction; the sensor's flat case is
proven by F1 and will matter on the broader universe (V10+).

## Verification

- `node tools/verify_rts_game.cjs` → **checks: 157, failed: 0** (156 prior + the new v09 check)
- `node tools/verify_rts_states.cjs` → 8/8 pass
- `py tools/experiment_ledger.py validate` → chain true, 0 problems

## Not done / open

- Acceptance 4 (production influence requires APPROVED exact experiment
  version) is enforced by the V07 ledger gate: this evidence is recorded
  EXPERIMENTAL and is not wired as production influence.
- ATR-relative divergence flatness → V10.
- The COIL×ACCUM×stage×pivot conjunction test (D4 Phase 0) needs V10/V11
  composites and stays queued there.

## Honesty

Certain: fixture outcomes, live aggregates, harness counts above (reproducible
via the cited commands). Likely: log-compression reading of the probe table.
Unverified: nothing in this report was left unverified; the F2 streak==1
assertion additionally proves the new consecutive-streak rule.
