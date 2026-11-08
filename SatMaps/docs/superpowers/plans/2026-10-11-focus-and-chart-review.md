# Focus rank and Chartforge review Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the Focus list obey one rank rule, say that rule on the card, then let Pi review those charts on Chartforge only when the bars are actually drawn.

**Architecture:** `build_setups.py` stays the only writer of the Focus list. A pure rank function decides the order. The drawer reports list place and the five edge checks as two facts, not one stamp. A separate runner opens Chartforge, refuses to call the model when the chart is blank, and writes notes that cannot add a name or a price.

**Tech Stack:** Python 3, the existing `setups.json` / `edge.json` files, React/TSX in `web/src`, Playwright, Pi print mode (`xai/grok-4.7`), Chartforge desk at `http://localhost:5178`.

**Spec:** This file is the spec. It records the 9 Oct 2026 facts already measured. Do not re-decide the rank rule during implementation.

## Global Constraints

- One writer: `web/tools/build_setups.py`. The advisor and the chart reviewer must not write `shortlist`.
- Market session in the fixture is `2026-10-09`. Verdict is `DEFENSIVE`. Focus cap is 5. Attack cap stays 8.
- A name within 0.5 normal days of its stop stays off the Focus list. That rule already exists. Do not remove it.
- Eligible statuses stay `Breakout today`, `Trigger tomorrow`, `Tightening`, `Forming`.
- New sort, in this order: Ready before Watch; stop of 1.5 normal days or less before a wider stop; then higher reward:risk, capped at 10 for the sort; then higher score.
- Edge checks (Leader, Momentum, Accumulation, Entry risk, Catalyst) are shown. They do not write a second list.
- The reviewer must not invent a symbol, a rupee price, a stop, or a target.
- Notes use short sentences. One idea per sentence. No codes such as `cap15` or `rr`.
- Pi holds the login. SatMaps does not read Pi's auth file and does not print a key.
- If Chartforge shows no bars, the note is `Chart did not load.` The model is not called for that name.
- Do not fake a trade backtest, an ASM stage, a 10/20% band, or an intraday EP entry.

## The graph

```text
Track A — engine (do this first)
  measure 9 Oct fixture
    -> rank function
    -> failing test: THERMAX is not #1
    -> wire rank into build_setups.py
    -> rebuild setups.json
    -> drawer says "Focus 1 of 5" or "not on the Focus list"
    -> five edge checks stay visible beside the plan
    -> visual check at 1280x665

Track B — chart review (starts only after Track A list is on disk)
  Chartforge gate
    -> if "Waiting for price data" or no canvas bars: write chart_review.json and stop
    -> if bars exist: open each Focus name
    -> screenshot
    -> Pi print mode, tools off
    -> drop any symbol or price not in the pack
    -> show the note on the Focus card and the stock drawer
```

Track B must not run a model review against the old list. The old list puts THERMAX first for the wrong reason.

## Review Focus

- A Forming name with reward:risk 5.17 and a stop of 1.59 normal days must not outrank a Ready name with a stop of 1.27. Test in Task 1.
- A Ready name sitting on its stop (cushion under 0.5) must stay off the list even if its reward:risk is 5.85. Test in Task 1.
- A name that is on the Focus list must not be labelled "not the Focus list". Test in Task 3.
- A Chartforge page that says "Waiting for price data" must not produce a model note. Test in Task 4.
- A model reply that names a symbol outside the pack, or writes a rupee price, must be dropped. Test in Task 5.

---

### Task 1: Rank function

**Files:**
- Create: `web/tools/focus_rank.py`
- Test: `web/tools/test_focus_rank.py`

**Interfaces:**
- Consumes: nothing
- Produces: `focus_order(rows: list[dict], cap: int) -> list[str]`

Each row has `s`, `light`, `status`, `score`, `cushion`, `stopAdr`, `rr`. `cushion` is normal days from the close to the stop. The caller computes it. The function does not read files.

- [ ] **Step 1: Write the failing test**

```python
def test_forming_wide_stop_does_not_lead():
    rows = [
        dict(s="THERMAX", light="WATCH", status="Forming", score=36.7, cushion=1.2, stopAdr=1.59, rr=5.17),
        dict(s="PETRONET", light="READY", status="Trigger tomorrow", score=57.0, cushion=0.85, stopAdr=1.27, rr=4.32),
        dict(s="MMFL", light="READY", status="Trigger tomorrow", score=80, cushion=0.3, stopAdr=0.65, rr=5.85),
    ]
    assert focus_order(rows, 5) == ["PETRONET"]

def test_cap_and_ready_order():
    rows = [
        dict(s="SYRMA", light="READY", status="Trigger tomorrow", score=93.6, cushion=0.76, stopAdr=0.93, rr=4.31),
        dict(s="PETRONET", light="READY", status="Trigger tomorrow", score=57.0, cushion=0.85, stopAdr=1.27, rr=4.32),
        dict(s="MOTISONS", light="READY", status="Trigger tomorrow", score=70, cushion=0.61, stopAdr=0.98, rr=4.08),
    ]
    assert focus_order(rows, 2) == ["PETRONET", "SYRMA"]
```

