import json, re
p = "C:/Users/satta/Downloads/indian_ipo_base_operating_manual_llm_v2_source_faithful.json"
d = json.load(open(p, encoding="utf-8"))
print("top keys:", list(d.keys()) if isinstance(d, dict) else type(d))

def walk(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk(v, path + "/" + str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk(v, path + "[" + str(i) + "]")
    else:
        yield path, obj

texts = [(pth, v) for pth, v in walk(d) if isinstance(v, str)]
print("total strings:", len(texts))

# Find entry-technique / timeframe material
pats = ["75", "15-minute", "15 minute", "ORB", "PDH", "inside bar", "mini coil", "cheat", "left-side high", "expans"]
for pat in pats:
    hits = [(pth, v) for pth, v in texts if pat.lower() in v.lower()]
    print("=" * 20, pat, len(hits))
    for pth, v in hits[:8]:
        print("  ", pth[:110])
        print("     ", v[:260].replace("\n", " "))
