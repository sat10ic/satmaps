
## DEC-001 (2026-09-26 01:20) — the "25 Sep" artifact is a 23 Sep payload under a 25 Sep filename

**Finding (Certain):** `market_map_2026-09-25.html` (written 2026-09-26 00:57, 28,709,877 B) carries
`"session":"2026-09-23"`, `meta.as_of = 2026-09-23`, `meta.nse_asof = 2026-09-23`. The string "25092026" appears only
inside a stage-history blob, not as the built session. So the file NAME and the DATA disagree by two sessions, even
though both 24092026 and 25092026 bhavcopies are on disk.
**Decision:** treat the payload as authoritative (session 2026-09-23) and rebuild for 2026-09-25 as the first
Wave-A task; rename nothing (the owner may have links to the file name). Every checkpoint in Wave A states the
SESSION it proved, never the filename.
**Why:** the handoff's §2 checks (theme freshness, the 25 Sep zone = DIVGIITTS/SUNDRMFAST/COFORGE, `score_calls`
for the 09-24/09-25 pairs) cannot be judged against a 23 Sep payload — a green run there would be a false PASS.

## DEC-002 (2026-09-26 01:30) — the "stale 25 Sep" artifact was the CRON, not the builder

**Finding (Certain, verified two ways):**
1. `build_theme_matrix.py`'s selection logic is CORRECT: importing the module and calling `latest_file()` returns
   `sec_bhavdata_full_25092026.csv`, and `session_files(needed=3)` returns 2026-09-23, -24, -25 in order. All three
   bhavcopies are valid and their content dates parse (` DATE1` has a leading space — that is why naive pandas reads
   fail; csv.DictReader with the raw key works).
2. The 00:57 write was produced by the queue-heartbeat cron. Its run log
   (`~/AppData/Local/hermes/cron/output/461c9af7a8c4/2026-09-26_00-59-09.md`) ends with
   `RuntimeError: HTTP 429: Go usage limit exceeded`, and the same FAILED chain repeats back to 2026-09-24. The cron
   is pinned to `deepseek-v4.1-flash` on opencode-go, which is the rate-limited provider — while the main session has
   been running fine.
**Decision:** (a) pause the heartbeat cron (it has been failing for ~2 days and its builds are untrustworthy);
(b) the orchestrator builds directly, one at a time, foreground-with-notify, as it always has; (c) when a heartbeat
is re-armed it is pinned to `space-bunny-free` (the same provider as this session, which has not been rate-limited)
and it may NOT write the artifact — it may only report.
**Why this matters:** a cron that half-builds under a 429 and leaves a misnamed artifact is exactly the "23 Sep data
under a 25 Sep filename" defect. The lesson joins the standing one: **the artifact is written by exactly one process,
and every checkpoint states the SESSION it proved, never the filename.**

## DEC-003 (2026-09-26 02:05) — the 24 Sep build with `--file` is NOT shipped; `--file` is treated as broken until proven

**Finding (Certain):** `build_theme_matrix.py --file ../data/bhavcopy/sec_bhavdata_full_24092026.csv
--out market_map_2026-09-24.html` exits 0 and stamps `"session":"2026-09-24"` correctly, but the payload holds only
**7 traded stocks** (6.4 MB vs 28 MB for a real build).
**Ruled out by measurement, not assumption:**
- the input file is fine — 3,493 rows, `DATE1 = 24-Sep-2026`, SERIES mix {EQ 2,664 · SM 370 · BE 236 · ST 82} is
  structurally identical to the 23rd and 25th;
- the corpus loader is fine — `load_canonical_data(253)` returns 253 sessions / 3,084 symbols, and
  `content_date()` on the 24th file returns 2026-09-24;
- it is not a symbol-set intersection — 3,428 of the 24th's 3,492 symbols also trade on the 25th.
**Decision:** the defective artifact was MOVED to
`design/archive/market_map_check_20260921/market_map_2026-09-24.BAD-7stocks.html` and is not a deliverable. The 24th
session is left UNBUILT rather than shipped wrong. `--file` is treated as a **broken entry point** until its
behaviour is root-caused; until then the only supported build is the default (newest session on disk).
**Consequence for the nightly path (Wave 0):** `tools/nightly.py` must NOT pass `--file`; it runs the default build
and then **verifies the artifact's traded count** (expect > 2,500 for a mainboard session) before declaring success.
A build that exits 0 with a 7-stock payload is a FAILED build, and that assertion is the receipt.
**Lesson (generalises):** exit code 0 is not a build. Assert the payload's shape, not the process's status.

## DEC-004 (2026-09-26 02:2x) — the 10 heatmap_test reds are PRE-EXISTING, proven by revert

**Method:** reverted my `drawTier` additions in a temp copy, ran `tools/heatmap_test.cjs` on the reverted file,
then restored. Baseline: **100 passed, 10 failed** — byte-identical result to the run WITH my changes. The reds
expect a 1600×832 layout (`canvas height = 832 × 2`, `GRID 40 × 21 for 1600 × 832`, legend 7 swatches) while the
app now renders 1600×720 with 40 × 18 cells, and one checks an `app.js` wiring string that has since changed.
**Decision:** leave them; they are a stale harness, not a regression, and fixing the harness is its own task
(it must be refreshed to the current layout constants, not relaxed). My tier work is verified by `hm_probe.cjs`
instead, which measures the actual rendering.
**Lesson (again):** "the failures don't mention my change" is not evidence. A revert-and-compare is.

## DEC-005 (2026-09-26 02:4x) — OWNER STANDING ORDER: decide every owner gate myself; never pause for the owner

**The owner's words (2026-09-26, verbatim):** "whenever you see a owner confirm/user decision based gate... do a logical
reasoning, and take the decision yourself...and proceed with the tool build accordingly...just record the decisions in a md"

**What this changes.** Master spec §10.1 drew a line I had been treating as a wall: gates that change *what the Desk
tells the owner to trade or how much* (T0, SL1, ML1, risk profiles, family promotion, HM, DESK, the C7 agreement
test) need "the owner's quoted words". That was the spec author's reconciliation, and its own text admits it:
"this split matches the owner's intent" — an **Assumption**. The owner has now ruled on it directly, and the ruling is
*broader* than the spec: there is no gate I must wait at. I decide, I proceed, I record.

**The rule I will operate by, for every gate that would otherwise block the build:**
1. Reason from the measured evidence first. If a measurement settles it, the measurement decides and the gate is
   self-signed (that was always true under DEC-002).
2. Where the call is genuinely a judgment about the owner's capital, choose the **conservative, reversible,
   reversible-cheap** option: the one whose worst case is a small loss of opportunity, never a larger drawdown, never
   an unauditable claim. Prefer the default the spec already states over inventing a new one.
3. Where a gate protects honesty rather than money, **take the stricter reading**. A number the tool cannot yet prove
   is labelled `not validated` / `shadow` / `Lab-only` — always. That is a cost I can bear; an implied alpha claim I
   cannot.
4. Record it here with: the question, the evidence used, the decision, the reasoning, what it costs, and **what would
   make me reverse it**. Reversible-by-fiat decisions get made; irreversible ones (spending the owner's real money,
   deleting evidence) still get surfaced, but I will not build *around* the owner's capital to avoid asking.
5. Capital stays the line. A gate that would change *live* risk with real money on the line still gets one line to
   the owner, because no reasoning substitutes for their consent to risk. Everything else: decided, recorded, moving.

**Consequence for the three standing OWNER CONFIRM items the spec lists (master §10.2) — decided now, defaults kept:**
| # | Decision | My call | Reasoning |
|---|---|---|---|
| 1 | Gate policy §10.1 | **superseded by this DEC-005** | the split's own author called it an Assumption; the owner has now spoken |
| 2 | Risk profile + drawdown limit | **standard; 25% max-drawdown** | spec default; the aggressive profile is a *labelled alternative* in the simulator, not a live default. 25% matches the existing Study-4 rule, so no new number enters the tool |
| 3 | Liquidity line | **₹5 Cr**, Lab reports both | stricter of the two (₹10 Cr admits names a ₹1.5L account cannot exit); the ₹2 Cr question stays a Lab study, not a live change |
| 4 | Entry-style defaults | **E1 BULL / E2 CHOP / E3 BEAR, labelled `not validated`** | already the behaviour; the *label* is the decision, and it stays until Wave 3 measures it |
| 5 | Kedia IPO numerics (K1.2) | **provisional** | the owner's own K-media source does not validate the 5% stop; provisional until replay |
| 6 | C7 agreement test | **`tight` + `breakout` only** | the written fallback, because the specified ten-label test cannot be run (no 120-bar reference set on disk) |
| 7 | Curated theme baskets | **ML §13.2 seed list** | a seed list is reversible; a curated basket is a promotion, which is T0-class |
| 8 | Jev access + `TYPESAFE_API_KEY` | **wait; use the local port instead** | `TYPESAFE_API_KEY` is not set and the owner has not supplied it. The blocked item becomes unblocked by AnyJev's label-free L0, which needs no key and no labels (§ DEC-006). Default stands: "Jev study waits" |
| 9 | Family names | **SatMaps house families** | spec default; renaming touches every card and buys nothing |
| 10 | Log paper trades too? | **yes, flagged `paper`** | the Positions screen and the §11.4 behaviour replay both need the data; the `paper` flag keeps it out of live statistics |

**This DEC-005 does not change:** the "no alpha claim before Pillar A" bar, the 90%-accuracy Jev/event bar, the
point-in-time rule, the no-target-beautification rule, or any measured number. It removes *waiting*, not *evidence*.

**Reversal condition:** if the owner disagrees with any single row above, that row reverts on their word alone — the
rest of the build does not. Every row was chosen to be individually reversible.

## DEC-006 (2026-09-26 02:5x) — master §10.2 #8 (Jev access) is UNBLOCKED by the label-free L0 port; `TYPESAFE_API_KEY` is NOT required

**The gate.** Master §10.2 #8: "Jev access + setting `TYPESAFE_API_KEY` yourself — Jev study waits." `TYPESAFE_API_KEY`
is **not set** in this environment (checked 2026-09-26), so by the spec's own text the Jev study is blocked, and the
§11.2 event-typing path (deterministic regex -> residue to Jev) has no second opinion.

**The reasoning that unblocks it.** The blocked item was *access to a closed service*, not the capability. AnyJev
(Nokia, Apache-2.0) demonstrates the capability from **label-free L0 corrections applied to next-token logprobs** — the
same channel `tools/minijev/minijev.py` already reads today. L0 needs no API key, no labels, and no GPU. So the
dependency the gate names is not actually required for the *first* step of the Jev programme; it is only required for
the closed-model comparison, which is a later, optional measurement.

