# SatMaps — MASTER SPEC (Desk · Engine · Lab)

Author: Claude Opus 5.5 · Date: 2026-09-26 · Attribution-ID: `attr-satmaps-master-spec-20260926-001`
**This is the single entry point.** Every other SatMaps design doc is now an **annex** (detail) or **historical** (§9 index). **On any conflict, this file wins.**
**Audience:** the coding agent (build) and the owner (decisions in §10).
**Inputs consolidated:**
- the 2026-09-22 → 09-26 specs;
- the agent's `HANDOFF_PAUSE_2026-09-26.md`;
- `AUTONOMOUS_DECISIONS_2026-09-23.md` and `_2026-09-26.md`;
- `NIGHT_WAVE_CLOSURE_2026-09-23.md`;
- `MD_COVERAGE_AUDIT_2026-09-23.md`;
- the owner's instructions in chat.

---

## 0. Why this document exists

The tool kept growing: 10+ detector families, 8 Pro views, 4 Beginner steps, 6 model/agent layers and ~15 overlapping specs. Each piece was reasonable; together they add noise. The owner asked to **simplify while staying smart and still exploring every avenue.**

**The answer: split the product in two.**
- **Desk:** small, fixed, calm. What the owner uses every evening and morning. Only proven things.
- **Lab:** unlimited. Every idea lives here as a hypothesis with a test. Exploring is cheap; showing is expensive.
- **Engine:** the one pipeline both read from.

**Owner context that shapes every choice:**
- ₹1.5L account; wants fast growth with measured risk; momentum instinct and good exits.
- Known leaks: **late entries, late exits, micro-size, over-trading.**
- Market is currently CHOP/BEAR, and famous setups bought at the trigger showed no edge (09-22 → 09-23 scorecard: triggered names median −0.05% from fill, 48.4% closed above).
- Standing rules: no fabricated numbers · method-first screens (scan → entry → size → manage → exit) · Words mode for beginners · honesty layer on every screen · never touch ports 8181 / 4173 · every task appends to `design/MODEL_WORK_LOG.jsonl`.

---

## 1. Architecture

```
            ┌──────────────────────────── ENGINE (one pipeline, LLM-free) ────────────────────────────┐
 NSE EOD ─► │ fetch → build payload → detectors (any number) → structure labels → plan maths → gates  │
            │   → edge table / models (shadow until promoted) → Focus Zone → scorecard → logs         │
            └───────────────┬───────────────────────────────────────────────┬────────────────────────┘
                            ▼                                               ▼
                 DESK (4 screens, fixed budget)                   LAB (everything else)
          Market · Focus · Positions · Review               research harness · studies · views ·
                                                            candidates · models in shadow
                            ▲                                               │
                            └──────── PROMOTION (evidence report → owner's quoted approval) ◄┘
```

### 1.1 Rules of the split
| Rule | Detail |
|---|---|
| **Everything new starts in the Lab** | a detector, scanner, model, view, metric, agent. Its entry is one row in the Lab queue (§7) with a hypothesis and a test |
| **Promotion** | Lab → Desk only with (a) an evidence report from the research harness (§7.1) that passes its stated keep rule, and (b) the owner's quoted approval in `design/GATE_CHANGELOG.md` |
| **One in, one out** | the Desk never exceeds the complexity budget (§1.3). Promoting something may require removing something |
| **Sunset** | a Desk element whose ablation shows no value for 3 months is proposed for removal |
| **Detectors are inputs, not screens** | any number of detectors may feed the gates and models; the Desk shows at most **4 house families** (§4.3) plus structure labels |
| **Models in shadow** | model and Jev scores appear on the Desk only as grey `shadow` chips until promoted (§4.7) |

### 1.2 Engine law
- **LLM-free nightly path.** Fetch and build run as plain Python under Windows Task Scheduler. No LLM or agent is ever required for tonight's page. Evidence: the Hermes heartbeat cron failed for ~2 days with `HTTP 429: Go usage limit exceeded` and half-built a misnamed artifact (AUTONOMOUS_DECISIONS_2026-09-26 DEC-002).
- **One writer.** Exactly one process writes `market_map_<session>.html`. **Every checkpoint states the SESSION it proved, never the filename** (a 23 Sep payload was found under a 25 Sep filename; DEC-001).
- **Rebuild last:** the artifact is newer than every source file, logged (R6).
- **One formula, one place** (R5): plan maths in `levels.js` / its Python port on shared test vectors; everything else in one named function.

### 1.3 Desk complexity budget (measured by `tools/visual_audit.cjs`; a failure blocks promotion)
| Budget | Limit |
|---|---|
| Desk screens | **4** (+ a `Lab ▾` menu, a mode toggle, Settings) |
| Header + pulse strip height at 1600×1000 | **≤ 140px** |
| Names in the Focus Zone | regime cap: BULL 8 · CHOP 5 · BEAR 3 |
| Competing numbers for one concept | **1** (e.g. one RS display per context; 20d and 63d shown as a pair only in Lab views) |
| Banned jargon in Words mode | **0** |
| Status words per card | **1** status pill + at most 2 badges |
| Default mode for a new visitor | Words |

---

## 2. Current state (2026-09-26, measured; the agent re-verifies before building)

| Area | State | Source |
|---|---|---|
| Latest artifact | `market_map_2026-09-25.html` (00:57, 28.7 MB). **Its session is disputed:** top-level `"session":"2026-09-23"` in the payload (checked 2026-09-26), while other blocks say 09-25; the pause handoff says 09-25; DEC-001 says 09-23. **Treat it as unproven; rebuild first** (Wave 0) | this check + DEC-001 |
| Bhavcopies | through `25092026` on disk; `26092026` → HTTP 404 (Saturday); **no automatic fetch** | pause handoff §0, §3.6 |
| Plan maths | M1–M6, `below` state, target guard, XP suspect rule, entry styles E1–E3 in `computeLevels` (96 tests passing per the agent) | pause §1 |
| Focus Zone (Part K) | built: full card rows, one status per card (`Extended — wait` when the close is through the trigger), wide stops excluded, zone log. RS-leader and Young-IPO cohorts place nobody (reasons logged) | pause §1 |
| Scorecard | `tools/score_calls.py` reproduces 09-22 → 09-23. **Style outcomes (E1–E3) not added**; track record generated 2026-09-22 (stale) | pause §3.4 |
| Hero map | Pro `map` view + strata built; semantic zoom L1/L2 partial (tiers C/D incomplete); Checkpoint HM not run; R-ladder entry label not style-aware; hard to find from Words mode | pause §2–§3 |
| Chart annotations C7 | defaults `tight` + `breakout` (DEC-004); the owner's 10-chart agreement test is **open** | DEC-004, night-wave closure |
| Engine core | **not started:** data-review Gates A/C queued; `tools/trade_sim.py` missing; policy file unfrozen (18 combos); no `trades_16y`, no edge table, no `config/gates.json` | pause §4 |
| Models / Jev / Grokbot | spec only; Grokbot deferred by the owner | ML spec, owner |
| Self-signed gates | K · S · FZ · TGT signed by the orchestrator under DEC-002 | night-wave closure |

---

## 3. Binding build rules (restated from uplift Part 0; canonical here)
- **R1** Every number has a named source field and a formula written in a spec; no formula → ask, never infer.
- **R2** Read element ids from `shell.html`.
- **R3** Null is never zero (`—` + a reason).
- **R4** Values never animate.
- **R5** One implementation per formula.
- **R6** Rebuild last.
- **R7** Every visual item ships a first-paint clip and an interaction clip.
- **R8** Gates, reconciled with DEC-002 (§10.1).
- **R9** Fixtures come from live rows.
- **R10** 0 overlaps, 0 clipped text.
- **R11** Reduced motion keeps every feature.
- **R12** ≥ 55 fps median; no long task > 50ms.
- **R13** Build exactly what is specified; extras go in the Lab queue as `proposed`.
- **R14 (new)** Every checkpoint names the session it proved.
- **R15 (new)** No LLM in the nightly path.
- **R16 (new)** The Desk budget (§1.3) is a test, not a guideline.

---

## 4. ENGINE

### 4.1 Data (nightly, LLM-free)
1. **Task Scheduler job `SatMaps-Nightly` at 19:30 IST**, retries at 20:30 and 21:30:
   - download `https://archives.nseindia.com/products/content/sec_bhavdata_full_DDMMYYYY.csv` with a browser User-Agent (NSE rejects the default);
   - validate that the content date (`DATE1`, note the leading space) equals the requested session;
   - run `python tools/fetch_surveillance.py`;
   - run `python build_theme_matrix.py`;
   - run `score_calls.py <prev> <session>`;
   - append `design/data/nightly/<session>.json` (steps, exit codes, durations, artifact sha, the session proved).

   No trading day (404 on a weekend/holiday) → log `no session`, exit 0.
