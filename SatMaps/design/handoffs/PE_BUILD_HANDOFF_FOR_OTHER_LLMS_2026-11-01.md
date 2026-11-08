# SatMaps polymorphic-engine build — handoff for other LLM coders

Written 2026-11-01 by the orchestrator (Claude) when the owner paused the build. Any model (Codex, DeepSeek, Grok, GLM, Gemini, Claude) can pick up a node from here. **Canonical node list: `design/build_graph_v2.json`** (PE_*, EP_HORIZON_LADDER, IPO_OUTCOME_STUDY). **Task log: `design/PE_TASKLOG.md`** (append-only).

## 0. Read first (in this order, ~20 min)
1. `CLAUDE.md`, `AGENTS.md`, `STANDING_INSTRUCTIONS.md` (repo root `C:/Users/satta/Downloads/koreanguy/`) — workspace bar.
2. `design/POLYMORPHIC_ENGINE_INTEGRATION_PLAN_2026-11-01.md` — controlling plan; §0 owner rulings are binding.
3. This file, then the node's own brief (column "Brief" below).
4. `design/PE_TASKLOG.md` — what happened last, and whether a node is claimed.

## 1. Owner rules (binding — violations get the work reverted)
- **Never remove or merge screens, tabs, panels, charts or the stock card.** Add, relabel or restyle only. (Owner, 2026-11-01: merging 12→5 tabs "killed my entire Satmaps app idea".)
- **Identity:** brutalist newsprint + Electric Blue; **blue = ACT only**. Engine/teacher elements are EXPERIMENTAL → ink/greys.
- **Studies are not vetoes.** Never report a method "REJECTED". Verdict words: PROMISING-IN-STATE / WEAK-IN-STATE / UNPROVEN / INSUFFICIENT-N. Test each setup only inside its intended market state; lift vs same-state matched controls is the headline; forward paper is the judge.
- **Grade, don't block.** Context rules lower a grade; hard vetoes only where a manual says "never" — quote it in a comment.
- **ULTRA_HIGH risk is the owner's choice** (2% / 12% heat / 8 positions); the survival layer runs inside it. Long-only.
- **No look-ahead.** Every historical computation uses bars/files known as of that session. The locked year 2025-11-01..2026-10-27 is SPENT (`design/data/LOCKED_YEAR_LOG.jsonl`) — no holdout claims on it.
- **Plain words first**, jargon behind hover; every new block says what it is and whether it is producing yet.

## 2. Safety rules (non-negotiable)
- Never read, print or copy `.env` or any credential/token file (`~/.local/share/opencode/auth.json`, Dhan tokens, etc.).
- No `git commit/push/reset/checkout/stash` — the orchestrator commits locally after review.
- Never stop processes on ports **8181** (Desk API), **4173** (preview), **5197/5198** (dev servers).
- Never spend the owner's OpenRouter credits; LLM/VLM calls inside the product only in the 18:00–21:30 EOD window via owner-logged-in paths.
- If a patch fails to apply: STOP and report. No PowerShell/Node/git-restore workarounds (a coder once deleted a file this way).
- Don't delete files outside your node's scope.

## 3. Environment
| What | Value |
|---|---|
| Repo | `C:/Users/satta/Downloads/koreanguy/SatMaps` (branch `ipo-ep-rebuild`; last checkpoint commit `7bf22498f`; everything since is uncommitted) |
| Python | `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe` (absolute path — bare `python` may not resolve in sandboxes) |
| Node / npm / npx | `C:/Program Files/nodejs/node.exe`, `npm.cmd`, `npx.cmd`; run frontend commands from `SatMaps/web` |
| pytest | `python -m pytest -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_<yourtag> <paths>` (the basetemp avoids Windows `WinError 5`) |
| Frontend checks | `npx tsc --noEmit`, `npx vitest run`, `npm run build` |
| Screenshots | `node tools/rb_vision.cjs http://127.0.0.1:5198 design/data/rb_vision/<tag> market,tonight,setups,command,lab light 1600 1000` (headless; dev server on 5198 must be up) |
| Nightly | `python web/tools/refresh_all.py --asof YYYY-MM-DD [--force]` — long (~1 h); don't run it while another nightly runs |
| Data | producers in `web/tools/*.py` write `web/public/data/*.json`; history in `design/data/` |

Coder notes (2026-11-01): OpenCode `opencode-go/deepseek-v4.1-flash` hung at "Running" on a one-word test. Codex desktop binary (`AppData/Local/OpenAI/Codex/bin/<hash>/codex.exe exec --model gpt-6.1-terra`) reviews well; as a builder it stopped early in its sandbox — with `-s danger-full-access` (owner-approved for SatMaps) it still left partial work, so give it one node at a time and insist on the done-test.

