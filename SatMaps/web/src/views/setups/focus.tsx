/* Focus Zone (restored legacy Today rail) + leaders-by-theme chart. One source: /data/setups.json (web/tools/build_setups.py).
   The same plan cards show on Today's rail and in Setups' "Act now", so the names agree by construction. */
import React, { useEffect, useState, type KeyboardEvent } from "react";
import { EChart, NP } from "@/lib/echart";
import "./focus.css";
import { listLine } from "./listLine";
import { useReadings, ReadingStrip, KellWarn } from "@/components/readings/Readings";
import { AdvTape, SharedAnalysisStock } from "./advisor";
import { GatePillStrip, SoftMarginPillarBars, type SoftMargin } from "@/components/visual/GatePillStrip";
import { TradePlanRuler } from "@/components/visual/TradePlanRuler";
import { StructureFlowStrip } from "@/components/visual/StructureFlowStrip";
import { armedTip, armedWord, isArmed, shownStatus } from "@/lib/armed";
import { Tc } from "@/theme/theme";
import { Tv } from "@/theme/theme";
import { SizingCellView } from "@/components/pe/PeLinks";

export type Bar = [string, number, number, number, number];
export interface Plan { pivot: number; stop: number; target: number | null; tsrc: string | null; entry: number; state: string | null; pastAdr: number | null; stopPct: number; stopAdr: number | null; rr: number | null; room: number | null; band: string }
export interface SelectionDecision { status: "READY" | "WATCH" | "QUALIFIED" | "REJECTED" | "UNKNOWN" | string; eligible: boolean; reasons: string[]; quality?: { reasons: string[]; metrics?: Record<string, unknown> }; execution?: { reasons: string[] } }
export interface Card { s: string; light: string; status: string; selection?: SelectionDecision; note: string | null; flags?: string[]; warn?: string[]; results?: boolean | null; type: string; th: string | null; px: number; rr: number | null; day: number; watch: string[]; alerts: string[]; entry: string; skip: string;
  stop: { px: number; pct: number; adr: number | null; band: string; perShare: number; cap15?: boolean }; target: { px: number | null; src: string | null; rr: number | null };
  rToTrigger?: number | null;
  softMargin?: SoftMargin | null; room?: { firstSupplyPrice?: number | null; firstSupplyR?: number | null; vosrRatio?: number | null; supplyBins?: number[] | null; openSky?: boolean | null } | null;
  vcpContractions?: number[] | null; vcpShrinking?: boolean | null; vduRatio?: number | null; deliv?: number | null; dcr?: number | null; adrmax?: number | null;
  volumeEventDates?: string[] | null;
  size: { shares: number; loss: number; committed: number; basis: string }; exit: string; drop: string[]; plan: Plan }
export interface LeadRow { s: string; th: string | null; rs: number | null; hard: boolean; tp: number | null; focus: boolean }
export interface Score { since: string; n: number; triggered: number; above1r: number; stopped: number; avgR: number | null; backfilled: number; picks: { s: string; d: string; trig: boolean; now?: number; stopped?: boolean }[] }
export interface FocusData { session: string; verdict: string; focusCap: number; style: string; shortlist: string[]; watch: string[];
  deskBoard?: { s: string; tier: string; gatesPassed?: number }[]; cards: Record<string, Card>; score: Score;
  candles: Record<string, Bar[]>; leaders: Record<"lol" | "rsnh" | "ready" | "mb", LeadRow[]>; types: { k: string; name: string; explain: string }[]; stocks: Record<string, { plan: Plan | null; status: string | null; light: string | null; owner: string | null; th: string | null; adr: number | null; selection?: SelectionDecision }> }

