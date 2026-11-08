# RECEIPT - build-graph node S-20 (G2 E5/E6: corporate actions + circuit/BZ rules)

Attribution-ID: attr-satmaps-s20-ca-circuits-20261004-sub01
Date: 2026-10-04
Lane: engine only. No product build, no promotion, no spec_loop --record.
Status: both steps executed with result files; contradictions recorded, not smoothed.

## Deliverables and evidence (absolute paths)

- E5 engine:        C:/Users/satta/Downloads/koreanguy/SatMaps/tools/s20_corporate_actions.py
- E5 console:       C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S20_ca_console.txt
- E5 prior console: C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S20_ca_console_prior_spanunits_20261004.txt
                    (first run mixed calendar days with session counts in the spanning crosscheck)
- E5 outputs:       C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/S20_CORP_ACTION_QUARANTINE_2026-10-04.json
                    C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/S20_CA_FETCH_NSE_2026-10-04.json (raw fetch)
                    C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/S20_CA_FETCH_LOG_2026-10-04.jsonl
- E5 fetch probe:   C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S20_ca_range24.txt (range-param probe)
- E6 engine:        C:/Users/satta/Downloads/koreanguy/SatMaps/tools/s20_circuit_rules.py
- E6 console:       C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S20_circuit_console.txt
- E6 prior consoles:
                    C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S20_circuit_console_prior_symmap_20261004.txt
                    C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S20_circuit_console_prior_unsorted_20261004.txt
                    C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S20_circuit_console_prior_planstop_20261004.txt
- E6 output:        C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/S20_CIRCUIT_BZ_2026-10-04.json
- Check harness:    C:/Users/satta/Downloads/koreanguy/SatMaps/tools/test_s20_corporate_actions_circuits.py
- Harness evidence: C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S20_harness_final.txt  (ALL PASS 41/41, exit 0)
- Tamper controls:  tmp/S20_tamper_quarantine_events.json  -> tmp/S20_tamper_quarantine_result.txt (exit 1)
                    tmp/S20_tamper_circuit_locked.json    -> tmp/S20_tamper_locked_result.txt    (exit 1)
                    tmp/S20_tamper_circuit_bz.json        -> tmp/S20_tamper_bz_result.txt        (exit 1)

## Method (parameters read from spec/audit/decisions; nothing invented here)