## 4. How to pick up a node
1. In `design/build_graph_v2.json`, choose a node with `status` TODO whose `deps` are all DONE and no `claimed_by`. Set `status: "IN_PROGRESS"`, `claimed_by: "<your model id> <host>"`.
2. Append a claim line to `design/PE_TASKLOG.md`.
3. Touch only the files listed for your node (table below). If you must touch another file, say so in the task log first.
4. Finish the done-test. Partial work is allowed only for a genuinely blocked item, and the blocker must be named (exact missing file/field).
5. Set `status: "REVIEW"` (not DONE — the orchestrator marks DONE after its gate), append a result line to the task log, and one JSON line to `design/MODEL_WORK_LOG.jsonl`:
   `{"id": "attr-satmaps-<node>-<yyyymmdd>-<nnn>", "completed_at": "<ISO+05:30>", "deliverable": "...", "model": "<exact model id>", "host_tool": "...", "scope": "<files>", "tests": "<counts>", "not_done": "..."}`

## 5. State at the pause (2026-11-01 evening)
- **Built and verified:** PE_STATE, PE_FOOTPRINT, PE_SURVIVAL, PE_COMPANION, PE_KALMAN, PE_IPO, PE_EXITS, PE_TEACHERS (r3). Nightly wiring done (teachers after build_setups, then decisions).
- **Stopped mid-work (partial edits are in the working tree — run the tests before building on them):**
  - PE_REVIEW_FIXES: a Haiku agent was finishing the 7 findings. Codex had done #1 (RC exhausted → 0 shares, `pe_survival.py:484/519`), #4 partly (gates → grades, `teachers/grade.py:155-180`), #5, #6 partly, #7 partly; #2 theme-cap open book NOT done; #3 dispatcher as-of partial. Suite was 269 pass / 5 fail before the Haiku pass.
  - PE_UI r3: screenshot fixes (MARKET repeats the state 3×; Hurst box wraps; TONIGHT weather step still shows old SELL-OFF/BOUNCE/RECOVERING/NORMAL control → relabel to phases; remaining old-regime wording in armed.tsx, finetune.ts, regimeSay.ts, conceptBreadth.ts, archetypes.ts, TodayScreen.tsx, footprint.tsx, PhaseStrip; HoverBus dimming on MARKET charts).
- **A forced nightly for 2026-10-30** was left running to completion (killing it mid-run risks half-written data). Check `design/agent_briefs/_nightly_20261030_pe.log` tail for `committed` and any FAILED step.
- **PE_SPRINTS is BLOCKED** on PE_REVIEW_FIXES: the kit is ready (`tools/testlab/polykit/r5_run.py` → `main()`, ~15 GB RAM with 3 workers; then `r5_report.load_and_write()`), but must run on the fixed teacher grading.

