#!/usr/bin/env python3
"""Font A/B preview generator: renders real SatMaps UI snippets in three variants.
A=current (Space Grotesk UI / IBM Plex mono), B=Ioskeley mono slots only, C=Ioskeley across.
Output: views/audit/fontpreview_20261004/ioskeley_preview.html (self-contained, offline)."""
import base64
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FD = os.path.join(REPO, "ui", "fonts")
OUT = os.path.join(REPO, "views", "audit", "fontpreview_20261004")
os.makedirs(OUT, exist_ok=True)


def b64(name):
    with open(os.path.join(FD, name), "rb") as fh:
        return base64.b64encode(fh.read()).decode("ascii")


faces = [
    ("Space Grotesk", 400, "space-grotesk-latin-400-normal.woff2"),
    ("Space Grotesk", 700, "space-grotesk-latin-700-normal.woff2"),
    ("IBM Plex Mono", 400, "ibm-plex-mono-latin-400-normal.woff2"),
    ("IBM Plex Mono", 700, "ibm-plex-mono-latin-700-normal.woff2"),
    ("Ioskeley Mono", 400, "ioskeley-mono-latin-400-normal.woff2"),
    ("Ioskeley Mono", 500, "ioskeley-mono-latin-500-normal.woff2"),
    ("Ioskeley Mono", 700, "ioskeley-mono-latin-700-normal.woff2"),
]
ff = []
for fam, w, fn in faces:
    ff.append('@font-face{font-family:"%s";font-weight:%d;font-display:block;'
              'src:url(data:font/woff2;base64,%s) format("woff2")}' % (fam, w, b64(fn)))

VARIANTS = [
    ("A - current", '"Space Grotesk","Public Sans",sans-serif', '"IBM Plex Mono",monospace'),
    ("B - Ioskeley in mono slots", '"Space Grotesk","Public Sans",sans-serif', '"Ioskeley Mono",monospace'),
    ("C - Ioskeley across", '"Ioskeley Mono","Space Grotesk",sans-serif', '"Ioskeley Mono",monospace'),
]

COL = []
for label, ui, num in VARIANTS:
    COL.append(f'''
<section class="col" style="--ui:{ui}; --num2:{num}">
  <h2>{label}</h2>
  <div class="mast">SATMAPS <span class="mut">· 2026-10-01 · end-of-day</span></div>
  <div class="strip">
    <span class="k">REGIME</span><b class="num2">BEAR · 5 SESSIONS</b>
    <span class="k">NET BREADTH</span><b class="num2">-1,594 ▼</b>
    <span class="k">ABOVE 50 DMA</span><b class="num2">26.5%</b>
  </div>
  <div class="card">
    <div class="sym">KABRAEXTRU</div>
    <div class="pills"><i>EP</i><i>2D</i><i class="ok">3/3 evidenced</i></div>
    <div class="meta">&#8377;512.30 · +2.62% · ADR 2.18 · retest &#8377;500.00 · stop &#8377;470.00 · 230 shares · risk &#8377;2,774</div>
    <p class="body">This screen lists setups found today, in strength order. Select a name to open its plan.</p>
  </div>
  <table>
    <tr><th>Symbol</th><th>C63 %</th><th>Shortlist</th></tr>
    <tr><td>MOLBIO</td><td class="num2">120.5</td><td>Watch</td></tr>
    <tr><td>TBZ</td><td class="num2">2.0</td><td>Watch</td></tr>
    <tr><td>POLYMED</td><td class="num2">—</td><td>Watch</td></tr>
  </table>
  <p class="body">A match is not a trade instruction or tested performance. Open a name to review its detail; adding it uses the same shortlist as every other screen. 0123456789 &#8377;$% &amp; @ #</p>
</section>''')

html = '''<!DOCTYPE html><html><head><meta charset="utf-8"><title>Ioskeley preview</title>
<style>
''' + "\n".join(ff) + '''
body { background:#fffdf7; color:#1c1a15; margin:0; padding:18px; }
.wrap { display:flex; gap:14px; }
.col { flex:1; border:1px solid #c9c4b8; padding:12px; border-radius:6px; font-family:var(--ui); font-variant-ligatures:none; }
.col h2 { font-size:11px; letter-spacing:.05em; text-transform:uppercase; margin:0 0 8px; color:#8a1f1f; }
.mast { font-weight:700; font-size:20px; letter-spacing:.02em; }
.mut { font-weight:400; font-size:12px; color:#5c5c5c; }
.strip { display:flex; gap:10px; flex-wrap:wrap; margin:8px 0; font-size:11px; text-transform:uppercase; }
.strip .k { color:#5c5c5c; }
.strip b { font-family:var(--num2); font-variant-numeric:tabular-nums; }
.card { border:1px solid #c9c4b8; padding:8px; margin:8px 0; }
.sym { font-weight:700; font-size:16px; }
.pills i { font-style:normal; border:1px solid #c9c4b8; font-size:10px; padding:0 5px; margin-right:4px; font-family:var(--num2); }
.pills .ok { border-color:#1c6b3a; color:#1c6b3a; }
.meta { font-family:var(--num2); font-size:12px; margin:4px 0; }
.body { font-size:13px; line-height:1.5; color:#3a372f; }
table { border-collapse:collapse; width:100%; font-size:12px; margin:8px 0; }
th,td { text-align:left; border-top:1px solid #c9c4b8; padding:3px 8px 3px 0; }
th { border-top:2px solid #1c1a15; font-size:10px; letter-spacing:.04em; text-transform:uppercase; }
td.num2, th.num2 { text-align:right; font-family:var(--num2); font-variant-numeric:tabular-nums; }
</style></head><body><div class="wrap">
''' + "\n".join(COL) + '''
</div></body></html>'''
open(os.path.join(OUT, "ioskeley_preview.html"), "w", encoding="utf-8", newline="\n").write(html)
print("written:", os.path.join(OUT, "ioskeley_preview.html"), os.path.getsize(os.path.join(OUT, "ioskeley_preview.html")), "bytes")
