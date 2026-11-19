/* Step 1 pictures (design v3 rev 2, section 4, step 1): year calendar, nested trend bars, flow ribbons, mirrored highs/lows, past spells. */
import type { ReactNode } from "react";
import { C, Figure, NotBuilt, day, lin, sgn, useHit, useWidth, type TableSpec } from "./kit";
import { marketWord } from "../words";

export type MState = "rising" | "choppy" | "falling";
const TONE: Record<MState, string> = { rising: C.teal, choppy: C.grey, falling: C.amber };
const toneOf = (s: string | null) => (s && s in TONE ? TONE[s as MState] : C.greySoft);

/* ---------- year calendar: one square per trading day, weeks as columns (Mon..Fri rows), today ringed ---------- */
export interface CalDay { d: string; state: string | null; uptrend: number | null }
export function YearCalendar({ days, run, before }: { days: CalDay[]; run: { state: string; sessions: number }; before?: ReactNode }) {
  const hit = useHit();
  const today = days[days.length - 1];
  /* weekday row (Mon=0..Fri=4; a weekend special session sits in Friday's row); a new column at each Monday or a gap of 3+ days */
  const cells: { c: number; r: number; x: CalDay; i: number }[] = []; let col = 0, prev: Date | null = null;
  days.forEach((x, i) => {
    const dt = new Date(`${x.d}T00:00:00Z`), wd = Math.min(4, (dt.getUTCDay() + 6) % 7);
    if (prev) { const gap = (dt.getTime() - prev.getTime()) / 864e5; const pw = Math.min(4, (prev.getUTCDay() + 6) % 7); if (wd <= pw || gap >= 5) col++; }
    cells.push({ c: col, r: wd, x, i }); prev = dt;
  });
  const cols = col + 1;
  const months: { c: number; m: string }[] = []; cells.forEach((k) => { const m = k.x.d.slice(0, 7); if (!months.length || months[months.length - 1]!.m.slice(0, 7) !== m) months.push({ c: k.c, m: `${m}` }); });
  const counts = { rising: days.filter((x) => x.state === "rising").length, choppy: days.filter((x) => x.state === "choppy").length, falling: days.filter((x) => x.state === "falling").length };
  const w = marketWord(run.state);
  const title = `${w} for ${run.sessions} trading days; this year it was ${counts.choppy > counts.rising && counts.choppy > counts.falling ? "mostly mixed" : counts.rising >= counts.falling ? "mostly helping" : "mostly hurting"}`;
  const alt = `Calendar of the last ${days.length} trading days, ${day(days[0]!.d)} to ${day(today!.d)}: Helping on ${counts.rising} days, Mixed on ${counts.choppy}, Hurting on ${counts.falling}. Today ${day(today!.d)} is ${w}, ${run.sessions} days running.`;
  const table: TableSpec = { cols: ["Day", "Market", "Stocks in an uptrend, of 100"], rows: [...days].reverse().map((x) => [x.d, marketWord(x.state), x.uptrend == null ? "–" : x.uptrend.toFixed(1)]) };
  const MSHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  return (
    <Figure pic="year-calendar" title={title} how="One square per trading day, weeks left to right. Ring: today." alt={alt} table={table} before={before}
      values={{ days: days.length, helping: counts.rising, mixed: counts.choppy, hurting: counts.falling, today: today!.d, run: run.sessions }}>
      <div className="pc-cal-wrap">
        <div style={{ minWidth: 0 }}>
          <div className="pc-cal" style={{ gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))` }}>
            {cells.map((k) => <i key={k.x.d} className={`pc-in${k.i === days.length - 1 ? " is-today" : ""}`} data-d={k.x.d} data-state={k.x.state ?? ""} style={{ gridColumn: k.c + 1, gridRow: k.r + 1, background: toneOf(k.x.state), ["--i" as string]: k.i * 3 }} {...hit(`${day(k.x.d)}: ${marketWord(k.x.state)}${k.x.uptrend == null ? "" : `, ${Math.round(k.x.uptrend)} of 100 stocks in an uptrend`}`)} />)}
          </div>
          <div className="pc-months" style={{ gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))` }} aria-hidden="true">
            {months.filter((m, i) => i === 0 || m.c - months[i - 1]!.c >= 3).map((m) => <span key={m.m} style={{ gridColumn: `${m.c + 1} / span 3`, gridRow: 1, whiteSpace: "nowrap" }}>{MSHORT[Number(m.m.slice(5, 7)) - 1]}</span>)}
          </div>
          <div className="pc-keyrow" aria-hidden="true"><span><b style={{ background: C.teal }} />Helping</span><span><b style={{ background: C.grey }} />Mixed</span><span><b style={{ background: C.amber }} />Hurting</span></div>
        </div>
        <div className="pc-ptr" data-pc="pointer"><div className="pc-big" style={{ color: C.ink }}>{w}</div><div className="pc-big-sub">today, {day(today!.d)} · {run.sessions} days running</div></div>
      </div>
    </Figure>
  );
}

