# Research Shortlist — Desk / SatMaps — 2026-09-21

Curated reading list from owner-shared arXiv batches (14 papers screened).
Rules: **Shortlist** = shapes the build (concrete mechanism/validation to act on).
**Library** = reading + defensive citations for doctrine. **Rejected** = logged with reason; do not re-propose.

Bias checks applied to every screen: domain-match bias, wow-numbers bias, prestige-method
bias, predictive-vs-descriptive substitution (the desk is descriptive/evidence — not a forecaster),
literature survivorship, and confirmation bias (a paper that merely agrees with our design
earns its place only by contributing a mechanism we don't already have).

---

## SHORTLIST

### 1. arXiv:2603.19380 — Survivorship Bias in Emerging Market Small-Cap Indices (NIFTY Smallcap 250)
- 1,437 stocks, 2016–2025; membership reconstructed **from bhavcopy including delisted names** (data family this repo already holds).
- Measured: survivor-only backtests overstate annual returns **+4.94pp (23.3%)**, Sharpe **+0.097**; index turnover 82.5% (delisted 16.1%, graduated 33.1%, demoted 33.2%).
- Uses: (a) cite the measured bias in the desk's `point-in-time` / `survivorship` coach entry + source disclosure instead of hand-waving; (b) validates roadmap R2/V00D (survivor-free membership) with a replicable method; (c) prime Library-grade citation.
- Status: shortlisted 2026-09-21. No ticket yet — cite-text fold-in when disclosure copy is next touched; R2 spike candidate.

### 2. arXiv:2608.28399 — RetailAgent: Structured Adverse Timing in Self-Conditioned LLM Trading Agents
- LLM sequential long/flat policies show persistent, exposure-matched **negative timing** (measured with the long-fraction removed); shuffling action sequences attenuates it; **self-authored memories increase policy persistence** (worse timing when both actions are used).
- Uses: (a) empirical backbone for the desk's anti-reactive design (W/A/S equal weight, no urgency, **no streaks, no P&L rewards** — self-conditioning degrades sequential judgment); (b) PRACTICE feature candidate: **adverse-timing diagnostic** — decision-quality line in the practice rubric (decision-error lane, never a reward), computable only as a **cohort entry-condition baseline** (the paper's exposure-matched measure is NOT portable: one decision/session, no intraday path — study 2026-09-21); floor-gated (σ≈8.3–9pp → ~550–630 decisions for a 1pp read); (c) hard guard: practice mode must not feed the user's prior decisions back as context (blind stays blind; live leak vector found at `views/candidate.js` own-record render).
- Citation limit (study 2026-09-21): cite only the 14/14 negative configurations + shuffle control — the memory arm has overlapping CIs and a non-monotone sweep (not a validated result).
- Status: shortlisted 2026-09-21; studied (see `design/RESEARCH_STUDY_SHORTLIST_20260921.md`). Spawns the no-self-memory guard (do it with the practice node) + a floor-gated `PRACTICE_TIMING_DIAGNOSTIC` candidate (cohort baseline only).

### 3. arXiv:2608.27734 — What survives honest evaluation? (leakage-safe, search-aware assessment)
- LLM strategy discovery with structural guards (registry-validated tools exclude look-ahead by construction) + **every evaluation recorded and all reported performance deflated by trial count**; the search's own trial count raises the deflation threshold faster than the best in-sample Sharpe.
- Exhibit: a leaky oracle (Sharpe 35) **survives Deflated Sharpe + PBO** — statistical correction alone is insufficient; structural guards are load-bearing.
- Uses: (a) methodology citation for `tools/experiment_ledger.py` docs; (b) add an explicit **trial-count / search-aware deflation field** to the promotion program (record ALL evaluations, not only promoted studies); (c) cite the leaky-oracle exhibit as rationale for frozen stores + structural stop conditions.
- Status: shortlisted 2026-09-21; studied (see `design/RESEARCH_STUDY_SHORTLIST_20260921.md`). Ledger verified: **zero trial fields**; 5/7 studies predeclared — the specific defect is `base_calibration_study.py` + `run_calibration.py` (no protocol, multi-slice). Actions: **structural-guard inventory (best value, ~1–2h)**, search-block annotation + multi-slice protocol rule; **no DSR/PBO machinery** (net-negative for a non-Sharpe, small-N desk).

---

## LIBRARY (read / cite; no build)