- [ ] **Step 2: Run `python -m pytest web/tools/test_focus_rank.py -q` from `SatMaps/`**

Expected: FAIL, `focus_order` is not defined.

- [ ] **Step 3: Implement `focus_order` in `web/tools/focus_rank.py`**

Drop a row when `status` is not in the four eligible statuses, when `rr` is missing, or when `cushion` is under 0.5. Sort by the Global Constraints order. Return the first `cap` symbols.

- [ ] **Step 4: Run the same pytest command**

Expected: PASS

- [ ] **Step 5: Commit `feat: rank Focus by Ready and stop before reward`**

### Task 2: One writer uses the rank

**Files:**
- Modify: `web/tools/build_setups.py` around the `elig` / `short` / `watch` block (about lines 285–301)
- Test: `web/tools/test_focus_rank.py` (add one fixture test; do not rebuild the universe in the test)

**Interfaces:**
- Consumes: `focus_order` from Task 1
- Produces: `setups.json` fields `shortlist`, `watch`, `focusCap`, unchanged names

- [ ] **Step 1: Add a fixture test that builds the row dicts from the current `web/public/data/setups.json` stocks, calls `focus_order(..., 5)`, and asserts the first five symbols**

Expected symbols, in order: `PETRONET`, `SYRMA`, `AVADHSUGAR`, `MBAPL`, `MOTISONS`.

`THERMAX` must not be in those five. `MMFL` must not be in those five.

- [ ] **Step 2: Run that test**

Expected: FAIL against the current file's `shortlist` if the test also asserts `S["shortlist"]`. Assert only `focus_order` output, so this test can pass before the rebuild. The rebuild check is Step 4.

- [ ] **Step 3: Replace the inline sort in `build_setups.py` with `focus_order`**

Keep the cushion note `sitting on stop` for names under 0.5. `watch` remains the next 12 eligible names after `short`, using the same order. Do not change edge, IPO, or EP builders.

- [ ] **Step 4: Run `python web/tools/build_setups.py` from `SatMaps/web`, then print `shortlist`**

Expected first line of the printed shortlist: `['PETRONET', 'SYRMA', 'AVADHSUGAR', 'MBAPL', 'MOTISONS']`.

If the builder cannot finish because a price store is missing, stop and record the error. Do not hand-edit `setups.json`.

- [ ] **Step 5: Commit `fix: Focus list no longer leads with a wide Forming name`**

### Task 3: Drawer tells the truth

**Files:**
- Modify: `web/src/views/setups/focus.tsx` `edgePlan`
- Modify: `web/src/views/today/edge/EdgeDrawer.tsx` plan overlay, about lines 172–176
- Test: `web/src/views/setups/focusLabel.test.ts` if a test runner already exists; otherwise a tiny exported function tested by `node --experimental-strip-types` is not available. Use a Python-free check: export `listLine` and assert it from the existing Playwright script only after the page loads. Prefer a pure function and a node assert script `web/audit_20261010/checks/list_line.cjs` that imports the compiled logic by duplicating nothing: put `listLine` in `web/src/views/setups/listLine.ts` with no React imports so `node` can load it via the project's existing TS path, or write the function in plain JS next to the test.

**Interfaces:**
- Consumes: `shortlist`, `watch`, `focusCap` from `FocusData`
- Produces: `listLine(place: "focus" | "watch" | "off", rank: number | null, cap: number) -> string`
- Produces: `edgePlan` adds `listLine: string` and does not remove edge checks

Exact copy:

- Focus: `Focus 1 of 5.`
- Watch next: `Watch next. Not in the five.`
- Off the list: `Not on the Focus list.`

The plan sentence stays `Forming. Setups plan: trigger ₹3352, stop ₹3180.5.` The edge line stays the edge verdict, including `0/5`. Do not replace the edge verdict with the setups light.

- [ ] **Step 1: Write `listLine` and a node assert script**

```js
assert.equal(listLine("focus", 1, 5), "Focus 1 of 5.");
assert.equal(listLine("off", null, 5), "Not on the Focus list.");
```

- [ ] **Step 2: Run the assert script. Expected: FAIL, then implement, then PASS.**