2. **Freshness badge** everywhere: `data to <session>`. The pulse strip turns `--caution` `STALE — n sessions behind` when a newer bhavcopy exists on disk than the artifact's session.
3. **16-year data gates** (annex: `SETUP_ANALYTICS_METHODOLOGY_AND_DATA_REVIEW_2026-09-22.md`):
   - **Gate A:** the 2025-05-06 … 06-19 hole; market-calendar joins; corporate actions / identity (10,894 rows > 5pp); `-RE` exclusion.
   - **Gate C:** episode dedup, as-of tests.

   The ML spec §3.1 **fast path** may unblock the simulator; the full Gate A must close before anything reaches *gate* level.
4. **Index closes** (NIFTY 50, NIFTY MIDCAP 100, NIFTY MIDSMALLCAP 400, INDIA VIX) for RS-line, regime and ML features (ML spec §4.3).

### 4.2 Plan maths (built; keep green)
- `computeLevels(row, {entryStyle, profile})`: entry states `below / at / extended / chase / wait`; entry-based stop geometry; stop room; liquidity cap; target guard; R:R.
- Entry styles:

  | Style | Rule | Interim default (all labelled `not validated`) |
  |---|---|---|
  | **E1** | buy-stop at the trigger | BULL |
  | **E2** | strong close: after 15:15, only if ≥ trigger, in the top 30% of the day's range, ≤ trigger + 0.5 ADR; sized at the worst allowed fill | **CHOP** |
  | **E3** | retest limit at the trigger for 3 sessions | **BEAR** |

  Annex: `HERO_MAP_AND_ENTRY_STYLES_2026-09-24.md` §4.
- **Risk profiles:** standard (2% all grades, 25% position cap) and aggressive (3·2·1% by grade A/B/C; 35% first entry / 50% combined; max 4 positions; 12% open-risk cap; drawdown brake at −10% / −15%; one add-on at +1R). Annex: `AGGRESSIVE_PROFILE_SPEC_2026-09-23.md` (rev 2).
- **Pivot freeze (moved here from the Lab as a bug fix):** a published base keeps its `baseHi` until a breakout, a close below `baseLo`, or 150 sessions (annex: QCOIL §8.4, fixture QR2). The RACLGEAR evidence: the pivot was redrawn almost daily, from 1,510.1 to 1,927.7.

### 4.3 House families (the Desk shows only these four)
| House family | Detectors mapped in (current + Lab candidates when promoted) |
|---|---|
| `BO_5STAR` (base → tight → breakout) | FLAT_BASE_CHEAT, BASE_ON_BASE, SQUEEZE · Lab: SHAKEOUT_TIGHT, POST_BREAKOUT_PULLBACK, YOUNG_BO, ANTS, MB4 |
| `RS_PB` (RS pullback / reclaim) | MA_PULLBACK, MA_RECLAIM, HVC_RECLAIM, AVWAP_PP with RS ≥ 80 |
| `FLAG_IPO` (young IPO bases) | the Kedia IPO types (uplift K1.2 + the fresh-IPO radar addendum) |
| `EP_FAM` (catalyst) | EP, EP_DELAYED (with earnings-feed quality) · Lab: EP_LONG_BASE |

Everything else (UNDERCUT_RALLY on its own, UNVERIFIED surges, etc.) is `OTHER`: Lab-only, never in the Focus Zone. File: `config/families.json`. House rule (from the SatTrades spec): **no fifth family** until two families each have ≥ 30 closed samples with positive expectancy after costs.

### 4.4 Structure labels (what is developing; never a filter)
Computed per name; shown as a pill and drawn on the chart:
- `Coil` (20D range coil)
- `Momentum burst` (22D ≥ +20%)
- `Trend acceleration` (66D ≥ +40% + tight closes)
- `High hugger` (≥ 95% of the 52W high + tight)
- `Young breakout` (first day)

Annex: `QCOIL_GATE_CANDIDATE_2026-09-26.md` §0–§1. **The scanner shortlists; chart reading and the detectors identify the setup.**

### 4.5 Simulator and labels
Annex: `TRADE_EDGE_16Y_PLAN_2026-09-23.md` §3–§6 + ML spec §3.
- `tools/trade_sim.py`: exit policies **P1–P7** (P7 = +1.5R target / −1R / day-10 time stop) × entry styles **E1–E3**; conservative fills; costs of 0.35% round trip.
- The owner freezes `trade_sim_policies_v1.json` at **Gate T0** before the first run. Output: `history/trades_16y.parquet`.
- **Frozen split:** discovery 2010–2019, validation 2020 → cutoff, used once per version.

### 4.6 Gates and the edge table
Annex: `SELF_LEARNING_GATES_AND_GROKBOT_V1_2026-09-24.md` §2–§8.
- Ordered gates **G0** data → **G1** regime edge (mean R CI lower bound > 0, not the median) → **G2** capacity → **G3** stop geometry + stop sweet spot → **G4** structure → **G5** stock fit (character + shrunk Stock DNA) → **G6** risk budget → (**G7** model/Jev, only after promotion).
- The first failing gate is the reason shown.
- Fail-closed. Blocked names are visible in the Lab list, never in the Focus Zone.
- `config/gates.json` is versioned with a SHA stamped in the payload, plus a pre-commit hook and a nightly hash check.
- Auto-**downgrade** on live drift; never auto-upgrade.

### 4.7 Models (all in shadow at first)
Annex: `ML_DL_RL_JEV_BUILD_SPEC_2026-09-26.md`.
- **M2** meta-label (LightGBM, calibrated P(take));
- **M3** ranker (orders the Focus Zone);
- **M4** 60-bar CNN embedding (kept only if it adds);
- **M5** RL exposure sizer (exact replay; inside the profile caps);
- **M6 Jev:** anonymised, historical calibration first (~3,000 validation episodes, ≈ $0.15);
- **ladder:** shadow → advisory → gate, each with owner approval; gate level also needs 40+ live sessions inside the validation CI.

### 4.8 Agents (deferred)
Grokbot (the xAI API + Telegram operator) is **deferred by the owner**; its spec stays in the self-learning annex §9. Whatever agent comes later **supervises**; it never writes the artifact or changes gates (§1.2).

---

## 5. DESK — four screens

> **§5 (DESK) is superseded by `DESK_V2_REBUILD_SPEC_2026-09-26.md`** (owner feedback 2026-09-26: screens are overloaded and buggy). Desk V2 = one TODAY screen + a drawer + Explore; MBI market health; kill list; manifest-enforced UI.



**Navigation:**
- **Words mode:** a stepper of 4 steps: `1 Market · 2 Focus · 3 Positions · 4 Review`.
- **Numbers mode:** the same 4 tabs, plus `Lab ▾` (every other view) and Settings & Gates.
- Both modes show the pulse strip (§5.0). Default for a new visitor: Words → Market.

### 5.0 Pulse strip (every screen; built, keep)
Regime word + `since <date>` · XP value + band · net breadth · % above 50DMA + 20-session spark · portfolio heat vs cap · data chip `EOD <session>` + the stale / surveillance chips. Each item opens its detail (in the Lab for breadth instruments). **Change:** show the gates version and ML shadow state as a tiny `gates v1 · ML shadow` text once they exist.

### 5.1 Screen 1 — Market ("Should I trade tomorrow, and how hard?")
| Block | Content | Annex |
|---|---|---|
| Tape verdict (one line) | `CHOP since 23 Sep · XP 10.8 LOW · 42% above 50DMA · → fewer, smaller trades; default entry: strong close (E2)` | uplift I1, A3 |
| **Hero map** | full-width treemap; strata tiles; semantic zoom L0 → sector → industry with tiers A–D; Focus Zone names ringed | hero-map spec §1–§3 |
| Theme movers (≤ 5 rows) | only themes with the §13.4 `EMERGING` rule met or a held thrust, with the 5 ticks. **Shown only after the Themes study passes; until then, Lab only** | ML spec §13 |

Moves to the Lab: breadth command (all instruments), flow, RRG, matrix, classic cards, themes table.

### 5.2 Screen 2 — Focus ("What do I buy tomorrow?")
| Block | Content | Annex |
|---|---|---|
| Header | `Focus Zone — <session> · n/cap · regime` + the zone record line (K6) | uplift K |
| Upcoming strip | `Tomorrow: …` / `This week if tightening continues: …` | K5 |
| **Focus cards** (≤ cap) | status pill (one) · house family · structure pill(s) · catalyst line · **`since flagged: +4.2% (day 3)`** (new, from the zone log) · last 5 days · chart with C7 annotations + trigger/stop/target + the structure drawing · WATCH (≤ 3 plain lines) · ALERTS + Copy alerts (style-aware) · ENTRY (style + rule + numbers) · STOP · SIZE · EXIT (`default, not validated` until `DATA.edge`) · DROP IF · shadow chips `ML 0.62 · #3 · Jev 4★ 0.71 · shadow` | uplift K3, hero §4.4, ML §9.3 |
| Fresh-IPO radar (≤ 3 compact rows) | discovery only; feeds a Young-IPO card only when its readiness gates pass | fresh-IPO addendum |
| `Show all setups (Lab)` link | the full READY / ALMOST / NOT TRADEABLE list | uplift Part A |

The empty state is a valid answer: `Nothing high-confidence for tomorrow. In a CHOP tape that is a normal answer. Closest: <name> — <status>`.

### 5.3 Screen 3 — Positions (NEW) ("What do I do with what I own?")
**Why:** the owner's biggest measured leak is late exits, and the tool has no screen for managing open trades.

