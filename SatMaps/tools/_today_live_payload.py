#!/usr/bin/env python3
"""One-off driver: write TODAY's session payload into the live v1 store (design/prototype/rts_data.js).

Part of the guarded "today's desk" build (owner request 2026-09-21): the live store is replaced,
the desk is built, and the frozen store is restored afterwards from the backup in
design/build/replay/frozen_stores_20260918/. Session source of truth:
design/build/replay/frozen_2026-09-21_rebuilt.json (rebuilt by tools/_today_frozen_session.py from
history/snapshots/*.parquet through 2026-09-21).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

import build_rts_data as b  # noqa: E402

b.FROZEN = ROOT / "design" / "build" / "replay" / "frozen_2026-09-21_rebuilt.json"
b.SESSION = "2026-09-21"
b.DST = ROOT / "design" / "prototype" / "rts_data.js"

raise SystemExit(b.main())
