#!/usr/bin/env python3
"""Scratch probe (read-only wrt frozen stores): rebuild the frozen 2026-09-21 payload WITH the staged
surveillance wiring active, to a TEMP path — proves the wiring runs and that `ineligible` lands for
cohort names that appear on the NSE ASM/ESM/GSM lists. Writes only design/build/replay/*.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

import build_rts_data as b  # noqa: E402

b.FROZEN = ROOT / "design" / "build" / "replay" / "frozen_2026-09-21_rebuilt.json"
b.SESSION = "2026-09-21"
b.DST = ROOT / "design" / "build" / "replay" / "surveillance_probe_rts_data.js"

raise SystemExit(b.main())