## 6. Open nodes
| Node | Status | Files you own | Do not touch | Done-test | Brief |
|---|---|---|---|---|---|
| PE_REVIEW_FIXES | IN_PROGRESS (paused) | `web/tools/pe_survival.py`, `snipes.py`/`build_setups.py` sizing call sites only, `web/tools/teachers/*`, their tests | `web/src`, `refresh_all.py`, `tools/testlab` | 7 findings fixed + tests; teachers/decisions rebuilt for 2026-10-30; fire counts before→after (before: MANAS 2, SAKATA_DALTON 108, CHHIRAG 12, UMANG 16); suites green | `design/agent_briefs/CODEX_PE_REVIEW_FIXES_2026-11-01.md` + findings `design/agent_briefs/CODEX_PE_ENGINE_REVIEW_report.md` |
| PE_UI (r3) | IN_PROGRESS (paused) | `web/src/**` | Python producers (except tiny exports agreed in the task log) | items listed in §5; tsc/vitest/build green; recapture screenshots; zero blue on engine elements; NAV_GROUPS unchanged | `design/PE_UI_INTERLINK_SPEC_2026-11-01.md` + `design/agent_briefs/CODEX_PE_UI_R2_2026-11-01.md` |
| PE_SPRINTS | BLOCKED | `tools/testlab/polykit/**`, `design/research/PE_SPRINTS_S1_S5_2026-11-01.md`, `design/data/pe_forward_candidates.json` | `web/tools/teachers/*` (import only), `archetypes.py` (import only), `web/src` | report tables per sprint × router state: n, N_eff, lift vs matched control (CI), net R (CI), recent-12m column (not a holdout), FDR q, verdict word; forward candidates file; sanity counts | `design/agent_briefs/CODEX_PE_TESTKIT_R5_2026-11-01.md` |
| PE_WRAPPERS_ASOF | TODO | `tools/testlab/polykit/` (new adapter module), `design/research/PE_WRAPPER_ROUTES.md` | builders' logic | route per wrapper (a re-run per session / b daily archive forward-only / c not testable) + adapters with no-look-ahead tests | node card below |
| PE_TEACHER_COVERAGE | TODO (after REVIEW_FIXES) | `web/tools/teachers/grade.py`, `rule_map.py`, tests | dispatcher gating semantics | new grade checks, each citing rule ids with fire/no-fire fixtures; `RULE_IMPLEMENTATION_MAP.md` regenerated; no padding | `design/research/teachers/RULE_IMPLEMENTATION_MAP.md` (NOT_YET rows carry per-rule reasons) |
| EP_HORIZON_LADDER | TODO | EP study producer (find where `ep.json` `study` is built: grep `"med20"` in `web/tools`), `web/src/views/ep/EpScreen.tsx` card | other EP tiles | see card below | node card below |
| IPO_OUTCOME_STUDY | TODO | `web/tools/build_ipo.py` (study block only) or a new `web/tools/ipo_study.py`, `web/src/views/ipo/*` (new card) | IPO class logic | see card below | node card below |
| PE_FORWARD_PAPER | TODO (after SPRINTS) | `web/tools/lanes.py`/`decisions.py` (new lane source), LAB table | sizing (stays 0 / attention-only) | frozen pre-session; nightly score; LAB table | — |
| PE_VLM | TODO (needs owner LLM login + billing OK) | `web/tools/advisor_gemini.py`, previews | — | do not start without the owner | plan PE_VLM row |

### Node card: EP_HORIZON_LADDER (owner question 2026-11-01: "is 30 days really a right time point to check EP or dEP returns..shouldn't it be much lower?")
Today `ep.json.study` has median/avg/win/broken at 5, 20 and 60 sessions **from the event-day close**, pooled across all market states; the EP card shows only the 20-day point ("a month later"). Facts in the data: at 5 days, gaps of 8–12% / 12–20% had median +1.16% / +1.25%, while 6–8% gaps had −1.66% — the 20-day pooled dot hides this.
Build: horizons D1, D3, D5, D10, D20 (D60 kept as "drift"); entries that were fillable (day-2 open, and buy-stop above day-1 high at max(open, trigger) if high ≥ trigger); per horizon: median, win %, MFE (median), share reaching +2 ADR before a close under the day-1 low; split by router state (from `design/data/polykit_cache` / `market_state` history) × gap bucket × shape (gap vs no-gap) × EP vs dEP. UI: replace the single dumbbell with a horizon ladder (small multiples per gap bucket, D1→D20 along x), state toggle, n on every cell, "not yet proven" badge kept. Done-test: numbers reproduce by a second route for 3 events; cells with n < 30 greyed.

### Node card: IPO_OUTCOME_STUDY (owner question 2026-11-01: "Why isn't such a study done for IPO bases?")
No outcome study exists on the IPO screen. Same design as the EP ladder: events = IPO base breakouts and initial-high breakouts (fillable buy-stop), grouped by Chhirag class (`ipo.json` items' class fields from `build_ipo.classify_ipo_base`) × listing-age bucket (d15–30 / 30–75 / 75–250) × router state; horizons D3, D5, D10, D20, D40; median, win %, MFE, share reaching +2 ADR before the base low; include delisted/suspended IPOs. Earlier one-dimensional work found IPO d15–75 at +0.35R (n 60, heavy-tailed) — report it only as context. UI: an IPO-screen card "what usually happens after this base", same ladder component as EP.

### Node card: PE_WRAPPERS_ASOF
`web/tools/teachers/base.py` TagWrap (17, read `build_setups.py` tags) and ArchWrap (6, read `archetypes.py`) wrap nightly artifacts, so history can't see them. `archetypes.build` takes `--session` but reads nightly artifacts. Daily archives (`design/data/candidate_archive/`, `presence_archive/`, `decisions/`) are 2026-only. Deliver the route table and adapters; never fake history from today's files.

## 7. What the orchestrator checks before marking DONE
Tests re-run independently; 1–2 numbers recomputed by a second route; UI screenshots at 1600×1000 vs the spec (question-first: can the owner SEE the answer in 3 seconds?); no removed screens; no blue outside ACT; work-log line present.
