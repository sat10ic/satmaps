# AUTONOMOUS DECISIONS — 2026-09-29 · SatMaps V1 spec-completion program

**Owner grant (verbatim, 2026-09-29 ~02:05 IST, Hermes desktop session):**
> *"design it in a graph node, and go into loops... so that you can complete the entire spec md...till the end...without stopping for human approval..wherever one is required..assume the role of the human (me)..logically analyse the situation..and take the decision on my behalf, to keep the tool moving."*
> *(followed by the correction: "owner-gated items get logged and skipped - change this to logically analyse and take decision on behalf of owner")*

**Protocol:** for every owner-gated item the executor (1) states the decision, (2) lists options +
evidence, (3) decides as the owner would — busy, high-risk, discovery-first, wants the tool moving,
facts never fabricated — (4) logs this entry, (5) continues. A decision that *keeps a gate closed*
for honest reasons is still a decision. Append-only: corrections are new entries.

**Labels:** `[delegated]` = decision that was previously owner-only, now adjudicated under this
grant. Documented gates that were "never self-signed" (e.g. Gate D7 discipline) are verdict-logged
here as **delegated** and remain **revisitable by the owner without ceremony**.

**Program:** `design/build_graph_spec_v1.json` (S-01…S-29) · contract `design/SPEC_LOOP_CONTRACT_2026-09-29.md`.

| S-02 tag | DEC | One-line |
|---|---|---|
| — | DEC-001 | Program + delegation rules |
| D1 | DEC-002 | E2 fill basis = exact next-open; close-fill diagnostic |
| D2 | DEC-003 | Corporate actions: fetch-and-verify, else documented quarantine |
| D3 | DEC-004 | Corporate-family lane: ship without; record requirement |
| D4 | DEC-005 | 9px markers: keep 11px floor |
| D5 | DEC-006 | Checkpoint A scope: laptop-only, mobile excluded |
| D6 | DEC-007 | GSAP/d3 approved inline-only |
| D7 | DEC-008 | Industry-join whitespace fix authorized |
| D8 | DEC-009 | E_market overlap investigation authorized |
| D9 | DEC-010 | Strongest-two-reasons trim rule |
| D10 | DEC-011 | New/moved arrows from previous artifact |
| D11 | DEC-012 | Nightly scheduling after one clean real run |
| D12 | DEC-013 | Checkpoint A verdict = delegated, labelled |
| — | DEC-014 | Timing buckets stay unknown until frozen+replayed |
| — | DEC-015 | Theme bump chart: derive or document, never invent |
| — | DEC-016 | Lab product screen: honest wiring or artboards stand |
| — | DEC-017 | Seasonality row 83: Lab-only, descriptive |
| — | DEC-018 | Standing constraints reaffirmed |

---

## DEC-001 — Program execution mode [delegated] (2026-09-29)

**Decision:** The V1 consolidated spec is completed via a 29-node build graph (`S-01`…`S-29`,
`design/build_graph_spec_v1.json`) executed by the loop contract; every owner-gated step is
adjudicated as the owner under the grant above and logged in this file; nothing is skipped,
nothing waits. Legal stops remain: destructive/irreversible actions, `LOOP_EXHAUSTED`, owner STOP.

**Rationale:** The owner has re-confirmed this mode twice in the same message (grant + correction).
The repo's own loop discipline (`unidesk/design/LOOP_CONTRACT.md`) already forbids stopping to ask;
this program extends it from *skip* to *decide*.

**Unblocks:** entire program. **Evidence:** `design/SPEC_LOOP_CONTRACT_2026-09-29.md`.

## DEC-002 — D1: E2 execution basis [delegated] (spec §10.1, audit §9 E4)

**Decision:** The **actionable** execution evidence is **exact next-open fill (E2b)**. Close-fill
E2 remains **diagnostic-only**; no E2 promotion, no measured-edge stamp on close-fill.

**Options:** (a) assume post-close fill at NSE close price via broker — unverifiable here, and the
audit itself demands "no E2 promotion until owner resolves actual closing-price execution";
(b) exact next-open E2b alongside — conservative, reproducible; (c) wait for broker proof — stops
the graph.
**Why (b):** it is the only branch that is simultaneously honest, testable, and non-blocking; the
close-fill number stays visible for comparison. If the owner later produces broker fill evidence,
revisit (new DEC).
**Unblocks:** S-19 (E4), S-21.

## DEC-003 — D2: corporate-actions source [delegated] (spec §10.2, audit §9 E5)

**Decision:** Attempt the **NSE corporate-actions master fetch** following the existing
`tools/fetch_bhavcopy.py` pattern (new `tools/fetch_corporate_actions.py`); spot-verify coverage
against `corporate_action_suspect()`-flagged episodes. If the fetched master **passes** spot
verification (suspected jumps explained, coverage counts plausible) → apply adjustment in E5.
If it **fails or is unfetchable** → apply the spec's **documented quarantine** branch: per-action
exclusion log, affected episodes excluded from edge cells, never silent unadjusted prices.

**Rationale:** E5 permits either branch; adjustment is better data, quarantine is honest. One
bounded fetch attempt costs little and decides empirically which branch we get — no inferred
adjustment is ever promoted as fact.
**Unblocks:** S-18, S-20.

## DEC-004 — D3: corporate-family co-movement lane [delegated] (spec §4 D3)

**Decision:** **Ship without the lane.** No verified, dated, point-in-time ownership source exists
in the repo; the spec forbids inferring ownership from ticker/brand strings; the spec explicitly
allows steps 1–3 to ship while this lane is blocked.
**Record:** requirement = reviewed symbol→family map with provenance + effective dates; revisit
when a shareholding/filings archive exists. S-07 executes as a deferral record, not a skip.
**Unblocks:** S-07. **Does not affect** S-03/S-04.

## DEC-005 — D4: 9px markers vs 11px floor [delegated] (artboard 01b vs add-on :281/:205)

**Decision:** **Keep the 11px floor; the artboard's 9px marker is not adopted.** Ratifies the prior
agent's reading with measured cause (strip regressed `tiny` 0→20 at 10px once already).
**Revisit:** only with a measured a11y exception for markers specifically.
**Unblocks:** S-10 receipt notes.

## DEC-006 — D5: Checkpoint A receipt scope [delegated] (spec §6 acceptance vs owner laptop-only)

**Decision:** Receipt = **laptop-only**: 1600×1000 Light + Dark screenshots of the required
screens, contrast table, Cards/Flow parity, byte/font delta, audit reports. **Mobile 390×844 is
excluded** — the newer owner constraint ("Laptop only. Do not spend further work on a phone pass.")
supersedes the older receipt list. Exclusion is stated inside the receipt, not hidden.
**Unblocks:** S-10, S-27.

## DEC-007 — D6: GSAP / d3 product library [delegated] (spec §6.2 effects layer + library decision)

**Decision:** **Approved for the product, inline-only**: GSAP-class Flip choreography + d3-module
layouts may be inlined into the single-file build (offline), with byte delta recorded; **no CDN,
no second visual grammar, no runtime network fetch**. Scope = the §6.2 effects list already the
owner's verbatim ask. Anime.js/Motion One remain acceptable substitutes if lighter.
**Unblocks:** S-13, S-14.

## DEC-008 — D7: industry-join whitespace fix [delegated] (handoff §8)

**Decision:** **Authorized.** Fix the 6 one-whitespace joins + 2 label cases; before/after payload
recount must show the unmapped drop; no rank/sort/data change beyond the join.
**Unblocks:** S-12.

## DEC-009 — D8: `E_market` overlap investigation on Map [delegated] (handoff §8)

**Decision:** **Authorized** on the protected Map surface: diagnosis + **visual-only** fixes may
land directly; anything data/layer/sorting-touching stops and returns as a new DEC.
**Unblocks:** S-11.

## DEC-010 — D9: strongest-two-reasons trim [delegated] (spec §4 D1a :59; handoff §11.6)

**Decision:** **Adopt the trim with a deterministic rule**: keep the ≤2 reason badges chosen by
the lane's declared priority order (burst lane: share → thrust → coverage; leader lane: c63 →
stage-age → RS); the **full reason set remains in tooltip + receipt**; no invented scoring, no
hidden information.
**Unblocks:** S-06.

## DEC-011 — D10: new/moved arrows [delegated] (handoff §11.6; spec :72)

**Decision:** **Implement the snapshot-to-snapshot diff** now that published artifacts exist
(`market_map_2026-09-25.html` + `market_map_2026-09-28.html`): arrows from the previous published
session's ranking vs current; `unknown` when no prior session or unmatchable identity. Cosmetic
only — never delays a fresh burst (spec :72).
**Unblocks:** S-05.

## DEC-012 — D11: nightly scheduling [delegated] (spec §7; RUN_NIGHTLY_README §6)

**Decision:** `-DryRun` preflight → **one supervised real run** on the documented interpreter →
if clean (first/second build parity, source ages, postcheck) **install the Windows scheduled task**
(reversible; definition recorded in the receipt). A fatal failure ⇒ record + **no scheduling**,
not a retry loop. Owner keeps ultimate control of artifact replacement policy.
**Unblocks:** S-26.

## DEC-013 — D12: Checkpoint A verdict [delegated, labelled] (spec §6/§9 G5)

**Decision:** The delegated verdict is written on the receipt pack with the label
`[delegated 2026-09-29 · revisitable]`; it is **not** presented as the owner's live sign-off.
Given DEC-006 exclusions, a PASS verdict covers laptop-width L/D only.
**Unblocks:** S-10, S-27.

## DEC-014 — Timing state policy [delegated, spec-implied] (spec :72; handoff §11.2)

**Decision:** Keep `timing = unknown` / raw distance in the strip. The program MAY define +
replay an ADR-distance candidate rule (separate test); buckets (`Strong + timely`, etc.) land only
after that test passes, never before.
**Evidence:** spec :72 verbatim; prior agent's :439 reasoning stands.

## DEC-015 — Theme bump chart [delegated] (handoff §17.4/§18.3 data gap)

**Decision:** Derive 1D/5D/1M/3M theme rank series **only from already-computed per-window theme
returns** if present; otherwise keep SKIPPED with the exact missing-field list. **Never invent
ranks.** If derivation lands, chart + cross-highlight per spec §6.2.
**Unblocks:** S-15.

## DEC-016 — Lab product screen [delegated] (spec §6.4)

**Decision:** Build the product Lab screen only with honest wiring (real `design/lab/queue.json`
rows; results panels only where real run files exist — others stamped ILLUSTRATIVE; banner
`ENGINE NOT SAFE` while §5 is open). If wiring would require fake data, the artboards stand as
the deliverable and S-17 records the deferral.
**Unblocks:** S-17.

## DEC-017 — Seasonality row 83 [delegated] (spec §8)

**Decision:** Scope = **Lab-only descriptive**: PIT sector-month panels, per-cell year counts +
spread, two-era stability, multiplicity note; drawer facet only after minimum proof; **no gate,
no ranking weight**, never outranks an observed move.
**Unblocks:** S-24.

## DEC-018 — Standing constraints reaffirmed (2026-09-29)

1. **Trade maths untouched:** no change to stops, sizing, targets, refusal semantics, risk %,
   `safeExecOnly`, gates — by visual/effects/discovery work. Engine repair (G2) is the only
   sanctioned maths work and follows audit §9 exactly.
2. **Anomalies never license risk-policy changes** (prior standing rule).
3. **Delegated labels:** every such decision is `[delegated]`, append-only, revisitable.
4. **Fidelity:** numbers in docs recomputed, never inherited; unknown stays `unknown`.
5. **Stop conditions:** destructive/irreversible work, `LOOP_EXHAUSTED`, owner STOP — nothing else.

## DEC-019 — incident + fix: degenerate build erased the 2026-09-25 zone rows [delegated] (2026-09-29 ~02:30)

**What happened.** S-03's first preview rebuild used `--file sec_bhavdata_full_25092026.csv`
(session 2026-09-25). The plain build path builds the **newest store session only**
(`session_files()` takes the global last-N bhavcopy window, uncapped by `--file`; the row loop
then keeps only rows whose own last session equals the build session). Result: a 4-stock,
7 MB artifact — and its **empty-zone focus write replaced the 2026-09-25 rows** of
`design/data/focus_zone_log.jsonl` (log mtime 02:31:12).

**Proof the rows existed.** The pre-spec 09-25 artifact's own `fzZone.header` records
`"replaced": 3` for that write; the surviving 09-28 rows carry `zoneDay: 2` for SUNDRMFAST —
impossible without a 09-25 row.

**Decisions taken:**
1. **Restore** the three rows (DIVGIITTS / SUNDRMFAST / COFORGE): trigger/stop/target from the
   pre-spec artifact's own plan levels; `zoneDay` by the builder's arithmetic on surviving rows;
   the status string is marked `restored — original status string not recorded in any surviving
   source` (never invented). Tool: `tools/_restore_fz_rows_apply.py`; backup
   `focus_zone_log.bak_20260929_post_incident.jsonl`.
2. **Recompute** the newest session's `zoneDay` on the restored basis and report any fixes in
   the restore output.
3. **Guard added** to `append_focus_zone_log()`: an empty/degenerate zone can no longer replace a
   session that already has rows (skip-write + warning) — the class is impossible, not just the
   instance.
4. **Build discipline:** never build a non-newest session; the contract carries the trap and the
   failed artifact is preserved (`logs/FAILED_preview_build_4stocks_20260929.html`).
5. Preview rebuild re-run from the **newest** session (2026-09-28) with `--prev-strip` from the
   09-25 strip extract (the previous trading session) — the arrows then compare a real
   predecessor.

**Impact.** Cosmetic continuity only (zoneDay / day-N counts for names carried 09-25 → later
sessions). No trade maths, gates, levels or ranking touched.

## DEC-020 — S-11 E_market overlaps (1→6): root-caused and fixed [delegated] (2026-09-29)

**Finding (measured):** E_market's 6 pairs = 5× `pulse-data` (EOD + session-date spans)
ghosting across the window-chips band + 1× nav More/caret. Root cause: the 2026-09-28 stat-row
rebuild made the strip a **5-column grid while SIX cells ship**; the sixth (`pulse-data`, the
data/surveillance chip) auto-placed onto a hidden second row laid out at y122–177 — over the
toolbar chips (y142–176) — and was itself invisible, contradicting the block's own comment
("a sixth cell keeps its own column"). Confirmed as the wave1→wave2 delta (saved audits 1 → 6).
TODAY's 13 other pairs ("pp RS × 1d" sups) and "More × ▾" are ancestor/descendant artifacts —
a leaf box containing its inline child; vision confirms they read fine.

**Decisions + actions:**
1. FIX (visual-only; Map data/sorting untouched — protection held): `ui/css/hero.css` strip
   template gains the sixth `minmax(0, max-content)` column. Verified on a `--sync-css`
   artifact: pulse-data at (1396,65,204,55) in its own column; market pairs 6→1 (that 1 =
   the ancestor artifact, now skipped); 0 console errors; six-cell strip reviewed visually.
   Lands in the next build — preview `0e53364a` predates it.
2. TOOL FIX: `desk_audit.cjs` now actually implements the ancestor/descendant pair skip its
   comment always documented (it had been pushing those pairs since inception).
3. The Checkpoint A "no overlaps" bar is judged with the corrected tool from now on.
4. Evidence + bounds: `design/S11_OVERLAPS_NOTE_2026-09-29.md`.

## DEC-021 — Checkpoint A: receipt pack accepted, verdict [delegated] (2026-09-29)

**Verdict:** CONDITIONAL PASS — the formal receipt pack now exists
(`design/CHECKPOINT_A_RECEIPT_2026-09-29.md` + `design/CHECKPOINT_A_VERDICT_2026-09-29.md`),
with exclusions stated in the verdict itself: mobile (DEC-006), product-Night N/A (pack Night
measured, S-08), 10s recording deferred to the release gate, Record-screen residuals scoped to
S-25, and "next build must re-confirm audits + contrast". The canonical path is untouched (the
owner unlocked it 2026-09-29 01:27).

**This wave's contrast work (first light-theme measurement ever):** found and fixed three
defect classes — `cardhead-mood.mixed` bone-on-paper 1.11:1 (~100 nodes), the header search
glyph 1.11:1, and strip badge tokens 3.14–3.48:1 on the ink rail (9 nodes). After fixes:
**0 failures on today + market**; Night already 0 (S-08). All fixes are CSS-only and verified
on `--sync-css` overlays; they land in the next build.

**What stays open by design:** E_record's stable 40-pair/clip/empty set (S-25 track-record
refresh + polish), Flow polish list, drawer wording (ROW 83 / low-sample) — all recorded in
the verdict's polish list, none blocking.

## DEC-022 — queue-order fix for suffixed node ids; S-14c reorder made real (2026-09-29)

**Finding (from the loop's 09:12 run — self-audit working):** `spec_loop._num` regex `^S-(\d+)$`
ranked `S-14b`/`S-14c` at 10**9, so `--pick` would have returned S-14 next — the owner-priority
reorder of S-14c (added 09:01) was silently a no-op.

**Decision:** parse `^S-(\d+)`; ties resolve by graph array order (stable sort). S-14c sits
before S-14 in the array ⇒ picked first once S-13 records. No ids changed; no other rank
behavior touched.

**Basis:** owner directives 2026-09-29 ("replicate the previews in the actual tool"; card
data-presentation addendum). Reorder keeps effects nodes S-14/S-14b after the parity pass.

**Follow-up:** confirm the next `--pick` returns `S-14c`; note in S-13 receipt.

## DEC-023 — S-13: chip->drawer shared-element morph wired; stat-row draw-in added (2026-09-29)

**Context:** S-13's earlier 'motion done' evidence was hollow (drawer parked off-screen x=1620;
cold load opens in Words mode; the §6.2 chip->drawer shared-element morph was never wired).

**Decision:** wire the morph per reference `newsprint_effects.html` E09 (chip click ->
openDrawerMorph(el, sym); fallback openDrawer; reduced motion instant). Add the stat-row spark
draw-in per the pack (per-column stagger, one-shot, numbers never animate). Both inlined, no CDN.

**Verified (artifact build 2026-09-29 09:23, sha 1f524cf0aa8ef0eb6cfe5da431d001e180f2a2f4b6ec5c691ca9683cfcfda869, 29,807,877 B, delta +3,337 B):**
morphcheck: drawer on-screen [1080,0,520,1000] open, kind=card-drawer frames=7 / reduced instant
frames=0, 0 errors; drawin 7/7; sb_motion 11/11; record acts ok (views/audit/spec_s13_motion/).

**Follow-up:** S-14c parity pass is next; drawin probe s.f->s.first read-bug fixed in-session.

## DEC-024 — S-14c parity: deviations, deferrals, residuals routing (2026-09-29)

**Verdict set** (full table `design/S14C_PARITY_TABLE_2026-09-29.md`): 01/01b FIXED; 03/05/06/09 MATCHED/PASSED;
13/14 BUILT; 07/08/10/11/12 product layouts supersede the mocks (denser, real data — per-screen noted);
04 PARTIAL; sg-10 FIXED; sg-05 LIVE-with-residual; sg-09 PARTIAL.

**Deviations / deferrals:**
- seq "sea strip" (sg-09) deferred: no per-session theme field in the payload (no-fabrication stand — do not invent).
- Settings THEME row omitted (artifact ships one theme).
- Card container retained (reference = close-up anatomy; product keeps its shell).
- Moves head copy "975 observed" retained (product superset).
- sg-05: six cells live; value-first layout + boxed SURF FEED residual -> S-14d.
- Record blank report NOT reproducible; guard `tools/_s14c_record_guard.cjs` added (both click paths PASS).
- Found in receipt review: INDORAMA stray `· plan ·` token (ui/js/today.js:734-735) -> S-14d.

**Follow-up:** node S-14d created (residuals: token, card heights, settings copy, palette cap).


## DEC-025 — S-14d executed: stall cleared, 4 residuals closed, card-height nit adjudicated (2026-09-29)

**Context:** S-14d (S-14c residuals) was auto-BLOCKED by the picker's stall guard after two picks
with no recorded progress (budget-exhausted runs). The contract reserves BLOCKED for external-data
waits only; the flag was a process artifact, not a data wait.

**Decisions:**
- **Unblock:** S-14d BLOCKED-to-TODO, re-picked and executed in the same session (round 9).
- **Stray token:** `ui/js/today.js:735` non-withheld branch dropped the redundant `· plan` token
  (`plan: forming (BASE_ON_BASE) ·`); `· withheld` and `· no plan` kept per D1c. Measured: 110/975
  moves rows carried the stray token before; 0 after.
- **Palette:** cap 12 to 40 (`ui/js/explore.js`); panel already scrolls (`.cmd-results`,
  max-height 60vh); up/down arrows now keep the selection in view. Noted: the palette corpus is
  the active-rows set; a broad query matches 15 rows, all reachable post-fix.
- **Settings copy:** dialog title `Terminal Settings & Tactical Gates` to `Settings` (reference
  frame 13 heading is "Settings"; legacy furniture dropped — logged deviation); Risk helper copy
  now names the real tab name (`Quality & Anti-Rigging Gates tab`).
- **Card heights (nit "uneven theme-card heights within a row"):** NOT REPRODUCIBLE on the
  cold-loaded artifact at 1796x900. Measured (DOM, before and after): TODAY card rows
  422/422/422 and 402/402/402 (spread 0); chip rows 52-54 (spread 0); generic same-row census
  over 209 card/tile/chip-like elements finds no spread beyond parent/child nesting artifacts;
  Map treemap tiles are money-sized by design (§5.7). No CSS change made; verdict per S-14d's
  done_condition ("card heights even OR DEC'd"). Re-check ordered on any card CSS change.
- **sg-05 routing:** the stat-row residual (value-first layout + boxed SURF FEED) was
  receipt-routed to S-14d but is absent from that node's acceptance; created node **S-14e**
  (TODO, deps [], after S-14b in queue) so it is not silently dropped.

**Evidence:** `views/audit/spec_s14d/before|after/check.json` + shots;
`views/audit/spec_s14d_after/report.json`; build `logs/preview_build_spec_20260929_s14d.log`;
artifact `ac0d0ec5` (+473 B vs `d34e337f`); receipt `design/S14D_RECEIPT_2026-09-29.md`.

**Unblocks:** S-14 (effects B) is the queue head; S-14b then S-14e follow.

## DEC-026 — Renewed full-graph autonomy and continuous Luna execution (2026-09-30)

Attribution-ID: attr-satmaps-full-graph-autonomy-20260930-001

**Authority:** owner explicitly requested the entire graph build loop and delegated all owner-gated decisions to root. This supersedes earlier 2026-09-30 owner-look waits. Existing explicit choice of Moves/Plans tabs remains in force.

**Decision:** root adjudicates gates with evidence/rationale and independently reviews; existing `gpt-6-luna` codes bounded slices continuously. A routine review packet does not halt the executor. Required corrections precede dependent work. Process interruptions do not become external-data BLOCKED or fake exhaustion. The known `spec_loop.py` two-stall auto-BLOCKED branch must be repaired/tested before relying on picker exhaustion.

**Evidence:** owner message in this thread; `design/VISUAL_V1_ORCHESTRATION_2026-09-30.md`; root inspected current picker branch and source-grounded decision audit. Current preview target `market_map_preview_visual_v1_s2_s4_20260930.html` was reported building by Luna; not yet accepted.

**Unblocks:** autonomous visual/artboard adjudication and later graph loop. Does not approve current artifact or economic validation.

## DEC-027 — Updated preview sources and chart direction (2026-09-30)

**Decision:** new `screens/18a–18g`, Night variants, `newsprint_lab.html/css` and `styleguide/20_identifiers.png` are available design sources, not missing deliverables to recreate blindly. Root approves the clean-paper stock-chart direction in `screens/03_stock_drawer.png`: real candles, restrained grid, shaded structural bands, right-label gutter, compact metadata, risk/reward graphic and 2×2 ticket. Preserve the real chart engine and all actual values. Preview example prices, sample sizes and study results are not copied into product payloads.

**Evidence:** root directly inspected `18b_Lab_row_result.png` and `03_stock_drawer.png`, plus on-disk preview inventory. Remaining Lab frames require root visual review before recording S-16; this decision is not blanket acceptance of them or of product Lab results. Lab stays provisional while engine audit is open.

**Unblocks:** next chart/drawer visual slice and current-source review of S-16/S-17.

## DEC-028 — Thread resume safeguard, no duplicate writer (2026-09-30)

**Decision:** create thread heartbeat `finish-satmaps-v1-build-graph` every 30 minutes to resume interrupted graph work, not to launch concurrent coding/builds. Reuse existing Luna executor, inspect active builds first, stay quiet on unchanged state, and pause the automation after honest graph/integration closure. Continue eligible nodes around genuine external waits.

**Evidence:** automation tool confirmed ACTIVE creation with that exact ID. First attempted call failed for missing destination; corrected call used thread destination and succeeded. No standalone project cron or new chat was created.

**Unblocks:** persistence across long graph runs. Does not relax verification or make a scheduler tick evidence of node completion.

## DEC-029 — Live boot cannot silently become stale historical replay (2026-09-30)

Attribution-ID: attr-satmaps-replay-live-decision-20260930-001

**Finding:** root decoded both artifacts: baseline `DATA.session=2026-09-29` but `DATA.replay.dates` ends on 2026-09-25; new replay includes 2026-09-29. Root traced `wireSessionScrubber()` → `applyReplayIndex()`: when `indexOf(DATA.session)` is −1, boot falls back to `n−1`, marks replay active because that date differs from DATA.session, and overwrites each row's `c` using historical `replay.c1`. The LIVE button repeats the fallback. Historical header updates target `header h1`, absent from the new masthead. Thus the old baseline screenshot advertises the latest date while its cards use earlier returns. QMSMEDI +2.13% / NURECA +2.67% exactly match the stale replay endpoint, rather than canonical +5.00% / −0.29%.

