# Research Study — Shortlisted Papers vs the Current Tool — 2026-09-21

**Scope:** the 3 shortlisted papers from `design/RESEARCH_SHORTLIST_20260921.md`, studied against the
current tool: what mechanism each states, what we already have (file-level evidence), and an honest
benefit verdict. Notes: `design/research_notes/RS_{survivorship,retailagent,honesteval}.md` (agent-written,
transcript-backed).

**Evidence discipline:** paper claims = full-body reads by three read-only research agents (live
transcripts: `hermes/cache/delegation/live/deleg_1256e4ac/*`); tool claims = file paths + quoted strings;
the orchestrator independently re-verified every load-bearing claim (verification log at the bottom).
Zero fabrication: unresolved items are marked as such.

---

## 1. arXiv:2603.19380 — Survivorship Bias in NIFTY Smallcap 250 (2016–2025)

### What the paper actually does
Reconstructs historical index membership for 39 quarter-ends from NSE bhavcopy:
`MktCapProxy = Close × TotalTradedQty`, rank desc, ranks 151–400 = that quarter's constituent set
(§3.2.4). Equal-weight daily-rebalanced portfolios: current survivors vs all ever-members.
Measured: **+4.94pp/yr overstated return (23.3%), +0.097 Sharpe (9.1%)**, turnover 82.5%
(delisted 16.1% / graduated 33.1% / demoted 33.2%). Its own limits (§5.5): proxy vs free-float,
unvalidatable historical accuracy (85–90% estimated; only the current list is checkable = 100%),
corporate actions unadjusted, and — critical — **value-weighting flips the bias sign (−2.01pp)**: the
magnitude is not transferable, only the mechanism.

### What the tool has (verified)
- Disclosure copy exists and is honest but unquantified: `rts_data.js` `source_disclosure` / `universe.disclosure`
  (emitted at `tools/build_rts_data.py:673`): *"THIS IS NOT A POINT-IN-TIME UNIVERSE… survivorship-shaped by
  construction…"* — substring is asserted by `design/desk_v2/tests/test_v2_structure.cjs` (~L579), so any
  edit must keep it.
- Practice PIT bundle = **dating-only PIT, not survivor-free membership** — its own exclusion reason says
  so verbatim; `verify_practice_pit_bundle.py` proves forward-leakage only (156 checks, 0 leaks).
- Store universe is **entry-only**: snapshots 129 sessions, 23 cols, no mcap/shares column;
  first→last session: **0 departures / 84 newcomers** (orchestrator-verified).
- Data for the paper's method largely exists: bhavcopy 4,048 files (2010-06→2026-09, EQ series retained
  after universe exit — VIJIFIN last EQ bar **2026-03-18**, trades as BE by 2026-09-18, still served by the
  2026-09-18 store; orchestrator-verified). Working DuckDB reader already in `tools/base_calibration_study.py`.
- Missing: ISIN column (symbol-level tracking only), no NSE constituent lists (external validation of any
  reconstruction is **impossible** here), no shares/float store (float_cohort.json = 31 names).

### Benefit verdict — PARTIAL
1. **Citation fold-in: REAL and cheap.** One copy edit at `build_rts_data.py:673` + the v2 coach/strip
   consumers, adding the measured numbers with an explicit "external study, different universe
   (NIFTY Smallcap 250)" label — never implying our cohort is PIT. Effort: 1 edit + 1 test string.
2. **R2/V00D survivor-free membership: ~80–85% supported, medium effort, one hard caveat** — we can build
   per-session membership by traded-value ranking, but we have nothing to validate it against; the paper's
   85–90% would be inherited as an *assumption*, declared as such. Do not sell it as a validated reconstruction.
3. **Rhetorical-only if**: numbers appear near cohort copy unlabeled, or R2 is oversold.

---

## 2. arXiv:2608.28399 — RetailAgent: Structured Adverse Timing (LLM long/flat policies)

