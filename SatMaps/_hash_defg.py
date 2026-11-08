from pathlib import Path
import hashlib
p = Path(r"C:\Users\satta\Downloads\koreanguy\SatMaps\market_map_preview_signal.html")
data = p.read_bytes()
h = hashlib.sha256(data).hexdigest().upper()
text = data.decode("utf-8", "replace")
checks = [
  "paintMbiBullet", "today-t1-bullets", "mbi-bullet-fill", "today-t3-heat",
  "paintParticipationWaffles", "today-waffle-grid",
  "paintFreshnessTimeline", "dh-fresh-stale", "feed-freshness-timeline",
  "pulseSparkSvg(m.spark, 100, 14)", "slot >= 5) ? 2"
]
print("bytes", len(data))
print("SHA256", h)
for c in checks:
    print(f"  {c}: {text.count(c)}")