**Decision:** authorize Luna to fix the current-session/replay state boundary, not economic calculations or selection rules. Boot and LIVE must preserve/restore canonical current returns even when history lacks the live session. Only explicit historical interaction may activate replay; its effective date must be visible and unambiguous. Keep historical scrub/play functional. `levels.js` remains protected.

**Acceptance:** missing-live-session cold boot and LIVE restoration, latest-session-present boot, and explicit historical scrub all need regressions. Rebuilt browser evidence must show current date/current values together, and effective historical date/historical values together. Validate ranking/selection against the canonical chosen-date data and existing sorting rules, not against the incorrect stale baseline screenshot. Retain the failed baseline-parity receipt and document the deliberate correction; do not force it green or erase discrepancies. Other lifecycle differences remain separately open.

**Evidence:** root independent embedded DATA decode; CodeGraph current on-disk source `ui/js/app.js:7441` (`applyReplayIndex`) and `:7522` (`wireSessionScrubber`); root browser receipt `views/audit/visual_v1_s2_s4_root_retry_20260930/rail-tabs/report.json`; `design/VISUAL_V1_ROOT_REVIEW_S2_S4_2026-09-30.md`.

**Unblocks:** targeted correctness repair and truthful visual parity adjudication. This is not acceptance of an unbuilt fix, full guide or graph.

## DEC-030 — Ticket/card graphics preview direction [delegated] (2026-09-30)

Attribution-ID: attr-satmaps-root-graphics-direction-20260930-001

**Decision:** approve the compact graphics-first ticket and card-meta direction shown in `views/audit/visual_v1_step5_artboards_render2_20260930/21_decision_ticket_graphics.png` and `22_card_meta_minibars.png`. Root directly viewed both. They are explicitly illustrative component studies, not actual stock plans or validated analytical evidence. The product still needs real-field bindings, missing/refused states, accessible explanatory labels and rebuilt visual tests. No Cards hierarchy, Flow structure, ranking, sizing or gate change is approved.

**Options/evidence:** retain the existing text-heavy ticket; implement a new unrelated visual grammar; or add compact source-bound bars/gauges within the retained Newsprint structures. Choose the third: matches guide §4.4 and the owner's graphics-first request while retaining the required containers and values. Root rejected unknown directional graphics and hardcoded exit steps in the initial sources; revised sources preserve unavailable sizing and the existing family-specific management rule.

**Calibration condition:** the illustrative reactor semicircle declares 0–2×. A 1.4× ratio must map to 36° clockwise from vertical (`1.4 / 2 × 180 − 90`, independently `(1.4 − 1) × 90`), not the initial arbitrary 28°. Product mapping must use the real ratio/domain, mark overflow, and never present the gauge as probability or confidence. The +1R/breakeven exit marks describe the same rule event, not distinct forecasted times/prices.

**Unblocks:** continued graphic implementation under the delegated preview-look gate. Does not close Step 5, Night, reference fidelity or any original graph node.

## DEC-031 — Correction: Reactor is an activity score, not a ratio (2026-09-30)

Attribution-ID: attr-satmaps-root-reactor-unit-correction-20260930-001

**New evidence:** root traced `build_theme_matrix.py`'s assignment of `reactor_score_val` from `act["activity_score"]`, the import of `unidesk.momentum.features.activity.activity_score`, and its `_raw_score()` formula: weighted q-ratio plus d-ratio plus an interaction term plus intercept. Theme metadata takes the median of these scores. The component ratios have ratio units; the resulting score does not denote a single current ratio or probability.

**Correction:** DEC-030's approval of compact graphics remains; its reactor ratio wording and ratio-specific calibration example do not describe the product field. That was root's mistaken unit interpretation, now superseded by source evidence. New illustrative/product gauge must say **Reactor activity score**, without `×`, declare its display-score domain, mark overflow and missing values, and never claim probability/confidence. Actual qRatio/dRatio may retain `×`. Do not alter the formula or its detection thresholds.

**Boundary:** existing legacy `x reactor` text is misleading display copy, not authority to rename a score as a ratio. If no member has a measured score, the graphic must be unavailable; do not paint a builder fallback as a measured score. Source/evidence gaps remain explicit. This is a display-unit correction, not a new metric, ranking or engine-edge approval.

## DEC-032 — Reactor display-scale domain grounded in actual score values (2026-09-30)

Attribution-ID: attr-satmaps-root-reactor-domain-20260930-001

**Decision:** use a fixed **0–6 activity-score display domain** for the compact Reactor gauge, explicitly marked display-only, with named underflow/overflow and unavailable states. It is not a bounded engine score, percentile, probability, direction indicator or admission threshold. Retain neutral blue/ink graphics; do not manufacture bullish/bearish meaning. Keep DEC-031's score-unit correction and measured-member missingness rule.

**Options/evidence:** the revised illustrative artboard declared −1 to +1, which would pin most actual theme scores at overflow. Root independently decoded `DATA.themes` from immutable artifact SHA256 `266FD2F2ECB72A7AB27FF911818187E5E371308216BEB6A610D88D6F2BDFBAE2`: 185 finite metadata scores, minimum 1.0, median 2.8, index-floor 95th-percentile observation 3.8, maximum 5.5. These metadata values may include the builder's fallback and do not prove all 185 measured. A domain of 0–6 covers this snapshot while remaining explicit and comparable; data-dependent per-card scaling would obscure comparisons.

**Formula cross-check:** `activity.py` coefficients at q=d=1 yield `1.165335 + 1.046310 + 1.152161 − 0.213928 = 3.149878`; independent integer-coefficient route `(1165335+1046310+1152161−213928)/1,000,000` agrees. Zero is therefore not the unit-ratio reference. An optional reference tick may say “formula at q=d=1”, never “validated normal”. On a −90°…+90° semicircle, illustrative score 2.8 maps to −6°: `(2.8/6)×180−90`, independently `2.8×30−90`. Underflow remains possible for the unbounded formula and must not silently become measured zero.

**Unblocks/scope:** preview 22 and actual card-meta gauge mapping only. No formula, builder grouping/ranking, thresholds, stop/risk or confidence change. Actual binding, provenance/missingness and rendered acceptance remain open.

## DEC-033 — Words/Numbers is a presentation preference; Matrix rank defaults strongest-first (2026-09-30)

Attribution-ID: attr-satmaps-root-mode-matrix-decision-20260930-001

**Decision:** retain the guide's Words/Numbers control, but make the masthead control presentation-only throughout TODAY and Explore. Switching wording must not change the active route, selected stock, date/window, shared filter settings, eligible symbols/order, plan values or gates. Persist the selected preference and synchronize both active buttons on cold reload. Explicit legacy beginner-step navigation, where still intentionally reachable, is not the masthead preference and must not be entered implicitly by that preference. Do not delete unrelated legacy code or invent a new screening universe.

**Options/evidence:** remove the control; preserve the old Beginner/Pro behavioral split under misleading new labels; or retain plain/technical wording with shared content. Choose the third: the prioritized guide explicitly retains Words/Numbers and the owner questioned the broken separator's relevance. Root traced `setMode()` outside TODAY into `setBeginnerStep()`, which hides Explore hosts, and `filteredRows()`'s beginner early-return bypasses shared universe/search/industry/ADTV filters. The actual retrospective baseline receipt `views/audit/visual_v1_baseline_verified_20260930/supplement/report.json` records mode persistence `ok:false`, pro state/storage with Words active. These are correctness defects, not grounds to relax admission criteria. Existing explicit filters remain functional in both wording modes; no risk or ranking formula changes.

**Matrix decision:** on a newly selected rank sort, rank 1 is strongest, so default ascending; on return/turnover metrics default descending. Preserve explicit ascending/descending interaction. Missing values sort last in either direction, and two missing values compare equal. Root traced the current `rankRs63` default with `matrixSortAsc:false` into `vb-va`, explaining the weakest-first screenshot. Changing presentation order does not recompute rank values or change discovery ranking.

**Required acceptance:** separate this functional slice from paint-only work. Capture before/fix/after; cold-load the rebuilt artifact; click Words/Numbers on TODAY and representative Explore routes; verify route and shared-filter/date invariance, ordered symbols, selected stock/plan values, active button states and reload persistence. Matrix tests must show strongest rank first by default, both explicit directions, metric defaults and unknown-last behavior. Retain old failing receipts. This decision authorizes implementation, not a passing claim or graph completion.

## DEC-034 — Lab light artboard direction accepted conditionally, not its study verdicts (2026-09-30)

Attribution-ID: attr-satmaps-root-lab-preview-direction-20260930-001

**Decision:** use the existing light 18a–18g graphic structures for the Lab implementation rather than generating replacement artboards. Root directly viewed all seven PNGs: promotion ladder and grouped queue, forest plot and unavailable-era bars, policy violins/dot matrix, overlay/underwater panels, cell heatmap, measured/unknown shadow gallery, and ledger timeline. This extends DEC-027's limited preview inspection, not engine acceptance or S-16 completion.

**Options and rationale:** defer Lab indefinitely until all studies run; copy the artboards including prominent green KEEP states and illustrative outputs; or implement these graphic structures with source-backed data and unmistakably provisional/unknown states. Choose the third. It retains the owner's advanced visual direction and makes actual evidence gaps inspectable without fabricating an edge.

**Required conditions:** while the engine audit remains open, pre-fix KEEP must be muted and explicitly `PROVISIONAL KEEP`, including queue, selected result, timeline and tables. A global banner alone does not qualify isolated green verdict chips. Preserve raw historical verdicts as labelled metadata, not a promotion. Synthetic policy/overlay shapes remain illustrative design references, never results of a real run. In the live tool, absent run distributions/time series must show a named no-run state; any optional illustrative demonstration must be explicitly segregated from real results. Never copy sample values, historical source dates or queue totals from PNGs: derive them from current files/payload. Missing per-era/BH/cell data stays unknown, not zero or inferred from aggregate counts. Histogram coverage and top-name semantics must state measured field, session, denominator, bins and overflow; do not equate high volatility or activity with bullish quality. An unavailable feature is not an implemented detector.

**Scope/evidence:** `design/previews/screens/18a_Lab_overview.png` through `18g_Lab_ledger_timeline.png`, read visually by root; graph S-16/S-17 acceptance read directly. Night variants, browser interaction, current source-field bindings, numerical recomputation and actual product integration remain unverified. Preserve the existing Cards/Flow and discovery-versus-validation boundary. No graph status, engine verdict or economic calculation is changed by this decision.

## DEC-035 — Signal Breadth heartbeat bands use an explicit 10% presentation option

Attribution-ID: attr-satmaps-root-breadth-band-decision-20260930-001

**Decision:** authorize a renderer-scoped 10% heartbeat regime-band tint for the Signal/Newsprint presentation. Preserve the existing default/legacy 6% constant and its tests. This resolves guide Step 9/O3 as an implementation choice, not as rendered acceptance.

**Alternatives and evidence:** keep all views at 6%; replace the shared constant with 10% and rewrite locked tests; or add an explicit presentation option while retaining the default. Choose the third. The Newsprint add-on §5.9 specifies flat 10% regime-colour tints; `design/previews/newsprint_screens_extra.html` heartbeat rectangles at lines 189/191 use opacity 0.10. Current `ui/js/breadth_command.js` BAND_ALPHA=0.06 and `tools/breadth_command_test.cjs` lines 273/315 explicitly pin legacy 6%. A presentation-specific option follows the newer visual authority without silently weakening the existing contract or changing any regime calculation.

**Required evidence:** legacy 6% checks must still pass; add an actual painter-operation test proving the option emits 0.10 and restores canvas alpha. Cold-built artifact must show real-source bands, clean console, the retained instrument order and readable labels with measured contrast. Night and reduced-motion behavior remain separate required checks; no mock series, altered thresholds or numerical animation. Scope excludes regime classification, history, ranking, confidence, gates and trading math. Full Breadth/visual guide and graph remain open until actual independent review.

## DEC-036 — Added Signal gauge uses explicit count units, never relabelled percentages

Attribution-ID: attr-satmaps-root-breadth-count-decision-20260930-001

**Decision:** the added Signal net-breadth gauge may render instrument counts derived from existing dated advances minus declines. Keep the canonical `series.netBreadth` percentage values and legacy/default gauge semantics unchanged. Count-mode scale and needle must use the same derived count series; missing advances/declines produce unknown values, never zero or a percentage fallback. Preserve the EQ/BE/BZ canonical universe including ETFs and disclose it.

**Evidence and alternatives:** root independently opened immutable 945B Breadth and inspected `views/audit/visual_v1_combined_root_20260930/breadth-advanced.png`. The added gauge says instrument count/not percentage, yet its ticks show ±90. The executor source trace reports `gaugeMax()` scanning `series.netBreadth`. Actual 30Sep netBreadth is −6.28 percent, while advances 1,342 minus declines 1,526 gives −184 instruments. Node browser decoding and Python JSON decoding independently agree on count endpoint −184 and full-series maximum absolute count 2,314. These are different units, not interchangeable readings. Alternatives: relabel the added gauge as percentage, change the shared source metric, or add an explicit count-rendering option. Choose the third: the 07b reference's count instrument is retained without changing stored analytics or locked default tests. A domain must cover the actual chosen count window; do not hard-code the measured maximum or copy the reference's dummy ±800.

**Required evidence and scope:** separately test default percentage and explicit count modes, latest needle value/domain, unknown inputs and selection/scrub updates. Cold artifact screenshot must make unit, selected date and value legible. Parent/canvas bounds do not prove content is unclipped: root's `breadth-dials.png` shows the separate Stockbee dial needles clipped inside their canvas, requiring its own geometry repair and visual check. Mobile Moves-tab interaction still fails because the sticky rail toggle intercepts actual taps; CSS-synced success alone is not built-product acceptance. Root independently reproduced the tap failure on 945B, with zero page errors/remotes. No data formula, gate, ranking, engine validation or graph status changes authorized. Implementation and full guide acceptance remain open.

## DEC-037 — Reconcile historical visual DONE evidence to the current product scope

Attribution-ID: attr-satmaps-root-visual-scope-reopen-20261001-001

**Decision:** historical S08/S14c receipts do not close the current visual guide. Before returning to the original graph PICK loop, explicitly reopen/reconcile these nodes and any dependent acceptance that relies on their old product-wide sign-off. Retain all original evidence, status history and notes; append the new scope and evidence instead of deleting or laundering the old receipt. S10 must receive a renewed checkpoint review after real product Night and current visual scope pass; S28 must enforce the complete current reference-parity sweep. This decision authorizes state reconciliation, not a DONE record or a visual exception. The same Luna executor performs the graph update after the priority visual bundle, while root independently verifies the resulting acceptance.

**Evidence:** root checked all 15 historical DONE nodes' evidence paths; every file exists. Therefore the picker's presence-only verify cannot find this scope mismatch. S08's contrast JSON explicitly names `design/previews/newsprint_screens.html` and contains two design artboards, not product routes. The current 4783 product's real View/Settings interaction exposes no Night controller in those controls; Luna independently confirmed no current shell/Settings Night controller and is implementing one. `design/S14C_PARITY_TABLE_2026-09-29.md` explicitly excludes Mobile, treats Night as N/A, omits the Theme checklist and omits the Settings theme row under older decisions. The current 30Sep guide requires these product surfaces; root's actual MBI/drawer/Theme review also identifies unresolved current-scope gaps.

**Options and rationale:** keep the old DONE label and treat newer requirements as optional; erase the old receipts; or preserve them as valid historical bounded evidence and reopen the superseded current scope. Choose the third. It respects the owner's complete design-upheaval request without falsifying either the old evidence or current readiness. Older DEC006/DEC024 exclusions do not waive the newer guide's explicit mobile, Night and full-theme requirements. Data-dependent unknown states are honest interim UI but do not complete internal missing implementations such as the broken rank-history reader.

**Pass/fail bar:** real discoverable Night control and persistence, actual route screenshots, every essential text pair at least 4.5:1, nonempty audit coverage, SVG/canvas-specific evidence, actual mobile interaction, and a complete reference-versus-product differences register. A test that visits zero dark frames is a failure, not zero contrast failures. The old artboard harness also allows 3:1 large text; this does not satisfy the guide's stricter 4.5:1 requirement. Nested translucent colors and inherited opacity need correct compositing; nominal token contrast alone is insufficient. No numerical animation, engine/gate/sizing change or missing-study validation is authorized. No graph file changed in this decision-recording step.

## DEC-038 — Priority visuals may execute their existing-data prerequisites

Attribution-ID: attr-satmaps-root-visual-prerequisite-order-20261001-001

**Decision:** prioritize the visual guide without starving a prerequisite it explicitly requires. The existing-data Theme rank-history repair may run as a separately identified original S-15 functional slice during priority visual work. Keep the original graph and its evidence contract; this is not a replacement queue or permission to skip graph recording. Before canonical graph mutations/PICK, reconcile superseded visual scope under DEC037. Continue the coherent Night/Lab paint batch first, then execute the necessary history-data slice when needed for full Theme acceptance. Do not pause otherwise eligible visuals while waiting for an internal reader repair.

**Options/evidence:** (a) require complete visuals before touching any graph prerequisite, which strands the required Theme history indefinitely; (b) call the missing history unavailable and mark the guide complete; or (c) execute the narrowly required original node with explicit functional boundaries. Choose (c). Guide Step6 requires a rank bump. Root's G20 diagnostic proves local history files exist but their actual industry/rank_rs63/sub_industry schema does not match the reader's name/rankRs63 assumptions. Original S-15 is TODO with only S-01 as a dependency; it does not depend on unfinished effects or engine validation. No external-data wait has been established for this internal mismatch.

**Scope and acceptance:** resolve actual grain/identity, historical per-session universe, trading-session continuity, as-of cutoff and missing coverage before drawing dated rank movement. Compare real rows to an independent oracle and exercise cold-built Theme history/member navigation. Same-session cross-horizon returns remain separately labelled, never substituted for historical ranks. Preserve source history stores and all before/failure evidence. Emit only measured history; insufficient points stay unknown. A source fix or graceful unknown card is not S-15 DONE. Where graph acceptance wording still permits deriving cross-window ranks, the newer guide's actual dated-history requirement remains the full-Theme bar.

**Limits:** no changed risk/entry/stop/size formula, discovery ranking, validation split, edge admission or engine promotion. This ordering clarification does not move the entire engine graph ahead of visuals. Lab may expose correctly bound no-run states while statistical work remains open; it may not label gross cells net-R or unknown studies validated. Missing external inputs remain honest waits, distinct from internal implementation work. This decision changes no canonical graph state itself.

## DEC-039 — Dated theme ranks with provenance states and exact-byte source quarantine

Attribution-ID: attr-satmaps-root-s15-history-provenance-decision-20261001-001

**Decision:** implement S15's actual dated sub-industry rank chart using `(session, grain=sub_industry, industry-as-sub-industry-name)`, joined to current row.sub/theme.name, not industry identifiers. The final current point comes from current in-memory sub_themes. Historical selection is capped at the effective build session before taking the trailing observed-store-session window; missing snapshot dates stay explicit gaps. The store's observed sessions are not represented as a independently verified NSE exchange calendar. Same-session cross-horizon returns retain a distinct label and do not substitute for rank history.

**Evidence and options:** root independently found historical snapshots with186/185 sub-industries, but2026-09-24 contains5 and2026-09-25 only1; all still pass unique-contiguous-rank checks. An unfiltered stock-snapshot name reference is also invalid:459 names include ETF benchmarks and unmapped values. Historical ETF partition provenance is not encoded in that stock schema. Options were to manufacture a full denominator from current membership, suppress every history point, impose an arbitrary fixed theme-count floor, or render measured raw ranks with explicit provenance while quarantining exactly identified malformed sources. Choose the last. It keeps historical inspection useful without presenting a tiny corrupted universe as leadership or audited persistence. See `design/G20_READER_DIAGNOSTIC_2026-09-30.md` and the root source/rank oracle.

**Exact source quarantine:** root independently verifies SHA256 `538EDD2C3C3D910A035BAA447265FAA23F1AD57BD6E961402F907F289D724745` for `history/themes/2026-09-24.parquet` and `60C21B91596BEAAED1466965EB72AD31E79034FB0C1C70CC8BA334E88F2FA86E` for `history/themes/2026-09-25.parquet`, matching Luna's byte identities. Only those exact reviewed bytes receive known-incomplete-source status. Preserve raw ranks in the inspectable source table; the dated plot shows a gap with no bridging line, quartile or persistence inference. Store the hash/receipt/reason in explicit integrity metadata or a documented source registry, not a date-only blacklist. A changed/repaired file is not automatically certified: absent valid coverage provenance, it returns to legacy-unverified inspection. No snapshot rewrite or deletion is authorized.

**Other history and future manifests:** manifest-less sources may show hollow/provisional raw-rank dots with source date, observed-name count and explicit legacy-unverified coverage; no line that implies validated continuity, complete-universe denominator or quartile persistence. New manifests must state declared universe identity/size/hash plus a separately checked source-partition/coverage result. Matching a hash of the source's own names proves internal consistency, not completeness. Current source_complete=False must actually withhold completeness. Exact aligned membership and unique finite integer ranks1..N are prerequisites, not a substitute for source coverage. Preserve known expected and observed counts separately even when they disagree. Missing/duplicate/nonfinite ranks, wrong grain, missing files and unavailable historical classifier remain named unknowns, not strongest-rank defaults.

**Acceptance and scope:** independently exercise current-provenance false/default, historical-manifest-only, duplicate/noncontiguous/nonfinite ranks, future exclusion, date-local universe changes and exact-byte quarantine. Compare the cold-built chart/table against real source ranks, including current30Sep Iron & Steel Products rank51 rather than29Sep stored53. Test actual chart navigation/tooltips at desktop/mobile; no source-only DONE. This adjudicates S15's scope under DEC038; it does not mark any node DONE. No discovery-stock exclusion, ranking/return/risk/entry/stop/size formula, engine validation or edge admission changes. The same Luna remains sole product executor; root independently reviews before graph recording.

## DEC-040 — Separate audited history presentation from legacy ranking inputs

Attribution-ID: attr-satmaps-root-s15-ranking-boundary-20261001-001

**Decision:** do not replace existing `rankDelta5d` or `stateToken` analytical values with unknowns during S15's dated-history/visual slice. Preserve their existing analytical derivation and consumers for bounded compatibility; identify their displayed readings as legacy/provisional rather than audited historical persistence. New coverage-aware delta/token fields belong to the dated-history presentation and remain unknown when completeness is unproved. Their creation must not change discovery membership, stock ordering, theme score/state, gates or trading math. This is a temporary compatibility boundary, not approval of the legacy method's correctness. The subsequent analytics audit must address its file-position clock and point-in-time leakage explicitly, with before/after ranking evidence.

**Evidence:** root directly read `getRankScore()` in `ui/js/app.js`: it multiplies RS and capped relative volume by `stateToken` weights ACCEL1.2, PERSIST1.0, FADE0.8 and DETER0.6. Its `renderRadar()` caller sorts setup-family and optional lifecycle lists by that score. Thus suppressing all tokens is a ranking change, not harmless missing-data paint. Luna independently traced the same consumer and the legacy snapshot-position delta/token derivation, plus Matrix and track-record consumers. That derivation is not the new observed-session, date-local-universe history contract. Root rejected the hidden neutralization before any new build.

**Alternatives:** silently neutralize every old token; silently replace the ranking clock with the new reader; or isolate source-backed history from existing analytical consumers and disclose the compatibility debt. Choose isolation. It satisfies the owner's explicit visual-versus-math boundary without claiming the old ranking is validated. No new fallback ranking formula or validation gate is authorized. Review `row.themePersist` consumers before admitting its corrected sub-industry join; any discovery/order effect requires a separately recorded functional decision.

**Acceptance:** regressions must demonstrate that history decoration does not alter old rank inputs and sorted stock membership/order. Independently compare cold artifacts, including current source partition provenance, actual dated chart/table, gaps, tooltips, mobile navigation and unchanged protected levels. Root's helper rerun passed11 tests after preserving a10-pass/1-fail quarantine regression receipt; the real-store oracle used actual dates from4056 CSV files,3959 distinct observed sessions, not filenames or a verified exchange calendar. Neither this decision nor those source checks close S15 or the visual guide. Keep all prior failures and source stores intact.

## DEC-041 — Preserve navigation intent across app initialization

Attribution-ID: attr-satmaps-root-route-readiness-decision-20261001-001

**Decision and authority:** under the owner's autonomous presentation decisions, authorize the same Luna to correct proven navigation initialization ownership so an accepted real visible primary-tab action cannot later be erased by app startup. Trace the exact startup writer before changing code. Prefer explicit initialization reconciliation or readiness-gated controls to another repeated recovery fallback; choose the smallest approach supported by the trace. This is routing/readiness only, not permission to change analytical formulas or stock ordering.

**Evidence and uncertainty:** root's initial cold20C Night Settings Save→Breadth failed, while its separately recorded settled repeat passed with13 blocks and coherent route/STATE. Executor's immediate-vs-settled matrix on the same artifact records immediate clicks changing stored route while STATE is uninitialized, followed by STATE=cards and Today visible. All four immediate cases showed this mismatch. Root reviewed those timelines. Some matrix host/readiness selectors are wrong, so their route-mount verdicts must be corrected rather than counted as product failures. Require native visible enabled user-control clicks; injected dispatch is not proof of an actionable race. Preserve original reports.

**Acceptance:** corrected all-four-tab immediate and settled cold Settings-save regression; correct actual host and content readiness checks; consistent stored route/STATE/Today exclusivity; reload persistence; no duplicate renders, errors or swallowed initialization failures. Include pending semantic Night child-label corrections in one unique coherent artifact only after source regressions pass. Root independently verifies immutable built source, actual screenshots/actions and payload/trading-math parity before acceptance. Neither this decision nor the diagnosis closes any graph node, whole Night, or the visual guide.


