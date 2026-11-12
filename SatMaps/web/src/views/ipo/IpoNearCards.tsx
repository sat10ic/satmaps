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
const W = 360, H = 136, L = 8, R = 352, T = 24, B = 130; // v2 r4: one label lane; the price area is the largest thing in the tile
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
export const fmtP = (v: number) => (v >= 100 ? `${Math.round(v)}` : v.toFixed(1));
const minus = (s: string) => s.replace("-", "−");
export const sg = (v: number) => minus(`${v > 0 ? "+" : ""}${v.toFixed(0)}%`);
/* sort key shared with the what-to-do table: breakouts first, then the smallest distance below the buy point */
export const nearOrder = (x: IpoItem) => (x.dist == null ? 999 : x.bo && -x.dist <= 5 ? -100 + x.dist : x.dist >= 0 ? x.dist : 50 - x.dist);
/* verdict on the card = the IPO_WINDOW call word when there is one, else the specialist word; "worth watching" = Watch (or Near) or Ready */
export const isReady = (x: IpoItem) => x.selection?.status === "READY" && !!x.selection.eligible;
export const watchLabel = (x: IpoItem, call: string | null) => (isReady(x) ? "Ready, untested" : `${(call ?? ipoSpecialistWord(x.v).body).replace(/^./, (c) => c.toUpperCase())} (IPO rules)`);
export const isWorth = (x: IpoItem, call: string | null) => isReady(x) || /^(watch|near)/i.test(call ?? ipoSpecialistWord(x.v).body);
export const watchOrder = (x: IpoItem, call: string | null) => (isReady(x) ? -1000 : isWorth(x, call) ? 0 : 1000) + Math.min(999, nearOrder(x));
export const distWords = (x: IpoItem) => (x.dist == null ? "buy point not read" : x.dist >= 0 ? `${x.dist.toFixed(1)}% below buy point` : `broke out, ${(-x.dist).toFixed(1)}% above buy point`);
export const checkWords = (x: IpoItem) => x.checks.map((c, i) => `${c[1] ? "✓" : "✕"} ${CHECK_WORDS[i] ?? c[0]}: ${c[2]}`).join("\n");

/* IPO base class names (ipo.json items[].baseClass; labels as in study.ladder.classes). Null = the class rules have not read a base yet. */
export const CLASS_LABEL: Record<string, string> = { SHALLOW_NARROW: "Shallow narrow", SHALLOW_WIDE: "Shallow wide", DEEP_NARROW: "Deep narrow", DEEP_WIDE: "Deep wide", IPO_FLAG: "IPO flag", J_CURVE: "J-curve", BOTTOM_CARVING: "Long repair base" };
/* the diamond is a buy point only once a base has formed (inBase); before that it is just the prior 20-session high */
export const pivotWord = (x: IpoItem) => (x.inBase ? "buy point" : "20-session high");