**Journal (input):** `design/data/journal.jsonl`, one line per action. **Log trade** button on every Focus card, drawer and position row.
- **Target: ≤ 10 seconds.** Symbol, qty and price are prefilled from the plan shown, as are stop and style (editable).
- **Fields:** `ts, sym, action (buy|add|sell|stopMove|skip|override), qty, price, stop, houseFamily, entryStyle, planHash, modelVersions, scoresShown, override (bool), overrideNote (required when override)`.

**Nightly position engine (Python, deterministic)**, for each open position:
- `entry, qty, stop, R/share = entry − initialStop, close, openR = (close − entry)/R, mfeR, daysHeld, riskNow = qty × max(0, close − stop)`;
- `planPolicy` = the exit policy stored at entry (from `DATA.edge` when promoted, otherwise the regime default).

**Next action** (first match wins; each rule is shown with its numbers):

| # | Condition | Action text |
|---|---|---|
| 1 | today's low ≤ stop | `Stop hit at ₹X — exit if not already done` |
| 2 | policy has a time stop and `daysHeld ≥ 3` and max close < entry + 0.5R | `Time stop — exit (not +0.5R by day 3)` |
| 3 | policy has a partial and high ≥ the partial level and the partial isn't logged | `Sell ⅓ at ₹X (+nR)` |
| 4 | close ≥ entry + 1R and stop < entry | `Move stop to breakeven ₹entry` |
| 5 | trail rule met (close < `ema10S` for 10-EMA trails; a new higher low for P6) | `Trail: exit next open` / `Raise stop to ₹X` |
| 6 | add-on allowed (aggressive profile) and close ≥ entry + 1R and no add yet | `Add-on allowed: +n sh at ₹X, stop ₹entry` |
| 7 | otherwise | `Hold — nothing to do (openR +0.6R, day 4)` |

**Screen content:**
- a heat bar (open risk vs the profile cap; exposure vs the cap);
- one row per position: sym · openR · days · the next action (colour by urgency) · Copy alerts (stops);
- closed trades from the last 20 sessions with realised R.

**Overrides:** acting against the next action (e.g. holding past a stop hit) prompts for a one-line note; it is logged and counted in Review.

**Fixtures:** one synthetic position per rule 1–7 (7 cases), with the numbers in the test comments.

### 5.4 Screen 4 — Review ("Is it working?")
| Block | Content |
|---|---|
| Yesterday | the scorecard line: plans vs market; breakouts bought at the trigger; per style E1/E2/E3 (`too early (n<200)` until enough) |
| Focus Zone record | since start: names · triggered · ≥ +1R · stopped · mean R at 10 days (`too early` until n ≥ 30) |
| Your trades | realised R by house family and entry style; win rate; average win / average loss R; **overrides vs system** (your overrides' mean R vs the system action's counterfactual) |
| Evidence status | one line per house family: the `DATA.edge` verdict in tonight's regime (APPROVED / INSUFFICIENT / REJECTED) once the edge table exists; before that, `no measured edge yet` |
| Lab news | at most 3 lines: studies finished this week and their verdicts (from the Lab ledger) |

### 5.5 Chart (shared by Focus, Positions, drawer)
- 120 bars, full-history EMAs;
- C7 annotations (`tight`, `breakout` by default; the rest after the agreement test);
- the structure drawing (§4.4); the R-ladder rail with a **style-aware entry tick** (`E2 max`, `E3 limit`);
- target line; volume colouring.

**Later, from the Lab:** a signal replay (Play replays the last 60–120 bars and drops each label where it fired).

---

## 6. Build order (waves; each wave ends with its checks and a log line)

### Wave 0 — hygiene (do first)
1. Pause/retire the Hermes heartbeat cron as a writer (DEC-002); create the Task Scheduler job (§4.1).
2. Rebuild **2026-09-24**, then **2026-09-25**; prove each session in the payload (`DATA.session`), not the filename.
3. Run `score_calls.py` for 09-23→09-24 and 09-24→09-25.
4. Surveillance refresh.
5. Pulse-strip stale badge (§4.1.2).

### Wave 1 — finish in-flight work
1. Pause handoff §2's six checks on the rebuilt 09-25 artifact (map, L1/L2 zoom, Extended — wait, E3 line in BEAR, WATCH lines, 0 console errors).
2. Hero map: tiers C/D complete (status pill, RS·RV line, Words text, Tier D line, style line, 150ms fade), all inside the 72% band; R-ladder style-aware entry tick; score_calls style outcomes + the Review line; make Market the Words landing (§5).
3. Pivot freeze (§4.2) + fixture QR2 + the RACLGEAR Aug–Sep replay check.
4. `since flagged` on Focus cards.
5. ⛔ **Gate HM:** owner visual approval (clips + screenshots per the hero spec).

### Wave 2 — Desk restructure
1. 4-screen navigation (Words stepper and Numbers tabs) + the `Lab ▾` menu. Move breadth command, flow, RRG, matrix, classic cards, themes table and the full Setups list under the Lab.
2. **Positions screen** (§5.3) + the journal form + 7 fixtures.
3. **Review screen** (§5.4).
4. Complexity-budget audit (§1.3) in `visual_audit.cjs`, failing the build on a breach.
5. ⛔ **Gate DESK:** the owner uses it for 5 evenings; quoted approval.

### Wave 3 — Engine core (the edge)
1. Data Gates A/C (fast path allowed to start; the full A4 before *gate* level).
2. `trade_sim.py` + P7 + fixtures F1–F6 → ⛔ **Gate T0** (the owner freezes the policy file) → the full run → `trades_16y.parquet`.
3. Edge table + stop sweet spots + character + DNA → `config/gates.json` v1 → ⛔ **Gate SL1**.
4. The Focus Zone reads the gates; the Review evidence line goes live.

### Wave 4 — Lab studies (via the research harness, §7.1), in queue order (§7.2)
L1 wave (rows 33–38, §7.2 note) runs first inside Wave 4, after the Wave 3 simulator and pivot freeze.

### Wave 5 — later
Grokbot; skyline / film / rotation arcs; weekly-timeframe scan; signal replay polish.

---

## 7. LAB

### 7.1 Research harness (build in Wave 3, right after the simulator)
- `tools/lab_run.py <idea_id>` reads `lab/ideas/<idea_id>.yaml`: detector module, parameters (frozen), cohort, family mapping, keep rule.
- It generates signals over the 16-year panel (point-in-time, episode-deduped), runs the simulator (P1–P7 × E1–E3), and writes `lab/reports/<idea_id>_<date>.md` from **one template**:
  - n and episodes by regime × period;
  - mean R [90% CI];
  - hit rate; stop-hit %; median MAE; trades per year;
  - comparison vs the named baseline;
  - the configuration counter;
  - the keep rule and its **verdict**.
- It appends `lab/ledger.jsonl`. Review shows the latest verdicts (§5.4).
- **Lab views:** every current non-Desk view stays usable under `Lab ▾`, clearly labelled `Lab — not part of the daily decision`.

