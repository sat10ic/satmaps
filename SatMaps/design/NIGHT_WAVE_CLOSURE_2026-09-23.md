# Night wave closure — 2026-09-23 09:40

## The verified artifact

**`market_map_2026-09-22.html` sha `d1873e168b8c8532`** — 28,429,477 B, BUILD EXIT 0 at 09:30:38, freshness **0**
(no source file newer than the artifact), boot **~0.9 s**.

Carries: P0–P8 · A.1 micro-copy · M1–M6 · the XP fix · the Unidesk row · **Part A** (A2–A13: buckets, summary,
sentences, jargon→words, tags, empty state, ladder, heat bar, edge chips, changed-chips, map) · the **FZ decision
board** (WATCH · BEAR lamp, un-crossed levels, warnings in band, live-regime copy, beginner zone, drawer passed
targets) · the **IR scouting strip** + SME lane + identity/capacity fields · **C7** + C1–C6 + the 120-bar window ·
the **target ladder** + the two coverage-audit P0s · P3-86 / P3-86b / P3-87 · the 10px/emoji/contrast sweeps · the
M5 signed-distance survivors · the header counts.

## The final battery (orchestrator re-runs, all on the artifact)

| Probe / suite | Result |
|---|---|
| ir_ui_probe | 109 / 0 |
| fz_probe | 19 / 0 |
| tgt_probe `--direct` | 63 / 0 |
| pa_probe (anchored to the sha) | 33 / 33 |
| visual audit (H_FINAL2) | contrast 0 · min font 11 · overflow/overlap/console/emoji 0 · fps 59.9 |
| test_levels · test_motion · test_morph | 85/0 · 54/0 · 86/0 |
| heatmap_test · breadth_flow_test · breadth_command_test | 110/0 · 169/0 · PASS |
| tracktab_test · test_chart_annot | 52/0 · PASS |
| tooltip_audit | coverage 18,473/18,473 · registry clean · 12/12 |
| icons_test | 1 known red (a literal inside an `icons.js` comment, not a painted icon) |

Self-signed gates (DEC-002, owner reviews later): **K · S · FZ · TGT**. **C7 stays open** — the owner's ≥80%
agreement test; the 10×120-bar labelling sheets + the 1,200-row CSV are delivered in
`views/build_checkpoints/C7/labelsheets/` + `C7_labels_template.csv`.

## The shutdown — owner-side only (DEC-013 revised)

**Finding:** the Hermes agent layer refuses power commands unconditionally — *"on the unconditional blocklist and
cannot be executed via the agent — not even with --yolo, /yolo, approvals.mode=off, or cron approve mode."* So the
orchestrator **cannot** power the PC down, and neither can the cron watcher. The cron job
`satmaps-shutdown-when-done` (270d87522ba1) is **paused** (it could only log the block every 15 minutes).

**Your path (one line, in your own terminal — no agent involved):**

```
schtasks /create /tn "SatMapsShutdown" /tr "cmd /c shutdown /s /f /t 300" /sc once /st 11:30 /f
```

or, when you're ready right now: `shutdown /s /f /t 0` (cancel a pending one with `shutdown /a`).

`tools/arm_shutdown.bat` is the same thing as a double-clickable file. `tools/shutdown_when_done.py` stays as the
verified-state watcher (marker `_SHUTDOWN_WHEN_DONE` = the verified sha + freshness 0) if you ever want to arm it
from your own terminal instead: `python tools/shutdown_when_done.py --arm`.

## What continues autonomously

The queue keeps building (the owner's standing order): **§4 landing/chrome → Gate V** is in flight; then Part B →
BR, D/E/F, the analytics gates A–D, the edge stream T0–T3 — all logged in
`.hermes/plans/2026-09-23_004350-design-uplift-integrated.md` and the coverage matrix
`.hermes/plans/DOCS_COVERAGE_2026-09-23.md`.