E5 - S-02 D2 branch (DEC-003, design/AUTONOMOUS_DECISIONS_2026-09-29.md):
  "Attempt the NSE corporate-actions master fetch following the existing
   tools/fetch_bhavcopy.py pattern; spot-verify coverage ... If the fetched master
   passes spot verification ... apply adjustment in E5. If it fails or is
   unfetchable -> apply the spec's documented quarantine branch: per-action
   exclusion log, affected episodes excluded from edge cells, never silent
   unadjusted prices."
  Fetch: one endpoint (https://www.nseindia.com/api/corporates-corporateActions?index=equities),
  browser UA, 2 retries, idempotent raw save, sha256 log (node-local log; the shared
  design/data/fetch_log.jsonl is bhavcopy-shaped and was left untouched - choice stated
  in the output).
  Spot verification: (a) the six named audit ex-dates (audit sec.3), (b) fetch exDate
  window vs the panel session range, (c) overlap with detected suspect events,
  (d) coverage plausibility (symbol/entry counts).
  Quarantine (executed): proxy scan open/prev_close - 1 <= -0.30 (o>0, prev_close>0);
  per-action log with the +/-60-session exclusion window in the symbol's own session
  sequence (audit sec.9 fix list #5); counts of excluded signals, trade rows, filled
  trades, and net-KEEP-cell validation overlap (S-18 sidecar, read-only).

E6 - audit sec.9 fix list #6 (verbatim rule): "when the exit bar has h==l and is at
  or below the stop, roll the exit to the next tradable open. Exclude the BZ series."
  Exit bar derivation (E2 only, like the audit's figure): exit bar = signal session +
  hold_days in the symbol's own session sequence (trade_sim.py:657
  hold_days = final_idx - entry_idx; entry_idx = -1 for E2). The located bar is
  verified against the recorded exit before the rule is applied (see Verification).
  Rule application: for a STOP exit the locked bar's price is at or below the EXECUTED
  stop by construction (gap-through: l == o == exit; stop-traded-into: l <= live stop
  == exit), so the rule applies to every locked stop-exit bar; the narrower plan-stop
  subset is a diagnostic only (moved stops: BE for P2-P5, higher-lows trail for P6).
  Roll: skip subsequent bars that are themselves locked at/below the executed stop;
  fill at the first subsequent bar's open; 70-session bound; else censored (no fill).
  BZ: every filled trade's series joined from the panel by (sym, session); BZ excluded,
  BE kept (audit sec.5).

## E5 - result: quarantine branch (fetch FAILED spot verification)

Fetch attempt (recorded in the output + log + raw file):
  HTTP 200, 7 entries, exDates 05-Oct-2026 .. 09-Oct-2026, symbols 7, series {EQ}.
  Range parameters are ignored: a from/to 2024 request returned the identical
  2,085-byte response (tmp/S20_ca_range24.txt); an archives-page probe returned 404
  (recorded in the first console).
Spot verification FAIL, 4 reasons (verbatim in the output):
  known audit ex-dates explained by fetch: 0/6; fetch window 05-Oct-2026..09-Oct-2026
  does not intersect the panel range 2010-06-10..2026-09-21; zero overlap with panel
  suspect events; coverage implausible for a 16-year history (7 symbols, 7 entries).
Branch taken: quarantine. adjustment_applied = false. quarantine_applied = true.

Quarantine numbers (this build):
  suspect events: 2,523 (<= -45%: 1,594), across 1,148 symbols; per-action log rows 2,523.
  Named audit episodes detected in the scan: 6/6 (INFY 2018-09-04 -49.66%, RELIANCE
  2017-09-07, TCS 2018-05-31, HDFCBANK 2019-09-19, RELIANCE 2024-10-28,
  WIPRO 2024-12-03 -49.47%).
  Exclusions if applied: signals 46,625; trade rows 250,530 (filled 68,537);
  net-KEEP-cell + validation (>= 2020-01-01) overlap 2,345 (window-based);
  E2 spanning the event session-index-exactly 254 (net-KEEP + val 38);
  E2 filled within the +/-60-session window 7,742.
  Audit crosschecks: rows 2,523 vs 2,343; <=-45% 1,594 vs 1,517; trades "spanning"
  6,760-20,505 vs measured span 254 / window 7,742 / all-styles window 68,537;
  net-KEEP 1,128 vs measured 2,345 window / 38 span. Status in the output:
  candidate correspondence for 6,760 (Likely, not asserted equal), everything else OPEN.
  Never-silent statement: every detected suspect action carries an exclusion record;
  no unadjusted row is left silently in the research set.

## E6 - result: locked-circuit rule + BZ exclusion (implemented and tested)

Population: E2 filled STOP exits 110,660 (audit 111,074; build delta).
Exit-bar verification: 110,660 checked, 0 skips, 0 mismatches (gap-through: exit ==
bar open; stop-traded-into: bar.low <= exit <= bar.high - the exit is the LIVE stop
under moved-stop policies).
Locked (h==l) exit bars: 9,075 = 8.20% (audit 9,181 = 8.27%). Plan-stop subset 5,541;
locked above the plan stop 3,534 (moved-stop policies; rule still applies, see Method).
Roll outcome: rolled 9,014, censored 61 (no tradable bar within 70 sessions).
  mean recorded net R (fake fill booked) -0.0047 -> mean rolled net R -1.2118,
  delta -1.2071R. Sessions delayed min 1 / median 1 / max 32.
  Reading: locked-bar stop exits that the sim books near-flat actually cost about
  -1.2R more when the exit rolls to the next tradable open.
BZ exclusion (filled trades by series, join complete, 0 misses):
  EQ 5,575,101 / BE 417,298 / BZ 38,311 (audit: 5.58M / 419,664 / 38,367).
  BZ excluded by the rule: 38,311 filled trades; BE (T2T) kept, per audit sec.5.
  Counts only - canonical artifacts are not rewritten here.

## Contradictions vs the audit (RECORDED, NOT SMOOTHED)

- Suspect-row counts: measured 2,523 / 1,594 vs audit 2,343 / 1,517. The audit's exact
  proxy row set is unstated (prev_close column vs prior row close; series filters;
  build date). OPEN, not force-matched.
- "Filled trades spanning one: 6,760 (E2 exact) to 20,505": measured session-index
  span 254; E2 filled in the +/-60-session window 7,742 (within ~15% of 6,760 - a
  candidate correspondence, recorded as Likely and NOT asserted equal; the audit's
  span/buffer definition is unstated); all-styles window 68,537 vs 20,505 remains OPEN.
- Net-KEEP validation overlap: measured 2,345 (window) / 38 (span) vs audit 1,128. OPEN.
- Master spec sec.11.3 claims "the existing conservative gap and circuit fills", while
  audit F8 finds no circuit logic in tools/trade_sim.py. Recorded; this node does NOT
  modify trade_sim.py (canonical, engine-lane read-only); the rule lives in the new
  tools/s20_circuit_rules.py.
- Audit sec.3 text: the proxy "misses small ratios such as 2:3 bonuses, which open at
  about -40%" is self-contradictory (a -40% open is inside the <= -30% proxy).
  Recorded as-is.
- Audit sec.2 note on E2 fills: E2 fills are rare (308,560 filled E2 rows = 7.0% of
  E2 rows; ~10 filling signals per symbol over 16 years). Large-cap suspect days can
  legitimately have zero E2 trades (verified for WIPRO/INFY/RELIANCE by direct query).

## Disclosed fixes (prior art touched, reasons; prior consoles kept)

E5 engine (tools/s20_corporate_actions.py):
  1. The spanning crosscheck mixed calendar days with session counts (hold_days is in
     SESSIONS). Fixed to session-index arithmetic; corrected value recorded; prior
     console kept.
E6 engine (tools/s20_circuit_rules.py):
  2. First run conflated the trades and panel symbol-code mappings (independent dicts)
     in the series join and the exit-bar lookup: nonsense output (BE 90,195 / BZ 14;
     82% exit mismatches). Fixed by name-keyed mapping.
  3. The trades arrays were not lexsorted before searchsorted joins (false 388,290
     pos-misses; garbage series counts). Fixed with a lexsort.
  4. The "at or below the stop" test used the PLAN stop, undercounting rule application
     for moved-stop policies (5,541 vs 9,075). Fixed: the rule applies to every locked
     stop-exit bar, using the executed stop (the recorded exit); the plan-stop subset
     is reported as a diagnostic. After fixes: 0 exit-bar mismatches and a complete
     series join.

## Verification

- tools/test_s20_corporate_actions_circuits.py -> ALL PASS 41/41, exit 0
  (tmp/S20_harness_final.txt). Stdlib only. Layers: (1) unit tests of the pure rule
  functions (locked at stop -> next open; locked above stop -> no roll; non-locked ->
  no roll; consecutive locks skipped; horizon censoring; None-open skip; BZ case
  rules); (2) independent re-derivation of both outputs from their own numbers
  (counts, partitions, per-action log length, 6/6 known episodes, window presence,
  sums, no-promotion/no-silent statements). Bootstrap draws / parquet scans are NOT
  re-drawn here (stdlib only; the engines are the place for that) - stated, not hidden.
- Negative controls (prove the gate can fail): events_total 2523 -> 2522 exit 1;
  n_locked 9075 -> 9074 exit 1; BZ 38311 -> 38000 exit 1.
- Exit-bar derivation is independently validated: 110,660/110,660 recorded exits
  match the located bar under the moving-stop containment invariant (0 mismatches).
- No promotion: config/gates.json untouched; canonical EDGE_TABLE_V2_CELLS.json,
  NET_R sidecars/diffs, ui/, staging untouched (read-only). Both outputs carry
  no_promotion statements; this receipt is the only new design/ artifact besides
  the two data outputs and the fetch log.
- Engines rerun exit 0; only the "generated" stamps differ between runs.

## Limitations and open items

- The fetched NSE master is a live current-window snapshot; historical back-fetch was
  not attempted beyond the bounded attempts logged. The adjustment branch was NOT
  taken; a real historical CA source remains an open item (D2/DEC-003 revisited if a
  source surfaces).
- The <= -30% proxy can include genuine crashes/relistings and can miss small ratios;
  quarantine windows are session-count windows in the symbol's own session sequence.
- E1/E3 exit bars are not derivable from the trade record (barwalk receipt, verbatim);
  the E6 impact sample is E2-only, exactly like the audit's figure.
- The roll fills at the next tradable open regardless of its level; censored trades
  (61) carry no R, counted not force-filled.
- Suspect-row and spanning reconciliations remain OPEN (see Contradictions).
- S-19's E4 note stands: corporate actions (F7), locked circuits (F8) and BZ (F11)
  would move both E2 arms; this node quantifies the exclusions/rolls but does not
  re-score the edge cells (no promotion, canonical artifacts untouched).
