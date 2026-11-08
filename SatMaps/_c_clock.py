root = r'C:\Users\satta\Downloads\koreanguy\SatMaps'
with open(root+'/ui/js/today.js', encoding='utf-8') as f:
    lines = f.readlines()
print('==== clockGlyph ====')
print(''.join(lines[360:410]))

# mbi day sample - search for "dayColour" near JSON in preview more carefully
prev = root + '/market_map_preview_signal.html'
needle = '"dayColour"'
with open(prev, 'r', encoding='utf-8', errors='ignore') as f:
    data = f.read(2*1024*1024)  # header area often has DATA
    # actually DATA is huge; search whole file in chunks
with open(prev, 'rb') as f:
    buf = b''
    while True:
        chunk = f.read(8*1024*1024)
        if not chunk:
            break
        hay = buf + chunk
        i = hay.find(b'"dayColour"')
        if i >= 0:
            start = max(0, i - 80)
            print(hay[start:i+400].decode('utf-8', 'replace'))
            break
        buf = chunk[-40:]
