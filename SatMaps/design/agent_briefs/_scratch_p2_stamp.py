import sys, datetime as dt
sys.path.insert(0, r"C:\Users\satta\Downloads\koreanguy\SatMaps\web\tools")
import regime_dynamics as RD
import refresh_all as R
added = RD.sync_registry_p2()
print("registry added", len(added), added)
E = dt.date(2026, 11, 6)
R.stamp_step_output("market_state", "market_state.json", E, "20261106-151623-71ca95")
print("stamped market_state.json")
