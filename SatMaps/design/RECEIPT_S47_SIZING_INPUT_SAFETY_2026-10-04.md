# RECEIPT — S-47 G1 · sizing input truth and named refusal safety (2026-10-04)

Attribution-ID: attr-satmaps-s47-sizing-input-safety-20261004-hermes-sub01

Status: delivered source checkpoint + regression-first tests + STAGING build + cold desktop
review; awaiting orchestrator/root acceptance. This does NOT mark S-47 DONE, does not
promote anything, does not touch the graph, and does not run `spec_loop --record` — all
orchestrator-owned. Owner gate (zero semantics + judgment calls) is reported in §9.

Lane: subagent build lane (single build lane; dispatched by the orchestrator, takeover note
2026-10-04 21:10 in the graph node). Scope authority: DEC-069 (safety admission repair ONLY —
no new trading default, no valid-input algorithm change), root audit A11, node S-47
acceptance/done_condition.

## 1. What was already in the working tree when this lane started (verified, not assumed)

- The prior S-47 attempt (2026-10-02, `design/RECEIPT_S47_INPUT_TRUTH_20261002.md`,
  `tools/test_s47_sizing_input_truth.cjs`) had already landed: `SIZING_INPUT_RULES` /
  `parseSizingInput` / `readSizingInput` / `commitSizingInput` / `updateSizingInputStatus`
  in `ui/js/app.js`, the `sizingError` refusal in `computeLevels`, the
  `#sizing-input-status` node, and the refusal wording in the sizing readouts.
- The 2026-10-04 orchestrator copy-remediation edits (shell.html, app.js, levels.js, copy.js,
  screener.js, breadth_command.js, live_facet.js; see `design/FIXPASS_VISUAL_COPY_2026-10-04.md`,
  `design/AUDIT_OWNER_TEXT_PASS_2026-10-04.md`) are present and were treated as
  pre-existing external edits: NOT reverted, NOT clobbered, re-read fresh before editing,
  and their files re-hashed after (byte-identical where not mine — §7).
- Two test expectations had gone stale against the 2026-10-04 blessed copy (below); both
  were updated to the new wording while keeping their semantic assertions.

## 2. Regression-first reproduction (fails on pre-fix sources, passes on current)

`tools/s47_a11_reproduction.cjs` (new) runs the SAME scenarios against the pre-fix sources
and the current sources; console: `views/audit/s47/s47_a11_reproduction_console.txt`.

1. **A11 entered-zero (root audit attr-satmaps-root-sizing-input-audit-20261002-001)**
   - BEFORE — real handlers from `ui/js/app.js.bak_s14e_20260929_155518`
     (`STATE.capital = Number(e.target.value) || 150000;` etc.): entered `0` →
     `capital=150000 riskPct=2 maxExpPct=25` — **DEFECT REPRODUCED**.
   - AFTER — current `ui/js/app.js` handlers: entered `0` →
     `capital=null riskPct=null maxExpPct=null` + visible
     `Position sizing withheld: Capital must be greater than 0 — position size withheld.
     Risk % must be between 0.1 and 10 — position size withheld. Max exposure % must be
     between 5 and 100 — position size withheld.` — **REFUSED**.
2. **Shared-caller defect found during this lane's trace (chart-workspace calculator)**
   `cwPlanLevels()` passes its parsed value (null when the entered value is invalid) into
   `computeLevels`; the old `pick()` then fell back to `STATE`. Reproduced with the pre-edit
   `views/audit/owner_visual_20261004/before/levels.js`: entered capital `0` in the
   workspace's own field → `shares=375 refused=false` (silently sized off STATE capital
   150000 — **DEFECT REPRODUCED**). With the repaired `ui/js/levels.js`:
   `shares=0 refused=true reason="Capital is missing or not greater than 0 — position size
   withheld."` — **REFUSED**.

## 3. Repairs (safety-only; three files + two stale test expectations)

