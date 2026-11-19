/* Step 3 pictures (design v3 rev 2, section 4, step 3): candidate map, funnel, mini price charts, dot pile, progress rings. */
import { useState, type ReactNode } from "react";
import { C, Figure, MINUS, clamp, day, lin, price, rupees, sgn, tw, useHit, useWidth } from "./kit";
import { Candles, Volume, type Bars } from "./candles";

/* ---------- candidate map: across = distance from its 20-day high in usual daily moves, up = strength; ready zone shaded ---------- */
export interface CandDot { sym: string; dist: number; strength: number; status: string }
export const READY: readonly [number, number] = [-1, 0.5];   // ready zone: from one usual daily move under the recent high to half a move above it
export function zoneOf(dist: number): "not there yet" | "ready zone" | "already ran" { return dist < READY[0] ? "not there yet" : dist > READY[1] ? "already ran" : "ready zone"; }
/** highlight: tonight's eight, drawn teal and numbered 1..8 in the order of the cards above (redraw of 20 Nov 2026: the label column with
 *  leader lines crossed itself whenever the eight sat close together); the rest small grey */
export function CandidateMap({ dots, highlight, before, onPick }: { dots: CandDot[]; highlight: string[]; before?: ReactNode; onPick?: (s: string) => void }) {
  const named = highlight;
  const hit = useHit(); const [ref, W] = useWidth();
  const w = Math.max(300, W), H = 320, lo = Math.min(-4, ...dots.map((d) => d.dist)), hi = Math.max(2, ...dots.map((d) => d.dist));
  const dmin = clamp(lo, -8, -3), dmax = clamp(hi, 2, 6), x = lin(dmin, dmax, 40, w - 12), srt = dots.map((d) => d.strength).sort((a, b) => a - b), ymin = Math.max(0, Math.min(60, srt[Math.floor(srt.length * 0.03)] ?? 60) - 5), y = (v: number) => lin(100, ymin, 40, H - 34)(Math.max(ymin, v));   // fable: the weakest 3% sit on the floor of the axis; table and hover keep the value
  const z = { not: dots.filter((d) => zoneOf(d.dist) === "not there yet").length, ready: dots.filter((d) => zoneOf(d.dist) === "ready zone").length, ran: dots.filter((d) => zoneOf(d.dist) === "already ran").length };
  const title = named.length ? `Tonight's ${named.length === 8 ? "eight" : named.length} sit in the ready zone, among ${z.ready} of ${dots.length} there; ${z.ran} already ran` : `${z.ready} of ${dots.length} sit in the ready zone; ${z.ran} already ran`;
  const cx = (d: CandDot) => x(clamp(d.dist, dmin, dmax));   // fable: a stock further out than the axis sits on its edge; the table and hover keep the exact distance
  return (
    <Figure pic="candidate-map" title={title} how="Across: how far from its recent high. Up: stronger. Shaded: ready zone." alt={`${dots.length} stocks to watch tonight: ${z.not} not there yet, ${z.ready} in the ready zone (from 1 usual daily move under the 20-day high to half a move above it), ${z.ran} already ran. Tonight's eight, named: ${named.join(", ")}.`}
      table={{ cols: ["Stock", "Usual daily moves from its 20-day high", "Zone", "Strength, of 100", "Status"], rows: dots.map((d) => [d.sym, sgn(d.dist, 1), zoneOf(d.dist), d.strength.toFixed(1), d.status]) }} before={before} values={{ dots: dots.length, ready: z.ready, ran: z.ran, not: z.not, named: named.join(",") }}>
      <div ref={ref}><svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
        <rect x={x(READY[0])} y={12} width={x(READY[1]) - x(READY[0])} height={H - 44} fill={C.tealSoft} opacity={0.75} />
        <text x={(x(READY[0]) + x(READY[1])) / 2} y={w < 560 ? H - 40 : 28} textAnchor="middle" className="pc-strong pc-ptr" data-pc="pointer">ready zone</text>
        <text x={44} y={28} className="pc-muted">← not there yet</text><text x={w - 14} y={28} textAnchor="end" className="pc-strong pc-ptr" data-pc="pointer">already ran →</text>
        <line x1={x(0)} x2={x(0)} y1={12} y2={H - 32} stroke={C.ink3} strokeDasharray="2 3" />
        <text x={x(0)} y={H - 21} textAnchor="middle" className="pc-muted">recent high</text>
        <text x={4} y={y(100) + 4} className="pc-muted">100</text><text x={4} y={y(ymin) + 4} className="pc-muted">{Math.round(ymin)}</text>
        <text x={4} y={H - 3} className="pc-muted">{w < 560 ? "strength ↑ · usual daily moves from recent high →" : "strength ↑ · distance from recent high, in usual daily moves →"}</text>
        {dots.map((d, i) => { const n = named.includes(d.sym); return <g key={d.sym} className="pc-in" style={{ ["--i" as string]: i * 3, cursor: onPick ? "pointer" : undefined }} data-sym={d.sym} data-dist={d.dist} data-strength={d.strength} onClick={onPick ? () => onPick(d.sym) : undefined} {...(onPick ? {} : {})}>
          <circle cx={cx(d)} cy={y(d.strength)} r={9} fill="transparent" {...hit(`${d.sym}: ${sgn(d.dist, 1)} usual daily moves from its recent high (${zoneOf(d.dist)}), strength ${Math.round(d.strength)}`)} />
          <circle cx={cx(d)} cy={y(d.strength)} r={n ? 5 : 2.5} fill={n ? C.teal : C.grey} fillOpacity={n ? 1 : 0.45} pointerEvents="none" />
          </g>; })}
        {(() => { /* each of the eight gets its card number beside its dot: right of it, else left, above or below, wherever it touches no other
                     highlighted dot and no number already placed; a number that fits nowhere close goes further right on a short line */
          const hl = named.map((sym, i) => ({ d: dots.find((q) => q.sym === sym), n: i + 1 })).filter((q): q is { d: CandDot; n: number } => !!q.d);
          const pts = hl.map((q) => ({ px: cx(q.d), py: y(q.d.strength) })), boxes: [number, number, number, number][] = pts.map((q) => [q.px - 6, q.py - 6, q.px + 6, q.py + 6]);
          const hitBox = (r: [number, number, number, number], skip: number) => boxes.some((o, k) => k !== skip && r[0] < o[2] && r[2] > o[0] && r[1] < o[3] && r[3] > o[1]);
          return hl.map((q, i) => { const { px, py } = pts[i]!, lw = q.n > 9 ? 15 : 9, near: [number, number][] = [[9, 4], [-9 - lw, 4], [-lw / 2, -9], [-lw / 2, 19], [9, -8], [9, 16], [-9 - lw, -8], [-9 - lw, 16]],
              tries: [number, number][] = [...near, ...[18, 28, 40].flatMap((g): [number, number][] => [[g, 4], [-g - lw, 4], [g, -g * 0.6], [g, g * 0.6 + 8], [-g - lw, -g * 0.6], [-g - lw, g * 0.6 + 8], [-lw / 2, -g], [-lw / 2, g + 10]])];   // then three wider rings, each on a short line
            let at: [number, number] | null = null, ring = false;
            for (const [k, [dx, dy]] of tries.entries()) { const r: [number, number, number, number] = [px + dx - 2, py + dy - 13, px + dx + lw + 2, py + dy + 4]; if (r[0] < 30 || r[2] > w - 4 || r[1] < 30 || r[3] > H - 34) continue; if (!hitBox(r, i)) { at = [px + dx, py + dy]; boxes.push(r); ring = k >= near.length; break; } }
            const far = at == null || ring; if (at == null) { at = [px + 26, py + 4 + (i % 2 ? 12 : -10)]; boxes.push([at[0] - 1, at[1] - 11, at[0] + lw + 1, at[1] + 2]); }
            return <g key={q.d.sym} pointerEvents="none" data-label={q.d.sym} data-n={q.n}>
              {far ? <line x1={px + 5} y1={py} x2={at[0] - 2} y2={at[1] - 4} stroke={C.teal} strokeWidth={1} /> : null}
              <text x={at[0]} y={at[1]} className="pc-strong" style={{ fontSize: 12 }}>{q.n}</text></g>; }); })()}
      </svg></div>
    </Figure>
  );
}