- **arXiv:2407.01572** — LSTM sector profitability, NSE ("95.83% direction accuracy", daily rotation, no costs). **Foil**: a live specimen of the claim class the ledger exists to reject. Shelf: "rejected method classes".
- **arXiv:2608.04200** — QLoRA sentiment benchmark. Best classifier 0.884 accuracy yet **no model-horizon test survives NW+FDR** (max rank IC 0.0143); classification accuracy ≠ tradable signal. Defensive citation for the no-AI-conviction-prose / no-unvalidated-signal doctrine.
- **arXiv:2504.13189** — BASIR (Budget-Assisted Sectoral Impact Ranking). Sector-tagging-from-policy-text reference for the Events lens someday; the predictive ranking half is rejected by contract.
- **arXiv:2606.23032** — IPO Finance Agent (S-1 benchmarks, long-doc harness, automated rubric generation). Reference for the E1 IPO lane + practice rubric item-bank when those mature.
- **arXiv:2607.15414** — LLMs for technical market analysis. Weak master's paper (2023-era models, simulated execution); one nudge only — chart-reading as an evaluable task — already owned in stronger form via base-annotation fixtures.

## REJECTED (no benefit; do not re-propose)

- **arXiv:2605.16324** — Bi-level chaotic fusion GCN for prediction intervals. Prestige-method; desk is non-predictive. Only salvage: if a separate owner-gated forecasting lab ever exists, intervals (not point forecasts) are the honest form.
- **arXiv:2608.00885** — Optimal trading of microstructure mean reversion. Seconds-scale order-book problem; out of the desk's timescale and data; V95 stays parked.
- **arXiv:2602.19419** — RAmmStein (DeFi concentrated AMM LP control). Out of domain; the action/inaction-region framing is already surpassed by our SKIP doctrine + #2.

## Screened external lists (non-paper)