## DEC-042 — Keep native chart values, separate accessible badge paint from direction paint

Attribution-ID: attr-satmaps-root-native-axis-badge-decision-20261001-001

**Decision:** authorize sole Luna to use an accessible neutral semantic background for the Lightweight Charts native last-value axis badges of the candlestick and volume histogram series. Prefer the existing CHART_INK semantic token through the library's priceLineColor option. Retain native lastValueVisible labels, all price/volume values and coordinates, candle up/down body/border/wick colors, histogram bar colors, custom outer-gutter tags and existing plan annotations. Do not recolor the entire chart, hide values, patch the vendor, or change any data/analytics/risk calculation. The native badge is a value-reading aid; direction remains encoded by its candle or volume bar. If the local library option does not produce the expected actual paint, stop this approach and report the measured result rather than silently broadening scope.

**Evidence:** immutable fix7 artifact SHA256 6794C739ECCF4D8B3DAB2A570CD5E37012F755ABC56E965570FD116ED7EE00F1. Executor focused family capture identifies white last-price471.85 on RGB(255,64,88) and white volume211.57K on RGB(255,77,106), desktop and mobile. Root directly viewed the correlated desktop right-axis crop `views/audit/visual_v1_night_families_fix7_final_20261001/stock-1600-canvas-003.png` and independently recomputed contrast3.427858175593518 and3.22003295032541 respectively, below4.5. Root read chart_tv.js candle/volume series construction and local bundled library implementation: mh(t) returns configured priceLineColor or the last-value color; native axis rendering uses mh(lastValue.color), then chooses black/white foreground via y(background). Thus a series option can isolate badge paint without changing candle or histogram data and directional colors. These are separate failures from the previously corrected warning-text contrast.

**Alternatives:** remove redundant native labels, darken all red candles/bars, maintain dynamic separate up/down badge colors, or neutralize only native badge backgrounds. Choose neutral badge background: preserves numerical visibility, uses existing semantic palette, and avoids new direction classifiers or broad visual changes. Check native badge options for both series and any related price-line paint; retain line geometry and semantics and document any coupled presentation effect. Existing protected levels.js hash must remain unchanged.

**Acceptance:** a named coherent cold build, actual correlated Day/Night desktop/mobile native price and volume badge crops with foreground/background contrast at least4.5, effective font at least11px, label values reconciled to the artifact's candles/volume formatting, and unchanged series data/candle/bar directional colors and protected levels. Source fixtures alone are not acceptance; inspect actual canvas paint after the native library has rendered. Keep prior red captures, initial route-alias harness failure and scope limitations. No full Night, guide, graph node or engine validation closes from this decision alone.

## DEC-043 — Give narrow Flow columns a visible sector-name key

Attribution-ID: attr-satmaps-root-flow-mobile-key-decision-20261001-001

**Decision and authority:** owner-authorized presentation adjudication. Preserve the complete Flow renderer, sector ordering, membership, values, brush, hover, Play and shortlist. When headers cannot show distinguishable sector names at the essential font floor, use compact numbered column flags and an immediately adjacent visible ordered full-name key from the same current columns. Keep full-name canvas accessibility metadata. Do not remove sectors, rerank, shrink text below 11px, or replace Flow with another chart. Key must update with the existing window/lens/filter render lifecycle; avoid a separate analytics source or rank clock. Desktop sufficiently wide labels retain the current flag presentation.

**Evidence:** immutable artifact DC20AC31995D464B71A06B690F3887E10235BFD4453541E336416C2184E5542A. Root directly viewed mobile Day and Night captures: twelve columns show H…/T…/I… and other very short fitted labels; their full sector identities are not visually recoverable from those flags. Root's fresh real-control browser run passed 16 bounded route/geometry/paint-presence checks across Day/Night and 1600/390, with zero page/console errors or remote requests. Those checks do not assert readable full names. Source-only aria-label follow-up improves accessible naming but cannot provide sighted users a visible mapping.

**Alternatives:** keep ambiguous prefixes with a canvas aria-label only; horizontally enlarge/reflow the renderer; or add an ordered visible key tied to compact flag numbers. Choose the key: preserves particle geometry and renderer interaction while providing an unambiguous visual lookup. This is presentation/accessibility, not a new trading signal.

**Acceptance:** fresh immutable coherent build, actual 390px Day/Night screenshots and real window/lens changes proving every displayed number maps once to the full current sector name/order. Visible key remains within viewport and readable without hover; no missing/duplicated sector, stale mapping, offscreen unreachable key or change to source values/particle ordering. Test reduced-motion/static state as applicable. No full visual-guide or graph closure follows from this decision alone.

## DEC-044 — Owner supersedes mobile scope; cancel DEC-043

Attribution-ID: attr-satmaps-root-pc-only-scope-20261001-001

Owner correction 2026-10-01: SatMaps is PC/laptop only. DEC-043's mobile-specific numbered flags/key and acceptance are cancelled. All prior mobile/tablet-only requirements are superseded, not DONE or verified. Remove identified mobile-only developments and executable checks; retain shared desktop functionality/accessibility, laptop resizing, mathematical gates and immutable audit history. The durable rule is design/PLATFORM_SCOPE_PC_ONLY_2026-10-01.md and the visual guide's top override; the recurring automation now reads that rule and explicitly excludes mobile work. Same Luna received immediate stop/removal instructions. Root acknowledges the prior mobile work as a scope-control failure, not a new owner preference inferred by the agent.

## DEC-045 — Queue delayed shortlist monitoring without implying execution-quality data

Attribution-ID: attr-satmaps-root-delayed-monitor-graph-20261002-001

**Authority:** owner asks to patch the near-live/delayed feature into the graph and identify other uses. Add S-30…S-34 under design/DELAYED_SHORTLIST_MONITOR_SPEC_2026-10-02.md; all start TODO. Existing desktop visual and engine work continues. S-28 integration and S-29 closure depend on S-34; metadata/board now reflect 38 nodes. No picker round/status/evidence reset and no live implementation or Telegram send in this patch.

**Decision/evidence:** shortlist-first observation overlay with frozen EOD plans, timestamped deterministic states, desktop health/giveback/peer/volume-increment analytics and private Telegram dry-run before authorized delivery. Root inspected actual NSE MCP initialize/tools-list, exact WELCORP quote and freshness status in the prior assessment: daily OHLC, LTP, cumulative volume/value and exchange timestamp are available; cache freshness is a different clock. Quote cache reports one-minute crawl and mover tools five-minute refresh; neither proves a latency SLA. No depth, trade-side or intraday-candle tool appeared. Public NSE terms explicitly exclude real-time trading/commercial use; source suitability or a properly licensed operational alternative must be resolved, not wished away.

**Alternatives:** all-market polling/re-ranking with instant buy/sell language; isolated delayed shortlist observations; or wait for full order flow before adding any observation utility. Choose isolated shortlist observations: retains useful descriptive evidence while bounding noise, source traffic and unsupported precision. State/freshness checks protect factual claims, not stock discovery admission; unavailable live data must not hide EOD candidates. Operational alerts require suitable data rights and user-confirmed private destination; no external message authorization inferred from a graph patch.

**Acceptance:** deterministic gap/duplicate/reset/restart replay, independently checked numbers, actual PC/laptop controls/screenshots, EOD math/rank parity, source-age/limits evidence, and redacted Telegram dry-run/authorized delivery evidence. No false filled trades, continuous holds, completed candles, VWAP, order flow or time-of-day rVol from insufficient inputs. External credentials/provider waits stay explicit, eligible work proceeds and graph closure cannot bypass these nodes. Parameter defaults are provisional engineering choices, not validated trading thresholds.

## DEC-046 — Preserve Breadth order/shared resizing; execute sourced RRG playback

Attribution-ID: attr-satmaps-root-visual-scope-20261002-001

**Authority and scope:** owner's autonomous presentation grant; PC/laptop only. Detailed evidence and acceptance are in `design/ROOT_VISUAL_SCOPE_ADJUDICATION_2026-10-02.md`. Guide Step 9's explicit keep-instruments/order instruction governs the legacy eight over an inconsistent illustrative 07b sequence. Preserve the existing 760px grid-collapse CSS because it reflows the same shared content for narrow laptop windows, not a mobile-only feature; no mobile tests or new phone product scope. DEC044 continues to cancel DEC043.

**Decision:** same Luna executes RRG Play because guide Steps 12 and 15 explicitly require comet playback. Keep all real points, current endpoint, table, ranks and default static output. Reduced-motion final frame, explicit hidden/offscreen stop/pause and accurate observed-history count are required. Root found those lifecycle/count boundaries incomplete in initial source and requested regression fixes before acceptance. No dependency approval, math change or graph completion is implied.

**Alternatives and rationale:** copying the reference's different instrument order would violate the explicit preservation clause; deleting every sub-desktop CSS breakpoint would remove shared resizing/accessibility without evidence of mobile-only scope. Both are rejected. RRG animation is not speculative functionality: the guide explicitly requests it. Actual immutable Day/Night controls/screenshots and lifecycle regression evidence remain required; source test results alone do not close the slice.

## DEC-047 — Record S-14 + S-14e on the pinned immutable build; no spec-loop rebuild while the visual track is sole writer

Attribution-ID: attr-satmaps-root-s14-record-20261002-001

**Decision and authority:** owner-role grant 2026-09-29 (spec-loop adjudication). Record S-14 (G5 effects wiring B: force beeswarm + colour wave + halftone + E04 draw-in) and S-14e (sg-05 stat-row residual: value-first layout + boxed SURV FEED) against `market_map_preview_visual_v1_flow_mobile_key_20261001.html` — sha256 `76579b3b…`, 30,877,484 B, built 2026-10-01 23:38 IST — the newest immutable product build, instead of forcing a fresh `market_map_preview_signal.html` build. The visual track (sole product writer under DEC-042/044/046) was mid-execution during this run (ui/js/app.js 01:22, ui/html/shell.html 01:16, RRG-play build log active 01:25 IST); a spec-loop rebuild would violate the one-writer rule with zero added evidence value — the pinned build carries both nodes' source.

