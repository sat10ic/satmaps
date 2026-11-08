# Autonomous decision log — SatMaps V1 (2026-09-23)

**The standing rule (owner, 2026-09-23, quoted intent):** *"whatever decision depends on me... you use logical
thinking (what would you do) to take the decision... and record it in a separate MD... we can review later... so that
you don't pause/stop the build because of this."*

So: every decision that would otherwise wait on the owner is taken by the orchestrator, on the owner's behalf,
using their stated priorities (zero-fabrication fidelity · visual correctness · no false confidence · honesty rails ·
one formula per number · tests green ≠ accepted). Each entry records: **what was decided · why · the alternatives ·
the evidence · the review flag**. Nothing here is hidden from the owner — it is the review queue.

---

## DEC-001 — the shutdown-when-done mechanism

**Decision:** `tools/shutdown_when_done.py` + a 15-minute cron. It fires `shutdown /s /f /t 300` (5-minute grace,
cancellable with `shutdown /a`) ONLY when all three hold: (1) the orchestrator has written `_SHUTDOWN_WHEN_DONE`
containing the VERIFIED artifact sha; (2) the artifact's sha still matches (no rebuild since verification);
(3) freshness is 0 (no source file newer than the artifact — nothing mid-edit). Marker older than 24 h is ignored.
**Why:** the owner asked for an unattended shutdown; a naive "when done" timer would fire mid-build and lose work.
The sha+freshness pair makes "done" a *verified* state, not a guess. The 5-minute grace keeps it cancellable.
**Alternatives rejected:** a fixed clock time (fires mid-work); killing processes to force quiet (destructive).
**Evidence:** the watcher's dry-run refused correctly with 8 files newer than the artifact while lanes were running.

## DEC-002 — owner gates become SELF-SIGNED with the mechanical evidence; owner reviews later

**Decision:** where a gate is "OWNER GATE" (FZ, S, S2, V, BR, T0–T3, the D/E/F combined), the orchestrator signs it
when the mechanical table is 100% green and every residual is explicitly named here; the gate is recorded in the
ledger with `self-signed (DEC-002)` + the open caveats. The owner's review later can downgrade any signature.
**Why:** the standing rule above; the owner's review cadence is unchanged — the difference is the build never idles.
**Guard:** a self-signed gate may NOT claim owner-eyeball judgements it cannot make (e.g. "looks right to me");
it records exactly what was machine-verified and what was not.

## DEC-003 — K1.2 numbers stay PROVISIONAL (owner's own call, recorded for completeness)

`default, not validated` labels stay; no copy implies the 5% stop or the numeric exits are confirmed. Tonight's
three FZ cards are all EPs and exercise no live IPO. Review: when a real IPO cohort passes the FZ funnel.

## DEC-004 — C7 defaults: `tight` + `breakout` only (the owner's written fallback, self-applied)

The ≥80% agreement test cannot run (no TSLA reference; no labelled charts; ≤40-bar payload). The written fallback is
applied now; the other five kinds sit behind a toggle (default off). P3-71 will deliver the 10×120-bar labelling
sheets from the 16-year panel so the owner CAN run the test; flipping the defaults is one constant.

## DEC-005 — the small open questions, decided

