import json, math, html, datetime as dt, sys
D = '/home/user/satmaps/SatMaps/web/public/data/'
m = json.load(open(D + 'cloud_market.json')); g = json.load(open(D + 'group_history.json'))
H = m['history']; n = len(H['date'])
dates = [dt.date.fromisoformat(x) for x in H['date']]; st = H['state']; br = H['breadth_50d_pct']
hi = H['new_52w_highs']; lo = H['new_52w_lows']; ex = H['explosive_days']
INK = '#121212'; MUT = '#6b6558'; HAIR = '#d8d2c4'; PAPER = '#fffdf7'; PAGE = '#f4f1ea'; BLUE = '#1f3bff'; UP = '#007a50'; DN = '#c8102e'; UPT = '#d4f0e0'; DNT = '#f8d0da'
def esc(s): return html.escape(str(s))
def fmt(d): return d.strftime('%-d %b')

# ---------------- comp 1: market cockpit ----------------
W = 1240; L = 64; R = 300; PW = W - L - R
def X(i): return L + PW * i / (n - 1)
o = []
o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} 560" width="{W}" font-family="Space Grotesk, Inter, system-ui, sans-serif">')
o.append(f'<rect width="{W}" height="560" fill="{PAPER}"/>')
# track A: breadth
A0, A1 = 30, 300
def Y(v): return A1 - (A1 - A0) * v / 100
# regime bands
i = 0
while i < n:
    j = i
    while j + 1 < n and st[j + 1] == st[i]: j += 1
    col = {'rising': UPT, 'falling': DNT}.get(st[i])
    if col: o.append(f'<rect x="{X(i) - PW / (n - 1) / 2:.1f}" y="{A0}" width="{PW * (j - i + 1) / (n - 1):.1f}" height="{A1 - A0}" fill="{col}"/>')
    i = j + 1
for v, lab in ((60, 'above 60: most stocks rising'), (40, 'below 40: most stocks falling')):
    o.append(f'<line x1="{L}" x2="{L + PW}" y1="{Y(v)}" y2="{Y(v)}" stroke="{INK}" stroke-width="1"/>')
    o.append(f'<text x="{L + PW - 8}" y="{Y(v) + (-6 if v == 60 else 14)}" font-size="11" fill="{INK}" text-anchor="end" stroke="{PAPER}" stroke-width="4" paint-order="stroke">{lab}</text>')
for v in (0, 20, 40, 60, 80, 100):
    o.append(f'<text x="{L - 8}" y="{Y(v) + 4}" font-size="11" fill="{MUT}" text-anchor="end">{v}</text>')
    if v not in (40, 60): o.append(f'<line x1="{L}" x2="{L + PW}" y1="{Y(v)}" y2="{Y(v)}" stroke="{HAIR}" stroke-width="1"/>')
pts = ' '.join(f'{X(k):.1f},{Y(br[k]):.1f}' for k in range(n))
o.append(f'<polyline points="{pts}" fill="none" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>')
# annotate extremes and today
imax = max(range(n), key=lambda k: br[k]); imin = min(range(n), key=lambda k: br[k])
for k, lab, dy in ((imax, f'peak {br[imax]:.0f} · {fmt(dates[imax])}', -10), (imin, f'low {br[imin]:.0f} · {fmt(dates[imin])}', 18)):
    o.append(f'<circle cx="{X(k):.1f}" cy="{Y(br[k]):.1f}" r="4" fill="{INK}" stroke="{PAPER}" stroke-width="2"/>')
    o.append(f'<text x="{X(k):.1f}" y="{Y(br[k]) + dy:.1f}" font-size="12" font-weight="600" fill="{INK}" text-anchor="middle">{lab}</text>')
o.append(f'<line x1="{X(n - 1):.1f}" x2="{X(n - 1):.1f}" y1="{A0}" y2="520" stroke="{BLUE}" stroke-width="1"/>')
o.append(f'<circle cx="{X(n - 1):.1f}" cy="{Y(br[-1]):.1f}" r="6" fill="{BLUE}" stroke="{PAPER}" stroke-width="2"/>')
# band labels for long spells
i = 0
while i < n:
    j = i
    while j + 1 < n and st[j + 1] == st[i]: j += 1
    if j - i + 1 >= 18 and st[i] != 'choppy':
        word = 'helping' if st[i] == 'rising' else 'hurting'
        o.append(f'<text x="{(X(i) + X(j)) / 2:.1f}" y="{A1 - 9}" font-size="11" font-weight="700" letter-spacing="1" fill="{UP if st[i] == "rising" else DN}" text-anchor="middle">{word.upper()} · {j - i + 1} DAYS</text>')
    i = j + 1