/* the tile's hover text (every sentence of the tile); exported so the clean look carries the same words */
export function nearHover(x: IpoItem, callWord: string | null): string {
  const body = shapeWord(x.shape).body, pw = pivotWord(x), gain = sg(x.retI ?? x.retL), verdict = watchLabel(x, callWord), passes = x.checks.filter((c) => c[1]).length;
  const rest = x.shape === "Listing week" ? "no base yet (listing week)" : !x.shape || !x.inBase ? "no base yet" : `${body}, ${x.depth?.toFixed(0) ?? "?"}% below its high`;
  const vol = x.volTrend == null ? "volume too young to read" : x.volTrend < 0.8 ? "volume drying up ✓ (10 vs 40 sessions)" : x.volTrend > 1.25 ? "volume rising (10 vs 40 sessions)" : "volume flat (10 vs 40 sessions)";
  return [`${x.s} · ${ageWord(x)} · ${gain} since the IPO price · today ₹${fmtP(x.close)}`, `${distWords(x).replace("buy point", pw)} · base: ${rest} · ${vol}`,
    `base class: ${x.baseClass ? CLASS_LABEL[x.baseClass] ?? x.baseClass : "none read yet"}${x.depth != null ? `, ${x.depth.toFixed(0)}% below its high` : ""}${x.classNote ? ` (${x.classNote})` : ""}`,
    x.adr != null ? `usual daily range ${x.adr.toFixed(1)}% (ADR, own history)` : "usual daily range not read yet (fewer than 5 sessions)",
    `verdict: ${verdict}${callWord ? "" : " (no IPO-rules row; IPO specialist word)"}`, x.why, `${passes} of 5 IPO checks pass:`, checkWords(x)].join("\n");
}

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
  /* 12 Nov (owner: candles over lines): daily candles when the series file carries open, high and low for every bar */
  const So = S as (Ser & { o?: number[]; h?: number[]; l?: number[] }) | null;
  const ohlc = So && So.o && So.h && So.l && So.o.length === n && So.h.length === n && So.l.length === n && n > 1 ? { o: So.o.map(P), h: So.h.map(P), l: So.l.map(P) } : null;
  const all = [...pts, ...(ohlc ? [...ohlc.h, ...ohlc.l] : []), pivP, zoneP, 0];
  let lo = Math.min(...all) - 1.5, hi = Math.max(...all) + 1.5;
  if (hi - lo < 8) { const m = (hi + lo) / 2; lo = m - 4; hi = m + 4; }
  const X = (i: number) => L + (n <= 1 ? 1 : i / (n - 1)) * (R - L), Y = (v: number) => B - ((v - lo) / (hi - lo)) * (B - T);
  const ready = isReady(x), worth = isWorth(x, callWord);
  const gain = sg(x.retI ?? x.retL);
  const pw = pivotWord(x);
  const label = `${x.s}, ${ageWord(x)}, ${gain} since the IPO price. ${pw} ₹${fmtP(pivot)}.`;
  /* v2 r4 (review F1-F7): ≤ 7 text fragments per tile (symbol, verdict, 2 chart labels, 2 ruler labels, base class); the repeated
     keys are one legend in the block header; the five IPO checks are a pip strip; every sentence stays in the tile hover. */
  const word = verdictWord(x, callWord);
  const hover = nearHover(x, callWord);
  const labs = chartLabels([{ text: `${x.inBase ? "buy" : "high"} ₹${fmtP(pivot)}` }, { text: `${x.issue ? "IPO" : "day-1"} ₹${fmtP(ref)}, ${gain} since`, right: true }]);
  return (
    <figure className={"ipv2-card" + (closest ? " is-closest" : "") + (!closest && !worth ? " is-muted" : "")} role="button" tabIndex={0} aria-label={label} title={hover}
      data-worth={worth ? "1" : "0"} data-sym={x.s} data-class={x.baseClass ?? ""}
      onClick={() => onOpen(x.s)} onKeyDown={(e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onOpen(x.s); } }}>
      <header><b>{x.s}</b>{closest && <em>closest, not there yet</em>}<span className={"ipv2-vw" + (ready ? " is-ready" : "") + (worth ? " is-worth" : "")} data-el="I2-VERDICT">{word}</span></header>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label} className="ipv2-chart">
        <title>{`${x.s}: price since listing (${ageWord(x)}) against the IPO price. ${pw} ₹${fmtP(pivot)}, close ₹${fmtP(x.close)}.`}</title>
        <rect x={L} y={Y(pivP)} width={R - L} height={Math.max(1, Y(zoneP) - Y(pivP))} className="ipv2-zone" />
        <line x1={L} x2={R} y1={Y(0)} y2={Y(0)} className="ipv2-ipo" />
        <line x1={L} x2={R} y1={Y(pivP)} y2={Y(pivP)} className="ipv2-buy" />
        {ohlc ? <g className="ipv2-path ipv2-candles" data-kind="ohlc" data-n={n}>{pts.map((c, i) => { const o = ohlc.o[i]!, up = c >= o, bw = Math.max(1.2, Math.min(7, ((R - L) / n) * 0.62)); return <g key={i} className={up ? "is-up" : "is-down"}><line x1={X(i)} x2={X(i)} y1={Y(ohlc.h[i]!)} y2={Y(ohlc.l[i]!)} /><rect x={X(i) - bw / 2} width={bw} y={Y(Math.max(o, c))} height={Math.max(0.8, Math.abs(Y(o) - Y(c)))} /></g>; })}</g>
          : <polyline points={pts.map((v, i) => `${X(i).toFixed(1)},${Y(v).toFixed(1)}`).join(" ")} className="ipv2-path" data-kind="closes" />}
        <circle cx={X(n - 1)} cy={Y(last)} r={4.5} className="ipv2-dot" />
        {labs.map((l) => <text key={l.text} x={l.x} y={l.y} textAnchor={l.right ? "end" : "start"} className={"ipv2-lab" + (l.right ? "" : " is-strong")} data-chart-label>{l.text}</text>)}
      </svg>
      <Ruler x={x} pivot={pivot} />
      <p className="ipv2-phrase"><Pips x={x} /><span data-el="I2-PHRASE">{phraseOf(x)}</span></p>
    </figure>
  );
}