### 7.2 Lab queue (priority order; each row = hypothesis → test → keep rule)
| # | Idea | Hypothesis | Test / keep rule | Depends on | Annex |
|---|---|---|---|---|---|
| 1 | Entry styles E1/E2/E3 | in CHOP, E2/E3 beat the intraday trigger | simulator verdict per family × regime; live style scorecard | W3 simulator | hero §4, TRADE_EDGE §4.2 |
| 2 | RS for long bases (R1) | the RS-line high / RS126 / RS252 admits long-base breakouts earlier without lower R | sessions-earlier + validation mean R | index closes | QCOIL §8.3 |
| 3 | POST_BREAKOUT_PULLBACK | a first pullback after a breakout is the best "add / enter" point in a trend | family verdict; RACLGEAR plan check | pivot freeze | QCOIL §8.5 |
| 4 | SHAKEOUT_TIGHT (Brahmastra) | waiting for tightness after a shakeout cuts stop hits ≥ 15pp vs UNDERCUT_RALLY in CHOP | paired head-to-head | W3 | ML §14 |
| 5 | Earnings-quality EP + EP_LONG_BASE | Good+ results and long bases above the EP low beat raw surges | family verdicts; needs point-in-time results history for the full test | earnings feed / PIT results | uplift K1.1, QCOIL §8.6 |
| 6 | QC structure labels | some developing structures (hugger, coil…) pay better in CHOP | per-structure report | W3 | QCOIL §0, §5 |
| 7 | Emerging themes + theme leaders | the §13.4 rule predicts 21-day relative strength | theme study; Theme-leader cohort only if it passes | W0 fresh data | ML §13 |
| 8 | M2 meta-label | P(take) ≥ threshold beats the gates alone | validation economic test + calibration | W3, features | ML §5 |
| 9 | Jev calibration | Jev adds information beyond M2 | 3,000-episode anonymised test | Jev access (owner) | ML §9 |
| 10 | M3 ranker | orders the Focus Zone better than rule K4 | top-5 mean R | 8 | ML §6 |
| 11 | M4 CNN embedding | adds to M2 | M2 vs M2+E | 8 | ML §7 |
| 12 | M5 RL sizer | beats graded sizing at equal-or-lower p90 drawdown | replay + bootstrap | 8, 10 | ML §8 |
| 13 | YOUNG_BO; QC core gate; Leaders tag | quality filters improve R without starving the list | gate tests | W3 | QCOIL §5, TRADE_EDGE §7 |
| 14 | Aggressive profile | graded 3·2·1% beats flat 2% at an acceptable drawdown | portfolio study (TRADE_EDGE Study 4) | W3 | aggressive spec |
| 15 | Weekly-timeframe structure scan | weekly structure adds a longer-horizon lens | per-structure report | panel | (new) |
| 16 | Deep-dive corpus recall | SatMaps sees ≥ 70% of the practitioner's CT/CD/ANTS winners once ANTS/MB4 exist | local extraction (pilot accuracy gate) → recall + `blockedBy` report | panel; W3 for edge | LAB_INGEST_TRADEINSKI §3–§4 |
| 17 | ANTS (anticipation) detector | a quiet day inside a strong trend (TI65 ≥ 1.05) is a tradeable pre-breakout entry | family verdict + recall | panel, W3 | LAB_INGEST_TRADEINSKI §2.2 |
| 18 | MB4 momentum burst + 2Lynch | Stockbee 4% bursts with a high 2Lynch score have positive expectancy; R rises with the score | family verdict + score study | panel, W3 | LAB_INGEST_TRADEINSKI §2.3 |
| 19 | IBD-style RS rating | 12-month weighted RS admits long-base leaders earlier than RS63 (part of row 2) | R1 study | panel | LAB_INGEST_TRADEINSKI §2.4 |
| 20 | Volume-high tiers | multi-horizon volume highs mark catalysts/accumulation | feature ablation | panel | LAB_INGEST_TRADEINSKI §2.5 |
| 21 | 3-weeks-tight (weekly) | weekly tightness adds a longer-horizon structure lens (part of row 15) | per-structure report | panel | LAB_INGEST_TRADEINSKI §2.6 |
| 22 | Behaviour replay (Pillar D) | applying the system's entry/exit/size/filter rules to the owner's 420 real trades would have turned the net-negative record positive; the ₹ is attributed per leak | layered counterfactual report | W3 simulator code + tradebook | master §11.4 |
| 23 | Portfolio caps + regime exposure (Pillar E) | theme/correlation caps and regime scaling raise Sharpe without raising p90 drawdown | Study 4 ablation | W3 | master §11.5 |
| 24 | Capacity buckets (Pillar C) | some families have more edge in ₹2–10 Cr names after slippage | edge table by bucket + slippage sensitivity | W3 | master §11.3 |
| 25 | Event layer B5/B1/B7 (surveillance exits, bulk/block deals, IPO lock-ins) | structured Indian events joined to structure predict forward R | per-event study + PIT leakage test | source pilots | master §11.2 |
| 26 | Event layer B6/B2/B3/B4 (index/F&O inclusion, insider, shareholding, pledges) | same | same | source pilots | master §11.2 |
| 27 | Event layer B9/B8/B10 (typed announcements, buybacks/ratings, earnings history) | typed catalysts (Jev/LLM, calibrated) add edge over raw surges | calibration (≥ 90% type accuracy) → study | Jev access, pilots | master §11.2 |
| 28 | Alpha decay tracker + quarterly review (Pillar F) | promoted edges decay; catching it early protects capital | live tracker states vs CI | first promotion | master §11.6 |
| 29 | Setup-age decay (REVIEW_SatMaps_Full_2026-09-27 #2) | R decays with `setupAge`; peak around d2–d4 | `setupAge` (d1…d10) as an edge-table cell dimension on corrected R | W3 sim | this row |
| 30 | Base quality (review #3) | depth × duration × width separates good from marginal bases | `baseDepthPct`, `baseLenSessions`, width as edge cells + M2 features | W3 | this row |
| 31 | Setup confluence (review #5) | names with ≥ 2 detector families have higher R | `nSetups` feature + an edge cell (1 vs 2 vs 3+) | W3 | this row |
| 32 | Volume trajectory (review #7) | a rising 3-day volume slope on the trigger day adds to R | `vol3Slope` (up/flat/down) + `udr50` as features and edge cells | W3 | this row |
| 33 | Burst Power (indicators/10_momentum_rs, finallynitin) | names with a habit of ≥5/10/19% up-days break out further | already computed (`compute_burst_power`, build_theme_matrix.py:4841); rank feature + edge cell (score <10 / 10–15 / ≥15) | W3 sim | L1 wave |
| 34 | Volume dry-up (from `simple vol`; merges into row 32) | quiet base volume before the trigger adds to R | `volDryUp` = base 10d avg vol ÷ 50d avg vol (≤ 0.7 = dry); edge cell; streak flag NOT built | W3 | L1 wave |
| 35 | ChopScore (indicators/30_volatility) | clean (low-chop) charts give fewer stop-outs | compute body÷range score in the builder; edge cell by tercile. If no edge: DELETE the card cleanliness meter (K5) | W3 | L1 wave |
| 36 | TIGHT_COIL detector (QCOIL + VCP + RMV merged — ONE detector) | coils (falling RMV, contracting ranges, dry volume) break out with higher R than loose bases | shadow detector; family verdict vs BO_5STAR | pivot freeze, W3 | L1 wave |
| 37 | TQS merges M1–M5 (TradeINski, TQS assessment 2026-09) | the 5 adoptable merges add R to existing families | one edge-table run per merge on corrected R | W3 | TQS assessment |
| 38 | Stockbee TI65 + MB4/2Lynch | TI65 ≥ 1.05 (7d avg ÷ 65d avg close) marks trend intensity; MB4 + 2Lynch momentum bursts pay in BULL | TI65 feature + edge cell; MB4/2Lynch shadow detector | W3 | L1 wave |
| 39 | P8 exit: daily close < 10 EMA trail + 2% hard-stop fallback (PIN-24-002, pp.252-256) | a fast MA-close trail exits winners earlier than P1–P7 with better net R (late-exit leak) | new exit policy P8 in the 16y simulator vs P1–P7, same entries | W3 sim | CORPUS_PICKS #1 |
| 40 | Partial exits at R-multiples + rolling average gain (TRH-07-005/001) | scaling out at ~2–3R / at the family's avg gain raises realised R and cuts give-back | partial-exit overlay on the best P-policy; the R levels are swept, not hand-set | W3 sim | #2 |
| 41 | Circuit breaker: 3 consecutive losses → no new entries for N sessions; daily/weekly loss stop (WRI-08-010, pp.135-136; the EOD adaptation is [derived]) | pausing after a loss streak cuts over-trading damage | sim overlay on the trade sequence; N swept; the journal shows the lock | positions/journal | #3 |
| 42 | Sizing matrix: cold (DD > 3% from peak or 3+ of last 5 losses) → 0.5×; hot (within 1% of peak and 3+ of last 5 wins) → up to 2.0×; no top-grade trades when cold (WRI-16-008, pp.248-249) | state-aware size beats flat size on CAGR/max-DD | sizing overlay in the sim; owner sets the cap multiplier | W3 sim + risk profile (§10) | #4 |
| 43 | Index cycle: start = Nifty close > 21 EMA; end = 2 closes < 21 EMA with the 2nd below the prior low (TRH-08-004; QQQ → Nifty is [derived]) | a mechanical cycle clock leads/filters MBI turns | cycle-date study vs MBI flips + edge by cycle phase | index closes | #5 |
| 44 | Inside day at a level/MA as an entry gate; stop buffer beyond round numbers (PIN-23-002, PIN-18-002) | inside-day-at-support entries have lower stop-out rates | an E1/E2/E3 subset cell; the round-number buffer is swept | W3 sim | #6 |
| 45 | Ex-ante decision journal + green/red process grade (WRI-02-004/013) | grading process separately from P&L exposes rule breaks | journal fields (thesis, trigger, invalidation, size reason, exit reason) + a process-grade column; no sim test (process tool) | journal | #7 |
| 46 | Focus-list caps: weekly ≤ ~15, daily ≤ ~5 (ideally 1–3) (TRH-09-008 / TRH-07-010) | caps force selectivity (over-trading / micro-size leak) | UI warning when the plan list exceeds the cap; sim: the top-k-per-day cap vs uncapped | TODAY plans | #8 |
| 47 | HV screen: volume > 250-day max, closing range > 40%, up day, liquidity floor (TRH-04-006; the US $3M floor re-derived for NSE in ₹) | the highest-volume-ever day marks institutional entry | feature + edge cell; merges with rows 32/34 | W3 | #9 |
| 48 | Portfolio heat: Σ(size% × stop%) across open positions (TRH-06-002/012) | capping total open risk limits drawdown clusters | portfolio-heat gauge in positions + a sim cap sweep | positions | #10 |
| 49 | Minimum R:R floor — CONTESTED: 5:1 (PIN-05-001) vs 2:1 (TRH-10-002) | a higher floor raises net R without killing the trade count | sim sweep of the floor (2/3/5) on corrected R; keep the best under the frozen split; the targets must be real (17 nulled by the target guard today) | W3 sim | #11 |
| 50 | Late-cycle size taper: stress test days 4–6; breakouts months into a cycle = laggards (TRH-08-006/007) | new-entry R decays with cycle age | an edge cell by the cycle-day bucket (needs row 43) | row 43 | #12 |
| 51 | 8-metric trade log (batting avg, avg gain/loss, R:R, max gain/loss, avg hold W/L) (TRH-10-001/002) | the owner's own metrics expose the leaks | journal analytics on the closed trades; ties into Pillar D behaviour replay | journal | #13 |
| 52 | Risk capital, not equity; discount the backtest win rate 10–15% and payoff 20–30% before sizing (WRI-09-011/013) | the haircut prevents over-sizing from optimistic sims | the sizing base = risk capital (owner-set max annual DD) + haircut applied to sim outputs | risk profile (§10) | #14 |
| 53 | Theme checklist: RVOL > 2, RS > 90, near 52w high, group RS in the top 10% (PIN-15-002, pp.134-137) | the thresholds pick leading themes earlier | a theme-card scoring cell vs the existing theme ranks; 21-day theme RS as the outcome | theme data | #15 |
| 54 | SUV — Standardized Unexpected Volume (`clean_volume_suv.txt`/`pead_screener.txt`, ported once) | a volume z-score (accounting for each stock's own volume stability) flags genuine anomalies that a flat RVOL misses | feature ablation: SUV vs current RVOL on forward R; SUV needs 30-day recalibration per stock | W3 | MERICOURT §1.5–1.6 |
| 55 | VASUV — volume-vs-price-move residual (`clean_volume_suv.txt`) | volume that's surprising *given the size of the move* (not just surprising) marks stronger institutional conviction than SUV alone | pair with row 54; edge-table cell on SUV-high/VASUV-high vs SUV-high/VASUV-low | 54 | MERICOURT §1.6 |
| 56 | CLV z-score — close-location-value normalized to the stock's own history (`clean_volume_suv.txt`) | a close near the day's high that is *unusual for this stock* (not just >0.7 in absolute terms) predicts continuation better than a flat CLV cutoff | feature ablation vs existing close-strength gates (BMS's flat 0.70, PEG's flat 67%) | W3 | MERICOURT §1.6 |
| 57 | VWAP deviation z-score, daily proxy = 5-bar VWMA (`clean_volume_suv.txt`) | buyers paying persistently above the recent volume-weighted average price (normalized per-stock) signals urgency/aggression | feature ablation; no true intraday VWAP available — daily VWMA(5) proxy only, must validate proxy quality before trusting the signal | 54 | MERICOURT §1.6 |
| 58 | IFS — composite institutional footprint score (SUV 30%+CLV 29%+VWAPDev 26%+VASUV 15%, `clean_volume_suv.txt`) | a single composite outperforms any one volume/price component alone | recalibrate weights on NSE data via IC analysis (author's 4,500-event weights are Unverified, not reusable as-is) before any threshold adoption; family verdict vs component-only cells | 54, 55, 56, 57 | MERICOURT §1.6 |
| 59 | CumSUV — sustained-accumulation tracker anchored on a qualifying gap (`clean_volume_suv.txt`) | separating a one-day volume spike from multi-week accumulation (noise floor + breakdown penalty + 40-day cap) predicts continuation better than same-day volume alone, and gives a live "still accumulating" read that counters late entries | family verdict; feature = cumSUV level + days-since-reset as an edge-table cell | 54 | MERICOURT §1.6 |
| 60 | NAF — Net Accumulation Flow, ATR-classified rolling volume flow (`volume_confirmed_trend_thrust.txt`/`clean_volume_suv.txt`) | classifying each bar's volume as accumulation/distribution/neutral by ATR-relative price move, then summing over 30 bars, tracks institutional flow better than a raw OBV/AD-line style running total | recalibrate the 16/28/35/-9/-22 percentile bands on NSE (author's 717-stock calibration is Unverified for NSE); family verdict | W3 | MERICOURT §1.4, §1.6 |
| 61 | TTI — volume-weighted MACD variant (VWMA-based, `volume_confirmed_trend_thrust.txt`) | a VWMA-based MACD crossover confirms momentum direction better than a close-only MACD when volume is trending with price | feature ablation vs existing momentum features | W3 | MERICOURT §1.4 |
| 62 | ADX+TTI+NAF 3-way composite trend-thrust signal (`volume_confirmed_trend_thrust.txt`) | requiring trend strength (ADX), volume-weighted momentum (TTI), and net accumulation (NAF) to align simultaneously cuts false starts vs any single filter | shadow detector; family verdict vs existing detectors, corrected R | 60, 61 | MERICOURT §1.4 |
| 63 | Volume-confirmed TI65 + 4% burst refinement (`stockbee_chart_indicator.txt`) — extends row 38 | requiring `volume > volume[1]` on the trigger day (not just the bare 4% move) improves MB4's hit rate | param sweep on row 38's existing MB4/2Lynch study, with/without the volume-confirmation clause | 38 | MERICOURT §1.1 |
| 64 | Ants TTT — gap-free tight consolidation (`stockbee_screener_mb_ep.txt`) — extends row 36 | requiring zero gap-bars in the lookback (not just tight 3-bar range) filters out coils that are actually post-gap drift, not genuine accumulation | shadow detector vs existing TIGHT_COIL; family verdict | 36 | MERICOURT §1.3 |
| 65 | Liquidity-gated coil (`clean_volume_suv.txt`) — extends row 36 | adding a minimum average-volume floor to a tightness/coil detector prevents illiquid wide-spread names from false-flagging as "tight" | same shadow-detector test as row 64, ablate the liquidity floor in/out | 36, 64 | MERICOURT §1.6 |
| 66 | Ants Bullish — momentum-without-gaps pattern (`stockbee_screener_mb_ep.txt`) | a stock that is either 20%+ above its 30-day low OR shows TI65≥1.05, with zero gaps and controlled daily moves, marks "stair-step" institutional buying distinct from both breakout and coil patterns | family verdict vs BO_5STAR and TIGHT_COIL; check for overlap/redundancy with rows 36 and 64 first | 36 | MERICOURT §1.3 |
| 67 | Bullish Combo candle pattern — CLV-gated entry candle (`stockbee_screener_mb_ep.txt`) | an entry candle requiring both a 2%+ body AND close in the upper 30% of range (CLV≥0.70), OR a volume-surging breakout with the same close-strength gate, outperforms either condition alone | feature ablation; check overlap with row 56 (CLV z-score) — may fold into it as a threshold rule | 56 | MERICOURT §1.3 |
| 68 | ATR-multiple extension-risk banding (`stockbee_screener_mb_ep.txt`) | `(close-MA)/ATR` extension bands (normal/elevated/extended/danger) mark a numeric "too late to enter" line that directly targets the late-entry leak — sharper than a flat %-above-MA rule | sweep the ATR multiple and MA period against forward R by extension band; author's "51% retracement at ≥7 ATR" claim is Unverified and must be re-derived on NSE data, not assumed | W3 | MERICOURT §1.3 |
| 69 | Reliability score — trend × tightness composite, with a 4-state actionability read (`stockbee_screener_mb_ep.txt`) | combining trend intensity (TI65) with current volatility-percentile tightness, and separately checking a SHORTER window to catch "was reliable, now loosening," answers "is this actionable *today*" better than either signal alone — directly targets late entries (CAUTION state) and over-trading (AVOID state suppresses low-quality setups) | family verdict: CONFIRMED-state forward R vs CAUTION/EMERGING/AVOID; both ATRP (v1) and BBW (v2) tightness variants, pick the better on NSE data | W3 | MERICOURT §1.3 |
| 70 | D0-anchored institutional-buying 3-tier detector (Early/Mid/Late, `pead_screener.txt`) — needs an earnings/results **date** marker only, not analyst estimates | post-earnings volume/CLV/drift signatures (large block + D1 accumulation for Early; sustained elevated volume + positive consistent drift for Mid; D10+ drift with either high or quiet volume for Late) mark genuine institutional accumulation windows after results, and the tier itself is a read on how early/late the current entry is | family verdict per tier vs plain post-earnings drift; gate on the owner's earnings/results feed actually covering the event date (coverage is uncertain — check hit rate before committing to this row) | earnings/results feed (date only) | MERICOURT §1.5 |
| 71 | Strong ATR Drift — post-event drift normalized by D0's own ATR-in-dollars (`pead_screener.txt`) | normalizing post-earnings drift by the stock's own volatility on the reaction day (not a flat % threshold) gives a comparable "is this drift unusually strong" read across stocks of different volatility | feature ablation vs plain %-drift-from-D0; threshold (1.5) and min-days (5) both swept | 70 | MERICOURT §1.5 |
| 72 | Days-Since-D0 windowing as a reusable earnings-clock dimension (Early≤5/Mid≤10/Late>10, `pead_screener.txt`) | an *event*-anchored age clock (vs row 29's *entry*-anchored setupAge) is the right clock specifically for post-earnings continuation trades | edge-table cell by DSE bucket on earnings-anchored setups only, kept separate from row 29 | 70 | MERICOURT §1.5 |
| 73 | BGU / Power (Earnings) Gap — ATR-relative and volume-z-relative gap-quality rules (`clean_volume_suv.txt`) — extends the existing EP/gap setup family | gating an EP-style gap entry on `gap >= 0.75×ATR(40)` above the prior high (not a flat %) and on a volume z-score (not a flat volume multiple) admits genuinely unusual gaps earlier and rejects routine ones that happen to clear a flat % bar | family verdict: BGU/PEG-gated EP subset vs the current gap_open_pct/post_earnings_gap_pct-gated EP family, same forward-R test | EP family (existing) | MERICOURT §1.6 |
| 74 | SUE / SURGE — earnings & revenue surprise z-scores (`pead_screener.txt`) | **needs fundamentals feed** — specifically consensus analyst estimates (`earnings.estimate`, `"SALES_ESTIMATES"`), a stronger requirement than an earnings-date marker; do not attempt without confirming an NSE consensus-estimate source exists | source availability check first (owner's earnings/results feed does not obviously carry estimates); if unavailable, DROP, do not approximate with actuals-only YoY (that changes the metric's meaning) | NSE consensus-estimates source (unconfirmed) | MERICOURT §1.5 |
| 75 | 21dma-structure triple-MA colour-state detector (Alex/BalarezoCapital, `21dma-structure TV script_v7.3.txt`) | a stock whose high/close/low 21-EMA bands are all rising (gray state) sustains pullback-buy setups better than a mixed-state stock | shadow feature: colour-state at trigger day as an edge-table cell (gray/pink/neutral) vs corrected R | pivot freeze, W3 | PRIMETRADING_DIGEST §14; `indicators/16_primetrading/21dma_structure_v7.3.pine.txt` |
| 76 | Per-stock 21dma-structure Cycle Counter with σ-bands (Alex, `21dma-structure cycle counter TV script_v1.1.txt`) | a stock deep in its own +2σ/+3σ trend-age band (vs its 10y cycle-length history) is a late/exhausted entry with worse forward R than a fresh (<+1σ) one | per-stock cycle-length z-score as an edge-table cell; extends row 43's index-level cycle clock to single names | row 43, index closes, 16y panel | PRIMETRADING_DIGEST §16; `indicators/16_primetrading/21dma_structure_cycle_counter_v1.1.pine.txt` |
| 77 | NSE liquid-leaders universe filter (Alex's scans) | a combined RS-rank + ₹-liquidity-floor + ADR-band + sector-exclusion intake gate reduces low-quality names entering the Focus Zone without cutting true winners | re-derive the $100M/day and $20M/day floors in ₹ off NSE's own liquidity distribution (same method as row 47's ₹ re-derivation of the $3M floor); ADR 3–15% band + sector exclusion list as a pre-filter; recall/precision vs current intake | W0 fresh data, row 47 method | PRIMETRADING_DIGEST §4 |
| 78 | Episodic Pivot numeric gate re-derivation (Alex's EP scan) | RVOL>2.5×, closing range>20%, 20% off 52w high, daily return>10%, ADR>3% (NSE-scaled) improves EP_FAM's hit rate over its current (undocumented) gate | apply as a shadow scorecard on EP_FAM triggers; family verdict vs current EP/EP_DELAYED baseline; check for overlap with mericourt row 73 (BGU/Power Gap, a gap-size gate on the same family) before building both | W3, earnings feed | PRIMETRADING_DIGEST §4; QCOIL §8.6; cross-ref row 73 |
| 79 | Portfolio Open-Heat numeric target (Alex's psychology + portfolio-risk articles) | a 15–20%-of-capital Open-Heat comfort ceiling (backtest-fit for NSE, not transplanted wholesale) reduces drawdown clusters without cutting trade count materially | sweep the Open-Heat cap (10/15/20/25%) against row 48's portfolio-heat gauge on the 16y sim; keep the cap with the best Sharpe/p90-drawdown trade-off | row 48, W3 sim | PRIMETRADING_DIGEST §5, §7 |
| 80 | Earnings-day sizing throttle, NSE proxy (Alex's implied-move rule — options data NOT-TRANSFERABLE) | a stock's own historical post-results-day move distribution (percentile bands from the 16y panel) can replace options-implied-move as a "cushion vs expected move" sizing gate | build the per-stock/sector post-results move-distribution table; test a 1/3-or-1/6 sizing throttle keyed to percentile bands vs current earnings handling | earnings feed / PIT results, 16y panel | PRIMETRADING_DIGEST §1 (flagged NOT-TRANSFERABLE, this row is the derived NSE substitute) |
| 81 | Weekly-return chase-guard (Alex's pullback scan, weekly return <15%) | capping RS_PB/MA_PULLBACK candidates whose weekly return already exceeds ~15% cuts chase-entries (late-entry leak) without losing the eventual best performers | feature `weeklyReturnPct` + gate/edge-cell on RS_PB and BO_5STAR triggers; sweep the cap | W3 sim | PRIMETRADING_DIGEST §4 |
| 82 | NE/CE-style late-cycle new-exposure ratio (Alex's portfolio-risk article) | capping "new/unproven exposure" at ≤0.25× of proven/core exposure (hard ceiling 0.5×) reduces late-cycle pile-in damage, extending rows 23/48 | new feature: `NER = size of positions <5% unrealised P&L ÷ size of positions >5% unrealised P&L`; cap sweep in the portfolio study (Study 4) | row 23, row 48, W3 | PRIMETRADING_DIGEST §7 |
| — | Grokbot, skyline, film, rotation arcs | — | deferred | — | self-learning §9, uplift ideas |

Rows 1–4, 14 and **22–23** are the ones most likely to move money for this owner (entries, exits, size, portfolio), so they go first. Rows 25–27 are the proprietary-data pillar (master §11.2). Rows 29–32 come from `REVIEW_SatMaps_Full_2026-09-27.md` (review #1 and #8 are already covered by the edge table's regime split and the theme features; #4 duplicates the entry states; #6 is contradicted by the slippage ladder DEC-042→044; the review's hand-set multipliers are NOT adopted — every effect is measured on corrected R under the frozen split).

**Corpus wave C1 (2026-09-27).** Rows 39–53 come from `design/CORPUS_PICKS_2026-09-27.md` (5 trading books, `C:/Users/satta/Downloads/book/trading-digests/corpus`). The top-5 ids were spot-checked against `concepts.jsonl`. US thresholds ($ floors, share-volume counts) are re-derived on NSE data, never transplanted. The contested rules (row 49; the trail speed 10 EMA vs 21 EMA/50 SMA; stop philosophy) are settled only by the frozen discovery/validation split. Process rows (45, 46, 51) are journal features: they add no TODAY element (subtract-before-add). Order: 39 → 40 → 42 → 41 → 49 (they target the owner's leaks: late exits, micro-size, over-trading), then 43/50, 47, 48, 44, 53; 45/46/51/52 ride the journal/positions work.

**Stockbee/PrimeTrading wave S1 (2026-09-27).** Rows 54–74 from `design/MERICOURT_SCRIPTS_REVIEW_2026-09-27.md` (6 mericourt TradingView scripts saved in `indicators/15_stockbee_mericourt/`); rows 75–82 from `design/knowledge/PRIMETRADING_GAP_ANALYSIS_2026-09-27.md` (PrimeTrading gitbook; scripts in `indicators/16_primetrading/`). All author calibrations (extension bands, NAF/IFS weights, USD floors) are unverified and must be re-derived on NSE data before any keep decision. Placement: `design/PLACEMENT_PLAN_STOCKBEE_PRIMETRADING_2026-09-27.md`.

**L1 wave (TradingView-derived, 2026-09-27; inventory `design/TV_SCRIPT_INVENTORY_2026-09-27.md`).** Rows 33–38. Rules:
- Lab only. No new TODAY element. Results show in Explore → All setups → "Lab setups" tab (detectors) and in the edge table (features). Promotion follows the ladder shadow → advisory → gate, never self-signed.
- Every row is reimplemented from the idea, never copied Pine (non-commercial licences).
- Keep rule: validation-period (2020→) mean corrected R CI excludes 0 AND beats the family baseline; otherwise the row is DROPPED and any UI that depends on it is deleted.
- **Dropped at intake (do not build):** mswing and MARs (duplicate RS63 percentile); persistency (duplicates the trend template / MA stack); Lorentzian (failed to replicate, Part 4: all arms INSUFFICIENT; the running 16y V2 evaluator may finish, no UI); the TradeINski corpus as a whole (useful parts are M1–M5); the 15 not-started scripts (Purple dot, EVWAP, ss rvol, sl, snr, Market Monitor, dml, mfe, rp, AI-SuperTrend, agni, EMA pullback, momentum sequence, newrange/ORB, NSE breakout reclaim, quantflow, str) — intraday or duplicate, reopen only by owner request.
- Build order: 33 → 35 → 34 → 38 (features, cheap) → 36 → 37 (detectors/merges). Each row closes with a ledger line: session proved, n, validation mean R + CI, verdict.

---

## 8. What each annex still contributes
| Area | Read for detail |
|---|---|
| visual tokens, motion core, audit toolkit | `BUILD_GUIDE_V1_REDESIGN_2026-09-22.md` §0–§1, §7 (built) |
| card row, plan-maths fixes | `BUILD_GUIDE_V1_ADDENDUM_2026-09-23.md` §2–§3 (built) |
| targets / R:R ladder | `ADDENDUM_TARGETS_AND_CARD_2026-09-22.md` (built) |
| Focus Zone, C7 annotations, Part A lists, breadth/flow/RRG/track ideas | `DESIGN_UPLIFT_V1_2026-09-23.md` Parts A–K (Part 0 now lives here in §3) |
| fresh-IPO radar | `FRESH_IPO_FOCUS_ADDENDUM_2026-09-23.md` |
| hero map + entry styles | `HERO_MAP_AND_ENTRY_STYLES_2026-09-24.md` |
| aggressive profile | `AGGRESSIVE_PROFILE_SPEC_2026-09-23.md` (rev 2) |
| 16-year data gates | `SETUP_ANALYTICS_METHODOLOGY_AND_DATA_REVIEW_2026-09-22.md` |
| simulator and trade-edge studies | `TRADE_EDGE_16Y_PLAN_2026-09-23.md` |
| gates, edge table, learning loop, Grokbot (deferred) | `SELF_LEARNING_GATES_AND_GROKBOT_V1_2026-09-24.md` |
| ML / DL / RL / Jev, themes (§13), SHAKEOUT_TIGHT (§14) | `ML_DL_RL_JEV_BUILD_SPEC_2026-09-26.md` |
| QC structures, RACLGEAR fixes | `QCOIL_GATE_CANDIDATE_2026-09-26.md` |
| TradeINski corpus + ANTS / MB4 / RS rating / volume highs / 3WT | `LAB_INGEST_TRADEINSKI_2026-09-26.md` |
| Kedia IPO rules | `manas_os/design/knowledge/IPO_BASES_KEDIA_DIGEST.md` |

---

## 9. Document index
| Doc | Status |
|---|---|
| **SATMAPS_MASTER_SPEC_2026-09-26.md** | **CANONICAL** (Desk §5 → DESK_V2) |
| **DESK_V2_REBUILD_SPEC_2026-09-26.md** | **CANONICAL for the Desk** |
| LAB_INGEST_TRADEINSKI_2026-09-26 · HERO_MAP_AND_ENTRY_STYLES_2026-09-24 · TRADE_EDGE_16Y_PLAN_2026-09-23 · SELF_LEARNING_GATES_AND_GROKBOT_V1_2026-09-24 · ML_DL_RL_JEV_BUILD_SPEC_2026-09-26 · QCOIL_GATE_CANDIDATE_2026-09-26 · SETUP_ANALYTICS_METHODOLOGY_AND_DATA_REVIEW_2026-09-22 · AGGRESSIVE_PROFILE_SPEC_2026-09-23 · FRESH_IPO_FOCUS_ADDENDUM_2026-09-23 · DESIGN_UPLIFT_V1_2026-09-23 | **active annexes** (detail; the master wins on conflict) |
| BUILD_GUIDE_V1_REDESIGN_2026-09-22 · BUILD_GUIDE_V1_ADDENDUM_2026-09-23 · ADDENDUM_TARGETS_AND_CARD_2026-09-22 · HANDOFF_FIX_AND_0923_2026-09-23 | **built** (reference only) |
| HANDOFF_PAUSE_2026-09-26 | state snapshot → absorbed into §2 and Waves 0–1 |
| AUTONOMOUS_DECISIONS_2026-09-23 / _09-26 | decision log → reconciled in §10.1 |
| NIGHT_WAVE_CLOSURE_2026-09-23 · MD_COVERAGE_AUDIT_2026-09-23 · REPORT_CALLS_2026-09-22_vs_2026-09-23 | evidence records |
| SELF_LEARNING_GATE_STACK_2026-09-24 | **superseded** |
| V1_MASTER_2026-09-22 · VISUAL_SIGNATURE_V1_2026-09-22 · DESIGN_UPGRADE_V1_2026-09-22 · FINETUNE_V1_2026-09-21 · SETUP_ANALYTICS_PLAN_2026-09-22 · DATA16Y_PLAN_2026-09-22 · V1_MASTER_COVERAGE_LEDGER_2026-09-22 | **historical** |

**Rule for new docs:** a new idea is **not** a new MD. It is a row in §7.2 plus a `lab/ideas/<id>.yaml`. A new MD exists only for a spec too large for a row, and it is linked from §7.2 or §8 the same day.

---

## 10. Owner decisions

### 10.1 Gate policy (reconciles R8 with AUTONOMOUS DEC-002)
DEC-002 lets the orchestrator self-sign gates when the mechanical table is fully green, so the build never idles. That stays for **build-quality gates** (K, S, S2, FZ-mechanics, TGT, BR, visual audits).

It does **not** apply to gates that change **what the Desk tells the owner to trade or how much**. These need the owner's quoted words:
- **T0** (freezing the policy file);
- **SL1** (gates v1);
- **ML1** (any model above shadow);
- risk-profile changes;
- a house-family promotion;
- **HM** and **DESK** (the owner's own look-and-feel judgement);
- the C7 agreement test.

`Assumption:` this split matches the owner's intent ("don't stop the build" + "the owner owns capital"). The owner confirms or edits it.

### 10.2 Pending decisions
| # | Decision | Default until decided |
|---|---|---|
| 1 | Gate policy §10.1 | as written |
| 2 | Risk profile (standard / aggressive) and the drawdown limit | standard; 25% max-drawdown limit for the Study 4 decision rule |
| 3 | Liquidity line: ₹5 Cr or ₹10 Cr | ₹5 Cr (the Lab reports both) |
| 4 | Entry-style defaults (E1 BULL / E2 CHOP / E3 BEAR) | as is, labelled `not validated` |
| 5 | Kedia IPO numeric translations (K1.2) | provisional (DEC-003) |
| 6 | C7 agreement test: label 10 NSE charts (sheets delivered) | `tight` + `breakout` only (DEC-004) |
| 7 | Curated theme baskets | the seed list in ML §13.2 |
| 8 | Jev access + setting `TYPESAFE_API_KEY` yourself | Jev study waits |
| 9 | Family names: SatMaps vs SatTrades | SatMaps house families (§4.3) |
| 10 | Positions: log paper trades too? | yes, flagged `paper` |

---

---

## 11. ALPHA STACK — turning SatMaps from a scanner into an edge machine

### 11.0 Principle
Public tools run the same scans, so **the scan is never the edge.** BlackRock's Aladdin is a risk and portfolio operating system, not a signal: its advantage was proprietary data plumbing, risk measurement and a research loop at scale.

For a ₹1.5L NSE swing account, alpha comes from **six pillars**. **The machine is the loop** (data → hypothesis → 16-year simulator with anti-overfit controls → promote → monitor decay → retire); no single signal is the machine.

| Pillar | Edge source | Status before this section |
|---|---|---|
| **A** Measured selection | knowing which setup × regime × entry style × exit has positive expectancy after costs | specced (master §4.5–4.6), not built |
| **B** Indian point-in-time event layer | events joined to price structure, with 16-year outcomes | earnings feed only (one season) |
| **C** Capacity edge | trading ₹2–10 Cr/day names that funds cannot | the ₹5 Cr line; not measured by bucket |
| **D** Behaviour edge | fixing the owner's measured leaks | Positions screen specced |
| **E** Portfolio / Sharpe | risk per unit of return: what not to trade, concentration, regime exposure | heat cap + drawdown brake only |
| **F** Alpha decay + research loop | knowing when an edge dies; testing many ideas honestly | the Lab harness specced |

**Illustration, not a forecast:** annual return ≈ trades × mean R × risk per trade, before variance and drawdowns. 100 trades × +0.25R × 2% ≈ +50%. That is why a small, **measured** expectancy matters more than any new pattern, and why pillars A, D and E come first.

### 11.1 Pillar A — Measured selection
No new build: it is Wave 3 (simulator → edge table → gates).

**KPI:** per cell, validation mean R with its 90% CI, reported by regime × liquidity bucket (Pillar C) × entry style. **No alpha claim is allowed anywhere in the tool before this exists.**

### 11.2 Pillar B — Indian point-in-time event layer

**Store:** `history/events_16y.parquet`, one row per event:
`event_id, sym, type, subtype, publicTs (dissemination timestamp), effectiveSession, fields (₹ value, qty, % of market cap, counterparty class), source, sourceRef, textHash, extractionVersion, confidence`.

**Point-in-time rule (hard):**
- `effectiveSession` = the first session that **opens after** `publicTs`;
- an announcement at 16:10 on day d is effective d+1;
- the period an event describes (e.g. the quarter end) is **never** used as its date.

**Leakage test:** shifting events one session earlier must not change any simulator result dated before the original `effectiveSession`.

**Source pilots, in cost order.** `Unverified:` historical depth and access for each source. Each pilot's first job is to measure coverage by year and report it.

| # | Event type | Where it is published | Why it may carry edge |
|---|---|---|---|
| B1 | bulk / block deals (buyer, seller, qty, price) | NSE bulk/block deal archives | informed or institutional accumulation in small caps |
| B2 | promoter / insider trades | SEBI PIT / SAST disclosures on NSE/BSE corporate filings | insider buying, especially promoter buying in a base |
| B3 | shareholding pattern changes | quarterly shareholding filings | MF / FII / DII holdings rising quarter-on-quarter |
| B4 | promoter pledge changes | SAST pledge disclosures | pledge release (positive) / new pledging (risk) |
| B5 | surveillance transitions | NSE ASM / GSM lists (already fetched daily) | **exit** from ASM/GSM removes a constraint; entry is a hazard |
| B6 | index inclusion / exclusion; F&O inclusion | NSE index rebalancing notices; F&O circulars | forced demand around inclusion windows |
| B7 | IPO lock-in expiries | derived from the listing date + SEBI ICDR lock-in periods (anchor and promoter tranches) | predictable supply events for young IPOs (FLAG_IPO risk flag) |
| B8 | buybacks, rating changes | corporate filings | capital-return / quality signals |
| B9 | order wins / capacity expansion / approvals | corporate announcements (free text) | the classic EP catalyst in Indian small caps |
| B10 | earnings with quality | the earnings feed (point-in-time history still needed) | already Part K; needs history for a 16-year test |

**Typing free-text announcements (B9, and B2–B4 when not structured):**
1. deterministic parsing first (regex / keywords / amount extraction, with ₹ value normalised to % of market cap);
2. residue → **Jev** (typed Choice / Score; master §4.7) or a local LLM. Only public announcement text is sent (no owner data).

**Calibration:** 300 hand-labelled announcements (the owner or a reviewed sample). Pass: type accuracy ≥ 90%; ₹-size bucket accuracy ≥ 85%. Below that, the event type stays Lab-only.

**Studies (per event type; research harness, master §7.1):**
- event × structure (in base / tight / above 50DMA / in a Focus cohort) × regime × liquidity bucket;
- the entry is anchored to the event, e.g. the first E2 strong close above the base high within 10 sessions of a promoter buy;
- the keep rule is the same as every family: validation `ciLo > 0`, n_episodes ≥ 250, reported with the configuration counter.

A kept event type becomes a **feature** (M2/M3), a **catalyst line** on Focus cards, and optionally a **Focus cohort** (owner gate).

### 11.3 Pillar C — Capacity edge
- **Liquidity buckets** (20-day ADTV): ₹0.5–2 Cr · 2–5 · 5–10 · 10–50 · 50+. Every edge-table cell (master §4.6) is also split by bucket; parent cells shrink across buckets (self-learning §4.2).
- **Slippage model** added to the simulator per bucket, on top of the 0.35% round-trip cost. `Assumption:` extra per side of 0.50% / 0.30% / 0.15% / 0.05% / 0.02% for the five buckets, with a sensitivity run at 2× these values. Plus the existing conservative gap and circuit fills.
- **Decision the study informs:** whether any family earns a lower liquidity line (e.g. ₹2 Cr for EP_FAM) with a smaller position cap (≤ 1% of ADTV). The owner decides (master §10.2 #3).

### 11.4 Pillar D — Behaviour replay (the owner's own trades)
**Input:** the owner's broker tradebook as analysed in `manas_os/design/reports/BROKER_AUDIT_2026-07-18.md`:
- 935 executions (after dedupe) → ~420 round trips, 2025-04-02 → 2026-07-16;
- the autopsy is `TRADE_AUTOPSY_2026-07-19.md`.

The source files are the owner's Zerodha exports in `Downloads/`, paths listed in the audit. **Local only.**

**Tool:** `tools/behaviour_replay.py`, reusing the simulator's fill and exit code. For each actual round trip, compute P&L under **layered counterfactuals**:

| Layer | Replaces the owner's… | with |
|---|---|---|
| L1 entry | entry price/time | the system entry for that name that day (E1/E2/E3), or `no trade` when the entry was > 1.5 ADR past the pivot (the "late entry" leak) |
| L2 exit | the actual exit | the plan's exit policy from the actual entry (P2 / P5 / P7), using the plan stop |
| L3 size | the actual quantity | the standard profile's size (2% risk; ₹10–25k was the owner's only profitable size bucket) |
| L4 filter | taking the trade at all | skip if the name fails the Focus Zone / gates that day (the audit found 90 of 94 checked entries were names the tool refused or never surfaced) |
| L5 all | — | L1 + L2 + L3 + L4 |

**Report** (`design/REPORT_BEHAVIOUR_REPLAY_<date>.md`):
- actual P&L vs each layer, **the ₹ attributable to each leak**: late entries, late exits, micro-size, over-trading;
- 20 example trades per leak;
- a caveat line: counterfactuals assume the owner would have followed the rule.

**Going forward:** the Positions journal (master §5.3) logs overrides, and Review shows "your trades vs the system actions" monthly.

### 11.5 Pillar E — Portfolio construction and Sharpe
- **Concentration caps** (Engine; applied when ranking the Focus Zone and in Positions warnings):
  - ≤ 2 open positions per NSE industry or curated theme; ≤ 3 per sector;
  - two names with 60-session return correlation ≥ 0.7 count as **one bet** for the cap.
- **Regime exposure scaler:** max open risk = profile cap × `f(regime)`. `f` comes from the edge table: the share of tonight's regime cells that are APPROVED, floored at 0.25. `Assumption:` until the edge table exists, CHOP = 0.5 and BEAR = 0.33, shown as `exposure scaled for CHOP (not validated)`.
- **Strategy sleeves:** BO_5STAR · EP_FAM · RS_PB · FLAG_IPO, each with a risk budget (a share of max open risk). The portfolio study measures the **correlation of sleeve returns**; low-correlation sleeves get budget first.
- **Portfolio metrics** (TRADE_EDGE Study 4, extended), on daily equity:
  - Sharpe (annualised √252, risk-free = 0 unless the owner sets one);
  - Sortino; max drawdown and p90 max drawdown (bootstrap); CAGR; MAR (CAGR / max DD); average exposure; turnover; longest underwater period.

  Every cap above is reported **with and without** (ablation).
- **Promotion:** a cap or scaler goes live only if it improves the validation Sharpe **and** does not raise the p90 max drawdown (owner gate).

### 11.6 Pillar F — Alpha decay and the research loop
- **Live tracker** per promoted cell / model / event type: the rolling mean R of its last 30 and 60 live episodes vs its validation CI.
  - States: `healthy` (inside the CI) · `watch` (below `ciLo` over 30) · `decayed` (below `ciLo − 0.2R` over 60).
  - `decayed` → auto-downgrade (master §4.6); `watch` → a Review line.
- **Quarterly alpha review** (`design/REPORT_ALPHA_REVIEW_<quarter>.md`): live edges and their state; retired edges; new candidates from the Lab; research velocity (ideas tested, kept, archived; total configurations tried).
- **Research velocity KPI:** ideas tested per month through the harness. Growing the tested-idea count, *with* the configuration counter and the frozen split, is how the edge compounds.

### 11.7 Alpha on the Desk (Review screen additions, each shown only once its data exists)
| Line | Source |
|---|---|
| `Portfolio (sim, validation): Sharpe 1.4 · max DD −18% · CAGR 32%` | Pillar E study |
| `Live since <date>: Sharpe … · mean R … by sleeve` | Positions journal |
| `Behaviour gap: your trades −₹X vs system actions +₹Y (last 90 days)` | Pillar D, live |
| `Edges: 5 healthy · 1 watch · 0 decayed` | Pillar F |

The numbers above are layout examples only. No value is shown until computed (R3).

### 11.8 Where the pillars go in the waves
| Wave | Adds |
|---|---|
| W3 | A (simulator + edge table) · C (liquidity buckets + slippage inside the simulator) · E (portfolio metrics + caps inside Study 4) |
| W3b (right after the simulator) | **D behaviour replay** (needs the simulator's fill/exit code + the tradebook) |
| W4 | B event sources in the pilot order B5 → B1 → B7 → B6 → B2 → B3 → B4 → B9 → B8 → B10 (cheapest and most structured first) · F live tracker at the first promotion |

## Risks
- **Consolidation can hide nuance.** The annexes keep the detail; if an annex and this file disagree, this file wins, but the agent must flag the disagreement in the work log rather than silently pick.
- **Moving views to the Lab may feel like losing features.** They stay one click away; the Desk budget is the point.
- **Positions only works if trades are logged.** If logging takes more than ~10 seconds it won't be used; the form's prefill is the key detail.
- **The Engine core (Wave 3) is the long pole:** the data gates plus the simulator decide whether any "smart" layer has real edge. Until then every exit/entry default is honestly labelled `not validated`.
- **Session integrity:** the misnamed 25 Sep artifact shows a real failure mode. Wave 0 must fix the nightly path before any new feature is trusted.
- **The self-signed gate policy is my reconciliation (§10.1)**, not the owner's words. The owner must confirm it.
- **Alpha stack (§11) is research tooling, not a promise.** Many Indian small-cap effects shrink after costs and slippage; event data must be strictly point-in-time or it manufactures fake alpha; the behaviour replay assumes the owner would have followed the rules. Every pillar reports honestly when it finds nothing.
