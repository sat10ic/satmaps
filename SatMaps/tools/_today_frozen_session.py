#!/usr/bin/env python3
"""One-off driver: rebuild the V00A frozen session for TODAY (2026-09-21) from the snapshot store.

Uses the archived canonical builder (design/archive/v00a_astra_light_2026-09-19/tools/rebuild_v00a_session.py)
with its constants redirected: envelope in/out = design/build/replay/frozen_2026-09-21_rebuilt.json,
FINAL_SESSION = 2026-09-21, stores = SatMaps/history/*. It rebuilds the real 09-01..09-21 timeline and
each candidate's per-session replay rows; the prototype v00a_frozen_session.json (09-18) is NOT touched.

Then (separately) tools/_today_live_payload.py consumes the rebuilt file into design/prototype/rts_data.js.
"""
import importlib.util
import shutil
import sys
from pathlib import Path

SAT = Path(__file__).resolve().parents[1]
SRC = SAT / "design" / "archive" / "v00a_astra_light_2026-09-19" / "tools" / "rebuild_v00a_session.py"

spec = importlib.util.spec_from_file_location("rebuild_v00a_session", SRC)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

work = SAT / "design" / "build" / "replay" / "frozen_2026-09-21_rebuilt.json"
shutil.copy(
    SAT / "design" / "archive" / "v00a_astra_light_2026-09-19" / "prototype" / "v00a_frozen_session.json",
    work,
)

mod.ROOT = SAT
mod.SNAP = SAT / "history" / "snapshots"
mod.THEMES = SAT / "history" / "themes"
mod.OUT_DIR = SAT / "design" / "prototype"
mod.FROZEN_IN = work
mod.FINAL_SESSION = "2026-09-21"

raise SystemExit(mod.main())
