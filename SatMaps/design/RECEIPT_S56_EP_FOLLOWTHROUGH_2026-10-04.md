# Receipt - S-56 EP follow-through: chronological response, entry vs episode (2026-10-04)

Node: S-56 (G6 - EP chronological response and entry/episode separation). owner_gate: false.
Spec ref: consolidated spec section 21; DEC-076; handoff brief "S56 - EP chronology, entry
versus episode outcome". Deps: S-54 and S-55 (both DONE). The S-56 node stays RUNNING for the
orchestrator; no spec_loop --record was run by this node.
Attribution-ID: attr-satmaps-s56-ep-followthrough-20261004-sub01

## Delivered

- `build_theme_matrix.py` - the S-56 follow-through register, attached as
  `payload.epBoard.followThrough` (a documented addition; the S-55 subtree is otherwise
  byte-identical, proven by the diff):
  - `EP_FT_RULES_VERSION` ("ep-followthrough-v1.0") + `ep_ft_rulebook()` - the frozen,
    versioned transition rules shipped in the payload (alignment, levels, reading rules and
    one observable definition per state);
  - `ep_ft_release_index()` - release alignment from the source timing label against the
    name's own dated sessions;
  - `ep_ft_walk()` - the pure chronological walk over the name's own candles (reads only up
    to the session being evaluated; future-suffix immutable);
  - `build_ep_followthrough()` - the register assembly (episodes, unmeasured records with
    exact reasons, repeated-episode link-back pass, counts) with HARD checks that refuse to
    ship on a broken partition, a non-chronological path or a missing label;
  - `epFollowThrough:` build-log print.
- `ui/js/lab.js` - `buildEpFollowThroughModel()`, `epFollowThroughMatches()` and
  `renderEpFollowThrough()` (the follow-through view beside the EP board; Lab sub-nav entry
  "EP follow-through"; state filter / search / reset; dated path detail; unmeasured list;
  explicit unavailable states). Exported on `window.SATMAPS_LAB`.
- `ui/css/lab.css` - `.lab-ep-ft*` newsprint styles (reuses the shared tokens/components).
- `tools/test_s56_ep_followthrough.py` - stdlib fixture harness. ALL PASS 105 checks (exit 0).
- `tools/test_s56_ep_followthrough.cjs` - DOM fixtures (chromium). PASS, 4 scenarios.
- `tools/fixtures/s56_ft_fixture_register.json` - labeled DOM fixture (builder output over
  the synthetic fixture register; FIXTURE ONLY, never product data).
- `tools/s56_cold_review.cjs` - cold artifact review + screenshots. PASS at 1600/1280.
- `tools/s56_payload_diff.py` - conservation diff vs the accepted S-55 payload. PASS.
- `tools/s56_protection_check.py` + `tools/s56_protection_compare.py` - protection. PASS.
- `design/RECEIPT_S56_EP_FOLLOWTHROUGH_2026-10-04.md` - this receipt.
- ONE `design/MODEL_WORK_LOG.jsonl` row (id attr-satmaps-s56-ep-followthrough-20261004-sub01).

Staging artifact (unique name, `--no-history --no-persist`):
`views/staging/s56_ep_followthrough_20261004_hermes_sub02.html`
size 41,480,025 bytes (40,507 KB) - sha256
`537c8518c3fd7df1e4c6e147bfefafd98c0faf881965d91115922adf351a8944` - BUILD_EXIT=0.

Build command (full Python 3.14, run in background, log `views/audit/s56/build_log_sub02.txt`):

```
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe build_theme_matrix.py \
  --file ../data/bhavcopy/sec_bhavdata_full_02102026.csv \
  --out views/staging/s56_ep_followthrough_20261004_hermes_sub02.html \
  --no-history --no-persist
```

Frozen input: `../data/bhavcopy/sec_bhavdata_full_02102026.csv`, session 2026-10-01, sha256
`A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336` (verified before the build).
Build attempts, honestly: attempt 1 failed pre-write on the register's own chronology check
(real data carries same-session co-occurrence - a structural transition plus the
delayed-response timing note on one session; the check was corrected to allow exactly that
pair, structural first, and a fixture now pins it); attempt 2 produced
`views/staging/s56_ep_followthrough_20261004_hermes_sub01.html` (superseded: unmeasured
records did not yet carry their explicit entry/episode labels; kept for provenance, never
cited as the candidate); attempt 3 is the candidate above. The protection `freeze` snapshot
was re-captured after the fix, before the accepted build.