/* ---------- funnel: every test in plain words with how many stocks remain ---------- */
export interface Band { label: string; count: number; rule: string }
export function Funnel({ bands, before }: { bands: Band[]; before?: ReactNode }) {
  const hit = useHit(); const [ref, W] = useWidth();
  const w = Math.max(300, W), bh = 40, gap = 4, H = bands.length * (bh + gap), max = bands[0]!.count, phone = w < 560;
  const bw = (n: number) => Math.max(phone ? 60 : 90, ((phone ? w : w * 0.55) - 20) * Math.sqrt(n / max));
  const last = bands[bands.length - 1]!;
  const title = `From ${max.toLocaleString("en-IN")} stocks, ${last.count} are left after every test`;
  return (
    <Figure pic="funnel" title={title} how="Each band is one test; its width shows how many stocks pass it." alt={`Stocks left after each test: ${bands.map((b) => `${b.label}: ${b.count}`).join("; ")}.`}
      table={{ cols: ["Test", "Stocks left", "Rule"], rows: bands.map((b) => [b.label, b.count, b.rule]) }} before={before} values={{ bands: bands.length, first: max, last: last.count }}>
      <div ref={ref}><svg width={w} height={phone ? bands.length * (bh + 22) : H} viewBox={`0 0 ${w} ${phone ? bands.length * (bh + 22) : H}`}>
        {bands.map((b, i) => { const ww = bw(b.count), cx = phone ? w / 2 : (w * 0.55) / 2, yy = phone ? i * (bh + 22) : i * (bh + gap), isLast = i === bands.length - 1;
          return <g key={b.label} className="pc-in" style={{ ["--i" as string]: i * 200 }} data-count={b.count} {...hit(`${b.label}: ${b.count} stocks. ${b.rule}`)}>
            <rect x={cx - ww / 2} y={yy} width={ww} height={bh} rx={3} fill={isLast ? C.teal : i === 0 ? C.greySoft : C.grey} fillOpacity={isLast ? 1 : 0.6} />
            <text x={cx} y={yy + bh / 2 + 5} textAnchor="middle" className="pc-strong" style={{ fill: isLast ? "var(--dc-on-solid)" : C.ink, fontSize: 15 }}>{b.count.toLocaleString("en-IN")}</text>
            <text x={phone ? 2 : w * 0.55 + 12} y={phone ? yy + bh + 15 : yy + bh / 2 + (isLast ? -2 : 5)} className={isLast ? "pc-strong" : ""}>{b.label}</text>
            {isLast ? <text x={phone ? w - 2 : w * 0.55 + 12} y={phone ? yy + bh + 15 : yy + bh / 2 + 21} textAnchor={phone ? "end" : "start"} className="pc-strong pc-ptr" data-pc="pointer">{phone ? "← the list" : "= the rows above"}</text> : null}</g>; })}
      </svg></div>
    </Figure>
  );
}

