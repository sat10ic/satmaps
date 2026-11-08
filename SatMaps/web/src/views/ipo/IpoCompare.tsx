/* Before/after for the analytics tiles: the same question drawn the old way (Observable Plot) and the new way
   (ECharts / diagram-design), newsprint-styled. Open /#ipo-compare. Screenshot: audit_20261010/ipo_rebuild/analytics_before_after.png */
import { useEffect, useState, type ReactNode } from "react";
import { NP, VERDICT_FILL } from "@/lib/echart";
import { Plot, PlotBox, base } from "../today/edge/EdgeDrawer";
import { CohortChart, DistChart, Funnel, ShapeTree, FUNNEL, distRows, type IpoData, type IpoItem } from "./IpoScreen";
import "../today/newsprint_screens.scoped.css";
import "../today/edge/edge.css";
import "./ipo.css";

export function IpoCompare() {
  const [D, setD] = useState<IpoData | null>(null);
  useEffect(() => { fetch("/data/ipo.json").then((r) => r.json()).then(setD); }, []);
  if (!D) return <div aria-busy="true">Loading…</div>;
  const L = D.items.filter((x) => x.kind === "ipo");
  const R = distRows(L);
  const shapes = Object.entries(L.reduce<Record<string, number>>((a, x) => { if (x.shape) a[x.shape] = (a[x.shape] ?? 0) + 1; return a; }, {})).map(([s, n]) => ({ s, n }));
  const checks = ["Above issue", "Above listing-day high", "Base formed", "Near buy point", "Tradeable"].map((k, i) => ({ k, n: L.filter((x: IpoItem) => x.age >= 5 && x.checks[i]![1]).length }));
  const row = (q: string, before: (w: number) => Element, after: ReactNode, why: string) => (
    <>
      <div className="ip-tile"><h5>BEFORE · OBSERVABLE PLOT</h5><h4>{q}</h4><PlotBox make={before} deps={[D]} /></div>
      <div className="ip-tile"><h5>AFTER · {why}</h5><h4>{q}</h4>{after}</div>
    </>);
  return (
    <div className="ip-cmp sm-root">
      <h2>IPO analytics tiles: before (Plot) vs after (ECharts / diagram-design), same data · session {D.session}</h2>
      {row("Are IPOs working? Middle return since listing, by listing month", (w) => Plot.plot({ ...base, width: w, height: 200, marginLeft: 44, y: { grid: true, label: "%" }, x: { label: null },
        marks: [Plot.barY(D.cohort, { x: "m", y: "ret", fill: NP.grey }), Plot.ruleY([0])] }), <CohortChart D={D} />, "ECHARTS BAR + MARKET TICK, COLOURED BY BEAT/LAG, COUNTS ON AXIS")}
      {row("How close to a buy point?", (w) => Plot.plot({ ...base, width: w, height: 200, marginLeft: 44, x: { label: "% vs buy point" }, y: { axis: null },
        marks: [Plot.dot(R, { x: "x", fill: (r: { v: string }) => VERDICT_FILL[r.v], stroke: NP.ink, r: 4 }), Plot.ruleX([0])] }), <DistChart L={L} onBrush={() => undefined} />, "ECHARTS STRIP BY VERDICT, BUY-ZONE BAND, BRUSH → LIST")}
      {row("Where do IPOs drop out?", (w) => Plot.plot({ ...base, width: w, height: 200, marginLeft: 160, x: { grid: true, label: "IPOs passing" }, y: { label: null },
        marks: [Plot.barX(checks, { y: "k", x: "n", fill: NP.grey }), Plot.ruleX([0])] }), <Funnel L={L} pick={() => undefined} />, `DIAGRAM-DESIGN PROCESS FUNNEL (${FUNNEL.length} STEPS, CUMULATIVE)`)}
      {row("Which base shapes, and which verdicts?", (w) => Plot.plot({ ...base, width: w, height: 200, marginLeft: 130, x: { grid: true, label: "IPOs" }, y: { label: null },
        marks: [Plot.barX(shapes, { y: "s", x: "n", fill: NP.grey, sort: { y: "-x" } })] }), <ShapeTree L={L} pick={() => undefined} />, "ECHARTS TREEMAP, SHAPE → VERDICT")}
    </div>
  );
}