### What the paper actually does
An LLM chooses long/flat on anonymized intraday paths (239-min grid, 23 decisions at 10-min).
Measure = within-stock-day **exposure-matched timing** (Eq. 1): `A = Σ (p_t − p̄) · r_t` — the centered
covariance of position vs next-interval return. Eq. 2: long-only return = passive exposure + timing, so
*positive return can coexist with adverse timing*. Result: **14/14 configurations negative** (text 10m
−45.7bps, n=13,710); the **shuffle control** (−3.5/−8.7 vs −45.7, long fraction preserved) shows the signal
is sequential alignment. The memory arm (self-authored memories raise persistence, −62.8→−74.1bps) is
**weak**: overlapping CIs, non-monotone sweep, no holdout — cite it only with that caveat.
It studies LLM policies, not humans (§3.3).

### What the tool has (verified)
- Decision records (`design/desk_v2/desk_v2.js` ~L165–246): `{command, symbol, reason, planType, trigger,
  invalidation, hypothetical…}` with `reward:null, score:null` — **no timestamp/duration field exists**
  (the SPEC R5 "task time" mandate has no carrier yet).
- Reveals (practice bundle): 1/3/5-**session** forward returns; 256/384 candidate-days carry ret_5s.
- **No intraday data**: `rts_intraday.js` is declared synthetic — the paper's measure is **not portable**
  (one decision per session, no p̄ to remove; the paper's own A.5 says the means characterize the
  *switching subset*).
- Rubric mandate exists (SPEC R5: "record decision error and task time separately") but **zero
  implementation** (grep = 0 code hits); `tests/test_practice_pit.cjs` (required by acceptance) still absent
  — practice node not yet built.
- **Self-memory leak vector found**: `views/candidate.js` own-record render (~L1166, in-flux file) shows the
  user's own prior decisions beside the decision form; Desk and Practice share `state.records`. No other
  feedback path exists (search = clean).

### Benefit verdict — PARTIAL (reframed)
1. **Design validation: REAL, with a citation limit.** 14/14 negative timing + shuffle control is the
   empirical backbone for the no-streak / no-P&L / no-urgency doctrine (SPEC L33/L175/L212). Do not cite
   the memory half as validated.
2. **Timing diagnostic: reframe before building.** Minimal honest version = **cohort entry-condition
   baseline** (e.g. "entries after a ≥3-session up-run vs the cohort baseline"), decision-error lane, never
   a reward. Reproduced on our own reveal data (orchestrator re-run): run≥3 (n=66) mean +2.39pp vs rest
   (n=190) +4.75pp, diff **−2.37pp, Welch t=−1.84 (p≈0.066)** — directionally consistent, not significant
   at n=66/190. σ(ret_5s) ≈ 8.3–9.0pp → sample floors: **~550–630 decisions for a 1pp read, ~140–160 for
   2pp, ~60–70 for 3pp**. So per-session or per-user lines are noise; the surface is cohort-level and must
   abstain ("fewer than N scored decisions") below the floor. Requires a new node (no rubric carrier exists).
3. **No-self-memory guard: REAL, cheap, do it with the practice node** — suppress the own-record list in
   practice pre-reveal + assert absence; add a test that records are never passed into a practice view model.

---

## 3. arXiv:2608.27734 — What survives honest evaluation? (leakage-safe, search-aware)

### What the paper actually does
Two corrections made structural: (1) registry-validated tools make look-ahead **inexpressible**
(server-side validation, rejects plans rather than repairing); (2) a **trial ledger records every distinct
evaluation** and deflates all reported performance by that count (DSR threshold + PBO/CSCV whose column
count "equals the trial count by an enforced invariant"). Results: N=102 agent search — best design Sharpe
climbs −0.07→1.69 while the threshold chases to 1.21, **DSR 0.86 < 0.95**, held-out collapses (eval SR 0.18);
and the load-bearing exhibit: a leaky oracle (design SR 34.7) **survives DSR + PBO (DSR = 1.00)** — statistical
correction cannot catch leakage; structural guards are not redundant. Corollary §4.5: at N=1 the threshold
collapses — pre-registered single hypotheses face almost no deflation.

### What the tool has (verified)
- `tools/experiment_ledger.py` + `design/data/experiment_ledger.json`: **34 entries** (21 seed / 6 promotion /
  5 annotation / 2 invalidated), hash-chained, self-tested. **Zero hits for trial/deflation/PBO/DSR/variant/
  intensity** anywhere — no search-intensity field exists (orchestrator-verified).
