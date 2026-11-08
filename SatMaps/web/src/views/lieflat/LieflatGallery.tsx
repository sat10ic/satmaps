/* Side-by-side harness (open /#lieflat): every ported lieflat component rendered with the SAME demo data as its gallery card in
   ~/.claude/skills/lieflat-charts/templates/{basics,lupi,glance}-gallery.html, so the port can be compared to the template one to one.
   Titles / subtitles / source lines are the gallery's own (card anatomy, SKILL.md section 2). Not linked from the app navigation. */
import { ChartCard, rnd } from "@/components/lieflat/core";
import { F11TickGauge } from "@/components/lieflat/F11TickGauge";
import { F5TickRows } from "@/components/lieflat/F5TickRows";
import { F8PlumbScatter } from "@/components/lieflat/F8PlumbScatter";
import { F10DotHeat } from "@/components/lieflat/F10DotHeat";
import { F12DumbbellQueue } from "@/components/lieflat/F12DumbbellQueue";
import { F2HairlineLine } from "@/components/lieflat/F2HairlineLine";
import { F17Candlestick, type CandleBar } from "@/components/lieflat/F17Candlestick";
import { L3BarcodeLollipop, type L3Day } from "@/components/lieflat/L3BarcodeLollipop";
import { G15JitterStrip } from "@/components/lieflat/G15JitterStrip";
import { G21RankStrip } from "@/components/lieflat/G21RankStrip";
import { G4DotWaffle, type WaffleSeg } from "@/components/lieflat/G4DotWaffle";
import { F13NestedTreemap, type TmBlock } from "@/components/lieflat/F13NestedTreemap";
import { squarify } from "@/views/map/MapScreen";
import { LAD5 } from "@/components/lieflat/core";
import "@/views/today/newsprint_screens.scoped.css";

const MON_D = (d: number) => `2026-06-${String(d + 1).padStart(2, "0")}`;
const W = { width: 540 } as const;