export function SelectionSummary({ selection, compact = false, sm }: { selection?: SelectionDecision | null; compact?: boolean; sm?: SoftMargin | null }) {
  /* U11: a READY with any hard gate failed is shown as NEAR (never ARMED, never sized) */
  const status = shownStatus(selection?.status ?? "UNKNOWN", sm) ?? "UNKNOWN";
  const gates = sm?.gates ?? [];
  const hardGates = gates.filter((g) => !g.soft);
  const word = armedWord(status);
  const isWatch = status === "WATCH" || !isArmed(status); const passed = hardGates.filter((g) => g.status === "PASS").length; const said = isArmed(status) ? "armed, untested" : status.toLowerCase();
  const line = hardGates.length
    ? (isWatch && passed === 4 && hardGates.length === 4 ? "Passes 4 of 4 checks; still watch: this type is not proven" : status === "NEAR" ? `${passed} of ${hardGates.length} hard gates pass. Not armed and not sized until all ${hardGates.length} pass.` : `${passed} of ${hardGates.length} hard gates pass. This stock is ${said}.`)
    : `This stock is ${said}.`;
  return <div className={`shared-selection is-${status.toLowerCase()}`} role="status" aria-label={`Shared stock selection: ${word}`} title={armedTip(status) || undefined}>
    <b>{word}</b><span className="ste-line" style={{ fontSize: 11 }}>{line}</span>
    {gates.length ? <GatePillStrip gates={gates} compact={compact} pathEfficiency={sm?.pathEfficiency} isWatch={isWatch} /> : null}
    {(selection?.reasons?.length ?? 0) > 0 && <details className="ste-details"><summary>Why</summary><p>{selection!.reasons.slice(0, 4).join(" · ")}</p></details>}
  </div>;
}

/* the Setups plan for a stock, for the stock drawer (replaces build_edge's pivot/verdict so the two cannot disagree) */
export function edgePlan(D: FocusData | null, s: string) {
  const x = D?.stocks[s]; if (!x?.plan || !x.status || !x.light) return undefined;
  const cap = D?.focusCap ?? 5;
  const fi = D?.shortlist.indexOf(s) ?? -1;
  const place = fi >= 0 ? "focus" : D?.watch.includes(s) ? "watch" : "off";
  return { pivot: x.plan.pivot, stop: x.plan.stop, light: x.light, status: x.status, adr: x.adr, selection: x.selection, type: D!.types.find((t) => t.k === x.owner)?.name ?? x.owner ?? "", listLine: listLine(place, fi >= 0 ? fi + 1 : null, cap) };
}
export function useSetups() {
  const [d, setD] = useState<FocusData | null>(null);
  useEffect(() => { fetch("/data/setups.json").then((r) => (r.ok ? r.json() : null)).then(setD).catch(() => setD(null)); }, []);
  return d;
}
const act = (f: () => void) => ({ role: "button", tabIndex: 0, onClick: (e: { stopPropagation: () => void }) => { e.stopPropagation(); f(); }, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });
const rs = (v: number | null | undefined) => (v == null ? "–" : `₹${v >= 1000 ? v.toLocaleString("en-IN", { maximumFractionDigits: 1 }) : v.toFixed(2)}`);
const LIGHT: Record<string, string> = { READY: "is-ready", WATCH: "is-watch", BLOCKED: "is-blocked" };

