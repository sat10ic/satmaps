/* IPO hero v2 (brief UX_IPO_V2_VISUAL_2026-11-08). The face answers "which new listings are worth watching tonight, and why?":
   one small multiple per listing near a buy point, one stacked bar for the rest, one what-to-do table.
   The rules come from ipoPlain.tsx (nearBuy, ipoVerdict) and are not changed here. */
import { useEffect, useState, type KeyboardEvent } from "react";
import type { IpoItem } from "./IpoScreen";
import { ageWord } from "./ipoPlain";
import { ipoSpecialistWord, shapeWord } from "@/lib/plain";

type Ser = { d: string[]; c: number[] };
/* the five checks in words, same order as the payload's checks[] (index 0..4) */
export const CHECK_WORDS = ["above its IPO price", "above its listing-day high", "a named base has formed", "within 5% below its buy point, or breaking out", "trades at least ₹1 Cr a day"];
const W = 360, H = 100, L = 8, R = 352, T = 40, B = 80;
/** Two reserved label lanes: nudge into the second lane on collision; price paths stay below them. */
export function chartLabels(labels: { text: string; right?: boolean }[]): { text: string; x: number; y: number; right?: boolean }[] {
  const boxes: { x: number; y: number; w: number }[] = [];
  return labels.map(label => {
    const w = label.text.length * 6.5, x = label.right ? R - w : L;
    let y = 12;
    while (boxes.some(b => Math.abs(b.y-y) < 18 && x < b.x+b.w+8 && x+w+8 > b.x)) y += 18;
    boxes.push({x,y,w});
    return {...label, x: label.right ? R : L, y};
  });
}
export function mainWhy(x: IpoItem): string {
  if (x.shape === "Listing week") return "listing week";
  if ((x.dist ?? 0) < 0) return "above buy point: wait";
  if ((x.depth ?? 0) > 35 || shapeWord(x.shape).body.toLowerCase().includes("deep")) return "deep base, no pocket";
  if (!x.shape || !x.inBase) return "no base yet";
  return "near buy point";
}
const fmtP = (v: number) => (v >= 100 ? `${Math.round(v)}` : v.toFixed(1));
const minus = (s: string) => s.replace("-", "−");
const sg = (v: number) => minus(`${v > 0 ? "+" : ""}${v.toFixed(0)}%`);
/* sort key shared with the what-to-do table: breakouts first, then the smallest distance below the buy point */
export const nearOrder = (x: IpoItem) => (x.dist == null ? 999 : x.bo && -x.dist <= 5 ? -100 + x.dist : x.dist >= 0 ? x.dist : 50 - x.dist);
/* verdict on the card = the IPO_WINDOW call word when there is one, else the specialist word; "worth watching" = Watch (or Near) or Ready */
export const isReady = (x: IpoItem) => x.selection?.status === "READY" && !!x.selection.eligible;
export const watchLabel = (x: IpoItem, call: string | null) => (isReady(x) ? "Ready, untested" : `${(call ?? ipoSpecialistWord(x.v).body).replace(/^./, (c) => c.toUpperCase())} (IPO rules)`);
export const isWorth = (x: IpoItem, call: string | null) => isReady(x) || /^(watch|near)/i.test(call ?? ipoSpecialistWord(x.v).body);
export const watchOrder = (x: IpoItem, call: string | null) => (isReady(x) ? -1000 : isWorth(x, call) ? 0 : 1000) + Math.min(999, nearOrder(x));
export const distWords = (x: IpoItem) => (x.dist == null ? "buy point not read" : x.dist >= 0 ? `${x.dist.toFixed(1)}% below buy point` : `broke out, ${(-x.dist).toFixed(1)}% above buy point`);
const checkWords = (x: IpoItem) => x.checks.map((c, i) => `${c[1] ? "✓" : "✕"} ${CHECK_WORDS[i] ?? c[0]}: ${c[2]}`).join("\n");