1. `ui/js/levels.js` — `computeLevels().pick()`: an EXPLICIT caller key is now
   authoritative — `Object.prototype.hasOwnProperty.call(o, key)` decides; an explicitly
   passed invalid value (`num()` → null) REFUSES via `sizingError` instead of falling back
   to the row, then `STATE`. Only a caller with NO opinion (key absent) reads the row/STATE.
   This closes every "parsed to null → silently re-substituted" caller path (workspace
   calculator; anything else that passes settings explicitly). Absent-key callers
   (radar tabs, chart_tv's `fn(row)`, any `computeLevels(row)` without opts) behave exactly
   as before.
2. `ui/js/card.js` — `portfolioHeat()` bare-row branch: the `? s.riskPct : 2` /
   `? s.maxExpPct : 25` substitutions are replaced by pass-through-or-null, so the plan
   engine refuses a missing/invalid setting by name instead of restoring the 2%/25%
   defaults. Valid settings: unchanged numbers. The `{row, lv}` branch is untouched.
3. `ui/js/app.js` — `updateS4Heat()` (S4 retained calculator lane): the heat line divided
   by `STATE.capital` and printed `NaN%` when a settings input was invalid; it now
   withholds with the same named reason the plan buckets use
   ("Combined risk withheld — a Settings input is invalid."). Valid path unchanged.
4. Stale expectations updated to the orchestrator-blessed 2026-10-04 copy (semantics kept):
   - `tools/test_levels.cjs` E3 label: now asserts `Retest buy price` + `E3` +
     `limit buy at the retest price` (A04 FIXPASS wording).
   - `tools/test_s47_sizing_input_truth.cjs` bucket line: now asserts
     `with a stop wider than the allowed limit` (F5 owner-text-pass wording) while keeping
     the settings-vs-width distinction assertions.

Patch-tool note: the touched regions in `card.js` / `app.js` / `test_levels.cjs` had mixed
line endings; the patch tool re-emitted those regions with CRLF (content-equivalent — same
effect the orchestrator recorded for the A04 edit in `levels.js`). Measured size deltas
match the edits (app +792 B, card +342 B, levels +569 B); `node --check` passes on all
three; suites green.

## 4. Tests (exact commands + results; consoles in `views/audit/s47/`)

- `node tools/test_s47_sizing_input_truth.cjs` → **17 passed, 0 failed**, exit 0
  (`s47_source_test_console_20261004.txt`). Covers: startup/absent storage (explicit
  initial configuration kept), invalid persisted values, the actual Settings change
  handlers and the Display & Risk save handler (zero/blank/negative/nonfinite/
  out-of-domain), the shared `computeLevels` on EVERY invalid class × all three inputs
  (missing/blank/zero/negative/nonfinite/out-of-domain incl. `0.09`/`10.01`/`4.99`/`101`),
  the explicit-vs-absent caller-key contract, the chart-workspace calculator path
  (`cwPlanLevels` with 0/blank/negative/out-of-domain + valid parity vs direct
  `computeLevels`), the portfolio-heat bare-row path, the S4 heat line, the named refusal
  bucket (`refuse-sizing-input`, "withheld because a Settings input is invalid"), valid
  settings parity (375 shares / ₹1,875 risk on the worked example), the labels/status node,
  and a source sweep asserting no `Number(...) || 150000`-class substitution remains.
- `node tools/test_levels.cjs` → **97 passed, 0 failed**, exit 0
  (`s47_levels_test_console_20261004.txt`). The guide fixtures (REFEX 126 shares /
  CENTUM / WIDE / refuse / IPO / E1-E2-E3 / P3-61/P3-84/P3-85 / F1) are the valid-input
  parity net; root's 2026-10-02 baseline was 96/0 and the one stale E3 string (A04 copy
  fix) is the only expectation updated.
- `node tools/s47_a11_reproduction.cjs` → 2/2 scenarios as expected, exit 0
  (`s47_a11_reproduction_console.txt`).
- Collateral regressions (consoles copied into `views/audit/s47/`):
  `tools/test_cr_spark_edge_label.cjs` → 4 checks pass; `tools/test_s46_copy_checkpoint.cjs`
  → 20/20 PASS; `tools/test_s51_entry_timeframes.cjs` → all cases pass (43 unit refs);
  `tools/test_s52_ipo_management.cjs` → 51/51 PASS. All exit 0.

## 5. Valid-input numerical parity (unchanged)

- The 1.5 multiplier (`MIN_RR` in `build_theme_matrix.py` — file untouched, sha
  `e4a3b71e…`) and the signed denominator (`distBase = Math.min(px, pivot)` in
  `levels.js`) are untouched; no entry/stop/ranking/profile value was changed.
- Worked example, recomputed: capital ₹150,000 × 2% = ₹3,000 risk budget (independent
  route 150000/50 = 3000). Entry ₹100 / stop ₹95 → risk/share ₹5 → risk allows 600
  shares; 25% exposure cap = ₹37,500 → 375 shares → shares **375**, risk **₹1,875**
  (test-asserted). Live artifact check: 360ONE retest entry ₹1,043 / stop ₹1,008 →
  risk/share ₹35; exposure binds at floor(37500/1043) = **35 shares** — exactly what the
  drawer/card/calculator show in the cold review.
- `computeLevels` valid paths are byte-for-byte the same arithmetic; the pick() change
  only affects callers passing explicitly-invalid values (which now refuse).

## 6. Staging build (STAGING ONLY; canonical untouched; no promotion)

- Frozen input verified FIRST: `../data/bhavcopy/sec_bhavdata_full_02102026.csv` sha256
  `a59ef1a612abd664c4d002b2819c8e4e6764ad6bb8923764b3070bed2d10e336` (session 2026-10-01).
