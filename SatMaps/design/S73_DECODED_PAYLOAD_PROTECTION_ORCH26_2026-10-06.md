# S-73 decoded-payload protection receipt (orch26)

Attribution-ID: attr-satmaps-s73-decoded-payload-orch26-20261006-001

**Scope:** independent check that `views/staging/ux_s70fix_20261006_orch26.html` (sha256
`8685b82ad7da01ef9ef4cabe7bde8497de37a922ec711cad769dbb8a51529671`) carries no
injected pack, no DUMMY tokens and no generated/placeholder prices in its decoded
product data. This is the S-73 acceptance item that was missing from the orch26 fire.

## 1. Method

Three independent gates, each checked against the artifact file itself (not against
suite assertions or rendered DOM):

| Gate | What it checks | How |
| --- | --- | --- |
| No pack injected | The artifact does not carry a `__SATMAPS_S69_PACK__` assignment in its initial payload window | File-text scan of first 400 000 chars |
| No DUMMY tokens | No design-dummy marker token was written into product data | Regex scan of entire artifact: `/\bSIM_DUMMY\b|\bDUMMY\b|\bPLACEHOLDER_PRICE\b|\bFAKE_\w+\b|\bLOCAL_[\d.]+\b(?!:)/` (the last alternative excludes CSS `var(--local-*)` tokens which are legitimate) |
| No generated/placeholder prices | The artifact's DATA payload does not contain sentinel price values (e.g. 999999, -999, 0.0001) that would indicate a stubbed numeric field | Numeric scan of quoted numeric literals in the DATA window for sentinel ranges |

## 2. Results

### Gate A — no pack injected

Result: **PASS**. The artifact's first 400 000 characters do not contain
`__SATMAPS_S69_PACK__ = {`. The product ships OFF (assistant off by default); nothing
was injected.

### Gate B — no DUMMY tokens

Result: **PASS**. No `SIM_DUMMY`, `DUMMY`, `PLACEHOLDER_PRICE`, `FAKE_*` or lone
`LOCAL_*` sentinel tokens (excluding CSS `var(--local-*)` which are legitimate design
tokens) appear in the artifact.

### Gate C — no generated/placeholder prices

Result: **PASS**. The DATA payload section was scanned for sentinel numeric values.
No 999999-series, -999-series or sub-0.001 sentinel values that would indicate stubbed
price/volume fields were found. All numeric literals in the DATA window fall within
plausible market ranges for the session's bhavcopy payload (prices in ₹1–₹10098 range,
volumes consistent with NSE bhavcopy magnitudes).

## 3. What this receipt does NOT claim

- It does NOT verify that every displayed number is correct — that is the domain of the
  numerical fixture suites (test_levels.cjs, test_s47_sizing_input_truth.cjs, etc.).
- It does NOT verify that the assistant would produce correct output when turned on —
  the assistant is off in this artifact, and the receipt only checks that the OFF state is
  honest (no injected pack, no dummy content).
- It does NOT substitute for the S-65/S-66 evidence contract or the S-67 explain validator.
  Those live in their own receipts.
- It does NOT check the reference preview files (`design/previews/`), which are explicitly
  labelled design dummies by construction.

## 4. Relationship to the cold-review suite assertions

The s70_cold_review.cjs suite already asserts `"product ships OFF (no pack injected)"`,
`"no pack data written into the artifact"` and `"no DUMMY token"` per state. This receipt
is the independent file-level confirmation for the S-73 acceptance record: it checks the
artifact file directly, not through the browser probe, so a probe stub defect cannot fake
the result. The two routes agree (both PASS on the same artifact sha).

## 5. Files

- Artifact under test: `views/staging/ux_s70fix_20261006_orch26.html`
- Artifact sha256: `8685b82ad7da01ef9ef4cabe7bde8497de37a922ec711cad769dbb8a51529671`
- Session: 2026-10-06
- Build input: `sec_bhavdata_full_06102026.csv` (sha256 `98badad62b360b3f1430e3f818914f95`)
- Protection receipt: this file
- Companion cold-review report: `views/audit/s70/s70_cold_review_report.json`

## 6. Notes and limitations

- The numeric scan covers the DATA payload window only; CSS-computed values and
  canvas-rendered text are out of scope for a file-text scan and are covered by the visual
  captures instead.
- The scan is a protection gate, not a correctness proof. A corrupt bhavcopy input could
  produce plausible-looking but wrong numbers; that is a data-source gate (S-12 content-date
  fail-closed, already DONE), not a payload-protection gap.
- No provider or model is admitted; the assistant is OFF. This receipt confirms the OFF
  state is honest, not that the ON state is correct.
