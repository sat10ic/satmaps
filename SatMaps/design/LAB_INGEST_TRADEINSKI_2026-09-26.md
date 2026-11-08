# Lab ingest — TradeINski deep-dive corpus + indicator ideas (V1)

Author: Claude Opus 5.5 · Date: 2026-09-26 · Attribution-ID: `attr-satmaps-lab-tradeinski-20260926-001`
**Status:** ACTIVE ANNEX to `SATMAPS_MASTER_SPEC_2026-09-26.md` (Lab queue items 16–21). The master wins on conflict. Binding: master §3 rules (R1–R16), shadow-first (master §4.7), frozen split (discovery 2010–2019 / validation 2020 → cutoff).
**Sources:**
- `SatMaps/deepdive/` — 4 PDFs by @TradeINski, 1.3 GB: *Mega Deep Dive* (7,671 pages), *Active Deep Dive* (2,722), *Last Deep Dive* (404), *VCP_MODEL_BOOK* (249).
- `https://github.com/TradeINski/TV-Indicators` — 13 Pine scripts, read in full 2026-09-26. License: personal / non-commercial, no redistribution.

**What this adds:** the **ANTS** and **Momentum-Burst** setups that SatMaps lacks; an **RS rating** that does not punish long bases; multi-horizon **volume highs**; **3-weeks-tight**; and ~11,000 practitioner-labelled NSE winning examples that let the Lab measure **recall** ("would SatMaps have seen this?").

---

## 0. Rules for this material
1. **Privacy.** The deep-dive PDFs say "Please don't share with anyone". Keep them and everything extracted from them **local**. Do not upload pages or crops to any external API (vision LLMs, Jev, cloud OCR) **without the owner's explicit OK**. Use local tools (Tesseract OCR, OpenCV).
2. **License.** The Pine scripts are non-commercial, no redistribution. **Re-implement the formulas in SatMaps' own code; never copy the Pine source** into the repo. The ideas here are mostly public Stockbee / IBD / O'Neil concepts.
3. **Winners only.** The corpus shows moves that worked. It measures **recall and shape, never hit rate or expectancy.** Edge comes only from the simulator (master §4.5) on SatMaps' own signals.
4. **As-published first.** Every threshold is implemented exactly as published, and tested in the simulator before any tuning. Tuning happens only inside discovery and is counted in the configuration counter.

---

## 1. What gets ingested (and what does not)

| Item | Source | Ingest? | Becomes |
|---|---|---|---|
| **Anticipation (ANTS)** | EnVol Lite, Pro Volume, AIOI Lite, MB Kit | **yes** | detector `ANTS` + status + structure label (§2.2) |
| **TI65 trend intensity** | Stockbee 4% + TI65 | **yes** | feature + ANTS input (§2.1) |
| **Momentum Burst 4% + 2Lynch** | Stockbee 4% + TI65, MB Kit, Checklist | **yes** | detector `MB4` with a 6-tick 2Lynch score (§2.3) |
| **IBD-style RS rating** | AIOI | **yes** | `rsIbd` (0–99), merged into master Lab row 2 / QCOIL R1 (§2.4) |
| **Multi-horizon volume highs** | Enhanced Volume | **yes** | `volHighTier` label + chart annotation + feature (§2.5) |
| **3-weeks-tight close (3WTC)** | AIOI | **yes** | `wk3Tight` + weekly structure label (§2.6) |
| Persistent Intensity, U/D volume ratio, NR4/NR7, closing range, body-range expansion | EnVol Lite, AIOI, Pro Volume, MB Kit | **yes (features only)** | ML feature store (§2.7) |
| Reverse pyramiding | Pro Volume, MB Kit | reference only | already covered by the aggressive profile's add-on rule (master §4.2) |
| F&O lot-size tables, TMS intraday levels, VWAP, `request.financial` fundamentals, colour ladders, R-calculators | various | **no** | cash-market EOD tool; fundamentals not available offline; sizing already in `computeLevels` |
| **Deep-dive corpus** (4 PDFs) | `SatMaps/deepdive/` | **yes** | `lab/deepdive/examples.parquet` + recall study (§3–§4) |

---

## 2. Definitions (Engine; one implementation each; point-in-time)
All computed in the panel builder for the 16-year panel **and** in the nightly builder for the payload, on shared test vectors (R5). Daily bars unless stated. `vol` = volume; `c/h/l/o` = close/high/low/open.

### 2.1 TI65 (trend intensity)
`ti65 = SMA(c, 7) / SMA(c, 65)`; flag `ti65Strong = ti65 ≥ 1.05`. Null with < 65 bars.