/* ---------- the market's year (redraw of 19 Nov 2026 from design/ux_overhaul/comps/v4/comp_market_year.png; the Step 1 hero) ----------
   One x position per trading day, three panels on that one axis:
     A  how many of 100 stocks are in an uptrend (a line), behind it the spells: teal tint = the market was helping, amber tint = hurting;
        the 60 and 40 lines that define those words; the year's peak and low named; today ringed at the right edge
     B  new yearly highs (up, teal) and new yearly lows (down, amber) each day
     C  stocks that had an explosive day (an upper circuit, or a close 10% or more up)
   and a rail that says today in words. Every mark carries its day and value (data-d / data-v) for tools/ux_overhaul/verify_steps_clean.cjs. */
export interface YearDay { d: string; state: string | null; uptrend: number | null; highs: number; lows: number; explosive: number }
export function MarketYear({ days, run, change, before }: { days: YearDay[]; run: { state: string; sessions: number }; change: { week: number | null; month: number | null }; before?: ReactNode }) {
  const hit = useHit(); const [ref, w] = useWidth(900);
  const n = days.length, today = days[n - 1], small = w < 560;
  if (!today || n < 2) return <NotBuilt pic="market-year" file="cloud_market.json" before={before} />;
  const L = small ? 26 : 32, R = small ? 10 : 122, PW = Math.max(60, w - L - R), X = (i: number) => L + (PW * i) / (n - 1), bw = Math.max(0.6, (PW / n) * 0.72);
  const HA = small ? 170 : 236, HB = small ? 64 : 84, HC = small ? 42 : 54, GAP = 30, TA = 6, TB = TA + HA + GAP, TC = TB + HB + GAP, H = TC + HC + 22;
  const YA = (v: number) => TA + HA - (HA * v) / 100;
  /* spells: runs of one state */
  const spells: { s: string; a: number; b: number }[] = []; days.forEach((x, i) => { const s = x.state ?? ""; const l = spells[spells.length - 1]; if (l && l.s === s) l.b = i; else spells.push({ s, a: i, b: i }); });
  const tinted = spells.filter((k) => k.s === "rising" || k.s === "falling");
  const longest = (s: string) => tinted.filter((k) => k.s === s).sort((p, q) => (q.b - q.a) - (p.b - p.a))[0];
  const ups = days.map((x, i) => ({ i, v: x.uptrend })).filter((x): x is { i: number; v: number } => x.v != null);
  const path = ups.map((k, j) => `${j ? "L" : "M"}${X(k.i).toFixed(1)},${YA(k.v).toFixed(1)}`).join("");
  const peak = ups.reduce((m, k) => (k.v > m.v ? k : m), ups[0]!), low = ups.reduce((m, k) => (k.v < m.v ? k : m), ups[0]!);
  /* the two bar panels are capped near the 97th percentile so one extreme day does not flatten the rest; a capped bar is drawn to the cap and the axis says "N+" */
  const capOf = (v: number[]) => { const a = [...v].sort((p, q) => p - q); return Math.max(1, a[Math.min(a.length - 1, Math.floor(a.length * 0.97))] ?? 1); };
  const hlMax = capOf(days.flatMap((x) => [x.highs, x.lows])), hlCapped = days.some((x) => x.highs > hlMax || x.lows > hlMax), zB = TB + HB / 2, kB = HB / 2 / hlMax;
  const exMax = capOf(days.map((x) => x.explosive)), exCapped = days.some((x) => x.explosive > exMax), kC = HC / exMax, cut = (v: number, m: number) => Math.min(v, m);
  const months: { i: number; m: number; y: string }[] = []; days.forEach((x, i) => { if (i === 0 || x.d.slice(0, 7) !== days[i - 1]!.d.slice(0, 7)) months.push({ i, m: Number(x.d.slice(5, 7)) - 1, y: x.d.slice(0, 4) }); });
  const MS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const counts = { rising: days.filter((x) => x.state === "rising").length, choppy: days.filter((x) => x.state === "choppy").length, falling: days.filter((x) => x.state === "falling").length };
  const word = marketWord(run.state), up = today.uptrend ?? 0, ch = change.month;
  const title = `Stocks in an uptrend: ${ch == null ? `${Math.round(up)} of 100 today` : Math.round(ch) === 0 ? "the same as a month ago" : `${ch > 0 ? "up" : "down"} ${Math.abs(Math.round(ch))} in a month`}; the year's range is ${Math.round(low.v)} (${day(days[low.i]!.d)}) to ${Math.round(peak.v)} (${day(days[peak.i]!.d)})`;
  const alt = `One year of the market, ${day(days[0]!.d)} to ${day(today.d)}, ${n} trading days: Helping on ${counts.rising} days, Mixed on ${counts.choppy}, Hurting on ${counts.falling}. Stocks in an uptrend peaked at ${Math.round(peak.v)} of 100 on ${day(days[peak.i]!.d)} and fell to ${Math.round(low.v)} on ${day(days[low.i]!.d)}; today ${Math.round(up)}. Today ${today.highs} stocks made a new yearly high and ${today.lows} a new yearly low; ${today.explosive} had an explosive day.`;
  const table: TableSpec = { cols: ["Day", "Market", "Stocks in an uptrend, of 100", "New yearly highs", "New yearly lows", "Explosive days"], rows: [...days].reverse().map((x) => [x.d, marketWord(x.state), x.uptrend == null ? "–" : x.uptrend.toFixed(1), x.highs, x.lows, x.explosive]) };
  const anchor = (i: number) => (X(i) > L + PW * 0.82 ? "end" : X(i) < L + PW * 0.12 ? "start" : "middle");
  return (
    <Figure pic="market-year" title={title} how="Line: stocks in an uptrend, of 100. Teal bands helped buyers, amber hurt. Ring: today." alt={alt} table={table} before={before}
      values={{ days: n, helping: counts.rising, mixed: counts.choppy, hurting: counts.falling, today: today.d, run: run.sessions, uptrend: up, highs: today.highs, lows: today.lows, explosive: today.explosive, peak: peak.v, peakday: days[peak.i]!.d, low: low.v, lowday: days[low.i]!.d, spells: tinted.length }}>
      <div className="my-wrap">
        <div ref={ref} style={{ minWidth: 0 }}>
          <svg width={w} height={H} viewBox={`0 0 ${w} ${H}`} aria-hidden="true">
            {/* A: spells behind the line */}
            {tinted.map((k) => <rect key={k.a} className="my-spell" data-state={k.s} data-from={days[k.a]!.d} data-to={days[k.b]!.d} data-n={k.b - k.a + 1} x={X(k.a) - PW / n / 2} width={Math.max(1, X(k.b) - X(k.a) + PW / n)} y={TA} height={HA} fill={k.s === "rising" ? C.tealSoft : C.amberSoft} />)}
            {[0, 20, 40, 60, 80, 100].map((t) => <g key={t}><line x1={L} x2={L + PW} y1={YA(t)} y2={YA(t)} stroke={t === 40 || t === 60 ? C.ink3 : C.line} strokeWidth={t === 40 || t === 60 ? 1 : 0.8} /><text className="pc-muted" x={L - 5} y={YA(t) + 4} textAnchor="end">{t}</text></g>)}
            {!small && <><text data-my="rule60" x={L + PW + 14} y={YA(60) + 4}>helping above 60</text><text data-my="rule40" x={L + PW + 14} y={YA(40) + 4}>hurting below 40</text></>}
            {(["rising", "falling"] as const).map((s) => { const k = longest(s); if (!k || X(k.b) - X(k.a) < (small ? 64 : 84)) return null;
              /* the spell's label sits at the foot of its band unless the "low" or "peak" label is there: then at the top, and if both are taken it is left out (the hover and table keep it) */
              const mx = (X(k.a) + X(k.b)) / 2, half = 62, clash = (px: number, py: number, end: boolean, yy: number) => Math.abs(py - yy) < 17 && (end ? px - 130 : px) < mx + half && (end ? px : px + 130) > mx - half;
              const lowEnd = X(low.i) > L + PW * 0.75, lowX = X(low.i) + (lowEnd ? -9 : 9), lowY = YA(low.v) + 4, pkY = Math.max(TA + 12, YA(peak.v) - 9), pkEnd = anchor(peak.i) === "end", pkX = anchor(peak.i) === "middle" ? X(peak.i) - 65 : X(peak.i);
              const at = [TA + HA - 7, TA + 14].find((yy) => !clash(lowX, lowY, lowEnd, yy) && !clash(pkX, pkY, pkEnd, yy)); if (at == null) return null;
              return <text key={s} className="my-halo pc-strong" data-my="longest" data-state={s} data-n={k.b - k.a + 1} x={mx} y={at} textAnchor="middle">{`${s === "rising" ? "helping" : "hurting"} · ${k.b - k.a + 1} days`}</text>; })}
            <path className="my-line" d={path} fill="none" stroke={C.ink} strokeWidth={1.75} strokeLinejoin="round" />
            <circle cx={X(peak.i)} cy={YA(peak.v)} r={3.5} fill={C.ink} /><text className="my-halo pc-strong" data-my="peak" x={X(peak.i)} y={Math.max(TA + 12, YA(peak.v) - 9)} textAnchor={anchor(peak.i)}>{`peak ${Math.round(peak.v)} · ${day(days[peak.i]!.d)}`}</text>
            <circle cx={X(low.i)} cy={YA(low.v)} r={3.5} fill={C.ink} /><text className="my-halo pc-strong" data-my="low" x={X(low.i) + (X(low.i) > L + PW * 0.75 ? -9 : 9)} y={YA(low.v) + 4} textAnchor={X(low.i) > L + PW * 0.75 ? "end" : "start"}>{`low ${Math.round(low.v)} · ${day(days[low.i]!.d)}`}</text>
            <line x1={X(n - 1)} x2={X(n - 1)} y1={TA} y2={TC + HC} stroke={C.ink} strokeWidth={1} strokeDasharray="2 3" />
            <circle className="my-today" cx={X(n - 1)} cy={YA(up)} r={5.5} fill={C.page} stroke={C.ink} strokeWidth={2.5} />
            {/* B: new yearly highs and lows */}
            <text className="pc-strong" x={L} y={TB - 8}>{small ? "New yearly highs (up) and lows (down)" : "New yearly highs (up) and lows (down), each day"}</text>
            {days.map((x, i) => <g key={x.d}>{x.highs > 0 && <rect className="my-hi" data-d={x.d} data-v={x.highs} x={X(i) - bw / 2} width={bw} y={zB - cut(x.highs, hlMax) * kB} height={cut(x.highs, hlMax) * kB} fill={C.teal} />}{x.lows > 0 && <rect className="my-lo" data-d={x.d} data-v={x.lows} x={X(i) - bw / 2} width={bw} y={zB} height={cut(x.lows, hlMax) * kB} fill={C.amber} />}</g>)}
            <line x1={L} x2={L + PW} y1={zB} y2={zB} stroke={C.ink3} strokeWidth={0.8} /><text className="pc-muted" data-my="hlcap" data-v={hlMax} x={L - 5} y={TB + 10} textAnchor="end">{`${hlMax}${hlCapped ? "+" : ""}`}</text><text className="pc-muted" x={L - 5} y={TB + HB} textAnchor="end">{`${hlMax}${hlCapped ? "+" : ""}`}</text>
            {/* C: explosive days */}
            <text className="pc-strong" x={L} y={TC - 8}>{small ? "Jumped 10% or hit the upper limit" : "Stocks that jumped 10% or hit the upper limit, each day"}</text>
            {days.map((x, i) => (x.explosive > 0 ? <rect key={x.d} className="my-ex" data-d={x.d} data-v={x.explosive} x={X(i) - bw / 2} width={bw} y={TC + HC - cut(x.explosive, exMax) * kC} height={cut(x.explosive, exMax) * kC} fill={C.ink2} /> : null))}
            <line x1={L} x2={L + PW} y1={TC + HC} y2={TC + HC} stroke={C.ink3} strokeWidth={0.8} /><text className="pc-muted" data-my="excap" data-v={exMax} x={L - 5} y={TC + 10} textAnchor="end">{`${exMax}${exCapped ? "+" : ""}`}</text>
            {(() => { /* a month's name is drawn only if it clears the one before it */ let edge = -1e9; return months.filter((m, j) => j > 0 && (!small || j % 2 === 0)).map((m) => { const t = m.m === 0 ? `Jan ${m.y}` : MS[m.m]!, half = t.length * 3.6 + 3; if (X(m.i) - half < edge) return null; edge = X(m.i) + half; return <text key={m.i} className="pc-muted" x={X(m.i)} y={H - 5} textAnchor="middle">{t}</text>; }); })()}
            {/* one hit column per day */}
            {days.map((x, i) => <rect key={x.d} className="my-hit" data-d={x.d} x={X(i) - PW / n / 2} width={PW / n} y={TA} height={TC + HC - TA} fill="transparent" {...hit(`${day(x.d)}: ${marketWord(x.state)}${x.uptrend == null ? "" : `, ${Math.round(x.uptrend)} of 100 in an uptrend`}; ${x.highs} new highs, ${x.lows} new lows; ${x.explosive} jumped`)} />)}
          </svg>
          <div className="pc-keyrow" aria-hidden="true"><span><b style={{ background: C.tealSoft }} />the market was helping</span><span><b style={{ background: C.amberSoft }} />hurting</span><span><b style={{ background: C.teal }} />new highs</span><span><b style={{ background: C.amber }} />new lows</span></div>
        </div>
        <div className="my-rail" data-pc="pointer">
          <div className="my-k">Today · {day(today.d)}</div>
          <div className="pc-big">{word}</div><div className="pc-big-sub">day {run.sessions} of this spell</div>
          <div className="my-stat"><b data-my="uptrend">{Math.round(up)}</b><span>of 100 in an uptrend</span></div>
          {(change.month != null || change.week != null) && <div className="my-sub" data-my="change">{change.month != null ? `${sgn(Math.round(change.month))} in a month` : ""}{change.month != null && change.week != null ? " · " : ""}{change.week != null ? `${sgn(Math.round(change.week))} in a week` : ""}</div>}
          <div className="my-stat is-s"><b data-my="highs">{today.highs}</b><span>new highs</span></div>
          <div className="my-stat is-s"><b data-my="lows">{today.lows}</b><span>new lows</span></div>
          <div className="my-stat is-s"><b data-my="explosive">{today.explosive}</b><span>jumped 10% or hit the limit</span></div>
        </div>
      </div>
    </Figure>
  );
}

