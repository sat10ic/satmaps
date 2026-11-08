import { useEffect, useState } from "react";
import { HoverTerm } from "@/components/HoverTerm";
import { plain } from "@/lib/plain";
import { loadJson } from "@/lib/fileMeta";
import "./flow-panel.css";

type Coverage = { status: string; reason?: string | null; source_asof?: string };
type CashValue = { net_cr: number | null; pct_turnover: number | null; z60: number | null };
type CashSession = { date: string; net_cr: number; pct_turnover: number | null; z: number | null };
type Position = Coverage & { long_pct?: number; client_long_pct?: number | null; bottom_decile?: boolean | null; covering_change_5d_pp?: number | null; sparkline?: { date: string; long_pct: number | null; p10: number | null }[] };
export type FlowPayload = {
  session: string; governance_banner: string; holistic_read: string | null;
  positioning: Position;
  cash: Coverage & { series?: { fii: CashValue; dii: CashValue }; daily_series?: { fii: CashSession[]; dii: CashSession[] } };
  cap_spread: Coverage & { value_pp?: number | null; sentence?: string; tiers?: { tier: string; return_pct: number | null; reason?: string | null }[] };
  blocks: Coverage & { net_by_turnover_tier_cr?: Record<string, number> | null; classified_blocks?: number };
  mf_category_cash: Coverage;
};
export type FlowUnit = "net_cr" | "pct_turnover";
export function cashText(value: number | null | undefined, unit: FlowUnit): string {
  return value == null ? "not available" : `${value >= 0 ? "+" : "−"}${Math.abs(value).toLocaleString("en-IN", { maximumFractionDigits: unit === "net_cr" ? 0 : 2 })}${unit === "net_cr" ? " ₹ cr" : "% turnover"}`;
}
function Uncovered({ reason, children = "This reading is not available yet." }: { reason?: string | null; children?: React.ReactNode }) {
  return <HoverTerm term="Coverage" detail={reason ?? "Observation unavailable"}>{children}</HoverTerm>;
}
function PositionSpark({ positioning: p }: { positioning: Position }) {
  const points = p.sparkline ?? [];
  const max = Math.max(1, ...points.flatMap((x) => [x.long_pct ?? 0, x.p10 ?? 0])) * 1.1;
  const y = (v: number) => 64 - v / max * 60;
  const x = (i: number) => 4 + i / Math.max(points.length - 1, 1) * 312;
  return <svg className="mf-spark" viewBox="0 0 320 68" role="img" aria-label="Foreign index futures long share; shaded band marks the lowest tenth of history so far">
    <title>{`FII index-futures long share. Expanding tenth-percentile threshold; as of each session. Vertical scale 0 to ${max.toFixed(1)}%.`}</title>
    {points.slice(1).map((v, j) => {
      const prev = points[j]!;
      return <g key={v.date}>
        {prev.p10 != null && v.p10 != null && <polygon className="mf-band" points={`${x(j)},64 ${x(j)},${y(prev.p10)} ${x(j + 1)},${y(v.p10)} ${x(j + 1)},64`} />}
        {prev.long_pct != null && v.long_pct != null && <line x1={x(j)} y1={y(prev.long_pct)} x2={x(j + 1)} y2={y(v.long_pct)} />}
      </g>;
    })}
    <line className="mf-axis" x1="4" y1="64" x2="316" y2="64" />
  </svg>;
}

