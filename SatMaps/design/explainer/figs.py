# -*- coding: utf-8 -*-
"""Figure library for the SatMaps v2.6 explainer. SVG figures are returned as strings,
PNG figures are drawn with matplotlib into images/. Black ink on white."""
import os
from xml.sax.saxutils import escape

# ---------------------------------------------------------------- SVG DSL
def _t(x, y, s, fs=12, anchor="start", bold=False, fill="#000"):
    lines = str(s).split("\n")
    out = []
    for i, ln in enumerate(lines):
        yy = y + i * (fs + 3)
        out.append('<text x="%s" y="%s" font-size="%s" text-anchor="%s" fill="%s"%s>%s</text>' % (
            x, yy, fs, anchor, fill, ' font-weight="bold"' if bold else "", escape(ln)))
    return "".join(out)

def T(x, y, s, fs=12, anchor="start", bold=False):
    return _t(x, y, s, fs, anchor, bold)

def R(x, y, w, h, s="", fill="#fff", fs=12, bold=False, dash=False, stroke="#000", sw=1.2, ta="middle"):
    rect = '<rect x="%s" y="%s" width="%s" height="%s" fill="%s" stroke="%s" stroke-width="%s"%s/>' % (
        x, y, w, h, fill, stroke, sw, ' stroke-dasharray="5,3"' if dash else "")
    if not s:
        return rect
    import textwrap
    maxc = max(int((w - 10) / (fs * 0.56)), 6)
    wrapped = []
    for ln in str(s).split("\n"):
        wrapped.extend(textwrap.wrap(ln, maxc) or [""])
    s = "\n".join(wrapped)
    n = len(wrapped)
    ty = y + h / 2 - (n - 1) * (fs + 3) / 2 + fs * 0.35
    tx = x + w / 2 if ta == "middle" else x + 6
    return rect + _t(tx, ty, s, fs, "middle" if ta == "middle" else "start", bold)

def A(x1, y1, x2, y2, dash=False, sw=1.4):
    return '<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#000" stroke-width="%s" marker-end="url(#ah)"%s/>' % (
        x1, y1, x2, y2, sw, ' stroke-dasharray="5,3"' if dash else "")

def L(x1, y1, x2, y2, dash=False, sw=1.2, stroke="#000"):
    return '<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="%s"%s/>' % (
        x1, y1, x2, y2, stroke, sw, ' stroke-dasharray="4,3"' if dash else "")

def C(cx, cy, r, fill="#000", stroke="#000"):
    return '<circle cx="%s" cy="%s" r="%s" fill="%s" stroke="%s" stroke-width="1"/>' % (cx, cy, r, fill, stroke)

def P(pts, fill="none", sw=1.6, dash=False):
    return '<polyline points="%s" fill="%s" stroke="#000" stroke-width="%s"%s/>' % (
        " ".join("%s,%s" % p for p in pts), fill, sw, ' stroke-dasharray="5,3"' if dash else "")

def S(w, h, label, *els):
    head = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" '
            'aria-label="%s" font-family="Helvetica, Arial, sans-serif" style="max-width:100%%;height:auto;background:#fff">'
            '<defs><marker id="ah" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">'
            '<path d="M0,0 L8,4 L0,8 z" fill="#000"/></marker></defs>' % (w, h, w, h, escape(label, {'"': "&quot;"})))
    return head + "".join(els) + "</svg>"

G1, G2, G3 = "#f2f2f2", "#d9d9d9", "#bfbfbf"

# ---------------------------------------------------------------- SVG figures
def f_polymorph():
    e = [R(20, 20, 200, 50, "One stock\n(its character)", G1), R(20, 100, 200, 50, "One market\n(its mood)", G1),
         R(270, 55, 160, 60, "SatMaps\nstate machine", G2, bold=True)]
    e += [A(220, 45, 270, 75), A(220, 125, 270, 95)]
    e += [R(490, 10, 190, 40, "Sunny: press winners", G1), R(490, 65, 190, 40, "Bumpy: be picky, half size", G1),
          R(490, 120, 190, 40, "Stormy: pilot size or cash", G1)]
    e += [A(430, 75, 490, 30), A(430, 85, 490, 85), A(430, 95, 490, 140)]
    e += [T(20, 185, "Same interface, different behaviour. That is what 'polymorphic' means here.", 12)]
    return S(700, 200, "A stock and a market mood go into the state machine; three different behaviours come out", *e)

def f_l0l7():
    names = ["L0\nworld\nmoney", "L1\nIndia\nmacro", "L2\nbig-fund\nflows", "L3\nbreadth\nmood", "L4\nsector\nstate", "L5\nwho owns\nthe stock", "L6\nthe\npattern", "L7\nhow to\nexecute"]
    e = []
    for i, n in enumerate(names):
        x = 15 + i * 84
        e.append(R(x, 40, 76, 78, n, G1 if i < 4 else G2, fs=11))
    e.append(T(15, 25, "Market-wide layers", 12, bold=True))
    e.append(T(15 + 4 * 84, 25, "Stock-specific layers", 12, bold=True))
    e.append(L(15 + 4 * 84 - 4, 20, 15 + 4 * 84 - 4, 125, dash=True))
    e.append(T(15, 150, "A candidate row carries all eight as a one-line sentence: 'World calm, nerves calm, funds buying,", 11))
    e.append(T(15, 165, "market choppy-recovering, capital goods leading, foreign holding rising, pattern: cheat entry'.", 11))
    return S(700, 180, "Eight state layers L0 to L7 from world to execution", *e)

