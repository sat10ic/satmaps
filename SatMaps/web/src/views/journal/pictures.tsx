/* The pictures of "Your trades against your plan" (spec 4, 7): the hero (which leak cost most), the four meters, the running totals and the
   trade ladder. Each picture is drawn in SVG through the step screens' kit (Figure: title, how-to-read line, hover figures, show as table),
   one highlighted thing in amber, the rest grey; teal = as planned. Labels inside the pictures are SVG text. */
import type { ReactNode } from "react";
import { Figure, useHit, useWidth, C, clamp, lin } from "@/views/steps/pictures/kit";
import { LEAK_LABEL, LEAK_VERB, dShort, inr, runOf, weeks13, type Analysis, type LeakKind, type Trade, type WinRead } from "./model";

const x2 = (v: number) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(2)}x`;
const x1 = (v: number) => `${Math.abs(v) < 0.05 ? "" : v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(1)}x`;
const words = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

/* ---------------- TJ-HERO ---------------- */
export function Hero({ a, w }: { a: Analysis; w: WinRead }) {
  const [ref, W] = useWidth(560), hit = useHit();
  const top = w.hero[0]!, any = top.rs > 0, max = Math.max(1, top.rs), lab = 128, val = 86, bw = Math.max(60, W - lab - val - 8), sx = lin(0, max, 0, bw), row = 30;
  const title = any ? `${LEAK_VERB[top.kind]} cost the most: ${inr(top.rs)}` : "Nothing lost to the four leaks in this window.";
  const alt = `Rupees lost against your plan, by leak: ${w.hero.map((h) => `${LEAK_LABEL[h.kind]} ${inr(h.rs)}`).join("; ")}. Too many trades overlaps the other three.`;
  const greys = a.greys.filter((g) => w.start == null || g.date >= w.start);
  return (
    <Figure pic="tj-hero" el="TJ-HERO" title={title} how="longer bar = more lost against your plan." alt={alt}
      values={{ top: any ? top.kind : "none", ...Object.fromEntries(w.hero.map((h) => [`rs-${h.kind}`, Math.round(h.rs)])) }}
      table={{ cols: ["Leak", "Rupees in the window", "Trades"], rows: w.hero.map((h) => [LEAK_LABEL[h.kind], inr(h.rs), new Set(a.leaks.filter((l) => l.kind === h.kind && (w.start == null || l.date >= w.start)).map((l) => l.sym)).size]) }}
      after={<div className="tj-under">
        <p className="tj-result" data-el="TJ-RESULT" data-result={w.result == null ? "" : Math.round(w.result)} data-closed={w.closedN}>{w.result == null ? "No closed trades in this window." : <>Your result: <b className={w.result < 0 ? "is-dn" : "is-up"}>{inr(w.result)}</b>, before charges.</>}</p>
        <p className="tj-fine">* overlaps the three above.{greys.length ? ` Not counted: ${greys.map((g) => `${inr(g.rs)} ${g.note}`).join("; ")}.` : ""}</p>
      </div>}>
      <div ref={ref}>
        <svg width={W} height={row * 4 + 4} role="presentation">
          {w.hero.map((h, i) => {
            const y = i * row + 4, len = h.rs > 0 ? Math.max(3, sx(h.rs)) : 1, hot = any && i === 0;
            return (<g key={h.kind} className="pc-in" style={{ ["--i" as string]: i * 80 }} data-kind={h.kind} data-rs={Math.round(h.rs)} {...hit(`${LEAK_LABEL[h.kind]}: ${inr(h.rs)} lost against your plan${h.kind === "count" ? " (overlaps the other three)" : ""}`)}>
              <rect x={0} y={y - 2} width={W} height={row - 2} fill="transparent" />
              <text x={0} y={y + 15} className={hot ? "pc-strong" : undefined}>{LEAK_LABEL[h.kind]}{h.kind === "count" ? " *" : ""}</text>
              <rect x={lab} y={y + 3} width={len} height={h.rs > 0 ? 16 : 16} fill={h.rs > 0 ? (hot ? C.amber : C.grey) : C.ink3} rx={0} />
              <text x={lab + len + 8} y={y + 15} className={hot ? "pc-strong" : "pc-muted"}>{inr(h.rs)}</text>
            </g>);
          })}
        </svg>
      </div>
    </Figure>
  );
}

/* ---------------- TJ-RUN: running total of one leak, all history, window shaded ---------------- */
export function Run({ a, kind, start }: { a: Analysis; kind: LeakKind; start: string | null }) {
  const [ref, W] = useWidth(300), hit = useHit();
  const pts = runOf(a, kind), total = pts.at(-1)?.cum ?? 0, first = [a.trades[0]?.firstDate, pts[0]?.date].filter((d): d is string => !!d).sort()[0] ?? a.asOf;
  const t = (d: string) => new Date(`${d}T00:00:00Z`).getTime(), lw = 104, H = 34, iw = Math.max(40, W - lw - 4);
  const sx = lin(t(first), Math.max(t(a.asOf), t(first) + 864e5), 0, iw), sy = lin(0, Math.max(1, total), H - 3, 3);
  let d = `M0 ${sy(0)}`; for (const p of pts) d += ` H${sx(t(p.date))} V${sy(p.cum)}`; d += ` H${iw}`;
  const ws = start == null ? 0 : clamp(sx(t(start)), 0, iw);
  const alt = `${LEAK_LABEL[kind]}, running total over all your trades: ${inr(total)} so far${pts.length ? `, from ${dShort(pts[0]!.date)}` : ""}.`;
  return (
    <div ref={ref} className="tj-run" data-el="TJ-RUN" data-kind={kind} data-total={Math.round(total)} data-points={pts.length} role="img" aria-label={alt}>
      <svg width={W} height={H} role="presentation">
        <rect x={ws} y={0} width={Math.max(0, iw - ws)} height={H} fill={C.panel} />
        <line x1={0} x2={iw} y1={sy(0)} y2={sy(0)} stroke={C.line} />
        <path d={d} fill="none" stroke={total > 0 ? C.amber : C.ink3} strokeWidth={2} {...hit(alt)} />
        <text x={iw + 6} y={H / 2 + 4} className="pc-strong">so far {inr(total)}</text>
      </svg>
    </div>
  );
}

/* ---------------- TJ-M-ENTRY: dot strip of entry gaps ---------------- */
export function EntryMeter({ a, w }: { a: Analysis; w: WinRead }) {
  const [ref, W] = useWidth(300), hit = useHit(), tol = a.settings.entry_tol;
  const ts = w.trades.filter((t) => t.entry), off = ts.filter((t) => t.entry!.off);
  const lo = Math.min(-0.25, ...ts.map((t) => t.entry!.gap)), hi = Math.max(1, ...ts.map((t) => t.entry!.gap)), pad = 14, sx = lin(lo, hi, pad, W - pad);
  const rows: { t: Trade; x: number; row: number }[] = [];
  for (const t of [...ts].sort((p, q) => p.entry!.gap - q.entry!.gap)) { const x = sx(t.entry!.gap); let row = 0; while (rows.some((r) => r.row === row && Math.abs(r.x - x) < 12)) row++; rows.push({ t, x, row }); }
  const nr = Math.max(1, ...rows.map((r) => r.row + 1)), H = 30 + nr * 13 + 18, base = 22;
  const title = ts.length ? `Bought late: ${off.length} of ${ts.length} buys above plan` : "Bought late: no matched buys";
  const alt = ts.length ? `Entry gaps in times your planned risk: ${ts.map((t) => `${t.symbol} ${x2(t.entry!.gap)}${t.entry!.aboveMax ? " above the highest price" : ""}`).join("; ")}.` : "No matched buys in this window.";
  return (
    <Figure pic="tj-entry" el="TJ-M-ENTRY" title={title} how="dot = a buy; right of the line = paid more." alt={alt} values={{ n: ts.length, off: off.length }}
      table={{ cols: ["Stock", "Planned buy", "Paid", "Gap (x planned risk)", "Rupees"], rows: ts.map((t) => [t.symbol, t.entry!.b.toFixed(2), t.f.toFixed(2), x2(t.entry!.gap), inr(t.entry!.rs)]) }}
      after={<Run a={a} kind="entry" start={w.start} />}>
      <div ref={ref}>{!ts.length ? <p className="pc-empty tj-empty" data-pc="empty">No matched buys in this window.</p> :
        <svg width={W} height={H} role="presentation">
          <text x={sx(0)} y={12} textAnchor="middle" className="pc-muted">plan</text>
          <line x1={sx(0)} x2={sx(0)} y1={base - 6} y2={H - 16} stroke={C.ink} strokeWidth={1.5} />
          <line x1={sx(tol)} x2={sx(tol)} y1={base - 6} y2={H - 16} stroke={C.ink3} strokeDasharray="2 3" />
          {rows.map(({ t, x, row }, i) => { const e = t.entry!, y = base + 4 + row * 13;
            return <g key={t.key} className="pc-in" style={{ ["--i" as string]: i * 40 }} data-sym={t.symbol} data-gap={e.gap.toFixed(4)} data-off={e.off ? 1 : 0} data-ring={e.aboveMax ? 1 : 0} {...hit(`${t.symbol}: planned ${e.b.toFixed(2)}, paid ${t.f.toFixed(2)} (${x2(e.gap)}); ${inr(e.rs)}${e.aboveMax ? "; above the highest price you'd pay" : ""}`)}>
              <circle cx={x} cy={y} r={5} fill={e.off ? C.amber : C.grey} />{e.aboveMax ? <circle cx={x} cy={y} r={8} fill="none" stroke={C.amber} strokeWidth={1.5} /> : null}</g>; })}
          {[0, 0.5, 1].map((v) => <text key={v} x={sx(v)} y={H - 2} textAnchor="middle" className="pc-muted">{v === 0 ? "0x" : `+${v}x`}</text>)}
        </svg>}</div>
    </Figure>
  );
}

/* ---------------- TJ-M-EXIT: bars per exit under the exit price ---------------- */
export function ExitMeter({ a, w }: { a: Analysis; w: WinRead }) {
  const [ref, W] = useWidth(300), hit = useHit();
  const ts = w.trades.filter((t) => t.exit && (t.exit.d0 || (t.exit.noPrices && t.exit.rs > 0)));
  ts.sort((p, q) => (p.open !== q.open ? (p.open ? -1 : 1) : p.lastDate < q.lastDate ? 1 : -1));
  const len = (t: Trade) => (t.open && t.exit!.lastClose != null ? Math.max(0, (t.exit!.s - t.exit!.lastClose) / t.r!) : t.exit!.below);
  const late = ts.filter((t) => t.exit!.late), lab = 78, rt = 64, iw = Math.max(60, W - lab - rt), max = Math.max(1, ...ts.map(len)), sx = lin(0, max, 0, iw), row = 22, H = ts.length * row + 20;
  const title = ts.length ? `Sold late: ${words(late.length, "exit")} past your exit price` : "Sold late: no exit price reached";
  const sess = (t: Trade) => (t.exit!.k == null ? "not counted" : t.open ? `open ${t.exit!.k} sess.` : `${t.exit!.k} sess.`);
  const alt = ts.length ? `Times your planned risk under the exit price when sold: ${ts.map((t) => `${t.symbol} ${len(t).toFixed(2)}x, ${sess(t)}${t.exit!.gap ? " (a gap, not late)" : ""}`).join("; ")}.` : "No trade reached its exit price in this window.";
  const gaps = ts.filter((t) => t.exit!.gap);
  return (
    <Figure pic="tj-exit" el="TJ-M-EXIT" title={title} how="bar = how far under your exit price you sold." alt={alt} values={{ n: ts.length, late: late.length }}
      table={{ cols: ["Stock", "Exit price", "Sold at", "Under (x planned risk)", "Sessions late", "Rupees"], rows: ts.map((t) => [t.symbol, t.exit!.s.toFixed(2), t.open ? `open, last ${t.exit!.lastClose?.toFixed(2) ?? "?"}` : (t.x ?? 0).toFixed(2), `${len(t).toFixed(2)}x`, t.exit!.k ?? "not counted", inr(t.open ? t.exit!.pending : t.exit!.rs)]) }}
      after={<><Run a={a} kind="exit" start={w.start} />{gaps.length ? <p className="tj-fine">Grey: {gaps.map((t) => `${t.symbol} ${inr(t.exit!.rs)}`).join(", ")} already under on the first allowed day, not counted.</p> : null}</>}>
      <div ref={ref}>{!ts.length ? <p className="pc-empty tj-empty" data-pc="empty">No trade reached its exit price in this window.</p> :
        <svg width={W} height={H} role="presentation">
          <line x1={lab} x2={lab} y1={0} y2={H - 16} stroke={C.amber} strokeWidth={1.5} />
          {ts.map((t, i) => { const e = t.exit!, y = i * row + 4, l = Math.max(2, sx(len(t))), col = e.late ? C.amber : C.grey;
            return <g key={t.key} className="pc-in" style={{ ["--i" as string]: i * 60 }} data-sym={t.symbol} data-k={e.k ?? ""} data-late={e.late ? 1 : 0} data-open={t.open ? 1 : 0} data-under={len(t).toFixed(4)} {...hit(`${t.symbol}: exit ${e.s.toFixed(2)}, ${t.open ? `last close ${e.lastClose?.toFixed(2)}, ${inr(e.pending)} under, not counted until sold` : `sold at ${(t.x ?? 0).toFixed(2)}, ${inr(e.rs)}`}; ${e.k == null ? "no prices on file: sessions not counted" : `${e.k} sessions late`}`)}>
              <text x={0} y={y + 12} className={e.late ? "pc-strong" : "pc-muted"}>{t.symbol}</text>
              {t.open ? <line x1={lab} x2={lab + l} y1={y + 8} y2={y + 8} stroke={col} strokeWidth={8} strokeDasharray="5 3" /> : <rect x={lab} y={y + 4} width={l} height={8} fill={col} />}
              <text x={lab + l + 6} y={y + 12} className="pc-muted">{sess(t)}</text></g>; })}
          {[0, 0.5, 1].filter((v) => v <= max).map((v) => <text key={v} x={lab + sx(v)} y={H - 2} textAnchor="middle" className="pc-muted">{v}x</text>)}
        </svg>}</div>
    </Figure>
  );
}

/* ---------------- TJ-M-SIZE: two band strips on a halving / doubling scale ---------------- */
export function SizeMeter({ a, w }: { a: Analysis; w: WinRead }) {
  const [ref, W] = useWidth(300), hit = useHit(), S = a.settings;
  const ts = w.trades.filter((t) => t.size), off = ts.filter((t) => t.size!.off);
  const lab = 58, sx = (v: number) => lab + ((clamp(Math.log2(Math.max(v, 1e-3)), -2, 2) + 2) / 4) * (W - lab - 10), rowH = 30, H = rowH * 2 + 20;
  const title = ts.length ? `Size off plan: ${off.length} of ${ts.length} outside the band` : "Size off plan: no matched trades";
  const saved = ts.reduce((s, t) => s + t.size!.saved, 0);
  const alt = ts.length ? `Rupees at risk as bought, against the plan and against your rule (${S.risk_pct}% of ${inr(S.account_rs)}): ${ts.map((t) => `${t.symbol} ${t.size!.vsPlan.toFixed(2)}x plan, ${t.size!.vsRule.toFixed(2)}x rule`).join("; ")}.` : "No matched trades in this window.";
  const strip = (r: number, name: string, lo: number, hi: number, get: (t: Trade) => number, outside: (t: Trade) => boolean) => {
    const y = r * rowH + 6, dots: { t: Trade; x: number; k: number }[] = [];
    for (const t of ts) { const x = sx(get(t)); let k = 0; while (dots.some((d) => d.k === k && Math.abs(d.x - x) < 10)) k++; dots.push({ t, x, k }); }
    return (<g key={name} data-row={name}>
      <text x={0} y={y + 13} className="pc-muted">{name}</text>
      <rect x={sx(lo)} y={y} width={sx(hi) - sx(lo)} height={18} fill={C.tealSoft} />
      <line x1={sx(1)} x2={sx(1)} y1={y - 2} y2={y + 20} stroke={C.teal} />
      {dots.map(({ t, x, k }, i) => { const o = outside(t); return <circle key={t.key} className="pc-in" style={{ ["--i" as string]: i * 40 }} cx={x} cy={y + 9 - Math.min(k, 2) * 4 + (k > 2 ? 0 : 0)} r={4.5} fill={t.size!.open ? "none" : o ? C.amber : C.grey} stroke={o ? C.amber : C.ink3} strokeWidth={t.size!.open ? 1.5 : 0}
        data-sym={t.symbol} data-v={get(t).toFixed(4)} data-out={o ? 1 : 0} {...hit(`${t.symbol}: ${inr(t.size!.A)} at risk as bought = ${get(t).toFixed(2)}x ${name === "vs plan" ? `the plan's ${inr(t.R!)}` : `your rule's ${inr((S.account_rs * S.risk_pct) / 100)}`}${t.size!.open ? " (open)" : ""}`)} />; })}
    </g>);
  };
  return (
    <Figure pic="tj-size" el="TJ-M-SIZE" title={title} how="dot = rupees at risk; band = as planned." alt={alt} values={{ n: ts.length, off: off.length }}
      howMore={`Band against the plan: ${S.size_lo}-${S.size_hi}x. Against your rule, under ${S.micro}x is much smaller than your rule. Your setting, not a tested number.`}
      table={{ cols: ["Stock", "At risk as bought", "x plan", "x rule", "Rupees"], rows: ts.map((t) => [t.symbol, inr(t.size!.A), t.size!.vsPlan.toFixed(2), t.size!.vsRule.toFixed(2), inr(t.size!.rs)]) }}
      after={<><Run a={a} kind="size" start={w.start} />{saved > 0 ? <p className="tj-fine">Sizing off plan also saved {inr(saved)} (grey, not counted).</p> : null}</>}>
      <div ref={ref}>{!ts.length ? <p className="pc-empty tj-empty" data-pc="empty">No matched trades in this window.</p> :
        <svg width={W} height={H} role="presentation">
          {strip(0, "vs plan", S.size_lo, S.size_hi, (t) => t.size!.vsPlan, (t) => t.size!.off)}
          {strip(1, "vs rule", S.micro, S.size_hi, (t) => t.size!.vsRule, (t) => t.size!.micro || t.size!.bigger)}
          {[[0.5, "1/2x"], [1, "1x"], [2, "2x"]].map(([v, l]) => <text key={l} x={sx(v as number)} y={H - 2} textAnchor="middle" className="pc-muted">{l}</text>)}
        </svg>}</div>
    </Figure>
  );
}

/* ---------------- TJ-M-COUNT: new trades a week, 13 weeks, cap line ---------------- */
export function CountMeter({ a, w }: { a: Analysis; w: WinRead }) {
  const [ref, W] = useWidth(300), hit = useHit(), cap = a.settings.week_cap, wk = weeks13(a);
  const over = wk.filter((x) => x.over > 0), max = Math.max(cap + 1, ...wk.map((x) => x.count)), H = 96, top = 14, bot = 18, sy = lin(0, max, H - bot, top);
  const lw = 22, bw = (W - lw) / 13, inW = (m: string) => w.start == null || addD(m, 6) >= w.start;
  const title = over.length ? `Too many trades: ${words(over.length, "week")} over ${cap}` : `Too many trades: no week over ${cap}`;
  const alt = `New trades a week, last 13 weeks to ${dShort(a.asOf)}, cap ${cap}: ${wk.map((x) => `${dShort(x.monday)} ${x.count}`).join(", ")}.`;
  return (
    <Figure pic="tj-count" el="TJ-M-COUNT" title={title} how="bar = new trades a week; line = your cap." alt={alt} values={{ cap, over: over.length, weeks: wk.map((x) => x.count).join(",") }}
      table={{ cols: ["Week of", "New trades", "Over the cap", "Busiest day"], rows: wk.map((x) => [dShort(x.monday), x.count, x.over, x.busiest ? `${dShort(x.busiest)} (${x.busiestN})` : "-"]) }}
      after={<Run a={a} kind="count" start={w.start} />}>
      <div ref={ref}>
        <svg width={W} height={H} role="presentation">
          {wk.map((x, i) => inW(x.monday) ? <rect key={`s${x.monday}`} x={lw + i * bw} y={0} width={bw} height={H - bot + 2} fill={C.panel} /> : null)}
          {wk.map((x, i) => { const X = lw + i * bw + 2, bwi = Math.max(2, bw - 4), yc = sy(Math.min(x.count, cap));
            return <g key={x.monday} className="pc-in" style={{ ["--i" as string]: i * 30 }} data-week={x.monday} data-count={x.count} data-over={x.over} {...hit(`Week of ${dShort(x.monday)}: ${x.count} new trade${x.count === 1 ? "" : "s"}${x.busiest ? `; busiest day ${dShort(x.busiest)} (${x.busiestN})` : ""}`)}>
              <rect x={lw + i * bw} y={0} width={bw} height={H} fill="transparent" />
              {x.count > 0 ? <rect x={X} y={yc} width={bwi} height={sy(0) - yc} fill={C.grey} /> : <rect x={X} y={sy(0) - 1} width={bwi} height={1} fill={C.ink3} />}
              {x.count > cap ? <rect x={X} y={sy(x.count)} width={bwi} height={sy(cap) - sy(x.count) - 1} fill={C.amber} /> : null}</g>; })}
          <line x1={lw} x2={W} y1={sy(cap)} y2={sy(cap)} stroke={C.ink} strokeDasharray="4 3" />
          <text x={0} y={sy(cap) + 4} className="pc-strong">{cap}</text><text x={W} y={sy(cap) - 4} textAnchor="end" className="pc-muted">cap</text>
          <text x={lw} y={H - 2} className="pc-muted">{dShort(wk[0]!.monday)}</text><text x={W} y={H - 2} textAnchor="end" className="pc-muted">to {dShort(a.asOf)}</text>
        </svg>
      </div>
    </Figure>
  );
}
const addD = (iso: string, n: number) => { const d = new Date(`${iso}T00:00:00Z`); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };

/* ---------------- TJ-CARD ladder: exit | plan buy | highest : your buy o, your sell *, last close . ---------------- */
export function Ladder({ t }: { t: Trade }) {
  const [ref, W] = useWidth(320), hit = useHit();
  if (!t.plan || t.s0 == null || t.b == null) return null;
  const last = t.open ? t.exit?.lastClose ?? null : null;
  const ps = [t.s0, t.b, t.f, ...(t.m != null ? [t.m] : []), ...(t.x != null ? [t.x] : []), ...(last != null ? [last] : [])];
  const lo = Math.min(...ps), hi = Math.max(...ps), padv = (hi - lo) * 0.08 || 1, sx = lin(lo - padv, hi + padv, 6, W - 6), H = 28, y = 14;
  const star = (cx: number) => { let d = ""; for (let i = 0; i < 10; i++) { const r = i % 2 ? 2.6 : 6.5, ang = -Math.PI / 2 + (i * Math.PI) / 5; d += `${i ? "L" : "M"}${(cx + r * Math.cos(ang)).toFixed(1)} ${(y + r * Math.sin(ang)).toFixed(1)}`; } return `${d}Z`; };
  const alt = `${t.symbol}: exit price ${t.s0.toFixed(2)}, planned buy ${t.b.toFixed(2)}${t.m != null ? `, highest ${t.m.toFixed(2)}` : ""}, bought ${t.f.toFixed(2)}${t.x != null ? `, sold ${t.x.toFixed(2)}` : ""}${last != null ? `, last close ${last.toFixed(2)}` : ""}.`;
  return (
    <div ref={ref} className="tj-ladder" role="img" aria-label={alt} data-pc="img">
      <svg width={W} height={H} role="presentation">
        <line x1={sx(lo)} x2={sx(hi)} y1={y} y2={y} stroke={C.line} strokeWidth={2} />
        <line x1={sx(t.s0)} x2={sx(t.b)} y1={y} y2={y} stroke={C.ink3} strokeWidth={1} />
        <rect x={sx(t.s0) - 1.5} y={y - 9} width={3} height={18} fill={C.amber} {...hit(`exit price ${t.s0.toFixed(2)}`)} />
        <rect x={sx(t.b) - 1} y={y - 9} width={2} height={18} fill={C.ink} {...hit(`planned buy ${t.b.toFixed(2)}`)} />
        {t.m != null ? <line x1={sx(t.m)} x2={sx(t.m)} y1={y - 9} y2={y + 9} stroke={C.ink} strokeDasharray="2 2" {...hit(`highest price you'd pay ${t.m.toFixed(2)}`)} /> : null}
        {last != null ? <circle cx={sx(last)} cy={y} r={2.5} fill={C.ink} {...hit(`last close ${last.toFixed(2)}`)} /> : null}
        <circle cx={sx(t.f)} cy={y} r={5} fill={C.page} stroke={C.ink} strokeWidth={1.8} {...hit(`your buy ${t.f.toFixed(2)} (${t.Q} shares)`)} />
        {t.x != null ? <path d={star(sx(t.x))} fill={C.ink} {...hit(`your sell ${t.x.toFixed(2)} (${t.sold} shares)`)} /> : null}
      </svg>
    </div>
  );
}
/** the legend for the ladders, drawn once over the cards */
export function LadderKey() {
  const items: [string, (x: number) => ReactNode][] = [
    ["exit", (x) => <rect x={x} y={3} width={3} height={12} fill={C.amber} />], ["plan buy", (x) => <rect x={x} y={3} width={2} height={12} fill={C.ink} />],
    ["highest", (x) => <line x1={x} x2={x} y1={3} y2={15} stroke={C.ink} strokeDasharray="2 2" />], ["you bought", (x) => <circle cx={x + 4} cy={9} r={4} fill={C.page} stroke={C.ink} strokeWidth={1.6} />],
    ["you sold", (x) => <text x={x} y={14} className="pc-strong">✱</text>], ["last close", (x) => <circle cx={x + 2} cy={9} r={2.5} fill={C.ink} />]];
  let x = 0; const at = items.map(([l]) => { const x0 = x; x += 22 + l.length * 6.4 + 10; return x0; }), Wk = Math.ceil(x);
  return (<svg className="tj-key" width={Wk} height={18} viewBox={`0 0 ${Wk} 18`} role="img" aria-label="Ladder key: amber bar = exit price, ink bar = planned buy, dashed = highest price you'd pay, ring = you bought, star = you sold, dot = last close">
    {items.map(([l, m], i) => <g key={l}>{m(at[i]!)}<text x={at[i]! + 12} y={13} className="pc-muted">{l}</text></g>)}
  </svg>);
}
export { x1 };