/* Deepvue-style OHLC tick bars (blue up / pink down) with trigger, stop and target lines and labels kept apart */
export function Mini({ c, p, w, h, big }: { c: Bar[]; p: Plan | null; w: number; h: number; big?: boolean }) {
  if (!c?.length) return <div className="fz2-empty">no bars</div>;
  const ys = c.flatMap((b) => [b[2], b[3]]).concat(p ? [p.pivot, p.stop, ...(p.target ? [p.target] : [])] : []);
  const lo = Math.min(...ys), hi = Math.max(...ys), pad = (hi - lo) * 0.06 || 1, L = lo - pad, Hh = hi + pad, R = big ? 78 : 62;
  const y = (v: number) => 6 + ((Hh - v) / (Hh - L)) * (h - 22), bw = (w - R) / c.length, x = (i: number) => i * bw + bw / 2;
  const L3: [number, string, string, string | undefined][] = p ? [[p.pivot, NP.blue, "trig", undefined], [p.stop, NP.pink, "stop", "4 3"], ...(p.target ? [[p.target, Tc.muted, "tgt", "2 3"] as [number, string, string, string]] : [])] : [];
  const ly = L3.map((q, i) => [y(q[0]), i] as [number, number]).sort((a, b) => a[0] - b[0]);
  for (let i = 1; i < ly.length; i++) if (ly[i]![0] - ly[i - 1]![0] < 11) ly[i]![0] = ly[i - 1]![0] + 11;
  const labY = new Map(ly.map(([v, i]) => [i, v]));
  return (
    <svg width={w} height={h} className="fz2-mini" role="img" aria-label="price bars with trigger, stop and target">
      {p?.target && <rect x={0} width={w - R} y={y(p.target)} height={Math.max(0, y(p.pivot) - y(p.target))} fill={Tv.skyTint} />}
      {c.map((b, i) => { const up = i === 0 || b[4] >= c[i - 1]![4]; return <g key={i} stroke={up ? NP.blue : NP.pink} strokeWidth={big ? 1.6 : 1.3}><line x1={x(i)} x2={x(i)} y1={y(b[2])} y2={y(b[3])} /><line x1={x(i) - bw * 0.38} x2={x(i)} y1={y(b[1])} y2={y(b[1])} /><line x1={x(i)} x2={x(i) + bw * 0.38} y1={y(b[4])} y2={y(b[4])} /></g>; })}
      {L3.map(([v, col, lab, dash], i) => <g key={lab}><line x1={0} x2={w - R + 2} y1={y(v)} y2={y(v)} stroke={col} strokeWidth={lab === "trig" ? 1.8 : 1.2} strokeDasharray={dash} /><text x={w - 3} y={labY.get(i)! + 3.5} textAnchor="end" fill={col} className="fz2-ml">{lab} {v >= 1000 ? v.toFixed(0) : v.toFixed(1)}</text></g>)}
      <text x={2} y={h - 3} className="fz2-ml" fill={Tc.muted}>{c[0]![0]}</text><text x={w - R - 2} y={h - 3} textAnchor="end" className="fz2-ml" fill={Tc.muted}>{c[c.length - 1]![0]}</text>
    </svg>);
}

/* CSS zoom breaks ECharts' own hit-testing: find the nearest scatter point (series 0, value [x,y]) under the pointer in DOM space */
export function useZoomClick<T extends { value: unknown }>(data: T[], pick: (d: T) => void, radius = 14) {
  const [ch, setCh] = useState<{ convertToPixel: (f: object, v: unknown) => number[] } | null>(null);
  const onClick = (ev: React.MouseEvent<HTMLDivElement>) => {
    if (!ch) return; const el = ev.currentTarget, r = el.getBoundingClientRect(), z = r.width / (el.offsetWidth || r.width);
    const px = (ev.clientX - r.left) / z, py = (ev.clientY - r.top) / z; let best: { d: T; k: number } | null = null;
    for (const d of data) { const [x, y] = ch.convertToPixel({ seriesIndex: 0 }, d.value) as [number, number]; const k = Math.hypot(x - px, y - py); if (k < radius && (!best || k < best.k)) best = { d, k }; }
    if (best) pick(best.d);
  };
  return { onClick, onReady: (c: unknown) => setCh(c as never) };
}
export function planText(c: Card, rank: number, typeName: string) {
  return [`${rank}  ${c.s}  ${rs(c.px)}   [${armedWord(shownStatus(c.selection?.status, c.softMargin))} · ${armedWord(shownStatus(c.light, c.softMargin))} · ${c.status}]   ${typeName} · ${c.th ?? ""} · day ${c.day} in zone`,
    `WATCH   ${c.watch.join(" · ")}`, `ALERTS  ${c.alerts.join(" · ")}`, `ENTRY   ${c.entry} ${c.skip}`,
    `STOP    ${rs(c.stop.px)} · ${c.stop.pct.toFixed(1)}% · ${c.stop.adr?.toFixed(1) ?? "–"} normal days · ${c.stop.band} · ${c.stop.cap15 === false ? "over the 1.5-day cap" : "inside the 1.5-day cap"} · ${rs(c.stop.perShare)}/share at risk`,
    `TO TRIG ${c.rToTrigger == null ? "–" : `${c.rToTrigger.toFixed(1)}R`} from here to the trigger`,
    `TARGET  ${rs(c.target.px)} · ${c.target.rr?.toFixed(1) ?? "–"}R · ${c.target.src ?? ""}`,
    `SIZE    ${shownStatus(c.selection?.status, c.softMargin) === "READY" ? c.size.shares : 0} shares · possible loss ₹${c.size.loss.toLocaleString("en-IN")} if the stop hits · ₹${c.size.committed.toLocaleString("en-IN")} committed (${c.size.basis})`,
    `EXIT    ${c.exit}`, `DROP IF ${c.drop.join(" · ")}`, "Levels, not fills: an order at a level is not a guaranteed execution."].join("\n");
}

