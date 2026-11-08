# GATE CHANGELOG — Desk V2

Owner sign-off record. Per `design/HERMES_HANDOFF_DESK_V2_STEP_BY_STEP_2026-09-26.md`
Step 7: *"Send the owner the TODAY, drawer, Explore → Breadth and All setups screenshots
plus the audit JSON. Log their quoted words in `GATE_CHANGELOG.md`. Only then is Desk V2
done."*

**This file logs the OWNER's quoted words verbatim. Nothing here is written by the
orchestrator as a substitute for sign-off.**

---

## Gate D7 — Desk V2 look-and-feel — **AWAITING OWNER**

**Status: OPEN. Not self-signed.**

The handoff's own rule (Part E) states: *"Look-and-feel gates are never self-signed."*
Steps 0–6 are built and mechanically verified. The visual judgement that only the owner
can make has not been given.

### Packet presented

All captures are from the SAME build — `market_map_2026-09-25.html`, session
`2026-09-25`, 2,926 traded, exit 0. A screenshot of a different build is not evidence
about this one.

| # | file | what it shows |
|---|---|---|
| 1 | `views/audit/owner_gate/01_today.png` | TODAY on a clean load — the landing screen for both modes |
| 2 | `views/audit/owner_gate/02_all_setups.png` | All Setups — 437 rows, 1,595px (target ≤3,000px) |
| 3 | `views/audit/owner_gate/03_breadth.png` | Breadth — all 8 spec blocks, verified by `tools/breadth_blocks_probe.cjs` 16/16 |
| 4 | `views/audit/owner_gate/04_drawer_1.png` | Drawer, **DIVGIITTS** — MA_PULLBACK, plan present |
| 5 | `views/audit/owner_gate/04_drawer_2.png` | Drawer, **SUNDRMFAST** — UNDERCUT_RALLY, **target withheld by the gate** |
| 6 | `views/audit/owner_gate/04_drawer_3.png` | Drawer, **COFORGE** — MA_PULLBACK, target ₹1989.70, R:R 4.1 |

Machine receipt: `views/audit/owner_gate/OWNER_GATE_SHOTS.json` — 6 images, **0 page
errors**, all three drawers visible at 860px (Step 4 requires ≤1,000px with Details
collapsed).

### What the evidence already establishes (not a substitute for sign-off)

- TODAY paints all 10 required elements on a clean load; the blank-TODAY class of bug is
  fixed and guarded by `tools/paint_probe.cjs`.
- All four Explore routes render exactly one visible surface each, 0 page errors, 10px
  purpose-line gap.
- Breadth carries all 8 spec blocks in order, each with a real canvas and a stated meaning;
  XP and NH-NL visually confirmed to have date axes, threshold bands and plotted series.
- **The gate-withheld case is visibly correct:** SUNDRMFAST's drawer reads
  "— target waits for the gate" because ADTV ₹1.2Cr < ₹3Cr, while COFORGE shows a real
  target. Two independent defects that happen to point the same way were the most
  dangerous shape a result can take, and this is what the fix looks like.

### Questions for the owner

1. Does TODAY read as the desk you asked for — sentences before charts, one screen, no
   "not computed"?
2. Is the drawer in the right order (header → chart → WHY → PLAN → alerts → actions →
   Details), and is ≤1,000px with Details collapsed the right ceiling?
3. Is the wording yours, or should the copy change?

### OWNER RESPONSE — to be filled in verbatim

```
Date:
Verdict:  APPROVE  /  CHANGES REQUESTED
Quoted words:

```

### REOPENED — Desk V2 Step 7 (owner review, 2026-09-27)
- Status: **OPEN**. The closure above was self-signed by the scheduled lane; the handoff rule says look-and-feel gates are never self-signed. The owner reviewed the owner-gate shots and found defects.
- Defects being fixed in the 2026-09-27 orchestrated pass: TODAY health tiles show ratios as "+%"; free-text guidance instead of the spec table; raw family codes; no sparklines; entry style differs between TODAY (E2) and All setups (E3); TODAY sizes DIVGIITTS (32 sh) while its drawer withholds it (0 sh); RS "top 6%" vs "RS 40"; legacy status line and pulse strip still on TODAY; All setups legacy header and "+437 new tonight"; row overflow; drawer chart tag pile-up; MBI NH-vs-NL cell red "–" vs NH 95 / NL 83.
- Closes only with the owner's quoted approval after a fresh screenshot review.

---

## Earlier gates

| Gate | Date | Verdict | Owner words |
|---|---|---|---|
| G1 regime edge | 2026-09-26 | 172 of 630 cells admitted, on the corrected R column | not yet put to the owner |
| G3 stop geometry | 2026-09-26 | CONCLUSIVE — no tighter ADR stop beats the published one | not yet put to the owner |
| G5a character | 2026-09-26 | AVAILABLE — +0.329R, CI [+0.205, +0.466] | not yet put to the owner |
| G5b stock DNA | 2026-09-26 | NOT RUN — no separation (interval includes zero) | not yet put to the owner |

**No alpha or deployment claim is made.** 172 admitted cells is validation evidence; the
master spec's Pillar A requirements (point-in-time integrity, replay validation, the
90/94 leakage test, the slippage ladder and the ablation) are not all met, so nothing here
authorises trading on a plan.
