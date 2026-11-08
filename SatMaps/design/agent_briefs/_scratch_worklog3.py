import json, datetime as dt
p = r"C:\Users\satta\Downloads\koreanguy\SatMaps\design\MODEL_WORK_LOG.jsonl"
rec = {
    "id": "attr-satmaps-special-session-20261108-001",
    "completed_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).isoformat(timespec="seconds"),
    "wave": "UX_OVERHAUL",
    "deliverable": "DATA_SPECIAL_SESSION_MUHURAT (partial): calendar design/data/special_sessions.json (2024-01-20 store-confirmed, 2026-11-08 owner-stated), web/tools/special_sessions.py lookup + freshness flag (special_session on 2026-11-08), registry special_session_volume_excluded UNTESTED, 5 tests pass. Not done: volume-window exclusion not wired into panel/features/footprint/monitor; 2016-2025 Muhurat dates not confirmable; UI honesty line out of scope. Report design/ux_overhaul/briefs/_DATA_SPECIAL_SESSION_report.md.",
    "role": "executor",
    "model": "claude-haiku-5-5",
    "host_tool": "claude-code",
    "identity_basis": "self_reported",
    "scope": "build",
    "status": "partial",
}
with open(p, "a", encoding="utf-8", newline="\n") as fh:
    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
print("appended", rec["id"])
