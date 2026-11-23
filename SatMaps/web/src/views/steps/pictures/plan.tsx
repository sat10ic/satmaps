/* Step 4 pictures (design v3 rev 2, section 4, step 4): price chart with the risk and aim boxes, account bar, path fan, peer row, plan timeline. */
import { useState, type ReactNode } from "react";
import { ROUTING_NOTE, shapeNote, type PileShape } from "./candidates";
import { C, Figure, MINUS, clamp, day, fileNote, lin, pct, price, rupees, sgn, useHit, useWidth } from "./kit";
import { Averages, Candles, MAS, Volume, sma, volumeTimes, type Bars } from "./candles";

/* ---------- price chart with the trade drawn on it ---------- */
export interface TradeDraw { entry: number; stop: number; target: number; shares: number; riskRs: number; aimRs: number; entryLabel: string; reference?: boolean }
/** zoom: "the trade, close up": the last ZOOM_DAYS closes only, so the price scale is the trade's own and the risk and aim boxes are drawn large */
export const ZOOM_DAYS = 10;
/** days drawn on the full chart when the stock has candles */
export const SHOW_DAYS = 110;
/** and on a phone, where 110 candles would be under 2 px each */
export const SHOW_PHONE = 60;
export function PriceRiskAim({ sym, closes: closes0, dates: dates0, trade, lastDate, tonight, source, before, zoom, bars, usualPct }: { sym: string; closes: number[]; dates: string[]; trade: TradeDraw | null; lastDate: string | null; tonight: { d: string; close: number }; source: string; before?: ReactNode; zoom?: boolean; bars?: Bars | null; usualPct?: number | null }) {
  const hit = useHit(); const [ref, W] = useWidth();
  /* candles when the stock has them (open, high, low, close, volume); the closing line only as the fallback, and the face then says so */
  const w = Math.max(300, W), phone = w < 560;
  const B = bars && bars.c.length >= 2 ? bars : null, k0 = B ? Math.max(0, B.c.length - (zoom ? ZOOM_DAYS : phone ? SHOW_PHONE : SHOW_DAYS)) : 0;
  const closes = B ? B.c.slice(k0) : zoom ? closes0.slice(-ZOOM_DAYS) : closes0, dates = B ? B.d.slice(k0) : zoom ? dates0.slice(-ZOOM_DAYS) : dates0, last = B ? B.d[B.d.length - 1]! : lastDate;
  const H = zoom ? (phone ? 240 : 300) : phone ? 300 : 480, n = closes.length, VH = B ? (phone ? 40 : zoom ? 44 : 64) : 0, HT = B ? H - 18 + VH + 22 : H;
  /* layout: price panel | boxes (the trade, to the right of today) | labels column (desktop); on a phone the labels sit over the chart. Volume sits under the price panel on the same days. */
  const labW = phone ? 0 : 220, boxW = phone ? 86 : Math.min(150, Math.max(100, w * 0.12)), bx = w - labW - boxW - 8, plotR = bx - 16;
  /* vertical scale: every high, low and close drawn and all three price levels, with padding (nothing clipped) */
  /* the close-up is scaled to its own days, the buy and the exit, with room above the buy for one and a half times the risk; a first target
     beyond that is not drawn to scale: the aim box runs to the top edge and its label carries an arrow (23 Nov: with the 3-times target in the
     scale the close-up could never draw the risk larger than the full chart did, 55 px against 57 px for SAMBHV) */
  const cap = zoom && trade ? Math.max(trade.entry + 1.5 * (trade.entry - trade.stop), ...closes, ...(B ? B.h.slice(k0) : [])) : Infinity;
  const vals = [...closes, ...(B ? [...B.h.slice(k0), ...B.l.slice(k0)] : []), tonight.close, ...(trade ? [trade.entry, trade.stop, Math.min(trade.target, cap)] : [])];
  const lo = Math.min(...vals), hi = Math.max(...vals), padv = (hi - lo) * 0.08 || hi * 0.02 || 1, y = lin(hi + padv, lo - padv, 14, H - 28);
  const cut = !!trade && trade.target > cap, yT = trade ? (cut ? y(hi + padv) : y(trade.target)) : 0, up = cut ? "↑ " : "";
  const cwid = (plotR - 8) / Math.max(1, n), bw = Math.max(1.5, Math.min(14, cwid * 0.66)), x = B ? (i: number) => 8 + cwid * (i + 0.5) : lin(0, Math.max(1, n - 1), 8, plotR), ends = !!last && last !== tonight.d, hx = ends || !n ? plotR : x(n - 1);
  const stopMoves = trade && usualPct && usualPct > 0 ? ((trade.entry - trade.stop) / trade.entry) * 100 / usualPct : null, vt = B ? volumeTimes(B) : null;
  /* how stretched tonight's close is from its 20-day average, in the stock's own usual daily moves (late entries are bought far above it) */
  const m20 = B ? sma(B.c, 20)[B.c.length - 1] ?? null : null, stretch = m20 != null && usualPct && usualPct > 0 ? ((tonight.close - m20) / m20) * 100 / usualPct : null;
  const title = zoom ? (trade ? `Aim: ${(trade.aimRs / Math.max(1, trade.riskRs)).toFixed(1)} times the risk` : `${sym}: no trade to draw close up`)
    : trade ? `${trade.reference ? "For reference only: " : ""}risk ${rupees(trade.riskRs)} to aim for ${rupees(trade.aimRs)} on ${trade.shares} shares` : `${sym}: no plan tonight, so no trade is drawn`;
  const labs = trade ? spread([{ v: trade.target, t: `${up}first target ${price(trade.target)}`, k: "target" }, { v: trade.entry, t: `${trade.entryLabel} ${price(trade.entry)}`, k: "entry" }, { v: trade.stop, t: `exit below ${price(trade.stop)}`, k: "stop" }].map((l) => ({ ...l, y: l.k === "target" ? yT : y(l.v) })), 16) : [];
  const cid = `pra-${zoom ? "z" : "f"}-${sym.replace(/[^A-Za-z0-9]/g, "")}`, lastHigh = B ? B.h[B.h.length - 1]! : tonight.close, vTop = H - 18;
  return (
    <Figure pic="price-risk-aim" title={title} how={zoom ? `Close up: last ${ZOOM_DAYS} days only.` : B ? "One candle a day: teal rose, amber fell. Boxes: risk and aim." : "Amber: lost if wrong. Teal: the aim."}
      alt={`${sym} ${B ? "daily candles" : "closing price"}, ${n} days${n ? ` from ${day(dates[0]!)} to ${day(dates[n - 1]!)}` : ""}, tonight's close ${price(tonight.close)} on ${day(tonight.d)}.${trade ? ` ${trade.entryLabel} ${price(trade.entry)}, exit below ${price(trade.stop)}, first target ${price(trade.target)}; ${trade.shares} shares risk ${rupees(trade.riskRs)} to aim for ${rupees(trade.aimRs)}.` : " No plan tonight."}${stopMoves != null ? ` The exit is ${stopMoves.toFixed(1)} usual daily moves under the buy price.` : ""}${vt != null ? ` Today's volume was ${vt.toFixed(1)} times its 50-day average.` : ""}${stretch != null ? ` Tonight's close is ${Math.abs(stretch).toFixed(1)} usual daily moves ${stretch >= 0 ? "above" : "below"} its 20-day average.` : ""}`}
      table={B ? { cols: ["Day", "Open", "High", "Low", "Close", "Volume"], rows: [...dates.map((d, i) => [d, price(B.o[k0 + i]!), price(B.h[k0 + i]!), price(B.l[k0 + i]!), price(B.c[k0 + i]!), B.v[k0 + i]!.toLocaleString("en-IN")]).reverse(), ...(trade ? [["buy", price(trade.entry), "", "", "", ""], ["exit below", price(trade.stop), "", "", "", ""], ["first target", price(trade.target), "", "", "", ""]] : [])] }
        : { cols: ["Day", "Close"], rows: [...dates.map((d, i) => [d, price(closes[i]!)]).reverse(), ...(trade ? [["buy", price(trade.entry)], ["exit below", price(trade.stop)], ["first target", price(trade.target)]] : [])] }} before={before}
      note={zoom ? undefined : `${n ? `${B ? "Candles end" : "Line ends"} ${day(last ?? dates[n - 1]!)} (${B ? B.source : source}).` : `No daily prices for ${sym} here; only tonight's close is drawn.`}${ends ? ` Dot: tonight's close, ${day(tonight.d)}.` : ""}${B || !n ? "" : " No candles for this stock here: closes only."}`}
      values={{ sym, zoom: zoom ? 1 : 0, lo: Math.min(...vals), hi: Math.max(...vals), closes: n, candles: B ? n : 0, last: last ?? "", ...(stopMoves != null ? { stopmoves: stopMoves.toFixed(2) } : {}), ...(vt != null ? { voltimes: vt.toFixed(2) } : {}), ...(stretch != null ? { stretch: stretch.toFixed(2) } : {}), ...(trade ? { entry: trade.entry, stop: trade.stop, target: trade.target, shares: trade.shares, risk: trade.riskRs, aim: trade.aimRs } : {}) }}>
      <div ref={ref}><svg width={w} height={HT} viewBox={`0 0 ${w} ${HT}`}>
        <defs><clipPath id={cid}><rect x={0} y={8} width={plotR + 4} height={H - 32} /></clipPath></defs>
        {trade ? <>
          {[trade.target, trade.entry, trade.stop].map((v, i) => (i === 0 && cut ? null : <line key={i} x1={8} x2={bx + boxW} y1={y(v)} y2={y(v)} stroke={i === 1 ? C.ink : i === 0 ? C.teal : C.amber} strokeWidth={i === 1 ? 1.5 : 1} strokeDasharray={i === 1 ? undefined : "4 3"} />))}
          <rect x={bx} y={yT} width={boxW} height={Math.max(1, y(trade.entry) - yT - 1)} data-cut={cut ? 1 : 0} fill={C.tealSoft} stroke={C.teal} className="pc-in" style={{ ["--i" as string]: 700 }} {...hit(`Aim: ${rupees(trade.aimRs)} if it reaches ${price(trade.target)} (${trade.shares} shares)`)} />
          {/* a cut aim box carries a break mark near its top: the box is not drawn to scale above it */}
          {cut ? <path data-pc="aim-break" d={Array.from({ length: Math.ceil(boxW / 8) + 1 }, (_, i) => `${i ? "L" : "M"}${(bx - 2 + i * 8).toFixed(1)},${(yT + 14 + (i % 2 ? -3 : 3)).toFixed(1)}`).join("")} fill="none" stroke={C.page} strokeWidth={5} pointerEvents="none" /> : null}
          <rect x={bx} y={y(trade.entry) + 1} width={boxW} height={Math.max(2, y(trade.stop) - y(trade.entry) - 1)} fill={C.amberSoft} stroke={C.amber} className="pc-in" style={{ ["--i" as string]: 500 }} data-pc="risk-box" {...hit(`Risk: ${rupees(trade.riskRs)} if it closes under ${price(trade.stop)} (${trade.shares} shares)`)} />
          <text x={bx + boxW / 2} y={(yT + y(trade.entry)) / 2 + 4} textAnchor="middle" className="pc-strong pc-ptr" data-pc="pointer">aim {rupees(trade.aimRs)}</text>
          <text x={bx + boxW / 2} y={y(trade.stop) - y(trade.entry) > 18 ? (y(trade.entry) + y(trade.stop)) / 2 + 4 : y(trade.stop) + 15} textAnchor="middle" className="pc-strong pc-ptr" data-pc="pointer">risk {rupees(trade.riskRs)}</text>
          {phone ? labs.map((l) => <text key={l.k} x={10} y={l.k === "stop" ? l.y + 14 : l.k === "target" && cut ? l.y + 12 : l.y - 5} className={l.k === "entry" ? "pc-strong" : ""} style={{ fontSize: 11, paintOrder: "stroke", stroke: "var(--dc-page)", strokeWidth: 4, strokeLinejoin: "round" }} data-pc="lvl-short">{l.k === "target" ? `${up}target ${price(l.v)}` : l.k === "entry" ? `${/above/.test(trade.entryLabel) ? "buy above" : "buy"} ${price(l.v)}` : `exit ${price(l.v)}`}</text>)
            : labs.map((l) => <text key={l.k} x={bx + boxW + 10} y={l.ly + 4} className={l.k === "entry" ? "pc-strong" : ""}>{l.t}</text>)}
          {!phone && stopMoves != null ? <text x={bx + boxW + 10} y={labs.find((l) => l.k === "stop")!.ly + 20} className="pc-muted" data-pc="stop-moves" style={{ fontSize: 11 }}>{stopMoves.toFixed(1)} usual daily moves away</text> : null}
        </> : null}
        {B ? <><g clipPath={`url(#${cid})`}><Averages b={B} k0={k0} x={x} y={y} /></g><Candles b={B} k0={k0} x={x} y={y} bw={bw} />
            <Volume b={B} k0={k0} x={x} bw={bw} top={vTop} height={VH} />
            <text x={plotR + 10} y={vTop + VH - 4} className="pc-muted" data-pc="vol-label" style={{ fontSize: 11 }}>{phone || vt == null ? "volume" : `volume: today ${vt.toFixed(1)}× its usual`}</text>
            {!phone && !zoom && stretch != null ? <text x={plotR + 10} y={vTop + VH - 21} className="pc-strong pc-ptr" data-pc="pointer" data-stretch={stretch.toFixed(2)} style={{ fontSize: 11 }}>price: {Math.abs(stretch).toFixed(1)} usual daily moves {stretch >= 0 ? "above" : "below"} its 20-day average</text> : null}</>
          : <g clipPath={`url(#${cid})`}>
            {n > 1 ? <path className="pc-in" d={closes.map((c, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(c).toFixed(1)}`).join("")} fill="none" stroke={C.ink2} strokeWidth={1.5} data-pc="close-line" /> : null}
          </g>}
        {n > 1 ? closes.map((c, i) => <rect key={i} x={x(i) - (plotR - 8) / n / 2} y={10} width={Math.max(2, (plotR - 8) / n)} height={HT - 30} fill="transparent" {...hit(B ? `${day(dates[i]!)}: open ${price(B.o[k0 + i]!)}, high ${price(B.h[k0 + i]!)}, low ${price(B.l[k0 + i]!)}, close ${price(c)}; volume ${B.v[k0 + i]!.toLocaleString("en-IN")}` : `${day(dates[i]!)}: ${price(c)}`)} />) : null}
        <circle cx={hx} cy={y(tonight.close)} r={B ? 3.5 : 5} fill={C.ink} stroke={C.page} strokeWidth={B ? 1.5 : 2} {...hit(`Tonight (${day(tonight.d)}): ${price(tonight.close)}`)} />
        <text x={hx - 10} y={y(Math.max(tonight.close, lastHigh)) - 12} textAnchor="end" className="pc-strong pc-ptr" data-pc="pointer" style={{ paintOrder: "stroke", stroke: "var(--dc-page)", strokeWidth: 5, strokeLinejoin: "round" }}>you are here</text>
        {n ? <><text x={8} y={HT - 6} className="pc-muted">{day(dates[0]!)}</text><text x={x(n - 1)} y={HT - 6} textAnchor="end" className="pc-muted">{day(dates[n - 1]!)}</text></> : null}
      </svg>
      {B && !zoom ? <div className="pc-keyrow" data-pc="chart-key">{MAS.map((m) => <span key={m.n}><b style={{ height: 0, width: 18, borderTop: `${Math.max(2, Math.round(m.w))}px ${m.dash ? "dashed" : "solid"} ${m.stroke}`, borderRadius: 0, verticalAlign: 3 }} />{m.n}-day average</span>)}<span><b style={{ height: 0, width: 18, borderTop: `1px solid ${C.ink3}`, borderRadius: 0, verticalAlign: 3 }} />usual volume</span></div> : null}</div>
    </Figure>
  );
}
/** labels pushed apart so none overlap (min gap px) */
function spread<T extends { y: number }>(ls: T[], gap: number): (T & { ly: number })[] {
  const s = [...ls].sort((a, b) => a.y - b.y).map((l) => ({ ...l, ly: l.y }));
  for (let i = 1; i < s.length; i++) if (s[i]!.ly - s[i - 1]!.ly < gap) s[i]!.ly = s[i - 1]!.ly + gap;
  return s;
}

/* ---------- the account as one bar: the slice this trade uses, and inside it the sliver lost if wrong ---------- */
export function AccountBar({ capital, position, risk, before }: { capital: number; position: number; risk: number; before?: ReactNode }) {
  const hit = useHit(); const [ref, W] = useWidth();
  const w = Math.max(300, W), H = 96, x = lin(0, capital, 2, w - 2), p = (position / capital) * 100, r = (risk / capital) * 100;
  const title = `Uses ${Math.round(p)} in 100 of your account; loses ${r.toFixed(1)} in 100 if wrong`;
  return (
    <Figure pic="account-bar" title={title} how="One bar: your whole account." alt={`Account ${rupees(capital)}: this trade uses ${rupees(position)} (${p.toFixed(1)}%); the loss if the exit price is hit is ${rupees(risk)} (${r.toFixed(2)}%).`}
      table={{ cols: ["Part", "Rupees", "Of the account"], rows: [["Account", rupees(capital), "100%"], ["This trade", rupees(position), `${p.toFixed(1)}%`], ["Lost if wrong", rupees(risk), `${r.toFixed(2)}%`]] }} before={before} values={{ capital, position, risk }}>
      <div ref={ref}><svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
        <rect x={x(0)} y={28} width={x(capital) - x(0)} height={30} fill={C.greySoft} {...hit(`Your account: ${rupees(capital)}`)} />
        <rect className="pc-in" x={x(0)} y={28} width={Math.max(2, x(position) - x(0))} height={30} fill={C.grey} {...hit(`This trade: ${rupees(position)}`)} />
        <rect className="pc-in" style={{ ["--i" as string]: 400 }} x={x(0)} y={28} width={Math.max(3, x(risk) - x(0))} height={30} fill={C.amber} {...hit(`Lost if wrong: ${rupees(risk)}`)} />
        <text x={x(0)} y={20} className="pc-strong pc-ptr" data-pc="pointer">lost if wrong {rupees(risk)}</text>
        <text x={x(position)} y={74} textAnchor={x(position) > w - 120 ? "end" : "middle"}>this trade {rupees(position)}</text>
        <text x={x(capital)} y={20} textAnchor="end" className="pc-muted">account {rupees(capital)}</text>
      </svg></div>
    </Figure>
  );
}

/* ---------- path fan: sessions 0..20 after the buy; the middle path, half of trades (dark band), most (light band), exit price across; outcome_shapes.json ---------- */
const MKT: Record<string, string> = { rising: "helping", choppy: "mixed", falling: "hurting", all: "all" };
export function PathFan({ shape, before }: { shape: PileShape | null; before?: ReactNode }) {
  const hit = useHit(); const [ref, W] = useWidth(); const [allStocks, setAll] = useState(false);
  const cell = shape ? ((allStocks ? shape.all : shape.seasoned) as ({ trades: number; too_few: boolean; path_fan: Record<string, any> | null } | null)) : null, f = cell && !cell.too_few ? cell.path_fan : null; // eslint-disable-line @typescript-eslint/no-explicit-any
  const sw = shape?.all ? <button type="button" className="pc-switch" aria-pressed={allStocks} data-pc="fan-switch" onClick={() => setAll((v) => !v)}>{allStocks ? "Without newly traded stocks" : "All stocks"}</button> : null;
  if (!shape || !f) {
    const why = !shape ? "No record for this kind of setup." : shape.nullReason === "outcome_shapes.json is not on file here" ? "Not built yet: outcome_shapes.json is not on file here." : shape.nullReason ? "Never tested as a trade, so there is nothing to draw." : "Not enough past trades to draw this.";
    return <Figure pic="path-fan" title={why} how="Each line would follow past trades after the buy." alt={why} table={{ cols: ["Kind of setup", "Note"], rows: [[shape?.name ?? "–", why]] }} before={before} extra={sw} values={{ empty: 1, kind: shape?.id ?? "" }}><p className="pc-empty" data-pc="empty">{why}</p></Figure>;
  }
  const p10 = f.p10 as number[], p25 = f.p25 as number[], p50 = f.p50 as number[], p75 = f.p75 as number[], p90 = f.p90 as number[], stop = Number(f.stop_level_per_100 ?? -100), days = p50.map((_, i) => i);
  const out = losersOutOf(f), mw = MKT[shape.state] ?? shape.state;
  const w = Math.max(300, W), phone = w < 560, H = 280, lo = Math.min(...p10, stop, 0), hiAll = Math.max(...p90), hi = Math.min(hiAll, Math.max(100, Math.max(...p75) + 60));   // fable: the light band's top is cut so the loss side stays readable; the table keeps every value
  const x = lin(0, days.length - 1, 40, phone ? w - 10 : w - 110), y = lin(hi, lo, 14, H - 46), halo = { paintOrder: "stroke", stroke: "var(--dc-page)", strokeWidth: 4, strokeLinejoin: "round" } as const;
  const area = (a: number[], b: number[]) => `${a.map((v, i) => `${i ? "L" : "M"}${x(i)},${y(v)}`).join("")}${[...b].reverse().map((v, i) => `L${x(b.length - 1 - i)},${y(v)}`).join("")}Z`;
  const title = `After a buy like this, the middle trade reached the exit price within ${firstAt(p50, stop + 5) ?? days.length - 1} sessions${out ? `; ${Math.round(out.pct)} of 100 losers were out within ${out.n}` : ""}`;
  return (
    <Figure pic="path-fan" title={title} how="Line: the middle trade. Coloured band: half of trades (amber = losing). Grey: most." howMore={`${ROUTING_NOTE} ${shape.name}, ${mw} markets. A trade that has exited keeps its result from then on; after the 0.40% cost.`}
      alt={`Rupees per ₹100 risked after a ${shape.name} buy in ${mw} markets, sessions 0 to ${days.length - 1} (${cell!.trades} trades): middle path ${p50.map((v) => Math.round(v)).join(", ")}; exit price at ${rupees(stop)}.${out ? ` ${Math.round(out.pct)} of 100 losing trades were out within ${out.n} sessions.` : ""}`}
      table={{ cols: ["Session", "Middle", "Half: low", "Half: high", "Most: low", "Most: high", "Still open, of 100"], rows: days.map((d) => [d, sgn(p50[d]!, 1), sgn(p25[d]!, 1), sgn(p75[d]!, 1), sgn(p10[d]!, 1), sgn(p90[d]!, 1), (f.open_pct as number[])?.[d] ?? "–"]) }} before={before} extra={sw}
      note={shapeNote(shape)} values={{ kind: shape.id, state: shape.state, which: allStocks ? "all" : "seasoned", trades: cell!.trades, out_n: out?.n ?? "", out_pct: out?.pct ?? "", asof: shape.asOf ?? "" }}>
      <div ref={ref}><svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
        <defs><clipPath id={`fan-${shape.id}`}><rect x={0} y={12} width={w} height={H - 30} /></clipPath></defs>
        <clipPath id={`fan-up-${shape.id}`}><rect x={0} y={0} width={w} height={y(0)} /></clipPath><clipPath id={`fan-dn-${shape.id}`}><rect x={0} y={y(0)} width={w} height={H} /></clipPath>
        <g clipPath={`url(#fan-${shape.id})`}><path d={area(p10, p90)} fill={C.greySoft} fillOpacity={0.55} className="pc-in" /></g>
        {hiAll > hi ? <text x={x(days.length - 1)} y={24} textAnchor="end" className="pc-muted">{phone ? `best trades reach ${rupees(hiAll)}` : `the best trades go higher, up to ${rupees(hiAll)}`}</text> : null}{/* half of trades: teal where it sits above the buy price, amber where it sits below */}
        <g className="pc-in" style={{ ["--i" as string]: 200 }}><path d={area(p25, p75)} fill={C.tealSoft} stroke={C.teal} strokeWidth={0.75} clipPath={`url(#fan-up-${shape.id})`} data-pc="fan-gain" /><path d={area(p25, p75)} fill={C.amberSoft} stroke={C.amber} strokeWidth={0.75} clipPath={`url(#fan-dn-${shape.id})`} data-pc="fan-loss" /></g>
        <line x1={x(0)} x2={x(days.length - 1)} y1={y(0)} y2={y(0)} stroke={C.ink3} />{phone ? <text x={w - 14} y={y(0) - 5} textAnchor="end" className="pc-muted" style={halo}>bought (₹0)</text> : <text x={w - 104} y={y(0) + 4} className="pc-muted">bought (₹0)</text>}
        <text x={4} y={y(0) - 8} className="pc-muted">gain ↑</text><text x={4} y={y(0) + 16} className="pc-muted">loss ↓</text>
        {(() => { const i = Math.min(days.length - 1, 12); return <><text x={x(i)} y={Math.max(30, y(p75[i]!) + 14)} textAnchor="middle" className="pc-strong" style={{ fontSize: 11 }}>half of trades</text>
          {(() => { const note = phone ? `best trades reach ${rupees(hiAll)}` : `the best trades go higher, up to ${rupees(hiAll)}`, k = hiAll > hi && x(i) + 40 > x(days.length - 1) - note.length * 6.9 ? 3 : i;   /* the top-right note needs the room: the label moves left */
            return <text x={x(k)} y={Math.max(28, y(Math.min(hi, p90[k]!)) + 14)} textAnchor="middle" className="pc-muted" style={{ fontSize: 11 }} data-pc="most" data-at={k}>most trades</text>; })()}</>; })()}
        <line x1={x(0)} x2={x(days.length - 1)} y1={y(stop)} y2={y(stop)} stroke={C.amber} strokeWidth={1.5} strokeDasharray="4 3" />
        {phone ? <text x={w - 14} y={y(stop) - 6} textAnchor="end" className="pc-strong" style={halo}>exit price if wrong</text> : <text x={w - 104} y={y(stop) + 4} className="pc-strong">exit price if wrong</text>}
        <path d={p50.map((v, i) => `${i ? "L" : "M"}${x(i)},${y(v)}`).join("")} fill="none" stroke={C.ink} strokeWidth={2.5} className="pc-in" style={{ ["--i" as string]: 400 }} />
        {out ? <><line x1={x(out.n)} x2={x(out.n)} y1={y(stop) - 8} y2={y(stop) + 8} stroke={C.ink} strokeWidth={2} /><text x={x(out.n) + 6} y={Math.min(H - 10, y(lo) + 16)} className="pc-strong pc-ptr" data-pc="pointer">{phone ? `↑ most losers out by session ${out.n}` : `↑ most losers are out within ${out.n} sessions`}</text></> : null}
        {days.map((d) => <rect key={d} x={x(d) - 6} y={14} width={12} height={H - 42} fill="transparent" {...hit(`Session ${d}: middle ${rupees(p50[d]!)}; half between ${rupees(p25[d]!)} and ${rupees(p75[d]!)}`)} />)}
        <text x={x(0)} y={H - 6} className="pc-muted">buy</text><text x={x(days.length - 1)} y={H - 6} textAnchor="end" className="pc-muted">session {days.length - 1}</text>
      </svg></div>
    </Figure>
  );
}
const firstAt = (a: number[], lvl: number) => { const i = a.findIndex((v) => v <= lvl); return i < 0 ? null : i; };
/** the first of 2, 5, 10 sessions by which 70 of 100 losing trades had exited (else 10) */
export function losersOutOf(f: Record<string, any>): { n: number; pct: number } | null { const L = f?.losers; if (!L) return null; for (const k of [2, 5, 10]) { const v = L[`out_by_session_${k}_pct`]; if (typeof v === "number" && v >= 70) return { n: k, pct: v }; } return typeof L.out_by_session_10_pct === "number" ? { n: 10, pct: L.out_by_session_10_pct } : null; } // eslint-disable-line @typescript-eslint/no-explicit-any

/* ---------- peer row: the group's stocks on their 20-day move, this one named; under it the group among all groups ---------- */
export function PeerRow({ sym, group, members, groups, before, asOf, prices }: { sym: string; group: string; members: { sym: string; move: number }[]; groups: { name: string; move: number }[]; before?: ReactNode; asOf?: string; prices?: string }) {
  const hit = useHit(); const [ref, W] = useWidth();
  const vals = [...members.map((m) => m.move), ...groups.map((g) => g.move)], mx = Math.max(5, ...vals.map(Math.abs));
  const w = Math.max(300, W), H = 150, x = lin(-mx, mx, 14, w - 14), me = members.find((m) => m.sym === sym), gm = groups.find((g) => g.name === group);
  const beat = me ? members.filter((m) => m.move < me.move).length : 0, gbeat = gm ? groups.filter((g) => g.move < gm.move).length : 0;
  const title = me && gm ? `${sym} beat ${beat} of its ${members.length - 1} group peers over 20 days; its group beat ${gbeat} of ${groups.length - 1} groups` : `${sym}: its group is not on file`;
  return (
    <Figure pic="peer-row" title={title} how="Top row: stocks of its group. Bottom row: all groups. Right = rose more." alt={`20-day move: ${sym} ${me ? pct(me.move) : "n/a"} among ${members.length} stocks of ${group} (${members.map((m) => `${m.sym} ${pct(m.move)}`).join(", ")}); ${group} ${gm ? pct(gm.move) : "n/a"} among ${groups.length} groups.`}
      table={{ cols: ["Row", "Name", "20-day move"], rows: [...members.map((m) => ["its group", m.sym, pct(m.move)]), ...groups.map((g) => ["all groups", g.name, pct(g.move)])] }} before={before} note={fileNote("group_history.json", asOf, prices)} values={{ sym, group, members: members.length, groups: groups.length, beat, gbeat, asof: asOf ?? "" }}>
      <div ref={ref}><svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
        <line x1={x(0)} x2={x(0)} y1={14} y2={H - 22} stroke={C.ink3} /><text x={x(0)} y={H - 6} textAnchor="middle" className="pc-muted">0%</text>
        <text x={14} y={H - 6} className="pc-muted">{MINUS}{Math.round(mx)}%</text><text x={w - 14} y={H - 6} textAnchor="end" className="pc-muted">+{Math.round(mx)}%</text>
        <text x={14} y={16} className="pc-muted">{group}: its stocks</text><text x={14} y={80} className="pc-muted">all groups</text>
        {members.map((m, i) => <circle key={m.sym} className="pc-in" style={{ ["--i" as string]: i * 20 }} cx={x(clamp(m.move, -mx, mx))} cy={44} r={m.sym === sym ? 6 : 4} fill={m.sym === sym ? C.teal : C.grey} fillOpacity={m.sym === sym ? 1 : 0.55} {...hit(`${m.sym}: ${pct(m.move)} in 20 days`)} />)}
        {me ? <text x={x(clamp(me.move, -mx, mx))} y={32} textAnchor="middle" className="pc-strong pc-ptr" data-pc="pointer">{sym}</text> : null}
        {groups.map((g, i) => <circle key={g.name} className="pc-in" style={{ ["--i" as string]: 300 + i * 6 }} cx={x(clamp(g.move, -mx, mx))} cy={106} r={g.name === group ? 6 : 3.5} fill={g.name === group ? C.teal : C.grey} fillOpacity={g.name === group ? 1 : 0.5} {...hit(`${g.name}: ${pct(g.move)} in 20 days (middle stock)`)} />)}
        {gm ? <text x={x(clamp(gm.move, -mx, mx))} y={94} textAnchor="middle" className="pc-strong">its group</text> : null}
      </svg></div>
    </Figure>
  );
}

/* ---------- plan timeline: the next trading days with the rules marked where they bite ---------- */
export interface Rule { day: number | null; text: string; tone: "teal" | "amber" | "ink" }
export function PlanTimeline({ rules, horizon, before }: { rules: Rule[]; horizon: number; before?: ReactNode }) {
  const hit = useHit(); const [ref, W] = useWidth();
  const w = Math.max(300, W), phone = w < 560, H = phone ? 66 : 100 + rules.length * 20, x = lin(0, horizon, 16, w - 16), any = rules.filter((r) => r.day == null), fixed = rules.filter((r) => r.day != null);
  const title = `The plan ends by day ${horizon} at the latest`;
  const tone = (t: Rule["tone"]) => (t === "teal" ? C.teal : t === "amber" ? C.amber : C.ink);
  return (
    <Figure pic="plan-timeline" title={title} how="Trading days after the buy, left to right. Dots: rules on a set day." alt={rules.map((r) => `${r.day == null ? "any day" : `day ${r.day}`}: ${r.text}`).join("; ")}
      table={{ cols: ["When", "Rule"], rows: rules.map((r) => [r.day == null ? "any day" : `day ${r.day}`, r.text]) }} before={before} values={{ rules: rules.length, horizon }}>
      <div ref={ref}><svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
        <line x1={x(0)} x2={x(horizon)} y1={40} y2={40} stroke={C.ink} strokeWidth={2} />
        {[0, 10, 20, 30, 40].filter((d) => d <= horizon).map((d) => <g key={d}><line x1={x(d)} x2={x(d)} y1={35} y2={45} stroke={C.ink3} /><text x={x(d)} y={58} textAnchor="middle" className="pc-muted">day {d}</text></g>)}
        <rect x={x(0)} y={30} width={x(horizon) - x(0)} height={20} fill={C.amberSoft} opacity={0.5} className="pc-in" {...hit(any.map((r) => r.text).join("; "))} />
        {fixed.map((r, i) => <g key={i} className="pc-in" style={{ ["--i" as string]: 200 + i * 200 }} {...hit(`Day ${r.day}: ${r.text}`)}><circle cx={x(r.day!)} cy={40} r={7} fill={tone(r.tone)} /><circle cx={x(r.day!)} cy={40} r={14} fill="transparent" /></g>)}
        {phone ? null
          : <>{any.map((r, i) => <text key={i} x={x(horizon / 2)} y={84 + fixed.length * 20 + i * 20} textAnchor="middle" className={i === 0 ? "pc-strong" : ""}><tspan className="pc-strong">Any day: </tspan>{r.text}</text>)}
            <text x={x(horizon / 2)} y={22} textAnchor="middle" className="pc-strong pc-ptr" data-pc="pointer">shaded: the rules below can end the trade on any day</text>
            {fixed.map((r, i) => <text key={i} x={x(r.day!)} y={84 + i * 20} textAnchor={r.day! > horizon * 0.7 ? "end" : r.day! < horizon * 0.15 ? "start" : "middle"} className={i === 0 ? "pc-strong" : ""}>day {r.day}: {r.text}</text>)}</>}
        {phone ? <text x={x(horizon / 2)} y={22} textAnchor="middle" className="pc-strong pc-ptr" data-pc="pointer">shaded: rules that act on any day</text> : null}
      </svg>{phone ? <ul className="pc-rules">{rules.map((r, k) => <li key={k}><b>{r.day == null ? "Any day:" : `Day ${r.day}:`}</b> {r.text}</li>)}</ul> : null}</div>
    </Figure>
  );
}
