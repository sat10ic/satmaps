import { breadthSentence } from "@/lib/plain";
import { HoverTerm } from "@/components/HoverTerm";
/* NEW breadth river (concept 03, "How healthy is the market?"). Sixty sessions as one river: stocks rising flow above the line, stocks falling below.
   The ribbon on top is the desk stance each day; the strip underneath is the share of stocks above their 20 / 50 / 200-day average (50% = the line between a
   healthy market and a weak one). Move across the river to read a day; click to pin the card. Source: monitor.json (adapter: lib/conceptBreadth.ts). */
import { useEffect, useMemo, useState, type MouseEvent as RMouseEvent, type ReactNode } from "react";
import { PickedView, useViewPick, ViewPick } from "@/components/viz/ViewPick";
import { area, curveMonotoneX, line, scaleLinear, max } from "d3";
import { ConceptCard } from "@/components/viz/ConceptCard";
import { useStageWidth } from "@/components/viz/useStageWidth";
import { clamp, dlabel, dlong, fx, intf, sgn } from "@/lib/conceptLayout";
import { useBreadth, type BreadthModel } from "@/lib/conceptBreadth";
import { usePeDoc } from "@/components/pe/PeEngine";
import { at, marketHead, routerSentence } from "@/lib/polyEngine";
import "@/components/viz/concepts.css";

const H = 560;
const mL = 84, mR = 78;
const ribY = 14, ribH = 18, top = 58, bot = 398, stTop = 452, stBot = 534;
const mid = (top + bot) / 2;
const STANCE: Record<string, string> = { ATTACK: "var(--cv-green)", SELECTIVE: "#9bb38f", DEFENSIVE: "#d9ceae", "STAND ASIDE": "var(--cv-rust)" };
const STANCE_WORD: Record<string, string> = { ATTACK: "attack", SELECTIVE: "selective", DEFENSIVE: "defensive", "STAND ASIDE": "stand aside" };
const REG_WORD: Record<string, string> = { FLUSH: "a washout day", STRIKE: "just after a washout", RECOVERY: "bouncing back after a washout", NORMAL: "no washout in progress" };
const SN: Record<Strip, string> = { a20: "20-DAY", a50: "50-DAY", a200: "200-DAY" };
type Mode = "all" | "big";
type Strip = "a20" | "a50" | "a200";

/* MARKET breadth area: NEW = the river (concept 03), CLASSIC = the breadth KPI tiles and charts that were here (the LAB block, passed in). */
export function BreadthRiverSwitch({ classic }: { classic: ReactNode }) {
  const [view, setView] = useViewPick<"new" | "classic">("MK-C3", ["new", "classic"], "new");
  return (
    <div className="cv-picked-wrap">
      <div className="cv-pick-bar"><ViewPick id="MK-C3" value={view} options={[["new", "NEW"], ["classic", "CLASSIC"]] as const} onChange={setView} label="Breadth view" /></div>
      <PickedView value={view} views={{ new: <BreadthRiverPanel />, classic }} />
    </div>
  );
}

export function BreadthRiverPanel(props: { compact?: boolean; currentPct?: number | null; typical?: number | null } = {}) {
  const { model, err } = useBreadth();
  if (err) return <div className="cv-root" data-el="MK-RIVER">Breadth river did not load ({err}).</div>;
  if (!model) return <div className="cv-root" data-el="MK-RIVER" aria-busy="true">Loading the breadth history.</div>;
  return <BreadthRiver model={model} {...props} />;
}