/* One plan card: light, status, mini chart, entry/stop/target/size always; watch, alerts, exit, drop + copy behind "Inspect plan". */
export function FocusCard({ c, rank, bars, typeName, typeExplain, w, session, open: open0, onOpen }: { c: Card; rank: number; bars: Bar[]; typeName: string; typeExplain?: string; w: number; session: string; open?: boolean; onOpen: () => void }) {
  const rd = useReadings();
  const [open, setOpen] = useState(!!open0); const [copied, setCopied] = useState(false);
  const copy = () => { try { void navigator.clipboard?.writeText(planText(c, rank, typeName)); setCopied(true); setTimeout(() => setCopied(false), 1500); } catch { /* clipboard unavailable */ } };
  return (
    <div className={"fz2-card " + (LIGHT[c.light] ?? "")} data-sym={c.s}>
      <div className="fz2-top" {...act(onOpen)} title={`Open ${c.s}`}>
        <span className="fz2-rk">{rank}</span><b className="fz2-sym">{c.s}</b>
        <span className={"fz2-light " + (LIGHT[c.light] ?? "")} title={armedTip(shownStatus(c.light, c.softMargin)) || undefined}>{armedWord(shownStatus(c.light, c.softMargin))}</span><span className="fz2-st">{c.status}</span>
        <span className="fz2-day" title="sessions in a row on this list">day {c.day}</span>
      </div>
      <div className="fz2-type" title={typeExplain}>{typeName}{c.th ? ` · ${c.th}` : ""}</div>
      <SelectionSummary selection={c.selection} sm={c.softMargin} />
      <div {...act(onOpen)}><Mini c={bars} p={c.plan} w={w} h={Math.round(w * 0.42)} /></div>
      <ReadingStrip r={rd?.stocks[c.s]} /><KellWarn r={rd?.stocks[c.s]} />
      <AdvTape s={c.s} c={c} />
      <TradePlanRuler g={{ last: c.px, stop: c.stop.px, trigger: c.plan.pivot, target: c.target.px, supply: c.room?.firstSupplyPrice ?? null, supplyR: c.room?.firstSupplyR ?? null, openSky: c.room?.openSky ?? null, shares: shownStatus(c.selection?.status, c.softMargin) === "READY" ? c.size.shares : null, sharesHover: c.size.shares, riskRupees: c.size.loss, riskPct: c.stop.pct, rewardR: c.target.rr }} />
      <div className="pe-sizeline"><SizingCellView size={c.size} /></div>
      <StructureFlowStrip f={{ depths: c.vcpContractions, vduRatio: c.vduRatio, deliv: c.deliv, dcr: c.dcr, events: c.volumeEventDates, session }} />
      {c.note && <div className="fz2-note">{c.note}</div>}
      {!!c.flags?.length && <div className="fz2-note" title="NSE exit risk: still allowed, size smaller">⚑ {c.flags.join(" · ")}</div>}
      {c.warn?.map((t) => <div key={t} className="fz2-note" style={{ color: Tc.down }}>⚠ {t}</div>)}
      {c.results === false && <div className="fz2-note">no results filing on the event day (surge, no news)</div>}
      {open && <dl className="fz2-dl fz2-more">
        <dt>WATCH</dt><dd>{c.watch.join(" · ")}</dd><dt>ALERTS</dt><dd>{c.alerts.join(" · ")}</dd><dt>SKIP</dt><dd>{c.skip}</dd>
        <dt>EXIT</dt><dd>{c.exit}</dd><dt>DROP IF</dt><dd>{c.drop.join(" · ")}</dd><dt>SIZE</dt><dd>₹{c.size.committed.toLocaleString("en-IN")} committed · {c.size.basis}</dd></dl>}
      <details className="ste-details"><summary>How this plan is measured</summary>
        <p>Risk is one R from the trigger to the stop. Size assumes ₹1,50,000 and 1% risk. Levels are orders, not guaranteed fills.</p>
        <SoftMarginPillarBars sm={c.softMargin} compact />
        <SharedAnalysisStock session={session} symbol={c.s} />
      </details>
      <div className="fz2-btns"><button type="button" className="fz2-btn" aria-expanded={open} onClick={() => setOpen(!open)}>{open ? "Hide plan" : "Inspect plan"}</button>
        <button type="button" className="fz2-btn is-pri" onClick={copy}>{copied ? "Copied ✓" : "Copy plan"}</button></div>
    </div>);
}

