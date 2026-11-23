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

/* ---------- the money map (redraw of 19 Nov 2026 from design/ux_overhaul/comps/v4/comp_money_map.png; the Step 2 hero) ----------
   One box per group: size = money traded that day, colour = the group's average move on one fixed scale (2% either way is the full colour, so
   two days can be compared). A big box says its name in full, its move, how many of its stocks rose, and its best and worst stock; a middling
   box its name and move; a small one is colour only (hover names it). The best and the worst of the bigger groups carry a pointer. */
export interface MapStock { sym: string; move: number }
export interface MapGroup { name: string; size: number; move: number; members: number; up?: number; best?: MapStock | null; worst?: MapStock | null }
export const MAP_FULL = 2;   // a move of 2% or more, either way, takes the full colour
/** a name broken into at most `lines` lines of about `chars` characters, at spaces; the last line is cut with an ellipsis if it still does not fit */
export function wrapName(name: string, chars: number, lines: number): string[] {
  const out: string[] = []; let cur = "";
  for (const w of name.split(" ")) { const t = cur ? `${cur} ${w}` : w; if (t.length <= chars || !cur) cur = t; else { out.push(cur); cur = w; } }
  if (cur) out.push(cur);
  const cut = (t: string) => (t.length > chars ? `${t.slice(0, Math.max(1, chars - 1))}…` : t);
  return out.length <= lines ? out.map(cut) : [...out.slice(0, lines - 1).map(cut), cut(`${out[lines - 1]}…`.replace(/……$/, "…"))];
}
export function MarketMap({ groups, sizeBy, level, before, asOf, prices }: { groups: MapGroup[]; sizeBy: string; level: string; before?: ReactNode; asOf?: string; prices?: string }) {
  const when = whenOf(asOf, prices);
  const hit = useHit(); const [ref, W] = useWidth();
  if (!groups.length) return <NotBuilt pic="market-map" file="group_history.json" before={before} />;
  const w = Math.max(300, W), H = w < 500 ? 460 : Math.round(clamp(w * 0.46, 420, 600)); const lay = squarify(groups, { x: 0, y: 0, w, h: H });
  /* best and worst among groups of 5+ stocks, so a two-stock group does not name the day */
  const big5 = groups.filter((g) => g.members >= 5), pool = big5.length ? big5 : groups;
  const best = [...pool].sort((a, b) => b.move - a.move)[0]!, worst = [...pool].sort((a, b) => a.move - b.move)[0]!;
  const up = groups.filter((g) => g.move > 0).length;
  const title = `Among the bigger groups ${best.name} ${best.move > 0 ? "rose most" : "held up best"} ${when} (${pct(best.move, 1)}) and ${worst.name} ${worst.move < 0 ? "fell most" : "rose least"} (${pct(worst.move, 1)})`;
  /* colour in eight steps a side (0, 10 .. 50, 75, 100% of the full colour): the steps skip the two bands where neither dark nor light text
     reaches 4.5:1 on the fill (measured 19 Nov 2026: 85-95% in the light theme, 55-65% in the dark), so every label stays readable */
  const step = (m: number) => { const a = Math.abs(clamp(m / MAP_FULL, -1, 1)) * 100; return a <= 50 ? Math.round(a / 10) * 10 : a < 62.5 ? 50 : a < 87.5 ? 75 : 100; };
  const tone = (m: number) => (Math.sign(m) * step(m)) / 100;
  const placed: Box[] = [];   // callouts already set, so the second keeps clear of the first
  return (
    <Figure pic="market-map" title={title} how="Bigger box = more money traded that day. Teal rose; amber fell; grey flat." alt={`${groups.length} ${level} groups sized by ${sizeBy}: ${up} rose ${when} and ${groups.length - up} fell or were flat. Best of the bigger groups ${best.name} ${pct(best.move, 2)}, worst ${worst.name} ${pct(worst.move, 2)}.`}
      table={{ cols: ["Group", `${sizeBy} (Rs crore)`, `Move ${when}`, "Stocks that rose", "Best stock", "Worst stock"], rows: [...groups].sort((a, b) => b.size - a.size).map((g) => [g.name, Math.round(g.size), pct(g.move, 2), g.up == null ? "–" : `${g.up} of ${g.members}`, g.best ? `${g.best.sym} ${pct(g.best.move, 1)}` : "–", g.worst ? `${g.worst.sym} ${pct(g.worst.move, 1)}` : "–"]) }}
      before={before} note={fileNote("group_history.json", asOf, prices)} values={{ groups: groups.length, up, best: best.name, worst: worst.name, asof: asOf ?? "", full: MAP_FULL }}>
      <div ref={ref}><svg width={w} height={H} viewBox={`0 0 ${w} ${H}`}>
        {lay.map((g, i) => { const t = tone(g.move), lv = step(g.move), cls = `mm-t${lv}`, tier = g.w >= 150 && g.h >= 150 ? "L" : g.w >= 86 && g.h >= 52 ? "M" : g.w >= 58 && g.h >= 34 ? "S" : "";
          /* a name is printed whole or not at all below the big tier: as many lines as the box is tall, never a chopped word */
          const whole = (chars: number, lines: number) => { for (let k = 1; k <= lines; k++) { const t2 = wrapName(g.name, chars, k); if (!t2.some((x) => x.endsWith("…"))) return t2; } return []; };
          const nm = tier === "L" ? wrapName(g.name, Math.floor((g.w - 16) / 8), 2) : tier === "M" ? whole(Math.floor((g.w - 12) / 6.7), Math.max(1, Math.floor((g.h - 30) / 17))) : tier === "S" ? whole(Math.floor((g.w - 10) / 6.7), g.h >= 48 ? 1 : 0) : [];
          /* stacked lines keep clear of one another: 12 px lines 17 apart, 14 px names 20, the move a full line below the name */
          const lh = tier === "L" ? 20 : 17, y0 = g.y + (tier === "L" ? 21 : 16), yMove = nm.length ? y0 + (nm.length - 1) * lh + (tier === "L" ? 25 : 19) : y0 + 3, yRose = yMove + 19, yPtr = yRose + 18, ptr = g.name === best.name ? (best.move > 0 ? "rose most" : "held up best") : g.name === worst.name ? (worst.move < 0 ? "fell most" : "rose least") : null;
          return <g key={g.name} className="pc-in" style={{ ["--i" as string]: i * 15 }} data-name={g.name} data-move={g.move} data-tier={tier} data-up={g.up ?? ""} data-step={lv}
            {...hit(`${g.name}: ${pct(g.move, 2)} ${when}${g.up == null ? "" : `; ${g.up} of ${g.members} stocks rose`}; ${Math.round(g.size).toLocaleString("en-IN")} crore traded${g.best ? `; best ${g.best.sym} ${pct(g.best.move, 1)}` : ""}${g.worst ? `, worst ${g.worst.sym} ${pct(g.worst.move, 1)}` : ""}`)}>
            <rect className="mm-box" x={g.x + 1} y={g.y + 1} width={Math.max(0, g.w - 2)} height={Math.max(0, g.h - 2)} fill={diverge(t)} />
            {nm.map((line, k) => <text key={k} className={`${cls} mm-name`} x={g.x + (tier === "L" ? 9 : 6)} y={y0 + k * lh} style={{ fontSize: tier === "L" ? 14 : 12 }}>{line}</text>)}
            {tier && (nm.length || ptr) ? <text className={`${cls} mm-move`} data-mm="move" x={g.x + (tier === "L" ? 9 : 6)} y={yMove} style={{ fontSize: tier === "L" ? 19 : 14 }}>{pct(g.move, 1)}</text> : null}
            {tier === "L" && g.up != null ? <text className={cls} data-mm="rose" x={g.x + 9} y={yRose}>{`${g.up} of ${g.members} stocks rose`}</text> : null}
            {tier === "L" && ptr ? <text className={`${cls} mm-name`} data-pc="pointer" data-mm="pointer" x={g.x + 9} y={yPtr}>{ptr}</text> : null}
            {tier === "L" && g.best && g.worst && g.best.sym !== g.worst.sym ? <><text className={cls} data-mm="best" x={g.x + 9} y={g.y + g.h - 27}>{`▲ ${g.best.sym} ${pct(g.best.move, 1)}`}</text><text className={cls} data-mm="worst" x={g.x + 9} y={g.y + g.h - 9}>{`▼ ${g.worst.sym} ${pct(g.worst.move, 1)}`}</text></> : null}
            {tier !== "L" && ptr && tier ? <text className={`${cls} mm-name`} data-pc="pointer" data-mm="pointer" x={g.x + 6} y={g.y + g.h - 7}>{g.w >= 86 && g.y + g.h - 7 >= yMove + 19 ? ptr : ""}</text> : null}
          </g>; })}
        {/* the day's best or worst group can sit in a box too small for words: it is then outlined and its pointer is set beside it, over boxes that carry no text */}
        {[best, worst].map((bw, k) => { const g = lay.find((q) => q.name === bw.name); if (!g) return null;
          const tierOf = (q: typeof g) => (q.w >= 150 && q.h >= 150 ? "L" : q.w >= 86 && q.h >= 52 ? "M" : q.w >= 58 && q.h >= 34 ? "S" : ""), tg = tierOf(g);
          /* does the box print the pointer itself? the same rule as the box's own drawing: big tier always; a smaller box only when the word fits under its move */
          const whole2 = (chars: number, lines: number) => { for (let q = 1; q <= lines; q++) { const t2 = wrapName(g.name, chars, q); if (!t2.some((x) => x.endsWith("…"))) return t2; } return [] as string[]; };
          const nm2 = tg === "M" ? whole2(Math.floor((g.w - 12) / 6.7), Math.max(1, Math.floor((g.h - 30) / 17))) : tg === "S" ? whole2(Math.floor((g.w - 10) / 6.7), g.h >= 48 ? 1 : 0) : [], yMove2 = nm2.length ? g.y + 16 + (nm2.length - 1) * 17 + 19 : g.y + 19;
          if (tg === "L" || (tg && g.w >= 86 && g.y + g.h - 7 >= yMove2 + 19)) return null;
          const word = k === 0 ? (best.move > 0 ? "rose most" : "held up best") : worst.move < 0 ? "fell most" : "rose least", pw = word.length * 7 + 14, ph = 20;
          /* a box "carries text" when it prints something: the big tier always; a smaller one when its name fits whole, or when it is the other
             named group (its move is printed). A box that is coloured only is free to sit under the pointer (23 Nov: the old rule counted every
             M or S box as text, found no free place and fell back onto a neighbour's words) */
          const names = (q: typeof g) => { const t = tierOf(q), ww = (chars: number, lines: number) => { for (let r = 1; r <= lines; r++) { const t2 = wrapName(q.name, chars, r); if (!t2.some((x) => x.endsWith("…"))) return t2; } return [] as string[]; };
            return t === "M" ? ww(Math.floor((q.w - 12) / 6.7), Math.max(1, Math.floor((q.h - 30) / 17))) : t === "S" ? ww(Math.floor((q.w - 10) / 6.7), q.h >= 48 ? 1 : 0) : []; };
          const texty = [...lay.filter((q) => q.name !== g.name && tierOf(q) && (tierOf(q) === "L" || names(q).length || q.name === best.name || q.name === worst.name)), ...placed], cands: [number, number][] = [[g.x - pw - 4, g.y + g.h / 2 - ph / 2], [g.x + g.w + 4, g.y + g.h / 2 - ph / 2], [g.x + g.w / 2 - pw / 2, g.y - ph - 4], [g.x + g.w / 2 - pw / 2, g.y + g.h + 4]];
          /* each place is pulled inside the picture (the box may sit in a corner); one that would cover the box itself is not used */
          const inside = cands.map(([px, py]): [number, number] => [clamp(px, 2, w - pw - 2), clamp(py, 2, H - ph - 2)]).filter(([px, py]) => !(px < g.x + g.w - 2 && px + pw > g.x + 2 && py < g.y + g.h - 2 && py + ph > g.y + 2));
          const clear = ([px, py]: [number, number]) => !texty.some((q) => px < q.x + q.w && px + pw > q.x && py < q.y + q.h && py + ph > q.y);
          const at = inside.find(clear) ?? inside[0]; if (!at) return null; placed.push({ x: at[0], y: at[1], w: pw, h: ph });
          return <g key={bw.name} data-mm="callout" data-for={bw.name} pointerEvents="none"><rect x={g.x + 1} y={g.y + 1} width={Math.max(0, g.w - 2)} height={Math.max(0, g.h - 2)} fill="none" stroke={C.ink} strokeWidth={2} />
            <rect x={at[0]} y={at[1]} width={pw} height={ph} rx={4} fill={C.page} stroke={C.ink} strokeWidth={1} /><text x={at[0] + pw / 2} y={at[1] + 14} textAnchor="middle" className="pc-strong pc-ptr" data-pc="pointer" style={{ fontSize: 12 }}>{word}</text></g>; })}
      </svg></div>
      <div className="mm-key" aria-hidden="true"><span>Box size = money traded {when}; colour = the group’s average move</span>
        <span className="mm-scale"><em>fell {MAP_FULL}% or more</em>{[-1, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 1].map((t) => <b key={t} style={{ background: diverge(t) }} />)}<em>rose {MAP_FULL}% or more</em></span></div>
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
  const w = Math.max(300, W), lab = w < 500 ? 0 : 170, rowH = w < 500 ? 54 : 34, H = rows.length * rowH + 30, x = lin(-mx, mx, lab + 10, w - 10);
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
            {/* on a phone the group's name sits on the line above the dots, so the far stock is named under its dot; either way the name is kept
               inside the picture (23 Nov: at 360-390 px it sat on the group name and ran off the left edge) */}
            {far && Math.abs(far.move) > mx * 0.6 && !(hi && lab && x(far.move) + tw(far.sym, 11) / 2 > w - 10 - tw(ptr) - 6) ? <text x={clamp(x(far.move), tw(far.sym, 11) / 2 + 2, w - tw(far.sym, 11) / 2 - 2)} y={lab ? cy - 8 : cy + 17} textAnchor="middle" style={{ fontSize: 11 }}>{far.sym}</text> : null}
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
        {place(far.map((d) => ({ d, x: x(lx(d.volx)) + (x(lx(d.volx)) > w - 70 ? -6 : 6), end: x(lx(d.volx)) > w - 70, y: y(clamp(d.move, -my, my)) - 6, w: tw(d.sym, 11) * 1.25 + 2 })), 13)   /* capitals run wider than the kit's estimate */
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