/* five-pip strip: the five IPO checks (ipo.json items[].checks), filled = pass. The graded part of this screen. */
export function Pips({ x }: { x: IpoItem }) {
  const passes = x.checks.filter((c) => c[1]).length;
  return (
    <span className="ipv2-pips" role="img" aria-label={`${passes} of 5 IPO checks pass`} title={checkWords(x)} data-el="I2-PIPS" data-passes={passes}>
      {x.checks.map((c, i) => <i key={i} className={c[1] ? "is-pass" : "is-fail"} title={`${c[1] ? "✓" : "✕"} ${CHECK_WORDS[i] ?? c[0]}: ${c[2]}`} />)}
    </span>
  );
}

/* tile verdict word. Rules unchanged (watchLabel / isWorth): the IPO_WINDOW call word when the listing has an IPO-rules row, else the IPO
   specialist word. Words only: specialist EDGE reads "Setup ready" (its payload meaning: a permitted class base within 5% under the buy point,
   above its 20-day average), not "near a buy point", which every tile is; call word "Expired" reads "Window over". */
export function verdictWord(x: IpoItem, call: string | null): string {
  if (isReady(x)) return "Ready, untested";
  if (!call && x.v === "EDGE") return "Setup ready";
  if (call && /^expired$/i.test(call)) return "Window over";
  return watchLabel(x, call).replace(/ \(IPO rules\)$/, "");
}
/* one label phrase per tile: the base class (the same name block 2 uses), or why there is none yet */
export function phraseOf(x: IpoItem): string {
  if (x.shape === "Listing week") return "listing week, no base";
  if (x.baseClass) return CLASS_LABEL[x.baseClass] ?? x.baseClass;
  return "no base class yet";
}

/* Ruler under the tile chart: wrong below (base low) ▪ … 5% zone … buy point ◆ (20-session high before a base forms), today ●. */
const RW = 360, RH = 34, RL = 8, RR = 352;
export function rulerWords(x: IpoItem): { left: string; right: string } {
  const pw = pivotWord(x), bl = x.baseLow ?? null;
  const right = x.dist == null ? `${pw} not read` : x.dist >= 0 ? `${x.dist.toFixed(1)}% below ${pw}` : `${(-x.dist).toFixed(1)}% above ${pw}`;
  const left = bl == null ? "no base low yet" : x.inBase ? `wrong below ₹${fmtP(bl)}` : `low since the high ₹${fmtP(bl)}`;
  return { left, right };
}
export function Ruler({ x, pivot }: { x: IpoItem; pivot: number }) {
  const zone = pivot * 0.95, bl = x.baseLow ?? null;
  const vals = [pivot, zone, x.close, ...(bl != null ? [bl] : [])];
  let lo = Math.min(...vals), hi = Math.max(...vals); const pad = (hi - lo) * 0.06 || pivot * 0.01; lo -= pad; hi += pad;
  const X = (v: number) => RL + ((v - lo) / (hi - lo)) * (RR - RL), y = 12;
  const { left, right } = rulerWords(x);
  return (
    <svg viewBox={`0 0 ${RW} ${RH}`} className="ipv2-ruler" role="img" aria-label={`${left}; ${pivotWord(x)} ₹${fmtP(pivot)}; today ₹${fmtP(x.close)}; ${right}`} data-el="I2-RULER">
      <line x1={RL} x2={RR} y1={y} y2={y} className="ipv2-rline" />
      <rect x={X(zone)} y={y - 5} width={Math.max(1, X(pivot) - X(zone))} height={10} className="ipv2-zone" />
      {bl != null && <rect x={X(bl) - 1.5} y={y - 7} width={3} height={14} className={"ipv2-wrong" + (x.inBase ? "" : " is-nobase")} data-mark="wrong" />}
      <path d={`M${X(pivot)} ${y - 6} L${X(pivot) + 6} ${y} L${X(pivot)} ${y + 6} L${X(pivot) - 6} ${y} Z`} className={"ipv2-buyd" + (x.inBase ? "" : " is-high")} data-mark="buy" />
      <circle cx={X(x.close)} cy={y} r={4.5} className="ipv2-dot" data-mark="today" />
      <text x={RL} y={RH - 2} className="ipv2-lab" data-chart-label>{left}</text>
      <text x={RR} y={RH - 2} textAnchor="end" className="ipv2-lab is-strong" data-chart-label>{right}</text>
    </svg>
  );
}

