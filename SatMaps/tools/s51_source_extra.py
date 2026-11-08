import json
p = "C:/Users/satta/Downloads/indian_ipo_base_operating_manual_llm_v2_source_faithful.json"
d = json.load(open(p, encoding="utf-8"))
S3 = d["source_faithful_layer"]["S3"]
S4 = d["source_faithful_layer"]["S4"]
print(json.dumps(S3["semantic_extraction"]["concepts"][16], indent=1, ensure_ascii=False))
print("=====")
print(json.dumps(S3["semantic_extraction"]["example_index"][19], indent=1, ensure_ascii=False))
print("===== S4 raw concepts relevant")
for c in S4["semantic_extraction"]["concepts"]:
    t = c.get("topic", "")
    if any(k in t.lower() for k in ["expansion", "momentum", "rmultiple", "r-multiple", "de-risking", "failure", "bear", "distorted", "visual"]):
        print(json.dumps(c, indent=1, ensure_ascii=False)[:1200])
        print("---")
