import sys, json, time
sys.path.insert(0, r"C:\Users\satta\Downloads\koreanguy\SatMaps\web\tools")
import market_state as M
t = time.time()
out = M.mood_blocks(sys.argv[1] if len(sys.argv) > 1 else "2026-11-06")
print(json.dumps(out, indent=1, default=str)[:3000])
print("seconds", round(time.time() - t, 1))
