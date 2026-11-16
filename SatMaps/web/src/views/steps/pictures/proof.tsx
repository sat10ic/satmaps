/* Step 5 pictures (design v3 rev 2, section 4, step 5): every tested setup as a square, before-and-after connectors, results on one line. */
import type { ReactNode } from "react";
import { C, Figure, MINUS, lin, sgn, useHit, useWidth } from "./kit";

/* ---------- 487 squares: one per setup tested; teal made money, grey better than random only, amber no advantage ---------- */
export function SetupSquares({ total, money, beats, before }: { total: number; money: number; beats: number; before?: ReactNode }) {
  const hit = useHit(); const none = total - money - beats; const cols = 30;
  const title = money === 0 ? `None of the ${total} setups tested has been shown to make money; ${beats} beat picking at random` : `${money} of ${total} setups tested made money`;
  const cells = Array.from({ length: total }, (_, i) => (i < money ? "money" : i < money + beats ? "beats" : "none"));
  const col = { money: C.teal, beats: C.grey, none: C.amber } as const, word = { money: "made money", beats: "better than picking at random, but has not made money", none: "no advantage" } as const;
  return (
    <Figure pic="setup-squares" title={title} how="One square per setup tested. Teal made money; grey beat random; amber nothing." alt={`${total} setups tested: ${money} made money, ${beats} better than picking at random but have not made money, ${none} showed no advantage.`}
      table={{ cols: ["Result", "Setups"], rows: [["made money", money], ["better than picking at random, but has not made money", beats], ["no advantage", none]] }} before={before} values={{ total, money, beats, none }}>
      <div className="pc-squares" style={{ gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))`, maxWidth: 640 }}>
        {cells.map((k, i) => <i key={i} className="pc-in" data-k={k} style={{ background: col[k], ["--i" as string]: Math.floor(i / cols) * 40 }} {...hit(`${word[k]}: ${k === "money" ? money : k === "beats" ? beats : none} of ${total}`)} />)}
      </div>
      <div className="pc-keyrow"><span className="pc-ptr" data-pc="pointer"><b style={{ background: C.grey }} />{beats} beat random</span><span><b style={{ background: C.amber }} />{none} no advantage</span><span><b style={{ background: C.teal }} />{money} made money</span></div>
    </Figure>
  );
}

/* ---------- before-and-after connectors on one rupee scale (per Rs 100 risked, a trade) ---------- */
export interface Pair { label: string; before: number; after: number }
export function Connectors({ pairs, what, beforeWord, afterWord, before }: { pairs: Pair[]; what: string; beforeWord: string; afterWord: string; before?: ReactNode }) {
  const hit = useHit(); const [ref, W] = useWidth();
  const w = Math.max(300, W), phone = w < 560, lab = phone ? 0 : 230, rowH = phone ? 52 : 36, H = pairs.length * rowH + 34;
  const all = pairs.flatMap((p) => [p.before, p.after]), lo = Math.min(-5, ...all), hi = Math.max(5, ...all), x = lin(lo, hi, lab + 16, w - 16);
  const big = [...pairs].sort((a, b) => Math.abs(b.after - b.before) - Math.abs(a.after - a.before))[0]!;
  const title = `${big.label} shrank most once the trap was removed: ${sgn(big.before)} to ${sgn(big.after)} rupees per ₹100 risked`;
  return (
    <Figure pic="connectors" title={title} how={`Hollow dot: ${beforeWord}. Solid: ${afterWord}. Long line: inflated.`} alt={pairs.map((p) => `${p.label}: ${sgn(p.before, 1)} ${beforeWord}, ${sgn(p.after, 1)} ${afterWord} (${what})`).join("; ")}
      table={{ cols: ["Result", beforeWord, afterWord], rows: pairs.map((p) => [p.label, sgn(p.before, 1), sgn(p.after, 1)]) }} before={before} values={{ pairs: pairs.length, biggest: big.label }}>
      <div ref={ref}><svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
        {/* phone: the zero line is drawn per row, under each row's name, so no name crosses it */}
        {phone ? pairs.map((_, i) => { const cy = i * rowH + 36; return <line key={i} x1={x(0)} x2={x(0)} y1={cy - 9} y2={cy + 9} stroke={C.ink} strokeWidth={1.5} />; })
          : <line x1={x(0)} x2={x(0)} y1={4} y2={H - 22} stroke={C.ink} strokeWidth={1.5} />}<text x={x(0)} y={H - 6} textAnchor="middle" className="pc-strong">₹0</text>
        <text x={x(lo)} y={H - 6} className="pc-muted">{MINUS}₹{Math.round(Math.abs(lo))}</text><text x={x(hi)} y={H - 6} textAnchor="end" className="pc-muted">+₹{Math.round(hi)}</text>
        {pairs.map((p, i) => { const cy = i * rowH + (phone ? 36 : rowH / 2 + 4), hiL = p === big;
          return <g key={p.label} className="pc-in" style={{ ["--i" as string]: i * 200 }} data-label={p.label} data-before={p.before} data-after={p.after}>
            <text x={phone ? 16 : 0} y={phone ? cy - 14 : cy + 4} className={hiL ? "pc-strong" : ""}>{p.label}</text>
            <rect x={Math.min(x(p.before), x(p.after)) - 8} y={cy - 10} width={Math.abs(x(p.before) - x(p.after)) + 16} height={20} fill="transparent" {...hit(`${p.label}: ${sgn(p.before, 1)} → ${sgn(p.after, 1)} rupees per ₹100 risked`)} />
            <line x1={x(p.before)} x2={x(p.after)} y1={cy} y2={cy} stroke={hiL ? C.ink : C.grey} strokeWidth={hiL ? 2.5 : 1.5} pointerEvents="none" />
            <circle cx={x(p.before)} cy={cy} r={5} fill={C.page} stroke={hiL ? C.ink : C.grey} strokeWidth={2} pointerEvents="none" />
            <circle cx={x(p.after)} cy={cy} r={5} fill={hiL ? C.ink : C.grey} pointerEvents="none" />
            {hiL ? <text x={x(p.after)} y={cy - 9} textAnchor="middle" className="pc-strong pc-ptr" data-pc="pointer">after</text> : null}</g>; })}
      </svg></div>
    </Figure>
  );
}

/* ---------- results on one line: every study a marker with its likely range; zero drawn boldly ---------- */
export interface Result { id: string; label: string; mean: number; lo: number; hi: number }
export function ResultsLine({ items, before }: { items: Result[]; before?: ReactNode }) {
  const hit = useHit(); const [ref, W] = useWidth();
  const w = Math.max(300, W), phone = w < 560, lab = phone ? 0 : 250, rowH = phone ? 40 : 24, H = items.length * rowH + 34;
  const lo = Math.min(-10, ...items.map((r) => r.lo)), hi = Math.max(10, ...items.map((r) => r.hi)), x = lin(lo, hi, lab + 12, w - 12);
  const sorted = [...items].sort((a, b) => b.hi - a.hi), closest = sorted[0]!;
  const tone = (r: Result) => (r.lo > 0 ? C.teal : r.hi < 0 ? C.amber : C.grey);
  const clear = items.filter((r) => r.lo > 0).length;
  const title = clear === 0 ? `No study's likely range sits clear above zero; closest: ${closest.label}` : `${clear} of ${items.length} studies sit clear above zero`;
  return (
    <Figure pic="results-line" title={title} how="Each line is a study's likely range a day. Grey touches zero; amber below." alt={sorted.map((r) => `${r.label}: ${sgn(r.mean, 1)} (likely ${sgn(r.lo, 1)} to ${sgn(r.hi, 1)}) rupees per ₹100 risked a day`).join("; ")}
      table={{ cols: ["Study", "Average a day", "Likely low", "Likely high"], rows: sorted.map((r) => [r.label, sgn(r.mean, 1), sgn(r.lo, 1), sgn(r.hi, 1)]) }} before={before} values={{ items: items.length, clear, closest: closest.label }}>
      <div ref={ref}><svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
        {phone ? sorted.map((_, i) => { const cy = i * rowH + 30; return <line key={i} x1={x(0)} x2={x(0)} y1={cy - 7} y2={cy + 7} stroke={C.ink} strokeWidth={2.5} />; })
          : <line x1={x(0)} x2={x(0)} y1={4} y2={H - 22} stroke={C.ink} strokeWidth={2.5} />}<text x={x(0)} y={H - 6} textAnchor="middle" className="pc-strong">₹0</text>
        <text x={x(lo)} y={H - 6} className="pc-muted">{MINUS}₹{Math.round(Math.abs(lo))}</text><text x={x(hi)} y={H - 6} textAnchor="end" className="pc-muted">+₹{Math.round(hi)}</text>
        {sorted.map((r, i) => { const cy = i * rowH + (phone ? 30 : rowH / 2 + 4), top = r === closest;
          return <g key={r.id} className="pc-in" style={{ ["--i" as string]: i * 40 }} data-id={r.id} data-mean={r.mean} data-lo={r.lo} data-hi={r.hi} {...hit(`${r.label}: ${sgn(r.mean, 1)}, likely ${sgn(r.lo, 1)} to ${sgn(r.hi, 1)} rupees per ₹100 risked a day`)}>
            <rect x={0} y={cy - rowH / 2} width={w} height={rowH} fill="transparent" />
            <text x={phone ? 12 : 0} y={phone ? cy - 9 : cy + 4} className={top ? "pc-strong" : ""} style={{ fontSize: 12 }}>{r.label}</text>
            <line x1={x(r.lo)} x2={x(r.hi)} y1={cy} y2={cy} stroke={tone(r)} strokeWidth={top ? 4 : 2.5} strokeLinecap="round" />
            <circle cx={x(r.mean)} cy={cy} r={top ? 5 : 3.5} fill={C.ink} />
            {top ? <text x={x(r.hi) + 6} y={cy + 4} className="pc-strong pc-ptr" data-pc="pointer" textAnchor={x(r.hi) > w - 80 ? "end" : "start"} dx={x(r.hi) > w - 80 ? -12 : 0}>closest</text> : null}</g>; })}
      </svg></div>
    </Figure>
  );
}

/* ---------- call timeline (lane ids such as F17_LEADER_N10 stay off this picture: workshop codes; the Track Record screen names them): the tool's own saved calls (track_record.json recent_calls), one dot per call on its call day, up or down by its result ---------- */
export interface Call { id: string; sym: string; lane: string; day: string; status: string; basis: string; pct: number | null; avg: number | null }
const MONS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], dd = (iso: string) => `${Number(iso.slice(8, 10))} ${MONS[Number(iso.slice(5, 7)) - 1]}`;
export function CallTimeline({ calls, latest, before }: { calls: Call[]; latest: string; before?: ReactNode }) {
  const hit = useHit(); const [ref, W] = useWidth();
  const days = [...new Set(calls.map((c) => c.day))].sort(), scored = calls.filter((c) => c.pct != null), open = calls.filter((c) => c.status === "OPEN").length, closed = calls.filter((c) => c.status === "CLOSED").length, other = calls.length - open - closed;
  const w = Math.max(300, W), H = 260, colW = (w - 60) / Math.max(1, days.length), mx = Math.max(5, ...scored.map((c) => Math.abs(c.pct!))), y = lin(mx, -mx, 18, H - 40);
  const title = `Only ${days.length} call days so far; ${open} of the ${calls.length} calls shown are still open, marked at the ${dd(latest)} close`;
  return (
    <Figure pic="call-timeline" title={title} how="One dot per saved call, by its result so far. Hollow: still open."
      alt={`${calls.length} saved calls on ${days.map(dd).join(", ")}: ${closed} closed, ${open} still open (marked at the ${dd(latest)} close), ${other} not filled or waiting. ${scored.filter((c) => c.pct! > 0).length} above zero so far, ${scored.filter((c) => c.pct! < 0).length} below.`}
      table={{ cols: ["Call day", "Stock", "Status", "Result so far, % of buy", "Average stock, same days, %"], rows: calls.map((c) => [c.day, c.sym, c.status === "OPEN" ? "open (marked)" : c.status.toLowerCase().replace("_", " "), c.pct == null ? "–" : c.pct.toFixed(2), c.avg == null ? "–" : c.avg.toFixed(2)]) }}
      before={before} values={{ calls: calls.length, days: days.length, open, closed, other }}>
      <div ref={ref}><svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
        <line x1={40} x2={w - 10} y1={y(0)} y2={y(0)} stroke={C.ink} strokeWidth={1.5} /><text x={4} y={y(0) + 4} className="pc-strong">0%</text>
        <text x={4} y={y(mx) + 4} className="pc-muted">+{Math.round(mx)}%</text><text x={4} y={y(-mx) + 4} className="pc-muted">{MINUS}{Math.round(mx)}%</text>
        {days.map((d, k) => { const cs = calls.filter((c) => c.day === d), cx0 = 50 + k * colW;
          return <g key={d} data-day={d}>
            <text x={cx0 + colW / 2 - 10} y={H - 22} textAnchor="middle" className="pc-strong">{dd(d)}</text>
            <text x={cx0 + colW / 2 - 10} y={H - 6} textAnchor="middle" className="pc-muted">{cs.length} calls</text>
            {cs.map((c, i) => { const cx = cx0 + ((i + 0.5) / cs.length) * (colW - 20), isOpen = c.status === "OPEN";
              return c.pct == null ? <rect key={c.id} x={cx - 1.5} y={y(0) - 1.5} width={3} height={3} fill={C.grey} {...hit(`${c.sym} (${dd(c.day)}): ${c.status.toLowerCase().replace("_", " ")}`)} />
                : <circle key={c.id} className="pc-in" style={{ ["--i" as string]: k * 200 + i * 10 }} cx={cx} cy={y(c.pct)} r={4} fill={isOpen ? C.page : C.ink} stroke={C.ink} strokeWidth={1.5} {...hit(`${c.sym} (${dd(c.day)}): ${c.pct >= 0 ? "+" : MINUS}${Math.abs(c.pct).toFixed(1)}% ${isOpen ? `so far, marked at ${dd(latest)}` : "closed"}${c.avg != null ? `; the average stock ${c.avg >= 0 ? "+" : MINUS}${Math.abs(c.avg).toFixed(1)}%` : ""}`)} />; })}
          </g>; })}
        <text x={w - 10} y={14} textAnchor="end" className="pc-strong pc-ptr" data-pc="pointer">hollow = still open, marked at {dd(latest)}</text>
      </svg></div>
    </Figure>
  );
}