export function NearCard({ x, closest, callWord, onOpen }: { x: IpoItem; closest: boolean; callWord: string | null; onOpen: (s: string) => void }) {
  const [S, setS] = useState<Ser | null>(null);
  useEffect(() => {
    let alive = true;
    fetch(`/data/ipo_series/${encodeURIComponent(x.s)}.json`).then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.json() as Promise<Ser>; })
      .then((j) => { if (alive) setS(j); }).catch(() => { if (alive) setS(null); });
    return () => { alive = false; };
  }, [x.s]);
  /* % against the IPO price (day-1 close only when no issue price is on file) */
  const ref = x.issue ?? x.ldc, P = (v: number) => (v / ref - 1) * 100;
  const pivot = x.pivot ?? x.close, pivP = P(pivot), zoneP = P(pivot * 0.95);
  const closes = S && S.c.length ? S.c : [x.close], n = closes.length, pts = closes.map(P), last = pts[n - 1] ?? 0;
  const all = [...pts, pivP, zoneP, 0];
  let lo = Math.min(...all) - 1.5, hi = Math.max(...all) + 1.5;
  if (hi - lo < 8) { const m = (hi + lo) / 2; lo = m - 4; hi = m + 4; }
  const X = (i: number) => L + (n <= 1 ? 1 : i / (n - 1)) * (R - L), Y = (v: number) => B - ((v - lo) / (hi - lo)) * (B - T);
  const body = shapeWord(x.shape).body.toLowerCase();
  const rest = x.shape === "Listing week" ? "no base yet (listing week)" : !x.shape || !x.inBase ? "no base yet" : `${body}, ${x.depth?.toFixed(0) ?? "?"}% below its high`;
  const vol = x.volTrend == null ? "volume too young to read" : x.volTrend < 0.8 ? "volume drying up ✓ (10 vs 40 sessions)" : x.volTrend > 1.25 ? "volume rising (10 vs 40 sessions)" : "volume flat (10 vs 40 sessions)";
  const ready = isReady(x), verdict = watchLabel(x, callWord), worth = isWorth(x, callWord);
  const gain = sg(x.retI ?? x.retL);
  const label = `${x.s}, ${ageWord(x)}, ${gain} since the IPO price. Buy point ₹${pivot}.`;
  return (
    <figure className={"ipv2-card" + (closest ? " is-closest" : "") + (!closest && !worth ? " is-muted" : "")} role="button" tabIndex={0} aria-label={label}
      onClick={() => onOpen(x.s)} onKeyDown={(e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onOpen(x.s); } }}>
      <header><b>{x.s}</b><span>{` · ${ageWord(x)} · ${gain} since the IPO price`}</span>{closest && <em>closest, not there yet</em>}</header>
      <div className="ipv2-why-chip">{mainWhy(x)}{!closest && !worth ? ` · IPO rules: ${x.v === "NO EDGE" ? "no setup" : "wait"}` : ""}</div>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label}>
        <title>{`${x.s}: price since listing against the IPO price. Buy point ₹${pivot}, close ₹${x.close}, wrong below ₹${x.baseLow ?? "?"}.`}</title>
        <rect x={L} y={Y(pivP)} width={R - L} height={Math.max(1, Y(zoneP) - Y(pivP))} className="ipv2-zone" />
        <line x1={L} x2={R} y1={Y(0)} y2={Y(0)} className="ipv2-ipo" />
        <line x1={L} x2={R} y1={Y(pivP)} y2={Y(pivP)} className="ipv2-buy" />
        <polyline points={pts.map((v, i) => `${X(i).toFixed(1)},${Y(v).toFixed(1)}`).join(" ")} className="ipv2-path" />
        <circle cx={X(n - 1)} cy={Y(last)} r={4.5} className="ipv2-dot" />
        {chartLabels([{text:`buy point ₹${fmtP(pivot)}`}, {text:`today ₹${fmtP(x.close)}`,right:true}, {text:x.issue ? `IPO price ₹${x.issue}` : `day-1 close ₹${x.ldc}`}, {text:"5% zone",right:true}]).map(l => <text key={l.text} x={l.x} y={l.y} textAnchor={l.right ? "end" : "start"} className="ipv2-lab is-strong" data-chart-label>{l.text}</text>)}
        <text x={L} y={H - 3} className="ipv2-lab">listing</text>
        <text x={R} y={H - 3} textAnchor="end" className="ipv2-lab">today</text>
      </svg>
      <p className="ipv2-cap"><b>{x.dist == null ? "buy point not read" : x.dist >= 0 ? `${x.dist.toFixed(1)}% below the buy point` : `breaking out, ${(-x.dist).toFixed(1)}% above the buy point`}</b> · base: {rest} · {vol}</p>
      <footer><span className={"ipv2-pill" + (ready ? " is-ready" : "")} title={checkWords(x)}>{verdict}</span></footer>
    </figure>
  );
}

export type BarRow = { k: string; label: string; n: number };
/* One stacked bar for the names that are not near a buy point; each part opens its list. */
export function RestBar({ total, rows, onPick }: { total: number; rows: BarRow[]; onPick: (k: string) => void }) {
  return (
    <div className="ipv2-bar">
      <div className="ipv2-track" role="group" aria-label={`${total} not near a buy point`}>
        {rows.filter((r) => r.n > 0).map((r) => (
          <button key={r.k} type="button" className={`ipv2-seg is-${r.k}`} style={{ width: `${(100 * r.n) / Math.max(1, total)}%` }}
            onClick={() => onPick(r.k)} title={`${r.n} ${r.label}: list them`}>{r.n} {r.label}</button>))}
      </div>
      <p className="ipv2-note">{total} not near a buy point. Resting = building a base, sideways after the listing run. Rising or falling = above or below its 20-session average. Tap a part to list those names.</p>
    </div>
  );
}

/* What to do: the same names as the cards, one row each. */
export function WhatToDo({ xs, closest, onOpen }: { xs: IpoItem[]; closest: boolean; onOpen: (s: string) => void }) {
  return (
    <div className="ipv2-todo-wrap">
      <table className="ipv2-todo">
        <thead><tr><th>{closest ? "closest, not there yet" : "what to do"}</th><th>buy at</th><th>wrong below</th><th>how far</th><th>why</th></tr></thead>
        <tbody>{xs.map((x) => {
          const pv = x.pivot ?? x.close, bl = x.baseLow;
          return (
            <tr key={x.s} className="ipv2-row" tabIndex={0} onClick={() => onOpen(x.s)} onKeyDown={(e) => { if (e.key === "Enter") onOpen(x.s); }}>
              <td><b>{x.s}</b>{x.sme && <i className="ipv2-sme">SME</i>}</td>
              <td>₹{fmtP(pv)}</td>
              <td>{bl != null ? <>₹{fmtP(bl)} <em>{`(${minus(`${((bl / pv - 1) * 100).toFixed(1)}%`)} vs buy point)`}</em></> : "no base low"}</td>
              <td>{distWords(x)}</td>
              <td className="ipv2-why" title={x.why}>{x.why.replace(/pause (\d+)%/g, "$1% below high")}</td>
            </tr>);
        })}</tbody>
      </table>
      <p className="ipv2-note">Buy at = the highest price of the prior 20 sessions. Wrong below = the base low (lowest low since the base high): a close under it means the base has failed.</p>
    </div>
  );
}
