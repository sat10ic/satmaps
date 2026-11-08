root = r'C:\Users\satta\Downloads\koreanguy\SatMaps'
with open(root+'/ui/html/shell.html', encoding='utf-8') as f:
    lines = f.readlines()
for i, line in enumerate(lines, 1):
    if 'd-reactor' in line or 'd-rvol' in line or 'id="d-' in line or 'drawer' in line.lower() and ('class=' in line or 'id=' in line):
        print('%d: %s' % (i, line.rstrip()[:140]))
