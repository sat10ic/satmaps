import io, os, re
p = 'market_map_2026-09-22.html'
s = io.open(p, encoding='utf-8', errors='replace').read()
marker = 'class SatMapsTVChart'
mi = s.index(marker)
open_tag = s.rindex('<script', 0, mi); open_end = s.index('>', open_tag)
close = s.index('</script>', mi)
block = s[open_end + 1:close]
tmp = os.path.join(os.environ['LOCALAPPDATA'], 'Temp')
out = os.path.join(tmp, 'satmaps_chart_tv_pre-rail.js')
io.open(out, 'w', encoding='utf-8', newline='\n').write(block.replace('\r\n', '\n'))
print('extracted', out, len(block), 'bytes')

# harness copy pointed at the extracted (pre-rail) chart_tv.js
h = io.open(os.path.join(tmp, 'satmaps_layer_smoke.js'), encoding='utf-8').read()
h2 = h.replace('const CHART = path.join(REPO, "ui/js/chart_tv.js");',
               'const CHART = path.join(REPO, "ui/js/chart_tv.js");\nconst CHART_OVERRIDE = process.env.SATMAPS_CHART || null;')
h2 = h2.replace('CHART_OVERRIDE', 'CHART_OVERRIDE')
# use the override in the read site
h2 = re.sub(r'(fs\.readFileSync\()CHART(\))', r'\1(CHART_OVERRIDE || CHART)\2', h2)
out_h = os.path.join(tmp, 'satmaps_layer_smoke_prerail.js')
io.open(out_h, 'w', encoding='utf-8', newline='\n').write(h2)
print('harness copy', out_h, 'override sites:', h2.count('CHART_OVERRIDE'))
