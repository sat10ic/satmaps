"""Scratch (S-08, 2026-09-29): WCAG ratio calculator for Night token candidates.
Read-only helper; the chosen values are applied in design/previews CSS."""


def lum(hexstr):
    h = hexstr.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    def f(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def ratio(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


NIGHT_BG = '#0E0E0E'
print('--- white text on candidate BLUE fills (need >= 4.5) ---')
for c in ('#4D6BFF', '#3D5BF0', '#2E4FDB', '#2A49D6', '#2743CC', '#2E4AD1', '#3148C9'):
    print(f'{c}: white {ratio("#FFFFFF", c):.3f}')

print('--- white text on candidate MINT fills (need >= 4.5) ---')
for c in ('#2EE59D', '#17B878', '#0E9C64', '#0E8A5B', '#0F7D52', '#117A54'):
    print(f'{c}: white {ratio("#FFFFFF", c):.3f}')

print('--- white text on candidate RED fills (need >= 4.5) ---')
for c in ('#FF4058', '#E02440', '#D01F3A', '#C8102E', '#C81E3C', '#CC1B36'):
    print(f'{c}: white {ratio("#FFFFFF", c):.3f}')

print('--- BLUE as TEXT on night bg (need >= 4.5) ---')
for c in ('#4D6BFF', '#5B77FF', '#6883FF', '#7A92FF', '#8FA2FF'):
    print(f'{c}: on {NIGHT_BG} {ratio(c, NIGHT_BG):.3f}')

print('--- mint / red / blue-on-bg as TEXT (alternative direction, need >= 4.5) ---')
for c in ('#2EE59D', '#3FE9A8'):
    print(f'{c}: on {NIGHT_BG} {ratio(c, NIGHT_BG):.3f}')
for c in ('#FF4058', '#FF6478'):
    print(f'{c}: on {NIGHT_BG} {ratio(c, NIGHT_BG):.3f}')
print(f'#FF4058: ink on it {ratio("#0E0E0E", "#FF4058"):.3f}')
print(f'#2EE59D: ink on it {ratio("#0E0E0E", "#2EE59D"):.3f}')
