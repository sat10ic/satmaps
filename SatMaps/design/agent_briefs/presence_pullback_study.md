PRESENCE-PULLBACK STUDY — "don't chase the unusual names, buy them on the pullback". Exploratory study, pre-registered below. Deliverables: `tools/testlab/study_presence_pullback.py`, `tools/testlab/test_study_presence_pullback.py`, `design/data/presence_pullback/results.json`, report `design/PRESENCE_PULLBACK_STUDY_2026-10-31.md`. Nothing here touches production or the registry.

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps (Windows). Python C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe; pytest with `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_ppb`. RAM is limited (~15 GB, other jobs run): free arrays you no longer need; use the `--pool-cache` pattern from study_candidates if memory gets tight.

## Why (facts, Certain)
- July–Oct study (`design/presence_validation_2026-10-28/SUMMARY.json`): presence top-20 entered next open, exit day-5 close: −0.79% net (n 1,538); but 42.8% reached +5% within 5 sessions vs 27.9% for the liquid universe. The move exists; the naive entry/exit does not capture it.
- Phase 1 (`design/data/candidate_setups/results.json`, family PRESENCE_T1): buy-stop above the signal-day high, every exit: mean net R below zero (E1|X1 −0.073R, CI [−0.104, −0.043]).
- `snipe_ledger.py:208` fills a limit on a touch — optimistic. This study must NOT reuse that fill rule.

## Reuse (read first)
`tools/testlab/study_candidates.py`: panel loading (250 sessions to 2026-10-27), liquidity tiers, regime by date, the vectorised footprint (dvz, tz, LS, DCR, ADR) that matched the scalar code exactly, the PRESENCE_T1 flag computation (10 flags), matched controls, date-clustered bootstrap, BH-FDR, ADR-unit check, `tier_costs`. Import or copy its helpers; do not modify study_candidates.py or snipe_ledger.py (W0 just changed snipe_ledger).

## Pre-registration (write it to `design/data/presence_pullback/prereg.json` with a sha256 BEFORE computing any outcome; the report quotes the hash)
- **Signal (day t):** exception count ≥ 5 of the 10 PES §9.1 flags (same definitions as study_candidates PRESENCE_T1), not DISTRIBUTION class, liquid (MDVT ≥ ₹5 Cr), EQ, not circuit-locked on t. Secondary signal: ≥ 6 flags. Cooldown 5 sessions per stock.
- **Entries (all fillable):**
  - P1 (primary): limit buy at the signal day's AVG_PRICE (VWAP), live for sessions t+1..t+3. **Fill only on trade-through:** a session's low ≤ limit − 1 tick (₹0.05); fill price = min(limit, that session's open) (gap below → open). First session that trades through fills; no fill by t+3 → void "not filled".
  - P1-sens: same with trade-through at limit − 0.05 ADR (stricter).
  - P1-touch: same with touch (low ≤ limit) — reported ONLY to show how much touch-fill flatters; never a verdict cell.
  - P2: limit at signal-day close − 0.5 ADR, live t+1..t+3, trade-through rule.
  - C1 (comparison): next open (t+1), as in the July–Oct study.
- **Stop:** entry − 1.0 ADR (primary, defines 1R). Secondary stop: signal-day low (report separately).
- **Exits (from the fill day):** X_T15 = target entry + 1.5 ADR, else stop, else close of fill-day+3; X_T20 = target + 2.0 ADR, else stop, else close of fill-day+5; X_D5 = close of fill-day+5 (no target). Same-bar stop and target → stop (conservative). Gap through the stop → exit at the open.
- **Costs:** `tier_costs` per liquidity tier, both sides.
- **Primary outcome:** absolute mean net R and mean net % per trade; plus fill rate, win rate, p05/p95, profit factor, mean MAE/MFE (statistics only).
- **Controls:** (a) the same entries/exits on matched random liquid stock-days (same session, same liquidity tier); (b) C1 next-open on the same signals; (c) the July–Oct study numbers quoted as context.
- **Uncertainty:** bootstrap clustered by date AND by stock (two-way: resample dates, then within-date stocks; or report both one-way CIs and take the wider). BH-FDR across all verdict cells (P1, P1-sens, P2, C1 × 3 exits × 2 signals).
- **Splits:** first half / second half of the window; regime (FLUSH / STRIKE / RECOVERY / NORMAL) and liquidity tier reported descriptively (no new cells for verdicts).
- **Verdict rule (fixed now):** a cell is "PROMISING" only if absolute mean net R CI-low > 0 (not just lift), both halves positive, ADR-unit check passes, q ≤ 0.10. Otherwise "NO EDGE SEEN" (or "LIFT ONLY" if it beats controls but CI-low ≤ 0).

## Tests
No-look-ahead (append future bars → signal and limit price at t unchanged); fill rules on synthetic bars (touch vs trade-through vs gap-below-limit vs no-fill); same-bar stop+target → stop; target/stop/time exits hand-computed; prereg hash written before outcomes (test that the runner refuses to compute outcomes if prereg.json is missing).

## Report (≤ 1,500 words, tables)
1. Window, signal counts per session, fill rates by entry.
2. Main table: signal × entry × exit → n, fill %, mean net R [CI], mean net %, win %, p05/p95, lift vs random, q, verdict.
3. Touch vs trade-through difference (how much the old fill rule flattered).
4. Halves, regime, liquidity tier (descriptive).
5. Plain-English answer in 3 lines: can the Presence move be captured with a pullback limit, yes / no / not yet, and by how much.
Never write PROVEN. Markers Certain / Likely / Unverified. No edits outside the 4 deliverable paths + a MODEL_WORK_LOG.jsonl record. No git. No .env. No network.

Final reply ≤ 250 words: the main table condensed, fill rates, the touch-vs-trade-through gap, the 3-line answer, runtime, prereg hash.