/* ---------- nested trend bars: above the short (20-day), medium (50-day) and long (200-day) average, out of 100, inside one another ---------- */
export function NestedBars({ short, mid, long, before }: { short: number; mid: number; long: number; before?: ReactNode }) {
  const hit = useHit(); const [ref, W] = useWidth();
  const w = Math.max(280, W), pad = 8, x = lin(0, 100, pad, w - pad - 4), H = 132;
  const fresh = short > long + 5;
  const title = fresh ? `Strength is new: ${Math.round(short)} of 100 stocks are above their short trend, only ${Math.round(long)} above their long one` : short < long - 5 ? `Strength is fading: more stocks are above their long trend (${Math.round(long)}) than their short one (${Math.round(short)})` : `Short and long trends agree: about ${Math.round(mid)} of 100 stocks are above their averages`;
  const bars = [{ k: "long", label: "above the long trend (200 days)", v: long, h: 60, y: 20 }, { k: "mid", label: "above the medium trend (50 days)", v: mid, h: 36, y: 32 }, { k: "short", label: "above the short trend (20 days)", v: short, h: 14, y: 43 }];
  return (
    <Figure pic="nested-bars" title={title} how="Three bars inside one another, out of 100 stocks. Thin bar = short trend." alt={`Out of 100 actively traded stocks: ${short.toFixed(1)} above their 20-day average, ${mid.toFixed(1)} above their 50-day, ${long.toFixed(1)} above their 200-day.`}
      table={{ cols: ["Trend", "Stocks above it, of 100"], rows: bars.map((b) => [b.label, b.v.toFixed(1)]).reverse() }} before={before} values={{ short, mid, long }}>
      <div ref={ref}><svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
        <rect x={x(0)} y={20} width={x(100) - x(0)} height={60} fill={C.panel} />
        {bars.map((b, i) => <rect key={b.k} className="pc-in" style={{ ["--i" as string]: i * 180 }} data-k={b.k} data-v={b.v} x={x(0)} y={b.y} width={Math.max(0, x(b.v) - x(0))} height={b.h} fill={b.k === "short" ? C.teal : b.k === "mid" ? C.grey : C.greySoft} stroke={C.page} strokeWidth={2} {...hit(`${Math.round(b.v)} of 100 stocks ${b.label}`)} />)}
        {/* labels: the long bar's above it, the medium bar's under it, the short bar's at its end (the three never collide) */}
        {bars.map((b) => { const ty = b.k === "long" ? 14 : b.k === "mid" ? 94 : b.y + b.h / 2 + 4, inside = b.k === "short" && x(b.v) + 70 > w;
          return <text key={b.k} x={b.k === "short" ? (inside ? x(b.v) - 6 : x(b.v) + 6) : x(b.v)} y={ty} textAnchor={b.k === "short" ? (inside ? "end" : "start") : "end"} className={b.k === "short" ? "pc-strong" : ""} style={inside ? { fill: "var(--dc-on-solid)" } : undefined}>{Math.round(b.v)} {b.k === "long" ? "above long" : b.k === "mid" ? "above medium" : "above short"}</text>; })}
        <line x1={x(50)} x2={x(50)} y1={20} y2={84} stroke={C.ink3} strokeDasharray="2 3" />
        <text x={x(50)} y={110} textAnchor="middle" className="pc-muted">half the stocks</text>
        <text x={x(0)} y={110} className="pc-muted">0</text><text x={x(100)} y={110} textAnchor="end" className="pc-muted">100</text>
        {fresh ? <text x={x(short)} y={126} textAnchor="end" className="pc-ptr pc-strong" data-pc="pointer">strength is new: the short bar reaches furthest</text> : <text x={x(mid)} y={126} textAnchor="end" className="pc-ptr pc-strong" data-pc="pointer">today</text>}
      </svg></div>
    </Figure>
  );
}

