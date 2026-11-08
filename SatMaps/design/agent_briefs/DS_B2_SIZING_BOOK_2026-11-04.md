# DeepSeek brief B2: a missing positions file must mean "no open positions", not "refuse all sizing" (SatMaps)

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`.
Audit source: `design/research/AUDIT_LEDGER_CODEX_2026-11-04.md` findings B2 + H1 (sizing tests). Owner rules: the owner chose ULTRA_HIGH (2% risk / 12% heat / 8 positions); risk must never be silently reduced; "grade, don't block".

## What is wrong (verified)
`web/tools/pe_survival.py` `open_book()` (~lines 453-480), used by the theme cap in `web/tools/snipes.py` (~841) and `web/tools/build_setups.py` (~731-846 `theme_book()`):
1. `positions.load_manual()` returns status `MISSING` (the owner has no `design/data/positions/positions.json`; holdings screen says "none on file"). `_open_positions()` turns any non-OK status into `None`, and `open_book` then returns `[{'kind':'unavailable','reason':'open positions file unavailable or invalid; sizing refused'}]` → every card sizes 0. Run it: `open_book('2026-11-03', lambda s: None)` → refusal.
2. When `session != stamps._bhav_max()` it refuses too ("historical open positions unavailable for requested session; sizing refused"), so any rebuild of an older session sizes nothing.

## Required behaviour
- `MISSING` (no file) → empty book `[]` plus a visible note in the sizing reason: "no positions file: open book empty (theme cap sees 0 open risk)". Sizing proceeds.
- `INVALID` / unreadable file → keep failing closed (refuse), but the reason must say exactly that the positions file is invalid and how to fix it; it must reach the card's sizing reason (so the UI shows why size is 0).
- Historical session (session < latest bhav date): build the book from manual positions whose `entry_date <= session` (existing filter) and say in the note "historical replay: positions closed since are not reconstructed". Do not refuse. If the closed-trades log (`design/data/positions/trades.jsonl` via `positions.load_trades` — check it exists in `web/tools/positions.py`) can reconstruct positions open on that session, use it; otherwise the note above.
- Keep the theme-cap arithmetic unchanged (existing test: ₹2,500 existing theme risk → ₹500 headroom under ULTRA with RC_t ₹30,000 and a 10% theme cap).

## Also fix the 5 red sizing tests (real fixes, never weaken assertions about risk)
Run `python -m pytest -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_b2 web/tools/test_core_audit_fixes.py web/tools/test_ege_w0_profiles.py web/tools/test_pe_survival.py` and fix:
- `NameError: name 'theme_book' is not defined` (build_setups.py:759 inside `card_size`) — the tests extract `card_size` via AST into a namespace; make `card_size` not depend on a module-level helper that the extraction can't see (e.g. pass the book in, or resolve it via a module attribute that the test namespace provides), keeping production behaviour identical.
- `KeyError: 'experimentSleeve'` — find which producer/test disagrees on the key and align to the profile schema in `web/tools/risk_profile.py` / `config/risk.json` (read them; don't invent keys).
- The test that expects a sized card but gets the B2 refusal — passes once B2 is fixed.

## Tests to add
MISSING → sizes normally with the note; INVALID → refuses with the explicit reason; historical session → no refusal, note present; theme-cap headroom unchanged.

## Rules
- Edit only: `web/tools/pe_survival.py`, the sizing call sites in `web/tools/snipes.py` and `web/tools/build_setups.py` (sizing/theme-book code only), the three test files above, new tests. Do not edit `positions.py` unless a missing accessor is needed (say so).
- No git commands. Never read `.env`. Do not run the nightly or write `web/public/data`. Never stop processes on ports 8181/4173/5197/5198.
- When done, append ONE line to `design/MODEL_WORK_LOG.jsonl`: `{"id":"attr-satmaps-ds-b2-sizing-book-20261104-001","completed_at":"<ISO+05:30>","model":"deepseek-v4.1-flash","host_tool":"opencode run (opencode-go)","scope":"<files>","tests":"<counts>","not_done":"<or empty>"}`.
- Final message: changed files with line numbers, test results (also run `web/tools/test_refresh_w2.py`), anything not done.