export function ZoneHead({ D }: { D: FocusData }) {
  const S = D.score; const n = D.shortlist.length;
  const pct = (a: number) => (S.triggered ? Math.round((100 * a) / S.triggered) : 0);
  return (
    <div className="fz2-head">
      <div className="fz2-h1"><b>Focus Zone · tonight</b><span>{n}/{D.focusCap} · {D.verdict}</span></div>
      <div className="fz2-rec" title={`Every name that entered this list since ${S.since} (${S.backfilled} early rows back-filled from the same rules). R = gain in units of the risk; a stop hit counts −1R.`}>
        <span>Past picks since {S.since}: {S.n} · {S.triggered} triggered · avg {S.avgR == null ? "–" : `${S.avgR >= 0 ? "+" : ""}${S.avgR.toFixed(2)}R`}</span>
        <i className="fz2-stack"><em style={{ width: `${pct(S.above1r)}%`, background: NP.blue }} title={`${S.above1r} above +1R`} /><em style={{ width: `${pct(S.triggered - S.above1r - S.stopped)}%`, background: Tc.g4 }} title="open, under +1R" /><em style={{ width: `${pct(S.stopped)}%`, background: NP.pink }} title={`${S.stopped} stopped`} /></i>
        <small><b style={{ color: NP.blue }}>{S.above1r} above +1R</b> · <b style={{ color: NP.pink }}>{S.stopped} stopped</b></small>
      </div>
    </div>);
}

/* Watch next: name · status · how many normal days below the trigger (bullet bar, trigger at the right edge) */
export function WatchNext({ D, onOpen }: { D: FocusData; onOpen: (s: string) => void }) {
  return (
    <div className="fz2-watch">
      {D.watch.map((s) => { const c = D.cards[s]!; const pa = c.plan.pastAdr ?? -3; const w = Math.max(4, Math.min(100, ((pa + 3) / 3.5) * 100));
        return <div key={s} className="fz2-wr" {...act(() => onOpen(s))} title={`${s}: ${c.status}${c.note ? ` · ${c.note}` : ""} · ${pa.toFixed(1)} normal days from the trigger ${rs(c.plan.pivot)} · ${c.rr?.toFixed(1) ?? "–"}R`}>
          <b>{s}</b><span className={"fz2-dot " + (LIGHT[c.light] ?? "")} title={armedTip(shownStatus(c.light, c.softMargin)) || undefined} /><span className="fz2-ws">{c.status}</span>
          <i className="fz2-wb"><em style={{ width: `${w}%` }} /><u style={{ left: `${(3 / 3.5) * 100}%` }} /></i><span className="fz2-wr-r">{c.rr?.toFixed(1) ?? "–"}R</span>
          </div>; })}
      <div className="fz2-wleg">bar = distance to the trigger (blue tick) · R = reward : risk</div>
    </div>);
}