- **killop/anything_about_game** (GitHub, 4.1k★, pushed 2026-09-21; screened 2026-09-21): a Chinese-community **Unity/engine-builder resource dump** (~476KB README: DOTS, TMP/HUD plugins, netcode, physics, engine architecture). ~95% irrelevant to our stack — the desk is self-contained HTML/JS with a custom build graph; no engine, no 3D, no netcode, no NPCs. Kept only:
  - **Pixel-art tooling** (desk assets pipeline): [spritefusion-pixel-snapper](https://github.com/Hugo-Dz/spritefusion-pixel-snapper) — restores a consistent pixel grid + quantized palette on AI-generated pixel art; [Piskel](https://www.piskelapp.com/) — free online pixel editor; [Pixelator](http://pixelatorapp.com/) — image → pixel art.
  - **Design theory for the career overlay (V24)**: [Raph Koster — game design is simple (2025)](https://zhuanlan.zhihu.com/p/2002103577703899774); [Blizzard design principles](https://zhuanlan.zhihu.com/p/2008122054034093373). **Banked 2026-09-21 → `design/research_notes/RS_game_design_theory_20260921.md`**: Blizzard's 12 principles captured verbatim with an apply/translate/refuse map against the frozen hard lines (7/8/11 are the misread-into-pressure traps); Koster only skeleton + 1 verbatim quote — re-capture in full via browser when V24/PRACTICE work starts.
  - Verdict: **shelf-only**. Do not browse during the desk-v2 wave — volume/star bias applies (breadth, not depth; wrong stack). Revisit only when the career/game layer or an asset-generation pass starts.

## Jev ecosystem — screened 2026-09-21 (owner batch of 6 GitHub repos)

Star counts in this ecosystem are hype-cycle artifacts (5760/1689/1686 within days of the Jev launch) — every claim below is a pattern to test on OUR fixtures, never a credential.

**Build-relevant (mini-Jev program / orchestration tooling):**
- **OUTCOME 2026-09-21**: mini-Jev BUILT at `tools/minijev/` (OpenCode Go backend — logprobs verified live on `deepseek-v4.1-flash`; letter-coded answers scored from top_logprobs). Calibration v1 (n=12, synthetic-real fixtures): 10–11/12; **LIVE pack (n=10, real build material, disk-verified ground truth): 10/10** → clears the ≥90% bar; used as pre-screen with escalation (never auto-accept). Local `simple-jev` + Qwen3.5-0.8B is the planned offline comparator.
- **STUDY OUTCOME (fast-jev-compaction, 2026-09-21)**: read at source level (backend = TypeSafe hosted `/v1/systemone`, `TYPESAFE_API_KEY`, keyless probe 403; TS/ESM-only, zero runtime deps; plugin needs Claude Code early-access hooks we don't run; Hermes already owns deterministic tool-result pruning — `agent/context_compressor.py prune_tool_results_only`; measured on our artifacts: tool traffic ≈88.6% of state.db content and the mechanical 300-char+note policy alone reclaims 81% of the biggest session without any scorer, while the scored path resends 20–25k-token states per request). **Verdict: ADAPT-PATTERN (narrow), NOT adopt-as-library** — keep "verbatim-retention-by-decision" as a documented alternative to summarization; optional future: a deterministic ~100-line `tools/log_digest.py` (~2h) where a log must be embedded whole. Notes: `design/research_notes/RS_fast_jev_compaction.md`.
- **STUDY OUTCOME (jevocks evidence display, 2026-09-21)**: 13 patterns assessed → **adopt 2** (P2 disclosure hint + open/closed state glyph; P3 dl/dt/dd label–value semantics), **adapt 4** (P4 in-app evidence anchor + the SPEC 4.3 coach link; P6 rule: name the measurement boundary + suffix unit on measured quantities; **F-A — OUR defect: rail value lines print bare numbers while the coach declares units (violates our 5.1 standard)**; **F-B — SPEC 4.3 coach 'link to raw evidence/library' unimplemented**), **ignore 7** (predictive core, direction colouring, 9–11px density, key-derived labels, duplicated verdict surfaces, no-reason empties, unmarked clipping). Polish pass dispatched to close F-A/F-B/P2/P3. Notes: `design/research_notes/RS_jevocks.md`.
- **TianyuCodings/NanoJev** (1.7k★, Python, pushed 2026-09-21) — a **trained 0.6B "nano replica" of Jev**: states+questions → full probability distributions, zero output-token decoding; end-to-end training pipeline + HF model/dataset; ViZDoom `128/128` vs real-Jev `56/128` on their own benchmark (self-run; unverified). **Use:** primary candidate for a local mini-Jev *model* backend (CPU-sized); fine-tune later on our own gate decisions (their pipeline). Companion project JevHarness noted.
- **vinnylarouge/jevlike** (1.1k★, Python) — train-your-own Jev-shaped model with an **option-attention head for changing candidate lists** (arbitrary text options scored in one pass). **Use:** the architecture to reach for when we fine-tune on our own questions (our label sets vary per question). Honest README about its demo checkpoints' limits.
- **tamaratran/fast-jev-compaction** (5.8k★, TypeScript, Claude Code plugin + npm lib) — replaces compaction *summaries* with **Jev-scored retention: stale tool calls/results dropped or truncated, everything kept stays verbatim**. **Use:** (a) direct pattern for MY orchestration context budget (selection over summarization = the desk's own fidelity doctrine applied to tool logs); (b) the npm lib can be pointed at a local mini-Jev backend later. Inspect before adopting (needs a Jev backend + Claude Code hooks we don't run).

**Trading-related — pattern/citation only (the desk forbids predictive lanes):**
- **jarrodwatts/jev-trader** (1.7k★, TS) — Jev answering buy/sell every ~300ms on a Monad EVM order book, quoting one tick inside the touch. **As trading: anti-pattern for us** (ms-scale MM, the HFT churn our Almanac doctrine bans, no cash equities). **Kept pattern:** its per-decision record shape — `{decision:{action, probabilities{...}, upIn10, latencyMs, late}, quote, totals}` with a mock-model default and the real model behind an env switch — a good precedent for logging OUR classifier decisions (probabilities + latency + late flags) and for pluggable backends.
- **unicodeveloper/jevocks** ("Jevinik", 14★, TS) — a stock "decision terminal": Jev + Valyu evidence API → probability of higher price in 30d, evidence categories, source inspection, separate evidence/decision/e2e timing, Bloomberg-inspired UI. **Use:** design reference for honest evidence display (category signals + source drill + timing split); no build — its core is a predictive claim our contract bars, and Valyu is redundant to our frozen stores.
- **sosopop/jev_stock** (11★, Python) — HK-stock up/flat/down forecasting with Jev; past-only state, leakage checks, HTML report. **Kept for doctrine:** its README states our exact position in someone else's words — "the word 'probability' … is not automatically a 68% historical win rate … calibration has to be measured with many timestamped predictions" and it refuses to turn output into a recommendation. Citable prior art for the desk's calibration-or-nothing line.

---
Maintainer: orchestrator (Hermes). Update by appending screened batches; never silently re-rank a rejected item.
