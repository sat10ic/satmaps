import { useEffect, useMemo, useRef, useState } from "react";
import * as Plot from "@observablehq/plot";
import { twAvg } from "@/lib/groupStats";
import { PERIODS, type Period, type Row, type Slice } from "@/lib/todaySlice";
import { Tv } from "@/theme/theme";

/* LAB > Retired MAP views (UX overhaul brief 6, 8 Nov 2026): the CLASSIC sector dot plot, moved off MAP unchanged in data and
   click-to-open behaviour. The CLASSIC treemap (every tile labelled with its value) is retired too: those values are in MAP's
   READ ALL VALUES table and the tile hovers keep every window. */
const unmapped = (s: string | null | undefined) => !s || s.startsWith("(") || s.includes("unmapped") || s.includes("lookup failed");
const INK = Tv.text, PAPER = Tv.card, MONO = Tv.ui;
const pbase = { style: { fontFamily: MONO, fontSize: "11.5px", background: "transparent", color: INK, overflow: "visible" } } as const;

export function RetiredMapViews() {
  const [open, setOpen] = useState(false);
  return <details className="cm-card lb-retired" onToggle={(e) => setOpen(e.currentTarget.open)}>
    <summary>Retired MAP views · moved 8 Nov 2026</summary>
    {open && <RetiredMapContent />}
  </details>;
}

/* The sector tree the way MAP built it: mapped stocks with 20-day turnover, money-weighted per sector. */
function sectorTree(rows: Row[]): { sec: string; ret: Record<string, number | null> }[] {
  const ok = rows.filter((r) => !unmapped(r.ind) && !unmapped(r.sector) && r.adtvCr != null && r.adtvCr > 0);
  const by = new Map<string, Row[]>();
  for (const r of ok) { const a = by.get(r.sector) ?? []; a.push(r); by.set(r.sector, a); }
  return [...by.entries()].map(([sec, rs]) => {
    const ret: Record<string, number | null> = {};
    for (const p of PERIODS) ret[p] = twAvg(rs.map((r) => [(r.ret as Record<string, number | null>)[p as Period] ?? null, r.adtvCr] as [number | null, number | null]));
    return { sec, ret };
  });
}

function RetiredMapContent() {
  const [slice, setSlice] = useState<Slice | null>(null);
  useEffect(() => {
    fetch("/data/today_slice.json").then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); })
      .then(setSlice).catch(() => setSlice(null));
  }, []);
  const tree = useMemo(() => (slice ? sectorTree(slice.rows) : []), [slice]);
  if (!slice) return <p>Loading the retired MAP views…</p>;
  return <>
    <p>CLASSIC sector dot plot: one row per sector, dots for 1D, 1M and 3M, sorted by 1M. Data unchanged; the click-to-open of the sector label is kept on MAP.</p>
    <SectorDots tree={tree} onOpen={() => {}} />
    <p>CLASSIC treemap (every tile labelled with its value) and the NEW / CLASSIC switch were retired from MAP. Every value is in MAP's READ ALL VALUES table.</p>
  </>;
}

function PlotBox({ make, deps }: { make: () => Element; deps: unknown[] }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => { const el = ref.current; if (!el) return; const p = make(); el.replaceChildren(p); return () => p.remove(); // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return <div ref={ref} />;
}

/* Which sectors lead over 1D / 1M / 3M? One row per sector, three windows on one shared % axis. */
export function SectorDots({ tree, onOpen }: { tree: { sec: string; ret: Record<string, number | null> }[]; onOpen: (s: string) => void }) {
  const rows = [...tree].sort((a, b) => (b.ret["1M"] ?? -99) - (a.ret["1M"] ?? -99));
  const pts = rows.flatMap((r) => (["1D", "1M", "3M"] as const).map((w) => ({ sec: r.sec, w, v: r.ret[w] }))).filter((p) => p.v != null) as { sec: string; w: string; v: number }[];
  const short = (s: string) => (s.length > 22 ? s.slice(0, 21) + "…" : s);
  return (
    <div className="mp-panel"><h4>Which sectors lead? (CLASSIC dot plot)</h4><div className="mp-psub">Money-weighted return · <i className="mp-k1" />1D <i className="mp-k2" />1M <i className="mp-k3" />3M · sorted by 1M</div>
      <PlotBox deps={[tree]} make={() => { const svg = Plot.plot({ ...pbase, width: 386, height: 26 * rows.length + 30, marginLeft: 176, marginRight: 14, marginTop: 6,
        x: { grid: true, label: null, tickFormat: (v: number) => `${v > 0 ? "+" : ""}${v}%`, ticks: 5 }, y: { domain: rows.map((r) => r.sec), label: null, tickFormat: short, tickSize: 0 },
        marks: [Plot.ruleX([0], { stroke: INK }), Plot.ruleY(rows, { y: "sec", x1: (r: { ret: Record<string, number | null> }) => Math.min(...(["1D", "1M", "3M"].map((w) => r.ret[w] ?? 0))), x2: (r: { ret: Record<string, number | null> }) => Math.max(...(["1D", "1M", "3M"].map((w) => r.ret[w] ?? 0))), stroke: Tv.g4 }),
          Plot.dot(pts, { x: "v", y: "sec", r: (p: { w: string }) => (p.w === "3M" ? 2.5 : 5), fill: (p: { w: string }) => (p.w === "1D" ? INK : PAPER), stroke: INK, strokeWidth: (p: { w: string }) => (p.w === "3M" ? 1 : 1.2), tip: true, title: (p: { sec: string; w: string; v: number }) => `${p.sec}\n${p.w} ${p.v > 0 ? "+" : ""}${p.v.toFixed(1)}%` })] });
        svg.querySelectorAll("[aria-label='y-axis tick label'] text").forEach((t, i) => { (t as SVGElement).style.cursor = "pointer"; t.addEventListener("click", () => onOpen(rows[i]!.sec)); }); return svg; }} />
    </div>
  );
}
