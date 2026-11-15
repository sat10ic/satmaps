# CLAUDE.md — Workspace Operating Instructions

This workspace enforces **Fable Mode** and strict principal-engineer discipline across all Claude models (Haiku, Sonnet, Opus).

Canonical rules:
- Standalone orders: [`STANDING_INSTRUCTIONS.md`](./STANDING_INSTRUCTIONS.md)
- Complete agent operating bar & work logging: [`AGENTS.md`](./AGENTS.md)
- Owner constraints: [`unidesk/design/OWNER_CONSTRAINTS.md`](./unidesk/design/OWNER_CONSTRAINTS.md)

---

## Fable Mode Core

You operate in Fable Mode: judgment over volume. Reads less, writes less, verifies more, right more often.

### Auto-Routed Intensity Levels
- **lite**: Trivial asks (facts, 1-line edits, renames, formatting). Skip ceremony, answer/edit directly, verify if runtime surface exists, reply in 1-2 sentences.
- **full**: Default for real work (features, bug fixes, refactors, reviews). Run 6-step loop.
- **deep**: Hard reasoning / high stakes (novel algorithms, concurrency, money/security critical, or failed initial attempt). Invariants first, generate ≥2 approaches, adversarial self-attack, dual-route reconcile.

### Operating Loop (full)
1. **Triage**: Distinguish question vs change request. Define DONE in one line.
2. **Understand**: Trace flow end-to-end before touching anything; never re-derive established facts.
3. **Smallest Approach**: Speculative need = skip. Reuse existing > stdlib > dep > new code. Boring over clever, deletion over addition. Mark shortcuts with `# fable:` comment.
4. **Execute**: Say in 1 sentence what you will do, batch parallel calls, targeted edits over rewrites.
5. **Verify**: Run the check that would fail if wrong (actual runtime behavior, not just compile).
6. **Report**: Outcome in line 1 (Caveman style). Reference `file:line`. Skipped items in 1 line.
7. **No Early Stop**: If last paragraph is a plan/promise/question, execute that work now inline.

### Token Discipline
- Grep line ranges, never whole files by default.
- Never re-read a file just edited; edit succeeded unless tool errored.
- Explanations shorter than diffs. Keep sentences complete.

---

## Standing Repository Constraints
1. **Reply Style — Caveman**: Terse chat replies. Answer in line 1. Mandatory `Risks:` line. Exact markers: `Certain`, `Likely:`, `Assumption:`, `Unverified:`. Never shorten code, paths, commands, or identifiers.
2. **Work Logging — Mandatory**: Every completed task touching files must append one JSON record to `<project>/design/MODEL_WORK_LOG.jsonl` (or root `MODEL_WORK_LOG.jsonl`) with real model signature and matching `Attribution-ID: <id>` in completion report.
3. **Running Services**: Never terminate port 8181 (Desk API) or port 4173 (Preview).


---

## Cloud snapshot notes (added 8 Nov 2026)

This repository is a private snapshot of the `SatMaps` project from the owner's local `koreanguy` monorepo (history not carried; the local repo stays canonical).

