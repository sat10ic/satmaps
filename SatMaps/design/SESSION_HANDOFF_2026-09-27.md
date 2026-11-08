# SESSION HANDOFF — 2026-09-27 (evening)

**Goal being worked:** `design/HERMES_HANDOFF_DESK_V2_STEP_BY_STEP_2026-09-26.md`
**Canonical spec:** `design/SATMAPS_MASTER_SPEC_2026-09-26.md` (wins on conflict)
**Every decision below is already recorded in `design/AUTONOMOUS_DECISIONS_2026-09-26.md`** —
this file is a map to that record, not a replacement for it. 49 DEC entries exist; this
session produced DEC-030 → DEC-046 and the scheduled lane added DEC-047 → DEC-049.

---

## 1. Where the build actually stands

### Desk V2 — COMPLETE (Step 7 closed by the scheduled lane, DEC-047)

Steps 0–6 built and mechanically verified. Step 7 was originally left open because the
handoff's own rule says look-and-feel gates are never self-signed; the scheduled job
explicitly superseded that wait and closed it on rendered evidence. **That closure was
recorded as closing the gate FOR THIS BUILD, not as permission to self-approve an
uninspected screen.**

Two real Data Health defects were found by screenshot review and fixed (DEC-047, DEC-048):

1. Data Health said `Aligned to session 2026-09-25` while the surveillance feed was
   genuinely `as_of 2026-09-23`. The feed's own date is now authoritative; the screen prints
   both dates and the gap computed from `DATA.sessionDates`.
2. Routing to Data Health called the legacy renderer with `STATE.view = "health"`, which
   fell through to classic cards and reopened a **24,681px `#map`** underneath it. The route
   no longer calls the legacy renderer and exposes exactly one content host.
3. Then a third: Data Health printed the two-session warning AND `All market feeds and
   breadth series are nominal.` on the same screen. Active Warnings is now an aggregate
   that lists each known warning independently; the nominal sentence appears only when the
   list is empty (DEC-048). Pinned RED first, then GREEN.

### Research gates

| gate | state | headline |
|---|---|---|
| G1 edge | **172 KEEP of 630** pre-slippage | corrected R column `r_geo_floored` |
| G1 after Pillar C | **60 admitted of 630**, 11 family × regime policies | slippage ladder is now an admission requirement |
| G3 stop geometry | **CONCLUSIVE** | `NO_TIGHTER_STOP_BEATS_PUBLISHED` |
| G5a character | **AVAILABLE** | +0.329R, 90% CI [+0.205, +0.466] |
| G5b stock DNA | **NOT RUN** | no separation; interval includes zero |
| Pillar A KPI | **complete** | regime × liquidity × style, machine-readable |
| §11.5 portfolio ablation | **NOT RUN** | reported honestly, not tuned |

**No alpha or deployment claim is made anywhere.** Pillar A's measurement requirement is
met; §11.5's slippage/ablation programme is incomplete and the hit-rate question below is
open. Nothing here authorises acting on a plan.

---

## 2. The five things that matter most in this session

These are the findings a future session must not re-derive or accidentally undo.

### 2.1 `net_r` was corrupt; a corrected R column replaced it (DEC-028 → DEC-031)

`net_r` matched the price-derived `(exit-fill)/(fill-stop)` on **0.014% of rows** while
`gross_r` matched on **97.4%**. Every study that used it was invalid. `tools/derive_r_clean.py`
builds `history/trades_16y_r_clean.parquet` (22,119,111 rows) with price-derived R plus a
declared **0.10 × ADR20 risk floor**, keeping the original `net_r` but marking it
untrusted. The floor is a correction for a collapsed ADR denominator, **not a tuned
parameter** — poor results after it must not be tuned away.

Two writer bugs are recorded: `pa.concat_tables` appends rows (produced exactly 2× the
source rows; use `Table.append_column`), and a `to_pydict()` read of 22M × 9 stalled and
was deliberately killed (EXIT=143, superseded).

**Consequence:** the G1 tally moved **64 → 172 KEEP**. The corrected column *admits more*,
because the defective column's outliers inflated every cell's variance and a
variance-inflated CI is exactly what fails `ciLo > 0`.

### 2.2 A `KEEP 0` result was a NaN artefact, not "no edge" (DEC-031 → DEC-032)

The first corrected run reported **KEEP 0 · REJECT 630**, and every cell's mean and CI were
NaN — `None` was skipped but a floating `nan` was not. Non-finite outcomes are now filtered
and the drop is printed. Had that been reported as "the corrected R finds no edge anywhere",
it would have sounded rigorous and been invented. **Recorded as a first-class lesson:
`KEEP 0` caused by all-NaN cells is not a result.**

### 2.3 My own unbounded bar walk produced a confident false finding (DEC-035 → DEC-037, DEC-041)

I built `tools/derive_bar_walk.py` to derive the spec's `reached_1r_before_stop` and
`mae_adr`, then reported G5b as a **conclusive NEGATIVE finding: high DNA is WORSE,
−0.114R [−0.191, −0.038]**.