export type BarRow = { k: string; label: string; n: number };
/* One stacked bar for the names that are not near a buy point; each part opens its list. */
export function RestBar({ total, rows, onPick, legend }: { total: number; rows: BarRow[]; onPick: (k: string) => void; legend?: boolean }) {
  return (
    <div className="ipv2-bar" data-el="I2-RESTBAR">
      <div className="ipv2-track" role="group" aria-label={`${total} not near their 20-session high`} title={`${total} not near their 20-session high (the price rule behind the tiles). Resting = building a base, sideways after the listing run. Rising or falling = above or below its 20-session average. Tap a part to list those names.`}>
        {rows.filter((r) => r.n > 0).map((r) => (
          <button key={r.k} type="button" className={`ipv2-seg is-${r.k}`} style={{ width: `${(100 * r.n) / Math.max(1, total)}%` }}
            onClick={() => onPick(r.k)} title={`${r.n} ${r.label}: list them`} data-chart-label>{r.n} {r.label}</button>))}
      </div>
      {legend ? <p className="t2-cap ipv2-legend" data-chart-label><span><i className="sw is-rest" />resting = in a base, not near its high</span><span><i className="sw is-up" />rising = above its 20-session average</span><span><i className="sw is-down" />falling = below it</span><span>tap a part to list it</span></p>
        : <p className="ipv2-note">{total} not near a buy point. Resting = building a base, sideways after the listing run. Rising or falling = above or below its 20-session average. Tap a part to list those names.</p>}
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

/* answer line (review F2): the worth-watching count first; the rest are only near the 20-session high (price rule), not a buy by the IPO rules */
export function answerLine(nNear: number, worthN: number): string {
  if (!nNear) return "No new listing is within 5% of its 20-session high tonight. Wait.";
  const more = nNear - worthN;
  const head = worthN ? `${worthN} new ${worthN === 1 ? "listing is" : "listings are"} worth watching tonight` : "No new listing is worth watching tonight";
  return more ? `${head}; ${more} more ${more === 1 ? "is" : "are"} only near ${more === 1 ? "its" : "their"} 20-session high.` : `${head}.`;
}

/* one legend for the keys every tile repeats (review F5): printed once in the block 1 header, as chart labels */
export function TileLegend() {
  return (
    <p className="t2-cap ipv2-tlegend" data-chart-label data-el="I2-LEGEND">
      <span><i className="lg-path" />price since listing</span><span><i className="lg-dot" />today</span>
      <span><i className="lg-buy" />buy point (20-session high once a base forms)</span><span><i className="lg-zone" />5% below it</span>
      <span><i className="lg-ipo" />IPO price</span><span><i className="lg-wrong" />wrong below (base low)</span><span><i className="lg-pip" />IPO check passed, of 5</span>
    </p>
  );
}

/* phone count strip (shown at ≤ 760 px only): one square per tile, dark = worth watching, with its name, so "how many, which" is above the fold */
export function CountStrip({ xs, worth }: { xs: IpoItem[]; worth: (x: IpoItem) => boolean }) {
  return (
    <p className="ipv2-count" data-el="I2-COUNT" aria-label={`${xs.filter(worth).length} of ${xs.length} worth watching`}>
      {xs.map((x) => <span key={x.s} className={worth(x) ? "is-worth" : ""} data-chart-label><i />{x.s}</span>)}
    </p>
  );
}
