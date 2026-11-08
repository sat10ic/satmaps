# G48 Execution Report — Setup Lifecycle Stages + G45 Store Column-Shift Correction

Attribution-ID: attr-satmaps-g45-correction-20260919-001
Attribution-ID: attr-satmaps-g48-lifecycle-20260919-001

Date: 2026-09-19 (session work 2026-09-18/19 IST)
Executor: GLM-5.3-Flash via ZCode
Wave: G48 (deps G45, G46) + GRAPH-CORRECTION (G45 store)

## Summary

G48 (setup lifecycle stages: forming / breaking / running / played, with rebases)
is implemented end-to-end and DOM-verified on the rebuilt 2026-09-18 map. While
implementing it, a load-bearing defect was found in the G45 base store and fixed
at the root: **every v1 store pivot was computed from OPEN prices and every
base_low from HIGH prices**, because the writer's array indices were shifted one
position against its own SELECT column order.

## The G45 column-shift defect (correction record 001)

The writer's per-symbol query selects `dt, open, high, low, close, vol, turn`
(positional indices 0-6) but the arrays were labelled:

    highs = b[1]   -> actually OPEN
    lows  = b[2]   -> actually HIGH
    closes= b[3]   -> actually LOW
    vols  = b[4]   -> actually CLOSE

Second-route proof (ACE, window 2026-09-04..09-17): stored pivot 1149.70 equals
max(window OPENS) exactly; stored base_low 1131.00 equals min(window HIGHS)
exactly. Two independent fields matching shifted columns to the paisa is not
coincidence.

Additional v1 defects fixed in the same pass:

1. **Unreachable "broken" status**: the v1 window always included today's bar,
   so pivot >= today's high >= today's close and `close > pivot` could never
   fire. v1 store: 1,265 open / 2,221 failed / 0 broken. v2 emits up to two rows
   per symbol — the current consolidation (window ends at the latest session,
   status open; "failed" is structurally impossible for such a window and no
   longer occurs) plus the most recent still-running breakout (status broken,
   `breakout_session` set, breakout within 60 sessions, no later close below
   its base low). v2 store: 3,416 open / 2,511 broken.
2. **Duplicate rows**: identical (symbol, session) rows exist in the corpus
   (observed: ACE 2026-09-11 twice); `SELECT DISTINCT` added.

## Blast radius of the column shift (what was and was not invalidated)

Invalidated: the v1 store parquet (overwritten in place; no stale copies).
Invalidated downstream: the map's G46 baseHi/baseLo boxes and G47 wideBase gate
values as of the previous build — corrected by the rebuild in this session.

NOT invalidated (verified by reading their loaders):

- `tools/base_calibration_study.py` (G33 Phase-1, 21,852 bases, 88.7% +3d):
  grades bananapatterns' `bases_clean.csv` pivots via its own SQL-aliased price
  table — never reads the SatMaps base store.
- `tools/measure_catalysed_ep.py` (G44, 15,852 EPs, 91.4%): pivot/stop come from
  its own EP-day high/low definition and its own SQL-aliased price table —
  never reads the SatMaps base store.

The session handoff had conflated the G45 store with the calibration study
numbers; this report records the distinction.

## G48 implementation (execution record 002)

- `tools/write_base_store.py` v2: shared `_valid_window`, pre-breakout window
  ends, broken rows + `breakout_session`, DISTINCT dedupe, corrected indices.
  Regenerated `history/bases/2026-09-18.parquet`; ACE spot-check: broken row
  pivot 1213.20 = window max HIGH, base_low 1086.10 = window min LOW, breakout
  2026-09-18 close 1229.20 > 1213.20 — all independently re-derived from raw
  bhavcopy CSVs.
- `build_theme_matrix.py`: store load split into current bases (open/failed)
  and running breakouts (broken); per-row lifecycle derivation emits `stage`,
  `stagePrior`, `lc`, `lcPrior` (facts for live recompute: base id keyed
  `SYM|base_start`, pivot, base low, breakout date, breakout rVol, sessions
  since breakout, post-breakout [date, close, 10EMA] capped at 25 entries).
- Rebase: a name forming a new base while an older breakout still runs carries
  both, keyed by lc id (verified live: ACE = forming current base + prior base
  breaking today at 2.87x vol).
- Stage distribution on 2026-09-18 payload (2,575 non-ETF rows): 1,294 played /
  1,288 forming-with-prior + 695 forming-no-prior / 149 breaking / 147 running
  / 13 no-current-base variants / 283 no base.
- UI (`ui/js/app.js`, `ui/html/shell.html`, `ui/css/app.css`): played-out
  criterion card in Settings (ema10 default / r1 / N-sessions with N input),
  persisted at `satmaps_lc`; `lcChipsHtml` stage chips on radar cards with text
  labels (never colour-only); changing the criterion migrates names between
  stages live via re-render. Backend default stage uses ema10.

## Verification

- `node tools/verify_g48_lifecycle.cjs` (Playwright DOM, exit 0): 14 radar
  cards, 12 stage chips with sane distances ("FORMING +1.5% · 0.5 ADR to
  pivot"); switching the criterion to r1 live-flipped 12 prior-played chips to
  prior-running; settings select + N input wired; zero page errors.
- `python tools/probe_payload.py --ace`: payload-level stage/lc facts verified.
- Builder + store runs clean; payload size 6,416 KB (post arrays add ~1 MB,
  accepted).

## Limitations / not done

- r1 criterion re-classifies nothing until the nightly store itself records a
  post-breakout failure (running bases are pre-filtered to still-running);
  disclosed in the settings hint.
- Store pivots are RAW-price based; a base window spanning a corporate action
  is rejected by the depth rule, but far pivots from pre-event bases show a
  "corp-action basis?" guard text instead of a number.
- Constants (60-session breakout recency cap, 10-session EMA, N=10) are
  provisional — G53 calibration owns them.
- G49 (stage-grouped radar columns), G51/G52 (past-base overlay, chart markers)
  are separate nodes and remain TODO.
- The wideBase flag (G47) still derives from per-family ad-hoc base bounds,
  not the store box; flagged for G53 recalibration.
- Map artifact: `market_map_2026-09-18.html` (6,416 KB), session 2026-09-18,
  source `sec_bhavdata_full_18092026.csv`.
