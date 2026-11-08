"""BananaPatterns A/B: their resolved RS vs our rs63Pctile on today's payload.
Quantifies the universe-definition gap: their RS = percentile of ~2,029 curated
rated names; ours = percentile of the full traded universe."""
import json
from pathlib import Path

html = Path("SatMaps/market_map_2026-09-18.html").read_text(encoding="utf-8")
i = html.find("const DATA = window.DATA = ")
start = i + len("const DATA = window.DATA = ")
depth = 0; j = start; instr = False; esc = False
while j < len(html):
    c = html[j]
    if instr:
        if esc: esc = False
        elif c == "\\": esc = True
        elif c == '"': instr = False
    else:
        if c == '"': instr = True
        elif c == "{": depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0: break
    j += 1
data = json.loads(html[start:j+1])
cols = data["rows"]["cols"]; idx = {c: k for k, c in enumerate(cols)}
ours = {r[idx["s"]]: {"rs": r[idx["rs63Pctile"]], "adtv": r[idx["adtvCr"]], "hist": r[idx["hist"]]}
        for r in data["rows"]["data"]}

theirs = {}
with open(r"C:\Users\satta\Downloads\Tradetm\bananapatterns-audit\fresh\stock_industry_map_resolved.csv", encoding="utf-8") as f:
    for r in csv.DictReader(f) if (csv := __import__("csv")) else []:
        if r["rs"]:
            theirs[r["sym"].upper()] = float(r["rs"])

both = [(s, theirs[s], ours[s]["rs"], ours[s]["adtv"], ours[s]["hist"]) for s in theirs if s in ours]
big_div = sorted(both, key=lambda x: -abs(x[1] - x[2]))[:6]
print(f"overlap: {len(both)} names")
print("biggest RS divergences (their percentile / ours / ADTV Cr / sessions):")
for s, tr, ou, ad, h in big_div:
    print(f"  {s:14} theirs={tr:5.1f}  ours={ou or 0:5.1f}  adtv={ad if ad else '—'}  hist={h}")
# direction check: are the divergences systematically THEIR-high/OUR-low (curated-universe effect)?
their_high_our_low = sum(1 for s, tr, ou, ad, h in big_div if tr - (ou or 0) > 30)
print(f"of top-6 divergences, theirs-high/ours-low: {their_high_our_low}")
