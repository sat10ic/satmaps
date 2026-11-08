import json
from pathlib import Path
LOG = Path("design/MODEL_WORK_LOG.jsonl")
existing = set()
for l in LOG.read_text(encoding="utf-8").splitlines():
    if not l.strip():
        continue
    try:
        o = json.loads(l)
    except Exception:
        continue
    if isinstance(o, dict) and o.get("id"):
        existing.add(o["id"])
records = [
  {
    "id": "attr-satmaps-signal-wave1-plan-ruler-below-20260928-001",
    "model": "SatCodes / Grok Bot (executor subagent)",
    "host_tool": "Grok Bot / Cursor agent harness",
    "identity_basis": "session_declared",
    "identity_source": "user_query Model: SatCodes / Grok Bot; executor subagent on sat10ic",
    "wave": "signal-brutalism-v1",
    "deliverable": "Force below-label presentation on Plans tonight .p-ruler-host so risk/reward in-bar labels no longer overlap in the narrow column (CSS-only).",
    "role": "executor",
    "scope": "Visual/CSS only. No paintPriceRuler maths, no plan/level/trade changes, no JS rebuild. hero.css + CSS splice into preview artifact.",
    "files": [
      "SatMaps/ui/css/hero.css",
      "SatMaps/market_map_preview_signal.html",
      "SatMaps/tools/sb_followup_ruler_ep.cjs",
      "SatMaps/design/HANDOFF_SIGNAL_WAVE1_GLYPHS_2026-09-28.md",
      "SatMaps/TASKS.md",
      "SatMaps/views/audit/_map_probe/plans_ruler_below.png",
      "SatMaps/views/audit/_map_probe/desk_preview_followup/report.json",
    ],
    "status": "done",
    "verification_status": "verified",
    "verification": "tools/sb_followup_ruler_ep.cjs: 3 p-ruler-host, 6 labels belowTrack, stillInBar 0, planLabelOverlaps []. desk_audit TODAY planish overlaps 0 (prior −₹1750·1R × +₹5091·2.9R gone). Artifact SHA256 271ED8248B1BBCCB7DC32967F1DCC8BCA65EB739C1636AF2BD6A0B98D6D7EC1D mtime 2026-09-28 05:27:01 IST.",
    "notes_limitations": "CSS relocates in-bar seg-labels below the bar and stacks reward under risk; does not switch paintPriceRuler into JS belowLabel() mode (would need rebuild). Drawer ruler unchanged. Remaining TODAY overlaps are unrelated (More/▾, RS/1d, etc.).",
  },
  {
    "id": "attr-satmaps-signal-wave1-ep-hover-dom-20260928-001",
    "model": "SatCodes / Grok Bot (executor subagent)",
    "host_tool": "Grok Bot / Cursor agent harness",
    "identity_basis": "session_declared",
    "identity_source": "user_query Model: SatCodes / Grok Bot; executor subagent on sat10ic",
    "wave": "signal-brutalism-v1",
    "deliverable": "DOM-exercise filled-EP chip hover and record invert to paper on ink per newsprint/hero.css.",
    "role": "executor",
    "scope": "Verification only; no product code change for this ID (CSS already present from glyph slice).",
    "files": [
      "SatMaps/tools/sb_followup_ruler_ep.cjs",
      "SatMaps/views/audit/_map_probe/ep_hover.png",
      "SatMaps/views/audit/_map_probe/followup_ruler_ep.json",
      "SatMaps/design/HANDOFF_SIGNAL_WAVE1_GLYPHS_2026-09-28.md",
      "SatMaps/TASKS.md",
    ],
    "status": "done",
    "verification_status": "verified",
    "verification": "Real pointer hover on CMLL .chip-glyph-ep (9 EP chips on Map). Rest: epBg rgb(31,59,255) epColor paper on chip paper. Hover: chipBg rgb(18,18,18), epBg rgb(255,253,247), epColor rgb(18,18,18). Pass.",
    "notes_limitations": "Closes the gap left in attr-satmaps-signal-wave1-20260927-002 notes (blue-glyph hover was exercised; filled-EP was stylesheet-only until this probe).",
  },
]
with LOG.open("a", encoding="utf-8") as f:
  for r in records:
    if r["id"] in existing:
      print("skip dup", r["id"])
      continue
    f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("appended", r["id"])
