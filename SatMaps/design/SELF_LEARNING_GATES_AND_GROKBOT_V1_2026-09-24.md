> **Status (2026-09-26): ACTIVE ANNEX (Grokbot §9 deferred).** Canonical plan: `SATMAPS_MASTER_SPEC_2026-09-26.md` (see its §9 index).

# SatMaps — Self-learning gate stack + Grokbot operator (V1)

Author: Claude Opus 5.5 · Date: 2026-09-24 · Attribution-ID: `attr-satmaps-selflearn-grokbot-20260924-002`
**Supersedes** `SELF_LEARNING_GATE_STACK_2026-09-24.md` (another model's draft). Its good ideas are merged here (marked **[adopted]**) and its four flaws are fixed (§0.2).
**Audience:** the coding agent (build) and the owner (decisions in §12). `DESIGN_UPLIFT_V1_2026-09-23.md` Part 0 rules R1–R13 are binding.
**Status:** design only. Nothing here is built. The nightly build keeps running unchanged until Gate SL1 (§11) is approved.

---

## 0. Principles

### 0.1 The rule that decides the architecture **[adopted]**
**Deterministic gates decide. The agent orchestrates, explains, researches and proposes. It never decides a trade, never sizes one, and never changes a gate.**
- Every pass/fail must reproduce byte-for-byte with no model in the loop.
- "Why did X pass?" is answered with a formula and numbers, never with model prose.
- Learning happens **offline, on a schedule, against measured outcomes**. A learned number exists only when it is measured, frozen, versioned and printed.
- **The nightly pipeline must run even if the agent is down.** The agent supervises the pipeline; it is never a single point of failure.

### 0.2 Four corrections to the earlier draft
| # | Earlier draft said | Problem | This spec |
|---|---|---|---|
| 1 | the stored `fwd*/mfe*/mae*/r*` columns are the labels, "no backtest engine needed" | they step by symbol appearances, not market sessions, with no corporate-action adjustment (data review §4.3–4.4). `r = fwd/stop` measures movement, not a trade, and ignores the entry style, which the 09-23 scorecard showed matters | labels = **simulator trades** (§2), after data review Gates A and C |
| 2 | gate on the 21-day **median** | payoffs are skewed. EP in CHOP: median −0.34% but mean R +0.19, positive in **both** periods. A median gate kills the best-evidenced family | gate on **mean R after costs with a CI** (§4) |
| 3 | walk-forward 2010–18 → 2019–21, then 2021–23 → 2023–26 | breaks the frozen 2010–19 / 2020–26 split, and the second window overlaps its own test | frozen split kept; rolling schemes run inside discovery only (§8) |
| 4 | per-symbol coefficients used raw | most symbols have < 30 past signals, so the numbers are noise | **shrinkage** toward the family × regime cell (§4.2) |

---

## 1. Prerequisites (hard)
1. Data review (`SETUP_ANALYTICS_METHODOLOGY_AND_DATA_REVIEW_2026-09-22.md`): **Gate A** (the 2025 hole, market calendar, corporate actions / identity, `-RE` exclusion) and **Gate C** (episode dedup, as-of tests) pass.
2. Trade simulator (`TRADE_EDGE_16Y_PLAN_2026-09-23.md`) run with policies P1–P6 × entries E1–E3 → `history/trades_16y.parquet`.
3. Panel additions: `adrmax`, `chopscore`, `eff20` computed point-in-time over 16 years (today they exist only in the nightly builder).

**No gate table is built from anything else.**

---

## 2. Outcomes (the labels)
- **One row per simulated trade** (entry style × exit policy), costs included, from `trades_16y.parquet`.
- **Counterfactual by design:** every signal is simulated under every style and policy, so learning never needs real-money experiments. The daily scorecard (`score_calls.py`) adds live counterfactual rows each night in the same schema, flagged `live`.
- **Survivorship label [adopted]:** every expectancy is printed as `long-only, names that traded`. Delisted names drop out after their last session.

---

## 3. Features (all point-in-time: only sessions strictly before the signal)

| Group | Feature | Definition |
|---|---|---|
| Market | `regime`, `substate` | `regime_16y` `_fc` columns (history); live payload (today) |
| Market | `xp`, `mcclellan`, `above50`, `netBreadth` | breadth_16y / payload |
| Setup | `family`, `ipoType`, `status` | detectors (Part K) |
| Setup | `stopAdr`, `pastAdr`, `entryStyle` | `computeLevels` (JS) and its Python port (shared test vectors) |
| Character | `adrBand` | ADR20 < 3 · 3–5 · 5–8 · 8+ |
| Character | `adrmaxRatio` | range vs ADRMax |
| Character | `eff20` | net 20-day move ÷ sum of the absolute daily moves (1 = straight line, 0 = pure chop) |
| Character | **`chopPersistence`** **[adopted, made point-in-time]** | share of sessions `t−63 … t−4` where `tight20` or `squeeze_ttm` was on **and** the next 3 sessions' absolute return stayed < 0.5 ADR ("compresses and goes nowhere") |
| Character | `gapFadeRate` | share of the stock's past gap-ups ≥ 3% (last 250 sessions) that closed below their open |
| Character | `delivPct20` | 20-day mean delivery % |
| Stock DNA | `dnaCleanRate` | share of the stock's **past simulated trades** (any family) that reached +1R before the stop. Shrunk (§4.2) |
| Stock DNA | `dnaMaeAdr` | median `mae_adr` of the stock's past winning trades. Shrunk |

**Character buckets** (for the edge table): `clean` = `eff20 ≥ 0.35` and `chopPersistence ≤ 0.30`; `choppy` = `eff20 < 0.20` or `chopPersistence ≥ 0.50`; else `mixed`. `Assumption:` these cut points are starting values. S1 reports how the counts split and may move the cuts **once**, in discovery only, and logs that move in the configuration counter.

---

## 4. The edge table (the "brain")

### 4.1 Cells
Nested cells:
- `family × regime` (parent);
- `family × regime × characterBucket × adrBand` (child);
- each child `× entryStyle × exitPolicy`.

Per cell (VALIDATION period): `n_trades, n_episodes, meanR, ciLo, ciHi (90% block bootstrap by calendar month, 2,000 resamples, seed 20260923), hitRate, avgWinR, avgLossR, stopHitPct, medMaeAdr`.

### 4.2 Shrinkage (empirical Bayes, one formula)
```
shrunkMeanR(child) = (n × meanR_child + k × meanR_parent) / (n + k)      k = 150 episodes
```
The same formula shrinks Stock DNA toward the stock's family × regime cell (k = 20 trades). The CI is recomputed on the shrunk estimate by bootstrapping both levels. `Assumption:` k = 150 and k = 20 are starting values; S1 prints the sensitivity (k = 50 / 150 / 400) and the owner picks.

### 4.3 Publishability **[adopted]**
- A cell is **publishable** at `n_episodes ≥ 100`, **visible** at ≥ 30, and hidden below that. Hidden cells fall back to the parent.
- **Stop sweet spot [adopted, re-based]:** per family × regime, the `stopAdr` interval where the simulated `stopHitPct` is below the family's median. Output: `stopSweet = [lo, hi]` ADR.

---

## 5. The gate stack **[adopted: ordered, binary, first failure is the reason]**

Every gate returns `{gate, pass, value, threshold, reason, source, tableVersion}`. The **first failing gate** is the one shown. Cards show its `reason` string byte-for-byte.

| # | Gate | Passes when |
|---|---|---|
| G0 | Data sufficiency | warm-up met, snapshot fresh, listing identity verified (IPO) |
| G1 | **Regime edge** | `shrunkMeanR(family × regime × entryStyle × bestPolicy)` has `ciLo > 0` and is publishable |
| G2 | Capacity | liquidity cap (M3), lot/viability floor |
| G3 | Stop geometry | the stop is under the 25% ceiling **and** `stopAdr` lies inside `stopSweet` for family × regime |
| G4 | Structure | detector-specific validity (base type, contraction, pivot, inside bar; K1.2) |
| G5 | **Stock fit** | the child cell (character bucket × ADR band) has `ciLo > 0` **or** falls back to G1's parent, **and** the stock's shrunk `dnaCleanRate` ≥ the family median |
| G6 | Risk budget | exposure, open-risk and profile caps (A10); regime cap 8/5/3 |

- **Fail-closed [adopted]:** an ambiguous or missing table fails the gate, with the reason `no measured edge for this cell`.
- **Blocked names stay visible [adopted]** on the Setups screen as `Blocked · G1 regime edge (−0.05R, n=610)`. They never enter the Focus Zone.
- **Grade A** (aggressive profile) = passes G0–G6 with `shrunkMeanR ≥ 0.30`.

---

## 6. Config, versioning, changelog **[adopted + hardened]**
- **One threshold file:** `config/gates.json` (gates, cut points, k values, table file hashes).
- **Version stamping:** every build writes `gateStackVersion` + the file's SHA-256 into the payload and the pulse strip (`gates v3 · a1f4…`).
- **Changelog:** `design/GATE_CHANGELOG.md` holds one entry per version: the diff, the evidence, `configsTried`, ablation receipts, and `owner-approved: "<quote>" <date>`.
- **Enforcement:**
  - a git pre-commit hook rejects any change to `config/gates.json` without a matching changelog entry containing `owner-approved:`;
  - the nightly pipeline **refuses to run** if the file hash differs from the latest approved entry, and alerts instead.

---

## 7. The learning loop

| Cadence | What runs | Can change gates? |
|---|---|---|
| **Nightly** | the frozen stack + the scorecard. Emits `design/data/nightly/<date>.json`: per-gate pass rate, binding-gate histogram, live counterfactual outcomes, drift metrics | **Auto-downgrade only.** A cell whose live mean R over its last ≥ 30 episodes falls below its validated `ciLo − 0.2R` is set to `watch-only` (a runtime overlay file, not `gates.json`). Grokbot alerts the owner. Upgrades never happen automatically |
| **Weekly** | drift review → **at most one** proposal **[adopted]**, only when a measured drift exists; silence is the default | no; proposal only |
| **Monthly** | re-derive the edge table, stop sweet spots, character cuts and DNA on the expanding window; run a **challenger** (the same tables with new data, plus optionally a gradient-boosted model as a second challenger) against the **champion** on the most recent 12 months not used in fitting | no; the challenger is promoted only if it beats the champion's out-of-sample mean R with a non-overlapping CI **and** the owner approves |

---

## 8. Anti-overfit controls (merged list)
1. **Episode dedup** **[adopted]**: one observation per (name, family, base window).
2. **Frozen split:** discovery 2010–2019, validation 2020–cutoff. Rolling walk-forward only **inside** discovery, to pick among candidates.
3. **Minimum n** **[adopted]**: 100 publishable / 30 visible.
4. **Configuration counter** **[adopted]**: every table version records how many configurations were tried. The required effect grows with it: `ciLo` must exceed `0.02R × log2(configsTried)`. `Assumption:` a simple penalty, printed so the owner sees it.
5. **Never tune and validate on the same cohort** **[adopted]**.
6. **Ablation receipts** **[adopted]**: nightly and monthly, each gate's marginal effect (the stack's live mean R with vs without it). A gate adding nothing for 3 months is proposed for deletion.
7. **Survivorship label** on every number (§2).
8. **Over-trading cap** **[adopted]**: the regime cap and exposure budget override any table.