o.append(f'<text x="{L}" y="{A0 - 10}" font-size="12" font-weight="700" fill="{INK}">STOCKS IN AN UPTREND, OUT OF 100</text>')
# track B: highs minus lows
B0, B1 = 330, 420; mid = (B0 + B1) / 2; mx = sorted(hi + lo)[int(len(hi + lo) * 0.985)] or 1; hi = [min(x, mx) for x in hi]; lo = [min(x, mx) for x in lo]; HI_T, LO_T = H['new_52w_highs'][-1], H['new_52w_lows'][-1]
bw = max(1.5, PW / n - 1.2)
for k in range(n):
    if hi[k]: o.append(f'<rect x="{X(k) - bw / 2:.1f}" y="{mid - (mid - B0) * hi[k] / mx:.1f}" width="{bw:.1f}" height="{(mid - B0) * hi[k] / mx:.1f}" fill="{UP}"/>')
    if lo[k]: o.append(f'<rect x="{X(k) - bw / 2:.1f}" y="{mid:.1f}" width="{bw:.1f}" height="{(B1 - mid) * lo[k] / mx:.1f}" fill="{DN}"/>')
o.append(f'<line x1="{L}" x2="{L + PW}" y1="{mid}" y2="{mid}" stroke="{INK}" stroke-width="1"/>')
o.append(f'<text x="{L}" y="{B0 - 8}" font-size="12" font-weight="700" fill="{INK}">NEW YEARLY HIGHS (UP) AND LOWS (DOWN), EACH DAY</text>')
o.append(f'<text x="{L - 8}" y="{B0 + 10}" font-size="11" fill="{MUT}" text-anchor="end">{mx}+</text><text x="{L - 8}" y="{B1}" font-size="11" fill="{MUT}" text-anchor="end">{mx}+</text>')
# track C: explosive days
C0, C1 = 452, 500; mxe = max(ex) or 1
for k in range(n):
    if ex[k]: o.append(f'<rect x="{X(k) - bw / 2:.1f}" y="{C1 - (C1 - C0) * ex[k] / mxe:.1f}" width="{bw:.1f}" height="{(C1 - C0) * ex[k] / mxe:.1f}" fill="{INK}"/>')
o.append(f'<line x1="{L}" x2="{L + PW}" y1="{C1}" y2="{C1}" stroke="{INK}" stroke-width="1"/>')
o.append(f'<text x="{L}" y="{C0 - 8}" font-size="12" font-weight="700" fill="{INK}">STOCKS UP 10% OR MORE IN A DAY</text>')
o.append(f'<text x="{L - 8}" y="{C0 + 10}" font-size="11" fill="{MUT}" text-anchor="end">{mxe}</text>')
# x axis months
seen = set()
for k in range(n):
    key = (dates[k].year, dates[k].month)
    if key not in seen:
        seen.add(key)
        if k > 3: o.append(f'<line x1="{X(k):.1f}" x2="{X(k):.1f}" y1="{C1}" y2="{C1 + 6}" stroke="{INK}"/><text x="{X(k) + 3:.1f}" y="{C1 + 20}" font-size="11" fill="{MUT}">{dates[k].strftime("%b") + (" " + str(dates[k].year) if dates[k].month == 1 else "")}</text>')