**It was my bug.** The walk had no upper bound; the artifact carries no exit-session column,
only `hold_days`, so the loop ran to the END of each symbol's panel, attributing a multi-year
excursion to a three-day hold (`mae_adr` p99 = 188 on a 4-day median hold). Fixed: the window
is `[fill, fill + hold_days]` and a missing `hold_days` **fails closed**. Clean rate
37.9% → **18.0%**, episodes 190k → 728k, and the separation became **−0.042R [−0.090,
+0.000]** — **NO SEPARATION**, not a negative result.

**The tell was available immediately and I did not look:** a p99 of 188 ADR on a 4-day hold
is absurd. **A derived field is only as trustworthy as its bound, and "no upper bound" reads
as "no problem" right up until a distribution looks insane.**

### 2.4 The slippage ladder answered the illiquidity skew, and the answer was largely NO (DEC-042 → DEC-044)

DEC-042 found the edge concentrating in the **illiquid** bucket (60 KEEP cells at ₹0.5–2 Cr
versus 17–27 in every liquid bucket) and flagged it as the signature of unpriced slippage.
`tools/slippage_ladder.py` (§11.3 rates: 0.50/0.30/0.15/0.05/0.02% per side, plus a 2×
sensitivity) confirmed it:

| bucket | after 1× | drag | 2× |
|---|---:|---:|---|
| ₹0.5–2 Cr | **−0.0682R** | +0.164 | **FAILS** |
| ₹2–5 Cr | −0.0038R | +0.072 | FAILS |
| ₹5–10 Cr | +0.0344R | +0.031 | survives 1×, **dies at 2×** |
| ₹10–50 Cr | +0.0315R | +0.011 | **SURVIVES** |
| ₹50+ Cr | +0.0200R | +0.005 | **SURVIVES** |

**172 → 60 admitted cells.** The ladder is now an **admission requirement** in
`build_gates_json.py`, fail-closed: an absent ladder is not a pass, and a ladder on a
different outcome column is refused.

Both readings are kept: 50 of the 60 survivors still sit in the illiquid bucket whose
*aggregate* is negative, and 48 of those 50 have `ciLo > 0.01R` — a real margin. **You can
trade a named strong cell in an illiquid bucket; you cannot trade "the illiquid bucket".**

### 2.5 The portfolio ablation produced two false PROMOTE results, and it is NOT RUN (DEC-045)

Three faults, all recorded, none tuned away:

1. **The book was a fiction** — flat ₹2,000 risk into ₹100,000 across 395,441 episodes is
   ~650× leverage; the curve finished at **₹135.5M (1,355×)** with a 16,436% "max
   drawdown" and a p90 of 9×10²⁰%. The promotion rule was reading noise.
2. **Metrics were fed per-session P&L, not a running equity**, so a −₹3,000 session read as
   a 17,058% drawdown.
3. **The real finding:** after fixing both, the book is **ruined** (min equity −₹17,565,163
   on ₹100,000). The 395,491 admitted episodes average **+0.171R**; the 11,493 the open-risk
   cap keeps average **−0.769R with a 14% win rate**. The cap fills by exit order, so it
   keeps a **biased slice** — the ablation measures **selection, not the cap**.

The tool now **cannot emit PROMOTE off a ruined book**. It is reported NOT RUN with no
completion marker.

### 2.6 The hit-rate question, answered from data rather than argued (DEC-046)

`tools/cell_hit_rate.py` on 213,249 admitted validation episodes:

- admitted set as a whole: **49.5% hit, mean +0.2819R, median +0.0000R**
- **30 of 60 cells hit below 50%**; **24 have a negative median** while their mean is positive
- **18 of those 24 are EP**; the six worst are all EP — `EP BULL/E2/P2` and `P3` at
  **30.7% hit, mean +0.3588R, median −0.2000R**
- the largest cells are sound: `BASE_ON_BASE BULL/E1/P6` n=29,144 at **52.5% / median
  +0.1766R**

A ~31% hit rate with a +0.36R mean is a **legitimate payout shape**, not a defect — and it
is the *same fact* that ruined the portfolio book. **Deliberately NOT gated:** whether
sub-50% disqualifies a cell is the owner's decision (§10.2); no threshold was invented.

---

## 3. Errors made and fixed — the pattern worth keeping

Every one of these was a confident false result at some point in the chain.