- Command: `build_theme_matrix.py --file ../data/bhavcopy/sec_bhavdata_full_02102026.csv
  --out views/staging/market_map_s47_sizing_safety_20261004_hermes_sub01.html
  --no-history --no-persist` (background process, exit 0).
- Output: `views/staging/market_map_s47_sizing_safety_20261004_hermes_sub01.html`
  41,627,563 B, sha256 `216e516d99e67f261b0c944747d3c3c9d357947fa41dbbc8f11a1423a35466ca`;
  console `views/audit/s47/s47_staging_build_console_20261004.txt` (only the known benign
  content-date-collision warnings; no errors).
- Embedded-fix verification (grep on the artifact): `hasOwnProperty.call(o, key)` ×1,
  `Combined risk withheld` ×1, `typeof s.riskPct === "number" && isFinite(s.riskPct)` ×1,
  `commitSizingInput` ×8; old patterns (`? s.riskPct : 2`,
  `Number(e.target.value) || 150000`) ×0. The artifact also embeds the 2026-10-04
  orchestrator copy edits (they were in the working tree at build time — desired).
- No writes to `history/` or `design/` during the build window (checked by mtime); the
  canonical `market_map_2026-10-01.html` is byte-identical
  (`61eee99843986e9524f34eaf9bae91e32032e4d59371e552dab25e2bd9977dc3`) before and after.

## 7. Cold desktop review at 1600×1000 (true-viewport screenshots)

`node tools/s47_cold_review.cjs views/staging/market_map_s47_sizing_safety_20261004_hermes_sub01.html`
→ **12 checks PASS, 0 console errors, 0 page errors**, exit 0
(`s47_cold_review_console_20261004.txt`, `s47_cold_review_report.json`). 10 true-viewport
screenshots (page.screenshot at 1600×1000) in `views/audit/s47/`:

| surface | valid state | refusal state | key refusal evidence (DOM) |
|---|---|---|---|
| settings dialog | `s47_settings_valid_1600.png` | `s47_settings_invalid_1600.png` | `#dr-saved`: "Position sizing withheld. Correct the named settings before using a size."; entered `0` kept visible |
| card (Stock Story) | `s47_card_valid_1600.png` ("Risk if stopped: −₹2,982 · 15 shares") | `s47_card_invalid_1600.png` | plan block: "no plan — Capital is missing or not greater than 0 — position size withheld."; no positive share count |
| setups list | `s47_setups_valid_1600.png` (229 cards) | `s47_setups_invalid_1600.png` | "229 withheld because a Settings input is invalid"; Ready 0 visible rows |
| drawer | `s47_drawer_valid_1600.png` ("POSITION AT 2% OF …: 35 shares … Capital ₹1,50,000 · Risk per trade 2% · Maximum exposure 25% · Entry basis: retest ₹1,043 · Plan stop ₹1,008") | `s47_drawer_invalid_1600.png` | "NO SIZE TAKEN — Risk % must be between 0.1 and 10 — position size withheld. …"; SIZE "Withheld — …" |
| calculator (chart workspace) | `s47_calc_valid_1600.png` ("Position Size: 35 shares …") | `s47_calc_invalid_1600.png` | both panels: "Capital is missing or not greater than 0 — position size withheld. · Capital unavailable · …"; input shows `0` |

Interaction notes (recorded, not defects): the beginner stepper is hidden in this build, so
s3 is opened via the product's own `setBeginnerStep("s3")`; the drawer's HUD strip (and its
Expand button) is hidden by an intentional theme rule
(`html[data-theme="signal"] #drawer .luxhud { display:none }` — verified in the embedded
CSS), so the workspace is opened from the Stock Story card's visible "Expand Interactive
Chart" button; two `#inp-capital` sets for the hidden-card-refusal step used the product's
own change event on the same handler (noted in the report `notes`).

Vision caveat (repo convention: DOM/pixel probes are authoritative): the vision reads of
the calculator screenshot misquoted the refusal sentence twice ("Target is missing…",
"Level is missing…") — neither string exists in the source; a tight re-probe re-verified
`cw-inp-cap` value `"0"` and the exact refusal text from the DOM. All other screenshots'
visible text was read and matches the DOM captures.

## 8. Conservation (before/after hashes; `preflight_hashes_before.txt` / `postflight_hashes_after.txt`)

- Byte-identical across the whole run (untouched by this lane; orchestrator edits
  preserved): `ui/html/shell.html` `7ca7147a…`, `ui/js/copy.js` `fabeaccd…`,
  `ui/js/screener.js` `fd74c779…`, `ui/js/breadth_command.js` `c991daf4…`,
  `ui/js/live_facet.js` `091f0a18…`, `build_theme_matrix.py` `e4a3b71e…` (matches the
  S-38 receipt hash), canonical `market_map_2026-10-01.html` `61eee998…` (all
  `market_map_*.html` re-hashed — unchanged).
