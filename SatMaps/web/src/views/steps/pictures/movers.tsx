/* Step 2 pictures (design v3 rev 2, section 4, step 2): market map, rank race, dot rows, busy map, rotation quarters. */
import type { ReactNode } from "react";
import { C, Figure, NotBuilt, MINUS, clamp, day, diverge, fileNote, lin, pct, place, tw, useHit, useWidth, whenOf } from "./kit";

/* ---------- squarified treemap layout ---------- */
interface Box { x: number; y: number; w: number; h: number }
export function squarify<T extends { size: number }>(items: T[], box: Box): (T & Box)[] {
  const out: (T & Box)[] = []; const tot = items.reduce((s, i) => s + i.size, 0); if (!tot) return out;
  const scale = (box.w * box.h) / tot; let rest = [...items].sort((a, b) => b.size - a.size); let b = { ...box };
  const worst = (row: T[], side: number) => { const s = row.reduce((a, r) => a + r.size * scale, 0); const mx = Math.max(...row.map((r) => r.size * scale)), mn = Math.min(...row.map((r) => r.size * scale)); return Math.max((side * side * mx) / (s * s), (s * s) / (side * side * mn)); };
  while (rest.length) {
    const side = Math.min(b.w, b.h); const row: T[] = [rest[0]!]; let i = 1;
    while (i < rest.length && worst([...row, rest[i]!], side) <= worst(row, side)) { row.push(rest[i]!); i++; }
    rest = rest.slice(i); const s = row.reduce((a, r) => a + r.size * scale, 0);
    if (b.w >= b.h) { const cw = s / b.h; let yy = b.y; for (const r of row) { const h = (r.size * scale) / cw; out.push({ ...r, x: b.x, y: yy, w: cw, h }); yy += h; } b = { x: b.x + cw, y: b.y, w: b.w - cw, h: b.h }; }
    else { const ch = s / b.w; let xx = b.x; for (const r of row) { const w = (r.size * scale) / ch; out.push({ ...r, x: xx, y: b.y, w, h: ch }); xx += w; } b = { x: b.x, y: b.y + ch, w: b.w, h: b.h - ch }; }
  }
  return out;
}