- [ ] **Step 3: Pass `listLine` through `edgePlan`. In the drawer, show the setups plan and `listLine` under the edge verdict. Delete the sentence `This stamp is not the Focus list.`**

- [ ] **Step 4: Open Today at `http://localhost:5197/` in a 1280×665 page, open THERMAX if it is still on a card, and open PETRONET.**

Expected for PETRONET after the rebuild: the line `Focus 1 of 5.` The five edge checks are still on the page. No console error.

- [ ] **Step 5: Commit `fix: drawer names Focus place without hiding edge checks`**

### Task 4: Chartforge gate

**Files:**
- Create: `web/tools/chart_review.py`
- Create: `web/public/data/chart_review.json` (output, not source)
- Test: `web/tools/test_chart_review.py`

**Interfaces:**
- Consumes: `setups.json` `shortlist` after Task 2
- Produces: `gate(text: str) -> str` returning `bars` or `no-bars`
- Produces: `chart_review.json` with `status`, `symbols`, `notes`

`gate` returns `no-bars` when the page text contains `Waiting for price data` or `Failed to fetch`. It returns `bars` only when the page text does not contain those strings and a canvas or svg chart node exists. The test does not open a browser.

Chartforge has no symbol query parameter. The opener, when the gate says `bars`, fills the input whose placeholder is `Company or ticker`, presses Enter, and waits until the header contains the symbol. It does not trust `localStorage` alone.

- [ ] **Step 1: Write the failing test**

```python
def test_waiting_page_is_not_a_chart():
    assert gate("SGFIN Waiting for price data FYERS: status unavailable") == "no-bars"

def test_failed_fetch_is_not_a_chart():
    assert gate("Failed to fetch") == "no-bars"
```

- [ ] **Step 2: Run pytest. Expected: FAIL.**

- [ ] **Step 3: Implement `gate`. Implement `main` so a live `no-bars` page writes `chart_review.json` with `status: "no-bars"`, the Focus symbols, and `notes: {}`. It must not start `pi`.**

- [ ] **Step 4: Run pytest. Then run `python web/tools/chart_review.py` once.**

Expected file status is `no-bars` while Chartforge still shows the waiting line. If the desk is down, status is `desk-down`. Neither status calls Pi.

- [ ] **Step 5: Commit `feat: stop chart review when Chartforge has no bars`**

### Task 5: Pi reads a loaded chart

**Files:**
- Modify: `web/tools/chart_review.py`
- Modify: `web/src/views/setups/advisor.tsx` so a chart note can show on a Focus card
- Test: `web/tools/test_chart_review.py`

**Interfaces:**
- Consumes: `gate`, a PNG path, the pack for one symbol
- Produces: `clamp(note: str, allowed: set[str]) -> str | None`
- Produces: notes merged into `web/public/data/advisor.json` under `chartNotes`, not into `shortlist`

`clamp` returns `None` when the note contains `₹` or a symbol that is not the one under review. A kept note is at most two sentences and 240 characters.

Pi invocation, only after `gate` returns `bars`:

`pi --print --no-session --model xai/grok-4.7 --exclude-tools *`

The prompt says the image is the Chartforge chart for that one symbol, to use only the pack plus the image, and to write two short sentences or the words `No new nuance.` Do not send the API key.

- [ ] **Step 1: Write the failing clamp tests**

```python
def test_drops_a_rupee_price():
    assert clamp("The stop is ₹3180.", {"PETRONET"}) is None

def test_drops_an_outside_symbol():
    assert clamp("THERMAX is weaker.", {"PETRONET"}) is None

def test_keeps_a_plain_note():
    assert clamp("The last bar closed near the low.", {"PETRONET"}) == "The last bar closed near the low."
```

- [ ] **Step 2: Run pytest. Expected: FAIL.**

- [ ] **Step 3: Implement `clamp`. Call Pi only inside the `bars` branch, one symbol at a time, for the Focus five. A `No new nuance.` reply stores no note.**

- [ ] **Step 4: Run pytest. Do not run the live Pi branch in this task if `chart_review.json` status is `no-bars`. Record that skip in the command output.**

- [ ] **Step 5: Show `chartNotes[symbol]` on the Focus card under the existing advisor line, labelled `Chart`. Commit `feat: attach a chart note only after a loaded Chartforge review`**

---

## Self-review

- Track A covers the false stamp, the rank bug, and the 9 Oct expected list.
- Track B covers the blank-chart gate and the clamp. It does not pretend Chartforge has bars tonight.
- Edge remains a display fact. IPO and EP builders are out of scope.
- The price-feed repair inside Chartforge is not this plan. If the gate stays `no-bars`, stop and say so. Do not review a blank pane.