- Changed by this lane: `ui/js/app.js` `c4ebcfd6…`→`b0e89a2d…`,
  `ui/js/card.js` `b2e5200f…`→`eaadadac…`, `ui/js/levels.js` `3ee3ac37…`→`126f74f2…`,
  `tools/test_s47_sizing_input_truth.cjs` `30ee0130…`→`c2f87a90…`,
  `tools/test_levels.cjs` `4e852450…`→`b7727892…`.
- New: `tools/s47_a11_reproduction.cjs` `5447b78f…`, `tools/s47_cold_review.cjs`
  `8d4b099c…`, `views/audit/s47/*`, the staging artifact, this receipt, one worklog row.
- Files touched by this lane are the ONLY product-source edits; nothing else in `ui/`,
  `tools/`, `design/` or `history/` changed during the build window (mtime scan).

## 9. Owner gate — zero semantics + judgment calls (for the orchestrator to adjudicate)

1. **Zero semantics (the gate).** Current behavior: an ENTERED zero on any of the three
   inputs is REFUSED with the named message and all sizing is withheld
   (capital 0 → "must be greater than 0"; risk 0 → "between 0.1 and 10"; exposure 0 →
   "between 5 and 100"); the entered `0` stays visible and persists. This matches DEC-069's
   worked example ("an entered zero risk must not silently become 2%") read as REFUSAL.
   The alternative reading — admitting 0 as an explicit "no sizing" state — was NOT taken;
   confirm refusal is the intended zero semantics, or direct otherwise.
2. **Absent storage (first run).** No localStorage value keeps the explicit initial
   configuration 150000/2/25 (visible in the inputs) with NO refusal — per DEC-069
   "no new financial default is authorized", changing this would alter first-run behavior.
   Stored/entered invalid values are refused. Confirm this stays the policy (or direct a
   first-run withheld state / prompt).
3. **`lv.refused` typo (pre-existing, reported only).** `ui/js/app.js` radar tabs
   (Ready/Almost/Not tradeable) test `lv.refused`, which `computeLevels` never returns, so
   `!lv.refused` is always true and `lv.refused` always false: a refused row (any refusal
   kind, including settings) can appear under Ready/Almost (its card prints the refusal; no
   size is shown), and "Not tradeable" excludes refused rows. Present since at least the
   2026-09-28 backups. NOT changed here (fixing it would move rows between tabs for valid
   inputs too — beyond safety admission repair; a judgment call for the orchestrator).

## 10. Limitations / observations (not defects; no fix made)

- The S4 screen (`renderS4`) early-returns by design (K6 Desk-V2 handoff) — the old S4
  calculator UI is unreachable; its retained source path (`updateS4Heat`) is repaired and
  unit-tested, but the cold review's "calculator" is the live chart-workspace one.
- Settings-refused plans still print "−₹0 · 0 shares" in the card/S3 consequence line and
  "· 0 shares" in the S3 plan box; the named refusal is in the plan block and no positive
  size appears. Cosmetic only.
- `portfolioHeatText` says "— set your account size in Settings & Gates" when capital is
  invalid (not only missing); wording refinement is a copy-pass item.
- The `#s4-heat` tooltip still says "6%-of-capital ceiling" (stale vs the profile ceiling
  8%/12%) — dead surface (S4 early-return), copy-pass item.
- Provider/live paths, rankings, entry/stop math, risk profile and all defaults were NOT
  touched; no promotion, no canonical write, no gate file write.

## 11. Evidence index

- `views/audit/s47/preflight_hashes_before.txt`, `postflight_hashes_after.txt`
- `views/audit/s47/s47_a11_reproduction_console.txt` (regression-first before/after)
- `views/audit/s47/s47_source_test_console_20261004.txt` (17/17), `s47_levels_test_console_20261004.txt` (97/97)
- `views/audit/s47/s47_staging_build_console_20261004.txt`; staging artifact (§6 sha)
- `views/audit/s47/s47_cold_review_console_20261004.txt`, `s47_cold_review_report.json`, 10 PNGs
- `views/audit/s47/s47_cr_spark_regression_console.txt`, `s47_s46_copy_regression_console.txt`, `s47_s51_entry_timeframes_console.txt`, `s47_s52_ipo_management_console.txt`
- `tools/test_s47_sizing_input_truth.cjs`, `tools/test_levels.cjs`, `tools/s47_a11_reproduction.cjs`, `tools/s47_cold_review.cjs`
- `design/MODEL_WORK_LOG.jsonl` (one row appended; id attr-satmaps-s47-sizing-input-safety-20261004-hermes-sub01)
