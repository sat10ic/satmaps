[claude-code:unrecognized_model] {"model":"deepseek-flash","query_source":"sdk"}
**Built, registered, not run.** Study code paths for outcomes exist but were left unexecuted per the owner rule.

**Files (all new, no existing file edited)**
- `web/tools/jlaw_edges.py` — 5 pure functions over the panel with as-of index + `DEFS` layman labels + payload builder
- `web/tools/test_jlaw_edges.py` — 31 synthetic tests
- `tools/testlab/study_jlaw.py` — replay, cells, dry-run, `--preregister`, gated `--final`
- `design/data/jlaw_study/dryrun.json`, `jlaw_edges_study.json` (prereg, hash `db2db54335d7`, 140 cells)
- `web/public/data/jlaw_edges.json` — 143 candidates (14 snipes, 129 archetypes), session 2026-10-26

**Tests:** `pytest web/tools/test_jlaw_edges.py` → **31 passed**. With `tools/testlab/test_testlab.py` → **52 passed, 0 failed**. Registration verified from both CLI and import entry points.

**LP replay N vs ~2,017:** fresh **16,661**, raw **34,680** — 8.3× the reference. Replay is not the gap: it reproduces the production ledger exactly, **539/539 (session, symbol)** for 2026-09-20→10-16. The ledger's own 7,338 records over ~250 sessions = 29/session, matching my replay; ~2,017 implies 1.5/session. So the reference is a filtered subset — Likely: only flush-window entries (STRIKE+FLUSH = 19.7% of LP events → ~3,280, still 1.6× high) or only resolved non-void trades. **Unverified** which.

**Per edge (counts only; status undefined until `--final`)**
- Support stack: 2,687 present (≥3 floors) / 15,314 absent; 36 cells, both sides ≥144. Status: **NOT RUN**.
- Weekly support: 4,042 / 20,748; 36 cells. **NOT RUN**.
- Burst first: 10,689 / 14,101; 36 cells. **NOT RUN**.
- Burst on results: 332 / 1,427; 32 cells. **NOT RUN**.
- Moving with a leader: **17 / 23,252 — 0 cells declared**. Cannot reach N≥30.

**Implausible / needs owner attention**
1. Sympathy effectively never fires: 17 events in 5.3 years. Cause: results feeds only cover 2025-12-01→now (announcements) and 2026-07→now (earnings). Also caps `momentum_catalyst` to ~11 months, 7 of which are development.
2. ~2,017 vs 16,661 gap above.
3. Taxonomy quirk widened peers: PANACHE and CYIENT are both "IT Enabled Services".

**Assumptions**
- Study set = fresh entries (ledger's 5-session cooldown); raw also reported.
- UR bars built with open=close (panel has no opens) and volume ≈ turnover/close.
- `snipes.footprint`/`_bhav_day` stubbed — display-only fields.
- Unavailable readings = `na`, never folded into the control group.
- `cvar_floor_r` left `None` (no invented owner limit), so grid can never mint PROVEN; status comes from the brief's delta rule.
- Work-log append **skipped** — the brief forbids editing existing files. Say the word and I'll append it.

**Risks:** `--final` rewrites nothing live, but it will take ~25 min replay + grid; proposal file is the only promotion path and only lists PROVEN cells.