/* ---------- market map: one box per group, size = money traded (or members), colour = today's move ---------- */
export interface MapGroup { name: string; size: number; move: number; members: number }
export function MarketMap({ groups, sizeBy, level, before, asOf, prices }: { groups: MapGroup[]; sizeBy: string; level: string; before?: ReactNode; asOf?: string; prices?: string }) {
  const when = whenOf(asOf, prices);
  const hit = useHit(); const [ref, W] = useWidth();
  if (!groups.length) return <NotBuilt pic="market-map" file="group_history.json" before={before} />;
  const w = Math.max(300, W), H = w < 500 ? 360 : 380; const lay = squarify(groups, { x: 0, y: 0, w, h: H });
  const mx = Math.max(0.5, ...groups.map((g) => Math.abs(g.move)));
  /* best and worst among groups of 5+ stocks, so a two-stock group does not name the day */
  const big5 = groups.filter((g) => g.members >= 5), pool = big5.length ? big5 : groups;
  const best = [...pool].sort((a, b) => b.move - a.move)[0]!, worst = [...pool].sort((a, b) => a.move - b.move)[0]!;
  const up = groups.filter((g) => g.move > 0).length;
  const title = up * 2 >= groups.length ? `Money went into most groups ${when}; ${best.name} rose most of the bigger groups (${pct(best.move, 2)})` : `${groups.length - up} of ${groups.length} groups fell ${when}; of the bigger groups ${best.name} held up best (${pct(best.move, 2)})`;
  return (
    <Figure pic="market-map" title={title} how="Bigger box = more money traded that day. Teal rose; amber fell; grey flat." alt={`${groups.length} ${level} groups sized by ${sizeBy}: ${up} rose today and ${groups.length - up} fell or were flat. Best ${best.name} ${pct(best.move, 2)}, worst ${worst.name} ${pct(worst.move, 2)}.`}
      table={{ cols: ["Group", `${sizeBy} (Rs crore)`, `Move ${when}`], rows: [...groups].sort((a, b) => b.size - a.size).map((g) => [g.name, Math.round(g.size), pct(g.move, 2)]) }} before={before} note={fileNote("group_history.json", asOf, prices)} values={{ groups: groups.length, up, best: best.name, asof: asOf ?? "" }}>
      <div ref={ref}><svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
        {lay.map((g, i) => { const big = g.w > 70 && g.h > 38, hi = g.name === best.name; return <g key={g.name} className="pc-in" style={{ ["--i" as string]: i * 15 }} data-name={g.name} data-move={g.move} {...hit(`${g.name}: ${pct(g.move, 2)} today; ${g.size} ${sizeBy}`)}>
          <rect x={g.x + 1} y={g.y + 1} width={Math.max(0, g.w - 2)} height={Math.max(0, g.h - 2)} fill={diverge(g.move / mx)} stroke={hi ? C.ink : "none"} strokeWidth={hi ? 2 : 0} />
          {big ? <><text x={g.x + 6} y={g.y + 16} className="pc-strong" style={{ fontSize: 12 }}>{fit(g.name, g.w - 10)}</text><text x={g.x + 6} y={g.y + 33} style={{ fill: C.ink }}>{pct(g.move, 1)}</text></> : null}</g>; })}
        {(() => { const b = lay.find((g) => g.name === best.name)!; return <text x={clamp(b.x + b.w / 2, 60, w - 60)} y={b.y + b.h - 6} textAnchor="middle" className="pc-strong pc-ptr" data-pc="pointer" style={{ fill: C.ink }}>{b.h > 44 && b.w > 70 ? "held up best" : ""}</text>; })()}
      </svg></div>
    </Figure>
  );
}
const fit = (s: string, px: number) => { const n = Math.max(3, Math.floor(px / 7)); return s.length > n ? `${s.slice(0, n - 1)}…` : s; };