## The frozen rulebook (ep-followthrough-v1.0)

Defined BEFORE outcomes are read; every predicate is observable in the build's own dated
candles; NO new numeric detector threshold; every undefined or discretionary transition stays
Not evaluated.

Alignment (release session = the first session the news could move):
- Pre/During: the first own session on or after the filing day (a During release-day bar
  mixes pre- and post-release action; same-day order cannot be established).
- After: the first own session STRICTLY after the filing day when the name traded that day
  (an after-close release cannot move a session whose close already printed); otherwise the
  first own session on or after it.
- Holiday: the first own session on or after the filing day (source label).
- Timing missing (delayed-EP records): the first own session on or after the filed session;
  same-day order stays Not evaluated.
- Non-earnings surge: the measured surge session is the observation (no release time exists).

Levels (measured from the build's own candles at the release session; reused conventions):
- edLow = the release candle's low; edHigh = its high; holdLine = edLow + 0.70 x
  (edHigh - edLow) - the SAME 70% line formula the delayed-EP join uses.
- Reading: a close at or above holdLine holds (the delayed-EP join reading); a close strictly
  below edLow breaks the earnings-day low (the K1.1 edLowHeld recompute); equality is never a
  crossing and never a new high (the delayed-state helper discipline); strictly later
  sessions only (daily bars cannot order same-day intrabar events).

States (each transition kind is observed at most once per episode in v1.0):
- candidate - the alignment cannot measure a release session (exact reason on the record).
- first_response - the release session is measured, with its candle facts.
- delayed_response - day zero did not close above the previous close and a later session is
  the first to close above its previous close while the episode low still holds (a timing
  observation, not a score; a breakdown day is not a delayed response).
- follow_through - a later session closes at or above the 70% line and prints a high strictly
  above every earlier episode high.
- pullback - a later session closes below the 70% line while the earnings-day low still holds.
- constructive_reset - after an observed pullback, a later session closes back at or above
  the 70% line while the earnings-day low never broke.
- severe_failure - a later session closes strictly below the earnings-day low (the existing
  earnings-day-low rule; an entry stop-out alone is NOT this state).
- repeated_episode (overlay) - the same stock carries an earlier episode; the later episode
  links back, separate event IDs are kept, and the earlier record is NEVER rewritten.
- Current state = the highest-precedence observation to date
  (severe_failure > constructive_reset > pullback > follow_through > delayed_response >
  first_response).

entry_outcome vs episode_outcome: every record carries BOTH labels explicitly.
`entryOutcome.label` is `not_evaluated` everywhere - this build records no fills, orders,
stops or intraday candles, so an entry outcome cannot be assigned and a hypothetical stop-out
would not be an episode failure. `episodeOutcome.label` is the measured state. The label
spaces are disjoint (asserted in the payload checks, the fixtures and the cold review).

## Real-register census (session 2026-10-01)

```
epFollowThrough: 1972 episode(s) walked / 1 unmeasured (candidate); states first-response 11
/ delayed 0 / follow-through 115 / pullback 16 / reset 255 / failure 1575; repeated 27;
transitions 6835; entry outcomes not evaluated 1973
```

- 1973 records = 1972 episodes + 1 unmeasured (EP:MIRCELECTR:2026-08-08, the same record the
  S-55 board keeps as its candidate) - the records reconcile with the board's 1973 events.
- Transitions by kind: first_response 1972, pullback 1279, delayed_response 649,
  severe_failure 1575, follow_through 758, constructive_reset 602 (sum 6835).
- Response timing: immediate 781, delayed 649, not_yet 486, not_evaluated 56 (release session
  is the first loaded session, so no previous close exists).
- Alignments: after-close-next-session 887, pre-or-during 673, holiday-next-session 102,
  after-close-filing-day-not-traded 293, measured-surge-session 11, timing-unknown 6.
- The `delayed_response` STATE count is 0 because the state ladder supersedes it wherever it
  fired (649 transitions recorded; e.g. EP:VIKASECO:2026-07-01 carries pullback +
  delayed_response on the same session, structural first). Honest example paths:
  - EP:DMART:2026-07-11 (6 transitions): first_response 07-13, pullback 07-14,
    delayed_response 07-15, constructive_reset 07-22, follow_through 07-23,
    severe_failure 07-28 (close 3846.6 below edLow 3908) - every kind retained in order.
  - EP:NEUEON:2026-08-01: 3 untraded sessions exposed inside the window, never bridged.
  - EPX:GKSL:2026-10-01 links back to EP:GKSL:2026-08-14 (repeated episode).
- 22 episodes carry untraded sessions; 0 carry skipped candles; 17 carry unknown timing.

## What the fixtures prove (the done condition)

- Chronological: path sessions strictly non-decreasing, one observation per kind,
  structural-before-delayed inside a co-occurring session, sessionsSinceRelease
  non-decreasing, state = the precedence ladder over the fired set.
- Equality: close exactly at the 70% line holds (not a pullback); close exactly at edLow
  still holds (not severe failure); a high exactly at the prior episode high is not a new
  high; a close exactly at the previous close is not an up close.
- Gap: a session the name did not trade is exposed (count + dates) and never bridged; no
  transition fires on an untraded or skipped session.
- Missing release / history: timing-unknown alignment with the same-day note;
  after-close-on-the-last-session stays candidate with the exact reason; no series stays
  unmeasured; non-earnings surge alignment; unrecognized timing treated as unknown.
- History: failure + reset retained in order; unmeasured records kept with reasons; the
  board's exclusions remain on the board; every record carries both labels.
- Future-suffix immutability: walk(upto=T) equals the full walk's prefix at T (byte-level),
  the state at T equals an independent precedence over the T-prefix, and appending future
  candles (including a crash) never rewrites the earlier decision; at register level the
  short-horizon walk is a prefix of the extended walk.
- Count partition: episodes + unmeasured = records; states sum to records; entry partition
  sums to records; repeated + first episodes sum to records; response-timing sums to
  episodes; kind counts sum to path entries; all recomputed independently in the cold review.
- Distinct entry/episode labels: entry label space {not_evaluated} vs episode label space
  {candidate, first_response, delayed_response, follow_through, pullback, constructive_reset,
  severe_failure} - disjoint, one of each per record, asserted at build time, in fixtures and
  in the cold review.
- Cold follow-through view: the cold review loads the ACTUAL artifact, independently recounts
  the register over the embedded payload, drives the state filter/search/reset, selects the
  longest real path and a repeated episode, checks the dated steps and the entry/episode
  separation, checks no current-time stamp and takes screenshots at 1600/1280.

## Test commands and results

```
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s56_ep_followthrough.py
  -> RESULT: ALL PASS (105 checks), exit 0   [views/audit/s56/test_py_stdout.txt]
C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe tools/test_s56_ep_followthrough.cjs
  -> PASS: populated register, absent follow-through block, absent board, 1280 width, exit 0
     [views/audit/s56/dom_stdout.txt]
node --check ui/js/lab.js -> SYNTAX_OK; all s56 .cjs tools node --check clean
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s56_payload_diff.py \
  views/audit/s55/candidate_payload.json views/audit/s56/candidate_payload.json \
  views/audit/s56/payload_diff_report.json
  -> PASS: only epBoard.followThrough added; epBoard (S-55) still reconciles; rank/plan fields
     equal per symbol; no top-level key changes; allowed other diffs = candleBuffer (gzip
     container mtime only) + ipoIdentity.ingestedAt
node tools/s56_cold_review.cjs views/staging/s56_ep_followthrough_20261004_hermes_sub02.html
  -> PASS at 1600x1000 and 1280x800: independent recount (1973 records == board events,
     1972 episodes, states 11/0/115/16/255/1575, repeated 27, paths chronological, label
     spaces disjoint), state filter/search/reset, longest-path + repeated selection, no
     current-time stamp, no browser errors [views/audit/s56/cold_review_report.json]
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s56_protection_check.py before|freeze|after
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s56_protection_compare.py
  -> PASS: 38 protected files byte-identical (incl. the accepted S-55 artifact + payload, the
     frozen inputs, the preview and the S-55 tooling); the three S-56 sources changed only in
     the edit window and are frozen across the build window; only MODEL_WORK_LOG.jsonl
     changed in the build window; history store equal; the ONE external change is the
     orchestrator's own spec_loop bookkeeping in design/build_graph_spec_v1.json (heartbeat/
     last_pick/attempts; stable across the build window) [views/audit/s56/protection_compare.json]
```

Screenshots (own shots; the orchestrator re-shoots and compares against
`design/previews/newsprint_ep_lab.html`, whose "03 Follow-through" tab is the composition
reference - "Keep the entry and the event separate", the "Example paths" table with an Entry
result column reading Not evaluated and an Event state column, and the caption "No fills or
returns calculated"):

- views/audit/s56/s56-ep-ft-viewport-1600.png, s56-ep-ft-viewport-1280.png
- views/audit/s56/s56-ep-ft-rules-1600.png (frozen rulebook expanded)
- views/audit/s56/s56-ep-ft-table-1600.png (episode table with entry/episode columns)
- views/audit/s56/s56-ep-ft-path-1600.png (selected dated path; entry outcome Not evaluated)
- views/audit/s56/s56-ep-ft-unmeasured-1600.png

## Conservation

- vs the accepted S-55 payload: the ONLY addition is `epBoard.followThrough`; every other
  path is byte-equal except the known volatiles (candleBuffer gzip container mtime,
  ipoIdentity.ingestedAt); rank/plan fields equal per symbol; no top-level key added or
  removed. The S-55 board itself (events, counts, exclusions, source block) is unchanged.
- Canonical/protected artifacts and the history store are byte-identical across the whole
  window (see protection compare); the S-55 staging artifact and payload were never touched.

## Limitations (honest)

- Episodes are walked to the last loaded session: a to-date census, not a fixed-horizon
  outcome. Older episodes carry longer windows (e.g. 55 sessions for EP:DMART), which is why
  1575 of 1972 episodes currently show severe_failure. No horizon, cost or fill model is
  applied - none is admitted.
- Entry outcomes are Not evaluated everywhere: no fills, orders, stops, sizing or intraday
  candles are admitted at this node; a stop-out alone is never treated as episode failure.
- delayed_response as a CURRENT state is 0 on this data because the state ladder always
  supersedes it (649 transitions recorded); the state, not the transition, is what the
  partition counts.
- Same-day intrabar order cannot be established from daily bars and stays Not evaluated;
  a During filing's release-day bar mixes pre- and post-release action.
- 17 records carry unknown timing (11 non-earnings surges + 6 delayed-EP records); 56
  episodes have no previous close at their release session (release is the first loaded
  session); 22 episodes contain sessions the name did not trade (exposed, never bridged).
- 1 record stays unmeasured (MIRCELECTR, filed on a holiday, no admitted session after) -
  kept as candidate with its reason, never inferred.
- Rights are UNVERIFIED (S-54): the source is a public web-response capture of a third-party
  product; internal reference use only. No provider call, order, alert or Telegram dispatch.
- The state names are aligned with the owner-supplied EP knowledge base terminology
  (state_machine / post_day_zero_state_model) as CONCEPTS only; no numeric heuristic from
  that prose (day windows, percentages) was imported as a threshold - the predicates use
  only the existing in-code conventions.
- `design/build_graph_spec_v1.json` changed during the edit window: that is the
  orchestrator's own spec_loop heartbeat/status bookkeeping (last_pick S-56, attempts 2),
  not this node's write; it is stable across the build window and is classified as an
  external loop write in the protection report.
- This is a staging candidate under sole-writer rules: `--no-history --no-persist`, unique
  name, canonical artifacts untouched, no spec_loop record run, no release promotion.
  Preview evidence is not product DONE; the orchestrator audits and records.

## Evidence paths

- design/RECEIPT_S56_EP_FOLLOWTHROUGH_2026-10-04.md (this file)
- views/staging/s56_ep_followthrough_20261004_hermes_sub02.html (candidate)
- views/staging/s56_ep_followthrough_20261004_hermes_sub01.html (superseded attempt, provenance)
- views/audit/s56/ (build logs sub01/sub02, payload, diff report, cold review report +
  stdout, screenshots, protection snapshots + compare, test stdout, DOM stdout)
- tools/test_s56_ep_followthrough.py / .cjs; tools/fixtures/s56_ft_fixture_register.json;
  tools/s56_cold_review.cjs; tools/s56_payload_diff.py; tools/s56_protection_check.py;
  tools/s56_protection_compare.py
- build_theme_matrix.py (ep_ft_* / build_ep_followthrough); ui/js/lab.js
  (buildEpFollowThroughModel / epFollowThroughMatches / renderEpFollowThrough);
  ui/css/lab.css (.lab-ep-ft*)

## Guardrails honored

- Single writer; canonical artifacts untouched; no spec_loop --record; no files outside the
  repository; ASCII-safe receipt; no secrets; no fabricated events, timestamps, fills or
  live data; rules frozen and versioned before outcomes; unsupported transitions stay Not
  evaluated; rights and census limits stated wherever the data is shown.