---

## 9. Grokbot — the operator agent

**What "Grokbot" means here:** a **local Python service** running an agent loop on the xAI Grok API (function calling), with a **Telegram bot** as the owner's interface. Not the grok CLI. `Assumption:` the owner's xAI plan includes API access with tool calling; check that before building (S7 step 1).

### 9.1 Architecture
```
Windows Task Scheduler ──► pipeline.py (deterministic; runs with or without Grokbot)
                                 │ writes status + reports
                                 ▼
             ┌──────── satmaps_ops (local service, 127.0.0.1:8790) ────────┐
             │  tool layer (allowlist)  ◄──►  Grok agent loop (xAI API)    │
             │  ops_log.jsonl (every call, args, result)                  │
             └──────────────────────┬────────────────────────────────────┘
                                    ▼
                           Telegram bot  ◄──►  owner
```
- Port **8790** (never 8181 or 4173).
- Keys (`XAI_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_OWNER_CHAT_ID`) are **set by the owner** in the Windows user environment. Code reads them from the environment only; never from files, never logged.
- **Never OpenRouter** (the owner's standing rule).
- The bot answers **only** the owner's chat ID.

### 9.2 Tools (the complete allowlist; anything else does not exist)
| Tool | Does | Writes |
|---|---|---|
| `pipeline_status()` | the last run's steps, exit codes, durations | — |
| `run_step(name)` | re-runs **one** named pipeline step (`fetch_bhavcopy`, `fetch_surveillance`, `build`, `score_calls`, `nightly_report`) **once**, if it failed today | that step's normal outputs |
| `read_report(kind, date)` | the nightly JSON, scorecard, Focus Zone, changelog, build log tail | — |
| `explain(symbol)` | the full gate trace for a symbol: every gate's `{pass, value, threshold, reason}` | — |
| `zone()` / `alerts(style)` | tonight's Focus Zone and its copy-alerts text | — |
| `edge(family, regime)` | the edge-table cell + parent + CI | — |
| `journal_add(text)` | parses "bought DIVGIITTS 40 @1165" into `journal.jsonl` (the owner confirms the parsed row with a yes) | `design/data/journal.jsonl` |
| `positions()` | open journal positions with tonight's close, R, and the plan's next management step (breakeven at +1R, trail, time stop, drop rule) | — |
| `research(symbol)` | Grok web/X search for recent results, orders and news; returns links + a 3-line summary, tagged `context — not a gate input` | `design/data/research/<date>/<sym>.md` |
| `propose_change(diff, evidence)` | writes a proposal into `GATE_CHANGELOG.md` under `## Proposed` | changelog (Proposed section only) |
| `send(text)` | a Telegram message to the owner | — |

**File-system scope:** read `SatMaps/` and `history/`; write **only** the paths in the table plus `ops_log.jsonl`. It cannot edit `config/gates.json`, code, or the payload.

### 9.3 Schedule and duties
| When (IST) | Grokbot does |
|---|---|
| **19:30** | Task Scheduler runs `pipeline.py`. Grokbot watches `pipeline_status()`. On a failure: read the log tail, classify it (network / NSE not yet published / code error), `run_step` once for network or not-yet-published errors, otherwise alert with the error. `Assumption:` bhavcopy is usually out by ~19:00; retry window up to 22:00 |
| **~20:30** | **Evening brief** (Telegram): regime + XP + breadth in one line, yesterday's scorecard line, the Focus Zone (≤ 8 names, each with its status, style, trigger and stop), drift alerts, and **open-position actions** from `positions()` ("DIVGIITTS closed +1.1R → per plan, move the stop to ₹1,165"). Numbers come only from tool results |
| **20:45** | `research()` on each Focus Zone name; sends a short "catalyst context" follow-up with links. It never changes zone membership |
| **08:45** | **Pre-market card:** tonight's alerts again, the E2 reminder ("check after 15:15 for DIVISLAB, DIVGIITTS"), and any overnight news on zone names or open positions |
| **15:10** | (optional, only if the owner enables it) an E2 reminder message. **No live prices**; the owner checks the broker |
| **Sunday 10:00** | weekly drift review → ≤ 1 `propose_change` or "no change proposed" |
| **1st Sunday of the month** | runs the monthly re-derivation job (Python), summarises champion vs challenger, drafts the proposal. The Claude/Opus checkpoint reviews it before the owner sees it |
| **On message** | answers "why isn't X in the zone?" (`explain`), "how did the zone do this month?", "log trade …", "what's my open risk?", "research X" |

### 9.4 Forbidden (hard-coded refusals, logged)
- placing, modifying or suggesting broker orders beyond the plan text the tool already produced;
- changing sizes, gates, config or code;
- adding a name to the zone, or removing one from it;
- using research or its own chart reading as a gate input;
- reading credential files;
- messaging anyone but the owner;
- retrying a failed step more than once per night.

### 9.5 Answer discipline
- Every number in a Grokbot message must appear verbatim in a tool result of that turn. A post-check script compares the numbers in the outgoing text with the turn's tool results and **blocks the message** if any number is unmatched, sending `number check failed — see ops_log` instead.
- A research summary always carries the tag `context, not a signal`.

### 9.6 Cost control
- One brief, one research batch (≤ 8 names) and one pre-market card per day, plus on-demand chat.
- Log token use per day in `ops_log.jsonl`, and show a weekly total in the Sunday message.
- A daily cap in `config/ops.json`; when it is hit, Grokbot sends the numbers-only template brief (no LLM) and stops.

### 9.7 Degraded modes
- **xAI down:** the pipeline still runs; the template brief (plain Python, no LLM) is sent via Telegram.
- **Telegram down:** everything is still written to `design/data/nightly/`.
- **Both down:** the HTML still builds; the owner opens it as today.

---

## 10. Build order

| Step | Deliverable | Done when |
|---|---|---|
| S0 | prerequisites §1 | review Gates A and C pass; `trades_16y.parquet` exists |
| S1 | `tools/build_gate_tables.py` → edge table, stop sweet spots, character cuts, DNA (§3–4), plus the control prints (§8) | tables + JSON; episode-deduped; k-sensitivity printed; `configsTried` recorded |
| S2 | `config/gates.json` + the gate engine (JS for the UI, Python for the nightly) on **shared test vectors** + version stamping | every card's reason string equals the gate's output byte-for-byte |
| S3 | `pipeline.py` + the Task Scheduler job + `nightly/<date>.json` + the auto-downgrade overlay + ablation receipts | two consecutive nights run unattended; a hand-checked fixture night matches |
| S4 | pre-commit hook + nightly hash check + `GATE_CHANGELOG.md` | an unapproved edit to `gates.json` is rejected in a test |
| S5 | the template brief (no LLM) | it prints tonight's brief from the nightly JSON |
| S6 | `satmaps_ops` service: tools §9.2, `ops_log`, number post-check §9.5 | each tool has a unit test; the forbidden list has a test per item |
| S7 | Grokbot: (1) confirm xAI API tool calling on the owner's plan; (2) agent loop; (3) Telegram; (4) schedule §9.3 | a 5-day shadow run: briefs sent, zero post-check blocks unexplained, zero forbidden-tool attempts |
| S8 | monthly champion/challenger job | a dry run on 2025 data produces a proposal with numbers |

**S1 is the prize** **[adopted]**. If the regime and stock-fit cells survive validation, the hit rate moves more than any UI change can.

### 11. Owner gates
- **SL1** after S1: the owner reads the edge table report (per regime: families passing G1, their mean R [CI], n) and approves `gates.json` v1.
- **SL2** after S7: the owner reads 5 days of shadow briefs and approves going live.

---

## 12. Owner decisions (defaults in bold; reversible by one config key)
1. Fail-closed when a table is ambiguous: **yes**.
2. Blocked names: **visible with the reason on Setups, never in the Focus Zone**.
3. Cadence: **nightly frozen / weekly ≤ 1 proposal / monthly re-derive**.
4. Auto-downgrade to watch-only on live drift: **yes**; auto-upgrade: **never**.
5. Shrinkage k (150 cells / 20 DNA): **pick after S1's sensitivity print**.
6. Grokbot research on zone names: **on**, context-only.
7. The 15:10 E2 reminder: **off** until the owner enables it.

## Risks
- **Dirty history is the biggest risk.** Everything learned inherits data review Gates A and C; the review found 10,894 rows with > 5-point corporate-action gaps.
- **Overlapping samples:** 4.1M signals collapse to ~710k episodes (~180 per session). Without dedup and the frozen split, noise looks highly significant.
- **Regime definitions are ours.** A gate conditioned on a regime whose definition changes is a moving target, so table versions are pinned to the regime definition (`window_law`).
- **Grokbot is an LLM.** The number post-check, the tool allowlist and the forbidden list contain it, but its prose can still mislead. Every message ends with `numbers from tool results · no trade decisions`.
- **xAI API and Telegram depend on the owner's own accounts.** `Unverified:` tool-calling availability on the owner's plan (S7 step 1 checks it).
- **The tables may pass almost nothing in CHOP.** Then the correct output is a tiny or empty zone. The system cannot create an edge the market isn't offering.
