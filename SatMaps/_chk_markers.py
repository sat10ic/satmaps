from pathlib import Path
p = Path(r"C:\Users\satta\Downloads\koreanguy\SatMaps\market_map_preview_signal.html")
t = p.read_text(encoding="utf-8", errors="replace")
for c in ["chipPersistCells","fillVisibleChipDays","paintDrawerMultiClock","pulse-spark-col","paintMbiBullet","paintFreshnessTimeline","paintParticipationWaffles"]:
    print(c, t.count(c))