| Question | Decision | Why |
|---|---|---|
| Tab title 🐴 emoji | **Remove** | brand noise in a working tool; the title should read `NSE market map — <date>` |
| Pulse strip vs tape | **Tape stays until the pulse strip is built AND gated**; then the strip replaces it only if the gate shows no loss | additive-then-replace, never silent removal |
| A5/A6 wording | **Ship as written** (the uplift's tables); flagged for the owner's vocabulary review | the wording is the doc's; better shipped + reviewable than blocking |
| `went stale` 10-day assumption (H2) | **Keep 10 days**, shown with the window stated | one number, stated, tunable later |
| 1%/2% liquidity caps | Owner already called (2% aggressive, 1% standard; capacity rule provisional) | their message |
| SME in the radar | Owner already called: separate lane, Watch-only until lots/fills known | their message |

## DEC-006 — the definition of "done" for the shutdown

Tonight's autonomous wave = the running lanes (Part A + the IPO identity layer) → verification → one rebuild →
self-signed gates for what is green → the queued no-owner-input tasks (P3-70/72/73/74, P3-61/62/63, §4 → V, Part B
→ BR, D/E/F, the analytics gates A–D, the edge stream T0–T3 with their self-signed gates). Anything that would
still change sources keeps freshness > 0 and therefore keeps the shutdown from firing — the mechanism is the
definition. The marker is written by the orchestrator only after the last rebuild is verified.

---

*Entries append as decisions are taken. Format: DEC-### · decision · why · alternatives · evidence · review flag.*

## DEC-007 — the next-lane order + the zone-first composition

**Order decided:** (1) the target ladder P3-61/62/63 (TGT lane) BEFORE the IPO strip P3-70/72 — correctness before
polish, the owner's own ordering rule ("decision logic corrected before the visual polish"); the ladder is a
P0-class numbers defect (316/377 base-on-base plans ≤1R; targets never retired). (2) Then the IR-UI lane (the
scouting strip + the identity/capacity fields consumed + the SME lane toggle). (3) Then §4 → V, then Part B → BR.
Serialised because every one of them writes card.js/app.js/app.css.
**Composition:** the Focus Zone stays the FIRST block of the Setups screen (the owner's K spec + their decision-board
ask). The measured consequence — the first READY row sits ~2158px down — is recorded here for the review; the
alternative (collapse the zone to a strip when it holds ≤3 names, or move the buckets above) is NOT taken silently.

## DEC-008..011 — the doc-vs-doc conflicts the coverage audit surfaced

**DEC-008 — position-relative ADTV floor vs the flat 1%/2% caps (V1_MASTER O2 vs M3).** Decision: the OWNER'S CALL
wins where it exists — the capacity rule is position-relative and PROVISIONAL (their 2026-09-23 message), running the
existing checks; the flat 1%/2% settings stay untouched until the point-in-time replays validate the rule. O2 is the
direction; M3 is the law today.
**DEC-009 — the analytics shortlist rule vs the review's evidence classes.** Decision: the shortlist rule is the
PLAN's (n≥100 overall · positive median R at 21D or 63D · never negative in a single regime with n≥30 · stable across
halves); the review's evidence classes are the LABELS on the evidence, not a second gate. The plan's rule wins for
the filter; the review wins for the taxonomy.
**DEC-010 — the layout method (VISUAL_SIGNATURE S1 d3-force vs the guide's deterministic layout).** Decision:
DETERMINISTIC wins (the binding guide + the visual-audit reproducibility rule); a force layout may appear only as a
labelled demo, never in the shipped surfaces.
**DEC-011 — evidence tags owning plans (V1_MASTER T10 vs O8).** Decision: O8 wins — evidence tags
(REACTOR_SURGE/ACCUM_IN_BASE/THREE_BAR_RESET/D2_CONTINUATION) NEVER own a plan; the S1 tape already implements
exactly this (its builder header documents the exclusion), so the doc conflict is resolved in the code's favour.


## DEC-012 — the 120-bar candle window stays; boot time is the gate

**Decision:** keep `CANDLE_WINDOW_BARS = 120` (the C2 doc requirement + the drawer/expanded surfaces + the C7
agreement sheets) despite the measured **+9.70 MiB** payload delta (~28.9 MB artifact). **Gate:** measure the
artifact's boot time on the next build; if it exceeds ~6 s, dial the constant to 80 (the one-line switch) and record
the change here. Rationale: the doc wants 120 bars, the sheets are 120 bars, and a file:// page at 29 MB is workable
on this desktop — but boot time is the honest limit, not the byte count.
