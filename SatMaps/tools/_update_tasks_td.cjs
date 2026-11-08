const fs = require("fs");
let tasks = fs.readFileSync("TASKS.md", "utf8");
const tasksEntry = "- [x] §6.2 Theme drawer small multiples (§5.17), 2026-09-28. Built clickable theme analytics drawer: card `.cardhead .row1` flag / Enter opens `#theme-drawer` (wipe + section stagger; reduced-motion snaps). Small multiples from existing fields only: RS strip 1D–63D (`medianRel*`), member-return dot strip (dispersion, click → stock), theme-scoped participation waffles (member `above20/50/200`), setup-family stacked bar, leaders/laggards slope (c63%→window% by `rs63Pctile`), parent-sector RRG tail when `DATA.rrg.sectors` matches. Seasonality month heat-ring **omitted** with Lab row 83 note (not in payload as shadow). Member → stock drawer with `‹ Theme` back. Cold-load `tools/sb_verify_theme_drawer.cjs` PASS: Pharmaceuticals n=128, rs 4, waffles 3, dots 144, stack/slope/rrg true, minFont 11, console [], nav backRestored. Shots `views/audit/_map_probe/theme_drawer.png`, `theme_drawer_full.png`. Artifact SHA256 `725914E0284E085B4EBF83095A4A15C476188AA566CC8F04287405C4D251ED13` · 29,713,042 bytes · mtime 2026-09-28 08:04:56 IST. Attribution-ID: attr-satmaps-signal-wave1-theme-drawer-20260928-001.\n\n";
if (!tasks.includes("attr-satmaps-signal-wave1-theme-drawer-20260928-001")) {
  if (tasks.startsWith("# SatMaps task record\r\n\r\n")) {
    tasks = "# SatMaps task record\r\n\r\n" + tasksEntry + tasks.slice("# SatMaps task record\r\n\r\n".length);
  } else if (tasks.startsWith("# SatMaps task record\n\n")) {
    tasks = "# SatMaps task record\n\n" + tasksEntry + tasks.slice("# SatMaps task record\n\n".length);
  } else {
    tasks = tasksEntry + tasks;
  }
  fs.writeFileSync("TASKS.md", tasks);
  console.log("TASKS updated");
} else console.log("TASKS already has entry");