/* ---------- tonight's eight as mini price charts, one row each: price, group, five marks, distance under its high ---------- */
export interface Mini { sym: string; closes: number[]; dates: string[]; high: number; band: number; kind: string }
export interface ShortRow { sym: string; desc: string; status: string; tone: string; group: { name: string; word: string } | null; marks: boolean[]; count: number; dist: number; mini: Mini | null; bars?: Bars | null }
export const FIVE_LABELS = ["In the ready zone: within 1 usual daily move under its recent high", "Strength 90 or more, of 100", "Its group is leading", "Signs of steady buying today: 2 or more", "Its tight exit usually holds"];
export const underWords = (d: number) => (Math.abs(d) < 0.05 ? "at its recent high" : d < 0 ? `${Math.abs(d).toFixed(1)} usual daily moves under its high` : `${d.toFixed(1)} usual daily moves above its high`);
export function Shortlist({ rows, before, onPick }: { rows: ShortRow[]; before?: ReactNode; onPick?: (s: string) => void }) {
  /* redraw of 20 Nov 2026: the eight are the answer of this step, so they lead it as eight small price charts side by side (one form, one scale
     rule: each chart runs from its own 60-day low to its own high, the recent high dashed, the ready band tinted). Card number = the dot's number below. */
  const hit = useHit(); const cw = 260, ch = 104;
  const byN = new Map<number, number>(); rows.forEach((r) => byN.set(r.count, (byN.get(r.count) ?? 0) + 1));
  const title = `Tonight's ${rows.length === 8 ? "eight" : rows.length}: ${[...byN.entries()].sort((a, b) => b[0] - a[0]).map(([n, k]) => `${k} with ${n} of 5 things lining up`).join(", ")}`;
  const last = rows.map((r) => r.mini?.dates[r.mini.dates.length - 1]).filter(Boolean).sort().reverse()[0];
  return (
    <Figure pic="mini-charts" title={title} how="Each card: 60 days of price, its group, five marks (filled = lines up)."
      alt={rows.map((r) => `${r.sym}: ${r.count} of 5 (${FIVE_LABELS.filter((_, i) => r.marks[i]).join("; ")}); ${underWords(r.dist)}; group ${r.group ? `${r.group.name}, ${r.group.word}` : "not on file"}`).join(". ")}
      table={{ cols: ["Stock", "Lines up", ...FIVE_LABELS, "Distance from its high", "Group"], rows: rows.map((r) => [r.sym, `${r.count} of 5`, ...r.marks.map((m) => (m ? "yes" : "no")), underWords(r.dist), r.group ? `${r.group.name} (${r.group.word})` : "–"]) }} before={before}
      note={`Prices to ${last ? day(last) : "–"}.`} values={{ rows: rows.length, syms: rows.map((r) => r.sym).join(",") }}
      after={<p className="pc-under" data-pc="under">Sorted by how many of five things line up. This ordering has not been tested.</p>}>
      <ol className="pc-short">
        {rows.map((r, k) => { const m = r.mini, chg = m && m.closes.length > 1 ? 100 * (m.closes[m.closes.length - 1]! / m.closes[0]! - 1) : null;
          return <li key={r.sym} className="pc-in" style={{ ["--i" as string]: k * 90 }} data-sym={r.sym} data-status={r.status} data-count={r.count} data-marks={r.marks.map((x) => (x ? 1 : 0)).join("")} data-n={k + 1}>
            <button type="button" className="pc-short-row" onClick={onPick ? () => onPick(r.sym) : undefined}>
              <span className="pc-short-top"><i className="pc-short-n" data-el="ST-N">{k + 1}</i><span className="pc-short-id"><b>{r.sym}</b><span>{r.group ? `${r.group.name} · ${r.group.word}` : "group not on file"}</span></span><span className={`st-chip is-${r.tone}`} data-el="ST-STATUS">{r.status}</span></span>
              {m ? (() => { const lo = Math.min(...m.closes, m.band), hi = Math.max(...m.closes, m.high), x = lin(0, m.closes.length - 1, 3, cw - 8), y = lin(hi, lo, 16, ch - 6), lc = m.closes[m.closes.length - 1]!;
                return <svg className="pc-short-svg" viewBox={`0 0 ${cw} ${ch}`} preserveAspectRatio="none" data-n={m.closes.length} data-last={m.dates[m.dates.length - 1]} data-chg={chg == null ? "" : chg.toFixed(2)} {...hit(`${r.sym}: last close ${price(lc)} on ${day(m.dates[m.dates.length - 1]!)}; recent high ${price(m.high)}; ${chg == null ? "" : `${sgn(chg, 0)}% over these ${m.closes.length} sessions`}`)}>
                  <rect x={0} y={y(m.high)} width={cw} height={Math.max(1, y(m.band) - y(m.high))} fill={C.tealSoft} />
                  <line x1={0} x2={cw} y1={y(m.high)} y2={y(m.high)} stroke={C.ink3} strokeDasharray="3 2" vectorEffect="non-scaling-stroke" />
                  {(() => { const B = r.bars && r.bars.c.length >= m.closes.length && r.bars.d[r.bars.d.length - 1] === m.dates[m.dates.length - 1] ? r.bars : null;
                    if (!B) return <><path d={m.closes.map((c, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(c).toFixed(1)}`).join("")} fill="none" stroke={C.ink} strokeWidth={1.75} vectorEffect="non-scaling-stroke" data-pc="close-line" /><circle cx={x(m.closes.length - 1)} cy={y(lc)} r={3} fill={C.ink} /></>;
                    /* candles for the same days, on a scale that holds every high and low; volume in the strip under them */
                    const k0 = B.c.length - m.closes.length, n = m.closes.length, hs = B.h.slice(k0), ls = B.l.slice(k0), lo2 = Math.min(...ls, m.band), hi2 = Math.max(...hs, m.high), VS = 16, yc = lin(hi2, lo2, 14, ch - VS - 6), cwd = (cw - 6) / n, xc = (i: number) => 3 + cwd * (i + 0.5);
                    return <g data-pc="mini-candles" data-n={n}><rect x={0} y={0} width={cw} height={ch} fill={C.page} /><rect x={0} y={yc(m.high)} width={cw} height={Math.max(1, yc(m.band) - yc(m.high))} fill={C.tealSoft} /><line x1={0} x2={cw} y1={yc(m.high)} y2={yc(m.high)} stroke={C.ink3} strokeDasharray="3 2" vectorEffect="non-scaling-stroke" />
                      <Candles b={B} k0={k0} x={xc} y={yc} bw={Math.max(1.2, cwd * 0.62)} thin /><Volume b={B} k0={k0} x={xc} bw={Math.max(1.2, cwd * 0.62)} top={ch - VS - 1} height={VS} /></g>; })()}
                </svg>; })() : <span className="pc-short-none">no prices here</span>}
              <span className="pc-short-cap">{k === 0 ? <span className="pc-ptr pc-strong" data-pc="pointer">dashed = recent high</span> : <span />}{chg == null ? null : <em data-el="ST-CHG">{`${sgn(chg, 0)}% in ${m!.closes.length} sessions`}</em>}</span>
              <span className="pc-short-marks" aria-label={`${r.count} of 5 line up`}>{r.marks.map((on, i) => <i key={i} className={on ? "is-on" : ""} title={`${FIVE_LABELS[i]}: ${on ? "yes" : "no"}`} {...hit(`${FIVE_LABELS[i]}: ${on ? "yes" : "no"}`)} />)}<b>{r.count} of 5</b></span>
              <span className="pc-short-d" data-el="ST-DESC">{underWords(r.dist)}</span>
            </button></li>; })}
      </ol>
    </Figure>
  );
}

/* ---------- dot pile: 50 dots, each 2 of every 100 past trades, piled along a rupee scale (per Rs 100 risked); outcome_shapes.json ---------- */
export interface PileShape { asOf?: string; through?: string; id: string; name: string; state: string; seasoned: { trades: number; too_few: boolean; dot_pile: Record<string, any> | null } | null; all: { trades: number; too_few: boolean; dot_pile: Record<string, any> | null } | null; newlyPct: number | null; nullReason: string | null } // eslint-disable-line @typescript-eslint/no-explicit-any
const MKT: Record<string, string> = { rising: "helping", choppy: "mixed", falling: "hurting", all: "all" };
export const shapeNote = (s: { asOf?: string; through?: string } | null) => (s?.asOf ? `outcome_shapes.json, ${day(s.asOf)}; outcomes to ${s.through ? day(s.through) : "–"}.` : undefined);
export const ROUTING_NOTE = "Figures are for stocks that fit this kind of setup after the stronger signs were taken out first.";
/** compact: one row of the same 50 dots under the plan box (step 4), its title the one-sentence reading */
export function DotPile({ shape, before, compact }: { shape: PileShape | null; before?: ReactNode; compact?: boolean }) {
  const hit = useHit(); const [ref, W] = useWidth(); const [allStocks, setAll] = useState(false);
  const cell = shape ? (allStocks ? shape.all : shape.seasoned) : null, dp = cell && !cell.too_few ? cell.dot_pile : null;
  const which = allStocks ? "all stocks" : "without newly traded stocks";
  const sw = shape?.all ? <button type="button" className="pc-switch" aria-pressed={allStocks} data-pc="pile-switch" onClick={() => setAll((v) => !v)}>{allStocks ? "Without newly traded stocks" : "All stocks"}</button> : null;
  if (!shape || !dp) {
    const why = !shape ? "No record for this kind of setup." : shape.nullReason === "outcome_shapes.json is not on file here" ? "Not built yet: outcome_shapes.json is not on file here." : shape.nullReason ? "Never tested as a trade, so there is nothing to draw." : "Not enough past trades to draw this.";
    return <Figure pic="dot-pile" title={why} how="Each dot would stand for 2 of every 100 past trades." alt={why} table={{ cols: ["Kind of setup", "Note"], rows: [[shape?.name ?? "–", why]] }} before={before} extra={sw} values={{ empty: 1, kind: shape?.id ?? "" }}><p className="pc-empty" data-pc="empty">{why}</p></Figure>;
  }
  const q = dp.quantiles_per_100 as number[], avg = Number(dp.mean_per_100), lost = Number(dp.lost_pct), mw = MKT[shape.state] ?? shape.state;
  if (compact) {
    const w = Math.max(240, W), lo = Math.min(-150, ...q), hi = Math.max(150, ...q), x = lin(lo, hi, 8, w - 8), H = 58, yy = 22;
    const sentence = `Plans like this lost ${Math.round(lost)} of 100 times${avg > Number(dp.median_per_100) ? "; a few large winners made up some of it" : ""}; average ${rupees(avg)} per ₹100 risked`;
    return (
      <Figure pic="dot-pile" title={sentence} how="Each dot: 2 in 100 past trades of this kind." howMore={`${ROUTING_NOTE} ${shape.name}, ${mw} markets, ${which}, ${cell!.trades} trades.`}
        alt={`${sentence}. ${q.length} dots, ${which}, ${cell!.trades} trades of ${shape.name} in ${mw} markets.`} table={{ cols: ["Dot (percentile)", "Rupees per ₹100 risked"], rows: q.map((v, i) => [`${2 * i + 1}`, sgn(v, 1)]) }}
        note={shapeNote(shape)} values={{ kind: shape.id, state: shape.state, which: allStocks ? "all" : "seasoned", trades: cell!.trades, lost, avg, dots: q.length, compact: 1, asof: shape.asOf ?? "" }}>
        <div ref={ref}>{w >= 280 ? (() => {   /* room to pile: the same dots stacked, so the heap of stopped trades is seen as a heap */
          const xw = lin(lo, hi, 14, w - 14), bin = (hi - lo) / Math.max(24, Math.floor(w / 12)), st = new Map<number, number>();
          const pos = q.map((v) => { const b2 = Math.round((v - lo) / bin), k = st.get(b2) ?? 0; st.set(b2, k + 1); return { v, b: b2, k }; });
          const maxK = Math.max(...st.values()), step = clamp(230 / maxK, 5, 11), r = step / 2 - 0.5, Hp = Math.round(maxK * step + 64), base = Hp - 44, top = [...st.entries()].sort((m, n2) => n2[1] - m[1])[0]!, tx = xw(lo + top[0] * bin), full = q.filter((v) => v <= -90).length * 2;   // each dot is 2 in 100; "the whole risk" = ₹90 or more of every ₹100 risked
          return <svg width={w} height={Hp} viewBox={`0 0 ${w} ${Hp}`} data-pc="pile-stacked">
            <line x1={14} x2={w - 14} y1={base + 1} y2={base + 1} stroke={C.line} /><line x1={xw(0)} x2={xw(0)} y1={base - 8} y2={base + 6} stroke={C.ink} strokeWidth={2} /><text x={Math.abs(xw(avg) - xw(0)) < 16 ? xw(0) + 5 : xw(0)} y={base + 18} textAnchor={Math.abs(xw(avg) - xw(0)) < 16 ? "start" : "middle"} className="pc-strong">₹0</text>
            <text x={14} y={base + 18} className="pc-muted">← lost</text><text x={w - 14} y={base + 18} textAnchor="end" className="pc-muted">gained →</text>
            {pos.map((d, i) => <circle key={i} className="pc-in" style={{ ["--i" as string]: i * 14 }} cx={xw(lo + d.b * bin)} cy={base - r - 1 - d.k * step} r={r} fill={d.v < 0 ? C.amber : C.teal} {...hit(`2 in 100 trades: ${rupees(d.v)} per ₹100 risked`)} />)}
            <text x={tx + 14} y={Math.max(14, base - top[1] * step + 12)} className="pc-strong pc-ptr" data-pc="pointer" data-full={full}>← lost the whole risk: {full} in 100</text>
            <line x1={xw(avg)} x2={xw(avg)} y1={base + 2} y2={base + 26} stroke={C.ink} strokeWidth={2.5} />
            <text x={xw(avg) + 5} y={Hp - 4} className="pc-strong pc-ptr" data-pc="pointer">average {rupees(avg)}</text>
          </svg>; })() : <svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
          <line x1={x(0)} x2={x(0)} y1={14} y2={38} stroke={C.ink} strokeWidth={1.5} />
          {q.map((v, i) => <circle key={i} cx={x(v)} cy={yy} r={4.5} fill={v < 0 ? C.amber : C.teal} fillOpacity={0.55} {...hit(`2 in 100 trades: ${rupees(v)} per ₹100 risked`)} />)}
          <line x1={x(avg)} x2={x(avg)} y1={30} y2={42} stroke={C.ink} strokeWidth={2.5} />
          <text x={x(0) + 4} y={10} className="pc-muted">₹0</text>
          {(() => { const lbl = `average ${rupees(avg)}`, fitsLeft = x(avg) - 4 - tw(lbl) >= 2; return <text x={fitsLeft ? x(avg) - 4 : x(avg) + 4} y={H - 2} textAnchor={fitsLeft ? "end" : "start"} className="pc-strong pc-ptr" data-pc="pointer">{lbl}</text>; })()}
        </svg>}</div>
      </Figure>
    );
  }
  const w = Math.max(300, W), lo = Math.min(-150, ...q), hi = Math.max(150, ...q), x = lin(lo, hi, 16, w - 16), bin = (hi - lo) / Math.max(24, Math.floor(w / 12));
  const stacks = new Map<number, number>(); const pos = q.map((v) => { const b = Math.round((v - lo) / bin); const k = stacks.get(b) ?? 0; stacks.set(b, k + 1); return { v, b, k }; });
  const maxK = Math.max(...stacks.values()), r = 5, H = Math.max(150, maxK * (2 * r + 2) + 78), base = H - 42, cxOf = (p: { b: number }) => x(lo + p.b * bin);
  const cl = [...stacks.entries()].sort((a, b) => b[1] - a[1])[0]!, clX = x(lo + cl[0] * bin), clTop = base - cl[1] * (2 * r + 2);
  const tail = pos[pos.length - 1]!;
  const title = `${Math.round(lost)} of 100 past “${shape.name}” trades in ${mw} markets lost; a few large winners carry the result`;
  return (
    <Figure pic="dot-pile" title={title} how="Each dot is 2 of every 100 past trades. Left of zero: lost money." howMore={`${ROUTING_NOTE} After a cost of about ₹${Math.round(Number(dp.median_cost_per_100))} per ₹100 risked, a stopped trade sits a little left of −₹100.`}
      alt={`${q.length} dots, each 2 in 100 past trades of ${shape.name} in ${mw} markets (${which}, ${cell!.trades} trades): ${Math.round(lost)} of 100 lost; average ${rupees(avg)} per ₹100 risked; middle trade ${rupees(Number(dp.median_per_100))}; ${Math.round(Number(dp.reached_3x_risk_pct))} of 100 reached 3 times the risk.`}
      table={{ cols: ["Dot (percentile)", "Rupees per ₹100 risked"], rows: q.map((v, i) => [`${2 * i + 1}`, sgn(v, 1)]) }} before={before} extra={sw}
      note={shapeNote(shape)} values={{ kind: shape.id, state: shape.state, which: allStocks ? "all" : "seasoned", trades: cell!.trades, lost, avg, dots: q.length, asof: shape.asOf ?? "" }}
      after={<p className="pc-under" data-pc="under">{Math.round(lost)} of 100 lost; the average was {rupees(avg)} per ₹100 risked ({cell!.trades.toLocaleString("en-IN")} past trades, {which}).</p>}>
      <div ref={ref}><svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
        {/* zero as a tick on the baseline (the colours split there), so no pointer text crosses an axis line */}
        <line x1={16} x2={w - 16} y1={base + 1} y2={base + 1} stroke={C.line} /><line x1={x(0)} x2={x(0)} y1={base - 8} y2={base + 6} stroke={C.ink} strokeWidth={2} /><text x={x(0)} y={base + 18} textAnchor="middle" className="pc-strong">₹0</text>
        <line x1={x(-100)} x2={x(-100)} y1={base - 4} y2={base + 4} stroke={C.ink3} /><text x={x(-100)} y={base + 18} textAnchor="middle" className="pc-muted">{MINUS}₹100</text>
        <text x={x(hi)} y={base + 18} textAnchor="end" className="pc-muted">+₹{Math.round(hi)}</text>
        {pos.map((p, i) => <circle key={i} className="pc-in" style={{ ["--i" as string]: i * 18 }} cx={cxOf(p)} cy={base - r - p.k * (2 * r + 2)} r={r} fill={p.v < 0 ? C.amber : C.teal} {...hit(`2 in 100 trades: ${rupees(p.v)} per ₹100 risked`)} />)}
        {(() => { const lbl = "most trades end here: stopped out", left = clX - 12 - tw(lbl + " →") > 16; return <text x={left ? clX - 12 : clX + 12} y={Math.max(14, clTop + 10)} textAnchor={left ? "end" : "start"} className="pc-strong pc-ptr" data-pc="pointer">{left ? `${lbl} →` : `← ${lbl}`}</text>; })()}
        <text x={cxOf(tail)} y={base - 2 * r - 10} textAnchor="end" className="pc-strong pc-ptr" data-pc="pointer">a few large winners carry the result →</text>
        <line x1={x(avg)} x2={x(avg)} y1={base + 2} y2={base + 26} stroke={C.ink} strokeWidth={2.5} />
        <text x={x(avg) + 5} y={H - 2} className="pc-strong">average {rupees(avg)}</text>
      </svg></div>
    </Figure>
  );
}

/* ---------- progress rings: one per paper test, trades finished of the number needed ---------- */
export interface Ring { id: string; label: string; closed: number; need: number }
export function ProgressRings({ rings, before }: { rings: Ring[]; before?: ReactNode }) {
  const hit = useHit(); const done = rings.reduce((s, r) => s + r.closed, 0), need = rings.reduce((s, r) => s + r.need, 0);
  const title = done === 0 ? `No paper test has finished a trade yet: 0 of ${need.toLocaleString("en-IN")} needed` : `${done} of ${need.toLocaleString("en-IN")} trades needed have finished`;
  return (
    <Figure pic="progress-rings" title={title} how="Each ring fills as its trades finish." alt={rings.map((r) => `${r.label}: ${r.closed} of ${r.need} trades finished`).join("; ")}
      table={{ cols: ["Paper test", "Trades finished", "Needed"], rows: rings.map((r) => [r.label, r.closed, r.need]) }} before={before} values={{ rings: rings.length, closed: done, need }}>
      <div className="pc-rings">
        {rings.map((r, i) => { const f = r.need ? clamp(r.closed / r.need, 0, 1) : 0, R = 22, L = 2 * Math.PI * R;
          return <div key={r.id} className="pc-ring pc-in" style={{ ["--i" as string]: i * 60 }} data-id={r.id} data-closed={r.closed} data-need={r.need} {...hit(`${r.label}: ${r.closed} of ${r.need} trades finished`)}>
            <svg width={58} height={58} viewBox="0 0 58 58"><circle cx={29} cy={29} r={R} fill="none" stroke={C.greySoft} strokeWidth={7} />
              <circle cx={29} cy={29} r={R} fill="none" stroke={C.teal} strokeWidth={7} strokeDasharray={`${f * L} ${L}`} transform="rotate(-90 29 29)" />
              <text x={29} y={33} textAnchor="middle" className="pc-strong" style={{ fontSize: 12 }}>{r.closed}</text></svg>
            <div><b>{r.label}</b>{r.closed} of {r.need} finished</div></div>; })}
      </div>
      <p className="pc-keyrow"><span className="pc-ptr" data-pc="pointer">Full ring = ready to judge</span></p>
    </Figure>
  );
}