/* ---------- flow ribbons: from today's state to the state five trading days later, thickness = how often ---------- */
export interface Flow { to: MState; count: number; p: number }
export function FlowRibbons({ from, flows, total, before }: { from: MState; flows: Flow[]; total: number; before?: ReactNode }) {
  const hit = useHit(); const [ref, W] = useWidth();
  const w = Math.max(300, W), H = 210, gap = 8, x0 = 96, x1 = w - 150, avail = H - 20 - gap * (flows.length - 1);
  const top = [...flows].sort((a, b) => b.count - a.count)[0]!;
  let y = 10; const right = flows.map((f) => { const h = (f.count / total) * avail; const r = { ...f, y, h }; y += h + gap; return r; });
  let ly = (H - avail) / 2; const left = right.map((r) => { const o = { ...r, ly }; ly += r.h; return o; });
  const title = `After a ${marketWord(from).toLowerCase()} day, the market was still ${marketWord(top.to).toLowerCase()} a week later ${Math.round(top.p * 100)} times in 100`;
  return (
    <Figure pic="flow-ribbons" title={title} how="Each band is how often the market went that way five trading days later." alt={`From ${total} past ${marketWord(from)} days, five trading days later: ${flows.map((f) => `${marketWord(f.to)} ${f.count} (${Math.round(f.p * 100)} of 100)`).join(", ")}.`}
      table={{ cols: ["A week later", "Times", "Of 100"], rows: flows.map((f) => [marketWord(f.to), f.count, Math.round(f.p * 100)]) }} before={before} values={{ total, ...Object.fromEntries(flows.map((f) => [f.to, f.count])) }}>
      <div ref={ref}><svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
        <rect x={x0 - 10} y={(H - avail) / 2} width={10} height={avail} fill={C.ink} />
        <text x={x0 - 16} y={H / 2 - 4} textAnchor="end" className="pc-strong">{marketWord(from)}</text><text x={x0 - 16} y={H / 2 + 12} textAnchor="end" className="pc-muted">today</text>
        {left.map((r, i) => { const hi = r.to === top.to; const c = `M${x0},${r.ly} C${(x0 + x1) / 2},${r.ly} ${(x0 + x1) / 2},${r.y} ${x1},${r.y} L${x1},${r.y + r.h} C${(x0 + x1) / 2},${r.y + r.h} ${(x0 + x1) / 2},${r.ly + r.h} ${x0},${r.ly + r.h} Z`;
          return <path key={r.to} d={c} className="pc-in" style={{ ["--i" as string]: i * 200 }} data-to={r.to} data-count={r.count} fill={hi ? C.teal : C.greySoft} fillOpacity={hi ? 0.55 : 1} stroke={C.page} strokeWidth={2} {...hit(`${marketWord(r.to)} a week later: ${r.count} of ${total} times (${Math.round(r.p * 100)} of 100)`)} />; })}
        {right.map((r) => <g key={r.to}><rect x={x1} y={r.y} width={8} height={Math.max(2, r.h)} fill={TONE[r.to]} />
          <text x={x1 + 14} y={r.y + r.h / 2 + 4} className={r.to === top.to ? "pc-strong" : ""}>{Math.round(r.p * 100)} of 100 {r.to === from ? "stayed" : "turned"} {marketWord(r.to).toLowerCase()}</text></g>)}
        <text x={x1} y={H} textAnchor="middle" className="pc-muted pc-ptr" data-pc="pointer">a week later</text>
      </svg></div>
    </Figure>
  );
}