/* Leaders grouped by theme: one row per theme, the leaders as named dots by RS. Hollow = hard to sell (T2T / 2% band). Ink ring = on tonight's Focus list. */
export function LeadersByTheme({ rows, height, onStock, onTheme, maxThemes = 12, title }: { rows: LeadRow[]; height: number; onStock: (s: string) => void; onTheme: (t: string) => void; maxThemes?: number; title?: string }) {
  const by = new Map<string, LeadRow[]>(); rows.forEach((r) => { const k = r.th ?? "(no theme)"; by.set(k, [...(by.get(k) ?? []), r]); });
  const th = [...by.entries()].sort((a, b) => b[1].length - a[1].length || Math.max(...b[1].map((r) => r.rs ?? 0)) - Math.max(...a[1].map((r) => r.rs ?? 0))).slice(0, maxThemes).map(([k]) => k).reverse();
  const lo = Math.max(0, Math.min(...rows.map((r) => r.rs ?? 100)) - 2);
  const seen = new Map<string, number>();   // alternate label above/below within each theme row so neighbours do not collide
  const data = rows.filter((r) => th.includes(r.th ?? "(no theme)")).sort((a, b) => (a.rs ?? 0) - (b.rs ?? 0)).map((r) => { const k = r.th ?? "(no theme)"; const x = r.rs ?? 0; const lt = seen.get(k + "|t") ?? -99, lb = seen.get(k + "|b") ?? -99;
    const i = x - lt >= x - lb ? 0 : 1; seen.set(k + (i ? "|b" : "|t"), x); return { value: [r.rs ?? 0, th.indexOf(r.th ?? "(no theme)")], s: r.s, hard: r.hard,
    symbol: "circle", symbolSize: 10, itemStyle: { color: r.hard ? NP.paper : r.focus ? NP.blue : NP.ink, borderColor: r.focus ? NP.blue : NP.ink, borderWidth: r.hard ? 1.6 : r.focus ? 3 : 1 },
    label: { show: true, formatter: r.s, position: i % 2 ? "bottom" : "top", fontSize: 11, color: r.hard ? Tc.muted : NP.ink, distance: 2 } }; });
  const opt = { animation: false, title: title ? { text: title, left: 0, top: 0, textStyle: { fontSize: 11, fontFamily: NP.mono, color: NP.ink } } : undefined,
    grid: { left: 208, right: 44, top: title ? 26 : 10, bottom: 30 },
    tooltip: { confine: true, backgroundColor: NP.paper, borderColor: NP.ink, borderWidth: 2, textStyle: { color: NP.ink, fontFamily: NP.mono, fontSize: 11 }, extraCssText: "border-radius:8px;box-shadow:var(--shadow-overlay)",
      formatter: (p: { data: { s: string; hard: boolean; value: number[] } }) => `<b>${p.data.s}</b> · RS ${p.data.value[0]}${p.data.hard ? "<br/>exit risk: blocked (T2T/BE, 2% band, ASM2+/GSM) or flagged (5% band, ASM1, under Rs 5 Cr)" : ""}` },
    xAxis: { type: "value", min: lo, max: 100, name: "RS rank (3 months) →", nameLocation: "middle", nameGap: 20, nameTextStyle: { fontSize: 11, color: Tc.muted }, axisLabel: { fontSize: 11 } },
    yAxis: { type: "category", data: th, triggerEvent: true, axisLabel: { fontSize: 11, color: NP.ink, width: 168, overflow: "break", lineHeight: 12, formatter: (v: string) => v.length <= 18 ? v : (v.includes(" - ") ? v.replace(" - ", "\n") : v.replace(" & ", "\n& ")) }, splitLine: { show: true, lineStyle: { color: NP.rule } } },
    series: [{ type: "scatter", data, labelLayout: { hideOverlap: true } }] };
  // Click handling in DOM space: the screens use CSS zoom, which ECharts' own hit-testing does not account for, so the
  // nearest dot (within 14 px) or the theme row under the pointer is found here from the chart's own pixel mapping.
  const [ch, setCh] = useState<{ convertToPixel: (f: object, v: number[]) => number[] } | null>(null);
  const click = (ev: React.MouseEvent<HTMLDivElement>) => {
    if (!ch) return; const el = ev.currentTarget, r = el.getBoundingClientRect(), z = r.width / (el.offsetWidth || r.width);
    const px = (ev.clientX - r.left) / z, py = (ev.clientY - r.top) / z;
    let best: { s: string; d: number } | null = null;
    for (const d of data) { const [x, y] = ch.convertToPixel({ seriesIndex: 0 }, d.value as number[]) as [number, number]; const dd = Math.hypot(x - px, y - py); if (dd < 14 && (!best || dd < best.d)) best = { s: d.s, d: dd }; }
    if (best) { onStock(best.s); return; }
    if (px < 176) { const row = th.findIndex((_, i) => Math.abs((ch.convertToPixel({ seriesIndex: 0 }, [lo, i]) as number[])[1]! - py) < 14); if (row >= 0) onTheme(th[row]!); }
  };
  return <div onClick={click} style={{ cursor: "pointer" }}><EChart height={height} option={opt} onReady={(c) => setCh(c as never)} /></div>;
}