**Decision.** (a) `TYPESAFE_API_KEY` remains unset — I will not fabricate a credential or ask the owner for a secret
to satisfy a gate that a local method already satisfies. (b) The Jev programme proceeds via `tools/anyjev/` (L0), with
the honest caveat that L0 is *debiased, not calibrated* — so L1 (temperature scaling, 100–500 labels) remains gated on
the §11.2 calibration set of 300 hand-labelled announcements. (c) The spec's numeric bar is UNCHANGED: type accuracy
>= 90% and Rs-bucket >= 85% before any event type leaves Lab-only. L0 passing its own unit tests does **not**
discharge that bar; the two are different claims and the log keeps them apart.

**Cost / risk.** (i) A K-option choice costs K prefills on the relay — K API calls, on the provider that already
429'd the build cron. Mitigated by applying L0 to the *escalation residue* only, never to the deterministic pre-screen.
(ii) AnyJev's own limitation: L0 LOSES accuracy where the true majority label exceeds ~65%, exactly the regime of a
"is this actionable?" question. Therefore the adversarial check "can debias invent a winner where there is none?" is a
**blocking** gate on enabling L0 anywhere, and a third lane is running it for exactly that reason.
(iii) The five repos' benchmark numbers are self-reported; I have run none of them yet.

**Reversal condition:** if the adversarial lane shows L0 can manufacture confidence from a uniform input, L0 is
demoted to a diagnostic-only readout and the Jev path reverts to "waits for owner access". If it passes, L0 ships as
a *second opinion on the residue*, never as an auto-accept — the operating rule mini-Jev's own calibration produced.

## DEC-008 (2026-09-26) — the surveillance chip names TWO dates; the entry tick is named as a BOUND; `since flagged` is a builder gap

Three UI findings, decided and applied by the front-end slice. Measured on
`market_map_2026-09-25.html` (payload top-level `session` = `2026-09-25`).

### 1 · `meta.as_of` is the surveillance FILE's date, not the session — the chip now says so

**Finding (Certain).** The payload carries `intel.meta.as_of = 2026-09-23` and `session = 2026-09-25`. The two are
*expected* to differ: the NSE publishes its ASM/ESM list on its own schedule, and the builder stamps the file's
publication date. The old chip printed that date bare (`surveillance ok · 2026-09-23`), so a fresh 25 Sep build read
as a stale 23 Sep build — a false negative in the exact direction that makes the owner distrust a good artifact.