- 6 `design/PROTOCOL_*.md` files; **5 of 7 outcome studies predeclared** with literal search spaces
  (fixed bands/arms — N small by construction, so deflation math would flip no verdict).
- **Actual defect: 2 studies are undeclared** — `base_calibration_study.py` (no protocol; ~22 reported
  slices from one scan, output truncated to 100 rows, no ledger entry) and `run_calibration.py` (no
  protocol; 6 families × 8 cohorts ≈ 48 cells). A selected cell can read as *the* result.
- Structural guards are real and enforced in-tree (frozen store, fail-closed fixtures, availability-time row
  exclusion, cohort identity checks, hash-chained ledger, production gate, protocol freezes, declared
  display-only exclusions, stop conditions) — but **undocumented as a set**.

### Benefit verdict — mixed, mostly cheap
1. **Full DSR/PBO machinery: do NOT build (net-negative).** No Sharpe substrate (our currency is band
   win-rate at n≥30), no candidate matrix, zero verdict flips at our N — and the paper's own lesson is that
   the statistical half is not the load-bearing one.
2. **Trial-accounting amendment: PARTIAL (real, small).** Add a `search:{cells_reported, arms, bands,
   thresholds_scanned, predeclared_ref}` block to the existing *annotation* event (never re-seed — that
   breaks the hash chain), plus a validate-warning when a promoted entry carries no search block, plus the
   rule: *any study reporting >1 slice must name its count in a predeclared protocol*. Effort ~1–2h.
3. **Structural-guard inventory: REAL — best value per hour (~1–2h).** One page listing the 12 guards with
   path:line + failure mode prevented + the §6.1/§7 citation for why structural guards are load-bearing.
   Lives at `design/STRUCTURAL_GUARD_INVENTORY_20260921.md`, linked from the shortlist.

---

## Ranked actions
| # | Action | Effort | Trigger |
|---|--------|--------|---------|
| 1 | Structural-guard inventory doc (paper #3) | ~1–2h | now / next queue slot |
| 2 | No-self-memory guard + test (paper #2) | small | with the practice node |
| 3 | Survivorship citation fold-in (paper #1) | 1 edit + 1 test string | when copy is next touched |
| 4 | Ledger search-block annotation + multi-slice protocol rule (paper #3) | ~1–2h | next ledger touch |
| 5 | Practice cohort-baseline diagnostic, floor-gated, decision-error lane (paper #2) | moderate | with the practice node |
| 6 | R2/V00D survivor-free membership spike (paper #1) | medium | roadmap slot; declare validation gap |

## Verification log (orchestrator re-checks, 2026-09-21)
- Disclosure text + emission site: confirmed verbatim (`rts_data.js`; `build_rts_data.py:673`).
- Snapshots: 129 sessions, 23 cols, no mcap/shares/float column; **0 departures / 84 newcomers** first→last.
- VIJIFIN: last EQ bar 2026-03-18 → BE to 2026-09-18; still in final snapshot; present in cohort families.
- `desk_v2.js`: decision/plan/reveal record shapes + `reward:null/score:null` confirmed (eval line numbers
  drift with in-flux edits: own-record render now ~L1166, agent reported ~L1157).
- `test_practice_pit.cjs` absent; `test_v2_e2e.cjs` exists (parallel candidate-workspace agent).
- Ledger: 34 entries, event mix 21/6/5/2; trial-accounting keywords = 0 hits.
- Protocols: 6 files on disk; `base_calibration_study.py` and `run_calibration.py` contain no PROTOCOL ref.
- ret_5s baseline probe reproduced independently: n=66/190, diff −2.37pp, Welch t=−1.84 (σ≈8.98 raw; floors
  computed at σ∈[8.3, 9.0]).

## Corrections applied to the shortlist
1. Paper #2 line "computable from PIT bundles + reveals" → narrowed to the cohort entry-condition baseline;
   the exposure-matched measure is not portable (one decision/session, no intraday path).
2. Paper #2 memory half → citation limit recorded (overlapping CIs, non-monotone; cite only the 14/14 +
   shuffle control).
3. Paper #1 → R2 caveat recorded (no constituent list to validate against; declare the assumption).
