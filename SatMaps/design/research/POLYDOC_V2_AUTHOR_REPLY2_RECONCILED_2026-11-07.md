# Author's second reply (AR_REG30_ORDER_DRIFT spec + 10 "recovered" teacher rules): review and what was added (2026-11-07)

Input: pasted text forwarded by the owner ("review and add"). Treated as data; every claim checked against the repo. Markers: Certain / Likely / Unverified.

## 1. Review verdict
- **REG30 spec: adopted, merged into the existing node `REG30_DRIFT_STUDY`** (no second node). It is a tighter version of what I registered earlier today, with two real improvements: the dual normalisation (order ÷ market cap **and** annualised order ÷ trailing sales, execution-months floor 6) and the fourth arm that conditions entry on post-event price structure (Chhirag's seven EP situations, Umang's hidden EP). Both are testable and stay inside the funnel rule (booleans only for fillability).
- **"10 newly recovered rules": the recovery claim is wrong for this repo (Certain).** All ten are already in `design/research/teachers/*_rules.md`, which were built from the plaintext manuals on 1 Nov (e.g. CK-112 2-at-2, MA-069 Strong Start, the MBI ratios in `umang_rules.md`). What is true is that **8 of 10 have no code**. So the value of the paste is a prioritised list of ledger rules to test, not new knowledge. Added as R3c.
- **Three things the spec assumes that we do not have (Certain):**
  1. a **point-in-time Nifty 500 membership** list (the engine uses the current list; `smoke.py:265` already flags this). Needed for "ex-Nifty 500 on the announcement date". Prerequisite, not optional.
  2. a **FY2019–FY2026 filings archive**: `announcements.jsonl` starts 2025-12. The first study runs on one year; the FY2019+ claim waits for an archive backfill.
  3. **PDF text**: attachments are URLs only; a polite cached fetch + text/OCR step is part of the node.
- **Unverified in the paste:** the SEBI 2:2:5 materiality rule and circular number (plausible; not checked), the "DellaVigna–Pollet" attribution, the kill-criterion threshold (50% fillable at t0+1) which is the author's choice, kept as a reporting line rather than a gate.
- **Two corrections to the spec:**
  - "Run the local RTX 3060 model in batch mode": the model is a choice, not a requirement. First run uses DeepSeek via OpenCode (already wired, cheapest); a local model only when `PE_LOCAL_HARNESS` is unparked. The schema is model-agnostic.
  - "if `PROMISING-IN-STATE` → `web/tools/in_play.py` & L5/L6 state vector": promotion to a product axis follows the normal gate (forward paper), not the study alone.

## 2. The ten rules: where they are, what was added
| # | Rule (teacher) | In ledger | In code | Added as |
|---|---|---|---|---|
| 1 | 25% at +4R de-risk; 2-at-2 scan (Chhirag) | yes (CK-112 for 2-at-2) | no | R3c exit arm X-CHHIRAG-4R; 2-at-2 → EGE_W9 (intraday) |
| 2 | First vs continuation pocket pivot; upward-wedge veto (Chhirag) | yes | pocket pivots yes, split no | R3c axes `pp_kind`, `upward_wedge_penalty` |
| 3 | IPO shakeout starter 0.5R at 5–6% stop, add on pivot (Chhirag) | yes | no | R3c two-tranche A5 entry variant |
| 4 | Three IPO clocks; time-compression risk (addendum) | yes | partial (`listed_sessions`, class clock) | R3c axis `time_compression_risk` |
| 5 | Crowding context (OFS %, subscription), IPO_EP (addendum) | yes | no | R3c axis where `ipo_identity` has the fields; else NOT-COVERED |
| 6 | UP_BASE / DOWN_BASE, repair duration (Umang) | yes | no | R3c axis `base_vs_prior_weekly_base` |
| 7 | Stock-nature quartet; inverted-U tightness (Umang) | yes | no | R3c axes (4) + inverted-U test |
| 8 | MBI 20/50 ratios, 4.5R, warning day (Umang) | yes | mostly yes (`market_state.py`) | R3c: reuse; add warning day if missing |
| 9 | x = 1/(m+1) de-risk; TLR; Landry breadth (Sakata) | yes | no | R3c exit arm X-SAKATA; axes TLR, landry_pct |
| 10 | Strong Start / Busted; 20-MA close + emergency swing-low stop (Manas) | yes (MA-069) | no | R3c exit arm X-MANAS; Strong Start/Busted → EGE_W9 |

The exit arms matter most: the payoff gap (ours 2.2–2.5× vs Luk 8.0× / Qullamaggie 9.1×) is the biggest measured leak, and these are three more ways to hold the runner. All three are tested by state against X-LUK, the rule of thirds and the doc's chop harvest; none is chosen in advance.

## 3. Graph changes (7 Nov)
- `REG30_DRIFT_STUDY`: title and acceptance replaced with the merged spec (four arms, dual shock, fillability booleans, kill flag as a reporting line, PIT Nifty 500 prerequisite).
- NEW `AR_R3C_TEACHER_EXITS_AXES` (after `AR_R3_CHOP_STUDIES`): brief `design/agent_briefs/DS_R3C_TEACHER_EXITS_AXES_2026-11-07.md`. Launches when the R3 fix/rerun is accepted; the running R3 job is not restarted for it.
- `PE_TEACHER_COVERAGE`: evidence note that the ledgers already hold all ten rules and which lack code.
- `EGE_W9`: intraday teacher rules listed (2-at-2, Strong Start/Busted, Reg 30 t+1 open fills).

## Caveats
- Ledger coverage was checked by grep on rule names, not by reading each rule's full text against the paste.
- R3c adds ≤ 12 variants to a grid already carrying 33; BH-FDR is across all of them.
