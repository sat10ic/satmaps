# Author's reply to the v2 feedback: reconciled into SatMaps (2026-11-07)

Input: the doc author's answers to §5 of `FEEDBACK_POLYMORPHIC_DOC_V2_2026-11-07.md`, forwarded by the owner (pasted text; treated as data, filed by layer). It also proposes a Regulation 30 disclosure-drift study. The paper it cites (`LLM-Driven Regulation 30 Disclosure Drift in Uncovered Indian Sm.md`) was **not supplied to me**; its content is known only through the author's summary.

## 1. The five answers, and what each changes
| Q | Author's answer | My reading | Change in SatMaps |
|---|---|---|---|
| 1. "3× alpha" on FII streak reversal | practitioner heuristic from a retail F&O guide; no sample, no t-stat; author drops it as a constant | Agree: hypothesis, not a parameter | `AR_FLOW_BACKFILL` acceptance now includes the test exactly as the author restates it: positive-flow days with Z_FII,60 > +1 partitioned by prior sell-streak length k ∈ {0, 1–3, 4–6, ≥7}; forward 5/10/20-day Nifty 50 and MidSmall 400 returns vs matched baselines; axis only |
| 2. TREPS cash bands 3.5–6.8% | aggregate active-equity cash-to-AUM, brokerage trackers 2018–2025; author agrees the aggregate hides the cap-tier split | Agree. Our September numbers: industry ~4.0%, active equity ~4.6%, small-cap funds 13–16% | `UX_P1_FLOW_PANEL` shows **category-split** MF cash (large vs small-cap schemes) beside the Nifty 50 − Smallcap 250 spread, not one band |
| 3. Local models on a 3060 | no personal runs; figures are from Aug–Oct 2026 model cards and third-party benchmark sites (9B Q4_K_M ≈ 37–46 tok/s; MoE via Strata 6–60 tok/s depending on drafting; vision reader forced to CPU under 24 GB) | Unverified by either of us; the shape (≤10 GB 9B for sentinel, sparse MoE for EOD) stands | `PE_LOCAL_HARNESS` stays parked; model choice is an empirical step at unpark time, benchmarked on this machine |
| 4. ±₹1,500 cr FII noise band | 2019–2022 nominal artefact (Nifty 11–17k); author replaces it with rolling 60-day Z-scores or FII net ÷ NSE cash turnover | Agree and adopted: **no nominal-rupee thresholds anywhere** in flow axes | all flow quantities in `AR_FLOW_BACKFILL`, R3 axes and the flow panel are Z-scored (60-day) or turnover-normalised; still never a gate |
| 5. Dalton pages 121–171, 191–216 | blank in the supplied PDF (checked with pypdf and PyMuPDF); needs an EPUB or a complete PDF | Owner action: supply the file if wanted; until then Dalton's multi-day bracket rules stay out of the teacher ledgers | no node; noted in `design/research/teachers/` gaps |

The author also accepts the four disagreements (graded funnel, per-stock state vector, ULTRA_HIGH stands with 0.5% as a shadow column, harness parked). No open disagreement remains on §1–11.

## 2. Regulation 30 disclosure drift: assessment
**What is proposed.** Use an LLM as a structured extractor over Reg 30(6) corporate filings (order wins, capex, debt resolution, pledge release) for stocks outside the Nifty 500, where coverage is thin and filings are unstructured PDFs. Fields: `event_class`, `is_new_and_binding`, `order_value_cr`, `execution_months`, `normalized_shock` (order value ÷ market cap; annualised order ÷ trailing sales). Then an event study of post-filing drift from the first fillable session, against a keyword-regex baseline.

**Verdict: Likely a real L5 catalyst axis, and the right first job for a local model.** Reasons:
- It is **information extraction with checkable fields**, not chart opinion. A wrong `order_value_cr` is falsifiable against the PDF; a "looks constructive" is not.
- It feeds the layer where 2026 edge showed up: L5 sponsorship/catalyst. It is the "value-unlocking EP" of the Chhirag and Umang ledgers (order ÷ sales, order ÷ market cap), which `build_ep.py` cannot see today because it keys on price gaps and the results calendar only.
- **Feasible on current data (Certain):** `design/data/feeds/announcements.jsonl` holds 31,052 announcements with exchange timestamp `ts`, `category`, `subject` and the NSE PDF `attachment` URL, from 2025-12 to 2026-11. That is one year, enough for a first event study, not for the paper's 2019–2026 claim. PDF text is not stored; a polite fetch + text/OCR step is needed.

**Three traps the author lists, all adopted as hard rules of the study:**
1. Day-0 by broadcast time: `ts < 15:30` → Day 0 = t, entry t+1; `ts ≥ 15:30` → Day 0 = t+1, entry t+2.
2. Circuit-locked days are unfillable; measure from the first session with high ≠ low and turnover above the tier floor; matched random controls in the same L0–L4 state.
3. Regex baseline ablation ("order", "contract", "letter of award", "crore"): the extractor is promoted to an axis only if the top quintile by normalised shock beats the regex baseline with net CAAR(t_fill → t_fill+20) ≥ +4% after 1.5–2.0% small-cap friction, BH-FDR significant.

**Two more rules I add:**
4. Verdict words only; PROMISING-IN-STATE at best from a one-year sample. No lane, no size, no ACT from the study. Forward paper decides.
5. The extractor runs in the EOD window with read-only tools; its JSON is stored with the PDF hash so every number is re-checkable. Model: DeepSeek via OpenCode first (cheapest, already wired); a local model only when the owner unparks the harness.

**Where I disagree with the author:** "creates measurable alpha right now" is a claim, not a result. The paper's own numbers were not shown to me, and NSE small-cap order-win pops are famous for day-1 circuit locks followed by fades. The study decides.

## 3. Build-graph changes
- NEW `REG30_DRIFT_STUDY` (AR, after `AR_R3_CHOP_STUDIES`): PDF text fetch for announcements since 2025-12 (polite `nse_http`, cached), extractor with the five fields, regex baseline, event study with the five rules above, report with verdict words. Output: `design/research/REG30_DRIFT_STUDY_<date>.md`, extracted JSON under `design/data/reg30/`.
- `AR_FLOW_BACKFILL`: acceptance adds the streak-reversal test and Z-score/turnover normalisation; nominal thresholds banned.
- `UX_P1_FLOW_PANEL`: category-split MF cash.
- `PE_LOCAL_HARNESS`: first unpark use = Reg 30 extraction, not chart audit.

## Caveats
- The author's provenance claims (bottomstreet.com, brokerage trackers, benchmark sites) are theirs; I did not fetch them.
- The Reg 30 paper is unseen; the study design above stands on its own and does not depend on the paper's results.
- One year of announcements limits the first study to INSUFFICIENT-N for rare event classes (debt resolution, pledge release); order wins should have hundreds.