/* ---------- mirrored bars: new highs up, new lows down, over 60 days, today labelled ---------- */
export interface HL { d: string; highs: number; lows: number }
export function MirroredBars({ days, before }: { days: HL[]; before?: ReactNode }) {
  const hit = useHit(); const [ref, W] = useWidth();
  const w = Math.max(300, W), H = 200, mid = 100, n = days.length, bw = (w - 40) / n;
  const mx = Math.max(1, ...days.map((d) => Math.max(d.highs, d.lows))), y = lin(0, mx, 0, 82);
  const t = days[n - 1]!, hiSum = days.reduce((s, d) => s + d.highs, 0), loSum = days.reduce((s, d) => s + d.lows, 0);
  const title = hiSum >= loSum ? `More stocks are breaking out than breaking down: ${hiSum} new yearly highs against ${loSum} new lows in ${n} days` : `More stocks are breaking down than out: ${loSum} new yearly lows against ${hiSum} new highs in ${n} days`;
  return (
    <Figure pic="mirrored-bars" title={title} how="Up: stocks at a new one-year high. Down: at a new one-year low." alt={`${n} trading days to ${day(t.d)}: ${hiSum} new one-year highs and ${loSum} new one-year lows in all; today ${t.highs} highs and ${t.lows} lows.`}
      table={{ cols: ["Day", "New highs", "New lows"], rows: [...days].reverse().map((d) => [d.d, d.highs, d.lows]) }} before={before} values={{ days: n, highs: hiSum, lows: loSum, today_highs: t.highs, today_lows: t.lows }}>
      <div ref={ref}><svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
        {days.map((d, i) => { const last = i === n - 1; return <g key={d.d} className="pc-in" style={{ ["--i" as string]: i * 12 }} {...hit(`${day(d.d)}: ${d.highs} new highs, ${d.lows} new lows`)}>
          <rect x={4 + i * bw} y={8} width={bw} height={H - 30} fill="transparent" />
          <rect x={4 + i * bw + 1} y={mid - y(d.highs)} width={Math.max(1, bw - 2)} height={y(d.highs)} fill={last ? C.teal : C.grey} />
          <rect x={4 + i * bw + 1} y={mid + 1} width={Math.max(1, bw - 2)} height={y(d.lows)} fill={last ? C.amber : C.greySoft} /></g>; })}
        <line x1={4} x2={4 + n * bw} y1={mid} y2={mid} stroke={C.ink3} />
        <text x={8} y={14} className="pc-muted">new highs ↑</text><text x={8} y={H - 21} className="pc-muted">new lows ↓</text>
        <text x={4 + (n - 0.5) * bw} y={mid - y(t.highs) - 6} textAnchor="end" className="pc-strong pc-ptr" data-pc="pointer">today {t.highs} highs</text>
        <text x={4 + (n - 0.5) * bw} y={mid + y(t.lows) + 16} textAnchor="end" className="pc-strong">{t.lows} lows</text>
        <text x={4} y={H - 2} className="pc-muted">{day(days[0]!.d)}</text><text x={4 + n * bw} y={H - 2} textAnchor="end" className="pc-muted">{day(t.d)}</text>
      </svg></div>
    </Figure>
  );
}