# right rail: today
RX = L + PW + 36; t = m['today']; run = t['run']['sessions']
word = {'rising': 'HELPING', 'choppy': 'MIXED', 'falling': 'HURTING'}[t['state']]
o.append(f'<line x1="{RX - 18}" x2="{RX - 18}" y1="{A0}" y2="520" stroke="{INK}" stroke-width="2"/>')
o.append(f'<text x="{RX}" y="52" font-size="12" font-weight="700" fill="{BLUE}">TODAY · {fmt(dates[-1]).upper()}</text>')
o.append(f'<text x="{RX}" y="108" font-size="52" font-weight="700" fill="{INK}">{word}</text>')
o.append(f'<text x="{RX}" y="134" font-size="15" fill="{INK}">day {run} of this spell</text>')
o.append(f'<text x="{RX}" y="190" font-size="40" font-weight="700" fill="{INK}">{br[-1]:.0f}<tspan font-size="15" font-weight="400" fill="{MUT}"> of 100 in an uptrend</tspan></text>')
c5 = t['breadth_change_5_sessions_pts']; c20 = t['breadth_change_20_sessions_pts']
o.append(f'<text x="{RX}" y="216" font-size="14" fill="{UP if c20 > 0 else DN}" font-weight="600">{c20:+.0f} in a month<tspan fill="{MUT}" font-weight="400"> · {c5:+.0f} in a week</tspan></text>')
o.append(f'<text x="{RX}" y="372" font-size="28" font-weight="700" fill="{UP}">{HI_T}<tspan font-size="14" font-weight="400" fill="{MUT}"> new highs</tspan></text>')
o.append(f'<text x="{RX}" y="400" font-size="28" font-weight="700" fill="{DN}">{LO_T}<tspan font-size="14" font-weight="400" fill="{MUT}"> new lows</tspan></text>')
o.append(f'<text x="{RX}" y="490" font-size="28" font-weight="700" fill="{INK}">{ex[-1]}<tspan font-size="14" font-weight="400" fill="{MUT}"> up 10%+ today</tspan></text>')
o.append('</svg>')
svg1 = '\n'.join(o)

# ---------------- comp 2: money map (squarified treemap) ----------------
rows = g['levels']['industry']['rows']; S = g['stocks']
def stock_move(sym):
    s = S.get(sym) or {}
    for k in ('ret1_pct', 'move_1d_pct', 'ret_1d_pct', 'r1'):
        if k in s and s[k] is not None: return s[k]
    return None
items = []
for name, r in rows.items():
    lat = r.get('latest')
    if not lat: continue
    mv = [stock_move(s) for s in lat['members']]; mv = [x for x in mv if x is not None]
    if not mv or not lat.get('turnover_today_cr'): continue
    top = sorted(((stock_move(s), s) for s in lat['members'] if stock_move(s) is not None), reverse=True)
    items.append(dict(name=name, v=lat['turnover_today_cr'], move=sum(mv) / len(mv), up=sum(1 for x in mv if x > 0), nmem=len(mv), top=top))
items.sort(key=lambda a: -a['v'])
def squarify(items, x, y, w, h):
    out = []; items = list(items); total = sum(a['v'] for a in items)
    def worst(row, side, scale):
        s = sum(a['v'] for a in row) * scale
        return max(max(side * side * a['v'] * scale / (s * s), s * s / (side * side * a['v'] * scale)) for a in row)
    while items:
        scale = w * h / total; side = min(w, h); row = [items[0]]; k = 1
        while k < len(items) and worst(row + [items[k]], side, scale) <= worst(row, side, scale): row.append(items[k]); k += 1
        s = sum(a['v'] for a in row) * scale; thick = s / side; off = 0
        for a in row:
            ln = a['v'] * scale / thick
            out.append((a, x + off, y, ln, thick) if w >= h and False else ((a, x, y + off, thick, ln) if w >= h else (a, x + off, y, ln, thick))); off += ln
        if w >= h: x += thick; w -= thick
        else: y += thick; h -= thick
        total -= sum(a['v'] for a in row); items = items[k:]
    return out
TW, TH = 1240, 620
def colour(mv):
    a = max(-1, min(1, mv / 2.5)); base = (0, 122, 80) if a > 0 else (190, 30, 52); k = abs(a) ** 0.9 * 0.88
    n0 = (232, 227, 216); return '#%02x%02x%02x' % tuple(round(n0[i] + (base[i] - n0[i]) * k) for i in range(3)), k
