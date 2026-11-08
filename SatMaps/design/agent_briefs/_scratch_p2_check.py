import json
m = json.load(open(r"C:\Users\satta\Downloads\koreanguy\SatMaps\web\public\data\market_state.json", encoding="utf-8"))
print("session", m.get("session"))
for k in ("transitions", "absorption", "vol", "stop_trust"):
    print(k, json.dumps(m.get(k), ensure_ascii=False)[:500])
print("backdrop present", "backdrop" in m, "sentence", m.get("backdrop_sentence"))
print("market_context status", (m.get("market_context") or {}).get("status"))
