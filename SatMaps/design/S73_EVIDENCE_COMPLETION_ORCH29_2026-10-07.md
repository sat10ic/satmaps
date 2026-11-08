# S-73 — evidence set completed on one protected artifact

Attribution-ID: attr-satmaps-root-s73-evidence-orch29-20261007-001

**Status: S-73 evidence complete; node deliberately left RUNNING.** Three of the four open
items recorded in `design/S73_PAIRED_EVIDENCE_ORCH26_2026-10-06.md` §4 are now closed
(refs 25c/25d captures, night parity, decoded-payload protection). One acceptance line
still routes through another node — "Fix obsolete 03/16 reward labels through S45" — and
S-45 is TODO, so `spec_loop.py --record` was **not** called (it hard-codes
`status=DONE`, and the node's own done-condition requires every deviation to be resolved
or covered by an explicit dated owner exception).

## 1. Protected artifacts

| Role | Artifact | sha256 | Session / size |
| --- | --- | --- | --- |
| Before (prior fire) | `views/staging/ux_s70fix_20261006_orch26.html` | `8685b82ad7da01ef9ef4cabe7bde8497de37a922ec711cad769dbb8a51529671` | 2026-10-06, 42 516 336 B |
| Evidence artifact (this fire) | `views/staging/ux_clutter2_20261007_orch29.html` | `d9ae28092a55e40f7f92cbac59bbdbd25cb8f4370e9e35ebc0033dda1c54b5a9` | 2026-10-06, 42 518 597 B |

Built through the DEC-068 lease wrapper (`tools/run_manual_build.ps1 --no-history
--no-persist --file …/sec_bhavdata_full_06102026.csv`), exit 0, **2 942 traded**,
41 522 KB — above the 2 000-traded / 25 MB tripwire. Canonical `market_map_*.html`
untouched; no promotion.

## 2. Evidence now on the orch29 artifact

All captures at 1600×1000 **and** 1280×900, Day and Night. `views/audit/s73_orch29/`
holds the PNGs; `s73_capture_25c_25d_report.json` holds the checks. **0 console errors**
across the whole capture run.

| Reference | Surface | Day | Night | Panel content evidence |
| --- | --- | --- | --- | --- |
| 25c | EP candidate-catalyst annotation (EP event detail) | ✅ | ✅ | "Candidate catalyst annotation · proposed by the assistant — No candidate catalyst is proposed. Reason: the assistant is off. Nothing is proposed and no label is used anywhere." |
| 25d | Lab inline Explain | ✅ | ✅ | "Explanation unavailable · the tool is unchanged. Reason: the assistant is off. Nothing was shown and nothing was saved." |
| 22a–22d | Lab overview / entry | ✅ | ✅ | Lab overview captures, both widths |
| 23a–23d | EP board / detail | ✅ | ✅ | EP board and event detail captures, both widths |

The two surfaces agree on the important property: with no model admitted, both refuse in
plain words and state that nothing was sent, shown or saved. Neither invents a catalyst
or a summary.

Refs 22a–26g paired reference↔product captures from the orch26 fire remain valid as
recorded (`views/audit/s61`, `s62`, `s64`, `s70/orch26`), because that artifact is still
on disk at the hash above.

## 3. Decoded-payload protection — closed

`design/S73_DECODED_PAYLOAD_PROTECTION_ORCH26_2026-10-06.md` records the independent
file-level check on orch26: no injected pack, no DUMMY/sentinel tokens, no
generated or placeholder prices in the decoded payload. All three gates **PASS**, and
the artifact hash in the receipt matches the file on disk.

## 4. Independent numerical and safety fixtures (orch26 fire, unchanged)

`test_levels.cjs` 97/97 · `test_s47_sizing_input_truth.cjs` 17/17 ·
`test_s65_explain_validator.py` 66/66 · `test_s46_copy_checkpoint.cjs` 20/20 ·
`test_s64_feed_health.cjs` 71/0 · `test_s70_briefing_ui.cjs` 124/124 ·
`s70_cash_render_check.cjs` 21/21 · `s61` 46/46 · `s62` 33/33 · `s64` 34/34 ·
`s70_cold_review` 72/72 · `s70_v70_mech_probe` 30/30 · `screener_surface_test` 26/26.

## 5. Still open — the one item that keeps S-73 RUNNING

| Acceptance line | State | Why |
| --- | --- | --- |
| "Fix obsolete 03/16 reward labels through S45" | **OPEN** | The mixed per-share / total reward labels in reference renders 03 and 16 are corrected only through the S-45 chart-fidelity node, which is still TODO. It is a routing dependency, not an unresolved S-73 failure. |

Two honest notes on the capture tooling, so a later reader does not misread them:

- The EP-explain click needed a `:visible` selector: the artifact carries more than one
  `ep-explain-open` element in the DOM (one per EP surface), and `page.$` returns the
  first, which can be the hidden one. A probe-selector defect, not a product defect.
- An earlier check named "ep page rendered" asserted a heading text match; it is replaced
  by a host-element check. The captures and the annotation text are the evidence.

## 6. Not claimed

- No composition, spacing or colour acceptance (DEC-092) — that judgement needs the
  paired visual read, and remains open.
- No keyboard/reduced-motion certification beyond the suites listed in §4.
- No release acceptance, no promotion, no provider/model admission, no engine, rank,
  plan, sizing or money-math change.
- No claim that S-73 is DONE.
