/* IPO analytics v2: every tile names stocks and points at an action (Sattam review 2026-10-11).
   1 What changed this week  - named chip lists (no chart: the answer is a list of names)
   2 Closest to a buy point  - ranked rows, each a mini range bar base low -> close -> buy point (HTML/SVG; a ranked table beats a scatter: names, order, exact %)
   3 Stage map               - diagram-design lifecycle phase map with counts AND the names nearest the next stage
   4 Listing-month cohorts   - table with in-cell bars (share above issue / above day-1 high / in a base) and the best name per month */
import { useMemo, useState, type KeyboardEvent } from "react";
import { NP } from "@/lib/echart";
import { VerdictStamp, pct } from "../today/edge/EdgeDrawer";
import type { IpoItem } from "./IpoScreen";
import { SpecialistNote, ipoLine } from "../setups/advisor";
import { nearBuy } from "./ipoPlain";
import { SelectionSummary } from "../setups/focus";
import { RowDetails } from "../setups/rowChips";
import { IpoChip } from "./ipoPlain";
import { LockChip } from "./ipoLock";
import { Tv } from "@/theme/theme";
import { HoverTerm } from "@/components/HoverTerm";

const act = (f: () => void) => ({ role: "button", tabIndex: 0, onClick: (e: { stopPropagation: () => void }) => { e.stopPropagation(); f(); }, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const nearOk = (x: IpoItem) => x.dist != null && x.dist >= 0 && x.dist <= 5;
export const live = (x: IpoItem) => x.kind === "ipo" && !(x as IpoItem & { stale?: boolean }).stale;
type X = IpoItem & { vWk: string | null; newWk: boolean; boWk: [string, number, number][]; brokeWk: boolean; brokeWhy: string | null; baseLow: number; volTrend: number | null; stale: boolean; lastTrade: string };

function Name({ x, on, note }: { x: IpoItem; on: (s: string) => void; note?: string }) {
  return <span className="iv-name" title={x.why} {...act(() => on(x.s))}><b>{x.s}</b>{note && <em>{note}</em>}</span>;
}
export function VolGlyph({ r }: { r: number | null }) {
  if (r == null) return <span className="iv-vol is-na" title="too young for a volume trend">–</span>;
  const k = r < 0.8 ? ["▼", "dry", "is-dry"] : r > 1.25 ? ["▲", "rising", "is-up"] : ["■", "flat", ""];
  return <span className={"iv-vol " + k[2]} title={`10-day volume is ${r}× the 40 days before (${k[1]})`}>{k[0]} {r.toFixed(1)}×10d</span>;
}

/* ---------- 1. What changed this week ---------- */
/* the four week-on-week groups (title, class, names, note); exported so the clean look reads the same lists */
export type WeekX = X;
export function changedGroups(L: IpoItem[]): [string, string, X[], (x: X) => string][] {
  const X = L.filter(live) as X[];
  return [
    ["NEWLY SETUP READY (SPECIALIST)", "is-edge", X.filter((x) => x.v === "EDGE" && x.vWk !== "EDGE"), (x) => (x.bo ? "breakout" : `${x.dist?.toFixed(1)}% to go`)],
    ["BROKE OUT", "is-bo", X.filter((x) => x.boWk.length).sort((a, b) => Math.max(...b.boWk.map((q) => q[1])) - Math.max(...a.boWk.map((q) => q[1]))), (x) => { const q = x.boWk[x.boWk.length - 1]!; return `${q[0].slice(8)}/${q[0].slice(5, 7)} ${q[1].toFixed(1)}× vol`; }],
    ["BASE FAILED", "is-broke", X.filter((x) => x.brokeWk), (x) => `under ₹${Math.round(x.baseLow)}`],
    ["NO LONGER SETUP READY (SPECIALIST)", "is-lost", X.filter((x) => x.vWk === "EDGE" && x.v !== "EDGE"), (x) => x.v.toLowerCase()],
  ];
}
export function ChangedTile({ L, on, filter }: { L: IpoItem[]; on: (s: string) => void; filter: (s: Set<string>, label: string) => void }) {
  const G = changedGroups(L);
  return (
    <details className="ip-tile iv-changed ip-chg" open>
      <summary><b>What changed since last week?</b> {G.map(([t, , A]) => `${A.length} ${({ "NEWLY SETUP READY (SPECIALIST)": "new", "BROKE OUT": "broke out", "BASE FAILED": "failed", "NO LONGER SETUP READY (SPECIALIST)": "dropped out" } as Record<string, string>)[t] ?? t.toLowerCase()}`).join(" · ")}</summary>
      <div className="iv-cgrid">{G.map(([t, cls, A, note]) => (
        <div key={t} className={"iv-cg " + cls}>
          <div className="iv-cgh"><b>{t}{t === "BROKE OUT" && <small className="iv-rankbasis"> · sorted by volume on the day</small>}</b><span>{A.length}</span></div>
          <div className="iv-chips">{A.slice(0, 3).map((x) => <Name key={x.s} x={x} on={on} note={note(x)} />)}
            {A.length > 3 && <span className="iv-more" {...act(() => filter(new Set(A.map((x) => x.s)), `${t.toLowerCase()} (${A.length})`))}>+{A.length - 3} more ▸ list</span>}
            {!A.length && <span className="iv-none">none</span>}</div>
        </div>))}</div>
    </details>
  );
}

/* ---------- 2. Closest to a buy point ---------- */
function MiniRange({ x }: { x: X }) {
  const lo = x.baseLow, hi = Math.max(x.pivot ?? x.close, x.close), span = hi - lo || 1, W = 124, P = (v: number) => 4 + ((v - lo) / span) * (W - 8);
  return <svg width={W} height="18" viewBox={`0 0 ${W} 18`} aria-label={`base low ₹${lo}, close ₹${x.close}, buy point ₹${x.pivot}`}>
    <rect x={P(lo)} y="6" width={Math.max(1, P(x.pivot ?? hi) - P(lo))} height="6" fill={Tv.g2} stroke={NP.ink} strokeWidth="0.8" />
    {x.pivot && <line x1={P(x.pivot)} x2={P(x.pivot)} y1="1" y2="17" stroke={NP.ink} strokeWidth="2.5" />}
    <circle cx={P(x.close)} cy="9" r="4.5" fill={x.bo ? "var(--text)" : NP.ink} stroke={NP.paper} strokeWidth="1.2"><title>{x.bo ? "breaking out today (ink dot)" : "close"}</title></circle>
  </svg>;
}
export function BuyPointTile({ L, on, session }: { L: IpoItem[]; on: (s: string) => void; session?: string }) {
  const [all, setAll] = useState(false);
  /* U9: the table holds every name the count and the strip call near (nearBuy over the same list), so 5 in the sentence is 5 in the table */
  const R = useMemo(() => {
    const near = L.filter((x) => nearBuy(x) && x.dist != null) as X[];
    const rest = L.filter((x) => !nearBuy(x) && live(x) && x.dist != null && x.pivot && x.shape && x.shape !== "Listing week" && x.shape !== "Bottom carving" && x.age >= 5) as X[];
    return [...near, ...rest]
      .map((x) => ({ x, k: x.bo && -x.dist! <= 5 ? -100 + x.dist! : x.dist! >= 0 ? x.dist! : 50 - x.dist! })).sort((a, b) => a.k - b.k).map((r) => r.x);
  }, [L]);
  const show = all ? R : R.slice(0, 12);
  const label = (x: X) => (x.bo ? (-x.dist! <= 5 ? <b className="up">BREAKOUT</b> : <span className="iv-ext">broke out, {(-x.dist!).toFixed(0)}% past</span>) : x.dist! >= 0 ? <><b>{x.dist!.toFixed(1)}%</b> to go</> : <span className="iv-ext">{(-x.dist!).toFixed(1)}% past</span>);
  return (
    <div className="ip-tile iv-buy">
      <h4>Which IPOs are within 5% of the buy point? <span>{L.filter(nearBuy).length} near buy point · ranked by distance to the buy point, breakouts first</span></h4>
      <div className={"iv-rows" + (all ? " is-all" : "")}>
        {show.map((x, i) => (
          <div key={x.s} className="iv-entry">
            <div className={"iv-row" + (nearBuy(x) ? " is-zone" : "") + (i > 0 && !nearBuy(x) && nearBuy(show[i - 1]!) ? " is-cut" : "")} {...act(() => on(x.s))} title={x.why}>
              <span className="iv-rank">{i + 1}</span>
              <IpoChip x={x} />
              <span className="iv-sym"><b>{x.s}</b>{x.sme && <i>SME</i>}</span>
              <MiniRange x={x} />
              <span className="iv-dist">{label(x)}</span>
              <VolGlyph r={x.volTrend} />
              <span className="iv-shape" title="Base shape, depth, age · constructive (ink) vs weak (pink) days inside the base">{x.shape?.replace(" base", "")} {x.depth?.toFixed(0)}% · listed {x.months >= 1 ? `${x.months} mo` : `${x.age}d`} ago{(x as X & { cpBase?: number[] }).cpBase && <> · <b className="cp-u">{(x as X & { cpBase: number[] }).cpBase[0]}</b>/<b className="cp-d">{(x as X & { cpBase: number[] }).cpBase[1]}</b></>}</span>
            </div>
            <div className="iv-entry-meta">{session && <LockChip listed={x.listed} session={session} kind={x.kind} />}<RowDetails><SpecialistNote kind="IPO" text={ipoLine(x)} /><SelectionSummary selection={x.selection} compact /></RowDetails></div>
          </div>))}
      </div>
      <p className="ip-tv"><span>Rows with an ink mark are in the buy zone; below the line are the next closest. Volume: ▼ drying up (good in a base) · ▲ rising (good at the buy point).</span>
        {R.length > 12 && <span className="iv-all" {...act(() => setAll(!all))}>{all ? "show top 12" : `show all ${R.length}`}</span>}</p>
    </div>
  );
}

/* ---------- 3. Stage map with names next to move ---------- */
export function StageTile({ L, on }: { L: IpoItem[]; on: (s: string) => void }) {
  const X = L.filter(live) as X[];
  const week = X.filter((x) => x.age < 5).sort((a, b) => b.age - a.age);
  const bo = X.filter((x) => x.bo).sort((a, b) => (b.rvol ?? 0) - (a.rvol ?? 0));
  const near = X.filter((x) => x.inBase && nearOk(x) && !x.bo).sort((a, b) => a.dist! - b.dist!);
  const base = X.filter((x) => x.inBase && !nearOk(x) && !x.bo && (x.dist ?? 0) > 5).sort((a, b) => a.dist! - b.dist!);
  const ext = X.filter((x) => x.age >= 5 && !x.bo && x.dist != null && x.dist < 0 && x.shape !== "Bottom carving").sort((a, b) => b.dist! - a.dist!);
  const carve = X.filter((x) => x.shape === "Bottom carving").sort((a, b) => (a.depth ?? 99) - (b.depth ?? 99));
  const broken = X.filter((x) => x.age >= 5 && x.issue && x.close < x.issue && x.shape !== "Bottom carving").sort((a, b) => b.close / b.issue! - a.close / a.issue!);
  const S: [string, string, X[], string, (x: X) => string, boolean?][] = [
    ["LISTING WEEK", "first 5 days", week, "next", (x) => `day ${x.age + 1}`],
    ["IN A BASE", "5-15%+ below", base, "next into the zone", (x) => `${x.dist!.toFixed(1)}%`],
    ["WITHIN 5%", "the buy zone", near, "about to break out", (x) => `${x.dist!.toFixed(1)}%`],
    ["BREAKING OUT", "today, 1.4×+ vol", bo, "strongest", (x) => `${(x.rvol ?? 0).toFixed(1)}×`, true],
  ];
  const O: [string, X[], string, (x: X) => string][] = [
    ["PAST THE BUY POINT", ext, "closest to a new pause", (x) => `+${(-x.dist!).toFixed(0)}%`],
    ["BOTTOM CARVING", carve, "shallowest (closest to repair)", (x) => `${x.depth!.toFixed(0)}% deep`],
    ["UNDER ISSUE PRICE", broken, "closest to reclaiming issue", (x) => `${pct((x.close / x.issue! - 1) * 100, 0)}`],
  ];
  return (
    <div className="ip-tile iv-stage">
      <h4>What stage is each IPO at, and who moves up next? <span>counts · names nearest the next stage</span></h4>
      <div className="iv-path">{S.map(([t, sub, A, q, f, focal], i) => (
        <div key={t} className={"iv-st" + (focal ? " is-focal" : "")}>
          <b className="iv-stt">{t}</b><div className="iv-stn">{A.length}<em>{sub}</em></div>
          <div className="iv-next"><small>{q}</small>{A.slice(0, 2).map((x) => <Name key={x.s} x={x} on={on} note={f(x)} />)}{!A.length && <span className="iv-none">none</span>}</div>
          {i < 3 && <i className="iv-arrow">▶</i>}
        </div>))}</div>
      <div className="iv-off">{O.map(([t, A, q, f]) => (
        <div key={t} className="iv-ofc"><div className="iv-sth"><b>{t}</b><span>{A.length}</span></div>
          <div className="iv-next"><small>{q}</small>{A.slice(0, 2).map((x) => <Name key={x.s} x={x} on={on} note={f(x)} />)}{!A.length && <span className="iv-none">none</span>}</div></div>))}</div>
    </div>
  );
}

/* ---------- 4. Listing-month cohorts ---------- */
export function CohortTile({ L, on }: { L: IpoItem[]; on: (s: string) => void }) {
  const M = useMemo(() => {
    const by = new Map<string, X[]>(); (L.filter((x) => x.kind === "ipo" && x.age >= 5) as X[]).forEach((x) => { const k = x.listed.slice(0, 7); by.set(k, [...(by.get(k) ?? []), x]); });
    return [...by].sort((a, b) => b[0].localeCompare(a[0])).slice(0, 6).map(([m, A]) => {
      const sh = (f: (x: X) => boolean) => Math.round((100 * A.filter(f).length) / A.length);
      const best = [...A].filter((x) => x.liq).sort((a, b) => (b.retI ?? b.retL) - (a.retI ?? a.retL))[0];
      return { m, A, n: A.length, iss: sh((x) => x.checks[0]![1]), ldh: sh((x) => x.checks[1]![1]), inb: sh((x) => x.inBase), best };
    });
  }, [L]);
  const top = [...M].filter((c) => c.n >= 3).sort((a, b) => b.iss - a.iss)[0];
  const Bar = ({ v }: { v: number }) => <span className="iv-cb"><i style={{ width: `${v}%`, background: v >= 50 ? NP.blue : NP.pink }} /><b>{v}%</b></span>;
  return (
    <div className="ip-tile iv-cohort">
      <h4>Which listing months still work, and their best IPO? <span>last 6 listing months · share of each month's IPOs</span></h4>
      <table><thead><tr><th>listed</th><th>above issue</th><th>above day-1 high</th><th>in a base</th><th>best (₹1 Cr+/day)</th></tr></thead>
        <tbody>{M.map((c) => (
          <tr key={c.m} className={c === top ? "is-top" : ""}><td><b>{MON[Number(c.m.slice(5)) - 1]} {c.m.slice(2, 4)}</b> <em>{c.n}</em></td>
            <td><Bar v={c.iss} /></td><td><Bar v={c.ldh} /></td><td><Bar v={c.inb} /></td>
            <td>{c.best ? <Name x={c.best} on={on} note={pct(c.best.retI ?? c.best.retL, 0)} /> : <span className="iv-none">none liquid</span>}</td></tr>))}</tbody></table>
      <p className="ip-tv">{top ? `${MON[Number(top.m.slice(5)) - 1]} listings hold up best: ${top.iss}% above issue. Ink = half or more.` : ""}</p>
    </div>
  );
}
/* ---------- RS line new high before price ---------- */
type RX = X & { rsNh: boolean; rsNhBefore: boolean; rsNhDay: string | null; pxFromHigh: number | null; rsPct: number | null; rsShort: boolean; rsChg20: number | null };
export function RsTile({ L, on }: { L: IpoItem[]; on: (s: string) => void }) {
  const X = (L.filter((x) => live(x) && x.age >= 20) as RX[]);
  const before = X.filter((x) => x.rsNhBefore).sort((a, b) => (a.pxFromHigh ?? 99) - (b.pxFromHigh ?? 99));
  const both = X.filter((x) => x.rsNh && !x.rsNhBefore).sort((a, b) => (b.rsPct ?? 0) - (a.rsPct ?? 0));
  const Row = ({ x, i }: { x: RX; i: number }) => (
    <div className="iv-row iv-rsrow" {...act(() => on(x.s))} title={x.why}>
      <span className="iv-rank">{i + 1}</span><VerdictStamp v={x.v} small prefix="IPO SETUP" gatesPass={x.selection ? x.selection.eligible === true : undefined} />
      <span className="iv-sym"><b>{x.s}</b>{x.sme && <i>SME</i>}</span>
      <span>RS high <b>{x.rsNhDay ? `${x.rsNhDay.slice(8)}/${x.rsNhDay.slice(5, 7)}` : "-"}</b></span>
      <span><b>{x.pxFromHigh != null ? `${x.pxFromHigh.toFixed(1)}%` : "-"}</b> under high</span>
      <span title={x.rsShort ? "younger than 63 sessions: return since listing ranked against the market's 63-session returns" : "63-session return ranked against all NSE stocks"}>RS {x.rsPct ?? "-"}{x.rsShort ? "*" : ""}</span>
    </div>);
  return (
    <div className="ip-tile iv-rs">
      <h4>Which IPOs lead before their price does? <span><HoverTerm term="RS line" detail="Price ÷ Nifty 500. The line is at a new high in the last 10 days while the price is not.">RS line</HoverTerm> at a new high first · ranked by how far the price sits under its high</span></h4>
      <div className="iv-rows">{before.map((x, i) => <Row key={x.s} x={x} i={i} />)}{!before.length && <span className="iv-none">none today</span>}
        {both.length > 0 && <div className="iv-sub">RS and price both at new highs ({both.length}): {both.slice(0, 6).map((x) => <Name key={x.s} x={x} on={on} note={`RS ${x.rsPct ?? "-"}`} />)}</div>}</div>
      <p className="ip-tv"><span>{before.length} IPOs: the stock is beating the Nifty 500 even while its price sits under its high. A true leader often shows this first. * = younger than 3 months.</span></p>
    </div>
  );
}

/* ---------- Learn: own-history breakout stats ---------- */
export interface HistRow { dim: string; b: string; n: number; n5: number; med5: number | null; win5: number | null; n20: number; med20: number | null; win20: number | null; n60: number; med60: number | null; win60: number | null; hold: number | null; nHold: number; lostDayLow: number | null }
export function HistoryTable({ H }: { H: { rows: HistRow[]; listings: number; fromYear: string | null; events: number; note: string } }) {
  const c = (v: number | null, unit = "%") => (v == null ? "-" : `${v > 0 && unit === "%" ? "+" : ""}${v}${unit}`);
  const all = H.rows[0];
  return (
    <div className="iv-hist">
      <p className="iv-hl">{all ? <>After {all.n.toLocaleString()} IPO base breakouts since {H.fromYear}, the typical (median) breakout was <b>{c(all.med20)}</b> 20 days later and <b>{c(all.med60)}</b> 60 days later; <b>{all.hold}%</b> still closed above the buy point after 20 days, and <b>{all.lostDayLow}%</b> closed below the breakout-day low within 20 days. The edge is small: it comes from cutting the failures fast, not from the average breakout.</> : "No history."}</p>
      <table><thead><tr><th>group</th><th>breakouts</th><th>5 days<br />middle · up</th><th>20 days<br />middle · up</th><th>60 days<br />middle · up</th><th>above buy point<br />after 20 days</th><th>lost the day low<br />within 20 days</th></tr></thead>
        <tbody>{H.rows.map((r, i) => (<tr key={i} className={i === 0 ? "is-all" : ""}><td>{i === 0 ? <b>All</b> : <><em>{r.dim}</em> {r.b}</>}</td><td>{r.n}</td>
          <td className={(r.med5 ?? 0) >= 0 ? "up" : "down"}>{r.n < 5 ? "n too small" : <>{c(r.med5)} · {r.win5}%</>}</td><td className={(r.med20 ?? 0) >= 0 ? "up" : "down"}>{r.n < 5 ? "n too small" : <>{c(r.med20)} · {r.win20}%</>}</td>
          <td className={(r.med60 ?? 0) >= 0 ? "up" : "down"}>{r.n < 5 ? "n too small" : <>{c(r.med60)} · {r.win60}%</>}</td><td>{r.hold}% <em>n {r.nHold}</em></td><td>{r.lostDayLow}%</td></tr>))}</tbody></table>
      <p className="iv-note">{H.note} {H.listings.toLocaleString()} listings scanned. Small groups (under 100) are noisy. Typical = median, so one runaway listing cannot set the figure; up = share with a gain.</p>
    </div>
  );
}

/* ---------- Panel: trend template 8 checks ---------- */
export function TrendTemplate({ tt }: { tt: { checks: [string, boolean | null][]; pass_: number; can: number } }) {
  return (
    <div className="iv-tt"><h5>TREND TEMPLATE <b>{tt.pass_} of 8</b> <span>({tt.can} checkable; young IPOs lack 150/200-day history)</span></h5>
      <ul>{tt.checks.map(([t, ok]) => <li key={t} className={ok == null ? "is-na" : ok ? "is-ok" : "is-no"}><i>{ok == null ? "–" : ok ? "✓" : "✕"}</i>{t}</li>)}</ul></div>
  );
}