/* ---------- rank race: group rank over time, the three biggest climbers in colour and named at the right edge ---------- */
export interface RaceGroup { name: string; ranks: number[]; climb?: number }
export function RankRace({ groups, stamps, of, before, note, asOf, prices }: { groups: RaceGroup[]; stamps: string[]; of: number; before?: ReactNode; note?: string; asOf?: string; prices?: string }) {
  note = [note, fileNote("group_history.json", asOf, prices)].filter(Boolean).join(" ") || undefined;
  const hit = useHit(); const [ref, W] = useWidth();
  if (!groups.length || !stamps.length) return <NotBuilt pic="rank-race" file="group_history.json" before={before} />;
  const w = Math.max(300, W), labW = w < 560 ? 120 : 240, H = 300, x = lin(0, stamps.length - 1, 30, w - labW - 12), y = lin(1, of, 14, H - 26);
  const climb = [...groups].map((g) => ({ g, c: g.climb ?? g.ranks[0]! - g.ranks[g.ranks.length - 1]! })).sort((a, b) => b.c - a.c).slice(0, 3).map((x) => x.g.name);
  const top = groups.find((g) => g.name === climb[0])!;
  const cl = climb.map((n) => groups.find((g) => g.name === n)!);
  const title = `${climb[0]} climbed most, ${ordinal(top.ranks[0]!)} to ${ordinal(top.ranks[top.ranks.length - 1]!)} of ${of}; then ${cl.slice(1).map((g) => `${g.name} (${ordinal(g.ranks[0]!)} to ${ordinal(g.ranks[g.ranks.length - 1]!)})`).join(" and ")}`;
  const path = (g: RaceGroup) => g.ranks.map((r, i) => `${i ? "L" : "M"}${x(i)},${y(r)}`).join("");
  return (
    <Figure pic="rank-race" title={title} how="Each line is a group's rank; higher is stronger. Coloured: the three biggest climbers." alt={`Weekly rank of ${groups.length} groups by their 20-day move, ${stamps.length} weeks from ${/^\d{4}-/.test(stamps[0] ?? "") ? day(stamps[0]!) : stamps[0]} to ${/^\d{4}-/.test(stamps[stamps.length - 1] ?? "") ? day(stamps[stamps.length - 1]!) : stamps[stamps.length - 1]}. Biggest climbers: ${climb.map((n) => { const g = groups.find((x) => x.name === n)!; return `${n} ${g.ranks.join(" to ")}`; }).join("; ")}.`}
      table={{ cols: ["Group", ...stamps], rows: groups.map((g) => [g.name, ...g.ranks]) }} before={before} note={note} values={{ groups: groups.length, points: stamps.length, top: climb[0]! }}>
      <div ref={ref}><svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
        {stamps.map((s, i) => (i === 0 || i === stamps.length - 1 || (w > 560 && i % 3 === 0)) ? <text key={s} x={x(i)} y={H - 6} textAnchor="middle" className="pc-muted">{/^\d{4}-/.test(s) ? day(s) : s}</text> : null)}
        <text x={4} y={y(1) + 4} className="pc-muted">1st</text><text x={4} y={y(of) + 4} className="pc-muted">{of}th</text>
        {groups.filter((g) => !climb.includes(g.name)).map((g) => <g key={g.name}><path d={path(g)} fill="none" stroke={C.greySoft} strokeWidth={1.25} className="pc-in" pointerEvents="none" />
          <circle cx={x(g.ranks.length - 1)} cy={y(g.ranks[g.ranks.length - 1]!)} r={6} fill="transparent" {...hit(`${g.name}: ${g.ranks.map(ordinal).join(" → ")}`)} /></g>)}
        {groups.filter((g) => climb.includes(g.name)).map((g) => [g, climb.indexOf(g.name)] as const).map(([g, i]) => <g key={g.name} className="pc-in" style={{ ["--i" as string]: 300 + i * 200 }} data-climb={i}>
          <path d={path(g)} fill="none" stroke={i === 0 ? C.teal : C.ink} strokeWidth={i === 0 ? 3 : 1.75} strokeDasharray={i === 2 ? "5 3" : undefined} pointerEvents="none" />
          {i === 0 ? <circle cx={x(g.ranks.length - 1)} cy={y(g.ranks[g.ranks.length - 1]!)} r={5} fill={C.teal} />
            : i === 1 ? <rect x={x(g.ranks.length - 1) - 4} y={y(g.ranks[g.ranks.length - 1]!) - 4} width={8} height={8} fill={C.ink} />
            : <path d={`M${x(g.ranks.length - 1)},${y(g.ranks[g.ranks.length - 1]!) - 5.5} l5.5,5.5 l-5.5,5.5 l-5.5,-5.5 Z`} fill={C.ink} />}
          {g.ranks.map((r, k) => <circle key={k} cx={x(k)} cy={y(r)} r={8} fill="transparent" {...hit(`${g.name}, ${/^\d{4}-/.test(stamps[k] ?? "") ? day(stamps[k]!) : stamps[k]}: ${ordinal(r)} of ${of}`)} />)}
          </g>)}
        {/* end labels: full names, wrapped to two lines when long, pushed apart so none touch */}
        {(() => { const L = groups.filter((g) => climb.includes(g.name)).map((g) => { const words = `${g.name} ${ordinal(g.ranks[g.ranks.length - 1]!)}`.split(" "), maxC = Math.floor(labW / 7); const lines: string[] = [""]; for (const wd of words) { const cur = lines[lines.length - 1]!; if (cur && (cur + " " + wd).length > maxC) lines.push(wd); else lines[lines.length - 1] = cur ? `${cur} ${wd}` : wd; } return { g, lines, y: y(g.ranks[g.ranks.length - 1]!) + 4 }; }).sort((a, b) => a.y - b.y);
          let prev = -Infinity; return L.map((l) => { const ly = Math.max(l.y, prev); prev = ly + l.lines.length * 14 + 2; const i = climb.indexOf(l.g.name);
            return <text key={l.g.name} x={x(l.g.ranks.length - 1) + 10} y={ly} className={i === 0 ? "pc-strong pc-ptr" : "pc-strong"} data-pc={i === 0 ? "pointer" : undefined}>{l.lines.map((t, k) => <tspan key={k} x={x(l.g.ranks.length - 1) + 10} dy={k ? 14 : 0}>{t}</tspan>)}</text>; }); })()}
      </svg></div>
    </Figure>
  );
}
const ordinal = (n: number) => { const s = ["th", "st", "nd", "rd"], v = n % 100; return `${n}${s[(v - 20) % 10] ?? s[v] ?? s[0]}`; };

