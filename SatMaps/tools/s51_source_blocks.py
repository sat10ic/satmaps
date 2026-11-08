import json
p = "C:/Users/satta/Downloads/indian_ipo_base_operating_manual_llm_v2_source_faithful.json"
d = json.load(open(p, encoding="utf-8"))
out = []

def sect(title, obj):
    out.append("=" * 30 + " " + title)
    out.append(json.dumps(obj, indent=1, ensure_ascii=False))

S1 = d["source_faithful_layer"]["S1"]
S2 = d["source_faithful_layer"]["S2"]
S3 = d["source_faithful_layer"]["S3"]
S4 = d["source_faithful_layer"]["S4"]
S5 = d["source_faithful_layer"]["S5"]
NOL = d["normalized_operating_layer"]

sect("S1 page_text[4] key elements", S1["page_text"][4])
sect("S1 semantic sections[3]", S1["semantic_extraction"]["sections"][3])
sect("S1 semantic sections[13] entry techniques", S1["semantic_extraction"]["sections"][13])
sect("S3 concepts[4]", S3["semantic_extraction"]["concepts"][4])
sect("S3 concepts[5]", S3["semantic_extraction"]["concepts"][5])
sect("S3 concepts[8]", S3["semantic_extraction"]["concepts"][8])
sect("NOL decision_engine", NOL.get("decision_engine"))
sect("NOL core chain", NOL.get("core_operating_chain"))

open("C:/Users/satta/AppData/Local/Temp/s51_source_blocks.txt", "w", encoding="utf-8").write("\n".join(out))
print("written", len("\n".join(out)), "chars")
