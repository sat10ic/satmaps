"""Launch-blocker fixes from the 4-persona audit. Exact-anchor edits; failures reported."""
import io

fails, dones = [], []

def edit(path, pairs, label, must=1):
    s = io.open(path, encoding="utf-8").read()
    orig = s
    for old, new in pairs:
        if old not in s:
            fails.append(f"{label}: anchor missing: {old[:70]!r}")
            continue
        s = s.replace(old, new, must if must else 1)
    if s != orig:
        io.open(path, "w", encoding="utf-8", newline="\n").write(s)
        dones.append(label)
    else:
        fails.append(f"{label}: no change")

# ---------- A. COMPLIANCE: charter footer + de-verb labels + conditional rewrites ----------
edit("ui/html/shell.html", [
    ('</body>', '''  <footer id="compliance-footer">Analytics tool \u2014 not investment advice and not research. Not a SEBI-registered investment adviser or research analyst. Levels and percentages shown are computed observations from end-of-day public data, not recommendations.</footer>
</body>'''),
    ('<label class="st-field">Capital \u20b9<input type="number" id="inp-capital" value="150000" step="50000"></label>',
     '<label class="st-field">Capital \u20b9<input type="number" id="inp-capital" value="150000" step="50000"></label>'),
], "shell: compliance footer")

edit("ui/js/app.js", [
    # S4 calculator de-verbing
    ('<div class="s4-calc-title">Interactive Position Sizing Calculator (Capital & Risk Preserved)</div>',
     '<div class="s4-calc-title">Position-Sizing Math (your capital &amp; risk settings \u2014 arithmetic, not advice)</div>'),
    ('<div class="s4-plan-title">Tactical Trade Plan (Base Consolidation Defined)</div>',
     '<div class="s4-plan-title">Computed Base Levels (tight consolidation detected)</div>'),
    ('Shares to Buy', 'Qty at your risk setting'),
    ('>Buy Above<', '>Pivot<'),
    ('>Stop Below<', '>Base Low<'),
    ('>Target (2.5R)<', '>Target at 2.5R (computed)<'),
    ('>Action<', '>Data<'),
    # radar mojibake glyphs
    ('(ADTV \u2265 ?1Cr & No T2T)', '(ADTV \u2265 \u20b91Cr & No T2T)'),
    # hazard: young-listing null-ADTV must not print \u20b90.0Cr
    ('`<div class="hazard-alert liquidity">\u26a0\ufe0f <b>LOW LIQUIDITY (${r.adtvCr ? r.adtvCr.toFixed(1) : (r.t || 0).toFixed(1)} Cr)</b>: High impact cost and exit liquidity risk.</div>`',
     '`<div class="hazard-alert liquidity">\u26a0\ufe0f <b>LOW LIQUIDITY (${r.adtvCr !== null && r.adtvCr !== undefined ? r.adtvCr.toFixed(1) + " Cr 20-day ADTV" : "no 20-day ADTV yet \u2014 young listing"})</b>: High impact cost and exit liquidity risk.</div>`'),
    # U3 flip sentence: drop the imperative tail
    ('"Only {n} comparable flips in store \u2014 historically untested; size accordingly."',
     '"Only {n} comparable flips in store \u2014 base rate unavailable."'),
    # LAGGARDS canvas label de-verb
    ('"LAGGARDS (Avoid / Underperforming)"', '"LAGGARDS (underperforming)"'),
    # S3 empty-chart placeholder: user-facing copy
    ('Candles shipped for setup rows only (Payload v2 budget)',
     'Chart appears once this stock carries a published setup \u2014 levels above are still computed'),
], "app.js compliance+strings")

# "Keep position sizes small..." + "Reduce position size or tighten stop loss..." hazard rewrites (grep sources first)
s = io.open("build_theme_matrix.py", encoding="utf-8").read()
for probe in ("Keep position sizes small", "Reduce position size or tighten stop loss", "Buy pullbacks"):
    print(f"probe {probe!r}: {'builder' if probe in s else 'not in builder'}")
s2 = io.open("ui/js/app.js", encoding="utf-8").read()
for probe in ("Keep position sizes small", "Reduce position size or tighten stop loss", "Buy pullbacks", "Shares to Buy", "Buy Above", "Stop Below", "Tactical Trade Plan", "Payload v2 budget", "?1Cr"):
    print(f"probe {probe!r}: {'app.js' if probe in s2 else 'not in app.js'}")

# ---------- builder: friendly source label in chrome ----------
edit("build_theme_matrix.py", [
    ('source=html.escape(payload["source"]),',
     'source=html.escape(f"NSE end-of-day bhavcopy \u00b7 session {payload[\'session\']}"),'),
], "builder: friendly source chrome")

print("DONE:"); [print("  +", d) for d in dones]
print("FAILS:"); [print("  -", f) for f in fails] if fails else print("  (none)")