/* ---------- dot rows: one row per leading group, one dot per member at its move today ---------- */
export interface DotRow { group: string; members: { sym: string; move: number }[] }
export function DotRows({ rows, before, asOf, prices }: { rows: DotRow[]; before?: ReactNode; asOf?: string; prices?: string }) {
  const when = whenOf(asOf, prices);
  const hit = useHit(); const [ref, W] = useWidth();
  if (!rows.length) return <NotBuilt pic="dot-rows" file="group_history.json" before={before} />;
  const all = rows.flatMap((r) => r.members.map((m) => m.move)); const mx = Math.max(2, ...all.map(Math.abs));
  const w = Math.max(300, W), lab = w < 500 ? 0 : 170, rowH = w < 500 ? 46 : 34, H = rows.length * rowH + 30, x = lin(-mx, mx, lab + 10, w - 10);
  const stat = rows.map((r) => { const up = r.members.filter((m) => m.move > 0).length; return { r, up, share: r.members.length ? up / r.members.length : 0 }; });
  const together = [...stat].filter((x) => x.r.members.length >= 4).sort((a, b) => b.share - a.share)[0] ?? [...stat].sort((a, b) => b.share - a.share)[0]!;
  /* "moved together" only when 60 of 100 members or more went the same way; else the title says no group did */
  const sameWay = Math.max(together.up, together.r.members.length - together.up) / Math.max(1, together.r.members.length), moved = sameWay >= 0.6;
  const title = moved ? `${together.r.group} moved together: ${together.up} of ${together.r.members.length} members rose ${when}` : `No leading group moved together ${when}; the most, ${together.r.group}, had ${together.up} of ${together.r.members.length} up`;
  const ptr = moved ? "moved together" : "most members up";
  return (
    <Figure pic="dot-rows" title={title} how="One dot per stock at its move that day. Tight cluster: the group moved together." alt={rows.map((r) => `${r.group}: ${r.members.length} stocks, ${r.members.filter((m) => m.move > 0).length} up, moves ${pct(Math.min(...r.members.map((m) => m.move)))} to ${pct(Math.max(...r.members.map((m) => m.move)))}`).join(". ")}
      table={{ cols: ["Group", "Stock", `Move ${when}`], rows: rows.flatMap((r) => r.members.map((m) => [r.group, m.sym, pct(m.move, 2)])) }} before={before} note={fileNote("group_history.json", asOf, prices)} values={{ rows: rows.length, dots: all.length, together: together.r.group, asof: asOf ?? "" }}>
      <div ref={ref}><svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
        {lab ? <line x1={x(0)} x2={x(0)} y1={4} y2={H - 22} stroke={C.ink3} /> : null}<text x={x(0)} y={H - 6} textAnchor="middle" className="pc-muted">0%</text>
        <text x={x(-mx)} y={H - 6} className="pc-muted">{MINUS}{mx.toFixed(0)}%</text><text x={x(mx)} y={H - 6} textAnchor="end" className="pc-muted">+{mx.toFixed(0)}%</text>
        {rows.map((r, i) => { const cy = i * rowH + (lab ? rowH / 2 + 4 : rowH - 12); const hi = r.group === together.r.group; const far = [...r.members].sort((a, b) => Math.abs(b.move) - Math.abs(a.move))[0];
          return <g key={r.group} className="pc-in" style={{ ["--i" as string]: i * 150 }} data-group={r.group}>
            <text x={lab ? 0 : 10} y={lab ? cy + 4 : cy - 14} className={hi ? "pc-strong" : ""}>{fit(r.group, lab ? 165 : w - 20)}</text>
            <line x1={lab + 10} x2={w - 10} y1={cy} y2={cy} stroke={C.line} />
            {r.members.map((m) => <circle key={m.sym} cx={x(m.move)} cy={cy} r={5} fill={hi ? C.teal : C.grey} fillOpacity={0.7} stroke={C.page} strokeWidth={1} {...hit(`${m.sym} (${r.group}): ${pct(m.move, 2)} today`)} />)}
            {/* the far stock is named unless its name would sit under this row's pointer (the table and hover still name it) */}
            {far && Math.abs(far.move) > mx * 0.6 && !(hi && x(far.move) + tw(far.sym, 11) / 2 > w - 10 - tw(ptr) - 6) ? <text x={x(far.move)} y={cy - 8} textAnchor="middle" style={{ fontSize: 11 }}>{far.sym}</text> : null}
            {hi ? <text x={w - 10} y={lab ? cy - 9 : cy - 14} textAnchor="end" className="pc-strong pc-ptr" data-pc="pointer">{ptr}</text> : null}
            {lab ? null : <line x1={x(0)} x2={x(0)} y1={cy - 8} y2={cy + 8} stroke={C.ink3} />}</g>; })}
      </svg></div>
    </Figure>
  );
}