def f_ladder():
    e = []
    steps = [("1  Manas Arora", "survive: size by risk, EOD routine"), ("2  Umang Garg", "read the crowd: breadth + news bursts"),
             ("3  Sakata/Homma + Dalton", "read the auction: multi-day buyer/seller tug"), ("4  Chhirag Kedia", "read the behaviour: nested patterns, IPO bases")]
    for i, (a, b) in enumerate(steps):
        x, y = 20 + i * 40, 150 - i * 40
        e.append(R(x, y, 330, 36, "", G1 if i % 2 == 0 else G2))
        e.append(T(x + 8, y + 15, a, 12, bold=True))
        e.append(T(x + 8, y + 29, b, 11))
    e.append(A(500, 200, 530, 30))
    e.append(T(430, 14, "more context, more judgement", 11))
    e.append(T(20, 215, "All four share one risk base class: never lose more than the planned amount.", 11))
    return S(620, 225, "A four-step ladder from mechanical survival to behavioural synthesis", *e)

def f_survival():
    data = [("1% risk", 45), ("2% risk", 18), ("5% risk", 6)]
    e = [L(70, 20, 70, 150), L(70, 150, 420, 150), T(10, 18, "trades survived", 11)]
    for i, (n, v) in enumerate(data):
        h = v * 2.6
        x = 100 + i * 110
        e.append(R(x, 150 - h, 70, h, "", G2 if i else G1))
        e.append(T(x + 35, 144 - h, str(v) + ("+" if v == 45 else ""), 13, "middle", True))
        e.append(T(x + 35, 168, n, 12, "middle"))
    e.append(T(250, 185, "Spec figures: 40% win rate, 1:2 reward-to-risk (Fast & Fortunate student data)", 11, "middle"))
    return S(500, 200, "Bars: trades before a critical drawdown at 1, 2 and 5 percent risk: 45 plus, 18 and 6", *e)

def f_sizing_formula():
    e = [L(40, 40, 400, 40, sw=2), T(410, 44, "entry price (example 100)", 11),
         L(40, 130, 400, 130, dash=True, sw=2), T(410, 134, "stop-loss price (example 95)", 11),
         A(210, 42, 210, 128), T(222, 90, "risk per share = 5", 12),
         R(40, 160, 360, 36, "shares = floor( rupees you accept to lose / risk per share )\n= floor( 5,000 / 5 ) = 1,000", G1, fs=12)]
    return S(660, 210, "Entry above stop; the gap is risk per share; shares equal accepted loss divided by that gap", *e)

def f_sanpo():
    cs = [(60, 60, 150, 70, 140, "Day 1\nbig up bar", 150), (150, 128, 95, 125, 100, "Day 2", 60), (240, 122, 90, 118, 96, "Day 3", 45),
          (330, 120, 92, 116, 98, "Day 4", 40), (420, 55, 160, 62, 145, "Day 5\ncontinues", 140)]
    e = [L(40, 190, 520, 190)]
    for (x, hi, lo, top, bot, lab, vol) in [(60, 48, 175, 55, 170, "Day 1\nbig up bar", 150), (150, 85, 130, 90, 125, "Day 2", 55), (240, 88, 132, 92, 128, "Day 3", 45),
                                           (330, 90, 134, 94, 130, "Day 4", 40), (420, 40, 120, 45, 112, "Day 5\nbreaks out", 140)]:
        e.append(L(x + 14, hi, x + 14, lo))
        e.append(R(x, top, 28, bot - top, "", G2 if lab.startswith("Day 1") or lab.startswith("Day 5") else "#fff"))
        e.append(R(x, 290 - vol * 0.6, 28, vol * 0.6, "", G3 if vol > 100 else "#fff"))
        e.append(T(x + 14, 305, lab.split("\n")[0], 11, "middle"))
    e.append(T(8, 100, "price", 11))
    e.append(T(8, 240, "volume", 10)); e.append(T(8, 252, "+ delivery", 10))
    e.append(T(120, 20, "Rest days stay inside Day 1's range; volume AND delivery must shrink on days 2-4.", 11))
    return S(560, 320, "San-po: a big up day, three small quiet days with less volume, then a breakout day on renewed volume", *e)

