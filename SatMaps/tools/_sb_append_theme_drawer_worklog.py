from pathlib import Path
import json

HERE = Path(".")
LOG = HERE / "design" / "MODEL_WORK_LOG.jsonl"
rec = {
    "id": "attr-satmaps-signal-wave1-theme-drawer-20260928-001",
    "model": "SatCodes / Grok Bot (executor subagent)",
    "host_tool": "Grok Bot / Cursor agent harness",
    "identity_basis": "session_declared",
    "identity_source": "user_query Continue SatMaps on sat10ic; executor subagent",
    "wave": "signal-brutalism-v1",
    "deliverable": (
        "§6.2 Theme drawer small multiples (§5.17 clickable theme analytics drawer): "
        "RS strip 1D–63D, member-return dot strip, theme-scoped participation waffles, "
        "setup-family stacked bar, leaders/laggards slope, parent-sector RRG tail when present; "
        "seasonality heat-ring omitted with row-83 note (not in payload as shadow). "
        "Wipe/stagger open; member dot → stock drawer with back-to-theme."
    ),
    "role": "executor",
    "scope": (
        "Preview visual only. Existing theme/member/RRG fields only — no invented ranks "
        "or seasonality. No §7.4, no GSAP CDN, no new/moved arrows. Cards/Flow parity; 11px floor."
    ),
    "files": [
        "SatMaps/ui/html/shell.html",
        "SatMaps/ui/js/app.js",
        "SatMaps/ui/css/hero.css",
        "SatMaps/tools/sb_verify_theme_drawer.cjs",
        "SatMaps/design/HANDOFF_SIGNAL_WAVE1_GLYPHS_2026-09-28.md",
        "SatMaps/TASKS.md",
        "SatMaps/market_map_preview_signal.html",
    ],
    "status": "complete",
    "verification_status": "verified",
    "verification": (
        "tools/sb_verify_theme_drawer.cjs cold-load PASS: opened Pharmaceuticals (n=128); "
        "title Healthcare › Pharmaceuticals; sections STRENGTH/PARTICIPATION/STRUCTURE/TIMING; "
        "rs cells 4; waffles 3 / won 194; dots 144; setup stack true; slope true; RRG true; "
        "seasonality omitted note true; minFont 11; consoleErrors []. "
        "Member dot → stock drawer (AAREYDRUGS) with back ‹ Pharmaceuticals; back restores theme drawer. "
        "Artifact market_map_preview_signal.html SHA256 "
        "725914E0284E085B4EBF83095A4A15C476188AA566CC8F04287405C4D251ED13 "
        "· 29,713,042 bytes · mtime 2026-09-28 08:04:56 IST. "
        "Shots views/audit/_map_probe/theme_drawer.png, theme_drawer_full.png."
    ),
    "notes_limitations": (
        "1) Seasonality month heat-ring (Lab row 83) omitted — no shadow seasonality in payload. "
        "2) Theme rank bump chart still blocked (no 1D/5D/1M/3M rank series). "
        "3) Rank spark in STRENGTH omitted for same data gap. "
        "4) Setup-family buckets map existing setups/planFamily/ipo into Breakout/Pullback/EP/IPO/Other "
        "(BASE_ON_BASE/HVC_RECLAIM → Breakout; MA_PULLBACK/MA_RECLAIM → Pullback). "
        "5) Slope uses c63% → selected-window % for top-5/bottom-3 by rs63Pctile (no historical RS pctile series). "
        "6) shell.html was recovered from preview after a bad insert+git-restore; modern structure restored."
    ),
}
existing = LOG.read_text(encoding="utf-8") if LOG.exists() else ""
if rec["id"] in existing:
    print("duplicate id — skip")
else:
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print("appended", rec["id"])