/* ---------- busy map: across = times its usual trading volume (log), up = move today; corners named ---------- */
export interface BusyDot { sym: string; volx: number; move: number }
export function BusyMap({ dots, named, before }: { dots: BusyDot[]; named: number; before?: ReactNode }) {
  const hit = useHit(); const [ref, W] = useWidth();
  if (!dots.length) return <NotBuilt pic="busy-map" file="cloud_movers.json" before={before} />;
  const w = Math.max(300, W), H = 320, lx = (v: number) => Math.log10(Math.max(0.1, v));
  const xmax = Math.max(1, ...dots.map((d) => lx(d.volx))), my = Math.max(5, ...dots.map((d) => Math.abs(d.move)));
  const x = lin(lx(0.2), xmax, 40, w - 14), y = lin(my, -my, 16, H - 28);
  const far = [...dots].sort((a, b) => (lx(b.volx) + Math.abs(b.move) / my) - (lx(a.volx) + Math.abs(a.move) / my)).slice(0, named);
  const bought = dots.filter((d) => d.volx >= 2 && d.move > 0).length, sold = dots.filter((d) => d.volx >= 2 && d.move < 0).length;
  const title = bought >= sold ? `${bought} stocks traded at least twice their usual amount and rose; ${sold} did so and fell` : `${sold} stocks traded at least twice their usual amount and fell; ${bought} did so and rose`;
  return (
    <Figure pic="busy-map" title={title} how="Right = busier than usual. Up = rose today. Top right: bought hard." alt={`${dots.length} stocks by volume against their usual and move today: ${bought} at twice usual or more and up, ${sold} at twice usual or more and down. Furthest out: ${far.map((d) => `${d.sym} ${d.volx.toFixed(1)} times usual, ${pct(d.move)}`).join("; ")}.`}
      table={{ cols: ["Stock", "Times its usual volume", "Move today"], rows: [...dots].sort((a, b) => b.volx - a.volx).map((d) => [d.sym, d.volx.toFixed(2), pct(d.move, 2)]) }} before={before} values={{ dots: dots.length, bought, sold, named }}>
      <div ref={ref}><svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
        <rect x={x(lx(2))} y={y(my)} width={Math.max(0, x(xmax) - x(lx(2)))} height={y(0) - y(my)} fill={C.tealSoft} opacity={0.6} />
        <rect x={x(lx(2))} y={y(0)} width={Math.max(0, x(xmax) - x(lx(2)))} height={y(-my) - y(0)} fill={C.amberSoft} opacity={0.6} />
        <line x1={40} x2={w - 14} y1={y(0)} y2={y(0)} stroke={C.ink3} /><line x1={x(lx(1))} x2={x(lx(1))} y1={16} y2={H - 28} stroke={C.ink3} strokeDasharray="2 3" />
        <text x={x(xmax) - 4} y={y(my) + 14} textAnchor="end" className="pc-strong pc-ptr" data-pc="pointer">bought hard</text>
        <text x={x(xmax) - 4} y={y(-my) - 6} textAnchor="end" className="pc-strong">sold hard</text>
        <text x={x(lx(0.5))} y={y(0) - 6} textAnchor="middle" className="pc-muted">quiet</text>
        <text x={x(lx(1))} y={H - 10} textAnchor="middle" className="pc-muted">usual</text><text x={x(lx(2))} y={H - 10} textAnchor="middle" className="pc-muted">2×</text>
        {xmax > lx(10) ? <text x={x(lx(10))} y={H - 10} textAnchor="middle" className="pc-muted">10×</text> : null}
        <text x={4} y={y(my) + 4} className="pc-muted">+{my.toFixed(0)}%</text><text x={4} y={y(-my) + 4} className="pc-muted">{MINUS}{my.toFixed(0)}%</text>
        {dots.map((d, i) => { const f = far.includes(d); return <circle key={d.sym} className="pc-in" style={{ ["--i" as string]: Math.round(i / 3) }} cx={x(lx(d.volx))} cy={y(clamp(d.move, -my, my))} r={f ? 4 : 2.5} fill={f ? C.ink : C.grey} fillOpacity={f ? 1 : 0.45} {...hit(`${d.sym}: ${d.volx.toFixed(1)}× its usual volume, ${pct(d.move, 2)} today`)} />; })}
        {/* a name that would sit on a corner word is not drawn (the table and hover still name it) */}
        {place(far.map((d) => ({ d, x: x(lx(d.volx)) + (x(lx(d.volx)) > w - 70 ? -6 : 6), end: x(lx(d.volx)) > w - 70, y: y(clamp(d.move, -my, my)) - 6, w: tw(d.sym, 11) })), 13)
          .filter((l) => { const x0 = l.end ? l.x - l.w : l.x, x1 = x0 + l.w, cx0 = x(xmax) - 4 - tw("bought hard", 13) - 6; return !(x1 > cx0 && (l.ly < y(my) + 14 + 13 || l.ly > y(-my) - 6 - 15)); })
          .map((l) => <text key={l.d.sym} x={l.x} y={l.ly} textAnchor={l.end ? "end" : "start"} style={{ fontSize: 11 }}>{l.d.sym}</text>)}
      </svg></div>
    </Figure>
  );
}

