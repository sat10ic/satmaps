/* Stock panel + group panel additions for Leaders & Setups: 8-tick trend template, base anatomy (VCP / tight closes),
   RS line new-high status, momentum burst, and the RS-line pane drawn under the Deepvue bars. */
import { Plot, base, tip, md, BLUE, INK, GREY, PAPER, UP, type Series } from "../edge/EdgeDrawer";
import { HELP, baseText, ttLabel, type Leaders, type RsSeries, type GroupTT } from "@/lib/leaders";
import "./leaders.css";
import { Tv } from "@/theme/theme";

export function StockSetups({ sym, L }: { sym: string; L: Leaders | null }) {
  const x = L?.stocks[sym]; if (!L || !x) return null;
  const V = x.vcp, B = x.mb;
  return (
    <div className="ls-panel" aria-label="Leaders and setups">
      <div className="ls-box" title={HELP.tt + ` ${x.fromHi.toFixed(1)}% under the high.`}>
        <h4><span>Trend template</span><span className="ls-big">{ttLabel(x)}</span></h4>
        <div className="ls-eight" aria-label="Eight trend checks">{x.tt.map(([k, ok]) => <span key={k} className={ok === null ? "na" : ok ? "ok" : "no"} title={k}><i />{k.replace(/Price above /i, "").replace(/-day/g, "").replace(/the 52-week /g, "").slice(0, 12)}</span>)}</div>
      </div>
      <div className="ls-box" title={HELP.ready}>
        <h4><span>Base</span><span>{V?.ready ? <b className="ls-up">READY</b> : V?.contracting ? "CONTRACTING" : ""}</span></h4>
        {V && V.depths.length ? <svg className="ls-depths" width="180" height={V.depths.length * 18} role="img" aria-label={baseText(V)}>{V.depths.map((d, i) => <g key={i}><rect x="28" y={i * 18} height="12" width={Math.max(4, d / Math.max(...V.depths) * 110)} fill={i === V.depths.length - 1 ? Tv.sky : Tv.text} /><text x="0" y={i * 18 + 10} className="ls-ax">{i + 1}</text><text x="148" y={i * 18 + 10} className="ls-ax">{d.toFixed(0)}%</text></g>)}</svg> : <div className="ls-big">—</div>}
        {V?.dry != null && <svg className="ls-dry" width="180" height="22" role="img" aria-label={`volume ${Math.round(V.dry * 100)}% of usual`}><text x="0" y="10" className="ls-ax">vol</text><rect x="28" y="4" width="110" height="8" fill={Tv.sunken} /><rect x="28" y="4" width={Math.min(110, V.dry * 110)} height="8" fill={V.dry <= 0.85 ? Tv.up : Tv.text} /><line x1={28 + 0.85 * 110} x2={28 + 0.85 * 110} y1="0" y2="16" stroke={Tv.down} strokeWidth="1.5" /><text x="148" y="12" className="ls-ax">dry</text></svg>}
      </div>
      <div className="ls-box" title={HELP.rsnh}>
        <h4><span>Relative strength line</span><span>{x.rsBefore ? <b style={{ color: BLUE }}>NEW HIGH FIRST</b> : x.rsNh ? "NEW HIGH" : ""}</span></h4>
        <div className="ls-big" title={x.rsBefore ? `RS new high before price on ${md(x.rsNhDay!)}` : "No RS new high in 10 days"}>{x.rsChg20 != null ? `${x.rsChg20 > 0 ? "+" : ""}${x.rsChg20}%` : "—"}</div>
        <h4 style={{ marginTop: 8 }}><span>Momentum burst</span><span>{B ? <b className="ls-up">{B.ago === 0 ? "TODAY" : md(B.d)}</b> : ""}</span></h4>
        <div className="ls-big" title={B ? `${B.kind} · close at ${Math.round(B.dcr * 100)}% of the range` : "No burst in 3 sessions"}>{B ? `${B.ch > 0 ? "+" : ""}${B.ch}%` : "—"}</div>
      </div>
    </div>
  );
}

/* RS line pane aligned with the hero bars (same x = index from `from`, same margins). */
export function rsPane(S: Series, from: number, w: number, mL: number, mR: number, R: RsSeries) {
  const pos = new Map(R.d.map((d, i) => [d, i]));
  const P = S.d.slice(from).map((d, i) => { const k = pos.get(d); return { i, d, v: k != null ? R.rs[k] ?? null : null, nh: R.nh.includes(d), pnh: R.pnh.includes(d) }; }).filter((p) => p.v != null) as { i: number; d: string; v: number; nh: boolean; pnh: boolean }[];
  const NH = P.filter((p) => p.nh), FIRST = NH.filter((p) => !P.some((q) => q.pnh && Math.abs(q.i - p.i) <= 0 ));
  const last = P[P.length - 1];
  return Plot.plot({ ...base, width: w, height: 80, marginTop: 6, marginBottom: 6, marginLeft: mL, marginRight: mR, x: { axis: null, domain: [-1, S.d.length - from] }, y: { axis: "left", ticks: 2, tickSize: 0, label: null, nice: true },
    marks: [Plot.lineY(P, { x: "i", y: "v", stroke: INK, strokeWidth: 1.5 }),
      Plot.dot(NH, { x: "i", y: "v", r: 3, fill: (p: { pnh: boolean }) => (p.pnh ? GREY : BLUE), stroke: INK, strokeWidth: 0.5 }),
      ...(last ? [Plot.text([last], { x: "i", y: "v", text: () => (FIRST.length ? "RS LINE · ● HIGH FIRST" : "RS LINE vs NIFTY 500"), dx: 8, textAnchor: "start", fontWeight: 700, fontSize: 11, fill: FIRST.length ? BLUE : INK, stroke: PAPER, strokeWidth: 3, paintOrder: "stroke" })] : []),
      Plot.tip(P, Plot.pointerX({ x: "i", y: "v", ...tip, title: (p: { d: string; v: number; nh: boolean; pnh: boolean }) => `${md(p.d)} RS line ${p.v.toFixed(1)}${p.nh ? (p.pnh ? "\nnew high (price too)" : "\nRS new high, price not") : ""}` }))] });
}

export function GroupTTLine({ g, name }: { g: GroupTT | undefined; name: string }) {
  if (!g || g.pct == null) return null;
  return <div className="ed-phase" title={`${g.pct}% of ${g.n} members pass all 8 checks${g.names.length ? `: ${g.names.join(", ")}` : ""}`}><span className="ed-phase-tag" style={{ background: g.pct >= 30 ? UP : Tv.sunken, color: g.pct >= 30 ? Tv.onSolid : Tv.text }}>{g.pct}% 8/8</span></div>;
}