### 2.2 ANTS — Anticipation (a quiet day inside a strong trend)
```
ANTS on session t when:
  |c_t / c_{t−1} − 1| ≤ 0.004          (as published: ±0.4%)
  ti65_t ≥ 1.05                         (as published)
  adtvCr ≥ 5                            (SatMaps liquidity line; the "as-published" variant omits it — flag antsPublished)
Plan (SatMaps):
  pivot = high_t (buy-stop above the quiet day) · stop = low_t, capped at 1.5 × ADR20 below the pivot (a cap flag if applied)
  houseFamily = BO_5STAR · planFamily = ANTS · patternName = "anticipation · quiet day in a strong trend (TI65 1.09)"
  K2 status = "Anticipation — quiet day" (priority just below `Tightening`) · structure label `Anticipation`
```

### 2.3 MB4 — Momentum Burst (Stockbee 4%) with the 2Lynch score
```
MB4 on session t when (as published):
  c_t / c_{t−1} ≥ 1.04 · vol_t > vol_{t−1} · vol_t ≥ 100,000 shares
SatMaps variant (default): replace the share floor with adtvCr ≥ 5 (flag mb4Published for the as-published one)
2Lynch ticks (each shown on the card; score 0–6). Claude's translation of the checklist prose — the owner confirms:
  2  "not up 2 days in a row":   NOT (c_{t−1} > c_{t−2} AND c_{t−2} > c_{t−3})
  L  linear trend:               eff20_{t−1} ≥ 0.30 AND pi21_{t−1} ≥ 11            (pi21 = up-closes in the last 21 bars)
  Y  young trend:                count of MB4 events in the prior 63 sessions while close > ema50 ≤ 3
  N  narrow range before:        (h_{t−1} − l_{t−1}) ≤ 0.5 × ADR20₹  OR  NR7 on t−1
  C  narrow consolidation:       (max10H − min10L)_{t−1} / min10L_{t−1} ≤ 0.12
  H  close near the high:        c_t ≥ l_t + 0.7 × (h_t − l_t)                     (= the E2 strong-close rule)
Plan: pivot = h_t (continuation), or E2 at the close when H holds · stop = l_t (the burst-day low), capped at 2 × ADR20
houseFamily = BO_5STAR · planFamily = MB4 · status "Momentum burst · 2Lynch 5/6"
```

### 2.4 IBD-style RS rating (fixes the long-base RS problem)
```
perf = 0.4 × (c/c_{−63} − 1) + 0.2 × (c/c_{−126} − 1) + 0.2 × (c/c_{−189} − 1) + 0.2 × (c/c_{−252} − 1)
rsIbd = percentile rank of perf across the liquid universe that session, scaled 1–99 (ties → average rank)
rsIbdVsIndex (variant) = the same with each term divided by NIFTY MIDSMALLCAP 400's own term (index closes, master §4.1)
```
Null when < 252 bars (young listings use the IPO rules instead). This becomes the first sub-rule of QCOIL §8.3 R1 (long-base RS): the R1 study compares **RS63 ≥ 90** vs **rsIbd ≥ 80** vs the **RS-line high** on admission timing and validation mean R.

**Display change (only after the R1 study passes and the owner approves):** the Desk shows a single `RS` value = `rsIbd`; RS63 moves to the Lab (master §1.3: one number per concept).

### 2.5 Volume-high tiers
```
volHighTier_t = the longest N in {1260 (5Y), 756 (3Y), 252 (12M), 126 (6M), 63 (3M)} with vol_t = max(vol, N sessions)
                AND vol_t ≥ 1.25 × vol_{t−1}; otherwise null
labels: "5Y vol high" · "3Y vol high" · "12M vol high" · "6M vol high" · "3M vol high"
```
Uses the 16-year panel for history; a session inside a corporate-action window (data review Gate A4) → null.

### 2.6 Three-weeks-tight close (3WTC)
`wk3Tight = (max − min) / max of the last 3 completed weekly closes ≤ 0.02` (weekly bars as in QCOIL §1.3; completed weeks only, no repaint).

### 2.7 Minor features (ML feature store only)
| Feature | Definition |
|---|---|
| `pi21` | count of `c_i > c_{i−1}` over the last 21 bars |
| `udr50` | Σ vol on up-close days / Σ vol on down-close days, 50 bars (null if the denominator is 0) |
| `nr4`, `nr7` | today's true range ≤ the smallest of the prior 3 / 6 true ranges |
| `closeRange` | `(c − l)/(h − l)` (0–1; null if h = l) |
| `bodyExp` | `(|c−o| − |c₋₁−o₋₁|) / |c₋₁−o₋₁|` (null if the prior body = 0) |