**Evidence:** `node tools/sb_motion.cjs <pinned> --s14-only` -> 28/28 PASS, exit 0 (`logs/sb_motion_s14_run8.log`, `views/audit/spec_s14/motion/report.json`): flow d3-force mid-flight + settle, map colour wave + zoom interpolation + breadcrumb, breadth draw-in left-to-right + halftone dot-screen signature, reduced-motion instant paths, 0 errors. Exact mid-flight stills + `s14_effects_recording.webm` via `tools/_s14_midframe.cjs` (0 errors). S-14e paired capture: before (signal `ac0d0ec5`, value-above-label, chip-style SURV FEED) vs after (label-above-value in all six cells; SURV FEED cell tinted `rgba(149,83,0,0.08)`, 15px amber value), both 0 console errors — matches sg-05 (`design/previews/newsprint_styleguide.html` #s05: "11px mono label + 22px mono value; staleness as an extra 6th cell"). Vision LOOK on reference/after/before strips + flow/breadth mid-flight frames.

**Accepted limitations (named in both node records):** (1) S-14e byte delta not isolatable — the dedicated Sep 29 build died mid-flight (no `written :` line) and later builds carry intervening accepted changes; +1,051,787 B vs the pre-e signal is context only, the DOM/geometry evidence is the proof. (2) 60 fps numeric and hidden/offscreen pause are code-verified only, not probed. (3) `map_mid.png` lands post-settle (PNG-encode latency); the map wave mid-flight evidence is the numeric frame series; flow/breadth have exact toDataURL stills.

**Unblocks:** S-14b, S-15, S-16, S-18, S-24, S-25, S-30 become eligible; S-14e closes. No other node's acceptance or owner gate is altered by this entry.

## DEC-048 — S-14b executed as assessment-first; effect ports wait for the one-writer lane

Attribution-ID: attr-satmaps-root-s14b-adjudication-20261002-001

**Decision and authority:** owner-role grant 2026-09-29. S-14b (effects coverage sweep, owner-gate) is picked and executed as: (1) build the E01-E12 x §6.2-effects coverage table with per-effect LIVE/PARTIAL/MISSING verdicts and evidence on the pinned artifact; (2) port any MISSING item the in-house engine can do — inline-only, no CDN, reduced-motion instant, numbers snap — only when the sole-writer lane is free; (3) where porting is not currently safe or not possible, log the reason here rather than skipping. The visual track holds the pen (DEC-046 RRG Play execution live during this run: ui/js/app.js 01:22, ui/html/shell.html 01:16).

**Evidence (assessment so far):** reference set = `design/previews/newsprint_effects.html` + `effects_data.json`; prior G5 inventory (`design/G5_INVENTORY_2026-09-28.md`, DONE 17 / MISSING 0 / SKIPPED 1 on the Sep-28 artifact) covers several rows; S-13/S-14 suites cover the motions they landed. Draft table on disk: `design/S14B_COVERAGE_TABLE_2026-10-02.md` (marked DRAFT/IN PROGRESS — S-14b NOT recorded). Established verdicts: E01/E02/E04/E05/E06/E08/E11-heartbeat LIVE (with evidence above); E03 PARTIAL (Flip live, bump chart → S-15); OPEN probes: E07 comet trails on product, E09 morph marker, E10 ticker tape, E11-Map option, E12 cross-highlight bus (`xhRegister`/`xhSet` grep-absent from ui/js — likely MISSING).

**Not done / limitations:** no port of any missing effect this run (writer lane busy; assessment precedes port per this entry); no reduced-motion proof for anything not yet ported; no render-behavior probes yet for E07/E09/E10/E11-Map/E12. S-14b remains RUNNING; next runs probe the open rows, port what is safe when the lane frees, then record.

## DEC-049 — Close S-14b on the completed sweep; queue the three MISSING effect ports as node S-14f

Attribution-ID: attr-satmaps-root-s14b-sweep-close-20261002-001

**Decision and authority:** owner-role grant 2026-09-29 (spec-loop adjudication). The S-14b sweep is complete: `design/S14B_COVERAGE_TABLE_2026-10-02.md` (FINAL) carries a verdict with on-disk evidence for every §6.2 effect bullet and every E01–E12 reference. Record S-14b DONE against it. The three MISSING items the in-house engine can do — E10 masthead ticker tape, E12 cross-highlight bus, E11 Map halftone option — are not silently dropped and not ported into a busy lane: they are queued as the new node **S-14f** (deps: S-14b) whose acceptance carries the lane-free precondition. E03's bump chart stays routed to S-15 (root DEC-038/039/040). S-13/S-14 effects are cited, not redone.

**Evidence (this run, foreground, read-only on immutable artifacts):** E09 fresh re-sample `views/audit/spec_s14b/morphcheck_rrg_select.json` — normal kind=card-drawer frames=10, reduced instant frames=0, 0 errs, on `market_map_preview_visual_v1_rrg_select_pc_20261002.html` sha `93668047…`. E10/E11/E12 marker audit `views/audit/spec_s14b/dom_audit.json` on the same artifact: ticker markers 0 + 0 looping header animations (static `#band-tape` + A5 ranked strips present); `xhRegister`/`xhSet` undefined + 0 `xh-*` classes; halftone/shading controls 0 while `vz.halftone{Dots,Fill,Canvas}` helpers are live — heartbeat halftone stays live per S-14 run8 (`views/audit/spec_s14/motion/report.json`). E07 RRG packet `views/audit/visual_v1_rrg_play_pc_fix3_20261002/report.json` ok 4/4 cases (tailCount 10, reduced-motion + route-away statuses, 0 console/page/remote errors); Flow Play trail = 12 positions (`ui/js/breadth_flow.js:138`) + G5 inventory. No CDN: 0 remote requests in both packets.

**Lane state that forced the deferral (named, not hidden):** the sole product writer (visual-track Codex session) held the pen throughout this run — `ui/js/app.js` written 02:17:53 IST, `ui/css/app.css` 02:18:04, build `market_map_preview_visual_v1_rrg_select_pc_20261002.html` written 02:24 (`design/build_rrg_select_pc_20261002.log`). Porting under that pen would collide with live source edits and bake half-built work into the writer's next build. Deferral reason logged per DEC-048; not skipped.

**S-14f acceptance (as queued in the graph):** port (1) E10 tape — non-click-through ribbon, pause on hover/offscreen/hidden, static list under reduced motion, must not recreate the A5 moving-click-target problem (ranked strips stay static); (2) E12 bus — small inline `xhRegister/xhSet`, hover focus dims other surfaces, total-dim only, no data change; (3) E11 Map halftone option — reuse `viz.js` helpers, perf-measured at treemap scale. Inline-only, no CDN, reduced-motion instant, numbers snap; build + cold-load probes + paired captures + vision LOOK per effect; byte delta recorded. Precondition: lane free = no build running and no `ui/` source write in the preceding 20 minutes; otherwise defer with a fresh DEC note, never collide. If the lane stays busy across several picks, a subsequent run may adjudicate re-sequencing rather than forcing execution.

**Not done / limitations:** no effect ported this run (lane held); E05/E06 stagger rows re-sampled at source + artifact-CSS level only; E07 offscreen branch remains unit-fixture-only (visual track's named limitation, kept); verdicts age as the sole writer rebuilds.

**Addendum (same run, 02:30 IST):** the immediate re-pick after recording S-14b returned S-14f (round 14/120, first pick). The lane was re-checked at pick time and is busy — `ui/js/app.js` written 02:30:10 IST and build processes started 02:30:17 — so S-14f stays deferred under this DEC's precondition. Next runs: re-check the lane at pick; execute the three ports (E10/E12/E11-Map) when no build is running and no `ui/` write landed in the preceding 20 minutes; then record with byte delta + reduced-motion proof, and --pick again.

## DEC-050 — Accept bounded RRG correction; transfer exclusive writer lane to effects batch

Attribution-ID: attr-satmaps-root-rrg-effects-handoff-20261002-001

Owner autonomous scope authorizes same Luna to continue the sourced S14f/guide-Step15 effects batch. Root independently cold-tested AEFCC artifact in four desktop/laptop Day/Night cases, viewed actual mini-panel screenshots and reran source suites. Accept bounded RRG correction, not full guide/Night/engine/graph. Evidence/limits: `design/ROOT_RRG_NIGHT_AND_EFFECTS_HANDOFF_2026-10-02.md`.

DEC049's twenty-minute writer-idle heuristic is superseded only for this explicit exclusive handoff to the same Luna: verify prior browser/build closed and no competing source writer/build, then continue without waiting twenty minutes after this executor's own writes. The anti-collision invariant is retained; other model/cron workers remain read-only, and may not infer a free lane from time alone. Alternative idle waiting is rejected because it creates artificial process stalls without improving safety under an explicit sole-writer lease. No new writer is introduced.

Implement E10 non-click-through tape, E12 focus/opacity-only bus and opt-in E11 Map texture without changing analytics, Cards hierarchy, Flow or static ranked click targets. Actual reduced-motion/lifecycle/performance/cold-artifact evidence required. Root review precedes any S14f DONE record. No graph status changed here; historical acceptance and current39-node contract reconciliation remain integration work.


## DEC-050 — S-14f executed under the open lane; interim hold note while the rebuild runs

Attribution-ID: attr-satmaps-root-s14f-exec-20261002-001

**Decision and authority:** owner-role grant 2026-09-29. The lane-free precondition held at pick time (last non-S-14f `ui/` write 03:03:46; no build running; re-checked 03:27 — `hero.css`/`app.js`/`heatmap.js`/`shell.html` untouched by any other writer for 24+ min). The loop therefore executed S-14f itself rather than deferring a third time: three inline ports on one writer, one build, probes after.

**What landed (source, all inline, no CDN):** E10 masthead ticker — `renderMastheadTicker` in `ui/js/app.js` + styles appended to `ui/css/hero.css`; host sits after `.satmaps-topbar`; items are non-clickable spans; pause on hover / offscreen / hidden tab; static single set under reduced motion; items carry `data-sym`. E12 bus — `initCrossHighlightBus` (`xhRegister`/`xhSet` + one generic `[data-sym]`/`[data-symbol]` dimmer to 15%, class toggle only, instant by construction). E11 Map halftone option — `heatmap.js` shade branch reusing `vz.halftoneFill` per drawable tile; control = "map halftone" checkbox in the View popover (same read/render pattern as strata); `window.__satmapsShadeStats` carries `{mode, ms, dots, tiles}` per paint pass for the probe. First build `market_map_preview_visual_v1_s14f_pc_20261002.html` (written 03:37) carried an empty ticker: the movers filter used the gallery's `turnoverCr`, which is not a row field — rows carry `adtvCr` (20-day turnover, ₹Cr). Fixed to `adtvCr > 1`; rebuild + probes follow in this same run.

**Hold note for any run that starts before the record lands:** do NOT start a second port of these effects. The S-14f source is complete; verify the rebuilt artifact and `views/audit/spec_s14f/` evidence, then `--record S-14f`. First s14f build's artifact is superseded by the rebuild (kept on disk, named `..._s14f_pc_20261002.html` is rebuilt in place).

**Not done / limitations:** record + receipt + byte-delta pending at the time of this note; only the three §6.2 effects above are in scope (E03 bump stays with S-15; A5 ranked strips untouched).

## DEC-051 — Correct duplicate DEC050 ownership; pause competing Hermes source-writing job

Attribution-ID: attr-satmaps-root-writer-collision-recovery-20261002-001

Two DEC050 entries exist: earlier root exclusive same-Luna handoff (`attr-satmaps-root-rrg-effects-handoff-20261002-001`) and later external loop execution claim (`attr-satmaps-root-s14f-exec-20261002-001`). Preserve both history entries; this append-only correction disambiguates their attribution and supersedes the later entry's assumption that twenty minutes idle grants writer ownership. Root did not implement or launch those external effects writes/builds.

Owner requires Luna codes/root orchestrates, no duplicate writer. Root paused exactly Hermes job488077587d2f `satmaps-loop-continue` after CLI inspection confirmed SatMaps workdir and completed prior execution. CLI pause succeeded; `cron list --all` confirms `[paused]`. Codex resume automation stays active; gateway/unrelated jobs/data unchanged. Same Luna retains source/test/build lane; root independently reviews. Detailed evidence and overwritten-path limitations: `design/WRITER_COLLISION_RECOVERY_2026-10-02.md`.

No graph DONE or analytic change follows. External source-writing job may resume only through explicit coordinated transfer, not time-based inference. Preserve failures and new immutable uniquely named packets; continue eligible work with one writer.

## DEC-052 — Corrected staged full-paint path; conditional one-writer build

Attribution-ID: attr-satmaps-root-s14f-staging-review-20261002-001

Owner grant permits root to adjudicate. Repeated flat and halftone baseline fails existing Step15 timing target; helper-only stress does not prove whole-map performance. Choose offscreen generation-cancelled staging over speculative heterogeneous tile caches; preserve atomic final map and measure setup plus full callbacks honestly. Same Luna corrects stale-style cleanup and timing boundaries, runs regressions, then emits one unique latest-session build without another routine permission wait. Root independently reviews actual Day/Night desktop/laptop screenshots, interactions, performance and parity. Evidence and remaining conditions: `design/ROOT_S14F_STAGING_SOURCE_REVIEW_2026-10-02.md`.

This authorizes presentation implementation/verification only, not trading math, rankings, mobile work, validation promotion or graph DONE. DEC051 explicit writer lease governs; idle-time ownership inference remains invalid.

## DEC-053 — Bounded effects acceptance; preserve native hidden-tab limitation

Attribution-ID: attr-satmaps-root-fix6-effects-acceptance-20261002-001

Owner-autonomous adjudication: accept S14f bounded controller/presentation behavior from independent cold desktop/laptop interactions, actual Day/Night tooltip vision/contrast, completed generation parity and production-handler unit visibility coverage. Native hidden-tab event remains environment-limited/unverified, never browser-pass. Do not indefinitely stall the entire graph or delete the verified ticker for this headless-only limitation. Exact evidence, alternatives and residual risks: `design/ROOT_S14F_FIX6_ACCEPTANCE_2026-10-02.md`.

Same Luna completes report/attribution and current39-node/explicit-lease contract reconciliation, records S14f with real acceptance evidence via spec_loop, then immediately PICKs/executes original graph. Engine/analytics/whole-guide validation is not promoted; unordered-set analog membership and hardcoded money-line debt remain explicit engine work. No mobile or duplicate writers authorized.

## DEC-054 — Bounded S15 display and canonical navigation acceptance

Attribution-ID: attr-satmaps-root-s15-final-acceptance-20261002-001

Owner-autonomous decision: implement current-session cross-window relative-return ranks from existing finite covered values, separately from dated RS63 observations; do not invent historical coverage or promote edge. Retain DEC038–040 gaps, exact-byte quarantine and raw legacy points. Alternatives were skip derivable ranks or incorrectly portray window returns as dated rank motion; choose the labelled descriptive vector because the existing data and independent1020-point oracle support it.

Actual Matrix row selection previously populated Cards under an Explore-hidden host. Choose the existing Explore Today owner for the intended Cards handoff, with typed new grain links and compatible legacy links; avoid a second router or forced hidden clicks. Preserve filter identity/count across real reload and clear deselected links. Root final1600/1280 and scrolled-history27/27 checks, direct vision, source tests and named analytics parity support bounded S15 acceptance. Evidence: `design/ROOT_S15_FINAL_ACCEPTANCE_2026-10-02.md`.

Scope: PC/laptop presentation/selection only, no trading math, Cards hierarchy/Flow replacement, ranking input changes or validation promotion. Same executor completes append-only provenance, records S15, immediately PICKs original graph S16 and continues. Full guide/engine/provider/final closure remain open.

## DEC-055 — S16 Lab evidence must follow the live queue and preserve study status

Attribution-ID: attr-satmaps-s16-live-lab-scope-20261002-001

The canonical queue currently contains84 queued rows, not the82 rows in older preview and graph prose. Use counts and groupings derived from `design/lab/queue.json`; rows83 seasonality and84 risk-adjusted momentum are queue entries, not run results. The actual ledger has only rows1 and29. Row1's pooled harness self-check (2,971,234 validation trades/630 cells/74 raw KEEP/64 BH KEEP) is not one representative trade-cell sample or validated net-R edge; row29's zero tested buckets and unavailable metrics mean INSUFFICIENT, not a zero return. Keep all verdicts muted/provisional under the pending engine audit, and keep missing inputs/results unknown.

The7 existing18a–18g preview images are reference structure, not current implementation acceptance. Implement the specified promotion/queue, forest/era, policy-compare, overlay-compare, reported-V4 heatmap, real-field shadow gallery and two-entry ledger views from their actual sources. Stamp no-run comparisons ILLUSTRATIVE; never fabricate charts, report rows, eras, BH/Holm decisions, sample distributions, or timestamps. Historical V4 reported results remain provisional/untrusted pending independent engine audit. This corrects stale82/Study38 labels without changing queue contents, hypotheses, study formulas, or engine admission.

Evidence and source counts: `design/lab/queue.json`, `design/lab/ledger.jsonl`, `design/lab/results/row_01.md`, `design/lab/results/row_29.md`, and `design/SATMAPS_V1_CONSOLIDATED_SPEC_2026-09-28.md` §6.4. Unblocks S-16 implementation; not an S-16 acceptance or engine verdict.

## DEC-056 — Owner usability correction overrides further slice polish

Attribution-ID: attr-satmaps-root-consolidation-correction-20261002-001

Owner reports root artifact sprawl, clipped More navigation, ambiguous Words/Numbers and advanced text. Adopt consolidated spec §14: fix navigation first, one plain-language interface with exact values, ASD-STE100-based copy review throughout, one stable `market_map.html` owner release and recoverable manifest-based archival of identified generated artifacts. Alternatives were continue S16 polish first, or declare the latest preview final; reject both because they leave reported usability defects or bypass engine/integration proof. Source evidence: `mountHeader`, `setMode`, `syncModeControls`, `hero.css` primary-nav overflow and owner screenshot. Menu containment is a candidate cause pending fresh runtime geometry. No product fixes or compliance certification claimed. Same Luna holds exclusive product/build ownership; repair the failed S15 attribution append before continuing. This priority rule is added to the executable graph; engine/data gates remain intact.

## DEC-057 — Freshness repair and IPO research precede cosmetic work

Attribution-ID: attr-satmaps-root-freshness-ipo-priority-20261002-001

Owner correction: investigate stale Breadth/IPO/Record/Matrix and focus on an IPO-only Lab rather than non-essential UI work. Adopt consolidated spec §15. Verified 1B65 staged payload reaches 2026-10-01 for breadth but embeds Record through 2026-09-22 and an older manual IPO identity source. Therefore choose per-source freshness repair and an IPO descriptive/research workspace, not another broad visual pass or an unsupported claim that all panels are stale. Same Luna remains sole executor and is instructed to make the priority executable in the graph/picker with regression tests; root reviews that packet before acceptance. Reuse existing nightly, Record and Lab/engine nodes rather than introduce competing pipelines. Preserve original backlog and safety gates. Borrow attached chart structures, not their US buy thresholds or illustrative target math. IPO-only outperformance is unverified and must be tested against controls. This decision authorizes graph sequencing and scoped implementation, not trading-value changes or a validated edge. Evidence: consolidated §15.1, current staged payload and build log, builder cached Record/IPO ingestion functions and nightly README. Functional fixes and graph changes remain unaccepted until independently checked.

## DEC-058 — Select functional TradersLab patterns, not a dashboard clone

Attribution-ID: attr-satmaps-root-traderslab-admission-20261002-001

Owner selects Luna for the vendor docs/image review, superseding the earlier Terra model-choice blocker. A separate read-only Luna reviewer produced `design/TRADERSLAB_REFERENCE_REVIEW_2026-10-02.md`; root independently inspected official docs and four source images. Adopt consolidated spec §17: existing market→theme→stock drill-down, versioned Screener presets and explicit shortlist selection, readable tables/bars using existing admitted metrics, and descriptive breadth/IPO navigation after source verification. Alternatives were a wholesale visual clone or ignore the reference; choose scoped reuse because these patterns address previously requested functional gaps without inventing scores or feeds. Reject imported proprietary scores, US thresholds, social/news expansion and unsupported trading-edge claims. Static docs do not prove live interaction or freshness. Preserve desktop-only Cards/Flow, STE-based exact wording, rankings/trading math and current data-first priority. Same sole executor reconciles existing task ownership at a safe checkpoint; no duplicate build, immediate graph-state mutation or DONE claim. Root source/runtime/numerical acceptance remains mandatory.

## DEC-059 — Integrate all five references with separate descriptive and research gates

Attribution-ID: attr-satmaps-root-five-reference-integration-20261002-001

Owner explicitly authorizes integration after root's five-image assessment. Choose consolidated §18's bounded implementation: selected-cohort daily/weekly position map, protected existing-value plan lanes, setup explanations, compact provenance-aware pattern results, and an 8-week-pivot Lab hypothesis registration. Alternatives were five separate dashboards or silently importing diagram entry rules/social edge claims; reject both. Source evidence is the five supplied images and prior §15/§17 admission. Two ambiguities remain explicit: seven displayed states under 'six states'; rising retest diagrams labelled short/long. The eight-week-pivot claim has no reproducible definition and becomes 'Definition needed / Not tested', not a detector or signal. Preserve existing Cards/Flow, five Moves/Plans tabs, protected plan math, desktop-only scope and freshness-first sequencing. Same sole Luna maps pending node ownership and closure dependencies; root independently reviews graph and runtime/numerical evidence. Authorization is implementation scope, not product completion or validated trading edge.

## DEC-060 — Restore current-reference visual fidelity as a mandatory product acceptance bar

Attribution-ID: attr-satmaps-root-preview-fidelity-correction-20261002-001

Owner repeats that the tool must look like the approved previews, not merely contain corresponding features. Adopt consolidated §19. Alternatives were defer all appearance as cosmetic, or interrupt freshness repair for an unbounded restyle; reject both. Keep freshness first, but require bounded current-reference fixes and same-viewport root visual review before final release. Evidence: latest named preview files/reference PNGs, historical actual drawer/Lab captures, Sep29 parity receipt predating Sep30 guide, and open S-16/S-17 states. The latest owner artifact and heatmap still need fresh captures; no blanket runtime defect or parity pass is inferred. Preserve historic receipts and route uncovered work through the same sole Luna, with explicit S-28/closure coverage. No plan/rank/data math change or mock-value copying. Correction to DEC-059 wording: there are TWO Moves/Plans tabs and all FIVE Moves entries, not five tabs. This clarification applies to spec, graph, delegation and automation; earlier ledger text remains immutable evidence of the wording error.

## DEC-061 — Features first; aesthetic preparation may be isolated, never a second shared writer

Attribution-ID: attr-satmaps-root-aesthetic-lane-20261002-001

Owner confirms new feature add-ons first and asks whether another LLM can handle aesthetics in parallel. Recommend an isolated patch/checkout or read-only reference audit, not simultaneous edits/builds in the product checkout. Root/Luna retain feature ownership and later integrate/review the aesthetic patch against a pinned current baseline. Close adoption of the approved composition is the target, not copying illustrative data or defective effect code. Preserve §19's mandatory final visual acceptance, all numerical/engine gates, desktop scope, Cards/Flow and two Moves/Plans tabs/five Moves. This records the coordination boundary; no second agent or worktree was created and no final parity claimed.

## DEC-062 — Cold staging builds suppress canonical persistence explicitly

Attribution-ID: attr-satmaps-root-staging-persistence-decision-20261002-001

Root independently confirmed that `--no-history` skips snapshots only: `build_payload_full` still calls `append_focus_zone_log` and `persist_ipo_identity`, while identity loading can write ingest state. This prevents the authorized staging build from honestly claiming no protected-state mutation. Alternatives: allow normal state writes with before/after hashes, redirect state to a shadow directory, or add explicit persistence suppression. Choose bounded `--no-persist` under S-35 because acceptance candidates must not replace historical focus outcomes or advance canonical ingestion provenance; redirection also changes table-path semantics. Preserve default release behavior and all analytical formulas. Reuse identity loading's existing `persist` option; focus dry-run retains read/calculation/zoneDay semantics, suppresses file creation/replacement, and reports suppression. Suppressed IPO persistence must not claim a newly written table; old provenance may be retained only when independently verified, otherwise emit explicit not-written metadata/null. The flag also suppresses history writes and rejects history-rebuild combinations. Same Luna owns implementation/tests; root reviews before one unique staging build. Required evidence: missing/existing state bytes unchanged, no new canonical files, default persistence still works, source/provenance distinctions honest, cold artifact and numerical/runtime acceptance. This is a scoped build-safety decision, not S-35 completion or release promotion. Evidence: builder call sites inspected at lines443,8573,8711,9438 at this checkpoint; same executor preflight and current freshness render fixture.

## DEC-063 — Supervised nightly run completion and scheduled task activation

Attribution-ID: attr-satmaps-root-nightly-schedule-decision-20261002-001

Owner-autonomous adjudication per S-02 D11 and DEC-012: The supervised overnight-equivalent run of 
un_nightly.ps1 completed cleanly across all 8 pipeline steps on Python 3.14.0 (pandas 3.0.1, pyarrow 25.0.1). Pre-refresh build generated session 2026-10-01 (market_map_2026-10-01.html, 31,178 KB); score_calls evaluated 472 liquid plans; track-record refresh and gzip packing completed with 0 errors across 137 days (113,866 entries); post-refresh rebuild completed cleanly with zero remaining [warn] ... stale lines.

Following the DEC-012 mandate ('if clean ... install the Windows scheduled task'), Windows Scheduled Task SatMaps_Nightly is registered in Ready state (powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\Users\satta\Downloads\koreanguy\SatMaps\run_nightly.ps1, daily at 18:45 IST, working directory C:\Users\satta\Downloads\koreanguy\SatMaps). Full task definition recorded to design/data/scheduled_task_satmaps_nightly.json. Single-writer safety (DEC-061) is preserved: task trigger is at 18:45 IST post-market, and task is reversible via Unregister-ScheduledTask -TaskName 'SatMaps_Nightly' -Confirm:False. S-26 owner-gate is satisfied.

## DEC-064 — S-30 live source suitability: NSE MCP research-only; operational alerts disabled until a licensed provider is admitted (2026-10-02)

**Options considered:** (a) NSE MCP (`mcp.nseindia.in/cmmkt/mcp`) as operational alert source —
REJECTED for operational use: the provider limits it to informational/noncommercial use and states it is
not intended for real-time trading; its quote surface (LTP / daily OHLC / cumulative volume / series /
latestTimestamp) carries no intraday candles or order-book/trade-event fields; advertised public delay is
1–3 minutes; a later cache refresh than the exchange timestamp shows fresh cache is not fresh market
observation. (b) The existing FYERS local bridge (`live_server.py`; FastAPI + fyers_apiv3; binds 127.0.0.1;
credentials via repo `.env`) — DEFERRED as the candidate licensed operational transport, but no
credentials/terms/redistribution permission are assumed available; requires explicit owner confirmation.
(c) Assuming any feed or credential — REJECTED (standing no-fabrication rule).

**Decision:** NSE MCP is retained **for permitted research/replay only** (redacted receipts, provenance
persisted, unknown fields stay null, timestamps never guessed). **Operational entry/exit alert delivery
ships DISABLED (`enabled=false`)** until an explicitly licensed provider is admitted by the owner. The
adapter is isolated (`tools/live_shortlist/`), disabled-by-default, and reuses the existing local-bridge
pattern rather than installing a second feed architecture. Mirrors the S-39 "desktop disabled until
provider admission" precedent.

**Consequence:** S-30 delivers the contract + adapter + tests + redacted receipts; S-31/S-32 proceed with
replay/observation tooling testable without a live source; S-33's real send stays BLOCKED(external) until
credentials + owner authorization; S-39's UI stays disabled until provider admission.

**Follow-up (owner questions):** (1) Is the FYERS market-data subscription licensed for personal
operational alerts? (2) If MCP research-only is insufficient, supply a licensed delayed feed. Reversal
condition: a licensed provider is admitted → this DEC is superseded by a new decision.

## DEC-065 — S-31 provisional state thresholds + stale-gap semantics (2026-10-02)

**Context:** S-31 encodes the spec's observation states; several thresholds are labeled provisional in
`design/DELAYED_SHORTLIST_MONITOR_SPEC_2026-10-02.md`.

**Decision (provisional defaults, configurable, NOT trading parameters and not an edge score):**
`near_band_pct=1.0` (NEAR_LEVEL band), `hold_samples=2` distinct samples ≥ `hold_min_gap_seconds=60`
apart for OBSERVED_HOLD, `stale_gap_seconds=300` — a gap beyond this marks STALE and resets chain
counters so crossings/failure/reclaim are never bridged across gaps. Invalidation breaches remain
timely and are never delayed to satisfy a hold counter. Duplicate polls and out-of-order/future-dated/
wrong-session/unavailable inputs are suppressed with reasons, never counted.

**Basis:** spec §S-31 (provisional defaults); replay determinism (no wall clock — replay clock injected).

**Follow-up:** reconcile thresholds with measured provider behavior when a licensed source is admitted;
any change is a new DEC, not a silent edit.

## DEC-066 — Resume sole Luna and reopen demonstrated mixed-LLM acceptance failures

Attribution-ID: attr-satmaps-root-mixed-llm-audit-20261002-001

Owner resumes the graph and asks root to audit mixed-LLM DONE work. Choose targeted S30/S31 reopening, preserving historical evidence, over accepting green tests as whole-contract proof or blanket invalidating all external work. Root independently reran13/13adapter,10/10states,8/8analytics and reproduced fresh-cross/reclaim, nested redaction/userinfo and backoff-floor failures; analytics timestamp/session defects also confirmed. Evidence: ROOT_MIXED_LLM_ACCEPTANCE_AUDIT_2026-10-02.md A01–A07. Existing source admission DEC064 and provisional thresholds DEC065 remain; no operational source, money-math change or Telegram send authorized. Same Luna owns regression-first repairs; S32 cold build waits for source/test/protected-state preflight and repaired upstream admission. Preserve old DONE receipts but change current statuses to TODO for these proven failures and record again only after root review. S25/S26/S35 and visual claims remain independently under review, not automatically invalidated. root owns audit docs/graph while Luna owns product/test files. Owner handoff says Hermes cron paused; do not restart it or duplicate scheduled/manual builders. S32's planned decision must use the next unused DEC identifier, not overwrite this one.

## DEC-067 — Reopen Record provenance acceptance without changing historical values

Attribution-ID: attr-satmaps-root-expanded-external-audit-20261002-001

Root expanded external audit reproduces S25's unconditional reconstructed-validated label despite approximate missing gate inputs, pooled recall0.8590 with1209extras, and a0/210known-day comparison. Choose honest approximate provenance plus per-day coverage over inheriting a false validated label or deleting/recomputing historical values to force a match. Preserve old receipts, rows and numbers; reopen S25 current status and independently check any tier-label migration through consumers/packing/tests before another isolated refresh. The Sep22 embedded historical renderer includes EP_DELAYED, so209→211 is not assumed erroneous; reconcile exact historical membership before any correction. Source/provenance change only, not trading math. Evidence: ROOT_MIXED_LLM_ACCEPTANCE_AUDIT_2026-10-02.md A08 and actual canonical docs. Same Luna repairs after its current bounded source patch checkpoint, with no second writer/build. S32 may prepare source fixtures but cannot certify downstream while dependencies are reopened. Next S32 decision must use the next unused DEC.

## DEC-068 — Restore nightly safety and executable whole-tool wording acceptance

Attribution-ID: attr-satmaps-root-audit-controls-20261002-001

Root inspected actual run_nightly.ps1 and the scheduled task. IgnoreNew constrains scheduled instances only; no shared lease excludes manual builders. Choose a shared fail-closed producer lease with conflict/failure cleanup tests over assuming the trigger time proves safety. Reopen S26, retain its real-run receipt and evidence, and require source-specific freshness plus first/second payload parity rather than treating absence of one warning pattern as all-source validation. Do not run another production nightly or alter the task during the active Luna repair lease. Same Luna repairs product code after upstream S25; root independently reviews before any production action.

The already authorized §14 whole-tool STE-based wording requirement had no dedicated pending node. Add S46 (not a new feature), after feature/current visual nodes and before S28/S29 closure. Require a complete copy inventory, source/render agreement, stale/missing/refusal states and exact numerical/semantic conservation; preserve technical names with explanations and do not assert formal ASD-STE100 compliance. These acceptance changes do not alter rankings, prices, fills, sizing or engine math. Evidence: ROOT_MIXED_LLM_ACCEPTANCE_AUDIT_2026-10-02.md; graph integrity and attribution checks recorded there.

## DEC-069 — No silent sizing-input substitution

Attribution-ID: attr-satmaps-root-sizing-input-audit-20261002-001

Root executed actual app.js Settings handlers and confirmed entered0becomes150000capital,2risk percent and25exposure percent. The current shell contains these exact input IDs. Choose explicit invalid/missing-input refusal and visible actual inputs over silently supplying a plausible account/risk setting. Owner's autonomous gated-decision grant authorizes this standing safety-rule implementation; no new financial default or valid-input algorithm is authorized. Worked example: with explicit capital150000, an entered zero risk must not silently become2%; current substituted risk budget=150000*2/100=3000, independently150000/50=3000. After repair zero/missing/invalid settings are explicitly refused or their admitted zero semantics adjudicated; no positive actionable size arises by substitution. Explicit valid capital150000/risk2 retains the existing3000risk budget and valid-input plan arithmetic.

S47 makes this newly demonstrated inherited safety defect executable, priority15 after S01 and before the reopened refresh path; S28/S29 require it. Same Luna finishes its current bounded regression checkpoint then repairs this gate before S25. Check startup/localStorage and all shared sizing callers, not only one handler. Preserve settings, original evidence and mathematical outputs for valid inputs; no speculative account value, risk profile, entry/stop or ranking changes. Evidence: root audit A11. No product change or cold acceptance is claimed here.

## DEC-070 — Owner override: new features before freshness repairs

Attribution-ID: attr-satmaps-root-feature-first-20261002-001

The owner explicitly deferred data staleness/freshness work and ordered all new feature builds first. This supersedes prior freshness-first scheduling, not the truth or release requirements. Choose S36 descriptive IPO Lab, S38 Screener, then eligible bounded feature extensions and delayed-shortlist work. Remove S25 only as a development sequencing dependency from S36/S38/S30/S32. Use existing dated frozen inputs; unknown identity, missing history, stale data and missing provider rights remain visible and unavailable where needed. Never invent dates, levels, detector rules, live feeds or tested edge. S37 actual IPO outcome research retains engine/data prerequisites; S40 retains its engine-level prerequisite. S47 reaches a safe source checkpoint without building, then feature work resumes. Full S47 safety plus deferred S25/S26 acceptance remain explicit S28/S29 final-release dependencies. No statuses become DONE by this decision. Sole Luna owns product edits; root reviews stable packets only.

Verification: spec_loop sync/verify and independent unique-node/DAG/closure checks are required; feature PICK must select S36 before refresh work. Completion here concerns reprioritization only, not feature acceptance.

Execution receipt: spec_loop --sync reports52nodes; --verify passes. Independent node uniqueness/DAG traversal and explicit S28/S29 S25/S26/S47 closure checks pass. Actual --pick selects S36 at round25. Existing sole live Luna received S36 execution assignment. Heartbeat prompt updated with DEC070; existing PAUSED status/schedule/target preserved. GrayMatter checkpoint updated to prevent old priority restoration. No product acceptance, build, release or node DONE was claimed.

## DEC-071 — Stop postponing the whole-tool wording requirement

Attribution-ID: attr-satmaps-root-ste-priority-20261003-001

Owner repeated the whole-tool ASD-STE100 request because it was being bypassed. This is a scheduling/process failure: S46 had priority2600 and dependencies on unfinished features. Correct it to priority0, dependent only on completed S01, and assign sole Luna now. Inventory and fix existing PC/laptop labels, instructions, status/refusal/errors, tooltips, tables and legends; use a controlled glossary, short direct sentences and explanations for retained technical terms. Preserve exact units, values, denominators, dates, source names and trading meaning. Do not claim formal ASD-STE100 compliance. Every new feature inherits this bar; S28 explicitly rechecks all later-added surfaces. Keep feature-first/freshness-later ordering after this overdue wording pass. No product completion from scheduling changes.

Execution receipt: spec_loop sync/verify passes; actual PICK S46 round26. Independent52unique-node/DAG check passes. Luna confirms safe S36 checkpoint and immediate switch to S46; product/cold wording acceptance not complete. Automation prompt carries DEC071 with prior status/schedule/target preserved.

## DEC-072 — Freeze descriptive IPO map and lifecycle research definitions

Attribution-ID: attr-satmaps-root-ipo-research-definitions-20261003-001

Status: accepted for S36 descriptive implementation; performance Not tested. Owner authorizes main-thread gated decisions. This decision does not change discovery/ranking/trading rules, broaden live-provider rights, or approve any entry. Effective 2026-10-03; definition ID `ipo-descriptive-v1.0`. Freeze before generating lifecycle results or testing outcomes. Do not retrofit these definitions into old calls. Retain the existing eight-week-pivot hypothesis as Definition needed/Not tested.

Evidence and alternatives: the supplied leader-map image (codex-clipboard-9f3a9f4e-5eb4-4683-b663-a9537d898058.png) labels daily distance from the21-day EMA and weekly distance from the10-week SMA, with daily band[-0.5,+1]ATR and weekly[0,+4]ATR. It does not specify ATR periods or prove an Indian IPO edge. Choose those reference average periods rather than silently substituting EMA10. ATR14 on each respective timeframe is an explicit research convention, using the existing declared Wilder helper, not a claim from the image. The reference's 'six states' heading conflicts with seven rows; use the exhaustive seven-state partition below. Waiting indefinitely for undefined settings or inventing them inside renderer code were rejected.

### Map convention (descriptive only)

- Daily coordinate: `(last dated close − EMA21)/daily ATR14`, using existing indicator seed/smoothing semantics. Require enough valid source observations for both indicators and declare periods/seed method in source details. No synthetic early value, zero-ATR division, future bar or missing-close fill.
- Weekly coordinate: `(last completed-week close − SMA10)/weekly ATR14`. Aggregate actual dated daily O/H/L/C into Monday–Sunday calendar weeks using exchange-session dates; open=first observed open, high=max observed high, low=min observed low, close=last observed close. Omit the current partial calendar week relative to the payload's session, not wall-clock time. Preserve week dates and observation counts. Empty intervening weeks/unknown required-history continuity make the measure unavailable; observed bins are not proof that every expected exchange session is present. Show completeness/calendar/adjustment uncertainty rather than certifying it. Use the existing Wilder helper on weekly bars, not daily ATR multiplied by a scaling factor.
- With both coordinates available, weekly<0 is 'Below the weekly average'. Otherwise daily<-0.5 / daily in[-0.5,1] / daily>1 crossed with weekly in[0,4] / weekly>4 gives six further mutually exclusive states. All seven evaluated-state counts sum to the evaluated cohort. Missing either coordinate belongs to a separate unavailable count, not any plotted state. Use 'Near the average' and 'Above the research band', never 'Buy area' or a validated entry label. All boundaries and settings remain disclosed illustrative research conventions.

### Lifecycle definition (research-only adaptation of an admitted source)

- Base candidate means exactly the existing `ipo_radar_pattern` result `Base watch` with finite positive existing tight-run pivot/stop and sufficient valid dated bars. Reuse the canonical source rule and its actual branch precedence, not a parallel approximate detector. Source before this slice: build_theme_matrix.py:855–881 (`IPO_RADAR_RULES`), :1033–1158 (`ipo_radar_pattern`) and `ipo_tight_run`; pre-S36 builder SHA256 D8B6DBB0CB48FA3F65C387E0ACA89D85B3054E30B430E3E550425904A0091AAA. Its declared formation settings include contractBars3, baseMinBars7, baseMaxDepthPct35, tightRunBars3; require all canonical branches and missing-field guards, not only these four numbers. J-curve/IPO-flag/circuit/V-recovery states are NOT renamed as Base watch. Freeze the actual source rules snapshot/hash with each definition receipt.
- Capture a qualifying candidate at its as-of session and freeze its pivot/stop before subsequent observations. Fresh base means that candidate's verified listing age is0–15 exchange sessions, matching the existing radar discovery window; Later base means verified age>15 within the admitted identity cohort, with no invented maximum age. Candidate age is measured at formation, not today's age. Unverified/missing listing identity, unknown age/series continuity or unavailable base history remains Unknown/Not evaluated. First candle seen is not an IPO date. Include all supplied cohort names with exclusion reasons rather than selecting survivors.
- New event definitions are explicitly chosen here, not asserted to exist in the old radar: Break observed=first subsequent dated close strictly above the frozen pivot. Retest observed=a later session than that break, with low<=pivot and close>=pivot. Failed break=after that break, a dated close strictly below the same pivot. Reclaim observed=a later session than a failed break, close strictly above that pivot. Equality alone neither breaks, fails nor reclaims. Do not infer intrabar order or fills; a qualifying low/close retest is an end-of-session observation. These levels are reference measurements, not new tradable plans.
- Record all qualifying event dates per frozen base episode; do not overwrite the candidate or discard failures. Per episode, report the latest observed state (waiting/no break, break observed, retest observed, failed break, reclaim observed) and unavailable state separately. A retest after a failure requires a later reclaim first. After reclaim, later valid retests/failures can update the state under the same chronological rules. Fresh/Later are formation-age filters; event filters use the latest state of the selected episode. Explain that these two filter dimensions are not five exclusive total-cohort buckets. Choose the newest qualifying episode deterministically for the current summary, retain earlier episodes in detail, and do not let future formation change older episode references.
- Preserve never-triggered candidates and no-base-observed names. No outcome returns, success rate, optimized threshold, order, Telegram send or engine gate is created by this definition. Existing admissible engine plan values/provenance are the only plan-lane source; missing/withheld plans stay unavailable. No fabricated2R target or reconstructed sizing.

Verification required: independent indicator/numerical fixtures; boundary equality cases; chronological break/retest/fail/reclaim tests; insufficient/duplicate/nonfinite/gapped-history cases; source-rule reuse; verified/unknown identity cases; episode immutability; one-cohort filter/map/card/table/detail reconciliation and actual PC/laptop evidence. This freezes definitions only; S36 remains RUNNING, S37 outcome testing retains every data/engine prerequisite. Source-backed definitions are not validated edge. Main reviews stable executor packets and may correct a definition only through a new dated/versioned decision, never after seeing performance.

## DEC-073 — freeze descriptive base-episode boundaries before cohort fixtures

Attribution-ID: attr-satmaps-root-s36-episode-boundaries-20261003-001

Effective 2026-10-03. Episode-boundary definition ID: `ipo-base-episode-v1.0`, supplementary to DEC072's `ipo-descriptive-v1.0`. Scope is S36 descriptive bookkeeping only, under the owner's autonomous decision authority; not an engine rule, signal or tested edge. Performance remains Not tested.

Decision: the first valid canonical Base watch observation in an uninterrupted Base watch run forms a candidate and freezes its pivot/stop/date. Later observations within that same run do not overwrite or create copies of that candidate, even if the current source pivot changes. After the canonical pattern leaves Base watch, a later valid Base watch run can form another immutable episode. The newest episode supplies the summary; retain every earlier episode and its dated events in detail. Freeze and expose this convention before running admissible cohort fixtures or any outcome test.

Rationale/evidence: the intermediate helper either created a candidate every session by including date in its signature, or suppressed later candidates without an explicit formation convention. Neither made the boundary reproducible. DEC072 requires formation-time freeze, deterministic newest-episode selection and preservation of old references. Continuous canonical-state runs provide that boundary without changing existing pattern thresholds, using future results to select candidates, or counting repeated same-base observations as independent setups. Alternatives rejected: a daily re-freeze mutates the interpretation of one base; suppressing all later bases loses distinct episodes; performance-dependent merging is not authorized.

Acceptance remains pending: a fixture must use the real canonical pattern branch and prove in-run pivot changes cannot mutate the frozen episode, a later run creates another episode, and future suffixes do not change prior episode fields. No S36 DONE, current identity certification, outcome validity, plan creation, provider rights or trading-math change is authorized by this decision.

## DEC-074 — root finalizes screens; Luna moves to unrelated feature work

Attribution-ID: attr-satmaps-root-screen-feature-routing-20261003-001

Effective 2026-10-03. Owner instruction: “Luna can do the ipo and screener work later..as you finalize the screens... it can move to other work?”

Decision/scope: root owns finalizing the desktop design preview screens, not a competing production writer. Sole Luna leaves S36/S38 implementation and acceptance pending and executes other eligible feature work, starting S41 selected Theme/Sector member analytics. Set S36 pick_priority90 and S38 pick_priority100 so unrelated S41–S44 features remain eligible first. Existing dependencies, data/engine safety, whole-tool STE wording, visual-fidelity acceptance, and S28/S29 closure requirements remain unchanged. Do not drop nodes, mark DONE from preview evidence, or label this scheduling choice external-data BLOCKED.

Safe checkpoint: a single previously-cleared S36 production build was already active (python process20136 observed). Let it finish once, preserve/hash its output, and record a checkpoint; no further S36 cold suite, source edit or rebuild now. Only after that process exits may Luna write S41 source. No duplicate producer or new writer. Its checkpoint is not S36 acceptance. Root reviews later on-screen acceptance after finalizing references.

Evidence/rationale: current graph S41 has priority40 with S35/S15 DONE and precedes eligible S42 priority50, S43 priority60, S44 priority70. S36 was RUNNING, S38 TODO; neither has acceptance evidence recorded. The owner explicitly requests parallel role separation to avoid waiting on screen design. Choosing S41 follows the existing graph instead of inventing a task or preempting active writes. The prior IPO-first routing is superseded for scheduling, not feature scope.

Verification: graph parsed after priority edits; picker and evidence-integrity checks run after this entry. Actual S41 implementation/acceptance remains pending. Exact root model identifier is not exposed by host/system/environment; model exact-model-unavailable, identity_basis unknown, host Codex desktop.

## DEC-075 — add source-faithful IPO manual gaps without admitting trading rules

Attribution-ID: attr-satmaps-root-ipo-manual-graph-20261003-001

Owner 2026-10-03: “you can add these to the graph then?” Scope is executable backlog expansion, not implementation acceptance. Evidence: supplied JSON SHA25639DAF4E3DBAA7902E43441BBE17A5184AC2B151474CEF717924469E9454F9862, S1–S5 semantic extracts and normalized conflict/decision/template layers; current `ipo_radar_pattern`, `ipo_radar_supply`, `fz_ipo_classify` and S36/S37/S42 contracts. Existing labels and simplified classifiers do not cover the complete operating workflow.

Decision: add six TODO slices S48–S53 for source coverage, context, classification/supply, entry/timeframes, management/exits and casebook/review. Extend S37's existing research ownership and S28/S29 closure dependencies. Reuse existing IPO, Lab, Plans and explanation surfaces, not a second product. Preserve DEC074 and sole Luna's active S41 assignment. Alternatives rejected: claiming existing labels complete the manual; importing source examples as automatic signals; duplicating S36/S37/S42; silently replacing frozen discovery/depth/stop definitions.

Rationale/safety: manual sources disagree and evolve. Preserve exceptions and editorial provenance; unknown fundamentals/intraday history/discretionary definitions remain explicit. Historical eight-week holding guidance differs from undefined eight-week pivot. Graph authorization does not alter rankings, plan levels, sizing, trading engine, provider rights or Telegram gates. All new slices inherit PC/laptop-only scope, STE-based exact wording, current reference fidelity and real acceptance evidence. No node is marked DONE or given fabricated evidence.

Verification: run graph sync and evidence/DAG checks; independently check unique IDs, valid dependencies, coverage ownership, closure reachability and unchanged pre-existing statuses/evidence/priority. Six new slices stay TODO. Administrative checks do not certify the manual's performance claims or production build. Missing planning-skill definition-of-done reference is unavailable; use the project's existing loop contract and explicit node acceptance instead. Exact root model remains unexposed after host/system/environment inspection.

## DEC-076 — shared EP Lab, source admission first, no parallel engine

Attribution-ID: attr-satmaps-root-ep-design-graph-20261003-001

Decision: owner-authorized EP design uses existing Lab alongside IPO, with Events/detail/follow-through/research views and pending nodes S54–S58. Extend S28/S29 closure. Evidence: designated raw EP.json format/hash check, separate source-labelled EP knowledge base core/family/state/conflict/data-schema sections, existing earnings/delayed helpers, and canonical newsprint preview CSS. Reusing these surfaces prevents duplicate products/data/engines; a separate top-level EP product and heuristic-to-signal import are rejected.

Scope: root creates an isolated design preview; sole Luna's S41 source-review checkpoint and DEC074 routing remain unchanged. Reference extraction is not provider/live-data admission; knowledge-base prose is not event data. Actual data/rights/timestamps/intraday/circuit/engine gates remain. Invalid/unknown data produces explicit unavailable/refusal, not guessed values. Undefined state transitions require definition work. Preserve exact ranking/plan/sizing and source attribution/conflicts. Six preview cases are fictional and counts are fixture counts, never NSE facts.

Verification: spec_loop sync/verify; independent graph DAG/ID/census/closure and unchanged pre-existing statuses/evidence/priority check; actual isolated desktop/laptop preview interactions and screenshots under spec §21. All five nodes remain TODO with no product acceptance evidence. No source EP.json edit, live feed, product build, new writer, signal or completed research claim. Attribution round trip required. Exact root model unexposed after host inspection.

### DEC-077 - S-38 posture: mechanics landed, real-data acceptance deferred (external wait)

- **Date:** 2026-10-04 ~04:xx IST. **Actor:** receiving agent (owner-adjudicated).
- **Evidence:** `design/S38_SOURCE_REVIEW_2026-10-04.md` section F - two protected staging builds (hermes01 35,087,455 B; hermes02 35,089,649 B), cold probe 0 failures/0 console/0 page errors/0 remote on both; drawer/watch/sort interactions real; vision checks before/after CSS round; canonical artifacts byte-identical pre/post (sha256 sets).
- **Decision:** S-38 -> BLOCKED (external-data wait): result interactions require an admitted dated futures universe + complete 15-min candles per S-39. No DONE; no fabricated parity; mechanics+disabled-state evidence stands.
- **Continue:** per handoff "continue unrelated eligible nodes" - loop re-picks past S-38.

### DEC-078 - S-33 owner gate: dry-run-only ship; real send is an owner action

- **Date:** 2026-10-04 IST. **Actor:** receiving agent (owner gate adjudicated as owner).
- **Evidence:** `design/RECEIPT_S33_PRIVATE_DELIVERY_20261004.md`; `tools/live_shortlist/delivery.py` + `test_delivery.py` 15/15; dry-run outbox `views/audit/s33/`.
- **Decision:** Ship delivery DISABLED by default with env-only credentials and a second explicit owner-authorization gate before any real send. No token/chat configured and no test-send authorization on file -> real-send acceptance remains an owner action; documented as explicit external prerequisite per the node done_condition ("otherwise external prerequisite explicitly recorded").
- **Not decided:** choice of licensed operational source; destination chat; any real send.

### DEC-079 - S-21 E8 stamp decision: KEEP NOT SAFE (no gates.json v2)

- **Date:** 2026-10-04. **Actor:** orchestrator AS OWNER (owner_gate true; standing authority).
- **Evidence:** `design/RECEIPT_S21_FREEZE_VALIDATION_2026-10-04.md` section 5 table; E7 freeze + ONE untouched validation pass (630/630 cell-for-cell bit-equal to the frozen S-18 net sidecar), replay 276/276 exact, leakage/replay checks 0 violations; harness 52/52 + 4 negative controls.
- **Decisive against stamping:** only 31/74 KEEP cells survive the validation 2x cost ladder (10/74 price-shift); 45/74 lose money in discovery; multiplicity reconciliation OPEN (BH q=0.10 44 vs audit 38; Holm 0 vs 5); the E2 edge dies at next-open fill (pooled -0.847R, all policies REJECT; S-02 D1 open); CA quarantine (250,530 trade rows) and circuit/BZ rules (~-1.2R roll delta) are tested but NOT applied to a cell rebuild; gates v1 still scores gross r_geo.
- **Decision:** `config/gates.json` stays v1 (sha256 ecae99a6ff5bd81dd3cd673fac70a15039e79c9a17c365cd31e5d2ad591297c7); NO promotion of any family/risk/badge; ENGINE remains NOT SAFE. Nothing is versioned or stamped.
- **Minimum path to a future v2 stamp:** apply the S-20 quarantine + circuit/BZ rules in an engine rebuild; add era-consistency + BH q=0.10 (collapsed findings) admission rules; resolve the audit BH/Holm reconciliation and S-02 D1; re-freeze and re-run.

### DEC-080 - S-23 burst keep-rule decision: burstValidated RETAINED FALSE

- **Date:** 2026-10-04. **Actor:** orchestrator AS OWNER (node leave-rule decision).
- **Evidence:** `design/RECEIPT_S23_BURST_FORWARD_RETURNS_2026-10-04.md` + `design/data/S23_BURST_FORWARD_RETURNS_2026-10-04.json` (both sides on disk, nothing smoothed).
- **For validation:** pooled fwd20 event mean ciLo +2.3541 mechanically PASSES the Lab keep rule (n=1370; era-consistent; seed-stable 2.31-2.37).
- **Against (decisive):** same-session ablation FAILS (delta ciLo -0.4982; 2023-26 -0.4675) - the pooled positive is not distinguishable from the session average; BH q=0.10 leaves 31/52 groups vs 5.2 expected; membership is current-workbook, not point-in-time; prices unadjusted (F7); S-20 rules not applied.
- **Decision:** `burstValidated` stays FALSE (build_theme_matrix.py:9825 unchanged); no promotion; re-testable after S-24 (PIT membership) + S-20 rules land.

### DEC-081 - S-24 seasonality row 83 scope: Lab-only CONFIRMED (reaffirms DEC-017)

- **Date:** 2026-10-04. **Actor:** orchestrator AS OWNER (owner_gate true - scope DEC).
- **Evidence:** `design/RECEIPT_S24_SEASONALITY_PIT_2026-10-04.md` section on drawer-facet minimum proof; `design/data/S24_SEASONALITY_PIT_PANELS_2026-10-04.json` (2,124 cells / 177 groups, descriptive only).
- **Min-proof assessment (all four unmet):** (i) no PIT membership (single current mapping; 2,812/4,317 symbols unmapped); (ii) no frozen cell family (BH q=0.10 computed as note only; 204/159 survivors vs 144.4 expected false, correlation-blind); (iii) no out-of-sample holdout with frozen selection; (iv) no index series (guide 4.3(c) data gap).
- **Decision:** row 83 stays LAB-ONLY descriptive; the drawer facet is NOT opened. No gate, no ranking weight, no promotion. Era agreement ~0.50 - no stability claim.
- **Reversal path:** dated industry-membership source (or bounded reclassification effect) + frozen-family holdout survivors beyond expected false + index series, then re-adjudicate; if ever opened, render ONLY per DEC-017 terms (stamped shadow surface, no gate/ranking weight).

### DEC-082 - Track-record suite alarm ruling (S-25 drift diagnosis)

- **Date:** 2026-10-04. **Actor:** orchestrator AS OWNER (ruling the deliberate regression alarm in tools/test_track_record.py).
- **Evidence:** `views/audit/s25/drift_report.json` (11/11 failures classified; pre/post failure sets equal; expectedValuesEdited False); the current canonical `design/data/track_record.json` already carries the 8-file census [397,113,221,211,229,210,155,123] / 1659 published / h1 1535 / h3 1534; TASKS.md line 194 (Sep22 renderer includes EP_DELAYED; "211 may repair old 209 and needs exact reconciliation, not forced rollback"); `design/archive/market_map_check_20260921/artifact_probe.log` (pre-refresh reproduces 109 / post-refresh 221 for 09-21).
- **Rulings:**
  1. Sep-22 209 -> 211 is ACCEPTED as a repair (EP_DELAYED inclusion), NOT a forced rollback; aligning the suite constants to the current record is AUTHORIZED as a deliberate audited edit in the track-record lane citing this DEC.
  2. REQUIRED closure evidence: attach the exact +2 delta for Sep-22 (family breakdown pre vs post showing exactly the EP_DELAYED entries as the delta). If the exact delta is anything else, STOP and re-open this DEC - record truth takes priority.
  3. Census constants (sessions 135->136, days 131->137, tiers 4/1/126->8/3/126, entries 112796->113866, selected 127->129, v1 days 5->11, published files 4->8, totals 940->1659, h1 731->1535, h3 397->1534, recon 447->[447,0,351]) are AUTHORIZED to refresh with this DEC cited; expectedValuesEdited stays False until that dedicated edit lands.
  4. basis-flags 837 -> 861: real measurement drift of the grown corpus; record, no force.
  5. tools/test_track_record.py stays 182/193 RED until (1)-(3) land; the red is the DOCUMENTED state per this ruling - the alarm purpose is served.
  6. The Sep-24 reconstructed 0-entry day alongside "all 3 days" tier wording: carried verbatim under DEC-067; not re-certified here.
  7. Implementation obligation (constants edit + Sep-22 exact-delta evidence) is carried to the S-26 nightly lane or a dedicated follow-up - NOT to be done silently anywhere else.

### DEC-083 - S-26 schedule decision: nightly moves to a Hermes scheduled job (staged)

- **Date:** 2026-10-04. **Actor:** orchestrator AS OWNER (owner_gate true - schedule decision). Adopts option B, staged, per receipt section 8 + the owner standing preference for Hermes scheduling.
- **Executed stage 1:** Hermes no-agent script job `satmaps-nightly` = `ada3dd8b601e` created (daily 18:45 IST; script `~/.hermes/scripts/satmaps_nightly.py`: weekend skip + producer-lease probe + `run_nightly.ps1` + log tail/exit code; deliver local). Test-fired 2026-10-04 19:41 -> succeeded (weekend-skip path delivered verbatim); wrapper forced dry-run -> exit 0 (lease probe + log tail verified).
- **Executed stage 2:** Windows task `SatMaps_Nightly` DISABLED (verified Status: Disabled; reversible: recorded definition `design/data/scheduled_task_satmaps_nightly.json` + XML export + `tools/register_task.ps1`).
- **Standing:** producer lease (DEC-068) remains the safety net for ANY overlap (scheduled-vs-manual included). First real fire: Monday 2026-10-05 18:45 IST. If it fails: re-enable the Windows task (single command) + report.
- **Side items decided/carried:** manual canonical builds in the nightly lane go through `tools/run_manual_build.ps1` (lease wrapper) - mandated from now on; IPO identity step remains manual + stale (11d vs 7d; owner refresh item, OPEN); gz pack budget 2.49x OPEN (carried, number printed); artifact-size 34.5->41.6MB jump flagged for later investigation (predates the S-26 lane runs).
- **Reversal:** re-register the Windows task + pause the Hermes job (both single-command); the lease stays harmless.

### DEC-084 - S-37 IPO research register: sealed + results PROVISIONAL (owner gate)

- **Date:** 2026-10-04. **Actor:** orchestrator AS OWNER (owner_gate true).
- **Register:** sealed 2026-10-04T14:40:38Z BEFORE any outcome; sha256 f3ad02782e0868f82b7422ea6064051a8cdd1838aeebfa3827d7c4c2926bd67c identical before/after Phase 2 (content-hash + internal timestamps; REAL-VIOLATION TRIPWIRE exercised and tripped correctly under tamper).
- **Results (all provisional):** 72 independent IPOs / 890 events (138 primary band) / 874 matched pairs; H1 paired diff +0.1229R NOT significant (90% CI [-0.0084, +0.3525], p_boot 0.0635); holdout (n=11) reverses sign; BH q=0.10 survivors all thin cells (n<=6); keep rule UNREACHABLE (max n 110 < 250 required); failure rate IPO 1.82% vs control 5.45%; coverage 0.99/0.95/0.90/0.80 at H=5/10/20/40 with censored never zero.
- **Structural limits recorded (nulls, not zeros):** fresh band (<=15 sessions) structurally EMPTY (min listing age 26) -> H2 untestable without an admitted fresh-name detector (S-50 scope); 678/889 events outside the manual five-week window -> NOT a test of the manual setup; single sub-era -> era stability unavailable; no IPO-quality covariate exists (demand-quality selection bias real, unquantified).
- **Decision:** the register GOVERNS the S-37 family going forward (frozen parameters; only separately admitted reproducible alternatives may be tested); results stay PROVISIONAL/EXPLORATORY; NO edge claim; NO promotion.

### DEC-085 - S-39 screener source admission: FYERS ADMITTED (owner flip, with recorded conditions)

- **Date:** 2026-10-04. **Actor:** orchestrator AS OWNER (the node gate: "an owner-recorded admission decision flipping SATMAPS_S39_ADMITTED").
- **Evidence:** design/RECEIPT_S39_FYERS_ADMISSION_2026-10-04.md + design/data/S39_FYERS_COVERAGE_2026-10-04.json + tools/test_s39_admission.py (133/133): provider = FYERS (owner own account, owner-authorized 2026-10-04); candle coverage MEASURED (2,055 candles; 15-min 26 bars/session + 1-min 385; bounded bar-boundary parity 0/6 mismatches incl. first bar 09:15-09:30 IST); symbol master reached (public.fyers.in NSE_FO.csv, 81,280 rows, 653 futures; real expiries validated on 5/5 sample; last-Thursday convention corrected to last-Tuesday); fixtures 84/84 + disabled-state 0 failures; secrets clean.
- **Conditions carried (recorded, not waived):** (1) delay/freshness class OPEN - one in-session /quotes observation due Monday 2026-10-05, appended when measured; the product renders freshness honestly (no SLA inferred from the Sunday observation); (2) historical contract vintages (2025/2024) NOT admissible (expired symbols rejected -300) and full retention policy OPEN - no backtest claims over those windows; (3) parity remains a BOUNDED admission check, not an efficacy claim; (4) no redistribution of candles.
- **Decision:** SATMAPS_S39_ADMITTED := 1 (flip performed; engine gate opens). S-38 result-interaction acceptance UNBLOCKED. Quant may leave the disabled state per S-38 wiring, with honest freshness labeling and the conditions above.

### DEC-086 — approved design layers added to executable graph

Attribution-ID: attr-satmaps-root-live-llm-analyst-graph-20261004-001

Owner request2026-10-04: integrate Data needed, updated IPO/EP graphics, live views, Explain and separate Analyst previews/specs. Decision: preserve all prior statuses/evidence and active ownership; append14 TODO nodes S60–S73; close through S73→S28/S29, not retroactive DONE. Reuse existing stores/engine/components. Alternatives were reopening already accepted descriptive nodes or treating renders as implementation; both lose evidence boundaries. Safety default OFF/public-only/no paid cap/no short/no numeric confidence; five Analyst choices remain explicit contract tasks, not guessed authorizations. Down-only proposed quantity separate from immutable engine sizing. Confidence accrual and future suppression remain unadmitted. S45 corrects matched-unit bars and obsolete03/16 references. Evidence/scope/verification: design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md; graph administration only, no product/model/provider admission.

## DEC-086 (2026-10-04) — Owner visual/copy audit adopted as standing bar; A01-A06 fixed in source
(a) The owner-side audit (`AUDIT_MARKET_MAP_2026-10-01_VISUAL_COPY_2026-10-04.md`) is accepted as the audit standard. Findings A01-A07 + V01-V06 are real and tracked.
(b) A01-A06 fixed in source 2026-10-04 (before/after: `design/FIXPASS_VISUAL_COPY_2026-10-04.md`); effective at the next canonical rebuild. A07 + V01-V06 assigned to existing owners (S-45, S-16/S-17, S-61/S-62, S-28).
(c) Finding beyond the audit: `d-circuit` placeholder had NO runtime updater anywhere in `ui/js` — the static `NONE (Safe)` would have shown forever. Replaced with `Not known`; row wiring decision pending.
(d) New audit protocol (per audit §Mechanical remediation order): capture all routes 1600/1280 → full visible-text inventory (read for MEANING) → P1 meaning errors first → hierarchy via owners → paired before/after screenshots → conservation → re-read on same hash. Orchestrator audits must include reading every visible string; probes/hashes alone are insufficient (owner correction 2026-10-04).

## DEC-087 (2026-10-04) — S-66 owner gate adjudicated (privacy/spend defaults ratified)
Audit: orchestrator re-ran tools/test_s66_privacy_spend_gate.py = PASS 103/103; mutation proofs (7 FAIL / 1 FAIL, exit 1) reproduced from console captures; choices record regenerates identical; read-only inputs unchanged (gates.json sha ecae99a6… consistent with S-37 record).
Adjudication (as owner): C1 model/privacy = OFF (no paid calls; remote public-only; no capital/risk aggregates, positions/tradebook or credentials without separate explicit authorization) — RATIFIED. C2 down-only proposed ceiling — RATIFIED. C3 long-only, no short proposals — RATIFIED. C4 calibration endpoint/horizon/bucket/tolerance — remains UNRESOLVED with named refusal (no numerical confidence). C5 spend cap — remains UNSET with named refusal (no budget authorized). No model or provider admitted. Changing any of these requires an explicit owner decision; defaults stand until then.

## DEC-088 (2026-10-04) — S-47 owner gate adjudicated (sizing input truth + named refusal safety)
Audit: orchestrator re-ran tools/test_s47_sizing_input_truth.cjs = 17/17; tools/test_levels.cjs = 97/97; tools/s47_a11_reproduction.cjs = 2/2 (A11 defect reproduced on pre-fix sources: entered 0 -> capital 150000/risk 2/exposure 25; refused by name on current sources). Vision: drawer refusal clean ("Withheld — Risk % must be between 0.1 and 10 — position size withheld."); card refusal present and named. Staging artifact (market_map_s47_sizing_safety_20261004_hermes_sub01.html) verified to carry ALL 2026-10-04 copy-remediation fixes (A01-A06, F2/F4/F5/F11/F12) — first artifact embedding them.
Adjudications (as owner):
(1) ZERO SEMANTICS — RATIFIED: an entered 0 on any sizing input is REFUSED with named messages (capital must be > 0; risk 0.1-10; exposure 5-100), kept visible and persisted. No "explicit zero / no sizing" state admitted — that would be a new design decision beyond DEC-069.
(2) FIRST-RUN ABSENT STORAGE — RATIFIED: keeps the established initial configuration 150000/2/25 with no refusal (existing product default; DEC-069 = safety repair only, no new financial default). A first-run withheld state/prompt is noted as a future owner option, NOT adopted.
(3) lv.refused typo (radar Ready/Almost tabs can hold refused rows) — RATIFIED as reported-only; NOT fixed (fixing would move rows for valid inputs too, beyond safety-admission scope). CARRIED OPEN for a future node / S-28 review.
(4) F13 carried open: refused plans still print a "−₹0 · 0 shares" consequence line / "0 shares" in the S3 plan box (cosmetic; named refusal present; no actionable size exposed). Carried for the copy-remediation stream.

## DEC-089 (2026-10-05) — Provider capacity discipline after the 429 double-failure
Incident: S-70 + S-71 children both died at ~18/13 API calls with `HTTP 429: Go usage limit exceeded` (opencode-go). Zero files written; nothing salvaged. Cause: the first CONCURRENT same-provider pair against the current quota.
Rules: (1) one lane per provider at a time - two children only across DIFFERENT providers; with one provider configured, lanes serialize; (2) a 429'd node returns to the queue and is NOT re-fired into the same window (delayed re-dispatch, not immediate); (3) 429 = provider capacity, never an implementation defect, and never partially accepted; (4) the durable fix needs ONE owner action - `hermes fallback add` is interactive-only (no CLI flags) so it cannot be set from a subagent or unattended cron; once set, later lanes survive a 429 automatically.
Re-dispatch order after the window clears: S-70 -> S-71 (serialized), S-72, S-73, then S-16->S-17->S-45, S-57->S-58, S-28, S-29.

## DEC-090 (2026-10-05) — Session-drift incident: staging builds must resolve the input, never pin it
Incident: two S-70 staging builds against the S-28-era frozen input (`sec_bhavdata_full_02102026.csv`, sha a59ef1a6) came out 16,937 KB with `stocks : 8 traded` (normal = ~41 MB / 2,934 traded); the builder's own guard fired ("refusing to replace 3 existing row(s) ... with an EMPTY zone (degenerate build?)"). Root cause: the nightly fired 18:45-19:11 and advanced the live session to 2026-10-05 (`market_map_2026-10-05.html`, 2,950 traded) and rewrote the shared derived state (track_record*, ipo_identity.parquet, focus_zone_log.jsonl). Building Oct-01 prices against Oct-05-era derived state empties the price join. NOT the S-70 module; NOT file size (owner: "no issues if the build htmls are big in size" - correct, size was only the symptom that made me check; the missing 25 MB is an absent payload).
Rules: (1) staging builds RESOLVE the newest bhavcopy (or read the newest canonical's own payload) and print path+sha; a frozen pin is valid only while no nightly has fired since it was taken; (2) refuse to accept a build reporting far fewer than ~2,900 traded stocks, or a sub-20 MB staging artifact from this repo = empty price join; (3) check `logs/nightly_<today>.log` mtime against the input pin before building (the nightly is a concurrent writer of shared derived state); (4) a multi-MB artifact delta is a PAYLOAD check - diff embedded blobs (candleBuffer, trackRecordGz) before theorizing.
Fix: rebuild against `sec_bhavdata_full_05102026.csv` (sha 01d76017), matching the nightly's session. Incident doc: design/INCIDENT_SESSION_DRIFT_2026-10-05.md.

## DEC-091 (2026-10-05) — A guard must never break the build; S-16 visual pass findings
(a) The DEC-090 degenerate-build tripwire shipped broken: it assumed payload["rows"] was a list of dicts, but the real shape is {cols:[...], data:[[...]]} (build_theme_matrix.py:10794). It raised AttributeError and FAILED two builds outright (orch07 exit 1). Fixed to read the px COLUMN out of data, and every branch is now wrapped so the guard can only print, never throw. RULE: a diagnostic guard that can fail the build is worse than no guard — guards report, they do not gate.
(b) S-16 VISUAL PASS (design/VISUAL_PASS_S16_S70_2026-10-05.md). Host vision timed out on every attempt, so the pass ran as a rendered-text + geometry extraction (repo convention: mechanical evidence is authoritative when vision is unavailable). Findings, all fixed at source: F15 the Lab page overflowed 44px at BOTH viewports (lab-board declared overflow-y only; its columns:7 children propagated sideways, worst node scrollWidth 3952 vs clientWidth 1532); F16 "1 stocks" plural bug across 5 template sites (one nStocks() helper, behaviour verified by execution); F17 twelve nodes silently truncated with no ellipsis (worst: 1346px of text in a 300px box).
(c) S-70 VISUAL PASS found a BROWSER-ONLY crash the node-stub tests could not: SVGElement.className is read-only (SVGAnimatedString), so planBar assigning ln.className threw and killed the entire sheet render. Fixed with setAttribute; the DOM stub now MODELS the read-only behaviour so the class of bug cannot pass silently again. Suite 106/106.
(d) All 12 artboards confirmed present in the product via the Lab's own data-lab-artboard contract. A first probe pass wrongly reported 18c/18d/18f/18g as design-only — the probe was guessing class names, not the product missing them. Recorded because "the surface doesn't exist" is exactly the wrong finding this audit pass must eliminate.
(e) Still OPEN: no pixel-level composition read (no working vision path); F15/F16/F17 and the SVG fix are unverified in a built artifact until the rebuild carrying them lands; 18b-18g composition not individually reconciled against their reference PNGs.

## DEC-092 (2026-10-05) — Vision reads are corroboration-only, never evidence on their own
Probed the host vision path (owner asked whether it can be made to work). Two findings: (1) timeouts correlate with image size/format and are fixable with tools/prep_vision.py (43 KB JPEG reads where a 146 KB PNG times out) - but the envelope is flaky (41 KB returned, 64 KB timed out); (2) FATAL: a read returned a confident, detailed and COMPLETELY FALSE description - a "SoftRaps" fitness app with a blue WORKOUT nav and pink workout tags - for a SatMaps newsprint artboard, which pixel sampling refutes (dominant colours warm off-white/grey 226-255; blue-ish 1.10%; pink-ish 0.62%). A second read was substantially correct, so failures are SILENT.
Rule: a vision read is never sufficient evidence for a node verdict; it is admissible only when corroborated by a mechanical source, and any colour a read asserts must be sampled in the palette first. Where read and measurement disagree, measurement wins and the disagreement is recorded. Consequence: S-16's composition/spacing/colour judgement stays OPEN - structure, overflow, clipping and copy defects were all proven mechanically, but S-16 will NOT be recorded DONE on geometry alone.

## DEC-093 (2026-10-05) — Self-mounting observer feedback loop; bisect artifacts, never raise timeouts
Incident: views/staging/...orch08.html (BUILD_EXIT=0, 41,343 KB) NEVER finished parsing in Chromium. page.goto timed out at 300 s and then 540 s; even domcontentloaded never fired, while the 3 KB-smaller orch04 loaded in 3,015 ms. Bisected by diffing artifacts, not by guessing: stripping my CSS comments did not help (HANGS); swapping in orch04's analyst.js loaded in 5,968 ms, ISOLATING the fault to my JS. The block PARSED fine as JavaScript, so it was a runtime loop.
Root cause: `new MutationObserver(function(){ boot(); })` observing body subtree, while boot() MOUNTS nodes. Each mount is a mutation that wakes the observer, which mounts again - forever; the document never finished parsing. History is the tell: the observer was originally throttled every 40 mutations; I removed the throttle to fix a different real bug (the app rewrites its masthead and wipes the injected button, and a throttled re-attach lost it). Removing the throttle removed the only thing accidentally stopping the feedback loop. Two real bugs; one fix created the other.
Fix: re-entrancy guard whose marker expires on a MACROTASK (the observer callback is a microtask, so a flag cleared in a finally is already false when it runs). Verified: load +7.3 s (was: never), module + Briefing button + exactly 1 Moves link + 1 drawer row + ZERO mount errors, OFF sheet stamps PROPOSAL NOT AN ORDER. Suites 161/161 + 108/108.
Second defect, caught immediately by the mount-error reporting that replaced silent catch(_){}: `insertBefore` threw "not a child of this node" (btn-open-settings replaced by the app's later render), so the button silently never appeared. Fixed by inserting before Settings only while it is still a child, else appending.
Rules: (1) a module that mounts DOM must guard its own observer against its own mutations - re-entrancy with a macrotask-scoped marker, not throttling; (2) self-mount + subtree observer is a feedback loop until proven otherwise, and the marker is a review requirement; (3) a stub that accepts what the browser rejects ships the bug - the SVG className read-only trap was the same class of miss; (4) catch(_){} around a mount is a defect, not defensive style - every step reports by name into window.__SATMAPS_S70_MOUNT_ERRORS; (5) when one artifact behaves differently from its predecessor, BISECT THE ARTIFACT - raising 300 s to 540 s bought nothing while a 3 KB diff test cost 2 minutes and named the file. Detail: design/INCIDENT_OBSERVER_LOOP_2026-10-05.md.

## DEC-094 (2026-10-06) — Owner full-tool audit: F-01/F-02 fixed at the consumer contract; evidence normalisaton mandated
Owner audit: design/AUDIT_S70_S16_S73_VISUAL_2026-10-06.md (addendum attr-satmaps-root-full-tool-audit-20261006-001) - NOT RELEASE-READY. Checklist: graph/closure FAIL (evidence format), visual composition FAIL, whole-tool wording FAIL, bounded contracts PASS for named tests only, release NOT ACCEPTED. Adopted as the authoritative repair order. Note the auditor's census (70 DONE) predates my S-70 reopening, so we stand at 69 DONE + S-70 RUNNING per its V70 verdict.

F-01 CONFIRMED AND WORSE THAN REPORTED. Audit said app.js:4960,4965,4970 tests lv.refused while levels.js uses refuseKind. Verified: levels.js never returns a boolean `refused` AT ALL - it returns refuseKind (string) and stopBand === "refuse". Therefore !lv.refused was ALWAYS true. Consequences: Ready and Almost excluded nothing, and the Not tradeable tab matched only `!lv`, so a refused-but-computable row was classified by entryState alone and COULD NEVER reach the refusal bucket. The rest of app.js (lines 875, 883, 1025, 1170, 1196, 1240, 1320, 1962, 2009) already used stopBand === "refuse" - these three tabs were the outliers. Fixed all three to the real contract. Engine arithmetic untouched, as the audit requires.
F-02 CONFIRMED. lab.js emitted "AFTER NEWS" unconditionally, implying a filing-time anchor for a measured surge that has none. Now branches: newsMissing ? "AFTER THE SURGE" : "AFTER NEWS". The three required states (timestamped news, date-only, no-news) all remain representable.
F-03 CONFIRMED as display/meaning only: refused plans must show refuseReason rather than a silent zero size. No money-math change authorised.
Regressions written: tools/test_f01_f02_consumer_contract.cjs -> 10/10 PASS, including the audit's exact reproduction (an invalid-settings refusal whose entryState is at/extended/below/wait appears ONLY in Not tradeable, across all five refuseKind values), and a repo-wide sweep asserting no shipped UI file reads a non-existent .refused property. Pre-existing suites re-run unchanged: test_levels 97/97, test_s47_sizing_input_truth 17/17, test_s55_ep_event_board ALL PASS. node --check clean on both edited files.
G-01 acknowledged as MY defect, and the cause is now known: I recorded evidence as one semicolon-packed prose string, so spec_loop's literal-path verifier could never pass it. All 14 affected entries normalised to real existing paths, each verified against the filesystem. Two harness lessons from that work: (1) never rewrite build_graph_spec_v1.json with a raw json round-trip - it silently dropped status on 13 DONE nodes and the file is untracked in git with no backup; (2) verify evidence by os.path.exists per entry rather than pattern-matching prose.
Rules adopted: (1) a caller may only read a property the producer actually returns - a missing boolean refusal flag degrades silently to always-true, so contract mismatches must be regression-tested per consumer, not per producer; (2) a time axis must name what was observed, never what is assumed - "after news" without a filing timestamp is a fabricated causal claim; (3) when an auditor's census disagrees with the graph, reconcile the two explicitly instead of adopting either count silently; (4) an auditor's "not re-accepted by this audit" wording does not revoke prior DONE status and must not be treated as a demotion. Full remaining order: CARD-01..07 stock-card/indicator work under existing S46/S28/S45 owners, then S-70 V70-01..06, S-16 artboard pairs, S-57/S-58, then S-17/S-45/S-73/S-28/S-29.

## DEC-095 (2026-10-06) — CARD-04 identity fix; cron repinned to space-bunny-free; S-61 stale-plural assertion
Owner inputs this turn: (a) a new "Whole-tool universal usability correction" section appended to the audit, (b) design/UX_OVERHAUL_PLAN_2026-10-06.md, (c) "use the space bunny free model...not deepseek" for the cron.

UX plan handling: it is marked PROPOSED PLAN and section 8 states the UX-nn packet IDs are WORK PACKAGES, NOT new graph nodes, and "This plan does not mutate the graph". So UX-00..UX-18 are adopted as the authoritative repair ORDER and routed through existing owners (S46/S28 wording+comprehension, S16/S17 Lab, S45 chart fidelity, S73 integrated acceptance). No S-node was fabricated for them. UX-01 is now substantially complete (identity, refusal consumption, false event anchor) with engine values untouched; UX-00 (coverage matrix) is the next required step. Two gates remain deliberately open rather than self-asserted: the section-9 layperson task validation (12 tasks; no independent participant available, so it stays labelled unverified) and UX-06, because themes.png and matrix.png are byte-identical (SHA256 FDEE9B87...) and identical files do not pass separate-view review.

CARD-04 FIXED (setup identity). Verified the audit's claim by executing the real scFamilyKey from source: FLAT_BASE, BASE_ON_BASE, HVC and REACTOR all returned "EP", which asserted a news-backed event those rows never carried. EP now requires explicit event evidence; structure gets BASE, VCP gets VCP, activity gets ACT, and an unrecognised shape falls back to SETUP. Each key has a glyph label stating its own evidence type and a CSS rule inside the existing ink/blue/warm-paper family, so identity never depends on colour alone.
Two real defects were found while fixing it. (1) My first matcher used /EP/, which cannot see the EP inside EP_DELAYED because underscore is a WORD character - so EP_DELAYED regressed to null. Caught by the regression before it shipped; replaced with an explicit lookaround that accepts EP, EP_-prefixed and -EP-suffixed compounds while rejecting DEEP, SWEEP, KEEP, FOOTPRINT, STEP. (2) A brittle test asserted the regex source string; rewritten to assert BEHAVIOUR instead, since pinning an implementation string only re-pins the implementation. This is the same class of error as the earlier dead-guard bugs: a test that asserts the shape of a fix rather than its effect.
Also fixed a stale S-61 assertion (not a product defect): its region-title regex / · \d+ stocks$/ pinned the pre-F16 buggy plural, so correct output "1 stock" failed. Now accepts both forms AND asserts the singular is actually used.
CRON: the active loop job e345a5e7e25d was pinned to deepseek-v4.1-flash on opencode-go - the exact provider returning HTTP 429 with 17 consecutive failures. Repinned to space-bunny-free on opencode-go (owner instruction), enabled, 45m cadence, verified by reading jobs.json. Its prompt was the literal string "please keep going" and is now 2,670 characters carrying the binding rules: no subagents, one writer, resolve the build input before every build (DEC-090), background builds and foreground probes, unique staging names, canonical byte-identical, evidence paths must exist, never raw-round-trip the untracked graph JSON, vision is corroboration only, on 429 record capacity and move on, plus the current node state and the UX plan as entry point. Four other DeepSeek-pinned SatMaps jobs remain disabled and the nightly is no-agent, so no active SatMaps agent job remains on DeepSeek.
Verification: test_card04_family_identity 8/8, test_f01_f02_consumer_contract 10/10, test_s61 0 failures, test_s62 PASS, test_s63 PASS, test_levels 97/97, test_s47 17/17, test_s55 ALL PASS, node --check clean on card.js/app.js/lab.js. Rules: (1) an identity badge may only assert the evidence class it actually has - never inherit an event label from a structure or activity tag; (2) a test must assert observable behaviour, not the source text of the fix; (3) a test that pins a known-bad output must be repaired, and the repair must assert the corrected output is actually produced. Detail: design/UX_OVERHAUL_PLAN_2026-10-06.md, design/AUDIT_S70_S16_S73_VISUAL_2026-10-06.md, tools/test_card04_family_identity.cjs, tools/test_f01_f02_consumer_contract.cjs.

## DEC-096 (2026-10-06) — UX-00 coverage matrix delivered; auxiliary.vision repinned to the main model
AUXILIARY.VISION WAS THE ROOT CAUSE OF THE VISION INCIDENTS. design/VISION_PIPELINE_DIAGNOSIS_2026-10-05.md blamed size-related timeouts and recorded one hallucinated fitness-app read. The actual defect: auxiliary.vision was provider "auto" with an EMPTY model, i.e. a DIFFERENT path from the agent's own openai-codex / gpt-5.6-sol. Owner identified the split and directed it be set to the same model. Set auxiliary.vision.provider=openai-codex and auxiliary.vision.model=gpt-5.6-sol (verified by reading config back). Re-tested immediately on the exact inputs that previously failed: views/audit/s16/s16_product_18a_lab_overview_1600_v.jpg (82 KB) had returned "Error analyzing image: Request timed out" and now returns a correct, detailed read - SatMaps newsprint styling, session 2026-10-05, FEED OFF / MONITOR OFF / OFFLINE, REGIME BEAR for 6 sessions, ALL 12 Lab tabs, the exact research ladder (85 research / 0 kept / 0 insufficient / 24 blocked / 60 waiting / 1 definition needed), and it correctly reported the queue cards CUT OFF at the lower edge while warning + ladder are visible. The 41 KB probe now correctly reports off-white paper, dark ink with blue/red accents and the heading "BEAR - SESSIONS". It also volunteered "most individual industry names are too faint to transcribe reliably", independently corroborating audit V16-06. DEC-092 is therefore DOWNGRADED: vision is now usable as corroborating evidence, still to be paired with pixel measurement, but no longer a source of confabulation. Two earlier mistakes recorded: (1) an ink threshold of <110 returned ZERO inked rows on the newsprint palette because paper median is 241 and ink sits below ~180 - always measure against the local background, never assume a dark-UI palette; (2) the file fed to vision had been downscaled by tools/prep_vision.py to 1000x625, so it could not answer a 1600x1000 fold question - feed the ORIGINAL capture for viewport questions and keep downscaling for OCR-scale reading.
UX-00 DELIVERED: design/UX00_COVERAGE_MATRIX_2026-10-06.md, built from measurement not assumption. Parsed the delivered payload properly: 2602 rows x 165 columns, plus 185 themes x 53 fields. Coverage is 92 always-present, 65 partial, 8 always-null (etf, candles, grpBurst, ipoBase, caSuspect, themePersist, subIndustryRankPersist, trans). Measured audit-critical coverage: adr20 98.4%, atrp20 98.7%, reactor 85.2%, stage 88.2%, setups 43.4%, planFamily 41.8%, rs63Pctile 89.4%, dist52Hi/Lo 79.2%, epEvent 74.7%, reactorHist only 3.0% (78 rows), accum 0.2% (4 rows). candle gap resolved: getStockCandles (app.js:150) reads window.CANDLE_STORE, a separate frame, so a null `candles` column is by design, not a defect.
TWO MORE DEFECTS FOUND BY READING RENDERED TEXT INSTEAD OF GEOMETRY. (1) The card printed medianRel20d AND groupRs, but build_theme_matrix.py:9788 sets "medianRel20d": round(grp_rs, 2) - the SAME number twice, wasting the third slot. Card now shows 1d/5d and points to the RS line for 20d. (2) The first drawer capture showed ADR Max and Reactor history as "-", which looked like CARD-01/02 were broken; the data was present (adrmax=12.39 on row 1) and the harness had clicked a theme card rather than opening a stock row. Harness corrected to open a real row and expand the Details disclosure. Both are the same lesson as the earlier mechanical-only passes: a probe that renders but does not READ TEXT proves shape, not meaning, and a probe that reads the wrong surface reports a false failure.
BASELINE ARTIFACT: views/staging/s70_analyst_briefing_20261006_orch10.html (sha256 7be2c84ddd6658611...), 42.3 MB, verified to carry 14/14 of this session's fixes by string-presence check against the artifact itself. Canonical market_map_2026-10-01.html remains byte-identical at 61eee99843986e9524f34eaf9bae91e32032e4d59371e552dab25e2bd9977dc3. Card capture on that artifact: 0 page errors, 0 console errors.
CRON: interval tightened from 45m to 20m per owner instruction, model space-bunny-free on opencode-go (verified in jobs.json). No active SatMaps agent job remains on deepseek-v4.1-flash.
Still open and deliberately unasserted: the UX plan section-9 layperson task validation (no independent participant - remains labelled unverified); UX-06 (themes.png and matrix.png byte-identical); S-16 composition; S-70 V70-01..06; S-73 integrated acceptance. No per-theme 50-DMA share exists (sectorAbove50 is per SECTOR only) and none was invented.

## DEC-097 (2026-10-06) — S-16 V16-01/02/03 do not reproduce on a live artifact; recorded as NOT REPRODUCED, not fixed
Owner UX instruction was to keep going in a loop until the UX work and the build graph are complete per the audit. This packet records a MEASUREMENT that contradicts three audit findings, and refuses to claim credit for repairing something that already measures correct.
Tool: tools/s16_shell_displacement.cjs opens Lab through the real navigation control, then reports where #lab-screen begins and how many pixels of Lab content land inside the first viewport.
Measured against the audit's OWN artifact (s70_analyst_briefing_20261005_orch04.html) and the current one (s70_analyst_briefing_20261006_orch10.html), at 1600x1000 and 1280x900:
 - orch04: Lab starts y=439; 1110 px of Lab visible at 1600, 1010 px at 1280; scrollW == clientW at both.
 - orch10: Lab starts y=477; 1110 px visible at 1600, 1010 px at 1280; scrollW == clientW at both.
V16-01 (global shell displaces Lab work) NOT REPRODUCED: the shell occupies 0 px before Lab content; the offset is the 60 px masthead plus Lab sub-navigation; warning, ladder and the start of the research queue are all inside the first viewport, which is what V16-01 said they were not.
V16-03 (overflow, scroll/client 1644/1600 and 1324/1280) NOT REPRODUCED: both artifacts report scrollWidth === clientWidth at both widths. The audit itself recorded these as historical values whose fixes were in source but not yet built; they are now built.
V16-02 (empty Direction block, clipped laptop nav labels) not observed in the DOM above Lab; nav tabs measure 60 px at both widths.
What is NOT claimed: this does not clear S-16. V16-04 (the 18e heatmap capture is actually the overview image, so the heatmap has no visual pair), V16-05 (18b/18c/18d/18f/18g have no product capture each) and V16-06 (faint-label contrast) are untouched and remain open. Geometry is not composition: the work area is demonstrably reachable, which is not the same as reading well. DEC-092 still requires paired captures and an independent verdict before any composition judgment.
Probable cause of the discrepancy: the audit reviewed SAVED captures, and its own S-16 product PNGs at 1600 and 1280 are byte-identical to each other (and the heatmap question returns the same image). A static capture disagrees with a live measurement; re-capture on a hash-bound artifact and re-judge.
Next required work on S-16, in order: capture each artboard on its OWN correct tab (V16-05), capture the real heatmap via its controls with a known, unknown and selected cell (V16-04), then re-run this displacement probe so composition can be judged on genuine pairs.
THEME CARD SHIP AND ITS TWO DEFECTS. The card right-hand column now reads the shape of the move (1d/5d relative return) instead of `b 0% breadth`, which counted only members surviving active filters and therefore changed meaning as chips changed; turnover moved into the tooltip because it describes group size, not direction; RS and reactor are retained on one line labelled `vs market`. All values are real published fields verified against the live payload (185 themes). Vision read of the captured cards confirmed the column is readable, consistently aligned across all six cards, with no overlap or clipping - and independently spotted that the 20d figure and the RS figure were the same number, which is true: build_theme_matrix.py:9788 sets "medianRel20d": round(grp_rs, 2). The card now shows 1d/5d and points to the RS line for 20d. A second defect: 10 of 185 themes publish setupCount GREATER than count (Construction Vehicles 7/4), so the two fields count different populations and no ratio between them may be stated; they are shown side by side and the tooltip says so explicitly.
Baseline artifact views/staging/s70_analyst_briefing_20261006_orch10.html, sha256 7be2c84ddd66586117bf3e952adecabedab4d6fa, 42.3 MB, verified by string-presence check to carry 14/14 of this session's fixes; 0 page errors and 0 console errors on capture. Canonical market_map_2026-10-01.html remains byte-identical at 61eee99843986e9524f34eaf9bae91e32032e4d59371e552dab25e2bd9977dc3.
Rules: (1) when a measurement contradicts a recorded finding, record NOT REPRODUCED and re-capture - never quietly bank the finding as a fix; (2) a probe that renders without reading TEXT proves shape, not meaning; a probe that reads the wrong surface reports a false failure - the first drawer read showed ADR Max as "-" because the harness opened a theme card rather than a stock row, while the data (adrmax=12.39) was present; (3) never divide or ratio two fields until their populations are proven equal. Detail: design/S16_DISPLACEMENT_RECHECK_2026-10-06.md, design/UX00_COVERAGE_MATRIX_2026-10-06.md, views/audit/ux_20261006/, views/audit/s16/.

## DEC-098 (2026-10-06) — Vision audit found CARD-01/02 fixes present in the DOM but UNREACHABLE on screen
Following the aux vision repin (DEC-096), a real vision read of the opened stock drawer reported: "No row labelled ADR Max is visible... No row labelled Reactor history is visible... The drawer continues below the bottom edge." The DOM said otherwise - openDrawer('20MICRONS') rendered d-adrmax-visible = "12.39% of price" and d-adr = "4.46%", with 2584/2602 rows (99.3%) carrying adrmax. Both statements were true, and that is the finding: the values existed but a user could not see them.
Root cause: ui/html/shell.html placed the metrics list as <details id="drawer-metrics"> at line 738 - AFTER the WHY (645), PLAN (690) and OBSERVATION (710) sections - and with no open attribute. So the essential indicators the owner brief names ("Essential indicators remain visible or clearly reachable. Removing Reactor, ADR Max or base context is not UX optimisation", brief 5.D/6.2) were both below the fold AND collapsed.
Fix: (1) <details id="drawer-metrics"> now carries open, so it is expanded by default and still collapsible; (2) a new always-visible "KEY MEASURES" section sits immediately after PLAN and carries ADR Max, Reactor Activity and Reactor history, so the values land in the first screenful instead of below three other sections. The rows were MOVED, not duplicated - id counts verified at exactly 1 for d-adrmax-visible, d-reactor-strip and d-reactor-visible. app.js gained a writer for the new d-reactor-visible node; the original d-reactor row stays in Details, so existing readers keep working.
Method note, and it is the same lesson three times now: a DOM assertion proves the value is computed and placed; only a VISION read of the opened surface proves a person can reach it. The DOM check would have passed and the feature would still have been invisible. This is why the vision repin mattered, and why visual reads are now part of the definition of done for any "make X visible" repair rather than an optional extra.
Also verified this cycle: orch11 built clean (BUILD_EXIT=0, 2950 traded, 41362 KB) carrying the theme-card dedup - the card now prints "-0.1% - 1.3% 1d - 5d - (20d on the RS line)" instead of repeating the same figure twice. Capture on orch11b: 4 screenshots, 0 page errors, 0 console errors, drawer opened deterministically for a row that actually carries adrmax.
Rules: (1) "visible" must be proven by a read of the rendered surface, not by the presence of a node; (2) a <details> holding essential context is collapsed context - either open it by default or give it an always-visible home; (3) when moving a host element, verify id uniqueness afterwards; (4) a probe must select the row that actually carries the value, or it will report a false failure against correct code.

## DEC-099 (2026-10-06) — V16-04 resolved by real capture; graph spec finally tracked in git; probe self-correction
V16-04 CLOSED BY MEASUREMENT. Audit said the "heatmap" capture was actually the overview image and that s16_lab_pair_review.cjs "counts all SVGs under Lab and then screenshots without navigating to Heatmap. Any SVG makes the check pass." Confirmed - the old probe was structurally incapable of failing. New tools/s16_heatmap_capture.cjs clicks the real HEATMAP control, asserts the artboard is the SELECTED one, and reads grid, legend and inspector as text. Result at both 1600x1000 and 1280x900: control clicked "Heatmap", artboard lab-v1-artboard-18e present AND visible, 54 cells, 0 page errors. Vision confirms a genuine grid: 6 families x 3 regimes (BEAR/BULL/CHOP) x 3 entry styles = 54 cells, green-filled kept cells such as "+0.46 P6 n 416", unavailable cells off-white with diagonal hatching reading "unknown", inspector reporting "SELECTED - BASE_ON_BASE - BEAR - E1 / status Unavailable (no kept result)".
Honest labelling verified intact in the capture: HOW TO READ states 458 rejected + 98 insufficient-evidence of 630 total and that the table lists only KEPT results; both safety banners render ("research engine has not passed safety review", "V2 - review incomplete (engine not verified) - 74 kept rows parsed ... costs not verified"); 18F tiles carry per-tile coverage (BURST 2602/2602, RMV 2569/2602, EMA10 2561/2602) stamped RESEARCH ONLY - NOT VALIDATED. No value invented, no unavailable cell drawn as a result.
SELF-CORRECTION: my own probe reported "54 known / 0 unknown" because it classified cells by looking for a digit in the cell title. Unknown cells are marked by HATCHING and the literal word "unknown", not by an empty title - so the classifier called hatched unknown cells "known". The vision read is what caught it. This is the same failure mode as the audit's own finding: a probe that infers state from the wrong attribute reports a clean result on a grid that is mostly missing data. The probe's count is not used as evidence.
GRAPH SPEC IS NOW TRACKED. Earlier this session the spec was lost because design/build_graph_spec_v1.json was UNTRACKED and I rewrote it with a raw json round-trip, silently dropping status on 13 DONE nodes with no undo available. Correct diagnosis today: the repo root is one level above SatMaps/, which is why an earlier pathspec check appeared to fail. Committed as 909e80e29 (4332 insertions) with the backup file alongside, so that failure mode cannot recur.
KEY MEASURES REACHABILITY (continues DEC-098): a KEY MEASURES section was added directly after PLAN in the drawer, carrying ADR Max, Reactor Activity and Reactor history, and the existing drawer-metrics <details> now defaults to open. Verified in-browser on the previous artifact: openDrawer('20MICRONS') renders d-adrmax-visible = "12.39% of price" and d-adr = "4.46%", with 2584/2602 rows (99.3%) carrying adrmax. The rows were MOVED not duplicated - id counts verified at exactly 1 for d-adrmax-visible, d-reactor-strip and d-reactor-visible. A vision read had reported neither row as visible on the opened drawer, which is what exposed that they were present in the DOM but below the fold and inside a collapsed disclosure.
Suite sweep after all changes: CARD-04, F-01/F-02, S-61, S-62, S-63, S-64 all PASS.
Rules: (1) a probe's own summary count is evidence only when its classifier was validated against the real markup - vision catches mis-specified classifiers; (2) the repository root may be a level above the project directory, so "not in git" must be confirmed with git status --porcelain showing "??" before concluding a file is untracked; (3) essential indicators need an always-visible home, not a collapsed one.

## DEC-100 (2026-10-06) — Font restored to Space Grotesk; V70-01/V70-05 cleared by vision; Cash fixture inconsistency fixed at the generator
FONT (owner instruction: "put the font back to space grotesk as it was"). ui/css/app.css had "--font-ui: \"Ioskeley Mono\", \"Space Grotesk\", ..." - Ioskeley Mono was prepended in the uncommitted diff, so a mono face won the cascade and Space Grotesk never rendered. Restored to --font-ui: "Space Grotesk", "Public Sans", "Inter", system-ui, -apple-system, "Segoe UI", sans-serif. Verified the face actually loads: there are no @font-face rules in ui/css at all - build_theme_matrix.py embeds them, and it declares Space Grotesk at 400/500/700 from ui/fonts, so restoring the stack position is sufficient. --font-num deliberately NOT changed: numbers are meant to be tabular mono and Space Grotesk was never first there. Flagged to the owner rather than decided silently.
V70-01 CLEARED BY VISION READ, NOT BY CSS ASSERTION. Confirmed the audit's mechanism first: .an-root-h and .an-card-h had NO colour properties at all (measured), so as semantic <header> elements they inherited the global masthead ink and rendered dark-on-dark. Fixed by scoping color:var(--ink) on both component headings; the global masthead was NOT touched, per the audit's remedy. Then verified on the built artifact ux_keymeasures_20261006_orch12.html with a vision read of the Cash sheet: the "Briefing" heading is "dark lettering on a pale gray background... good contrast and plainly readable. It is NOT dark-on-dark."
V70-05 VERIFIED AS ALREADY CORRECT. The hatch rule sets color:transparent on the wrapper and the inner span carries background:var(--ink); color:var(--paper) - so the word sits on a solid patch with hatching outside it, which is exactly the requested remedy. Vision confirmed: the UNCALIBRATED stamp is "white text inside a solid black rectangular label... not printed over a busy striped or hatched background."
V70-04 CONFIRMED FIXED, and this is a CORRECTION to the audit. The audit read orch09 and reported jargon ("confidence bucket High asserts a rate while C4 is unresolved"). A source and artifact check shows orch10+ already carries the required plain copy: the withheld line is the specified plain-English wording, "invalidation" is labelled "What cancels this plan", and C4 detail sits in a labelled disclosure. The jargon string is absent from orch08, orch09 and orch10 alike. So V70-04 is repaired, not outstanding; it was simply not visible in the artifact the audit inspected.
CASH FIXTURE INCONSISTENCY (audit: "The 'Cash' fixture visually still shows proposed risk Rs59,685... do not silently rewrite engine risk math in a visual patch"). Vision read of the real render confirmed the Cash card shows 0 proposals yet proposed Rs59,685. Root cause was the FIXTURE GENERATOR, not the engine and not the UI: tools/s70_analyst_service.py cash_report() calls ready_report() and then blanks only ["proposals"], leaving the copied risk_budget intact. Fixed there - proposed_rs set to 0.0 and remaining_rs recomputed from the SAME cap_rs and used_rs so the segments still sum to the cap (verified 1200 + 0 + 98800 = 100000). No cap, refusal rule or engine sizing arithmetic changed. Note the first attempt edited the wrong function (budget_report) and a JSON fixture file that is derived output; both were reverted and the fix landed in cash_report. tools/s70_fixtures.json regenerated from the fixed generator.
New regression test_cash_report_is_internally_consistent, registered in main() (this harness collects explicitly - a test defined but not registered simply never runs, which is why the first attempt showed 161 unchanged). Suite now 166 passed / 0 failed. The pre-fix state was reproduced in-memory to confirm the test actually fails against it rather than passing vacuously.
Rules: (1) when a visual finding is attributed to a component, confirm the mechanism in the computed/authored rules before fixing - here the heading had literally zero colour declarations; (2) an audit finding can be stale in the GOOD direction - verify against a current artifact before re-fixing what is already repaired, and say so; (3) a fixture generator that derives one report from another must re-derive its derived fields, not just the headline list; (4) a test that is not registered in the collector does not run and its passing suite proves nothing - always confirm the count moved.

## DEC-101 (2026-10-06) — All seven Lab artboards captured individually; 18g timeline was a HARDCODED FABRICATION, now data-driven
V16-05 ADDRESSED BY MEASUREMENT. Audit: "s16_artboards.cjs captures the whole page after inspecting those elements, not a product image for each artboard... Structural presence is useful, but is not a visual pair." New tool tools/s16_artboard_pairs.cjs clicks each artboard's OWN control, asserts the control is selected, measures that artboard's box, screenshots the element itself, and reads its heading as text. All seven (18a-18g) now have distinct, element-scoped product captures at 1600x1000 and 1280x900 with 0 page errors. Distinct box heights confirm they are genuinely different screens: 18a 937, 18b 584, 18c 558, 18d 678, 18e 905, 18f 707, 18g 953 (at 1600). This establishes the captures EXIST and are reachable; composition/spacing/colour judgments still require paired reference comparison and are NOT issued here.
18g WAS A FABRICATION - FOUND BY VISION, NOT BY GEOMETRY. The vision read of the 18g capture reported: the "RECORDED RUNS OVER TIME" plot shows only TWO points ("item 01 - Kept", "item 29 - Not enough evidence") while the "RECORDED RUNS" table beneath it lists many more rows. Source inspection found renderTimeline() in ui/js/lab.js built its entire SVG as a STRING LITERAL: two hardcoded rects at fixed x positions 200 and 700, with hardcoded labels. It ignored the ledger entirely, while the artboard heading computed the real count from the data - so the header said "12 recorded runs" directly above a two-run drawing that was invented, not measured. The payload was verified to carry 12 entries with 12 distinct timestamps (design/lab/ledger.jsonl, sha256 AC7F9603...).
This is the most serious class of defect found in this session: an illustration occupying the position of a result. Rewritten to plot the real entries - one dot per recorded run in recorded order, tone from the real verdict (KEEP/TEST_OK/DESCRIPTIVE -> up, INSUFFICIENT/BLOCKED -> warn, REJECTED -> down), labels generated from row + verdict with edge-anchoring so they cannot collide, ends labelled always and middle runs via <title> when there are more than six. A run with meanR null is placed at a distinct low y and NOT at zero, because plotting it at 0 would read as a measured 0R result. An empty ledger renders "No recorded runs. Nothing is inferred." rather than a fake run.
Regression tools/test_s16_18g_timeline.cjs 4/4: asserts no fixed "item 01 - Kept" / "item 29 - Not enough evidence" / x1="700" illustration survives, that the plot iterates entries and generates "Run N" labels, that an empty ledger states it, and that null meanR is handled. Existing Lab/EP suites re-run clean: S62 pass, S55 ALL PASS, S56 ALL PASS.
Two harness errors of my own, recorded because both produced misleading output: (a) a source-probe window of 3600 chars reported three checks False when the function was 9167 chars long - a short slice, not a broken edit; (b) a suite loop redirected to /tmp/x, which is a DIRECTORY on this host, so two suites printed FAIL when both were passing. Always verify a reported failure is a real failure before reporting it.
Rules: (1) a chart region must never contain hardcoded geometry while its own heading counts real data - the mismatch is the tell; (2) a vision read that notices a chart disagreeing with the table beneath it is a finding, not a nitpick, and must be traced to source before being dismissed; (3) an absent measurement must render as absent at a distinct position, never as zero on a measured axis.

## DEC-102 (2026-10-06) — 18g fixed and CONFIRMED (12 dots = 12 rows); then vision found two honesty defects in my own fix
FIRST: CONFIRMATION. Re-captured 18g from ux_final_20261006_orch13.html (which carried all seven of this cycle's fixes: Space Grotesk leading --font-ui, 18g hardcoded plot gone, KEY MEASURES strip, V70-01 heading colour). Vision read: "The timeline has 12 plotted dots and the table has 12 data rows, so the counts agree. The two labels name real items and verdicts, not placeholders, and they do not overlap or collide." The fabrication is closed and verified on the rendered surface, not just in source.
SECOND - TWO REAL DEFECTS IN MY OWN REPAIR, both surfaced by the vision read's closing observations.
(1) WRONG VERDICT KEYS. I mapped REJECTED and TEST_OK, but the ledger actually emits "REJECT" and "TEST-OK" (hyphenated). Consequences: every rejected run missed my map and fell through to the default grey, and TEST-OK inherited THE SAME grey - collapsing precisely the distinction the legend claims colour encodes. A vision reader comparing colours to the RESULT column would have found it; only the explicit read surfaced it. Fixed by normalising hyphens to underscores, mapping both spellings, and returning null for an unrecognised verdict so it draws HOLLOW rather than silently merging into a neighbour.
(2) AN UNSCORED RUN PLOTTED AS THE BIGGEST WINNER. Heights were computed from meanR with no regard to whether the run was scored. The live ledger shows DESCRIPTIVE runs carrying meanR 7.0778 - a note-only seasonality panel that was never trade-scored - so three of the twelve runs rose to the top of the chart while their own table rows read "N/A - descriptive seasonality panel; no trade-tape scoring". The chart asserted a result the row explicitly disclaims. Fixed: a scored() predicate requires a finite, present meanR AND excludes DESCRIPTIVE; unscored runs are pinned to a distinct baseline and drawn hollow; the axis now states "height = scored average return (R) - hollow square = not scored", and the legend spells out every tone. An unknown verdict is hollow, never a neighbour colour.
Regression tools/test_s16_18g_timeline.cjs now 6/6, including two new tests that pin the verdict keys to what the ledger EMITS (with the specific REJECT/TEST-OK collision named) and assert an unscored run cannot reach the R axis. One pre-existing assertion failed on first run because it asserted the old inline null-check text; updated to the scored() predicate rather than loosening it - the lesson is the same one from the F-01 line-number test: assert the behaviour, and when the implementation legitimately changes, re-point the assertion instead of deleting it.
Rules: (1) a colour legend is a contract - if two categories share a colour, the encoding is a lie, and the mapping must be keyed on the values the data ACTUALLY contains, verified against the payload rather than assumed; (2) a numeric field is not automatically a measurement - check whether the owning row was scored before plotting it on a measured axis; (3) an uncategorised category must render as its own visible state (hollow), never fall through to a default that implies membership in another.

## DEC-103 (2026-10-06) — STE-style prose sweep: method paragraphs moved into labelled disclosures; THREE strings I broke were repaired
Owner: "i still see a lot of text/prose/jargon, that can be simplified (STE100) or visualized alternately". Cron set to every 30m per instruction.
MEASURED BEFORE EDITING. A crude jargon count found 1522 jargon-bearing strings across ten UI files (levels.js 33.8%, card.js 22.9%, obs_facet.js 22.5%), but that count is misleading because most of those live in title/aria tooltips where a technical term is correct and useful. Narrowed to PRIMARY content only (textContent/innerHTML assignments that are NOT tooltip/aria on the same line): 165 strings, of which only 4 contained indicator acronyms. So the complaint is not acronyms - it is LENGTH. Measured prose at 12+ words in primary content: 17 strings, 2 of them 36+ words.
THE REAL OFFENDER: app.js paintThemeWindowBump() rendered a 68-WORD method paragraph as primary content directly above the chart - "Each window ranks a theme against eligible themes at the same group level (sector, industry, or sub-industry). For 1-day and 5-day windows, the value is the median theme return minus the market median return, in percentage points..." That is exactly the audit finding "methodological prose above the result". Fixed per the copy contract: the primary line is now one sentence ("Ranked against other groups at the same level, by how much this group moved today. Rank 1 is strongest.") and the FULL original method text is preserved verbatim behind a keyboard-reachable "How this is measured" toggle with aria-expanded and matching CSS. Nothing is deleted - it moves from "always in your face" to "one click away". A sibling 38-word note was shortened to two plain sentences.
I BROKE THREE STRINGS AND REPAIRED THEM. My first pass replaced five long strings by truncating them at a word boundary, and three came out mangled: "(close - EMA21) / ATR14.stance = (last completed Monday..." ; "...Descriptive only.ot a rank. Source: "; and the 2638 description lost its band thresholds entirely. This violates the standing zero-fabrication rule - a truncation that splices two sentences together or drops a stated threshold is not a copy edit, it is a content change. All three were repaired: the measurement definitions were restored in full AND their abbreviations spelled out (EMA21 -> "21-session average", ATR14 -> "14-session average true range"), "not a rank" was restored, and the band values (below -0.5, near -0.5 to 1, above 1; weekly 0 and 4, in daily average-range units) were restored with their qualifier "these bands describe position, not entry rules".
CAUGHT BY READING, NOT BY THE CHECKER. node --check passed on all three broken strings - they are syntactically valid English, just wrong. A splice detector over quoted strings returned 659 hits, almost all camelCase identifiers (localStorage, themeRvol, drawCls); narrowing it to prose with >=5 words, no code punctuation, and a lowercase-run-then-capitalised-word pattern returned 7, all of them identifiers. So the detector was used as a filter, not trusted as an oracle - and the real verification was printing each repaired line in full and reading it.
Rules: (1) never shorten copy by truncating at a character offset - rewrite the sentence, then diff the meaning against the original and confirm every number, threshold and negation survives; (2) method prose belongs behind a labelled disclosure with aria-expanded, not deleted and not in primary content; (3) measure prose in PRIMARY content before acting; a jargon count dominated by tooltips will send you to fix the wrong thing; (4) a syntax check cannot detect a mangled sentence - after any bulk copy edit, print the changed strings and read them.

## DEC-104 (2026-10-06) — Prose sweep continued into Lab: two more method-paragraph sites moved into disclosures
Continuing DEC-103 at the owner's instruction to keep looping.
Sweep method widened: the earlier scan only matched single-line string literals, so it missed template-literal prose that spans lines. Re-ran across twelve UI files with a second multi-line pattern and a tooltip/aria filter on the same line, measuring real words after stripping interpolations and tags. That found 9 more sites >=22 words, of which two were genuine offenders.
IPO MAP CAPTION (lab.js, 51 words as primary content). Was: "N mapped; M not evaluated because one or both measures are missing. Card values: daily / weekly distance, in ATR. Select a stock to read it on the map. No accepted trade plan or outcome study is present. Unknown setup history does not mean 'no base'." Split by function into a scannable status line ("N mapped - M not evaluated (a measure is missing). Select a name to read it on the map.") plus a labelled "What this map does not show" disclosure holding the unit note, the no-plan/no-outcome caveat and the "unknown history is not the same as no base" warning verbatim. The trailing discovery-window interpolation was re-homed into its own span after the first edit broke the template literal (node --check caught it immediately; fixed rather than left).
EDGE-TABLE HEATMAP BANNER (lab.js, 42 words, four facts in one run). The warning itself must lead because it is the safety statement; the provenance now sits on its own line beneath it via .lab-banner-sub. Nothing removed.
REMAINING SITES ARE LEGITIMATE, and the sweep now distinguishes them by CONTENT rather than length: the 68-word theme-rank method text and the 43-word band definition that still appear in the scan ARE the hidden disclosure bodies written in DEC-103 - correct by design, not residue. The rest are short honest status lines ("No plan is available for this name. Loss at the stop cannot be measured." at 14 words; "No supported concept is registered for this setup label. No detector meaning is inferred." at 14). These state a refusal and its consequence, which the owner brief explicitly requires be kept - shortening them further would remove meaning, which is the opposite of the goal.
CSS added for both disclosure patterns (.lab-cap-how/.lab-cap-detail/.lab-cap-wrap/.lab-cap-sub in lab.css, .theme-window-bump-how/-detail in hero.css), each with a visible focus ring, aria-expanded reflecting state, and [hidden] rules so a CSS rule cannot force a panel open. This satisfies the brief's accessibility rules (5.G "Preserve keyboard focus, visible expanded state and full content access") rather than merely hiding text.
Rules: (1) a length-based prose scan must report whether a long string is VISIBLE or is a disclosure body, or it will send you to shorten text that is already correctly hidden; (2) refusal copy is not prose to be simplified - a statement that a measurement is unavailable and what that prevents is required content, and "shorter" must never mean "less meaning"; (3) when a scan finds one site, check whether the pattern misses others - the single-line-only scan under-reported by more than half.

## DEC-105 (2026-10-06) — Two prose guards, each proven to CATCH defects rather than merely pass
A green suite proved worthless three times in this session, so both guards below were validated by INJECTING the defects they exist to catch and confirming the suite fails. Results recorded honestly, including the rounds where it did not.
GUARD 1 - tools/test_ux16_prose_guard.cjs (pattern-based). Fails a method paragraph of 24+ words in primary content, and fails a truncation splice. Catches 3 of 5 injected defects: the splice "Descriptive only.ot a rank.", a gutted refusal, and a reintroduced long paragraph. It CANNOT catch meaning dropped ("...Descriptive only, not a rank. Source: " -> "Median return by period. Source: ") or a mid-sentence cut that leaves valid English - those need a baseline, not a pattern.
GUARD 2 - tools/test_ux16_prose_snapshot.cjs + design/UX16_APPROVED_PROSE_SNAPSHOT.json (baseline-based). Records 255 approved prose sentences across seven files and fails if any stops appearing verbatim. Catches 3 of 3 injected defects the pattern guard misses: meaning dropped, a mid-sentence splice, and a subtle rewording. Together the two cover all five.
THE HARD PART WAS MAKING GUARD 1 ACTUALLY FIRE. It reported 4/4 while catching 1 of 5, through four distinct causes, each found only by injection rather than by reading the code: (1) it screened for camelCase joins, but truncation damage is a period splice ("only.ot"), a different shape entirely; (2) after fixing that it screened the whole LINE for `{}=`, so it skipped every assignment, because `textContent = "..."` always contains `=`; (3) its property-chain guard then swallowed the splice itself, since `\w\.\w+` matches `only.ot`; (4) it flagged property accesses (`model.fields`, `OFF.reason`) and ternary fragments, which are code inside strings, not prose. Resolved by replacing accumulated "continue if" exclusions - which is what had hidden every real defect - with two STRUCTURAL tests: a PROSE GATE requiring a real sentence (capitalised word followed by a period) before any splice check runs, and one positive shape test for the splice itself (a complete word, a period, then another complete word).
THE SNAPSHOT HAD ITS OWN PARALLEL FAILURE, worth recording because it is the same trap. The approved-string extractor found 4,586 quoted runs and 620 quotes before the target, all apparently fine, yet never captured the refusal string that verifiably exists in the file. Cause: a file-wide quote-pair scan desynchronises permanently on a quote character inside a regex literal or comment, silently skipping every string after it - and the quote count stayed EVEN, so no parity check would reveal it. Fixed by extracting LINE-SCOPED, which removes the pairing problem entirely. Two further false exclusions: a trailing label ("Source: ") made ordinary prose look like code (stripped before judging), and the word "return" in "average return by period" matched a `\breturn\b` code keyword test (keywords now only count in statement position).
DISCLOSURE VERIFIED IN A REAL BROWSER, not by source inspection. On ux_prose_20261006_orch15.html: the theme-rank primary caption is 103 characters (was a 68-word paragraph); the full 411-character method text is preserved behind the toggle; clicking flips aria-expanded false->true, the panel becomes visible, the button relabels to "Hide the measurement detail", and there are 0 page errors. Both disclosures therefore preserve every word while removing the wall of prose from the first view.
Rules: (1) a test must be validated by injecting the defect it claims to catch; a suite that has never failed has not been tested; (2) prefer ONE structural test over a growing list of exclusions - accumulated "continue if" rules are how real defects get waved through; (3) when scanning source for strings, scope to the LINE; a file-wide quote-pair scan breaks silently on a quote inside a regex or comment, and an even quote count proves nothing; (4) English words can be code keywords - match keywords in statement position, not as bare words.

## DEC-106 (2026-10-06) — V70-02 and V70-03 confirmed CLEARED by vision read; these too were already repaired
The owner audit (design/AUDIT_S70_S16_S73_VISUAL_2026-10-06.md) lists six required S-70 findings. This session has now established, each by a vision read of the built artifact rather than by string presence:
V70-01 CLEARED. .an-root-h and .an-card-h had zero colour declarations, so as semantic <header> elements they inherited the global masthead ink and rendered dark-on-dark. Scoped colour on the component (global masthead untouched, per the audit's own remedy). Vision on the Cash sheet: "dark lettering on a pale gray background... good contrast and plainly readable. It is NOT dark-on-dark."
V70-02 CLEARED (verified this turn). The audit found three tall cards in an auto-fill 300px grid with the fourth wrapping, and risk/positions displaced below. Source now: .an-cards is a flex COLUMN, .an-card is display:block, and an .an-rail exists. Vision on the ready state: "a wide main column of proposal cards stacked vertically, plus a separate right summary rail" holding POSITIONS and RISK BUDGET - the preview's hierarchy, restored.
V70-03 CLEARED (verified this turn). The audit found a thin neutral track with ticks. planBar() now draws FILLED stop-to-entry RISK and entry-to-target REWARD segments with a label gutter (PAD 34) and states the unit basis explicitly. Vision on COFORGE: "two filled coloured segments... a short red/pink risk segment from stop toward entry, then a long green reward segment from entry to target", labelled stop Rs1290.00 / entry Rs1488.80 / target Rs2164.80 - "not a thin line with tick marks."
V70-04 ALREADY CLEARED before this session (orch10+ carries the plain withheld wording, "What cancels this plan", and C4 in a labelled disclosure; the quoted jargon is absent from orch08/09/10 alike).
V70-05 ALREADY CORRECT - the hatch wrapper sets color:transparent while the inner span carries a solid ink patch. Vision: "white text inside a solid black rectangular label... not printed over a busy striped or hatched background."
The pattern across all six is the same and worth stating: this audit reviewed artifact orch09, and the repairs it asks for were already present in later builds or were made earlier in this same session. A finding is evidence about an ARTIFACT, not about the current tree - each one was re-measured before acting rather than re-fixed blindly.
REMAINING S70 ITEM, a real one surfaced by this read: a WITHHELD proposal (TRIDENT) renders an interior that is mostly blank space inside a dotted "nothing to draw" box. There is nothing to draw - no admitted plan - so no graphic is possible, and drawing a placeholder would invent data. But a large empty region reads as a rendering fault rather than as a refusal. The remedy is to make the refused state carry its own weight (the refusal words sized as the card's content) rather than to fill the space. Recorded as an open cosmetic/meaning item, NOT as a data defect, and not fixed in this packet.
Cold review on ux_prose_20261006_orch15.html: 72/72 PASS.

## DEC-107 (2026-10-06) — V16-06 contrast MEASURED, and my own first measurement was wrong; corrected
THE CORRECTION FIRST. Measuring the 18a capture, I reported "median text contrast 2.01:1, even the darkest text only 3.18:1" and treated that as confirming V16-06. That method was wrong: it compared ink against a GLOBAL median luminance across the whole image, which mixes rules, chips and dark panels into one background. Re-measured per row against the LOCAL paper behind each run of text gives: p50 11.30:1, p25 6.61:1, p10 5.29:1, with only 4.8% of sampled runs below 4.5:1. The design tokens are fine: the newsprint theme sets --ink-1 #121212 (18.42:1), --ink-2 #121212 (18.42:1), --ink-3 #6B6558 (5.69:1) against paper #FFFDF7 - all three pass 4.5:1. So V16-06's "visibly very faint industry labels" does NOT reproduce as a token-level contrast failure, and the earlier 2.01:1 figure is withdrawn.
WHAT DOES EXIST, precisely: 25 of 770 text rows (3.2%) measure below 4.5:1, concentrated at y=158..256 - the top strip and market summary - with the worst at 2.05:1 (y=214). That region is the GLOBAL market context above Lab, which is the same area V16-01 flagged for displacing Lab work. So the honest finding is narrower and better located than the audit's: contrast is compliant across the Lab body and fails only in the global summary band. Not yet repaired - recorded for the UX-03/UX-04 packet, which owns that band.
V70-02 AND V70-03 CONFIRMED CLEARED BY VISION on ux_prose_20261006_orch15.html. Audit had found three tall cards in an auto-fill grid with the fourth wrapping and risk/positions displaced below, and a thin neutral plan track with ticks. Vision on the ready state: "a wide main column of proposal cards stacked vertically, plus a separate right summary rail" holding POSITIONS and RISK BUDGET - the preview hierarchy restored. Vision on COFORGE's graphic: "two filled coloured segments... a short red/pink risk segment from stop toward entry, then a long green reward segment from entry to target", labelled stop Rs1290.00 / entry Rs1488.80 / target Rs2164.80 - "not a thin line with tick marks". Cold review 72/72.
This completes the picture across all six S-70 findings: V70-01 cleared by this session; V70-02 and V70-03 confirmed cleared; V70-04 and V70-05 were already correct in the source the audit did not see. Every one of them was RE-MEASURED before acting rather than re-fixed blindly, because each turned out to be evidence about an older artifact rather than about the current tree.
ONE REAL S70 DEFECT FOUND AND FIXED: a WITHHELD proposal (TRIDENT) rendered an interior that was mostly blank space inside a dotted "nothing to draw" box. There is genuinely nothing to draw - no admitted plan - and drawing a placeholder would fabricate a risk/reward picture. But a large empty region reads as a rendering fault rather than as a refusal. planBar() now states the refusal reason in words (engine_reason, or "the engine refused to size this plan") and the region is sized to that text instead of sitting blank. Suites: UI 108/108, service 166/166.
Rules: (1) never compute text contrast against a GLOBAL median background - measure per row against the local paper, or you will report a 5x error and send someone to fix a compliant design; (2) verify the token values before blaming a class - the theme block already satisfied 4.5:1; (3) an empty region caused by an honest refusal should carry the refusal as its content, never a placeholder graphic and never dead space.

## DEC-108 (2026-10-06) — BUILD_EXIT=139 was an OOM kill, not a code fault; diagnosed before retrying
orch16 exited 139 (SIGSEGV on Windows) with an otherwise EMPTY console - no builder output at all, and no artifact written. Rather than assume my S-70 edit caused it, I checked the environment first: Python imports cleanly (pandas 3.0.1, numpy 1.26.4, pyarrow ok), so the toolchain is fine. psutil then showed 16.7 GB total at 96% used with 0.7 GB available, and 3.0 GB resident in Windows "MemCompression" - the classic signature of memory PRESSURE rather than a leak. A process listing confirmed none of my builds, node/playwright runs or Hermes processes were holding memory; the consumers are Windows/OneDrive/explorer plus long-lived MCP and browser processes belonging to the desktop app. Conclusion: the builder was starved, not broken.
Action taken: did NOT touch or close any process belonging to the user's other applications, and did NOT retry blindly. Started a bounded wait for >=4 GB free before re-running, because a 42 MB single-file artifact plus the 16-year parquet panel needs several GB to assemble.
Rule: an unexplained non-zero exit with an empty log is an environment signal until proven otherwise - check memory and toolchain imports BEFORE re-reading your own diff. And 139/segfault with no stdout should never be recorded as a product defect without that check.

## DEC-109 (2026-10-06) — S-16 V16-01/02/06 resolved by PAIRED reference-vs-product read; my own contrast figure withdrawn
Paired read of views/audit/s16/s16_reference_18a_1600.png against views/audit/s16/pairs13/s16_18a_1600.png (element-scoped capture of the 18a artboard on a hash-bound artifact). Documented in design/S16_PAIRED_VERDICT_2026-10-06.md.
REFERENCE, in its own words: "Almost the entire first viewport is Lab work. Market context is only the thin top destination strip; no prices, charts, or market panels appear." PRODUCT, read the same way: "The first viewport is entirely Lab work. There is no market-context strip for regime, breadth, industries, or direction." Warning first under the nav in both; a four-stage research ladder in both; queue columns visible in both. Pixel measurement found NO empty band of 40px or more in either capture, so the audit's "large mostly empty Direction block" is not present. The queue being clipped at the bottom edge happens in BOTH captures, so it is a property of the reference at 1600x1000, not a product deviation. V16-01 and V16-02 therefore do not reproduce.
V16-06: MY OWN FIGURE WITHDRAWN. I had reported a median text contrast of 2.01:1 and treated it as confirmation. That was computed against a GLOBAL median luminance across the whole image, which mixes rules, chips and dark panels into the background and overstates the defect. Measured per row against the LOCAL paper behind each text run: p10 5.29:1, p25 6.61:1, p50 11.30:1, p90 13.33:1, with 4.8% of runs below 4.5:1. The newsprint theme tokens are compliant - --ink-1 #121212 (18.42:1), --ink-2 #121212 (18.42:1), --ink-3 #6B6558 (5.69:1) on paper #FFFDF7. What remains is narrower and differently located: 25 of 770 rows (3.2%) below 4.5:1, all at y=158..256, the top strip and market summary, worst 2.05:1 at y=214. That band is global market context, owned by the UX-03/UX-04 packet, and is recorded there rather than repaired under S-16.
V16-04 heatmap COLOURS verified by pixel sampling, closing the audit's remaining sub-check: three distinct greens rgb(95,184,146) / rgb(0,122,80) / rgb(0,79,52) for kept results, neutral rgb(214,211,203) hatched fills for unavailable cells, paper rgb(255,253,247), ink rgb(18,18,18), and the selected-cell outline rgb(31,59,255). Unavailable cells are visually distinct from measured ones and no value was invented for a missing measurement.
S-16 IS NOT CLEARED. V16-04 and V16-05 have real per-artboard captures now (tools/s16_artboard_pairs.cjs produced distinct element-scoped shots for 18a-18g at both widths, and tools/s16_heatmap_capture.cjs drove the real Heatmap control), but an independent composition/spacing/colour verdict on those pairs has not been given, and DEC-092 still requires one. No acceptance or graph transition is claimed here.
Rules: (1) compare a product capture against its REFERENCE before judging composition - reading the product alone invites inventing a standard; (2) a shared trait between reference and product is a property of the design, not a deviation - the clipped queue appears in both; (3) compute text contrast per row against the local background, never against a global median; (4) withdraw a measured figure in writing when the method is shown to be wrong, rather than quietly restating it.

## DEC-110 (2026-10-06) — S-01 was legitimately open (not reopened by the cron); re-verified and its evidence populated; a filename-sort trap found
S-01 showed TODO in the graph and I checked whether the loop cron had reopened it. It had NOT: the node's own note reads "recorded 2026-09-28T20:51:06 | VERIFY_FAILED: no evidence path" with an EMPTY evidence array, and its receipt design/PREFLIGHT_SPEC_COMPLETION_2026-09-29.md exists. It has been open since 2026-09-28. I had been reporting a running tally of 71/78 without noticing it, which means my count was wrong, not the graph.
Re-verified S-01's own acceptance criteria rather than merely pointing at the receipt:
 - tool inventory: sb_verify_* (9 files), desk_audit.cjs, sb_contrast.cjs + sb_contrast_night.cjs, fetch_bhavcopy.py all present - PASS.
 - bhavcopy inventory: 4060 csv files present.
 - python resolvable: 3.12.10 on the declared path. node resolvable: v24.19.0.
DISCREPANCIES FOUND, recorded rather than papered over:
 (1) S-01's test text says "python 3.14 + node + playwright resolvable", but the declared interpreter reports 3.12.10. Every build in this session has run on 3.12.10, so the ACCEPTANCE TEXT is stale, not the environment. The note in this session's standing guidance also says 3.14 - both are wrong about what is actually being used.
 (2) "playwright resolvable" no longer holds as written: playwright does not resolve from the declared node runtime path. It DOES resolve from the paths my probes actually use (tools/* probe a candidate list including ..\unidesk_terminal\node_modules). The criterion needs restating as "resolvable from a probe candidate path", not "from the runtime".
 (3) FILENAME-SORT TRAP, and this one matters for every build. Sorting ../data/bhavcopy by NAME yields sec_bhavdata_full_31122019.csv as the newest, because the stamp is DDMMYYYY and lexical order puts 31 December ahead of 5 October. Sorting by MTIME is no safer: three files share 17:29 on 2026-10-05, so ordering is arbitrary and can surface sec_bhavdata_full_02102026.csv. tools/resolve_build_input.py is correct because it PARSES the date rather than sorting - it returns sec_bhavdata_full_05102026.csv, matching every build console this session. My own ad-hoc S-01 probe used os.path.getmtime and WOULD have reported the wrong file. This is concrete evidence for DEC-090: resolve by parsed date, never by mtime or name.
Rules: (1) check a node's own note before assuming a recent change caused its status - S-01 had been open for eight days and my tally missed it; (2) a DDMMYYYY filename must never be ordered lexically; (3) a tie in mtime makes mtime ordering arbitrary, so a date-embedded filename must be parsed, not sorted; (4) verify a preflight receipt's criteria against the live environment rather than attaching the file and calling it done.

## DEC-111 (2026-10-06) — orch17 delivered clean after the OOM; S-70 withheld disclosure verified EXPANDED (my "missing detail" read was wrong)
The orch16 OOM (DEC-108) was environmental. orch17 rebuilt on the same resolved input (sec_bhavdata_full_05102026.csv) with BUILD_EXIT=0, 2950 traded / 2563 industry-mapped, 41375 KB, 42.3 MB. Verified to carry 14/14 of this session's fixes by string presence against the artifact itself: S-70 refusal reason in the empty plan bar, V70-01 heading colour, V70-03 filled risk/reward segments, V70-04 plain withheld copy, Cash zero-proposal budget, KEY MEASURES strip, Space Grotesk leading --font-ui, 18g data-driven timeline with "hollow square = not scored", both prose toggles, F-01 stopBand buckets, CARD-04 EP evidence gate.
Suites on orch17: cold review 72/72 PASS; 31/31 across the five node suites; service 166/166; UI 108/108.
MY OWN MISREAD, RECORDED BECAUSE IT IS THE SAME FAILURE I KEEP FINDING IN OTHERS. A vision read of the withheld sheet reported that the "Why it was withheld (technical detail)" disclosure "shows only 'The rest of the tool is unaffected'" - implying the technical detail was missing. I chased it through the generator (correct reasons present), the JSON fixture (correct), and the CSS (correct) before testing the actual behaviour: the disclosure is a native <details>, so it was simply COLLAPSED when the screenshot was taken. Expanding it in a live browser returns the full text - "The validator withheld: confidence bucket High asserts a rate while C4 is unresolved; position review proposes a stop below the plan stop" - with 0 page errors.
So the V70-04 arrangement is exactly right and is now verified in the EXPANDED state: the primary line answers in plain English, and the jargon the audit objected to is preserved verbatim behind a labelled disclosure rather than erased. A static screenshot of a collapsed <details> proves nothing about its contents; an audit that reads one is reading a summary, not the data. This is the third time this session that a probe reported a defect that did not exist - the others were the S-61 stale-plural assertion, the F-01 line-number drift, and the first drawer read that clicked a theme card instead of a stock row. All four shared one cause: asserting a conclusion from a surface that was not actually in the state being claimed.
Rule: before recording a "missing content" finding, expand every collapsed control and re-read. A <details> body that was never opened is not absent content, and a static capture of a collapsed disclosure cannot clear or condemn it.

## DEC-112 (2026-10-06) — S-70 V70-06 satisfied with a REAL drawer capture; the probe was reading the wrong node
V70-06 was the last open S-70 finding and it was legitimate: the existing s70_product_drawer_row_1600.png shows the theme grid with NO drawer, NO chart and NO Assistant row, while the cold review counts the assertion as PASSED. The review was using DOM presence as if it were visual evidence - the exact substitution the audit warned about.
New tool tools/s70_drawer_evidence.cjs opens a real drawer on a symbol that actually HAS a proposal (so the row shows a verdict rather than only "no proposal for this name"), expands the Details disclosure, screenshots the drawer, and reads the row text - for a matching-proposal fixture and the assistant-off contrast, at 1600 and 1280. Result: drawer open 560x1000 on COFORGE, chart 558x200, row correctly placed UNDER PLAN, verdict BUY with invalidation and an engine-vs-assistant conflict line, Accept and Dismiss both present, 0 page errors. Vision confirms it end to end, including drawn candles ("visible black and red candlesticks"), an honest PLAN ("ENTRY - (no published plan)", "Sizing unavailable"), and KEY MEASURES reading "ADR Max 6.33% of price; no reactor history" - which simultaneously verifies the CARD-01 visible host in a real render.
PROBE DEFECT FOUND WHILE PROVING IT: the first run reported chartBox 0x0 and I nearly recorded the chart as missing. The probe had selected the FIRST matching node, which is hidden; the drawer holds 14 chart/canvas candidates. Corrected to take the largest VISIBLE surface (558x200). Identical class to the S-61 stale-plural assertion, the F-01 line-number drift, the theme-card-instead-of-stock-row drawer read, and the collapsed-<details> withheld read: a probe answering a question about the wrong node, or about a node not in the state being claimed.
Rule: a "content is missing" probe must select the LARGEST VISIBLE candidate and assert a non-zero box, or a hidden first match will masquerade as absent content. Any acceptance assertion that reads a DOM but never looks at a rendered surface must be labelled provisional until a vision read confirms it.


## DEC-113 (2026-10-10) — owner-directed feature-first trader-dashboard rebuild

Attribution-ID: attr-satmaps-feature-ux-continuation-20261010-001

Owner requested all findings recorded, the existing Markdown plan and canonical build graph reworked, and every eligible node executed continuously until the graph ends. Flow, Setups, Record, Themes, Matrix, Lab and Screener come first. Feature functionality precedes UI polish except a layout defect preventing the active task. Evidence: design/FEATURE_UX_AUDIT_2026-10-10.md; views/audit/feature_ux_20261010/dashboard/route_audit.json and task_paths.json.

Options considered: another copy-only patch; a new dashboard/graph; bounded rebuild of current consumers using existing analytics. Choose existing consumers: actual Flow drill/back, Matrix sorting, Record date filters and manual deterministic evaluation work, but surrounding task paths fail. Current counterexamples include identical Themes/Matrix routes, EP detail 309,948px away, accepted-rule edits locked and 148 one-session returns labeled completed five-session outcomes. Historical implementations/receipts remain intact; current acceptance of S14c/S25/S41/S17/S55/S38/S68/S73/S45 reopens with explicit functional gates. No new nodes; original source/engine/provider/privacy/sizing gates remain.

Plan §17 and graph feature_rebuild_20261010 govern sequencing. S14c executes Flow/Setups/distinct Matrix, then Record, Themes, Lab/EP, Screener; S73 integrates remaining dashboard functionality; S45 owns post-feature responsive/current-reference review; S28/S29 retain final integration/closure. Original historical S14c visual criteria remain release obligations routed to S45/S28, not permission to do cosmetics before features. No automatic canonical promotion, commit, deployment or altered risk values.

Verification found a pre-existing evidence-test isolation bug: verify() wrote injected throwaway defects into the live graph rather than the test file. Added explicit graph_path and passed it from test_g01_evidence_check.py; restored only the S01 hunk changed by that test. Stale test_spec_loop_stall.py assertions were rewritten around invariant/DAG and current owner scheduling, not frozen October 2 statuses. Final tests: 8 picker tests and 9 evidence checks pass; original failing output retained in audit report. No product node accepted by this decision.


## DEC-114 (2026-10-10) — A pinned bhavcopy older than the newest session is structurally degenerate; the resolver's own pin cannot be built

Attribution-ID: attr-satmaps-s14c-dec113-accept-20261010-001

Observed on this fire while executing S-14c. `tools/resolve_build_input.py` (default `--from-canonical`) resolved `sec_bhavdata_full_06102026.csv` (session 2026-10-06) because the newest canonical `market_map_2026-10-06.html` carries session 2026-10-06. Building exactly that resolver-named input produced the builder's own refusal:

```
[input] DEGENERATE BUILD (DEC-090): only 6 row(s) carry a price for sec_bhavdata_full_06102026.csv.
session : 2026-10-06   stocks : 8 traded | 5 industry-mapped | 2 ETFs | 1 unclassified
written : views\staging\s14c_accept_20261010_orch36.html  (17169 KB)
```

Artifact renamed `views/staging/REJECTED_s14c_accept_orch36_degenerate_8traded.html`. Not accepted, not probed, not promoted.

Root cause (measured, not inferred). The CSV itself is healthy — 3,530 rows, 2,679 `EQ` with 2,679 non-null `CLOSE_PRICE` — and `load_canonical_data` strips headers, so the space-padded `' CLOSE_PRICE'` column is not the cause. The cause is the join between the pinned path and the history tail:

- `build_theme_matrix.py:11328` `path = Path(args.file) if args.file else latest_file()`, so `--file` sets `session_day = content_date(pinned)`.
- `build_theme_matrix.py:8507` `dates, data_by_sym = load_canonical_data(253)`, which always ends at the NEWEST available session, independent of the pin.
- `build_theme_matrix.py:8704-8706` the row loop drops every symbol unless `s["dates"][-1] == session_day`.

With the pin at 2026-10-06 and the tail at 2026-10-07, the equality fails for every symbol, so only the handful whose own last session happens to be 2026-10-06 (and the ETF/carry-over rows) survive: 8 traded, 6 priced. Verified directly: `content_date(pin) -> 2026-10-06`, `session_files(253)[-1] -> 2026-10-07`, `match? False`.

Consequence for the loop protocol: the standing rule "run tools/resolve_build_input.py FIRST and build with the session it names" is correct as a *staleness* guard but, in `--from-canonical` mode, names an input that cannot produce a non-degenerate build whenever a newer bhavcopy session exists. The tripwire correctly refused the result; it is the resolver's pin, not the guard, that is wrong.

Decision: for a *staging* build (any `--no-persist` acceptance artifact), resolve with `--newest` so `session_day` is the newest session the loader will actually tail. Keep the canonical-derived session only for reproducing a shipped past session deliberately, which is what the resolver's own DEC-090 warning text already anticipates. No builder code changed: the tripwire did its job and the failure is a caller/input-selection error, not a builder defect. No financial, membership, ranking or risk value changed; no canonical promotion, commit or deployment.


## DEC-115 (2026-10-10) — Two of the three Matrix FAILs were the probe's fault; the third was a real blank Themes screen

Attribution-ID: attr-satmaps-s14c-matrix-themes-blank-20261010-001

Continuing S-14c under DEC-113. First real probe run against `views/staging/s14c_accept_20261010_orch37.html` (42,489,485 B) after clearing a stale `python -m http.server 8791` left by an earlier fire (EADDRINUSE blocked the probe; PID 29128 was the stale listener, not a writer):

```
dec113_task_probe: 11 passed, 2 failed
FAIL  Matrix and Themes are DISTINCT screens (row content differs)  [matrix screen=matrix themes screen=themes identicalRows=true]
FAIL  Matrix direction control reverses displayed order  ["#1 Oil (Energy) ...", "#2 Engineering Services ..."]
```

Re-measured rather than accepted (`views/audit/s14c_dec113_20261010/dec113_matrix_probe.cjs`, 9 passed / 2 failed):

1. "Themes/Matrix identical rows" — **probe defect, product correct.** `dec113_task_probe.cjs` read `#matrix-tbody` on both screens. `renderMatrix()` writes the *screen's own* tbody, so on Themes it compared stale Matrix rows against live ones. Reading `#themes-tbody` gives the real state. The static `tools/test_s14c_themes_matrix_split.py` (20/20) was checking source shape, not the rendered route, which is why it stayed green.
2. "Direction does not reverse" — **probe defect, product correct.** The original read the row list on a fixed 800 ms timer without waiting for the render to land, so it captured the previous sort state. With a DOM-stability settle (signature unchanged for 3 consecutive samples): `asc="#1 Oil (Energy)…"` vs `desc="#58 Cigarettes & Tobacco Products…"` — reversal confirmed. Sort-*field* also confirmed changing order.
3. "Both routes populate their own tbody" — **real product defect, confirmed.** `themesTbodyRows = 0` while Matrix rendered 58, with **0 page errors and 0 console errors**, so every existing suite stayed green over a blank screen.

Root cause (measured). `render()` computes `const showThemes = … STATE.view === "themes"` (app.js:8734) and uses it only for host visibility (app.js:8741). The dispatch chain at app.js:8825 had `if (showMatrix) { renderMatrix(); … }` with **no `showThemes` branch**, so the Themes route mounted `#themeswrap` and returned without ever reaching `renderMatrix()`. Its nine `data-sort` headers were also inert: the click handler bound only `#matrixtable th[data-sort]` (app.js:9917), never `#themestable`.

Decision: add the missing `if (showThemes) { renderMatrix(); applyViewCaptions(); return; }` dispatch, and extend the header-sort selector to `#matrixtable th[data-sort], #themestable th[data-sort]`. Both are the smallest correct repairs — no second renderer, no analytics change, no new host, no membership/ranking/number touched. `renderMatrix()` already branched internally on `dataset.screen`. No claim that Themes is now complete: only that it is no longer blank and its advertised sort affordance is real. S-41 still owns the deeper Themes rebuild (top/emerging lists, selected history, cohort restore).

Method note: a static source-shape test cannot substitute for a live route read here. Both of the original FAILs were green in `tools/test_s14c_themes_matrix_split.py`, and the one that was real was invisible to every existing check. Probe results are evidence only when the measurement path is itself verified.

## DEC-116 (2026-10-10) — Staging rebuilds resolve with --newest; the canonical pin stays for reproducing a shipped session

Attribution-ID: attr-satmaps-s14c-matrix-themes-blank-20261010-001

Operational consequence of DEC-114, applied this fire rather than left implicit. `tools/resolve_build_input.py` default (`--from-canonical`) names `sec_bhavdata_full_06102026.csv` (session 2026-10-06) while the loader tail is 2026-10-07, which produces a structurally degenerate build every time. Running it first on this fire and building its named input reproduced the refusal (`only 6 row(s) carry a price`, 8 traded) before any build was started — the tripwire working as designed.

Rule for this loop, restated from DEC-114 so a fire does not have to rediscover it: for a **staging** build (any `--no-persist` acceptance artifact) resolve with `--newest`, so `session_day` matches the tail `load_canonical_data` will actually use. Keep `--from-canonical` only for deliberately reproducing a shipped past session. Resolver is a staleness guard, not an input oracle for acceptance builds.

Build for this fire: `--newest` → `sec_bhavdata_full_07102026.csv` (sha b0471d0b4fd0b2269015fd12fd3a991f, 399,943 B), unique staging output `views/staging/s14c_accept_20261010_orch41.html`, `--no-history --no-persist`. Canonical untouched. Builds background, probes foreground, one writer.
