/* CARDS v2 (8 Nov 2026, Opus): the stock card's hero visual. Weekly mother (weekly candles, base box, base pivot, AVWAP rails) above the
   daily child (daily candles, 21/50-day lines, the entry ladder as lines with words at the right edge), then a thin volume strip with the
   20-session normal, footprint colours and special sessions hatched. One time axis: both panes share the same session x scale.
   This replaces v1's "Where is the edge?" chart on the card (EdgeDrawer heroTop); it is not a second chart. Plain SVG, no blue. */
import { useEffect, useRef, useState, type ReactNode } from "react";
import type { Series } from "./EdgeDrawer";
import type { StockFootprint, Rail } from "./footprint";

export interface Level { key: "buy" | "stop" | "sell" | "avwap-event" | "avwap-base"; label: string; short: string; y: number; style: "solid" | "dash" | "dot"; tone: "ink" | "green" | "rust" | "grey"; hover: string }

// fable: no payload lists NSE special sessions; the shared stopgap list lives in lib/specialSessions.ts (also read by MARKET, 9 Nov).
import { SPECIAL_SESSIONS } from "@/lib/specialSessions";
export { SPECIAL_SESSIONS };

const GREEN = "#2f7d4f", RUST = "#b3412b", QUIET = "#c9c8bf";
const TONE: Record<Level["tone"], string> = { ink: "var(--text)", green: GREEN, rust: RUST, grey: "var(--grey-5)" };
const DASH: Record<Level["style"], string | undefined> = { solid: undefined, dash: "6 4", dot: "2 3" };
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export const inr = (v: number | null | undefined) => (v == null || !Number.isFinite(v) ? "–" : v.toLocaleString("en-IN", { maximumFractionDigits: 0 }));
const dd = (d: string) => { const [, m, day] = d.split("-"); return `${Number(day)} ${MON[Number(m) - 1]}`; };

export function useWidth() {
  const ref = useRef<HTMLDivElement | null>(null);
  const [w, setW] = useState(0);
  useEffect(() => {
    const el = ref.current; if (!el) return;
    const f = () => setW(Math.floor(el.getBoundingClientRect().width));
    f();
    const ro = typeof ResizeObserver !== "undefined" ? new ResizeObserver(f) : null; ro?.observe(el);
    return () => ro?.disconnect();
  }, []);
  return [ref, w] as const;
}

/* Monday of the session's week, as the weekly bucket key */
function weekKey(d: string): string { const t = new Date(d + "T00:00:00Z"); const wd = (t.getUTCDay() + 6) % 7; t.setUTCDate(t.getUTCDate() - wd); return t.toISOString().slice(0, 10); }

/* spread right-edge labels so none overlap (min gap px), keep order */
function spread<T extends { py: number }>(L: T[], gap: number, lo: number, hi: number): (T & { ly: number })[] {
  const s = [...L].sort((a, b) => a.py - b.py).map((x) => ({ ...x, ly: x.py }));
  for (let i = 1; i < s.length; i++) if (s[i]!.ly - s[i - 1]!.ly < gap) s[i]!.ly = s[i - 1]!.ly + gap;
  const over = s.length ? s[s.length - 1]!.ly - hi : 0; if (over > 0) for (const x of s) x.ly -= over;
  for (let i = s.length - 2; i >= 0; i--) if (s[i + 1]!.ly - s[i]!.ly < gap) s[i]!.ly = s[i + 1]!.ly - gap;
  for (const x of s) x.ly = Math.max(lo, x.ly);
  return s;
}

