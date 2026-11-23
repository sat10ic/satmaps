/* Picture gallery (#viz, design v3 rev 2 section 6.1): every picture section 4 picks, drawn on the real payloads, each beside the plain
   form it replaces (small, grey), so the choice can be judged before the step screens use it. Two pictures (dot pile, path fan) wait for
   web/public/data/outcome_shapes.json and are drawn on the documented sample in model.ts, labelled as such. */
import type { ReactNode } from "react";
import { Masthead } from "@/components/nav/MastNav";
import "@/views/desk/desk-clean.css";
import "@/views/clean/kit.css";
import "./steps.css";
import { useStepData, type StepData } from "./data";
import * as M from "./model";
import { MarketYear, YearCalendar, NestedBars, FlowRibbons, MirroredBars, PastSpells } from "./pictures/market";
import { MarketMap, RankRace, DotRows, BusyMap, RotationQuarters } from "./pictures/movers";
import { CandidateMap, Funnel, Shortlist, DotPile, ProgressRings, type ShortRow } from "./pictures/candidates";
import { PriceRiskAim, AccountBar, PathFan, PeerRow, PlanTimeline } from "./pictures/plan";
import { SetupSquares, Connectors, ResultsLine, CallTimeline, SlowRuleYears, taxOf, type SlowHist } from "./pictures/proof";
import { day, pct, rupees, sgn } from "./pictures/kit";
import type { Closes } from "./prices";
import { DateLine, useCandCloses, useCandles, useShortlist } from "./parts";

const T = ({ rows }: { rows: (string | number)[][] }) => <table><tbody>{rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j}>{c}</td>)}</tr>)}</tbody></table>;
const Bars = ({ rows }: { rows: [string, number, number][] }) => <div>{rows.map(([l, v, mx]) => <div key={l}>{l} {Math.round(v)}<span className="pc-bbar" style={{ width: `${Math.max(2, (Math.abs(v) / mx) * 100)}%` }} /></div>)}</div>;
function Sec({ n, q, children }: { n: number; q: string; children: ReactNode }) { return <section className="vz-sec" data-step-sec={n}><h2 className="vz-h"><span>Step {n}</span>{q}</h2><div className="vz-grid">{children}</div></section>; }


export function GalleryScreen({ onNav }: { onNav: (t: string) => void }) {
  const D = useStepData();
  const SL = useShortlist(D), C3 = SL.C3, first = SL.S?.eight[0] ?? C3?.list[0] ?? C3?.closest[0] ?? null;
  const cl = useCandCloses(D, first ? [first.sym] : []);
  return (
    <div className="satmaps-app dc-root" data-screen="viz" data-look="clean">
      <div className="sm-root"><Masthead current="viz" onNav={onNav} /></div>
      <main className="dc vz" data-el="VZ" data-viz="1">
        <header className="vz-top">
          <div><h1>Picture gallery</h1><p className="dc-meta">Each picture the five steps use, on tonight’s data, beside the plain form it replaces (grey, left). Hover or tap for figures; “Show as table” for every number.</p></div>
          {D ? <DateLine dd={D.dd} /> : null}
        </header>
        {!D ? <p className="dc-meta">Loading the data files…</p> : <Pictures D={D} C3={C3} cl={cl} first={first} SL={SL} />}
        <p className="vz-back"><a href="#step/1">Back to the five steps</a></p>
      </main>
    </div>
  );
}