def f_tpo():
    e = []
    labels = "ABCDEFGHIJKLM"
    for i, c in enumerate(labels):
        x = 30 + i * 48
        e.append(R(x, 60, 46, 36, c, G2 if c in "AB" else "#fff", fs=13, bold=c in "AB"))
    e.append(T(30, 52, "09:15", 10)); e.append(T(30 + 12 * 48, 52, "15:15", 10))
    e.append(L(30, 112, 30 + 2 * 48 - 2, 112, sw=3)); e.append(T(30, 128, "Initial Balance (A+B)", 11)); e.append(T(30, 142, "09:15-10:15", 10))
    e.append(R(30 + 6 * 48, 112, 3 * 48 - 2, 22, "G H I: lunch lull", fs=10))
    e.append(R(30 + 9 * 48, 112, 4 * 48 - 2, 22, "J K L M: closing", fs=10))
    e.append(T(30, 170, "Thirteen 30-minute periods across the 375-minute NSE session. The first hour sets the 'opening range';", 11))
    e.append(T(30, 185, "later moves are judged against it (extension, tails, one-timeframing).", 11))
    return S(700, 200, "Thirteen half-hour periods A to M from 09:15 to 15:30 with the Initial Balance marked", *e)

def f_mother_child():
    e = [R(10, 10, 640, 150, "", "#fff", dash=True), T(20, 28, "Mother: multi-month pattern (early VCP or cup and handle)", 12, bold=True),
         R(60, 50, 520, 90, "", G1), T(70, 66, "Intermediate base: 4-to-8 week consolidation / Darvas box", 12, bold=True),
         R(250, 80, 160, 50, "", G2), T(260, 96, "Child: inside bar (WIB)", 12, bold=True), T(260, 112, "at right-side pivot", 11),
         T(260, 126, "= early entry, tiny stop", 11),
         T(10, 185, "Score = f(mother stage, middle base, child trigger). A child alone is just a pause.", 12)]
    return S(660, 200, "A child trigger nested inside a middle base nested inside a mother pattern", *e)

def f_depth():
    e = [L(60, 20, 60, 160), L(60, 160, 640, 160), T(5, 18, "base depth", 11), T(540, 178, "time spent in base", 11)]
    e += [L(60, 60, 640, 60, dash=True), T(66, 56, "40%: too deep for normal breakouts -> Bottom Carving", 11)]
    e += [L(60, 120, 640, 120, dash=True), T(66, 116, "10%: below this a pause is fine; above it, need shrinking pullbacks T1 > T2 > T3", 11)]
    e += [T(66, 145, "tight and short = shallow-narrow flavour", 11), T(66, 80, "deep and long = deep-wide or carving", 11)]
    return S(660, 190, "Depth thresholds: 10 percent and 40 percent", *e)

def f_ipo5():
    rows = [("1  Flag / J-curve", "fast, soon after listing", "strong demand soaks up profit-taking"), ("2  Shallow-narrow", "7-21 days, depth 10-20%", "tight, quick base"),
            ("3  Shallow-wide", "3-8+ weeks, depth < 20-25%", "moving averages catch up"), ("4  Deep-wide", "2-9 months, 20-35%", "needs a handle or Cheat area"),
            ("5  Bottom carving", "multi-quarter, > 40%", "no capital until repaired")]
    e = [T(20, 20, "Class", 12, bold=True), T(200, 20, "Shape", 12, bold=True), T(400, 20, "What it means", 12, bold=True), L(15, 26, 690, 26)]
    for i, (a, b, c) in enumerate(rows):
        y = 48 + i * 30
        e.append(T(20, y, a, 12)); e.append(T(200, y, b, 12)); e.append(T(400, y, c, 12))
    return S(700, 200, "Five IPO base classes by depth and duration", *e)