/* ---------- rotation quarters: across = 60-day move vs the middle group, up = 20-day move vs the middle group ---------- */
export interface RotGroup { name: string; x: number; y: number; quadrant?: string; tail?: { x: number; y: number }[] }
export function RotationQuarters({ groups, named, before, note, asOf, prices }: { groups: RotGroup[]; named: number; before?: ReactNode; note?: string; asOf?: string; prices?: string }) {
  note = [note, fileNote("group_history.json", asOf, prices)].filter(Boolean).join(" ") || undefined;
  const hit = useHit(); const [ref, W] = useWidth();
  if (!groups.length) return <NotBuilt pic="rotation-quarters" file="group_history.json" before={before} />;
  const w = Math.max(300, W), H = 340, pts = groups.flatMap((g) => [g, ...(g.tail ?? [])]), mx = Math.max(2, ...pts.map((g) => Math.abs(g.x))), my = Math.max(2, ...pts.map((g) => Math.abs(g.y)));
  const x = lin(-mx, mx, 12, w - 12), y = lin(my, -my, 12, H - 12);
  const q = (g: RotGroup) => g.quadrant || (g.x > 0 ? (g.y > 0 ? "leading" : "fading") : g.y > 0 ? "improving" : "lagging");
  const top = [...groups].sort((a, b) => (b.x + b.y) - (a.x + a.y)).slice(0, named).map((g) => g.name);
  const imp = groups.filter((g) => q(g) === "improving");
  const title = `${groups.filter((g) => q(g) === "leading").length} groups lead on both counts; ${imp.length} are improving from behind${imp.length ? `, led by ${[...imp].sort((a, b) => b.y - a.y)[0]!.name}` : ""}`;
  return (
    <Figure pic="rotation-quarters" title={title} how="Right: beat the market over 3 months. Up: gaining over 4 weeks. Line: its path." alt={`${groups.length} groups in four quarters: leading ${groups.filter((g) => q(g) === "leading").length}, fading ${groups.filter((g) => q(g) === "fading").length}, lagging ${groups.filter((g) => q(g) === "lagging").length}, improving ${imp.length}. Named: ${top.join(", ")}.`}
      table={{ cols: ["Group", "Quarter", "60-day move minus the market (points)", "Change over 4 weeks (points)"], rows: groups.map((g) => [g.name, q(g), g.x.toFixed(2), g.y.toFixed(2)]) }} before={before} note={note} values={{ groups: groups.length, leading: groups.filter((g) => q(g) === "leading").length, improving: imp.length }}>
      <div ref={ref}><svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
        <rect x={x(0)} y={y(my)} width={x(mx) - x(0)} height={y(0) - y(my)} fill={C.tealSoft} opacity={0.55} />
        <line x1={x(-mx)} x2={x(mx)} y1={y(0)} y2={y(0)} stroke={C.ink3} /><line x1={x(0)} x2={x(0)} y1={y(my)} y2={y(-my)} stroke={C.ink3} />
        <text x={x(mx) - 4} y={y(my) + 14} textAnchor="end" className="pc-strong pc-ptr" data-pc="pointer">leading</text><text x={x(mx) - 4} y={y(-my) - 6} textAnchor="end" className="pc-muted">fading</text>
        <text x={x(-mx) + 4} y={y(-my) - 6} className="pc-muted">lagging</text><text x={x(-mx) + 4} y={y(my) + 14} className="pc-muted">improving</text>
        {groups.map((g, i) => { const t = top.includes(g.name); return <g key={g.name} className="pc-in" style={{ ["--i" as string]: i * 6 }} {...hit(`${g.name}: ${q(g)}; ${g.x.toFixed(1)} points ahead of the market over 60 days, ${g.y >= 0 ? "+" : ""}${g.y.toFixed(1)} over 4 weeks`)}>
          {t && g.tail?.length ? <><path d={[...g.tail, g].map((p, k) => `${k ? "L" : "M"}${x(p.x).toFixed(1)},${y(p.y).toFixed(1)}`).join("")} fill="none" stroke={C.ink3} strokeWidth={1.5} strokeOpacity={0.7} pointerEvents="none" /><circle cx={x(g.tail[0]!.x)} cy={y(g.tail[0]!.y)} r={2} fill={C.ink3} pointerEvents="none" /></> : null}
          <circle cx={x(g.x)} cy={y(g.y)} r={10} fill="transparent" /><circle cx={x(g.x)} cy={y(g.y)} r={t ? 4.5 : 3} fill={t ? C.ink : C.grey} fillOpacity={t ? 1 : 0.55} />
          </g>; })}
        {place(groups.filter((g) => top.includes(g.name)).map((g) => ({ g, x: x(g.x) + (x(g.x) > w - 130 ? -7 : 7), end: x(g.x) > w - 130, y: y(g.y) + 4, w: tw(fit(g.name, 120), 11) })), 12).map((l) => <text key={l.g.name} x={l.x} y={l.ly} textAnchor={l.end ? "end" : "start"} style={{ fontSize: 11 }}>{fit(l.g.name, 120)}</text>)}
      </svg></div>
    </Figure>
  );
}
export { day };
