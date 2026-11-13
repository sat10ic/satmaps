/* DESK chart forms picked by question (12 Nov 2026, reader's audit section 5; owner: "the viz looks one dimensional").
   Timing    : am I early or late on each name?  A map: across = where the last close sits inside the name's own buy zone
               (0 = trigger, 1 = the buy-up-to price), up = confidence. Left of 0 = not through yet, right of 1 = chased.
   EdgeSlopes: how does each setup type behave as the market changes?  One line per type across falling, choppy, rising.
   BreadthLine: what has the market been doing?  120 sessions of the share above the 50-day average, mood behind it,
               the 40 and 60 lines that name the market, the low and today labelled.
   One accent (teal) on what the sentence is about, the rest muted. Display only: every mark is a payload value. */
import { useEffect, useMemo, useState } from "react";
import { tipProps, useTip } from "./dash";
import type { ConvRow } from "./Conviction";
import type { EdgeFamily } from "./EdgeBook";

const sg = (v: number) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(2)}`;
const n2 = (v: number) => v.toLocaleString("en-IN", { maximumFractionDigits: v >= 1000 ? 0 : 2 });
const dd = (t: string) => { const [, m, d] = t.split("-"); return `${Number(d)} ${["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][Number(m) - 1]}`; };

/* position inside the name's own buy zone: 0 at the trigger, 1 at the buy-up-to price */
export const zonePos = (r: ConvRow) => (r.max_buy > r.trigger ? (r.last - r.trigger) / (r.max_buy - r.trigger) : 0);
export const zoneOf = (x: number): "early" | "buy" | "late" => (x < 0 ? "early" : x <= 1 ? "buy" : "late");
/* Charts are laid out at their real width so 12 px labels render at 12 px (a fixed viewBox shrank them to 6-8 px on a phone).
   Below `min` the drawing keeps `min` and its box scrolls sideways instead of shrinking the words. */
export function useFitW(def: number, min: number): [(el: SVGSVGElement | null) => void, number] {
  const [el, setEl] = useState<SVGSVGElement | null>(null), [w, setW] = useState(def);
  useEffect(() => { if (!el) return; const f = () => { const x = Math.round(el.getBoundingClientRect().width); if (x > 0) setW(x); }; f(); if (typeof ResizeObserver === "undefined") return; const ro = new ResizeObserver(f); ro.observe(el); return () => ro.disconnect(); }, [el]);
  return [setEl, Math.max(min, w)];
}

export function timingCounts(rows: ConvRow[]) { const z = rows.map((r) => zoneOf(zonePos(r))); return { early: z.filter((k) => k === "early").length, buy: z.filter((k) => k === "buy").length, late: z.filter((k) => k === "late").length }; }

export function Timing({ focus, bench, past = [], sel, onSelect, onOpen }: { focus: ConvRow[]; bench: ConvRow[]; past?: ConvRow[]; sel: string | null; onSelect: (s: string) => void; onOpen: (s: string) => void }) {
  const tip = useTip();
  const [fitRef, W] = useFitW(640, 560); const H = 300, L = 44, R = 16, T = 26, B = 42;
  const all = [...focus.map((r) => ({ r, watch: true })), ...bench.map((r) => ({ r, watch: false })), ...past.map((r) => ({ r, watch: false }))].map((o) => ({ ...o, x: zonePos(o.r) }));
  if (!all.length) return <p className="dc-none" data-missing="1">No names at a trigger tonight.</p>;
  const x0 = Math.min(-1.5, ...all.map((o) => o.x)) - 0.25, x1 = Math.max(2.5, ...all.map((o) => o.x)) + 0.25;
  const s0 = Math.min(...all.map((o) => o.r.score)) - 4, s1 = Math.max(...all.map((o) => o.r.score)) + 4;
  const X = (v: number) => L + ((v - x0) / (x1 - x0)) * (W - L - R), Y = (v: number) => T + (1 - (v - s0) / (s1 - s0)) * (H - T - B);
  /* dots that would sit on each other are stacked upward; each label takes the first free spot around its dot */
  type Box = { x0: number; y0: number; x1: number; y1: number };
  const hit = (p: Box, q: Box) => p.x0 < q.x1 && p.x1 > q.x0 && p.y0 < q.y1 && p.y1 > q.y0;
  const placed: { s: string; cx: number; cy: number }[] = [];
  for (const o of [...all].sort((p, q) => Number(q.watch) - Number(p.watch) || p.x - q.x)) { const cx = X(o.x); let cy = Y(o.r.score); while (placed.some((q) => Math.hypot(q.cx - cx, q.cy - cy) < 15)) cy -= 16; placed.push({ s: o.r.s, cx, cy }); }
  const pos = new Map(placed.map((q) => [q.s, q])); const boxes: Box[] = placed.map((q) => ({ x0: q.cx - 9, y0: q.cy - 9, x1: q.cx + 9, y1: q.cy + 9 }));
  const lab = new Map<string, { x: number; y: number; a: "start" | "end" | "middle" }>();
  for (const q of placed) { const w = q.s.length * 7.4 + 4;
    const cands: { x: number; y: number; a: "start" | "end" | "middle"; b: Box }[] = [
      { x: q.cx + 12, y: q.cy + 4, a: "start", b: { x0: q.cx + 10, y0: q.cy - 8, x1: q.cx + 12 + w, y1: q.cy + 8 } }, { x: q.cx - 12, y: q.cy + 4, a: "end", b: { x0: q.cx - 12 - w, y0: q.cy - 8, x1: q.cx - 10, y1: q.cy + 8 } },
      { x: q.cx, y: q.cy - 12, a: "middle", b: { x0: q.cx - w / 2, y0: q.cy - 25, x1: q.cx + w / 2, y1: q.cy - 10 } }, { x: q.cx, y: q.cy + 22, a: "middle", b: { x0: q.cx - w / 2, y0: q.cy + 10, x1: q.cx + w / 2, y1: q.cy + 25 } },
      { x: q.cx + 12, y: q.cy + 20, a: "start", b: { x0: q.cx + 10, y0: q.cy + 9, x1: q.cx + 12 + w, y1: q.cy + 24 } }, { x: q.cx - 12, y: q.cy + 20, a: "end", b: { x0: q.cx - 12 - w, y0: q.cy + 9, x1: q.cx - 10, y1: q.cy + 24 } }];
    const ok = cands.find((c) => c.b.x0 > L && c.b.x1 < W - R && c.b.y0 > T && !boxes.some((bx) => hit(bx, c.b))) ?? cands[0]!;
    lab.set(q.s, ok); boxes.push(ok.b); }
  const ticks = [s0 + 4, Math.round((s0 + s1) / 2), s1 - 4].map(Math.round);
  return (
    <div className="dc-svgx"><svg ref={fitRef} style={{ minWidth: 560 }} className="dc-timing" viewBox={`0 0 ${W} ${H}`} width="100%" role="img" data-el="DC-TIMING-MAP" data-n={all.length}
      aria-label={`Where each of ${all.length} names closed against its own buy zone, by confidence`}>
      <rect x={L} y={T} width={X(0) - L} height={H - T - B} className="dc-tz is-early" /><rect x={X(0)} y={T} width={X(1) - X(0)} height={H - T - B} className="dc-tz is-buy" /><rect x={X(1)} y={T} width={W - R - X(1)} height={H - T - B} className="dc-tz is-late" />
      <text x={(L + X(0)) / 2} y={T - 8} textAnchor="middle" className="dc-tzl" data-chart-label="1">not through the trigger yet</text>
      <text x={(X(0) + X(1)) / 2} y={T - 8} textAnchor="middle" className="dc-tzl is-buy" data-chart-label="1">buy zone</text>
      <text x={(X(1) + W - R) / 2} y={T - 8} textAnchor="middle" className="dc-tzl is-late" data-chart-label="1">closed past it: wait for a pullback</text>
      <line x1={X(0)} x2={X(0)} y1={T} y2={H - B + 5} className="dc-tax is-trig" /><line x1={X(1)} x2={X(1)} y1={T} y2={H - B + 5} className="dc-tax" />
      <text x={X(0)} y={H - B + 18} textAnchor="middle" className="dc-tick" data-chart-label="1">trigger</text><text x={X(1)} y={H - B + 18} textAnchor="middle" className="dc-tick" data-chart-label="1">buy-up-to price</text>
      <text x={W - R} y={H - 6} textAnchor="end" className="dc-tick" data-chart-label="1">further past the buy zone →</text><text x={L} y={H - 6} className="dc-tick" data-chart-label="1">← further below the trigger</text>
      {ticks.map((v) => <g key={v}><line x1={L} x2={W - R} y1={Y(v)} y2={Y(v)} className="dc-tgrid" /><text x={L - 6} y={Y(v) + 4} textAnchor="end" className="dc-tick" data-chart-label="1">{v}</text></g>)}
      <text x={6} y={T + 4} className="dc-tick" data-chart-label="1">confidence</text>
      {all.map((o) => { const z = zoneOf(o.x), cx = pos.get(o.r.s)!.cx, cy = pos.get(o.r.s)!.cy, lb = lab.get(o.r.s)!; return (
        <g key={o.r.s} className={`dc-tdot is-${z}${o.watch ? " is-watch" : ""}${o.r.s === sel ? " is-sel" : ""}`} data-sym={o.r.s} data-x={o.x.toFixed(2)} data-zone={z} data-watch={o.watch ? 1 : 0} tabIndex={0} role="button"
          onClick={() => (o.watch ? onSelect(o.r.s) : onOpen(o.r.s))} onKeyDown={(e) => { if (e.key === "Enter") { if (o.watch) onSelect(o.r.s); else onOpen(o.r.s); } }}
          {...tipProps(tip, `${o.r.s} · confidence ${o.r.score}`, [[n2(o.r.last), "last close"], [`${n2(o.r.trigger)}–${n2(o.r.max_buy)}`, "buy zone"], [z === "early" ? `${n2(Number((o.r.trigger - o.r.last).toFixed(2)))} below the trigger` : z === "buy" ? "inside the buy zone" : `${n2(Number((o.r.last - o.r.max_buy).toFixed(2)))} past the buy-up-to price`, "tonight"], [n2(o.r.stop), "out below"], [o.watch ? "on the watch list: click to chart and size" : "next in line: click for its card"]])}>
          <circle cx={cx} cy={cy} r={o.watch ? 7 : 5.5} />
          <text x={lb.x} y={lb.y} textAnchor={lb.a} data-chart-label="1">{o.r.s}</text>
        </g>); })}
    </svg></div>
  );
}

const REGS = ["BEAR", "CHOP", "BULL"] as const, RW: Record<string, string> = { BEAR: "Falling", CHOP: "Choppy", BULL: "Rising" };
export function EdgeSlopes({ fams, tonight, fam, setFam }: { fams: EdgeFamily[]; tonight: string | null; fam: string | null; setFam: (f: string | null) => void }) {
  const tip = useTip();
  const [fitRef, W] = useFitW(640, 560); const H = 250, L = 40, R = 190, T = 28, B = 12;
  const rows = useMemo(() => fams.map((f) => ({ f, pts: REGS.map((r) => { const c = f.by_regime[r]; return c && c.mean_net_r != null && c.verdict !== "INSUFFICIENT" ? { r, v: c.mean_net_r, c } : null; }) })).filter((o) => o.pts.filter(Boolean).length >= 2), [fams]);
  if (!rows.length) return null;
  const vals = rows.flatMap((o) => o.pts.filter(Boolean).map((p) => p!.v)), lo = Math.min(-0.15, ...vals) - 0.05, hi = Math.max(0.6, ...vals) + 0.05;
  const X = (i: number) => L + 30 + (i / 2) * (W - L - R - 60), Y = (v: number) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
  const ti = tonight ? REGS.indexOf(tonight as typeof REGS[number]) : -1;
  /* right-edge labels: spread so no two sit closer than 14 px */
  const ends = rows.map((o) => { const last = [...o.pts].reverse().find(Boolean)!; return { k: o.f.family, y: Y(last.v) }; }).sort((a, b) => a.y - b.y);
  for (let i = 1; i < ends.length; i++) if (ends[i]!.y - ends[i - 1]!.y < 14) ends[i]!.y = ends[i - 1]!.y + 14;
  const endY = new Map(ends.map((e) => [e.k, e.y]));
  return (
    <div className="dc-svgx"><svg ref={fitRef} style={{ minWidth: 560 }} className="dc-slopes" viewBox={`0 0 ${W} ${H}`} width="100%" role="img" data-el="DC-SLOPES" data-share="labels" data-n={rows.length} aria-label={`Average result a trade for ${rows.length} setup types across falling, choppy and rising markets`}>
      {ti >= 0 && <rect x={X(ti) - 34} y={T - 6} width={68} height={H - T - B + 6} className="dc-sl-now" />}
      {REGS.map((r, i) => <text key={r} x={X(i)} y={14} textAnchor="middle" className={`dc-tick${i === ti ? " is-now" : ""}`} data-chart-label="1">{RW[r]}{i === ti ? " · now" : ""}</text>)}
      <line x1={L} x2={W - R} y1={Y(0)} y2={Y(0)} className="dc-sl-zero" /><text x={L - 6} y={Y(0) + 4} textAnchor="end" className="dc-tick" data-chart-label="1">0</text>
      {[0.25, 0.5].filter((v) => v < hi).map((v) => <g key={v}><line x1={L} x2={W - R} y1={Y(v)} y2={Y(v)} className="dc-tgrid" /><text x={L - 6} y={Y(v) + 4} textAnchor="end" className="dc-tick" data-chart-label="1">+{v}</text></g>)}
      {rows.map((o) => { const now = ti >= 0 ? o.pts[ti] : null, tone = !now ? "is-grey" : now.c.verdict === "KEEP" ? "is-teal" : now.v < 0 ? "is-amber" : "is-grey"; const seg = o.pts.filter(Boolean) as { r: string; v: number; c: NonNullable<EdgeFamily["by_regime"][string]> }[];
        const last = seg[seg.length - 1]!, li = REGS.indexOf(last.r as typeof REGS[number]);
        return (
          <g key={o.f.family} className={`dc-sl ${tone}${fam === o.f.family ? " is-sel" : ""}${fam && fam !== o.f.family ? " is-dim" : ""}`} data-family={o.f.family} onClick={() => setFam(fam === o.f.family ? null : o.f.family)} role="button" tabIndex={0} onKeyDown={(e) => { if (e.key === "Enter") setFam(fam === o.f.family ? null : o.f.family); }}>
            <polyline points={seg.map((p) => `${X(REGS.indexOf(p.r as typeof REGS[number]))},${Y(p.v)}`).join(" ")} />
            {seg.map((p) => <circle key={p.r} cx={X(REGS.indexOf(p.r as typeof REGS[number]))} cy={Y(p.v)} r={4.5} tabIndex={0} {...tipProps(tip, `${o.f.name} · ${RW[p.r]!.toLowerCase()} market`, [[`${sg(p.v)} R`, "average a trade"], [`${sg(p.c.ci_low ?? 0)} to ${sg(p.c.ci_high ?? 0)}`, "likely range"], [(p.c.n ?? 0).toLocaleString("en-IN"), "trades since 2020"], [p.c.verdict === "KEEP" ? "has an edge" : "no edge shown", "verdict"]])} />)}
            <line x1={X(li) + 6} x2={W - R + 4} y1={Y(last.v)} y2={endY.get(o.f.family)!} className="dc-sl-lead" />
            <text x={W - R + 8} y={endY.get(o.f.family)! + 4} data-chart-label="1">{o.f.name}</text>
          </g>); })}
    </svg></div>
  );
}

export interface MonitorFile { hist?: { d?: string[]; a50?: (number | null)[]; a20?: (number | null)[]; a200?: (number | null)[] }; universe?: { n?: number } }
export function BreadthLine({ mon, moods, tonightMood }: { mon: MonitorFile | null | undefined; moods: Record<string, { mood?: string | null }> | undefined; tonightMood: string | null }) {
  const tip = useTip(); const [hi, setHi] = useState<number | null>(null);
  const [fitRef, W] = useFitW(520, 300); const H = 190, L = 30, R = 64, T = 10, B = 22, N = 120;
  const h = mon?.hist, d = (h?.d ?? []).slice(-N), a = (h?.a50 ?? []).slice(-N), a20 = (h?.a20 ?? []).slice(-N), a200 = (h?.a200 ?? []).slice(-N);
  if (mon === undefined) return <p className="dc-sub" data-el="DC-BREADTH-LINE" data-kind="loading">Loading the breadth history…</p>;
  const pts = d.map((t, i) => ({ t, v: a[i] })).filter((p): p is { t: string; v: number } => typeof p.v === "number");
  if (pts.length < 10) return <p className="dc-none" data-el="DC-BREADTH-LINE" data-missing="1">Breadth history not in tonight’s file.</p>;
  const X = (i: number) => L + (i / (d.length - 1)) * (W - L - R), Y = (v: number) => T + (1 - v / 100) * (H - T - B), bw = (W - L - R) / (d.length - 1);
  const idx = new Map(d.map((t, i) => [t, i])); const last = pts[pts.length - 1]!, low = pts.reduce((m, p) => (p.v < m.v ? p : m), pts[0]!);
  const months = d.map((t, i) => (i > 0 && t.slice(5, 7) !== d[i - 1]!.slice(5, 7) ? i : -1)).filter((i) => i >= 0);
  const move = (e: React.PointerEvent<SVGSVGElement>) => { const box = e.currentTarget.getBoundingClientRect(); const i = Math.max(0, Math.min(d.length - 1, Math.round(((e.clientX - box.left) / box.width * W - L) / bw))); setHi(i); const m = i === d.length - 1 && tonightMood ? tonightMood : moods?.[d[i]!]?.mood ?? null;
    tip.show(e, dd(d[i]!), [[a[i] == null ? "not read" : `${Math.round(a[i]!)} in 100`, "above the 50-day"], [a20[i] == null ? "not read" : `${Math.round(a20[i]!)} in 100`, "above the 20-day"], [a200[i] == null ? "not read" : `${Math.round(a200[i]!)} in 100`, "above the 200-day"], [m ?? "not recorded", "mood that session"]]); };
  return (
    <div className="dc-svgx"><svg ref={fitRef} style={{ minWidth: 300 }} className="dc-bline" viewBox={`0 0 ${W} ${H}`} width="100%" role="img" data-el="DC-BREADTH-LINE" data-n={pts.length} data-last={last.v} data-low={low.v} data-low-d={low.t}
      aria-label={`Share of stocks above their 50-day average over ${pts.length} sessions: ${Math.round(last.v)} in 100 on ${dd(last.t)}, low ${Math.round(low.v)} on ${dd(low.t)}`} onPointerMove={move} onPointerLeave={() => { setHi(null); tip.hide(); }}>
      {d.map((t, i) => { const m = i === d.length - 1 && tonightMood ? tonightMood : moods?.[t]?.mood ?? null; return m ? <rect key={t} x={X(i) - bw / 2} y={T} width={bw + 0.4} height={H - T - B} className={`dc-bm is-${m}`} /> : null; })}
      {[40, 60].map((v) => <g key={v}><line x1={L} x2={W - R} y1={Y(v)} y2={Y(v)} className="dc-bref" /><text x={L - 5} y={Y(v) + 4} textAnchor="end" className="dc-tick" data-chart-label="1">{v}</text></g>)}
      <text x={W - R + 6} y={Y(60) - 6} className="dc-tick" data-chart-label="1">rising</text><text x={W - R + 6} y={Y(50) + 4} className="dc-tick" data-chart-label="1">choppy</text><text x={W - R + 6} y={Y(40) + 14} className="dc-tick" data-chart-label="1">falling</text>
      {months.map((i) => <text key={i} x={X(i)} y={H - 6} className="dc-tick" data-chart-label="1">{dd(d[i]!).split(" ")[1]}</text>)}
      <polyline className="dc-bl" points={pts.map((p) => `${X(idx.get(p.t)!).toFixed(1)},${Y(p.v).toFixed(1)}`).join(" ")} />
      {low.t !== last.t && <g><circle cx={X(idx.get(low.t)!)} cy={Y(low.v)} r={3.5} className="dc-bl-low" /><text x={X(idx.get(low.t)!)} y={Y(low.v) + 16} textAnchor="middle" className="dc-bl-note" data-chart-label="1">low {Math.round(low.v)} · {dd(low.t)}</text></g>}
      <circle cx={X(idx.get(last.t)!)} cy={Y(last.v)} r={5} className="dc-bl-now" /><text x={X(idx.get(last.t)!) - 8} y={Y(last.v) - 9} textAnchor="end" className="dc-bl-note is-now" data-chart-label="1">{Math.round(last.v)} today</text>
      {hi != null && <line x1={X(hi)} x2={X(hi)} y1={T} y2={H - B} className="dc-cross" />}
    </svg></div>
  );
}