p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {TW} {TH + 46}" width="{TW}" font-family="Space Grotesk, Inter, system-ui, sans-serif">', f'<rect width="{TW}" height="{TH + 46}" fill="{PAPER}"/>']
for a, x, y, w, h in squarify(items, 0, 0, TW, TH):
    col, k = colour(a['move']); fg = '#ffffff' if k > 0.55 else INK
    p.append(f'<rect x="{x + 1:.1f}" y="{y + 1:.1f}" width="{max(0, w - 2):.1f}" height="{max(0, h - 2):.1f}" fill="{col}"/>')
    fs = 15 if w > 170 and h > 90 else 12
    if w > 62 and h > 34:
        nm = a['name']; maxc = int((w - 14) / (fs * 0.56))
        words = nm.replace(' & ', ' & ').split(' '); lines = ['']
        for wd in words:
            if len(lines[-1]) + len(wd) + 1 <= maxc: lines[-1] = (lines[-1] + ' ' + wd).strip()
            else: lines.append(wd)
        lines = [l for l in lines if l][: max(1, int((h - 30) / (fs + 3)))]
        if all(len(l) <= maxc for l in lines):
            for q, l in enumerate(lines): p.append(f'<text x="{x + 9:.1f}" y="{y + 9 + fs + q * (fs + 3):.1f}" font-size="{fs}" font-weight="700" fill="{fg}">{esc(l)}</text>')
            yy = y + 9 + fs + len(lines) * (fs + 3)
            p.append(f'<text x="{x + 9:.1f}" y="{yy + 4:.1f}" font-size="{fs + 5}" font-weight="700" fill="{fg}">{a["move"]:+.1f}%</text>')
            if w > 170 and h > 150:
                p.append(f'<text x="{x + 9:.1f}" y="{yy + 26:.1f}" font-size="12" fill="{fg}" opacity="0.85">{a["up"]} of {a["nmem"]} stocks rose</text>')
                best = a['top'][0]; worst_ = a['top'][-1]
                p.append(f'<text x="{x + 9:.1f}" y="{y + h - 28:.1f}" font-size="12" fill="{fg}">▲ {esc(best[1])} {best[0]:+.1f}%</text>')
                p.append(f'<text x="{x + 9:.1f}" y="{y + h - 11:.1f}" font-size="12" fill="{fg}">▼ {esc(worst_[1])} {worst_[0]:+.1f}%</text>')
# legend scale
lx = TW - 330
for q in range(21):
    v = -2 + q * 0.2; p.append(f'<rect x="{lx + q * 12}" y="{TH + 16}" width="12" height="12" fill="{colour(v)[0]}"/>')
p.append(f'<text x="{lx - 8}" y="{TH + 27}" font-size="12" fill="{MUT}" text-anchor="end">fell 2% or more</text><text x="{lx + 21 * 12 + 8}" y="{TH + 27}" font-size="12" fill="{MUT}">rose 2%+</text>')
p.append(f'<text x="0" y="{TH + 27}" font-size="12" fill="{MUT}">Box size = money traded today · colour = the group\'s average move today</text></svg>')
svg2 = '\n'.join(p)
fell = sum(1 for a in items if a['move'] < 0); big = items[:12]; bestbig = max(big, key=lambda a: a['move']); worstbig = min(big, key=lambda a: a['move'])
sess = fmt(dates[-1])
page = f'''<!doctype html><meta charset="utf-8"><title>SatMaps picture comps v4</title>
<style>body{{margin:0;background:{PAGE};color:{INK};font-family:"Space Grotesk",Inter,system-ui,sans-serif}}main{{width:1240px;margin:0 auto;padding:36px 30px 60px}}
h1{{font-size:30px;line-height:1.15;margin:0 0 6px;letter-spacing:-.01em}}p.sub{{margin:0 0 16px;color:{MUT};font-size:15px}}
section{{background:{PAPER};border-top:3px solid {INK};padding:22px 0 8px;margin:0 0 44px}}.k{{font-size:12px;font-weight:700;letter-spacing:.08em;color:{BLUE};margin:0 0 8px}}</style>
<main>
<section id="c1"><p class="k">1 · IS THE MARKET HELPING OR HURTING?</p>
<h1>Mixed for {m['today']['run']['sessions']} days: {br[-1]:.0f} of 100 stocks are in an uptrend, up {m['today']['breadth_change_20_sessions_pts']:.0f} from a month ago</h1>
<p class="sub">One year of the market, day by day to {sess}. Green stretches helped buyers, red stretches hurt them. The blue line is today.</p>{svg1}</section>
<section id="c2"><p class="k">2 · WHERE DID THE MONEY GO TODAY?</p>
<h1>{fell} of {len(items)} groups fell on {sess}; among the big ones {esc(bestbig['name'])} held up best ({bestbig['move']:+.1f}%) and {esc(worstbig['name'])} was hit hardest ({worstbig['move']:+.1f}%)</h1>
<p class="sub">Every industry group as a box. Bigger box, more money traded today. Greener rose, redder fell.</p>{svg2}</section>
</main>'''
open(sys.argv[1], 'w').write(page); print('ok', len(items), n, list(S[list(S)[0]].keys()))