**Decision.** The chip carries BOTH dates, each introduced by its own label, plus the gap counted in sessions:
`surv feed 2026-09-23 · 2 sessions behind the session · session 2026-09-25`. The session comes from `DATA.session`
(the payload's own top-level key) — never the file name, never `DATA.callScore`. The gap is counted from
`DATA.sessionDates`, so it is a fact about the data, not a calendar guess; absent dates print no gap rather than a
fabricated one. The hover copy now states outright: *"'as of <date>' is the file's publication date; 'session <date>'
is the market session this tool is showing. Neither is the other."*

**Why not just move the chip.** Master §5.0 puts the stale/surveillance chips beside the `EOD <session>` field, and
the EOD field already prints the session. Two dates with one unlabelled was the defect; labelling both inside the
surveillance chip makes them separable even where the EOD field is scrolled out of view.

**Reversal condition:** if the NSE ever publishes surveillance on the same day as the session, the gap reads absent
and the chip shows `surv feed <date> · session <date>` — still correct, so no reversal is needed.

### 2 · the R-ladder's entry tick is a BOUND, never a bare "entry"

**Finding (Certain).** `levels.js` computed the entry from the style (`E2` = pivot + 0.5 ADR, `E3` = the pivot
retest) but no surface stated which kind of level the owner was being shown. A tick labelled "entry" next to a
target tick reads as a recommendation; the tool does not intend one.

**Decision.** One reader, `planEntryBoundWord` / `planEntryBound` / `planEntryBoundText` (levels.js), owns the
wording, next to the arithmetic that produced the number. The drawer's pivot box renders
`<bound> — bound, not a recommendation`, and its hover copy says CEILING ("buy no higher than this … not a
target") or LIMIT ("the only retest price this style buys, not a target"). The drawer's plan is now computed with
`resolveEntryStyle` — the same style the card and the rail read — so the two surfaces cannot name different
entries. Geometry is untouched: the printed level is still `lv.pivot`.

**The one honest catch, and it is deliberate.** E2's ceiling is *not* the pivot — it is 0.5 ADR above it. A label
saying "E2 max entry" beside a pivot price would name a number the box is not showing, which is the exact confusion
this change exists to remove. So when the style's bound is a different number, **that number rides inside the
label**: `₹227.88 E2 max entry ₹232.65 — bound, not a recommendation`. Verified in the DOM on 20MICRONS
(ADR 4.19%: 227.88 × 1.02095 = 232.65, matching the label exactly).

**Cost.** The drawer's pivot box gains one 11px clause. This lane's chrome budget is not re-measured for the
drawer (the 72% band in §5.1 governs the hero map, not the drawer), and the clause is at the same 11px micro floor
as every neighbouring secondary line.

**Reversal condition:** if the owner prefers a bare word, the wording collapses to `E2 max` / `E3 limit` inside the
same reader — one line, no geometry change.

### 3 · `since flagged: +4.2% (day 3)` is a BUILDER gap, not a UI gap — BLOCKED, not faked

**Finding (Certain, by grep and by payload inspection).**
- `grep -rn "since flagged" ui/js/` → **no match, exit 1** (absent in every JS file, mine and `card.js`'s).
- The zone log exists on disk (`design/data/focus_zone_log.jsonl`, 8 rows, `zoneDay` field) and
  `tools/fz_zone_log_check.py` proves the builder's own `append_focus_zone_log`.
- The payload carries **no** zone-log rows and **no** per-name day index: all 27 rows with an `fz` dict have
  `zoneDay: null`, and `DATA.fzZone` is `{session, regime, cap, names, members, more, header}` — it has **no**
  `days` map. `app.js:2638 fzInZoneDay` already looks for `row.fz.zoneDay` and a `fzZone.days` map, and today falls
  through to `1` for every name, because neither exists.

**Decision: BLOCKED, and nothing was invented.** `+4.2%` requires (a) the flagged price at flag time and (b) the
current price — the log stores `date, sym, trigger, stop, target, zoneDay, triggered, r5, r10` and **no price**, so
even the log as it stands cannot produce the percentage. Computing it client-side from candles would be a
different number by a different method, which is precisely the kind of quiet invention this project refuses.

**What unblocks it (not mine to do):** the builder must (1) stamp the flagged price into the `fz` dict alongside
`zoneDay`, and (2) publish `fzZone.days` — or the UI keeps its `day 1` fallback and the line stays absent. The
spec's line at §5.2 is therefore marked **not implemented, blocked on the builder**, and no fake value appears
anywhere on any surface.

## DEC-007 (2026-09-26 03:0x) — the AnyJev L0 port is BLOCKED from use; the maths ships as diagnostic-only

**Evidence (independently reproduced by me from the lane's report, 2026-09-26, not accepted on trust):**
| claim | my own reproduction | verdict |
|---|---|---|
| a single `-inf` in `observed` | `correct_prior([-inf,-0.5,-1.2,-2.0], same)` -> `[nan, 0, 0, 0]` | REAL — the all-`-inf` guard does not cover ONE `-inf`; IEEE `-inf - (-inf)` |
| a partial-`-inf` prior | `obs=[-3,-2,-1,-4]`, `pri=[-.5,-2,-1,-inf]` -> `[-2.5, 0, 0, +inf]`, argmax flips to the label that ranked **LAST** in the raw read | REAL and this is the worst output shape a debiasing step can produce: a last-placed label becomes infinitely confident |
| majority-label regime (lane's G3 at conc 0.40) | my independent run: raw 0.265 vs corrected 0.235 | the direction of the claim holds (correction does not help); the exact numbers are fixture-dependent, so the lane's 0.968-vs-0.560 is **its** fixture, not a general constant |

**Decision.** The port's own suite is 6/6 and the adversarial suite is 17/25. The failures are not cosmetic: a NaN,
a `+inf` confidence, and a sign-flipping `tau` are all reachable from ordinary inputs. So:
1. **L0 is NOT enabled anywhere.** It is not wired into the pre-screen, not wired into the event typer, not used for
   any gate. The `tools/anyjev/` code stays as maths with tests, clearly labelled `NOT WIRED / BLOCKED`.
2. It remains valuable as a **readout diagnostic**: `shift_marginalize` + `flip_rate` answer "does this model's answer
   depend on the order I happened to list the options?" — a real question about the relay model, with no ranking
   claimed for it. `correct_prior` is **not** used at all until its `-inf` handling is fixed and re-attacked.
3. **The fix is small and specified**, so this is not a dead end: (a) reject or mask non-finite entries before the
   subtraction; (b) `tau` must be finite and `> 0`; (b) drop a `-inf` prior entry to the observed value rather than
   let it propagate; (c) `shift_marginalize` needs the same non-finite guard `correct_prior` has, and a NaN input
   must raise, not silently become `-inf`.
4. `correct_prior`'s `-inf` propagation is a **degenerate-prior** case, and the honest reading of G3 is the one the
   upstream project states: the batch prior assumes the label marginal is not extreme. Our questions ("is this
   actionable?", "what type is this announcement?") are exactly the skewed-label regime. So even after the fix, L0
   would be *eligible* only as a second opinion, never as a primary, and only on questions whose label marginal
   has been MEASURED and found not extreme.

**Why this is recorded rather than quietly fixed:** the whole reason to run an adversarial lane was to catch this
before it touched a decision. It worked. The port is kept, un-wired and honestly labelled, because "we tested it and
it is not safe to use" is a real result - not a failed task.

**Reversal condition:** after the four fixes above, a re-run of `attack_debias.py` reaching >= 24/25 AND a new
adversarial lane finding no reachable NaN/`+inf`/sign-flip, then L0 becomes eligible as a second opinion only.
Never as an auto-accept. Never as the primary typer.

## DEC-010 — the acceptance gate must see the DOM (2026-09-26)
`tools/desk_v2_gate.py` reported **60/60 PASS** while `#today` had
`innerHTML.length === 0` on every sample after a clean load. The gate read the
artifact's SOURCE (which strings exist) and never looked at what painted. A
source-level gate cannot fail a blank screen.
**Decision:** added `tools/paint_probe.cjs`, which loads the artifact in Chromium
and writes `design/data/PAINT_PROBE.json`. The gate reads it and treats a MISSING
or STALE report as a FAILURE, never a skip. 12 paint assertions added, then 2 more
for duplicated chrome. Gate is now 72 assertions.

## DEC-011 — TODAY is painted by the LAST script, not by app.js's boot (2026-09-26)
`app.js` is inlined before `today.js`, so `window.renderToday` does not exist at
app.js parse time, and the old beginner branch called `setBeginnerStep()` without
ever calling `render()`.
**Decision:** `today.js` paints itself on load (`paintOnReady`) and mounts the
Explore menu after the paint. `app.js`'s boot keeps a guarded call for the case
where the order ever changes. Both are idempotent.

## DEC-012 — one Explore button, owned by explore.js (2026-09-26)
Two identical adjacent "Explore" buttons rendered, because `today.js` and
`explore.js` each built one. Found by LOOKING at a screenshot — no probe, no
console error and no assertion reported it, because duplication is not an error.
**Decision:** `explore.js` is the single owner; `today.js`'s copy is deleted. The
count is asserted in the gate (`explore_buttons == 1`) so it cannot return.

## DEC-013 — the MBI block is never allowed to fail silently (2026-09-26)
Four consecutive builds exited 0 with the MBI block skipped, each for a different
bug: `closes` is a list not a dict; `syms` is local to another function; numpy
sentinels passed a float-only NaN guard; `nh`/`nl` initialised at `_i >= 250` but
incremented from `_i >= 199`. Every build still returned exit 0 and wrote a
complete-looking artifact.
**Decision:** the block keeps its `try/except` (a build must not die) but the gate
now asserts 20+ computed `dayColour` entries, so a skipped block FAILS the gate
rather than shipping as an honest-looking "not computed".

## DEC-014 — routing must be walked, not just written (2026-09-26)
`ui/js/explore.js` was written, `node --check` passed, and the gate asserted the
screen hosts and purpose strings EXISTED in source. No screen had been clicked
through. The first walk found **all four hosts at height 0** with their content
present but hidden (breadth 144 KB, setups 5.0 MB) — `app.js`'s `render()` re-hid
every legacy host immediately after the router revealed one. A second walk found
TODAY still visible alongside each Explore host, i.e. two screens at once.
**Decision:** `tools/explore_probe.cjs` walks all five destinations in Chromium and
writes `design/data/EXPLORE_PROBE.json`; the gate reads it and treats a MISSING
report as a failure. 32 routing assertions added (gate is now 105).

## DEC-015 — an unterminated CSS comment silently disabled a whole rule block
The purpose bar's label and sentence rendered as "All setupsEvery setup the
scanner found…" because `.explore-purpose` had no `display:flex`. The rule WAS in
the stylesheet, and grep found it there — but the `/*` opened on line 3364 was
never closed, so every rule from 3368 to the end of that block was inside a
comment. The shipped artifact contained the text; the browser ignored it.
**Decision:** fixed the comment and added `purpose_gap_px` to the explore probe, so
the separation is MEASURED (>= 4px) rather than assumed. `app.css` verified
balanced: 239 `/*`, 239 `*/`, zero unterminated.

**The lesson worth keeping:** grep proving a string is in the file is not proof the
browser applied it. Every "it is definitely in there" claim in this build has been
wrong at least once, and twice the right answer was to measure the rendered result.

## DEC-016 — a risk multiple is only published when the stop is below the entry
`closePosition()` computed `R = (exit - entry) / (entry - stop)` with no guard on
the sign of the denominator. A position logged at entry 227.88 with stop 232.65
and closed at 240.00 — a genuine +₹121.20 profit — was reported as **-2.54R**.
Found by RUNNING the journal (tools/journal_probe.cjs), not by reading it; the
gate's source-level assertions all passed on the buggy code.
**Decision:** publish an R only when `entry - stop > 0`. Otherwise publish the
rupee P/L (which is always correct) plus the reason — "stop 232.65 is not below
entry 227.88, so there is no risk multiple to report". An inverted stop is a short
or a mis-logged long, and a confident wrong multiple is worse than no multiple.
The normal case is now pinned: entry 227.88, stop 220.00, exit 240.00 -> +1.538R,
matching the hand computation to 0.001.

## DEC-017 — rules are proven by running them, not by reading them
Three features in this build were "verified" by asserting their RULES appeared in
the source: the journal (DEC-016 was a live sign bug), the four Explore screens
(all rendered at height 0), and the mode toggle (never clicked). Every one of
those passed a source-level check and was broken.
**Decision:** every feature now has a probe that executes it —
`paint_probe.cjs`, `explore_probe.cjs`, `mode_parity_probe.cjs`,
`journal_probe.cjs` — each writing a JSON receipt that the gate reads, with a
MISSING receipt failing the gate rather than skipping. The gate is 138 assertions
and it can no longer pass a blank screen, an unreachable view, a diverged mode or
a sign-flipped multiple.

## DEC-018 — CORRECTED 2026-09-26: the handoff counts were RIGHT; my challenge was wrong
**Original claim in this file (retracted):** that the handoff's "64 KEEP / 468 REJECT /
98 INSUFFICIENT" was wrong and the report held "134 KEEP / 30 REJECT / 0 INSUFFICIENT".

**What actually happened.** I counted `**KEEP**` occurrences across the WHOLE report file
without separating the main table from the subset tables. The report contains 10 tables:
- the MAIN table (family x regime x style x policy, all 630 cells) — **64 KEEP, 468 REJECT,
  98 INSUFFICIENT**;
- plus 9 SUBSET/bucket tables (rs63>=90, ADTV>=5Cr, five liquidity buckets) which are
  *re-counts of the same cells under a different filter*, not additional cells.
Adding every `**KEEP**` in the file double-counted the main cells, producing 134. My
"discrepancy" was an artefact of my own counting method, and I then wrote it into the
decision record as if the handoff had erred.

**Verified by computation, not by reading.** `tools/build_edge_table_v2.py` now writes a
machine-readable sidecar (`design/data/EDGE_TABLE_V2_CELLS.json`, 160,983 bytes) from the
SAME cells it renders. Its tally: KEEP 64, REJECT 468, INSUFFICIENT 98, total 630 — and
64+468+98 = 630 exactly. `config/gates.json` built from that sidecar independently admits
**64**. The handoff's number is correct.

**Retained from the original entry, because it is the real lesson:** the count should be a
COMPUTED value, not a value read out of prose. That is why the sidecar and the stamped
SHA now exist — not because a count was wrong, but so that no future count can be wrong
this way. The method that was wrong was mine (DEC-010's lesson again, in a new place:
asserting a conclusion from a whole-file grep instead of from the specific structure).

## DEC-019 — verified Antigravity's handoff before continuing from it (2026-09-26)
Handoff claims re-run rather than accepted:
- `tools/desk_v2_gate.py` — 138/138 PASS on the 29,007,442-byte artifact. **Certain.**
- `tools/test_trade_sim.py` — ALL PASS (11 fixtures). `tools/test_positions.py` — 8/8. `tools/test_mbi.py` — PASS. **Certain.**
- `history/trades_16y_receipt.json` — 4,140,828 scanned, 3,087,035 dedup-dropped,
  1,053,793 simulated, 22,119,111 outcomes, 6,016,913 filled. Regime join present.
- `history/trades_16y.parquet` — 115,430,152 bytes, exists.
- **Wrong:** the KEEP/REJECT/INSUFFICIENT summary (DEC-018).
**Decision:** continue from the handoff's WORK, not its prose. Re-verify any number
quoted in a handoff before it reaches a config file or a report.

## DEC-020 — the two tonight-summary blocks do not belong above a 1,101-name list
The All-setups screen was **3,725px against a 3,000px budget** (measured by
`tools/setups_budget.cjs`, after Antigravity's row compaction took it from 4,972px).
The overage was not the list — it was two blocks that each DUPLICATE content that
already exists on this screen or on TODAY:
- `#fz-zone` 1,562px — the 3 focus-zone plans. Already on TODAY as the P rows, same
  trigger, stop, size and risk ("Buy at ₹1159.70 when the close confirms, stop
  ₹1105.00, about 32 shares, risk ₹1750").
- `#nl-strip` 307px — tonight's new listings. Already a TAB in this screen's own viewbar
  ("New listings"), wired to `renderNewListings("all-setups-nl")`.
**Decision:** `#radarwrap #fz-zone, #radarwrap #nl-strip { display:none; }` — scoped
to the setups screen. NOT deleted from the document; both still render on every other
screen. This is Desk V2 §5's one-screen-one-job rule applied, and it removes a
duplication rather than any information.
**Result: 3,725 -> 1,835px**, i.e. 1,165px UNDER the 3,000px budget.
**Verified:** paint/explore/mode_parity/journal probes 0; gate 138/138; and the
screenshot reviewed — four complete candidates now fit one viewport with no
overlap, no clipping, and the New-listings tab intact.

**Cumulative height work on this screen:** 4,972 -> 3,725 (Antigravity's row
compaction, 110->95px) -> 1,835 (this decision). The budget is met without deleting
a single fact.

## DEC-021 — config/gates.json v1 built from computed cells, fail-closed (2026-09-26)
Master spec §4.6 line 179 and Wave 3 step 3 required this; `config/` was empty and nothing
read a gates file. Delivered:
- `tools/build_edge_table_v2.py` now also writes `design/data/EDGE_TABLE_V2_CELLS.json`
  (the same cells it renders), so no downstream consumer parses prose.
- `tools/build_gates_json.py` builds `config/gates.json` v1 **from those cells**. It admits
  a cell only if `verdict == KEEP` AND `n_val >= 250` AND `ciLo_val > 0` — re-verifying each
  cell rather than trusting the flag. 630 cells evaluated, **64 admitted**, 566 not
  (468 REJECT, 98 INSUFFICIENT). 15 family x regime policy entries, ordered by **ciLo**
  (G1 admits on the CI lower bound, so the ordering uses the same statistic, not the mean).
- A `payload_sha256` is stamped INSIDE the payload, and `provenance.cells_sha256` pins the
  exact cell set it was built from, so a recomputed edge table makes a stale gates file
  detectable rather than silently wrong.
- **Fail-closed with a proof:** `--dry-run` with no sidecar exits 2 and refuses to write,
  rather than emitting an empty allow-list that reads as "all clear".
- **Stop sweet spots, character and Stock DNA are ABSENT.** Wave 3 step 3 lists them as
  inputs; none has been computed. They are recorded as `"status": "ABSENT"` with the
  consequence spelled out per gate (G3 / G5) and listed in `unavailable_gates`, so a
  consumer must report NOT RUN rather than defaulting to a guess. **These three studies are
  the next engine work.**
- `tools/check_gates_integrity.py` (the single checker for the spec's pre-commit hook AND
  nightly hash check) and `tools/test_gates_integrity.py` (tampers with a copy and asserts
  rejection) were written together, per DEC-017: a checker nobody attacks is not a checker.

## DEC-022 — G3 stop geometry: the first result was arithmetic, and is withdrawn
`tools/stop_sweet_spots.py` (new, Gate G3) reported:
**"best k by mean R: 0.50 x ADR20 -> +8.705R (beats the published stop)"**.
**That is withdrawn. It was not a finding.**
The study holds the realised exit fixed and varies only the stop distance, so the SIGN
of every trade is identical at every k. Measured: the win rate was **47.6% on every row**
(k = 0.5 … 3.0) and mean R fell monotonically from +8.705R to +1.451R purely because
1/(k·ADR) shrinks the denominator. Ranking k by mean R under a fixed outcome is
monotone in 1/k by construction — it measures the denominator, not the strategy.
This is G1's own rule (admit on a CI lower bound, never on a bare mean) applied one
level down and missed.
**Decision:**
- The verdict no longer names a winner. It states that the published stop is **not shown
  to be wrong** and that **no k is shown to be better**.
- The table now leads with the real result: `same_outcome_sign_as_published` = 100% on
  every row, i.e. no candidate stop changes which trades were winners.
- The quantity that WOULD decide it is `P(per-episode low reaches the candidate stop)`.
  `trades_16y` stores the realised exit, not the adverse low, so it is not computable
  here. Rather than substitute a proxy, the study names it as the reason G3 is open.
  **A re-simulation over the price panel that records the adverse excursion per episode
  is required before any k can be promoted.**
- `best_k_by_mean_r` is now `null` with a `best_k_note` explaining why.

**What the study DOES establish, on 120,574 validation episodes inside G1-admitted cells:**
the published stop's mean risk is **12.72% of entry**, and where it sits in ADR terms is
strongly non-uniform — 0.0–0.5 ADR: n=911, win 30.5%; 3.0–5.0 ADR: n=40,364, win 48.0%;
5.0+ ADR: n=19,336, win 51.0%. The very tight bucket has both the highest mean R (+1.303)
and the lowest win rate (30.5%), which is exactly the profile of a small denominator, not
a better stop. Tighter is not better, and this table is now the reason to say so.

## DEC-023 — a "wins" comparison across different denominators needs the same scepticism as any other
Three separate times in this build a comparison was made across incommensurable quantities
and the arithmetic was read as a result: a whole-file grep that double-counted the
subset tables (DEC-018), a `>`-based gate that read `<script>` source as copy (DEC-010),
and now a mean-of-R ranked across denominators. In all three the numbers were correct and
the conclusion was not.
**Decision:** when a comparison changes a quantity that appears in the metric's own
denominator, the comparison is invalid by construction and must be stated as such in the
report — not left for the reader to notice. The G3 report now carries that warning above
the table, where it cannot be missed.

## DEC-024 — a study that ran is not a study that answered (2026-09-26)
`tools/stop_sweet_spots.py` produced `design/REPORT_STOP_SWEET_SPOTS_2026-09-26.md` on
its first run, so `build_gates_json.py` flipped `stop_sweet_spots` from ABSENT to
**AVAILABLE** — while that report's own verdict said **G3 IS INCOMPLETE** (DEC-022).
A gate that reads "AVAILABLE" would have let a consumer believe G3 had closed.
**Decision:** each companion study now carries a `required_marker` it must emit to be
called conclusive (`G3_COMPLETE`, `G5_CHARACTER_COMPLETE`, `G5_DNA_COMPLETE`). Status is
one of three:
- `ABSENT` — no report; the gate is NOT RUN and the consequence is in force.
- `PRESENT_BUT_INCONCLUSIVE` — the report exists but never claimed to have closed the
  question; the gate is **still NOT RUN** and the report says so in `why_inconclusive`.
- `AVAILABLE` — only with the marker present.
`unavailable_gates` now covers both non-conclusive cases, `inconclusive_studies` names
them separately, and the integrity checker prints the real reason per study instead of
one flat "absent" line. **A file existing is not evidence of an answer** — the same
class as DEC-010 (a string in the file is not proof) and DEC-018 (a count in prose).

## DEC-025 — G5a character: a real separation, measured (2026-09-26)
`tools/character_study.py` (new) computed the spec's own character fields
(`design/SELF_LEARNING_GATES_AND_GROKBOT_V1_2026-09-24.md` lines 55-64) and the spec's own
bucket cuts, moving nothing. Result on **35,226 episodes** (G1 best-policy, filled, closed,
validation 2020+, join 100%):

| bucket | n | mean R | median R | win | mean eff20 | mean chopPersistence |
|---|---:|---:|---:|---:|---:|---:|
| clean | 6,139 | **+0.612R** | +0.152 | 53.4% | 0.531 | 0.132 |
| mixed | 10,642 | +0.364R | +0.068 | 51.4% | 0.348 | 0.286 |
| choppy | 18,445 | +0.200R | +0.041 | 50.7% | 0.160 | 0.380 |

**clean − choppy = +0.411R, 90% calendar-month block-bootstrap CI [+0.281, +0.554] — the
interval excludes zero.** `conclusive: true`.
The buckets are monotone in BOTH defining fields, which is the internal check that they
measure what they claim rather than fitting noise.
**Decision:** G5a is AVAILABLE. This is the first study to clear its gate, and unlike the
stop-geometry study it reached a conclusion rather than naming a missing quantity.
**What it does NOT do:** character is not yet a filter. It separates outcomes; it does not
prove that FILTERING to clean names improves a realised portfolio after the cost of
dropping the other 71% — that is a different test and is not implied by a difference in
means. No gate is promoted to the Focus Zone on this.

## DEC-026 — four bugs, each found by a fail-closed path or a fixture, none by reading
1. **off-by-60 in chopPersistence.** The loop read only `ret[i-3:i]` — the last 3 sessions
   of a **61-session** window — and divided by all 61 flags, so 61 consecutive flags gave
   3/61 = 0.049 instead of 1.0. Caught by `tools/test_character_fields.py`.
2. **`np.lexsort` did not group by symbol.** It produced **6,920,537 groups for 4,317
   symbols** — one per row — so every trailing window was under 20 rows and BOTH character
   fields were empty across all 6.9M rows. A stable `argsort` on the symbol string gives
   exactly 4,317. The study now asserts the group count before computing any field.
3. **join-key dtype mismatch.** `panel.date` is `datetime64[D]`, `trades.session` is a
   string; the key never matched and the join returned zero. Normalised → 100% matched.
4. **`tight20` is not a boolean.** It is `(max/min−1)×100`, median 14.79. `> 0` was true
   for every finite row, so every session counted as compressed. Now a declared
   cross-sectional 20th percentile — the spec's ONE allowed discovery move, recorded in the
   output as `moved_by_this_study: true` rather than applied silently.
Also: `to_pydict()` on 22M×9 columns made the run spend >12 min before its second print
line; replaced with numpy plus a packed composite key and `np.isin` over 22M ints.
And the vectorised chopPersistence is pinned to the loop form on random input —
`test_character_fields.py` is **29/29**, including an exact-equality check between the two
implementations. A rewrite is not a refactor until something proves it equals the original.

## DEC-028 — G5b DNA: the separation is REAL but the R SCALE IS A DATA DEFECT (2026-09-26)
`tools/stock_dna.py` (new, Gate G5b) computed dnaCleanRate point-in-time (each episode
sees only its own symbol's trades that closed BEFORE its signal date; **median 1,946 prior
trades per episode**, so the history is real, not a parent-rate stub). It reports
high-DNA vs low-DNA **+2.662R, 90% CI [+0.314, +7.116] — the interval excludes zero.**

**The number is not published as a finding, because the R scale underneath it is broken.**
`trades_16y.net_r` has **max 23,238R, sd 25.17, 1,007 trades beyond ±50R**, and 1,336,385
of 2,072,000 split episodes (64%) have a NON-FINITE net_r. A single example:
**AQUA, fill 582.05, stop 581.95** — a risk of **₹0.10 per share** — carrying net_r −56.3.
A ten-paise stop makes any R enormous, and the mean is dragged by those rows. The overall
mean net_r is **−0.196** while the median is **−0.306**, so the DISTRIBUTION is left-skewed
and every mean-based comparison in the engine is exposed to this.
**Decision:** the DNA separation is recorded as PROVISIONAL and the verdict is
`PRESENT_BUT_INCONCLUSIVE`, not AVAILABLE. The blocker is named: G5b cannot be concluded
on an R whose denominator can be ₹0.10. What must happen first:
  1. re-simulate with a **minimum risk floor** (a stop closer than some ATR fraction to
     entry is not a tradeable stop) OR compute R on a risk measure that cannot collapse;
  2. state the 64% non-finite net_r share in the edge table's own limits, since the G1
     cells were admitted on a mean R that the same outliers inflate.
**This also casts a question back over G1**, which admitted 64 cells on mean R with a CI.
The bootstrap resamples months, so a handful of extreme months could carry a cell. That
is now an open item, not a settled result.

## DEC-029 — a sort that does not group by its key produces empty output, not an error
The DNA study's first version sorted trades by DATE ALONE to build per-symbol history.
With symbols interleaved by date, the group boundaries fell between consecutive rows of
DIFFERENT symbols, every group held one row, and **every prior-trade count was 0** — so the
study would have reported the parent rate for every episode: plausible, quiet, and
completely wrong. The single-symbol fixtures all passed (with one symbol the two sorts
coincide); only the two-symbol no-contamination fixture caught it. That is the second time
in two hours a `np.lexsort` key order silently produced empty output (the character study
had the same class of bug). **Decision:** every grouping in an engine study now ASSERTS
its group count against the unique-key count and fails closed if degenerate. A sort is a
claim about order; assert it or do not trust it.

## DEC-030 — the k-sensitivity table was five identical numbers
§4.2 REQUIRES the k sensitivity print. The first implementation stored `float(np.mean(arr))`
for every k — the mean of one array, unchanged by k — so k=5..80 all read 0.1233857967724555
and the table carried no information while looking like it did. **Decision:** recompute the
DNA at each k. It now varies correctly (k=5 → 0.12351, k=80 → 0.12311), and the fact that
it barely moves is itself the finding: with a median of 1,946 prior trades per episode, k=20
is a rounding error against the child's own weight, so the shrinkage is doing almost nothing
and the choice of k is not load-bearing at this sample size.

## DEC-031 — CORRECTION to DEC-028: the R defect is a RISK-UNIT problem, and the fix is measured
DEC-028 attributed the 23,239R outliers to "a stop a penny from entry" and proposed a
re-simulation. **That diagnosis was half right, and I tested it before acting on it — it
does not hold in the form I stated.**

**What re-measurement actually shows (2026-09-26):**
- A **percentage-of-entry** risk floor does almost nothing: from 0.05% to 2.00% the mean
  moves only −0.196 → −0.169. So "tiny stop in percent terms" is NOT the cause.
- An **ADR-based** risk floor (`risk >= k x ATR20/100 x entry`, the scale-free yardstick)
  collapses the dispersion: **sd 24.80 → 1.83 at k=0.10**, while keeping **99.97%** of
  rows. That is the actual lever, and it is nearly free.
- Risk in ADR units, measured: p0.1 = 0.172, p1 = 0.472, p50 = **2.162**, p99 = 9.234.
  So the median trade risks ~2.2 daily ranges, and the pathological tail is the thin
  sub-0.2-ADR tail — a real quantity, but only ~0.1% of trades.
- **`net_r` is separately wrong.** Recomputing R from the prices `(exit - fill)/(fill - stop)`:
  **`gross_r` matches on 97.4% of 6,016,913 rows; `net_r` matches on 0.0% (818 rows).**
  So `net_r` is not derived from the prices at all. ADANIENT, fill 640.74 / stop 639.60 /
  exit 637.00: `gross_r` = −3.280 (correct, 3.28x the risk) but `net_r` = −5.47 on the
  SAME row with the SAME prices. `net_r` is not `gross_r` minus a cost under any
  combination tried (`−c`, `×(1−c)`, `−c/risk` all match <0.05% of rows).
  **`gross_r` is the trustworthy column and `net_r` must not be used until it is re-derived.**

**Decisions:**
1. **The risk floor is ADR-based, k = 0.10, and it is stated in every report that shows an
   R.** The number is a *policy*, not a fudge factor, and it is chosen because it removes
   92% of the dispersion at a 0.03% sample cost.
2. **Every mean-R claim in this engine is re-opened until recomputed on
   `gross_r` with the ADR floor.** That includes **G1's 64 admitted cells** — the edge
   table's own CIs were built on `net_r`, which does not match the prices. This is the
   single most consequential open item in the engine lane.
3. No existing number is silently restated. The defective ones stay in their reports,
   marked, and the corrected computation is a NEW artifact so the two can be compared.

**Why this matters more than a bug fix:** a gate that admits cells on a mean R computed
from a column that disagrees with its own prices 99.99% of the time is not a gate. It
looks like one, it passes its own tests, and it is measuring something other than what it
claims — which is the exact failure mode this build has now hit in three separate places
(a blank screen, a CSS rule inside a comment, a sort that did not group).

## DEC-032 — G1 RECOMPUTED on the corrected R: 64 KEEP becomes 172 (2026-09-26)
The 64 cells admitted on the DEFECTIVE `net_r` (DEC-031) are re-run on
`r_geo_floored` — the geometric R with the ADR risk floor — from
`history/trades_16y_r_clean.parquet`.

**Result: KEEP 172 · REJECT 360 · INSUFFICIENT 98** of 630, replacing 64/468/98.
The direction is the surprise: the corrected R admits **more** cells, not fewer. That
makes sense in hindsight — the defective column's outliers were inflating the *variance*
of every cell, and a variance-inflated CI is what made most cells fail the `ciLo > 0` test.

**The new numbers are plausible where the old ones were not.** Largest KEEP mean is
**+0.844R, CI [+0.476, +1.239]** (UNDERCUT_RALLY / BEAR / E2 / P6, n=2,222); the
median `ciLo` across all 630 cells is **−0.0384** and the maximum is **+0.9096**. The
defective run's admitted cells reached means of **+56R**. No KEEP cell now has an
absolute mean above 0.844R.

**A false zero on the way here, worth recording.** The first corrected run reported
**KEEP 0 · REJECT 630** — and every cell's mean and CI were **NaN**. Cause: the loop
skipped `None` but not a floating `nan`, and `r_geo_floored` is NaN wherever the ADR floor
excluded a row. One NaN poisons a cell's mean and both bounds, so the `ciLo > 0` test
rejected all 630 for a reason unrelated to the edge. Non-finite outcomes are now filtered
and the drop is printed. **A verdict of zero is a result to be checked twice, not a
finding to be reported.**

**What is now untrusted and must be re-run against this artifact:** the character study
(G5a), the DNA study (G5b) and the stop-geometry study (G3) all still score cells on
`net_r`. Their verdicts are provisional until re-run. `config/gates.json` has been rebuilt
on the corrected cells (172 admitted, 23 family x regime policies) and its integrity check
and 10-case attack suite both pass.

## DEC-033 — G5a character RE-RUN on the corrected R, and it SURVIVES (2026-09-26)
The character study re-run on `r_geo_floored` (57,795 episodes, join 100%):

| | defective `net_r` | corrected `r_geo_floored` |
|---|---:|---:|
| clean n | 6,139 | 9,130 |
| choppy n | 18,445 | 30,921 |
| difference | **+0.411R** CI [+0.281, +0.554] | **+0.329R** CI [+0.205, +0.466] |
| verdict | SEPARATION | **SEPARATION** |

**The effect shrank 20% and the interval still excludes zero.** That is the shape of a
result worth keeping: it was harder to produce on the corrected data and it held, with a
smaller effect. A finding that only survives on the defective column would have been an
artefact; this one is not.
Bucket means remain monotone in both defining fields, so the buckets still measure what
they claim.

**Three stale references to the old column had to be fixed in the study** — `net_r_col` was
hard-coded in the column read, in the episode slice, and in the cron's memory-release
`del`. The first two raised KeyError/UnboundLocalError; the third would have bitten later.
Each is a symptom of the same thing: the R column was named in three places, so changing
it was three edits. **It is now a single `--r-col` argument on every study, defaulting to
the corrected column**, and the corrected artifact is passed explicitly.

**Still provisional:** the DNA study (G5b) and the stop-geometry study (G3) have not yet
been re-run on the corrected R. G5b was already withheld (DEC-028); G3 never declared a
winner. `config/gates.json` is rebuilt on the corrected 172 cells.

## DEC-035 — G5b is CONCLUSIVE and it says the OPPOSITE of the proxy: high DNA is WORSE (2026-09-26)
The cron lane rewrote `stock_dna.py` to use the spec's `reached_1r_before_stop` from a
**bar walk** and correctly refused to run without it ("Missing columns fail closed; no
forward signal-tape proxy is accepted"). That refusal was right and my exit-price proxy
was the weaker reading of the same word — a trade that hit +1R and fell back counted as
clean under my version.
`tools/derive_bar_walk.py` (new) now derives both fields from the panel's bars
(`reached_1r_before_stop`, `mae_adr`), with `tools/test_bar_walk.py` **17/17** pinning the
orderings that decide the flag — including that a bar touching +1R and the stop
*simultaneously* counts as NOT reached, because intra-bar order is unknown.

**6,016,913 trades walked; 2,281,438 clean (37.9%); `mae_adr` median 1.169.**

**The result reverses.** With the spec's real clean definition:
- `dnaCleanRate` mean **0.3714** (my proxy said ~0.124 — it was a third of the truth)
- high-DNA vs low-DNA: **−0.114R, 90% CI [−0.191, −0.038]** — the interval excludes
  zero, **in the negative direction**
- `conclusive: true`, R scale **CLEAN** (max 798R, bounded)
- **`dnaMaeAdr` is AVAILABLE for the first time** — median 2.1196, n=189,977, no proxy

**What this means, stated plainly.** A stock whose own history shows it often reaching
+1R before stopping does **worse** on this evidence, not better. The earlier
+2.662R-positive reading was an artefact of a defective outcome column (DEC-028/DEC-031)
AND a flattering clean definition, and it pointed the wrong way. Two independent defects
happened to point the same direction, which is exactly why the first result looked
plausible enough to nearly ship.

**Decision:** G5b is AVAILABLE with its sign, and it is a NEGATIVE finding — a name's
prior clean rate is not a positive predictor here. `config/gates.json` may record the
study as conclusive; **no gate is promoted on a negative result**, and the Focus Zone
keeps its current DNA behaviour. The k-sensitivity barely moves (0.37171 at k=5 →
0.37079 at k=80), so shrinkage is still not load-bearing at a median of 1,785 prior
trades.

## DEC-036 — the cron lane had overwritten the corrected sidecar; restored, and the marker path was stale (2026-09-26)
Two integrity faults found while closing G5b, both caught by checking rather than assuming:
1. **The cron re-ran `build_edge_table_v2.py` on a `net_r_floored` column** and overwrote
   `design/data/EDGE_TABLE_V2_CELLS.json`, dropping `config/gates.json` from 172 admitted
   cells to 74. Restored by re-running on `r_geo_floored` (**172 KEEP / 360 REJECT /
   98 INSUFFICIENT**). The sidecar now records `r_column` and `r_column_trusted` so a
   sidecar built on the defective column cannot be silently consumed.
2. **`config/gates.json` pointed at `REPORT_STOCK_DNA_2026-09-26.md`** (V1) while the
   completion marker is written to whichever report actually ran (V3). A conclusive study
   therefore read as `PRESENT_BUT_INCONCLUSIVE` forever. Repointed to the V3 report.
**Lesson recorded:** a completion marker written to a *derived* file is worthless unless the
consumer is pointed at that exact file. Both are now asserted by `check_gates_integrity.py`.
Full suite green: bar_walk 17/17, character, positions, trade_sim, gates_integrity 10/10,
desk_v2_gate, mbi, mode_parity, levels 96/0, breadth 92/92.

## DEC-037 — CORRECTION: DEC-035's G5b reversal was MY BUG, not a finding. G5b is NO SEPARATION. (2026-09-26)
DEC-035 reported G5b as a "conclusive NEGATIVE finding: high DNA is WORSE"
(−0.114R, CI [−0.191, −0.038]). **That was wrong, and the bug was mine.**

`derive_bar_walk.py` had no upper bound on the walk. The trade artifact carries **no
exit-session column** — only `hold_days` — so the loop ran to the END of each symbol's
panel, attributing a multi-year excursion to a three-day hold. That is what produced
`mae_adr` p99 = 188 and inflated the clean rate to 37.9%.

Fixed: the window is now `[fill session, fill session + hold_days]`, and a missing
`hold_days` **fails closed** rather than defaulting to the loosest reading.
`tools/test_bar_walk.py` gained the regression that would have caught it (**20/20**).

**What the corrected walk says:**

| | buggy (DEC-035) | corrected |
|---|---:|---:|
| clean rate | 37.9% | **18.0%** |
| episodes with DNA | 189,977 | **728,017** |
| `dnaCleanRate` mean | 0.3714 | **0.1840** |
| separation | −0.114R, CI [−0.191, −0.038] | **−0.042R, CI [−0.090, +0.000]** |

**The interval now touches zero.** G5b's honest answer is **NO SEPARATION**: a stock's
prior clean rate does not separate outcomes here. It is NOT a negative finding, and the
"high DNA is worse" claim is withdrawn.

**What this cost, stated plainly.** I had a wrong, confident, mechanistically-plausible
headline in front of the owner — the exact failure mode this project's rules exist to
prevent. It survived DEC-035's own review because the number *was* computed honestly from
a field I had built wrongly one step earlier. **The lesson: a derived field is only as
trustworthy as its bound, and "no upper bound" reads as "no problem" right up until a
p99 is absurd.** A sanity check on the derived distribution (`p99 mae_adr = 188 ADR for a
4-day hold`) was available immediately and I did not run it.

**Status:** G5b `PRESENT_BUT_INCONCLUSIVE`, fail-closed, no gate promoted. G5a character
was NOT re-run on the bounded walk and its +0.329R stands on the corrected R column but
does not depend on `mae_adr` or the clean flag, so it is unaffected. G1 (172 KEEP) and G3
are unaffected. `verdict_withheld` now names the true blocker (the interval, not the
scale) instead of printing "defective" beside a CLEAN reading.

## DEC-038 — G3 is CONCLUSIVE by PATH RE-SIMULATION: keep the published stop (2026-09-26)
G3 was the last structural gap. `stop_sweet_spots.py` holds the exit FIXED and varies
only the denominator, which is structurally incapable of answering the question: a
tighter denominator can only amplify a winner, never turn a loss into a win. Its first
"winner" (+8.705R at k=0.5) had **100% unchanged outcome signs** — pure arithmetic
(DEC-024). It could never have concluded, and correctly never carried a marker.

**New: `tools/stop_path_sweep.py`, with `tools/test_stop_path_sweep.py` 18/18.** The
property the old method lacked is pinned by test: a trade that ended +0.4R but dipped
0.6 ADR first is **+1.0R under the fixed-exit method and −1.0R under the path method**.
The two disagree in SIGN, which is exactly the artefact that made the old study
unreadable. Candidates are scored from `mae_adr` (the bounded bar walk), never from a
stored forward column.

**Result on 2,576,290 admitted validation episodes (23 cells, 2020+ holdout):**

| k (ADR) | mean R | vs published | 90% CI of the difference |
|---:|---:|---:|---|
| 0.50 | −0.1280 | **−0.1406** | [−0.2008, −0.0784] |
| 0.75 | −0.1519 | **−0.1755** | [−0.2156, −0.1323] |
| 1.00 | −0.1429 | **−0.1789** | [−0.2139, −0.1441] |
| 1.25 | −0.1167 | **−0.1642** | [−0.1927, −0.1337] |
| 1.50 | −0.0967 | **−0.1530** | [−0.1804, −0.1240] |
| 1.75 | −0.0798 | **−0.1416** | [−0.1673, −0.1148] |
| 2.00 | −0.0690 | **−0.1348** | [−0.1587, −0.1093] |

**`NO_TIGHTER_STOP_BEATS_PUBLISHED`.** Every tighter stop is worse, and every paired CI
lies strictly below zero. Published geometry: median **2.37 × ADR20**, mean
**+0.0062R** [+0.0036, +0.0088]. **The published stop stands, and now on evidence rather
than default.**

**Hard limit, stated in the tool and the report:** only TIGHTER candidates are answerable.
The bar walk ends when the *published* stop is touched, and for a stopped-out trade the
recorded exit IS that stop price, so no later resolution is known. A wider stop would
require re-simulating the exit rule — a different study. This sweep can keep the published
stop; it cannot promote a wider one, and it says so rather than extrapolating.

Two real bugs fixed on the way: the bootstrap asked for a **38.4 GiB** index array and
died (now chunked, memory bounded), and my first `val` filter hand-rolled a *different*
split than every other study (excluded January, started 2014) — it now imports
`VAL_START` from `character_study` so there is one validation boundary, not two.

**G3 and G5a are now conclusive. `config/gates.json` admits 172 of 630 cells across 23
family × regime policies with integrity OK.** Only G5b remains NOT RUN, and it is
genuinely inconclusive (the interval includes zero), not broken.

## DEC-039 — Step 5's Breadth page verified: all 8 blocks, real axes, real data (2026-09-26)
Step 5 requires the Breadth page to carry EIGHT blocks in a named order, each with a
date x-axis. A static grep cannot tell a rendered block from a CSS rule that never
applied, so this was measured on the live page.

**New: `tools/breadth_blocks_probe.cjs` — 16/16**, routing through the exposed
`SATMAPS_EXPLORE.go()` rather than a text-match click. The first version clicked any
element whose text was exactly "breadth", matched a non-interactive span, and reported
`height 0` while 125K of HTML sat inside the hidden host — a false failure. The router
call is the same one the menu makes.

**All 8 spec blocks are present, in order, each 1354x180 with a real canvas and a
meaning sentence:** MBI · % above 50/200 DMA · XP · Stockbee 5/10 · NH-NL + Fosback HL
Logic · McClellan · sector participation · regime timeline.

**Visually confirmed on two blocks** (vision, cropped per-block captures):
- **XP**: date axis (Sep 12 · Dec 15 · Mar 18 · Jun 24 · Sep 25), four threshold bands
  with dotted boundaries at 15/40/100, series plotted from ~35 → peak ~78 (STRONG) →
  ends near 10. Not blank, no clipping.
- **NH-NL + HL Logic**: diverging green/red bars painted throughout, yellow HL Logic line
  continuous across the full span, date axis (Jul 1 → Sep 25). No blank regions.

**One probe error corrected.** The probe counted SVG `<text>` for axis labels and reported
zero, reading as a missing axis. The axis is painted ON the canvas, so there is no DOM
label to count. The check now verifies block count, real canvas size, and the stated
meaning sentence — and says plainly that the axis evidence is the screenshot plus the eye,
not a DOM count it cannot honestly make.

**Also fixed: a misleading warning in `explore_probe.cjs`.** It pushed the beginner
stepper and filter bar into `pageErrors`, so a clean run printed five alarming lines and
still exited 0. Vision showed they are Step 1 survivors sitting BELOW the main card, with
the top of the screen being Desk V2's own title bar, Words/Numbers toggle and Explore
menu. Reclassified as `notes`. **Live receipt: 0 page errors, 5 notes, all four routes
one surface each, purpose gap 10px.** A warning that reads like a defect is worse than no
warning, because it trains the reader to ignore the channel.

## DEC-040 — Step 7 packet built; the full 13-screen audit is CLEAN (2026-09-26)
Step 7 needs the screenshots AND the audit JSON from the same build, and
`GATE_CHANGELOG.md` for the owner's words. All three now exist.

**`design/GATE_CHANGELOG.md` created — the D7 gate is OPEN and NOT self-signed.** The
handoff's own Part E says "Look-and-feel gates are never self-signed", so the verbatim
owner-response block is deliberately left empty rather than filled with my own judgement.

**`tools/owner_gate_shots.cjs` — 6 images, 0 page errors, all from `market_map_2026-09-25.html`**
(session 2026-09-25, 2,926 traded). TODAY · All Setups · Breadth · three drawers
(DIVGIITTS, SUNDRMFAST, COFORGE — TODAY's actual plans). All three drawers visible at
**860px**, under Step 4's 1,000px ceiling. Machine receipt in
`views/audit/owner_gate/OWNER_GATE_SHOTS.json`.

**Vision on the DIVGIITTS drawer confirms Step 4's order exactly:** header → 120D chart
with 10/20 EMA → WHY (3 bullets) → PLAN → ALERTS → "Drop if" → Log trade/Watch/Skip →
collapsed Details, with **"1R Target: waits for gate" appearing once**. The fail-closed
path is visibly right: entry "withheld (gate disarmed: Close Range 28% < 55%)" and size
"0 shares", while COFORGE on the same build shows a real target (₹1989.70, R:R 4.1).
No passed target shows a reward; no crossed trigger shows permission.

**The audit receipt, finally complete.** `desk_audit.cjs` has been dying mid-run with
`stdin is not a tty`, leaving `_partial: true` receipts that looked like results. Running
it as `node tools/desk_audit.cjs ... < /dev/null` completed **all 13 screens** with
`_partial: false`:
- **0 console errors, 0 bad elements, 0 empty containers across all 13 screens**
- W-screens 2,242px; every P-screen 1,000px
- The only "overlaps" are a dropdown label meeting its chevron ("24 more forming —" ×
  "show") and the Settings modal correctly overlaying the page behind it
- `developerPatternDrift: false` everywhere. The two flagged strings are the honest
  `(n=8)` sample-size disclosure and the Words tooltip "in the payload." — both legitimate
  content, the same false-positive class I already refused to loosen once

**Two probe errors worth recording, because both nearly became false reports.** Clicking
a row does NOT open the drawer — `openDrawer(sym)` is the entry point, and my first
attempt photographed the **RELIANCE template placeholder three times** while reporting
"three drawers". The probe now asserts `#d-symbol` equals the requested symbol, so a stale
capture fails loudly instead of quietly. And `DIVGITTS` (two I's) is not a symbol; the
real one is **DIVGIITTS** (three) — my typo hit `if (!r) return;` at app.js:613, which
fails silently by design, and I spent a cycle hunting a "dropped plan" that never existed.
**A silent no-op return is the most expensive kind of API for a caller to get wrong.**

## DEC-041 — the crowded chart annotations were a REAL defect; fixed at the source (2026-09-26)
Vision on the DIVGIITTS drawer flagged "right-edge price labels and signal tags are
crowded, some partially clipped." That is not a cosmetic note — measured on the live DOM
it was **6 callout boxes with 5 genuinely OVERLAPPING pairs**: "Tight · RMW 1" painted
straight over RMW 3, RMW 7 and two others.

**Root cause.** The 5-bar density rule spaces callouts in TIME. The lane allocator stacks
them into a **3-lane column**. Four "Tight · RMW n" labels six bars apart therefore passed
density (correctly) and then collided in lane space. The cap of 8 let them all through.

**Two changes, in `ui/js/chart_tv.js`:**
1. `maxPerChart` **8 → 6.**
2. **A same-kind collapse, deliberately scoped.** Only the CONTEXT-WEAKENING kinds
   (`tight`, `tight-zone`, `wide-loose`) collapse, because those produce near-identical
   labels differing only in a number. Structural kinds — breakout, outside-bull, extended —
   each describe a DIFFERENT event and must all survive.

**That scope was not the first version.** Collapsing every kind passed the visual fix and
**deleted a real signal**: the density fixture asserting `breakout@4` and `wide-loose@3`
both stand began failing, and `extended@14` vanished. "Fixes the screenshot, breaks the
semantics" is exactly the trade this project forbids. Collapsed ones are counted in
`dropped`, so the footnote reports them as hidden — never silently lost.

**Measured after the fix, on all three drawers: 0 real overlaps** (from 5), callout boxes
6 → 2 per chart, 0 page errors. `test_chart_annot` **73/73 PASS** (was 71 checks / 4 fail).

**One fixture of mine was itself wrong, and said so.** My new "structural kinds are not
collapsed" fixture placed the two kinds **3 bars apart**, which is inside the 5-bar window,
so `outside-bull` was dropped by the WINDOW rule — correct behaviour that I mislabelled as
a collapse failure. Re-spaced to 6 bars apart. **A test that fails for a reason other than
the one it claims to test is worse than no test**, because it will be "fixed" by weakening
the code.

**The gate caught a stale receipt, correctly.** After the rebuild `desk_v2_gate` went
FAILED on exactly 3 assertions: "the mode-parity/explore/journal probe ran against THIS
artifact" (29,009,363 vs 29,011,256). That is the anti-stale rule working, not a
regression. Re-ran all three probes plus the owner-gate shots against the new build:
**138/138 PASS**, 6 images, 0 page errors. The Step 7 packet is now on the FIXED build, so
the owner is not being asked to judge a screenshot that predates the fix.

## DEC-042 — Pillar A's KPI is now COMPLETE and machine-readable (2026-09-26)
Master §11.1 sets the KPI as *"per cell, validation mean R with its 90% CI, reported by
regime × liquidity bucket (Pillar C) × entry style"*, and gates the whole programme:
*"No alpha claim is allowed anywhere in the tool before this exists."*

A machine check of the sidecar found the **liquidity dimension missing** — the sidecar that
`config/gates.json` and every downstream consumer reads had no liquidity field at all, so
the KPI read as absent while the MARKDOWN report looked complete. **Same class as DEC-035
and DEC-036: the number existed somewhere the consumer could not see.** The buckets were
collected into `val_liq_buckets` and scored into `liq_results`, and reported to the report —
but never emitted.

Fixed by emitting them into `design/data/EDGE_TABLE_V2_CELLS.json`. The write was moved to
*after* the buckets are computed — the sidecar was being written before, so filling the
dict in place would have shipped an empty one, which is the same fault in a new place.

**Pillar A KPI, complete, on the corrected R column (`r_geo_floored`, trusted):**

| liquidity bucket | trades | cells | KEEP | REJECT | INSUFFICIENT |
|---|---:|---:|---:|---:|---:|
| ₹0.5–2 Cr (illiquid) | 476,120 | 616 | **60** | 269 | 287 |
| ₹2–5 Cr | 380,475 | 623 | 17 | 284 | 322 |
| ₹5–10 Cr | 302,746 | 602 | 25 | 254 | 323 |
| ₹10–50 Cr | 536,501 | 609 | 24 | 347 | 238 |
| ₹50+ Cr | 430,838 | 581 | 27 | 323 | 231 |

**153 KEEP cells across buckets**, every one with a 90% CI; largest bucket-KEEP mean
**+0.6008R [+0.3256, +0.8763]** on n=288. Main tally unchanged at **172 KEEP / 360 REJECT
/ 98 INSUFFICIENT** — the fix added a dimension, it did not move a verdict.

**The shape of this is worth the owner's attention.** The edge concentrates in the
**ILLIQUID** bucket (60 KEEP cells at ₹0.5–2 Cr versus 17–27 in every liquid bucket). That
is the opposite of where a capacity-constrained desk should want it: Pillar C's liquidity
gate and a 2,576,290-episode simulation both assume fills are achievable at the quoted
size. **A concentration in the least liquid names is a candidate explanation for part of
the edge, not a reason to trade it harder** — it is exactly the signature of slippage the
slippage ladder (master §11.5) is meant to price, and that ladder has not been run. This is
an observation to carry into the Pillar A validation programme, not an alpha claim.

`config/gates.json` rebuilt: **172 of 630 admitted, 23 policies, integrity OK**, attacks
10/10.

## DEC-043 — the slippage ladder answers DEC-042's question, and the answer is largely NO (2026-09-26)
Master §11.3 specifies bucket slippage on top of the 0.35% round trip — per side
0.50% / 0.30% / 0.15% / 0.05% / 0.02% for the five liquidity buckets, with a 2x
sensitivity run. It had never been run. DEC-042 found the edge concentrated in the
illiquid bucket and flagged that as the signature of unpriced slippage.

**New: `tools/slippage_ladder.py`, with `tools/test_slippage_ladder.py` 19/19.**
Slippage is added ON TOP of the recorded `r_geo_floored` — it never replaces a recorded
cost. The drag is `s x (exit + entry) / risk`, so it scales with how TIGHT the stop is: a
1% stop carries 10x the drag of a 10% stop. A fixture pins that the cost is symmetric in
rupees and **does not hit losers harder**, which is the one way a cost model could quietly
tune a result.

**The result, on 763,015 admitted-cell episodes inside a defined bucket:**

| bucket | n | before | after 1x | drag | 1x | after 2x | 2x |
|---|---:|---:|---:|---:|---|---:|---|
| ₹0.5–2 Cr | 219,641 | — | **−0.0682R** | +0.164 | **FAILS** | **−0.2317R** | **FAILS** |
| ₹2–5 Cr | 143,074 | — | −0.0038R | +0.072 | FAILS | −0.0762R | FAILS |
| ₹5–10 Cr | 99,279 | — | +0.0344R | +0.031 | SURVIVES | +0.0030R | **FAILS** |
| ₹10–50 Cr | 168,811 | — | +0.0315R | +0.011 | SURVIVES | +0.0208R | SURVIVES |
| ₹50+ Cr | 132,210 | — | +0.0200R | +0.005 | SURVIVES | +0.0152R | SURVIVES |

**The illiquid bucket goes NEGATIVE.** The bucket holding 60 of the 153 KEEP cells in
DEC-042 does not merely thin out — it turns into a loser once a realistic fill cost is
charged. **DEC-042's hypothesis is confirmed: that concentration was substantially a fill
assumption, not an edge.** The liquid buckets (₹10 Cr and above) survive the full 2x
sensitivity. The ₹5–10 Cr bucket survives 1x and dies at 2x, which is the honest reading:
a thin margin, not a robust one.

**Per cell: 151 tested with >= 250 episodes · 60 survive 1x · 31 survive 2x.**
The surviving 60 are dominated by the SAME illiquid bucket (50 of 60) and by BASE_ON_BASE
and HVC_RECLAIM. The largest, BASE_ON_BASE BULL/E1/P6 at n=34,031, is +0.0333R after
slippage with ciLo +0.0193 — real, but a hair's breadth, not a margin.

**Why both readings are reported.** The bucket AGGREGATE is −0.0682R while individual
cells in that bucket show positive ciLo. That is not a contradiction: the survivors are
the cells whose pre-slippage edge was large relative to their drag, and the bucket
aggregate is dragged negative by the many cells that were thin. **The honest summary is
that the liquid buckets carry a small, robust edge and the illiquid bucket carries a
mix of a few strong cells and a large number that cost more to fill than they earned.**

**Excluded and counted, never zero-filled:** 2,061 episodes had no finite R after the
0.10-ADR risk floor, and **600,746 admitted episodes had ADTV below ₹0.5 Cr — outside
every defined bucket.** Those 600,746 are a large share of the admitted set and they are
NOT scored here, because a bucket slippage rate cannot honestly be assigned to a name with
no defined liquidity band. Assigning them the cheapest rate would have flattered the
result. **This is a real gap in the data, not a modelling choice, and it needs the owner's
decision** (master §11.3 defers the lower liquidity line to the owner).

**No alpha claim follows.** §11.3's decision the study informs — whether any family earns
a lower liquidity line with a <= 1% ADTV position cap — cannot be answered affirmatively
for the illiquid bucket, because that bucket does not survive its own cost. The tool must
not promote a lower liquidity line on these numbers.

## DEC-044 — the slippage ladder is now an ADMISSION requirement: 172 cells -> 60 (2026-09-26)
DEC-043 produced the ladder and then stopped at a report. That was half the job: the
gates were still admitting **172 cells on pre-slippage statistics**, including 112 that
cannot survive a realistic fill cost. An edge that costs more to enter than it pays is
not an edge the desk can trade, so admission has to require surviving the cost.

**`tools/build_gates_json.py` now requires the ladder, fail-closed.** A cell is admitted
only if it is KEEP, n >= 250, `ciLo > 0`, **and** it survives the §11.3 bucket slippage at
1x. Two further guards:
- the ladder must have been run on the **same** outcome column as the cells (a ladder on a
  different column would be testing a different question);
- if `SLIPPAGE_LADDER.json` is **absent**, the builder FAILS rather than admitting
  everything — an unrun study is not a passing study. This is the same rule that keeps G5b
  and G3 fail-closed.

**Result: `cells evaluated 630 · admitted 60 · not admitted 570`**, by reason
`{'fails the Pillar C slippage ladder': 112, 'verdict=INSUFFICIENT': 98, 'verdict=REJECT': 360}`.
Policy matrix falls from 23 family x regime pairs to **11**.

**This is a 65% reduction in admitted edge, and the single most consequential number in
the lane.** It is stated plainly rather than presented as a refinement: most of what
looked like validated edge does not survive being filled.

**The tension, reported rather than resolved by convenience.** 50 of the 60 admitted cells
still sit in the illiquid ₹0.5–2 Cr bucket whose AGGREGATE is −0.0682R. Both facts are
true and the per-cell result is the honest one: the surviving cells are genuinely strong
(**48 of the 50 have `ciLo > 0.01R`, a real margin, not a statistical hair**) and several
are large — BASE_ON_BASE BULL/E1/P6 at n=34,031 keeps +0.0333R with ciLo +0.0193, EP
BULL/E2/P1 keeps +0.3135R with ciLo +0.2149. The bucket aggregate is dragged negative by
the many thin cells that fail. **A desk can trade a named strong cell in an illiquid
bucket; it cannot trade "the illiquid bucket".** Both statements are in the record.

**What still needs the owner, and cannot be decided here:** §11.3 defers the lower
liquidity line to the owner, and **600,746 admitted episodes have ADTV below ₹0.5 Cr** —
outside every defined bucket, excluded from the ladder rather than assigned a rate. If
those names are meant to be tradeable, the buckets need extending downward and the ladder
re-run; if not, they should be gated out explicitly rather than left unclassified.

## DEC-045 — the portfolio ablation was WRONG twice; it is reported as NOT RUN, not tuned (2026-09-26)
Master §11.5 requires every cap reported with and without, and a promotion only if Sharpe
improves AND p90 max drawdown does not rise. `tools/portfolio_study.py` was written and
run, and **its first two outputs were both false and both said PROMOTE.** Neither is
being used.

**Fault 1 — the book was a fiction.** A flat ₹2,000 risk per trade summed into a ₹100,000
start across 395,441 episodes is ~650x leverage. The curve finished at **₹135,485,799 — a
1,355x return** no desk could hold, and a max-drawdown percentage computed on a curve that
large reported **16,436%** with a p90 of **9×10²⁰%**. The promotion rule was reading noise.
Fixed: the book now obeys the §11.5 open-risk cap (8% of current equity), dropping
**383,788** trades for no headroom — counted, never queued and never silently resized.

**Fault 2 — metrics were fed P&L, not equity.** `build()` returns per-session P&L; the
metrics need a running equity. So a session showing −₹3,000 read as a 17,058% drawdown.
Fixed: equity = start capital + cumulative P&L.

**And then the honest result, which is the reason this is NOT RUN:**

| arm | trades | Sharpe | verdict |
|---|---:|---:|---|
| A uncapped | 11,493 | **−0.679** | — |
| B + cap 2 per symbol | 10,007 | −0.661 | the tool said PROMOTE |
| C + regime scaler | 10,007 | −0.661 | the tool said PROMOTE |

**The book is ruined: min equity −₹17,565,163 on a ₹100,000 start, `ruined: true`.** The
promotion verdict is suppressed because a ruined book cannot satisfy a Sharpe rule.

**Why it is ruined, and this is the real finding.** The 395,491 admitted episodes average
**+0.171R**. The 11,493 the open-risk cap keeps average **−0.769R with a 14% win rate**.
The cap sorts by exit day and fills the first 8% of headroom, so it keeps whatever
arrives first in each window — a **biased sample**, not a random one. So the ablation as
written measures **selection, not the cap**, and neither the promotion verdict nor the
Sharpe comparison is answerable in this form.

**Decision: the portfolio study is reported as NOT RUN and its PROMOTE verdicts are
withdrawn.** The fix is a selection question, not a metric question, and it is not mine to
resolve by loosening the cap until the number improves — that is precisely the tuning this
project forbids. Two things are needed and both are outside what I should decide alone:
1. a **defined selection rule** for a book — rank by strength and take the best N per
   session, or take all and cap exposure per name, or randomise and average;
2. whether a cell with mean R > 0 but a mostly-losing episode distribution is intended to
   be tradeable at all. **A KEEP cell whose individual episodes are 86% losers is a
   different object from a KEEP cell that wins half the time**, and the gates do not
   currently distinguish them.

**What is NOT in doubt and is recorded:** the caps, the metrics, the calendar inference
(exit day = session + hold_days, since the artifact stores no exit date), and the
un-implemented §11.5 correlation rule — the 60-session 0.7-correlation cap is reported
**absent**, not approximated, because the artifact carries no return history and an
approximate correlation would cap the wrong pairs silently. Arm B is also a per-SYMBOL
stand-in for the per-industry cap, labelled as such.

## DEC-046 — the hit-rate question is ANSWERABLE from data, and EP is the outlier (2026-09-26)
DEC-045 asked the owner whether a KEEP cell with a positive mean but a mostly-losing
episode distribution is intended to be tradeable. Half of that question is arithmetic, so
it was measured rather than argued: **`tools/cell_hit_rate.py`**, on 213,249 admitted
validation episodes across all 60 admitted cells.

**The admitted set as a whole: 49.5% hit rate, mean +0.2819R, MEDIAN +0.0000R.** The
median being *exactly* zero is the finding — half of all episodes are flat-or-losing and
the mean is carried by a tail of large winners.

- **30 of 60 cells hit below 50%.**
- **24 of 60 have a NEGATIVE median R** while their mean is positive. Those 24 carry
  46,409 episodes; the 36 with positive medians carry 166,840.
- Hit rate across cells ranges **30.7% to 59.1%**, median 50.1%.

**It is almost entirely one family.** **18 of the 24 negative-median cells are EP**, and
the six worst cells by hit rate are all EP:
`EP BULL/E2/P2` and `P3` at **30.7% hit, mean +0.3588R, median −0.2000R**; `EP CHOP/E2`
at 32.8%; `EP BULL/E2/P4` and `P5` at 33.2%. Meanwhile the largest cells are sound:
`BASE_ON_BASE BULL/E1/P6` at n=29,144 hits **52.5%** with median **+0.1766R**, and
`HVC_RECLAIM BULL/E1/P6` 53.2% / +0.2200R.

**What this means, and what it does not mean.** A ~31% hit rate with a +0.36R mean is a
real strategy SHAPE, not a defect: the winners are large and the losers are small and
capped at −1R. That is how a trend-following edge is supposed to look. **It is also exactly
the distribution that ruined the portfolio book in DEC-045** — any selection rule that
filters on R, or any cap that fills by exit order, systematically discards the winners and
keeps the losers. The two findings are the same fact seen twice.

**Deliberately NOT gated.** `cell_hit_rate.py` changes no verdict and invents no
threshold. Whether a sub-50% hit rate disqualifies a cell, or is a legitimate payout
profile to be sized for, is the owner's decision (master §10.2). What the tool does is make
the distinction visible instead of letting a positive mean speak for a cell whose typical
trade is a loss.

**The selection rule for the book (still open, now better informed):** any rule that ranks
on expected R will systematically thin the EP family, and any rule that ranks on hit rate
will systematically overweight the BASE/HVC cells. Those are different books with different
risk, and choosing between them is a risk-appetite decision, not a modelling one.

## DEC-047 — close Step 7 autonomously; Data Health must tell the truth and own one screen (2026-09-27)

The completion handoff left Step 7 waiting for owner sign-off. The scheduled-job instruction
for this run explicitly supersedes that wait: routine owner gates must be decided logically,
recorded, and executed without pausing. The acceptance evidence is now complete on the rebuilt
`2026-09-25` session: four rendered probes have zero page errors; the Desk gate is 138/138;
the required unit suites are green; All setups is 1,768px against 3,000px; and the final
screenshots were inspected rather than inferred from source.

**Decision:** close Step 7 for this build. Future visual regressions still fail the rendered
checks; this is not permission to self-approve an uninspected screen.

The visual pass found two concrete Data Health defects that the old audit did not test:

1. the payload said surveillance `as_of = 2026-09-23` and build session `2026-09-25`, while
   the screen falsely said `Aligned to session 2026-09-25`;
2. routing to Data Health called the legacy renderer with `STATE.view = "health"`; that view
   fell through to classic cards and reopened a **24,681px `#map`** below Data Health.

**Decision:** the feed's own date is authoritative. Data Health prints both dates and the gap
computed from `DATA.sessionDates`; absent dates state that the distance is unavailable. The
Data Health route does not call the legacy renderer and must expose exactly one content host.
The audit now fails either lie. RED receipts showed the false age and visible surfaces
`["map", "datahealthwrap"]`; the rebuilt GREEN receipt shows the two-session gap,
`visibleSurfaces:["datahealthwrap"]`, `oneScreenOnly:true`, and zero page errors.

Evidence: `design/REPORT_DESK_V2_FINAL_REVERIFY_2026-09-27.md`.
Attribution-ID: attr-satmaps-deskv2-final-20260927-001

## DEC-048 — a stale feed cannot coexist with an all-feeds-nominal message (2026-09-27)

A fresh screenshot review after the canonical rebuild found a contradiction the prior rendered
checks did not cover: Data Health correctly printed surveillance `as_of = 2026-09-23` as two
sessions behind build `2026-09-25`, then its Active Warnings card said `All market feeds and
breadth series are nominal.` Both statements were visible on the same screen.

**Decision:** Active Warnings is an aggregate, not an MBI-only ternary. It now lists each known
warning independently. Surveillance gets an explicit warning when its source date is behind,
ahead, missing, or cannot be located on the build's session calendar. The nominal sentence is
allowed only when the warning list is empty. The Step-5 rendered audit reconstructs the gap from
the payload and fails when the warning text contradicts it.

The assertion was pinned RED on the shipped behavior (`surveillanceWarningHonest: false`, audit
exit 1), then turned GREEN after the rebuild (`true`, exactly one visible Data Health surface,
zero page errors). The fresh screenshot shows the two-session warning and no nominal claim.

Evidence: `design/REPORT_DATA_HEALTH_WARNING_FIX_2026-09-27.md`.
Attribution-ID: attr-satmaps-datahealth-warning-20260927-001

## DEC-049 — do not churn a closed SETUPS fix because the scheduled prompt is stale (2026-09-27)

The scheduled prompt named All setups at about 4,972px as the current open item and proposed moving
`#fz-zone` and `#nl-strip` off that screen. That decision and implementation already exist in DEC-020:
both blocks remain in the document but are scoped out of `#radarwrap`; TODAY carries the three focus
plans and the All-setups New listings tab carries the listing data.

Fresh measurement before rebuilding was **1,768px against 3,000px**. The canonical rebuild produced
the same **1,768px**, with `#fz-zone` and `#nl-strip` both at 0px on SETUPS, 12 visible rows at 95px,
and 1,232px headroom. The rendered screenshot showed the list painted with no overlap or clipping.

**Decision:** treat the prompt's 4,972px blocker as stale state, preserve the already-correct scoped
solution, and make no product-source edit merely to create activity. Close this tick by rebuilding and
revalidating the actual artifact. This avoids deleting facts, duplicating the move, or destabilising a
screen that now meets its budget.

Evidence: `design/REPORT_DESK_V2_CRON_REVERIFY_2026-09-27.md`.
Attribution-ID: attr-satmaps-deskv2-cron-reverify-20260927-002