export function FlowPanel({ data, initialUnit = "net_cr" }: { data?: FlowPayload | null; initialUnit?: FlowUnit }) {
  const [loaded, setLoaded] = useState<FlowPayload | null>(null);
  const [unit, setUnit] = useState<FlowUnit>(initialUnit);
  useEffect(() => { if (data === undefined) void loadJson<FlowPayload>("flow_panel.json").then(setLoaded); }, [data]);
  const doc = data === undefined ? loaded : data;
  if (!doc) return <section className="market-flow"><h2>Who is buying</h2><Uncovered reason="flow panel payload unavailable">Buying data is not available yet.</Uncovered></section>;
  const p = doc.positioning, cash = doc.cash.daily_series;
  const paired = (cash?.fii ?? []).flatMap(f => {
    const d = cash?.dii.find(d => d.date === f.date);
    return d ? [{ date: f.date, fii: f, dii: d }] : [];
  });
  const enough = doc.cash.status === "OK" && paired.length >= 20;
  const days = paired.slice(-20);
  const values = days.flatMap(d => [d.fii[unit], d.dii[unit]]).filter((v): v is number => v != null);
  const scale = Math.max(1, ...values.map(Math.abs));
  const y = (v: number) => 48 - v / scale * 42;
  const spread = doc.cap_spread.value_pp ?? (() => {
    const tiers = doc.cap_spread.tiers ?? [];
    const large = tiers.find(t => t.tier === "Large caps")?.return_pct;
    const small = tiers.find(t => t.tier === "Small caps")?.return_pct;
    return large == null || small == null ? null : large - small;
  })();
  const blockValues = Object.entries(doc.blocks.net_by_turnover_tier_cr ?? {});
  const blockMax = Math.max(1, ...blockValues.map(([,v]) => Math.abs(v)));
  return <section className="market-flow" aria-label="Who is buying" data-el="M-FLOW">
    <header><h2><HoverTerm term={`Session ${doc.session}`} detail={`${doc.governance_banner}. ${doc.holistic_read ?? "Flow context is incomplete for this session."}`}>Who is buying</HoverTerm></h2></header>
    <div className="mf-strip" data-el="M-FLOW-OI">
      <h3>Foreign index bets</h3>
      <HoverTerm term="FII index-futures long share" detail={`${plain("FII index-futures long share").hover} Exact long share: ${p.long_pct ?? "not available"}%. Lowest tenth active: ${p.bottom_decile ?? "not read"}. ${plain("bottom decile").hover} Client long share: ${p.client_long_pct ?? "not read"}%. ${p.reason ?? ""}`}>
        {p.long_pct == null ? "Foreign index bets are not available yet." : `Foreign funds ${p.bottom_decile === true ? "are unusually bearish on the index" : p.long_pct < 50 ? "have more bets against the index than for it" : "have more bets for the index than against it"}: ${Math.round(p.long_pct)} of every 100 bets are long today${p.bottom_decile === true ? ", in the lowest tenth of history" : ""}.`}
      </HoverTerm>
      <p><HoverTerm term="5-day change in long share" detail={`Covering description, never an entry signal. ${p.covering_change_5d_pp ?? "not available"} percentage points. ${p.reason ?? ""}`}>
        {p.covering_change_5d_pp == null ? "The change over 5 sessions is not available yet." : p.covering_change_5d_pp > 0 ? `They bought back ${p.covering_change_5d_pp.toFixed(1)} points over the last 5 sessions.` : p.covering_change_5d_pp < 0 ? `Their long share fell ${Math.abs(p.covering_change_5d_pp).toFixed(1)} points over the last 5 sessions.` : "Their long share is unchanged over 5 sessions."}
      </HoverTerm></p>
      {(p.sparkline?.filter(v => v.long_pct != null).length ?? 0) >= 2 ? <PositionSpark positioning={p} /> : <Uncovered reason={p.reason}>Not enough history to draw the line yet.</Uncovered>}
    </div>
    <div className="mf-strip" data-el="M-FLOW-CASH"><h3>Foreign vs domestic cash</h3>
      {enough ? <>
        <p>Daily net buying and selling over the last 20 paired sessions.</p>
        <div className="mf-toggle" role="group" aria-label="Cash flow units">{([['net_cr', '₹ cr'], ['pct_turnover', '% turnover']] as const).map(([key,label]) => <button type="button" key={key} aria-pressed={unit === key} onClick={() => setUnit(key)}>{label}</button>)}</div>
        <svg className="mf-paired" viewBox="0 0 440 100" role="img" aria-label="20 paired bars: foreign ink, domestic rust; positive above zero">
          {(['fii','dii'] as const).map(who => {
            const sorted = days.map(d => d[who][unit]).filter((v): v is number => v != null).sort((a,b) => a-b);
            if (sorted.length < 20) return null;
            const lo = sorted[1]!, hi = sorted[18]!;
            return <rect key={who} x="8" width="424" y={y(hi)} height={y(lo)-y(hi)} fill={who === 'fii' ? 'var(--ink)' : 'var(--down)'} opacity=".07"><title>{`${who === 'fii' ? 'Foreign' : 'Domestic'} usual band: observed central 90% of these 20 sessions; ${cashText(lo,unit)} to ${cashText(hi,unit)}`}</title></rect>;
          })}
          <line x1="8" x2="432" y1="48" y2="48" stroke="var(--ink)" />
          {days.map((d,i) => <g key={d.date}>{(['fii','dii'] as const).map((who,j) => {
            const row = d[who], v = row[unit];
            return v == null ? null : <rect className="mf-day" key={who} x={10+i*21+j*8} width="7" y={v >= 0 ? y(v) : 48} height={Math.max(.5,Math.abs(v)/scale*42)} fill={who === 'fii' ? 'var(--ink)' : 'var(--down)'}><title>{`${d.date} ${who === 'fii' ? 'Foreign' : 'Domestic'}: ${cashText(v,unit)}; z60: ${row.z ?? 'not available'}`}</title></rect>;
          })}</g>)}
        </svg><span className="mf-caption">Foreign: ink &middot; domestic: rust &middot; shaded: usual range in these 20 sessions</span>
      </> : <Uncovered reason={`${doc.cash.reason ?? ""}. Foreign ${cash?.fii.length ?? 0}; domestic ${cash?.dii.length ?? 0}. ${JSON.stringify(doc.cash)}`}>Not enough history yet: {paired.length} of 20 sessions on file</Uncovered>}
    </div>
    <div className="mf-strip" data-el="M-FLOW-SPREAD"><h3>Big vs small companies</h3>
      <HoverTerm term="cap spread" detail={`${plain("cap spread").hover} Spread: ${spread ?? "not available"} points. ${doc.cap_spread.reason ?? ""}`}>
        {doc.cap_spread.sentence?.replace(/Large caps/g,"Big companies").replace(/small caps/g,"small companies") ?? "Company-size returns are not available yet."}
      </HoverTerm>
      {spread != null && <div className="mf-diverge" role="img" aria-label={`Big companies lead by ${spread.toFixed(1)} points; negative means small companies lead`}><span>large &larr;</span><div><i style={{ left: spread >= 0 ? `${50-Math.min(50,Math.abs(spread))}%` : '50%', width: `${Math.min(50,Math.abs(spread))}%` }} /></div><span>&rarr; small</span></div>}
      <div className="mf-tiers">{(doc.cap_spread.tiers ?? []).map(t => <span className="mf-cap-chip" key={t.tier}><HoverTerm term={t.tier} detail={t.reason ?? "20-session return"}>{t.tier}: {t.return_pct == null ? 'not available yet' : `${t.return_pct.toFixed(1)}% in 20 sessions`}</HoverTerm></span>)}</div>
    </div>
    <div className="mf-strip" data-el="M-FLOW-BLOCK"><h3><HoverTerm term="block turnover tier" detail={`${plain("block turnover tier").hover} ${doc.blocks.classified_blocks ?? "not read"} classified blocks. ${doc.blocks.reason ?? ""}`}>Block buying by daily trading size</HoverTerm></h3><span className="mf-caption" data-explains="block">Block = large negotiated trade; funds and insurers &middot; last 20 sessions</span>
      {blockValues.length ? <div className="mf-block-bars">{blockValues.map(([tier,v]) => <div key={tier}><b>{({lt10cr:'<₹10 cr','10-50cr':'₹10–50 cr',ge50cr:'≥₹50 cr'} as Record<string,string>)[tier] ?? tier}</b><span className="mf-block-track"><i style={{width:`${Math.abs(v)/blockMax*100}%`,background:v<0?'var(--down)':'var(--ink)'}} /></span><span>{cashText(v,'net_cr')}</span></div>)}</div> : <Uncovered reason={doc.blocks.reason}>Block buying totals are not available yet.</Uncovered>}
      {doc.blocks.status !== 'OK' && <Uncovered reason={doc.blocks.reason}>Some block trades could not be classified.</Uncovered>}
    </div>
    <div className="mf-strip" data-el="M-FLOW-MF"><Uncovered reason={doc.mf_category_cash.reason}>Fund cash levels by category: not tracked yet</Uncovered></div>
  </section>;
}
