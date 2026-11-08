import sys
sys.path.insert(0, r"C:\Users\satta\Downloads\koreanguy\SatMaps\web\tools")
import special_sessions as SS
print("registry", SS.sync_registry())
print("freshness", SS.stamp_freshness())