### 2.8 Fixtures (`tools/test_tradeinski_defs.py`)
| # | Case | Expected |
|---|---|---|
| TI1 | 65 closes of 100, then 7 closes of 106 at the end (so SMA7 = 106, SMA65 = (58×100 + 7×106)/65 = 100.646) | ti65 = 1.0532 → strong |
| AN1 | TI1 series, then c_t = 106.30 vs c_{t−1} = 106.00 (+0.28%) | ANTS = true |
| AN2 | same with c_t = 106.50 (+0.47%) | false |
| MB1 | c_{t−1} 100, c_t 104.2, vol_t 2.1M > vol_{t−1} 1.4M, h 104.5, l 100.3 | MB4 = true; H tick: 104.2 ≥ 100.3 + 0.7 × 4.2 = 103.24 ✓ |
| MB2 | the prior two closes both up (98 → 99 → 100) | "2" tick ✗ |
| RS1 | three symbols with perf 0.30 / 0.10 / −0.05 | ranks 99 / 50 / 1 |
| VH1 | vol_t = the 3-year max but not the 5-year max, vol_t = 1.4 × vol_{t−1} | tier = "3Y vol high" |
| VH2 | the same but vol_t = 1.2 × vol_{t−1} | null (the 25% jump rule) |
| W1 | weekly closes 100, 101.5, 101.0 | (101.5 − 100)/101.5 = 1.48% → wk3Tight = true |

Check the arithmetic in the test comments.

---

## 3. Deep-dive corpus ingestion (local pipeline)

### 3.1 What the PDFs contain (verified 2026-09-26)
- **Mega Deep Dive** (created 2024-09): **7,659 examples** of 8–20%+ swings in the top ~850 NSE stocks with 50-day average turnover > ₹10 Cr, 2010–2024, "inspired by Stockbee and Qullamaggie". Counts: ANTS 788 · BB 1,264 · CD 1,598 · CT 3,715 · EP 16 · IPO 278. Short forms (page 4): ANTS, BB, DEP, EP, CT, CD, IPO, **LTB (Low Threshold BO)**, plus an **"R" suffix** convention (meaning on page 4; **read and record it**, it was not captured here).
- **Active Deep Dive** (2025-09): 16 categories: CT 817 · CD 298 · BB 362 · EP 15 · DEP 372 · SIP 44 · ANTS 84 · PB 107 · IPO 76 · WSS 329 · DCT 107 · DDEP 22 · DPB 9 · STS 23 · TB 37 · DSIP (count cut off). Shorts: WSS, DCT, DDEP, DPB, STS, TB, DSIP.
- **Last Deep Dive** (2025-11): 404 image-only pages; categories unknown until read.
- **VCP_MODEL_BOOK** (2024-10): 249 annotated charts with entry-reason text (e.g. "IB TBA Entry", "GU + good enough MF", "RTR – Little CC") and a stats table per chart.
- **Page format:** one TradingView screenshot per example: ticker in the header plus a large watermark; a setup-code label with an arrow at the entry bar (e.g. "CT"); a measured-move box (e.g. "17.67%"); a sector / market-cap / ADR / RVOL panel. **No machine-readable text on example pages.** Section-divider pages *do* have text, which gives page ranges per category. Some *Active* pages use transparency: composite them onto black before OCR.

### 3.2 Pipeline (`tools/deepdive_extract.py`, local only)
1. **Section map:** read the text of every page; divider pages ("(ANTS - Anticipation Setup)", "1. (CT) Continuation - 817", …) → `lab/deepdive/category_ranges.json` (file, first page, last page, code, expected count). Check: the example count per range = the stated count (± 1%).
2. **Image export:** the embedded image per page (pypdf `page.images[0]`); alpha images composited on black; stored at `lab/deepdive/img/<file>/<page>.png`.
3. **Ticker:** Tesseract on the watermark region (centre, large font) **and** the header line; normalise to an NSE symbol; validate against the union of historical bhavcopy symbols (fuzzy match, Levenshtein ≤ 1; ambiguous → review queue).
4. **Measured move %:** OCR of the measure box (the regex `\d+\.\d+%`).
5. **Entry bar → date:**
   - (a) find the setup-code label (a coloured-text mask plus OCR of "CT", "CD", …) and the arrow tip below it → pixel x;
   - (b) detect candle columns (vertical body/wick segments) → the bar index of the x;
   - (c) OCR the x-axis month / day labels → anchor dates;
   - (d) map the bar index → a session using that ticker's panel calendar between the anchors;
   - (e) **refine:** among sessions within ±5 of the estimate, pick the one whose max gain over the next 20 sessions best matches the measured-move %, tie → the nearest.

   Record `dateMethod` (axis / refined) and a confidence 0–1.
