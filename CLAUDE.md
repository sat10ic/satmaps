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
- **Never** commit `.env`, tokens or broker credentials; the owner does every login himself.
- Sync back: the owner pulls this repo's branch on the local machine and merges into `koreanguy` by hand.
