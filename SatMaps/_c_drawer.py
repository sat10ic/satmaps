root = r'C:\Users\satta\Downloads\koreanguy\SatMaps'
with open(root+'/ui/css/hero.css', encoding='utf-8') as f:
    lines = f.readlines()
for i, line in enumerate(lines, 1):
    if 'disc-clock' in line or 'multi-clock' in line:
        print('%d: %s' % (i, line.rstrip()[:140]))
# print the block
for i, line in enumerate(lines):
    if 'disc-clocks' in line and '{' in line:
        print(''.join(lines[i:i+40]))
        break
# also check where openDrawer sets d-reactor to find insert point
with open(root+'/ui/js/app.js', encoding='utf-8') as f:
    text = f.read()
idx = text.find('d-reactor')
# find openDrawer section around first few d-reactor in openDrawer
start = text.find('function openDrawer(')
chunk = text[start:start+6000]
print('--- d-reactor in openDrawer ---')
for line in chunk.splitlines():
    if 'reactor' in line.lower() or 'rvol' in line.lower() or 'drawer-chart' in line.lower() or 'hazards' in line.lower():
        print(line[:140])