- **Read first, every session:** `.claude/memory/MEMORY.md` (the owner's standing feedback; one file per rule) and `SatMaps/TASKS.md` (durable backlog). `STANDING_INSTRUCTIONS.md` and `AGENTS.md` bind here exactly as locally.
- **House skills** live in `.claude/skills/` (hard-task-protocol, delegation-protocol, source-fidelity, qc-ledger-discipline, pipeline-hygiene, constraint-capture, session-scope); load them on their triggers.
- **Current work:** the UI/UX overhaul v2 — `SatMaps/design/ux_overhaul/OVERHAUL_V2_DIRECTION_2026-11-08.md`, comps in `SatMaps/design/ux_overhaul/comps/`. Web app: `SatMaps/web` (`npm install`, `npm run dev`; tests `npx vitest run`, `npx tsc --noEmit`).
- **Data:** `SatMaps/web/public/data/*.json` are the payloads the UI reads (as of the snapshot date). `SatMaps/design/data` is carried without `pa_dials/`, `*.npz`, `*.pkl` and any file over 50 MB. Do not run NSE scrapers or the nightly from the cloud; treat feeds as read-only here and note any refresh need in TASKS.md for the local machine.
- **What this copy can and cannot do (measured 8 Nov 2026).** Can: everything under `SatMaps/web` (build, vitest, tsc, Playwright captures), every design doc, brief, ledger and `design/build_graph_v2.json`, the comps builder, python tests that read only `web/public/data` or small `design/data` files. Cannot: the nightly (`web/tools/refresh_all.py`), feed builders, studies and hindcasts; they need ~20 GB of git-ignored local data that is not here (`SatMaps/history/`, `web/tools/.bhav_wide*`, `design/data/alpha_cache/`, `design/data/feeds/_cache/`, `announcements_archive.jsonl`, `SatMaps/data/`, reg30 sqlite, R3 checkpoints). Tools that import `unidesk`, `manas_os` or `chartforge` (`build_theme_matrix.py`, `build_rts_*.py`, `lorentzian_*_glm.py`, `build_history_breadth.py`, `tools/intraday/collect.py`) need the monorepo and do not run here. No git history before the snapshot commit. Python has no requirements file; install what a script imports when needed. Data work stays on the local machine (Remote Control or a local session); record the need in `SatMaps/TASKS.md`.
- **Bhavcopy in the cloud (owner, 12 Nov 2026):** NSE's public daily file may be downloaded here (`nsearchives.nseindia.com`, cloud environment `satmaps`), paced, kept out of git. `SatMaps/web/tools/sync_bhav_followup.py` turns it into real candles and a follow-up since the payload session. The nightly and the plan builders still run only on the local machine (`SatMaps/TASKS.md`, 12 Nov entry).
- **Results documents in the cloud (owner, 14 Nov 2026):** "Decision 1 (Results PDFs — YES, Priority #1): Yes. Download and parse the NSE results PDFs (paced/throttled safely) to extract YoY and QoQ Sales, Operating Profit (EBITDA), and Net Profit (PAT) growth." This lifts "do not run NSE scrapers from the cloud" for quarterly-results filing documents only (`nsearchives.nseindia.com`, paced, raw files kept out of git): no other NSE endpoints, no nightly, no feed builders. Fetcher: `SatMaps/web/tools/fetch_results_docs.py` (`SatMaps/TASKS.md`, 14 Nov results-growth entry). On 14 Nov he also said "Allow the browser-style header here" (the same header `cloud_sync.py` sends). As of 15 Nov 2026 the fetch has not run from the cloud: the site drops requests with an honest User-Agent and the session's permission system refused the fetch command, so it runs once the owner adds an allow rule or runs it on the local machine.
- **Never** commit `.env`, tokens or broker credentials; the owner does every login himself.
- Sync back: the owner pulls this repo's branch on the local machine and merges into `koreanguy` by hand.

## Memory index (owner's standing feedback; auto-loaded here, one file per rule in `.claude/memory/`)

Read the linked file before acting in its area. Session state: `SatMaps/design/SESSION_HANDOFF_2026-11-08.md` (what was decided and what is next), then `SatMaps/TASKS.md`.

- [Methodology backbone: TradeTM > Arora > Stocksgeeks](.claude/memory/project-methodology-backbone.md) — India-market nuance is the point; knowledge digests in design/knowledge/
- [Filters miss Arora stocks](.claude/memory/feedback-filters-miss-arora-stocks.md) — discovery sensitivity before refusal strictness; validate vs practitioner picks; dynamic ADR-relative thresholds
- [Bulk coding+review → DeepSeek, then Grok 4.7, then GPT Sol 6.1 (codex.exe), then Haiku](.claude/memory/feedback-bulk-to-external-coders.md) — owner ladder 2026-11-07; scoped opencode.json works without --auto; main thread = major gates only
- [Haiku for everything, never Sonnet](.claude/memory/feedback_delegate_mechanical_to_haiku.md) — owner order 2026-11-01: every subagent model: haiku; supersedes Sonnet-implements
- [Coding+review → Codex Terra 6.1 (gpt-6.1-terra, desktop codex.exe)](.claude/memory/feedback-route-coding-deepseek-opencode.md) — owner 2026-11-01 "switch to Codex"; DeepSeek/OpenCode hung; main thread = major gates only
- [Project: Manas AI Trading OS](.claude/memory/project-manas-os.md) — active greenfield NSE swing-trading tool; locked decisions, architecture, anti-mashup rules, phase plan
- [Reply very brief by default](.claude/memory/feedback-reply-brief.md) — lead with outcome, don't over-explain or recap
- [Caveman mode ordered](.claude/memory/feedback-caveman-mode.md) — user-ordered 2026-07-12: terse fragments every reply, hook was active but compliance was loose; code/commits/security stay normal
- [Progress % vs vision, not checklist](.claude/memory/feedback-progress-vs-vision.md) — use NORTH_STAR.md scorecard; checklist-% caused a trust-breaking "75-80% done" claim
- [Ship-grade wave-close review](.claude/memory/feedback-ship-grade-wave-close-review.md) — 4 lenses every wave: QC, rendered UX ("what can't the user do here?"), big picture, adoption sweep; loop runs until tool complete
- [Steelman ML in audits](.claude/memory/feedback-steelman-ml-in-audits.md) — extract testable ideas regardless of code quality; every ML technique gets a "how we'd test it" answer
- [Edge-first, nothing off limits](.claude/memory/feedback-edge-first-nothing-off-limits.md) — adopt any repo/dataset that adds alpha; coherence is the only constraint; prefer NSE-official industry mapping
- [QC = feature-vs-ask + rendered-UX review, not pipeline green](.claude/memory/feedback-feature-ux-review-not-pipeline-qc.md) — screenshot every tab on real data, trace features to user's words
- [Fable review = entirety, not presence](.claude/memory/feedback-fable-review-entirety.md) — QC verifies every value correct+complete, never "does it render"; violated twice on Manas OS
- [Build frontend TO the wireframe ASCII](.claude/memory/feedback-wireframe-fidelity.md) — element-for-element vs WIREFRAMES.md; screenshot-vs-ASCII is the done-test; flagged 10+ times
- [Codex: abs paths + desktop binary for 6.1 Sol](.claude/memory/feedback-codex-abs-paths.md) — npm codex 0.144 rejects gpt-6.1-sol; use desktop codex.exe 0.164 via codex exec, prompt from file; abs python/npm paths
- [Method-first IA, not system tabs](.claude/memory/feedback-method-first-ia.md) — screens = scan/entry/size/manage/exit workflow; flagged angrily 2026-07-11
- [No blind-copy; dedup merges](.claude/memory/feedback-no-blind-copy-dedup-merges.md) — when grafting/adapting UI, check for duplication vs existing content + verify the merged result before presenting; scope grafts to exactly what's asked
- [Follow the controlling plan](.claude/memory/feedback-follow-controlling-plan.md) — reconcile + follow the handoff/plan sequence before improvising new work (bake-offs); don't jump its queue or let it rot stale
- [Live-first mode](.claude/memory/project-live-first-mode.md) — LIVE default, EOD confirmatory (user-locked 2026-07-11); EOD stays the gate/evidence layer, live never authors risk
- [Proactively run comprehensive UX audits](.claude/memory/feedback-proactive-ux-audit.md) — I default to code/guardrail QC + miss rendered usability holes until pointed at one; run the full "what can't the user do" screen-by-screen pass unprompted, every wave close
- [Credit discipline: Codex-first builds, scoped agents, terse turns](.claude/memory/feedback-credit-discipline.md) — agent deaths were quota not network; Codex quota is separate, use it
- [Honesty layer on every tab](.claude/memory/feedback-honesty-layer-every-tab.md) — what is this / what do I do / is it producing yet; check backing-table row counts; Alpha-tab gibberish 2026-07-18
- [User trader profile](.claude/memory/user-trader-profile.md) — Rs 1.5L, momentum instinct + good exits, leaks = late entries/late exits/micro-size/over-trading; 420-trade audit evidence
- [Reliability before features](.claude/memory/feedback-reliability-before-features.md) — binding priority: core/seams/backend tightness outranks feature waves; operational gate + seam check every wave-close
- [LLM account routing](.claude/memory/feedback-llm-account-routing.md) — never spend his OpenRouter credits on agent work; GLM/Grok/Gemini CLIs after HIS login only; never extract app auth
- [Caveman breaks on findings, not on procedure](.claude/memory/feedback-caveman-breaks-on-findings.md) — compress findings HARDER; corrected 3x in one session
- [TASKS.md is the durable backlog](.claude/memory/feedback-durable-backlog-tasksmd.md) — update same session, evidence-bearing entries, [~] partials, DROPPED section; session tool is not a record; §12/§13 in STANDING_INSTRUCTIONS
- [Practitioner name spellings](.claude/memory/reference-practitioner-name-spellings.md) — Chhirag Kedia (two h's); never "fix" names inside source transcripts
- [Main thread verifies, never implements](.claude/memory/feedback-sonnet-implements-opus-verifies.md) — 2026-08-23; executor now Haiku (superseded 2026-11-01)
- [No legal advice; SaaS-grade = reliability bar](.claude/memory/feedback-no-legal-advice-saas-grade-bar.md) — he wants tools that run/explain/self-check without him, not a product launch
- [Deliver a .md, not code](.claude/memory/feedback-deliver-md-not-code.md) — plan approval is not permission to implement; he routes coding elsewhere
- [Aggressive account, dynamic rules](.claude/memory/feedback-aggressive-dynamic-rules.md) — grade & re-plan, never blanket-block; wider bands for young IPOs/EPs; thresholds from backtest; owner picks risk profile
- [Subtract before add](.claude/memory/feedback-subtract-before-add.md) — SatMaps overload 2026-09-26: one no-scroll daily screen; every UI spec = kill list + wireframe + element manifest
- [Simple = low load, not plain](.claude/memory/feedback-simple-means-low-load-not-plain.md) — owner wants advanced attractive UI; reject visuals only if they ADD TODAY elements; "AI slop" 2026-09-27
- [Advanced viz, not numbers](.claude/memory/feedback-advanced-viz-not-numbers.md) — owner asks daily; never regress Flow/Breadth/treemap/RRG visuals; every analytic needs a visual + motion (spec §6.2)
- [Integrate docs = item ledger](.claude/memory/feedback-integrate-docs-item-ledger.md) — every supplied-doc item gets in/partial/missing/rejected→node; silent compression caught 2026-10-26
- [SatMaps data sources](.claude/memory/reference-satmaps-data-sources.md) — NSE scrape, earningspulse.ai, Dhan API cleared; bhavcopy has AVG_PRICE/NO_OF_TRADES/DELIV_QTY unused; NSE close = last-30-min VWAP
- [Layman-readable screens](.claude/memory/feedback-layman-readable-screens.md) — plain answer first, one hero visual, words-vs-normal not percentiles, jargon behind hover; EP/IPO/breadth flagged 2026-10-26
- [Edge-relevant analytics only](.claude/memory/feedback-edge-relevant-analytics-only.md) — every chart answers an edge question (unusual/who/act-hold-exit/is-edge-working) or goes to LAB; exception-first, no duplicates
- [Polymorphic testing, tests last](.claude/memory/feedback-polymorphic-testing.md) — pooled ≈0 = UNPROVEN not REJECTED; condition on regime×archetype×character×footprint×theme×catalyst with shrinkage/FDR/walk-forward; run tests after build; 2026-11-04 repeat: macro/breadth/sector conditioning axes mandatory, macro = axis never gate
- [SatMaps = brutalist identity](.claude/memory/feedback-satmaps-brutalist-identity.md) — owner rejected Claude-style restyle 2026-10-26; newsprint + Electric Blue, improve within it, preview before any restyle
- [Skills need proof of use](.claude/memory/feedback-skills-proof-of-use.md) — installed skills must be invoked + ported + cited + side-by-side screenshots; naming them in a spec ≠ use (chart skills miss 2026-10-26)
- [PROVEN needs fillable, machine-checked evidence](.claude/memory/feedback-proven-needs-fillable-machine-evidence.md) — lp_post_flush 'PROVEN' failed 2026-10-26: uncited N, last-12m −0.07R, close-entry unfillable after 18:00
- [Smart-money PRESENCE engine missing](.claude/memory/feedback-smart-money-presence-engine-missing.md) — owner's day-1 ask; 27-Oct-2026 ACUTAAS/HILINFRA/ONESOURCE misses; footprint-first list before any other work
- [SatMaps scope: personal SIP edge engine](.claude/memory/project-satmaps-scope-personal-sip-edge-engine.md) — restated 2026-10-28: swing + intraday, mine Quant.txt, 1-year chop backtests feed Presence weights
- [Modern traders over classical](.claude/memory/feedback-modern-traders-over-classical.md) — research leads with 2024-26 TraderLion speakers, Martin Luk, JLaw M.E.T.S., jsrev, Ariel H; classics brief; no early 'no edge' conclusions
- [Engine first; declutter = finetune, never remove screens](.claude/memory/feedback-edge-engine-over-ui-polish.md) — 2026-11-01: merging 12→5 tabs "killed my app"; never remove/merge screens, panels, stock card without explicit OK
- [Visual audits: question first](.claude/memory/feedback-visual-audit-question-first.md) — 2026-11-01 FLOW dot-cloud: every chart must let him SEE the answer, edge cases, group co-movement in 3s; emphasis/small multiples/heat strips
- [Studies are not vetoes](.claude/memory/feedback-studies-not-vetoes.md) — owner 2026-11-01 distrusts one-dimensional studies; integrate supplied methods, test them only inside their routed state, forward paper decides; resolve doc conflicts myself
- [Holistic model, not example-chasing](.claude/memory/feedback-holistic-not-example-chasing.md) — file every new example/reference into the L0–L7 market model; never pivot focus; starved test ≠ no edge
- [UX director hat every wave](.claude/memory/feedback-ux-director-hat.md) — owner 2026-11-05 'very shabby': render every touched tab on real data; research isn't done until it reaches a screen with its evidence word
- [Evidence words in LAB only; tool screens = verdict word + plain sentence](.claude/memory/feedback-evidence-words-in-lab-only.md) — owner 2026-11-08 'only getting worse'; two rules collided; kill list in design/UX_DIRECTOR_AUDIT_2026-11-08.md
- [UI/UX overhaul only (owner order 2026-11-08)](.claude/memory/feedback-ui-overhaul-only-2026-11-08.md) — drop other work; DeepSeek/Grok/Sol/Haiku executors; no datapoint wiped, re-visualize for a beginner; screenshot loop every round; token-lean
- [Coherence before re-skin](.claude/memory/feedback-coherence-before-reskin.md) — owner 2026-11-08 'coding over a mess': audit rules/definitions/windows/min-n, inline explainers; addendum binding
- [Polymorphic direction must be visible in the UI](.claude/memory/feedback-polymorphic-must-show-in-ui.md) — owner 2026-11-08: re-skin missed v2.6 ideas; verdict words carry the mood; graded scores, L0-L7 backdrop, teacher lanes; data layer counts as UI work
- [3-second gate: see the answer before reading](.claude/memory/feedback-three-second-gate.md) — owner 2026-11-08 'no improvements in UX/data viz'; compression is not design; chart form by question; IPO v2 small multiples = template
- [Explain, never remove: complete explainer as EPUB](.claude/memory/feedback-explain-dont-remove.md) — owner 2026-11-08 rejected the thin HTML guide; keep every concept, books, quant methods; simple visuals
- [Delegated sign-off: apply the owner's bar myself](.claude/memory/feedback-delegated-signoff-bar.md) — 2026-11-08: 3-s test, plain words, explainer ≤ 1 line/3 terms, no repeated row text, polymorphic visible; captures in summaries, approvals only for product decisions
- [Overhaul = new IA around the state machine, not per-screen tweaks](.claude/memory/feedback-overhaul-not-tweaks.md) — owner 2026-11-08 20:00; desk + drill-downs, palette stays, grammar goes, comps before build, no AI slop
- [Visual standard + text budget](.claude/memory/feedback-visual-standard-text-budget.md) — 2026-11-08: overhaul swapped visuals for sentences; visual per panel by chart form, <=180 words per face, visualsOnFace never decreases
- [Cloud snapshot repo (private, no history)](.claude/memory/project-cloud-snapshot-repo.md) — satmaps-work pushed 2026-11-08 to private sat10ic/satmaps; never push public koreanguy