/* ---------- past spells: each completed spell of this state as a bar of its own length; this one marked; median labelled ---------- */
export function PastSpells({ state, lengths, current, median, reached, longer, before }: { state: MState; lengths: number[]; current: number; median: number; reached: number; longer: number; before?: ReactNode }) {
  const hit = useHit(); const [ref, W] = useWidth();
  const all = [...lengths.map((v, i) => ({ v, cur: false, i })), { v: current, cur: true, i: -1 }].sort((a, b) => a.v - b.v || (a.cur ? 1 : -1));
  const w = Math.max(300, W), H = 170, mx = Math.max(...all.map((a) => a.v)), bw = (w - 20) / all.length, y = lin(0, mx, 0, H - 46);
  const word = marketWord(state).toLowerCase();
  const title = `${marketWord(state)} spells usually last ${median} trading days; this one is at ${current}, and ${longer} of the ${reached} that got this far went on longer`;
  const mi = all.findIndex((a) => a.v >= median);
  return (
    <Figure pic="past-spells" title={title} how={`One bar per past ${word} spell, shortest to longest. Dark bar: this one.`} alt={`${lengths.length} past ${word} spells, ${Math.min(...lengths)} to ${Math.max(...lengths)} trading days, median ${median}. This spell: ${current} days so far; of the ${reached} past spells that reached ${current} days, ${longer} went on longer.`}
      table={{ cols: ["Spell", "Trading days"], rows: all.map((a, i) => [a.cur ? "this one (so far)" : `past ${i + 1}`, a.v]) }} before={before} values={{ spells: lengths.length, current, median, reached, longer }}>
      <div ref={ref}><svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
        {all.map((a, i) => <rect key={i} className="pc-in" style={{ ["--i" as string]: i * 25 }} data-v={a.v} data-cur={a.cur ? "1" : undefined} x={10 + i * bw + 1} y={H - 26 - y(a.v)} width={Math.max(1, bw - 2)} height={y(a.v)} fill={a.cur ? C.ink : C.greySoft} {...hit(a.cur ? `This spell: ${a.v} trading days so far` : `A past ${word} spell: ${a.v} trading days`)} />)}
        {mi >= 0 ? <><line x1={10 + mi * bw} x2={10 + mi * bw} y1={10} y2={H - 26} stroke={C.ink3} strokeDasharray="2 3" /><text x={10 + mi * bw + 4} y={20} className="pc-muted">usual: {median} days</text></> : null}
        {(() => { const ci = all.findIndex((a) => a.cur); const cx = 10 + (ci + 0.5) * bw; return <text x={cx} y={H - 26 - y(current) - 6} textAnchor={cx > w - 80 ? "end" : "middle"} className="pc-strong pc-ptr" data-pc="pointer">this one: {current}</text>; })()}
        <text x={10} y={H - 8} className="pc-muted">shortest</text><text x={w - 10} y={H - 8} textAnchor="end" className="pc-muted">longest</text>
      </svg></div>
    </Figure>
  );
}