function Demo() {
  // F2 · thirty days of sign-ups (basics B2)
  const dates30 = Array.from({ length: 30 }, (_, d) => MON_D(d)), vals30 = dates30.map((_, d) => 46 + 22 * Math.sin(d / 4.6) + 14 * Math.sin(d / 2.1) + rnd(d + 1, 5) * 12);
  // F17 · six weeks of the token (basics F17)
  const bars: CandleBar[] = []; let px = 52;
  for (let d = 0; d < 30; d++) { const drift = d < 10 ? 0.4 : d < 18 ? -1.5 : 1.3, o = px, c = Math.max(30, o + drift + (rnd(d + 1, 3) - 0.5) * 4.6), h = Math.max(o, c) + rnd(d + 2, 7) * 2.6, l = Math.min(o, c) - rnd(d + 3, 11) * 2.6; bars.push({ d: `Day ${d + 1}`, o, h, l, c }); px = c; }
  // L3 · ninety days as a barcode (lupi L3)
  const days90: L3Day[] = Array.from({ length: 90 }, (_, d) => { const v = 95 + 55 * Math.sin(d / 9.5) + 30 * Math.sin(d / 3.7) + rnd(d + 1, 5) * 40, we = d % 7 === 5 || d % 7 === 6; return { d: `Day ${d + 1}`, v, cls: we ? null : 2, title: `Day ${d + 1}: ${Math.round(v)}k peak` }; });
  // F10 · when support gets loud
  const DAY = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"];
  const heat = DAY.map((label, i) => ({ key: label, label, values: Array.from({ length: 12 }, (_, j) => { const day = i < 5 ? 1 : 0.32, hour = Math.exp(-((j - 4.6) ** 2) / 7) + 0.7 * Math.exp(-((j - 8.4) ** 2) / 5); return Math.round(day * hour * 22 * (0.6 + rnd(i * 12 + j + 1, j + 3) * 0.8)); }) }));
  // F8 · price against satisfaction
  const P: [string, number, number][] = [["Editor", 72, 86], ["Boards", 58, 74], ["Docs", 44, 79], ["Chat", 38, 62], ["Flows", 66, 58], ["Vault", 82, 71], ["Pages", 28, 55], ["Sync", 52, 49], ["Grid", 88, 44], ["Views", 20, 68], ["Hub", 76, 32], ["Forms", 34, 38]];
  const best = P.reduce((a, b) => (b[2] > a[2] ? b : a)), worst = P.reduce((a, b) => (b[2] < a[2] ? b : a));
  // F12 · onboarding
  const DB: [string, number, number][] = [["INVITE FLOW", 14, 6], ["FIRST BOARD", 19, 9], ["IMPORT DATA", 26, 13], ["TEAM SETUP", 31, 21], ["GO LIVE", 38, 30]];
  // G15 jitter (priority classes)
  const cats = ["P0 CRITICAL", "P1 HIGH", "P2 NORMAL", "P3 LOW"];
  const mk = (ci: number, n: number, median: number, spread: number, outliers: number) => Array.from({ length: n }, (_, i) => { const u = rnd(i + 1, ci + 1), v = rnd(i + 7, ci + 3); let x = median + (u - 0.5) * spread * 2 + (v > 0.5 ? u * spread * 0.6 : 0); if (i < outliers) x = median + spread * 2.2 + u * spread * 3; x = Math.max(0.2, x); return { key: `${ci}-${i}`, x, title: `${cats[ci]}: ${x.toFixed(1)}h to resolve` }; });
  const groups = [mk(0, 38, 0.8, 0.5, 2), mk(1, 64, 2.4, 1.1, 3), mk(2, 110, 6.5, 2.4, 4), mk(3, 72, 14, 4.5, 3)].map((pts, i) => ({ key: String(i), label: cats[i]!, pts }));
  // G21 rank strip
  const RANKS: [string, number[]][] = [["Flows", [5, 3, 2, 1, 1, 1]], ["Editor", [1, 1, 1, 2, 2, 2]], ["Boards", [2, 2, 3, 3, 3, 4]], ["Vault", [4, 5, 5, 4, 4, 3]], ["Docs", [3, 4, 4, 5, 5, 5]]];
  const rows = [...RANKS].sort((a, b) => a[1][5]! - b[1][5]!).map(([label, ranks]) => ({ key: label, label, ranks, title: `${label}: ranks ${ranks.join(", ")}` }));
  // G4 waffle
  const SRC: [string, number][] = [["Search", 34], ["Referral", 27], ["Social", 18], ["Partners", 12], ["Paid", 9]];
  const segs: WaffleSeg[] = SRC.map(([label, n], g) => ({ key: label, label, fill: LAD5[g]!, dots: Array.from({ length: n }, (_, k) => ({ key: `${label}${k}`, title: `${label}: one of ${n} in 100` })) }));
  // F13 treemap
  const TM = [["PRODUCT · 50%", [["Core app", 260], ["Collaboration", 190], ["Search", 110], ["Mobile", 80]]], ["PLATFORM · 31%", [["AI systems", 170], ["Data infra", 120], ["APIs", 105]]], ["GROWTH · 19%", [["Acquisition", 90], ["Retention", 80], ["Onboarding", 75]]]] as const;
  const TW = 1100, TH = 320, top = squarify(TM.map(([t, ch]) => ({ t, ch, v: ch.reduce((a, c) => a + c[1], 0) })), { x: 0, y: 0, w: TW, h: TH });
  const blocks: TmBlock[] = top.map((b) => ({ key: b.t, title: b.t, rect: { x: b.x + 2, y: b.y + 2, w: b.w - 4, h: b.h - 4 } }));
  const tiles = top.flatMap((b) => squarify(b.ch.map(([name, v]) => ({ key: name, name, v })), { x: b.x + 4, y: b.y + 26, w: b.w - 8, h: b.h - 30 }).map((t) => ({ ...t, x: t.x, y: t.y })));
  return (
    <div style={{ padding: 24, background: "var(--card)", display: "grid", gridTemplateColumns: "540px 540px", gap: 28, alignItems: "start" }}>
      <div style={W}><ChartCard id="F11" title="How far to the quarter's goal" sub="one tick = one percent of target · inked = earned · the dial reads left to right" src="TICK GAUGE · MONO-BASIC · QUARTERLY TARGET">
        <F11TickGauge value={73} center="73%" sub="27 TICKS TO GO" marks={[{ v: 25, label: "25" }, { v: 50, label: "50" }, { v: 75, label: "75" }, { v: 100, label: "100" }]} r={104} /></ChartCard></div>
      <div style={W}><ChartCard id="F5" title="Six teams, shipped and counted" sub="one tick = one release this quarter · the row is a queue, not a bar" src="TICK ROWS · MONO-BASIC · RELEASE LOG">
        <F5TickRows rows={[["PLATFORM", 34], ["GROWTH", 28], ["MOBILE", 22], ["INFRA", 17], ["ML", 11], ["DESIGN", 8]].map(([label, value]) => ({ key: String(label), label: String(label), value: Number(value), title: `${label}: ${value} releases` }))} unitCount={34} labelW={104} rowH={44} /></ChartCard></div>
      <div style={W}><ChartCard id="F8" title="Price against satisfaction, twelve products" sub="every dot hangs a plumb line to the floor · read x by the line, y by the height" src="PLUMB SCATTER · MONO-BASIC · PRODUCT PANEL">
        <F8PlumbScatter pts={P.map(([label, x, y]) => ({ key: label, label: `${label} · ${y}`, x, y, hero: label === best[0] || label === worst[0], title: `${label}: price ${x}, satisfaction ${y}` }))} xDomain={[0, 100]} yDomain={[20, 100]} xTicks={[]} yTicks={[]} xLo="CHEAP" xHi="PREMIUM" yCaption="HAPPIER ↑" height={320} /></ChartCard></div>
      <div style={W}><ChartCard id="F10" title="When support gets loud" sub="7 days × 12 hours · dot area = tickets · biggest cell labeled · silence stays visible" src="DOT HEAT · MONO-BASIC · SUPPORT DESK">
        <F10DotHeat rows={heat} colLabels={Object.fromEntries(Array.from({ length: 6 }, (_, k) => [k * 2, `${8 + k * 2}:00`]))} rowH={30} colW={27} labelW={50} rLimit={5.9} rowLines={false} title={(r, j, v) => `${r.label} ${8 + j}:00: ${v} tickets`} /></ChartCard></div>
      <div style={W}><ChartCard id="F12" title="Onboarding, before and after the redesign" sub="hollow dot = before · solid dot = after · beads on the track = minutes saved, countable" src="DUMBBELL QUEUE · MONO-BASIC · UX TIMING">
        <F12DumbbellQueue rows={DB.map(([label, from, to]) => ({ key: label, label, from, to, title: `${label}: ${from} min to ${to} min` }))} domain={[4, 40]} unit={1} rowH={46} labelW={108} ticks={[]} fromWord="before" toWord="after" /></ChartCard></div>
      <div style={W}><ChartCard id="F2" title="Thirty days of sign-ups" sub="one dot = one day · hollow = weekend · the barcode floor keeps the calendar honest" src="HAIRLINE LINE · MONO-BASIC · GROWTH">
        <F2HairlineLine dates={dates30} series={[{ key: "s", label: "", values: vals30, hero: true }]} height={300} dots="all" peaks={2} yTicks={0} hollowAt={(d) => d % 7 === 5 || d % 7 === 6} fmt={(v) => String(Math.round(v))} xLabels={{ 0: "JUN 1", 14: "JUN 15", 29: "JUN 30" }} /></ChartCard></div>
      <div style={W}><ChartCard id="F17" title="Six weeks of the token, candle by candle" sub="body = open to close · wick = the day's full reach · ink = closed down · hollow = closed up" src="CANDLESTICK · MONO-BASIC · MARKET DATA">
        <F17Candlestick bars={bars} width={500} height={320} ml={44} mr={16} mt={44} mb={36} fmt={(v) => `$${Math.round(v)}`} xTicks={[0, 5, 10, 15, 20, 25].map((i, k) => ({ i, t: `W${k + 1}` }))} /></ChartCard></div>
      <div style={{ gridColumn: "1 / -1" }}><ChartCard id="L3" title="Ninety days as a barcode" sub="peak concurrent users, daily · Apr – Jun 2026 · hollow = weekend peak" src="BARCODE LOLLIPOP · MONO-EDITORIAL · LIVE OPS">
        <L3BarcodeLollipop days={days90} h={300} marginL={18} marginR={18} peaks={3} fmt={(v) => `${Math.round(v)}k`} domain={[40, 230]} /></ChartCard></div>
      <div style={W}><ChartCard id="G15" title="Response times, spread out" sub="one dot = one ticket · rows = priority · hours to resolve" src="JITTER STRIP · MONO-GLANCE · TICKETING">
        <G15JitterStrip groups={groups} domain={[0, 30]} ticks={[0, 5, 10, 15, 20, 25, 30]} tickFmt={(v) => `${v}h`} axisName="HOURS TO RESOLVE" rowH={56} /></ChartCard></div>
      <div style={W}><ChartCard id="G21" title="Flows climbs to the top" sub="one row per product, one cell per quarter · darker = higher rank · a bar race you can print" src="RANK STRIP · MONO-GLANCE · BILLING">
        <G21RankStrip items={rows} colLabels={["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]} cuts={[1, 2, 3, 4]} labelW={96} cw={34} ch={30} gap={4} /></ChartCard></div>
      <div style={W}><ChartCard id="G4" title="Where sign-ups come from" sub="one dot = one percent of sign-ups · five channels" src="DOT WAFFLE · MONO-GLANCE · ACQUISITION">
        <G4DotWaffle segs={segs} cols={10} cell={21} legendW={150} /></ChartCard></div>
      <div style={{ gridColumn: "1 / -1" }}><ChartCard id="F13" title="Where the work went" sub="1,280 shipped hours · area = effort · parent bands preserve the product hierarchy" src="NESTED TREEMAP · MONO-BASIC · WORK PORTFOLIO">
        <F13NestedTreemap width={TW} height={TH} blocks={blocks} tiles={tiles} fill={() => "var(--grey-5)"} dark={() => true} name={(t) => t.name} value={(t) => `${t.v} h`} aria={(t) => `${t.name} ${t.v} hours`} onTile={() => undefined} /></ChartCard></div>
    </div>
  );
}
export function LieflatGallery() { return <div className="sm-root" style={{ minHeight: "100vh", background: "var(--card)" }}><Demo /></div>; }