6. **Label text** (VCP book): OCR every annotation string into `notes[]` (kept verbatim, local).
7. **Output** `lab/deepdive/examples.parquet`: `file, page, category, codeRaw, rSuffix (bool), ticker, entryDate, measuredMovePct, confidence, dateMethod, notes, extractionVersion`.
8. **Review queue:** confidence < 0.7 → `lab/deepdive/review.csv`, with page references so the owner can fix rows by hand if desired (optional).

### 3.3 Accuracy gate (pilot before the full run)
- **Pilot:** 200 pages stratified by file × category.
- **Hand-check:** 50 random pilot rows against the images.
- **Pass:** ticker exact ≥ 95% · entry date within ±2 sessions ≥ 90% · category = the section map 100%.
- **Fail** → fix the pipeline, re-pilot. Only then run all ~11,000 pages (an overnight local batch).

### 3.4 Category → SatMaps mapping (`config/deepdive_map.json`)
| Corpus code | Meaning | SatMaps house family | Nearest SatMaps detector(s) today → after this spec |
|---|---|---|---|
| CT | continuation breakout | BO_5STAR | BASE_ON_BASE, FLAT_BASE_CHEAT → **+ MB4** |
| CD | consolidation breakout | BO_5STAR | FLAT_BASE_CHEAT, SQUEEZE, BASE_ON_BASE |
| ANTS | anticipation | BO_5STAR | none → **ANTS** |
| LTB | low-threshold breakout | BO_5STAR | (definition to be read from the PDF; until then, unmapped) |
| BB | bottom bounce | OTHER | UNDERCUT_RALLY (closest); **no dedicated detector** → a Lab candidate after the recall study |
| EP / DEP | episodic pivot / delayed | EP_FAM | EP, EP_DELAYED (+ earnings quality, EP_LONG_BASE) |
| SIP | stock in play | OTHER | (unclear; after reading examples) |
| PB | pullback | RS_PB | MA_PULLBACK, MA_RECLAIM, POST_BREAKOUT_PULLBACK |
| IPO | IPO | FLAG_IPO | Kedia IPO types |
| WSS, DCT, DDEP, DPB, STS, TB, DSIP | shorts | excluded | long-only tool; stored with `side = short`, used only as examples of failing structure later |

---

## 4. How it all links up

```
        ┌──────────── Deep-dive corpus (winners, labelled) ────────────┐
        │ examples.parquet: ticker · entryDate · category · move%      │
        └───────────────┬──────────────────────────────────────────────┘
                        │ RECALL (did SatMaps see it?)
                        ▼
 panel_16y ─► defs §2 (TI65, ANTS, MB4+2Lynch, rsIbd, volHighTier, wk3Tight, minor features)
        │          │                                   │
        │          ▼                                   ▼
        │   detectors ANTS, MB4 ──► signals ──► simulator (P1–P7 × E1–E3) ──► EDGE (mean R, CI)
        │                                   │                                   │
        │                                   ▼                                   ▼
        │                           gates G0–G6 (why blocked?)            keep / archive verdicts
        ▼                                   │                                   │
 ML feature store (+ §2.7) ─► M2/M3 ◄───────┘                                   │
                                                                                ▼
                 DESK (only after promotion): Focus statuses · structure pills · chart annotations · RS display
```

### 4.1 Recall study (`lab_run.py deepdive_recall`)
For each corpus example (long side, confidence ≥ 0.7, entry date ≥ 2011 so the 252-bar RS has history), on the **regenerated** 16-year signals that include ANTS and MB4:
- `seen` = any SatMaps detector fired within **[entry − 5, entry]** sessions; `seenMapped` = a detector of the **mapped** house family fired;
- `leadSessions` = entry − the first such signal;
- **`blockedBy`** = the first gate (G0–G6, master §4.6) that would have stopped it at entry, with its reason string (e.g. `G2 capacity: ADTV ₹4.1 Cr < ₹5 Cr`, `RS63 71 < 90`);
- a **universe match:** only compare within the corpus's own universe (top ~850 by turnover, > ₹10 Cr 50-day turnover), so SatMaps is not penalised for names outside it.

**Report** (`lab/reports/deepdive_recall_<date>.md`):
- recall % and `seenMapped` % per category × period × regime;
- median lead time;
- the top 10 `blockedBy` reasons per category;
- 20 example misses per category with page references (local only).

