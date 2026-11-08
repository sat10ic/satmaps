# PROTOCOL — V30 Extension-Lens Bucket Study (predeclared criteria)
**Date:** 2026-09-21 · **attr:** attr-satmaps-v30-bucket-20260921-205
**Study:** `tools/extension_bucket_study.py` → `design/data/v30_bucket_study.json`
**Ledger reference for:** EXP-EXTENSION-LENS-V1 (registered with the V30 promotion bar)

This is the **predeclared criteria reference** for the bucket study the V30 promotion bar
requires. Criteria fixed before the run:

## Bar clause (1) being earned
> "a ledgered bucket study over the frozen event store (data/market/research/events) showing
> monotone degradation from LOW to ELEVATED to HIGH" — `design/data/v30_extension.json`

## Declared population
- Frozen event store `data/market/research/events`, events with `date` in 2024-01-01 … 2026-08-25
  (the end bound is fixed so a +10-session outcome exists inside the frozen bhavcopy).
- Every symbol the store carries; a symbol without bhavcopy history is dropped with a count,
  never filled.

## Declared axes (identical logic/params to `tools/v30_extension_eval.py`)
- `adrs_from_ema21 = (close/EMA21 − 1)×100 / adr_pct`, EMA21 **pane-seeded** over the trailing
  33-session window (the shipped lens's reconstruction, ported exactly);
- `run_adrs_10 = (close/close[-11] − 1)×100 / adr_pct`;
- `up_close_streak` = consecutive closes above the previous close;
- `avwap_extension_adr = (close/AVWAP − 1)×100 / adr_pct`, AVWAP = HLC3×volume VWAP from the
  latest **EP reacting session** (from `design/data/ep_earnings.jsonl`; After → first session
  after filing_day, Before → filing_day) at or before the event; **no anchor → the axis is null
  with a reason** (never imputed). This historical anchor rule is narrower than the shipped
  four-way precedence (EP → IPO → 40D low) and is declared as such: the study tests the
  EP-anchored axis only.
- `adr_pct` at the event date is the **store's own snapshot value** (exact as-of).

## Declared state rule (verbatim from the eval)
HIGH when ANY axis ≥ its HIGH parameter; else ELEVATED when any axis ≥ its ELEVATED parameter;
else LOW. All-null row → state withheld (null), never LOW by fiat. Params: avwap/ema21 1.5/2.5
ADR · run10 2.0/3.0 ADR · streak 5/7.

## Declared outcomes and decision rule
- Forward close-to-close returns at **+5 and +10 sessions** (bhavcopy).
- Sample floor **n ≥ 30** per bucket.
- **Bar clause (1) is satisfied** iff, on the primary horizon (+5d), win rate degrades
  monotonically `LOW ≥ ELEVATED ≥ HIGH` **and** mean return degrades the same way, with n ≥ 30
  in every bucket; the +10d horizons are secondary evidence. The study records the direction it
  actually measures — if the ordering is reversed or non-monotone, that is the finding.
- Ranking integration is **not** part of this study (bar clause (3) = the owner gate remains).

## Recorded outcome (reference — not part of the criteria)
See `design/data/v30_bucket_study.json` after the run; the ledger's decision note quotes it.