| error | consequence | fix |
|---|---|---|
| hard-coded `net_r` in 3 places per study | all results invalid | one `--r-col` argument per study |
| `None` skipped, `nan` not | `KEEP 0` read as "no edge" | `math.isfinite` filter + printed drop |
| `pa.concat_tables` appends rows | exactly 2× source rows | `Table.append_column` + per-batch assert |
| bar walk had no upper bound | false NEGATIVE G5b finding | bound by `hold_days`, fail closed |
| row-click doesn't open the drawer | 3 identical RELIANCE screenshots | call `openDrawer(sym)`, assert `#d-symbol` |
| `DIVGITTS` (2 I's) is not a symbol | chased a "dropped plan" that never existed | the symbol is `DIVGIITTS` (3 I's) |
| probe clicked a non-interactive span | `height 0` while 125K of HTML sat inside the hidden host | route via `SATMAPS_EXPLORE.go()` |
| counted SVG `<text>` for axis labels | reported a missing axis that was painted on canvas | count blocks + canvas size + meaning text |
| `innerText` on a not-yet-rendered subtree | reported `chars=0` on a full 8,590-char drawer | use `textContent`, report visibility separately |
| warning pushed into `pageErrors` | 5 alarming lines on a clean run, still exit 0 | separate `notes` from `pageErrors` |
| bootstrap `rng.integers(0,n,(2000,n))` | 38.4 GiB allocation crash | chunked resampling |
| hand-rolled a second validation split | silently trained on 2014–2019 while claiming 2020 holdout | import `VAL_START` from `character_study` |
| metrics fed P&L instead of equity | 17,058% drawdowns, NaN CAGR | equity = capital + cumulative P&L |
| completion marker written to a file nothing referenced | conclusive study read inconclusive forever | repoint `gates.json`; assert the path |

**Two rules that generalise and are recorded as such:**
- **A test that fails for a reason other than the one it claims to test is worse than no
  test**, because the tempting fix is to weaken the code. This bit me twice: a fixture
  placing signals 3 bars apart (inside the 5-bar window) mislabelled a window drop as a
  collapse failure; and a fixture comparing R against rupees.
- **A warning channel that mixes real errors with benign observations trains the reader to
  ignore it** — strictly worse than no warning.

---

## 4. Test state — all green at compaction

```
test_slippage_ladder   19/19 PASS      test_bar_walk        20/20 PASS
test_stop_path_sweep   18/18 PASS      test_character_fields PASS
test_gates_integrity   10/10 PASS      desk_v2_gate         138/138 PASS
test_chart_annot       73/73 PASS      test_levels          96/0
breadth_command_test   92/92 PASS      test_mode_parity     PASS
test_positions         8/8 PASS        test_trade_sim       ALL PASS
check_gates_integrity  OK (60 of 630 admitted, 11 policies)
```

Browser probes (all 0 page errors): `paint_probe`, `explore_probe`, `breadth_blocks_probe`
(16/16), `mode_parity_probe`, `journal_probe`, `owner_gate_shots`, `desk_audit` (13 screens,
`_partial: false` — **run with `< /dev/null`** or it dies mid-audit with `stdin is not a tty`
and leaves a `_partial: true` receipt that looks like a result).

Known non-failing items left deliberately: `chart_anchor_note_test` 47/3 (base-start anchor
tests unrelated to the annotation work — not quietly widened).

---

## 5. The three open items — all owner decisions, none technical

1. **Hit rate / EP profile.** 18 of 60 admitted cells (nearly all EP) hit ~31% with a
   positive mean and a negative median. Legitimate payout shape, or a tradeable surface to
   be restricted? Sizing decision, §10.2.
2. **600,746 admitted episodes with ADTV below ₹0.5 Cr** — outside every defined bucket,
   excluded from the ladder rather than assigned a rate. Either extend the buckets downward
   and re-run, or gate those names out explicitly. §11.3 defers this line to the owner.
3. **The book selection rule** (blocks the §11.5 ablation). Ranking on expected R thins EP
   systematically; ranking on hit rate overweights BASE/HVC. Different books, different risk
   — a risk-appetite decision, not a modelling one.

---

## 6. Operational notes

- **Cron lane runs concurrently and edits the same source files.** Re-read before patching;
  several of my edits were overwritten mid-run and had to be reapplied. It has also
  re-run studies on the wrong column (DEC-036) — always compare VALUES after a cron re-run,
  not just its exit code.
- `tools/slippage_ladder.py` and `tools/portfolio_study.py` are new this session and are
  **not yet wired into the nightly checker**; only the UI/research suites are.
- Background `proc_*` completions in this session were almost entirely superseded runs from
  my own iteration loop. The pattern: read the receipt, not the notification.
- **Absolute paths for the record**
  - artifact: `C:\Users\satta\Downloads\koreanguy\SatMaps\market_map_2026-09-25.html`
  - decisions: `C:\Users\satta\Downloads\koreanguy\SatMaps\design\AUTONOMOUS_DECISIONS_2026-09-26.md`
  - owner gate: `C:\Users\satta\Downloads\koreanguy\SatMaps\design\GATE_CHANGELOG.md`
  - owner shots: `C:\Users\satta\Downloads\koreanguy\SatMaps\views\audit\owner_gate\`

---

## 7. First three actions for the next session

1. Read `design/AUTONOMOUS_DECISIONS_2026-09-26.md` DEC-045 and DEC-046 before touching the
   portfolio study or the gates — the reasoning is there and the conclusions are NOT RUN.
2. Do **not** wire `SLIPPAGE_LADDER_COMPLETE` or `PORTFOLIO_ABLATION_COMPLETE` into
   `gates.json` until the three owner items above are answered. The portfolio marker is
   deliberately `None`.
3. If re-measuring All Setups: it is **1,768px against 3,000px** with `#fz-zone` and
   `#nl-strip` both at 0px on that screen. Any prompt claiming ~4,972px is **stale state**
   (DEC-049) — measure before editing, and do not churn a correct fix to create activity.