**Targets** (`Assumption:` a starting bar, not a validated one): `seenMapped` ≥ 70% for CT, CD and ANTS after ANTS/MB4 exist. The report states the before (current detectors) / after (with ANTS, MB4, rsIbd) difference plainly.

**Precision is not measured here:** the corpus is not exhaustive, so a SatMaps signal missing from it is not "wrong". Edge comes only from the simulator.

### 4.2 Edge studies (simulator, as for every family)
- **ANTS** and **MB4** (default and as-published variants): mean R [CI] per regime × period.

  **Keep rule:** validation `ciLo > 0` in ≥ 1 regime, n_episodes ≥ 250.
- **MB4 2Lynch score:** mean R by score 0–6. Promote the score into the status only if R rises with the score in both periods.
- **rsIbd** (as part of R1): admission timing + mean R vs RS63 ≥ 90.
- **volHighTier, wk3Tight and the §2.7 features:** ablation in M2/M3 (ML spec §5–§6); kept if the validation Brier score and the economic test improve.

### 4.3 Where each piece lands in the tool (after promotion; shadow before)
| Piece | Engine | Desk (only once promoted) | Lab |
|---|---|---|---|
| TI65 | feature; ANTS input | — | feature ablation |
| ANTS | detector → BO_5STAR | Focus status `Anticipation — quiet day`; structure pill `Anticipation`; chart annotation: a small ◆ under the quiet day, with the TI65 value on hover | recall + edge study |
| MB4 + 2Lynch | detector → BO_5STAR | Focus status `Momentum burst · 2Lynch 5/6`, with the 6 ticks on the card (`✓2 ✓L ✓Y ✓N ✗C ✓H`, words in Words mode); chart annotation: a burst arrow with `+4.2%` | recall + edge + score study |
| rsIbd | payload field | the single `RS` value on Desk cards (replaces RS63 there) | R1 study |
| volHighTier | payload field | chart annotation label `3Y vol high` on the bar (C7 kind `vol-high`, priority just below `breakout`) and a catalyst-line note on Focus cards | feature ablation |
| wk3Tight | payload field | structure pill `3 weeks tight` (the weekly structure lens) | weekly-structure study (master Lab row 15) |
| §2.7 features | feature store | — | ablation |
| corpus | `examples.parquet` | Review screen "Lab news" line when the recall report lands | recall study; later positives for M4 / structure labels, and a partial substitute for the C7 agreement test (master §10.2 #6) |

---

## 5. Build steps
| Step | Deliverable | Done when |
|---|---|---|
| T1 | §2 definitions in the panel builder + the nightly builder, on shared vectors + fixtures §2.8 | fixtures pass; the leakage truncation test (ML spec §4.2) passes on the new columns |
| T2 | ANTS + MB4 detectors in the 16-year signal generation and the nightly build (**shadow**: Lab list only, no Focus Zone entry) | counts per year logged; nightly shows them under `Lab ▾ → all setups` |
| T3 | corpus section map + pilot extraction (200 pages) + the 50-row hand-check | §3.3 accuracy gate passes (or the pipeline is fixed and re-piloted) |
| T4 | full extraction (overnight) → `examples.parquet` | row count per category within 1% of the stated counts |
| T5 | recall study §4.1 (before/after the new detectors) | report written |
| T6 | edge studies §4.2 (after master Wave 3's simulator exists) | reports written with keep/archive verdicts |
| T7 | ⛔ owner gate: promote ANTS / MB4 / rsIbd / volHighTier / wk3Tight to the Desk (each separately), or archive | quoted approvals in `GATE_CHANGELOG.md` |

**Order vs the master waves:** T1–T5 can run in master Wave 3 alongside the simulator build (they need the panel, not the simulator). T6 needs the simulator. Nothing here reaches the Desk before T7.

---

## Risks
- **Entry-date extraction is the hard step.** If the pilot misses the ±2-session target, the recall study is unreliable. The pilot gate exists for that; the fallback is the owner-review queue for low-confidence rows.
- **Corpus labels are one practitioner's judgment.** CT vs CD, and what counts as "anticipation", are fuzzy, so per-category recall carries that noise.
- **The 2Lynch rule translations are Claude's.** The owner should confirm the six definitions before T2 (they are shown as ticks, so a wrong translation is visible).
- **As-published thresholds were tuned on the author's universe** (top ~850, > ₹10 Cr turnover). SatMaps' ₹5 Cr line widens the universe; the study reports both.
- **Privacy:** the corpus stays local. Any request to use a cloud vision model on it must go to the owner first.
- **Scale:** ~11,000 images need an overnight local batch; running it interactively will stall.