def f_ticket():
    e = [R(20, 30, 300, 110, "", "#fff"), T(30, 24, "Same 1,000 shares traded", 12, bold=True), T(30, 50, "Retail herd: 100 trades x 10 shares", 12)]
    for i in range(20):
        e.append(C(40 + (i % 10) * 28, 75 + (i // 10) * 22, 7, G3))
    e += [R(360, 30, 300, 110, "", "#fff"), T(370, 50, "Big buyer: 4 trades x 250 shares", 12)]
    for i in range(4):
        e.append(C(400 + i * 60, 95, 22, "#000"))
    e.append(T(20, 170, "Ticket size = shares traded / number of trades. A jump versus its own 20-day norm (Ticket_Z >= 1.5) hints at big tickets.", 11))
    return S(700, 185, "Many small circles versus a few big circles for the same volume", *e)

def f_acc_dist():
    e = [R(240, 10, 220, 40, "Volume > its 30-day average?", G2),
         R(40, 90, 200, 50, "No: ordinary day,\nnothing logged", G1), A(300, 50, 150, 90),
         R(300, 80, 360, 50, "Yes: look at delivery % and the close", G2), A(400, 50, 440, 80),
         R(260, 165, 200, 60, "ACCUMULATION day\ndelivery >= 50%, closes up,\nclose in top half of range", G1, fs=11), A(400, 130, 360, 165),
         R(480, 165, 200, 60, "DISTRIBUTION day\nfalls > 2% on high delivery, or\nrises on < 30% delivery", G1, fs=11), A(560, 130, 580, 165)]
    return S(700, 240, "Decision tree for accumulation and distribution days", *e)

def f_stage():
    rows = [("Stage 1-2 base", 1.25), ("Stage 3 base", 0.75), ("Stage 4+ base", 0.0)]
    e = [T(150, 158, "conviction weight applied to the setup's score", 10), L(150, 10, 150, 130), T(150, 145, "0", 11, "middle"), T(150 + 100, 145, "1.0x", 11, "middle"), T(150 + 200, 145, "2.0x", 11, "middle")]
    for i, (n, v) in enumerate(rows):
        y = 25 + i * 35
        e.append(T(10, y + 18, n, 12)); e.append(R(150, y, max(v * 100, 2), 26, "", G2))
        e.append(T(150 + v * 100 + 8, y + 18, ("%.2fx conviction" % v) if v else "veto for breakouts", 12))
    return S(520, 172, "Conviction weights by base count: 1.25, 0.75, veto", *e)

def f_kalman_loop():
    e = [R(20, 32, 170, 66, "1 Predict\n(where should price be?)", G1), R(240, 32, 170, 66, "2 Compare\n(surprise = innovation)", G1),
         R(460, 32, 170, 66, "3 Update\n(small surprise: small move; big surprise: big move)", G1),
         A(190, 65, 240, 65), A(410, 65, 460, 65), A(545, 98, 545, 130), A(545, 130, 105, 130), A(105, 130, 105, 100),
         T(20, 20, "Each new bar goes around the loop", 12, bold=True),
         T(20, 165, "Outputs: level L (true price), slope T (velocity), uncertainty P (how sure it is).", 11),
         T(20, 180, "After a gap day (open vs prior close beyond 2.5 ATR) the filter restarts at the new close.", 11)]
    return S(660, 195, "Kalman loop of predict, compare, update", *e)

def f_router():
    cols = [("PERSISTENT (sunny)", "Hurst > 0.55\ncorrelation < 0.40\nPC1 < 35%\nVIX < 18\nNifty above 200-day\nand 21-EMA", "SVRO, 5R bases, spurts,\nPEAD, shallow-narrow IPOs,\nSan-po / 3-to-1", "full size ladder,\nhold to +2.5-4R"),
            ("TRANSITIONAL (bumpy)", "Hurst 0.45-0.55\ncorrelation 0.40-0.65\nVIX 18-24", "EP/PEAD (gap >= 5%, RVOL >= 3x),\nReg 30 drift, 5-MA launch pad,\nWIB in 4-8W mother", "throttle 0.5x-0.75x,\ntrim at +4R"),
            ("ANTI-PERSISTENT (stormy)", "Hurst < 0.45 or PC1 > 55%\nVIX >= 25\nNifty below 200-day", "Flush-and-Reclaim, Oops reversal,\nundercut and rally, deep-base cheat;\nplain breakouts OFF", "pilot 0.25x-0.50x\nor cash")]
    e = []
    for i, (a, b, c, d) in enumerate(cols):
        x = 10 + i * 228
        e += [R(x, 10, 218, 30, a, G2, fs=12, bold=True), R(x, 44, 218, 100, b, "#fff", fs=11), R(x, 148, 218, 62, c, G1, fs=10), R(x, 214, 218, 46, d, "#fff", fs=11)]
    e += [T(10, 280, "Rows: sensor readings  /  teachers and setups allowed  /  size and exit style", 11)]
    return S(700, 292, "Three-state router: persistent, transitional, anti-persistent with sensors, setups and sizing", *e)

def f_pca():
    import random
    rnd = random.Random(4)
    e = [T(20, 20, "Independent (PC1 share low)", 12, bold=True), T(360, 20, "Herd (PC1 share high)", 12, bold=True)]
    e += [R(10, 28, 320, 160, ""), R(350, 28, 320, 160, "")]
    for i in range(40):
        e.append(C(20 + rnd.random() * 300, 36 + rnd.random() * 144, 3.2, "#000"))
    for i in range(40):
        t = rnd.random()
        e.append(C(370 + t * 280, 170 - t * 130 + rnd.gauss(0, 7), 3.2, "#000"))
    e.append(T(14, 182, "across: stock A's daily move; up: stock B's daily move", 10))
    e.append(T(354, 182, "across: stock A's daily move; up: stock B's daily move", 10))
    e.append(T(10, 210, "Each dot is a stock's daily move. Scattered = stock-picking works. Along one line = everything moves together.", 11))
    e.append(T(10, 225, "PC1 share = share of all movement explained by that single 'market' direction (spec: > 55% is herd panic).", 11))
    return S(700, 238, "Scatter of independent stocks versus stocks along one line", *e)

def f_cap25():
    e = [R(20, 20, 400, 40, "Account equity = 100%", G1), R(20, 80, 100, 40, "25%", G2, bold=True), T(130, 105, "<- biggest single position allowed (notional)", 12),
         T(20, 150, "Position size = the SMALLEST of: risk-based shares, 25% of equity / price, 5% of daily traded volume", 12),
         T(20, 168, "Tight stops would otherwise inflate share counts into hidden leverage; the cap prevents that.", 11)]
    return S(660, 185, "A quarter-of-account cap on any single position", *e)

def f_day():
    rows = [("18:00-21:30", "EOD deep research", "Python scores the universe; PDF reader runs; plan with 1-3 names"),
            ("09:00-09:30", "Pre-open + opening drive", "Zero live AI. Gap veto, volume pace, fire orders at 09:30"),
            ("09:30-15:15", "Headless watch", "Locked watchlist; trims, trails, -2R day lock, size halving"),
            ("15:15-15:35", "Close + hygiene", "Closing VWAP lift, MA checks, cancel stale orders, fill audit")]
    e = []
    for i, (a, b, c) in enumerate(rows):
        x = 10 + i * 172
        e += [R(x, 10, 164, 28, a, G2, fs=11, bold=True), R(x, 42, 164, 36, b, G1, fs=11, bold=True), R(x, 82, 164, 82, c, "#fff", fs=10)]
    e += [T(10, 190, "Phase names are the spec's; the AI role is largest at night and zero during market open.", 11)]
    return S(700, 200, "Four phases of the operator's day", *e)

def f_neff():
    e = [T(10, 18, "Six trades that overlap in time share the same market mood", 12, bold=True)]
    for i in range(6):
        e.append(R(20 + i * 40, 30 + i * 18, 170, 12, "", G2))
    e += [T(10, 160, "N = 6 trades, but they overlap, so they are not 6 independent tests.", 11),
          T(10, 176, "N_eff = N x (1 - rho1) / (1 + rho1), where rho1 = how much each trade resembles the previous one.", 11),
          T(10, 192, "Example: N = 100, rho1 = 0.3 gives N_eff = 100 x 0.7 / 1.3 = about 54.", 11)]
    return S(660, 205, "Overlapping bars show trades sharing the same conditions", *e)

def f_sprints():
    rows = [("1 Exits", "r3_exit_variants.py"), ("2 Entry grading", "funnel_graded.py"), ("3 Regime axes", "regime_dynamics + garch"), ("4 Presence + Reg 30", "footprint + reg30 drift"), ("5 Sizing profiles", "run_r3_chop_suite.py")]
    e = []
    for i, (a, b) in enumerate(rows):
        x = 10 + i * 136
        e += [R(x, 20, 126, 40, a, G2 if i == 0 else G1, bold=True, fs=12), T(x + 63, 80, b, 9, "middle")]
        if i: e.append(A(x - 10, 40, x, 40))
    e.append(T(10, 115, "One variable at a time, so any gain can be credited to exactly one change.", 12))
    return S(700, 130, "Five sprints in a row, each changing one variable", *e)

def f_screens():
    pg = [("1 Flow", "market mood,\nbig-fund flows"), ("2 Funnel", "graded top-15,\nteacher lanes"), ("3 Workbench", "one stock,\nplan before 09:15"), ("4 Sentinel", "09:15-09:30 live,\npositions"), ("5 Lab", "forward-paper judge,\nFriday audit")]
    e = []
    for i, (a, b) in enumerate(pg):
        x = 10 + i * 136
        e += [R(x, 15, 126, 100, "", G1), T(x + 63, 38, a, 13, "middle", True), T(x + 63, 62, b.split("\n")[0], 10, "middle"), T(x + 63, 76, b.split("\n")[1], 10, "middle")]
    e += [T(10, 140, "Evening: pages 1, 2, 3.  Morning: page 4.  Weekend/Friday: page 5.", 12)]
    return S(700, 155, "Five screens in order of the operator's day", *e)

def f_fourarm():
    e = []
    arms = [("Arm 0", "Matched random control\n(dart-throwing monkey)"), ("Arm 1", "Keyword regex baseline\n(no AI)"), ("Arm 2", "LLM reads the PDF,\nbuy at first fillable day"), ("Arm 3", "LLM + what the chart\ndid after the news")]
    for i, (a, b) in enumerate(arms):
        x = 10 + i * 172
        e += [R(x, 20, 160, 28, a, G2, bold=True), R(x, 52, 160, 52, b, G1, fs=11)]
        if i: e.append(A(x - 12, 78, x, 78))
    e += [T(10, 135, "Pass = top-fifth net CAAR (day t_fill to +20) >= +4% after 1.5-2% costs, t_adj >= 2.0, q <= 0.10,", 11),
          T(10, 150, "and at least half the signals actually buyable (not locked at the circuit limit).", 11)]
    return S(700, 165, "Four ablation arms of the Reg 30 study", *e)

def f_exits():
    rows = [("CHOP_HARVEST_1R_BE", "sell 1/3 at +1R, stop to cost, trim at 2 ADR stretch, exit on 10-EMA close"),
            ("PRYZBY_LUK_R55 / R81", "stop to cost only at +1.5R (chop) / +2.5R; trim 15%; exit after 2 closes under respected MA (R81 adds: and below prior low)"),
            ("MANAS_DUAL_TRAIL_20_10_5", "20MA close trail + 3-bar swing emergency stop; 10MA after +30%; sell 60% on vertical climax, 40% rides 5MA"),
            ("SAKATA_CHHIRAG_DERISK_4R", "day-1 squat cut in chop/flush; sell 25% at +4R; original stop kept; 2 closes under 21-EMA exits")]
    e = []
    for i, (a, b) in enumerate(rows):
        y = 10 + i * 56
        import textwrap
        w1 = textwrap.wrap(b, 78)
        e += [R(10, y, 210, 46, a, G2, fs=11, bold=True), R(224, y, 466, 46, "", "#fff")]
        e += [T(232, y + 20 + 14 * k, ln, 10) for k, ln in enumerate(w1[:2])]
    return S(700, 240, "Five exit variants compared in the exit tournament", *e)

def f_wf():
    e = [R(10, 20, 150, 50, "History study\n(ranks ideas)", G1), A(160, 45, 210, 45), R(210, 20, 170, 50, "Freeze rules\nbefore 09:15 IST", G1), A(380, 45, 430, 45),
         R(430, 20, 160, 50, "Forward paper vs\nrandom control", G1), A(510, 70, 510, 105), R(400, 105, 290, 50, "BH-FDR q <= 0.10 + enough N_eff:\nonly then a lane is promoted", G2, bold=True)]
    e.append(T(10, 185, "No rule gets a hard REJECTED stamp from history alone; the forward test is the judge.", 12))
    return S(700, 200, "Pipeline: history ranks, frozen forward paper judges", *e)

# ---------------------------------------------------------------- registry
SVG = {k[2:]: v for k, v in globals().items() if k.startswith("f_")}

# ---------------------------------------------------------------- PNG figures
def make_pngs(outdir):
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(outdir, exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": "white", "axes.facecolor": "white"})
    names = []

    def save(fig, name):
        fig.tight_layout()
        fig.savefig(os.path.join(outdir, name + ".png"), dpi=100)
        plt.close(fig)
        names.append(name)

    # cliff vs graded
    x = np.linspace(80, 100, 200)
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    ax.step(x, (x >= 90).astype(float), where="post", color="k", lw=2, label="rigid checklist: pass / fail")
    ax.plot(x, np.clip((x - 80) / 20, 0, 1), color="k", lw=2, ls="--", label="graded score: slides smoothly")
    ax.axvline(89.2, color="grey", lw=1); ax.text(89.3, 0.1, "RS 89.2: thrown\nout by the cliff", fontsize=9)
    ax.set_xlabel("relative-strength rating of a stock (example)"); ax.set_ylabel("score the stock earns (0 to 1)"); ax.legend(frameon=False, loc="upper left")
    save(fig, "cliff_vs_graded")

    # kernels
    fig, axs = plt.subplots(1, 3, figsize=(8.6, 2.8))
    xs = np.linspace(0, 10, 200)
    axs[0].plot(xs, np.clip((xs - 3) / 4, 0, 1), "k", lw=2); axs[0].set_title("ramp up\n(more is better)")
    axs[1].plot(xs, np.clip((8 - xs) / 4, 0, 1), "k", lw=2); axs[1].set_title("ramp down\n(less is better)")
    def trap(v, a, b, c, d):
        return np.where((v <= a) | (v >= d), 0, np.where((v >= b) & (v <= c), 1, np.where(v < b, (v - a) / (b - a), (d - v) / (d - c))))
    axs[2].plot(xs, trap(xs, 1, 4, 6, 9), "k", lw=2); axs[2].set_title("inverted-U trapezoid\n(too little and too much both fail)")
    for a in axs:
        a.set_xlabel("measured value"); a.set_ylim(-0.05, 1.1)
    axs[0].set_ylabel("score (0 to 1)")
    save(fig, "kernels")

    # delivery z
    rng = np.random.default_rng(3)
    d = rng.normal(100, 12, 30); d[-1] = 100 + 2.4 * 12
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    ax.bar(range(30), d, color=["0.45" if i < 29 else "k" for i in range(30)])
    ax.axhline(d[:20].mean() + 2 * d[:20].std(), color="k", ls="--"); ax.text(0, d[:20].mean() + 2 * d[:20].std() + 2, "own average + 2 standard deviations (Deliv_Z = 2)", fontsize=9)
    ax.set_xlabel("trading day (example data)"); ax.set_ylabel("shares taken into demat accounts"); ax.set_ylim(60, 150)
    save(fig, "delivery_z")

    # volume factor staircase
    vf = [1.05, 1.30, 1.70, 1.85, 2.10, 1.45]
    fig, ax = plt.subplots(figsize=(6.2, 3.0))
    ax.step(range(6), vf, where="mid", color="k", lw=2); ax.axhline(1, color="grey", ls=":")
    ax.set_xticks(range(6)); ax.set_xticklabels(list("ABCDEF")); ax.set_xlabel("half-hour period of the day (09:15 onward)"); ax.set_ylabel("volume vs same period's 7-day average")
    ax.text(0.1, 2.0, "example from the spec: a staircase,\nnot one spike", fontsize=9)
    save(fig, "staircase")

    # dvwap
    t = np.arange(120)
    price = 100 + 8 * np.sin(t / 25) + np.cumsum(rng.normal(0, 0.4, 120)) * 0.3
    dv = 100 + 3 * np.sin(t / 25)
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    ax.plot(t, price, "k", lw=1.5, label="price"); ax.axhline(price.mean() - 1, color="k", ls="--", label="DVWAP120: average price paid by delivery buyers")
    ax.fill_between(t, price.mean() - 1 - 5, price.mean() - 1 + 4, color="0.88", label="zone -5% to +4% around it (stealth-accumulation zone)")
    ax.set_xlabel("last 120 trading sessions (illustration)"); ax.set_ylabel("price"); ax.legend(frameon=False, fontsize=8, loc="lower left")
    save(fig, "dvwap120")

    # kalman
    n = 80
    true = np.concatenate([np.linspace(100, 120, 40), np.linspace(120, 124, 40) + 12])
    obs = true + rng.normal(0, 2.0, n)
    def kf(obs, reset_at=None):
        L, T_ = obs[0], 0.0; P = np.eye(2) * 10; out = []
        F = np.array([[1, 1], [0, 1]]); H = np.array([[1, 0]]); Q = np.diag([0.3, 0.01]); Rn = 4.0
        for i, z in enumerate(obs):
            x = np.array([L, T_])
            if reset_at is not None and i == reset_at:
                x = np.array([z, 0.0]); P = np.eye(2) * 10
            x = F @ x; P = F @ P @ F.T + Q
            K = P @ H.T / (H @ P @ H.T + Rn); x = x + (K * (z - H @ x)).ravel(); P = (np.eye(2) - K @ H) @ P
            L, T_ = x; out.append(L)
        return np.array(out)
    fig, ax = plt.subplots(figsize=(6.6, 3.2))
    ax.plot(obs, color="0.6", lw=1, label="daily closes (noisy)")
    ax.plot(kf(obs), "k--", lw=1.5, label="Kalman without gap reset: lags after the gap")
    ax.plot(kf(obs, 40), "k", lw=2, label="Kalman with gap reset at the gap day")
    ax.axvline(40, color="grey", ls=":"); ax.text(41, 103, "earnings gap day", fontsize=9)
    ax.set_xlabel("trading day (illustration)"); ax.set_ylabel("price"); ax.legend(frameon=False, fontsize=8, loc="upper left")
    save(fig, "kalman_gap")

    # hurst paths
    fig, axs = plt.subplots(1, 3, figsize=(8.6, 2.6), sharey=False)
    k = 120
    e = rng.normal(0, 1, k)
    pers = np.zeros(k); s = 0
    for i in range(k):
        s = 0.75 * s + e[i]; pers[i] = s
    pers = np.cumsum(pers) * 0.3
    rw = np.cumsum(e)
    anti = np.zeros(k); p = 0
    for i in range(k):
        p = p - 0.6 * p + e[i]; anti[i] = p
    for a, y, ttl in zip(axs, [pers, rw, anti], ["H > 0.55: sticks\n(trend continues)", "H about 0.5: random walk", "H < 0.45: snaps back\n(mean-reverting)"]):
        a.plot(y, "k", lw=1.2); a.set_title(ttl, fontsize=9); a.set_xlabel("time")
    for a in axs:
        a.set_ylabel("log price (illustration)")
    save(fig, "hurst_paths")

    # hurst loglog
    tau = np.arange(2, 21)
    fig, ax = plt.subplots(figsize=(5.6, 3.0))
    for H, lab, ls in [(0.65, "H = 0.65 (steeper: persistent)", "-"), (0.5, "H = 0.5 (random)", "--"), (0.35, "H = 0.35 (flatter: snaps back)", ":")]:
        ax.plot(np.log(tau), 2 * H * np.log(tau), "k", ls=ls, lw=2, label=lab)
    ax.set_xlabel("ln(lag in days), lag 2 to 20"); ax.set_ylabel("ln(variance of price change)"); ax.legend(frameon=False, fontsize=8)
    save(fig, "hurst_loglog")

    # garch
    nn = 200
    sig = np.zeros(nn); sig[0] = 1.0; eps = rng.normal(0, 1, nn)
    ret = np.zeros(nn)
    for i in range(1, nn):
        sig[i] = np.sqrt(0.05 + 0.1 * ret[i - 1] ** 2 + 0.85 * sig[i - 1] ** 2) if i < 120 else np.sqrt(0.01 + 0.03 * ret[i - 1] ** 2 + 0.9 * sig[i - 1] ** 2) * (0.985 if i < 170 else 1.0)
        ret[i] = sig[i] * eps[i]
    fig, ax = plt.subplots(figsize=(6.6, 3.0))
    ax.plot(np.abs(ret), color="0.7", lw=1, label="size of daily move")
    ax.plot(sig, "k", lw=2, label="GARCH conditional volatility (the spring)")
    ax.axvspan(150, 200, color="0.9"); ax.text(152, ax.get_ylim()[1] * 0.85, "swings calming:\ncoiled spring\n(VCP dry-up)", fontsize=9)
    ax.set_xlabel("trading day (illustration)"); ax.set_ylabel("daily move size"); ax.legend(frameon=False, fontsize=8, loc="upper left")
    save(fig, "garch_spring")

    # volatility drag: 20 flips +50 / -40
    fig, axs = plt.subplots(1, 2, figsize=(8.4, 3.0))
    flips = np.arange(0, 21)
    ens = 100 * (1.05) ** flips
    axs[0].plot(flips, ens, "k", lw=2, label="average over 1,000 traders: +5% a flip")
    typical = 100 * (1.5 * 0.6) ** (flips / 2)
    axs[0].plot(flips, typical, "k--", lw=2, label="the one trader who lives it: 1.5 then 0.6...")
    axs[0].set_xlabel("number of flips (+50% or -40%)"); axs[0].set_ylabel("account value (start 100)"); axs[0].legend(frameon=False, fontsize=7)
    axs[0].text(10, 40, "after 20 flips: 34.9", fontsize=8)
    r = np.linspace(0, 2, 100)
    axs[1].plot(r, r * 0.10 - r ** 2 * 0.04 / 2 * 5, "k", lw=2)
    axs[1].set_xlabel("leverage L (how much you press)"); axs[1].set_ylabel("long-run growth G(L)"); axs[1].set_title("growth peaks, then falls", fontsize=9)
    save(fig, "vol_drag")

    # sizing profiles bars
    prof = [("ULTRA_HIGH\n(owner primary)", 2.0, 12.0, 8), ("STANDARD_1PCT", 1.0, 6.0, 6), ("SHADOW_0_5PCT", 0.5, 5.0, 10)]
    fig, axs = plt.subplots(1, 3, figsize=(8.4, 3.0))
    for j, (ttl, idx) in enumerate([("risk per trade (%)", 1), ("max open heat (%)", 2), ("max positions", 3)]):
        axs[j].bar(range(3), [p[idx] for p in prof], color=["k", "0.5", "0.8"]); axs[j].set_title(ttl, fontsize=9)
        axs[j].set_xticks(range(3)); axs[j].set_xticklabels(["ULTRA\nHIGH", "STANDARD\n1PCT", "SHADOW\n0.5PCT"], fontsize=7)
        for i, p in enumerate(prof):
            axs[j].text(i, p[idx], str(p[idx]), ha="center", va="bottom", fontsize=8)
    axs[0].set_ylabel("value")
    save(fig, "sizing_profiles")

    # derisk x
    m = np.array([1, 2, 3, 4])
    fig, ax = plt.subplots(figsize=(5.6, 3.0))
    ax.bar(m, 100 / (m + 1), color="0.6")
    for a, b in zip(m, 100 / (m + 1)):
        ax.text(a, b + 1, "%.0f%%" % b, ha="center")
    ax.set_xlabel("gain reached, in R (multiples of the planned risk)"); ax.set_ylabel("share of position to sell (%)")
    ax.set_xticks(m)
    save(fig, "derisk_x")

    # BH staircase
    pv = np.sort(np.array([0.001, 0.004, 0.012, 0.03, 0.045, 0.08, 0.2, 0.35, 0.6, 0.9]))
    m_ = len(pv); q = 0.10
    fig, ax = plt.subplots(figsize=(5.8, 3.0))
    ax.plot(range(1, m_ + 1), pv, "ko", label="your 10 test p-values (example), sorted")
    ax.plot(range(1, m_ + 1), np.arange(1, m_ + 1) / m_ * q, "k--", label="BH line: rank / total x q")
    ax.set_xlabel("rank of the test (1 = most impressive)"); ax.set_ylabel("p-value (chance it is luck)"); ax.legend(frameon=False, fontsize=8)
    save(fig, "bh_fdr")

    # survival-ish lanes: payoff vs win rate  (R multiples)
    fig, ax = plt.subplots(figsize=(5.6, 3.0))
    wr = np.linspace(0.2, 0.7, 50)
    for pay in (2.4, 5.0, 8.0):
        ax.plot(wr * 100, wr * pay - (1 - wr), "k", lw=1.6, ls={2.4: ":", 5.0: "--", 8.0: "-"}[pay], label="payoff %.1fx" % pay)
    ax.axhline(0, color="grey", lw=1)
    ax.set_xlabel("win rate (%)"); ax.set_ylabel("average result per trade (R)"); ax.legend(frameon=False, fontsize=8)
    save(fig, "payoff_vs_win")

    # sunny/bumpy/stormy size multipliers table plot
    states = ["Cold", "Neutral", "Hot"]
    fig, ax = plt.subplots(figsize=(6.6, 3.0))
    w = 0.25
    data = {"Type I": [0, 0.75, 1.0], "Type II": [0.5, 1.0, 1.5], "Type III": [0.5, 1.5, 2.0]}
    for i, (k, v) in enumerate(data.items()):
        ax.bar(np.arange(3) + (i - 1) * w, v, w, color=["0.85", "0.55", "0.15"][i], label=k)
    ax.set_xticks(range(3)); ax.set_xticklabels(states); ax.set_xlabel("operator state (your recent results)"); ax.set_ylabel("size multiplier in a persistent market")
    ax.legend(frameon=False, fontsize=8)
    save(fig, "size_matrix")
    return names