function Pictures({ D, C3, cl, first, SL }: { D: StepData; C3: ReturnType<typeof M.candidates> | null; cl: Record<string, Closes | null>; first: M.Cand | null; SL: { S: ReturnType<typeof M.eightOf> | null; rows: ShortRow[] } }) {
  const cb = useCandles(D, first ? [first.sym] : []);
  const { P, ax, cm, cg, mv, F, board, os, gh, tr: trk } = D;
  const days = M.calendarDays(cm), run = M.runOf(cm, P), tr = M.trendShares(cm), fl = M.flowsFrom(ax), hl = M.highsLows(cm), sp = M.spellsFrom(ax);
  const mg = M.mapGroups(gh), rr = M.raceGroups(gh), dr = M.dotRowsFrom(gh), bz = M.busyDots(mv), ro = M.rotation(gh);
  const list = C3?.list ?? [], dots = M.candDots(list), bands = SL.S ? M.funnel(P, ax, list.length, SL.S.ready, SL.S.three, SL.S.eight.length) : [], kr = M.kindRecords(P).filter((k) => k.per100 != null && k.scope === "tonight").sort((a, b) => b.per100! - a.per100!);
  const rings = D.paper ? M.ringsFrom(D.paper) : [];
  const sq = M.setupCounts(F, board), pairs = M.correctionPairs(F), res = M.results(F, P);
  const r4 = first?.row, tr4 = r4 ? M.tradeOf(r4, first!.st.status !== "Watch" && first!.st.status !== "Ready to buy tomorrow") : null, c4 = first ? cl[first.sym] : null, pe = first ? M.peers(P, ax, gh, first.sym) : null;
  const kindName = first ? String(P.playbooks?.[first.row.playbook.id]?.name ?? "").toLowerCase() : "";
  return (<>
    <Sec n={1} q="Is the market helping or hurting tonight?">
      <MarketYear days={M.yearDays(cm)} run={run} change={M.breadthChange(cm)} before={<T rows={[["Market", String(cm?.today?.state)], ["Above 50-day", `${Number(cm?.today?.breadth_50d_pct).toFixed(1)}%`], ["New highs / lows", `${cm?.today?.new_52w_highs ?? "–"} / ${cm?.today?.new_52w_lows ?? "–"}`]]} />} />
      <YearCalendar days={days} run={run} before={<T rows={[["Market", String(cm?.today?.state)], ["Above 50-day", `${Number(cm?.today?.breadth_50d_pct).toFixed(1)}%`], ["Run", `${run.sessions} sessions`]]} />} />
      <NestedBars {...tr} before={<T rows={[["20-day", tr.short.toFixed(1)], ["50-day", tr.mid.toFixed(1)], ["200-day", tr.long.toFixed(1)]]} />} />
      {fl ? <FlowRibbons {...fl} before={<T rows={[["from \\ to", "rise", "mixed", "fall"], [fl.from, ...fl.flows.map((f) => f.count)]]} />} /> : null}
      <MirroredBars days={hl} before={<T rows={[["New highs today", hl[hl.length - 1]?.highs ?? "–"], ["New lows today", hl[hl.length - 1]?.lows ?? "–"]]} />} />
      {sp ? <PastSpells {...sp} before={<p>{String(ax?.market?.current_run?.state)} for {sp.current} sessions; median past run {sp.median}.</p>} /> : null}
    </Sec>
    <Sec n={2} q="What moved today, and where is money going?">
      <MarketMap {...mg} level="industry" asOf={gh?._meta?.session} prices={D.dd?.prices} before={<Bars rows={((cg?.levels?.industry?.rows ?? []) as { name: string; ret_1d_pct: number }[]).slice().sort((a, b) => b.ret_1d_pct - a.ret_1d_pct).slice(0, 5).map((g) => [g.name, g.ret_1d_pct, 4] as [string, number, number])} />} />
      <RankRace {...rr} asOf={gh?._meta?.session} prices={D.dd?.prices} note={`Weekly snapshots; a group needs 4 actively traded stocks; membership as of ${day(String(gh?.levels?.industry?.membership?.as_of ?? ""))} applied to the past.`} before={<Bars rows={rr.groups.slice(0, 5).map((g) => [g.name, g.ranks[2]!, rr.of] as [string, number, number])} />} />
      <DotRows rows={dr} asOf={gh?._meta?.session} prices={D.dd?.prices} before={<T rows={dr.map((r) => [r.group, `${r.members.filter((m) => m.move > 0).length} of ${r.members.length} up`])} />} />
      <BusyMap dots={bz} named={10} before={<T rows={[...bz].sort((a, b) => b.volx - a.volx).slice(0, 5).map((d) => [d.sym, `${d.volx.toFixed(1)}×`, pct(d.move)])} />} />
      <RotationQuarters groups={ro} named={3} asOf={gh?._meta?.session} prices={D.dd?.prices} note="Across: the group's 60-day move minus the market's. Up: how that changed over 4 weeks. Line: the last 4 weekly points." before={<T rows={ro.slice(0, 5).map((g) => [g.name, pct(g.x), pct(g.y)])} />} />
    </Sec>
    <Sec n={3} q="Which stocks are worth a look tonight?">
      <CandidateMap dots={dots} highlight={(SL.S?.eight ?? []).map((x) => x.sym)} before={<T rows={list.slice(0, 6).map((c) => [c.sym, c.st.status])} />} />
      <Funnel bands={bands} before={<p>{bands.map((b) => b.count).join(" → ")}</p>} />
      <Shortlist rows={SL.rows} before={<T rows={SL.rows.slice(0, 6).map((r) => [r.sym, "Watch"])} />} />
      <DotPile shape={M.shapesOf(os, M.mainKind(list) ?? "NEAR_HIGH", String(P.board.market_state))} before={<Bars rows={kr.slice(0, 4).map((k) => [k.name, k.per100!, 50] as [string, number, number])} />} />
      <ProgressRings rings={rings} before={<p>{rings.reduce((s, r) => s + r.closed, 0)} closed of {rings.reduce((s, r) => s + r.need, 0)} needed.</p>} />
    </Sec>
    {first && r4 ? <Sec n={4} q="If I buy this one: where, how much, and when am I wrong?">
      <PriceRiskAim sym={first.sym} closes={c4?.closes ?? []} dates={c4?.dates ?? []} lastDate={c4?.last ?? null} source={c4?.source ?? ""} tonight={{ d: String(P.market.session), close: Number(r4.close) }} trade={tr4} bars={cb[first.sym] ?? null} usualPct={Number(r4.state?.normal_day_pct) || null} before={<T rows={[["Entry", `₹${M.entryOf(r4.plan).toFixed(2)}`], ["Stop", `₹${Number(r4.plan.stop).toFixed(2)}`], ["Shares", r4.plan.shares]]} />} />
      <PriceRiskAim zoom sym={first.sym} closes={c4?.closes ?? []} dates={c4?.dates ?? []} lastDate={c4?.last ?? null} source={c4?.source ?? ""} tonight={{ d: String(P.market.session), close: Number(r4.close) }} trade={tr4} bars={cb[first.sym] ?? null} usualPct={Number(r4.state?.normal_day_pct) || null} before={<p>The same plan at full scale: the boxes are small.</p>} />
      <AccountBar capital={Number(P._meta.inputs.capital_rs)} position={Number(r4.plan.position_rs)} risk={Number(r4.plan.risk_rs)} before={<p>{((Number(r4.plan.position_rs) / Number(P._meta.inputs.capital_rs)) * 100).toFixed(1)}% of account</p>} />
      <PathFan shape={M.shapesOf(os, String(r4.playbook.id), String(P.board.market_state))} before={<p>average result a trade: {rupees((M.kindRecords(P).find((k) => k.id === r4.playbook.id)?.per100) ?? 0)} per ₹100 risked</p>} />
      {pe ? <PeerRow sym={first.sym} {...pe} asOf={gh?._meta?.session} prices={D.dd?.prices} before={<T rows={[["Group rank", `${M.groupOf(ax, first.sym)?.rank} of ${M.groupOf(ax, first.sym)?.of}`]]} />} /> : null}
      <PlanTimeline rules={M.rulesOf(r4)} horizon={40} before={<ul>{M.changes(P, r4).map((t) => <li key={t}>{t}</li>)}</ul>} />
    </Sec> : null}
    <Sec n={5} q="Has any of this actually worked?">
      {sq ? <SetupSquares {...sq} before={<T rows={[["made money", sq.money], ["beats random", sq.beats], ["no advantage", sq.total - sq.money - sq.beats]]} />} /> : null}
      {D.mom?.portfolios?.[0]?.history ? (() => { const h = D.mom.portfolios[0].history as SlowHist; return <SlowRuleYears h={h} started={null} asOf={String(D.mom._meta.session)} low={D.audit ? { pct: Number(D.audit.renamed_frozen_yearly_pct), n: Number(D.audit.renamed_or_merged_holdings) } : null} tax={taxOf(D.tax)} before={<T rows={[["the rule, a year", `${h.yearly_return_pct}%`], ["holding every stock, a year", `${h.every_liquid_stock_yearly_pct}%`], ["worst fall", `${h.worst_fall_pct}%`], ["years ahead", `${h.years_ahead} of ${h.years_compared}`]]} />} />; })() : null}
      <Connectors pairs={pairs} what="rupees per ₹100 risked a trade" beforeWord="with stocks new to active trading" afterWord="without them" before={<T rows={pairs.map((p) => [p.label, sgn(p.before, 1), sgn(p.after, 1)])} />} />
      <ResultsLine items={res} before={<T rows={res.slice(0, 4).map((r) => [r.label, sgn(r.mean, 1)])} />} />
      <CallTimeline calls={M.callsOf(trk)} latest={String(trk?._meta?.latest_price_session ?? "")} before={<T rows={[["calls", M.callsOf(trk).length], ["open", M.callsOf(trk).filter((c) => c.status === "OPEN").length]]} />} />
    </Sec>
    <p className="dc-meta vz-foot">Prices end {day(String(P.market.session))}. Money is rupees on a {rupees(Number(P._meta.inputs.capital_rs))} account.</p>
  </>);
}