export function BreadthRiver({ model: B, width = 1100, compact = false, currentPct, typical }: { model: BreadthModel; width?: number; compact?: boolean; currentPct?: number | null; typical?: number | null }) {
  const H = compact ? 300 : 560;
  const mL = compact ? 64 : 84, mR = compact ? 48 : 78;
  const top = compact ? 18 : 58, bot = compact ? 166 : 398, stTop = compact ? 220 : 452, stBot = compact ? 274 : 534;
  const mid = (top + bot) / 2;
  const [ref, W0] = useStageWidth<HTMLDivElement>(width);
  const W = Math.max(compact ? 300 : 640, W0);
  const N = B.d.length;
  const [mode, setMode] = useState<Mode>("all");
  const [strip, setStrip] = useState<Strip>("a50");
  const [hi, setHi] = useState<number | null>(null);
  const [pin, setPin] = useState<number | null>(null);
  const keys: Record<Mode, [("adv" | "up4"), ("dec" | "dn4")]> = { all: ["adv", "dec"], big: ["up4", "dn4"] };
  const seriesMax = (m: Mode) => (max([...B[keys[m][0]], ...B[keys[m][1]]].map((v) => v ?? 0)) ?? 1) * 1.06 || 1;
  const xs = useMemo(() => scaleLinear().domain([0, Math.max(1, N - 1)]).range([mL, W - mR]), [N, W]);
  const ysOf = (m: Mode) => scaleLinear().domain([0, seriesMax(m)]).range([0, (bot - top) / 2]);
  const sy = scaleLinear().domain([0, 100]).range([stBot, stTop]);
  const ys = ysOf(mode);
  const riverPath = (vals: (number | null)[], sg: -1 | 1) => area<number>()
    .x((_, i) => xs(i)).y0(mid).y1((_, i) => mid + sg * ys(vals[i] ?? 0)).curve(curveMonotoneX)(vals.map((_, i) => i));
  const up = mode === "all" ? riverPath(B.adv, -1) ?? "" : "";
  const dn = mode === "all" ? riverPath(B.dec, 1) ?? "" : "";
  const up4 = riverPath(B.up4, -1) ?? "", dn4 = riverPath(B.dn4, 1) ?? "";
  const stripVals = B[strip];
  const stripLine = line<number>().x((_, i) => xs(i)).y((v) => sy(v)).curve(curveMonotoneX)(stripVals.map((v) => v ?? 0)) ?? "";
  const stripArea = area<number>().x((_, i) => xs(i)).y0(sy(0)).y1((v) => sy(v)).curve(curveMonotoneX)(stripVals.map((v) => v ?? 0)) ?? "";
  const step = seriesMax(mode) > 1500 ? 500 : seriesMax(mode) > 400 ? 200 : 50;
  const ticks = Array.from({ length: Math.max(0, Math.floor(seriesMax(mode) / step)) }, (_, k) => (k + 1) * step).filter((v) => v < seriesMax(mode));
  const runs = useMemo(() => {
    const out: { a: number; b: number; v: string | null }[] = [];
    let s0 = 0;
    for (let i = 1; i <= N; i++) if (i === N || B.verdict[i] !== B.verdict[s0]) { out.push({ a: s0, b: i - 1, v: B.verdict[s0] ?? null }); s0 = i; }
    return out;
  }, [B.verdict, N]);
  const monthTicks = B.d.map((day, i) => (i === 0 || (day.slice(8) <= "07" && day.slice(5, 7) !== B.d[i - 1]!.slice(5, 7)) ? i : -1)).filter((i) => i >= 0);
  const lastI = N - 1;
  const shown = pin ?? hi;
  const card = shown != null && N > 0 ? shown : null;
  const dayTags = card != null ? cardFor(B, card) : null;

  const a50Then = B.a50[Math.max(0, lastI - 10)] ?? null;
  const regState = B.regime.state ?? "missing";
  /* the "Right now" word is the router + phase from market_state.json; the older regime word stays in the hover */
  const msDoc = usePeDoc<unknown>("market_state.json");
  const headNow = msDoc.ready ? marketHead(msDoc.doc) : null;
  useEffect(() => {
    const k = (e: KeyboardEvent) => { if (e.key === "Escape") { setPin(null); setHi(null); } };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, []);
  const dayFromX = (mx: number) => clamp(Math.round(xs.invert(mx)), 0, Math.max(0, N - 1));
  const onMove = (ev: RMouseEvent<SVGRectElement>) => {
    if (pin != null) return;
    const box = (ev.currentTarget.ownerSVGElement ?? ev.currentTarget).getBoundingClientRect();
    setHi(dayFromX((ev.clientX - box.left) * W / box.width));
  };
  const onClick = (ev: RMouseEvent<SVGRectElement>) => {
    const box = (ev.currentTarget.ownerSVGElement ?? ev.currentTarget).getBoundingClientRect();
    const i = dayFromX((ev.clientX - box.left) * W / box.width);
    setPin((p) => (p === i ? null : i));
    setHi(i);
  };

  return (
    <div className="cv-root" data-el="MK-RIVER">
      <div className="cv-stage" ref={ref}>
        {!compact && <div className="cv-ctrl">
          <span>River of</span>
          <span role="group" aria-label="River of">
            <button type="button" className="cv-btn" aria-pressed={mode === "all"} onClick={() => setMode("all")}>All stocks</button>
            <button type="button" className="cv-btn" aria-pressed={mode === "big"} onClick={() => setMode("big")} style={{ marginLeft: -1.5 }}>Big movers (4%+)</button>
          </span>
          <span style={{ marginLeft: 10 }}>Strip</span>
          <span role="group" aria-label="Strip">
            <button type="button" className="cv-btn" aria-pressed={strip === "a20"} onClick={() => setStrip("a20")}>Above 20d</button>
            <button type="button" className="cv-btn" aria-pressed={strip === "a50"} onClick={() => setStrip("a50")} style={{ marginLeft: -1.5 }}>Above 50d · wider NSE list</button>
            <button type="button" className="cv-btn" aria-pressed={strip === "a200"} onClick={() => setStrip("a200")} style={{ marginLeft: -1.5 }}>Above 200d</button>
          </span>
          <span className="cv-sp" />
          <span className="cv-legend"><span><i style={{ background: "#6d695f" }} />rising</span><span><i style={{ background: "var(--cv-ink)" }} />up 4%+</span><span><i style={{ background: "#d98b6b" }} />falling</span><span><i style={{ background: "var(--cv-rust)" }} />down 4%+</span></span>
        </div>}
        {!compact && <div className="cv-reading">
          <span>
            <b>Right now: <span className="cv-hl">{headNow ?? "market state not read"}</span></b>{headNow ? ` — ${routerSentence(msDoc.doc) ?? "router explanation not read"}` : ""}.
            {B.regime.state && <> Legacy dip-buy model: {REG_WORD[regState] ?? regState}{B.regime.lastFlush ? `, last flush ${dlabel(B.regime.lastFlush)}` : ""}{B.regime.daysSinceFlush != null ? `, day ${B.regime.daysSinceFlush}` : ""}.</>}
            {" "}<b>{fx(B.a50[lastI] ?? null)}%</b> of stocks are above their 50-day ({fx(a50Then)}% ten sessions ago), and on {dlabel(B.d[lastI])} <b>{intf(B.dec[lastI] ?? null)}</b> fell against <b>{intf(B.adv[lastI] ?? null)}</b> that rose.
          </span>
        </div>}
        {compact && <div className="mk-river-label"><HoverTerm term="Breadth now" detail={`${typical == null ? "Usual reading not available" : `${Math.round(typical)} = usual on a wider stock list`}. Our ${typeof at(msDoc.doc, "breadth", "universe", "value") === "number" ? Number(at(msDoc.doc, "breadth", "universe", "value")).toLocaleString("en-US") + "-name list" : "canonical list (count not read)"}; the wider list reads ${fx(B.a50[lastI] ?? null)}%. Gauge number uses the same canonical regime breadth as TONIGHT. River counts and the 50-day strip use monitor history, a wider stock list; these are different universes.`}>{currentPct == null ? "Current breadth unavailable" : breadthSentence(currentPct)}</HoverTerm><span className="mk-caption">{N} sessions · wider NSE list &middot; rose today above / fell today below &middot; darker = moves of 4%+</span></div>}
        <div className="cv-canvas" style={{ height: H }}>
          <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Breadth river: stocks rising and falling each session, with the desk stance and the share above the moving average">
            {!compact && <><text className="cv-ttl" x={14} y={ribY + 13}>STANCE</text>
            {B.verdict.map((v, i) => (v ? <rect key={"r" + i} x={xs(i) - (xs(1) - xs(0)) / 2} y={ribY} width={xs(1) - xs(0) + 0.5} height={ribH} fill={STANCE[v] ?? "var(--cv-grey)"} /> : null))}
            {runs.map((r) => (r.b - r.a + 1 >= 7 && r.v ? <text key={"s" + r.a} x={xs((r.a + r.b) / 2)} y={ribY + 13} textAnchor="middle" style={{ font: "700 10px var(--cv-mono)", letterSpacing: "0.05em" }}
              fill={r.v === "ATTACK" || r.v === "STAND ASIDE" ? "var(--cv-paper)" : "var(--cv-ink)"}>{(STANCE_WORD[r.v] ?? r.v).toUpperCase()}</text> : null))}
            </>}
            <line x1={mL} x2={W - mR} y1={mid} y2={mid} stroke="var(--cv-ink)" strokeWidth={1.3} />
            <text className="cv-ttl" x={mL - 8} y={mid - 10} textAnchor="end">{mode === "all" ? "RISING" : "UP 4%+"}</text>
            <text className="cv-ttl" x={mL - 8} y={mid + 18} textAnchor="end">FALLING</text>
            {ticks.map((v) => (
              <g key={"t" + v}>
                {[-1, 1].map((sg) => (
                  <g key={sg}>
                    <line x1={mL} x2={W - mR} y1={mid + sg * ys(v)} y2={mid + sg * ys(v)} stroke="var(--cv-hair)" strokeDasharray="2 3" />
                    <text className="cv-ttl" style={{ fontSize: 9.5 }} x={W - mR + 6} y={mid + sg * ys(v) + 3}>{compact ? v : v + (sg > 0 ? " fell" : " rose")}</text>
                  </g>
                ))}
              </g>
            ))}
            {mode === "all" && <path d={up} fill="#6d695f" />}
            {mode === "all" && <path d={dn} fill="#d98b6b" />}
            <path d={up4} fill="var(--cv-ink)" />
            <path d={dn4} fill="var(--cv-rust)" />
            {monthTicks.filter(i => !compact || xs(lastI)-xs(i) > 70 && (W > 500 || i === 0 || i === monthTicks[Math.floor(monthTicks.length/2)])).map((i) => (
              <g key={"m" + i}>
                <line x1={xs(i)} x2={xs(i)} y1={stBot} y2={stBot + 5} stroke="var(--cv-ink)" />
                <text x={xs(i)} y={stBot + 18} textAnchor={i === 0 ? "start" : "middle"} style={{ font: "400 10px var(--cv-mono)", fill: "var(--cv-mute)" }}>{dlabel(B.d[i])}</text>
              </g>
            ))}
            <text x={xs(lastI)} y={stBot + 18} textAnchor="end" style={{ font: "400 10px var(--cv-mono)", fill: "var(--cv-mute)" }}>{dlabel(B.d[lastI])}</text>
            {[0, 25, 50, 75, 100].map((v) => (
              <g key={"s" + v}>
                <line x1={mL} x2={W - mR} y1={sy(v)} y2={sy(v)} stroke={v === 50 ? "var(--cv-ink)" : "var(--cv-hair)"} strokeWidth={v === 50 ? 1.2 : 1} strokeDasharray={v === 50 ? undefined : "2 3"} />
                <text className="cv-ttl" style={{ fontSize: 9.5 }} x={mL - 8} y={sy(v) + 3} textAnchor="end">{v}%</text>
              </g>
            ))}
            {compact ? <g className="mk-wider-caption"><text className="cv-ttl" x={mL} y={stTop - 24}>Wider NSE list: {fx(stripVals[lastI] ?? null)}%</text><text className="cv-ttl" x={mL} y={stTop - 8}> above their {SN[strip].toLowerCase()} line</text></g> : <text className="cv-ttl" x={mL} y={stTop - 8}>SHARE OF STOCKS ABOVE THEIR {SN[strip]} AVERAGE</text>}
            <path d={stripArea} fill="rgba(18,17,16,.09)" />
            <path d={stripLine} fill="none" stroke="var(--cv-ink)" strokeWidth={1.8} />
            <circle cx={xs(lastI)} cy={sy(stripVals[lastI] ?? 0)} r={4} fill="var(--cv-rust)" />
            <text className="cv-halo" x={xs(lastI) - 8} y={sy(stripVals[lastI] ?? 0) - 8} textAnchor="end" style={{ font: "700 12px var(--cv-mono)" }}>{fx(stripVals[lastI] ?? null)}%</text>
            {shown != null && N > 0 && (
              <g style={{ pointerEvents: "none" }}>
                <rect x={xs(shown) - (xs(1) - xs(0)) / 2} y={ribY} width={xs(1) - xs(0)} height={stBot - ribY} fill="rgba(243,240,232,.55)" stroke="var(--cv-ink)" strokeWidth={1.2} />
                <circle cx={xs(shown)} cy={mid - ys(B[keys[mode][0]][shown] ?? 0)} r={4.5} fill="var(--cv-paper)" stroke="var(--cv-ink)" strokeWidth={2} />
                <circle cx={xs(shown)} cy={mid + ys(B[keys[mode][1]][shown] ?? 0)} r={4.5} fill="var(--cv-paper)" stroke="var(--cv-rust)" strokeWidth={2} />
                <circle cx={xs(shown)} cy={sy(stripVals[shown] ?? 0)} r={4.5} fill="var(--cv-paper)" stroke="var(--cv-ink)" strokeWidth={2} />
                <rect x={xs(shown) - 30} y={stBot + 6} width={60} height={18} fill="var(--cv-ink)" />
                <text x={xs(shown)} y={stBot + 19} textAnchor="middle" fill="var(--cv-paper)" style={{ font: "700 11px var(--cv-mono)" }}>{dlabel(B.d[shown])}</text>
              </g>
            )}
            <rect x={mL - 8} y={ribY} width={W - mL - mR + 16} height={stBot - ribY} fill="transparent" style={{ cursor: "crosshair" }}
              tabIndex={0} role="slider" aria-label="Read a breadth session; arrow keys move, Escape clears" aria-valuemin={0} aria-valuemax={Math.max(0,N-1)} aria-valuenow={shown ?? lastI} aria-valuetext={B.d[shown ?? lastI]} onKeyDown={e => { if(e.key === "ArrowLeft" || e.key === "ArrowRight") { e.preventDefault(); setPin(null); setHi(clamp((shown ?? lastI)+(e.key === "ArrowLeft" ? -1 : 1),0,lastI)); } }}
              onMouseMove={onMove} onMouseLeave={() => { if (pin == null) setHi(null); }} onClick={onClick} />
          </svg>
          {card != null && dayTags && (
            <ConceptCard ax={xs(card)} ay={mid} boxW={W} boxH={H} w={290} h={300} gap={18} testId={B.d[card]}>
              <h4>{dlong(B.d[card])}{pin === card && <span className="cv-tag dark">pinned</span>}</h4>
              <dl className="cv-dl">
                {compact && <><dt>Usual breadth, wider list</dt><dd>{typical == null ? "not available" : `${Math.round(typical)} = usual on a wider stock list`}</dd><dt>Rising minus falling, share</dt><dd>{(B.adv[card] ?? 0)+(B.dec[card] ?? 0) > 0 ? `${(((B.adv[card] ?? 0)-(B.dec[card] ?? 0))/((B.adv[card] ?? 0)+(B.dec[card] ?? 0))*100).toFixed(0)}%` : "not available"}</dd></>}
                <dt>Rising / falling</dt><dd><span className="cv-up">{intf(B.adv[card] ?? null)}</span> / <span className="cv-dn">{intf(B.dec[card] ?? null)}</span> ({sgn((B.adv[card] ?? 0) - (B.dec[card] ?? 0), 0)})</dd>
                <dt>Up 4%+ / down 4%+</dt><dd>{intf(B.up4[card] ?? null)} / {intf(B.dn4[card] ?? null)}</dd>
                <dt>Above 20 / 50 / 200-day</dt><dd>{fx(B.a20[card] ?? null)} / {fx(B.a50[card] ?? null)} / {fx(B.a200[card] ?? null)}%</dd>
                <dt>New highs / lows</dt><dd>{intf(B.nh[card] ?? null)} / {intf(B.nl[card] ?? null)}</dd>
                <dt>Desk stance</dt><dd>{STANCE_WORD[B.verdict[card] ?? ""] ?? B.verdict[card] ?? "missing"}</dd>
              </dl>
              {dayTags.scores ? (
                <div className="cv-lst"><div className="cv-h">Highest cluster score</div>
                  {dayTags.scores.top.map((o) => <div key={o.name} className="cv-r"><span>{short(o.name)}</span><span>{sgn(o.score, 2)}</span></div>)}
                  <div className="cv-h" style={{ marginTop: 5 }}>Lowest cluster score</div>
                  {dayTags.scores.low.map((o) => <div key={o.name} className="cv-r"><span>{short(o.name)}</span><span>{sgn(o.score, 2)}</span></div>)}
                </div>
              ) : <div className="cv-note cv-dn">group scores: missing for this date</div>}
              {dayTags.moves ? (
                <div className="cv-lst"><div className="cv-h">Best / worst group, median move</div>
                  <div className="cv-r"><span className="cv-up">{short(dayTags.moves.best.name, 24)}</span><span>{sgn(dayTags.moves.best.v)}%</span></div>
                  <div className="cv-r"><span className="cv-dn">{short(dayTags.moves.worst.name, 24)}</span><span>{sgn(dayTags.moves.worst.v)}%</span></div>
                </div>
              ) : <div className="cv-note" style={{ color: "var(--cv-mute)" }}>Group returns per day: kept for the last sessions in today_slice only (missing for {dlabel(B.d[card])}).</div>}
            </ConceptCard>
          )}
        </div>
      </div>
      {!compact && <div className="cv-howto"><b>How to read</b>The ribbon along the top is the desk stance each day. The river is how many stocks rose and fell that day, with the 4%-plus movers drawn darker next to the line. The strip underneath is the share of stocks above their moving average; 50% is the line between a healthy market and a weak one. Move across the river to read a day, click to pin the card.</div>}
      {B.missing.length > 0 && (compact ? <HoverTerm term="History coverage" detail={`${B.missing.join("; ")}. ${B.d.filter((_,i) => (B.adv[i] ?? 0) > (B.dec[i] ?? 0)).length} of the last ${N} sessions had more risers than fallers. Move across the river to read a day; click to pin, or use arrow keys; Escape clears.`}>History coverage and reading guide</HoverTerm> : <p className="cv-miss">Missing: {B.missing.join("; ")}.</p>)}
    </div>
  );
}

const short = (s: string, n = 26) => (s.length > n ? `${s.slice(0, n - 1)}…` : s);

/* the day card's lists: the highest and lowest cluster score of the day (radar history), and the best and worst group median move (today_slice) */
function cardFor(B: BreadthModel, i: number) {
  const date = B.d[i]!;
  const gi = B.radarDates.indexOf(date);
  let scores: { top: { name: string; score: number }[]; low: { name: string; score: number }[] } | null = null;
  if (gi >= 0) {
    const arr = Object.entries(B.groupScore).map(([name, g]) => ({ name, score: g.score[gi] ?? null })).filter((o): o is { name: string; score: number } => o.score != null)
      .sort((a, b) => b.score - a.score);
    if (arr.length) scores = { top: arr.slice(0, 3), low: arr.slice(-3).reverse() };
  }
  const mv = (B.groupMove.get(date) ?? []).slice().sort((a, b) => b.v - a.v);
  const moves = mv.length ? { best: mv[0]!, worst: mv[mv.length - 1]! } : null;
  return { scores, moves };
}