export function MotherChild({ S, fp, levels, eDate, basePivot, surges, head }: { S: Series; fp: StockFootprint | null; levels: Level[]; eDate: string | null; basePivot: number | null; surges: [string, number, string][]; head?: ReactNode }) {
  const [ref, W] = useWidth();
  const small = W > 0 && W < 700;
  const N = small ? 60 : 120, n = S.d.length, from = Math.max(0, n - N), cnt = n - from;
  const ml = small ? 6 : 52, mr = small ? 112 : 176;
  const top = 18, hM = small ? 96 : 116, gapC = 20, hC = small ? 196 : 212, gapV = 8, hV = small ? 40 : 46, axis = 18;
  const yM0 = top, yC0 = yM0 + hM + gapC, yV0 = yC0 + hC + gapV, H = yV0 + hV + axis;
  const width = Math.max(W, 320), step = (width - ml - mr) / Math.max(1, cnt);
  const X = (i: number) => ml + (i - from + 0.5) * step;
  const bw = Math.max(1, Math.min(9, step * 0.62));
  const idx = Array.from({ length: cnt }, (_, k) => from + k);

  /* rails (AVWAP) as date -> value */
  const rails: { key: string; name: string; r: Rail }[] = [];
  if (fp?.avwap?.event) rails.push({ key: "avwap-event", name: "AVWAP event", r: fp.avwap.event });
  if (fp?.avwap?.baseLow) rails.push({ key: "avwap-base", name: "AVWAP base low", r: fp.avwap.baseLow });
  if (fp?.avwap?.listing) rails.push({ key: "avwap-listing", name: "AVWAP listing", r: fp.avwap.listing });
  const railPts = rails.map((x) => { const m = new Map(x.r.series); return { ...x, pts: idx.map((i) => [i, m.get(S.d[i]!)] as const).filter((p): p is readonly [number, number] => p[1] != null) }; });

  /* weekly mother */
  const weeks: { k: string; i0: number; i1: number; o: number; h: number; l: number; c: number }[] = [];
  for (const i of idx) { const k = weekKey(S.d[i]!); const w = weeks[weeks.length - 1];
    if (w && w.k === k) { w.i1 = i; w.h = Math.max(w.h, S.h[i]!); w.l = Math.min(w.l, S.l[i]!); w.c = S.c[i]!; }
    else weeks.push({ k, i0: i, i1: i, o: S.o[i]!, h: S.h[i]!, l: S.l[i]!, c: S.c[i]! }); }
  const lv = (k: Level["key"]) => levels.find((x) => x.key === k)?.y ?? null;
  const allLo = Math.min(...idx.map((i) => S.l[i]!), ...railPts.flatMap((r) => r.pts.map((p) => p[1])), lv("stop") ?? Infinity);
  const allHi = Math.max(...idx.map((i) => S.h[i]!), lv("sell") ?? -Infinity, basePivot ?? -Infinity);
  const YM = (v: number) => yM0 + hM * (1 - (v - allLo * 0.99) / (allHi * 1.01 - allLo * 0.99));

  /* base box: from the highest high of the last 60 sessions to today */
  const b0 = Math.max(from, n - 60); let k = b0; for (let i = b0; i < n; i++) if (S.h[i]! > S.h[k]!) k = i;
  const boxLen = n - k, boxTop = S.h[k]!, boxLow = Math.min(...S.l.slice(k)), depth = ((boxTop - boxLow) / boxTop) * 100;
  const pivotY = basePivot ?? boxTop;

  /* daily child: y zoomed on the entry ladder (last 25 sessions + levels); older candles are clipped */
  const recent = idx.slice(-25);
  const ladder = levels.filter((x) => x.key === "buy" || x.key === "stop" || x.key === "sell").map((x) => x.y);
  const cLo = Math.min(...recent.map((i) => S.l[i]!), ...ladder) * 0.993, cHi = Math.max(...recent.map((i) => S.h[i]!), ...ladder) * 1.006;
  const YC = (v: number) => yC0 + hC * (1 - (v - cLo) / (cHi - cLo));
  const inC = (v: number) => v >= cLo && v <= cHi;
  const ma = (arr: (number | null)[]) => idx.map((i) => [i, arr[i]] as const).filter((p): p is readonly [number, number] => p[1] != null && inC(p[1]));
  const poly = (pts: readonly (readonly [number, number])[], Y: (v: number) => number) => pts.map(([i, v]) => `${X(i).toFixed(1)},${Y(v).toFixed(1)}`).join(" ");

  /* volume: footprint class per day, 20-session normal (special sessions excluded from the normal) */
  const cls = new Map((fp?.strip ?? []).map((s) => [s.d, s] as const));
  const norm: (number | null)[] = S.v.map((_, i) => { const w: number[] = []; for (let j = i - 1; j >= 0 && w.length < 20; j--) if (!SPECIAL_SESSIONS[S.d[j]!]) w.push(S.v[j]!); return w.length >= 10 ? w.reduce((a, b) => a + b, 0) / w.length : null; });
  const vMax = Math.max(...idx.map((i) => S.v[i]!), ...idx.map((i) => norm[i] ?? 0)) || 1;
  const YV = (v: number) => yV0 + hV * (1 - v / vMax);
  const sg = new Map(surges.map(([d, sc, dir]) => [d, { sc, dir }]));

  /* right-edge labels for the child: levels inside the zoom sit on their line, levels outside sit at the edge with an arrow */
  const lab = spread(levels.map((x) => ({ ...x, py: inC(x.y) ? YC(x.y) : x.y < cLo ? yC0 + hC - 4 : yC0 + 4, out: !inC(x.y) ? (x.y < cLo ? "↓ " : "↑ ") : "" })), 14, yC0 + 6, yC0 + hC - 2);
  const months: number[] = idx.filter((i, j) => j === 0 ? false : S.d[i]!.slice(5, 7) !== S.d[i - 1]!.slice(5, 7));
  const lastI = n - 1;

  return (
    <div ref={ref} className="scv-chart-box" data-el="SC-CHART">
      {head && <p className="scv-wpane" data-el="SC-WPANE">Weekly pane: {head}</p>}
      {W > 0 && <svg width={width} height={H} viewBox={`0 0 ${width} ${H}`} role="img" aria-label="Weekly mother above, daily child below, volume strip" className="scv-svg">
        <defs>
          <clipPath id="scv-clipc"><rect x={ml} y={yC0} width={width - ml - mr} height={hC} /></clipPath>
          <pattern id="scv-hatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="5" height="5" fill="var(--card)" /><line x1="0" y1="0" x2="0" y2="5" stroke="var(--text)" strokeWidth="1.6" /></pattern>
        </defs>
        {/* mother */}
        <g data-pane="mother">
          <text x={ml} y={yM0 - 6} className="scv-pt" data-chart-label="1">Weekly mother</text>
          <rect x={ml} y={yM0} width={width - ml - mr} height={hM} fill="none" stroke="var(--hair-strong, #d8d6cc)" />
          {boxLen >= 5 && <g><rect x={X(k) - step / 2} y={YM(boxTop)} width={X(lastI) - X(k) + step} height={YM(boxLow) - YM(boxTop)} fill="var(--sunken)" stroke="var(--grey-5)" strokeDasharray="3 2"><title>{`Base: ${boxLen} sessions (${Math.max(1, Math.round(boxLen / 5))} weeks) from ${dd(S.d[k]!)}, ${depth.toFixed(1)}% deep (₹${inr(boxLow)}–₹${inr(boxTop)})`}</title></rect>
            <text x={Math.max(ml + 112, Math.min(X(k) - step / 2, width - mr - 150))} y={yM0 - 6} className="scv-lab" data-chart-label="1">{`base ${Math.max(1, Math.round(boxLen / 5))} weeks · ${depth.toFixed(0)}% deep`}</text></g>}
          {weeks.map((w) => { const x0 = X(w.i0) - step / 2 + 1, x1 = X(w.i1) + step / 2 - 1, cx = (x0 + x1) / 2, bwW = Math.max(2, (x1 - x0) * 0.62), up = w.c >= w.o;
            return <g key={w.k}><title>{`Week of ${dd(w.k)}: open ₹${inr(w.o)} high ₹${inr(w.h)} low ₹${inr(w.l)} close ₹${inr(w.c)}`}</title>
              <line x1={cx} x2={cx} y1={YM(w.h)} y2={YM(w.l)} stroke="var(--text)" />
              <rect x={cx - bwW / 2} y={YM(Math.max(w.o, w.c))} width={bwW} height={Math.max(1, Math.abs(YM(w.o) - YM(w.c)))} fill={up ? "var(--card)" : "var(--text)"} stroke="var(--text)" /></g>; })}
          {railPts.map((r) => <polyline key={r.key} points={poly(r.pts, YM)} fill="none" stroke="var(--text-2)" strokeWidth="1.1" strokeDasharray={r.key === "avwap-event" ? undefined : "4 3"}><title>{`${r.name} from ${dd(r.r.date)}: ₹${inr(r.r.px)} today`}</title></polyline>)}
          <line x1={ml} x2={width - mr} y1={YM(pivotY)} y2={YM(pivotY)} stroke="var(--text)" strokeDasharray="2 3" />
          <text x={width - mr + 6} y={YM(pivotY) + 4} className="scv-lab" data-chart-label="1" data-level="pivot">{small ? `pivot ${inr(pivotY)}` : `base pivot ₹${inr(pivotY)}`}</text>
          {railPts.map((r) => { const last = r.pts[r.pts.length - 1]; return last ? <text key={r.key} x={width - mr + 6} y={Math.min(yM0 + hM - 2, Math.max(yM0 + 10, YM(last[1]) + 4))} className="scv-lab is-grey" data-chart-label="1">{small ? "" : `${r.name.toLowerCase()} rail`}</text> : null; })}
        </g>
        {/* child */}
        <g data-pane="child">
          <text x={ml} y={yC0 - 6} className="scv-pt" data-chart-label="1">Daily child</text>
          <rect x={ml} y={yC0} width={width - ml - mr} height={hC} fill="none" stroke="var(--hair-strong, #d8d6cc)" />
          <g clipPath="url(#scv-clipc)">
            {[S.ma50, S.ma21].map((m, j) => <polyline key={j} points={poly(ma(m), YC)} fill="none" stroke={j ? "var(--text-2)" : "var(--grey-5)"} strokeWidth="1" strokeDasharray={j ? undefined : "5 3"} />)}
            {idx.map((i) => { const up = S.c[i]! >= S.o[i]!, x = X(i);
              return <g key={i}><title>{`${dd(S.d[i]!)}: open ₹${inr(S.o[i])} high ₹${inr(S.h[i])} low ₹${inr(S.l[i])} close ₹${inr(S.c[i])}`}</title>
                <line x1={x} x2={x} y1={YC(S.h[i]!)} y2={YC(S.l[i]!)} stroke="var(--text)" />
                <rect x={x - bw / 2} y={YC(Math.max(S.o[i]!, S.c[i]!))} width={bw} height={Math.max(1, Math.abs(YC(S.o[i]!) - YC(S.c[i]!)))} fill={up ? "var(--card)" : "var(--text)"} stroke="var(--text)" /></g>; })}
            {levels.filter((x) => inC(x.y)).map((x) => <line key={x.key} x1={ml} x2={width - mr} y1={YC(x.y)} y2={YC(x.y)} stroke={TONE[x.tone]} strokeWidth={x.key === "buy" ? 1.8 : 1.2} strokeDasharray={DASH[x.style]}><title>{x.hover}</title></line>)}
          </g>
          {lab.map((x) => <g key={x.key} data-level={x.key}><title>{x.hover}</title>
            {inC(x.y) && Math.abs(x.ly - x.py) > 2 && <line x1={width - mr} x2={width - mr + 5} y1={x.py} y2={x.ly - 4} stroke={TONE[x.tone]} />}
            <text x={width - mr + 6} y={x.ly} className={`scv-lab${x.key === "buy" ? " is-b" : ""}`} fill={TONE[x.tone]} data-chart-label="1">{`${small ? x.out.trim() : x.out}${small ? x.short : x.label} ${inr(x.y)}`}</text></g>)}
          <text x={X(lastI)} y={YC(S.c[lastI]!) - 8} className="scv-lab is-b" textAnchor="end" data-chart-label="1">{`₹${inr(S.c[lastI])}`}</text>
        </g>
        {/* volume */}
        <g data-pane="vol">
          {idx.map((i) => { const s = cls.get(S.d[i]!), sp = SPECIAL_SESSIONS[S.d[i]!], c = s?.cls === "ACCUMULATION" ? GREEN : s?.cls === "DISTRIBUTION" ? RUST : QUIET, x = X(i), nm = norm[i];
            return <g key={i}><title>{`${dd(S.d[i]!)}: volume ${(S.v[i]! / 1e5).toFixed(1)} lakh${nm ? ` (${(S.v[i]! / nm).toFixed(1)}× its 20-session normal)` : ""}${s ? ` · ${(s.cls ?? "unclassified").toLowerCase()}, delivery z ${s.dvz}, order size z ${s.tz}` : " · footprint not measured"}${sp ? ` · ${sp}` : ""}`}</title>
              <rect x={x - bw / 2} y={YV(S.v[i]!)} width={bw} height={Math.max(1, yV0 + hV - YV(S.v[i]!))} fill={sp ? "url(#scv-hatch)" : c} stroke={sp ? "var(--text)" : "none"} /></g>; })}
          <polyline points={idx.filter((i) => norm[i] != null).map((i) => `${(X(i) - step / 2).toFixed(1)},${YV(norm[i]!).toFixed(1)} ${(X(i) + step / 2).toFixed(1)},${YV(norm[i]!).toFixed(1)}`).join(" ")} fill="none" stroke="var(--text)" strokeWidth="1.2"><title>20-session normal volume (average of the previous 20 regular sessions)</title></polyline>
          {idx.filter((i) => sg.has(S.d[i]!)).map((i) => { const s = sg.get(S.d[i]!)!; return <text key={`s${i}`} x={X(i)} y={yV0 - 1} textAnchor="middle" className="scv-mk" fill={s.dir === "A" ? GREEN : RUST} data-chart-label="1"><title>{`${dd(S.d[i]!)}: reactor surge ${s.sc.toFixed(1)}, ${s.dir === "A" ? "strong" : "weak"} close`}</title>{s.dir === "A" ? "▲" : "▽"}</text>; })}
          {eDate && S.d.indexOf(eDate) >= from && <text x={X(S.d.indexOf(eDate))} y={yV0 + 10} textAnchor="middle" className="scv-mk is-b" data-chart-label="1"><title>{`Results filed ${dd(eDate)}`}</title>E</text>}
          <text x={width - mr + 6} y={yV0 + 12} className="scv-lab" data-chart-label="1">{small ? "vol" : "volume, line = normal"}</text>
          {idx.some((i) => SPECIAL_SESSIONS[S.d[i]!]) && <text x={width - mr + 6} y={yV0 + 26} className="scv-lab is-grey" data-chart-label="1">{small ? "hatch = special" : "hatched = Muhurat"}</text>}
          {months.map((i) => <text key={`m${i}`} x={X(i)} y={yV0 + hV + 13} className="scv-lab is-grey" data-chart-label="1">{MON[Number(S.d[i]!.slice(5, 7)) - 1]}</text>)}
        </g>
      </svg>}
    </div>
  );
}
