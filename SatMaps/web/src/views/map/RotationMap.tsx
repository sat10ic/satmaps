/* MAP block 2, 9 Nov redesign (brief design/ux_overhaul/briefs/V2_MAP_2026-11.md § "9 Nov redesign"; review design/agent_briefs/_V2_MAP_REVIEW_2026-11-09.md).
   Sector rotation map (the owner's RRG idea): x = lead over the Nifty 500 across 20 sessions, y = lead across the last 5 sessions, both from edge.json idx (rel20 / rel5 of
   mapV2Data.sectorStrips, unchanged rule). Dot area = money traded a day (today_slice rows adtvCr summed per sector). Tail = the same two leads recomputed at each of the last 5
   sessions (mapV2Data.leadTail, real per-session history; no tail when fewer than two points). Quadrant names are printed once. n < 5 = hollow, unranked. No blue (MAP has no ACT). */
import { useEffect, useMemo, useRef, useState, type RefObject } from "react";
import type { Mood } from "@/lib/deskData";
import { TAIL_N, type SectorStrip } from "./mapV2Data";

const SHORT: Record<string, string> = { "Fast Moving Consumer Goods": "FMCG", "Consumer Discretionary": "Consumer disc.", "Information Technology": "IT", "Telecommunication": "Telecom", "Financial Services": "Financials" };
export const shortSector = (s: string) => SHORT[s] ?? s;
type Quad = "lead" | "fade" | "new" | "lag";
const quadOf = (x: number, y: number): Quad => (x > 0 ? (y > 0 ? "lead" : "fade") : y > 0 ? "new" : "lag");
export const QUAD_WORD: Record<Quad, string> = { lead: "still leading", fade: "leading, fading", new: "new: turning up", lag: "still lagging" };
const sg = (v: number | null | undefined, d = 1) => (v == null ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(d)}`);

function useWidth<T extends HTMLElement>(): [RefObject<T | null>, number] {
  const ref = useRef<T>(null); const [w, setW] = useState(0);
  useEffect(() => { const el = ref.current; if (!el) return; const f = () => setW(Math.floor(el.clientWidth)); f(); const ro = new ResizeObserver(f); ro.observe(el); return () => ro.disconnect(); }, []);
  return [ref, w];
}

type Box = { x: number; y: number; w: number; h: number };
const overlap = (a: Box, b: Box) => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));
const CH = 6.7, LH = 14; /* label metrics at 12 px */

export function RotationMap({ rows, money, moodOf, onOpen, small }: { rows: SectorStrip[]; money: Map<string, number>; moodOf?: (d: string) => Mood | null; onOpen: (s: string) => void; small: boolean }) {
  const [ref, W] = useWidth<HTMLDivElement>();
  const H = small ? 300 : 236;
  const pts = useMemo(() => rows.filter((r) => r.rel20 != null && r.rel5 != null), [rows]);
  const geo = useMemo(() => {
    if (!W || !pts.length) return null;
    const P = { l: 10, r: 10, t: 8, b: 20 };
    const xs = pts.flatMap((r) => [r.rel20!, ...r.tail.map((t) => t.x)]), ys = pts.flatMap((r) => [r.rel5!, ...r.tail.map((t) => t.y)]);
    const pad = (lo: number, hi: number) => { const s = Math.max(1, hi - lo) * 0.07; return [lo - s, hi + s] as const; };
    const [x0, x1] = pad(Math.min(0, ...xs), Math.max(0, ...xs)), [y0, y1] = pad(Math.min(0, ...ys), Math.max(0, ...ys));
    const X = (v: number) => P.l + ((v - x0) / (x1 - x0)) * (W - P.l - P.r), Y = (v: number) => P.t + ((y1 - v) / (y1 - y0)) * (H - P.t - P.b);
    const vmax = Math.max(1, ...pts.map((r) => money.get(r.sector) ?? 0));
    const R = (s: string) => 3.5 + 9.5 * Math.sqrt((money.get(s) ?? 0) / vmax);
    /* obstacles: quadrant names (corners), every dot; then greedy label placement, biggest money first */
    const qn: { q: Quad; x: number; y: number; anchor: "start" | "end" }[] = [
      { q: "new", x: P.l + 4, y: P.t + 12, anchor: "start" }, { q: "lead", x: W - P.r - 4, y: P.t + 12, anchor: "end" },
      { q: "lag", x: P.l + 4, y: H - P.b - 6, anchor: "start" }, { q: "fade", x: W - P.r - 4, y: H - P.b - 6, anchor: "end" },
    ];
    const obst: Box[] = qn.map((q) => { const w = QUAD_WORD[q.q].length * CH; return { x: q.anchor === "start" ? q.x : q.x - w, y: q.y - 11, w, h: LH }; });
    const dots = pts.map((r) => ({ r, cx: X(r.rel20!), cy: Y(r.rel5!), rad: R(r.sector) }));
    for (const d of dots) obst.push({ x: d.cx - d.rad, y: d.cy - d.rad, w: d.rad * 2, h: d.rad * 2 });
    const zx = X(0), zy = Y(0);
    const placed: Box[] = [];
    const labels = new Map<string, { x: number; y: number; anchor: "start" | "end" | "middle" }>();
    for (const d of [...dots].sort((a, b) => b.rad - a.rad)) {
      const t = shortSector(d.r.sector), w = t.length * CH + 2, g = d.rad + 3;
      const cand: { x: number; y: number; anchor: "start" | "end" | "middle"; bx: number }[] = [
        { x: d.cx + g, y: d.cy + 4, anchor: "start", bx: d.cx + g }, { x: d.cx - g, y: d.cy + 4, anchor: "end", bx: d.cx - g - w },
        { x: d.cx, y: d.cy - g - 2, anchor: "middle", bx: d.cx - w / 2 }, { x: d.cx, y: d.cy + g + 11, anchor: "middle", bx: d.cx - w / 2 },
        { x: d.cx + g - 2, y: d.cy - g + 1, anchor: "start", bx: d.cx + g - 2 }, { x: d.cx + g - 2, y: d.cy + g + 8, anchor: "start", bx: d.cx + g - 2 },
        { x: d.cx - g + 2, y: d.cy - g + 1, anchor: "end", bx: d.cx - g + 2 - w }, { x: d.cx - g + 2, y: d.cy + g + 8, anchor: "end", bx: d.cx - g + 2 - w },
      ];
      let best = cand[0]!, score = Infinity;
      for (const c of cand) {
        const b: Box = { x: c.bx, y: c.y - 11, w, h: LH };
        const out = (b.x < 0 ? -b.x : 0) + (b.x + b.w > W ? b.x + b.w - W : 0) + (b.y < 0 ? -b.y : 0) + (b.y + b.h > H ? b.y + b.h - H : 0);
        const own = { x: d.cx - d.rad, y: d.cy - d.rad, w: d.rad * 2, h: d.rad * 2 };
        const q = quadOf(d.r.rel20!, d.r.rel5!), right = q === "lead" || q === "fade", top = q === "lead" || q === "new";
        const cross = (right ? Math.max(0, zx - b.x) : Math.max(0, b.x + b.w - zx)) * LH + (top ? Math.max(0, b.y + b.h - zy) : Math.max(0, zy - b.y)) * w;
        const s = out * 40 + cross * 2 + [...placed, ...obst].reduce((a, o) => (o.x === own.x && o.y === own.y && o.w === own.w ? a : a + overlap(b, o)), 0);
        if (s < score) { score = s; best = c; if (s === 0) break; }
      }
      placed.push({ x: best.bx, y: best.y - 11, w, h: LH });
      labels.set(d.r.sector, { x: best.x, y: best.y, anchor: best.anchor });
    }
    return { X, Y, P, dots, labels, qn, x0, x1, y0, y1 };
  }, [W, H, pts, money]);

  if (!rows.length) return <p className="t2-grey" data-el="M2-SEC">Sector history not in the edge file yet.</p>;
  const d = rows[0]!.dates; const tails = rows.some((r) => r.tail.length >= 2);
  return (
    <div className="m2-rot" data-el="M2-SEC" data-tails={tails ? String(TAIL_N) : "0"}>
      <p className="t2-list-h" data-rank-header>sorted by lead over Nifty 500 · all states (no per-mood data yet)</p>
      <div className="m2-rmood" aria-hidden="true" data-chart-label title="Market mood each of the last 20 sessions (mood_calendar, large-cap basis)">
        <span className="m2-mood">{d.map((x) => { const m = moodOf?.(x) ?? null; return <i key={x} data-mood={m ?? "none"} className={m ? `m-${m}` : "m-none"} title={`${x}: ${m ?? "mood not recorded"}`} />; })}</span>
        <span>mood, 20 sessions</span>
      </div>
      <div ref={ref} className="m2-rplot" style={{ height: H }}>
        {geo && (
          <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Sector rotation map: ${pts.map((r) => `${r.sector} ${QUAD_WORD[quadOf(r.rel20!, r.rel5!)]}`).join(", ")}`}>
            {(() => { const zx = geo.X(0), zy = geo.Y(0), L = geo.P.l, T = geo.P.t, Rr = W - geo.P.r, B = H - geo.P.b; return (
              <g className="m2-rq">
                <rect className="q-new" x={L} y={T} width={zx - L} height={zy - T} /><rect className="q-lead" x={zx} y={T} width={Rr - zx} height={zy - T} />
                <rect className="q-lag" x={L} y={zy} width={zx - L} height={B - zy} /><rect className="q-fade" x={zx} y={zy} width={Rr - zx} height={B - zy} />
                <line className="m2-rz" x1={L} x2={Rr} y1={zy} y2={zy} /><line className="m2-rz" x1={zx} x2={zx} y1={T} y2={B} />
                <text className="m2-rax" x={Rr} y={H - 5} textAnchor="end" data-chart-label>→ lead over Nifty 500, 20 sessions · ↑ lead, last 5 sessions</text>
              </g>); })()}
            {geo.qn.map((q) => <text key={q.q} className={`m2-rqn q-${q.q}`} x={q.x} y={q.y} textAnchor={q.anchor} data-chart-label data-quad-name={q.q}>{QUAD_WORD[q.q]}</text>)}
            {geo.dots.map(({ r, cx, cy, rad }) => { const q = quadOf(r.rel20!, r.rel5!); const tp = r.tail.map((t) => `${geo.X(t.x).toFixed(1)},${geo.Y(t.y).toFixed(1)}`);
              return r.tail.length >= 2 ? <g key={"t" + r.sector} className="m2-rtail" aria-hidden="true"><polyline points={tp.join(" ")} />{tp.slice(0, -1).map((p, i) => { const [a, b] = p.split(","); return <circle key={i} cx={a} cy={b} r={1.6} />; })}</g> : null; })}
            {geo.dots.map(({ r, cx, cy, rad }) => { const q = quadOf(r.rel20!, r.rel5!); const lb = geo.labels.get(r.sector)!; const cr = money.get(r.sector);
              const title = `${r.sector} (${r.n} stocks on the map${cr != null ? `, ₹${Math.round(cr).toLocaleString("en-IN")} Cr a day` : ""}): ${QUAD_WORD[q]}. Lead over the Nifty 500: ${sg(r.rel20)} points over 20 sessions, ${sg(r.rel5)} over 5 sessions. Today vs the index: ${sg(r.today, 2)} points (sector return minus the Nifty 500; the map's "today" is the plain return). Tail: ${r.tail.map((t) => `${t.date} (${sg(t.x)}, ${sg(t.y)})`).join(" → ") || "no history"}. edge.json idx.sectors, money-weighted.${r.small ? " Fewer than 5 stocks: not ranked." : ""}`;
              return (
                <g key={r.sector} className={`m2-rdot q-${q}${r.small ? " is-small" : ""}`} data-sector={r.sector} data-x={r.rel20!.toFixed(3)} data-y={r.rel5!.toFixed(3)} data-quad={q} data-tail={r.tail.length} data-unranked={r.small ? "true" : "false"} data-r={rad.toFixed(1)}
                  role="button" tabIndex={0} onClick={() => onOpen(r.sector)} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onOpen(r.sector); } }}>
                  <title>{title}</title>
                  <circle cx={cx} cy={cy} r={rad} />
                </g>
              );
            })}
            <g className="m2-rlabs">{geo.dots.map(({ r }) => { const lb = geo.labels.get(r.sector)!; const q = quadOf(r.rel20!, r.rel5!); return <text key={"l" + r.sector} x={lb.x} y={lb.y} textAnchor={lb.anchor} className={`m2-rlab q-${q}`} data-chart-label data-label-for={r.sector} onClick={() => onOpen(r.sector)}>{shortSector(r.sector)}</text>; })}</g>
          </svg>
        )}
      </div>
      <p className="m2-foot" data-chart-label>dot size = money traded a day · {tails ? `tail = last ${TAIL_N} sessions` : "no tail: fewer than two sessions of history"} · click to open</p>
    </div>
  );
}
