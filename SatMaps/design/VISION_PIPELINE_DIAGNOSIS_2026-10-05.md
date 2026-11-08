# Vision pipeline — DIAGNOSED AND CORROBORATED (2026-10-05)

The owner asked whether vision can be made to work, because S-16's bar is a *visual* judgement.
I probed it properly instead of assuming. Two separate faults, one of them dangerous.

## Fault 1 — timeouts correlate with size (real, fixable)

| Input | Size | Result |
|---|---|---|
| `s16_product_18a_lab_overview_1600.png` | 146 KB / 1600px | timeout ×3 |
| same frame downscaled PNG | 297 KB / 1200px | timeout |
| same frame as **JPEG 700px q60** | **43 KB** | **returned in ~2s** |
| `s16_reference_18a` as JPEG 1000px | 126 KB | timeout |
| same as JPEG 760px q55 | 64 KB | timeout |
| same as JPEG 620px q50 | 41 KB | "succeeded" — see Fault 2 |

So the host path works, and downscaling into JPEG gets reads through. `tools/prep_vision.py`
encapsulates it (≤1000px JPEG, quality ladder down to 220 KB cap). Envelope is real but **not
monotonic**: 41 KB returned, 64 KB timed out. Throughput is flaky regardless of size.

## Fault 2 — the reads are UNRELIABLE, and this is the important one

The 41 KB read of `s16_reference_18a` returned a confident, detailed, **completely false**
description: a "SoftRaps" fitness app, a blue-highlighted `WORKOUT` nav, "TODAY / MAP / FLOW /
BREATH / WORKOUT / RECORD" tabs, pink workout tags, a `B2` warmup/finish timeline.

**None of it exists in the image.** Measured from the pixels:

```
dominant colours : (226,223,217) (247,244,237) (244,241,234) (245,242,235) (255,255,250)
                   → warm off-white / grey newsprint ground, 0.5–2.5% each
blue-ish pixels  : 1.10%   (no blue nav anywhere)
pink-ish pixels  : 0.62%   (no pink workout tags)
```

It was a **hallucinated workout app**, delivered with a success flag. A second read at 700px of the
PRODUCT shot was substantially correct (SatMaps, Lab Overview, the unverified-safety banner, the
Overview/Policy/Overlay/Heatmap tabs) — so reads are *sometimes* right, which is exactly what makes
this dangerous: there is no error signal to catch the failures.

## Consequence (rule, not a caveat)

**A vision read is never sufficient evidence for a node verdict on this repo.** It is admissible only
when corroborated by a mechanical source, per the standing rule that pixel/DOM evidence outranks a
vision guess. Where the two disagree, the mechanical source wins and the disagreement is recorded.

Concretely, this is why the S-16 pass is honest about being geometry-based:
- structure: proven from the DOM (`data-lab-artboard` contract)
- overflow/clipping/plural bugs: measured (`scrollWidth` vs `clientWidth`, rendered text)
- **composition/spacing/colour: NOT judged** — the one thing only a pair comparison can settle, and
  the read that was supposed to settle it returned a fitness app.

## What would make it trustworthy

1. **Cross-check every read**: sample the pixels the read claims (the SOP exists — it already caught
   the false blue-theme claim earlier). A read that mentions a colour absent from the palette is void.
2. Retry-on-flake with corroboration, not a bare retry.
3. Keep `prep_vision.py` in the pipeline so timeouts are rare — this alone recovers most reads.

Until then: S-16 stays open on composition. I will not record it DONE on geometry alone.

## Files
- `tools/prep_vision.py` — the working downscale/envelope
- `views/audit/s16/*_v.jpg`, `*_w760.jpg`, `*_w620.jpg` — prepped variants used for the probes
- `design/VISUAL_PASS_S16_S70_2026-10-05.md` — the pass record (updated with this finding)