# -*- coding: utf-8 -*-
"""S-14d finish: DEC-025 append, S-14e node creation, worklog append. Idempotent-ish guards included."""
import io, json, os, sys

dec_text = """

## DEC-025 — S-14d executed: stall cleared, 4 residuals closed, card-height nit adjudicated (2026-09-29)

**Context:** S-14d (S-14c residuals) was auto-BLOCKED by the picker's stall guard after two picks
with no recorded progress (budget-exhausted runs). The contract reserves BLOCKED for external-data
waits only; the flag was a process artifact, not a data wait.

**Decisions:**
- **Unblock:** S-14d BLOCKED-to-TODO, re-picked and executed in the same session (round 9).
- **Stray token:** `ui/js/today.js:735` non-withheld branch dropped the redundant `· plan` token
  (`plan: forming (BASE_ON_BASE) ·`); `· withheld` and `· no plan` kept per D1c. Measured: 110/975
  moves rows carried the stray token before; 0 after.
- **Palette:** cap 12 to 40 (`ui/js/explore.js`); panel already scrolls (`.cmd-results`,
  max-height 60vh); up/down arrows now keep the selection in view. Noted: the palette corpus is
  the active-rows set; a broad query matches 15 rows, all reachable post-fix.
- **Settings copy:** dialog title `Terminal Settings & Tactical Gates` to `Settings` (reference
  frame 13 heading is "Settings"; legacy furniture dropped — logged deviation); Risk helper copy
  now names the real tab name (`Quality & Anti-Rigging Gates tab`).
- **Card heights (nit "uneven theme-card heights within a row"):** NOT REPRODUCIBLE on the
  cold-loaded artifact at 1796x900. Measured (DOM, before and after): TODAY card rows
  422/422/422 and 402/402/402 (spread 0); chip rows 52-54 (spread 0); generic same-row census
  over 209 card/tile/chip-like elements finds no spread beyond parent/child nesting artifacts;
  Map treemap tiles are money-sized by design (§5.7). No CSS change made; verdict per S-14d's
  done_condition ("card heights even OR DEC'd"). Re-check ordered on any card CSS change.
- **sg-05 routing:** the stat-row residual (value-first layout + boxed SURF FEED) was
  receipt-routed to S-14d but is absent from that node's acceptance; created node **S-14e**
  (TODO, deps [], after S-14b in queue) so it is not silently dropped.

**Evidence:** `views/audit/spec_s14d/before|after/check.json` + shots;
`views/audit/spec_s14d_after/report.json`; build `logs/preview_build_spec_20260929_s14d.log`;
artifact `ac0d0ec5` (+473 B vs `d34e337f`); receipt `design/S14D_RECEIPT_2026-09-29.md`.

**Unblocks:** S-14 (effects B) is the queue head; S-14b then S-14e follow.
"""

DEC_PATH = "design/AUTONOMOUS_DECISIONS_2026-09-29.md"
GRAPH = "design/build_graph_spec_v1.json"
WORKLOG = "design/MODEL_WORK_LOG.jsonl"

# 1) DEC append (guard against double-append)
dec = io.open(DEC_PATH, encoding="utf-8").read()
if "DEC-025" in dec:
    print("DEC-025 already present - skipped")
else:
    with io.open(DEC_PATH, "a", encoding="utf-8", newline="\n") as f:
        f.write(dec_text)
    print("DEC-025 appended")

# 2) S-14e node
g = json.load(io.open(GRAPH, encoding="utf-8"))
ids = [n["id"] for n in g["nodes"]]
if "S-14e" in ids:
    print("S-14e already present - skipped")
else:
    idx = [i for i, n in enumerate(g["nodes"]) if n["id"] == "S-14b"][0]
    node = {
        "id": "S-14e",
        "title": "G5 - sg-05 stat-row residual: value-first layout + boxed SURF FEED",
        "phase": "G5",
        "status": "TODO",
        "deps": [],
        "owner_gate": False,
        "spec_ref": "design/S14C_PARITY_TABLE_2026-09-29.md (sg-05 residual; styleguide 05 stat row)",
        "acceptance": "Restyle the six-cell stat row to the reference value-first layout (big value, secondary label) and box the SURF FEED cell per the styleguide 05 artboard; keep the six cells live; rebuild + paired capture + vision LOOK; record with byte delta.",
        "done_condition": "Stat row matches sg-05 value-first treatment on a cold-loaded artifact; capture 0 errors; recorded.",
        "evidence": [],
        "test": None,
        "note": "created 2026-09-29 by cron run (owner-role) - routed from S-14c receipt residuals; was absent from S-14d acceptance; DEC-025",
    }
    g["nodes"].insert(idx + 1, node)
    io.open(GRAPH, "w", encoding="utf-8", newline="\n").write(json.dumps(g, indent=2, ensure_ascii=False) + "\n")
    print("S-14e inserted after S-14b")

# 3) worklog append (guard by id)
rec = {
    "id": "s14d-residuals-20260929",
    "model": "deepseek-v4.1-flash",
    "host_tool": "Hermes",
    "identity_basis": "host_verified",
    "identity_source": "cron job satmaps-loop-continue (run 2026-09-29 ~12:20 IST)",
    "wave": "satmaps-v1-spec-completion (loop nodes S-01\u2026S-12; Checkpoint A receipt pack)",
    "deliverable": "S-14d residuals pass (artifact ac0d0ec5, +473 B vs d34e337f)",
    "role": "implementer",
    "scope": "S-14d: stray plan token, palette cap, settings copy, card-height nit adjudication",
    "files": ["ui/js/today.js", "ui/js/explore.js", "ui/html/shell.html", "tools/_s14d_check.cjs",
              "design/S14D_RECEIPT_2026-09-29.md", "design/AUTONOMOUS_DECISIONS_2026-09-29.md",
              "design/build_graph_spec_v1.json"],
    "status": "done",
    "verification_status": "verified",
    "verification": "probe before/after on built artifact: stray 110 to 0; palette 12 to 15 rows (uncapped); title=Settings + gates copy in DOM; cards 422/402 spread 0; chips spread 0; capture 0err/0page/0remote; vision LOOK settings+palette",
    "notes_limitations": "card-height nit not reproducible (measured; DEC-025); palette corpus = active rows only; sg-05 residual routed to new node S-14e; no motion added so reduced-motion N/A",
    "completion_report": "design/S14D_RECEIPT_2026-09-29.md",
    "completion_report_section": "S-14d",
    "date": "2026-09-29",
}
have = [l for l in io.open(WORKLOG, encoding="utf-8").read().splitlines() if '"s14d-residuals-20260929"' in l]
if have:
    print("worklog record already present - skipped")
else:
    with io.open(WORKLOG, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print("worklog appended")

print("FINISH_OK")
