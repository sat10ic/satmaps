# RECEIPT — S-72 Analyst second opinion (shadow, default OFF) — 2026-10-05

## What shipped

`tools/s72_second_opinion.py` — a **shadow** annotator that attaches a labelled second opinion to a
deterministic Analyst report without ever being able to change what the deterministic path does.

States: `AGREE` · `DISAGREE` · `UNSURE`, or a named refusal: `off` · `timeout` · `quota` ·
`provider_error` · `uncalibrated` · `duplicate_event` · `disabled_shadow`.

## The property that matters is negative

Whatever the annotator does, the deterministic signal is untouched. Proven across **72 combinations** of
evaluator × clock × config:

- deterministic signal byte-identical
- `dispatch_state` stays `sent`
- `blocking` stays `False`, `suppressed` stays `False`
- disagreement is a **label on a record**, never a veto

## Safety defaults

Default **OFF**. No provider or model admitted (DEC-087 keeps LLM features OFF). No network. The 10 s
latency figure is labelled configuration, not a guarantee. Event/plan/context hashes are frozen into
the record. Suppression is **future-only**: it requires S-73's out-of-sample Lab keep plus explicit
owner promotion, neither of which exists.

## Defects this node's own tests caught (all mine, all real)

1. **The timeout guard was dead.** `elapsed` (seconds) was compared against `budget_ms * 1000`, so the
   budget could never be exceeded and a slow evaluator would never time out. Fixed to one unit.
2. A test asserted `quota` while passing a *funded* config — the assertion never exercised the path it
   claimed. Fixed in the test, not by weakening the module.
3. The fake clock advanced per *call* instead of per *read*, so elapsed never grew.

## Verification

`tools/test_s72_second_opinion.py` → **331 passed, 0 failed**.
Fixtures: `tools/s72_fixtures.json` (all eight states, labelled).

## Not claimed

No efficacy, no accuracy, no confidence number, no tested-performance claim. The annotator is uncalibrated
by construction (`UNCALIBRATED · n=0`) and says so.